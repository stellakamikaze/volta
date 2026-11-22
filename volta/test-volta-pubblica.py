#!/usr/bin/env python3
"""Banco di volta/pubblica-mod.py (#6041, 18/11/2026) e di volta/pubblica-beta.py (#6217, 21/11/2026).

  python3 volta/test-volta-pubblica.py              tutti i casi
  python3 volta/test-volta-pubblica.py --avvelena   ogni veleno rompe una copia di pubblica-beta.py: il suo
                                                    caso deve uscire rosso

PB01 esito_banco: uscita 0, riassunto tutto verde e nessun ROSSO danno 0, e il riassunto si stampa.
PB02 un banco rosso (uscita 1, righe ROSSO, riassunto) dà 1 con i rossi e il riassunto, anche quando
     stderr finisce con un BrokenPipeError di un figlio.
PB03 un banco che cade prima del riassunto (Traceback) dà un codice diverso da 0 e cita la coda di stderr;
     un banco che esce 0 senza scrivere niente dà 1.
PB04 un banco che esce 0 con un riassunto non tutto verde, o con una riga ROSSO, dà 1.
PB05 interprete_banco: python3.13 nel PATH vince; senza, questo Python se è almeno 3.10; con 3.9 e senza
     python3.13 lo script si ferma e dice perché.
PB06 lancia_banco gira davvero un banco finto in una cartella di Arturo finta: uscita 0 senza riassunto
     dà 1, Traceback dà 1, tutto verde dà 0.
PB07 arturo_predefinito (#6117, 19/11/2026): senza ARTURO_HERDR vince la copia di Arturo in ~/src/arturo-herdr,
     anche se c'è quella dentro Documenti; con la sola copia dentro Documenti resta quella; ARTURO_HERDR vince
     su tutte e due.
PB13 igiene_copia (#6196, 21/11/2026): un worktree di Arturo finto pulito dà verde; un nome privato nella copia
     dà rosso col nome del file; senza tests/igiene.py è rosso.
PB14 main con --senza-banco su un worktree di Arturo finto: un nome privato nel worktree ferma la copia col
     motivo; tolto il nome, la copia esce 0, scrive ORIGINE e dice che il controllo è verde.

pubblica-beta.py, su repository git finti, con gh, herdr-app e il controllo dei nomi privati finti:
PB08 giro buono: su main del repository dei tester arrivano solo arturo/ e i cinque file alla radice, presi
     dal commit e non dal disco; la release ha pacchetto, latest.json senza indirizzo, changelog.md e
     installa.sh, e punta al commit di main. Il secondo giro dice ALLINEATA e non scrive niente.
PB09 controllo dei nomi privati: un nome in un file di arturo/, un nome nel changelog della release, o il
     controllo che manca fermano tutto; main e release non nascono.
PB10 un commit su main scritto da altri ferma la pubblicazione, anche se copia l'oggetto dei commit dello
     script; main resta com'era.
PB11 le release non si cancellano e non si rifanno: un cambio al solo mod va su main senza release nuova (e
     un file tolto alla fonte sparisce da main); un installa.sh cambiato sostituisce solo quell'asset; una
     build nuova fa una release nuova e lascia la vecchia intera.
PB12 guardie: --prova non scrive; pacchetto rovinato, canale vuoto, mod bocciato da herdr-app check e gh
     che non risponde fermano prima del push; --commit pubblica quel commit.
PB15 il tag del mod (#6244): main dei tester riceve lo stesso volta-mod-<N> della fonte, firmato e verificabile
     con le firme del commit, e un secondo giro non lo rifà; una cartella arturo/ senza tag firmato nella fonte,
     un tag leggero nella fonte, la chiave che manca, un numero più nuovo o lo stesso numero con un altro mod
     dai tester fermano senza scrivere niente; dopo volta-sync.sh (stessa cartella, commit nuovo) vale il tag
     di prima.
PB16 lo script che gira e quello del commit (#6358, 22/11/2026): uno script più vecchio del commit che pubblica
     si ferma senza scrivere niente, anche con --prova e con --commit; uguale al commit pubblica; fuori dalla
     cronologia del file gira e lo dice; un commit senza volta/pubblica-beta.py ferma.
"""
from __future__ import annotations

import contextlib
import importlib.util
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("pubblica_mod", QUI / "pubblica-mod.py")
pm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pm)

VERDE = "herdr: 163/163 casi verdi\n"


def pb01() -> str:
    codice, righe = pm.esito_banco(0, "riga\n" + VERDE, "")
    if codice != 0 or righe != [VERDE.strip()]:
        return "tutto verde dà %d %r" % (codice, righe)
    return ""


def pb02() -> str:
    out = "ROSSO HZ23 eccezione TypeError\nherdr: 162/163 casi verdi\n"
    codice, righe = pm.esito_banco(1, out, "Traceback\nBrokenPipeError: [Errno 32] Broken pipe\n")
    if codice != 1:
        return "banco rosso dà %d" % codice
    if righe[0] != "ROSSO HZ23 eccezione TypeError" or "herdr: 162/163 casi verdi" not in righe:
        return "banco rosso non stampa rossi e riassunto: %r" % righe
    return ""


def pb03() -> str:
    codice, righe = pm.esito_banco(1, "", "Traceback (most recent call last):\n  File x\nNameError: nome\n")
    if codice == 0 or "NameError: nome" not in righe[-1]:
        return "Traceback dà %d %r" % (codice, righe)
    codice, righe = pm.esito_banco(0, "", "")
    if codice != 1 or "riassunto" not in righe[-1]:
        return "uscita 0 senza niente dà %d %r" % (codice, righe)
    return ""


def pb04() -> str:
    codice, _ = pm.esito_banco(0, "herdr: 160/163 casi verdi\n", "")
    if codice != 1:
        return "uscita 0 con 160/163 dà %d" % codice
    codice, _ = pm.esito_banco(0, "ROSSO HZ01 x\n" + VERDE, "")
    if codice != 1:
        return "uscita 0 con una riga ROSSO dà %d" % codice
    return ""


@contextlib.contextmanager
def path(cartella: str):
    prima = os.environ.get("PATH", "")
    os.environ["PATH"] = cartella
    try:
        yield
    finally:
        os.environ["PATH"] = prima


def pb05() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        finto = Path(tmp) / "python3.13"
        finto.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        finto.chmod(0o755)
        with path(tmp):
            if pm.interprete_banco((3, 9), "/usr/bin/python3") != str(finto):
                return "con python3.13 nel PATH non lo sceglie"
        vuota = Path(tmp) / "vuota"
        vuota.mkdir()
        with path(str(vuota)):
            if pm.interprete_banco((3, 12), "/qui/python") != "/qui/python":
                return "senza python3.13 non usa questo Python 3.12"
            try:
                pm.interprete_banco((3, 9), "/usr/bin/python3")
            except SystemExit as e:
                if "3.10" not in str(e.code):
                    return "con 3.9 si ferma senza dire la versione: %r" % e.code
            else:
                return "con 3.9 e senza python3.13 non si ferma"
    return ""


def pb06() -> str:
    casi = [("print('niente')\n", 1), ("raise RuntimeError('rotto')\n", 1),
            ("print('herdr: 3/3 casi verdi')\n", 0)]
    for corpo, atteso in casi:
        with tempfile.TemporaryDirectory() as tmp:
            banco = Path(tmp) / pm.BANCO_ARRIVO
            banco.parent.mkdir(parents=True)
            banco.write_text(corpo, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                codice = pm.lancia_banco(Path(tmp), sys.executable)
            if codice != atteso:
                return "banco finto %r dà %d invece di %d" % (corpo.strip(), codice, atteso)
    return ""


def pb07() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        casa = Path(tmp)
        src, doc = casa / "src/arturo-herdr", casa / "Documents/ClaudeCode/arturo-herdr"
        prima = {k: os.environ.get(k) for k in ("HOME", "ARTURO_HERDR")}
        try:
            os.environ["HOME"] = str(casa)
            os.environ.pop("ARTURO_HERDR", None)
            (doc / pm.ARRIVO).mkdir(parents=True)
            if pm.arturo_predefinito() != doc:
                return "con la sola copia dentro Documenti non sceglie quella: %s" % pm.arturo_predefinito()
            (src / pm.ARRIVO).mkdir(parents=True)
            if pm.arturo_predefinito() != src:
                return "con tutte e due le copie sceglie %s invece di ~/src/arturo-herdr" % pm.arturo_predefinito()
            os.environ["ARTURO_HERDR"] = str(casa / "altrove")
            if pm.arturo_predefinito() != casa / "altrove":
                return "ARTURO_HERDR non vince: %s" % pm.arturo_predefinito()
        finally:
            for k, v in prima.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    return ""


# --- pubblica-beta.py -----------------------------------------------------------------------------------------

BETA_SCRIPT = QUI / "pubblica-beta.py"


def carica_beta(script: Path):
    s = importlib.util.spec_from_file_location("pubblica_beta", script)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PB = carica_beta(BETA_SCRIPT)
NOME_PRIVATO = "nomeprivatofinto"

GH_FINTO = r"""
import json, os, shutil, sys
from pathlib import Path
stato, a = Path(os.environ["GH_STATO"]), sys.argv[1:]
with open(str(stato / "log"), "a") as f:
    f.write(json.dumps(a) + "\n")
def opzione(nome):
    return a[a.index(nome) + 1] if nome in a else ""
if a[:1] != ["release"] or len(a) < 3:
    sys.exit(2)
cartella = stato / "release" / a[2]
if a[1] == "view":
    if os.environ.get("GH_GUASTO"):
        print("error connecting to api.github.com", file=sys.stderr)
        sys.exit(1)
    if cartella.is_dir():
        print(json.dumps({"tagName": a[2]}))
        sys.exit(0)
    print("release not found", file=sys.stderr)
    sys.exit(1)
if a[1] == "create":
    if cartella.is_dir():
        print("a release with the same tag name already exists", file=sys.stderr)
        sys.exit(1)
    cartella.mkdir(parents=True)
    for x in a[3:]:
        if x.startswith("--"):
            break
        shutil.copyfile(x, str(cartella / Path(x).name))
    (cartella / ".target").write_text(opzione("--target"))
    (cartella / ".note").write_text(Path(opzione("--notes-file")).read_text())
    sys.exit(0)
if a[1] == "download":
    f = cartella / opzione("--pattern")
    if not f.is_file():
        print("no assets match the file pattern", file=sys.stderr)
        sys.exit(1)
    Path(opzione("--dir")).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(str(f), str(Path(opzione("--dir")) / f.name))
    sys.exit(0)
if a[1] == "upload" and "--clobber" in a and cartella.is_dir():
    shutil.copyfile(a[3], str(cartella / Path(a[3]).name))
    sys.exit(0)
sys.exit(2)
"""

# Il controllo finto: rosso se un file del repository (anche non tracciato) porta il nome privato finto.
IGIENE_FINTA = r"""
import sys
from pathlib import Path
repo = Path(sys.argv[sys.argv.index("--repo") + 1])
for p in repo.rglob("*"):
    if p.is_file() and ".git" not in p.relative_to(repo).parts and "%s" in p.read_text(errors="replace"):
        print("I03 igiene: nomi della config privata nel repository pubblico:\n  " + p.name, file=sys.stderr)
        sys.exit(1)
print("I03 igiene: pulito")
""" % NOME_PRIVATO

# herdr-app finto: `check <cartella>` boccia un mod che ha ROTTO in main.js.
HERDR_FINTO = r"""
import sys
from pathlib import Path
if sys.argv[1] == "check" and "ROTTO" in (Path(sys.argv[2]) / "main.js").read_text():
    print("mod rotto: main.js non si carica", file=sys.stderr)
    sys.exit(1)
"""

FILE_ATTESI = ["GUIDA.md", "README.md", "arturo/firme/volta.allowed_signers", "arturo/installa-herdr.sh", "arturo/mods/arturo/main.js",
               "arturo/volta_mod.py", "disinstalla.sh", "installa.sh", "volta-beta"]


def g(cwd: Path, *args: str) -> str:
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    r = subprocess.run(["git", "-c", "user.name=banco", "-c", "user.email=banco@example.invalid", *args],
                       cwd=str(cwd), capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout.strip()


class Banco:
    """Una fonte di Volta finta (con file privati che non devono uscire), il suo origin, un canale con una
    build, il repository dei tester vuoto e i programmi finti."""

    def __init__(self, tmp: Path, script: str | None = None):
        """`script`: il testo di volta/pubblica-beta.py nella fonte; di serie è quello dello script che gira."""
        self.t = tmp
        self.src, self.origine, self.beta, self.canale = tmp / "src", tmp / "origine.git", tmp / "beta.git", tmp / "canale"
        self.stato = tmp / "gh"
        for d in (self.stato, tmp / "casa", tmp / "finti"):
            d.mkdir()
        for nome, corpo in (("gh.py", GH_FINTO), ("igiene.py", IGIENE_FINTA), ("herdr.py", HERDR_FINTO)):
            (tmp / "finti" / nome).write_text(corpo, encoding="utf-8")
        self.env = {
            "HOME": str(tmp / "casa"), "USERPROFILE": str(tmp / "casa"),
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "VOLTA_REPO": str(self.src), "VOLTA_CANALE": str(self.canale), "VOLTA_BETA_REPO": "prova/volta-beta",
            "VOLTA_BETA_SORGENTE": str(self.beta), "VOLTA_IGIENE": str(tmp / "finti" / "igiene.py"),
            "VOLTA_GH": json.dumps([sys.executable, str(tmp / "finti" / "gh.py")]),
            "VOLTA_HERDR_APP": json.dumps([sys.executable, str(tmp / "finti" / "herdr.py")]),
            "GH_STATO": str(self.stato), "GH_GUASTO": "",
        }
        # La firma del mod (#6244): una chiave di prova, in elenco nelle firme della fonte.
        self.chiave = tmp / "finti" / "chiave-prova"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "banco", "-f", str(self.chiave)], check=True)
        self.env["VOLTA_CHIAVE_FIRMA"] = str(self.chiave)
        self.n = 0
        g(tmp, "init", "-q", "--bare", "-b", "main", str(self.beta))
        g(tmp, "init", "-q", "--bare", str(self.origine))
        g(tmp, "init", "-q", "-b", "volta", str(self.src))
        g(self.src, "remote", "add", "origin", str(self.origine))
        self.scrivi("arturo/volta_mod.py", (QUI.parent / "arturo" / "volta_mod.py").read_text(encoding="utf-8"))
        self.scrivi("arturo/installa-herdr.sh", "#!/bin/sh\necho layout\n", True)
        self.scrivi("arturo/mods/arturo/main.js", "export default class {}\n")
        pubblica = " ".join(self.chiave.with_name("chiave-prova.pub").read_text(encoding="utf-8").split()[:2])
        self.scrivi("arturo/firme/volta.allowed_signers", 'banco namespaces="git" %s\n' % pubblica)
        for nome in ("installa.sh", "disinstalla.sh", "volta-beta"):
            self.scrivi("volta/beta/" + nome, "#!/bin/sh\necho %s uno\n" % nome, True)
        self.scrivi("volta/beta/GUIDA.md", "# Guida\n")
        self.scrivi("volta/beta/README.md", "Leggi [la guida](GUIDA.md).\n")
        self.scrivi(PB.SCRIPT, PB.MIO.decode("utf-8") if script is None else script)
        # file della fonte che i tester non devono vedere
        self.scrivi("VOLTA.md", "note interne\n")
        self.scrivi("volta/test-interno.py", "print('banco')\n")
        self.scrivi("volta/beta/appunti.md", "non ammesso\n")
        self.scrivi("src/main.rs", "fn main() {}\n")
        self.salva("primo")
        self.build("0.1.16.700")

    def scrivi(self, rel: str, testo: str, eseguibile: bool = False) -> None:
        f = self.src / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(testo, encoding="utf-8")
        if eseguibile:
            f.chmod(0o755)

    def salva(self, messaggio: str, tag: bool = True) -> str:
        """Commit e push sul ramo volta; poi il tag volta-mod-<N+1> firmato, come volta/dirama.py."""
        g(self.src, "add", "-A")
        g(self.src, "commit", "-q", "-m", messaggio)
        g(self.src, "push", "-q", "origin", "volta")
        if tag:
            self.tagga()
        return g(self.src, "rev-parse", "HEAD")

    def tagga(self, firmato: bool = True) -> str:
        self.n += 1
        nome = "volta-mod-%d" % self.n
        if firmato:
            g(self.src, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(self.chiave), "tag", "-s", "-m", nome, nome)
        else:
            g(self.src, "tag", nome)
        g(self.src, "push", "-q", "origin", "refs/tags/" + nome)
        return nome

    def tag_beta(self) -> list:
        return sorted(g(self.beta, "tag", "-l", "volta-mod-*").split())

    def build(self, versione: str, changelog: str = "## [0.1.16]\nnovità della versione\n") -> Path:
        cartella = self.canale / "app" / versione
        cartella.mkdir(parents=True)
        eseguibile = self.t / ("Volta-" + versione)
        eseguibile.write_text("#!/bin/sh\necho herdr-app %s\n" % versione, encoding="utf-8")
        with tarfile.open(str(cartella / PB.PACCO), "w:gz") as tar:
            tar.add(str(eseguibile), arcname="Volta.app/Contents/MacOS/Volta")
        (cartella / "changelog.md").write_text(changelog, encoding="utf-8")
        sha = hashlib.sha256((cartella / PB.PACCO).read_bytes()).hexdigest()
        manifest = {"version": versione, "targets": {"macos-aarch64": {
            "url": "https://canale.invalid/volta/app/%s/%s" % (versione, PB.PACCO), "sha256": sha}}}
        (self.canale / "app" / "latest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return cartella / PB.PACCO

    def corri(self, *argv: str, **env: str) -> tuple:
        prima = {k: os.environ.get(k) for k in list(self.env) + list(env)}
        os.environ.update(dict(self.env, **env))
        uscita = io.StringIO()
        try:
            with contextlib.redirect_stdout(uscita):
                rc = PB.main(list(argv))
        finally:
            for k, v in prima.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        return rc, uscita.getvalue().strip().splitlines()[-1] if uscita.getvalue().strip() else ""

    def main_beta(self) -> str:
        r = subprocess.run(["git", "rev-parse", "-q", "--verify", "refs/heads/main"], cwd=str(self.beta), capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""

    def file_beta(self) -> list:
        return sorted(g(self.beta, "ls-tree", "-r", "--name-only", "main").splitlines())

    def mostra(self, rel: str) -> str:
        return g(self.beta, "show", "main:" + rel)

    def gh(self, verbo: str) -> list:
        f = self.stato / "log"
        righe = [json.loads(x) for x in f.read_text().splitlines()] if f.is_file() else []
        return [a for a in righe if a[1:2] == [verbo]]

    def release(self, tag: str) -> Path:
        return self.stato / "release" / tag

    def intatto(self) -> str:
        """"" se nel repository dei tester non è nato niente: né main, né release, né asset caricati."""
        if self.main_beta():
            return "main è nato lo stesso"
        if self.gh("create") or self.gh("upload"):
            return "gh ha scritto una release lo stesso"
        return ""


def pb08() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        commit = g(b.src, "rev-parse", "HEAD")
        # sul disco, non in git: non devono uscire
        b.scrivi("arturo/mods/arturo/main.js", "SPORCO\n")
        b.scrivi("arturo/non-tracciato.txt", "appunti\n")
        rc, riga = b.corri()
        if rc != 0 or not riga.startswith("VOLTA BETA OK"):
            return "giro buono: uscita %d, %r" % (rc, riga)
        if b.file_beta() != FILE_ATTESI:
            return "su main ci sono %r" % b.file_beta()
        if "SPORCO" in b.mostra("arturo/mods/arturo/main.js"):
            return "main.js viene dal disco e non dal commit"
        if b.mostra("README.md") != "Leggi [la guida](GUIDA.md)." or b.mostra("installa.sh") != "#!/bin/sh\necho installa.sh uno":
            return "i file alla radice non sono quelli di volta/beta"
        if not g(b.beta, "ls-tree", "main", "installa.sh").startswith("100755"):
            return "installa.sh ha perso il permesso di esecuzione"
        if g(b.beta, "log", "--format=%an|%s", "main") != "%s|Pubblicazione da volta %s" % (PB.NOME, commit):
            return "commit di main: %r" % g(b.beta, "log", "--format=%an|%s", "main")
        r = b.release("v0.1.16.700")
        asset = sorted(p.name for p in r.iterdir() if not p.name.startswith(".")) if r.is_dir() else []
        if asset != ["changelog.md", PB.PACCO, "installa.sh", "latest.json"]:
            return "asset della release: %r" % asset
        m = json.loads((r / "latest.json").read_text())
        voce = m["targets"]["macos-aarch64"]
        if m["version"] != "0.1.16.700" or voce != {"sha256": hashlib.sha256((r / PB.PACCO).read_bytes()).hexdigest()}:
            return "latest.json della release: %r" % m
        if (r / ".target").read_text() != b.main_beta():
            return "la release punta a %r e non al commit di main" % (r / ".target").read_text()
        if "novità della versione" not in (r / ".note").read_text() or (r / "installa.sh").read_text() != "#!/bin/sh\necho installa.sh uno\n":
            return "note o installa.sh della release sbagliati"
        prima = b.main_beta()
        rc, riga = b.corri()
        if rc != 0 or not riga.startswith("VOLTA BETA ALLINEATA"):
            return "secondo giro: uscita %d, %r" % (rc, riga)
        if b.main_beta() != prima or len(b.gh("create")) != 1 or b.gh("upload"):
            return "il secondo giro ha scritto qualcosa"
    return ""


def pb09() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        rc, riga = b.corri(VOLTA_IGIENE=str(Path(tmp) / "non-c-e" / "igiene.py"))
        if rc != 1 or "non trovo il controllo dei nomi privati" not in riga or b.intatto():
            return "senza il controllo: uscita %d, %r, %s" % (rc, riga, b.intatto())
        b.build("0.1.16.701", "## [0.1.16]\nlavoro per %s\n" % NOME_PRIVATO)
        rc, riga = b.corri()
        if rc != 1 or "nomi privati è rosso" not in riga or b.intatto():
            return "nome privato nel changelog: uscita %d, %r, %s" % (rc, riga, b.intatto())
        b.build("0.1.16.702")
        b.scrivi("arturo/mods/arturo/dati.js", "// %s\n" % NOME_PRIVATO)
        b.salva("nome privato nel mod")
        rc, riga = b.corri()
        if rc != 1 or "nomi privati è rosso" not in riga or b.intatto():
            return "nome privato in arturo/: uscita %d, %r, %s" % (rc, riga, b.intatto())
    return ""


def pb10() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        rc, riga = b.corri()
        if rc != 0:
            return "giro buono: uscita %d, %r" % (rc, riga)
        nostro = b.main_beta()
        mano = Path(tmp) / "mano"
        g(Path(tmp), "clone", "-q", str(b.beta), str(mano))
        # un commit che copia l'oggetto dello script, ma con un altro autore
        (mano / "estraneo.txt").write_text("a mano\n")
        g(mano, "add", "-A")
        g(mano, "commit", "-q", "-m", "Pubblicazione da volta %s" % ("0" * 40))
        g(mano, "push", "-q", "origin", "main")
        copiato = b.main_beta()
        b.scrivi("arturo/mods/arturo/main.js", "export default class { nuovo() {} }\n")
        b.salva("mod nuovo")
        b.build("0.1.16.701")
        rc, riga = b.corri()
        if rc != 1 or "non ha scritto questo script" not in riga:
            return "commit di un altro autore con l'oggetto copiato: uscita %d, %r" % (rc, riga)
        if b.main_beta() != copiato or len(b.gh("create")) != 1:
            return "ha pubblicato sopra il commit di un altro"
        # un commit con l'autore dello script, ma con un oggetto suo
        g(mano, "-c", "user.name=" + PB.NOME, "-c", "user.email=" + PB.POSTA, "commit", "-q", "--amend", "--reset-author", "-m", "correzione a mano")
        g(mano, "push", "-q", "--force", "origin", "main")
        fermo = b.main_beta()
        rc, riga = b.corri()
        if rc != 1 or "non ha scritto questo script" not in riga or b.main_beta() != fermo or fermo == nostro:
            return "commit con un oggetto non suo: uscita %d, %r" % (rc, riga)
    return ""


def pb11() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        b.scrivi("arturo/vecchio.txt", "si toglie\n")
        b.salva("file che poi si toglie")
        rc, riga = b.corri()
        if rc != 0 or "arturo/vecchio.txt" not in b.file_beta():
            return "giro buono: uscita %d, %r" % (rc, riga)
        primo = b.release("v0.1.16.700")
        pacco = (primo / PB.PACCO).read_bytes()
        # solo il mod: main cambia, la release no
        (b.src / "arturo/vecchio.txt").unlink()
        b.scrivi("arturo/mods/arturo/main.js", "export default class { nuovo() {} }\n")
        b.salva("mod nuovo")
        rc, riga = b.corri()
        if rc != 0 or not riga.startswith("VOLTA BETA OK"):
            return "cambio al solo mod: uscita %d, %r" % (rc, riga)
        if b.file_beta() != FILE_ATTESI or "nuovo()" not in b.mostra("arturo/mods/arturo/main.js"):
            return "main dopo il cambio al mod: %r" % b.file_beta()
        if len(b.gh("create")) != 1 or b.gh("upload"):
            return "un cambio al solo mod ha toccato le release"
        # installa.sh cambia: si sostituisce solo quell'asset
        b.scrivi("volta/beta/installa.sh", "#!/bin/sh\necho installa.sh due\n", True)
        b.salva("installatore nuovo")
        rc, riga = b.corri()
        caricati = b.gh("upload")
        if rc != 0 or len(caricati) != 1 or "--clobber" not in caricati[0] or Path(caricati[0][3]).name != "installa.sh":
            return "installa.sh nuovo: uscita %d, %r, upload %r" % (rc, riga, caricati)
        if (primo / "installa.sh").read_text() != "#!/bin/sh\necho installa.sh due\n" or (primo / PB.PACCO).read_bytes() != pacco:
            return "l'asset installa.sh non è quello nuovo, o il pacchetto è cambiato"
        if len(b.gh("create")) != 1:
            return "la release è stata rifatta"
        # build nuova: release nuova, la vecchia resta intera
        b.build("0.1.16.701")
        rc, riga = b.corri()
        if rc != 0 or len(b.gh("create")) != 2 or not (b.release("v0.1.16.701") / PB.PACCO).is_file():
            return "build nuova: uscita %d, %r" % (rc, riga)
        if (primo / PB.PACCO).read_bytes() != pacco or not (primo / "latest.json").is_file():
            return "la release vecchia non è più intera"
        if b.gh("delete") or any("delete" in " ".join(a) for a in b.gh("create") + b.gh("upload")):
            return "gh ha ricevuto un comando che cancella"
    return ""


def pb12() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        primo = g(b.src, "rev-parse", "HEAD")
        rc, riga = b.corri("--prova")
        if rc != 0 or not riga.startswith("VOLTA BETA PROVA") or b.intatto():
            return "--prova: uscita %d, %r, %s" % (rc, riga, b.intatto())
        rc, riga = b.corri(GH_GUASTO="1")
        if rc != 1 or "non dice se la release" not in riga or b.intatto():
            return "gh che non risponde: uscita %d, %r, %s" % (rc, riga, b.intatto())
        pacco = b.canale / "app" / "0.1.16.700" / PB.PACCO
        buono = pacco.read_bytes()
        pacco.write_bytes(buono + b"x")
        rc, riga = b.corri()
        if rc != 1 or "non è buono" not in riga or b.intatto():
            return "pacchetto rovinato: uscita %d, %r, %s" % (rc, riga, b.intatto())
        pacco.write_bytes(buono)
        manifest = (b.canale / "app" / "latest.json").read_text()
        (b.canale / "app" / "latest.json").unlink()
        rc, riga = b.corri()
        if rc != 1 or "non ha una build leggibile" not in riga or b.intatto():
            return "canale vuoto: uscita %d, %r, %s" % (rc, riga, b.intatto())
        (b.canale / "app" / "latest.json").write_text(manifest)
        b.scrivi("arturo/mods/arturo/main.js", "ROTTO\n")
        b.salva("mod rotto")
        rc, riga = b.corri()
        if rc != 1 or "boccia il mod" not in riga or b.intatto():
            return "mod bocciato: uscita %d, %r, %s" % (rc, riga, b.intatto())
        rc, riga = b.corri("--commit", primo)
        if rc != 0 or "ROTTO" in b.mostra("arturo/mods/arturo/main.js"):
            return "--commit: uscita %d, %r" % (rc, riga)
        if not g(b.beta, "log", "--format=%s", "main").endswith(primo):
            return "--commit non ha pubblicato quel commit"
    return ""


@contextlib.contextmanager
def senza_volta_igiene():
    vecchio = os.environ.pop("VOLTA_IGIENE", None)
    try:
        yield
    finally:
        if vecchio is not None:
            os.environ["VOLTA_IGIENE"] = vecchio


def arturo_finto(radice: Path) -> Path:
    """Un worktree di Arturo finto: shared/volta salvata in git e il controllo finto in tests/igiene.py."""
    arturo = radice / "arturo"
    (arturo / pm.ARRIVO).mkdir(parents=True)
    (arturo / pm.ARRIVO / "vecchio.txt").write_text("copia di prima\n")
    (arturo / "tests").mkdir()
    # Dentro il worktree il controllo finto non porta il nome intero, se no troverebbe sé stesso.
    spezzato = IGIENE_FINTA.replace('"%s"' % NOME_PRIVATO, '("%s" + "%s")' % (NOME_PRIVATO[:6], NOME_PRIVATO[6:]))
    if spezzato == IGIENE_FINTA:
        raise RuntimeError("IGIENE_FINTA non ha più il nome privato fra virgolette")
    (arturo / "tests" / "igiene.py").write_text(spezzato, encoding="utf-8")
    g(radice, "init", "-q", str(arturo))
    g(arturo, "add", "-A")
    g(arturo, "commit", "-q", "-m", "arturo finto")
    return arturo


def pb13() -> str:
    with tempfile.TemporaryDirectory() as tmp, senza_volta_igiene():
        arturo = arturo_finto(Path(tmp))
        if pm.igiene_copia(arturo):
            return "copia pulita: %r" % pm.igiene_copia(arturo)
        (arturo / pm.ARRIVO / "firme.txt").write_text("chiave di %s\n" % NOME_PRIVATO)
        motivo = pm.igiene_copia(arturo)
        if "nomi privati è rosso" not in motivo or "firme.txt" not in motivo:
            return "nome privato nella copia: %r" % motivo
        (arturo / "tests" / "igiene.py").unlink()
        if "non trovo il controllo" not in pm.igiene_copia(arturo):
            return "senza tests/igiene.py: %r" % pm.igiene_copia(arturo)
    return ""


def pb14() -> str:
    with tempfile.TemporaryDirectory() as tmp, senza_volta_igiene():
        arturo = arturo_finto(Path(tmp))
        (arturo / "appunti.txt").write_text("lavoro per %s\n" % NOME_PRIVATO)
        uscita = io.StringIO()
        try:
            with contextlib.redirect_stdout(uscita):
                pm.main(["--arturo", str(arturo), "--senza-banco"])
            return "main con un nome privato nel worktree non si ferma"
        except SystemExit as e:
            if "nomi privati è rosso" not in str(e.code) or "appunti.txt" not in str(e.code):
                return "main si ferma col motivo sbagliato: %r" % e.code
        (arturo / "appunti.txt").unlink()
        g(arturo, "add", "-A")
        g(arturo, "commit", "-q", "-m", "copia di prima")
        try:
            with contextlib.redirect_stdout(uscita):
                codice = pm.main(["--arturo", str(arturo), "--senza-banco"])
        except SystemExit as e:
            return "main con la copia pulita si ferma: %r" % e.code
        if codice != 0 or "controllo dei nomi privati: verde" not in uscita.getvalue():
            return "main con la copia pulita: %r, %r" % (codice, uscita.getvalue()[-200:])
        if not (arturo / pm.ARRIVO / "ORIGINE").is_file():
            return "main non ha scritto la copia"
    return ""


def pb15() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        rc, riga = b.corri()
        if rc != 0 or b.tag_beta() != ["volta-mod-1"]:
            return "giro buono: uscita %d, %r, tag %r" % (rc, riga, b.tag_beta())
        if g(b.beta, "rev-parse", "volta-mod-1^{commit}") != b.main_beta() or g(b.beta, "cat-file", "-t", "volta-mod-1") != "tag":
            return "volta-mod-1 dei tester non è un tag annotato su main"
        firme = Path(tmp) / "firme-dal-main"
        firme.write_text(b.mostra("arturo/firme/volta.allowed_signers") + "\n")
        g(b.beta, "-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=%s" % firme, "verify-tag", "volta-mod-1")
        rc, riga = b.corri()
        if rc != 0 or not riga.startswith("VOLTA BETA ALLINEATA") or b.tag_beta() != ["volta-mod-1"]:
            return "secondo giro: uscita %d, %r" % (rc, riga)
        # volta-sync.sh: commit nuovo con la stessa cartella arturo/, senza tag nuovo
        b.scrivi("src/main.rs", "fn main() { println!(); }\n")
        b.salva("herdr nuovo", tag=False)
        rc, riga = b.corri()
        if rc != 0 or b.tag_beta() != ["volta-mod-1"]:
            return "dopo il ribasamento: uscita %d, %r, %r" % (rc, riga, b.tag_beta())
        # una cartella arturo/ nuova senza tag, poi con un tag leggero: fermo, niente scritto
        prima = b.main_beta()
        b.scrivi("arturo/mods/arturo/main.js", "export default class { senza() {} }\n")
        b.salva("senza tag", tag=False)
        for come in ("senza tag", "tag leggero"):
            rc, riga = b.corri()
            if rc != 1 or b.main_beta() != prima or b.tag_beta() != ["volta-mod-1"]:
                return "%s: uscita %d, %r" % (come, rc, riga)
            if come == "senza tag" and "dirama.py" not in riga:
                return "senza tag il motivo non nomina dirama.py: %r" % riga
            if come == "senza tag":
                b.tagga(firmato=False)
        g(b.src, "tag", "-d", "volta-mod-2")
        g(b.src, "push", "-q", "origin", ":refs/tags/volta-mod-2")
        b.n = 2
        b.tagga()
        # senza chiave: fermo prima di scrivere
        rc, riga = b.corri(VOLTA_CHIAVE_FIRMA=str(Path(tmp) / "non-c-e"))
        if rc != 1 or "manca la chiave" not in riga or b.main_beta() != prima:
            return "senza chiave: uscita %d, %r" % (rc, riga)
        rc, riga = b.corri()
        if rc != 0 or b.tag_beta() != ["volta-mod-1", "volta-mod-3"]:
            return "tag buono dopo i rifiuti: uscita %d, %r, %r" % (rc, riga, b.tag_beta())
        # dai tester un numero più nuovo, o lo stesso numero con un altro mod: fermo
        mano = Path(tmp) / "mano"
        g(Path(tmp), "clone", "-q", str(b.beta), str(mano))
        g(mano, "tag", "volta-mod-9", "HEAD~1")
        g(mano, "push", "-q", "origin", "refs/tags/volta-mod-9")
        b.scrivi("arturo/mods/arturo/main.js", "export default class { quattro() {} }\n")
        b.salva("quattro")
        prima = b.main_beta()
        rc, riga = b.corri()
        if rc != 1 or "più nuovo" not in riga or b.main_beta() != prima:
            return "numero più nuovo dai tester: uscita %d, %r" % (rc, riga)
        g(mano, "push", "-q", "origin", ":refs/tags/volta-mod-9")
        g(mano, "tag", "volta-mod-4", "HEAD~1")
        g(mano, "push", "-q", "origin", "refs/tags/volta-mod-4")
        rc, riga = b.corri()
        if rc != 1 or "porta un altro mod" not in riga:
            return "stesso numero con un altro mod: uscita %d, %r" % (rc, riga)
    return ""


def pb16() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        # il commit da pubblicare porta uno script più nuovo di quello che gira: fermo, niente scritto
        # due versioni dopo: la versione che gira non sta nell'ultimo cambio del file, ma nella cronologia
        b.scrivi(PB.SCRIPT, PB.MIO.decode("utf-8") + "# più nuovo\n")
        primo_nuovo = b.salva("script nuovo")
        b.scrivi(PB.SCRIPT, PB.MIO.decode("utf-8") + "# più nuovo\n# ancora più nuovo\n")
        commit = b.salva("script ancora più nuovo")
        rc, riga = b.corri()
        if rc != 1 or "più vecchio" not in riga or commit[:7] not in riga or b.intatto():
            return "script vecchio, commit nuovo: uscita %d, %r, %s" % (rc, riga, b.intatto())
        rc, riga = b.corri("--prova")
        if rc != 1 or "più vecchio" not in riga:
            return "script vecchio con --prova: uscita %d, %r" % (rc, riga)
        # dopo volta-sync.sh: commit nuovo, stesso contenuto dello script che gira, dopo quello più nuovo
        b.scrivi(PB.SCRIPT, PB.MIO.decode("utf-8"))
        b.salva("script di prima")
        rc, riga = b.corri()
        if rc != 0 or not riga.startswith("VOLTA BETA OK"):
            return "script uguale a quello del commit: uscita %d, %r" % (rc, riga)
        # --commit su un commit di prima, quello più nuovo: fermo anche lì
        rc, riga = b.corri("--commit", primo_nuovo)
        if rc != 1 or "più vecchio" not in riga:
            return "--commit col commit più nuovo: uscita %d, %r" % (rc, riga)
    with tempfile.TemporaryDirectory() as tmp:
        # uno script che non sta nella cronologia del file (copia in prova, più nuova): gira
        b = Banco(Path(tmp), script="# un'altra versione dello script\n")
        rc, riga = b.corri()
        if rc != 0 or not riga.startswith("VOLTA BETA OK"):
            return "script fuori dalla cronologia: uscita %d, %r" % (rc, riga)
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        g(b.src, "rm", "-q", PB.SCRIPT)
        b.salva("senza lo script")
        rc, riga = b.corri()
        if rc != 1 or "manca %s" % PB.SCRIPT not in riga or b.intatto():
            return "commit senza lo script: uscita %d, %r, %s" % (rc, riga, b.intatto())
    return ""


# (caso, testo giusto di pubblica-beta.py, testo rotto): il caso deve uscire rosso sulla copia rotta.
VELENI = [
    ("PB16", "    if mio in storia:\n", "    if False:\n"),
    ("PB16", "    if mio in storia:\n", "    if mio != attuale.strip():\n"),
    ("PB16", '"--no-renames", "--full-history", commit,', '"--no-renames", "--full-history", "-1", commit,'),
    ("PB16", "    script_aggiornato(repo, commit, tmp)\n", ""),
    ("PB16", "    if rc != 0:\n        raise Fermo(\"nel commit %s manca %s", "    if False:\n        raise Fermo(\"nel commit %s manca %s"),
    ("PB15", '    tag_mod_fonte = tag_della_fonte(repo, commit, estratto)\n', '    tag_mod_fonte = "volta-mod-1"\n'),
    ("PB15", '        if albero(repo, tag) == cercato:\n', '        if True:\n'),
    ("PB15", '    if rc != 0 or corri(["git", "cat-file", "-t", "refs/tags/" + tag], cwd)[1].strip() != "tag":\n', '    if False:\n'),
    ("PB15", '    if esistenti and esistenti[-1][0] > n:\n', '    if False:\n'),
    ("PB15", '        if albero(clone, tag) != albero(clone, "HEAD"):\n', '        if False:\n'),
    ("PB15", '    if nuovo_tag and not chiave().is_file():\n', '    if False:\n'),
    ("PB15", '        rc, out = corri(["git", *accesso, "push", "-q", "origin", "refs/tags/" + tag_mod_fonte], clone)\n', '        rc, out = 0, ""\n'),
    ("PB08", '"volta-beta", "GUIDA.md", "README.md")', '"volta-beta", "README.md")'),
    ("PB08", '{"sha256": build["sha"]}}}', '{"sha256": build["sha"], "url": "https://canale.invalid/x"}}}'),
    ("PB08", '"--target", sha_main,', '"--target", RAMO,'),
    ("PB08", 'if not git(clone, "status", "--porcelain"):', 'if False:'),
    ("PB08", 'archivio, estratto = tmp / "fonte.tar", tmp / "estratto"',
     'archivio, estratto = tmp / "fonte.tar", tmp / "estratto"; git(repo, "add", "-A"); commit = git(repo, "stash", "create")'),
    ("PB09", 'if rc != 0:\n        raise Fermo("il controllo dei nomi privati', 'if False:\n        raise Fermo("il controllo dei nomi privati'),
    ("PB09", "if changelog:\n            appoggio.write_text", "if False:\n            appoggio.write_text"),
    ("PB09", "if not script.is_file():", "if False:"),
    ("PB10", "estranei = [r for r in righe if not nostro(r)]", "estranei = []"),
    ("PB10", "parti[0] == NOME and parti[1] == POSTA and ", ""),
    ("PB10", " and bool(OGGETTO.match(parti[2]))", ""),
    ("PB11", "    if not c_e:\n        crea_release(", "    if True:\n        crea_release("),
    ("PB11", "installa_cambia = c_e and installa_pubblicato(gh, nome_repo, tag, tmp) != nuovo", "installa_cambia = False"),
    ("PB11", '        if vecchio.name == ".git":\n            continue\n', '        if vecchio.name in (".git", "arturo"):\n            continue\n'),
    ("PB12", "    if prova:\n        return", "    if False:\n        return"),
    ("PB12", "guasto = vm.pacco_buono(pacco, sha)", 'guasto = ""'),
    ("PB12", '    if rosso:\n        raise Fermo("herdr-app check', '    if False:\n        raise Fermo("herdr-app check'),
    ("PB12", 'raise Fermo("gh non dice', 'return False; raise Fermo("gh non dice'),
    ("PB12", 'riferimento = argv[argv.index("--commit") + 1]', 'riferimento = "origin/volta"'),
    ("PB12", "if not VERSIONE.fullmatch(versione) or not re.fullmatch", "if False and not re.fullmatch"),
]


def avvelena() -> int:
    global PB
    giusto = BETA_SCRIPT.read_text(encoding="utf-8")
    rossi = 0
    try:
        for caso, vecchio, rotto in VELENI:
            if giusto.count(vecchio) != 1:
                print("VELENO %s SENZA TESTO: %r" % (caso, vecchio[:70]))
                return 1
            with tempfile.TemporaryDirectory(prefix="veleno-pubblica-") as tmp:
                copia = Path(tmp) / "pubblica-beta.py"
                copia.write_text(giusto.replace(vecchio, rotto), encoding="utf-8")
                PB = carica_beta(copia)
                try:
                    motivo = CASI[caso]()
                except Exception as e:  # noqa: BLE001
                    motivo = "eccezione %s: %s" % (type(e).__name__, e)
            if not motivo:
                print("VELENO %s NON ATTACCA: %r" % (caso, vecchio[:70]))
                return 1
            print("VELENO %s ROSSO: %s" % (caso, motivo[:120]))
            rossi += 1
    finally:
        PB = carica_beta(BETA_SCRIPT)
    print("VELENI_ROSSI=%d veleni=%d" % (rossi, len(VELENI)))
    return 0


CASI = {"PB01": pb01, "PB02": pb02, "PB03": pb03, "PB04": pb04, "PB05": pb05, "PB06": pb06, "PB07": pb07,
        "PB08": pb08, "PB09": pb09, "PB10": pb10, "PB11": pb11, "PB12": pb12, "PB13": pb13, "PB14": pb14,
        "PB15": pb15, "PB16": pb16}


def main() -> int:
    if "--avvelena" in sys.argv:
        return avvelena()
    rossi = ["%s veleno senza testo: %r" % (v[0], v[1][:60]) for v in VELENI
             if BETA_SCRIPT.read_text(encoding="utf-8").count(v[1]) != 1]
    for nome, caso in CASI.items():
        try:
            motivo = caso()
        except Exception as e:  # noqa: BLE001
            motivo = "eccezione %s: %s" % (type(e).__name__, e)
        if motivo:
            rossi.append("%s %s" % (nome, motivo))
    for r in rossi:
        print("ROSSO", r)
    print("pubblica: %d/%d casi verdi" % (len(CASI) - len(rossi), len(CASI)))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
