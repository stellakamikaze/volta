#!/usr/bin/env python3
"""L'ultima versione firmata di Volta: il solo codice che la notte si costruisce e va ai tester (#7404, 16/12/2026).

  python3 volta/firmato.py <clone>                 stampa "<tag> <commit>" dell'ultimo volta-mod-<N> di origin
  python3 volta/firmato.py <clone> --porta         e porta lì il ramo volta del clone
  python3 volta/firmato.py <clone> --commit <rif>  controlla che un commit sia firmato (i rami risolti a mano)
  python3 volta/firmato.py <clone> --firma <rif>   crea qui il tag firmato dopo l'ultimo e ne stampa il nome; non lo spinge

Chi può spingere su GitHub non deve arrivare ai tester senza la chiave ~/.ssh/volta-rilasci. Prima volta-sync.sh
(5:30), pubblica-beta.py (6:30) e il passo dei tester di dirama.py portavano il clone alla punta di origin/volta e
ne eseguivano gli script, senza firma, sul Mac che tiene la chiave.

Le firme fidate sono quelle della copia di Volta installata su questo Mac (VOLTA_FIRME, HERDR_APP_HOME), mai quelle
del commit: le sceglie chi spinge (#7233). Vale il tag col numero più alto. Se non è firmato bene lo script si ferma
e non ripiega su uno più vecchio: un tag estraneo si guarda, non si salta.

Esce 0, oppure 1 con il motivo su stderr. dirama.py manda questo file alla macchina dei tester com'è scritto qui.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

RAMO = "volta"
TAG = re.compile(r"^volta-mod-([1-9][0-9]*)$")
FIRMA_SSH = "-----BEGIN SSH SIGNATURE-----"
# I marcatori che git riconosce come inizio di firma: conta l'ultimo, quello che git verifica (12/12/2026).
INIZI_FIRMA = ("-----BEGIN PGP SIGNATURE-----", "-----BEGIN PGP MESSAGE-----", "-----BEGIN SIGNED MESSAGE-----", FIRMA_SSH)


class NonFirmato(Exception):
    """Non c'è una versione firmata da usare: il messaggio dice perché."""


def firmatari() -> Path:
    app = Path(os.environ.get("HERDR_APP_HOME") or Path.home() / ".config" / "herdr-app")
    f = Path(os.environ.get("VOLTA_FIRME") or app / "firme") / "volta.allowed_signers"
    if not f.is_file():
        raise NonFirmato("manca l'elenco delle firme fidate %s: installa Volta su questo Mac, poi rilancia" % f)
    return f


def chiave() -> Path:
    return Path(os.environ.get("VOLTA_CHIAVE_FIRMA") or Path.home() / ".ssh" / "volta-rilasci")


def prova(clone: Path, *args: str, tetto: float = 120) -> tuple:
    """(codice, stdout, stderr) di git nel clone."""
    try:
        r = subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=tetto, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    except subprocess.TimeoutExpired:
        return 124, "", "git %s non ha finito in tempo" % args[0]
    return r.returncode, r.stdout, r.stderr


def git(clone: Path, *args: str, tetto: float = 120) -> str:
    rc, out, err = prova(clone, *args, tetto=tetto)
    if rc != 0:
        raise NonFirmato("git %s: %s" % (args[0], ((err or out).strip().splitlines() or ["esce %d" % rc])[-1][:200]))
    return out.strip()


def verifica(clone: Path, tag: str, fidate: Path) -> None:
    """NonFirmato se il tag non è annotato, non ha una firma SSH di una chiave fidata o porta dentro un altro nome."""
    if git(clone, "cat-file", "-t", "refs/tags/" + tag) != "tag":
        raise NonFirmato("il tag %s non ha la firma di Volta (tag senza firma)" % tag)
    testo = git(clone, "cat-file", "tag", tag)
    inizi = [r for r in testo.split("\n") if r.startswith(INIZI_FIRMA)]   # come git: solo \n
    if not inizi or inizi[-1] != FIRMA_SSH:
        raise NonFirmato("il tag %s non ha la firma di Volta (firma non SSH)" % tag)
    rc, _, err = prova(clone, "-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=%s" % fidate, "verify-tag", tag)
    if rc != 0:
        raise NonFirmato("il tag %s non ha la firma di Volta: %s" % (tag, (err.strip().splitlines() or ["esce %d" % rc])[-1][:200]))
    # La firma copre il nome scritto nel tag, non quello del ref: un tag vecchio ripubblicato con un numero più alto
    # riporterebbe indietro tester e build con una firma valida (finding 109 di Arturo).
    dentro = re.search(r"^tag (\S+)$", testo, re.M)
    if not dentro or dentro.group(1) != tag:
        raise NonFirmato("il tag %s è %s ripubblicato con un altro nome" % (tag, dentro.group(1) if dentro else "un tag senza nome"))


def ultimo(clone: Path, tetto: float = 120) -> tuple:
    """(tag, commit) dell'ultima versione firmata di origin, verificata."""
    fidate = firmatari()
    git(clone, "fetch", "--quiet", "origin", "+refs/heads/%s:refs/remotes/origin/%s" % (RAMO, RAMO),
        "+refs/tags/volta-mod-*:refs/tags/volta-mod-*", tetto=tetto)
    numeri = [int(m.group(1)) for m in (TAG.match(t) for t in git(clone, "tag", "-l", "volta-mod-*").split()) if m]
    if not numeri:
        raise NonFirmato("origin non ha nessun tag volta-mod firmato: prima volta/dirama.py")
    tag = "volta-mod-%d" % max(numeri)
    verifica(clone, tag, fidate)
    return tag, git(clone, "rev-parse", "refs/tags/%s^{commit}" % tag)


def porta(clone: Path, commit: str) -> None:
    """Il ramo volta del clone al commit firmato. Torna anche indietro, se era più avanti con commit di origin; si
    ferma su modifiche non salvate e su commit che origin non ha."""
    if git(clone, "status", "--porcelain", "--untracked-files=no"):
        raise NonFirmato("%s ha modifiche non committate" % clone)
    if prova(clone, "rev-parse", "-q", "--verify", "refs/heads/" + RAMO)[0] == 0:
        suoi = git(clone, "rev-list", "--count", "refs/heads/" + RAMO, "^" + commit, "^refs/remotes/origin/" + RAMO)
        if suoi != "0":
            raise NonFirmato("%s locale e origin/%s divergono: %s commit solo qui" % (RAMO, RAMO, suoi))
    git(clone, "checkout", "--quiet", "--no-track", "-B", RAMO, commit)


def commit_firmato(clone: Path, rif: str) -> None:
    """NonFirmato se il commit non ha la firma SSH di una chiave fidata."""
    sha = git(clone, "rev-parse", "--verify", rif + "^{commit}")
    testa = git(clone, "cat-file", "commit", sha).split("\n\n", 1)[0]
    if ("gpgsig " + FIRMA_SSH) not in testa.split("\n"):
        raise NonFirmato("il commit %s non ha la firma di Volta" % sha[:7])
    rc, _, err = prova(clone, "-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=%s" % firmatari(), "verify-commit", sha)
    if rc != 0:
        raise NonFirmato("il commit %s non ha la firma di Volta: %s" % (sha[:7], (err.strip().splitlines() or ["esce %d" % rc])[-1][:200]))


def firma(clone: Path, rif: str) -> str:
    """Il tag firmato dopo l'ultimo, solo in questo clone: lo spinge chi chiama, insieme al ramo."""
    if not chiave().is_file():
        raise NonFirmato("manca la chiave di firma %s" % chiave())
    tag, _ = ultimo(clone)
    nome = "volta-mod-%d" % (int(TAG.match(tag).group(1)) + 1)
    commit = git(clone, "rev-parse", "--verify", rif + "^{commit}")
    git(clone, "-c", "gpg.format=ssh", "-c", "user.signingkey=%s" % chiave(), "tag", "-s", "-m",
        "%s\n\n%s riportata su un tag nuovo di Herdr, commit %s" % (nome, tag, commit[:7]), nome, commit)
    try:
        verifica(clone, nome, firmatari())
    except NonFirmato:
        prova(clone, "tag", "-d", nome)
        raise
    return nome


def main(argv: list) -> int:
    if not argv or argv[0].startswith("-") or (argv[1:] and argv[1] not in ("--porta", "--commit", "--firma")) \
            or (argv[1:2] in (["--commit"], ["--firma"]) and len(argv) != 3):
        print("uso: firmato.py <clone> [--porta | --commit <rif> | --firma <rif>]", file=sys.stderr)
        return 1
    clone, passo = Path(argv[0]), argv[1] if len(argv) > 1 else ""
    try:
        if passo == "--commit":
            commit_firmato(clone, argv[2])
        elif passo == "--firma":
            print(firma(clone, argv[2]))
        else:
            tag, commit = ultimo(clone)
            if passo == "--porta":
                porta(clone, commit)
            print(tag, commit)
    except NonFirmato as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
