#!/usr/bin/env python3
"""volta_mod: il mod `arturo` di Volta si aggiorna da solo da un repository git.

La fonte è la cartella `arturo/` di questo repository: mods/arturo, layouts, themes, firme e i lanciatori.
Dal 21/11/2026 (#6244) arriva solo dal tag annotato `volta-mod-<N>` più alto, firmato SSH: lo mette
volta/dirama.py sul ramo `volta`. Ogni macchina ne tiene un clone leggero in ~/.cache/volta/mod-git, lo
verifica con firme/volta.allowed_signers della copia già installata e lo confronta con il mod installato in
~/.config/herdr-app/mods/arturo (file VERSIONE). Un push sul ramo senza tag non arriva più alle macchine.

  python3 volta_mod.py controlla [--forza]  scarica, controlla e installa se c'è una versione nuova; --forza
                                           non aspetta le ore di un mod installato a mano (volta/dirama.py) e
                                           riprova una versione già bocciata dal controllo
  python3 volta_mod.py installa --da DIR    installa da una cartella `arturo/` locale (prove, /setup)
  python3 volta_mod.py attiva URL [--ramo R]  scrive la sorgente in arturo.json e mette il controllo orario
  python3 volta_mod.py disattiva            toglie il controllo orario e mette "manuale": `attiva URL` riaccende
  python3 volta_mod.py automatico | manuale   accende o spegne il controllo, la sorgente resta
  python3 volta_mod.py config               scrive in arturo.json le voci lette da stdin, per gli installatori (cmd_config)
  python3 volta_mod.py stato                l'ultimo esito, in JSON (anche immagini, core, plugin, app e dove sta Arturo)
  python3 volta_mod.py immagini             copia le immagini dei progetti nella cartella dell'app
  python3 volta_mod.py programmi [--subito] il giro di core, plugin e app, come lo fa il sistema
  python3 volta_mod.py specchio             porta l'ultima release dell'app nello specchio locale (app_specchio)
  python3 volta_mod.py prove [--chiudi]     i core di prova rimasti accesi (HC_SESSION che comincia per hzp); --chiudi li chiude
  python3 volta_mod.py diagnosi [--uscita DIR]  archivio zip per capire un guasto: versioni, stati, registro e log,
                                           senza testi né segreti (di serie sulla Scrivania); anche `volta diagnosi`
  python3 volta_mod.py log                  ruota i log dei LaunchAgent oltre LOG_MAX e dice dove stanno i log
  python3 volta_mod.py --prova              esce 0: lo usa la copia vecchia prima di sostituirsi

Perché sta fuori dalla cartella del mod (in ~/.config/herdr-app/volta_mod.py): lo lanciano il mod,
all'apertura e ogni ora, e un'attività del sistema ogni ora. Un mod rotto non blocca così il proprio
aggiornamento.

Regole:
  - acceso solo se arturo.json ha `mod_sorgente` e `mod_modo` non è "manuale";
  - la versione è l'impronta git della cartella `arturo/` (non cambia quando il ramo viene ribasato);
  - il tag si verifica prima di prendere i file (scarica(), verifica_tag() copiata da Arturo). Un tag leggero,
    un nome scritto dentro il tag diverso dal ref, una chiave fuori elenco, un N più basso di quello già
    installato (mod-tag.json nella cache) o lo stesso N con un altro oggetto danno esito "compromesso": il
    mod resta quello installato e il piede lo dice. Si ricontrolla a ogni giro. Una verifica che non parte
    (git o OpenSSH vecchi) è un errore, non una compromissione. Una chiave nuova entra solo dentro un mod
    firmato da una chiave già in elenco;
  - la copia nuova passa `herdr-app check` prima dello scambio: se è rossa resta il mod di prima, e
    quella versione non si riprova per RIPROVA_RIFIUTATA ore, salvo con un'app diversa da quella che l'ha
    bocciata (`rifiutata_app`) o con --forza. Un controllo che non è girato (herdr-app
    assente, timeout, Volta che non risponde) non è un rifiuto: è un errore, e si riprova al giro dopo;
  - lo scambio è una rinomina; il mod di prima resta in volta-mod/prima/. Se il sistema rifiuta la
    rinomina (Windows, file in uso) i file si sostituiscono uno alla volta, main.js e poi VERSIONE per
    ultimi; se la copia si rompe a metà torna il mod di prima;
  - un mod installato a mano con `installa --da` resta TENUTA_LOCALE ore, poi torna quello del repo;
  - keys.json e arturo.json sono della persona: non si toccano. Un arturo.json che non si legge è un errore
    con la riga, non "spento": attiva, disattiva, manuale e automatico ne lasciano una copia e si fermano;
  - a ogni controllo e a ogni `installa --da` la telemetria di Herdr si spegne in settings.json se il file
    non dice niente (telemetria(), #5932): le app di prima la tenevano accesa e mandavano i dati a
    telemetry.herdr.dev. Un valore scritto dalla persona resta;
  - nello stesso punto, una volta sola per computer, l'interlinea 1,2 e il contrasto minimo 4,5 dei terminali
    vanno in settings.json se la persona non li ha scelti (leggibilita(), #7503);
  - senza rete o senza accesso al repo l'esito va in mod-stato.json, e il mod lo dice dopo un giorno;
  - a ogni controllo e a ogni `installa --da` le immagini dei progetti (i WebP di
    ~/.claude/data/volta-immagini) si copiano in ~/.config/herdr-app/immagini, dove il mod le apre con
    image("immagini/<slug>.webp"). Si copiano solo le nuove e le cambiate, e si tolgono quelle sparite
    dalla fonte; senza fonte, o con la fonte vuota, non si tocca niente. Una copia che non riesce va in
    immagini-stato.json e non ferma l'aggiornamento del mod. `volta_mod.py immagini` la lancia da sola;
  - se arturo.json ha `immagini_genera` (un argv), ogni controllo lancia quel generatore staccato, senza
    aspettarlo: fa le immagini dei progetti nuovi, e la copia del giro dopo le porta nell'app. La voce sta
    su una macchina sola; l'esito del lancio va in immagini-genera.json;
  - quando lo lancia il sistema (LaunchAgent, attività `controlla --sistema`) aggiorna anche core, plugin
    e app (programmi(), 12/11/2026): core e plugin ogni ora, l'app di notte a computer fermo.
    Dal mod no: un `hc update` o un riavvio dell'app fermerebbero la finestra che lo chiede;
  - nello stesso giro orario la copia di Arturo che il mod legge (`radice` di arturo.json, come
    arturo-herdr) va avanti con un fast-forward, solo se è pulita: un file tracciato modificato, un commit
    suo, un HEAD staccato o un ramo senza remoto la lasciano com'è (esito "ferma"). ~/.claude e una
    cartella dentro un altro repository non si toccano;
  - nello stesso giro del sistema si chiudono i core di prova rimasti (prove(), 14/11/2026): un core
    `--hc-launchd` con un socket di sessione che comincia per hzp (PROVA_NOME, le istanze delle prove), acceso da
    più di PROVA_VECCHIA ore e senza un claude fra i suoi discendenti. SIGTERM ai suoi `hold`, poi al core.
    Il core vero (default) e una sessione con un altro nome, di chi usa HC_SESSION per sé, non si toccano mai; un core di cui non si legge il socket nemmeno. Solo macOS e Linux;
  - se arturo.json ha `app_specchio` (il repository GitHub delle release, "proprietario/nome"), lo stesso giro
    del sistema fa da specchio (specchio(), 20/11/2026): `gh release download` porta l'ultima release in
    <cache>/canale/app/<versione>/, controlla sha256 e contenuto, e scrive <cache>/canale/app/latest.json
    con l'indirizzo file://. L'app legge da lì (`app_canale`: file://<cache>/canale). Serve a chi sta fuori
    dalla rete privata; senza la voce è spento e non lascia traccia nello stato;
  - una sorgente https di GitHub si clona con l'accesso di gh, passato a git per comando (accesso_gh()):
    ~/.gitconfig non si tocca. Le sorgenti ssh e file girano come prima;
  - Arturo si trova da `radice` di arturo.json, poi da ~/.claude/arturo/radice, poi dal plugin installato
    e per ultimo dal clone in ~/.claude (radice_di()). Solo la copia che arturo.json nomina si porta avanti col fast-forward.

Log e diagnosi (step 7, 18/11/2026): a ogni `controlla` i log dei LaunchAgent (LOG_SISTEMA) oltre LOG_MAX
passano a <nome>.1.log, fino a LOG_TENUTI; l'app ruota il suo volta.log da sé (src/applog.rs). Ogni
controllo scrive anche il comando `volta` in ~/.local/bin (comando_volta), mai sopra un `volta` d'altri.

Variabili per i banchi: VOLTA_LOGS (log del sistema), VOLTA_LOG_DIR (log dell'app), VOLTA_LOG_MAX, VOLTA_BIN
(dove va il comando volta), VOLTA_CLAUDE (JSON: l'argv di claude), VOLTA_REGISTRO, HERDR_APP_HOME, VOLTA_CACHE, VOLTA_IMMAGINI (la cartella dei WebP), VOLTA_HERDR_APP (JSON: l'argv di herdr-app),
VOLTA_NO_AGENTE=1 (niente LaunchAgent né schtasks), VOLTA_HC (JSON: l'argv di hc), VOLTA_GH (JSON: l'argv di gh), VOLTA_PLUGINS
(installed_plugins.json), VOLTA_APP_PACCHETTO, VOLTA_ORA, VOLTA_FERMO, VOLTA_CODESIGN (JSON: l'argv di
codesign), VOLTA_FIRME (la cartella delle firme), VOLTA_NO_APRI,
VOLTA_PS (file con l'uscita di ps al posto di ps), VOLTA_SOCKET (JSON pid -> socket al posto di lsof),
VOLTA_RELEASES_URL e HERDR_RELEASES_URL (i canali; quello dell'app di solito da arturo.json, app_canale), VOLTA_RINOMINA_NEGATA=1 (finge il rifiuto della
rinomina), VOLTA_COPIA_ROTTA=<file> (la copia file per file si rompe su quel file), VOLTA_AGENTE_PROVA=<cartella>
(scrive lì il plist, senza launchctl). Solo libreria standard, Python 3.8+.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

# Su Windows un programma da console (git, ssh, schtasks, taskkill) lanciato da un processo senza console apre
# una finestra sua. L'attività oraria gira con pythonw: un solo controllo apriva nove finestre di Terminal in
# otto secondi, una per git (22/11/2026). Ogni figlio di questo script parte con CREATE_NO_WINDOW.
# DETACHED_PROCESS annulla CREATE_NO_WINDOW e lascia i figli del figlio senza console: si toglie sempre.
if os.name == "nt":
    class _SenzaFinestra(subprocess.Popen):
        def __init__(self, *args, **kw):
            flag = (kw.get("creationflags") or 0) & ~subprocess.DETACHED_PROCESS
            kw["creationflags"] = flag | subprocess.CREATE_NO_WINDOW
            super().__init__(*args, **kw)

    subprocess.Popen = _SenzaFinestra

RAMO = "volta"
CARTELLA = "arturo"            # la cartella del repository che fa da fonte
TENUTA_LOCALE = 6              # ore in cui un mod installato a mano non viene sostituito
RIPROVA_RIFIUTATA = 24         # ore dopo cui una versione col controllo rosso si riprova
# Uscite di `herdr-app check` che dicono "il controllo non è girato", non "il mod è rotto".
NON_GIRATO = ("did not connect", "connection refused", "timed out", "timeout")
LUCCHETTO_VECCHIO = 15 * 60    # secondi: oltre, un lucchetto rimasto si ignora
PROGRAMMI_VECCHIO = 60 * 60    # lo stesso per core, plugin e app, che scaricano di più
LUCCHETTO_BATTE = 10           # secondi fra due rinnovi del lucchetto di chi lavora (VOLTA_LUCCHETTO_BATTE per i banchi)
ATTESA_GIT = 90                # secondi per fetch e clone
ETICHETTA = "org.stellakamikaze.volta.mod"   # LaunchAgent
ATTIVITA = "VoltaCelesteMod"                  # attività pianificata di Windows
# I lanciatori che l'installazione copia accanto al mod: origine nella fonte, nome di arrivo.
# trova-progetti.md è la guida di "Trova i miei progetti": accanto al mod c'è anche dove l'Arturo installato
# non la porta (il plugin pubblico, #6217).
LANCIATORI = (("volta-claude.sh", "volta-claude"), ("nascita.sh", "volta-nascita.sh"),
              ("volta-claude.ps1", "volta-claude.ps1"), ("servizio-claude.ps1", "servizio-claude.ps1"),
              ("trova-progetti.md", "trova-progetti.md"))
# I mod di Arturo tolti: un tasto rimasto su uno di questi non apre più niente (installa-herdr.sh ha lo stesso elenco).
TASTI_VECCHI = ("mod.open:arturo-progetti", "mod.open:arturo-chrome", "mod.open:arturo-stato")
# Comandi nati dopo le prime installazioni: il giro fra le sessioni (⌘↓ e ⌘↑, 12/11/2026). Ctrl+W su
# Windows e ⌘W sul Mac stanno in PRENDE (arturo.volta-chiudi). Ctrl+Maiusc+W di Herdr resta.
# La Coda delle decisioni (⌘⇧J, Ctrl+Shift+J su Windows, #5720, 15/11/2026; Direttore su ⌘J dal 22/11/2026).
# La checklist della ripartenza (⌘⇧S, Ctrl+Shift+S su Windows, 17/11/2026).
# ⌘Z (Ctrl+Alt+Z su Windows) annulla la chiusura di una sessione nei primi 10 s (#5883, 17/11/2026).
# Il muto (⌘⇧M, Ctrl+Alt+M su Windows, 21/11/2026): spegne i suoni di Herdr quando una sessione aspetta o finisce.
TASTI_NUOVI = ("arturo.muto", "arturo.volta-giro-avanti", "arturo.volta-giro-indietro", "arturo.coda", "arturo.checklist", "arturo.volta-annulla")
# Tasti nuovi di un comando che c'era già: ⌘K apre la stessa ricerca di ⌘O (#5369). Si offre il solo tasto:
# un ⌘O tolto dalla persona non torna.
TASTI_AGGIUNTI = (("cmd-k", "arturo.apri"),)
# Comandi che la fonte ha spostato: il tasto che li porta ancora prende il comando nuovo della fonte. ⌘T
# (ctrl-shift-t) apre le tessere dei progetti, e "Nuova richiesta" è la prima tessera (12/11/2026, #5371).
TASTI_SPOSTATI = ("arturo.volta-nuova",)
# Il tasto che Arturo prende a Herdr (installa-herdr.sh ha lo stesso): la scheda nuova di Herdr (tab.new,
# una shell) diventa le tessere dei progetti, se quel tasto fa ancora la scheda di Herdr o manca (#5290).
# ⌘N (Ctrl+Shift+N su Windows) apre il compito nuovo (#6186, 20/11/2026) e prende lo spazio nuovo di Herdr
# (space.new), che resta nel menu File: in Volta gli spazi nascono dai progetti. Su Windows anche Ctrl+T apre
# le tessere come ⌘T, accanto a Ctrl+Shift+T (22/11/2026): Herdr non lo usa, quindi arriva da qui come tasto
# che manca, una volta sola. Da lì Ctrl+T non arriva più alla shell né a Claude Code.
# La prossima sessione che ti aspetta prende l'agent.next di Herdr, che va alla scheda dopo (12/12/2026).
PRENDE = {"arturo.casa": ("tab.new",), "arturo.volta-chiudi": ("tab.close",), "arturo.compito": ("space.new",),
          "arturo.volta-aspetta": ("agent.next",)}
# ⌘W e Ctrl+W chiudono la sessione davanti col congedo e la tolgono subito da elenco e giro
# (12/11/2026 sera): prendono il tab.close di Herdr. Il registro li segna per tasto e comando, perché su
# Windows "global ctrl-w" era già segnato da quando Ctrl+W faceva tab.close (TASTI_NUOVI di prima).
# Lo stesso per ⌘N e Ctrl+Shift+N (#6186): "global cmd-n" era già segnato come tasto di serie di Herdr, e col
# solo tasto il compito nuovo non arrivava a chi ha già Volta (sonda del 20/11/2026 su due Mac).
REGISTRO_PER_COMANDO = ("arturo.volta-chiudi", "arturo.compito", "arturo.volta-aspetta")
# I tasti di serie di Herdr, copie di defaults/ (il banco VM36 le confronta). Herdr li scrive in keys.json
# solo se il file manca: un keys.json scritto prima del primo avvio (installa-herdr.sh fino al 12/11/2026)
# aveva i soli tasti di Arturo, e mancavano ⌘W, ⌘C, ⌘V e gli altri.
TASTI_SERIE = "keys-herdr-macos.json" if sys.platform == "darwin" else "keys-herdr.json"
# La cartella dell'app dove arrivano le immagini dei progetti (tessere di Volta, 12/11/2026).
IMMAGINI = "immagini"


def app_home() -> Path:
    return Path(os.environ.get("HERDR_APP_HOME") or Path.home() / ".config" / "herdr-app")


def cache() -> Path:
    """La cartella di Volta, come cacheVolta() di config.js: VOLTA_CACHE (banchi), altrimenti ~/.cache/volta
    per la finestra vera e <HERDR_APP_HOME>/cache/volta per una finestra di prova, che così non scrive
    i file della vera (#5449)."""
    if os.environ.get("VOLTA_CACHE"):
        return Path(os.environ["VOLTA_CACHE"])
    serie = Path.home() / ".config" / "herdr-app"
    app = Path(os.environ.get("HERDR_APP_HOME") or serie)
    if os.path.normcase(os.path.abspath(app)) != os.path.normcase(os.path.abspath(serie)):
        return app / "cache" / "volta"
    return Path.home() / ".cache" / "volta"


def leggi(f: Path) -> dict:
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def scrivi(f: Path, dati: dict) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".%d.tmp" % os.getpid())
    tmp.write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(f))


def config() -> dict:
    return leggi(app_home() / "arturo.json")


def config_rotta() -> str:
    """Perché arturo.json non si legge, con la riga; "" se è buono, manca o è vuoto. leggi() li confonde, e chi
    riscrive il file perdeva tutte le scelte della persona per una virgola di troppo (12/12/2026)."""
    f = app_home() / "arturo.json"
    try:
        testo = f.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
    except (OSError, ValueError) as e:
        return "%s non si legge: %s" % (f, str(e)[:160])
    if not testo.strip():
        return ""
    try:
        d = json.loads(testo)
    except ValueError as e:
        return "%s ha un errore alla riga %d, o in quella prima: %s" % (f, getattr(e, "lineno", 1), getattr(e, "msg", e))
    if not isinstance(d, dict):
        return "%s non è un oggetto JSON fra graffe" % f
    return ""


def copia_rotta() -> str:
    """Una copia di arturo.json che non si legge, accanto, una sola per lo stesso testo. Torna il nome, "" se non riesce."""
    f = app_home() / "arturo.json"
    copia = f.with_name("%s.rotto-%s" % (f.name, time.strftime("%Y%m%d-%H%M%S")))
    try:
        for vecchia in f.parent.glob(f.name + ".rotto-*"):
            if vecchia.read_bytes() == f.read_bytes():
                copia = vecchia
        if not copia.exists():
            shutil.copy2(str(f), str(copia))
        return copia.name
    except OSError:
        return ""


def scrivi_config(cambia) -> dict | None:
    """L'unico scrittore di arturo.json (#7026, 25/12/2026): `attiva`, `disattiva`, `manuale`, `automatico` e, con
    `config`, i tre installatori. `cambia` riceve le voci e le modifica. Il file è anche della persona: se cambia fra
    la lettura e la scrittura si rilegge e si rifà, e senza niente da cambiare non si tocca. None se non si legge:
    lo dice, ne lascia una copia accanto e non scrive."""
    f = app_home() / "arturo.json"

    def testo() -> bytes | None:
        return f.read_bytes() if f.exists() else None
    for _ in range(5):
        rotta = config_rotta()
        if rotta:
            copia = copia_rotta()
            print("ERRORE: %s. Non ho cambiato niente: correggi il file e rilancia.%s"
                  % (rotta, " Una copia sta in %s." % copia if copia else ""))
            return None
        prima = testo()
        try:
            c = json.loads((prima or b"").decode("utf-8").strip() or "{}")
        except ValueError:
            continue  # salvato a metà adesso: al giro dopo config_rotta() lo dice
        voci = json.dumps(c)
        cambia(c)
        if prima is not None and json.dumps(c) == voci:
            return c
        tmp = f.with_name(f.name + ".%d.tmp" % os.getpid())
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if testo() == prima:
            os.replace(str(tmp), str(f))
            return c
        tmp.unlink()
    print("ERRORE: %s cambia di continuo, non ho scritto niente: riprova" % f)
    return None


def stato_file() -> Path:
    return cache() / "mod-stato.json"


def segna(esito: str, **altro) -> dict:
    """L'esito dell'ultimo controllo. `giu_da` resta dal primo errore di fila, per l'avviso del mod, e
    `rifiutata_da` dal primo rifiuto: dice da quanto il mod è fermo, anche se nel mezzo la rete manca."""
    prima = leggi(stato_file())
    d = {"esito": esito, "controllato": time.time(), **altro}
    if GUASTI:
        d["guasti"] = dict(GUASTI)
    if esito == "errore":
        d["giu_da"] = prima.get("giu_da") or d["controllato"]
    if esito == "rifiutato":
        d["rifiutata_da"] = prima.get("rifiutata_da") or d["controllato"]
    elif prima.get("rifiutata_da") and esito not in ("aggiornato", "allineato", "locale"):
        d["rifiutata_da"] = prima["rifiutata_da"]
    if esito != "aggiornato":  # un'installazione riuscita chiude ogni rifiuto di prima
        for k in ("rifiutata", "rifiutata_il", "rifiutata_app"):
            if k in prima and k not in d:
                d[k] = prima[k]
    scrivi(stato_file(), d)
    return d


GUASTI: dict = {}   # i passi secondari caduti in questo giro: nome -> motivo. segna() li mette nello stato


def passo(nome: str, fare, *argomenti):
    """Un passo secondario del giro (#7028, 25/12/2026): se si rompe, il motivo va nell'uscita e nello stato (`guasti`)
    e il giro prosegue. Prima un file inatteso, per esempio un LaunchAgent salvato in forma binaria, fermava ogni
    aggiornamento del mod, a ogni giro. Il passo riprova al giro dopo. Restano fuori, e fermano il giro, i passi che
    decidono che cosa si installa: configurazione, tag e firma, versione, controllo e scambio."""
    try:
        return fare(*argomenti)
    except Exception as e:  # noqa: BLE001 un passo secondario non ferma gli aggiornamenti
        GUASTI[nome] = "%s: %s" % (type(e).__name__, str(e)[:160])
        print("%s: non riuscito (%s), riprovo al prossimo giro" % (nome.upper(), GUASTI[nome]))
        return None


# Il programma git, come elenco di argomenti. VOLTA_GIT (JSON) lo cambia: serve al banco.
try:
    GIT = [str(x) for x in json.loads(os.environ.get("VOLTA_GIT") or '["git"]')] or ["git"]
except (ValueError, TypeError):
    GIT = ["git"]


def ssh_di_git() -> str:
    """L'ssh che la macchina ha scelto per git (core.sshCommand), altrimenti "ssh". GIT_SSH_COMMAND batte
    core.sshCommand: su Windows un "ssh" nudo prende quello di Git for Windows, che non vede l'agente di Windows
    dove sta la chiave, e GitHub rifiuta (il PC Windows dello studio, 11/11/2026)."""
    try:
        r = subprocess.run(GIT + ["config", "--get", "core.sshCommand"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "ssh"
    return (r.stdout or "").strip() or "ssh"


GITHUB_HTTPS = "https://github.com/"
SENZA_GH = "gh non c'è: installa GitHub CLI (brew install gh) e lancia gh auth login"
# GitHub chiede un accesso. Con la rete giù il consiglio su gh mandava a installare un programma per niente.
SENZA_ACCESSO = re.compile(r"could not read username|error: 40[134]\b|authentication failed|repository .*not found", re.I)


def accesso_gh(url: str) -> list:
    """Gli argomenti che danno a git l'accesso di gh per un repository https di GitHub (#6217, 20/11/2026):
    i tester clonano il repository privato della distribuzione senza chiave ssh. L'aiutante delle credenziali
    passa per comando, con `-c`: ~/.gitconfig non si tocca, e `gh auth setup-git` non serve. Il primo `-c`
    vuoto toglie gli aiutanti della macchina (il portachiavi può avere un accesso vecchio), il secondo mette
    quello di gh. Per ogni altro indirizzo (ssh, file, un altro sito) e senza gh torna un elenco vuoto: lì
    git gira com'era."""
    if not url.lower().startswith(GITHUB_HTTPS):
        return []
    gh = argv_di("VOLTA_GH", "gh")
    if not gh:
        return []
    import shlex
    aiutante = "!" + " ".join(shlex.quote(str(x)) for x in gh + ["auth", "git-credential"])
    return ["-c", "credential.%s.helper=" % GITHUB_HTTPS.rstrip("/"),
            "-c", "credential.%s.helper=%s" % (GITHUB_HTTPS.rstrip("/"), aiutante)]


def git(args: list, cwd: Path | None = None, timeout: int = ATTESA_GIT, prima: list | None = None) -> tuple[int, str]:
    """`prima`: argomenti di git da mettere davanti al comando (accesso_gh)."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    env.setdefault("GIT_SSH_COMMAND", ssh_di_git() + " -o BatchMode=yes -o ConnectTimeout=15")
    # git parte in un gruppo suo: allo scadere del tempo si chiude tutto il gruppo, figli compresi.
    suo = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    try:
        p = subprocess.Popen(GIT + (prima or []) + args, cwd=str(cwd) if cwd else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env=env, **suo)
    except OSError as e:
        return 127, "git non parte: %s" % e
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        ferma(p)
        return 124, "git %s non ha risposto in %d s" % (args[0], timeout)
    return p.returncode, (out or "").strip() if p.returncode == 0 else ((err or out or "").strip() or "rc %d" % p.returncode)


def ferma(p) -> None:
    """Chiude un git scaduto insieme ai suoi figli. Chiudere il solo git non basta: l'ssh che ha lanciato
    resta vivo e tiene aperta l'uscita, e su Windows chi la legge resta ad aspettare senza fine (sul PC
    Windows un controllo è rimasto appeso nove minuti, 11/11/2026). Poi non aspetta oltre 5 secondi."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=15)
        else:
            os.killpg(p.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        p.kill()
    except OSError:
        pass
    try:
        p.communicate(timeout=5)
    except (subprocess.TimeoutExpired, OSError, ValueError):
        for f in (p.stdout, p.stderr):
            try:
                f.close()
            except (OSError, AttributeError):
                pass


def ultima_riga(testo: str) -> str:
    righe = [x.strip() for x in testo.splitlines() if x.strip()]
    return righe[-1][:200] if righe else ""


def togli(cartella: Path) -> None:
    """Cancella una cartella anche se dentro ci sono file o cartelle di sola lettura. Su Windows git scrive
    così i suoi oggetti e shutil.rmtree li lascia lì: il clone da rifare restava a metà, git clone
    rispondeva "already exists and is not an empty directory" e ogni giro dopo dava lo stesso errore
    (PC Windows, 12/11/2026). Quello che non si riesce a togliere resta, senza eccezioni."""
    def riprova(funzione, percorso, _errore):
        try:
            os.chmod(os.path.dirname(percorso), stat.S_IRWXU)
            os.chmod(percorso, stat.S_IRWXU)
            funzione(percorso)
        except OSError:
            pass
    if sys.version_info >= (3, 12):
        shutil.rmtree(str(cartella), onexc=riprova)
    else:
        shutil.rmtree(str(cartella), onerror=riprova)


# --- La firma del mod (#6244, passo 3, 21/11/2026) --------------------------------------------------------
# Il mod arriva solo da un tag annotato volta-mod-<N>, firmato SSH da una chiave di firme/volta.allowed_signers
# della copia già installata. Lo pubblica volta/dirama.py. Un push sul ramo senza tag non arriva più alle
# macchine: prima un push su GitHub diventava codice sulle macchine entro un'ora (V3 della revisione del 20/11).
PREFISSO_TAG = "volta-mod-"
TAG_MOD = re.compile(r"^refs/tags/(volta-mod-([1-9][0-9]*))$")
FIRMATARI = "volta.allowed_signers"
TAG_NOTO = "mod-tag.json"   # nella cache: il tag dell'ultima installazione firmata, il pavimento di N
LEGGIBILITA_FATTA = "leggibilita.json"   # in volta-mod/: i valori di serie dei terminali sono già stati scritti
LEGGIBILI = {"terminal_line_height": 1.2, "minimum_contrast": 4.5}
CONTORNO_FATTO = "contorno.json"   # in volta-mod/: la versione il cui contorno() è arrivato in fondo
# Copie di bin/aggiornamenti.py di Arturo (verifica_tag): questo script vuole la sola libreria standard e non
# vede il plugin. Una firma che manca o non torna è una possibile compromissione; una verifica che non parte no.
FIRMA_SSH = "-----BEGIN SSH SIGNATURE-----"
# I marcatori che git riconosce come inizio di firma: vale l'ultimo del tag (parse_signed_buffer).
INIZI_FIRMA = ("-----BEGIN PGP SIGNATURE-----", "-----BEGIN PGP MESSAGE-----", "-----BEGIN SIGNED MESSAGE-----", FIRMA_SSH)
FIRMA_SBAGLIATA = re.compile(r"no signature found|no principal matched|could not verify signature|bad signature|non-tag object",
                             re.I)
NON_VERIFICABILE = ("questo computer non sa controllare la firma del mod: servono git 2.34 e OpenSSH 8.2, "
                    "o più recenti")
NESSUN_TAG = ("nel repository non c'è un mod firmato (tag volta-mod-<N>): si pubblica con volta/dirama.py, "
              "un push sul ramo da solo non basta")


def tag_remoti(url: str, accesso: list) -> tuple[list, str]:
    """I tag volta-mod-<N> del repository, come (N, nome, oggetto), dal più basso al più alto; oppure ([],
    motivo). Il nome deve essere esatto: volta-mod-01, volta-mod-3a e le righe ^{} non contano."""
    rc, out = git(["ls-remote", "--tags", url, PREFISSO_TAG + "*"], prima=accesso)
    if rc != 0:
        return [], ultima_riga(out) or "ls-remote fallito"
    tag = []
    for riga in out.splitlines():
        parti = riga.split()
        m = TAG_MOD.match(parti[1]) if len(parti) == 2 else None
        if m:
            tag.append((int(m.group(2)), m.group(1), parti[0]))
    return sorted(tag), ""


def tag_noto() -> dict:
    """Il tag firmato più alto già installato qui: VERSIONE del mod e TAG_NOTO della cache, il più alto dei
    due. `installa --da` riscrive VERSIONE senza tag, e il file della cache tiene il pavimento. A pari N vince
    la cache: la riscrive anche il giro ALLINEATO, e porta la sorgente del tag (rev-5/12 n.29)."""
    noti = [leggi(cache() / TAG_NOTO), leggi(app_home() / "mods" / "arturo" / "VERSIONE")]
    noti = [d for d in noti if isinstance(d.get("n"), int)]
    return max(noti, key=lambda d: d["n"]) if noti else {"n": 0}


def ricorda_tag(versione: dict) -> None:
    """Il pavimento di N dopo un'installazione o un allineamento da un tag verificato."""
    if versione.get("n"):
        scrivi(cache() / TAG_NOTO, dict({k: versione.get(k) for k in ("n", "tag", "tag_oggetto", "sorgente", "versione", "commit")},
                                       verificato=time.time()))


def verifica_tag(clone: Path, tag: str, firmatari: Path) -> tuple[str, bool]:
    """(motivo, compromesso): motivo vuoto se il tag è firmato da una chiave di `firmatari`. compromesso solo
    se la firma manca o non torna, non se la verifica non è partita. Copia di verifica_tag di Arturo."""
    if not firmatari.is_file():
        return "manca %s: la firma del mod non si può verificare" % FIRMATARI, True
    # Un tag leggero non ha firma: verify-tag lo dice con "non-tag object" (finding 111 di Arturo).
    rc, tipo = git(["cat-file", "-t", "refs/tags/" + tag], cwd=clone)
    if rc == 0 and tipo.strip() != "tag":
        return "il mod %s non ha la firma di Volta (tag senza firma)" % tag, True
    # verify-tag sceglie il programma dalla firma, non da gpg.format: una firma GPG di qualunque chiave nel
    # portachiavi passerebbe senza guardare i firmatari (9/12/2026). Si accetta solo la firma SSH.
    # Conta l'ultimo marcatore, quello che git verifica: il marcatore SSH scritto nel messaggio, con una
    # firma GPG in coda, passava (12/12/2026).
    rc, testo = git(["cat-file", "tag", tag], cwd=clone)
    inizi = [r for r in testo.split("\n") if r.startswith(INIZI_FIRMA)]  # come git: solo \n, non \x1c o \x85
    if rc == 0 and (not inizi or inizi[-1] != FIRMA_SSH):
        return "il mod %s non ha la firma di Volta (firma non SSH)" % tag, True
    rc, out = git(["-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=" + str(firmatari), "verify-tag", tag], cwd=clone)
    if rc == 0:
        # La firma copre il nome scritto dentro il tag, non il nome del ref: un tag firmato vecchio ripubblicato
        # sotto un nome nuovo riporterebbe indietro il mod con una firma valida (finding 109 di Arturo).
        _, testo = git(["cat-file", "tag", tag], cwd=clone)
        dentro = re.search(r"^tag (\S+)$", testo, re.M)
        if not dentro or dentro.group(1) != tag:
            return "il tag %s è il mod firmato %s ripubblicato con un altro nome" % (tag, dentro.group(1) if dentro else "nessuno"), True
        return "", False
    if FIRMA_SBAGLIATA.search(out or ""):
        return "il mod %s non ha la firma di Volta: %s" % (tag, ultima_riga(out)), True
    return NON_VERIFICABILE, False


def scarica(url: str, ramo: str = RAMO) -> tuple[Path | None, str, dict]:
    """Il clone leggero al tag volta-mod-<N> più alto del repository, verificato. Torna (cartella della fonte,
    "", tag) oppure (None, motivo, tag): `tag` ha "compromesso" vero quando il rifiuto è una possibile
    compromissione. Rifiutati: tag leggero, nome scritto dentro il tag diverso dal ref, firma di una chiave
    fuori elenco, N più basso di quello installato, stesso N con un altro oggetto. `ramo` non sceglie più
    cosa si installa: dirama.py mette il tag sul ramo volta (lo tiene la firma, per chi lo chiama)."""
    clone = cache() / "mod-git"
    accesso = accesso_gh(url)

    def con_rimedio(motivo: str) -> str:
        manca = url.lower().startswith(GITHUB_HTTPS) and not accesso and SENZA_ACCESSO.search(motivo)
        return motivo + " · " + SENZA_GH if manca else motivo

    elenco, motivo = tag_remoti(url, accesso)
    if motivo:
        return None, con_rimedio(motivo), {}
    if not elenco:
        return None, NESSUN_TAG, {}
    n, nome, oggetto = elenco[-1]
    info = {"tag": nome, "n": n, "tag_oggetto": oggetto, "sorgente": url}
    noto = tag_noto()
    if n < noto["n"] and noto.get("sorgente", url) != url:
        # Un'altra sorgente più indietro (rev-5/12 n.29): chi torna dal repository dei tester all'installatore
        # pubblico. Il pavimento tiene il mod installato, ma non è una compromissione: si aspetta che la
        # sorgente nuova arrivi a N.
        return None, ("la sorgente in uso ha il mod firmato %s, più vecchio di quello installato (%s) da un'altra "
                      "sorgente: resta questo finché la sorgente non lo raggiunge" % (nome, noto.get("tag"))), info
    if n < noto["n"]:
        return None, ("il mod firmato più recente del repository è %s, più vecchio di quello installato (%s): un tag "
                      "tolto o una fonte diversa" % (nome, noto.get("tag"))), dict(info, compromesso=True)
    # L'oggetto si confronta solo con la stessa sorgente (rev-5/12 n.29): pubblica-beta.py firma di nuovo lo
    # stesso volta-mod-<N> nel repository dei tester, e chi passa all'installatore pubblico vedeva una falsa
    # compromissione. Con una sorgente nuova resta il pavimento di N. Un pavimento senza sorgente (script di
    # prima) confronta come prima.
    stessa = noto.get("sorgente", url) == url
    if n == noto["n"] and noto.get("tag_oggetto") and oggetto != noto["tag_oggetto"] and stessa:
        return None, "il tag %s è cambiato dopo l'installazione" % nome, dict(info, compromesso=True)

    def prepara() -> str:
        if clone.exists():
            togli(clone)
        clone.parent.mkdir(parents=True, exist_ok=True)
        for args in (["init", "--quiet", str(clone)], ["-C", str(clone), "remote", "add", "origin", url],
                     # --no-cone: solo la cartella della fonte, senza i file della radice del repository
                     ["-C", str(clone), "sparse-checkout", "set", "--no-cone", "/" + CARTELLA + "/"]):
            rc, out = git(args)
            if rc != 0:
                togli(clone)
                return ultima_riga(out) or "git %s fallito" % args[0]
        return ""

    def porta() -> str:
        git(["remote", "set-url", "origin", url], cwd=clone)
        rc, out = git(["fetch", "--quiet", "--depth", "1", "--filter=blob:none", "--no-tags", "origin",
                       "+refs/tags/%s:refs/tags/%s" % (nome, nome)], cwd=clone, prima=accesso)
        return "" if rc == 0 else (ultima_riga(out) or "fetch fallito")

    # Un clone rimasto a metà (index.lock di un git ucciso dal timeout) non guarisce da solo: si butta e si
    # rifà, una volta. Lo stesso per il clone di prima del 21/11, allineato al ramo. Senza rete fallisce anche
    # questo, e il motivo è il suo.
    for rifatto in (False, True):
        if rifatto or not (clone / ".git").exists():
            motivo = prepara() or porta()
        else:
            motivo = porta()
        if motivo:
            continue
        _, preso = git(["rev-parse", "refs/tags/" + nome], cwd=clone)
        info["tag_oggetto"] = preso.strip() or oggetto
        motivo, compromesso = verifica_tag(clone, nome, firme() / FIRMATARI)
        if motivo:
            return None, motivo, dict(info, compromesso=compromesso)
        # Solo dopo la firma: i file arrivano dal commit che il tag firmato nomina.
        rc, out = git(["checkout", "--quiet", "--force", "--detach", "refs/tags/%s^{commit}" % nome], cwd=clone, prima=accesso)
        motivo = "" if rc == 0 else (ultima_riga(out) or "checkout fallito")
        if not motivo:
            break
    if motivo:
        return None, con_rimedio(motivo), info
    if not (clone / CARTELLA / "mods" / "arturo" / "main.js").is_file():
        return None, "nel mod %s non c'è %s/mods/arturo" % (nome, CARTELLA), info
    return clone / CARTELLA, "", info


def versione_di(clone: Path) -> dict:
    """L'impronta della cartella della fonte: resta la stessa quando il ramo viene ribasato."""
    _, albero = git(["rev-parse", "HEAD:" + CARTELLA], cwd=clone)
    _, commit = git(["rev-parse", "--short", "HEAD"], cwd=clone)
    _, data = git(["log", "-1", "--format=%cI"], cwd=clone)
    return {"versione": albero, "corta": albero[:7], "commit": commit, "data": data}


def volta_installata() -> list:
    """Dove sta l'eseguibile di Volta quando è installata: `Volta.app` nelle Applicazioni della persona sui
    Mac, `Programs\\volta-celeste` su Windows (volta/installa-windows.ps1)."""
    if os.name == "nt":
        locale = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return [Path(locale) / "Programs" / "volta-celeste" / "herdr-app.exe"]
    return [Path.home() / "Applications" / APP_NUOVA / "Contents" / "MacOS" / "Volta"]


def herdr_app() -> list | None:
    """Il programma di Volta come elenco di argomenti: la variabile del banco, poi la Volta installata, poi
    `herdr-app` nel PATH o in ~/.local/bin. La Volta installata viene prima del PATH: dove c'è anche Herdr,
    il suo `herdr-app` boccia il mod di Volta e la versione resta rifiutata per un giorno (#6233)."""
    finto = os.environ.get("VOLTA_HERDR_APP")
    if finto:
        return json.loads(finto)
    for exe in volta_installata():
        if exe.is_file():
            return [str(exe)]
    fine = ".exe" if os.name == "nt" else ""
    trovato = shutil.which("herdr-app") or str(Path.home() / ".local" / "bin" / ("herdr-app" + fine))
    return [trovato] if os.path.exists(trovato) else None


def controlla_mod(cartella: Path) -> tuple[str, bool]:
    """("", False) se `herdr-app check` passa sulla copia, altrimenti (motivo, rosso). `rosso` è vero solo
    se il controllo è girato e ha bocciato il mod: herdr-app assente, un timeout o una Volta che non
    risponde dicono che il controllo non è girato, e quella versione si riprova al giro dopo."""
    argv = herdr_app()
    if not argv:
        return "non trovo herdr-app per controllare il mod", False
    try:
        r = subprocess.run(argv + ["check", str(cartella)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        return "herdr-app check non parte: %s" % str(e)[:160], False
    if r.returncode == 0:
        return "", False
    motivo = ultima_riga((r.stdout or "") + "\n" + (r.stderr or "")) or "check rosso"
    return motivo, not any(x in motivo.lower() for x in NON_GIRATO)


def file_di(radice: Path) -> list:
    return sorted(str(p.relative_to(radice)) for p in radice.rglob("*") if p.is_file())


def un_file_alla_volta(nuovo: Path, mod: Path, rotta: str = "") -> None:
    """Il ripiego quando la rinomina della cartella è rifiutata: main.js per ultimo, così il mod
    ricarica una volta sola, a copia finita, e VERSIONE dopo di lui: una copia rotta a metà non si
    dichiara mai nuova. I file che non ci sono più si tolgono."""
    nuovi = file_di(nuovo)
    for rel in sorted(nuovi, key=lambda r: (r == "VERSIONE", r == "main.js", r)):
        if rotta and rel == rotta:
            raise PermissionError("copia rotta su %s (prova)" % rel)
        arrivo = mod / rel
        arrivo.parent.mkdir(parents=True, exist_ok=True)
        tmp = arrivo.with_name(arrivo.name + ".nuovo")
        shutil.copyfile(str(nuovo / rel), str(tmp))  # data di adesso: main.js risulta l'ultimo scritto
        os.replace(str(tmp), str(arrivo))
    for rel in file_di(mod):
        if rel not in nuovi and "__pycache__" not in rel:
            try:
                (mod / rel).unlink()
            except OSError:
                pass


def rimetti(prima: Path, mod: Path) -> list:
    """Il mod di prima dopo una copia file per file rotta a metà. Ogni file per conto suo (#6896, 25/12/2026):
    su Windows il file in uso che ha rotto la copia rompeva anche il ritorno, e i file nuovi restavano nel mod
    vecchio. Un file già uguale non si tocca, uno occupato si riprova per un secondo. Torna quelli non tornati."""
    restano = []
    for rel in sorted(set(file_di(prima)) | set(file_di(mod)), key=lambda r: (r == "VERSIONE", r == "main.js", r)):
        if "__pycache__" in rel:
            continue
        da, arrivo = prima / rel, mod / rel
        tmp = arrivo.with_name(arrivo.name + ".nuovo")
        for ultimo in (False, False, False, False, True):
            try:
                if not da.is_file():
                    arrivo.unlink(missing_ok=True)
                elif not arrivo.is_file() or arrivo.read_bytes() != da.read_bytes():
                    shutil.copyfile(str(da), str(tmp))
                    os.replace(str(tmp), str(arrivo))
                break
            except OSError:
                if ultimo:
                    restano.append(rel)
                else:
                    time.sleep(0.25)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
    return restano


def scambia(nuovo: Path, mod: Path, prima: Path) -> str:
    """Mette `nuovo` al posto di `mod`. Torna come: "rinomina" o "file"."""
    if not mod.exists():
        mod.parent.mkdir(parents=True, exist_ok=True)
        os.replace(str(nuovo), str(mod))
        return "rinomina"
    shutil.rmtree(prima, ignore_errors=True)
    prima.parent.mkdir(parents=True, exist_ok=True)
    try:
        if os.environ.get("VOLTA_RINOMINA_NEGATA"):
            raise PermissionError("rinomina negata (prova)")
        os.replace(str(mod), str(prima))
    except OSError:
        shutil.copytree(str(mod), str(prima), ignore=shutil.ignore_patterns("__pycache__"))
        try:
            un_file_alla_volta(nuovo, mod, os.environ.get("VOLTA_COPIA_ROTTA") or "")
        except OSError as e:
            restano = rimetti(prima, mod)
            if restano:
                raise OSError("il mod è rimasto in parte nuovo (%s), il prossimo giro lo rifà: %s" % (", ".join(restano[:3]), e)) from e
            raise
        shutil.rmtree(nuovo, ignore_errors=True)
        return "file"
    try:
        os.replace(str(nuovo), str(mod))
    except OSError:
        os.replace(str(prima), str(mod))  # torna il mod di prima
        raise
    return "rinomina"


def ripara_mod() -> bool:
    """Un controllo fermato fra le due rinomine di scambia() (volta.js lo uccide al tetto) lascia Volta senza
    mods/arturo, fino all'installazione dopo. Qui torna il mod di prima, intero (revisione, 9/12/2026).
    Vero se l'ha rimesso."""
    app = app_home()
    mod, prima = app / "mods" / "arturo", app / "volta-mod" / "prima" / "arturo"
    if mod.exists() or not (prima / "VERSIONE").exists():
        return False
    mod.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(str(prima), str(mod))
    except OSError:
        shutil.copytree(str(prima), str(mod), ignore=shutil.ignore_patterns("__pycache__"))
    return True


def sostituisci(origine: Path, arrivo: Path) -> None:
    """Copia accanto e rinomina: chi sta leggendo o eseguendo il file di prima (una shell dentro
    volta-claude) tiene il suo, intero, e non legge pezzi di quello nuovo."""
    arrivo.parent.mkdir(parents=True, exist_ok=True)
    tmp = arrivo.with_name(arrivo.name + ".%d.nuovo" % os.getpid())
    shutil.copy2(str(origine), str(tmp))
    try:
        os.replace(str(tmp), str(arrivo))
    except OSError:
        # Windows rifiuta la rinomina sopra un file che un altro programma tiene aperto: lì si copia sul posto.
        try:
            shutil.copy2(str(origine), str(arrivo))
        finally:
            tmp.unlink(missing_ok=True)


def tasti(fonte: Path) -> int:
    """Riallinea i tasti di Arturo rimasti su un mod tolto: prendono il comando che la fonte dà a quel
    tasto. I comandi di TASTI_NUOVI entrano anche in un'installazione che c'è già, se il loro tasto è
    libero, e il tasto di PRENDE se fa ancora il comando di Herdr. Poi i tasti di serie di Herdr che
    mancano (TASTI_SERIE). Un tasto nuovo, preso o di serie si offre una volta sola: il registro
    volta-mod/tasti-offerti.json lo segna anche quando c'è già, così un tasto tolto dalla persona non
    torna. Ogni altro tasto resta della persona, e senza un tasto da cambiare keys.json non si riscrive.
    Senza keys.json non si tocca niente: al primo avvio Herdr scrive i suoi."""
    nuovi = leggi(fonte / ("keys.json" if sys.platform == "darwin" else "keys-ctrl.json"))
    serie = leggi(fonte / TASTI_SERIE)
    f = app_home() / "keys.json"
    miei = leggi(f)
    registro = app_home() / "volta-mod" / "tasti-offerti.json"
    visti = set(leggi(registro).get("tasti") or [])
    prima = set(visti)
    quanti = 0
    for sezione, voci in nuovi.items():
        mia = miei.get(sezione)
        if not isinstance(voci, dict) or not isinstance(mia, dict):
            continue
        for tasto, comando in voci.items():
            chiave = ("%s %s %s" % (sezione, tasto, comando)) if comando in REGISTRO_PER_COMANDO else ("%s %s" % (sezione, tasto))
            if mia.get(tasto) in TASTI_VECCHI or (mia.get(tasto) in TASTI_SPOSTATI and comando != mia.get(tasto)):
                mia[tasto] = comando
                quanti += 1
            elif tasto not in mia and (comando in TASTI_NUOVI or (tasto, comando) in TASTI_AGGIUNTI):
                if chiave not in visti:
                    mia[tasto] = comando
                    quanti += 1
            elif comando in PRENDE and mia.get(tasto, PRENDE[comando][0]) in PRENDE[comando] and chiave not in visti:
                # anche col tasto che manca: quello di serie sarebbe il comando di Herdr che si prende
                mia[tasto] = comando
                quanti += 1
            if comando in TASTI_NUOVI or (tasto, comando) in TASTI_AGGIUNTI or comando in PRENDE:
                visti.add(chiave)
    for sezione, voci in serie.items() if miei else ():
        if not isinstance(voci, dict) or not isinstance(miei.get(sezione, {}), dict):
            continue
        for tasto, comando in voci.items():
            chiave = "%s %s" % (sezione, tasto)
            if chiave in visti:
                continue
            visti.add(chiave)
            if tasto not in miei.get(sezione, {}):
                miei.setdefault(sezione, {})[tasto] = comando
                quanti += 1
    if quanti:
        scrivi(f, miei)
    if visti != prima:
        scrivi(registro, {"tasti": sorted(visti)})
    return quanti


def contorno(fonte: Path) -> None:
    """Layout, temi, firme e lanciatori accanto al mod. arturo.json resta della persona, e così keys.json,
    salvo i tasti rimasti su un mod di Arturo tolto. Le firme (#6244) vanno prima di volta_mod.py, che le legge."""
    app = app_home()
    for nome in ("layouts", "themes", "firme"):
        for f in sorted((fonte / nome).glob("*")) if (fonte / nome).is_dir() else []:
            if f.is_file():
                sostituisci(f, app / nome / f.name)
    for origine, arrivo in LANCIATORI:
        if origine.endswith(".ps1") and os.name != "nt":
            continue
        if (fonte / origine).is_file():
            sostituisci(fonte / origine, app / arrivo)
    passo("tasti", tasti, fonte)
    # Questo script si sostituisce solo con una copia che parte.
    io_nuovo = fonte / "volta_mod.py"
    if io_nuovo.is_file():
        try:
            parte = subprocess.run([sys.executable, str(io_nuovo), "--prova"], capture_output=True, timeout=30).returncode == 0
        except (OSError, subprocess.SubprocessError):
            parte = False
        if parte:
            sostituisci(io_nuovo, app / "volta_mod.py")
    passo("aiutante", passo_aiutante, fonte)
    passo("linea", passo_linea)


AIUTANTE = "Volta Core.app"   # l'aiutante firmato dell'agente del core (#6466), in arturo/volta-core del repository


# --- La linea fra i core su rete instabile (4/12/2026) -------------------------------------------------
# Tutte le sessioni di un'altra macchina passano da una sola linea ssh del core. Il core la chiude dopo
# machine_timeout (default 30 s) + 15 s di battito senza dati, e dopo una caduta riprova con un'attesa che
# raddoppia fino a HC_RECONNECT_MS (default 30 s). Su un hotspot o in treno un buco di 45 s staccava tutte le
# schede, e a rete tornata restavano staccate fino a 40 s. Con 60 s la linea regge fino al tetto di ssh del
# core (ServerAliveInterval 15 x 4); con 2 s fra i tentativi torna pochi secondi dopo la rete.
# machine_timeout il core lo legge a ogni linea nuova; HC_RECONNECT_MS solo quando parte.
LINEA_TIMEOUT = 60
LINEA_RIPROVA_MS = "2000"
LINEA_COMMENTO = "# Volta: la linea verso le altre macchine regge 60 s senza dati (herdr-core: 30).\n"
LINEA_AVVISATA = "linea-avvisata.json"   # nella cache: su Windows WM_SETTINGCHANGE è partito per questo valore


def config_core() -> Path:
    """Il config.toml di herdr-core, dove lo cerca il core: XDG_CONFIG_HOME o ~/.config, su Windows %APPDATA%.
    Lo dice l'aiuto di hc 0.1.22 ("Windows: %APPDATA%\\herdr-core\\config.toml"), e lo stato del core sta in
    %LOCALAPPDATA%, non in ~/.local/state. Il 5/12/2026 qui era passato ~/.config anche su Windows: un file che il
    core non legge (rev-5/12 n.27). installa-herdr.sh scrive la shell nello stesso file (banco HZ21)."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "herdr-core" / "config.toml"


def con_timeout(testo: str) -> str | None:
    """Il config.toml con machine_timeout, o None se c'è già: un valore scelto dalla persona resta. La chiave
    va prima della prima tabella ([...]): dopo, TOML la leggerebbe dentro quella tabella."""
    if re.search(r"(?m)^\s*machine_timeout\s*=", testo):
        return None
    riga = LINEA_COMMENTO + "machine_timeout = %d\n" % LINEA_TIMEOUT
    m = re.search(r"(?m)^\s*\[", testo)
    if m:
        return testo[:m.start()] + riga + "\n" + testo[m.start():]
    return testo + ("" if not testo or testo.endswith("\n") else "\n") + riga


def linea_core() -> str:
    """machine_timeout nel config.toml del core e HC_RECONNECT_MS nell'ambiente di chi avvia il core: sul Mac
    `launchctl setenv` (l'app aperta dopo e i programmi di launchd lo ereditano, e il core lo prende da chi
    lo avvia), su Windows la variabile dell'utente con l'avviso a Explorer (avvisa_ambiente), che la passa ai
    programmi aperti dopo, il core compreso. Gira a ogni controllo:
    dopo un riavvio del Mac launchctl l'ha dimenticata. Un guasto qui lo dice e basta."""
    esiti = []
    p = config_core()
    try:
        testo = p.read_text(encoding="utf-8") if p.is_file() else ""
        nuovo = con_timeout(testo)
        if nuovo is not None:
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(p.name + ".%d.nuovo" % os.getpid())
            tmp.write_text(nuovo, encoding="utf-8")
            os.replace(str(tmp), str(p))
            esiti.append("machine_timeout scritto")
    except (OSError, ValueError) as e:  # ValueError: un config.toml non in UTF-8 fermava ogni aggiornamento (#7028)
        esiti.append("config del core non scritta (%s)" % type(e).__name__)
    if os.environ.get("VOLTA_LINEA_PROVA"):
        return ", ".join(esiti) or "allineata"
    try:
        if sys.platform == "darwin":
            r = subprocess.run(["launchctl", "getenv", "HC_RECONNECT_MS"], capture_output=True, text=True, timeout=10)
            if r.stdout.strip() != LINEA_RIPROVA_MS:
                subprocess.run(["launchctl", "setenv", "HC_RECONNECT_MS", LINEA_RIPROVA_MS], capture_output=True, timeout=10)
                esiti.append("HC_RECONNECT_MS in launchd")
        elif os.name == "nt":
            import winreg  # noqa: PLC0415
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as k:
                try:
                    attuale = winreg.QueryValueEx(k, "HC_RECONNECT_MS")[0]
                except OSError:
                    attuale = None
                if str(attuale) != LINEA_RIPROVA_MS:
                    winreg.SetValueEx(k, "HC_RECONNECT_MS", 0, winreg.REG_SZ, LINEA_RIPROVA_MS)
                    esiti.append("HC_RECONNECT_MS nell'utente")
            # L'avviso parte anche col valore già giusto, una volta: lo script di prima l'aveva scritto senza
            # avviso, e lì Explorer non lo vedeva fino al prossimo accesso. Il segno sta nella cache.
            segno = cache() / LINEA_AVVISATA
            if str(attuale) != LINEA_RIPROVA_MS or leggi(segno).get("avvisato") != LINEA_RIPROVA_MS:
                avvisa_ambiente()
                scrivi(segno, {"avvisato": LINEA_RIPROVA_MS})
    except (OSError, subprocess.SubprocessError) as e:
        esiti.append("HC_RECONNECT_MS non impostato (%s)" % type(e).__name__)
    return ", ".join(esiti) or "allineata"


def avvisa_ambiente() -> None:
    """WM_SETTINGCHANGE "Environment" a tutte le finestre, come [Environment]::SetEnvironmentVariable degli
    installatori ps1 (rev-5/12 n.40). Senza, Explorer tiene l'ambiente di prima fino al prossimo accesso, e Volta
    aperta da Start non vede HC_RECONNECT_MS. Un guasto qui non ferma niente: la variabile vale dal login dopo."""
    try:
        import ctypes  # noqa: PLC0415
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, None)
    except (OSError, AttributeError, ImportError):
        pass


def passo_linea() -> None:
    esito = linea_core()
    if esito != "allineata":
        print("LINEA: " + esito)


def passo_aiutante(fonte: Path) -> None:
    """porta_aiutante() dal repository scaricato, sul Mac. Gira a ogni controllo, anche ALLINEATO: un bundle
    che non è arrivato una volta arriva al giro dopo, senza aspettare una versione nuova del mod. Un guasto
    qui (passo()) lascia riuscita l'installazione del mod, e l'agente torna a python3."""
    if sys.platform == "darwin" and (fonte / "volta-core" / AIUTANTE).is_dir():
        porta_aiutante(fonte / "volta-core" / AIUTANTE, app_home() / AIUTANTE)


def porta_aiutante(origine: Path, arrivo: Path) -> None:
    """Copia il bundle firmato dell'aiutante nella cartella dell'app, solo se cambia: il permesso Gestione app
    va a quel bundle, e una copia identica non tocca niente. Il confronto guarda i byte e il bit di
    esecuzione. Copia accanto e poi rinomina: launchd non trova mai un bundle a metà. Un rifiuto rimette il
    bundle di prima e non lascia copie. La firma non si ricontrolla qui: la guarda aiutante_core() prima di usarlo."""
    def contenuto(radice: Path) -> dict:
        return ({r: ((radice / r).read_bytes(), (radice / r).stat().st_mode & 0o111) for r in file_di(radice)}
                if radice.is_dir() else {})
    if contenuto(origine) == contenuto(arrivo):
        return
    tmp = arrivo.with_name("." + arrivo.name + ".%d.nuovo" % os.getpid())
    prima = arrivo.with_name("." + arrivo.name + ".prima")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(prima, ignore_errors=True)
    spostato = False
    try:
        shutil.copytree(str(origine), str(tmp), symlinks=True)
        if arrivo.exists():
            os.replace(str(arrivo), str(prima))
            spostato = True
        os.replace(str(tmp), str(arrivo))
    except OSError:
        if spostato and not arrivo.exists():
            try:
                os.replace(str(prima), str(arrivo))
            except OSError:
                pass
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    shutil.rmtree(prima, ignore_errors=True)


def fonte_immagini() -> Path:
    return Path(os.environ.get("VOLTA_IMMAGINI") or Path.home() / ".claude" / "data" / "volta-immagini")


def immagini() -> dict:
    """Porta i WebP dei progetti nella cartella dell'app. Un file con la stessa dimensione e la stessa data
    di quello arrivato prima non si riscrive; uno cambiato passa da sostituisci(), così il mod che lo sta
    leggendo tiene quello di prima, intero. Si tolgono solo i .webp spariti dalla fonte. Senza la fonte, o
    con la fonte vuota (dati non ancora scaricati su questa macchina), non si tocca niente: le tessere non
    devono svuotarsi per una cartella che manca."""
    fonte = fonte_immagini()
    arrivo = app_home() / IMMAGINI
    nuove = {f.name: f for f in fonte.glob("*.webp") if f.is_file()} if fonte.is_dir() else {}
    if not nuove:
        return {"esito": "fonte vuota" if fonte.is_dir() else "nessuna fonte", "fonte": str(fonte), "copiate": 0, "tolte": 0}
    copiate = tolte = 0
    for nome, f in sorted(nuove.items()):
        dove = arrivo / nome
        s = f.stat()
        try:
            d = dove.stat()
            if d.st_size == s.st_size and int(d.st_mtime) == int(s.st_mtime):
                continue
        except OSError:
            pass
        sostituisci(f, dove)
        copiate += 1
    for vecchia in sorted(arrivo.glob("*.webp")):
        if vecchia.name not in nuove:
            vecchia.unlink()
            tolte += 1
    # L'elenco degli slug arrivati: le tessere (casa.js) mostrano l'immagine solo di chi c'è, e le iniziali
    # per gli altri. Si riscrive solo se cambia.
    elenco = arrivo / "elenco.json"
    testo = json.dumps(sorted(Path(n).stem for n in nuove), ensure_ascii=False) + "\n"
    try:
        prima = elenco.read_text(encoding="utf-8")
    except OSError:
        prima = None
    if prima != testo:
        tmp = elenco.with_name("elenco.json.%d.nuovo" % os.getpid())
        tmp.write_text(testo, encoding="utf-8")
        os.replace(str(tmp), str(elenco))
    return {"esito": "ok", "fonte": str(fonte), "copiate": copiate, "tolte": tolte, "totale": len(nuove)}


def passo_immagini() -> dict:
    """immagini() con l'esito in immagini-stato.json. Un guasto qui non ferma l'aggiornamento del mod."""
    try:
        d = immagini()
    except Exception as e:  # noqa: BLE001 le immagini sono un contorno: il mod va avanti anche senza
        d = {"esito": "errore", "motivo": "%s: %s" % (type(e).__name__, str(e)[:160])}
    d["controllato"] = time.time()
    try:
        scrivi(cache() / "immagini-stato.json", d)
    except OSError:
        pass
    if d["esito"] == "errore":
        print("IMMAGINI: errore, %s" % d["motivo"])
    elif d.get("copiate") or d.get("tolte"):
        print("IMMAGINI: %d copiate, %d tolte, %d in tutto" % (d["copiate"], d["tolte"], d["totale"]))
    return d


def impostazioni(f: Path) -> dict | None:
    """settings.json come dizionario, vuoto se il file manca; None se non si legge come JSON: allora non si tocca."""
    try:
        testo = f.read_text(encoding="utf-8") if f.exists() else "{}"
        dati = json.loads(testo or "{}")
    except (OSError, ValueError):
        return None
    return dati if isinstance(dati, dict) else None


def telemetria() -> bool:
    """Spegne la telemetria di Herdr nelle installazioni di prima (#5932, 17/11/2026). Le app costruite fino
    al 17/11 la tengono accesa quando settings.json non dice niente, e mandano un rapporto al giorno a
    telemetry.herdr.dev: qui la voce mancante diventa "telemetry": false, anche in un settings.json che non
    c'è ancora. Un valore scritto dalla persona resta suo (le build nuove non mandano comunque niente), e un
    file che non si legge come JSON non si tocca. Torna vero se ha scritto."""
    f = app_home() / "settings.json"
    dati = impostazioni(f)
    if dati is None or "telemetry" in dati:
        return False
    dati["telemetry"] = False
    try:
        scrivi(f, dati)
    except OSError:
        return False
    print("TELEMETRIA: spenta quella di Herdr in settings.json")
    return True


def leggibilita() -> bool:
    """I terminali partono leggibili (chiesto il 23/12/2026, #7503): Herdr di serie tiene interlinea 1 e colori
    intatti, e il testo grigio dei programmi non si leggeva. Le voci di LEGGIBILI che mancano in settings.json si
    scrivono una volta sola: il segno in volta-mod/ lascia libera la persona che poi le toglie. Non stanno nel
    layout perché lì vincerebbero su Impostazioni. Un valore già scritto resta, e un file che non si legge come
    JSON non si tocca. Torna vero se ha scritto."""
    segno = app_home() / "volta-mod" / LEGGIBILITA_FATTA
    if segno.exists():
        return False
    f = app_home() / "settings.json"
    dati = impostazioni(f)
    if dati is None:
        return False
    nuove = {k: v for k, v in LEGGIBILI.items() if k not in dati}
    try:
        if nuove:
            scrivi(f, dict(dati, **nuove))
        scrivi(segno, {"scritte": sorted(nuove)})
    except OSError:
        return False
    if nuove:
        print("LEGGIBILITÀ: interlinea e contrasto dei terminali scritti in settings.json")
    return bool(nuove)


def passo_genera() -> dict:
    """Lancia staccato il generatore delle immagini dei progetti nuovi, se arturo.json lo indica con
    `immagini_genera` (l'argv, con ~ per la casa: per esempio volta-immagini.py nuovi --max 3). Non lo
    aspetta: le immagini nuove arrivano nell'app al giro dopo. Il generatore tiene il suo lucchetto, così
    due giri vicini (mod e sistema) non lo fanno girare due volte. Senza la voce non parte niente: la voce
    va solo sulla macchina che genera, perché due macchine farebbero due immagini dello stesso progetto."""
    argv = config().get("immagini_genera")
    if not argv:
        return {"esito": "spento"}
    if not isinstance(argv, list) or not all(isinstance(x, str) and x for x in argv):
        d = {"esito": "errore", "motivo": "immagini_genera non è un elenco di parole: %s" % str(argv)[:80]}
    else:
        argv = [os.path.expanduser(x) for x in argv]
        staccato = ({"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
                    if os.name == "nt" else {"start_new_session": True})
        try:
            cache().mkdir(parents=True, exist_ok=True)
            with open(cache() / "immagini-genera.log", "ab") as log:
                p = subprocess.Popen(argv, stdout=log, stderr=log, stdin=subprocess.DEVNULL, close_fds=True, **staccato)
            d = {"esito": "lanciato", "pid": p.pid, "argv": argv}
        except OSError as e:
            d = {"esito": "errore", "motivo": "%s: %s" % (type(e).__name__, str(e)[:160])}
    d["controllato"] = time.time()
    try:
        scrivi(cache() / "immagini-genera.json", d)
    except OSError:
        pass
    if d["esito"] == "errore":
        print("GENERA: errore, %s" % d["motivo"])
    return d


class Occupata(Exception):
    """Volta sta lavorando e il mod non si scambia: `args[0]` è l'elenco dei lavori (#7080)."""


def installa(fonte: Path, versione: dict) -> tuple[bool, str, bool]:
    """Copia, controlla e scambia. Torna (riuscito, come o motivo, rosso): `rosso` è vero solo se il
    controllo del mod è girato e l'ha bocciato. Occupata se Volta sta lavorando al momento dello scambio: il
    controllo dura fino a due minuti, e un congedo cominciato lì in mezzo si interrompeva."""
    app = app_home()
    sorgente = fonte / "mods" / "arturo"
    if not (sorgente / "main.js").is_file():
        return False, "in %s non c'è mods/arturo" % fonte, False
    nuovo = app / "volta-mod" / "nuovo" / "arturo"
    shutil.rmtree(nuovo.parent, ignore_errors=True)
    try:
        shutil.copytree(str(sorgente), str(nuovo), ignore=shutil.ignore_patterns("__pycache__", "VERSIONE"))
        scrivi(nuovo / "VERSIONE", dict(versione, installato=time.time()))
        motivo, rosso = controlla_mod(nuovo)
        if motivo:
            return False, motivo, rosso
        lavori = occupato()
        if lavori:
            raise Occupata(lavori)
        come = scambia(nuovo, app / "mods" / "arturo", app / "volta-mod" / "prima" / "arturo")
    finally:
        shutil.rmtree(nuovo.parent, ignore_errors=True)
    contorno(fonte)
    scrivi(app / "volta-mod" / CONTORNO_FATTO, {"versione": versione.get("versione")})
    return True, come, False


def batte() -> float:
    return float(os.environ.get("VOLTA_LUCCHETTO_BATTE") or LUCCHETTO_BATTE)


def scaduto(l: Path, tetto: float) -> bool:
    """Vero se nessuno rinnova più il lucchetto `l`. Uno vecchio si guarda due volte: al risveglio del Mac il giro
    sospeso lo rinnova entro LUCCHETTO_BATTE secondi."""
    def vecchio() -> bool:
        return l.exists() and time.time() - l.stat().st_mtime > tetto

    if not vecchio():
        return False
    time.sleep(batte() * 1.5)
    return vecchio()


def lucchetto(nome: str = "mod", tetto: float = LUCCHETTO_VECCHIO) -> Path | None:
    """Un giro alla volta. Chi lo tiene lo rinnova finché vive (#6899, 25/12/2026): prima un download lungo, o il Mac
    che dormiva a metà giro, lo facevano sembrare vecchio, e un secondo giro scambiava il mod insieme al primo.
    `programmi` è quello di core, plugin e app (#7830)."""
    l = cache() / (nome + ".lucchetto")
    # la cartella tiene titoli e compiti delle sessioni, quella accanto gli handoff delle macchine che non rispondono
    # (cartellaHandoff di dati.js): le legge solo la persona, anche dov'erano nate aperte
    for d in (l.parent, l.parent.with_name("volta-handoff")):
        d.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            if os.name != "nt" and d.stat().st_mode & 0o077:
                d.chmod(0o700)
        except OSError:
            pass
    passo = batte()

    def rinnova() -> None:
        try:
            while True:
                time.sleep(passo)
                os.utime(str(l))
        except OSError:  # il giro è finito e il lucchetto non c'è più
            pass

    try:
        if scaduto(l, tetto):
            l.rmdir()
        l.mkdir()
    except OSError:
        return None
    threading.Thread(target=rinnova, daemon=True).start()
    return l


# Il mod non si installa a metà di un lavoro di Volta (#5582, 27/11/2026): volta.js scrive i lavori in corso
# (aprire, congedare, far nascere, spostare) in cache()/occupato.json, e lo riscrive ogni 10 s finché lavora.
# Un file più vecchio di OCCUPATO_FRESCO vuol dire Volta chiusa o mod fermo; lavori di fila da più di
# OCCUPATO_MAX sono appesi. In tutti e due i casi il file non ferma l'aggiornamento. Prima di installare,
# il controllo aspetta fino ad ATTESA_OCCUPATO secondi (VOLTA_ATTESA_OCCUPATO per i banchi), poi rimanda, e
# installa() riguarda subito prima dello scambio (#7080):
# volta.js rilancia il controllo appena la lista si svuota.
OCCUPATO_FRESCO = 30
OCCUPATO_MAX = 30 * 60
ATTESA_OCCUPATO = 60
PASSO_OCCUPATO = 2


def occupato() -> list:
    """I lavori in corso di Volta secondo occupato.json, o [] se il file manca, è vecchio o è appeso."""
    f = cache() / "occupato.json"
    try:
        eta = time.time() - f.stat().st_mtime
    except OSError:
        return []
    d = leggi(f)
    lavori = d.get("lavori")
    if not isinstance(lavori, list) or not lavori or eta > OCCUPATO_FRESCO:
        return []
    da = d.get("da")
    if isinstance(da, (int, float)) and time.time() - da / 1000 > OCCUPATO_MAX:
        return []
    return [str(x) for x in lavori]


def aspetta_libero() -> list:
    """Aspetta che Volta finisca i suoi lavori: torna [] appena è libera, o i lavori ancora in corso allo scadere."""
    fine = time.time() + float(os.environ.get("VOLTA_ATTESA_OCCUPATO") or ATTESA_OCCUPATO)
    while True:
        lavori = occupato()
        if not lavori or time.time() >= fine:
            return lavori
        time.sleep(min(PASSO_OCCUPATO, max(0.1, fine - time.time())))


def cmd_controlla(forza: bool = False) -> int:
    # La linea fra i core prima di tutto (#7243): al login senza rete scarica() fallisce, e i rami d'errore
    # escono prima. launchctl dimentica HC_RECONNECT_MS al riavvio. Vale anche senza aggiornamento automatico
    # del mod (SPENTO, MANUALE): la linea è di Volta, non del mod (rev-5/12 n.24).
    passo("linea", passo_linea)
    rotta = config_rotta()
    if rotta:  # senza, "SPENTO": gli aggiornamenti si fermavano e nessuno lo diceva
        segna("errore", motivo=rotta)
        print("ERRORE: " + rotta)
        return 1
    c = config()
    url = c.get("mod_sorgente")
    if not isinstance(url, str) or not url:
        print("SPENTO: arturo.json non ha mod_sorgente")
        return 0
    if c.get("mod_modo") == "manuale":
        print("MANUALE: il controllo è spento (volta_mod.py automatico lo riaccende)")
        return 0
    passo("agente", agente_aggiorna)
    l = lucchetto()
    if l is None:
        print("OCCUPATO: un altro controllo è in corso")
        return 0
    try:
        if passo("riparazione", ripara_mod):
            print("RIPARATO: mods/arturo mancava, è tornato il mod di prima")
        passo("immagini", passo_immagini)
        passo("generatore", passo_genera)
        passo("telemetria", telemetria)
        passo("leggibilità", leggibilita)
        passo("comando", comando_volta)
        installato = leggi(app_home() / "mods" / "arturo" / "VERSIONE")
        v = str(installato.get("versione") or "")
        messo = float(installato.get("installato") or 0)
        if v.startswith("locale") and time.time() - messo < TENUTA_LOCALE * 3600 and not forza:
            segna("locale", versione="locale", fino=messo + TENUTA_LOCALE * 3600)
            print("LOCALE: il mod è stato installato a mano, lo tengo per %d ore" % TENUTA_LOCALE)
            return 0
        fonte, motivo, tag = scarica(url, str(c.get("mod_ramo") or RAMO))
        if fonte is None and tag.get("compromesso"):
            # Stop subito, come Arturo (decisione del 21/11/2026): il mod resta quello installato, e il
            # piede e la barra dicono "possibile compromissione" (rigaMod di sessioni.js). Si ricontrolla a ogni
            # giro: il mod riparte da solo quando il tag più alto torna firmato. `dal` resta il primo rifiuto.
            prima = leggi(stato_file())
            dal = prima.get("dal") if prima.get("esito") == "compromesso" else None
            segna("compromesso", versione=tag.get("tag"), motivo=motivo, tag=tag.get("tag"),
                  tag_oggetto=tag.get("tag_oggetto"), dal=dal or time.time())
            print("COMPROMESSO: %s · il mod resta quello installato" % motivo)
            return 1
        if fonte is None:
            segna("errore", motivo=motivo)
            print("ERRORE: " + motivo)
            return 1
        versione = dict(versione_di(fonte.parent), **{k: tag[k] for k in ("tag", "n", "tag_oggetto", "sorgente")})
        if versione["versione"] == v:
            ricorda_tag(versione)
            fatto = app_home() / "volta-mod" / CONTORNO_FATTO

            def rifai() -> bool:
                # Un contorno() interrotto dopo scambia() (6/12/2026): volta.js uccide il controllo a 300 s, o
                # contorno() solleva. VERSIONE dice già la versione nuova, e layout, temi, firme, lanciatori e
                # questo script restavano vecchi fino alla versione dopo. Qui si rifà intero, una volta.
                # Un guasto che si ripete (un file bloccato da Windows) lo dice e basta: il giro resta
                # ALLINEATO, e tasti e aiutante si riallineano lo stesso, come prima (rev-5/12 n.25).
                contorno(fonte)
                scrivi(fatto, {"versione": v})
                return True
            # I tasti si riallineano anche a contorno già fatto: alla versione nuova il controllo gira ancora con lo
            # script di prima, e un tasto nuovo (⌘K, #5369) arrivava solo alla versione dopo (#5470). Lo stesso per
            # l'aiutante del core (#6466).
            if leggi(fatto).get("versione") == v or not passo("contorno", rifai):
                passo("tasti", tasti, fonte)
                passo("aiutante", passo_aiutante, fonte)
            segna("allineato", versione=versione["corta"])
            print("ALLINEATO %s" % versione["corta"])
            return 0
        prima = leggi(stato_file())
        if prima.get("rifiutata") == versione["versione"] and not forza:
            # Un'app nuova può caricare il mod che quella di prima bocciava: il blocco vale per la stessa app
            # (12/12/2026). Uno stato di prima non dice quale: si riprova una volta.
            app_ora = versione_app(*(herdr_app() or []))
            # Senza data (stato scritto da uno script di prima) vale come appena rifiutata.
            il = float(prima.get("rifiutata_il") or 0) or time.time()
            if prima.get("rifiutata_app") == app_ora and time.time() - il < RIPROVA_RIFIUTATA * 3600:
                segna("rifiutato", versione=versione["corta"], motivo=prima.get("motivo") or "", rifiutata_il=il, rifiutata_app=app_ora)
                print("RIFIUTATA %s: il controllo del mod era rosso, la riprovo fra %d ore o con una versione nuova del mod o dell'app"
                      % (versione["corta"], RIPROVA_RIFIUTATA))
                return 1
        lavori = aspetta_libero()
        if not lavori:
            try:
                riuscito, come, rosso = installa(fonte, versione)
            except Occupata as e:
                lavori = e.args[0]
        if lavori:
            segna("rimandato", versione=versione["corta"], lavori=lavori)
            print("RIMANDATO %s: Volta sta lavorando (%s), installo quando ha finito" % (versione["corta"], ", ".join(lavori)))
            return 0
        if not riuscito and rosso:
            segna("rifiutato", versione=versione["corta"], motivo=come, rifiutata=versione["versione"], rifiutata_il=time.time(),
                  rifiutata_app=versione_app(*(herdr_app() or [])))
            print("RIFIUTATO %s: %s" % (versione["corta"], come))
            return 1
        if not riuscito:
            segna("errore", versione=versione["corta"], motivo=come)
            print("ERRORE: il controllo del mod non è girato (%s), riprovo al prossimo giro" % come)
            return 1
        ricorda_tag(versione)
        segna("aggiornato", versione=versione["corta"], come=come, aggiornato=time.time(), tag=versione["tag"])
        print("AGGIORNATO %s (%s) · %s firmato" % (versione["corta"], come, versione["tag"]))
        return 0
    except Exception as e:  # noqa: BLE001 lo stato deve dire anche il guasto che nessuno aveva previsto
        segna("errore", motivo="%s: %s" % (type(e).__name__, str(e)[:160]))
        print("ERRORE: %s: %s" % (type(e).__name__, e))
        return 1
    finally:
        try:
            l.rmdir()
        except OSError:
            pass


def cmd_installa(argv: list) -> int:
    if len(argv) != 2 or argv[0] != "--da":
        print("uso: volta_mod.py installa --da <cartella arturo/>")
        return 2
    l = lucchetto()
    if l is None:
        print("OCCUPATO: un controllo è in corso, riprova fra poco")
        return 1
    try:
        lavori = aspetta_libero()
        if lavori:
            raise Occupata(lavori)
        adesso = time.time()
        riuscito, come, _ = installa(Path(argv[1]).resolve(), {"versione": "locale:%d" % adesso, "corta": "locale", "commit": "", "data": ""})
        if riuscito:
            passo("immagini", passo_immagini)
            passo("telemetria", telemetria)
            passo("leggibilità", leggibilita)
            passo("comando", comando_volta)
            segna("locale", versione="locale", fino=adesso + TENUTA_LOCALE * 3600)
        print(("INSTALLATO a mano (%s): resta %d ore" % (come, TENUTA_LOCALE)) if riuscito else "NON INSTALLATO: " + come)
        return 0 if riuscito else 1
    except Occupata as e:
        print("NON INSTALLATO: Volta sta lavorando (%s), riprova quando ha finito" % ", ".join(e.args[0]))
        return 1
    except Exception as e:  # noqa: BLE001
        segna("errore", motivo="installa --da: %s: %s" % (type(e).__name__, str(e)[:160]))
        print("NON INSTALLATO: %s: %s" % (type(e).__name__, e))
        return 1
    finally:
        try:
            l.rmdir()
        except OSError:
            pass


# --- Core, plugin e app (passo 5 del piano del 12/11/2026, #5370) ---------------------------------------
# Il mod si aggiorna dal suo repository; qui si aggiornano gli altri tre pezzi. Solo quando lancia il
# sistema (LaunchAgent o attività pianificata): dentro il mod un `hc update` o un riavvio dell'app
# fermerebbero la finestra che lo sta chiedendo.

# Secondi fra due giri di core, plugin e copia di Arturo. Il sistema lancia ogni ora: 50 minuti tengono il
# giro orario anche quando l'ora fra due lanci esce di qualche secondo più corta (12/11/2026, #5442).
OGNI_PROGRAMMI = 50 * 60
FASCIA_APP = (2, 6)               # ore locali in cui l'app può riavviarsi
FERMO_APP = 30 * 60               # secondi senza tastiera né mouse prima di riavviare l'app
APP_NUOVA = "Volta.app"           # il nome del pacchetto dal 12/11/2026
APP_VECCHIA = "Volta Celeste.app"
# Il canale dell'app sta in arturo.json (`app_canale`), come VOLTA_RELEASES in src/update.rs: è un indirizzo
# della rete privata e non va scritto in un repository pubblico.
# Le Releases di GitHub (F7, 29/11/2026) finiscono così: sono piatte per tag (v<versione>), senza la cartella app/.
GITHUB_ULTIMA = "/releases/latest/download"


def file_canale(canale: str, nome: str, versione: str = "") -> str:
    """L'indirizzo di latest.json, o di un file di una versione (changelog.md), con la regola di channel_url in
    src/update.rs. Un canale GitHub (<repo>/releases/latest/download) ha latest.json lì e i file della
    versione sotto il tag v<versione>; ogni altro canale (la rete privata, il file:// dei tester) ha app/."""
    canale = canale.rstrip("/")
    if canale.endswith(GITHUB_ULTIMA):
        if nome == "latest.json":
            return "%s/%s" % (canale, nome)
        return "%s/releases/download/v%s/%s" % (canale[:-len(GITHUB_ULTIMA)], versione, nome)
    if nome == "latest.json":
        return "%s/app/%s" % (canale, nome)
    return "%s/app/%s/%s" % (canale, versione, nome)


def programmi_file() -> Path:
    return cache() / "programmi-stato.json"


def dal_sistema(argv: list) -> bool:
    """Vero se il controllo lo lancia il sistema: il LaunchAgent (XPC_SERVICE_NAME è la sua etichetta) o
    l'attività di Windows (`controlla --sistema`)."""
    return os.environ.get("XPC_SERVICE_NAME") == ETICHETTA or "--sistema" in argv


def senza_claude() -> None:
    """Toglie da questo processo le variabili della sessione di Claude Code che lo ha lanciato (#6748). Ogni
    comando di hc avvia il core se è spento, e il core dà il suo ambiente a tutte le schede finché vive: con
    CLAUDE_CODE_CHILD_SESSION le sessioni aperte in Volta non salvano la trascrizione. Resta CLAUDE_CONFIG_DIR,
    che è una scelta della persona."""
    if not (os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_CODE_CHILD_SESSION")):
        return
    for v in list(os.environ):
        if (v.startswith("CLAUDE") and v != "CLAUDE_CONFIG_DIR") or v in ("AI_AGENT", "ARTURO_CODICE", "ARTURO_CONTINUA"):
            del os.environ[v]
    if os.environ.get("GIT_EDITOR") == "true":
        del os.environ["GIT_EDITOR"]


def argv_di(variabile: str, nome: str) -> list | None:
    """Un programma come elenco di argomenti: la variabile del banco (JSON), oppure il nome nel PATH o in
    ~/.local/bin. None se non c'è."""
    finto = os.environ.get(variabile)
    if finto:
        return json.loads(finto)
    fine = ".exe" if os.name == "nt" else ""
    trovato = shutil.which(nome) or str(Path.home() / ".local" / "bin" / (nome + fine))
    return [trovato] if os.path.exists(trovato) else None


def corri(argv: list, timeout: int, env: dict | None = None) -> tuple[int, str]:
    try:
        r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return 124, "%s non ha risposto in %d s" % (Path(str(argv[0])).name, timeout)
    except OSError as e:
        return 127, "%s non parte: %s" % (Path(str(argv[0])).name, e)
    return r.returncode, ((r.stdout or "") + "\n" + (r.stderr or "")).strip()


def apri_url(url: str, timeout: int):
    """Un indirizzo col nome di questo script: il canale di Herdr rifiuta con 403 il client di Python
    senza nome (Python-urllib), e il core non si aggiornava mai (12/11/2026)."""
    import urllib.request
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "volta-mod"}), timeout=timeout)  # noqa: S310


def scarica_testo(url: str, timeout: int = 30) -> str:
    with apri_url(url, timeout) as r:
        return r.read().decode("utf-8")


def piu_nuova(a: str, b: str) -> bool:
    """`a` viene dopo `b` (0.1.20 dopo 0.1.9; 0.2.0-rc.1 prima di 0.2.0). Come `newer` di src/update.rs."""
    def parti(v: str):
        v = v.strip().lstrip("v")
        base, _, pre = v.partition("-")
        numeri = []
        for x in base.split("."):
            try:
                numeri.append(int(x))
            except ValueError:
                numeri.append(0)
        return numeri, pre
    (na, pa), (nb, pb) = parti(a), parti(b)
    if na != nb:
        return na > nb
    return (not pa and bool(pb)) or (bool(pa) and bool(pb) and pa > pb)


ETICHETTA_CORE = "org.stellakamikaze.volta.core"   # LaunchAgent senza sandbox, solo per `hc update` (#6466)
# Il rifiuto di `hc update` quando macOS nega la scrittura nel bundle del core (protezione Gestione app, 25/11/2026).
RIFIUTO_GESTIONE = "the way it was installed"
# L'aiutante firmato Volta Core.app (#7847, 25/12/2026): i due file che scambia con questo script, i nomi stanno in main.c.
ETICHETTA_AIUTANTE = "org.stellakamikaze.volta.core-ora"
AIUTANTE_TETTO = 330   # secondi per l'esito: main.c ne concede 300 a `hc update` (VOLTA_AIUTANTE_TETTO per i banchi)


def richiesta_core() -> Path:
    """Il file con cui il controllo orario in sandbox chiede l'aggiornamento del core all'agente del core:
    l'agente lo guarda con WatchPaths (24/11/2026, #6466)."""
    return cache() / "core-richiesta.json"


def pid_in_sandbox(pid: int) -> bool:
    """Vero se il processo `pid` gira in una sandbox di macOS (`sandbox_check` di libSystem). VOLTA_PID_SANDBOX
    (pid separati da virgole) lo finge per il banco. Fuori dal Mac, o se la chiamata non va, falso."""
    finto = os.environ.get("VOLTA_PID_SANDBOX")
    if finto is not None:
        return str(pid) in [x.strip() for x in finto.split(",") if x.strip()]
    if sys.platform != "darwin":
        return False
    try:
        import ctypes
        libc = ctypes.CDLL("/usr/lib/libSystem.dylib")
        libc.sandbox_check.restype = ctypes.c_int
        return libc.sandbox_check(int(pid), None, 0) == 1
    except (OSError, AttributeError, ValueError):
        return False


def in_sandbox() -> bool:
    """Vero se questo script gira nella sandbox del controllo orario: VOLTA_SANDBOX=1 (lo mette il LaunchAgent),
    oppure la sandbox vera sul suo pid. VOLTA_SANDBOX=0 la nega per il banco."""
    v = os.environ.get("VOLTA_SANDBOX")
    if v in ("0", "1"):
        return v == "1"
    return pid_in_sandbox(os.getpid())


def socket_core() -> str:
    """Il socket del core di questa sessione hc, dove lo cerca hc 0.1.21: HC_SOCKET, altrimenti
    <XDG_STATE_HOME o ~/.local/state>/herdr-core/<HC_SESSION o default>/<sessione>.sock. Un socket messo
    nel config.toml di hc qui non si vede: il core risulta spento, e dalla sandbox hc non si chiama."""
    if os.environ.get("HC_SOCKET"):
        return os.environ["HC_SOCKET"]
    sessione = os.environ.get("HC_SESSION") or "default"
    stato = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return str(Path(stato) / "herdr-core" / sessione / (sessione + ".sock"))


def core_acceso() -> bool:
    """Vero se il core risponde sul suo socket. Solo un connect, senza hc: ogni comando di hc, anche
    `hc server status`, avvia il core quando è spento (prova del 26/11/2026 su una HC_SESSION vuota: uptime
    7 ms al primo status). Un socket rimasto da un core caduto rifiuta il connect: vale spento."""
    import socket  # noqa: PLC0415
    if not hasattr(socket, "AF_UNIX"):
        return False
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(2)
    try:
        s.connect(socket_core())
        return True
    except OSError:
        return False
    finally:
        s.close()


def lancia_aiutante(exe: Path, versione: str) -> tuple[int, str]:
    """`hc update --version <versione>` dall'aiutante firmato Volta Core.app, il solo programma col permesso Gestione
    app (#7847, 25/12/2026). Il permesso va a chi launchd lancia, e i figli lo ereditano: fino al 25/12 l'aiutante
    lanciava questo script, e il permesso passava a python3 e a tutto ciò che python3 carica. Ora nessun Python sta
    fra launchd e hc. Questo giro scrive in core-ora.txt la sola versione, fa caricare a launchd un job che lancia
    l'aiutante una volta, e aspetta core-esito.txt: l'uscita di hc e, in fondo, `volta-core <codice> <versione>`.

    Il job nasce e muore qui, non sta in LaunchAgents: launchd lega un job caricato all'impronta del programma di
    allora, e un bundle nuovo sotto un job vecchio non partirebbe più."""
    richiesta, esito = cache() / "core-ora.txt", cache() / "core-esito.txt"
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)*", versione) or len(versione) > 32:
        return 65, "la versione %r non è fatta di soli numeri e punti" % versione[:40]
    tetto = float(os.environ.get("VOLTA_AIUTANTE_TETTO") or AIUTANTE_TETTO)
    dominio = "gui/%d" % os.getuid()
    plist = cache() / (ETICHETTA_AIUTANTE + ".plist")
    fuori = ["launchctl", "bootout", dominio + "/" + ETICHETTA_AIUTANTE]
    try:
        esito.unlink(missing_ok=True)
        plist.write_text(plist_aiutante(exe), encoding="utf-8")
        tmp = richiesta.with_name(richiesta.name + ".%d.tmp" % os.getpid())
        tmp.write_text(versione + "\n", encoding="utf-8")
        os.replace(str(tmp), str(richiesta))
        corri(fuori, 30)
        rc, out = corri(["launchctl", "bootstrap", dominio, str(plist)], 30)
        if rc != 0:
            return 71, "launchd non carica l'aiutante Volta Core: " + ultima_riga(out)
        fine = time.time() + tetto
        while time.time() < fine:
            if esito.is_file():
                testo, _, coda = esito.read_text(encoding="utf-8", errors="replace").rstrip().rpartition("\n")
                m = re.fullmatch(r"volta-core (\d+) (\S+)", coda)
                if m and m.group(2) == versione:
                    return int(m.group(1)), testo.strip()
            time.sleep(0.2)
        return 124, "l'aiutante Volta Core non ha risposto in %d s: guarda ~/Library/Logs/volta-core.log" % tetto
    finally:
        corri(fuori, 30)
        for f in (richiesta, esito, plist):
            f.unlink(missing_ok=True)


def core(aiutante: tuple[Path | None, str] | None = None, agente: bool = False) -> dict:
    """Il core che gira (`hc server status`, non `hc --version`: il binario può essere già nuovo e la
    memoria no) contro core/latest.json di Herdr. Solo verso una versione più nuova; mai --force, mai
    `hc server stop`. Un core di un gestore di pacchetti (Homebrew) resta a lui.

    Dalla sandbox del controllo orario non aggiorna (24/11/2026, #6466): lì `launchctl bootstrap` esce con 5,
    hc avvia il core "directly" e il core nuovo eredita la sandbox, senza Documenti (22/11 su un portatile). Scrive
    la richiesta, e l'aggiorna l'agente del core, che non ha sandbox. L'aggiornamento riavvia il core: i terminali
    restano vivi, le finestre si staccano per qualche secondo. Come l'app, solo fra le 2 e le 6, e sul Mac e su
    Windows a computer fermo da 30 minuti.

    Dalla sandbox, a core spento, non chiama hc (26/11/2026, #6740): `hc server status` avvierebbe il core
    dentro la sandbox, e le schede di un tester nuovo non leggerebbero Documenti fin dal primo giorno.

    Neanche l'agente del core (`agente`) chiama hc a core spento (6/12/2026): gira ogni ora fuori dalla
    sandbox, e un core fermato apposta (`hc server stop`) tornava acceso entro un'ora. Un core spento non va
    aggiornato. Senza socket Unix (Windows) core_acceso() non sa rispondere, e lì l'agente non c'è.

    `aiutante` è aiutante_core() già letto da cmd_core_aggiorna: con un aiutante buono `hc update` lo lancia lui
    (lancia_aiutante). Senza, e nei giri che non sono dell'agente, lo lancia questo script, coi permessi che ha."""
    hc = argv_di("VOLTA_HC", "hc")
    if not hc:
        return {"esito": "assente"}
    if in_sandbox() and not core_acceso():
        return {"esito": "spento", "motivo": "dalla sandbox non avvio il core: nascerebbe senza Documenti"}
    if agente and os.name != "nt" and not core_acceso():
        return {"esito": "spento", "motivo": "il core è spento: l'agente non lo riaccende"}
    rc, out = corri(hc + ["server", "status"], 30)
    try:
        s = json.loads(out.strip().splitlines()[-1]) if rc == 0 and out.strip() else {}
    except ValueError:
        s = {}
    gira = str(s.get("version") or "")
    if not gira:
        return {"esito": "spento", "motivo": ultima_riga(out)}
    if s.get("installed_by"):
        return {"esito": "gestito", "versione": gira, "da": s["installed_by"]}
    base = os.environ.get("HERDR_RELEASES_URL") or "https://releases.herdr.dev"
    try:
        ultima = str(json.loads(scarica_testo(base.rstrip("/") + "/core/latest.json")).get("version") or "")
    except Exception as e:  # noqa: BLE001 senza rete il giro dopo riprova
        return {"esito": "errore", "versione": gira, "motivo": "core/latest.json: %s" % str(e)[:160]}
    if not ultima or not piu_nuova(ultima, gira):
        richiesta_core().unlink(missing_ok=True)
        return {"esito": "allineato", "versione": gira}
    if in_sandbox():
        if leggi(richiesta_core()).get("verso") != ultima:  # riscritta solo se cambia: WatchPaths sveglia l'agente
            scrivi(richiesta_core(), {"verso": ultima, "il": time.time()})
        return {"esito": "rimandato", "versione": gira, "verso": ultima,
                "motivo": "dalla sandbox non aggiorno: lo fa l'agente del core"}
    if not FASCIA_APP[0] <= ora_locale() < FASCIA_APP[1]:
        return {"esito": "attesa", "versione": gira, "verso": ultima, "attesa": "fuori fascia"}
    # Anche su Windows (12/12/2026): l'attività oraria lanciava hc update con la persona al computer.
    if (sys.platform == "darwin" or os.name == "nt") and fermo_da() < FERMO_APP:
        return {"esito": "attesa", "versione": gira, "verso": ultima, "attesa": "computer in uso"}
    exe, senza_aiutante = aiutante or (None, "")
    rc, out = lancia_aiutante(exe, ultima) if exe else corri(hc + ["update", "--version", ultima, "--json"], 300)
    if rc != 0 and RIFIUTO_GESTIONE in out.lower():
        # macOS nega la scrittura nel bundle del core al processo responsabile (#6466): serve il gesto della persona
        if not exe and not senza_aiutante:
            senza_aiutante = aiutante_core()[1] or "questo giro è partito a mano, e l'aiutante lo usa solo l'agente"
        gesto = ("accendi Volta Core in Impostazioni > Privacy e sicurezza > Gestione app" if exe else
                 "l'aiutante Volta Core non si usa (%s): reinstalla il mod, poi accendilo in Gestione app" % senza_aiutante)
        return {"esito": "serve Gestione app", "versione": gira, "verso": ultima,
                "motivo": "il core resta a %s: %s" % (gira, gesto)}
    if rc != 0:
        return {"esito": "errore", "versione": gira, "verso": ultima, "motivo": ultima_riga(out)}
    richiesta_core().unlink(missing_ok=True)
    rc, out = corri(hc + ["server", "status"], 30)
    try:
        pid = int(json.loads(out.strip().splitlines()[-1]).get("pid") or 0) if rc == 0 and out.strip() else 0
    except (ValueError, TypeError):
        pid = 0
    if pid and pid_in_sandbox(pid):
        return {"esito": "errore", "versione": ultima, "prima": gira,
                "motivo": "core in sandbox (pid %d): le schede non leggono Documenti, va riavviato da una shell libera" % pid}
    return {"esito": "aggiornato", "versione": ultima, "prima": gira}


def aspetta_programmi() -> Path | None:
    """Il lucchetto di `programmi()`, aspettato fino a 10 minuti (VOLTA_CORE_ATTESA per i banchi); None se resta preso."""
    fine = time.time() + float(os.environ.get("VOLTA_CORE_ATTESA") or 600)
    while True:
        l = lucchetto("programmi", PROGRAMMI_VECCHIO)
        if l is not None or time.time() >= fine:
            return l
        time.sleep(5)


def cmd_core_aggiorna() -> int:
    """Il giro dell'agente del core (`org.stellakamikaze.volta.core`, senza sandbox): `core()` col lucchetto
    di `programmi()`, esito nel campo `core` di programmi-stato.json con `libero`, cioè se questo processo
    girava fuori dalla sandbox. Non tocca Documenti. Il lucchetto si aspetta fino a 10 minuti: la richiesta
    arriva proprio mentre il giro in sandbox lo tiene."""
    l = aspetta_programmi()
    if l is None:
        print("OCCUPATO: il giro dei programmi tiene il lucchetto, riprovo al prossimo giro")
        return 0
    try:
        stato = leggi(programmi_file())
        aiutante = aiutante_core()
        try:
            d = core(aiutante, agente=True)
        except Exception as e:  # noqa: BLE001 lo stato deve dire anche il guasto imprevisto
            d = {"esito": "errore", "motivo": "%s: %s" % (type(e).__name__, str(e)[:160])}
        d.update(il=time.time(), libero=not in_sandbox(), da="agente del core",
                 aiutante="Volta Core" if aiutante[0] else "python3: " + aiutante[1])
        stato["core"] = d
        scrivi(programmi_file(), stato)
        print("CORE: %s%s" % (d.get("esito"), (" · " + str(d["motivo"])) if d.get("motivo") else ""))
        return 1 if d.get("esito") in ("errore", "serve Gestione app") else 0
    finally:
        try:
            l.rmdir()
        except OSError:
            pass


def plugin(prima: dict) -> dict:
    """Il plugin di Arturo con la sua procedura (`aggiornamenti.py applica`): tag firmato, sha del catalogo,
    MANIFEST, la scelta "manuali" della persona. Una possibile compromissione non si riprova per
    RIPROVA_RIFIUTATA ore: l'avviso resta nel piede e nella barra di Claude Code."""
    if prima.get("esito") == "compromesso" and time.time() - float(prima.get("il") or 0) < RIPROVA_RIFIUTATA * 3600:
        return prima
    voce = voce_plugin()
    percorso = str(voce.get("installPath") or "")
    script = Path(percorso) / "bin" / "aggiornamenti.py"
    if not percorso or not script.is_file():
        return {"esito": "assente"}
    versione = str(voce.get("version") or "")
    # ARTURO_ATTESA_MAX=0: dalla chiusura di una sessione applica aspetta che Claude Code esca; qui non
    # si chiude niente, e le sessioni aperte tengono la loro copia del plugin.
    rc, out = corri([sys.executable, str(script), "applica"], 900, env=dict(os.environ, ARTURO_ATTESA_MAX="0"))
    if "POSSIBILE COMPROMISSIONE" in out or rc == 3:
        return {"esito": "compromesso", "versione": versione, "il": time.time(), "motivo": ultima_riga(out)}
    riga = next((x.strip() for x in out.splitlines() if x.strip().startswith(("APPLICATO", "GIÀ AGGIORNATO"))), "")
    if riga.startswith("APPLICATO"):
        return {"esito": "aggiornato", "prima": versione, "motivo": riga[:200]}
    if rc != 0:
        return {"esito": "errore", "versione": versione, "motivo": ultima_riga(out)}
    return {"esito": "allineato", "versione": versione}


def casa_claude() -> Path:
    """La cartella di Claude: CLAUDE_CONFIG_DIR, altrimenti ~/.claude, come casaClaude() di config.js (#7848)."""
    return Path(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")))


def voce_plugin() -> dict:
    """La voce del plugin di Arturo in installed_plugins.json di Claude Code, o un dizionario vuoto."""
    elenco = leggi(Path(os.environ.get("VOLTA_PLUGINS") or casa_claude() / "plugins" / "installed_plugins.json"))
    voci = (elenco.get("plugins") or {}).get("arturo@arturo") or []
    return voci[0] if voci and isinstance(voci[0], dict) else {}


def radice_di() -> tuple[Path | None, str]:
    """Dove sta Arturo, e chi lo dice. Nell'ordine: "config", cioè `radice` di arturo.json o la cartella sopra
    `bin/arturo` della voce `arturo` (come config() di config.js); "file", cioè ~/.claude/arturo/radice, che il
    plugin di Arturo riscrive a ogni sessione; "plugin", cioè installPath di installed_plugins.json. Gli
    ultimi due servono a chi ha Arturo come plugin e niente `radice` in arturo.json (#6217, 20/11/2026). Per
    ultimo "clone", cioè ~/.claude se ha bin/arturo: chi ha Arturo come clone non ha né il file né la voce (#7161).
    (None, "") se nessuno lo dice."""
    c = config()
    r = c.get("radice")
    if not (isinstance(r, str) and r):
        voce = c.get("arturo")
        bin_ = Path(str(voce[-1])) if isinstance(voce, list) and voce else None
        r = str(bin_.parent.parent) if bin_ and bin_.name == "arturo" and bin_.parent.name == "bin" else ""
    fonte = "config"
    if not r:
        fonte = "file"
        try:
            r = (casa_claude() / "arturo" / "radice").read_text(encoding="utf-8").strip()
        except (OSError, ValueError):
            r = ""
    if not r:
        fonte = "plugin"
        r = str(voce_plugin().get("installPath") or "")
    if not r and (Path.home() / ".claude" / "bin" / "arturo").is_file():
        fonte = "clone"
        r = str(Path.home() / ".claude")
    return (Path(os.path.expanduser(r)), fonte) if r else (None, "")


def radice_arturo() -> Path | None:
    """L'Arturo che il mod legge (radice_di). None se nessuno lo nomina."""
    return radice_di()[0]


def copia_arturo() -> dict:
    """Porta avanti la copia di Arturo che Volta legge (un clone o un worktree, come arturo-herdr), solo con
    un fast-forward e solo se è pulita: un file tracciato modificato, un commit suo o un ramo senza remoto la
    lasciano com'è, con esito "ferma". ~/.claude resta fuori: lì Arturo e la config si aggiornano da sé
    (12/11/2026, #5442: la copia era indietro su due Mac, e la colonna dei progetti con lei)."""
    radice = radice_arturo()
    if radice is None:
        return {"esito": "assente", "motivo": "arturo.json non nomina la copia di Arturo"}
    if radice_di()[1] in ("file", "plugin"):
        # Solo una copia che arturo.json nomina si porta avanti: l'Arturo installato come plugin lo aggiorna plugin().
        return {"esito": "assente", "motivo": "%s è l'Arturo installato: si aggiorna con la sua procedura" % radice}
    if radice.resolve() == (Path.home() / ".claude").resolve():
        return {"esito": "assente", "motivo": "~/.claude si aggiorna da sé"}
    if os.environ.get("VOLTA_SANDBOX") and in_protetta(radice):
        # il controllo orario gira in sandbox e lì non entra: una copia in Documenti la porta avanti il giro
        # lanciato dalla finestra, o si sposta fuori (~/src/arturo-herdr, 19/11/2026)
        return {"esito": "ferma", "motivo": "%s sta in una cartella protetta di macOS: il controllo orario non ci entra" % radice}
    if not radice.is_dir():
        return {"esito": "assente", "motivo": "%s non c'è" % radice}
    rc, cima = git(["rev-parse", "--show-toplevel"], cwd=radice, timeout=20)
    if rc != 0 or Path(cima).resolve() != radice.resolve():
        # Una cartella dentro un altro repository non è una copia sua: quel repository non si tocca.
        return {"esito": "assente", "motivo": "%s non è una copia git" % radice}

    def sporca() -> str:
        # --no-optional-locks: il controllo non prende il lucchetto dell'indice a una sessione che lavora lì.
        rc, out = git(["--no-optional-locks", "status", "--porcelain", "--untracked-files=no"], cwd=radice, timeout=30)
        if rc != 0:
            return "git status: " + ultima_riga(out)
        righe_ = [x for x in out.splitlines() if x.strip()]
        return "%d file modificati" % len(righe_) if righe_ else ""

    rc, ramo = git(["symbolic-ref", "--quiet", "--short", "HEAD"], cwd=radice, timeout=20)
    if rc != 0 or not ramo:
        return {"esito": "ferma", "motivo": "HEAD staccato"}
    rc_r, remoto = git(["config", "--get", "branch.%s.remote" % ramo], cwd=radice, timeout=20)
    rc_u, unione = git(["config", "--get", "branch.%s.merge" % ramo], cwd=radice, timeout=20)
    if rc_r != 0 or rc_u != 0 or not remoto or not unione or remoto == ".":
        return {"esito": "ferma", "ramo": ramo, "motivo": "il ramo %s non segue un ramo remoto" % ramo}
    motivo = sporca()
    if motivo:
        return {"esito": "ferma", "ramo": ramo, "motivo": motivo}
    rc, out = git(["fetch", "--quiet", remoto, unione], cwd=radice)
    if rc != 0:
        return {"esito": "errore", "ramo": ramo, "motivo": "fetch: " + ultima_riga(out)}
    rc, conti = git(["rev-list", "--left-right", "--count", "HEAD...@{upstream}"], cwd=radice, timeout=30)
    try:
        suoi, nuovi = (int(x) for x in conti.split())
    except ValueError:
        return {"esito": "errore", "ramo": ramo, "motivo": "rev-list: " + ultima_riga(conti)}
    _, prima = git(["rev-parse", "--short", "HEAD"], cwd=radice, timeout=20)
    if suoi:
        return {"esito": "ferma", "ramo": ramo, "versione": prima, "motivo": "%d commit suoi, non sul remoto" % suoi}
    if not nuovi:
        return {"esito": "allineato", "ramo": ramo, "versione": prima}
    motivo = sporca()  # di nuovo: durante il fetch una sessione può aver toccato un file
    if motivo:
        return {"esito": "ferma", "ramo": ramo, "versione": prima, "motivo": motivo}
    rc, out = git(["merge", "--ff-only", "--quiet", "@{upstream}"], cwd=radice, timeout=60)
    if rc != 0:
        return {"esito": "errore", "ramo": ramo, "versione": prima, "motivo": "merge --ff-only: " + ultima_riga(out)}
    _, dopo = git(["rev-parse", "--short", "HEAD"], cwd=radice, timeout=20)
    return {"esito": "aggiornato", "ramo": ramo, "versione": dopo, "prima": prima,
            "motivo": "%s → %s, %d commit" % (prima, dopo, nuovi)}


def fermo_da() -> float:
    """Secondi senza tastiera né mouse (HIDIdleTime sul Mac, GetLastInputInfo su Windows). VOLTA_FERMO lo
    finge per il banco."""
    if os.environ.get("VOLTA_FERMO"):
        return float(os.environ["VOLTA_FERMO"])
    if os.name == "nt":
        # Come volta_davanti.py (12/12/2026). Se non si misura rende 0: l'aggiornamento si rimanda.
        try:
            import ctypes
            k = ctypes.windll.kernel32
            sessione = ctypes.c_uint(0)
            # la sessione 0 (ssh, servizi) non ha desktop: il suo "ultimo input" non è la persona
            if not k.ProcessIdToSessionId(k.GetCurrentProcessId(), ctypes.byref(sessione)) or sessione.value == 0:
                return 0.0

            class Ultimo(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
            u = Ultimo()
            u.cbSize = ctypes.sizeof(Ultimo)
            if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(u)):
                return 0.0
            return ((k.GetTickCount() - u.dwTime) & 0xFFFFFFFF) / 1000.0
        except Exception:  # noqa: BLE001 senza misura l'aggiornamento aspetta
            return 0.0
    rc, out = corri(["/usr/sbin/ioreg", "-c", "IOHIDSystem"], 20)
    for riga in out.splitlines():
        if "HIDIdleTime" in riga:
            try:
                return int(riga.rsplit("=", 1)[1].strip()) / 1e9
            except (ValueError, IndexError):
                break
    return 0.0


def ora_locale() -> int:
    return int(os.environ["VOLTA_ORA"]) if os.environ.get("VOLTA_ORA") else time.localtime().tm_hour


def pacchetto_app() -> Path | None:
    """Il pacchetto installato: dove porta il collegamento ~/.local/bin/herdr-app (…/X.app/Contents/MacOS/X)."""
    if os.environ.get("VOLTA_APP_PACCHETTO"):
        return Path(os.environ["VOLTA_APP_PACCHETTO"])
    eseguibile = Path(os.path.realpath(str(Path.home() / ".local" / "bin" / "herdr-app")))
    pacchetto = eseguibile.parent.parent.parent
    return pacchetto if pacchetto.suffix == ".app" and eseguibile.is_file() else None


def versione_app(*argv: Path | str) -> str:
    """La versione che dice il programma di Volta (un eseguibile, o l'argv di herdr_app()); "" se non risponde."""
    if not argv:
        return ""
    rc, out = corri([*map(str, argv), "--version"], 30)
    return out.strip().splitlines()[-1].replace("herdr-app ", "").strip() if rc == 0 and out.strip() else ""


def app_aperta(app: list, pacchetto: Path | None = None) -> bool:
    """La finestra risponde a `herdr-app status`, oppure un processo gira dal pacchetto."""
    rc, _ = corri(app + ["status"], 20)
    if rc == 0:
        return True
    if pacchetto is None or os.environ.get("VOLTA_HERDR_APP"):
        return False
    rc, _ = corri(["/usr/bin/pgrep", "-f", str(pacchetto) + "/Contents/MacOS/"], 10)
    return rc == 0


def firme() -> Path:
    """La cartella delle firme di Volta (#6244): accanto a questo script, nel repository (arturo/firme) come
    nella cartella dell'app, dove la porta contorno(). VOLTA_FIRME la indica al banco."""
    return Path(os.environ.get("VOLTA_FIRME") or Path(__file__).resolve().parent / "firme")


REQUISITO_APP = "volta-app.requisito"   # identificatore e impronta del certificato che firma Volta.app
REQUISITO_CORE = "volta-core.requisito"   # lo stesso per l'aiutante Volta Core.app (#6466)


def firma_buona(pacchetto: Path, nome: str = REQUISITO_APP) -> str:
    """"" se il pacchetto è firmato col certificato di Volta, riconosciuto dall'impronta (firme()/
    volta-app.requisito, #6244, 21/11/2026), e la firma regge; altrimenti il motivo. Un certificato col nome
    giusto e un'altra impronta, una firma ad hoc o nessuna firma non passano. VOLTA_CODESIGN (JSON) è il
    codesign del banco."""
    try:
        requisito = (firme() / nome).read_text(encoding="utf-8").strip()
    except OSError:
        requisito = ""
    if 'certificate leaf = H"' not in requisito:
        return "manca il requisito della firma (%s): non uso un pacchetto che non so riconoscere" % nome
    codesign = argv_di("VOLTA_CODESIGN", "/usr/bin/codesign") or ["/usr/bin/codesign"]
    rc, out = corri(codesign + ["--verify", "--deep", "--strict", "-R=" + requisito, str(pacchetto)], 60)
    return "" if rc == 0 else "il pacchetto non è firmato col certificato di Volta: " + (ultima_riga(out) or "rc %d" % rc)


def pacco_buono(pacco: Path, sha: str) -> str:
    """"" se il pacchetto dell'app ha lo sha256 atteso, nessun percorso fuori posto e dentro l'eseguibile di
    Volta.app; altrimenti il motivo. Lo usano lo spostamento in Volta.app e lo specchio."""
    import hashlib
    import tarfile
    if hashlib.sha256(pacco.read_bytes()).hexdigest() != sha.lower():
        return "il pacchetto scaricato è rovinato (sha256 diverso)"
    try:
        with tarfile.open(pacco) as t:
            membri = t.getmembers()
    except (tarfile.TarError, OSError, EOFError) as e:
        return "il pacchetto scaricato non si apre: %s" % str(e)[:120]
    nomi = [membro.name for membro in membri]
    for membro in membri:
        nome = membro.name
        if nome.startswith(("/", "..")) or "/../" in nome or nome.endswith("/.."):
            return "il pacchetto ha un percorso fuori posto: %s" % nome
        # Solo file e cartelle: un collegamento porterebbe la scrittura fuori dalla cartella di lavoro, e il
        # Python 3.9 di sistema (quello del LaunchAgent) estrae senza filtro, prima del controllo della firma (#7321).
        if not (membro.isfile() or membro.isdir()):
            return "il pacchetto ha un collegamento o un file speciale: %s" % nome
    if not any(nome in (APP_NUOVA + "/Contents/MacOS/Volta", "./" + APP_NUOVA + "/Contents/MacOS/Volta") for nome in nomi):
        return "nel pacchetto non c'è %s/Contents/MacOS/Volta" % APP_NUOVA
    return ""


SPECCHIO_PACCO = "herdr-app-macos-aarch64.tar.gz"


def specchio() -> dict:
    """Lo specchio delle release per chi sta fuori dalla rete privata (#6217, 20/11/2026). `app_specchio` di
    arturo.json è il repository GitHub delle release ("proprietario/nome"); senza quella voce è spento.
    `gh release download` (l'accesso è di gh, nessun token passa da qui) porta l'ultima release in
    <cache>/canale/app/<versione>/, il pacchetto passa pacco_buono, e per ultimo si scrive
    <cache>/canale/app/latest.json con l'indirizzo file:// del pacchetto. L'app lo legge da lì: il suo
    `app_canale` è file://<cache>/canale. Mai verso una versione più vecchia; restano la versione nuova e
    quella di prima."""
    import re
    repo = config().get("app_specchio")
    if not isinstance(repo, str) or not repo.strip():
        return {"esito": "spento"}
    repo = repo.strip()
    gh = argv_di("VOLTA_GH", "gh")
    if not gh:
        return {"esito": "errore", "motivo": SENZA_GH}
    canale = cache() / "canale"
    lavoro = canale / "scarico.noindex"
    if lavoro.exists():
        togli(lavoro)
    lavoro.mkdir(parents=True)
    try:
        scarico = gh + ["release", "download", "--repo", repo, "--dir", str(lavoro)]
        rc, out = corri(scarico + ["--pattern", "latest.json"], 120)
        if rc != 0:
            return {"esito": "errore", "motivo": "gh release download di latest.json: %s" % (ultima_riga(out) or "rc %d" % rc)}
        m = leggi(lavoro / "latest.json")
        bersagli = m.get("targets") if isinstance(m.get("targets"), dict) else {}
        voce = bersagli.get("macos-aarch64") if isinstance(bersagli.get("macos-aarch64"), dict) else {}
        versione, sha = str(m.get("version") or ""), str(voce.get("sha256") or "").lower()
        # la versione diventa il nome di una cartella: solo lettere, cifre, punto, più e trattino
        if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+-]*", versione) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            return {"esito": "errore", "motivo": "latest.json della release senza versione o sha256 leggibili"}
        qui = leggi(canale / "app" / "latest.json")
        qui_voce = (qui.get("targets") or {}).get("macos-aarch64") or {} if isinstance(qui.get("targets"), dict) else {}
        qui_versione = str(qui.get("version") or "")
        arrivo = canale / "app" / versione
        if qui_versione == versione and str(qui_voce.get("sha256") or "") == sha and (arrivo / SPECCHIO_PACCO).is_file():
            return {"esito": "allineato", "versione": versione}
        if qui_versione and piu_nuova(qui_versione, versione):
            return {"esito": "allineato", "versione": qui_versione, "motivo": "la release è %s, più vecchia" % versione}
        rc, out = corri(scarico + ["--pattern", SPECCHIO_PACCO, "--pattern", "changelog.md"], 900)
        pacco = lavoro / SPECCHIO_PACCO
        if rc != 0 or not pacco.is_file():
            return {"esito": "errore", "verso": versione, "motivo": "gh release download del pacchetto: %s" % (ultima_riga(out) or "rc %d" % rc)}
        guasto = pacco_buono(pacco, sha)
        if guasto:
            return {"esito": "errore", "verso": versione, "motivo": guasto}
        arrivo.mkdir(parents=True, exist_ok=True)
        os.replace(str(pacco), str(arrivo / SPECCHIO_PACCO))
        if (lavoro / "changelog.md").is_file():
            os.replace(str(lavoro / "changelog.md"), str(arrivo / "changelog.md"))
        # latest.json per ultimo e in modo atomico: l'app trova sempre un pacchetto completo
        scrivi(canale / "app" / "latest.json", {"version": versione, "targets": {"macos-aarch64": {
            "url": (arrivo / SPECCHIO_PACCO).resolve().as_uri(), "sha256": sha}}})
        for vecchia in (canale / "app").iterdir():
            if vecchia.is_dir() and vecchia.name not in (versione, qui_versione):
                togli(vecchia)
        return {"esito": "aggiornato", "versione": versione, "prima": qui_versione}
    finally:
        if lavoro.exists():
            togli(lavoro)


def passo_specchio(stato: dict) -> dict:
    """Un giro dello specchio dentro lo stato dei programmi. Spento non lascia traccia: sulle macchine che
    hanno il canale in rete la voce non compare."""
    try:
        d = specchio()
    except Exception as e:  # noqa: BLE001 un pezzo rotto non ferma gli altri
        d = {"esito": "errore", "motivo": "%s: %s" % (type(e).__name__, str(e)[:160])}
    if d.get("esito") == "spento":
        stato.pop("specchio", None)
    else:
        stato["specchio"] = dict(d, il=time.time())
    return d


def cmd_specchio() -> int:
    """Lo specchio da solo, per l'installatore dei tester e `volta-beta aggiorna`. Prende il lucchetto di programmi()
    (25/12/2026): riscrive lo stesso programmi-stato.json, e senza copriva l'esito di un giro orario in corso, o i due
    scaricavano nella stessa cartella."""
    l = aspetta_programmi()
    if l is None:
        print(json.dumps({"esito": "errore", "motivo": "un altro aggiornamento è in corso: riprova fra qualche minuto"}))
        return 1
    try:
        stato = leggi(programmi_file())
        d = passo_specchio(stato)
        if d.get("esito") != "spento":
            scrivi(programmi_file(), stato)
        print(json.dumps(d, ensure_ascii=True))
        return 1 if d.get("esito") == "errore" else 0
    finally:
        try:
            l.rmdir()
        except OSError:
            pass


def sposta_app(vecchio: Path, app: list) -> dict:
    """La prima volta: `Volta Celeste.app` diventa `Volta.app`. Un'app 0.1.15 non sa leggere un pacchetto
    `Volta.app` (src/update.rs prima del 12/11/2026), quindi la prima reinstallazione la fa questo script:
    scarica dal canale, controlla sha256, firma e versione, chiude l'app, mette il pacchetto nuovo accanto,
    sposta il collegamento ~/.local/bin/herdr-app e riapre. Il pacchetto vecchio resta in volta-prima-<v>.
    Dopo, gli aggiornamenti li scarica l'app da sola."""
    import tarfile
    canale = str(os.environ.get("VOLTA_RELEASES_URL") or config().get("app_canale") or "").rstrip("/")
    if not canale:
        return {"esito": "attesa", "motivo": "arturo.json non ha app_canale: lo spostamento in Volta.app aspetta"}
    try:
        m = json.loads(scarica_testo(file_canale(canale, "latest.json")))
        voce = (m.get("targets") or {}).get("macos-aarch64") or {}
        versione, url, sha = str(m.get("version") or ""), str(voce.get("url") or ""), str(voce.get("sha256") or "")
    except Exception as e:  # noqa: BLE001
        return {"esito": "errore", "motivo": "latest.json del canale: %s" % str(e)[:160]}
    adesso = versione_app(vecchio / "Contents" / "MacOS" / "Volta Celeste")
    if not (versione and url and sha):
        return {"esito": "errore", "motivo": "latest.json del canale senza versione, indirizzo o sha256"}
    if adesso and piu_nuova(adesso, versione):
        return {"esito": "allineato", "versione": adesso, "motivo": "il canale ha %s, più vecchia" % versione}
    lavoro = vecchio.parent / (APP_NUOVA + ".scarico.noindex")
    nuovo = vecchio.parent / APP_NUOVA
    if nuovo.exists():
        return {"esito": "errore", "motivo": "%s c'è già accanto a %s: non lo sovrascrivo" % (APP_NUOVA, APP_VECCHIA)}
    if lavoro.exists():
        togli(lavoro)
    lavoro.mkdir(parents=True)
    try:
        pacco = lavoro / "app.tar.gz"
        with apri_url(url, 600) as r, open(pacco, "wb") as f:
            shutil.copyfileobj(r, f)
        guasto = pacco_buono(pacco, sha)
        if guasto:
            return {"esito": "errore", "motivo": guasto}
        with tarfile.open(pacco) as t:
            if hasattr(tarfile, "data_filter"):
                t.extractall(str(lavoro), filter="data")  # niente link né permessi fuori posto
            else:
                t.extractall(str(lavoro))  # noqa: S202 percorsi controllati sopra
        estratto = lavoro / APP_NUOVA
        eseguibile = estratto / "Contents" / "MacOS" / "Volta"
        if not eseguibile.is_file():
            return {"esito": "errore", "motivo": "nel pacchetto non c'è %s/Contents/MacOS/Volta" % APP_NUOVA}
        motivo = firma_buona(estratto)
        if motivo:
            return {"esito": "errore", "motivo": motivo}
        if versione_app(eseguibile) != versione:
            return {"esito": "errore", "motivo": "il pacchetto scaricato non risponde come %s" % versione}
        aperta = app_aperta(app, vecchio)
        if aperta:
            corri(app + ["do", "app.quit"], 30)
            for _ in range(60):
                if not app_aperta(app, vecchio):
                    break
                time.sleep(1)
            else:
                return {"esito": "errore", "motivo": "l'app non si è chiusa in 60 secondi: riprovo la notte dopo"}
        os.replace(str(estratto), str(nuovo))
        collegamento = Path.home() / ".local" / "bin" / "herdr-app"
        if collegamento.is_symlink() or not collegamento.exists():
            tmp = collegamento.with_name("herdr-app.%d.nuovo" % os.getpid())
            tmp.unlink(missing_ok=True)
            os.symlink(str(nuovo / "Contents" / "MacOS" / "Volta"), str(tmp))
            os.replace(str(tmp), str(collegamento))
        prima = vecchio.parent / ("volta-prima-%s" % (adesso or "vecchia"))
        n = 2
        while prima.exists():
            prima = vecchio.parent / ("volta-prima-%s-%d" % (adesso or "vecchia", n))
            n += 1
        prima.mkdir()
        os.replace(str(vecchio), str(prima / APP_VECCHIA))
        if aperta and not os.environ.get("VOLTA_NO_APRI"):
            corri(["/usr/bin/open", str(nuovo)], 30)
        return {"esito": "spostato", "versione": versione, "prima": adesso, "riaperta": aperta}
    finally:
        if lavoro.exists():
            togli(lavoro)


def versione_canale_app() -> str:
    """La versione che il canale di Volta pubblica oggi (latest.json, file_canale), o "" se il canale non si legge.
    L'indirizzo è lo stesso che usa l'app: VOLTA_RELEASES_URL, poi `app_canale` di arturo.json."""
    canale = str(os.environ.get("VOLTA_RELEASES_URL") or config().get("app_canale") or "").rstrip("/")
    if not canale:
        return ""
    try:
        return str(json.loads(scarica_testo(file_canale(canale, "latest.json"))).get("version") or "")
    except Exception:  # noqa: BLE001 un canale giù non è un guasto dell'app
        return ""


def app_windows() -> dict:
    """Su Windows l'app non si aggiorna da sola: la compila una persona (o Claude) dal ramo volta. La barra deve
    dire quando la versione installata (`herdr-app --version`) è indietro rispetto al canale, altrimenti un
    Volta vecchio passa per aggiornato (#6423, 23/11/2026). Esito `ricompila` se il canale ha una versione
    più nuova, `allineato` se è la stessa o più vecchia, `assente` se Volta non è installata, `attesa` se
    il canale non risponde."""
    esistenti = [p for p in volta_installata() if p.is_file()]
    if not esistenti:
        return {"esito": "assente"}
    qui = versione_app(esistenti[0])
    if not qui:
        return {"esito": "errore", "motivo": "herdr-app --version non risponde"}
    canale = versione_canale_app()
    if not canale:
        return {"esito": "attesa", "versione": qui, "motivo": "il canale non risponde"}
    if piu_nuova(canale, qui):
        return {"esito": "ricompila", "versione": qui, "canale": canale,
                "motivo": "Volta è la %s, il canale ha la %s: ricompila dal ramo volta" % (qui, canale)}
    return {"esito": "allineato", "versione": qui, "canale": canale}


def app_volta(prima: dict) -> dict:
    """L'app, solo sul Mac, solo fra le 2 e le 6 e a computer fermo da 30 minuti: si riavvia nella versione
    che ha già scaricato (`herdr-app do app.update`, i terminali restano vivi nel core). La prima volta
    sposta `Volta Celeste.app` in `Volta.app` (sposta_app). Su Windows non aggiorna niente: confronta la
    versione col canale e dice se serve ricompilare (app_windows)."""
    if os.name == "nt" and not os.environ.get("VOLTA_APP_PACCHETTO"):
        return app_windows()
    if sys.platform != "darwin" and not os.environ.get("VOLTA_APP_PACCHETTO"):
        return {"esito": "assente", "motivo": "solo sul Mac"}
    pacchetto = pacchetto_app()
    app = herdr_app()
    if pacchetto is None or not app:
        return {"esito": "assente"}
    ora = ora_locale()
    # Fuori fascia o col computer in uso resta l'esito di prima, con il motivo dell'attesa.
    if not FASCIA_APP[0] <= ora < FASCIA_APP[1]:
        return dict(prima, attesa="fuori fascia") if prima else {"esito": "attesa", "attesa": "fuori fascia"}
    if fermo_da() < FERMO_APP:
        return dict(prima, attesa="computer in uso") if prima else {"esito": "attesa", "attesa": "computer in uso"}
    if pacchetto.name == APP_VECCHIA:
        return sposta_app(pacchetto, app)
    ricevuta = pacchetto.with_name(pacchetto.name + ".new.json.noindex")
    pronta = str(leggi(ricevuta).get("version") or "")
    if not pronta:
        return {"esito": "allineato", "versione": versione_app(pacchetto / "Contents" / "MacOS" / "Volta")}
    if not app_aperta(app, pacchetto):
        return {"esito": "attesa", "versione": pronta, "motivo": "l'app è chiusa: la versione nuova entra alla prossima apertura"}
    rc, out = corri(app + ["do", "app.update"], 60)
    if rc != 0 or "no update is ready" in out:
        return {"esito": "errore", "versione": pronta, "motivo": ultima_riga(out) or "app.update rc %d" % rc}
    return {"esito": "riavviata", "versione": pronta}


PROVA_VECCHIA = 6   # ore: oltre, un core di prova senza claude dentro si chiude
PROVA_NOME = "hzp"   # il nome delle sessioni di core che le prove di Volta avviano (prova-dal-vero.py)


def eta_secondi(etime: str) -> int:
    """L'etime di ps ([[gg-]hh:]mm:ss) in secondi; -1 se non si legge."""
    try:
        giorni, _, resto = etime.strip().rpartition("-")
        parti = [int(x) for x in resto.split(":")]
        while len(parti) < 3:
            parti.insert(0, 0)
        return int(giorni or 0) * 86400 + parti[0] * 3600 + parti[1] * 60 + parti[2]
    except ValueError:
        return -1


def processi() -> list:
    """[(pid, ppid, secondi, comando)] da ps, o dal file di VOLTA_PS nei banchi."""
    finto = os.environ.get("VOLTA_PS")
    if finto:
        testo = Path(finto).read_text(encoding="utf-8")
    else:
        rc, testo = corri(["ps", "-axo", "pid=,ppid=,etime=,command="], 30)
        if rc != 0:
            return []
    righe = []
    for r in testo.splitlines():
        c = r.split(None, 3)
        if len(c) == 4 and c[0].isdigit() and c[1].isdigit():
            righe.append((int(c[0]), int(c[1]), eta_secondi(c[2]), c[3]))
    return righe


def socket_di(pid: int) -> list:
    """I socket unix che il processo tiene aperti (lsof), o quelli di VOLTA_SOCKET nei banchi."""
    finto = os.environ.get("VOLTA_SOCKET")
    if finto:
        return list(json.loads(finto).get(str(pid)) or [])
    rc, testo = corri(["lsof", "-a", "-p", str(pid), "-U", "-F", "n"], 30)
    return [r[1:] for r in testo.splitlines() if r.startswith("n") and r.endswith(".sock")] if rc == 0 else []


def prove(chiudi: bool = False) -> dict:
    """I core di prova rimasti accesi: le istanze con un HC_SESSION che comincia per hzp, che le prove avviano e non
    chiudono. Fino al 12/12/2026 contava ogni nome diverso da default: a chi lavora in HC_SESSION=lavoro il giro
    orario chiudeva server ed editor. Il 14/11/2026 su un portatile ce n'erano tre, dall'8 e dal 12/11, con nove shell vuote."""
    if os.name == "nt":
        return {"esito": "saltato", "motivo": "solo macOS e Linux"}
    tutti = processi()
    figli: dict = {}
    for pid, ppid, _, _ in tutti:
        figli.setdefault(ppid, []).append(pid)
    comando = {pid: cmd for pid, _, _, cmd in tutti}

    def discendenti(pid: int) -> list:
        fuori, coda = [], list(figli.get(pid, []))
        while coda:
            p = coda.pop()
            fuori.append(p)
            coda.extend(figli.get(p, []))
        return fuori

    trovati = []
    for pid, _, eta, cmd in tutti:
        # il core è l'eseguibile herdr-core (o hc) lanciato con --hc-launchd, non una riga che lo nomina;
        # il percorso può avere spazi ("Herdr Core.app"), quindi si taglia sull'opzione, non sugli spazi
        eseguibile, opzione, _ = cmd.partition(" --hc-launchd")
        if not opzione or Path(eseguibile).name not in ("herdr-core", "hc"):
            continue
        sessioni = [Path(s).name for s in socket_di(pid) if ".holder." not in Path(s).name]
        if not sessioni or not all(s.startswith(PROVA_NOME) for s in sessioni):
            continue
        sotto = discendenti(pid)
        con_claude = any("claude" in comando.get(p, "") for p in sotto)
        if eta < PROVA_VECCHIA * 3600 or con_claude:
            continue
        trovati.append({"pid": pid, "sessione": sessioni[0][:-5], "ore": eta // 3600,
                        "hold": [p for p in figli.get(pid, []) if " hold " in comando.get(p, "")]})
    chiusi = []
    if chiudi:
        for t in trovati:
            for p in t["hold"] + [t["pid"]]:
                try:
                    os.kill(p, signal.SIGTERM)
                except OSError:
                    continue
            chiusi.append(t["pid"])
    return {"esito": "chiusi" if chiusi else ("trovati" if trovati else "nessuno"), "prove": trovati, "chiusi": chiusi}


def programmi(forza: bool = False) -> dict:
    """Un giro su core, plugin, copia di Arturo e app. I primi tre al più ogni OGNI_PROGRAMMI secondi, l'app a ogni giro
    del sistema (fa da sé i controlli di fascia e di riposo). L'esito va in programmi-stato.json."""
    l = lucchetto("programmi", PROGRAMMI_VECCHIO)
    if l is None:
        return {"occupato": True}
    try:
        stato = leggi(programmi_file())
        adesso = time.time()
        if forza or adesso - float(stato.get("giro") or 0) >= OGNI_PROGRAMMI:
            for nome, fare in (("core", core), ("plugin", lambda: plugin(stato.get("plugin") or {})), ("copia", copia_arturo)):
                try:
                    nuovo = fare()
                    if nome == "core" and copre_agente(stato.get("core") or {}, nuovo):
                        continue
                    stato[nome] = nuovo
                    stato[nome].setdefault("il", time.time())  # un plugin compromesso tiene l'ora del blocco
                except Exception as e:  # noqa: BLE001 un pezzo rotto non ferma gli altri
                    stato[nome] = {"esito": "errore", "motivo": "%s: %s" % (type(e).__name__, str(e)[:160])}
            stato["giro"] = adesso
        passo_specchio(stato)  # prima dell'app: la notte l'app trova già la release nuova
        try:
            stato["app"] = dict(app_volta(stato.get("app") or {}), il=time.time())
        except Exception as e:  # noqa: BLE001
            stato["app"] = {"esito": "errore", "motivo": "%s: %s" % (type(e).__name__, str(e)[:160]), "il": time.time()}
        try:
            stato["prove"] = dict(prove(chiudi=True), il=time.time())
        except Exception as e:  # noqa: BLE001
            stato["prove"] = {"esito": "errore", "motivo": "%s: %s" % (type(e).__name__, str(e)[:160]), "il": time.time()}
        scrivi(programmi_file(), stato)
        return stato
    finally:
        try:
            l.rmdir()
        except OSError:
            pass


def copre_agente(prima: dict, nuovo: dict) -> bool:
    """Vero se il `rimandato` del giro in sandbox coprirebbe un rifiuto dell'agente del core verso la stessa
    versione (#6466): il 25/11 l'errore dell'agente spariva sotto "rimandato" e il rifiuto non si vedeva."""
    return (nuovo.get("esito") == "rimandato" and prima.get("da") == "agente del core"
            and prima.get("esito") in ("errore", "serve Gestione app") and prima.get("verso") == nuovo.get("verso"))


PROTETTE = ("Documents", "Desktop", "Downloads")


def profilo_sandbox() -> str:
    """Il profilo di sandbox-exec del controllo orario: Documenti, Scrivania e Download negati (19/11/2026).
    Da launchd un programma non di sistema che tocca Documenti apre il dialogo dei permessi di macOS su uno
    schermo spesso vuoto, e finché nessuno risponde Documenti resta bloccato per tutta la macchina (il Mac fisso,
    18 e 19/11). Negato dalla sandbox, lo stesso accesso fallisce subito e nessun dialogo si apre. La casa
    va col percorso reale: la sandbox confronta quello."""
    case = {str(Path.home()), os.path.realpath(str(Path.home()))}
    vie = " ".join('(subpath "%s/%s")' % (c, d) for c in sorted(case) for d in PROTETTE)
    return "(version 1)(allow default)(deny file-read* file-write* %s)" % vie


def in_protetta(p: Path) -> bool:
    """Vero se `p` sta in Documenti, Scrivania o Download della casa (senza entrarci: niente resolve)."""
    casa = os.path.realpath(str(Path.home()))
    q = os.path.abspath(os.path.expanduser(str(p)))
    for c in {str(Path.home()), casa}:
        if any(q == os.path.join(c, d) or q.startswith(os.path.join(c, d) + os.sep) for d in PROTETTE):
            return True
    return False


# --- Log e diagnosi (step 7 della revisione, 18/11/2026) ------------------------------------------------
# I tre log dei LaunchAgent (volta-mod, volta-sync e volta-canale) crescevano senza fine: launchd scrive in
# coda e non li accorcia mai. L'app scrive il suo volta.log con una rotazione sua (src/applog.rs).
# `volta diagnosi` mette in un archivio quello che serve a capire un guasto, senza testi né segreti.

LOG_MAX = 1024 * 1024        # byte: oltre, un log del sistema passa a <nome>.1.log
LOG_TENUTI = 3               # quanti log vecchi restano per nome
LOG_SISTEMA = ("volta-mod.log", "volta-sync.log", "volta-canale.log")
DIAGNOSI_CODA = 256 * 1024   # byte: di ogni log entra solo la coda
DIAGNOSI_GIORNI = 3          # giorni del registro nell'archivio
DIAGNOSI_UGUALI = 100        # errori.jsonl: quante righe restano per ogni coppia evento ed esito
DIAGNOSI_PARZIALI = 5        # e quante per un giro parziale: una macchina spenta ne scrive migliaia al giorno
SEGNO_COMANDO = "# volta: lanciatore scritto da volta_mod.py"


def cartella_log_sistema() -> Path:
    """Dove i LaunchAgent scrivono i loro log (VOLTA_LOGS per i banchi)."""
    return Path(os.environ.get("VOLTA_LOGS") or Path.home() / "Library" / "Logs")


def cartella_log_app() -> Path | None:
    """La cartella di volta.log, con le regole di dir() in src/applog.rs."""
    if os.environ.get("VOLTA_LOG_DIR"):
        return Path(os.environ["VOLTA_LOG_DIR"])
    if os.environ.get("HERDR_APP_HOME"):
        return app_home() / "logs"
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "Volta" / "Logs" if os.environ.get("LOCALAPPDATA") else None
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "Volta"
    stato = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(stato) / "volta"


def vecchio_log(f: Path, n: int) -> Path:
    """volta-mod.log -> volta-mod.1.log, volta-mod.2.log, …"""
    return f.with_name("%s.%d%s" % (f.stem, n, f.suffix))


def ruota_log() -> list:
    """Un log del sistema oltre LOG_MAX si copia in <nome>.1.log (i vecchi scalano fino a LOG_TENUTI) e si
    svuota sul posto. Svuotare e non rinominare: launchd tiene il file aperto in coda (O_APPEND), e dopo una
    rinomina continuerebbe a scrivere nel .1. Le righe scritte fra la copia e lo svuotamento si perdono: è
    una finestra di millisecondi, una volta per mega. Torna i nomi ruotati; non solleva."""
    try:
        massimo = int(os.environ.get("VOLTA_LOG_MAX") or LOG_MAX)
    except ValueError:
        massimo = LOG_MAX
    ruotati = []
    for nome in LOG_SISTEMA:
        f = cartella_log_sistema() / nome
        try:
            if not f.is_file() or f.stat().st_size <= massimo:
                continue
            vecchio_log(f, LOG_TENUTI).unlink(missing_ok=True)
            for n in range(LOG_TENUTI - 1, 0, -1):
                if vecchio_log(f, n).exists():
                    os.replace(str(vecchio_log(f, n)), str(vecchio_log(f, n + 1)))
            shutil.copyfile(str(f), str(vecchio_log(f, 1)))
            with open(f, "r+b") as fh:
                fh.truncate(0)
            ruotati.append(nome)
        except OSError:
            continue
    return ruotati


def cartella_comandi() -> Path:
    return Path(os.environ.get("VOLTA_BIN") or Path.home() / ".local" / "bin")


# I sottocomandi di questo script che il comando `volta` gli passa; il resto va a herdr-app (VOLTA.md: `volta`
# è un alias di `herdr-app`). Nessuno di questi nomi è un comando di herdr-app (do, status, ls, check, …).
DI_VOLTA_MOD = ("diagnosi", "stato", "log", "controlla", "installa", "attiva", "disattiva", "automatico", "manuale",
                "immagini", "programmi", "specchio", "prove")


def comando_volta() -> str:
    """Scrive il comando `volta` in ~/.local/bin, accanto a herdr-app: `volta diagnosi`, `volta stato` e gli
    altri DI_VOLTA_MOD passano a questo script, ogni altro argomento a herdr-app. Solo sul Mac e su Linux,
    solo per la finestra vera (non per una casa di prova), e mai sopra un `volta` che non ha il segno di
    questo script (Volta.js, per esempio, ha un comando con lo stesso nome). Torna l'esito; non solleva."""
    if os.name == "nt":
        return "windows: python volta_mod.py"
    if os.environ.get("HERDR_APP_HOME") and not os.environ.get("VOLTA_BIN"):
        return "casa di prova"
    f = cartella_comandi() / "volta"
    testo = ('#!/bin/sh\n%s\ncase "$1" in\n  %s)\n    exec /usr/bin/env python3 "%s" "$@" ;;\nesac\n'
             'exec "$(dirname "$0")/herdr-app" "$@"\n' % (SEGNO_COMANDO, "|".join(DI_VOLTA_MOD), app_home() / "volta_mod.py"))
    try:
        if f.exists() or f.is_symlink():
            prima = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
            if SEGNO_COMANDO not in prima:
                return "c'è già un altro volta"
            if prima == testo:
                return "c'è"
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(".volta.%d.tmp" % os.getpid())
        tmp.write_text(testo, encoding="utf-8")
        tmp.chmod(0o755)
        os.replace(str(tmp), str(f))
        return "scritto"
    except OSError as e:
        return "non scritto: %s" % str(e)[:120]


# Quello che non esce mai da questa macchina in un archivio di diagnosi. L'ordine conta: prima le
# credenziali dentro gli indirizzi, poi chiavi e token per forma, poi chiave=valore, poi le email.
SEGRETI = (
    (r"://[^/\s:@]+:[^/\s@]+@", "://<credenziali>@"),
    (r"\b(?:sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9]{8,}|github_pat_[A-Za-z0-9_]{8,}|xox[abprs]-[A-Za-z0-9-]{8,}"
     r"|AKIA[0-9A-Z]{12,}|AIza[0-9A-Za-z_-]{20,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9._-]{10,})", "<segreto>"),
    (r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}", r"\1 <segreto>"),
    (r"(?i)\b(password|passwd|pwd|token|secret|api[_-]?key|access[_-]?key|chiave|parola)(\"?\s*[=:]\s*\"?)[^\s\",;&]+",
     r"\1\2<segreto>"),
    (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "<email>"),
)


def senza_casa(testo: str) -> str:
    """La casa della persona scritta come ~."""
    import re  # noqa: PLC0415
    casa = str(Path.home())
    for c in sorted({casa, casa.replace("\\", "/"), casa.replace("\\", "\\\\"), os.path.realpath(casa)}, key=len, reverse=True):
        if len(c) > 3:
            testo = re.sub(re.escape(c) + r"(?![\w-])", "~", testo)
    return testo


# I percorsi che nella diagnosi restano leggibili: sono di Volta o del sistema, e non dicono su cosa lavora la persona.
VIE_NOTE = ("~/.config/herdr-app", "~/.config/herdr-core", "~/.cache/volta", "~/.cache/volta-registro", "~/.local/bin",
            "~/.local/state/volta", "~/.cargo/registry", "~/Library/Logs", "~/Library/LaunchAgents", "~/AppData/Local/Volta",
            "/usr", "/bin", "/sbin", "/opt/homebrew", "/home/linuxbrew", "/System", "/Applications", "/Library", "/etc",
            "/dev", "/rustc", "C:/Windows", "C:/Program Files")
VIE_ESATTE = ("~", "~/.claude", "~/.claude.json", "~/.claude/settings.json")
# Nomi di programmi: un progetto che si chiama così non si può togliere dai log senza renderli illeggibili.
NOMI_COMUNI = ("arturo", "claude", "herdr", "volta")
# Un percorso assoluto in un testo: ~/…, /…, C:\\… o \\\\server\\…. Dopo uno spazio continua solo se più avanti c'è
# un'altra barra ("/Volumes/Disco Uno/x"); fra virgolette vale fino alla virgoletta.
_VIA = r"(?:~(?=[/\\])|(?<![\w.~>/\\])(?:[A-Za-z]:(?=[/\\])|(?=/(?!/))|(?=\\\\)))"
_PEZZO = r"[^\s'\"`<>|,;:()\[\]{}]"
_PAROLA = r"[^\s'\"`<>|,;:()\[\]{}/\\~]"


class Etichette:
    """I nomi di progetti, cartelle e macchine scritti come etichette (progetto-1, cartella-2, macchina-1), le
    stesse in tutto l'archivio: si capisce che due righe parlano della stessa macchina, non quale sia
    (revisione del 12/12/2026, #7503). I nomi si imparano dal registro e da sessioni.json, che non entra."""

    def __init__(self):
        self.date = {"progetto": {}, "cartella": {}, "macchina": {}}
        self.fatti = {}
        self.schemi = None

    def una(self, tipo: str, valore: str) -> str:
        di = self.date[tipo]
        chiave = valore if tipo == "cartella" else valore.lower()
        if chiave not in di:
            di[chiave] = "%s-%d" % (tipo, len(di) + 1)
            self.fatti, self.schemi = {}, None
        return di[chiave]

    def macchina(self, v: str) -> str:
        v = v.strip()
        return v if v in ("", "qui") or v.startswith("macchina-") else self.una("macchina", v)

    def via(self, v: str) -> str:
        """Un percorso intero: noto resta, gli altri diventano cartella-N, con /… se sta dentro una cartella già nota."""
        import re  # noqa: PLC0415
        p = re.sub(r"[/\\]+", "/", senza_casa(v)).rstrip("/") or "/"
        if ".." not in p.split("/") and (p in VIE_ESATTE or any(p == n or p.startswith(n + "/") for n in VIE_NOTE)):
            return p
        sopra = p
        while sopra:
            if sopra in self.date["cartella"]:
                return self.date["cartella"][sopra] + ("" if sopra == p else "/…")
            sopra = sopra.rpartition("/")[0]
        # "/fine" e "/rename" sono comandi, "/Users/ada" lo riduce pulisci_testo.
        if re.fullmatch(r"/[^/]*|/(?:Users|home)/[^/]+", p):
            return p
        return self.una("cartella", p)

    def impara(self, d) -> None:
        """I nomi dentro una riga del registro o dentro sessioni.json."""
        if isinstance(d, list):
            for x in d:
                self.impara(x)
        if not isinstance(d, dict):
            return
        for k, v in d.items():
            if isinstance(v, (dict, list)) and k != "alias":
                self.impara(v)
            elif k in ("macchina", "host") and isinstance(v, str):
                self.macchina(v)
            elif k in ("alias", "spente"):
                for x in v if isinstance(v, list) else str(v).split(","):
                    self.macchina(str(x))
            elif k == "progetto" and isinstance(v, str) and v:
                self.una("progetto", v)
            elif k == "cartella" and isinstance(v, str) and v:
                self.via(v)

    def testo(self, t: str) -> str:
        """Un testo libero (un errore, una riga di log): percorsi, progetti e macchine noti diventano etichette."""
        if t not in self.fatti:
            nuovo = self._testo(t)
            self.fatti[t] = nuovo
        return self.fatti[t]

    def _testo(self, t: str) -> str:
        import re  # noqa: PLC0415
        t = senza_casa(t.replace("file://", "file: "))
        # Le cartelle note per prime: un nome con uno spazio in fondo non si riconosce dalla forma.
        for c in sorted(self.date["cartella"], key=len, reverse=True):
            if " " in c and c in t:
                t = t.replace(c, self.date["cartella"][c])
        # La forma di Claude Code, -Users-ada-Progetti-x: una cartella intera in un nome solo.
        t = re.sub(r"(?<![\w/\\])(?:[A-Za-z]-)?-(?:Users|home|private|Volumes)-" + _PEZZO + "+",
                   lambda m: self.una("cartella", m[0]), t)
        t = re.sub("(['\"`])(" + _VIA + r"[/\\][^'\"`\n]*?)(?=\\*\1)", lambda m: m[1] + self.via(m[2]), t)
        t = re.sub(_VIA + r"[/\\]" + _PEZZO + "*(?:(?: " + _PAROLA + r"{1,40}){1,4}[/\\]" + _PEZZO + "*)*",
                   lambda m: self.via(m[0]), t)
        t = re.sub(r"\b(non rispondono|machines): ([^\"\\\n]+)",
                   lambda m: m[1] + ": " + ", ".join(self.macchina(x) for x in m[2].split(",")), t)
        t = re.sub(r"[\w-]+\.ts\.net\b", "<rete>.ts.net", t)
        t = re.sub(r"\b(connect to host )(\S+)", lambda m: m[1] + self.macchina(m[2]), t)
        if self.schemi is None:
            self.schemi = {}
            for tipo, corto in (("progetto", 4), ("macchina", 3)):
                nomi = sorted((n for n in self.date[tipo] if len(n) >= corto and n not in NOMI_COMUNI), key=len, reverse=True)
                if nomi:
                    self.schemi[tipo] = re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % "|".join(map(re.escape, nomi)), re.I)
        for tipo, schema in self.schemi.items():
            t = schema.sub(lambda m, di=self.date[tipo]: di.get(m[0].lower(), m[0]), t)
        return t

    def dati(self, d, campo: str = ""):
        """Un valore JSON, campo per campo: le chiavi non cambiano, salvo quelle che sono un percorso."""
        if isinstance(d, dict):
            return {(self.testo(k) if "/" in k or "\\" in k else k): self.dati(v, k) for k, v in d.items()}
        if isinstance(d, list):
            return [self.dati(x, campo) for x in d]
        if not isinstance(d, str) or not d or campo in ("ora", "evento", "fonte", "livello", "esito"):
            return d
        if campo in ("macchina", "host"):
            return self.macchina(d)
        if campo == "spente":
            return ", ".join(self.macchina(x) for x in d.split(","))
        if campo == "progetto":
            return self.una("progetto", d)
        if campo in ("cartella", "casa", "config"):
            return self.via(d)
        return self.testo(d)

    def file(self, nome: str, testo: str) -> str:
        """Il contenuto di un file dell'archivio. Un JSON si cambia nei valori, il resto come testo."""
        try:
            if nome.endswith(".json"):
                return json.dumps(self.dati(json.loads(testo)), ensure_ascii=False, indent=2)
        except ValueError:
            return self.testo(testo)
        if not nome.endswith(".jsonl"):
            return "\n".join(self.testo(r) for r in testo.split("\n"))
        righe = []
        for riga in testo.splitlines():
            try:
                righe.append(json.dumps(self.dati(json.loads(riga)), ensure_ascii=False, separators=(",", ":")))
            except ValueError:
                righe.append(self.testo(riga))
        return "\n".join(righe) + ("\n" if righe else "")


def errori_scelti(righe: list) -> list:
    """Le righe di errori.jsonl. Il tetto è per evento ed esito, le più recenti: con un tetto solo i giri
    parziali di una macchina spenta coprivano i guasti veri. Quelle tolte si contano in una riga `altre`."""
    gruppi = {}
    for i, d in enumerate(righe):
        gruppi.setdefault((str(d.get("evento")), str(d.get("esito"))), []).append(i)
    tenute, conti = set(), []
    for (evento, esito), dove in gruppi.items():
        tetto = DIAGNOSI_PARZIALI if esito == "parziale" else DIAGNOSI_UGUALI
        tenute.update(dove[-tetto:])
        if len(dove) > tetto:
            conti.append({"evento": evento, "esito": esito, "altre": len(dove) - tetto, "da": righe[dove[0]].get("ora")})
    return conti + [d for i, d in enumerate(righe) if i in tenute]


def pulisci_testo(testo: str) -> str:
    """Il testo come entra nell'archivio: la casa diventa ~, il nome della persona nei percorsi <utente>,
    i segreti e le email spariscono."""
    import re  # noqa: PLC0415
    testo = senza_casa(testo)
    testo = re.sub(r"(?i)([/\\](?:Users|home)[/\\])[^/\\\s\"']+", r"\1<utente>", testo)
    for schema, al_posto in SEGRETI:
        testo = re.sub(schema, al_posto, testo)
    return testo


def coda_di(f: Path, quanti: int = DIAGNOSI_CODA) -> str:
    """Gli ultimi `quanti` byte di un file, da una riga intera."""
    try:
        with open(f, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            n = fh.tell()
            fh.seek(max(0, n - quanti))
            dati = fh.read()
    except OSError:
        return ""
    if n > quanti and b"\n" in dati:
        dati = dati.split(b"\n", 1)[1]
    return dati.decode("utf-8", errors="replace")


def versioni() -> dict:
    """Versioni di app, mod, core, claude e del sistema. Un programma che manca dice "assente"."""
    import platform  # noqa: PLC0415
    v = {"sistema": platform.platform(), "python": platform.python_version(),
         "mod": leggi(app_home() / "mods" / "arturo" / "VERSIONE"), "volta_mod": leggi(stato_file()).get("esito")}
    app = herdr_app()
    if app:
        rc, out = corri(app + ["--version"], 20)
        v["app"] = ultima_riga(out) if rc == 0 else "rc %d: %s" % (rc, ultima_riga(out))
    else:
        v["app"] = "assente"
    hc = argv_di("VOLTA_HC", "hc")
    if hc and in_sandbox() and not core_acceso():
        v["core"] = "spento (dalla sandbox non lo avvio)"
    elif hc:
        rc, out = corri(hc + ["server", "status"], 20)
        try:
            v["core"] = json.loads(out.strip().splitlines()[-1]).get("version") if rc == 0 else "rc %d" % rc
        except (ValueError, IndexError, AttributeError):
            v["core"] = ultima_riga(out)
    else:
        v["core"] = "assente"
    claude = argv_di("VOLTA_CLAUDE", "claude")
    if claude:
        rc, out = corri(claude + ["--version"], 20)
        v["claude"] = ultima_riga(out) if rc == 0 else "rc %d" % rc
    else:
        v["claude"] = "assente"
    return v


def cartella_registro() -> Path:
    """La cartella del registro, con le regole di cartella() in volta_registro.py."""
    if os.environ.get("VOLTA_REGISTRO"):
        return Path(os.environ["VOLTA_REGISTRO"])
    if os.environ.get("HERDR_APP_HOME"):
        return app_home() / "cache" / "volta-registro"
    return Path.home() / ".cache" / "volta-registro"


def diagnosi(uscita: Path, giorni: int = DIAGNOSI_GIORNI) -> tuple[Path, dict]:
    """Scrive volta-diagnosi-<data>.zip in `uscita` e torna (archivio, indice). Dentro: versioni, gli stati
    dei controlli, il registro degli ultimi `giorni` giorni con gli errori a parte, la coda dei log dell'app e
    del sistema, e di settings.json e arturo.json solo le voci che non dicono niente della persona. Non entra
    sessioni.json né la lettura della sonda (titoli, progetti): ogni testo passa da Etichette e da
    pulisci_testo()."""
    import platform  # noqa: PLC0415
    import zipfile  # noqa: PLC0415
    quando = time.strftime("%Y%m%d-%H%M%S")
    uscita.mkdir(parents=True, exist_ok=True)
    archivio = uscita / ("volta-diagnosi-%s.zip" % quando)
    indice = {"creato": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "file": {}}
    pezzi = {}
    nomi = Etichette()
    reg = cartella_registro()
    registro = []
    errori = []
    for i in range(giorni - 1, -1, -1):
        f = reg / ("eventi-%s.jsonl" % time.strftime("%Y-%m-%d", time.localtime(time.time() - i * 86400)))
        if not f.is_file():
            continue
        registro.append(f)
        for riga in coda_di(f, f.stat().st_size).splitlines():  # intero: la coda perdeva gli errori del mattino
            try:
                d = json.loads(riga)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            nomi.impara(d)
            liv = d.get("livello") or ("info" if d.get("esito") in (None, "ok") else "avviso" if d.get("esito") == "ripiego" else "errore")
            if liv in ("avviso", "errore"):
                errori.append(d)
    nomi.impara(leggi(cache() / "sessioni.json"))
    nomi.macchina(platform.node().split(".")[0])

    def metti(nome: str, testo: str) -> None:
        pezzi[nome] = pulisci_testo(nomi.file(nome, testo))
        indice["file"][nome] = len(pezzi[nome].encode("utf-8"))

    metti("versioni.json", json.dumps(versioni(), ensure_ascii=False, indent=2))
    for nome in ("mod-stato.json", "programmi-stato.json", "immagini-stato.json", "immagini-genera.json"):
        f = cache() / nome
        if f.is_file():
            metti("stati/" + nome, coda_di(f))
    impostazioni = leggi(app_home() / "settings.json")
    c = config()
    metti("impostazioni.json", json.dumps({
        "settings": {"voci": sorted(impostazioni), "telemetry": impostazioni.get("telemetry")},
        "arturo": {"voci": sorted(c), "mod_modo": c.get("mod_modo") or "automatico", "mod_ramo": c.get("mod_ramo"),
                   "mod_sorgente": bool(c.get("mod_sorgente")), "app_canale": bool(c.get("app_canale"))},
    }, ensure_ascii=False, indent=2))
    for f in registro:
        metti("registro/" + f.name, coda_di(f, 4 * DIAGNOSI_CODA))
    metti("registro/errori.jsonl", "\n".join(json.dumps(d, ensure_ascii=False) for d in errori_scelti(errori)))
    log_app = cartella_log_app()
    for cartella, quali in ((log_app, ("volta.log", "volta.1.log")),
                           (cartella_log_sistema(), [n for x in LOG_SISTEMA for n in (x, vecchio_log(Path(x), 1).name)])):
        for nome in quali:
            f = cartella / nome if cartella else None
            if f is not None and f.is_file():
                metti("log/" + nome, coda_di(f))
    indice["leggimi"] = ("Archivio di diagnosi di Volta. Percorsi della casa scritti come ~, nomi utente come <utente>, "
                         "segreti come <segreto>, email come <email>. Progetti, cartelle e macchine hanno un'etichetta "
                         "(progetto-1, cartella-1, macchina-1), la stessa in tutti i file. Niente conversazioni o titoli.")
    tmp = archivio.with_name(archivio.name + ".tmp")
    with zipfile.ZipFile(str(tmp), "w", zipfile.ZIP_DEFLATED) as z:
        for nome, testo in pezzi.items():
            z.writestr(nome, testo)
        z.writestr("indice.json", json.dumps(indice, ensure_ascii=False, indent=2))
    os.replace(str(tmp), str(archivio))
    return archivio, indice


def cmd_diagnosi(argv: list) -> int:
    uscita = None
    if "--uscita" in argv:
        resto = argv[argv.index("--uscita") + 1:]
        if not resto:
            print("uso: volta diagnosi [--uscita <cartella>]")
            return 2
        uscita = Path(resto[0]).expanduser()
    if uscita is None:
        scrivania = Path.home() / "Desktop"
        uscita = scrivania if scrivania.is_dir() else Path.home()
    try:
        archivio, indice = diagnosi(uscita)
    except OSError as e:
        print("DIAGNOSI NON SCRITTA: %s" % e)
        return 1
    print("DIAGNOSI: %s (%d file, %d KB)" % (archivio, len(indice["file"]) + 1, max(1, archivio.stat().st_size // 1024)))
    print("Dentro: versioni, stati, registro, log. Niente conversazioni né segreti, e progetti, cartelle e macchine "
          "sono etichette (progetto-1): puoi mandarlo a chi ti aiuta.")
    return 0


def plist_agente(script: str) -> str:
    """Il LaunchAgent. Parte con `/usr/bin/env python3` e non col Python di chi l'ha acceso: un percorso
    con la versione dentro (python@3.14) sparisce al primo aggiornamento di Homebrew, e il controllo
    orario si fermerebbe senza dirlo."""
    percorso = ":".join([str(Path.home() / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"])
    registro = Path.home() / "Library/Logs/volta-mod.log"
    return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>%s</string>
<key>ProgramArguments</key><array><string>/usr/bin/sandbox-exec</string><string>-p</string><string>%s</string><string>/usr/bin/env</string><string>python3</string><string>%s</string><string>controlla</string></array>
<key>EnvironmentVariables</key><dict><key>PATH</key><string>%s</string><key>HC_RECONNECT_MS</key><string>2000</string><key>VOLTA_SANDBOX</key><string>1</string></dict>
<key>StartInterval</key><integer>3600</integer>
<key>RunAtLoad</key><true/>
<key>StandardOutPath</key><string>%s</string>
<key>StandardErrorPath</key><string>%s</string>
</dict></plist>
""" % (ETICHETTA, profilo_sandbox(), script, percorso, registro, registro)


def aiutante_core() -> tuple[Path | None, str]:
    """L'eseguibile dell'aiutante Volta Core.app nella cartella dell'app, se c'è e la firma regge col requisito
    volta-core (#6466); altrimenti None e il motivo. VOLTA_AIUTANTE indica un bundle al banco."""
    bundle = Path(os.environ.get("VOLTA_AIUTANTE") or app_home() / AIUTANTE)
    exe = bundle / "Contents" / "MacOS" / "volta-core"
    if not exe.is_file():
        return None, "manca %s" % bundle
    perche = firma_buona(bundle, REQUISITO_CORE)
    return (None, perche) if perche else (exe, "")


def plist_core(script: str) -> str:
    """Il LaunchAgent del core (24/11/2026, #6466): senza sandbox, così `hc update` passa da launchd e il core
    nuovo legge Documenti. Parte quando il controllo in sandbox scrive la richiesta (WatchPaths) e ogni ora.
    Fa solo `core-aggiorna`, che non tocca Documenti: da launchd nessun dialogo dei permessi.

    Lancia sempre python3, che decide se e quando e non ha il permesso Gestione app. `hc update` lo lancia
    l'aiutante firmato, da un job suo (lancia_aiutante, #7847): questo agente non lo deve lanciare mai."""
    percorso = ":".join([str(Path.home() / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"])
    registro = Path.home() / "Library/Logs/volta-core.log"
    return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>%s</string>
<key>ProgramArguments</key><array><string>/usr/bin/env</string><string>python3</string><string>%s</string><string>core-aggiorna</string></array>
<key>EnvironmentVariables</key><dict><key>PATH</key><string>%s</string><key>HC_RECONNECT_MS</key><string>2000</string></dict>
<key>WatchPaths</key><array><string>%s</string></array>
<key>StartInterval</key><integer>3600</integer>
<key>StandardOutPath</key><string>%s</string>
<key>StandardErrorPath</key><string>%s</string>
</dict></plist>
""" % (ETICHETTA_CORE, script, percorso, richiesta_core(), registro, registro)


def plist_aiutante(exe: Path) -> str:
    """Il job di lancia_aiutante(): l'aiutante firmato, da solo e senza argomenti, una volta."""
    registro = Path.home() / "Library/Logs/volta-core.log"
    return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>%s</string>
<key>ProgramArguments</key><array><string>%s</string></array>
<key>RunAtLoad</key><true/>
<key>StandardOutPath</key><string>%s</string>
<key>StandardErrorPath</key><string>%s</string>
</dict></plist>
""" % (ETICHETTA_AIUTANTE, exe, registro, registro)


def agente_core(accendi: bool, plist: Path, script: str, dominio: str) -> str:
    """Scrive o toglie l'agente del core. Dalla sandbox scrive solo il file: lì `launchctl bootstrap` esce
    con 5. Lo carica il primo giro fuori dalla sandbox (il mod, dirama, `attiva`), che lo trova scaricato."""
    subprocess.run(["launchctl", "bootout", dominio + "/" + ETICHETTA_CORE], capture_output=True)
    if not accendi:
        plist.unlink(missing_ok=True)
        return "tolto"
    plist.parent.mkdir(parents=True, exist_ok=True)
    plist.write_text(plist_core(script), encoding="utf-8")
    r = subprocess.run(["launchctl", "bootstrap", dominio, str(plist)], capture_output=True, text=True)
    return "caricato" if r.returncode == 0 else "non caricato: " + ultima_riga(r.stderr or r.stdout)


def agente_core_aggiorna(script: str) -> None:
    """Accanto a un controllo orario già acceso mette l'agente del core, se manca o è diverso; fuori dalla
    sandbox lo carica anche se launchd non lo conosce. Chi ha già il mod lo riceve così al primo giro."""
    plist = Path.home() / "Library" / "LaunchAgents" / (ETICHETTA_CORE + ".plist")
    atteso = plist_core(script)
    uguale = plist.is_file() and plist.read_text(encoding="utf-8") == atteso
    if in_sandbox():
        if not uguale:
            tmp = plist.with_name(plist.name + ".nuovo")
            tmp.write_text(atteso, encoding="utf-8")
            os.replace(str(tmp), str(plist))
        return
    # Col lucchetto dei programmi tenuto l'agente del core può essere dentro `hc update`: il bootout lo
    # ucciderebbe a metà, e un plist atteso diverso può venire da un codesign lento (#6466). Riprova il giro dopo.
    l = cache() / "programmi.lucchetto"
    try:
        if l.is_dir() and not scaduto(l, PROGRAMMI_VECCHIO):
            return
    except OSError:
        pass
    dominio = "gui/%d" % os.getuid()
    # Il giro in sandbox riscrive solo il file: launchd può avere ancora il job di prima, che lanciava l'aiutante (#7847).
    r = subprocess.run(["launchctl", "print", dominio + "/" + ETICHETTA_CORE], capture_output=True, text=True, errors="replace")
    caricato = r.returncode == 0 and "core-aggiorna" in (r.stdout or "")
    if not uguale or not caricato:
        agente_core(True, plist, script, dominio)


def agente_aggiorna() -> None:
    """Un LaunchAgent scritto da uno script di prima, col Python di allora nel percorso, si riscrive.
    Dentro l'agente stesso si cambia solo il file (vale dal prossimo accesso): un bootout lo ucciderebbe."""
    if os.environ.get("VOLTA_NO_AGENTE") or os.environ.get("VOLTA_AGENTE_PROVA"):
        return
    if os.name == "nt":
        # Un'attività di prima non passa --sistema: il giro di core e plugin non partirebbe mai (12/11/2026).
        try:
            r = subprocess.run(["schtasks", "/Query", "/TN", ATTIVITA, "/XML"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=30)
            if r.returncode == 0 and "--sistema" not in (r.stdout or ""):
                agente(True)
        except (OSError, subprocess.SubprocessError):
            pass
        return
    if sys.platform != "darwin":
        return
    plist = Path.home() / "Library" / "LaunchAgents" / (ETICHETTA + ".plist")
    try:
        if not plist.is_file():
            return
        # si riscrive anche quello senza sandbox (19/11/2026)
        if "<string>/usr/bin/sandbox-exec</string>" not in plist.read_text(encoding="utf-8"):
            if os.environ.get("XPC_SERVICE_NAME") == ETICHETTA:
                tmp = plist.with_name(plist.name + ".nuovo")
                tmp.write_text(plist_agente(str(app_home() / "volta_mod.py")), encoding="utf-8")
                os.replace(str(tmp), str(plist))
            else:
                agente(True)
                return
        agente_core_aggiorna(str(app_home() / "volta_mod.py"))
    except OSError:
        pass


def agente(accendi: bool) -> str:
    """Il controllo orario del sistema: LaunchAgent sul Mac, attività pianificata su Windows."""
    script = str(app_home() / "volta_mod.py")
    prova = os.environ.get("VOLTA_AGENTE_PROVA")
    if prova:
        Path(prova).mkdir(parents=True, exist_ok=True)
        if not accendi:
            (Path(prova) / (ETICHETTA + ".plist")).unlink(missing_ok=True)
            (Path(prova) / (ETICHETTA_CORE + ".plist")).unlink(missing_ok=True)
            return "prova tolta"
        (Path(prova) / (ETICHETTA + ".plist")).write_text(plist_agente(script), encoding="utf-8")
        (Path(prova) / (ETICHETTA_CORE + ".plist")).write_text(plist_core(script), encoding="utf-8")
        return "prova"
    if os.environ.get("VOLTA_NO_AGENTE"):
        return "saltato"
    if sys.platform == "darwin":
        agenti = Path.home() / "Library" / "LaunchAgents"
        plist = agenti / (ETICHETTA + ".plist")
        dominio = "gui/%d" % os.getuid()
        core_esito = agente_core(accendi, agenti / (ETICHETTA_CORE + ".plist"), script, dominio)
        subprocess.run(["launchctl", "bootout", dominio + "/" + ETICHETTA], capture_output=True)
        if not accendi:
            plist.unlink(missing_ok=True)
            return "tolto"
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(plist_agente(script), encoding="utf-8")
        r = subprocess.run(["launchctl", "bootstrap", dominio, str(plist)], capture_output=True, text=True)
        esito = "LaunchAgent" if r.returncode == 0 else "LaunchAgent non caricato: " + ultima_riga(r.stderr or r.stdout)
        return "%s, agente del core %s" % (esito, core_esito)
    if os.name == "nt":
        if not accendi:
            subprocess.run(["schtasks", "/Delete", "/TN", ATTIVITA, "/F"], capture_output=True)
            return "tolta"
        py = Path(sys.executable)
        senza_finestra = py.with_name("pythonw.exe")
        comando = '"%s" "%s" controlla --sistema' % (senza_finestra if senza_finestra.exists() else py, script)
        r = subprocess.run(["schtasks", "/Create", "/TN", ATTIVITA, "/SC", "HOURLY", "/TR", comando, "/F"], capture_output=True, text=True)
        return "attività pianificata" if r.returncode == 0 else "attività non creata: " + ultima_riga(r.stderr or r.stdout)
    return "nessun controllo orario su questo sistema: resta quello del mod"


def cmd_config() -> int:
    """Le voci di arturo.json scritte da un installatore (installa-herdr.sh, volta/install.sh, beta/installa.sh), in
    JSON su stdin: "metti" le scrive, "se_manca" solo dove mancano e hanno un valore, "togli" le leva. Stampa la
    cartella dei progetti (`base`). Con un file che non si legge esce 3 e stampa "<riga> <copia>": la frase, nella
    lingua della persona, la scrive l'installatore."""
    d = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    rotta = config_rotta()
    if rotta:
        riga = re.search(r"alla riga (\d+)", rotta)
        print("%s %s" % (riga.group(1) if riga else 1, copia_rotta()))
        return 3

    def cambia(c: dict) -> None:
        c.update(d.get("metti") or {})
        c.update({k: v for k, v in (d.get("se_manca") or {}).items() if v and k not in c})
        for k in d.get("togli") or []:
            c.pop(k, None)
    c = scrivi_config(cambia)
    if c is None:
        return 1
    print(c["base"] if isinstance(c.get("base"), str) else "")
    return 0


def cmd_attiva(argv: list) -> int:
    if not argv or argv[0].startswith("-"):
        print("uso: volta_mod.py attiva <url del repository> [--ramo <ramo>]")
        return 2

    def cambia(c: dict) -> None:
        c["mod_sorgente"] = argv[0]
        if "--ramo" in argv[1:] and argv.index("--ramo") + 1 < len(argv):
            c["mod_ramo"] = argv[argv.index("--ramo") + 1]
        c.pop("mod_modo", None)
    if scrivi_config(cambia) is None:
        return 1
    app = app_home()
    qui = Path(__file__).resolve()
    if qui != (app / "volta_mod.py").resolve():
        shutil.copy2(str(qui), str(app / "volta_mod.py"))
    print("ATTIVO: sorgente %s, controllo orario: %s" % (argv[0], agente(True)))
    return 0


def cmd_disattiva() -> int:
    """Il contrario di `attiva` (#6217, 20/11/2026): toglie il controllo orario del sistema e mette il mod in
    "manuale", così anche il controllo che il mod lancia da sé si ferma, e con lui core, plugin, specchio e
    app. La sorgente resta scritta: `attiva <url>` riaccende tutto. Il mod installato resta com'è."""
    c = scrivi_config(lambda c: c.update(mod_modo="manuale"))
    if c is None:
        return 1
    print("DISATTIVO: il mod non si aggiorna più, controllo orario: %s. Per riaccendere: volta_mod.py attiva %s"
          % (agente(False), c.get("mod_sorgente") or "<url del repository>"))
    return 0


def cmd_modo(modo: str) -> int:
    if scrivi_config((lambda c: c.update(mod_modo="manuale")) if modo == "manuale" else (lambda c: c.pop("mod_modo", None))) is None:
        return 1
    print("Il mod di Volta ora %s." % ("si aggiorna solo a mano" if modo == "manuale" else "si aggiorna da solo"))
    return 0


# Le risposte JSON per Volta escono in ASCII, come in volta_sonda.py (#5536, 12/12/2026): su Windows lo
# stdout verso una pipe è cp1252, un "→" faceva cadere print e un'accentata arrivava storta.
def main(argv: list) -> int:
    if argv[:1] == ["--prova"]:
        return 0
    if argv[:1] == ["controlla"]:
        for nome in passo("log", ruota_log) or []:
            print("LOG: %s ruotato" % nome)
        rc = cmd_controlla(forza="--forza" in argv)
        c = config()
        if dal_sistema(argv) and c.get("mod_sorgente") and c.get("mod_modo") != "manuale":
            for nome, d in programmi().items():
                if isinstance(d, dict):
                    print("%s: %s%s" % (nome.upper(), d.get("esito"), (" · " + str(d["motivo"])) if d.get("motivo") else ""))
        return rc
    if argv[:1] == ["core-aggiorna"]:
        return cmd_core_aggiorna()
    if argv[:1] == ["programmi"]:
        # A mano, per le prove: lo stesso giro del sistema, subito (--subito salta l'attesa di OGNI_PROGRAMMI).
        print(json.dumps(programmi(forza="--subito" in argv), ensure_ascii=True))
        return 0
    if argv[:1] == ["specchio"]:
        return cmd_specchio()
    if argv[:1] == ["prove"]:
        print(json.dumps(prove(chiudi="--chiudi" in argv), ensure_ascii=True))
        return 0
    if argv[:1] == ["installa"]:
        return cmd_installa(argv[1:])
    if argv[:1] == ["diagnosi"]:
        return cmd_diagnosi(argv[1:])
    if argv[:1] == ["log"]:
        print(json.dumps({"ruotati": ruota_log(), "app": str(cartella_log_app() or ""),
                          "sistema": str(cartella_log_sistema())}, ensure_ascii=True))
        return 0
    if argv[:1] == ["immagini"]:
        return 1 if passo_immagini()["esito"] == "errore" else 0
    if argv[:1] == ["config"]:
        return cmd_config()
    if argv[:1] == ["attiva"]:
        return cmd_attiva(argv[1:])
    if argv[:1] == ["disattiva"]:
        return cmd_disattiva()
    if argv[:1] in (["automatico"], ["manuale"]):
        return cmd_modo(argv[0])
    if argv[:1] == ["stato"]:
        d = leggi(stato_file())
        d["installato"] = leggi(app_home() / "mods" / "arturo" / "VERSIONE")
        d["firma"] = leggi(cache() / TAG_NOTO)   # l'ultimo tag volta-mod-<N> verificato e installato qui
        d["sorgente"] = config().get("mod_sorgente")
        d["config_rotta"] = config_rotta() or None
        d["modo"] = config().get("mod_modo") or "automatico"
        radice, fonte = radice_di()
        d["arturo"] = {"radice": str(radice) if radice else None, "fonte": fonte}
        d["herdr_app"] = herdr_app()
        d["immagini"] = leggi(cache() / "immagini-stato.json")
        d["genera"] = leggi(cache() / "immagini-genera.json")
        d["programmi"] = {k: v for k, v in leggi(programmi_file()).items() if k in ("core", "plugin", "copia", "specchio", "app", "prove")}
        print(json.dumps(d, ensure_ascii=True))
        return 0
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    senza_claude()
    for flusso in (sys.stdout, sys.stderr):  # un carattere che la console non sa scrivere non ferma il giro (#7028)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(errors="backslashreplace")
    sys.exit(main(sys.argv[1:]))
