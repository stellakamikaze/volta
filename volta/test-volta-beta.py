#!/usr/bin/env python3
"""Banco dell'installazione dei tester (volta/beta): casa finta, programmi finti, niente rete, niente Volta vera.

  python3 volta/test-volta-beta.py              VB01-VB09 sugli script veri
  python3 volta/test-volta-beta.py --avvelena   ogni veleno rompe una copia degli script: il suo caso deve uscire rosso

VB01 prerequisiti: su un Mac Intel si ferma subito; quello che manca (gh, l'accesso di gh, l'accesso al
     repository, Claude Code, il plugin Arturo assente o vecchio, la prima sessione, gli strumenti di Apple)
     esce tutto insieme, ognuno col suo rimedio, e nella casa non nasce niente
VB02 installazione buona: Volta.app in ~/Applications dopo la verifica della firma col requisito di Volta e
     senza quarantena; arturo.json con le voci prudenti, `chi`, lo specchio, la voce arturo del plugin e la
     sorgente del mod; mod installato dal repository; controllo orario; core; comando volta-beta; una apertura;
     in una casa nuova i progetti in ~/Progetti senza avviso su Documenti, con ~/Documents/ClaudeCode quella resta
VB03 seconda corsa e rifiuti: l'app e le scelte della persona restano, il core non si reinstalla; una firma
     rifiutata o un pacchetto rovinato non lasciano niente; un herdr-app di un altro programma resta suo
VB04 volta-beta: stato dice versioni ed esiti ed esce 1 con un guasto; prova Documenti dal core solo con i
     progetti in Documenti; aggiorna porta app e mod nuovi, e dice quando un controllo è in corso o rimandato;
     un mod compromesso e un arturo.json rotto hanno la loro riga e il loro consiglio;
     segnala apre la segnalazione sul repository dei tester senza percorsi della casa; un comando ignoto esce 2
VB05 disinstalla: senza --si e senza terminale non toglie niente; con --si toglie app, ricevute, controllo
     orario, scarichi, registri, il comando volta (solo quello suo) e collegamenti, sposta la configurazione e lascia Arturo, Claude Code e il core; poi
     l'installatore riparte da capo
VB07 Herdr Core e Documenti: con i progetti in Documenti l'installatore avvia il core, prova Documenti dentro
     il core prima di aprire Volta e dice l'esito; se macOS la nega, avviso in fondo e pannello File e
     cartelle aperto; con i progetti fuori da Documenti il core non tocca Documenti
VB08 il core senza le variabili di Claude (#6748): lanciati da una sessione di Claude, installatore, volta-beta e
     volta_mod.py chiamano hc e aprono Volta senza CLAUDE*, tranne CLAUDE_CONFIG_DIR; il permesso dato dopo l'avvio
     del core arriva alle schede perché il core si ferma e riparte; con schede aperte `core` non lo ferma senza --si;
     stato riconosce un core partito da Claude
VB09 la fonte firmata (#8042): i firmatari scritti in installa.sh sono quelli di volta.allowed_signers; si installa il
     tag più alto, non la punta di main; un tag di un'altra chiave, senza firma o ripubblicato con un altro nome ferma
     tutto prima di eseguire un file del clone, e nella casa non nasce niente
VB06 guida e README dei tester: ogni comando, percorso, tasto e frase citati stanno negli script; il comando
     di una riga è quello dell'installatore; i numeri (versione di Arturo, riavvio notturno) sono quelli veri;
     nessun nome interno (persone, macchine, file, task); virgolette dritte, niente lineetta, niente punto e virgola
"""
from __future__ import annotations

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
import time
import unicodedata
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
CASI = ["VB01", "VB02", "VB03", "VB04", "VB05", "VB06", "VB07", "VB08", "VB09"]
REPO = "tester/volta-beta"
REQUISITO = '-R=identifier "org.stellakamikaze.volta-celeste" and certificate leaf = H"cb7b0dbe5ae84b0ed9bb6532ea1ef3a82402eaba"'

VOLTA_FINTA = """#!/bin/sh
printf '%s\\n' "$*" >> "$HOME/volta-chiamate.log"
case "${1:-}" in
  --version) echo "herdr-app VERSIONE" ;;
  status) exit 1 ;;
esac
exit 0
"""

FINTI = {
    "gh": """#!/bin/sh
printf '%s\\n' "$*" >> "$VB_DATI/gh.log"
case "${1:-} ${2:-}" in
  "auth status") [ ! -f "$VB_DATI/gh-senza-accesso" ] || { echo "You are not logged into any GitHub hosts" >&2; exit 1; } ;;
  "api "*) [ ! -f "$VB_DATI/gh-senza-repo" ] || { echo "HTTP 404: Not Found" >&2; exit 1; }; echo "tester/volta-beta" ;;
  "release download")
    dir=""
    shift 2
    while [ $# -gt 0 ]; do
      case "$1" in
        --dir) dir=$2; shift ;;
        --repo) shift ;;
        --pattern) if [ -f "$VB_DATI/release/$2" ]; then cp "$VB_DATI/release/$2" "$dir/"; fi; shift ;;
      esac
      shift
    done ;;
esac
exit 0
""",
    "codesign": """#!/bin/sh
printf '%s\\n' "$*" >> "$VB_DATI/codesign.log"
[ ! -f "$VB_DATI/firma-rifiutata" ] || { echo "test-requirement: code failed to satisfy specified code requirement(s)" >&2; exit 3; }
exit 0
""",
    "xattr": "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$VB_DATI/xattr.log\"\n",
    "open": "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$VB_DATI/open.log\"\n",
    "launchctl": "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$VB_DATI/launchctl.log\"\n",
    "claude": "#!/bin/sh\nexit 0\n",
    "xcode-select": "#!/bin/sh\n[ ! -f \"$VB_DATI/senza-strumenti\" ] || exit 2\necho /Library/Developer/CommandLineTools\n",
    # il canale del core: l'installer scaricato lascia hc in ~/.local/bin e una riga nel registro
    "curl": """#!/bin/sh
printf '%s\\n' "$*" >> "$VB_DATI/curl.log"
esce=""
while [ $# -gt 0 ]; do
  [ "$1" = -o ] && esce=$2
  shift
done
[ -n "$esce" ] || exit 0
cat > "$esce" <<'CORE'
echo installato >> "$VB_DATI/core.log"
mkdir -p "$HOME/.local/bin"
printf '#!/bin/sh\\nexit 0\\n' > "$HOME/.local/bin/hc"
chmod +x "$HOME/.local/bin/hc"
CORE
""",
}


# hc finti per la prova di Documenti: l'argv dopo `--` è il programma, le opzioni di exec stanno prima
HC_CONSENTE = """#!/bin/sh
printf '%s\\n' "$*" >> "$VB_DATI/hc.log"
[ "${1:-}" = exec ] || exit 0
while [ "$1" != -- ]; do shift; done
shift
exec "$@"
"""
HC_NEGA = """#!/bin/sh
printf '%s\\n' "$*" >> "$VB_DATI/hc.log"
[ "${1:-}" = exec ] || exit 0
echo 'sh: line 0: cd: Operation not permitted' >&2
exit 1
"""
# hc finto con un core vero nei fatti: `server start` fotografa l'ambiente e il permesso di quel momento, e le schede
# vedono quelli finché il core non si ferma, come fa herdr-core (provato il 15/12/2026, hc 0.1.23)
HC_CORE = """#!/bin/sh
printf '%s\\n' "$*" >> "$VB_DATI/hc.log"
env | cut -d= -f1 | grep -E '^(CLAUDE[A-Z_]*|AI_AGENT)$' >> "$VB_DATI/hc-ambiente.log"
case "${1:-} ${2:-}" in
  "server start")
    [ ! -f "$VB_DATI/core" ] || exit 0
    if [ -f "$VB_DATI/permesso" ]; then echo legge; else echo nega; fi > "$VB_DATI/core"
    exit 0 ;;
  "server stop") rm -f "$VB_DATI/core"; exit 0 ;;
  "server restart") exit 0 ;;
  "server status") printf '{"live":%s}\\n' "$(cat "$VB_DATI/vive" 2>/dev/null || echo 0)"; exit 0 ;;
esac
[ "${1:-}" = exec ] || exit 0
while [ "$1" != -- ]; do shift; done
shift
case "$*" in
  *CLAUDECODE*) if [ -f "$VB_DATI/core-di-claude" ]; then CLAUDECODE=1; export CLAUDECODE; fi; exec "$@" ;;
esac
if [ "$(cat "$VB_DATI/core" 2>/dev/null)" = legge ]; then exec "$@"; fi
echo 'sh: line 0: cd: Operation not permitted' >&2
exit 1
"""
DI_CLAUDE = {"CLAUDECODE": "1", "CLAUDE_CODE_CHILD_SESSION": "1", "CLAUDE_CODE_SESSION_ID": "abc", "AI_AGENT": "x",
             "CLAUDE_CODE_MESSAGING_TOKEN": "finto", "GIT_EDITOR": "true"}
PANNELLO = "x-apple.systempreferences:com.apple.preference.security?Privacy_FilesAndFolders"


def g(cwd: Path, *args: str) -> str:
    r = subprocess.run(["/usr/bin/git", "-c", "user.name=banco", "-c", "user.email=banco@example.invalid", *args],
                       cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, "git %s: %s" % (" ".join(args), r.stderr)
    return r.stdout.strip()


class Banco:
    """Una casa finta con Claude Code e il plugin Arturo, il repository dei tester in una cartella git e una
    release finta che gh "scarica". `radice` è la cartella con arturo/ e volta/beta/ da provare."""

    def __init__(self, t: Path, radice: Path):
        self.t, self.radice = t, radice
        self.casa, self.dati, self.finti, self.dist = t / "casa", t / "dati", t / "finti", t / "dist"
        for d in (self.casa, self.dati / "release", self.finti):
            d.mkdir(parents=True)
        for nome, testo in FINTI.items():
            self.finto(nome, testo)
        self.finto("python3", '#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
        # il repository dei tester: arturo/ e, alla radice, i tre file di volta/beta
        shutil.copytree(radice / "arturo", self.dist / "arturo", ignore=shutil.ignore_patterns("__pycache__", "node_modules", "cache", ".git"))
        for nome in ("installa.sh", "disinstalla.sh", "volta-beta"):
            shutil.copy2(radice / "volta" / "beta" / nome, self.dist / nome)
        # Il mod arriva solo da un tag volta-mod-<N> firmato (#6244): una chiave di prova fatta al volo, in elenco.
        self.chiave = self.dati / "chiave-prova"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "banco", "-f", str(self.chiave)], check=True)
        pubblica = " ".join(self.chiave.with_name("chiave-prova.pub").read_text(encoding="utf-8").split()[:2])
        (self.dist / "arturo" / "firme" / "volta.allowed_signers").write_text('banco namespaces="git" %s\n' % pubblica, encoding="utf-8")
        self.n = 0
        g(self.dist, "init", "-q", "-b", "main")
        self.salva("prima versione")
        self.arturo("0.2.20")
        self.release("0.9.1")
        self.env = {
            "HOME": str(self.casa), "PATH": "%s:/usr/bin:/bin:/usr/sbin:/sbin" % self.finti, "VB_DATI": str(self.dati),
            "USER": "Prova.Tester", "LOGNAME": "Prova.Tester", "LANG": "it_IT.UTF-8", "TMPDIR": str(t),
            "VOLTA_BETA_REPO": REPO, "VOLTA_BETA_SORGENTE": self.dist.as_uri(), "VOLTA_AGENTE_PROVA": str(self.dati / "agenti"),
            "HERDR_RELEASES_URL": "https://canale.finto",
            # la chiave del banco al posto di FIRMATARI_VOLTA scritte in installa.sh (VB09)
            "VOLTA_BETA_FIRMATARI": str(self.dist / "arturo" / "firme" / "volta.allowed_signers"),
            # la linea fra i core (volta_mod.linea_core) non chiama launchctl dentro il banco
            "VOLTA_LINEA_PROVA": "1",
        }

    def finto(self, nome: str, testo: str) -> None:
        f = self.finti / nome
        f.write_text(testo, encoding="utf-8")
        f.chmod(0o755)

    def salva(self, messaggio: str) -> None:
        g(self.dist, "add", "-A")
        g(self.dist, "commit", "-q", "-m", messaggio)
        self.n += 1
        g(self.dist, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(self.chiave), "tag", "-s", "-m",
          "volta-mod-%d" % self.n, "volta-mod-%d" % self.n)

    def arturo(self, versione: str | None, radice: bool = True) -> None:
        """Il plugin Arturo nella casa: la voce di Claude Code e il file che il plugin scrive a ogni sessione."""
        plugin = self.casa / "arturo-plugin"
        (plugin / "bin").mkdir(parents=True, exist_ok=True)
        (plugin / "bin" / "arturo").write_text("print('arturo finto')\n", encoding="utf-8")
        elenco = self.casa / ".claude" / "plugins" / "installed_plugins.json"
        elenco.parent.mkdir(parents=True, exist_ok=True)
        voci = {"arturo@arturo": [{"version": versione, "installPath": str(plugin)}]} if versione else {}
        elenco.write_text(json.dumps({"version": 2, "plugins": voci}), encoding="utf-8")
        f = self.casa / ".claude" / "arturo" / "radice"
        f.parent.mkdir(parents=True, exist_ok=True)
        if radice:
            f.write_text(str(plugin) + "\n", encoding="utf-8")
        else:
            f.unlink(missing_ok=True)

    def release(self, versione: str, sha_rotto: bool = False) -> None:
        """La release che gh scarica: pacchetto con Volta.app finta, latest.json con versione e sha256."""
        dove = self.dati / "release"
        testo = VOLTA_FINTA.replace("VERSIONE", versione).encode("utf-8")
        with tarfile.open(dove / "herdr-app-macos-aarch64.tar.gz", "w:gz") as tar:
            info = tarfile.TarInfo("Volta.app/Contents/MacOS/Volta")
            info.size, info.mode = len(testo), 0o755
            tar.addfile(info, io.BytesIO(testo))
        sha = hashlib.sha256((dove / "herdr-app-macos-aarch64.tar.gz").read_bytes()).hexdigest()
        if sha_rotto:
            sha = "0" * 64
        (dove / "latest.json").write_text(json.dumps({"version": versione, "targets": {"macos-aarch64": {"sha256": sha}}}), encoding="utf-8")
        (dove / "changelog.md").write_text("## %s\n- prova\n" % versione, encoding="utf-8")

    def lancia(self, argv: list, **env: str) -> tuple[int, str]:
        r = subprocess.run([str(a) for a in argv], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=300, env=dict(self.env, **env), cwd=self.t)
        return r.returncode, (r.stdout or "") + (r.stderr or "")

    def installa(self, **env: str) -> tuple[int, str]:
        return self.lancia(["/bin/sh", self.dist / "installa.sh"], **env)

    def beta(self, *args: str, **env: str) -> tuple[int, str]:
        return self.lancia([self.casa / ".local" / "bin" / "volta-beta", *args], **env)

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

    @property
    def eseguibile(self) -> Path:
        return self.app / "Contents" / "MacOS" / "Volta"

    @property
    def plist(self) -> Path:
        return self.dati / "agenti" / "org.stellakamikaze.volta.mod.plist"

    def niente(self) -> str | None:
        """Vero motivo se l'installatore ha lasciato qualcosa nella casa."""
        for p in (self.app_home, self.app, self.casa / ".cache" / "volta", self.casa / ".local" / "share" / "volta-beta",
                  self.casa / ".local" / "bin" / "volta-beta", self.plist, self.casa / "Applications" / "Volta.app.installa.noindex"):
            if p.exists() or p.is_symlink():
                return "nella casa è rimasto %s" % p.relative_to(self.t)
        return None


def nuovo(radice: Path) -> Banco:
    return Banco(Path(tempfile.mkdtemp(prefix="banco-beta-")), radice)


def vb01(radice: Path) -> str | None:
    b = nuovo(radice)
    rc, out = b.installa(VOLTA_BETA_SISTEMA="mac-intel")
    if rc != 1 or "solo sui Mac con processore Apple" not in out:
        return "su un Mac Intel non si ferma con la sua frase: rc %d, %s" % (rc, out[-200:])
    if b.registro("gh") or b.niente():
        return "su un Mac Intel ha già chiamato gh o scritto nella casa: %s" % (b.niente() or b.registro("gh"))
    # tutto quello che manca, insieme
    (b.finti / "gh").unlink()
    (b.finti / "claude").unlink()
    b.arturo("0.2.19")
    rc, out = b.installa()
    attesi = ("MANCA: GitHub CLI", "Rimedio: brew install gh, poi gh auth login", "MANCA: Claude Code",
              "MANCA: il plugin Arturo 0.2.20 o successivo (hai 0.2.19)", "Non ho installato niente")
    if rc != 1 or any(a not in out for a in attesi):
        return "tre prerequisiti mancanti non escono insieme col rimedio: rc %d, %s" % (rc, out[-400:])
    if out.count("MANCA: ") != 3:
        return "attese tre righe MANCA, uscite %d: %s" % (out.count("MANCA: "), out[-400:])
    if b.niente():
        return "con i prerequisiti rossi: " + str(b.niente())
    # gh senza accesso, poi senza repository
    b = nuovo(radice)
    (b.dati / "gh-senza-accesso").touch()
    rc, out = b.installa()
    if rc != 1 or "MANCA: l'accesso di gh al tuo account GitHub" not in out or "Rimedio: gh auth login" not in out:
        return "gh senza accesso non dice gh auth login: rc %d, %s" % (rc, out[-300:])
    if any(r.startswith("api ") for r in b.registro("gh")):
        return "senza accesso chiede lo stesso il repository a gh"
    (b.dati / "gh-senza-accesso").unlink()
    (b.dati / "gh-senza-repo").touch()
    rc, out = b.installa()
    if rc != 1 or "MANCA: l'accesso del tuo account GitHub a %s" % REPO not in out or "accetta l'invito" not in out:
        return "senza accesso al repository non parla dell'invito: rc %d, %s" % (rc, out[-300:])
    if "api repos/%s --jq .full_name" % REPO not in b.registro("gh"):
        return "l'accesso al repository non si chiede a gh api: %s" % b.registro("gh")
    (b.dati / "gh-senza-repo").unlink()
    # il plugin: assente, poi senza la prima sessione
    b.arturo(None)
    rc, out = b.installa()
    if rc != 1 or "MANCA: il plugin Arturo di Claude Code" not in out or "/plugin install arturo@arturo" not in out:
        return "senza plugin Arturo non dice come installarlo: rc %d, %s" % (rc, out[-300:])
    b.arturo("0.2.21", radice=False)
    rc, out = b.installa()
    if rc != 1 or "MANCA: la prima sessione di Claude Code col plugin Arturo" not in out:
        return "senza ~/.claude/arturo/radice non chiede la prima sessione: rc %d, %s" % (rc, out[-300:])
    # gli strumenti di Apple: una riga sola, python3 di sistema non si prova
    b.arturo("0.2.20")
    (b.dati / "senza-strumenti").touch()
    rc, out = b.installa()
    if rc != 1 or "Rimedio: xcode-select --install" not in out or out.count("MANCA: ") != 1:
        return "senza gli strumenti di Apple non esce il solo rimedio xcode-select: rc %d, %s" % (rc, out[-300:])
    return b.niente()


def vb02(radice: Path) -> str | None:
    b = nuovo(radice)
    rc, out = b.installa()
    if rc != 0 or "VOLTA OK: Volta 0.9.1 è installata" not in out:
        return "l'installazione buona non esce 0 con VOLTA OK: rc %d, %s" % (rc, out[-500:])
    if not os.access(b.eseguibile, os.X_OK):
        return "Volta.app non sta in ~/Applications"
    firme = b.registro("codesign")
    if len(firme) != 1 or not firme[0].startswith("--verify --deep --strict " + REQUISITO + " ") \
            or not firme[0].endswith("Volta.app.installa.noindex/Volta.app"):
        return "la firma non si verifica col requisito di Volta prima di spostare l'app: %s" % firme
    if not any(r.startswith("-dr com.apple.quarantine ") for r in b.registro("xattr")):
        return "la quarantena non si toglie: %s" % b.registro("xattr")
    c = b.config()
    attese = {"ripresa": "spenta", "compito_modello": "spento", "congedo": "spento", "chi": "prova-tester", "app_specchio": REPO,
              "app_canale": (b.casa / ".cache" / "volta" / "canale").as_uri(), "mod_sorgente": b.dist.as_uri(), "mod_ramo": "main"}
    storte = {k: c.get(k) for k, v in attese.items() if c.get(k) != v}
    if storte:
        return "arturo.json non ha le voci attese: %s" % storte
    voce = c.get("arturo")
    if not (isinstance(voce, list) and len(voce) == 4 and voce[1] == "-c" and voce[3] == "arturo") or "radice" in c or "mod_modo" in c:
        return "arturo.json non ha la voce arturo del plugin, o ha radice o mod_modo: %s" % {k: c.get(k) for k in ("arturo", "radice", "mod_modo")}
    try:
        versione = json.loads((b.app_home / "mods" / "arturo" / "VERSIONE").read_text(encoding="utf-8"))
        stato = json.loads((b.casa / ".cache" / "volta" / "mod-stato.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return "il mod non è installato dal repository: %s" % e
    if not versione.get("versione") or str(versione["versione"]).startswith("locale") or stato.get("esito") != "aggiornato":
        return "il mod non arriva dal repository dei tester: %s, %s" % (versione.get("versione"), stato.get("esito"))
    if not (b.app_home / "volta_mod.py").is_file() or not b.plist.is_file() or "<string>controlla</string>" not in b.plist.read_text(encoding="utf-8"):
        return "il controllo orario non è acceso"
    chiamate = (b.casa / "volta-chiamate.log").read_text(encoding="utf-8").splitlines()
    if "check %s" % (b.app_home / "volta-mod" / "installa" / "arturo") not in chiamate:
        return "il mod non si controlla col programma di Volta: %s" % chiamate
    comando = b.casa / ".local" / "bin" / "volta-beta"
    dove = b.casa / ".local" / "share" / "volta-beta"
    if not comando.is_symlink() or Path(os.readlink(comando)) != dove / "volta-beta" or not os.access(dove / "volta-beta", os.X_OK) \
            or not (dove / "disinstalla.sh").is_file() or not (dove / "installa.sh").is_file():
        return "il comando volta-beta e i suoi file non sono al loro posto"
    collegamento = b.casa / ".local" / "bin" / "herdr-app"
    if not collegamento.is_symlink() or Path(os.readlink(collegamento)) != b.eseguibile:
        return "il collegamento herdr-app non porta a Volta"
    if b.registro("core") != ["installato"] or not any("https://canale.finto/core/install.sh" in r for r in b.registro("curl")):
        return "il core non si installa dal canale di Herdr: %s, %s" % (b.registro("core"), b.registro("curl"))
    if b.registro("open") != [str(b.app)] or "VOLTA: apro Volta." not in out:
        return "Volta non si apre una volta sola: %s" % b.registro("open")
    # la cartella di serie dei tester sta fuori da Documenti: niente dialogo di macOS da chiedere
    progetti = b.casa / "Progetti"
    if c.get("base") != str(progetti) or not progetti.is_dir() or (b.casa / "Documents").exists():
        return "in una casa nuova i progetti non vanno in ~/Progetti: base %s, Documents %s" % (c.get("base"), (b.casa / "Documents").exists())
    if "Documenti" in out or "VOLTA: i progetti stanno in ~/Progetti, una sottocartella per progetto." not in out:
        return "in una casa nuova l'installatore parla di Documenti o non dice la cartella dei progetti: %s" % out[-400:]
    for resto in (b.casa / ".cache" / "volta" / "beta-fonte", b.casa / "Applications" / "Volta.app.installa.noindex", b.casa / "Applications" / "Herdr.app"):
        if resto.exists():
            return "dopo l'installazione resta %s" % resto.name
    if any(r.startswith(("auth git-credential", "repo clone")) for r in b.registro("gh")) or b.registro("launchctl"):
        return "il banco ha toccato gh o launchctl dove non doveva: %s %s" % (b.registro("gh"), b.registro("launchctl"))
    # chi ha già i progetti in ~/Documents/ClaudeCode la tiene, e l'installatore avvisa del dialogo su Documenti
    b = nuovo(radice)
    vecchi = b.casa / "Documents" / "ClaudeCode"
    vecchi.mkdir(parents=True)
    rc, out = b.installa()
    if rc != 0 or b.config().get("base") != str(vecchi) or (b.casa / "Progetti").exists():
        return "con ~/Documents/ClaudeCode già presente la base non resta lì: rc %d, base %s" % (rc, b.config().get("base"))
    if "anche per Volta: rispondi Consenti" not in out or "VOLTA: i progetti stanno in ~/Documents/ClaudeCode" not in out:
        return "con i progetti in Documenti l'installatore non avvisa del dialogo: %s" % out[-400:]
    return None


def vb03(radice: Path) -> str | None:
    b = nuovo(radice)
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if rc != 0:
        return "la prima installazione non riesce: %s" % out[-400:]
    if b.registro("open"):
        return "con VOLTA_BETA_NON_APRIRE=1 apre lo stesso Volta"
    # le scelte della persona e l'app già installata restano
    c = b.config()
    progetti = b.casa / "Documents" / "Lavori"
    c.update(ripresa="accesa", chi="carla", congedo="prova", base="~/Documents/Lavori")  # la tilde si apre (#7161)
    # Arturo come clone in ~/.claude, senza plugin: l'installatore lo accetta (#7161)
    b.arturo(None, radice=False)
    (b.casa / ".claude" / "bin").mkdir(parents=True, exist_ok=True)
    (b.casa / ".claude" / "bin" / "arturo").write_text("", encoding="utf-8")
    (b.app_home / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    (b.app / "segno").write_text("mio", encoding="utf-8")
    b.release("0.9.2")
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if rc != 0 or "l'app c'è già (0.9.1)" not in out:
        return "la seconda corsa non riconosce l'app già installata: rc %d, %s" % (rc, out[-400:])
    c = b.config()
    if (c.get("ripresa"), c.get("chi"), c.get("congedo"), c.get("base")) != ("accesa", "carla", "prova", str(progetti)):
        return "la seconda corsa riscrive le scelte della persona: %s" % {k: c.get(k) for k in ("ripresa", "chi", "congedo", "base")}
    if "controllo che le schede di Volta leggano Documenti" not in out:
        return "con la base ~/Documents/... l'installatore non vede che sta in Documenti (#7161): %s" % out[-300:]
    if not (b.app / "segno").is_file() or len(b.registro("codesign")) != 1 or b.registro("core") != ["installato"]:
        return "la seconda corsa rimette l'app o il core: codesign %d, core %s" % (len(b.registro("codesign")), b.registro("core"))
    # un arturo.json con una virgola di troppo: si ferma con la riga, il file resta e una copia va accanto
    f, buono = b.app_home / "arturo.json", (b.app_home / "arturo.json").read_text(encoding="utf-8")
    rotto = buono.rstrip()[:-1].rstrip() + ",\n}\n"
    f.write_text(rotto, encoding="utf-8")
    rc, out = b.installa()
    copie = [p.read_text(encoding="utf-8") for p in b.app_home.glob("arturo.json.rotto-*")]
    if rc != 1 or "VOLTA ERRORE: non riesco a leggere" not in out or f.read_text(encoding="utf-8") != rotto or copie != [rotto]:
        return "un arturo.json rotto si riscrive o non lo dice: rc %d, copie %d, %s" % (rc, len(copie), out[-300:])
    # firma rifiutata: niente app, niente finestra, niente controllo orario
    b = nuovo(radice)
    (b.dati / "firma-rifiutata").touch()
    rc, out = b.installa()
    if rc != 1 or "la firma dell'app scaricata non è quella di Volta" not in out:
        return "una firma rifiutata non ferma l'installazione: rc %d, %s" % (rc, out[-300:])
    for p in (b.app, b.casa / "Applications" / "Volta.app.installa.noindex", b.app_home / "mods", b.plist,
              b.casa / ".local" / "bin" / "herdr-app", b.casa / ".local" / "bin" / "volta-beta", b.casa / ".cache" / "volta" / "beta-fonte"):
        if p.exists() or p.is_symlink():
            return "dopo una firma rifiutata resta %s" % p.name
    if b.registro("open") or b.registro("xattr"):
        return "dopo una firma rifiutata apre l'app o le toglie la quarantena"
    # pacchetto rovinato
    b = nuovo(radice)
    b.release("0.9.1", sha_rotto=True)
    rc, out = b.installa()
    if rc != 1 or "non riesco a scaricare l'app" not in out or "sha256" not in out or b.app.exists() or b.registro("codesign"):
        return "un pacchetto con lo sha256 sbagliato non ferma l'installazione: rc %d, %s" % (rc, out[-300:])
    # il pacchetto non si scompatta (disco pieno): lo dice, con il rimedio
    b = nuovo(radice)
    b.finto("tar", "#!/bin/sh\ncase \"$*\" in -xzf*) echo 'tar: No space left on device' >&2; exit 1 ;; esac\nexec /usr/bin/tar \"$@\"\n")
    rc, out = b.installa()
    if rc != 1 or "VOLTA ERRORE: non riesco ad aprire il pacchetto dell'app: tar: No space left" not in out or b.app.exists():
        return "col disco pieno non dice perché si ferma: rc %d, %s" % (rc, out[-300:])
    # un herdr-app di un altro programma e un core già presente restano
    b = nuovo(radice)
    altro = b.casa / "altro-herdr"
    altro.write_text("#!/bin/sh\nexit 7\n", encoding="utf-8")
    altro.chmod(0o755)
    (b.casa / ".local" / "bin").mkdir(parents=True)
    os.symlink(str(altro), str(b.casa / ".local" / "bin" / "herdr-app"))
    (b.casa / ".local" / "bin" / "herdr-core").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (b.casa / ".local" / "bin" / "herdr-core").chmod(0o755)
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if rc != 0 or "VOLTA NOTA: ~/.local/bin/herdr-app porta a un altro programma" not in out:
        return "con un herdr-app di un altro programma non installa o non lo dice: rc %d, %s" % (rc, out[-400:])
    if os.readlink(b.casa / ".local" / "bin" / "herdr-app") != str(altro):
        return "l'herdr-app di un altro programma è stato spostato"
    if b.registro("curl") or b.registro("core"):
        return "con il core già presente lo scarica di nuovo"
    return None


def vb04(radice: Path) -> str | None:
    b = nuovo(radice)
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if rc != 0:
        return "l'installazione non riesce: %s" % out[-400:]
    rc, out = b.beta("stato")
    attese = ("App: Volta 0.9.1", "Scarico dell'app: aggiornato 0.9.1", "Controllo orario: acceso", "Arturo: %s" % (b.casa / "arturo-plugin"), "Volta è a posto.")
    if rc != 0 or any(a not in out for a in attese) or "NON VA" in out:
        return "stato non dice che Volta è a posto: rc %d, %s" % (rc, out[-500:])
    rc, out = b.beta("stato", "--json")
    try:
        d = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return "stato --json non è JSON: %s" % out[-200:]
    if rc != 0 or d.get("guasti") != [] or d["mod"]["esito"] != "aggiornato" or not d["mod"]["versione"]:
        return "stato --json non porta esiti e versioni: %s" % d
    # un guasto alla volta: esce 1 e lo nomina
    salvato = b.plist.read_text(encoding="utf-8")
    b.plist.unlink()
    rc, out = b.beta("stato")
    if rc != 1 or "NON VA: il controllo orario è spento" not in out:
        return "senza controllo orario stato non esce 1: rc %d, %s" % (rc, out[-300:])
    b.plist.write_text(salvato, encoding="utf-8")
    (b.casa / ".claude" / "arturo" / "radice").unlink()
    (b.casa / ".claude" / "plugins" / "installed_plugins.json").unlink()
    rc, out = b.beta("stato")
    if rc != 1 or "NON VA: Volta non trova Arturo" not in out:
        return "senza Arturo stato non esce 1: rc %d, %s" % (rc, out[-300:])
    b.arturo("0.2.20")
    # i progetti fuori da Documenti: la prova non tocca Documenti dal core, anche se Documents c'è
    (b.casa / "Documents").mkdir(exist_ok=True)
    hc = b.casa / ".local" / "bin" / "hc"
    vero = hc.read_text(encoding="utf-8")
    hc.write_text("#!/bin/sh\necho \"$*\" >> \"$VB_DATI/hc.log\"\necho 'sh: line 0: cd: Operation not permitted' >&2\nexit 1\n", encoding="utf-8")
    rc, out = b.beta("stato")
    if rc != 0 or "Documenti dalle schede: non serve" not in out or "Progetti: ~/Progetti" not in out or b.registro("hc"):
        return "con i progetti in ~/Progetti stato prova Documenti dal core: rc %d, hc %s, %s" % (rc, b.registro("hc"), out[-300:])
    # Documenti negata a Herdr Core: la prova gira con hc exec, e stato esce 1 col rimedio
    c = b.config()
    c["base"] = str(b.casa / "Documents" / "ClaudeCode")
    (b.app_home / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    rc, out = b.beta("stato")
    if rc != 1 or "NON VA: le schede di Volta non leggono la cartella Documenti" not in out or "File e cartelle" not in out:
        return "con Documenti negata a Herdr Core stato non esce 1 col rimedio: rc %d, %s" % (rc, out[-300:])
    hc.write_text(HC_CONSENTE, encoding="utf-8")
    rc, out = b.beta("stato")
    if rc != 0 or "Documenti dalle schede: sì" not in out:
        return "con Documenti leggibile stato non lo dice: rc %d, %s" % (rc, out[-300:])
    hc.write_text(vero, encoding="utf-8")
    # aggiorna: niente di nuovo, poi app e mod nuovi, poi una release guasta
    rc, out = b.beta("aggiorna")
    if rc != 0 or "App: hai già l'ultima versione scaricata (0.9.1)" not in out or "Mod: hai già l'ultima versione." not in out:
        return "aggiorna senza novità non lo dice: rc %d, %s" % (rc, out[-300:])
    # un altro controllo in corso, poi Volta che lavora: nessuno dei due è "hai già l'ultima versione"
    lucchetto = b.casa / ".cache" / "volta" / "mod.lucchetto"
    lucchetto.mkdir(parents=True)
    rc, out = b.beta("aggiorna")
    lucchetto.rmdir()
    if rc != 0 or "Mod: un altro controllo è in corso, riprova fra poco." not in out or "Mod: hai già" in out:
        return "con un altro controllo in corso aggiorna non lo dice: rc %d, %s" % (rc, out[-300:])
    (b.dist / "arturo" / "mods" / "arturo" / "nuovo-del-banco.txt").write_text("nuovo\n", encoding="utf-8")
    b.salva("mod nuovo")
    occupato = b.casa / ".cache" / "volta" / "occupato.json"
    occupato.write_text(json.dumps({"lavori": ["prova"], "da": time.time() * 1000}), encoding="utf-8")
    rc, out = b.beta("aggiorna", VOLTA_ATTESA_OCCUPATO="0")
    occupato.unlink()
    if rc != 0 or "Mod: c'è una versione nuova, ma Volta sta lavorando: riprova fra poco." not in out or "Mod: hai già" in out:
        return "con l'aggiornamento rimandato aggiorna non lo dice: rc %d, %s" % (rc, out[-300:])
    b.release("0.9.2")
    rc, out = b.beta("aggiorna")
    if rc != 0 or "App: scaricata la versione 0.9.2" not in out or "Mod: aggiornato" not in out:
        return "aggiorna non porta app e mod nuovi: rc %d, %s" % (rc, out[-300:])
    if not (b.app_home / "mods" / "arturo" / "nuovo-del-banco.txt").is_file() \
            or not (b.casa / ".cache" / "volta" / "canale" / "app" / "0.9.2" / "herdr-app-macos-aarch64.tar.gz").is_file():
        return "dopo aggiorna il mod o il pacchetto nuovo non ci sono"
    b.release("0.9.3", sha_rotto=True)
    rc, out = b.beta("aggiorna")
    if rc != 1 or "App: lo scarico non è riuscito" not in out or "sha256" not in out:
        return "aggiorna con una release guasta non esce 1: rc %d, %s" % (rc, out[-300:])
    rc, out = b.beta("stato")
    if rc != 1 or "NON VA: lo scarico dell'app non riesce" not in out:
        return "dopo uno scarico fallito stato non lo dice: rc %d, %s" % (rc, out[-300:])
    # il mod segnato come compromesso, e arturo.json rotto: stato non dà il via libera e non manda ad "aggiorna"
    b.release("0.9.3")
    b.beta("aggiorna")
    esiti = b.casa / ".cache" / "volta" / "mod-stato.json"
    buono = esiti.read_text(encoding="utf-8")
    esiti.write_text(json.dumps(dict(json.loads(buono), esito="compromesso", motivo="il mod volta-mod-9 non ha la firma di Volta")), encoding="utf-8")
    rc, out = b.beta("stato")
    if rc != 1 or "NON VA: il mod pubblicato potrebbe essere compromesso" not in out or "volta-mod-9 non ha la firma" not in out \
            or "è a posto" in out or "Per riprovare subito" in out or "volta-beta segnala" not in out:
        return "col mod compromesso stato dà il via libera o un consiglio inutile: rc %d, %s" % (rc, out[-400:])
    esiti.write_text(buono, encoding="utf-8")
    salvato = (b.app_home / "arturo.json").read_text(encoding="utf-8")
    (b.app_home / "arturo.json").write_text(salvato.replace("{", '{"x" 1,', 1), encoding="utf-8")
    rc, out = b.beta("stato")
    if rc != 1 or "NON VA: ~/.config/herdr-app/arturo.json ha un errore alla riga" not in out or "Per riprovare subito" in out or "Correggi il file" not in out:
        return "con arturo.json rotto stato non dice il file da correggere: rc %d, %s" % (rc, out[-400:])
    (b.app_home / "arturo.json").write_text(salvato, encoding="utf-8")
    # segnala: sul repository dei tester, nel browser, senza percorsi della casa
    (b.dati / "gh.log").unlink()
    rc, out = b.beta("segnala", "La", "finestra", "resta", "vuota")
    gh = (b.dati / "gh.log").read_text(encoding="utf-8")
    if rc != 0 or not gh.startswith("issue create --repo %s --web --body " % REPO) or "--title La finestra resta vuota" not in gh:
        return "segnala non apre la segnalazione sul repository dei tester: rc %d, %s" % (rc, gh[:300])
    if str(b.casa) in gh or "App: Volta 0.9.1" not in gh or "Cosa è successo:" not in gh or "Progetti: ~/" not in gh:
        return "il corpo della segnalazione porta percorsi della casa o non porta le versioni: %s" % gh[:400]
    rc, out = b.beta("niente")
    if rc != 2 or "volta-beta stato" not in out:
        return "un comando ignoto non esce 2 con l'uso: rc %d" % rc
    return None


def con_hc(radice: Path, testo: str, documenti: bool) -> Banco:
    b = nuovo(radice)
    bin_ = b.casa / ".local" / "bin"
    bin_.mkdir(parents=True)
    (bin_ / "hc").write_text(testo, encoding="utf-8")
    (bin_ / "hc").chmod(0o755)
    if documenti:
        (b.casa / "Documents" / "ClaudeCode").mkdir(parents=True)
    return b


def vb07(radice: Path) -> str | None:
    # Documenti consentita: core avviato, prova dentro il core col tetto lungo, esito detto, poi Volta si apre
    b = con_hc(radice, HC_CONSENTE, True)
    rc, out = b.installa()
    hc = b.registro("hc")
    if rc != 0 or "VOLTA: le schede di Volta leggono Documenti." not in out or "ATTENZIONE" in out:
        return "con Documenti consentita l'installatore non dice che le schede la leggono: rc %d, %s" % (rc, out[-400:])
    esec = [r for r in hc if r.startswith("exec ")]
    if "server start" not in hc or not esec or hc.index("server start") > hc.index(esec[0]) or not esec[0].startswith("exec --timeout 190 -- "):
        return "il core non si avvia prima della prova, o la prova non ha il tetto lungo: %s" % hc
    if out.index("VOLTA: controllo che le schede") > out.index("VOLTA: apro Volta.") or b.registro("open") != [str(b.app)]:
        return "la prova di Documenti non viene prima dell'apertura di Volta: open %s" % b.registro("open")
    # Documenti negata: avviso nell'ultima riga, pannello File e cartelle aperto, installazione finita lo stesso
    b = con_hc(radice, HC_NEGA, True)
    rc, out = b.installa()
    ultima = out.strip().splitlines()[-1] if out.strip() else ""
    if rc != 0 or "VOLTA OK:" not in out or not ultima.startswith("VOLTA ATTENZIONE: macOS nega Documenti a Herdr Core"):
        return "con Documenti negata l'avviso non chiude l'installazione: rc %d, ultima %r" % (rc, ultima)
    if b.registro("open") != [PANNELLO, str(b.app)]:
        return "con Documenti negata il pannello File e cartelle non si apre prima di Volta: %s" % b.registro("open")
    rc, out = b.beta("documenti", "--attesa", "20")
    if rc != 1 or "no, macOS la nega a Herdr Core" not in out:
        return "volta-beta documenti con Documenti negata non esce 1: rc %d, %s" % (rc, out[-200:])
    # progetti in ~/Progetti: il core non prova Documenti, anche se Documents c'è
    b = con_hc(radice, HC_NEGA, False)
    (b.casa / "Documents").mkdir()
    rc, out = b.installa()
    if rc != 0 or any(r.startswith("exec ") for r in b.registro("hc")) or "ATTENZIONE" in out or PANNELLO in b.registro("open"):
        return "con i progetti in ~/Progetti l'installatore prova Documenti dal core: rc %d, hc %s" % (rc, b.registro("hc"))
    return None


def vb08(radice: Path) -> str | None:
    import socket
    b = con_hc(radice, HC_CORE, True)
    b.finto("open", FINTI["open"] + "env | grep -c '^CLAUDE' >> \"$VB_DATI/open-ambiente.log\"\n")
    scelta = {"CLAUDE_CONFIG_DIR": str(b.casa / ".claude")}
    # il permesso manca all'avvio: avviso, e il rimedio è volta-beta core
    rc, out = b.installa(**DI_CLAUDE, **scelta)
    if rc != 0 or "VOLTA ATTENZIONE: macOS nega Documenti" not in out or "volta-beta core." not in out:
        return "con Documenti negata l'installatore non dà il rimedio del riavvio: rc %d, %s" % (rc, out[-300:])
    if set(b.registro("hc-ambiente")) != {"CLAUDE_CONFIG_DIR"}:
        return "lanciato da Claude, l'installatore chiama hc con %s" % sorted(set(b.registro("hc-ambiente")))
    if set(b.registro("open-ambiente")) != {"1"}:
        return "lanciato da Claude, l'installatore apre Volta con le sue variabili: %s" % b.registro("open-ambiente")
    # la persona dà il permesso a core acceso, con schede aperte: senza --si il core resta
    (b.dati / "permesso").touch()
    (b.dati / "vive").write_text("2", encoding="utf-8")
    (b.dati / "hc.log").unlink()
    rc, out = b.beta("core", **DI_CLAUDE)
    if rc != 3 or "ci sono schede aperte (2)" not in out or "server stop" in b.registro("hc"):
        return "con schede aperte volta-beta core ferma il core senza --si: rc %d, %s" % (rc, out[-300:])
    rc, out = b.beta("core", "--si", **DI_CLAUDE)
    if rc != 0 or "Documenti dalle schede: sì" not in out:
        return "volta-beta core --si non porta il permesso alle schede: rc %d, %s" % (rc, out[-300:])
    # di nuovo negata all'avvio e permesso dato dopo, senza schede: basta rilanciare l'installatore
    (b.dati / "vive").unlink()
    (b.dati / "core").write_text("nega\n", encoding="utf-8")
    rc, out = b.installa(**DI_CLAUDE)
    if rc != 0 or "VOLTA: le schede di Volta leggono Documenti." not in out or "ATTENZIONE" in out:
        return "rilanciato dopo il permesso, l'installatore non riavvia il core: rc %d, %s" % (rc, out[-300:])
    if set(b.registro("hc-ambiente")) - {"CLAUDE_CONFIG_DIR"}:
        return "lanciato da Claude, volta-beta chiama hc con %s" % sorted(set(b.registro("hc-ambiente")))
    # volta_mod.py: ogni hc accende un core spento, quindi anche lui parte pulito
    (b.dati / "hc-ambiente.log").unlink(missing_ok=True)
    (b.dati / "hc.log").unlink()
    b.lancia([sys.executable, b.app_home / "volta_mod.py", "diagnosi"], **DI_CLAUDE)
    b.lancia([sys.executable, b.app_home / "volta_mod.py", "core-aggiorna"], VOLTA_SANDBOX="0", **DI_CLAUDE)
    if not b.registro("hc"):
        return "volta_mod.py diagnosi non chiama hc: la prova non dice niente"
    if b.registro("hc-ambiente"):
        return "lanciato da Claude, volta_mod.py chiama hc con %s" % sorted(set(b.registro("hc-ambiente")))
    # stato riconosce un core partito da Claude. Il socket sta in una cartella corta: macOS si ferma a 104 caratteri
    corta = tempfile.mkdtemp(prefix="vb8", dir="/tmp")
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.bind(corta + "/s")
        s.listen(8)
        rc, out = b.beta("stato", HC_SOCKET=corta + "/s", **DI_CLAUDE)
        if rc != 0 or "NON VA" in out:
            return "con un core pulito stato vede un guasto: rc %d, %s" % (rc, out[-300:])
        (b.dati / "core-di-claude").touch()
        rc, out = b.beta("stato", HC_SOCKET=corta + "/s")
        if rc != 1 or "NON VA: Herdr Core è partito da una sessione di Claude" not in out:
            return "stato non riconosce un core partito da Claude: rc %d, %s" % (rc, out[-300:])
    finally:
        s.close()
        shutil.rmtree(corta, ignore_errors=True)
    return None


def vb05(radice: Path) -> str | None:
    b = nuovo(radice)
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if rc != 0:
        return "l'installazione non riesce: %s" % out[-400:]
    ricevuta = b.casa / "Applications" / "Volta.app.new.json.noindex"
    ricevuta.write_text("{}", encoding="utf-8")
    # ciò che gli aggiornamenti lasciano accanto all'app va via, i file della persona col suo nome no (#8042)
    vicini = [ricevuta.with_name("Volta.app." + n + ".noindex") for n in ("new", "old", "installa", "scarico")]
    for f in vicini:
        f.mkdir()
    personali = [ricevuta.with_name("Volta.app." + n) for n in ("backup", "zip")]
    personali[0].mkdir()
    personali[1].write_text("mio", encoding="utf-8")
    registro = b.casa / "Library" / "Logs" / "volta-mod.log"
    registro.parent.mkdir(parents=True)
    registro.write_text("riga\n", encoding="utf-8")
    registri = [registro.with_name(n) for n in ("volta-mod.1.log", "volta-mod.2.log", "volta-mod.3.log", "volta-core.log")]
    for f in registri:
        f.write_text("riga\n", encoding="utf-8")
    comando = b.casa / ".local" / "bin" / "volta"
    if not comando.is_file():
        return "l'installazione non scrive il comando volta: il caso non prova niente"
    rc, out = b.beta("disinstalla")
    if rc != 1 or "non ho tolto niente" not in out or not b.eseguibile.is_file() or not b.plist.is_file() or not b.app_home.is_dir():
        return "senza --si e senza terminale la disinstallazione parte lo stesso: rc %d, %s" % (rc, out[-300:])
    rc, out = b.beta("disinstalla", "--si")
    if rc != 0 or "VOLTA TOLTA" not in out:
        return "disinstalla --si non esce 0: rc %d, %s" % (rc, out[-400:])
    for p in personali:
        if not p.exists():
            return "la disinstallazione cancella un file della persona: %s" % p.name
    for p in (b.app, ricevuta, *vicini, b.plist, b.casa / ".cache" / "volta", b.casa / ".local" / "bin" / "volta-beta", b.casa / ".local" / "bin" / "herdr-app",
              b.casa / ".local" / "share" / "volta-beta", comando, registro, *registri, b.app_home):
        if p.exists() or p.is_symlink():
            return "dopo la disinstallazione resta %s" % p.name
    tolte = sorted((b.casa / ".config").glob("herdr-app.tolta-*"))
    if len(tolte) != 1 or not (tolte[0] / "arturo.json").is_file() or not (tolte[0] / "keys.json").is_file() or str(tolte[0]) not in out:
        return "la configurazione non è spostata in herdr-app.tolta-<data>: %s" % [t.name for t in tolte]
    for p in (b.casa / ".claude" / "plugins" / "installed_plugins.json", b.casa / ".claude" / "arturo" / "radice", b.casa / ".local" / "bin" / "hc", b.casa / "arturo-plugin" / "bin" / "arturo"):
        if not p.is_file():
            return "la disinstallazione ha tolto %s" % p.relative_to(b.casa)
    if "do app.quit" not in (b.casa / "volta-chiamate.log").read_text(encoding="utf-8").splitlines() or b.registro("launchctl"):
        return "la disinstallazione non chiude l'app, o chiama launchctl nel banco"
    # da capo: l'installatore riparte su una casa ripulita
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if rc != 0 or not b.eseguibile.is_file() or not b.plist.is_file() or b.config().get("chi") != "prova-tester":
        return "dopo la disinstallazione l'installatore non riparte: rc %d, %s" % (rc, out[-400:])
    # un herdr-app di un altro programma resta anche dopo la disinstallazione
    b = nuovo(radice)
    altro = b.casa / "altro-herdr"
    altro.write_text("#!/bin/sh\nexit 7\n", encoding="utf-8")
    altro.chmod(0o755)
    (b.casa / ".local" / "bin").mkdir(parents=True)
    os.symlink(str(altro), str(b.casa / ".local" / "bin" / "herdr-app"))
    altro_volta = b.casa / ".local" / "bin" / "volta"
    altro_volta.write_text("#!/bin/sh\necho Volta.js\n", encoding="utf-8")
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if rc != 0:
        return "l'installazione accanto a un altro herdr-app non riesce: %s" % out[-300:]
    rc, out = b.lancia(["/bin/sh", b.casa / ".local" / "share" / "volta-beta" / "disinstalla.sh", "--si"])
    collegamento = b.casa / ".local" / "bin" / "herdr-app"
    if rc != 0 or not collegamento.is_symlink() or os.readlink(collegamento) != str(altro) or b.app.exists():
        return "la disinstallazione toglie l'herdr-app di un altro programma, o lascia l'app: rc %d" % rc
    if not altro_volta.is_file() or "Volta.js" not in altro_volta.read_text(encoding="utf-8"):
        return "la disinstallazione toglie il comando volta di un altro programma"
    return None


GUIDE = ("volta/beta/GUIDA.md", "volta/beta/README.md")
# gli script da cui la guida prende comandi, percorsi e frasi
FONTI_GUIDA = ("volta/beta/installa.sh", "volta/beta/disinstalla.sh", "volta/beta/volta-beta", "arturo/installa-herdr.sh")
# il primo pezzo di una riga che è un comando da scrivere nel Terminale o in Claude Code
PROGRAMMI = ("gh", "sh", "brew", "xcode-select", "python3", "open", "curl", "git", "/plugin")
# codice che la guida cita senza che gli script lo nominino: il comando di Arturo da non usare per Volta
AMMESSI = ("/segnala",)
# nomi che un tester non deve leggere: persone, macchine, servizi e file interni, numeri di task e di caso
INTERNI = (r"#\d{3,}", r"\b(?:HZ|VM|VB|VS|PB)\d+\b", r"stellakamikaze/volta(?!-beta)", r"tailscale",
           r"macbook", r"volta[- ]celeste", r"herdr-arturo", r"arturo-herdr", r"volta_mod", r"installa-herdr", r"volta-sync",
           r"pubblica-", r"test-volta", r"beta-tester", r"launchagent")
# I nomi privati dell'autore (persone, macchine, azienda, memoria, il database dei task) stanno qui solo come impronte sha256 del
# termine normalizzato, come in tests/igiene.py di Arturo: NFKC, minuscole, solo lettere e cifre. Un nome nuovo
# entra con `python3 tests/igiene.py --impronta < file` dal repository di Arturo, mai in chiaro.
PRIVATI = frozenset((
    "cd71fa4239dac4232ed0f85d682be555798551f732d1cf655f65f86884121fe4", "0b8ba6f88c10056cd2ccca572dc2cfa1f9b5a7bd1500dd1593d755effabeb4c5",
    "238195c30e42765ff5a88b6d855b207dd34958d602d05a94327338cbabb89b1f", "f51ab9d849938a4f1e88903912ccdc17090df2bd9a432adc6aab61ffaf325d82",
    "d5089549ea67f6fd120843d7559c4beb65da6c785512dc7ba8e3b497bcd43e67", "3f781f71e5b52234d218680fe62a51fce5c20b12f9255841b82e3b0628219aff",
    "1a9f445a124c9e63a407e54ff13bc4c2cd05068d174e34eaec7ab1a06acc71ed", "ec8f69a31cf186ac13ebc131ed2c602c8af6b9270235b1329d7ca47e6e98e679",
    "c84ae2ab912bc26b22e566d70ca7cc102ff40bcece20ff0a811d161a1abaaabe", "9b26c65fe33bf161eea7edd9f1e361783a2ee985b8d5036ddc5b6029f957cd0d",
    "42885d9347f0ea78e7d0a2cd4762abe1a5673ac241af632b283c602b1b61f604",
))
# un nome finto, vietato come i veri: i veleni lo scrivono al posto di un nome vero, che resta fuori dal banco
NOME_FINTO = "Zebulone Quarzi"


def impronta(termine: str) -> str:
    t = unicodedata.normalize("NFKC", termine).lower()
    return hashlib.sha256("".join(c for c in t if c.isalnum()).encode("utf-8")).hexdigest()


def riga_privata(testo: str, impronte=PRIVATI | {impronta(NOME_FINTO)}) -> int:
    """La riga del primo nome privato del testo, 0 se non c'è. Il testo si legge a gettoni (tratti di lettere e
    cifre, spezzati fra minuscola e maiuscola e fra lettera e cifra), e ogni finestra di gettoni consecutivi,
    unita, si confronta con le impronte: regge allo spazio in mezzo e al trattino, come igiene.py."""
    t = unicodedata.normalize("NFKC", testo)
    gettoni = []
    for m in re.finditer(r"[^\W_]+", t):
        r = t.count("\n", 0, m.start()) + 1
        gettoni += [(p.lower(), r) for p in re.split(r"(?<=[a-z])(?=[A-Z])|(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", m.group()) if p]
    for i in range(len(gettoni)):
        unito = ""
        for g, _ in gettoni[i:i + 6]:
            unito += g
            if len(unito) > 24:
                break
            if hashlib.sha256(unito.encode("utf-8")).hexdigest() in impronte:
                return gettoni[i][1]
    return 0
TASTI = {"⇧": "shift", "⌃": "ctrl", "⌥": "alt", "↓": "down", "↑": "up", "←": "left", "→": "right"}
# quello che la guida deve dire per forza (handoff del 21/11/2026, "In sospeso")
DOVUTI = ("~/.config/herdr-app.tolta-<data>", "Volta cerca i progetti nella cartella `~/Progetti`", "~/Documents/ClaudeCode", '"Update Volta"', "riaccende il controllo orario",
          "Permessi di macOS", "Consenti", "`volta-beta disinstalla --si`", "Herdr Core", "Privacy e sicurezza > File e cartelle")


def vb06(radice: Path) -> str | None:
    import re
    testi = {}
    for rel in GUIDE:
        f = radice / rel
        if not f.is_file():
            return "VB06: manca %s" % rel
        testi[rel] = f.read_text(encoding="utf-8")
    guida, leggimi = testi[GUIDE[0]], testi[GUIDE[1]]
    fonti = "\n".join((radice / rel).read_text(encoding="utf-8") for rel in FONTI_GUIDA).replace("$HOME/", "~/")
    comando = (radice / "volta" / "beta" / "volta-beta").read_text(encoding="utf-8")
    sotto = set(re.findall(r'argv\[:1\] == \["([a-z]+)"\]', comando))
    if len(sotto) < 4:
        return "VB06: non leggo i sottocomandi di volta-beta: %s" % sorted(sotto)
    # il comando di una riga: quello dell'intestazione dell'installatore, uguale nei due file
    riga = re.search(r"^#   (gh release download .+)$", (radice / "volta" / "beta" / "installa.sh").read_text(encoding="utf-8"), re.M)
    if not riga:
        return "VB06: installa.sh non porta più il comando di una riga nell'intestazione"
    for rel, testo in testi.items():
        if riga.group(1) not in [r.strip() for r in testo.splitlines()]:
            return "%s non porta il comando di una riga dell'installatore" % rel
    tasti = json.loads((radice / "arturo" / "keys.json").read_text(encoding="utf-8")).get("global") or {}
    for rel, testo in testi.items():
        # ogni pezzo di codice citato: le righe dei blocchi e i tratti fra accenti gravi
        blocchi = re.findall(r"```[a-z]*\n(.*?)```", testo, re.S)
        citati = [r.strip() for b in blocchi for r in b.splitlines() if r.strip()]
        citati += re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", testo, flags=re.S))
        for c in citati:
            pezzi = c.split()
            if pezzi[0] in ("volta-beta", "~/.local/bin/volta-beta"):
                if len(pezzi) > 1 and pezzi[1] not in sotto:
                    return "%s cita `%s`, ma volta-beta non ha il comando %s" % (rel, c, pezzi[1])
                if any(p.startswith("--") and '"%s"' % p not in comando for p in pezzi[2:]):
                    return "%s cita `%s` con un'opzione che volta-beta non conosce" % (rel, c)
            elif pezzi[0] in PROGRAMMI:
                if c not in fonti:
                    return "%s cita il comando `%s`, che gli script non nominano" % (rel, c)
            elif c.startswith("~/"):
                sopra, _, nome = c.rpartition("/")
                if c not in fonti and not (sopra in fonti and re.search(r"(?<![\w.-])%s(?![\w-])" % re.escape(nome), fonti)):
                    return "%s cita il percorso `%s`, che gli script non nominano" % (rel, c)
            elif c not in fonti and c not in AMMESSI:
                return "%s cita `%s`, che gli script non nominano" % (rel, c)
        # i tasti: ognuno sta nei tasti che l'installatore mette
        for t in re.findall(r"⌘[⇧⌃⌥]*[A-Z↓↑←→]", testo):
            nome = "-".join(["cmd"] + [TASTI.get(x, x.lower()) for x in t[1:]])
            if nome not in tasti:
                return "%s cita il tasto %s, che arturo/keys.json non ha (%s)" % (rel, t, nome)
        for schema in INTERNI:
            trovato = re.search(schema, testo, re.I)
            if trovato:
                return "%s porta un nome interno: %r" % (rel, trovato.group(0))
        privata = riga_privata(testo)
        if privata:
            return "%s porta un nome privato alla riga %d" % (rel, privata)
        # la forma: virgolette dritte, niente lineetta lunga, niente punto e virgola fuori dal codice
        prosa = re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", testo, flags=re.S))
        for segno in "“”«»—;":
            if segno in prosa:
                return "%s porta il segno %r fuori dal codice" % (rel, segno)
        if re.search(r"\b(?:e|piu|puo|cioe|perche|gia|cosi)'(?!\w)", prosa, re.I):
            return "%s porta un apostrofo al posto di un accento" % rel
    # la guida dice tutto quello che deve: i quattro comandi, i tasti presi, le frasi dovute, i numeri veri
    for s in sorted(sotto):
        if "`volta-beta %s`" % s not in guida or "`volta-beta %s`" % s not in leggimi:
            return "guida o README non citano `volta-beta %s`" % s
    for t in ("⌘T", "⌘W", "⌘N"):
        if t not in guida:
            return "la guida non dice che Volta prende %s" % t
    for d in DOVUTI:
        if d not in guida:
            return "la guida non dice più: %s" % d
    # quello che il mod fa sta sotto "Funziona": la guida diceva che le note e l'unione non c'erano (12/12/2026)
    funziona, _, manca = guida.partition("\nFunziona:\n")[2].partition("\nNon c'è in questa versione:\n")
    manca = manca.partition("\n\nTre automatismi")[0]
    for voce in ("⌘⇧N", "⌘⇧E", '"Unisci a…"', '"Cerca doppioni"'):
        if voce not in funziona or voce in manca:
            return "la guida non mette %s fra quello che funziona" % voce
    minimo = re.search(r"^ARTURO_MINIMO=(\S+)$", fonti, re.M)
    if not minimo or any("Arturo, versione %s o successiva" % minimo.group(1) not in t and "Arturo %s o successivo" % minimo.group(1) not in t
                         for t in testi.values()):
        return "guida o README non dicono la versione minima di Arturo dell'installatore (%s)" % (minimo.group(1) if minimo else "non letta")
    mod = (radice / "arturo" / "volta_mod.py").read_text(encoding="utf-8")
    fascia = re.search(r"^FASCIA_APP = \((\d+), (\d+)\)", mod, re.M)
    fermo = re.search(r"^FERMO_APP = (\d+) \* 60\b", mod, re.M)
    if not fascia or not fermo:
        return "VB06: non leggo FASCIA_APP e FERMO_APP in arturo/volta_mod.py"
    if "fra le %s e le %s" % fascia.groups() not in guida or "fermo da %s minuti" % fermo.group(1) not in guida:
        return "la guida non dice il riavvio notturno vero: fra le %s e le %s, fermo da %s minuti" % (fascia.groups() + (fermo.group(1),))
    return None


FUTURO = "from __future__ import annotations\n"


def vb09(radice: Path) -> str | None:
    testo = (radice / "volta" / "beta" / "installa.sh").read_text(encoding="utf-8")
    m = re.search(r"^FIRMATARI_VOLTA='([^']*)'$", testo, re.M)
    vere = [r for r in (RADICE / "arturo" / "firme" / "volta.allowed_signers").read_text(encoding="utf-8").splitlines()
            if r.strip() and not r.startswith("#")]
    if not m or m.group(1).splitlines() != vere:
        return "FIRMATARI_VOLTA di installa.sh non è uguale a arturo/firme/volta.allowed_signers"
    # la punta di main più avanti del tag, senza firma: il suo volta_mod.py non gira
    b = nuovo(radice)
    segno = b.dati / "codice-non-firmato"
    script = b.dist / "arturo" / "volta_mod.py"
    script.write_text(script.read_text(encoding="utf-8").replace(FUTURO, FUTURO + "open(%r, 'w').close()\n" % str(segno), 1), encoding="utf-8")
    g(b.dist, "add", "-A")
    g(b.dist, "commit", "-q", "-m", "un commit senza tag")
    rc, out = b.installa(VOLTA_BETA_NON_APRIRE="1")
    if segno.exists() or rc != 0:
        return "l'installatore esegue la punta di main invece del tag firmato: rc %d, %s" % (rc, out[-300:])
    # ogni tag più alto con una firma che non va ferma tutto
    altra = b.dati / "chiave-altra"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "altra", "-f", str(altra)], check=True)
    ssh = ("-c", "gpg.format=ssh", "-c", "user.signingkey=")
    for nome, fai in (
            ("firmato da un'altra chiave", lambda d: g(d, *ssh[:3], ssh[3] + str(altra), "tag", "-s", "-m", "volta-mod-99", "volta-mod-99")),
            ("senza firma", lambda d: g(d, "tag", "-a", "-m", "volta-mod-99", "volta-mod-99")),
            ("leggero", lambda d: g(d, "tag", "volta-mod-99")),
            ("firmato e ripubblicato con un altro nome", lambda d: g(d, "update-ref", "refs/tags/volta-mod-99", g(d, "rev-parse", "refs/tags/volta-mod-1")))):
        b = nuovo(radice)
        script = b.dist / "arturo" / "volta_mod.py"
        script.write_text(script.read_text(encoding="utf-8").replace(FUTURO, FUTURO + "open(%r, 'w').close()\n" % str(segno), 1), encoding="utf-8")
        g(b.dist, "add", "-A")
        g(b.dist, "commit", "-q", "-m", "seconda versione")
        fai(b.dist)
        rc, out = b.installa()
        if rc != 1 or "il mod volta-mod-99 non ha la firma di Volta" not in out or segno.exists():
            return "un tag %s passa: rc %d, codice eseguito %s, %s" % (nome, rc, segno.exists(), out[-200:])
        if b.niente():
            return "dopo un tag %s: %s" % (nome, b.niente())
    # senza un tag non si ripiega sul ramo
    b = nuovo(radice)
    g(b.dist, "tag", "-d", "volta-mod-1")
    rc, out = b.installa()
    if rc != 1 or "non trovo un mod pubblicato" not in out:
        return "senza un tag del mod l'installatore va avanti: rc %d, %s" % (rc, out[-200:])
    return None


PROVE = {"VB01": vb01, "VB02": vb02, "VB03": vb03, "VB04": vb04, "VB05": vb05, "VB06": vb06, "VB07": vb07, "VB08": vb08, "VB09": vb09}

# (caso, file, testo giusto, testo rotto): il caso deve uscire rosso sulla copia rotta
VELENI = [
    ('VB05', 'volta/beta/disinstalla.sh', 'for resto in "$app.new.noindex" "$app.new.json.noindex" "$app.old.noindex" "$app.installa.noindex" "$app.scarico.noindex"; do', 'for resto in "$app".*; do'),
    ('VB05', 'volta/beta/disinstalla.sh', ' "$app.old.noindex"', ''),
    ('VB09', 'volta/beta/installa.sh', 'clone --quiet --depth 1 --branch "$tag"', 'clone --quiet --depth 1 --branch "$ramo"'),
    ('VB09', 'volta/beta/installa.sh', '  if [ "$firma_ok" != 1 ]; then', '  if false; then'),
    ('VB09', 'volta/beta/installa.sh', ' && [ "$dentro" = "$tag" ]', ''),
    ('VB09', 'volta/beta/installa.sh', 'verify-tag "$tag" >/dev/null 2>&1 </dev/null; then', 'verify-tag "$tag" >/dev/null 2>&1 </dev/null || true; then'),
    ('VB09', 'volta/beta/installa.sh', 'volta-firma namespaces="git" ssh-ed25519 AAAA', 'volta-firma namespaces="git" ssh-ed25519 BAAA'),
    ('VB08', 'arturo/volta_mod.py', 'if __name__ == "__main__":\n    senza_claude()', 'if __name__ == "__main__":'),
    ('VB08', 'volta/beta/installa.sh', '      [ "$v" = CLAUDE_CONFIG_DIR ] || unset "$v"', '      :'),
    ('VB08', 'volta/beta/installa.sh', '      [ "$v" = CLAUDE_CONFIG_DIR ] || unset "$v"', '      unset "$v"'),
    ('VB08', 'volta/beta/installa.sh', ' && "$py" "$casa_beta/volta-beta" core --attesa 180 >/dev/null 2>&1 </dev/null; then', ' && false; then'),
    ('VB08', 'volta/beta/volta-beta', 'if __name__ == "__main__":\n    senza_claude()', 'if __name__ == "__main__":'),
    ('VB08', 'volta/beta/volta-beta', '    if vive != 0 and "--si" not in argv:', '    if False:'),
    ('VB08', 'volta/beta/volta-beta', '[hc, "server", "stop"]', '[hc, "server", "restart"]'),
    ('VB08', 'volta/beta/volta-beta', '    if s["core_di_claude"]:', '    if False:'),
    ('VB07', 'volta/beta/installa.sh', '  if [ "$documenti" = 1 ]; then\n    hc=', '  if false; then\n    hc='),
    ('VB07', 'volta/beta/installa.sh', '      "$hc" server start >/dev/null', '      : server start >/dev/null'),
    ('VB07', 'volta/beta/installa.sh', 'documenti --attesa 180 2>&1', 'documenti 2>&1'),
    ('VB07', 'volta/beta/installa.sh', '        1)\n          avviso=', '        9)\n          avviso='),
    ('VB07', 'volta/beta/installa.sh', '            || open "x-apple.systempreferences:', '            || echo "x-apple.systempreferences:'),
    ('VB07', 'volta/beta/installa.sh', '  [ -z "$avviso" ] || say "$avviso"', '  :'),
    ('VB07', 'volta/beta/volta-beta', '    return 0 if d["ok"] is True else 1 if d["ok"] is False else 3', '    return 3'),
    ('VB07', 'volta/beta/volta-beta', '"--timeout", str(min(attesa + 10, 600)), ', ''),
    ("VB04", "volta/beta/volta-beta", 'if NEGATO in out:', 'if False:'),
    ("VB06", "volta/beta/GUIDA.md", "Privacy e sicurezza > File e cartelle, accendi", "Privacy e sicurezza, accendi"),
    ('VB03', 'volta/beta/installa.sh', '"~/"*) PROJECTS_BASE=$HOME/${PROJECTS_BASE#"~/"} ;; esac', 'esac'),
    ('VB03', 'volta/beta/installa.sh', 'print("ok" if os.path.isfile(os.path.join(casa, ".claude", "bin", "arturo")) else "assente")', 'print("assente")'),
    ('VB01', 'volta/beta/installa.sh', 'if [ "$sistema" != mac-arm ]; then', 'if [ "$sistema" = nessuno ]; then'),
    ('VB01', 'volta/beta/installa.sh', '  elif ! gh auth status >/dev/null 2>&1; then', '  elif false; then'),
    ('VB01', 'volta/beta/installa.sh', '  elif ! gh api "repos/$repo" --jq .full_name >/dev/null 2>&1; then', '  elif false; then'),
    ('VB01', 'volta/beta/installa.sh', '  if ! command -v claude >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/claude" ]; then', '  if false; then'),
    ('VB01', 'volta/beta/installa.sh', 'elif numeri(versione) < numeri(sys.argv[1]):', 'elif False:'),
    ('VB01', 'volta/beta/installa.sh', '    print("ok" if r and os.path.isfile(os.path.join(r, "bin", "arturo")) else "senza-radice")', '    print("ok")'),
    ('VB01', 'volta/beta/installa.sh', '  if [ "$mancano" != 0 ]; then', '  if false; then'),
    ('VB01', 'volta/beta/installa.sh', '    manca "gli strumenti da riga di comando di Apple (portano git e python3)" "xcode-select --install"\n', ''),
    ('VB01', 'volta/beta/installa.sh', '      assente) manca "il plugin Arturo di Claude Code"', '      assente) : "il plugin Arturo di Claude Code"'),
    ('VB02', 'volta/beta/installa.sh', 'codesign --verify --deep --strict -R="$REQUISITO" "$lavoro/Volta.app"', 'codesign --verify --deep --strict "$lavoro/Volta.app"'),
    ('VB02', 'volta/beta/installa.sh', '  REQUISITO=$(cat "$fonte/$REQUISITO_FILE")\n',
     '  REQUISITO=\'identifier "org.stellakamikaze.volta-celeste" and certificate leaf = H"ab7b0dbe5ae84b0ed9bb6532ea1ef3a82402eaba"\'\n'),
    ('VB02', 'volta/beta/installa.sh', '  cp "$fonte/arturo/firme/volta.allowed_signers" "$fonte/$REQUISITO_FILE" "$app_home/firme/"\n', ''),
    ('VB02', 'volta/beta/installa.sh', '    xattr -dr com.apple.quarantine "$lavoro/Volta.app" 2>/dev/null || true\n', ''),
    ('VB02', 'volta/beta/installa.sh', '"ripresa": "spenta", ', ''),
    ('VB02', 'volta/beta/installa.sh', '"congedo": "spento", ', ''),
    ('VB02', 'volta/beta/installa.sh', '"chi": chi,', '"chi": "ada",'),
    ('VB02', 'volta/beta/installa.sh', '"app_canale": (Path(sys.argv[1]) / "canale").as_uri()', '"app_canale": str(Path(sys.argv[1]) / "canale")'),
    ('VB02', 'volta/beta/installa.sh', 'ARTURO_HERDR_PLUGIN=1 ARTURO_HERDR_PROGRAMMA', 'ARTURO_HERDR_PLUGIN=0 ARTURO_HERDR_PROGRAMMA'),
    ('VB02', 'volta/beta/installa.sh', 'ARTURO_HERDR_PROGRAMMA="$eseguibile" ', ''),
    ('VB02', 'volta/beta/installa.sh', 'attiva "$sorgente" --ramo "$ramo"', 'attiva "$sorgente"'),
    ('VB02', 'volta/beta/installa.sh', '  controllo=$("$py" "$app_home/volta_mod.py" controlla --forza 2>&1 </dev/null) || {', '  controllo=$(true) || {'),
    ('VB02', 'volta/beta/installa.sh', '  ln -sf "$casa_beta/volta-beta" "$HOME/.local/bin/volta-beta"\n', ''),
    ('VB02', 'volta/beta/installa.sh', 'if curl -fsSL "$releases/core/install.sh"', 'if curl -fsSL "https://releases.herdr.dev/core/install.sh"'),
    ('VB02', 'volta/beta/installa.sh', '  trap \'rm -rf "$fonte" "$lavoro"\' EXIT\n', ''),
    ('VB02', 'volta/beta/installa.sh', '    ln -s "$eseguibile" "$collegamento"\n', '    :\n'),
    ('VB02', 'volta/beta/installa.sh', '    open "$app" || say', '    open "$app"; open "$app" || say'),
    ('VB02', 'arturo/installa-herdr.sh', 'if [ -n "$programma" ] && ! controlla_nuovo; then', 'if false; then'),
    ('VB03', 'volta/beta/installa.sh', '  if [ -x "$eseguibile" ]; then\n    versione=', '  if false; then\n    versione='),
    ('VB03', 'volta/beta/installa.sh', '{"se_manca": {', '{"metti": {'),
    ('VB03', 'volta/beta/installa.sh', '    if [ -n "$base" ]; then PROJECTS_BASE=$base\n', '    if false; then PROJECTS_BASE=$base\n'),
    ('VB02', 'volta/beta/installa.sh', '    else PROJECTS_BASE=$HOME/Progetti; fi', '    else PROJECTS_BASE=$HOME/Documents/ClaudeCode; fi'),
    ('VB02', 'volta/beta/installa.sh', '  export PROJECTS_BASE\n', ''),
    ('VB03', 'volta/beta/installa.sh', 'scritto=$(tar -xzf "$pacco" -C "$lavoro" 2>&1) ||', 'tar -xzf "$pacco" -C "$lavoro"; false &&'),
    ('VB03', 'volta/beta/installa.sh', '  if [ "$rc" = 3 ]; then', '  if false; then'),
    ('VB02', 'volta/beta/installa.sh', '    elif [ -d "$HOME/Documents/ClaudeCode" ]; then', '    elif false; then'),
    ('VB02', 'volta/beta/installa.sh', '    if [ "$documenti" = 1 ]; then', '    if true; then'),
    ('VB02', 'volta/beta/installa.sh', '    "$HOME/Documents"|"$HOME/Documents/"*) documenti=1 ;;', '    "$HOME/Documenti"*) documenti=1 ;;'),
    ('VB04', 'volta/beta/volta-beta', '    if base is not None and base != documenti and documenti not in base.parents:', '    if False:'),
    ('VB04', 'volta/beta/volta-beta', '"Progetti: %s" % (tilde(s["progetti"])', '"Progetti: %s" % ((s["progetti"])'),
    ('VB06', 'volta/beta/GUIDA.md', 'Volta cerca i progetti nella cartella `~/Progetti`', 'Volta cerca i progetti nella cartella `~/Documents/ClaudeCode`'),
    ('VB03', 'volta/beta/installa.sh', '      say "  $firma"\n      exit 1\n', '      say "  $firma"\n'),
    ('VB03', 'volta/beta/installa.sh', '  if [ ! -e "$collegamento" ] && [ ! -L "$collegamento" ]; then', '  if true; then'),
    ('VB03', 'volta/beta/installa.sh', ' && [ ! -x "$HOME/.local/bin/herdr-core" ]; then', '; then'),
    ('VB03', 'volta/beta/installa.sh', '  if [ "${VOLTA_BETA_NON_APRIRE:-0}" != 1 ]; then', '  if true; then'),
    ('VB04', 'volta/beta/volta-beta', '    print("Volta è a posto." if not g else consiglio(s))\n    return 1 if g else 0', '    print("Volta è a posto." if not g else consiglio(s))\n    return 0'),
    ('VB04', 'volta/beta/volta-beta', '    if not s["orario"]["acceso"]:', '    if False:'),
    ('VB04', 'volta/beta/volta-beta', '    if not s["arturo"]["radice"]:', '    if False:'),
    ('VB04', 'volta/beta/volta-beta', '    if s["scarico"].get("esito") == "errore":', '    if False:'),
    ('VB04', 'volta/beta/volta-beta', '    if rc != 0 or esito == "errore":\n        rosso = True', '    if False:\n        rosso = True'),
    ('VB04', 'volta/beta/volta-beta', '    elif riga.startswith("AGGIORNATO"):', '    elif False:'),
    ('VB04', 'volta/beta/volta-beta', '        corpo += [r for r in righe(s) if not r.startswith("Arturo:")]', '        corpo += righe(s)'),
    ('VB04', 'volta/beta/volta-beta', '"--web", ', ''),
    ('VB04', 'volta/beta/volta-beta', '        comando += ["--title", titolo]', '        pass'),
    ('VB04', 'volta/beta/volta-beta', '    print(__doc__.strip())\n    return 2', '    print(__doc__.strip())\n    return 0'),
    ('VB04', 'volta/beta/volta-beta', '    if s["mod"]["esito"] == "compromesso":\n        g.append', '    if False:\n        g.append'),
    ('VB04', 'volta/beta/volta-beta', '    if s["mod"]["esito"] == "compromesso":\n        return', '    if False:\n        return'),
    ('VB04', 'volta/beta/volta-beta', '    if s["config_rotta"]:\n        g.append', '    if False:\n        g.append'),
    ('VB04', 'volta/beta/volta-beta', '    elif riga.startswith("RIMANDATO"):', '    elif False:'),
    ('VB04', 'volta/beta/volta-beta', '    elif riga.startswith("OCCUPATO"):', '    elif False:'),
    ('VB05', 'volta/beta/disinstalla.sh', 'if [ "$si" != 1 ]; then', 'if false; then'),
    ('VB05', 'volta/beta/disinstalla.sh', '  if [ -e "$resto" ]; then rm -rf "$resto"; fi', '  :'),
    ('VB05', 'volta/beta/disinstalla.sh', 'if [ -L "$collegamento" ] && [ "$(readlink "$collegamento")" = "$eseguibile" ]; then rm -f "$collegamento"; fi', 'if [ -L "$collegamento" ]; then rm -f "$collegamento"; fi'),
    ('VB05', 'volta/beta/disinstalla.sh', '  mv "$app_home" "$dove"', '  rm -rf "$app_home"'),
    ('VB05', 'volta/beta/disinstalla.sh', 'if [ -d "$HOME/.cache/volta" ]; then rm -rf "$HOME/.cache/volta"; tolti="$tolti gli scarichi,"; fi', ':'),
    ('VB05', 'volta/beta/disinstalla.sh', '  "$eseguibile" do app.quit >/dev/null 2>&1 </dev/null || true', '  :'),
    ('VB05', 'volta/beta/disinstalla.sh', '"$py" "$app_home/volta_mod.py" disattiva >/dev/null', '"$py" "$app_home/volta_mod.py" stato >/dev/null'),
    ('VB05', 'volta/beta/disinstalla.sh', 'rm -rf "$HOME/.local/share/volta-beta"', ':'),
    ('VB05', 'volta/beta/disinstalla.sh', '"$HOME/Library/Logs/volta-mod.log" ', ''),
    ('VB05', 'volta/beta/disinstalla.sh', '"$HOME/Library/Logs/volta-mod.3.log" ', ''),
    ('VB05', 'volta/beta/disinstalla.sh', ' "$HOME/Library/Logs/volta-core.log"', ''),
    ('VB05', 'volta/beta/disinstalla.sh', 'if grep -qF "$segno_comando" "$HOME/.local/bin/volta" 2>/dev/null; then', 'if false; then'),
    ('VB05', 'volta/beta/disinstalla.sh', 'if grep -qF "$segno_comando" "$HOME/.local/bin/volta" 2>/dev/null; then', 'if true; then'),
    ('VB05', 'volta/beta/disinstalla.sh', 'rm -f "$HOME/.local/bin/volta-beta"', ':'),
    ('VB05', 'volta/beta/disinstalla.sh', 'if [ -d "$app" ]; then rm -rf "$app"; tolti="$tolti l\'app,"; fi', ':'),
    ('VB06', 'volta/beta/volta-beta', '    if argv[:1] == ["segnala"]:', '    if argv[:1] == ["segnalazione"]:'),
    ('VB06', 'volta/beta/GUIDA.md', '`volta-beta core --si`', '`volta-beta core --certo`'),
    ('VB06', 'arturo/keys.json', '"cmd-n": "arturo.compito"', '"cmd-m": "arturo.compito"'),
    ('VB06', 'arturo/volta_mod.py', 'FASCIA_APP = (2, 6)', 'FASCIA_APP = (1, 5)'),
    ('VB06', 'volta/beta/installa.sh', 'ARTURO_MINIMO=0.2.20', 'ARTURO_MINIMO=0.2.21'),
    ('VB06', 'volta/beta/installa.sh', '"xcode-select --install"', '"xcode-select --reset"'),
    ('VB06', 'volta/beta/README.md', '--pattern installa.sh --output - | sh', '--pattern installa.sh | sh'),
    ('VB06', 'volta/beta/README.md', '| `volta-beta segnala` | ', '| `volta-beta scrivi` | '),
    ('VB06', 'volta/beta/GUIDA.md', '~/.config/herdr-app.tolta-<data>', '~/.config/volta.tolta-<data>'),
    ('VB06', 'volta/beta/GUIDA.md', 'Ogni ora Volta cerca', 'Ogni ora (#6217) Volta cerca'),
    ('VB06', 'volta/beta/GUIDA.md', 'Volta gira sopra Herdr e', 'Volta gira sopra Herdr, come da ' + NOME_FINTO + ', e'),
    ('VB06', 'volta/beta/GUIDA.md', 'Volta gira sopra Herdr e', 'Volta gira sopra Herdr, come su ' + NOME_FINTO.split()[0].lower() + '-' + NOME_FINTO.split()[1] + ', e'),
    ('VB06', 'volta/beta/GUIDA.md', '- le note sulla finestra: ⌘⇧N ne scrive una, ⌘⇧E apre l\'elenco.\n', ''),
    ('VB06', 'volta/beta/GUIDA.md', 'fermo da 30 minuti', 'fermo da 10 minuti'),
    ('VB06', 'volta/beta/GUIDA.md', '| `volta-beta aggiorna` | ', '| `volta-beta rinnova` | '),
    ('VB06', 'volta/beta/GUIDA.md', 'non seguirlo. Quell\'avviso', 'non seguirlo — quell\'avviso'),
    ('VB06', 'volta/beta/GUIDA.md', '"Update Volta"', '"Aggiorna"'),
    ('VB06', 'volta/beta/GUIDA.md', 'cambia la voce `base` nel file `~/.config/herdr-app/arturo.json`', 'cambia la voce `base` nel file `~/.config/herdr-app/volta.json`'),
    ('VB06', 'volta/beta/GUIDA.md', 'per esempio ⌘K per', 'per esempio ⌘Y per'),
    ('VB06', 'volta/beta/GUIDA.md', 'Nessun altro comando riaccende il controllo orario.\n', ''),
]


def gira(radice: Path, casi: list) -> dict:
    esiti = {}
    for caso in casi:
        prima = set(Path(tempfile.gettempdir()).glob("banco-beta-*"))
        try:
            esiti[caso] = PROVE[caso](radice)
        except Exception as e:  # noqa: BLE001 un caso che si rompe è rosso, col motivo
            esiti[caso] = "%s: %s" % (type(e).__name__, str(e)[:300])
        for t in set(Path(tempfile.gettempdir()).glob("banco-beta-*")) - prima:
            shutil.rmtree(t, ignore_errors=True)
    return esiti


def copia(radice: Path, dove: Path) -> Path:
    shutil.copytree(radice / "arturo", dove / "arturo", ignore=shutil.ignore_patterns("__pycache__", "node_modules", "cache", ".git"))
    shutil.copytree(radice / "volta" / "beta", dove / "volta" / "beta")
    return dove


def avvelena() -> int:
    rossi = 0
    for caso, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory(prefix="veleno-beta-") as tmp:
            radice = copia(RADICE, Path(tmp) / "repo")
            testo = (radice / rel).read_text(encoding="utf-8")
            assert testo.count(giusto) == 1, "veleno %s: il testo da rompere c'è %d volte in %s: %r" % (caso, testo.count(giusto), rel, giusto[:60])
            (radice / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
            motivo = gira(radice, [caso])[caso]
            if not motivo:
                print("VELENO %s NON ATTACCA: %r in %s" % (caso, giusto[:70], rel))
                return 1
            print("VELENO %s ROSSO: %s" % (caso, motivo[:120]))
            rossi += 1
    print("VELENI_ROSSI=%d veleni=%d" % (rossi, len(VELENI)))
    return 0


def main() -> int:
    if sys.platform != "darwin":
        print("volta-beta: banco saltato, l'installazione dei tester è solo per il Mac")
        return 0
    if "--avvelena" in sys.argv:
        return avvelena()
    senza = [v for v in VELENI if (RADICE / v[1]).read_text(encoding="utf-8").count(v[2]) != 1]
    esiti = gira(RADICE, CASI)
    for caso, motivo in esiti.items():
        if motivo:
            print("ROSSO %s %s" % (caso, motivo))
    for v in senza:
        print("ROSSO %s veleno senza testo da rompere: %r in %s" % (v[0], v[2][:60], v[1]))
    verdi = sum(1 for m in esiti.values() if not m)
    print("volta-beta: %d/%d casi verdi" % (verdi, len(CASI)))
    return 0 if verdi == len(CASI) and not senza else 1


if __name__ == "__main__":
    sys.exit(main())
