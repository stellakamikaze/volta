#!/usr/bin/env python3
"""PreToolUse(Bash): niente build di prova di Volta non firmata che tocca Documenti (18/11/2026).

Il 18/11/2026 una sessione sul Mac dell'ufficio ha lanciato ~/src/volta-celeste/target/release/herdr-app (firma
assente) con cwd in un worktree sotto ~/Documents. macOS ha aperto il dialogo "accesso a Documenti" su
uno schermo senza nessuno davanti, e finché il dialogo è rimasto aperto ogni accesso a Documenti della
macchina scadeva dopo circa 40 s con EINTR: Volta non faceva più nascere sessioni, ssh compreso.

Hook di progetto di Volta (.claude/settings.json, PreToolUse Bash, dal 22/11/2026): gira in ogni sessione
e worktree di questo repo, e un comando senza "herdr-app" e senza "cargo" esce subito. Fino al 22/11
la chiamava il dispatcher della config personale, che dal 10/11 non girava più (revisione del 22/11, O3).
Un lancio di quel binario passa se (vale anche per `cargo run`, che lo costruisce e lo lancia senza nominarlo):
- chiede solo --version o --help;
- il binario ha la firma stabile "Arturo firma locale" (il permesso di macOS resta da una build all'altra);
  non per `cargo run`, che può ricostruire il binario senza firma, e salta le opzioni prima di `run`;
- è un `check` con binario, cwd e argomenti fuori da ~/Documents (come volta/volta-sync.sh in ~/src).
Il resto esce con 2 e il motivo. Solo su macOS; un comando che non si legge passa (fail-open).
Banco: volta/test-herdr-dev-guard.py (solo su macOS, come la guardia).
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

BINARIO = re.compile(r"(^|/)target/(release|debug)/herdr-app$")
FIRMA = "Authority=Arturo firma locale"
# parole che stanno davanti al programma vero: `env X=1 timeout 8 bin`, `for ...; do bin ...`
INVOLUCRI = {"env", "timeout", "gtimeout", "nohup", "nice", "exec", "command", "time", "caffeinate",
             "do", "then", "else", "{", "!", "xargs"}
SEPARATORI = {";", "&&", "||", "|", "&", "(", ")", "\n", "|&", ";;"}
SOLO_LETTURA = {"--version", "-V", "--help", "-h", "help"}
# opzioni di cargo prima del sottocomando che prendono un valore: `cargo --config x=1 run`, `cargo -C dir run`
CARGO_CON_VALORE = {"--config", "--color", "-Z", "-C", "--manifest-path", "--explain"}


def casa():
    return os.path.expanduser("~")


def documenti():
    return os.path.join(casa(), "Documents")


def risolvi(p, cwd):
    p = os.path.expandvars(os.path.expanduser(p))
    if not os.path.isabs(p):
        p = os.path.join(cwd, p)
    return os.path.normpath(p)


def in_documenti(p):
    d = documenti()
    return p == d or p.startswith(d + os.sep)


def firmato(percorso):
    """True se il binario porta la firma "Arturo firma locale". Mai su un percorso in Documenti."""
    if in_documenti(percorso) or not os.path.isfile(percorso):
        return False
    try:
        r = subprocess.run(["codesign", "-dv", "--verbose=2", percorso], capture_output=True, text=True,
                           timeout=5, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    return FIRMA in (r.stderr or "") + (r.stdout or "")


def segmenti(comando):
    lex = shlex.shlex(comando, posix=True, punctuation_chars=";&|()\n")
    lex.whitespace_split = True
    lex.commenters = ""
    pezzo = []
    for t in lex:
        if t in SEPARATORI or set(t) <= set(";&|()\n"):
            if pezzo:
                yield pezzo
            pezzo = []
        else:
            pezzo.append(t)
    if pezzo:
        yield pezzo


def programma(parole):
    """L'indice della parola che è il programma eseguito, saltando assegnazioni e involucri."""
    i = 0
    while i < len(parole):
        w = parole[i]
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", w):
            i += 1
        elif os.path.basename(w) in INVOLUCRI:
            i += 1
            # opzioni e durate dell'involucro: `timeout 8`, `timeout -s KILL 8`, `nice -n 5`
            while i < len(parole) and (parole[i].startswith("-") or re.fullmatch(r"\d+(\.\d+)?[smhd]?", parole[i])):
                i += 1
        else:
            return i
    return None


def cargo_run(parole, qui):
    """Per `cargo run` (o `cargo r`): il binario che Cargo costruisce e lancia, e i suoi argomenti (dopo --).
    Il pacchetto di questo repo si chiama herdr-app ed è l'unico binario. None se non è un cargo run."""
    if os.path.basename(parole[0]) != "cargo":
        return None
    resto = [w for w in parole[1:] if not w.startswith("+")]  # `cargo +nightly run`
    k = 0
    while k < len(resto) and resto[k].startswith("-"):   # `cargo --locked run`, `cargo -q --config x=1 run`
        if resto[k] == "-C" and k + 1 < len(resto):
            qui = risolvi(resto[k + 1], qui)
        k += 2 if resto[k] in CARGO_CON_VALORE else 1
    if k >= len(resto) or resto[k] not in ("run", "r"):
        return None
    opzioni, argomenti = resto[k + 1:], []
    if "--" in opzioni:
        argomenti = opzioni[opzioni.index("--") + 1:]
        opzioni = opzioni[:opzioni.index("--")]
    profilo = "debug"
    for k, w in enumerate(opzioni):
        if w in ("--release", "-r"):
            profilo = "release"
        elif w == "--profile" and k + 1 < len(opzioni):
            profilo = opzioni[k + 1]
        elif w.startswith("--profile="):
            profilo = w.split("=", 1)[1]
    if profilo == "dev":
        profilo = "debug"
    return os.path.join(qui, "target", profilo, "herdr-app"), argomenti


def decidi(comando, cwd, firma=firmato):
    """None se il comando passa, altrimenti il motivo del blocco."""
    # `cargo run` lancia target/*/herdr-app senza che il comando lo nomini (revisione del 5/12/2026)
    if "herdr-app" not in comando and "cargo" not in comando:
        return None
    qui = cwd
    for parole in segmenti(comando):
        if parole[0] == "cd" and len(parole) > 1:
            qui = risolvi(parole[1], qui)
            continue
        i = programma(parole)
        if i is None:
            continue
        cargo = cargo_run(parole[i:], qui)
        if cargo:
            bin_, argomenti = cargo
            nome = "`%s` (%s)" % (" ".join(parole[i:i + 3]), bin_)
        elif BINARIO.search(parole[i]):
            bin_, argomenti, nome = risolvi(parole[i], qui), parole[i + 1:], parole[i]
        else:
            continue
        if argomenti and argomenti[0] in SOLO_LETTURA:
            continue
        # la firma conta solo per un binario già fatto: cargo run può ricostruirlo e la firma si perde
        if not cargo and not in_documenti(bin_) and firma(bin_):
            continue
        if argomenti and argomenti[0] == "check":
            percorsi = [risolvi(a, qui) for a in argomenti[1:] if not a.startswith("-")]
            if not in_documenti(bin_) and not in_documenti(qui) and not any(in_documenti(p) for p in percorsi):
                continue
        return (
            "Bloccato: %s è una build di prova di Volta senza la firma \"Arturo firma locale\", lanciata "
            "con Documenti a portata. macOS chiede il permesso per Documenti con un dialogo; se nessuno "
            "risponde, Documenti si blocca per tutta la macchina (18/11/2026). Usa la build "
            "firmata (scripts/package, che chiama scripts/mac-sign), oppure `check` con binario, cwd e "
            "mod fuori da ~/Documents (per esempio da ~/src/volta-celeste)." % nome
        )
    return None


def main():
    if sys.platform != "darwin":
        return 0
    try:
        dati = json.load(sys.stdin)
        comando = dati.get("tool_input", {}).get("command") or ""
        cwd = dati.get("cwd") or os.getcwd()
        motivo = decidi(comando, cwd)
    except Exception:  # fail-open: un comando che non si legge non si blocca qui
        return 0
    if motivo:
        print(motivo, file=sys.stderr)  # hook diretto: con rc 2 Claude Code legge stderr
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
