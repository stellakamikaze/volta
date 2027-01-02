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
  python3 volta/prova-dal-vero.py tutto [--app build|installata]     gli scenari: S1 un compito da ⌘N, S2 Cerca
                                                                     doppioni col mouse, S3 Unisci a… dal tasto
                                                                     destro, S4 Unisci dalla riga, S5 un progetto che la
                                                                     barra non conosce ancora, S6 un errore riparabile fa
                                                                     nascere la sessione che ripara, S7 il Direttore con un
                                                                     permesso che aspetta, S8 la selezione nella
                                                                     schermata Progetti (lotto, Elimina, Rinomina e
                                                                     il rifiuto di Arturo), S9 il clic sul gruppo di
                                                                     un progetto e il suo nome cambiato dal titolo, S10 ⌘⇧↓ nell'ordine di ⌘↓, S11 un solo
                                                                     avviso (di Herdr) e l'Anteprima dal vivo, S12 lo
                                                                     stato di una scheda da Herdr, S13 le schede, S14 più
                                                                     todo e un piano, S15 Lavoraci su una sessione appena
                                                                     nata, S16 il benvenuto chiede la cartella dei
                                                                     progetti, S17 ramo e cartella di due sessioni che
                                                                     divergono, S18 una sessione aperta in due schede di
                                                                     misura diversa, S20 Cerca doppioni chiuso e
                                                                     riaperto mentre Arturo risponde, S21 Nuovo progetto
                                                                     chiede dove tenere le cose da fare (vuole un Arturo
                                                                     con bin/dove_task.py), S22 i reparti della colonna:
                                                                     progetti trascinati, un reparto creato e uno
                                                                     rinominato, vista Reparti o Sessioni (vuole --app
                                                                     build finché l'app non ha `prova drag`), S23 un todo
                                                                     aggiunto dal pannello e una scheda di idee: si passa
                                                                     dall'uno all'altra senza perdere niente, S24 Fai ora su
                                                                     una riga della checklist, S25 due liste nelle
                                                                     linguette, S26 la lista della sessione in Da
                                                                     fare, S27 le Linee dei progetti, i loro Rami e i comandi sui
                                                                     todo e sul progetto, S28 la mappa Nodi; uno scatto per passo,
                                                                     esce 0 se verdi. PROVA_ARTURO=<cartella> copia un
                                                                     altro Arturo (un ramo non ancora pubblicato)
                                                                     --solo s13 lancia un solo scenario (S3 vuole
                                                                     anche S1: --solo s1,s3), e vale per avvelena
  python3 volta/prova-dal-vero.py avvelena [--app build|installata]  i veleni dal vero (anche --avvelena): ogni
                                                                     scenario su un mod rotto apposta esce rosso
  python3 volta/prova-dal-vero.py finta                              le quattro prove della casa finta, senza finestra
  python3 volta/prova-dal-vero.py resti                              processi e cartelle di prova rimasti

  --attendi 3000  con ogni comando che apre una corsa (prepara, fumo, tutto, avvelena, finta): se un'altra
                  sessione sta provando, si mette in fila e aspetta fino a 3000 secondi invece di uscire con 2. La
                  fila va in ordine di arrivo, e chi arriva senza --attendi non la salta (#7828)

Dove sta tutto: ~/.cache/prova-dal-vero/<corsa>/ (app = la casa, base = dove nascono le sessioni, lavoro = la
cartella di lavoro, Volta Prova.app = il bundle, home = la HOME finta di Arturo, finti = arturo-finto.py,
sonda-finta.py e claude-finto.py). Alla chiusura resta solo ~/.cache/prova-dal-vero/esiti/.

La casa finta: la finestra di prova non parla con l'Arturo della persona. In arturo.json la chiave `arturo`
punta ad arturo-finto.py, che lancia una copia di Arturo con HOME = <corsa>/home; lì ci sono due progetti
doppioni, fenice-vecchia e fenice, con todo, handoff e schede. La chiave `volta` punta a sonda-finta.py: una
nascita diventa una riga di <corsa>/nascite.jsonl, l'elenco ha le macchine della sonda vera e le sole sessioni finte
(#7828), ogni altro gesto è rifiutato.
Gli argomenti di ogni chiamata stanno in <corsa>/arturo.jsonl e <corsa>/sonda.jsonl. Il modello piccolo degli script
del mod è claude-finto.py: la prova non chiama nessun modello.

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

import datetime
import hashlib
import json
import os
import re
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
FILA = RADICE / "fila"   # un biglietto per ogni prova che aspetta: <ora in ns>-<pid>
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
# Della casa vera non si copia: i dati d'uso di Volta (l'id e la risposta della persona), il socket, le copie di scorta, la vista sugli spazi del core vero, lo stato
# condiviso (lo scrive `prepara`), l'aggiornamento del mod e le cache.
NON_COPIARE = ("herdr-app.sock", "__pycache__", "*.prima*", "view.json", "shared.json", "volta-mod", "cache", "logs",
               "update-notes-cache.md", "arturo.json", "volta-telemetria.json", "volta-telemetria.lock")
# La casa finta: i file che stanno al posto di Arturo, della sonda e del modello piccolo, le cartelle di Arturo che servono
# alla sua copia, e i due progetti doppioni (il modello è Lab.prepara di tests/test_unisci_2026_11_20.py, nel
# repository di Arturo).
FINTI = ("arturo-finto.py", "sonda-finta.py", "claude-finto.py")
# scripts/ dal 22/11/2026: la memoria (bin/memoria.py) legge scripts/melchior_recall.py, e Elimina progetto e
# Nuovo progetto scrivono le schede con lei. Senza, la prova cadeva su un modulo che un'installazione vera ha.
ARTURO_COPIA = ("bin", "hooks", "scripts")
PERDENTE, VINCITORE = "fenice-vecchia", "fenice"
REPO_FINTO = "prova/fenice"
COPPIA = "|".join(sorted((PERDENTE, VINCITORE)))   # chiaveCoppia di doppioni.js
# La seconda coppia, per S4: nasce a finestra aperta (semina_coppia), perché S3 unisce la prima.
PERDENTE2, VINCITORE2 = "grifone-vecchio", "grifone"
REPO_FINTO2 = "prova/grifone"
COPPIA2 = "|".join(sorted((PERDENTE2, VINCITORE2)))
# La terza coppia, per S5: nasce mentre la barra non la conosce ancora, e la barra rifiuta l'unione (#6290).
# La spia è un progetto da solo: la sua tessera in ⌘T dice che la barra ha appena riletto i progetti, e il
# giro dopo arriva fra GIRO_BARRA secondi. S5 clicca Unisci dentro quella finestra di tempo.
PERDENTE3, VINCITORE3 = "cervo-vecchio", "cervo"
REPO_FINTO3 = "prova/cervo"
COPPIA3 = "|".join(sorted((PERDENTE3, VINCITORE3)))
SPIA = "spia-giro"
LAVORACI = "lince"   # il progetto di S15: nessuna sessione prima di quella che lo scenario fa nascere
GIRO_BARRA = 120   # cx.timer.every(GIRO_MS, ...) di barra.js, GIRO_MS = 120000 (#7032)
# La quarta coppia, per S6 (#6314): la cartella degli handoff del perdente è un collegamento a un'altra cartella,
# un errore che Arturo dice riparabile. Il clic su Unisci deve far nascere la sessione che ripara, senza unire.
PERDENTE4, VINCITORE4 = "airone-vecchio", "airone"
REPO_FINTO4 = "prova/airone"
COPPIA4 = "|".join(sorted((PERDENTE4, VINCITORE4)))
HANDOFF = ("# Session Handoff - {data}\n## Progetto\n- Nome: {nome} / Branch: nessuno / Status: in progress\n"
           "- Filone: {nome}/stampa\n\n## Ripartenza\n**Prossimo passo:** {passo}\n")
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


def esegui(argv: list, tetto: float = 30, env: dict | None = None, cwd: Path | None = None) -> tuple:
    """(codice, stdout, stderr) di un comando; 124 se supera il tetto, 127 se manca."""
    try:
        r = subprocess.run([str(a) for a in argv], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=tetto,
                           env=env, cwd=str(cwd) if cwd else None, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "oltre %s s: %s" % (tetto, " ".join(str(a) for a in argv[:3]))
    except OSError as e:
        return 127, "", "%s: %s" % (type(e).__name__, e)


def corri(argv: list, tetto: float = 30, env: dict | None = None, cwd: Path | None = None) -> tuple:
    """(codice, uscita) di un comando, con stdout e stderr insieme."""
    rc, out, err = esegui(argv, tetto, env, cwd)
    return rc, (out + err).strip()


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
        cartelle = [str(p) for p in sorted(RADICE.iterdir()) if p.name not in (ESITI.name, LUCCHETTO.name, FILA.name)]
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


def in_fila() -> list:
    """I biglietti di chi aspetta il turno, dal primo arrivato. Quello di un processo morto si toglie."""
    vivi = []
    for p in sorted(FILA.iterdir()) if FILA.is_dir() else []:
        pid = p.name.rpartition("-")[2]
        if pid.isdigit() and vivo(int(pid)):
            vivi.append(p.name)
        else:
            p.unlink(missing_ok=True)
    return vivi


class Turno:
    """Il lucchetto. Chi apre una corsa (`apre`) entra solo se nessuna altra è aperta e nessuno è arrivato prima, e
    aspetta fino a `attendi` secondi (#7822) in ordine di arrivo (#7828): si aspetta sia il comando di un'altra sessione
    sia la sua corsa aperta passo per passo, che fra un comando e l'altro non ha lucchetto. Gli altri comandi (lancia,
    passo, chiudi) sono di chi ha già la corsa: niente fila."""

    def __init__(self, attendi: float = 0, pausa: float = 2, apre: bool = True):
        self.attendi, self.pausa, self.apre, self.mio, self.lucchetto = attendi, pausa, apre, False, Lucchetto()

    def impedito(self, biglietto: str) -> str | None:
        """Perché non tocca ancora a noi, o None."""
        c = leggi_corsa()
        if c:
            return "c'è già una corsa aperta alle %s (%s): se chi l'ha aperta non lavora più, lancia `chiudi`" % (c.get("nata"), c.get("cartella"))
        prima = [b for b in in_fila() if b < biglietto]
        return "prima di questa ci sono %d prove in fila" % len(prima) if len(prima) > 1 else "prima di questa c'è una prova in fila" if prima else None

    def __enter__(self):
        if not self.apre:
            self.lucchetto.__enter__()
            self.mio = True
            return self
        FILA.mkdir(parents=True, exist_ok=True)
        biglietto = "%020d-%d" % (time.time_ns(), os.getpid())
        (FILA / biglietto).touch()
        try:
            return self.aspetta(biglietto)
        finally:
            (FILA / biglietto).unlink(missing_ok=True)

    def aspetta(self, biglietto: str):
        fine, detto = time.time() + self.attendi, None
        while True:
            # si guarda prima senza lucchetto: chi aspetta non lo toglie ai comandi di chi ha la corsa aperta
            motivo = self.impedito(biglietto)
            if not motivo:
                try:
                    self.lucchetto.__enter__()
                    self.mio = True
                    motivo = self.impedito(biglietto)
                    if not motivo:
                        return self
                    self.__exit__()
                except Errore as e:
                    motivo = str(e)
            if time.time() >= fine:
                raise Errore(motivo)
            if motivo != detto:
                print("PROVA DAL VERO: aspetto il turno, %s" % motivo, file=sys.stderr, flush=True)
                detto = motivo
            time.sleep(self.pausa)

    def __exit__(self, *_):
        self.lucchetto.__exit__()
        self.mio = False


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
    tieni = ("HOME", "USER", "LOGNAME", "PATH", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "SHELL", "SSH_AUTH_SOCK", "__CF_USER_TEXT_ENCODING",
            "VOLTA_TELEMETRIA_URL")  # un server locale per i dati d'uso: senza, la finestra di prova non manda niente (#7503)
    env = {k: os.environ[k] for k in tieni if os.environ.get(k)}
    env.update(HERDR_APP_HOME=c["casa"], HC_SESSION=c["sessione"], HERDR_PROVA="1")
    if c.get("home"):
        # la cartella di Claude finta (casaClaude di config.js): il mod ci scrive l'ordine dei reparti (#7946)
        env["CLAUDE_CONFIG_DIR"] = str(Path(c["home"]) / ".claude")
    if c.get("finti"):
        env["VOLTA_COMPITO_CLAUDE"] = str(Path(c["finti"]) / FINTI[2])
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


def arturo_vero() -> tuple:
    """(python, cartella) dell'Arturo della persona, da arturo.json della casa vera: la copia della HOME finta
    viene da lì."""
    try:
        vero = json.loads((CASA_VERA / "arturo.json").read_text())
    except (OSError, ValueError):
        vero = {}
    comando = vero.get("arturo") if isinstance(vero.get("arturo"), list) and vero.get("arturo") else ["python3", str(CASA / ".claude" / "bin" / "arturo")]
    radice = Path(vero["radice"]) if isinstance(vero.get("radice"), str) and vero.get("radice") else Path(str(comando[-1])).parent.parent
    # PROVA_ARTURO: la casa finta copia un altro Arturo, per provare un ramo di Arturo prima di pubblicarlo (#6314)
    if os.environ.get("PROVA_ARTURO"):
        radice = Path(os.environ["PROVA_ARTURO"]).expanduser()
    if not all((radice / "bin" / f).is_file() for f in ("arturo", "unisci.py", "doppioni.py")):
        raise Errore("%s non ha bin/arturo, bin/unisci.py e bin/doppioni.py: la casa finta vuole un Arturo che sa unire due progetti "
                     "e cercare i doppioni (arturo progetti doppioni, dal 23/11/2026)" % radice)
    return str(comando[0]), radice


def arturo_finto(c: dict, *argomenti: str, tetto: float = 120) -> tuple:
    """Un comando all'Arturo della casa finta, come lo lancia la finestra: (codice, stdout, stderr)."""
    return esegui([sys.executable, Path(c["finti"]) / FINTI[0], c["arturo_bin"], *argomenti], tetto, env=ambiente(c), cwd=Path(c["base"]))


def sonda_finta(c: dict, *argomenti: str, tetto: float = 90) -> tuple:
    """Un comando alla sonda finta, come lo lancia la finestra: (codice, stdout, stderr)."""
    return esegui([sys.executable, Path(c["finti"]) / FINTI[1], *argomenti], tetto, env=ambiente(c), cwd=Path(c["lavoro"]))


def casa_finta(c: dict) -> None:
    """La HOME finta e i due finti. Dentro: una copia di Arturo, e due progetti doppioni coi loro todo, handoff
    e schede. I todo li scrive Arturo stesso, passando da arturo-finto.py: se l'involucro non regge, si vede qui."""
    home, finti = Path(c["home"]), Path(c["finti"])
    _python, radice = arturo_vero()
    cl = home / ".claude"
    cl.mkdir(parents=True)
    for cartella in ARTURO_COPIA:
        shutil.copytree(radice / cartella, cl / cartella, ignore=shutil.ignore_patterns("__pycache__", "*.local"))
    (cl / "shared").mkdir()
    for guida in ("collega-database.md", "copia-github.md"):   # S21, con un Arturo che le ha
        if (radice / "shared" / guida).is_file():
            shutil.copyfile(radice / "shared" / guida, cl / "shared" / guida)
    finti.mkdir()
    for nome in FINTI:
        shutil.copy2(REPO / "volta" / nome, finti / nome)
    scrivi_json(finti / "finti.json", {"home": c["home"], "base": c["base"], "arturo_log": c["arturo_log"], "sonda_log": c["sonda_log"],
                                       "nascite": c["nascite"], "sonda_vera": str(Path(c["casa"]) / "mods" / "arturo" / "volta_sonda.py")})
    for argomenti in (("todo", "aggiungi", "Chiamare la tipografia", "--progetto", PERDENTE),
                      ("todo", "aggiungi", "Mandare le bozze", "--progetto", PERDENTE),
                      ("todo", "fatto", "2"),
                      ("todo", "aggiungi", "Lavoro del vincitore", "--progetto", VINCITORE),
                      ("todo", "stato", "bozze in stampa", "--progetto", PERDENTE)):
        rc, out, err = arturo_finto(c, *argomenti)
        if rc != 0:
            raise Errore("la casa finta non si prepara, `arturo %s` esce %s: %s" % (" ".join(argomenti[:2]), rc, (err or out).strip()[-300:]))
    handoff = cl / "data" / "handoffs"
    for nome, data, passo in ((PERDENTE, "2026-11-18_10-00", "io chiamo la tipografia."), (PERDENTE, "2026-11-19_09-00", "rileggo le bozze."),
                              (VINCITORE, "2026-11-18_10-00", "scelgo la carta.")):
        (handoff / nome).mkdir(parents=True, exist_ok=True)
        giorno, ora = data.split("_")
        (handoff / nome / ("HANDOFF_%s.md" % data)).write_text(HANDOFF.format(data="%s %s" % (giorno, ora.replace("-", ":")), nome=nome, passo=passo), encoding="utf-8")
    (handoff / "INDEX.md").write_text(
        "| Progetto | Ultimo handoff | Data | Stato | Prossimo passo |\n|---|---|---|---|---|\n"
        "| {p} — {p}/stampa | [HANDOFF_2026-11-19_09-00.md]({p}/HANDOFF_2026-11-19_09-00.md) | 2026-11-19 | in progress | rileggo le bozze. |\n"
        "| {v} — {v}/stampa | [HANDOFF_2026-11-18_10-00.md]({v}/HANDOFF_2026-11-18_10-00.md) | 2026-11-18 | in progress | scelgo la carta. |\n"
        .format(p=PERDENTE, v=VINCITORE), encoding="utf-8")
    schede = cl / "data" / "memory" / "progetti"
    schede.mkdir(parents=True)
    # Lo stesso repository nelle due schede: è il segno per cui Cerca doppioni propone la coppia (doppioni.js).
    (schede / ("progetto-%s.md" % PERDENTE)).write_text(
        "---\nname: progetto-%s\ndescription: la rivista, vecchia\nalias: [rivista]\ncartella: ~/Documents/ClaudeCode/fenice-codice\n"
        "repo: %s\nstatus: active\n---\nLa tipografia è a Torino.\n" % (PERDENTE, REPO_FINTO), encoding="utf-8")
    (schede / ("progetto-%s.md" % VINCITORE)).write_text(
        "---\nname: progetto-%s\ndescription: la rivista\nrepo: %s\nstatus: active\n---\nCorpo del vincitore.\n" % (VINCITORE, REPO_FINTO), encoding="utf-8")
    (schede / "persona-tipografo.md").write_text(
        "---\nname: persona-tipografo\n---\nStampa [[progetto-%s]] e [[progetto-altro]].\n" % PERDENTE, encoding="utf-8")
    sessioni = cl / "cache" / "scheda"
    sessioni.mkdir(parents=True)
    scrivi_json(sessioni / "s1.json", {"stato": "attende", "progetto": PERDENTE})
    scrivi_json(sessioni / "s2.json", {"stato": "attende", "progetto": "altro"})


def semina_progetti(c: dict, voci: tuple) -> None:
    """Progetti nuovi nella HOME finta, scritti a finestra aperta: per ognuno una scheda e un handoff. `voci` sono
    (nome, data dell'handoff, prossimo passo, descrizione, repository)."""
    cl = Path(c["home"]) / ".claude"
    guardia(cl)
    handoff, schede = cl / "data" / "handoffs", cl / "data" / "memory" / "progetti"
    for nome, data, passo, cosa, repo in voci:
        (handoff / nome).mkdir(parents=True, exist_ok=True)
        giorno, ora = data.split("_")
        (handoff / nome / ("HANDOFF_%s.md" % data)).write_text(HANDOFF.format(data="%s %s" % (giorno, ora.replace("-", ":")), nome=nome, passo=passo), encoding="utf-8")
        (schede / ("progetto-%s.md" % nome)).write_text(
            "---\nname: progetto-%s\ndescription: %s\nrepo: %s\nstatus: active\n---\nCorpo di %s.\n" % (nome, cosa, repo, nome), encoding="utf-8")
        with (handoff / "INDEX.md").open("a", encoding="utf-8") as f:
            f.write("| {n} — {n}/stampa | [HANDOFF_{d}.md]({n}/HANDOFF_{d}.md) | {g} | in progress | {p} |\n".format(n=nome, d=data, g=giorno, p=passo))


def semina_coppia(c: dict) -> None:
    """La seconda coppia di doppioni, per S4: lo stesso repository nelle due schede. Resta grifone, che ha
    l'handoff più recente."""
    semina_progetti(c, ((PERDENTE2, "2026-11-17_10-00", "cerco le foto.", "il catalogo, vecchio", REPO_FINTO2),
                        (VINCITORE2, "2026-11-19_10-00", "scrivo le didascalie.", "il catalogo", REPO_FINTO2)))


def semina_rotta(c: dict) -> None:
    """La terza coppia nella HOME finta, a finestra aperta: due schede con lo stesso repository; gli handoff di
    airone-vecchio stanno in un'altra cartella, e la sua cartella è un collegamento lì."""
    cl = Path(c["home"]) / ".claude"
    guardia(cl)
    handoff, schede = cl / "data" / "handoffs", cl / "data" / "memory" / "progetti"
    altrove = handoff / "airone-archivio"
    altrove.mkdir(parents=True, exist_ok=True)
    for cartella, nome, data, passo in ((altrove, PERDENTE4, "2026-11-16_10-00", "conto le uova."),
                                        (handoff / VINCITORE4, VINCITORE4, "2026-11-19_11-00", "fotografo il nido.")):
        cartella.mkdir(parents=True, exist_ok=True)
        giorno, ora = data.split("_")
        (cartella / ("HANDOFF_%s.md" % data)).write_text(HANDOFF.format(data="%s %s" % (giorno, ora.replace("-", ":")), nome=nome, passo=passo), encoding="utf-8")
        (schede / ("progetto-%s.md" % nome)).write_text(
            "---\nname: progetto-%s\ndescription: il nido\nrepo: %s\nstatus: active\n---\nCorpo di %s.\n" % (nome, REPO_FINTO4, nome), encoding="utf-8")
    (handoff / PERDENTE4).symlink_to("airone-archivio")


def casa_di_prova(c: dict) -> None:
    """La casa della finestra di prova: quella vera senza stato, col mod di questo repository, con tutto
    ciò che agisce da solo spento, e con Arturo e la sonda sostituiti dai due finti."""
    casa, base = Path(c["casa"]), Path(c["base"])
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
    # Di arturo.json resta solo chi è la persona: niente sorgente del mod, niente canale dell'app, niente
    # generatore di immagini, niente lead. Arturo è quello finto: l'ultima voce finisce in /bin/arturo, perché il
    # mod legge da lì la cartella e le capacità di Arturo (config() di config.js). La sonda è quella finta. Il modello piccolo di ⌘N è
    # spento: la prova non chiama nessun modello.
    python, _radice = arturo_vero()
    arturo = {k: vero[k] for k in ("chi",) if k in vero}
    arturo.update(arturo=[python, str(Path(c["finti"]) / FINTI[0]), c["arturo_bin"]], radice=str(Path(c["home"]) / ".claude"),
                  volta=str(Path(c["finti"]) / FINTI[1]), base=str(base), lead=False, congedo="spento", ripresa="spenta",
                  mod_modo="manuale", compito_modello="spento", base_da_scegliere=True)   # la domanda del benvenuto: S16
    scrivi_json(casa / "arturo.json", arturo)
    # Senza i due benvenuti: sono finestre a parte, e un tasto finirebbe lì. Senza la revisione della settimana,
    # che si apre da sola alla prima lettura di ogni settimana (settimana() di barra.js) e coprirebbe la finestra.
    anno, settimana, _giorno = datetime.date.today().isocalendar()
    scrivi_json(casa / "shared.json", {"layout": "arturo", "frame.welcomed": "skipped", "arturo.guida": "vista",
                                       "arturo.settimana": "%d-W%02d" % (anno, settimana)})
    # La domanda sui dati d'uso risulta già fatta: il suo avviso arriva dopo qualche minuto e copre i pulsanti in fondo al
    # pannello, e S14 dopo S13 usciva rosso (29/12/2026).
    scrivi_json(casa / "volta-telemetria.json", {"chiesta": datetime.date.today().isoformat()})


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


def prepara(app: str = "build", bundle_serve: bool = True) -> dict:
    """La corsa: casa, casa finta e bundle. Senza `bundle_serve` niente bundle: bastano alle prove senza finestra."""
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
    home, finti = cartella / "home", cartella / "finti"
    for p in (cartella, casa, base, lavoro, bundle, home, finti):
        guardia(p)
    c = {"cartella": str(cartella), "casa": str(casa), "base": str(base), "lavoro": str(lavoro), "bundle": str(bundle),
         "eseguibile": str(bundle / ESEGUIBILE), "app": app, "sessione": SESSIONE, "pid": None, "nata": time.strftime("%Y-%m-%d %H:%M:%S"),
         "home": str(home), "finti": str(finti), "arturo_bin": str(home / ".claude" / "bin" / "arturo"),
         "arturo_log": str(cartella / "arturo.jsonl"), "sonda_log": str(cartella / "sonda.jsonl"), "nascite": str(cartella / "nascite.jsonl")}
    cartella.mkdir(parents=True)
    scrivi_json(CORSA, c)   # prima del resto: una preparazione rotta a metà si toglie con `chiudi`
    base.mkdir()
    lavoro.mkdir()
    casa_di_prova(c)
    casa_finta(c)
    if bundle_serve:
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
            if p.is_dir() and p.name not in (ESITI.name, FILA.name):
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


def conta(file: Path, testo: str) -> int:
    try:
        return file.read_text(encoding="utf-8", errors="replace").count(testo)
    except OSError:
        return 0


def impronta_vera(casa: Path = CASA) -> dict:
    """I segni che una prova lascerebbe nella HOME della persona se uscisse dalla casa finta: i due progetti
    finti fra handoff, schede, todo, terminali e scarti di Volta. Si confronta prima e dopo: le altre sessioni
    scrivono in quelle cartelle mentre la prova gira, quindi non si guarda l'albero intero ma solo i due nomi."""
    dati, volta = casa / ".claude" / "data", casa / ".config" / "herdr-app"
    segni = {}
    for nome in (PERDENTE, VINCITORE, PERDENTE2, VINCITORE2):
        segni["handoff di %s" % nome] = (dati / "handoffs" / nome).exists()
        for cartella in ("progetti", "_archive/progetti"):
            segni["scheda di %s in %s" % (nome, cartella)] = (dati / "memory" / cartella / ("progetto-%s.md" % nome)).exists()
    segni["todo"] = conta(dati / "todo" / "eventi.jsonl", '"%s' % VINCITORE)
    segni["indice degli handoff"] = conta(dati / "handoffs" / "INDEX.md", PERDENTE)
    segni["ordine dei reparti"] = conta(dati / "progetti" / "reparti.json", '"martello"')
    segni["scarti di Volta"] = conta(volta / "doppioni-scartati.json", VINCITORE)
    try:
        segni["terminali"] = sum(1 for f in (casa / ".claude" / "cache" / "scheda").glob("*.json") if conta(f, PERDENTE))
    except OSError:
        segni["terminali"] = 0
    try:
        segni["arturo.json di Volta"] = hashlib.sha256((volta / "arturo.json").read_bytes()).hexdigest()[:16]
    except OSError:
        segni["arturo.json di Volta"] = None
    return segni


def impronta(cartella: Path) -> str:
    """Nomi, misure e date di tutto ciò che sta in `cartella`: cambia se qualcosa ci scrive."""
    h = hashlib.sha256()
    for p in sorted(cartella.rglob("*")):
        st = p.lstat()
        h.update(("%s|%s|%s\n" % (p.relative_to(cartella).as_posix(), st.st_size, st.st_mtime_ns)).encode())
    return h.hexdigest()


def righe(file) -> list:
    try:
        return [json.loads(r) for r in Path(file).read_text(encoding="utf-8").splitlines() if r.strip()]
    except (OSError, ValueError):
        return []


def titoli(c: dict, progetto: str) -> list:
    rc, out, _err = arturo_finto(c, "todo", "lista", "--progetto", progetto, "--tutti", "--json")
    try:
        d = json.loads(out)
        return sorted([t["titolo"] for g in d["gruppi"] for t in g["todo"]] + [t["titolo"] for t in d.get("chiusi_todo", [])])
    except (ValueError, KeyError, TypeError):
        return []


def prova_casa(c: dict) -> None:
    """F1: la casa di prova nomina solo i finti, e l'Arturo finto vede i due progetti coi loro todo."""
    a = json.loads((Path(c["casa"]) / "arturo.json").read_text())
    for chiave, valore in (("arturo", a["arturo"][1]), ("arturo", a["arturo"][2]), ("radice", a["radice"]), ("volta", a["volta"]), ("base", a["base"])):
        if not dentro(Path(valore), Path(c["cartella"])):
            raise Errore("arturo.json della casa di prova: %s punta fuori dalla corsa (%s)" % (chiave, valore))
    if a.get("compito_modello") != "spento" or a.get("lead") is not False:
        raise Errore("arturo.json della casa di prova lascia acceso il modello di ⌘N o il lead")
    rc, out, err = arturo_finto(c, "progetti", "--json")
    try:
        nomi = sorted(p["slug"] for p in json.loads(out)["progetti"])
    except (ValueError, KeyError, TypeError):
        nomi = []
    if rc != 0 or nomi != [VINCITORE, PERDENTE]:
        raise Errore("l'Arturo finto non vede i due progetti soli: %s %s" % (nomi, err.strip()[-200:]))
    if titoli(c, PERDENTE) != ["Chiamare la tipografia", "Mandare le bozze"] or titoli(c, VINCITORE) != ["Lavoro del vincitore"]:
        raise Errore("i todo della casa finta non sono quelli attesi: %s, %s" % (titoli(c, PERDENTE), titoli(c, VINCITORE)))


def prova_involucro(c: dict) -> None:
    """F2: l'anteprima dell'unione non scrive e lascia l'argv nel registro; l'unione vera cambia la HOME finta;
    un Arturo fuori dalla HOME finta è rifiutato."""
    home, argv = Path(c["home"]), ["progetti", "unisci", PERDENTE, VINCITORE, "--prova", "--json"]
    prima = impronta(home)
    rc, out, err = arturo_finto(c, *argv)
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    if rc != 0 or d.get("prova") is not True or d.get("todo") != 2 or d.get("handoff") != 2:
        raise Errore("l'anteprima dell'unione non torna: codice %s, %s %s" % (rc, out.strip()[-200:], err.strip()[-200:]))
    if impronta(home) != prima:
        raise Errore("l'anteprima dell'unione ha scritto nella HOME finta")
    if not any(r.get("argv") == argv for r in righe(c["arturo_log"])):
        raise Errore("arturo.jsonl non ha gli argomenti dell'anteprima")
    # L'Arturo della persona esiste davvero: se l'involucro lo lanciasse, leggerebbe soltanto, e nella HOME finta.
    rc, out, err = esegui([sys.executable, Path(c["finti"]) / FINTI[0], arturo_vero()[1] / "bin" / "arturo", "todo", "lista"], 30,
                          env=ambiente(c), cwd=Path(c["base"]))
    if rc != 2 or "non è l'Arturo della HOME finta" not in err:
        raise Errore("l'involucro non rifiuta un Arturo fuori dalla HOME finta: codice %s, %s" % (rc, (err or out).strip()[-200:]))
    rc, out, err = arturo_finto(c, "progetti", "unisci", PERDENTE, VINCITORE, "--json")
    if rc != 0:
        raise Errore("l'unione nella HOME finta esce %s: %s" % (rc, (err or out).strip()[-300:]))
    dati = home / ".claude" / "data"
    if (dati / "handoffs" / PERDENTE).exists() or len(list((dati / "handoffs" / VINCITORE).glob("HANDOFF_*.md"))) != 3:
        raise Errore("dopo l'unione gli handoff non stanno tutti e tre nella cartella di %s" % VINCITORE)
    if titoli(c, VINCITORE) != ["Chiamare la tipografia", "Lavoro del vincitore", "Mandare le bozze"]:
        raise Errore("dopo l'unione i todo di %s sono %s" % (VINCITORE, titoli(c, VINCITORE)))


def prova_sonda(c: dict) -> None:
    """F3: una nascita diventa una riga e risponde col contratto; un gesto che agisce è rifiutato; l'elenco
    ha le macchine della sonda vera e solo sessioni finte."""
    rc, out, err = sonda_finta(c, "--entro", "30", "nasci", "qui", "--progetto", VINCITORE, "--", "scrivi", "il sommario")
    d = risposta(out)
    if rc != 0 or not all(d.get(k) for k in ("id", "sessionId", "attach", "macchina")) or d.get("progetto") != VINCITORE:
        raise Errore("la nascita finta non risponde col contratto della sonda: codice %s, %s %s" % (rc, out.strip()[-200:], err.strip()[-200:]))
    nate = righe(c["nascite"])
    if len(nate) != 1 or nate[0].get("id") != d["id"] or nate[0].get("prompt") != "scrivi il sommario" or nate[0].get("progetto") != VINCITORE:
        raise Errore("nascite.jsonl non ha la riga della nascita: %s" % nate)
    for argv in (("--entro", "20", "azione", "qui", "stop", "abcd1234"), ("apri", "qui", "abcd1234"), ("sposta", "qui", "altrove", "abcd1234", "x"),
                 ("fork", "qui", "abcd1234"), ("servizio", "qui"), ()):
        rc, out, err = sonda_finta(c, *argv)
        if rc != 1 or "non si prova" not in str(risposta(out).get("errore")):
            raise Errore("la sonda finta non rifiuta `%s`: codice %s, %s" % (" ".join(argv), rc, (out or err).strip()[-200:]))
    if len(righe(c["nascite"])) != 1:
        raise Errore("un gesto rifiutato ha scritto in nascite.jsonl")
    rc, out, err = sonda_finta(c, "--entro", "60", "volta")
    try:
        elenco = json.loads(out)
    except ValueError:
        elenco = {}
    if rc != 0 or not isinstance(elenco.get("sessioni"), list) or not isinstance(elenco.get("macchine"), list):
        raise Errore("l'elenco non passa dalla sonda vera: codice %s, %s" % (rc, (err or out).strip()[-300:]))
    if [s.get("id") for s in elenco["sessioni"]] != [d["id"]]:
        raise Errore("nell'elenco ci sono %d sessioni che la prova non ha fatto nascere" % (len(elenco["sessioni"]) - 1))
    esiti = [(r.get("verbo"), r.get("esito")) for r in righe(c["sonda_log"])]
    if esiti.count(("nasci", "finta")) != 1 or esiti.count(("volta", "passata alla sonda vera")) != 1 or sum(1 for _v, e in esiti if e == "rifiutato") != 6:
        raise Errore("sonda.jsonl non racconta le chiamate: %s" % esiti)


PROVE_FINTE = (("casa", prova_casa), ("involucro", prova_involucro), ("sonda", prova_sonda))


def senza_finestra() -> dict:
    """Le quattro prove della casa finta, senza aprire la finestra: casa, involucro di Arturo, sonda finta, e
    la HOME della persona uguale a prima."""
    fatto: dict = {"prove": {}}
    prima = impronta_vera()
    try:
        c = prepara("build", bundle_serve=False)
        for nome, prova in PROVE_FINTE:
            try:
                prova(c)
                fatto["prove"][nome] = "verde"
            except Errore as e:
                fatto["prove"][nome] = "rosso: %s" % e
    except Errore as e:
        fatto["errore"] = str(e)
    finally:
        rimasti = chiudi()
    dopo = impronta_vera()
    cambiati = sorted(k for k in prima if prima[k] != dopo.get(k))
    sporca = [k for k, v in dopo.items() if v is True]
    fatto["prove"]["home vera"] = "verde" if not cambiati and not sporca else "rosso: nella HOME vera è cambiato %s" % ", ".join(cambiati or sporca)
    if rimasti["processi"] or rimasti["cartelle"]:
        fatto["resti"] = rimasti
        fatto.setdefault("errore", "la pulizia ha lasciato dei resti")
    verdi = all(v == "verde" for v in fatto["prove"].values()) and len(fatto["prove"]) == len(PROVE_FINTE) + 1
    fatto["esito"] = "verde" if verdi and "errore" not in fatto else "rosso"
    return fatto


# I dialoghi che possono coprire la finestra: la radice di ognuno (l'id del suo `div` più esterno).
DIALOGHI = ("checklist-corpo", "settimana-elenco", "compito", "doppioni", "unisci", "lotto", "nuovo-progetto", "rinomina-progetto", "menu-progetto", "menu-sessione", "azioni", "nuovo", "sposta-todo")
ATTESA_PASSO = 20      # secondi perché l'effetto di un gesto si veda
ATTESA_REGISTRO = 60   # secondi perché la finestra scriva i suoi eventi nel registro


class Banco:
    """I gesti di uno scenario sulla finestra di prova aperta, e gli scatti: uno per passo, numerati."""

    def __init__(self, c: dict, esiti: Path):
        self.c, self.esiti, self.scenario, self.n, self.scatti = c, esiti, "", 0, []

    def prova(self, *argomenti: str) -> dict:
        rc, out = comando(self.c, ["prova", *argomenti])
        d = risposta(out)
        if rc != 0 or not d or d.get("error"):
            raise Errore("%s: `prova %s` risponde %s" % (self.scenario, " ".join(argomenti), (d.get("error") if d else out[-200:]) or "codice %s" % rc))
        return d

    def tasto(self, *tasti: str) -> None:
        d = self.prova("key", *tasti)
        if d.get("keys") != list(tasti):
            raise Errore("%s: i tasti %s non sono arrivati: %s" % (self.scenario, " ".join(tasti), d))

    def scrivi(self, testo: str) -> None:
        d = self.prova("type", testo)
        if d.get("typed") != len(testo):
            raise Errore("%s: di \"%s\" sono entrati %s caratteri su %s" % (self.scenario, testo, d.get("typed"), len(testo)))

    def clic(self, ident: str, destro: bool = False) -> None:
        self.prova("click", "--id", ident, *(["--right"] if destro else []))

    def ids(self, prefisso: str = "") -> list:
        return [e["id"] for e in self.prova("elements", *(["--prefix", prefisso] if prefisso else [])).get("elements") or []]

    def visibile(self, ident: str) -> bool:
        return bool(self.prova("elements", "--id", ident).get("elements"))

    def aspetta(self, vero, cosa: str, tetto: float = ATTESA_PASSO):
        """Aspetta che `vero()` dia un valore vero e lo restituisce; oltre il tetto è un errore che dice `cosa`."""
        fine = time.time() + tetto
        while True:
            valore = vero()
            if valore:
                return valore
            if time.time() >= fine:
                self.scatto("rosso")
                raise Errore("%s: dopo %s s non vedo %s" % (self.scenario, tetto, cosa))
            time.sleep(0.3)

    def c_e(self, *ident: str, tetto: float = ATTESA_PASSO) -> None:
        self.aspetta(lambda: all(self.visibile(i) for i in ident), "a schermo: %s" % ", ".join(ident), tetto)

    def non_c_e(self, *ident: str, tetto: float = ATTESA_PASSO) -> None:
        self.aspetta(lambda: not any(self.visibile(i) for i in ident), "sparire: %s" % ", ".join(ident), tetto)

    def scatto(self, nome: str) -> None:
        self.n += 1
        file = self.esiti / ("%s-%02d-%s.png" % (self.scenario or "prova", self.n, nome))
        rc, out = comando(self.c, ["shot", file])
        if rc != 0 or not file.is_file() or file.stat().st_size < 1000:
            raise Errore("%s: lo scatto %s non c'è: %s" % (self.scenario, file.name, out[-200:]))
        self.scatti.append(file.name)

    def sgombra(self) -> None:
        """Chiude i dialoghi rimasti aperti: uno scenario parte dalla finestra libera."""
        for _ in range(6):
            aperti = [d for d in DIALOGHI if self.visibile(d)]
            if not aperti:
                return
            self.tasto("escape")
            time.sleep(0.4)
        raise Errore("%s: non riesco a chiudere %s" % (self.scenario, ", ".join(aperti)))

    # Cosa ha lasciato la finestra fuori da sé.
    def nascite(self) -> list:
        return righe(self.c["nascite"])

    def arturo(self, *inizio: str) -> list:
        """Gli argomenti delle chiamate ad Arturo che cominciano con `inizio`."""
        return [r["argv"] for r in righe(self.c["arturo_log"]) if r.get("argv", [])[:len(inizio)] == list(inizio)]

    def registro(self, evento: str) -> list:
        trovati = []
        for f in sorted((Path(self.c["casa"]) / "cache" / "volta-registro").glob("eventi-*.jsonl")):
            trovati += [r for r in righe(f) if r.get("evento") == evento and r.get("fonte") == "finestra"]
        return trovati

    def scarti(self) -> int:
        """Il conto dei gesti sulla coppia in doppioni-scartati.json: dispari = scartata, pari = rimessa."""
        try:
            voce = json.loads((Path(self.c["casa"]) / "doppioni-scartati.json").read_text()).get(COPPIA)
        except (OSError, ValueError):
            return 0
        return voce.get("n", 0) if isinstance(voce, dict) else int(bool(voce))

    def handoff(self, progetto: str) -> int:
        return len(list((Path(self.c["home"]) / ".claude" / "data" / "handoffs" / progetto).glob("HANDOFF_*.md")))


def clic_fuori(b: Banco, dialogo: str) -> None:
    """Un clic a sinistra del dialogo, sul velo. La pausa divide due clic di fila: il secondo di un doppio clic non conta."""
    posto = b.prova("elements", "--id", dialogo)["elements"][0]
    time.sleep(1)
    b.prova("click", str(posto["x"] - 60), str(posto["y"] + 60))
    time.sleep(1)


def avvisa_prima(b: Banco, chi: str, dialogo: str, avviso: str, testo: str) -> None:
    """Un dialogo con un campo solo (#8101), già aperto: col testo scritto Esc avvisa, una battuta ricomincia il conto, il
    clic fuori avvisa e il secondo chiude."""
    time.sleep(0.5)   # il campo prende il fuoco dopo 300 ms
    b.scrivi(testo)
    b.tasto("escape")
    time.sleep(1)
    b.scatto("%s-esc" % dialogo)
    if not b.visibile(dialogo) or not b.visibile(avviso):
        raise Errore("%s: col testo scritto il primo Esc chiude %s, o non avvisa" % (chi, dialogo))
    b.scrivi(" alto")
    b.non_c_e(avviso)
    clic_fuori(b, dialogo)
    if not b.visibile(dialogo) or not b.visibile(avviso):
        raise Errore("%s: col testo scritto un clic fuori chiude %s, o non avvisa" % (chi, dialogo))
    clic_fuori(b, dialogo)
    b.non_c_e(dialogo)


def compito_nuovo(b: Banco, testo: str, riga: str) -> None:
    """⌘N, il testo, e la riga del progetto proposto a schermo."""
    b.tasto("cmd-n")
    b.c_e("compito")
    b.scrivi(testo)
    b.c_e(riga)


def nata(b: Banco, quante: int, progetto: str, testo: str) -> dict:
    """Aspetta la nascita numero `quante` e controlla progetto e compito."""
    b.aspetta(lambda: len(b.nascite()) >= quante, "la nascita numero %s in nascite.jsonl" % quante)
    b.non_c_e("compito")
    tutte = b.nascite()
    ultima = tutte[-1]
    if len(tutte) != quante or ultima.get("progetto") != progetto or testo not in str(ultima.get("prompt")):
        raise Errore("%s: attesa la nascita %s in %s con \"%s\", trovate %s: %s" % (b.scenario, quante, progetto, testo, len(tutte), ultima))
    return ultima


def scenario_compito(b: Banco) -> None:
    """S1, ⌘N con la tastiera (#6197): Esc avvisa, poi chiude e non fa nascere niente, Invio fa nascere nel progetto
    proposto, le frecce cambiano progetto, Shift+Invio va a capo, ⌘Invio fa nascere e apre la scheda. Ogni nascita
    lascia un evento nel registro. ⌘N funziona anche con la barra di sinistra nascosta (#7309)."""
    prima = len(b.nascite())
    b.tasto("cmd-n")
    b.c_e("compito")
    b.scatto("dialogo-vuoto")
    b.scrivi("%s: questo non parte" % VINCITORE)
    b.c_e("compito-r-progetto-%s" % VINCITORE)
    b.tasto("escape")
    time.sleep(1)
    if not b.visibile("compito"):
        raise Errore("S1: il primo Esc chiude il dialogo col testo scritto")
    b.scatto("esc-avvisa")
    b.tasto("escape")
    b.non_c_e("compito")
    time.sleep(2)
    if len(b.nascite()) != prima:
        raise Errore("S1: Esc ha fatto nascere una sessione")
    b.scatto("esc-chiude")

    # un clic fuori fa come Esc (#8089): a campo vuoto chiude, col testo avvisa e solo il secondo chiude
    b.tasto("cmd-n")
    b.c_e("compito")
    clic_fuori(b, "compito")
    b.non_c_e("compito")
    compito_nuovo(b, "%s: nemmeno questo parte" % VINCITORE, "compito-r-progetto-%s" % VINCITORE)
    clic_fuori(b, "compito")
    b.scatto("fuori-avvisa")
    if not b.visibile("compito"):
        raise Errore("S1: un clic fuori chiude il dialogo col testo scritto")
    clic_fuori(b, "compito")
    b.non_c_e("compito")
    if len(b.nascite()) != prima:
        raise Errore("S1: un clic fuori ha fatto nascere una sessione")

    # con la barra di sinistra nascosta (⌘B) i comandi li legge la barra di stato, che la mostra e li rimanda: due volte
    # di fila, perché il ciclo aspetta il primo prima di leggere il secondo (#7309)
    for _ in range(2):
        b.tasto("cmd-b")
        b.non_c_e("barra-cima")
        b.tasto("cmd-n")
        b.c_e("compito", "barra-cima")
        b.scatto("barra-nascosta")
        b.tasto("escape")
        b.non_c_e("compito")

    compito_nuovo(b, "%s: scrivi il sommario è-ok" % VINCITORE, "compito-r-progetto-%s" % VINCITORE)
    b.scatto("compito-scritto")
    b.tasto("enter")
    nata(b, prima + 1, VINCITORE, "scrivi il sommario è-ok")
    b.scatto("invio-parte")

    compito_nuovo(b, "%s: impagina il numero" % VINCITORE, "compito-r-progetto-%s" % PERDENTE)
    b.tasto("down", "down", "up")   # dalla proposta alla seconda riga
    b.scatto("frecce")
    b.tasto("enter")
    nata(b, prima + 2, PERDENTE, "impagina il numero")

    # su più righe (#6198): Shift+Invio va a capo, Tab non fa niente, ↑ torna alla riga prima, Invio manda tutto
    compito_nuovo(b, "%s: elenco" % VINCITORE, "compito-r-progetto-%s" % VINCITORE)
    b.tasto("shift-enter")
    b.scrivi("- voce")
    b.tasto("tab", "up")
    b.scrivi("!")
    b.scatto("due-righe")
    b.tasto("enter")
    nata(b, prima + 3, VINCITORE, "%s!: elenco - voce" % VINCITORE)

    # il clic sull'avviso apre la sessione nata dietro (#7301)
    schede = len([i for i in b.ids("scheda-") if i.startswith("scheda-t")])
    time.sleep(1)   # l'avviso di questa nascita, sopra quelli di prima
    b.clic("toast")
    b.aspetta(lambda: len([i for i in b.ids("scheda-") if i.startswith("scheda-t")]) == schede + 1, "la scheda aperta dal clic sull'avviso")
    b.scatto("clic-avviso-apre")

    schede = len([i for i in b.ids("scheda-") if i.startswith("scheda-t")])
    compito_nuovo(b, "%s: apri la scheda" % VINCITORE, "compito-r-progetto-%s" % VINCITORE)
    b.tasto("cmd-enter")
    nata(b, prima + 4, VINCITORE, "apri la scheda")
    b.aspetta(lambda: len([i for i in b.ids("scheda-") if i.startswith("scheda-t")]) == schede + 1, "la scheda aperta da ⌘Invio")
    b.scatto("cmd-invio-apre")

    # "Nasce su" sta sopra il dialogo e ne esce: un clic lì non è un clic fuori, neanche a campo vuoto (#8089). Qui il
    # menu si apre nell'angolo in alto, perché il puntatore vero non c'è
    rallenta(b.c, altra_macchina=1)
    b.aspetta(lambda: len(shared_di(b.c, "arturo.volta.macchine") or []) > 1, "la macchina in più nell'elenco", 60)
    b.tasto("cmd-n")
    b.c_e("compito", "dove-scelta")
    b.clic("dove-scelta")
    b.c_e("scelta-macchina", "macchina-serra")
    dialogo, menu = (b.prova("elements", "--id", x)["elements"][0] for x in ("compito", "scelta-macchina"))
    b.scatto("nasce-su")
    x, y = menu["x"] + 20, menu["y"] + menu["height"] - 3
    if dialogo["x"] <= x <= dialogo["x"] + dialogo["width"] and dialogo["y"] <= y <= dialogo["y"] + dialogo["height"]:
        raise Errore("S1: il selettore della macchina non esce dal dialogo, la prova non prova niente: %s, %s" % (dialogo, menu))
    b.prova("click", str(x), str(y))
    time.sleep(1)
    if not b.visibile("compito") or not b.visibile("scelta-macchina"):
        raise Errore("S1: un clic sul selettore della macchina chiude il dialogo: %s" % b.ids("compito"))
    b.clic("macchina-qui")
    b.non_c_e("scelta-macchina")
    b.c_e("compito")
    clic_fuori(b, "compito")
    b.non_c_e("compito")
    rallenta(b.c)

    ids = {n["id"] for n in b.nascite()[prima:]}
    b.aspetta(lambda: ids <= {e.get("sid") for e in b.registro("nascita") if e.get("esito") == "ok"},
              "gli eventi `nascita` nel registro della finestra", ATTESA_REGISTRO)


def scenario_doppioni(b: Banco) -> None:
    """S2, Cerca doppioni col mouse (#6267): scarta la coppia, la rivede fra le scartate, la rimette, la gira e
    apre l'anteprima dell'unione. Niente viene unito."""
    argv_prova = lambda p, v: ["progetti", "unisci", p, v, "--prova", "--json"]
    b.tasto("cmd-t")
    b.c_e("casa-doppioni", "casa-%s" % PERDENTE, "casa-%s" % VINCITORE)
    b.scatto("progetti")
    b.clic("casa-doppioni")
    b.c_e("doppioni", "dp-%s" % COPPIA)
    b.scatto("coppia-proposta")

    conto = b.scarti()
    b.clic("dp-scarta-%s" % COPPIA)
    b.aspetta(lambda: b.scarti() == conto + 1, "lo scarto in doppioni-scartati.json")
    b.non_c_e("dp-%s" % COPPIA)
    b.c_e("dp-rivedi")
    b.scatto("scartata")

    b.clic("dp-rivedi")
    b.c_e("dp-via-%s" % COPPIA)
    b.scatto("scartate")
    time.sleep(0.8)   # SCARTO_PAUSA_MS di doppioniui.js: dopo uno scarto il pulsante resta sordo mezzo secondo
    b.clic("dp-riprendi-%s" % COPPIA)
    b.aspetta(lambda: b.scarti() == conto + 2, "la coppia rimessa in doppioni-scartati.json")
    b.c_e("dp-%s" % COPPIA)
    b.scatto("rimessa")

    # Volta propone che resti fenice-vecchia, che ha l'handoff più recente: "Al contrario" fa restare fenice.
    prima = len(b.arturo("progetti", "unisci"))
    b.clic("dp-gira-%s" % COPPIA)
    time.sleep(0.4)
    b.scatto("al-contrario")
    b.clic("dp-guarda-%s" % COPPIA)
    b.c_e("unisci")
    b.non_c_e("doppioni")
    b.aspetta(lambda: len(b.arturo("progetti", "unisci")) > prima, "la chiamata dell'anteprima nel registro di Arturo")
    # Prima gli argomenti, poi lo schermo: un'anteprima senza --prova è un'unione vera, e va detta per nome.
    chiamate = b.arturo("progetti", "unisci")[prima:]
    if chiamate != [argv_prova(PERDENTE, VINCITORE)]:
        raise Errore("S2: dopo Al contrario l'anteprima doveva essere %s in %s, Arturo ha ricevuto %s" % (PERDENTE, VINCITORE, chiamate))
    b.c_e("un-vai", "un-r-0")
    b.scatto("anteprima")
    b.tasto("escape")
    b.non_c_e("unisci")
    if b.handoff(PERDENTE) != 2 or b.handoff(VINCITORE) != 1:
        raise Errore("S2: Cerca doppioni ha spostato degli handoff senza il clic su Unisci")


def scenario_unisci(b: Banco) -> None:
    """S3, Unisci a… dal tasto destro (#6214): dal progetto nella colonna il menu apre il dialogo; dalla tessera
    di ⌘T si sceglie il progetto che resta, si guarda l'anteprima e il clic su Unisci unisce nella HOME finta."""
    unioni = lambda: [a for a in b.arturo("progetti", "unisci") if "--prova" not in a]
    if unioni():
        raise Errore("S3: un'unione è già partita prima dello scenario")
    # La colonna: il progetto c'è perché S1 ci ha fatto nascere una sessione finta.
    b.c_e("vgh-%s" % VINCITORE, tetto=45)
    b.clic("vgh-%s" % VINCITORE, destro=True)
    b.c_e("menu-progetto", "mp-apri", "mp-contesto", "mp-unisci")
    b.scatto("menu-colonna")
    b.clic("mp-unisci")
    b.c_e("unisci", "un-%s" % PERDENTE)
    b.non_c_e("menu-progetto")
    b.scatto("unisci-dalla-colonna")
    b.tasto("escape")
    b.non_c_e("unisci")

    # La tessera di ⌘T: il menu non ha "Apri il progetto", perché il clic apre già.
    b.tasto("cmd-t")
    b.c_e("casa-%s" % PERDENTE)
    b.clic("casa-%s" % PERDENTE, destro=True)
    b.c_e("menu-progetto", "mp-contesto", "mp-unisci")
    if b.visibile("mp-apri"):
        raise Errore("S3: il menu della tessera mostra anche Apri il progetto")
    b.scatto("menu-tessera")
    b.clic("mp-unisci")
    b.c_e("unisci", "un-%s" % VINCITORE)
    b.scatto("scegli")
    # Il campo del dialogo prende il fuoco entro 300 ms dall'apertura (init di unisci.js): prima, il testo
    # finirebbe nel campo di ricerca delle tessere. Un nome che non esiste svuota l'elenco: il testo è entrato lì.
    time.sleep(0.6)
    b.scrivi("zzz")
    b.non_c_e("un-%s" % VINCITORE)
    b.tasto("backspace", "backspace", "backspace")
    b.scrivi(VINCITORE[:3])
    b.c_e("un-%s" % VINCITORE)
    b.scatto("filtro")
    prove = len(b.arturo("progetti", "unisci"))
    b.clic("un-%s" % VINCITORE)
    b.aspetta(lambda: len(b.arturo("progetti", "unisci")) > prove, "la chiamata dell'anteprima nel registro di Arturo")
    b.c_e("un-vai", "un-r-0")
    if b.arturo("progetti", "unisci")[prove:] != [["progetti", "unisci", PERDENTE, VINCITORE, "--prova", "--json"]] or unioni():
        raise Errore("S3: l'anteprima non è una chiamata con --prova: %s" % b.arturo("progetti", "unisci")[prove:])
    if b.handoff(PERDENTE) != 2:
        raise Errore("S3: l'anteprima ha già spostato gli handoff")
    b.scatto("anteprima")

    avvisi = b.ids("toast").count("toast")
    b.clic("un-vai")
    b.aspetta(lambda: unioni(), "la chiamata dell'unione vera nel registro di Arturo")
    b.aspetta(lambda: b.handoff(PERDENTE) == 0 and b.handoff(VINCITORE) == 3, "i tre handoff nella cartella di %s" % VINCITORE, 60)
    # L'esito, non "Arturo copia tutto…": anche lì c'è Chiudi, ma le righe di cosa è passato tornano solo a unione fatta.
    b.c_e("un-chiudi", "un-r-0", tetto=60)
    if unioni() != [["progetti", "unisci", PERDENTE, VINCITORE, "--json"]]:
        raise Errore("S3: le unioni partite sono %s" % unioni())
    if titoli(b.c, VINCITORE) != ["Chiamare la tipografia", "Lavoro del vincitore", "Mandare le bozze"]:
        raise Errore("S3: dopo l'unione i todo di %s sono %s" % (VINCITORE, titoli(b.c, VINCITORE)))
    time.sleep(2)   # ESITO_VISTO_MS di operazioni.js, con margine
    if b.ids("toast").count("toast") > avvisi:
        raise Errore("S3: l'esito che il dialogo mostra torna anche in un avviso")
    b.scatto("unito")
    b.clic("un-chiudi")
    b.non_c_e("unisci")
    # Il doppione sparisce dalle tessere: la barra rilegge i progetti dopo l'unione.
    b.non_c_e("casa-%s" % PERDENTE, tetto=45)
    b.c_e("casa-%s" % VINCITORE)
    b.scatto("tessere-dopo")


def scenario_riga(b: Banco) -> None:
    """S4, Unisci dalla riga di Cerca doppioni (HZ195): su una coppia nuova il clic su Unisci chiede prima il
    conto ad Arturo (--prova), poi unisce nella HOME finta, senza altre schermate. La riga resta e dice com'è finita."""
    semina_coppia(b.c)
    di_coppia = lambda: [a for a in b.arturo("progetti", "unisci") if a[2:4] == [PERDENTE2, VINCITORE2]]
    if not b.visibile("casa-doppioni"):
        b.tasto("cmd-t")
    # La barra rilegge i progetti ogni mezzo minuto: finché non ha le due tessere rifiuta l'unione ("Non conosco
    # il progetto"), e la riga non lo viene a sapere (visto il 21/11/2026, #6290).
    b.c_e("casa-doppioni", "casa-%s" % PERDENTE2, "casa-%s" % VINCITORE2, tetto=90)
    b.clic("casa-doppioni")
    b.c_e("doppioni", "dp-%s" % COPPIA2, "dp-unisci-%s" % COPPIA2)
    b.scatto("coppia-nuova")
    if di_coppia() or b.handoff(PERDENTE2) != 1 or b.handoff(VINCITORE2) != 1:
        raise Errore("S4: la coppia nuova è stata toccata prima del clic su Unisci: %s" % di_coppia())

    b.clic("dp-unisci-%s" % COPPIA2)
    b.aspetta(lambda: [a for a in di_coppia() if "--prova" not in a], "la chiamata dell'unione vera nel registro di Arturo", 60)
    b.aspetta(lambda: b.handoff(PERDENTE2) == 0 and b.handoff(VINCITORE2) == 2, "i due handoff nella cartella di %s" % VINCITORE2, 60)
    # Prima il conto, poi l'unione, una volta sola ciascuno e in quest'ordine.
    if di_coppia() != [["progetti", "unisci", PERDENTE2, VINCITORE2, "--prova", "--json"], ["progetti", "unisci", PERDENTE2, VINCITORE2, "--json"]]:
        raise Errore("S4: attesi il conto e poi l'unione di %s in %s, Arturo ha ricevuto %s" % (PERDENTE2, VINCITORE2, di_coppia()))
    # La riga resta, coi pulsanti tolti: dice "Uniti". Nessun altro dialogo si è aperto.
    b.non_c_e("dp-unisci-%s" % COPPIA2, tetto=60)
    b.c_e("doppioni", "dp-%s" % COPPIA2)
    if b.visibile("unisci"):
        raise Errore("S4: Unisci dalla riga ha aperto l'anteprima")
    b.scatto("uniti")
    b.tasto("escape")
    b.non_c_e("doppioni")


def scenario_rifiuto(b: Banco) -> None:
    """S5, Unisci su un progetto che la barra non conosce ancora (#6290, #6314): la coppia nuova sta già nel dialogo,
    che legge i progetti da Arturo, ma la barra non l'ha ancora letta. Fino al 21/11 la barra rifiutava ("Non
    conosco il progetto"); ora rilegge i progetti e unisce. Il clic su Unisci fa il conto, poi l'unione, e la riga
    dice "Uniti"."""
    di_coppia = lambda: [a for a in b.arturo("progetti", "unisci") if a[2:4] == [PERDENTE3, VINCITORE3]]
    if not b.visibile("casa-doppioni"):
        b.tasto("cmd-t")
    b.c_e("casa-doppioni")
    # La spia: quando la sua tessera compare, la barra ha appena riletto i progetti.
    semina_progetti(b.c, ((SPIA, "2026-11-18_10-00", "niente.", "la spia del giro", "prova/spia"),))
    b.c_e("casa-%s" % SPIA, tetto=GIRO_BARRA + 30)
    giro = time.time()
    semina_progetti(b.c, ((PERDENTE3, "2026-11-17_10-00", "conto i cervi.", "il censimento, vecchio", REPO_FINTO3),
                          (VINCITORE3, "2026-11-19_10-00", "scrivo il censimento.", "il censimento", REPO_FINTO3)))
    b.clic("casa-doppioni")
    b.c_e("doppioni", "dp-unisci-%s" % COPPIA3)
    if time.time() - giro > GIRO_BARRA - 8:
        raise Errore("S5: il dialogo ci ha messo troppo, la barra può aver già riletto i progetti: la prova non dice niente")
    b.scatto("coppia-sconosciuta")
    b.clic("dp-unisci-%s" % COPPIA3)
    # Il clic arriva prima del giro della barra: senza la rilettura la barra direbbe "Non conosco il progetto".
    if time.time() - giro > GIRO_BARRA:
        raise Errore("S5: il clic è arrivato dopo il giro della barra: la prova non dice niente")
    b.c_e("dp-uniti-%s" % COPPIA3, tetto=60)
    b.scatto("uniti-dopo-rilettura")
    if di_coppia() != [["progetti", "unisci", PERDENTE3, VINCITORE3, "--prova", "--json"], ["progetti", "unisci", PERDENTE3, VINCITORE3, "--json"]]:
        raise Errore("S5: attesi il conto e poi l'unione di %s in %s, Arturo ha ricevuto %s" % (PERDENTE3, VINCITORE3, di_coppia()))
    if b.handoff(PERDENTE3) != 0 or b.handoff(VINCITORE3) != 2:
        raise Errore("S5: dopo l'unione gli handoff non sono nella cartella di %s" % VINCITORE3)
    if b.visibile("unisci"):
        raise Errore("S5: l'unione dalla riga ha aperto l'anteprima")
    b.tasto("escape")
    b.non_c_e("doppioni")


def scenario_ripara(b: Banco) -> None:
    """S6, Unisci che si ripara (#6314): su una coppia con un errore riparabile il clic su Unisci chiede il conto,
    manda lo stesso l'unione alla barra, Arturo la rifiuta prima di scrivere, e nasce in background nel vincitore
    la sessione che ripara, col compito che porta l'errore. Niente viene unito né spostato."""
    semina_rotta(b.c)
    di_coppia = lambda: [a for a in b.arturo("progetti", "unisci") if a[2:4] == [PERDENTE4, VINCITORE4]]
    nate = len(b.nascite())
    if not b.visibile("casa-doppioni"):
        b.tasto("cmd-t")
    # Le tessere non servono: il dialogo legge i progetti da Arturo, e la barra li rilegge prima di unire (S5).
    b.c_e("casa-doppioni")
    b.clic("casa-doppioni")
    b.c_e("doppioni", "dp-%s" % COPPIA4, "dp-unisci-%s" % COPPIA4)
    b.scatto("coppia-rotta")
    b.clic("dp-unisci-%s" % COPPIA4)
    b.aspetta(lambda: len(b.nascite()) > nate, "la nascita della sessione che ripara in nascite.jsonl", 90)
    if di_coppia() != [["progetti", "unisci", PERDENTE4, VINCITORE4, "--prova", "--json"], ["progetti", "unisci", PERDENTE4, VINCITORE4, "--json"]]:
        raise Errore("S6: attesi il conto e poi l'unione di %s in %s, Arturo ha ricevuto %s" % (PERDENTE4, VINCITORE4, di_coppia()))
    n = b.nascite()[-1]
    prompt = str(n.get("prompt"))
    if (len(b.nascite()) != nate + 1 or n.get("progetto") != VINCITORE4 or not prompt.startswith("/inizio %s -- Riparazione automatica di Volta" % VINCITORE4)
            or "collegamento" not in prompt or "arturo progetti unisci %s %s --prova --json" % (PERDENTE4, VINCITORE4) not in prompt):
        raise Errore("S6: la sessione che ripara non è nata nel vincitore col compito giusto: %s" % n)
    b.c_e("dp-ripara-%s" % COPPIA4, tetto=30)
    if b.handoff(VINCITORE4) != 1 or not (Path(b.c["home"]) / ".claude" / "data" / "handoffs" / PERDENTE4).is_symlink():
        raise Errore("S6: un'unione rifiutata ha spostato qualcosa")
    b.scatto("arturo-ripara")
    b.tasto("escape")
    b.non_c_e("doppioni")


# Il permesso di S7: una sessione finta ferma su un permesso che il giudice lascia alla persona. La sonda finta
# la aggiunge all'elenco col campo `sessione` della sua riga in nascite.jsonl (con_le_finte di sonda-finta.py).
PERMESSO_ID = "pvperm7"
PERMESSO_CMD = "rm -rf /tmp/prova-direttore/vecchi && ls /tmp/prova-direttore"


def semina_permesso(c: dict) -> None:
    ora = time.time()
    riga = {"quando": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ora - 600)), "id": PERMESSO_ID,
            "sessionId": "77777777-7777-4777-8777-777777777777", "macchina": "qui", "progetto": VINCITORE,
            "prompt": "Pulire la cartella dei backup vecchi",
            "sessione": {"stato": "aspetta", "aspetta": "Bash", "chi": "claude", "tipo": "background",
                         "carta": {"versione": 1, "quando": ora - 300, "fonte": "permesso", "tipo": "permesso", "esito": "Permesso",
                                   "domanda": "Bash: " + PERMESSO_CMD, "motivo": "cancellazione ricorsiva (F1)", "opzioni": [],
                                   "raccomandazione": "", "prove": [], "link": [], "menu": False}}}
    with open(c["nascite"], "a", encoding="utf-8") as f:
        f.write(json.dumps(riga, ensure_ascii=False) + "\n")


def scenario_direttore(b: Banco) -> None:
    """S7, il Direttore (#6357, step 5 del piano del 22/11/2026): un permesso lasciato alla persona sta fra chi ti
    aspetta; nel Direttore il pannello Da fare elenca i todo di tutti i progetti; scelta, la carta mostra il comando intero e i pulsanti
    Approva, Nega e Apri, senza Nota, Già fatto e Scarta; Esc torna al terminale e il pannello torna a un progetto; un pannello
    nascosto a mano si mostra col Direttore e torna nascosto all'uscita. Nessun tasto
    approva: la sessione è finta e la sonda finta rifiuta ogni gesto."""
    semina_permesso(b.c)
    riga = "coda-rt-qui:%s" % PERMESSO_ID
    b.sgombra()
    comando(b.c, ["do", "arturo.casa-chiudi"])   # S4 finisce sulla schermata Progetti, che nasconde il pannello (#8103)
    b.c_e("todo-titolo")
    rc, out = comando(b.c, ["do", "arturo.coda"])
    if rc != 0:
        raise Errore("S7: il comando arturo.coda non apre il Direttore: %s" % out[-200:])
    b.c_e("coda", riga, tetto=60)
    b.c_e("todo-tutti")
    b.clic(riga)
    b.c_e("coda-comando", "coda-a-o1", "coda-a-o2", "coda-a-apri")
    if any(b.visibile(i) for i in ("coda-a-nota", "coda-a-fatto", "coda-a-scarta")):
        raise Errore("S7: la carta di un permesso ha ancora Nota, Già fatto o Scarta")
    b.scatto("permesso")
    b.tasto("escape")
    b.non_c_e("coda")
    b.c_e("todo-titolo")
    b.non_c_e("todo-tutti")
    b.scatto("terminale")
    # col pannello nascosto a mano il Direttore lo mostra e all'uscita lo rinasconde (pannelloDavanti), anche alla
    # seconda apertura, subito dopo la prima (#7828, #8103)
    for azione, chi in (("layout.hide", None), ("arturo.coda", "todo-tutti")):
        rc, out = comando(b.c, ["do", azione, *([] if chi else ['{"id":"pannello"}'])])
        if rc != 0:
            raise Errore("S7: %s non riesce: %s" % (azione, out[-200:]))
        if chi:
            b.c_e("coda", chi)
        else:
            b.non_c_e("todo-titolo")
    b.scatto("pannello-mostrato")
    b.tasto("escape")
    b.non_c_e("coda", "todo-titolo")
    b.scatto("pannello-nascosto")
    rc, out = comando(b.c, ["do", "layout.show", '{"id":"pannello"}'])
    if rc != 0:
        raise Errore("S7: il pannello Da fare non torna: %s" % out[-200:])
    b.c_e("todo-titolo")


# I progetti di S8 (#6681): due entrano in pavone col lotto, due vanno in Miscellanea con Elimina, gufo cambia
# nome, falco ha la sua cartella nella base dei progetti e Arturo ne rifiuta la rinomina (rinomina.py).
LOTTO_VINCE, LOTTO_ENTRANO = "pavone", ("pavone-uno", "pavone-due")
LOTTO_VIA = ("corvo-uno", "corvo-due")
RINOMINA_DA, RINOMINA_A, RINOMINA_TITOLO = "gufo", "gufo-reale", "gufo reale"
NELLA_BASE = "falco"
MISC = "miscellanea"   # MISCELLANEA di progetti-logica.js


def semina_scelta(c: dict) -> None:
    nomi = (LOTTO_VINCE, *LOTTO_ENTRANO, *LOTTO_VIA, RINOMINA_DA, NELLA_BASE)
    # i tre pavone hanno lo stesso repository: Arturo rifiuta di unire due progetti con repo diversi (13/12/2026)
    repo = lambda n: "prova/%s" % (LOTTO_VINCE if n in LOTTO_ENTRANO else n)
    semina_progetti(c, tuple((n, "2026-11-1%d_10-00" % i, "passo di %s." % n, "la scelta", repo(n)) for i, n in enumerate(nomi)))
    cartella = Path(c["base"]) / NELLA_BASE
    guardia(cartella)
    cartella.mkdir(parents=True, exist_ok=True)


def filtra(b: Banco, testo: str) -> None:
    """Il campo di ricerca delle tessere con `testo`: una tessera sotto il bordo della schermata non è a schermo, e
    `prova elements` non la vede (visto il 26/11/2026 con i progetti di S1-S7 davanti). Se la schermata Progetti
    è chiusa, la riapre: un Esc che svuota la scelta a volte la chiude, e il testo finiva nel terminale (S8 rosso
    su casa-gufo il 26/11/2026, terminale con "corvgufo")."""
    # con una scelta la barra casa-scelta prende il posto di Cerca doppioni (`!n` in casa.js)
    if not b.visibile("casa-doppioni") and not b.visibile("casa-scelta"):
        b.tasto("cmd-t")
        b.c_e("casa-doppioni")
        time.sleep(0.8)   # il campo prende il fuoco dopo il primo disegno di casa.js
    b.tasto("cmd-a", "backspace")
    if testo:
        b.scrivi(testo)


def scegli_col_tasto(b: Banco, chiave: str) -> None:
    """Maiusc+Spazio sulla tessera sotto il cursore: il filtro la porta in cima."""
    filtra(b, chiave)
    b.c_e("casa-%s" % chiave)
    b.tasto("shift-space")
    b.c_e("casa-scelta")


def scenario_scelta(b: Banco) -> None:
    """S8, la selezione nella schermata Progetti (#6681): due progetti entrano in pavone col lotto con soli tasti
    (Maiusc+Spazio, Tab, Invio, #7889), e prima due Invio di fila e Invio su Annulla non uniscono niente; col mouse, il
    cerchio e la barra eliminano due progetti verso Miscellanea; Rinomina cambia
    il nome a gufo; Arturo rifiuta la rinomina di falco, che ha la cartella nella base, e il dialogo lo dice."""
    semina_scelta(b.c)
    vere = lambda verbo: [a for a in b.arturo("progetti", verbo) if "--prova" not in a]
    prima_u, prima_r = len(vere("unisci")), len(vere("rinomina"))
    b.tasto("cmd-t")
    b.c_e("casa-doppioni")   # la radice "casa" non compare fra gli elementi di `prova elements`
    # Il campo prende il fuoco subito dopo il disegno che vede il segno di ⌘T (guarda di casa.js): casa-doppioni c'è già
    # prima, perché S6 ha lasciato la schermata Progetti dietro al terminale.
    time.sleep(0.8)
    filtra(b, LOTTO_VINCE)
    b.c_e(*("casa-%s" % n for n in (LOTTO_VINCE, *LOTTO_ENTRANO)), tetto=GIRO_BARRA + 30)
    b.scatto("progetti")

    # Unisci in lotto con soli tasti (#7889): pavone è scelto per primo, quindi sta in cima ai progetti che restano.
    for k in (LOTTO_VINCE, *LOTTO_ENTRANO):
        scegli_col_tasto(b, k)
    filtra(b, LOTTO_VINCE)

    def apri_lotto() -> None:
        b.tasto("tab")
        b.c_e("acceso-casa-scelta-unisci")
        b.scatto("tre-scelti")
        b.tasto("enter")
        b.c_e("lotto", "lt-%s" % LOTTO_VINCE)
        time.sleep(0.6)   # il campo del dialogo prende il fuoco 300 ms dopo l'apertura

    apri_lotto()
    b.scatto("lotto-scegli")
    b.tasto("enter", "enter")   # il secondo arriva sull'anteprima appena aperta: non preme niente
    b.c_e("acceso-lt-annulla")
    time.sleep(1)
    b.tasto("enter")   # e un Invio dato con calma preme Annulla
    b.non_c_e("lotto")
    if len(vere("unisci")) != prima_u:
        raise Errore("S8: Invio senza Tab ha unito: %s" % vere("unisci")[prima_u:])
    apri_lotto()
    prove = len(b.arturo("progetti", "unisci"))
    b.tasto("enter")
    b.aspetta(lambda: len(b.arturo("progetti", "unisci")) >= prove + 2, "le due anteprime del lotto nel registro di Arturo", 60)
    b.c_e("lt-r-%s" % LOTTO_ENTRANO[0], "lt-r-%s" % LOTTO_ENTRANO[1], "lt-vai")
    if len(vere("unisci")) != prima_u or b.handoff(LOTTO_ENTRANO[0]) != 1:
        raise Errore("S8: l'anteprima del lotto ha già unito qualcosa: %s" % vere("unisci")[prima_u:])
    time.sleep(1)   # il pulsante si accende quando l'ultima anteprima è arrivata al dialogo
    b.scatto("lotto-anteprima")
    b.tasto("tab")
    b.c_e("acceso-lt-vai")
    b.scatto("lotto-unisci-acceso")
    b.tasto("enter")
    b.aspetta(lambda: all(b.handoff(p) == 0 for p in LOTTO_ENTRANO) and b.handoff(LOTTO_VINCE) == 3,
              "i tre handoff nella cartella di %s" % LOTTO_VINCE, 90)
    b.c_e(*("lt-fatto-%s" % p for p in LOTTO_ENTRANO), tetto=60)   # l'esito di ogni riga: Chiudi c'è anche in corso
    attese = [["progetti", "unisci", p, LOTTO_VINCE, "--json"] for p in LOTTO_ENTRANO]
    if vere("unisci")[prima_u:] != attese:
        raise Errore("S8: le unioni del lotto sono %s, attese %s" % (vere("unisci")[prima_u:], attese))
    b.scatto("lotto-unito")
    time.sleep(0.5)
    b.tasto("enter")   # a lotto finito Invio preme Chiudi
    b.non_c_e("lotto")
    b.tasto("escape")   # chiuso il dialogo la tastiera torna al campo (Herdr, #6681): Esc svuota la scelta
    b.non_c_e("casa-scelta")
    filtra(b, LOTTO_VINCE)
    b.non_c_e(*("casa-%s" % p for p in LOTTO_ENTRANO), tetto=45)
    b.c_e("casa-%s" % LOTTO_VINCE)

    # Elimina in lotto: dalla barra il dialogo parte già dall'anteprima verso Miscellanea.
    prima_u = len(vere("unisci"))
    scegli_col_tasto(b, LOTTO_VIA[0])
    filtra(b, LOTTO_VIA[1])
    b.clic("casa-scegli-%s" % LOTTO_VIA[1])
    b.clic("casa-scelta-elimina")
    b.c_e("lotto", *("lt-r-%s" % p for p in LOTTO_VIA), "lt-vai")
    b.aspetta(lambda: sum(1 for a in b.arturo("progetti", "unisci") if a[2:4] in ([p, MISC] for p in LOTTO_VIA) and "--prova" in a) >= 2,
              "le due anteprime di Elimina nel registro di Arturo", 60)
    time.sleep(1)
    b.scatto("elimina-anteprima")
    b.clic("lt-vai")
    b.aspetta(lambda: all(b.handoff(p) == 0 for p in LOTTO_VIA), "gli handoff dei due progetti fuori dalle loro cartelle", 90)
    b.c_e(*("lt-fatto-%s" % p for p in LOTTO_VIA), tetto=60)
    if vere("unisci")[prima_u:] != [["progetti", "unisci", p, MISC, "--json"] for p in LOTTO_VIA]:
        raise Errore("S8: Elimina in lotto ha mandato ad Arturo %s" % vere("unisci")[prima_u:])
    b.scatto("eliminati")
    b.tasto("escape")   # Esc lo prende Herdr e chiude il dialogo senza passare dal mod (src/keys.rs)
    b.non_c_e("lotto")
    b.tasto("escape")
    b.non_c_e("casa-scelta")
    filtra(b, "corvo")
    b.non_c_e(*("casa-%s" % p for p in LOTTO_VIA), tetto=45)

    # Rinomina: prima Controlla (l'anteprima), poi Rinomina; la tessera prende il nome nuovo.
    scegli_col_tasto(b, RINOMINA_DA)
    b.clic("casa-scelta-rinomina")
    b.c_e("rinomina-progetto", "rp-vai")
    time.sleep(0.6)   # il campo prende il fuoco 200 ms dopo l'apertura (init di rinominaui.js)
    b.tasto("cmd-a")
    b.scrivi(RINOMINA_TITOLO)
    b.clic("rp-vai")
    b.c_e("rp-prova", tetto=60)
    if len(vere("rinomina")) != prima_r:
        raise Errore("S8: Controlla ha già rinominato: %s" % vere("rinomina")[prima_r:])
    b.scatto("rinomina-anteprima")
    b.clic("rp-vai")
    b.non_c_e("rinomina-progetto", tetto=60)
    if vere("rinomina")[prima_r:] != [["progetti", "rinomina", RINOMINA_DA, RINOMINA_A]]:
        raise Errore("S8: la rinomina mandata ad Arturo è %s" % vere("rinomina")[prima_r:])
    filtra(b, RINOMINA_DA)
    b.c_e("casa-%s" % RINOMINA_A, tetto=45)
    b.non_c_e("casa-%s" % RINOMINA_DA)
    b.scatto("rinominato")
    b.clic("casa-scelta-annulla")
    b.non_c_e("casa-scelta")

    # falco ha la sua cartella nella base: Arturo rifiuta già l'anteprima, e il dialogo mostra le sue parole.
    scegli_col_tasto(b, NELLA_BASE)
    b.clic("casa-scelta-rinomina")
    b.c_e("rinomina-progetto", "rp-vai")
    time.sleep(0.6)
    b.tasto("cmd-a")
    b.scrivi("falco nero")
    b.clic("rp-vai")
    b.c_e("rp-rifiuto", tetto=60)
    if [a for a in vere("rinomina") if a[2:3] == [NELLA_BASE]] or not (Path(b.c["base"]) / NELLA_BASE).is_dir():
        raise Errore("S8: la rinomina di %s, che ha la cartella nella base, è passata" % NELLA_BASE)
    b.scatto("rifiuto-base")
    # il nome scritto non è salvato: il primo Esc avvisa, il secondo chiude (#8085)
    b.tasto("escape")
    time.sleep(1)
    b.scatto("rinomina-esc")
    if not b.visibile("rinomina-progetto") or not b.visibile("rp-avviso"):
        raise Errore("S8: con un nome scritto il primo Esc chiude Rinomina, o non avvisa: %s" % b.ids("rp-"))
    # una battuta ricomincia il conto, e un clic fuori fa come Esc (#8089)
    b.scrivi(" alto")
    b.non_c_e("rp-avviso")
    clic_fuori(b, "rinomina-progetto")
    b.scatto("rinomina-fuori")
    if not b.visibile("rinomina-progetto") or not b.visibile("rp-avviso"):
        raise Errore("S8: con un nome scritto un clic fuori chiude Rinomina, o non avvisa: %s" % b.ids("rp-"))
    clic_fuori(b, "rinomina-progetto")
    b.non_c_e("rinomina-progetto")
    b.c_e("casa-%s" % NELLA_BASE)
    b.tasto("escape")
    b.non_c_e("casa-scelta")


# Il progetto di S9 (#6686, #6710): nuovo, perché fenice ha già le sessioni di S1 e S7. Le sessioni finte
# stanno in nascite.jsonl col campo `sessione`: qui A e B, R1 e R2 di Torre, E in errore.
# Il nome comincia per "aaa" perché la colonna per progetto è in ordine alfabetico e teneva anche le sessioni vere di
# questo Mac: "gabbiano" finiva sotto il bordo, dove `prova elements` non vede le righe (S9-S11 rossi nel giro intero
# del 13/12/2026, verdi da soli).
GRUPPO = "aaa-gabbiano"
GRUPPO_TITOLO = "Aaa gabbiani in volo"   # lo scrive S9 (#6967); resta primo in ordine alfabetico: S13 cerca lì la sua riga
GRUPPO_ID = {k: "pv%s6710" % k for k in ("A", "B", "R1", "R2", "E", "P")}


def semina_gruppo(c: dict, *chiavi: str) -> None:
    ora = time.time()
    with open(c["nascite"], "a", encoding="utf-8") as f:
        for i, k in enumerate(chiavi):
            ident = GRUPPO_ID[k]
            s = {"stato": "errore", "errore": "finto"} if k == "E" else {"stato": "lavora"}
            if k.startswith("R"):
                s.update(host="torre", macchina="Torre", questa=False)
            if k == "P":
                s["nomeDato"] = "prova-6710"   # una prova avviata da un'altra sessione: non sta nella colonna
            riga = {"quando": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ora + i)), "id": ident,
                    "sessionId": "67100000-0000-4000-8000-%012d" % (i + 10 * len(k)), "macchina": "qui", "progetto": GRUPPO,
                    "prompt": "prova 6710 %s" % k, "sessione": s}
            f.write(json.dumps(riga, ensure_ascii=False) + "\n")


def etichette(c: dict) -> list:
    """L'etichetta arturo.sessione di ogni scheda del core di prova, una per scheda: dice quale sessione aggancia."""
    hc = shutil.which("hc") or str(CASA / ".local" / "bin" / "hc")
    env = {**ambiente(c), "HC_SESSION": c["sessione"]}
    rc, out, _err = esegui([hc, "ls", "--json"], 20, env=env, cwd=RADICE)
    try:
        schede = json.loads(out).get("terminals") or []
    except (ValueError, AttributeError):
        return []
    fuori = []
    for t in schede:
        rc, out, _err = esegui([hc, "get", t.get("address", ""), "--json"], 20, env=env, cwd=RADICE)
        try:
            e = (json.loads(out).get("labels") or {}).get("arturo.sessione")
        except (ValueError, AttributeError):
            e = None
        if e:
            fuori.append(e)
    return fuori


def scenario_gruppo(b: Banco) -> None:
    """S9, il clic sul gruppo di un progetto nella colonna (#6686): aggancia come schede le sessioni vive senza
    scheda, anche quelle di un'altra macchina, e lascia fuori quella in errore; la prima viene davanti, le altre
    restano dietro. Una sessione di prova (P, nome prova-) non ha né riga né scheda. Al secondo giro, con due
    sessioni nuove, un doppio clic rapido aggancia solo le due nuove, una volta ciascuna, e la scheda davanti resta
    quella di prima."""
    q = lambda k: ("torre:" if k.startswith("R") else "qui:") + GRUPPO_ID[k]
    riga = lambda k: "vr-%s" % q(k).replace(":", "-")
    attese = lambda *chiavi: sorted(q(k) for k in chiavi)
    nostre = lambda: sorted(e for e in etichette(b.c) if e.split(":", 1)[-1] in GRUPPO_ID.values())
    # L'intestazione si clicca solo per un progetto che la barra conosce (progettoApribile di sessioni.js): prima
    # la scheda del progetto, poi la sua tessera in ⌘T, che dice che la barra ha riletto i progetti (come in S5).
    semina_progetti(b.c, ((GRUPPO, "2026-11-20_10-00", "conto i gabbiani.", "lo stormo", "prova/%s" % GRUPPO),))
    b.tasto("cmd-t")
    b.c_e("casa-doppioni")
    time.sleep(0.8)   # il campo prende il fuoco dopo il primo disegno di casa.js (S8)
    filtra(b, GRUPPO)
    b.c_e("casa-%s" % GRUPPO, tetto=GIRO_BARRA + 30)
    filtra(b, "")
    b.tasto("escape")
    semina_gruppo(b.c, "A", "R1", "E", "P")
    b.sgombra()
    rc, out = comando(b.c, ["do", "arturo.volta-gruppi-progetto"])
    if rc != 0:
        raise Errore("S9: la colonna non si raggruppa per progetto: %s" % out[-200:])
    b.c_e("vgh-%s" % GRUPPO, riga("A"), riga("R1"), riga("E"), tetto=90)
    if b.visibile(riga("P")):
        raise Errore("S9: la colonna mostra una sessione di prova avviata da un'altra sessione")
    if nostre():
        raise Errore("S9: prima del clic ci sono già schede di %s: %s" % (GRUPPO, nostre()))
    b.scatto("gruppo")
    b.clic("vgh-%s" % GRUPPO)
    b.aspetta(lambda: nostre() == attese("A", "R1"), "le schede di A e R1, una ciascuna", 45)
    time.sleep(2)   # un aggancio in più arriverebbe qui
    if nostre() != attese("A", "R1"):
        raise Errore("S9: dopo il primo clic le schede di %s sono %s, attese %s" % (GRUPPO, nostre(), attese("A", "R1")))
    b.c_e("vacc-%s" % q("A").replace(":", "-"))
    if b.visibile("vacc-%s" % q("R1").replace(":", "-")):
        raise Errore("S9: la scheda davanti è quella di R1, non quella di A: le altre dovevano restare dietro")
    b.scatto("primo-clic")

    semina_gruppo(b.c, "B", "R2")
    b.c_e(riga("B"), riga("R2"), tetto=45)   # la sonda rilegge ogni 10 s
    b.clic("vgh-%s" % GRUPPO)
    b.clic("vgh-%s" % GRUPPO)
    b.aspetta(lambda: nostre() == attese("A", "R1", "B", "R2"), "le schede di A, R1, B e R2, una ciascuna", 45)
    time.sleep(3)
    if nostre() != attese("A", "R1", "B", "R2"):
        raise Errore("S9: dopo il doppio clic le schede di %s sono %s, attese %s" % (GRUPPO, nostre(), attese("A", "R1", "B", "R2")))
    if not b.visibile("vacc-%s" % q("A").replace(":", "-")):
        raise Errore("S9: dopo il secondo giro la scheda davanti non è più quella di A")
    b.scatto("doppio-clic")

    # Il nome del progetto si cambia dal titolo in alto (#6967): tasto destro, Rinomina, Invio. Cambia solo il titolo.
    b.clic("testata-titolo", destro=True)
    b.c_e("menu-progetto", "mp-titolo", "mp-contesto")
    if b.visibile("mp-elimina") or b.visibile("mp-unisci"):
        raise Errore("S9: il menu del titolo in alto ha anche Unisci o Elimina")
    b.scatto("menu-titolo")
    b.clic("mp-titolo")
    b.c_e("rinomina-progetto", "rp-vai")
    time.sleep(0.6)   # il campo prende il fuoco 200 ms dopo l'apertura
    b.tasto("cmd-a")
    b.scrivi(GRUPPO_TITOLO)
    b.scatto("rinomina-titolo")
    b.tasto("enter")
    b.non_c_e("rinomina-progetto", tetto=60)
    if b.arturo("progetti", "titolo", GRUPPO) != [["progetti", "titolo", GRUPPO, GRUPPO_TITOLO]]:
        raise Errore("S9: il titolo mandato ad Arturo è %s" % b.arturo("progetti", "titolo"))
    b.aspetta(lambda: ((shared_di(b.c, "arturo.progetti") or {}).get(GRUPPO) or {}).get("titolo") == GRUPPO_TITOLO, "il titolo nuovo nella barra", 60)
    time.sleep(1)
    b.scatto("titolo-nuovo")


# S10 (#5587): tre sessioni finte che sono agenti di Herdr. agent.next gira solo fra i terminali con uno stato
# 7501 (agent_order di src/window.rs), e la shell che dorme di S1-S9 non ne ha: qui l'aggancio stampa l'OSC.
# L'echo tiene "attach <id>", perché Volta riconosce la scheda di una sessione dal suo argv (agganciata).
AGENTI = ("X", "Y", "Z")
AGENTI_ID = {k: "pv%s5587" % k for k in AGENTI}
# S11 la fa passare a blocked: quando nella corsa compare il file blocca-<id>, l'aggancio stampa il 7501 blocked.
# S12 la riporta a working: quando compare riprendi-<id>, l'aggancio stampa il 7501 working.
OSC_AGENTE = ("printf '\\033]7501;state=working:app=claude-code\\033\\\\'; echo 'sessione finta, attach %s'; "
              "while [ ! -e \"%s\" ]; do sleep 0.3; done; "
              "printf '\\033]7501;state=blocked:app=claude-code\\033\\\\'; "
              "while [ ! -e \"%s\" ]; do sleep 0.3; done; "
              "printf '\\033]7501;state=working:app=claude-code\\033\\\\'; exec sleep 900")


def blocca(c: dict, ident: str) -> Path:
    """Il file che fa passare a blocked la finta `ident` di S10 (OSC_AGENTE)."""
    return Path(c["cartella"]) / ("blocca-%s" % ident)


def riprendi(c: dict, ident: str) -> Path:
    """Il file che riporta a working la finta `ident` di S10, dopo blocca (OSC_AGENTE)."""
    return Path(c["cartella"]) / ("riprendi-%s" % ident)


def semina_agenti(c: dict) -> None:
    """Le tre righe di S10, Z la più vecchia: la colonna mette prima la più vecchia (`nata`, ordineFermo di
    sessioni.js, dal 27/11/2026), quindi ⌘↓ va Z, Y, X. Senza `nata` andrebbe per id, X, Y, Z. Le schede si aprono
    X, Y, Z: l'ordine di Herdr senza setAgentOrder è quello delle schede, il contrario, e così un setAgentOrder che
    manca si vede."""
    ora = time.time()
    with open(c["nascite"], "a", encoding="utf-8") as f:
        for i, k in enumerate(AGENTI):
            ident = AGENTI_ID[k]
            riga = {"quando": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ora - i)), "id": ident,
                    "sessionId": "55870000-0000-4000-8000-%012d" % i, "macchina": "qui", "progetto": GRUPPO,
                    "prompt": "prova 5587 %s" % k,
                    # la risposta tiene l'Anteprima della riga fuori dalla sonda finta, che rifiuterebbe `logs` (S11)
                    "sessione": {"stato": "lavora", "risposta": "risposta finta di %s" % k,
                                 "nata": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(ora - i)),
                                 "attach": ["/bin/sh", "-c", OSC_AGENTE % (ident, blocca(c, ident), riprendi(c, ident))]}}
            f.write(json.dumps(riga, ensure_ascii=False) + "\n")


def togli_gruppo(c: dict, progetto: str) -> None:
    """Toglie dall'elenco finto le sessioni di un progetto già provato. Nel giro intero la colonna passa l'altezza della
    finestra, e `prova click` non arriva a una riga fuori vista (S14, 25/12/2026)."""
    file = Path(c["nascite"])
    if not file.is_file():
        return
    righe = [r for r in file.read_text(encoding="utf-8").splitlines() if r.strip() and json.loads(r).get("progetto") != progetto]
    tmp = file.with_name(file.name + ".nuovo")
    tmp.write_text("".join(r + "\n" for r in righe), encoding="utf-8")
    os.replace(tmp, file)


def davanti(c: dict) -> str | None:
    """L'id della sessione della scheda in primo piano: shared arturo.volta.davanti, che volta.js scrive ogni
    secondo e Herdr salva in shared.json della casa di prova."""
    try:
        v = json.loads((Path(c["casa"]) / "shared.json").read_text(encoding="utf-8")).get("arturo.volta.davanti")
    except (OSError, ValueError, AttributeError):
        return None
    return v.get("id") if isinstance(v, dict) else None


def dopo_il_tasto(b: Banco, tasto: str, prima: str | None) -> str | None:
    """Un tasto, poi la sessione davanti quando smette di cambiare (un aggancio ci mette qualche secondo)."""
    b.tasto(tasto)
    fine, letto, fermo = time.time() + 15, davanti(b.c), time.time()
    while time.time() < fine:
        time.sleep(0.5)
        ora = davanti(b.c)
        if ora != letto:
            letto, fermo = ora, time.time()
        elif ora != prima and time.time() - fermo >= 1.5:
            break
    time.sleep(2.6)   # oltre GIRO_MS di volta.js: il tasto dopo parte dalla scheda davanti, non dall'ultima chiesta
    return letto


def giro_di(b: Banco, tasto: str) -> list:
    """L'ordine in cui `tasto` passa dalle tre sessioni di S10: si preme finché una torna dopo aver visto le altre."""
    nostri, visti, ora = set(AGENTI_ID.values()), [], davanti(b.c)
    for _ in range(25):
        ora = dopo_il_tasto(b, tasto, ora)
        if ora in nostri:
            if ora in visti:
                if len(visti) == len(nostri):
                    return visti
                visti = [ora]   # un giro a metà: riparte da qui
            else:
                visti.append(ora)
    raise Errore("S10: dopo 25 volte %s non ha fatto il giro delle tre sessioni: viste %s" % (tasto, visti))


def stesso_giro(a: list, b: list) -> bool:
    """Due giri uguali a meno del punto di partenza."""
    return len(a) == len(b) and any(a == b[i:] + b[:i] for i in range(len(b)))


def scenario_agenti(b: Banco) -> None:
    """S10, ⌘] e ⌘⇧↑ (agent.next e agent.prev di Herdr, #5587; ⌘⇧↓ dal 13/12/2026 va a chi ti aspetta, #7506)
    girano fra le schede degli agenti nell'ordine di ⌘↓ e ⌘↑ di Volta: volta.js lo manda a Herdr con setAgentOrder. ⌘↓ passa anche dalle sessioni senza agente;
    ⌘] solo dalle tre di S10, una dopo l'altra come ⌘↓."""
    semina_agenti(b.c)
    righe_s10 = ["vr-qui-%s" % i for i in AGENTI_ID.values()]
    b.sgombra()
    b.c_e(*righe_s10, tetto=45)   # la sonda rilegge ogni 10 s
    for k in AGENTI:
        rc, out = comando(b.c, ["do", "arturo.volta-%s" % AGENTI_ID[k]])
        if rc != 0:
            raise Errore("S10: la scheda di %s non si apre: %s" % (k, out[-200:]))
        b.aspetta(lambda: "qui:%s" % AGENTI_ID[k] in etichette(b.c), "la scheda di %s" % k, 30)
    time.sleep(12)   # ordinaAgenti gira col giro dell'elenco, ogni 10 s
    b.scatto("agenti")
    avanti = giro_di(b, "cmd-down")
    attesi = [AGENTI_ID[k] for k in reversed(AGENTI)]
    if not stesso_giro(avanti, attesi):
        raise Errore("S10: ⌘↓ passa dalle tre sessioni in %s, atteso %s: la prova non decide" % (avanti, attesi))
    # Anche ⌘] si legge solo sulle tre di S10: un agente rimasto da uno scenario prima (S7) è un terminale con
    # stato, e Herdr lo gira; l'ordine che conta è quello delle tre fra loro.
    for tasto, giro in (("cmd-]", avanti), ("cmd-shift-up", giro_di(b, "cmd-up"))):
        sequenza = giro_di(b, tasto)
        if not stesso_giro(sequenza, giro):
            raise Errore("S10: %s va %s, ⌘%s va %s" % (tasto, sequenza, "↑" if "up" in tasto else "↓", giro))
        b.scatto(tasto.replace("]", "destra"))


def stato_finto(c: dict, ident: str, stato: str) -> None:
    """Cambia lo stato della finta `ident` nella sua riga di nascite.jsonl: la sonda finta lo legge al giro dopo."""
    file = Path(c["nascite"])
    guardia(file)
    tutte = righe(file)
    for r in tutte:
        if r.get("id") == ident:
            r["sessione"] = {**(r.get("sessione") or {}), "stato": stato}
    tmp = file.with_name(file.name + ".s11")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in tutte), encoding="utf-8")
    os.replace(tmp, file)


def toast(b: Banco) -> int:
    return len([i for i in b.ids("toast") if i == "toast"])


def conta_avvisi(b: Banco, durata: float, primo) -> int:
    """Quanti toast compaiono in `durata` secondi: ogni aumento del numero di "toast" a schermo è un avviso nuovo.
    `primo(b)` gira una volta, appena compare il primo."""
    fine, visti, n = time.time() + durata, 0, 0
    while time.time() < fine:
        ora = toast(b)
        if ora > visti:
            prima, n = n, n + ora - visti
            if prima == 0:
                b.scatto("avviso")
                primo(b)
                ora = toast(b)
        visti = ora
        time.sleep(0.3)
    return n


def scenario_avviso(b: Banco) -> None:
    """S11, F3.3c di #5587: una finta di S10 con la scheda passa a blocked e a "ti aspetta" insieme. Avvisa solo
    Herdr ("needs you", il toast che porta alla sua scheda): Volta tace, perché Herdr la vede come Claude Code. Poi
    "Anteprima" dal tasto destro su una finta con la scheda apre la vista dal vivo di Herdr (terminal.peek)."""
    b.sgombra()
    fronte = davanti(b.c)
    k = next(k for k in AGENTI if AGENTI_ID[k] != fronte)   # Herdr non avvisa per la scheda che guardi
    ident = AGENTI_ID[k]
    if toast(b):
        b.non_c_e("toast", tetto=15)
    portata = []

    def segui(b: Banco) -> None:
        b.clic("toast")   # il toast di Herdr va alla scheda (agent.focus); quello di Volta non ha un'azione
        portata.append(b.aspetta(lambda: davanti(b.c) == ident, "la scheda di %s davanti dopo il clic sull'avviso" % k, 10))

    blocca(b.c, ident).write_text("blocked\n", encoding="utf-8")
    stato_finto(b.c, ident, "aspetta")
    n = conta_avvisi(b, 30, segui)   # la sonda rilegge ogni 10 s: l'avviso di Volta arriverebbe entro 30
    if n != 1:
        raise Errore("S11: %s avvisi per %s, atteso uno solo, quello di Herdr" % (n, k))
    if not portata:
        raise Errore("S11: il clic sull'avviso non porta alla scheda di %s" % k)
    b.scatto("un-avviso")
    altra = next(x for x in AGENTI if x != k)
    b.clic("vr-qui-%s" % AGENTI_ID[altra], destro=True)
    b.c_e("menu-sessione", "ms-logs")
    b.clic("ms-logs")
    b.c_e("keep", "close")
    b.scatto("peek")
    b.clic("close")
    b.non_c_e("keep")


def stato_riga(c: dict, ident: str) -> str | None:
    """Lo stato che la riga di `ident` disegna: shared arturo.volta.stati (statiCorti di sessioni.js), che volta.js
    scrive dallo stesso elenco della colonna, insieme al ridisegno."""
    try:
        v = json.loads((Path(c["casa"]) / "shared.json").read_text(encoding="utf-8")).get("arturo.volta.stati")
    except (OSError, ValueError, AttributeError):
        return None
    s = v.get(f"qui:{ident}") if isinstance(v, dict) else None
    return s.get("stato") if isinstance(s, dict) else None


def giri_sonda(c: dict) -> int:
    """Quante volte la finestra ha chiesto l'elenco alla sonda (sonda.jsonl, verbo volta)."""
    return len([r for r in righe(c["sonda_log"]) if r.get("verbo") == "volta"])


def dopo_un_giro(b: Banco, cosa: str) -> float:
    """Aspetta un giro nuovo della sonda e la sua scrittura di sessioni.json; restituisce l'ora della scrittura."""
    elenco = Path(b.c["casa"]) / "cache" / "volta" / "sessioni.json"
    n = giri_sonda(b.c)
    b.aspetta(lambda: giri_sonda(b.c) > n, "un giro della sonda %s" % cosa, 45)
    dopo = time.time()
    b.aspetta(lambda: elenco.is_file() and elenco.stat().st_mtime >= dopo - 1, "sessioni.json riscritto %s" % cosa, 25)
    time.sleep(1)   # volta.js lo rilegge quando cambia
    return time.time()


DAL_VIVO_S = 8   # guardaAgenti gira ogni OGNI_AGENTI (2 s); la sonda ogni 30 s


def scenario_dal_vivo(b: Banco) -> None:
    """S12, F3.4 di #5587: una finta di S10 con la scheda torna da blocked a working. La sonda la dice ancora "ti
    aspetta" (nascite.jsonl), quindi solo Herdr può far dire "lavora" alla riga: entro DAL_VIVO_S secondi, senza
    un giro della sonda in mezzo. Poi il giro della sonda dopo non la riporta indietro."""
    b.sgombra()
    k = next((k for k in AGENTI if blocca(b.c, AGENTI_ID[k]).exists()), None)
    if k is None:   # S11 non è arrivato a bloccarne una: la blocca S12
        fronte = davanti(b.c)
        k = next(k for k in AGENTI if AGENTI_ID[k] != fronte)
        blocca(b.c, AGENTI_ID[k]).write_text("blocked\n", encoding="utf-8")
        stato_finto(b.c, AGENTI_ID[k], "aspetta")
    ident = AGENTI_ID[k]
    b.aspetta(lambda: stato_riga(b.c, ident) == "aspetta", "la riga di %s su \"aspetta\"" % k, 45)
    dopo_un_giro(b, "prima del passaggio")
    n, via = giri_sonda(b.c), time.time()
    riprendi(b.c, ident).write_text("working\n", encoding="utf-8")
    fine = via + DAL_VIVO_S
    while stato_riga(b.c, ident) != "lavora":
        if time.time() >= fine:
            b.scatto("rosso")
            raise Errore("S12: dopo %s s la riga di %s dice %s, attesa \"lavora\" da Herdr"
                         % (DAL_VIVO_S, k, stato_riga(b.c, ident)))
        time.sleep(0.3)
    preso = time.time() - via
    if giri_sonda(b.c) != n:
        raise Errore("S12: fra il passaggio a working e la riga è passato un giro della sonda: la prova non decide")
    b.scatto("lavora")
    dopo_un_giro(b, "dopo il passaggio")
    if stato_riga(b.c, ident) != "lavora":
        raise Errore("S12: dopo il giro della sonda la riga di %s torna a %s (preso in %.1f s)"
                     % (k, stato_riga(b.c, ident), preso))
    b.scatto("dopo-il-giro")


# La scheda di S13: 41 righe, una più di POSTO_MAX di schedaui.js: l'elenco è quello virtuale, con le caselle.
SCHEDA_ID, SCHEDA_SID = "pvscheda", "13131313-1313-4313-8313-131313131313"
SCHEDA = {"id": "prova", "titolo": "Scheda di prova", "sotto": "Quarantuno righe finte.",
          "colonne": [{"id": "nome", "nome": "Gioco"}, {"id": "gb", "nome": "GB", "tipo": "numero", "somma": True, "unita": "GB", "largo": 52},
                      {"id": "tipo", "nome": "Tipo", "filtro": True, "largo": 72}],
          "azioni": [{"id": "tieni", "nome": "Tieni"}, {"id": "cancella", "nome": "Cancella", "tono": "attenzione"}],
          "righe": [{"nome": "Gioco %02d" % n, "gb": n / 2, "tipo": "setup" if n % 4 else "portable"} for n in range(1, 42)]}
# La riga 5 ha il perché più lungo che volta_scheda.py accetta, e un link: si deve leggere tutto, fino a "fine".
# La riga 2 ha una proposta che nessuno accetta: si vede "Tieni?" e non entra mai nelle scelte.
SCHEDA["righe"][1]["scelta"] = "tieni"
SCHEDA["righe"][4].update(link="https://esempio.it/gioco-05", perche=("Il salvataggio è di marzo e la storia era quasi finita. " * 6)[:295].rstrip() + " fine")
# La sessione finta di S13: mostra la casella vuota di Claude Code e scrive in un file quello che riceve (raw, perché
# una riga del terminale si ferma a 1024 caratteri).
SCHEDA_AGENTE = ("printf '\\033]7501;state=working:app=claude-code\\033\\\\'; echo 'sessione finta, attach %s'; "
                 "printf '" + "─" * 40 + "\\n❯ \\n" + "─" * 40 + "\\n'; stty raw -echo; cat > \"%s\"")


def shared_di(c: dict, chiave: str):
    """Un valore condiviso del mod, da shared.json della casa di prova."""
    try:
        return json.loads((Path(c["casa"]) / "shared.json").read_text(encoding="utf-8")).get(chiave)
    except (OSError, ValueError, AttributeError):
        return None


def scenario_scheda(b: Banco) -> None:
    """S13, le schede nel pannello laterale (21/12/2026): la scheda della sessione davanti si apre da sola al posto di
    Da fare; un filtro, Seleziona tutte e un'azione; poi due righe, col clic e con la casella, e l'altra azione; Manda
    lascia l'evento nel registro. Un clic su una riga ne mostra il perché (29/12/2026, #7987). In mezzo il tutto schermo (24/12/2026, #7805): una nota
    sulla riga e una generale, la selezione che torna nel pannello, e il testo che la sessione riceve. Alla fine la scheda
    si riscrive con una riga in più, e le scelte seguono il nome (29/12/2026, #7987)."""
    ricevuto = Path(b.c["cartella"]) / "scheda-ricevuto.txt"
    togli_gruppo(b.c, GRUPPO)   # se no nel giro intero la sessione nuova è in fondo alla colonna, fuori vista
    ora = time.time()
    with open(b.c["nascite"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ora)), "id": SCHEDA_ID, "sessionId": SCHEDA_SID,
                            "macchina": "qui", "progetto": GRUPPO, "prompt": "prova delle schede",
                            "sessione": {"stato": "lavora", "risposta": "risposta finta",
                                         "attach": ["/bin/sh", "-c", SCHEDA_AGENTE % (SCHEDA_ID, ricevuto)]}}) + "\n")
    # Il pannello è già nascosto quando la finestra si apre: la sua parte non nasce, e la scheda nuova la fa comparire
    # la barra (chiamaScheda). Cambiare layout e tornare dà lo stesso stato senza riaprire la finestra; una parte
    # nascosta dopo essere nata gira ancora, e la prova sarebbe verde anche senza chiamaScheda. S8 finisce sulla schermata
    # Progetti, che nasconde il pannello (#8103): si parte dal terminale.
    comando(b.c, ["do", "arturo.casa-chiudi"])
    b.c_e("todo-titolo")
    rc, out = comando(b.c, ["do", "layout.hide", '{"id":"pannello"}'])
    if rc != 0:
        raise Errore("S13: il pannello non si nasconde: %s" % out[-200:])
    b.non_c_e("todo-titolo")
    for nome in ("main", "arturo"):
        rc, out = comando(b.c, ["do", "layout.switch", json.dumps({"name": nome})])
        if rc != 0:
            raise Errore("S13: il layout %s non si apre: %s" % (nome, out[-200:]))
        time.sleep(3)
    b.non_c_e("todo-titolo")
    cartella = Path(b.c["casa"]) / "cache" / "volta-schede"
    guardia(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    scrivi_json(cartella / ("%s.json" % SCHEDA_SID), {**SCHEDA, "versione": "13131313"})
    b.c_e("vr-qui-%s" % SCHEDA_ID, tetto=45)
    rc, out = comando(b.c, ["do", "arturo.volta-%s" % SCHEDA_ID])
    if rc != 0:
        raise Errore("S13: la sessione non si apre: %s" % out[-200:])
    b.c_e("ling-l-prova", "scheda-tutte", "scheda-manda", tetto=30)
    b.scatto("aperta")
    scelte = lambda: (shared_di(b.c, "arturo.scheda.segnate") or {}).get("%s|prova@13131313" % SCHEDA_SID) or {}
    di = lambda azione: sorted(int(n) for n, a in scelte().items() if a == azione)
    b.clic("scheda-f-tipo-1")   # portable: una riga ogni quattro
    b.clic("scheda-tutte")
    b.clic("scheda-a-tieni")
    b.aspetta(lambda: di("tieni") == list(range(4, 41, 4)), "Tieni sulle dieci righe filtrate, vedo %s" % di("tieni"))
    b.clic("scheda-f-tipo-1")
    # le righe di un elenco virtuale non hanno un id per la prova: si cliccano con le coordinate
    # e a finestra ingrandita: la casella è più larga dei pixel del layout
    for _ in range(3):
        comando(b.c, ["do", "app.zoom_in"])
    time.sleep(2)
    e = b.prova("elements", "--id", "scheda-elenco")["elements"][0]
    zoom = e["width"] / 558
    if zoom < 1.2:
        raise Errore("S13: lo zoom non cambia (%.2f): la prova della casella non vale" % zoom)
    riga = lambda n, x: b.prova("click", str(e["x"] + x * zoom), str(e["y"] + (4 + 30 * (n - 0.5)) * zoom))
    riga(1, 120)
    riga(3, 34)
    b.clic("scheda-a-cancella")
    b.aspetta(lambda: di("cancella") == [1, 3], "Cancella sulle righe 1 e 3")
    b.scatto("scelte")
    note = lambda: (shared_di(b.c, "arturo.scheda.note") or {}).get("%s|prova@13131313" % SCHEDA_SID) or {}
    if b.visibile("scheda-perche"):
        raise Errore("S13: con due righe selezionate c'è il perché di una")
    # senza ingrandimento: a finestra ingrandita, col perché più lungo, la riga 5 sta sotto il bordo dell'elenco
    comando(b.c, ["do", "app.zoom_reset"])
    time.sleep(2)
    elenco = lambda: b.prova("elements", "--id", "scheda-elenco")["elements"][0]
    e, zoom = elenco(), 1
    due = elenco()["height"]
    riga(5, 120)
    b.c_e("scheda-perche", "scheda-link")
    if abs(elenco()["height"] - due) > 1:
        raise Errore("S13: col perché l'elenco passa da %s a %s, e la riga cliccata può sparire" % (due, elenco()["height"]))
    posto, testo = (b.prova("elements", "--id", "scheda-" + x)["elements"][0] for x in ("posto", "perche"))
    if testo["y"] + testo["height"] > posto["y"] + posto["height"] + 1:
        raise Errore("S13: il perché più lungo non sta nel suo posto: %s in %s" % (testo, posto))
    # il link non si clicca: aprirebbe il browser vero della persona (lo prova HZ726)
    b.scatto("perche")
    for _ in range(3):
        comando(b.c, ["do", "app.zoom_in"])
    time.sleep(2)
    e = elenco()
    zoom = e["width"] / 558
    b.scatto("perche-ingrandito")
    b.clic("scheda-nota")
    b.scrivi("la tengo solo se scende")
    b.aspetta(lambda: note().get("righe") == {"5": "la tengo solo se scende"}, "la nota della riga 5 in shared")
    b.scatto("nota")
    # a tutto schermo la scheda copre la finestra, con la stessa riga scelta e la sua nota
    finestra = max(x["x"] + x["width"] for x in b.prova("elements", "--id", "scheda-elenco")["elements"])
    b.clic("scheda-piena")
    b.c_e("scheda-piena-titolo", "scheda-piena-nota", "scheda-piena-generale", "scheda-piena-laterale")
    time.sleep(0.3)   # 150 ms dopo l'apertura il pannello prende il fuoco (init di SchedaPiena): un clic prima lo perde
    grande = b.prova("elements", "--id", "scheda-piena-elenco")["elements"][0]
    if grande["x"] > 1 or grande["width"] < finestra:
        raise Errore("S13: a tutto schermo la scheda misura %s, la finestra arriva a %s" % (grande, finestra))
    # il clic sul nome sceglie solo quella riga, quello sulla casella la aggiunge: la larghezza è un'altra
    di_piena = lambda n, x: b.prova("click", str(grande["x"] + x * zoom), str(grande["y"] + (4 + 30 * (n - 0.5)) * zoom))
    di_piena(6, 90)
    di_piena(7, 90)
    di_piena(8, 24)
    b.clic("scheda-piena-a-cancella")
    b.aspetta(lambda: di("cancella") == [1, 3, 7, 8], "Cancella sulle righe 7 e 8 a tutto schermo, vedo %s" % di("cancella"))
    b.clic("scheda-piena-a-nessuna")
    di_piena(5, 90)
    b.c_e("scheda-piena-perche", "scheda-piena-link")
    b.clic("scheda-piena-generale")
    b.scrivi("decido entro gennaio")
    b.clic("scheda-piena-f-tipo-1")
    b.scatto("piena")
    prima = b.prova("elements", "--id", "scheda-elenco")["elements"][0]
    b.clic("scheda-piena-laterale")
    b.non_c_e("scheda-piena-titolo")
    b.c_e("ling-l-prova", "scheda-nota")
    dopo = b.prova("elements", "--id", "scheda-elenco")["elements"][0]
    # col filtro del tutto schermo la proposta esce di vista, "Accetta" sparisce e l'elenco si allunga: più alto va bene
    if any(abs(prima[k] - dopo[k]) > 1 for k in ("x", "y", "width")) or dopo["height"] < prima["height"] - 1:
        raise Errore("S13: il pannello non torna com'era: %s, prima %s" % (dopo, prima))
    b.aspetta(lambda: note().get("generale") == "decido entro gennaio", "la nota generale in shared")
    # il filtro messo a tutto schermo vale anche qui: tutte le righe mostrate sono le dieci portable
    time.sleep(1)
    b.clic("scheda-tutte")
    b.scatto("laterale")
    b.clic("scheda-a-tieni")
    b.aspetta(lambda: di("tieni") == list(range(4, 41, 4)), "il filtro del tutto schermo nel pannello, vedo %s" % di("tieni"))
    b.clic("scheda-f-tipo-1")
    # anche Esc riporta di lato
    b.clic("scheda-piena")
    b.c_e("scheda-piena-titolo")
    b.tasto("escape")
    b.non_c_e("scheda-piena-titolo")
    b.clic("scheda-manda")
    b.aspetta(lambda: any(r.get("azione") == "mandata" and r.get("righe") == "12" for r in b.registro("scheda")), "l'evento della scheda mandata", ATTESA_REGISTRO)
    arrivato = lambda: ricevuto.read_text(encoding="utf-8", errors="replace") if ricevuto.exists() else ""
    b.aspetta(lambda: "mostrami l'elenco coi nomi" in arrivato(), "il messaggio intero nella sessione, arriva %r" % arrivato()[-300:], ATTESA_REGISTRO)
    for pezzo in ("Tieni 10", "Cancella 2", 'Nota generale: "decido entro gennaio"', 'riga 5, Gioco 05: "la tengo solo se scende"'):
        if pezzo not in arrivato():
            raise Errore("S13: nel messaggio alla sessione manca %s: %s" % (pezzo, arrivato()))
    b.scatto("mandata")
    # riscritta con una riga in più in cima: le scelte seguono il nome, le note già arrivate non tornano (#7987)
    b.aspetta(lambda: ((shared_di(b.c, "arturo.scheda.lascito") or {}).get("%s|prova" % SCHEDA_SID) or {}).get("note") == [], "le note mandate fuori dal lascito")
    scrivi_json(cartella / ("%s.json" % SCHEDA_SID), {**SCHEDA, "versione": "14141414", "righe": [{"nome": "Gioco nuovo", "gb": 1, "tipo": "setup"}] + SCHEDA["righe"]})
    nuove = lambda: (shared_di(b.c, "arturo.scheda.segnate") or {}).get("%s|prova@14141414" % SCHEDA_SID) or {}
    attese = {**{str(n): "tieni" for n in range(5, 42, 4)}, "2": "cancella", "4": "cancella"}
    b.aspetta(lambda: nuove() == attese, "le scelte sulla scheda riscritta, vedo %s" % nuove())
    b.c_e("ling-l-prova")
    time.sleep(1)
    b.scatto("riscritta")
    b.clic("ling-fare")
    b.c_e("ling-l-prova", "todo-titolo")
    b.non_c_e("scheda-manda")
    b.scatto("dafare")
    comando(b.c, ["do", "app.zoom_reset"])


def scenario_piano(b: Banco) -> None:
    """S14, più todo scelti in Da fare (24/12/2026): un clic sulla riga o sulla casella la sceglie, il piede compare
    solo con una scelta, "Segna come fatti" chiude i todo scelti, e "Lavoraci" fa nascere una sessione con /goal e i numeri."""
    for titolo in ("Scegliere la carta per la copertina del numero di primavera", "Chiedere il preventivo", "Rileggere le bozze", "Pagare la tipografia", "Spedire le copie"):
        rc, _out, err = arturo_finto(b.c, "todo", "aggiungi", titolo, "--progetto", VINCITORE, "--quando", "oggi")
        if rc != 0:
            raise Errore("S14: il todo non si aggiunge: %s" % err[-200:])
    togli_gruppo(b.c, GRUPPO)
    prima = len(b.nascite())
    compito_nuovo(b, "%s: leggi intanto" % VINCITORE, "compito-r-progetto-%s" % VINCITORE)
    b.tasto("cmd-enter")
    altra = nata(b, prima + 1, VINCITORE, "leggi intanto")["id"]
    b.aspetta(lambda: davanti(b.c) == altra, "la scheda di prima davanti", 45)
    compito_nuovo(b, "%s: apri il pannello" % VINCITORE, "compito-r-progetto-%s" % VINCITORE)
    b.tasto("cmd-enter")
    nata(b, prima + 2, VINCITORE, "apri il pannello")
    b.c_e("todo-titolo", "partenza", tetto=GIRO_BARRA + 30)
    b.aspetta(lambda: len(todo_in_vista(b)) >= 2, "due righe di todo oltre alla carta in cima", GIRO_BARRA + 30)
    b.non_c_e("scelta-piede")
    b.scatto("senza-scelta")
    # la casella sceglie e non segna fatto; i todo si chiudono solo da "Segna come fatti" (29/12/2026)
    via = todo_in_vista(b)[-2:]
    for r in via:
        b.clic("c-%s" % r)
        b.c_e("tb-%s" % r)
    b.scatto("dalla-casella")
    segnati = lambda: [v[2] for v in b.arturo("todo", "fatto")]
    if set(segnati()) & set(via):
        raise Errore("S14: la casella ha segnato fatto un todo: %s" % segnati())
    b.clic("scelta-fatti")
    b.aspetta(lambda: not set(via) & set(todo_in_vista(b)), "i due todo segnati fatti fuori dall'elenco", GIRO_BARRA + 30)
    b.non_c_e("scelta-piede")
    if not set(via) <= set(segnati()):
        raise Errore("S14: Segna come fatti ha scritto solo %s, attesi %s" % (segnati(), via))
    b.c_e("todo-chiusi", tetto=8)
    b.non_c_e("toast")   # coprirebbe i pulsanti in basso
    b.scatto("segnati-fatti")
    righe = todo_in_vista(b)[:2]
    for r in righe:
        b.clic("tt-%s" % r)
    b.c_e("scelta-piede", *["tb-%s" % r for r in righe])
    b.scatto("due-scelti")
    b.clic("partenza-todo")
    b.scatto("anche-la-carta")
    b.clic("tt-%s" % righe[1])
    b.non_c_e("tb-%s" % righe[1])
    quante = len(b.nascite())
    rallenta(b.c, nascita_dura=8)
    b.clic("scelta-piano")
    b.aspetta(lambda: len(b.nascite()) == quante + 1, "la sessione del piano")
    nata_ora = b.nascite()[-1]
    testo = str(nata_ora.get("prompt"))
    if nata_ora.get("progetto") != VINCITORE or not testo.startswith("/goal Piano su 2 todo del progetto %s." % VINCITORE) or "#%s" % righe[0] not in testo:
        raise Errore("S14: la sessione del piano è nata con: %s" % nata_ora)
    # mentre nasce si guarda un'altra scheda: quella del piano resta dietro, e ci porta il clic sull'avviso (#7825)
    b.clic("vr-qui-%s" % altra)
    b.aspetta(lambda: davanti(b.c) == altra, "la scheda di prima davanti mentre il piano nasce", 6)
    b.non_c_e("toast")
    b.aspetta(lambda: toast(b), "l'avviso del piano partito")
    if davanti(b.c) != altra:
        raise Errore("S14: la scheda del piano è venuta davanti a quella che si guardava")
    b.scatto("avviso-del-piano")
    b.tasto("cmd-j")   # col Direttore aperto il clic lo toglie, o la scheda resterebbe coperta
    b.c_e("todo-tutti")
    b.clic("toast")
    b.aspetta(lambda: davanti(b.c) == nata_ora["id"] and not b.visibile("todo-tutti"), "la scheda del piano davanti dopo il clic sull'avviso", 45)
    b.non_c_e("scelta-piede")
    b.scatto("piano-partito")
    b.aspetta(lambda: any(e.get("azione") == "partito" for e in b.registro("piano")), "l'evento del piano", ATTESA_REGISTRO)
    # col Direttore aperto anche il clic nella colonna lo toglie; poi "Vai" riporta alla scheda del piano (#7829)
    b.tasto("cmd-j")
    b.c_e("todo-tutti")
    b.clic("vr-qui-%s" % altra)
    b.aspetta(lambda: davanti(b.c) == altra and not b.visibile("todo-tutti"), "la scheda cliccata nella colonna, senza il Direttore davanti", 20)
    b.scatto("dalla-colonna")
    b.c_e("tt-%s" % righe[0], tetto=30)
    b.clic("tt-%s" % righe[0])
    b.c_e("l-%s" % righe[0], "tl-testo-tl-%s" % righe[0])
    b.scatto("vai")
    # i comandi della riga non coprono la scritta di chi ci lavora (#7833)
    testo, comandi = (b.prova("elements", "--id", i)["elements"][0] for i in ("tl-testo-tl-%s" % righe[0], "tg-%s" % righe[0]))
    if testo["x"] + testo["width"] > comandi["x"]:
        raise Errore("S14: i comandi della riga coprono chi ci lavora: %s, %s" % (testo, comandi))
    b.clic("l-%s" % righe[0])
    b.aspetta(lambda: davanti(b.c) == nata_ora["id"], "la scheda del piano davanti dopo Vai", 20)
    b.scatto("dal-piano")


def rallenta(c: dict, **secondi: float) -> None:
    """Rende lenta la sonda finta: `nascita_dura`, quanto dura una nascita, ed `elenco_dopo`, dopo quanto una sessione
    nata entra nell'elenco. `doppioni_dura` rallenta l'Arturo finto: quanto dura Cerca doppioni. `esempio_dura` rallenta
    il modello finto: quanto dura l'esempio di Nuovo progetto. `altra_macchina=1` mette nell'elenco una macchina in più.
    Senza argomenti torna tutto veloce, e la macchina in più sparisce."""
    file = Path(c["finti"]) / "finti.json"
    d = {k: v for k, v in json.loads(file.read_text(encoding="utf-8")).items() if k not in ("nascita_dura", "elenco_dopo", "doppioni_dura", "esempio_dura", "altra_macchina")}
    tmp = file.with_name("finti.nuovo")
    scrivi_json(tmp, {**d, **secondi})
    os.replace(tmp, file)


def schermo(c: dict, ident: str) -> str:
    """Il testo della scheda che aggancia la sessione finta `ident`, letto dal core di prova."""
    hc = shutil.which("hc") or str(CASA / ".local" / "bin" / "hc")
    env = {**ambiente(c), "HC_SESSION": c["sessione"]}
    _rc, out, _err = esegui([hc, "ls", "--json"], 20, env=env, cwd=RADICE)
    try:
        schede = json.loads(out).get("terminals") or []
    except (ValueError, AttributeError):
        return ""
    testi = (esegui([hc, "read", t.get("address", "")], 20, env=env, cwd=RADICE)[1] for t in schede)
    return next((x for x in testi if "attach %s" % ident in x), "")


def scenario_lavoraci(b: Banco) -> None:
    """S15, Lavoraci pochi secondi dopo la nascita di una sessione (#7817): l'elenco non la porta ancora, il todo arriva
    alla sua scheda e non ne nasce una seconda. Tutte e due vengono davanti anche con la vista Progetti aperta."""
    semina_progetti(b.c, ((LAVORACI, "2026-11-19_12-00", "seguo le tracce.", "le tracce", "prova/lince"),))
    rc, _out, err = arturo_finto(b.c, "todo", "aggiungi", "Contare le tracce", "--progetto", LAVORACI, "--quando", "oggi")
    if rc != 0:
        raise Errore("S15: il todo non si aggiunge: %s" % err[-200:])
    b.tasto("cmd-t")
    b.c_e("casa-%s" % LAVORACI, tetto=GIRO_BARRA + 30)
    # la vista Progetti resta aperta: la sessione di ⌘Invio e quella di Lavoraci devono venire davanti lo stesso (#7822)
    rallenta(b.c, elenco_dopo=60)
    prima = len(b.nascite())
    compito_nuovo(b, "%s: apri il progetto" % LAVORACI, "compito-r-progetto-%s" % LAVORACI)
    b.tasto("cmd-enter")
    ident = nata(b, prima + 1, LAVORACI, "apri il progetto")["id"]
    # il pannello è quello di lince: una scheda sola nello spazio, e un todo solo, nella carta in cima
    b.aspetta(lambda: len([i for i in b.ids("scheda-") if i.startswith("scheda-t")]) == 1 and not todo_in_vista(b) and b.visibile("partenza-lavoraci"),
              "il pannello del progetto appena aperto")
    b.non_c_e("casa-tessere", tetto=5)
    b.scatto("appena-nata")
    b.tasto("cmd-t")
    b.c_e("casa-tessere")
    # Progetti nasconde il pannello: chi lo riapre a mano lo trova com'era, e Progetti non lo richiude (#8103)
    b.non_c_e("partenza-lavoraci")
    b.clic("dafare")
    b.c_e("partenza-lavoraci", "casa-tessere")
    time.sleep(1.5)
    b.clic("partenza-lavoraci")
    b.aspetta(lambda: b.arturo("todo", "inizia"), "il todo in corso")
    b.aspetta(lambda: len(b.nascite()) > prima + 1 or "Lavoriamo sul todo" in schermo(b.c, ident), "il todo nella scheda appena nata", 30)
    b.non_c_e("casa-tessere", tetto=5)
    b.scatto("lavoraci")
    if len(b.nascite()) != prima + 1:
        raise Errore("S15: Lavoraci ha aperto una seconda sessione: %s" % b.nascite()[prima:])
    elenco = json.loads((Path(b.c["casa"]) / "cache" / "volta" / "sessioni.json").read_text(encoding="utf-8"))
    if any(s.get("id") == ident for s in elenco.get("sessioni") or []):
        raise Errore("S15: l'elenco aveva già la sessione nuova, la prova non vale")


def todo_in_vista(b: Banco) -> list:
    """I numeri dei todo che il pannello elenca, senza quello della carta in cima."""
    return [i[3:] for i in b.ids("tt-")]


def scenario_base(b: Banco) -> None:
    """S16, la cartella dei progetti alla prima installazione (#6976): il benvenuto propone quella di arturo.json, un
    percorso sbagliato dice perché, uno buono nasce, finisce in arturo.json e la domanda sparisce."""
    for _ in range(12):   # il benvenuto si vede solo senza spazi aperti: nel giro intero ci sono quelli di prima
        if b.visibile("benvenuto-base"):
            break
        comando(b.c, ["do", "space.close", '{"confirmed":true}'])
        time.sleep(0.5)
    b.c_e("benvenuto-base", "base-usa")
    b.scatto("proposta")
    conf = lambda: json.loads((Path(b.c["casa"]) / "arturo.json").read_text(encoding="utf-8"))
    prima, scelta = conf(), Path(b.c["cartella"]) / "progetti miei"
    b.clic("base-campo")
    b.tasto("cmd-a")
    b.scrivi("progetti")
    b.tasto("enter")
    b.c_e("base-errore")
    b.scatto("percorso-sbagliato")
    if conf() != prima:
        raise Errore("S16: un percorso sbagliato cambia arturo.json")
    b.tasto("cmd-a")
    b.scrivi(str(scelta))
    b.clic("base-usa")
    b.non_c_e("benvenuto-base")
    b.scatto("scelta")
    if conf() != {**{k: v for k, v in prima.items() if k != "base_da_scegliere"}, "base": str(scelta)} or not scelta.is_dir():
        raise Errore("S16: la scelta non è in arturo.json, o la cartella non c'è: %s" % conf().get("base"))


# S17 e S18: le sessioni finte di un progetto solo loro, coi campi che ogni prova chiede.
def semina_sessioni(c: dict, progetto: str, voci: dict) -> None:
    ora = time.time()
    # al posto di quelle degli scenari prima: nel giro intero la colonna passa l'altezza della finestra (togli_gruppo)
    with open(c["nascite"], "w", encoding="utf-8") as f:
        for i, (ident, (titolo, campi)) in enumerate(voci.items()):
            f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ora + i)), "id": ident, "sessionId": "56260000-0000-4000-8000-%s" % ident.ljust(12, "0"),
                                "macchina": "qui", "progetto": progetto, "prompt": titolo, "sessione": {"stato": "lavora", **campi}}, ensure_ascii=False) + "\n")


def scenario_luogo(b: Banco) -> None:
    """S17, ramo e cartella (#7115): il menu di una sessione li dice; in alto compaiono solo se un'altra sessione viva del
    progetto lavora altrove."""
    luogo = lambda ramo, dove="/lavoro/tinte": {"lavoraIn": dove, "ramo": ramo}
    semina_sessioni(b.c, "tinte", {"pvL17115": ("Provo i colori", luogo("colori")), "pvL27115": ("Provo le forme", luogo("colori"))})
    b.c_e("vr-qui-pvL17115", "vr-qui-pvL27115", tetto=45)
    b.clic("vr-qui-pvL17115")
    b.aspetta(lambda: davanti(b.c) == "pvL17115", "la scheda dei colori davanti", 45)
    uguali = shared_di(b.c, "arturo.volta.davanti") or {}
    if uguali.get("luogo") is not None:
        raise Errore("S17: due sessioni sullo stesso ramo e in alto si legge %s" % uguali["luogo"])
    b.scatto("stesso-ramo")
    semina_sessioni(b.c, "tinte", {"pvL17115": ("Provo i colori", luogo("colori")),
                                   "pvL27115": ("Provo le forme", luogo("forme", "/lavoro/tinte/.claude/worktrees/forme-nuove"))})
    b.aspetta(lambda: (shared_di(b.c, "arturo.volta.davanti") or {}).get("luogo") == "ramo colori", "il ramo in alto", 45)
    time.sleep(1)
    b.scatto("ramo-in-alto")
    b.clic("vr-qui-pvL27115", destro=True)
    b.c_e("menu-sessione", "ms-ramo", "ms-cartella")
    b.scatto("menu")
    b.tasto("escape")


def scenario_stato_unico(b: Banco) -> None:
    """S19, uno stato solo (#7862): una sessione ferma con una carta aperta "ti aspetta" nella colonna e in testata, e sotto le
    voci della sua lista il pannello Da fare non dice "Niente da fare qui"."""
    ora = time.time()
    carta = {"versione": 1, "quando": ora - 300, "fonte": "sessione", "tipo": "domanda", "esito": "Copertina pronta", "domanda": "Quale copertina?",
             "motivo": "", "opzioni": [], "raccomandazione": "", "prove": [], "link": [], "menu": False}
    lista = {"quando": ora, "progetto": "smalti", "titolo": "Da dove ripartire", "partenza": None,
             "filoni": [{"nome": "Decidi", "voci": [{"n": 1, "id": None, "testo": "Scegliere la copertina", "marca": "", "sotto": ""}]}]}
    # si aprono mentre lavorano: il clic su una ferma la riprende con un gesto che la sonda finta rifiuta
    semina_sessioni(b.c, "smalti", {"pvU17862": ("Scelgo la copertina", {}), "pvU27862": ("Conto le tinte", {})})
    b.c_e("vr-qui-pvU17862", "vr-qui-pvU27862", tetto=45)
    for ident in ("pvU27862", "pvU17862"):
        b.clic("vr-qui-" + ident)
        b.aspetta(lambda: davanti(b.c) == ident, "la scheda di %s davanti" % ident, 45)
    semina_sessioni(b.c, "smalti", {"pvU17862": ("Scelgo la copertina", {"stato": "ferma", "chi": "claude", "carta": carta, "ripartenza": lista}),
                                    "pvU27862": ("Conto le tinte", {"stato": "ferma", "chi": "claude"})})
    in_alto = lambda inizio: lambda: ((shared_di(b.c, "arturo.volta.davanti") or {}).get("frase") or {}).get("testo", "").startswith(inizio)
    b.aspetta(in_alto("Ti aspetta"), "in alto lo stato della colonna", 45)
    b.c_e("lista-testa", "testata-stato", tetto=GIRO_BARRA + 30)
    time.sleep(1)
    b.scatto("ti-aspetta")
    b.non_c_e("todo-vuoto")
    b.clic("vr-qui-pvU27862")
    b.aspetta(in_alto("Aspetta un comando"), "in alto l'altra sessione, che aspetta un comando", 45)
    b.c_e("todo-vuoto", tetto=20)
    b.scatto("aspetta-un-comando")


def scenario_riaperto(b: Banco) -> None:
    """S20, Cerca doppioni chiuso con Esc mentre Arturo calcola e riaperto subito (#6392): il dialogo nuovo ha la sua
    risposta. La chiamata del primo muore con lui, e il secondo la aspettava per sempre."""
    dura = 8
    chiamate = lambda: len(b.arturo("progetti", "doppioni"))
    b.tasto("cmd-t")
    b.c_e("casa-doppioni")
    prima = chiamate()
    rallenta(b.c, doppioni_dura=dura)
    b.clic("casa-doppioni")
    b.c_e("doppioni")
    b.aspetta(lambda: chiamate() == prima + 1, "la prima domanda ad Arturo")
    b.scatto("cerca")
    b.tasto("escape")
    b.non_c_e("doppioni")
    b.c_e("casa-doppioni")
    b.clic("casa-doppioni")
    b.c_e("doppioni")
    b.scatto("riaperto")
    b.aspetta(lambda: b.ids("dp-"), "la risposta nel dialogo riaperto", dura * 3)
    b.scatto("risposta")
    b.tasto("escape")
    b.non_c_e("doppioni")


DESCRIVE = "Una tabella Notion con titolo, cliente e scadenza"
FONTE_FINTA = "comando = /usr/bin/true\nnome = Airtable\n"


def scenario_dove(b: Banco) -> None:
    """S21, Nuovo progetto chiede dove tenere le cose da fare (#6982). La domanda esce finché non ha una risposta: con soli Tab
    e Invio si arriva all'esempio, al sì e alla correzione, e dentro la descrizione Tab ed Esc fanno il loro. Dopo il primo
    Crea resta la riga "I todo vanno in", e con una fonte collegata la riga non si cambia. Se l'Arturo ha bin/collega.py, il
    Crea col database approvato apre anche la sessione che lo collega, una volta sola. Se ha bin/copia.py, sotto "Su questo
    computer" c'è la casella della copia privata su GitHub: accesa, il Crea apre la sessione che la spiega, e niente altro."""
    home = Path(b.c["home"]) / ".claude"
    if not (home / "bin" / "dove_task.py").is_file():
        raise Errore("S21 vuole un Arturo con `arturo progetti dove` (bin/dove_task.py): PROVA_ARTURO=<cartella di Arturo>")
    scelta, fonte = home / "data" / "todo" / "dove.json", home / "arturo" / "fonte-task.local"
    domanda = ("np-dove-computer", "np-dove-database")
    scritte = lambda: [a for a in b.arturo("progetti", "dove") if a[2:3] in (["computer"], ["database"])]
    chieste = lambda: righe(Path(b.c["finti"]) / "claude.jsonl")
    scheda = lambda slug: (home / "data" / "memory" / "progetti" / ("progetto-%s.md" % slug)).is_file()
    collega = (home / "bin" / "collega.py").is_file()   # un Arturo di prima: il dialogo resta com'era
    copia = (home / "bin" / "copia.py").is_file()
    casella = ("np-copia",) if copia else ()
    nate = lambda: righe(b.c["nascite"])
    prima = len(nate())
    eventi, esempi = len(b.registro("nuovo progetto")), len(chieste())

    def apri(*attesi: str) -> None:
        if not b.visibile("casa-nuovo-progetto"):
            b.tasto("cmd-t")
        b.c_e("casa-nuovo-progetto")
        b.clic("casa-nuovo-progetto")
        b.c_e("nuovo-progetto", *attesi)
        time.sleep(0.6)   # il campo del nome prende la tastiera 200 ms dopo

    def invio() -> None:
        time.sleep(0.5)   # PAUSA_INVIO di comuni.js
        b.tasto("enter")

    # con soli Tab e Invio: nome, riga, le due scelte, la descrizione su due righe
    apri("np-dove", *domanda, *casella)
    b.scatto("domanda")
    b.scrivi("Faro")
    b.tasto("tab")
    b.scrivi("Il faro del porto")
    b.tasto("tab", "tab")
    if copia:
        invio()   # accende la casella, che col database sparisce e non vale
        time.sleep(0.3)
        b.scatto("casella-dalla-tastiera")
        b.tasto("tab")
    invio()
    b.c_e("np-descrizione", "np-annuncio")
    b.non_c_e("np-copia", tetto=2)
    b.scrivi(DESCRIVE)
    b.tasto("enter")
    b.scrivi("La uso ogni giorno")
    b.scatto("descrizione")
    b.tasto("tab")
    b.c_e("acceso-np-esempio")
    rallenta(b.c, esempio_dura=2)
    invio()
    time.sleep(1)
    b.scatto("prepara-esempio")
    b.c_e("np-todo-0", "np-todo-1", "np-todo-2", "acceso-np-esempio-si")
    b.scatto("esempio")
    rallenta(b.c)
    visto = chieste()[esempi:]
    if len(visto) != 1 or "%s\nLa uso ogni giorno" % DESCRIVE not in visto[0]["testo"]:
        raise Errore("S21: al modello non è arrivata la descrizione su due righe, una volta sola: %s" % visto)
    invio()
    b.c_e("acceso-np-crea")
    b.non_c_e("np-esempio-si")
    b.scatto("esempio-approvato")
    b.tasto("shift-tab")
    b.c_e("acceso-np-correggi")
    invio()
    b.c_e("np-descrizione")
    b.non_c_e("np-todo")
    # Esc dentro la descrizione: il primo avvisa, il secondo chiude, e la scelta non è fatta
    b.tasto("escape")
    b.c_e("np-avviso", "nuovo-progetto")
    b.scatto("esc-avvisa")
    # una battuta ricomincia il conto, e un clic fuori fa come Esc (#8089)
    b.scrivi("!")
    b.non_c_e("np-avviso")
    clic_fuori(b, "nuovo-progetto")
    b.scatto("fuori-avvisa")
    if not b.visibile("nuovo-progetto") or not b.visibile("np-avviso"):
        raise Errore("S21: col testo scritto un clic fuori chiude Nuovo progetto, o non avvisa: %s" % b.ids("np-"))
    clic_fuori(b, "nuovo-progetto")
    b.non_c_e("nuovo-progetto")
    if scritte() or scelta.exists() or scheda("faro"):
        raise Errore("S21: chiuso senza creare, e ad Arturo è arrivato %s" % (scritte() or "un progetto o una scelta"))

    # col mouse, fino a Crea: la domanda c'è ancora, la scelta si salva una volta e prima del progetto. Tutto ingrandito, come
    # nella finestra bassa di un portatile: scorre il mezzo, e i pulsanti restano a schermo
    apri("np-dove", *domanda)
    b.tasto(*["cmd-="] * 5)
    b.scrivi("Faro")
    b.tasto("tab")
    b.scrivi("Il faro del porto")
    if copia:
        b.clic("np-copia")
        b.scatto("casella-finestra-bassa")
    b.clic("np-dove-database")
    b.c_e("np-descrizione")
    time.sleep(0.3)
    b.scrivi(DESCRIVE)
    b.clic("np-esempio")
    b.c_e("np-esempio-si")
    b.scatto("finestra-bassa")
    b.clic("np-esempio-si")
    b.non_c_e("np-esempio-si")
    b.clic("np-crea")
    b.non_c_e("nuovo-progetto")
    b.tasto("cmd-0")
    if collega:
        # la sessione che collega il database nasce qui, con la guida di questo Arturo, e la sua scheda viene davanti
        nata = b.aspetta(lambda: nate()[prima:], "la sessione che collega il database", 45)
        guida = (home / "shared" / "collega-database.md").as_posix()
        if len(nata) != 1 or nata[0]["macchina"] != "qui" or nata[0]["progetto"] or guida not in nata[0]["prompt"] or not Path(guida).is_file():
            raise Errore("S21: attesa una sessione con la guida %s, trovate %s" % (guida, nata))
        b.aspetta(lambda: davanti(b.c) == nata[0]["id"], "davanti la scheda della sessione che collega il database", 45)
        b.non_c_e("casa-tessere", tetto=5)   # le tessere, aperte da prima, la coprirebbero
        time.sleep(1)
    b.scatto("creato")
    try:
        salvata = json.loads(scelta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        salvata = {}
    if [salvata.get(k) for k in ("scelta", "strumento", "descrizione")] != ["database", "Notion", DESCRIVE] or not scheda("faro"):
        raise Errore("S21: dopo Crea la scelta salvata è %s, e la scheda di Faro %s" % (salvata, "c'è" if scheda("faro") else "manca"))
    ordine = [a[1] for a in b.arturo("progetti") if a[1:2] == ["nuovo"] or a in scritte()]
    if ordine != ["dove", "nuovo"]:
        raise Errore("S21: attese la scelta e poi il progetto, trovate %s" % ordine)

    # il secondo progetto: solo la riga
    apri("np-dove", "np-cambia")
    b.non_c_e(*domanda, tetto=2)
    b.scatto("seconda-volta")
    b.scrivi("Molo")
    b.tasto("tab")
    b.scrivi("Il molo nuovo")
    b.tasto("enter")
    b.non_c_e("nuovo-progetto")
    if not scheda("molo") or len(scritte()) != 1:
        raise Errore("S21: il secondo progetto %s, e la scelta è stata scritta %s volte" % ("c'è" if scheda("molo") else "manca", len(scritte())))

    # una fonte già collegata: la riga dice il suo nome, e non si cambia
    time.sleep(3)   # una seconda sessione avrebbe il tempo di nascere
    if len(nate()) - prima != (1 if collega else 0):
        raise Errore("S21: sessioni nate per il database: %s" % nate()[prima:])
    fonte.parent.mkdir(parents=True, exist_ok=True)
    fonte.write_text(FONTE_FINTA, encoding="utf-8")
    try:
        apri("np-dove")
        b.non_c_e("np-cambia", *domanda, tetto=2)
        b.scatto("fonte-collegata")
        b.tasto("escape")
        b.non_c_e("nuovo-progetto")
    finally:
        fonte.unlink()
    if copia:
        # "Su questo computer" con la casella accesa: nasce qui la sessione con la guida di questo Arturo, e da Volta parte solo la lettura
        gia = len(nate())
        apri("np-dove", "np-cambia")
        b.scrivi("Boa")
        b.tasto("tab")
        b.scrivi("La boa gialla")
        b.clic("np-cambia")
        b.c_e(*domanda)
        b.clic("np-dove-computer")
        b.c_e("np-copia")
        b.clic("np-copia")
        b.scatto("casella-accesa")
        b.clic("np-crea")
        b.non_c_e("nuovo-progetto")
        nata = b.aspetta(lambda: nate()[gia:], "la sessione della copia su GitHub", 45)
        guida = (home / "shared" / "copia-github.md").as_posix()
        if len(nata) != 1 or nata[0]["macchina"] != "qui" or nata[0]["progetto"] or guida not in nata[0]["prompt"] or not Path(guida).is_file():
            raise Errore("S21: attesa una sessione con la guida %s, trovate %s" % (guida, nata))
        b.aspetta(lambda: davanti(b.c) == nata[0]["id"], "davanti la scheda della sessione della copia", 45)
        time.sleep(3)
        b.scatto("copia-creata")
        altro = [a for a in b.arturo("copia") if a != ["copia", "--json"]]
        if len(nate()) != gia + 1 or altro or not scheda("boa"):
            raise Errore("S21: dopo la casella della copia, sessioni %s, comandi ad Arturo %s, scheda di Boa %s" % (nate()[gia:], altro, scheda("boa")))
    if len(chieste()) != esempi + 2:
        raise Errore("S21: attesi due esempi chiesti al modello, trovati %s" % (len(chieste()) - esempi))
    uso = b.aspetta(lambda: [(e.get("azione"), e.get("tipo")) for e in b.registro("nuovo progetto")[eventi:]][:2] if len(b.registro("nuovo progetto")) >= eventi + 2 else None,
                    "i due eventi `nuovo progetto` nel registro della finestra", ATTESA_REGISTRO)
    if uso != [("domanda", "database"), ("riga", None)]:
        raise Errore("S21: nel registro i due progetti sono %s" % uso)


# Un `claude attach` finto (S18), come Claude 2.1.358: tutti i client di una sessione disegnano per l'ultima misura
# arrivata, che qui sta in un file.
CLIENTE_FINTO = """const fs = require("fs"), f = process.argv[1], o = process.stdout;
const mia = () => fs.writeFileSync(f, o.getWindowSize().join("x"));
let prima = "";
o.on("resize", mia); mia();
setInterval(() => { const m = fs.readFileSync(f, "utf-8"); if (!m || m === prima) return; prima = m; const [w, h] = m.split("x").map(Number);
  o.write("\\x1b[2J\\x1b[H" + Array.from({ length: h - 1 }, (_, i) => (i % 3 ? "riga " + i + " " : "").padEnd(w, "─")).join("\\r\\n")); }, 100);
"""


def in_primo_piano(pid: int, chiedi=None) -> bool:
    """La finestra di prova è quella davanti su macOS? A schermo bloccato davanti c'è loginwindow."""
    chiedi = chiedi or (lambda: corri(["/bin/sh", "-c", 'lsappinfo info -only pid "$(lsappinfo front)"'], 10)[1])
    return re.findall(r"\bpid\b\D*(\d+)", chiedi()) == [str(pid)]


SENZA_PRIMO_PIANO = ("la finestra di prova non è in primo piano (schermo bloccato, o un'altra app davanti): lì Volta non rimisura una scheda, "
                     "e S18 non dice niente. Rilancialo da solo con lo schermo acceso, senza toccare altre finestre")


def scenario_misura(b: Banco) -> None:
    """S18, una sessione aperta in due schede di misura diversa (#5626): mentre l'altra resta agganciata, la scheda che
    torna davanti ridà la sua misura."""
    node = shutil.which("node") or "/opt/homebrew/bin/node"
    script, misura = Path(b.c["finti"]) / "cliente.js", Path(b.c["cartella"]) / "misura.txt"
    script.write_text(CLIENTE_FINTO, encoding="utf-8")
    ident = "pvM15626"
    argv = ["/bin/bash", "-c", "exec -a 'claude attach %s' '%s' -e \"$(cat '%s')\" '%s'" % (ident, node, script, misura)]
    semina_sessioni(b.c, "misure", {ident: ("Leggo le bozze", {"attach": argv}), "pvM25626": ("Conto le pagine", {})})
    b.c_e("vr-qui-%s" % ident, "vr-qui-pvM25626", tetto=45)
    if not in_primo_piano(b.c["pid"]):
        raise Errore("S18: " + SENZA_PRIMO_PIANO)
    b.clic("vr-qui-%s" % ident)
    b.aspetta(lambda: davanti(b.c) == ident and misura.is_file() and misura.read_text(), "la scheda delle bozze davanti", 45)
    time.sleep(2)
    mia = misura.read_text()
    b.scatto("intera")
    import fcntl  # noqa: PLC0415
    import pty  # noqa: PLC0415
    import struct  # noqa: PLC0415
    import termios  # noqa: PLC0415
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 70, 260, 0, 0))
        os.execv(argv[0], argv)
    try:
        b.aspetta(lambda: misura.read_text() == "260x70", "la misura dell'altra scheda")
        time.sleep(1)
        b.scatto("spezzata")
        b.clic("vr-qui-pvM25626")
        b.aspetta(lambda: davanti(b.c) == "pvM25626", "la scheda delle pagine davanti", 45)
        time.sleep(11)   # RIMISURA_OGNI_MS di volta.js
        b.clic("vr-qui-%s" % ident)
        b.aspetta(lambda: davanti(b.c) == ident, "di nuovo la scheda delle bozze davanti", 45)
        try:
            b.aspetta(lambda: misura.read_text() == mia, "la misura della scheda davanti (%s, adesso %s)" % (mia, misura.read_text()), 20)
        except Errore as e:
            if in_primo_piano(b.c["pid"]):
                raise
            raise Errore("S18: %s. %s" % (SENZA_PRIMO_PIANO, e)) from None
        time.sleep(1)
        b.scatto("di-nuovo-intera")
    finally:
        os.close(fd)   # prima del pty: col buffer pieno il processo non finisce di uscire
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)


# S22 (#7946): i progetti dei due reparti finti. Con molo c'è una sessione, soffitta è fermo da mesi.
REPARTI = {"clienti": ("bussola", "corda", "molo"), "attrezzi": ("lente", "martello", "soffitta")}
REPARTI_ID = "pvM7946"


def riavvia(b: Banco, tema: str | None = None) -> None:
    """Chiude la finestra di prova e la riapre sulla stessa casa e sullo stesso core, con un altro tema se c'è `tema`."""
    pid = b.c["pid"]
    comando(b.c, ["do", "app.quit"], 8)
    fine = time.time() + ATTESA_USCITA
    while time.time() < fine and vivo(pid):
        try:
            os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            pass
        time.sleep(0.2)
    termina(pid, 3)
    if tema:
        layout = Path(b.c["casa"]) / "layouts" / "arturo.json"
        scrivi_json(layout, {**json.loads(layout.read_text(encoding="utf-8")), "theme": tema})
    b.c = lancia()


def scenario_reparti(b: Banco) -> None:
    """S22, i reparti nella colonna (#7946): testate, progetti senza sessioni, i vecchi dietro la loro riga; un progetto
    trascinato in un altro reparto e uno spostato nel suo; un reparto creato, riempito e uno rinominato, e l'interruttore
    fra Reparti e Sessioni (#7957); un reparto chiuso, che tiene a vista chi ha una sessione. La finestra si riapre col
    tema chiaro: reparto chiuso, ordine e nomi restano. Il clic su un progetto fermo lo apre con /inizio."""
    progetti = Path(b.c["home"]) / ".claude" / "data" / "progetti"
    guardia(progetti)
    progetti.mkdir(parents=True, exist_ok=True)
    oggi = time.strftime("%Y-%m-%d_00-01")
    semina_progetti(b.c, tuple((n, "2026-01-10_10-00" if n == "soffitta" else oggi, "guardo.", "prova dei reparti", "prova/%s" % n) for v in REPARTI.values() for n in v))
    scrivi_json(progetti / "cartelle.json", {"aree": [{"id": "bottega/clienti", "titolo": "Bottega, clienti"}, {"id": "attrezzi", "titolo": "Attrezzi"}],
                                             "cartelle": {n: {"area": "bottega/clienti" if a == "clienti" else a} for a, v in REPARTI.items() for n in v}})
    with open(b.c["nascite"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "id": REPARTI_ID, "sessionId": "79460000-0000-4000-8000-000000000001", "macchina": "qui",
                            "progetto": "molo", "prompt": "prova 7946", "sessione": {"stato": "lavora"}}) + "\n")
    riavvia(b)   # la barra legge le aree e i progetti all'avvio, poi ogni GIRO_BARRA secondi
    rc, out = comando(b.c, ["do", "arturo.volta-gruppi-progetto"])
    if rc != 0:
        raise Errore("S22: la colonna non si raggruppa per progetto: %s" % out[-200:])
    riga = "vr-qui-%s" % REPARTI_ID
    b.c_e("reph-bottega-clienti", "vgh-molo", riga, "vgh-bussola", "vgh-corda", "reph-attrezzi", "vgh-lente", "vgh-martello", "repa-attrezzi", tetto=90)
    if b.visibile("vgh-soffitta"):
        raise Errore("S22: un progetto fermo da mesi sta fra quelli in vista")
    # il nome di un progetto parte dove parte quello del suo reparto
    da = lambda ident: b.prova("elements", "--id", ident)["elements"][0]["x"]
    if abs(da("vgt-bussola") - da("rept-bottega-clienti")) > 1:
        raise Errore("S22: bussola parte da %s, il suo reparto da %s" % (da("vgt-bussola"), da("rept-bottega-clienti")))
    b.scatto("reparti")
    b.clic("repa-attrezzi")
    b.c_e("vgh-soffitta")
    b.scatto("anche-i-vecchi")
    b.clic("repa-attrezzi")
    b.non_c_e("vgh-soffitta")

    # prima di `prova drag`, che l'app installata può non avere: Esc e il clic fuori non creano il reparto (#8101)
    b.clic("volta-rep-nuovo")
    b.c_e("nome-reparto")
    avvisa_prima(b, "S22", "nome-reparto", "nr-esci", "Cantina")
    if b.visibile("reph-mio-cantina-alto"):
        raise Errore("S22: Esc ha creato il reparto")

    # in ordine dall'alto in basso, come si vedono
    fila = lambda: [e["id"][4:] for e in sorted(b.prova("elements", "--prefix", "vgh-")["elements"], key=lambda e: e["y"]) if e["id"][4:] in sum(REPARTI.values(), ())]
    prima, ordine = len(b.nascite()), progetti / "reparti.json"
    b.prova("drag", "--id", "vgh-corda", "--to", "vg-martello", "--hold")
    b.c_e("repl-martello")
    b.scatto("trascino")
    b.prova("drop")
    b.aspetta(lambda: fila() == ["bussola", "molo", "lente", "corda", "martello"], "corda fra lente e martello")
    b.non_c_e("repl-martello")
    b.prova("drag", "--id", "vgh-martello", "--to", "vg-lente")
    atteso = ["bussola", "molo", "martello", "lente", "corda"]
    b.aspetta(lambda: fila() == atteso, "martello sopra lente")
    b.aspetta(lambda: conta(ordine, "martello") == 1, "l'ordine in reparti.json")
    salvato = json.loads(ordine.read_text(encoding="utf-8"))
    if salvato.get("posto") != {"corda": "attrezzi"} or salvato.get("ordine") != {"attrezzi": ["martello", "lente", "corda", "soffitta"]}:
        raise Errore("S22: reparti.json dice %s" % salvato)
    time.sleep(1)
    if len(b.nascite()) != prima:
        raise Errore("S22: trascinare un progetto lo ha anche aperto")

    # un reparto nuovo nasce vuoto, e un progetto ci si trascina; il nome di un altro si cambia dal tasto destro
    su_disco = lambda: json.loads(ordine.read_text(encoding="utf-8"))
    b.clic("volta-rep-nuovo")
    b.c_e("nome-reparto")
    time.sleep(0.5)   # il dialogo prende il fuoco dopo 300 ms
    b.scrivi("Officina")
    b.scatto("reparto-nuovo")
    b.tasto("enter")
    b.non_c_e("nome-reparto")
    b.c_e("reph-mio-officina", "repv-mio-officina")
    b.scatto("reparto-vuoto")
    b.prova("drag", "--id", "vgh-lente", "--to", "repv-mio-officina")
    b.non_c_e("repv-mio-officina")
    atteso = ["bussola", "molo", "martello", "corda", "lente"]
    b.aspetta(lambda: fila() == atteso, "lente nel reparto Officina")
    b.clic("reph-attrezzi", destro=True)
    b.c_e("menu-reparto", "mr-rinomina", "mr-nuovo")
    if b.visibile("mr-elimina"):
        raise Errore("S22: un reparto di cartelle.json si può eliminare")
    b.scatto("menu")
    b.clic("mr-rinomina")
    b.c_e("nome-reparto")
    time.sleep(0.5)
    b.scrivi("Ferramenta")   # il nome di prima nasce scelto: scrivere lo sostituisce
    b.scatto("rinomina")
    b.tasto("enter")
    b.non_c_e("nome-reparto")
    b.aspetta(lambda: su_disco().get("nomi") == {"attrezzi": "Ferramenta", "mio-officina": "Officina"}, "i nomi in reparti.json")
    if su_disco().get("nuovi") != ["mio-officina"] or su_disco().get("posto") != {"corda": "attrezzi", "lente": "mio-officina"}:
        raise Errore("S22: reparti.json dice %s" % su_disco())
    b.scatto("rinominato")

    # nella vista Sessioni restano solo i progetti con una sessione, senza reparti
    b.clic("volta-vista-sessioni")
    b.non_c_e("reph-attrezzi", "vgh-bussola", "volta-rep-nuovo")
    b.c_e("vgh-molo", riga)
    b.scatto("vista-sessioni")
    b.clic("volta-vista-reparti")
    b.c_e("reph-attrezzi", "vgh-bussola", "volta-rep-nuovo")
    b.clic("reph-bottega-clienti")
    b.non_c_e("vgh-bussola")
    b.c_e("repn-bottega-clienti", "vgh-molo", riga)
    b.scatto("chiuso")
    # il registro si scrive a giri: chiudendo la finestra subito, gli ultimi gesti andrebbero persi
    gesti = lambda *g: b.aspetta(lambda: set(g) <= {r.get("gesto") for r in b.registro("reparti")}, "nel registro i gesti %s" % ", ".join(g), ATTESA_REGISTRO)
    gesti("altri", "sposta", "nuovo", "rinomina", "vista", "chiudi")

    riavvia(b, "arturo-carta")
    b.c_e("repn-bottega-clienti", "vgh-molo", riga, "vgh-corda", "reph-mio-officina", "vgh-lente", tetto=90)
    time.sleep(2)   # la barra rilegge i file: l'ordine deve reggere anche dopo
    if b.visibile("vgh-bussola") or fila() != ["molo", *atteso[2:]]:
        raise Errore("S22: dopo il riavvio la colonna mostra %s, col reparto %s" % (fila(), "aperto" if b.visibile("vgh-bussola") else "chiuso"))
    b.scatto("dopo-il-riavvio")
    b.clic("reph-bottega-clienti")
    b.c_e("vgh-bussola")
    b.scatto("chiaro")
    # il puntatore è rimasto sulla testata: c'è la matita, che apre il dialogo senza chiudere il reparto
    b.c_e("repm-bottega-clienti")
    b.clic("repm-bottega-clienti")
    b.c_e("nome-reparto")
    time.sleep(0.5)
    b.scatto("matita")
    b.tasto("escape")   # il nome è quello di prima: chiude subito
    b.non_c_e("nome-reparto")
    b.c_e("vgh-bussola")
    b.clic("vgh-bussola")
    b.aspetta(lambda: len(b.nascite()) > prima and b.nascite()[-1].get("progetto") == "bussola", "la nascita dal clic su un progetto fermo", 45)
    gesti("apri", "progetto")


LISTE_ID, LISTE_SID = "pvliste", "23232323-2323-4323-8323-232323232323"
LISTE = {"id": "idee", "titolo": "Cinque idee per Fenice",
         "colonne": [{"id": "nome", "nome": "Idea"}],
         "azioni": [{"id": "si", "nome": "Sì"}, {"id": "no", "nome": "No", "tono": "attenzione"}],
         "righe": [{"nome": "Idea numero %d" % n, "perche": "Serve a chi stampa la copertina, e costa un pomeriggio."} for n in range(1, 6)]}


def scenario_liste(b: Banco) -> None:
    """S23, i todo e una lista di Arturo nello stesso pannello (29/12/2026, #7990): un todo aggiunto dal pannello arriva ad
    Arturo e compare nell'elenco, e uno quasi uguale a un altro dice a quale somiglia; poi arriva una scheda di idee, e passando a Da fare e tornando restano la riga aperta,
    la scelta, il commento e il todo scelto. Che il todo è scritto lo dice il pannello, senza un avviso sopra Manda. Manda porta scelta e nota nella sessione."""
    ricevuto = Path(b.c["cartella"]) / "liste-ricevuto.txt"
    togli_gruppo(b.c, GRUPPO)
    with open(b.c["nascite"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "id": LISTE_ID, "sessionId": LISTE_SID,
                            "macchina": "qui", "progetto": VINCITORE, "prompt": "cinque idee",
                            "sessione": {"stato": "lavora", "risposta": "risposta finta",
                                         "attach": ["/bin/sh", "-c", SCHEDA_AGENTE % (LISTE_ID, ricevuto)]}}) + "\n")
    b.c_e("vr-qui-%s" % LISTE_ID, tetto=45)
    b.clic("vr-qui-%s" % LISTE_ID)
    b.aspetta(lambda: davanti(b.c) == LISTE_ID, "la sessione delle idee davanti", 45)
    b.c_e("todo-titolo", "todo-aggiungi", tetto=GIRO_BARRA + 30)
    b.c_e("partenza-todo", tetto=30)   # il pannello segue la sessione un giro dopo: prima, Aggiungi scrive nel progetto di S13
    gia = len(todo_in_vista(b))

    def aggiungi(testo: str) -> None:
        b.clic("todo-aggiungi")
        b.c_e("nuovo")
        time.sleep(0.5)   # il campo prende il fuoco dopo 300 ms
        b.scrivi(testo)
        b.tasto("enter")
    avvisi = toast(b)
    aggiungi("Scegliere la carta della copertina")
    b.non_c_e("nuovo", tetto=30)
    b.c_e("todo-nuovo", tetto=5)
    b.scatto("aggiunto")
    if toast(b) > avvisi:
        raise Errore("S23: l'avviso Aggiunto copre ancora il pannello")
    # un titolo quasi uguale: Arturo lo rifiuta, e la finestrella resta aperta e dice qual è il todo che c'è già
    aggiungi("Scegliere la carta della copertina 2")
    b.c_e("nuovo-gemello", tetto=30)
    b.scatto("quasi-uguale")
    b.tasto("cmd-a")
    b.scrivi("Telefonare in tipografia")
    b.non_c_e("nuovo-gemello")
    b.tasto("enter")
    b.non_c_e("nuovo", tetto=30)
    b.aspetta(lambda: len(todo_in_vista(b)) == gia + 2, "i due todo nuovi nell'elenco", 30)
    messi = [a for a in b.arturo("todo", "aggiungi") if "--" in a]
    if len(messi) != 3 or any(a[a.index("--progetto") + 1] != VINCITORE for a in messi):
        raise Errore("S23: Arturo ha ricevuto %s" % messi)
    b.scatto("todo")
    mio = next(r for r in todo_in_vista(b) if not b.visibile("tb-%s" % r))   # S14 ne lascia uno scelto
    b.clic("tt-%s" % mio)
    b.c_e("tb-%s" % mio)

    cartella = Path(b.c["casa"]) / "cache" / "volta-schede"
    guardia(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    scrivi_json(cartella / ("%s.json" % LISTE_SID), {**LISTE, "versione": "23232323"})
    b.c_e("ling-l-idee", "scheda-manda", tetto=30)
    b.scatto("idee")
    b.clic("scheda-r-2")
    b.c_e("scheda-perche", "scheda-nota")
    b.clic("scheda-nota")
    b.scrivi("solo per la primavera")
    # Progetti nasconde il pannello: il commento appena scritto e non mandato resta (#8103)
    b.tasto("cmd-t")
    b.non_c_e("scheda-nota")
    b.tasto("escape")
    b.c_e("scheda-perche", "scheda-nota")
    b.clic("scheda-a-%s" % LISTE["azioni"][0]["id"])
    b.scatto("commentata")
    b.clic("ling-fare")
    b.c_e("ling-l-idee", "todo-titolo", "tb-%s" % mio)
    b.non_c_e("scheda-manda")
    b.scatto("todo-con-idee")
    b.clic("todo-aggiungi")
    b.c_e("nuovo")
    b.tasto("escape")   # a campo vuoto chiude subito
    b.non_c_e("nuovo")
    b.clic("todo-aggiungi")
    b.c_e("nuovo")
    avvisa_prima(b, "S23", "nuovo", "nuovo-esci", "Comprare la colla")
    if any("colla" in " ".join(a) for a in b.arturo("todo", "aggiungi")):
        raise Errore("S23: Esc ha aggiunto il todo")
    # il nome di una sessione, dal tasto destro (#8101)
    b.clic("vr-qui-%s" % LISTE_ID, destro=True)
    b.c_e("menu-sessione", "ms-rinomina")
    b.clic("ms-rinomina")
    b.c_e("cambio")
    avvisa_prima(b, "S23", "cambio", "cambio-esci", "Cinque idee")
    b.clic("ling-l-idee")
    b.c_e("scheda-manda", "scheda-perche", "scheda-nota")
    b.scatto("idee-di-nuovo")
    b.clic("scheda-manda")
    arrivato = lambda: ricevuto.read_text(encoding="utf-8", errors="replace") if ricevuto.exists() else ""
    b.aspetta(lambda: "solo per la primavera" in arrivato(), "il commento nella sessione, arriva %r" % arrivato()[-300:], ATTESA_REGISTRO)
    if LISTE["righe"][1]["nome"] not in arrivato() or "%s 1" % LISTE["azioni"][0]["nome"] not in arrivato():
        raise Errore("S23: alla sessione è arrivato %s" % arrivato())
    b.scatto("mandate")


# S24 (#7992): due sessioni finte con la lista di /inizio. La prima ha la casella vuota e scrive in un file quello che
# riceve, come in S13; la seconda ha una bozza nella casella, e Volta non ci scrive sopra.
ORA_ID, ORA_PIENA = "pvO17992", "pvO27992"


def scenario_fai_ora(b: Banco) -> None:
    """S24, Fai ora (#7992): un clic sulla riga manda alla sessione quella voce sola, con la sua nota, e il pannello resta
    aperto con le altre scelte; la riga dice Partita anche riaperta, e Invio manda il resto. In una sessione che non può ricevere la riga dice
    perché e il pulsante resta."""
    ricevuto = Path(b.c["cartella"]) / "fai-ora-ricevuto.txt"
    voci = ("Entrare in Fatture in Cloud e scaricare la fattura di ottobre", "Rispondere al preventivo della tipografia", "Archiviare il contratto firmato")
    lista = {"quando": time.time(), "progetto": "tinte", "titolo": "Il giro di oggi", "partenza": None,
             "filoni": [{"nome": "Prepara", "voci": [{"n": i, "id": 4100 + i, "testo": x, "marca": "", "sotto": ""} for i, x in enumerate(voci, 1)]}]}
    agente = SCHEDA_AGENTE % (ORA_ID, ricevuto)
    piena = (SCHEDA_AGENTE % (ORA_PIENA, os.devnull)).replace("❯ ", "❯ una frase lasciata a metà")
    semina_sessioni(b.c, "tinte", {i: (nome, {"risposta": "risposta finta", "ripartenza": lista, "attach": ["/bin/sh", "-c", a]})
                                   for i, nome, a in ((ORA_ID, "Il giro di oggi", agente), (ORA_PIENA, "La casella piena", piena))})
    b.c_e("vr-qui-%s" % ORA_ID, "vr-qui-%s" % ORA_PIENA, tetto=45)

    def apri(ident: str) -> None:
        b.clic("vr-qui-%s" % ident)
        b.aspetta(lambda: davanti(b.c) == ident, "la scheda di %s davanti" % ident, 45)
        b.aspetta(lambda: "attach %s" % ident in schermo(b.c, ident), "la sessione finta nella scheda", 30)
        b.tasto("cmd-shift-s")
        b.c_e("checklist-corpo", "ck-o-1", "ck-o-2", "ck-o-3")

    apri(ORA_ID)
    b.clic("ck-t-2")
    # con una scelta fatta il primo Esc avvisa e basta: lo chiudeva Herdr prima che la lista lo sapesse (#8085)
    b.tasto("escape")
    time.sleep(1)
    b.scatto("esc-avvisa")
    if not b.visibile("checklist-corpo") or not b.visibile("checklist-esci"):
        raise Errore("S24: con una scelta fatta il primo Esc chiude la lista, o non avvisa: %s" % b.ids("c"))
    # un clic fuori dal dialogo fa lo stesso: una spunta ricomincia il conto, il clic avvisa e la lista resta
    b.clic("ck-t-3")
    b.non_c_e("checklist-esci")
    posto = b.prova("elements", "--id", "checklist-corpo")["elements"][0]
    b.prova("click", str(posto["x"] - 60), str(posto["y"] + 60))
    time.sleep(1)
    b.scatto("fuori-avvisa")
    if not b.visibile("checklist-corpo") or not b.visibile("checklist-esci"):
        raise Errore("S24: con una scelta fatta un clic fuori chiude la lista, o non avvisa: %s" % b.ids("c"))
    b.clic("ck-t-3")
    b.clic("ck-n-1")
    time.sleep(1)   # il campo prende il fuoco al giro dopo (apriNota di checklist.js)
    b.scrivi("solo il PDF")
    b.non_c_e("checklist-esci")   # una battuta ricomincia il conto
    b.tasto("escape")      # dal campo della nota vale lo stesso
    b.c_e("checklist-esci", "checklist-corpo")
    b.scatto("prima")
    b.clic("ck-o-1")
    b.c_e("ck-p-1", tetto=30)
    b.c_e("ck-n-1", tetto=5)   # la nota è partita con la voce: il campo si chiude, e Manda non la ripete
    b.scatto("partita")
    if not b.visibile("checklist-corpo") or not b.visibile("ck-o-2") or not b.visibile("ck-o-3") or b.visibile("ck-o-1"):
        raise Errore("S24: dopo Fai ora il pannello si chiude, parte un'altra voce o la prima si può rimandare: %s" % b.ids("ck-"))
    arrivato = ricevuto.read_text(encoding="utf-8", errors="replace") if ricevuto.exists() else ""
    for pezzo in ('Fai ora la voce 1 della lista: "%s" (todo #4101). Nota: solo il PDF.' % voci[0], "a un subagente in background", "dimmi l'esito."):
        if arrivato.count(pezzo) != 1:
            raise Errore("S24: nella sessione %r c'è %s volte: %s" % (pezzo, arrivato.count(pezzo), arrivato))
    b.aspetta(lambda: any(r.get("esito") == "ok" for r in b.registro("fai-ora")), "l'evento fai-ora nel registro", ATTESA_REGISTRO)
    b.tasto("escape")      # la voce 2 è ancora scelta: il primo avvisa, il secondo chiude
    b.c_e("checklist-esci", "checklist-corpo")
    b.tasto("escape")
    b.non_c_e("checklist-corpo")
    b.tasto("cmd-shift-s")
    b.c_e("ck-p-1", "ck-o-2")
    b.scatto("riaperto")
    # un'altra voce, poi Invio: Manda porta la sola scelta rimasta, senza la nota già partita
    b.clic("ck-t-2")
    b.clic("ck-n-3")
    time.sleep(1)
    b.scrivi("nella cartella nuova")
    b.clic("ck-o-3")
    b.c_e("ck-p-3", "ck-n-3", tetto=30)
    b.tasto("enter")
    b.non_c_e("checklist-corpo")
    b.aspetta(lambda: "Lavora su 2." in ricevuto.read_text(encoding="utf-8", errors="replace"), "le altre scelte arrivate con Manda", 30)
    arrivato = ricevuto.read_text(encoding="utf-8", errors="replace")
    if arrivato.count("Fai ora la voce ") != 2 or "Note:" in arrivato:
        raise Errore("S24: Manda ripete una voce già partita: %s" % arrivato)

    apri(ORA_PIENA)
    b.clic("ck-o-1")
    b.c_e("ck-e-1", tetto=30)
    b.scatto("non-arrivata")
    if b.visibile("ck-p-1") or not b.visibile("ck-o-1"):
        raise Errore("S24: una voce non arrivata risulta partita, o non si può riprovare: %s" % b.ids("ck-"))
    b.prova("click", str(posto["x"] - 60), str(posto["y"] + 60))   # senza scelte il clic fuori chiude subito
    b.non_c_e("checklist-corpo")


# S25 (#7990): due liste nella stessa sessione. La seconda è di soli commenti e ha un titolo lungo.
LINGUETTE_ID, LINGUETTE_SID = "pvlingue", "25252525-2525-4525-8525-252525252525"
NOMI = {"id": "nomi", "titolo": "Cinque nomi per la collana", "versione": "25250001", "quando": 1,
        "colonne": [{"id": "nome", "nome": "Nome"}, {"id": "tono", "nome": "Tono"}],
        "azioni": [{"id": "si", "nome": "Sì"}, {"id": "dopo", "nome": "Più avanti"}, {"id": "no", "nome": "No", "tono": "attenzione"}],
        "righe": [{"nome": "Nome numero %d" % n, "tono": "serio" if n % 2 else "leggero", "perche": "Si legge bene sul dorso, e nessun altro editore lo usa."} for n in range(1, 6)]}
TEMI = {"id": "temi", "titolo": "I temi da coprire nel primo anno di uscite", "versione": "25250002", "quando": 2,
        "colonne": [{"id": "nome", "nome": "Tema"}], "righe": [{"nome": "Tema numero %d" % n} for n in range(1, 5)]}


def scenario_linguette(b: Banco) -> None:
    """S25, le linguette del pannello (29/12/2026, #7990): un clic su una riga la apre e un altro la richiude; il commento
    si scrive appena la riga è aperta; una riga della persona si aggiunge, si corregge e si toglie; una seconda lista
    viene davanti e la prima resta com'era, anche dopo aver riaperto la finestra; Manda porta le righe della persona a
    parte; la × di una lista con qualcosa da mandare chiede un secondo clic, e senza liste il pannello torna stretto."""
    ricevuto = Path(b.c["cartella"]) / "linguette-ricevuto.txt"
    togli_gruppo(b.c, GRUPPO)
    with open(b.c["nascite"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "id": LINGUETTE_ID, "sessionId": LINGUETTE_SID,
                            "macchina": "qui", "progetto": GRUPPO, "prompt": "nomi per la collana",
                            "sessione": {"stato": "lavora", "risposta": "risposta finta",
                                         "attach": ["/bin/sh", "-c", SCHEDA_AGENTE % (LINGUETTE_ID, ricevuto)]}}) + "\n")

    def apri() -> None:
        b.c_e("vr-qui-%s" % LINGUETTE_ID, tetto=60)
        b.clic("vr-qui-%s" % LINGUETTE_ID)
        b.aspetta(lambda: davanti(b.c) == LINGUETTE_ID, "la sessione dei nomi davanti", 45)
    apri()
    b.non_c_e("ling-fare")
    cartella = Path(b.c["casa"]) / "cache" / "volta-schede"
    guardia(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    file = cartella / ("%s.json" % LINGUETTE_SID)
    scrivi_json(file, NOMI)
    b.c_e("ling-fare", "ling-l-nomi", "scheda-r-5", "scheda-aggiungi", tetto=30)
    if b.visibile("scheda-tutte") or b.visibile("scheda-c-1"):
        raise Errore("S25: un elenco semplice ha le caselle")
    sua = lambda chiave, d: (shared_di(b.c, "arturo.scheda.%s" % chiave) or {}).get("%s|%s@%s" % (LINGUETTE_SID, d["id"], d["versione"]))
    b.clic("scheda-r-1")
    b.c_e("scheda-perche", "scheda-nota", "scheda-a-si")
    b.clic("scheda-r-1")
    b.non_c_e("scheda-perche")
    b.clic("scheda-r-1")
    b.c_e("scheda-nota")
    time.sleep(0.5)   # il campo prende il fuoco dopo FUOCO_MS
    b.scrivi("piace anche a chi stampa")
    b.aspetta(lambda: (sua("note", NOMI) or {}).get("righe") == {"1": "piace anche a chi stampa"}, "il commento scritto senza cliccare il campo")
    b.clic("scheda-a-si")
    b.aspetta(lambda: sua("segnate", NOMI) == {"1": "si"}, "la scelta della riga 1")
    b.scatto("riga-aperta")
    b.clic("scheda-nota")
    b.tasto("enter")
    b.non_c_e("scheda-perche")
    b.c_e("scheda-cm-1")

    def mia(ident: str, testo: str) -> None:
        b.clic(ident)
        b.c_e("scheda-riga-nuova")
        time.sleep(0.5)
        b.tasto("cmd-a")
        b.scrivi(testo)
        b.tasto("enter")
        b.non_c_e("scheda-riga-nuova")
    mia("scheda-aggiungi", "Un nome mio")
    mia("scheda-aggiungi", "Un nome da togliere")
    b.c_e("scheda-m-0", "scheda-m-1")
    mia("scheda-m-0", "Un nome mio, corretto")
    b.clic("scheda-mx-1")
    b.non_c_e("scheda-m-1")
    if sua("mie", NOMI) != ["Un nome mio, corretto"]:
        raise Errore("S25: le righe della persona sono %s" % sua("mie", NOMI))
    b.scatto("riga-mia")

    scrivi_json(file, {**TEMI, "altre": [NOMI]})
    b.c_e("ling-l-temi", "ling-l-nomi", tetto=30)
    b.non_c_e("scheda-m-0", "scheda-r-5")
    b.clic("scheda-r-2")
    b.c_e("scheda-nota")
    if [i for i in b.ids("scheda-a-") if i]:
        raise Errore("S25: una lista senza azioni ha i pulsanti %s" % b.ids("scheda-a-"))
    time.sleep(0.5)
    b.scrivi("questo per primo")
    b.aspetta(lambda: (sua("note", TEMI) or {}).get("righe") == {"2": "questo per primo"}, "il commento sulla seconda lista")
    b.scatto("due-liste")
    b.clic("ling-l-nomi")
    b.c_e("scheda-m-0", "scheda-cm-1", "scheda-r-5")

    riavvia(b, "arturo-carta")
    apri()
    b.c_e("ling-l-temi", "ling-l-nomi", "scheda-m-0", "scheda-cm-1", tetto=60)
    b.clic("scheda-r-1")
    b.c_e("scheda-perche")
    b.scatto("chiaro")
    b.clic("scheda-manda")
    arrivato = lambda: ricevuto.read_text(encoding="utf-8", errors="replace") if ricevuto.exists() else ""
    b.aspetta(lambda: "piace anche a chi stampa" in arrivato(), "il commento nella sessione, arriva %r" % arrivato()[-300:], ATTESA_REGISTRO)
    if 'Righe che aggiungo io: "Un nome mio, corretto"' not in arrivato() or "Sì 1" not in arrivato():
        raise Errore("S25: alla sessione è arrivato %s" % arrivato())

    b.clic("ling-l-temi")
    b.c_e("scheda-cm-2")
    b.clic("ling-x-temi")
    time.sleep(0.5)
    b.scatto("chiudi-conferma")
    if not b.visibile("ling-l-temi"):
        raise Errore("S25: un clic solo chiude una lista col commento non mandato")
    b.clic("ling-x-temi")
    b.non_c_e("ling-l-temi")
    b.c_e("ling-l-nomi", "todo-titolo")
    # il bordo sinistro dello stesso elemento: la sua larghezza segue il testo, non il pannello
    bordo = lambda: next((e["x"] for e in b.prova("elements", "--id", "todo-titolo")["elements"]), 0)
    aperto = bordo()
    # finché il pannello non sa che è arrivata, la × chiede la conferma: dopo, il lascito non ha più commenti. In
    # arturo.riga.esito c'è ancora l'invio di S13 (29/12/2026, #7990)
    b.aspetta(lambda: ((shared_di(b.c, "arturo.scheda.lascito") or {}).get("%s|nomi" % LINGUETTE_SID) or {}).get("note") == [], "l'esito dell'invio nel pannello", ATTESA_REGISTRO)
    b.clic("ling-x-nomi")
    b.non_c_e("ling-l-nomi", "ling-fare")
    b.aspetta(lambda: bordo() > aperto + 100, "il pannello di nuovo stretto")
    b.scatto("senza-liste")


# S26 (#8062): una lista come quella di /monitor, con voci di altri progetti e una senza todo. L'ultima resta sul bordo
# in basso del pannello: aprendola, la nota deve comparire tutta sopra il piede.
LISTA_ID, LISTA_CASA, LISTA_FUORI = "pvS18062", "vernici", "fornitori-di-stampa"
LISTA_VOCI = ("Mandare il preventivo della tipografia", "Scaricare la fattura di ottobre da Fatture in Cloud e girarla allo studio",
              "Chiedere le prove colore", "Confermare la consegna di gennaio", "Scegliere la carta della copertina",
              "Rispondere sul formato della collana", "Prenotare il corriere per le copie staffetta", "Controllare il conto delle risme",
              "Archiviare il contratto firmato", "Aggiornare il calendario delle uscite")
LISTA_PERCHE = {2: "Lo studio la aspetta da lunedì: senza, il trimestre non si chiude.",
                10: "La data del terzo titolo è cambiata due volte, e nel calendario c'è ancora la prima: chi lo legge prenota la tipografia nel mese sbagliato."}
LISTA_NOTA = "solo il PDF, e chiedi a Marta se manca quella di settembre"
LISTA_GENERALE = "domani lo studio chiude alle 13"
ARRIVO_MAX = 3.0   # Federico, 31/12/2026: "non manda subito". Erano 21 secondi


def scenario_lista_davanti(b: Banco) -> None:
    """S26, la lista della sessione in Da fare (#8062): una voce con la sua nota parte con un clic e arriva entro tre secondi,
    anche dopo un tasto battuto nella scheda; le righe restano dove sono dopo Fai ora, dopo Manda e quando un todo si chiude; Invio nella
    nota la chiude e i tasti della finestra vanno ancora; una riga in fondo si apre tutta sopra il piede. La sola nota generale
    la conferma il piede, e un invio a lista piegata lo dice un avviso (#8067)."""
    ricevuto = Path(b.c["cartella"]) / "lista-ricevuto.txt"
    for testo in LISTA_VOCI[:-1]:
        rc, _out, err = arturo_finto(b.c, "todo", "aggiungi", testo, "--progetto", LISTA_FUORI)
        if rc != 0:
            raise Errore("S26: il todo non si aggiunge: %s" % err[-200:])
    rc, out, _err = arturo_finto(b.c, "todo", "lista", "--progetto", LISTA_FUORI, "--json")
    todi = {x["titolo"]: x["id"] for g in json.loads(out).get("gruppi") or [] for x in g.get("todo") or []}
    voci = [{"n": n, "id": todi.get(x), "testo": x, "marca": "Scade domani" if n == 3 else "",
             "sotto": LISTA_PERCHE.get(n, "")} for n, x in enumerate(LISTA_VOCI, 1)]
    if sum(v["id"] is None for v in voci) != 1:
        raise Errore("S26: i todo della lista sono %s" % todi)
    lista = {"quando": time.time(), "progetto": LISTA_CASA, "titolo": "Monitor di oggi", "partenza": None,
             "filoni": [{"nome": "Prepara", "voci": voci[:4]}, {"nome": "Rispondi", "voci": voci[4:]}]}
    semina_sessioni(b.c, LISTA_CASA, {LISTA_ID: ("Il monitor di oggi", {"risposta": "risposta finta", "ripartenza": lista,
                                                                       "attach": ["/bin/sh", "-c", SCHEDA_AGENTE % (LISTA_ID, ricevuto)]})})
    b.c_e("vr-qui-%s" % LISTA_ID, tetto=45)
    b.clic("vr-qui-%s" % LISTA_ID)
    b.aspetta(lambda: davanti(b.c) == LISTA_ID, "la scheda di %s davanti" % LISTA_ID, 45)
    b.aspetta(lambda: "attach %s" % LISTA_ID in schermo(b.c, LISTA_ID), "la sessione finta nella scheda", 30)
    b.c_e("lista-testa", "ls-1", "ls-p-1", "lista-piede", tetto=GIRO_BARRA + 30)
    arrivato = lambda: ricevuto.read_text(encoding="utf-8", errors="replace") if ricevuto.exists() else ""
    misura = lambda ident: next(iter(b.prova("elements", "--id", ident).get("elements") or []), None)

    def righe_ferme() -> dict:
        """Dove sta ogni riga: il testo, che c'è sempre, col suo bordo in alto."""
        return {e["id"]: round(e["y"]) for e in b.prova("elements", "--prefix", "ls-t-").get("elements") or []}

    def parte(ident: str, pezzo: str) -> None:
        """Un clic su `ident`: `pezzo` arriva alla sessione entro ARRIVO_MAX."""
        da = time.time()
        b.clic(ident)
        while pezzo not in arrivato():
            if time.time() - da > ARRIVO_MAX:
                b.scatto("rosso")
                raise Errore("S26: dopo %s secondi alla sessione non è arrivato %r: %r" % (ARRIVO_MAX, pezzo, arrivato()[-300:]))
            time.sleep(0.05)
        print("S26: %s arriva in %.1f s" % (ident, time.time() - da), file=sys.stderr)

    avvisi = toast(b)
    # un tasto battuto nella scheda e mai mandato: per il core è una bozza, e l'invio aspettava fino a un minuto
    b.scrivi("k")
    b.aspetta(lambda: "k" in arrivato(), "il tasto nella sessione")
    b.scatto("lista")
    b.clic("ls-n-1")
    b.c_e("lista-manda", "ls-o-1")
    b.scatto("capsula")
    b.clic("ls-n-1")
    b.non_c_e("lista-manda")

    b.clic("ls-t-2")
    b.c_e("ls-c-2", "ls-s-2", "ls-o-2", "ls-ok-2")
    time.sleep(0.5)   # il campo prende il fuoco dopo FUOCO_MS
    b.scrivi(LISTA_NOTA)
    b.scatto("riga-aperta")
    b.tasto("enter")
    b.non_c_e("ls-c-2")
    b.c_e("ls-m-2")
    b.tasto("cmd-n")   # il campo col fuoco è sparito: i tasti della finestra devono andare ancora
    b.c_e("compito")
    b.tasto("escape")
    b.non_c_e("compito")
    b.scatto("nota-chiusa")

    prima = righe_ferme()
    parte("ls-o-2", 'Fai ora la voce 2 della lista: "%s" (todo #%s). Nota: %s.' % (LISTA_VOCI[1], voci[1]["id"], LISTA_NOTA))
    b.c_e("ls-v-2", "ls-m-2", tetto=5)
    b.scatto("partita")
    if righe_ferme() != prima:
        raise Errore("S26: dopo Fai ora le righe si muovono: %s, prima %s" % (righe_ferme(), prima))

    b.clic("ls-n-1")
    b.clic("ls-n-3")
    b.clic("lista-generale")
    b.scrivi("entro stasera, e se una voce aspetta qualcuno scrivimi chi e da quando")
    b.c_e("lista-manda")
    b.scatto("piede-lungo")
    prima = righe_ferme()
    parte("lista-manda", "Lavora su 1 3.")
    b.c_e("ls-v-1", "ls-v-3", tetto=5)
    b.non_c_e("lista-manda")
    b.scatto("mandata")
    if righe_ferme() != prima:
        raise Errore("S26: dopo Manda le righe si muovono: %s, prima %s" % (righe_ferme(), prima))
    if "entro stasera" not in arrivato() or arrivato().count(LISTA_NOTA) != 1:
        raise Errore("S26: alla sessione è arrivato %s" % arrivato())

    # un todo chiuso altrove e uno da qui: le righe restano al loro posto e lo dicono. Il Fatto fa rileggere subito i todo:
    # da solo il pannello li rilegge ogni GIRO_BARRA secondi
    rc, _out, err = arturo_finto(b.c, "todo", "fatto", str(voci[3]["id"]))
    if rc != 0:
        raise Errore("S26: il todo non si chiude: %s" % err[-200:])
    b.clic("ls-n-5")
    b.clic("ls-ok-5")
    b.c_e("ls-st-5", "ls-st-4", tetto=30)
    if toast(b) > avvisi:
        raise Errore("S26: un avviso copre il piede per dire ciò che la riga dice già")
    b.scatto("chiuse")
    if righe_ferme() != prima:
        raise Errore("S26: un todo chiuso muove le righe: %s, prima %s" % (righe_ferme(), prima))

    # l'ultima riga in vista: aperta, i suoi gesti stanno sopra il piede
    piede = misura("lista-piede")["y"]
    ultima = max((e["y"], e["id"]) for e in b.prova("elements", "--prefix", "ls-t-")["elements"] if e["y"] + e["height"] < piede)[1][5:]
    b.clic("ls-t-%s" % ultima)
    b.c_e("ls-c-%s" % ultima, "ls-o-%s" % ultima)
    time.sleep(0.5)
    b.scatto("in-fondo")
    fondo = misura("ls-o-%s" % ultima)
    if fondo["y"] + fondo["height"] > misura("lista-piede")["y"]:
        raise Errore("S26: la nota della riga %s nasce sotto il piede: %s" % (ultima, fondo))
    b.clic("ls-t-%s" % ultima)
    b.non_c_e("ls-c-%s" % ultima)

    # la sola nota generale non ha una riga che dica com'è andata: lo dice il piede (#8067)
    b.clic("lista-generale")
    b.scrivi(LISTA_GENERALE)
    b.c_e("lista-manda")
    b.non_c_e("lista-mandata")
    parte("lista-manda", LISTA_GENERALE)
    b.non_c_e("lista-manda")
    b.c_e("lista-mandata", tetto=5)
    b.scatto("nota-generale")
    if toast(b) > avvisi:
        raise Errore("S26: un avviso ripete ciò che il piede dice già")

    # con la lista piegata l'esito non si legge da nessuna parte: deve uscire l'avviso
    b.clic("ls-n-6")
    b.clic("lista-testa")
    b.non_c_e("ls-t-6")
    b.c_e("lista-manda")
    parte("lista-manda", "Lavora su 6.")
    b.aspetta(lambda: toast(b) > avvisi, "l'avviso di un invio a lista piegata", 5)
    b.scatto("piegata")
    b.clic("lista-testa")
    b.c_e("ls-v-6")


CENTRO = "due-monti"   # il progetto inventato di S27, con un sottoprogetto
# Il dati.py della casa finta: rilegge i todo dall'Arturo della prova e i nomi dalle schede, e riscrive i dati della vista.
DATI_FINTO = '''# finto: i todo veri della casa di prova dentro i progetti inventati
import json, os, re, subprocess, sys, time
from pathlib import Path
cl = Path(__file__).resolve().parents[3]
env = dict(os.environ, HOME=str(cl.parent), ARTURO_TODO=str(cl / "data" / "todo" / "eventi.jsonl"), ARTURO_TELEMETRIA="0", PYTHONDONTWRITEBYTECODE="1")
letti = json.loads(subprocess.run([sys.executable, "-B", str(cl / "bin" / "arturo"), "todo", "lista", "--tutti", "--json"], env=env, cwd=cl.parent, capture_output=True, text=True, check=True).stdout)
time.sleep(1)   # quello vero ne impiega tre: la riga toccata resta spenta intanto
file = cl / "cache" / "centro-dati.json"
d = json.loads(file.read_text(encoding="utf-8"))
if sys.argv[1:2] == ["--nome"]:
    next(p for p in d["progetti"] if p["k"] == sys.argv[2])["nome"] = sys.argv[3]
if sys.argv[1:2] == ["--tappa"]:
    next(p for p in d["progetti"] if p["k"] == sys.argv[2])["avanza"].update(t=int(sys.argv[3]), confermata=True)
if sys.argv[1:2] == ["--tema"]:
    nodi = {p["k"]: p for p in d["progetti"]} | {p["k"] + "/" + q["slug"]: q for p in d["progetti"] for q in p["sotto"]}
    nodi[sys.argv[2]]["tema"] = sys.argv[3]
chi, stato = {"io": "claude"}, {"fermo": "Bloccato", "in corso": "In corso"}
for p in d["progetti"]:
    for q in [p, *p["sotto"]]:
        scheda = cl / "data" / "memory" / "progetti" / ("progetto-%s.md" % q["slug"])
        titolo = re.search(r'^titolo: *"?(.+?)"?$', scheda.read_text(encoding="utf-8"), re.M) if scheda.is_file() else None
        q["nome"] = titolo.group(1) if titolo else q["nome"]
    sotto = lambda t: None if t["progetto"] == p["slug"] else t["progetto"]
    miei = [p["slug"], *(q["slug"] for q in p["sotto"])]
    aperti = [t for g in letti["gruppi"] for t in g["todo"] if t["progetto"] in miei]
    chiusi = [t for t in letti["chiusi_todo"] if t["progetto"] in miei]
    p["todo"] = [[str(t["id"]), t["titolo"], chi.get(t["chi"], t["chi"]), t["scadenza"], stato.get(t["stato"], "Da fare"), t["priorita"].capitalize(), t["quando"].capitalize(), sotto(t)] for t in aperti]
    p["aperti"] = len(aperti)
    for chiave, come in (("chiusi_recenti", "fatto"), ("scartati", "scartato")):
        p[chiave] = [[d["oggi"], str(t["id"]), t["titolo"], sotto(t)] for t in chiusi if t["stato"] == come]
nuovo = file.with_suffix(".tmp")
nuovo.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
nuovo.replace(file)
'''


def semina_centro(c: dict) -> dict:
    """I dati della vista Linee nella casa finta: progetti inventati coi todo scritti da Arturo, uno con un sottoprogetto, e
    due reparti della colonna. Restituisce il numero di ogni todo."""
    cl = Path(c["home"]) / ".claude"
    guardia(cl)
    semina_progetti(c, tuple((n, time.strftime("%Y-%m-%d_00-01"), "guardo.", "prova delle Linee", "prova/%s" % n) for n in (CENTRO, "orto-gufi", "porto-ombra")))
    aree = cl / "data" / "progetti" / "cartelle.json"
    aree.parent.mkdir(parents=True, exist_ok=True)
    d = json.loads(aree.read_text(encoding="utf-8")) if aree.is_file() else {"aree": [], "cartelle": {}}
    d["aree"] += [{"id": "campi", "titolo": "Campi"}, {"id": "mare", "titolo": "Mare"}]
    d["cartelle"].update({CENTRO: {"area": "campi"}, "orto-gufi": {"area": "campi"}, "porto-ombra": {"area": "mare"}})
    scrivi_json(aree, d)
    numeri = {}
    for nome, titolo, progetto, *altro in (("rete", "Comprare la rete", CENTRO, "--chi", "io", "--quando", "più avanti"),
                                           ("meli", "Potare i meli", "orto-gufi", "--scadenza", "2026-12-20"),
                                           ("concime", "Concimare", CENTRO, "--chi", "decidi", "--scadenza", "2027-01-20")):
        rc, out, err = arturo_finto(c, "todo", "aggiungi", titolo, "--progetto", progetto, *altro, "--json", "--forza")   # S28 li semina dopo S27
        if rc != 0:
            raise Errore("il todo %s non si aggiunge: %s" % (titolo, (err or out)[-200:]))
        numeri[nome] = json.loads(out)["id"]
    sett = lambda *fine: [0] * (14 - len(fine)) + list(fine)
    sessione = lambda giorno, filone, sotto=None: [giorno, "10:00", filone, "Lavoro del %s." % giorno, "il passo dopo.", sotto or CENTRO, sotto]
    comune = {"stato": "va", "calcolato": False, "riassunto": "", "scaduti": 0, "sess_sett": sett(1, 1, 1, 1), "ultimo": "2026-12-31", "scad": [], "tappe": [], "risultato": None, "todo": []}
    progetti = [{**comune, "k": CENTRO, "slug": CENTRO, "rinomina": CENTRO, "nome": "Due monti", "riga": "si pianta a gennaio", "aperti": 3, "chiusi": sett(1, 2, 4, 9),
                 "sess": [sessione("2026-11-20", "due monti"), sessione("2026-11-25", "recinto"), sessione("2026-12-20", "semina", "orto-gufi"), sessione("2026-12-31", "due monti")],
                 "sotto": [{"slug": "orto-gufi", "nome": "Orto dei gufi", "aperti": 1, "tuoi": 1, "scaduti": 1, "chiusi": sett(1, 3), "nati": sett(), "ultimo": "2026-12-20", "sess_sett": sett(1, 0)}]},
                {**comune, "k": "porto-ombra", "slug": "porto-ombra", "rinomina": "porto-ombra", "nome": "Porto ombra", "riga": "aspetta la barca", "aperti": 0, "chiusi": sett(3, 3, 3, 3, 3, 3, 3, 3),
                 "sess": [], "sotto": [], "tappe": [[False, "31/1/2027", "Verniciare lo scafo", "è asciutto"]], "risultato": "la barca è in acqua · entro 31/5/2027"}]
    dati = cl / "pm" / "progetti" / "centro" / "dati.py"
    dati.parent.mkdir(parents=True, exist_ok=True)
    dati.write_text(DATI_FINTO, encoding="utf-8")
    scrivi_json(cl / "cache" / "centro-dati.json", {"versione": 1, "oggi": "2027-01-01", "letto": "2027-01-01 10:00", "dal": "2026-09-28", "settimane": 14, "progetti": progetti})
    rc, out = corri([sys.executable, str(dati)], 60)
    if rc != 0:
        raise Errore("i dati finti della vista non si scrivono: %s" % out[-300:])
    return numeri


def todo_di(c: dict, numero: int) -> dict:
    """Un todo riletto dall'Arturo della casa finta, aperto o chiuso."""
    _rc, out, _err = arturo_finto(c, "todo", "lista", "--tutti", "--json")
    try:
        d = json.loads(out)
        return next(t for t in [*(t for g in d["gruppi"] for t in g["todo"]), *d["chiusi_todo"]] if t["id"] == numero)
    except (ValueError, KeyError, StopIteration):
        return {}


def gestione_rami(b: Banco, n: dict) -> None:
    """I comandi sui todo dai Rami del progetto aperto, ognuno riletto da Arturo: la capsula accanto alla nota, Fatto, Riapri,
    nome, scadenza, priorità e Sposta."""
    rete = n["rete"]
    vero = lambda **campi: b.aspetta(lambda: {k: todo_di(b.c, rete).get(k) for k in campi} == campi, "il todo scritto: %s" % campi)
    posto = lambda ident: b.prova("elements", "--id", ident)["elements"][0]
    def menu(voce: str | None) -> None:
        b.c_e("rm-t-%d" % rete)
        b.clic("rm-t-%d" % rete)
        b.c_e("azioni", "m-scarta")
        if voce:
            b.clic(voce)
    def scrivi(testo: str) -> None:
        time.sleep(0.5)   # il campo prende il fuoco dopo il disegno
        b.tasto("cmd-a")
        b.scrivi(testo)
        b.tasto("enter")
        b.non_c_e("azioni", "sposta-todo")
    menu(None)
    b.scatto("menu-del-todo")
    b.tasto("escape")
    b.non_c_e("azioni")
    b.c_e("rm-c-%d" % rete, "rm-lavora-%d" % rete)   # il puntatore è rimasto sulla riga
    b.scatto("capsula")
    riga, nota, comandi = (posto("rm-%s-%d" % (x, rete)) for x in "tnc")
    if nota["x"] + nota["width"] > comandi["x"] or comandi["x"] + comandi["width"] > riga["x"] + riga["width"]:
        raise Errore("S27: la capsula copre la nota o esce dalla riga: %s, %s, %s" % (riga, nota, comandi))
    b.clic("rm-fatto-%d" % rete)
    vero(stato="fatto")
    b.non_c_e("rm-t-%d" % rete)
    b.clic("rami-chiusi")
    b.c_e("rm-t-%d" % rete)
    b.clic("rm-t-%d" % rete)
    b.c_e("rm-riapri-%d" % rete)
    b.scatto("chiusi-da-poco")
    b.clic("rm-riapri-%d" % rete)
    vero(stato="da fare")
    b.non_c_e("rami-chiusi")
    menu("m-nota")   # il testo scritto nel menu non si perde al primo Esc o clic fuori (#8105)
    avvisa_prima(b, "S27", "azioni", "azioni-esci", "I rami bassi")
    if any("rami bassi" in " ".join(a) for a in b.arturo("todo", "nota")):
        raise Errore("S27: Esc ha aggiunto la nota")
    menu("m-titolo")
    scrivi("Comprare la rete verde")
    vero(titolo="Comprare la rete verde")
    fresco(b, lambda d: any(t[1] == "Comprare la rete verde" for t in d["progetti"][0]["todo"]))
    menu("m-scadenza")
    scrivi("10/1/2027")
    vero(scadenza="2027-01-10")
    fresco(b, lambda d: any(t[3] == "2027-01-10" for t in d["progetti"][0]["todo"]))
    menu("m-priorita-alta")
    b.non_c_e("azioni")
    vero(priorita="alta")
    fresco(b, lambda d: any(t[5] == "Alta" for t in d["progetti"][0]["todo"]))
    menu("m-sposta")
    b.c_e("sposta-todo", "sp-orto-gufi", "sp-porto-ombra")
    b.scatto("sposta")
    scrivi("porto")
    vero(progetto="porto-ombra", titolo="Comprare la rete verde", priorita="alta")
    b.non_c_e("rm-t-%d" % rete)
    b.scatto("spostato")


def fresco(b: Banco, vero) -> None:
    """Aspetta che i dati della vista dicano `vero`, e che la finestra li abbia riletti: una riga toccata resta spenta fino a lì."""
    file = Path(b.c["home"]) / ".claude" / "cache" / "centro-dati.json"
    b.aspetta(lambda: vero(json.loads(file.read_text(encoding="utf-8"))), "i dati della vista rifatti dopo un comando")
    time.sleep(1)


def gestione_linee(b: Banco) -> None:
    """Il menu di un progetto dal tasto destro su una riga delle Linee: il reparto della colonna e il nome che si vede, poi
    rimesso com'era."""
    cl = Path(b.c["home"]) / ".claude" / "data"
    def menu(voce: str) -> None:
        b.clic("li-%s" % CENTRO, destro=True)
        b.c_e("menu-progetto", "mp-apri", "mp-contesto", "mp-titolo", "mp-reparto", "mp-unisci", "mp-elimina")
        if voce == "mp-reparto":
            b.scatto("menu-del-progetto")
        b.clic(voce)
    menu("mp-reparto")
    b.c_e("mp-in-mare")
    if b.visibile("mp-in-campi"):
        raise Errore("S27: il menu propone il reparto in cui il progetto è già")
    b.clic("mp-in-mare")
    b.non_c_e("menu-progetto")
    ordine = cl / "progetti" / "reparti.json"
    b.aspetta(lambda: ordine.is_file() and json.loads(ordine.read_text(encoding="utf-8")).get("posto", {}).get(CENTRO) == "mare", "due-monti nel reparto Mare")
    b.scatto("nel-reparto")
    scheda = cl / "memory" / "progetti" / ("progetto-%s.md" % CENTRO)
    for nome in ("Tre monti", "Due monti"):
        menu("mp-titolo")
        b.c_e("rinomina-progetto")
        time.sleep(0.5)
        b.tasto("cmd-a")
        b.scrivi(nome)
        b.tasto("enter")
        b.non_c_e("rinomina-progetto")
        b.aspetta(lambda: conta(scheda, nome) == 1, "il nome %s nella scheda" % nome)
        fresco(b, lambda d: d["progetti"][0]["nome"] == nome)
        b.scatto("nome-%s" % nome.split()[0].lower())


def scenario_rami(b: Banco) -> None:
    """S27, le Linee e i Rami dei progetti (#8087): la freccia destra apre i sottoprogetti, un clic su una riga apre i Rami coi
    suoi soli todo, Esc torna alle Linee col campo pronto, e Invio su un progetto cercato lo apre. I todo e il progetto si
    gestiscono da lì (gestione_rami, gestione_linee)."""
    n = semina_centro(b.c)
    righe_todo = {k: "rm-t-%d" % v for k, v in n.items()}
    dentro = "%s/orto-gufi" % CENTRO
    riavvia(b)   # la barra legge i progetti e i reparti all'avvio
    b.c_e("vgh-%s" % CENTRO, tetto=90)
    b.tasto("cmd-t")
    b.c_e("casa-vista-linee")
    b.clic("casa-vista-linee")
    b.c_e("li-%s" % CENTRO, "li-porto-ombra")
    b.non_c_e("li-%s" % dentro)
    b.tasto("right")
    b.c_e("li-%s" % dentro)
    b.scatto("sottoprogetti")
    b.clic("li-%s" % dentro)
    b.c_e("rami-disegno", righe_todo["meli"])
    b.non_c_e("casa-viste", righe_todo["rete"])
    b.scatto("sottoprogetto")
    b.tasto("escape")
    b.c_e("li-%s" % dentro)
    b.non_c_e("rami-disegno")
    b.clic("li-%s" % CENTRO)
    b.c_e(*righe_todo.values(), "rm-r-2")
    b.scatto("rami")
    b.clic("rm-r-2")
    b.non_c_e(righe_todo["rete"])
    # un menu chiuso con Esc lascia la tastiera ai Rami: il secondo Esc torna alle Linee
    b.clic(righe_todo["meli"])
    b.c_e("azioni")
    b.tasto("escape")
    b.non_c_e("azioni")
    time.sleep(0.5)
    b.tasto("escape")
    b.c_e("casa-viste")
    b.clic("li-%s" % CENTRO)
    gestione_rami(b, n)
    b.tasto("escape")
    b.c_e("casa-viste")
    gestione_linee(b)
    time.sleep(0.5)   # il campo riprende il fuoco dopo il disegno
    b.scrivi("porto")
    b.non_c_e("li-%s" % CENTRO)
    b.tasto("enter")
    b.c_e("rami-disegno", "rami-avanti", righe_todo["rete"])
    b.scatto("tappe")
    b.tasto("escape")
    b.c_e("casa-vista-tessere")
    b.clic("casa-vista-tessere")
    b.c_e("casa-doppioni")
    b.tasto("escape")


# I reparti della mappa inventata di S28, con quanti progetti ha ciascuno: 51 con i due di semina_centro, e 27 sottoprogetti.
MAPPA = (("Campi", 17), ("Mare", 3), ("Officina", 11), ("Vita e progetti personali", 6), ("Strumenti", 12))
TEMI_MAPPA = ("Orti e frutta", "Barche e mare", "Scritti e archivi", "Feste, suoni e luci", "Macchine e attrezzi", "Muri e recinti", "Gare, conti e carte", "Casa e famiglia")
PAROLE = ("Festa dei lampioni", "Vasi", "Mercato di Montefosco", "La siepe bassa", "Semina", "Casa in collina", "Archivio delle stelle", "Molo", "Il muro al vento", "Orologi")


def semina_mappa(b: Banco) -> None:
    """I dati della mappa Nodi: i progetti di semina_centro più quelli inventati qui, coi reparti, i legami e le tappe."""
    semina_centro(b.c)
    file = Path(b.c["home"]) / ".claude" / "cache" / "centro-dati.json"
    d = json.loads(file.read_text(encoding="utf-8"))
    sett = lambda *fine: [0] * (14 - len(fine)) + list(fine)
    giorno = lambda n: (datetime.date(2027, 1, 1) - datetime.timedelta(days=n)).isoformat()
    tappa = lambda t, chi, fa, **piu: {"t": t, "tappa": "", "traguardo": "i meli danno i primi frutti e il recinto regge l'inverno", "manca": "Comprare la rete e chiudere il lato nord", "passo": [giorno(fa), "piantata la prima fila"],
                                       "chi": chi, "fine": "2027-05-31", "ipotesi": True, "quando": None, "nota": None, "confermata": False, **piu}
    d["progetti"][0].update(gruppo="Campi", tema=TEMI_MAPPA[0], avanza=tappa(2, "tu", 54))
    d["progetti"][0]["sotto"][0]["tema"] = TEMI_MAPPA[0]
    d["progetti"][1].update(gruppo="Mare", tema=TEMI_MAPPA[1], avanza=tappa(4, "claude", 3, confermata=True))
    for i, (gruppo, quanti) in enumerate(MAPPA):
        for j in range(quanti):
            k = "%s-%d" % (gruppo.split()[0].lower(), j)
            figli = 13 if (i, j) == (3, 0) else 2 if i == 4 and j < 6 else 1 if i == 0 and j == 0 else 0
            sotto = [{"slug": "%s-%d" % (k, n), "nome": "%s %d" % (PAROLE[(j + n * 3) % 10], n + 1), "aperti": n, "tuoi": 0, "scaduti": int(n == 5), "chiusi": sett(n * 3, n), "nati": sett(),
                      "ultimo": giorno((n * 17) % 90), "sess_sett": sett(1), "tema": TEMI_MAPPA[(i * 2 + j + n // 4) % 8]} for n in range(figli)]
            d["progetti"].append({**d["progetti"][1], "k": k, "slug": k, "rinomina": None, "nome": "%s %d" % (PAROLE[(i * 3 + j) % 10], j + 1), "riga": "si va avanti", "chiusi": sett((j * 41) % 120, j * 7), "tappe": [], "risultato": None,
                                  "ultimo": giorno((i + j * 13) % 110), "gruppo": gruppo, "tema": TEMI_MAPPA[(i * 2 + j) % 8], "scaduti": int(j % 7 == 3) + sum(q["scaduti"] for q in sotto), "avanza": tappa(1 + j % 5, "tu" if j % 4 == 1 else "claude", (j * 19) % 100) if i < 2 else None, "sotto": sotto})
    d.update(temi=[list(TEMI_MAPPA[:4]), list(TEMI_MAPPA[4:])], reparti=[["Campi", "Mare", "Officina"], ["Vita e progetti personali", "Strumenti"]], legami=[[CENTRO, "porto-ombra"], [CENTRO, "officina-2"]],
             nomi_tappe=[["Idea", "si sa che cosa fare"], ["Accordo", "tutti hanno detto sì"], ["Lavoro", "gli alberi sono piantati"], ["Uscita", "la gente entra"], ["Chiusura", "non resta niente da fare"]])
    if (len(d["progetti"]), sum(len(p["sotto"]) for p in d["progetti"])) != (51, 27):
        raise Errore("S28: la mappa inventata ha %d progetti e %d sottoprogetti" % (len(d["progetti"]), sum(len(p["sotto"]) for p in d["progetti"])))
    scrivi_json(file, d)


def mappa_pulita(b: Banco) -> None:
    """I nodi in vista col loro nome vero, misurato dalla finestra: nessuno ne copre un altro e nessuno esce dalla mappa di lato. Quelli
    sotto il bordo arrivano scorrendo, e li conta HZ747."""
    b.aspetta(lambda: len(b.ids("no-")) > 40, "i nodi della mappa", 20)
    time.sleep(0.5)
    l = b.prova("elements", "--prefix", "no-")["elements"]
    mappa = b.prova("elements", "--id", "nodi-mappa")["elements"][0]
    sopra = [(p["id"], q["id"]) for i, p in enumerate(l) for q in l[i + 1:] if min(p["x"] + p["width"], q["x"] + q["width"]) - max(p["x"], q["x"]) > 1 and min(p["y"] + p["height"], q["y"] + q["height"]) - max(p["y"], q["y"]) > 1]
    fuori = [p["id"] for p in l if p["x"] < mappa["x"] - 1 or p["x"] + p["width"] > mappa["x"] + mappa["width"] + 1]
    if sopra or fuori:
        raise Errore("S28: nodi sovrapposti %s, fuori dalla mappa %s" % (sopra[:5], fuori[:5]))


def scenario_nodi(b: Banco) -> None:
    """S28, la mappa Nodi (#8097): 51 progetti e 27 sottoprogetti inventati senza un nome sopra un altro, nei due temi di colore; divisa
    per tema o per tappa, dal più recente o con le tappe in fila (#8103), coi filtri insieme (#8102), e il tema corretto dal dettaglio; un clic
    apre il dettaglio, la tappa si corregge dal dettaglio, Invio apre i Rami ed Esc torna indietro di un passo per volta; frecce,
    ricerca e menu col tasto destro."""
    semina_mappa(b)
    file = Path(b.c["home"]) / ".claude" / "cache" / "centro-dati.json"
    dentro = "%s/orto-gufi" % CENTRO
    riavvia(b)
    b.c_e("vgh-%s" % CENTRO, tetto=90)
    # con Progetti davanti il pannello a destra lascia il posto alla mappa, anche con una lista aperta da S23, e all'uscita torna (#8103)
    a_destra = lambda: any(b.visibile(i) for i in ("todo-titolo", "ling-fare", "scheda-manda"))
    b.aspetta(a_destra, "il pannello a destra del terminale")
    b.tasto("cmd-t")
    b.c_e("casa-vista-nodi")
    b.aspetta(lambda: not a_destra(), "sparire: il pannello a destra di Progetti")
    b.tasto("escape")
    b.non_c_e("casa-vista-nodi")
    b.aspetta(a_destra, "il pannello di nuovo a destra del terminale")
    b.tasto("cmd-t")
    b.c_e("casa-vista-nodi")
    b.aspetta(lambda: not a_destra(), "sparire: il pannello a destra di Progetti")
    b.clic("casa-vista-nodi")
    mappa_pulita(b)
    b.scatto("mappa")
    b.clic("nodi-d-tappa")
    time.sleep(1)
    mappa_pulita(b)
    b.scatto("tappe")
    b.clic("nodi-d-tema")
    # Due monti, fermo da 54 giorni ma alla tappa 2, sale sopra i progetti senza una fine
    posto = lambda: sorted(b.prova("elements", "--prefix", "no-")["elements"], key=lambda e: (e["x"], e["y"])).index(next(e for e in b.prova("elements", "--prefix", "no-")["elements"] if e["id"] == "no-%s" % CENTRO))
    prima = posto()
    b.clic("nodi-o-tappa")
    b.aspetta(lambda: posto() < prima, "le tappe in fila: Due monti più in alto")
    mappa_pulita(b)
    b.scatto("ordine-tappa")
    b.clic("nodi-o-passo")
    b.aspetta(lambda: posto() == prima, "di nuovo dal più recente")
    b.clic("nodi-v-te")
    b.clic("nodi-a-0")
    b.clic("nodi-a-1")
    b.aspetta(lambda: 0 < len(b.ids("no-")) < 12, "i soli nodi dei due temi che toccano a te")
    time.sleep(0.5)
    b.scatto("filtri")
    b.clic("nodi-v-tutti")
    b.clic("nodi-a-tutti")
    b.aspetta(lambda: len(b.ids("no-")) > 40, "la mappa di nuovo intera")
    b.clic("no-porto-ombra")
    b.c_e("nodi-dettaglio", "nodi-tema", "nodi-s-2")
    b.clic("nodi-s-2")
    b.aspetta(lambda: json.loads(file.read_text(encoding="utf-8"))["progetti"][1]["tema"] == TEMI_MAPPA[2], "il tema scritto nei dati")
    b.c_e("nodi-dettaglio")
    b.scatto("tema-corretto")
    b.clic("nodi-intera")
    b.non_c_e("nodi-dettaglio")
    b.clic("no-%s" % CENTRO)
    b.c_e("nodi-dettaglio", "nodi-t-3", "nodi-giusta", "no-%s" % dentro)
    b.scatto("famiglia")
    b.clic("nodi-t-3")
    b.aspetta(lambda: json.loads(file.read_text(encoding="utf-8"))["progetti"][0]["avanza"]["t"] == 3, "la tappa scritta nei dati")
    b.non_c_e("nodi-giusta")
    b.tasto("enter")
    b.c_e("rami-disegno", "rami-avanti")
    b.non_c_e("nodi-mappa")
    b.tasto("escape")
    b.c_e("nodi-dettaglio")
    time.sleep(0.5)   # il campo riprende il fuoco dopo il disegno
    b.clic("no-%s" % dentro)
    b.scatto("sottoprogetto")
    b.tasto("escape")
    b.non_c_e("nodi-dettaglio")
    b.c_e("nodi-mappa")
    b.tasto("down")
    b.tasto("down")
    b.scatto("cursore")
    b.scrivi("porto")
    time.sleep(0.5)
    b.scatto("ricerca")
    b.tasto("enter")
    b.c_e("nodi-dettaglio")
    b.tasto("enter")
    b.c_e("rami-disegno")
    b.tasto("escape")
    b.c_e("nodi-dettaglio")
    b.clic("nodi-intera")
    b.non_c_e("nodi-dettaglio")
    b.clic("no-porto-ombra", destro=True)
    b.c_e("menu-progetto", "mp-titolo")
    b.tasto("escape")
    b.non_c_e("menu-progetto")
    # la finestra si chiude su Progetti e riapre sul terminale: il pannello torna
    riavvia(b, "arturo-carta")
    b.c_e("vgh-%s" % CENTRO, tetto=90)
    b.aspetta(a_destra, "il pannello a destra dopo la riapertura")
    b.tasto("cmd-t")
    mappa_pulita(b)
    b.scatto("mappa-carta")
    b.clic("no-%s" % CENTRO)
    b.c_e("nodi-dettaglio")
    b.scatto("famiglia-carta")
    b.clic("nodi-intera")
    # col testo ingrandito la vista è stretta: i filtri stanno dietro un pulsante, che li apre
    for _ in range(4):
        comando(b.c, ["do", "app.zoom_in"])
    b.c_e("nodi-filtri", "nodi-riassunto")
    b.non_c_e("nodi-dividi")
    time.sleep(1)
    b.scatto("stretta")
    b.clic("nodi-filtri")
    b.c_e("nodi-dividi", "nodi-temi")
    time.sleep(1)
    b.scatto("stretta-aperta")
    comando(b.c, ["do", "app.zoom_reset"])
    b.clic("casa-vista-tessere")
    b.c_e("casa-doppioni")


SCENARI = (("S1 ⌘N", "s1", scenario_compito), ("S2 Cerca doppioni", "s2", scenario_doppioni), ("S3 Unisci a…", "s3", scenario_unisci),
           ("S4 Unisci dalla riga", "s4", scenario_riga), ("S5 Unisci su un progetto non ancora letto", "s5", scenario_rifiuto),
           ("S6 Unisci che si ripara", "s6", scenario_ripara), ("S7 il Direttore", "s7", scenario_direttore),
           ("S8 la selezione", "s8", scenario_scelta), ("S9 il clic sul gruppo", "s9", scenario_gruppo),
           ("S10 ⌘⇧↓ come ⌘↓", "s10", scenario_agenti), ("S11 un avviso solo e l'Anteprima dal vivo", "s11", scenario_avviso),
           ("S12 lo stato dal vivo di Herdr", "s12", scenario_dal_vivo),
           ("S13 le schede", "s13", scenario_scheda), ("S14 più todo e un piano", "s14", scenario_piano),
           ("S15 Lavoraci appena nata", "s15", scenario_lavoraci), ("S16 la cartella dei progetti", "s16", scenario_base),
           ("S17 ramo e cartella", "s17", scenario_luogo), ("S18 due schede di misura diversa", "s18", scenario_misura),
           ("S19 uno stato solo", "s19", scenario_stato_unico), ("S20 Cerca doppioni riaperto", "s20", scenario_riaperto),
           ("S21 dove tenere le cose da fare", "s21", scenario_dove), ("S22 i reparti", "s22", scenario_reparti),
           ("S23 todo e lista insieme", "s23", scenario_liste),
           ("S24 Fai ora", "s24", scenario_fai_ora), ("S25 le linguette", "s25", scenario_linguette),
           ("S26 la lista della sessione", "s26", scenario_lista_davanti), ("S27 Linee e Rami", "s27", scenario_rami), ("S28 la mappa Nodi", "s28", scenario_nodi))


# I veleni dal vero: (scenario, file del mod, testo giusto, testo rotto, cosa deve dire il rosso). Ognuno rompe
# la copia del mod nella casa di prova, mai il repository: lo scenario deve uscire rosso con quel motivo, e gli
# scenari prima devono restare verdi. Il testo giusto sta una volta sola nel file (lo controlla anche PV06).
VELENI = (
    ("s1", "aperture.js", ", action: { name: `arturo.volta-${chiaveSessione(s)}` }", "", "la scheda aperta dal clic"),
    ("s1", "compito.js", '["enter", "invio"], ', "", "la nascita numero"),
    ("s1", "compito.js", '["tab", "tab"], ', "", "no field has the focus"),
    ("s1", "compito.js", 'TASTI.push({ keystroke: "escape", action: "compito.esc", context: CONTESTO });', "", "il primo Esc chiude"),
    ("s1", "comuni.js", 'testo }, kind: "dialog", width: 560, modal: true });', 'testo }, kind: "dialog", width: 560 });', "un clic fuori chiude il dialogo"),
    ("s1", "compito.js", "if (clicFuori(e) && !shared(SOPRA))", "if (clicFuori(e))", "sul selettore della macchina chiude"),
    ("s1", "compito.js", "    run(comandoCompito(r, this.testo, apri));\n", "", "la nascita numero"),
    ("s1", "testata.js", "if (Number(shared(\"arturo.barra.viva\")) >= da) return run(`arturo.${c}`);", 'if (Number(shared("arturo.barra.viva")) >= da) return;', "a schermo: compito"),
    ("s2", "doppioniui.js", "    run(comandoScartaDoppione(c.perdente, c.vincitore));\n", "", "lo scarto in doppioni-scartati.json"),
    ("s2", "operazioni.js", '...(prova ? ["--prova"] : []), "--json"]', '"--json"]', "Arturo ha ricevuto"),
    ("s3", "unisci.js", "    run(comandoUnisciVai(this.perdente, this.vincitore));\n", "", "la chiamata dell'unione vera"),
    ("s4", "doppioniui.js", "        run(comandoUnisciVai(perdente, vincitore));\n", "", "la chiamata dell'unione vera"),
    ("s4", "doppioniui.js", "await unione(perdente, vincitore, true)", "await unione(perdente, vincitore, false)", "attesi il conto e poi l'unione"),
    ("s5", "operazioni.js", '  if (no && /^Non conosco il progetto /.test(no) && rileggi) {', '  if (false) {', "dp-uniti"),
    ("s6", "doppioni.js", '  if (vista?.stato === "rifiuto" && vista.tipo === "riparabile") return { vai: true, testo: "" };\n', "", "la nascita della sessione che ripara"),
    ("s6", "operazioni.js", '  } else if (via === "ripara") {', '  } else if (false) {', "la nascita della sessione che ripara"),
    ("s7", "todo.js", "    if (codaMostrata(layout())) return TUTTI;\n", "", "todo-tutti"),
    ("s7", "coda-logica.js", '      altre: [{ gesto: "opzione", i: 1, testo: NEGA, tasto: "2" }, apri], quiete: [] };',
     '      altre: [{ gesto: "opzione", i: 1, testo: NEGA, tasto: "2" }, apri], quiete: [{ gesto: NOTE, testo: "Nota", tasto: "N" }] };',
     "ha ancora Nota"),
    ("s7", "testata.js", "    this.seguiDavanti(cx);\n", "", "a schermo: coda, todo-tutti"),
    ("s8", "lotto.js", "fatti.includes(p) ? `lt-fatto-${p}`", "false ? `lt-fatto-${p}`", "a schermo: lt-fatto-"),
    ("s8", "casa.js", "    if (this.scelti.size) cx.bind_keys(tastiPulsanti(CONTESTO));\n", "", "a schermo: acceso-casa-scelta-unisci"),
    ("s8", "lotto.js", 'anteprima: "lt-annulla"', 'anteprima: "lt-vai"', "a schermo: acceso-lt-annulla"),
    ("s8", "rinominaui.js", "    cx.bind_keys(TASTI);\n", "", "il primo Esc chiude Rinomina"),
    ("s8", "rinominaui.js", "width: 520, modal: true });", "width: 520 });", "un clic fuori chiude Rinomina"),
    ("s9", "vista.js", ".fermo) usoReparti(\"progetto\"); scopriScheda(); apriTutte(g.chiave, g).catch(", ".fermo) usoReparti(\"progetto\"); Promise.resolve().catch(", "le schede di A e R1"),
    ("s24", "checklist.js", ".on_click((_e, cx) => this.faiOra(v, cx))", "", "a schermo: ck-p-1"),
    ("s24", "checklist.js", "    if (this.aperte.has(v.n)) this.handle.focus();\n", "", "a schermo: checklist-esci"),
    ("s24", "checklist.js", "if (!this.galleggia) cx.bind_keys(TASTI);", "", "il primo Esc chiude la lista"),
    ("s24", "checklist.js", ", modal: true });", " });", "un clic fuori chiude la lista"),
    ("s24", "giudice.js", "const voce = esitoFaiOra(ok, errore);", "const voce = null;", "a schermo: ck-p-1"),
    ("s24", "checklist.js", '.when(ora?.stato === "errore", ', ".when(false, ", "a schermo: ck-e-1"),
    ("s22", "repartiui.js", '        setShared("arturo.reparti.chiusi", chiusi);\n', "", "sparire: vgh-bussola"),
    ("s22", "repartomenu.js", "    cx.bind_keys(TASTI_CAMPO);\n", "", "il primo Esc chiude nome-reparto"),
    ("s23", "menu.js", "width: 520, modal: true });", "width: 520 });", "un clic fuori chiude nuovo"),
    ("s27", "comuni.js", "cx.stop_propagation(); }\n    if (clicFuori(e))", "}\n    if (clicFuori(e))", "un clic fuori chiude azioni"),
    ("s27", "menu.js", "    cx.bind_keys(TASTI_CAMPO);   // Esc\n", "", "il primo Esc chiude azioni"),
    # i tasti legati da Aggiungi un todo valgono per tutta la finestra: toglierli dal solo cambio.js qui non si vede (HZ742 sì)
    ("s23", "cambio.js", "width: 480, modal: true });", "width: 480 });", "un clic fuori chiude cambio"),
    ("s22", "vista.js", "if (tr.p && tr.mosso && g) this.lasciaProgetto(tr, cx);", "", "corda fra lente e martello"),
    ("s22", "repartomenu.js", '    if (nome !== this.titolo) run(comandoReparto(this.id ? "rinomina" : "nuovo", this.id, nome));\n', "", "a schermo: reph-mio-officina"),
    ("s22", "repartiui.js", '    setShared("arturo.volta.vista", nuova);\n', "", "sparire: reph-attrezzi"),
    ("s22", "vista.js", "        .when(Boolean(g.reparto), (el) => el.pl(RIENTRO))\n", "", "S22: bussola parte da"),
    ("s9", "congedo-logica.js", "!diProva(s) || s.annullo", "true || s.annullo", "S9: la colonna mostra una sessione di prova"),
    ("s9", "aperture.js", "dietro: !davanti", "dietro: false", "a schermo: vacc-qui-pvA6710"),
    ("s9", "testata.js", 'if (apriMenuProgetto(suo.chiave, suo.titolo, "testata")) cx.stop_propagation();', "", "a schermo: menu-progetto"),
    ("s10", "volta.js", "this.ordineAgenti = f; setAgentOrder([...out]); }", "this.ordineAgenti = f; }", "S10: cmd-] va"),
    ("s11", "volta.js", "nuoveInAttesa(prima, this.dati, giaAvvisa)", "nuoveInAttesa(prima, this.dati)", "avvisi per"),
    ("s11", "vista.js", '    if (vivo) return run("terminal.peek", { terminal: vivo });\n', "", "a schermo: keep"),
    ("s12", "volta.js", "    cx.timer.every(OGNI_AGENTI, (cx) => this.guardaAgenti(cx));\n", "", "attesa \"lavora\" da Herdr"),
    ("s12", "volta.js", "      this.dati = this.dalVivo(this.dati);\n", "", "dopo il giro della sonda la riga"),
    ("s14", "todo.js", ".on_click((_e, cx) => this.scegli(item, cx))\n      .when(this.sceglibile(item), (el) => el.cursor_pointer())\n      .when(scelto || sopra", ".when(scelto || sopra", "a schermo: tb-"),
    ("s14", "todo.js", "      .when(!fatto, (el) => el.hover((s) => s.border_color(t.accent)))\n", "      .on_mouse_down(\"left\", (_e, cx) => cx.stop_propagation()).on_click(() => {})\n", "a schermo: tb-"),
    ("s14", "aperture.js", ", ...alClic({ host, id: r.id }) });", " });", "la scheda del piano davanti"),
    ("s14", "volta.js", "const avanti = () => { if (!resta) scopriScheda(); };", "const avanti = () => {};", "non vedo la scheda"),
    ("s14", "todo.js", "  if (piano) return run(`arturo.volta-${piano}`);\n", "", "la scheda del piano davanti dopo Vai"),
    ("s14", "todo.js", 'this.spazioDi(item) ? "Vai"', 'this.spazioDi(item) ? "Vai da Arturo adesso"', "coprono chi ci lavora"),
    ("s15", "aperture.js", "[...elenco, ...nuove]", "elenco", "una seconda sessione"),
    ("s15", "barra.js", 'this[x.apri ? "davanti" : "lungo"]', "this.lungo", "sparire: casa-tessere"),
    ("s16", "sceltabase.js", "      this.chiede = true;\n", "", "a schermo: benvenuto-base"),
    ("s17", "luogo.js", "if (!viva(s) || !s.progetto) return null;", "return null;", "il ramo in alto"),
    ("s3", "unisci.js", "      segnaEsitoVisto(u.quando);\n", "", "torna anche in un avviso"),
    ("s18", "volta.js", "this.rimisura(visto, cx); }", "}", "la misura della scheda davanti"),
    ("s19", "volta.js", "      frase: fraseStato(s),\n", "", "in alto lo stato della colonna"),
    ("s19", "todo.js", ": cima || lista ? null", ": cima ? null", "todo-vuoto"),
    ("s20", "sessioni.js", 'if (!v || voloMuto(v, ora)) return { fai: "lancia" };', 'if (!v) return { fai: "lancia" };', "la risposta nel dialogo riaperto"),
    ("s21", "nuovoui.js", ', { keystroke: "escape", action: "np.esc", context: CONTESTO }]', "]", "a schermo: np-avviso"),
    ("s21", "nuovoui.js", "width: 520, modal: true });", "width: 520 });", "un clic fuori chiude Nuovo progetto"),
    ("s21", "nuovoui.js", "[...tastiPulsanti(CONTESTO), ", "[", "a schermo: "),
    ("s21", "nuovoui.js", ".w_full().min_h(0).p(", ".w_full().p(", "np-esempio"),
    ("s21", "barra.js", 'else if (c === "collega-database") this.davanti', 'else if (c === "collega-database") this.lungo', "sparire: casa-tessere"),
    ("s21", "nuovoui.js", "      if (this.dove.daCopiare) run(COMANDO_COPIA);\n", "", "la sessione della copia su GitHub"),
    ("s21", "dovetaskui.js", ".on_click((_e, cx) => this.giraCopia(cx))", "", "la sessione della copia su GitHub"),
    ("s21", "dovetaskui.js", "      this.vista = vistaDove(this.dove);\n", '      this.vista = "domanda";\n', "np-dove, np-cambia"),
    ("s23", "menu.js", "(frase) => { this.gemello = frase; }", "null", "a schermo: nuovo-gemello"),
    ("s23", "schedaui.js", "  apri(d) {\n", "  apri(d) {\n    this.stati.clear();\n", "a schermo: scheda-manda, scheda-perche"),
    ("s23", "menu.js", "if (r.ok && detto) detto();\n  else if", "if", "a schermo: todo-nuovo"),
    ("s13", "scheda.js", "(w > 0 && largo > 0 ? w / largo : 1)", "1", "Cancella sulle righe 1 e 3"),
    ("s13", "barra.js", "      chiamaScheda().catch(() => {});\n", "", "a schermo: ling-l-prova"),
    ("s13", "schedaui.js", "if (nuova) this.apri(nuova);", "if (false) this.apri(nuova);", "a schermo: ling-l-prova"),
    ("s13", "scheda.js", "sel.righe.length === 1 ? d.righe", "sel.righe.length > 9 ? d.righe", "a schermo: scheda-perche"),
    ("s13", "schedaui.js", ".when(!posto && conPerche && this.notaDi === null, ", ".when(false, ", "S13: col perché l'elenco passa"),
    ("s13", "schedaui.js", "largo() { return this.larga; }", "largo() { return 560; }", "a tutto schermo, vedo"),
    ("s13", "schedaui.js", "for (const d of tutte) this.porta(d);", "", "le scelte sulla scheda riscritta"),
    ("s13", "schedaui.js", "vista: da.vista, sel", "sel", "il filtro del tutto schermo nel pannello"),
    ("s13", "schedaui.js", "run(comandoRiga(this.di.chiave, testo, TESTO_SCHEDA_MAX));", "run(comandoRiga(this.di.chiave, testo));", "il messaggio intero nella sessione"),
    ("s25", "schedaui.js", "this.sel.righe[0] === n) return this.scegliRighe([], cx);", "this.sel.righe[0] === n) return;", "sparire: scheda-perche"),
    ("s25", "schedaui.js", "if (sola) cx.timer.after(FUOCO_MS, () => this.campo.focus());", "", "nothing took the text"),
    ("s25", "schedaui.js", "this.salvaMie(testo ? [...l.slice(0, i), testo, ...l.slice(i + 1)]", "this.salvaMie(testo ? [...l, testo]", "sparire: scheda-m-1"),
    ("s25", "schedaui.js", "!this.testoMessaggio(st) || st.mandata ? { fai: true, prima: null }", "true ? { fai: true, prima: null }", "S25: un clic solo chiude"),
    ("s25", "schedaui.js", "else if (!this.liste.length && px === LARGO)", "else if (false)", "il pannello di nuovo stretto"),
    ("s28", "testata.js", "    this.seguiDavanti(cx);\n", "", "sparire: il pannello a destra"),
    ("s28", "nodi-logica.js", "y: da + j * RIGA, w", "y: da + j * (RIGA - 6), w", "S28: nodi sovrapposti"),
    ("s28", "nodi.js", "    setShared(FILTRI, { ...filtri(), ...piu });\n", "", "i soli nodi dei due temi"),
    ("s28", "nodi-logica.js", "{ prima } = ORDINI[ordine]", "{ prima } = ORDINI.passo", "le tappe in fila"),
    ("s28", "nodi.js", "{ if (k === null) return false; this.intera(); return true; }", "return false;", "a schermo: nodi-mappa"),
    ("s27", "linee.js", 'if (key === "escape") this.esci(cx);', 'if (key === "escape") return false;', "a schermo: li-due-monti/orto-gufi"),
    ("s27", "linee.js", "    cx.timer.after(0, () => this.casa.input.focus());\n", "", "nothing took the text"),
    ("s27", "rami.js", "capsula(t, `rm-c-${x.id}`).relative().flex_none()", "capsula(t, `rm-c-${x.id}`).right(0)", "S27: la capsula copre la nota"),
    ("s27", "linee.js", "    cx.spawn((cx) => this.rifai(cx, true));\n", "", "sparire: rm-t-"),
    ("s26", "risposte.js", "  const scrive = await liberaInvio(a, schermo.stdout);\n", "  const scrive = null;\n", "secondi alla sessione non è arrivato 'Fai ora"),
    ("s26", "giudice.js", "      if (r?.ok && muto && listaInVista(s.sessionId)) return;\n", "", "lista-manda is covered by toast"),
    ("s26", "giudice.js", "muto && listaInVista(s.sessionId)", "muto", "l'avviso di un invio a lista piegata"),
    ("s26", "listaui.js", "      x.mandata = Date.now();\n", "", "a schermo: lista-mandata"),
    ("s26", "lista.js", "viste?.has(v.n) || ", "", "a schermo: ls-st-5, ls-st-4"),
    ("s26", "listaui.js", "      this.pannello.mostraRiga(n);\n", "", "a schermo: ls-c-10, ls-o-10"),
    ("s26", "listaui.js", "    x.dette[n] = nota;\n", "", "a schermo: ls-v-2, ls-m-2"),
    ("s13", "barra.js", '    else if (c === "scheda-uso") registra("scheda", arg);\n', "", "l'evento della scheda mandata"),
)


def avvelena_mod(c: dict, veleno: tuple) -> None:
    """Rompe un file del mod nella casa di prova, prima che la finestra si apra."""
    _sigla, nome, giusto, rotto, _atteso = veleno
    file = Path(c["casa"]) / "mods" / "arturo" / nome
    guardia(file)
    testo = file.read_text(encoding="utf-8")
    if testo.count(giusto) != 1:
        raise Errore("veleno senza testo: %r c'è %s volte in %s" % (giusto[:60], testo.count(giusto), nome))
    file.write_text(testo.replace(giusto, rotto), encoding="utf-8")


def tutto(app: str = "build", fino: str | None = None, veleno: tuple | None = None, solo: list | None = None) -> dict:
    """Gli scenari di SCENARI di fila in una finestra di prova, sulla casa finta: tasti e clic veri, effetti controllati
    fuori dalla finestra, uno scatto per passo. Uno scenario rosso non ferma gli altri, ma S3 vuole le nascite
    di S1. Alla fine la HOME della persona è uguale a prima e non resta niente della prova. Con `fino` si ferma
    dopo quello scenario; con `solo` lancia quelle sigle; con `veleno` la finestra parte da un mod rotto apposta."""
    scenari = [x for x in SCENARI if not solo or x[1] in solo]
    esiti = ESITI / (time.strftime("%Y-%m-%d_%H%M%S") + ("-veleno-%s-%s" % (veleno[0], veleno[1]) if veleno else ""))
    fatto: dict = {"esiti": str(esiti), "app": app, "scenari": {}, "scatti": 0}
    prima = impronta_vera()
    try:
        c = prepara(app)
        if veleno:
            avvelena_mod(c, veleno)
        esiti.mkdir(parents=True, exist_ok=True)
        c = lancia()   # col pid della finestra: prepara lo lascia vuoto, e S18 lo cerca
        b = Banco(c, esiti)
        for nome, sigla, scenario in scenari:
            b.scenario, b.n = sigla, 0
            try:
                b.sgombra()
                rallenta(c)   # uno scenario rosso può averla lasciata lenta
                scenario(b)
                fatto["scenari"][nome] = "verde"
            except Errore as e:
                fatto["scenari"][nome] = "rosso: %s" % e
            if sigla == fino:
                break
        fatto["scatti"] = len(b.scatti)
        rifiuti = [r for r in righe(c["sonda_log"]) if r.get("esito") == "rifiutato"]
        if rifiuti:
            fatto["errore"] = "la finestra ha chiesto alla sonda un gesto che agisce: %s" % rifiuti[:3]
    except Errore as e:
        fatto["errore"] = str(e)
    finally:
        c = leggi_corsa()
        if c and esiti.is_dir():
            for nome in ("finestra.log", "arturo.jsonl", "sonda.jsonl", "nascite.jsonl"):
                try:
                    shutil.copyfile(Path(c["cartella"]) / nome, esiti / nome)
                except OSError:
                    pass
        rimasti = chiudi()
    dopo = impronta_vera()
    cambiati = sorted(k for k in prima if prima[k] != dopo.get(k)) or [k for k, v in dopo.items() if v is True]
    if cambiati:
        fatto.setdefault("errore", "nella HOME vera è cambiato %s" % ", ".join(cambiati))
    if rimasti["processi"] or rimasti["cartelle"]:
        fatto["resti"] = rimasti
        fatto.setdefault("errore", "la pulizia ha lasciato dei resti")
    verdi = len(fatto["scenari"]) == len(scenari) and all(v == "verde" for v in fatto["scenari"].values())
    fatto["esito"] = "verde" if verdi and "errore" not in fatto else "rosso"
    if esiti.is_dir():
        scrivi_json(esiti / "esito.json", fatto)
    return fatto


def avvelena(app: str = "build", solo: list | None = None) -> dict:
    """Ogni veleno in una finestra di prova sua: lo scenario avvelenato deve uscire rosso col motivo atteso, gli
    scenari prima verdi, e la prova non deve lasciare resti né toccare la HOME vera."""
    nomi = {sigla: nome for nome, sigla, _f in SCENARI}
    fatto: dict = {"app": app, "veleni": []}
    veleni = [v for v in VELENI if not solo or v[0] in solo]
    for veleno in veleni:
        sigla, file, _giusto, rotto, atteso = veleno
        giro = tutto(app, fino=sigla, veleno=veleno, solo=solo)
        esito = str(giro["scenari"].get(nomi[sigla], "non è partito"))
        prima = [n for n, s, _f in SCENARI if s != sigla and n in giro["scenari"] and giro["scenari"][n] != "verde"]
        if "errore" in giro:
            voce = "guasto: %s" % giro["errore"]
        elif prima:
            voce = "guasto: rosso anche %s (%s)" % (prima[0], giro["scenari"][prima[0]])
        elif esito == "verde":
            voce = "NON ATTACCA"
        elif atteso not in esito:
            voce = "rosso per un altro motivo: %s" % esito
        else:
            voce = "rosso giusto"
        fatto["veleni"].append({"scenario": sigla, "file": file, "rotto": rotto[:60] or "(riga tolta)", "esito": voce,
                                "messaggio": esito[:200], "esiti": giro["esiti"]})
    fatto["esito"] = "verde" if all(v["esito"] == "rosso giusto" for v in fatto["veleni"]) and len(fatto["veleni"]) == len(veleni) else "rosso"
    return fatto


# I comandi che aprono una corsa: aspettano il turno. Gli altri lavorano sulla corsa già aperta.
APRONO = ("prepara", "fumo", "tutto", "avvelena", "--avvelena", "finta")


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
    solo = None
    if "--solo" in resto:
        i = resto.index("--solo")
        solo = resto[i + 1].split(",") if i + 1 < len(resto) else [""]
        resto = resto[:i] + resto[i + 2:]
        if set(solo) - {s for _n, s, _f in SCENARI}:
            print("PROVA DAL VERO: --solo vuole le sigle degli scenari, come s13", file=sys.stderr)
            return 2
    attendi = 0.0
    if "--attendi" in resto:
        i = resto.index("--attendi")
        try:
            attendi = float(resto[i + 1])
        except (IndexError, ValueError):
            attendi = -1
        resto = resto[:i] + resto[i + 2:]
        if attendi < 0 or verbo not in APRONO:
            print("PROVA DAL VERO: --attendi vuole i secondi, e vale per prepara, fumo, tutto, avvelena e finta", file=sys.stderr)
            return 2
    signal.signal(signal.SIGTERM, _segnale)
    signal.signal(signal.SIGINT, _segnale)
    turno, entrato = Turno(attendi, apre=verbo in APRONO), False
    try:
        if verbo == "resti":
            r = resti()
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 1 if r["processi"] or r["cartelle"] else 0
        with turno:
            entrato = True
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
            elif verbo == "tutto":
                fuori = tutto(app, solo=solo)
                print(json.dumps(fuori, ensure_ascii=False, indent=2))
                return 0 if fuori["esito"] == "verde" else 1
            elif verbo in ("avvelena", "--avvelena"):
                fuori = avvelena(app, solo)
                print(json.dumps(fuori, ensure_ascii=False, indent=2))
                return 0 if fuori["esito"] == "verde" else 1
            elif verbo == "finta":
                fuori = senza_finestra()
                print(json.dumps(fuori, ensure_ascii=False, indent=2))
                return 0 if fuori["esito"] == "verde" else 1
            else:
                raise Errore("comando sconosciuto %r: prepara, lancia, passo, chiudi, fumo, tutto, avvelena, finta, resti" % verbo)
        print(json.dumps(fuori, ensure_ascii=False, indent=2))
        return 0
    except Errore as e:
        print("PROVA DAL VERO: %s" % e, file=sys.stderr)
        return 2
    except KeyboardInterrupt as e:
        # Interrotta mentre aspettava il turno: la corsa aperta è di un'altra sessione e non si tocca.
        if not entrato:
            print("PROVA DAL VERO: interrotta (%s) mentre aspettavo il turno" % e, file=sys.stderr)
            if turno.mio:
                turno.__exit__()
            return 130
        # Interrotta a metà: la corsa non resta aperta.
        print("PROVA DAL VERO: interrotta (%s), pulisco" % e, file=sys.stderr)
        try:
            chiudi()
        finally:
            LUCCHETTO.unlink(missing_ok=True)
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
