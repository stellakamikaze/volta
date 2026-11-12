#!/usr/bin/env python3
"""Porta la cartella arturo/ di questo repository nel repository di Arturo, come shared/volta/ (shared/volta-celeste/ fino al 12/11/2026).

  python3 volta/pubblica-mod.py [--arturo <worktree di Arturo>] [--senza-banco]

La fonte del mod è arturo/ qui (ramo volta): le macchine con `mod_sorgente` la scaricano da sole con
arturo/volta_mod.py. Nel repository di Arturo resta una copia, per chi installa Volta da /setup e non
vede questo repository. La copia non si modifica a mano: questo script la riscrive per intero, toglie
i file che qui non ci sono più e scrive ORIGINE (impronta della cartella e sha256 di ogni file), che
il banco di Arturo confronta coi file (caso HZ54).

Poi lancia il banco di Arturo sulla copia (tests/test_herdr_2026_11_08.py). Il banco controlla anche
che ogni veleno trovi ancora il suo testo da rompere (veleni_senza_testo, #5468): un "ROSSO HZnn veleno
senza testo" vuol dire che la copia ha cambiato quel testo, e il veleno va riallineato nel banco.
Lanciare tutti i veleni (--avvelena) dura circa 15 minuti e lo fa il gate. Il commit e il push nei
due repository restano a chi lancia: prima qui, poi là, con la copia verde.

Regole: arturo/ deve essere salvata in git (niente modifiche in sospeso), così ORIGINE dice un commit
vero. Il worktree di Arturo predefinito è $ARTURO_HERDR o ~/Documents/ClaudeCode/arturo-herdr.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FONTE = "arturo"
ARRIVO = "shared/volta"


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout.strip()


def main(argv: list) -> int:
    arturo = Path(os.environ.get("ARTURO_HERDR") or Path.home() / "Documents/ClaudeCode/arturo-herdr")
    if "--arturo" in argv:
        arturo = Path(argv[argv.index("--arturo") + 1])
    arturo = arturo.resolve()
    if not (arturo / ARRIVO).is_dir():
        sys.exit("in %s non c'è %s" % (arturo, ARRIVO))
    if git(REPO, "status", "--porcelain", "--", FONTE):
        sys.exit("%s/ ha modifiche non salvate in git: salva prima, così ORIGINE dice un commit vero" % FONTE)
    file = [f[len(FONTE) + 1:] for f in git(REPO, "ls-files", FONTE).splitlines() if f]
    arrivo = arturo / ARRIVO
    tolti = 0
    for vecchio in [f[len(ARRIVO) + 1:] for f in git(arturo, "ls-files", ARRIVO).splitlines() if f]:
        if vecchio not in file and vecchio != "ORIGINE":
            (arrivo / vecchio).unlink(missing_ok=True)
            tolti += 1
    impronte = {}
    for rel in file:
        (arrivo / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(REPO / FONTE / rel), str(arrivo / rel))
        impronte[rel] = hashlib.sha256((arrivo / rel).read_bytes()).hexdigest()
    origine = {"repository": "volta", "cartella": FONTE, "albero": git(REPO, "rev-parse", "HEAD:" + FONTE),
               "file": impronte}
    (arrivo / "ORIGINE").write_text(json.dumps(origine, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("copiati %d file in %s, tolti %d, ORIGINE %s" % (len(file), arrivo, tolti, origine["albero"][:7]))
    if "--senza-banco" in argv:
        return 0
    r = subprocess.run([sys.executable, "tests/test_herdr_2026_11_08.py"], cwd=str(arturo), capture_output=True, text=True)
    righe = (r.stdout + r.stderr).strip().splitlines()
    print("\n".join(x for x in righe if "ROSSO" in x) or "")
    print(righe[-1] if righe else "il banco non ha scritto niente")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
