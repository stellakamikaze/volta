"""Volta: le schede, gli elenchi interattivi che Claude mostra nel pannello laterale (21/12/2026).

  python3 volta_scheda.py apri FILE.json [--sessione ID]   controlla la scheda e la mostra accanto alla sessione
  python3 volta_scheda.py nomi ID@VERSIONE AZIONE=1-3,7 …  le righe scelte, coi valori (dal messaggio della persona)
  python3 volta_scheda.py chiudi [ID] [--sessione ID]      toglie quella lista, o tutte quelle della sessione

FILE.json:
  {"id": "giochi", "titolo": "Giochi", "sotto": "una riga facoltativa",
   "colonne": [{"id": "nome", "nome": "Gioco"},
               {"id": "gb", "nome": "GB", "tipo": "numero", "somma": true, "unita": "GB", "largo": 56},
               {"id": "tipo", "nome": "Tipo", "filtro": true, "largo": 84}],
   "azioni": [{"id": "tieni", "nome": "Tieni"}, {"id": "cancella", "nome": "Cancella", "tono": "attenzione"}],
   "righe": [{"nome": "Indika", "gb": 48.6, "tipo": "setup", "scelta": "tieni",
              "perche": "Finito a metà, e il salvataggio c'è ancora.", "link": "https://…"}]}
La prima colonna è il nome e prende lo spazio che resta. "scelta" (facoltativa) è l'azione che Claude propone:
si vede in grigio col punto di domanda e non conta come una scelta finché la persona non la segna o la accetta.
"perche" e "link" (facoltativi, solo https) spiegano la riga: il pannello li mostra sotto l'elenco quando la persona la
clicca. Per un elenco di proposte ogni riga vuole il suo perché, al più 300 caratteri.
Se l'elenco cambia, `apri` di nuovo con lo stesso id: le righe con lo stesso nome tengono scelta e nota della persona.
Con un id nuovo la lista si aggiunge: il pannello ne tiene cinque per sessione, una linguetta ciascuna (29/12/2026, #7990).
Senza "azioni" è una lista di soli commenti. La persona può aggiungere righe sue: arrivano nel messaggio.

La finestra della persona può stare su un'altra macchina: la scheda va in ~/.cache/volta-schede/<sessione>.json
qui e su ogni macchina collegata di Herdr, e il mod la legge per la sessione davanti (schedaui.js). Una copia per
versione resta qui in archivio/: `nomi` legge quella, e così i numeri valgono per l'elenco che la persona ha visto.
La scheda non esegue niente: le scelte tornano come messaggio nella sessione, con le note che la persona ha scritto
(una per riga e una generale). Le note stanno per intero nel messaggio: `nomi` rilegge solo le righe scelte.
"""
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
# Niente .pyc nella cartella del mod: Herdr lo ricaricherebbe (vedi volta_note.py).
sys.dont_write_bytecode = True

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from volta_sonda import FASI, macchine, remoto, scrivi_atomico, ultima_riga  # noqa: E402

ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}\Z")
SESSIONE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z-]{7,63}\Z")
RIGHE_MAX = 2000
AZIONI_MAX = 5
ALTRE_MAX = 4   # le liste di una sessione oltre all'ultima: di più, le linguette non si leggono
PERCHE_MAX = 300   # quattro righe nel pannello di lato: di più toglie posto all'elenco
LINK = re.compile(r"^https://[^\s\"'<>\\]{3,2000}\Z")   # come LINK di scheda.js, che non apre altro
RISERVATE = {"scelta": "all'azione proposta", "perche": "al perché della riga", "link": "al link della riga"}
ATTESA_MACCHINA = FASI["chiamata_note"]  # come una chiamata delle note: un file piccolo su un'altra macchina

# Di là: scrive (testo su stdin) o toglie la scheda della sessione argv[1]. Il JSON arriva in ASCII.
CODICE = r'''
import os, sys
d = os.path.join(os.path.expanduser("~"), ".cache", "volta-schede")
f = os.path.join(d, sys.argv[1] + ".json")
t = sys.stdin.read()
if t.strip():
    os.makedirs(d, exist_ok=True)
    with open(f + ".tmp", "w", encoding="utf-8") as h:
        h.write(t)
    os.replace(f + ".tmp", f)
elif os.path.exists(f):
    os.remove(f)
'''


class Errore(Exception):
    pass


def cartella():
    return os.environ.get("VOLTA_SCHEDE") or os.path.join(os.path.expanduser("~"), ".cache", "volta-schede")


def controlla(d):
    """La scheda pulita, con la sua versione. Un errore dice cosa correggere."""
    if not isinstance(d, dict):
        raise Errore("la scheda è un oggetto JSON")
    if not ID.match(str(d.get("id") or "")):
        raise Errore("id: minuscole, cifre e trattini")
    if not str(d.get("titolo") or "").strip():
        raise Errore("manca il titolo")
    d = {**d, "azioni": d.get("azioni") or []}
    for campo in ("colonne", "azioni", "righe"):
        v = d[campo] if campo == "azioni" else d.get(campo)
        if not isinstance(v, list) or not (v or campo == "azioni") or not all(isinstance(x, dict) for x in v):
            raise Errore("%s: un elenco di oggetti, non vuoto" % campo)
    if len(d["righe"]) > RIGHE_MAX or len(d["azioni"]) > AZIONI_MAX:
        raise Errore("al più %d righe e %d azioni" % (RIGHE_MAX, AZIONI_MAX))
    for campo in ("colonne", "azioni"):
        ids = [x.get("id") for x in d[campo]]
        if not all(ID.match(str(i or "")) for i in ids) or len(set(ids)) != len(ids) or not all(x.get("nome") for x in d[campo]):
            raise Errore("%s: ognuna vuole un id suo (minuscole, cifre, trattini) e un nome" % campo)
    for c in d["colonne"]:
        if c["id"] in RISERVATE:
            raise Errore('colonne: "%s" è riservato %s' % (c["id"], RISERVATE[c["id"]]))
    if any(a["id"] == "nessuna" for a in d["azioni"]):
        raise Errore('azioni: "nessuna" è riservato alle righe senza scelta')
    azioni = {a["id"] for a in d["azioni"]}
    for n, r in enumerate(d["righe"], 1):
        if not str(r.get(d["colonne"][0]["id"]) or "").strip():
            raise Errore("riga %d: manca %s" % (n, d["colonne"][0]["id"]))
        for c in d["colonne"]:
            v = r.get(c["id"])
            numero = isinstance(v, (int, float)) and not isinstance(v, bool)
            if v is not None and (not numero if c.get("tipo") == "numero" else not isinstance(v, str)):
                raise Errore("riga %d: %s deve essere un %s" % (n, c["id"], "numero" if c.get("tipo") == "numero" else "testo"))
        if r.get("scelta") is not None and r["scelta"] not in azioni:
            raise Errore("riga %d: la scelta %r non è fra le azioni" % (n, r["scelta"]))
        p = r.get("perche")
        if p is not None and (not isinstance(p, str) or not p.strip() or len(p) > PERCHE_MAX):
            raise Errore("riga %d: perche è un testo, al più %d caratteri" % (n, PERCHE_MAX))
        if r.get("link") is not None and not (isinstance(r["link"], str) and LINK.match(r["link"])):
            raise Errore("riga %d: link è un indirizzo https" % n)
    pulita = {k: d[k] for k in ("id", "titolo", "sotto", "colonne", "azioni", "righe") if d.get(k) not in (None, [])}
    pulita["versione"] = hashlib.sha256(json.dumps(pulita, sort_keys=True).encode()).hexdigest()[:8]
    return pulita


def aperte(file):
    """Le liste della sessione, dalla più vecchia: il file ha in cima l'ultima, che anche un mod di prima sa leggere."""
    try:
        with open(file, encoding="utf-8") as f:
            base = json.load(f)
        altre = base.pop("altre", None) or []
        return [x for x in [*altre, base] if isinstance(x, dict) and x.get("id")]
    except (OSError, ValueError, AttributeError, TypeError):
        return []


def ovunque(sessione, testo):
    """Porta la scheda (o la toglie, con testo vuoto) sulle macchine collegate: {nome: "ok" o il motivo}."""
    def una(m):
        try:
            rc, out, err, _ = remoto(m["nome"], CODICE, [sessione], attesa=ATTESA_MACCHINA, entrata=testo or "\n")
            return "ok" if rc == 0 else ultima_riga(out, err, rc)
        except (RuntimeError, OSError, ValueError) as e:
            return str(e)[:200]
    lista = macchine()
    if lista is None:
        return {"Herdr": "non risponde"}
    vive = [m for m in lista if m.get("stato") in (None, "connected")]
    with ThreadPoolExecutor(max_workers=max(1, len(vive))) as ex:
        return dict(zip([m["nome"] for m in vive], ex.map(una, vive)))


def numeri(testo, quante):
    """"1-3,7" → [1, 2, 3, 7]"""
    fuori = []
    for pezzo in testo.split(","):
        m = re.match(r"^(\d+)(?:-(\d+))?\Z", pezzo)
        a, b = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else (0, 0)
        if not 1 <= a <= b <= quante:
            raise Errore("%r non è un intervallo di righe fra 1 e %d" % (pezzo, quante))
        fuori += range(a, b + 1)
    return fuori


def nomi(chiave, coppie):
    ident, _, versione = chiave.partition("@")
    if not ID.match(ident) or not re.match(r"^[0-9a-f]{8}\Z", versione):
        raise Errore("la scheda si nomina ID@VERSIONE, come nel messaggio")
    try:
        with open(os.path.join(cartella(), "archivio", chiave + ".json"), encoding="utf-8") as f:
            d = json.load(f)
    except OSError:
        raise Errore("la scheda %s non è su questa macchina" % chiave) from None
    azioni = {a["id"]: a["nome"] for a in d["azioni"]}
    visti = {}
    for c in coppie:
        azione, _, testo = c.partition("=")
        if azione not in azioni:
            raise Errore("azione sconosciuta: %s" % azione)
        righe = numeri(testo, len(d["righe"]))
        for n in righe:
            if n in visti:
                raise Errore("la riga %d sta in %s e in %s" % (n, visti[n], azione))
            visti[n] = azione
        print("%s (%d)" % (azioni[azione], len(righe)))
        for n in righe:
            r = d["righe"][n - 1]
            print("  %d. %s" % (n, " · ".join(str(r[x["id"]]) for x in d["colonne"] if r.get(x["id"]) is not None)))


def main(argv):
    for f in (sys.stdout, sys.stderr):  # su Windows una pipe è cp1252
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    sessione = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    if "--sessione" in argv[:-1]:
        i = argv.index("--sessione")
        sessione = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    try:
        if argv[:1] == ["nomi"] and len(argv) > 2:
            nomi(argv[1], argv[2:])
            return 0
        if not (argv[:1] == ["apri"] and len(argv) == 2 or argv[:1] == ["chiudi"] and len(argv) < 3):
            print(__doc__, file=sys.stderr)
            return 2
        if not SESSIONE.match(sessione):
            raise Errore("manca la sessione: lancia da una sessione di Claude Code, o usa --sessione ID")
        mio = os.path.join(cartella(), sessione + ".json")
        d, liste = None, aperte(mio)
        if argv[0] == "apri":
            with open(argv[1], encoding="utf-8") as f:
                d = controlla(json.load(f))
            scrivi_atomico(os.path.join(cartella(), "archivio", "%s@%s.json" % (d["id"], d["versione"])), d)
            liste = [x for x in liste if x["id"] != d["id"]][-ALTRE_MAX:] + [{**d, "quando": int(time.time() * 1000)}]
        elif len(argv) == 2:
            resto = [x for x in liste if x["id"] != argv[1]]
            if len(resto) == len(liste):
                raise Errore("la sessione non ha una lista %s" % argv[1])
            liste = resto
        else:
            liste = []
        intero = {**liste[-1], **({"altre": liste[:-1]} if liste[1:] else {})} if liste else None
        if intero:
            scrivi_atomico(mio, intero)
        elif os.path.exists(mio):
            os.remove(mio)
        esiti = ovunque(sessione, json.dumps(intero) if intero else "")
    except (Errore, OSError, ValueError) as e:
        print("scheda: %s" % e, file=sys.stderr)
        return 1
    print(json.dumps({"scheda": "%s@%s" % (d["id"], d["versione"]) if d else None, "righe": len(d["righe"]) if d else 0, "liste": len(liste),
                      "macchine": {"qui": "ok", **esiti}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
