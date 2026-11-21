#!/usr/bin/env python3
"""Veleni del verbo `herdr-app prova`: ogni rottura di src/prova.rs deve far rosso il suo test Rust.

Gira nel clone di build, sul ramo di prova: prima `bash volta/prova-build.sh entra <commit>`, alla fine `esci`.
Il ridisegno prima del clic non ha un veleno: la finestra dei test disegna da sola, quella vera in secondo
piano no. Lo copre la prova dal vero (volta/prova-dal-vero.py).
"""
import subprocess, sys
from pathlib import Path
import os
W = Path(__file__).resolve().parents[1]
R = Path(os.environ.get("VOLTA_REPO") or Path.home() / "src" / "volta-celeste")
B = str(Path(__file__).with_name("prova-build.sh"))
buono = (W / "src/prova.rs").read_text(encoding="utf-8")
VELENI = [
    ("azzeramento", "        element_registry::set_tracking(window, cx, false);\n", "", "elements_are_those_of_now"),
    ("guardia", '    let set = |k: &str| env(k).filter(|v| !v.is_empty());\n', '    let set = |k: &str| env(k).filter(|v| !v.is_empty());\n    if true { return Ok(()); }\n', "the_guard_wants_all_three"),
    ("destro", "if right { MouseButton::Right } else { MouseButton::Left })?;", "MouseButton::Left)?;", "a_click_is_the_button_it_says"),
    ("testo", "                if f.con(move |window, cx| window.dispatch_keystroke(tasto_di(c), cx))? {", "                if f.con(move |window, cx| window.dispatch_keystroke(tasto_di(c.to_ascii_lowercase()), cx))? {", "keys_and_text_arrive"),
]
esito = 0
try:
    for nome, a, b, test in VELENI:
        if buono.count(a) != 1:
            print(f"INERTE {nome}: il punto compare {buono.count(a)} volte"); esito = 1; continue
        (R / "src/prova.rs").write_text(buono.replace(a, b), encoding="utf-8")
        r = subprocess.run(["bash", B, "cargo", "test", "--locked", "prova::"], capture_output=True, text=True)
        rossi = [l.split()[1].split("::")[-1] for l in r.stdout.splitlines() if l.startswith("test ") and l.rstrip().endswith("FAILED")]
        compila = "could not compile" in r.stderr
        ok = test in rossi and not compila
        print(f"{'ROSSO ' if ok else 'INERTE'} {nome}: rossi={rossi}{' NON COMPILA' if compila else ''}")
        if not ok:
            esito = 1
            if compila: print(r.stderr[-800:])
finally:
    (R / "src/prova.rs").write_text(buono, encoding="utf-8")
sys.exit(esito)
