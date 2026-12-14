#!/usr/bin/env python3
"""Controlla il mod di Volta (arturo/) e lancia il banco. Non copia più niente nel repository di Arturo.

  python3 volta/pubblica-mod.py [--senza-banco]

Fino al 22/11/2026 questo script portava arturo/ nel repository di Arturo, come shared/volta/, con ORIGINE e
una copia del banco (revisione del 22/11/2026, passo 9c, V2). Da 23/11/2026 quella copia non c'è più: Arturo
non porta una copia di Volta, e i file che servono a Volta stanno solo qui, in arturo/. Chi installa Volta
li prende dalla distribuzione di Volta (pubblica-beta.py e volta-sync.sh). In Arturo restano i comandi che Volta
chiama (arturo progetti, arturo note, arturo contesto) e due hook.

Che cosa fa, nell'ordine:
 1. si ferma se arturo/ ha modifiche non salvate in git: un commit vero è il punto da cui parte la distribuzione;
 2. passa il mod da `herdr-app check`, lo stesso controllo che fa ogni macchina prima di installarlo
    (controlla_mod di volta_mod.py): un mod che il controllo boccia non si distribuisce. Il 13/11/2026 un import
    tolto per sbaglio ha passato il banco ed è stato rifiutato da tutte le macchine. Senza herdr-app, o con un
    controllo che non gira, lo script lo dice e va avanti;
 3. lancia il banco di questo repository (volta/test_herdr.py) con python3.13, o con questo Python se è almeno
    3.10 (#6041). Esce 0 solo se il banco esce 0 e il suo riassunto "herdr: N/N casi verdi" è tutto verde:
    ogni altro esito è rosso, e lo dice. Il banco controlla anche che ogni veleno trovi ancora il suo testo
    da rompere (veleni_senza_testo, #5468). Lanciare tutti i veleni (--avvelena) dura circa 80 minuti: nessuno
    lo fa da solo, si lancia a mano.
Il controllo dei nomi privati (volta/igiene.py) lo fanno il job nomi-privati di ci.yml su ogni pull request e
pubblica-beta.py sul commit che pubblica ai tester (PB09).
Il commit e il push restano a chi lancia.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FONTE = "arturo"
BANCO = "volta/test_herdr.py"
MINIMO = (3, 10)  # il banco usa Path.write_text(newline=), che c'è da Python 3.10
RIASSUNTO = re.compile(r"^herdr: (\d+)/(\d+) casi verdi")


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout.strip()


def controlla(file: list) -> tuple[str, bool]:
    """herdr-app check sul mod com'è in git, in una cartella pulita (senza __pycache__ né i file che check
    lascia): ("", False) se passa, altrimenti (motivo, rosso) come controlla_mod di volta_mod.py."""
    sys.path.insert(0, str(REPO / FONTE))
    import volta_mod  # noqa: PLC0415
    mod = "mods/arturo/"
    with tempfile.TemporaryDirectory() as tmp:
        dentro = Path(tmp) / "arturo"
        for rel in (f for f in file if f.startswith(mod)):
            (dentro / rel[len(mod):]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(str(REPO / FONTE / rel), str(dentro / rel[len(mod):]))
        return volta_mod.controlla_mod(dentro)


def main(argv: list) -> int:
    if git(REPO, "status", "--porcelain", "--", FONTE):
        sys.exit("%s/ ha modifiche non salvate in git: salva prima, così la distribuzione parte da un commit vero" % FONTE)
    file = [f[len(FONTE) + 1:] for f in git(REPO, "ls-files", FONTE).splitlines() if f]
    motivo, rosso = controlla(file)
    if rosso:
        sys.exit("herdr-app check boccia il mod, non lo distribuisco: %s" % motivo)
    print("herdr-app check: %s" % ("verde" if not motivo else "non girato (%s)" % motivo))
    if "--senza-banco" in argv:
        return 0
    return lancia_banco(REPO, interprete_banco())


def interprete_banco(versione: tuple = tuple(sys.version_info[:2]), eseguibile: str = sys.executable) -> str:
    """Il Python del banco: python3.13 se c'è, altrimenti questo Python se è almeno MINIMO. Il 18/11/2026 il
    Python 3.9 di macOS faceva cadere HZ23, HZ35 e HZ36 su write_text(newline=), che c'è da Python 3.10, e la
    copia si fermava per un rosso che non era del mod (#6041)."""
    trovato = shutil.which("python3.13")
    if trovato:
        return trovato
    if versione >= MINIMO:
        return eseguibile
    sys.exit("il banco chiede Python %d.%d o più, e qui c'è %d.%d senza python3.13: installa python@3.13 con brew"
             % (*MINIMO, *versione))


def esito_banco(codice: int, out: str, err: str) -> tuple[int, list]:
    """L'esito vero del banco: (codice d'uscita da restituire, righe da stampare). Verde solo con uscita 0, il
    riassunto "herdr: N/N casi verdi" e nessun ROSSO. Il riassunto si legge da stdout: prima l'ultima riga
    di stdout e stderr insieme era spesso un BrokenPipeError di un figlio, e il conto dei verdi non si vedeva."""
    righe = [x for x in out.splitlines() if x.startswith("ROSSO")]
    riassunti = [m for m in map(RIASSUNTO.match, out.splitlines()) if m]
    if not riassunti:
        coda = [x for x in err.strip().splitlines() if x.strip()][-3:] or ["niente su stderr"]
        return codice or 1, righe + ["il banco non ha scritto il riassunto (uscita %d): %s" % (codice, " | ".join(coda))]
    m = riassunti[-1]
    righe.append(m.string)
    if codice != 0:
        return codice, righe + ["banco rosso (uscita %d): la copia non si salva" % codice]
    if righe[:-1] or m.group(1) != m.group(2):
        return 1, righe + ["il banco esce 0 ma il riassunto non è tutto verde: lo tratto come rosso"]
    return 0, righe


def lancia_banco(repo: Path, interprete: str) -> int:
    """Lancia il banco di `repo` (volta/test_herdr.py) con `interprete`, stampa i rossi e il riassunto, e dà l'esito vero."""
    r = subprocess.run([interprete, BANCO], cwd=str(repo), capture_output=True, text=True)
    codice, righe = esito_banco(r.returncode, r.stdout, r.stderr)
    print("banco con %s" % interprete)
    print("\n".join(righe))
    return codice


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
