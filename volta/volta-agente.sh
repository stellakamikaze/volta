#!/bin/bash
# Volta: installa sul Mac che pubblica i tre LaunchAgent del canale, nel dominio della sessione grafica.
#
#   volta-agente.sh            org.stellakamikaze.volta.sync   (volta-sync.sh ogni giorno alle 5:30)
#                              org.stellakamikaze.volta.canale (la cartella del canale su 127.0.0.1:9792)
#                              org.stellakamikaze.volta.beta   (pubblica-beta.py ogni giorno alle 6:30: porta
#                                                              build e mod nel repository dei tester, #6217)
#   volta-agente.sh --togli    li toglie tutti e tre
#
# Il canale esce sulla rete Tailscale con: tailscale serve --bg --set-path /volta http://127.0.0.1:9792
# (il Tailscale dell'App Store non serve cartelle: fa solo da proxy).
# La sincronizzazione pubblica solo build firmate con "Arturo firma locale": prima va creata l'identità.
# La pubblicazione per i tester gira dentro sandbox-exec con Documenti, Scrivania e Download negati, come
# volta-sync.sh: un dialogo dei permessi aperto di notte bloccherebbe Documenti per tutta la macchina.
set -euo pipefail

qui=$(cd "$(dirname "$0")" && pwd)
agenti=${VOLTA_AGENTI:-$HOME/Library/LaunchAgents}
canale=${VOLTA_CANALE:-$HOME/volta-canale}
dominio="gui/$(id -u)"
SYNC=org.stellakamikaze.volta.sync
CANALE=org.stellakamikaze.volta.canale
BETA=org.stellakamikaze.volta.beta

togli() {
  for etichetta in "$SYNC" "$CANALE" "$BETA"; do
    launchctl bootout "$dominio/$etichetta" 2>/dev/null || true
    rm -f "$agenti/$etichetta.plist"
  done
  echo "VOLTA AGENTE: tolti $SYNC, $CANALE e $BETA"
}

if [[ ${1:-} == --togli ]]; then togli; exit 0; fi

mkdir -p "$agenti" "$canale/app" "$HOME/Library/Logs"
python3 - "$agenti" "$qui/volta-sync.sh" "$canale" "$HOME/Library/Logs" "$SYNC" "$CANALE" "$BETA" "$qui/pubblica-beta.py" <<'PY'
import plistlib, sys, os
agenti, script, canale, log, sync, servi, beta, pubblica = sys.argv[1:]
# la sandbox confronta i percorsi reali: la casa com'è scritta e la casa risolta
case = sorted({os.path.expanduser("~"), os.path.realpath(os.path.expanduser("~"))})
negati = " ".join('(subpath "%s/%s")' % (c, x) for c in case for x in ("Documents", "Desktop", "Downloads"))
profilo = "(version 1)(allow default)(deny file-read* file-write* %s)" % negati
voci = {
    sync: {
        "Label": sync,
        "ProgramArguments": ["/bin/bash", script],
        "StartCalendarInterval": {"Hour": 5, "Minute": 30},
        "StandardOutPath": os.path.join(log, "volta-sync.log"),
        "StandardErrorPath": os.path.join(log, "volta-sync.log"),
        # la stessa cartella che servi pubblica: senza, il sync scriverebbe sempre in ~/volta-canale
        "EnvironmentVariables": {"VOLTA_CANALE": canale},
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
    beta: {
        "Label": beta,
        "ProgramArguments": ["/usr/bin/sandbox-exec", "-p", profilo, "/usr/bin/python3", pubblica],
        "StartCalendarInterval": {"Hour": 6, "Minute": 30},
        "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                                 "VOLTA_CANALE": canale},
        "StandardOutPath": os.path.join(log, "volta-beta.log"),
        "StandardErrorPath": os.path.join(log, "volta-beta.log"),
        "LowPriorityIO": True,
        "Nice": 10,
    },
}
for etichetta, dati in voci.items():
    with open(os.path.join(agenti, etichetta + ".plist"), "wb") as f:
        plistlib.dump(dati, f)
PY
for etichetta in "$SYNC" "$CANALE" "$BETA"; do
  launchctl bootout "$dominio/$etichetta" 2>/dev/null || true
  launchctl bootstrap "$dominio" "$agenti/$etichetta.plist"
done
echo "VOLTA AGENTE: $SYNC alle 5:30, $CANALE su 127.0.0.1:9792 e $BETA alle 6:30 attivi in $dominio"
