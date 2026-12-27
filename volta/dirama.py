#!/usr/bin/env python3
"""Porta subito l'ultima versione del mod su ogni Volta della rete, poi dice cosa gira su ognuna.

  python3 volta/dirama.py [--solo NOME] [--json] [--senza-tag] [--senza-tester] [--nuovi-firmatari]

Pubblicare il mod vuol dire lanciare questo script (#6244, 21/11/2026): un push sul ramo `volta` da solo
non arriva più alle macchine. Prima di diramare lo script mette sulla punta di origin/volta il tag annotato
`volta-mod-<N>`, firmato SSH con ~/.ssh/volta-rilasci, con N uno più dell'ultimo del remoto, e lo pubblica.
Se l'ultimo tag è già sulla punta non firma niente. Dal 16/12/2026 (#7404) il tag vale per tutto il repository, non
solo per arturo/: la build della notte e i tester partono dall'ultima versione firmata. Si ferma (exit 3) se i file
di questo checkout non sono identici a quelli della punta (indietro o con commit non pubblicati), se la
chiave non è nei firmatari della copia di Volta installata qui (firme/volta.allowed_signers), o se la punta
aggiunge firmatari che quella copia non ha: questi passano solo con --nuovi-firmatari (#7248, 6/12/2026).
Una macchina senza chiave (la macchina Windows) non firma e dirama l'ultimo tag. --senza-tag salta la firma.

Dopo una prova pubblicata sul ramo `volta` non si aspetta il controllo orario (12/11/2026: "ogni
volta che facciamo dei test, diramali a tutti i volta della rete"). Le macchine sono questa più quelle di
`hc machine ls`; su ognuna gira `volta_mod.py controlla --forza`, che non aspetta le ore di un mod
installato a mano. Uno script di prima non conosce --forza: allora il programma scarica il ramo con lo
`scarica()` di quello script, installa da lì (arriva anche lo script nuovo) e rilancia il controllo forzato.
Una macchina che non risponde si dice e non ferma le altre.

Poi lo stesso mod va ai tester (24/11/2026: i tester restavano indietro fino alle 6:30 del giorno
dopo). Sulla prima macchina raggiunta che ha la build del canale (~/volta-canale) e il clone
~/src/volta-celeste, il clone va all'ultima versione firmata (volta/firmato.py) e gira volta/pubblica-beta.py, lo
stesso del LaunchAgent delle 6:30. Una macchina senza canale si salta. Il passo non gira con --solo (un giro
parziale) e con --senza-tester. Il LaunchAgent delle 6:30 resta: porta ai tester anche la build nuova.

Exit 0 se tutte le macchine raggiunte hanno lo stesso commit e i tester sono allineati, 1 se i commit sono
diversi o una macchina raggiunta non si aggiorna (la riga dice ERRORE e il motivo), 2 se una macchina non risponde, 4 se le macchine sono a posto e la pubblicazione per i tester no.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RAMO = "volta"
CHIAVE = Path(os.environ.get("VOLTA_CHIAVE_FIRMA") or Path.home() / ".ssh" / "volta-rilasci")
FIRMATARI = "arturo/firme/volta.allowed_signers"
TAG = re.compile(r"^refs/tags/(volta-mod-([1-9][0-9]*))$")
TENTATIVI = 3   # due sessioni che firmano insieme: chi arriva seconda prende il numero dopo


# Gli esiti di volta_mod.py con cui una macchina raggiunta resta alla versione di prima, col motivo in mod-stato.json (#7822).
NON_A_POSTO = ("errore", "rifiutato", "compromesso")


class Fermo(Exception):
    """La firma non si può fare e non si deve diramare."""


def corri(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, timeout=120)


def g(*args: str, check: bool = True) -> str:
    r = corri(*args)
    if check and r.returncode != 0:
        raise Fermo("git %s: %s" % (" ".join(args[:2]), (r.stderr or r.stdout).strip()[-300:]))
    return r.stdout.strip() if r.returncode == 0 else ""


def tag_remoti() -> list:
    out = g("ls-remote", "--tags", "origin", "volta-mod-*")
    return sorted((int(m.group(2)), m.group(1)) for m in (TAG.match(r.split()[-1]) for r in out.splitlines() if r.split()) if m)


def firmatari_installati() -> Path:
    """I firmatari della copia di Volta installata su questa macchina, già verificata da volta_mod.py: la sola fonte
    di fiducia per firmare (#7248). La punta del ramo può portare una chiave spinta da chi non firma."""
    app = Path(os.environ.get("HERDR_APP_HOME") or Path.home() / ".config" / "herdr-app")
    return Path(os.environ.get("VOLTA_FIRME") or app / "firme") / "volta.allowed_signers"


def chiavi(testo: str) -> dict:
    """Le righe di allowed_signers per chiave pubblica (tipo e corpo), senza commenti."""
    out = {}
    for riga in testo.splitlines():
        parti = riga.split()
        if not parti or parti[0].startswith("#"):
            continue
        for i, p in enumerate(parti[:-1]):
            if p.startswith(("ssh-", "ecdsa-", "sk-")):
                out[p + " " + parti[i + 1]] = riga.strip()
                break
    return out


def firma_tag(nuovi_firmatari: bool = False) -> str:
    """Il tag del mod che le macchine prenderanno: quello nuovo firmato qui, o l'ultimo se non serve o se questa
    macchina non firma. Fermo quando firmare sarebbe sbagliato. nuovi_firmatari (--nuovi-firmatari) è la conferma
    esplicita di una chiave che la punta aggiunge ai firmatari installati qui."""
    g("fetch", "--quiet", "origin", RAMO, "+refs/tags/volta-mod-*:refs/tags/volta-mod-*")
    punta = g("rev-parse", "origin/" + RAMO)
    albero = g("rev-parse", "origin/%s:arturo" % RAMO)
    # Si firma solo ciò che questo checkout ha davanti, identico. Un checkout indietro firmerebbe commit mai
    # visti qui, spinti magari da chi non ha la chiave (#7248); uno con commit suoi non pubblicati non è la punta.
    # Tutto il repository, non solo arturo/: dalla versione firmata partono la build e gli script della notte (#7404).
    if g("rev-parse", "HEAD^{tree}") != g("rev-parse", punta + "^{tree}"):
        if corri("merge-base", "--is-ancestor", "HEAD", punta).returncode == 0:
            raise Fermo("questo checkout è indietro rispetto a origin/%s: prima git pull, guarda cosa cambia "
                        "(git diff HEAD origin/%s), poi rilancia" % (RAMO, RAMO))
        raise Fermo("i commit di questo checkout non sono sul ramo %s: prima git push origin HEAD:%s" % (RAMO, RAMO))
    elenco = tag_remoti()
    if elenco and g("rev-parse", "refs/tags/%s^{commit}" % elenco[-1][1], check=False) == punta:
        return elenco[-1][1]
    if not CHIAVE.is_file():
        print("FIRMA: questa macchina non firma (manca %s): dirama l'ultimo tag" % CHIAVE, file=sys.stderr)
        return elenco[-1][1] if elenco else ""
    pubblica = " ".join((CHIAVE.with_name(CHIAVE.name + ".pub").read_text(encoding="utf-8").split() + ["", ""])[:2])
    installati = firmatari_installati()
    if not installati.is_file():
        raise Fermo("manca %s: senza la copia installata dei firmatari questa macchina non firma (installa Volta qui)"
                    % installati)
    fidati = chiavi(installati.read_text(encoding="utf-8"))
    if pubblica not in fidati:
        raise Fermo("la chiave %s non è in %s installato qui: questa macchina non può firmare il mod" % (CHIAVE, installati))
    firmatari = g("show", "%s:%s" % (punta, FIRMATARI))
    nuove = [r for k, r in chiavi(firmatari).items() if k not in fidati]
    if nuove and not nuovi_firmatari:
        raise Fermo("la punta di origin/%s aggiunge firmatari che la copia installata non ha: %s. Se li hai messi tu, "
                    "rilancia con --nuovi-firmatari" % (RAMO, "; ".join(r.split()[0] for r in nuove)))
    if nuove:
        print("FIRMA: firmatari nuovi confermati: %s" % "; ".join(r.split()[0] for r in nuove), file=sys.stderr)
    with tempfile.NamedTemporaryFile("w", suffix=".allowed_signers", delete=False, encoding="utf-8") as f:
        f.write(firmatari + "\n")
    try:
        for _ in range(TENTATIVI):
            n = (elenco[-1][0] if elenco else 0) + 1
            nome = "volta-mod-%d" % n
            g("tag", "-d", nome, check=False)
            g("-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(CHIAVE), "tag", "-s", "-m",
              "%s\n\nmod arturo/ %s dal commit %s del ramo %s" % (nome, albero[:7], punta[:7], RAMO), nome, punta)
            g("-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=" + f.name, "verify-tag", nome)
            if corri("push", "--quiet", "origin", "refs/tags/" + nome).returncode == 0:
                print("FIRMA: %s firmato e pubblicato sul commit %s" % (nome, punta[:7]), file=sys.stderr)
                return nome
            g("tag", "-d", nome, check=False)
            elenco = tag_remoti()   # un'altra sessione ha preso quel numero
        raise Fermo("non riesco a pubblicare il tag dopo %d tentativi" % TENTATIVI)
    finally:
        os.unlink(f.name)

# Il programma che gira su ogni macchina, passato a Python su stdin: niente file da copiare prima.
PROGRAMMA = r'''
import importlib.util, json, os, subprocess, sys, time
from pathlib import Path
app = Path(os.environ.get("HERDR_APP_HOME") or Path.home() / ".config" / "herdr-app")
vm = app / "volta_mod.py"
# Via hc exec il PATH è quello di ssh, senza Homebrew: gh non si trova (26/11/2026). Le cartelle vanno davanti,
# come in PROGRAMMA_TESTER: in coda vince una copia vecchia di git o gh nel PATH di ssh (#6737).
env = dict(os.environ)
env["PATH"] = os.pathsep.join([str(Path.home() / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin", env.get("PATH", "")])
def lancia(*a):
    # Uno scadere diventa un passo che lo dice: un traceback qui farebbe perdere il JSON dell'esito (rev-5/12 n.32).
    tetto = float(os.environ.get("VOLTA_DIRAMA_TETTO") or 500)
    try:
        r = subprocess.run([sys.executable, str(vm), *a], capture_output=True, text=True, timeout=tetto, env=env)
    except subprocess.TimeoutExpired:
        return 124, "volta_mod.py %s non ha finito in %d s" % (" ".join(a), tetto)
    return r.returncode, (r.stdout + r.stderr).strip()
def stato_qui():
    try:
        return json.loads(lancia("stato")[1])
    except ValueError:
        return {}
if not vm.is_file():
    print(json.dumps({"errore": "volta_mod.py non c'è: Volta non è installata qui"}))
    sys.exit(0)
passi = []
rc, out = lancia("controlla", "--forza")
passi.append(out.splitlines()[-1] if out else "")
# Su macOS, via ssh, gh non legge il portachiavi e git non entra su GitHub. Il LaunchAgent del mod gira nella
# sessione grafica, dove il portachiavi è aperto: lo si fa partire e si aspetta il suo esito (26/11/2026).
if "could not read Username" in out and sys.platform == "darwin":
    prima = stato_qui().get("controllato") or 0
    k = subprocess.run(["launchctl", "kickstart", "-k", "gui/%d/org.stellakamikaze.volta.mod" % os.getuid()],
                       capture_output=True, text=True, env=env, timeout=30)
    if k.returncode != 0:
        passi.append("LaunchAgent non partito: " + ((k.stderr or k.stdout).strip().splitlines() or [""])[-1])
    else:
        fine = time.time() + float(os.environ.get("VOLTA_DIRAMA_ATTESA") or 180)
        while time.time() < fine:
            time.sleep(float(os.environ.get("VOLTA_DIRAMA_PASSO") or 5))
            s = stato_qui()
            if (s.get("controllato") or 0) > prima:
                passi.append("dal LaunchAgent: " + str(s.get("esito")))
                break
        else:
            passi.append("il LaunchAgent non ha risposto in tempo")
if "LOCALE" in out:
    spec = importlib.util.spec_from_file_location("volta_mod_qui", vm)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    c = m.config()
    # scarica() riscrive il clone in cache/mod-git: sotto il lucchetto del controllo, come fanno controlla e
    # installa, o un controllo a metà vede il clone cambiare (revisione del 7/12, #7325). Uno script senza
    # lucchetto() scarica come prima. Il lucchetto si lascia prima di installa, che lo prende da sé.
    prendi = getattr(m, "lucchetto", None)
    l = prendi() if prendi else None
    if prendi and l is None:
        print(json.dumps({"errore": "un controllo di Volta è in corso qui: riprova fra poco", "passi": passi}))
        sys.exit(0)
    try:
        # Dal 21/11/2026 scarica() torna anche il tag (tre valori); quello di prima due.
        fonte, motivo = m.scarica(c.get("mod_sorgente") or "", str(c.get("mod_ramo") or m.RAMO))[:2]
    finally:
        if l is not None:
            try:
                l.rmdir()
            except OSError:
                pass
    if fonte is None:
        print(json.dumps({"errore": "non scarico il ramo: %s" % motivo, "passi": passi}))
        sys.exit(0)
    for a in (("installa", "--da", str(fonte)), ("controlla", "--forza")):
        out = lancia(*a)[1]
        passi.append(out.splitlines()[-1] if out else "")
stato = stato_qui()
try:
    tasti = json.loads((app / "keys.json").read_text(encoding="utf-8")).get("global", {})
except (OSError, ValueError):
    tasti = {}
inst = stato.get("installato") or {}
print(json.dumps({"esito": stato.get("esito"), "motivo": stato.get("motivo"), "commit": inst.get("commit") or inst.get("corta"),
                  "passi": passi, "tasti": {k: tasti.get(k) for k in ("cmd-k", "cmd-t", "ctrl-shift-a", "ctrl-shift-t")}}))
'''


# Il passo dei tester, sulla macchina che costruisce Volta: stesse variabili di pubblica-beta.py.
ATTESA_TESTER = 600   # il massimo che hc exec accetta
# Fetch, firma e pubblica-beta.py stanno tutti dentro questo tetto, con un margine per ssh e hc: prima
# sommavano 780 s e hc chiudeva prima, senza JSON, e lo scadere valeva come macchina saltata (rev-5/12 n.33).
TETTO_TESTER = ATTESA_TESTER - 60
PROGRAMMA_TESTER = r'''
import json, os, subprocess, sys, time
from pathlib import Path
casa = Path.home()
repo = Path(os.environ.get("VOLTA_REPO") or casa / "src" / "volta-celeste")
canale = Path(os.environ.get("VOLTA_CANALE") or casa / "volta-canale")
script = repo / "volta" / "pubblica-beta.py"
if not (canale / "app" / "latest.json").is_file() or not script.is_file():
    print(json.dumps({"salta": "niente canale o clone di Volta qui"}))
    sys.exit(0)
fine = time.time() + float(os.environ.get("VOLTA_TETTO_TESTER") or @TETTO@)
env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
env["PATH"] = os.environ["PATH"] = os.pathsep.join([str(casa / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin", env.get("PATH", "")])
# Il clone va all'ultima versione firmata, mai alla punta di origin/volta: pubblica-beta.py qui sotto gira da lì, sul
# Mac che tiene la chiave (#7404). Il controllo è firmato.py di chi dirama, non quello del clone. Se non riesce non si
# esegue niente: del clone rimasto com'era non si sa se è firmato.
m = {"__name__": "firmato"}
exec(compile(@FIRMATO@, "firmato.py", "exec"), m)
try:
    _, commit = m["ultimo"](repo, max(1, min(120, fine - time.time())))
    m["porta"](repo, commit)
except (m["NonFirmato"], OSError) as e:
    print(json.dumps({"rc": 1, "esito": "clone non portato alla versione firmata, niente pubblicato: %s" % e}))
    sys.exit(0)
resta = max(1, int(fine - time.time()))
try:
    r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, env=env, timeout=resta)
except subprocess.TimeoutExpired:
    print(json.dumps({"rc": 124, "esito": "pubblica-beta.py scaduto: non ha finito in %d s" % resta}))
    sys.exit(0)
righe = [x for x in (r.stdout + "\n" + r.stderr).splitlines() if x.strip()]
print(json.dumps({"rc": r.returncode, "esito": righe[-1] if righe else "nessuna uscita"}))
'''.replace("@TETTO@", str(TETTO_TESTER)).replace("@FIRMATO@", repr((REPO / "volta" / "firmato.py").read_text(encoding="utf-8")))


def macchine() -> list[dict]:
    r = subprocess.run(["hc", "machine", "ls", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    try:
        return json.loads(r.stdout).get("machines", [])
    except ValueError:
        return []


def manca_python3(r: subprocess.CompletedProcess) -> bool:
    """python3 non c'è sulla macchina: solo allora si riprova con python. Un traceback nomina sempre
    .../lib/python3.X/: rilanciare dopo un errore vero nasconde la causa e rifà il programma (rev-5/12 n.32)."""
    testo = (r.stderr + r.stdout).lower()
    if "traceback (most recent call last)" in testo:
        return False
    return r.returncode in (127, 9009) or any(s in testo for s in (
        '"spawn_failed"', "command not found", "not recognized", "python was not found", "no such file or directory"))


def gira(nome: str | None, programma: str = PROGRAMMA, attesa: int = 600) -> dict:
    """Il programma qui (nome None) o su un'altra macchina; su Windows Python si chiama python."""
    if nome is None:
        argv = [sys.executable, "-"]
    else:
        argv = ["hc", "exec", "--on", nome, "--timeout", str(attesa), "-i", "--", "python3", "-"]
    r = subprocess.run(argv, input=programma, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=attesa + 60)
    if nome is not None and r.returncode != 0 and manca_python3(r):
        argv[-2] = "python"
        r = subprocess.run(argv, input=programma, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=attesa + 60)
    righe = [x for x in r.stdout.strip().splitlines() if x.startswith("{")]
    if not righe:
        e = {"errore": (r.stderr or r.stdout).strip()[-200:] or "nessuna risposta"}
        if "traceback (most recent call last)" in (r.stderr + r.stdout).lower():
            e["partito"] = True   # il programma è partito ed è caduto: non è una macchina da saltare
        return e
    return json.loads(righe[-1])


def tester(elenco: list) -> dict:
    """Pubblica per i tester sulla prima macchina raggiunta che ha il canale. {"errore"} se nessuna lo fa."""
    salti = []
    for etichetta, nome, stato, _ in elenco:
        if stato != "connected":
            continue
        try:
            e = gira(nome, PROGRAMMA_TESTER, ATTESA_TESTER)
        except (subprocess.TimeoutExpired, OSError, ValueError) as x:
            e = {"errore": "%s: %s" % (type(x).__name__, x)}
        if e.get("salta") or (e.get("errore") and "rc" not in e and not e.get("partito")):
            # Senza canale, o il programma non è partito (hc, python): si prova la macchina dopo.
            salti.append("%s (%s)" % (etichetta, (e.get("salta") or e["errore"])[:80]))
            continue
        e["macchina"] = etichetta
        if e.get("rc") != 0:
            # Senza "rc" non è un esito di pubblica-beta.py: per esempio l'errore di hc in JSON su stdout
            # ({"error": {...}}). Vale come errore, e il programma partito e caduto tiene il suo (rev-5/12 n.32).
            e["errore"] = e.get("errore") or e.get("esito") or "pubblica-beta.py esce %s: %s" % (
                e.get("rc"), json.dumps({k: v for k, v in e.items() if k != "macchina"}, ensure_ascii=False)[:160])
        return e
    return {"errore": "nessuna macchina raggiunta ha pubblicato: %s" % ("; ".join(salti) or "nessuna raggiunta")}


def main(argv: list) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--solo")
    p.add_argument("--json", action="store_true")
    p.add_argument("--senza-tag", action="store_true", help="non firma: dirama l'ultimo tag volta-mod-<N> del remoto")
    p.add_argument("--nuovi-firmatari", action="store_true",
                   help="conferma le chiavi che la punta aggiunge ai firmatari installati qui (#7248)")
    p.add_argument("--senza-tester", action="store_true", help="non pubblica per i tester (volta/pubblica-beta.py)")
    a = p.parse_args(argv)
    if not a.senza_tag:
        try:
            tag = firma_tag(nuovi_firmatari=a.nuovi_firmatari)
        except (Fermo, OSError, subprocess.SubprocessError) as e:
            print("FERMO: %s" % e)
            return 3
        if not a.json:
            print("mod da diramare: %s" % (tag or "nessun tag firmato sul remoto"))
    tutte = elenco = [("questa macchina", None, "connected", "")] + [
        (m.get("name"), m.get("name"), m.get("state"), m.get("why") or "") for m in macchine()]
    if a.solo:
        elenco = [e for e in elenco if e[0] == a.solo or (a.solo == "qui" and e[1] is None)]
    esiti = {}
    for etichetta, nome, stato, perche in elenco:
        if stato != "connected":
            esiti[etichetta] = {"errore": "non risponde: %s" % (perche or stato)}
        else:
            try:
                esiti[etichetta] = gira(nome)
            except (subprocess.TimeoutExpired, OSError, ValueError) as e:
                esiti[etichetta] = {"errore": "%s: %s" % (type(e).__name__, e)}
    beta = None if a.solo or a.senza_tester else tester(tutte)
    if a.json:
        print(json.dumps(dict(esiti, **({"tester": beta} if beta else {})), ensure_ascii=False))
    else:
        for etichetta, e in esiti.items():
            if e.get("errore"):
                print("%-18s NON RAGGIUNTA · %s" % (etichetta, e["errore"]))
            else:
                if e.get("esito") in NON_A_POSTO:
                    print("%-18s ERRORE · %s, resta a %s · %s" % (etichetta, e["esito"], e.get("commit"), e.get("motivo") or "senza motivo: " + " · ".join(e.get("passi") or [])))
                    continue
                t = {k: v for k, v in (e.get("tasti") or {}).items() if v}
                print("%-18s %s %s · %s" % (etichetta, e.get("esito"), e.get("commit"), ", ".join("%s=%s" % kv for kv in t.items())))
        if beta:
            dove = (" da %s" % beta["macchina"]) if beta.get("macchina") else ""
            print("%-18s %s%s%s" % ("tester", "ERRORE · " if beta.get("errore") else "",
                                     beta.get("errore") or beta.get("esito"), dove))
    commit = {e.get("commit") for e in esiti.values() if not e.get("errore")}
    if any(e.get("errore") for e in esiti.values()):
        return 2
    if len(commit) != 1 or any(e.get("esito") in NON_A_POSTO for e in esiti.values()):
        return 1
    return 4 if beta and beta.get("errore") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
