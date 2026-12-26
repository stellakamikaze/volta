#!/usr/bin/env python3
"""arturo-finto: l'Arturo della finestra di prova (volta/prova-dal-vero.py).

La finestra di prova lo chiama al posto di Arturo (chiave `arturo` di arturo.json):

  python3 arturo-finto.py <HOME finta>/.claude/bin/arturo <comando> <argomenti>

Fa tre cose: annota gli argomenti in una riga di arturo.jsonl, cambia HOME con quella finta, e lancia la
copia di Arturo che sta nella HOME finta. Così todo, handoff, schede e unioni della prova finiscono nella
cartella della corsa, e niente della persona cambia.

Dove sta la HOME finta lo dice finti.json, accanto a questo file: lo scrive `prepara`. Rifiuta (exit 2) se la
HOME finta è quella vera, se sta fuori da ~/.cache/prova-dal-vero, o se l'Arturo da lanciare non sta nella HOME
finta. Solo libreria standard, Python 3.9+.
"""
from __future__ import annotations

import json
import os
import pwd
import subprocess
import sys
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
# Le variabili che sposterebbero Arturo fuori dalla HOME finta.
VIA = ("CLAUDE_CONFIG_DIR", "ARTURO_RADICE", "CLAUDE_PLUGIN_ROOT", "ARTURO_CODICE", "ARTURO_OGGI")


def dentro(figlio: Path, padre: Path) -> bool:
    f, p = Path(os.path.realpath(figlio)), Path(os.path.realpath(padre))
    return p in f.parents


def rifiuto(testo: str) -> int:
    print("ARTURO FINTO: %s" % testo, file=sys.stderr)
    return 2


def main(argv: list) -> int:
    try:
        finti = json.loads((QUI / "finti.json").read_text(encoding="utf-8"))
        home, base, registro = Path(finti["home"]), Path(finti["base"]), Path(finti["arturo_log"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        return rifiuto("finti.json non si legge (%s): la corsa non è preparata" % type(e).__name__)
    vera = Path(pwd.getpwuid(os.getuid()).pw_dir)
    if os.path.realpath(home) == os.path.realpath(vera) or not dentro(home, vera / ".cache" / "prova-dal-vero"):
        return rifiuto("%s non è una HOME di prova: non lancio niente" % home)
    if not argv:
        return rifiuto("manca l'Arturo da lanciare")
    arturo = Path(argv[0])
    if arturo.name != "arturo" or not dentro(arturo, home) or not arturo.is_file():
        return rifiuto("%s non è l'Arturo della HOME finta: non lo lancio" % arturo)
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "argv": argv[1:]}, ensure_ascii=False) + "\n")
    env = {k: v for k, v in os.environ.items() if k not in VIA}
    env.update(HOME=str(home), USERPROFILE=str(home), PROJECTS_BASE=str(base), ARTURO_TELEMETRIA="0", ARTURO_MEMORIA="1",
               ARTURO_TODO=str(home / ".claude" / "data" / "todo" / "eventi.jsonl"), PYTHONDONTWRITEBYTECODE="1")
    if argv[1:3] == ["progetti", "doppioni"]:
        time.sleep(finti.get("doppioni_dura", 0))   # S20: rallenta() di prova-dal-vero.py
    return subprocess.call([sys.executable, "-B", str(arturo), *argv[1:]], env=env)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
