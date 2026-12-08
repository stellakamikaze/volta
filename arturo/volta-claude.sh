#!/bin/sh
# volta-claude: il comando claude di Volta (#5172 passo 2).
# In un terminale vero la sessione nasce in background (claude --bg) e si apre qui con claude attach:
# così Volta la apre da qualunque macchina anche mentre lavora, e chiudere il terminale non la ferma.
# Il resto passa a claude com'è: i sottocomandi (agents, attach, mcp, ...), -p, --version, e chi lancia
# claude da uno script o da un'altra sessione.
#
# Via di fuga: CLAUDE_QUI=1 claude apre la sessione qui, interattiva, come prima.
# Nei terminali di Herdr (HC_TERMINAL_ID) la sessione resta interattiva finché Volta non legge lo stato
# delle sessioni in background (passo 4): l'hook herdr-stato.sh scrive lo stato nel terminale della sessione,
# e una sessione in background non ce l'ha.
# Una sessione in background prende l'ambiente dal servizio di Claude, non da questa shell: una variabile
# esportata solo qui non arriva. Chi ne ha bisogno usa CLAUDE_QUI=1.
#
# Lo installa installa-herdr.sh in ~/.config/herdr-app/volta-claude; il blocco nel file di avvio della
# shell (nascita.sh) chiama questo file. Per i banchi: VOLTA_CLAUDE_BIN (il claude da lanciare),
# VOLTA_CLAUDE_TTY=1 (fa finta che il terminale sia vero) e VOLTA_SONDA (la sonda del servizio).

bin=${VOLTA_CLAUDE_BIN:-claude}

qui_interattiva() { exec "$bin" "$@"; }

[ "${CLAUDE_QUI:-0}" = 1 ] && qui_interattiva "$@"
[ -n "${CLAUDECODE:-}" ] && qui_interattiva "$@"
[ -n "${HC_TERMINAL_ID:-}" ] && qui_interattiva "$@"
if [ "${VOLTA_CLAUDE_TTY:-0}" != 1 ]; then
  { [ -t 0 ] && [ -t 1 ]; } || qui_interattiva "$@"
fi

# I sottocomandi di claude 2.1 (claude --help, Commands) restano com'erano.
case "${1:-}" in
  agents | attach | auth | auto-mode | config | doctor | gateway | import | install | logs | mcp | migrate-installer | \
  plugin | plugins | purge | respawn | rm | setup-token | stop | kill | ultrareview | update | upgrade)
    qui_interattiva "$@" ;;
esac

# Le opzioni che non hanno senso in background, o che lo sono già.
# --resume senza id apre la scelta della sessione, che è interattiva; con l'id va in background.
senza_id=""
for a in "$@"; do
  if [ -n "$senza_id" ]; then
    case "$a" in -*) qui_interattiva "$@" ;; esac
    senza_id=""
  fi
  case "$a" in
    -p | --print | -v | --version | -h | --help | --bg | --background | -c | --continue | \
    --cloud | --cloud=* | --desktop | --teleport | --teleport=* | --remote-control | --remote-control=* | \
    --tmux | --tmux=* | --output-format | --output-format=* | --input-format | --input-format=* | --ide)
      qui_interattiva "$@" ;;
    -r | --resume) senza_id=1 ;;
  esac
done
[ -n "$senza_id" ] && qui_interattiva "$@"

# Prima il servizio di Claude fisso (#5215), con volta_sonda.py del mod come fa Volta prima di ogni
# nascita: senza, claude --bg lo accende a tempo, e muore quando resta senza sessioni. Costa meno di
# un secondo se il servizio c'è già. Da ssh no: lì il servizio nascerebbe senza il login di Claude
# (portachiavi o sessione di Windows non aperti), e resterebbe acceso così. Se la sonda manca o non
# riesce, la sessione nasce lo stesso, come prima.
# Il Python qui è python3 e basta (#5220): questo file gira su Mac e Linux, dove python3 è quello vero,
# e leggere arturo.json da sh vorrebbe già un Python. Il gemello .ps1 lo prende da arturo.json perché
# su Windows python3 può essere il segnaposto dello Store.
sonda=${VOLTA_SONDA:-$(dirname "$0")/mods/arturo/volta_sonda.py}
if [ -z "${SSH_CONNECTION:-}" ] && [ -f "$sonda" ] && command -v python3 >/dev/null 2>&1; then
  esito=$(python3 "$sonda" servizio qui 2>&1) ||
    printf 'Volta: il servizio di Claude non si accende (%s). La sessione nasce lo stesso.\n' \
      "$(printf '%s\n' "$esito" | tail -n 1 | cut -c 1-160)" >&2
fi

uscita=$("$bin" --bg "$@" 2>&1)
rc=$?
id=$(printf '%s\n' "$uscita" | sed -n 's/^.*claude attach \([0-9A-Za-z-]*\).*$/\1/p' | head -n 1)
# Ogni lancio va nel registro di Volta (#7054, 7/12/2026), come le nascite dalla finestra: la cartella, la
# casa, la config e il codice d'uscita dicono poi da dove veniva un "Workspace not trusted". Senza il
# registro accanto alla sonda, o senza python3, la sessione nasce lo stesso.
registra() {
  reg=$(dirname "$sonda")/volta_registro.py
  [ -f "$reg" ] && command -v python3 >/dev/null 2>&1 || return 0
  python3 "$reg" voce lancio come=terminale "esito=$1" "errore=${2:-}" "sid=$id" "rc=$rc" \
    "cartella=$PWD" "casa=$HOME" "config=${CLAUDE_CONFIG_DIR:-}" >/dev/null 2>&1 || :
}
# La prima riga che dice perché: "Starting background service" la stampa claude a ogni avvio del servizio.
motivo=$(printf '%s\n' "$uscita" | grep -v '^Starting background service' | sed -n '/./{p;q;}')
if [ $rc -ne 0 ] || [ -z "$id" ]; then
  registra errore "$motivo"
else
  registra ok
fi
if [ $rc -ne 0 ] || [ -z "$id" ]; then
  if [ $rc -eq 0 ]; then
    # È partita ma non ha stampato l'id che conosco: niente seconda sessione, mostro cosa ha detto.
    printf '%s\n' "$uscita"
    printf 'Volta: la sessione è partita in background, ma non ho letto il suo id. claude agents la elenca.\n' >&2
    exit 0
  fi
  printf 'Volta: la sessione non parte in background (%s). La apro qui, come prima.\n' "$motivo" >&2
  qui_interattiva "$@"
fi

"$bin" attach "$id"
rc=$?
printf 'La sessione %s continua in background: claude attach %s la riapre qui.\n' "$id" "$id" >&2
exit $rc
