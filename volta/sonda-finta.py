#!/usr/bin/env python3
"""sonda-finta: la sonda della finestra di prova (volta/prova-dal-vero.py).

La finestra di prova la chiama al posto di volta_sonda.py (chiave `volta` di arturo.json), con gli stessi
argomenti:

  volta …    l'elenco delle sessioni: passa alla sonda vera del mod di prova, che legge soltanto;
  nasci …    non fa nascere niente: scrive una riga in nascite.jsonl e risponde come la sonda vera
             ({"id", "sessionId", "attach", "macchina", "progetto", "cartella"});
  il resto   (apri, azione, congeda, sposta, rinomina, fork, duplica, servizio, …) agisce su sessioni vere:
             rifiutato con {"errore": …} ed exit 1.

Ogni chiamata lascia una riga in sonda.jsonl. Dove stanno i file lo dice finti.json, accanto a questo file:
lo scrive `prepara`. Solo libreria standard, Python 3.9+.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

QUI = Path(__file__).resolve().parent
# Quanto resta aperta la scheda di una sessione finta, in secondi.
SCHEDA_FINTA = 900


def annota(dove: Path, riga: dict) -> None:
    with open(dove, "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), **riga}, ensure_ascii=False) + "\n")


def senza_entro(argv: list) -> list:
    """`--entro SECONDI` in testa lo mette Volta per ogni comando della sonda: qui non serve."""
    return argv[2:] if argv[:1] == ["--entro"] and len(argv) >= 2 else list(argv)


def nasci(argv: list, finti: dict) -> dict:
    testa = argv[:argv.index("--")] if "--" in argv else argv
    prompt = " ".join(argv[argv.index("--") + 1:]) if "--" in argv else ""
    if not testa:
        return {"errore": "sonda finta: nasci vuole la macchina"}
    progetto = testa[testa.index("--progetto") + 1] if "--progetto" in testa[:-1] else None
    corto = "pv" + uuid.uuid4().hex[:6]
    nata = {"id": corto, "sessionId": str(uuid.uuid4()), "macchina": testa[0] or "qui", "progetto": progetto, "cartella": None,
            "attach": ["/bin/sh", "-c", "echo 'sessione finta %s'; exec sleep %d" % (corto, SCHEDA_FINTA)]}
    annota(Path(finti["nascite"]), {"id": corto, "macchina": nata["macchina"], "progetto": progetto, "prompt": prompt})
    return nata


def main(argv: list) -> int:
    try:
        finti = json.loads((QUI / "finti.json").read_text(encoding="utf-8"))
        registro, vera = Path(finti["sonda_log"]), finti["sonda_vera"]
        Path(finti["nascite"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(json.dumps({"errore": "sonda finta: finti.json non si legge (%s)" % type(e).__name__}))
        return 1
    resto = senza_entro(argv)
    verbo = resto[0] if resto else ""
    if verbo == "volta":
        annota(registro, {"verbo": verbo, "argv": resto[1:], "esito": "passata alla sonda vera"})
        return subprocess.call([sys.executable, vera, *argv], stdin=subprocess.DEVNULL)
    if verbo == "nasci":
        esito = nasci(resto[1:], finti)
        annota(registro, {"verbo": verbo, "argv": resto[1:], "esito": "errore" if "errore" in esito else "finta"})
    else:
        esito = {"errore": "sonda finta: %s non si prova, agisce su sessioni vere" % (verbo or "un comando vuoto")}
        annota(registro, {"verbo": verbo, "argv": resto[1:], "esito": "rifiutato"})
    print(json.dumps(esito, ensure_ascii=True))
    return 0 if "errore" not in esito else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
