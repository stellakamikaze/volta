#!/bin/bash
# Banco di volta-sync.sh su repo finti: niente rete, niente build vera (scripts/package e il
# binario sono finti, dentro l'upstream finto).
#
#   test-volta-sync.sh             VS01-VS04 sullo script vero
#   test-volta-sync.sh --avvelena  gli stessi casi su una copia senza "git rebase --abort":
#                                  VS01 deve uscire rosso con "VS01 ROSSO"
#
# VS01 conflitto: exit 2, ramo volta fermo, canale intatto, niente rebase a metà
# VS02 tag nuovo senza conflitto: exit 0, volta su v0.2.0 su GitHub finto, latest.json col sha giusto
# VS03 seconda corsa: ALLINEATA, exit 0
# VS04 --solo-build: exit 0, niente push né pubblicazione
# VS06 ramo volta-v0.3.0-da-<commit> con un commit che non sta in volta: ignorato, CONFLITTO
# VS05 ramo risolto valido: volta diventa il ramo risolto più i commit arrivati dopo, pubblicata 0.3.0
set -uo pipefail

qui=$(cd "$(dirname "$0")" && pwd)
script="$qui/volta-sync.sh"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
if [[ ${1:-} == --avvelena ]]; then
  grep -v 'git rebase --abort' "$script" > "${VELENO_DIR:-$t}/veleno-volta-sync.sh"
  script="${VELENO_DIR:-$t}/veleno-volta-sync.sh"
fi

rossi=0
CASI=(VS01 VS02 VS03 VS04 VS05 VS06)
ok() { echo "$1 VERDE"; }
ko() { echo "$1 ROSSO: $2"; rossi=$((rossi + 1)); }
g() { git -c user.name=banco -c user.email=banco@example.invalid "$@"; }

# Upstream finto: v0.1.0, poi v0.2.0 (tocca un file diverso dalla patch), poi v0.3.0 (tocca lo stesso).
mkdir -p "$t/up/scripts" && cd "$t/up" && git init -q -b master
printf '[package]\nversion = "0.1.0"\n' > Cargo.toml
printf '## [0.1.0]\nprima\n' > CHANGELOG.md
echo "nome = Herdr" > nome.txt
cat > scripts/package <<'EOF'
#!/bin/bash
set -e
v=$(sed -n 's/^version = "\(.*\)"/\1/p' Cargo.toml)
# come build.rs: con VOLTA_BUILD la versione dell'app ha il quarto numero (#5631)
[ -n "$VOLTA_BUILD" ] && v="$v.$VOLTA_BUILD"
mkdir -p dist target/release
printf '#!/bin/bash\n[ "$1" = --version ] && echo "herdr-app %s"; exit 0\n' "$v" > target/release/herdr-app
chmod +x target/release/herdr-app
tar -czf dist/herdr-app-macos-aarch64.tar.gz Cargo.toml
EOF
chmod +x scripts/package
printf 'dist/\ntarget/\n' > .gitignore
g add -A && g commit -qm "0.1.0" && g tag v0.1.0
g checkout -q -b due
sed -i '' 's/0.1.0/0.2.0/' Cargo.toml && printf '## [0.2.0]\nseconda\n' >> CHANGELOG.md
g commit -qam "0.2.0" && g tag v0.2.0
g checkout -q -b tre v0.1.0
sed -i '' 's/0.1.0/0.3.0/' Cargo.toml && echo "nome = Herdr 3" > nome.txt
g commit -qam "0.3.0" && g tag v0.3.0
g checkout -q master

# La fork: v0.1.0 più una patch su nome.txt, pubblicata su un origin finto.
git clone -q --bare "$t/up" "$t/origin.git"
git -C "$t/origin.git" tag -d v0.2.0 v0.3.0 >/dev/null
git clone -q "$t/origin.git" "$t/fork" && cd "$t/fork"
g checkout -q -b volta v0.1.0
echo "nome = Volta Celeste" > nome.txt && g commit -qam "volta: nome"
g push -q origin volta
g remote add upstream "$t/up"
g tag -d v0.2.0 v0.3.0 >/dev/null

# I mod finti: un repo con il ramo herdr.
mkdir -p "$t/mods/arturo"
echo '{}' > "$t/mods/arturo/mod.json" && echo 'export default class {}' > "$t/mods/arturo/main.js"

export HOME="$t/casa" VOLTA_REPO="$t/fork" VOLTA_CANALE="$t/canale" VOLTA_MODS="$t/mods"
export VOLTA_RELEASES_URL="https://canale.invalid/volta" VOLTA_FIRMA=adhoc TMPDIR="$t/tmp"
mkdir -p "$HOME" "$TMPDIR"
corri() { bash "$script" "$@" > "$t/out" 2>&1; echo $? > "$t/rc"; }

# VS01: solo v0.3.0 è nuovo e va in conflitto.
git -C "$t/up" tag -d v0.2.0 >/dev/null
prima=$(git -C "$t/fork" rev-parse volta)
corri
rc=$(cat "$t/rc")
if [[ $rc != 2 ]]; then ko VS01 "exit $rc, atteso 2: $(tail -1 "$t/out")"
elif [[ -d $t/fork/.git/rebase-merge || -d $t/fork/.git/rebase-apply ]]; then ko VS01 "rebase lasciato a metà"
elif [[ $(git -C "$t/fork" rev-parse volta) != "$prima" ]]; then ko VS01 "ramo volta spostato"
elif [[ -e $t/canale/app/latest.json ]]; then ko VS01 "canale scritto su un conflitto"
elif ! grep -q "VOLTA SYNC CONFLITTO" "$t/out"; then ko VS01 "manca la riga CONFLITTO"
else ok VS01; fi

# VS02: tolto v0.3.0, arriva v0.2.0 senza conflitto.
git -C "$t/up" tag -d v0.3.0 >/dev/null; git -C "$t/fork" tag -d v0.3.0 >/dev/null 2>&1
git -C "$t/up" tag v0.2.0 due
git -C "$t/fork" checkout -q volta 2>/dev/null; git -C "$t/fork" rebase --abort >/dev/null 2>&1
corri
rc=$(cat "$t/rc")
latest="$t/canale/app/latest.json"
# la versione dell'app è il tag più il numero di build di Volta, i commit del ramo (#5631)
app="0.2.0.$(git -C "$t/origin.git" rev-list --count volta 2>/dev/null)"
if [[ $rc != 0 ]]; then ko VS02 "exit $rc: $(tail -1 "$t/out")"
elif [[ $(git -C "$t/origin.git" rev-parse volta~1) != "$(git -C "$t/up" rev-parse v0.2.0)" ]]; then ko VS02 "origin/volta non è v0.2.0 più la patch"
elif [[ $(git -C "$t/origin.git" show volta:nome.txt) != "nome = Volta Celeste" ]]; then ko VS02 "patch persa nel rebase"
elif ! python3 - "$latest" "$t/canale/app/$app/herdr-app-macos-aarch64.tar.gz" "$app" <<'PY'
import hashlib, json, sys
m = json.load(open(sys.argv[1]))
e = m["targets"]["macos-aarch64"]
app = sys.argv[3]
assert app.startswith("0.2.0.") and app.split(".")[3].isdigit(), app
assert m["version"] == app, m
assert e["sha256"] == hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest()
assert e["url"] == f"https://canale.invalid/volta/app/{app}/herdr-app-macos-aarch64.tar.gz", e
PY
then ko VS02 "latest.json sbagliato (versione dell'app senza il numero di build?)"
elif ! grep -q "seconda" "$t/canale/app/$app/changelog.md"; then ko VS02 "changelog senza la sezione 0.2.0"
else ok VS02; fi

# VS03: niente di nuovo.
corri
if [[ $(cat "$t/rc") == 0 ]] && grep -q "VOLTA SYNC ALLINEATA" "$t/out"; then ok VS03
else ko VS03 "exit $(cat "$t/rc"): $(tail -1 "$t/out")"; fi

# VS04: --solo-build non pubblica e non spinge.
rm -rf "$t/canale"
prima=$(git -C "$t/origin.git" rev-parse volta)
corri --solo-build
if [[ $(cat "$t/rc") != 0 ]]; then ko VS04 "exit $(cat "$t/rc"): $(tail -1 "$t/out")"
elif [[ -e $t/canale/app/latest.json ]]; then ko VS04 "ha pubblicato"
elif [[ $(git -C "$t/origin.git" rev-parse volta) != "$prima" ]]; then ko VS04 "ha spinto"
else ok VS04; fi

# VS06 e VS05: v0.3.0 torna e va in conflitto con la patch; il conflitto si risolve a mano in un clone.
git -C "$t/up" tag v0.3.0 tre
da=$(git -C "$t/origin.git" rev-parse volta)
git clone -q "$t/origin.git" "$t/mano" && cd "$t/mano"
g fetch -q "$t/up" --tags
g checkout -q -b risolto v0.3.0
echo "nome = Volta Celeste" > nome.txt && g commit -qam "volta: nome"
estraneo=$(git -C "$t/up" rev-parse tre)
g push -q origin "risolto:refs/heads/volta-v0.3.0-da-$estraneo"
corri
if [[ $(cat "$t/rc") != 2 ]]; then ko VS06 "exit $(cat "$t/rc"), atteso 2: $(tail -1 "$t/out")"
elif ! grep -q "ramo origin/volta-v0.3.0-da-$estraneo ignorato" "$t/out"; then ko VS06 "manca la riga del ramo ignorato"
elif [[ $(git -C "$t/origin.git" rev-parse volta) != "$da" ]]; then ko VS06 "ramo volta spostato"
else ok VS06; fi

# un commit arrivato su volta dopo la risoluzione, poi il ramo risolto valido
g checkout -q -b dopo origin/volta
echo "arrivato dopo" > dopo.txt && g add dopo.txt && g commit -qm "volta: dopo"
g push -q origin dopo:volta
g push -q origin "risolto:refs/heads/volta-v0.3.0-da-$da"
cd "$t"
corri
rc=$(cat "$t/rc")
app="0.3.0.$(git -C "$t/origin.git" rev-list --count volta 2>/dev/null)"
if [[ $rc != 0 ]]; then ko VS05 "exit $rc: $(tail -1 "$t/out")"
elif [[ $(git -C "$t/origin.git" rev-parse volta~1) != "$(git -C "$t/mano" rev-parse risolto)" ]]; then ko VS05 "origin/volta non è il ramo risolto più il commit arrivato dopo"
elif [[ $(git -C "$t/origin.git" show volta:dopo.txt 2>/dev/null) != "arrivato dopo" ]]; then ko VS05 "commit arrivato dopo perso"
elif ! grep -q '"version": "'"$app"'"' "$t/canale/app/latest.json" 2>/dev/null; then ko VS05 "latest.json non dice $app"
elif [[ -n $(ls "$TMPDIR") ]]; then ko VS05 "copia dello script rimasta in TMPDIR: $(ls "$TMPDIR")"
else ok VS05; fi

echo "BANCO VOLTA-SYNC: $(( ${#CASI[@]} - rossi ))/${#CASI[@]} verdi"
[[ $rossi == 0 ]]
