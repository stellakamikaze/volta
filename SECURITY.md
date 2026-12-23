# Sicurezza

[English below](#security)

## Come segnalare una vulnerabilità

Segnala le vulnerabilità di Volta in privato, dalla scheda **Security** di questo repository, con **Report a vulnerability**. Non scrivere i dettagli di un attacco in una issue pubblica.

Scrivi la versione di Volta (`herdr-app --version`), il sistema operativo, cosa hai trovato, i passi per riprodurlo e l'impatto. Una prova piccola aiuta. Togli segreti e dati personali dai log.

Volta è un fork di [Herdr](https://github.com/herdrdev/herdr-app). Se il problema sta anche in Herdr senza le modifiche di Volta, segnalalo prima a Herdr, con la loro [procedura](https://github.com/herdrdev/herdr-app/security/advisories/new). Il core (`herdr-core`) è di Herdr: le sue vulnerabilità vanno a [herdr-core](https://github.com/herdrdev/herdr-core).

Riceve correzioni solo l'ultima versione pubblicata.

## Cosa cambia rispetto a Herdr

La nota di Herdr su mod, aggiornamenti e dati in locale vale anche per Volta: [sicurezza e privacy](docs/security.md). Volta cambia questi punti:

- **Telemetria e feedback di Herdr spenti.** Volta non manda resoconti d'uso né feedback a herdr.dev. Gli indirizzi esistono solo se li imposti tu con `HERDR_TELEMETRY_URL` e `HERDR_FEEDBACK_URL`.
- **Dati d'uso di Volta, solo dopo un sì.** Il mod può mandare al server di chi mantiene Volta un riassunto per ogni giorno d'uso, con un numero casuale e valori da elenchi chiusi. Senza un sì non registra e non manda niente. Si spegne e si cancella da Impostazioni > Dati d'uso: [cosa parte](https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md#volta).
- **Il mod di Volta ha il tuo accesso.** Il mod `arturo` è JavaScript di fiducia, come ogni mod di Herdr: lancia programmi, legge file e apre le sessioni di Claude Code sulle macchine collegate.
- **Il mod arriva firmato.** Il controllo orario prende il mod solo da un tag `volta-mod-<N>` firmato con una chiave SSH dell'elenco `arturo/firme/volta.allowed_signers`. Con una firma che non torna il mod resta com'era, e Volta scrive "possibile compromissione" nel piede e in Impostazioni.

---

# Security

## Reporting a vulnerability

Report Volta vulnerabilities privately from the **Security** tab of this repository, with **Report a vulnerability**. Don't post exploit details in a public issue.

Include the Volta version (`herdr-app --version`), OS, what you found, steps to reproduce it, and the impact. A small proof of concept helps. Remove secrets and personal data from logs.

Volta is a fork of [Herdr](https://github.com/herdrdev/herdr-app). If the problem also exists in Herdr without Volta's changes, report it to Herdr first, through their [process](https://github.com/herdrdev/herdr-app/security/advisories/new). The core (`herdr-core`) belongs to Herdr: report its vulnerabilities to [herdr-core](https://github.com/herdrdev/herdr-core).

Only the latest release gets fixes.

## What differs from Herdr

Herdr's note on mods, updates and local data applies to Volta too: [security and privacy](docs/security.md). Volta changes these points:

- **Herdr's telemetry and feedback are off.** Volta sends no usage reports and no feedback to herdr.dev. The endpoints exist only if you set `HERDR_TELEMETRY_URL` and `HERDR_FEEDBACK_URL` yourself.
- **Volta's usage data, only after a yes.** The mod can send the server of whoever maintains Volta one summary per day of use, with a random number and values from fixed lists. Without a yes it records and sends nothing. Turn it off and delete it from Impostazioni > Dati d'uso: [what is sent](https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md#volta) (in Italian).
- **Volta's mod has your access.** The `arturo` mod is trusted JavaScript, like every Herdr mod: it runs programs, reads files and opens Claude Code sessions on connected machines.
- **The mod arrives signed.** The hourly check takes the mod only from a `volta-mod-<N>` tag signed by an SSH key listed in `arturo/firme/volta.allowed_signers`. If the signature doesn't match, the mod stays as it was and Volta shows "possibile compromissione" in the footer and in Settings.
