#!/usr/bin/env python3
"""sonda-finta: la sonda della finestra di prova (volta/prova-dal-vero.py).

La finestra di prova la chiama al posto di volta_sonda.py (chiave `volta` di arturo.json), con gli stessi
argomenti:

  volta …    l'elenco delle sessioni: passa alla sonda vera del mod di prova, che legge soltanto. Dell'elenco restano
             le macchine; le sessioni vere si tolgono, perché mandano avvisi loro e i titoli finiscono negli scatti
             (#7828), e al loro posto entrano quelle nate per finta. Con la chiave `elenco_dopo` di finti.json una
             nata ci entra solo dopo quei secondi, come dalla sonda vera. Con la chiave `altra_macchina` ne ha una in
             più, inventata: il selettore "Nasce su" c'è solo con almeno due;
  nasci …    non fa nascere niente: scrive una riga in nascite.jsonl e risponde come la sonda vera
             ({"id", "sessionId", "attach", "macchina", "progetto", "cartella"}). Con la chiave `nascita_dura` di
             finti.json risponde dopo quei secondi;
  rimisura   passa alla sonda vera (#5626): tocca solo la misura della scheda che aggancia quella sessione finta;
  il resto   (apri, azione, congeda, sposta, rinomina, fork, duplica, servizio, …) agisce su sessioni vere:
             rifiutato con {"errore": …} ed exit 1.

Ogni chiamata lascia una riga in sonda.jsonl. Dove stanno i file lo dice finti.json, accanto a questo file:
lo scrive `prepara`. Solo libreria standard, Python 3.9+.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

QUI = Path(__file__).resolve().parent
# Quanto resta aperta la scheda di una sessione finta, in secondi.
SCHEDA_FINTA = 900


def annota(dove: Path, riga: dict) -> None:
    with open(dove, "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), **riga}, ensure_ascii=False) + "\n")


def aggancio(ident: str) -> list:
    """L'aggancio di una sessione finta: una shell che dorme. La riga dice "attach <id>" come quella vera, perché
    Volta riconosce la scheda di una sessione dal suo argv (agganciata di aggancio.js). Senza, apriSessione non
    ritrova la scheda nuova, aspetta 8 s e non la etichetta (prova #6686 del 26/11/2026)."""
    return ["/bin/sh", "-c", "echo 'sessione finta, attach %s'; exec sleep %d" % (ident, SCHEDA_FINTA)]


def senza_entro(argv: list) -> list:
    """`--entro SECONDI` in testa lo mette Volta per ogni comando della sonda: qui non serve."""
    return argv[2:] if argv[:1] == ["--entro"] and len(argv) >= 2 else list(argv)


def nasci(argv: list, finti: dict) -> dict:
    testa = argv[:argv.index("--")] if "--" in argv else argv
    prompt = " ".join(argv[argv.index("--") + 1:]) if "--" in argv else ""
    if not testa:
        return {"errore": "sonda finta: nasci vuole la macchina"}
    progetto = testa[testa.index("--progetto") + 1] if "--progetto" in testa[:-1] else None
    corto = "pv" + uuid.uuid4().hex[:6]
    nata = {"id": corto, "sessionId": str(uuid.uuid4()), "macchina": testa[0] or "qui", "progetto": progetto, "cartella": None,
            "attach": aggancio(corto)}
    annota(Path(finti["nascite"]), {"id": corto, "sessionId": nata["sessionId"], "macchina": nata["macchina"], "progetto": progetto, "prompt": prompt})
    time.sleep(finti.get("nascita_dura", 0))
    return nata


def nate(finti: dict) -> list:
    try:
        return [json.loads(r) for r in Path(finti["nascite"]).read_text(encoding="utf-8").splitlines() if r.strip()]
    except (OSError, ValueError):
        return []


def solo_finte(elenco: dict, finti: dict) -> dict:
    """L'elenco della sonda vera con le sessioni nate per finta al posto delle vere: la colonna della finestra di
    prova mostra solo il loro progetto. Le sessioni finte hanno la forma di quelle vere (documento di
    volta_sonda.py) e non hanno un terminale."""
    if not isinstance(elenco, dict) or not isinstance(elenco.get("sessioni"), list):
        return elenco
    questa = next((m.get("macchina") for m in elenco.get("macchine") or [] if isinstance(m, dict) and m.get("questa")), None) or "qui"
    elenco["sessioni"] = []
    if finti.get("altra_macchina"):
        elenco["macchine"] = [*(elenco.get("macchine") or []), {"host": "serra", "macchina": "Serra", "questa": False}]
    for n in nate(finti):
        # l'ora della nascita, non quella di adesso: l'elenco non cambia da un giro all'altro
        try:
            nata = time.mktime(time.strptime(str(n.get("quando")), "%Y-%m-%d %H:%M:%S"))
        except ValueError:
            nata = time.time()
        dopo = finti.get("elenco_dopo")
        if dopo and time.time() - nata < dopo:
            continue
        adesso = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(nata))
        # `ultimo` un giorno avanti: la colonna mette in cima il progetto toccato per ultimo, e la prova non sa
        # scorrere. Così una nata sta sopra i progetti finti che hanno solo un handoff.
        in_cima = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(nata + 86400))
        # `sessione` in una riga di nascite.jsonl (seminata da una prova, non da `nasci`) cambia i campi della
        # sessione finta: lo stato, una carta, i giudizi. Così l'Orchestratore si prova con un permesso che aspetta.
        sopra = n.get("sessione") if isinstance(n.get("sessione"), dict) else {}
        elenco["sessioni"].append({**{
            "macchina": questa, "host": "qui", "questa": True, "sessionId": n.get("sessionId") or n.get("id"), "id": n.get("id"),
            "nome": None, "progetto": n.get("progetto"), "titolo": str(n.get("prompt") or "sessione finta")[:60], "sintesi": None,
            "stato": "lavora", "aspetta": None, "tipo": "background",
            "attach": aggancio(str(n.get("id"))),
            "terminale": None, "cartella": None, "ultimo": in_cima, "cartellaViva": None, "risposta": None, "azione": None,
            "interazione": adesso, "coda": None, "chi": "azione", "fineFatta": False, "persona": adesso, "errore": None,
            "riuscita": adesso, "ripresa": [], "congedo": False, "daPortare": None, "daIniziare": None, "carta": None,
            "ripartenza": None, "giudizi": None, "chiusa": False, "dorme": False}, **sopra})
    return elenco


def elenco(argv: list, vera: str, finti: dict) -> int:
    """`volta`: la sonda vera legge, poi le sessioni finte prendono il posto delle vere. Con --scrivi FILE la sonda
    vera scrive in FILE.vera, che è anche il suo elenco di prima: scrive a ogni macchina che risponde, e in FILE le
    sessioni vere si vedrebbero fino alla fine del giro. Senza --scrivi l'elenco sta sull'uscita."""
    file, suoi = None, list(argv)
    if "--scrivi" in argv[:-1]:
        i = argv.index("--scrivi") + 1
        file = Path(argv[i])
        suo = file.with_name(file.name + ".vera")
        suoi[i] = str(suo)
    r = subprocess.run([sys.executable, vera, *suoi], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stderr.write(r.stderr)
    # riletto adesso: la sonda vera dura secondi, e intanto la prova può aver chiesto `elenco_dopo`
    finti = json.loads((QUI / "finti.json").read_text(encoding="utf-8"))
    if r.returncode != 0:
        sys.stdout.write(r.stdout)
        return r.returncode
    try:
        if file:
            dati = solo_finte(json.loads(suo.read_text(encoding="utf-8")), finti)
            tmp = file.with_name(file.name + ".finta")
            tmp.write_text(json.dumps(dati, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, file)
            sys.stdout.write(r.stdout)
        else:
            print(json.dumps(solo_finte(json.loads(r.stdout), finti), ensure_ascii=False))
    except (OSError, ValueError) as e:
        print(json.dumps({"errore": "sonda finta: l'elenco della sonda vera non si legge (%s)" % type(e).__name__}))
        return 1
    return 0


def main(argv: list) -> int:
    try:
        finti = json.loads((QUI / "finti.json").read_text(encoding="utf-8"))
        registro, vera = Path(finti["sonda_log"]), finti["sonda_vera"]
        Path(finti["nascite"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(json.dumps({"errore": "sonda finta: finti.json non si legge (%s)" % type(e).__name__}))
        return 1
    resto = senza_entro(argv)
    verbo = resto[0] if resto else ""
    if verbo == "volta":
        annota(registro, {"verbo": verbo, "argv": resto[1:], "esito": "passata alla sonda vera"})
        return elenco(argv, vera, finti)
    if verbo == "rimisura":
        annota(registro, {"verbo": verbo, "argv": resto[1:], "esito": "passata alla sonda vera"})
        return subprocess.run([sys.executable, vera, *argv], stdin=subprocess.DEVNULL).returncode
    if verbo == "nasci":
        esito = nasci(resto[1:], finti)
        annota(registro, {"verbo": verbo, "argv": resto[1:], "esito": "errore" if "errore" in esito else "finta"})
    else:
        esito = {"errore": "sonda finta: %s non si prova, agisce su sessioni vere" % (verbo or "un comando vuoto")}
        annota(registro, {"verbo": verbo, "argv": resto[1:], "esito": "rifiutato"})
    print(json.dumps(esito, ensure_ascii=True))
    return 0 if "errore" not in esito else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
