"""Volta: sposta una sessione in background da una macchina a un'altra (12/11/2026).

  python3 volta_sonda.py sposta DA A ID SESSIONID --cartella DIR [--progetto SLUG] [--titolo NOME]

Serve quando una macchina ha poca memoria: la conversazione continua su un'altra, con lo stesso
sessionId. Gira su questa macchina e parla con le due con herdr-core (hc exec --on), come la sonda.
Stampa {id, sessionId, attach, macchina, cartella} oppure {errore}.

I passi, in quest'ordine:
  1. legge su DA la cartella della sessione, la trascrizione e lo stato di git. Rifiuta una HEAD staccata:
     file non salvati e commit non spinti viaggiano con la sessione (#5500, 13/11/2026). Rifiuta anche una
     conversazione che compressa supera PACCO_MAX: hc exec ne porta al più 8 MB (rev-5/12 n.18).
  2. prepara la cartella su A: lo stesso percorso relativo alla base dei progetti (arturo.json), col
     repository allo stesso commit. I commit che non stanno in nessun ramo remoto arrivano in un bundle
     (`git bundle create - <ramo> --not --remotes`), preso in `refs/volta-sposta/<ramo>`. Un worktree che
     manca nasce da `git worktree add`, un repository che manca da `git clone`; una cartella che c'è viene
     avanti con `git merge --ff-only`.
  3. ferma la sessione su DA (claude stop). Solo adesso legge le modifiche non salvate, che la sessione
     ferma non cambia più: `git diff --binary HEAD` e i file nuovi (non ignorati) in un tar. Su A la diff
     entra con `git apply --index` (staged e non staged diventano tutte staged), i file nuovi con gli stessi
     controlli della trascrizione, e un'impronta dei contenuti deve tornare uguale. Se non torna, su A il
     lavoro va in `git stash` ("volta-sposta-<sessionId>") e la sessione riparte su DA. Lo stesso stash
     scatta se un passo dopo fallisce e la sessione torna su DA (rev-5/12 n.19).
  4. copia la trascrizione nella cartella dei progetti di Claude su A: `<cartella codificata>/<SESSIONID>.jsonl`
     e la cartella `<SESSIONID>/` se c'è. Una copia che c'era già su A resta accanto, come `.prima-<ora>`.
  5. riprende la stessa conversazione su A (claude --bg --resume, senza fork) dalla cartella della
     trascrizione, anche se la sessione lavorava in un worktree: claude --bg vuole una cartella fidata per
     nome, e un worktree non lo è (#5875). Se quella cartella è un worktree non fidato (la sessione è nata o
     ha ruotato lì), copia e ripresa vanno nella base dei progetti (#7391, 11/12/2026). Se non riparte, la riprende su DA: la sessione non resta mai
     senza macchina. Prima ferma su A una copia partita in ritardo; se su A non si legge o la copia non si
     ferma, non la riprende su DA e risponde con `nonSiSa`, per non tenerla viva su due macchine (rev-5/12 n.20).
  6. segna le due copie e guarda che su DA la copia ferma non abbia un processo: una riaccesa da un aggancio
     aperto altrove si ferma di nuovo (spegni_partenza, #5875). Se resta accesa, la cartella non si tocca (#8042). Le modifiche portate su A, su DA vanno nello
     stash "volta-sposta-<sessionId>-partenza" (12/12/2026): la cartella torna pulita per il ritorno, e un
     avviso dice il nome dello stash.
Su DA la trascrizione resta com'è. Mai claude rm.
Lo spostamento parte subito, anche a metà turno (dall'11/12/2026; prima aspettava la fine del turno).
Prima del passo 1 e prima del 3 guarda se la sessione lavora o aspetta un permesso: se sì, dopo lo stop rilegge
il git (il turno può aver fatto un commit) e su A la conversazione riparte con MESSAGGIO, che dice cosa è
cambiato e chiede l'handoff prima di riprendere il lavoro. Una macchina che non dice lo stato della sessione
ferma tutto: {errore, lavora: true, nonLetto: true} (#6110).
Uno spostamento alla volta su questo computer (uno_per_volta, #8042).
Nello stesso momento guarda che conversazione ha la sessione: dopo una rotazione parte quella nuova. E prima del 2 e del 3 che su A
la stessa conversazione non sia già aperta: in quel caso si ferma, e non tocca nessuna delle due (#7885).
"""
from __future__ import annotations

import base64
import contextlib
import json
import os
import subprocess
import sys
import time
import zlib
# Niente .pyc nella cartella del mod: Herdr ricarica il mod a ogni file nuovo che vi compare, anche in
# __pycache__, e la ricarica ferma per sempre le attese di Volta (cx.sleep di Sposta, #5556, 13/11/2026).
# La variabile vale per i Python figli (lo spostamento staccato, il microfono).
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import volta_sonda as vs

# Codice comune a ogni script remoto: la base dei progetti di quella macchina, la cartella di Claude e la
# codifica delle cartelle dei progetti di Claude Code (ogni carattere non alfanumerico diventa "-",
# provato l'12/11/2026 su Mac e su Windows: "C:\\Users\\feder" diventa "C--Users-feder").
COMUNE = r'''
import base64, glob, hashlib, json, os, re, shutil, subprocess, sys, tarfile, tempfile, io, time
a = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
def esci(**d):
    print(json.dumps(d)); raise SystemExit
casa = os.path.expanduser("~")
app = os.environ.get("HERDR_APP_HOME") or os.path.join(casa, ".config", "herdr-app")
base = casa
try:
    with open(os.path.join(app, "arturo.json"), encoding="utf-8") as fh:
        base = os.path.expanduser(json.load(fh).get("base") or casa)
except (OSError, ValueError, AttributeError, TypeError):
    pass
base = os.path.normpath(base)
radice = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(casa, ".claude")
def codifica(p):
    return re.sub(r"[^A-Za-z0-9]", "-", p)
def g(cartella, *args, t=60):
    try:
        r = subprocess.run(["git", "-C", cartella] + list(args), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=t)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return r.returncode, ((r.stdout or "") if r.returncode == 0 else (r.stderr or r.stdout or "")).strip()
def relativo(p):
    # sui due percorsi veri: git dice /private/var dove la base dice /var (macOS), e un link nella base
    # farebbe sembrare fuori una cartella che sta dentro
    try:
        r = os.path.relpath(os.path.realpath(p), os.path.realpath(base))
    except ValueError:
        return None
    return None if r == ".." or r.startswith(".." + os.sep) or os.path.isabs(r) else r.replace(os.sep, "/")
def gb(cartella, *args, entrata=None, t=120):
    # git coi byte: diff binarie e nomi con -z
    try:
        r = subprocess.run(["git", "-C", cartella] + list(args), capture_output=True, input=entrata,
                           stdin=None if entrata is not None else subprocess.DEVNULL, timeout=t)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e).encode()
    return r.returncode, r.stdout if r.returncode == 0 else (r.stderr or r.stdout)
def ultima(out):
    # la riga che dice il guasto, se git la segna (fatal:, error:): l'ultima è spesso la coda di un consiglio, come
    # "and the repository exists." (#7492, 15/12/2026)
    out = out.decode("utf-8", "replace") if isinstance(out, bytes) else str(out)
    righe = [x.strip() for x in out.strip().splitlines() if x.strip()]
    segnate = [x for x in righe if re.match(r"(fatal|fatale|error|errore)\s*:", x, re.I)]
    return (segnate or righe[-1:] or ["nessun messaggio"])[0][:160]
def cambiati(top):
    # i file tracciati diversi da HEAD e i file nuovi non ignorati, coi percorsi relativi a top
    a1, d = gb(top, "diff", "--name-only", "-z", "HEAD")
    a2, n = gb(top, "ls-files", "-o", "--exclude-standard", "-z")
    if a1 or a2:
        return None, None
    dec = lambda b: [x.decode("utf-8", "surrogateescape") for x in b.split(b"\0") if x]
    return dec(d), dec(n)
def pacco_di(tr, sid):
    # la trascrizione e la sua cartella in un tar.gz: lo manda PACCO, e LEGGI ne misura il peso prima dello stop
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        t.add(tr, arcname=sid + ".jsonl")
        if os.path.isdir(os.path.join(os.path.dirname(tr), sid)):
            t.add(os.path.join(os.path.dirname(tr), sid), arcname=sid)
    return buf.getvalue()
def in_stash(top, nome, voci=()):
    # il lavoro della cartella in uno stash: (rc, uscita), con l'uscita vuota se non c'era niente. `voci`: i file
    # che la partenza ha portato. git stash -u salta gli ignorati: uno che solo il git di qui ignora restava nella
    # cartella, e il tentativo dopo si fermava su "un file nuovo c'è già qui" (#7830). Nell'indice, lo stash lo prende
    qui = [p.encode("utf-8", "surrogateescape") for p in voci if os.path.lexists(os.path.join(top, p))]
    rc, out = gb(top, "check-ignore", "-z", "--stdin", entrata=b"\0".join(qui)) if qui else (1, b"")
    if rc == 0 and out:
        gb(top, "update-index", "--add", "-z", "--stdin", entrata=out)
    rc, out = g(top, "status", "--porcelain")
    return g(top, "stash", "push", "-u", "-m", "volta-sposta-" + nome) if rc == 0 and out else (rc, out)
def impronta(top, voci=()):
    # contenuto di ogni file cambiato o nuovo, non il testo della diff: due macchine con git configurati in
    # modo diverso scrivono diff diverse per lo stesso lavoro. `voci`: i file che la partenza ha portato. Un file
    # che solo la configurazione git dell'arrivo ignora manca dal suo elenco, e l'impronta non tornava (#6897)
    d, n = cambiati(top)
    if d is None:
        return None
    n = n + list(voci)
    h = hashlib.sha256(g(top, "rev-parse", "HEAD")[1].encode())
    for p in sorted(set(d) | set(n)):
        f = os.path.join(top, p)
        h.update(b"\0" + p.encode("utf-8", "surrogateescape") + b"\0")
        if os.path.islink(f):
            h.update(b"link:" + os.readlink(f).encode("utf-8", "surrogateescape"))
        elif os.path.isfile(f):
            with open(f, "rb") as fh:
                h.update(hashlib.sha256(fh.read()).digest())
        else:
            h.update(b"-")
    return h.hexdigest()
'''

# Su DA: cartella, trascrizione e git. {"rel", "trascrizione", "byte", "git": {...} | null}.
LEGGI = COMUNE + r'''
cartella = os.path.normpath(os.path.abspath(a["cartella"]))
sid = a["sid"]
trovate = glob.glob(os.path.join(radice, "projects", "*", sid + ".jsonl"))
if not trovate:
    esci(errore="non trovo la conversazione %s fra quelle di Claude" % sid[:8])
# la copia più recente: uno spostamento di prima può averne lasciata una vecchia in un'altra cartella (#7391)
tr = max(trovate, key=os.path.getmtime)
qui = os.path.basename(os.path.dirname(tr)) == codifica(cartella)
# claude --resume cerca la conversazione fra quelle della cartella da cui parte: conta la cartella dove
# sta la trascrizione, che può non essere quella che dice l'elenco (una sessione nata nella base e
# spostata in un worktree). Il campo cwd delle righe della trascrizione dice quale.
if not qui:
    # ripresa nella base dei progetti, ma senza ancora una riga scritta da lì
    cartella = base if os.path.basename(os.path.dirname(tr)) == codifica(base) else None
    with open(tr, encoding="utf-8", errors="replace") as fh:
        for riga in () if cartella else fh:
            m = re.search(r'"cwd":\s*"((?:[^"\\]|\\.)*)"', riga)
            if m:
                c = json.loads('"%s"' % m.group(1))
                if codifica(c) == os.path.basename(os.path.dirname(tr)):
                    cartella = os.path.normpath(c)
                    break
    if not cartella:
        esci(errore="non so da che cartella riprendere la conversazione %s" % sid[:8])
    if not os.path.isdir(cartella):
        esci(errore="la cartella della conversazione non c'è più: %s" % cartella)
rel = relativo(cartella)
if rel is None:
    esci(errore="la cartella %s non sta nella base dei progetti (%s)" % (cartella, base))
# Il lavoro git sta dove la sessione era all'ultimo messaggio: una sessione nata nella base ed entrata in un
# worktree (EnterWorktree, cd) tiene la trascrizione e la cartella di claude agents nella base, ma l'ultimo
# cwd della trascrizione è il worktree (provato il 13/11/2026, #5500).
DI_LATO = re.compile(r'"isSidechain":\s*true')  # la riga di un subagente: può lavorare in un worktree suo
giro = []
with open(tr, encoding="utf-8", errors="replace") as fh:
    for riga in fh:
        if DI_LATO.search(riga):
            continue
        for m in re.finditer(r'"cwd":\s*"((?:[^"\\]|\\.)*)"', riga):
            c = json.loads('"%s"' % m.group(1))
            if not giro or giro[-1] != c:
                giro.append(c)
ultima = giro[-1] if giro else None
# Una sessione arrivata da un'altra macchina riparte nella base dei progetti, e la sua cartella di lavoro sta nella
# conversazione col percorso di là, che qui non esiste: senza cercarla, il ritorno lasciava qui i file non salvati
# senza dirlo (#7506, 15/12/2026).
def altrove(c):
    return not os.path.isabs(c) or (relativo(c) is None and not os.path.isdir(c))
def di_qui(c):
    # la parte finale più lunga del percorso di là che nella base di qui sta in un repository
    parti = [x for x in c.replace("\\", "/").split("/") if x]
    for i in range(1, len(parti)):
        p = os.path.join(base, *parti[i:])
        if ".." not in parti and os.path.isdir(p) and g(p, "rev-parse", "--is-inside-work-tree")[0] == 0:
            return p
    return None
arrivata = None
if any(altrove(c) for c in giro):
    for c in reversed(giro):
        if altrove(c):
            arrivata = di_qui(c)
        elif os.path.realpath(c) != os.path.realpath(base):
            arrivata = c
        if arrivata:
            break
def in_git(c):
    return bool(c) and os.path.isdir(c) and relativo(c) is not None and g(c, "rev-parse", "--is-inside-work-tree")[0] == 0
def radici(c):
    # la copia di lavoro di c e la cartella .git del suo repository, la stessa per ogni worktree
    top = os.path.normpath(g(c, "rev-parse", "--show-toplevel")[1])
    # senza --path-format=absolute, che un git prima della 2.31 non capisce e ripete nell'uscita (#6897)
    return top, os.path.normpath(os.path.join(top, g(top, "rev-parse", "--git-common-dir")[1]))
dove_git = next((c for c in (os.path.normpath(os.path.abspath(a["cartella"])), cartella, ultima, arrivata) if in_git(c)), None)
if dove_git and in_git(ultima):
    # Nata nel repository ed entrata in un suo worktree (#7885): il lavoro sta lì, e partivano le modifiche che la persona
    # aveva lasciato nel repository. Un altro repository no: può essere un cd di passaggio
    lato, comune = radici(ultima)
    if comune != os.path.join(lato, ".git") and os.path.realpath(comune) == os.path.realpath(radici(dove_git)[1]):
        dove_git = ultima
git = None
if dove_git:
    top, comune = radici(dove_git)
    principale = os.path.normpath(os.path.dirname(comune)) if comune.endswith(".git") else top
    if relativo(top) is None or relativo(principale) is None:
        esci(errore="il repository di %s non sta nella base dei progetti (%s)" % (dove_git, base))
    ramo = g(dove_git, "rev-parse", "--abbrev-ref", "HEAD")[1]
    rc, url = g(dove_git, "remote", "get-url", "origin")
    rcl, lr = g(dove_git, "ls-remote", "origin", "refs/heads/" + ramo) if rc == 0 and ramo != "HEAD" else (1, "")
    git = {"top": relativo(top), "principale": relativo(principale), "worktree": principale != top,
           "ramo": ramo, "testa": g(dove_git, "rev-parse", "HEAD")[1], "url": url if rc == 0 else None,
           "remoto": lr.split()[0] if rcl == 0 and lr.split() else None,
           "annidati": [x for x in cambiati(top)[1] or [] if x.endswith("/")][:3],
           "sporchi": len([x for x in g(dove_git, "status", "--porcelain")[1].splitlines() if x.strip()])}
esci(ok=True, rel=rel, trascrizione=tr, byte=os.path.getsize(tr), peso=len(base64.b64encode(pacco_di(tr, sid))), git=git)
'''

# Su A: la cartella pronta allo stesso commit, e la cartella dei progetti di Claude. {"cartella", "progetti"}.
PREPARA = COMUNE + r'''
gi = a.get("git")
cartella = os.path.normpath(os.path.join(base, a["rel"]))
nome = a.get("nome") or "questa macchina"
if gi:
    top = os.path.normpath(os.path.join(base, gi["top"]))
    ramo = gi["ramo"]
    pacco = base64.b64decode(sys.stdin.read().strip()) if a.get("bundle") else None
    def sorgente(repo):
        # da dove viene il commit della sessione: il bundle dei commit non spinti, oppure il commit stesso,
        # che sta già in un ramo remoto. Mai la punta di origin/<ramo>: se un'altra macchina ha spinto dopo,
        # la sessione è indietro, e la cartella su A andrebbe oltre il suo commit (rev-5/12 n.21)
        rc, out = g(repo, "fetch", "origin", t=180)
        if pacco is None:
            # il commit può essere già qui (#7492): un repository senza remoto, o la rete giù, non fermano Sposta
            if gi.get("remoto") and rc != 0 and g(repo, "cat-file", "-e", gi["testa"] + "^{commit}")[0] != 0:
                esci(errore="su %s git fetch non va: %s" % (nome, ultima(out)))
            return gi["testa"]
        fd, f = tempfile.mkstemp(suffix=".bundle")
        with os.fdopen(fd, "wb") as fh:
            fh.write(pacco)
        try:
            rc, out = g(repo, "fetch", "--no-tags", f, "+refs/heads/%s:refs/volta-sposta/%s" % (ramo, ramo), t=300)
        finally:
            os.remove(f)
        if rc != 0:
            esci(errore="su %s i commit non spinti non entrano: %s" % (nome, ultima(out)))
        return "refs/volta-sposta/" + ramo
    if not os.path.isdir(top):
        if gi["worktree"]:
            principale = os.path.normpath(os.path.join(base, gi["principale"]))
            if not os.path.isdir(principale):
                esci(errore="su %s manca il repository %s: clonalo lì" % (nome, gi["principale"]))
            src = sorgente(principale)
            if g(principale, "rev-parse", "--verify", "--quiet", "refs/heads/" + ramo)[0] == 0:
                rc, out = g(principale, "worktree", "add", top, ramo, t=120)
                if rc == 0:
                    rc, out = g(top, "merge", "--ff-only", src, t=120)
            else:
                rc, out = g(principale, "worktree", "add", "-b", ramo, top, src, t=120)
                if rc == 0 and gi.get("remoto") and pacco is None:
                    g(top, "branch", "--set-upstream-to", "origin/" + ramo)
        else:
            if not gi.get("url"):
                esci(errore="su %s manca %s, e il repository non ha un remoto da cui clonarlo" % (nome, gi["top"]))
            os.makedirs(os.path.dirname(top), exist_ok=True)
            sul_remoto = bool(gi.get("remoto")) and pacco is None
            try:
                r = subprocess.run(["git", "clone"] + (["--branch", ramo] if sul_remoto else []) + ["--", gi["url"], top],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   stdin=subprocess.DEVNULL, timeout=a["clone"])
                rc, out = r.returncode, (r.stderr or r.stdout or "").strip()
            except (OSError, subprocess.SubprocessError) as e:
                rc, out = 1, str(e)
            if rc == 0 and (not sul_remoto or g(top, "rev-parse", "HEAD")[1] != gi["testa"]):
                # col ramo di origin più avanti della sessione il clone torna al commit della sessione
                rc, out = g(top, "checkout", "-q", "-B", ramo, sorgente(top), t=120)
        if rc != 0:
            esci(errore="su %s non preparo %s: %s" % (nome, gi["top"], ultima(out)))
    else:
        sporchi = [x for x in g(top, "status", "--porcelain")[1].splitlines() if x.strip()]
        if sporchi:
            esci(errore="su %s la cartella %s ha %d file non salvati in git" % (nome, gi["top"], len(sporchi)))
        qui_ramo = g(top, "rev-parse", "--abbrev-ref", "HEAD")[1]
        if qui_ramo != ramo:
            esci(errore="su %s la cartella sta sul ramo %s, la sessione su %s" % (nome, qui_ramo, ramo))
        rc, out = g(top, "merge", "--ff-only", sorgente(top), t=120)
        if rc != 0:
            esci(errore="su %s la cartella non viene avanti: %s" % (nome, ultima(out)))
    testa = g(top, "rev-parse", "HEAD")[1]
    if testa != gi["testa"]:
        esci(errore="su %s la cartella è al commit %s, la sessione al %s" % (nome, testa[:8], gi["testa"][:8]))
if not os.path.isdir(cartella):
    esci(errore="su %s manca la cartella %s" % (nome, a["rel"]))
progetti = os.path.join(radice, "projects", codifica(cartella))
os.makedirs(progetti, exist_ok=True)
esci(ok=True, cartella=cartella, progetti=progetti, base=base, top=top if gi else None,
     progetti_base=os.path.join(radice, "projects", codifica(base)))
'''

# Su DA: la trascrizione e la sua cartella in un tar.gz, in base64 su una riga.
# `ripresa`: i tentativi della ripresa da sola (cache/volta-ripresa), che viaggiano con la sessione (#5980).
PACCO = COMUNE + r'''
tr = a["trascrizione"]
rip = []
try:
    with open(os.path.join(radice, "cache", "volta-ripresa", a["sid"] + ".json"), encoding="utf-8") as fh:
        rip = [x for x in json.load(fh)["tentativi"] if isinstance(x, dict)][-10:]
except (OSError, ValueError, KeyError, TypeError):
    pass
print(json.dumps({"ok": True, "byte": os.path.getsize(tr), "pacco": base64.b64encode(pacco_di(tr, a["sid"])).decode(), "ripresa": rip}))
'''

# Su A: il pacco da stdin, aperto nella cartella dei progetti. Solo i nomi della sessione, niente "..".
# Una copia accesa qui scrive nella trascrizione che sto per sostituire (#7885): {"errore", "accesa": true}, e niente cambia.
SCARICA = COMUNE + "\n" + vs.ELENCO.strip() + "\n" + vs.CERCA_CLAUDE.strip() + r'''
sid = a["sid"]
if a.get("t"):
    try:
        r = subprocess.run([trova_claude(), "agents", "--json", "--all"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=a["t"])
        if any(s.get("pid") and s.get("sessionId") == sid for s in elenco(r.stdout) or []):
            esci(errore="la conversazione è già aperta qui", accesa=True)
    except (OSError, subprocess.SubprocessError):
        pass  # Sposta l'ha già chiesto prima dello stop, e là un elenco non letto ferma tutto
dest = a["progetti"]
os.makedirs(dest, exist_ok=True)
dati = base64.b64decode(sys.stdin.read().strip())
ora = time.strftime("%Y%m%d-%H%M%S")
# Il pacco si apre in una cartella a parte, e la copia di prima si sposta solo quando quello è intero (#8042): un pacco
# rifiutato o il disco pieno la lasciavano sotto il nome .prima-<ora>, dove Claude non la trova.
prova = tempfile.mkdtemp(prefix=".volta-", dir=dest)
fatti = []  # (da, a) di ogni rinomina riuscita
try:
    with tarfile.open(fileobj=io.BytesIO(dati), mode="r:gz") as t:
        for m in t.getmembers():
            n = m.name.replace("\\", "/")
            if ".." in n.split("/") or n.startswith("/") or not (n == sid + ".jsonl" or n == sid or n.startswith(sid + "/")):
                esci(errore="nome inatteso nel pacco: %s" % n[:80])
            if not (m.isfile() or m.isdir()):
                esci(errore="voce inattesa nel pacco: %s" % n[:80])
        t.extractall(prova)
    if not os.path.isfile(os.path.join(prova, sid + ".jsonl")):
        esci(errore="nel pacco manca la conversazione")
    passi = []
    for nome in (sid + ".jsonl", sid):
        p = os.path.join(dest, nome)
        passi += [(p, p + ".prima-" + ora)] if os.path.exists(p) else []
        passi += [(os.path.join(prova, nome), p)] if os.path.exists(os.path.join(prova, nome)) else []
    for x, y in passi:
        os.rename(x, y)
        fatti.append((x, y))
except Exception as e:
    for x, y in reversed(fatti):
        os.rename(y, x)
    esci(errore="il pacco non si apre: %s" % str(e)[:120])
finally:
    shutil.rmtree(prova, ignore_errors=True)
if a.get("ripresa"):
    # senza, su A il conto dei tentativi ripartirebbe da zero (#5980). Se non si scrive, la sessione arriva lo stesso
    try:
        d = os.path.join(radice, "cache", "volta-ripresa")
        os.makedirs(d, exist_ok=True)
        tmp = os.path.join(d, "%s.%d.tmp" % (sid, os.getpid()))
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"tentativi": a["ripresa"]}, fh)
        os.replace(tmp, os.path.join(d, sid + ".json"))
    except OSError:
        pass
tr = os.path.join(dest, sid + ".jsonl")
esci(ok=True, byte=os.path.getsize(tr) if os.path.exists(tr) else -1)
'''

# Su DA, prima dello stop: i commit del ramo che non stanno in nessun ramo remoto, in un bundle in base64.
# {"bundle"} oppure {"vuoto": true} se ogni commit sta già in un remoto (un ramo nuovo senza commit suoi).
COMMIT = COMUNE + r'''
top = os.path.normpath(os.path.join(base, a["top"]))
ramo = a["ramo"]
rc, n = g(top, "rev-list", "--count", ramo, "--not", "--remotes")
if rc != 0:
    esci(errore="non conto i commit non spinti: %s" % ultima(n))
if int(n or 0) == 0:
    esci(ok=True, vuoto=True)
fd, f = tempfile.mkstemp(suffix=".bundle")
os.close(fd)
try:
    rc, out = g(top, "bundle", "create", f, ramo, "--not", "--remotes", t=300)
    if rc != 0:
        esci(errore="non preparo il bundle dei commit non spinti: %s" % ultima(out))
    with open(f, "rb") as fh:
        dati = fh.read()
finally:
    os.remove(f)
print(json.dumps({"ok": True, "commit": int(n), "bundle": base64.b64encode(dati).decode()}))
'''

# hc exec porta verso un'altra macchina al più 8 MB su stdin ("at most 8 MB piped in", rc 6) e ne rende i
# primi 8 MB di stdout: trascrizione, bundle e modifiche viaggiano in base64 in un pezzo solo, sotto PACCO_MAX.
# I 2 MB di margine coprono la trascrizione che cresce fra LEGGI e PACCO. Il peso si guarda prima dello stop:
# una conversazione troppo grande resta su DA, senza fermarla a ogni tentativo (rev-5/12 n.18).
PACCO_MAX = int(os.environ.get("VOLTA_PACCO_MAX") or 6 * 1024 * 1024)
# le modifiche si contano grezze, e il base64 le porta a 4/3
LIMITE_MODIFICHE = PACCO_MAX * 3 // 4

# Su DA, a sessione ferma: la diff da HEAD, i file nuovi in un tar.gz e l'impronta dei contenuti.
# {"vuoto": true} senza modifiche; un commit fatto dopo LEGGI ferma tutto (la cartella su A è a un altro commit).
MODIFICHE = COMUNE + r'''
top = os.path.normpath(os.path.join(base, a["top"]))
testa = g(top, "rev-parse", "HEAD")[1]
if testa != a["testa"]:
    esci(errore="la sessione ha fatto un commit mentre la spostavo (%s, prima %s)" % (testa[:8], a["testa"][:8]))
d, n = cambiati(top)
if d is None:
    esci(errore="git non dice quali file sono cambiati")
annidato = next((x for x in n if x.endswith("/")), None)
if annidato:  # nato nel turno interrotto, dopo il controllo di controlla_git
    esci(errore="%s è un repository dentro il repository, che git non porta" % annidato.rstrip("/"))
if not d and not n:
    esci(ok=True, vuoto=True)
rc, diff = gb(top, "diff", "--binary", "HEAD", t=300)
if rc != 0:
    esci(errore="git diff non va: %s" % ultima(diff))
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz") as t:
    for p in n:
        t.add(os.path.join(top, p), arcname=p, recursive=False)
if len(diff) + buf.tell() > a["limite"]:
    esci(errore="le modifiche non salvate pesano %d MB: troppo per portarle" % ((len(diff) + buf.tell()) // 1048576))
print(json.dumps({"ok": True, "file": len(d) + len(n), "voci": d + n, "impronta": impronta(top),
                  "diff": base64.b64encode(diff).decode(), "nuovi": base64.b64encode(buf.getvalue()).decode()}))
'''

# Su A: diff e file nuovi da stdin, sopra la cartella pulita allo stesso commit. Se l'impronta non torna, il
# lavoro arrivato va in uno stash: la cartella resta pulita per il prossimo tentativo, e niente si perde. Il lavoro di
# un'altra sessione resta dov'è (#7885).
APPLICA = COMUNE + r'''
top = os.path.normpath(os.path.join(base, a["top"]))
if g(top, "rev-parse", "HEAD")[1] != a["testa"]:
    esci(errore="la cartella su questa macchina non è al commit della sessione")
# PREPARA ha visto la cartella pulita, anche minuti fa (#7885): quello che c'è adesso è di un'altra sessione, e lo stash
# di indietro() glielo portava via. Prima di scrivere si guarda di nuovo.
rc, out = g(top, "status", "--porcelain")
if rc != 0 or out:
    esci(errore="nella cartella ci sono file non salvati che prima non c'erano, forse di un'altra sessione: non li tocco")
dati = json.loads(sys.stdin.read())
messi = []  # i file nuovi già scritti
def indietro(perche, voci=()):
    # Lo stash prende tutta la cartella: solo se c'è soltanto il lavoro arrivato. Se no si toglie quello e basta, che alla
    # partenza c'è ancora tutto (#7885)
    d, n = cambiati(top)
    if messi and d is not None and not set(d + n) - set(dati.get("voci") or []):
        # niente da mettere da parte si legge dallo stato, in ogni lingua di git (#7323)
        rc, out = in_stash(top, a["sid"], voci)
        messo = rc == 0 and bool(out)
        esci(errore=perche + ("; il lavoro arrivato è nello stash volta-sposta-%s" % a["sid"][:8] if messo else ""))
    for p in messi:
        try:
            os.remove(os.path.join(top, p))
        except OSError:
            pass
    rc, out = gb(top, "apply", "-R", "--index", "--binary", "--whitespace=nowarn", entrata=diff, t=300) if diff else (0, b"")
    esci(errore=perche + ("; le modifiche arrivate restano nella cartella: %s" % ultima(out) if rc != 0 else ""))
diff = base64.b64decode(dati.get("diff") or "")
if diff:
    rc, out = gb(top, "apply", "--index", "--binary", "--whitespace=nowarn", entrata=diff, t=300)
    if rc != 0:
        esci(errore="la diff non entra: %s" % ultima(out))  # git apply mette tutto o niente
with tarfile.open(fileobj=io.BytesIO(base64.b64decode(dati.get("nuovi") or "")), mode="r:gz") as t:
    voci = t.getmembers()
    # in minuscole: sui Mac e su Windows .GIT e .git sono la stessa cartella
    legami = {m.name.replace("\\", "/").lower() for m in voci if m.issym()}
    for m in voci:
        nm = m.name.replace("\\", "/")
        parti = nm.split("/")
        # git non elenca mai un file sotto un collegamento: scritto lì finirebbe altrove, anche dentro .git (#6899)
        madri = ["/".join(parti[:i]) for i in range(1, len(parti))]
        if any(x.lower() in legami or os.path.islink(os.path.join(top, x)) for x in madri):
            indietro("file sotto un collegamento: %s" % nm[:80])
        if ".." in parti or nm.startswith("/") or re.match(r"^[A-Za-z]:", nm) or ".git" in nm.lower().split("/"):
            indietro("nome inatteso fra i file nuovi: %s" % nm[:80])
        if not (m.isfile() or m.isdir() or m.issym()):
            indietro("voce inattesa fra i file nuovi: %s" % nm[:80])
        if m.issym() and (os.path.isabs(m.linkname) or ".." in m.linkname.replace("\\", "/").split("/")):
            indietro("collegamento che esce dalla cartella: %s" % nm[:80])
        if os.path.lexists(os.path.join(top, nm)):
            indietro("un file nuovo c'è già qui: %s" % nm[:80])
    messi = [m.name for m in voci if not m.isdir()]
    t.extractall(top, members=voci)
if impronta(top, dati.get("voci") or []) != a["impronta"]:
    indietro("le modifiche arrivate non sono uguali a quelle di partenza", dati.get("voci") or [])
esci(ok=True)
'''

# Sulla macchina di arrivo, quando lo spostamento cade dopo APPLICA (#7323, 7/12/2026): il lavoro arrivato va
# nello stesso stash di indietro(), così la cartella torna pulita e il prossimo tentativo non si ferma su
# "file non salvati". {"ok", "messo"} oppure {"errore"}.
# Anche sulla macchina di partenza dopo uno spostamento riuscito (12/12/2026), con l'`impronta` letta da
# MODIFICHE: il lavoro portato su A restava nella cartella di DA, e il ritorno si fermava su "file non
# salvati". Se l'impronta non torna (qualcuno ha scritto dopo), la cartella resta com'è.
# Con `sessione` (la conversazione spostata) lo stash parte solo se nessun'altra sessione viva lavora in quella
# copia di lavoro (13/12/2026, #7506): lo stash prende tutta la cartella, e i file non salvati dell'altra
# sparivano dal disco mentre lavorava. La cartella di claude agents è quella di nascita, spesso la base dei
# progetti: conta anche l'ultimo cwd della trascrizione, come in LEGGI. Un worktree dentro la cartella è
# un'altra copia di lavoro. Un elenco o una trascrizione che non si legge vale come una cartella in uso.
SGOMBRA = COMUNE + "\n" + vs.ELENCO.strip() + "\n" + vs.CERCA_CLAUDE.strip() + r'''
def ultimo_cwd(sid):
    # dalla coda del file, a pezzi che raddoppiano: le righe in fondo bastano quasi sempre
    trovate = glob.glob(os.path.join(radice, "projects", "*", glob.escape(sid) + ".jsonl"))
    if not trovate:
        return None
    tr = max(trovate, key=os.path.getmtime)
    lungo, pezzo = os.path.getsize(tr), 1 << 20
    while True:
        with open(tr, "rb") as fh:
            fh.seek(max(0, lungo - pezzo))
            righe = fh.read().decode("utf-8", "replace").splitlines()
        for riga in reversed(righe):
            try:
                c = json.loads(riga).get("cwd")
            except (ValueError, AttributeError):
                continue
            if c and isinstance(c, str):
                return c
        if pezzo >= lungo:
            return None
        pezzo *= 4
def in_uso(top, mia):
    # il motivo per non toccare la cartella, o None
    try:
        r = subprocess.run([trova_claude(), "agents", "--json", "--all"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=a["t"])
        vive = elenco(r.stdout) if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        vive = None
    if vive is None:
        return "non so se un'altra sessione la usa"
    vero = lambda p: os.path.normcase(os.path.realpath(p))
    qui = vero(top)
    for s in vive:
        if not s.get("pid"):
            continue
        if s.get("sessionId") == mia:  # riaccesa da un aggancio aperto altrove: lavora ancora su questi file (#8042)
            return "la sessione spostata qui è ancora accesa"
        try:
            ultimo = ultimo_cwd(str(s.get("sessionId") or ""))
        except OSError:
            ultimo = None
        if not ultimo:
            return "non so se un'altra sessione la usa"
        for c in (s.get("cwd"), ultimo):
            p = vero(c) if c else ""
            if p != qui and not p.startswith(qui.rstrip(os.sep) + os.sep):
                continue
            # una cartella che non c'è più sta nella copia di lavoro della prima che c'è sopra di lei
            while not os.path.isdir(p):
                p = os.path.dirname(p)
            rc, suo = g(p, "rev-parse", "--show-toplevel")
            if rc != 0 or vero(suo) == qui:
                return "un'altra sessione aperta la usa"
    return None
top = os.path.normpath(os.path.join(base, a["top"]))
rc, out = g(top, "status", "--porcelain")
if rc != 0:
    esci(errore="lo stato della cartella non si legge: %s" % ultima(out))
if not out and not a.get("voci"):  # con `voci` può restare un file che solo il git di qui ignora
    esci(ok=True, messo=False)
perche = in_uso(top, a["sessione"]) if a.get("sessione") else None
if perche:
    esci(errore=perche)
voci = json.loads(sys.stdin.read()) if a.get("voci") else []
if a.get("impronta") and impronta(top, voci) != a["impronta"]:
    esci(errore="la cartella è cambiata dopo lo spostamento, e la lascio com'è")
rc, out = in_stash(top, a["sid"], voci)
if rc != 0:
    esci(errore="lo stash non parte: %s" % ultima(out))
esci(ok=True, messo=bool(out))
'''

# Su una macchina: il lavoro di claude agents che tiene la conversazione `sid`, e il percorso di claude.
# {"id", "pid", "claude"} oppure {"nessuno": true}. Con "vivo" aspetta fino a 30 s che abbia un processo.
# "nessuno" vale solo dopo un elenco letto davvero (uscita 0 e una lista JSON): claude agents che cade, scade
# o stampa altro dà {"errore", "nonLetto": true}. Prima un elenco non letto valeva "nessuno", cioè libera:
# Sposta fermava una sessione a metà turno (#6110, 19/11/2026).
# Con `lavoro` (l'id del lavoro in background, che non cambia mai) la trova anche dopo una rotazione, che cambia il
# sessionId, e dà in `sid` la conversazione di adesso (#7885): quella dell'elenco se ha un processo, se no
# resumeSessionId, come vera() della sonda. Senza una prova `sid` manca, e vale quella che chi chiama ha già.
TROVA = COMUNE + "\n" + vs.ELENCO.strip() + "\n" + vs.CERCA_CLAUDE.strip() + r'''
cl = trova_claude()
def data(x):
    return max(map(os.path.getmtime, glob.glob(os.path.join(radice, "projects", "*", glob.escape(x) + ".jsonl"))), default=0)
def adesso(s, lista):
    if s.get("pid"):
        return s.get("sessionId")
    try:
        with open(os.path.join(radice, "jobs", str(s["id"]), "state.json"), encoding="utf-8") as fh:
            r = json.load(fh).get("resumeSessionId")
        if not isinstance(r, str) or not re.fullmatch(r"[0-9A-Za-z-]{4,64}", r) or any(r in (x.get("id"), x.get("sessionId")) for x in lista):
            return None
        return r if data(r) > data(str(s.get("sessionId"))) else None
    except (OSError, ValueError, AttributeError):
        return None
visto, letto, guasto = None, False, None
# `t`: una lettura di claude agents; `entro`: con `vivo`, quanto aspettare in tutto che la sessione riparta
fine = time.monotonic() + (a.get("entro") or 0)
while True:
    try:
        r = subprocess.run([cl, "agents", "--json", "--all"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL,
                           timeout=max(1, min(a["t"], fine - time.monotonic()) if a.get("vivo") else a["t"]))
        lista = elenco(r.stdout) if r.returncode == 0 else None
        if lista is None:
            detto = [x.strip() for x in ((r.stderr or "") + "\n" + (r.stdout or "")).splitlines() if x.strip()]
            guasto = (detto[-1] if detto else "uscita %d senza elenco" % r.returncode)[:160]
        else:
            letto = True
        sue = [s for s in lista or [] if s.get("id") and (s.get("sessionId") == a["sid"] or s["id"] == a.get("lavoro"))]
        # prima chi ha un processo, poi il lavoro chiesto: la stessa conversazione può avere anche una copia
        for s in sorted(sue, key=lambda s: (not s.get("pid"), s["id"] != a.get("lavoro"))):
            visto = s
            if s.get("pid") or not a.get("vivo"):
                esci(ok=True, id=s["id"], pid=s.get("pid"), claude=cl, stato=s.get("status") or s.get("state") or "", sid=adesso(s, lista), nascita=s.get("sessionId"))
    except subprocess.TimeoutExpired as e:
        guasto = "timed out dopo %d s" % e.timeout  # str(e) porta il percorso di claude: tagliato, perdeva il motivo
    except (OSError, subprocess.SubprocessError) as e:
        guasto = str(e)[:160]
    if not a.get("vivo") or time.monotonic() + 2 >= fine:
        break
    time.sleep(2)
if visto:
    esci(errore="la sessione %s non riparte" % visto["id"])
if not letto:
    esci(errore="claude agents non dà l'elenco: %s" % (guasto or "nessuna risposta"), nonLetto=True)
esci(ok=True, nessuno=True, claude=cl)
'''

# Su A: il progetto della sessione spostata nella sua scheda (cache/scheda/<sid>.json, la legge la sonda).
# Il registro per lavoro della macchina di partenza non viaggia: il lavoro qui ha un altro id (12/11/2026,
# Richiesta: "questa sessione è categorizzata senza progetto anche se dovrebbe essere su Volta").
# Dal 26/11/2026 (#6421) scrive solo attraverso hooks/scheda_file.py del plugin di Arturo (SCHEDA_FILE).
SEGNA = COMUNE + vs.SCHEDA_FILE + r'''
sf, perche = scheda_file()
if not sf:
    esci(errore=perche)
if a.get("spostata"):
    # la macchina di partenza: la conversazione ora vive altrove, la sonda la conta chiusa (#5537)
    ok, perche = sf.segna_spostata(a["sid"], a["spostata"])
elif a.get("progetto"):
    ok, perche = sf.imposta_progetto(a["sid"], a["progetto"], "teletrasporto", segni={"spostata": None})
else:
    ok, perche = sf.togli_spostata(a["sid"])
if not ok:
    esci(errore=perche)
esci(ok=True)
'''

# I tetti dello spostamento stanno in TETTI di tetti.js (fasi): lo spostamento lavora staccato, senza
# la scadenza del comando, e ogni passo ha il suo.
ATTESA_PACCO = vs.FASI["pacco"]


def esegui(nome, codice, dati, entrata=None, timeout=vs.ATTESA_AZIONE):
    """Lancia `codice` su `nome` ("qui" = questa macchina) con `dati` in base64; `entrata` va su stdin.
    Su un'altra macchina passa da vs.remoto(). Torna il JSON."""
    arg = base64.b64encode(json.dumps(dati).encode()).decode()
    try:
        if nome in (None, "", "qui"):
            rc, out, err = vs.lancia([sys.executable, "-c", codice, arg], timeout=timeout,
                                     entrata=entrata if entrata is not None else "")
        else:
            # compresso e senza commenti, come la SONDA: in base64 semplice PREPARA faceva 9984 caratteri, oltre
            # gli 8191 di una riga di cmd.exe, e uno Sposta da o verso Windows si fermava al primo passo
            avvio = "import base64,zlib;exec(zlib.decompress(base64.b64decode('%s')))" % base64.b64encode(
                zlib.compress(vs.senza_commenti(codice).encode(), 9)).decode()
            rc, out, err, py = vs.remoto(nome, avvio, [arg], attesa=timeout, entrata=entrata)
            if py is None:
                return {"errore": "nessun Python su %s" % nome}
    except vs.NonRisponde as e:
        return {"errore": str(e)[:200]}
    except subprocess.TimeoutExpired:
        return {"errore": "%s non ha risposto in %d s" % (vs.chi(nome), timeout)}
    except OSError as e:
        return {"errore": "%s non risponde: %s" % (vs.chi(nome), str(e)[:160])}
    try:
        return vs.leggi_json(out)
    except ValueError:
        return {"errore": vs.ultima_riga(out, err, rc)}


def controlla_git(gi):
    """Il motivo per non spostare, o None. File non salvati e commit non spinti viaggiano con la sessione
    (MODIFICHE e COMMIT); una HEAD staccata no, perché sull'altra macchina non c'è un ramo da preparare, e nemmeno
    un repository annidato nuovo: git ne elenca solo la cartella, e di là arrivava vuota (#6897)."""
    if not gi:
        return None
    if gi["ramo"] == "HEAD":
        return "la cartella non sta su un ramo (HEAD staccata)"
    if gi.get("annidati"):
        return ("%s è un repository dentro il repository, che git non porta: spostalo fuori o aggiungilo a .gitignore"
                % gi["annidati"][0].rstrip("/"))
    return None


def trova(nome, sid, vivo=False, lavoro=None):
    """La sessione `sid` in claude agents su `nome`, o il suo lavoro in background `lavoro`, che dopo una rotazione ha
    un'altra conversazione. Con `vivo` aspetta che riparta, fino a FASI["riparte"]."""
    if not vivo:
        return esegui(nome, TROVA, {"sid": sid, "lavoro": lavoro, "t": vs.FASI["agenti"]})
    return esegui(nome, TROVA, {"sid": sid, "lavoro": lavoro, "t": vs.FASI["agenti"], "vivo": True, "entro": vs.FASI["riparte"] - 5},
                  timeout=vs.FASI["riparte"])


def riprendi_su(nome, sid, cartella, titolo, prompt="", lavoro=None):
    """La stessa conversazione in background su `nome`: {id, attach, sessionId} oppure {errore}.

    Se la macchina ha già un lavoro di claude agents con questa conversazione (ci è già stata, o è la
    macchina di partenza), claude respawn lo riaccende: rilegge la trascrizione appena copiata e tiene il
    sessionId. claude --bg --resume, lì, farebbe una sessione nuova con un altro sessionId (provato il
    12/11/2026). Su una macchina dove la conversazione non è mai stata, claude --bg --resume.
    `prompt`: il messaggio con cui riparte un turno interrotto; respawn non ne porta, e allora si prova prima
    claude --bg --resume anche dove il lavoro c'è. `lavoro`: l'id del lavoro di partenza. Una sessione ruotata
    e ferma non si trova per sessionId, e senza l'id restava spenta (#7391, 11/12/2026).
    `accesa` accanto all'errore (#7885): all'arrivo la conversazione girava già prima di provare. Non l'ha accesa Sposta,
    e chi chiama non la ferma."""
    prima = trova(nome, sid)
    if prima.get("errore"):
        return {"errore": prima["errore"]}
    if prima.get("pid") and not lavoro:
        return {"errore": "non la riavvio: è già accesa", "accesa": True}
    suo = lavoro if prima.get("nessuno") else prima["id"]
    nata = {}
    if prompt or not suo:
        # il nome solo su un lavoro nuovo: un'opzione in più su uno che c'è ne farebbe una copia
        nata = vs.nasci(nome, prompt, None, cartella, riprendi=sid, titolo=None if suo else titolo, stessa=True, lavoro=suo)
        if nata.get("errore") and not str(nata["errore"]).startswith("è partita"):
            if not suo:
                return {"errore": nata["errore"]}
            nata = {}
    if suo and not nata:
        r = vs.azione(nome, "respawn", suo, regola="ripresa")
        if r.get("errore"):
            return dict({"errore": "claude respawn: %s" % r["errore"]}, **({"accesa": True} if r.get("viva") and not prompt else {}))
    viva = trova(nome, sid, vivo=True, lavoro=suo)
    if viva.get("errore") or viva.get("nessuno"):
        if nata.get("id") and nata.get("attach"):  # ripartita come copia, con un altro sessionId
            return {"id": nata["id"], "attach": nata["attach"], "sessionId": nata.get("sessionId") or sid}
        return {"errore": viva.get("errore") or "claude agents non la elenca"}
    voce = {"questa": nome in (None, "", "qui"), "claude": viva["claude"]}
    if not voce["questa"]:
        m = next((x for x in (vs.macchine() or []) if x["nome"] == nome), None)
        voce["target"] = m["target"] if m else nome
    return {"id": viva["id"], "attach": vs.argv_attach(voce, viva["id"]), "sessionId": sid}


def turno(da, sid, lavoro=None):
    """Lo stato del turno della sessione `sid` su `da`: {"aMeta": True} se lavora o aspetta un permesso, cioè se
    claude stop la interrompe, e in `sid` la conversazione che ha adesso. Uno stato che non si legge (la macchina
    non risponde, claude agents cade) è un rifiuto con `nonLetto`: Volta riprova, per un numero limitato di volte (#6110)."""
    ora = trova(da, sid, lavoro=lavoro)
    if ora.get("errore"):
        return {"errore": "non so se lavora su %s (%s): riprovo" % (vs.chi(da), str(ora["errore"])[:140]),
                "lavora": True, "nonLetto": True}
    return {"aMeta": vs.stato({"status": ora.get("stato")}) == "lavora" or ora.get("stato") == "waiting", "sid": ora.get("sid") or sid}


# Il messaggio con cui riparte su A una sessione interrotta a metà turno (11/12/2026).
MESSAGGIO = ("[Spostamento] La persona ha spostato subito questa sessione da %(da)s a %(a)s. Il turno si è interrotto e i "
             "processi in background di prima non girano più. Qui i progetti stanno in %(base)s.%(git)s Prima scrivi "
             "l'handoff del progetto: cosa stavi facendo, cosa è fatto, cosa manca. Poi riprendi il lavoro da dove era. "
             "Un'azione che esce (push, invio) può essere già partita: controlla prima di rifarla.")
INDIETRO = ("[Spostamento] La persona voleva spostare questa sessione su %s, ma lo spostamento non è riuscito. Il turno si "
            "è interrotto: controlla lo stato e riprendi il lavoro da dove era.")


def messaggio(da, a, pronto, gi):
    git = ""
    if gi and pronto.get("top"):
        git = " Il tuo lavoro sta in %s, ramo %s" % (pronto["top"], gi["ramo"])
        git += ": entra lì con EnterWorktree e path." if gi.get("worktree") else "."
    return MESSAGGIO % {"da": vs.chi(da), "a": vs.chi(a), "base": pronto.get("base") or pronto["cartella"], "git": git}


def prepara(da, a, letto):
    """I controlli su ciò che LEGGI ha letto e la cartella pronta su A: la risposta di PREPARA, o {errore}."""
    if (letto.get("peso") or 0) > PACCO_MAX:
        return {"errore": "la conversazione pesa %d MB compressa: hc exec ne porta al più %d fra due macchine, e la "
                          "sessione resta su %s" % (-(-letto["peso"] // 1048576), PACCO_MAX // 1048576, vs.chi(da))}
    gi = letto.get("git")
    motivo = controlla_git(gi)
    if motivo:
        return {"errore": motivo}
    bundle = None
    if gi and gi.get("remoto") != gi["testa"]:
        commit = esegui(da, COMMIT, {"top": gi["top"], "ramo": gi["ramo"]}, timeout=ATTESA_PACCO)
        if commit.get("errore"):
            return {"errore": commit["errore"]}
        bundle = commit.get("bundle")
        if bundle and len(bundle) > PACCO_MAX:
            return {"errore": "i commit non spinti pesano %d MB: troppo per hc exec, spingili su origin e riprova"
                              % -(-len(bundle) // 1048576)}
    return esegui(a, PREPARA, {"rel": letto["rel"], "git": gi, "nome": vs.chi(a), "bundle": bool(bundle),
                               "clone": vs.FASI["clone"]}, entrata=bundle, timeout=vs.FASI["prepara"])


def gia_aperta(da, a, sid):
    """L'errore se su A la conversazione è già accesa, o se non si sa; None se è libera."""
    la = trova(a, sid)
    if la.get("errore"):
        return {"errore": "non so se su %s è già aperta (%s); resta su %s" % (vs.chi(a), str(la["errore"])[:140], vs.chi(da))}
    if la.get("pid"):
        return {"errore": "su %s questa conversazione è già aperta: chiudila lì e riprova; resta su %s" % (vs.chi(a), vs.chi(da))}
    return None


def sposta(da, a, id_lavoro, sid, cartella, progetto=None, titolo=None):
    """Lo spostamento, con le eccezioni non previste (12/12/2026). Prima le prendeva solo main(), con un errore
    secco: dopo claude stop la sessione restava ferma su DA, e la cartella su A sporca. Ora un'eccezione dopo
    lo stop passa da torna() come gli errori previsti. Dopo la ripresa su A la sessione vive là, e l'eccezione
    arriva come avviso. Un'eccezione dentro torna() non dice dove sia la sessione: `nonSiSa`."""
    stato = {}
    try:
        return _sposta(da, a, id_lavoro, sid, cartella, progetto, titolo, stato)
    except Exception as e:
        perche = ("lo spostamento è caduto: %s" % e)[:200]
        if "fatto" in stato:
            return dict(stato["fatto"], avviso=perche)
        if "torna" not in stato:
            raise
        if stato.get("tornando"):
            return {"errore": perche + "; guarda fra le sessioni dove è rimasta", "nonSiSa": True}
        # anche il torna() lanciato da qui può cadere (12/12/2026): prima l'eccezione usciva da sposta(), e
        # arrivava a Volta come errore secco, senza nonSiSa
        try:
            return stato["torna"](perche, partita=stato.get("partita", False))
        except Exception as e2:
            return {"errore": ("%s; il ritorno è caduto: %s" % (perche, e2))[:300] + "; guarda fra le sessioni dove è rimasta",
                    "nonSiSa": True}


def _sposta(da, a, id_lavoro, sid, cartella, progetto, titolo, stato):
    for x in (id_lavoro, sid):
        if not vs.ID.fullmatch(x or ""):
            return {"errore": "id di sessione non valido"}
    if (da or "qui") == (a or "qui"):
        return {"errore": "la sessione è già su %s" % vs.chi(a)}
    if not cartella:
        return {"errore": "non so in che cartella gira la sessione"}
    ora = turno(da, sid, id_lavoro)
    if ora.get("errore"):
        return ora
    a_meta = ora["aMeta"]
    for _ in range(GIRI_CONVERSAZIONE):
        # La conversazione che la sessione ha adesso (#7885): dopo una rotazione l'elenco di Volta può dire quella di prima, e
        # claude stop ferma il lavoro, qualunque conversazione abbia.
        sid = ora["sid"]
        letto = esegui(da, LEGGI, {"cartella": cartella, "sid": sid})
        if letto.get("errore"):
            return {"errore": letto["errore"]}
        # Una copia già accesa all'arrivo (#7885): Sposta le cambiava la trascrizione sotto, e tornando indietro la fermava. Si
        # guarda prima di preparare la cartella, che è quella dove lavora (#8042), e di nuovo dopo, che possono essere minuti.
        occupato = gia_aperta(da, a, sid)
        if occupato:
            return occupato
        pronto = prepara(da, a, letto)
        if pronto.get("errore"):
            return {"errore": pronto["errore"]}
        occupato = gia_aperta(da, a, sid)
        if occupato:
            return occupato
        # Preparare la cartella dura anche minuti: nel frattempo un turno può essere partito o finito, o la conversazione
        # può essere ruotata.
        ora = turno(da, sid, id_lavoro)
        if ora.get("errore"):
            return ora
        a_meta = a_meta or ora["aMeta"]
        if ora["sid"] == sid:
            break
    else:
        return {"errore": "la sessione cambia conversazione mentre la preparo: resta su %s, riprova fra poco" % vs.chi(da)}
    gi = letto.get("git")
    # Da qui la sessione si ferma: ogni errore la riprende su DA.
    fermata = vs.azione(da, "stop", id_lavoro)
    if fermata.get("errore"):
        # Una sessione già ferma risponde con un errore, e si va avanti. Se ha ancora un processo, lo stop
        # non l'ha fermata: portarla avanti la lascerebbe viva su due macchine (#5574, 14/11/2026).
        ora = trova(da, sid, lavoro=id_lavoro)
        if ora.get("errore") or ora.get("pid"):
            return {"errore": "claude stop non ferma la sessione su %s: %s; resta lì" % (vs.chi(da), fermata["errore"])}
    applicato = False  # APPLICA è andato: da qui un errore deve anche pulire la cartella su A (#7323)

    def torna(perche, partita=False):
        # `partita`: la ripresa su A è stata lanciata. Una copia partita in ritardo vivrebbe su due macchine
        # con quella di DA: si ferma, e se su A non si legge la sessione non si riapre su DA (rev-5/12 n.20).
        stato["tornando"] = True
        if partita:
            la = trova(a, sid)
            if la.get("errore"):
                return {"errore": "%s; su %s non so se è ripartita (%s), e non la riapro su %s: guarda fra le sessioni "
                                  "dove è rimasta" % (perche, vs.chi(a), str(la["errore"])[:120], vs.chi(da)), "nonSiSa": True}
            if not la.get("nessuno"):
                vs.azione(a, "stop", la["id"])
                accesa = spegni_partenza(a, la["id"], sid)
                if accesa:
                    return {"errore": "%s; %s, e non la riapro su %s" % (perche, accesa, vs.chi(da)), "nonSiSa": True}
        if applicato:
            # come la pulizia della partenza: se là un'altra sessione lavora o la cartella è cambiata, non si tocca (#7598)
            sg = esegui(a, SGOMBRA, {"top": gi["top"], "sid": sid, "impronta": mod["impronta"], "sessione": sid, "voci": True,
                                     "t": vs.FASI["agenti"]}, entrata=json.dumps(mod.get("voci") or []), timeout=ATTESA_PACCO)
            if sg.get("errore"):
                perche += "; su %s le modifiche arrivate restano nella cartella (%s)" % (vs.chi(a), sg["errore"])
            elif sg.get("messo"):
                perche += "; su %s le modifiche arrivate sono nello stash volta-sposta-%s" % (vs.chi(a), sid[:8])
        r = riprendi_su(da, sid, cartella, titolo, INDIETRO % vs.chi(a) if a_meta else "", id_lavoro)
        dove = "riaperta su %s" % vs.chi(da) if not r.get("errore") else "e non si riapre su %s: %s" % (vs.chi(da), r["errore"])
        return {"errore": "%s; la sessione è %s" % (perche, dove)}
    stato["torna"] = torna
    if a_meta:
        # il turno interrotto può aver fatto un commit o cambiato ramo dopo la prima lettura
        letto = esegui(da, LEGGI, {"cartella": cartella, "sid": sid})
        if letto.get("errore"):
            return torna(letto["errore"])
        prima, nuovo = gi, letto.get("git")
        gi = nuovo
        if [(prima or {}).get(k) for k in ("top", "ramo", "testa")] != [(gi or {}).get(k) for k in ("top", "ramo", "testa")]:
            pronto = prepara(da, a, letto)
            if pronto.get("errore"):
                return torna(pronto["errore"])
    # Una cartella che claude --bg rifiuta su A (un worktree non fidato): conversazione e ripresa vanno nella
    # base dei progetti, e la sessione rientra nel worktree da sé (#7391).
    dove, progetti = pronto["cartella"], pronto["progetti"]
    if pronto.get("base") and pronto["base"] != dove and vs.nasci(a, cartella=dove, verifica=True).get("fidata") is False:
        dove, progetti = pronto["base"], pronto["progetti_base"]
    mod = None
    if gi:
        # a sessione ferma il lavoro non cambia più: adesso si legge quello non salvato
        mod = esegui(da, MODIFICHE, {"top": gi["top"], "testa": gi["testa"], "limite": LIMITE_MODIFICHE}, timeout=ATTESA_PACCO)
        if mod.get("errore"):
            return torna("non leggo le modifiche non salvate su %s: %s" % (vs.chi(da), mod["errore"]))
        if not mod.get("vuoto"):
            messe = esegui(a, APPLICA, {"top": gi["top"], "testa": gi["testa"], "impronta": mod["impronta"], "sid": sid},
                           entrata=json.dumps({"diff": mod["diff"], "nuovi": mod["nuovi"], "voci": mod.get("voci")}), timeout=ATTESA_PACCO)
            if messe.get("errore"):
                return torna("le modifiche non salvate non arrivano su %s: %s" % (vs.chi(a), messe["errore"]))
            applicato = True
    pacco = esegui(da, PACCO, {"trascrizione": letto["trascrizione"], "sid": sid}, timeout=ATTESA_PACCO)
    if pacco.get("errore") or not pacco.get("pacco"):
        return torna("non leggo la conversazione su %s: %s" % (vs.chi(da), pacco.get("errore") or "pacco vuoto"))
    scarico = esegui(a, SCARICA, {"sid": sid, "progetti": progetti, "t": vs.FASI["agenti"], "ripresa": pacco.get("ripresa") or []}, entrata=pacco["pacco"], timeout=ATTESA_PACCO)
    if scarico.get("errore") or scarico.get("byte") != pacco["byte"]:
        return torna("la conversazione non arriva intera su %s: %s" % (vs.chi(a), scarico.get("errore") or "%s byte su %s" % (scarico.get("byte"), pacco["byte"])))
    # La ripresa parte dalla cartella della trascrizione, anche per una sessione che lavora in un worktree:
    # claude --bg parte solo da una cartella fidata per nome, e un worktree non lo è mai ("Workspace not
    # trusted", provato il 17/11/2026 su 2.1.317, anche con la base dei progetti fidata). Il worktree c'è già
    # su A (PREPARA), e la sessione ci rientra con EnterWorktree e path, che dalla base funziona (#5875).
    stato["partita"] = True
    nata = riprendi_su(a, sid, dove, titolo, messaggio(da, a, pronto, gi) if a_meta else "")
    if nata.get("accesa"):
        # accesa là un attimo fa, con la conversazione appena arrivata: né la fermo né ne accendo un'altra (#7885)
        return {"errore": "su %s qualcuno l'ha già aperta: continua lì" % vs.chi(a), "nonSiSa": True}
    if nata.get("errore"):
        return torna("non riparte su %s: %s" % (vs.chi(a), nata["errore"]), partita=True)
    fatto = stato["fatto"] = {"id": nata["id"], "sessionId": nata.get("sessionId") or sid, "attach": nata["attach"], "macchina": a or "qui", "cartella": dove}
    # Su A col progetto di prima: fonte "teletrasporto", forte per la sonda (FORTI) e senza il segno di
    # /inizio che Cambia progetto lascia e che farebbe scrivere /inizio nella sessione appena spostata; e
    # via il segno di una partenza vecchia, se la conversazione torna dove era già stata.
    avvisi = []
    perche = segna(a, {"sid": nata.get("sessionId") or sid, "progetto": progetto})
    if perche:
        avvisi.append("su %s la sessione non ha il segno del progetto (%s)" % (vs.chi(a), perche))
    # Su DA la copia ferma resta "done" anche dopo claude stop, e la sonda la darebbe addormentata: il
    # clic la riprenderebbe lì, con due copie vive della stessa conversazione (#5537, 13/11/2026).
    perche = segna(da, {"sid": sid, "spostata": a or "qui"})
    if perche:
        avvisi.append("su %s la copia ferma non è segnata come spostata (%s): non riaprirla da lì" % (vs.chi(da), perche))
    accesa = spegni_partenza(da, id_lavoro, sid)
    if accesa:
        avvisi.append(accesa)
    # Da spenta una sessione ruotata torna in elenco con la conversazione di nascita (#7885): il segno serve anche lì, o la
    # riga resta e un clic la riaccende su DA
    nascita = trova(da, sid, lavoro=id_lavoro).get("nascita")
    if nascita and nascita != sid:
        segna(da, {"sid": nascita, "spostata": a or "qui"})
    if mod and not mod.get("vuoto") and accesa:
        # una partenza accesa, o che non si legge, può lavorare ancora su quei file: non si toccano (#8042)
        avvisi.append("su %s le modifiche portate restano anche nella cartella di partenza" % vs.chi(da))
    elif mod and not mod.get("vuoto"):
        # il lavoro portato su A, su DA va nello stash (12/12/2026): la cartella torna pulita per il ritorno
        sg = esegui(da, SGOMBRA, {"top": gi["top"], "sid": sid + "-partenza", "impronta": mod["impronta"], "sessione": sid,
                                  "t": vs.FASI["agenti"]}, timeout=ATTESA_PACCO)
        if sg.get("errore"):
            avvisi.append("su %s le modifiche portate restano anche nella cartella di partenza (%s)" % (vs.chi(da), sg["errore"]))
        elif sg.get("messo"):
            # lo stash prende tutta la cartella, anche i file non salvati di un programma che non è una sessione:
            # chi li cerca deve sapere dove sono finiti (12/12/2026)
            avvisi.append("su %s il lavoro non salvato della cartella di partenza è nello stash volta-sposta-%s-partenza"
                          % (vs.chi(da), sid))
    # La sessione vive già su A: un errore farebbe riaprire a Volta la scheda di partenza, e la
    # conversazione tornerebbe viva su due macchine. Il segno mancato arriva come avviso (#5635).
    return dict(fatto, avviso="; ".join(avvisi)) if avvisi else fatto


PAUSA_PARTENZA = 3
GIRI_PARTENZA = 3
GIRI_CONVERSAZIONE = 3  # quante volte si prepara l'arrivo, se la conversazione ruota intanto


def spegni_partenza(da, id_lavoro, sid):
    """L'ultimo passo di uno spostamento riuscito (#5875): sulla macchina di partenza la copia della
    conversazione non deve avere un processo. Un claude attach aperto da un'altra finestra di Volta (o da un
    Terminale) riaccende la sessione dopo claude stop, e la conversazione vivrebbe su due macchine. Qui si
    guarda GIRI_PARTENZA volte, a PAUSA_PARTENZA secondi, e una copia riaccesa si ferma di nuovo: il segno
    "spostata" appena scritto la fa chiudere alla sonda di ogni finestra, che stacca il suo aggancio.
    None se la partenza è spenta, altrimenti l'avviso. Una partenza che non si legge non vale spenta (#6110):
    l'avviso lo dice."""
    for giro in range(GIRI_PARTENZA):
        ora = trova(da, sid, lavoro=id_lavoro)
        if ora.get("errore"):
            return "su %s non so se la copia di partenza è spenta (%s): controlla da lì" % (vs.chi(da), str(ora["errore"])[:120])
        if ora.get("nessuno") or not ora.get("pid"):
            return None
        vs.azione(da, "stop", ora.get("id") or id_lavoro)
        time.sleep(PAUSA_PARTENZA)
    ora = trova(da, sid, lavoro=id_lavoro)
    if ora.get("errore"):
        return "su %s non so se la copia di partenza è spenta (%s): controlla da lì" % (vs.chi(da), str(ora["errore"])[:120])
    if ora.get("pid"):
        return "su %s la copia di partenza si riaccende ancora (un aggancio aperto altrove?): chiudila da lì" % vs.chi(da)
    return None


def segna(nome, dati):
    """SEGNA su `nome`, con un secondo tentativo (#5635): None se il segno è scritto, altrimenti il motivo."""
    r = {}
    for _ in range(2):
        r = esegui(nome, SEGNA, dati)
        if r.get("ok"):
            return None
    return r.get("errore") or "nessuna risposta"


@contextlib.contextmanager
def uno_per_volta():
    """Uno spostamento alla volta su questo computer (#8042): vero se tocca a chi chiama. Volta smette di aspettare dopo 25
    minuti e passa al prossimo della coda, ma lo spostamento di prima può lavorare ancora nello stesso repository. Il lock
    del sistema dura quanto il processo. Se il file non si può scrivere si va avanti, come prima."""
    fd, mio = None, True
    try:
        d = vs.registro.cartella()
        os.makedirs(d, exist_ok=True)
        fd = os.open(os.path.join(d, "sposta.lock"), os.O_CREAT | os.O_RDWR, 0o600)
    except OSError:
        pass
    try:
        if fd is not None:
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                mio = False
        yield mio
    finally:
        if fd is not None:
            os.close(fd)


# `lavora` e `nonLetto`: la coda di Volta riprova ogni minuto per un po', poi lo dice (riprovaSposta di sessioni.js)
IN_CORSO = {"errore": "uno spostamento di prima non è ancora finito: riprovo", "lavora": True, "nonLetto": True}


def scrivi_esito(f, d):
    """L'esito di uno spostamento staccato, scritto con una rinomina: chi legge vede il file intero o niente."""
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
    tmp = "%s.%d.tmp" % (f, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=True)
    os.replace(tmp, f)


def stacca(argv):
    """Rilancia questo spostamento staccato da chi l'ha chiesto (13/11/2026): Volta aspettava la risposta
    di exec, che Herdr ferma a 10 minuti mentre uno spostamento ne può chiedere di più; lo script restava
    a girare da solo, Volta non apriva la scheda nuova e la coda partiva con lo spostamento dopo. Il figlio
    ha VOLTA_SPOSTA_FIGLIO e scrive l'esito nel file di --esito; qui si risponde subito {"avviato"}."""
    nulla = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    env = dict(os.environ, VOLTA_SPOSTA_FIGLIO="1")
    cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "volta_sonda.py"), "sposta"] + argv
    if os.name == "nt":
        # fuori dal job di chi chiama, se il job lo permette; altrimenti staccato e basta. CREATE_NO_WINDOW e
        # mai DETACHED_PROCESS: senza console ogni figlio (hc, claude, python) apriva una finestra di
        # Terminale, 18 in un solo spostamento (16/12/2026, VM63)
        for flag in (0x01000000 | 0x08000000 | 0x00000200, 0x08000000 | 0x00000200):
            try:
                subprocess.Popen(cmd, env=env, creationflags=flag, **nulla)
                return True
            except OSError:
                continue
        return False
    subprocess.Popen(cmd, env=env, start_new_session=True, **nulla)
    return True


def main(argv):
    opz = {}
    resto = []
    i = 0
    while i < len(argv):
        if argv[i] in ("--cartella", "--progetto", "--titolo", "--esito") and i + 1 < len(argv):
            opz[argv[i][2:]] = argv[i + 1]
            i += 2
        elif argv[i] == "--controlla":
            opz["controlla"] = True
            i += 1
        else:
            resto.append(argv[i])
            i += 1
    if len(resto) != 4 or any(x.startswith("--") for x in resto):
        print("uso: volta_sonda.py sposta <da> <a> <id> <sessionId> --cartella <dir> [--progetto <slug>] [--titolo <nome>] [--esito <file>] [--controlla]")
        return 2
    if opz.get("controlla"):
        # Solo il controllo, prima che Volta chiuda le schede (#5635): {"ok"} anche per un turno in corso, che si
        # interrompe (11/12/2026), {"lavora", "nonLetto"} per un turno che non si legge (#6110), {"errore", "certo"} per un
        # errore che un nuovo tentativo non cambia: Volta non lo rimette in coda (#6126).
        if not vs.ID.fullmatch(resto[3] or ""):
            print(json.dumps({"errore": "id di sessione non valido", "certo": True}))
            return 1
        with uno_per_volta() as mio:
            pass
        ora = turno(resto[0], resto[3], resto[2]) if mio else IN_CORSO
        print(json.dumps(ora if ora.get("errore") else {"ok": True}, ensure_ascii=True))
        return 0
    f = opz.get("esito")
    if f and not os.environ.get("VOLTA_SPOSTA_FIGLIO"):
        scrivi_esito(f, {"finito": False, "da": time.time()})
        if not stacca(argv):
            scrivi_esito(f, {"finito": True, "errore": "non riesco a far partire lo spostamento staccato"})
            print(json.dumps({"errore": "non riesco a far partire lo spostamento staccato"}))
            return 1
        print(json.dumps({"avviato": True, "esito": f}))
        return 0
    try:
        finto = os.environ.get("VOLTA_SPOSTA_FINTO")  # solo per le prove: {"dorme": s, "esito": {...}} o {"rompi": true}
        with uno_per_volta() as mio:
            if not mio:
                esito = IN_CORSO
            elif finto:
                f_ = json.loads(finto)
                time.sleep(float(f_.get("dorme") or 0))
                if f_.get("rompi"):
                    raise RuntimeError("rotto per prova")
                esito = f_.get("esito") or {}
            else:
                esito = sposta(resto[0], resto[1], resto[2], resto[3], opz.get("cartella"), opz.get("progetto"), opz.get("titolo"))
    except Exception as e:  # il file d'esito deve dire finito anche quando lo spostamento cade
        esito = {"errore": ("lo spostamento è caduto: %s" % e)[:200]}
    if f:
        scrivi_esito(f, dict(esito, finito=True))
    print(json.dumps(esito, ensure_ascii=True))
    return 0 if "errore" not in esito else 1
