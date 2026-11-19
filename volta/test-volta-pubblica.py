#!/usr/bin/env python3
"""Banco dell'esito di volta/pubblica-mod.py (#6041, 18/11/2026).

  python3 volta/test-volta-pubblica.py

PB01 esito_banco: uscita 0, riassunto tutto verde e nessun ROSSO danno 0, e il riassunto si stampa.
PB02 un banco rosso (uscita 1, righe ROSSO, riassunto) dà 1 con i rossi e il riassunto, anche quando
     stderr finisce con un BrokenPipeError di un figlio.
PB03 un banco che cade prima del riassunto (Traceback) dà un codice diverso da 0 e cita la coda di stderr;
     un banco che esce 0 senza scrivere niente dà 1.
PB04 un banco che esce 0 con un riassunto non tutto verde, o con una riga ROSSO, dà 1.
PB05 interprete_banco: python3.13 nel PATH vince; senza, questo Python se è almeno 3.10; con 3.9 e senza
     python3.13 lo script si ferma e dice perché.
PB06 lancia_banco gira davvero un banco finto in una cartella di Arturo finta: uscita 0 senza riassunto
     dà 1, Traceback dà 1, tutto verde dà 0.
PB07 arturo_predefinito (#6117, 19/11/2026): senza ARTURO_HERDR vince la copia di Arturo in ~/src/arturo-herdr,
     anche se c'è quella dentro Documenti; con la sola copia dentro Documenti resta quella; ARTURO_HERDR vince
     su tutte e due.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("pubblica_mod", QUI / "pubblica-mod.py")
pm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pm)

VERDE = "herdr: 163/163 casi verdi\n"


def pb01() -> str:
    codice, righe = pm.esito_banco(0, "riga\n" + VERDE, "")
    if codice != 0 or righe != [VERDE.strip()]:
        return "tutto verde dà %d %r" % (codice, righe)
    return ""


def pb02() -> str:
    out = "ROSSO HZ23 eccezione TypeError\nherdr: 162/163 casi verdi\n"
    codice, righe = pm.esito_banco(1, out, "Traceback\nBrokenPipeError: [Errno 32] Broken pipe\n")
    if codice != 1:
        return "banco rosso dà %d" % codice
    if righe[0] != "ROSSO HZ23 eccezione TypeError" or "herdr: 162/163 casi verdi" not in righe:
        return "banco rosso non stampa rossi e riassunto: %r" % righe
    return ""


def pb03() -> str:
    codice, righe = pm.esito_banco(1, "", "Traceback (most recent call last):\n  File x\nNameError: nome\n")
    if codice == 0 or "NameError: nome" not in righe[-1]:
        return "Traceback dà %d %r" % (codice, righe)
    codice, righe = pm.esito_banco(0, "", "")
    if codice != 1 or "riassunto" not in righe[-1]:
        return "uscita 0 senza niente dà %d %r" % (codice, righe)
    return ""


def pb04() -> str:
    codice, _ = pm.esito_banco(0, "herdr: 160/163 casi verdi\n", "")
    if codice != 1:
        return "uscita 0 con 160/163 dà %d" % codice
    codice, _ = pm.esito_banco(0, "ROSSO HZ01 x\n" + VERDE, "")
    if codice != 1:
        return "uscita 0 con una riga ROSSO dà %d" % codice
    return ""


@contextlib.contextmanager
def path(cartella: str):
    prima = os.environ.get("PATH", "")
    os.environ["PATH"] = cartella
    try:
        yield
    finally:
        os.environ["PATH"] = prima


def pb05() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        finto = Path(tmp) / "python3.13"
        finto.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        finto.chmod(0o755)
        with path(tmp):
            if pm.interprete_banco((3, 9), "/usr/bin/python3") != str(finto):
                return "con python3.13 nel PATH non lo sceglie"
        vuota = Path(tmp) / "vuota"
        vuota.mkdir()
        with path(str(vuota)):
            if pm.interprete_banco((3, 12), "/qui/python") != "/qui/python":
                return "senza python3.13 non usa questo Python 3.12"
            try:
                pm.interprete_banco((3, 9), "/usr/bin/python3")
            except SystemExit as e:
                if "3.10" not in str(e.code):
                    return "con 3.9 si ferma senza dire la versione: %r" % e.code
            else:
                return "con 3.9 e senza python3.13 non si ferma"
    return ""


def pb06() -> str:
    casi = [("print('niente')\n", 1), ("raise RuntimeError('rotto')\n", 1),
            ("print('herdr: 3/3 casi verdi')\n", 0)]
    for corpo, atteso in casi:
        with tempfile.TemporaryDirectory() as tmp:
            banco = Path(tmp) / pm.BANCO_ARRIVO
            banco.parent.mkdir(parents=True)
            banco.write_text(corpo, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                codice = pm.lancia_banco(Path(tmp), sys.executable)
            if codice != atteso:
                return "banco finto %r dà %d invece di %d" % (corpo.strip(), codice, atteso)
    return ""


def pb07() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        casa = Path(tmp)
        src, doc = casa / "src/arturo-herdr", casa / "Documents/ClaudeCode/arturo-herdr"
        prima = {k: os.environ.get(k) for k in ("HOME", "ARTURO_HERDR")}
        try:
            os.environ["HOME"] = str(casa)
            os.environ.pop("ARTURO_HERDR", None)
            (doc / pm.ARRIVO).mkdir(parents=True)
            if pm.arturo_predefinito() != doc:
                return "con la sola copia dentro Documenti non sceglie quella: %s" % pm.arturo_predefinito()
            (src / pm.ARRIVO).mkdir(parents=True)
            if pm.arturo_predefinito() != src:
                return "con tutte e due le copie sceglie %s invece di ~/src/arturo-herdr" % pm.arturo_predefinito()
            os.environ["ARTURO_HERDR"] = str(casa / "altrove")
            if pm.arturo_predefinito() != casa / "altrove":
                return "ARTURO_HERDR non vince: %s" % pm.arturo_predefinito()
        finally:
            for k, v in prima.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    return ""


CASI = {"PB01": pb01, "PB02": pb02, "PB03": pb03, "PB04": pb04, "PB05": pb05, "PB06": pb06, "PB07": pb07}


def main() -> int:
    rossi = []
    for nome, caso in CASI.items():
        try:
            motivo = caso()
        except Exception as e:  # noqa: BLE001
            motivo = "eccezione %s: %s" % (type(e).__name__, e)
        if motivo:
            rossi.append("%s %s" % (nome, motivo))
    for r in rossi:
        print("ROSSO", r)
    print("pubblica: %d/%d casi verdi" % (len(CASI) - len(rossi), len(CASI)))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
