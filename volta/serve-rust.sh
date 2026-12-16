#!/bin/bash
# serve-rust.sh BASE TESTA: scrive "rust=false" se fra i due commit cambiano solo file che l'app Rust non legge
# (il mod, i suoi banchi, i documenti di Volta), altrimenti "rust=true". Lo usa il job cosa-cambia di ci.yml.
# Nel dubbio dice true: un commit che manca, un confronto vuoto, un file che l'elenco non conosce.
# arturo/firme/ non è nell'elenco perché src/update.rs lo legge. Banco: PB26 di test-volta-pubblica.py.
set -uo pipefail
solo_mod='^(arturo/(mods|layouts|themes)/|arturo/[^/]+$|volta/|\.impeccable/|(VOLTA|DESIGN|PRODUCT|PROGETTO|README|README\.en)\.md$|\.github/workflows/volta\.yml$)'
if file=$(git diff --no-renames --name-only "$1...$2" 2>/dev/null) && [ -n "$file" ] \
  && ! grep -qvE "$solo_mod" <<<"$file"; then
  echo rust=false
else
  echo rust=true
fi
