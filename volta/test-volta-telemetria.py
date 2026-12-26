#!/usr/bin/env python3
"""Banco di arturo/mods/arturo/volta_telemetria.py e uso.js (i dati d'uso di Volta, #7503): un server HTTP finto in locale,
una cartella di Volta di prova. Mai il server vero.

  python3 volta/test-volta-telemetria.py              TL01-TL11
  python3 volta/test-volta-telemetria.py --avvelena   ogni veleno rompe una copia del mod: il suo caso deve uscire rosso

TL01 senza una risposta, e dopo un no, un giro con gesti non manda niente e non scrive né id né giorni
TL02 dopo un sì il giorno finito parte una volta, coi soli campi previsti; oggi resta sul computer
TL03 un giorno senza gesti e senza persona davanti non nasce; con la persona davanti sì, coi gesti in fascia "0"
TL04 server giù: il giorno resta in coda e il rapporto dopo è identico; un 400 lo toglie
TL05 nomi di progetti, macchine e percorsi passati come funzioni non escono
TL06 spegnere cancella id e coda e chiede al server di dimenticare; se il server è giù ci riprova al giro dopo
TL07 una finestra di prova (HERDR_APP_HOME sua, o HOME temporanea) senza indirizzo scelto a mano non ha un server
TL08 DO_NOT_TRACK e VOLTA_TELEMETRIA=0 fermano segno e invio, e la domanda non compare
TL09 `arturo`: no se manca il programma (anche col file `radice` rimasto), manda, tace, non-so con un Arturo vecchio
TL10 comandi.js e uso.js con node: le parti sono quelle dello script, un comando di servizio non è un gesto, giroDaFare
TL11 un no arrivato mentre un rapporto è in viaggio: il server riceve la cancellazione anche dopo quel rapporto, e
     arrivato prima dell'invio non parte niente (#7885)
"""
from __future__ import annotations

import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CAMPI = {"installazione", "giorno", "consenso", "app", "mod", "sistema", "arturo", "gesti", "funzioni"}


class Banco:
    def __init__(self, arturo: Path):
        self.t = Path(tempfile.mkdtemp(prefix="vt-banco-"))
        self.arrivati, self.esito, self.durante = [], 200, None
        banco = self

        class Gestore(http.server.BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                banco.arrivati.append((self.path, json.loads(self.rfile.read(int(self.headers["content-length"])))))
                if banco.durante:  # un altro processo che lavora mentre la richiesta è in viaggio
                    banco.durante(self.path)
                self.send_response(banco.esito)
                self.end_headers()

            def log_message(self, *_):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestore)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.app = self.t / "herdr-app"
        self.app.mkdir()
        self.script = arturo / "mods" / "arturo" / "volta_telemetria.py"
        finto = self.t / "app.py"
        finto.write_text("print('herdr-app 0.1.20.1824')\n", encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if k not in ("DO_NOT_TRACK", "VOLTA_TELEMETRIA")}
        self.env.update(HOME=str(self.t), USERPROFILE=str(self.t), HERDR_APP_HOME=str(self.app), VOLTA_INATTIVA="9999",
                        VOLTA_HERDR_APP=json.dumps([sys.executable, str(finto)]), VOLTA_OGGI="2026-12-20",
                        VOLTA_TELEMETRIA_URL="http://127.0.0.1:%d" % self.server.server_port)

    def __call__(self, *args, **env):
        r = subprocess.run([sys.executable, str(self.script), *args], capture_output=True, text=True, encoding="utf-8",
                           env={**self.env, **env}, timeout=30)
        assert r.returncode == 0, "lo script esce %d: %s" % (r.returncode, (r.stderr or r.stdout)[-300:])
        return json.loads(r.stdout.splitlines()[-1])

    def file(self) -> dict:
        f = self.app / "volta-telemetria.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

    def chiudi(self):
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.t, ignore_errors=True)


DOMANI = {"VOLTA_OGGI": "2026-12-21"}


def tl01(b, _a):
    assert b("giro", "--gesti", "3", "--davanti", VOLTA_INATTIVA="0")["chiedere"] is True, "la domanda non risulta da fare"
    b("chiesta")
    assert b("stato")["chiedere"] is False, "la domanda torna da sola"
    b("no")
    b("giro", "--gesti", "3", **DOMANI)
    assert not b.arrivati and not {"id", "giorni"} & set(b.file()), "senza un sì esce o resta qualcosa: %s" % b.file()


def tl02(b, _a):
    b("si")
    b("giro", "--gesti", "4", "--funzioni", "sessione,coda")
    b("giro", "--gesti", "3", "--funzioni", "note")
    assert not b.arrivati, "il giorno di oggi parte prima di finire"
    b("giro", **DOMANI)
    b("giro", **DOMANI)
    assert len(b.arrivati) == 1 and b.arrivati[0][0] == "/v1/volta", "il giorno finito parte %d volte" % len(b.arrivati)
    c = b.arrivati[0][1]
    assert set(c) == CAMPI, "i campi non sono quelli previsti: %s" % sorted(c)
    assert (c["giorno"], c["gesti"], c["funzioni"], c["app"], c["consenso"]) == ("2026-12-20", "6-20", ["coda", "note", "sessione"], "0.1.20.1824", 1), c
    assert b("mostra")["ultimo"] == c, "mostra non fa vedere ciò che è partito"


def tl03(b, _a):
    b("si")
    b("giro", "--davanti")
    b("giro", VOLTA_INATTIVA="0")
    assert not b.file()["giorni"], "una finestra lasciata aperta vale un giorno d'uso"
    assert b("giro", "--davanti", VOLTA_INATTIVA="10")["oggi"] is True, "la persona davanti non vale un giorno d'uso"
    b("giro", **DOMANI)
    assert b.arrivati[0][1]["gesti"] == "0", b.arrivati


def tl04(b, _a):
    b("si")
    b("giro", "--gesti", "1")
    b.esito = 503
    b("giro", **DOMANI)
    b("giro", **DOMANI)
    assert len(b.arrivati) == 2 and b.arrivati[0] == b.arrivati[1], "il reinvio cambia: %s" % b.arrivati
    assert "2026-12-20" in b.file()["giorni"], "col server giù il giorno si perde"
    b.esito = 400
    b("giro", **DOMANI)
    assert not b.file()["giorni"], "un giorno rifiutato resta in coda per sempre"


def tl05(b, _a):
    b("si")
    b("giro", "--gesti", "2", "--funzioni", "progetto-rossi,/Users/rossi/lavoro,sessione")
    assert "rossi" not in json.dumps(b.file()), "un nome resta sul computer: %s" % b.file()
    b("giro", **DOMANI)
    assert "rossi" not in json.dumps([b.arrivati, b.file()]), "un nome esce o resta: %s" % b.arrivati
    assert b.arrivati[0][1]["funzioni"] == ["sessione"], b.arrivati


def tl06(b, _a):
    b("si")
    b("giro", "--gesti", "1")
    ident = b.file()["id"]
    b.esito = 503
    assert b("no")["cancellazione"] == "in attesa", "una cancellazione fallita passa per fatta"
    assert not {"id", "giorni"} & set(b.file()), "spegnere lascia id o coda"
    b.esito = 200
    assert b("giro", **DOMANI)["cancellazione"] == "", "la cancellazione non si riprova"
    assert b.arrivati == [("/v1/dimentica", {"installazione": ident})] * 2, b.arrivati
    assert ident not in json.dumps(b.file()), "l'id resta dopo la conferma"
    b("si")
    assert b.file()["id"] != ident, "un nuovo sì riusa l'id cancellato"


def tl07(b, _a):
    codice = "import sys; sys.path.insert(0, sys.argv[1]); import volta_telemetria as v; print(repr(v.server()))"
    def server(**env):
        e = {k: v for k, v in {**b.env, **env}.items() if k != "VOLTA_TELEMETRIA_URL" and v is not None}
        return subprocess.run([sys.executable, "-c", codice, str(b.script.parent)], capture_output=True, text=True, env=e, timeout=30).stdout.strip()
    vera = {"HOME": os.path.expanduser("~"), "USERPROFILE": os.path.expanduser("~")}
    assert server(**vera) == "''", "una finestra di prova con la HOME vera raggiunge il server vero"
    assert server(HERDR_APP_HOME=None) == "''", "una HOME temporanea raggiunge il server vero"
    if Path(tempfile.gettempdir()).resolve() not in Path.home().resolve().parents:
        assert server(HERDR_APP_HOME=None, **vera) == "'https://arturo-dati.stellakamikaze.org'", "la finestra vera non ha un server"


def tl08(b, _a):
    for v in ({"DO_NOT_TRACK": "1"}, {"VOLTA_TELEMETRIA": "0"}):
        assert b("stato", **v)["chiedere"] is False, "la domanda compare con %s" % v
    b("si")
    b("giro", "--gesti", "1")
    b("giro", "--gesti", "1", **DOMANI, DO_NOT_TRACK="1")
    assert not b.arrivati and list(b.file()["giorni"]) == ["2026-12-20"], "DO_NOT_TRACK non ferma segno e invio"


def tl09(b, _a):
    b("si")
    dice = lambda giorno: b("giro", "--gesti", "1", VOLTA_OGGI=giorno) and b.file()["giorni"][giorno]["arturo"]  # noqa: E731
    radice = b.t / "arturo"
    (b.t / ".claude" / "arturo").mkdir(parents=True)
    (b.t / ".claude" / "arturo" / "radice").write_text(str(radice), encoding="utf-8")
    assert dice("2026-12-10") == "no", "un Arturo tolto risulta presente"
    (radice / "bin").mkdir(parents=True)
    for giorno, corpo, atteso in (("2026-12-11", "print('{\"accesa\": true}')", "manda"), ("2026-12-12", "print('{\"accesa\": false}')", "tace"),
                                  ("2026-12-13", "raise SystemExit(2)", "non-so")):
        (radice / "bin" / "arturo").write_text(corpo + "\n", encoding="utf-8")
        assert dice(giorno) == atteso, "arturo non dice %s" % atteso


PROVA_JS = r"""
import { pathToFileURL } from "node:url";
const m = await import(pathToFileURL(process.argv[1] + "/comandi.mjs")), u = await import(pathToFileURL(process.argv[1] + "/uso.mjs"));
const parte = (c) => m.parteUso(m.instrada(c).verbo);
const base = { ora: 1e9, nato: 0, ultimo: 1e9 - 7e5, gesti: 0, segnato: false, davanti: false, si: true };
console.log(JSON.stringify({
  parti: ["apri", "nuova", "compito", "coda", "checklist", "nota", "volta-spostatutto", "doppioni", "chiedi", "skill", "settimana", "guida"].map(parte),
  servizio: ["ci-sei", "rileggiprogetti", "versione", "dati-uso", "unisciprova-0061-0062", "scheda-aperta-3", "boh"].map(parte), muto: parte("muto"),
  giro: [u.giroDaFare(base), u.giroDaFare({ ...base, gesti: 1 }), u.giroDaFare({ ...base, davanti: true }), u.giroDaFare({ ...base, davanti: true, segnato: true }),
    u.giroDaFare({ ...base, gesti: 1, si: false }), u.giroDaFare({ ...base, ultimo: 0 }), u.giroDaFare({ ...base, ultimo: 0, nato: 1e9 - 1000 })] }));
"""


def tl10(b, a):
    mod = a / "mods" / "arturo"
    node = shutil.which("node")
    assert node, "manca node"
    shutil.copyfile(mod / "comandi.js", b.t / "comandi.mjs")
    uso = re.sub(r"^import .*$", "", (mod / "uso.js").read_text(encoding="utf-8"), flags=re.M)
    (b.t / "uso.mjs").write_text(uso, encoding="utf-8")
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_JS, "--", str(b.t)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-300:]
    d = json.loads(r.stdout)
    elenco = re.search(r"FUNZIONI = \((.*?)\)", (mod / "volta_telemetria.py").read_text(encoding="utf-8"), re.S).group(1)
    assert sorted(d["parti"]) == re.findall(r'"([a-z]+)"', elenco), "le parti di comandi.js non sono quelle dello script: %s" % d["parti"]
    assert d["servizio"] == [False] * 7 and d["muto"] is None, "un comando di servizio vale un gesto: %s" % d
    assert d["giro"] == [False, True, True, False, False, True, False], "giroDaFare: %s" % d["giro"]
    for f, pezzo in (("volta.js", "giroUso(this.py)"), ("barra.js", "if (parte !== false) contaUso(parte);"), ("vista.js", 'contaUso("sessione");'),
                     ("comuni.js", 'run("arturo.dati-uso")'), ("main.js", "datiuso: DatiUso"), ("uso.js", "!window()?.active) return;")):
        assert pezzo in (mod / f).read_text(encoding="utf-8"), "%s non ha più: %s" % (f, pezzo)


def tl11(b, _a):
    def spegni(rotta):
        def fai(arrivata):
            if arrivata == rotta:
                b.durante = None
                b("no")
        return fai
    b("si")
    b("giro", "--gesti", "1")
    ident = b.file()["id"]
    b.durante = spegni("/v1/volta")
    b("giro", **DOMANI)
    assert [r for r, _ in b.arrivati] == ["/v1/volta", "/v1/dimentica", "/v1/dimentica"], "dopo il rapporto in ritardo nessuno lo cancella: %s" % b.arrivati
    assert b.arrivati[-1][1] == {"installazione": ident} and ident not in json.dumps(b.file()), "resta l'id: %s" % b.file()
    # il no arriva prima dell'invio, mentre il giro ripete una cancellazione vecchia
    b("si")
    b("giro", "--gesti", "1")
    f = b.app / "volta-telemetria.json"
    f.write_text(json.dumps({**b.file(), "da_cancellare": ["vecchio"]}), encoding="utf-8")
    b.arrivati.clear()
    b.durante = spegni("/v1/dimentica")
    b("giro", **DOMANI)
    assert not [r for r, _ in b.arrivati if r == "/v1/volta"], "un rapporto parte dopo il no: %s" % b.arrivati


CASI = {"TL%02d" % i: f for i, f in enumerate((tl01, tl02, tl03, tl04, tl05, tl06, tl07, tl08, tl09, tl10, tl11), 1)}
T = "mods/arturo/volta_telemetria.py"
VELENI = (
    # due controlli, prima e dopo il lucchetto: il veleno li toglie tutti e due
    ("TL01", T, 'get("risposta") != "si"', 'get("risposta") == "mai"'),
    ("TL02", T, "        if giorno >= oggi():\n            continue\n", ""),
    ("TL03", T, "not (finestra and davanti())", "not finestra"),
    ("TL04", T, "if esito != 400 and not 200 <= esito < 300:", "if False:"),
    ("TL05", T, "[f for f in FUNZIONI if f in g[\"funzioni\"] or f in funzioni]", "sorted({*g[\"funzioni\"], *funzioni})"),
    ("TL06", T, 'if in_attesa:\n            nuovo["da_cancellare"] = in_attesa', "if False:\n            pass"),
    ("TL07", T, '("" if di_prova() else URL)', "URL"),
    ("TL08", T, "            if not spenta():\n", "            if True:\n"),
    ("TL09", T, "if not programma or not programma.is_file():", "if not programma:"),
    ("TL11", T, "        if tardi:\n            cancella(s[\"id\"])\n            return\n", ""),
    ("TL11", T, "        if leggi().get(\"id\") != s[\"id\"]:  # un no arrivato intanto\n            return\n", ""),
    ("TL10", "mods/arturo/comandi.js", 'verbo.endsWith("-prova")', "false"),
)


def prova(nome: str, arturo: Path) -> str | None:
    b = Banco(arturo)
    try:
        CASI[nome](b, arturo)
        return None
    except (AssertionError, KeyError, IndexError, ValueError, subprocess.SubprocessError) as e:
        return "%s %s" % (nome, str(e)[:400] or type(e).__name__)
    finally:
        b.chiudi()


def avvelena() -> int:
    male = 0
    for nome, file, vecchio, nuovo in VELENI:
        with tempfile.TemporaryDirectory(prefix="vt-veleno-") as t:
            copia = Path(t) / "arturo"
            shutil.copytree(RADICE / "arturo", copia, ignore=shutil.ignore_patterns("fonts", "img", "volta-core", "themes"))
            f = copia / file
            testo = f.read_text(encoding="utf-8")
            if vecchio not in testo:
                print("VELENO SENZA TESTO", nome)
                male += 1
                continue
            f.write_text(testo.replace(vecchio, nuovo), encoding="utf-8")
            if prova(nome, copia) is None:
                print("VELENO NON VISTO", nome)
                male += 1
    print("veleni visti: %d/%d" % (len(VELENI) - male, len(VELENI)))
    return 1 if male else 0


def main() -> int:
    if "--avvelena" in sys.argv:
        return avvelena()
    rossi = [r for r in (prova(n, RADICE / "arturo") for n in CASI) if r]
    for r in rossi:
        print("ROSSO", r)
    print("volta-telemetria: %d/%d casi verdi" % (len(CASI) - len(rossi), len(CASI)))
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main())
