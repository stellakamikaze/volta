#!/usr/bin/env python3
"""volta_microfono: il microfono di questa macchina arriva alle sessioni di Claude che girano su un'altra.

Claude Code registra la dettatura (barra spaziatrice tenuta premuta) dall'ingresso audio predefinito
della macchina dove gira la sessione, e non permette di sceglierne un altro. Quando la sessione è
aperta in Volta da un'altra macchina, la voce va portata là: questo script cattura il microfono qui
mentre la barra è tenuta (Volta lo dice dal socket microfono.sock), lo manda in ssh, e là lo suona dentro un microfono virtuale (BlackHole 2ch), che per la durata del
ponte diventa l'ingresso predefinito. Alla fine torna l'ingresso di prima. La trascrizione resta
quella di Claude Code.

Lato locale (lo lancia il mod, microfono.js):
  python3 volta_microfono.py accendi TARGET   apre il ponte verso TARGET (il nome ssh), o lo rinnova
  python3 volta_microfono.py spegni           lo chiude
  python3 volta_microfono.py cattura [NOME]   Windows: il microfono in PCM su stdout (lo lancia il ponte)
Lato remoto (lo lancia il ponte via ssh, o il mod prima di accendere):
  python3 volta_microfono.py ricevi [prendi]  suona in BlackHole il PCM che arriva da stdin; con `prendi` un altro
                                              ricevitore vivo cede il posto
  python3 volta_microfono.py ripara           rimette l'ingresso di prima se un ponte è morto male
  python3 volta_microfono.py barra            scrive qui gli spazi della barra tenuta là, a ritmo regolare
Tutti e due:
  python3 volta_microfono.py stato            JSON: ponte locale, ingresso attuale, BlackHole presente
  python3 volta_microfono.py --prova          esce 0

Regole:
  - il ponte locale vive finché il mod lo rinnova: senza un `accendi` per SCADENZA secondi si chiude
    da solo (Volta chiusa, mod fermo, macchina in stop);
  - il microfono virtuale è uno e va alla macchina che la persona sta toccando (#7996, 29/12/2026): un portatile lo
    teneva da solo, con nessuno davanti da tre ore, e le altre trovavano "usato da un'altra macchina". Un ponte
    nato su una macchina toccata da poco lancia `ricevi prendi`, e quello di prima cede (SIGUSR1). Chi ha ceduto, o ha
    trovato il posto preso, resta in `riposo` senza ssh, e lo riprende al primo tocco o alla barra tenuta (`riposa`);
  - se ssh cade il ponte non muore: si ricollega da solo (`riprende`, #8019, 29/12/2026), subito e poi a pause che
    crescono fino a 30 s. Un risveglio del computer, la barra tenuta o il primo tocco dopo una pausa accorciano
    l'attesa. Prima il ponte finiva in errore e lo rilanciava il mod: un minuto senza dettatura a coperchio riaperto;
  - `ricevi` senza `prendi` non tocca niente se un altro ponte è vivo, e mai se BlackHole manca; salva l'UID dell'ingresso
    di prima e lo rimette quando il flusso finisce, anche su SIGTERM e SIGHUP. Due `ricevi` partiti
    insieme non passano tutti e due: il primo tiene microfono.lock (`lucchetto`) finché vive;
  - l'ingresso di prima torna solo se l'ingresso attuale è ancora BlackHole: una scelta fatta a mano
    nel frattempo non si tocca; se quello di prima è sparito (cuffie staccate) torna il primo ingresso
    vero, e BlackHole non si salva mai come "prima";
  - il pid salvato vale solo se la sua riga di comando è ancora questo script: un pid tornato libero e
    preso da un altro programma non passa per un ponte vivo;
  - il ricevitore chiude da solo dopo SILENZIO secondi senza audio in arrivo: la rete è caduta;
  - `ripara` copre il ricevitore ucciso senza poter ripulire (kill -9, riavvio): la lancia la sonda
    delle sessioni (volta_sonda.py) a ogni lettura, finché trova microfono.json;
  - un ingresso Bluetooth non si cattura mai (`sorgente`): porta cassa o cuffia al profilo telefonata e
    ovatta la musica. Se il predefinito è Bluetooth il ponte prende il microfono integrato, o uno USB;
  - col coperchio chiuso il microfono integrato è muto: il ponte prende uno USB (la webcam), e un ponte
    già acceso si rifà al primo `accendi` dopo il cambio;
  - `ricevi` tiene il PCM allineato ai campioni (`Allineamento`): un flusso arrivato sfasato di un byte
    suonerebbe come rumore forte e costante, e la dettatura direbbe "No audio detected"; il byte tolto
    finisce in ~/.cache/volta/microfono-ricevi.log;
  - `spegni` chiude tutto il gruppo del ponte, anche quando il ponte è morto e restano cattura e ssh;
  - il microfono si apre solo con la barra tenuta (#6757, 27/11/2026): a barra rilasciata il ponte manda
    silenzio e nessuna cattura gira, quindi la luce della webcam resta spenta. Volta manda `1` a
    microfono.sock a ogni ripetizione della barra e `0` al rilascio (`Cattura`); microfono.pronto c'è
    mentre arriva audio vero, e fino ad allora Volta trattiene gli spazi ripetuti;
  - gli spazi ripetuti li scrive `barra`, sull'altra macchina (#6659, 25/12/2026). Claude Code smette di
    ascoltare dopo 200 ms senza uno spazio, e un Wi-Fi con la rete buona lascia già buchi di 200 ms: la
    dettatura si fermava a metà frase. Con `microfono.ritmo` Volta non manda più le ripetizioni nella
    scheda: dice `1 <terminale>` al ponte, il ponte lo passa in ssh (`Ritmo`), e là gli spazi escono ogni
    30 ms dall'orologio di quella macchina. Senza `microfono.ritmo` (mod vecchio di là, ssh caduto) le
    ripetizioni passano dalla rete come prima.

Sta nella cartella del mod, come volta_sonda.py: arriva su ogni macchina con l'aggiornamento del mod, e
il ponte lo trova là allo stesso posto (~/.config/herdr-app/mods/arturo).

Il lato locale gira su macOS e su Windows (#7996, 29/12/2026); il lato remoto (`ricevi`, `barra`) solo su macOS,
perché il microfono virtuale è BlackHole. Su Linux `accendi` risponde che manca il supporto, e volta.js non lancia
il ponte. Su Windows cambiano tre cose:
  - la cattura è `cattura`, waveIn di Windows con ctypes: segue l'ingresso predefinito e non vuole ffmpeg;
  - Volta parla al ponte in UDP su 127.0.0.1, perché il Python di Windows non apre i socket AF_UNIX. Porta e chiave
    stanno in microfono.porta: il file sparisce da solo quando il ponte muore, comunque muoia (`apri_porta`), e un
    messaggio senza la chiave non apre il microfono;
  - select lì accetta solo socket: fra il ponte e i tubi di cattura e ssh ci sono `Lettura` e `Scrittura`.
microfono.log e microfono-ricevi.log ruotano oltre REGISTRO_MAX (`ruota`).
Variabili per i banchi: VOLTA_CACHE, VOLTA_MIC_AUDIO (un file JSON al posto di CoreAudio:
{"predefinito": uid, "ingressi": [{"uid", "nome", "trasporto"}], "coperchio_chiuso": bool}), VOLTA_MIC_CATTURA, VOLTA_MIC_SUONA e
VOLTA_MIC_SSH (JSON: l'argv che sostituisce ffmpeg di cattura, ffmpeg di uscita e ssh col comando),
VOLTA_MIC_SSH_BARRA e VOLTA_MIC_HC (JSON: l'argv al posto di ssh verso `barra` e di `hc connect`),
VOLTA_MIC_SCADENZA e VOLTA_MIC_SILENZIO (secondi), VOLTA_MIC_TOCCO (un file: la sua ora è l'ultimo tocco).
Solo libreria standard, Python 3.8+.
"""
from __future__ import annotations

import json
import math
import os
import re
import secrets
import select
import shutil
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
# Niente .pyc nella cartella del mod: Herdr ricarica il mod a ogni file nuovo che vi compare, anche in
# __pycache__, e la ricarica ferma per sempre le attese di Volta (cx.sleep di Sposta, #5556, 13/11/2026).
# La variabile vale per i Python figli (lo spostamento staccato, il microfono).
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
from pathlib import Path

BLUETOOTH = ("blue", "blea")    # kAudioDeviceTransportType di cuffie e casse Bluetooth
VIRTUALE = "BlackHole"          # il microfono virtuale si riconosce dal nome
SCADENZA = float(os.environ.get("VOLTA_MIC_SCADENZA") or 100)   # secondi senza rinnovo dopo i quali il ponte locale si chiude
FREQUENZA = 16000               # PCM 16 bit mono in viaggio: basta alla voce, 32 kB al secondo
SILENZIO = float(os.environ.get("VOLTA_MIC_SILENZIO") or 8)     # secondi senza un byte dopo i quali il ricevitore chiude: la rete è caduta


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
    tmp.write_text(json.dumps(dati, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for giro in range(25):
        try:
            os.replace(str(tmp), str(f))
            return
        except PermissionError:     # Windows: un altro processo lo sta leggendo in questo istante
            if os.name != "nt" or giro == 24:
                raise
            time.sleep(0.02)


REGISTRO_MAX = 512 * 1024   # oltre, un registro del ponte passa a <nome>.1 e riparte vuoto (#5335)


def ruota(f: Path) -> None:
    """microfono.log e microfono-ricevi.log crescevano senza fine: il ponte si accende a ogni sessione di
    un'altra macchina guardata. Oltre REGISTRO_MAX il file diventa <nome>.1 (quello di prima si perde)."""
    try:
        if f.stat().st_size > REGISTRO_MAX:
            os.replace(str(f), str(f) + ".1")
    except OSError:
        pass


def vivo(pid) -> bool:
    """Il processo `pid` c'è ancora? Su Windows os.kill(pid, 0) termina il processo invece di guardarlo
    (#6509, 23/11/2026): lì il pid si guarda con OpenProcess e GetExitCodeProcess, come vivo() di volta_sonda."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes as w
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = w.HANDLE
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() == 5  # accesso negato: c'è, di un altro utente
        try:
            c = w.DWORD()
            return not k.GetExitCodeProcess(h, ctypes.byref(c)) or c.value == 259  # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def nostro(pid, ruolo: str) -> bool:
    """Il pid salvato è ancora questo script in quel ruolo (`ricevi`, `ponte`)? Un pid torna libero e lo
    prende un altro programma: `vivo` da solo lo scambia per un ponte vivo, e l'ingresso resta quello
    virtuale. Se ps non risponde vale `vivo`. Su Windows il ponte vivo tiene aperto microfono.porta; appena nato
    non l'ha ancora, e per NASCITA secondi vale `vivo`."""
    if not vivo(pid):
        return False
    if os.name == "nt":
        if file_porta().exists():
            return True
        try:
            return time.time() - file_locale().stat().st_mtime < NASCITA
        except OSError:
            return False
    try:
        r = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True,
                           errors="replace", stdin=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return True
    riga = (r.stdout or "").strip()
    if r.returncode != 0 or not riga:
        return False
    return "volta_microfono" in riga and ruolo in riga.split()


NASCITA = 10.0      # secondi entro cui un ponte appena lanciato su Windows apre la sua porta


def finto(nome: str):
    v = os.environ.get(nome)
    return json.loads(v) if v else None


def ffmpeg() -> str | None:
    for p in (shutil.which("ffmpeg"), "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if p and os.path.exists(p):
            return p
    return None


# ---- l'ingresso predefinito: CoreAudio con ctypes, niente da installare ----

class Audio:
    """ingressi() -> [{"uid", "nome"}], predefinito() -> uid, metti(uid) -> bool."""

    def __init__(self):
        import ctypes
        import struct
        self.c, self.s = ctypes, struct
        self.ca = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
        self.cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        u32, vp = ctypes.c_uint32, ctypes.c_void_p

        class Indirizzo(ctypes.Structure):
            _fields_ = [("selettore", u32), ("ambito", u32), ("elemento", u32)]
        self.Indirizzo = Indirizzo
        pi, pu = ctypes.POINTER(Indirizzo), ctypes.POINTER(u32)
        self.ca.AudioObjectGetPropertyDataSize.argtypes = [u32, pi, u32, vp, pu]
        self.ca.AudioObjectGetPropertyData.argtypes = [u32, pi, u32, vp, pu, vp]
        self.ca.AudioObjectSetPropertyData.argtypes = [u32, pi, u32, vp, u32, vp]
        self.cf.CFStringGetCString.argtypes = [vp, ctypes.c_char_p, ctypes.c_long, u32]
        self.cf.CFStringGetCString.restype = ctypes.c_bool
        self.cf.CFRelease.argtypes = [vp]

    def _q(self, quattro: str) -> int:
        return self.s.unpack(">I", quattro.encode("ascii"))[0]

    def _dato(self, oggetto: int, selettore: str, ambito: str = "glob") -> bytes:
        c = self.c
        a = self.Indirizzo(self._q(selettore), self._q(ambito), 0)
        n = c.c_uint32(0)
        if self.ca.AudioObjectGetPropertyDataSize(oggetto, c.byref(a), 0, None, c.byref(n)) != 0 or not n.value:
            return b""
        buf = c.create_string_buffer(n.value)
        if self.ca.AudioObjectGetPropertyData(oggetto, c.byref(a), 0, None, c.byref(n), buf) != 0:
            return b""
        return buf.raw[:n.value]

    def _testo(self, oggetto: int, selettore: str) -> str:
        c = self.c
        b = self._dato(oggetto, selettore)
        if len(b) != c.sizeof(c.c_void_p):
            return ""
        ref = c.c_void_p(self.s.unpack("@P", b)[0])
        out = c.create_string_buffer(512)
        riuscito = self.cf.CFStringGetCString(ref, out, 512, 0x08000100)  # UTF-8
        self.cf.CFRelease(ref)
        return out.value.decode("utf-8", "replace") if riuscito else ""

    def _dispositivi(self) -> list:
        b = self._dato(1, "dev#")  # 1 = kAudioObjectSystemObject
        return [i for i in self.s.unpack("@%dI" % (len(b) // 4), b) if self._dato(i, "stm#", "inpt")]

    def _trasporto(self, oggetto: int) -> str:
        b = self._dato(oggetto, "tran")
        return b[::-1].decode("ascii", "replace") if len(b) == 4 and sys.byteorder == "little" else b.decode("ascii", "replace")

    def ingressi(self) -> list:
        return [{"uid": self._testo(i, "uid "), "nome": self._testo(i, "lnam"), "trasporto": self._trasporto(i)}
                for i in self._dispositivi()]

    def coperchio_chiuso(self) -> bool:
        """Il MacBook col coperchio chiuso (monitor esterno): il microfono integrato c'è ma registra
        silenzio. Un Mac senza coperchio non ha la voce AppleClamshellState e risponde False."""
        try:
            r = subprocess.run(["/usr/sbin/ioreg", "-r", "-k", "AppleClamshellState", "-d", "4"],
                               capture_output=True, text=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            return False
        return bool(re.search(r'"AppleClamshellState"\s*=\s*Yes', r.stdout))

    def predefinito(self) -> str:
        b = self._dato(1, "dIn ")
        return self._testo(self.s.unpack("@I", b)[0], "uid ") if len(b) == 4 else ""

    def metti(self, uid: str) -> bool:
        c = self.c
        for i in self._dispositivi():
            if self._testo(i, "uid ") == uid:
                a = self.Indirizzo(self._q("dIn "), self._q("glob"), 0)
                v = c.c_uint32(i)
                return self.ca.AudioObjectSetPropertyData(1, c.byref(a), 0, None, 4, c.byref(v)) == 0
        return False


class AudioFinto:
    """Lo stesso contratto su un file JSON, per i banchi."""

    def __init__(self, file: str):
        self.f = Path(file)

    def ingressi(self) -> list:
        return leggi(self.f).get("ingressi") or []

    def predefinito(self) -> str:
        return leggi(self.f).get("predefinito") or ""

    def coperchio_chiuso(self) -> bool:
        return bool(leggi(self.f).get("coperchio_chiuso"))

    def metti(self, uid: str) -> bool:
        d = leggi(self.f)
        if not any(x.get("uid") == uid for x in d.get("ingressi") or []):
            return False
        d["predefinito"] = uid
        scrivi(self.f, d)
        return True


class AudioWindows:
    """Gli ingressi di Windows, da waveIn (winmm) con ctypes: `ingressi` e `predefinito` come Audio, più `apri` per
    la cattura. L'ingresso predefinito qui non si cambia mai: Windows non fa da ricevitore."""

    MAPPER = 0xFFFFFFFF         # "l'ingresso predefinito", anche quando cambia
    PREFERITO = 0x2015          # DRVM_MAPPER_PREFERRED_GET
    IDENTITA, LUNGA = 0x0811, 0x0812    # DRV_QUERYFUNCTIONINSTANCEID e la sua misura
    REGISTRO = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Capture\%s\Properties"
    TRASPORTO = "{a45c254e-df1c-4efd-8020-67d146a850e0},24"     # PKEY_Device_EnumeratorName
    FORMA = "{1da5d803-d492-4edd-8c23-e0c0ffee7f0e},0"          # PKEY_AudioEndpoint_FormFactor: 4 è un microfono

    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self.c, self.w = ctypes, w
        self.mm = ctypes.WinDLL("winmm")
        self.mm.waveInMessage.argtypes = [ctypes.c_void_p, w.UINT, ctypes.c_void_p, ctypes.c_void_p]

        class Capacita(ctypes.Structure):
            _pack_ = 1
            _fields_ = [("mid", w.WORD), ("pid", w.WORD), ("versione", w.UINT), ("nome", w.WCHAR * 32),
                        ("formati", w.DWORD), ("canali", w.WORD), ("riserva", w.WORD)]
        self.Capacita = Capacita

    def _uid(self, i: int) -> str:
        n = self.w.ULONG(0)
        if self.mm.waveInMessage(i, self.LUNGA, self.c.addressof(n), None) or not n.value:
            return ""
        b = self.c.create_string_buffer(n.value + 2)
        if self.mm.waveInMessage(i, self.IDENTITA, self.c.addressof(b), n.value):
            return ""
        return b.raw.decode("utf-16-le", "replace").split("\0")[0]

    def _trasporto(self, uid: str) -> str:
        """Il collegamento, con le sigle di CoreAudio che `sorgente` conosce: "blue", "usb ", "bltn". Un ingresso
        della scheda audio vale come integrato solo se è un microfono: Stereo Mix registra ciò che il computer suona."""
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, self.REGISTRO % uid.rsplit(".", 1)[-1]) as k:
                tipo = str(winreg.QueryValueEx(k, self.TRASPORTO)[0]).upper()
                if tipo == "HDAUDIO" and winreg.QueryValueEx(k, self.FORMA)[0] != 4:
                    return "linea"
        except OSError:
            return ""
        return "blue" if tipo.startswith("BTH") else {"USB": "usb ", "HDAUDIO": "bltn"}.get(tipo, tipo.lower())

    def ingressi(self) -> list:
        fuori = []
        for i in range(self.mm.waveInGetNumDevs()):
            c = self.Capacita()
            if self.mm.waveInGetDevCapsW(self.c.c_void_p(i), self.c.byref(c), self.c.sizeof(c)) == 0:
                uid = self._uid(i)
                fuori.append({"uid": uid or c.nome, "nome": c.nome, "trasporto": self._trasporto(uid), "indice": i})
        return fuori

    def predefinito(self) -> str:
        i, stato = self.w.DWORD(self.MAPPER), self.w.DWORD(0)
        if self.mm.waveInMessage(self.MAPPER, self.PREFERITO, self.c.addressof(i), self.c.addressof(stato)):
            return ""
        return next((x["uid"] for x in self.ingressi() if x["indice"] == i.value), "")

    def metti(self, uid: str) -> bool:
        return False

    def cattura(self, nome: str | None, scrivi_pezzo) -> str:
        """Registra in PCM 16 kHz mono e passa ogni pezzo a `scrivi_pezzo`, finché quello regge. Torna il motivo
        per cui ha smesso. `nome` None segue l'ingresso predefinito."""
        c, w = self.c, self.w

        class Formato(c.Structure):
            _pack_ = 1
            _fields_ = [("tipo", w.WORD), ("canali", w.WORD), ("frequenza", w.DWORD), ("al_secondo", w.DWORD),
                        ("blocco", w.WORD), ("bit", w.WORD), ("altro", w.WORD)]

        class Testa(c.Structure):
            _fields_ = [("dati", c.c_void_p), ("lunga", w.DWORD), ("registrati", w.DWORD), ("utente", c.c_void_p),
                        ("stato", w.DWORD), ("giri", w.DWORD), ("prossima", c.c_void_p), ("riserva", c.c_void_p)]
        k = c.WinDLL("kernel32")
        k.CreateEventW.restype = w.HANDLE
        k.CreateEventW.argtypes = [c.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR]
        k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        mm = self.mm
        mm.waveInOpen.argtypes = [c.POINTER(c.c_void_p), w.UINT, c.c_void_p, w.HANDLE, c.c_void_p, w.DWORD]
        for f in ("waveInPrepareHeader", "waveInAddBuffer"):
            getattr(mm, f).argtypes = [c.c_void_p, c.c_void_p, w.UINT]
        mm.waveInStart.argtypes = mm.waveInReset.argtypes = mm.waveInClose.argtypes = [c.c_void_p]
        indice, modo = self.MAPPER, 0x50000     # CALLBACK_EVENT
        if nome:
            indice = next((x["indice"] for x in self.ingressi() if x["nome"] == nome), None)
            if indice is None:
                return "il microfono %s non c'è più" % nome
            modo |= 4                           # WAVE_MAPPED: Windows converte al formato chiesto
        formato = Formato(1, 1, FREQUENZA, 2 * FREQUENZA, 2, 16, 0)
        evento, h = k.CreateEventW(None, False, False, None), c.c_void_p()
        esito = mm.waveInOpen(c.byref(h), indice, c.byref(formato), evento, None, modo)
        if esito:
            return {2: "nessun microfono su questa macchina", 6: "nessun microfono su questa macchina",
                    4: "il microfono è occupato da un altro programma",
                    1: "permesso microfono negato"}.get(esito, "il microfono non si apre (errore %d di Windows)" % esito)
        pezzi = []
        try:
            for _ in range(10):                 # 200 ms di riserva, a pezzi da 20
                b = c.create_string_buffer(len(ZERI))
                t = Testa(c.addressof(b), len(ZERI), 0, None, 0, 0, None, None)
                mm.waveInPrepareHeader(h, c.byref(t), c.sizeof(t))
                mm.waveInAddBuffer(h, c.byref(t), c.sizeof(t))
                pezzi.append((t, b))
            if mm.waveInStart(h):
                return "il microfono non parte"
            primo = 0
            while True:
                t, b = pezzi[primo]
                if not t.stato & 1:             # WHDR_DONE
                    if k.WaitForSingleObject(evento, 3000):
                        return "il microfono si è fermato"
                    continue
                if not scrivi_pezzo(b.raw[:t.registrati]):
                    return ""
                if mm.waveInAddBuffer(h, c.byref(t), c.sizeof(t)):
                    return "il microfono si è staccato"
                primo = (primo + 1) % len(pezzi)
        finally:
            mm.waveInReset(h)
            mm.waveInClose(h)


def cmd_cattura(argv: list) -> int:
    """Windows: il microfono in PCM su stdout, finché chi legge resta. Il ponte la ferma chiudendo il processo."""
    if os.name != "nt":
        print("cattura gira solo su Windows: sul Mac cattura ffmpeg", file=sys.stderr)
        return 2

    def scrivi_pezzo(b: bytes) -> bool:
        try:
            while b:
                b = b[os.write(1, b):]
            return True
        except OSError:
            return False
    motivo = AudioWindows().cattura(argv[0] if argv else None, scrivi_pezzo)
    if motivo:
        sys.stderr.buffer.write((motivo + "\n").encode("utf-8"))
        sys.stderr.flush()
    return 1 if motivo else 0


def audio():
    """L'audio di questa macchina, o None dove non si sa leggerlo (Linux)."""
    file = os.environ.get("VOLTA_MIC_AUDIO")
    if file:
        return AudioFinto(file)
    if os.name == "nt":
        try:
            return AudioWindows()
        except (OSError, AttributeError):
            return None
    if sys.platform != "darwin":
        return None
    try:
        return Audio()
    except (OSError, AttributeError):
        return None


def virtuale(a) -> dict | None:
    return next((x for x in a.ingressi() if VIRTUALE.lower() in (x.get("nome") or "").lower()), None)


def sorgente(a) -> str | None:
    """Il nome dell'ingresso da catturare, o None per quello predefinito.

    Un ingresso Bluetooth non si cattura: aprire il microfono di una cassa o di una cuffia la porta dal
    profilo musica (A2DP) a quello telefonata (HFP, 16 kHz mono), e la musica che sta suonando là
    diventa ovattata finché il ponte resta acceso. Se il predefinito è Bluetooth si prende il microfono
    integrato, o in mancanza uno USB. Senza alternativa resta il predefinito.

    Col coperchio chiuso il microfono integrato registra silenzio, anche se resta il predefinito: il
    Un portatile attaccato a monitor e webcam mandava -91 dB all'altra macchina (16/11/2026). Allora si
    prende uno USB (la webcam), e l'integrato non vale come alternativa al Bluetooth."""
    if a is None:
        return None
    ingressi = a.ingressi()
    pre = a.predefinito()
    tipo = next((x.get("trasporto") for x in ingressi if x.get("uid") == pre), "")
    chiuso = bool(getattr(a, "coperchio_chiuso", lambda: False)())
    if tipo in BLUETOOTH:
        ordine = ("usb ",) if chiuso else ("bltn", "usb ")
    elif tipo == "bltn" and chiuso:
        ordine = ("usb ",)
    else:
        return None
    for trasporto in ordine:
        for x in ingressi:
            if x.get("trasporto") == trasporto and x.get("nome") and VIRTUALE.lower() not in x["nome"].lower():
                return x["nome"]
    return None


# ---- lato remoto ----

def file_remoto() -> Path:
    return cache() / "microfono.json"


def vero(a, salvo=None) -> str | None:
    """Un ingresso vero: quello salvato se c'è ancora, altrimenti il primo che non è il virtuale."""
    veri = [x.get("uid") for x in a.ingressi() if x.get("uid") and VIRTUALE.lower() not in (x.get("nome") or "").lower()]
    return salvo if salvo in veri else (veri[0] if veri else None)


def rimetti(a, stato: dict) -> bool:
    """L'ingresso di prima torna solo se l'attuale è ancora quello virtuale. True se l'ha cambiato.
    Se quello di prima è sparito, o era lui stesso il virtuale, torna il primo ingresso vero."""
    messo = stato.get("virtuale")
    if not messo or a.predefinito() != messo:
        return False
    uid = vero(a, stato.get("prima"))
    return bool(uid) and a.metti(uid)


def cmd_ripara() -> int:
    stato = leggi(file_remoto())
    if not stato:
        print(json.dumps({"esito": "niente da riparare"}))
        return 0
    if nostro(stato.get("pid"), "ricevi"):
        print(json.dumps({"esito": "ponte vivo"}))
        return 0
    a = audio()
    cambiato = rimetti(a, stato) if a else False
    file_remoto().unlink(missing_ok=True)
    print(json.dumps({"esito": "riparato", "rimesso": cambiato}))
    return 0


def indice_uscita(ff: str, nome: str) -> int | None:
    """L'indice che ffmpeg (audiotoolbox) dà al dispositivo: sta nell'elenco che stampa su stderr."""
    try:
        r = subprocess.run([ff, "-hide_banner", "-f", "lavfi", "-i", "anullsrc", "-t", "0.1", "-f", "audiotoolbox",
                            "-list_devices", "true", "-"], capture_output=True, text=True, errors="replace",
                           stdin=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    for riga in (r.stderr or "").splitlines():
        m = re.search(r"\[(\d+)\]\s+(.+?),\s", riga)
        if m and nome.lower() in m.group(2).lower():
            return int(m.group(1))
    return None


def scrivi_entro(fd: int, dati: bytes, secondi: float) -> bool:
    """Scrive tutto su `fd` (non bloccante) entro `secondi`, o torna False. Un ffmpeg fermo sull'uscita
    non legge più: una scrittura senza tetto terrebbe il ricevitore appeso e l'ingresso sul virtuale."""
    fine = time.time() + secondi
    while dati:
        resta = fine - time.time()
        if resta <= 0:
            return False
        _, pronto, _ = select.select([], [fd], [], resta)
        if not pronto:
            return False
        try:
            scritti = os.write(fd, dati) if isinstance(fd, int) else fd.send(dati)
        except BlockingIOError:
            continue
        except OSError:
            return False
        dati = dati[scritti:]
    return True


class Lettura:
    """Windows: il tubo di un processo figlio letto da un socket, perché lì select non accetta i tubi."""

    def __init__(self, tubo):
        self.qui, di_la = socket.socketpair()
        self.qui.setblocking(False)

        def passa():
            try:
                while True:
                    b = os.read(tubo.fileno(), 8192)
                    if not b:
                        break
                    di_la.sendall(b)
            except (OSError, ValueError):
                pass
            di_la.close()
        threading.Thread(target=passa, daemon=True).start()


class Scrittura:
    """Windows: lo stdin di un processo figlio scritto da un socket. Quando il figlio non legge più il socket cade,
    e chi scrive se ne accorge; `chiudi` consegna ciò che resta e chiude il tubo."""

    def __init__(self, tubo):
        self.qui, di_la = socket.socketpair()
        self.qui.setblocking(False)

        def passa():
            try:
                while True:
                    b = di_la.recv(8192)
                    if not b:
                        break
                    while b:
                        b = b[os.write(tubo.fileno(), b):]
            except (OSError, ValueError):
                pass
            di_la.close()
            try:
                tubo.close()
            except OSError:
                pass
        threading.Thread(target=passa, daemon=True).start()

    def chiudi(self) -> None:
        self.qui.close()


class Allineamento:
    """Tiene il PCM a 16 bit allineato ai campioni: se il flusso arriva sfasato di un byte, lo riallinea.

    Il 16/11/2026 un avvio del ponte è nato sfasato: in BlackHole arrivava un rumore costante a -15 dB al posto
    della stanza a -60, e Claude rispondeva "No audio detected". Il PCM grezzo non dice dove comincia un campione,
    ma il segnale sì: letto al passo giusto un microfono vero ha energia bassa, letto un byte più avanti il byte
    basso finisce in quello alto e diventa rumore forte. Ogni FINESTRA byte si misurano tutte e due le letture:
    se quella spostata è più bassa di SCARTO dB per DI_FILA finestre, si toglie un byte e lo si scrive nel log.
    Il silenzio digitale e la voce forte restano come sono: lì la lettura giusta è già la più bassa."""

    FINESTRA = 2 * FREQUENZA // 2   # mezzo secondo di audio
    SCARTO = 15.0
    DI_FILA = 2

    def __init__(self, registro=None):
        self.finestra = bytearray()
        self.sospetti = 0
        self.tolti = 0
        self.inviati = 0
        self.registro = registro

    @staticmethod
    def livello(b: bytes) -> float:
        b = b[:len(b) // 2 * 2]
        if not b:
            return -120.0
        import array
        a = array.array("h", b)
        if sys.byteorder != "little":
            a.byteswap()
        campioni = a[::4] or a
        q = sum(x * x for x in campioni) / len(campioni)
        return 20 * math.log10(max(1.0, math.sqrt(q)) / 32768)

    def passa(self, pezzo: bytes) -> bytes:
        """Il pezzo da mandare avanti: uguale a quello arrivato, o senza il primo byte se il flusso era sfasato."""
        if self.sospetti >= self.DI_FILA and pezzo:
            pezzo = pezzo[1:]
            self.sospetti = 0
            self.tolti += 1
            self.finestra.clear()
            if self.registro:
                self.registro("riallineato: tolto un byte (volta %d)" % self.tolti)
        # la finestra comincia sempre all'inizio di un campione del flusso mandato avanti: dopo un byte tolto
        # può ripartire da un punto dispari, e allora il suo primo byte non si misura
        self.finestra += pezzo[1:] if not self.finestra and self.inviati % 2 else pezzo
        self.inviati += len(pezzo)
        while len(self.finestra) >= self.FINESTRA + 1:
            f = bytes(self.finestra[:self.FINESTRA + 1])
            del self.finestra[:self.FINESTRA]
            giusto, spostato = self.livello(f[:-1]), self.livello(f[1:])
            self.sospetti = self.sospetti + 1 if spostato < giusto - self.SCARTO else 0
        return pezzo


def registro_ricevi(riga: str) -> None:
    """Una riga in ~/.cache/volta/microfono-ricevi.log: qui si vede se il ricevitore ha dovuto riallineare."""
    try:
        cache().mkdir(parents=True, exist_ok=True)
        ruota(cache() / "microfono-ricevi.log")
        with open(cache() / "microfono-ricevi.log", "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), riga))
    except OSError:
        pass


def lucchetto() -> bool:
    """Prende microfono.lock per tutta la vita del ricevitore, o torna False se lo tiene un altro.

    Due `ricevi` partiti insieme (la Volta vera e una di prova verso la stessa macchina, rinate dopo una
    caduta di rete) leggevano tutti e due microfono.json vuoto prima che uno lo scrivesse: il secondo
    salvava BlackHole come attuale, e il primo che chiudeva rimetteva l'ingresso mentre l'altro suonava
    (revisione del 5/12/2026). Il lucchetto cade da solo quando il processo muore, anche con kill -9.
    Il descrittore non passa ai figli: un ffmpeg rimasto appeso non tiene il microfono occupato."""
    try:
        import fcntl
    except ImportError:  # Windows: lì `ricevi` non parte
        return True
    cache().mkdir(parents=True, exist_ok=True)
    fd = os.open(str(cache() / "microfono.lock"), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return False
    return True


OCCUPATO = "microfono usato da un'altra macchina"


def fai_cedere() -> bool:
    """Chiede il posto al ricevitore vivo e aspetta che rimetta l'ingresso e lasci il lucchetto. True se il posto è
    nostro. Un ricevitore di prima del 29/12/2026 non sa cedere, e SIGUSR1 lo ucciderebbe a metà: gli va TERM."""
    d = leggi(file_remoto())
    if nostro(d.get("pid"), "ricevi"):
        try:
            os.kill(d["pid"], signal.SIGUSR1 if d.get("cede") else signal.SIGTERM)
        except OSError:
            pass
    for _ in range(60):
        if lucchetto():
            return True
        time.sleep(0.1)
    return False


def cmd_ricevi(prendi: bool = False) -> int:
    def esci(codice: int, **d) -> int:
        print(json.dumps(d, ensure_ascii=True), flush=True)
        return codice
    a = audio()
    if a is None or isinstance(a, AudioWindows):
        return esci(2, esito="errore", motivo="su questa macchina il ponte del microfono non c'è ancora")
    bh = virtuale(a)
    if not bh:
        return esci(3, esito="errore", motivo="manca BlackHole")
    if not lucchetto() and not (prendi and fai_cedere()):
        return esci(4, esito="errore", motivo=OCCUPATO)
    stato = leggi(file_remoto())
    if nostro(stato.get("pid"), "ricevi"):
        return esci(4, esito="errore", motivo=OCCUPATO)
    if stato:  # un ponte morto male: prima torna il suo ingresso, poi si parte da capo
        rimetti(a, stato)
        file_remoto().unlink(missing_ok=True)
    suona = finto("VOLTA_MIC_SUONA")
    if not suona:
        ff = ffmpeg()
        if not ff:
            return esci(5, esito="errore", motivo="manca ffmpeg")
        indice = indice_uscita(ff, bh["nome"])
        if indice is None:
            return esci(5, esito="errore", motivo="ffmpeg non vede BlackHole fra le uscite")
        suona = [ff, "-loglevel", "error", "-fflags", "nobuffer", "-probesize", "32", "-analyzeduration", "0",
                 "-f", "s16le", "-ar", str(FREQUENZA), "-ac", "1", "-i", "-",
                 "-ac", "2", "-ar", "48000", "-f", "audiotoolbox", "-audio_device_index", str(indice), "-"]
    attuale = a.predefinito()
    # il virtuale non è mai "prima": se è già l'ingresso (un ponte finito male), dopo torna un ingresso vero
    prima = attuale if attuale != bh["uid"] else (vero(a) or "")
    stato = {"pid": os.getpid(), "prima": prima, "virtuale": bh["uid"], "da": time.time(), "cede": True}

    def ferma(*_):
        raise SystemExit(0)

    def cedi(*_):
        try:
            os.write(1, b'{"esito": "ceduto"}\n')
        except OSError:
            pass
        raise SystemExit(0)
    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(s, ferma)
    signal.signal(signal.SIGUSR1, cedi)     # prima di microfono.json, che dice agli altri che qui si può chiedere
    scrivi(file_remoto(), stato)
    figlio = None
    try:
        if attuale != bh["uid"] and not a.metti(bh["uid"]):
            return esci(6, esito="errore", motivo="non riesco a cambiare l'ingresso audio")
        figlio = subprocess.Popen(suona, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(json.dumps({"esito": "attivo", "prima": prima}), flush=True)
        # Il flusso passa di qui e non va dritto a ffmpeg: il ponte manda audio di continuo (silenzio a barra
        # rilasciata, il microfono a barra tenuta), quindi SILENZIO secondi senza un byte vogliono dire rete caduta. sshd da solo se ne
        # accorgerebbe dopo ore, e intanto l'ingresso resterebbe quello virtuale.
        entrata, uscita = sys.stdin.fileno(), figlio.stdin.fileno()
        os.set_blocking(uscita, False)
        allinea = Allineamento(registro_ricevi)
        while figlio.poll() is None:
            pronto, _, _ = select.select([entrata], [], [], SILENZIO)
            if not pronto:
                break
            pezzo = os.read(entrata, 8192)
            if not pezzo:
                break
            if not scrivi_entro(uscita, allinea.passa(pezzo), SILENZIO):
                break
        return 0
    finally:
        # un secondo segnale qui dentro (spegni manda TERM al gruppo, poi il ponte lo manda a ssh) salterebbe
        # rimetti, e l'ingresso resterebbe il virtuale: la pulizia va fino in fondo
        for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT, signal.SIGUSR1):
            signal.signal(s, signal.SIG_IGN)
        if figlio and figlio.poll() is None:
            figlio.kill()
        rimetti(a, stato)
        file_remoto().unlink(missing_ok=True)


# ---- la barra tenuta, sull'altra macchina ----

RIPETE = 0.03       # uno spazio ogni 30 ms, la ripetizione del tasto di macOS
SENZA_NOTIZIE = 1.5  # secondi senza una riga dal ponte dopo i quali `barra` smette: rete caduta, rilascio perso
BATTITO = 5.0       # ogni quanto il ponte dice `v` a `barra`, anche a barra rilasciata: sono ancora qui
MUTA = 30.0         # secondi senza una riga dopo i quali `barra` finisce: il computer di là è sparito senza chiudere
TERMINALE = re.compile(r"t[0-9a-z]{1,31}")
DATI, CREDITO, CHIUDE, AUTOMATICO = 0, 1, 2, 6   # i tipi di frame di hc connect (src/hc.rs)


class Core:
    """Una connessione framed al core di questa macchina (`hc connect`), quanto basta per scrivere spazi.

    Gli spazi partono come input automatico: il core li passa al programma e la misura del terminale resta
    quella della finestra della persona. Un core senza input automatico li riceve come tasti, e allora la
    misura dell'aggancio è quella che il terminale ha già."""

    def __init__(self, argv: list):
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        self.buf, self.n = b"", 0
        self.p.stdin.write(b'{"jsonrpc":"2.0","id":0,"method":"hello","params":{"framed":true}}\n')
        fine = time.monotonic() + 10
        while b"\n" not in self.buf:
            self.arriva(fine)
        riga, self.buf = self.buf.split(b"\n", 1)
        if not (json.loads(riga.decode("utf-8", "replace")).get("result") or {}).get("framed"):
            raise OSError("il core non parla a frame")

    def fd(self) -> int:
        return self.p.stdout.fileno()

    def arriva(self, fine: float) -> None:
        pronto, _, _ = select.select([self.fd()], [], [], max(0.0, fine - time.monotonic()))
        b = os.read(self.fd(), 65536) if pronto else b""
        if not b:
            raise OSError("il core non risponde")
        self.buf += b

    def frame(self, canale: int, tipo: int, dati: bytes) -> None:
        self.p.stdin.write(struct.pack("<IBI", canale, tipo, len(dati)) + dati)

    def leggi(self) -> list:
        """I frame arrivati interi. Lo schermo del terminale si butta e si ridà il credito, così il core non si ferma."""
        fuori = []
        while len(self.buf) >= 9:
            canale, tipo, n = struct.unpack("<IBI", self.buf[:9])
            if len(self.buf) < 9 + n:
                break
            dati, self.buf = self.buf[9:9 + n], self.buf[9 + n:]
            if canale and tipo == DATI:
                self.frame(canale, CREDITO, struct.pack("<I", n))
            fuori.append((canale, tipo, dati))
        return fuori

    def chiedi(self, metodo: str, **parametri) -> dict:
        self.n += 1
        self.frame(0, DATI, json.dumps({"jsonrpc": "2.0", "id": self.n, "method": metodo, "params": parametri}).encode())
        fine = time.monotonic() + 5
        while True:
            for canale, _, dati in self.leggi():
                d = json.loads(dati.decode("utf-8", "replace")) if canale == 0 else {}
                if d.get("id") == self.n:
                    return d.get("result") or {}
            self.arriva(fine)

    def aggancia(self, terminale: str) -> tuple:
        """(canale, tipo di frame) per scrivere nel terminale. Se non si aggancia `barra` esce, e le ripetizioni
        tornano a passare da Volta."""
        t = self.chiedi("terminal.get", terminal=terminale)
        r = self.chiedi("terminal.attach", terminal=terminale, cols=t.get("cols") or 80, rows=t.get("rows") or 24,
                        history=0, display={}, resumed=True)
        if not isinstance(r.get("channel"), int):
            raise OSError("il terminale non si aggancia")
        self.frame(r["channel"], CREDITO, struct.pack("<I", 1 << 20))
        return r["channel"], AUTOMATICO if r.get("automatic_input") else DATI


def cmd_barra() -> int:
    """Legge da stdin `1 <terminale>` (la barra è tenuta, ripetuto) e `0` (rilasciata), e scrive gli spazi.

    Le righe possono arrivare a gruppi o in ritardo: contano solo il primo `1`, lo `0`, e che non passino
    SENZA_NOTIZIE secondi fra una e l'altra. Il ritmo degli spazi lo dà l'orologio di qui.

    `v` è il segno di vita del ponte (#8000, 29/12/2026): un portatile che esce dalla rete non chiude ssh, e `barra`
    restava accesa per ore su una connessione morta. Dopo il primo `v`, MUTA secondi senza righe la fanno finire. Un
    ponte di prima non lo manda, e per lui non cambia niente."""
    hc = finto("VOLTA_MIC_HC") or [shutil.which("hc") or os.path.expanduser("~/.local/bin/hc"), "connect"]
    core = None
    try:
        core = Core(hc)
        print(json.dumps({"esito": "attivo"}), flush=True)
        righe, attivo, canale, notizia, prossimo, vita = b"", None, None, 0.0, 0.0, None
        while True:
            ora = time.monotonic()
            attesa = max(0.0, min(prossimo - ora, 1.0)) if canale else None if vita is None else max(0.0, vita + MUTA - ora)
            pronti, _, _ = select.select([0, core.fd()], [], [], attesa)
            ora = time.monotonic()
            if vita is not None and 0 not in pronti and ora - vita >= MUTA:
                return 0
            if core.fd() in pronti:
                core.arriva(ora + 1)
                if any(c and canale and c == canale[0] and tipo == CHIUDE for c, tipo, _ in core.leggi()):
                    canale = None   # il programma è uscito: `attivo` resta, e non si riaggancia fino al rilascio
            if 0 in pronti:
                b = os.read(0, 4096)
                if not b:
                    return 0
                *intere, righe = (righe + b).split(b"\n")
                for riga in intere:
                    verbo, _, terminale = riga.decode("ascii", "replace").strip().partition(" ")
                    if verbo == "v" or vita is not None:
                        vita = ora
                    if verbo == "1" and TERMINALE.fullmatch(terminale):
                        notizia = ora
                        if attivo != terminale:
                            if canale:
                                core.frame(canale[0], CHIUDE, b"")
                            attivo, canale, prossimo = terminale, core.aggancia(terminale), ora
                    elif verbo == "0":
                        notizia = 0.0
            if attivo and ora - notizia >= SENZA_NOTIZIE:
                if canale:
                    core.frame(canale[0], CHIUDE, b"")
                attivo = canale = None
            if canale and ora >= prossimo:
                core.frame(canale[0], canale[1], b" ")
                prossimo = max(prossimo + RIPETE, ora)
    except (OSError, ValueError) as e:
        print(json.dumps({"esito": "errore", "motivo": str(e)[:160]}), flush=True)
        return 1
    finally:
        if core is not None:
            core.p.kill()


# ---- lato locale ----

def file_locale() -> Path:
    return cache() / "microfono-locale.json"


def file_rinnovo() -> Path:
    return cache() / "microfono-rinnovo"


def remoto(verbo: str) -> str:
    return ('for p in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do '
            'if [ -x "$p" ]; then exec "$p" "$HOME/.config/herdr-app/mods/arturo/volta_microfono.py" ' + verbo + '; fi; done; '
            'echo \'{"esito": "errore", "motivo": "manca python3"}\'')


SSH_WIN = r"C:\Windows\System32\OpenSSH\ssh.exe"   # quello con cui volta_sonda.py aggancia le sessioni


def argv_ssh(target: str, verbo: str) -> list:
    return [SSH_WIN if os.name == "nt" and os.path.exists(SSH_WIN) else "ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
            "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2", target, remoto(verbo)]


CHIAVE = "l'altra macchina non accetta la chiave ssh di questa"


def perche_caduto() -> str:
    try:
        return perche((cache() / "microfono.err").read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return "il ponte si è chiuso"


def perche(testo: str) -> str:
    """L'errore di ffmpeg o di ssh in una frase per la barra."""
    t = testo.lower()
    if "permission denied (publickey" in t or "host key verification failed" in t:
        return CHIAVE
    if "not authorized" in t or "permission" in t or "input/output error" in t or "failed to create av capture" in t:
        return "permesso microfono negato"
    if any(x in t for x in ("could not resolve", "connection refused", "timed out", "no route to host", "unreachable", "not responding",
                            "connection reset", "broken pipe", "closed by remote host")):
        return "l'altra macchina non risponde"
    righe = [x.strip() for x in testo.splitlines() if x.strip()]
    return righe[-1][:160] if righe else "il ponte si è chiuso"


def comando_cattura(ff: str, nome: str | None) -> list:
    """ffmpeg che cattura il microfono in PCM 16 kHz mono, a ritmo di tempo reale.

    avfoundation lascia buchi nei campioni: 6 s di microfono di un portatile davano 5,3 s di audio (15/11/2026).
    Il PCM grezzo non porta i tempi, quindi il flusso arriva all'altra macchina più lento del reale, e
    audiotoolbox là suona in BlackHole solo silenzio (-91 dB), senza errori. `aresample=async` riempie i
    buchi seguendo i tempi della cattura: 6 s tornano 192000 byte esatti."""
    return [ff, "-loglevel", "error", "-fflags", "nobuffer", "-probesize", "32", "-analyzeduration", "0",
            "-f", "avfoundation", "-i", ":" + (nome or "default"), "-af", "aresample=async=1000",
            "-ac", "1", "-ar", str(FREQUENZA), "-flush_packets", "1", "-f", "s16le", "-"]


def orologio() -> float:
    """L'orologio del ponte. Su Windows time.monotonic va a scatti di 15 ms, troppi per un pezzo ogni 20."""
    return time.perf_counter() if os.name == "nt" else time.monotonic()


PASSO = 0.02                                  # a barra rilasciata il ponte manda un pezzo di silenzio ogni 20 ms
ZERI = bytes(2 * FREQUENZA * 20 // 1000)      # 640 byte: 20 ms di silenzio in PCM 16 bit mono
CODA = 0.4          # secondi di cattura dopo il rilascio della barra: l'ultima parola arriva intera
SENZA_TASTO = 0.5   # secondi senza una ripetizione della barra dopo i quali la cattura chiude (rilascio perso)


def file_comando() -> Path:
    """Il socket da cui Volta dice al ponte quando la barra è tenuta: `1` a ogni ripetizione, `0` al rilascio."""
    return cache() / "microfono.sock"


def file_pronto() -> Path:
    """C'è mentre la cattura manda audio vero: Volta trattiene gli spazi ripetuti finché non compare."""
    return cache() / "microfono.pronto"


def file_ritmo() -> Path:
    """C'è mentre `barra` risponde dall'altra macchina: Volta non manda più le ripetizioni nella scheda."""
    return cache() / "microfono.ritmo"


def file_porta() -> Path:
    """Windows: porta UDP e chiave del ponte, `<porta> <chiave>`. C'è finché il ponte è vivo."""
    return cache() / "microfono.porta"


def apri_porta():
    """Windows: (socket UDP su 127.0.0.1, descrittore di microfono.porta, chiave), o None se non si apre.
    Il file è aperto con O_TEMPORARY: lo toglie Windows quando il ponte finisce, anche ucciso. Volta così non
    trattiene gli spazi per un ponte morto (come `listens` sul Mac)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        s.setblocking(False)
        chiave = secrets.token_hex(8)
        fd = os.open(str(file_porta()), os.O_CREAT | os.O_TRUNC | os.O_RDWR | os.O_BINARY | os.O_TEMPORARY, 0o600)
        os.write(fd, ("%d %s\n" % (s.getsockname()[1], chiave)).encode("ascii"))
        return s, fd, chiave
    except OSError as e:
        print("porta della barra non aperta (%s): %s" % (file_porta(), e), file=sys.stderr, flush=True)
        return None


def apri_comando():
    """Il socket datagram del comando col suo inode, o None se non si apre (lo dice il registro: la cattura allora non parte).
    Un socket rimasto da un ponte ucciso si toglie: `accendi` chiude il ponte di prima prima di lanciarne uno."""
    if not hasattr(socket, "AF_UNIX"):
        return None
    f = file_comando()
    try:
        f.unlink(missing_ok=True)
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        s.bind(str(f))
        s.setblocking(False)
        return s, os.stat(str(f)).st_ino
    except OSError as e:
        print("socket della barra non aperto (%s): %s" % (f, e), file=sys.stderr, flush=True)
        return None


class Cattura:
    """La cattura del microfono, aperta solo mentre la barra è tenuta in Volta.

    Il 27/11/2026 il ponte teneva aperta la cattura di continuo e la luce della webcam (Brio 300) restava
    accesa. Ora la cattura parte al primo `1` del socket e chiude CODA secondi dopo lo `0`, o SENZA_TASTO
    secondi dopo l'ultimo `1` (rilascio perso, fuoco passato altrove). Al primo byte crea microfono.pronto.
    I byte escono sempre in numero pari: il passaggio fra silenzio e cattura non sfasa i campioni da 16 bit."""

    def __init__(self, argv: list, err):
        self.argv, self.err = argv, err
        self.p = None
        self.socket = None      # Windows: da dove si legge la cattura
        self.resto = b""
        self.audio = False      # il primo byte della cattura è arrivato
        self.ultimo = 0.0       # l'ultimo `1`
        self.rilascio = None    # lo `0`, se è arrivato

    def tasto(self, msg: bytes, ora: float) -> None:
        if msg == b"1":
            self.ultimo, self.rilascio = ora, None
            if self.p is None:
                self.apri()
        elif msg == b"0" and self.p is not None and self.rilascio is None:
            self.rilascio = ora

    def apri(self) -> None:
        self.p = subprocess.Popen(self.argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=self.err)
        if os.name == "nt":
            self.socket = Lettura(self.p.stdout).qui
        else:
            os.set_blocking(self.p.stdout.fileno(), False)
        self.resto, self.audio = b"", False

    def fd(self):
        if self.p is None:
            return None
        return self.socket or self.p.stdout.fileno()

    def scaduta(self, ora: float) -> bool:
        if self.p is None:
            return False
        return (self.rilascio is not None and ora - self.rilascio >= CODA) or ora - self.ultimo >= SENZA_TASTO

    def morta(self) -> bool:
        """La cattura è finita da sola (permesso negato, microfono staccato): il ponte lo dice come errore."""
        return self.p is not None and self.p.poll() is not None

    def leggi(self) -> bytes:
        try:
            b = self.socket.recv(8192) if self.socket else os.read(self.p.stdout.fileno(), 8192)
        except (BlockingIOError, InterruptedError, ConnectionError):
            return b""
        if not b:
            return b""
        if not self.audio:
            self.audio = True
            try:
                file_pronto().touch()
            except OSError:
                pass
        b = self.resto + b
        n = len(b) // 2 * 2
        self.resto = b[n:]
        return b[:n]

    def chiudi(self) -> None:
        p, self.p = self.p, None
        if p is not None:
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(timeout=1)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            if self.socket:     # il tubo lo legge ancora il filo di Lettura: finisce da sé, il processo è chiuso
                self.socket.close()
                self.socket = None
            else:
                p.stdout.close()
        file_pronto().unlink(missing_ok=True)
        self.resto, self.audio, self.rilascio = b"", False, None


class Ritmo:
    """La barra tenuta passata a `barra` dell'altra macchina, su un ssh suo che vive quanto il ponte.

    Manda `1 <terminale>` da quando l'audio passa (o dopo ATTESA_AUDIO secondi, come il terminale quando
    aspetta microfono.pronto), lo ripete ogni OGNI secondi finché la barra è tenuta, e `0` al rilascio.
    Ogni BATTITO secondi manda `v`: senza, `barra` finisce da sola (#8000).
    Se ssh cade si riprova dopo RIPROVA secondi, e intanto microfono.ritmo non c'è."""

    ATTESA_AUDIO = 1.5
    OGNI = 0.1
    RIPROVA = 30.0

    def __init__(self, argv: list):
        self.argv = argv
        self.p = None
        self.lanciato = -self.RIPROVA
        self.terminale = None
        self.primo = self.ultimo = self.mandato = self.battuto = 0.0
        self.scrive = False     # di là gli spazi stanno uscendo

    def tasto(self, msg: bytes, ora: float) -> None:
        if msg.startswith(b"1 "):
            if self.terminale is None:
                self.primo = ora
            self.terminale, self.ultimo = msg[2:], ora
        elif msg in (b"0", b"1"):
            self.rilascia()

    def rilascia(self) -> None:
        self.terminale = None
        if self.scrive:
            self.manda(b"0\n")
        self.scrive = False

    def manda(self, riga: bytes) -> None:
        try:
            os.write(self.p.stdin.fileno(), riga)
        except (OSError, AttributeError):
            pass    # coda piena o ssh caduto: `giro` se ne accorge, e di là scade SENZA_NOTIZIE

    def giro(self, ora: float, audio: bool) -> None:
        if self.p is not None and self.p.poll() is not None:
            self.chiudi()
        if self.p is None and ora - self.lanciato >= self.RIPROVA:
            self.apri(ora)
        if self.p is not None and ora - self.battuto >= BATTITO:
            self.manda(b"v\n")
            self.battuto = ora
        if self.terminale is None:
            return
        if ora - self.ultimo >= SENZA_TASTO:
            self.rilascia()
        elif (audio or ora - self.primo >= self.ATTESA_AUDIO) and ora - self.mandato >= self.OGNI:
            self.manda(b"1 " + self.terminale + b"\n")
            self.mandato, self.scrive = ora, True

    def apri(self, ora: float) -> None:
        self.lanciato, self.battuto = ora, ora - BATTITO    # il primo `v` parte subito
        try:
            # niente stderr: microfono.err porta il motivo del ponte dell'audio, e questo ssh non lo decide
            p = self.p = subprocess.Popen(self.argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            return
        if os.name != "nt":     # su Windows il tubo resta bloccante: sono dieci righe corte al secondo, e ssh le legge
            os.set_blocking(p.stdin.fileno(), False)

        def ascolta():
            for riga in p.stdout:
                try:
                    pronto = json.loads(riga.decode("utf-8", "replace")).get("esito") == "attivo"
                except (ValueError, AttributeError):
                    continue
                if pronto and self.p is p:
                    file_ritmo().touch()
        threading.Thread(target=ascolta, daemon=True).start()

    def chiudi(self) -> None:
        p, self.p = self.p, None
        file_ritmo().unlink(missing_ok=True)
        self.scrive = False
        if p is not None:
            try:
                p.stdin.close()
            except OSError:
                pass
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()


TOCCATA = 60.0      # secondi: una macchina toccata da meno ha davanti la persona, e il suo ponte prende il posto


def ultimo_tocco() -> float | None:
    """L'ora dell'ultimo tasto o movimento del mouse su questa macchina, o None se non si sa."""
    finta = os.environ.get("VOLTA_MIC_TOCCO")
    try:
        if finta:
            return os.stat(finta).st_mtime
        import ctypes
        if os.name == "nt":
            class Ultimo(ctypes.Structure):
                _fields_ = [("misura", ctypes.c_uint), ("ora", ctypes.c_uint)]
            u = Ultimo(ctypes.sizeof(Ultimo), 0)
            if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(u)):
                return None
            fermo = ((ctypes.windll.kernel32.GetTickCount() - u.ora) & 0xFFFFFFFF) / 1000
        else:
            cg = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
            f = cg.CGEventSourceSecondsSinceLastEventType
            f.restype, f.argtypes = ctypes.c_double, [ctypes.c_int32, ctypes.c_uint32]
            fermo = f(1, 0xFFFFFFFF)    # lo stato dell'hardware, qualunque evento: non chiede permessi
        return time.time() - fermo
    except (OSError, AttributeError):
        return None


def senza_rinnovo() -> bool:
    """Il mod non rinnova più il ponte: Volta chiusa, mod fermo, macchina in stop."""
    try:
        return time.time() - file_rinnovo().stat().st_mtime > SCADENZA
    except OSError:
        return True


def messaggi(comando, chiave: bytes):
    """I messaggi arrivati da Volta, senza la chiave (su Windows); chi non la sa non viene ascoltato."""
    while True:
        try:
            msg = comando.recv(64).strip()
        except OSError:     # niente da leggere
            return
        if msg.startswith(chiave):
            yield msg[len(chiave):]


# secondi di pausa prima di ogni nuovo tentativo dopo una caduta: fitti all'inizio, che al risveglio il Wi-Fi arriva dopo
RIPRESE = (0.0, 1.0, 1.0, 1.0, 2.0, 4.0, 8.0, 15.0, 30.0)
SPIEGA = 5          # da questo tentativo fallito in poi la riga di Volta dice il motivo, non più solo "ricollego"
TREGUA = 1.0        # secondi fra due ssh, anche con la barra tenuta: niente raffica
FERMA = 10.0        # secondi senza un tocco dopo i quali il primo tocco vale come un ritorno della persona


def riprende(stato: dict, comando, chiave: bytes, fermo: dict, prove: int, motivo: str) -> bool:
    """ssh è caduto: aspetta il momento di rifarlo. True se si riparte prima della pausa, perché il computer si è
    svegliato, la persona è tornata a toccarlo o tiene la barra: i tentativi allora ricominciano da capo."""
    scrivi(file_locale(), dict(stato, stato="riprendo", **({"motivo": motivo} if prove >= SPIEGA else {})))
    pausa = RIPRESE[min(prove, len(RIPRESE)) - 1]
    da = giro = time.time()
    tocco = ultimo_tocco()
    barra = False
    while fermo["motivo"] is None:
        ora = time.time()
        if ora - giro > SILENZIO:   # l'orologio è saltato: il computer dormiva
            return True
        giro = ora
        if barra and ora - da >= TREGUA:
            return True
        if ora - da >= pausa:
            return False
        if senza_rinnovo():
            fermo["motivo"] = "spento"
            break
        attesa = min(0.25, pausa - (ora - da))
        if comando is None:
            time.sleep(attesa)
        else:
            select.select([comando], [], [], attesa)
            for msg in messaggi(comando, chiave):
                if msg == b"x":
                    fermo["motivo"] = "spento"
                elif msg[:1] == b"1":
                    barra = True
        nuovo = ultimo_tocco()
        if nuovo is not None and tocco is not None and nuovo - tocco > FERMA:
            return True
        tocco = nuovo
    return False


def riposa(stato: dict, comando, chiave: bytes, fermo: dict) -> None:
    """Il microfono di là è di un'altra macchina: niente ssh e niente cattura, finché la persona non torna a
    toccare questa, tiene la barra, o il ponte non va chiuso."""
    da = time.time()
    scrivi(file_locale(), dict(stato, stato="riposo", motivo="lo usa un'altra macchina"))
    while fermo["motivo"] is None:
        if senza_rinnovo():
            fermo["motivo"] = "spento"
            return
        if comando is None:
            time.sleep(0.5)
        else:
            select.select([comando], [], [], 0.5)
            for msg in messaggi(comando, chiave):
                if msg == b"x":
                    fermo["motivo"] = "spento"
                elif msg[:1] == b"1":
                    return
        tocco = ultimo_tocco()
        if tocco is not None and tocco > da:
            return


def cmd_ponte(target: str) -> int:
    """Il processo che tiene il ponte. Lo lancia `accendi`, staccato da Volta. Vive quanto la scheda guardata: se il
    microfono di là passa a un'altra macchina aspetta in `riposa`, se ssh cade in `riprende`, poi riparte."""
    stato = {"pid": os.getpid(), "target": target, "stato": "avvio", "da": time.time()}
    scrivi(file_locale(), stato)
    file_pronto().unlink(missing_ok=True)
    file_ritmo().unlink(missing_ok=True)
    cattura = finto("VOLTA_MIC_CATTURA")
    if not cattura and os.name == "nt":
        nome = sorgente(audio())
        stato["ingresso"] = nome or "predefinito"
        cattura = [sys.executable, str(Path(__file__).resolve()), "cattura"] + ([nome] if nome else [])
    if not cattura:
        ff = ffmpeg()
        if not ff:
            scrivi(file_locale(), dict(stato, stato="errore", motivo="manca ffmpeg"))
            return 5
        # l'ingresso si sceglie qui, una volta: se il coperchio si chiude `accendi` rifà il ponte (da_cambiare)
        nome = sorgente(audio())
        stato["ingresso"] = nome or "predefinito"
        cattura = comando_cattura(ff, nome)
    fermo = {"motivo": None}

    def ferma(*_):
        fermo["motivo"] = "spento"
    for s in ("SIGTERM", "SIGHUP", "SIGINT"):
        if hasattr(signal, s):      # SIGHUP su Windows non c'è: lì `spegni` lo dice dalla porta
            signal.signal(getattr(signal, s), ferma)
    comando = inode = porta = None
    chiave = b""
    if os.name == "nt":
        import ctypes
        ctypes.WinDLL("winmm").timeBeginPeriod(1)   # senza, le attese vanno a passi di 15 ms
        aperta = apri_porta()
        if aperta is None:
            scrivi(file_locale(), dict(stato, stato="errore", motivo="la porta della barra non si apre", fine=time.time()))
            return 6
        comando, porta, c = aperta
        chiave = c.encode("ascii") + b" "
        # `spegni` legge di qui dove bussare: microfono.porta è aperto in un modo che il Python non sa leggere
        stato.update(porta=comando.getsockname()[1], chiave=c)
        scrivi(file_locale(), stato)
    else:
        comando, inode = apri_comando() or (None, None)

    def toccata() -> bool:
        tocco = ultimo_tocco()
        return tocco is not None and time.time() - tocco < TOCCATA
    prendi, prove = toccata(), 0
    try:
        while True:
            fermo["attivo"] = None
            giro_ponte(target, stato, cattura, comando, chiave, fermo, prendi)
            if fermo["motivo"] == "scaduto":    # rinnovato mentre si chiudeva: al risveglio il mod arriva un attimo dopo
                fermo["motivo"] = "spento" if senza_rinnovo() else "rete"
            if fermo["motivo"] == "rete":
                motivo = perche_caduto()
                if motivo == CHIAVE:            # non passa da sola: resta un errore
                    fermo["motivo"] = motivo
                    break
                # un collegamento che ha retto ricomincia da capo; uno che cade di continuo no, o sarebbe una raffica
                if fermo["risveglio"] or (fermo["attivo"] and time.time() - fermo["attivo"] > FERMA):
                    prove = 0
                prove += 1
                fermo["motivo"] = None
                if riprende(stato, comando, chiave, fermo, prove, motivo):
                    prove = 1
                if fermo["motivo"] is not None:
                    break
                prendi = toccata()
                continue
            if fermo["motivo"] not in ("ceduto", OCCUPATO):
                break
            prove = 0
            fermo["motivo"] = None
            riposa(stato, comando, chiave, fermo)
            if fermo["motivo"] is not None:
                break
            prendi = True
            scrivi(file_locale(), stato)
    finally:
        if porta is not None:
            comando.close()
            os.close(porta)     # con lui sparisce microfono.porta
        elif comando is not None:
            comando.close()
            try:  # solo il suo: un ponte nuovo può averne già aperto un altro allo stesso posto
                if os.stat(str(file_comando())).st_ino == inode:
                    file_comando().unlink()
            except OSError:
                pass
    if fermo["motivo"] == "spento":
        file_locale().unlink(missing_ok=True)
        return 0
    motivo = perche_caduto() if fermo["motivo"] == "caduto" else fermo["motivo"]
    scrivi(file_locale(), dict(stato, stato="errore", motivo=motivo, fine=time.time()))
    return 1


def giro_ponte(target: str, stato: dict, cattura: list, comando, chiave: bytes, fermo: dict, prendi: bool) -> None:
    """Silenzio o cattura | ssh, finché `fermo["motivo"]` non dice perché basta.

    ssh resta acceso e riceve sempre audio: silenzio (ZERI ogni PASSO) a barra rilasciata, il microfono a barra
    tenuta. Così il ricevitore là non scade per SILENZIO, e il microfono qui è aperto solo quando serve.
    `rete` vuol dire ssh caduto (`cmd_ponte` lo rifà), `caduto` la cattura finita da sola, che resta un errore."""
    fermo["risveglio"] = False
    chi = ["prendi"] if prendi else []
    ssh = finto("VOLTA_MIC_SSH")
    ssh = ssh + chi if ssh else argv_ssh(target, " ".join(["ricevi"] + chi))
    with open(cache() / "microfono.err", "wb") as err:
        b = subprocess.Popen(ssh, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err)
        a = Cattura(cattura, err)
        # un banco che finge ssh finge anche questo, o ne fa a meno: mai un ssh vero da una prova
        ritmo = Ritmo(finto("VOLTA_MIC_SSH_BARRA") or (["false"] if finto("VOLTA_MIC_SSH") else argv_ssh(target, "barra")))
        scrittura = Scrittura(b.stdin) if os.name == "nt" else None
        verso = scrittura.qui if scrittura else b.stdin.fileno()
        if not scrittura:
            os.set_blocking(verso, False)

        def ascolta():  # la prima riga del ricevitore dice se il ponte è su o perché no
            for riga in b.stdout:
                try:
                    d = json.loads(riga.decode("utf-8", "replace"))
                except ValueError:
                    continue
                if d.get("esito") == "attivo":
                    fermo["attivo"] = time.time()
                    scrivi(file_locale(), dict(stato, stato="attivo"))
                elif d.get("esito") == "ceduto":
                    fermo["motivo"] = "ceduto"
                elif d.get("esito") == "errore":
                    fermo["motivo"] = d.get("motivo") or "errore sull'altra macchina"
        threading.Thread(target=ascolta, daemon=True).start()
        prossimo = controllo = orologio()
        muro = time.time()

        def caduto(motivo="rete"):
            time.sleep(0.3)  # lascia arrivare la riga del ricevitore: "manca BlackHole" vale più di "caduto"
            if fermo["motivo"] is None:
                fermo["motivo"] = motivo
        try:
            while fermo["motivo"] is None:
                # l'orologio del muro è saltato (il monotono nel sonno sta fermo): di là il ricevitore ha già chiuso
                # per SILENZIO, e ssh se ne accorgerebbe solo dopo altri secondi (#8019)
                prima, muro = muro, time.time()
                if muro - prima > SILENZIO:
                    fermo.update(motivo="rete", risveglio=True)
                    break
                if a.morta():
                    caduto("caduto")
                    break
                if b.poll() is not None:
                    caduto()
                    break
                ora = orologio()
                if ora >= controllo:
                    controllo = ora + 0.5
                    if senza_rinnovo():
                        fermo["motivo"] = "scaduto"
                        break
                letti = [x for x in (comando, a.fd()) if x is not None]
                attesa = 0.1 if a.audio else max(0.0, min(prossimo, controllo) - ora)
                pronti, _, _ = select.select(letti, [], [], attesa)
                ora = orologio()
                if comando is not None and comando in pronti:
                    for msg in messaggi(comando, chiave):
                        if msg == b"x":     # `spegni` su Windows, dove i segnali non ci sono
                            fermo["motivo"] = "spento"
                        a.tasto(msg[:1], ora)
                        ritmo.tasto(msg, ora)
                if a.p is not None and a.fd() in pronti:
                    pezzo = a.leggi()
                    if pezzo and not scrivi_entro(verso, pezzo, 10):
                        caduto()
                        break
                ritmo.giro(ora, a.audio)
                if a.scaduta(ora):
                    a.chiudi()
                    prossimo = ora
                if not a.audio and ora >= prossimo:
                    if not scrivi_entro(verso, ZERI, 10):
                        caduto()
                        break
                    # dopo un'attesa lunga non si recupera di corsa: il ricevitore vuole un ritmo di tempo reale
                    prossimo = max(prossimo + PASSO, ora - PASSO)
        finally:
            a.chiudi()
            ritmo.chiudi()
            if fermo["motivo"] == "rete" and b.poll() is None:
                b.terminate()       # di là non c'è più nessuno da salutare: la chiusura gentile costa 3 s
            try:
                scrittura.chiudi() if scrittura else b.stdin.close()
            except OSError:
                pass
            try:  # col flusso chiuso il ricevitore esce da solo e rimette l'ingresso: TERM solo se non lo fa
                b.wait(timeout=3)
            except subprocess.TimeoutExpired:
                pass
            if b.poll() is None:
                b.terminate()
            try:
                b.wait(timeout=5)
            except subprocess.TimeoutExpired:
                b.kill()


VIVI = ("avvio", "attivo", "riposo", "riprendo")    # gli stati di un ponte col processo vivo


def stato_locale() -> dict:
    d = leggi(file_locale())
    if not d:
        return {"stato": "spento"}
    if d.get("stato") in VIVI and not nostro(d.get("pid"), "ponte"):
        return {"stato": "errore", "target": d.get("target"), "motivo": "il ponte si è chiuso"}
    return {k: d.get(k) for k in ("stato", "target", "motivo") if d.get(k) is not None}


def gruppo_vivo(pid: int) -> bool:
    try:
        os.killpg(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def ferma_windows(d: dict) -> None:
    """Su Windows il ponte si chiude da sé quando glielo dice la sua porta, e così rimette in ordine l'altra macchina.
    Se non risponde si chiude il processo: cattura e ssh finiscono da soli, col tubo rotto. Un ponte morto male non
    ha più microfono.porta, e il suo pid non si tocca: può essere già di un altro programma."""
    pid = d.get("pid")
    if d.get("stato") not in VIVI or not nostro(pid, "ponte"):
        return
    fine = time.time() + 8
    while time.time() < fine and vivo(pid):
        d = leggi(file_locale()) or d       # un ponte appena nato scrive la porta dopo un attimo
        if d.get("pid") == pid and d.get("porta"):
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.sendto(("%s x" % d.get("chiave")).encode("ascii"), ("127.0.0.1", int(d["porta"])))
        time.sleep(0.2)
    if vivo(pid) and file_porta().exists():
        try:
            os.kill(pid, signal.SIGTERM)    # su Windows è TerminateProcess
        except OSError:
            pass


def ferma_locale() -> None:
    """Chiude il ponte e tutto il suo gruppo. Il ponte nasce capo di un gruppo suo (`accendi`,
    start_new_session): se muore male (kill -9) cattura e ssh restano, il microfono resta aperto e
    l'altra macchina resta sul virtuale. Il gruppo si tocca solo se il capo è ancora il ponte, o se
    il capo non c'è più: finché il gruppo ha un processo quel numero non passa a nessun altro."""
    d = leggi(file_locale())
    pid = d.get("pid")
    if os.name == "nt":
        ferma_windows(d)
    elif d.get("stato") in VIVI and isinstance(pid, int) and pid > 1:
        suo = nostro(pid, "ponte") or (not vivo(pid) and gruppo_vivo(pid))
        if suo and pid != os.getpgrp():
            for segnale, giri in ((signal.SIGTERM, 40), (signal.SIGKILL, 10)):
                try:
                    os.killpg(pid, segnale)
                except OSError:
                    break
                for _ in range(giri):
                    if not gruppo_vivo(pid):
                        break
                    time.sleep(0.1)
                if not gruppo_vivo(pid):
                    break
    file_locale().unlink(missing_ok=True)


def da_cambiare(d: dict) -> bool:
    """True se il ponte attivo cattura un ingresso diverso da quello giusto adesso: il coperchio si è
    chiuso, la webcam è arrivata, la cuffia Bluetooth è diventata il predefinito. Il ponte sceglie
    l'ingresso solo all'avvio, quindi va rifatto."""
    if d.get("stato") != "attivo" or "ingresso" not in d or finto("VOLTA_MIC_CATTURA"):
        return False
    return d.get("ingresso") != (sorgente(audio()) or "predefinito")


def lancia_ponte(argv: list, registro):
    """Il ponte staccato da chi l'ha chiesto. Su Windows fuori dal suo job, se il job lo permette, e con una console
    nascosta che passa ai figli: senza, python e ssh aprirebbero una finestra (come `stacca` di volta_sposta.py)."""
    altro = dict(stdin=subprocess.DEVNULL, stdout=registro, stderr=registro)
    if os.name != "nt":
        return subprocess.Popen(argv, start_new_session=True, **altro)
    try:
        return subprocess.Popen(argv, creationflags=0x01000000 | 0x08000000 | 0x00000200, **altro)
    except OSError:
        return subprocess.Popen(argv, creationflags=0x08000000 | 0x00000200, **altro)


def cmd_accendi(argv: list) -> int:
    if len(argv) != 1 or argv[0].startswith("-"):
        print("uso: volta_microfono.py accendi <target ssh>")
        return 2
    target = argv[0]
    # la cattura c'è per macOS e Windows: altrove il ponte non parte (i banchi passano una cattura finta)
    if sys.platform != "darwin" and os.name != "nt" and not finto("VOLTA_MIC_CATTURA"):
        print(json.dumps({"stato": "errore", "target": target, "motivo": "su questa macchina il ponte del microfono non c'è ancora"}))
        return 0
    cache().mkdir(parents=True, exist_ok=True)
    file_rinnovo().write_text(str(time.time()), encoding="utf-8")
    d = leggi(file_locale())
    stesso = d.get("target") == target
    if stesso and d.get("stato") in VIVI and nostro(d.get("pid"), "ponte") and not da_cambiare(d):
        print(json.dumps(stato_locale(), ensure_ascii=True))
        return 0
    # dopo un errore sullo stesso target si riprova solo dopo mezzo minuto: niente raffica di ssh. Qui arrivano solo gli
    # errori che non passano da soli (manca BlackHole, chiave ssh, permesso): una caduta di rete la rifà il ponte (#8019)
    if stesso and d.get("stato") == "errore" and time.time() - float(d.get("fine") or 0) < 30:
        print(json.dumps(stato_locale(), ensure_ascii=True))
        return 0
    ferma_locale()
    ruota(cache() / "microfono.log")
    registro = open(cache() / "microfono.log", "ab")
    p = lancia_ponte([sys.executable, str(Path(__file__).resolve()), "ponte", target], registro)
    # Il ponte scrive il suo stato da sé. Qui si scrive solo se il file non c'è ancora (#5618): sotto carico questa
    # riga arrivava dopo il ponte, "avvio" copriva "attivo" e Volta diceva "collego…" fino al ponte dopo.
    try:
        with open(file_locale(), "x", encoding="utf-8") as f:
            json.dump({"pid": p.pid, "target": target, "stato": "avvio", "da": time.time()}, f)
    except FileExistsError:
        pass
    print(json.dumps({"stato": "avvio", "target": target}))
    return 0


def cmd_spegni() -> int:
    ferma_locale()
    print(json.dumps({"stato": "spento"}))
    return 0


def cmd_stato() -> int:
    d = {"locale": stato_locale()}
    a = audio()
    if a is not None:
        r = leggi(file_remoto())
        d["remoto"] = {"virtuale": bool(virtuale(a)), "ingresso": a.predefinito(), "ponte": nostro(r.get("pid"), "ricevi"),
                       "prima": r.get("prima")}
    print(json.dumps(d, ensure_ascii=True))
    return 0


# Le risposte JSON per Volta escono in ASCII, come in volta_sonda.py (#5536, 12/12/2026): su Windows lo
# stdout verso una pipe è cp1252, un "→" faceva cadere print e un'accentata arrivava storta.
def main(argv: list) -> int:
    if argv[:1] == ["--prova"]:
        return 0
    if argv[:1] == ["accendi"]:
        return cmd_accendi(argv[1:])
    if argv[:1] == ["ponte"] and len(argv) == 2:
        return cmd_ponte(argv[1])
    if argv[:1] == ["cattura"] and len(argv) <= 2:
        return cmd_cattura(argv[1:])
    if argv[:1] == ["spegni"]:
        return cmd_spegni()
    if argv[:1] == ["ricevi"]:
        return cmd_ricevi(argv[1:] == ["prendi"])
    if argv[:1] == ["barra"]:
        return cmd_barra()
    if argv[:1] == ["ripara"]:
        return cmd_ripara()
    if argv[:1] == ["stato"]:
        return cmd_stato()
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    # --entro di Volta (TETTI di tetti.js): qui i figli hanno tetti propri sotto quello del comando
    # (microfono, 30 s), e il ponte è staccato apposta. Basta toglierlo, senza volta_sonda.py: il ricevitore
    # gira anche sull'altra macchina via ssh.
    argv = sys.argv[1:]
    sys.exit(main(argv[2:] if argv[:1] == ["--entro"] else argv))
