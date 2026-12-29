#!/usr/bin/env python3
"""Banco di volta_microfono: quale ingresso cattura il ponte, e i tempi della barra tenuta. Esce 0 se è tutto verde.

  python3 volta/test-volta-microfono.py
  python3 volta/test-volta-microfono.py --avvelena   # rompe i tempi uno alla volta: ogni veleno deve dare il suo rosso

I tempi (ritmo, code, scadenze) si provano con un orologio finto, dentro questo processo: un Mac carico non li
cambia (#7898). I processi veri provano solo ciò che succede e in che ordine, mai entro quanto.
"""
import importlib.util
import json
import os
import signal
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import dichiara  # noqa: E402

QUI = Path(__file__).resolve().parent.parent
SCRIPT_MIC = os.environ.get("VOLTA_MIC_SCRIPT") or str(QUI / "arturo/mods/arturo/volta_microfono.py")
spec = importlib.util.spec_from_file_location("volta_microfono", SCRIPT_MIC)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

# veleno: (nome, testo di prima, testo rotto, pezzo del rosso atteso)
VELENI = [
    ("gli spazi seguono le righe, non l'orologio", "                prossimo = max(prossimo + RIPETE, ora)\n    except",
     "                prossimo = ora + 0.4\n    except", "gli spazi escono ogni 30 ms"),
    ("gli spazi persi si recuperano di corsa", "prossimo = max(prossimo + RIPETE, ora)", "prossimo = prossimo + RIPETE",
     "un ritardo non fa partire una raffica"),
    ("lo zero non ferma gli spazi", '                    elif verbo == "0":\n                        notizia = 0.0\n', "",
     "allo zero gli spazi smettono"),
    ("senza notizie gli spazi continuano", "SENZA_NOTIZIE = 1.5", "SENZA_NOTIZIE = 9.5", "senza notizie gli spazi smettono"),
    ("il silenzio perso si recupera di corsa", "prossimo = max(prossimo + PASSO, ora - PASSO)", "prossimo = prossimo + PASSO",
     "a riposo solo zeri"),
    ("il silenzio va a metà ritmo", "PASSO = 0.02 ", "PASSO = 0.04 ", "a riposo solo zeri"),
    ("la cattura chiude subito, senza coda", "CODA = 0.4 ", "CODA = 0.0 ", "la cattura chiude dopo la coda"),
    ("il rilascio perso tiene la cattura aperta", "SENZA_TASTO = 0.5 ", "SENZA_TASTO = 5.0 ", "rilascio perso"),
    ("gli spazi partono prima dell'audio", "elif (audio or ora - self.primo >= self.ATTESA_AUDIO) and", "elif", "solo quando l'audio passa"),
    ("con l'audio lento gli spazi non partono", "ATTESA_AUDIO = 1.5", "ATTESA_AUDIO = 50.0", "audio lento"),
    ("il risveglio non si riconosce", "if muro - prima > SILENZIO:", "if False:", "dopo il sonno il ponte si rifà"),
    ("i tentativi si diradano subito", "RIPRESE = (0.0, 1.0, 1.0, 1.0, 2.0,", "RIPRESE = (0.0, 30.0, 1.0, 1.0, 2.0,", "la rete torna 3 s dopo il risveglio"),
    ("i tentativi non si diradano", "4.0, 8.0, 15.0, 30.0)", "1.0)", "rete giù a lungo"),
    ("scrivere di continuo fa una raffica", "nuovo - tocco > FERMA:", "nuovo - tocco > 0:", "chi scrive senza sosta"),
    ("il primo tocco non conta", "nuovo - tocco > FERMA:", "False:", "al primo tocco dopo una pausa"),
    ("la barra non accorcia l'attesa", "                    barra = True\n", "                    pass\n", "la barra tenuta rifà il ponte"),
    ("la barra tenuta fa una raffica", "TREGUA = 1.0 ", "TREGUA = 0.0 ", "con la barra tenuta un tentativo al secondo"),
    ("un collegamento che cade di continuo riparte da capo", 'time.time() - fermo["attivo"] > FERMA', "True", "un ssh che cade di continuo"),
    ("barra non finisce mai", "MUTA = 30.0 ", "MUTA = 3000.0 ", "senza segni di vita barra finisce"),
    ("barra conta solo il primo segno di vita", 'if verbo == "v" or vita is not None:', 'if verbo == "v" and vita is None:', "coi segni di vita barra resta"),
    ("barra finisce anche con un ponte di prima", "prossimo, vita = b\"\", None, None, 0.0, 0.0, None", "prossimo, vita = b\"\", None, None, 0.0, 0.0, time.monotonic()",
     "un ponte di prima"),
    ("il ponte non dà segni di vita", 'self.manda(b"v\\n")', "pass", "il ponte dà un segno di vita"),
    ("al rilascio il ponte non dice zero", 'self.manda(b"0\\n")', "pass", "al rilascio il ponte dice zero"),
]
if sys.argv[1:] == ["--avvelena"]:
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    if os.name == "nt":
        dichiara("microfono, veleni", "i tempi della barra si provano solo sul Mac")
        sys.exit(0)
    sano = Path(SCRIPT_MIC).read_text(encoding="utf-8")

    def avvelena(veleno: tuple) -> tuple:
        nome, prima, dopo, atteso = veleno
        if sano.count(prima) != 1:
            return nome, "SENZA TESTO (%d volte)" % sano.count(prima)
        with tempfile.TemporaryDirectory(dir="/tmp") as d:
            copia = Path(d) / "volta_microfono.py"
            copia.write_text(sano.replace(prima, dopo), encoding="utf-8")
            r = subprocess.run([sys.executable, __file__, "--orologio"], capture_output=True, text=True, timeout=60,
                               env=dict(os.environ, VOLTA_MIC_SCRIPT=str(copia)))
        preso = r.returncode == 1 and any(x.startswith("ROSSO") and atteso in x for x in r.stdout.splitlines())
        return nome, "" if preso else "NON ATTACCA: %s" % (r.stdout + r.stderr)[-300:]
    with ThreadPoolExecutor(4) as e:
        esiti = list(e.map(avvelena, VELENI))
    for nome, male in esiti:
        print("veleno %s: %s" % (nome, male or "preso"))
    sys.exit(1 if any(male for _, male in esiti) else 0)

BOSE = {"uid": "bose", "nome": "Bose Revolve+ II SoundLink", "trasporto": "blue"}
AIR = {"uid": "air", "nome": "Microfono MacBook Air", "trasporto": "bltn"}
USB = {"uid": "usb", "nome": "FHD Camera Microphone", "trasporto": "usb "}
BUCO = {"uid": "bh", "nome": "BlackHole 2ch", "trasporto": "virt"}
IPHONE = {"uid": "ip", "nome": "Microfono di iPhone", "trasporto": "ccwd"}

CASI = [
    ("predefinito Bluetooth: prende l'integrato", "bose", [IPHONE, BOSE, USB, AIR, BUCO], "Microfono MacBook Air"),
    ("predefinito Bluetooth senza integrato: prende lo USB", "bose", [BOSE, BUCO, USB], "FHD Camera Microphone"),
    ("predefinito Bluetooth LE", "bose", [dict(BOSE, trasporto="blea"), AIR], "Microfono MacBook Air"),
    ("predefinito Bluetooth e nessun altro vero: resta il predefinito", "bose", [BOSE, BUCO, IPHONE], None),
    ("predefinito integrato: non si tocca", "air", [BOSE, AIR], None),
    ("predefinito USB: non si tocca", "usb", [BOSE, AIR, USB], None),
    ("ingressi senza trasporto (file vecchio): non si tocca", "bose", [{"uid": "bose", "nome": "Bose"}, AIR], None),
    # coperchio chiuso: l'integrato registra silenzio (16/11/2026, MacBook con monitor e Brio 300)
    ("coperchio chiuso, predefinito integrato: prende lo USB", "air", [AIR, IPHONE, USB, BUCO], "FHD Camera Microphone", True),
    ("coperchio chiuso, predefinito Bluetooth: lo USB, non l'integrato", "bose", [BOSE, AIR, USB], "FHD Camera Microphone", True),
    ("coperchio chiuso senza USB: resta il predefinito", "air", [AIR, BUCO, IPHONE], None, True),
    ("coperchio chiuso, predefinito USB: non si tocca", "usb", [AIR, USB], None, True),
    ("coperchio aperto, predefinito integrato: non si tocca", "air", [AIR, USB], None, False),
]

rossi = 0
with tempfile.TemporaryDirectory() as d:
    for nome, pre, ingressi, atteso, *chiuso in CASI:
        f = Path(d) / "audio.json"
        f.write_text(json.dumps({"predefinito": pre, "ingressi": ingressi, "coperchio_chiuso": bool(chiuso and chiuso[0])}),
                     encoding="utf-8")
        avuto = m.sorgente(m.AudioFinto(str(f)))
        if avuto != atteso:
            rossi += 1
            print("ROSSO %s: atteso %r, avuto %r" % (nome, atteso, avuto))
if m.sorgente(None) is not None:
    rossi += 1
    print("ROSSO senza audio leggibile: atteso None")
# la cattura riempie i buchi di avfoundation: senza, l'altra macchina suona silenzio (15/11/2026)
for nome in (None, "Microfono MacBook Air"):
    argv = m.comando_cattura("ffmpeg", nome)
    af = argv[argv.index("-af") + 1] if "-af" in argv else ""
    if "aresample=async" not in af:
        rossi += 1
        print("ROSSO cattura %r: manca aresample=async, avuto %r" % (nome, argv))
    if argv[argv.index("-i") + 1] != ":" + (nome or "default"):
        rossi += 1
        print("ROSSO cattura %r: ingresso sbagliato" % nome)
# un ponte acceso sceglie l'ingresso solo all'avvio: se il coperchio si chiude, accendi lo rifà
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "audio.json"
    os.environ["VOLTA_MIC_AUDIO"] = str(f)
    PONTI = [
        ("ponte su predefinito, coperchio chiuso: da rifare", {"stato": "attivo", "ingresso": "predefinito"}, True, True),
        ("ponte sulla webcam, coperchio chiuso: resta", {"stato": "attivo", "ingresso": "FHD Camera Microphone"}, True, False),
        ("ponte su predefinito, coperchio aperto: resta", {"stato": "attivo", "ingresso": "predefinito"}, False, False),
        ("ponte in avvio: non si tocca", {"stato": "avvio"}, True, False),
    ]
    for nome, stato, chiuso, atteso in PONTI:
        f.write_text(json.dumps({"predefinito": "air", "ingressi": [AIR, USB], "coperchio_chiuso": chiuso}), encoding="utf-8")
        avuto = m.da_cambiare(stato)
        if avuto != atteso:
            rossi += 1
            print("ROSSO %s: atteso %r, avuto %r" % (nome, atteso, avuto))
# il ricevitore riallinea un flusso arrivato sfasato di un byte (16/11/2026: rumore a -15 dB, "No audio detected")
import array
import math
import random
import subprocess
import time


def stanza(secondi: float, ampiezza: int = 40, seme: int = 1) -> bytes:
    """Un microfono vero in una stanza: un tono basso e un po' di rumore, PCM 16 bit mono a 16 kHz."""
    r = random.Random(seme)
    n = int(secondi * m.FREQUENZA)
    a = array.array("h", (max(-32768, min(32767, int(ampiezza * math.sin(i / 9.0)) + r.randint(-ampiezza // 4, ampiezza // 4)))
                          for i in range(n)))
    return a.tobytes()


def a_pezzi(b: bytes, seme: int = 2):
    r = random.Random(seme)
    i = 0
    while i < len(b):
        n = r.choice([1, 7, 333, 4097, 8192])
        yield b[i:i + n]
        i += n


def coda(b: bytes) -> float:
    """Il livello dell'ultimo secondo, letto al passo del flusso che ffmpeg riceve: dall'inizio, non dalla fine."""
    b = b[:len(b) // 2 * 2]
    return m.Allineamento.livello(b[-32000:])


def attraverso(b: bytes) -> tuple:
    al = m.Allineamento()
    return b"".join(al.passa(x) for x in a_pezzi(b)), al.tolti


voce = stanza(4, ampiezza=12000)
quieto = stanza(4)
ALLINEA = [
    ("flusso giusto: passa identico", quieto, quieto, 0),
    ("voce forte giusta: passa identica", voce, voce, 0),
    ("silenzio digitale: passa identico", bytes(64000), bytes(64000), 0),
    ("flusso sfasato di un byte: tolto un byte", b"\x07" + quieto, None, 1),
    # un tono forte e continuo ha la stessa energia letto nei due modi: la correzione aspetta la prima pausa
    ("voce forte sfasata, poi una pausa: tolto un byte", b"\x07" + voce[:32000] + quieto, None, 1),
    ("voce forte e pause, giusta: passa identica", voce[:32000] + quieto + voce[:32000], voce[:32000] + quieto + voce[:32000], 0),
]
for nome, entra, atteso, tolti in ALLINEA:
    uscito, t = attraverso(entra)
    ok = t == tolti and (uscito == atteso if atteso is not None else coda(uscito) < coda(entra) - 15)
    if not ok:
        rossi += 1
        print("ROSSO %s: tolti %d (attesi %d), livello coda %.1f dB" % (nome, t, tolti, coda(uscito)))

def banco_windows() -> list:
    """#7996: il ponte vero su Windows, con cattura e ssh finti: la porta con la chiave, il microfono aperto solo a
    barra tenuta, `spegni` che lo chiude, e nessun file rimasto quando il ponte muore ucciso."""
    import socket
    import subprocess
    import time
    esiti = []
    FINTA = ("import os, sys, time\nopen(sys.argv[1], 'a').write('%d\\n' % os.getpid())\ntime.sleep(0.2)\n"
             "while True:\n    os.write(1, b'\\x11\\x22' * 160); time.sleep(0.01)")
    # l'altra macchina finta: risponde attivo e scrive in un file ciò che arriva
    LA = ("import os, sys\nprint('{\"esito\": \"attivo\"}', flush=True)\nf = open(sys.argv[1], 'ab', buffering=0)\n"
          "while True:\n    b = os.read(0, 8192)\n    if not b: break\n    f.write(b)")

    def aspetta(cosa, secondi=20):
        fine = time.monotonic() + secondi
        while time.monotonic() < fine:
            if cosa():
                return True
            time.sleep(0.03)
        return False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        d = Path(d)
        cache, avvii, voce, spazi = d / "c", d / "avvii", d / "voce.pcm", d / "spazi"
        cache.mkdir()
        env = dict(os.environ, VOLTA_CACHE=str(cache), VOLTA_MIC_CATTURA=json.dumps([sys.executable, "-c", FINTA, str(avvii)]),
                   VOLTA_MIC_SSH=json.dumps([sys.executable, "-c", LA, str(voce)]),
                   VOLTA_MIC_SSH_BARRA=json.dumps([sys.executable, "-c", LA, str(spazi)]))
        porta, pronto, ritmo = cache / "microfono.porta", cache / "microfono.pronto", cache / "microfono.ritmo"
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        def comando(*argv):
            r = subprocess.run([sys.executable, SCRIPT_MIC, *argv], capture_output=True, text=True, env=env, timeout=40)
            try:
                return json.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                return {"rotto": (r.stdout + r.stderr)[-400:]}

        def stato():
            return comando("stato").get("locale", {}).get("stato")

        def ponte():
            return m.leggi(cache / "microfono-locale.json")

        def manda(msg, chiave=None):
            p = ponte()
            s.sendto(("%s %s" % (chiave or p.get("chiave"), msg)).encode(), ("127.0.0.1", p["porta"]))

        def tieni(basta, chiave=None, secondi=20):
            return aspetta(lambda: (manda("1 t21", chiave), basta())[1], secondi)

        def pids():
            return [int(x) for x in avvii.read_text().split()] if avvii.exists() else []

        def ferme():
            return not pronto.exists() and not any(m.vivo(x) for x in pids())
        try:
            esiti.append(("accendi risponde avvio", comando("accendi", "finto").get("stato") == "avvio"))
            esiti.append(("il ponte apre la porta e arriva ad attivo", aspetta(porta.exists) and aspetta(lambda: stato() == "attivo")))
            pid = ponte().get("pid")
            esiti.append(("un secondo accendi rinnova lo stesso ponte", comando("accendi", "finto").get("stato") == "attivo" and ponte().get("pid") == pid))
            esiti.append(("il ponte lancia barra e crea microfono.ritmo", aspetta(ritmo.exists)))
            esiti.append(("a riposo di là arrivano solo zeri e il microfono è chiuso",
                          aspetta(lambda: voce.exists() and voce.stat().st_size >= 6400) and not voce.read_bytes().strip(b"\0") and not pids()))
            esiti.append(("senza la chiave il microfono non si apre", not tieni(lambda: bool(pids()), "0" * 16, 1.5)))
            esiti.append(("barra tenuta: la cattura parte e la voce arriva",
                          tieni(lambda: pronto.exists() and b"\x11\x22" in voce.read_bytes())))
            esiti.append(("barra tenuta: di là si scrivono gli spazi", tieni(lambda: spazi.exists() and b"1 t21\n" in spazi.read_bytes())))
            manda("0")
            esiti.append(("rilascio: il microfono si chiude, e di là arriva lo zero", aspetta(ferme) and aspetta(lambda: b"\n0\n" in spazi.read_bytes())))
            prima = len(pids())
            esiti.append(("la barra tenuta di nuovo riapre il microfono", tieni(lambda: len(pids()) > prima and pronto.exists())))
            esiti.append(("rilascio perso: il microfono si chiude da solo", aspetta(ferme)))
            tutto = voce.read_bytes()
            esiti.append(("la voce arriva a campioni interi", all(i % 2 == 0 for i, c in enumerate(tutto) if c == 0x11)))
            esiti.append(("spegni chiude il ponte e toglie la porta", comando("spegni").get("stato") == "spento" and not m.vivo(pid) and not porta.exists()))
            # ucciso senza poter ripulire: la porta sparisce lo stesso, e la cattura finisce col tubo rotto
            comando("accendi", "finto")
            aspetta(lambda: ponte().get("stato") == "attivo" and "porta" in ponte())
            prima = len(pids())
            tieni(lambda: len(pids()) > prima and pronto.exists())
            os.kill(ponte()["pid"], 9)
            esiti.append(("ponte ucciso: la porta sparisce e il microfono si chiude",
                          aspetta(lambda: not porta.exists() and not any(m.vivo(x) for x in pids()))))
            esiti.append(("ponte ucciso: lo stato lo dice", stato() == "errore"))
        except (OSError, ValueError, KeyError) as e:
            esiti.append(("il giro si è rotto: %r" % e, False))
        finally:
            comando("spegni")
            s.close()
    # la cattura vera, se questa macchina ha un microfono: su un computer di GitHub non c'è
    a = m.AudioWindows()
    if a.ingressi():
        n = []
        motivo = a.cattura(None, lambda b: (n.append(len(b)), sum(n) < 16000)[1])
        esiti.append(("mezzo secondo di microfono vero: %r" % motivo, motivo == "" and sum(n) >= 16000))
    return esiti


if os.name == "nt":  # il lato che riceve vuole BlackHole, fcntl e i segnali: gira solo sul Mac
    dichiara("microfono, una parte", "`ricevi`, `barra` e l'orologio finto girano solo sul Mac: qui si provano ingressi, allineamento e il ponte di Windows")
    WIN = banco_windows()
    for nome, ok in WIN:
        if not ok:
            rossi += 1
            print("ROSSO Windows, %s" % nome)
    print("%d casi, %d rossi" % (len(CASI) + 3 + len(PONTI) + len(ALLINEA) + len(WIN), rossi))
    sys.exit(1 if rossi else 0)

# I tempi della barra tenuta con un orologio finto (#7898, 26/12/2026). `barra` e `ponte` girano qui dentro: il
# tempo passa solo quando aspettano in select, quindi un Mac carico non cambia l'esito. `ritardo` finge il Mac
# carico: un risveglio su cinque arriva tardi di tanto, con la lista dei pronti di prima, come dopo una pausa vera.
import contextlib
import io
import types
INIZIO = 1000.0


class Mondo:
    """L'orologio, select e i descrittori finti di un giro. `arrivi`: [(secondi dall'inizio, byte)] in ordine."""
    COMANDO, AUDIO, VERSO, BARRA, CORE = 0, 50, 51, 52, 53

    def __init__(self, arrivi: list, dura: float, ritardo: float = 0.0, audio_dopo: float = 0.2):
        self.ora, self.giri, self.ritardo, self.audio_dopo = INIZIO, 0, ritardo, audio_dopo
        self.arrivi, self.fine, self.ferma = [(INIZIO + t, b) for t, b in arrivi], INIZIO + dura, None
        self.dato = None        # quando la cattura ha il prossimo pezzo, None se è chiusa
        self.usciti = []        # (secondi dall'inizio, chi, dati)
        self.muro = time.time()
        self.giu, self.sonni, self.tocchi, self.dura_ssh = [], [], None, None

    def senza_rete(self) -> bool:
        return any(da <= self.ora - INIZIO < a for da, a in self.giu)

    def tocco(self) -> float:
        """L'ora di muro dell'ultimo tocco: `tocchi` in secondi dall'inizio."""
        return self.muro + max([t for t in self.tocchi if t <= self.ora - INIZIO] or [-3600])

    def segna(self, chi: str, dati=b"") -> None:
        self.usciti.append((self.ora - INIZIO, chi, dati))

    def di(self, chi: str) -> list:
        return [(t, d) for t, c, d in self.usciti if c == chi]

    # time
    def monotonic(self) -> float:
        return self.ora

    def time(self) -> float:
        return self.muro + self.ora - INIZIO

    def sleep(self, s: float) -> None:
        self.ora += s

    # select
    def select(self, letti, scritti, _, attesa=None) -> tuple:
        if scritti:
            return [], scritti, []
        self.giri += 1
        assert self.giri < 200000, "il giro non finisce"
        prossimi = [self.fine] + [a[0] for a in self.arrivi[:1]] + ([self.dato] if self.dato and self.AUDIO in letti else [])
        self.ora = max(self.ora, min(prossimi + ([self.ora + attesa] if attesa is not None else [])))
        pronti = [x for x in letti if (x == self.AUDIO and self.dato and self.dato <= self.ora)
                  or (x in (self.COMANDO, self) and (self.ora >= self.fine or (self.arrivi and self.arrivi[0][0] <= self.ora)))]
        if self.giri % 5 == 0:
            self.ora += self.ritardo
        # il sonno del computer: il muro salta, l'orologio monotono no
        while self.sonni and self.sonni[0][0] <= self.ora - INIZIO:
            self.muro += self.sonni.pop(0)[1]
        if self.ora >= self.fine and self.ferma:
            self.ferma()
        return pronti, [], []

    # il socket della barra: `ponte` lo legge finché è vuoto
    def recv(self, _: int) -> bytes:
        if self.arrivi and self.arrivi[0][0] <= self.ora:
            return self.arrivi.pop(0)[1]
        raise BlockingIOError

    def close(self) -> None:
        pass

    # os
    def read(self, fd: int, _: int) -> bytes:
        if fd == self.AUDIO:
            if not self.dato or self.dato > self.ora:
                raise BlockingIOError
            self.dato = self.ora + 0.01
            self.segna("audio")
            return b"\x11\x22" * 160
        fuori = b""
        while self.arrivi and self.arrivi[0][0] <= self.ora:
            fuori += self.arrivi.pop(0)[1]
        return fuori

    def write(self, fd: int, dati: bytes) -> int:
        self.segna({self.VERSO: "verso", self.BARRA: "barra"}[fd], bytes(dati))
        return len(dati)

    def popen(self, argv: list, **_):
        return Processo(self, argv[0])


class Tubo(list):
    """L'entrata o l'uscita di un processo finto: le righe che dà, e il suo descrittore."""
    def __init__(self, fd: int, righe=()):
        super().__init__(righe)
        self.fileno = lambda: fd

    def close(self) -> None:
        pass


class Processo:
    def __init__(self, mondo: Mondo, chi: str):
        self.mondo, self.chi, self.vivo = mondo, chi, True
        self.stdin = Tubo({"ricevi": mondo.VERSO, "barra": mondo.BARRA}.get(chi, -1))
        self.stdout = Tubo(mondo.AUDIO, [b'{"esito": "attivo"}\n'] if chi != "cattura" else [])
        if chi == "cattura":
            mondo.segna("apre")
            mondo.dato = mondo.ora + mondo.audio_dopo
        if chi == "ricevi":
            mondo.segna("ssh", not mondo.senza_rete())
            self.nato = mondo.ora
            if mondo.senza_rete():
                self.stdout.clear()

    def poll(self):
        if self.chi == "ricevi" and (self.mondo.senza_rete() or (self.mondo.dura_ssh and self.mondo.ora - self.nato > self.mondo.dura_ssh)):
            self.vivo = False
        return None if self.vivo else 0

    def terminate(self) -> None:
        if self.chi == "cattura" and self.vivo:
            self.mondo.segna("chiude", m.file_pronto().exists())
            self.mondo.dato = None
        self.vivo = False
    kill = terminate

    def wait(self, timeout=None) -> int:
        self.vivo = False
        return 0


class Sopra:
    """Un modulo vero con sopra i pezzi finti."""
    def __init__(self, vero, **finti):
        self.__dict__.update(finti, vero=vero)

    def __getattr__(self, nome: str):
        return getattr(self.vero, nome)


class CoreFinto:
    """Il core visto da `barra`: si aggancia sempre, e segna i frame con l'ora finta."""
    mondo = None

    def __init__(self, _):
        self.p = types.SimpleNamespace(kill=lambda: None)

    def fd(self) -> int:
        return Mondo.CORE

    def aggancia(self, terminale: str) -> tuple:
        self.mondo.segna("aggancia", terminale)
        return 7, m.AUTOMATICO

    def frame(self, canale: int, tipo: int, dati: bytes) -> None:
        self.mondo.segna("chiude" if tipo == m.CHIUDE else "spazio", dati)


def gira(mondo: Mondo, cosa) -> int:
    """Esegue `cosa` (cmd_barra o cmd_ponte) nel mondo finto, e rimette i moduli veri."""
    veri = {n: getattr(m, n) for n in ("time", "select", "os", "subprocess", "signal", "threading", "Core", "apri_comando", "ultimo_tocco")}
    m.time = Sopra(veri["time"], monotonic=mondo.monotonic, time=mondo.time, sleep=mondo.sleep)
    m.select = types.SimpleNamespace(select=mondo.select)
    m.os = Sopra(veri["os"], read=mondo.read, write=mondo.write, set_blocking=lambda *_: None)
    m.subprocess = Sopra(veri["subprocess"], Popen=mondo.popen)
    m.signal = Sopra(veri["signal"], signal=lambda _, f: setattr(mondo, "ferma", f))
    # chi ascolta un processo finto finisce subito: in un thread vero scriverebbe nella cartella mentre sparisce
    m.threading = types.SimpleNamespace(Thread=lambda target, daemon: types.SimpleNamespace(start=target))
    m.Core, CoreFinto.mondo, m.apri_comando = CoreFinto, mondo, lambda: (mondo, -1)
    if mondo.tocchi is not None:
        m.ultimo_tocco = mondo.tocco
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return cosa()
    finally:
        for n, v in veri.items():
            setattr(m, n, v)


TEMPI = []
UN_PELO = 1e-6      # le somme di 0,03 e 0,02 non tornano esatte
for ritardo in (0.0, 0.08, 0.25):
    dove = "risvegli in ritardo di %d ms" % (1000 * ritardo)
    # le righe arrivano come da una rete che trema: una, poi niente per 400 ms, poi tre insieme
    w = Mondo([(0, b"1 ../altro\n1\n0\n"), (0.1, b"1 t21\n"), (0.5, b"1 t21\n1 t21\n1 t21\n"), (0.9, b"1 t21\n"), (1.1, b"0\n")], 5, ritardo)
    rc = gira(w, m.cmd_barra)
    ore = [t for t, _ in w.di("spazio")]
    buco = max([b - a for a, b in zip(ore, ore[1:])] or [9])
    # il giro giusto: 1 s a barra tenuta, uno spazio ogni 30 ms, 34 in tutto
    TEMPI.append(("gli spazi escono ogni 30 ms anche con le righe a gruppi, %s (%d, buco massimo %.0f ms)" % (dove, len(ore), 1000 * buco),
                  bool(ore) and buco <= m.RIPETE + ritardo + UN_PELO and (ritardo or len(ore) in (33, 34))))
    TEMPI.append(("un ritardo non fa partire una raffica, %s" % dove, len(ore) <= 34 and max([ore.count(t) for t in ore] or [9]) <= 2))
    chiude = [t for t, _ in w.di("chiude")]
    TEMPI.append(("allo zero gli spazi smettono e il canale si chiude, %s (%s)" % (dove, chiude),
                  len(chiude) == 1 and 1.1 - UN_PELO <= chiude[0] <= 1.1 + ritardo + UN_PELO and max(ore or [9]) <= chiude[0]))
    TEMPI.append(("un terminale scritto male non si tocca, %s" % dove, [d for _, d in w.di("aggancia")] == ["t21"]))
    TEMPI.append(("chiuso il collegamento barra esce, %s" % dove, rc == 0))
    w = Mondo([(0, b"1 t21\n")], 12, ritardo)
    gira(w, m.cmd_barra)
    ore, chiude = [t for t, _ in w.di("spazio")], [t for t, _ in w.di("chiude")]
    TEMPI.append(("rilascio perso: senza notizie gli spazi smettono, %s (%s)" % (dove, chiude),
                  bool(ore) and len(chiude) == 1 and 1.5 - UN_PELO <= chiude[0] <= 1.5 + m.RIPETE + 2 * ritardo + UN_PELO and ore[-1] <= chiude[0]))

    def ponte_finto(arrivi: list, dura: float, audio_dopo: float = 0.2, **mondo) -> tuple:
        """Un giro di `ponte` nel mondo finto: (mondo, esito, resta microfono.pronto)."""
        w = Mondo(arrivi, dura, ritardo, audio_dopo)
        w.__dict__.update(mondo)
        with tempfile.TemporaryDirectory() as d:
            finti = {"VOLTA_CACHE": d, "VOLTA_MIC_CATTURA": '["cattura"]', "VOLTA_MIC_SSH": '["ricevi"]', "VOLTA_MIC_SSH_BARRA": '["barra"]'}
            prima = {k: os.environ.get(k) for k in finti}
            os.environ.update(finti)
            try:
                (Path(d) / "microfono-rinnovo").write_text("x", encoding="utf-8")
                rc = gira(w, lambda: m.cmd_ponte("finto"))
                return w, rc, m.file_pronto().exists()
            finally:
                for k, v in prima.items():
                    os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)

    def tenuta(da: float, a: float, msg: bytes) -> list:
        """Le ripetizioni della barra, una ogni 30 ms."""
        return [(da + i * 0.03, msg) for i in range(int((a - da) / 0.03) + 1)]

    w, rc, _ = ponte_finto([], 4)
    pezzi = w.di("verso")
    byte = sum(len(b) for _, b in pezzi)
    insieme = max([sum(1 for t, _ in pezzi if t == x) for x, _ in pezzi] or [99])
    # 4 s di silenzio sono 128000 byte. Dopo un ritardo escono al massimo tre pezzi insieme: il resto si perde
    TEMPI.append(("a riposo solo zeri a ritmo di tempo reale, senza raffiche, %s (%d byte, %d pezzi insieme)" % (dove, byte, insieme),
                  rc == 0 and not any(b.strip(b"\0") for _, b in pezzi) and not w.di("apre") and insieme <= 3
                  and byte <= 128000 + 2 * len(m.ZERI) and (ritardo or byte >= 128000 - 2 * len(m.ZERI))))

    w, rc, resta = ponte_finto(tenuta(1, 3, b"1 t21") + [(3.02, b"0")], 6)
    apre, chiude, audio = w.di("apre"), w.di("chiude"), w.di("audio")
    TEMPI.append(("barra tenuta: la cattura parte una volta e crea microfono.pronto, %s" % dove,
                  len(apre) == 1 and len(chiude) == 1 and chiude[0][1] is True and not resta))
    TEMPI.append(("rilascio: la cattura chiude dopo la coda, %s (%s)" % (dove, chiude),
                  bool(chiude) and 3.02 + m.CODA - UN_PELO <= chiude[0][0] <= 3.02 + 0.4 + 0.1 + 2 * ritardo + UN_PELO and m.CODA >= 0.2))
    uno, zero = [t for t, d in w.di("barra") if d == b"1 t21\n"], [t for t, d in w.di("barra") if d == b"0\n"]
    TEMPI.append(("gli spazi di là partono solo quando l'audio passa, %s" % dove, bool(uno and audio) and audio[0][0] <= uno[0] <= audio[0][0] + 0.1))
    TEMPI.append(("il ponte ripete la barra prima che di là scadano le notizie, %s" % dove,
                  len(uno) > 5 and max(b - a for a, b in zip(uno, uno[1:])) <= m.Ritmo.OGNI + 0.02 + 2 * ritardo + UN_PELO))
    TEMPI.append(("al rilascio il ponte dice zero, %s (%s)" % (dove, zero),
                  len(zero) == 1 and 3.02 - UN_PELO <= zero[0] <= 3.02 + 2 * ritardo + 0.1 and max(uno or [9]) <= zero[0]))

    w, _, _ = ponte_finto(tenuta(1, 4, b"1 t21") + [(4.02, b"0")], 6, audio_dopo=2.5)
    uno = [t for t, d in w.di("barra") if d == b"1 t21\n"]
    TEMPI.append(("audio lento: gli spazi partono lo stesso dopo 1,5 s, %s (%s)" % (dove, uno[:1]),
                  bool(uno) and 2.5 - UN_PELO <= uno[0] <= 2.5 + 0.1 + 2 * ritardo))

    w, _, _ = ponte_finto(tenuta(1, 2, b"1 t21"), 8)
    chiude, zero = w.di("chiude"), [t for t, d in w.di("barra") if d == b"0\n"]
    TEMPI.append(("rilascio perso: senza ripetizioni la cattura chiude da sola e di là arriva lo zero, %s (%s, %s)" % (dove, chiude, zero),
                  len(chiude) == 1 and 2.4 <= chiude[0][0] <= 2.6 + 0.1 + 2 * ritardo and len(zero) == 1 and zero[0] <= chiude[0][0] + UN_PELO))

    w, _, _ = ponte_finto(tenuta(1, 2, b"1") + [(2.02, b"0")], 4)
    TEMPI.append(("una Volta di prima (`1` senza terminale) non fa scrivere spazi di là, %s" % dove, len(w.di("apre")) == 1 and not [d for _, d in w.di("barra") if d != b"v\n"]))
# #8000: `barra` finisce se il computer di là sparisce senza chiudere, e solo allora
for nome, arrivi, attesa in (
        ("senza segni di vita barra finisce dopo 30 s", [(0, b"v\n"), (5, b"v\n")], 35),
        ("anche sparito a barra tenuta: senza segni di vita barra finisce", [(0, b"v\n"), (5, b"1 t21\n")], 35),
        ("coi segni di vita barra resta", [(5.0 * i, b"v\n") for i in range(20)], 100),
        ("un ponte di prima non manda segni di vita: barra resta", [(0, b"1 t21\n"), (0.5, b"0\n")], 100)):
    w = Mondo(arrivi, 100)
    rc = gira(w, m.cmd_barra)
    TEMPI.append(("%s (finita a %.1f s)" % (nome, w.ora - INIZIO), rc == 0 and abs(w.ora - INIZIO - attesa) <= 0.1))
ritardo = 0.0
w, _, _ = ponte_finto([], 60)
ore = [t for t, d in w.di("barra") if d == b"v\n"]
TEMPI.append(("il ponte dà un segno di vita subito e poi ogni 5 s (%d)" % len(ore),
              bool(ore) and ore[0] <= 0.1 and max(b - a for a, b in zip(ore, ore[1:] + [60])) <= 6))
# #8019: il ponte caduto si rifà da solo. `giu` è la rete che manca, `sonni` il computer che dorme, `tocchi` la persona.
# Un tentativo è un lancio di ssh: (secondi dall'inizio, riuscito).
ritardo, scadenza_vera, m.SCADENZA = 0.0, m.SCADENZA, 1e6


def tentativi(dura: float, arrivi=(), **mondo) -> list:
    return ponte_finto(list(arrivi), dura, **{"tocchi": [], **mondo})[0].di("ssh")


def su_entro(prove: list, da: float, secondi: float) -> bool:
    return any(ok and da - UN_PELO <= t <= da + secondi for t, ok in prove)


v = tentativi(15, sonni=[(5, 23)])
TEMPI.append(("dopo il sonno il ponte si rifà subito (%s)" % v, len(v) == 2 and su_entro(v, 5, 1)))
v = tentativi(15, sonni=[(5, 23)], giu=[(5, 8)])
TEMPI.append(("la rete torna 3 s dopo il risveglio: il ponte è su entro 5 s (%s)" % v, su_entro(v, 5, 5)))
v = tentativi(15, giu=[(5, 6)])
TEMPI.append(("una caduta di rete senza sonno: il ponte è su entro 5 s (%s)" % v, su_entro(v, 5, 5)))
v = tentativi(620, giu=[(5, 605)])
TEMPI.append(("rete giù a lungo: i tentativi si diradano a uno ogni 30 s, e poi riesce (%d)" % len(v), 20 <= len(v) <= 30 and su_entro(v, 605, 31)))
v = tentativi(620, giu=[(5, 605)], tocchi=[float(i) for i in range(620)])
TEMPI.append(("chi scrive senza sosta non fa partire una raffica (%d)" % len(v), 20 <= len(v) <= 30))
# i tentativi naturali cadono a 39, 69 e 100 s: a 80 riesce solo chi accorcia la pausa
v = tentativi(95, giu=[(5, 79)], tocchi=[0, 80])
TEMPI.append(("al primo tocco dopo una pausa il ponte si rifà (%s)" % v[-2:], su_entro(v, 80, 0.6)))
v = tentativi(95, tenuta(80, 82, b"1"), giu=[(5, 79)])
TEMPI.append(("la barra tenuta rifà il ponte (%s)" % v[-2:], su_entro(v, 80, 0.6)))
v = tentativi(140, tenuta(100, 120, b"1"), giu=[(5, 139)])
fitti = [b - a for (a, _), (b, _) in zip(v, v[1:]) if a >= 100]
TEMPI.append(("con la barra tenuta un tentativo al secondo, non una raffica (%d, minimo %.2f s)" % (len(fitti), min(fitti or [0])),
              len(fitti) >= 5 and min(fitti) >= 1))
v = tentativi(300, dura_ssh=1.0)
TEMPI.append(("un ssh che cade di continuo si dirada (%d)" % len(v), 8 <= len(v) <= 20))
m.SCADENZA = scadenza_vera
for nome, ok in TEMPI:
    if not ok:
        rossi += 1
        print("ROSSO orologio finto, %s" % nome)
if sys.argv[1:] == ["--orologio"]:
    print("%d casi, %d rossi" % (len(TEMPI), rossi))
    sys.exit(1 if rossi else 0)

# lo stesso dentro `ricevi`, con audio e uscita finti: il file scritto dall'uscita torna allineato e il log lo dice
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    audio_f = d / "audio.json"
    audio_f.write_text(json.dumps({"predefinito": "usb", "ingressi": [USB, BUCO]}), encoding="utf-8")
    uscita = d / "uscita.pcm"
    env = dict(os.environ, VOLTA_CACHE=str(d / "cache"), VOLTA_MIC_AUDIO=str(audio_f), VOLTA_MIC_SILENZIO="3",
               VOLTA_MIC_SUONA=json.dumps(["/bin/sh", "-c", "cat > '%s'" % uscita]))
    r = subprocess.run([sys.executable, SCRIPT_MIC, "ricevi"],
                       input=b"\x07" + quieto, capture_output=True, env=env, timeout=30)
    registro = (d / "cache" / "microfono-ricevi.log")
    scritto = uscita.read_bytes() if uscita.exists() else b""
    tornato = json.loads(audio_f.read_text(encoding="utf-8")).get("predefinito")
    if (r.returncode != 0 or coda(scritto) > -40 or not registro.exists()
            or "riallineato" not in registro.read_text(encoding="utf-8") or tornato != "usb"):
        rossi += 1
        print("ROSSO ricevi su flusso sfasato: rc %d, livello coda %.1f dB, log %s, ingresso tornato %r, stderr %r" % (
            r.returncode, coda(scritto), registro.exists(), tornato, r.stderr[-200:]))
# revisione 5/12/2026: due `ricevi` partiti insieme verso la stessa macchina. Il primo tiene microfono.lock
# e non ha ancora scritto microfono.json: il secondo risponde "microfono usato" e non tocca l'ingresso
with tempfile.TemporaryDirectory() as d:
    import fcntl
    d = Path(d)
    audio_f = d / "audio.json"
    audio_f.write_text(json.dumps({"predefinito": "usb", "ingressi": [USB, BUCO]}), encoding="utf-8")
    (d / "cache").mkdir()
    primo = os.open(str(d / "cache" / "microfono.lock"), os.O_CREAT | os.O_RDWR, 0o600)
    fcntl.flock(primo, fcntl.LOCK_EX | fcntl.LOCK_NB)
    env = dict(os.environ, VOLTA_CACHE=str(d / "cache"), VOLTA_MIC_AUDIO=str(audio_f), VOLTA_MIC_SILENZIO="3",
               VOLTA_MIC_SUONA=json.dumps(["/bin/sh", "-c", "cat > /dev/null"]))
    try:
        r = subprocess.run([sys.executable, SCRIPT_MIC, "ricevi"],
                           input=b"", capture_output=True, env=env, timeout=30)
    finally:
        os.close(primo)
    tornato = json.loads(audio_f.read_text(encoding="utf-8")).get("predefinito")
    if r.returncode != 4 or b"microfono usato" not in r.stdout or (d / "cache" / "microfono.json").exists() or tornato != "usb":
        rossi += 1
        print("ROSSO due ricevi insieme: rc %d, stdout %r, microfono.json %s, ingresso %r" % (
            r.returncode, r.stdout[-200:], (d / "cache" / "microfono.json").exists(), tornato))
# #5335: un registro del ponte oltre REGISTRO_MAX passa a .1 e riparte vuoto; uno piccolo resta
with tempfile.TemporaryDirectory() as d:
    grande, piccolo = Path(d) / "microfono.log", Path(d) / "piccolo.log"
    grande.write_bytes(b"x" * (m.REGISTRO_MAX + 1))
    piccolo.write_bytes(b"y" * 10)
    m.ruota(grande)
    m.ruota(piccolo)
    m.ruota(Path(d) / "manca.log")
    if grande.exists() or not Path(str(grande) + ".1").exists() or piccolo.read_bytes() != b"y" * 10:
        rossi += 1
        print("ROSSO rotazione dei registri: grande %s, .1 %s, piccolo %r" % (
            grande.exists(), Path(str(grande) + ".1").exists(), piccolo.read_bytes()[:12]))
    # accendi apre il registro passando da ruota
    with open(SCRIPT_MIC, encoding="utf-8") as f:
        sorgente_py = f.read()
    for registro in ("microfono.log", "microfono-ricevi.log"):
        if 'ruota(cache() / "%s")' % registro not in sorgente_py:
            rossi += 1
            print("ROSSO %s si apre senza ruota()" % registro)
# #5335: fuori da macOS e Windows accendi risponde senza lanciare il ponte, e volta.js non lo chiama
vecchia = m.sys.platform
with tempfile.TemporaryDirectory() as d:
    os.environ["VOLTA_CACHE"] = d
    os.environ.pop("VOLTA_MIC_CATTURA", None)
    m.sys.platform = "linux"
    # anche col codice rotto nessun ponte vero parte: Popen finto, che segna e non lancia (il 26/11 un veleno
    # di questo caso aveva acceso un ponte vero verso atelier, chiuso da solo perché la cartella era sparita)
    lanciati = []

    class Finto:
        pid = 999999

        def __init__(self, argv, **_):
            lanciati.append(argv)
    vero_popen = m.subprocess.Popen
    m.subprocess.Popen = Finto
    try:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            m.cmd_accendi(["atelier"])
        r = json.loads(out.getvalue().strip().splitlines()[-1])
    finally:
        m.subprocess.Popen = vero_popen
        m.sys.platform = vecchia
        os.environ.pop("VOLTA_CACHE", None)
    if r.get("stato") != "errore" or "non c'è ancora" not in (r.get("motivo") or "") or lanciati:
        rossi += 1
        print("ROSSO accendi su Linux: %r, lanciati %r" % (r, lanciati))
vj = (QUI / "arturo/mods/arturo/volta.js").read_text(encoding="utf-8")
giro = vj[vj.index("async microfono(cx) {"):vj.index("dicoMicrofono(spento, cx) {")]
if 'if (!["macos", "windows"].includes(window()?.platform)) {' not in giro or giro.index("platform") > giro.index("passo(this.mic"):
    rossi += 1
    print("ROSSO volta.js lancia il ponte anche fuori da macOS e Windows")
# #6757: il ponte manda silenzio e apre la cattura solo mentre Volta dice che la barra è tenuta
import socket
FINTA = ("import os, sys, time\nopen(sys.argv[1], 'a').write('%d\\n' % os.getpid())\ntime.sleep(0.2)\n"
         "while True:\n    sys.stdout.buffer.write(b'\\x11\\x22' * 160); sys.stdout.buffer.flush(); time.sleep(0.01)")


def vivo_pid(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def aspetta(cosa, secondi: float = 20) -> bool:
    """Aspetta che `cosa` sia vera. Il tetto serve solo a non restare appesi: di suo il fatto arriva in meno di 2 s."""
    fino = time.monotonic() + secondi
    while time.monotonic() < fino:
        if cosa():
            return True
        time.sleep(0.02)
    return False


PONTE = []
with tempfile.TemporaryDirectory(dir="/tmp") as d:
    d = Path(d)
    cache_p, avvii, uscita = d / "c", d / "avvii", d / "uscita.pcm"
    cache_p.mkdir()
    (cache_p / "microfono-rinnovo").write_text("x", encoding="utf-8")
    env = dict(os.environ, VOLTA_CACHE=str(cache_p),
               VOLTA_MIC_CATTURA=json.dumps([sys.executable, "-c", FINTA, str(avvii)]),
               VOLTA_MIC_SSH=json.dumps(["/bin/sh", "-c", "cat > '%s'" % uscita]))
    ponte = subprocess.Popen([sys.executable, SCRIPT_MIC, "ponte", "finto"],
                             env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    sock, pronto = cache_p / "microfono.sock", cache_p / "microfono.pronto"

    def manda(msg: bytes) -> None:
        try:
            s.sendto(msg, str(sock))
        except OSError:
            pass

    def tieni(basta) -> bool:
        """Manda le ripetizioni della barra finché `basta()`."""
        def una() -> bool:
            manda(b"1")
            return basta()
        return aspetta(una)

    def pids() -> list:
        return [int(x) for x in avvii.read_text().split()] if avvii.exists() else []
    try:
        PONTE.append(("il ponte apre il socket della barra", aspetta(sock.exists)))
        PONTE.append(("a riposo il silenzio arriva di là", aspetta(lambda: uscita.exists() and uscita.stat().st_size >= 6400)))
        PONTE.append(("a riposo escono solo zeri e la cattura non gira", not uscita.read_bytes().strip(b"\0") and not pids() and not pronto.exists()))
        PONTE.append(("barra tenuta: la cattura parte e crea microfono.pronto", tieni(lambda: bool(pids()) and pronto.exists())))
        manda(b"0")
        PONTE.append(("rilascio: la cattura chiude", aspetta(lambda: not pronto.exists() and not any(vivo_pid(x) for x in pids()))))
        prima = len(pids())
        PONTE.append(("la barra tenuta di nuovo riapre la cattura", tieni(lambda: len(pids()) > prima and pronto.exists())))
        PONTE.append(("rilascio perso: senza ripetizioni la cattura chiude da sola",
                      aspetta(lambda: not pronto.exists() and not any(vivo_pid(x) for x in pids()))))
        tutto = uscita.read_bytes() if uscita.exists() else b""
        PONTE.append(("la voce arriva, e sempre a campioni interi", b"\x11\x22" in tutto and len(tutto) % 2 == 0
                      and all(i % 2 == 0 for i, c in enumerate(tutto) if c == 0x11)))
    finally:
        ponte.terminate()
        try:
            ponte.wait(timeout=10)
        except subprocess.TimeoutExpired:
            ponte.kill()
        if not all(ok for _, ok in PONTE):
            print("DIAGNOSI #6954: stderr del ponte: %s" % (ponte.stderr.read() or b"")[-1500:].decode("utf-8", "replace"))
        for p in pids():
            if vivo_pid(p):
                os.kill(p, 9)
        s.close()
    PONTE.append(("spento: socket e microfono.pronto tolti", not sock.exists() and not pronto.exists()))
for nome, ok in PONTE:
    if not ok:
        rossi += 1
        print("ROSSO ponte, %s" % nome)

# #6659: gli spazi della barra tenuta li scrive `barra` sull'altra macchina, con un ritmo suo. Il core finto
# parla come `hc connect` e annota ogni frame verso il terminale: ora, tipo, byte.
CORE = r"""
import json, os, struct, sys, time
diario, senza = open(sys.argv[1], 'a', buffering=1), sys.argv[2:]
sys.stdin.readline()
print(json.dumps({'id': 0, 'result': {'framed': True}}), flush=True)
def frame(c, k, b):
    sys.stdout.buffer.write(struct.pack('<IBI', c, k, len(b)) + b); sys.stdout.buffer.flush()
while True:
    h = sys.stdin.buffer.read(9)
    if len(h) < 9: break
    c, k, n = struct.unpack('<IBI', h)
    b = sys.stdin.buffer.read(n)
    if c:
        diario.write('%f %d %s\n' % (time.monotonic(), k, b.hex() or '-'))
        continue
    d = json.loads(b)
    if 'terminale' in senza:
        frame(0, 0, json.dumps({'id': d['id'], 'error': {'code': -32000}}).encode()); continue
    diario.write('%f rpc %s %s %s\n' % (time.monotonic(), d['method'], d['params']['terminal'], d['params'].get('cols')))
    r = {'cols': 101, 'rows': 31} if d['method'] == 'terminal.get' else {'channel': 7, 'automatic_input': 'automatico' not in senza}
    frame(0, 0, json.dumps({'id': d['id'], 'result': r}).encode())
    if d['method'] == 'terminal.attach': frame(7, 0, b'schermo')
"""
RITMO = []


def frames(diario: Path) -> list:
    """[(ora, tipo, dati)] dei frame verso il terminale."""
    righe = [r.split() for r in diario.read_text().splitlines()] if diario.exists() else []
    return [(float(r[0]), int(r[1]), "" if r[2] == "-" else r[2]) for r in righe if r[1] != "rpc"]


def spazi(diario: Path) -> list:
    return [(o, k) for o, k, b in frames(diario) if b == "20" and k in (0, 6)]


def chiuso(diario: Path) -> bool:
    """L'ultimo frame chiude il canale."""
    return [k for _, k, _ in frames(diario)][-1:] == [2]


def argv_core(diario: Path, *senza: str) -> str:
    return json.dumps([sys.executable, "-u", "-c", CORE, str(diario), *senza])


with tempfile.TemporaryDirectory(dir="/tmp") as d:
    d = Path(d)

    def barra(diario: Path, *senza: str):
        return subprocess.Popen([sys.executable, SCRIPT_MIC, "barra"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                env=dict(os.environ, VOLTA_MIC_HC=argv_core(diario, *senza)))

    def scrivi(p, riga: bytes) -> None:
        p.stdin.write(riga)
        p.stdin.flush()

    f = d / "uno"
    p = barra(f)
    RITMO.append(("barra risponde attivo", json.loads(p.stdout.readline() or b"{}").get("esito") == "attivo"))
    scrivi(p, b"1 ../altro\n1\n0\n")

    def riga_e_spazi() -> bool:
        scrivi(p, b"1 t21\n")
        return len(spazi(f)) >= 5
    RITMO.append(("barra tenuta: gli spazi escono", aspetta(riga_e_spazi)))
    scrivi(p, b"0\n")
    RITMO.append(("rilascio: il canale si chiude", aspetta(lambda: chiuso(f))))
    p.stdin.close()
    try:
        RITMO.append(("chiuso il collegamento barra esce", p.wait(timeout=20) == 0))
    except subprocess.TimeoutExpired:
        p.kill()
        RITMO.append(("chiuso il collegamento barra esce", False))
    # `barra` è uscita: il diario non cresce più
    RITMO.append(("dopo il rilascio non esce più niente", chiuso(f)))
    RITMO.append(("spazi come input automatico, e l'aggancio ha la misura del terminale",
                  {k for _, k in spazi(f)} == {6} and "terminal.attach t21 101" in f.read_text()))
    RITMO.append(("un terminale scritto male non si tocca",
                  {r.split()[3] for r in f.read_text().splitlines() if " rpc " in r} == {"t21"}))

    f = d / "due"
    p = barra(f, "automatico")
    p.stdout.readline()
    scrivi(p, b"1 t21\n")
    RITMO.append(("un core senza input automatico riceve tasti", aspetta(lambda: {k for _, k in spazi(f)} == {0})))
    p.kill()

    p = barra(d / "tre", "terminale")
    p.stdout.readline()
    scrivi(p, b"1 t21\n")
    try:
        RITMO.append(("terminale che non si aggancia: barra esce, e le ripetizioni tornano a Volta", p.wait(timeout=20) == 1))
    except subprocess.TimeoutExpired:
        p.kill()
        RITMO.append(("terminale che non si aggancia: barra esce, e le ripetizioni tornano a Volta", False))

    # il giro intero: socket della barra → ponte → `barra` → core finto
    cache_r, f, avvii = d / "c", d / "quattro", d / "avvii"
    cache_r.mkdir()
    (cache_r / "microfono-rinnovo").write_text("x", encoding="utf-8")
    segno, ritmo_f, pronto = d / "pid", cache_r / "microfono.ritmo", cache_r / "microfono.pronto"
    ponte = subprocess.Popen([sys.executable, SCRIPT_MIC, "ponte", "finto"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=dict(os.environ, VOLTA_CACHE=str(cache_r), VOLTA_MIC_HC=argv_core(f),
                                      VOLTA_MIC_CATTURA=json.dumps([sys.executable, "-c", FINTA, str(avvii)]),
                                      VOLTA_MIC_SSH=json.dumps(["/bin/sh", "-c", "cat > /dev/null"]),
                                      VOLTA_MIC_SSH_BARRA=json.dumps(["/bin/sh", "-c", 'echo $$ > "$0"; exec "$@"', str(segno),
                                                                      sys.executable, SCRIPT_MIC, "barra"])))
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)

    def manda_r(msg: bytes) -> None:
        s.sendto(msg, str(cache_r / "microfono.sock"))

    def tieni_r(msg: bytes, basta) -> bool:
        """Manda `msg` come le ripetizioni finché `basta()`."""
        def una() -> bool:
            manda_r(msg)
            return basta()
        return aspetta(una)

    def ferme() -> bool:
        return not pronto.exists() and not any(vivo_pid(int(x)) for x in (avvii.read_text() if avvii.exists() else "").split())
    try:
        RITMO.append(("il ponte lancia barra e crea microfono.ritmo", aspetta(ritmo_f.exists)))
        tieni_r(b"1", pronto.exists)
        manda_r(b"0")
        # la cattura di prima deve essere chiusa, o la barra dopo la riuserebbe
        RITMO.append(("una Volta di prima (`1` senza terminale) non fa scrivere spazi di là", aspetta(ferme) and " rpc " not in f.read_text()))
        RITMO.append(("barra tenuta: gli spazi escono di là", tieni_r(b"1 t21", lambda: len(spazi(f)) >= 5 and pronto.exists())))
        manda_r(b"0")
        RITMO.append(("al rilascio gli spazi di là si fermano e la cattura chiude", aspetta(ferme) and aspetta(lambda: chiuso(f))))
        os.kill(int(segno.read_text()), 9)
        RITMO.append(("barra morta: microfono.ritmo sparisce, e le ripetizioni tornano a Volta",
                      aspetta(lambda: not ritmo_f.exists()) and ponte.poll() is None))
    except (OSError, ValueError) as e:
        RITMO.append(("il giro intero: %s" % e, False))
    finally:
        ponte.terminate()
        try:
            ponte.wait(timeout=10)
        except subprocess.TimeoutExpired:
            ponte.kill()
        s.close()
for nome, ok in RITMO:
    if not ok:
        rossi += 1
        print("ROSSO ritmo della barra, %s" % nome)
# #7996: il microfono di là è uno, e va alla macchina toccata per ultima. Due macchine finte e un ricevitore vero,
# ognuno con la sua cartella; l'ultimo tocco di una macchina è l'ora di un file.
CESSIONE = []
with tempfile.TemporaryDirectory(dir="/tmp") as d:
    d = Path(d)
    f_audio = d / "audio.json"
    f_audio.write_text(json.dumps({"predefinito": "usb", "ingressi": [USB, BUCO]}), encoding="utf-8")
    MACCHINE = {}
    for nome, fermo in (("a", 0), ("b", 3600)):
        (d / nome).mkdir()
        tocco = d / (nome + ".tocco")
        tocco.touch()
        os.utime(tocco, (time.time() - fermo,) * 2)
        MACCHINE[nome] = dict(os.environ, VOLTA_CACHE=str(d / nome), VOLTA_MIC_TOCCO=str(tocco), VOLTA_MIC_AUDIO=str(f_audio),
                              VOLTA_MIC_CATTURA=json.dumps(["false"]), VOLTA_MIC_SUONA=json.dumps(["/bin/sh", "-c", "cat > /dev/null"]),
                              VOLTA_MIC_SSH=json.dumps(["/usr/bin/env", "VOLTA_CACHE=%s" % (d / "la"), sys.executable, SCRIPT_MIC, "ricevi"]))

    def di_mic(nome: str, *argv: str) -> dict:
        r = subprocess.run([sys.executable, SCRIPT_MIC, *argv], env=MACCHINE[nome], capture_output=True, text=True, timeout=40)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def sta(nome: str) -> str:
        return m.leggi(d / nome / "microfono-locale.json").get("stato", "spento")

    def ingresso_di_la() -> str:
        return m.leggi(f_audio).get("predefinito")
    try:
        di_mic("a", "accendi", "la")
        CESSIONE.append(("la macchina toccata prende il microfono", aspetta(lambda: sta("a") == "attivo") and ingresso_di_la() == "bh"))
        di_mic("b", "accendi", "la")
        CESSIONE.append(("una macchina che nessuno tocca non lo ruba, e aspetta", aspetta(lambda: sta("b") == "riposo") and sta("a") == "attivo"))
        pid_b = m.leggi(d / "b/microfono-locale.json").get("pid")
        CESSIONE.append(("accendi rinnova anche un ponte a riposo", di_mic("b", "accendi", "la").get("stato") == "riposo"
                         and m.leggi(d / "b/microfono-locale.json").get("pid") == pid_b))
        os.utime(d / "b.tocco")
        CESSIONE.append(("al primo tocco il microfono passa a lei, e l'altra aspetta",
                         aspetta(lambda: sta("b") == "attivo" and sta("a") == "riposo") and aspetta(lambda: ingresso_di_la() == "bh")))
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        s.sendto(b"1", str(d / "a/microfono.sock"))
        s.close()
        CESSIONE.append(("la barra tenuta lo riprende", aspetta(lambda: sta("a") == "attivo" and sta("b") == "riposo")))
        di_mic("b", "spegni")
        CESSIONE.append(("spegni chiude un ponte a riposo, e l'altro resta", sta("b") == "spento" and sta("a") == "attivo" and not m.vivo(pid_b)))
        di_mic("a", "spegni")
        CESSIONE.append(("alla fine torna l'ingresso di prima", aspetta(lambda: ingresso_di_la() == "usb") and not (d / "la/microfono.json").exists()))
    finally:
        for nome in MACCHINE:
            di_mic(nome, "spegni")
if m.ultimo_tocco() is not None and not 0 <= time.time() - m.ultimo_tocco() < 10 ** 8:
    CESSIONE.append(("l'ultimo tocco di questo Mac non è un'ora sensata", False))
for nome, ok in CESSIONE:
    if not ok:
        rossi += 1
        print("ROSSO cessione, %s" % nome)
# #8019: gli stessi fatti coi processi veri. Il sonno è il ponte fermato (SIGSTOP) mentre il ricevitore di là, senza
# audio, chiude per SILENZIO; la rete giù è un file che fa fallire l'ssh finto.
RIPRESA = []
with tempfile.TemporaryDirectory(dir="/tmp") as d:
    d = Path(d)
    f_audio, giu, tocco = d / "audio.json", d / "giu", d / "tocco"
    f_audio.write_text(json.dumps({"predefinito": "usb", "ingressi": [USB, BUCO]}), encoding="utf-8")
    tocco.touch()
    SSH = ('if [ -e "$0" ]; then cat "$0" >&2; exit 255; fi; exec /usr/bin/env VOLTA_CACHE="%s" "%s" "%s" ricevi "$@"'
           % (d / "la", sys.executable, SCRIPT_MIC))
    env = dict(os.environ, VOLTA_CACHE=str(d / "qui"), VOLTA_MIC_TOCCO=str(tocco), VOLTA_MIC_AUDIO=str(f_audio), VOLTA_MIC_SILENZIO="1.5",
               VOLTA_MIC_CATTURA=json.dumps(["false"]), VOLTA_MIC_SUONA=json.dumps(["/bin/sh", "-c", "cat > /dev/null"]),
               VOLTA_MIC_SSH=json.dumps(["/bin/sh", "-c", SSH, str(giu)]))

    def di_qui(*argv: str) -> dict:
        r = subprocess.run([sys.executable, SCRIPT_MIC, *argv], env=env, capture_output=True, text=True, timeout=40)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def qui(campo: str):
        return m.leggi(d / "qui/microfono-locale.json").get(campo)

    def di_la():
        return m.leggi(d / "la/microfono.json").get("pid")

    def rifatto(vecchio) -> bool:
        return qui("stato") == "attivo" and di_la() not in (None, vecchio)
    try:
        di_qui("accendi", "la")
        RIPRESA.append(("il ponte parte", aspetta(lambda: qui("stato") == "attivo" and bool(di_la()))))
        ponte_pid, la = qui("pid"), di_la()
        os.kill(ponte_pid, signal.SIGSTOP)
        RIPRESA.append(("nel sonno il ricevitore di là chiude", aspetta(lambda: di_la() is None)))
        os.kill(ponte_pid, signal.SIGCONT)
        sveglio = time.monotonic()
        RIPRESA.append(("al risveglio il ponte torna attivo entro 5 s", aspetta(lambda: rifatto(la), 5)))
        print("risveglio finto: ponte di nuovo attivo dopo %.1f s" % (time.monotonic() - sveglio))
        la = di_la()
        os.kill(la, 9)
        RIPRESA.append(("ssh caduto: il ponte torna attivo entro 5 s, ed è lo stesso processo", aspetta(lambda: rifatto(la), 5) and qui("pid") == ponte_pid))
        giu.write_text("ssh: connect to host la port 22: No route to host\n", encoding="utf-8")
        os.kill(di_la(), 9)
        RIPRESA.append(("senza rete il ponte resta vivo e lo dice", aspetta(lambda: qui("stato") == "riprendo") and vivo_pid(ponte_pid)))
        RIPRESA.append(("accendi non ne apre un altro", di_qui("accendi", "la").get("stato") == "riprendo" and qui("pid") == ponte_pid))
        RIPRESA.append(("dopo i primi tentativi dice il motivo", aspetta(lambda: qui("motivo") == "l'altra macchina non risponde")))
        giu.unlink()
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        RIPRESA.append(("tornata la rete, la barra tenuta lo rifà entro 5 s",
                        aspetta(lambda: (s.sendto(b"1", str(d / "qui/microfono.sock")), qui("stato") == "attivo")[1], 5)))
        s.close()
        # una barra col microfono finto rotto ("false") è un errore vero: resta scritto, e il ponte finisce
        RIPRESA.append(("la cattura che muore resta un errore", aspetta(lambda: qui("stato") == "errore" and not vivo_pid(ponte_pid))))
        di_qui("spegni")
        giu.write_text("me@la: Permission denied (publickey).\n", encoding="utf-8")
        di_qui("accendi", "la")
        RIPRESA.append(("la chiave ssh rifiutata resta un errore", aspetta(lambda: qui("stato") == "errore") and qui("motivo") == m.CHIAVE))
    except (OSError, ValueError, TypeError) as e:
        RIPRESA.append(("il giro intero: %r" % e, False))
    finally:
        di_qui("spegni")
for nome, ok in RIPRESA:
    if not ok:
        rossi += 1
        print("ROSSO ripresa, %s" % nome)
print("%d casi, %d rossi" % (len(CASI) + 3 + len(PONTI) + len(ALLINEA) + 2 + 4 + len(TEMPI) + len(PONTE) + len(RITMO) + len(CESSIONE)
                             + len(RIPRESA), rossi))
sys.exit(1 if rossi else 0)
