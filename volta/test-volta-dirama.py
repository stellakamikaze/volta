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
DR06 PROGRAMMA gira davvero: se git non entra su GitHub (via ssh gh non legge il portachiavi del Mac) fa partire
     il LaunchAgent del mod e ne riporta l'esito; senza quell'errore non lo tocca; un kickstart fallito lo dice.
DR07 PROGRAMMA mette ~/.local/bin, /opt/homebrew/bin e /usr/local/bin davanti al PATH di ssh, che resta in coda
     (27/11/2026, #6737).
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


FINTO_VM = r'''
import json, os, sys
from pathlib import Path
qui = Path(__file__).resolve().parent
a = sys.argv[1:]
if a[:1] == ["controlla"]:
    print(os.environ.get("FINTO_CONTROLLA", "ALLINEATO"))
elif a[:1] == ["stato"]:
    f = qui / "stato.json"
    print(f.read_text() if f.is_file() else json.dumps({"esito": "errore", "controllato": 1}))
'''
FINTO_LAUNCHCTL = r'''#!/bin/sh
echo "$@" > "$FINTO_DIR/kick.txt"
[ -n "$FINTO_KICK_ROTTO" ] && { echo "Could not find service" >&2; exit 113; }
echo '{"esito": "allineato", "controllato": 99}' > "$FINTO_DIR/app/stato.json"
'''


def dr06() -> str:
    # Via ssh gh non legge il portachiavi del Mac: PROGRAMMA fa partire il LaunchAgent e ne aspetta l'esito
    if sys.platform != "darwin":
        return ""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "app").mkdir()
        (t / "bin").mkdir()
        (t / "app" / "volta_mod.py").write_text(FINTO_VM, encoding="utf-8")
        lc = t / "bin" / "launchctl"
        lc.write_text(FINTO_LAUNCHCTL, encoding="utf-8")
        lc.chmod(0o755)
        base = dict(os.environ, HERDR_APP_HOME=str(t / "app"), FINTO_DIR=str(t), VOLTA_DIRAMA_PASSO="0.05",
                    VOLTA_DIRAMA_ATTESA="3", PATH=str(t / "bin") + os.pathsep + os.environ.get("PATH", ""))

        def giro(**extra) -> dict:
            r = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA, capture_output=True, text=True,
                               env=dict(base, **extra), timeout=30)
            return json.loads(r.stdout.strip().splitlines()[-1])
        giro()
        if (t / "kick.txt").exists():
            return "senza errore di accesso il LaunchAgent parte lo stesso"
        errore = "ERRORE: fatal: could not read Username for 'https://github.com': terminal prompts disabled"
        d = giro(FINTO_CONTROLLA=errore)
        kick = (t / "kick.txt").read_text() if (t / "kick.txt").exists() else ""
        if "kickstart" not in kick or "org.stellakamikaze.volta.mod" not in kick:
            return "errore di accesso senza kickstart: %r" % kick
        if d.get("esito") != "allineato" or "dal LaunchAgent: allineato" not in d.get("passi", []):
            return "esito del LaunchAgent non riportato: %r" % d
        (t / "app" / "stato.json").unlink()
        d = giro(FINTO_CONTROLLA=errore, FINTO_KICK_ROTTO="1")
        if not any(p.startswith("LaunchAgent non partito: Could not find service") for p in d.get("passi", [])):
            return "kickstart fallito non detto: %r" % d
    return ""


FINTO_VM_PATH = r'''import os, sys
from pathlib import Path
(Path(os.environ["FINTO_DIR"]) / "path.txt").write_text(os.environ.get("PATH", ""))
print("ALLINEATO")
'''


def dr07() -> str:
    # Via hc exec il PATH è quello di ssh: ~/.local/bin, Homebrew e /usr/local/bin vanno davanti, non in coda (#6737)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "app").mkdir()
        (t / "app" / "volta_mod.py").write_text(FINTO_VM_PATH, encoding="utf-8")
        ssh = os.pathsep.join(["/usr/bin", "/bin"])
        env = dict(os.environ, HERDR_APP_HOME=str(t / "app"), FINTO_DIR=str(t), HOME=str(t), PATH=ssh)
        subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA, capture_output=True, text=True, env=env,
                       timeout=30)
        f = t / "path.txt"
        if not f.is_file():
            return "volta_mod.py non lanciato"
        parti = f.read_text().split(os.pathsep)
        attese = [str(t / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin"]
        if parti[:3] != attese:
            return "PATH senza le tre cartelle davanti: %r" % parti
        if parti[3:] != ["/usr/bin", "/bin"]:
            return "PATH di ssh perso o spostato: %r" % parti
    return ""


CASI = {"DR01": dr01, "DR02": dr02, "DR03": dr03, "DR04": dr04, "DR05": dr05, "DR06": dr06, "DR07": dr07}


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
