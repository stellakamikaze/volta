#!/usr/bin/env python3
"""Banco di arturo/volta_mod.py su un repository git finto: niente rete, niente Volta vera.

  python3 volta/test-volta-mod.py              VM01-VM12 sullo script vero
  python3 volta/test-volta-mod.py --avvelena   ogni veleno rompe una copia dello script: il suo caso deve uscire rosso

VM01 spento senza mod_sorgente: niente clone, exit 0
VM02 prima installazione: mod copiato, VERSIONE con l'impronta della cartella, layout, tema e lanciatore accanto
VM03 seconda corsa senza novità: ALLINEATO, il mod non viene riscritto
VM04 commit nuovo: AGGIORNATO, file nuovo presente, file tolto sparito, il mod di prima in volta-mod/prima
VM05 controllo del mod rosso: resta il mod di prima, la versione è rifiutata e non si riprova
VM06 repository irraggiungibile: exit 1, esito errore con giu_da, il mod resta
VM07 manuale: niente fetch; automatico lo riaccende
VM08 lucchetto preso: OCCUPATO, niente installazione; un lucchetto vecchio si ignora
VM09 rinomina rifiutata: i file si sostituiscono uno alla volta, main.js per ultimo, stesso risultato
VM10 installa --da: mod a mano con versione locale, che il controllo tiene per TENUTA_LOCALE ore e poi sostituisce
VM11 keys.json e arturo.json della persona restano com'erano
VM12 lo script si sostituisce solo con una copia che parte; la versione non cambia se il ramo viene ribasato
VM13 git parla con l'ssh che la macchina ha scelto (core.sshCommand), con BatchMode: su Windows quello di serie
     non vede l'agente dove sta la chiave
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

QUI = Path(__file__).resolve().parent
SCRIPT = QUI.parent / "arturo" / "volta_mod.py"
CASI = ["VM%02d" % i for i in range(1, 14)]

# herdr-app finto: `check <cartella>` esce 1 se nella cartella c'è il file ROTTO, e segna la chiamata.
HERDR_FINTO = r"""import os, sys
with open(os.environ["VM_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\n")
sys.exit(1 if os.path.exists(os.path.join(sys.argv[2], "ROTTO")) else 0)
"""


def g(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=banco", "-c", "user.email=banco@example.invalid", *args],
                       cwd=str(cwd), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout.strip()


class Banco:
    """Un repository finto con arturo/, una cartella di Volta di prova e lo script da provare."""

    def __init__(self, t: Path, script: Path):
        self.t, self.script = t, script
        self.repo = t / "repo"
        self.app = t / "app"
        self.cache = t / "cache"
        self.log = t / "herdr.log"
        finto = t / "herdr_finto.py"
        finto.write_text(HERDR_FINTO, encoding="utf-8")
        self.env = dict(os.environ, HERDR_APP_HOME=str(self.app), VOLTA_CACHE=str(self.cache), VM_LOG=str(self.log),
                        VOLTA_HERDR_APP=json.dumps([sys.executable, str(finto)]), VOLTA_NO_AGENTE="1")
        self.env.pop("VOLTA_RINOMINA_NEGATA", None)
        a = self.repo / "arturo"
        (a / "mods/arturo").mkdir(parents=True)
        (a / "layouts").mkdir()
        (a / "themes").mkdir()
        (a / "mods/arturo/main.js").write_text("// uno\n", encoding="utf-8")
        (a / "mods/arturo/vecchio.js").write_text("// da togliere\n", encoding="utf-8")
        (a / "layouts/arturo.json").write_text("{}\n", encoding="utf-8")
        (a / "themes/arturo.json").write_text("{}\n", encoding="utf-8")
        (a / "volta-claude.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        shutil.copy2(str(script), str(a / "volta_mod.py"))
        (self.repo / "altro.txt").write_text("fuori dalla fonte\n", encoding="utf-8")
        g(self.repo.parent, "init", "-q", "-b", "volta", str(self.repo))
        g(self.repo, "config", "uploadpack.allowFilter", "true")
        self.salva("uno")
        self.app.mkdir()
        (self.app / "arturo.json").write_text(json.dumps({"base": "/x", "mod_sorgente": self.url()}), encoding="utf-8")
        (self.app / "keys.json").write_text('{"della":"persona"}', encoding="utf-8")

    def url(self) -> str:
        return self.repo.as_uri()

    def salva(self, messaggio: str) -> None:
        g(self.repo, "add", "-A")
        g(self.repo, "commit", "-q", "-m", messaggio)

    def lancia(self, *args: str, **env: str) -> tuple[int, str]:
        r = subprocess.run([sys.executable, str(self.script), *args], capture_output=True, text=True,
                           env={**self.env, **env}, timeout=120)
        return r.returncode, (r.stdout + r.stderr).strip()

    def mod(self) -> Path:
        return self.app / "mods/arturo"

    def versione(self) -> dict:
        try:
            return json.loads((self.mod() / "VERSIONE").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def stato(self) -> dict:
        try:
            return json.loads((self.cache / "mod-stato.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def controlli(self) -> int:
        return len(self.log.read_text(encoding="utf-8").splitlines()) if self.log.exists() else 0


def vm01(b: Banco):
    (b.app / "arturo.json").write_text('{"base": "/x"}', encoding="utf-8")
    rc, out = b.lancia("controlla")
    if rc != 0 or "SPENTO" not in out or (b.cache / "mod-git").exists() or b.mod().exists():
        return f"senza mod_sorgente: rc {rc}, {out}"


def vm02(b: Banco):
    rc, out = b.lancia("controlla")
    albero = g(b.repo, "rev-parse", "HEAD:arturo")
    v = b.versione()
    if rc != 0 or "AGGIORNATO" not in out:
        return f"prima installazione: rc {rc}, {out}"
    if v.get("versione") != albero or v.get("corta") != albero[:7] or not v.get("installato"):
        return f"VERSIONE {v}, attesa l'impronta {albero}"
    for f in ("mods/arturo/main.js", "layouts/arturo.json", "themes/arturo.json", "volta-claude", "volta_mod.py"):
        if not (b.app / f).is_file():
            return f"dopo la prima installazione manca {f}"
    if (b.cache / "mod-git/altro.txt").exists():
        return "il clone ha scaricato anche i file fuori dalla fonte"
    if b.controlli() != 1:
        return f"herdr-app check chiamato {b.controlli()} volte, attesa 1"


def vm03(b: Banco):
    b.lancia("controlla")
    prima = b.versione().get("installato")
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out or b.versione().get("installato") != prima or b.controlli() != 1:
        return f"seconda corsa: rc {rc}, {out}, controlli {b.controlli()}"
    if b.stato().get("esito") != "allineato":
        return f"stato {b.stato()}"


def vm04(b: Banco):
    b.lancia("controlla")
    (b.repo / "arturo/mods/arturo/main.js").write_text("// due\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/nuovo.js").write_text("// nuovo\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/vecchio.js").unlink()
    b.salva("due")
    rc, out = b.lancia("controlla")
    m = b.mod()
    if rc != 0 or "AGGIORNATO" not in out or (m / "main.js").read_text(encoding="utf-8") != "// due\n":
        return f"commit nuovo: rc {rc}, {out}"
    if not (m / "nuovo.js").exists() or (m / "vecchio.js").exists():
        return f"file dopo l'aggiornamento: {sorted(p.name for p in m.iterdir())}"
    if (b.app / "volta-mod/prima/arturo/main.js").read_text(encoding="utf-8") != "// uno\n":
        return "il mod di prima non sta in volta-mod/prima"
    if (b.app / "volta-mod/nuovo").exists():
        return "la copia di lavoro è rimasta in volta-mod/nuovo"
    if b.versione().get("versione") != g(b.repo, "rev-parse", "HEAD:arturo") or b.stato().get("esito") != "aggiornato":
        return f"VERSIONE o stato dopo l'aggiornamento: {b.versione()}, {b.stato()}"


def vm05(b: Banco):
    b.lancia("controlla")
    buona = b.versione()
    (b.repo / "arturo/mods/arturo/ROTTO").write_text("x", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/main.js").write_text("// rotto\n", encoding="utf-8")
    b.salva("rotto")
    rc, out = b.lancia("controlla")
    if rc != 1 or "RIFIUTATO" not in out:
        return f"mod rotto: rc {rc}, {out}"
    if b.versione() != buona or (b.mod() / "main.js").read_text(encoding="utf-8") != "// uno\n" or (b.mod() / "ROTTO").exists():
        return "un mod col controllo rosso ha preso il posto di quello buono"
    n = b.controlli()
    rc, out = b.lancia("controlla")
    if rc != 1 or "RIFIUTATA" not in out or b.controlli() != n:
        return f"la versione rifiutata è stata riprovata: rc {rc}, {out}"
    (b.repo / "arturo/mods/arturo/ROTTO").unlink()
    b.salva("riparato")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"dopo la riparazione: rc {rc}, {out}"


def vm06(b: Banco):
    b.lancia("controlla")
    buona = b.versione()
    shutil.move(str(b.repo), str(b.t / "repo-via"))
    rc, out = b.lancia("controlla")
    s = b.stato()
    if rc != 1 or "ERRORE" not in out or s.get("esito") != "errore" or not s.get("giu_da") or not s.get("motivo"):
        return f"repository sparito: rc {rc}, {out}, {s}"
    primo = s["giu_da"]
    b.lancia("controlla")
    if b.stato().get("giu_da") != primo:
        return "giu_da cambia a ogni errore: il mod non saprebbe da quanto manca il controllo"
    if b.versione() != buona:
        return "senza repository il mod è cambiato"
    shutil.move(str(b.t / "repo-via"), str(b.repo))
    rc, out = b.lancia("controlla")
    if rc != 0 or b.stato().get("giu_da"):
        return f"tornato il repository: rc {rc}, {out}, {b.stato()}"


def vm07(b: Banco):
    rc, out = b.lancia("manuale")
    rc2, out2 = b.lancia("controlla")
    if rc != 0 or rc2 != 0 or "MANUALE" not in out2 or b.mod().exists() or (b.cache / "mod-git").exists():
        return f"manuale: {out} / {out2}"
    b.lancia("automatico")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"automatico non riaccende: rc {rc}, {out}"
    if json.loads((b.app / "arturo.json").read_text(encoding="utf-8")).get("mod_sorgente") != b.url():
        return "manuale e automatico hanno perso la sorgente"


def vm08(b: Banco):
    l = b.cache / "mod.lucchetto"
    l.mkdir(parents=True)
    rc, out = b.lancia("controlla")
    if rc != 0 or "OCCUPATO" not in out or b.mod().exists():
        return f"lucchetto preso: rc {rc}, {out}"
    vecchio = time.time() - 3600
    os.utime(str(l), (vecchio, vecchio))
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or l.exists():
        return f"lucchetto vecchio: rc {rc}, {out}, resta {l.exists()}"


def vm09(b: Banco):
    b.lancia("controlla")
    (b.repo / "arturo/mods/arturo/main.js").write_text("// due\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/nuovo.js").write_text("// nuovo\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/vecchio.js").unlink()
    b.salva("due")
    rc, out = b.lancia("controlla", VOLTA_RINOMINA_NEGATA="1")
    m = b.mod()
    if rc != 0 or "(file)" not in out:
        return f"rinomina rifiutata: rc {rc}, {out}"
    if (m / "main.js").read_text(encoding="utf-8") != "// due\n" or not (m / "nuovo.js").exists() or (m / "vecchio.js").exists():
        return f"un file alla volta: {sorted(p.name for p in m.iterdir())}"
    if [p.name for p in m.iterdir() if p.name.endswith(".nuovo")]:
        return "restano file .nuovo a metà"
    if b.versione().get("versione") != g(b.repo, "rev-parse", "HEAD:arturo"):
        return "VERSIONE non aggiornata nello scambio per file"
    if (b.app / "volta-mod/prima/arturo/main.js").read_text(encoding="utf-8") != "// uno\n":
        return "nello scambio per file il mod di prima non è stato tenuto"
    if (m / "main.js").stat().st_mtime < max(p.stat().st_mtime for p in m.iterdir() if p.name != "main.js" and p.name != "VERSIONE"):
        return "main.js non è l'ultimo file scritto: il mod ricaricherebbe a copia non finita"


def vm10(b: Banco):
    b.lancia("controlla")
    mano = b.t / "mano/arturo"
    (mano / "mods/arturo").mkdir(parents=True)
    (mano / "mods/arturo/main.js").write_text("// a mano\n", encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(mano))
    if rc != 0 or not str(b.versione().get("versione", "")).startswith("locale"):
        return f"installa --da: rc {rc}, {out}, {b.versione()}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "LOCALE" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// a mano\n":
        return f"il controllo ha sostituito un mod appena installato a mano: {out}"
    v = b.versione()
    v["installato"] = time.time() - 7 * 3600
    (b.mod() / "VERSIONE").write_text(json.dumps(v), encoding="utf-8")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// uno\n":
        return f"dopo le ore di tenuta il mod del repository non torna: {out}"
    rc, out = b.lancia("installa", "--da", str(b.t / "non-esiste"))
    if rc != 1:
        return f"installa da una cartella che non c'è: rc {rc}, {out}"


def vm11(b: Banco):
    b.lancia("controlla")
    if (b.app / "keys.json").read_text(encoding="utf-8") != '{"della":"persona"}':
        return "keys.json della persona è cambiato"
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    if c != {"base": "/x", "mod_sorgente": b.url()}:
        return f"arturo.json è cambiato: {c}"
    rc, out = b.lancia("attiva", "file:///altro", "--ramo", "prova")
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    if rc != 0 or c != {"base": "/x", "mod_sorgente": "file:///altro", "mod_ramo": "prova"}:
        return f"attiva: rc {rc}, {out}, {c}"


def vm12(b: Banco):
    b.lancia("controlla")
    buono = (b.app / "volta_mod.py").read_text(encoding="utf-8")
    albero = b.versione().get("versione")
    (b.repo / "arturo/volta_mod.py").write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
    b.salva("script rotto")
    rc, out = b.lancia("controlla")
    if rc != 0 or (b.app / "volta_mod.py").read_text(encoding="utf-8") != buono:
        return f"uno script che non parte ha sostituito quello buono: rc {rc}, {out}"
    # Un ramo ribasato: stessi file, commit diverso. Niente reinstallazione.
    g(b.repo, "reset", "-q", "--hard", "HEAD~1")
    g(b.repo, "commit", "-q", "--amend", "-m", "uno, riscritto")
    if g(b.repo, "rev-parse", "HEAD:arturo") != albero:
        return "il banco non ha ricostruito la stessa cartella"
    n = b.controlli()
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:  # dallo script rotto si torna al primo: una installazione
        return f"dopo il ritorno alla cartella di prima: rc {rc}, {out}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out or b.controlli() != n + 1:
        return f"un ramo riscritto con la stessa cartella ha fatto reinstallare: {out}"


def vm13(b: Banco):
    # Un ssh finto scelto con core.sshCommand: segna come è stato chiamato ed esce 1, come un accesso rifiutato.
    spia = b.t / "ssh-chiamato.txt"
    finto = b.t / "ssh_finto.py"
    finto.write_text("import sys\nopen(%r, 'a', encoding='utf-8').write(' '.join(sys.argv[1:]) + '\\n')\nsys.exit(1)\n"
                     % str(spia), encoding="utf-8")
    globale = b.t / "gitconfig"
    globale.write_text('[core]\n\tsshCommand = "\\"%s\\" \\"%s\\""\n'
                       % (Path(sys.executable).as_posix(), finto.as_posix()), encoding="utf-8")
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    c["mod_sorgente"] = "git@example.invalid:nessuno/niente.git"
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    env = {"GIT_CONFIG_GLOBAL": str(globale), "GIT_CONFIG_NOSYSTEM": "1"}
    rc, out = b.lancia("controlla", **env)
    chiamate = spia.read_text(encoding="utf-8") if spia.exists() else ""
    if rc != 1 or "BatchMode=yes" not in chiamate or "example.invalid" not in chiamate:
        return f"l'ssh di core.sshCommand non è stato usato: rc {rc}, {out}, chiamate {chiamate[:160]!r}"


PROVE = {"VM01": vm01, "VM02": vm02, "VM03": vm03, "VM04": vm04, "VM05": vm05, "VM06": vm06,
         "VM07": vm07, "VM08": vm08, "VM09": vm09, "VM10": vm10, "VM11": vm11, "VM12": vm12, "VM13": vm13}

# (caso che deve uscire rosso, testo dello script, testo rotto)
VELENI = [
    ("VM13", 'ssh_di_git() + " -o BatchMode=yes -o ConnectTimeout=15"', '"ssh -o BatchMode=yes -o ConnectTimeout=15"'),
    ("VM01", 'if not isinstance(url, str) or not url:', 'if False:'),
    ("VM02", '_, albero = git(["rev-parse", "HEAD:" + CARTELLA], cwd=clone)', '_, albero = git(["rev-parse", "HEAD"], cwd=clone)'),
    ("VM02", 'rc, out = git(["sparse-checkout", "set", "--no-cone", "/" + CARTELLA + "/"], cwd=clone)', 'rc, out = 0, ""'),
    ("VM03", '        if versione["versione"] == v:', '        if False:'),
    ("VM04", '        os.replace(str(mod), str(prima))\n    except OSError:', '        shutil.rmtree(str(mod))\n    except OSError:'),
    ("VM05", '    if motivo:\n        shutil.rmtree(nuovo.parent, ignore_errors=True)\n        return False, motivo', '    if False:\n        return False, motivo'),
    ("VM05", 'if leggi(stato_file()).get("rifiutata") == versione["versione"]:', 'if False:'),
    ("VM06", '        d["giu_da"] = prima.get("giu_da") or d["controllato"]', '        d["giu_da"] = d["controllato"]'),
    ("VM07", '    if c.get("mod_modo") == "manuale":', '    if False:'),
    ("VM08", '        l.mkdir()\n        return l', '        l.mkdir(exist_ok=True)\n        return l'),
    ("VM08", 'if l.exists() and time.time() - l.stat().st_mtime > LUCCHETTO_VECCHIO:', 'if False:'),
    ("VM09", '        if rel not in nuovi and "__pycache__" not in rel:', '        if False:'),
    ("VM09", 'for rel in sorted(nuovi, key=lambda r: (r == "main.js", r)):', 'for rel in sorted(nuovi, key=lambda r: (r != "main.js", r)):'),
    ("VM10", 'if v.startswith("locale") and time.time() - float(installato.get("installato") or 0) < TENUTA_LOCALE * 3600:', 'if False:'),
    ("VM11", '    c.pop("mod_modo", None)\n    scrivi(app / "arturo.json", c)\n    qui', '    c = {"mod_sorgente": argv[0]}\n    scrivi(app / "arturo.json", c)\n    qui'),
    ("VM12", '        if parte:\n            tmp = app / "volta_mod.py.nuovo"', '        if True:\n            tmp = app / "volta_mod.py.nuovo"'),
    ("VM12", '_, albero = git(["rev-parse", "HEAD:" + CARTELLA], cwd=clone)', '_, albero = git(["rev-parse", "HEAD"], cwd=clone)'),
]


def gira(script: Path, casi: list) -> dict:
    esiti = {}
    for nome in casi:
        t = Path(tempfile.mkdtemp(prefix="vm-"))
        try:
            esiti[nome] = PROVE[nome](Banco(t, script))
        except Exception as e:  # noqa: BLE001 un caso che scoppia è rosso, col motivo
            esiti[nome] = "eccezione: %s" % e
        finally:
            shutil.rmtree(t, ignore_errors=True)
    return esiti


def main() -> int:
    if "--avvelena" in sys.argv:
        testo = SCRIPT.read_text(encoding="utf-8")
        buchi = 0
        for caso, vecchio, nuovo in VELENI:
            if testo.count(vecchio) != 1:
                print(f"VELENO {caso} NON ATTACCA: il testo da rompere c'è {testo.count(vecchio)} volte: {vecchio[:60]}")
                buchi += 1
                continue
            t = Path(tempfile.mkdtemp(prefix="vm-veleno-"))
            rotto = t / "volta_mod.py"
            rotto.write_text(testo.replace(vecchio, nuovo), encoding="utf-8")
            motivo = gira(rotto, [caso])[caso]
            shutil.rmtree(t, ignore_errors=True)
            if motivo:
                print(f"VELENO {caso} ROSSO: {motivo[:120]}")
            else:
                print(f"VELENO {caso} VERDE: il caso non vede la rottura: {vecchio[:60]}")
                buchi += 1
        print(f"veleni: {len(VELENI) - buchi}/{len(VELENI)} rossi")
        return 1 if buchi else 0
    esiti = gira(SCRIPT, CASI)
    for nome in CASI:
        print(f"{nome} VERDE" if not esiti[nome] else f"{nome} ROSSO: {esiti[nome]}")
    rossi = [n for n in CASI if esiti[n]]
    print(f"volta-mod: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
