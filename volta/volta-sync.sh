#!/bin/bash
# Volta: tiene la fork allineata a Herdr e pubblica la build sul canale.
# Gira sul Mac che pubblica, di solito dal LaunchAgent giornaliero (volta-agente.sh).
#
#   volta-sync.sh              se Herdr ha un tag nuovo: rebase del ramo volta, build, controllo
#                              dei mod, push del ramo e pubblicazione nel canale. Senza tag nuovo, build e
#                              pubblicazione se il programma è cambiato dall'ultima build
#   volta-sync.sh --forza      rifà build e pubblicazione anche se non è cambiato niente
#   volta-sync.sh --solo-build build e controlli, senza push né pubblicazione (firma ad hoc ammessa)
#
# Parte sempre dall'ultima versione firmata, cioè dal tag volta-mod-<N> più alto verificato da firmato.py, mai dalla
# punta di origin/volta (#7404, 16/12/2026): un push senza la chiave dei rilasci non si costruisce e non va ai tester.
# Un tag nuovo di Herdr si prende solo se la punta di origin/volta è quella firmata: se no lo script dice IN ATTESA e
# aspetta volta/dirama.py. Il ramo portato sul tag nuovo riceve qui il suo volta-mod-<N+1>, spinto insieme al ramo.
#
# Esito: l'ultima riga dice VOLTA SYNC OK, ALLINEATA, IN ATTESA, CONFLITTO o ERRORE. Exit 0 = ok, allineata o in
# attesa, 2 = conflitto di rebase (la versione pubblicata resta quella di prima), 1 = errore.
# Conflitto risolto a mano: si pubblica su GitHub il ramo volta-<tag>-da-<commit>, cioè le patch di
# Volta già portate su <tag> a partire da <commit> di volta. Alla corsa dopo lo script prende quel ramo
# (il più vicino alla punta, se sono più d'uno) e ci riapplica sopra con cherry-pick i commit arrivati
# su volta dopo <commit>, merge compresi (17/11/2026, tag v0.1.16; merge dal 18/11).
# La punta del ramo risolto va firmata con la chiave dei rilasci, se no il ramo si ignora (#7404):
#   git -c gpg.format=ssh -c user.signingkey=~/.ssh/volta-rilasci commit --amend --no-edit -S
# Variabili: VOLTA_REPO, VOLTA_CANALE (cartella servita), VOLTA_RELEASES_URL (indirizzo del canale),
# VOLTA_MODS (clone del ramo herdr di Arturo coi mod), VOLTA_FIRMA (locale|adhoc), VOLTA_AVVISO, ZIG,
# VOLTA_CARGO (il cargo dei test, di serie quello del PATH: lo cambia solo il banco).
# L'indirizzo del canale viene da VOLTA_RELEASES_URL, poi da `app_canale` di arturo.json nella casa
# dell'app, come per l'app (src/update.rs). Senza nessuno dei due la pubblicazione non parte.
# Un conflitto nuovo, o un test rosso su un tag, si segnala una volta col comando VOLTA_AVVISO (di serie ~/.config/volta/avviso),
# se è eseguibile: riceve la frase come unico argomento. Senza comando la frase resta solo nel log.
set -euo pipefail

# Lo script sta nel repository che fa avanzare con git: bash lo legge a pezzi, e un checkout che lo
# cambia a metà corsa gli farebbe eseguire righe sbagliate. Gira quindi da una copia.
#
# La copia gira dentro sandbox-exec, con Documenti, Scrivania e Download negati (19/11/2026). Alle 05:30
# cargo, che non è un programma di sistema, ha toccato Documenti: macOS ha aperto il dialogo del permesso
# su uno schermo senza nessuno, e Documenti è rimasto bloccato per tutta la macchina fino alle 08:17
# (sessioni, hook, Volta). Negato dalla sandbox, lo stesso accesso fallisce subito e nessun dialogo si apre.
# VOLTA_SYNC_SENZA_SANDBOX=1 la toglie, per una prova a mano.
if [[ -z ${VOLTA_SYNC_COPIA:-} ]]; then
  export VOLTA_SYNC_QUI=${VOLTA_SYNC_QUI:-$(cd "$(dirname "$0")" && pwd)}   # firmato.py sta accanto allo script vero
  copia=$(mktemp "${TMPDIR:-/tmp}/volta-sync.XXXXXX")
  cp "$0" "$copia"
  if [[ $(uname -s) == Darwin && -x /usr/bin/sandbox-exec && -z ${VOLTA_SYNC_SENZA_SANDBOX:-} ]]; then
    profilo="(version 1)(allow default)(deny file-read* file-write*"
    # la sandbox confronta i percorsi reali: $HOME risolto (cd e pwd -P, senza entrare nelle cartelle protette)
    for casa in "$HOME" "$(cd "$HOME" && pwd -P)"; do
      for cartella in Documents Desktop Downloads; do profilo+=" (subpath \"$casa/$cartella\")"; done
    done
    VOLTA_SYNC_COPIA=$copia exec /usr/bin/sandbox-exec -p "$profilo)" /bin/bash "$copia" "$@"
  fi
  VOLTA_SYNC_COPIA=$copia exec /bin/bash "$copia" "$@"
fi
trap 'rm -f "$VOLTA_SYNC_COPIA"' EXIT

repo=${VOLTA_REPO:-$HOME/src/volta-celeste}
canale=${VOLTA_CANALE:-$HOME/volta-canale}
casa_app=${HERDR_APP_HOME:-${XDG_CONFIG_HOME:-$HOME/.config}/herdr-app}
url=${VOLTA_RELEASES_URL:-$(python3 -c 'import json,sys
try: v = json.load(open(sys.argv[1])).get("app_canale")
except Exception: v = None
print(v.strip().rstrip("/") if isinstance(v, str) else "")' "$casa_app/arturo.json")}
url=${url%/}
mods=${VOLTA_MODS:-$repo/arturo/mods}
zig_dir=$(ls -d "$HOME"/opt/zig-aarch64-macos-0.16.* 2>/dev/null | tail -1 || true)
export PATH="/opt/homebrew/opt/rustup/bin:$HOME/.cargo/bin:${zig_dir:+$zig_dir:}/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export ZIG=${ZIG:-${zig_dir:+$zig_dir/zig}}

modo=sync
case "${1:-}" in
  --forza) modo=forza ;;
  --solo-build) modo=build ;;
  "") ;;
  *) echo "uso: volta-sync.sh [--forza|--solo-build]" >&2; exit 1 ;;
esac
if [[ $modo != build ]]; then export VOLTA_FIRMA=${VOLTA_FIRMA:-locale}; fi

say() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M')" "$*"; }
fine() { say "VOLTA SYNC $1"; exit "${2:-0}"; }
trap 'say "VOLTA SYNC ERRORE: riga $LINENO ($BASH_COMMAND)"' ERR
avvisa() {
  local comando=${VOLTA_AVVISO:-$HOME/.config/volta/avviso}
  if [[ -x $comando ]]; then "$comando" "$1" >/dev/null 2>&1 || say "avviso non partito: $comando ha dato errore"
  else say "avviso: $1"; fi
}

if [[ $modo != build && -z $url ]]; then
  fine "ERRORE: manca l'indirizzo del canale: VOLTA_RELEASES_URL, oppure app_canale in $casa_app/arturo.json" 1
fi

cd "$repo"
[[ -z $(git status --porcelain --untracked-files=no) ]] || fine "ERRORE: $repo ha modifiche non committate" 1
# --prune: un ramo risolto cancellato su GitHub non resta fra i candidati (19/11/2026)
git fetch -q --prune origin
# Upstream per ultimo e con --force: un tag v* spinto su origin non prende il posto di quello di Herdr (#7404).
git fetch -q upstream --tags --force
# Dopo il fetch di upstream, che con --force potrebbe coprire un tag volta-mod: firmato.py li rilegge da origin.
firmato() { python3 "$VOLTA_SYNC_QUI/firmato.py" "$repo" "$@" 2>&1; }
firmata=$(firmato --porta) || fine "ERRORE: nessuna versione firmata da costruire: $firmata" 1
tag_firmato=${firmata%% *}

# Le versioni di Herdr sono i tag che ha Herdr, letti da upstream (#7404): un v9.9.9 spinto su origin finirebbe fra i
# tag di qui, e lo script ci porterebbe sopra volta e lo firmerebbe. Solo tre numeri: v0.1.21.2102 è di Volta (#7232).
tag_herdr=$(git ls-remote --tags --refs upstream 'v*' | sed 's|.*refs/tags/||' | { grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' || true; } | sort -Vr)
[[ -n $tag_herdr ]] || fine "ERRORE: upstream non ha tag di versione" 1
nuovo=${tag_herdr%%$'\n'*}
base=""
for t in $tag_herdr; do
  if git merge-base --is-ancestor "refs/tags/$t" volta; then base=$t; break; fi
done
[[ -n $base ]] || fine "ERRORE: volta non parte da nessun tag di Herdr" 1
pubblicata=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$canale/app/latest.json" 2>/dev/null || true)
say "volta su $base · versione firmata $tag_firmato · Herdr ultimo $nuovo · canale ${pubblicata:-vuoto}"

# Il programma è cambiato dalla build pubblicata (29/12/2026): prima contava solo un tag nuovo di Herdr, e i cambi di
# Volta a src/ restavano fuori finché qualcuno non lanciava --forza. Mod, script, documenti e CI non entrano nel
# binario; di arturo/ ci entra solo arturo/firme (include_str! di src/update.rs). Senza il commit della build
# pubblicata non c'è confronto, e si resta alla versione di prima.
app_cambiata() {
  local da
  da=$(cat "$canale/app/$pubblicata/commit" 2>/dev/null) || return 1
  git rev-parse -q --verify "$da^{commit}" >/dev/null || return 1
  ! git diff --quiet "$da" volta -- . ':(exclude)arturo' ':(exclude)volta' ':(exclude).claude' ':(exclude).github' ':(exclude)*.md' \
    || ! git diff --quiet "$da" volta -- arturo/firme
}

# il canale dice 0.1.15.<build>: conta il tag, cioè i primi tre numeri
if [[ $base == "$nuovo" && $modo == sync && $(echo "$pubblicata" | cut -d. -f1-3) == "${nuovo#v}" ]]; then
  if app_cambiata; then say "il programma è cambiato dopo $pubblicata: lo ricostruisco da $tag_firmato"
  else fine "ALLINEATA: $nuovo già pubblicata"; fi
fi

# Portare volta su un tag nuovo di Herdr riscrive il ramo su GitHub: coi commit non ancora firmati sopra la versione
# firmata, il push li butterebbe. Si aspetta la firma, e la versione pubblicata resta quella di prima.
if [[ $modo != build && $base != "$nuovo" && $(git rev-parse volta) != "$(git rev-parse origin/volta)" ]]; then
  segno="$canale/.attesa-firma-$nuovo"
  if [[ ! -e $segno ]]; then
    mkdir -p "$canale" && touch "$segno"
    avvisa "Firmare Volta con volta/dirama.py: Herdr $nuovo aspetta, su origin/volta ci sono commit dopo $tag_firmato"
  fi
  fine "IN ATTESA: Herdr $nuovo aspetta la firma dei commit dopo $tag_firmato (volta/dirama.py); resta pubblicata ${pubblicata:-nessuna}"
fi

# I file di Volta (arturo/, volta/) non esistono in Herdr: dopo il rebase o la riapplicazione devono
# essere uguali a quelli di volta. Se differiscono, il passaggio ha perso o cambiato qualcosa.
file_di_volta_uguali() {
  git diff --quiet volta volta-nuova -- arturo volta && return 0
  local quali
  quali=$(git diff --name-only volta volta-nuova -- arturo volta | head -3 | tr '\n' ' ')
  git checkout -q volta
  git branch -D volta-nuova >/dev/null
  fine "ERRORE: dopo $1 i file di Volta (arturo/, volta/) differiscono da volta: $quali; resta pubblicata ${pubblicata:-nessuna}" 1
}

prima=$(git rev-parse volta)
git checkout -q -B volta-nuova volta
# Un ramo volta-<tag>-da-<commit> vale solo se <commit> sta nella storia di volta e il ramo parte dal tag.
# Con più rami validi vince quello con meno commit di volta da riapplicare, cioè il più vicino alla punta.
risolto=""
if [[ $base != "$nuovo" ]]; then
  meno=""
  for ramo in $(git for-each-ref --format='%(refname:short)' "refs/remotes/origin/volta-$nuovo-da-*"); do
    da=${ramo##*-da-}
    if ! motivo=$(firmato --commit "$ramo"); then
      say "ramo $ramo ignorato: $motivo"
    elif git merge-base --is-ancestor "$da" volta 2>/dev/null && git merge-base --is-ancestor "$nuovo" "$ramo"; then
      quanti=$(git rev-list --count "$da..volta")
      if [[ -z $meno ]] || (( quanti < meno )); then risolto=$ramo; meno=$quanti; fi
    else
      say "ramo $ramo ignorato: non parte da $nuovo o da un commit di volta"
    fi
  done
fi
if [[ -n $risolto ]]; then
  da=${risolto##*-da-}
  say "uso il ramo risolto $risolto, più $(git rev-list --count "$da..volta") commit di volta arrivati dopo"
  # Niente rebase: un rebase linearizza, butta i merge e riapplica i commit di un ramo laterale nato
  # prima di <da> sul contenuto di <da>, e va in conflitto anche con file identici (18/11/2026, merge
  # cedef4c, aa07e7d su volta_sonda.py). Si prendono solo i commit che discendono da <da>; di un merge
  # si prende il diff verso il genitore che discende da <da>, che porta dentro il ramo laterale con la
  # sua risoluzione già fatta.
  git checkout -q -B volta-nuova "$risolto"
  riapplicati=0
  for c in $(git rev-list --reverse --topo-order --ancestry-path "$da..volta"); do
    genitori=($(git rev-list --parents -n 1 "$c")); genitori=("${genitori[@]:1}")
    opz=()
    if (( ${#genitori[@]} > 1 )); then
      for i in "${!genitori[@]}"; do
        if git merge-base --is-ancestor "$da" "${genitori[$i]}"; then opz=(-m $((i + 1))); break; fi
      done
    fi
    if ! git -c core.editor=true cherry-pick --empty=drop ${opz[@]+"${opz[@]}"} "$c" >/dev/null; then
      git cherry-pick --abort || true
      git checkout -q volta
      git branch -D volta-nuova >/dev/null
      segno="$canale/.conflitto-risolto-$da"
      if [[ ! -e $segno ]]; then
        mkdir -p "$canale" && touch "$segno"
        avvisa "Rifare il ramo risolto di Volta su $nuovo: il commit ${c:0:7} non si applica (poi ramo volta-$nuovo-da-<commit>)"
      fi
      fine "CONFLITTO: il commit ${c:0:7} di volta non si applica su $risolto; resta pubblicata ${pubblicata:-nessuna}" 2
    fi
    riapplicati=$((riapplicati + 1))
  done
  file_di_volta_uguali "la riapplicazione su $risolto"
  say "riapplicati $riapplicati commit su $risolto"
elif [[ $base != "$nuovo" ]]; then
  if ! git rebase -q --onto "$nuovo" "$base" volta-nuova; then
    git rebase --abort || true
    git checkout -q volta
    git branch -D volta-nuova >/dev/null
    segno="$canale/.conflitto-$nuovo"
    if [[ ! -e $segno ]]; then
      mkdir -p "$canale" && touch "$segno"
      avvisa "Risolvere il conflitto delle patch di Volta sul tag $nuovo di Herdr (poi ramo volta-$nuovo-da-<commit>)"
    fi
    fine "CONFLITTO: le patch non si applicano su $nuovo; resta pubblicata ${pubblicata:-nessuna}" 2
  fi
  # Il rebase linearizza e butta i merge: una riga scritta dentro un merge sparisce senza conflitto
  # (19/11/2026, #6112). Lo stesso controllo della riapplicazione lo trova.
  file_di_volta_uguali "il rebase su $nuovo"
fi
git submodule update -q --init --depth 1

# L'Apache 2.0 vuole che ogni file cambiato lo dica: NOTICE elenca i file Rust di Volta diversi dal tag di
# Herdr (#6423, 23/11/2026). Un file Rust nuovo o toccato che non c'è nell'elenco, o un file nell'elenco
# che ora è uguale a Herdr, ferma la pubblicazione. Sul tag nuovo l'elenco si rifà così:
#   git diff --name-only <tag> HEAD -- '*.rs' | sed 's/^/  - /'
elenco_notice=$({ sed -n 's/^  - \(.*\.rs\)$/\1/p' NOTICE 2>/dev/null || true; } | sort)
elenco_vero=$(git diff --name-only "$nuovo" HEAD -- '*.rs' | sort)
if [[ $elenco_notice != "$elenco_vero" ]]; then
  differenze=$({ diff <(printf '%s\n' "$elenco_notice") <(printf '%s\n' "$elenco_vero") || true; } | sed -n 's/^< \(.*\)/in più nel NOTICE: \1/p; s/^> \(.*\)/manca nel NOTICE: \1/p' | head -5 | tr '\n' ';')
  git checkout -q volta
  git branch -D volta-nuova >/dev/null
  fine "ERRORE: NOTICE non elenca i file Rust cambiati rispetto a $nuovo ($differenze); resta pubblicata ${pubblicata:-nessuna}" 1
fi

versione=$(sed -n 's/^version = "\(.*\)"/\1/p' Cargo.toml | head -1)
[[ v$versione == "$nuovo" ]] || fine "ERRORE: Cargo.toml dice $versione, il tag è un altro" 1
# La versione dell'app è quella del tag più il numero di build di Volta (#5631, 14/11/2026): 0.1.15.<n>,
# con n i commit del ramo. build.rs la scrive nel binario da VOLTA_BUILD; senza, due build dello
# stesso tag avevano la stessa versione e le app installate non scaricavano la seconda.
# Più 1000 dal 1/12/2026: il repo pubblico nuovo ha meno commit della storia vecchia (0.1.18.924
# installata, 521 commit dopo l'aggancio a v0.1.18), e una build più bassa non arriverebbe a nessuno.
build=$(( $(git rev-list --count HEAD) + ${VOLTA_BUILD_BASE:-1000} ))
export VOLTA_BUILD=$build
app="$versione.$build"

say "build di $app (Herdr $versione)"
# Senza VOLTA_RELEASES_URL: src/update.rs lo legge con option_env! e lo scriverebbe nel binario pubblico (F8).
env -u VOLTA_RELEASES_URL scripts/package
pacco=dist/herdr-app-macos-aarch64.tar.gz
bin=target/release/herdr-app
[[ $($bin --version) == "herdr-app $app" ]] || fine "ERRORE: il binario non dice herdr-app $app" 1

# I mod di Arturo devono caricarsi con la versione nuova. Dall'11/11 la loro fonte è la cartella
# arturo/mods di questo repository (prima un clone sparso del repository di Arturo, ramo herdr).
compgen -G "$mods/*/main.js" >/dev/null || fine "ERRORE: nessun mod in $mods" 1
for mod in "$mods"/*/; do
  $bin check "$mod" >/dev/null || fine "ERRORE: il mod $(basename "$mod") non si carica con $versione" 1
done

# I test Rust delle parti di Volta (13/12/2026): un rebase senza conflitti può cambiare un comportamento, e un'ora
# dopo la build arriva ai tester. In --release e con gli stessi RUSTFLAGS di scripts/package riusano le dipendenze
# appena compilate; in debug ne prenderebbero oltre 4 GB. Senza VOLTA_RELEASES_URL, che l'app legge anche da viva.
prove_rust() {
  local flags="${RUSTFLAGS:+$RUSTFLAGS }--remap-path-prefix=$HOME=~"
  env -u VOLTA_RELEASES_URL RUSTFLAGS="$flags" "${VOLTA_CARGO:-cargo}" test --release --locked -p herdr-app --bins \
    -- update:: prova:: volta_eventi:: volta_marchio:: volta_microfono:: || return 1
  env -u VOLTA_RELEASES_URL RUSTFLAGS="$flags" "${VOLTA_CARGO:-cargo}" test --release --locked -p herdr-shell --lib \
    -- quickjs:: materialize::element_registry
}
segno="$canale/.test-rossi-$nuovo"
say "test Rust di Volta su $app"
if ! prove_rust; then
  git checkout -q volta
  git branch -D volta-nuova >/dev/null
  if [[ $modo != build && ! -e $segno ]]; then
    mkdir -p "$canale" && touch "$segno"
    avvisa "Guardare i test Rust di Volta, rossi sul tag $nuovo di Herdr: la versione nuova non è uscita"
  fi
  fine "ERRORE: test Rust rossi su $app; resta pubblicata ${pubblicata:-nessuna}" 1
fi
rm -f "$segno"

if [[ $modo == build ]]; then
  git checkout -q volta
  fine "OK: build $app pronta in $repo/$pacco (non pubblicata)"
fi

# Il ramo nuovo diventa volta, su GitHub solo se nessuno l'ha spostato nel frattempo.
# Prima il push, poi volta qui (19/11/2026): un push rifiutato (rete, o volta spostato da un'altra macchina)
# lasciava volta già riscritto qui, e da lì ogni corsa finiva in "volta locale e origin/volta divergono".
# Senza un tag nuovo di Herdr il ramo è la versione firmata com'è: niente push, anche se origin/volta è più avanti.
# Col tag nuovo il ramo e la sua firma partono insieme (--atomic): mai un ramo riscritto senza il suo tag.
if [[ $(git rev-parse volta-nuova) != "$prima" ]]; then
  if ! nuova_firma=$(firmato --firma volta-nuova); then
    git checkout -q volta
    git branch -D volta-nuova >/dev/null
    fine "ERRORE: non riesco a firmare $app: $nuova_firma; resta pubblicata ${pubblicata:-nessuna}" 1
  fi
  if ! git push -q --atomic --force-with-lease="volta:$prima" origin volta-nuova:volta "refs/tags/$nuova_firma"; then
    git checkout -q volta
    git branch -D volta-nuova >/dev/null
    git tag -d "$nuova_firma" >/dev/null
    fine "ERRORE: push di volta rifiutato; volta resta com'era e resta pubblicata ${pubblicata:-nessuna}" 1
  fi
  rm -f "$canale/.attesa-firma-$nuovo"
fi
git checkout -q volta
git reset -q --hard volta-nuova
git branch -D volta-nuova >/dev/null

cartella="$canale/app/$app"
mkdir -p "$cartella"
cp "$pacco" "$cartella/herdr-app-macos-aarch64.tar.gz.tmp"
mv "$cartella/herdr-app-macos-aarch64.tar.gz.tmp" "$cartella/herdr-app-macos-aarch64.tar.gz"
awk -v v="$versione" '/^## \[/ { dentro = index($0, "## [" v "]") == 1 } dentro' CHANGELOG.md > "$cartella/changelog.md"
git rev-parse HEAD > "$cartella/commit"
python3 - "$cartella" "$app" "$url" <<'PY'
import hashlib, json, os, sys
cartella, versione, url = sys.argv[1:]
pacco = os.path.join(cartella, "herdr-app-macos-aarch64.tar.gz")
sha = hashlib.sha256(open(pacco, "rb").read()).hexdigest()
manifest = {"version": versione, "targets": {"macos-aarch64": {
    "url": f"{url}/app/{versione}/herdr-app-macos-aarch64.tar.gz", "sha256": sha}}}
testo = json.dumps(manifest, indent=2) + "\n"
open(os.path.join(cartella, "manifest.json"), "w").write(testo)
# latest.json per ultimo e in modo atomico: chi lo legge trova sempre un pacchetto completo.
tmp = os.path.join(cartella, "..", "latest.json.tmp")
open(tmp, "w").write(testo)
os.replace(tmp, os.path.join(cartella, "..", "latest.json"))
PY
fine "OK: Volta $app pubblicata in $url/app/latest.json"
