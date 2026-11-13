#!/usr/bin/env python3
"""Porta subito l'ultima versione del mod su ogni Volta della rete, poi dice cosa gira su ognuna.

  python3 volta/dirama.py [--solo NOME] [--json]

Dopo una prova pubblicata sul ramo `volta` non si aspetta il controllo orario (Federico, 12/11/2026: "ogni
volta che facciamo dei test, diramali a tutti i volta della rete"). Le macchine sono questa più quelle di
`hc machine ls`; su ognuna gira `volta_mod.py controlla --forza`, che non aspetta le ore di un mod
installato a mano. Uno script di prima non conosce --forza: allora il programma scarica il ramo con lo
`scarica()` di quello script, installa da lì (arriva anche lo script nuovo) e rilancia il controllo forzato.
Una macchina che non risponde si dice e non ferma le altre. Exit 0 se tutte le macchine raggiunte hanno lo
stesso commit, 1 altrimenti, 2 se una non risponde.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

# Il programma che gira su ogni macchina, passato a Python su stdin: niente file da copiare prima.
PROGRAMMA = r'''
import importlib.util, json, os, subprocess, sys
from pathlib import Path
app = Path(os.environ.get("HERDR_APP_HOME") or Path.home() / ".config" / "herdr-app")
vm = app / "volta_mod.py"
def lancia(*a):
    r = subprocess.run([sys.executable, str(vm), *a], capture_output=True, text=True, timeout=500)
    return r.returncode, (r.stdout + r.stderr).strip()
if not vm.is_file():
    print(json.dumps({"errore": "volta_mod.py non c'è: Volta non è installata qui"}))
    sys.exit(0)
passi = []
rc, out = lancia("controlla", "--forza")
passi.append(out.splitlines()[-1] if out else "")
if "LOCALE" in out:
    spec = importlib.util.spec_from_file_location("volta_mod_qui", vm)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    c = m.config()
    fonte, motivo = m.scarica(c.get("mod_sorgente") or "", str(c.get("mod_ramo") or m.RAMO))
    if fonte is None:
        print(json.dumps({"errore": "non scarico il ramo: %s" % motivo, "passi": passi}))
        sys.exit(0)
    for a in (("installa", "--da", str(fonte)), ("controlla", "--forza")):
        out = lancia(*a)[1]
        passi.append(out.splitlines()[-1] if out else "")
try:
    stato = json.loads(lancia("stato")[1])
except ValueError:
    stato = {}
try:
    tasti = json.loads((app / "keys.json").read_text(encoding="utf-8")).get("global", {})
except (OSError, ValueError):
    tasti = {}
inst = stato.get("installato") or {}
print(json.dumps({"esito": stato.get("esito"), "commit": inst.get("commit") or inst.get("corta"),
                  "passi": passi, "tasti": {k: tasti.get(k) for k in ("cmd-k", "cmd-t", "ctrl-shift-a", "ctrl-shift-t")}}))
'''


def macchine() -> list[dict]:
    r = subprocess.run(["hc", "machine", "ls", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    try:
        return json.loads(r.stdout).get("machines", [])
    except ValueError:
        return []


def gira(nome: str | None) -> dict:
    """Il programma qui (nome None) o su un'altra macchina; su Windows Python si chiama python."""
    if nome is None:
        argv = [sys.executable, "-"]
    else:
        argv = ["hc", "exec", "--on", nome, "--timeout", "600", "-i", "--", "python3", "-"]
    r = subprocess.run(argv, input=PROGRAMMA, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=660)
    if nome is not None and r.returncode != 0 and "python3" in (r.stderr + r.stdout).lower():
        argv[-2] = "python"
        r = subprocess.run(argv, input=PROGRAMMA, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=660)
    righe = [x for x in r.stdout.strip().splitlines() if x.startswith("{")]
    if not righe:
        return {"errore": (r.stderr or r.stdout).strip()[-200:] or "nessuna risposta"}
    return json.loads(righe[-1])


def main(argv: list) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--solo")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    elenco = [("questa macchina", None, "connected", "")] + [
        (m.get("name"), m.get("name"), m.get("state"), m.get("why") or "") for m in macchine()]
    if a.solo:
        elenco = [e for e in elenco if e[0] == a.solo or (a.solo == "qui" and e[1] is None)]
    esiti = {}
    for etichetta, nome, stato, perche in elenco:
        if stato != "connected":
            esiti[etichetta] = {"errore": "non risponde: %s" % (perche or stato)}
        else:
            try:
                esiti[etichetta] = gira(nome)
            except (subprocess.TimeoutExpired, OSError, ValueError) as e:
                esiti[etichetta] = {"errore": "%s: %s" % (type(e).__name__, e)}
    if a.json:
        print(json.dumps(esiti, ensure_ascii=False))
    else:
        for etichetta, e in esiti.items():
            if e.get("errore"):
                print("%-18s NON RAGGIUNTA · %s" % (etichetta, e["errore"]))
            else:
                t = {k: v for k, v in (e.get("tasti") or {}).items() if v}
                print("%-18s %s %s · %s" % (etichetta, e.get("esito"), e.get("commit"), ", ".join("%s=%s" % kv for kv in t.items())))
    commit = {e.get("commit") for e in esiti.values() if not e.get("errore")}
    if any(e.get("errore") for e in esiti.values()):
        return 2
    return 0 if len(commit) == 1 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
