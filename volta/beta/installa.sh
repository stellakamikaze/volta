#!/bin/sh
# Installa Volta sul Mac di un tester (#6217). Nel repository dei tester sta alla radice, accanto ad arturo/,
# disinstalla.sh e volta-beta. Si lancia con una riga:
#
#   gh release download --repo stellakamikaze/volta-beta --pattern installa.sh --output - | sh
#
# Cosa fa, nell'ordine: controlla i prerequisiti (e li dice tutti insieme, col rimedio), clona il repository
# dei tester con l'accesso di gh al tag volta-mod-<N> più alto, ne controlla la firma, scrive in arturo.json le voci che mancano, scarica l'app con lo specchio
# di volta_mod.py, controlla la firma e la mette in ~/Applications/Volta.app, installa il core di Herdr se
# manca, mette layout, tema, mod e tasti (arturo/installa-herdr.sh in modo plugin), accende il controllo
# orario, mette il comando volta-beta, con i progetti in Documenti prova che Herdr Core li legga, e apre
# Volta. Si può rilanciare: un'app già installata e le voci di
# arturo.json già scritte restano com'erano.
#
# Variabili: VOLTA_BETA_REPO (proprietario/nome del repository dei tester), VOLTA_BETA_RAMO (main).
# Per il banco (volta/test-volta-beta.py): VOLTA_BETA_SORGENTE (l'indirizzo git da clonare al posto di
# GitHub), VOLTA_BETA_FIRMATARI (un file di chiavi al posto di FIRMATARI_VOLTA), VOLTA_BETA_SISTEMA (mac-arm, mac-intel, altro), VOLTA_BETA_NON_APRIRE=1, HERDR_RELEASES_URL (il
# canale del core), più quelle di volta_mod.py (VOLTA_AGENTE_PROVA, VOLTA_NO_AGENTE).
set -eu

# La firma delle build di Volta: identificatore e impronta del certificato "Arturo firma locale" del Mac che
# le costruisce (VOLTA.md, "Distribuzione beta"). Un'app firmata da un altro certificato non si installa. Il
# requisito sta in un file solo, arturo/firme/volta-app.requisito del repository (#6244): lo leggono anche
# volta_mod.py e l'app.
REQUISITO_FILE=arturo/firme/volta-app.requisito
ARTURO_MINIMO=0.2.20
# Le chiavi che firmano i tag volta-mod-<N>, scritte qui e non lette dal clone, come in volta/install.sh (#8042).
# Uguali a arturo/firme/volta.allowed_signers (banco VB09).
FIRMATARI_VOLTA='volta-fisso namespaces="git" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMxigdTwbY7QlBMadn1asHr6iiK+Jv0PMPkTQhl0ZVMw
volta-firma namespaces="git" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEAmRA34WusYdcwiGvyjByLcms7SxOBTP4ASXRMV7PCX'

say() { printf '%s\n' "$*"; }
# git verso il repository dei tester: l'accesso a GitHub è quello di gh, passato per questo solo comando (~/.gitconfig
# non si tocca)
git_tester() {
  case "$sorgente" in
    https://github.com/*)
      GIT_TERMINAL_PROMPT=0 git -c credential.https://github.com.helper= \
        -c "credential.https://github.com.helper=!gh auth git-credential" "$@" 2>&1 </dev/null ;;
    *) GIT_TERMINAL_PROMPT=0 git "$@" 2>&1 </dev/null ;;
  esac
}

# Tutto dentro una funzione: letto da una pipe, lo script parte solo quando è arrivato per intero.
principale() {
  repo=${VOLTA_BETA_REPO:-stellakamikaze/volta-beta}
  ramo=${VOLTA_BETA_RAMO:-main}
  sorgente=${VOLTA_BETA_SORGENTE:-https://github.com/$repo.git}
  releases=${HERDR_RELEASES_URL:-https://releases.herdr.dev}
  # Volta vera, non una finestra di prova: le cartelle sono quelle di serie.
  unset HERDR_APP_HOME VOLTA_CACHE 2>/dev/null || true
  # Lanciato da una sessione di Claude Code, questo script ne porta le variabili (#6748): un core avviato da qui le
  # darebbe a ogni scheda finché vive, e le sessioni aperte in Volta si crederebbero figlie di quella sessione,
  # senza trascrizione. Si tolgono tutte le CLAUDE*, tranne la cartella di configurazione scelta dalla persona.
  if [ -n "${CLAUDECODE:-}${CLAUDE_CODE_CHILD_SESSION:-}" ]; then
    for v in $(env | sed -n 's/^\(CLAUDE[A-Za-z0-9_]*\)=.*/\1/p'); do
      [ "$v" = CLAUDE_CONFIG_DIR ] || unset "$v"
    done
    unset AI_AGENT ARTURO_CODICE ARTURO_CONTINUA
    [ "${GIT_EDITOR:-}" != true ] || unset GIT_EDITOR
  fi
  app_home=$HOME/.config/herdr-app
  apps=$HOME/Applications
  app=$apps/Volta.app
  eseguibile=$app/Contents/MacOS/Volta
  cache=$HOME/.cache/volta
  fonte=$cache/beta-fonte
  casa_beta=$HOME/.local/share/volta-beta
  lavoro=$apps/Volta.app.installa.noindex

  # --- 1. Prerequisiti -----------------------------------------------------------------------------------
  sistema=${VOLTA_BETA_SISTEMA:-}
  if [ -z "$sistema" ]; then
    if [ "$(uname -s)" != Darwin ]; then sistema=altro
    elif [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then sistema=mac-arm
    else sistema=mac-intel; fi
  fi
  if [ "$sistema" != mac-arm ]; then
    say "VOLTA NO: questa versione di Volta gira solo sui Mac con processore Apple (M1 o successivi)."
    exit 1
  fi

  mancano=0
  manca() { mancano=$((mancano + 1)); say "MANCA: $1"; say "  Rimedio: $2"; }

  strumenti=1
  if ! xcode-select -p >/dev/null 2>&1; then
    strumenti=0
    manca "gli strumenti da riga di comando di Apple (portano git e python3)" "xcode-select --install"
  fi
  # Senza gli strumenti /usr/bin/python3 e /usr/bin/git sono segnaposto che aprono il dialogo di
  # installazione: non si provano.
  py=""
  if [ "$strumenti" = 1 ] || [ "$(command -v python3 2>/dev/null || true)" != /usr/bin/python3 ]; then
    if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then py=python3; fi
  fi
  if [ -z "$py" ] && [ "$strumenti" = 1 ]; then
    manca "Python 3.8 o successivo (il comando python3)" "brew install python"
  fi
  if ! command -v gh >/dev/null 2>&1; then
    manca "GitHub CLI (il comando gh): Volta si scarica col tuo account GitHub" "brew install gh, poi gh auth login"
  elif ! gh auth status >/dev/null 2>&1; then
    manca "l'accesso di gh al tuo account GitHub" "gh auth login"
  elif ! gh api "repos/$repo" --jq .full_name >/dev/null 2>&1; then
    manca "l'accesso del tuo account GitHub a $repo" "accetta l'invito che GitHub ti ha mandato per email, poi rilancia questo comando"
  fi
  if ! command -v claude >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/claude" ]; then
    manca "Claude Code (il comando claude)" "installa Claude Code, apri una sessione, poi rilancia questo comando"
  fi
  if [ -n "$py" ]; then
    arturo=$("$py" - "$ARTURO_MINIMO" <<'PY'
import json, os, sys
casa = os.path.expanduser("~")
def numeri(v):
    esce = []
    for x in str(v).lstrip("v").split("-")[0].split("."):
        try:
            esce.append(int(x))
        except ValueError:
            esce.append(0)
    return esce
try:
    with open(os.path.join(casa, ".claude", "plugins", "installed_plugins.json"), encoding="utf-8") as f:
        voci = (json.load(f).get("plugins") or {}).get("arturo@arturo") or []
    versione = str(voci[0].get("version") or "") if voci and isinstance(voci[0], dict) else ""
except (OSError, ValueError, AttributeError):
    versione = ""
if not versione:
    # Arturo come clone in ~/.claude (#7161): niente plugin, e la CLI sta lì
    print("ok" if os.path.isfile(os.path.join(casa, ".claude", "bin", "arturo")) else "assente")
elif numeri(versione) < numeri(sys.argv[1]):
    print("vecchio " + versione)
else:
    try:
        with open(os.path.join(casa, ".claude", "arturo", "radice"), encoding="utf-8") as f:
            r = os.path.expanduser(f.read().strip())
    except (OSError, ValueError):
        r = ""
    print("ok" if r and os.path.isfile(os.path.join(r, "bin", "arturo")) else "senza-radice")
PY
    )
    case "$arturo" in
      ok) ;;
      assente) manca "il plugin Arturo di Claude Code" "in Claude Code: /plugin marketplace add stellakamikaze/arturo, poi /plugin install arturo@arturo" ;;
      vecchio*) manca "il plugin Arturo $ARTURO_MINIMO o successivo (hai ${arturo#vecchio })" "in Claude Code apri /plugin, aggiorna Arturo, poi riapri Claude Code" ;;
      *) manca "la prima sessione di Claude Code col plugin Arturo" "apri Claude Code una volta, chiudilo, poi rilancia questo comando" ;;
    esac
  fi
  if [ "$mancano" != 0 ]; then
    say "VOLTA NO: sistema quello che manca qui sopra e rilancia. Non ho installato niente."
    exit 1
  fi

  # --- 2. La fonte: il repository dei tester -----------------------------------------------------------------
  say "VOLTA: scarico l'installazione da $repo..."
  mkdir -p "$cache" "$apps" "$HOME/.local/bin"
  rm -rf "$fonte"
  trap 'rm -rf "$fonte" "$lavoro"' EXIT
  # Si parte dal tag del mod più alto, non dalla punta di $ramo: il tag è firmato, un commit del ramo no (#8042).
  elenco=$(git_tester ls-remote --tags --refs "$sorgente" 'volta-mod-*') || {
    say "VOLTA ERRORE: non riesco a raggiungere $sorgente: $elenco"; exit 1; }
  tag=$(printf '%s\n' "$elenco" | sed -n 's|.*refs/tags/volta-mod-\([0-9][0-9]*\)$|\1|p' | sort -n | tail -n 1)
  [ -n "$tag" ] || { say "VOLTA ERRORE: in $repo non trovo un mod pubblicato. Segnalalo a chi ti ha invitato."; exit 1; }
  tag=volta-mod-$tag
  clone=$(git_tester clone --quiet --depth 1 --branch "$tag" "$sorgente" "$fonte") || {
    say "VOLTA ERRORE: non riesco a clonare $sorgente: $clone"; exit 1; }
  # La firma prima di usare o eseguire qualunque file del clone. Gli stessi controlli di volta/install.sh: una firma SSH
  # di FIRMATARI_VOLTA (verify-tag accetterebbe anche una GPG), sull'ultimo marcatore e col nome del tag scritto dentro.
  firmatari=$(mktemp "${TMPDIR:-/tmp}/volta-firmatari.XXXXXX")
  if [ -n "${VOLTA_BETA_FIRMATARI:-}" ]; then cat "$VOLTA_BETA_FIRMATARI" > "$firmatari"
  else printf '%s\n' "$FIRMATARI_VOLTA" > "$firmatari"; fi
  oggetto=$(git -C "$fonte" cat-file tag "$tag" 2>/dev/null </dev/null || true)
  ultima=$(printf '%s\n' "$oggetto" \
    | grep -E '^-----BEGIN (PGP SIGNATURE|PGP MESSAGE|SIGNED MESSAGE|SSH SIGNATURE)-----' | tail -n 1)
  dentro=$(printf '%s\n' "$oggetto" | sed -n 's/^tag //p' | head -n 1)
  firma_ok=0
  if [ "$ultima" = '-----BEGIN SSH SIGNATURE-----' ] && [ "$dentro" = "$tag" ] \
      && git -C "$fonte" -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$firmatari" verify-tag "$tag" >/dev/null 2>&1 </dev/null; then
    firma_ok=1
  fi
  rm -f "$firmatari"
  if [ "$firma_ok" != 1 ]; then
    say "VOLTA ERRORE: il mod $tag non ha la firma di Volta. Non installo niente. Segnalalo a chi ti ha invitato."
    rm -rf "$fonte"; rmdir "$cache" 2>/dev/null || true
    exit 1
  fi
  for f in arturo/installa-herdr.sh arturo/volta_mod.py "$REQUISITO_FILE" arturo/firme/volta.allowed_signers \
      volta-beta disinstalla.sh installa.sh; do
    [ -f "$fonte/$f" ] || { say "VOLTA ERRORE: nel repository manca $f. Segnalalo a chi ti ha invitato."; exit 1; }
  done
  REQUISITO=$(cat "$fonte/$REQUISITO_FILE")
  case "$REQUISITO" in
    *'certificate leaf = H"'*) ;;
    *) say "VOLTA ERRORE: $REQUISITO_FILE non dice l'impronta del certificato di Volta. Segnalalo a chi ti ha invitato."; exit 1 ;;
  esac

  # --- 3. Le voci prudenti di arturo.json, solo se mancano -----------------------------------------------------
  # Ripresa da sola, titolo dal modello e chiusura automatica nascono spenti: un tester li accende quando
  # li conosce. `chi` è il nome di chi usa la finestra; app_specchio e app_canale dicono da dove arriva l'app.
  mkdir -p "$app_home"
  voci=$(VOLTA_BETA_REPO_SCELTO="$repo" "$py" - "$cache" <<'PY'
import getpass, json, os, re, sys
from pathlib import Path
try:
    chi = re.sub(r"[^a-z0-9-]+", "-", getpass.getuser().lower()).strip("-")[:32]
except Exception:  # noqa: BLE001 senza nome utente la voce non si scrive
    chi = ""
print(json.dumps({"se_manca": {"ripresa": "spenta", "compito_modello": "spento", "congedo": "spento", "chi": chi,
                               "app_specchio": os.environ["VOLTA_BETA_REPO_SCELTO"],
                               "app_canale": (Path(sys.argv[1]) / "canale").as_uri()}}))
PY
  )
  # Le scrive volta_mod.py, l'unico che scrive arturo.json (#7026). Esce 3 con "<riga> <copia>" se il file non si legge.
  rc=0
  base=$(printf '%s' "$voci" | "$py" "$fonte/arturo/volta_mod.py" config 2>&1) || rc=$?
  if [ "$rc" = 3 ]; then
    say "VOLTA ERRORE: non riesco a leggere $app_home/arturo.json: c'è un errore alla riga ${base%% *}, o in quella prima, spesso una virgola di troppo. Non ho cambiato il file, e una copia sta in ${base#* }. Correggilo e rilancia questo comando."
    exit 1
  elif [ "$rc" != 0 ]; then
    say "VOLTA ERRORE: non riesco a scrivere $app_home/arturo.json: $base"
    exit 1
  fi

  # --- 4. L'app -----------------------------------------------------------------------------------------------
  if [ -x "$eseguibile" ]; then
    versione=$("$eseguibile" --version 2>/dev/null </dev/null | sed -n 's/^herdr-app //p' || true)
    say "VOLTA: l'app c'è già (${versione:-versione non letta}). Le versioni nuove le prende da sola."
  else
    say "VOLTA: scarico l'app..."
    specchio=$("$py" "$fonte/arturo/volta_mod.py" specchio 2>&1 </dev/null) || {
      say "VOLTA ERRORE: non riesco a scaricare l'app: $specchio"; exit 1; }
    pacco=$("$py" -c 'import json, sys
from urllib.parse import urlparse
from urllib.request import url2pathname
m = json.load(open(sys.argv[1], encoding="utf-8"))
print(url2pathname(urlparse(m["targets"]["macos-aarch64"]["url"]).path))' "$cache/canale/app/latest.json" 2>/dev/null) || pacco=""
    [ -n "$pacco" ] && [ -f "$pacco" ] || { say "VOLTA ERRORE: lo scarico non ha lasciato il pacchetto dell'app: $specchio"; exit 1; }
    rm -rf "$lavoro"
    mkdir -p "$lavoro"
    # percorsi e sha256 del pacchetto li ha già controllati lo specchio (pacco_buono)
    scritto=$(tar -xzf "$pacco" -C "$lavoro" 2>&1) || {
      say "VOLTA ERRORE: non riesco ad aprire il pacchetto dell'app: $scritto. Controlla lo spazio libero sul disco, poi rilancia."; exit 1; }
    [ -x "$lavoro/Volta.app/Contents/MacOS/Volta" ] || { say "VOLTA ERRORE: nel pacchetto non c'è Volta.app."; exit 1; }
    if ! firma=$(codesign --verify --deep --strict -R="$REQUISITO" "$lavoro/Volta.app" 2>&1); then
      say "VOLTA ERRORE: la firma dell'app scaricata non è quella di Volta. Non la installo."
      say "  $firma"
      exit 1
    fi
    # un'app con la quarantena di macOS non si apre (Gatekeeper): la build non è notarizzata
    xattr -dr com.apple.quarantine "$lavoro/Volta.app" 2>/dev/null || true
    scritto=$(mv "$lavoro/Volta.app" "$app" 2>&1) || {
      say "VOLTA ERRORE: non riesco a mettere Volta.app in ~/Applications: $scritto. Controlla lo spazio libero sul disco, poi rilancia."; exit 1; }
    rm -rf "$lavoro"
    versione=$("$eseguibile" --version 2>/dev/null </dev/null | sed -n 's/^herdr-app //p' || true)
  fi
  # Il collegamento herdr-app: lo usa il riavvio notturno per trovare il pacchetto. Uno che porta altrove
  # (Herdr ufficiale) è della persona e resta.
  collegamento=$HOME/.local/bin/herdr-app
  if [ ! -e "$collegamento" ] && [ ! -L "$collegamento" ]; then
    ln -s "$eseguibile" "$collegamento"
  elif [ "$(readlink "$collegamento" 2>/dev/null || true)" != "$eseguibile" ]; then
    say "VOLTA NOTA: ~/.local/bin/herdr-app porta a un altro programma e resta com'è. Volta si aggiorna lo stesso: la versione nuova entra quando la riapri."
  fi

  # --- 5. Il core di Herdr (i terminali), se manca ---------------------------------------------------------------
  if ! command -v hc >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/hc" ] && [ ! -x "$HOME/.local/bin/herdr-core" ]; then
    say "VOLTA: installo il core di Herdr, che tiene vivi i terminali..."
    if curl -fsSL "$releases/core/install.sh" -o "$cache/core-install.sh" && sh "$cache/core-install.sh" </dev/null >/dev/null 2>&1; then :
    else say "VOLTA NOTA: il core non si è installato. Volta lo propone alla prima apertura."; fi
    rm -f "$cache/core-install.sh"
  fi

  # --- 6. Layout, tema, mod e tasti ------------------------------------------------------------------------------
  # La cartella dei progetti: installa-herdr.sh la riscrive in arturo.json da PROJECTS_BASE, e il suo default
  # (~/Documents/ClaudeCode) è per i Mac di chi sviluppa Volta. Una cartella già scritta in arturo.json resta.
  # Senza, la cartella di serie dei tester è ~/Progetti: fuori da Documenti macOS non chiede permessi a Volta
  # né a Herdr Core, e le schede nascono nella loro cartella (#6740). Chi ha già ~/Documents/ClaudeCode la tiene.
  if [ -z "${PROJECTS_BASE:-}" ]; then
    if [ -n "$base" ]; then PROJECTS_BASE=$base
    elif [ -d "$HOME/Documents/ClaudeCode" ]; then PROJECTS_BASE=$HOME/Documents/ClaudeCode
    else PROJECTS_BASE=$HOME/Progetti; fi
  fi
  # "~/Progetti" scritto a mano in arturo.json (#7161): la shell apre la tilde solo fuori dalle virgolette.
  case "$PROJECTS_BASE" in "~") PROJECTS_BASE=$HOME ;; "~/"*) PROJECTS_BASE=$HOME/${PROJECTS_BASE#"~/"} ;; esac
  export PROJECTS_BASE
  case "$PROJECTS_BASE" in
    "$HOME/Documents"|"$HOME/Documents/"*) documenti=1 ;;
    *) documenti=0 ;;
  esac
  layout=$(ARTURO_HERDR_PLUGIN=1 ARTURO_HERDR_PROGRAMMA="$eseguibile" ARTURO_HERDR_NON_APRIRE=1 \
    sh "$fonte/arturo/installa-herdr.sh" 2>&1 </dev/null) || {
    say "VOLTA ERRORE: la finestra di Arturo non si è installata:"; say "$layout"; exit 1; }
  printf '%s\n' "$layout" | grep '^tasto ' || true

  # --- 7. Gli aggiornamenti: il mod dal repository dei tester, ogni ora ------------------------------------------
  # Le firme vanno accanto a volta_mod.py prima del primo controllo: il mod arriva solo da un tag volta-mod-<N>
  # firmato da una chiave di volta.allowed_signers, e quelle dopo arrivano solo dentro un mod firmato (#6244).
  mkdir -p "$app_home/firme"
  cp "$fonte/arturo/firme/volta.allowed_signers" "$fonte/$REQUISITO_FILE" "$app_home/firme/"
  attivo=$("$py" "$fonte/arturo/volta_mod.py" attiva "$sorgente" --ramo "$ramo" 2>&1 </dev/null) || {
    say "VOLTA ERRORE: il controllo orario non si è acceso: $attivo"; exit 1; }
  case "$attivo" in *"non caricato"*) say "VOLTA NOTA: $attivo" ;; esac
  controllo=$("$py" "$app_home/volta_mod.py" controlla --forza 2>&1 </dev/null) || {
    say "VOLTA ERRORE: il primo aggiornamento del mod non è riuscito: $controllo"; exit 1; }

  # --- 8. Il comando volta-beta ----------------------------------------------------------------------------------
  mkdir -p "$casa_beta"
  cp "$fonte/volta-beta" "$fonte/disinstalla.sh" "$fonte/installa.sh" "$casa_beta/"
  chmod +x "$casa_beta/volta-beta"
  ln -sf "$casa_beta/volta-beta" "$HOME/.local/bin/volta-beta"
  case ":$PATH:" in
    *":$HOME/.local/bin:"*) comando=volta-beta ;;
    *) comando="~/.local/bin/volta-beta" ;;
  esac

  # --- 9. Herdr Core e Documenti, solo con i progetti in Documenti ---------------------------------------------
  # Le schede di Volta girano dentro Herdr Core, che launchd avvia come app a sé (dev.herdr.core): il permesso
  # di macOS su Documenti gli serve suo, quello di Volta non basta (#6740). Qui la domanda di macOS esce
  # mentre la persona guarda l'installatore, un dialogo alla volta, prima dell'apertura di Volta. Il core
  # nasce da questa shell, mai dal controllo orario in sandbox. Una risposta No resta: allora si apre il
  # pannello dove si accende. La prova sta in volta-beta (`documenti`), la stessa riga di `volta-beta stato`.
  avviso=""
  if [ "$documenti" = 1 ]; then
    hc=$(command -v hc 2>/dev/null || echo "$HOME/.local/bin/hc")
    if [ -x "$hc" ]; then
      say "VOLTA: controllo che le schede di Volta leggano Documenti. Se macOS chiede l'accesso a Documenti per Herdr Core, rispondi Consenti."
      "$hc" server start >/dev/null 2>&1 </dev/null || true
      rc=0
      prova=$("$py" "$casa_beta/volta-beta" documenti --attesa 180 2>&1 </dev/null) || rc=$?
      # Il permesso dato dopo l'avvio del core non arriva alle schede: il processo che le tiene resta quello di
      # prima (#6748). Senza schede aperte il core si riavvia qui, e la prova si ripete.
      if [ "$rc" = 1 ] && "$py" "$casa_beta/volta-beta" core --attesa 180 >/dev/null 2>&1 </dev/null; then rc=0; fi
      case "$rc" in
        0) say "VOLTA: le schede di Volta leggono Documenti." ;;
        1)
          avviso="VOLTA ATTENZIONE: macOS nega Documenti a Herdr Core, e le schede di Volta nascono senza cartella. Nel pannello File e cartelle accendi Documenti sotto Herdr Core, poi esegui $comando core."
          say "$avviso"
          [ "${VOLTA_BETA_NON_APRIRE:-0}" = 1 ] \
            || open "x-apple.systempreferences:com.apple.preference.security?Privacy_FilesAndFolders" 2>/dev/null \
            || say "VOLTA NOTA: il pannello non si è aperto da solo. Aprilo da Impostazioni di Sistema > Privacy e sicurezza > File e cartelle." ;;
        *) say "VOLTA NOTA: ${prova:-la prova di Documenti non ha risposto}. Controlla più tardi con $comando stato." ;;
      esac
    else
      say "VOLTA NOTA: senza il core di Herdr non provo Documenti dalle schede. Controlla più tardi con $comando stato."
    fi
  fi

  # --- 10. Apertura -----------------------------------------------------------------------------------------------
  if [ "${VOLTA_BETA_NON_APRIRE:-0}" != 1 ]; then
    if [ "$documenti" = 1 ]; then
      say "VOLTA: apro Volta. macOS chiede l'accesso alla cartella Documenti anche per Volta: rispondi Consenti. Finché un dialogo resta aperto, Documenti è bloccata per tutto il Mac."
    else
      say "VOLTA: apro Volta."
    fi
    open "$app" || say "VOLTA NOTA: Volta non si è aperta da sola. Aprila da ~/Applications."
  fi
  case "$PROJECTS_BASE" in
    "$HOME"/*) cartella="~/${PROJECTS_BASE#"$HOME"/}" ;;
    *) cartella=$PROJECTS_BASE ;;
  esac
  say "VOLTA: i progetti stanno in $cartella, una sottocartella per progetto."
  say "VOLTA OK: Volta ${versione:-} è installata. Comandi: $comando stato, aggiorna, segnala, disinstalla."
  # l'avviso torna in fondo: è l'ultima riga che la persona legge
  [ -z "$avviso" ] || say "$avviso"
}

principale "$@"
