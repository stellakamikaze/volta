#!/usr/bin/env python3
"""Banco del controllo fresco prima dei gesti forti (volta_sonda.py, PRIMA, #5636, 14/11/2026).

  python3 volta/test-volta-sonda.py              i casi VS01-VS21
  python3 volta/test-volta-sonda.py --avvelena   ogni veleno rompe una copia del mod: il suo caso deve uscire rosso

Un claude finto in PATH risponde a `agents --json --all` con l'elenco di VS_AGENTI e scrive nel log gli
altri gesti. I processi `claude attach` vengono da VOLTA_PROCESSI, tranne VS07, che legge ps vero.
VS01 rm: rifiutato su una sessione che lavora, agganciata o con l'elenco che non si legge; passa su
     stopped e done senza pid, e su un id che l'elenco non ha (lo dice claude rm).
VS02 respawn: rifiutato su busy e waiting (viva) e su done (non viva); passa su failed.
VS03 stop del congedo (--congedo): rifiutato con un claude attach vivo, anche nella forma di Windows; un
     ssh verso un'altra macchina e un id più lungo non contano; Ferma senza --congedo non si controlla.
VS04 congeda con un aggancio vivo: torna rifiutata, niente stop e niente ripresa con /fine.
VS05 apri --riavvia su una sessione che il controllo trova accesa: niente respawn, solo il servizio.
VS06 su un'altra macchina il gesto passa da hc exec python3 col controllo, e il rifiuto va nel registro.
VS07 ps vero (non Windows): un processo `.../claude attach ID` ferma lo stop del congedo.
VS09 (15/11/2026, #5728) un lanciatore con il PATH minimo di launchd passa a claude anche ~/.local/bin e
     ~/.local/node/bin, se esistono; su Windows non tocca il PATH.
VS08 volta.js, dati.js e aperture.js: il congedo e chiudiOrfani chiedono --congedo, un rifiuto chiude il congedo
     senza stop, la veglia non riavvia più (niente prepara(s, true)).
VS11 (2/12/2026) una scheda aperta da una macchina spenta da più di 10 minuti (VOLTA_DA nella shell, o
     nell'argv che herdr-core tiene dopo un riaggancio) non ferma lo stop del congedo; la ferma se la
     macchina è collegata o spenta da poco, e una scheda di qui senza segno la ferma sempre.
VS10 (20/11/2026, #6217) il campo `giudice` della voce di questa macchina c'è solo dove esiste
     hooks/giudice-permessi.py: senza hook manca, con l'hook dice acceso, o spento con cache/giudice-spento.
VS14 (12/12/2026, #7506) la cartella della sessione non c'è più: congeda, congeda --auto e rispondi non
     mandano lo stop, e tornano rifiutata, sparita e il prompt da scrivere nella sessione viva.
VS15 (12/12/2026, #7506, solo macOS) un permesso in attesa sulla cartella (`ls` dice "Interrupted system
     call"): gli stessi tre gesti non mandano lo stop, senza il segno sparita.
VS16 (12/12/2026, #7506) congeda --auto rifiuta una sessione già fermata, che lavora, che aspetta, agganciata
     o con l'elenco che non si legge; una done senza processo si ferma e riparte con /fine. ⌘W (senza --auto)
     passa anche su una sessione già fermata.
VS17 (15/12/2026, #7506) riprendi_su di volta_sposta.py riaccende con respawn una sessione col turno finito
     (done) e spenta, come quelle fermate; una ancora accesa o che lavora resta rifiutata, e Riavvia pure.
VS18 (15/12/2026, #7506) LEGGI di volta_sposta.py trova il repository di una sessione arrivata da un'altra macchina
     (Mac o Windows), ferma, dopo un turno nella base e al secondo giro; una mai spostata e tornata nella base non ne ha.
VS19 (15/12/2026, #7492) un tempo scaduto segna giù una macchina muta, non una che ha già risposto a questo processo
     né una a cui la scadenza comune ha lasciato pochi secondi.
VS20 (15/12/2026, #7492) PREPARA di volta_sposta.py con il fetch che non va: passa se il commit è già lì, se no dice la
     riga "fatal:" di git e non l'ultima del consiglio.
VS21 (22/12/2026) un aggancio di servizio del congedo (arturo.congedo=ID) rimasto aperto da più di due minuti si chiude,
     e lo stop passa; uno giovane, uno di un'altra sessione o una scheda vera accanto fermano lo stop come prima.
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
ID = "ab12cd34"

CLAUDE_FINTO = r"""#!PY
import json, os, sys
a = sys.argv[1:]
if a[:3] == ["agents", "--json", "--all"]:
    if os.environ.get("VS_AGENTI_ROTTO"):
        sys.stderr.write("boom\n"); sys.exit(1)
    # dopo `claude --bg` o `claude respawn` l'elenco diventa VS_AGENTI_DOPO, se c'è: la sessione ripresa ha un processo
    dopo = os.environ.get("VS_AGENTI_DOPO")
    log = open(os.environ["VS_LOG"], encoding="utf-8").read() if dopo and os.path.exists(os.environ["VS_LOG"]) else ""
    if '["--bg"' in log or '["respawn"' in log:
        print(dopo); sys.exit(0)
    print(os.environ.get("VS_AGENTI", "[]")); sys.exit(0)
if a[:2] == ["daemon", "status"]:
    print("control.sock: reachable"); sys.exit(0)
with open(os.environ["VS_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps(a) + "\n")
print(a[0] + " ok")
"""

# Un hc che esegue davvero il comando di hc exec su questa macchina: python3 è il Python del banco.
HC_ESEGUE = r"""import json, os, shutil, subprocess, sys
a = sys.argv[1:]
if "--timeout" in a[:6]:
    i = a.index("--timeout"); del a[i:i + 2]
with open(os.environ["VS_HC_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps(a[:4]) + "\n")
if a[:2] != ["exec", "--on"]:
    sys.exit(2)
prog = sys.executable if a[3] in ("python3", "python") else shutil.which(a[3])
sys.exit(subprocess.call([prog] + a[4:]))
"""

# hc in PATH, chiamato da PRIMA: le schede di VS_SCHEDE [{address, labels, created_ms, riga}]. `kill` toglie la riga della
# scheda da VOLTA_PROCESSI, come fa il core vero col processo.
HC_SCHEDE = r"""#!PY
import json, os, sys
a = sys.argv[1:]
schede = json.loads(os.environ.get("VS_SCHEDE") or "[]")
if a[0] == "ls":
    k, v = a[a.index("--label") + 1].split("=", 1)
    print(json.dumps({"terminals": [{"address": s["address"]} for s in schede if s["labels"].get(k) == v]}))
elif a[0] == "get":
    print(json.dumps(next(s for s in schede if s["address"] == a[-1])))
elif a[0] == "kill":
    with open(os.environ["VS_HC_LOG"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(a) + "\n")
    f = os.environ["VOLTA_PROCESSI"]
    via = next(s["riga"] for s in schede if s["address"] == a[-1])
    righe = [x for x in open(f, encoding="utf-8").read().splitlines() if x != via]
    open(f, "w", encoding="utf-8").write("\n".join(righe) + "\n")
    sys.exit(3)  # la scheda nata con --rm sparisce: hc kill vero risponde not_found
else:
    sys.exit(2)
"""


class Banco:
    def __init__(self, mod: Path, tmp: Path):
        self.mod, self.tmp = mod, tmp
        self.bin = tmp / "bin"
        self.bin.mkdir()
        cl = self.bin / "claude"
        cl.write_text(CLAUDE_FINTO.replace("#!PY", "#!" + sys.executable), encoding="utf-8")
        cl.chmod(0o755)
        h = self.bin / "hc"
        h.write_text(HC_SCHEDE.replace("#!PY", "#!" + sys.executable), encoding="utf-8")
        h.chmod(0o755)
        self.log, self.hclog, self.proc, self.reg = tmp / "claude.log", tmp / "hc.log", tmp / "processi", tmp / "reg"
        (tmp / "hc.py").write_text(HC_ESEGUE, encoding="utf-8")
        self.env = {**os.environ, "PATH": f"{self.bin}{os.pathsep}{os.environ.get('PATH', '')}", "VS_LOG": str(self.log),
                    "VS_HC_LOG": str(self.hclog), "VOLTA_REGISTRO": str(self.reg), "PYTHONIOENCODING": "utf-8",
                    "VOLTA_HC": json.dumps([sys.executable, str(tmp / "hc.py")]), "HOME": str(tmp / "casa"),
                    "VOLTA_TERMINALI": str(tmp / "terminali.json"), "VOLTA_MACCHINE": str(tmp / "macchine.json")}
        (tmp / "terminali.json").write_text("[]", encoding="utf-8")
        (tmp / "macchine.json").write_text('{"machines": []}', encoding="utf-8")
        self.env.pop("VS_AGENTI_ROTTO", None)

    def sonda(self, *args, agenti=None, processi=None, script=None, **extra):
        """(json dell'ultima riga, gesti arrivati a claude)."""
        self.log.write_text("", encoding="utf-8")
        self.hclog.write_text("", encoding="utf-8")
        env = dict(self.env, VS_AGENTI=json.dumps(agenti or []), **extra)
        if processi is not None:
            self.proc.write_text("\n".join(processi) + "\n", encoding="utf-8")
            env["VOLTA_PROCESSI"] = str(self.proc)
        r = subprocess.run([sys.executable, str(script or self.mod / "volta_sonda.py"), *args], capture_output=True, text=True,
                           encoding="utf-8", timeout=120, env=env)
        try:
            d = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            d = {"uscita": (r.stderr or r.stdout).strip()[-200:]}
        gesti = [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines() if x.strip()]
        return d, gesti

    def hc(self):
        return [json.loads(x) for x in self.hclog.read_text(encoding="utf-8").splitlines() if x.strip()]

    def registro(self):
        out = []
        for f in sorted(self.reg.glob("eventi-*.jsonl")):
            out += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        return out


def riga(state=None, status=None, pid=None, sid=ID):
    r = {"id": sid, "sessionId": sid + "-aaaa-bbbb", "kind": "background", "cwd": "/tmp"}
    if state:
        r["state"] = state
    if status:
        r["status"] = status
    if pid:
        r["pid"] = pid
    return r


AGGANCIO = f"/Users/u/.local/bin/claude attach {ID}"


def classe_volta(mod: Path) -> str:
    """Il testo della classe Volta dopo il taglio a mixin (#5585): volta.js più i moduli che volta.js mette sulla
    classe con Object.assign(Volta.prototype, ...), come congedo.js. Nel mixin un metodo chiude con "  },": qui
    chiude con "  }", come nella classe. Gemella di classe_volta in test_herdr.py."""
    import re  # noqa: PLC0415
    vj = (mod / "volta.js").read_text(encoding="utf-8")
    pezzi = [vj]
    for gruppo in re.findall(r"Object\.assign\(Volta\.prototype,([^)]*)\);", vj):
        for nome in (x.strip() for x in gruppo.split(",") if x.strip()):
            pezzi.append((mod / f"{nome}.js").read_text(encoding="utf-8").replace("\n  },\n", "\n  }\n"))
    return "\n".join(pezzi)


def vs01(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    d, g = b.sonda("azione", "qui", "rm", ID, agenti=[riga("working", "busy", 42)], processi=[])
    if not d.get("rifiutata") or d.get("viva") is not True or g:
        return f"rm su una sessione che lavora: {d}, claude ha ricevuto {g}"
    if "sta lavorando" not in d.get("errore", ""):
        return f"il rifiuto non dice il motivo: {d}"
    for nome, r in (("stopped", riga("stopped")), ("done", riga("done"))):
        d, g = b.sonda("azione", "qui", "rm", ID, agenti=[r], processi=[])
        if d.get("ok") is not True or g != [["rm", ID]]:
            return f"rm su una sessione {nome} senza pid: {d}, {g}"
    d, g = b.sonda("azione", "qui", "rm", ID, agenti=[riga("stopped")], processi=[AGGANCIO])
    if not d.get("rifiutata") or g:
        return f"rm su una sessione agganciata: {d}, {g}"
    d, g = b.sonda("azione", "qui", "rm", ID, agenti=[riga("stopped", pid=7)], processi=[])
    if not d.get("rifiutata") or g:
        return f"rm su una sessione stopped con un pid: {d}, {g}"
    d, g = b.sonda("azione", "qui", "rm", ID, processi=[], VS_AGENTI_ROTTO="1")
    if not d.get("rifiutata") or "non riesco a leggere" not in d.get("errore", "") or g:
        return f"rm con l'elenco che non si legge: {d}, {g}"
    d, g = b.sonda("azione", "qui", "rm", ID, agenti=[riga("working", "busy", 42, sid="ff00ff00")], processi=[])
    if g != [["rm", ID]]:
        return f"rm su un id che l'elenco non ha non arriva a claude: {d}, {g}"
    return None


def vs02(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    for nome, r in (("busy", riga("working", "busy", 42)), ("waiting", riga("waiting", "waiting", 42))):
        d, g = b.sonda("azione", "qui", "respawn", ID, agenti=[r], processi=[])
        if not d.get("rifiutata") or d.get("viva") is not True or g:
            return f"respawn su una sessione {nome}: {d}, claude ha ricevuto {g}"
    d, g = b.sonda("azione", "qui", "respawn", ID, agenti=[riga("done")], processi=[])
    if not d.get("rifiutata") or d.get("viva") is not False or g:
        return f"respawn su una sessione done: {d}, {g}"
    for stato in ("failed", "stopped"):
        d, g = b.sonda("azione", "qui", "respawn", ID, agenti=[riga(stato)], processi=[])
        if d.get("ok") is not True or g != [["respawn", ID]]:
            return f"respawn su una sessione {stato}: {d}, {g}"
    return None


def vs03(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    viva = [riga("idle", "idle", 42)]
    win = f'"C:\\Users\\u\\.local\\bin\\claude.exe" attach {ID}'
    for nome, linee in (("claude attach", [AGGANCIO]), ("Windows", [win]), ("claude nudo", [f"claude attach {ID} --x"])):
        d, g = b.sonda("azione", "qui", "stop", ID, "--congedo", agenti=viva, processi=linee)
        if not d.get("rifiutata") or g:
            return f"stop del congedo con un aggancio vivo ({nome}): {d}, claude ha ricevuto {g}"
    altre = [f"ssh -t -o ConnectTimeout=10 atelier /Users/u/.local/bin/claude attach {ID}",
             f"/bin/zsh -lic \"$@\"; exec \"$0\" -li /bin/zsh /Users/u/.local/bin/claude attach {ID}",
             f"/Users/u/.local/bin/claude attach {ID}99"]
    d, g = b.sonda("azione", "qui", "stop", ID, "--congedo", agenti=viva, processi=altre)
    if d.get("ok") is not True or g != [["stop", ID]]:
        return f"un ssh, una shell o un id più lungo fermano lo stop del congedo: {d}, {g}"
    d, g = b.sonda("azione", "qui", "stop", ID, agenti=viva, processi=[AGGANCIO])
    if d.get("ok") is not True or g != [["stop", ID]]:
        return f"Ferma dal menu passa dal controllo: {d}, {g}"
    return None


def vs04(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    d, g = b.sonda("congeda", "qui", ID, ID + "-aaaa-bbbb", agenti=[riga("idle", "idle", 42)], processi=[AGGANCIO])
    if not d.get("rifiutata") or "aperta" not in d.get("errore", "") or g:
        return f"congeda con un aggancio vivo: {d}, claude ha ricevuto {g}"
    return None


def vs05(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    d, g = b.sonda("apri", "qui", ID, "--riavvia", agenti=[riga("working", "busy", 42)], processi=[])
    if d.get("ok") is not True or d.get("riavviata") is not False or g:
        return f"apri --riavvia su una sessione già accesa: {d}, claude ha ricevuto {g}"
    d, g = b.sonda("apri", "qui", ID, "--riavvia", agenti=[riga("failed")], processi=[])
    if d.get("riavviata") is not True or g != [["respawn", ID]]:
        return f"apri --riavvia su una sessione in errore: {d}, {g}"
    return None


def vs06(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    d, g = b.sonda("azione", "Torre", "rm", ID, agenti=[riga("working", "busy", 42)], processi=[])
    passi = b.hc()
    if not d.get("rifiutata") or g:
        return f"rm su Torre su una sessione che lavora: {d}, {g}"
    if not passi or passi[0][:4] != ["exec", "--on", "Torre", "python3"]:
        return f"il gesto su un'altra macchina non passa da hc exec python3: {passi}"
    eventi = [e for e in b.registro() if e.get("evento") == "prima"]
    if not eventi or eventi[-1].get("esito") != "rifiutata" or eventi[-1].get("macchina") != "Torre":
        return f"il rifiuto non va nel registro: {b.registro()}"
    d, g = b.sonda("azione", "Torre", "stop", ID, "--congedo", agenti=[riga("idle", "idle", 42)], processi=[])
    if d.get("ok") is not True or g != [["stop", ID]]:
        return f"stop del congedo su Torre senza aggancio: {d}, {g}"
    return None


def vs07(mod: Path, tmp: Path) -> str | None:
    if os.name == "nt":
        return None
    b = Banco(mod, tmp)
    sid = "fe%06d" % (os.getpid() % 1000000)
    cartella = tmp / "aggancio"
    cartella.mkdir()
    (cartella / "attach").write_text("sleep 60\n", encoding="utf-8")
    # un processo che ps mostra come `.../bin/claude attach <sid>`: sh lancia lo script "attach". Python no:
    # sul Mac si rilancia da Python.app e l'argv cambia
    p = subprocess.Popen([str(b.bin / "claude"), "attach", sid], executable="/bin/sh", cwd=cartella,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        for _ in range(50):
            ps = subprocess.run(["ps", "ax", "-o", "command="], capture_output=True, text=True).stdout
            if f"claude attach {sid}" in ps:
                break
            time.sleep(0.1)
        else:
            return "il processo finto non compare in ps come claude attach"
        d, g = b.sonda("azione", "qui", "stop", sid, "--congedo", agenti=[riga("idle", "idle", 42, sid=sid)])
        if not d.get("rifiutata") or g:
            return f"ps vero: lo stop del congedo non vede l'aggancio: {d}, {g}"
    finally:
        os.killpg(p.pid, 9)
        p.wait()
    d, g = b.sonda("azione", "qui", "stop", sid, "--congedo", agenti=[riga("idle", "idle", 42, sid=sid)])
    if d.get("ok") is not True or g != [["stop", sid]]:
        return f"ps vero: senza aggancio lo stop del congedo non parte: {d}, {g}"
    return None


def vs08(mod: Path, tmp: Path) -> str | None:
    volta = classe_volta(mod)
    dati = (mod / "dati.js").read_text(encoding="utf-8")
    if volta.count("{ congedo: true, seFerma") < 2:
        return "il congedo o chiudiOrfani non chiedono il controllo (--congedo)"
    if 'if (r?.rifiutata && p.fai !== "rm")' not in volta:
        return "un rifiuto del controllo non chiude il congedo"
    if '...(congedo ? ["--congedo"] : [])' not in dati:
        return "azioneSessione non passa --congedo a volta_sonda.py"
    aperture = (mod / "aperture.js").read_text(encoding="utf-8")
    # la veglia e guardaAggancio, che fa il lavoro: la prima finisce prima della seconda
    corpo = aperture[aperture.index("async function veglia("):]
    corpo = corpo[:corpo.index("\n}\n", corpo.index("async function guardaAggancio("))]
    if "prepara(s, true)" in corpo or "--riavvia" in corpo:
        return "la veglia riavvia ancora la sessione"
    return None


def vs09(mod: Path, tmp: Path) -> str | None:
    if os.name == "nt":
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("volta_sonda_vs09", mod / "volta_sonda.py")
    vs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vs)
    casa = tmp / "casa"
    for d in (".local/bin", ".local/node/bin"):
        (casa / d).mkdir(parents=True)
    cl = casa / ".local" / "bin" / "claude"
    cl.write_text("#!/bin/sh\nprintf '%s' \"$PATH\"\n", encoding="utf-8")
    cl.chmod(0o755)
    env = {"HOME": str(casa), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-c", vs.CLAUDE_FUORI_PATH], capture_output=True, text=True, encoding="utf-8",
                       timeout=60, env=env)
    voci = r.stdout.split(os.pathsep)
    if r.returncode != 0:
        return f"il lanciatore non parte: rc {r.returncode} {r.stderr.strip()[-160:]}"
    mancano = [d for d in (str(casa / ".local/bin"), str(casa / ".local/node/bin")) if d not in voci]
    if mancano:
        return f"claude parte senza {mancano} nel PATH: {r.stdout}"
    if voci[:4] != ["/usr/bin", "/bin", "/usr/sbin", "/sbin"]:
        return f"il PATH di prima non resta in testa: {r.stdout}"
    return None


def vs10(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    conf = tmp / "conf"
    (conf / "cache").mkdir(parents=True)

    def qui():
        # il claude finto cambia risposta con l'ambiente: la cache di claude agents va tolta a ogni lettura
        (conf / "cache" / "volta-agenti.json").unlink(missing_ok=True)
        # l'elenco è un JSON su più righe: b.sonda() legge solo l'ultima
        r = subprocess.run([sys.executable, str(mod / "volta_sonda.py"), "volta"], capture_output=True, text=True, encoding="utf-8",
                           timeout=120, env=dict(b.env, VS_AGENTI="[]", CLAUDE_CONFIG_DIR=str(conf)))
        try:
            d = json.loads(r.stdout)
        except ValueError:
            d = {"uscita": (r.stderr or r.stdout).strip()[-200:]}
        return next((m for m in d.get("macchine") or [] if m.get("host") == "qui"), None), d

    m, d = qui()
    if m is None:
        return f"l'elenco non porta la voce di questa macchina: {str(d)[:200]}"
    if "giudice" in m:
        return f"senza hooks/giudice-permessi.py la sonda dice lo stesso lo stato del giudice: {m.get('giudice')}"
    (conf / "hooks").mkdir()
    (conf / "hooks" / "giudice-permessi.py").write_text("", encoding="utf-8")
    m, _ = qui()
    if (m or {}).get("giudice") != "acceso":
        return f"con l'hook la sonda non dice che il giudice è acceso: {m}"
    (conf / "cache" / "giudice-spento").write_text("", encoding="utf-8")
    m, _ = qui()
    if (m or {}).get("giudice") != "spento":
        return f"con l'hook e cache/giudice-spento la sonda non dice che il giudice è spento: {m}"
    return None


def vs11(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    viva = [riga("idle", "idle", 42)]
    ora = int(time.time() * 1000)
    def macchine(stato, da_min):
        m = {"name": "torre", "host": "torre", "target": "torre", "state": stato}
        if stato == "unreachable":
            m["since_ms"] = ora - da_min * 60000
        (tmp / "macchine.json").write_text(json.dumps({"machines": [m]}), encoding="utf-8")
    remota = [f"100 1 /bin/zsh -lic \"$@\"; exec \"$0\" -li /bin/zsh /usr/bin/env VOLTA_DA=Torre /bin/sh -c x /Users/u/.local/bin/claude attach {ID}",
              f"101 100 /Users/u/.local/bin/claude attach {ID}"]
    macchine("unreachable", 60)
    d, g = b.sonda("azione", "qui", "stop", ID, "--congedo", agenti=viva, processi=remota)
    if d.get("ok") is not True or g != [["stop", ID]]:
        return f"una scheda di Torre spenta da un'ora ferma lo stop del congedo: {d}, {g}"
    for stato, da_min in (("unreachable", 2), ("connected", 0)):
        macchine(stato, da_min)
        d, g = b.sonda("azione", "qui", "stop", ID, "--congedo", agenti=viva, processi=remota)
        if not d.get("rifiutata") or g:
            return f"una scheda di Torre {stato} da {da_min} min non ferma lo stop del congedo: {d}, {g}"
    # dopo un riaggancio la shell è "zsh -li": il segno sta nell'argv che herdr-core tiene
    riaggancio = ["100 1 /bin/zsh -li", f"101 100 /Users/u/.local/bin/claude attach {ID}"]
    (tmp / "terminali.json").write_text(json.dumps([{"pid": 100, "argv": ["sh", "/usr/bin/env", "VOLTA_DA=torre", "claude", "attach", ID]}]),
                                        encoding="utf-8")
    macchine("unreachable", 60)
    d, g = b.sonda("azione", "qui", "stop", ID, "--congedo", agenti=viva, processi=riaggancio)
    if d.get("ok") is not True or g != [["stop", ID]]:
        return f"una scheda riagganciata di Torre spenta ferma lo stop del congedo: {d}, {g}"
    (tmp / "terminali.json").write_text("[]", encoding="utf-8")
    d, g = b.sonda("azione", "qui", "stop", ID, "--congedo", agenti=viva, processi=riaggancio)
    if not d.get("rifiutata") or g:
        return f"una scheda di qui senza segno non ferma lo stop del congedo: {d}, {g}"
    return None


# Un hc che perde la linea (o non raggiunge la macchina) le prime VS_PERDE chiamate, poi esegue il comando.
HC_LINEA = r"""import json, os, subprocess, sys
a = sys.argv[1:]
if "--timeout" in a[:6]:
    i = a.index("--timeout"); del a[i:i + 2]
if "-i" in a[:4]:
    a.remove("-i")
f = os.environ["VS_CONTA"]
n = int(open(f).read() or 0) if os.path.exists(f) else 0
open(f, "w").write(str(n + 1))
if n < int(os.environ.get("VS_PERDE", "0")):
    if os.environ.get("VS_KIND") == "unreachable":
        e = {"kind": "unavailable", "message": "Torre is unreachable: cannot reach Torre", "hint": "hc machine ls shows when it comes back"}
    else:
        e = {"kind": "unavailable", "message": "lost the line to Torre during the call", "hint": "it may have happened there; check, then retry"}
    sys.stderr.write(json.dumps({"error": e}) + "\n"); sys.exit(5)
sys.exit(subprocess.call([sys.executable] + a[4:]))
"""

# Chiama remoto() su "Torre" e stampa l'esito, il numero di chiamate a hc, la memoria e il registro.
GUIDA_LINEA = r"""import json, os, sys
sys.path.insert(0, sys.argv[1])
import volta_sonda as v
riprova = sys.argv[2] == "lettura"
try:
    rc, out, err, py = v.remoto("Torre", "print('letto')", attesa=20, riprova=riprova)
    esito = {"rc": rc, "out": out.strip()}
except v.NonRisponde as e:
    esito = {"non_risponde": str(e)}
esito["chiamate"] = int(open(os.environ["VS_CONTA"]).read())
esito["memoria"] = v.memoria("Torre")
esito["dorme"] = v.dorme("Torre")
print(json.dumps(esito))
"""


def linea(mod: Path, tmp: Path, modo: str, perde: int, kind: str = "") -> dict:
    (tmp / "hc_linea.py").write_text(HC_LINEA, encoding="utf-8")
    (tmp / "guida.py").write_text(GUIDA_LINEA, encoding="utf-8")
    for x in ("conta", "remoti.json"):
        (tmp / x).unlink(missing_ok=True)
    env = {**os.environ, "VOLTA_HC": json.dumps([sys.executable, str(tmp / "hc_linea.py")]), "VS_CONTA": str(tmp / "conta"),
           "VS_PERDE": str(perde), "VS_KIND": kind, "VOLTA_REMOTI": str(tmp / "remoti.json"),
           "VOLTA_REGISTRO": str(tmp / "reg"), "HOME": str(tmp / "casa"), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(tmp / "guida.py"), str(mod), modo], capture_output=True, text=True,
                       encoding="utf-8", timeout=60, env=env)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"uscita": (r.stderr or r.stdout).strip()[-300:]}
    d["registro"] = []
    for f in sorted((tmp / "reg").glob("eventi-*.jsonl")):
        d["registro"] += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
    return d


def vs12(mod: Path, tmp: Path) -> str | None:
    """(7/12/2026) La linea persa una volta non segna la macchina caduta: una lettura riprova e riesce, un gesto
    non si ripete e non entra nel tetto corto. Persa due volte in una lettura, la macchina è caduta."""
    d = linea(mod, tmp, "lettura", 1)
    if d.get("out") != "letto" or d.get("chiamate") != 2:
        return f"lettura con la linea persa una volta: attesa una riprova riuscita, ottenuto {d}"
    if d.get("memoria", {}).get("giu") or d.get("dorme"):
        return f"una linea persa e poi ripresa segna la macchina come caduta: {d.get('memoria')}"
    if not any(e.get("evento") == "linea persa" and e.get("esito") == "riprovo" for e in d["registro"]):
        return f"la riprova non va nel registro: {d['registro']}"
    d = linea(mod, tmp, "gesto", 1)
    if "non_risponde" not in d or d.get("chiamate") != 1:
        return f"un gesto con la linea persa si ripete o non si ferma: {d}"
    if d.get("memoria", {}).get("giu") or d.get("dorme"):
        return f"un gesto con la linea persa porta la macchina nel tetto corto: {d.get('memoria')}"
    d = linea(mod, tmp, "lettura", 2)
    if "non_risponde" not in d or d.get("chiamate") != 2 or not d.get("dorme"):
        return f"lettura con la linea persa due volte: attesa la macchina caduta dopo due chiamate, ottenuto {d}"
    return None


def vs13(mod: Path, tmp: Path) -> str | None:
    """(7/12/2026) Una macchina irraggiungibile cade subito, senza riprova; il disco quasi pieno va nel registro
    una volta all'ora per macchina."""
    d = linea(mod, tmp, "lettura", 1, "unreachable")
    if "non_risponde" not in d or d.get("chiamate") != 1 or not d.get("dorme"):
        return f"macchina irraggiungibile: attesa caduta senza riprova, ottenuto {d}"
    guida = tmp / "disco.py"
    guida.write_text("import json, sys\nsys.path.insert(0, sys.argv[1])\nimport volta_sonda as v\n"
                     "print(json.dumps([v.disco_pieno('Torre', 0.2), v.disco_pieno('Torre', 0.2), v.disco_pieno('Altra', 40)]))\n",
                     encoding="utf-8")
    env = {**os.environ, "VOLTA_REMOTI": str(tmp / "remoti-disco.json"), "VOLTA_REGISTRO": str(tmp / "reg-disco"),
           "HOME": str(tmp / "casa"), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(guida), str(mod)], capture_output=True, text=True, encoding="utf-8",
                       timeout=60, env=env)
    if r.stdout.strip().splitlines()[-1:] != ["[true, false, false]"]:
        return f"avviso disco: atteso [true, false, false] (scritto, non ripetuto, disco largo), ottenuto {r.stdout or r.stderr}"
    reg = [json.loads(x) for f in (tmp / "reg-disco").glob("*.jsonl") for x in f.read_text(encoding="utf-8").splitlines()]
    if [(e.get("evento"), e.get("macchina"), e.get("livello")) for e in reg] != [("disco", "Torre", "avviso")]:
        return f"avviso disco nel registro: {reg}"
    return None


SID = ID + "-aaaa-bbbb"


def tre_gesti(b: Banco, cartella: Path, sparita: bool) -> str | None:
    """congeda, congeda --auto e rispondi su una sessione ferma la cui ripresa cadrebbe: nessuno stop, e la
    risposta porta ciò che serve a Volta per scrivere il prompt nella sessione viva."""
    for nome, args, inizio in (("congeda", ["congeda", "qui", ID, SID, "--cartella", str(cartella)], "/fine congedo da Volta"),
                               ("congeda --auto", ["congeda", "qui", ID, SID, "--cartella", str(cartella), "--auto"], "/fine congedo da Volta"),
                               ("rispondi", ["rispondi", "qui", ID, SID, "--cartella", str(cartella), "--", "fai la B"], "fai la B")):
        # senza processo: sul codice sbagliato la ripresa non aspetta 15 s che la sessione si fermi
        d, g = b.sonda(*args, agenti=[riga("done")], processi=[])
        if g:
            return f"{nome} ferma o riprende una sessione che non può ripartire: {d}, claude ha ricevuto {g}"
        if d.get("rifiutata") is not True or d.get("fermata") is not False or d.get("fiducia") is not True:
            return f"{nome} non dice che la sessione è rimasta com'era: {d}"
        if not str(d.get("prompt", "")).startswith(inizio):
            return f"{nome} non torna il prompt da scrivere nella sessione viva: {d}"
        if (d.get("sparita") is True) != sparita:
            return f"{nome}: il segno sparita è {d.get('sparita')}, atteso {sparita}: {d}"
    return None


def vs14(mod: Path, tmp: Path) -> str | None:
    return tre_gesti(Banco(mod, tmp), tmp / "worktree-tolto", True)


def vs15(mod: Path, tmp: Path) -> str | None:
    if sys.platform != "darwin":
        return None
    b = Banco(mod, tmp)
    ls = b.bin / "ls"
    ls.write_text('#!/bin/sh\necho "ls: $2: Interrupted system call" >&2\nexit 1\n', encoding="utf-8")
    ls.chmod(0o755)
    lavoro = tmp / "lavoro"
    lavoro.mkdir()
    return tre_gesti(b, lavoro, False)


def vs16(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    lavoro = tmp / "lavoro"
    lavoro.mkdir()
    congeda = ["congeda", "qui", ID, SID, "--cartella", str(lavoro)]
    dopo = {"VS_AGENTI_DOPO": json.dumps([riga("idle", "idle", 43)])}
    for nome, r, ps, extra, motivo in (
            ("già fermata", riga("stopped"), [], {}, "già ferma"),
            ("che lavora", riga("working", "busy", 42), [], {}, "sta lavorando"),
            ("che aspetta una risposta", riga("waiting", "waiting", 42), [], {}, "aspetta una risposta"),
            ("agganciata", riga("idle", "idle", 42), [AGGANCIO], {}, "altra scheda"),
            ("con l'elenco che non si legge", riga("idle", "idle", 42), [], {"VS_AGENTI_ROTTO": "1"}, "non riesco a leggere")):
        for p_ in tmp.rglob("*.presa"):  # la prenotazione del congedo di prima (#7417)
            p_.unlink()
        d, g = b.sonda(*congeda, "--auto", agenti=[r], processi=ps, **dopo, **extra)
        if d.get("rifiutata") is not True or motivo not in d.get("errore", "") or g:
            return f"la chiusura automatica di una sessione {nome}: {d}, claude ha ricevuto {g}"
    for nome, args, stato in (("la chiusura automatica di una done senza processo", ["--auto"], "done"),
                              ("⌘W su una sessione già fermata", [], "stopped")):
        for p_ in tmp.rglob("*.presa"):  # la prenotazione del congedo di prima (#7417)
            p_.unlink()
        d, g = b.sonda(*congeda, *args, agenti=[riga(stato)], processi=[], **dopo)
        if d.get("ok") is not True or [x[0] for x in g] != ["stop", "--bg"] or g[1][1:3] != ["--resume", SID] \
                or not g[1][-1].startswith("/fine congedo da Volta"):
            return f"{nome} non passa dallo stop e da /fine: {d}, claude ha ricevuto {g}"
    return None


RIPRENDI = """import json, sys
sys.path.insert(0, sys.argv[1])
import volta_sposta as v
print(json.dumps(v.riprendi_su("qui", sys.argv[2], sys.argv[3], "prova")))
"""


def vs17(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    script = tmp / "riprendi.py"
    script.write_text(RIPRENDI, encoding="utf-8")
    accesa = json.dumps([riga("done", "idle", 42)])
    for stato in ("done", "stopped", "failed"):
        d, g = b.sonda(str(mod), ID + "-aaaa-bbbb", str(tmp), agenti=[riga(stato)], processi=[], script=script,
                       VS_AGENTI_DOPO=accesa)
        if d.get("id") != ID or d.get("sessionId") != ID + "-aaaa-bbbb" or g != [["respawn", ID]]:
            return f"Sposta non riaccende una sessione {stato} e spenta: {d}, claude ha ricevuto {g}"
    for nome, r in (("done con un processo", riga("done", "idle", 42)), ("done con solo il pid", riga("done", pid=42)),
                    ("che lavora", riga("working"))):
        d, g = b.sonda(str(mod), ID + "-aaaa-bbbb", str(tmp), agenti=[r], processi=[], script=script)
        if "non la riavvio" not in d.get("errore", "") or g:
            return f"Sposta riavvia una sessione {nome}: {d}, claude ha ricevuto {g}"
    d, g = b.sonda("azione", "qui", "respawn", ID, agenti=[riga("done")], processi=[])
    if not d.get("rifiutata") or g:
        return f"Riavvia dal menu passa su una sessione finita: {d}, {g}"
    return None


LEGGI_CASI = """import json, os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import volta_sposta as v
casa = sys.argv[2]
base = os.path.join(casa, "progetti")
prova = os.path.join(base, "prova")
app = os.path.join(casa, "app")
claude = os.path.join(casa, "claude")
os.environ.update(HERDR_APP_HOME=app, CLAUDE_CONFIG_DIR=claude)
tr = os.path.join(claude, "projects", "qui")
for d in (prova, app, tr):
    os.makedirs(d)
with open(os.path.join(app, "arturo.json"), "w", encoding="utf-8") as fh:
    json.dump({"base": base}, fh)
for x in (["init", "-q", "-b", "main"], ["-c", "user.name=p", "-c", "user.email=p@p", "commit", "-q", "--allow-empty", "-m", "uno"]):
    subprocess.run(["git", "-C", prova] + x, check=True)
with open(os.path.join(prova, "nuovo.txt"), "w") as fh:
    fh.write("x")
mac, win = "/Users/altra-casa/lavori", "C:\\\\Users\\\\altra\\\\lavori"
giri = {"ferma": [base, mac, mac + "/prova"], "windows": [base, win, win + "\\\\prova"], "turno": [base, mac + "/prova", base],
        "ritorno": [base, prova, mac, base], "mai": [base, prova, base], "ignota": [base, mac + "/manca", base]}
out = {}
for nome, cwd in giri.items():
    sid = nome + "-aaaa-bbbb"
    # la trascrizione sta nella cartella della base, come quella di una sessione nata o ripresa lì
    with open(os.path.join(tr, sid + ".jsonl"), "w", encoding="utf-8") as fh:
        for c in cwd:
            fh.write(json.dumps({"cwd": c}) + "\\n")
    cod = os.path.join(claude, "projects", "".join(x if x.isascii() and x.isalnum() else "-" for x in os.path.normpath(base)))
    os.makedirs(cod, exist_ok=True)
    os.replace(os.path.join(tr, sid + ".jsonl"), os.path.join(cod, sid + ".jsonl"))
    r = v.esegui("qui", v.LEGGI, {"cartella": base, "sid": sid})
    out[nome] = r.get("errore") or ((r.get("git") or {}).get("top"), (r.get("git") or {}).get("sporchi"))
print(json.dumps(out))
"""


def vs18(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    script = tmp / "leggi.py"
    script.write_text(LEGGI_CASI, encoding="utf-8")
    casa = Path(os.path.realpath(tmp)) / "leggi"
    d, _ = b.sonda(str(mod), str(casa), script=script)
    atteso = {"ferma": ["prova", 1], "windows": ["prova", 1], "turno": ["prova", 1], "ritorno": ["prova", 1],
              "mai": [None, None], "ignota": [None, None]}
    if d != atteso:
        return f"Sposta non trova il lavoro di una sessione arrivata da un'altra macchina: {d}"
    return None


HC_LENTO = r"""import os, sys, time
if os.path.exists(os.environ["VS_PRONTA"]):
    os.remove(os.environ["VS_PRONTA"]); print("letto"); sys.exit(0)
time.sleep(20)
"""
GUIDA_MUTA = r"""import json, sys, time
sys.path.insert(0, sys.argv[1])
import volta_sonda as v
v.FASI["silenzio"] = 3
def prova(nome, **k):
    try:
        v.remoto(nome, "x", **k)
    except v.NonRisponde:
        pass
    return bool(v.memoria(nome).get("giu"))
ora = time.monotonic
sentita = prova("sentita", attesa=30)
print(json.dumps({"sentita": [sentita, prova("sentita", attesa=3)], "stretta": prova("stretta", attesa=30, entro=ora() + 2),
                  "muta": prova("muta", attesa=30, entro=ora() + 4), "corta": prova("corta", attesa=2)}))
"""


def vs19(mod: Path, tmp: Path) -> str | None:
    (tmp / "hc.py").write_text(HC_LENTO, encoding="utf-8")
    (tmp / "guida.py").write_text(GUIDA_MUTA, encoding="utf-8")
    (tmp / "pronta").write_text("", encoding="utf-8")
    env = {**os.environ, "VOLTA_HC": json.dumps([sys.executable, str(tmp / "hc.py")]), "VS_PRONTA": str(tmp / "pronta"),
           "VOLTA_REMOTI": str(tmp / "remoti.json"), "VOLTA_REGISTRO": str(tmp / "reg"), "HOME": str(tmp / "casa")}
    r = subprocess.run([sys.executable, str(tmp / "guida.py"), str(mod)], capture_output=True, text=True, encoding="utf-8",
                       timeout=60, env=env)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return f"la guida non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    attesi = {"sentita": [False, False], "stretta": False, "muta": True, "corta": True}
    return None if d == attesi else f"macchine segnate giù: {d}, attese {attesi}"


def vs21(mod: Path, tmp: Path) -> str | None:
    b = Banco(mod, tmp)
    ora, viva = int(time.time() * 1000), [riga("idle", "idle", 42)]
    servizio, vera = f"101 1 /Users/u/.local/bin/claude attach {ID}", f"202 1 /opt/claude attach {ID}"

    def ferma(eta_min, processi, di=ID, gesto=("azione", "qui", "stop", ID, "--congedo"), agenti=viva):
        s = {"address": "t7", "labels": {"arturo.congedo": di}, "created_ms": ora - int(eta_min * 60000), "riga": servizio}
        d, g = b.sonda(*gesto, agenti=agenti, processi=processi, VS_SCHEDE=json.dumps([s]))
        return d, g, [x for x in b.hc() if x[0] == "kill"]
    d, g, k = ferma(30, [servizio])
    if d.get("ok") is not True or g != [["stop", ID]] or k != [["kill", "t7"]]:
        return f"un aggancio di servizio orfano ferma lo stop del congedo: {d}, {g}, {k}"
    d, g, k = ferma(30, [servizio], gesto=("azione", "qui", "rm", ID), agenti=[riga("done")])
    if d.get("ok") is not True or g != [["rm", ID]]:
        return f"un aggancio di servizio orfano ferma Elimina: {d}, {g}, {k}"
    for nome, args in (("giovane", (0.5, [servizio])), ("di un'altra sessione", (30, [servizio], "ff00ff00"))):
        d, g, k = ferma(*args)
        if not d.get("rifiutata") or g or k:
            return f"un aggancio di servizio {nome} non ferma lo stop, o viene chiuso: {d}, {g}, {k}"
    d, g, k = ferma(30, [servizio, vera])
    if not d.get("rifiutata") or g:
        return f"con una scheda vera accanto all'orfana lo stop passa: {d}, {g}, {k}"
    return None


def vs20(mod: Path, tmp: Path) -> str | None:
    import base64  # noqa: PLC0415
    casa, app = tmp / "casa", tmp / "app"
    repo = casa / "p"
    repo.mkdir(parents=True)
    app.mkdir()
    (app / "arturo.json").write_text(json.dumps({"base": str(casa)}), encoding="utf-8")
    env = {**os.environ, "HOME": str(casa), "HERDR_APP_HOME": str(app), "GIT_CONFIG_GLOBAL": os.devnull, "LC_ALL": "C"}
    env.pop("CLAUDE_CONFIG_DIR", None)

    def git(*a):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=x", "-c", "user.email=x@x", *a], capture_output=True,
                              text=True, env=env, check=True).stdout.strip()
    git("init", "-b", "main")
    git("commit", "--allow-empty", "-m", "uno")
    git("remote", "add", "origin", str(tmp / "manca"))
    testa = git("rev-parse", "HEAD")
    codice = "import sys; sys.path.insert(0, sys.argv.pop(1)); import volta_sposta as s; exec(s.PREPARA)"

    def prepara(commit):
        dati = {"rel": "p", "nome": "Torre", "git": {"top": "p", "principale": "p", "worktree": False, "ramo": "main",
                                                      "testa": commit, "url": str(tmp / "manca"), "remoto": commit, "sporchi": 0}}
        r = subprocess.run([sys.executable, "-c", codice, str(mod), base64.b64encode(json.dumps(dati).encode()).decode()],
                           capture_output=True, text=True, encoding="utf-8", timeout=60, env=env, stdin=subprocess.DEVNULL)
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return {"rotto": (r.stderr or r.stdout).strip()[-300:]}
    d = prepara(testa)
    if d.get("errore") or not d.get("cartella"):
        return f"col commit già lì il fetch che non va ferma Sposta: {d}"
    d = prepara("1" * 40)
    if "git fetch non va: fatal:" not in str(d.get("errore")):
        return f"senza il commit l'errore non dice la riga fatal di git: {d}"
    return None


CASI = {"VS01": vs01, "VS02": vs02, "VS03": vs03, "VS04": vs04, "VS05": vs05, "VS06": vs06, "VS07": vs07, "VS08": vs08, "VS09": vs09,
        "VS10": vs10, "VS11": vs11, "VS12": vs12, "VS13": vs13, "VS14": vs14, "VS15": vs15, "VS16": vs16, "VS17": vs17, "VS18": vs18, "VS19": vs19, "VS20": vs20, "VS21": vs21}

S = MOD + "/volta_sonda.py"
VELENI = [
    ("VS21", S, "    if n and chiudi_orfane():", "    if False:"),
    ("VS21", S, "time.time() * 1000 - float(nata) < ORFANA_MS", "False"),
    ("VS21", S, '"arturo.congedo=" + sid', '"arturo.congedo=" + sid[:4]'),
    ("VS21", S, '            chiedi("kill", a)', '            pass'),
    ("VS19", S, "                if muta(nome, t, pieno):\n", "                if True:\n"),
    ("VS19", S, "    return nome not in _sentite and t >= min(", "    return t >= min("),
    ("VS19", S, 't >= min(pieno, FASI["silenzio"])', "t >= pieno"),
    ("VS19", S, 't >= min(pieno, FASI["silenzio"])', 't >= FASI["silenzio"]'),
    ("VS20", MOD + "/volta_sposta.py", ' and g(repo, "cat-file", "-e", gi["testa"] + "^{commit}")[0] != 0:', ":"),
    ("VS20", MOD + "/volta_sposta.py", "(segnate or righe[-1:] or", "(righe[-1:] or"),
    ("VS18", MOD + "/volta_sposta.py", "cartella, ultima, arrivata) if", "cartella, ultima) if"),
    ("VS18", MOD + "/volta_sposta.py", "if any(altrove(c) for c in giro):", "if giro:"),
    ("VS18", MOD + "/volta_sposta.py", 'c.replace("\\\\", "/").split("/") if x]', 'c.split("/") if x]'),
    ("VS18", MOD + "/volta_sposta.py", "        elif os.path.realpath(c) != os.path.realpath(base):\n            arrivata = c\n", ""),
    ("VS17", MOD + "/volta_sposta.py", '"respawn", suo, regola="ripresa")', '"respawn", suo)'),
    ("VS17", S, 'regola if regola and verbo in ("stop", "respawn", "prova") else', 'regola if regola and verbo in ("stop", "prova") else'),
    ("VS17", S, 'accesa = bool(s) and (s.get("pid") or stato in ("busy", "working", "running", "starting"))',
     'accesa = bool(s) and stato in ("busy", "working", "running", "starting")'),
    ("VS17", S, 'accesa = bool(s) and (s.get("pid") or stato in ("busy", "working", "running", "starting"))', 'accesa = bool(s) and s.get("pid")'),
    ("VS14", S, '[:120], sparita=True)', "[:120])"),
    ("VS14", S, '**segni(d, "permesso", "sparita"))', '**segni(d, "permesso"))'),
    ("VS14", S, 'if prova.get("sparita") or prova.get("permesso"):', 'if prova.get("permesso"):'),
    ("VS14", S, '"fermata": False, "prompt": prompt, "fiducia": True}, **segni(prova, "sparita"))', '"fermata": False}, **segni(prova, "sparita"))'),
    ("VS15", S, "% (c, appesa), permesso=True)", "% (c, appesa))"),
    ("VS15", S, 'if prova.get("sparita") or prova.get("permesso"):', 'if prova.get("sparita"):'),
    ("VS16", S, 'regola="congedo-auto" if auto else "congedo",', 'regola="congedo",'),
    ("VS16", S, 'regola="congedo-auto" if auto else "congedo",', 'regola="congedo-auto",'),
    ("VS16", S, '    if stato == "stopped":\n        no("è già ferma")\n', ""),
    ("VS16", S, '    if stato == "stopped":\n        no("è già ferma")\n', '    if stato in ferme:\n        no("è già ferma")\n'),
    ("VS16", S, '    if stato in ("starting", "busy", "working", "running", "waiting", "blocked"):', "    if False:"),
    ("VS16", S, '    if s is False:\n        no("non riesco a leggere lo stato della sessione")\n    if stato == "stopped":', '    if stato == "stopped":'),
    ("VS16", S, '"waiting", "blocked"):\n        no(detto, True)\n    if agganci():\n        no("è aperta in un\'altra scheda", True)\nelif regola == "risposta":',
     '"waiting", "blocked"):\n        no(detto, True)\nelif regola == "risposta":'),
    ("VS12", S, '    return isinstance(e, dict) and e.get("kind") == "unavailable" and "lost the line" in str(e.get("message", ""))',
     "    return False"),
    ("VS12", S, "        tentativi = 2 if riprova else 1", "        tentativi = 1"),
    ("VS12", S, "                if riprova:\n                    caduta(nome)\n", "                caduta(nome)\n"),
    ("VS13", S, "    ricorda(nome, disco=time.time())\n", ""),
    ("VS13", S, "            if not (riga and linea_persa(riga)):", "            if not riga:"),
    ("VS11", S, "    return sum(1 for d in segni if not d or d not in via)", "    return len(segni)"),
    ("VS11", S, "            if pid in core:\n                return core[pid]\n", ""),
    ("VS11", S, "ora - float(m.get(\"since_ms\") or ora) < SPENTA_MS", "False"),
    ("VS01", S, '    if s and (s.get("pid") or stato not in ferme):', '    if s and stato not in ferme:'),
    ("VS01", S, '    if s and agganci():\n        no("è aperta in una scheda", True)', '    if False:\n        pass'),
    ("VS01", S, '    if s is False:\n        no("non riesco a leggere lo stato della sessione")\n    if s and (s.get', '    if s and (s.get'),
    ("VS02", S, '    if s and stato not in ("failed", "crashed", "stopped"):', '    if s and stato in ("busy",):'),
    ("VS03", S, 'elif regola == "congedo":\n    if agganci():\n        no("è aperta in un\'altra scheda", True)', 'elif regola == "congedo":\n    if False:\n        pass'),
    ("VS03", S, r'''r'^(?:"[^"]*[\\/]claude(?:\.exe)?"|(?:\S*[\\/])?claude(?:\.exe)?)\s+attach\s+' ''', r'''r'claude(?:\.exe)?"?\s+attach\s+' '''),
    ("VS03", S, "+ re.escape(sid) + r'(?:\\s|$)'", "+ re.escape(sid)"),
    ("VS03", S, '              else "congedo" if congedo and verbo == "stop" or verbo == "prova" else None)',
     '              else "congedo" if verbo == "stop" else None)'),
    ("VS04", S, '    if fermata.get("rifiutata"):', '    if False:'),
    ("VS05", S, '        if r.get("rifiutata") and r.get("viva"):', '        if False:'),
    ("VS06", S, '        registro.registra("prima"', '        (lambda *a, **k: None)("prima"'),
    ("VS06", S, "    rc, out, err, _ = remoto(nome, codice, ([prima] if prima else []) + list(args), entro=entro,",
     "    rc, out, err, _ = remoto(nome, codice, list(args), entro=entro,"),
    ("VS09", S, "\n\ncompleta_path()\n", "\n\n"),
    ("VS10", S, 'if os.path.exists(os.path.join(radice, "hooks", "giudice-permessi.py")):\n    uscita["giudice"]', 'if True:\n    uscita["giudice"]'),
    ("VS10", S, 'uscita["giudice"] = "spento" if os.path.exists(os.path.join(radice, "cache", "giudice-spento")) else "acceso"',
     'uscita["giudice"] = "acceso"'),
    ("VS08", MOD + "/volta.js", '      const r = await azioneSessione(p.s, p.fai, { congedo: true, seFerma: p.fai === "stop" && p.s.stato === "ferma" })', '      const r = await azioneSessione(p.s, p.fai)'),
    ("VS08", MOD + "/congedo.js", 'if (r?.rifiutata && p.fai !== "rm")', 'if (false)'),
    ("VS08", MOD + "/aperture.js", "  const a = await prepara(s);\n  if (a.errore) return { errore: `La sessione non si riapre",
     "  const a = await prepara(s, true);\n  if (a.errore) return { errore: `La sessione non si riapre"),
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
    if os.name == "nt":
        print("volta-sonda: il claude finto è uno script con shebang, su Windows il banco si salta")
        return 0
    if "--avvelena" in argv:
        return avvelena(REPO)
    rossi = prova(REPO)
    # i veleni senza testo da rompere si vedono a ogni giro, non solo con --avvelena (#6112): il 19/11/2026
    # VS03 e VS06 non trovavano più il loro testo e l'avvelena si fermava al primo
    for caso, rel, giusto, _ in VELENI:
        n = (REPO / rel).read_text(encoding="utf-8").count(giusto)
        if n != 1:
            rossi.append(f"{caso} veleno senza testo da rompere: {giusto[:60]!r} c'è {n} volte in {rel}")
    for r in rossi:
        print("ROSSO", r)
    print(f"volta-sonda: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
