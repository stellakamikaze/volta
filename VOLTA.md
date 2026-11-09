# Volta Celeste

Volta Celeste è la finestra di Arturo: una versione di [Herdr](https://github.com/herdrdev/herdr-app)
che mostra e apre le sessioni di Claude Code di tutte le macchine. Basata su Herdr, Apache 2.0.

## Come è fatta

- Ramo `volta`: l'ultimo tag di Herdr (`upstream`) più una serie corta di patch, una per tema
  (nome e icona, canale di aggiornamento, firma locale, NOTICE). L'elenco sta in `NOTICE`.
- Restano di Herdr, per compatibilità: la CLI `herdr-app`, `herdr-core` e `hc`, `~/.config/herdr-app`,
  l'API dei mod e i layout. `volta` è un alias di `herdr-app`.
- Versione: la stessa del tag di Herdr da cui parte (`herdr-app --version`).

## Build e aggiornamenti (Mac mini, `amaltea`)

- `volta/volta-sync.sh`: se Herdr ha un tag nuovo, rebase del ramo `volta`, build con
  `scripts/package`, controllo dei mod, pubblicazione di pacchetto e `app/latest.json` nel canale.
  Se il rebase va in conflitto, la versione resta quella di prima e lo script lo dice.
- Canale: `https://amaltea.tail29c508.ts.net/volta`, solo sulla rete Tailscale
  (`VOLTA_RELEASES_URL` lo cambia al build o a runtime).
- Firma: identità "Arturo firma locale" del portachiavi (`firma-locale.sh` del ramo `herdr` di Arturo);
  `VOLTA_FIRMA=adhoc` firma ad hoc.
