"""Volta: i dati d'uso, solo dopo un sì (#7503, 22/12/2026). Servono a contare chi usa Volta, anche senza Arturo.

  python3 volta_telemetria.py giro [--gesti N] [--funzioni a,b] [--davanti]
                                       segna l'uso di oggi e manda i giorni finiti (lo lancia uso.js)
  python3 volta_telemetria.py stato    la risposta della persona, e se la domanda va ancora fatta
  python3 volta_telemetria.py mostra   il testo esatto di ciò che parte
  python3 volta_telemetria.py si | no  la risposta. Un no dopo un sì cancella anche i dati già arrivati al server
  python3 volta_telemetria.py chiesta  la domanda è comparsa: non torna da sola

Senza un sì non si segna e non si manda niente, e l'id non esiste. Dopo il sì parte un rapporto per ogni giorno finito in
cui la persona ha usato Volta: un gesto nella finestra, oppure la finestra in primo piano e tastiera o mouse toccati negli
ultimi ATTIVA_S secondi. Una finestra lasciata aperta non è un giorno d'uso. Il rapporto ha solo valori di elenchi chiusi
e due numeri di versione: niente nomi di macchine, progetti o schede, niente testi, mai l'ora. Gli stessi elenchi stanno
nel server (server/logica.js del repository di Arturo, validaVolta).

L'id è di Volta, diverso da quello di Arturo: i due consensi non si toccano. Il campo `arturo` dice se su questo computer
c'è anche Arturo e se manda i suoi dati, così chi usa tutti e due non si conta due volte.

Il file è <HERDR_APP_HOME>/volta-telemetria.json, fuori dalla cartella del mod. Una finestra di prova (HERDR_APP_HOME
diversa da quella di serie, o la HOME in una cartella temporanea) non raggiunge mai il server vero: manda solo a
VOLTA_TELEMETRIA_URL. DO_NOT_TRACK e VOLTA_TELEMETRIA=0 spengono tutto.
Per le prove: VOLTA_TELEMETRIA_URL (il server), VOLTA_OGGI (il giorno), VOLTA_INATTIVA (come volta_davanti.py).
"""
from __future__ import annotations

import contextlib
import datetime
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.dont_write_bytecode = True  # come gli altri script del mod: niente __pycache__ nella cartella (#5556)
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[2]))  # volta_mod.py sta sopra mods/, installato e nel repository
import volta_davanti  # noqa: E402
import volta_mod  # noqa: E402
from volta_sonda import togli_entro  # noqa: E402

URL = "https://arturo-dati.stellakamikaze.org"
CONSENSO = 1            # la versione del testo della domanda (usoui.js): cambia quando cambia l'elenco dei dati
ATTIVA_S = 300          # tastiera o mouse toccati negli ultimi 5 minuti
TENUTA = 60             # giorni: il server scarta quelli più vecchi
RETE_S = 8
FUNZIONI = ("checklist", "coda", "compito", "guida", "note", "progetti", "sessione", "settimana", "skill", "sposta",
            "suggerimenti", "unisci")
SISTEMI = ("Darwin", "Linux", "Windows")
SPENTI = ("0", "no", "off", "false")


def file_stato() -> Path:
    return volta_mod.app_home() / "volta-telemetria.json"


def oggi() -> str:
    return os.environ.get("VOLTA_OGGI") or datetime.date.today().isoformat()


def leggi() -> dict:
    return volta_mod.leggi(file_stato())


def scrivi(s: dict) -> None:
    f = file_stato()
    f.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".volta-telemetria.", dir=str(f.parent))  # mkstemp dà già i permessi 600
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as h:
        json.dump(s, h, ensure_ascii=False, indent=2)
    os.replace(tmp, f)


@contextlib.contextmanager
def lucchetto():
    """Una scrittura alla volta: il giro e il dialogo sono due processi. Un lucchetto di oltre un minuto è rimasto da un
    processo ucciso."""
    f = file_stato().with_name("volta-telemetria.lock")
    f.parent.mkdir(parents=True, exist_ok=True)
    fine = time.monotonic() + 5
    while True:
        try:
            os.close(os.open(str(f), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):
            with contextlib.suppress(OSError):
                if time.time() - f.stat().st_mtime > 60:
                    f.unlink()
                    continue
            if time.monotonic() > fine:
                raise TimeoutError("un altro giro sta scrivendo i dati d'uso") from None
            time.sleep(0.05)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            f.unlink()


def spenta() -> str:
    """La variabile che spegne tutto, o "". Un'app aperta dal Dock non eredita le variabili della shell: lì resta la risposta."""
    if os.environ.get("VOLTA_TELEMETRIA", "").strip().lower() in SPENTI:
        return "VOLTA_TELEMETRIA=0"
    return "DO_NOT_TRACK" if os.environ.get("DO_NOT_TRACK", "").strip() not in ("", "0") else ""


def di_prova() -> bool:
    stessa = lambda a, b: os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))  # noqa: E731
    if not stessa(volta_mod.app_home(), Path.home() / ".config" / "herdr-app"):
        return True
    casa = Path(os.path.realpath(Path.home()))
    return any(Path(os.path.realpath(t)) in casa.parents for t in (tempfile.gettempdir(), "/tmp", "/var/folders"))


def server() -> str:
    """Dove si manda, o "" se da qui non si manda."""
    scelto = os.environ.get("VOLTA_TELEMETRIA_URL", "").strip().rstrip("/")
    return scelto or ("" if di_prova() else URL)


def manda(rotta: str, corpo: dict) -> int:
    """Lo status HTTP, 0 se la rete non risponde o da qui non si manda."""
    base = server()
    if not base:
        return 0
    r = urllib.request.Request(base + rotta, data=json.dumps(corpo).encode("utf-8"), method="POST",
                               headers={"content-type": "application/json", "user-agent": "volta"})
    try:
        with urllib.request.urlopen(r, timeout=RETE_S) as x:  # noqa: S310
            return x.status
    except urllib.error.HTTPError as e:
        return e.code
    except (OSError, ValueError):
        return 0


def arturo() -> str:
    """no, manda, tace, o non-so se l'Arturo installato è troppo vecchio per dirlo. Legge e basta."""
    radice = volta_mod.radice_arturo()
    programma = radice / "bin" / "arturo" if radice else None
    if not programma or not programma.is_file():  # il file `radice` resta anche dopo aver tolto Arturo
        return "no"
    try:
        r = subprocess.run([sys.executable, str(programma), "telemetria", "stato", "--json"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10)
        accesa = json.loads(r.stdout).get("accesa") if r.returncode == 0 else None
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        accesa = None
    return {True: "manda", False: "tace"}.get(accesa, "non-so") if isinstance(accesa, bool) else "non-so"


def ambiente() -> dict:
    """Le voci uguali per tutto il giorno: si leggono una volta, alla prima riga del giorno."""
    app = volta_mod.versione_app(*(volta_mod.herdr_app() or []))
    n = volta_mod.leggi(Path(__file__).resolve().parent / "VERSIONE").get("n")
    return {"app": app if re.fullmatch(r"\d{1,3}\.\d{1,3}\.\d{1,4}(\.\d{1,6})?", app) else "sconosciuta",
            "mod": n if isinstance(n, int) and 0 <= n <= 99999 else 0,
            "sistema": platform.system() if platform.system() in SISTEMI else "altro", "arturo": arturo()}


def fascia(n: int) -> str:
    return "0" if n < 1 else "1-5" if n <= 5 else "6-20" if n <= 20 else "21+"


def rapporto(s: dict, giorno: str) -> dict:
    """Il corpo che parte, campo per campo. È anche ciò che `mostra` fa leggere alla persona."""
    g = s["giorni"][giorno]
    return {"installazione": s["id"], "giorno": giorno, "consenso": s["consenso"], "app": g["app"], "mod": g["mod"],
            "sistema": g["sistema"], "arturo": g["arturo"], "gesti": fascia(g["gesti"]),
            "funzioni": [f for f in FUNZIONI if f in g["funzioni"]]}


def davanti() -> bool:
    try:
        ferma = volta_davanti.locale()["inattiva"]()
    except (OSError, ValueError):
        ferma = None
    return ferma is not None and 0 <= ferma < ATTIVA_S


def segna(gesti: int, funzioni: list, finestra: bool) -> None:
    """Aggiunge a oggi i gesti contati dalla finestra. Senza gesti il giorno nasce solo se la persona è davanti."""
    if leggi().get("risposta") != "si" or (gesti < 1 and not (finestra and davanti())):
        return
    giorno = oggi()
    nuovo = None if giorno in leggi().get("giorni", {}) else ambiente()  # fuori dal lucchetto: lancia due programmi
    with lucchetto():
        s = leggi()
        if s.get("risposta") != "si":  # un no arrivato intanto
            return
        g = s.setdefault("giorni", {}).setdefault(giorno, {"gesti": 0, "funzioni": [], **(nuovo or ambiente())})
        g["gesti"] += max(gesti, 0)
        g["funzioni"] = [f for f in FUNZIONI if f in g["funzioni"] or f in funzioni]
        scrivi(s)


def invia() -> None:
    """Manda i giorni finiti, dal più vecchio, e ripete le cancellazioni che il server non ha ancora confermato."""
    s = leggi()
    for vecchio in list(s.get("da_cancellare", [])):
        if not cancella(vecchio):
            break
    if s.get("risposta") != "si":
        return
    limite = (datetime.date.fromisoformat(oggi()) - datetime.timedelta(days=TENUTA)).isoformat()
    for giorno in sorted(s.get("giorni", {})):
        if giorno >= oggi():
            continue
        if leggi().get("id") != s["id"]:  # un no arrivato intanto
            return
        corpo = rapporto(s, giorno)
        esito = 200 if giorno < limite else manda("/v1/volta", corpo)
        # Un no arrivato mentre il rapporto era in viaggio ha già chiesto la cancellazione, e il rapporto può essere
        # arrivato dopo: si chiede di nuovo, qualunque sia l'esito (#7885).
        with lucchetto():
            t = leggi()
            tardi = t.get("id") != s["id"]
            if tardi:
                t["da_cancellare"] = [*[x for x in t.get("da_cancellare", []) if x != s["id"]], s["id"]]
                scrivi(t)
        if tardi:
            cancella(s["id"])
            return
        # 400: il server non lo vuole e non lo vorrà mai. Ogni altro esito aspetta il giro dopo, senza insistere.
        if esito != 400 and not 200 <= esito < 300:
            return
        with lucchetto():
            t = leggi()
            if t.get("id") != s["id"]:
                return
            t.get("giorni", {}).pop(giorno, None)
            if esito != 400 and giorno >= limite:
                t["ultimo"] = corpo
            scrivi(t)


def cancella(ident: str) -> bool:
    """Chiede al server di dimenticare un id. Finché non conferma, l'id resta in da_cancellare."""
    if server() and not 200 <= manda("/v1/dimentica", {"installazione": ident}) < 300:
        return False
    with lucchetto():
        s = leggi()
        s["da_cancellare"] = [x for x in s.get("da_cancellare", []) if x != ident]
        if not s["da_cancellare"]:
            s.pop("da_cancellare")
        scrivi(s)
    return True


def rispondi(si: bool) -> None:
    with lucchetto():
        s = leggi()
        prima = s.get("id")
        if si and s.get("risposta") == "si":
            return
        nuovo = {"risposta": "si" if si else "no", "giorno": oggi(), "consenso": CONSENSO, "chiesta": s.get("chiesta") or oggi()}
        in_attesa = [*s.get("da_cancellare", []), *([prima] if prima else [])]
        if in_attesa:
            nuovo["da_cancellare"] = in_attesa
        if si:
            nuovo.update(id=str(uuid.uuid4()), giorni={})
        scrivi(nuovo)
    if not si:
        for ident in in_attesa:
            cancella(ident)


def chiesta() -> None:
    with lucchetto():
        s = leggi()
        s.setdefault("chiesta", oggi())
        scrivi(s)


def stato() -> dict:
    s, motivo = leggi(), spenta()
    risposta = s.get("risposta") if s.get("risposta") in ("si", "no") else "mai"
    return {"stato": risposta, "spenta": motivo, "oggi": oggi() in s.get("giorni", {}),
            "chiedere": risposta == "mai" and not s.get("chiesta") and not motivo,
            "cancellazione": "in attesa" if s.get("da_cancellare") else ""}


def mostra() -> dict:
    """Ciò che parte: i giorni in coda e oggi fin qui, l'ultimo partito, o un esempio con le voci vere di questo computer."""
    s = leggi()
    if s.get("risposta") == "si":
        coda = [rapporto(s, g) for g in sorted(s.get("giorni", {}))]
        if coda or s.get("ultimo"):
            return {"esempio": False, "coda": coda, "ultimo": s.get("ultimo")}
    finto = {"id": s.get("id") or "un numero casuale, creato dopo il tuo sì", "consenso": CONSENSO,
             "giorni": {oggi(): {"gesti": 8, "funzioni": ["sessione", "coda"], **ambiente()}}}
    return {"esempio": True, "coda": [rapporto(finto, oggi())], "ultimo": None}


def main(argv: list) -> int:
    comando, resto = (argv[0], argv[1:]) if argv else ("", [])
    opzione = lambda nome, serie: resto[resto.index(nome) + 1] if nome in resto[:-1] else serie  # noqa: E731
    try:
        if comando == "giro":
            if not spenta():
                numero = opzione("--gesti", "0")
                segna(int(numero) if numero.isdigit() else 0, opzione("--funzioni", "").split(","), "--davanti" in resto)
                invia()
        elif comando in ("si", "no"):
            rispondi(comando == "si")
        elif comando == "chiesta":
            chiesta()
        elif comando == "mostra":
            print(json.dumps(mostra(), ensure_ascii=True))
            return 0
        elif comando != "stato":
            print(__doc__)
            return 2
    except (OSError, TimeoutError) as e:
        print(json.dumps({"errore": str(e)[:200]}, ensure_ascii=True))
        return 1
    print(json.dumps(stato(), ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(togli_entro(sys.argv[1:])))
