#!/bin/bash
# Banco di volta-sync.sh su repo finti: niente rete, niente build vera (scripts/package e il
# binario sono finti, dentro l'upstream finto).
#
#   test-volta-sync.sh             VS01-VS04 sullo script vero
#   test-volta-sync.sh --avvelena  VS01 su una copia senza "git rebase --abort", gli altri casi sullo
#                                  script sano (la copia avvelenata farebbe cadere anche VS06, VS05, VS11
#                                  e VS16, che passano dallo stesso abort):
#                                  esce 0 solo se cade VS01 e nessun altro caso ("VELENO ATTACCA");
#                                  esce 1 con "VELENO NON ATTACCA" se la copia è uguale allo script
#                                  o se i rossi sono altri
#
# VS01 conflitto: exit 2, ramo volta fermo, canale intatto, niente rebase a metà
# VS02 tag nuovo senza conflitto: exit 0, volta su v0.2.0 su GitHub finto, latest.json col sha giusto
# VS03 seconda corsa: ALLINEATA, exit 0
# VS04 --solo-build: exit 0, niente push né pubblicazione
# VS06 ramo volta-v0.3.0-da-<commit> con un commit che non sta in volta: ignorato, CONFLITTO
# VS05 ramo risolto valido: volta diventa il ramo risolto più i commit arrivati dopo, pubblicata 0.3.0
# VS07 dopo <da> un merge di un ramo laterale nato prima di <da>: la risoluzione del merge arriva, 0.4.0
# VS08 due rami risolti validi: vince quello dalla punta di volta, pubblicata 0.5.0
# VS09 la build gira con Documenti negato dalla sandbox: nessun dialogo dei permessi di notte
# VS10 push rifiutato: volta qui resta com'era, niente pubblicazione; la corsa dopo pubblica
# VS11 un ramo risolto cancellato su GitHub non si sceglie più (fetch --prune)
# VS12 il rebase butta un merge con una riga sua in volta/: ERRORE, volta e canale fermi
# VS13 volta-agente.sh (launchctl finto) scrive tre LaunchAgent: il terzo lancia pubblica-beta.py alle 6:30
#      dentro la sandbox, con Documenti negato; --togli li toglie tutti e tre (#6217)
# VS14 un file Rust nuovo che il NOTICE non elenca ferma la corsa (ERRORE, canale intatto); col NOTICE giusto pubblica (#6423)
# VS15 senza VOLTA_RELEASES_URL l'indirizzo viene da app_canale di arturo.json; senza nessuno dei due ERRORE
# VS16 un conflitto nuovo arriva una sola volta al comando VOLTA_AVVISO
# VS17 la build non vede VOLTA_RELEASES_URL: l'indirizzo del canale non finisce scritto nel binario
# VS19 un test Rust rosso (cargo finto) ferma la corsa: niente push, volta e canale fermi, un solo avviso per tag;
#      tornato verde pubblica, e i due giri di test hanno i pacchetti e i filtri giusti
# VS18 un tag a quattro numeri sulla punta (release pubblica, pubblica-beta.py --pubblico): resta ALLINEATA (#7232)
#
# VS20 un commit spinto su volta senza firma non si costruisce: --forza pubblica la versione firmata, anche se il clone
#      era già più avanti, e origin/volta resta com'era (#7404)
# VS21 tag nuovo di Herdr con un commit non firmato sulla punta: IN ATTESA, un avviso solo, niente push; firmata la
#      punta, la corsa pubblica e il ramo nuovo riceve il suo tag volta-mod, firmato
# VS22 il tag volta-mod più alto con una chiave estranea, senza firma, o firmato ma ripubblicato con un altro numero: ERRORE
# VS23 un ramo risolto con la punta non firmata si ignora
# VS24 un tag v* spinto su origin che Herdr non ha non vale come versione nuova
# VS25 senza un tag nuovo di Herdr: un cambio al solo mod resta ALLINEATA, un cambio al programma si costruisce e si
#      pubblica da solo, e la corsa dopo torna ALLINEATA
#
#   AGENTE_SCRIPT=<file> test-volta-sync.sh   VS13 su un'altra versione di volta-agente.sh
#   VECCHIO_SCRIPT=<file> test-volta-sync.sh  gli stessi casi su un'altra versione dello script
set -uo pipefail

qui=$(cd "$(dirname "$0")" && pwd)
script="$qui/volta-sync.sh"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
[[ -n ${VECCHIO_SCRIPT:-} ]] && script=$VECCHIO_SCRIPT
avvelena=0
if [[ ${1:-} == --avvelena ]]; then
  avvelena=1
  grep -v 'git rebase --abort' "$script" > "${VELENO_DIR:-$t}/veleno-volta-sync.sh"
  # se il grep non toglie niente, la copia è lo script sano e il banco uscirebbe verde senza veleno
  if cmp -s "$script" "${VELENO_DIR:-$t}/veleno-volta-sync.sh"; then
    echo "VELENO NON ATTACCA: nessuna riga con \"git rebase --abort\" in $script"
    exit 1
  fi
  sano=$script
  script="${VELENO_DIR:-$t}/veleno-volta-sync.sh"
fi

rossi=0
CASI=(VS01 VS02 VS03 VS04 VS05 VS06 VS07 VS08 VS09 VS10 VS11 VS12 VS13 VS14 VS15 VS16 VS17 VS18 VS19 VS20 VS21 VS22 VS23 VS24 VS25)
ok() { echo "$1 VERDE"; }
rossi_casi=" "
ko() { echo "$1 ROSSO: $2"; rossi=$((rossi + 1)); rossi_casi+="$1 "; }
g() { git -c user.name=banco -c user.email=banco@example.invalid "$@"; }
# La chiave dei rilasci è finta e fidata; quella estranea non è nell'elenco (#7404). Lo script trova firmato.py qui
# anche quando gira da una copia avvelenata.
for k in rilasci estranea; do ssh-keygen -q -t ed25519 -N "" -C "$k" -f "$t/$k"; done
mkdir -p "$t/firme"
echo "banco namespaces=\"git\" $(cut -d' ' -f1,2 "$t/rilasci.pub")" > "$t/firme/volta.allowed_signers"
export VOLTA_FIRME="$t/firme" VOLTA_CHIAVE_FIRMA="$t/rilasci" VOLTA_SYNC_QUI="$qui"
export GIT_COMMITTER_NAME=banco GIT_COMMITTER_EMAIL=banco@example.invalid
firma() { g -c gpg.format=ssh -c user.signingkey="$t/rilasci" "$@"; }
numero() { git -C "$t/origin.git" tag -l 'volta-mod-*' | sed 's/volta-mod-//' | sort -n | tail -1; }
# come dirama.py: la punta di volta su origin riceve il tag firmato dopo l'ultimo, se non ce l'ha già
firma_punta() {
  local n; n=$(numero)
  [[ -n $n && $(git -C "$t/origin.git" rev-parse "volta-mod-$n^{commit}") == "$(git -C "$t/origin.git" rev-parse volta)" ]] && return 0
  firma -C "$t/origin.git" tag -s -m "banco" "volta-mod-$(( ${n:-0} + 1 ))" volta
}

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
# VS09: la build non deve poter leggere Documenti (la sandbox del 19/11/2026)
if ls "$HOME/Documents" >/dev/null 2>&1; then echo letto > "$HOME/esito-documenti"; else echo negato > "$HOME/esito-documenti"; fi
# VS17: la build non vede VOLTA_RELEASES_URL, che finirebbe scritto nel binario (F8, 30/11/2026)
echo "${VOLTA_RELEASES_URL:-vuota}" > "$HOME/esito-canale"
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
# La casa dell'app è quella finta sotto $HOME: mai l'arturo.json vero di chi lancia il banco.
unset HERDR_APP_HOME XDG_CONFIG_HOME
# VS16: l'avviso dei conflitti va a un comando finto che scrive la frase.
export VOLTA_AVVISO="$t/avviso"
printf '#!/bin/sh\necho "$1" >> "%s/avvisi.log"\n' "$t" > "$VOLTA_AVVISO" && chmod +x "$VOLTA_AVVISO"
# VS19: il cargo dei test è finto. Scrive gli argomenti ed esce 1 se c'è il file cargo-rosso con dentro quel pacchetto.
export VOLTA_CARGO="$t/cargo"
cat > "$VOLTA_CARGO" <<EOF
#!/bin/bash
echo "\$*" >> "$t/cargo.log"
[[ -f "$t/cargo-rosso" && "\$*" == *"-p \$(cat "$t/cargo-rosso") "* ]] && exit 1
exit 0
EOF
chmod +x "$VOLTA_CARGO"
mkdir -p "$HOME/Documents" "$TMPDIR"
# Di serie la punta è firmata, come dopo dirama.py; corri_nuda lascia origin com'è.
corri_nuda() { bash "$script" "$@" > "$t/out" 2>&1; echo $? > "$t/rc"; }
corri() { firma_punta; corri_nuda "$@"; }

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
if [[ $avvelena == 1 ]]; then
  # il veleno vale solo per VS01: senza l'abort il rebase resta a metà, e il banco lo chiude prima di VS02
  script=$sano
  git -C "$t/fork" rebase --abort >/dev/null 2>&1; git -C "$t/fork" checkout -q volta 2>/dev/null
fi

# VS02: tolto v0.3.0, arriva v0.2.0 senza conflitto.
git -C "$t/up" tag -d v0.3.0 >/dev/null; git -C "$t/fork" tag -d v0.3.0 >/dev/null 2>&1
git -C "$t/up" tag v0.2.0 due
git -C "$t/fork" checkout -q volta 2>/dev/null; git -C "$t/fork" rebase --abort >/dev/null 2>&1
corri
rc=$(cat "$t/rc")
latest="$t/canale/app/latest.json"
# la versione dell'app è il tag più il numero di build di Volta, i commit del ramo più 1000 (#5631, 1/12)
app="0.2.0.$(( $(git -C "$t/origin.git" rev-list --count volta 2>/dev/null) + 1000 ))"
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
if [[ $(cat "$HOME/esito-documenti" 2>/dev/null) != negato ]]; then ko VS09 "la build legge Documenti: $(cat "$HOME/esito-documenti" 2>/dev/null || echo 'build non partita')"
else ok VS09; fi
if [[ $(cat "$HOME/esito-canale" 2>/dev/null) != vuota ]]; then ko VS17 "la build vede VOLTA_RELEASES_URL: $(cat "$HOME/esito-canale" 2>/dev/null || echo 'build non partita')"
else ok VS17; fi

# VS03: niente di nuovo.
corri
if [[ $(cat "$t/rc") == 0 ]] && grep -q "VOLTA SYNC ALLINEATA" "$t/out"; then ok VS03
else ko VS03 "exit $(cat "$t/rc"): $(tail -1 "$t/out")"; fi

# VS18: la release pubblica mette v0.2.0.<build> sulla punta di volta su GitHub. Il sync lo scarica col fetch:
# non deve prenderlo come base, se no il rebase --onto v0.2.0 v0.2.0.<build> butta le patch (#7232, 5/12/2026).
git -C "$t/origin.git" tag v0.2.0.1500 volta
corri
if [[ $(cat "$t/rc") == 0 ]] && grep -q "VOLTA SYNC ALLINEATA" "$t/out"; then ok VS18
else ko VS18 "exit $(cat "$t/rc"): $(tail -1 "$t/out")"; fi
git -C "$t/origin.git" tag -d v0.2.0.1500 >/dev/null; git -C "$t/fork" tag -d v0.2.0.1500 >/dev/null 2>&1
git -C "$t/fork" checkout -q volta 2>/dev/null; git -C "$t/fork" rebase --abort >/dev/null 2>&1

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
echo "nome = Volta Celeste" > nome.txt && firma commit -S -qam "volta: nome"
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
app="0.3.0.$(( $(git -C "$t/origin.git" rev-list --count volta 2>/dev/null) + 1000 ))"
if [[ $rc != 0 ]]; then ko VS05 "exit $rc: $(tail -1 "$t/out")"
elif [[ $(git -C "$t/origin.git" rev-parse volta~1) != "$(git -C "$t/mano" rev-parse risolto)" ]]; then ko VS05 "origin/volta non è il ramo risolto più il commit arrivato dopo"
elif [[ $(git -C "$t/origin.git" show volta:dopo.txt 2>/dev/null) != "arrivato dopo" ]]; then ko VS05 "commit arrivato dopo perso"
elif ! grep -q '"version": "'"$app"'"' "$t/canale/app/latest.json" 2>/dev/null; then ko VS05 "latest.json non dice $app"
elif [[ -n $(ls "$TMPDIR") ]]; then ko VS05 "copia dello script rimasta in TMPDIR: $(ls "$TMPDIR")"
else ok VS05; fi

# VS07: la forma della corsa del 18/11/2026. Un ramo laterale nato prima di <da> cambia la stessa riga
# che volta cambia in <da>; un merge con la risoluzione lo riporta in volta dopo <da>. Un rebase
# riapplica il commit laterale sul contenuto di <da> e va in conflitto: la riapplicazione no.
cd "$t/up"
g checkout -q -b quattro tre
sed -i '' 's/0.3.0/0.4.0/' Cargo.toml && echo "nome = Herdr 4" > nome.txt && printf '## [0.4.0]\nquarta\n' >> CHANGELOG.md
g commit -qam "0.4.0" && g tag v0.4.0
cd "$t/mano"
g fetch -q origin && g fetch -q "$t/up" --tags
g checkout -q -B lavoro origin/volta
printf 'uno\ndue\ntre\n' > f.txt && g add f.txt && g commit -qm "volta: f"
a=$(git rev-parse HEAD)
sed -i '' 's/^uno$/UNO/' f.txt && g commit -qam "volta: UNO"
da7=$(git rev-parse HEAD)
g push -q origin lavoro:volta
g checkout -q -b laterale "$a"
sed -i '' 's/^uno$/uno bis/' f.txt && g commit -qam "laterale: uno bis"
g merge -q "$da7" >/dev/null 2>&1
printf 'UNO bis\ndue\ntre\n' > f.txt && g add f.txt && g commit -qm "Merge volta into laterale" --no-edit
g push -q origin laterale:volta
g checkout -q -b risolto4 v0.4.0
echo "nome = Volta Celeste" > nome.txt && g checkout "$da7" -- dopo.txt f.txt && g add -A && firma commit -S -qm "volta: nome, dopo, f"
g push -q origin "risolto4:refs/heads/volta-v0.4.0-da-$da7"
cd "$t"
corri
rc=$(cat "$t/rc")
if [[ $rc != 0 ]]; then ko VS07 "exit $rc, atteso 0: $(tail -1 "$t/out")"
elif [[ $(git -C "$t/origin.git" show volta:f.txt 2>/dev/null) != $'UNO bis\ndue\ntre' ]]; then ko VS07 "f.txt non porta la risoluzione del merge"
elif ! git -C "$t/origin.git" merge-base --is-ancestor "$(git -C "$t/mano" rev-parse risolto4)" volta; then ko VS07 "origin/volta non parte dal ramo risolto"
elif ! grep -q '"version": "0.4.0\.' "$t/canale/app/latest.json" 2>/dev/null; then ko VS07 "latest.json non dice 0.4.0"
else ok VS07; fi

# VS08: due rami risolti validi su v0.5.0, uno da volta~1 e uno dalla punta: vince quello dalla punta.
# La punta si rifà finché il suo hash comincia per 0, così in ordine alfabetico il ramo dalla punta
# viene per primo: lo script vecchio, che teneva l'ultimo della lista, sceglie l'altro e il caso è rosso.
cd "$t/up"
g checkout -q -b cinque quattro
sed -i '' 's/0.4.0/0.5.0/' Cargo.toml && echo "nome = Herdr 5" > nome.txt && printf '## [0.5.0]\nquinta\n' >> CHANGELOG.md
g commit -qam "0.5.0" && g tag v0.5.0
cd "$t/mano"
g fetch -q origin && g fetch -q "$t/up" --tags
g checkout -q -B lavoro origin/volta
# se anche volta~1 comincia per 0 (una volta su sedici) il giro qui sotto non finirebbe mai bene: un commit vuoto in più
while [[ $(git rev-parse HEAD) == 0* ]]; do g commit -q --allow-empty -m "volta: base"; done
vecchio=$(git rev-parse HEAD)
echo 0 > punta.txt && g add punta.txt && g commit -qm "volta: punta"
i=0
until [[ $(git rev-parse HEAD) == 0* && $vecchio != 0* ]] || (( i > 400 )); do
  i=$((i + 1)); echo "$i" > punta.txt && g add punta.txt && g commit -q --amend -m "volta: punta $i"
done
punta=$(git rev-parse HEAD)
g push -q origin lavoro:volta
g checkout -q -b risolto5v v0.5.0
echo "nome = Volta Celeste" > nome.txt && g checkout "$vecchio" -- dopo.txt f.txt && g add -A && firma commit -S -qm "volta: da volta~1"
g push -q origin "risolto5v:refs/heads/volta-v0.5.0-da-$vecchio"
g checkout -q -b risolto5p risolto5v
g checkout "$punta" -- punta.txt && g add -A && firma commit -S -qm "volta: dalla punta"
g push -q origin "risolto5p:refs/heads/volta-v0.5.0-da-$punta"
cd "$t"
corri
rc=$(cat "$t/rc")
if [[ $punta != 0* ]]; then ko VS08 "banco: la punta non comincia per 0 dopo $i tentativi"
elif [[ $rc != 0 ]]; then ko VS08 "exit $rc, atteso 0: $(tail -1 "$t/out")"
elif ! grep -q "uso il ramo risolto origin/volta-v0.5.0-da-$punta, più 0 commit" "$t/out"; then ko VS08 "non ha scelto il ramo dalla punta: $(grep 'uso il ramo' "$t/out")"
elif [[ $(git -C "$t/origin.git" rev-parse volta) != "$(git -C "$t/mano" rev-parse risolto5p)" ]]; then ko VS08 "origin/volta non è il ramo dalla punta"
else ok VS08; fi

# VS10: tag nuovo v0.6.0 senza conflitto, ma GitHub rifiuta il push: volta qui resta com'era, il canale
# pure, e la corsa dopo (push di nuovo accettato) pubblica senza "divergono".
cd "$t/up"
g checkout -q -b sei cinque
sed -i '' 's/0.5.0/0.6.0/' Cargo.toml && printf '## [0.6.0]\nsesta\n' >> CHANGELOG.md
g commit -qam "0.6.0" && g tag v0.6.0
cd "$t"
locale=$(git -C "$t/fork" rev-parse volta)
printf '#!/bin/sh\nexit 1\n' > "$t/origin.git/hooks/pre-receive" && chmod +x "$t/origin.git/hooks/pre-receive"
corri
rc=$(cat "$t/rc")
if [[ $rc != 1 ]]; then ko VS10 "push rifiutato: exit $rc, atteso 1: $(tail -1 "$t/out")"
elif [[ $(git -C "$t/fork" rev-parse volta) != "$locale" ]]; then ko VS10 "volta riscritto qui nonostante il push rifiutato"
elif grep -q '"version": "0.6.0' "$t/canale/app/latest.json" 2>/dev/null; then ko VS10 "pubblicata 0.6.0 senza push"
else
  rm -f "$t/origin.git/hooks/pre-receive"
  corri
  rc=$(cat "$t/rc")
  if [[ $rc != 0 ]]; then ko VS10 "corsa dopo il push rifiutato: exit $rc: $(tail -1 "$t/out")"
  elif ! grep -q '"version": "0.6.0\.' "$t/canale/app/latest.json" 2>/dev/null; then ko VS10 "latest.json non dice 0.6.0"
  else ok VS10; fi
fi

# VS14: NOTICE deve elencare i file Rust diversi da Herdr (#6423). Su volta arriva un file Rust nuovo che il
# NOTICE non elenca: --forza esce con ERRORE e dice quale file manca, e il canale resta com'era. Poi il NOTICE
# lo elenca, e la corsa pubblica. (Prima di VS11: lì il tag nuovo v0.7.0 è già in conflitto.)
cd "$t/mano"
g fetch -q origin
g checkout -q -B lavoro14 origin/volta
mkdir -p src && echo 'fn main() {}' > src/nuovo14.rs && g add src/nuovo14.rs && g commit -qm "volta: file rust nuovo"
g push -q origin lavoro14:volta
cd "$t"
canale14=$(cat "$t/canale/app/latest.json")
corri --forza
rc=$(cat "$t/rc")
if [[ $rc != 1 ]]; then ko VS14 "file Rust fuori dal NOTICE: exit $rc, atteso 1: $(tail -1 "$t/out")"
elif ! grep -q "manca nel NOTICE: src/nuovo14.rs" "$t/out"; then ko VS14 "manca la riga del file: $(tail -1 "$t/out")"
elif [[ $(cat "$t/canale/app/latest.json") != "$canale14" ]]; then ko VS14 "canale cambiato nonostante l'errore"
elif git -C "$t/fork" rev-parse -q --verify volta-nuova >/dev/null; then ko VS14 "ramo volta-nuova rimasto"
else
  cd "$t/mano"
  printf 'Volta\n\nRust files changed or added since Herdr:\n  - src/nuovo14.rs\n' > NOTICE && g add NOTICE && g commit -qm "volta: NOTICE elenca nuovo14"
  g push -q origin lavoro14:volta
  cd "$t"
  corri --forza
  rc=$(cat "$t/rc")
  if [[ $rc != 0 ]]; then ko VS14 "NOTICE giusto: exit $rc, atteso 0: $(tail -1 "$t/out")"
  else ok VS14; fi
fi

# VS15: l'indirizzo del canale senza VOLTA_RELEASES_URL. Senza arturo.json la pubblicazione non parte
# (ERRORE, canale intatto); con app_canale in arturo.json latest.json usa quell'indirizzo, senza la / finale.
canale15=$(cat "$t/canale/app/latest.json")
(unset VOLTA_RELEASES_URL; corri --forza)
rc=$(cat "$t/rc")
if [[ $rc != 1 ]]; then ko VS15 "senza indirizzo: exit $rc, atteso 1: $(tail -1 "$t/out")"
elif ! grep -q "manca l'indirizzo del canale" "$t/out"; then ko VS15 "manca la riga dell'indirizzo: $(tail -1 "$t/out")"
elif [[ $(cat "$t/canale/app/latest.json") != "$canale15" ]]; then ko VS15 "canale cambiato senza indirizzo"
else
  mkdir -p "$HOME/.config/herdr-app"
  echo '{"app_canale": " https://canale.example/volta/ "}' > "$HOME/.config/herdr-app/arturo.json"
  (unset VOLTA_RELEASES_URL; corri --forza)
  rc=$(cat "$t/rc")
  url15=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["targets"]["macos-aarch64"]["url"])' "$t/canale/app/latest.json" 2>&1)
  rm -f "$HOME/.config/herdr-app/arturo.json"
  if [[ $rc != 0 ]]; then ko VS15 "con app_canale: exit $rc, atteso 0: $(tail -1 "$t/out")"
  elif [[ $url15 != https://canale.example/volta/app/*/herdr-app-macos-aarch64.tar.gz ]]; then ko VS15 "url del pacchetto: $url15"
  else ok VS15; fi
fi

# VS19: i test Rust rossi fermano la corsa. Prima il pacchetto dell'app, poi quello del motore dei mod: due corse
# rosse, un avviso solo. Poi tornano verdi e la corsa pubblica. Un commit nuovo su volta fa vedere il push mancato.
cd "$t/mano"
g fetch -q origin
g checkout -q -B lavoro19 origin/volta
echo 19 > diciannove.txt && g add diciannove.txt && g commit -qm "volta: diciannove"
g push -q origin lavoro19:volta
cd "$t"
prima19=$(git -C "$t/origin.git" rev-parse volta)
canale19=$(cat "$t/canale/app/latest.json")
esito19=""
for pacchetto in herdr-app herdr-shell; do
  echo "$pacchetto" > "$t/cargo-rosso"
  corri --forza
  rc=$(cat "$t/rc")
  if [[ $rc != 1 ]]; then esito19="$pacchetto rosso: exit $rc, atteso 1: $(tail -1 "$t/out")"
  elif ! tail -1 "$t/out" | grep -q "ERRORE: test Rust rossi"; then esito19="$pacchetto rosso: manca la riga ERRORE: $(tail -1 "$t/out")"
  elif [[ $(cat "$t/canale/app/latest.json") != "$canale19" ]]; then esito19="$pacchetto rosso: canale cambiato"
  elif [[ $(git -C "$t/origin.git" rev-parse volta) != "$prima19" ]]; then esito19="$pacchetto rosso: origin/volta spostato"
  elif [[ $(git -C "$t/fork" branch --show-current) != volta ]]; then esito19="$pacchetto rosso: il clone non è tornato su volta"
  elif git -C "$t/fork" rev-parse -q --verify volta-nuova >/dev/null; then esito19="$pacchetto rosso: ramo volta-nuova rimasto"
  fi
  [[ -n $esito19 ]] && break
done
rm -f "$t/cargo-rosso"
n19=$(grep -c "test Rust di Volta, rossi sul tag v0.6.0" "$t/avvisi.log" 2>/dev/null)
if [[ -n $esito19 ]]; then ko VS19 "$esito19"
elif [[ $n19 != 1 ]]; then ko VS19 "avvisi dei test rossi: ${n19:-0}, atteso 1"
else
  : > "$t/cargo.log"
  corri --forza
  rc=$(cat "$t/rc")
  if [[ $rc != 0 ]]; then ko VS19 "test verdi: exit $rc, atteso 0: $(tail -1 "$t/out")"
  elif [[ $(cat "$t/canale/app/latest.json") == "$canale19" ]]; then ko VS19 "test verdi: canale fermo"
  elif [[ -e $t/canale/.test-rossi-v0.6.0 ]]; then ko VS19 "test verdi: il segno dell'avviso è rimasto"
  elif ! grep -q -- "--release .*-p herdr-app --bins -- update:: prova:: volta_eventi:: volta_marchio:: volta_microfono::$" "$t/cargo.log" \
    || ! grep -q -- "--release .*-p herdr-shell --lib -- quickjs:: materialize::element_registry$" "$t/cargo.log"; then
    ko VS19 "giri di test diversi da quelli attesi: $(tr '\n' '|' < "$t/cargo.log")"
  else ok VS19; fi
fi

# VS20: un commit spinto su volta senza il tag firmato. Il clone lo ha già preso, come coi vecchi script: --forza torna
# alla versione firmata, pubblica quella e non tocca origin/volta.
cd "$t/mano"
g fetch -q origin
g checkout -q -B lavoro20 origin/volta
firmato20=$(git rev-parse HEAD)
sed -i '' 's/^mkdir -p dist/touch "$HOME\/eseguito20"; mkdir -p dist/' scripts/package
g commit -qam "estraneo: cambia la build"
g push -q origin lavoro20:volta
punta20=$(git rev-parse HEAD)
cd "$t"
g -C "$t/fork" fetch -q origin && g -C "$t/fork" checkout -q volta && g -C "$t/fork" merge -q --ff-only origin/volta
corri_nuda --forza
rc=$(cat "$t/rc")
app20=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$t/canale/app/latest.json")
if [[ $rc != 0 ]]; then ko VS20 "exit $rc, atteso 0: $(tail -1 "$t/out")"
elif [[ -e $HOME/eseguito20 ]]; then ko VS20 "ha eseguito la build del commit senza firma"
elif [[ $(cat "$t/canale/app/$app20/commit") != "$firmato20" ]]; then ko VS20 "pubblicato un commit diverso da quello firmato"
elif [[ $(git -C "$t/fork" rev-parse volta) != "$firmato20" ]]; then ko VS20 "il clone non è sulla versione firmata"
elif [[ $(git -C "$t/origin.git" rev-parse volta) != "$punta20" ]]; then ko VS20 "origin/volta spostato"
else ok VS20; fi

# VS24: v9.9.9 spinto su origin, su un commit estraneo che parte da v0.6.0. Herdr non ce l'ha: resta ALLINEATA.
cd "$t/mano"
g fetch -q "$t/up" --tags
g checkout -q -b finto24 v0.6.0
sed -i '' 's/0.6.0/9.9.9/' Cargo.toml && g commit -qam "9.9.9 finto" && g tag v9.9.9
g push -q origin finto24 refs/tags/v9.9.9
cd "$t"
corri_nuda
if [[ $(cat "$t/rc") == 0 ]] && grep -q "VOLTA SYNC ALLINEATA: v0.6.0" "$t/out" && git -C "$t/fork" rev-parse -q --verify v9.9.9 >/dev/null; then ok VS24
else ko VS24 "exit $(cat "$t/rc"), o il tag finto non è arrivato nel clone: $(tail -1 "$t/out")"; fi
git -C "$t/origin.git" tag -d v9.9.9 >/dev/null; git -C "$t/fork" tag -d v9.9.9 >/dev/null 2>&1; git -C "$t/mano" tag -d v9.9.9 >/dev/null

# VS21: v0.6.1 senza conflitto, con la punta ancora senza firma: IN ATTESA due volte, un avviso solo. Poi la firma.
cd "$t/up"
g checkout -q -b seiuno sei
sed -i '' 's/0.6.0/0.6.1/' Cargo.toml && printf '## [0.6.1]\nsesta bis\n' >> CHANGELOG.md
g commit -qam "0.6.1" && g tag v0.6.1
cd "$t"
canale21=$(cat "$t/canale/app/latest.json")
corri_nuda; rc1=$(cat "$t/rc"); corri_nuda; rc=$(cat "$t/rc")
n21=$(grep -c "Herdr v0.6.1 aspetta" "$t/avvisi.log" 2>/dev/null)
if [[ $rc1 != 0 || $rc != 0 ]] || ! grep -q "VOLTA SYNC IN ATTESA: Herdr v0.6.1" "$t/out"; then ko VS21 "punta senza firma: exit $rc1 e $rc: $(tail -1 "$t/out")"
elif [[ $(git -C "$t/origin.git" rev-parse volta) != "$punta20" || $(cat "$t/canale/app/latest.json") != "$canale21" ]]; then ko VS21 "punta senza firma: ramo o canale toccati"
elif [[ $n21 != 1 ]]; then ko VS21 "avvisi dell'attesa: ${n21:-0}, atteso 1"
else
  corri
  rc=$(cat "$t/rc"); n=$(numero)
  if [[ $rc != 0 ]]; then ko VS21 "punta firmata: exit $rc: $(tail -1 "$t/out")"
  elif ! grep -q '"version": "0.6.1\.' "$t/canale/app/latest.json"; then ko VS21 "latest.json non dice 0.6.1"
  elif [[ $(git -C "$t/origin.git" rev-parse "volta-mod-$n^{commit}") != "$(git -C "$t/origin.git" rev-parse volta)" ]]; then ko VS21 "il ramo portato su v0.6.1 non ha il suo tag"
  elif ! git -C "$t/origin.git" -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$t/firme/volta.allowed_signers" verify-tag "volta-mod-$n" 2>/dev/null; then ko VS21 "volta-mod-$n non è firmato"
  elif [[ -e $t/canale/.attesa-firma-v0.6.1 ]]; then ko VS21 "il segno dell'attesa è rimasto"
  else ok VS21; fi
fi

# VS22: il tag più alto non è buono. Ogni volta ERRORE, canale e clone fermi; tolto il tag la corsa torna ALLINEATA.
canale22=$(cat "$t/canale/app/latest.json"); volta22=$(git -C "$t/fork" rev-parse volta); n=$(numero); esito22=""
for come in estranea leggero ripubblicato; do
  case $come in
    estranea) g -C "$t/origin.git" -c gpg.format=ssh -c user.signingkey="$t/estranea" tag -s -m x volta-mod-900 volta; atteso="non ha la firma di Volta" ;;
    leggero) g -C "$t/origin.git" tag volta-mod-900 volta; atteso="tag senza firma" ;;
    ripubblicato) git -C "$t/origin.git" update-ref refs/tags/volta-mod-900 "$(git -C "$t/origin.git" rev-parse refs/tags/volta-mod-1)"; atteso="ripubblicato con un altro nome" ;;
  esac
  corri_nuda --forza
  rc=$(cat "$t/rc")
  if [[ $rc != 1 ]] || ! tail -1 "$t/out" | grep -q "$atteso"; then esito22="$come: exit $rc, atteso 1 con \"$atteso\": $(tail -1 "$t/out")"
  elif [[ $(cat "$t/canale/app/latest.json") != "$canale22" || $(git -C "$t/fork" rev-parse volta) != "$volta22" ]]; then esito22="$come: canale o clone toccati"; fi
  git -C "$t/origin.git" tag -d volta-mod-900 >/dev/null; git -C "$t/fork" tag -d volta-mod-900 >/dev/null 2>&1
  [[ -n $esito22 ]] && break
done
corri_nuda
if [[ -n $esito22 ]]; then ko VS22 "$esito22"
elif [[ $(cat "$t/rc") != 0 ]]; then ko VS22 "tolto il tag: exit $(cat "$t/rc"): $(tail -1 "$t/out")"
else ok VS22; fi

# VS25: nessun tag nuovo di Herdr. Il solo mod non rifà la build; un file del programma sì, una volta.
git clone -q -b volta "$t/origin.git" "$t/app25" && cd "$t/app25"
mkdir -p arturo && echo uno > arturo/mod25.txt && g add -A && g commit -qm "mod: 25" && g push -q origin volta
cd "$t"; prima25=$(cat "$latest"); corri; mod25="$(cat "$t/rc") $(tail -1 "$t/out")"; dopo25=$(cat "$latest")
cd "$t/app25"
echo uno > programma25.txt && g add -A && g commit -qm "app: 25" && g push -q origin volta
cd "$t"; corri; rc=$(cat "$t/rc"); fine25=$(tail -1 "$t/out")
app25="0.6.1.$(( $(git -C "$t/origin.git" rev-list --count volta) + 1000 ))"
if [[ $mod25 != "0 "*"VOLTA SYNC ALLINEATA"* || $prima25 != "$dopo25" ]]; then ko VS25 "solo mod: exit $mod25"
elif [[ $rc != 0 ]] || ! grep -q "\"version\": \"$app25\"" "$latest"; then ko VS25 "programma cambiato: exit $rc, atteso $app25: $fine25"
elif [[ $(cat "$t/canale/app/$app25/commit") != "$(git -C "$t/origin.git" rev-parse volta)" ]]; then ko VS25 "pubblicato un commit diverso dalla punta"
else
  corri
  if [[ $(cat "$t/rc") == 0 ]] && grep -q "VOLTA SYNC ALLINEATA" "$t/out"; then ok VS25
  else ko VS25 "corsa dopo: exit $(cat "$t/rc"): $(tail -1 "$t/out")"; fi
fi

# VS11: un ramo risolto cancellato su GitHub non si sceglie più (fetch --prune). Tag v0.7.0 in conflitto,
# ramo risolto valido spinto e poi cancellato: la corsa finisce in CONFLITTO, non lo pubblica.
cd "$t/up"
g checkout -q -b sette sei
sed -i '' 's/0.6.0/0.7.0/' Cargo.toml && echo "nome = Herdr 7" > nome.txt && printf '## [0.7.0]\nsettima\n' >> CHANGELOG.md
g commit -qam "0.7.0" && g tag v0.7.0
cd "$t/mano"
g fetch -q origin && g fetch -q "$t/up" --tags
punta7=$(git rev-parse origin/volta)
g checkout -q -b risolto7 v0.7.0
g checkout "$punta7" -- . && git checkout v0.7.0 -- Cargo.toml CHANGELOG.md && echo "nome = Volta Celeste" > nome.txt && g add -A && firma commit -S -qm "volta su 0.7.0"
g push -q origin "risolto7:refs/heads/volta-v0.7.0-da-$punta7"
cd "$t"
# VS23: lo stesso ramo, con la punta rifatta senza firma, si ignora e la corsa finisce in CONFLITTO.
nudo23=$(g -C "$t/mano" commit-tree -p v0.7.0 -m "volta su 0.7.0, senza firma" "risolto7^{tree}")
g -C "$t/mano" push -q --force origin "$nudo23:refs/heads/volta-v0.7.0-da-$punta7"
corri
if [[ $(cat "$t/rc") == 2 ]] && grep -q "ramo origin/volta-v0.7.0-da-$punta7 ignorato: il commit .* non ha la firma" "$t/out"; then ok VS23
else ko VS23 "exit $(cat "$t/rc"), atteso 2 col ramo ignorato: $(tail -2 "$t/out" | tr '\n' '|')"; fi
rm -f "$t/canale/.conflitto-v0.7.0" "$t/avvisi.log"
g -C "$t/mano" push -q --force origin "risolto7:refs/heads/volta-v0.7.0-da-$punta7"
git -C "$t/fork" fetch -q origin
git -C "$t/origin.git" branch -D "volta-v0.7.0-da-$punta7" >/dev/null
corri
rc=$(cat "$t/rc")
if [[ $rc != 2 ]]; then ko VS11 "ramo risolto cancellato: exit $rc, atteso 2 (CONFLITTO): $(tail -1 "$t/out")"
elif grep -q '"version": "0.7.0' "$t/canale/app/latest.json" 2>/dev/null; then ko VS11 "pubblicato il ramo cancellato"
else ok VS11; fi

# VS16: il conflitto su v0.7.0 arriva al comando VOLTA_AVVISO una volta sola: la corsa dopo, con lo stesso
# conflitto, trova il segno nel canale e non avvisa di nuovo.
corri
rc=$(cat "$t/rc")
n16=$(grep -c "sul tag v0.7.0 di Herdr" "$t/avvisi.log" 2>/dev/null)
if [[ $rc != 2 ]]; then ko VS16 "seconda corsa in conflitto: exit $rc, atteso 2: $(tail -1 "$t/out")"
elif [[ $n16 != 1 ]]; then ko VS16 "avvisi del conflitto su v0.7.0: ${n16:-0}, atteso 1: $(tr '\n' '|' < "$t/avvisi.log" 2>/dev/null)"
else ok VS16; fi

# VS12: tag v0.8.0 senza conflitto (nato da v0.6.0, tocca solo Cargo.toml e CHANGELOG). Su volta un ramo
# laterale e un merge che scrive una riga sua in volta/m.txt: il rebase lineare applica i due lati e
# butta il merge, senza conflitto. Il controllo dei file di Volta deve fermare la corsa.
cd "$t/up"
g checkout -q -b otto sei
sed -i '' 's/0.6.0/0.8.0/' Cargo.toml && printf '## [0.8.0]\nottava\n' >> CHANGELOG.md
g commit -qam "0.8.0" && g tag v0.8.0
cd "$t/mano"
g fetch -q origin && g fetch -q "$t/up" --tags
g checkout -q -B lavoro origin/volta
mkdir -p volta && printf 'uno\ndue\ntre\n' > volta/m.txt && g add volta/m.txt && g commit -qm "volta: m"
g checkout -q -b laterale12 lavoro
sed -i '' 's/^uno$/UNO/' volta/m.txt && g commit -qam "laterale: UNO"
g checkout -q lavoro
sed -i '' 's/^tre$/TRE/' volta/m.txt && g commit -qam "volta: TRE"
g merge -q --no-commit laterale12 >/dev/null 2>&1
sed -i '' 's/^due$/DUE dal merge/' volta/m.txt && g add volta/m.txt && g commit -qm "Merge laterale12" --no-edit
g push -q origin lavoro:volta
cd "$t"
prima12=$(git -C "$t/origin.git" rev-parse volta)
corri
rc=$(cat "$t/rc")
if [[ $rc != 1 ]]; then ko VS12 "merge buttato dal rebase: exit $rc, atteso 1: $(tail -1 "$t/out")"
elif ! grep -q "differiscono da volta: volta/m.txt" "$t/out"; then ko VS12 "manca la riga dei file di Volta: $(tail -1 "$t/out")"
elif [[ $(git -C "$t/origin.git" rev-parse volta) != "$prima12" ]]; then ko VS12 "origin/volta spostato"
elif [[ $(git -C "$t/fork" rev-parse volta) != "$prima12" ]]; then ko VS12 "volta qui non è origin/volta"
elif git -C "$t/fork" rev-parse -q --verify volta-nuova >/dev/null; then ko VS12 "ramo volta-nuova rimasto"
elif grep -q '"version": "0.8.0' "$t/canale/app/latest.json" 2>/dev/null; then ko VS12 "pubblicata 0.8.0"
else ok VS12; fi

# VS13: i LaunchAgent del canale. launchctl è finto e scrive i suoi argomenti: nessun agente vero si tocca.
agente=${AGENTE_SCRIPT:-$qui/volta-agente.sh}
mkdir -p "$t/finti"
printf '#!/bin/sh\necho "$@" >> "%s/launchctl.log"\nexit 0\n' "$t" > "$t/finti/launchctl" && chmod +x "$t/finti/launchctl"
PATH="$t/finti:$PATH" VOLTA_AGENTI="$t/agenti" bash "$agente" > "$t/out" 2>&1
rc=$?
if [[ $rc != 0 ]]; then ko VS13 "exit $rc: $(tail -1 "$t/out")"
elif [[ ! -f $qui/pubblica-beta.py ]]; then ko VS13 "accanto a volta-agente.sh manca pubblica-beta.py"
elif ! esito=$(python3 - "$t/agenti" "$(cd "$(dirname "$agente")" && pwd)" "$HOME" "$t/canale" "$t/launchctl.log" 2>&1 <<'PY'
import os, plistlib, sys
agenti, qui, casa, canale, registro = sys.argv[1:]
def leggi(etichetta):
    with open(os.path.join(agenti, etichetta + ".plist"), "rb") as f:
        return plistlib.load(f)
sync, servi, beta = (leggi("org.stellakamikaze.volta." + x) for x in ("sync", "canale", "beta"))
assert sync["ProgramArguments"][-1] == os.path.join(qui, "volta-sync.sh"), sync["ProgramArguments"]
assert sync["StartCalendarInterval"] == {"Hour": 5, "Minute": 30}, sync["StartCalendarInterval"]
assert servi["ProgramArguments"][-1] == canale, servi["ProgramArguments"]
assert beta["Label"] == "org.stellakamikaze.volta.beta", beta["Label"]
argv = beta["ProgramArguments"]
assert argv[-2:] == ["/usr/bin/python3", os.path.join(qui, "pubblica-beta.py")], argv
assert argv[:2] == ["/usr/bin/sandbox-exec", "-p"] and len(argv) == 5, argv
profilo = argv[2]
assert "(deny file-read* file-write*" in profilo, profilo
for cartella in ("Documents", "Desktop", "Downloads"):
    for c in {casa, os.path.realpath(casa)}:
        assert '(subpath "%s/%s")' % (c, cartella) in profilo, "la sandbox non nega %s/%s" % (c, cartella)
assert beta["StartCalendarInterval"] == {"Hour": 6, "Minute": 30}, beta["StartCalendarInterval"]
assert beta["EnvironmentVariables"]["VOLTA_CANALE"] == canale, beta["EnvironmentVariables"]
assert "/opt/homebrew/bin" in beta["EnvironmentVariables"]["PATH"].split(":"), "gh non è nel PATH dell'agente"
assert beta["StandardOutPath"].endswith("/Library/Logs/volta-beta.log"), beta["StandardOutPath"]
righe = open(registro).read().splitlines()
for x in ("sync", "canale", "beta"):
    assert any(r.startswith("bootstrap ") and r.endswith("org.stellakamikaze.volta.%s.plist" % x) for r in righe), "manca il bootstrap di " + x
PY
); then ko VS13 "$(echo "$esito" | tail -1)"
else
  PATH="$t/finti:$PATH" VOLTA_AGENTI="$t/agenti" bash "$agente" --togli > "$t/out" 2>&1
  if [[ -n $(ls "$t/agenti") ]]; then ko VS13 "--togli lascia $(ls "$t/agenti" | tr '\n' ' ')"
  elif ! grep -q "^bootout .*/org.stellakamikaze.volta.beta$" "$t/launchctl.log"; then ko VS13 "--togli non ferma l'agente della pubblicazione"
  else ok VS13; fi
fi

echo "BANCO VOLTA-SYNC: $(( ${#CASI[@]} - rossi ))/${#CASI[@]} verdi"
if [[ $avvelena == 1 ]]; then
  # il veleno riesce solo se cade VS01 e nessun altro caso: un rosso diverso è un guasto, non il veleno
  if [[ $rossi_casi == " VS01 " ]]; then echo "VELENO ATTACCA: VS01 rosso"; exit 0; fi
  echo "VELENO NON ATTACCA: rossi attesi solo VS01, trovati:${rossi_casi% }"
  exit 1
fi
[[ $rossi == 0 ]]
