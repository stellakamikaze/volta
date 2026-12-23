# Product

<!-- impeccable:product-schema 1 -->

<!-- Scritto il 12/11/2026 con `impeccable init` senza intervista: le risposte vengono dalla scheda del
progetto e dal piano di design approvato da chi mantiene Volta.
Le righe marcate (assunzione) aspettano una sua conferma.
Aggiornato il 21/11/2026 dopo il passaggio a Herdr 0.1.16 (#5588): fonti VOLTA.md, Cargo.toml e
arturo/keys.json. -->

## Platform

web

App desktop nativa (GPUI, la base di Herdr) per macOS e Windows. Lo schema conosce solo `web`, `ios`,
`android` e `adaptive`: `web` è il valore più vicino e non carica regole iOS o Android. Le attese
native valgono quelle del Mac: Dock, Finder, ⌘Tab, tasti col ⌘, semafori della finestra.

## Users

- Chi mantiene Volta: un autore, non programmatore. Usa Claude Code come sviluppatore principale e
  tiene aperte molte sessioni insieme, su tre macchine: un portatile Mac, un Mac fisso e un PC Windows.
- Il compito tipico: vedere quali sessioni lavorano, quali aspettano una sua risposta e quali sono ferme, aprirne
  una con un clic o con la tastiera, chiedere una cosa nuova, lasciare una nota sulla finestra.
- Le persone che usano Arturo fuori dallo studio (cinque al 12/11/2026) hanno Arturo come plugin. Dal
  20/11/2026 i tester esterni ricevono Volta dal repo privato `stellakamikaze/volta-beta` (app,
  installatore, copia di `arturo/`, guida) e non vedono questo repo. Il primo tester ha un Mac Apple
  Silicon senza rete privata fra le macchine. (assunzione) Per loro vale lo stesso compito, con una sola macchina.

## Product Purpose

Volta è la finestra di Arturo, una configurazione di Claude Code in italiano. È una
fork di Herdr che raccoglie in un solo elenco le sessioni di Claude Code di tutte le macchine e le apre
in un terminale. Successo: chi la usa trova in pochi secondi la sessione che gli serve e capisce da lontano
chi aspetta una sua risposta, senza aprire i Terminali delle altre macchine.

## Positioning

Un solo elenco per le sessioni di più macchine, raggruppate per progetto o per macchina, legato ai
progetti, ai task e alle note di Arturo. Le sessioni restano vive sulla loro macchina: la finestra
le aggancia, non le sposta.

## Operating Context

- Si usa tutto il giorno, spesso a schermo intero su un portatile, a fianco di Firefox e dei documenti.
- Le richieste partono da `/inizio <progetto>` e chiudono con `/fine`. Le sessioni ruotano da sole a
  ogni compito chiuso.
- Note sulla finestra: ⌘⇧N scatta la finestra e lascia a Claude una richiesta su un punto preciso.
- Direttore (già Orchestratore, ⌘J sul Mac e Ctrl+Shift+J su Windows dal 22/11/2026; dal 20/11/2026): tutte le sessioni per stato, in cima quelle che aspettano
  la persona. ⌘N apre un compito nuovo nel progetto che Volta propone.
- Progetti (⌘T): "Unisci a…" unisce due progetti doppioni con un'anteprima prima del sì, e "Cerca
  doppioni" (dal 21/11/2026) propone le coppie da unire.
- Lingua dell'interfaccia: italiano.

## Capabilities and Constraints

- Il mod `arturo` (JavaScript in `arturo/mods/arturo/`) disegna colonna di sinistra, testata, Da fare,
  stato, benvenuto e note. Layout in `arturo/layouts/arturo.json`, temi `arturo` (notte) e
  `arturo-carta` (chiaro) in `arturo/themes/`.
- Il terminale si cambia solo con tema, font, `font_size`, `terminal_padding`, `terminal_opacity`,
  interlinea (`terminal_line_height`, 1,2 di partenza), contrasto minimo (`minimum_contrast`, 4,5 di
  partenza) e la cornice del riquadro. Lampeggio del cursore e barra di scorrimento stanno nel Rust di
  Herdr: il design non li tocca senza una patch della fork.
- Nei mod un'immagine si legge solo da dentro `~/.config/herdr-app`, fino a 16 MiB.
- La fork segue i tag di Herdr: oggi parte da Herdr 0.1.16, e la versione di Volta è quella del tag.
  Ogni patch al Rust aumenta i conflitti di `volta-sync.sh`. La telemetria di Herdr è spenta.
  Volta ha dati d'uso suoi, che partono solo dopo un sì (`volta_telemetria.py`).
- Il mod arriva da solo sulle macchine con `volta_mod.py` (ogni ora e all'apertura). Dal 21/11/2026
  l'app e il mod riconoscono la build dall'impronta del certificato di Volta: un pacchetto firmato
  con un altro certificato non si installa (piano della firma in corso, #6244).
- L'app scrive i suoi log in `~/Library/Logs/Volta/volta.log`, e `volta diagnosi` prepara un pacchetto
  senza segreti.
- Il repository di Arturo è pubblico: niente nomi privati, cifre o immagini dei progetti di chi lo usa.
  Nel codice di `arturo/` niente nomi di macchina né di persona: la copia in Arturo li boccia.

## Brand Commitments

- Nome: Volta, "la finestra di Arturo" (Volta Celeste fino al 12/11/2026). Herdr compare
  solo come "core di Volta". Il nome viene dalla volta del cielo: lo sfondo
  dell'area di lavoro è una volta stellata (`arturo/mods/arturo/img/volta.svg`).
- Icona: il disegno fatto con Codex resta (scelta del 12/11/2026). Deve apparire giusta nel
  Dock, nel Finder e in ⌘Tab come un'icona del Mac.
- Font: Atkinson Hyperlegible Mono e Next, Archivo SemiBold per il marchio (`arturo/mods/arturo/fonts/`,
  licenza OFL).
- Testi: italiano semplice, frasi corte, virgolette dritte.

## Evidence on Hand

- Note sulla finestra con screenshot, scritte da chi mantiene Volta (le due di design dell'11/11:
  terminale e impaginazione). Stanno fuori dal repository.
- Pagina pubblica della finestra: sito di Arturo, `/finestra/`.
- Nessuna testimonianza o misura d'uso: non inventarle.

## Product Principles

1. Lo stato delle sessioni si legge da lontano: chi lavora, chi aspetta una risposta, chi è fermo.
2. La tastiera arriva ovunque arriva il mouse.
3. Il terminale resta il centro: tutto il resto gli sta attorno e non lo copre.
4. Una sola finestra per tutte le macchine, senza chiedere su quale macchina sta una sessione.
5. Restare vicini a Herdr: un cambio che si fa nel mod o nel tema vince su una patch al Rust.

## Accessibility & Inclusion

- (assunzione) Testo del terminale e delle etichette leggibile a 4,5:1 sul suo fondo, in tutti e due i
  temi. I font Atkinson Hyperlegible sono scelti per la leggibilità.
- Il tema chiaro "carta" è una richiesta reale: ogni colore va provato in tutti e due i temi.
