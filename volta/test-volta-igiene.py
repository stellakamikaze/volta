#!/usr/bin/env python3
"""Banco di volta/igiene.py, il controllo dei nomi privati (F8 lotto 8, 30/11/2026). Repository git finti in una
cartella temporanea e un termine finto, che entra solo come impronta (VOLTA_IGIENE_IMPRONTE_EXTRA). Niente rete.

  python3 volta/test-volta-igiene.py              IG01-IG09 sullo script vero
  python3 volta/test-volta-igiene.py --avvelena   ogni veleno rompe una copia dello script: il suo caso deve uscire rosso

IG01 un repository senza nomi esce con 0 e dice "pulito"
IG02 il termine in un file: esce con 1, dice file e riga, e il rapporto non ripete il termine
IG03 il termine scritto con un punto in mezzo, una lettera cirillica o un carattere invisibile esce rosso lo stesso
IG04 le ECCEZIONI valgono solo per il loro percorso: lo stesso termine in un altro file esce rosso
IG05 il termine nel messaggio di un commit dell'intervallo esce rosso; fuori dall'intervallo no
IG06 con --commit si leggono i file del commit, non la cartella di lavoro
IG07 PROGETTI entra nel controllo di default, da riga di comando e da controlla()
IG08 il job nomi-privati di ci.yml lancia lo script con --commit sulle pull request, fuori dai fork; volta.yml
     lancia questo banco
IG09 il termine in un file UTF-16 (con BOM, e LE senza BOM) esce rosso; un binario con gli zeri sparsi no (#7325)
"""
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
SCRIPT = QUI / "igiene.py"
RADICE = QUI.parent
FINTO = "zibaldone"  # il termine finto: nessun file del repository lo usa come nome privato
IMPRONTA = hashlib.sha256(FINTO.encode()).hexdigest()

VELENI = [
    ("IG01", 'print("I03 igiene: pulito")\n    return 0', 'return 1'),
    ("IG02", 'problemi.append(f"{nome}:{riga} ({h})")', 'pass'),
    ("IG03", 't = unicodedata.normalize("NFKC", testo).translate(CONFUSABILI)\n    fuori, riga, fine',
     't = testo\n    fuori, riga, fine'),
    ("IG04", "if (nome, h) not in ECCEZIONI:", "if not any(n == nome or True for n, _ in ECCEZIONI):"),
    ("IG05", "        for riga, h in trova(testo, impronte):\n            problemi.append(f\"commit",
     "        for riga, h in []:\n            problemi.append(f\"commit"),
    ("IG06", "    if commit:\n        file = file_del_commit(repo, commit)", "    if False:\n        file = file_del_commit(repo, commit)"),
    ("IG07", "GLOBALE | PROGETTI | extra", "GLOBALE | extra"),
    ("IG09", "    testo = testo_di(dati)\n", "    testo = None if b\"\\0\" in dati[:8192] else testo_di(dati)\n"),
]


def git(cwd: Path, *a: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@example.invalid",
           "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@example.invalid"}
    r = subprocess.run(["git", "-C", str(cwd), "-c", "commit.gpgsign=false", *a], capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()}")
    return r.stdout.strip()


def repo_finto(base: Path, file: dict, messaggio: str = "primo") -> Path:
    r = base / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    for nome, testo in file.items():
        (r / nome).parent.mkdir(parents=True, exist_ok=True)
        if isinstance(testo, bytes):
            (r / nome).write_bytes(testo)
        else:
            (r / nome).write_text(testo, encoding="utf-8")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", messaggio)
    return r


def corri(script: Path, repo: Path, *a: str, extra: bool = True):
    env = {**os.environ}
    env.pop("VOLTA_IGIENE_IMPRONTE_EXTRA", None)
    if extra:
        env["VOLTA_IGIENE_IMPRONTE_EXTRA"] = IMPRONTA
    r = subprocess.run([sys.executable, "-I", str(script), "--repo", str(repo), *a], capture_output=True, text=True,
                       env=env, timeout=120)
    return r.returncode, r.stdout + r.stderr


def modulo(script: Path):
    spec = importlib.util.spec_from_file_location("igiene_sotto_prova", script)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ig01(script, tmp):
    r = repo_finto(tmp, {"a.txt": "niente di privato qui\n"})
    rc, out = corri(script, r, "--intervallo", "HEAD")
    if rc != 0 or "pulito" not in out:
        return f"repository pulito: rc {rc}, {out.strip()[:200]}"


def ig02(script, tmp):
    r = repo_finto(tmp, {"a.txt": "riga uno\nqui c'è lo Zibaldone\n"})
    rc, out = corri(script, r, "--intervallo", "HEAD")
    if rc != 1 or "a.txt:2" not in out or IMPRONTA[:12] not in out:
        return f"il termine nel file non esce rosso con file e riga: rc {rc}, {out.strip()[:200]}"
    if FINTO in out.lower():
        return "il rapporto ripete il termine"


def ig03(script, tmp):
    forme = ["zib.aldone", "zibaldonе", "zib​aldone", "ZIB-\naldone"]  # la e finale cirillica
    for i, forma in enumerate(forme):
        base = tmp / str(i)
        base.mkdir()
        r = repo_finto(base, {"a.txt": f"testo {forma} testo\n"})
        rc, out = corri(script, r, "--intervallo", "HEAD")
        if rc != 1:
            return f"la forma {forma!r} passa: rc {rc}, {out.strip()[:200]}"


def ig04(script, tmp):
    m = modulo(script)
    m.ECCEZIONI = frozenset({("eccezione/main.js", IMPRONTA[:12])})
    r = repo_finto(tmp, {"eccezione/main.js": "zibaldone\n", "altro/main.js": "ok\n"})
    p = m.controlla(r, "HEAD", {IMPRONTA})
    if p:
        return f"l'eccezione non vale per il suo percorso: {p}"
    (r / "altro/main.js").write_text("zibaldone\n", encoding="utf-8")
    p = m.controlla(r, "HEAD", {IMPRONTA})
    if p != ["altro/main.js:1 (%s)" % IMPRONTA[:12]]:
        return f"l'eccezione vale anche fuori dal suo percorso: {p}"


def ig05(script, tmp):
    r = repo_finto(tmp, {"a.txt": "ok\n"}, messaggio="sistemato lo zibaldone")
    git(r, "commit", "-q", "--allow-empty", "-m", "secondo")
    rc, out = corri(script, r, "--intervallo", "HEAD")
    if rc != 1 or "commit" not in out or "riga 1 del messaggio" not in out:
        return f"il termine nel messaggio non esce rosso: rc {rc}, {out.strip()[:200]}"
    rc, out = corri(script, r, "--intervallo", "HEAD~1..HEAD")
    if rc != 0:
        return f"un commit fuori dall'intervallo esce rosso: rc {rc}, {out.strip()[:200]}"


def ig06(script, tmp):
    r = repo_finto(tmp, {"a.txt": "zibaldone\n"})
    git(r, "rm", "-q", "a.txt")
    git(r, "commit", "-q", "-m", "tolto")
    (r / "costruito.txt").write_text("zibaldone, un file della build\n", encoding="utf-8")
    rc, out = corri(script, r, "--commit", "HEAD", "--intervallo", "HEAD~1..HEAD")
    if rc != 0:
        return f"--commit legge la cartella di lavoro: rc {rc}, {out.strip()[:200]}"
    rc, out = corri(script, r, "--commit", "HEAD~1", "--intervallo", "HEAD~1..HEAD")
    if rc != 1 or "a.txt:1" not in out:
        return f"--commit non legge i file del commit: rc {rc}, {out.strip()[:200]}"


def ig07(script, tmp):
    m = modulo(script)
    if len(m.PROGETTI) < 1 or any(len(h) != 64 for h in m.PROGETTI):
        return "PROGETTI è vuoto o ha impronte non valide"
    if not m.PROGETTI <= set(m.controlla.__defaults__[1]):
        return "controlla() non usa PROGETTI di default"
    # Da riga di comando: un termine di PROGETTI scritto nel file deve uscire rosso. Il termine in chiaro non si
    # conosce: il banco mette la sua impronta nell'elenco al posto di una vera, su una copia dello script.
    vera = sorted(m.PROGETTI)[0]
    copia = tmp / "igiene.py"
    copia.write_text(script.read_text(encoding="utf-8").replace(vera, IMPRONTA), encoding="utf-8")
    r = repo_finto(tmp, {"a.txt": "zibaldone\n"})
    rc, out = corri(copia, r, "--intervallo", "HEAD", extra=False)
    if rc != 1:
        return f"da riga di comando PROGETTI non entra nel controllo: rc {rc}, {out.strip()[:200]}"


def ig08(script, tmp):
    ci = (RADICE / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    if "  nomi-privati:" not in ci:
        return "ci.yml non ha il job nomi-privati"
    job = ci.split("  nomi-privati:", 1)[1].split("\n  platform-tests:", 1)[0].split("\n  # ", 1)[0]
    for pezzo in ("python3 volta/igiene.py --repo . --commit", "github.event.pull_request.head.repo.full_name == github.repository", "github.event.before",
                  "fetch-depth: 0", "persist-credentials: false", "clean: false"):
        if pezzo not in job:
            return f"il job nomi-privati non ha più: {pezzo}"
    if "python3 volta/test-volta-igiene.py" not in (RADICE / ".github/workflows/volta.yml").read_text(encoding="utf-8"):
        return "volta.yml non lancia il banco dei nomi privati"


def ig09(script, tmp):
    riga = "riga uno\r\nqui c'è lo Zibaldone\r\n"
    binario = bytes([0, 1, 2, 3, 0, 0, 7, 0, 9, 9]) * 30 + FINTO.encode()
    r = repo_finto(tmp, {"bom.reg": riga.encode("utf-16"), "senza.ps1": riga.encode("utf-16-le"), "font.bin": binario})
    rc, out = corri(script, r, "--intervallo", "HEAD")
    for nome in ("bom.reg:2", "senza.ps1:2"):
        if nome not in out:
            return f"il termine nel file UTF-16 {nome.split(':')[0]} non esce rosso: rc {rc}, {out.strip()[:200]}"
    if "font.bin" in out:
        return f"un binario con gli zeri sparsi è letto come testo: {out.strip()[:200]}"


CASI = [("IG01", ig01), ("IG02", ig02), ("IG03", ig03), ("IG04", ig04), ("IG05", ig05), ("IG06", ig06), ("IG07", ig07),
        ("IG08", ig08), ("IG09", ig09)]


def giro(script: Path, solo=None) -> dict:
    esiti = {}
    for codice, f in CASI:
        if solo and codice not in solo:
            continue
        tmp = Path(tempfile.mkdtemp(prefix="volta-ig-"))
        try:
            esiti[codice] = f(script, tmp)
        except Exception as e:  # un caso che si rompe è rosso, non ferma gli altri
            esiti[codice] = f"eccezione: {type(e).__name__}: {e}"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return esiti


def main() -> int:
    if not shutil.which("git"):
        print("IG: git manca, banco saltato")
        return 0
    if "--avvelena" in sys.argv:
        sano = SCRIPT.read_text(encoding="utf-8")
        mancati = []
        for codice, vecchio, nuovo in VELENI:
            if sano.count(vecchio) != 1:
                mancati.append(f"{codice}: il veleno non attacca ({sano.count(vecchio)} volte)")
                continue
            tmp = Path(tempfile.mkdtemp(prefix="volta-ig-veleno-"))
            try:
                copia = tmp / "igiene.py"
                copia.write_text(sano.replace(vecchio, nuovo), encoding="utf-8")
                esito = giro(copia, {codice})[codice]
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            print(f"{codice} avvelenato: {'rosso, bene' if esito else 'VERDE, il caso non morde'}")
            if not esito:
                mancati.append(f"{codice}: verde col veleno")
        if mancati:
            print("IG veleni:\n  " + "\n  ".join(mancati), file=sys.stderr)
            return 1
        print(f"IG veleni: {len(VELENI)} su {len(VELENI)} mordono")
        return 0
    esiti = giro(SCRIPT)
    for codice, esito in esiti.items():
        print(f"{codice} {'ok' if not esito else 'ROSSO: ' + esito}")
    rossi = [c for c, e in esiti.items() if e]
    print(f"IG: {len(esiti) - len(rossi)} verdi, {len(rossi)} rossi")
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main())
