#!/usr/bin/env python3
"""Banco della prova dal vero di Volta (volta/prova-dal-vero.py, arturo-finto.py, sonda-finta.py; 21/11/2026).

  python3 volta/test-volta-prova.py              i casi PV01-PV11, senza aprire nessuna finestra
  python3 volta/test-volta-prova.py --solo PV03  un caso solo
  python3 volta/test-volta-prova.py --avvelena   ogni veleno rompe una copia degli script: il suo caso deve uscire rosso
  python3 volta/test-volta-prova.py --help       questo testo, senza lanciare niente

PV01 la guardia di prepara: un percorso sotto Documenti, Scrivania o Download (anche attraverso un collegamento),
     nella casa vera di Volta o fuori dalla cartella delle prove è rifiutato; prepara rifiuta un'app sconosciuta,
     una corsa già aperta e i resti di prima, e passa dalla guardia ogni cartella prima di crearne una;
     una corsa.json che punta alla casa vera è rifiutata.
PV02 il contratto della sonda finta: `nasci` risponde come la sonda vera e lascia una riga, senza far nascere
     niente; `--entro` in testa non conta; ogni altro gesto è rifiutato con exit 1; `volta` passa alla sonda vera
     con gli stessi argomenti, tiene le macchine e mette le sessioni finte al posto delle vere (#7828); con --scrivi
     la sonda vera scrive in un file accanto, mai in quello che la finestra legge; una sonda vera rotta
     passa col suo codice; l'aggancio di una sessione finta dice "attach <id>", come serve a Volta (#6710).
PV03 l'involucro di Arturo: lancia solo l'Arturo della HOME finta, con HOME, todo e base della corsa e senza le
     variabili che lo sposterebbero; annota gli argomenti; passa il codice d'uscita; rifiuta la HOME vera, una
     HOME fuori dalla cartella delle prove e un Arturo che non sta nella HOME finta. Al posto di Arturo c'è un
     programma che stampa soltanto: un veleno sul cambio di HOME qui non scrive niente di vero.
PV04 l'ambiente di lancio: alla finestra non arriva niente della sessione che lancia; la casa di prova non ha
     socket, vista e aggiornamenti della casa vera, ha il mod del repository, e arturo.json nomina solo i finti
     con lead, congedo, ripresa, aggiornamento e modello spenti; un bundle senza la firma locale non parte.
PV05 la pulizia: chiudi ferma i processi della corsa e solo quelli, toglie la corsa e le cartelle rimaste, lascia
     gli esiti, si può rilanciare, non chiama `hc server` se il core di prova non c'è, e rifiuta di cancellare
     una cartella fuori dalla cartella delle prove; il lucchetto di un processo vivo ferma una seconda prova.
PV06 i veleni dal vero: ogni scenario ne ha almeno uno, il testo da rompere sta una volta sola nel mod, e il
     veleno entra solo nella casa di una corsa.
PV07 il sonno dal vero (sonno-dal-vero.py, con una prova-dal-vero.py finta): un SIGTERM durante il fermo non
     lascia processi fermi né la corsa aperta; la corsa esce, rimanda SIGCONT e chiama chiudi (revisione del 5/12);
     stampa la riga della corsa con "interrotto" e i resti di chiudi, e salta le parole dopo.
PV08 il turno (--attendi, #7822): aspetta il lucchetto di un'altra prova e la sua corsa aperta, poi lo prende; oltre
     il tempo esce col motivo e lascia lucchetto e corsa dell'altra; interrotta mentre aspetta non chiude niente. La
     fila (#7828): entra chi è arrivato prima, un biglietto di un processo morto non conta, chi non aspetta non salta
     la fila, i comandi della corsa aperta non ci passano, e chiudi lascia i biglietti degli altri.
PV09 il clone di build (prova-build.sh, #7833), con un repository, una casa e un cargo finti: cargo non parte con poco
     spazio né senza --release; parte coi RUSTFLAGS di scripts/package; esci toglie i programmi di test compilati e
     lascia l'app, le librerie e il ramo di prima, senza i file nuovi portati da copia.
PV10 i veleni Rust (prova-veleni-rust.py, #7833), con un prova-build.sh finto: --help e un nome sbagliato non lanciano
     niente; --solo lancia solo quel veleno, in --release, e rimette il file buono.

I casi lavorano in una cartella temporanea, con la cartella delle prove spostata lì. Solo PV03 usa
~/.cache/prova-dal-vero (l'involucro accetta una HOME finta solo lì): prende il lucchetto e toglie la sua cartella.
I veleni dal vero, con la finestra, stanno in `python3 volta/prova-dal-vero.py --avvelena`.
Solo libreria standard, Python 3.9+, solo macOS.
PV11 S18 si ferma subito e lo dice se la finestra di prova non è in primo piano: lì la misura non arriva (#7822).
"""
from __future__ import annotations

import datetime
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
P, A, S = "prova-dal-vero.py", "arturo-finto.py", "sonda-finta.py"
BUILD, RUST = "prova-build.sh", "prova-veleni-rust.py"
SONNO = "sonno-dal-vero.py"
SCRIPT = (P, A, S, SONNO, BUILD, RUST)
CASA = Path.home()
RADICE_VERA = CASA / ".cache" / "prova-dal-vero"
N = [0]


def carica(volta: Path):
    """prova-dal-vero.py di `volta` come modulo. Mod e diritti restano quelli del repository: una copia
    avvelenata porta con sé solo i tre script."""
    N[0] += 1
    sp = importlib.util.spec_from_file_location("prova_dal_vero_pv%d" % N[0], volta / P)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    m.FONTE = REPO / "arturo"
    m.DIRITTI = REPO / "scripts" / "macos-entitlements.plist"
    return m


def isola(m, tmp: Path) -> Path:
    """Sposta in `tmp` tutto ciò che il modulo tocca: cartella delle prove, corsa, lucchetto, esiti, stato del
    core di prova e casa vera di Volta."""
    m.RADICE = tmp / "radice"
    m.ESITI, m.CORSA, m.LUCCHETTO, m.FILA = m.RADICE / "esiti", m.RADICE / "corsa.json", m.RADICE / "lucchetto", m.RADICE / "fila"
    m.STATO_CORE = tmp / "stato-core"
    m.CASA_VERA = tmp / "vera"
    m.RADICE.mkdir()
    return m.RADICE


def rifiuta(m, azione, atteso: str) -> str | None:
    """None se `azione` solleva un Errore che contiene `atteso`, altrimenti cosa è successo."""
    try:
        azione()
    except m.Errore as e:
        return None if atteso in str(e) else "rifiuto per un altro motivo: %s" % e
    except Exception as e:  # noqa: BLE001 senza il rifiuto l'azione è andata avanti, e si è rotta più in là
        return "nessun rifiuto, è andata avanti fino a %s" % type(e).__name__
    return "nessun rifiuto"


def righe(file: Path) -> list:
    try:
        return [json.loads(r) for r in file.read_text(encoding="utf-8").splitlines() if r.strip()]
    except (OSError, ValueError):
        return []


def aggancia(argv, ident) -> bool:
    """Volta riconosce in `argv` l'aggancio della sessione `ident`: la regola di `dentro` in aggancio.js
    (agganciata), "attach <id>" dentro la riga della shell."""
    pid = re.sub(r"[^\w-]", "", str(ident))
    return isinstance(argv, list) and bool(pid) and any(isinstance(a, str) and re.search(r"\battach['\"]?\s+['\"]?%s\b" % pid, a) for a in argv)


def scrivi(file: Path, dati) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(dati if isinstance(dati, str) else json.dumps(dati, ensure_ascii=False), encoding="utf-8")


def lancia(script: Path, *argv, env: dict | None = None) -> tuple:
    r = subprocess.run([sys.executable, str(script), *[str(a) for a in argv]], capture_output=True, text=True, encoding="utf-8",
                       timeout=60, env=env, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout, r.stderr


def pv01(volta: Path, tmp: Path) -> str | None:
    m = carica(volta)
    casa = tmp / "casa"
    prove = casa / ".cache" / "prove"
    for d in (casa / "Documents" / "dentro", casa / "Desktop", casa / "Downloads", casa / ".config" / "herdr-app", prove):
        d.mkdir(parents=True)
    m.guardia(prove / "c1" / "app", casa, prove)   # un percorso di prova buono passa
    # Con la cartella delle prove larga quanto la casa, ogni rifiuto viene da un controllo solo.
    for vietata in ("Documents", "Desktop", "Downloads"):
        e = rifiuta(m, lambda: m.guardia(casa / vietata / "x", casa, casa), "blocca Documenti")
        if e:
            return "un percorso sotto ~/%s: %s" % (vietata, e)
    (prove / "ponte").symlink_to(casa / "Documents" / "dentro")
    e = rifiuta(m, lambda: m.guardia(prove / "ponte" / "app", casa, casa), "blocca Documenti")
    if e:
        return "un collegamento che porta sotto Documenti: %s" % e
    e = rifiuta(m, lambda: m.guardia(casa / ".config" / "herdr-app" / "mods", casa, casa), "casa vera")
    if e:
        return "la casa vera di Volta: %s" % e
    for fuori in (tmp / "altrove", prove):
        e = rifiuta(m, lambda: m.guardia(fuori, casa, prove), "sta fuori")
        if e:
            return "%s, fuori dalla cartella delle prove o la cartella stessa: %s" % (fuori.name, e)

    radice = isola(m, tmp)
    e = rifiuta(m, lambda: m.prepara("altra"), "--app vuole")
    if e:
        return "prepara con un'app sconosciuta: %s" % e
    scrivi(m.CORSA, {"cartella": str(radice / "c0")})
    e = rifiuta(m, lambda: m.prepara("build", False), "c'è già una corsa")
    if e:
        return "prepara con una corsa aperta: %s" % e
    scrivi(m.CORSA, {"cartella": str(radice / "c0"), "casa": str(CASA / ".config" / "herdr-app"), "bundle": str(radice / "c0" / "b")})
    e = rifiuta(m, m.corsa_o_errore, "casa vera")
    if e:
        return "una corsa.json che punta alla casa vera: %s" % e
    m.CORSA.unlink()
    (radice / "20200101-000000").mkdir()
    e = rifiuta(m, lambda: m.prepara("build", False), "resti di una prova di prima")
    if e:
        return "prepara coi resti di prima: %s" % e
    (radice / "20200101-000000").rmdir()
    visti = []

    def spia(percorso, *_a, **_k):
        visti.append(Path(percorso).name)
        if Path(percorso).name == "finti":
            raise m.Errore("la spia ferma qui")

    m.guardia = spia
    e = rifiuta(m, lambda: m.prepara("build", False), "la spia ferma qui")
    if e:
        return "prepara non passa dalla guardia tutte le cartelle prima di crearle: %s (viste: %s)" % (e, visti)
    if visti[1:] != ["app", "base", "lavoro", m.BUNDLE, "home", "finti"]:
        return "prepara passa dalla guardia %s" % visti
    if list(radice.iterdir()):
        return "prepara ha creato %s prima del sì della guardia" % [p.name for p in radice.iterdir()]
    return None


VERA_FINTA = '''import json, sys
from pathlib import Path
QUI = Path(__file__).resolve().parent
with open(QUI / "vera.jsonl", "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
DOC = {"sessioni": [{"id": "vera1", "progetto": "altro"}], "macchine": [{"macchina": "qui-vicino"}, {"macchina": "atelier", "questa": True}]}
if "--rotta" in sys.argv:
    print("guasto")
    sys.exit(3)
if "--scrivi" in sys.argv:
    Path(sys.argv[sys.argv.index("--scrivi") + 1]).write_text(json.dumps(DOC))
    print("scritto")
else:
    print(json.dumps(DOC))
'''


def pv02(volta: Path, tmp: Path) -> str | None:
    finti = tmp / "finti"
    finti.mkdir()
    shutil.copy2(volta / S, finti / S)
    scrivi(finti / "vera.py", VERA_FINTA)
    nascite, registro = tmp / "nascite.jsonl", tmp / "sonda.jsonl"
    scrivi(finti / "finti.json", {"nascite": str(nascite), "sonda_log": str(registro), "sonda_vera": str(finti / "vera.py")})
    sonda = lambda *argv: lancia(finti / S, *argv)  # noqa: E731

    rc, out, _err = sonda("--entro", "60", "volta")
    if rc != 0 or json.loads(out).get("sessioni") != [] or len(json.loads(out).get("macchine") or []) != 2:
        return "senza nascite l'elenco deve avere le macchine e nessuna sessione vera: rc %s, %s" % (rc, out[:160])
    if righe(finti / "vera.jsonl") != [["--entro", "60", "volta"]]:
        return "la sonda vera non riceve gli argomenti di Volta: %s" % righe(finti / "vera.jsonl")

    rc, out, err = sonda("--entro", "30", "nasci", "atelier", "--progetto", "fenice", "--", "scrivi", "il sommario")
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    if rc != 0 or not str(d.get("id", "")).startswith("pv") or not d.get("sessionId") or d.get("macchina") != "atelier" \
            or d.get("progetto") != "fenice" or "cartella" not in d or not isinstance(d.get("attach"), list) or not d["attach"]:
        return "nasci non risponde col contratto della sonda: rc %s, %s %s" % (rc, out[:160], err[:80])
    if not aggancia(d["attach"], d["id"]):
        return "l'aggancio di nasci non dice attach %s, Volta non riconosce la scheda: %s" % (d["id"], d["attach"])
    nate = righe(nascite)
    if len(nate) != 1 or nate[0].get("id") != d["id"] or nate[0].get("sessionId") != d["sessionId"] \
            or nate[0].get("prompt") != "scrivi il sommario" or nate[0].get("progetto") != "fenice":
        return "nascite.jsonl non ha la riga della nascita: %s" % nate

    rc, out, _err = sonda("--entro", "30", "nasci")
    if rc != 1 or "errore" not in json.loads(out):
        return "nasci senza macchina deve uscire 1 con un errore: rc %s, %s" % (rc, out[:120])
    for argv in (("--entro", "20", "azione", "qui", "stop", "abcd1234"), ("apri", "qui", "abcd1234"), ("congeda", "qui", "abcd1234"),
                 ("sposta", "qui", "altrove", "abcd1234", "x"), ("fork", "qui", "abcd1234"), ("servizio", "qui"), ()):
        rc, out, _err = sonda(*argv)
        try:
            errore = str(json.loads(out).get("errore"))
        except ValueError:
            errore = out
        if rc != 1 or "non si prova" not in errore:
            return "`%s` non è rifiutato: rc %s, %s" % (" ".join(argv), rc, errore[:120])
    if len(righe(nascite)) != 1:
        return "un gesto rifiutato ha scritto in nascite.jsonl: %s righe" % len(righe(nascite))
    if len(righe(finti / "vera.jsonl")) != 1:
        return "un gesto rifiutato è arrivato alla sonda vera"

    rc, out, _err = sonda("--entro", "60", "volta")
    rc2, out2, _err = sonda("--entro", "60", "volta")
    try:
        sessioni = json.loads(out)["sessioni"]
    except (ValueError, KeyError):
        sessioni = []
    finta = next((s for s in sessioni if s.get("id") == d["id"]), None)
    if rc != 0 or len(sessioni) != 1 or not finta:
        return "l'elenco non ha la sola sessione finta: rc %s, %s" % (rc, out[:160])
    if finta.get("progetto") != "fenice" or finta.get("macchina") != "atelier" or finta.get("stato") != "lavora" \
            or finta.get("terminale") is not None or not isinstance(finta.get("attach"), list) or finta.get("sessionId") != d["sessionId"]:
        return "la sessione finta non ha la forma di una vera su questa macchina: %s" % finta
    if not aggancia(finta["attach"], d["id"]):
        return "l'aggancio della sessione finta nell'elenco non dice attach %s: %s" % (d["id"], finta["attach"])
    if not str(finta.get("ultimo")) > str(finta.get("interazione")):
        return "la sessione finta non sta in cima alla colonna: ultimo %s, interazione %s" % (finta.get("ultimo"), finta.get("interazione"))
    if (rc2, out2) != (rc, out):
        return "l'elenco cambia da un giro all'altro"

    file = tmp / "elenco.json"
    rc, out, _err = sonda("--entro", "60", "volta", "--scrivi", file)
    try:
        nel_file = [s.get("id") for s in json.loads(file.read_text())["sessioni"]]
    except (OSError, ValueError, KeyError):
        nel_file = []
    if rc != 0 or out.strip() != "scritto" or nel_file != [d["id"]]:
        return "con --scrivi l'elenco nel file non ha la sola sessione finta: rc %s, %s, %s" % (rc, out[:60], nel_file)
    if righe(finti / "vera.jsonl")[-1][-1] != str(file) + ".vera":
        return "la sonda vera scrive nel file che la finestra legge: %s" % righe(finti / "vera.jsonl")[-1]
    rc, out, _err = sonda("--entro", "60", "volta", "--rotta")
    if rc != 3 or out.strip() != "guasto":
        return "una sonda vera rotta deve passare col suo codice: rc %s, %s" % (rc, out[:80])

    esiti = [(r.get("verbo"), r.get("esito")) for r in righe(registro)]
    if esiti.count(("nasci", "finta")) != 1 or esiti.count(("nasci", "errore")) != 1 or esiti.count(("volta", "passata alla sonda vera")) != 5 \
            or sum(1 for _v, e in esiti if e == "rifiutato") != 7:
        return "sonda.jsonl non racconta le chiamate: %s" % esiti
    sola = tmp / "sola"
    sola.mkdir()
    shutil.copy2(volta / S, sola / S)
    rc, out, _err = lancia(sola / S, "nasci", "qui")
    if rc != 1 or "finti.json non si legge" not in out:
        return "senza finti.json la sonda finta deve uscire 1: rc %s, %s" % (rc, out[:120])
    return None


ARTURO_STAMPA = '''import json, os, sys
from pathlib import Path
VIA = ("CLAUDE_CONFIG_DIR", "ARTURO_RADICE", "CLAUDE_PLUGIN_ROOT", "ARTURO_CODICE", "ARTURO_OGGI")
with open(Path(__file__).resolve().parent / "lanci", "a") as f:
    f.write("x\\n")
print(json.dumps({"home": os.environ.get("HOME"), "profilo": os.environ.get("USERPROFILE"), "todo": os.environ.get("ARTURO_TODO"),
                  "base": os.environ.get("PROJECTS_BASE"), "telemetria": os.environ.get("ARTURO_TELEMETRIA"),
                  "via": sorted(k for k in VIA if k in os.environ), "argv": sys.argv[1:]}))
sys.exit(7 if "--esci7" in sys.argv else 0)
'''


def pv03(volta: Path, tmp: Path) -> str | None:
    pulito = carica(REPO / "volta")
    banco = RADICE_VERA / ("pv-%d" % os.getpid())
    pulito.guardia(banco)
    RADICE_VERA.mkdir(parents=True, exist_ok=True)
    try:
        with pulito.Turno(300):
            try:
                return involucro(volta, tmp, banco)
            finally:
                shutil.rmtree(banco, ignore_errors=True)
    except pulito.Errore as e:
        return "non posso usare %s: %s" % (RADICE_VERA, e)


def involucro(volta: Path, tmp: Path, banco: Path) -> str | None:
    home, base, registro = banco / "home", banco / "base", tmp / "arturo.jsonl"
    arturo = home / ".claude" / "bin" / "arturo"
    fuori_home = tmp / "casa-fuori"
    stampe = [arturo, home / ".claude" / "bin" / "altro", tmp / "altrove" / "arturo", fuori_home / ".claude" / "bin" / "arturo"]
    for s in stampe:
        scrivi(s, ARTURO_STAMPA)
    base.mkdir()

    def finti(nome: str, casa_finta: Path | None) -> Path:
        d = tmp / nome
        d.mkdir()
        shutil.copy2(volta / A, d / A)
        if casa_finta:
            scrivi(d / "finti.json", {"home": str(casa_finta), "base": str(base), "arturo_log": str(registro)})
        return d / A

    env = {**os.environ, "CLAUDE_CONFIG_DIR": "/vera/config", "ARTURO_RADICE": "/vera/arturo", "ARTURO_OGGI": "2020-01-01",
           "CLAUDE_PLUGIN_ROOT": "/vero/plugin", "ARTURO_CODICE": "/vero/codice"}
    lanci = lambda: sum(len((s.parent / "lanci").read_text().splitlines()) for s in stampe if (s.parent / "lanci").is_file())  # noqa: E731
    buono = finti("buono", home)

    rc, out, err = lancia(buono, arturo, "todo", "lista", "--esci7", env=env)
    try:
        d = json.loads(out)
    except ValueError:
        return "l'involucro non lancia l'Arturo della HOME finta: rc %s, %s %s" % (rc, out[:120], err[:160])
    if d.get("home") != str(home) or d.get("profilo") != str(home):
        return "Arturo non parte con la HOME finta: HOME %s" % d.get("home")
    if d.get("todo") != str(home / ".claude" / "data" / "todo" / "eventi.jsonl") or d.get("base") != str(base) or d.get("telemetria") != "0":
        return "todo, base o telemetria non sono quelli della corsa: %s" % d
    if d.get("via"):
        return "ad Arturo arrivano le variabili che lo spostano fuori dalla HOME finta: %s" % d["via"]
    if d.get("argv") != ["todo", "lista", "--esci7"]:
        return "ad Arturo non arrivano gli argomenti: %s" % d.get("argv")
    if rc != 7:
        return "il codice d'uscita di Arturo non passa: %s" % rc
    if [r.get("argv") for r in righe(registro)] != [["todo", "lista", "--esci7"]]:
        return "arturo.jsonl non ha gli argomenti della chiamata: %s" % righe(registro)

    prima = lanci()
    rifiuti = (("senza l'Arturo da lanciare", buono, ()),
               ("un Arturo fuori dalla HOME finta", buono, (stampe[2], "todo")),
               ("un programma della HOME finta che non è Arturo", buono, (stampe[1], "todo")),
               ("un Arturo che non c'è", buono, (home / ".claude" / "manca" / "arturo", "todo")),
               ("la HOME vera come HOME finta", finti("vera", CASA), (arturo, "todo")),
               ("una HOME finta fuori dalla cartella delle prove", finti("fuori", fuori_home), (stampe[3], "todo")),
               ("senza finti.json", finti("sola", None), (arturo, "todo")))
    for cosa, script, argv in rifiuti:
        rc, out, err = lancia(script, *argv, env=env)
        if rc != 2 or "ARTURO FINTO" not in err:
            return "%s: nessun rifiuto, rc %s, %s" % (cosa, rc, (err or out)[:160])
        if lanci() != prima:
            return "%s: l'involucro rifiuta ma ha lanciato lo stesso" % cosa
    if len(righe(registro)) != 1:
        return "una chiamata rifiutata è finita in arturo.jsonl"

    # prova-dal-vero.py lo chiama come la finestra: con l'ambiente della corsa.
    m = carica(volta)
    c = {"finti": str(buono.parent), "arturo_bin": str(arturo), "base": str(base), "casa": str(banco / "app"), "sessione": "pv"}
    rc, out, err = m.arturo_finto(c, "progetti", "--json")
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    if rc != 0 or d.get("home") != str(home) or d.get("argv") != ["progetti", "--json"]:
        return "arturo_finto di prova-dal-vero.py non passa dall'involucro: rc %s, %s %s" % (rc, out[:120], err[:120])
    return None


def pv04(volta: Path, tmp: Path) -> str | None:
    m = carica(volta)
    radice = isola(m, tmp)
    finti, home, base = radice / "c1" / "finti", radice / "c1" / "home", radice / "c1" / "base"
    c = {"cartella": str(radice / "c1"), "casa": str(radice / "c1" / "app"), "base": str(base), "home": str(home), "finti": str(finti),
         "arturo_bin": str(home / ".claude" / "bin" / "arturo"), "sessione": "pv-sessione"}

    estranee = {"CLAUDECODE": "1", "CLAUDE_CODE_ENTRYPOINT": "cli", "HERDR_APP_HOME": "/vera/casa", "HC_SESSION": "vera",
                "HERDR_UPDATE_URL": "http://aggiornamenti", "ANTHROPIC_API_KEY": "finta", "HERDR_PROVA": "0"}
    salvate = {k: os.environ.get(k) for k in estranee}
    os.environ.update(estranee)
    try:
        env = m.ambiente(c)
    finally:
        for k, v in salvate.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    if env.get("HERDR_APP_HOME") != c["casa"] or env.get("HC_SESSION") != "pv-sessione" or env.get("HERDR_PROVA") != "1":
        return "l'ambiente non porta casa, sessione e HERDR_PROVA della corsa: %s" % {k: env.get(k) for k in ("HERDR_APP_HOME", "HC_SESSION", "HERDR_PROVA")}
    if env.get("VOLTA_COMPITO_CLAUDE") != str(finti / "claude-finto.py") or not os.access(volta / "claude-finto.py", os.X_OK):
        return "gli script del mod chiederebbero al modello vero: %s" % env.get("VOLTA_COMPITO_CLAUDE")
    if env.get("CLAUDE_CONFIG_DIR") != str(home / ".claude"):
        return "il mod leggerebbe e scriverebbe nella cartella di Claude della persona: %s" % env.get("CLAUDE_CONFIG_DIR")
    passate = sorted(k for k in env if k != "CLAUDE_CONFIG_DIR" and k.startswith(("CLAUDE", "ANTHROPIC", "HERDR_UPDATE")))
    if passate:
        return "alla finestra arrivano le variabili della sessione che lancia: %s" % passate
    if not env.get("HOME") or not env.get("PATH"):
        return "l'ambiente non ha HOME e PATH"

    vero = tmp / "arturo-vero"
    for nome in ("arturo", "unisci.py", "doppioni.py"):
        scrivi(vero / "bin" / nome, "")
    vera = m.CASA_VERA
    scrivi(vera / "arturo.json", {"chi": "tizio", "arturo": ["python3", str(vero / "bin" / "arturo")], "radice": str(vero), "app_canale": "canale",
                                  "mod_sorgente": "sorgente", "immagini_genera": "immagini", "lead": True, "base": "/vera/base"})
    for nome in ("herdr-app.sock", "view.json", "keys.json", "arturo.json.prima-di-chi", "volta-mod/mod.js", "mods/arturo/vecchio.js", "mods/altro/x.js"):
        scrivi(vera / nome, "{}")
    scrivi(vera / "shared.json", {"layout": "altro"})
    prima = m.impronta(vera)
    m.casa_di_prova(c)
    casa = Path(c["casa"])
    if m.impronta(vera) != prima:
        return "preparare la casa di prova ha cambiato la casa vera"
    rimasti = [n for n in ("herdr-app.sock", "view.json", "arturo.json.prima-di-chi", "volta-mod") if (casa / n).exists()]
    if rimasti:
        return "nella casa di prova arrivano %s della casa vera" % ", ".join(rimasti)
    if not (casa / "keys.json").is_file() or not (casa / "mods" / "altro" / "x.js").is_file():
        return "nella casa di prova mancano i tasti o gli altri mod della casa vera"
    mod = casa / "mods" / "arturo"
    if not (mod / "main.js").is_file() or (mod / "vecchio.js").exists() or list(mod.rglob("__pycache__")):
        return "il mod della casa di prova non è quello del repository"
    a = json.loads((casa / "arturo.json").read_text())
    atteso = {"chi": "tizio", "arturo": ["python3", str(finti / A), c["arturo_bin"]], "radice": str(home / ".claude"), "volta": str(finti / S),
              "base": str(base), "lead": False, "congedo": "spento", "ripresa": "spenta", "mod_modo": "manuale", "compito_modello": "spento", "base_da_scegliere": True}
    if a != atteso:
        diversi = sorted(k for k in set(a) | set(atteso) if a.get(k) != atteso.get(k))
        return "arturo.json della casa di prova: diversi dall'atteso %s" % {k: a.get(k) for k in diversi}
    anno, settimana, _g = datetime.date.today().isocalendar()
    if json.loads((casa / "shared.json").read_text()) != {"layout": "arturo", "frame.welcomed": "skipped", "arturo.guida": "vista",
                                                           "arturo.settimana": "%d-W%02d" % (anno, settimana)}:
        return "shared.json della casa di prova lascia aprire un benvenuto o la revisione: %s" % (casa / "shared.json").read_text()[:160]

    # Un bundle senza la firma locale non parte: al posto dell'app c'è un programma che lascia un segno.
    c2 = radice / "c2"
    bundle, segno = c2 / m.BUNDLE, tmp / "lanciato"
    scrivi(bundle / m.ESEGUIBILE, "#!/bin/sh\necho lanciato >> '%s'\n" % segno)
    os.chmod(bundle / m.ESEGUIBILE, 0o755)
    (c2 / "lavoro").mkdir()
    scrivi(m.CORSA, {"cartella": str(c2), "casa": str(c2 / "app"), "bundle": str(bundle), "lavoro": str(c2 / "lavoro"),
                     "eseguibile": str(bundle / m.ESEGUIBILE), "sessione": "pv-sessione", "pid": None})
    e = rifiuta(m, m.lancia, "firma")
    if e or segno.exists():
        return "un bundle senza la firma locale: %s%s" % (e or "rifiutato", ", ma il programma è partito" if segno.exists() else "")
    return None


def pv05(volta: Path, tmp: Path) -> str | None:
    m = carica(volta)
    radice = isola(m, tmp)
    cartella, vecchia, scatto, vittima = radice / "20260101-000000", radice / "20250101-000000", m.ESITI / "x" / "scatto.png", tmp / "vittima"
    scrivi(cartella / "dorme.py", "import time\ntime.sleep(120)\n")
    scrivi(vecchia / "resto", "x")
    scrivi(scatto, "x")
    scrivi(vittima / "tienimi", "x")
    hc, vero_corri = [], m.corri

    def spia(argv, *a, **k):
        if "server" in [str(x) for x in argv]:
            hc.append([str(x) for x in argv])
            return 0, ""
        return vero_corri(argv, *a, **k)

    m.corri = spia
    della_corsa = subprocess.Popen([sys.executable, str(cartella / "dorme.py")], stdin=subprocess.DEVNULL)
    # Un processo che nomina la cartella delle prove fra i suoi argomenti, ma non è della prova.
    passante = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)", str(radice) + "/x"], stdin=subprocess.DEVNULL)
    try:
        scrivi(m.CORSA, {"cartella": str(cartella), "pid": della_corsa.pid, "eseguibile": str(cartella / "manca")})
        time.sleep(0.5)
        r = m.resti()
        pid = [p["pid"] for p in r["processi"]]
        if della_corsa.pid not in pid or str(cartella) not in r["cartelle"]:
            return "resti non vede il processo e la cartella della corsa: %s" % r
        if passante.pid in pid:
            return "resti prende per suo un processo che nomina soltanto la cartella delle prove"
        r = m.chiudi()
        if r != {"processi": [], "cartelle": []}:
            return "dopo chiudi restano %s" % r
        if m.vivo(della_corsa.pid):
            return "chiudi non ha fermato il processo della corsa"
        if passante.poll() is not None:
            return "chiudi ha fermato un processo che non era della prova"
        if cartella.exists() or vecchia.exists() or m.CORSA.exists():
            return "chiudi lascia la corsa, la sua cartella o quella di una corsa rotta"
        if not scatto.is_file():
            return "chiudi ha tolto gli esiti"
        if hc:
            return "chiudi chiama `hc server` senza la cartella di stato del core di prova: accende un core spento"
        if m.chiudi() != {"processi": [], "cartelle": []}:
            return "chiudi non si può rilanciare"
        scrivi(m.CORSA, {"cartella": str(vittima)})
        e = rifiuta(m, m.chiudi, "sta fuori")
        if e or not (vittima / "tienimi").is_file():
            return "una corsa.json che punta fuori dalla cartella delle prove: %s%s" % (e or "rifiutata", "" if (vittima / "tienimi").is_file() else ", e la cartella è stata cancellata")
        m.CORSA.unlink()

        scrivi(m.LUCCHETTO, str(della_corsa.pid))   # il lucchetto di un processo morto
        try:
            with m.Lucchetto():
                if m.LUCCHETTO.read_text() != str(os.getpid()):
                    return "il lucchetto non porta il pid di chi lavora"
        except m.Errore as e:
            return "il lucchetto di un processo morto ferma la prova: %s" % e
        if m.LUCCHETTO.exists():
            return "il lucchetto resta dopo l'uscita"
        scrivi(m.LUCCHETTO, str(passante.pid))      # il lucchetto di un processo vivo

        def due():
            with m.Lucchetto():
                pass

        e = rifiuta(m, due, "un'altra prova sta lavorando")
        if e or m.LUCCHETTO.read_text() != str(passante.pid):
            return "il lucchetto di un processo vivo: %s" % (e or "rifiutato, ma il lucchetto dell'altro è stato toccato")
        return None
    finally:
        for p in (della_corsa, passante):
            try:
                p.kill()
                p.wait(5)
            except (OSError, subprocess.SubprocessError):
                pass


def pv06(volta: Path, tmp: Path) -> str | None:
    m = carica(volta)
    sigle = [s for _n, s, _f in m.SCENARI]
    mod = REPO / "arturo" / "mods" / "arturo"
    for sigla, nome, giusto, rotto, atteso in m.VELENI:
        if sigla not in sigle or not atteso or giusto == rotto:
            return "veleno mal fatto: %s %s" % (sigla, nome)
        if not (mod / nome).is_file():
            return "il veleno di %s nomina %s, che nel mod non c'è" % (sigla, nome)
        quante = (mod / nome).read_text(encoding="utf-8").count(giusto)
        if quante != 1:
            return "il testo del veleno di %s c'è %s volte in %s: %r" % (sigla, quante, nome, giusto[:60])
    senza = [s for s in sigle if s not in [v[0] for v in m.VELENI]]
    if senza:
        return "scenari senza un veleno dal vero: %s" % ", ".join(senza)

    radice = isola(m, tmp)
    veleno = m.VELENI[0]
    c = {"casa": str(radice / "c1" / "app")}
    file = Path(c["casa"]) / "mods" / "arturo" / veleno[1]
    file.parent.mkdir(parents=True)
    shutil.copy2(mod / veleno[1], file)
    m.avvelena_mod(c, veleno)
    if veleno[2] in file.read_text(encoding="utf-8"):
        return "avvelena_mod non rompe il file della casa di prova"
    e = rifiuta(m, lambda: m.avvelena_mod(c, veleno), "veleno senza testo")
    if e:
        return "un veleno che non trova il suo testo: %s" % e
    fuori = tmp / "fuori" / "app" / "mods" / "arturo" / veleno[1]
    fuori.parent.mkdir(parents=True)
    shutil.copy2(mod / veleno[1], fuori)
    e = rifiuta(m, lambda: m.avvelena_mod({"casa": str(tmp / "fuori" / "app")}, veleno), "sta fuori")
    if e or veleno[2] not in fuori.read_text(encoding="utf-8"):
        return "un veleno su un mod fuori dalla cartella delle prove: %s" % (e or "rifiutato, ma il file è cambiato")
    return None


# prova-dal-vero.py finta per PV07: una finestra e una sonda che dormono, e chiudi annota com'erano.
PDV_FINTO = r'''import json, os, signal, subprocess, sys
from pathlib import Path
QUI = Path(__file__).resolve().parent
FINTI = QUI / "finti"


class Errore(Exception):
    pass


def _segnale(numero, _quadro):
    raise KeyboardInterrupt("segnale %s" % numero)


def prepara(app):
    FINTI.mkdir(exist_ok=True)
    # sys e time prima di QUI: sonno-dal-vero.py aggiunge dopo QUI una riga che usa sys.argv e time.sleep
    (FINTI / "sonda-finta.py").write_text("import sys, time\nfrom pathlib import Path\nQUI = Path(__file__).resolve().parent\ntime.sleep(300)\n", encoding="utf-8")
    return {"finti": str(FINTI), "casa": str(QUI / "casa")}


def avvelena_mod(c, veleno):
    pass


def lancia():
    f = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(300)"], start_new_session=True)
    s = subprocess.Popen([sys.executable, str(FINTI / "sonda-finta.py")], start_new_session=True)
    (QUI / "pid").write_text("%d %d" % (f.pid, s.pid))
    return {"pid": f.pid, "finti": str(FINTI), "casa": str(QUI / "casa")}


def chiudi():
    pid = [int(x) for x in (QUI / "pid").read_text().split()]
    stati = [subprocess.run(["ps", "-o", "stat=", "-p", str(p)], capture_output=True, text=True).stdout.strip() for p in pid]
    (QUI / "chiuso").write_text(json.dumps(stati))
    for p in pid:
        try:
            os.kill(p, signal.SIGKILL)
        except OSError:
            pass
    return {}
'''


def stati_ps(pid: list) -> list:
    return [subprocess.run(["ps", "-o", "stat=", "-p", str(p)], capture_output=True, text=True).stdout.strip() for p in pid]


def pv07(volta: Path, tmp: Path) -> str | None:
    d = tmp / "sonno"
    d.mkdir()
    shutil.copy2(volta / SONNO, d / SONNO)
    (d / P).write_text(PDV_FINTO, encoding="utf-8")
    corsa = subprocess.Popen([sys.executable, str(d / SONNO), "corretto", "corretto"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    pid = []
    try:
        fine, fermi = time.time() + 30, False
        while time.time() < fine and not fermi:
            try:
                pid = [int(x) for x in (d / "pid").read_text().split()]
            except (OSError, ValueError):
                pid = []
            fermi = len(pid) == 2 and all(s.startswith("T") for s in stati_ps(pid))
            time.sleep(0.2)
        if not fermi:
            return "la corsa finta non ferma finestra e sonda in 30 s: %s" % (stati_ps(pid) if pid else "nessun lancio")
        corsa.terminate()
        try:
            out, err = corsa.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            return "un SIGTERM durante il fermo: la corsa non esce in 20 s"
        if not (d / "chiuso").exists():
            return "un SIGTERM durante il fermo: la corsa esce senza chiudi, restano processi fermi e corsa.json (%s)" % err.strip()[-80:]
        stati = json.loads((d / "chiuso").read_text())
        if any(s.startswith("T") for s in stati):
            return "chiudi trova la finestra e le sonde ancora ferme: %s" % stati
        righe = [json.loads(r) for r in out.splitlines() if r.startswith("{")]
        if len(righe) != 1 or "interrotto" not in righe[0] or "resti" not in righe[0]:
            return "un SIGTERM durante il fermo: serve una sola riga della corsa, con interrotto e resti: %r" % out[-160:]
        return None
    finally:
        if corsa.poll() is None:
            corsa.kill()
            corsa.wait()
        try:   # anche i processi di una seconda corsa, se la prima non ferma le parole dopo
            pid = set(pid) | {int(x) for x in (d / "pid").read_text().split()}
        except (OSError, ValueError):
            pass
        for p in pid:
            for segnale in ("CONT", "KILL"):
                subprocess.run(["kill", "-" + segnale, str(p)], capture_output=True)


def pv08(volta: Path, tmp: Path) -> str | None:
    m = carica(volta)
    radice = isola(m, tmp)
    radice.mkdir(parents=True, exist_ok=True)
    chiuse: list = []
    vera_chiudi, m.di_prova = m.chiudi, lambda: []
    m.chiudi = lambda: chiuse.append(1) or {"processi": [], "cartelle": []}
    m.senza_finestra = lambda: {"esito": "verde"}
    altra = subprocess.Popen(["/bin/sleep", "60"])
    segnali = [(s, signal.getsignal(s)) for s in (signal.SIGTERM, signal.SIGINT)]
    dormi = m.time.sleep
    try:
        m.LUCCHETTO.write_text(str(altra.pid))
        try:
            with m.Turno(0.3, 0.1):
                return "il turno è entrato col lucchetto di un'altra prova viva"
        except m.Errore as e:
            if "un'altra prova" not in str(e):
                return "il motivo dell'attesa scaduta è %r" % str(e)
        if m.LUCCHETTO.read_text() != str(altra.pid):
            return "l'attesa scaduta ha tolto il lucchetto dell'altra prova"
        # L'altra finisce il comando ma tiene la corsa aperta, poi la chiude: si entra solo alla fine.
        passi: list = []

        def passo(_s):
            passi.append(1)
            if len(passi) == 1:
                m.LUCCHETTO.unlink()
                scrivi(m.CORSA, {"cartella": "x", "nata": "ora"})
            elif len(passi) == 2:
                m.CORSA.unlink()
            else:
                dormi(0.05)

        m.time.sleep = passo
        with m.Turno(20, 0.1):
            if len(passi) != 2:
                return "il turno è entrato dopo %s attese, non dopo la chiusura della corsa" % len(passi)
        if m.LUCCHETTO.exists():
            return "il turno finito lascia il lucchetto"
        m.time.sleep = dormi
        scrivi(m.CORSA, {"cartella": "x", "nata": "ora"})
        try:
            with m.Turno(0.3, 0.1):
                return "il turno è entrato con la corsa di un'altra sessione aperta"
        except m.Errore as e:
            if "corsa aperta" not in str(e) or not m.CORSA.exists() or m.LUCCHETTO.exists():
                return "con la corsa aperta l'attesa scaduta dice %r, corsa %s, lucchetto %s" % (str(e), m.CORSA.exists(), m.LUCCHETTO.exists())
        # Un SIGTERM durante l'attesa: niente chiudi, la corsa è dell'altra.
        m.LUCCHETTO.write_text(str(altra.pid))

        def ferma(_s):
            raise KeyboardInterrupt("prova")

        m.time.sleep = ferma
        if m.main(["finta", "--attendi", "30"]) != 130 or chiuse or m.LUCCHETTO.read_text() != str(altra.pid):
            return "interrotta mentre aspetta: chiudi chiamata %s volte, lucchetto %s" % (len(chiuse), m.LUCCHETTO.exists())
        m.time.sleep = dormi
        if m.main(["passo", "x", "--attendi", "3"]) != 2 or m.main(["finta", "--attendi"]) != 2:
            return "--attendi senza secondi o con passo non è rifiutato"
        if m.in_fila():
            return "chi esce dall'attesa lascia il suo biglietto: %s" % m.in_fila()

        # La fila. `altra` è arrivata prima; un biglietto ancora più vecchio è di un processo morto.
        m.LUCCHETTO.unlink()
        m.CORSA.unlink()
        morto = subprocess.Popen(["/usr/bin/true"])
        morto.wait()
        prima, orfano = m.FILA / ("%020d-%d" % (2, altra.pid)), m.FILA / ("%020d-%d" % (1, morto.pid))
        dopo = m.FILA / ("%020d-%d" % (m.time.time_ns() + 10 ** 12, altra.pid))
        for b in (prima, orfano, dopo):
            b.touch()
        for attesa in (0.3, 0):
            try:
                with m.Turno(attesa, 0.1):
                    return "il turno è entrato prima di chi è arrivato prima (attesa %s)" % attesa
            except m.Errore as e:
                if "una prova in fila" not in str(e):
                    return "in fila il motivo è %r" % str(e)
        if orfano.exists():
            return "il biglietto di un processo morto resta in fila"
        with m.Turno(0, 0.1, apre=False):
            pass   # un comando di chi ha la corsa aperta non fa la fila
        if vera_chiudi() != {"processi": [], "cartelle": []} or not prima.exists():
            return "chiudi toglie i biglietti di chi aspetta, o resti li conta"
        prima.unlink()
        with m.Turno(0, 0.1):   # dopo di noi c'è solo chi è arrivato dopo
            if m.in_fila() != [dopo.name]:
                return "chi entra lascia il suo biglietto: %s" % m.in_fila()
    finally:
        m.time.sleep = dormi
        altra.kill()
        altra.wait()
        for s, prima in segnali:
            signal.signal(s, prima)
    return None


def pv09(volta: Path, tmp: Path) -> str | None:
    casa, repo, visto = tmp / "casa", tmp / "clone", tmp / "cargo.log"
    segno = casa / ".cache" / "prova-dal-vero-build" / "ref-di-prima"
    finto = tmp / "cargo"
    scrivi(finto, '#!/bin/sh\nprintf "%s|%s\\n" "$*" "$RUSTFLAGS" >> "' + str(visto) + '"\n')
    finto.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k != "RUSTFLAGS"}
    casa.mkdir()
    env.update(HOME=str(casa), VOLTA_REPO=str(repo), VOLTA_CARGO=str(finto), VOLTA_DISCO_MIN="0")
    scrivi(repo / "a.txt", "uno")
    scrivi(repo / ".gitignore", "target\n")
    for g in (["init", "-q", "-b", "volta"], ["add", "-A"], ["commit", "-q", "-m", "uno"], ["checkout", "-q", "-b", "prova-dalvero"]):
        subprocess.run(["git", "-c", "user.name=banco", "-c", "user.email=banco@example.invalid", *g], cwd=repo, check=True, capture_output=True)

    def build(*argv, **altro):
        r = subprocess.run(["bash", str(volta / BUILD), *argv], capture_output=True, text=True, env=dict(env, **altro), timeout=60)
        return r.returncode, (r.stdout + r.stderr).strip()

    rc, out = build("cargo", "test", "--release", "x", VOLTA_DISCO_MIN="9999999")
    if rc != 1 or "GB liberi" not in out or visto.exists():
        return "con poco spazio cargo parte: rc %d, %s" % (rc, out[-200:])
    for verbo in ("test", "build"):
        rc, out = build("cargo", verbo, "--locked", "x")
        if rc != 1 or "--release" not in out or visto.exists():
            return "cargo %s in debug parte: rc %d, %s" % (verbo, rc, out[-200:])
    rc, out = build("cargo", "test", "--release", "x")
    atteso = "test --release x|--remap-path-prefix=%s=~" % casa
    if rc != 0 or visto.read_text(encoding="utf-8").strip() != atteso:
        return "cargo parte con %r, atteso %r (rc %d, %s)" % (visto.read_text() if visto.exists() else "", atteso, rc, out[-200:])

    deps = repo / "target" / "release" / "deps"
    for nome, corpo, bit in (("herdr_app-1", "app", 0o755), ("herdr_app-2", "test", 0o755), ("libx.rlib", "l", 0o644), ("libm.dylib", "m", 0o755),
                             ("../herdr-app", "app", 0o755)):
        scrivi(deps / nome, corpo)
        (deps / nome).chmod(bit)
    scrivi(segno, "volta\n")
    scrivi(tmp / "w" / "src" / "nuovo.rs", "x")
    rc, out = build("copia", str(tmp / "w"), "src/nuovo.rs")
    if rc != 0 or not (repo / "src" / "nuovo.rs").is_file():
        return "copia: rc %d, %s" % (rc, out[-200:])
    rc, out = build("esci")
    if (repo / "src" / "nuovo.rs").exists():
        return "un file nuovo portato da copia resta nel clone dopo esci"
    restano = sorted(f.name for f in deps.iterdir())
    ramo = subprocess.run(["git", "branch", "--show-current"], cwd=repo, capture_output=True, text=True).stdout.strip()
    if rc != 0 or restano != ["herdr_app-1", "libm.dylib", "libx.rlib"] or ramo != "volta" or segno.exists():
        return "dopo esci: rc %d, in deps %s, ramo %s, %s" % (rc, restano, ramo, out[-200:])
    return None


def pv10(volta: Path, tmp: Path) -> str | None:
    qui, clone, visto = tmp / "w" / "volta", tmp / "clone", tmp / "build.log"
    qui.mkdir(parents=True)
    shutil.copy2(volta / RUST, qui / RUST)
    file = ("src/update.rs", "crates/herdr-shell/src/engine/quickjs/scheduler.rs")
    for f in file:
        scrivi(qui.parent / f, (REPO / f).read_text(encoding="utf-8"))
        scrivi(clone / f, "vecchio")
    # il finto prova-build.sh: annota gli argomenti e dice rossi i test dei due veleni usati qui
    scrivi(qui / BUILD, 'echo "$@" >> "%s"\necho "test update::tests::archive_paths_stay_inside_the_app ... FAILED"\n'
                        'echo "test quickjs::only_a_reload_reports_the_tasks_it_drops ... FAILED"\nexit 101\n' % visto)
    env = dict(os.environ, VOLTA_REPO=str(clone))
    for argv, atteso in ((["--help"], 0), (["--solo", "update/inventato"], 2), (["inventato"], 2)):
        rc, out, _ = lancia(qui / RUST, *argv, env=env)
        if rc != atteso or visto.exists() or "update" not in out:
            return "%s: rc %d, atteso %d, build lanciata %s, %s" % (argv, rc, atteso, visto.exists(), out[-120:])
    rc, out, err = lancia(qui / RUST, "--solo", "update/percorsi,ricarico/muto", env=env)
    chiamate = visto.read_text(encoding="utf-8").splitlines() if visto.exists() else []
    if rc != 0 or chiamate != ["cargo test --release --locked update::", "cargo test --release --locked only_a_reload_reports"]:
        return "--solo con due veleni: rc %d, chiamate %s, %s" % (rc, chiamate, (out + err)[-300:])
    for f in file:
        if (clone / f).read_text(encoding="utf-8") != (REPO / f).read_text(encoding="utf-8"):
            return "dopo i veleni il file buono di %s non è tornato nel clone" % f
    return None


def pv11(volta: Path, tmp: Path) -> str | None:
    """S18 dice da solo che la finestra di prova non è davanti, prima di aspettare una misura che non arriva (#7822)."""
    m = carica(volta)
    uscita = lambda pid: "    bundleID=[ NULL ] \n    pid = %d !cgsConnection\n" % pid
    if not m.in_primo_piano(42, lambda: uscita(42)) or m.in_primo_piano(42, lambda: uscita(420)) or m.in_primo_piano(42, lambda: ""):
        return "in_primo_piano sbaglia chi è davanti"
    cartella = tmp / "finti"
    cartella.mkdir()
    m.in_primo_piano = lambda *_a: False
    m.semina_sessioni = lambda *_a: None
    banco = type("Finto", (), {"c": {"finti": str(cartella), "cartella": str(tmp), "pid": 42}, "c_e": lambda *_a, **_k: None, "clic": lambda *_a, **_k: None})()
    e = rifiuta(m, lambda: m.scenario_misura(banco), "non è in primo piano")
    if e:
        return "S18 con la finestra dietro: %s" % e
    # `tutto` dà agli scenari la corsa di dopo il lancio: quella di prepara non ha il pid, e S18 era rosso sempre
    visti, corsa = [], {"cartella": str(tmp), "sonda_log": str(tmp / "sonda.jsonl")}
    m.ESITI = tmp / "esiti"
    m.prepara, m.lancia = lambda *_a: {**corsa, "pid": None}, lambda: {**corsa, "pid": 42}
    m.impronta_vera, m.leggi_corsa, m.chiudi = dict, lambda: None, lambda: {"processi": [], "cartelle": []}
    m.rallenta, m.righe = lambda *_a, **_k: None, lambda *_a: []
    m.Banco = lambda c, _esiti: type("Finto", (), {"c": c, "scatti": [], "sgombra": lambda *_a: None})()
    m.SCENARI = (("S18 finto", "s18", lambda b: visti.append(b.c["pid"])),)
    giro = m.tutto("installata")
    if visti != [42] or giro["esito"] != "verde":
        return "gli scenari di `tutto` vedono il pid %s, e il giro dice %s" % (visti, giro)
    return None


CASI = {"PV11": pv11, "PV01": pv01, "PV02": pv02, "PV03": pv03, "PV04": pv04, "PV05": pv05, "PV06": pv06, "PV07": pv07,
        "PV08": pv08, "PV09": pv09, "PV10": pv10}

VELENI = [
    ("PV11", P, '    if not in_primo_piano(b.c["pid"]):\n        raise', '    if False:\n        raise'),
    ("PV11", P, "chiedi()) == [str(pid)]", 'chiedi()) != ["0"]'),
    ("PV11", P, "        c = lancia()", "        lancia()"),
    ("PV09", BUILD, "    spazio\n", ""),
    ("PV09", BUILD, '    git -C "$R" add -- "$@"', "    :"),
    ("PV09", BUILD, "      test|build) ", "      test) "),
    ("PV09", BUILD, ' && ! cmp -s "$f" "$R/target/release/herdr-app"; then rm', '; then rm'),
    ("PV09", BUILD, 'then rm -f "$f"; fi', "then :; fi"),
    ("PV09", BUILD, '    export RUSTFLAGS="${RUSTFLAGS:+$RUSTFLAGS }--remap-path-prefix=$HOME=~"\n', ""),
    ("PV10", RUST, '"test", "--release", "--locked"', '"test", "--locked"'),
    ("PV10", RUST, "    veleni = [v for v in veleni if not solo", "    veleni = [v for v in veleni if True"),
    ("PV10", RUST, "    sys.exit(2)\n", "    pass\n"),
    ("PV01", P, '    for vietata in ("Documents", "Desktop", "Downloads"):', "    for vietata in ():"),
    ("PV01", P, "    f, p = Path(os.path.realpath(figlio)), Path(os.path.realpath(padre))", "    f, p = Path(os.path.abspath(figlio)), Path(os.path.abspath(padre))"),
    ("PV01", P, "    if dentro(percorso, vera):", "    if False:"),
    ("PV01", P, "    if not dentro(percorso, radice) or os.path.realpath(percorso) == os.path.realpath(radice):", "    if False:"),
    ("PV01", P, '    if app not in ("build", "installata"):', "    if False:"),
    ("PV01", P, '    if c:\n        raise Errore("c\'è già una corsa', '    if False:\n        raise Errore("c\'è già una corsa'),
    ("PV01", P, '    if sporco["processi"] or sporco["cartelle"]:', "    if False:"),
    ("PV01", P, "    for p in (cartella, casa, base, lavoro, bundle, home, finti):", "    for p in ():"),
    ("PV01", P, '    for chiave in ("cartella", "casa", "bundle"):', "    for chiave in ():"),
    ("PV02", S, '    return argv[2:] if argv[:1] == ["--entro"] and len(argv) >= 2 else list(argv)', "    return list(argv)"),
    ("PV02", S, '    annota(Path(finti["nascite"]), {"id": corto,', '    dict(n={"id": corto,'),
    ("PV02", S, '    if verbo == "nasci":', "    if True:"),
    ("PV02", S, '    return 0 if "errore" not in esito else 1', "    return 0"),
    ("PV02", S, "    if r.returncode != 0:", "    if False:"),
    ("PV02", S, '    elenco["sessioni"] = []\n', ""),
    ("PV02", S, "        suoi[i] = str(suo)\n", "        suo = file\n"),
    ("PV02", S, "gmtime(nata + 86400))", "gmtime(nata))"),
    ("PV02", S, '"macchina": questa, "host": "qui"', '"macchina": "qui", "host": "qui"'),
    ("PV02", S, "    r = subprocess.run([sys.executable, vera, *suoi],", "    r = subprocess.run([sys.executable, vera, *senza_entro(suoi)],"),
    ("PV02", S, "echo 'sessione finta, attach %s'", "echo 'sessione finta %s'"),
    ("PV02", S, '            "attach": aggancio(corto)}', '            "attach": ["/bin/sh", "-c", "exec sleep 900"]}'),
    ("PV02", S, '            "attach": aggancio(str(n.get("id"))),', '            "attach": ["/bin/sh", "-c", "exec sleep 900"],'),
    ("PV03", A, '    if os.path.realpath(home) == os.path.realpath(vera) or not dentro(home, vera / ".cache" / "prova-dal-vero"):', "    if False:"),
    ("PV03", A, '    if arturo.name != "arturo" or not dentro(arturo, home) or not arturo.is_file():', "    if not arturo.is_file():"),
    ("PV03", A, "    env = {k: v for k, v in os.environ.items() if k not in VIA}", "    env = dict(os.environ)"),
    ("PV03", A, "    env.update(HOME=str(home), USERPROFILE=str(home), ", "    env.update("),
    ("PV03", A, 'ARTURO_TODO=str(home / ".claude" / "data" / "todo" / "eventi.jsonl"), ', ""),
    ("PV03", A, '        f.write(json.dumps({"quando"', '        str(json.dumps({"quando"'),
    ("PV03", A, "    return subprocess.call(", "    return 0 * subprocess.call("),
    ("PV04", P, "    env = {k: os.environ[k] for k in tieni if os.environ.get(k)}", "    env = dict(os.environ)"),
    ("PV04", P, 'HC_SESSION=c["sessione"], HERDR_PROVA="1")', 'HC_SESSION=c["sessione"])'),
    ("PV04", P, '    if c.get("finti"):\n', "    if False:\n"),
    ("PV04", P, '    if c.get("home"):\n', "    if False:\n"),
    ("PV04", P, 'NON_COPIARE = ("herdr-app.sock", ', "NON_COPIARE = ("),
    ("PV04", P, '    arturo = {k: vero[k] for k in ("chi",) if k in vero}', "    arturo = dict(vero)"),
    ("PV04", P, 'lead=False, congedo="spento", ripresa="spenta",', "lead=False,"),
    ("PV04", P, 'mod_modo="manuale", compito_modello="spento",', 'mod_modo="manuale",'),
    ("PV04", P, '"frame.welcomed": "skipped", ', ""),
    ("PV04", P, '    firma_valida(bundle, lavoro)\n    rc, out = comando(c, ["prova", "--help"])', '    rc, out = comando(c, ["prova", "--help"])'),
    ("PV05", P, "        if cmd.startswith(segno_corsa) or (len(parole) > 1 and parole[1].startswith(segno_corsa)):", "        if segno_corsa in cmd:"),
    ("PV05", P, "        for p, _cmd in rimasti:", "        for p, _cmd in ():"),
    ("PV05", P, "    if STATO_CORE.exists():\n        hc = ", "    if True:\n        hc = "),
    ("PV05", P, "        if cartella != STATO_CORE:\n            guardia(cartella)", "        if False:\n            guardia(cartella)"),
    ("PV05", P, "            if p.is_dir() and p.name not in (ESITI.name, FILA.name):", "            if p.is_dir() and p.name != FILA.name:"),
    ("PV08", P, "            if p.is_dir() and p.name not in (ESITI.name, FILA.name):", "            if p.is_dir() and p.name != ESITI.name:"),
    ("PV05", P, "    CORSA.unlink(missing_ok=True)\n    return resti()", "    return resti()"),
    ("PV05", P, "                if altro and altro != os.getpid() and vivo(altro):", "                if False:"),
    ("PV08", P, "        c = leggi_corsa()\n        if c:\n            return", "        c = None\n        if c:\n            return"),
    ("PV08", P, "            if time.time() >= fine:\n                raise Errore(motivo)\n            if motivo", "            if True:\n                raise Errore(motivo)\n            if motivo"),
    ("PV08", P, "        prima = [b for b in in_fila() if b < biglietto]", "        prima = []"),
    ("PV08", P, "        prima = [b for b in in_fila() if b < biglietto]", "        prima = [b for b in in_fila() if b != biglietto]"),
    ("PV08", P, "        if pid.isdigit() and vivo(int(pid)):", "        if pid.isdigit():"),
    ("PV08", P, "        if not self.apre:", "        if False:"),
    ("PV08", P, "        finally:\n            (FILA / biglietto).unlink(missing_ok=True)", "        finally:\n            pass"),
    ("PV08", P, "        if not entrato:", "        if False:"),
    ("PV06", P, "    guardia(file)\n    testo = file.read_text", "    testo = file.read_text"),
    ("PV06", P, "    if testo.count(giusto) != 1:", "    if False:"),
    ("PV07", SONNO, "signal.signal(signal.SIGTERM, pdv._segnale)\n", ""),
    ("PV07", SONNO, "        # un SIGTERM durante il fermo non lascia la finestra e le sonde ferme: chiudi le trova vive\n        for p in fermati:",
     "        for p in ():"),
    ("PV07", SONNO, "    except KeyboardInterrupt as e:\n", "    except ZeroDivisionError as e:\n"),
    ("PV07", SONNO, '    if "interrotto" in esito:\n        sys.exit(130)\n', ""),
]


def prova(volta: Path, solo: str | None = None) -> list:
    rossi = []
    for codice, f in CASI.items():
        if solo and codice != solo:
            continue
        with tempfile.TemporaryDirectory(prefix="pv-") as tmp:
            try:
                motivo = f(volta, Path(os.path.realpath(tmp)))
            except Exception as e:  # noqa: BLE001 un caso che si rompe è rosso
                motivo = "eccezione %s: %s" % (type(e).__name__, e)
        if motivo:
            rossi.append("%s %s" % (codice, motivo))
    return rossi


def avvelena() -> int:
    for caso, nome, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory(prefix="pv-veleno-") as tmp:
            copia = Path(os.path.realpath(tmp)) / "volta"
            copia.mkdir()
            for s in SCRIPT:
                shutil.copy2(REPO / "volta" / s, copia / s)
            testo = (copia / nome).read_text(encoding="utf-8")
            if testo.count(giusto) != 1:
                print("VELENO %s SENZA TESTO: %r c'è %s volte in %s" % (caso, giusto[:60], testo.count(giusto), nome))
                return 1
            (copia / nome).write_text(testo.replace(giusto, rotto), encoding="utf-8")
            rossi = prova(copia, caso)
            if not rossi:
                print("VELENO %s NON ATTACCA: %r" % (caso, (rotto or giusto)[:70]))
                return 1
            print("VELENO %s ROSSO: %s" % (caso, rossi[0][:130]))
    print("veleni: %d rossi" % len(VELENI))
    return 0


def main(argv: list) -> int:
    if "--help" in argv or "-h" in argv:   # prima lanciava il banco, e con lui il turno della finestra (#7833)
        print(__doc__)
        return 0
    if sys.platform != "darwin":
        print("volta-prova: saltato, la prova dal vero gira solo su macOS")
        return 0
    for vietata in ("Documents", "Desktop", "Downloads"):
        if (CASA / vietata) in Path(os.path.realpath(tempfile.gettempdir())).parents:
            print("volta-prova: la cartella temporanea sta sotto ~/%s, non lavoro lì" % vietata)
            return 2
    if "--avvelena" in argv:
        return avvelena()
    solo = argv[argv.index("--solo") + 1] if "--solo" in argv[:-1] else None
    if solo and solo not in CASI:
        print("volta-prova: caso sconosciuto %s" % solo)
        return 2
    rossi = prova(REPO / "volta", solo)
    for r in rossi:
        print("ROSSO", r)
    quanti = 1 if solo else len(CASI)
    print("volta-prova: %d/%d casi verdi" % (quanti - len(rossi), quanti))
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
