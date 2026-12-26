#!/usr/bin/env python3
"""Banco di arturo/mods/arturo/volta_note.py: due cartelle al posto di due macchine, un hc finto che esegue in
locale il codice mandato con hc exec. Niente rete, niente Volta vera.

  python3 volta/test-volta-note.py              NS01-NS17 sullo script vero
  python3 volta/test-volta-note.py --avvelena   ogni veleno rompe una copia dello script: il suo caso deve uscire rosso

NS01 una nota solo di là arriva qui: nota.json e finestra.png uguali byte per byte
NS02 una nota solo di qua arriva di là, png compreso
NS03 presa qui e con una risposta di là: tutte e due le copie diventano presa con tutte e due le voci del filo
NS04 risolta di là e aperta qui: tutte e due risolte, col riassunto
NS05 due chiusure diverse: vince la chiusa_quando più recente, uguale da tutte e due le parti
NS06 un nota.json cambiato durante il giro non si sovrascrive (saltata); il giro dopo unisce anche il testo nuovo
NS07 la stessa nota con fine riga o spazi diversi non si riscrive, né qui né di là
NS08 unisci() è commutativa e idempotente
NS09 una macchina che Herdr dà irraggiungibile si salta senza errore; le altre si sincronizzano
NS10 la nota c'è da tutte e due le parti ma il png manca qui: arriva
NS11 un secondo giro dopo la convergenza non scrive niente
NS12 note oltre il limite di hc su stdin (8 MB): si spingono a lotti e arrivano tutte
NS13 una nota il cui png da solo supera il lotto parte senza png, e il giro non fallisce
NS14 il png di una nota cade a metà giro: le note già scaricate si scrivono lo stesso (12/12/2026)
NS15 doppioni-scartati.json (#7026): di due giri che scrivono insieme ne passa uno solo, e un gesto della persona arrivato
     fra il confronto e la scrittura resta
NS16 una risposta di Claude arrivata mentre il giro scrive la stessa nota resta: la nota si salta (#7822)
NS17 uno screenshot solo di là, più grande di ciò che hc exec rende (i primi 8 MB): la nota arriva senza, e le note dopo
     arrivano e partono lo stesso (#7885)
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
SCRIPT = QUI.parent / "arturo" / "mods" / "arturo" / "volta_note.py"

HC_FINTO = r'''
import json, os, subprocess, sys
prova = json.loads(os.environ["VOLTA_PROVA"])
a = sys.argv[1:]
if a[:2] == ["machine", "ls"]:
    print(json.dumps({"machines": [{"name": n, "host": n, "target": n, "state": v.get("stato", "connected")}
                                   for n, v in prova.items()]}))
    sys.exit(0)
assert a[0] == "exec" and a[1] == "--on", a
nome = a[2]
resto = a[3:]
stdin = None
if "-i" in resto:
    resto.remove("-i")
    stdin = sys.stdin.read()
    # come hc vero: oltre il limite su stdin rifiuta la chiamata (8 MB; qui lo dice la prova)
    if len(stdin.encode()) > int(os.environ.get("VOLTA_PROVA_LIMITE") or 8 * 1024 * 1024):
        print(json.dumps({"error": {"kind": "invalid_params", "message": "at most 8 MB piped in"}}))
        sys.exit(6)
i = resto.index("-c")
codice = resto[i + 1]
# un png che non arriva (la linea cade a metà giro): hc esce in errore senza JSON
rotto = os.environ.get("VOLTA_PROVA_PNG_ROTTO")
if rotto and "'png'" in codice and rotto in codice:
    sys.stderr.write("linea caduta")
    sys.exit(1)
tocca = prova[nome].get("tocca")
if tocca and "'scrivi'" in codice:
    with open(tocca[0], "w", encoding="utf-8", newline="") as f:
        f.write(tocca[1])
r = subprocess.run([sys.executable, "-c", codice], input=stdin or "", capture_output=True, text=True,
                   encoding="utf-8", env=dict(os.environ, CLAUDE_CONFIG_DIR=prova[nome]["dir"]))
# come hc vero: dell'uscita rende solo i primi 8 MB (qui lo dice la prova)
sys.stdout.write(r.stdout[:int(os.environ.get("VOLTA_PROVA_USCITA") or 8 * 1024 * 1024)])
sys.stderr.write(r.stderr)
sys.exit(r.returncode)
'''

PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 40


def nota(ident, **piu):
    d = {"versione": 2, "id": ident, "numero": 1, "quando": "2026-11-12T15:20:26.082Z", "tipo": "correggere",
         "testo": "Prova", "punto": {"x": 10, "y": 20}, "finestra": {"larghezza": 100, "altezza": 80},
         "progetto": "volta", "schermo": None, "dove": {"blocco": None}, "stato": "aperta", "chiusa_quando": None,
         "riassunto": None, "motivo": None, "filo": [{"chi": "ada", "quando": "2026-11-12T15:20:26.082Z",
                                                      "testo": "Prova"}], "todo": 7, "screenshot": "finestra.png"}
    d.update(piu)
    return d


class Banco:
    def __init__(self, script):
        self.script = script
        self.t = Path(tempfile.mkdtemp(prefix="vn-"))
        self.qui, self.la = self.t / "qui", self.t / "la"
        (self.t / "hc_finto.py").write_text(HC_FINTO, encoding="utf-8")
        self.prova = {"la": {"dir": str(self.la)}}
        self.env = {}

    def cartella(self, lato):
        return (self.qui if lato == "qui" else self.la) / "data" / "note-finestra"

    def metti(self, lato, ident, dati=None, png=True, testo=None):
        d = self.cartella(lato) / ident
        d.mkdir(parents=True, exist_ok=True)
        (d / "nota.json").write_bytes((testo if testo is not None else json.dumps(dati, ensure_ascii=False, indent=2)).encode())
        if png:
            (d / "finestra.png").write_bytes(PNG)

    def leggi(self, lato, ident):
        f = self.cartella(lato) / ident / "nota.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None

    def ora(self, lato, ident):
        return os.stat(str(self.cartella(lato) / ident / "nota.json")).st_mtime_ns

    def byte(self, lato, ident, nome="nota.json"):
        f = self.cartella(lato) / ident / nome
        return f.read_bytes() if f.exists() else None

    def giro(self):
        # il registro è del banco: senza, le righe finte finivano in quello vero della persona (#7885)
        env = dict(os.environ, VOLTA_REGISTRO=str(self.t / "registro"), VOLTA_HC=json.dumps([sys.executable, str(self.t / "hc_finto.py")]), **self.env,
                   VOLTA_PROVA=json.dumps(self.prova), CLAUDE_CONFIG_DIR=str(self.qui), PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, str(self.script), "sincronizza"], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=120)
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            raise AssertionError("uscita senza JSON: %s %s" % (r.stdout[-300:], r.stderr[-300:]))

    def chiudi(self):
        shutil.rmtree(self.t, ignore_errors=True)


def vero(cond, motivo):
    if not cond:
        raise AssertionError(motivo)


def carica(b):
    spec = importlib.util.spec_from_file_location("vn", b.script)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(b.script).parent))
    spec.loader.exec_module(m)
    return m


def ns01(b):
    b.metti("la", "2026-11-12_16-19-23", nota("2026-11-12_16-19-23"))
    d = b.giro()
    vero(d["esito"] == "ok", d)
    vero(b.byte("qui", "2026-11-12_16-19-23") == b.byte("la", "2026-11-12_16-19-23"), "nota.json diverso")
    vero(b.byte("qui", "2026-11-12_16-19-23", "finestra.png") == PNG, "png non arrivato")


def ns02(b):
    b.metti("qui", "2026-11-12_10-00-00", nota("2026-11-12_10-00-00"))
    b.giro()
    vero(b.byte("la", "2026-11-12_10-00-00") == b.byte("qui", "2026-11-12_10-00-00"), "nota.json non spinto")
    vero(b.byte("la", "2026-11-12_10-00-00", "finestra.png") == PNG, "png non spinto")


def ns03(b):
    i = "2026-11-12_11-00-00"
    base = nota(i)
    presa = {"chi": "claude", "quando": "2026-11-12T15:30:00.000Z", "testo": "Prendo"}
    risposta = {"chi": "ada", "quando": "2026-11-12T16:00:00.000Z", "testo": "Ci guardo"}
    b.metti("qui", i, {**base, "stato": "presa", "filo": base["filo"] + [presa]})
    b.metti("la", i, {**base, "filo": base["filo"] + [risposta]})
    b.giro()
    for lato in ("qui", "la"):
        n = b.leggi(lato, i)
        vero(n["stato"] == "presa", "%s: stato %s" % (lato, n["stato"]))
        vero(n["filo"][1:] == [presa, risposta], "%s: filo %s" % (lato, n["filo"]))


def ns04(b):
    i = "2026-11-12_12-00-00"
    base = nota(i)
    b.metti("qui", i, base)
    b.metti("la", i, {**base, "stato": "risolta", "chiusa_quando": "2026-11-12T17:00:00.000Z", "riassunto": "Fatto"})
    b.giro()
    for lato in ("qui", "la"):
        n = b.leggi(lato, i)
        vero(n["stato"] == "risolta" and n["riassunto"] == "Fatto", "%s: %s %s" % (lato, n["stato"], n["riassunto"]))
    j = "2026-11-12_12-30-00"
    b.metti("qui", j, nota(j, stato="presa"))
    b.metti("la", j, nota(j))
    b.giro()
    for lato in ("qui", "la"):
        vero(b.leggi(lato, j)["stato"] == "presa", "%s: presa persa contro aperta" % lato)


def ns05(b):
    i = "2026-11-12_13-00-00"
    base = nota(i)
    b.metti("qui", i, {**base, "stato": "scartata", "chiusa_quando": "2026-11-12T17:00:00.000Z", "motivo": "No"})
    b.metti("la", i, {**base, "stato": "risolta", "chiusa_quando": "2026-11-12T18:00:00.000Z", "riassunto": "Fatto"})
    b.giro()
    q, l = b.leggi("qui", i), b.leggi("la", i)
    vero(q == l, "le due copie restano diverse")
    vero(q["stato"] == "risolta" and q["riassunto"] == "Fatto" and q["motivo"] is None, "vince la chiusura sbagliata: %s" % q)


def ns06(b):
    i = "2026-11-12_14-00-00"
    base = nota(i)
    b.metti("qui", i, {**base, "stato": "presa"})
    b.metti("la", i, base)
    nuovo = json.dumps({**base, "filo": base["filo"] + [{"chi": "claude", "quando": "2026-11-12T19:00:00.000Z",
                                                          "testo": "Nuova"}]}, indent=2)
    b.prova["la"]["tocca"] = [str(b.cartella("la") / i / "nota.json"), nuovo]
    d = b.giro()
    vero(d["macchine"]["la"].get("saltate") == 1, "la scrittura non è saltata: %s" % d)
    vero(b.byte("la", i) == nuovo.encode(), "il testo nuovo di là è stato sovrascritto")
    del b.prova["la"]["tocca"]
    b.giro()
    for lato in ("qui", "la"):
        n = b.leggi(lato, i)
        vero(n["stato"] == "presa" and len(n["filo"]) == 2, "%s: il giro dopo non unisce: %s" % (lato, n))


def ns07(b):
    i = "2026-11-12_15-00-00"
    t = json.dumps(nota(i), indent=2)
    b.metti("qui", i, testo=t.replace("\n", "\r\n"))
    b.metti("la", i, testo=json.dumps(nota(i)))
    prima = (b.byte("qui", i), b.byte("la", i), b.ora("qui", i), b.ora("la", i))
    time.sleep(0.05)
    b.giro()
    vero((b.byte("qui", i), b.byte("la", i), b.ora("qui", i), b.ora("la", i)) == prima, "una nota uguale è stata riscritta")


def ns08(b):
    m = carica(b)
    i = "x"
    casi = [
        (nota(i, stato="presa"), nota(i, filo=nota(i)["filo"] + [{"chi": "claude", "quando": "2026-11-12T16:00:00Z", "testo": "a"}])),
        (nota(i, stato="risolta", chiusa_quando="2026-11-12T17:00:00Z", riassunto="r"),
         nota(i, stato="scartata", chiusa_quando="2026-11-12T18:00:00Z", motivo="m")),
        (nota(i, todo=None), nota(i, todo=9, numero=2)),
        (nota(i), nota(i, stato="presa")),
    ]
    for a, c in casi:
        u1, u2 = m.unisci(a, c), m.unisci(c, a)
        vero(u1 == u2, "non commutativa: %s / %s" % (u1, u2))
        vero(m.unisci(u1, u1) == u1, "non idempotente")
        vero(m.unisci(u1, a) == u1 and m.unisci(c, u1) == u1, "l'unione non assorbe le copie")


def ns09(b):
    b.prova["giu"] = {"dir": str(b.t / "giu"), "stato": "unreachable"}
    b.metti("la", "2026-11-12_16-00-00", nota("2026-11-12_16-00-00"))
    d = b.giro()
    vero(d["esito"] == "ok", "esito %s" % d)
    vero(d["macchine"]["giu"]["esito"] == "salta", "la macchina giù non è saltata: %s" % d)
    vero(b.byte("qui", "2026-11-12_16-00-00") is not None, "la macchina su non si è sincronizzata")


def ns10(b):
    i = "2026-11-12_17-00-00"
    b.metti("qui", i, nota(i), png=False)
    b.metti("la", i, nota(i))
    b.giro()
    vero(b.byte("qui", i, "finestra.png") == PNG, "png mancante non arrivato")


def ns11(b):
    i, j = "2026-11-12_18-00-00", "2026-11-12_18-30-00"
    b.metti("qui", i, nota(i, stato="presa"))
    b.metti("la", i, nota(i, filo=nota(i)["filo"] + [{"chi": "claude", "quando": "2026-11-12T16:00:00Z", "testo": "a"}]))
    b.metti("la", j, nota(j))
    b.giro()
    prima = {(l, x): (b.byte(l, x), b.ora(l, x)) for l in ("qui", "la") for x in (i, j)}
    time.sleep(0.05)
    d = b.giro()
    m = d["macchine"]["la"]
    vero(m["scaricate"] == m["spinte"] == m["unite"] == 0, "il secondo giro lavora ancora: %s" % m)
    vero({(l, x): (b.byte(l, x), b.ora(l, x)) for l in ("qui", "la") for x in (i, j)} == prima, "il secondo giro ha riscritto")


def ns12(b):
    # il 18/11/2026: le note di qua, coi png, superano il limite di hc su stdin verso una macchina vuota
    b.env["VOLTA_PROVA_LIMITE"] = "30000"
    b.env["VOLTA_PACCO_MAX"] = "20000"
    idents = ["2026-11-18_10-0%d-00" % k for k in range(5)]
    for i in idents:
        b.metti("qui", i, nota(i))
    d = b.giro()
    vero(d["esito"] == "ok", "pacco oltre il limite di hc: %s" % d)
    for i in idents:
        vero(b.byte("la", i) == b.byte("qui", i) and b.byte("la", i, "finestra.png") == PNG, "nota %s non arrivata intera" % i)


def ns13(b):
    # una nota il cui png da solo supera il lotto: parte il testo, senza screenshot, e il giro non fallisce
    b.env["VOLTA_PROVA_LIMITE"] = "30000"
    b.env["VOLTA_PACCO_MAX"] = "20000"
    i = "2026-11-18_11-00-00"
    b.metti("qui", i, nota(i))
    (b.cartella("qui") / i / "finestra.png").write_bytes(PNG * 3)
    d = b.giro()
    vero(d["esito"] == "ok", "nota troppo grande: %s" % d)
    vero(b.byte("la", i) == b.byte("qui", i), "il testo della nota troppo grande non è arrivato")


def ns14(b):
    # 12/12/2026: due note solo di là, il png della seconda cade. Prima la prima, già scaricata, si perdeva
    i, j = "2026-12-12_10-00-00", "2026-12-12_10-30-00"
    b.metti("la", i, nota(i))
    b.metti("la", j, nota(j))
    b.env["VOLTA_PROVA_PNG_ROTTO"] = j
    d = b.giro()
    vero(d["macchine"]["la"]["esito"] == "errore", "il png caduto non dà errore: %s" % d)
    vero(b.byte("qui", i) == b.byte("la", i) and b.byte("qui", i, "finestra.png") == PNG,
         "la nota già scaricata prima dell'errore non è stata scritta")
    vero(b.byte("qui", j) is None, "la nota col png caduto è stata scritta")


def ns15(b):
    m = carica(b)
    app = b.t / "app"
    app.mkdir()
    f = app / "doppioni-scartati.json"
    f.write_text("{}", encoding="utf-8")

    def lato(dopo):
        """Il CODICE di una macchina, con `dopo` che gira subito dopo ogni lettura del file."""
        s = m.locale()
        s["app"] = lambda: str(app)
        leggi = s["doppioni_leggi"]

        def lenta():
            testo = leggi()
            dopo()
            return testo
        s["doppioni_leggi"] = lenta
        return s
    esiti = {}
    fili = [threading.Thread(target=lambda n=n: esiti.update({n: lato(lambda: time.sleep(0.2))["doppioni_scrivi"](
        {"atteso": "{}", "json": '{"%s": 1}' % n})["scritto"]})) for n in ("a|b", "c|d")]
    for x in fili:
        x.start()
    for x in fili:
        x.join()
    vero(sorted(esiti.values()) == [False, True], "due giri insieme scrivono tutti e due, e uno si perde: %s" % esiti)
    vero(esiti[next(iter(json.loads(f.read_text(encoding="utf-8"))))], "nel file c'è la scrittura rifiutata: %s" % esiti)
    f.write_text("{}", encoding="utf-8")
    gesto = lambda: f.write_text('{"gesto|mio": 1}', encoding="utf-8")  # noqa: E731
    d = lato(gesto)["doppioni_scrivi"]({"atteso": "{}", "json": '{"a|b": 1}'})
    vero(d == {"scritto": False} and "gesto|mio" in f.read_text(encoding="utf-8"), "il giro cancella un gesto arrivato in mezzo: %s" % d)
    vero(sorted(x.name for x in app.iterdir()) == [f.name, f.name + ".lock"], "resta un file a metà: %s" % sorted(app.iterdir()))


def ns16(b):
    m = carica(b)
    base = b.t / "note"
    f = base / "n1" / "nota.json"
    f.parent.mkdir(parents=True)
    s = m.locale()
    s["base"] = lambda: str(base)
    leggi, risposta = s["nota_leggi"], '{"risposta": "arrivata adesso"}'

    def lenta(file):
        """La risposta arriva subito dopo la prima lettura."""
        testo = leggi(file)
        f.write_text(risposta, encoding="utf-8")
        return testo
    f.write_text("{}", encoding="utf-8")
    s["nota_leggi"] = lenta
    d = s["scrivi"]([{"id": "n1", "atteso": "{}", "json": '{"giro": 1}'}])
    vero(f.read_text(encoding="utf-8") == risposta, "il giro cancella la risposta arrivata in mezzo: %s" % d)
    vero(d == {"scritte": [], "saltate": ["n1"]}, "la nota non risulta saltata: %s" % d)
    s["nota_leggi"] = leggi
    d = s["scrivi"]([{"id": "n1", "atteso": risposta, "json": '{"giro": 2}'}])
    vero(d == {"scritte": ["n1"], "saltate": []} and "giro" in f.read_text(encoding="utf-8"), "la nota ferma non si scrive: %s" % d)
    vero([x.name for x in f.parent.iterdir()] == ["nota.json"], "resta un file a metà")


def ns17(b):
    b.env.update(VOLTA_PROVA_USCITA="30000", VOLTA_PACCO_MAX="20000")
    grande, dopo, mia, senza = "2026-12-26_10-00-00", "2026-12-26_10-30-00", "2026-12-26_11-00-00", "2026-12-26_09-00-00"
    for i in (grande, dopo, senza):
        b.metti("la", i, nota(i))
    b.metti("qui", mia, nota(mia))
    b.metti("qui", senza, nota(senza), png=False)
    for i in (grande, senza):
        (b.cartella("la") / i / "finestra.png").write_bytes(PNG * 3)
    for passo in ("primo", "secondo"):
        d = b.giro()
        vero(d["esito"] == "ok", "%s giro: uno screenshot troppo grande ferma le note: %s" % (passo, d))
    vero(b.byte("qui", grande) == b.byte("la", grande), "il testo della nota con lo screenshot grande non arriva")
    vero(b.byte("qui", dopo, "finestra.png") == PNG, "la nota dopo quella grande non arriva intera")
    vero(b.byte("la", mia, "finestra.png") == PNG, "la nota di qua non parte")


CASI = {"NS01": ns01, "NS02": ns02, "NS03": ns03, "NS04": ns04, "NS05": ns05, "NS06": ns06,
        "NS07": ns07, "NS08": ns08, "NS09": ns09, "NS10": ns10, "NS11": ns11, "NS12": ns12, "NS13": ns13, "NS14": ns14, "NS15": ns15, "NS16": ns16, "NS17": ns17}

VELENI = [
    ("NS01", "            pacco_qua.append({\"id\": ident, \"atteso\": None, \"json\": b[\"json\"], \"png\": png})",
     "            pass"),
    ("NS01", "        if v.get(\"png\") and not os.path.isfile(p):", "        if False:"),
    ("NS02", "    if pacco_la:\n", "    if False:\n"),
    ("NS03", "    if fili:\n", "    if False:\n"),
    ("NS04", "    if peso(a) != peso(b):", "    if False:"),
    ("NS05", "str(d.get(\"chiusa_quando\") or \"\"), str(d.get(\"stato\") or \"\"))",
     "-len(str(d.get(\"chiusa_quando\") or \"\")), str(d.get(\"stato\") or \"\"))"),
    ("NS06", "        if not uguale() or not _sostituisci(f, v[\"json\"], ancora=uguale):", "        if not _sostituisci(f, v[\"json\"]):"),
    ("NS16", "_sostituisci(f, v[\"json\"], ancora=uguale)", "_sostituisci(f, v[\"json\"])"),
    ("NS07", "        if u != da or png_qua:", "        if True:"),
    ("NS08", "    base, altra = sorted((a, b), key=_canonico)", "    base, altra = a, b"),
    ("NS09", "    if m.get(\"stato\") not in (None, \"connected\"):", "    if False:"),
    ("NS17", "if peso and peso <= PNG_MAX else None", "if peso else None"),
    ("NS10", "        png_qua = png_di_la(ident, b.get(\"png\")) if not a.get(\"png\") else None",
     "        png_qua = None"),
    ("NS11", "        if u != db or png_la:", "        if True:"),
    ("NS12", "        if lotto and peso + n > limite:", "        if False:"),
    ("NS13", "        if n > limite and v.get(\"png\"):", "        if False:"),
    ("NS15", "    if fd is None:\n        return {\"scritto\": False}\n", "    os.close(fd)\n    fd = os.open(os.devnull, os.O_RDONLY)\n"),
    ("NS15", "        if ancora and not ancora():", "        if False:"),
    ("NS14", "    finally:\n        if pacco_qua:\n", "    except BaseException:\n        raise\n    if pacco_qua:\n        if True:\n"),
]


def gira(script, nomi):
    esiti = {}
    for n in nomi:
        b = Banco(script)
        try:
            CASI[n](b)
            esiti[n] = None
        except Exception as e:  # noqa: BLE001 (un caso rosso, qualunque sia il motivo)
            esiti[n] = "%s: %s" % (type(e).__name__, str(e)[:300])
        finally:
            b.chiudi()
    return esiti


def main():
    if "--avvelena" in sys.argv:
        testo = SCRIPT.read_text(encoding="utf-8")
        buchi = 0
        for caso, vecchio, nuovo in VELENI:
            if testo.count(vecchio) != 1:
                print("VELENO %s NON ATTACCA: il testo da rompere c'è %d volte: %s" % (caso, testo.count(vecchio), vecchio[:60]))
                buchi += 1
                continue
            t = Path(tempfile.mkdtemp(prefix="vn-veleno-"))
            # i moduli e i .js accanto (volta_sonda, volta_registro, tetti.js): senza, ogni veleno usciva rosso per l'import
            for vicino in [*SCRIPT.parent.glob("*.py"), *SCRIPT.parent.glob("*.js")]:
                shutil.copy(str(vicino), str(t / vicino.name))
            rotto = t / "volta_note.py"
            rotto.write_text(testo.replace(vecchio, nuovo), encoding="utf-8")
            motivo = gira(rotto, [caso])[caso]
            shutil.rmtree(t, ignore_errors=True)
            if motivo:
                print("VELENO %s ROSSO: %s" % (caso, motivo[:120]))
            else:
                print("VELENO %s VERDE: il caso non vede la rottura: %s" % (caso, vecchio[:60]))
                buchi += 1
        print("veleni: %d/%d rossi" % (len(VELENI) - buchi, len(VELENI)))
        return 1 if buchi else 0
    esiti = gira(SCRIPT, list(CASI))
    for n in CASI:
        print("%s VERDE" % n if not esiti[n] else "%s ROSSO: %s" % (n, esiti[n]))
    rossi = [n for n in CASI if esiti[n]]
    print("volta-note: %d/%d casi verdi" % (len(CASI) - len(rossi), len(CASI)))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
