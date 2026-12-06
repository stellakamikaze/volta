#!/usr/bin/env python3
"""Banco del NOTICE sul ramo vero (revisione del 5/12/2026). volta-sync.sh confronta l'elenco dei file Rust del
NOTICE con `git diff --name-only <tag di Herdr> HEAD -- '*.rs'` e ferma la pubblicazione se non coincidono (VS14,
#6423). VS14 prova il meccanismo su un repository finto e gira solo al momento della pubblicazione: src/hc.rs e
src/volta_microfono.rs erano entrati nel ramo senza riga nel NOTICE. Questo banco fa lo stesso confronto sul
ramo vero e parte in volta.yml su ogni pull request. Niente rete.

  python3 volta/test-volta-notice.py

NT01 il NOTICE elenca esattamente i file Rust diversi dal tag di Herdr della versione in Cargo.toml
NT02 il confronto dice "manca nel NOTICE" e "in più nel NOTICE", come volta-sync.sh
NT03 volta.yml lancia questo banco con la storia intera (fetch-depth: 0)

Il tag di Herdr: VOLTA_TAG_HERDR se c'è, poi il tag v<versione> se il clone lo ha, poi il commit di Herdr
"chore: release <versione>" (il repository di Volta non porta i tag di Herdr).
"""
import os
import re
import subprocess
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
RIGA = re.compile(r"^  - (.*\.rs)$")


def git(*a: str) -> str:
    r = subprocess.run(["git", "-C", str(RADICE), *a], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()}")
    return r.stdout.strip()


def elenco_notice(testo: str) -> list:
    """Le righe "  - <file>.rs" del NOTICE, come il sed di volta-sync.sh."""
    return sorted(m.group(1) for riga in testo.splitlines() if (m := RIGA.match(riga)))


def differenze(notice: list, vero: list) -> list:
    return ([f"in più nel NOTICE: {f}" for f in sorted(set(notice) - set(vero))]
            + [f"manca nel NOTICE: {f}" for f in sorted(set(vero) - set(notice))])


def tag_herdr() -> str:
    if os.environ.get("VOLTA_TAG_HERDR"):
        return os.environ["VOLTA_TAG_HERDR"]
    cargo = (RADICE / "Cargo.toml").read_text(encoding="utf-8")
    versione = re.search(r'^version = "(.*)"', cargo, re.M).group(1)
    try:
        return git("rev-parse", "-q", "--verify", f"refs/tags/v{versione}^{{commit}}")
    except RuntimeError:
        pass
    commit = git("log", "-n1", "--format=%H", "--fixed-strings", f"--grep=chore: release {versione}", "HEAD")
    if not commit:
        raise RuntimeError(f"nessun commit \"chore: release {versione}\" nella storia: clone parziale? "
                           "Serve fetch-depth: 0, oppure VOLTA_TAG_HERDR")
    return commit


def nt01():
    base = tag_herdr()
    vero = sorted(git("diff", "--name-only", base, "HEAD", "--", "*.rs").splitlines())
    notice = elenco_notice((RADICE / "NOTICE").read_text(encoding="utf-8"))
    d = differenze(notice, vero)
    if d:
        return f"NOTICE diverso dal diff con {base[:12]}: " + "; ".join(d)


def nt02():
    testo = "Volta\n\nRust files:\n  - src/a.rs\n  - src/b.rs\n  - not-rust.toml\n"
    d = differenze(elenco_notice(testo), ["src/a.rs", "src/c.rs"])
    if d != ["in più nel NOTICE: src/b.rs", "manca nel NOTICE: src/c.rs"]:
        return f"il confronto non trova le differenze: {d}"
    if differenze(elenco_notice(testo), ["src/a.rs", "src/b.rs"]):
        return "il confronto trova differenze in due elenchi uguali"


def nt03():
    yml = (RADICE / ".github/workflows/volta.yml").read_text(encoding="utf-8")
    if "python3 volta/test-volta-notice.py" not in yml:
        return "volta.yml non lancia il banco del NOTICE"
    if "fetch-depth: 0" not in yml.split("actions/checkout@", 1)[-1].split("- name:", 1)[0]:
        return "il checkout di volta.yml non prende la storia intera: il tag di Herdr non c'è"


CASI = [("NT01", nt01), ("NT02", nt02), ("NT03", nt03)]


def main() -> int:
    rossi = 0
    for codice, f in CASI:
        try:
            esito = f()
        except Exception as e:  # un caso che si rompe è rosso, non ferma gli altri
            esito = f"eccezione: {type(e).__name__}: {e}"
        print(f"{codice} {'ok' if not esito else 'ROSSO: ' + esito}")
        rossi += bool(esito)
    print(f"NT: {len(CASI) - rossi} verdi, {rossi} rossi")
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main())
