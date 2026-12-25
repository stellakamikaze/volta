#!/usr/bin/env python3
"""Banco di volta_microfono.sorgente: quale ingresso cattura il ponte. Esce 0 se è tutto verde.

  python3 volta/test-volta-microfono.py
"""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import dichiara  # noqa: E402

QUI = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("volta_microfono", QUI / "arturo/mods/arturo/volta_microfono.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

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

if os.name == "nt":  # niente SIGHUP, fcntl e /bin/sh: `ricevi` e `ponte` girano solo sul Mac
    dichiara("microfono, una parte", "il ponte del microfono c'è solo sul Mac: su Windows si provano ingressi e allineamento")
    print("%d casi, %d rossi" % (len(CASI) + 3 + len(PONTI) + len(ALLINEA), rossi))
    sys.exit(1 if rossi else 0)

# lo stesso dentro `ricevi`, con audio e uscita finti: il file scritto dall'uscita torna allineato e il log lo dice
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    audio_f = d / "audio.json"
    audio_f.write_text(json.dumps({"predefinito": "usb", "ingressi": [USB, BUCO]}), encoding="utf-8")
    uscita = d / "uscita.pcm"
    env = dict(os.environ, VOLTA_CACHE=str(d / "cache"), VOLTA_MIC_AUDIO=str(audio_f), VOLTA_MIC_SILENZIO="3",
               VOLTA_MIC_SUONA=json.dumps(["/bin/sh", "-c", "cat > '%s'" % uscita]))
    r = subprocess.run([sys.executable, str(QUI / "arturo/mods/arturo/volta_microfono.py"), "ricevi"],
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
        r = subprocess.run([sys.executable, str(QUI / "arturo/mods/arturo/volta_microfono.py"), "ricevi"],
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
    with open(QUI / "arturo/mods/arturo/volta_microfono.py", encoding="utf-8") as f:
        sorgente_py = f.read()
    for registro in ("microfono.log", "microfono-ricevi.log"):
        if 'ruota(cache() / "%s")' % registro not in sorgente_py:
            rossi += 1
            print("ROSSO %s si apre senza ruota()" % registro)
# #5335: fuori da macOS accendi risponde senza lanciare il ponte, e volta.js non lo chiama
import contextlib
import io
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
        print("ROSSO accendi fuori da macOS: %r, lanciati %r" % (r, lanciati))
vj = (QUI / "arturo/mods/arturo/volta.js").read_text(encoding="utf-8")
giro = vj[vj.index("async microfono(cx) {"):vj.index("dicoMicrofono(spento, cx) {")]
if 'if (window()?.platform !== "macos") {' not in giro or giro.index("platform") > giro.index("passo(this.mic"):
    rossi += 1
    print("ROSSO volta.js lancia il ponte anche fuori da macOS")
# #6757: il ponte manda silenzio e apre la cattura solo mentre Volta dice che la barra è tenuta
import socket
import time
FINTA = ("import os, sys, time\nopen(sys.argv[1], 'a').write('%d\\n' % os.getpid())\ntime.sleep(0.2)\n"
         "while True:\n    sys.stdout.buffer.write(b'\\x11\\x22' * 160); sys.stdout.buffer.flush(); time.sleep(0.01)")


def vivo_pid(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def aspetta(cosa, secondi: float) -> bool:
    fino = time.time() + secondi
    while time.time() < fino:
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
    ponte = subprocess.Popen([sys.executable, str(QUI / "arturo/mods/arturo/volta_microfono.py"), "ponte", "finto"],
                             env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    sock, pronto = cache_p / "microfono.sock", cache_p / "microfono.pronto"

    def manda(msg: bytes) -> None:
        try:
            s.sendto(msg, str(sock))
        except OSError:
            pass

    def tieni(secondi: float) -> None:
        fino = time.time() + secondi
        while time.time() < fino:
            manda(b"1")
            time.sleep(0.03)

    def pids() -> list:
        return [int(x) for x in avvii.read_text().split()] if avvii.exists() else []
    try:
        PONTE.append(("il ponte apre il socket della barra", aspetta(sock.exists, 5)))
        # il ritmo si misura dal primo byte arrivato (#6954, 1/12/2026): sul runner carico la ssh finta parte
        # tardi, e un secondo contato dal socket dava 14720 byte di zeri, sotto la soglia, con il ponte giusto
        aspetta(lambda: uscita.exists() and uscita.stat().st_size > 0, 5)
        n0, t0 = (uscita.stat().st_size if uscita.exists() else 0), time.time()
        # la finestra di un secondo si dorme a passi di 20 ms, come il ponte: se la macchina è carica i passi
        # durano di più, e la soglia bassa scende di tanto (#7048, 2/12/2026). Col runner a carico 19 su 8
        # core il ponte giusto dava 11-15 kB/s e il caso bloccava le PR di tutti. Il tetto alto non cambia:
        # una raffica di recupero resta rossa.
        passi = 0
        while time.time() - t0 < 1:
            time.sleep(0.02)
            passi += 1
        durata = max(time.time() - t0, 0.001)
        lentezza = max(1.0, durata / passi / 0.02)
        riposo = uscita.read_bytes() if uscita.exists() else b""
        ritmo = (len(riposo) - n0) / durata
        giusto = 16000 / lentezza < ritmo < 48000 and not riposo.strip(b"\0")
        PONTE.append(("a riposo la cattura non gira", not pids() and not pronto.exists()))
        PONTE.append(("a riposo escono solo zeri, a ritmo di tempo reale", giusto))
        if not giusto:
            print("DIAGNOSI #6954: riposo %d byte, %.0f byte/s dal primo, lentezza %.1f, non zeri %d, socket %s, stderr del ponte dopo"
                  % (len(riposo), ritmo, lentezza, len(riposo.strip(b"\0")), sock.exists()))
        tieni(0.6)
        PONTE.append(("barra tenuta: la cattura parte una volta e crea microfono.pronto", len(pids()) == 1 and pronto.exists()))
        manda(b"0")
        uno = pids()[0] if pids() else 0
        PONTE.append(("rilascio: la cattura chiude dopo la coda", vivo_pid(uno) and aspetta(lambda: not vivo_pid(uno), 1.5)
                      and not pronto.exists()))
        tieni(0.4)
        due = pids()[-1] if len(pids()) == 2 else 0
        PONTE.append(("rilascio perso: senza ripetizioni la cattura chiude da sola", bool(due) and aspetta(lambda: not vivo_pid(due), 1.5)))
        time.sleep(0.3)
        tutto = uscita.read_bytes() if uscita.exists() else b""
        PONTE.append(("la voce arriva, e sempre a campioni interi", b"\x11\x22" in tutto and len(tutto) % 2 == 0
                      and all(i % 2 == 0 for i, c in enumerate(tutto) if c == 0x11)))
    finally:
        ponte.terminate()
        try:
            ponte.wait(timeout=10)
        except subprocess.TimeoutExpired:
            ponte.kill()
        if any(n.startswith("a riposo") for n, ok in PONTE if not ok):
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
SCRIPT_MIC = str(QUI / "arturo/mods/arturo/volta_microfono.py")
RITMO = []


def frames(diario: Path) -> list:
    """[(ora, tipo, dati)] dei frame verso il terminale."""
    righe = [r.split() for r in diario.read_text().splitlines()] if diario.exists() else []
    return [(float(r[0]), int(r[1]), "" if r[2] == "-" else r[2]) for r in righe if r[1] != "rpc"]


def spazi(diario: Path) -> list:
    return [(o, k) for o, k, b in frames(diario) if b == "20" and k in (0, 6)]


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
    time.sleep(0.3)
    RITMO.append(("un terminale scritto male non si tocca", not f.exists() or not f.read_text()))
    # le righe arrivano come da una rete che trema: una, poi niente per 400 ms, poi tre insieme
    for attesa, riga in ((0, b"1 t21\n"), (0.4, b"1 t21\n1 t21\n1 t21\n"), (0.4, b"1 t21\n"), (0.2, b"0\n")):
        time.sleep(attesa)
        scrivi(p, riga)
    aspetta(lambda: any(k == 2 for _, k, _ in frames(f)), 3)
    visti = spazi(f)
    buchi = [b[0] - a[0] for a, b in zip(visti, visti[1:])]
    RITMO.append(("gli spazi escono a ritmo anche con le righe a gruppi (%d, buco massimo %.0f ms)" % (len(visti), 1000 * max(buchi or [9])),
                  len(visti) >= 12 and max(buchi) < 0.15))
    RITMO.append(("spazi come input automatico, e l'aggancio ha la misura del terminale",
                  {k for _, k in visti} == {6} and "terminal.attach t21 101" in f.read_text()))
    time.sleep(0.2)
    RITMO.append(("rilascio: gli spazi smettono e il canale si chiude", len(spazi(f)) == len(visti) and frames(f)[-1][1] == 2))
    scrivi(p, b"1 t21\n")
    chiusi = [k for _, k, _ in frames(f)].count(2)
    RITMO.append(("rilascio perso: senza notizie gli spazi smettono", aspetta(lambda: len(spazi(f)) > len(visti), 2)
                  and aspetta(lambda: [k for _, k, _ in frames(f)].count(2) > chiusi, 4)))
    p.stdin.close()
    try:
        RITMO.append(("chiuso il collegamento barra esce", p.wait(timeout=5) == 0))
    except subprocess.TimeoutExpired:
        p.kill()
        RITMO.append(("chiuso il collegamento barra esce", False))

    f = d / "due"
    p = barra(f, "automatico")
    p.stdout.readline()
    scrivi(p, b"1 t21\n")
    RITMO.append(("un core senza input automatico riceve tasti", aspetta(lambda: {k for _, k in spazi(f)} == {0}, 3)))
    p.kill()

    p = barra(d / "tre", "terminale")
    p.stdout.readline()
    scrivi(p, b"1 t21\n")
    try:
        RITMO.append(("terminale che non si aggancia: barra esce, e le ripetizioni tornano a Volta", p.wait(timeout=5) == 1))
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

    def tieni_r(msg: bytes, secondi: float, basta=lambda: False) -> float:
        """Manda `msg` come le ripetizioni, per `secondi` o finché `basta()`; torna l'ora in cui è nato
        microfono.pronto (0 se mai). L'ora è quella del file: letta quando il ciclo se ne accorge, su un Mac
        carico arriva dopo il primo spazio e il caso cade per niente."""
        fino = time.monotonic() + secondi
        while time.monotonic() < fino and not basta():
            s.sendto(msg, str(cache_r / "microfono.sock"))
            time.sleep(0.03)
        try:
            return pronto.stat().st_mtime - time.time() + time.monotonic()
        except OSError:
            return 0.0
    try:
        RITMO.append(("il ponte lancia barra e crea microfono.ritmo", aspetta(ritmo_f.exists, 10)))
        tieni_r(b"1", 0.5)
        s.sendto(b"0", str(cache_r / "microfono.sock"))
        RITMO.append(("una Volta di prima (`1` senza terminale) non fa scrivere spazi di là", not spazi(f)))
        # la cattura di prima è chiusa: se è lenta a partire microfono.pronto non c'è ancora, e la barra dopo la riuserebbe
        time.sleep(0.6)   # CODA, 0,4 s, più il giro del ponte
        aspetta(lambda: not pronto.exists() and not any(vivo_pid(int(x)) for x in (avvii.read_text() if avvii.exists() else "").split()), 5)
        # la barra resta giù finché di là sono usciti cinque spazi: con un secondo fisso, sul Mac di GitHub gli
        # avvii della cattura e di `hc connect` lo consumavano quasi tutto (25/12/2026)
        inizio = time.monotonic()
        audio_da = tieni_r(b"1 t21", 15, lambda: len(spazi(f)) >= 5 and pronto.exists())
        s.sendto(b"0", str(cache_r / "microfono.sock"))
        rilascio = time.monotonic()
        aspetta(lambda: any(k == 2 for _, k, _ in frames(f)), 3)
        visti = spazi(f)
        # dopo ATTESA_AUDIO (1,5 s) gli spazi partono anche senza audio: una cattura più lenta di così non è un errore
        primo = visti[0][0] - inizio if visti else -1
        RITMO.append(("barra tenuta: gli spazi escono di là, e solo quando l'audio passa (attesi almeno 5 spazi, il primo dopo "
                      "l'audio o dopo 1,5 s; avuti %d, il primo a %.2f s, l'audio a %.2f s)" % (len(visti), primo, audio_da - inizio if audio_da else -1),
                      len(visti) >= 5 and bool(audio_da) and primo > min(audio_da - inizio, 1.5) - 0.02))
        time.sleep(0.3)
        # senza lo `0` si fermerebbero da soli, ma SENZA_NOTIZIE secondi dopo
        RITMO.append(("al rilascio il ponte ferma gli spazi di là", bool(visti) and len(spazi(f)) == len(visti) and visti[-1][0] < rilascio + 1))
        os.kill(int(segno.read_text()), 9)
        RITMO.append(("barra morta: microfono.ritmo sparisce, e le ripetizioni tornano a Volta",
                      aspetta(lambda: not ritmo_f.exists(), 3) and ponte.poll() is None))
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
print("%d casi, %d rossi" % (len(CASI) + 3 + len(PONTI) + len(ALLINEA) + 2 + 4 + len(PONTE) + len(RITMO), rossi))
sys.exit(1 if rossi else 0)
