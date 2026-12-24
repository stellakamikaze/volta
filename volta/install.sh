#!/bin/sh
# Installa Volta su un Mac con processore Apple, per chi non è tester (F7, 30/11/2026). Sta fra gli asset
# della release del repository pubblico e si lancia con una riga:
#
#   curl -fsSL https://github.com/stellakamikaze/volta/releases/latest/download/install.sh | sh
#
# Cosa fa, nell'ordine: controlla i prerequisiti (e li dice tutti insieme, col rimedio), clona la cartella
# arturo/ del repository pubblico al tag volta-mod-<N> più alto, scarica l'app dal canale (latest.json, sha256,
# firma col requisito di arturo/firme/volta-app.requisito) e la mette in ~/Applications/Volta.app, installa il
# core di Herdr se manca, mette layout, tema, mod e tasti (arturo/installa-herdr.sh in modo plugin), accende il
# controllo orario del mod e apre Volta. Non chiede gh né un account GitHub. Arturo è facoltativo: senza, una
# riga dice cosa aggiunge. Si può rilanciare: un'app già installata e le voci di arturo.json già scritte restano.
# I messaggi sono in italiano se LC_ALL, LC_MESSAGES o LANG comincia con "it", altrimenti in inglese.
#
# Variabili: VOLTA_RELEASES_URL (il canale dell'app, di serie le Releases del repository pubblico).
# Per il banco (volta/test-volta-install.py): VOLTA_INSTALLA_SORGENTE (l'indirizzo git da clonare al posto di
# GitHub), VOLTA_INSTALLA_SISTEMA (mac-arm, mac-intel, altro), VOLTA_INSTALLA_NON_APRIRE=1, HERDR_RELEASES_URL
# (il canale del core), più quelle di volta_mod.py (VOLTA_AGENTE_PROVA, VOLTA_NO_AGENTE).
set -eu

REPO_PUBBLICO=stellakamikaze/volta
REQUISITO_FILE=arturo/firme/volta-app.requisito
PACCO=herdr-app-macos-aarch64.tar.gz
# Le chiavi che firmano i tag volta-mod-<N>, scritte qui e non lette dal clone: chi crea un tag nel repository
# pubblico non sceglie da solo i firmatari (9/12/2026). Uguali a arturo/firme/volta.allowed_signers (banco VI10).
FIRMATARI_VOLTA='volta-fisso namespaces="git" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMxigdTwbY7QlBMadn1asHr6iiK+Jv0PMPkTQhl0ZVMw
volta-macbook namespaces="git" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEAmRA34WusYdcwiGvyjByLcms7SxOBTP4ASXRMV7PCX'

# La lingua dei messaggi: la prima variabile non vuota fra LC_ALL, LC_MESSAGES e LANG.
lingua=${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}
case "$lingua" in it*) it=1 ;; *) it=0 ;; esac
say() { printf '%s\n' "$*"; }
# m "<italiano>" "<inglese>": la frase nella lingua della persona
m() { if [ "$it" = 1 ]; then say "$1"; else say "$2"; fi; }
# scarica <indirizzo> <file>: solo https, o file:// per uno specchio, anche dopo un rinvio (#6893). L'indirizzo
# viene da latest.json: --url non lo fa mai leggere come un'opzione di curl
scarica() { curl -fsSL --proto '=https,file' --proto-redir '=https' -o "$2" --url "$1" </dev/null; }
# non_scritto "<italiano>" "<inglese>" "<motivo>": tar, cp o mv falliti, quasi sempre per il disco pieno
non_scritto() {
  m "VOLTA ERRORE: $1: $3. Controlla lo spazio libero sul disco, poi rilancia questo comando." \
    "VOLTA ERROR: $2: $3. Check the free space on your disk, then run this command again."
  exit 1
}

# Tutto dentro una funzione: letto da una pipe, lo script parte solo quando è arrivato per intero.
principale() {
  sorgente=${VOLTA_INSTALLA_SORGENTE:-https://github.com/$REPO_PUBBLICO.git}
  canale=${VOLTA_RELEASES_URL:-https://github.com/$REPO_PUBBLICO/releases/latest/download}
  canale=${canale%/}
  releases=${HERDR_RELEASES_URL:-https://releases.herdr.dev}
  # Volta vera, non una finestra di prova: le cartelle sono quelle di serie.
  unset HERDR_APP_HOME VOLTA_CACHE 2>/dev/null || true
  app_home=$HOME/.config/herdr-app
  apps=$HOME/Applications
  app=$apps/Volta.app
  eseguibile=$app/Contents/MacOS/Volta
  cache=$HOME/.cache/volta
  fonte=$cache/installa-fonte
  lavoro=$apps/Volta.app.installa.noindex

  # --- 1. Prerequisiti -----------------------------------------------------------------------------------
  sistema=${VOLTA_INSTALLA_SISTEMA:-}
  if [ -z "$sistema" ]; then
    if [ "$(uname -s)" != Darwin ]; then sistema=altro
    elif [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then sistema=mac-arm
    else sistema=mac-intel; fi
  fi
  if [ "$sistema" != mac-arm ]; then
    m "VOLTA NO: questa versione di Volta gira solo sui Mac con processore Apple (M1 o successivi)." \
      "VOLTA NO: this version of Volta runs only on Macs with Apple silicon (M1 or later)."
    exit 1
  fi

  mancano=0
  manca() {
    mancano=$((mancano + 1))
    m "MANCA: $1" "MISSING: $3"
    m "  Rimedio: $2" "  Fix: $4"
  }
  strumenti=1
  if ! xcode-select -p >/dev/null 2>&1; then
    strumenti=0
    manca "gli strumenti da riga di comando di Apple (portano git e python3)" "xcode-select --install" \
      "Apple's command line tools (they bring git and python3)" "xcode-select --install"
  fi
  # Senza gli strumenti /usr/bin/python3 e /usr/bin/git sono segnaposto che aprono il dialogo di
  # installazione: non si provano.
  py=""
  if [ "$strumenti" = 1 ] || [ "$(command -v python3 2>/dev/null || true)" != /usr/bin/python3 ]; then
    if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then py=python3; fi
  fi
  if [ -z "$py" ] && [ "$strumenti" = 1 ]; then
    manca "Python 3.8 o successivo (il comando python3)" "brew install python" \
      "Python 3.8 or later (the python3 command)" "brew install python"
  fi
  if ! command -v claude >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/claude" ]; then
    manca "Claude Code (il comando claude)" "installa Claude Code da https://claude.com/claude-code, poi rilancia questo comando" \
      "Claude Code (the claude command)" "install Claude Code from https://claude.com/claude-code, then run this command again"
  fi
  if [ "$mancano" != 0 ]; then
    m "VOLTA NO: sistema quello che manca qui sopra e rilancia. Non ho installato niente." \
      "VOLTA NO: fix what is missing above and run again. Nothing was installed."
    exit 1
  fi

  # --- 2. La fonte: arturo/ del repository pubblico, al tag del mod più alto -------------------------------
  m "VOLTA: scarico il mod di Volta da $REPO_PUBBLICO..." "VOLTA: downloading the Volta mod from $REPO_PUBBLICO..."
  mkdir -p "$cache" "$apps" "$HOME/.local/bin"
  rm -rf "$fonte"
  trap 'rm -rf "$fonte" "$lavoro"' EXIT
  # con la rete giù ls-remote fallisce, e non vuol dire che il mod non c'è (12/12/2026)
  elenco=$(GIT_TERMINAL_PROMPT=0 git ls-remote --tags --refs "$sorgente" 'volta-mod-*' 2>&1 </dev/null) || {
    motivo=$(printf '%s\n' "$elenco" | grep -E '^(fatal|error): ' | head -n 1 || true)
    m "VOLTA ERRORE: non riesco a raggiungere $sorgente: $motivo. Controlla la connessione, poi rilancia questo comando." \
      "VOLTA ERROR: cannot reach $sorgente: $motivo. Check your connection, then run this command again."
    exit 1
  }
  tag=$(printf '%s\n' "$elenco" \
    | sed -n 's|.*refs/tags/volta-mod-\([0-9][0-9]*\)$|\1|p' | sort -n | tail -n 1)
  if [ -z "$tag" ]; then
    m "VOLTA ERRORE: non trovo un mod pubblicato in $sorgente. Riprova più tardi." \
      "VOLTA ERROR: no published mod found in $sorgente. Try again later."
    exit 1
  fi
  tag=volta-mod-$tag
  clone=$(GIT_TERMINAL_PROMPT=0 git clone --quiet --depth 1 --filter=blob:none --sparse --branch "$tag" \
    "$sorgente" "$fonte" 2>&1 </dev/null) && clone=$(git -C "$fonte" sparse-checkout set arturo 2>&1 </dev/null) || {
    m "VOLTA ERRORE: non riesco a clonare $sorgente: $clone" "VOLTA ERROR: cannot clone $sorgente: $clone"; exit 1; }
  for f in arturo/installa-herdr.sh arturo/volta_mod.py "$REQUISITO_FILE" arturo/firme/volta.allowed_signers; do
    [ -f "$fonte/$f" ] || { m "VOLTA ERRORE: nel mod $tag manca $f." "VOLTA ERROR: $f is missing from mod $tag."; exit 1; }
  done
  REQUISITO=$(cat "$fonte/$REQUISITO_FILE")
  case "$REQUISITO" in
    *'certificate leaf = H"'*) ;;
    *) m "VOLTA ERRORE: $REQUISITO_FILE non dice l'impronta del certificato di Volta." \
         "VOLTA ERROR: $REQUISITO_FILE does not name the fingerprint of the Volta certificate."; exit 1 ;;
  esac
  # Il tag deve avere la firma SSH di una chiave di FIRMATARI_VOLTA: solo dopo ci si fida di requisito e script.
  # verify-tag da solo accetterebbe anche una firma GPG di qualunque chiave nel portachiavi.
  firmatari=$(mktemp "${TMPDIR:-/tmp}/volta-firmatari.XXXXXX")
  if [ -n "${VOLTA_INSTALLA_FIRMATARI:-}" ]; then cat "$VOLTA_INSTALLA_FIRMATARI" > "$firmatari"
  else printf '%s\n' "$FIRMATARI_VOLTA" > "$firmatari"; fi
  oggetto=$(git -C "$fonte" cat-file tag "$tag" 2>/dev/null </dev/null || true)
  # Conta l'ultimo marcatore di firma, quello che git verifica: il marcatore SSH scritto nel messaggio, con
  # una firma GPG in coda, passava (12/12/2026).
  ultima=$(printf '%s\n' "$oggetto" \
    | grep -E '^-----BEGIN (PGP SIGNATURE|PGP MESSAGE|SIGNED MESSAGE|SSH SIGNATURE)-----' | tail -n 1)
  [ "$ultima" = '-----BEGIN SSH SIGNATURE-----' ] && firma_ok=1 || firma_ok=0
  # La firma copre il nome scritto dentro il tag, non il ref: un tag firmato vecchio ripubblicato con un
  # numero alto si installava (12/12/2026). Lo stesso controllo di verifica_tag in volta_mod.py.
  dentro=$(printf '%s\n' "$oggetto" | sed -n 's/^tag //p' | head -n 1)
  [ "$dentro" = "$tag" ] || firma_ok=0
  if [ "$firma_ok" = 1 ] && git -C "$fonte" -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$firmatari" \
      verify-tag "$tag" >/dev/null 2>&1 </dev/null; then :; else firma_ok=0; fi
  rm -f "$firmatari"
  if [ "$firma_ok" != 1 ]; then
    m "VOLTA ERRORE: il mod $tag non ha la firma di Volta. Non installo niente." \
      "VOLTA ERROR: mod $tag is not signed by Volta. Nothing was installed."
    rm -rf "$fonte"; rmdir "$cache" 2>/dev/null || true
    exit 1
  fi

  # --- 3. Le voci prudenti di arturo.json, solo se mancano -----------------------------------------------------
  # Ripresa da sola, titolo dal modello e chiusura automatica nascono spenti: la persona li accende quando li
  # conosce. `chi` è il nome di chi usa la finestra. Nessun app_canale: l'app legge già il canale pubblico.
  mkdir -p "$app_home"
  base=$("$py" - "$app_home/arturo.json" <<'PY'
import getpass, json, os, re, shutil, sys, time
from pathlib import Path
f = Path(sys.argv[1])
# Un file che manca o è vuoto parte da zero. Uno che non si legge resta com'è, con una copia accanto: prima si
# riscriveva con le voci di serie, e le scelte della persona andavano perse (12/12/2026). Esce 3 con "<riga> <copia>".
try:
    testo = f.read_text(encoding="utf-8")
    c = json.loads(testo) if testo.strip() else {}
    if not isinstance(c, dict):
        raise ValueError("non è un oggetto")
except FileNotFoundError:
    c = {}
except (OSError, ValueError) as e:
    copia = f.with_name("%s.rotto-%s" % (f.name, time.strftime("%Y%m%d-%H%M%S")))
    for vecchia in f.parent.glob(f.name + ".rotto-*"):
        if vecchia.read_bytes() == f.read_bytes():
            copia = vecchia
    if not copia.exists():
        shutil.copy2(str(f), str(copia))
    print("%d %s" % (getattr(e, "lineno", 1), copia.name))
    sys.exit(3)
try:
    chi = re.sub(r"[^a-z0-9-]+", "-", getpass.getuser().lower()).strip("-")[:32]
except Exception:  # noqa: BLE001 senza nome utente la voce non si scrive
    chi = ""
for k, v in (("ripresa", "spenta"), ("compito_modello", "spento"), ("congedo", "spento"), ("chi", chi)):
    if k not in c and v:
        c[k] = v
tmp = f.with_name(f.name + ".volta-installa-tmp")
tmp.write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
os.replace(str(tmp), str(f))
print(c["base"] if isinstance(c.get("base"), str) else "")
PY
  ) || {
    m "VOLTA ERRORE: non riesco a leggere $app_home/arturo.json: c'è un errore alla riga ${base%% *}, o in quella prima, spesso una virgola di troppo. Non ho cambiato il file, e una copia sta in ${base#* }. Correggilo e rilancia questo comando." \
      "VOLTA ERROR: cannot read $app_home/arturo.json: there is an error at line ${base%% *}, or the one before, often an extra comma. I did not change the file, and a copy is in ${base#* }. Fix it and run this command again."
    exit 1
  }

  # --- 4. L'app -----------------------------------------------------------------------------------------------
  if [ -x "$eseguibile" ]; then
    versione=$("$eseguibile" --version 2>/dev/null </dev/null | sed -n 's/^herdr-app //p' || true)
    m "VOLTA: l'app c'è già (${versione:-versione non letta}). Le versioni nuove le prende da sola." \
      "VOLTA: the app is already installed (${versione:-version unknown}). It fetches new versions by itself."
  else
    m "VOLTA: scarico l'app..." "VOLTA: downloading the app..."
    # latest.json: sotto le Releases di GitHub sta accanto al canale, negli altri canali in app/ (file_canale
    # di volta_mod.py, channel_url di src/update.rs)
    case "$canale" in
      */releases/latest/download) indice=$canale/latest.json ;;
      *) indice=$canale/app/latest.json ;;
    esac
    rm -rf "$lavoro"
    mkdir -p "$lavoro"
    scarico=$(scarica "$indice" "$lavoro/latest.json" 2>&1) || {
      m "VOLTA ERRORE: non riesco a leggere $indice: $scarico" "VOLTA ERROR: cannot read $indice: $scarico"; exit 1; }
    voce=$("$py" -c 'import json, re, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
v = (m.get("targets") or {}).get("macos-aarch64") or {}
ver, url, sha = str(m.get("version") or ""), str(v.get("url") or ""), str(v.get("sha256") or "").lower()
ok = re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+-]*", ver) and re.fullmatch(r"[0-9a-f]{64}", sha) and url
print("%s %s %s" % (ver, sha, url) if ok else "")' "$lavoro/latest.json" 2>/dev/null) || voce=""
    [ -n "$voce" ] || { m "VOLTA ERRORE: $indice non dice versione, indirizzo e sha256 del pacchetto." \
      "VOLTA ERROR: $indice does not give version, address and sha256 of the package."; exit 1; }
    versione=${voce%% *}
    resto=${voce#* }
    sha=${resto%% *}
    url=${resto#* }
    scarico=$(scarica "$url" "$lavoro/$PACCO" 2>&1) || {
      m "VOLTA ERRORE: non riesco a scaricare $url: $scarico" "VOLTA ERROR: cannot download $url: $scarico"; exit 1; }
    preso=$("$py" -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$lavoro/$PACCO")
    if [ "$preso" != "$sha" ]; then
      m "VOLTA ERRORE: il pacchetto scaricato è rovinato (sha256 diverso). Non lo installo." \
        "VOLTA ERROR: the downloaded package is damaged (sha256 mismatch). Not installing it."
      exit 1
    fi
    # i percorsi prima di scompattare: niente assoluti e niente .. (come archive_paths di src/update.rs)
    if tar -tzf "$lavoro/$PACCO" 2>/dev/null </dev/null | grep -qE '^/|(^|/)\.\.(/|$)'; then
      m "VOLTA ERRORE: il pacchetto scaricato ha percorsi fuori dalla sua cartella. Non lo installo." \
        "VOLTA ERROR: the downloaded package has paths outside its folder. Not installing it."
      exit 1
    fi
    scritto=$(tar -xzf "$lavoro/$PACCO" -C "$lavoro" 2>&1) || {
      non_scritto "non riesco ad aprire il pacchetto dell'app" "cannot unpack the app" "$scritto"; }
    [ -x "$lavoro/Volta.app/Contents/MacOS/Volta" ] || {
      m "VOLTA ERRORE: nel pacchetto non c'è Volta.app." "VOLTA ERROR: Volta.app is not in the package."; exit 1; }
    if ! firma=$(codesign --verify --deep --strict -R="$REQUISITO" "$lavoro/Volta.app" 2>&1); then
      m "VOLTA ERRORE: la firma dell'app scaricata non è quella di Volta. Non la installo." \
        "VOLTA ERROR: the downloaded app is not signed by Volta. Not installing it."
      say "  $firma"
      exit 1
    fi
    # un'app con la quarantena di macOS non si apre (Gatekeeper): la build non è notarizzata
    xattr -dr com.apple.quarantine "$lavoro/Volta.app" 2>/dev/null || true
    scritto=$(mv "$lavoro/Volta.app" "$app" 2>&1) || {
      non_scritto "non riesco a mettere Volta.app in ~/Applications" "cannot put Volta.app in ~/Applications" "$scritto"; }
    rm -rf "$lavoro"
  fi
  # Il collegamento herdr-app: lo usa il riavvio notturno per trovare il pacchetto. Uno che porta altrove
  # (Herdr ufficiale) è della persona e resta.
  collegamento=$HOME/.local/bin/herdr-app
  if [ ! -e "$collegamento" ] && [ ! -L "$collegamento" ]; then
    ln -s "$eseguibile" "$collegamento"
  elif [ "$(readlink "$collegamento" 2>/dev/null || true)" != "$eseguibile" ]; then
    m "VOLTA NOTA: ~/.local/bin/herdr-app porta a un altro programma e resta com'è." \
      "VOLTA NOTE: ~/.local/bin/herdr-app points to another program and stays as it is."
  fi

  # --- 5. Il core di Herdr (i terminali), se manca ---------------------------------------------------------------
  if ! command -v hc >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/hc" ] && [ ! -x "$HOME/.local/bin/herdr-core" ]; then
    m "VOLTA: installo il core di Herdr, che tiene vivi i terminali..." \
      "VOLTA: installing the Herdr core, which keeps the terminals alive..."
    if scarica "$releases/core/install.sh" "$cache/core-install.sh" 2>/dev/null && sh "$cache/core-install.sh" </dev/null >/dev/null 2>&1; then :
    else m "VOLTA NOTA: il core non si è installato. Volta lo propone alla prima apertura." \
      "VOLTA NOTE: the core did not install. Volta offers it when it first opens."; fi
    rm -f "$cache/core-install.sh"
  fi

  # --- 6. Layout, tema, mod e tasti ------------------------------------------------------------------------------
  # La cartella dei progetti: una già scritta in arturo.json resta; senza, ~/Progetti. Fuori da Documenti
  # macOS non chiede permessi a Volta né a Herdr Core (#6740).
  if [ -z "${PROJECTS_BASE:-}" ]; then
    if [ -n "$base" ]; then PROJECTS_BASE=$base; else PROJECTS_BASE=$HOME/Progetti; fi
  fi
  # "~/Progetti" scritto a mano in arturo.json (#7161): la shell apre la tilde solo fuori dalle virgolette.
  case "$PROJECTS_BASE" in "~") PROJECTS_BASE=$HOME ;; "~/"*) PROJECTS_BASE=$HOME/${PROJECTS_BASE#"~/"} ;; esac
  export PROJECTS_BASE
  layout=$(ARTURO_HERDR_PLUGIN=1 ARTURO_HERDR_PROGRAMMA="$eseguibile" ARTURO_HERDR_NON_APRIRE=1 \
    sh "$fonte/arturo/installa-herdr.sh" 2>&1 </dev/null) || {
    m "VOLTA ERRORE: layout e mod di Volta non si sono installati:" "VOLTA ERROR: the Volta layout and mod did not install:"
    say "$layout"; exit 1; }

  # --- 7. Gli aggiornamenti: il mod dai tag firmati del repository pubblico, ogni ora ----------------------------
  # Le firme vanno accanto a volta_mod.py prima del primo controllo: il mod arriva solo da un tag volta-mod-<N>
  # firmato da una chiave di volta.allowed_signers (#6244).
  mkdir -p "$app_home/firme"
  scritto=$(cp "$fonte/arturo/firme/volta.allowed_signers" "$fonte/$REQUISITO_FILE" "$app_home/firme/" 2>&1) || {
    non_scritto "non riesco a copiare le firme di Volta" "cannot copy the Volta signatures" "$scritto"; }
  attivo=$("$py" "$fonte/arturo/volta_mod.py" attiva "$sorgente" 2>&1 </dev/null) || {
    m "VOLTA ERRORE: il controllo orario non si è acceso: $attivo" "VOLTA ERROR: the hourly check did not start: $attivo"; exit 1; }
  case "$attivo" in
    *"non caricato"*) m "VOLTA NOTA: macOS non ha caricato il controllo orario, che parte dal prossimo accesso al Mac: $attivo" \
      "VOLTA NOTE: macOS did not load the hourly check, which starts the next time you log in: $attivo" ;;
  esac
  controllo=$("$py" "$app_home/volta_mod.py" controlla --forza 2>&1 </dev/null) || {
    m "VOLTA ERRORE: il primo aggiornamento del mod non è riuscito: $controllo" \
      "VOLTA ERROR: the first mod update failed: $controllo"; exit 1; }

  # --- 8. Arturo, facoltativo -------------------------------------------------------------------------------------
  if [ ! -f "$HOME/.claude/arturo/radice" ] && [ ! -f "$HOME/.claude/bin/arturo" ]; then
    m "VOLTA NOTA: senza Arturo Volta mostra le sessioni di Claude Code. Arturo aggiunge progetti, cose da fare e note: in Claude Code scrivi /plugin marketplace add stellakamikaze/arturo, poi /plugin install arturo@arturo." \
      "VOLTA NOTE: without Arturo, Volta shows your Claude Code sessions. Arturo adds projects, to-dos and notes: in Claude Code type /plugin marketplace add stellakamikaze/arturo, then /plugin install arturo@arturo."
  fi

  # --- 9. Apertura ------------------------------------------------------------------------------------------------
  mkdir -p "$PROJECTS_BASE"
  if [ "${VOLTA_INSTALLA_NON_APRIRE:-0}" != 1 ]; then
    m "VOLTA: apro Volta." "VOLTA: opening Volta."
    open "$app" || m "VOLTA NOTA: Volta non si è aperta da sola. Aprila da ~/Applications." \
      "VOLTA NOTE: Volta did not open by itself. Open it from ~/Applications."
  fi
  case "$PROJECTS_BASE" in
    "$HOME"/*) cartella="~/${PROJECTS_BASE#"$HOME"/}" ;;
    *) cartella=$PROJECTS_BASE ;;
  esac
  m "VOLTA: i progetti stanno in $cartella, una sottocartella per progetto." \
    "VOLTA: projects live in $cartella, one subfolder per project."
  m "VOLTA OK: Volta ${versione:-} è installata." "VOLTA OK: Volta ${versione:-} is installed."
}

principale "$@"
