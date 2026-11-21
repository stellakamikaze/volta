#!/usr/bin/env python3
"""Porta subito l'ultima versione del mod su ogni Volta della rete, poi dice cosa gira su ognuna.

  python3 volta/dirama.py [--solo NOME] [--json] [--senza-tag]

Pubblicare il mod vuol dire lanciare questo script (#6244, 21/11/2026): un push sul ramo `volta` da solo
non arriva più alle macchine. Prima di diramare lo script mette sulla punta di origin/volta il tag annotato
`volta-mod-<N>`, firmato SSH con ~/.ssh/volta-rilasci, con N uno più dell'ultimo del remoto, e lo pubblica.
Se la cartella arturo/ della punta è già quella dell'ultimo tag non firma niente. Si ferma (exit 3) se il
mod di questo checkout non è sul ramo volta o se la chiave non è in arturo/firme/volta.allowed_signers.
Una macchina senza chiave (Balthasar) non firma e dirama l'ultimo tag. --senza-tag salta la firma.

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
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RAMO = "volta"
CHIAVE = Path(os.environ.get("VOLTA_CHIAVE_FIRMA") or Path.home() / ".ssh" / "volta-rilasci")
FIRMATARI = "arturo/firme/volta.allowed_signers"
TAG = re.compile(r"^refs/tags/(volta-mod-([1-9][0-9]*))$")
TENTATIVI = 3   # due sessioni che firmano insieme: chi arriva seconda prende il numero dopo


class Fermo(Exception):
    """La firma non si può fare e non si deve diramare."""


def corri(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, timeout=120)


def g(*args: str, check: bool = True) -> str:
    r = corri(*args)
    if check and r.returncode != 0:
        raise Fermo("git %s: %s" % (" ".join(args[:2]), (r.stderr or r.stdout).strip()[-300:]))
    return r.stdout.strip() if r.returncode == 0 else ""


def tag_remoti() -> list:
    out = g("ls-remote", "--tags", "origin", "volta-mod-*")
    return sorted((int(m.group(2)), m.group(1)) for m in (TAG.match(r.split()[-1]) for r in out.splitlines() if r.split()) if m)


def firma_tag() -> str:
    """Il tag del mod che le macchine prenderanno: quello nuovo firmato qui, o l'ultimo se non serve o se questa
    macchina non firma. Fermo quando firmare sarebbe sbagliato."""
    g("fetch", "--quiet", "origin", RAMO, "+refs/tags/volta-mod-*:refs/tags/volta-mod-*")
    punta = g("rev-parse", "origin/" + RAMO)
    albero = g("rev-parse", "origin/%s:arturo" % RAMO)
    # Un checkout più indietro del ramo va bene (firma la punta); uno con un mod suo, non pubblicato, no.
    if g("rev-parse", "HEAD:arturo") != albero and corri("merge-base", "--is-ancestor", "HEAD", punta).returncode != 0:
        raise Fermo("il mod di questo checkout non è sul ramo %s: prima git push origin HEAD:%s" % (RAMO, RAMO))
    elenco = tag_remoti()
    if elenco and g("rev-parse", "%s:arturo" % elenco[-1][1], check=False) == albero:
        return elenco[-1][1]
    if not CHIAVE.is_file():
        print("FIRMA: questa macchina non firma (manca %s): dirama l'ultimo tag" % CHIAVE, file=sys.stderr)
        return elenco[-1][1] if elenco else ""
    pubblica = (CHIAVE.with_name(CHIAVE.name + ".pub").read_text(encoding="utf-8").split() + ["", ""])[:2]
    firmatari = g("show", "%s:%s" % (punta, FIRMATARI))
    if " ".join(pubblica) not in firmatari:
        raise Fermo("la chiave %s non è in %s del ramo %s: questa macchina non può firmare il mod" % (CHIAVE, FIRMATARI, RAMO))
    with tempfile.NamedTemporaryFile("w", suffix=".allowed_signers", delete=False, encoding="utf-8") as f:
        f.write(firmatari + "\n")
    try:
        for _ in range(TENTATIVI):
            n = (elenco[-1][0] if elenco else 0) + 1
            nome = "volta-mod-%d" % n
            g("tag", "-d", nome, check=False)
            g("-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(CHIAVE), "tag", "-s", "-m",
              "%s\n\nmod arturo/ %s dal commit %s del ramo %s" % (nome, albero[:7], punta[:7], RAMO), nome, punta)
            g("-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=" + f.name, "verify-tag", nome)
            if corri("push", "--quiet", "origin", "refs/tags/" + nome).returncode == 0:
                print("FIRMA: %s firmato e pubblicato sul commit %s" % (nome, punta[:7]), file=sys.stderr)
                return nome
            g("tag", "-d", nome, check=False)
            elenco = tag_remoti()   # un'altra sessione ha preso quel numero
        raise Fermo("non riesco a pubblicare il tag dopo %d tentativi" % TENTATIVI)
    finally:
        os.unlink(f.name)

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
    # Dal 21/11/2026 scarica() torna anche il tag (tre valori); quello di prima due.
    fonte, motivo = m.scarica(c.get("mod_sorgente") or "", str(c.get("mod_ramo") or m.RAMO))[:2]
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
    p.add_argument("--senza-tag", action="store_true", help="non firma: dirama l'ultimo tag volta-mod-<N> del remoto")
    a = p.parse_args(argv)
    if not a.senza_tag:
        try:
            tag = firma_tag()
        except (Fermo, OSError, subprocess.SubprocessError) as e:
            print("FERMO: %s" % e)
            return 3
        if not a.json:
            print("mod da diramare: %s" % (tag or "nessun tag firmato sul remoto"))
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
