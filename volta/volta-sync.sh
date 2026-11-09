#!/bin/bash
# Volta Celeste: tiene la fork allineata a Herdr e pubblica la build sul canale.
# Gira sul Mac mini (amaltea), di solito dal LaunchAgent giornaliero (volta-agente.sh).
#
#   volta-sync.sh              se Herdr ha un tag nuovo: rebase del ramo volta, build, controllo
#                              dei mod, push del ramo e pubblicazione nel canale
#   volta-sync.sh --forza      rifà build e pubblicazione anche senza tag nuovo
#   volta-sync.sh --solo-build build e controlli, senza push né pubblicazione (firma ad hoc ammessa)
#
# Esito: l'ultima riga dice VOLTA SYNC OK, ALLINEATA, CONFLITTO o ERRORE. Exit 0 = ok o allineata,
# 2 = conflitto di rebase (la versione pubblicata resta quella di prima), 1 = errore.
# Variabili: VOLTA_REPO, VOLTA_CANALE (cartella servita), VOLTA_RELEASES_URL (indirizzo del canale),
# VOLTA_MODS (clone del ramo herdr di Arturo coi mod), VOLTA_FIRMA (locale|adhoc), ZIG.
set -euo pipefail

repo=${VOLTA_REPO:-$HOME/src/volta-celeste}
canale=${VOLTA_CANALE:-$HOME/volta-canale}
url=${VOLTA_RELEASES_URL:-https://amaltea.tail29c508.ts.net/volta}
mods=${VOLTA_MODS:-$HOME/src/arturo-mods}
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

cd "$repo"
[[ -z $(git status --porcelain --untracked-files=no) ]] || fine "ERRORE: $repo ha modifiche non committate" 1
git fetch -q upstream --tags --force
git fetch -q origin
git checkout -q volta
git merge -q --ff-only origin/volta || fine "ERRORE: volta locale e origin/volta divergono" 1

ultimo_tag() { git tag -l 'v*' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sort -V | tail -1; }
base=$(git describe --tags --abbrev=0 --match 'v[0-9]*' volta)
nuovo=$(ultimo_tag)
pubblicata=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$canale/app/latest.json" 2>/dev/null || true)
say "volta su $base · Herdr ultimo $nuovo · canale ${pubblicata:-vuoto}"

if [[ $base == "$nuovo" && $modo == sync && $pubblicata == "${nuovo#v}" ]]; then
  fine "ALLINEATA: $nuovo già pubblicata"
fi

prima=$(git rev-parse volta)
git checkout -q -B volta-nuova volta
if [[ $base != "$nuovo" ]]; then
  if ! git rebase -q --onto "$nuovo" "$base" volta-nuova; then
    git rebase --abort || true
    git checkout -q volta
    git branch -D volta-nuova >/dev/null
    segno="$canale/.conflitto-$nuovo"
    if [[ ! -e $segno ]]; then
      mkdir -p "$canale" && touch "$segno"
      python3 "$HOME/.claude/pm/tasks/tasks.py" add herdr-arturo med \
        "Risolvere il conflitto delle patch di Volta Celeste sul tag $nuovo di Herdr" >/dev/null 2>&1 \
        || say "task non creato: NocoDB non risponde da qui"
    fi
    fine "CONFLITTO: le patch non si applicano su $nuovo; resta pubblicata ${pubblicata:-nessuna}" 2
  fi
fi
git submodule update -q --init --depth 1

versione=$(sed -n 's/^version = "\(.*\)"/\1/p' Cargo.toml | head -1)
[[ v$versione == "$(git describe --tags --abbrev=0 --match 'v[0-9]*')" ]] || fine "ERRORE: Cargo.toml dice $versione, il tag è un altro" 1

say "build di $versione"
scripts/package
pacco=dist/herdr-app-macos-aarch64.tar.gz
bin=target/release/herdr-app
[[ $($bin --version) == "herdr-app $versione" ]] || fine "ERRORE: il binario non dice herdr-app $versione" 1

# I mod di Arturo (ramo herdr): devono caricarsi con la versione nuova.
# Dal 9/11 i mod stanno in shared/volta-celeste/mods (prima shared/herdr/mods): la cartella del
# clone sparso si rimette a ogni giro, così un clone vecchio segue lo spostamento.
cartella_mod=shared/volta-celeste/mods
if [[ -d $mods/.git ]]; then
  git -C "$mods" fetch -q origin herdr && git -C "$mods" reset -q --hard origin/herdr
else
  git clone -q --depth 1 --branch herdr --filter=blob:none --sparse git@github.com:stellakamikaze/arturo.git "$mods"
fi
git -C "$mods" sparse-checkout set "$cartella_mod"
compgen -G "$mods/$cartella_mod/*/main.js" >/dev/null || fine "ERRORE: nessun mod in $mods/$cartella_mod" 1
for mod in "$mods/$cartella_mod"/*/; do
  $bin check "$mod" >/dev/null || fine "ERRORE: il mod $(basename "$mod") non si carica con $versione" 1
done

if [[ $modo == build ]]; then
  git checkout -q volta
  fine "OK: build $versione pronta in $repo/$pacco (non pubblicata)"
fi

# Il ramo nuovo diventa volta, su GitHub solo se nessuno l'ha spostato nel frattempo.
git checkout -q volta
git reset -q --hard volta-nuova
git branch -D volta-nuova >/dev/null
git push -q --force-with-lease="volta:$prima" origin volta

cartella="$canale/app/$versione"
mkdir -p "$cartella"
cp "$pacco" "$cartella/herdr-app-macos-aarch64.tar.gz.tmp"
mv "$cartella/herdr-app-macos-aarch64.tar.gz.tmp" "$cartella/herdr-app-macos-aarch64.tar.gz"
awk -v v="$versione" '/^## \[/ { dentro = index($0, "## [" v "]") == 1 } dentro' CHANGELOG.md > "$cartella/changelog.md"
git rev-parse HEAD > "$cartella/commit"
python3 - "$cartella" "$versione" "$url" <<'PY'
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
fine "OK: Volta Celeste $versione pubblicata in $url/app/latest.json"
