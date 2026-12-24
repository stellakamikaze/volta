#!/usr/bin/env python3
"""Banco dell'installatore pubblico (volta/install.sh): casa finta, programmi finti, canale file://, niente rete.

  python3 volta/test-volta-install.py              VI01-VI16 sugli script veri (fuori dal Mac solo VI09)
  python3 volta/test-volta-install.py --avvelena   ogni veleno rompe una copia dello script: il suo caso deve uscire rosso

VI01 sistema: su un Mac Intel si ferma subito con la sua frase, e nella casa non nasce niente
VI02 prerequisiti: gli strumenti di Apple, python3 e Claude Code che mancano escono tutti insieme, ognuno col
     suo rimedio, e nella casa non nasce niente; gh e un account GitHub non servono
VI03 installazione pulita: il mod del tag volta-mod-<N> più alto, Volta.app in ~/Applications dopo sha256,
     firma col requisito di Volta e senza quarantena; arturo.json con le voci prudenti, `chi` e la sorgente
     del mod, senza app_canale né app_specchio; controllo orario; core; i progetti in ~/Progetti; una apertura
VI04 rilancio: l'app e le scelte della persona restano, l'app non si riscarica, il core non si reinstalla
VI05 sha256 sbagliato: si ferma, e Volta.app non nasce
VI06 firma sbagliata: si ferma, e Volta.app non nasce
VI07 Arturo: senza, una riga dice cosa aggiunge e come si installa; con Arturo la riga non c'è
VI08 lingua: con LANG inglese, o LC_ALL inglese sopra un LANG italiano, i messaggi sono in inglese
VI09 Windows (volta/installa-windows.ps1): lancia scripts/test-install-windows.ps1 prima di Install-HerdrAppFiles.
     Su Windows il banco della sostituzione passa, e con un banco rosso l'installatore si ferma senza toccare
     l'app (repository finto, build saltata, Install-HerdrAppFiles finto). Nessuna CI ha un runner Windows.
VI11 (con gpg) un tag firmato GPG col marcatore SSH scritto nel messaggio si ferma: conta l'ultimo marcatore,
     quello che git verifica, e nella casa non nasce niente (12/12/2026)
VI12 un tag firmato vecchio ripubblicato con un numero alto si ferma prima di eseguire gli script del clone:
     il nome scritto dentro il tag deve essere quello del ref (12/12/2026)
VI13 rilancio con un'app che boccia il mod nuovo: esce 1 col motivo, e mod, VERSIONE, layout e temi di prima
     restano; un controllo che non parte una volta sola non ferma la prima installazione (12/12/2026)
VI14 un arturo.json con una virgola di troppo: si ferma con la riga, non scarica l'app, il file resta e una copia
     va accanto; corretto il file, il rilancio tiene le scelte della persona (12/12/2026)
VI15 la causa vera: sorgente irraggiungibile, nessun tag, latest.json e pacchetto che non si scaricano, pacchetto
     che non si scompatta, firme e app che non si copiano, controllo orario che macOS non carica (12/12/2026)
VI16 si scarica solo da https o da file://: un canale http, un pacchetto http e un indirizzo che comincia con un
     trattino si fermano, e nella casa non nasce l'app (24/12/2026)
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import NIENTE_GPG, Salto, dichiara  # noqa: E402

RADICE = Path(__file__).resolve().parents[1]
CASI = ["VI01", "VI02", "VI03", "VI04", "VI05", "VI06", "VI07", "VI08", "VI09", "VI10", "VI11", "VI12", "VI13", "VI14", "VI15", "VI16"]
REQUISITO = '-R=identifier "org.stellakamikaze.volta-celeste" and certificate leaf = H"cb7b0dbe5ae84b0ed9bb6532ea1ef3a82402eaba"'
PACCO = "herdr-app-macos-aarch64.tar.gz"

VOLTA_FINTA = """#!/bin/sh
printf '%s\\n' "$*" >> "$HOME/volta-chiamate.log"
case "${1:-}" in
  --version) echo "herdr-app VERSIONE" ;;
  status) exit 1 ;;
  check)
    if [ -f "$VI_DATI/check-muto" ]; then
      rm "$VI_DATI/check-muto"; echo "herdr-app: isolated checker failed: checker job did not connect within 10 seconds" >&2; exit 1
    fi
    [ ! -f "$VI_DATI/check-rosso" ] || { echo "main.js: layoutOptions is not exported" >&2; exit 1; } ;;
esac
exit 0
"""

FINTI = {
    "codesign": """#!/bin/sh
printf '%s\\n' "$*" >> "$VI_DATI/codesign.log"
[ ! -f "$VI_DATI/firma-rifiutata" ] || { echo "test-requirement: code failed to satisfy specified code requirement(s)" >&2; exit 3; }
exit 0
""",
    "xattr": "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$VI_DATI/xattr.log\"\n",
    "open": "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$VI_DATI/open.log\"\n",
    "launchctl": "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$VI_DATI/launchctl.log\"\n",
    "claude": "#!/bin/sh\nexit 0\n",
    # tar, cp e mv veri, finché il banco non chiede il disco pieno
    **{n: "#!/bin/sh\nif [ -f \"$VI_DATI/pieno-%s\" ]; then\n  case \"$*\" in %s) echo '%s: No space left on device' >&2; exit 1 ;; esac\nfi\nexec %s \"$@\"\n" % (n, c, n, v)
       for n, c, v in (("tar", "-xzf*", "/usr/bin/tar"), ("cp", "*allowed_signers*/firme/", "/bin/cp"), ("mv", "*/Volta.app*Volta.app", "/bin/mv"))},
    "xcode-select": "#!/bin/sh\n[ ! -f \"$VI_DATI/senza-strumenti\" ] || exit 2\necho /Library/Developer/CommandLineTools\n",
}
# l'installer del core che il canale finto serve: lascia hc in ~/.local/bin e una riga nel registro
CORE = """echo installato >> "$VI_DATI/core.log"
mkdir -p "$HOME/.local/bin"
printf '#!/bin/sh\\nexit 0\\n' > "$HOME/.local/bin/hc"
chmod +x "$HOME/.local/bin/hc"
"""


def g(cwd: Path, *args: str) -> str:
    r = subprocess.run(["/usr/bin/git", "-c", "user.name=banco", "-c", "user.email=banco@example.invalid", *args],
                       cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, "git %s: %s" % (" ".join(args), r.stderr)
    return r.stdout.strip()


class Banco:
    """Una casa finta con Claude Code, il repository pubblico in una cartella git con tag firmati da una chiave
    di prova, e il canale dell'app in una cartella file://. `script` è l'install.sh da provare."""

    def __init__(self, t: Path, script: Path):
        self.t, self.script = t, script
        self.casa, self.dati, self.finti, self.repo = t / "casa", t / "dati", t / "finti", t / "repo"
        self.canale, self.core = t / "canale", t / "herdr"
        for d in (self.casa, self.dati, self.finti, self.canale / "app", self.core / "core"):
            d.mkdir(parents=True)
        for nome, testo in FINTI.items():
            self.finto(nome, testo)
        self.finto("python3", '#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
        (self.core / "core" / "install.sh").write_text(CORE, encoding="utf-8")
        shutil.copytree(RADICE / "arturo", self.repo / "arturo",
                        ignore=shutil.ignore_patterns("__pycache__", "node_modules", "cache", ".git"))
        # il mod arriva solo da un tag volta-mod-<N> firmato (#6244): una chiave di prova fatta al volo, in elenco
        self.chiave = self.dati / "chiave-prova"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "banco", "-f", str(self.chiave)], check=True)
        pubblica = " ".join(self.chiave.with_name("chiave-prova.pub").read_text(encoding="utf-8").split()[:2])
        (self.repo / "arturo" / "firme" / "volta.allowed_signers").write_text('banco namespaces="git" %s\n' % pubblica, encoding="utf-8")
        (self.repo / "LEGGIMI.md").write_text("radice del repository\n", encoding="utf-8")
        self.n = 0
        g(self.repo, "init", "-q", "-b", "volta")
        self.salva("prima versione")
        (self.repo / "arturo" / "mods" / "arturo" / "segno.txt").write_text("seconda\n", encoding="utf-8")
        self.salva("seconda versione")
        self.release("0.9.1")
        self.env = {
            "HOME": str(self.casa), "PATH": "%s:/usr/bin:/bin:/usr/sbin:/sbin" % self.finti, "VI_DATI": str(self.dati),
            "USER": "Prova.Persona", "LOGNAME": "Prova.Persona", "LANG": "it_IT.UTF-8", "TMPDIR": str(t),
            "VOLTA_INSTALLA_SORGENTE": self.repo.as_uri(), "VOLTA_RELEASES_URL": self.canale.as_uri(),
            "VOLTA_AGENTE_PROVA": str(self.dati / "agenti"), "HERDR_RELEASES_URL": self.core.as_uri(),
            "VOLTA_INSTALLA_SISTEMA": "mac-arm",
            # le chiavi del banco al posto di FIRMATARI_VOLTA scritte in install.sh (VI10)
            "VOLTA_INSTALLA_FIRMATARI": str(self.repo / "arturo" / "firme" / "volta.allowed_signers"),
        }

    def finto(self, nome: str, testo: str) -> None:
        f = self.finti / nome
        f.write_text(testo, encoding="utf-8")
        f.chmod(0o755)

    def salva(self, messaggio: str) -> None:
        g(self.repo, "add", "-A")
        g(self.repo, "commit", "-q", "-m", messaggio)
        self.n += 1
        g(self.repo, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(self.chiave), "tag", "-s", "-m",
          "volta-mod-%d" % self.n, "volta-mod-%d" % self.n)

    def release(self, versione: str, sha_rotto: bool = False) -> None:
        """Il canale: pacchetto con Volta.app finta e app/latest.json con versione, indirizzo e sha256."""
        dove = self.canale / "app" / versione
        dove.mkdir(parents=True, exist_ok=True)
        testo = VOLTA_FINTA.replace("VERSIONE", versione).encode("utf-8")
        with tarfile.open(dove / PACCO, "w:gz") as tar:
            info = tarfile.TarInfo("Volta.app/Contents/MacOS/Volta")
            info.size, info.mode = len(testo), 0o755
            tar.addfile(info, io.BytesIO(testo))
        sha = "0" * 64 if sha_rotto else hashlib.sha256((dove / PACCO).read_bytes()).hexdigest()
        (self.canale / "app" / "latest.json").write_text(json.dumps(
            {"version": versione, "targets": {"macos-aarch64": {"url": (dove / PACCO).as_uri(), "sha256": sha}}}), encoding="utf-8")

    def arturo(self) -> None:
        """Arturo come plugin: il file che il plugin riscrive a ogni sessione."""
        plugin = self.casa / "arturo-plugin"
        (plugin / "bin").mkdir(parents=True, exist_ok=True)
        (plugin / "bin" / "arturo").write_text("print('arturo finto')\n", encoding="utf-8")
        f = self.casa / ".claude" / "arturo" / "radice"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(str(plugin) + "\n", encoding="utf-8")

    def installa(self, **env: str) -> tuple[int, str]:
        r = subprocess.run(["/bin/sh", str(self.script)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=300, env=dict(self.env, VOLTA_INSTALLA_NON_APRIRE="0", **env), cwd=self.t)
        return r.returncode, (r.stdout or "") + (r.stderr or "")

    def registro(self, nome: str) -> list:
        f = self.dati / (nome + ".log")
        return f.read_text(encoding="utf-8").splitlines() if f.is_file() else []

    def config(self) -> dict:
        f = self.app_home / "arturo.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}

    @property
    def app_home(self) -> Path:
        return self.casa / ".config" / "herdr-app"

    @property
    def app(self) -> Path:
        return self.casa / "Applications" / "Volta.app"

    def niente(self) -> str | None:
        """Il motivo, se l'installatore ha lasciato qualcosa nella casa."""
        for p in (self.app_home, self.app, self.casa / ".cache" / "volta", self.casa / "Progetti",
                  self.dati / "agenti", self.casa / "Applications" / "Volta.app.installa.noindex"):
            if p.exists() or p.is_symlink():
                return "nella casa è rimasto %s" % p.relative_to(self.t)
        return None


CARTELLE: list = []  # le cartelle temporanee del caso in corso: le toglie pulisci()


def temporanea(prefisso: str) -> Path:
    CARTELLE.append(Path(tempfile.mkdtemp(prefix=prefisso)))
    return CARTELLE[-1]


def pulisci() -> None:
    """Ogni casa finta pesa circa 14 MB, e lasciarle riempie il disco (#7590)."""
    while CARTELLE:
        t = CARTELLE.pop()
        shutil.rmtree(t, ignore_errors=True)
        if t.exists():
            print("volta-install: non riesco a togliere la cartella temporanea %s" % t)


def nuovo(script: Path) -> Banco:
    return Banco(temporanea("banco-install-"), script)


def vi01(script: Path) -> str | None:
    b = nuovo(script)
    rc, out = b.installa(VOLTA_INSTALLA_SISTEMA="mac-intel")
    if rc != 1 or "solo sui Mac con processore Apple" not in out:
        return "su un Mac Intel non si ferma con la sua frase: rc %d, %s" % (rc, out[-200:])
    return b.niente()


def vi02(script: Path) -> str | None:
    b = nuovo(script)
    (b.finti / "claude").unlink()
    b.finto("python3", "#!/bin/sh\nexit 1\n")
    rc, out = b.installa()
    attesi = ("MANCA: Python 3.8 o successivo", "Rimedio: brew install python", "MANCA: Claude Code",
              "Rimedio: installa Claude Code da https://claude.com/claude-code", "Non ho installato niente")
    if rc != 1 or any(a not in out for a in attesi) or out.count("MANCA: ") != 2:
        return "python3 e Claude Code mancanti non escono insieme col rimedio: rc %d, %s" % (rc, out[-400:])
    if "gh" in out.split() or "GitHub" in out:
        return "l'installatore pubblico chiede gh o un account GitHub: %s" % out[-300:]
    if b.niente():
        return "con i prerequisiti rossi: " + str(b.niente())
    (b.dati / "senza-strumenti").touch()
    rc, out = b.installa()
    if rc != 1 or "Rimedio: xcode-select --install" not in out or out.count("MANCA: ") != 2:
        return "senza gli strumenti di Apple non escono insieme il loro rimedio e Claude Code: rc %d, %s" % (rc, out[-400:])
    return b.niente()


def vi03(script: Path) -> str | None:
    b = nuovo(script)
    rc, out = b.installa()
    if rc != 0 or "VOLTA OK: Volta 0.9.1 è installata" not in out:
        return "l'installazione pulita non esce 0 con VOLTA OK: rc %d, %s" % (rc, out[-600:])
    if not os.access(b.app / "Contents" / "MacOS" / "Volta", os.X_OK):
        return "Volta.app non sta in ~/Applications"
    firme = b.registro("codesign")
    if len(firme) != 1 or not firme[0].startswith("--verify --deep --strict " + REQUISITO + " ") \
            or not firme[0].endswith("Volta.app.installa.noindex/Volta.app"):
        return "la firma non si verifica col requisito di Volta prima di spostare l'app: %s" % firme
    if not any(r.startswith("-dr com.apple.quarantine ") for r in b.registro("xattr")):
        return "la quarantena non si toglie: %s" % b.registro("xattr")
    c = b.config()
    attese = {"ripresa": "spenta", "compito_modello": "spento", "congedo": "spento", "chi": "prova-persona",
              "mod_sorgente": b.repo.as_uri()}
    storte = {k: c.get(k) for k, v in attese.items() if c.get(k) != v}
    if storte or "app_canale" in c or "app_specchio" in c:
        return "arturo.json non ha le voci attese, o ha app_canale o app_specchio: %s" % (storte or c)
    if c.get("base") != str(b.casa / "Progetti") or not (b.casa / "Progetti").is_dir():
        return "i progetti non stanno in ~/Progetti: %s" % c.get("base")
    if not (b.app_home / "mods" / "arturo" / "segno.txt").is_file():
        return "il mod non viene dal tag volta-mod-<N> più alto"
    if not (b.dati / "agenti" / "org.stellakamikaze.volta.mod.plist").is_file():
        return "il controllo orario non è acceso"
    if b.registro("core") != ["installato"] or not (b.casa / ".local" / "bin" / "hc").is_file():
        return "il core non si installa una volta: %s" % b.registro("core")
    if b.registro("open") != [str(b.app)]:
        return "Volta non si apre una volta: %s" % b.registro("open")
    if (b.casa / ".cache" / "volta" / "installa-fonte").exists() or (b.casa / "Applications" / "Volta.app.installa.noindex").exists():
        return "restano la fonte o la cartella di lavoro dell'app"
    return None


def vi04(script: Path) -> str | None:
    b = nuovo(script)
    rc, out = b.installa()
    if rc != 0:
        return "la prima corsa non esce 0: %s" % out[-300:]
    c = b.config()
    c["chi"], c["ripresa"], c["base"] = "nome-scelto", "accesa", "~/Lavori"
    (b.app_home / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    b.release("0.9.2")
    rc, out = b.installa()
    if rc != 0 or "l'app c'è già (0.9.1)" not in out or "VOLTA OK: Volta 0.9.1 è installata" not in out:
        return "il rilancio non tiene l'app che c'è: rc %d, %s" % (rc, out[-400:])
    if len(b.registro("codesign")) != 1:
        return "il rilancio riscarica l'app: %s" % b.registro("codesign")
    if b.registro("core") != ["installato"]:
        return "il rilancio reinstalla il core: %s" % b.registro("core")
    c = b.config()
    if (c.get("chi"), c.get("ripresa")) != ("nome-scelto", "accesa"):
        return "il rilancio riscrive le scelte della persona: %s" % {k: c.get(k) for k in ("chi", "ripresa")}
    if c.get("base") != str(b.casa / "Lavori") or not (b.casa / "Lavori").is_dir() or (b.t / "~").exists():
        return "la tilde della base non si apre (#7161): %s" % c.get("base")
    return None


def vi05(script: Path) -> str | None:
    b = nuovo(script)
    b.release("0.9.1", sha_rotto=True)
    rc, out = b.installa()
    if rc != 1 or "sha256 diverso" not in out:
        return "un pacchetto rovinato non ferma l'installazione: rc %d, %s" % (rc, out[-300:])
    if b.app.exists() or b.registro("codesign"):
        return "con lo sha256 sbagliato l'app arriva alla firma o in ~/Applications"
    return None


def vi06(script: Path) -> str | None:
    b = nuovo(script)
    (b.dati / "firma-rifiutata").touch()
    rc, out = b.installa()
    if rc != 1 or "la firma dell'app scaricata non è quella di Volta" not in out:
        return "una firma rifiutata non ferma l'installazione: rc %d, %s" % (rc, out[-300:])
    if b.app.exists() or (b.casa / "Applications" / "Volta.app.installa.noindex").exists():
        return "con la firma rifiutata l'app è rimasta nella casa"
    return None


def vi07(script: Path) -> str | None:
    b = nuovo(script)
    rc, out = b.installa()
    if rc != 0 or "Arturo aggiunge progetti" not in out or "/plugin install arturo@arturo" not in out:
        return "senza Arturo non dice cosa aggiunge e come si installa: rc %d, %s" % (rc, out[-400:])
    b = nuovo(script)
    b.arturo()
    rc, out = b.installa()
    if rc != 0 or "Arturo aggiunge" in out:
        return "con Arturo dice lo stesso di installarlo: rc %d, %s" % (rc, out[-300:])
    b = nuovo(script)
    (b.casa / ".claude" / "bin").mkdir(parents=True, exist_ok=True)
    (b.casa / ".claude" / "bin" / "arturo").write_text("", encoding="utf-8")
    rc, out = b.installa()
    if rc != 0 or "Arturo aggiunge" in out:
        return "con Arturo come clone in ~/.claude dice di installarlo (#7161): rc %d, %s" % (rc, out[-300:])
    return None


def vi08(script: Path) -> str | None:
    for env in ({"LANG": "en_US.UTF-8"}, {"LANG": "it_IT.UTF-8", "LC_ALL": "en_GB.UTF-8"}):
        b = nuovo(script)
        rc, out = b.installa(**env)
        if rc != 0 or "VOLTA OK: Volta 0.9.1 is installed." not in out or "VOLTA: opening Volta." not in out:
            return "con %s i messaggi non sono in inglese: rc %d, %s" % (env, rc, out[-300:])
        if "installata" in out or "apro Volta" in out:
            return "con %s esce ancora una frase italiana: %s" % (env, out[-300:])
    b = nuovo(script)
    rc, out = b.installa(LANG="en_US.UTF-8", VOLTA_INSTALLA_SISTEMA="mac-intel")
    if "Apple silicon" not in out:
        return "il rifiuto del sistema non è in inglese: %s" % out[-200:]
    return None


def vi09(script: Path) -> str | None:
    testo = (RADICE / "volta" / "installa-windows.ps1").read_text(encoding="utf-8")
    banco, installa = testo.find("test-install-windows.ps1"), testo.find('Install-HerdrAppFiles "target')
    if banco < 0 or installa < 0 or banco > installa:
        return "installa-windows.ps1 non lancia test-install-windows.ps1 prima di Install-HerdrAppFiles"
    ps = shutil.which("pwsh") or shutil.which("powershell")
    if os.name != "nt" or not ps:
        dichiara("VI09, una parte", "l'installatore di Windows si ferma fuori da Windows: qui si legge solo il suo testo")
        return None
    r = subprocess.run([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(RADICE / "scripts" / "test-install-windows.ps1")], capture_output=True, text=True)
    if r.returncode != 0:
        return "test-install-windows.ps1 rosso: %s" % (r.stdout + r.stderr)[-300:]
    t = Path(tempfile.mkdtemp(prefix="banco-install-win-"))
    try:
        (t / "volta").mkdir()
        (t / "scripts").mkdir()
        (t / "volta" / "installa-windows.ps1").write_text(testo, encoding="utf-8")
        segno = t / "installata"
        (t / "scripts" / "install-windows.ps1").write_text(
            "function Install-HerdrAppFiles { Set-Content -LiteralPath '%s' -Value si }\n" % segno, encoding="utf-8")
        (t / "scripts" / "test-install-windows.ps1").write_text("exit 1\n", encoding="utf-8")
        env = dict(os.environ, VOLTA_SALTA_BUILD="1", LOCALAPPDATA=str(t / "locale"))
        r = subprocess.run([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(t / "volta" / "installa-windows.ps1")],
                           capture_output=True, text=True, env=env)
        if r.returncode == 0 or segno.exists() or "Banco dell'installatore rosso" not in r.stdout + r.stderr:
            return "con il banco rosso l'installatore va avanti: rc %d, installata %s, %s" % (
                r.returncode, segno.exists(), (r.stdout + r.stderr)[-300:])
    finally:
        shutil.rmtree(t, ignore_errors=True)
    return None


# (caso, testo dello script, veleno): ogni veleno deve far uscire rosso il suo caso
VELENI = [
    ("VI01", 'if [ "$sistema" != mac-arm ]; then', "if false; then"),
    ("VI02", 'if [ "$mancano" != 0 ]; then', "if false; then"),
    ("VI02", '    mancano=$((mancano + 1))\n', "    :\n"),
    ("VI03", 'xattr -dr com.apple.quarantine "$lavoro/Volta.app"', 'true "$lavoro/Volta.app"'),
    ("VI03", 'attivo=$("$py" "$fonte/arturo/volta_mod.py" attiva "$sorgente"', 'attivo=$(true "$fonte/arturo/volta_mod.py" attiva "$sorgente"'),
    ("VI03", 'if [ -n "$base" ]; then PROJECTS_BASE=$base; else PROJECTS_BASE=$HOME/Progetti; fi',
     'PROJECTS_BASE=$HOME/Documents/ClaudeCode'),
    ("VI04", 'if [ -x "$eseguibile" ]; then', "if false; then"),
    ("VI04", '    if k not in c and v:\n', "    if v:\n"),
    ("VI14", "    sys.exit(3)\n", "    c = {}\n"),
    ("VI14", "        if vecchia.read_bytes() == f.read_bytes():\n", "        if False:\n"),
    ("VI05", 'if [ "$preso" != "$sha" ]; then', "if false; then"),
    ("VI06", "if ! firma=$(codesign --verify", "if ! firma=$(true codesign --verify"),
    ("VI07", 'if [ ! -f "$HOME/.claude/arturo/radice" ] && [ ! -f "$HOME/.claude/bin/arturo" ]; then', "if true; then"),
    ("VI07", ' && [ ! -f "$HOME/.claude/bin/arturo" ]; then', "; then"),
    ("VI04", '"~/"*) PROJECTS_BASE=$HOME/${PROJECTS_BASE#"~/"} ;; esac', "esac"),
    ("VI08", 'case "$lingua" in it*) it=1 ;; *) it=0 ;; esac', "it=1"),
    ("VI08", 'lingua=${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}', 'lingua=${LANG:-}'),
    ("VI10", "  [ \"$ultima\" = '-----BEGIN SSH SIGNATURE-----' ] && firma_ok=1 || firma_ok=0", "  firma_ok=1"),
    ("VI10", '  if [ "$firma_ok" != 1 ]; then', '  if false; then'),
    ("VI11", "  [ \"$ultima\" = '-----BEGIN SSH SIGNATURE-----' ] && firma_ok=1 || firma_ok=0",
     "  case \"$oggetto\" in *'-----BEGIN SSH SIGNATURE-----'*) firma_ok=1 ;; *) firma_ok=0 ;; esac"),
    ("VI15", '    m "VOLTA ERRORE: non riesco a raggiungere $sorgente: $motivo', '    m "VOLTA ERRORE: non trovo un mod pubblicato in $sorgente'),
    ("VI15", 'm "VOLTA ERRORE: non riesco a leggere $indice: $scarico"', 'm "VOLTA ERRORE: non riesco a leggere $indice."'),
    ("VI15", 'm "VOLTA ERRORE: non riesco a scaricare $url: $scarico"', 'm "VOLTA ERRORE: non riesco a scaricare $url."'),
    ("VI15", 'scritto=$(tar -xzf "$lavoro/$PACCO" -C "$lavoro" 2>&1) ||', 'tar -xzf "$lavoro/$PACCO" -C "$lavoro"; false &&'),
    ("VI15", 'scritto=$(mv "$lavoro/Volta.app" "$app" 2>&1) ||', 'mv "$lavoro/Volta.app" "$app"; false &&'),
    ("VI15", 'scritto=$(cp "$fonte/arturo/firme/volta.allowed_signers" "$fonte/$REQUISITO_FILE" "$app_home/firme/" 2>&1) ||',
     'cp "$fonte/arturo/firme/volta.allowed_signers" "$fonte/$REQUISITO_FILE" "$app_home/firme/"; false &&'),
    ("VI15", '    *"non caricato"*)', '    *"mai"*)'),
    ("VI12", '  [ "$dentro" = "$tag" ] || firma_ok=0\n', "  :\n"),
    ("VI16", " --proto '=https,file'", ""),
    ("VI16", ' --url "$1"', ' "$1"'),
]


def vi11(script: Path) -> str | None:
    """Il marcatore SSH scritto nel messaggio di un tag con firma GPG: git verifica con gpg l'ultimo marcatore,
    e i firmatari non contano (12/12/2026, revisione)."""
    if not shutil.which("gpg"):
        raise Salto(NIENTE_GPG)
    b = nuovo(script)
    gnupg = b.dati / "gnupg"
    gnupg.mkdir(mode=0o700)
    e = dict(os.environ, GNUPGHOME=str(gnupg))
    subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Banco <banco@example.invalid>", "ed25519", "sign", "1d"],
                   check=True, capture_output=True, env=e)
    messaggio = "volta-mod-100\n\n-----BEGIN SSH SIGNATURE-----\nfinta\n-----END SSH SIGNATURE-----\n"
    subprocess.run(["git", "-c", "gpg.format=openpgp", "-c", "user.signingkey=banco@example.invalid", "tag", "-s", "-m",
                    messaggio, "volta-mod-100"], cwd=b.repo, check=True, capture_output=True, env=e)
    rc, out = b.installa(GNUPGHOME=str(gnupg), PATH="%s:%s" % (b.env["PATH"], os.path.dirname(shutil.which("gpg"))))
    if rc != 1 or "non ha la firma di Volta" not in out:
        return "un tag GPG col marcatore SSH nel messaggio passa: rc %d, %s" % (rc, out[-200:])
    return b.niente()


def vi12(script: Path) -> str | None:
    """volta-mod-1, firmato, ripubblicato come volta-mod-99: la firma è buona ma copre il nome di dentro
    (12/12/2026, revisione). Prima install.sh eseguiva gli script del mod vecchio."""
    b = nuovo(script)
    g(b.repo, "update-ref", "refs/tags/volta-mod-99", g(b.repo, "rev-parse", "refs/tags/volta-mod-1"))
    rc, out = b.installa()
    if rc != 1 or "non ha la firma di Volta" not in out:
        return "un tag firmato ripubblicato con un altro nome passa: rc %d, %s" % (rc, out[-200:])
    return b.niente()


def vi13(script: Path) -> str | None:
    """Rilanciare l'installatore è il rimedio che diciamo a tutti: non può togliere il mod che funziona."""
    b = nuovo(script)
    (b.dati / "check-muto").touch()
    rc, out = b.installa()
    if rc != 0 or (b.dati / "check-muto").exists():
        return "un controllo non partito una volta ferma la prima installazione: rc %d, %s" % (rc, out[-400:])

    def foto() -> dict:
        return {str(p.relative_to(b.app_home)): p.read_bytes() for d in ("mods", "layouts", "themes")
                for p in (b.app_home / d).rglob("*") if p.is_file()}

    prima = foto()
    for rel in ("mods/arturo/segno.txt", "layouts/arturo.json"):
        (b.repo / "arturo" / rel).write_text("terza\n", encoding="utf-8")
    b.salva("terza versione")
    (b.dati / "check-rosso").touch()
    rc, out = b.installa()
    if rc != 1 or "l'app non carica il mod nuovo" not in out or "layoutOptions is not exported" not in out:
        return "un mod che l'app boccia non ferma il rilancio col suo motivo: rc %d, %s" % (rc, out[-400:])
    if "mods/arturo/VERSIONE" not in prima or foto() != prima:
        return "il mod bocciato ha cambiato quello che c'era: %s" % sorted(set(foto()) ^ set(prima))[:4]
    return None


def vi14(script: Path) -> str | None:
    """GUIDA.md manda a correggere arturo.json a mano: un errore di battitura non può costare le scelte."""
    b = nuovo(script)
    f = b.app_home / "arturo.json"
    f.parent.mkdir(parents=True)
    rotto = '{\n  "congedo": "acceso",\n  "chi": "ada",\n}\n'
    f.write_text(rotto, encoding="utf-8")
    for lingua, frase in (("it_IT.UTF-8", "VOLTA ERRORE: non riesco a leggere"), ("en_US.UTF-8", "VOLTA ERROR: cannot read")):
        rc, out = b.installa(LANG=lingua)
        if rc != 1 or frase not in out or "arturo.json.rotto-" not in out or "Traceback" in out:
            return "con arturo.json rotto non si ferma con la sua frase: rc %d, %s" % (rc, out[-400:])
        for c in f.parent.glob("arturo.json.rotto-2*"):  # come se fosse di un altro giorno: non se ne aggiunge una
            if lingua.startswith("it"):
                c.rename(c.with_name("arturo.json.rotto-prima"))
    copie = list(f.parent.glob("arturo.json.rotto-*"))
    if f.read_text(encoding="utf-8") != rotto or len(copie) != 1 or copie[0].read_text(encoding="utf-8") != rotto:
        return "arturo.json rotto è cambiato, o la copia non è una: %s" % [p.name for p in f.parent.iterdir()]
    if b.app.exists():
        return "con arturo.json rotto l'app si è installata lo stesso"
    f.write_text(rotto.replace('"ada",', '"ada"'), encoding="utf-8")
    rc, out = b.installa()
    c = b.config()
    if rc != 0 or (c.get("congedo"), c.get("chi"), c.get("ripresa")) != ("acceso", "ada", "spenta"):
        return "col file corretto il rilancio non tiene le scelte: rc %d, %s, %s" % (rc, c, out[-200:])
    return None


def vi15(script: Path) -> str | None:
    """Senza rete la persona leggeva "non trovo un mod pubblicato", col disco pieno solo la riga in inglese di tar."""
    b = nuovo(script)
    manca = (b.t / "non-esiste").as_uri()
    rc, out = b.installa(VOLTA_INSTALLA_SORGENTE=manca)
    if rc != 1 or "VOLTA ERRORE: non riesco a raggiungere " + manca not in out or "does not appear" not in out or "non trovo un mod" in out:
        return "una sorgente irraggiungibile non dice la causa: rc %d, %s" % (rc, out[-300:])
    vuoto = b.t / "vuoto"
    vuoto.mkdir()
    g(vuoto, "init", "-q")
    rc, out = b.installa(VOLTA_INSTALLA_SORGENTE=vuoto.as_uri())
    if rc != 1 or "VOLTA ERRORE: non trovo un mod pubblicato in " not in out:
        return "un repository senza tag non lo dice: rc %d, %s" % (rc, out[-300:])
    indice = b.canale / "app" / "latest.json"
    buono = indice.read_text(encoding="utf-8")
    pacco = b.canale / "app" / "0.9.1" / PACCO
    for f, frase in ((indice, "VOLTA ERRORE: non riesco a leggere "), (pacco, "VOLTA ERRORE: non riesco a scaricare ")):
        dati = f.read_bytes()
        f.unlink()
        rc, out = b.installa()
        f.write_bytes(dati)
        if rc != 1 or frase not in out or "curl: (37)" not in out:
            return "uno scarico fallito non dice il motivo di curl: rc %d, %s" % (rc, out[-300:])
    assert indice.read_text(encoding="utf-8") == buono
    for nome, frase in (("tar", "non riesco ad aprire il pacchetto dell'app"), ("mv", "non riesco a mettere Volta.app in ~/Applications"),
                        ("cp", "non riesco a copiare le firme")):
        segno = b.dati / ("pieno-" + nome)
        segno.touch()
        rc, out = b.installa()
        segno.unlink()
        if rc != 1 or "VOLTA ERRORE: " + frase not in out or "No space left" not in out or "spazio libero" not in out:
            return "col disco pieno (%s) non lo dice: rc %d, %s" % (nome, rc, out[-300:])
        if nome != "cp" and b.app.exists():
            return "col disco pieno (%s) l'app è in ~/Applications" % nome
    rc, out = b.installa()
    if rc != 0 or "VOLTA NOTA: macOS non ha caricato" in out:
        return "il rilancio dopo i guasti non riesce, o dice un controllo orario non caricato: rc %d, %s" % (rc, out[-300:])
    b.finto("launchctl", "#!/bin/sh\n[ \"$1\" != bootstrap ] || { echo 'Bootstrap failed: 5: Input/output error' >&2; exit 5; }\nexit 0\n")
    rc, out = b.installa(VOLTA_AGENTE_PROVA="")
    if rc != 0 or "VOLTA NOTA: macOS non ha caricato il controllo orario" not in out or "Bootstrap failed: 5" not in out:
        return "un controllo orario che macOS non carica non si dice: rc %d, %s" % (rc, out[-400:])
    return None


def vi10(script: Path) -> str | None:
    """Il primo install si fida solo delle chiavi scritte in install.sh: un tag firmato da un'altra chiave SSH, o
    con firma GPG, ferma tutto prima di leggere requisito e script dal clone (9/12/2026, revisione)."""
    import re
    testo = script.read_text(encoding="utf-8")
    m = re.search(r"^FIRMATARI_VOLTA='([^']*)'$", testo, re.M)
    vere = [r for r in (RADICE / "arturo" / "firme" / "volta.allowed_signers").read_text(encoding="utf-8").splitlines()
            if r.strip() and not r.startswith("#")]
    if not m or m.group(1).splitlines() != vere:
        return "FIRMATARI_VOLTA di install.sh non è uguale a arturo/firme/volta.allowed_signers"
    b = nuovo(script)
    altra = b.dati / "chiave-altra"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "altra", "-f", str(altra)], check=True)
    (b.repo / "arturo" / "mods" / "arturo" / "segno.txt").write_text("terza\n", encoding="utf-8")
    g(b.repo, "add", "-A")
    g(b.repo, "commit", "-q", "-m", "terza versione")
    g(b.repo, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(altra), "tag", "-s", "-m", "volta-mod-99", "volta-mod-99")
    rc, out = b.installa()
    if rc != 1 or "non ha la firma di Volta" not in out:
        return "un tag firmato da una chiave fuori elenco passa: rc %d, %s" % (rc, out[-200:])
    if b.niente():
        return "dopo il tag con la firma sbagliata qualcosa è installato: " + b.niente()
    if not shutil.which("gpg"):
        dichiara("VI10, una parte", NIENTE_GPG)
        return None
    gnupg = b.dati / "gnupg"
    gnupg.mkdir(mode=0o700)
    e = dict(os.environ, GNUPGHOME=str(gnupg))
    subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Banco <banco@example.invalid>", "ed25519", "sign", "1d"],
                   check=True, capture_output=True, env=e)
    subprocess.run(["git", "-c", "gpg.format=openpgp", "-c", "user.signingkey=banco@example.invalid", "tag", "-s", "-m",
                    "volta-mod-100", "volta-mod-100"], cwd=b.repo, check=True, capture_output=True, env=e)
    # gpg nel PATH dell'installatore: senza, git non verifica la firma GPG e il caso non prova niente
    rc, out = b.installa(GNUPGHOME=str(gnupg), PATH="%s:%s" % (b.env["PATH"], os.path.dirname(shutil.which("gpg"))))
    if rc != 1 or "non ha la firma di Volta" not in out:
        return "un tag con firma GPG passa: rc %d, %s" % (rc, out[-200:])
    return b.niente()


def vi16(script: Path) -> str | None:
    """Si scarica solo da https o da file://, e un indirizzo che comincia con un trattino non è un'opzione (#6893)."""
    b = nuovo(script)
    # curl risponde (1) a un protocollo vietato, prima di aprire la connessione: sulla porta 9 senza il divieto dà (7)
    rc, out = b.installa(VOLTA_RELEASES_URL="http://127.0.0.1:9/volta")
    if rc != 1 or "VOLTA ERRORE: non riesco a leggere http://127.0.0.1:9/" not in out or "curl: (1)" not in out:
        return "un canale http non è rifiutato: rc %d, %s" % (rc, out[-300:])
    indice = b.canale / "app" / "latest.json"
    m = json.loads(indice.read_text(encoding="utf-8"))
    segno, opzioni = b.t / "opzione-letta", b.t / "opzioni-curl"
    opzioni.write_text('url = "%s"\noutput = "%s"\n' % (indice.as_uri(), segno), encoding="utf-8")
    for url in ("http://127.0.0.1:9/app.tar.gz", "-K%s" % opzioni):
        m["targets"]["macos-aarch64"]["url"] = url
        indice.write_text(json.dumps(m), encoding="utf-8")
        rc, out = b.installa()
        if rc != 1 or "VOLTA ERRORE: non riesco a scaricare " + url not in out or (url.startswith("http") and "curl: (1)" not in out):
            return "il pacchetto da %s non è rifiutato: rc %d, %s" % (url[:20], rc, out[-300:])
        if segno.exists():
            return "l'indirizzo del pacchetto è letto come un'opzione di curl"
        if b.app.exists():
            return "col pacchetto da %s l'app si è installata" % url[:20]
    return None


SALTATI: dict = {}  # caso: motivo. Fuori dal conto dei verdi


def corri(script: Path, casi: list) -> list:
    rossi = []
    for caso in casi:
        try:
            motivo = globals()[caso.lower()](script)
        except Salto as e:
            SALTATI[caso] = str(e)
            continue
        except Exception as e:  # noqa: BLE001 un caso che si rompe è rosso, col motivo
            motivo = "%s: %s" % (type(e).__name__, e)
        finally:
            pulisci()
        if motivo:
            rossi.append((caso, motivo))
    return rossi


def avvelena() -> int:
    vivi = saltati = 0
    testo = (RADICE / "volta" / "install.sh").read_text(encoding="utf-8")
    for caso, vecchio, nuovo_testo in VELENI:
        if testo.count(vecchio) != 1:
            print("VELENO %s SENZA BERSAGLIO: %r c'è %d volte" % (caso, vecchio, testo.count(vecchio)))
            vivi += 1
            continue
        d = temporanea("veleno-install-")
        copia = d / "install.sh"
        copia.write_text(testo.replace(vecchio, nuovo_testo), encoding="utf-8")
        rossi = corri(copia, [caso])
        if caso in SALTATI:
            print("VELENO %s SALTATO: %s" % (caso, SALTATI[caso]))
            saltati += 1
        elif rossi:
            print("VELENO %s ROSSO: %s" % (caso, rossi[0][1][:200]))
        else:
            print("VELENO %s VIVO: %r" % (caso, nuovo_testo))
            vivi += 1
    print("VELENI_ROSSI=%d veleni=%d saltati=%d" % (len(VELENI) - vivi - saltati, len(VELENI), saltati))
    return 1 if vivi else 0


def main(argv: list) -> int:
    casi = CASI
    if sys.platform != "darwin":
        print("volta-install: install.sh solo sul Mac (codesign, launchctl e tar di macOS), qui solo VI09")
        casi = ["VI09"]
    elif "--avvelena" in argv:
        return avvelena()
    script = RADICE / "volta" / "install.sh"
    rossi = dict(corri(script, casi))
    for caso in casi:
        print("%s %s" % (caso, "ROSSO: " + rossi[caso] if caso in rossi else "SALTATO: " + SALTATI[caso] if caso in SALTATI else "VERDE"))
    girati = len(casi) - len(SALTATI)
    print("volta-install: %d/%d casi verdi%s" % (girati - len(rossi), girati,
                                                 ", %d saltati: %s" % (len(SALTATI), ", ".join(SALTATI)) if SALTATI else ""))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
