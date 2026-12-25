#!/usr/bin/env python3
"""Banco di arturo/mods/arturo/volta_davanti.py (la macchina davanti, #5881): due file al posto di due
macchine, un hc finto che esegue in locale il codice mandato con hc exec, l'inattività finta. Niente rete.

  python3 volta/test-volta-davanti.py              DV01-DV10 sullo script vero
  python3 volta/test-volta-davanti.py --avvelena   ogni veleno rompe una copia dello script: il suo caso deve uscire rosso

DV01 la persona tocca l'altra macchina: il giro scrive lo stesso davanti su tutte e due, e leggi dice "altra"
     col nome con cui questa macchina la raggiunge in Herdr
DV02 sulla macchina toccata per ultima leggi dice "qui"
DV03 l'ultimo tocco è di 16 minuti fa: leggi dice "ignota" e chiede di domandare alla persona
DV04 senza il file leggi dice "ignota", senza errori
DV05 una macchina che non sa misurare l'inattività non entra mai, nemmeno se le altre sono ferme da giorni
DV06 unisci() tiene il tocco più recente di ogni host, ed è commutativa e idempotente
DV07 una macchina che Herdr dà irraggiungibile si salta, e il suo ultimo tocco nel file resta
DV08 un secondo giro con le macchine ferme non riscrive i file
DV09 volta.js trova lo script, lo lancia dopo le note e al più una volta al minuto
DV10 lo script non lascia __pycache__ nella cartella del mod (Herdr ricaricherebbe il mod)
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
MOD = QUI.parent / "arturo" / "mods" / "arturo"
SCRIPT = MOD / "volta_davanti.py"
ACCANTO = ("volta_sonda.py", "volta_note.py", "volta_registro.py")

HC_FINTO = r'''
import json, os, subprocess, sys
prova = json.loads(os.environ["VOLTA_PROVA"])
a = sys.argv[1:]
if a[:2] == ["machine", "ls"]:
    print(json.dumps({"machines": [{"name": n, "host": v["host"], "target": n, "state": v.get("stato", "connected")}
                                   for n, v in prova.items()]}))
    sys.exit(0)
assert a[0] == "exec" and a[1] == "--on", a
v = prova[a[2]]
resto = a[3:]
stdin = None
if "-i" in resto:
    resto.remove("-i")
    stdin = sys.stdin.read()
codice = resto[resto.index("-c") + 1]
env = dict(os.environ, VOLTA_DAVANTI=v["file"], VOLTA_HOST=v["host"], VOLTA_NOME=v["nome"],
           VOLTA_TOCCO=v["tocco"], VOLTA_INATTIVA="" if v["tocco"] == "" else "0")
r = subprocess.run([sys.executable, "-c", codice], input=stdin or "", capture_output=True, text=True,
                   encoding="utf-8", env=env)
sys.stdout.write(r.stdout)
sys.stderr.write(r.stderr)
sys.exit(r.returncode)
'''


class Banco:
    """Questa macchina (mini) e una macchina di Herdr (macbook), ognuna col suo file."""

    def __init__(self, script):
        self.script = Path(script)
        self.t = Path(tempfile.mkdtemp(prefix="vd-banco-"))
        (self.t / "hc_finto.py").write_text(HC_FINTO, encoding="utf-8")
        self.adesso = int(time.time())
        self.qui = {"host": "imac", "nome": "iMac", "tocco": self.fa(600), "file": str(self.t / "qui.json")}
        self.altre = {"macbook": {"host": "macbook-air", "nome": "MacBook Air", "tocco": self.fa(5),
                                  "file": str(self.t / "la.json")}}

    def fa(self, secondi):
        """L'ora di un tocco di `secondi` fa; "" = la macchina non sa misurare."""
        return "" if secondi is None else str(self.adesso - secondi)

    def env(self, **piu):
        e = dict(os.environ, VOLTA_HC=json.dumps([sys.executable, str(self.t / "hc_finto.py")]),
                 VOLTA_PROVA=json.dumps(self.altre), VOLTA_DAVANTI=self.qui["file"], VOLTA_HOST=self.qui["host"],
                 VOLTA_NOME=self.qui["nome"], VOLTA_TOCCO=self.qui["tocco"],
                 VOLTA_INATTIVA="" if self.qui["tocco"] == "" else "0",
                 CLAUDE_CONFIG_DIR=str(self.t / "casa"), PYTHONIOENCODING="utf-8")  # lancia() legge UTF-8, Windows scrive cp1252
        e.update(piu)
        return e

    def lancia(self, *argv, **env):
        r = subprocess.run([sys.executable, str(self.script), *argv], capture_output=True, text=True,
                           encoding="utf-8", env=self.env(**env), timeout=60)
        return r

    def giro(self):
        r = self.lancia("giro")
        return json.loads(r.stdout.strip().splitlines()[-1])

    def leggi(self, **env):
        r = self.lancia("leggi", "--json", **env)
        vero(r.returncode == 0, "leggi esce %d: %s" % (r.returncode, r.stderr[-200:]))
        return json.loads(r.stdout.strip().splitlines()[-1])

    def file(self, quale):
        p = Path(self.qui["file"] if quale == "qui" else self.altre["macbook"]["file"])
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def chiudi(self):
        shutil.rmtree(self.t, ignore_errors=True)


def vero(cond, motivo):
    if not cond:
        raise AssertionError(motivo)


def dv01(b):
    d = b.giro()
    vero(d["esito"] == "ok", "esito %s" % d)
    for lato in ("qui", "la"):
        f = b.file(lato)
        vero(f and f["davanti"]["host"] == "macbook-air", "%s: davanti %s" % (lato, f and f["davanti"]))
        vero(set(f["macchine"]) == {"imac", "macbook-air"}, "%s: macchine %s" % (lato, f and f["macchine"]))
    r = b.leggi()
    vero(r["esito"] == "altra" and r["hc"] == "macbook" and r["macchina"] == "MacBook Air", "leggi %s" % r)


def dv02(b):
    b.qui["tocco"], b.altre["macbook"]["tocco"] = b.fa(3), b.fa(900)
    b.giro()
    r = b.leggi()
    vero(r["esito"] == "qui" and r["macchina"] == "iMac", "leggi %s" % r)


def dv03(b):
    b.giro()
    r = b.leggi(VOLTA_ADESSO=str(time.time() + 16 * 60))
    vero(r["esito"] == "ignota" and "oltre" in r["perche"], "leggi %s" % r)
    r = b.leggi(VOLTA_ADESSO=str(time.time() + 14 * 60))
    vero(r["esito"] == "altra", "a 14 minuti il tocco vale ancora: %s" % r)


def dv04(b):
    r = b.leggi()
    vero(r["esito"] == "ignota" and "nessun file" in r["perche"], "leggi %s" % r)
    riga = b.lancia("leggi").stdout
    vero("Chiedi una volta" in riga, "la riga senza file non dice di chiedere: %s" % riga)


def dv05(b):
    b.qui["tocco"] = b.fa(200000)
    b.altre["macbook"]["tocco"] = b.fa(None)
    b.giro()
    f = b.file("qui")
    vero("macbook-air" not in f["macchine"], "una macchina senza misura è entrata: %s" % f["macchine"])
    vero(f["davanti"]["host"] == "imac", "davanti %s" % f["davanti"])


def dv06(b):
    spec = importlib.util.spec_from_file_location("vd_dv06", str(b.script))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    u = m.locale()["unisci"]
    a = {"macchine": {"x": {"nome": "X", "tocco": 100.0}, "y": {"nome": "Y", "tocco": 50.0}}}
    c = {"macchine": {"x": {"nome": "X", "tocco": 90.0}, "y": {"nome": "Y", "tocco": 70.0}, "z": {"nome": "Z", "tocco": 1.0}}}
    ab, ba = u(a, c), u(c, a)
    vero(ab == ba, "non commutativa: %s / %s" % (ab, ba))
    vero(u(ab, ab) == ab and u(ab, a) == ab, "non idempotente")
    vero({k: v["tocco"] for k, v in ab["macchine"].items()} == {"x": 100.0, "y": 70.0, "z": 1.0}, "tocchi %s" % ab)
    vero(ab["davanti"]["host"] == "x", "davanti %s" % ab["davanti"])


def dv07(b):
    b.giro()
    tocco = b.file("qui")["macchine"]["macbook-air"]["tocco"]
    b.altre["macbook"]["stato"] = "unreachable"
    b.altre["macbook"]["tocco"] = b.fa(1)
    d = b.giro()
    vero(d["macchine"]["macbook"]["esito"] == "salta", "la macchina giù non è saltata: %s" % d)
    f = b.file("qui")
    vero(f["macchine"].get("macbook-air", {}).get("tocco") == tocco, "il tocco della macchina giù è cambiato: %s" % f)


def dv08(b):
    b.giro()
    prima = {l: (Path(p).read_bytes(), Path(p).stat().st_mtime_ns)
             for l, p in (("qui", b.qui["file"]), ("la", b.altre["macbook"]["file"]))}
    time.sleep(1.1)
    b.giro()  # macchine ferme: l'inattività cresce, il tocco resta lo stesso
    dopo = {l: (Path(p).read_bytes(), Path(p).stat().st_mtime_ns)
            for l, p in (("qui", b.qui["file"]), ("la", b.altre["macbook"]["file"]))}
    vero(dopo == prima, "il secondo giro ha riscritto: %s" % [l for l in prima if prima[l] != dopo[l]])


def dv09(b):
    vj = (MOD / "volta.js").read_text(encoding="utf-8")
    for pezzo in ("this.davantiScript = await esiste(`${appHome()}/mods/arturo/volta_davanti.py`);",
                  '"giro", "--scrivi", `${cacheVolta("volta-davanti")}/stato.json`]',
                  "      this.sincronizzaNote(cx);\n      this.giraDavanti(cx);",
                  "Date.now() - this.davantiUltimo < DAVANTI_MS) return;",
                  "const DAVANTI_MS = 60000;"):
        vero(pezzo in vj, "volta.js non lancia più il giro della macchina davanti: manca %r" % pezzo[:60])


def dv10(b):
    copia = b.t / "mod"
    copia.mkdir()
    for nome in ACCANTO:
        shutil.copyfile(MOD / nome, copia / nome)
    shutil.copyfile(b.script, copia / "volta_davanti.py")
    env = {k: v for k, v in b.env().items() if k != "PYTHONDONTWRITEBYTECODE"}
    subprocess.run([sys.executable, "volta_davanti.py", "leggi"], cwd=copia, capture_output=True, text=True,
                   timeout=60, env=env)
    vero(not (copia / "__pycache__").exists(), "volta_davanti.py lascia __pycache__ nella cartella del mod")


CASI = {"DV01": dv01, "DV02": dv02, "DV03": dv03, "DV04": dv04, "DV05": dv05, "DV06": dv06, "DV07": dv07,
        "DV08": dv08, "DV09": dv09, "DV10": dv10}

VELENI = [
    ("DV01", "            la = Remota(m[\"nome\"], entro).chiama(\"unisci\", stdin=json.dumps(doc))\n            doc = qui[\"unisci_qui\"](la)",
     "            la = None"),
    ("DV01", "            return m.get(\"name\") or m.get(\"target\")", "            return None"),
    ("DV02", "    if top[\"host\"] == qui[\"host\"]():", "    if False:"),
    ("DV03", "    if eta > FRESCO_S:", "    if False:"),
    ("DV04", "    if d is None:\n        return {\"esito\": \"ignota\"",
     "    if d is None:\n        d = {\"macchine\": {}}\n    if False:\n        return {\"esito\": \"ignota\""),
    ("DV05", "    if s is None or s < 0:\n        return None", "    if s is None or s < 0:\n        s = 0"),
    ("DV06", "            if ora is None or (v[\"tocco\"], str(v.get(\"nome\") or \"\")) > (ora[\"tocco\"], str(ora.get(\"nome\") or \"\")):",
     "            if True:"),
    ("DV07", "        if m.get(\"stato\") not in (None, \"connected\"):", "        if False:"),
    ("DV08", "    if prima is None or tolto(prima) != tolto(d):", "    if True:"),
    ("DV10", "sys.dont_write_bytecode = True\n", "\n"),
]


def copia_mod():
    """Una copia dell'intera cartella del mod, dove un veleno rompe volta_davanti.py senza toccare l'originale."""
    t = Path(tempfile.mkdtemp(prefix="vd-veleno-"))
    shutil.copytree(MOD, t, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    return t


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
        # a vuoto (#6112): la copia senza veleno deve essere verde, se no ogni veleno è rosso per la copia rotta.
        # Fino al 19/11/2026 la copia aveva tre file e la sonda non trovava sessioni.js (i tetti, oggi in tetti.js): rossi tutti, nessuno vero.
        t = copia_mod()
        vuoto = {k: v for k, v in gira(t / "volta_davanti.py", list(CASI)).items() if v}
        shutil.rmtree(t, ignore_errors=True)
        if vuoto:
            for k, v in vuoto.items():
                print("COPIA ROTTA %s rosso senza veleno: %s" % (k, v[:120]))
            print("veleni: non provati, la copia del mod senza veleno è rossa")
            return 1
        buchi = 0
        for caso, vecchio, nuovo in VELENI:
            if testo.count(vecchio) != 1:
                print("VELENO %s NON ATTACCA: il testo da rompere c'è %d volte: %s" % (caso, testo.count(vecchio), vecchio[:60]))
                buchi += 1
                continue
            t = copia_mod()
            rotto = t / "volta_davanti.py"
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
    # i veleni senza testo da rompere si vedono a ogni giro, non solo con --avvelena (#6112)
    testo = SCRIPT.read_text(encoding="utf-8")
    for caso, vecchio, _ in VELENI:
        if testo.count(vecchio) != 1 and not esiti.get(caso):
            esiti[caso] = "veleno senza testo da rompere: %r c'è %d volte" % (vecchio[:60], testo.count(vecchio))
    for n in CASI:
        print("%s VERDE" % n if not esiti[n] else "%s ROSSO: %s" % (n, esiti[n]))
    rossi = [n for n in CASI if esiti[n]]
    print("volta-davanti: %d/%d casi verdi" % (len(CASI) - len(rossi), len(CASI)))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
