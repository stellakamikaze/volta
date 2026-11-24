#!/usr/bin/env python3
"""Banco del passo dei tester di volta/dirama.py (24/11/2026).

  python3 volta/test-volta-dirama.py

DR01 --solo e --senza-tester non pubblicano per i tester; senza i due il passo gira una volta, dopo le macchine.
DR02 il passo salta le macchine senza canale, quelle che non rispondono e quelle dove il programma non parte,
     e gira sulla prima che ha il canale.
DR03 l'uscita: 4 se le macchine sono allineate e i tester no, 0 se tutto è a posto, 2 se una macchina non
     risponde (anche coi tester rossi); con --json l'esito dei tester sta alla voce "tester".
DR04 PROGRAMMA_TESTER gira davvero: senza canale dice "salta"; con canale e clone lancia pubblica-beta.py e ne
     riporta l'ultima riga e l'uscita.
DR05 il --timeout passato a hc exec sta fra 1 e 600 secondi, il limite di hc.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("dirama", QUI / "dirama.py")
dr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dr)

MACCHINE = [{"name": "torre", "state": "connected"}, {"name": "studio", "state": "connected"},
            {"name": "spenta", "state": "unreachable", "why": "timeout"}]
GIRO = {"esito": "allineato", "commit": "abc1234", "tasti": {}}


def lancia(argv: list, macchine: list, tester_per: dict) -> tuple[int, str, list]:
    """main di dirama con macchine, firma e giri finti. tester_per: nome (None = qui) -> risposta del passo
    tester; una macchina che non c'è salta. Torna uscita, stdout e le macchine dove il passo tester è girato."""
    giri: list = []

    def gira(nome, programma=dr.PROGRAMMA, attesa=600):
        if programma == dr.PROGRAMMA_TESTER:
            giri.append(nome)
            return dict(tester_per.get(nome, {"salta": "niente canale"}))
        return dict(GIRO)
    vecchi = dr.gira, dr.macchine, dr.firma_tag
    dr.gira, dr.macchine, dr.firma_tag = gira, (lambda: macchine), (lambda: "volta-mod-9")
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc = dr.main(argv)
    finally:
        dr.gira, dr.macchine, dr.firma_tag = vecchi
    return rc, out.getvalue(), giri


OK = {"rc": 0, "esito": "VOLTA BETA OK: in volta-beta", "avanti": ""}
ROTTO = {"rc": 1, "esito": "VOLTA BETA ERRORE: canale vuoto", "avanti": ""}


def dr01() -> str:
    vive = MACCHINE[:2]
    for argv in (["--solo", "torre"], ["--senza-tester"]):
        rc, out, giri = lancia(argv, vive, {"studio": OK})
        if giri or "tester" in out:
            return "%s pubblica per i tester: giri %r" % (argv, giri)
    rc, out, giri = lancia([], vive, {"studio": OK})
    if giri != [None, "torre", "studio"] or "VOLTA BETA OK" not in out or rc != 0:
        return "senza flag: giri %r rc %d uscita %r" % (giri, rc, out[-200:])
    return ""


def dr02() -> str:
    rc, out, giri = lancia([], MACCHINE[:1] + [MACCHINE[2]] + MACCHINE[1:2], {"torre": OK, "studio": ROTTO})
    if giri != [None, "torre"]:
        return "il passo non si ferma alla prima col canale o prova la spenta: %r" % giri
    if "da torre" not in out:
        return "l'uscita non dice da dove: %r" % out[-200:]
    rc, out, giri = lancia([], MACCHINE[:2], {"torre": {"errore": "hc: timeout non valido"}, "studio": OK})
    if giri != [None, "torre", "studio"] or "da studio" not in out:
        return "una macchina dove il programma non parte ferma il passo: %r %r" % (giri, out[-200:])
    rc, out, giri = lancia([], MACCHINE[:2], {})
    if "nessuna macchina raggiunta ha pubblicato" not in out:
        return "senza canale da nessuna parte non lo dice: %r" % out[-200:]
    return ""


def dr05() -> str:
    # hc exec rifiuta un --timeout oltre 600 s (sonda dal vero del 24/11/2026)
    chiesti = []
    vecchio = dr.subprocess.run

    def run(argv, **kw):
        chiesti.append(argv)
        return subprocess.CompletedProcess(argv, 0, '{"salta": "x"}\n', "")
    dr.subprocess.run = run
    try:
        dr.tester([("torre", "torre", "connected", "")])
    finally:
        dr.subprocess.run = vecchio
    t = chiesti[0][chiesti[0].index("--timeout") + 1]
    if not 0 < int(t) <= 600:
        return "hc exec riceve --timeout %s" % t
    return ""


def dr03() -> str:
    vive = MACCHINE[:2]
    rc, out, _ = lancia([], vive, {"studio": ROTTO})
    if rc != 4 or "ERRORE · VOLTA BETA ERRORE: canale vuoto" not in out:
        return "tester rossi danno %d: %r" % (rc, out[-200:])
    rc, _, _ = lancia([], MACCHINE, {"studio": ROTTO})
    if rc != 2:
        return "macchina spenta coi tester rossi dà %d, non 2" % rc
    rc, out, _ = lancia(["--json"], vive, {"studio": OK})
    d = json.loads(out.strip().splitlines()[-1])
    if rc != 0 or d.get("tester", {}).get("macchina") != "studio" or "torre" not in d:
        return "--json: rc %d %r" % (rc, d)
    return ""


def dr04() -> str:
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        env = dict(os.environ, VOLTA_REPO=str(t / "repo"), VOLTA_CANALE=str(t / "canale"))
        r = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA_TESTER, capture_output=True, text=True, env=env)
        if json.loads(r.stdout.strip().splitlines()[-1]).get("salta") is None:
            return "senza canale non salta: %r" % r.stdout
        (t / "canale" / "app").mkdir(parents=True)
        (t / "canale" / "app" / "latest.json").write_text("{}", encoding="utf-8")
        (t / "repo" / "volta").mkdir(parents=True)
        (t / "repo" / "volta" / "pubblica-beta.py").write_text(
            "import sys\nprint('riga')\nprint('VOLTA BETA ERRORE: prova')\nsys.exit(1)\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA_TESTER, capture_output=True, text=True, env=env)
        d = json.loads(r.stdout.strip().splitlines()[-1])
        if d.get("rc") != 1 or d.get("esito") != "VOLTA BETA ERRORE: prova":
            return "pubblica-beta.py finto non riportato: %r %s" % (d, r.stderr[-200:])
    return ""


CASI = {"DR01": dr01, "DR02": dr02, "DR03": dr03, "DR04": dr04, "DR05": dr05}


def main() -> int:
    rossi = []
    for nome, caso in CASI.items():
        try:
            motivo = caso()
        except Exception as e:  # noqa: BLE001 - un caso che cade è rosso, non ferma il banco
            motivo = "eccezione %s: %s" % (type(e).__name__, e)
        if motivo:
            rossi.append(nome)
            print("ROSSO %s %s" % (nome, motivo))
    print("dirama: %d/%d casi verdi" % (len(CASI) - len(rossi), len(CASI)))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
