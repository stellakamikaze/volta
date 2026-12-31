#!/usr/bin/env python3
"""Banco del registro eventi di Volta (arturo/mods/arturo/volta_registro.py, #5549, 14/11/2026).

  python3 volta/test-volta-registro.py              i casi RG01-RG13
  python3 volta/test-volta-registro.py --avvelena   ogni veleno rompe una copia del mod: il suo caso deve uscire rosso

RG01 scrivi tiene solo i campi ammessi: niente prompt, errore alla prima riga e tagliato, id ripulito,
     durata negativa scartata, una riga senza evento scartata, scheda (terminale) e progetto tenuti.
RG02 --righe (il lotto di volta.js): l'ora viene da t, in millisecondi, scritta nell'ora locale.
RG03 tenuta: alla prima scrittura del giorno i file oltre TENUTA giorni si tolgono, quelli recenti restano.
RG04 riassunto: volte, errori, mediana e p95 col rango più vicino, messaggi più frequenti; --ore lascia
     fuori le righe vecchie; --json dà lo stesso in JSON.
RG05 registra() non solleva quando la cartella non si crea.
RG06 lottiRegistro di registro.js (node): ogni lotto sotto il tetto, l'ordine tenuto, un evento troppo lungo
     scartato. Senza node il caso si salta.
RG08 riassunto --tutte: questa macchina più quelle collegate di hc machine ls, lette con hc exec; una
     macchina scollegata dice perché; il riassunto di un'altra macchina non cita la cartella di questa. La riga
     di hc exec sta negli 8191 caratteri di cmd.exe (rev-5/12 n.39: il file in base64 semplice ne faceva 17760).
RG07 la sonda registra le chiamate a hc: verbo, programma e macchina, il codice d'uscita e la scadenza
     del tetto; un comando che non è hc non si registra.
RG09 claude_remoto (#5758): il tentativo che non parte (spawn_failed) e ha un ripiego dopo va nel registro
     come "ripiego", e il riassunto non lo conta fra gli errori; l'ultimo tentativo che non parte resta un errore.
RG10 livello (step 7, 18/11/2026): una riga senza livello lo prende dall'esito (ok info, ripiego avviso, il resto
     errore), un livello dato e ammesso resta, uno sconosciuto si rifà dall'esito; riassunto --livello avviso
     tiene avvisi ed errori, anche delle righe di prima senza il campo; un livello sconosciuto esce 2.
RG11 le macchine spente di un giro (#7317, 12/12/2026): la sonda le scrive come testo e il campo spente entra nel
     registro; prima era una lista, e pulisci() la scartava.
RG13 svuotaRegistro di registro.js (node, #7036 P9): venti battiti da 30 s con le sole righe di routine del giro fanno
     un lancio di Python ogni 10 minuti, non uno a battito; un gesto, un avviso o un giro in errore partono al
     primo battito con le righe in coda; una coda di 150 righe parte prima. Nessuna riga persa.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MOD = "arturo/mods/arturo"


def carica(mod: Path, nome: str):
    import importlib.util  # noqa: PLC0415
    sys.path.insert(0, str(mod))
    try:
        sp = importlib.util.spec_from_file_location(nome + "_rg", mod / (nome + ".py"))
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        return m
    finally:
        sys.path.remove(str(mod))


def cli(mod: Path, reg: Path, *args, stdin: str = "") -> tuple[int, str]:
    r = subprocess.run([sys.executable, str(mod / "volta_registro.py"), *args], input=stdin, capture_output=True,
                       text=True, encoding="utf-8", timeout=30, env={**os.environ, "VOLTA_REGISTRO": str(reg)})
    return r.returncode, r.stdout + r.stderr


def righe(reg: Path) -> list:
    out = []
    for f in sorted(reg.glob("eventi-*.jsonl")):
        out += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
    return out


def rg01(mod: Path, tmp: Path) -> str | None:
    reg = tmp / "reg"
    testo = "\n".join(json.dumps(x) for x in (
        {"evento": "giro", "macchina": "m1", "ms": 1200, "esito": "ok", "prompt": "testo della persona"},
        {"evento": "giro", "esito": "tetto", "errore": "prima riga\nseconda riga", "ms": -5},
        {"evento": "apri", "sid": "ab;rm -rf /x" + "9" * 30, "terminale": "atelier/t13", "progetto": "volta"},
        {"evento": "", "ms": 3}, {"ms": 3},
        {"evento": "direttore", "azione": "pulsante", "gesto": "opzione 1", "tipo": "permesso", "testo": "risposta della persona"},
        {"evento": "risposta", "esito": "errore", "errore": "Scrivi tu: nella casella c'è già un testo: \"cara Ada, il \"no\" di ieri\""})) + "\nnon json\n"
    rc, out = cli(mod, reg, "scrivi", stdin=testo)
    if rc != 0 or json.loads(out).get("scritte") != 5:
        return f"scrivi: rc {rc}, {out.strip()[:120]}"
    r = righe(reg)
    if any("prompt" in x for x in r):
        return "un campo non ammesso (prompt) entra nel registro"
    if r[4].get("errore") != "Scrivi tu: nella casella c'è già un testo":
        return f"la bozza della persona entra nel registro (#8042): {r[4].get('errore')}"
    if r[1].get("errore") != "prima riga" or "ms" in r[1]:
        return f"errore non alla prima riga o durata negativa tenuta: {r[1]}"
    if r[2].get("sid") != "abrm-rfx9999":
        return f"id della sessione non ripulito o non tagliato: {r[2].get('sid')}"
    if r[2].get("terminale") != "atelier/t13" or r[2].get("progetto") != "volta":
        return f"la scheda o il progetto di stacco, riaggancio e allinea non entrano nel registro: {r[2]}"
    if "errore" in r[0] or "sid" in r[0]:
        return f"un campo che manca entra come testo: {r[0]}"
    if r[0].get("ms") != 1200 or not r[0].get("ora"):
        return f"riga buona scritta male: {r[0]}"
    if (r[3].get("azione"), r[3].get("gesto"), r[3].get("tipo")) != ("pulsante", "opzione 1", "permesso") or "testo" in r[3]:
        return f"l'uso del Direttore (#7318) perde azione, gesto o tipo, o tiene il testo: {r[3]}"
    return None


def rg02(mod: Path, tmp: Path) -> str | None:
    reg = tmp / "reg"
    t = int(time.time() * 1000) - 3600 * 1000
    rc, out = cli(mod, reg, "scrivi", "--righe", json.dumps([{"t": t, "fonte": "finestra", "evento": "apri", "ms": 10}]))
    if rc != 0 or json.loads(out).get("scritte") != 1:
        return f"--righe: rc {rc}, {out.strip()[:120]}"
    ora = righe(reg)[0].get("ora", "")
    atteso = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t / 1000))
    if not ora.startswith(atteso):
        return f"l'ora non viene da t nell'ora locale: {ora}, attesa {atteso}"
    rc, out = cli(mod, reg, "scrivi", "--righe", "non json")
    if rc != 0 or json.loads(out).get("scritte") != 0:
        return f"--righe rotto deve scrivere zero righe: rc {rc}, {out.strip()[:120]}"
    return None


def rg03(mod: Path, tmp: Path) -> str | None:
    reg = tmp / "reg"
    reg.mkdir()
    giorno = lambda d: time.strftime("%Y-%m-%d", time.localtime(time.time() - d * 86400))  # noqa: E731
    # 31 giorni restano: la potatura del mese ne legge 30 (#8042)
    vecchio, recente = reg / f"eventi-{giorno(40)}.jsonl", reg / f"eventi-{giorno(31)}.jsonl"
    vecchio.write_text("{}\n", encoding="utf-8")
    recente.write_text("{}\n", encoding="utf-8")
    rc, out = cli(mod, reg, "scrivi", stdin=json.dumps({"evento": "giro"}))
    if rc != 0:
        return f"scrivi: rc {rc}, {out[:120]}"
    if vecchio.exists():
        return "un file oltre la tenuta resta dopo la prima scrittura del giorno"
    if not recente.exists():
        return "un file dentro la tenuta è sparito"
    return None


def rg04(mod: Path, tmp: Path) -> str | None:
    reg = tmp / "reg"
    adesso = int(time.time() * 1000)
    lotto = [{"t": adesso, "fonte": "sonda", "evento": "lettura", "macchina": "m1", "ms": ms, "esito": "ok"} for ms in (1000, 9000, 20000)]
    lotto += [{"t": adesso, "fonte": "sonda", "evento": "lettura", "macchina": "m1", "ms": 50000, "esito": "tetto", "errore": "oltre 55 s"}]
    lotto += [{"t": adesso - 30 * 3600 * 1000, "fonte": "sonda", "evento": "lettura", "macchina": "m1", "ms": 1, "esito": "ok"}]
    cli(mod, reg, "scrivi", "--righe", json.dumps(lotto))
    rc, out = cli(mod, reg, "riassunto", "--json")
    d = json.loads(out)
    v = d["voci"][0] if d.get("voci") else {}
    if rc != 0 or d.get("righe") != 4:
        return f"riassunto di 24 ore: rc {rc}, righe {d.get('righe')}, attese 4 (una è di 30 ore fa)"
    if (v.get("volte"), v.get("errori"), v.get("mediana_ms"), v.get("p95_ms"), v.get("max_ms")) != (4, 1, 9000, 50000, 50000):
        return f"conti del riassunto: {v}"
    if v.get("messaggi") != [["oltre 55 s", 1]]:
        return f"messaggi del riassunto: {v.get('messaggi')}"
    rc, out = cli(mod, reg, "riassunto", "--ore", "48")
    if rc != 0 or "5 eventi" not in out or "1x oltre 55 s" not in out:
        return f"riassunto di 48 ore a testo: rc {rc}, {out[:200]}"
    rc, out = cli(mod, reg, "riassunto", "--ore", "tante")
    if rc != 2:
        return f"--ore senza numero: rc {rc}"
    return None


def rg05(mod: Path, tmp: Path) -> str | None:
    muro = tmp / "muro"
    muro.write_text("un file al posto della cartella", encoding="utf-8")
    prima = os.environ.get("VOLTA_REGISTRO")
    os.environ["VOLTA_REGISTRO"] = str(muro / "dentro")
    try:
        m = carica(mod, "volta_registro")
        m.registra("giro", ms=1)
        with m.Durata("lettura", macchina="m1"):
            pass
        if m.scrivi_righe([{"evento": "giro"}]) != 0:
            return "scrivi_righe dice di aver scritto in una cartella che non esiste"
    except Exception as e:
        return f"il registro solleva quando la cartella non si crea: {type(e).__name__}: {e}"
    finally:
        if prima is None:
            os.environ.pop("VOLTA_REGISTRO", None)
        else:
            os.environ["VOLTA_REGISTRO"] = prima
    return None


PROVA_LOTTI = r"""
const m = await import(process.argv[2]);
const coda = Array.from({ length: 50 }, (_, i) => ({ t: i, evento: "e" + i, errore: "x".repeat(150) }));
coda.splice(10, 0, { t: 999, evento: "enorme", errore: "y".repeat(9000) });
const lotti = m.lottiRegistro(coda, 2000);
console.log(JSON.stringify({ lunghezze: lotti.map((l) => JSON.stringify(l).length), ordine: lotti.flat().map((e) => e.t) }));
"""


def rg06(mod: Path, tmp: Path) -> str | None:
    node = shutil.which("node")
    if not node:
        return None
    (tmp / "herdr.mjs").write_text("export const exec = async () => ({ code: 0 }); export const appHome = () => '/x';\n"
                                   "export const shared = () => null; export const setShared = () => {};\n", encoding="utf-8")
    # registro.js importa da herdr, config.js e tetti.js: il banco prende solo il pezzo del registro
    testo = (mod / "registro.js").read_text(encoding="utf-8")
    inizio, fine = testo.find("const REGISTRO_LOTTO"), testo.find("export async function svuotaRegistro")
    if inizio < 0 or fine < 0:
        return "registro.js non ha più REGISTRO_LOTTO e svuotaRegistro"
    (tmp / "registro.mjs").write_text(testo[inizio:fine], encoding="utf-8")
    p = tmp / "prova.mjs"
    p.write_text(PROVA_LOTTI, encoding="utf-8")
    r = subprocess.run([node, str(p), (tmp / "registro.mjs").as_uri()], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        return f"node: {(r.stderr or r.stdout).strip()[:200]}"
    d = json.loads(r.stdout)
    if any(n > 2000 for n in d["lunghezze"]) or len(d["lunghezze"]) < 2:
        return f"lotti oltre il tetto o non divisi: {d['lunghezze']}"
    if d["ordine"] != list(range(50)):
        return f"ordine perso o evento enorme non scartato: {d['ordine'][:15]}"
    return None


HC_FINTO = r"""import sys, time
a = sys.argv[1:]
if a[:1] == ["dorme"]:
    time.sleep(5)
sys.stderr.write("cannot reach m2\n") if "m2" in a else None
sys.exit(3 if "m2" in a else 0)
"""


def rg07(mod: Path, tmp: Path) -> str | None:
    finto = tmp / "hc_finto.py"
    finto.write_text(HC_FINTO, encoding="utf-8")
    reg = tmp / "reg"
    prima = {k: os.environ.get(k) for k in ("VOLTA_HC", "VOLTA_REGISTRO")}
    os.environ.update(VOLTA_HC=json.dumps([sys.executable, str(finto)]), VOLTA_REGISTRO=str(reg))
    try:
        vs = carica(mod, "volta_sonda")
        base = vs.hc()
        vs.lancia(base + ["exec", "--on", "m1", "--timeout", "9", "/usr/bin/python3", "-c", "x"])
        vs.lancia(base + ["exec", "--on", "m2", "claude", "stop", "abcd"])
        try:
            vs.lancia(base + ["dorme", "--on", "m3"], timeout=1)
        except subprocess.TimeoutExpired:
            pass
        vs.lancia([sys.executable, "-c", "pass"])
    finally:
        for k, v in prima.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    r = [(x.get("evento"), x.get("macchina"), x.get("esito"), x.get("errore")) for x in righe(reg)]
    attese = [("hc exec python3", "m1", "ok", None), ("hc exec claude", "m2", "rc 3", "cannot reach m2"),
              ("hc dorme", "m3", "tetto", "oltre 1 s")]
    if r != attese:
        return f"chiamate a hc registrate: {r}, attese {attese}"
    return None


HC_RIPIEGO = r"""import json, sys
a = sys.argv[1:]
i = a.index("--timeout"); del a[i:i + 2]
prog = a[3]
if a[2] == "m2" or prog == "claude":
    print(json.dumps({"error": {"kind": "spawn_failed", "message": "cannot start %s: No such file or directory" % prog}}))
    sys.exit(1)
print("fermata"); sys.exit(0)
"""


def rg09(mod: Path, tmp: Path) -> str | None:
    finto = tmp / "hc_ripiego.py"
    finto.write_text(HC_RIPIEGO, encoding="utf-8")
    reg = tmp / "reg"
    prima = {k: os.environ.get(k) for k in ("VOLTA_HC", "VOLTA_REGISTRO")}
    os.environ.update(VOLTA_HC=json.dumps([sys.executable, str(finto)]), VOLTA_REGISTRO=str(reg))
    try:
        vs = carica(mod, "volta_sonda")
        rc1, out1, _ = vs.claude_remoto("m1", ["stop", "abcd"], time.monotonic() + 60)
        rc2, _, _ = vs.claude_remoto("m2", ["stop", "abcd"], time.monotonic() + 60)
        reg_mod = carica(mod, "volta_registro")
    finally:
        for k, v in prima.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    if rc1 != 0 or "fermata" not in out1:
        return f"il ripiego con python3 non risponde: rc {rc1}, {out1[:80]!r}"
    if rc2 == 0:
        return "senza nessun programma claude_remoto dice ok"
    r = [(x.get("evento"), x.get("macchina"), x.get("esito")) for x in righe(reg)]
    attese = [("hc exec claude", "m1", "ripiego"), ("hc exec python3", "m1", "ok"),
              ("hc exec claude", "m2", "ripiego"), ("hc exec python3", "m2", "ripiego"), ("hc exec python", "m2", "rc 1")]
    if r != attese:
        return f"tentativi registrati: {r}, attesi {attese}"
    errori = {(v["evento"], v["macchina"]): v["errori"] for v in reg_mod.riassunto(righe(reg))["voci"]}
    if errori.get(("hc exec claude", "m1")) != 0 or errori.get(("hc exec python", "m2")) != 1:
        return f"errori del riassunto: {errori}"
    return None


HC_TUTTE = r"""import json, os, subprocess, sys
a = sys.argv[1:]
if a[:3] == ["machine", "ls", "--json"]:
    print(json.dumps({"machines": [{"name": "m1", "target": "m1", "state": "connected"},
                                   {"name": "m2", "target": "m2", "state": "disconnected"},
                                   {"name": "m3", "target": "m3", "state": "connected"}]})); sys.exit(0)
if a[:2] == ["exec", "--on"] and a[2] in ("m1", "m3"):
    reg = os.environ["RG_LA"] if a[2] == "m1" else os.environ["RG_LA"] + "-vuoto"
    i = a.index("--timeout"); del a[i:i + 2]
    if len(subprocess.list2cmdline(a[4:])) > 8191:  # la riga di cmd.exe su una macchina Windows
        print("The command line is too long."); sys.exit(1)
    env = dict(os.environ, VOLTA_REGISTRO=reg)
    sys.exit(subprocess.call([sys.executable] + a[4:], env=env))
sys.exit(1)
"""


def rg08(mod: Path, tmp: Path) -> str | None:
    finto = tmp / "hc_tutte.py"
    finto.write_text(HC_TUTTE, encoding="utf-8")
    qui, la = tmp / "qui", tmp / "la"
    cli(mod, la, "scrivi", "--righe", json.dumps([{"t": int(time.time() * 1000), "evento": "giro", "fonte": "sonda", "ms": 700}] * 2))
    env = {**os.environ, "VOLTA_REGISTRO": str(qui), "VOLTA_HC": json.dumps([sys.executable, str(finto)]), "RG_LA": str(la)}
    r = subprocess.run([sys.executable, str(mod / "volta_registro.py"), "riassunto", "--tutte"], capture_output=True,
                       text=True, encoding="utf-8", timeout=60, env=env)
    out = r.stdout
    if r.returncode != 0 or "== questa macchina" not in out or "== m1" not in out or "== m2" not in out:
        return f"--tutte non elenca le tre macchine: rc {r.returncode}, {(out or r.stderr)[:200]}"
    m1 = out.split("== m1")[1].split("== m2")[0]
    if "2 eventi" not in m1:
        return f"il registro di m1 non arriva con hc exec: {m1[:160]}"
    if "Herdr non la raggiunge" not in out.split("== m2")[1].split("== m3")[0]:
        return f"una macchina scollegata non dice perché: {out.split('== m2')[1][:120]}"
    if "nessun evento" not in out.split("== m3")[1]:
        return f"una macchina col registro vuoto non lo dice: {out.split('== m3')[1][:120]}"
    if str(qui) in out.split("== m1")[1]:
        return "il riassunto delle altre macchine cita la cartella di questa"
    return None


def rg10(mod: Path, tmp: Path) -> str | None:
    reg = tmp / "reg"
    rc, out = cli(mod, reg, "scrivi", stdin="\n".join(json.dumps(x) for x in (
        {"evento": "giro", "esito": "ok"}, {"evento": "giro"}, {"evento": "exec", "esito": "ripiego"},
        {"evento": "giro", "esito": "tetto", "errore": "scaduto"}, {"evento": "giro", "esito": "ok", "livello": "debug"},
        {"evento": "giro", "esito": "ok", "livello": "grave"})))
    if rc != 0:
        return f"scrivi: rc {rc}, {out[:120]}"
    lv = [x.get("livello") for x in righe(reg)]
    if lv != ["info", "info", "avviso", "errore", "debug", "info"]:
        return f"livelli scritti male: {lv}"
    # una riga di prima del 18/11, senza il campo
    f = next(reg.glob("eventi-*.jsonl"))
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ora": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "evento": "vecchio", "esito": "eccezione"}) + "\n")
    rc, out = cli(mod, reg, "riassunto", "--json", "--livello", "avviso")
    d = json.loads(out) if rc == 0 else {}
    if d.get("righe") != 3 or sorted(v["evento"] for v in d.get("voci", [])) != ["exec", "giro", "vecchio"]:
        return f"--livello avviso deve tenere tre righe (ripiego, tetto, la vecchia): rc {rc}, {out[:200]}"
    rc, out = cli(mod, reg, "riassunto", "--livello", "grave")
    if rc != 2:
        return f"un livello sconosciuto deve uscire 2: rc {rc}"
    return None


def rg11(mod: Path, tmp: Path) -> str | None:
    reg = tmp / "reg"
    rc, out = cli(mod, reg, "scrivi", stdin=json.dumps({"evento": "giro", "esito": "ok", "spente": "portatile, studio"}) + "\n")
    if rc != 0 or json.loads(out).get("scritte") != 1:
        return f"scrivi: rc {rc}, {out.strip()[:120]}"
    r = righe(reg)
    if r[0].get("spente") != "portatile, studio":
        return f"il campo spente non entra nel registro: {r[0]}"
    sonda = (mod / "volta_sonda.py").read_text(encoding="utf-8")
    if 'dura.campi["spente"] = ", ".join(spente_ora)' not in sonda:
        return "la sonda non scrive le macchine spente come testo: una lista il registro la scarta"
    return None


HC_INSIEME = r"""import json, os, sys, time
a = sys.argv[1:]
if a[:1] == ["machine"]:
    print(json.dumps({"machines": [{"name": n, "target": n, "state": "connected"} for n in ("m1", "m2", "m3", "giu")]})); sys.exit(0)
time.sleep(30 if a[2] == "giu" else 2)
print(json.dumps({"eventi": 0}))
"""


def rg12(mod: Path, tmp: Path) -> str | None:
    """#7492: le macchine si leggono insieme, nell'ordine di Herdr, e una che non risponde da poco ha il tetto corto."""
    (tmp / "hc.py").write_text(HC_INSIEME, encoding="utf-8")
    (tmp / "remoti.json").write_text(json.dumps({"giu": {"giu": time.time(), "piena": time.time()}}), encoding="utf-8")
    env = {**os.environ, "VOLTA_REGISTRO": str(tmp / "reg"), "VOLTA_REMOTI": str(tmp / "remoti.json"),
           "VOLTA_HC": json.dumps([sys.executable, str(tmp / "hc.py")])}
    codice = ("import json, sys, time; sys.path.insert(0, sys.argv[1]); import volta_registro as r; t = time.monotonic(); "
              "d = r.altre_macchine(1); print(json.dumps([time.monotonic() - t, [n for n, _ in d], 'errore' in d[3][1], 'errore' in d[0][1]]))")
    r = subprocess.run([sys.executable, "-c", codice, str(mod)], capture_output=True, text=True, encoding="utf-8", timeout=90, env=env)
    try:
        durata, nomi, giu, prima = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return f"altre_macchine non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    if nomi != ["m1", "m2", "m3", "giu"] or not giu or prima:
        return f"macchine lette: {nomi}, giu in errore {giu}, m1 in errore {prima}"
    # insieme: il tetto corto della macchina giù (5,5 s) più l'avvio; una dopo l'altra sarebbero 11,5 s
    return None if durata < 9 else f"le macchine si leggono una dopo l'altra, o quella giù tiene tutto: {durata:.1f} s"


PROVA_ROUTINE = r"""
let ora = 1e12;
Date.now = () => ora;
globalThis.lanci = [];
const m = await import(process.argv[2]);
const giro = (esito = "ok") => {
  m.registra("giro exec", { ms: 900, livello: "debug" });
  m.registra("giro lettura", { ms: 9, livello: "debug" });
  m.registra("giro", { ms: 909, esito });
};
const battito = async () => { const n = lanci.length; await m.svuotaRegistro("py"); return lanci.slice(n).flat().length; };
const d = { routine: [] };
for (let i = 0; i < 41; i++) { giro(); d.routine.push(await battito()); ora += 30000; }
await (ora += 600000, battito());
giro(); d.sola = await battito();
m.registra("apri", { esito: "ok" }); d.gesto = await battito();
m.registra("giro appeso", { livello: "avviso" }); d.avviso = await battito();
giro("errore"); d.errore = await battito();
for (let i = 0; i < 50; i++) giro();
d.piena = await battito();
d.vuota = await battito();
console.log(JSON.stringify(d));
"""


def rg13(mod: Path, tmp: Path) -> str | None:
    node = shutil.which("node")
    if not node:
        return None
    testo = (mod / "registro.js").read_text(encoding="utf-8")
    inizio, fine = testo.find("const REGISTRO_LOTTO"), testo.find("// L'orologio del mod")
    if inizio < 0 or fine < inizio:
        return "registro.js non ha più il pezzo del registro"
    (tmp / "registro.mjs").write_text(
        "const exec = async (_py, a) => { lanci.push(JSON.parse(a[a.length - 1])); return { code: 0 }; };\n"
        "const appHome = () => '/x', entroDi = () => [], tettoDi = () => 60000;\n" + testo[inizio:fine], encoding="utf-8")
    p = tmp / "prova.mjs"
    p.write_text(PROVA_ROUTINE, encoding="utf-8")
    r = subprocess.run([node, str(p), (tmp / "registro.mjs").as_uri()], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        return f"node: {(r.stderr or r.stdout).strip()[:200]}"
    d = json.loads(r.stdout)
    # la prima riga ha 10 minuti al ventunesimo battito: 21 giri da tre righe, poi si ricomincia
    if d.pop("routine") != [0] * 20 + [63] + [0] * 20:
        return "le righe di routine non partono una volta ogni 10 minuti"
    atteso = {"sola": 0, "gesto": 4, "avviso": 1, "errore": 3, "piena": 150, "vuota": 0}
    return None if d == atteso else f"righe scritte a ogni passo {d}, attese {atteso}"


CASI = {"RG13": rg13, "RG12": rg12, "RG08": rg08, "RG01": rg01, "RG02": rg02, "RG03": rg03, "RG04": rg04, "RG05": rg05, "RG06": rg06, "RG07": rg07, "RG09": rg09, "RG10": rg10, "RG11": rg11}

R = MOD + "/volta_registro.py"
VELENI = [
    ("RG13", MOD + "/registro.js", "  if (!daScrivere(codaRegistro)) return;\n", "  if (!codaRegistro.length) return;\n"),
    ("RG13", MOD + "/registro.js", "ora - coda[0].t >= ROUTINE_MS ||", "false ||"),
    ("RG13", MOD + "/registro.js", "coda.length >= ROUTINE_RIGHE ||", "false ||"),
    ("RG13", MOD + "/registro.js", '!(e.evento === "giro" && e.esito === "ok")', '!(e.evento === "giro")'),
    ("RG12", R, "max_workers=max(1, len(lista))", "max_workers=1"),
    ("RG12", R, ' if vs.dorme(m["nome"]) else entro', " if False else entro"),
    ("RG01", R, "        if v is None or isinstance(v, (dict, list)):\n", "        if False:\n"),
    ("RG01", R, "    for k, n in CAMPI.items():", "    for k, n in {**CAMPI, **{x: 999 for x in d}}.items():"),
    ("RG01", R, '"servizio": 20,\n         "terminale": 40, "progetto": 40, "livello": 8,', '"servizio": 20,\n         "livello": 8,'),
    ("RG01", R, '            v = BOZZA.sub(r"\\1", (v.strip().splitlines() or [""])[0])', "            pass"),
    ("RG01", R, 'BOZZA.sub(r"\\1", (v.strip().splitlines() or [""])[0])', '(v.strip().splitlines() or [""])[0]'),
    ("RG03", R, "TENUTA = 35", "TENUTA = 14"),
    ("RG02", R, '        r["ora"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(quando / 1000))', "        pass"),
    ("RG03", R, "        if not f.exists():\n            togli_vecchi(c, adesso)", "        if False:\n            togli_vecchi(c, adesso)"),
    ("RG04", R, "    return s[min(len(s) - 1, max(0, math.ceil(q * len(s)) - 1))] if s else 0", "    return s[min(len(s) - 1, int(q * len(s)))] if s else 0"),
    ("RG04", R, "            if t >= dal and livello(d) >= soglia:\n", "            if livello(d) >= soglia:\n"),
    ("RG05", R, "    except (OSError, ValueError, TypeError):\n        return 0", "    except ValueError:\n        return 0"),
    ("RG06", MOD + "/registro.js", "    if (n + l > tetto) { lotti.push(lotto); lotto = []; n = 2; }\n", ""),
    ("RG06", MOD + "/registro.js", "    if (l + 2 > tetto) continue;", "    if (false) continue;"),
    ("RG07", MOD + "/volta_sonda.py", '        if ev:  # il registro (#5549): le chiamate a hc che scadono\n', "        if False:\n"),
    ("RG07", MOD + "/volta_sonda.py", '        prog = " " + os.path.basename(resto[i])', '        prog = " " + resto[i]'),
    ("RG08", R, '        if m.get("stato") != "connected":\n', '        if False:\n'),
    ("RG08", R, '" (%s)" % cartella() if qui else ""', '" (%s)" % cartella()'),
    ("RG08", R, '    lista = vs.macchine() or []', '    lista = []'),
    ("RG08", R, "zlib.compress(testo.encode(), 9)", "testo.encode()"),
    ("RG09", MOD + "/volta_sonda.py", "prova=n < len(progs) - 1, entrata=entrata)", "prova=True, entrata=entrata)"),
    ("RG09", MOD + "/volta_sonda.py", '"ok" if r.returncode == 0 else "ripiego" if ripiego else', '"ok" if r.returncode == 0 else'),
    ("RG09", R, '        if r.get("esito") not in (None, "ok", "ripiego"):', '        if r.get("esito") not in (None, "ok"):'),
    ("RG10", R, '    if r.get("livello") not in LIVELLI:\n        esito', '    if "livello" not in r:\n        esito'),
    ("RG10", R, '        r["livello"] = "info" if esito in (None, "ok") else "avviso" if esito == "ripiego" else "errore"',
     '        r["livello"] = "info" if esito in (None, "ok") else "errore"'),
    ("RG10", R, '        v = "info" if e in (None, "ok") else "avviso" if e == "ripiego" else "errore"', '        v = "info"'),
    ("RG10", R, '            if minimo not in LIVELLI:\n                print', '            if False:\n                print'),
    ("RG11", R, '\n         "spente": 200,\n', '\n'),
    ("RG11", MOD + "/volta_sonda.py", 'dura.campi["spente"] = ", ".join(spente_ora)', 'dura.campi["spente"] = spente_ora'),
]


def prova(repo: Path, solo: str | None = None) -> list:
    rossi = []
    for codice, f in CASI.items():
        if solo and codice != solo:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            try:
                motivo = f(repo / MOD, Path(tmp))
            except Exception as e:  # noqa: BLE001 un caso che si rompe è rosso
                motivo = f"eccezione {type(e).__name__}: {e}"
        if motivo:
            rossi.append(f"{codice} {motivo}")
    return rossi


def avvelena(repo: Path) -> int:
    for caso, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory() as tmp:
            copia = Path(tmp) / "repo"
            shutil.copytree(repo / "arturo", copia / "arturo", ignore=shutil.ignore_patterns("__pycache__", "cache"))
            f = copia / rel
            testo = f.read_text(encoding="utf-8")
            if testo.count(giusto) != 1:
                print(f"VELENO {caso} SENZA TESTO: {giusto[:60]!r} c'è {testo.count(giusto)} volte in {rel}")
                return 1
            f.write_text(testo.replace(giusto, rotto), encoding="utf-8")
            rossi = prova(copia, caso)
            if not rossi:
                print(f"VELENO {caso} NON ATTACCA: {rotto[:60]!r}")
                return 1
            print(f"VELENO {caso} ROSSO: {rossi[0][:110]}")
    print(f"veleni: {len(VELENI)} rossi")
    return 0


def main(argv: list) -> int:
    if "--avvelena" in argv:
        return avvelena(REPO)
    rossi = prova(REPO)
    # come in test-volta-sonda.py: un veleno senza testo si vede a ogni giro (RG11 era rotto dal 14/12/2026)
    for caso, rel, giusto, _ in VELENI:
        n = (REPO / rel).read_text(encoding="utf-8").count(giusto)
        if n != 1:
            rossi.append(f"{caso} veleno senza testo da rompere: {giusto[:60]!r} c'è {n} volte in {rel}")
    for r in rossi:
        print("ROSSO", r)
    print(f"volta-registro: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
