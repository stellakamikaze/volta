#!/usr/bin/env python3
"""Il sonno del Mac in una finestra di prova (#6107): la Volta di prova e la sua sonda si fermano con SIGSTOP
per 150 s mentre un giro è in corso, come un portatile col coperchio chiuso, poi ripartono.

  python3 volta/sonno-dal-vero.py rotto|corretto [...]   una corsa per parola; "rotto" spegne nel mod di prova il conto del sonno

Attesi: rotto -> il registro della prova scrive "giro appeso"; corretto -> scrive "sonno" e nessun "giro appeso".
Il 21/11/2026 due corse per parola sul Mac fisso hanno dato questo. Il giro fermato esce con "errore": con SIGSTOP
l'orologio di exec va avanti e il tetto scade, nel sonno vero no. Ogni corsa dura quattro minuti e pulisce da sé.
"""
import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

spec = importlib.util.spec_from_file_location("pdv", Path(__file__).resolve().parent / "prova-dal-vero.py")
pdv = importlib.util.module_from_spec(spec)
sys.modules["pdv"] = pdv
spec.loader.exec_module(pdv)

FERMO = 150
VELENO = ("SONNO", "sessioni.js", "ora - prima > passo + SONNO_MS ? ora - prima - passo : 0);", "ora - prima > passo + SONNO_MS ? 0 : 0);", "")


def eventi(c):
    righe = []
    for f in sorted((Path(c["casa"]) / "cache" / "volta-registro").glob("eventi-*.jsonl")):
        for r in f.read_text(errors="replace").splitlines():
            try:
                righe.append(json.loads(r))
            except ValueError:
                pass
    return righe


def sonde(c):
    out = subprocess.run(["pgrep", "-f", str(Path(c["finti"]) / "sonda-finta.py")], capture_output=True, text=True).stdout.split()
    return [int(p) for p in out]


def corsa(modo):
    fatto = {"modo": modo}
    fermati = []
    try:
        c = pdv.prepara("build")
        if modo == "rotto":
            pdv.avvelena_mod(c, VELENO)
        # la sonda finta dell'elenco dura 7 s: così un giro è in corso quasi sempre
        sf = Path(c["finti"]) / "sonda-finta.py"
        t = sf.read_text(encoding="utf-8")
        segno = "QUI = Path(__file__).resolve().parent\n"
        assert t.count(segno) == 1
        sf.write_text(t.replace(segno, segno + 'if "volta" in sys.argv[1:4]:\n    time.sleep(7)\n'), encoding="utf-8")
        c = pdv.lancia()
        pid = c["pid"]
        fine = time.time() + 60
        while time.time() < fine and not sonde(c):
            time.sleep(0.3)
        if not sonde(c):
            raise pdv.Errore("nessun giro della sonda finta in 60 s")
        time.sleep(1)
        fermati.extend([pid, *sonde(c)])
        for p in fermati:
            try:
                os.kill(p, signal.SIGSTOP)
            except OSError:
                pass
        fatto["fermo_dalle"] = time.strftime("%H:%M:%S")
        fatto["sonde_ferme"] = len(fermati) - 1
        time.sleep(FERMO)
        for p in fermati:
            try:
                os.kill(p, signal.SIGCONT)
            except OSError:
                pass
        fatto["ripartito_alle"] = time.strftime("%H:%M:%S")
        massimo = 0
        fine = time.time() + 75   # il registro va su disco ogni 30 s
        while time.time() < fine:
            massimo = max(massimo, len(sonde(c)))
            time.sleep(0.5)
        fatto["sonde_insieme_dopo"] = massimo
        ev = eventi(c)
        fatto["giro_appeso"] = [(e["ora"][11:19], e.get("ms"), e.get("livello")) for e in ev if e["evento"] == "giro appeso"]
        fatto["sonno"] = [(e["ora"][11:19], e.get("ms")) for e in ev if e["evento"] == "sonno"]
        fatto["giri_finestra"] = [(e["ora"][11:19], e.get("ms"), e.get("esito")) for e in ev if e["evento"] == "giro" and e.get("fonte") == "finestra"][-8:]
    except Exception as e:  # noqa: BLE001
        fatto["errore"] = "%s: %s" % (type(e).__name__, e)
    except KeyboardInterrupt as e:
        # SIGTERM o Ctrl-C: la riga della corsa esce lo stesso, con i resti di chiudi, e le parole dopo saltano
        fatto["interrotto"] = str(e) or "SIGINT"
    finally:
        # un SIGTERM durante il fermo non lascia la finestra e le sonde ferme: chiudi le trova vive
        for p in fermati:
            try:
                os.kill(p, signal.SIGCONT)
            except OSError:
                pass
        fatto["resti"] = pdv.chiudi()
    return fatto


# SIGTERM (un kill, il tetto di chi lancia) diventa KeyboardInterrupt, come in prova-dal-vero.py: il finally
# di corsa pulisce. Senza, Python usciva senza pulire e la corsa dopo trovava "c'è già una corsa".
signal.signal(signal.SIGTERM, pdv._segnale)
for modo in sys.argv[1:]:
    esito = corsa(modo)
    print(json.dumps(esito, ensure_ascii=False), flush=True)
    if "interrotto" in esito:
        sys.exit(130)
