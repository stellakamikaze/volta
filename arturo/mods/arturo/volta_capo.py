"""Volta: il capo porta nella Coda le decisioni che non stanno in una sessione (#5722, 15/11/2026).

Step 5 del piano della Coda. Un giro a orario, su una macchina sola (il "capo": quella che legge i task e
la posta), scrive le carte dei task che aspettano la persona e delle bozze email non partite. Le altre
macchine le leggono dal capo con herdr-core. Deterministico, senza modello: il riassunto è lo step 6.

  python3 volta_capo.py giro               rilegge i task e la posta, scrive carte-uf.json nella cache
  python3 volta_capo.py leggi              stampa carte-uf.json di questa macchina (lo chiede un'altra)
  python3 volta_capo.py prendi <capo|qui>  le carte del capo per la Coda di questa macchina, con copia locale
  python3 volta_capo.py agente acceso|spento  il LaunchAgent del giro orario (solo Mac)

I task: `arturo todo --rileggi` e poi `arturo todo --json` (l'argv `arturo` di arturo.json), gruppi "tu" e
"decidi". Entrano solo quelli che aspettano davvero: il primo passo umano di ogni progetto (da_dove), i
task di oggi e quelli con la scadenza da SCADUTI_GG giorni fa a FRA_GG giorni; mai quelli "più avanti",
così Rimanda li toglie dalla Coda. Al più MAX_TASK, prima le scadenze.

Le bozze: le copie di posta.py in ~/.claude/data/posta/bozze/ (una per thread, la più recente), solo se la
bozza c'è ancora in Gmail (una lettura di drafts.list per account): partita o cancellata, esce. Oltre
BOZZA_VECCHIA_GG giorni la carta raccomanda di riscriverla.

L'uscita di giro e prendi è una riga JSON. carte-uf.json: {versione, letto (ms), macchina, carte, avvisi}.
prendi scrive la copia in carte-uf-capo.json; se il capo non risponde rende l'ultima copia con
vecchia: true. La cache è quella di volta_mod.py (VOLTA_CACHE, poi ~/.cache/volta o la cartella di prova).

Variabili per i banchi: VOLTA_CACHE, VOLTA_HC, VOLTA_CAPO_TODO (file JSON al posto di `arturo todo --json`),
VOLTA_CAPO_BOZZE (cartella delle copie), VOLTA_CAPO_GMAIL (file JSON {account: {email, bozze: [...]}} al
posto di gws), VOLTA_CAPO_ORA (ms), VOLTA_AGENTE_PROVA (cartella dove scrivere il plist, senza launchctl).
"""
import glob
import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime
# Niente .pyc nella cartella del mod: Herdr ricarica il mod a ogni file nuovo (#5556, come volta_note.py).
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from volta_sonda import errore_hc, hc, non_parte  # noqa: E402

VERSIONE = 1
MAX_TASK = 40
SCADUTI_GG = 7
FRA_GG = 3
BOZZA_VECCHIA_GG = 3
ATTESA_TODO = 120
ATTESA_GMAIL = 60
ATTESA_CAPO = 40
ETICHETTA = "org.stellakamikaze.volta.capo"   # LaunchAgent, accanto a org.stellakamikaze.volta.mod
OGNI_S = 3600
# Le categorie umane di A20 come le scrive Chi su NocoDB, col tipo della carta di hooks/carta-sessione.py.
TIPI = {"invio a terzi": "invio", "pagamento": "pagamento", "segreto": "segreto", "OTP/2FA": "otp",
        "consenso OAuth": "oauth", "gesto fisico": "gesto", "persone": "persone"}
# I gesti di una carta di task e di bozza: l'ordine è il tasto (1-5). volta.js li esegue (rispondiUf).
GESTI_TASK = ["Fatto", "Rimanda", "A Claude", "Scarta", "Apri"]
GESTI_BOZZA = ["Apri", "Rimanda", "Riscrivi"]
# Il codice che gira sul capo per `prendi`: stampa carte-uf.json così com'è, o {"manca": true}.
LEGGI = ("import json,os,sys;p=os.path.expanduser(sys.argv[1]);"
         "print(open(p,encoding='utf-8').read().strip() if os.path.isfile(p) else json.dumps({'manca':True}))")


def ora_ms():
    v = os.environ.get("VOLTA_CAPO_ORA")
    return int(v) if v and v.isdigit() else int(time.time() * 1000)


def app_home():
    return os.environ.get("HERDR_APP_HOME") or os.path.join(os.path.expanduser("~"), ".config", "herdr-app")


def cache():
    """La cartella di Volta, come cache() di volta_mod.py e cacheVolta() di dati.js."""
    if os.environ.get("VOLTA_CACHE"):
        return os.environ["VOLTA_CACHE"]
    serie = os.path.join(os.path.expanduser("~"), ".config", "herdr-app")
    app = app_home()
    if os.path.normcase(os.path.abspath(app)) != os.path.normcase(os.path.abspath(serie)):
        return os.path.join(app, "cache", "volta")
    return os.path.join(os.path.expanduser("~"), ".cache", "volta")


def leggi_json(f, serie=None):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return serie


def scrivi_json(f, dati):
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
    tmp = "%s.%d.tmp" % (f, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(dati, fh, ensure_ascii=False)
    os.replace(tmp, f)


def taglia(t, n):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def con_path():
    """L'ambiente dei figli: launchd dà un PATH minimo, e arturo, gws e hc stanno in ~/.local/bin o in Homebrew."""
    env = dict(os.environ)
    pezzi = [os.path.expanduser("~/.local/bin"), "/opt/homebrew/bin", "/usr/local/bin"]
    env["PATH"] = os.pathsep.join(pezzi + [env.get("PATH", "")])
    return env


# --- i task ---------------------------------------------------------------------------------------

def argv_arturo():
    c = leggi_json(os.path.join(app_home(), "arturo.json"), {}) or {}
    a = c.get("arturo")
    if isinstance(a, list) and a and all(isinstance(x, str) for x in a):
        return [os.path.expanduser(x) for x in a]
    return ["python3", os.path.join(os.path.expanduser("~"), ".claude", "bin", "arturo")]


def leggi_todo(avvisi):
    """La vista di `arturo todo --json` dopo una rilettura, o None."""
    finto = os.environ.get("VOLTA_CAPO_TODO")
    if finto:
        d = leggi_json(finto)
        if not isinstance(d, dict):
            avvisi.append("i task non si leggono: %s" % finto)
        return d if isinstance(d, dict) else None
    base = argv_arturo() + ["todo"]
    try:
        r = subprocess.run(base + ["--rileggi"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=ATTESA_TODO, stdin=subprocess.DEVNULL, env=con_path())
        if r.returncode != 0:
            avvisi.append("i task non si rileggono: %s" % taglia(r.stderr or r.stdout or "uscita %d" % r.returncode, 160))
        r = subprocess.run(base + ["--json"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=ATTESA_TODO, stdin=subprocess.DEVNULL, env=con_path())
    except (OSError, subprocess.TimeoutExpired) as e:
        avvisi.append("arturo todo non risponde: %s" % taglia(e, 160))
        return None
    if r.returncode != 0:
        avvisi.append("arturo todo esce %d: %s" % (r.returncode, taglia(r.stderr or r.stdout, 160)))
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        avvisi.append("arturo todo non scrive JSON")
        return None


def scelti(vista):
    """I task che aspettano la persona e meritano una carta, nell'ordine della Coda."""
    gruppi = {g.get("tipo"): g.get("todo") or [] for g in (vista or {}).get("gruppi") or [] if isinstance(g, dict)}
    umani = {t["id"]: t for tipo in ("tu", "decidi") for t in gruppi.get(tipo, [])
             if isinstance(t, dict) and isinstance(t.get("id"), int) and t.get("quando") != "più avanti"}
    primi = {}
    for p in (vista or {}).get("progetti") or []:
        dd = (p or {}).get("da_dove") or {}
        if dd.get("id") in umani:
            primi[dd["id"]] = dd.get("motivo") or "Primo passo del progetto"
    fuori = []
    for t in umani.values():
        g = t.get("giorni")
        scade = isinstance(g, int) and -SCADUTI_GG <= g <= FRA_GG
        if t["id"] in primi or t.get("quando") == "oggi" or scade:
            fuori.append((t, primi.get(t["id"]), scade))
    # prima le scadenze (la più vicina), poi oggi, poi i primi passi dei progetti; a parità il numero
    fuori.sort(key=lambda x: (0 if x[2] else 1 if x[0].get("quando") == "oggi" else 2,
                              x[0].get("giorni") if x[2] else 0, x[0]["id"]))
    return fuori[:MAX_TASK]


def carta_task(t, primo, letto):
    perche = t.get("perche") or ""
    tu = t.get("gruppo") == "tu" or t.get("chi") == "tu"
    righe = [x for x in (t.get("scadenza_testo") if isinstance(t.get("giorni"), int) else None,
                         "Oggi" if t.get("quando") == "oggi" else None, primo) if x]
    righe = [x for i, x in enumerate(righe) if x.lower() not in [y.lower() for y in righe[:i]]]
    return {"origine": "uf", "fonte": "task", "gruppo": "tu" if tu else "decidi",
            "chiave": "uf:%d" % t["id"], "id": "uf:%d" % t["id"],
            "tipo": TIPI.get(perche, "scelta") if tu else "scelta",
            "titolo": "Task #%d · %s" % (t["id"], ("Tocca a te: %s" % perche) if tu and perche else "Tocca a te" if tu else "Decidi tu, poi Claude"),
            "domanda": taglia(t.get("titolo"), 600), "esito": taglia(" · ".join(righe), 200),
            "opzioni": list(GESTI_TASK), "raccomandazione": "", "prove": [], "menu": False,
            "progetto": t.get("progetto") or None, "quando": 0, "letto": letto,
            "todo": {"id": t["id"], "titolo": t.get("titolo") or "", "priorita": t.get("priorita")}}


# --- le bozze -------------------------------------------------------------------------------------

def gws_json(argv, account):
    env = con_path()
    env["GOOGLE_WORKSPACE_CLI_CONFIG_DIR"] = os.path.join(os.path.expanduser("~"), ".config", account)
    env.pop("GOOGLE_WORKSPACE_CLI_CREDENTIALS_FILE", None)
    r = subprocess.run(["gws"] + argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=ATTESA_GMAIL, stdin=subprocess.DEVNULL, env=env)
    i = r.stdout.find("{")
    if r.returncode != 0 or i < 0:
        raise RuntimeError(taglia(r.stderr or r.stdout or "uscita %d" % r.returncode, 160))
    d = json.loads(r.stdout[i:])
    if "error" in d:
        raise RuntimeError(taglia(json.dumps(d["error"]), 160))
    return d


def gmail(account):
    """{email, bozze: [{id, message: {id, threadId}}]} di un account, letto con gws (o il finto del banco)."""
    finto = os.environ.get("VOLTA_CAPO_GMAIL")
    if finto:
        d = (leggi_json(finto, {}) or {}).get(account)
        if not isinstance(d, dict):
            raise RuntimeError("account %s non raggiungibile" % account)
        return d
    bozze, pagina = [], None
    for _ in range(5):
        p = {"userId": "me", "maxResults": 100}
        if pagina:
            p["pageToken"] = pagina
        d = gws_json(["gmail", "users", "drafts", "list", "--params", json.dumps(p)], account)
        bozze += d.get("drafts") or []
        pagina = d.get("nextPageToken")
        if not pagina:
            break
    profilo = gws_json(["gmail", "users", "getProfile", "--params", json.dumps({"userId": "me"})], account)
    return {"email": profilo.get("emailAddress") or "", "bozze": bozze}


def cartella_bozze():
    return os.path.expanduser(os.environ.get("VOLTA_CAPO_BOZZE") or "~/.claude/data/posta/bozze")


def copie_bozze():
    """La copia più recente di ogni thread (per creato, poi per nome del file)."""
    copie = {}
    for f in sorted(glob.glob(os.path.join(cartella_bozze(), "*.json"))):
        c = leggi_json(f)
        if not isinstance(c, dict) or not isinstance(c.get("threadId"), str) or not c["threadId"]:
            continue
        prima = copie.get(c["threadId"])
        if prima is None or str(c.get("creato") or "") >= str(prima.get("creato") or ""):
            copie[c["threadId"]] = c
    return list(copie.values())


def ms_di(creato):
    try:
        return int(datetime.strptime(str(creato)[:16], "%Y-%m-%dT%H:%M").timestamp() * 1000)
    except ValueError:
        return 0


def carta_bozza(c, viva, email, letto, ora):
    creato = ms_di(c.get("creato"))
    giorni = int((ora - creato) // 86400000) if creato else 0
    vecchia = giorni > BOZZA_VECCHIA_GG
    a = c.get("to") or []
    a = a if isinstance(a, list) else [a]
    chi = taglia(", ".join(str(x).split("<")[0].strip() or str(x) for x in a[:2]), 80)
    msg = (viva.get("message") or {}).get("id") or ""
    link = "https://mail.google.com/mail/u/%s/#drafts?compose=%s" % (email or "0", msg) if msg else \
        "https://mail.google.com/mail/u/%s/#drafts" % (email or "0")
    esito = ("Ferma da %d giorni: forse va riscritta" % giorni) if vecchia else \
        ("Pronta da %d giorni" % giorni if giorni > 1 else "Pronta da ieri" if giorni == 1 else "Pronta da oggi")
    return {"origine": "uf", "fonte": "bozza", "gruppo": "tu", "tipo": "invio",
            "chiave": "bozza:%s" % c["threadId"], "id": "bozza:%s" % c["threadId"],
            "titolo": "Bozza email%s" % (" a %s" % chi if chi else ""),
            "domanda": taglia(c.get("subject") or "(senza oggetto)", 600), "esito": esito,
            "opzioni": list(GESTI_BOZZA), "raccomandazione": "Riscrivi" if vecchia else "Apri",
            "prove": [], "menu": False, "progetto": None, "quando": creato, "letto": letto,
            "bozza": {"thread": c["threadId"], "account": c.get("account") or "gws-uf", "link": link,
                      "oggetto": taglia(c.get("subject"), 200), "creato": str(c.get("creato") or "")[:16]}}


def carte_bozze(avvisi, letto, ora):
    copie = copie_bozze()
    fuori, conti = [], {}
    for account in sorted({c.get("account") or "gws-uf" for c in copie}):
        try:
            conti[account] = gmail(account)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as e:
            avvisi.append("bozze di %s non lette: %s" % (account, taglia(e, 140)))
    for c in copie:
        g = conti.get(c.get("account") or "gws-uf")
        if not g:
            continue
        viva = next((b for b in g.get("bozze") or [] if isinstance(b, dict)
                     and ((b.get("message") or {}).get("threadId") == c["threadId"] or b.get("id") == c.get("draftId"))), None)
        if viva:
            fuori.append(carta_bozza(c, viva, g.get("email") or "", letto, ora))
    fuori.sort(key=lambda x: x["quando"] or 0)
    return fuori


# --- i verbi --------------------------------------------------------------------------------------

def file_carte():
    return os.path.join(cache(), "carte-uf.json")


def giro():
    avvisi = []
    letto = ora_ms()
    vista = leggi_todo(avvisi)
    carte = carte_bozze(avvisi, letto, letto)
    if vista is not None:
        carte += [carta_task(t, primo, letto) for t, primo, _ in scelti(vista)]
    prima = leggi_json(file_carte(), {}) or {}
    if vista is None and isinstance(prima.get("carte"), list):
        # task non letti: restano le carte di task del giro prima, così la Coda non si svuota per un guasto
        carte += [c for c in prima["carte"] if isinstance(c, dict) and c.get("fonte") == "task"]
    d = {"versione": VERSIONE, "letto": letto, "macchina": socket.gethostname(), "carte": carte, "avvisi": avvisi}
    scrivi_json(file_carte(), d)
    return {"ok": True, "carte": len(carte), "task": sum(c.get("fonte") == "task" for c in carte),
            "bozze": sum(c.get("fonte") == "bozza" for c in carte), "avvisi": avvisi}


def valido(d):
    return isinstance(d, dict) and isinstance(d.get("carte"), list) and isinstance(d.get("letto"), int)


def prendi(capo):
    copia = os.path.join(cache(), "carte-uf-capo.json")
    if capo in ("", "qui"):
        d = leggi_json(file_carte())
        return d if valido(d) else {"versione": VERSIONE, "letto": 0, "carte": [], "avvisi": [], "manca": True}
    errore = "nessun Python"
    for py in ("python3", "python"):
        argv = hc() + ["exec", "--on", capo, "--timeout", str(ATTESA_CAPO), py, "-c", LEGGI, "~/.cache/volta/carte-uf.json"]
        try:
            r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=ATTESA_CAPO + 5, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            errore = "%s non ha risposto in tempo" % capo
            break
        if non_parte(r.stdout, r.stderr):
            errore = "%s non ha %s" % (capo, py)
            continue
        riga = (r.stdout.strip().splitlines() or [""])[-1]
        try:
            d = json.loads(riga)
        except ValueError:
            d = None
        if isinstance(d, dict) and d.get("manca"):
            errore = "il capo %s non ha ancora fatto un giro" % capo
            break
        if valido(d):
            try:
                scrivi_json(copia, d)
            except OSError:
                pass
            return d
        errore = errore_hc(riga or r.stderr) or "%s non risponde" % capo
        break
    d = leggi_json(copia)
    if valido(d):
        return dict(d, vecchia=True, errore=errore)
    return {"versione": VERSIONE, "letto": 0, "carte": [], "avvisi": [], "vecchia": True, "errore": errore}


def plist(script):
    pezzi = os.pathsep.join([os.path.expanduser("~/.local/bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])
    log = os.path.join(cache(), "capo.log")
    return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>%s</string>
<key>ProgramArguments</key><array><string>/usr/bin/env</string><string>python3</string><string>%s</string><string>giro</string></array>
<key>EnvironmentVariables</key><dict><key>PATH</key><string>%s</string></dict>
<key>StartInterval</key><integer>%d</integer>
<key>RunAtLoad</key><true/>
<key>StandardOutPath</key><string>%s</string>
<key>StandardErrorPath</key><string>%s</string>
</dict></plist>
""" % (ETICHETTA, script, pezzi, OGNI_S, log, log)


def agente(modo):
    script = os.path.join(app_home(), "mods", "arturo", "volta_capo.py")
    prova = os.environ.get("VOLTA_AGENTE_PROVA")
    if prova:
        f = os.path.join(prova, ETICHETTA + ".plist")
        if modo == "spento":
            if os.path.isfile(f):
                os.remove(f)
            return {"ok": True, "agente": "spento"}
        os.makedirs(prova, exist_ok=True)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(plist(script))
        return {"ok": True, "agente": "acceso", "plist": f}
    if sys.platform != "darwin":
        return {"errore": "il giro orario del capo c'è solo sul Mac"}
    f = os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents", ETICHETTA + ".plist")
    dominio = "gui/%d" % os.getuid()
    subprocess.run(["launchctl", "bootout", "%s/%s" % (dominio, ETICHETTA)], capture_output=True)
    if modo == "spento":
        if os.path.isfile(f):
            os.remove(f)
        return {"ok": True, "agente": "spento"}
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(plist(script))
    r = subprocess.run(["launchctl", "bootstrap", dominio, f], capture_output=True, text=True)
    if r.returncode != 0:
        return {"errore": "LaunchAgent non caricato: %s" % taglia(r.stderr or r.stdout, 160)}
    return {"ok": True, "agente": "acceso", "plist": f}


def main(argv):
    uso = "uso: volta_capo.py giro | leggi | prendi <capo|qui> | agente acceso|spento"
    if argv == ["giro"]:
        print(json.dumps(giro(), ensure_ascii=False))
        return 0
    if argv == ["leggi"]:
        d = leggi_json(file_carte())
        print(json.dumps(d if valido(d) else {"manca": True}, ensure_ascii=False))
        return 0
    if len(argv) == 2 and argv[0] == "prendi":
        print(json.dumps(prendi(argv[1]), ensure_ascii=False))
        return 0
    if len(argv) == 2 and argv[0] == "agente" and argv[1] in ("acceso", "spento"):
        r = agente(argv[1])
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r.get("ok") else 1
    print(json.dumps({"errore": uso}))
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
