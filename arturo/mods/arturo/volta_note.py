"""Volta: le note sulla finestra uguali su tutte le macchine di Herdr (12/11/2026).

Una nota (⌘⇧N) è una cartella ~/.claude/data/note-finestra/<data-ora>-<caso>/ con nota.json e finestra.png, sulla
macchina dove nasce. Questo script la porta sulle altre macchine di `hc machine ls` e riporta qui le loro:
così Claude la trova con `arturo note` dovunque lavori, e la finestra di ogni macchina la mostra.

  python3 volta_note.py sincronizza [--scrivi FILE]   un giro con ogni macchina collegata, tutte insieme,
                                                   col tempo di ognuna nel registro (evento "note")

Un giro, per ogni macchina: legge i nota.json di là (LEGGI), scarica le note che mancano qui (png prima,
nota.json per ultimo), spinge le note che mancano di là, e per le note che stanno da tutte e due le parti
scrive su ogni lato l'unione (unisci). Ogni scrittura è un compare-and-swap sul testo letto: se il file è
cambiato nel frattempo (Claude ha appena risposto, il velo ha chiuso la nota) salta, e il giro dopo rifà
l'unione sul testo nuovo. L'unione non guarda gli orologi ed è commutativa: due Volta aperte che fanno lo
stesso giro insieme arrivano alla stessa nota.

Lo stesso giro porta le coppie scartate in Cerca doppioni (#6268, 21/11/2026): doppioni-scartati.json nella
cartella di Volta di ogni macchina. La lettura delle note porta anche quel file, senza una chiamata in più; se
le due copie dicono cose diverse, su ogni lato va l'unione (unisci_scarti), con lo stesso compare-and-swap.

Le note non si cancellano: una cartella tolta a mano torna dall'altra macchina. Si chiude con Risolta o Scarta.
I comandi sull'altra macchina passano da herdr-core (hc exec --on, -i per il pacco su stdin), come in
volta_sonda.py, da cui vengono hc(), macchine() e le altre funzioni di servizio. Niente nomi di macchine qui.
Per le prove: VOLTA_HC (il comando hc), CLAUDE_CONFIG_DIR (la cartella della persona).
"""
import base64
import json
import os
import re
import subprocess
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
# Niente .pyc nella cartella del mod: Herdr ricarica il mod a ogni file nuovo che vi compare, anche in
# __pycache__, e la ricarica ferma per sempre le attese di Volta (cx.sleep di Sposta, #5556, 13/11/2026).
# La variabile vale per i Python figli (lo spostamento staccato, il microfono).
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from volta_sonda import FASI, leggi_json, macchine, remoto, scrivi_atomico, togli_entro, ultima_riga  # noqa: E402
import volta_registro as registro  # noqa: E402

# Il codice che gira da tutte e due le parti: qui con exec(), di là compresso dentro hc exec. Legge e
# scrive solo la cartella delle note; MODO e il pacco arrivano dal chiamante.
CODICE = r'''
import base64, json, os, re, sys, tempfile, time
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")

def base():
    return os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude"),
                        "data", "note-finestra")

def leggi():
    b, out = base(), {}
    for nome in (sorted(os.listdir(b)) if os.path.isdir(b) else []):
        if not ID.match(nome):
            continue
        try:
            with open(os.path.join(b, nome, "nota.json"), encoding="utf-8", newline="") as f:
                testo = f.read()
        except OSError:
            continue
        p = os.path.join(b, nome, "finestra.png")
        out[nome] = {"json": testo, "png": os.path.getsize(p) if os.path.isfile(p) else None}
    return out

def png(ident):
    if not ID.match(ident):
        return None
    try:
        with open(os.path.join(base(), ident, "finestra.png"), "rb") as f:
            return base64.b64encode(f.read()).decode()
    except OSError:
        return None

def _sostituisci(file, dati, binario=False, ancora=None):
    fd, tmp = tempfile.mkstemp(prefix=".nota.", suffix=".tmp", dir=os.path.dirname(file))
    try:
        with os.fdopen(fd, "wb" if binario else "w", **({} if binario else {"encoding": "utf-8", "newline": "\n"})) as f:
            f.write(dati)
        if ancora and not ancora():
            os.unlink(tmp)
            return False
        os.replace(tmp, file)
        return True
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def nota_leggi(f):
    try:
        with open(f, encoding="utf-8", newline="") as h:
            return h.read()
    except OSError:
        return None

def scrivi(pacco):
    scritte, saltate = [], []
    for v in pacco:
        ident = v.get("id") or ""
        if not ID.match(ident):
            saltate.append(ident)
            continue
        d = os.path.join(base(), ident)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "finestra.png")
        if v.get("png") and not os.path.isfile(p):
            _sostituisci(p, base64.b64decode(v["png"]), binario=True)
        f = os.path.join(d, "nota.json")
        # si rifà subito prima di sostituire il file: una risposta di Claude arrivata in mezzo resta (#7822)
        uguale = lambda: nota_leggi(f) == v.get("atteso")
        if not uguale() or not _sostituisci(f, v["json"], ancora=uguale):
            saltate.append(ident)
            continue
        scritte.append(ident)
    return {"scritte": scritte, "saltate": saltate}

def app():
    return os.environ.get("HERDR_APP_HOME") or os.path.join(os.path.expanduser("~"), ".config", "herdr-app")

def doppioni_leggi():
    try:
        with open(os.path.join(app(), "doppioni-scartati.json"), encoding="utf-8", newline="") as f:
            return f.read()
    except OSError:
        return None

def _fila(file):
    # il lucchetto fra processi, per 5 secondi al massimo: None se non arriva. Si scioglie alla chiusura
    fd, scade = os.open(file, os.O_CREAT | os.O_RDWR, 0o600), time.time() + 5
    while True:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError:
            if time.time() > scade:
                os.close(fd)
                return None
            time.sleep(0.05)

def doppioni_scrivi(v):
    # senza la cartella di Volta la macchina non ha Volta: niente da scrivere
    if not os.path.isdir(app()):
        return {"scritto": False}
    file = os.path.join(app(), "doppioni-scartati.json")
    # Un giro per volta, e il confronto si rifà subito prima di sostituire il file, come writeTextFile dell'app
    # (#7026): se no due giri, o un giro e un gesto della persona, si cancellavano a vicenda.
    fd = _fila(file + ".lock")
    if fd is None:
        return {"scritto": False}
    try:
        uguale = lambda: doppioni_leggi() == v.get("atteso")
        return {"scritto": uguale() and _sostituisci(file, v["json"], ancora=uguale)}
    finally:
        os.close(fd)

def esegui(modo, arg):
    if modo == "leggi":
        return {"note": leggi(), "doppioni": doppioni_leggi()}
    if modo == "doppioni":
        return doppioni_scrivi(json.loads(sys.stdin.read() or "{}"))
    if modo == "png":
        return {"png": png(arg)}
    if modo == "scrivi":
        return scrivi(json.loads(sys.stdin.read() or "[]"))
    return {"errore": "modo sconosciuto: %s" % modo}
'''

# hc exec -i accetta al più 8 MB su stdin: oltre risponde "at most 8 MB piped in" (rc 6). Il 18/11/2026 le nove
# note di un portatile, coi loro screenshot, facevano 11 MB, e ogni giro verso una macchina senza note falliva.
# Le note si spingono a lotti sotto PACCO_MAX; una nota che da sola non ci sta parte senza screenshot.
PACCO_MAX = int(os.environ.get("VOLTA_PACCO_MAX") or 6 * 1024 * 1024)
# Nell'altro verso hc exec rende solo i primi 8 MB dell'uscita: uno screenshot più grande arrivava tagliato, il JSON non
# si leggeva e il giro si fermava lì ogni volta, con le note dopo (#7885). Il base64 porta questo peso a 7,5 MB.
PNG_MAX = PACCO_MAX * 15 // 16


def lotti(pacco, limite=None):
    """Il pacco diviso in lotti il cui JSON sta sotto `limite` byte."""
    limite = limite or PACCO_MAX
    lotto, peso = [], 2
    for v in pacco:
        n = len(json.dumps(v)) + 2
        if n > limite and v.get("png"):
            v = dict(v, png=None)
            n = len(json.dumps(v)) + 2
        if lotto and peso + n > limite:
            yield lotto
            lotto, peso = [], 2
        lotto.append(v)
        peso += n
    if lotto:
        yield lotto


ATTESA_GIRO = FASI["giro_note"]  # tutto il giro: sta sotto il tetto "note" di TETTI (tetti.js)
ATTESA_CHIAMATA = FASI["chiamata_note"]  # una chiamata a un'altra macchina
RANGO = {"aperta": 0, "presa": 1, "risolta": 2, "scartata": 2}
CHIUSURA = ("stato", "chiusa_quando", "riassunto", "motivo")


def locale():
    """Il CODICE di qui, come modulo."""
    spazio = {}
    exec(CODICE, spazio)
    return spazio


def _canonico(d):
    return json.dumps(d, ensure_ascii=False, sort_keys=True)


def _dati(testo):
    """nota.json come dizionario; None se non si legge."""
    try:
        d = json.loads(testo)
    except (TypeError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def unisci(a, b):
    """Una nota sola da due copie della stessa nota. Commutativa e idempotente: non guarda gli orologi delle
    macchine, solo il contenuto. La base è la copia col testo canonico più piccolo, completata dall'altra nei
    campi nulli; il filo è l'unione delle voci; lo stato è il più avanti (aperta, presa, chiusa), e fra due
    chiusure diverse vince quella con chiusa_quando più recente, col suo riassunto o motivo."""
    if a is None or b is None:
        return a if b is None else b
    base, altra = sorted((a, b), key=_canonico)
    out = dict(base)
    for k, v in altra.items():
        if out.get(k) is None and v is not None:
            out[k] = v
    fili = [v for d in (a, b) for v in (d.get("filo") if isinstance(d.get("filo"), list) else [])]
    if fili:
        viste, filo = set(), []
        for v in sorted(fili, key=lambda v: (str(v.get("quando") or ""), str(v.get("chi") or ""), str(v.get("testo") or ""))
                        if isinstance(v, dict) else ("", "", "")):
            chiave = _canonico(v)
            if chiave not in viste:
                viste.add(chiave)
                filo.append(v)
        out["filo"] = filo

    def peso(d):
        return (RANGO.get(d.get("stato"), 0), str(d.get("chiusa_quando") or ""), str(d.get("stato") or ""))
    vince = max((a, b), key=peso)
    if peso(a) != peso(b):
        for k in CHIUSURA:
            out[k] = vince.get(k)
    return out


def testo(d):
    return json.dumps(d, ensure_ascii=False, indent=2)


# --- Le coppie scartate in Cerca doppioni (#6268) ------------------------------------------------------
# doppioni-scartati.json: { "<slug>|<slug>": { "n": N, "quando": ms } }. `n` conta i gesti della persona sulla
# coppia (dispari scartata, pari rimessa fra i doppioni, dati.js): fra due copie vale il conto più alto. Un
# numero solo è il file di prima del 21/11/2026 e vale n 1.
COPPIA = re.compile(r"^[a-z0-9][a-z0-9-]*\|[a-z0-9][a-z0-9-]*$")


def scarti(testo):
    """Le voci buone del file come { chiave: { n, quando } }. {} se il file non c'è, None se non si legge:
    un file rotto non si unisce e non si riscrive, porterebbe via gli scarti di prima."""
    if testo is None:
        return {}
    d = _dati(testo)
    if d is None:
        return None
    out = {}
    for k, v in d.items():
        n, quando = (v.get("n"), v.get("quando")) if isinstance(v, dict) else (1, v)
        if not COPPIA.match(k) or isinstance(n, bool) or not isinstance(n, int) or n < 1:
            continue
        if isinstance(quando, bool) or not isinstance(quando, (int, float)):
            if not isinstance(v, dict):
                continue
            quando = 0
        out[k] = {"n": n, "quando": quando}
    return out


def unisci_scarti(a, b):
    """Una lista sola da due copie. Commutativa e idempotente: per ogni coppia vale il conto più alto, e a
    pari conto (lo stesso gesto fatto su due macchine) l'ora più alta, che non cambia lo stato."""
    out = {}
    for k in set(a) | set(b):
        out[k] = max((v for v in (a.get(k), b.get(k)) if v), key=lambda v: (v["n"], v["quando"]))
    return out


def di_prova():
    """Vero per una finestra di prova (HERDR_APP_HOME fuori da ~/.config/herdr-app): i suoi scarti non vanno
    sulle macchine vere."""
    serie = os.path.join(os.path.expanduser("~"), ".config", "herdr-app")
    app = os.environ.get("HERDR_APP_HOME") or serie
    return os.path.normcase(os.path.abspath(app)) != os.path.normcase(os.path.abspath(serie))


def giro_doppioni(qui, remota, testo_la):
    """Le coppie scartate uguali da tutte e due le parti: "uguali", "scritte" o "salta" (un file rotto)."""
    testo_qua = qui["doppioni_leggi"]()
    a, b = scarti(testo_qua), scarti(testo_la)
    if a is None or b is None:
        return "salta"
    u = unisci_scarti(a, b)
    if u == a and u == b:
        return "uguali"
    nuovo = json.dumps(u, ensure_ascii=False, indent=1, sort_keys=True)
    if u != a:
        qui["doppioni_scrivi"]({"atteso": testo_qua, "json": nuovo})
    if u != b:
        remota.chiama("doppioni", stdin=json.dumps({"atteso": testo_la, "json": nuovo}))
    return "scritte"


class Remota:
    """Le tre chiamate a un'altra macchina, con remoto() di volta_sonda.py: il Python buono lo ricorda lui."""

    def __init__(self, nome, entro):
        self.nome, self.entro = nome, entro
        self.compresso = base64.b64encode(zlib.compress(CODICE.encode(), 9)).decode()

    def chiama(self, modo, arg="", stdin=None):
        codice = ("import base64,zlib,json;exec(zlib.decompress(base64.b64decode('%s')));"
                  "print(json.dumps(esegui(%r,%r)))" % (self.compresso, modo, arg))
        rc, out, err, py = remoto(self.nome, codice, attesa=ATTESA_CHIAMATA, entro=self.entro, entrata=stdin)
        if py is None:
            raise RuntimeError("nessun Python")
        if rc != 0:
            raise RuntimeError(ultima_riga(out, err, rc))
        d = leggi_json(out)
        if d.get("errore"):
            raise RuntimeError(str(d["errore"])[:200])
        return d


def giro(qui, remota):
    """Un giro con una macchina: {scaricate, spinte, unite, saltate}."""
    conto = {"scaricate": 0, "spinte": 0, "unite": 0, "saltate": 0}
    letto = remota.chiama("leggi")
    di_qua, di_la = qui["leggi"](), letto["note"]
    # le coppie scartate prima delle note: sono un file solo, e un guasto sulle note non le ferma
    if not di_prova():
        conto["doppioni"] = giro_doppioni(qui, remota, letto.get("doppioni"))
    pacco_qua, pacco_la = [], []

    def png_di_la(ident, peso):
        """Lo screenshot dell'altra macchina, o None se non c'è o è troppo grande: la nota arriva senza."""
        return remota.chiama("png", ident)["png"] if peso and peso <= PNG_MAX else None
    # Le note già scaricate si scrivono anche se un png dopo va in errore o il tempo scade (12/12/2026): prima
    # pacco_qua si perdeva tutto, e il giro dopo rifaceva gli stessi download da capo.
    try:
        for ident in sorted(set(di_qua) | set(di_la)):
            a, b = di_qua.get(ident), di_la.get(ident)
            if a is None:
                if _dati(b["json"]) is None:
                    continue
                png = png_di_la(ident, b.get("png"))
                pacco_qua.append({"id": ident, "atteso": None, "json": b["json"], "png": png})
                conto["scaricate"] += 1
                continue
            if b is None:
                if _dati(a["json"]) is None:
                    continue
                pacco_la.append({"id": ident, "atteso": None, "json": a["json"], "png": qui["png"](ident) if a.get("png") else None})
                conto["spinte"] += 1
                continue
            da, db = _dati(a["json"]), _dati(b["json"])
            u = unisci(da, db)
            if u is None:
                continue
            png_la = qui["png"](ident) if a.get("png") and not b.get("png") else None
            png_qua = png_di_la(ident, b.get("png")) if not a.get("png") else None
            if u != da or png_qua:
                pacco_qua.append({"id": ident, "atteso": a["json"], "json": testo(u) if u != da else a["json"], "png": png_qua})
            if u != db or png_la:
                pacco_la.append({"id": ident, "atteso": b["json"], "json": testo(u) if u != db else b["json"], "png": png_la})
            if u != da or u != db:
                conto["unite"] += 1
    finally:
        if pacco_qua:
            conto["saltate"] += len(qui["scrivi"](pacco_qua)["saltate"])
    if pacco_la:
        for lotto in lotti(pacco_la):
            conto["saltate"] += len(remota.chiama("scrivi", stdin=json.dumps(lotto))["saltate"])
    return conto


def una(qui, m, entro):
    """Il giro con la macchina `m`, col suo tempo nel registro (evento "note"): {esito, ...}."""
    if m.get("stato") not in (None, "connected"):
        return {"esito": "salta", "perche": m.get("perche") or m.get("stato")}
    with registro.Durata("note", fonte="note", macchina=m["nome"]) as dura:
        try:
            return {"esito": "ok", **giro(qui, Remota(m["nome"], entro))}
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as e:
            dura.esito, dura.errore = "errore", str(e)[:200]
            return {"esito": "errore", "errore": str(e)[:200]}


def sincronizza():
    """Un giro con tutte le macchine insieme (step 6, #5583): prima una dopo l'altra, e una macchina lenta
    teneva ferme le altre. Le scritture qui restano compare-and-swap: due giri sulla stessa nota non si
    cancellano, il secondo salta e il giro dopo rifà l'unione."""
    entro = time.monotonic() + ATTESA_GIRO
    qui = locale()
    lista = macchine()
    if lista is None:
        return {"esito": "errore", "errore": "Herdr non risponde", "macchine": {}}
    with ThreadPoolExecutor(max_workers=max(1, len(lista))) as ex:
        esiti = dict(zip([m["nome"] for m in lista], ex.map(lambda m: una(qui, m, entro), lista)))
    errori = sum(1 for e in esiti.values() if e["esito"] == "errore")
    return {"esito": "errore" if errori else "ok", "quando": time.time(), "macchine": esiti}


# Le risposte JSON per Volta escono in ASCII, come in volta_sonda.py (#5536, 12/12/2026): su Windows lo
# stdout verso una pipe è cp1252, un "→" faceva cadere print e un'accentata arrivava storta.
def main(argv):
    if not argv or argv[0] != "sincronizza":
        print(__doc__)
        return 2
    percorso = argv[2] if len(argv) > 2 and argv[1] == "--scrivi" else None
    d = sincronizza()
    if percorso:
        scrivi_atomico(percorso, d)
    print(json.dumps(d, ensure_ascii=True))
    return 0 if d["esito"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main(togli_entro(sys.argv[1:])))
