#!/bin/sh
# Installa Herdr (herdr.dev) con il layout di Arturo e lo apre.
# Lo lancia /setup dopo il sì della persona (shared/setup-herdr.md). Si può rilanciare:
# non riscarica Herdr se c'è già, non tocca i tasti né le scelte della persona.
#
# Variabili per i banchi: HERDR_APP_HOME (cartella di Herdr), ARTURO_HERDR_INSTALLER (installer finto),
# ARTURO_HERDR_SISTEMA (mac-arm, mac-intel, windows, linux), ARTURO_HERDR_NON_APRIRE=1,
# ARTURO_HERDR_FIRMA (assente o presente: l'identità di firma locale senza chiedere al portachiavi),
# ARTURO_HERDR_VERSIONE (la versione di Herdr, senza chiederla a herdr-app --version).
#
# ARTURO_HERDR_PLUGIN=1 (#6217): per chi ha Arturo come plugin di Claude Code e riceve questa cartella da
# un'altra parte (i tester di Volta). La voce arturo di arturo.json non nomina una cartella: cerca Arturo a
# ogni chiamata in ~/.claude/arturo/radice, che il plugin riscrive a ogni sessione, così un aggiornamento
# del plugin non la lascia puntata a una versione tolta. Niente radice, e niente proposte HERDR NASCITA e
# HERDR SERVIZIO: i loro comandi li conosce /setup del clone. Senza la variabile non cambia niente.
#
# ARTURO_HERDR_PROGRAMMA=<eseguibile> (#6217): l'app è già installata da chi chiama (l'installatore dei
# tester mette Volta.app) e questo è il suo eseguibile. Herdr non si scarica, Arturo.app non si costruisce,
# la versione e il controllo del mod li dà quell'eseguibile e non l'herdr-app del PATH, e l'app non si apre:
# la apre chi chiama. Senza la variabile non cambia niente.
set -eu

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

plugin=${ARTURO_HERDR_PLUGIN:-0}
programma=${ARTURO_HERDR_PROGRAMMA:-}

qui=$(cd "$(dirname "$0")" && pwd)
# La cartella di Arturo (clone in ~/.claude o plugin): shared/volta sta due livelli sotto.
radice=$(cd "$qui/../.." && pwd)
say() { printf '%s\n' "$*"; }

sistema=${ARTURO_HERDR_SISTEMA:-}
if [ -z "$sistema" ]; then
  case "$(uname -s)" in
    Darwin)
      if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then sistema=mac-arm; else sistema=mac-intel; fi ;;
    MINGW* | MSYS* | CYGWIN*) sistema=windows ;;
    *) sistema=linux ;;
  esac
fi
case "$sistema" in
  mac-intel) say "HERDR NO: Herdr non gira sui Mac con processore Intel. Arturo funziona lo stesso nel Terminale."; exit 0 ;;
  linux) say "HERDR NO: su Linux questo passo per ora non c'è. Arturo funziona lo stesso nel terminale."; exit 0 ;;
esac

# Percorsi in forma Windows quando servono (C:/Users/...), uguali altrove.
percorso() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }

# Anche su Windows Herdr legge ~/.config/herdr-app, non %APPDATA% (Herdr 0.1.14, provato il 9/11/2026).
app_home=${HERDR_APP_HOME:-$HOME/.config/herdr-app}

# 1. Herdr, dall'installer ufficiale (verifica sha256 e firma), solo se manca.
ha_herdr() {
  [ -n "$programma" ] && return 0
  [ -n "${ARTURO_HERDR_INSTALLER:-}" ] && return 1
  command -v herdr-app >/dev/null 2>&1 || [ -x "$HOME/.local/bin/herdr-app" ] || [ -d "$HOME/Applications/Herdr.app" ] || [ -d /Applications/Herdr.app ]
}
if ha_herdr; then
  say "Herdr c'è già: aggiorno solo il layout di Arturo."
else
  say "Scarico Herdr da herdr.dev..."
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  if [ -n "${ARTURO_HERDR_INSTALLER:-}" ]; then
    sh "$ARTURO_HERDR_INSTALLER"
  elif [ "$sistema" = windows ]; then
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://releases.herdr.dev/app/install.ps1 | iex"
  else
    curl -fsSL https://releases.herdr.dev/app/install.sh -o "$tmp/install.sh"
    sh "$tmp/install.sh"
  fi
fi

# 2. Il layout, il tema, il mod e i font di Arturo.
# Il mod nuovo si prepara in volta-mod/installa e non in mods/: una Volta aperta carica ogni cartella di mods/.
# Con ARTURO_HERDR_PROGRAMMA si controlla lì, prima di toccare layout, temi e mod: prima il mod bocciato
# prendeva il posto di quello buono (12/12/2026).
nuovo=$app_home/volta-mod/installa/arturo
rm -rf "$app_home/volta-mod/installa"
mkdir -p "$app_home/volta-mod/installa"
cp -R "$qui/mods/arturo" "$nuovo"
via_il_nuovo() { rm -rf "$app_home/volta-mod/installa"; rmdir "$app_home/volta-mod" 2>/dev/null || true; }
controlla_nuovo() { esito=$("$programma" check "$nuovo" 2>&1 </dev/null); }
# Il controllo non è girato: le parole sono quelle di NON_GIRATO in volta_mod.py, cercate nell'ultima riga.
non_girato() {
  motivo=$(printf '%s\n' "$esito" | grep -v '^[[:space:]]*$' | tail -n 1 || true)
  printf '%s\n' "$motivo" | grep -qiE 'did not connect|connection refused|timed out|timeout'
}
if [ -n "$programma" ] && ! controlla_nuovo; then
  # sul Mac lento o carico il primo avvio dell'app può non rispondere: una seconda prova, e basta
  if non_girato && controlla_nuovo; then :
  elif non_girato; then
    via_il_nuovo
    say "HERDR ERRORE: il controllo del mod non è partito ($motivo). Non ho cambiato niente: rilancia il comando."
    exit 1
  else
    via_il_nuovo
    say "HERDR ERRORE: l'app non carica il mod nuovo: ${motivo:-check rosso}. Di solito l'app è più vecchia del mod. Non ho cambiato niente: apri Volta, lascia che si aggiorni e rilancia il comando."
    exit 1
  fi
fi
mkdir -p "$app_home/layouts" "$app_home/themes" "$app_home/mods"
cp "$qui/layouts/arturo.json" "$qui/layouts/arturo.svg" "$app_home/layouts/"
cp "$qui"/themes/*.json "$app_home/themes/"
rm -rf "$app_home/mods/arturo"
mv "$nuovo" "$app_home/mods/arturo"
# volta_mod.py accanto al mod: la scelta della cartella dei progetti nel benvenuto passa da lui (#6976, #7026)
cp "$qui/volta_mod.py" "$app_home/volta_mod.py"
via_il_nuovo

# 3. Come il mod chiama Arturo, e dove stanno i progetti.
# Il primo Python che risponde davvero: su Windows python3 può essere lo stub dello Store, che
# esiste come comando ma esce 9009 e rimanda allo Store (#5079).
py=""
for c in python3 python; do
  if "$c" -c "import sys" >/dev/null 2>&1; then py=$c; break; fi
done
[ -n "$py" ] || { say "HERDR ERRORE: manca Python (python3 o python) per scrivere la configurazione."; exit 1; }
# Tasti: sui Mac quelli con ⌘; altrove ⌘ sarebbe il tasto Windows, che il sistema si tiene.
# I tasti di serie di Herdr dello stesso sistema (copie di defaults/): la base di un keys.json che non c'è.
tasti=keys.json
serie=keys-herdr-macos.json
[ "$sistema" = mac-arm ] || { tasti=keys-ctrl.json; serie=keys-herdr.json; }
# Senza PROJECTS_BASE resta la cartella già scelta (#6976): un rilancio la rimetteva a quella di serie.
base=${PROJECTS_BASE:-}
[ -n "$base" ] || base=$("$py" -c 'import json, sys
b = json.load(open(sys.argv[1], encoding="utf-8")).get("base")
sys.stdout.buffer.write((b if isinstance(b, str) else "").encode("utf-8"))' "$app_home/arturo.json" 2>/dev/null) || base=""
[ -n "$base" ] || base=$HOME/Documents/ClaudeCode
# Una tilde fra virgolette non la apre la shell (#7161): mkdir farebbe una cartella di nome "~".
case "$base" in "~") base=$HOME ;; "~/"*) base=$HOME/${base#"~/"} ;; esac
mkdir -p "$base"
versione=""
[ -z "$programma" ] || versione=$("$programma" --version 2>/dev/null | sed -n 's/^herdr-app //p' || true)
[ -n "$versione" ] || [ -n "$programma" ] || versione=$(herdr-app --version 2>/dev/null | sed -n 's/^herdr-app //p' || true)
[ -n "$versione" ] || [ -n "$programma" ] || versione=$("$HOME/.local/bin/herdr-app" --version 2>/dev/null | sed -n 's/^herdr-app //p' || true)
ARTURO_HERDR_VERSIONE="${ARTURO_HERDR_VERSIONE:-$versione}" ARTURO_TASTI="$tasti" ARTURO_SERIE="$serie" ARTURO_PY="$py" ARTURO_BIN="$(percorso "$radice/bin/arturo")" ARTURO_RADICE="$(percorso "$radice")" ARTURO_BASE="$(percorso "$base")" \
"$py" - "$qui" "$app_home" <<'PY'
import json, os, subprocess, sys
qui, app = sys.argv[1], sys.argv[2]

def scrivi(nome, dati):
    dst = os.path.join(app, nome)
    tmp = dst + ".arturo-tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dati, f, indent=2, ensure_ascii=False)
    os.replace(tmp, dst)

def leggi(nome):
    p = os.path.join(app, nome)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)

# arturo.json: arturo, radice e base si riscrivono, le altre chiavi della persona (note_progetto) restano.
# radice è la cartella di Arturo: i suggerimenti la usano per i file di istruzioni, che non sempre stanno in ~/.claude.
# Le scrive volta_mod.py, l'unico che scrive arturo.json (#7026).
arturo = {"metti": {"arturo": [os.environ["ARTURO_PY"], os.environ["ARTURO_BIN"]], "radice": os.environ["ARTURO_RADICE"], "base": os.environ["ARTURO_BASE"]}}
# Alla prima installazione il benvenuto chiede dove stanno i progetti e propone questa cartella (#6976). Chi ha già una
# base non se lo sente chiedere. Un file che non si legge lo ferma "config", qui sotto.
try:
    if not (leggi("arturo.json") or {}).get("base"):
        arturo["metti"]["base_da_scegliere"] = True
except (ValueError, AttributeError):
    pass
# Arturo come plugin (ARTURO_HERDR_PLUGIN=1, #6217): la voce cerca Arturo a ogni chiamata nel file che il
# plugin riscrive a ogni sessione. Resta un argv che comincia col Python (il mod lancia i suoi script con
# arturo[0]; senza quel file vale il clone in ~/.claude, #7161) e che nomina "arturo" (conArturo di aperture.js), ma non finisce in bin/arturo: così il mod e
# volta_mod.py prendono la cartella dallo stesso file. Su Windows execv non aspetta il figlio: lì si lancia.
LANCIA = """import os, subprocess, sys
f = os.path.join(os.path.expanduser("~"), ".claude", "arturo", "radice")
try:
    r = open(f, encoding="utf-8").read().strip()
except (OSError, ValueError):
    r = ""
b = os.path.join(os.path.expanduser(r), "bin", "arturo") if r else ""
if not os.path.isfile(b):
    b = os.path.join(os.path.expanduser("~"), ".claude", "bin", "arturo")
if not os.path.isfile(b):
    sys.exit("Arturo non trovato: " + f + " non dice dove sta. Apri una sessione di Claude Code e riprova.")
argv = [sys.executable, b] + sys.argv[2:]
if os.name == "nt":
    sys.exit(subprocess.call(argv))
os.execv(sys.executable, argv)
"""
if os.environ.get("ARTURO_HERDR_PLUGIN") == "1":
    arturo["metti"]["arturo"] = [os.environ["ARTURO_PY"], "-c", LANCIA, "arturo"]
    del arturo["metti"]["radice"]
    arturo["togli"] = ["radice"]
r = subprocess.run([sys.executable, os.path.join(qui, "volta_mod.py"), "config"], input=json.dumps(arturo).encode("ascii"),
                   stdout=subprocess.PIPE, env=dict(os.environ, HERDR_APP_HOME=app))
if r.returncode == 3:
    riga, _, copia = r.stdout.decode("utf-8", "replace").strip().partition(" ")
    sys.exit(f"HERDR ERRORE: arturo.json ha un errore alla riga {riga}, o in quella prima. Non l'ho cambiato, e una copia sta in {copia}. Correggilo e rilancia.")
if r.returncode != 0:
    sys.exit("HERDR ERRORE: non riesco a scrivere arturo.json: " + r.stdout.decode("utf-8", "replace").strip())

# Tasti: si aggiungono; un tasto che la persona usa già per altro resta suo.
# Uno solo si prende a Herdr: il tasto della scheda nuova (tab.new, una shell), e solo se fa ancora quella
# (#5290). Dal 12/11/2026 quel tasto apre le tessere dei progetti (arturo.casa, #5371) e prende anche il
# tasto che faceva la sessione nuova della Volta di prima (arturo.volta-nuova, ora la prima tessera).
PRENDE = {"arturo.casa": ("tab.new", "arturo.volta-nuova"),
          # ⌘W e Ctrl+W: la sessione davanti si chiude col congedo e lascia subito elenco e giro (12/11/2026)
          "arturo.volta-chiudi": ("tab.close",),
          # ⌘N e Ctrl+Shift+N: il compito nuovo al posto dello spazio nuovo di Herdr, che resta nel menu File (#6186)
          "arturo.compito": ("space.new",),
          # la prossima sessione che ti aspetta, al posto della scheda dopo di Herdr (12/12/2026)
          "arturo.volta-aspetta": ("agent.next",)}
# Un tasto rimasto su un mod di Arturo tolto non apre più niente: vale come libero e si riallinea.
# Solo questi tre valori esatti, e solo sui tasti di Arturo: ogni altro tasto resta della persona.
VECCHI = ("mod.open:arturo-progetti", "mod.open:arturo-chrome", "mod.open:arturo-stato")
# Senza keys.json si parte dai tasti di serie di Herdr: Herdr li scrive solo se il file manca, e un
# file coi soli tasti di Arturo lasciava Volta senza ⌘W, ⌘C, ⌘V e gli altri (#5369, 12/11/2026).
tasti = leggi("keys.json")
if tasti is None:
    with open(os.path.join(qui, os.environ["ARTURO_SERIE"]), encoding="utf-8") as f:
        tasti = json.load(f)
with open(os.path.join(qui, os.environ["ARTURO_TASTI"]), encoding="utf-8") as f:
    nuovi = json.load(f)
for sez, voci in nuovi.items():
    mia = tasti.setdefault(sez, {})
    for k, v in voci.items():
        if mia.get(k) in VECCHI:
            del mia[k]
        if k in mia and mia[k] != v and mia[k] not in PRENDE.get(v, ()):
            print(f"tasto {k} lasciato com'era ({mia[k]})")
            continue
        mia[k] = v
scrivi("keys.json", tasti)

# Impostazioni: la telemetria di Herdr resta spenta finché la persona non la accende.
imp = leggi("settings.json") or {}
imp.setdefault("telemetry", False)
imp.setdefault("sounds", {"enabled": True})
scrivi("settings.json", imp)

# Primo avvio: niente benvenuto né note di versione di Herdr in inglese, si parte dal layout di Arturo.
if leggi("shared.json") is None:
    scrivi("shared.json", {"layout": "arturo", "frame.welcomed": "skipped", "workspace.panels": []})
versione = os.environ.get("ARTURO_HERDR_VERSIONE", "")
if versione and leggi("update-notes.json") is None:
    scrivi("update-notes.json", {"last_run": versione, "presented": [versione]})
PY

# 4. Su Windows i terminali di Herdr partono in Git Bash, come vuole Arturo.
if [ "$sistema" = windows ]; then
  # herdr-core su Windows legge %APPDATA%\herdr-core\config.toml, non ~/.config come l'app: lo dice il suo
  # aiuto (hc 0.1.22), e config_core() di volta_mod.py scrive lì machine_timeout (rev-5/12 n.27).
  core_conf="$(percorso "${APPDATA:-$HOME/AppData/Roaming}")/herdr-core/config.toml"
  mkdir -p "$(dirname "$core_conf")"
  touch "$core_conf"
  # La chiave va prima della prima tabella ([...]), come con_timeout() di volta_mod.py: dopo, TOML la leggerebbe
  # dentro la tabella. Una `shell` dentro una tabella non conta (rev-5/12 n.27).
  if ! awk '/^[[:space:]]*\[/ { exit } /^[[:space:]]*shell[[:space:]]*=/ { t = 1; exit } END { exit !t }' "$core_conf"; then
    VOLTA_SHELL=$(printf 'shell = ["%s", "-l"]' "$(percorso "$(command -v bash)")") \
      awk '!f && /^[[:space:]]*\[/ { print ENVIRON["VOLTA_SHELL"]; print ""; f = 1 } { print } END { if (!f) print ENVIRON["VOLTA_SHELL"] }' \
      "$core_conf" > "$core_conf.nuovo" && mv "$core_conf.nuovo" "$core_conf"
  fi
fi

# 5. Sul Mac, Arturo.app: Herdr col nome e l'icona di Arturo, riallineata dopo ogni aggiornamento.
app_arturo=""
if [ "$sistema" = mac-arm ] && [ -z "$programma" ] && [ -z "${ARTURO_HERDR_INSTALLER:-}" ] && [ -d "$HOME/Applications/Herdr.app" ]; then
  sh "$qui/arturo-app.sh" --agente || say "Arturo.app non è pronta: Herdr funziona lo stesso col suo nome."
  [ -d "$HOME/Applications/Arturo.app" ] && app_arturo="$HOME/Applications/Arturo.app"
fi

# 5b. La firma locale di Arturo.app (#5020): senza, macOS richiede i permessi a ogni aggiornamento di Herdr.
# Lo script la propone e basta: firma-locale.sh chiede la password del Mac, quindi lo lancia la persona.
firma=${ARTURO_HERDR_FIRMA:-}
if [ -z "$firma" ] && [ -n "$app_arturo" ]; then
  if security find-identity -v -p codesigning 2>/dev/null | grep -q '"Arturo firma locale"'; then firma=presente; else firma=assente; fi
fi
if [ "$sistema" = mac-arm ] && [ "$firma" = assente ]; then
  say "HERDR FIRMA: perché macOS ricordi i permessi di Arturo.app dopo ogni aggiornamento, lancia nel tuo Terminale: sh \"$(percorso "$qui/firma-locale.sh")\""
fi

# 5c. La nascita in background (#5172): il comando claude dei terminali fa nascere la sessione in background
# e la apre lì, così Volta la apre da ogni macchina anche mentre lavora. I file si copiano sempre; il blocco
# nel file di avvio della shell lo scrive solo volta-nascita.sh, col sì della persona (/setup lancia il
# comando della riga HERDR NASCITA, o "no" per non sentirsela riproporre). Sul Mac zsh e bash, su Windows
# il profilo di PowerShell.
if [ "$sistema" = mac-arm ] || [ "$sistema" = windows ]; then
  cp "$qui/volta-claude.sh" "$app_home/volta-claude"
  cp "$qui/nascita.sh" "$app_home/volta-nascita.sh"
  chmod +x "$app_home/volta-claude" "$app_home/volta-nascita.sh"
  [ "$sistema" = windows ] && cp "$qui/volta-claude.ps1" "$app_home/volta-claude.ps1"
  nascita=$(percorso "$app_home/volta-nascita.sh")
  stato_nascita=$(sh "$app_home/volta-nascita.sh" stato)
  # Arturo come plugin: i file si copiano, la nascita non si propone (nessuno stato, nessuna riga).
  [ "$plugin" = 1 ] && stato_nascita=""
  if printf '%s\n' "$stato_nascita" | grep -q '^assente' && ! printf '%s\n' "$stato_nascita" | grep -q '^rifiutata'; then
    say "HERDR NASCITA: perché Volta apra da ogni macchina le sessioni che apri nel terminale, il comando claude può farle nascere in background. Si accende con: sh \"$nascita\" metti (per non sentirtelo riproporre: sh \"$nascita\" no)"
  fi
  # Una funzione o un alias claude della persona vincono sul blocco, e PowerShell con la policy Restricted
  # non legge il profilo: va detto, o la nascita resta spenta senza motivo.
  printf '%s\n' "$stato_nascita" | while IFS= read -r riga; do
    case "$riga" in
      "funzione "*.ps1) say "HERDR NASCITA FUNZIONE: in ${riga#funzione } c'è già una funzione claude, che vince sul blocco di Volta. Perché le sessioni nascano in background, falla finire con & '$(percorso "$app_home/volta-claude.ps1")' @args al posto della chiamata a claude.exe." ;;
      "funzione "*) say "HERDR NASCITA FUNZIONE: in ${riga#funzione } c'è già una funzione claude, che vince sul blocco di Volta. Perché le sessioni nascano in background, falla finire con \"$(percorso "$app_home/volta-claude")\" \"\$@\" al posto di command claude \"\$@\"." ;;
      "vecchio "*) say "HERDR NASCITA VECCHIA: in ${riga#vecchio } il blocco di Volta è di prima del 5/12/2026 e definisce claude(): con un alias claude dà un errore di sintassi a ogni shell. Si riscrive con: sh \"$nascita\" metti" ;;
      "alias "*) say "HERDR NASCITA ALIAS: in ${riga#alias } c'è un alias claude, che vince sul blocco di Volta. Perché le sessioni nascano in background, togli l'alias e metti nel PATH la cartella del claude a cui punta." ;;
      "policy "*) f=${riga#policy }; say "HERDR NASCITA POLICY: PowerShell non legge il profilo ${f% *} (ExecutionPolicy ${f##* }), quindi il blocco di Volta non parte. Si sblocca, se lo scegli, con: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned" ;;
      "utf16 "*) say "HERDR NASCITA UTF16: il profilo ${riga#utf16 } è salvato in UTF-16 e il blocco di Volta non lo tocca. Risalvalo in UTF-8 per accendere la nascita." ;;
    esac
  done
  # Il servizio di Claude fisso (#5208): senza, il primo claude --bg lo accende a tempo, e da ssh o da
  # hc exec nasce nel posto sbagliato. Su Windows un'attività all'accesso, sul Mac il LaunchAgent di
  # servizi-gui.sh, che vuole prima l'accesso di claude a Documenti: qui lo si propone soltanto, e /setup
  # sa cosa farne (shared/setup-herdr.md). I due nomi sono quelli di servizio-claude.ps1 e servizi-gui.sh
  # (banco HZ43).
  if [ "$plugin" = 1 ]; then
    : # Arturo come plugin: il servizio non si propone
  elif [ "$sistema" = windows ]; then
    cp "$qui/servizio-claude.ps1" "$app_home/servizio-claude.ps1"
    if ! MSYS_NO_PATHCONV=1 schtasks /query /tn ArturoServizioClaude >/dev/null 2>&1; then
      say "HERDR SERVIZIO: perché le sessioni in background non muoiano con chi le fa nascere, il servizio di Claude può partire a ogni accesso. Si accende con: powershell -NoProfile -ExecutionPolicy Bypass -File \"$(percorso "$app_home/servizio-claude.ps1")\""
    fi
  elif [ ! -f "$HOME/Library/LaunchAgents/org.stellakamikaze.arturo.claude-daemon.plist" ]; then
    say "HERDR SERVIZIO: perché le sessioni in background non muoiano con chi le fa nascere, il servizio di Claude può partire a ogni login. Dai a claude l'accesso a Documenti (Impostazioni di Sistema, Privacy e sicurezza, File e cartelle), poi: sh \"$qui/servizi-gui.sh\" --launchd"
  fi
fi

# 6. Controllo del mod (con ARTURO_HERDR_PROGRAMMA è già fatto al passo 2) e apertura.
if [ -z "$programma" ] && command -v herdr-app >/dev/null 2>&1 && [ -z "${ARTURO_HERDR_INSTALLER:-}" ]; then
  herdr-app check "$app_home/mods/arturo" >/dev/null || { say "HERDR ERRORE: il mod di Arturo non si carica (herdr-app check)."; exit 1; }
fi
if [ "${ARTURO_HERDR_NON_APRIRE:-0}" != 1 ] && [ -z "$programma" ]; then
  if [ "$sistema" = mac-arm ]; then
    if [ -n "$app_arturo" ]; then open "$app_arturo" 2>/dev/null || true
    else open -a Herdr 2>/dev/null || open "$HOME/Applications/Herdr.app" 2>/dev/null || true; fi
  fi
fi
say "HERDR OK: Herdr è pronto col layout di Arturo."
