#!/usr/bin/env python3
"""Banco del passo dei tester di volta/dirama.py (24/11/2026).

  python3 volta/test-volta-dirama.py

DR01 --solo e --senza-tester non pubblicano per i tester; senza i due il passo gira una volta, dopo le macchine.
DR02 il passo salta le macchine senza canale, quelle che non rispondono e quelle dove il programma non parte,
     e gira sulla prima che ha il canale.
DR03 l'uscita: 4 se le macchine sono allineate e i tester no, 0 se tutto è a posto, 2 se una macchina non
     risponde (anche coi tester rossi); con --json l'esito dei tester sta alla voce "tester".
DR04 PROGRAMMA_TESTER gira davvero: senza canale dice "salta"; con canale e clone porta il clone all'ultima versione
     firmata, lancia pubblica-beta.py e ne riporta l'ultima riga e l'uscita. Un commit senza firma sulla punta non
     gira, neanche se il clone lo aveva già; senza una versione firmata non gira niente (#7404).
DR05 il --timeout passato a hc exec sta fra 1 e 600 secondi, il limite di hc.
DR06 PROGRAMMA gira davvero: se git non entra su GitHub (via ssh gh non legge il portachiavi del Mac) fa partire
     il LaunchAgent del mod e ne riporta l'esito; senza quell'errore non lo tocca; un kickstart fallito lo dice.
DR07 PROGRAMMA mette ~/.local/bin, /opt/homebrew/bin e /usr/local/bin davanti al PATH di ssh, che resta in coda
     (27/11/2026, #6737).
DR08 firma_tag non firma una punta di origin/volta che il checkout non ha: un push senza chiave, col checkout
     indietro, si ferma e dice di fare git pull (#7248).
DR09 una chiave aggiunta ai firmatari da un push senza firma ferma la firma anche col checkout alla punta, e il
     motivo nomina la chiave; con --nuovi-firmatari (la conferma) il tag nasce.
DR10 il caso buono: il mod di chi firma è sulla punta, volta-mod-2 nasce e si verifica; rilanciato non firma di nuovo.
DR11 la chiave di chi firma vale solo se è nella copia installata dei firmatari; senza copia installata niente firma.
DR12 gira() riprova con python solo se python3 manca (127, 9009, "command not found", "not recognized"): dopo un
     traceback, che nomina sempre .../lib/python3.X/, non rilancia, e il passo dei tester non lo conta come salto;
     una risposta senza "rc", come l'errore di hc in JSON su stdout, vale come errore (rev-5/12 n.32).
DR13 PROGRAMMA stampa il suo JSON anche quando volta_mod.py scade: lo scadere diventa un passo (rev-5/12 n.32).
DR14 il passo dei tester sta tutto nel tetto di hc exec: pubblica-beta.py ha il tempo che resta, e uno scadere
     torna rc 124 con "scaduto"; anche un git fetch che non risponde scade col tetto (rev-5/12 n.33).
DR15 due sessioni firmano insieme: chi trova il suo numero già preso sul remoto (push rifiutato) non lo
     sovrascrive e prende il numero dopo; il tag dell'altra resta com'era (rev-5/12 n.48).
DR16 un cambio fuori da arturo/ (gli script, l'app) riceve il suo tag, e un checkout indietro su quei file si ferma: la
     build della notte parte dalla versione firmata (#7404).
DR17 una macchina raggiunta che non si aggiorna dice ERRORE e il motivo di mod-stato.json, e l'uscita è 1 anche con lo stesso
     commit; PROGRAMMA porta il motivo nel suo JSON (#7822).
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

from salti_windows import dichiara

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
    dr.gira, dr.macchine, dr.firma_tag = gira, (lambda: macchine), (lambda **k: "volta-mod-9")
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
    with rete_firma() as r:
        t = r["t"]
        (t / "canale" / "app").mkdir(parents=True)
        (t / "canale" / "app" / "latest.json").write_text("{}", encoding="utf-8")
        _spingi(r["firma"], "volta/pubblica-beta.py", "import sys\nprint('riga')\nprint('VOLTA BETA ERRORE: prova')\nsys.exit(1)\n")
        _firma()
        _git(t, "clone", "--quiet", "-b", dr.RAMO, str(r["origin"]), str(t / "repo"))
        env = dict(os.environ, VOLTA_REPO=str(t / "repo"), VOLTA_CANALE=str(t / "canale"))

        def giro(**extra) -> dict:
            p = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA_TESTER, capture_output=True, text=True, env=dict(env, **extra))
            return json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"stderr": p.stderr[-300:]}
        d = giro()
        if d.get("rc") != 1 or d.get("esito") != "VOLTA BETA ERRORE: prova":
            return "pubblica-beta.py finto non riportato: %r" % d
        # un push senza firma cambia lo script, e il clone lo ha già preso: non gira
        _git(r["altro"], "pull", "--quiet", "--ff-only", "origin", dr.RAMO)
        _spingi(r["altro"], "volta/pubblica-beta.py", "print('VOLTA BETA OK: estraneo')\n")
        _git(t / "repo", "pull", "--quiet", "--ff-only", "origin", dr.RAMO)
        d = giro()
        if d.get("esito") != "VOLTA BETA ERRORE: prova":
            return "gira lo script di un commit senza firma: %r" % d
        # senza l'elenco delle firme fidate non gira niente
        d = giro(VOLTA_FIRME=str(t / "non-c-e"))
        if d.get("rc") != 1 or "versione firmata" not in d.get("esito", ""):
            return "senza firme fidate pubblica lo stesso: %r" % d
    return ""


def dr16() -> str:
    """Il tag vale per tutto il repository: un cambio a src/ o volta/ si firma, e solo se il checkout lo ha."""
    with rete_firma() as r:
        _spingi(r["altro"], "src/main.rs", "fn main() {}\n")
        tag, motivo = _firma()
        if tag or "git pull" not in motivo:
            return "firmato un cambio a src/ che questo checkout non ha: %r %r" % (tag, motivo)
        _git(r["firma"], "pull", "--quiet", "--ff-only", "origin", dr.RAMO)
        tag, motivo = _firma()
        if tag != "volta-mod-2":
            return "un cambio a src/ non riceve il suo tag: %r %r" % (tag, motivo)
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


# --- firma del mod (#7248): firma_tag su un remoto git vero, con una chiave SSH di prova ---

def _git(cwd: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=banco", "-c", "user.email=banco@example.invalid", *a], cwd=str(cwd),
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(a[:2]), r.stderr.strip()[-300:]))
    return r.stdout.strip()


def _chiave(cartella: Path, nome: str) -> tuple[Path, str]:
    """Una chiave ed25519 senza passphrase e la sua riga di allowed_signers."""
    k = cartella / nome
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", nome, "-f", str(k)], check=True,
                   capture_output=True, timeout=30)
    tipo, corpo = k.with_name(nome + ".pub").read_text(encoding="utf-8").split()[:2]
    return k, '%s namespaces="git" %s %s\n' % (nome, tipo, corpo)


@contextlib.contextmanager
def rete_firma():
    """Un remoto con il ramo volta, il checkout di chi firma (con la chiave e la copia installata dei
    firmatari) e quello di chi fa push senza chiave. Il primo tag volta-mod-1 nasce da firma_tag stesso."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        chiave, riga = _chiave(t, "firmatario")
        origin, firma, altro, installati = t / "origin.git", t / "firma", t / "altro", t / "app" / "firme"
        _git(t, "init", "--quiet", "--bare", str(origin))
        _git(t, "init", "--quiet", "-b", dr.RAMO, str(firma))
        (firma / "arturo" / "firme").mkdir(parents=True)
        (firma / "arturo" / "mod.py").write_text("print('mod')\n", encoding="utf-8")
        (firma / dr.FIRMATARI).write_text(riga, encoding="utf-8")
        _git(firma, "add", "-A")
        _git(firma, "commit", "--quiet", "-m", "mod")
        _git(firma, "remote", "add", "origin", str(origin))
        _git(firma, "push", "--quiet", "origin", dr.RAMO)
        _git(t, "clone", "--quiet", "-b", dr.RAMO, str(origin), str(altro))
        installati.mkdir(parents=True)
        (installati / "volta.allowed_signers").write_text(riga, encoding="utf-8")
        vecchi = dr.REPO, dr.CHIAVE, os.environ.get("VOLTA_FIRME")
        dr.REPO, dr.CHIAVE, os.environ["VOLTA_FIRME"] = firma, chiave, str(installati)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                primo = dr.firma_tag()
            if primo != "volta-mod-1":
                raise RuntimeError("il primo tag non nasce: %r" % primo)
            yield {"t": t, "firma": firma, "altro": altro, "origin": origin, "riga": riga, "installati": installati}
        finally:
            dr.REPO, dr.CHIAVE = vecchi[0], vecchi[1]
            if vecchi[2] is None:
                os.environ.pop("VOLTA_FIRME", None)
            else:
                os.environ["VOLTA_FIRME"] = vecchi[2]


def _spingi(clone: Path, file: str, testo: str, modo: str = "w") -> None:
    p = clone / file
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, modo, encoding="utf-8") as f:
        f.write(testo)
    _git(clone, "add", "-A")
    _git(clone, "commit", "--quiet", "-m", "push di " + clone.name)
    _git(clone, "push", "--quiet", "origin", dr.RAMO)


def _tag_remoti(r: dict) -> list:
    return [x for x in _git(r["t"], "ls-remote", "--tags", str(r["origin"]), "volta-mod-*").split() if "refs/tags" in x and not x.endswith("^{}")]


def _firma(**k) -> tuple[str, str]:
    """firma_tag: (tag, "") se firma o rende un tag, ("", motivo) se si ferma."""
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return dr.firma_tag(**k), ""
    except dr.Fermo as e:
        return "", str(e)


def dr08() -> str:
    """Un push senza chiave arriva sulla punta e il checkout di chi firma è indietro: niente firma."""
    with rete_firma() as r:
        _spingi(r["altro"], "arturo/estraneo.py", "print('mai visto')\n")
        tag, motivo = _firma()
        if tag or not motivo:
            return "firmata una punta che questo checkout non ha: %r" % tag
        if len(_tag_remoti(r)) != 1:
            return "un tag nuovo è arrivato sul remoto: %s" % _tag_remoti(r)
        if "git pull" not in motivo:
            return "il motivo non dice di allineare il checkout: %r" % motivo
    return ""


def dr09() -> str:
    """Una chiave aggiunta ai firmatari da un push senza firma: fermo anche col checkout alla punta;
    con --nuovi-firmatari (la conferma esplicita) il tag nasce."""
    with rete_firma() as r:
        _, estranea = _chiave(r["t"], "estraneo")
        _spingi(r["altro"], dr.FIRMATARI, estranea, "a")
        _git(r["firma"], "pull", "--quiet", "--ff-only", "origin", dr.RAMO)
        tag, motivo = _firma()
        if tag or "firmatari" not in motivo or "estraneo" not in motivo:
            return "chiave nuova firmata senza conferma, o motivo muto: %r %r" % (tag, motivo)
        if len(_tag_remoti(r)) != 1:
            return "un tag nuovo è arrivato sul remoto: %s" % _tag_remoti(r)
        tag, motivo = _firma(nuovi_firmatari=True)
        if tag != "volta-mod-2":
            return "con la conferma il tag non nasce: %r %r" % (tag, motivo)
    return ""


def dr10() -> str:
    """Il caso buono: il mod di chi firma è sulla punta, il tag nuovo nasce e si verifica; rilanciato rende
    lo stesso tag senza firmarne un altro."""
    with rete_firma() as r:
        _spingi(r["firma"], "arturo/nuovo.py", "print('nuovo')\n")
        tag, motivo = _firma()
        if tag != "volta-mod-2":
            return "il mod pubblicato da chi firma non riceve il tag: %r %r" % (tag, motivo)
        tag, motivo = _firma()
        if tag != "volta-mod-2" or len(_tag_remoti(r)) != 2:
            return "il secondo giro firma di nuovo: %r %s" % (tag, _tag_remoti(r))
    return ""


def dr11() -> str:
    """La chiave di chi firma vale solo se è nella copia installata dei firmatari, non nella punta."""
    with rete_firma() as r:
        (r["installati"] / "volta.allowed_signers").write_text("# vuoto\n", encoding="utf-8")
        _spingi(r["firma"], "arturo/nuovo.py", "print('nuovo')\n")
        tag, motivo = _firma(nuovi_firmatari=True)
        if tag or "non può firmare" not in motivo:
            return "firma con una chiave fuori dalla copia installata: %r %r" % (tag, motivo)
        os.unlink(r["installati"] / "volta.allowed_signers")
        tag, motivo = _firma()
        if tag or "installat" not in motivo:
            return "senza copia installata dei firmatari firma lo stesso: %r %r" % (tag, motivo)
    return ""


def dr15() -> str:
    """Un'altra sessione pubblica volta-mod-2 fra la lettura dei tag e il push: il push di volta-mod-2 viene
    rifiutato, e firma_tag rilegge i tag e firma volta-mod-3."""
    with rete_firma() as r:
        _spingi(r["firma"], "arturo/nuovo.py", "print('nuovo')\n")
        _git(r["altro"], "tag", "-a", "-m", "dall'altra sessione", "volta-mod-2")
        _git(r["altro"], "push", "--quiet", "origin", "refs/tags/volta-mod-2")
        prima = _git(r["t"], "ls-remote", str(r["origin"]), "refs/tags/volta-mod-2")
        vero, letture = dr.tag_remoti, []

        def in_ritardo():
            # La prima lettura è quella di prima che l'altra sessione pubblicasse: senza volta-mod-2.
            letture.append(1)
            elenco = vero()
            return [x for x in elenco if x[0] != 2] if len(letture) == 1 else elenco
        dr.tag_remoti = in_ritardo
        try:
            tag, motivo = _firma()
        finally:
            dr.tag_remoti = vero
        if tag != "volta-mod-3":
            return "col numero preso non passa al numero dopo: %r %r" % (tag, motivo)
        if _git(r["t"], "ls-remote", str(r["origin"]), "refs/tags/volta-mod-2") != prima:
            return "il tag dell'altra sessione è stato sovrascritto"
        if len(letture) < 2:
            return "dopo il push rifiutato i tag del remoto non si rileggono"
    return ""


TRACEBACK = ('Traceback (most recent call last):\n  File "/usr/lib/python3.9/subprocess.py", line 1083, in run\n'
             "subprocess.TimeoutExpired: Command 'git' timed out after 120 seconds\n")


def dr12() -> str:
    """Il ripiego su python scatta solo per un interprete che manca, non dopo un traceback."""
    chiesti: list = []
    vecchio = dr.subprocess.run

    def prova(rc: int, err: str) -> dict:
        chiesti.clear()

        def run(argv, **kw):
            chiesti.append(list(argv))
            if argv[-2] == "python":
                return subprocess.CompletedProcess(argv, 0, '{"salta": "x"}\n', "")
            return subprocess.CompletedProcess(argv, rc, "", err)
        dr.subprocess.run = run
        try:
            return dr.gira("torre", dr.PROGRAMMA_TESTER, 600)
        finally:
            dr.subprocess.run = vecchio
    e = prova(1, TRACEBACK)
    if len(chiesti) != 1:
        return "dopo un traceback rilancia con python: %r" % [a[-2] for a in chiesti]
    if "TimeoutExpired" not in e.get("errore", "") or not e.get("partito"):
        return "la causa vera si perde: %r" % e
    for rc, err in ((127, "bash: python3: command not found\n"),
                    (1, "'python3' is not recognized as an internal or external command\n"),
                    (9009, "Python was not found; run without arguments to install from the Microsoft Store\n")):
        prova(rc, err)
        if [a[-2] for a in chiesti] != ["python3", "python"]:
            return "con python3 assente (%d) non riprova con python: %r" % (rc, chiesti)
    vecchia = dr.gira
    dr.gira = lambda nome, programma=dr.PROGRAMMA, attesa=600: {"errore": "TimeoutExpired: git", "partito": True}
    try:
        t = dr.tester([("torre", "torre", "connected", ""), ("studio", "studio", "connected", "")])
    finally:
        dr.gira = vecchia
    if t.get("macchina") != "torre" or "TimeoutExpired" not in t.get("errore", ""):
        return "un programma partito e caduto vale come salto: %r" % t
    errore_hc = {"error": {"kind": "spawn_failed", "message": "python: not found"}}
    rc, out, giri = lancia([], MACCHINE[:2], {"torre": errore_hc})
    if rc != 4 or "ERRORE" not in out or "spawn_failed" not in out:
        return "l'errore di hc in JSON su stdout vale come pubblicato: rc %d %r" % (rc, out[-200:])
    return ""


FINTO_VM_LENTO = r'''import json, sys, time
if sys.argv[1:2] == ["controlla"]:
    time.sleep(20)
print(json.dumps({"esito": "allineato", "installato": {"commit": "abc1234"}}))
'''


def dr13() -> str:
    """volta_mod.py che scade: PROGRAMMA non cade e dice lo scadere fra i passi."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "app").mkdir()
        (t / "app" / "volta_mod.py").write_text(FINTO_VM_LENTO, encoding="utf-8")
        env = dict(os.environ, HERDR_APP_HOME=str(t / "app"), VOLTA_DIRAMA_TETTO="1")
        r = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA, capture_output=True, text=True, encoding="utf-8",
                           env=env, timeout=60)
        righe = [x for x in r.stdout.splitlines() if x.startswith("{")]
        if not righe:
            return "nessun JSON, la causa resta in un traceback: %r" % r.stderr[-200:]
        d = json.loads(righe[-1])
        if not any("non ha finito" in p for p in d.get("passi", [])):
            return "lo scadere non compare fra i passi: %r" % d
    return ""


def dr14() -> str:
    """Il passo dei tester non supera il tetto di hc exec: pubblica-beta.py riceve il tempo che resta."""
    if "@TETTO@" in dr.PROGRAMMA_TESTER or not 0 < dr.TETTO_TESTER <= dr.ATTESA_TESTER - 30:
        return "tetto del passo tester %r contro i %d s di hc exec" % (dr.TETTO_TESTER, dr.ATTESA_TESTER)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "canale" / "app").mkdir(parents=True)
        (t / "canale" / "app" / "latest.json").write_text("{}", encoding="utf-8")
        with rete_firma() as rete:
            _spingi(rete["firma"], "volta/pubblica-beta.py", "import time\ntime.sleep(20)\n")
            _firma()
            env = dict(os.environ, VOLTA_REPO=str(rete["firma"]), VOLTA_CANALE=str(t / "canale"), VOLTA_TETTO_TESTER="4")
            p = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA_TESTER, capture_output=True, text=True, env=env,
                               timeout=60)
        d = json.loads(p.stdout.strip().splitlines()[-1])
        if d.get("rc") != 124 or "scaduto" not in d.get("esito", ""):
            return "pubblica-beta.py oltre il tetto non scade: %r" % d
        # Anche il fetch sta nel tetto: uno che non risponde scade col tempo che resta, non a 120 s.
        (t / "repo" / "volta").mkdir(parents=True)
        (t / "repo" / "volta" / "pubblica-beta.py").write_text("print('non deve girare')\n", encoding="utf-8")
        (t / "firme").mkdir()
        (t / "firme" / "volta.allowed_signers").write_text("# vuoto\n", encoding="utf-8")
        env.update(VOLTA_REPO=str(t / "repo"), VOLTA_TETTO_TESTER="2", VOLTA_FIRME=str(t / "firme"))
        subprocess.run(["git", "init", "-q", str(t / "repo")], check=True, timeout=60)
        subprocess.run(["git", "-C", str(t / "repo"), "remote", "add", "origin", "ssh://finto/volta.git"], check=True,
                       timeout=60)
        # Il finto ssh lascia la cartella e le pipe di git: Windows non cancella una cartella in uso.
        dormi = "import os, tempfile, time\nos.chdir(tempfile.gettempdir())\nfor f in (0, 1, 2): os.close(f)\ntime.sleep(8)\n"
        (t / "dormi.py").write_text(dormi, encoding="utf-8")
        env["GIT_SSH_COMMAND"] = '"%s" "%s"' % (Path(sys.executable).as_posix(), (t / "dormi.py").as_posix())
        r = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA_TESTER, capture_output=True, text=True, env=env,
                           timeout=60)
        d = json.loads(r.stdout.strip().splitlines()[-1])
        if "git fetch non ha finito in tempo" not in d.get("esito", "") or d.get("rc") != 1:
            return "git fetch oltre il tetto non scade: %r" % d
    return ""


def dr17() -> str:
    """Il motivo di un errore arriva fino alla riga: il 26/12 il MacBook diceva solo "errore 09898b0" (#7822)."""
    motivo = "git ls-remote: Could not resolve host: github.com"
    prima = dict(GIRO)
    try:
        for giro, atteso in (({"esito": "errore", "motivo": motivo}, motivo), ({"esito": "errore", "passi": ["dal LaunchAgent: errore"]}, "dal LaunchAgent: errore"),
                             ({"esito": "rifiutato", "motivo": "le schede non partono"}, "le schede non partono")):
            GIRO.clear()
            GIRO.update(prima, **giro)
            rc, out, _ = lancia(["--senza-tester"], MACCHINE[:1], {})
            riga = next((r for r in out.splitlines() if r.startswith("torre")), "")
            if "ERRORE" not in riga or atteso not in riga or "abc1234" not in riga or rc != 1:
                return "una macchina ferma non dice perché: rc %d, %r" % (rc, riga)
    finally:
        GIRO.clear()
        GIRO.update(prima)
    if lancia(["--senza-tester"], MACCHINE[:1], {})[0] != 0:
        return "macchine a posto e uscita diversa da 0"
    with tempfile.TemporaryDirectory() as t:
        app = Path(t)
        (app / "volta_mod.py").write_text("import json, sys\nprint('ALLINEATO' if sys.argv[1] == 'controlla' else json.dumps({'esito': 'errore', 'motivo': 'rete giù'}))\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "-"], input=dr.PROGRAMMA, capture_output=True, text=True, env=dict(os.environ, HERDR_APP_HOME=t), timeout=60)
        d = json.loads(r.stdout.strip().splitlines()[-1])
        if d.get("motivo") != "rete giù":
            return "PROGRAMMA non porta il motivo: %r" % d
    return ""


CASI = {"DR17": dr17, "DR01": dr01, "DR02": dr02, "DR03": dr03, "DR04": dr04, "DR05": dr05, "DR06": dr06, "DR07": dr07, "DR08": dr08, "DR09": dr09, "DR10": dr10,
        "DR11": dr11, "DR12": dr12, "DR13": dr13, "DR14": dr14,
        "DR15": dr15, "DR16": dr16}


def main() -> int:
    if os.name == "nt":  # il rilascio parte da un Mac
        dichiara("dirama", "dirama.py gira solo sui Mac")
        return 0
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
