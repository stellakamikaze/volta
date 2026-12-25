#!/bin/bash
# Build e test di una modifica a src/ nel clone di build ~/src/volta-celeste (target caldo, fuori da Documenti),
# senza toccare il ramo che la build notturna usa: `entra` apre un ramo di prova, `esci` rimette tutto com'era.
# Mai `cargo` dentro ~/Documents: macOS apre il dialogo dei permessi e blocca Documenti per tutta la macchina.
# Ogni comando cargo gira dentro sandbox-exec con Documenti, Scrivania e Download negati, come volta-sync.sh, e con i
# RUSTFLAGS di scripts/package: così riusa le dipendenze della build della notte. `test` e `build` vogliono --release:
# in debug target cresce di 10 GB, e il 25/12/2026 ha riempito il disco (#7833). Sotto VOLTA_DISCO_MIN GB liberi (9)
# non si compila. `esci` toglie i programmi di test compilati, circa 400 MB. Banco: PV09 di test-volta-prova.py.
set -euo pipefail
R=${VOLTA_REPO:-$HOME/src/volta-celeste}
RAMO=prova-dalvero
SEGNO=$HOME/.cache/prova-dal-vero-build/ref-di-prima
zig_dir=$(ls -d "$HOME"/opt/zig-aarch64-macos-0.16.* 2>/dev/null | tail -1 || true)
export PATH="/opt/homebrew/opt/rustup/bin:$HOME/.cargo/bin:${zig_dir:+$zig_dir:}/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export ZIG=${ZIG:-${zig_dir:+$zig_dir/zig}}

spazio() {  # si ferma se sul disco del clone restano meno di VOLTA_DISCO_MIN GB
  local minimo=${VOLTA_DISCO_MIN:-9} liberi
  liberi=$(df -Pk "$R" | awk 'NR == 2 { print int($4 / 1048576) }')
  [[ $liberi -ge $minimo ]] || { echo "restano $liberi GB liberi, ne servono $minimo per compilare: libera spazio e rilancia"; exit 1; }
}

chiuso() {
  local profilo="(version 1)(allow default)(deny file-read* file-write*"
  for casa in "$HOME" "$(cd "$HOME" && pwd -P)"; do
    for c in Documents Desktop Downloads; do profilo+=" (subpath \"$casa/$c\")"; done
  done
  (cd "$R" && /usr/bin/sandbox-exec -p "$profilo)" "$@")
}

case "${1:-}" in
  stato)
    git -C "$R" status -sb | head -5
    git -C "$R" log --oneline -3
    git -C "$R" branch --show-current
    cat "$SEGNO" 2>/dev/null || echo "nessun ref salvato"
    ;;
  entra)  # entra <commit>...: ramo di prova dalla punta attuale, con i commit dati sopra
    shift
    [[ -z $(git -C "$R" status --porcelain) ]] || { echo "tree sporco: mi fermo"; exit 1; }
    mkdir -p "$(dirname "$SEGNO")"
    [[ -f $SEGNO ]] || { git -C "$R" symbolic-ref -q --short HEAD || git -C "$R" rev-parse HEAD; } > "$SEGNO"
    git -C "$R" fetch -q origin
    git -C "$R" checkout -q -B "$RAMO" origin/volta
    for c in "$@"; do git -C "$R" cherry-pick -x "$c" >/dev/null || { git -C "$R" status -sb | head; exit 1; }; done
    git -C "$R" log --oneline -4
    ;;
  esci)   # torna al ref di prima, tree pulito
    [[ -f $SEGNO ]] || { echo "nessun ref salvato"; exit 0; }
    # I programmi di test: gli eseguibili senza estensione in deps, tranne l'app della build. cargo li rifà quando servono.
    for f in "$R"/target/release/deps/*; do
      if [[ -f $f && -x $f && ${f##*/} != *.* ]] && ! cmp -s "$f" "$R/target/release/herdr-app"; then rm -f "$f"; fi
    done
    git -C "$R" checkout -q -f "$(cat "$SEGNO")"
    git -C "$R" branch -q -D "$RAMO" 2>/dev/null || true
    rm -f "$SEGNO"
    git -C "$R" status -sb | head -3
    ;;
  copia)  # copia <worktree> <file>...: porta nel clone i file in lavorazione (il clone resta sul ramo di prova)
    shift; W=$1; shift
    [[ $(git -C "$R" branch --show-current) == "$RAMO" ]] || { echo "il clone non è sul ramo di prova"; exit 1; }
    for f in "$@"; do mkdir -p "$R/$(dirname "$f")"; cp "$W/$f" "$R/$f"; done
    git -C "$R" add -- "$@"   # un file nuovo entra nell'indice: senza, esci lo lascia nel clone della notte
    git -C "$R" status --short | head
    ;;
  cargo)  # cargo <argomenti>
    shift
    case "${1:-}" in
      test|build) [[ " $* " == *" --release "* ]] || { echo "cargo $1 vuole --release: in debug target cresce di 10 GB"; exit 1; } ;;
    esac
    spazio
    export RUSTFLAGS="${RUSTFLAGS:+$RUSTFLAGS }--remap-path-prefix=$HOME=~"
    chiuso "${VOLTA_CARGO:-cargo}" "$@"   # VOLTA_CARGO: il cargo finto del banco
    ;;
  *) echo "uso: prova-build.sh stato|entra <commit>...|esci|cargo <argomenti>"; exit 2 ;;
esac
