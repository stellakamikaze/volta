# Volta, versione di prova

Volta è la finestra di Arturo: raccoglie le sessioni di Claude Code del tuo Mac, divise per progetto.
Questo repository porta l'installatore, le versioni dell'app e la guida per chi la prova.

## Cosa serve

- Un Mac con processore Apple (M1 o successivi).
- Claude Code, con il plugin Arturo 0.2.20 o successivo.
- GitHub CLI, con l'accesso al tuo account: `gh auth login`.

## Installa

Apri il Terminale ed esegui questo comando:

```sh
gh release download --repo stellakamikaze/volta-beta --pattern installa.sh --output - | sh
```

L'installatore verifica cosa manca sul Mac e scrive il rimedio. Se manca qualcosa, non installa niente.
I progetti stanno in `~/Progetti`, una sottocartella per progetto.
Se li tieni già in `~/Documents/ClaudeCode`, macOS chiede l'accesso alla cartella Documenti: rispondi subito Consenti.

## Dopo l'installazione

| Comando | Cosa fa |
|---|---|
| `volta-beta stato` | Mostra cosa è installato e se gli aggiornamenti girano. |
| `volta-beta aggiorna` | Scarica subito l'ultima versione. |
| `volta-beta segnala` | Apre una segnalazione già compilata nel browser. |
| `volta-beta disinstalla` | Toglie Volta dal Mac. |
| `volta-beta documenti` | Prova se le schede di Volta leggono la cartella Documenti. |
| `volta-beta core` | Riavvia Herdr Core e ripete la prova di Documenti. |

Volta si aggiorna da sola ogni ora.

## Guida

La guida completa sta in [GUIDA.md](GUIDA.md): permessi di macOS, tasti, cosa funziona e cosa no, aggiornamenti, disinstallazione.

## Segnalazioni

Esegui `volta-beta segnala`, oppure apri una segnalazione nella scheda Issues di questo repository.
