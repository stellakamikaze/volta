#!/usr/bin/env python3
"""Porta la cartella arturo/ di questo repository nel repository di Arturo, come shared/volta/ (shared/volta-celeste/ fino al 12/11/2026).

  python3 volta/pubblica-mod.py [--arturo <worktree di Arturo>] [--senza-banco]

La fonte del mod è arturo/ qui (ramo volta): le macchine con `mod_sorgente` la scaricano da sole con
arturo/volta_mod.py. Nel repository di Arturo resta una copia, per chi installa Volta da /setup e non
vede questo repository. La copia non si modifica a mano: questo script la riscrive per intero, toglie
i file che qui non ci sono più e scrive ORIGINE (impronta della cartella e sha256 di ogni file), che
il banco di Arturo confronta coi file (caso HZ54).

Copia anche il banco: volta/test_herdr.py qui diventa tests/test_herdr_2026_11_08.py là (dal 14/11/2026 la
fonte del banco è qui). Se la copia di là ha modifiche che qui mancano, si ferma: vanno portate qui prima.
Poi lancia il banco di Arturo sulla copia (tests/test_herdr_2026_11_08.py). Il banco controlla anche
che ogni veleno trovi ancora il suo testo da rompere (veleni_senza_testo, #5468): un "ROSSO HZnn veleno
senza testo" vuol dire che la copia ha cambiato quel testo, e il veleno va riallineato nel banco.
Il banco gira con python3.13, o con questo Python se è almeno 3.10 (#6041). Lo script esce 0 solo se il
banco esce 0 e il suo riassunto "herdr: N/N casi verdi" è tutto verde: ogni altro esito è rosso, e lo dice.
Prima del banco la copia passa il controllo dei nomi privati di Arturo (tests/igiene.py), anche con
--senza-banco: un nome della config privata nella copia si ferma qui, non sul workflow igiene di GitHub (#6196).
Lanciare tutti i veleni (--avvelena) dura circa 15 minuti e lo fa il gate. Il commit e il push nei
due repository restano a chi lancia: prima qui, poi là, con la copia verde.

Prima della copia il mod passa `herdr-app check`, lo stesso controllo che fa ogni macchina prima di
installarlo (controlla_mod di volta_mod.py): un mod che il controllo boccia non si pubblica. Il 13/11/2026
un import tolto per sbaglio ha passato il banco ed è stato rifiutato da tutte le macchine. Senza herdr-app,
o con un controllo che non gira, lo script lo dice e va avanti.
Regole: arturo/ deve essere salvata in git (niente modifiche in sospeso), così ORIGINE dice un commit
vero. Il worktree di Arturo predefinito è $ARTURO_HERDR, poi ~/src/arturo-herdr (fuori da Documenti dal
19/11/2026, #6117), poi ~/Documents/ClaudeCode/arturo-herdr se è la sola copia.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FONTE = "arturo"
ARRIVO = "shared/volta"
BANCO, BANCO_ARRIVO = "volta/test_herdr.py", "tests/test_herdr_2026_11_08.py"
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


def arturo_predefinito() -> Path:
    """La copia di Arturo senza --arturo: $ARTURO_HERDR, poi ~/src/arturo-herdr, poi quella dentro Documenti se
    è la sola (#6117). Il 19/11/2026 senza ARTURO_HERDR lo script ha scritto nella copia vecchia dentro Documenti."""
    if os.environ.get("ARTURO_HERDR"):
        return Path(os.environ["ARTURO_HERDR"])
    src, doc = Path.home() / "src/arturo-herdr", Path.home() / "Documents/ClaudeCode/arturo-herdr"
    return doc if (doc / ARRIVO).is_dir() and not (src / ARRIVO).is_dir() else src


def main(argv: list) -> int:
    arturo = arturo_predefinito()
    if "--arturo" in argv:
        arturo = Path(argv[argv.index("--arturo") + 1])
    arturo = arturo.resolve()
    if not (arturo / ARRIVO).is_dir():
        sys.exit("in %s non c'è %s" % (arturo, ARRIVO))
    if git(REPO, "status", "--porcelain", "--", FONTE):
        sys.exit("%s/ ha modifiche non salvate in git: salva prima, così ORIGINE dice un commit vero" % FONTE)
    file = [f[len(FONTE) + 1:] for f in git(REPO, "ls-files", FONTE).splitlines() if f]
    motivo, rosso = controlla(file)
    if rosso:
        sys.exit("herdr-app check boccia il mod, non lo pubblico: %s" % motivo)
    print("herdr-app check: %s" % ("verde" if not motivo else "non girato (%s)" % motivo))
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
    banco = arturo / BANCO_ARRIVO
    if banco.is_file() and git(arturo, "status", "--porcelain", "--", BANCO_ARRIVO):
        sys.exit("%s ha modifiche non salvate là: portale in %s qui, poi rilancia" % (BANCO_ARRIVO, BANCO))
    shutil.copy2(str(REPO / BANCO), str(banco))
    print("banco copiato in %s" % banco)
    motivo = igiene_copia(arturo)
    if motivo:
        sys.exit("%s: la copia non si pubblica, togli il nome qui in %s/ e rilancia" % (motivo, FONTE))
    print("controllo dei nomi privati: verde")
    if "--senza-banco" in argv:
        return 0
    return lancia_banco(arturo, interprete_banco())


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


def igiene_copia(arturo: Path) -> str:
    """Il controllo dei nomi privati di Arturo (tests/igiene.py, I03) sul worktree di Arturo con la copia appena
    scritta: lo stesso che il workflow igiene fa su GitHub a ogni push. Dal 20/11/2026 il ramo herdr era rosso a
    ogni copia con un nome nuovo, l'ultimo in firme/volta.allowed_signers (#6196). Vuoto se è verde, altrimenti
    il motivo; un controllo che manca o non gira è rosso. VOLTA_IGIENE sceglie un altro script (il banco PB)."""
    script = Path(os.environ.get("VOLTA_IGIENE") or arturo / "tests" / "igiene.py")
    if not script.is_file():
        return "non trovo il controllo dei nomi privati (%s)" % script
    try:
        r = subprocess.run([sys.executable, str(script), "--repo", str(arturo)], capture_output=True, text=True,
                           timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "il controllo dei nomi privati non gira (%s)" % e
    if r.returncode != 0:
        coda = [x.strip() for x in (r.stdout + r.stderr).strip().splitlines()[-6:] if x.strip()]
        return "il controllo dei nomi privati è rosso: %s" % " | ".join(coda)[:500]
    return ""


def lancia_banco(arturo: Path, interprete: str) -> int:
    """Lancia il banco di Arturo sulla copia con `interprete`, stampa i rossi e il riassunto, e dà l'esito vero."""
    r = subprocess.run([interprete, BANCO_ARRIVO], cwd=str(arturo), capture_output=True, text=True)
    codice, righe = esito_banco(r.returncode, r.stdout, r.stderr)
    print("banco con %s" % interprete)
    print("\n".join(righe))
    return codice


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
