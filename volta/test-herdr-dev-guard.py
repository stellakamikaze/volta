#!/usr/bin/env python3
"""Banco di herdr-dev-guard.py (18/11/2026): HD01-HD21.

python3 volta/test-herdr-dev-guard.py   (esce 1 se un caso è rosso)

La guardia agisce solo su macOS (il dialogo dei permessi di Documenti esiste solo lì): sugli altri sistemi
il banco lo dice ed esce 0. Su Windows shlex in modo posix mangia le barre rovesciate dei percorsi, e i casi
non direbbero niente sulla guardia vera.
"""
import importlib.util
import json
import os
import subprocess
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
if sys.platform != "darwin":
    print("herdr-dev-guard: SALTATO, la guardia agisce solo su macOS")
    sys.exit(0)
spec = importlib.util.spec_from_file_location("g", os.path.join(QUI, "herdr-dev-guard.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

H = os.path.expanduser("~")
DOC = os.path.join(H, "Documents", "ClaudeCode", "volta-celeste", ".claude", "worktrees", "w")
SRC = os.path.join(H, "src", "volta-celeste")
BIN = SRC + "/target/release/herdr-app"
mai = lambda p: False
sempre = lambda p: True

CASI = [
    # (codice, comando, cwd, firma, bloccato?)
    ("HD01", BIN + " --version", DOC, mai, False),
    ("HD02", "env HERDR_APP_HOME=/tmp/a HC_SESSION=p /opt/homebrew/bin/timeout 8 " + BIN + " 2>&1 | tail -5", DOC, mai, True),
    ("HD03", BIN + " check arturo/mods/arturo", DOC, mai, True),
    ("HD04", BIN + " check arturo/mods/arturo", SRC, mai, False),
    ("HD05", "cd ~/src/volta-celeste && target/release/herdr-app check arturo/mods/arturo", DOC, mai, False),
    ("HD06", BIN + " do arturo.guida", SRC, sempre, False),
    ("HD07", "ls -la " + BIN + "; codesign -dv " + BIN, DOC, mai, False),
    ("HD08", "for m in arturo/mods/*/; do " + BIN + " check $m; done", DOC, mai, True),
    ("HD09", DOC + "/target/release/herdr-app check /tmp/x", SRC, sempre, True),
    ("HD10", "herdr-app shot /tmp/a.png", DOC, mai, False),
    ("HD11", BIN + " check ~/Documents/ClaudeCode/arturo/mods/arturo", SRC, mai, True),
    ("HD12", "cargo build --release && " + BIN + " shot x.png", SRC, mai, True),
    # cargo run lancia target/*/herdr-app senza nominarlo (revisione del 5/12/2026)
    ("HD14", "cargo run --release -- shot x.png", DOC, mai, True),
    ("HD15", "cd ~/Documents/ClaudeCode/volta-celeste && RUST_LOG=debug cargo r", SRC, mai, True),
    ("HD16", "cargo run --release -- check arturo/mods/arturo", SRC, mai, False),
    ("HD17", "cargo run -- --version", DOC, mai, False),
    ("HD18", "cargo build --release && cargo test", DOC, mai, False),
    # le opzioni prima di run e la firma, che cargo run può perdere (secondo giro del 5/12/2026)
    ("HD19", "cargo --locked run --release", DOC, mai, True),
    ("HD20", "cargo -q --config x=1 --color always run -- shot x.png", DOC, mai, True),
    ("HD21", "cargo run --release -- shot x.png", SRC, sempre, True),
]

rossi = 0
for codice, comando, cwd, firma, atteso in CASI:
    esito = g.decidi(comando, cwd, firma=firma) is not None
    if esito != atteso:
        rossi += 1
        print("ROSSO %s: atteso %s, avuto %s · %s" % (codice, "blocco" if atteso else "passa",
                                                       "blocco" if esito else "passa", comando))
# il file intero, come lo chiama il dispatcher: rc 2 e motivo su stdout
if sys.platform == "darwin":
    r = subprocess.run([sys.executable, os.path.join(QUI, "herdr-dev-guard.py")],
                       input=json.dumps({"tool_input": {"command": BIN}, "cwd": DOC}),
                       capture_output=True, text=True)
    if r.returncode != 2 or "Arturo firma locale" not in r.stderr:
        rossi += 1
        print("ROSSO HD13: il file intero non blocca (rc %s)" % r.returncode)
print("herdr-dev-guard: %d casi, %d rossi" % (len(CASI) + 1, rossi))
sys.exit(1 if rossi else 0)
