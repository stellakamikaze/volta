#!/bin/bash
# Volta Celeste: installa sul Mac mini i due LaunchAgent del canale, nel dominio della sessione grafica.
#
#   volta-agente.sh            org.stellakamikaze.volta.sync   (volta-sync.sh ogni giorno alle 5:30)
#                              org.stellakamikaze.volta.canale (la cartella del canale su 127.0.0.1:9792)
#   volta-agente.sh --togli    li toglie tutti e due
#
# Il canale esce sulla rete Tailscale con: tailscale serve --bg --set-path /volta http://127.0.0.1:9792
# (il Tailscale dell'App Store non serve cartelle: fa solo da proxy).
# La sincronizzazione pubblica solo build firmate con "Arturo firma locale": prima va creata l'identità.
set -euo pipefail

qui=$(cd "$(dirname "$0")" && pwd)
agenti=${VOLTA_AGENTI:-$HOME/Library/LaunchAgents}
canale=${VOLTA_CANALE:-$HOME/volta-canale}
dominio="gui/$(id -u)"
SYNC=org.stellakamikaze.volta.sync
CANALE=org.stellakamikaze.volta.canale

togli() {
  for etichetta in "$SYNC" "$CANALE"; do
    launchctl bootout "$dominio/$etichetta" 2>/dev/null || true
    rm -f "$agenti/$etichetta.plist"
  done
  echo "VOLTA AGENTE: tolti $SYNC e $CANALE"
}

if [[ ${1:-} == --togli ]]; then togli; exit 0; fi

mkdir -p "$agenti" "$canale/app" "$HOME/Library/Logs"
python3 - "$agenti" "$qui/volta-sync.sh" "$canale" "$HOME/Library/Logs" "$SYNC" "$CANALE" <<'PY'
import plistlib, sys, os
agenti, script, canale, log, sync, servi = sys.argv[1:]
voci = {
    sync: {
        "Label": sync,
        "ProgramArguments": ["/bin/bash", script],
        "StartCalendarInterval": {"Hour": 5, "Minute": 30},
        "StandardOutPath": os.path.join(log, "volta-sync.log"),
        "StandardErrorPath": os.path.join(log, "volta-sync.log"),
        "LowPriorityIO": True,
        "Nice": 10,
    },
    servi: {
        "Label": servi,
        "ProgramArguments": ["/usr/bin/python3", "-m", "http.server", "9792", "--bind", "127.0.0.1", "--directory", canale],
        "KeepAlive": True,
        "RunAtLoad": True,
        "StandardOutPath": os.path.join(log, "volta-canale.log"),
        "StandardErrorPath": os.path.join(log, "volta-canale.log"),
    },
}
for etichetta, dati in voci.items():
    with open(os.path.join(agenti, etichetta + ".plist"), "wb") as f:
        plistlib.dump(dati, f)
PY
for etichetta in "$SYNC" "$CANALE"; do
  launchctl bootout "$dominio/$etichetta" 2>/dev/null || true
  launchctl bootstrap "$dominio" "$agenti/$etichetta.plist"
done
echo "VOLTA AGENTE: $SYNC alle 5:30 e $CANALE su 127.0.0.1:9792 attivi in $dominio"
