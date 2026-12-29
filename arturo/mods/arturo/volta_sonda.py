"""Volta: l'elenco delle sessioni di Claude di questa macchina e delle macchine di Herdr.

Le macchine sono quelle che la persona ha aggiunto a Herdr (`hc machine ls --json`); i comandi su
un'altra macchina passano da herdr-core (`hc exec --on <macchina>`), che gira nella sua sessione
grafica e conosce già ssh, chiavi e Windows. Niente nomi di macchine scritti qui: Volta è un'app da
distribuire (#5172, 10/11/2026).

  python3 volta_sonda.py volta [--fresca] [--scrivi FILE]   l'elenco, nel formato di ~/.cache/volta/sessioni.json;
      --fresca (un gesto) non accetta le letture già fatte sulle altre macchine (LETTURA_S, #5583)
  python3 volta_sonda.py nasci MACCHINA [--progetto SLUG] [-- PROMPT]
      una sessione nuova in background (claude --bg) su MACCHINA ("qui" per questa), nella base dei
      progetti di quella macchina, dopo aver acceso il servizio di Claude. Stampa {id, sessionId, attach,
      macchina, progetto, cartella} oppure {errore}: lo stesso contratto di porta-volta, così Volta la
      aggancia come le altre (#5172 passo 4).
  python3 volta_sonda.py duplica MACCHINA [--progetto SLUG] [--cartella DIR] [-- PROMPT]
      una sessione nuova accanto a un'altra: come nasci, ma nella cartella di quella sessione (la base
      dei progetti se la cartella non c'è più). Stesso contratto di nasci (#5291). In un progetto Volta
      passa PROMPT = /inizio SLUG (#5465).
  python3 volta_sonda.py fork MACCHINA SESSIONID [--progetto SLUG] [--cartella DIR] [--titolo NOME]
      una copia della conversazione SESSIONID in una sessione nuova (claude --bg --resume SESSIONID
      --fork-session), nella cartella della sessione: l'originale resta com'è. Stesso contratto di nasci;
      se la cartella non c'è più risponde {errore}, perché claude cerca lì la conversazione (#5291).
  python3 volta_sonda.py azione MACCHINA logs|stop|respawn|rm ID [--congedo] [--se-ferma]
      un gesto su una sessione in background. logs: le ultime righe dello schermo, per chi non ha
      trascrizione. respawn (Riavvia) accende prima il servizio di Claude su MACCHINA, come nasci: il
      processo nuovo nasce da lì (#5215). stop, rm e logs non fanno nascere processi e non lo toccano.
      rm e respawn, e stop con --congedo, passano dal controllo fresco sulla macchina (PRIMA, #5636):
      un rifiuto stampa {errore, rifiutata, viva}. congeda ferma col controllo del congedo, inizia con quello di rispondi.
      --se-ferma: lo stop della chiusura automatica, col controllo di rispondi (#7885).
  python3 volta_sonda.py congeda MACCHINA ID SESSIONID [--cartella DIR] [--auto]
      il primo tempo della chiusura di una sessione (12/11/2026): claude stop ID, poi la stessa
      conversazione ripresa in background col solo /fine (claude --bg --resume SESSIONID, senza
      --fork-session), nella sua cartella. Lo stop finale lo chiede Volta a /fine finito. Mai rm.
      --auto: la chiusura automatica di una sessione ferma (#5366), col suo motivo nel testo di /fine.
      Stampa {ok, fermata} oppure {errore}.
  python3 volta_sonda.py apri MACCHINA ID [--riavvia]
      prepara l'aggancio di una sessione in background: accende il servizio di Claude su MACCHINA, così
      claude attach trova chi tiene la sessione; con --riavvia fa prima claude respawn (una sessione in
      errore, o una che attach non riapre). Stampa {ok, riavviata} oppure {errore} (#5290).
  python3 volta_sonda.py rinomina MACCHINA SESSIONID [--portato] [-- NOME]
      il nome che la persona dà a una sessione dalla finestra (#5292): scrive cache/titolo/SESSIONID.json
      su MACCHINA con fonte "persona", che hooks/titolo-sessione.py non riscrive. Senza NOME toglie il
      nome scritto, e il titolo torna automatico. --portato segna che Claude Code ha già quel nome
      (/rename scritto nella sessione da Volta). Stampa {ok, titolo} oppure {errore}.
  python3 volta_sonda.py sposta DA A ID SESSIONID --cartella DIR [--progetto SLUG] [--titolo NOME]
      sposta una sessione in background sull'altra macchina A, con la stessa conversazione e lo stesso
      sessionId (12/11/2026): i passi stanno in volta_sposta.py. Stessa risposta di nasci, o {errore}.
  python3 volta_sonda.py progetto MACCHINA SESSIONID [--iniziato] -- SLUG
      il progetto che la persona dà a una sessione dalla finestra (#5292): scrive cache/scheda/SESSIONID.json
      su MACCHINA con fonte "persona", che hooks/scheda-terminale.py non riscrive e non toglie a fine
      sessione. Un progetto nuovo porta inizio: false, e la lettura dà daIniziare finché Volta non ha
      scritto /inizio nella sessione; --iniziato lo chiude (#5465). Stampa {ok, progetto, iniziato}
      oppure {errore}.
  python3 volta_sonda.py inizia MACCHINA ID SESSIONID SLUG [--cartella DIR]
      una sessione in background spostata in un progetto riparte da /inizio SLUG (#5465): claude stop ID,
      poi la stessa conversazione ripresa col solo /inizio, come congeda. Stampa {ok, fermata} oppure
      {errore}.
  python3 volta_sonda.py rispondi MACCHINA ID SESSIONID [--cartella DIR] -- TESTO
      la risposta della Coda a una sessione in background ferma senza scheda (#5721): claude stop ID col
      controllo "risposta" (rifiuta se lavora, aspetta in un dialogo o un'altra scheda la aggancia), poi
      la stessa conversazione ripresa con TESTO come prompt. Stampa {ok, fermata} oppure {errore}.
  python3 volta_sonda.py ripresa MACCHINA SESSIONID --errore ORA --tipo limite|connessione [--riuscita ORA] [--mancata]
      la ripresa da sola (#5882): conta un tentativo sulla macchina della sessione dopo un turno finito
      col limite d'uso o con la connessione persa. Rifiuta con la rete giù, con un tentativo già fatto
      per quell'errore e oltre due per fermata. Stampa {ok, tentativo} oppure {errore, rifiutata?, rete?}.
      Con --mancata segna che l'ultimo tentativo non è arrivato: si riprova, al più tre volte per errore.
  python3 volta_sonda.py rimisura MACCHINA ID TERMINALE
      la scheda TERMINALE di questa macchina, che aggancia la sessione ID di MACCHINA, rimanda la sua misura a Claude
      se un'altra scheda o un altro computer aggancia la stessa sessione (#5626). Stampa {ok, schede, rimessa}.
  python3 volta_sonda.py servizio MACCHINA
      accende il servizio di Claude (claude daemon run) su MACCHINA se manca, dove sopravvive: il
      LaunchAgent di servizi-gui.sh o l'attività di servizio-claude.ps1 se ci sono; altrimenti staccato,
      e su un Windows raggiunto con hc exec in un terminale di herdr-core (hc run). Un servizio che
      risponde non si tocca. Stampa {come} oppure {errore} (#5208).

Il documento: { versione, letto, macchine, sessioni } (VERSIONE_SESSIONI; lo legge normalizza() di sessioni.js).
Una riga di "sessioni": { macchina, host, questa, sessionId, id, nome, progetto, titolo, stato, aspetta, tipo,
attach, cartella, ultimo, risposta, azione, daPortare, carta, ripartenza }. `ripartenza` è l'elenco di /inizio
per la Checklist: { quando, progetto, titolo, filoni: [{ nome, voci: [{ n, id, testo, marca, sotto }] }], partenza }. `carta` è la carta della Coda (#5719):
{ tipo, fonte, quando, esito, domanda, opzioni, raccomandazione, prove, link, menu } oppure null. `host` è il nome della macchina in Herdr ("qui" per
questa). Una macchina senza Claude Code resta fuori; una che non risponde tiene le righe dell'ultima
lettura buona, segnate `vecchia`; così anche tutte le macchine di prima, se è Herdr a non rispondere.
Con --scrivi il file nasce appena risponde questa macchina e si riscrive a ogni altra che risponde (D1,
24/11/2026); le macchine ancora in lettura tengono intanto le righe di prima, come erano.
Progetto e nome restano col lavoro: la sonda tiene su ogni macchina un registro per lavoro
(<cartella di Claude>/cache/volta-lavori/<id del lavoro>.json), perché /clear cambia il sessionId e la
scheda nuova riparte dalla cartella. Con fonte "cartella" e senza registro la cartella base dei progetti
non è un progetto: la riga esce con progetto vuoto ("Senza progetto"). Lo stesso per una sessione aperta in
un'area della cartella dei progetti (data/progetti/cartelle.json della cartella di Claude, #7665).
Una lettura dura al più ATTESA_LETTURA secondi, macchine lente comprese (VOLTA_ATTESA_LETTURA la cambia).
Per le prove: VOLTA_HC (il comando hc), VOLTA_SONDA_LOCALE (un JSON al posto della sonda di questa macchina).
"""
import base64
import io
import contextlib
import json
import re
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tokenize
import zlib
# Niente .pyc nella cartella del mod: Herdr ricarica il mod a ogni file nuovo che vi compare, anche in
# __pycache__, e la ricarica ferma per sempre le attese di Volta (cx.sleep di Sposta, #5556, 13/11/2026).
# La variabile vale per i Python figli (lo spostamento staccato, il microfono).
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
from concurrent.futures import ThreadPoolExecutor, as_completed

# Il registro degli eventi (#5549) sta accanto: anche quando un banco o volta_sposta.py carica questo file
# da un'altra cartella.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import volta_registro as registro  # noqa: E402

# Il terminale di Herdr che ospita un processo: Herdr mette HC_TERMINAL_ID nell'ambiente della shell di
# ogni scheda, e claude lo eredita. Sul Mac e su Linux l'ambiente lo dà ps; su Windows si legge dalla
# memoria del processo (PEB, ProcessParameters, Environment: scostamenti dei processi a 64 bit), perché
# nessun comando di sistema lo mostra. None se il processo non c'è, non si legge o non sta in Herdr.
# Sta a parte perché entra nella SONDA, che gira sulla macchina da leggere, e il banco la prova da sola.
# terminali_di legge tutti i pid di un giro con un solo ps: un ps per sessione costava 222 ms di mediana
# alla lettura "qui" (revisione 1/12/2026, P5, #7034). Su Windows la lettura è in memoria, senza processi.
TERMINALE = r'''
def terminali_di(pids):
    import os, subprocess
    pids = sorted({p for p in pids if isinstance(p, int) and p > 0})
    trovati = dict.fromkeys(pids)
    if not pids:
        return trovati
    if os.name == "nt":
        return {p: terminale_di(p) for p in pids}
    try:  # un pid che non c'è più fa uscire ps con 1, ma le righe degli altri arrivano lo stesso
        uscita = subprocess.run(["ps", "eww", "-o", "pid=,command=", "-p", ",".join(map(str, pids))],
                                capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL,
                                timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return trovati
    righe = [r.split() for r in uscita.splitlines()]
    righe = [p for p in righe if p and p[0].isdigit() and int(p[0]) in trovati]
    # il ps del Mac rifiuta tutto l'elenco se un pid supera il massimo ("process id too large"): senza
    # nessuna riga si riprova un pid alla volta
    if not righe and len(pids) > 1:
        return {p: terminali_di([p]).get(p) for p in pids}
    for parti in righe:
        trovati[int(parti[0])] = next((x[15:] for x in parti[1:] if x.startswith("HC_TERMINAL_ID=")), None)
    return trovati
def terminale_di(pid):
    import os
    if os.name != "nt":
        return terminali_di([pid]).get(pid)
    try:
        import ctypes
        from ctypes import wintypes as w
        k, n = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll")
        k.OpenProcess.restype = w.HANDLE
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.ReadProcessMemory.restype = w.BOOL
        k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        k.CloseHandle.argtypes = [w.HANDLE]
        n.NtQueryInformationProcess.restype = ctypes.c_long
        n.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
        if ctypes.sizeof(ctypes.c_void_p) != 8:
            return None
        h = k.OpenProcess(0x0410, False, pid)  # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
        if not h:
            return None
        try:
            def leggi(indirizzo, quanti):
                buf, letti = ctypes.create_string_buffer(quanti), ctypes.c_size_t(0)
                if not indirizzo or not k.ReadProcessMemory(h, ctypes.c_void_p(indirizzo), buf, quanti, ctypes.byref(letti)):
                    return b""
                return buf.raw[:letti.value]
            def numero(indirizzo):
                b = leggi(indirizzo, 8)
                return int.from_bytes(b, "little") if len(b) == 8 else 0
            info = (ctypes.c_void_p * 6)()  # PROCESS_BASIC_INFORMATION: il secondo campo è l'indirizzo del PEB
            if n.NtQueryInformationProcess(h, 0, info, ctypes.sizeof(info), None) != 0 or not info[1]:
                return None
            parametri = numero(info[1] + 0x20)       # PEB.ProcessParameters
            blocco = numero(parametri + 0x80) if parametri else 0       # .Environment
            lungo = numero(parametri + 0x3F0) if parametri else 0       # .EnvironmentSize, in byte
            if not blocco or not 0 < lungo <= 4 * 1024 * 1024:
                return None
            for riga in leggi(blocco, lungo).decode("utf-16-le", "replace").split("\0"):
                if riga.startswith("HC_TERMINAL_ID="):
                    return riga[15:]
            return None
        finally:
            k.CloseHandle(h)
    except Exception:
        return None
'''

# Il file di sessione (cache/scheda/<sid>.json) ha un solo padrone, hooks/scheda_file.py di Arturo
# (revisione 22/11/2026, C1, #6421): SEGNA, NASCI e SCRIVI passano da lì, sulla macchina della sessione.
# La cartella del plugin la scrive hooks/session-start.sh in <config>/arturo/radice; da Git Bash su
# Windows arriva come /c/..., come in EREDITA di teletrasporto.py. Senza il plugin, o con un plugin di
# prima di togli_spostata, torna (None, motivo): niente scrittura di riserva qui dentro. Se radice indica una
# copia senza togli_spostata, vale la versione più nuova accanto che ce l'ha (HZ230).
SCHEDA_FILE = r'''
def scheda_file():
    import os, re, sys
    try:
        with open(os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude"),
                               "arturo", "radice"), encoding="utf-8") as fh:
            r = fh.read().strip()
    except OSError:
        r = ""
    if os.name == "nt" and re.match(r"^/[A-Za-z]/", r):
        r = r[1] + ":" + r[2:]
    def con_verbo(d):
        try:
            with open(os.path.join(d, "hooks", "scheda_file.py"), encoding="utf-8") as fh:
                return "def togli_spostata" in fh.read()
        except OSError:
            return False
    # Una sessione aperta col plugin di prima riscrive radice alla sua copia a ogni /clear (27/11/2026): con
    # una copia vecchia vale la versione più nuova accanto, nella cache dei plugin, che ha il verbo.
    if r and not con_verbo(r):
        su = os.path.dirname(r.rstrip("/\\"))
        try:
            vv = [v for v in os.listdir(su) if re.fullmatch(r"\d+(\.\d+)*", v)]
        except OSError:
            vv = []
        for v in sorted(vv, key=lambda v: [int(x) for x in v.split(".")], reverse=True):
            if con_verbo(os.path.join(su, v)):
                r = os.path.join(su, v)
                break
    h = os.path.join(r, "hooks")
    if r and os.path.isfile(os.path.join(h, "scheda_file.py")):
        sys.path.insert(0, h)
        try:
            import scheda_file as m
            if hasattr(m, "togli_spostata"):
                return m, ""
        except Exception:
            pass
    # la riga arriva alla persona: dice cosa succede, non il percorso di un file interno (#6926)
    if not r:
        return None, "Arturo non c'è su questa macchina: il progetto della sessione resta solo in Volta"
    return None, "Arturo su questa macchina è vecchio: aggiornalo per salvare il progetto della sessione"
'''

# L'elenco di `claude agents --json` dentro un'uscita: claude può scrivere un avviso prima del JSON, e
# quella riga in più faceva sparire tutte le sessioni della macchina. Si legge dal primo "[" che apre
# un elenco di oggetti; None se non c'è. Sta a parte perché entra nella SONDA e in NASCI, che girano
# sulla macchina da leggere, e serve anche qui.
ELENCO = r'''
def elenco(testo):
    import json
    testo = testo or ""
    i = testo.find("[")
    while i >= 0:
        try:
            v = json.JSONDecoder().raw_decode(testo, i)[0]
        except ValueError:
            v = None
        if isinstance(v, list) and all(isinstance(x, dict) for x in v):
            return v
        i = testo.find("[", i + 1)
    return None
'''
exec(ELENCO)

# La ricerca di claude, una sola per il mod (#5576, 14/11/2026): qui con exec, come ELENCO, e negli
# script che girano sulle macchine al posto di #CLAUDE#. Prima i gesti su questa macchina cercavano solo
# nel PATH, che sul Mac non ha ~/.local/bin quando Herdr parte dal Dock.
CERCA_CLAUDE = r'''
def completa_path():
    """Sui Mac herdr-core passa sé stesso a launchd e perde il PATH del suo LaunchAgent: i terminali e hc exec
    partono con /usr/bin:/bin:/usr/sbin:/sbin, e una sessione nata lì non trova node né claude (barra in basso
    spenta, hook in node fermi, 15/11/2026, #5728). Le cartelle di Homebrew e di ~/.local che esistono e mancano
    si aggiungono in coda: claude e ogni programma lanciato da qui le ereditano. Su Windows niente."""
    if os.name == "nt":
        return
    voci = [v for v in os.environ.get("PATH", "").split(os.pathsep) if v]
    nuove = [d for d in (os.path.expanduser("~/.local/bin"), os.path.expanduser("~/.local/node/bin"),
                         "/opt/homebrew/bin", "/opt/homebrew/sbin", "/usr/local/bin")
             if d not in voci and os.path.isdir(d)]
    if nuove:
        os.environ["PATH"] = os.pathsep.join(voci + nuove)


completa_path()


def trova_claude():
    """claude come lo trova il PATH, altrimenti dove lo mette l'installatore (~/.local/bin)."""
    fine = ".exe" if os.name == "nt" else ""
    return shutil.which("claude") or os.path.expanduser("~/.local/bin/claude" + fine)
'''
exec(CERCA_CLAUDE)

# Gira sulla macchina da leggere (anche con hc exec, passata in base64). Stampa un JSON:
# {"claude": percorso o null, "sessioni": [...]} con progetto e ultime parole letti dai file di Claude,
# oppure {"errore"} se claude agents non dà l'elenco: la macchina è irraggiungibile, non vuota.
# Chi la lancia mette davanti T, i secondi che ha: claude agents non aspetta oltre.
# Documenti appeso (18/11/2026, sul Mac fisso): un dialogo dei permessi di macOS senza risposta fa scadere ogni
# accesso a Documenti dopo circa 20-40 s con EINTR ("Interrupted system call"), ssh compreso. Una nascita
# aspettava 42 s e poi falliva con "Can't read the current directory". La prova legge la cartella con un
# tetto: torna il motivo se è appesa, None se risponde (o se non è macOS, o se la cartella non c'è).
# Niente os.path.isdir prima (#6111, 19/11/2026): su una cartella dentro Documenti appeso aspetta come ls,
# poi dà False, e la prova diceva "risponde". La cartella che non c'è la dice ls, con un errore che non è EINTR.
PERMESSO = r'''
def cartella_appesa(cartella, tetto=5):
    if sys.platform != "darwin" or not cartella:
        return None
    try:
        r = subprocess.run(["ls", "-A", cartella], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                           errors="replace", stdin=subprocess.DEVNULL, timeout=tetto)
    except subprocess.TimeoutExpired:
        return "oltre %d s" % tetto
    except OSError:
        return None
    return "Interrupted system call" if "Interrupted system call" in (r.stderr or "") else None
'''

SONDA = r'''
import glob, json, os, re, shutil, subprocess, sys, time
scade =time.time() + (T if "T" in globals() else 40)
fine = ".exe" if os.name == "nt" else ""
#CLAUDE#
cl = trova_claude()
if not os.path.exists(cl):
    print(json.dumps({"claude": None, "sessioni": []})); raise SystemExit
radice = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
# La lettura condivisa (step 6 del piano di revisione, #5583, 18/11/2026): con tre Volta aperte ogni macchina
# era letta tre volte a giro, e tre sonde insieme riscrivevano volta-lavori, titolo e volta-letture.json.
# Ora una lettura sola per volta, sotto il blocco, e l'esito resta in volta-lettura.json. Chi lo chiama
# mette davanti C, l'età in secondi che accetta: il giro di un'altra Volta accetta l'esito di un'altra
# lettura di meno di C secondi, e così la sonda non rilegge. Senza C (la lettura di questa macchina, un
# gesto) si legge sempre; se un'altra lettura è in corso la si aspetta, poi si legge.
# Il blocco è un lock del sistema su un file (flock, msvcrt.locking su Windows), dal 19/11/2026 (#6112):
# prima era una cartella, e dopo il kill di una sonda restava fino a 50 s; il lock lo toglie il sistema
# quando il processo muore. Il file resta: toglierlo farebbe prendere a due sonde due lock diversi.
flet = os.path.join(radice, "cache", "volta-lettura.json")
fblocco = flet + ".lock"
eta = globals().get("C") or 0
def condivisa():
    try:
        with open(flet, encoding="utf-8") as fh:
            c = json.load(fh)
        return c["uscita"] if isinstance(c["uscita"], dict) and 0 <= time.time() - c["inizio"] <= eta else None
    except (OSError, ValueError, KeyError, TypeError):
        return None
def dalla_condivisa():
    u = condivisa() if eta else None
    if u:
        print(json.dumps(dict(u, condivisa=True))); raise SystemExit
def prendi(fd):
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
def libera():
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, 0)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        os.close(fd)
    except OSError:
        pass
preso = False
try:
    os.makedirs(os.path.dirname(flet), exist_ok=True)
    fd = os.open(fblocco, os.O_CREAT | os.O_RDWR, 0o600)
except OSError:
    fd = None  # una cartella che non si scrive: si legge senza blocco e senza esito condiviso
while fd is not None and not preso:
    try:
        prendi(fd)
        preso = True
    except OSError:
        if time.time() > scade - 3:
            break  # il blocco non si libera in tempo: si legge senza
        time.sleep(0.1)
    dalla_condivisa()  # una lettura giovane, anche scritta mentre si aspettava il blocco
inizio = time.time()
# Senza --all claude agents nasconde le sessioni in background fermate (stopped) e quelle in errore
# (failed): Volta non le mostrerebbe, e Riavvia non comparirebbe mai (#5203). Delle chiuse tiene quelle
# nate negli ultimi CHIUSE_GIORNI giorni; un Claude senza --all dà l'elenco di prima.
CHIUSE_GIORNI = 3
CHIUSE = ("done", "stopped", "failed", "crashed")
#ELENCO#
guasto = [""]
def finisci(p, attesa):
    """Uscite di `p` entro `attesa` secondi. Su Windows claude può essere un .cmd (npm): kill() chiude cmd.exe, il
    figlio tiene aperte le uscite e la lettura restava ferma oltre il tetto (HZ69 su Windows, #5548)."""
    try:
        return p.communicate(timeout=attesa)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p.kill()
        p.wait()  # non communicate(): aspetterebbe chi tiene ancora aperte le uscite
        raise
def agenti(extra):
    try:
        p = subprocess.Popen([cl, "agents", "--json"] + extra, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
        uscite = finisci(p, max(2, min(40, scade - time.time())))
        r = subprocess.CompletedProcess(p.args, p.returncode, *uscite)
    except subprocess.TimeoutExpired:
        guasto[0] = "claude agents non ha risposto in tempo"
        return None
    if r.returncode != 0:
        righe = [x.strip() for x in ((r.stderr or "") + "\n" + (r.stdout or "")).splitlines() if x.strip()]
        guasto[0] = "claude agents: " + (righe[0][:140] if righe else "uscita %d" % r.returncode)
        return None
    if not (r.stdout or "").strip():
        return []
    v = elenco(r.stdout)
    if v is None:
        guasto[0] = "claude agents: risposta senza elenco"
    return v
#AGENTI#
if sessioni is None:
    sessioni = agenti([])
if sessioni is None:
    # un elenco che non si legge non è un elenco vuoto: chi chiama tiene le righe dell'ultima lettura
    print(json.dumps({"errore": guasto[0] or "claude agents non risponde"})); raise SystemExit
tutte = list(sessioni)
soglia = (time.time() - CHIUSE_GIORNI * 86400) * 1000
def usata(s):
    # Nata da più di CHIUSE_GIORNI giorni ma usata da poco: il servizio di Claude ritira da solo una
    # sessione ferma da un'ora (#5495) e la lascia "done", anche se è nata una settimana fa. Conta
    # l'ultima scrittura della trascrizione.
    if (s.get("startedAt") or 0) >= soglia:
        return True
    sid = s.get("sessionId")
    if not (isinstance(sid, str) and re.fullmatch(r"[0-9A-Za-z-]{4,64}", sid)):
        return False
    # Prima la cartella che Claude Code fa dal cwd, poi il glob su tutte (12/12/2026): un glob per
    # sessione chiusa costava mezzo secondo a giro con 600 cartelle in projects.
    f = [os.path.join(radice, "projects", re.sub(r"[^A-Za-z0-9]", "-", str(s.get("cwd") or "")), sid + ".jsonl")]
    if not os.path.isfile(f[0]):
        f = glob.glob(os.path.join(radice, "projects", "*", sid + ".jsonl"))
    try:
        return bool(f) and max(os.path.getmtime(x) for x in f) * 1000 >= soglia
    except OSError:
        return False
sessioni = [s for s in sessioni if s.get("kind") != "background" or (s.get("state") or s.get("status")) not in CHIUSE
            or usata(s)]
def testo(c):
    if isinstance(c, str):
        return c
    if not isinstance(c, list):
        return ""  # content null in una riga: prima un TypeError fermava la sonda di tutta la macchina (12/12/2026)
    return " ".join(str(b.get("text") or "") for b in c if isinstance(b, dict) and b.get("type") == "text")
#TERMINALE#
# Il registro per lavoro (cache/volta-lavori/<lavoro>.json): progetto e nome restano col lavoro. La scheda
# e il titolo di Arturo portano il sessionId, che /clear e la rotazione cambiano: la scheda nuova riparte
# dalla cartella, e tutte le sessioni finivano sotto "ClaudeCode" (revisione dell'11/11/2026). Il lavoro
# è l'id della sessione in background, che resta quello della nascita, o il pid di un'interattiva.
# Una fonte forte vale e aggiorna il registro; la fonte debole ("cartella", o nessuna scheda) cede al
# registro; senza registro il nome della cartella base o della casa non è un progetto: resta vuoto.
FORTI = ("persona", "inizio", "volta", "teletrasporto", "file", "modello")
DECISE = ("persona", "inizio", "volta", "teletrasporto")
LAVORI_GIORNI = 14
lavori = os.path.join(radice, "cache", "volta-lavori")
casa = os.path.expanduser("~")
base = None
try:  # la base dei progetti come la legge NASCI: arturo.json di Volta
    with open(os.path.join(os.environ.get("HERDR_APP_HOME") or os.path.join(casa, ".config", "herdr-app"), "arturo.json"), encoding="utf-8") as fh:
        base = json.load(fh).get("base")
except (OSError, ValueError, AttributeError):
    pass
if not isinstance(base, str) or not base:
    base = os.environ.get("PROJECTS_BASE") or os.path.join(casa, "Documents", "ClaudeCode")
basi = {os.path.basename(os.path.normpath(os.path.expanduser(x))).lower() for x in (base, casa)}
# Le aree della cartella dei progetti (#7665): la persona può dividere i progetti in aree ("lavoro/clienti"),
# scritte in <cartella di Claude>/data/progetti/cartelle.json, lo stesso elenco che legge Arturo (hooks/radici.py).
# Un'area, un suo pezzo ("lavoro") e un progetto con più cartelle tengono progetti e non lo sono. Vale il
# percorso, non il nome: "gare" può essere un'area e anche un progetto. Senza elenco l'insieme è vuoto.
def leggi_aree():
    try:
        with open(os.path.join(radice, "data", "progetti", "cartelle.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        rel, gruppi = set(), {}
        for a in d.get("aree") or []:
            pezzi = [x for x in str(a.get("id") if isinstance(a, dict) else a).split("/") if x]
            rel |= {"/".join(pezzi[:n]) for n in range(1, len(pezzi) + 1)}
        for n, v in (d.get("cartelle") or {}).items():
            gruppi.setdefault((v.get("area"), v.get("progetto") or n), []).append(n)
        rel |= {"%s/%s" % k for k, v in gruppi.items() if len(v) > 1 and k[0] in rel}
    except (OSError, ValueError, AttributeError, TypeError):
        return set()
    sotto = os.path.expanduser(base)
    fuori = set()
    for r in rel:
        p = os.path.join(sotto, *r.split("/"))
        fuori |= {os.path.normcase(os.path.normpath(p)), os.path.normcase(os.path.realpath(p))}
    return fuori
aree = leggi_aree()
def in_area(cwd):
    if not aree or not isinstance(cwd, str) or not cwd:
        return False
    return os.path.normcase(os.path.normpath(cwd)) in aree or os.path.normcase(os.path.realpath(cwd)) in aree
def lavoro_di(s):
    if not s.get("sessionId"):
        return None
    k = s.get("id") if s.get("kind") == "background" else ("pid-%d" % s["pid"] if isinstance(s.get("pid"), int) else None)
    return k if isinstance(k, str) and re.fullmatch(r"[0-9A-Za-z-]{4,64}", k) else None
def leggi(f):
    try:
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}
def scrivi(f, d):
    try:  # un registro che non si scrive non ferma l'elenco
        os.makedirs(os.path.dirname(f), exist_ok=True)
        tmp = "%s.%d.tmp" % (f, os.getpid())
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
        os.replace(tmp, f)
    except OSError:
        pass
# I lanci di claude -p e dell'Agent SDK (28/12/2026): una sessione che prova dei kit ne apre nove insieme, e
# claude agents li dà come interattive in cartelle temporanee. Nessuno ci scrive e non si agganciano: fuori
# dall'elenco. Li dice `entrypoint` in sessions/<pid>.json ("sdk-cli", "sdk-py", "sdk-ts"). Senza file la riga resta.
def comandata(s):
    if s.get("kind") == "background" or type(s.get("pid")) is not int:
        return False
    return str(leggi(os.path.join(radice, "sessions", "%d.json" % s["pid"])).get("entrypoint") or "").startswith("sdk-")
sessioni = [s for s in sessioni if not comandata(s)]
# I giudizi dei permessi (Fase 2 del piano dell'Orchestratore, 20/11/2026): hooks/giudice-permessi.py della
# config scrive una riga per permesso in cache/giudizi/<sessionId>.jsonl. Da oggi: quanti sì, quanti in tutto,
# gli ultimi GIUDIZI_SI sì e l'ultimo giudizio. Si leggono solo gli ultimi 64 KB; i tetti li mette giudizi_riga().
# GIUDIZI_SI è APPROVATI_MAX di sessioni.js (22/11/2026): con tre sì per sessione il gruppo "Approvati da Arturo"
# dell'Orchestratore perdeva i sì di prima di una sessione che ne aveva avuti molti.
GIUDIZI_SI = 20
def giudizi_di(f):
    try:
        with open(f, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 65536))
            rr = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    oggi = time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1))
    vv = []
    for r in rr:
        try:
            v = json.loads(r)
        except ValueError:
            continue
        if isinstance(v, dict) and isinstance(v.get("quando"), (int, float)) and v["quando"] >= oggi:
            vv.append(v)
    if not vv:
        return None
    si = [v for v in vv if v.get("decisione") == "si"]
    corta = lambda v: {k: (str(v.get(k) or "")[:200] if k != "quando" else v["quando"]) for k in ("quando", "decisione", "riga", "motivo")}  # noqa: E731
    return {"si": len(si), "tutti": len(vv), "ultimi": [corta(v) for v in si[-GIUDIZI_SI:]], "ultimo": corta(vv[-1])}
# Le code delle trascrizioni (#5489): ogni 30 secondi la sonda rileggeva fino a 3 MB per sessione, 38 MB
# a giro. Ora tiene per sessione il file, il punto fin dove ha letto (la fine dell'ultima riga intera) e
# lo stato del calcolo a quel punto: un file fermo non si rilegge, uno cresciuto si legge dal punto.
# Un file più corto, un altro file o un'altra identità (ino) ripartono dagli ultimi CODA_MAX byte.
CODA_MAX = 3000000
fletture = os.path.join(radice, "cache", "volta-letture.json")
letture = leggi(fletture)
letture = letture if isinstance(letture, dict) else {}
prima_letture = json.dumps(letture, sort_keys=True)
VUOTO = {"risposta": "", "azione": "", "ultimo": "", "interazione": "", "coda": "", "chi": "", "fineFatta": False, "persona": "", "errore": None, "fineErrata": "", "riuscita": "", "nomeDato": "", "aperto": False, "lavoraIn": "", "ramo": ""}
def errore_api(d):
    # La ripresa da sola (#5882): un turno finito col limite d'uso (rate_limit, con l'ora di sblocco) o con
    # la connessione persa (server_error). Il login scaduto (authentication_failed, 22/11/2026) non riparte da
    # solo: il tipo "login" porta la sessione fra gli errori dell'Orchestratore, che aspettano la persona.
    e = d.get("error")
    if e == "authentication_failed":
        return {"tipo": "login", "quando": d.get("timestamp") or "", "sblocco": None}
    if e not in ("rate_limit", "server_error"):
        return None
    r = d.get("apiErrorParams")
    r = r.get("rate_limit_info") if isinstance(r, dict) else None
    r = r if isinstance(r, dict) else d.get("quotaLimits")
    t = r.get("resetsAt") if isinstance(r, dict) else None
    return {"tipo": "limite" if e == "rate_limit" else "connessione", "quando": d.get("timestamp") or "",
            "sblocco": t if isinstance(t, (int, float)) else None}
def interrotto(tx):
    # Esc o un rifiuto della persona: quel turno è finito perché l'ha voluto lei
    return "[Request interrupted by user" in tx or "The user doesn't want to" in tx
def passa(st, righe):
    # Per le fasi di Volta (#5366): `interazione` è l'ora dell'ultimo messaggio vero (della persona o di
    # Claude, non le righe di sistema), `coda` la fine dell'ultimo testo di Claude, `chi` chi ha parlato
    # per ultimo ("claude" a turno chiuso con un testo, "azione" se l'ultima cosa è un comando, "persona"
    # per un messaggio senza risposta), `fineFatta` se l'ultimo messaggio della persona è /fine.
    # `persona` (#5633, 17/11/2026): l'ora dell'ultimo messaggio della persona che non è /fine, senza i
    # messaggi di un'altra sessione. Dopo l'ora di un congedo vuol dire che qualcuno l'ha riaperta.
    # `errore` (#5882): il turno è finito con un errore da cui si riparte (errore_api), finché non arriva
    # un messaggio vero; `riuscita` l'ora dell'ultimo messaggio di Claude che non è un errore.
    # `fineErrata` (#7506, 12/12/2026): l'ora di un errore API di qualsiasi tipo che ha chiuso il turno, vuota dopo un
    # messaggio vero. `errore` ne conosce tre, quelli che guidano la ripresa: con gli altri un /fine caduto valeva salvato.
    # `nomeDato` (#6245, 21/11/2026): l'ultimo nome dato a mano, con --name o /rename. Claude Code lo scrive
    # in un record custom-title; il nome che inventa da sé sta solo in agent-name. Una prova si riconosce da
    # questo nome: un nome inventato che comincia per "prova-" (una cartella prova, un compito "prova…")
    # non è una prova, e Volta la chiudeva senza /fine.
    # `lavoraIn` e `ramo` (#7115, 25/12/2026): la cartella e il ramo di git dell'ultima riga. Il cwd di claude agents
    # è quello di partenza, uguale per tutte le sessioni di un progetto. "HEAD" vuol dire senza un ramo.
    # `aperto` (#7537, 14/12/2026): il turno non è finito, cioè l'ultima cosa è un messaggio senza risposta, un
    # comando o il suo esito. Se il processo muore lì, la sessione riaperta resta muta (muta_da). Claude Code
    # segna quel turno con "No response requested.", ma lo scrive sul disco solo col messaggio dopo (66 casi su
    # 66 in 30 giorni): come segnale arriva tardi, e qui la riga si salta.
    for l in righe:
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if not isinstance(d, dict):  # una riga tagliata a metà può essere un numero o una stringa
            continue
        if d.get("type") == "custom-title":
            st["nomeDato"] = str(d.get("customTitle") or "")[:80]
            continue
        st["ultimo"] = d.get("timestamp", st["ultimo"])
        if isinstance(d.get("cwd"), str) and not d.get("isSidechain"):
            st["lavoraIn"], r = d["cwd"][:300], d.get("gitBranch")
            st["ramo"] = r[:120] if isinstance(r, str) and r != "HEAD" else ""
        m = d.get("message") or {}
        if not isinstance(m, dict):
            continue
        if d.get("type") == "assistant" and m.get("model") == "<synthetic>" and testo(m.get("content") or "").strip() == "No response requested.":
            continue
        if d.get("type") == "assistant":
            st["aperto"] = not d.get("isApiErrorMessage") and m.get("stop_reason") not in ("end_turn", "stop_sequence", "refusal")
            st["errore"] = errore_api(d) if d.get("isApiErrorMessage") else None
            st["fineErrata"] = str(d.get("timestamp") or "senza ora") if d.get("isApiErrorMessage") else ""
            if not d.get("isApiErrorMessage"):
                st["riuscita"] = d.get("timestamp", st["riuscita"])
            for b in m.get("content", []) or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    tx = b["text"].strip()
                    # tagliata a una parola intera, col segno: l'Anteprima di Volta la mostra (#5240)
                    st["risposta"] = tx if len(tx) <= 400 else tx[:400].rsplit(None, 1)[0] + "\u2026"
                    st["coda"] = tx[-300:]
                    st["chi"], st["interazione"] = "claude", d.get("timestamp", st["interazione"])
                elif b.get("type") == "tool_use":
                    i = b.get("input") or {}
                    st["azione"] = b.get("name", "") + ": " + str(i.get("description") or i.get("command") or i.get("file_path") or "")[:150]
                    st["chi"], st["interazione"] = "azione", d.get("timestamp", st["interazione"])
        elif d.get("type") == "user" and not d.get("isMeta"):
            c = m.get("content")
            if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                st["interazione"] = d.get("timestamp", st["interazione"])  # l'esito di un comando: Claude lavora ancora
                st["aperto"] = not interrotto(json.dumps(c, ensure_ascii=False))
                continue
            tx = testo(c).strip()
            if not tx or tx.startswith(("<local-command", "<system-reminder>", "Caveat:", "<task-notification>")):
                continue
            st["chi"], st["interazione"], st["coda"], st["errore"] = "persona", d.get("timestamp", st["interazione"]), "", None
            st["fineErrata"] = ""
            st["aperto"] = not interrotto(tx)
            # con Arturo come plugin il comando arriva come /arturo:fine (#7598)
            st["fineFatta"] = bool(re.match(r"\s*(<command-message>[^<]*</command-message>\s*)?(<command-name>)?/(?:arturo:)?fine\b", tx))
            if not st["fineFatta"] and not tx.startswith(("Another Claude session sent a message", "<agent-message")):
                st["persona"] = d.get("timestamp", st["persona"])
PRIMO_MAX = 262144
PRIMO_REGOLA = 2  # cambia quando cambia cosa si salta: le letture vecchie si rifanno
def primo_di(v, f, info):
    # `primo` (#6400, 26/11/2026): il primo messaggio della persona nella trascrizione, cioè il compito della
    # sessione ("/inizio x -- #6400 ..."). Il capo non fa nascere un lead su un task il cui #id compare qui.
    # Dopo /clear o una rotazione la trascrizione è nuova e il primo messaggio è il compito nuovo. Si legge
    # dalla testa una volta per file: trovato, o file oltre PRIMO_MAX senza un messaggio, resta nel registro.
    if v.get("regola") == PRIMO_REGOLA and v.get("file") == f and v.get("ino") == info.st_ino and isinstance(v.get("primo"), str):
        return v["primo"], True
    try:
        with open(f, "rb") as fh:
            dati = fh.read(PRIMO_MAX)
    except OSError:
        return "", False
    fine = dati.rfind(b"\n")
    for l in (dati[:fine + 1].decode("utf-8", "replace").splitlines() if fine >= 0 else []):
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("type") != "user" or d.get("isMeta"):
            continue
        c = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) else None
        if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            continue
        tx = testo(c or "").strip()
        if not tx or tx.startswith(("<local-command", "<system-reminder>", "Caveat:", "<task-notification>")):
            continue
        # dopo /clear la trascrizione nuova comincia col comando stesso: il compito è il messaggio dopo
        if re.search(r"<command-name>/(clear|compact)</command-name>", tx):
            continue
        return tx[:400], True
    return "", info.st_size > PRIMO_MAX
def coda_di(sid, viva=False):
    """I campi della coda della trascrizione di `sid`, o None senza trascrizione."""
    prima = letture.get(sid) if isinstance(letture.get(sid), dict) else {}
    testa = prima.get("testa") if isinstance(prima.get("testa"), dict) else {}
    st = coda_sola(sid, viva)
    v = letture.get(sid)
    if st is None or not isinstance(v, dict):
        return st
    try:
        info = os.stat(v["file"])
    except (OSError, KeyError, TypeError):
        return st
    primo, fermo = primo_di(testa, v["file"], info)
    if fermo:
        v["testa"] = {"file": v["file"], "ino": info.st_ino, "primo": primo, "regola": PRIMO_REGOLA}
    st["primo"] = primo
    return st
# La stessa conversazione può avere due trascrizioni (#7506, 12/12/2026): una ripresa dalla cartella base la copia
# e lascia l'originale. Vale la più recente. Una sessione col processo e il file fermo rifà la ricerca al più
# ogni COPIE_S secondi: il glob su tutte le cartelle a ogni giro costava mezzo secondo.
COPIE_S = 150
def data_di(f):
    try:
        return os.path.getmtime(f)
    except OSError:
        return 0
def coda_sola(sid, viva=False):
    v = letture.get(sid) if isinstance(letture.get(sid), dict) else {}
    f = v.get("file") if isinstance(v.get("file"), str) and os.path.basename(v["file"]) == sid + ".jsonl" else None
    cercata = v.get("cercata") if isinstance(v.get("cercata"), (int, float)) else 0
    manca = not f or not os.path.exists(f)
    if manca or (viva and time.time() - cercata >= COPIE_S and os.path.getsize(f) == v.get("pos")):
        g = glob.glob(os.path.join(radice, "projects", "*", sid + ".jsonl"))
        f = max(g, key=data_di) if g else None
        cercata = v["cercata"] = time.time()
    if not f:
        letture.pop(sid, None)
        return None
    try:
        info = os.stat(f)
    except OSError:
        return None
    pos, stato_v = v.get("pos"), v.get("stato")
    if v.get("file") == f and v.get("ino") == info.st_ino and isinstance(pos, int) and 0 <= pos <= info.st_size \
            and isinstance(stato_v, dict) and set(stato_v) == set(VUOTO):
        if pos == info.st_size:
            return dict(stato_v)
        da, taglio, base = pos, False, dict(stato_v)
    else:
        da = max(0, info.st_size - CODA_MAX)
        taglio, base = da > 0, dict(VUOTO)
    try:
        with open(f, "rb") as fh:
            fh.seek(da)
            dati = fh.read()
    except OSError:
        return None
    fine = dati.rfind(b"\n")
    righe = dati[:fine + 1].decode("utf-8", "replace").splitlines() if fine >= 0 else []
    if taglio:
        righe = righe[1:]  # la prima riga dopo il taglio è a metà
    passa(base, righe)
    letture[sid] = {"file": f, "ino": info.st_ino, "pos": da + fine + 1 if fine >= 0 else da, "stato": base, "cercata": cercata}
    # un pezzo dopo l'ultimo a capo (una riga che si sta scrivendo) conta adesso, ma non entra nel registro
    out = dict(base)
    resto = dati[fine + 1:]
    if resto.strip() and not (taglio and fine < 0):
        passa(out, [resto.decode("utf-8", "replace")])
    return out
# La trascrizione vera di una sessione senza processo (#7536, 14/12/2026). Dopo una rotazione o /clear la
# conversazione ha un sessionId nuovo, ma a processo spento claude agents torna a quello di nascita: la coda era
# quella di giorni prima, /fine non si vedeva, e la chiusura automatica ha mandato 14 congedi alla stessa
# sessione. Quello vero è resumeSessionId di jobs/<id>/state.json: vale se la sua trascrizione è più nuova e se
# non è di un'altra sessione elencata (una copia).
elencate = {x for s in sessioni for x in (s.get("id"), s.get("sessionId"))}
def scritta(x):
    g = glob.glob(os.path.join(radice, "projects", "*", x + ".jsonl"))
    return max(map(data_di, g), default=0)  # di due copie vale la più recente (#7506)
def vera(s, sid):
    if s.get("pid") or s.get("kind") != "background" or not isinstance(s.get("id"), str):
        return sid
    r = leggi(os.path.join(radice, "jobs", s["id"], "state.json")).get("resumeSessionId")
    if r == sid or r in elencate or not re.fullmatch(r"[0-9A-Za-z-]{4,64}", r if isinstance(r, str) else ""):
        return sid
    try:
        return r if scritta(r) > scritta(sid) else sid
    except OSError:
        return sid
# Una sessione fermata apposta (claude stop: Ferma, il congedo, Sposta) e poi riaperta non riparte da sola (#7537).
# Lo dice il registro del servizio: "bg settled <id> (killed)" è uno stop, "(crashed)" un processo caduto.
def fermata_a_mano(k, quando):
    try:
        with open(os.path.join(radice, "daemon.log"), "rb") as fh:
            fh.seek(max(0, os.fstat(fh.fileno()).st_size - 400000))
            righe = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return False
    ev = [r for r in righe if re.search(r"bg (settled|claimed-spare) %s \(" % re.escape(str(k)), r) and r[1:20] <= quando[:19]]
    if ev and "claimed-spare" in ev[-1]:
        ev.pop()  # la riapertura stessa
    return bool(ev) and "(killed)" in ev[-1]
# L'ora (ISO UTC) da cui una sessione è muta (#7537), o None: il turno è rimasto aperto, il processo è nato dopo
# l'ultimo messaggio (startedAt è fisso per processo) e adesso è inattivo. Una ripresa da Claude Code stesso, che
# dopo un processo caduto riparte da sola, è al lavoro o ha già messaggi più nuovi del processo.
def muta_da(s, st):
    nato = s.get("startedAt")
    if not st.get("aperto") or s.get("status") != "idle" or not isinstance(nato, (int, float)) or nato <= 0:
        return None
    ora = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(nato / 1000)) + ".%03dZ" % (nato % 1000)
    return ora if st.get("interazione") and ora > st["interazione"] else None
viste = set()
# il terminale di Herdr delle sole interattive, con un solo ps per tutto il giro (#7034)
terminali = terminali_di([s.get("pid") for s in sessioni if s.get("kind") != "background"])
for s in sessioni:
    sid = s.get("sessionId") or "-"
    k = lavoro_di(s)
    reg = leggi(os.path.join(lavori, k + ".json")) if k else {}
    # Un pid torna libero: dopo un riavvio un'interattiva nuova può avere il pid di una sessione chiusa a
    # macchina spenta, e la voce rimasta le dava progetto e nome dell'altra (rev-5/12 n.9). La voce scritta
    # prima che il processo nascesse (startedAt di claude agents, fisso per processo anche dopo /clear) non è sua.
    nato = s.get("startedAt")
    if k and k.startswith("pid-") and isinstance(nato, (int, float)) and nato > 0 and reg and not (
            isinstance(reg.get("quando"), (int, float)) and reg["quando"] * 1000 >= nato):
        reg = {}
    nuovo = {x: reg[x] for x in ("progetto", "fonte", "titolo") if isinstance(reg.get(x), str) and reg[x].strip()}
    s["progetto"] = None
    s["daIniziare"] = None
    s["spostata"] = False
    fonte = None
    try:  # il progetto lo scrive hooks/scheda-terminale.py di Arturo; senza Arturo resta vuoto
        with open(os.path.join(radice, "cache", "scheda", sid + ".json"), encoding="utf-8") as fh:
            scheda = json.load(fh)
        p, fonte = scheda.get("progetto"), scheda.get("fonte")
        s["spostata"] = bool(scheda.get("spostata"))
        if isinstance(p, str) and p.strip():
            s["progetto"] = p.strip()[:60]
            # spostata dalla persona in un progetto e non ancora ripartita da /inizio (#5465): Volta lo
            # scrive appena è ferma. Una scheda senza il campo (spostata prima) non dà niente.
            if fonte == "persona" and scheda.get("inizio") is False:
                s["daIniziare"] = s["progetto"]
    except (OSError, ValueError, AttributeError):
        pass
    # Il progetto dedotto dal contenuto (hooks/titolo-sessione.py, 14/11/2026): vale più di un file scritto
    # e della cartella, meno di una scelta (persona, /inizio, Volta, teletrasporto). Una sessione aperta per un
    # progetto scriveva il codice di un altro, e una richiesta libera nella base non aveva progetto.
    if fonte not in DECISE:
        try:
            with open(os.path.join(radice, "cache", "titolo", sid + ".json"), encoding="utf-8") as fh:
                pm = json.load(fh).get("progetto")
            if isinstance(pm, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", pm.strip()):
                s["progetto"], fonte = pm.strip(), "modello"
        except (OSError, ValueError, AttributeError):
            pass
    if s["progetto"] and fonte in FORTI:
        nuovo.update(progetto=s["progetto"], fonte=fonte)
    elif fonte in (None, "", "cartella"):
        if nuovo.get("progetto"):
            s["progetto"] = nuovo["progetto"].strip()[:60]
        elif s["progetto"] and s["progetto"].lower() in basi:
            s["progetto"] = None
        elif s["progetto"] and in_area(s.get("cwd")):
            s["progetto"] = None
    # Un'interattiva partita nella shell di una scheda di Herdr porta nell'ambiente il nome di quel
    # terminale: Volta la porta davanti col clic invece di rimandare a "un Terminale" (11/11/2026).
    s["terminale"] = None
    if s.get("kind") != "background" and isinstance(s.get("pid"), int):
        s["terminale"] = terminali.get(s["pid"])
    s["titolo"] = None
    s["sintesi"] = None
    s["daPortare"] = None
    scritto = False
    ftit = os.path.join(radice, "cache", "titolo", sid + ".json")
    try:  # il titolo lo scrive hooks/titolo-sessione.py di Arturo a fine turno; senza resta vuoto
        with open(ftit, encoding="utf-8") as fh:
            tit = json.load(fh)
        t = tit.get("titolo")
        # la sintesi: cosa succede adesso, al più 5 parole (titolo-sessione.py, 12/11/2026), per la testata
        si = tit.get("sintesi")
        if isinstance(si, str) and si.strip():
            s["sintesi"] = " ".join(si.split()[:5])[:60]
        if isinstance(t, str) and t.strip():
            s["titolo"] = t.strip()[:80]
            scritto = tit.get("fonte") == "persona"
            # un nome scritto dalla persona che Claude Code non ha ancora: Volta lo porta con /rename
            if tit.get("fonte") == "persona" and not tit.get("portato"):
                s["daPortare"] = s["titolo"]
    except (OSError, ValueError, AttributeError):
        pass
    if scritto:
        nuovo["titolo"] = s["titolo"]
    elif nuovo.get("titolo") and reg.get("sessionId") != sid:
        # il lavoro ha cambiato sessionId (/clear, rotazione): il nome dato dalla persona passa al file
        # del sessionId nuovo, già "portato", così Volta non riscrive /rename e Rinomina lo toglie come prima
        s["titolo"] = nuovo["titolo"].strip()[:80]
        scrivi(ftit, {"titolo": s["titolo"], "fonte": "persona", "quando": time.time(), "peso": 0, "portato": True})
    else:
        nuovo.pop("titolo", None)  # stesso sessionId e nessun nome scritto: la persona l'ha tolto
    if k:
        nuovo["sessionId"] = sid
        if nuovo != {x: v for x, v in reg.items() if x != "quando"} and (len(nuovo) > 1 or reg):
            scrivi(os.path.join(lavori, k + ".json"), dict(nuovo, quando=time.time()))
    # La carta della Coda (#5719, 15/11/2026): la scrive hooks/carta-sessione.py della config quando
    # Claude chiude il turno chiedendo qualcosa alla persona, e la toglie al messaggio dopo. I tetti li
    # mette carta_di() di qua, sulla macchina che legge: nella SONDA resta una riga sola.
    s["carta"] = leggi(os.path.join(radice, "cache", "carte", sid + ".json")) or None
    # La ripartenza di /inizio (17/11/2026): la scrive scripts/ripartenza-scrivi.py della config, e la
    # vista Checklist la mostra con una casella e una nota per riga. I tetti li mette ripartenza_di().
    s["ripartenza"] = leggi(os.path.join(radice, "cache", "ripartenza", sid + ".json")) or None
    # i tentativi della ripresa da sola (#5882), scritti da RIPRESA: al più due per fermata
    s["ripresa"] = leggi(os.path.join(radice, "cache", "volta-ripresa", sid + ".json")) or None
    s["giudizi"] = giudizi_di(os.path.join(radice, "cache", "giudizi", sid + ".jsonl"))
    st = None
    if re.fullmatch(r"[0-9A-Za-z-]{4,64}", sid):
        v_ = vera(s, sid)
        viste.add(v_)
        st = coda_di(v_, bool(s.get("pid")))
    if st is None:
        continue
    muta = muta_da(s, st)
    st.pop("aperto", None)
    if muta and not fermata_a_mano(s.get("id"), muta):
        st["errore"] = {"tipo": "interrotta", "quando": muta, "sblocco": None}
    s.update(st)
# il registro delle code: solo le sessioni di questo giro, e lo si scrive solo se è cambiato
for k_ in [k_ for k_ in letture if k_ not in viste]:
    letture.pop(k_)
if json.dumps(letture, sort_keys=True) != prima_letture:
    scrivi(fletture, letture)
# La pulizia del registro: il pid di un'interattiva sparita torna libero per un altro processo, quindi la
# sua voce va via subito; quella di un lavoro che claude agents non elenca più dopo LAVORI_GIORNI giorni.
vivi = {lavoro_di(s) for s in tutte}
try:
    for n in os.listdir(lavori):
        f = os.path.join(lavori, n)
        if n.endswith(".json") and n[:-5] not in vivi and (n.startswith("pid-") or time.time() - os.path.getmtime(f) > LAVORI_GIORNI * 86400):
            os.remove(f)
except OSError:
    pass
# Un ricevitore del microfono morto male (kill -9, riavvio) lascia microfono.json e l'ingresso sul
# virtuale: ripara lo rimette. Gira solo se il file c'è, e un ponte vivo non lo tocca.
# La cartella di Volta come cacheVolta() di config.js: una finestra di prova (HERDR_APP_HOME fuori da
# ~/.config/herdr-app) tiene la sua sotto la sua cartella di Herdr e non tocca il ponte della vera (#5449).
app_vc = os.environ.get("HERDR_APP_HOME") or os.path.join(casa, ".config", "herdr-app")
di_prova = os.path.normcase(os.path.abspath(app_vc)) != os.path.normcase(os.path.abspath(os.path.join(casa, ".config", "herdr-app")))
vc = os.environ.get("VOLTA_CACHE") or (os.path.join(app_vc, "cache", "volta") if di_prova else os.path.join(casa, ".cache", "volta"))
mic = os.path.join(app_vc, "mods", "arturo", "volta_microfono.py")
if os.path.exists(os.path.join(vc, "microfono.json")) and os.path.exists(mic):
    try:
        subprocess.run([sys.executable, mic, "ripara"], capture_output=True, stdin=subprocess.DEVNULL, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass
# Le nascite che cadono (13/11/2026): con Documenti bloccato da macOS ogni sessione nuova di un Mac
# usciva in 10 s con "exit 1 before init", e Volta la faceva ripartire a ogni clic senza dire niente
# della macchina. I job stanno in <config>/jobs/<id>/state.json, fuori da Documenti: si leggono anche
# quando Documenti non risponde. Rotta = almeno NASCITE_CRASH crash "before init" su almeno due lavori
# negli ultimi NASCITE_MIN minuti, e nessun lavoro nato dopo l'ultimo crash che stia in piedi.
NASCITE_MIN = 30
NASCITE_CRASH = 3
CONGEDO_INTENTO = "/fine congedo da Volta"
lavori_dir = os.path.join(radice, "jobs")
def stato_lavoro(n):
    try:
        with open(os.path.join(lavori_dir, n, "state.json"), encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}
def nascite(ora=None):
    ora = ora or time.time()
    crash, nati = [], []
    try:
        nomi = os.listdir(lavori_dir)
    except OSError:
        return None
    for n in nomi:
        try:
            if ora - os.path.getmtime(os.path.join(lavori_dir, n, "state.json")) > NASCITE_MIN * 60:
                continue
        except OSError:
            continue
        d = stato_lavoro(n)
        perche = str(d.get("detail") or "")
        if d.get("state") in ("failed", "crashed") and "before init" in perche:
            m = re.search(r"(exit \d+|SIGKILL \(\d+\)) before init", perche)
            crash.append((str(d.get("updatedAt") or ""), n, m.group(0) if m else "before init"))
        elif d.get("state") not in ("failed", "crashed"):
            nati.append(str(d.get("createdAt") or ""))
    if len(crash) < NASCITE_CRASH or len({c[1] for c in crash}) < 2:
        return None
    crash.sort()
    if any(x > crash[-1][0] for x in nati):
        return None
    return {"rotta": True, "da": crash[0][0], "ultimo": crash[-1][0], "quante": len(crash), "motivo": crash[-1][2]}
# Un congedo rimasto a metà (13/11/2026): la sessione ripresa con /fine resta viva, o in errore, e il
# registro dei congedi l'ha persa. L'intento del lavoro dice che la persona l'aveva chiusa.
for s in sessioni:
    if s.get("kind") == "background" and isinstance(s.get("id"), str) and re.fullmatch(r"[0-9A-Za-z-]{4,64}", s["id"]):
        if str(stato_lavoro(s["id"]).get("intent") or "").startswith(CONGEDO_INTENTO):
            s["congedo"] = True
# solo ASCII: la console di Windows stampa in cp1252 e una freccia nel testo rompeva la riga
uscita = {"claude": cl, "sessioni": sessioni}
# il giudice dei permessi di questa macchina: spento dal file cache/giudice-spento (tasto G dell'Orchestratore).
# Il campo c'e solo dove l'hook esiste (#6217): senza hook nessuno giudica, e la riga Permessi non compare.
if os.path.exists(os.path.join(radice, "hooks", "giudice-permessi.py")):
    uscita["giudice"] = "spento" if os.path.exists(os.path.join(radice, "cache", "giudice-spento")) else "acceso"
# lo spazio libero della cartella home, in GB (7/12/2026: una macchina piena rifiutava ogni hc exec)
try:
    uscita["libero_gb"] = round(shutil.disk_usage(os.path.expanduser("~")).free / 1e9, 1)
except OSError:
    pass
rotta = nascite()
# Documenti appeso: al più una prova al minuto, e "da" resta l'ora della prima volta finché dura. Solo se i progetti
# o una sessione stanno lì: a chi li tiene altrove la prova apriva da sola il dialogo del permesso (#6897)
#PERMESSO#
documenti = os.path.join(casa, "Documents")
def in_documenti(p):
    return isinstance(p, str) and (os.path.normpath(os.path.expanduser(p)) + os.sep).startswith(documenti + os.sep)
fp = os.path.join(radice, "cache", "volta-permesso.json")
pr = {}
if any(in_documenti(p) for p in [base] + [s.get("cwd") for s in sessioni]):
    pr = leggi(fp)
    if time.time() - float(pr.get("quando") or 0) > 60:
        ap = cartella_appesa(documenti)
        pr = {"quando": time.time(), "appesa": ap, "da": (pr.get("da") or time.strftime("%Y-%m-%dT%H:%M:%S")) if ap else None}
        scrivi(fp, pr)
if pr.get("appesa"):
    rotta = {"rotta": True, "permesso": True, "da": pr.get("da"), "motivo": "Documenti non si legge: " + str(pr["appesa"])}
if rotta:
    uscita["nascita"] = rotta
if preso:  # l'esito per le altre Volta, poi via il blocco
    scrivi(flet, {"inizio": inizio, "uscita": uscita})
    libera()
print(json.dumps(uscita))
'''
SONDA = SONDA.replace("#TERMINALE#", TERMINALE.strip())
SONDA = SONDA.replace("#PERMESSO#", PERMESSO.strip())
SONDA = SONDA.replace("#ELENCO#", ELENCO.strip()).replace("#CLAUDE#", CERCA_CLAUDE.strip())
# La cache di claude agents entra solo nella lettura di questa macchina (#5946, 17/11/2026): verso le
# altre la SONDA viaggia in una riga di cmd.exe (8191 caratteri), e la cache la portava a 8100.
AGENTI_CACHE = r'''
# La cache di claude agents (#5946, 17/11/2026): claude agents costa 0,15-0,2 s (l'avvio di node) e
# teneva la lettura locale sopra 0,25 s. L'elenco viene dai file di stato dei lavori e delle sessioni
# e dal roster del servizio: se nessuno di quei file è cambiato, e nemmeno il programma claude,
# l'elenco di prima vale. Dei file conta il contenuto senza VOLATILI: una sessione che lavora riscrive
# detail, tokens e fan (i subagent) ogni pochi secondi, e con l'mtime la cache non serviva mai a un giro
# di 30 s. claude agents non mostra nessuno di quei campi. Prova del 17/11/2026 su una macchina: stessa
# chiave e uscita diversa 0 volte su 79 letture. Una voce con un pid che non c'è più, o più di
# AGENTI_MAX secondi, rileggono. Su Windows os.kill(pid, 0) termina il processo: lì il pid si guarda
# con OpenProcess e GetExitCodeProcess (#6507, 23/11/2026). Senza cache, con la RAM piena, claude agents
# costava 2,4-13 s e 310 MB a ogni giro di 10 s.
AGENTI_MAX = 120
VOLATILI = ("detail", "tokens", "fan", "linkScanOffset", "linkScanPath", "inFlight", "updatedAt", "statusUpdatedAt")
fag = os.path.join(radice, "cache", "volta-agenti.json")
def chiave_ag():
    import hashlib
    h = hashlib.sha1()
    for f in sorted(glob.glob(os.path.join(radice, "jobs", "*", "state.json")) + glob.glob(os.path.join(radice, "sessions", "*.json"))) + [os.path.join(radice, "daemon", "roster.json")]:
        try:
            with open(f, "rb") as fh:
                d = json.loads(fh.read())
            if isinstance(d, dict):
                d = {k: v for k, v in d.items() if k not in VOLATILI}
            h.update(f.encode("utf-8", "replace") + json.dumps(d, sort_keys=True).encode())
        except (OSError, ValueError):
            h.update(f.encode("utf-8", "replace") + b" ?")
    try:
        st = os.stat(cl)
        h.update(("%s %d %d" % (cl, st.st_mtime_ns, st.st_size)).encode("utf-8", "replace"))
    except OSError:
        pass
    return h.hexdigest()
def vivo(p):
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes as w
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = w.HANDLE
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
        h = k.OpenProcess(0x1000, False, p)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() == 5  # accesso negato: c'è, di un altro utente
        try:
            c = w.DWORD()
            return not k.GetExitCodeProcess(h, ctypes.byref(c)) or c.value == 259  # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(p, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass  # c'è, di un altro utente
    return True
def da_cache(k):
    try:
        with open(fag, encoding="utf-8") as fh:
            c = json.load(fh)
        v = c["sessioni"]
        ok = isinstance(v, list) and c["chiave"] == k and 0 <= time.time() - c["ora"] <= AGENTI_MAX
        return v if ok and all(vivo(s["pid"]) for s in v if type(s.get("pid")) is int and s["pid"] > 0) else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
k_ag = chiave_ag()
sessioni = da_cache(k_ag)
if sessioni is None:
    sessioni = agenti(["--all"])
    if sessioni is not None and chiave_ag() == k_ag:  # cambiato mentre leggevo: si rilegge
        try:
            os.makedirs(os.path.dirname(fag), exist_ok=True)
            tmp = "%s.%d.tmp" % (fag, os.getpid())
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"chiave": k_ag, "ora": time.time(), "sessioni": sessioni}, fh)
            os.replace(tmp, fag)
        except OSError:
            pass
'''
SONDA_REMOTA = SONDA.replace("#AGENTI#", 'sessioni = agenti(["--all"])')
SONDA = SONDA.replace("#AGENTI#", AGENTI_CACHE.strip())


def senza_commenti(codice):
    """Il codice senza le righe di solo commento: la sonda verso un'altra macchina viaggia in una riga
    di cmd.exe (8191 caratteri), e i commenti ne prendevano quasi metà (13/11/2026). Un # dentro una
    riga di codice resta: si tolgono solo le righe che cominciano con #. Dal 17/11/2026 (#5489, la
    lettura incrementale portava la riga a 8075) va via anche il commento in fondo a una riga di codice,
    trovato da tokenize: un # dentro una stringa resta. Dal 24/12/2026 (#7492, NASCI era a 8122) va via anche la
    stringa che spiega una funzione, se sotto c'è altro codice."""
    righe = codice.split("\n")
    try:
        tutti = list(tokenize.generate_tokens(io.StringIO(codice).readline))
        for i, t in enumerate(tutti):
            if t.type == tokenize.STRING and tutti[i - 1].type == tokenize.INDENT and tutti[i + 1].type == tokenize.NEWLINE:
                poi = next(x for x in tutti[i + 2:] if x.type not in (tokenize.NL, tokenize.COMMENT))
                if poi.type != tokenize.DEDENT:
                    righe[t.start[0] - 1:t.end[0]] = [None] * (t.end[0] - t.start[0] + 1)
            elif t.type == tokenize.COMMENT:
                r, c = t.start
                prima = righe[r - 1][:c].rstrip()
                righe[r - 1] = prima if prima.strip() else None
    except (tokenize.TokenError, SyntaxError):
        pass  # codice che tokenize non legge: restano i commenti in linea, come prima
    return "\n".join(r for r in righe if r is not None and not r.lstrip().startswith("#"))

# Gira sulla macchina dove nasce la sessione (anche con hc exec). L'argomento è un JSON in base64
# ({"prompt", "progetto"}, e per Duplica e Fork anche "cartella", "riprendi", "nome"): passa intero anche
# fra le virgolette di Windows. La cartella è la base dei progetti di quella macchina (arturo.json di
# Volta), perché claude --bg vuole una cartella fidata; con "cartella" è quella, se c'è ancora. Con
# "riprendi" (un sessionId) la sessione nuova è una copia di quella conversazione (--resume e
# --fork-session): l'originale tiene il suo id e la sua trascrizione (provato l'11/11/2026).
# Stampa {"id", "sessionId", "claude", "cartella"} oppure {"errore"}; mai una seconda sessione.
# Dal lancio in poi ogni esito porta anche LANCIO (#7054, 7/12/2026): la cartella, la fiducia letta in
# ~/.claude.json in quel momento, la casa, la cartella della config e il codice d'uscita di claude --bg.
# nasci() lo scrive nel registro di Volta: un "Workspace not trusted" su una cartella fidata si ricostruisce.
NASCI = r'''
import base64, glob, json, os, re, shutil, subprocess, sys, time
# i dati da sys.argv in locale, da stdin (hc exec -i) verso un'altra macchina (12/12/2026)
a = json.loads(base64.b64decode(sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()).decode("utf-8"))
LANCIO = {}
def esci(**d):
    print(json.dumps(dict(LANCIO, **d))); raise SystemExit
fine = ".exe" if os.name == "nt" else ""
#CLAUDE#
#SCHEDA#
cl = trova_claude()
if not os.path.exists(cl):
    esci(errore="Claude Code non c'è su questa macchina")
casa = os.path.expanduser("~")
base = casa
# la cartella di Herdr come la cerca installa-herdr.sh: HERDR_APP_HOME, altrimenti ~/.config/herdr-app
app = os.environ.get("HERDR_APP_HOME") or os.path.join(casa, ".config", "herdr-app")
try:
    with open(os.path.join(app, "arturo.json"), encoding="utf-8") as fh:
        # "~/Progetti" scritto a mano (#7161): senza aprirla la sessione nasceva nella casa, che non è fidata
        base = os.path.expanduser(json.load(fh).get("base") or casa)
except (OSError, ValueError, AttributeError, TypeError):
    pass
cartella = a.get("cartella")
# Documenti appeso (18/11/2026): esce subito col motivo, invece di 42 s e "Can't read the current directory".
# La prova viene prima di os.path.isdir (#6111, 19/11/2026): isdir su Documenti appeso aspetta e dà False, la
# base diventava la casa, la prova guardava la casa e la sessione nasceva lì.
#PERMESSO#
for c in dict.fromkeys(x for x in (cartella, base) if isinstance(x, str) and x and x != casa):
    appesa = cartella_appesa(c)
    if appesa:
        esci(errore="un permesso di macOS aspetta una risposta sullo schermo di questa macchina: %s non si legge (%s)"
             % (c, appesa), permesso=True)
if not os.path.isdir(base):
    base = casa
qui = bool(cartella) and os.path.isdir(cartella)
if a.get("riprendi") and not qui:
    # claude --resume cerca la conversazione fra quelle della cartella da cui parte
    esci(errore="la cartella della sessione non c'è più: " + str(cartella or "sconosciuta")[:120], sparita=True)
if qui:
    base = cartella
def fidata(c):
    """Se claude --bg parte in `c`: True, False, None se non si legge (#7076, 2/12/2026). Provato con
    claude --bg: la fiducia di ~/.claude.json vale per la cartella e per le sotto-cartelle, ma si ferma alla
    radice di un repository git (o di un worktree, che ha il suo .git). Una cartella fidata che contiene il
    repo non basta: ClaudeCode fidata, ClaudeCode/arturo e ogni suo worktree rifiutati."""
    conf = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or casa, ".claude.json")
    try:
        with open(conf, encoding="utf-8") as fh:
            pr = json.load(fh).get("projects") or {}
        norma = lambda p: os.path.normcase(os.path.abspath(p)).replace("\\", "/").rstrip("/")
        ok = {norma(k) for k, v in pr.items() if isinstance(v, dict) and v.get("hasTrustDialogAccepted") is True}
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    p = os.path.abspath(c)
    while True:
        if norma(p) in ok:
            return True
        if os.path.exists(os.path.join(p, ".git")):
            return False
        su = os.path.dirname(p)
        if su == p:
            return False
        p = su
def repo_del_worktree(w):
    """Il repo principale del worktree `w` (`.git` è un file "gitdir: <repo>/.git/worktrees/<nome>"), o None."""
    try:
        with open(os.path.join(w, ".git"), encoding="utf-8") as fh:
            riga = fh.readline().strip()
        if not riga.startswith("gitdir:"):
            return None
        gd = riga[len("gitdir:"):].strip()
        gd = gd if os.path.isabs(gd) else os.path.join(w, gd)
        with open(os.path.join(gd, "commondir"), encoding="utf-8") as fh:
            comune = fh.read().strip()
    except OSError:
        return None
    comune = os.path.normpath(comune if os.path.isabs(comune) else os.path.join(gd, comune))
    return os.path.dirname(comune) if os.path.basename(comune) == ".git" else None
def fida_worktree(c):
    """La fiducia dei worktree (#7320, 7/12/2026): claude --bg rifiuta un worktree anche se il
    suo repo è fidato, e il congedo lasciava aperte le sessioni dei worktree (26 su 52 in una settimana). Se `c`
    sta in un worktree e il repo principale è fidato, il worktree diventa fidato in ~/.claude.json. Un repo mai
    aperto a mano resta com'è. Claude Code scrive lo stesso file: si rilegge subito prima, si cambia solo la
    voce del worktree e si sostituisce il file in un colpo solo. Torna "scritta", o perché no: nasci() lo mette nel
    registro, anche dalla prova prima dello stop."""
    p = os.path.abspath(c)
    while not os.path.exists(os.path.join(p, ".git")):
        su = os.path.dirname(p)
        if su == p:
            return "non è un worktree"
        p = su
    if not os.path.isfile(os.path.join(p, ".git")):
        return "non è un worktree"
    repo = repo_del_worktree(p)
    if not repo or fidata(repo) is not True:
        return "repo non fidato: %s" % repo
    conf = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or casa, ".claude.json")
    tmp = "%s.volta-%d" % (conf, os.getpid())
    try:
        with open(conf, encoding="utf-8") as fh:
            d = json.load(fh)
        pr = d.setdefault("projects", {})
        if not isinstance(pr, dict):
            return "projects non è un oggetto"
        chiave = p.replace("\\", "/")  # come le scrive Claude Code, anche su Windows
        voce = pr.get(chiave) if isinstance(pr.get(chiave), dict) else {}
        voce["hasTrustDialogAccepted"] = True
        pr[chiave] = voce
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=2, ensure_ascii=False)
        try:
            os.chmod(tmp, os.stat(conf).st_mode & 0o777)
        except OSError:
            pass
        os.replace(tmp, conf)
        return "scritta"
    except (OSError, ValueError, AttributeError, TypeError) as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return "non scritta: %s" % e
if fidata(base) is False:
    LANCIO["worktree"] = fida_worktree(base)
# Un solo congedo per conversazione (#7536, 14/12/2026). La ripresa con /fine nasce come copia con un id nuovo,
# e l'originale resta senza /fine: la finestra di un'altra macchina, o la stessa dopo una ricarica, la
# congedava ancora, e due copie salvavano due volte. Qui, sulla macchina della sessione, resta scritto quale
# copia ha fatto /fine: <config>/cache/volta-congedi/<sessionId>.json, per CONGEDI_GIORNI giorni.
CONGEDI_GIORNI = 30
radice_ = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(casa, ".claude")
congedi_ = os.path.join(radice_, "cache", "volta-congedi")
def righe_di(*sids, coda=524288):
    """I record in fondo alle trascrizioni di `sids` (gli ultimi `coda` byte di ognuna), o None se non ce ne sono."""
    out = []
    def data(f):
        try:
            return os.path.getmtime(f)
        except OSError:
            return 0
    # la più recente per ultima: turno_chiuso guarda il fondo
    for f in sorted({f for s in sids for f in glob.glob(os.path.join(glob.escape(radice_), "projects", "*", s + "*.jsonl"))}, key=data):
        try:
            with open(f, "rb") as fh:
                fh.seek(max(0, os.fstat(fh.fileno()).st_size - coda))
                dati = fh.read().decode("utf-8", "replace")
        except OSError:
            continue
        for l in dati.splitlines():
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if isinstance(d, dict):
                out.append(d)
    return out or None
#ELENCO#
def voce_di(*sids):
    """La voce di `sids` in claude agents, prima quella col processo, {} se non c'è, None se l'elenco non si legge."""
    try:
        r = subprocess.run([cl, "agents", "--json", "--all"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=15)
        tutte = elenco(r.stdout)
        if tutte is None:
            return None
        voci = [s for s in tutte if s.get("sessionId") in sids or s.get("id") in sids]
        return next((s for s in voci if s.get("pid")), voci[0] if voci else {})
    except (OSError, subprocess.SubprocessError):
        return None
def processo(sid):
    """Il pid della sessione `sid` secondo claude agents, None se non gira, False se non si legge."""
    v = voce_di(sid)
    return False if v is None else v.get("pid")
def testo_di(d):
    c = d["message"].get("content") or ""
    return (c if isinstance(c, str) else "".join(str(b.get("text") or "") for b in c if isinstance(b, dict))).strip()
SERVIZIO = ("<local-command", "<system-reminder>", "Caveat:", "<task-notification>")
def turno_chiuso(righe):
    """L'ultima cosa detta è un messaggio di Claude che chiude il turno (#7492), come `aperto` della sonda: non un
    errore API, un comando, il suo esito o un messaggio senza risposta, cioè un /fine interrotto a metà."""
    for d in reversed(righe):
        m = d.get("message")
        if not isinstance(m, dict) or d.get("isMeta") or d.get("isSidechain"):
            continue
        tx = testo_di(d)
        if d.get("type") == "assistant":
            if m.get("model") == "<synthetic>" and tx == "No response requested.":
                continue
            return not d.get("isApiErrorMessage") and m.get("stop_reason") in ("end_turn", "stop_sequence")
        if d.get("type") == "user" and not tx.startswith(SERVIZIO):
            return False
    return False
def ruotata():
    """Dopo una rotazione la conversazione vera del lavoro sta sotto resumeSessionId; "" se non si legge."""
    try:
        with open(os.path.join(radice_, "jobs", str(a.get("lavoro")), "state.json"), encoding="utf-8") as fh:
            r = str(json.load(fh).get("resumeSessionId") or "")
    except (OSError, ValueError, AttributeError):
        r = ""
    return r if re.fullmatch(r"[0-9A-Za-z-]+", r) else ""
# Il /fine di congedo scritto in questa stessa trascrizione (#7492, 24/12/2026): la ripresa che tiene la
# conversazione e /fine dal vivo non lasciano il segno di segna_congedo, e una seconda finestra, o la prova dopo una
# linea persa, lo rifaceva. Un record più giovane di CORSO_S vuol dire che ci lavora ancora, anche se claude agents
# la dice ferma; oltre, vale tagliato, come FINE_TAGLIATO_MS di congedo-logica.js.
# FINE_BYTE: un /fine scrive spesso più del mezzo MB di righe_di (fino a 8,7 MB su 165), e il suo comando restava fuori.
CORSO_S, FINE_BYTE = 60, 16 << 20
def congedo_qui(sid):
    """"fatto" se l'ultima cosa detta dalla persona è il /fine di Volta e il turno è chiuso, "corso" se ci lavora
    adesso. None se ha scritto altro dopo, se il /fine è caduto su un errore API o se il processo è morto a metà."""
    r = ruotata()
    righe = [d for d in righe_di(*([sid, r] if r else [sid]), coda=FINE_BYTE) or [] if d.get("type") in ("user", "assistant")
             and isinstance(d.get("message"), dict) and not d.get("isMeta") and not d.get("isSidechain")]
    detti = [x for x in (testo_di(d) for d in righe if d["type"] == "user") if x and not x.startswith(SERVIZIO)]
    if not detti or not re.match(r"(<command-message>[^<]*</command-message>\s*)?(<command-name>)?/(arturo:)?fine\b[\s\S]*congedo da Volta", detti[-1]):
        return None
    if turno_chiuso(righe):
        return "fatto"
    v = voce_di(sid, a.get("lavoro") or sid)
    if righe[-1].get("isApiErrorMessage") or (v is not None and not v.get("pid")):
        return None
    fresco = str(righe[-1].get("timestamp") or "") > time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - CORSO_S))
    return "corso" if fresco or (v and v.get("status") != "idle") else None
def gia_congedata(sid):
    """L'id della copia che ha già fatto /fine per `sid`, o lo sta facendo, o None: mai congedata, usata dopo, o una
    copia sparita, caduta su un errore API o interrotta a metà, che non ha salvato. Nel dubbio None: un /fine in
    più non perde niente."""
    try:
        with open(os.path.join(congedi_, sid + ".json"), encoding="utf-8") as fh:
            v = json.load(fh)
        copia, quando = str(v["copia"]), float(v["quando"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    orig, sua = righe_di(sid), righe_di(copia)
    r = ruotata()
    if r and r != sid and not r.startswith(copia):
        orig = (orig or []) + (righe_di(r) or [])
    if time.time() - quando > CONGEDI_GIORNI * 86400 or not orig or not sua:
        return None
    # un record scritto dopo il congedo, della persona o di Claude: qualcuno l'ha riaperta e usata
    dopo = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(quando))
    if any(d.get("type") in ("user", "assistant") and not d.get("isMeta") and str(d.get("timestamp") or "") > dopo for d in orig):
        return None
    if turno_chiuso(sua):
        return copia
    # il turno è aperto: vale solo se la copia ci lavora adesso, se no è morta prima di salvare (#7492)
    v = voce_di(copia) or {}
    return copia if v.get("pid") and v.get("status") != "idle" else None
def segna_congedo(sid, copia):
    try:
        os.makedirs(congedi_, exist_ok=True)
        for n in os.listdir(congedi_):
            p = os.path.join(congedi_, n)
            if time.time() - os.path.getmtime(p) > CONGEDI_GIORNI * 86400:
                os.remove(p)
        f = os.path.join(congedi_, sid + ".json")
        with open(f + ".tmp", "w", encoding="utf-8") as fh:
            json.dump({"copia": copia, "quando": time.time()}, fh)
        os.replace(f + ".tmp", f)
    except OSError:
        pass
# Due finestre che chiudono la stessa sessione nello stesso momento (#7417, 15/12/2026): il segno della copia nasce a
# ripresa fatta, e fino ad allora partivano due /fine. La prima prenota il congedo, l'altra riprova dopo
# CONGEDO_RIPROVA_MS (60 s) e trova /fine in corso o già fatto. Dura meno di quella attesa: se la prima cade, tocca all'altra.
PRESA_S = 55
def prenota(chi_):
    f = os.path.join(congedi_, chi_ + ".presa")
    try:
        os.makedirs(congedi_, exist_ok=True)
        if os.path.exists(f) and time.time() - os.path.getmtime(f) >= PRESA_S:
            os.remove(f)
        os.close(os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except FileExistsError:
        return False
    except OSError:
        return True  # senza prenotazione il congedo va avanti come prima
def libera():
    """Il congedo è finito: c'è il segno della copia, oppure la ripresa è fallita e chiunque può riprovare."""
    try:
        os.remove(os.path.join(congedi_, str(a.get("lavoro") or a["riprendi"]) + ".presa"))
    except OSError:
        pass
if a.get("congedo"):
    qui_ = congedo_qui(a["riprendi"])
    # solo nella prova: al lancio la sessione l'abbiamo appena fermata noi, e aspettare la lascerebbe senza /fine
    if qui_ == "corso" and a.get("verifica"):
        esci(inCorso=True, cartella=base)
    gia = a["riprendi"] if qui_ == "fatto" else gia_congedata(a["riprendi"])
    if gia:
        esci(gia=gia, fidata=True, cartella=base)
    if a.get("verifica") and not prenota(str(a.get("lavoro") or a["riprendi"])):
        esci(inCorso=True, cartella=base)
if a.get("verifica"):
    # solo la prova, prima di claude stop: riprendi_con non ferma una sessione che poi non riparte
    esci(fidata=fidata(base), cartella=base)
argv = [cl, "--bg"]
if a.get("riprendi"):
    # "stessa": la ripresa della stessa conversazione (il congedo, /fine), senza copia
    argv += ["--resume", a["riprendi"]] + ([] if a.get("stessa") else ["--fork-session"])
nome = str(a.get("nome") or "").lstrip("-").strip()[:60]
if nome:
    argv += ["-n", nome]
# Il prompt può venire da una carta scritta da una sessione: con un trattino in testa claude lo leggerebbe come
# opzione (--settings, --dangerously-...). Uno spazio davanti lo tiene un prompt (F8, 30/11/2026).
prompt = str(a.get("prompt") or "")
argv += [" " + prompt if prompt.startswith("-") else prompt] if prompt else []
LANCIO.update(lancio={"cartella": base, "fidata": fidata(base), "casa": casa,
                      "config": os.environ.get("CLAUDE_CONFIG_DIR") or ""})
def lancia():
    try:
        r = subprocess.run(argv, cwd=base, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=90)
    except subprocess.TimeoutExpired:
        esci(errore="claude --bg non ha risposto in 90 s: claude agents dice se è nata")
    LANCIO["lancio"]["rc"] = r.returncode
    return r
# L'id del lavoro che claude --bg ha stampato ("claude attach <id>"), se non è quello ripreso: la ripresa
# di una sessione fermata con claude stop nasce come copia con un id nuovo (16/11/2026, SessionStart
# "fork"). Volta aspettava l'id vecchio, dava la ripresa per fallita e non fermava mai la copia.
# Il lavoro ripreso è lo stesso se claude attach stampa il suo id (a["lavoro"]) o l'inizio del sessionId:
# dopo /clear o una rotazione l'id del lavoro non è l'inizio del sessionId, e prima passava per copia.
def copia_di(r):
    m_ = re.search(r"claude attach ([0-9A-Za-z-]+)", (r.stdout or "") + "\n" + (r.stderr or ""))
    if not m_ or str(a["riprendi"]).startswith(m_.group(1)) or m_.group(1) == a.get("lavoro"):
        return None
    return m_.group(1)
# Ha un processo la sessione ripresa: per sessionId o per id del lavoro (16/11/2026: le sessioni
# chiuse riapparivano). Una sessione ruotata svegliata dalla ripresa ha il processo sotto l'id del lavoro:
# cercata solo per sessionId sembrava ferma, partiva una seconda ripresa e nasceva una copia che faceva
# un altro /fine; Volta seguiva la copia, e l'originale restava aperta nell'elenco.
def ripresa_viva():
    return processo(a["riprendi"]) or (bool(a.get("lavoro")) and processo(a["lavoro"]))
if a.get("stessa"):
    # la ripresa subito dopo claude stop non sveglia niente (12/11/2026): prima la sessione deve essere
    # ferma davvero, e dopo il lancio deve avere un processo, lei o la sua copia; se no, un secondo
    # tentativo. Una copia già nata non si rilancia: due riprese farebbero due copie.
    for _ in range(15):
        if not ripresa_viva():
            break
        time.sleep(1)
    for tentativo in range(2):
        r = lancia()
        nuovo = copia_di(r)
        for _ in range(30 if nuovo else 15):
            time.sleep(1)
            if ripresa_viva() or (nuovo and processo(nuovo)):
                break
        else:
            if nuovo:
                esci(errore="ripresa lanciata, ma la copia %s non parte" % nuovo, copia=nuovo)
            continue
        if nuovo and a.get("congedo"):
            segna_congedo(a["riprendi"], nuovo)
            libera()
        break
    else:
        if a.get("congedo"):
            libera()
        # cosa ha risposto claude --bg (#6989, 1/12/2026): il solo "non riparte" non diceva se la ripresa era
        # stata rifiutata, se era nata altrove o se il processo era arrivato dopo l'attesa
        detto = [x.strip() for x in ((r.stdout or "") + "\n" + (r.stderr or "")).splitlines()
                 if x.strip() and not x.startswith("Starting background service")]
        esci(errore="ripresa lanciata, ma la sessione non riparte (rc %d%s)"
             % (r.returncode, ": " + detto[-1][:160] if detto else ""))
else:
    r = lancia()
uscita = (r.stdout or "") + "\n" + (r.stderr or "")
m = re.search(r"claude attach ([0-9A-Za-z-]+)", uscita)
if not m:
    righe = [x.strip() for x in uscita.splitlines() if x.strip() and not x.startswith("Starting background service")]
    if r.returncode == 0:
        esci(errore="è partita, ma non ho letto il suo id: claude agents la elenca")
    # Un'installazione nuova (F8 lotto 7, 30/11/2026): claude --bg non chiede la fiducia sulla cartella, la
    # rifiuta. La domanda la fa solo claude aperto a mano, e la risposta di serie è "No, exit".
    if "Workspace not trusted" in uscita:
        esci(errore="non parte in background (Workspace not trusted): Claude non si fida ancora di %s. Nel "
             "Terminale lancia cd \"%s\" e poi claude, scegli \"Yes, I trust this folder\", esci con /exit e "
             "riprova." % (base, base))
    esci(errore="non parte in background: " + (righe[0][:160] if righe else "rc %d" % r.returncode))
corto = m.group(1)
sid = corto
# il sessionId intero serve per scrivere il progetto: claude agents può non elencarla subito
for giro in range(3):
    try:
        r = subprocess.run([cl, "agents", "--json"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=15)
        for s in elenco(r.stdout) or []:
            if s.get("id") == corto or str(s.get("sessionId", "")).startswith(corto):
                sid = str(s.get("sessionId") or corto)
    except (OSError, subprocess.SubprocessError):
        pass
    if sid != corto:
        break
    time.sleep(1)
def scrivi(f, d):
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(d, fh)
        os.replace(f + ".tmp", f)
    except OSError:
        pass
if a.get("progetto"):
    cache = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(casa, ".claude"), "cache")
    # il registro del lavoro, subito: vale anche se il sessionId non si è letto, e resta dopo /clear
    scrivi(os.path.join(cache, "volta-lavori", corto + ".json"),
           {"progetto": a["progetto"], "fonte": "volta", "sessionId": sid, "quando": time.time()})
    if sid != corto:
        # il progetto per Volta (spazio giusto su ogni macchina), dal modulo di Arturo. La sessione è nata:
        # senza il modulo la nascita riesce lo stesso, e il motivo esce in `scheda`
        sf, perche = scheda_file()
        if sf:
            ok, perche = sf.imposta_progetto(sid, a["progetto"], "volta", stato="nuova")
        if perche:
            esci(id=corto, sessionId=sid, claude=cl, cartella=base, scheda=perche)
esci(id=corto, sessionId=sid, claude=cl, cartella=base)
'''
NASCI = NASCI.replace("#ELENCO#", ELENCO.strip()).replace("#CLAUDE#", CERCA_CLAUDE.strip())
NASCI = NASCI.replace("#SCHEDA#", SCHEDA_FILE.strip())
NASCI = NASCI.replace("#PERMESSO#", PERMESSO.strip())

# Gira sulla macchina della sessione (anche con hc exec): scrive il nome o il progetto che la persona le
# ha dato dalla finestra (#5292). L'argomento è un JSON in base64: {"cosa": "titolo" | "scheda",
# "sessionId", "valore", "portato"}. Il file del titolo si riscrive intero; quello della scheda tiene lo
# stato che c'era. La fonte "persona" dice ai due hook di Arturo di non riscriverli. Idempotente.
# Stampa {"ok": true, ...} oppure {"errore"}.
SCRIVI = r'''
import base64, json, os, sys, time
a = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
def esci(**d):
    print(json.dumps(d)); raise SystemExit
valore = a.get("valore") or ""
if a["cosa"] != "titolo":
    # il progetto passa dal modulo di Arturo, sulla macchina della sessione (#6421)
    #SCHEDA#
    sf, perche = scheda_file()
    if not sf:
        esci(errore=perche)
    sid = a["sessionId"]
    prima = sf.leggi(sid)
    stesso = prima.get("progetto") == valore
    if a.get("iniziato"):
        # /inizio scritto nella sessione (#5465): il segno si chiude solo se il progetto è ancora quello
        if prima.get("fonte") != "persona" or not stesso:
            esci(ok=True, progetto=prima.get("progetto") or "", iniziato=False)
        inizio = True
        ok, perche = sf.imposta_progetto(sid, valore, "persona", quando=prima.get("quando"), segni={"inizio": True})
    else:
        # inizio False: la sessione deve ancora ripartire da /inizio del progetto nuovo (#5465). Lo
        # stesso progetto di prima tiene il segno che aveva: la conversazione ha già quel contesto.
        inizio = prima.get("inizio", True) if stesso else False
        ok, perche = sf.imposta_progetto(sid, valore, "persona", segni={"inizio": inizio})
    if not ok:
        esci(errore="non riesco a scrivere: " + perche[:160])
    esci(ok=True, progetto=valore, iniziato=inizio is not False)
radice = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
titolo = True
d = os.path.join(radice, "cache", "titolo")
f = os.path.join(d, a["sessionId"] + ".json")
try:
    with open(f, encoding="utf-8") as fh:
        prima = json.load(fh)
    if not isinstance(prima, dict):
        prima = {}
except (OSError, ValueError):
    prima = {}
try:
    if titolo and a.get("portato"):
        # solo se il nome è ancora quello: la persona può averlo cambiato nel frattempo
        if prima.get("fonte") != "persona" or (valore and prima.get("titolo") != valore):
            esci(ok=True, titolo=prima.get("titolo") or "", portato=False)
        nuovo = dict(prima, portato=True)
    elif titolo and not valore:
        if prima.get("fonte") == "persona":
            os.remove(f)
        esci(ok=True, titolo="")
    else:
        nuovo = {"titolo": valore, "fonte": "persona", "quando": time.time(), "peso": 0, "portato": False}
    os.makedirs(d, exist_ok=True)
    tmp = "%s.%d.tmp" % (f, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(nuovo, fh)
    os.replace(tmp, f)
except OSError as e:
    esci(errore="non riesco a scrivere: " + str(e)[:160])
esci(ok=True, titolo=nuovo["titolo"], portato=bool(nuovo.get("portato")))
'''
SCRIVI = SCRIVI.replace("#SCHEDA#", SCHEDA_FILE.strip().replace("\n", "\n    "))

# La ripresa da sola (#5882, 17/11/2026): gira sulla macchina della sessione prima di ogni
# tentativo e lo conta PRIMA di riprendere, così un processo ucciso a metà non lascia il conto indietro.
# Rifiuta se la rete non arriva ad Anthropic (si riprova al giro dopo, senza contare), se questo errore
# ha già avuto il suo tentativo (due finestre di Volta vedono la stessa sessione), se la fermata ha già
# RIPRESA_MAX tentativi o se un'altra finestra sta scrivendo il registro. La fermata finisce con un turno
# riuscito dopo l'ultimo tentativo (`riuscita`). Con `mancata` (#7598) segna l'ultimo tentativo di questo errore
# come non consegnato: non conta più, e lo stesso errore si riprova fino a RIPRESA_MANCATE volte. Il registro sta in cache/volta-ripresa/<sessionId>.json;
# i file di più di 14 giorni vanno via. VOLTA_RETE (host:porta) cambia l'indirizzo provato, per le prove.
RIPRESA = r'''
import base64, json, os, socket, sys, time
a = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
def esci(**d):
    print(json.dumps(d)); raise SystemExit
if not a.get("mancata"):
    h, _, n = (os.environ.get("VOLTA_RETE") or "api.anthropic.com:443").rpartition(":")
    try:
        socket.create_connection((h, int(n)), 8).close()
    except (OSError, ValueError):
        esci(errore="la rete non arriva ad Anthropic", rete=False)
d = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "cache", "volta-ripresa")
f = os.path.join(d, a["sessionId"] + ".json")
try:
    os.makedirs(d, exist_ok=True)
    for x in os.listdir(d):
        if time.time() - os.path.getmtime(os.path.join(d, x)) > 14 * 86400:
            os.remove(os.path.join(d, x))
except OSError:
    pass
blocco = f + ".blocco"
try:
    os.close(os.open(blocco, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
except FileExistsError:
    try:
        vecchio = time.time() - os.path.getmtime(blocco) > 120
    except OSError:
        vecchio = True
    if not vecchio:
        esci(errore="un'altra finestra la sta riprendendo", rifiutata=True)
except OSError as e:
    esci(errore="non riesco a scrivere: " + str(e)[:160])
try:
    try:
        with open(f, encoding="utf-8") as fh:
            tt = json.load(fh).get("tentativi") or []
    except (OSError, ValueError, AttributeError):
        tt = []
    tt = [x for x in tt if isinstance(x, dict) and isinstance(x.get("ora"), str)]
    if tt and (a.get("riuscita") or "") > tt[-1]["ora"]:
        tt = []
    mie = [x for x in tt if x.get("errore") == a["errore"]]
    veri = [x for x in tt if not x.get("mancata")]
    if a.get("mancata"):
        if not mie or mie[-1].get("mancata"):
            esci(errore="nessun tentativo da segnare")
        mie[-1]["mancata"] = True
    else:
        if any(x.get("errore") == a["errore"] for x in veri):
            esci(errore="questo errore ha già avuto la sua ripresa", rifiutata=True)
        if len(mie) >= a["mancate"]:
            esci(errore="la ripresa non è arrivata %d volte" % len(mie), rifiutata=True)
        if len(veri) >= a["max"]:
            esci(errore="già %d riprese per questa fermata" % len(veri), rifiutata=True)
        t = time.time()
        tt.append({"ora": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + ".%03dZ" % (int(t * 1000) % 1000),
                   "errore": a["errore"], "tipo": a["tipo"]})
    tmp = "%s.%d.tmp" % (f, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"tentativi": tt}, fh)
    os.replace(tmp, f)
    esci(ok=True, tentativo=len([x for x in tt if not x.get("mancata")]))
except OSError as e:
    esci(errore="non riesco a scrivere: " + str(e)[:160])
finally:
    try:
        os.remove(blocco)
    except OSError:
        pass
'''
RIPRESA_MAX = 2  # come RIPRESA_TENTATIVI di sessioni.js (HZ163)
RIPRESA_MANCATE = 3  # come in sessioni.js

# Gira sulla macchina dove nascerà la sessione, prima di NASCI (#5208). Il servizio di Claude che tiene
# le sessioni in background (claude daemon) parte da solo al primo claude --bg, ma a tempo: muore con
# chi l'ha fatto nascere (hc exec chiude tutto ciò che avvia) e, nato da ssh, non ha il login. Un
# claude daemon run invece resta acceso anche senza sessioni, e uno a tempo già acceso gli cede il
# posto riprendendo le sessioni vive (provato il 10/11/2026). Qui: se il servizio risponde non si tocca;
# se manca lo si accende fuori dalla portata di hc exec. Sul Mac col LaunchAgent di servizi-gui.sh se
# c'è; altrimenti, chiesto da un'altra macchina, risponde {"serve": "hc-run"} come Windows (nato da ssh
# non sente il microfono, #5427), e chiesto da qui nasce staccato in una sessione nuova. Su Windows con l'attività di
# servizio-claude.ps1 se c'è; da hc exec un figlio non si stacca dal job, quindi senza attività risponde
# {"serve": "hc-run"} e il terminale lo apre chi chiama. L'argomento è "remoto" o "qui".
# Con "serve" c'è anche "claude", il percorso intero: hc run sul Mac non ha ~/.local/bin nel PATH (#5560).
# L'etichetta del LaunchAgent e il nome dell'attività stanno anche in servizi-gui.sh, servizio-claude.ps1
# e installa-herdr.sh: il banco HZ43 li tiene uguali.
# Stampa {"acceso": true, "come"} oppure {"serve"} oppure {"errore"}.
SERVIZIO = r'''
import json, os, re, shutil, subprocess, sys, time
def esci(**d):
    print(json.dumps(d)); raise SystemExit
fine = ".exe" if os.name == "nt" else ""
#CLAUDE#
cl = trova_claude()
if not os.path.exists(cl):
    esci(errore="Claude Code non c'è su questa macchina")
casa = os.path.expanduser("~")
remoto = len(sys.argv) > 1 and sys.argv[1] == "remoto"
nulla = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def acceso():
    try:
        r = subprocess.run([cl, "daemon", "status"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return re.search(r"control\.sock:\s*reachable", (r.stdout or "") + (r.stderr or "")) is not None
if acceso():
    esci(acceso=True, come="già acceso")
if sys.platform == "darwin":
    etichetta = "org.stellakamikaze.arturo.claude-daemon"
    agente = os.path.join(casa, "Library", "LaunchAgents", etichetta + ".plist")
    # Il file del LaunchAgent può esserci senza il servizio caricato (bootstrap fallito da ssh, bootout a
    # mano): kickstart allora esce con errore, e si va avanti come senza LaunchAgent (rev-5/12 n.10).
    if os.path.exists(agente) and subprocess.run(
            ["launchctl", "kickstart", "gui/%d/%s" % (os.getuid(), etichetta)], timeout=30, **nulla).returncode == 0:
        come = "launchd"
    elif remoto:
        # Da hc exec il servizio sarebbe figlio di ssh: macOS gli nega il microfono in silenzio, e così a
        # ogni sessione in background che ne nasce (12/11/2026, #5427). Lo apre chi chiama, in un
        # terminale di Herdr Core, che vive nella sessione grafica e ha il microfono.
        esci(serve="hc-run", claude=cl)
    else:
        subprocess.Popen([cl, "daemon", "run"], cwd=casa, start_new_session=True, **nulla)
        come = "staccato"
elif os.name == "nt":
    attivita = "ArturoServizioClaude"
    q = subprocess.run(["schtasks", "/query", "/tn", attivita], timeout=30, **nulla)
    if q.returncode == 0:
        subprocess.run(["schtasks", "/run", "/tn", attivita], timeout=30, **nulla)
        come = "attività"
    elif remoto:
        esci(serve="hc-run", claude=cl)
    else:
        subprocess.Popen([cl, "daemon", "run"], cwd=casa, creationflags=0x08000000 | 0x00000200, **nulla)
        come = "staccato"
else:
    subprocess.Popen([cl, "daemon", "run"], cwd=casa, start_new_session=True, **nulla)
    come = "staccato"
for _ in range(40):
    time.sleep(0.5)
    if acceso():
        esci(acceso=True, come=come)
esci(errore="il servizio di Claude non si accende (%s)" % come)
'''
SERVIZIO = SERVIZIO.replace("#CLAUDE#", CERCA_CLAUDE.strip())



def leggi_tetti():
    """La tabella dei tetti di tempo (#5581): l'oggetto TETTI di tetti.js, accanto a questo file, come JSON."""
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tetti.js"), encoding="utf-8").read()
    i = t.index("export const TETTI = ")
    return json.loads(t[t.index("{", i):t.index("\n};", i) + 2])


TETTI = leggi_tetti()
FASI = TETTI["fasi"]
# Le attese di una nascita (#5214): ogni fase ha il suo tetto, e aperture.js (nasciSu) aspetta la somma più
# un margine. Il servizio si ferma al suo tetto prima di far nascere la sessione, così una nascita già
# partita non si taglia a metà: tagliata, nascerebbe lo stesso mentre Volta dice "non risponde".
ATTESA_MACCHINE = FASI["macchine"]
ATTESA_SERVIZIO = FASI["servizio"]
ATTESA_NASCITA = FASI["nascita"]
# Un gesto su una sessione (azione). Riavvia passa prima dal servizio: dati.js (azioneSessione) aspetta
# ATTESA_SERVIZIO più ATTESA_AZIONE più il margine, gli altri gesti ATTESA_AZIONE più il margine.
ATTESA_AZIONE = FASI["azione"]
# Una lettura dell'elenco (volta): un tetto solo per tutto, diviso fra Herdr e le macchine, che si leggono
# insieme. Sta sotto i 60 s che volta.js (aggiorna) aspetta: prima ogni macchina aveva i suoi 90 s per
# tentativo, e una sola macchina lenta lasciava l'elenco fermo all'ultima lettura (revisione dell'11/11/2026).
ATTESA_LETTURA = FASI["lettura"]
MARGINE_LETTURA = FASI["margine_lettura"]  # per scrivere il documento dopo l'ultima macchina
# La scadenza del comando (time.time()), da --entro di Volta: nessun figlio la supera (lancia, #5581).
SCADENZA = None

LAVORA = {"busy", "working", "running", "starting"}
ASPETTA = {"waiting", "blocked"}
SSH_WIN = r"C:\Windows\System32\OpenSSH\ssh.exe"


def stato(s):
    """Uno stato solo per le due forme di `claude agents`: `status` per le interattive, `state` per le altre."""
    v = s.get("status") or s.get("state") or ""
    if v in LAVORA:
        return "lavora"
    if v in ASPETTA:
        return "aspetta"
    if v in ("failed", "crashed"):
        return "errore"
    return "ferma"


def fine_finita(s):
    """/fine ha salvato (#7506): è l'ultimo messaggio della persona, il turno è chiuso da un testo di Claude e non da
    un errore. Gemella di fineFinita di sessioni.js. Un /fine tagliato da un riavvio resta su un comando (chi "azione")."""
    return s.get("fineFatta") is True and s.get("chi") == "claude" and not s.get("errore") and not s.get("fineErrata")


def chiusa_senza(s):
    """Una sessione in background senza processo è chiusa se è stata fermata (claude stop), spostata su
    un'altra macchina, o ha finito /fine (fine_finita) e non aspetta una risposta (#5760)."""
    if s.get("state") == "stopped" or s.get("spostata") is True:
        return True
    return fine_finita(s) and stato(s) != "aspetta"


def hc():
    """Il comando hc come argv. VOLTA_HC (prove) può essere un argv JSON: ["python3", "hc_finto.py"]."""
    finto = os.environ.get("VOLTA_HC")
    if finto:
        return json.loads(finto) if finto.startswith("[") else [finto]
    return [shutil.which("hc") or os.path.expanduser("~/.local/bin/hc" + (".exe" if os.name == "nt" else ""))]


def attesa_lettura():
    try:
        return max(6, int(os.environ.get("VOLTA_ATTESA_LETTURA") or ATTESA_LETTURA))
    except ValueError:
        return ATTESA_LETTURA


def resta(entro):
    """I secondi interi che restano alla lettura; senza scadenza (una chiamata sola) il tetto intero."""
    return int(entro - time.monotonic()) if entro is not None else attesa_lettura() - MARGINE_LETTURA


def evento_hc(argv):
    """("hc exec python3", "studio") per un comando hc, o None per un comando che non passa da hc."""
    base = hc()
    if len(argv) <= len(base) or argv[:len(base)] != base:
        return None
    resto, macchina, prog = argv[len(base):], "", ""
    verbo = resto[0]
    i = 1
    while i < len(resto) and resto[i].startswith("-"):
        if resto[i] == "--on" and i + 1 < len(resto):
            macchina = resto[i + 1]
        i += 2 if resto[i] in ("--on", "--timeout", "--name") else 1
    if verbo == "exec" and i < len(resto):
        prog = " " + os.path.basename(resto[i])
    return "hc %s%s" % (verbo, prog), macchina


def resta_al_comando():
    """I secondi che restano al comando (--entro di Volta), o None se Volta non ha dato una scadenza."""
    return SCADENZA - time.time() if SCADENZA is not None else None


def togli_entro(argv):
    """Toglie `--entro SECONDI` dalla testa di argv e fissa SCADENZA (#5581). Volta (TETTI di tetti.js) lo
    mette subito dopo lo script: allo scadere del suo exec Herdr uccide solo Python, e hc, ssh e claude restavano
    orfani. Con la scadenza ogni figlio di lancia() finisce prima. Solo in testa: dopo `--` c'è testo
    libero (un prompt, un nome) che può dire anche "--entro". La scadenza resta in questo processo: un
    figlio staccato (lo spostamento) o una sessione nata qui non la ereditano."""
    global SCADENZA
    argv = list(argv)
    if argv[:1] == ["--entro"]:
        try:
            secondi = float(argv[1])
        except (IndexError, ValueError):
            secondi = 0
        del argv[:2]
        if secondi > 0:
            SCADENZA = time.time() + secondi
    return argv


def lancia(argv, timeout=60, prova=False, entrata=None, env=None):
    # stdin chiuso: senza, ssh.exe e hc su Windows restano appesi. `entrata`: il testo per stdin (hc exec -i).
    # `prova`: un tentativo con un ripiego dopo (claude_remoto, #5758). Se il programma non parte, nel
    # registro va "ripiego", non un errore: sui Mac `claude` nudo non parte mai con il PATH di hc exec, e
    # il registro del 15/11 lo contava come guasto mentre python3 lo trovava 26 ms dopo.
    # Mai oltre la scadenza del comando (--entro, #5581): fuori tempo è TimeoutExpired, come il tetto proprio.
    # `env`: l'ambiente del figlio (il capo allarga il PATH di launchd), senza quello di questo processo.
    resta = resta_al_comando()
    if resta is not None and resta < timeout:
        timeout = max(0.1, resta)
    ev = evento_hc(argv)
    t = time.monotonic()
    ingresso = subprocess.DEVNULL if entrata is None else None
    if entrata is not None and os.name == "nt":
        # Su Windows run() scrive tutto lo stdin prima di guardare il tempo: un hc che non lo legge, verso una macchina
        # che dorme, teneva fermo il giro oltre il tetto (HZ69 e HZ161 sul runner Windows, 25/12/2026). Da un file no.
        ingresso = tempfile.TemporaryFile()
        ingresso.write(entrata.encode("utf-8"))
        ingresso.seek(0)
        entrata = None
    try:
        r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=ingresso, input=entrata,
                           timeout=timeout, env=dict(os.environ if env is None else env, PYTHONIOENCODING="utf-8",
                                                     # D4: niente __pycache__ dai figli, anche con un env loro
                                                     PYTHONDONTWRITEBYTECODE="1"))
    except subprocess.TimeoutExpired:
        if ev:  # il registro (#5549): le chiamate a hc che scadono
            registro.registra(ev[0], macchina=ev[1], ms=(time.monotonic() - t) * 1000, esito="tetto",
                              errore="oltre %s s" % timeout)
        raise
    finally:
        if hasattr(ingresso, "close"):
            ingresso.close()
    if ev:
        testo = (r.stderr or r.stdout or "").strip() if r.returncode else ""
        ripiego = prova and r.returncode != 0 and (r.returncode == 9009 or non_parte(r.stdout, r.stderr))
        registro.registra(ev[0], macchina=ev[1], ms=(time.monotonic() - t) * 1000,
                          esito="ok" if r.returncode == 0 else "ripiego" if ripiego else "rc %d" % r.returncode,
                          errore=testo.splitlines()[-1] if testo else None)
    return r.returncode, r.stdout, r.stderr


def chiave_nome(x):
    """Un nome di macchina come lo confronta Volta: nomeFile di terminali.js, in minuscolo, senza ".local"."""
    s = re.sub(r"[^\w.-]+", "-", str(x or ""), flags=re.ASCII).strip("-").lower()
    return s[:-len(".local")] if s.endswith(".local") else s


def tabella_macchine():
    """I nomi canonici delle macchine e i loro alias, da data/macchine.json della config (#6416, 26/11/2026):
    {alias: chiave}, con l'alias passato da chiave_nome(). VOLTA_MACCHINE indica un altro file (il banco).
    Senza il file, o con un file rotto, {}: i nomi restano quelli di prima. Una chiave fuori da [A-Za-z0-9_.-]
    non vale, perché diventa il segno VOLTA_DA delle schede. Un alias di due macchine resta alla prima."""
    p = os.environ.get("VOLTA_MACCHINE") or os.path.join(
        os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude"), "data", "macchine.json")
    try:
        with open(p, encoding="utf-8") as f:
            voci = json.load(f).get("macchine")
    except (OSError, ValueError, AttributeError):
        return {}
    t = {}
    for chiave, m in (voci.items() if isinstance(voci, dict) else ()):
        if not isinstance(chiave, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", chiave) or not isinstance(m, dict):
            continue
        alias = m.get("alias") if isinstance(m.get("alias"), list) else []
        for nome in [chiave, *alias, m.get("descrizione")]:
            k = chiave_nome(nome) if isinstance(nome, str) else ""
            if k:
                t.setdefault(k, chiave)
    return t


def nome_canonico(nome, tabella=None):
    """Il nome canonico di `nome` (data/macchine.json), oppure `nome` com'è se il file non lo conosce."""
    t = tabella_macchine() if tabella is None else tabella
    return t.get(chiave_nome(nome), nome) if nome else nome


def alias_di(chiave, tabella=None):
    """Gli alias della macchina canonica `chiave`, passati da chiave_nome(), lei compresa; [] se è ignota."""
    t = tabella_macchine() if tabella is None else tabella
    return sorted({a for a, k in t.items() if k == chiave} | {chiave_nome(chiave)}) if chiave in t.values() else []


def nome_qui():
    """Il nome di questa macchina: il canonico di data/macchine.json (#6416), altrimenti il nome del computer
    sul Mac e l'host altrove. Fa anche da segno VOLTA_DA delle schede e da cartella degli handoff."""
    if sys.platform == "darwin":
        # scutil una volta per processo: chi() lo chiedeva a ogni messaggio, un processo da 20-40 ms ogni
        # volta (revisione, 9/12/2026). Il nome del computer non cambia durante un giro.
        if _NOME_MAC[0] is None:
            try:
                rc, out, _ = lancia(["scutil", "--get", "ComputerName"], timeout=5)
                _NOME_MAC[0] = out.strip() if rc == 0 else ""
            except (OSError, subprocess.SubprocessError):
                _NOME_MAC[0] = ""
        if _NOME_MAC[0]:
            return nome_canonico(_NOME_MAC[0])
    return nome_canonico(platform.node().split(".")[0]) or "Questa macchina"


_NOME_MAC = [None]


def chi(nome):
    """Il nome di `nome` nei messaggi per le persone: "qui" o vuoto è il nome vero di questa macchina, mai
    "qui" (#5534: gli errori dicevano "non parte su qui"). Lo usano anche volta_sposta.py e PREPARA."""
    return nome_qui() if nome in (None, "", "qui") else nome


def macchine(attesa=ATTESA_MACCHINE):
    """Le macchine di Herdr: [{nome, target, stato, perche}]. Senza hc o senza macchine: [].
    None se Herdr non risponde (hc esce male, non fa in tempo, risponde altro): non vuol dire che le
    macchine non ci sono più, e chi chiama tiene quelle di prima."""
    try:
        rc, out, _ = lancia(hc() + ["machine", "ls", "--json"], timeout=attesa)
    except FileNotFoundError:
        return []
    except (OSError, subprocess.SubprocessError):
        return None
    try:
        voci = json.loads(out).get("machines", []) if rc == 0 else None
    except (ValueError, AttributeError):
        voci = None
    if not isinstance(voci, list):
        return None
    return [{"nome": m.get("name") or m.get("host"), "target": m.get("target") or m.get("host"),
             "stato": m.get("state"), "perche": m.get("why")}
            for m in voci if isinstance(m, dict) and (m.get("name") or m.get("host"))]


def leggi_json(out):
    """L'ultima riga JSON di un'uscita: hc exec può mettere avvisi della shell prima."""
    for riga in reversed((out or "").strip().splitlines()):
        riga = riga.strip()
        if riga.startswith("{"):
            return json.loads(riga)
    raise ValueError("nessun JSON nell'uscita")


def entro_il_tetto(argv, entro, entrata=None):
    """lancia() con i secondi che restano alla lettura. Fuori tempo dice quanti erano, non il comando."""
    t = resta(entro)
    if t < 2:
        raise RuntimeError("non ha risposto in tempo")
    try:
        return lancia(argv(t), timeout=t, entrata=entrata)
    except subprocess.TimeoutExpired:
        raise RuntimeError("non ha risposto in %d s" % t) from None


def risposta(d):
    """La risposta della SONDA: {"errore"} vuol dire che la macchina c'è ma l'elenco non si legge."""
    if not isinstance(d, dict):
        raise RuntimeError("risposta che non è un elenco di sessioni")
    if d.get("errore"):
        raise RuntimeError(str(d["errore"])[:200])
    return d


# La riga che avvia la SONDA locale: il tetto T, poi il codice letto da stdin (UTF-8 da PYTHONIOENCODING di lancia()).
AVVIO_LOCALE = "T = %d\nimport sys\nexec(compile(sys.stdin.read(), '<sonda>', 'exec'))"


def sonda_locale(entro=None):
    finto = os.environ.get("VOLTA_SONDA_LOCALE")
    if finto:
        return json.loads(finto)
    # La SONDA viaggia su stdin, come quella remota (22/11/2026, HZ201): nella riga di comando aveva passato
    # i 32.767 caratteri di CreateProcess, e su Windows ogni lettura locale finiva in WinError 206.
    rc, out, err = entro_il_tetto(lambda t: [sys.executable, "-c", AVVIO_LOCALE % max(2, t - 2)], entro, entrata=SONDA)
    if rc != 0:
        raise RuntimeError((err or out).strip()[-200:] or "rc %d" % rc)
    return risposta(leggi_json(out))


# --- il lancio su un'altra macchina (#5580, 17/11/2026) ---------------------------------------------
# Prima c'erano dieci copie di "python3, poi python" (sonda, servizio, nascita, gesti, cambi, spostamento,
# note, carte, capo, registro), e ognuna decideva a modo suo quando riprovare: lo stesso guasto dava
# messaggi diversi. Adesso passano tutte da remoto().

PYTHON = ("python3", "python")
_memoria = {}  # la memoria delle macchine nelle prove (VOLTA_HC senza VOLTA_REMOTI)
_chiave = threading.Lock()
_sentite = set()  # le macchine che hanno già risposto a questo processo


class NonRisponde(RuntimeError):
    """La macchina non risponde: tempo scaduto, linea persa, irraggiungibile. Un altro Python non aiuta."""


def file_remoti():
    """La memoria delle macchine: il Python buono e da quando non rispondono. Sta accanto al registro,
    fuori dalla cartella che volta.js sorveglia (ogni file scritto là gli fa rileggere l'elenco). Nelle
    prove (VOLTA_HC) resta nel processo, così un banco non segna giù le macchine vere; VOLTA_REMOTI la
    sceglie."""
    if os.environ.get("VOLTA_REMOTI"):
        return os.environ["VOLTA_REMOTI"]
    if os.environ.get("VOLTA_HC"):
        return None
    return str(registro.cartella() / "remoti.json")


def memoria(nome=None):
    """{macchina: {python, giu, piena}}, oppure la voce di `nome` ({} se non c'è)."""
    f = file_remoti()
    if f is None:
        d = dict(_memoria)
    else:
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            d = {}
    d = d if isinstance(d, dict) else {}
    if nome is None:
        return d
    v = d.get(nome)
    return v if isinstance(v, dict) else {}


@contextlib.contextmanager
def _blocco_file(f, attesa=2.0):
    """Il lock del sistema su `f`.lock fra processi (flock, msvcrt.locking su Windows), come la SONDA: due Volta
    che ricordano insieme non si perdono più la voce dell'altra (revisione del 7/12, #7325). Se il lock non
    arriva entro `attesa` secondi, o la cartella non si scrive, si va avanti senza: meglio un ricordo perso
    che un giro fermo."""
    fd = None
    try:
        fd = os.open(f + ".lock", os.O_CREAT | os.O_RDWR, 0o600)
    except OSError:
        pass
    preso, scade = False, time.time() + attesa
    while fd is not None and not preso:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_NB | fcntl.LOCK_EX)
            preso = True
        except OSError:
            if time.time() > scade:
                break
            time.sleep(0.05)
    try:
        yield
    finally:
        if fd is not None:
            try:
                if preso and os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, 0)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                os.close(fd)
            except OSError:
                pass


def ricorda(nome, **campi):
    """Aggiorna la memoria di `nome`; un campo None si toglie. Scrive solo se qualcosa cambia: una
    macchina che risponde sempre col suo Python non tocca il file. Lettura e scrittura stanno sotto lo stesso
    lock fra processi, non solo fra thread."""
    f = file_remoti()
    with _chiave, (_blocco_file(f) if f is not None else contextlib.nullcontext()):
        d = memoria()
        prima = d.get(nome) if isinstance(d.get(nome), dict) else {}
        dopo = {k: v for k, v in dict(prima, **campi).items() if v is not None}
        if dopo == prima:
            return
        if dopo:
            d[nome] = dopo
        else:
            d.pop(nome, None)
        if f is None:
            _memoria.clear()
            _memoria.update(d)
            return
        try:
            scrivi_atomico(f, d)
        except OSError:
            pass


def caduta(nome):
    """`nome` non ha risposto: `giu` è l'ora della prima volta, `piena` quella della prova col tetto pieno."""
    v, ora = memoria(nome), time.time()
    ricorda(nome, giu=v.get("giu") or ora, piena=v.get("piena") or ora)


def muta(nome, t, pieno):
    """Un tempo scaduto dopo `t` secondi dice che `nome` è giù (#7492)? No se ha già risposto a questo processo (è
    accesa, e quella chiamata era lunga: gli screenshot delle note), né se la scadenza comune ha lasciato alla
    chiamata meno di FASI["silenzio"] secondi e meno del suo tetto `pieno`. Prima bastava un tetto accorciato, e
    una macchina accesa si leggeva col tetto corto per FASI["riprova"] secondi."""
    return nome not in _sentite and t >= min(pieno, FASI["silenzio"])


def dorme(nome):
    """Vero se `nome` non ha risposto e l'ultima prova col tetto pieno è più giovane di FASI["riprova"]:
    il giro la legge col tetto corto FASI["dorme"]. Prima un Mac che dorme teneva il giro 40 s (17/11/2026)."""
    v = memoria(nome)
    return bool(v.get("giu")) and time.time() - (v.get("piena") or 0) < FASI["riprova"]


# Sotto questi GB liberi la sonda scrive l'avviso "disco" nel registro, al più una volta ogni DISCO_OGNI secondi
# per macchina (7/12/2026: con 170 MB liberi una macchina rispondeva "No space left on device" a ogni hc exec).
DISCO_MINIMO = 5
DISCO_OGNI = 3600


def disco_pieno(nome, libero):
    """Scrive l'avviso del disco quasi pieno di `nome` se `libero` (GB) è sotto DISCO_MINIMO. Vero se l'ha scritto."""
    if not isinstance(libero, (int, float)) or isinstance(libero, bool) or libero >= DISCO_MINIMO:
        return False
    if time.time() - float(memoria(nome).get("disco") or 0) < DISCO_OGNI:
        return False
    ricorda(nome, disco=time.time())
    registro.registra("disco", macchina=nome, esito="pieno", errore="%.1f GB liberi" % libero, livello="avviso")
    return True


def errore_di_hc(out, err):
    """La riga d'errore di hc ({"error": {...}}: macchina irraggiungibile, linea persa), oppure None."""
    for testo in (err, out):
        righe = (testo or "").strip().splitlines()
        if righe and righe[-1].strip().startswith("{"):
            try:
                if isinstance(json.loads(righe[-1]).get("error"), dict):
                    return righe[-1]
            except (ValueError, AttributeError):
                pass
    return None


def linea_persa(riga):
    """Vero se la riga d'errore di hc dice che la linea ssh del core si è rotta durante la chiamata
    ("lost the line to X during the call", kind unavailable): la macchina è accesa, la linea torna da sola.
    Diversa da "X is unreachable", dove Herdr non la raggiunge proprio (7/12/2026)."""
    try:
        e = json.loads((riga or "").strip()).get("error")
    except (ValueError, AttributeError):
        return False
    return isinstance(e, dict) and e.get("kind") == "unavailable" and "lost the line" in str(e.get("message", ""))


# La pausa prima di riprovare una lettura dopo la linea persa: il core riapre la linea in circa un secondo.
PAUSA_LINEA = 1.0


def remoto(nome, codice, args=(), attesa=None, entro=None, entrata=None, nudo=None, riprova=False):
    """`codice` con Python su `nome` via hc exec: l'unico lancio su un'altra macchina di Volta (#5580).

    Prova per primo il Python che ha risposto l'ultima volta da `nome` (memoria), poi l'altro, e passa al
    secondo solo se il primo non è partito: spawn_failed di hc, o 9009 dello stub dello Store su Windows.
    Un Python partito può aver già fatto il lavoro (una nascita), e ripetere lo farebbe due volte.
    Un errore di hc (macchina che dorme, linea persa) o il tempo scaduto fermano subito con NonRisponde:
    il secondo Python non lo aggiusta, e prima costava altri 10-30 s.

    `codice`: testo, o una funzione dei secondi di hc exec che lo dà (la SONDA porta dentro il suo tetto);
    None per il solo `nudo`. `nudo`: un programma provato prima dei Python, con `args` (claude, #5555).
    `entrata`: il testo per stdin (hc exec -i). Tetto: `attesa` secondi, oppure fino a `entro`
    (time.monotonic), mai oltre la scadenza del comando. Torna (rc, out, err, py): `py` è il programma
    partito, None se non è partito niente (allora rc, out, err sono del primo tentativo).

    La linea persa (linea_persa) non segna la macchina come caduta: prima una sola linea rotta per un
    secondo la faceva leggere col tetto corto di FASI["dorme"] per FASI["riprova"] secondi, e via relay o
    alla riconnessione 2 s non bastano, così restava irraggiungibile 10 minuti (registro 1-7/12/2026, 145
    episodi su una macchina accesa). `riprova`: solo per le letture, che si possono ripetere; dopo la linea persa
    aspetta PAUSA_LINEA e ripete una volta, nello stesso tetto. Se anche la seconda perde la linea, la
    macchina è caduta. Una nascita o un gesto non si ripetono mai. Un tempo scaduto la segna solo se muta()."""
    buono = memoria(nome).get("python")
    ordine = ([buono] + [p for p in PYTHON if p != buono]) if buono in PYTHON else list(PYTHON)
    progs = ([nudo] if nudo else []) + (ordine if codice is not None else [])
    fermo = None  # il primo tentativo che non è partito
    for n, prog in enumerate(progs):
        tentativi = 2 if riprova else 1
        for volta in range(tentativi):
            t = pieno = attesa if attesa is not None else FASI["remoto"]
            if entro is not None:
                t = min(t, entro - time.monotonic())
            resta = resta_al_comando()
            if resta is not None:
                t = min(t, resta - 1)
            if t < 1.5:
                raise NonRisponde("%s non ha risposto in tempo" % chi(nome))
            th = max(1, round(t) - (5 if t >= 30 else 1))
            corpo = [prog] if prog == nudo else [prog, "-c", codice(th) if callable(codice) else codice]
            argv = hc() + ["exec", "--on", nome, "--timeout", str(th)] + (["-i"] if entrata is not None else []) \
                + corpo + list(args)
            try:
                rc, out, err = lancia(argv, timeout=t, prova=n < len(progs) - 1, entrata=entrata)
            except subprocess.TimeoutExpired:
                if muta(nome, t, pieno):
                    caduta(nome)
                raise NonRisponde("%s non ha risposto in %d s" % (chi(nome), t)) from None
            except OSError as e:
                raise NonRisponde("%s non risponde: %s" % (chi(nome), str(e)[:160])) from None
            riga = errore_di_hc(out, err) if rc != 0 and not (rc == 9009 or non_parte(out, err)) else None
            if not (riga and linea_persa(riga)):
                break
            ultima = volta == tentativi - 1
            registro.registra("linea persa", macchina=nome, esito="caduta" if ultima and riprova else
                              ("riprovo" if not ultima else "non ripeto"), livello="avviso")
            if ultima:
                if riprova:
                    caduta(nome)
                raise NonRisponde("%s non risponde: %s" % (chi(nome), errore_hc(riga)))
            time.sleep(PAUSA_LINEA)
        if rc != 0 and (rc == 9009 or non_parte(out, err)):
            fermo = fermo or (rc, out, err)
            continue
        if riga:
            caduta(nome)
            raise NonRisponde("%s non risponde: %s" % (chi(nome), errore_hc(riga)))
        _sentite.add(nome)
        ricorda(nome, giu=None, piena=None, **({"python": prog} if prog in PYTHON else {}))
        return rc, out, err, prog
    rc, out, err = fermo or (1, "", "nessun Python")
    return rc, out, err, None


def ultima_riga(out, err, rc):
    """L'ultima riga d'errore di un comando per le persone, oppure "rc N"."""
    testo = (err or out or "").strip()
    return errore_hc(testo.splitlines()[-1]) if testo else "rc %d" % rc


# L'età in secondi di una lettura che il giro di un'altra Volta accetta (step 6, #5583): la Volta della macchina
# la rifà ogni 10 s (OGNI di volta.js), e con 12 s le altre la trovano quasi sempre fatta.
LETTURA_S = 12


_COMPRESSE = {}


def sonda_compressa(testo):
    """La sonda compressa per stdin, calcolata una volta per testo: il giro la rifaceva per ogni macchina,
    con zlib al livello 9 (revisione, 9/12/2026)."""
    if testo not in _COMPRESSE:
        _COMPRESSE[testo] = base64.b64encode(zlib.compress(senza_commenti(testo).encode(), 9)).decode()
    return _COMPRESSE[testo]


def sonda_remota(nome, entro=None, fresca=False):
    """La sonda su un'altra macchina, con remoto(). Python e l'elenco nudo di claude agents dividono lo
    stesso tetto (`entro`), che vale anche per hc exec e per claude agents dentro la sonda. Senza `fresca`
    la macchina può rispondere con una lettura di meno di LETTURA_S secondi (C nella SONDA); un gesto
    vuole una lettura nuova."""
    if entro is None:
        entro = time.monotonic() + resta(None)
    # La sonda viaggia su stdin (hc exec -i, come le note e Sposta), compressa; nella riga resta l'avvio. Nella
    # riga la sonda era arrivata a 7940 caratteri dei 8191 di cmd.exe, e la lettura condivisa la portava a
    # 8316 (step 6, 18/11/2026): neanche lzma la teneva sotto 8000.
    compressa = sonda_compressa(SONDA_REMOTA)
    eta = 0 if fresca else LETTURA_S
    sonda = lambda t: ("T=%d;C=%d;import sys,base64,zlib;exec(zlib.decompress(base64.b64decode(sys.stdin.read())))"  # noqa: E731
                       % (max(2, t - 3), eta))
    try:
        rc, out, err, py = remoto(nome, sonda, entro=entro, attesa=ATTESA_LETTURA, entrata=compressa, riprova=True)
        if py:
            if rc != 0:
                raise RuntimeError(ultima_riga(out, err, rc))
            try:
                return risposta(leggi_json(out))
            except ValueError:
                raise RuntimeError("risposta senza JSON") from None
        # senza Python: l'elenco nudo di claude agents, senza progetto né ultime parole
        rc, out, err, py = remoto(nome, None, ["agents", "--json"], entro=entro, attesa=ATTESA_LETTURA, nudo="claude",
                                  riprova=True)
    except NonRisponde as e:
        raise RuntimeError(str(e)) from None
    if py is None:
        return {"claude": None, "sessioni": []}  # né Python né Claude: non è una macchina di Volta
    if rc != 0:
        raise RuntimeError(ultima_riga(out, err, rc))
    sessioni = elenco(out) if (out or "").strip() else []  # noqa: F821 (elenco viene da ELENCO)
    if sessioni is None:
        raise RuntimeError("claude agents: risposta senza elenco")
    return {"claude": "claude", "sessioni": sessioni}


def errore_hc(riga):
    """La riga d'errore di hc per le persone: hc scrive {"error": {"message": ...}}, e quel JSON
    finiva intero sulla riga della sessione. Resta il solo messaggio; una riga qualunque resta com'è."""
    riga = (riga or "").strip()
    if riga.startswith("{"):
        try:
            e = json.loads(riga).get("error")
            if isinstance(e, dict) and e.get("message"):
                return str(e["message"])[:200]
        except (ValueError, AttributeError):
            pass
    return riga[:200]


def non_parte(out, err):
    """hc exec dice spawn_failed quando il programma non c'è sulla macchina."""
    return '"spawn_failed"' in (out or "") + (err or "")


def ssh_bin():
    return SSH_WIN if os.name == "nt" and os.path.exists(SSH_WIN) else "ssh"


def argv_attach(voce, corto):
    """L'argv che aggancia la sessione `corto` da questa macchina: claude attach qui, ssh -t altrove."""
    if voce["questa"]:
        return [voce["claude"], "attach", corto]
    return [ssh_bin(), "-t", voce["target"], voce["claude"], "attach", corto]


def raccogli(viste=None, prima=None, entro=None, fresca=False, parziale=None):
    """Le voci per macchina, interrogate in parallelo: questa per prima, poi quelle di Herdr.
    `viste`: gli host in cui Volta ha già visto Claude (dal documento di prima). Una macchina che non
    risponde e dove Claude non si è mai visto resta fuori: può essere un server senza Claude.
    `prima`: le macchine del documento di prima. Se Herdr non dice le macchine restano quelle,
    irraggiungibili, con le righe dell'ultima lettura: prima sparivano tutte, sessioni comprese.
    `entro`: la scadenza della lettura (time.monotonic), la stessa per Herdr e per ogni macchina.
    `fresca`: un giro chiesto da un gesto, che non accetta le letture già fatte sulle altre macchine.
    `parziale`: chiamata con le voci pronte appena risponde questa macchina, e di nuovo a ogni altra che
    risponde, finché ne manca una (D1, 24/11/2026). Una macchina già vista e ancora in lettura entra come
    segnaposto `in_lettura`. Prima il giro aspettava la più lenta, e con lei anche le sessioni di questa
    macchina."""
    if entro is None:
        entro = time.monotonic() + attesa_lettura() - MARGINE_LETTURA
    qui = {"macchina": nome_qui(), "host": "qui", "questa": True, "target": None}
    note = macchine(max(2, min(ATTESA_MACCHINE, resta(entro) // 3)))
    if note is None:
        altre = [{"macchina": nome_canonico(m.get("macchina") or m["host"]), "host": m["host"], "questa": False, "target": None,
                  "irraggiungibile": "Herdr non dice le macchine: sono quelle dell'ultima lettura"}
                 for m in (prima or []) if isinstance(m, dict) and isinstance(m.get("host"), str)
                 and m["host"] != "qui" and not m.get("questa")]
    else:
        altre = [{"macchina": nome_canonico(m["nome"]), "host": m["nome"], "questa": False, "target": m["target"],
                  "stato_hc": m["stato"], "perche": m["perche"]} for m in note]

    def una(v):
        if "irraggiungibile" in v:
            return v
        if not v["questa"] and v.get("stato_hc") not in (None, "connected"):
            v["irraggiungibile"] = (v.get("perche") or "Herdr non la raggiunge")[:200]
            # Herdr stesso non la raggiunge (#7317, 7/12/2026): spenta o fuori rete, non una lettura guasta.
            # Il giro non la conta come parziale e il Direttore la mostra in grigio, non in rosso.
            if v.get("stato_hc") == "unreachable":
                v["spenta"] = True
            return v
        fine = entro
        if not v["questa"]:
            # una macchina che non ha risposto (un Mac che dorme) col tetto corto, e col pieno ogni
            # FASI["riprova"] secondi: il giro non la aspetta 40 s a ogni lettura (#5580)
            if dorme(v["host"]):
                fine = min(entro, time.monotonic() + FASI["dorme"] + 0.5)
            elif memoria(v["host"]).get("giu"):
                ricorda(v["host"], piena=time.time())
        with registro.Durata("lettura", macchina="qui" if v["questa"] else v["host"]) as dura:
            try:
                d = sonda_locale(entro) if v["questa"] else sonda_remota(v["host"], fine, fresca)
            except Exception as e:  # spenta, in stop, rete giù: lo si dice e si va avanti
                v["irraggiungibile"] = str(e)[:200]
                dura.esito, dura.errore = "irraggiungibile", v["irraggiungibile"]
                return v
            # nel registro: la macchina ha dato una lettura già fatta (condivisa) o l'ha rifatta (nuova)
            dura.campi["come"] = "condivisa" if d.get("condivisa") is True else "nuova"
        v["claude"] = d.get("claude")
        v["sessioni"] = d.get("sessioni") or []
        if isinstance(d.get("nascita"), dict):
            v["nascita"] = d["nascita"]
        if d.get("giudice") in ("acceso", "spento"):
            v["giudice"] = d["giudice"]
        disco_pieno(v["host"], d.get("libero_gb"))
        return v

    voci = [qui] + altre
    viste = set(viste or ())

    def di_volta(v):
        # una macchina che risponde ma non ha Claude Code (un server, un Raspberry) non è di Volta
        return bool(v.get("claude")) or ("irraggiungibile" in v and (v["questa"] or v["host"] in viste))

    # i segnaposto nascono prima dei fili: una copia della voce mentre un filo la cambia non è sicura
    attese = [{"macchina": v["macchina"], "host": v["host"], "questa": v["questa"], "in_lettura": True} for v in voci]
    pronte = {}
    with ThreadPoolExecutor(max_workers=max(1, len(voci))) as ex:
        futuri = {ex.submit(una, v): i for i, v in enumerate(voci)}
        for f in as_completed(futuri):
            pronte[futuri[f]] = f.result()
            if parziale and 0 in pronte and len(pronte) < len(voci):
                parziale([pronte[i] if i in pronte else attese[i] for i in range(len(voci))
                          if (di_volta(pronte[i]) if i in pronte else attese[i]["host"] in viste)])
    return [v for v in (pronte[i] for i in range(len(voci))) if di_volta(v)]


def gia_viste(precedente):
    return {m.get("host") for m in (precedente or {}).get("macchine", [])}


def nascita(s):
    """L'ora di nascita di una sessione (startedAt di claude agents, in millisecondi) come data ISO:
    tiene il posto dell'ultima interazione quando la trascrizione manca o non si legge, così "da quanto"
    dice qualcosa, e va nel campo "nata", che tiene ferma la riga nell'elenco di Volta (27/11/2026).
    Vuoto se manca anche quella."""
    t = s.get("startedAt")
    if isinstance(t, bool) or not isinstance(t, (int, float)) or t <= 0:
        return ""
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t / 1000))
    except (OverflowError, OSError, ValueError):
        return ""


# Il tetto delle cartelle delle sessioni in un giro (#6111, 19/11/2026): con Documenti appeso ogni isdir
# aspettava 20-40 s, il giro passava il suo tetto e l'avviso del permesso non arrivava mai.
CARTELLE_S = 3


def cartelle_vive(cartelle, tetto=CARTELLE_S):
    """cartella_viva per ogni cartella, tutte insieme entro `tetto` secondi. Torna (vive, appesa): vive ha
    None per una cartella non finita in tempo; appesa dice se qualcuna non è finita. I fili rimasti fermi
    in isdir sono demoni: il giro non li aspetta per uscire."""
    vive = {}

    def una(c):
        vive[c] = cartella_viva(c)

    fili = []
    for c in dict.fromkeys(x for x in cartelle if isinstance(x, str) and x):
        f = threading.Thread(target=una, args=(c,), daemon=True)
        f.start()
        fili.append(f)
    fine = time.monotonic() + tetto
    for f in fili:
        f.join(max(0, fine - time.monotonic()))
    return dict(vive), any(f.is_alive() for f in fili)


def segna_permesso(v, motivo):
    """Segna la macchina `v` col permesso di macOS in attesa; l'ora di un permesso già noto resta."""
    n = v.get("nascita") if isinstance(v.get("nascita"), dict) else {}
    if n.get("permesso") is True:
        return
    v["nascita"] = {"rotta": True, "permesso": True, "da": time.strftime("%Y-%m-%dT%H:%M:%S"), "motivo": motivo}


def cartella_viva(c):
    """La cartella in cui aprire la scheda di una sessione di questa macchina: la sua, oppure, se non c'è più
    (un worktree tolto), la madre più vicina che c'è. Herdr non apre una scheda in una cartella che manca,
    e il clic restava su "La apro…" senza dire niente (#5669, 14/11/2026). Fino alla radice: la casa."""
    if not isinstance(c, str) or not c:
        return None
    p = c
    while not os.path.isdir(p):
        q = os.path.dirname(p)
        if q == p:
            return os.path.expanduser("~")
        p = q
    return p


# I tipi della carta: ciò che può fare solo la persona, come lo scrive hooks/carta-sessione.py, più scelta e review.
TIPI_CARTA = ("invio", "pagamento", "segreto", "otp", "oauth", "gesto", "permesso", "scelta", "review")


def carta_di(c):
    """La carta della Coda (#5719) coi tetti di Volta: domanda 600, opzioni 6 da 80, prove e link 4.
    Una carta che non è un oggetto, o senza domanda né opzioni, non c'è: la Coda fa la carta minima."""
    if not isinstance(c, dict):
        return None

    def corto(x, n):
        return x.strip()[:n] if isinstance(x, str) else ""

    def alpiu(x, quanti, n):
        return [t for t in (corto(v, n) for v in (x if isinstance(x, list) else [])[:quanti]) if t]
    q = c.get("quando")
    out = {"tipo": c.get("tipo") if c.get("tipo") in TIPI_CARTA else "scelta",
           "fonte": "menu" if c.get("fonte") == "menu" else "testo",
           "quando": q if isinstance(q, (int, float)) and not isinstance(q, bool) and q > 0 else 0,
           "esito": corto(c.get("esito"), 200), "domanda": corto(c.get("domanda"), 600),
           "opzioni": alpiu(c.get("opzioni"), 6, 80), "raccomandazione": corto(c.get("raccomandazione"), 300),
           "prove": alpiu(c.get("prove"), 4, 400), "link": alpiu(c.get("link"), 4, 400), "menu": c.get("menu") is True}
    # il perché del giudice dei permessi, su una carta "permesso" (Fase 2 dell'Orchestratore)
    if corto(c.get("motivo"), 200):
        out["motivo"] = corto(c.get("motivo"), 200)
    return out if out["domanda"] or out["opzioni"] else None


# I tetti della ripartenza: voci in tutto, caratteri per campo, età massima in secondi. Le voci sono 300 dal
# 25/11/2026 (#6687): a 60, su 85 task di Volta 25 non arrivavano alla checklist. Lo stesso tetto di VOCI in
# ripartenza-scrivi.py della config e in bin/ripartenza.py di Arturo.
RIPARTENZA_VOCI = 300
RIPARTENZA_VECCHIA = 2 * 24 * 3600


def ripartenza_di(r, adesso=None):
    """La ripartenza di /inizio (ripartenza-scrivi.py) coi tetti di Volta: 300 voci, testo e riga sotto 200,
    marca 60, nomi 80. Una ripartenza senza voci, o più vecchia di due giorni, non c'è."""
    if not isinstance(r, dict):
        return None

    def corto(x, n):
        return " ".join(x.split())[:n] if isinstance(x, str) else ""

    def intero(x):
        return x if isinstance(x, int) and not isinstance(x, bool) else None
    q = r.get("quando")
    q = q if isinstance(q, (int, float)) and not isinstance(q, bool) and q > 0 else 0
    if not q or (adesso or time.time()) - q > RIPARTENZA_VECCHIA:
        return None
    filoni, quante, visti = [], 0, set()
    for f in (r.get("filoni") if isinstance(r.get("filoni"), list) else [])[:12]:
        if not isinstance(f, dict):
            continue
        voci = []
        for v in (f.get("voci") if isinstance(f.get("voci"), list) else []):
            if quante >= RIPARTENZA_VOCI:
                break
            n, testo = intero(v.get("n")) if isinstance(v, dict) else None, corto(v.get("testo"), 200) if isinstance(v, dict) else ""
            if n is None or n in visti or not testo:
                continue
            visti.add(n)
            quante += 1
            voci.append({"n": n, "id": intero(v.get("id")), "testo": testo,
                         "marca": corto(v.get("marca"), 60), "sotto": corto(v.get("sotto"), 200)})
        if voci:
            filoni.append({"nome": corto(f.get("nome"), 80), "voci": voci})
    if not filoni:
        return None
    p = r.get("partenza") if isinstance(r.get("partenza"), dict) else {}
    return {"quando": q, "progetto": corto(r.get("progetto"), 80), "titolo": corto(r.get("titolo"), 200),
            "filoni": filoni, "partenza": {"n": intero(p.get("n")), "motivo": corto(p.get("motivo"), 200)}
            if intero(p.get("n")) is not None else None}


def errore_riga(e):
    """L'errore della riga (#5882): { tipo, quando, sblocco } con sblocco in secondi o None, oppure None."""
    if not isinstance(e, dict) or e.get("tipo") not in ("limite", "connessione", "login", "interrotta") or not isinstance(e.get("quando"), str):
        return None
    t = e.get("sblocco")
    return {"tipo": e["tipo"], "quando": e["quando"][:40],
            "sblocco": t if isinstance(t, (int, float)) and not isinstance(t, bool) and t > 0 else None}


# Lo stesso tetto di GIUDIZI_SI nella SONDA (APPROVATI_MAX di sessioni.js): la SONDA gira da sola sulle altre
# macchine e non vede le costanti di qui.
GIUDIZI_SI = 20


def giudizi_riga(g):
    """I giudizi dei permessi di oggi coi tetti di Volta: { si, tutti, ultimi: [{ quando, riga, motivo }] al più GIUDIZI_SI,
    ultimo: { quando, decisione, riga, motivo } }, righe da 160 e motivi da 160. None senza giudizi."""
    if not isinstance(g, dict):
        return None

    def num(x):
        return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0 else 0

    def voce(v):
        if not isinstance(v, dict):
            return None
        return {"quando": num(v.get("quando")), "decisione": v.get("decisione") if v.get("decisione") in ("si", "persona", "fisso") else "persona",
                "riga": " ".join(str(v.get("riga") or "").split())[:160], "motivo": " ".join(str(v.get("motivo") or "").split())[:160]}
    ultimi = [x for x in (voce(v) for v in (g.get("ultimi") if isinstance(g.get("ultimi"), list) else [])[-GIUDIZI_SI:]) if x]
    return {"si": int(num(g.get("si"))), "tutti": int(num(g.get("tutti"))), "ultimi": ultimi, "ultimo": voce(g.get("ultimo"))}


def tentativi_riga(r):
    """I tentativi della ripresa da sola scritti da RIPRESA: [{ ora, errore, tipo, mancata? }], al più gli
    ultimi 8 (due veri, e tre consegne mancate per errore)."""
    tt = r.get("tentativi") if isinstance(r, dict) else None
    return [{"ora": x["ora"][:40], "errore": str(x.get("errore") or "")[:40], "tipo": str(x.get("tipo") or "")[:12],
             **({"mancata": True} if x.get("mancata") is True else {})}
            for x in (tt if isinstance(tt, list) else []) if isinstance(x, dict) and isinstance(x.get("ora"), str)][-8:]


def righe(voci):
    """Da raccogli() all'elenco piatto: una riga per sessione. Segna la voce di questa macchina col permesso
    se le cartelle delle sessioni non rispondono entro CARTELLE_S."""
    out = []
    for v in voci:
        vive = {}
        if v.get("questa"):
            # con il permesso già noto (la SONDA ha provato Documenti) le cartelle non si guardano: aperture.js
            # apre la scheda nella cartella della sessione
            if not (isinstance(v.get("nascita"), dict) and v["nascita"].get("permesso") is True):
                vive, appesa = cartelle_vive([s.get("cwd") for s in v.get("sessioni") or []])
                if appesa:
                    segna_permesso(v, "la cartella di una sessione non si legge: oltre %d s" % CARTELLE_S)
        for s in v.get("sessioni") or []:
            sid = s.get("sessionId") or ""
            if not sid:
                continue
            fondo = s.get("kind") == "background"
            senza = fondo and not s.get("pid") and not s.get("status") and stato(s) != "errore"
            # claude attach, stop, logs e respawn vogliono l'id del lavoro in background, che resta
            # quello della nascita: dopo /clear o una rotazione il sessionId cambia e il suo inizio
            # non aggancia più ("No job matching"). Un'interattiva non ha lavoro: l'inizio del sessionId.
            lavoro = s.get("id") if fondo else None
            ospite = None if fondo else s.get("terminale")
            corto = lavoro if isinstance(lavoro, str) and re.fullmatch(r"[0-9A-Za-z-]{4,64}", lavoro) else sid[:8]
            out.append({
                "macchina": v["macchina"], "host": v["host"], "questa": v["questa"],
                "sessionId": sid, "id": corto, "nome": s.get("name") or corto,
                "progetto": s.get("progetto"), "titolo": s.get("titolo"), "sintesi": s.get("sintesi"), "stato": stato(s), "aspetta": s.get("waitingFor"),
                "tipo": "background" if fondo else "interattiva",
                # un'interattiva va prima portata in background, poi si aggancia
                "attach": argv_attach(v, corto) if fondo else None,
                # la scheda di Herdr che la ospita, se è partita lì dentro: il clic la porta davanti
                "terminale": ospite if isinstance(ospite, str) and re.fullmatch(r"t[0-9a-z]{1,12}", ospite) else None,
                "cartella": s.get("cwd"), "ultimo": s.get("ultimo") or nascita(s),
                # dove lavora adesso, dall'ultima riga della trascrizione (#7115): luogo.js li mostra
                "lavoraIn": s.get("lavoraIn") or "", "ramo": s.get("ramo") or "",
                # l'ora di nascita: tiene ferma la riga nell'elenco, che non segue più il lavoro (27/11/2026)
                "nata": nascita(s),
                # dove si apre la scheda (cartella_viva): solo qui, la cartella di un'altra macchina non si guarda
                "cartellaViva": vive.get(s.get("cwd")) if v["questa"] else None,
                "risposta": (s.get("risposta") or "")[:420], "azione": s.get("azione") or "",
                # le fasi di Volta (#5366): ultimo messaggio vero, fine dell'ultimo testo, chi ha parlato
                "interazione": s.get("interazione") or "", "coda": (s.get("coda") or "")[-300:],
                "chi": s.get("chi") or "", "fineFatta": s.get("fineFatta") is True,
                # l'ultimo messaggio della persona che non è /fine: una sessione riaperta durante il congedo
                "persona": s.get("persona") if isinstance(s.get("persona"), str) else "",
                # il nome dato a mano (--name, /rename): solo da qui si riconosce una prova (#6245)
                "nomeDato": s.get("nomeDato") if isinstance(s.get("nomeDato"), str) else "",
                # il primo messaggio della persona, il compito: il capo legge lì il #id del task tenuto (#6400)
                "primo": s.get("primo")[:400] if isinstance(s.get("primo"), str) else "",
                # la ripresa da sola (#5882): l'errore che ha chiuso il turno, l'ultimo turno riuscito e
                # i tentativi già fatti su quella macchina
                "errore": errore_riga(s.get("errore")),
                # l'ora di un errore API di qualsiasi tipo in fondo al turno: un /fine così non ha salvato (#7506)
                "fineErrata": s.get("fineErrata")[:40] if isinstance(s.get("fineErrata"), str) else "",
                "riuscita": s.get("riuscita") if isinstance(s.get("riuscita"), str) else "",
                "ripresa": tentativi_riga(s.get("ripresa")),
                # ripresa da un congedo di Volta (/fine dopo ⌘W): la persona l'aveva chiusa
                "congedo": s.get("congedo") is True,
                "daPortare": s.get("daPortare") if isinstance(s.get("daPortare"), str) else None,
                "daIniziare": s.get("daIniziare") if isinstance(s.get("daIniziare"), str) else None,
                # la carta della Coda (#5719): cosa chiede la sessione, con opzioni e raccomandazione
                "carta": carta_di(s.get("carta")),
                # la ripartenza di /inizio, per la checklist con le note (17/11/2026)
                "ripartenza": ripartenza_di(s.get("ripartenza")),
                # i permessi giudicati da Arturo oggi (Fase 2 dell'Orchestratore): conti e ultimi sì
                "giudizi": giudizi_riga(s.get("giudizi")),
                # In background senza processo e senza status ci sono due casi (#5495, 13/11/2026).
                # chiusa: fermata con claude stop ("stopped") o dopo /fine come ultimo messaggio, cioè
                # il congedo di ⌘W. Volta non la mostra più; una in errore resta, per Riavvia.
                # dorme: ritirata dal servizio di Claude (ferma da un'ora, 8 con Remote Control, 60 s
                # con poca memoria) o rimasta senza processo dopo un riavvio. Resta nell'elenco e nel
                # giro: claude attach la riprende. Spostata su un'altra macchina (volta_sposta.py): chiusa,
                # perché claude stop lascia "done" una sessione che aveva finito il turno (#5537).
                # Una che aspetta una risposta dopo /fine (state "blocked" o "waiting", #5760, 16/11/2026) non è
                # chiusa: /fine ha chiesto qualcosa e non ha finito. Prima Volta la nascondeva e la domanda
                # restava senza risposta; ora dorme, e l'elenco e la Coda la mostrano con la domanda.
                "chiusa": senza and chiusa_senza(s),
                "dorme": senza and not chiusa_senza(s),
            })
    return out


# La versione di sessioni.json (#5584): la legge normalizza() di sessioni.js, che ha la stessa costante e la
# lista dei campi di righe() (RIGA_VUOTA). Un campo nuovo va nei due file, e HZ231 li confronta.
VERSIONE_SESSIONI = 1


def documento(voci, precedente=None, adesso=None):
    """Il documento di Volta. Una macchina che non risponde tiene le righe dell'ultima lettura buona, segnate vecchia;
    una ancora in lettura (`in_lettura`, D1) le tiene come erano, e non si segna irraggiungibile."""
    adesso = adesso or time.strftime("%Y-%m-%dT%H:%M:%S")
    sessioni = righe(voci)
    elenco = []
    tabella = tabella_macchine()
    for v in voci:
        voce = {"macchina": v["macchina"], "host": v["host"], "questa": v["questa"]}
        # gli alias della macchina (#6416): i segni VOLTA_DA scritti col nome di prima e le etichette `macchina:`
        # delle schede progetto (macchinaDelProgetto) la riconoscono anche dopo il nome canonico
        if alias := alias_di(v["macchina"], tabella):
            voce["alias"] = alias
        if isinstance(v.get("nascita"), dict):
            voce["nascita"] = v["nascita"]
        if v.get("giudice") in ("acceso", "spento"):
            voce["giudice"] = v["giudice"]
        if "irraggiungibile" in v:
            voce["irraggiungibile"] = v["irraggiungibile"]
        if v.get("spenta"):
            voce["spenta"] = True
        # Una macchina ancora in lettura (D1) tiene le righe di prima così com'erano: segnate vecchia a ogni
        # scrittura parziale, nella colonna di Volta sparivano, cambiavano posto e stato e tornavano un secondo
        # dopo, a ogni giro (9/12/2026, "le sessioni delle altre macchine continuano a ricaricarsi").
        if "irraggiungibile" in v:
            sessioni += [dict(r, vecchia=True) for r in (precedente or {}).get("sessioni", [])
                         if r.get("host") == v["host"]]
        elif v.get("in_lettura"):
            sessioni += [dict(r) for r in (precedente or {}).get("sessioni", []) if r.get("host") == v["host"]]
        elenco.append(voce)
    return {"versione": VERSIONE_SESSIONI, "letto": adesso, "macchine": elenco, "sessioni": alleggerisci(sessioni)}


# readTextFile di Herdr legge al massimo 1 MiB: oltre, Volta terrebbe per sempre l'elenco di prima (#7885). Il margine
# copre le macchine, le chiavi del documento e il testo che la fine riga di Windows allunga.
SESSIONI_MAX = 900_000


def alleggerisci(sessioni, limite=SESSIONI_MAX):
    """Le stesse righe sotto `limite` byte: cedono le checklist, dalla più vecchia. Senza checklist nel file, la
    sessione resta nell'elenco e la sua checklist si rivede al prossimo /inizio."""
    pesa = lambda x: len(json.dumps(x, ensure_ascii=False).encode("utf-8", "replace")) + 2  # noqa: E731
    peso = sum(pesa(r) for r in sessioni)
    if peso <= limite:
        return sessioni
    togli = set()
    for i in sorted((i for i, r in enumerate(sessioni) if r.get("ripartenza")), key=lambda i: sessioni[i]["ripartenza"].get("quando") or 0):
        if peso <= limite:
            break
        peso -= pesa(sessioni[i]["ripartenza"])
        togli.add(i)
    return [dict(r, ripartenza=None) if i in togli else r for i, r in enumerate(sessioni)]


# sessioni.json si riscrive solo se cambia qualcosa oltre a `letto` (step 5 del piano di revisione, 17/11/2026):
# ogni scrittura fa rileggere e ridisegnare l'elenco a ogni Volta della macchina, e col giro a 10 s quasi
# tutti i giri non cambiano niente. Almeno ogni RISCRIVI_S si riscrive lo stesso: `letto` e l'ora del file
# restano freschi per chi li guarda (il capo rilegge con la sonda un file più vecchio di 15 minuti).
RISCRIVI_S = 300


def da_riscrivere(percorso, dati, precedente, adesso=None):
    """Vero se sessioni.json va riscritto: senza file, con un contenuto diverso a parte `letto`, o vecchio."""
    if not isinstance(precedente, dict):
        return True
    togli = lambda d: {k: v for k, v in d.items() if k != "letto"}  # noqa: E731
    if json.dumps(togli(dati), sort_keys=True) != json.dumps(togli(precedente), sort_keys=True):
        return True
    try:
        return (adesso or time.time()) - os.path.getmtime(os.path.expanduser(percorso)) >= RISCRIVI_S
    except OSError:
        return True


def cambia_per(dati, scritto, pronti):
    """Vero se le macchine `pronti` (gli host che hanno già risposto) dicono qualcosa di diverso da `scritto`,
    l'ultimo sessioni.json scritto. Le macchine ancora in lettura non contano (D1): così un giro che non
    cambia niente non scrive il file due volte."""
    if not isinstance(scritto, dict):
        return True

    def parte(d):
        return json.dumps([[m for m in d.get("macchine") or [] if isinstance(m, dict) and m.get("host") in pronti],
                           [r for r in d.get("sessioni") or [] if isinstance(r, dict) and r.get("host") in pronti]],
                          sort_keys=True)
    return parte(dati) != parte(scritto)


# L'attesa prima del secondo tentativo di scrittura di sessioni.json, in secondi.
PAUSA_SCRITTURA = 0.5


def scrivi_atomico(percorso, dati):
    percorso = os.path.expanduser(percorso)
    os.makedirs(os.path.dirname(percorso) or ".", exist_ok=True)
    tmp = "%s.%d.tmp" % (percorso, os.getpid())
    # un guasto (disco pieno, il file tenuto aperto da un lettore su Windows) non lascia il .tmp sul disco
    # (revisione, 9/12/2026): prima ne restava uno per pid a ogni guasto
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(dati, fh, ensure_ascii=False)
        os.replace(tmp, percorso)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def claude_per_hc_run(d):
    """Il claude da lanciare con hc run: il percorso intero che SERVIZIO ha trovato sulla macchina (#5560),
    perché sul Mac il terminale di herdr-core non ha ~/.local/bin nel PATH. Solo un percorso assoluto che
    finisce in claude o claude.exe; altrimenti "claude" nudo, come lo trova il PATH di Windows."""
    cl = d.get("claude")
    if isinstance(cl, str) and (cl.startswith("/") or re.match(r"[A-Za-z]:[\\/]", cl)) \
            and re.search(r"[\\/]claude(\.exe)?$", cl) and not re.search(r"[\x00-\x1f]", cl):
        return cl
    return "claude"


def servizio(nome):
    """Il servizio di Claude acceso su `nome` ("qui" o vuoto = questa macchina), con SERVIZIO (#5208).

    Su un'altra macchina gira con remoto(). Se la macchina risponde "hc-run"
    (Windows senza l'attività di servizio-claude.ps1, Mac senza il LaunchAgent), il servizio nasce in un terminale di herdr-core
    con hc run: vive nella sessione grafica e non muore con chi lo chiede. Mai da ssh.
    Tutto entro ATTESA_SERVIZIO secondi (#5214). Torna {"come"} oppure {"errore"}."""
    codice = "import base64;exec(base64.b64decode('%s'))" % base64.b64encode(SERVIZIO.encode()).decode()
    entro = time.monotonic() + ATTESA_SERVIZIO
    qui = nome in (None, "", "qui")

    def chiedi():
        t = min(90, int(entro - time.monotonic()))
        if t < 5:
            return {"errore": "nessuna risposta in %d s" % ATTESA_SERVIZIO}
        try:
            if qui:
                rc, out, err = lancia([sys.executable, "-c", codice, "qui"], timeout=t + 5)
            else:
                rc, out, err, py = remoto(nome, codice, ["remoto"], attesa=t + 5)
                if py is None:
                    return {"errore": "nessun Python"}
        except NonRisponde as e:
            return {"errore": str(e)[:200], "irraggiungibile": True}
        except (OSError, subprocess.SubprocessError) as e:
            return {"errore": str(e)[:160]}
        try:
            return leggi_json(out)
        except ValueError:
            return {"errore": ultima_riga(out, err, rc)}

    d = chiedi()
    if d.get("serve") == "hc-run":
        try:
            rc, out, err = lancia(hc() + ["run", "--on", nome, "--name", "servizio-claude", "--no-parent", "--rm",
                                          "--bg", claude_per_hc_run(d), "daemon", "run"],
                                  timeout=max(5, min(60, int(entro - time.monotonic()))))
        except (OSError, subprocess.SubprocessError) as e:
            return {"errore": "hc run non risponde: %s" % str(e)[:160]}
        if rc != 0:
            testo = (err or out).strip()
            return {"errore": "hc run: " + (testo.splitlines()[-1][:160] if testo else "rc %d" % rc)}
        d = {}
        for _ in range(6):  # il terminale parte subito, il servizio dopo qualche secondo
            time.sleep(2)
            d = chiedi()
            if d.get("acceso"):
                return {"come": "terminale di Herdr"}
            if d.get("serve") != "hc-run":
                break
        return {"errore": d.get("errore") or "acceso con hc run, ma non risponde ancora"}
    if d.get("acceso"):
        return {"come": d.get("come")}
    return dict({"errore": d.get("errore") or "nessuna risposta"}, **segni(d, "irraggiungibile"))


def segni(d, *nomi):
    """I segni veri di una risposta che chi chiama deve vedere accanto all'errore (#7506)."""
    return {k: True for k in nomi if d.get(k) is True}


def nasci(nome, prompt="", progetto=None, cartella=None, riprendi=None, titolo=None, stessa=False, lavoro=None,
          verifica=False, congedo=False):
    """Una sessione nuova in background su `nome`, con una riga "lancio" nel registro di Volta (#7054,
    7/12/2026). La riga dice com'è andata e, se NASCI è arrivato a claude --bg, la cartella, la fiducia
    letta in ~/.claude.json in quel momento, la casa, la cartella della config e il codice d'uscita.
    Così un "Workspace not trusted" su una cartella fidata si ricostruisce dal registro. La sola
    verifica della fiducia non lancia niente e non scrive quella riga. Una cartella trovata non fidata, anche dalla
    verifica, lascia la riga "fiducia" (#7320): cosa ha fatto fida_worktree e cosa legge fidata() dopo."""
    t, traccia = time.monotonic(), {}
    esito = _nasci(nome, prompt, progetto, cartella, riprendi, titolo, stessa, lavoro, verifica, traccia, congedo)
    if traccia.get("worktree"):
        dopo = esito.get("fidata") if "fidata" in esito else traccia.get("fidata")
        presa = traccia["worktree"] == "scritta" and dopo is not False
        registro.registra("fiducia", macchina="qui" if nome in (None, "", "qui") else nome, sid=lavoro or esito.get("id"),
                          esito="ok" if presa else "non fidata", livello="info" if presa else "avviso",
                          errore=None if presa else traccia["worktree"], cartella=traccia.get("cartella") or cartella,
                          fidata=str(dopo).lower(), come="verifica" if verifica else "lancio")
    if not verifica:
        registro.registra("lancio", macchina="qui" if nome in (None, "", "qui") else nome,
                          sid=esito.get("id"), ms=(time.monotonic() - t) * 1000,
                          esito="errore" if esito.get("errore") else "ok", errore=esito.get("errore"),
                          come="fork" if riprendi and not stessa else "ripresa" if riprendi else "nuova",
                          progetto=progetto, cartella=traccia.get("cartella"),
                          fidata=None if "fidata" not in traccia else str(traccia["fidata"]).lower(),
                          casa=traccia.get("casa"), config=traccia.get("config"), rc=traccia.get("rc"))
    return esito


# Dopo il sonno del Mac herdr-core tiene l'esito di prima ("no answer within 20 s") finché non riapre la linea, e una
# nascita chiesta subito falliva in un decimo di secondo con la macchina accesa (#7297, 6/12/2026).
SVEGLIO_DA = 180      # secondi dal risveglio in cui una macchina irraggiungibile si aspetta, fino ad ATTESA_RISVEGLIO
ATTESA_RISVEGLIO = FASI["risveglio"]


def appena_sveglio():
    """Vero se questo Mac si è svegliato da meno di SVEGLIO_DA secondi. Altrove, e su un Mac che non ha mai dormito, no:
    lì una macchina spenta deve dirlo subito, non dopo un minuto."""
    if sys.platform != "darwin":
        return False
    try:
        _, out, _ = lancia(["/usr/sbin/sysctl", "-n", "kern.waketime"], timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    m = re.search(r"\bsec = (\d+)", out or "")
    return bool(m) and 0 <= time.time() - int(m[1]) < SVEGLIO_DA


def aspetta_macchina(nome):
    """La voce di `nome` in macchine() appena risulta connessa, o None dopo ATTESA_RISVEGLIO secondi. Il servizio e la
    nascita tengono il loro tempo: tagliata a metà, la sessione nascerebbe mentre Volta dice "non risponde"."""
    t, resta = time.monotonic(), resta_al_comando()
    entro = ATTESA_RISVEGLIO if resta is None else min(ATTESA_RISVEGLIO, resta - ATTESA_SERVIZIO - ATTESA_NASCITA)
    m = None
    while m is None and time.monotonic() - t < entro:
        time.sleep(2)
        m = next((x for x in macchine() or [] if x["nome"] == nome and x["stato"] in (None, "connected")), None)
    registro.registra("risveglio", macchina=nome, ms=(time.monotonic() - t) * 1000, esito="tornata" if m else "giù", livello="avviso")
    return m


def _nasci(nome, prompt, progetto, cartella, riprendi, titolo, stessa, lavoro, verifica, traccia, congedo=False):
    """Una sessione nuova in background su `nome` ("qui" o vuoto = questa macchina).

    Duplica e Fork (#5291) passano da qui: `cartella` è quella della sessione di partenza, `riprendi`
    il sessionId di cui la nuova è una copia (fork), `titolo` il nome della copia in Claude Code.

    Su un'altra macchina passa da remoto(), che prova il secondo Python solo se il primo non è partito
    (spawn_failed, o 9009 dello stub dello Store su Windows): un Python partito può aver già fatto
    nascere la sessione, e ripetere ne farebbe due."""
    questa = nome in (None, "", "qui")
    if riprendi is not None and not ID.fullmatch(riprendi or ""):  # mai un'opzione come --all
        return {"errore": "id di sessione non valido"}
    dati = {"prompt": prompt or "", "progetto": progetto}
    # `lavoro`: l'id del lavoro in background della ripresa (il congedo). Dopo /clear o una rotazione il
    # sessionId non è più quello della nascita, e solo l'id dice che la ripresa ha svegliato la sessione.
    dati.update({k: v for k, v in (("cartella", cartella), ("riprendi", riprendi), ("nome", titolo), ("stessa", stessa),
                                   ("verifica", verifica), ("congedo", congedo),
                                   ("lavoro", lavoro if lavoro and ID.fullmatch(lavoro) else None)) if v})
    arg = base64.b64encode(json.dumps(dati).encode()).decode()
    if questa:
        voce = {"questa": True, "target": None}
    else:
        note = macchine()
        if note is None:
            return {"errore": "Herdr non dice le macchine: riprova fra poco", "irraggiungibile": True}
        m = next((x for x in note if x["nome"] == nome), None)
        if m is None:
            return {"errore": "%s non è fra le macchine di Herdr" % nome}
        # niente è ancora partito: aspettare qui non può far nascere due sessioni. Il congedo riprova da sé
        if m["stato"] not in (None, "connected") and not (verifica or stessa) and appena_sveglio():
            m = aspetta_macchina(nome) or m
        if m["stato"] not in (None, "connected"):
            return {"errore": "%s non risponde: %s" % (nome, (m["perche"] or "Herdr non la raggiunge")[:160]), "irraggiungibile": True}
        voce = {"questa": False, "target": m["target"]}
        # compressa come la SONDA: senza, NASCI in base64 supera gli 8191 caratteri di una riga di cmd.exe
        codice = "import base64,zlib;exec(zlib.decompress(base64.b64decode('%s')))" % base64.b64encode(zlib.compress(senza_commenti(NASCI).encode(), 9)).decode()
    # prima il servizio, acceso dove sopravvive: un claude --bg senza servizio lo farebbe nascere a
    # tempo dentro hc exec, e la sessione morirebbe con lui (#5208)
    s = servizio(nome)
    if s.get("errore"):
        return dict({"errore": "il servizio di Claude non parte su %s: %s" % (chi(nome), s["errore"])}, **segni(s, "irraggiungibile"))
    try:
        if questa:
            rc, out, err = lancia([sys.executable, "-c", NASCI, arg], timeout=ATTESA_NASCITA)
        else:
            # remoto() passa al secondo Python solo se il primo non è partito: ripetere farebbe due sessioni.
            # I dati vanno su stdin (12/12/2026): come argomento, NASCI più un compito di 1000 caratteri accentati
            # o un "Riprendi su…" lungo superava gli 8191 caratteri di cmd.exe, e la sessione non nasceva.
            rc, out, err, py = remoto(nome, codice, [], attesa=ATTESA_NASCITA, entrata=arg)
            if py is None:
                return {"errore": "non parte su %s: nessun Python" % chi(nome)}
    except NonRisponde as e:
        return {"errore": str(e)[:200], "irraggiungibile": True}
    except (OSError, subprocess.SubprocessError) as e:
        return {"errore": "%s non risponde: %s" % (chi(nome), str(e)[:160])}
    try:
        d = leggi_json(out)
    except ValueError:
        d = {}
    if isinstance(d.get("lancio"), dict):
        traccia.update(d["lancio"])
    if d.get("worktree"):
        traccia.update(worktree=str(d["worktree"]), cartella=d.get("cartella") or traccia.get("cartella"))
    if d.get("errore"):
        return dict({"errore": d["errore"], **({"copia": d["copia"]} if d.get("copia") else {})}, **segni(d, "permesso", "sparita"))
    if d.get("gia"):  # un altro congedo l'ha già fatto: niente è nato
        return {"gia": d["gia"], "fidata": True}
    if d.get("inCorso"):  # un altro congedo è a metà (#7417): niente è nato
        return {"inCorso": True}
    if verifica:  # {"fidata": True|False|None, "cartella"}: niente è nato
        return {"fidata": d.get("fidata"), "cartella": d.get("cartella")}
    if not d.get("id") or not d.get("claude"):
        testo = (err or out).strip()
        return {"errore": "non parte su %s: %s" % (chi(nome), testo.splitlines()[-1][:200] if testo else "rc %d" % rc)}
    voce["claude"] = d["claude"]
    return {"id": d["id"], "sessionId": d["sessionId"], "attach": argv_attach(voce, d["id"]),
            "macchina": "qui" if questa else nome, "progetto": progetto, "cartella": d.get("cartella"),
            **({"scheda": d["scheda"]} if d.get("scheda") else {})}


SEQ = re.compile(r"\x1b\[([0-9;?]*)[ -/]*([@-~])|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()][A-Za-z0-9]|\x1b[=>78DEM]")


def schermo(testo, quante=12):
    """Le ultime righe che un terminale mostrerebbe per l'uscita grezza di `claude logs`.

    claude disegna lo schermo spostando il cursore (G, C, B, H) invece di scrivere gli spazi:
    togliere le sequenze incollerebbe le parole. Qui si rifà il disegno su una griglia."""
    righe = {}
    r = c = alto = h = 0

    def riga(i):
        return righe.setdefault(i, [])

    def metti(ch):
        nonlocal c
        x = riga(r)
        if len(x) < c:
            x.extend(" " * (c - len(x)))
        if c < len(x):
            x[c] = ch
        else:
            x.append(ch)
        c += 1

    def giu(n):
        nonlocal r, alto
        r += n
        if h and r >= alto + h:
            alto = r - h + 1

    i = 0
    while i < len(testo):
        m = SEQ.match(testo, i)
        if m:
            i = m.end()
            fin = m.group(2)
            if not fin:
                continue
            p = [int(x) if x.isdigit() else 0 for x in m.group(1).replace("?", "").split(";")] if m.group(1) else []
            n = (p[0] if p and p[0] else 1)
            if fin == "G":
                c = n - 1
            elif fin == "C":
                c += n
            elif fin == "D":
                c = max(0, c - n)
            elif fin == "B":
                giu(n)
            elif fin == "A":
                r = max(alto, r - n)
            elif fin in "Hf":
                riga_ = p[0] if p and p[0] else 1
                col = p[1] if len(p) > 1 and p[1] else 1
                h = max(h, riga_)
                r, c = alto + riga_ - 1, col - 1
            elif fin == "d":
                h = max(h, n)
                r = alto + n - 1
            elif fin == "K":
                x = riga(r)
                modo = p[0] if p else 0
                if modo == 0:
                    del x[c:]
                elif modo == 1:
                    x[:c + 1] = [" "] * min(len(x), c + 1)
                else:
                    x.clear()
            elif fin == "J":
                modo = p[0] if p else 0
                if modo in (2, 3):
                    for k in [k for k in righe if k >= alto]:
                        del righe[k]
                elif modo == 0:
                    del riga(r)[c:]
                    for k in [k for k in righe if k > r]:
                        del righe[k]
            continue
        ch = testo[i]
        i += 1
        if ch == "\n":
            c = 0
            giu(1)
        elif ch == "\r":
            c = 0
        elif ch == "\b":
            c = max(0, c - 1)
        elif ch == "\t":
            c = (c // 8 + 1) * 8
        elif ch >= " ":
            metti(ch)
    fuori = ("Checking for updates",)
    viste = ["".join(righe[k]).rstrip() for k in sorted(righe)]
    viste = [v for v in viste if v.strip() and not v.strip().startswith(fuori)]
    return viste[-quante:]


VERBI = ("logs", "stop", "respawn", "rm", "prova")
ID = re.compile(r"[0-9A-Za-z][0-9A-Za-z-]{3,63}")

# Gira sulla macchina della sessione quando hc exec non trova claude (#5555): sui Mac hc exec parte con
# un PATH senza ~/.local/bin, dove l'installatore mette claude. Lo cerca come SONDA e NASCI, lo lancia
# con gli stessi argomenti e ne passa uscita e codice d'uscita.
CLAUDE_FUORI_PATH = r'''
import os, shutil, subprocess, sys
fine = ".exe" if os.name == "nt" else ""
#CLAUDE#
cl = trova_claude()
if not os.path.exists(cl):
    sys.stderr.write("Claude Code non c'è su questa macchina\n"); raise SystemExit(127)
raise SystemExit(subprocess.call([cl] + sys.argv[1:], stdin=subprocess.DEVNULL))
'''
CLAUDE_FUORI_PATH = CLAUDE_FUORI_PATH.replace("#CLAUDE#", CERCA_CLAUDE.strip())

# Il controllo fresco prima dei gesti forti (#5636, 14/11/2026): Volta decide stop, rm e respawn da un
# elenco vecchio fino a 90 secondi. Questo script gira sulla macchina della sessione, nella stessa chiamata
# del gesto: rilegge claude agents --json --all e i processi `claude attach <id>`, poi lancia claude col
# gesto oppure rifiuta. Argomenti: REGOLA VERBO ID [SECONDI]. Le regole:
#   rm       solo se la sessione non gira (stopped, done, failed, crashed, senza pid) e nessuno la aggancia;
#   respawn  solo se è in errore (failed, crashed) o stopped: mai una sessione che lavora o è accesa;
#   congedo  (lo stop del congedo) solo se nessuna scheda la aggancia ancora;
#   congedo-auto (lo stop della chiusura automatica, #7506) come congedo, e in più mai se la sessione è già
#            fermata, lavora, aspetta, o se l'elenco non si legge;
#   risposta (lo stop della risposta della Coda, #5721, di /inizio dopo Cambia progetto e della chiusura automatica a /fine finito) solo se nessuna scheda la aggancia e la sessione
#            non lavora e non aspetta in un dialogo: lo stop perderebbe il lavoro o la domanda aperta.
# Un elenco che non si legge ferma rm e respawn; un elenco di processi che non si legge non ferma niente.
# Il rifiuto esce con codice RIFIUTO e una riga "volta-prima {json}" su stderr: {"motivo", "viva"}.
# Un ssh verso un'altra macchina non conta come aggancio: aggancia la copia di là (#5634).
PRIMA = r'''
import json, os, re, shutil, subprocess, sys, time
fine = ".exe" if os.name == "nt" else ""
#CLAUDE#
#ELENCO#
regola, verbo, sid = sys.argv[1:4]
FINE = time.monotonic() + float(sys.argv[4]) if len(sys.argv) > 4 else None
cl = trova_claude()
if not os.path.exists(cl):
    sys.stderr.write("Claude Code non c'è su questa macchina\n"); raise SystemExit(127)
def no(motivo, viva=False):
    sys.stderr.write("volta-prima " + json.dumps({"motivo": motivo, "viva": viva}) + "\n"); raise SystemExit(#RIFIUTO#)
def riga():
    try:
        r = subprocess.run([cl, "agents", "--json", "--all"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False
    v = elenco(r.stdout) if r.returncode == 0 else None
    if v is None:
        return False
    return next((s for s in v if s.get("id") == sid), None)
USCITA_S = 15
SPENTA_MS = 10 * 60000
def spente():
    # Le macchine che herdr-core di qui non raggiunge da almeno SPENTA_MS (hc machine ls, minuscole). Un errore
    # dà l'insieme vuoto: ogni aggancio conta, come prima. VOLTA_MACCHINE (prove): il JSON di hc machine ls.
    try:
        finte = os.environ.get("VOLTA_MACCHINE")
        if finte:
            with open(finte, encoding="utf-8") as fh:
                testo = fh.read()
        else:
            hc = shutil.which("hc") or os.path.expanduser("~/.local/bin/hc" + fine)
            r = subprocess.run([hc, "machine", "ls"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", stdin=subprocess.DEVNULL, timeout=15)
            if r.returncode != 0:
                return set()
            testo = r.stdout
        ora = time.time() * 1000
        via = set()
        for m in json.loads(testo).get("machines") or []:
            if m.get("state") != "unreachable" or ora - float(m.get("since_ms") or ora) < SPENTA_MS:
                continue
            via |= {str(m[k]).lower() for k in ("name", "host", "target") if m.get(k)}
        return via
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        return set()
def terminali():
    # {pid della shell: segno} delle schede di herdr-core etichettate arturo.sessione=qui:<sid>. Il core tiene
    # l'argv di nascita: dopo un riaggancio la shell è "zsh -li" e ps non mostra più VOLTA_DA. Un errore dà {}.
    # VOLTA_TERMINALI (prove): un JSON [{"pid", "argv"}].
    try:
        finti = os.environ.get("VOLTA_TERMINALI")
        if finti:
            with open(finti, encoding="utf-8") as fh:
                voci = json.load(fh)
        else:
            hc = shutil.which("hc") or os.path.expanduser("~/.local/bin/hc" + fine)
            r = subprocess.run([hc, "ls", "--json", "--label", "arturo.sessione=qui:" + sid], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=15)
            if r.returncode != 0:
                return {}
            voci = []
            for t in json.loads(r.stdout).get("terminals") or []:
                a = str(t.get("address") or "")
                if not a or "/" in a:
                    continue
                g = subprocess.run([hc, "get", "--json", a], capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", stdin=subprocess.DEVNULL, timeout=15)
                if g.returncode == 0:
                    voci.append(json.loads(g.stdout))
        out = {}
        for v in voci:
            s = next((x[len("VOLTA_DA="):] for x in v.get("argv") or [] if isinstance(x, str) and x.startswith("VOLTA_DA=")), None)
            if v.get("pid") and s:
                out[str(v["pid"])] = s.lower()
        return out
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        return {}
ORFANA_MS = 2 * 60000
def chiudi_orfane():
    # Gli agganci di servizio rimasti aperti (22/12/2026). congedaDalVivo di risposte.js scrive /fine da un aggancio
    # senza scheda, etichettato arturo.congedo=<sid>, e lo chiude dopo pochi secondi. Se la finestra muore prima (quel
    # giorno il suo computer si riavviava) resta qui, nessuno lo vede, e ogni chiusura era rifiutata. Uno più giovane di
    # ORFANA_MS può star scrivendo /fine: conta come prima. Torna quanti ne ha chiusi; un errore non chiude niente.
    try:
        hc = shutil.which("hc") or os.path.expanduser("~/.local/bin/hc" + fine)
        def chiedi(*a):
            r = subprocess.run([hc] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace",
                               stdin=subprocess.DEVNULL, timeout=15)
            return r.stdout if r.returncode == 0 else None
        n = 0
        for t in json.loads(chiedi("ls", "--json", "--label", "arturo.congedo=" + sid) or "{}").get("terminals") or []:
            a = str(t.get("address") or "")
            if not a or "/" in a:
                continue
            v = json.loads(chiedi("get", "--json", a) or "{}")
            nata = v.get("created_ms")
            if (v.get("labels") or {}).get("arturo.congedo") != sid or not nata or time.time() * 1000 - float(nata) < ORFANA_MS:
                continue
            chiedi("kill", a)  # con --rm la scheda sparisce subito, e hc kill può rispondere "not_found"
            n += 1
        return n
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        return 0
def agganci():
    # Le schede aperte su sid, dopo aver chiuso gli agganci di servizio orfani.
    n = conta_agganci()
    if n and chiudi_orfane():
        for _ in range(20):  # il processo esce poco dopo hc kill
            n = conta_agganci()
            if not n:
                break
            time.sleep(0.25)
    return n
CHI = []  # le macchine delle schede contate da conta_agganci: il rifiuto dice dove cercarla (29/12/2026)
def altra_scheda():
    no("è aperta in un'altra scheda" + (" (%s)" % ", ".join(CHI) if CHI else ""), True)
def conta_agganci():
    # Le schede che agganciano sid. Una scheda aperta da un'altra macchina porta VOLTA_DA=<macchina> nella shell
    # che la tiene (argvRemoto di aggancio.js). Se quella macchina è spenta, herdr-core di qui tiene viva la
    # scheda, ma nessuno la guarda: non conta, o ⌘W da un'altra finestra non chiuderebbe più (2/12/2026).
    # Le righe sono "pid ppid comando" (ps vero, e prove che lo scrivono) oppure il solo comando.
    forma = re.compile(r'^(?:"[^"]*[\\/]claude(?:\.exe)?"|(?:\S*[\\/])?claude(?:\.exe)?)\s+attach\s+' + re.escape(sid) + r'(?:\s|$)', re.I)
    finti = os.environ.get("VOLTA_PROCESSI")
    if finti:
        try:
            with open(finti, encoding="utf-8") as fh:
                righe = fh.read().splitlines()
        except OSError:
            return None
    else:
        try:
            if os.name == "nt":
                argv = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name like 'claude%'\" | ForEach-Object { $_.CommandLine }"]
            else:
                argv = ["ps", "ax", "-o", "pid=,ppid=,command="]
            r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               stdin=subprocess.DEVNULL, timeout=20)
        except (OSError, subprocess.SubprocessError):
            return None
        if r.returncode != 0:
            return None
        righe = (r.stdout or "").splitlines()
    proc, attach = {}, []
    for x in righe:
        m = re.match(r'^\s*(\d+)\s+(\d+)\s+(.*)$', x)
        pid, ppid, cmd = (m.group(1), m.group(2), m.group(3).strip()) if m else (None, None, x.strip())
        if pid:
            proc[pid] = (ppid, cmd)
        if forma.match(cmd):
            attach.append(pid)
    if not attach:
        return 0
    core = terminali() if any(attach) else {}
    def da(pid):
        for _ in range(8):
            if not pid or pid not in proc:
                return None
            ppid, cmd = proc[pid]
            s = re.search(r'(?:^|\s)VOLTA_DA=(\S+)', cmd)
            if s:
                return s.group(1).lower()
            if pid in core:
                return core[pid]
            pid = ppid
        return None
    segni = [da(p) for p in attach]
    via = spente() if any(segni) else set()
    conta = [d for d in segni if not d or d not in via]
    CHI[:] = sorted({d for d in conta if d})
    return len(conta)
s = riga()
stato = (s.get("status") or s.get("state") or "") if s else ""
ferme = ("stopped", "done", "failed", "crashed")
detto = {"busy": "sta lavorando", "working": "sta lavorando", "running": "sta lavorando", "starting": "sta partendo",
         "waiting": "aspetta una risposta", "blocked": "aspetta una risposta", "done": "è finita"}.get(stato, "è accesa")
if regola == "rm":
    if s is False:
        no("non riesco a leggere lo stato della sessione")
    if s and (s.get("pid") or stato not in ferme):
        no(detto, True)
    if s and agganci():
        no("è aperta in una scheda", True)
elif regola == "respawn":
    if s is False:
        no("non riesco a leggere lo stato della sessione")
    if s and stato not in ("failed", "crashed", "stopped"):
        no(detto, stato not in ferme)
elif regola == "ripresa":
    # Sposta riaccende la copia spenta di una conversazione (#7506, 15/12/2026). Dopo claude stop un turno finito
    # resta "done": la regola di Riavvia lo rifiutava, e la sessione non tornava più dove era già stata.
    if s is False:
        no("non riesco a leggere lo stato della sessione")
    accesa = bool(s) and (s.get("pid") or stato in ("busy", "working", "running", "starting"))
    if accesa:
        no("è accesa" if stato in ferme else detto, True)
elif regola == "congedo":
    if agganci():
        altra_scheda()
elif regola == "congedo-auto":
    # la chiusura automatica (#7506, 12/12/2026): nessuno l'ha chiesta, quindi solo su una sessione ferma che
    # l'elenco fresco conferma. "stopped" l'ha fermata qualcun altro (la manutenzione notturna): riaccenderla per
    # /fine la lasciava a metà. "done" senza processo, ritirata dal servizio, è il caso normale e passa.
    if s is False:
        no("non riesco a leggere lo stato della sessione")
    if stato == "stopped":
        no("è già ferma")
    if stato in ("starting", "busy", "working", "running", "waiting", "blocked"):
        no(detto, True)
    if agganci():
        altra_scheda()
elif regola == "risposta":
    if s is False:
        no("non riesco a leggere lo stato della sessione")
    if s and stato in ("busy", "working", "running", "starting", "waiting", "blocked"):
        no(detto, True)
    if agganci():
        altra_scheda()
else:
    no("regola sconosciuta: %s" % regola)
if verbo == "prova":  # solo il controllo, per il /fine scritto nella sessione viva (#7417)
    raise SystemExit(0)
# Il gesto finisce entro il tempo di chi l'ha chiesto (#7885): lì scadeva solo questo Python, e claude rm andava avanti da
# solo dopo che Volta l'aveva dato per fallito.
t = None if FINE is None else FINE - time.monotonic()
try:
    if t is not None and t < 0.5:
        raise subprocess.TimeoutExpired(verbo, 0)
    rc = subprocess.run([cl, verbo, sid], stdin=subprocess.DEVNULL, timeout=t).returncode
except subprocess.TimeoutExpired:
    sys.stderr.write("claude %s non ha finito in tempo\n" % verbo); raise SystemExit(1)
# Dopo claude stop l'elenco toglie subito il pid, ma il processo vive ancora circa un secondo (2.1.352): una ripresa in
# quel momento trova la sessione "already running" e ne crea una copia (#7651, 18/12/2026). Si torna a processo finito.
def finito(p, entro=USCITA_S):
    if os.name == "nt":  # lì os.kill(p, 0) terminerebbe il processo
        import ctypes
        k = ctypes.WinDLL("kernel32")
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x100000, False, p)  # SYNCHRONIZE
        if h:
            k.WaitForSingleObject(ctypes.c_void_p(h), int(entro * 1000))
            k.CloseHandle(ctypes.c_void_p(h))
        return
    limite = time.monotonic() + entro
    while time.monotonic() < limite:
        try:
            os.kill(p, 0)
        except OSError:
            return
        time.sleep(0.1)
if verbo == "stop" and rc == 0 and s and type(s.get("pid")) is int and s["pid"] > 0:
    finito(s["pid"])
raise SystemExit(rc)
'''
RIFIUTO = 75
PRIMA = (PRIMA.replace("#CLAUDE#", CERCA_CLAUDE.strip()).replace("#ELENCO#", ELENCO.strip())
         .replace("#RIFIUTO#", str(RIFIUTO)))
# I gesti che passano sempre dal controllo; stop solo nel congedo (--congedo): Ferma dal menu è un gesto
# esplicito della persona e resta com'è.
CONTROLLATI = ("rm", "respawn")


def rifiuto(rc, out, err):
    """{"motivo", "viva"} se il controllo di PRIMA ha rifiutato il gesto, altrimenti None. La riga si
    cerca anche in stdout: hc exec può unire i due flussi."""
    if rc != RIFIUTO:
        return None
    for r in reversed(((err or "") + "\n" + (out or "")).splitlines()):
        r = r.strip()
        if r.startswith("volta-prima "):
            try:
                d = json.loads(r[len("volta-prima "):])
            except ValueError:
                return None
            return d if isinstance(d, dict) and d.get("motivo") else None
    return None


def claude_remoto(nome, args, entro, prima=None):
    """claude con `args` su `nome` via hc exec, entro l'istante `entro`. Prima claude nudo, come lo trova
    il PATH di hc exec (Windows); se non parte, i Python di remoto() con CLAUDE_FUORI_PATH (i Mac, #5555).
    Se non parte niente, resta l'errore di claude nudo, che dice cosa manca. Con `prima` (una regola di
    PRIMA) il gesto passa dal controllo fresco: solo python3 e python, che lo portano.
    Passa da remoto(): una macchina che non risponde solleva NonRisponde."""
    # compresso come la SONDA e NASCI: PRIMA in base64 semplice era 12108 caratteri, oltre gli 8191 di una
    # riga di cmd.exe, e verso Windows rm, Riavvia e lo stop del congedo fallivano (#7231, 5/12/2026)
    codice = "import base64,zlib;exec(zlib.decompress(base64.b64decode('%s')))" % base64.b64encode(
        zlib.compress(senza_commenti(PRIMA if prima else CLAUDE_FUORI_PATH).encode(), 9)).decode()
    rc, out, err, _ = remoto(nome, codice, ([prima] if prima else []) + list(args), entro=entro,
                             attesa=ATTESA_AZIONE, nudo=None if prima else "claude")
    return rc, out, err


def azione(nome, verbo, sid, congedo=False, regola=None):
    """Un comando di claude su una sessione di `nome` ("qui" = questa macchina): logs (l'anteprima,
    come righe di schermo), stop, respawn, rm. Le altre macchine passano da herdr-core (hc exec --on).

    Riavvia (respawn) fa ripartire il processo della sessione, che nasce dal servizio di Claude: prima
    il servizio si accende dove sopravvive, come per nasci (#5215). Senza, claude respawn lo farebbe
    nascere a tempo dentro hc exec, e la sessione riavviata morirebbe con lui. Gli altri gesti non
    fanno nascere processi: non lo toccano.

    rm e respawn, e stop con `congedo`, passano dal controllo fresco di PRIMA sulla macchina della
    sessione (#5636). Un rifiuto torna {errore, rifiutata: True, viva} e va nel registro. `regola` sceglie
    un altro controllo di PRIMA per lo stop (risposta, #5721) o per respawn (ripresa, di Sposta). Il verbo
    prova, sempre con una `regola`, fa solo il controllo (#7417)."""
    if verbo not in VERBI:
        return {"errore": "azione sconosciuta: %s" % verbo}
    if not ID.fullmatch(sid or ""):  # mai un'opzione come --all
        return {"errore": "id di sessione non valido"}
    qui = nome in (None, "", "qui")
    regola = (regola if regola and verbo in ("stop", "respawn", "prova") else verbo if verbo in CONTROLLATI
              else "congedo" if congedo and verbo == "stop" or verbo == "prova" else None)
    if verbo == "respawn":
        s = servizio(nome)
        if s.get("errore"):
            return {"errore": "il servizio di Claude non parte su %s: %s" % (chi(nome), s["errore"])}
    try:
        # i secondi che PRIMA ha: meno di quelli di chi la lancia (di là hc exec se ne tiene fino a sei, remoto()), così
        # claude finisce sempre prima (#7885)
        tempo = min(ATTESA_AZIONE, int(ATTESA_AZIONE if resta_al_comando() is None else resta_al_comando()))
        if qui and regola:
            rc, out, err = lancia([sys.executable, "-c", PRIMA, regola, verbo, sid, str(tempo - 2)], timeout=ATTESA_AZIONE)
        elif qui:
            rc, out, err = lancia([trova_claude(), verbo, sid], timeout=ATTESA_AZIONE)
        else:
            rc, out, err = claude_remoto(nome, [verbo, sid] + ([str(tempo - 8 if tempo >= 30 else tempo - 4)] if regola else []),
                                          time.monotonic() + ATTESA_AZIONE, regola)
    except NonRisponde as e:
        return {"errore": str(e)[:200], "irraggiungibile": True}
    except (OSError, subprocess.SubprocessError) as e:
        return {"errore": "%s non risponde: %s" % (chi(nome), str(e)[:160])}
    no = rifiuto(rc, out, err) if regola else None
    if no:
        registro.registra("prima", macchina=nome or "qui", sid=sid, esito="rifiutata", errore="%s: %s" % (verbo, no["motivo"]))
        return {"errore": "non la %s: %s" % ({"rm": "elimino", "respawn": "riavvio"}.get(verbo, "fermo"), no["motivo"]),
                "rifiutata": True, "viva": bool(no.get("viva"))}
    if rc != 0:
        testo = (err or out).strip()
        return {"errore": testo.splitlines()[-1][:200] if testo else "rc %d" % rc}
    if verbo == "logs":
        return {"righe": schermo(out)}
    testo = (out or err).strip()
    return {"ok": True, "testo": testo.splitlines()[-1][:200] if testo else ""}


# Il congedo (12/11/2026): chiudere una sessione da Volta vuol dire /fine e poi claude stop. Qui il primo
# tempo: claude stop (se gira ancora), poi la stessa conversazione ripresa in background col solo /fine.
# Il secondo stop lo chiede congedo.js quando /fine ha finito il turno (passoCongedo di congedo-logica.js).
# Mai claude rm. "è partita, ma non ho letto il suo id" vale come ripresa: --resume non stampa l'aggancio.
# VOLTA_PROMPT_CONGEDO sostituisce il testo solo per le prove dal vivo, su una sessione usa e getta.
PROMPT_CONGEDO = os.environ.get("VOLTA_PROMPT_CONGEDO") or (
    "/fine congedo da Volta: la persona ha chiuso questa sessione. Niente rotazione, "
    "nessuna domanda e nessun menu: salva e chiudi.")
# La chiusura automatica (#5366): Volta chiude da sola una sessione ferma da più di un'ora, a turno
# finito e senza domande aperte. Lo stesso congedo, con il motivo vero nel testo di /fine.
PROMPT_CONGEDO_AUTO = os.environ.get("VOLTA_PROMPT_CONGEDO") or (
    "/fine congedo da Volta: la sessione era ferma da più di un'ora, a turno finito e senza domande. "
    "Niente rotazione, nessuna domanda e nessun menu: salva e chiudi.")


def riprendi_con(nome, sid_lavoro, session_id, prompt, cartella=None, regola="congedo", unica=False):
    """claude stop, poi la stessa conversazione ripresa in background con `prompt`: il congedo, /inizio
    di un progetto nuovo e la risposta della Coda. Lo stop passa dal controllo fresco di PRIMA con
    `regola`: un rifiuto (un'altra scheda la aggancia, #5636; la sessione lavora) lascia la sessione
    com'è, senza ripresa. Il progetto non passa a nasci, che riscriverebbe la scheda. Con `unica` (il
    congedo) una conversazione già salvata da una copia non si riprende: si ferma e basta, e torna `gia`."""
    if not ID.fullmatch(sid_lavoro or "") or not ID.fullmatch(session_id or ""):
        return {"errore": "id di sessione non valido"}
    # Prima dello stop, la prova che la ripresa può partire (#7076, 2/12/2026): claude --bg rifiuta una cartella
    # non fidata (un worktree, un repo mai aperto a mano), e lo stop lasciava la sessione ferma senza /fine.
    # Solo un "no" sicuro ferma il congedo; una prova che non risponde lascia il percorso di prima.
    if cartella:
        prova = nasci(nome, "", None, cartella, riprendi=session_id, stessa=True, lavoro=sid_lavoro, verifica=True, congedo=unica)
        if prova.get("inCorso"):  # un'altra finestra la sta chiudendo (#7417): si riprova, come con una macchina muta
            return {"errore": "un'altra finestra la sta già chiudendo", "fermata": False, "irraggiungibile": True, "inCorso": True}
        # /fine nella sessione viva non passa dallo stop, e quindi nemmeno da PRIMA (#7417): con una scheda aperta
        # altrove Volta scriveva /fine e poi rifiutava lo stop, e la sessione restava aperta
        if unica and (prova.get("fidata") is False or prova.get("sparita") or prova.get("permesso")):
            libera = azione(nome, "prova", sid_lavoro, regola=regola)
            if libera.get("rifiutata") or libera.get("irraggiungibile"):
                return dict({"errore": libera["errore"], "fermata": False}, **segni(libera, "rifiutata", "irraggiungibile"))
        if prova.get("fidata") is False:
            dove = prova.get("cartella") or cartella
            return {"errore": "Claude non riprende in background una sessione in %s (cartella non fidata): la lascio "
                    "aperta, perché fermarla adesso la chiuderebbe senza /fine. Per chiuderla: nel Terminale lancia "
                    "cd \"%s\" e poi claude, scegli \"Yes, I trust this folder\", esci con /exit e richiudila."
                    % (dove, dove), "rifiutata": True, "fermata": False, "fiducia": True, "prompt": prompt}
        # La macchina non risponde (#7506): fermata non è, e il congedo riprova fra poco.
        if prova.get("irraggiungibile"):
            return {"errore": prova["errore"], "fermata": False, "irraggiungibile": True}
        # La cartella sparita (un worktree tolto) o un permesso di macOS in attesa: la ripresa cadrebbe di sicuro, e lo
        # stop lasciava la sessione ferma senza /fine. `fiducia` e `prompt` fanno provare /fine nella sessione viva.
        if prova.get("sparita") or prova.get("permesso"):
            return dict({"errore": "%s. Non la fermo: da ferma non potrei riprenderla." % prova["errore"], "rifiutata": True,
                         "fermata": False, "prompt": prompt, "fiducia": True}, **segni(prova, "sparita"))
    fermata = azione(nome, "stop", sid_lavoro, congedo=True, regola=regola)  # già ferma risponde con un errore: si va avanti
    if fermata.get("rifiutata"):
        return {"errore": fermata["errore"], "rifiutata": True, "fermata": False}
    if fermata.get("irraggiungibile"):  # la riprova è sicura: se lo stop era passato, la ripresa parte da ferma
        return {"errore": fermata["errore"], "fermata": False, "irraggiungibile": True}
    r = {"gia": prova["gia"]} if cartella and prova.get("gia") else nasci(
        nome, prompt, None, cartella, riprendi=session_id, stessa=True, lavoro=sid_lavoro, congedo=unica)
    if r.get("gia"):
        registro.registra("congedo", macchina=nome or "qui", sid=sid_lavoro, esito="già fatto", copia=r["gia"])
        return {"ok": True, "gia": r["gia"], "fermata": bool(fermata.get("ok"))}
    if r.get("errore") and not str(r["errore"]).startswith("è partita"):
        # una copia nata ma senza processo resta da fermare: Volta la ferma con l'originale
        copia = {"copia": {"id": r["copia"], "sessionId": r["copia"]}} if ID.fullmatch(str(r.get("copia") or "")) else {}
        irr = {} if fermata.get("ok") else segni(r, "irraggiungibile")
        # la linea caduta durante la ripresa (#7492): /fine può essere partito, e l'errore faceva fermare la sessione a
        # metà del salvataggio. Il congedo passa ad aspettare /fine, e se non è mai partito lo dice passoCongedo.
        if unica and fermata.get("ok") and r.get("irraggiungibile"):
            registro.registra("congedo", macchina=nome or "qui", sid=sid_lavoro, esito="linea persa", errore=r["errore"])
            return {"ok": True, "fermata": True, "persa": r["errore"]}
        return dict({"errore": r["errore"], "fermata": bool(fermata.get("ok"))}, **copia, **irr)
    out = {"ok": True, "fermata": bool(fermata.get("ok"))}
    # la ripresa è nata come copia con un id nuovo: Volta segue lei fino allo stop (16/11/2026)
    if ID.fullmatch(str(r.get("id") or "")) and r["id"] != sid_lavoro:
        out["copia"] = {"id": r["id"], "sessionId": str(r.get("sessionId") or r["id"])}
    return out


def congeda(nome, sid_lavoro, session_id, cartella=None, auto=False):
    return riprendi_con(nome, sid_lavoro, session_id, PROMPT_CONGEDO_AUTO if auto else PROMPT_CONGEDO, cartella,
                        regola="congedo-auto" if auto else "congedo", unica=True)


def inizia(nome, sid_lavoro, session_id, slug, cartella=None):
    """Una sessione in background spostata in un altro progetto riparte da /inizio di quel progetto
    (#5465, 12/11/2026). Come il congedo: claude stop, poi la stessa conversazione ripresa
    col solo /inizio. Volta lo chiede solo a sessione ferma e senza una scheda che la mostri: con la
    scheda aperta scrive /inizio lì dentro. L'elenco di Volta può essere vecchio: se intanto è partito un turno, il
    controllo di PRIMA (regola risposta) rifiuta, e il cambio resta in attesa della prossima volta che è ferma (#7885)."""
    if not ID.fullmatch(sid_lavoro or "") or not ID.fullmatch(session_id or ""):
        return {"errore": "id di sessione non valido"}
    if not SLUG.fullmatch(slug or ""):
        return {"errore": "il progetto è uno slug: minuscole, numeri e trattini, al più 40 caratteri"}
    return riprendi_con(nome, sid_lavoro, session_id, "/inizio %s" % slug, cartella, regola="risposta")


# La risposta a una sessione in background (#5721). Il tetto lo mette chi scrive (400 la Coda, 1000 la checklist); qui
# vale il più largo, TESTO_SCHEDA_MAX di scheda.js: con 400 le note di una checklist o di una scheda si perdevano.
TESTO_RISPOSTA_MAX = 3000


def testo_risposta(testo):
    """La risposta come la riceve la sessione: una riga, senza caratteri di controllo, al più
    TESTO_RISPOSTA_MAX caratteri."""
    t = "".join(" " if ord(c) < 32 or 127 <= ord(c) < 160 else c for c in str(testo or ""))
    return re.sub(r"\s+", " ", t).strip()[:TESTO_RISPOSTA_MAX].strip()


def rispondi(nome, sid_lavoro, session_id, testo, cartella=None):
    """La risposta scelta su una carta della Coda arriva a una sessione in background ferma, senza una
    scheda in questa finestra: claude stop, poi la stessa conversazione ripresa con la risposta come
    prompt. Con la scheda aperta Volta la scrive lì (scriviComando di risposte.js), e una sessione ferma in
    un dialogo (AskUserQuestion, un permesso) si apre nella sua scheda: lo stop perderebbe la domanda.
    Il controllo fresco di PRIMA (regola risposta) rifiuta lo stop se la sessione lavora o aspetta."""
    if not ID.fullmatch(sid_lavoro or "") or not ID.fullmatch(session_id or ""):
        return {"errore": "id di sessione non valido"}
    t = testo_risposta(testo)
    if not t:
        return {"errore": "la risposta è vuota"}
    return riprendi_con(nome, sid_lavoro, session_id, t, cartella, regola="risposta")


CAMBI = {"rinomina": "titolo", "progetto": "scheda"}
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
NOME_LUNGO = 60


def nome_pulito(testo):
    """Il nome di una sessione come lo tiene un titolo: una riga, senza caratteri di controllo."""
    t = "".join(" " if ord(c) < 32 or 127 <= ord(c) < 160 else c for c in str(testo or ""))
    return re.sub(r"\s+", " ", t).strip()[:NOME_LUNGO].strip()


def cambia(nome, verbo, sid, valore="", portato=False):
    """Rinomina e Cambia progetto (#5292): il nome o il progetto di `sid` scritti sulla macchina `nome`
    ("qui" = questa), con SCRIVI. `sid` è il sessionId intero: i due file della cache portano quello.

    Su un'altra macchina passa da remoto()."""
    if verbo not in CAMBI:
        return {"errore": "cambio sconosciuto: %s" % verbo}
    if not ID.fullmatch(sid or ""):
        return {"errore": "id di sessione non valido"}
    if verbo == "progetto":
        if not SLUG.fullmatch(valore or ""):
            return {"errore": "il progetto è uno slug: minuscole, numeri e trattini, al più 40 caratteri"}
    else:
        valore = nome_pulito(valore)
    # `portato` vale per tutti e due: il nome che Claude Code ha già (/rename), il progetto da cui la
    # sessione è già ripartita (/inizio, #5465)
    segno = {"portato": bool(portato)} if verbo == "rinomina" else {"iniziato": bool(portato)}
    return python_su(nome, SCRIVI, dict({"cosa": CAMBI[verbo], "sessionId": sid, "valore": valore}, **segno))


def python_su(nome, script, dati):
    """`script` con `dati` (JSON in base64 come argomento) sulla macchina `nome` ("qui" = questa): la sua
    risposta JSON, oppure {errore}. Su un'altra macchina passa da remoto() (#5580)."""
    arg = base64.b64encode(json.dumps(dati).encode()).decode()
    try:
        if nome in (None, "", "qui"):
            rc, out, err = lancia([sys.executable, "-c", script, arg], timeout=ATTESA_AZIONE)
        else:
            codice = "import base64;exec(base64.b64decode('%s'))" % base64.b64encode(script.encode()).decode()
            rc, out, err, py = remoto(nome, codice, [arg], attesa=ATTESA_AZIONE)
            if py is None:
                return {"errore": "nessun Python su %s" % chi(nome)}
    except NonRisponde as e:
        return {"errore": str(e)[:200]}
    except (OSError, subprocess.SubprocessError) as e:
        return {"errore": "%s non risponde: %s" % (chi(nome), str(e)[:160])}
    try:
        return leggi_json(out)
    except ValueError:
        return {"errore": ultima_riga(out, err, rc)}


# Il giudice dei permessi acceso o spento su una macchina (tasto G dell'Orchestratore, Fase 2 del piano del
# 20/11/2026): il file cache/giudice-spento lo spegne (hooks/giudice-permessi.py della config). Torna lo stato.
GIUDICE = r'''
import base64, json, os, sys
a = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
f = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "cache", "giudice-spento")
try:
    if a["stato"] == "spento":
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, "a").close()
    elif os.path.exists(f):
        os.remove(f)
except OSError as e:
    print(json.dumps({"errore": "il file del giudice non si scrive: %s" % str(e)[:120]})); raise SystemExit
print(json.dumps({"ok": True, "giudice": "spento" if os.path.exists(f) else "acceso"}))
'''


def giudice(nome, stato):
    """Accende o spegne il giudice dei permessi sulla macchina `nome`: {ok, giudice} oppure {errore}."""
    if stato not in ("acceso", "spento"):
        return {"errore": "stato del giudice non valido"}
    return python_su(nome, GIUDICE, {"stato": stato})


# Una sessione aperta in due schede di misura diversa (#5626, 25/12/2026): Claude disegna per l'ultima misura che riceve
# (2.1.358), e la scheda più stretta mostra le righe spezzate finché l'altra resta agganciata. Quando la scheda viene
# davanti le si toglie e le si ridà una riga: Claude ridisegna per lei. Senza una seconda scheda non si tocca niente,
# perché il ridisegno riscrive la conversazione. Le schede si contano dove gira la sessione, un tty per ciascuna.
AGGANCI = r'''
import base64, json, os, re, subprocess, sys
a = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
forma = re.compile(r"^(\S+)\s+(?:\S*/)?claude(?:\.exe)? attach " + re.escape(a["id"]) + r"(?:\s|$)")
righe = [] if os.name == "nt" else subprocess.run(["ps", "axww", "-o", "tty=,command="], capture_output=True, text=True,
    encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=15).stdout.splitlines()
print(json.dumps({"ok": True, "schede": len({m.group(1) for m in map(forma.match, righe) if m and "?" not in m.group(1)})}))
'''


def tty_di(sid, terminale):
    """Il tty della scheda `terminale` di herdr-core che aggancia `sid`, o None. HC_TERMINAL_ID si legge
    nell'ambiente di claude; ssh è un programma protetto di macOS e non lo mostra: lì basta che sia l'unica."""
    r = lancia(["ps", "axeww", "-o", "tty=,command="], timeout=15)[1]
    righe = [x.split(None, 1) for x in r.splitlines() if re.search(r" attach %s(?:\s|'|$)" % re.escape(sid), x)]
    righe = [x for x in righe if len(x) == 2 and "?" not in x[0]]
    sua = {t for t, c in righe if re.search(r"(?:^|\s)HC_TERMINAL_ID=%s(?:\s|$)" % re.escape(terminale), c)}
    tutte = sua or {t for t, _c in righe}
    return tutte.pop() if len(tutte) == 1 else None


def rimisura(nome, sid, terminale):
    """{ok, schede, rimessa} oppure {errore}: vedi AGGANCI."""
    if not ID.fullmatch(sid or "") or not re.fullmatch(r"t[0-9a-z]{1,12}", terminale or ""):
        return {"errore": "sessione o scheda non valida"}
    if os.name == "nt":
        return {"ok": True, "schede": None, "rimessa": False}
    d = python_su(nome, AGGANCI, {"id": sid})
    if "errore" in d or not isinstance(d.get("schede"), int) or d["schede"] < 2:
        return dict(d, rimessa=False)
    tty = tty_di(sid, terminale)
    if not tty:
        return dict(d, rimessa=False)
    import fcntl
    import struct
    import termios
    try:
        fd = os.open("/dev/" + tty, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            righe, colonne, x, y = struct.unpack("HHHH", fcntl.ioctl(fd, termios.TIOCGWINSZ, b"\0" * 8))
            if righe < 3:
                return dict(d, rimessa=False)
            for n in (righe - 1, righe):
                fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", n, colonne, x, y))
                time.sleep(0.05)  # due segnali attaccati diventano uno, con la misura di prima
        finally:
            os.close(fd)
    except OSError as e:
        return {"errore": "la scheda non riceve la misura: %s" % str(e)[:120]}
    return dict(d, rimessa=True)


def ripresa(nome, session_id, errore, tipo, riuscita="", mancata=False):
    """Conta un tentativo della ripresa da sola (#5882) sulla macchina della sessione, con RIPRESA:
    {ok, tentativo} oppure {errore, rifiutata?, rete?}. Il testo lo porta poi Volta, nella scheda o con
    rispondi. Lo stesso errore ha un tentativo solo, la stessa fermata al più RIPRESA_MAX.
    Con `mancata` segna invece che l'ultimo tentativo non è arrivato alla sessione (#7598)."""
    if not ID.fullmatch(session_id or ""):
        return {"errore": "id di sessione non valido"}
    if tipo not in ("limite", "connessione", "interrotta") or not re.fullmatch(r"[0-9T:.Z+-]{10,40}", errore or ""):
        return {"errore": "errore da riprendere non valido"}
    return python_su(nome, RIPRESA, {"sessionId": session_id, "errore": errore, "tipo": tipo,
                                     "riuscita": riuscita or "", "max": RIPRESA_MAX,
                                     "mancate": RIPRESA_MANCATE, "mancata": bool(mancata)})


def main_cambia(verbo, argv):
    """rinomina MACCHINA SESSIONID [--portato] [-- NOME] e progetto MACCHINA SESSIONID [--iniziato] -- SLUG."""
    resto = argv[argv.index("--") + 1:] if "--" in argv else []
    testa = argv[:argv.index("--")] if "--" in argv else argv
    segno = "--portato" if verbo == "rinomina" else "--iniziato"
    portato = segno in testa
    testa = [a for a in testa if a != segno]
    if len(testa) != 2 or any(x.startswith("--") for x in testa) or (verbo == "progetto" and len(resto) != 1):
        print("uso: volta_sonda.py rinomina <macchina> <sessionId> [--portato] [-- <nome>]\n"
              "     volta_sonda.py progetto <macchina> <sessionId> [--iniziato] -- <slug>")
        return 2
    esito = cambia(testa[0], verbo, testa[1], " ".join(resto), portato)
    print(json.dumps(esito, ensure_ascii=True))
    return 0 if "errore" not in esito else 1


def apri(nome, sid, riavvia=False):
    """Prepara l'aggancio della sessione `sid` di `nome` ("qui" = questa macchina), prima di claude attach.

    claude attach riapre da solo una sessione finita o fermata (done, stopped), ma gli serve il servizio
    di Claude: senza, lo farebbe nascere a tempo, e da ssh morirebbe con la connessione lasciando nella
    scheda una shell vuota. Quindi qui il servizio si accende dove sopravvive, come per nasci. Con
    `riavvia` la sessione riparte prima con claude respawn (azione, che accende lei il servizio): serve
    dopo un errore (failed, crashed) e quando attach è uscito subito."""
    if ID.fullmatch(sid or "") is None:
        return {"errore": "id di sessione non valido"}
    if riavvia:
        r = azione(nome, "respawn", sid)
        if r.get("rifiutata") and r.get("viva"):
            # l'elenco era vecchio: la sessione è già accesa, basta l'aggancio col servizio (#5636)
            riavvia = False
    if riavvia:
        if r.get("rifiutata"):
            return {"errore": r["errore"]}
        if not r.get("ok"):
            return {"errore": "non si riavvia: %s" % (r.get("errore") or "nessuna risposta")}
        return {"ok": True, "riavviata": True}
    s = servizio(nome)
    if s.get("errore"):
        return {"errore": "il servizio di Claude non parte su %s: %s" % (chi(nome), s["errore"])}
    return {"ok": True, "riavviata": False, "servizio": s.get("come")}


# Le risposte JSON per Volta escono in ASCII (le accentate come è): su Windows lo stdout di Python è
# cp1252 e Volta lo legge come UTF-8, così un errore con un'accentata arrivava illeggibile (#5536).
def main_nasci(argv):
    resto = argv[argv.index("--") + 1:] if "--" in argv else []
    testa = argv[:argv.index("--")] if "--" in argv else argv
    if not testa:
        print(__doc__.strip())
        return 2
    progetto = testa[testa.index("--progetto") + 1] if "--progetto" in testa[:-1] else None
    esito = nasci(testa[0], " ".join(resto), progetto)
    print(json.dumps(esito, ensure_ascii=True))
    return 0 if "errore" not in esito else 1


COPIE = ("duplica", "fork")
OPZIONI_COPIA = ("--progetto", "--cartella", "--titolo")


def main_copia(verbo, argv):
    """duplica MACCHINA e fork MACCHINA SESSIONID, con --progetto, --cartella e --titolo. Duplica
    prende anche `-- PROMPT`: in un progetto Volta le passa /inizio (#5465)."""
    prompt = " ".join(argv[argv.index("--") + 1:]) if "--" in argv and verbo == "duplica" else ""
    argv = argv[:argv.index("--")] if "--" in argv else argv
    opz, resto, i = {}, [], 0
    while i < len(argv):
        if argv[i] in OPZIONI_COPIA and i + 1 < len(argv):
            opz[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            resto.append(argv[i])
            i += 1
    attesi = 2 if verbo == "fork" else 1
    if len(resto) != attesi or any(x.startswith("--") for x in resto):
        print("uso: volta_sonda.py %s <macchina>%s [--progetto <slug>] [--cartella <dir>]%s"
              % (verbo, " <sessionId>" if verbo == "fork" else "", " [--titolo <nome>]" if verbo == "fork" else " [-- <prompt>]"))
        return 2
    if verbo == "fork":
        esito = nasci(resto[0], "", opz.get("progetto"), opz.get("cartella"), resto[1], opz.get("titolo"))
    else:
        esito = nasci(resto[0], prompt, opz.get("progetto"), opz.get("cartella"))
    print(json.dumps(esito, ensure_ascii=True))
    return 0 if "errore" not in esito else 1


def main(argv):
    if argv and argv[0] == "sposta":
        # lo spostamento fra macchine sta in volta_sposta.py, accanto a questo file
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import volta_sposta
        return volta_sposta.main(argv[1:])
    if argv and argv[0] == "nasci":
        return main_nasci(argv[1:])
    if argv and argv[0] in COPIE:
        return main_copia(argv[0], argv[1:])
    if argv and argv[0] in CAMBI:
        return main_cambia(argv[0], argv[1:])
    if argv and argv[0] == "servizio":
        if len(argv) != 2:
            print("uso: volta_sonda.py servizio <macchina>")
            return 2
        esito = servizio(argv[1])
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "apri":
        resto = [a for a in argv[1:] if a != "--riavvia"]
        if len(resto) != 2:
            print("uso: volta_sonda.py apri <macchina> <id> [--riavvia]")
            return 2
        esito = apri(resto[0], resto[1], "--riavvia" in argv[1:])
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "congeda":
        resto = argv[1:]
        cartella = resto[resto.index("--cartella") + 1] if "--cartella" in resto[:-1] else None
        resto = [a for i, a in enumerate(resto) if a != "--cartella" and (i == 0 or resto[i - 1] != "--cartella")]
        auto = "--auto" in resto
        resto = [a for a in resto if a != "--auto"]
        if len(resto) != 3:
            print("uso: volta_sonda.py congeda <macchina> <id> <sessionId> [--cartella <dir>] [--auto]")
            return 2
        esito = congeda(resto[0], resto[1], resto[2], cartella, auto)
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "inizia":
        resto = argv[1:]
        cartella = resto[resto.index("--cartella") + 1] if "--cartella" in resto[:-1] else None
        resto = [a for i, a in enumerate(resto) if a != "--cartella" and (i == 0 or resto[i - 1] != "--cartella")]
        if len(resto) != 4:
            print("uso: volta_sonda.py inizia <macchina> <id> <sessionId> <progetto> [--cartella <dir>]")
            return 2
        esito = inizia(resto[0], resto[1], resto[2], resto[3], cartella)
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "rispondi":
        testo = " ".join(argv[argv.index("--") + 1:]) if "--" in argv else ""
        resto = argv[1:argv.index("--")] if "--" in argv else argv[1:]
        cartella = resto[resto.index("--cartella") + 1] if "--cartella" in resto[:-1] else None
        resto = [a for i, a in enumerate(resto) if a != "--cartella" and (i == 0 or resto[i - 1] != "--cartella")]
        if len(resto) != 3 or any(x.startswith("--") for x in resto):
            print("uso: volta_sonda.py rispondi <macchina> <id> <sessionId> [--cartella <dir>] -- <testo>")
            return 2
        esito = rispondi(resto[0], resto[1], resto[2], testo, cartella)
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "rimisura":
        if len(argv) != 4:
            print("uso: volta_sonda.py rimisura <macchina> <id> <terminale>")
            return 2
        esito = rimisura(*argv[1:])
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "giudice":
        if len(argv) != 3:
            print("uso: volta_sonda.py giudice <macchina> acceso|spento")
            return 2
        esito = giudice(argv[1], argv[2])
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "ripresa":
        mancata = "--mancata" in argv
        argv = [x for x in argv if x != "--mancata"]
        opz, resto, i = {}, [], 1
        while i < len(argv):
            if argv[i] in ("--errore", "--tipo", "--riuscita") and i + 1 < len(argv):
                opz[argv[i][2:]] = argv[i + 1]
                i += 2
            else:
                resto.append(argv[i])
                i += 1
        if len(resto) != 2 or not opz.get("errore") or not opz.get("tipo"):
            print("uso: volta_sonda.py ripresa <macchina> <sessionId> --errore <ora> --tipo limite|connessione [--riuscita <ora>] [--mancata]")
            return 2
        esito = ripresa(resto[0], resto[1], opz["errore"], opz["tipo"], opz.get("riuscita", ""), mancata)
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if argv and argv[0] == "azione":
        congedo, se_ferma = "--congedo" in argv[1:], "--se-ferma" in argv[1:]
        argv = [a for a in argv if a not in ("--congedo", "--se-ferma")]
        if len(argv) != 4:
            print("uso: volta_sonda.py azione <macchina> <logs|stop|respawn|rm> <id> [--congedo] [--se-ferma]")
            return 2
        esito = azione(argv[1], argv[2], argv[3], congedo, "risposta" if se_ferma else None)
        print(json.dumps(esito, ensure_ascii=True))
        return 0 if "errore" not in esito else 1
    if not argv or argv[0] != "volta":
        print(__doc__.strip())
        return 2
    percorso = argv[argv.index("--scrivi") + 1] if "--scrivi" in argv else None
    precedente = None
    if percorso:
        try:
            with open(os.path.expanduser(percorso), encoding="utf-8") as fh:
                precedente = json.load(fh)
        except (OSError, ValueError):
            pass
    if not isinstance(precedente, dict):
        precedente = None
    entro = time.monotonic() + attesa_lettura() - MARGINE_LETTURA
    scritto = {"doc": precedente}

    def parziale(voci):
        # D1: il file a ogni macchina che risponde, solo se quelle che hanno risposto dicono qualcosa di nuovo.
        # Le righe vecchia vengono sempre dal documento di prima, mai da una scrittura parziale.
        d = documento(voci, precedente)
        if cambia_per(d, scritto["doc"], {v["host"] for v in voci if not v.get("in_lettura")}):
            try:
                scrivi_atomico(percorso, d)
                scritto["doc"] = d
            except OSError:
                pass  # lo riscrive il giro in fondo

    with registro.Durata("giro") as dura:
        dati = documento(raccogli(gia_viste(precedente), (precedente or {}).get("macchine"), entro, "--fresca" in argv,
                                  parziale if percorso else None), precedente)
        giu = [m["macchina"] for m in dati["macchine"] if "irraggiungibile" in m and not m.get("spenta")]
        if giu:
            dura.esito, dura.errore = "parziale", "non rispondono: " + ", ".join(giu)
        spente_ora = [m["macchina"] for m in dati["macchine"] if m.get("spenta")]
        if spente_ora:
            dura.campi["spente"] = ", ".join(spente_ora)  # testo: una lista il registro la scarta (12/12/2026)
    # il giro in fondo si confronta con l'ultimo file scritto, anche parziale (D1). Col documento di prima,
    # un finale uguale a quello lasciava sul disco il file parziale, con le righe vecchia: le cartelle vive
    # di questa macchina si guardano a ogni documento, e fra parziale e finale possono cambiare.
    precedente = scritto["doc"]
    if percorso:
        if da_riscrivere(percorso, dati, precedente):
            # Windows rifiuta la rinomina mentre volta.js legge il file: un secondo tentativo dopo un attimo,
            # prima di far cadere il giro (revisione, 9/12/2026)
            try:
                scrivi_atomico(percorso, dati)
            except OSError:
                time.sleep(PAUSA_SCRITTURA)
                scrivi_atomico(percorso, dati)
        giu = [m["macchina"] for m in dati["macchine"] if "irraggiungibile" in m and not m.get("spenta")]
        spente_ora = [m["macchina"] for m in dati["macchine"] if m.get("spenta")]
        print("volta: %d sessioni%s%s" % (len(dati["sessioni"]), (", non rispondono: " + ", ".join(giu)) if giu else "",
                                         (", spente: " + ", ".join(spente_ora)) if spente_ora else ""))
    else:
        print(json.dumps(dati, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(togli_entro(sys.argv[1:])))
