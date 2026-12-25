"""Salti dichiarati (31/10/2026, #4383).

Un controllo che qui non si può provare non è né verde né rosso: esce come SALTO col suo codice, e
il gate lo conta nell'esito. In Volta dichiara() lo usano test_herdr.py --avvelena, per i veleni dei casi
che chiedono file di Arturo, e i banchi che saltano una parte di un caso. Un caso che non può girare per
intero solleva Salto, e il suo banco lo toglie dal conto dei verdi (lotto 9, #7506).

12/12/2026: restano MOTIVO e dichiara(). link(), SaltoWindows e cartella_prova() erano copie della
versione di Arturo, e nessun banco di Volta li chiamava.
"""
from __future__ import annotations

import os
import shutil

MOTIVO = ("Windows non concede i link simbolici (WinError 1314): "
          "con la Modalità sviluppatore il controllo si prova")

NIENTE_GPG = "gpg non c'è nel PATH, o è quello di Windows: il rifiuto di una firma GPG non si prova"


def c_e_gpg() -> bool:
    """Vero se gpg può fare una chiave di prova. Quello di Windows non la fa in una GNUPGHOME a parte (exit 2, #6396)."""
    return os.name != "nt" and shutil.which("gpg") is not None


class Salto(Exception):
    """Il caso non può girare qui, e il messaggio dice perché: non è verde e non è rosso."""


def dichiara(codice: str, motivo: object = MOTIVO) -> None:
    """Stampa la riga SALTO e la aggiunge al file $ARTURO_SALTI, che il gate riporta nell'esito."""
    riga = f"SALTO {codice}: {motivo}"
    print(riga)
    percorso = os.environ.get("ARTURO_SALTI")
    if percorso:
        with open(percorso, "a", encoding="utf-8") as f:
            f.write(riga + "\n")
