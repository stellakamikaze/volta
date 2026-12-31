#!/bin/sh
# Toglie Volta dal Mac di un tester (#6217). Lo lancia `volta-beta disinstalla`, o a mano:
#
#   sh ~/.local/share/volta-beta/disinstalla.sh
#
# Toglie: ~/Applications/Volta.app, il controllo orario (LaunchAgent org.stellakamikaze.volta.mod e, dal
# 24/11/2026, org.stellakamikaze.volta.core), la
# cartella ~/.cache/volta, i registri in ~/Library/Logs, i collegamenti volta-beta e herdr-app (questo solo se
# porta a Volta), il comando volta (solo se lo ha scritto Volta) e ~/.local/share/volta-beta. La configurazione non si cancella: ~/.config/herdr-app
# diventa ~/.config/herdr-app.tolta-<data>, con dentro tasti, layout e scelte.
# Lascia: Claude Code, il plugin Arturo, il core di Herdr (hc) e le sessioni di Claude.
#
# Senza --si chiede conferma, e senza un terminale da cui leggerla non toglie niente.
# Per il banco: le variabili di volta_mod.py (VOLTA_AGENTE_PROVA, VOLTA_NO_AGENTE).
set -eu

say() { printf '%s\n' "$*"; }

[ -n "${HOME:-}" ] && [ "$HOME" != / ] || { say "VOLTA ERRORE: non trovo la tua cartella personale."; exit 1; }
unset HERDR_APP_HOME VOLTA_CACHE 2>/dev/null || true
app_home=$HOME/.config/herdr-app
app=$HOME/Applications/Volta.app
eseguibile=$app/Contents/MacOS/Volta
etichetta=org.stellakamikaze.volta.mod

si=0
for a in "$@"; do [ "$a" = --si ] && si=1; done
if [ "$si" != 1 ]; then
  if [ ! -t 0 ]; then
    say "VOLTA: non ho tolto niente. Per togliere Volta senza domande: sh \"$0\" --si"
    exit 1
  fi
  printf 'Tolgo Volta da questo Mac. La configurazione resta in una cartella a parte. Scrivi si per continuare: '
  read -r risposta || risposta=""
  case "$risposta" in
    si | sì | SI | Si) ;;
    *) say "VOLTA: non ho tolto niente."; exit 1 ;;
  esac
fi

# 1. L'app si chiude, se è aperta: i terminali restano vivi nel core.
if [ -x "$eseguibile" ]; then
  "$eseguibile" do app.quit >/dev/null 2>&1 </dev/null || true
fi

# 2. Il controllo orario. Lo toglie volta_mod.py; senza lo script, launchctl e il file.
py=""
if python3 -c 'import sys' >/dev/null 2>&1; then py=python3; fi
if [ -n "$py" ] && [ -f "$app_home/volta_mod.py" ] && "$py" "$app_home/volta_mod.py" disattiva >/dev/null 2>&1 </dev/null; then :
elif [ -z "${VOLTA_AGENTE_PROVA:-}" ] && [ -z "${VOLTA_NO_AGENTE:-}" ]; then
  for e in "$etichetta" org.stellakamikaze.volta.core; do
    launchctl bootout "gui/$(id -u)/$e" >/dev/null 2>&1 || true
    rm -f "$HOME/Library/LaunchAgents/$e.plist"
  done
fi

# 3. L'app, con ciò che Volta le scrive accanto: la versione scaricata, la sua ricevuta e quella di prima (beside in
# src/update.rs), le cartelle di lavoro degli installatori. Un Volta.app.zip o .backup è della persona e resta (#8042).
tolti=""
if [ -d "$app" ]; then rm -rf "$app"; tolti="$tolti l'app,"; fi
for resto in "$app.new.noindex" "$app.new.json.noindex" "$app.old.noindex" "$app.installa.noindex" "$app.scarico.noindex"; do
  if [ -e "$resto" ]; then rm -rf "$resto"; fi
done

# 4. Collegamenti: herdr-app solo se porta a Volta.
collegamento=$HOME/.local/bin/herdr-app
if [ -L "$collegamento" ] && [ "$(readlink "$collegamento")" = "$eseguibile" ]; then rm -f "$collegamento"; fi
rm -f "$HOME/.local/bin/volta-beta"
# Il comando volta chiama volta_mod.py, che fra poco cambia cartella. Uno di un altro programma (Volta.js) resta:
# il segno è SEGNO_COMANDO di volta_mod.py.
segno_comando='# volta: lanciatore scritto da volta_mod.py'
if grep -qF "$segno_comando" "$HOME/.local/bin/volta" 2>/dev/null; then rm -f "$HOME/.local/bin/volta"; fi

# 5. Cache, registro, file del comando.
if [ -d "$HOME/.cache/volta" ]; then rm -rf "$HOME/.cache/volta"; tolti="$tolti gli scarichi,"; fi
rm -f "$HOME/Library/Logs/volta-mod.log" "$HOME/Library/Logs/volta-mod.1.log" "$HOME/Library/Logs/volta-mod.2.log" \
  "$HOME/Library/Logs/volta-mod.3.log" "$HOME/Library/Logs/volta-core.log"

# 6. La configurazione si sposta, non si cancella.
dove=""
if [ -d "$app_home" ]; then
  dove=$app_home.tolta-$(date +%Y%m%d-%H%M%S)
  mv "$app_home" "$dove"
fi

# Per ultima la cartella da cui gira questo script.
rm -rf "$HOME/.local/share/volta-beta"

say "VOLTA TOLTA:${tolti:- niente da togliere,} il controllo orario e il comando volta-beta."
[ -z "$dove" ] || say "La configurazione sta in $dove: cancellala quando vuoi."
say "Claude Code, Arturo e il core di Herdr restano com'erano."
