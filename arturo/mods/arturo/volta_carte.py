"""Volta: le prove di una carta della Coda (#5720, 15/11/2026).

Una carta (hooks/carta-sessione.py) porta le prove come percorsi della macchina dove gira la sessione:
screenshot e video. La vista Coda (coda.js) mostra solo le immagini che stanno nella cartella dell'app di
Herdr (gpui-kit assets.rs), quindi questo script ne fa una copia lì, anche da un'altra macchina.

  python3 volta_carte.py prova <macchina|qui> <percorso> <destinazione>

Stampa una riga JSON: {"ok": true, "byte": N} oppure {"errore": "..."}. Una copia che c'è già non si rifà.
Le altre macchine passano da herdr-core (hc exec --on, come volta_note.py), con python3 e poi python.
Tetto MAX_BYTE: una prova più grande resta dov'è, e la carta mostra il percorso.
"""
import base64
import json
import os
import subprocess
import sys
# Niente .pyc nella cartella del mod: Herdr ricarica il mod a ogni file nuovo (#5556, come volta_note.py).
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from volta_sonda import errore_hc, hc, non_parte  # noqa: E402

MAX_BYTE = 8 * 1024 * 1024
ATTESA = 40
ESTENSIONI = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".mov")
# Il codice che gira sull'altra macchina: legge il file in base64, entro il tetto.
LEGGI = ("import base64,json,os,sys;p=sys.argv[1];n=os.path.getsize(p) if os.path.isfile(p) else -1;"
         "print(json.dumps({'manca':True} if n<0 else {'grande':n} if n>%d else "
         "{'b64':base64.b64encode(open(p,'rb').read()).decode()}))" % MAX_BYTE)


def scrivi(dest, dati):
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    tmp = "%s.%d.tmp" % (dest, os.getpid())
    with open(tmp, "wb") as fh:
        fh.write(dati)
    os.replace(tmp, dest)
    return {"ok": True, "byte": len(dati)}


def da_qui(percorso):
    p = os.path.expanduser(percorso)
    if not os.path.isfile(p):
        return None, "la prova non c'è più"
    if os.path.getsize(p) > MAX_BYTE:
        return None, "la prova è più grande di 8 MB"
    with open(p, "rb") as fh:
        return fh.read(), None


def da_la(macchina, percorso):
    ultimo = "nessun Python"
    for py in ("python3", "python"):
        argv = hc() + ["exec", "--on", macchina, "--timeout", str(ATTESA), py, "-c", LEGGI, percorso]
        try:
            r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=ATTESA + 5, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            return None, "%s non ha risposto in tempo" % macchina
        if non_parte(r.stdout, r.stderr):
            ultimo = "%s non ha %s" % (macchina, py)
            continue
        riga = (r.stdout.strip().splitlines() or [""])[-1]
        try:
            d = json.loads(riga)
        except ValueError:
            d = None
        # hc scrive i suoi errori come {"error": {...}} sulla stessa uscita: non è una prova vuota
        if not isinstance(d, dict) or not ({"manca", "grande", "b64"} & set(d)):
            return None, errore_hc(riga or r.stderr) or "%s non risponde" % macchina
        if d.get("manca"):
            return None, "la prova non c'è più su %s" % macchina
        if d.get("grande"):
            return None, "la prova è più grande di 8 MB"
        try:
            return base64.b64decode(d.get("b64") or ""), None
        except ValueError:
            return None, "la prova è arrivata a metà"
    return None, ultimo


def prova(macchina, percorso, dest):
    if not percorso.lower().endswith(ESTENSIONI):
        return {"errore": "non è un'immagine né un video"}
    dest = os.path.expanduser(dest)
    if os.path.isfile(dest):
        return {"ok": True, "byte": os.path.getsize(dest), "gia": True}
    dati, errore = da_qui(percorso) if macchina in ("qui", "") else da_la(macchina, percorso)
    return {"errore": errore} if errore else scrivi(dest, dati)


def main(argv):
    if len(argv) != 4 or argv[0] != "prova":
        print(json.dumps({"errore": "uso: volta_carte.py prova <macchina|qui> <percorso> <destinazione>"}))
        return 2
    print(json.dumps(prova(argv[1], argv[2], argv[3]), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
