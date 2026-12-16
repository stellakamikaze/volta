#!/usr/bin/env python3
"""Lancia più banchi insieme, uno per processore, e fallisce se uno resta rosso (16/12/2026).

  python3 volta/insieme.py [--lavori N] <<'BANCHI'
  python3 volta/test-volta-mod.py --parte 1/3
  bash volta/test-volta-sync.sh
  BANCHI

Un comando per riga, i più lunghi per primi; le righe vuote e quelle che cominciano con # non contano. Nella CI di
Volta i banchi del Mac giravano in fila: 5 minuti su un computer con tre processori.
Un banco rosso si ripete da solo, a macchina libera: se passa esce INSTABILE e non fa rosso, se cade di nuovo è rosso.
Exit 0 tutti verdi, 1 almeno un rosso, 2 nessun comando. Banco: PB27 di test-volta-pubblica.py.
"""
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

TETTO = 1200  # secondi: un banco appeso non tiene fermo il giro


def gira(riga: str) -> tuple:
    """(rc, secondi, uscita) di un comando."""
    inizio = time.time()
    argv = shlex.split(riga)
    if argv[0] == "python3":
        argv[0] = sys.executable
    try:
        r = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TETTO)
        return r.returncode, time.time() - inizio, r.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        return 124, time.time() - inizio, (e.stdout or b"").decode("utf-8", "replace") + f"\nfermato dopo {TETTO} s"
    except OSError as e:
        return 127, time.time() - inizio, str(e)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--lavori", type=int, default=0, help="quanti insieme (0: uno per processore, fino a 8)")
    a = p.parse_args()
    for flusso in (sys.stdout, sys.stderr):
        flusso.reconfigure(encoding="utf-8", errors="replace")
    righe = [r.strip() for r in sys.stdin.read().splitlines() if r.strip() and not r.strip().startswith("#")]
    if not righe:
        print("ROSSO insieme: nessun comando da lanciare")
        return 2
    quanti = a.lavori or max(1, min(8, os.cpu_count() or 1))
    voce = threading.Lock()
    inizio = time.time()

    def uno(riga: str) -> tuple:
        rc, secondi, uscita = gira(riga)
        with voce:  # l'uscita di un banco resta intera
            print(f"=== {'VERDE' if rc == 0 else f'ROSSO rc {rc}'} · {secondi:.0f} s · {riga}\n{uscita.rstrip()}", flush=True)
        return riga, rc

    with ThreadPoolExecutor(quanti) as pool:
        rossi = [riga for riga, rc in pool.map(uno, righe) if rc != 0]
    fermi = []
    for riga in rossi:
        print(f"=== di nuovo, da solo: {riga}", flush=True)
        if uno(riga)[1] == 0:
            print(f"INSTABILE {riga}: rosso insieme agli altri, verde da solo")
        else:
            fermi.append(riga)
    print(f"insieme: {len(righe) - len(fermi)}/{len(righe)} banchi verdi in {time.time() - inizio:.0f} s, {quanti} alla volta"
          + "".join(f"\nROSSO {r}" for r in fermi))
    return 1 if fermi else 0


if __name__ == "__main__":
    sys.exit(main())
