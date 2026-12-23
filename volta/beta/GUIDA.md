# Guida di Volta per chi la prova

Volta è la finestra di Arturo: raccoglie le sessioni di Claude Code del tuo Mac, divise per progetto.
Questa è una versione di prova. Alcune parti mancano, e la sezione "Cosa funziona e cosa no" le elenca.

## Prima di installare

Volta chiede queste cose. L'installatore le verifica tutte e, per ogni cosa che manca, scrive il rimedio.

| Cosa serve | Rimedio se manca |
|---|---|
| Un Mac con processore Apple (M1 o successivi) | Nessuno: sugli altri computer questa versione non gira |
| Gli strumenti da riga di comando di Apple | `xcode-select --install` |
| Python 3.8 o successivo | `brew install python` |
| GitHub CLI, con l'accesso al tuo account | `brew install gh`, poi `gh auth login` |
| L'invito al repository `stellakamikaze/volta-beta` | Accetta l'invito che GitHub ti ha mandato per email |
| Claude Code | Installa Claude Code e apri una sessione |
| Il plugin Arturo, versione 0.2.20 o successiva | In Claude Code: `/plugin marketplace add stellakamikaze/arturo`, poi `/plugin install arturo@arturo` |

Dopo aver installato o aggiornato il plugin Arturo, apri Claude Code una volta e chiudilo.
Volta trova Arturo grazie a un file che il plugin scrive all'inizio di ogni sessione.

## Installa

1. Apri il Terminale.
2. Esegui questo comando:

   ```sh
   gh release download --repo stellakamikaze/volta-beta --pattern installa.sh --output - | sh
   ```

3. Se l'installatore scrive `MANCA`, applica il rimedio che trovi sotto ogni riga. Poi esegui di nuovo il comando.
4. Aspetta la riga `VOLTA OK`. Volta si apre da sola.

Se l'installatore si ferma con `MANCA` o con `VOLTA NO`, sul Mac non ha scritto niente.
Puoi eseguire il comando più volte: un'app già installata e le tue scelte restano come sono.

L'installatore mette queste cose sul Mac:

- l'app in `~/Applications/Volta.app`.
- il core di Herdr, il programma che tiene vivi i terminali, se non lo hai già.
- la configurazione di Volta in `~/.config/herdr-app`.
- il comando `volta-beta` in `~/.local/bin`.
- un controllo che ogni ora cerca le versioni nuove.

L'installatore non modifica Claude Code, il plugin Arturo e la configurazione di git.

## Permessi di macOS

**La cartella Documenti.** Di serie i progetti stanno in `~/Progetti`, fuori da Documenti, e macOS non chiede niente.
Questa parte vale solo se tieni i progetti in `~/Documents/ClaudeCode`.
Alla prima apertura macOS chiede se Volta può leggere la cartella Documenti.

AVVISO: rispondi subito Consenti. Finché il dialogo resta aperto, la cartella Documenti è bloccata per tutto il Mac.

macOS fa questa domanda una volta sola. Ogni versione di Volta porta la stessa firma, quindi il permesso resta dopo gli aggiornamenti.

**La cartella Documenti per Herdr Core.** Le schede di Volta girano dentro Herdr Core, il programma che tiene vivi i terminali.
macOS chiede il permesso su Documenti anche per Herdr Core, con un secondo dialogo. Rispondi Consenti anche a questo.
L'installatore fa uscire questa domanda prima di aprire Volta, e poi dice se le schede leggono Documenti.
Se macOS nega il permesso, l'installatore apre il pannello File e cartelle. Per rifare la prova, rilancia l'installatore.

Se una scheda nuova scrive `getcwd: cannot access parent directories: Operation not permitted`, Herdr Core non ha il permesso.
Spesso segue `The current working directory must exist to run brew`: lo scrive il tuo profilo della shell, non Volta.
Per correggere, apri Impostazioni di Sistema > Privacy e sicurezza > File e cartelle, accendi Documenti sotto Herdr Core, poi esegui `volta-beta core`.
Il riavvio serve perché le schede tengono il permesso che Herdr Core aveva all'avvio.
Con schede aperte il comando si ferma e lo dice. Per riavviare lo stesso esegui `volta-beta core --si`, che chiude i programmi delle schede.
Il comando `volta-beta stato` controlla questo permesso nella riga "Documenti dalle schede".

**L'apertura dell'app.** Volta non passa dal controllo di Apple sulle app scaricate.
L'installatore verifica che la firma dell'app sia quella di Volta. Se la firma è un'altra, l'installatore non installa l'app.

AVVISO: installa Volta solo con il comando di questa guida. Una copia scaricata dal browser non si apre, perché macOS la blocca.

## Dove stanno i progetti

Volta cerca i progetti nella cartella `~/Progetti`. Se la cartella manca, l'installatore la crea.
Ogni sottocartella è un progetto. Il comando `volta-beta stato` dice la cartella nella riga "Progetti".

Se hai già i progetti in `~/Documents/ClaudeCode`, l'installatore tiene quella cartella.
In questo caso macOS chiede il permesso su Documenti, come dice la parte "Permessi di macOS".

Se tieni i progetti in un'altra cartella, cambia la voce `base` nel file `~/.config/herdr-app/arturo.json`.
Poi chiudi Volta e riaprila. L'installatore non riscrive una voce `base` che trova già.

## I tasti che Volta prende

Volta gira sopra Herdr e ne cambia tre tasti.

| Tasto | In Volta | In Herdr |
|---|---|---|
| ⌘T | Apre le tessere dei progetti | Apre una scheda nuova |
| ⌘W | Chiude la sessione che hai davanti | Chiude la scheda |
| ⌘N | Scrive un compito nuovo e fa partire una sessione | Crea uno spazio nuovo |

Lo spazio nuovo di Herdr resta nel menu File.

Volta aggiunge anche altri tasti, per esempio ⌘K per la ricerca. L'elenco completo sta in `~/.config/herdr-app/keys.json`.

Se usavi già Herdr e avevi dato un tasto a un altro comando, quel tasto resta tuo.
In questo caso l'installatore scrive una riga che comincia con `tasto` e nomina il tasto che ha lasciato.

## Cosa funziona e cosa no

Funziona:

- l'elenco dei progetti e delle sessioni di questo Mac.
- le tessere dei progetti (⌘T).
- il pannello "Da fare", con i todo di Arturo.
- il compito nuovo (⌘N).
- le note sulla finestra: ⌘⇧N ne scrive una, ⌘⇧E apre l'elenco.
- "Unisci a…" nel menu del progetto e "Cerca doppioni" nella schermata dei progetti. Se non li vedi, aggiorna il plugin Arturo.
- gli aggiornamenti automatici dell'app e del mod, cioè la parte di Volta che disegna la finestra.

Non c'è in questa versione:

- le sessioni di altri computer. Volta mostra solo questo Mac.
- lo spostamento di una sessione da un computer a un altro.
- la riga "Permessi" nell'elenco di tutte le sessioni.
- Windows, Linux e i Mac con processore Intel.

Tre automatismi sono spenti dopo l'installazione: la ripresa automatica di una sessione, il titolo scritto dal modello e la chiusura automatica delle sessioni ferme.
Nel file `~/.config/herdr-app/arturo.json` sono le voci `ripresa`, `compito_modello` e `congedo`.

## Dati d'uso

Volta può mandare a chi la mantiene un riassunto di ogni giorno in cui la usi. Parte solo se dici sì.

Volta te lo chiede una volta, con un avviso. Clicca l'avviso per leggere l'elenco dei dati, poi scegli "Sì, mandali" o "No". Se non rispondi vale il no, e Volta funziona allo stesso modo.

Per cambiare idea:

1. Clicca l'ingranaggio, in fondo alla colonna di sinistra.
2. Clicca "Dati d'uso".
3. Scegli "Spegni e cancella i dati". Volta smette di mandarli e cancella quelli già arrivati al server.

"Fammi vedere cosa parte" mostra il testo esatto di ogni riassunto, anche prima di rispondere.
Cosa contiene, dove va e per quanto resta: [la pagina sulla privacy](https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md#volta).

## Aggiornamenti

Ogni ora Volta cerca una versione nuova nel repository `stellakamikaze/volta-beta`, con l'accesso di GitHub CLI.
Per questo l'accesso `gh auth login` deve restare valido.

- **Il mod.** Volta lo scarica e lo carica da sola, senza chiudersi.
- **L'app.** Volta scarica la versione nuova e la usa dalla prossima apertura.
  Di notte, fra le 2 e le 6, Volta si riavvia da sola nella versione nuova se il Mac è fermo da 30 minuti.
  I terminali restano vivi durante il riavvio.

Se sul Mac il comando `herdr-app` porta già a un altro programma, il riavvio notturno non parte.
In quel caso la versione nuova entra quando riapri Volta.

AVVISO: se Volta mostra l'avviso "Update Volta", non seguirlo. Quell'avviso propone l'installatore di Herdr, che non conosce Volta. Esegui `volta-beta aggiorna`.

## Il comando `volta-beta`

| Comando | Cosa fa |
|---|---|
| `volta-beta stato` | Mostra le versioni dell'app e del mod, l'ultimo scarico e lo stato del controllo orario. |
| `volta-beta aggiorna` | Scarica subito l'ultima versione dell'app e del mod. |
| `volta-beta segnala` | Apre nel browser una segnalazione già compilata con le tue versioni. |
| `volta-beta disinstalla` | Toglie Volta dal Mac. |
| `volta-beta documenti` | Prova se le schede di Volta leggono la cartella Documenti. |
| `volta-beta core` | Riavvia Herdr Core e ripete la prova di Documenti. |

Se il Terminale non trova il comando, scrivi `~/.local/bin/volta-beta` al posto di `volta-beta`.

**Se qualcosa non va.** Esegui `volta-beta stato`. Ogni riga che comincia con `NON VA` descrive un guasto.
L'ultima riga dice cosa fare, di solito `volta-beta aggiorna`. Se il guasto resta, manda una segnalazione.

**Se gli aggiornamenti sono spenti.** Esegui di nuovo il comando della sezione "Installa".
Nessun altro comando riaccende il controllo orario.

**Per mandare una segnalazione.** Esegui `volta-beta segnala` e, se vuoi, scrivi il titolo dopo il comando.
Si apre il browser con le versioni già scritte. Completa il testo e premi Submit.
La segnalazione porta versioni ed esiti. Non porta i percorsi delle tue cartelle e i nomi dei tuoi progetti.

AVVISO: per i problemi di Volta non usare `/segnala` di Arturo. Quel comando apre una segnalazione pubblica.

## Disinstalla

Se hai detto sì ai dati d'uso, prima scegli "Spegni e cancella i dati" in Impostazioni > Dati d'uso. Dopo la disinstallazione Volta non può più cancellarli dal server.

1. Esegui `volta-beta disinstalla`.
2. Scrivi `si` per confermare.

Per saltare la conferma, esegui `volta-beta disinstalla --si`.
Se il comando `volta-beta` non c'è più, esegui `sh ~/.local/share/volta-beta/disinstalla.sh`.

La disinstallazione toglie:

- l'app e i suoi scarichi.
- il controllo orario.
- il comando `volta-beta`, e il comando `volta` se lo ha scritto Volta.
- il collegamento `herdr-app`, solo se porta a Volta.

La disinstallazione lascia Claude Code, il plugin Arturo, il core di Herdr e le tue sessioni.

La configurazione non sparisce: la cartella `~/.config/herdr-app` cambia nome e diventa `~/.config/herdr-app.tolta-<data>`.
Cancella quella cartella quando vuoi.

AVVISO: anche Herdr legge la cartella `~/.config/herdr-app`. Se usi Herdr, dopo la disinstallazione Herdr riparte senza i tuoi tasti e senza le tue scelte. Per riaverli, chiudi Herdr e ridai alla cartella il nome di prima.
