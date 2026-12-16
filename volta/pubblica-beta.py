#!/usr/bin/env python3
"""Pubblica Volta sul repository dei tester (#6217, 21/11/2026).

  python3 volta/pubblica-beta.py [--commit <commit>] [--prova] [--pubblico]

Gira sul Mac che costruisce Volta, di solito dal LaunchAgent delle 6:30 (volta-agente.sh), un'ora dopo
volta-sync.sh. Porta due cose nel repository dei tester (VOLTA.md, "Distribuzione beta"):

1. Sul ramo main, solo i file ammessi: la cartella arturo/ e, alla radice, installa.sh, disinstalla.sh,
   volta-beta, GUIDA.md e README.md (qui stanno in volta/beta/). Vengono da `git archive <commit>`, mai dal
   disco: un file non salvato o non tracciato non esce. Il commit è quello dell'ultimo tag volta-mod-<N>
   firmato di origin, mai la punta di origin/volta (#7404, 16/12/2026), oppure quello di --commit. Ogni altro file di main si toglie.
   Sul commit di main va lo stesso tag annotato `volta-mod-<N>` della fonte (#6244): il tag più alto di origin
   con la stessa cartella arturo/, verificato con le firme della copia di Volta installata qui (mai con quelle
   del commit, che sceglie chi spinge: #7233, 5/12/2026), firmato di nuovo
   con ~/.ssh/volta-rilasci (VOLTA_CHIAVE_FIRMA) e pubblicato dopo main. I tester prendono il mod solo da lì.
   Si ferma se la cartella non ha un tag firmato nella fonte (prima volta/dirama.py), se manca la chiave, se
   nel repository dei tester quel numero porta un altro mod o se ce n'è uno più nuovo.
2. Una release v<versione> con la build che volta-sync.sh ha lasciato nel canale: il pacchetto, latest.json
   (versione e sha256, senza indirizzo: lo specchio di volta_mod.py scrive il suo), changelog.md se non è
   vuoto, installa.sh. Il comando di una riga dei tester scarica installa.sh dall'ultima release.

Si ferma, senza scrivere niente nel repository dei tester, se:
- lo script che gira è una versione più vecchia di volta/pubblica-beta.py del commit (#6358): il clone va
  portato a quel commit, poi si rilancia;
- il canale non ha una build leggibile, o il pacchetto non passa pacco_buono (sha256, Volta.app dentro);
- `herdr-app check` boccia il mod;
- su main c'è un commit che non ha scritto questo script (autore e oggetto diversi dai suoi);
- il controllo dei nomi privati (volta/igiene.py) è rosso o non si trova. Il controllo legge i
  file di main, il messaggio del commit nuovo e il changelog della release;
- gh manca o non dice se la release esiste.

Non cancella mai una release e non riscrive main (push senza forza). Se la release della versione c'è
già, non la ricrea: sostituisce solo l'asset installa.sh, quando è cambiato.
--prova fa tutti i controlli e dice cosa pubblicherebbe, senza push e senza toccare le release.

--pubblico (F7, 29/11/2026), dalla punta di origin/volta o da --commit, pubblica invece nel repository pubblico (VOLTA_PUBBLICO_REPO, di serie
stellakamikaze/volta) solo la release v<versione>: il pacchetto, latest.json con l'indirizzo assoluto del
pacchetto nella release, changelog.md se non è vuoto e install.sh, l'installatore pubblico preso da
volta/install.sh del commit (30/11/2026). Niente main, niente tag del mod, niente installa.sh dei tester. Il tag
nasce sul ramo di serie di quel repository. Se la release c'è già, sostituisce solo l'asset install.sh, quando
è cambiato. Restano i controlli dello script, della build, del mod e dei nomi privati (su latest.json, changelog
e install.sh). Nessun LaunchAgent lo lancia: il primo rilascio pubblico è un freno.

Ultima riga: VOLTA BETA (con --pubblico VOLTA PUBBLICO) OK, ALLINEATA, PROVA o ERRORE. Esce 0, oppure 1 con ERRORE.
Variabili: VOLTA_REPO (il clone di Volta, ~/src/volta-celeste), VOLTA_CANALE (~/volta-canale),
VOLTA_BETA_REPO (stellakamikaze/volta-beta), VOLTA_BETA_SORGENTE (l'indirizzo git al posto di GitHub, per il
banco), VOLTA_IGIENE (volta/igiene.py accanto a questo script), più VOLTA_GH e VOLTA_HERDR_APP di volta_mod.py.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

PACCO = "herdr-app-macos-aarch64.tar.gz"
CARTELLA = "arturo"
BETA = "volta/beta"
# I file che nel repository dei tester stanno alla radice. installa.sh li cerca lì, e il README linka GUIDA.md.
RADICE = ("installa.sh", "disinstalla.sh", "volta-beta", "GUIDA.md", "README.md")
RAMO = "main"
# Il repository pubblico di --pubblico: lo stesso di VOLTA_RELEASES di serie in src/update.rs (29/11/2026).
PUBBLICO = "stellakamikaze/volta"
# L'installatore pubblico (F7 pezzo 3): nella release si chiama install.sh, come nella riga del README.
INSTALLA_PUBBLICO = "volta/install.sh"
NOME, POSTA = "Volta pubblicazione", "pubblicazione@volta.invalid"
# La firma del mod (#6244): lo stesso tag volta-mod-<N> della fonte, firmato di nuovo sul commit dei tester.
def chiave() -> Path:
    """Si legge al momento: il banco mette VOLTA_CHIAVE_FIRMA dopo aver caricato lo script."""
    return Path(os.environ.get("VOLTA_CHIAVE_FIRMA") or Path.home() / ".ssh" / "volta-rilasci")


FIRMATARI = "arturo/firme/volta.allowed_signers"


def firmatari_fidati() -> Path:
    """L'elenco delle chiavi fidate: quello della copia di Volta installata su questo Mac (VOLTA_FIRME, come
    volta_mod.py), mai quello del commit da pubblicare. Chi può spingere su GitHub scrive anche il commit: con
    le sue firme la chiave vera rifirmava qualunque tag per i tester (#7233, revisione del 5/12/2026). Una
    chiave nuova arriva qui solo dentro un mod firmato da una chiave già in elenco, come sulle macchine."""
    base = os.environ.get("VOLTA_FIRME") or Path(os.environ.get("HERDR_APP_HOME") or Path.home() / ".config" / "herdr-app") / "firme"
    # il nome del file viene da FIRMATARI (12/12/2026): prima era scritto due volte, e un cambio ne lasciava uno indietro
    f = Path(base) / Path(FIRMATARI).name
    if not f.is_file():
        raise Fermo("manca l'elenco delle firme fidate %s: installa Volta su questo Mac, poi rilancia" % f)
    return f
# Lo script com'era quando Python l'ha letto (#6358): il confronto col commit vale per il codice che gira.
SCRIPT = "volta/pubblica-beta.py"
MIO = Path(__file__).read_bytes()
TAG_MOD = re.compile(r"^volta-mod-([1-9][0-9]*)$")
# I marcatori che git riconosce come inizio di firma: vale l'ultimo del tag (12/12/2026).
INIZI_FIRMA = ("-----BEGIN PGP SIGNATURE-----", "-----BEGIN PGP MESSAGE-----", "-----BEGIN SIGNED MESSAGE-----",
               "-----BEGIN SSH SIGNATURE-----")
OGGETTO = re.compile(r"^Pubblicazione da volta [0-9a-f]{40}$")
VERSIONE = re.compile(r"[0-9A-Za-z][0-9A-Za-z.+-]*")


class Fermo(Exception):
    """La pubblicazione si ferma: il messaggio dice perché."""


def corri(argv: list, cwd: Path | None = None, timeout: int = 900) -> tuple[int, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run([str(x) for x in argv], cwd=str(cwd) if cwd else None, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return 124, "%s non ha risposto in %d s" % (Path(str(argv[0])).name, timeout)
    except OSError as e:
        return 127, "%s non parte: %s" % (Path(str(argv[0])).name, e)
    return r.returncode, ((r.stdout or "") + "\n" + (r.stderr or "")).strip()


def git(cwd: Path, *args: str) -> str:
    rc, out = corri(["git", *args], cwd)
    if rc != 0:
        raise Fermo("git %s in %s: %s" % (" ".join(args[:3]), cwd, out.splitlines()[-1] if out else "rc %d" % rc))
    return out


def leggi(f: Path) -> dict:
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def script_aggiornato(repo: Path, commit: str, tmp: Path) -> None:
    """Fermo se lo script che gira è una versione più vecchia di volta/pubblica-beta.py del commit (#6358).
    Il 22/11/2026 alle 6:30 il clone era a 5584231 e ha pubblicato 5425a8a senza il tag volta-mod-1: lo script
    vecchio non sapeva dei tag, e l'installazione dei tester si fermava. Il confronto è sul contenuto (blob),
    così regge al ribasamento di volta-sync.sh. Uno script che non sta nella cronologia del file (una copia
    più nuova, in prova) gira e lo dice."""
    rc, attuale = corri(["git", "rev-parse", "-q", "--verify", "%s:%s" % (commit, SCRIPT)], repo)
    if rc != 0:
        raise Fermo("nel commit %s manca %s: non so se questo script è quello giusto" % (commit[:7], SCRIPT))
    copia = tmp / "script-che-gira.py"
    copia.write_bytes(MIO)
    mio = git(repo, "hash-object", "--no-filters", str(copia))
    if mio == attuale.strip():
        return
    storia = set()
    for riga in git(repo, "log", "--format=", "--raw", "--no-abbrev", "--no-renames", "--full-history", commit, "--", SCRIPT).splitlines():
        parti = riga.split()
        if len(parti) >= 4 and riga.startswith(":"):
            storia.update(parti[2:4])
    if mio in storia:
        raise Fermo("questo script è più vecchio di %s del commit %s: porta %s a quel commit "
                    "(python3 volta/firmato.py . --porta) e rilancia" % (SCRIPT, commit[:7], repo))
    print("%s diverso da quello del commit %s e assente dalla sua cronologia: gira questa copia" % (SCRIPT, commit[:7]))


def estrai(repo: Path, commit: str, tmp: Path) -> Path:
    """I file ammessi com'erano nel commit, in una cartella nuova: arturo/ e i file di volta/beta/."""
    archivio, estratto = tmp / "fonte.tar", tmp / "estratto"
    git(repo, "archive", "--format=tar", "-o", str(archivio), commit, CARTELLA, *("%s/%s" % (BETA, f) for f in RADICE))
    estratto.mkdir()
    rc, out = corri(["tar", "-xf", archivio, "-C", estratto])
    if rc != 0:
        raise Fermo("l'archivio del commit %s non si apre: %s" % (commit[:7], out[-160:]))
    for rel in ["%s/volta_mod.py" % CARTELLA, "%s/installa-herdr.sh" % CARTELLA, *("%s/%s" % (BETA, f) for f in RADICE)]:
        if not (estratto / rel).is_file():
            raise Fermo("nel commit %s manca %s" % (commit[:7], rel))
    return estratto


def carica_mod(estratto: Path):
    """volta_mod.py del commit che si pubblica: pacco_buono, controlla_mod, accesso_gh e argv_di sono i suoi."""
    spec = importlib.util.spec_from_file_location("volta_mod_pubblicato", estratto / CARTELLA / "volta_mod.py")
    vm = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True  # niente __pycache__ accanto ai file che si copiano
    spec.loader.exec_module(vm)
    return vm


def build_del_canale(canale: Path, vm) -> dict:
    m = leggi(canale / "app" / "latest.json")
    bersagli = m.get("targets") if isinstance(m.get("targets"), dict) else {}
    voce = bersagli.get("macos-aarch64") if isinstance(bersagli.get("macos-aarch64"), dict) else {}
    versione, sha = str(m.get("version") or ""), str(voce.get("sha256") or "").lower()
    if not VERSIONE.fullmatch(versione) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise Fermo("il canale %s non ha una build leggibile (latest.json senza versione o sha256)" % canale)
    pacco = canale / "app" / versione / PACCO
    if not pacco.is_file():
        raise Fermo("nel canale manca il pacchetto della versione %s" % versione)
    guasto = vm.pacco_buono(pacco, sha)
    if guasto:
        raise Fermo("il pacchetto %s del canale non è buono: %s" % (versione, guasto))
    try:
        changelog = (canale / "app" / versione / "changelog.md").read_text(encoding="utf-8")
    except (OSError, ValueError):
        changelog = ""
    return {"versione": versione, "sha": sha, "pacco": pacco, "changelog": changelog.strip()}


def prepara_main(clone: Path, estratto: Path, commit: str, nome_repo: str) -> bool:
    """Mette su main del clone solo i file ammessi e, se cambia qualcosa, salva un commit. Vero se l'ha salvato."""
    rc, _ = corri(["git", "rev-parse", "-q", "--verify", "refs/remotes/origin/" + RAMO], clone)
    if rc == 0:
        git(clone, "checkout", "-q", "-B", RAMO, "origin/" + RAMO)
        righe = git(clone, "log", "--format=%an%x09%ae%x09%s", "origin/" + RAMO).splitlines()
        estranei = [r for r in righe if not nostro(r)]
        if estranei:
            raise Fermo("su %s di %s ci sono %d commit che non ha scritto questo script (il più recente: \"%s\"): "
                        "non pubblico sopra" % (RAMO, nome_repo, len(estranei), estranei[0].split("\t")[-1][:60]))
    else:
        git(clone, "symbolic-ref", "HEAD", "refs/heads/" + RAMO)  # repository vuoto: main nasce col primo commit
    for vecchio in clone.iterdir():
        if vecchio.name == ".git":
            continue
        if vecchio.is_dir() and not vecchio.is_symlink():
            shutil.rmtree(str(vecchio))
        else:
            vecchio.unlink()
    shutil.copytree(str(estratto / CARTELLA), str(clone / CARTELLA), symlinks=True)
    for f in RADICE:
        shutil.copy2(str(estratto / BETA / f), str(clone / f))
    git(clone, "add", "-A")
    if not git(clone, "status", "--porcelain"):
        return False
    git(clone, "-c", "user.name=" + NOME, "-c", "user.email=" + POSTA, "-c", "commit.gpgsign=false",
        "commit", "-q", "-m", "Pubblicazione da volta %s" % commit)
    return True


def nostro(riga: str) -> bool:
    parti = riga.split("\t")
    return len(parti) == 3 and parti[0] == NOME and parti[1] == POSTA and bool(OGGETTO.match(parti[2]))


# #6890 (1/12/2026): la 0.1.18.924 è uscita nel repository pubblico con la casa di chi l'ha compilata (1910 percorsi
# di ~/.cargo) e l'host della tailnet. Un nome di una lettera (C:\Users\x, /Users/x) resta: è un esempio nel codice.
# /home/linuxbrew/ è la cartella fissa di Homebrew su Linux (src/wsl.rs, da Herdr 0.1.21): non è una persona.
PRIVATI_NEL_BINARIO = (
    ("un host della tailnet", re.compile(rb"[A-Za-z0-9-]+\.ts\.net")),
    ("una casa /Users/", re.compile(rb"/Users/(?!Shared/)[A-Za-z0-9._-]{2,}/")),
    ("una casa /home/", re.compile(rb"/home/(?!linuxbrew/)[A-Za-z0-9._-]{2,}/")),
    ("una casa C:\\Users\\", re.compile(rb"[A-Za-z]:[\\/]{1,2}Users[\\/]{1,2}[^\\/\0\s]{2,}[\\/]")),
)


def binario_pulito(pacco: Path) -> None:
    """Il controllo del binario di --pubblico: igiene.py salta i file binari, e un percorso di compilazione o un
    indirizzo scritto nel codice finirebbero nella release. Ogni file del pacchetto, letto come byte."""

    trovati = {}
    try:
        with tarfile.open(str(pacco), "r:gz") as tar:
            for membro in tar:
                if not membro.isfile():
                    continue
                f = tar.extractfile(membro)
                dati = f.read() if f else b""
                for cosa, regola in PRIVATI_NEL_BINARIO:
                    n = len(regola.findall(dati))
                    if n:
                        trovati[cosa] = trovati.get(cosa, 0) + n
    except (OSError, tarfile.TarError) as e:
        raise Fermo("non leggo il pacchetto %s per il controllo del binario: %s" % (pacco.name, e))
    if trovati:
        raise Fermo("il binario del pacchetto porta nomi privati, non pubblico: %s" %
                    ", ".join("%s (%d volte)" % (cosa, n) for cosa, n in sorted(trovati.items())))


def igiene(clone: Path, changelog: str) -> None:
    """Il controllo dei nomi privati sul clone: file di main, messaggio del commit nuovo e changelog della
    release, che per il tempo del controllo sta nel clone come file non tracciato. Senza controllo non si pubblica."""
    script = Path(os.environ.get("VOLTA_IGIENE") or Path(__file__).resolve().parent / "igiene.py")
    if not script.is_file():
        raise Fermo("non trovo il controllo dei nomi privati (%s): senza non pubblico" % script)
    appoggio = clone / "changelog-della-release.md"
    try:
        if changelog:
            appoggio.write_text(changelog + "\n", encoding="utf-8")
        rc, out = corri([sys.executable, script, "--repo", clone], timeout=300)
    finally:
        if appoggio.exists():
            appoggio.unlink()
    if rc != 0:
        raise Fermo("il controllo dei nomi privati è rosso, non pubblico: %s" % " | ".join(out.splitlines()[-3:])[:300])


def tag_mod(cwd: Path) -> list:
    """I tag volta-mod-<N> di un clone, come (N, nome), dal più basso al più alto."""
    elenco = []
    for t in git(cwd, "tag", "-l", "volta-mod-*").split():
        m = TAG_MOD.match(t)
        if m:
            elenco.append((int(m.group(1)), t))
    return sorted(elenco)


def albero(cwd: Path, riferimento: str) -> str:
    rc, out = corri(["git", "rev-parse", "%s:%s" % (riferimento, CARTELLA)], cwd)
    return out.strip() if rc == 0 else ""


def verifica(cwd: Path, tag: str, firmatari: Path) -> None:
    rc, out = corri(["git", "-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=%s" % firmatari, "verify-tag", tag], cwd)
    # verify-tag accetta anche una firma GPG di qualunque chiave nel portachiavi: si vuole quella SSH (9/12/2026).
    # Conta l'ultimo marcatore, quello che git verifica: il marcatore SSH nel messaggio non basta (12/12/2026).
    inizi = [r for r in corri(["git", "cat-file", "tag", tag], cwd)[1].split("\n") if r.startswith(INIZI_FIRMA)]  # come git: solo \n
    if rc == 0 and (not inizi or inizi[-1] != "-----BEGIN SSH SIGNATURE-----"):
        raise Fermo("il tag %s non ha la firma di Volta: la firma non è SSH" % tag)
    if rc != 0 or corri(["git", "cat-file", "-t", "refs/tags/" + tag], cwd)[1].strip() != "tag":
        raise Fermo("il tag %s non ha la firma di Volta: %s" % (tag, out.splitlines()[-1][:200] if out else "rc %d" % rc))
    # La firma copre il nome scritto nel tag, non quello del ref: un tag vecchio ripubblicato con un numero più alto
    # riporterebbe indietro i tester con una firma valida (#7404, come volta_mod.py).
    dentro = re.search(r"^tag (\S+)$", corri(["git", "cat-file", "tag", tag], cwd)[1], re.M)
    if not dentro or dentro.group(1) != tag:
        raise Fermo("il tag %s non ha la firma di Volta: è %s ripubblicato con un altro nome" % (tag, dentro.group(1) if dentro else "senza nome"))


def tag_della_fonte(repo: Path, commit: str, estratto: Path) -> str:
    """Il tag volta-mod-<N> più alto della fonte con la stessa cartella arturo/ del commit, verificato con le firme
    fidate (firmatari_fidati). volta-sync.sh ribasa il ramo volta: il tag resta sul commit di prima, con la stessa cartella."""
    git(repo, "fetch", "-q", "origin", "+refs/tags/volta-mod-*:refs/tags/volta-mod-*")
    cercato = albero(repo, commit)
    for _, tag in reversed(tag_mod(repo)):
        if albero(repo, tag) == cercato:
            verifica(repo, tag, firmatari_fidati())
            return tag
    raise Fermo("la cartella arturo/ del commit %s non ha un tag volta-mod firmato: prima volta/dirama.py" % commit[:7])


def ultimo_tag_firmato(repo: Path) -> str:
    """Il tag volta-mod-<N> più alto della fonte, verificato con le firme fidate: il volta_mod.py di cui fidarsi
    quando il commit non ha un tag suo (--pubblico), e il commit che va ai tester (#7404)."""
    git(repo, "fetch", "-q", "origin", "+refs/tags/volta-mod-*:refs/tags/volta-mod-*")
    elenco = tag_mod(repo)
    if not elenco:
        raise Fermo("la fonte non ha un tag volta-mod firmato: prima volta/dirama.py")
    verifica(repo, elenco[-1][1], firmatari_fidati())
    return elenco[-1][1]


def tag_dei_tester(clone: Path, tag: str, cercato: str) -> bool:
    """Vero se il tag va messo sul main dei tester; Fermo se lì c'è già un mod diverso con quel numero o più nuovo.
    `cercato`: l'impronta della cartella arturo/ del tag della fonte, che il main dei tester deve avere uguale."""
    if albero(clone, "HEAD") != cercato:
        raise Fermo("la cartella %s del main dei tester non è quella del tag %s" % (CARTELLA, tag))
    n = int(TAG_MOD.match(tag).group(1))
    esistenti = tag_mod(clone)
    if any(t == tag for _, t in esistenti):
        if albero(clone, tag) != albero(clone, "HEAD"):
            raise Fermo("nel repository dei tester %s porta un altro mod: non lo sposto" % tag)
        return False
    if esistenti and esistenti[-1][0] > n:
        raise Fermo("nel repository dei tester c'è già %s, più nuovo di %s: non pubblico un mod vecchio" % (esistenti[-1][1], tag))
    return True


def release_esiste(gh: list, nome_repo: str, tag: str) -> bool:
    rc, out = corri(gh + ["release", "view", tag, "--repo", nome_repo, "--json", "tagName"], timeout=120)
    if rc == 0:
        return True
    if "not found" in out.lower():
        return False
    raise Fermo("gh non dice se la release %s esiste: %s" % (tag, out.splitlines()[-1][:200] if out else "rc %d" % rc))


def installa_pubblicato(gh: list, nome_repo: str, tag: str, tmp: Path, nome: str = "installa.sh") -> bytes | None:
    """L'asset `nome` della release, o None se la release non lo ha."""
    dove = tmp / "asset"
    dove.mkdir(exist_ok=True)
    rc, _ = corri(gh + ["release", "download", tag, "--repo", nome_repo, "--pattern", nome, "--dir", dove], timeout=120)
    f = dove / nome
    return f.read_bytes() if rc == 0 and f.is_file() else None


def crea_release(gh: list, nome_repo: str, tag: str, sha_main: str | None, build: dict, manifest: dict,
                 installa: Path | None, tmp: Path) -> None:
    """La release `tag` con pacchetto, latest.json (`manifest`), changelog.md se non è vuoto e l'installatore
    `installa` se c'è, col suo nome (installa.sh dei tester, install.sh con --pubblico). Senza `sha_main` il tag
    nasce sul ramo di serie del repository (--pubblico)."""
    asset = tmp / "release"
    asset.mkdir()
    shutil.copyfile(str(build["pacco"]), str(asset / PACCO))
    (asset / "latest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    file = [asset / PACCO, asset / "latest.json"]
    if installa:
        shutil.copyfile(str(installa), str(asset / installa.name))
        file.append(asset / installa.name)
    if build["changelog"]:  # GitHub rifiuta un asset vuoto
        (asset / "changelog.md").write_text(build["changelog"] + "\n", encoding="utf-8")
        file.append(asset / "changelog.md")
    note = tmp / "note.md"
    note.write_text((build["changelog"] or "Volta %s" % build["versione"]) + "\n", encoding="utf-8")
    bersaglio = ["--target", sha_main] if sha_main else []
    rc, out = corri(gh + ["release", "create", tag, *file, "--repo", nome_repo, *bersaglio,
                          "--title", "Volta %s" % build["versione"], "--notes-file", note, "--latest"])
    if rc != 0:
        raise Fermo("gh release create %s: %s" % (tag, out.splitlines()[-1][:200] if out else "rc %d" % rc))


def manifest_pubblico(nome_repo: str, build: dict) -> dict:
    """latest.json del repository pubblico: l'app lo legge da <repo>/releases/latest/download (src/update.rs,
    channel_url) e scarica il pacchetto dall'indirizzo assoluto della release della versione."""
    url = "https://github.com/%s/releases/download/v%s/%s" % (nome_repo, build["versione"], PACCO)
    return {"version": build["versione"], "targets": {"macos-aarch64": {"url": url, "sha256": build["sha"]}}}


def installa_del_commit(repo: Path, commit: str, dove: Path) -> Path:
    """volta/install.sh com'era nel commit, mai dal disco, scritto in `dove` come install.sh."""
    rc, _ = corri(["git", "rev-parse", "-q", "--verify", "%s:%s" % (commit, INSTALLA_PUBBLICO)], repo)
    if rc != 0:
        raise Fermo("il commit %s non ha %s: senza installatore non pubblico" % (commit[:7], INSTALLA_PUBBLICO))
    r = subprocess.run(["git", "cat-file", "blob", "%s:%s" % (commit, INSTALLA_PUBBLICO)], cwd=str(repo),
                       capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    if r.returncode != 0 or not r.stdout:
        raise Fermo("non leggo %s del commit %s: %s" % (INSTALLA_PUBBLICO, commit[:7], r.stderr.decode(errors="replace")[-160:]))
    f = dove / Path(INSTALLA_PUBBLICO).name
    f.write_bytes(r.stdout)
    f.chmod(0o755)
    return f


def pubblica_aperta(gh: list, nome_repo: str, repo: Path, commit: str, build: dict, prova: bool, tmp: Path) -> str:
    """--pubblico (F7, 29/11/2026): solo la release della build nel repository pubblico, con l'installatore
    pubblico install.sh del commit. Niente main, niente tag del mod e niente installa.sh dei tester. Il tag nasce
    sul ramo di serie del repository pubblico: la sua storia è riscritta (F9), e il commit della fonte lì non c'è."""
    tag = "v" + build["versione"]
    manifest = manifest_pubblico(nome_repo, build)
    controllo = tmp / "pubblico"
    controllo.mkdir()
    (controllo / "latest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    installa = installa_del_commit(repo, commit, controllo)
    igiene(controllo, build["changelog"])
    binario_pulito(build["pacco"])
    if release_esiste(gh, nome_repo, tag):
        if installa_pubblicato(gh, nome_repo, tag, tmp, installa.name) == installa.read_bytes():
            return "ALLINEATA: la release %s è già in %s" % (tag, nome_repo)
        if prova:
            return "PROVA: metterei %s nuovo nella release %s di %s. Non ho scritto niente" % (installa.name, tag, nome_repo)
        rc, out = corri(gh + ["release", "upload", tag, installa, "--repo", nome_repo, "--clobber"])
        if rc != 0:
            raise Fermo("gh release upload di %s su %s: %s" % (installa.name, tag, out.splitlines()[-1][:200] if out else "rc %d" % rc))
        return "OK: in %s: %s nuovo nella release %s" % (nome_repo, installa.name, tag)
    if prova:
        return "PROVA: pubblicherei in %s la release %s. Non ho scritto niente" % (nome_repo, tag)
    crea_release(gh, nome_repo, tag, None, build, manifest, installa, tmp)
    return "OK: in %s: release %s" % (nome_repo, tag)


def pubblica(argv: list, tmp: Path) -> str:
    prova, pubblico = "--prova" in argv, "--pubblico" in argv
    repo = Path(os.environ.get("VOLTA_REPO") or Path.home() / "src/volta-celeste")
    canale = Path(os.environ.get("VOLTA_CANALE") or Path.home() / "volta-canale")
    if pubblico:
        nome_repo = os.environ.get("VOLTA_PUBBLICO_REPO") or PUBBLICO
    else:
        nome_repo = os.environ.get("VOLTA_BETA_REPO") or "stellakamikaze/volta-beta"
    url = os.environ.get("VOLTA_BETA_SORGENTE") or "https://github.com/%s.git" % nome_repo

    if "--commit" in argv:
        if argv.index("--commit") + 1 >= len(argv):
            raise Fermo("--commit vuole un commit: --commit <sha o ramo>")
        riferimento = argv[argv.index("--commit") + 1]
    elif pubblico:
        git(repo, "fetch", "-q", "origin")
        riferimento = "origin/volta"
    else:
        git(repo, "fetch", "-q", "origin")
        riferimento = ultimo_tag_firmato(repo)
    commit = git(repo, "rev-parse", "--verify", riferimento + "^{commit}")
    script_aggiornato(repo, commit, tmp)
    estratto = estrai(repo, commit, tmp)
    # prima la firma, poi il codice: carica_mod esegue volta_mod.py, e lo prende solo da un tag firmato
    # (9/12/2026, revisione). --pubblico non chiede il tag del commit: usa volta_mod.py dell'ultimo tag firmato.
    if pubblico:
        tag_mod_fonte = ""
        firmato = tmp / "firmato"
        firmato.mkdir()
        vm = carica_mod(estrai(repo, ultimo_tag_firmato(repo), firmato))
    else:
        tag_mod_fonte = tag_della_fonte(repo, commit, estratto)
        vm = carica_mod(estratto)
    build = build_del_canale(canale, vm)
    tag = "v" + build["versione"]

    # il mod passa lo stesso controllo che ogni macchina fa prima di installarlo, su una copia: check lascia file
    copia = tmp / "controllo" / "arturo"
    shutil.copytree(str(estratto / CARTELLA / "mods" / "arturo"), str(copia))
    motivo, rosso = vm.controlla_mod(copia)
    if rosso:
        raise Fermo("herdr-app check boccia il mod del commit %s, non lo pubblico: %s" % (commit[:7], motivo))
    print("herdr-app check: %s" % ("verde" if not motivo else "non girato (%s)" % motivo))

    gh = vm.argv_di("VOLTA_GH", "gh")
    if not gh:
        raise Fermo("non trovo gh: serve per le release di %s" % nome_repo)
    if pubblico:
        return pubblica_aperta(gh, nome_repo, repo, commit, build, prova, tmp)
    accesso = vm.accesso_gh(url)
    clone = tmp / "beta"
    rc, out = corri(["git", *accesso, "clone", "--quiet", url, clone])
    if rc != 0:
        raise Fermo("non riesco a clonare %s: %s" % (url, out.splitlines()[-1][:200] if out else "rc %d" % rc))
    salvato = prepara_main(clone, estratto, commit, nome_repo)
    nuovo_tag = tag_dei_tester(clone, tag_mod_fonte, albero(repo, commit))
    if nuovo_tag and not chiave().is_file():
        raise Fermo("manca la chiave di firma %s: senza il tag %s i tester non prendono il mod" % (chiave(), tag_mod_fonte))
    igiene(clone, build["changelog"])
    c_e = release_esiste(gh, nome_repo, tag)
    if not c_e:
        # Il pacchetto esce dalla rete anche verso i tester: lo stesso controllo del binario di --pubblico (#6890).
        binario_pulito(build["pacco"])
    nuovo = (estratto / BETA / "installa.sh").read_bytes()
    installa_cambia = c_e and installa_pubblicato(gh, nome_repo, tag, tmp) != nuovo

    fatti = []
    if salvato:
        fatti.append("mod e installatore del commit %s su %s" % (commit[:7], RAMO))
    if nuovo_tag:
        fatti.append("tag %s firmato" % tag_mod_fonte)
    if not c_e:
        fatti.append("release %s" % tag)
    elif installa_cambia:
        fatti.append("installa.sh nuovo nella release %s" % tag)
    if not fatti:
        return "ALLINEATA: la release %s e il commit %s sono già in %s" % (tag, commit[:7], nome_repo)
    if prova:
        return "PROVA: pubblicherei in %s: %s. Non ho scritto niente" % (nome_repo, "; ".join(fatti))

    if salvato:
        rc, out = corri(["git", *accesso, "push", "-q", "origin", "HEAD:refs/heads/" + RAMO], clone)
        if rc != 0:
            raise Fermo("push su %s di %s rifiutato: %s" % (RAMO, nome_repo, out.splitlines()[-1][:200] if out else "rc %d" % rc))
    if nuovo_tag:
        # Dopo main: il tag nomina il commit che i tester hanno già. Prima si verifica qui, poi si pubblica.
        git(clone, "-c", "user.name=" + NOME, "-c", "user.email=" + POSTA, "-c", "gpg.format=ssh",
            "-c", "user.signingkey=%s" % chiave(), "tag", "-s", "-m", tag_mod_fonte, tag_mod_fonte, "HEAD")
        verifica(clone, tag_mod_fonte, firmatari_fidati())
        rc, out = corri(["git", *accesso, "push", "-q", "origin", "refs/tags/" + tag_mod_fonte], clone)
        if rc != 0:
            raise Fermo("push del tag %s su %s rifiutato: %s" % (tag_mod_fonte, nome_repo, out.splitlines()[-1][:200] if out else "rc %d" % rc))
    if not c_e:
        manifest = {"version": build["versione"], "targets": {"macos-aarch64": {"sha256": build["sha"]}}}
        crea_release(gh, nome_repo, tag, git(clone, "rev-parse", "HEAD"), build, manifest, estratto / BETA / "installa.sh", tmp)
    elif installa_cambia:
        rc, out = corri(gh + ["release", "upload", tag, estratto / BETA / "installa.sh", "--repo", nome_repo, "--clobber"])
        if rc != 0:
            raise Fermo("gh release upload di installa.sh su %s: %s" % (tag, out.splitlines()[-1][:200] if out else "rc %d" % rc))
    return "OK: in %s: %s" % (nome_repo, "; ".join(fatti))


def main(argv: list) -> int:
    testa = "VOLTA PUBBLICO" if "--pubblico" in argv else "VOLTA BETA"
    with tempfile.TemporaryDirectory(prefix="volta-beta.") as tmp:
        try:
            esito = pubblica(argv, Path(tmp))
        except Fermo as e:
            print("%s ERRORE: %s" % (testa, e))
            return 1
    print("%s %s" % (testa, esito))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
