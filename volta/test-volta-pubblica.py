#!/usr/bin/env python3
"""Banco di volta/pubblica-mod.py (#6041, 18/11/2026; dal 23/11/2026 non copia più in Arturo) e di volta/pubblica-beta.py (#6217, 21/11/2026).

  python3 volta/test-volta-pubblica.py              tutti i casi
  python3 volta/test-volta-pubblica.py --avvelena   ogni veleno rompe una copia di pubblica-beta.py, di un
                                                    workflow o di test_herdr.py: il suo caso deve uscire rosso

PB01 esito_banco: uscita 0, riassunto tutto verde e nessun ROSSO danno 0, e il riassunto si stampa.
PB02 un banco rosso (uscita 1, righe ROSSO, riassunto) dà 1 con i rossi e il riassunto, anche quando
     stderr finisce con un BrokenPipeError di un figlio.
PB03 un banco che cade prima del riassunto (Traceback) dà un codice diverso da 0 e cita la coda di stderr;
     un banco che esce 0 senza scrivere niente dà 1.
PB04 un banco che esce 0 con un riassunto non tutto verde, o con una riga ROSSO, dà 1.
PB05 interprete_banco: python3.13 nel PATH vince; senza, questo Python se è almeno 3.10; con 3.9 e senza
     python3.13 lo script si ferma e dice perché.
PB06 lancia_banco gira davvero un banco finto (volta/test_herdr.py in un repository finto): uscita 0 senza
     riassunto dà 1, Traceback dà 1, tutto verde dà 0.
PB07 main (revisione del 22/11/2026, passo 9c): arturo/ con modifiche non salvate ferma lo script; un mod
     bocciato da herdr-app check lo ferma; col mod salvato e il controllo verde esce 0 e non scrive niente
     fuori da questo repository (niente shared/volta, niente ORIGINE, niente copia del banco).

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
     dai tester fermano senza scrivere niente; un commit senza tag sulla punta non esce e non gira, e ai tester resta
     l'ultima versione firmata (#7404, 16/12/2026); un tag firmato ripubblicato con un altro numero ferma.
PB16 lo script che gira e quello del commit (#6358, 22/11/2026): uno script più vecchio del commit che pubblica
     si ferma senza scrivere niente, anche con --prova e con --commit; uguale al commit pubblica; fuori dalla
     cronologia del file gira e lo dice; un commit senza volta/pubblica-beta.py ferma.
PB17 --pubblico (F7, 29/11/2026): il repository di serie è quello di VOLTA_RELEASES in src/update.rs; --prova non
     scrive; la release ha solo pacchetto, latest.json con l'indirizzo assoluto del pacchetto nella release,
     changelog.md e install.sh, nasce senza --target nel repository di VOLTA_PUBBLICO_REPO, anche con una cartella
     arturo/ senza tag; main e tag dei tester restano intatti; il secondo giro dice ALLINEATA; un nome privato nel
     changelog ferma prima di gh.
PB18 l'installatore pubblico nella release di --pubblico (30/11/2026): install.sh è volta/install.sh del commit, non
     del disco; un install.sh cambiato nel commit sostituisce solo quell'asset (con --prova non scrive), uguale
     dice ALLINEATA; un nome privato in install.sh o un commit senza volta/install.sh fermano prima di gh; il
     giro dei tester non carica install.sh.
PB20 il binario di --pubblico (#6890, 1/12/2026): un host della tailnet o una casa (/Users/, /home/, C:\\Users\\)
     nel pacchetto fermano prima di gh e la riga dice quante volte; i nomi di una lettera degli esempi passano.
PB19 workflow (F8; runner di GitHub dall'11/12/2026): nessun job gira su un runner self-hosted, e i job col codice
     della pull request hanno la guardia che esclude i fork.
PB21 le firme fidate (#7233, 5/12/2026): un commit che aggiunge una chiave estranea a volta.allowed_signers, con
     un tag volta-mod-<N> firmato da quella chiave, si ferma prima di scrivere; la chiave vera non lo rifirma.
     Le firme fidate sono quelle della copia installata (VOLTA_FIRME), e senza quel file lo script si ferma.
PB22 ogni banco di volta/ (test_herdr.py, test-*.py, test-*.sh) ha un passo in volta.yml e sta nell'elenco
     "Banchi qui" di VOLTA.md (revisione del 5/12/2026: dirama, sync, prova e dev-guard non giravano in CI).
PB23 il binario dei tester (revisione del 5/12/2026): un host della tailnet o una casa nel pacchetto fermano
     anche il giro dei tester prima di ogni push.
PB24 (con gpg) verifica() ferma un tag con firma GPG e il marcatore SSH scritto nel messaggio: conta l'ultimo
     marcatore, quello che git verifica; un tag con la firma SSH fidata passa (12/12/2026).
PB25 il banco del mod conta solo ciò che prova (14/12/2026, #7506), con casi e veleni finti: un caso che qui
     non gira esce da tutti e due i numeri del riassunto, col motivo; --avvelena nomina tutti i veleni inerti e
     quelli senza testo, ed esce 1; un veleno vecchio su un file di Volta si vede anche se il caso è saltato.
PB26 quando la CI salta la prova dell'app (16/12/2026), su un repository git finto: serve-rust.sh dice false solo se
     cambiano il mod, i banchi o i documenti di Volta; dice true con un file Rust, con arturo/firme/ (lo legge
     src/update.rs), con un file tolto o spostato fuori dall'elenco, senza cambi e con un commit che non esiste.
PB27 insieme.py (16/12/2026), con comandi finti: i banchi girano davvero insieme; uno rosso fa rosso il giro col suo
     nome e la sua uscita; uno rosso solo la prima volta esce INSTABILE e non fa rosso; senza comandi esce 2. Le
     parti di test-volta-mod.py in volta.yml coprono tutti i casi.
"""
from __future__ import annotations

import contextlib
import importlib.util
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
from salti_windows import NIENTE_GPG, Salto, c_e_gpg, dichiara  # noqa: E402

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
            banco = Path(tmp) / pm.BANCO
            banco.parent.mkdir(parents=True)
            banco.write_text(corpo, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                codice = pm.lancia_banco(Path(tmp), sys.executable)
            if codice != atteso:
                return "banco finto %r dà %d invece di %d" % (corpo.strip(), codice, atteso)
    return ""


def pb07() -> str:
    git_vero, controlla_vero = pm.git, pm.controlla
    visto = {"sporco": "", "esito": ("", False), "file": None, "scritti": []}

    def git_finto(cwd, *args):
        if args[0] == "status":
            return visto["sporco"]
        if args[0] == "ls-files":
            return "arturo/mods/arturo/main.js\narturo/volta_mod.py"
        return ""

    def controlla_finto(file):
        visto["file"] = file
        return visto["esito"]

    scrivi_vero = Path.write_text
    Path.write_text = lambda self, *a, **k: (visto["scritti"].append(str(self)), scrivi_vero(self, *a, **k))[1]
    pm.git, pm.controlla = git_finto, controlla_finto
    try:
        visto["sporco"] = " M arturo/mods/arturo/main.js"
        try:
            pm.main(["--senza-banco"])
            return "con arturo/ non salvata lo script non si ferma"
        except SystemExit as e:
            if "modifiche non salvate" not in str(e.code):
                return "si ferma col motivo sbagliato: %r" % e.code
        visto["sporco"] = ""
        visto["esito"] = ("import mancante", True)
        try:
            pm.main(["--senza-banco"])
            return "con herdr-app check rosso lo script non si ferma"
        except SystemExit as e:
            if "boccia" not in str(e.code) or "import mancante" not in str(e.code):
                return "il rosso di herdr-app check dice il motivo sbagliato: %r" % e.code
        visto["esito"] = ("", False)
        uscita = io.StringIO()
        with contextlib.redirect_stdout(uscita):
            codice = pm.main(["--senza-banco"])
        if codice != 0 or "herdr-app check: verde" not in uscita.getvalue():
            return "col mod salvato e il controllo verde: %r, %r" % (codice, uscita.getvalue()[-200:])
        if visto["file"] != ["mods/arturo/main.js", "volta_mod.py"]:
            return "il controllo non riceve i file del mod: %r" % visto["file"]
        if "copiati" in uscita.getvalue() or "ORIGINE" in uscita.getvalue() or visto["scritti"]:
            return "lo script scrive ancora una copia: %r %r" % (uscita.getvalue()[-200:], visto["scritti"])
        sorgente = (QUI / "pubblica-mod.py").read_text(encoding="utf-8")
        for vietato in ("shared/volta", "ORIGINE", "copytree", "shutil.copy2", "arturo_predefinito", "igiene_copia"):
            if vietato in sorgente.split('"""', 2)[2]:
                return "pubblica-mod.py porta ancora il passo di copia in Arturo (%s)" % vietato
    finally:
        pm.git, pm.controlla = git_vero, controlla_vero
        Path.write_text = scrivi_vero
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
        # Le firme fidate (#7233): quelle della copia di Volta installata, fuori dal commit che si pubblica.
        fidate = tmp / "fidate"
        fidate.mkdir()
        (fidate / "volta.allowed_signers").write_text('banco namespaces="git" %s\n' % pubblica, encoding="utf-8")
        self.env["VOLTA_FIRME"] = str(fidate)
        for nome in ("installa.sh", "disinstalla.sh", "volta-beta"):
            self.scrivi("volta/beta/" + nome, "#!/bin/sh\necho %s uno\n" % nome, True)
        self.scrivi("volta/beta/GUIDA.md", "# Guida\n")
        self.scrivi("volta/beta/README.md", "Leggi [la guida](GUIDA.md).\n")
        self.scrivi("volta/install.sh", "#!/bin/sh\necho install uno\n", True)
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

    def build(self, versione: str, changelog: str = "## [0.1.16]\nnovità della versione\n", corpo: str = "") -> Path:
        cartella = self.canale / "app" / versione
        cartella.mkdir(parents=True)
        eseguibile = self.t / ("Volta-" + versione)
        eseguibile.write_text("#!/bin/sh\necho herdr-app %s\n%s" % (versione, corpo), encoding="utf-8")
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
        # volta_mod.py senza firma non gira: lo script lo carica solo da un tag firmato (9/12/2026, revisione)
        eseguito = Path(tmp) / "volta-mod-eseguito"
        vm = (b.src / "arturo/volta_mod.py").read_text(encoding="utf-8")
        b.scrivi("arturo/volta_mod.py", vm + "\nopen(%r, 'w').write('x')\n" % str(eseguito))
        b.salva("senza tag", tag=False)
        for come in ("senza tag", "tag leggero"):
            rc, riga = b.corri()
            if rc != (0 if come == "senza tag" else 1) or b.main_beta() != prima or b.tag_beta() != ["volta-mod-1"]:
                return "%s: uscita %d, %r" % (come, rc, riga)
            if eseguito.exists():
                return "%s: volta_mod.py del commit senza firma è stato eseguito" % come
            if come == "senza tag":
                if not riga.startswith("VOLTA BETA ALLINEATA"):
                    return "senza tag non resta la versione firmata: %r" % riga
                rc, riga = b.corri("--commit", "origin/volta")
                if rc != 1 or "dirama.py" not in riga or b.main_beta() != prima or eseguito.exists():
                    return "--commit su un commit senza tag: uscita %d, %r" % (rc, riga)
                b.tagga(firmato=False)
        g(b.src, "tag", "-d", "volta-mod-2")
        g(b.src, "push", "-q", "origin", ":refs/tags/volta-mod-2")
        # volta-mod-1 firmato, ripubblicato col numero 2: la firma è buona, il nome dentro no
        g(b.src, "update-ref", "refs/tags/volta-mod-2", g(b.src, "rev-parse", "refs/tags/volta-mod-1"))
        g(b.src, "push", "-q", "origin", "refs/tags/volta-mod-2")
        rc, riga = b.corri()
        if rc != 1 or "altro nome" not in riga or b.main_beta() != prima:
            return "tag ripubblicato: uscita %d, %r" % (rc, riga)
        g(b.src, "update-ref", "-d", "refs/tags/volta-mod-2")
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


def pb21() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        rc, riga = b.corri()
        if rc != 0 or b.tag_beta() != ["volta-mod-1"]:
            return "giro buono: uscita %d, %r" % (rc, riga)
        # chi può spingere su GitHub: la sua chiave nel commit e un tag firmato da lei
        estranea = Path(tmp) / "estranea"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "estranea", "-f", str(estranea)], check=True)
        pub = " ".join(estranea.with_name("estranea.pub").read_text(encoding="utf-8").split()[:2])
        b.scrivi("arturo/firme/volta.allowed_signers", b.mostra("arturo/firme/volta.allowed_signers") + '\nestranea namespaces="git" %s\n' % pub)
        b.scrivi("arturo/mods/arturo/main.js", "export default class { estraneo() {} }\n")
        b.salva("chiave nuova", tag=False)
        b.n += 1
        nome = "volta-mod-%d" % b.n
        g(b.src, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(estranea), "tag", "-s", "-m", nome, nome)
        g(b.src, "push", "-q", "origin", "refs/tags/" + nome)
        prima = b.main_beta()
        rc, riga = b.corri()
        if rc != 1 or b.main_beta() != prima or b.tag_beta() != ["volta-mod-1"] or "firma" not in riga:
            return "tag della chiave estranea: uscita %d, %r, tag %r" % (rc, riga, b.tag_beta())
        # senza l'elenco fidato: fermo, mai un ripiego sulle firme del commit
        rc, riga = b.corri(VOLTA_FIRME=str(Path(tmp) / "non-c-e"))
        if rc != 1 or "firme fidate" not in riga or b.tag_beta() != ["volta-mod-1"]:
            return "senza firme fidate: uscita %d, %r" % (rc, riga)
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


def pb17() -> str:
    # il repository pubblico di serie è quello che l'app legge di serie
    serie = "https://github.com/%s/releases/latest/download" % PB.PUBBLICO
    if PB.PUBBLICO != "stellakamikaze/volta" or '"%s"' % serie not in (QUI.parent / "src" / "update.rs").read_text(encoding="utf-8"):
        return "repository pubblico di serie %r diverso da VOLTA_RELEASES di src/update.rs" % PB.PUBBLICO
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        rc, riga = b.corri("--pubblico", "--prova", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO PROVA") or b.intatto() or b.tag_beta():
            return "--pubblico --prova: uscita %d, %r, %s" % (rc, riga, b.intatto())
        # una cartella arturo/ senza tag firmato non ferma: il repository pubblico riceve solo l'app
        b.scrivi("arturo/mods/arturo/main.js", "export default class { senza() {} }\n")
        b.salva("mod senza tag", tag=False)
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO OK"):
            return "--pubblico: uscita %d, %r" % (rc, riga)
        if b.intatto() != "gh ha scritto una release lo stesso" or b.tag_beta():
            return "--pubblico ha toccato main o i tag dei tester: %r %r" % (b.intatto(), b.tag_beta())
        creati = b.gh("create")
        if len(creati) != 1 or creati[0][creati[0].index("--repo") + 1] != "prova/volta" or "--target" in creati[0]:
            return "gh release create: %r" % creati
        r = b.release("v0.1.16.700")
        asset = sorted(p.name for p in r.iterdir() if not p.name.startswith("."))
        if asset != ["changelog.md", PB.PACCO, "install.sh", "latest.json"]:
            return "asset della release pubblica: %r" % asset
        m = json.loads((r / "latest.json").read_text())
        atteso = {"version": "0.1.16.700", "targets": {"macos-aarch64": {
            "url": "https://github.com/prova/volta/releases/download/v0.1.16.700/%s" % PB.PACCO,
            "sha256": hashlib.sha256((r / PB.PACCO).read_bytes()).hexdigest()}}}
        if m != atteso:
            return "latest.json della release pubblica: %r" % m
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO ALLINEATA") or len(b.gh("create")) != 1:
            return "secondo giro --pubblico: uscita %d, %r" % (rc, riga)
        # un nome privato nel changelog ferma anche --pubblico, prima di gh
        b.build("0.1.16.701", "## [0.1.16]\nlavoro per %s\n" % NOME_PRIVATO)
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 1 or not riga.startswith("VOLTA PUBBLICO ERRORE") or "nomi privati è rosso" not in riga or len(b.gh("create")) != 1:
            return "nome privato con --pubblico: uscita %d, %r" % (rc, riga)
    return ""


def pb18() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        # il giro dei tester non porta l'installatore pubblico
        rc, riga = b.corri()
        if rc != 0 or any(a[3].endswith("install.sh") for a in b.gh("upload")):
            return "giro dei tester: uscita %d, %r, upload %r" % (rc, riga, b.gh("upload"))
        if "install.sh" in os.listdir(str(b.release("v0.1.16.700"))):
            return "la release dei tester ha install.sh"
        # il gh finto non distingue i repository: la release pubblica usa una build nuova.
        # Il file su disco non salvato non esce: esce quello del commit.
        b.build("0.1.16.800")
        b.scrivi("volta/install.sh", "#!/bin/sh\necho dal disco\n", True)
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        r = b.release("v0.1.16.800")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO OK"):
            return "--pubblico: uscita %d, %r" % (rc, riga)
        if (r / "install.sh").read_text() != "#!/bin/sh\necho install uno\n":
            return "install.sh della release non è quello del commit: %r" % (r / "install.sh").read_text()[:60]
        # uguale: ALLINEATA, niente upload
        caricati = len(b.gh("upload"))
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO ALLINEATA") or len(b.gh("upload")) != caricati:
            return "install.sh uguale: uscita %d, %r" % (rc, riga)
        # cambiato nel commit: --prova non scrive, poi si sostituisce solo quell'asset
        b.scrivi("volta/install.sh", "#!/bin/sh\necho install due\n", True)
        b.salva("installatore nuovo", tag=False)
        prima = {f.name: f.read_bytes() for f in r.iterdir() if f.name != "install.sh"}
        rc, riga = b.corri("--pubblico", "--prova", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO PROVA") or len(b.gh("upload")) != caricati:
            return "install.sh cambiato con --prova: uscita %d, %r" % (rc, riga)
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO OK") or "install.sh nuovo" not in riga:
            return "install.sh cambiato: uscita %d, %r" % (rc, riga)
        if (r / "install.sh").read_text() != "#!/bin/sh\necho install due\n" or len(b.gh("create")) != 2:
            return "install.sh non sostituito, o release rifatta: %r" % (r / "install.sh").read_text()[:60]
        if {f.name: f.read_bytes() for f in r.iterdir() if f.name != "install.sh"} != prima:
            return "il cambio di install.sh ha toccato gli altri asset"
        # un nome privato in install.sh ferma prima di gh
        b.build("0.1.16.801")
        b.scrivi("volta/install.sh", "#!/bin/sh\necho %s\n" % NOME_PRIVATO, True)
        b.salva("installatore con un nome", tag=False)
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 1 or "nomi privati è rosso" not in riga or b.release("v0.1.16.801").exists():
            return "nome privato in install.sh: uscita %d, %r" % (rc, riga)
        # un commit senza volta/install.sh ferma prima di gh
        g(b.src, "rm", "-q", "volta/install.sh")
        b.salva("senza installatore", tag=False)
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 1 or "non ha volta/install.sh" not in riga or b.release("v0.1.16.801").exists():
            return "commit senza install.sh: uscita %d, %r" % (rc, riga)
    return ""


# (caso, testo giusto di pubblica-beta.py, testo rotto): il caso deve uscire rosso sulla copia rotta.
VELENI = [
    ("PB15", '        riferimento = ultimo_tag_firmato(repo)\n', '        riferimento = "origin/volta"\n'),
    ("PB15", "    if not dentro or dentro.group(1) != tag:\n", "    if False:\n"),
    ("PB24", 'cwd)[1].split("\\n") if r.startswith(INIZI_FIRMA)', 'cwd)[1].splitlines() if r.startswith(INIZI_FIRMA)'),
    ("PB24", '    if rc == 0 and (not inizi or inizi[-1] != "-----BEGIN SSH SIGNATURE-----"):',
     '    if rc == 0 and "-----BEGIN SSH SIGNATURE-----" not in corri(["git", "cat-file", "tag", tag], cwd)[1]:'),
    ("PB16", "    if mio in storia:\n", "    if False:\n"),
    ("PB16", "    if mio in storia:\n", "    if mio != attuale.strip():\n"),
    ("PB16", '"--no-renames", "--full-history", commit,', '"--no-renames", "--full-history", "-1", commit,'),
    ("PB16", "    script_aggiornato(repo, commit, tmp)\n", ""),
    ("PB16", "    if rc != 0:\n        raise Fermo(\"nel commit %s manca %s", "    if False:\n        raise Fermo(\"nel commit %s manca %s"),
    ("PB15", '    tag_mod_fonte = tag_della_fonte(repo, commit, estratto)\n', '    tag_mod_fonte = "volta-mod-1"\n'),
    ("PB15", '        tag_mod_fonte = tag_della_fonte(repo, commit, estratto)\n        vm = carica_mod(estratto)\n',
     '        vm = carica_mod(estratto)\n        tag_mod_fonte = tag_della_fonte(repo, commit, estratto)\n'),
    ("PB15", '        if albero(repo, tag) == cercato:\n', '        if True:\n'),
    ("PB21", '    if rc != 0 or corri(["git", "cat-file", "-t", "refs/tags/" + tag], cwd)[1].strip() != "tag":\n', '    if False:\n'),
    ("PB15", '    if esistenti and esistenti[-1][0] > n:\n', '    if False:\n'),
    ("PB15", '        if albero(clone, tag) != albero(clone, "HEAD"):\n', '        if False:\n'),
    ("PB15", '    if nuovo_tag and not chiave().is_file():\n', '    if False:\n'),
    ("PB15", '        rc, out = corri(["git", *accesso, "push", "-q", "origin", "refs/tags/" + tag_mod_fonte], clone)\n', '        rc, out = 0, ""\n'),
    ("PB08", '"volta-beta", "GUIDA.md", "README.md")', '"volta-beta", "README.md")'),
    ("PB08", '{"sha256": build["sha"]}}}', '{"sha256": build["sha"], "url": "https://canale.invalid/x"}}}'),
    ("PB08", 'bersaglio = ["--target", sha_main] if sha_main else []', 'bersaglio = ["--target", RAMO]'),
    ("PB17", "    if pubblico:\n        return pubblica_aperta(", "    if False:\n        return pubblica_aperta("),
    ("PB17", '{"url": url, "sha256": build["sha"]}', '{"sha256": build["sha"]}'),
    ("PB17", '"https://github.com/%s/releases/download/v%s/%s" % (nome_repo,', '"https://github.com/%s/releases/latest/download/v%s/%s" % (nome_repo,'),
    ("PB17", "    igiene(controllo, build[\"changelog\"])\n", ""),
    ("PB20", "\n    binario_pulito(build[\"pacco\"])\n", "\n"),
    ("PB23", "    if not c_e:\n        # Il pacchetto esce dalla rete anche verso i tester", "    if False:\n        # Il pacchetto esce dalla rete anche verso i tester"),
    ("PB20", 'rb"/Users/(?!Shared/)[', 'rb"/Users/(?!x)['),
    ("PB20", "if not membro.isfile():\n                    continue", "if True:\n                    continue"),
    ("PB17", "    if release_esiste(gh, nome_repo, tag):\n        if installa_pubblicato(", "    if False:\n        if installa_pubblicato("),
    ("PB17", "    if prova:\n        return \"PROVA: pubblicherei in %s la release", "    if False:\n        return \"PROVA: pubblicherei in %s la release"),
    ("PB17", "crea_release(gh, nome_repo, tag, None, build, manifest, installa, tmp)",
     'crea_release(gh, nome_repo, tag, "main", build, manifest, installa, tmp)'),
    ("PB17", "crea_release(gh, nome_repo, tag, None, build, manifest, installa, tmp)",
     "crea_release(gh, nome_repo, tag, None, build, manifest, None, tmp)"),
    ("PB18", "    f.write_bytes(r.stdout)\n", "    f.write_bytes((Path(repo) / INSTALLA_PUBBLICO).read_bytes())\n"),
    ("PB18", "        if installa_pubblicato(gh, nome_repo, tag, tmp, installa.name) == installa.read_bytes():\n",
     "        if True:\n"),
    ("PB18", "        if prova:\n            return \"PROVA: metterei", "        if False:\n            return \"PROVA: metterei"),
    ("PB18", "    installa = installa_del_commit(repo, commit, controllo)\n    igiene(",
     "    igiene(controllo, build[\"changelog\"])\n    installa = installa_del_commit(repo, commit, controllo)\n    ("),
    ("PB18", "    if rc != 0:\n        raise Fermo(\"il commit %s non ha %s: senza installatore",
     "    if False:\n        raise Fermo(\"il commit %s non ha %s: senza installatore"),
    ("PB18", "        shutil.copyfile(str(installa), str(asset / installa.name))\n        file.append(asset / installa.name)",
     "        shutil.copyfile(str(installa), str(asset / \"installa.sh\"))\n        file.append(asset / \"installa.sh\")"),
    ("PB17", 'nome_repo = os.environ.get("VOLTA_PUBBLICO_REPO") or PUBBLICO', 'nome_repo = os.environ.get("VOLTA_BETA_REPO") or PUBBLICO'),
    ("PB17", 'PUBBLICO = "stellakamikaze/volta"', 'PUBBLICO = "stellakamikaze/volta-beta"'),
    ("PB08", 'if not git(clone, "status", "--porcelain"):', 'if False:'),
    ("PB08", 'archivio, estratto = tmp / "fonte.tar", tmp / "estratto"',
     'archivio, estratto = tmp / "fonte.tar", tmp / "estratto"; git(repo, "add", "-A"); commit = git(repo, "stash", "create")'),
    ("PB09", 'if rc != 0:\n        raise Fermo("il controllo dei nomi privati', 'if False:\n        raise Fermo("il controllo dei nomi privati'),
    ("PB09", "if changelog:\n            appoggio.write_text", "if False:\n            appoggio.write_text"),
    ("PB09", "if not script.is_file():", "if False:"),
    ("PB10", "estranei = [r for r in righe if not nostro(r)]", "estranei = []"),
    ("PB10", "parti[0] == NOME and parti[1] == POSTA and ", ""),
    ("PB10", " and bool(OGGETTO.match(parti[2]))", ""),
    ("PB11", "    if not c_e:\n        manifest = {", "    if True:\n        manifest = {"),
    ("PB11", "installa_cambia = c_e and installa_pubblicato(gh, nome_repo, tag, tmp) != nuovo", "installa_cambia = False"),
    ("PB11", '        if vecchio.name == ".git":\n            continue\n', '        if vecchio.name in (".git", "arturo"):\n            continue\n'),
    ("PB12", "    if prova:\n        return \"PROVA: pubblicherei in %s: %s", "    if False:\n        return \"PROVA: pubblicherei in %s: %s"),
    ("PB12", "guasto = vm.pacco_buono(pacco, sha)", 'guasto = ""'),
    ("PB12", '    if rosso:\n        raise Fermo("herdr-app check', '    if False:\n        raise Fermo("herdr-app check'),
    ("PB12", 'raise Fermo("gh non dice', 'return False; raise Fermo("gh non dice'),
    ("PB12", 'riferimento = argv[argv.index("--commit") + 1]', 'riferimento = "origin/volta"'),
    ("PB12", "if not VERSIONE.fullmatch(versione) or not re.fullmatch", "if False and not re.fullmatch"),
]


def avvelena() -> int:
    global PB
    giusto = BETA_SCRIPT.read_text(encoding="utf-8")
    rossi = saltati = 0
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
                except Salto as e:
                    print("VELENO %s SALTATO: %s" % (caso, e))
                    saltati += 1
                    continue
                except Exception as e:  # noqa: BLE001
                    motivo = "eccezione %s: %s" % (type(e).__name__, e)
            if not motivo:
                print("VELENO %s NON ATTACCA: %r" % (caso, vecchio[:70]))
                return 1
            print("VELENO %s ROSSO: %s" % (caso, motivo[:120]))
            rossi += 1
    finally:
        PB = carica_beta(BETA_SCRIPT)
    print("VELENI_ROSSI=%d veleni=%d saltati=%d" % (rossi, len(VELENI), saltati))
    return 0


WORKFLOW = QUI.parent / ".github" / "workflows"
GUARDIA_FORK = "if: github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository"
# In volta.yml la guardia porta anche il giro a mano su Windows, che non lancia i banchi di Mac e Linux (#7029).
GUARDIA_VOLTA = "if: (" + GUARDIA_FORK[4:] + ") && inputs.sistema != 'windows'"


def job_dei_workflow(cartella: Path) -> dict:
    """{"file:job": testo del job} per ogni job dei workflow: i job sono le chiavi a due spazi sotto `jobs:`."""
    job = {}
    for wf in sorted(cartella.glob("*.yml")):
        dentro, nome, righe = False, None, []
        for riga in wf.read_text(encoding="utf-8").splitlines() + ["fine:"]:
            if riga and not riga.startswith(" "):
                if nome:
                    job["%s:%s" % (wf.name, nome)] = "\n".join(righe)
                nome, righe = None, []
                dentro = riga.rstrip() == "jobs:"
                continue
            if dentro and riga.startswith("  ") and not riga.startswith("   ") and riga.rstrip().endswith(":"):
                if nome:
                    job["%s:%s" % (wf.name, nome)] = "\n".join(righe)
                nome, righe = riga.strip()[:-1], []
            elif nome:
                righe.append(riga)
    return job


def pb20() -> str:
    """Il binario di --pubblico (#6890, 1/12/2026): un host della tailnet o una casa nel pacchetto fermano prima
    di gh, e la riga dice cosa e quante volte; un nome di una lettera (C:\\Users\\x) passa."""
    casi = (("/Users/qualcuno/.cargo/registry/src/a.rs\n/Users/qualcuno/.cargo/git/b.rs", "una casa /Users/ (2 volte)"),
            ("https://macchina.tail0000.ts.net/volta", "un host della tailnet (1 volte)"),
            ("/home/qualcuno/.cargo/registry/c.rs", "una casa /home/ (1 volte)"),
            ("C:\\Users\\qualcuno\\.cargo\\registry", "una casa C:\\Users\\ (1 volte)"))
    for corpo, atteso in casi:
        with tempfile.TemporaryDirectory() as tmp:
            b = Banco(Path(tmp))
            b.build("0.1.16.701", corpo=corpo)
            rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
            if rc != 1 or not riga.startswith("VOLTA PUBBLICO ERRORE") or atteso not in riga or b.gh("create"):
                return "binario con %r: uscita %d, %r" % (corpo[:30], rc, riga)
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        b.build("0.1.16.701", corpo="// git says C:/Users/x where Windows says C:\\Users\\x, /Users/Shared/y/ "
                                   "/home/linuxbrew/.linuxbrew/bin")
        rc, riga = b.corri("--pubblico", VOLTA_PUBBLICO_REPO="prova/volta")
        if rc != 0 or not riga.startswith("VOLTA PUBBLICO OK"):
            return "binario con nomi di esempio: uscita %d, %r" % (rc, riga)
    return ""


def pb23() -> str:
    """Il binario dei tester (revisione del 5/12/2026): il pacchetto va nella release dei tester, persone fuori
    dalla rete. Un nome privato nel binario ferma il giro prima di main, del tag e della release."""
    with tempfile.TemporaryDirectory() as tmp:
        b = Banco(Path(tmp))
        b.build("0.1.16.701", corpo="https://macchina.tail0000.ts.net/volta\n/Users/qualcuno/.cargo/registry/a.rs")
        rc, riga = b.corri()
        if rc != 1 or not riga.startswith("VOLTA BETA ERRORE") or "nomi privati" not in riga or b.intatto() or b.tag_beta():
            return "binario sporco ai tester: uscita %d, %r, %s, tag %r" % (rc, riga, b.intatto(), b.tag_beta())
        if "un host della tailnet (1 volte)" not in riga or "una casa /Users/ (1 volte)" not in riga:
            return "la riga non dice cosa ha trovato: %r" % riga
    return ""


# PB24: il gpg.program che mette nell'armatura della firma una riga Comment col marcatore SSH dopo un \x1c.
GPG_COMMENTO = r"""#!%s
import subprocess, sys
r = subprocess.run(["gpg"] + sys.argv[1:], stdin=sys.stdin.buffer, stdout=subprocess.PIPE)
inizio = b"-----BEGIN PGP SIGNATURE-----\n"
sys.stdout.buffer.write(r.stdout.replace(inizio, inizio + b"Comment: x\x1c-----BEGIN SSH SIGNATURE-----\n", 1))
sys.exit(r.returncode)
"""


def pb24() -> str:
    """verifica() guarda l'ultimo marcatore di firma, quello che git verifica (12/12/2026): un tag con firma GPG
    e il marcatore SSH scritto nel messaggio si ferma; un tag con la firma SSH di una chiave fidata passa."""
    if not c_e_gpg():
        raise Salto(NIENTE_GPG)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        repo = t / "repo"
        repo.mkdir()
        g(repo, "init", "-q", "-b", "volta")
        (repo / "x.txt").write_text("x\n", encoding="utf-8")
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "x")
        chiave = t / "chiave"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "banco", "-f", str(chiave)], check=True)
        firmatari = t / "volta.allowed_signers"
        pub = " ".join(chiave.with_name("chiave.pub").read_text(encoding="utf-8").split()[:2])
        firmatari.write_text('banco namespaces="git" %s\n' % pub, encoding="utf-8")
        g(repo, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(chiave), "tag", "-s", "-m", "volta-mod-1", "volta-mod-1")
        gnupg = t / "gnupg"
        gnupg.mkdir(mode=0o700)
        prima = os.environ.get("GNUPGHOME")
        os.environ["GNUPGHOME"] = str(gnupg)
        try:
            subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Banco <banco@example.invalid>", "ed25519",
                            "sign", "1d"], check=True, capture_output=True)
            messaggio = "volta-mod-2\n\n-----BEGIN SSH SIGNATURE-----\nfinta\n-----END SSH SIGNATURE-----\n"
            g(repo, "-c", "gpg.format=openpgp", "-c", "user.signingkey=banco@example.invalid", "tag", "-s", "-m", messaggio, "volta-mod-2")
            try:
                PB.verifica(repo, "volta-mod-1", firmatari)
            except PB.Fermo as e:
                return "il tag con la firma SSH fidata si ferma: %s" % e
            try:
                PB.verifica(repo, "volta-mod-2", firmatari)
            except PB.Fermo as e:
                if "non è SSH" not in str(e):
                    return "il tag GPG col marcatore SSH si ferma per un altro motivo: %s" % e
            else:
                return "il tag GPG col marcatore SSH nel messaggio passa"
            # una riga Comment dell'armatura "x\\x1c-----BEGIN SSH SIGNATURE-----": git divide le righe solo su \\n
            finto = t / "gpg-commento"
            finto.write_text(GPG_COMMENTO % sys.executable, encoding="utf-8")
            finto.chmod(0o755)
            g(repo, "-c", "gpg.format=openpgp", "-c", "gpg.program=" + str(finto), "-c", "user.signingkey=banco@example.invalid",
              "tag", "-s", "-m", "volta-mod-3", "volta-mod-3")
            try:
                PB.verifica(repo, "volta-mod-3", firmatari)
            except PB.Fermo as e:
                if "non è SSH" not in str(e):
                    return "il tag GPG col Comment \\x1c si ferma per un altro motivo: %s" % e
                return ""
            return "il tag GPG col marcatore SSH dopo un \\x1c in una riga Comment passa"
        finally:
            if prima is None:
                os.environ.pop("GNUPGHOME", None)
            else:
                os.environ["GNUPGHOME"] = prima


def pb19(cartella: Path = WORKFLOW) -> str:
    """Nessun workflow nomina un runner self-hosted (11/12/2026): il repository è pubblico, e una PR farebbe
    girare il suo codice su una macchina con le chiavi. Ogni job col codice della PR tiene la guardia sui fork."""
    job = job_dei_workflow(cartella)
    if len(job) < 3:
        return "letti %d job in %s: il lettore dei job non funziona" % (len(job), cartella)
    privati = [w.name for w in sorted(cartella.glob("*.yml"))
               if any("self-hosted" in r.split("#", 1)[0] for r in w.read_text(encoding="utf-8").splitlines())]
    if privati:
        return "workflow su un runner self-hosted: %s" % ", ".join(privati)
    for nome, guardia, quante in (("ci.yml", GUARDIA_FORK, 2), ("volta.yml", GUARDIA_VOLTA, 1)):
        trovate = (cartella / nome).read_text(encoding="utf-8").count("    " + guardia + "\n")
        if trovate != quante:
            return "guardia contro i fork in %s: %d, attese %d" % (nome, trovate, quante)
    # platform-tests non ha la guardia scritta: la eredita da cosa-cambia, che su un fork si salta.
    if "    needs: cosa-cambia\n    if: needs.cosa-cambia.outputs.rust == 'true'" not in job.get("ci.yml:platform-tests", ""):
        return "platform-tests di ci.yml non dipende da cosa-cambia: su un fork partirebbe"
    return ""


def pb26(script: Path = QUI / "serve-rust.sh") -> str:
    """serve-rust.sh salta la prova dell'app solo per i file che il codice Rust non legge."""
    if os.name == "nt":
        raise Salto("serve-rust.sh gira sul runner Linux della CI")
    with tempfile.TemporaryDirectory(prefix="pb26-") as tmp:
        repo = Path(tmp)

        def git_finto(*a: str) -> str:
            r = subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", "-c", "commit.gpgsign=false", *a],
                               cwd=tmp, capture_output=True, text=True, check=True)
            return r.stdout.strip()

        def dice(base: str, testa: str) -> str:
            return subprocess.run(["bash", str(script), base, testa], cwd=tmp, capture_output=True, text=True).stdout.strip()

        git_finto("init", "-q")
        for nome in ("src/a.rs", "arturo/mods/arturo/a.js", "arturo/firme/volta-app.requisito"):
            (repo / nome).parent.mkdir(parents=True, exist_ok=True)
            (repo / nome).write_text("uno due tre quattro cinque\n", encoding="utf-8")
        git_finto("add", "-A")
        git_finto("commit", "-qm", "base")
        base = git_finto("rev-parse", "HEAD")
        mod = ["arturo/mods/arturo/a.js", "arturo/volta_mod.py", "volta/test_herdr.py", "VOLTA.md", ".github/workflows/volta.yml"]
        for file, atteso in ((mod, "false"), (mod + ["src/a.rs"], "true"), (["arturo/firme/volta-app.requisito"], "true"),
                             (["defaults/keys.json"], "true"), ([".github/workflows/ci.yml"], "true"), (["Cargo.lock"], "true")):
            git_finto("checkout", "-q", "--detach", base)
            for nome in file:
                (repo / nome).parent.mkdir(parents=True, exist_ok=True)
                (repo / nome).write_text("cambiato\n", encoding="utf-8")
            git_finto("add", "-A")
            git_finto("commit", "-qm", "cambio")
            if dice(base, "HEAD") != "rust=" + atteso:
                return "con %s serve-rust.sh dice %r, atteso rust=%s" % (file, dice(base, "HEAD"), atteso)
        git_finto("checkout", "-q", "--detach", base)
        (repo / "volta").mkdir(exist_ok=True)
        git_finto("mv", "src/a.rs", "volta/a.rs")
        git_finto("commit", "-qm", "sposta")
        if dice(base, "HEAD") != "rust=true":
            return "un file Rust spostato dentro volta/ salta la prova dell'app"
        if dice(base, base) != "rust=true" or dice("0" * 40, "HEAD") != "rust=true":
            return "senza cambi, o con un commit che non esiste, la prova dell'app si salta"
    return ""


def pb22(cartella: Path = WORKFLOW, volta_md: Path = QUI.parent / "VOLTA.md") -> str:
    """Ogni banco di volta/ ha un passo in volta.yml e sta nell'elenco dei banchi di VOLTA.md."""
    banchi = sorted(f.name for f in QUI.iterdir()
                    if f.name == "test_herdr.py" or (f.name.startswith("test-") and f.suffix in (".py", ".sh")))
    if len(banchi) < 2:
        return "nessun banco letto in %s" % QUI
    passi = "\n".join(r for r in (cartella / "volta.yml").read_text(encoding="utf-8").splitlines()
                      if not r.strip().startswith("#"))
    md = volta_md.read_text(encoding="utf-8")
    elenco = md.split("\n- Banchi qui:", 1)[1].split("\n- ", 1)[0] if "\n- Banchi qui:" in md else ""
    fuori = ["%s (volta.yml)" % b for b in banchi if "volta/" + b not in passi]
    fuori += ["%s (VOLTA.md)" % b for b in banchi if "volta/" + b not in elenco]
    return "banchi che la CI o l'elenco non lanciano: %s" % ", ".join(fuori) if fuori else ""


# Veleni di PB19: (file, testo da rompere, testo rotto), applicati a una copia dei workflow.
VELENI_WORKFLOW = [
    ("volta.yml", "    " + GUARDIA_VOLTA + "\n", ""),
    ("ci.yml", "da sola (F8).\n    " + GUARDIA_FORK + "\n", "da sola (F8).\n"),
    ("ci.yml", "da sola (F8).\n    " + GUARDIA_FORK, "da sola (F8).\n    if: github.event_name != 'pull_request'"),
    ("ci.yml", "    needs: cosa-cambia\n", ""),
    ("ci.yml", "runner: macos-15 }", "runner: [self-hosted, volta] }"),
    ("volta.yml", "runner: macos-15, gruppo", "runner: [self-hosted, volta], gruppo"),
    ("ci.yml", "  nomi-privati:\n    " + GUARDIA_FORK + "\n", "  nomi-privati:\n"),
]


def avvelena_workflow() -> int:
    for nome, vecchio, rotto in VELENI_WORKFLOW:
        testo = (WORKFLOW / nome).read_text(encoding="utf-8")
        if testo.count(vecchio) != 1:
            print("VELENO PB19 SENZA TESTO in %s: %r" % (nome, vecchio[:70]))
            return 1
        with tempfile.TemporaryDirectory(prefix="veleno-workflow-") as tmp:
            for wf in WORKFLOW.glob("*.yml"):
                (Path(tmp) / wf.name).write_text(wf.read_text(encoding="utf-8"), encoding="utf-8")
            (Path(tmp) / nome).write_text(testo.replace(vecchio, rotto), encoding="utf-8")
            motivo = pb19(Path(tmp))
        if not motivo:
            print("VELENO PB19 NON ATTACCA in %s: %r" % (nome, vecchio[:70]))
            return 1
        print("VELENO PB19 ROSSO: %s" % motivo[:120])
    return 0


def pb25(banco: Path = QUI / "test_herdr.py") -> str:
    """Il giro e i veleni di test_herdr.py su quattro casi finti, senza pwsh nel PATH (HZ38 non gira)."""
    s = importlib.util.spec_from_file_location("banco_herdr", banco)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    rel = "shared/volta/prova.txt"

    def vede(repo: Path, casa: Path):
        return None if "uno" in (repo / rel).read_text(encoding="utf-8") else "uno non c'è"

    def cieco(repo: Path, casa: Path):
        return None

    m.PROVE = {"HZ01": vede, "HZ02": cieco, "HZ03": cieco, "HZ38": cieco}
    m.CASI, m.ALTRI_ARTURO = tuple(m.PROVE), set()
    m.VELENI = [("HZ01", rel, "sparito", "x"), ("HZ02", rel, "due", "x"), ("HZ03", rel, "tre", "x"),
                ("HZ38", rel, "quattro", "x"), ("HZ01", rel, "uno", "x")]
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        (repo / rel).parent.mkdir(parents=True)
        (repo / rel).write_text("uno due tre quattro\n", encoding="utf-8")
        vuota = Path(tmp) / "vuota"
        vuota.mkdir()
        uscita = io.StringIO()
        with path(str(vuota)), contextlib.redirect_stdout(uscita):
            rossi = m.prova(repo)
            riga = m.riassunto(rossi)
            esito = m.avvelena(repo)
        out = uscita.getvalue()
        if rossi or not riga.startswith("herdr: 3/3 casi verdi, 1 saltati: ") or "PowerShell" not in riga or "(HZ38)" not in riga:
            return "un caso che non gira resta fra i verdi, o il riassunto non dice perché: %r %s" % (riga, rossi)
        if pm.esito_banco(0, riga + "\n", "")[0] != 0:
            return "pubblica-mod.py non legge come verde il riassunto coi saltati: %r" % riga
        if esito != 1 or "VELENO HZ02 NON ATTACCA" not in out or "VELENO HZ03 NON ATTACCA" not in out or "buchi=3" not in out:
            return "--avvelena non nomina tutti i veleni inerti, o esce %s: %s" % (esito, out[-400:])
        if "'sparito' c'è 0 volte" not in out or "VELENO HZ01 ROSSO" not in out:
            return "--avvelena si ferma a un veleno senza testo, o non lo dice: %s" % out[-400:]
        m.ALTRI_ARTURO = {"HZ03"}
        m.VELENI = [("HZ03", rel, "sparito", "x"), ("HZ03", "bin/arturo", "x", "y")]
        vecchi = m.veleni_senza_testo(repo)
        if len(vecchi) != 1 or "sparito" not in vecchi[0]:
            return "un veleno vecchio di un caso saltato non si vede, o si chiede un file di Arturo: %s" % vecchi
        m.PROVE, m.ALTRI_ARTURO = {"HZ08": lambda repo, casa: "girato"}, {"HZ08"}
        if m.prova(repo):
            return "un caso che chiede file di Arturo gira lo stesso perché sta in IN_PARTE"
    return ""


# Veleni di PB25: (testo di test_herdr.py da rompere, testo rotto), su una copia del banco.
VELENI_BANCO = [
    ("motivo = CHIEDE_ARTURO if codice in salta else non_gira_qui(codice)", "motivo = CHIEDE_ARTURO if codice in salta else None"),
    ("if motivo and (codice in salta or codice not in IN_PARTE):", "if motivo and codice not in IN_PARTE:"),
    ("    girati = len(CASI) - len(SALTATI)\n", "    girati = len(CASI)\n"),
    ("rossi {codici}\")\n                buchi += 1\n                continue\n", "rossi {codici}\")\n                return 1\n"),
    ("    return 1 if buchi else 0\n", "    return 0\n"),
    ('        if caso in fuori and not rel.startswith("shared/volta"):', "        if caso in fuori:"),
]


def pb27(script: Path = QUI / "insieme.py", workflow: Path = WORKFLOW) -> str:
    """insieme.py lancia i banchi insieme e non perde un rosso; la CI lancia tutte le parti di test-volta-mod.py."""
    with tempfile.TemporaryDirectory(prefix="pb27-") as tmp:
        t = Path(tmp)
        # Ognuno dei due aspetta il segno dell'altro: in fila il primo non finisce mai e cade.
        (t / "coppia.py").write_text(
            "import pathlib, sys, time\nq = pathlib.Path(__file__).parent\n(q / sys.argv[1]).touch()\nfine = time.time() + 20\n"
            "while not (q / sys.argv[2]).exists():\n    time.sleep(0.05)\n    if time.time() > fine: sys.exit(1)\n", encoding="utf-8")
        (t / "rosso.py").write_text("print('il motivo del rosso')\nraise SystemExit(3)\n", encoding="utf-8")
        (t / "ballerino.py").write_text(
            "import pathlib, sys\nf = pathlib.Path(__file__).parent / 'gia'\nif f.exists(): sys.exit(0)\nf.touch(); sys.exit(1)\n", encoding="utf-8")

        def giro(*comandi, lavori="2"):
            r = subprocess.run([sys.executable, str(script), "--lavori", lavori], input="".join(
                "python3 '%s' %s\n" % ((t / c.split()[0]).as_posix(), " ".join(c.split()[1:])) for c in comandi) + "\n# una nota\n",
                capture_output=True, text=True, encoding="utf-8", timeout=90)
            return r.returncode, r.stdout + r.stderr
        rc, out = giro("coppia.py a b", "coppia.py b a")
        if rc != 0 or "INSTABILE" in out or "insieme: 2/2 banchi verdi" not in out:
            return "due banchi non girano insieme: rc %s, %s" % (rc, out[-300:])
        rc, out = giro("rosso.py", "coppia.py a b")
        if rc != 1 or "il motivo del rosso" not in out or "\nROSSO python3" not in out or "insieme: 1/2 banchi verdi" not in out:
            return "un banco rosso non fa rosso il giro col suo motivo: rc %s, %s" % (rc, out[-300:])
        rc, out = giro("ballerino.py")
        if rc != 0 or "INSTABILE" not in out:
            return "un rosso che da solo passa non esce INSTABILE: rc %s, %s" % (rc, out[-300:])
        if giro()[0] != 2:
            return "senza comandi il giro non esce 2"
    parti = re.findall(r"^ *python3 volta/test-volta-mod\.py(?: --parte (\d+)/(\d+))?$", (workflow / "volta.yml").read_text(encoding="utf-8"), re.M)
    if parti != [("", "")] and (not parti or sorted(parti) != sorted((str(i + 1), str(len(parti))) for i in range(len(parti)))):
        return "volta.yml non lancia tutte le parti di test-volta-mod.py: %s" % parti
    return ""


# Veleni di PB27: (testo di insieme.py da rompere, testo rotto).
VELENI_INSIEME = [
    ("with ThreadPoolExecutor(quanti) as pool:", "with ThreadPoolExecutor(1) as pool:"),
    ("            fermi.append(riga)\n", "            pass\n"),
    ("    for riga in rossi:\n", "    fermi = list(rossi)\n    for riga in []:\n"),
    ("        return 2\n", "        return 0\n"),
]


# Veleni di PB26: (testo di serve-rust.sh da rompere, testo rotto).
VELENI_SERVE_RUST = [
    ("arturo/(mods|layouts|themes)/", "arturo/"),
    (" --no-renames", ""),
]


def avvelena_serve_rust() -> int:
    testo = (QUI / "serve-rust.sh").read_text(encoding="utf-8")
    for vecchio, rotto in VELENI_SERVE_RUST:
        with tempfile.TemporaryDirectory(prefix="veleno-serve-rust-") as tmp:
            copia = Path(tmp) / "serve-rust.sh"
            copia.write_text(testo.replace(vecchio, rotto), encoding="utf-8")
            motivo = pb26(copia) if testo.count(vecchio) == 1 else ""
        if not motivo:
            print("VELENO PB26 NON ATTACCA: %r" % vecchio[:70])
            return 1
        print("VELENO PB26 ROSSO: %s" % motivo[:120])
    return 0


def avvelena_insieme() -> int:
    testo = (QUI / "insieme.py").read_text(encoding="utf-8")
    for vecchio, rotto in VELENI_INSIEME:
        with tempfile.TemporaryDirectory(prefix="veleno-insieme-") as tmp:
            copia = Path(tmp) / "insieme.py"
            copia.write_text(testo.replace(vecchio, rotto), encoding="utf-8")
            motivo = pb27(copia) if testo.count(vecchio) == 1 else ""
        if not motivo:
            print("VELENO PB27 NON ATTACCA: %r" % vecchio[:70])
            return 1
        print("VELENO PB27 ROSSO: %s" % motivo[:120].replace("\n", " "))
    return 0


def avvelena_banco() -> int:
    testo = (QUI / "test_herdr.py").read_text(encoding="utf-8")
    for vecchio, rotto in VELENI_BANCO:
        if testo.count(vecchio) != 1:
            print("VELENO PB25 SENZA TESTO: %r" % vecchio[:70])
            return 1
        with tempfile.TemporaryDirectory(prefix="veleno-banco-") as tmp:
            copia = Path(tmp) / "test_herdr.py"
            copia.write_text(testo.replace(vecchio, rotto), encoding="utf-8")
            motivo = pb25(copia)
        if not motivo:
            print("VELENO PB25 NON ATTACCA: %r" % vecchio[:70])
            return 1
        print("VELENO PB25 ROSSO: %s" % motivo[:120])
    return 0


CASI = {"PB01": pb01, "PB02": pb02, "PB03": pb03, "PB04": pb04, "PB05": pb05, "PB06": pb06, "PB07": pb07,
        "PB08": pb08, "PB09": pb09, "PB10": pb10, "PB11": pb11, "PB12": pb12,
        "PB15": pb15, "PB16": pb16, "PB17": pb17, "PB18": pb18, "PB19": pb19, "PB20": pb20, "PB21": pb21,
        "PB22": pb22, "PB23": pb23, "PB24": pb24, "PB25": pb25, "PB26": pb26, "PB27": pb27}


def main() -> int:
    if os.name == "nt":  # pubblica-mod.py e pubblica-beta.py preparano il rilascio, che parte da un Mac
        dichiara("pubblica", "gli script di pubblicazione girano solo sui Mac")
        return 0
    if "--avvelena" in sys.argv:
        return avvelena() or avvelena_workflow() or avvelena_serve_rust() or avvelena_insieme() or avvelena_banco()
    rossi = ["%s veleno senza testo: %r" % (v[0], v[1][:60]) for v in VELENI
             if BETA_SCRIPT.read_text(encoding="utf-8").count(v[1]) != 1]
    saltati = {}
    for nome, caso in CASI.items():
        try:
            motivo = caso()
        except Salto as e:
            saltati[nome] = str(e)
            continue
        except Exception as e:  # noqa: BLE001
            motivo = "eccezione %s: %s" % (type(e).__name__, e)
        if motivo:
            rossi.append("%s %s" % (nome, motivo))
    for r in rossi:
        print("ROSSO", r)
    for nome, motivo in saltati.items():
        print("SALTATO", nome, motivo)
    girati = len(CASI) - len(saltati)
    print("pubblica: %d/%d casi verdi%s" % (girati - len(rossi), girati, ", %d saltati: %s" % (len(saltati), ", ".join(saltati)) if saltati else ""))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
