# Volta

[English](README.en.md) · [Sito](https://volta.stellakamikaze.org)

Volta è una finestra per chi tiene aperte molte sessioni di Claude Code. Le raccoglie in un solo elenco, diviso per progetto, e le apre in un terminale con un clic o dalla tastiera. Così capisci da lontano quali sessioni stanno lavorando e quali aspettano una tua risposta, senza aprirle una per una.

Volta è un fork di [Herdr](https://github.com/herdrdev/herdr-app), di Ogulcan Celik e contributori, con licenza Apache 2.0. Il codice e il design di Herdr restano dei suoi autori, e il core che tiene vivi i terminali è ancora il loro; le modifiche di Volta sono elencate in [NOTICE](NOTICE).

È una beta e cambia spesso: chi la mantiene la usa ogni giorno.

![La finestra di Volta: a sinistra i progetti divisi in reparti con le loro sessioni, al centro una sessione di Claude Code che corregge un capitolo, a destra le cose da fare del progetto](docs/img/finestra.png)

## Com'è fatta

Nelle schermate i progetti, le sessioni e i testi sono inventati. Le cose da fare, i reparti e il pannello di destra arrivano con [Arturo](#con-arturo).

**Il Direttore (⌘J)** mette in fila le sessioni che aspettano una tua risposta. Rispondi da lì, senza aprirle: sotto ogni domanda trovi le scelte, con quella consigliata per prima.

![Il Direttore: quattro sessioni aspettano, e quella aperta propone due preventivi con la risposta consigliata](docs/img/direttore-scelta.png)

Quando una sessione chiede un permesso, leggi il comando intero e il motivo per cui si è fermata, poi approvi o neghi.

![Il Direttore con un permesso: il comando che cancella una cartella, il motivo e i pulsanti Approva e Nega](docs/img/direttore-permesso.png)

**Una nuova richiesta (⌘N)** parte da una frase. Volta propone il progetto dalle parole che scrivi, e la sessione nasce senza toglierti da dove sei.

![La finestra Nuova richiesta: una frase scritta e il progetto proposto dal testo](docs/img/nuova-richiesta.png)

**Tutti i progetti (⌘T)** stanno in una schermata sola, e ognuno dice se aspetta te.

![La schermata Progetti con sei tessere, ognuna con quello che aspetta](docs/img/progetti.png)

**Le schede** sono elenchi che Claude ti prepara accanto alla sessione. Segni una scelta per riga, aggiungi un commento se serve, e mandi tutto insieme.

![Una scheda con diciotto foto: per ognuna la proposta di Claude, e sotto la riga scelta il suo perché](docs/img/scheda.png)

**Il tema chiaro** ha le stesse parti di quello scuro.

![La stessa finestra col tema chiaro](docs/img/tema-chiaro.png)

## Cosa serve

- Un Mac con processore Apple (M1 o successivi). Windows e i Mac Intel per ora non hanno una versione pubblica;
- gli strumenti da riga di comando di Apple, che portano git e python3: `xcode-select --install`;
- Python 3.8 o successivo;
- [Claude Code](https://claude.com/claude-code).

Un account GitHub e `gh` non servono.

## Installazione

Nel Terminale:

```sh
curl -fsSL https://github.com/stellakamikaze/volta/releases/latest/download/install.sh | sh
```

L'installatore controlla prima i prerequisiti: se ne manca qualcuno li elenca tutti insieme, ognuno col suo rimedio, e si ferma senza installare niente. Poi scarica l'app, controlla sha256 e la firma col certificato di Volta, e la mette in `~/Applications/Volta.app`. Se il core di Herdr non c'è, installa anche quello da `releases.herdr.dev`, il sito di Herdr: lì ci si fida degli autori di Herdr, perché Volta non controlla quella firma. Poi installa il mod di Volta e apre la finestra. I progetti stanno in `~/Progetti`, una sottocartella per progetto, a meno che tu non abbia già scelto un'altra cartella.

Il comando si può rilanciare quando vuoi, perché l'app già installata e le tue scelte restano dove sono. I messaggi sono in italiano se il sistema è in italiano, altrimenti in inglese.

## La prima apertura

Volta non ha una firma di Apple, quindi macOS la tratta come un'app sconosciuta. L'installatore toglie la quarantena all'app che scarica, e così si apre da sola. Se invece scarichi il pacchetto a mano dalle Releases e macOS non lo apre, ci sono due strade:

- Impostazioni di Sistema > Privacy e sicurezza > Apri comunque;
- nel Terminale, `xattr -dr com.apple.quarantine ~/Applications/Volta.app`.

### La prima sessione

Volta fa nascere le sessioni nella cartella dei progetti (`~/Progetti`), e Claude Code ci lavora solo se ti fidi di quella cartella. La domanda la fa solo Claude aperto a mano, quindi la prima volta nel Terminale:

```sh
cd ~/Progetti && claude
```

Scegli "Yes, I trust this folder" (la risposta di serie è "No, exit"), poi esci con `/exit`. Se salti questo passo, Volta te lo ricorda alla prima Nuova richiesta.

## Aggiornamenti

L'app scarica da sola le versioni nuove dalle [Releases](https://github.com/stellakamikaze/volta/releases) di questo repository. Il mod, cioè la colonna di sinistra con sessioni e progetti, i pannelli e i tasti, si aggiorna ogni ora dai tag `volta-mod-<N>` firmati dello stesso repository; un mod senza una firma valida non si installa.

## Con Arturo

Da sola, Volta mostra le tue sessioni di Claude Code. [Arturo](https://github.com/stellakamikaze/arturo) è una configurazione di Claude Code in italiano, e dentro Volta aggiunge i progetti, le cose da fare e le note sulla finestra. Si installa da Claude Code:

```
/plugin marketplace add stellakamikaze/arturo
/plugin install arturo@arturo
```

## Telemetria

La telemetria di Herdr in Volta è spenta: niente arriva a telemetry.herdr.dev, nemmeno dalle build di rilascio.

Volta ha però dati d'uso suoi, e partono solo dopo un tuo sì. Te lo chiede una volta, con un avviso; se non rispondi vale il no, e Volta funziona allo stesso modo.

- **Cosa parte.** Un riassunto per ogni giorno finito in cui usi Volta: un numero casuale, il giorno, le versioni dell'app e del mod, il sistema, se sul computer c'è Arturo e se manda i suoi dati, quanti gesti fai (in fasce) e quali parti usi, da un elenco di dodici. Mai i testi, né i nomi di progetti, sessioni, file o computer.
- **Dove va.** Sul server di chi mantiene Volta e Arturo, ospitato da Cloudflare, per 12 mesi.
- **Come lo vedi, lo spegni e lo cancelli.** Apri Impostazioni con l'ingranaggio in fondo alla colonna di sinistra, poi "Dati d'uso". "Fammi vedere cosa parte" mostra il testo esatto. "Spegni e cancella i dati" ferma l'invio e cancella dal server ciò che è già arrivato. Con `VOLTA_TELEMETRIA=0` o `DO_NOT_TRACK=1` non parte niente.

Il numero casuale resta lo stesso, quindi non sono dati anonimi. La pagina completa: [privacy](https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md#volta).

## Disinstallazione

Se hai detto sì ai dati d'uso, prima premi "Spegni e cancella i dati" in Impostazioni > Dati d'uso: dopo la disinstallazione Volta non può più cancellarli dal server.

```sh
python3 ~/.config/herdr-app/volta_mod.py disattiva
rm -rf ~/Applications/Volta.app ~/Applications/Volta.app.new.noindex ~/Applications/Volta.app.old.noindex ~/Applications/Volta.app.new.json.noindex ~/.cache/volta
```

Il primo comando spegne il controllo orario del mod, il secondo toglie l'app, le copie lasciate dagli aggiornamenti e la cache. Se `~/.local/bin/herdr-app` porta a Volta, toglilo con `rm ~/.local/bin/herdr-app`. Se `~/.local/bin/volta` è il comando di Volta (la seconda riga nomina `volta_mod.py`), toglilo con `rm ~/.local/bin/volta`. La configurazione in `~/.config/herdr-app` resta, perché è la stessa cartella di Herdr; restano anche Claude Code, Arturo e il core di Herdr (`hc`).

## Licenza

Apache 2.0, come Herdr: [LICENSE](LICENSE) e [NOTICE](NOTICE). Le licenze dei componenti di terzi stanno in [THIRD-PARTY-NOTICES](THIRD-PARTY-NOTICES).
