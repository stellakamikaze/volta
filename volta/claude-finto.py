#!/usr/bin/env python3
"""claude-finto: il Claude della finestra di prova (volta/prova-dal-vero.py, #6982).

`ambiente` lo mette in VOLTA_COMPITO_CLAUDE: gli script del mod che chiedono qualcosa a un modello piccolo
(volta_compito.py, volta_esempio.py) lanciano lui, e la prova non chiama nessun modello. Annota gli argomenti e il
testo ricevuto in una riga di claude.jsonl, accanto a sé, e stampa sempre lo stesso esempio di S21. `esempio_dura` di
finti.json (rallenta() di prova-dal-vero.py) dice quanti secondi ci mette. Solo libreria standard, Python 3.9+.
"""
import json
import sys
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
ESEMPIO = {"strumento": "Notion", "campi": {"titolo": "Titolo", "progetto": "Cliente", "scadenza": "Scadenza", "stato": None},
           "task": [{"titolo": "Mandare le bozze della copertina", "progetto": "Bar Lucerna", "giorni": 3, "stato": None},
                    {"titolo": "Scegliere la carta del catalogo", "progetto": "Studio Ortica", "giorni": 9, "stato": None},
                    {"titolo": "Chiamare la tipografia per i tempi", "progetto": "Bar Lucerna", "giorni": -1, "stato": None}]}

if __name__ == "__main__":
    testo = sys.stdin.read()
    with open(QUI / "claude.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"argv": sys.argv[1:], "testo": testo}, ensure_ascii=False) + "\n")
    time.sleep(json.loads((QUI / "finti.json").read_text(encoding="utf-8")).get("esempio_dura", 0))
    print(json.dumps(ESEMPIO, ensure_ascii=False))
