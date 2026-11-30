# Contribuire

[English below](#contributing)

Volta è un fork di [Herdr](https://github.com/herdrdev/herdr-app): l'ultimo tag di Herdr più una serie corta di modifiche, una per tema. Quasi tutto ciò che Volta aggiunge sta nel mod `arturo`, nella cartella `arturo/`.

## Dove va una segnalazione

- **Un difetto di Volta** (il mod, la finestra, l'installatore, gli aggiornamenti): apri una issue qui.
- **Un difetto di Herdr** che c'è anche senza Volta: segnalalo a [Herdr](https://github.com/herdrdev/herdr-app/issues), con le loro [regole](https://github.com/herdrdev/herdr-app/blob/master/CONTRIBUTING.md).
- **Una vulnerabilità**: segui [SECURITY.md](SECURITY.md), mai una issue pubblica.

Nella issue scrivi la versione (`herdr-app --version`), il sistema operativo, cosa hai fatto, cosa ti aspettavi e cosa è successo.

## Codice

- Per una modifica grande apri prima una issue. Tieni le pull request piccole e su un tema solo.
- Una funzione nuova va nel mod `arturo/`, se un mod la può fare. Il codice Rust di Herdr si tocca solo per ciò che un mod non può fare.
- Ogni file Rust cambiato rispetto al tag di Herdr va nell'elenco di `NOTICE`. Lo chiede la licenza Apache 2.0, e la pubblicazione si ferma se l'elenco non torna.
- Lancia i banchi prima della pull request: `python3 volta/test_herdr.py` per il mod, e gli altri `volta/test-*.py` e `bash volta/test-volta-sync.sh` per ciò che tocchi. Per il Rust: `cargo test --locked`.
- Un test nuovo deve poter fallire: rompi il codice che sorveglia e controlla che diventi rosso.
- Nel codice e nei commenti non vanno nomi di persone, di macchine o di indirizzi privati.

Come è fatto Volta: [VOLTA.md](VOLTA.md).

---

# Contributing

Volta is a fork of [Herdr](https://github.com/herdrdev/herdr-app): Herdr's latest tag plus a short series of changes, one per topic. Almost everything Volta adds lives in the `arturo` mod, in the `arturo/` folder.

## Where a report goes

- **A Volta bug** (the mod, the window, the installer, updates): open an issue here.
- **A Herdr bug** that also happens without Volta: report it to [Herdr](https://github.com/herdrdev/herdr-app/issues), following their [guidelines](https://github.com/herdrdev/herdr-app/blob/master/CONTRIBUTING.md).
- **A vulnerability**: follow [SECURITY.md](SECURITY.md), never a public issue.

In the issue, include the version (`herdr-app --version`), the OS, what you did, what you expected and what happened.

## Code

- Discuss bigger changes in an issue first. Keep pull requests small and on one topic.
- A new feature goes in the `arturo/` mod if a mod can do it. Herdr's Rust code changes only for what a mod cannot do.
- Every Rust file changed from Herdr's tag goes in the list in `NOTICE`. The Apache 2.0 license requires it, and publishing stops when the list doesn't match.
- Run the test suites before opening a pull request: `python3 volta/test_herdr.py` for the mod, plus the other `volta/test-*.py` and `bash volta/test-volta-sync.sh` for what you touch. For Rust: `cargo test --locked`.
- A new test must be able to fail: break the code it guards and check that it turns red.
- Code and comments carry no names of people, machines or private addresses.

How Volta is built: [VOLTA.md](VOLTA.md) (in Italian).
