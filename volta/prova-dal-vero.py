#!/usr/bin/env python3
"""prova-dal-vero: apre una Volta di prova, ci manda tasti e clic veri, guarda gli effetti e pulisce.

La finestra di prova è una copia di Volta.app firmata, con una casa sua (HERDR_APP_HOME), un core suo
(HC_SESSION=hzp-dalvero) e HERDR_PROVA=1: solo così `herdr-app prova` risponde (src/prova.rs). La Volta della
persona non viene mai toccata: né la sua casa, né il suo core, né il suo bundle.

  python3 volta/prova-dal-vero.py prepara [--app build|installata]   casa, base e bundle firmato della corsa
  python3 volta/prova-dal-vero.py lancia                             apre la finestra e aspetta che risponda
  python3 volta/prova-dal-vero.py passo <argomenti di herdr-app>     un comando alla finestra: prova key cmd-n,
                                                                     prova click --id X, do app.quit, shot f.png
  python3 volta/prova-dal-vero.py chiudi                             chiude finestra e core, toglie la corsa
  python3 volta/prova-dal-vero.py fumo [--app build|installata]      tutto il giro una volta, esce 0 se regge
  python3 volta/prova-dal-vero.py resti                              processi e cartelle di prova rimasti

Dove sta tutto: ~/.cache/prova-dal-vero/<corsa>/ (app = la casa, base = dove nascono le sessioni, lavoro = la
cartella di lavoro, Volta Prova.app = il bundle). Alla chiusura resta solo ~/.cache/prova-dal-vero/esiti/.

Regole:
  - casa, base, cartella di lavoro e bundle stanno fuori da Documenti, Scrivania e Download: un programma
    lanciato da lì apre il dialogo dei permessi di macOS e blocca Documenti per tutta la macchina;
  - il binario di prova (~/.cache/prova-dal-vero-build/herdr-app-prova) non è firmato e non si lancia mai da
    lì: entra in una copia di Volta.app, firmata con "Arturo firma locale" e verificata prima del lancio;
  - il bundle si chiama "Volta Prova.app": con quel nome l'app non sposta il collegamento ~/.local/bin/herdr-app;
  - `hc server status` accende un core spento: lo stato del core si legge dai processi, e `hc server stop`
    si chiama solo se la sua cartella di stato esiste;
  - una corsa alla volta (corsa.json), un comando alla volta (lucchetto);
  - la pulizia gira sempre: in `finally`, e su SIGINT e SIGTERM.

Solo libreria standard, Python 3.9+, solo macOS.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

CASA = Path.home()
RADICE = CASA / ".cache" / "prova-dal-vero"
ESITI = RADICE / "esiti"
CORSA = RADICE / "corsa.json"
LUCCHETTO = RADICE / "lucchetto"
BUILD = CASA / ".cache" / "prova-dal-vero-build" / "herdr-app-prova"
INSTALLATA = CASA / "Applications" / "Volta.app"
CASA_VERA = CASA / ".config" / "herdr-app"
SESSIONE = "hzp-dalvero"
STATO_CORE = CASA / ".local" / "state" / "herdr-core" / SESSIONE
IDENTITA = "Arturo firma locale"
BUNDLE = "Volta Prova.app"
ESEGUIBILE = "Contents/MacOS/Volta"
REPO = Path(__file__).resolve().parent.parent
FONTE = REPO / "arturo"
DIRITTI = REPO / "scripts" / "macos-entitlements.plist"
# I lanciatori che l'installazione mette accanto al mod (LANCIATORI di arturo/volta_mod.py).
LANCIATORI = (("volta-claude.sh", "volta-claude"), ("nascita.sh", "volta-nascita.sh"), ("trova-progetti.md", "trova-progetti.md"),
              ("volta_mod.py", "volta_mod.py"))
# Della casa vera non si copia: il socket, le copie di scorta, la vista sugli spazi del core vero, lo stato
# condiviso (lo scrive `prepara`), l'aggiornamento del mod e le cache.
NON_COPIARE = ("herdr-app.sock", "__pycache__", "*.prima*", "view.json", "shared.json", "volta-mod", "cache", "logs",
               "update-notes-cache.md", "arturo.json")
ATTESA_FINESTRA = 40   # secondi perché la finestra risponda
ATTESA_USCITA = 8      # secondi perché un processo esca dopo la richiesta


class Errore(Exception):
    """Un rifiuto o un guasto della prova: il messaggio va alla persona così com'è."""


def dentro(figlio: Path, padre: Path) -> bool:
    f, p = Path(os.path.realpath(figlio)), Path(os.path.realpath(padre))
    return f == p or p in f.parents


def guardia(percorso: Path, casa: Path = CASA, radice: Path | None = None, vera: Path | None = None) -> None:
    """Rifiuta un percorso di prova che cade sotto Documenti, Scrivania o Download, nella casa vera di Volta,
    o fuori dalla cartella delle prove."""
    radice = radice or RADICE
    vera = vera or casa / ".config" / "herdr-app"
    for vietata in ("Documents", "Desktop", "Downloads"):
        if dentro(percorso, casa / vietata):
            raise Errore("%s sta sotto ~/%s: una prova lì blocca Documenti per tutta la macchina" % (percorso, vietata))
    if dentro(percorso, vera):
        raise Errore("%s è la casa vera di Volta: una prova non la tocca" % percorso)
    if not dentro(percorso, radice) or os.path.realpath(percorso) == os.path.realpath(radice):
        raise Errore("%s sta fuori da %s" % (percorso, radice))


def corri(argv: list, tetto: float = 30, env: dict | None = None, cwd: Path | None = None) -> tuple:
    """(codice, uscita) di un comando; 124 se supera il tetto, 127 se manca."""
    try:
        r = subprocess.run([str(a) for a in argv], capture_output=True, text=True, timeout=tetto, env=env,
                           cwd=str(cwd) if cwd else None, stdin=subprocess.DEVNULL)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "oltre %s s: %s" % (tetto, " ".join(str(a) for a in argv[:3]))
    except OSError as e:
        return 127, "%s: %s" % (type(e).__name__, e)


def processi() -> list:
    """[(pid, ppid, comando)] di tutti i processi."""
    rc, out = corri(["/bin/ps", "-axo", "pid=,ppid=,command="], 15)
    fuori = []
    for riga in out.splitlines() if rc == 0 else []:
        parti = riga.split(None, 2)
        if len(parti) == 3 and parti[0].isdigit() and parti[1].isdigit():
            fuori.append((int(parti[0]), int(parti[1]), parti[2]))
    return fuori


def vivo(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def dai_socket() -> list:
    """I pid che tengono aperto un socket della prova: la finestra (herdr-app.sock nella sua casa) e il core
    di prova (il socket della sessione). Un core senza terminali non ha altro segno: il suo comando non
    nomina la sessione."""
    rc, out = corri(["/usr/sbin/lsof", "-U", "-Fpn"], 30)
    segni, pid, trovati = (str(RADICE) + "/", str(STATO_CORE) + "/"), 0, set()
    for riga in out.splitlines():
        if riga.startswith("p") and riga[1:].isdigit():
            pid = int(riga[1:])
        elif riga.startswith("n") and riga[1:].startswith(segni) and pid:
            trovati.add(pid)
    return sorted(trovati)


def di_prova() -> list:
    """I processi della prova: quelli lanciati da una corsa, e il core di prova con i suoi `hold`."""
    tutti = processi()
    comando = {pid: cmd for pid, _, cmd in tutti}
    # Il programma, o lo script che un interprete lancia, sta nella cartella delle prove. Una shell che nomina
    # la cartella in un suo comando non è della prova.
    segno_corsa, segno_core = str(RADICE) + "/", " hold --socket %s/" % STATO_CORE
    io = os.getpid()
    trovati = {}
    for pid, ppid, cmd in tutti:
        if pid == io:
            continue
        parole = cmd.split(None, 2)
        if cmd.startswith(segno_corsa) or (len(parole) > 1 and parole[1].startswith(segno_corsa)):
            trovati[pid] = cmd
        if segno_core in cmd:
            trovati[pid] = cmd
            # il core è il padre di un `hold` sul socket della sessione di prova
            if "--hc-launchd" in comando.get(ppid, ""):
                trovati[ppid] = comando[ppid]
    for pid in dai_socket():
        if pid != io and pid in comando:
            trovati[pid] = comando[pid]
    return sorted(trovati.items())


def resti() -> dict:
    """Cosa è rimasto di una prova: processi e cartelle. Vuoto = pulito."""
    cartelle = []
    if RADICE.is_dir():
        cartelle = [str(p) for p in sorted(RADICE.iterdir()) if p.name not in (ESITI.name, LUCCHETTO.name)]
    if STATO_CORE.exists():
        cartelle.append(str(STATO_CORE))
    return {"processi": [{"pid": pid, "comando": cmd[:160]} for pid, cmd in di_prova()], "cartelle": cartelle}


class Lucchetto:
    """Un comando alla volta: un file col pid di chi lavora. Un lucchetto di un processo morto si ignora."""

    def __enter__(self):
        RADICE.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(LUCCHETTO, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    altro = int(LUCCHETTO.read_text().strip() or 0)
                except (OSError, ValueError):
                    altro = 0
                if altro and altro != os.getpid() and vivo(altro):
                    raise Errore("un'altra prova sta lavorando (pid %s): aspetta che finisca" % altro)
                LUCCHETTO.unlink(missing_ok=True)
        raise Errore("non riesco a prendere il lucchetto %s" % LUCCHETTO)

    def __exit__(self, *_):
        try:
            if LUCCHETTO.read_text().strip() == str(os.getpid()):
                LUCCHETTO.unlink()
        except OSError:
            pass


def leggi_corsa() -> dict | None:
    try:
        d = json.loads(CORSA.read_text())
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def corsa_o_errore() -> dict:
    c = leggi_corsa()
    if not c:
        raise Errore("nessuna corsa preparata: lancia prima `prepara`")
    for chiave in ("cartella", "casa", "bundle"):
        guardia(Path(c[chiave]))
    return c


def ambiente(c: dict) -> dict:
    """L'ambiente della finestra di prova e dei suoi comandi: niente di ereditato dalla sessione che lancia,
    che porterebbe nel core di prova le variabili di Claude Code e gli indirizzi degli aggiornamenti."""
    tieni = ("HOME", "USER", "LOGNAME", "PATH", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "SHELL", "SSH_AUTH_SOCK", "__CF_USER_TEXT_ENCODING")
    env = {k: os.environ[k] for k in tieni if os.environ.get(k)}
    env.update(HERDR_APP_HOME=c["casa"], HC_SESSION=c["sessione"], HERDR_PROVA="1")
    return env


def firma(bundle: Path, lavoro: Path) -> None:
    """Firma il bundle con l'identità locale, come scripts/mac-sign, e controlla che la firma sia quella."""
    diritti = lavoro / "diritti.plist"
    shutil.copyfile(DIRITTI, diritti)
    rc, out = corri(["/usr/bin/codesign", "--force", "--options", "runtime", "--entitlements", diritti, "--sign", IDENTITA, bundle], 120, cwd=lavoro)
    if rc != 0:
        raise Errore("firma non riuscita: %s" % out[-300:])


def firma_valida(bundle: Path, lavoro: Path) -> None:
    rc, out = corri(["/usr/bin/codesign", "-dvv", bundle], 30, cwd=lavoro)
    if rc != 0 or "Authority=%s" % IDENTITA not in out.splitlines():
        raise Errore("il bundle di prova non è firmato con \"%s\": non lo lancio" % IDENTITA)
    rc, out = corri(["/usr/bin/codesign", "--verify", "--deep", "--strict", bundle], 60, cwd=lavoro)
    if rc != 0:
        raise Errore("firma del bundle di prova non valida: %s" % out[-300:])


def scrivi_json(dove: Path, dati) -> None:
    dove.write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n")


def casa_di_prova(casa: Path, base: Path) -> None:
    """La casa della finestra di prova: quella vera senza stato, col mod di questo repository e con tutto
    ciò che agisce da solo spento."""
    shutil.copytree(CASA_VERA, casa, ignore=shutil.ignore_patterns(*NON_COPIARE), symlinks=True)
    mod = casa / "mods" / "arturo"
    shutil.rmtree(mod, ignore_errors=True)
    shutil.copytree(FONTE / "mods" / "arturo", mod, ignore=shutil.ignore_patterns("__pycache__"))
    for cartella in ("layouts", "themes"):
        shutil.copytree(FONTE / cartella, casa / cartella, dirs_exist_ok=True)
    for origine, arrivo in LANCIATORI:
        if (FONTE / origine).is_file():
            shutil.copy2(FONTE / origine, casa / arrivo)
    try:
        vero = json.loads((CASA_VERA / "arturo.json").read_text())
    except (OSError, ValueError):
        vero = {}
    # Di arturo.json restano solo le voci che dicono dov'è Arturo e chi è la persona: niente sorgente del mod,
    # niente canale dell'app, niente generatore di immagini, niente lead.
    arturo = {k: vero[k] for k in ("arturo", "radice", "chi") if k in vero}
    arturo.update(base=str(base), lead=False, congedo="spento", ripresa="spenta", mod_modo="manuale")
    scrivi_json(casa / "arturo.json", arturo)
    # Senza i due benvenuti: sono finestre a parte, e un tasto finirebbe lì.
    scrivi_json(casa / "shared.json", {"layout": "arturo", "frame.welcomed": "skipped", "arturo.guida": "vista"})


def bundle_di_prova(bundle: Path, lavoro: Path, app: str) -> None:
    if not INSTALLATA.is_dir():
        raise Errore("%s non c'è: serve come modello del bundle" % INSTALLATA)
    shutil.copytree(INSTALLATA, bundle, symlinks=True)
    if app == "build":
        if not BUILD.is_file():
            raise Errore("%s non c'è: costruisci il binario di prova con volta/prova-build.sh" % BUILD)
        shutil.copy2(BUILD, bundle / ESEGUIBILE)
        os.chmod(bundle / ESEGUIBILE, 0o755)
        firma(bundle, lavoro)
    firma_valida(bundle, lavoro)


def prepara(app: str = "build") -> dict:
    if app not in ("build", "installata"):
        raise Errore("--app vuole build o installata, non %r" % app)
    if sys.platform != "darwin":
        raise Errore("la prova dal vero gira solo su macOS")
    c = leggi_corsa()
    if c:
        raise Errore("c'è già una corsa (%s): lancia prima `chiudi`" % c.get("cartella"))
    sporco = resti()
    if sporco["processi"] or sporco["cartelle"]:
        raise Errore("resti di una prova di prima: %s. Lancia `chiudi`" % json.dumps(sporco, ensure_ascii=False))
    cartella = RADICE / time.strftime("%Y%m%d-%H%M%S")
    casa, base, lavoro, bundle = cartella / "app", cartella / "base", cartella / "lavoro", cartella / BUNDLE
    for p in (cartella, casa, base, lavoro, bundle):
        guardia(p)
    c = {"cartella": str(cartella), "casa": str(casa), "base": str(base), "lavoro": str(lavoro), "bundle": str(bundle),
         "eseguibile": str(bundle / ESEGUIBILE), "app": app, "sessione": SESSIONE, "pid": None, "nata": time.strftime("%Y-%m-%d %H:%M:%S")}
    cartella.mkdir(parents=True)
    scrivi_json(CORSA, c)   # prima del resto: una preparazione rotta a metà si toglie con `chiudi`
    base.mkdir()
    lavoro.mkdir()
    casa_di_prova(casa, base)
    bundle_di_prova(bundle, lavoro, app)
    return c


def comando(c: dict, argomenti: list, tetto: float = 20) -> tuple:
    """Un comando di herdr-app alla finestra di prova: (codice, uscita)."""
    return corri([c["eseguibile"], *argomenti], tetto, env=ambiente(c), cwd=Path(c["lavoro"]))


def risposta(uscita: str) -> dict:
    for riga in reversed(uscita.splitlines()):
        try:
            d = json.loads(riga)
            if isinstance(d, dict):
                return d
        except ValueError:
            continue
    return {}


def lancia() -> dict:
    c = corsa_o_errore()
    if c.get("pid") and vivo(c["pid"]):
        raise Errore("la finestra di prova è già aperta (pid %s)" % c["pid"])
    bundle, lavoro = Path(c["bundle"]), Path(c["lavoro"])
    firma_valida(bundle, lavoro)
    rc, out = comando(c, ["prova", "--help"])
    if rc != 0 or "HERDR_PROVA" not in out:
        raise Errore("questa app non ha il comando `prova`: usa --app build, o aspetta la build che lo porta")
    with open(Path(c["cartella"]) / "finestra.log", "ab") as log:
        p = subprocess.Popen([c["eseguibile"]], cwd=str(lavoro), env=ambiente(c), stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                             start_new_session=True)
    c["pid"] = p.pid
    scrivi_json(CORSA, c)
    fine, ultima = time.time() + ATTESA_FINESTRA, ""
    while time.time() < fine:
        if p.poll() is not None:
            raise Errore("la finestra di prova è uscita subito (codice %s): %s" % (p.returncode, coda_del_log(c)))
        if (Path(c["casa"]) / "herdr-app.sock").exists():
            rc, ultima = comando(c, ["prova", "elements"], 10)
            if rc == 0 and risposta(ultima).get("elements"):
                return c
        time.sleep(0.5)
    raise Errore("la finestra di prova non risponde dopo %s s: %s" % (ATTESA_FINESTRA, ultima[-300:] or coda_del_log(c)))


def coda_del_log(c: dict) -> str:
    try:
        return (Path(c["cartella"]) / "finestra.log").read_text(errors="replace")[-400:]
    except OSError:
        return ""


def termina(pid: int, attesa: float = ATTESA_USCITA) -> None:
    """SIGTERM, poi SIGKILL se non esce."""
    for segnale in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.kill(pid, segnale)
        except OSError:
            return
        fine = time.time() + attesa
        while time.time() < fine:
            try:
                if os.waitpid(pid, os.WNOHANG)[0] == pid:
                    return
            except ChildProcessError:
                if not vivo(pid):
                    return
            time.sleep(0.2)


def chiudi() -> dict:
    """Chiude finestra e core di prova e toglie la corsa. Si può rilanciare: fa quello che resta da fare."""
    c = leggi_corsa() or {}
    pid = c.get("pid")
    if pid and vivo(pid) and Path(c.get("eseguibile", "")).is_file():
        comando(c, ["do", "app.quit"], 8)
        fine = time.time() + ATTESA_USCITA
        while time.time() < fine and vivo(pid):
            try:
                os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                pass
            time.sleep(0.2)
    # Il core di prova: l'arresto pulito solo se la sua cartella esiste, perché `hc server` accende un core spento.
    if STATO_CORE.exists():
        hc = shutil.which("hc") or str(CASA / ".local" / "bin" / "hc")
        corri([hc, "server", "stop"], 20, env={**os.environ, "HC_SESSION": SESSIONE}, cwd=RADICE)
    for _ in range(3):
        rimasti = di_prova()
        if not rimasti:
            break
        for p, _cmd in rimasti:
            termina(p, 3)
    for cartella in (STATO_CORE, Path(c["cartella"]) if c.get("cartella") else None):
        if cartella is None or not cartella.exists():
            continue
        if cartella != STATO_CORE:
            guardia(cartella)
        shutil.rmtree(cartella, ignore_errors=True)
    # Una corsa rotta prima di scrivere corsa.json: le sue cartelle hanno il nome di una data.
    if RADICE.is_dir():
        for p in RADICE.iterdir():
            if p.is_dir() and p.name != ESITI.name:
                guardia(p)
                shutil.rmtree(p, ignore_errors=True)
    CORSA.unlink(missing_ok=True)
    return resti()


def fumo(app: str = "build") -> dict:
    """Il giro intero, una volta: prepara, apre, legge gli elementi, manda un tasto, scatta, chiude, e
    controlla che non resti niente."""
    esiti = ESITI / time.strftime("%Y-%m-%d_%H%M%S")
    fatto: dict = {"esiti": str(esiti), "app": app}
    errore = None
    try:
        c = prepara(app)
        esiti.mkdir(parents=True, exist_ok=True)
        lancia()
        rc, out = comando(c, ["prova", "elements"])
        elementi = risposta(out).get("elements") or []
        if rc != 0 or not elementi:
            raise Errore("`prova elements` non dà elementi: %s" % out[-300:])
        fatto["elementi"] = len(elementi)
        rc, out = comando(c, ["prova", "key", "escape"])
        if rc != 0 or risposta(out).get("keys") != ["escape"]:
            raise Errore("`prova key escape` non è arrivato: %s" % out[-300:])
        scatto = esiti / "fumo.png"
        rc, out = comando(c, ["shot", scatto])
        if rc != 0 or not scatto.is_file() or scatto.stat().st_size < 1000:
            raise Errore("lo scatto non c'è: %s" % out[-300:])
        fatto["scatto"] = str(scatto)
        rc, out = comando(c, ["status"])
        (esiti / "status.json").write_text(out + "\n")
        try:
            stato = json.loads(out)
        except ValueError:
            stato = {}
        if rc != 0 or stato.get("layout") != "arturo" or stato.get("errors"):
            raise Errore("la finestra non è quella di Volta, o un mod è rotto: %s" % out[-400:])
    except Errore as e:
        errore = str(e)
    finally:
        c = leggi_corsa()
        if c and esiti.is_dir():
            try:
                shutil.copyfile(Path(c["cartella"]) / "finestra.log", esiti / "finestra.log")
            except OSError:
                pass
        rimasti = chiudi()
    if errore:
        fatto["errore"] = errore
    if rimasti["processi"] or rimasti["cartelle"]:
        fatto["resti"] = rimasti
        fatto.setdefault("errore", "la pulizia ha lasciato dei resti")
    fatto["esito"] = "rosso" if "errore" in fatto else "verde"
    return fatto


def _segnale(numero, _quadro):
    raise KeyboardInterrupt("segnale %s" % numero)


def main(argv: list) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    verbo, resto = argv[0], argv[1:]
    app = "build"
    if "--app" in resto:
        i = resto.index("--app")
        app = resto[i + 1] if i + 1 < len(resto) else ""
        resto = resto[:i] + resto[i + 2:]
    signal.signal(signal.SIGTERM, _segnale)
    signal.signal(signal.SIGINT, _segnale)
    try:
        if verbo == "resti":
            r = resti()
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 1 if r["processi"] or r["cartelle"] else 0
        with Lucchetto():
            if verbo == "prepara":
                fuori = prepara(app)
            elif verbo == "lancia":
                fuori = lancia()
            elif verbo == "chiudi":
                fuori = chiudi()
                print(json.dumps(fuori, ensure_ascii=False, indent=2))
                return 1 if fuori["processi"] or fuori["cartelle"] else 0
            elif verbo == "passo":
                if not resto:
                    raise Errore("passo vuole un comando di herdr-app: prova key cmd-n, do app.quit, shot <file>")
                rc, out = comando(corsa_o_errore(), resto)
                print(out)
                return rc
            elif verbo == "fumo":
                fuori = fumo(app)
                print(json.dumps(fuori, ensure_ascii=False, indent=2))
                return 0 if fuori["esito"] == "verde" else 1
            else:
                raise Errore("comando sconosciuto %r: prepara, lancia, passo, chiudi, fumo, resti" % verbo)
        print(json.dumps(fuori, ensure_ascii=False, indent=2))
        return 0
    except Errore as e:
        print("PROVA DAL VERO: %s" % e, file=sys.stderr)
        return 2
    except KeyboardInterrupt as e:
        # Interrotta a metà: la corsa non resta aperta.
        print("PROVA DAL VERO: interrotta (%s), pulisco" % e, file=sys.stderr)
        try:
            chiudi()
        finally:
            LUCCHETTO.unlink(missing_ok=True)
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
