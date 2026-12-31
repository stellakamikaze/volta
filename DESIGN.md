---
name: Volta
description: La finestra di Arturo. Le sessioni di Claude Code di tutte le macchine in un elenco, attorno a un terminale.
colors:
  accent: "#8cc2ff"
  accent-foreground: "#0b0d10"
  ring: "#8cc2ff"
  working: "#8cc2ff"
  blocked: "#f2a24a"
  done: "#7fd39b"
  idle: "#6b7684"
  danger: "#ff9a8a"
  background: "#0a111c"
  terminal-foreground: "#e2eaf4"
  cursor: "#f2a24a"
  selection: "#1f4478"
  canvas: "#05080c"
  chrome: "#10151c"
  popover: "#151b23"
  raised: "#1b2430"
  selected: "#132036"
  hover: "#ffffff0f"
  border: "#1b2c44"
  input: "#3a4553"
  foreground: "#e8ecf1"
  muted: "#9ba5b1"
  dim: "#8792a0"
  carta-accent: "#0a58ee"
  carta-accent-foreground: "#ffffff"
  carta-ring: "#0a58ee"
  carta-working: "#0a58ee"
  carta-blocked: "#a35200"
  carta-done: "#1e7843"
  carta-idle: "#7b838d"
  carta-danger: "#b8301d"
  carta-background: "#fbfbfa"
  carta-terminal-foreground: "#2a2e35"
  carta-cursor: "#e8892b"
  carta-selection: "#d7ebff"
  carta-canvas: "#ebebe8"
  carta-chrome: "#f5f5f3"
  carta-popover: "#fbfbfa"
  carta-raised: "#f2f2f1"
  carta-selected: "#e3efff"
  carta-hover: "#0000000c"
  carta-border: "#d6d8d4"
  carta-input: "#00000026"
  carta-foreground: "#1b1b1e"
  carta-muted: "#57575a"
  carta-dim: "#656568"
typography:
  titolo:
    fontFamily: "Arturo Archivo"
    fontSize: "20px"
    fontWeight: 600
  testata:
    fontFamily: "Arturo Archivo"
    fontSize: "16px"
    fontWeight: 600
  riga:
    fontFamily: "Atkinson Hyperlegible Next"
    fontSize: "14px"
    fontWeight: 400
  corpo:
    fontFamily: "Atkinson Hyperlegible Next"
    fontSize: "13.5px"
    fontWeight: 400
  etichetta:
    fontFamily: "Atkinson Hyperlegible Next"
    fontSize: "12.5px"
    fontWeight: 400
  nota:
    fontFamily: "Atkinson Hyperlegible Next"
    fontSize: "11.5px"
    fontWeight: 400
  terminale:
    fontFamily: "Atkinson Hyperlegible Mono"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.15
rounded:
  controllo: "6px"
  riga: "8px"
  riquadro: "10px"
  full: "9999px"
spacing:
  xs: "2px"
  s: "4px"
  m: "8px"
  l: "12px"
  xl: "16px"
  xxl: "24px"
  margine: "12px"
components:
  pulsante-grande:
    textColor: "{colors.foreground}"
    typography: "{typography.corpo}"
    rounded: "{rounded.riga}"
    padding: "0 12px"
    height: "36px"
  pulsante-grande-forte:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-foreground}"
    typography: "{typography.corpo}"
    rounded: "{rounded.riga}"
    padding: "0 12px"
    height: "36px"
  pulsante-grande-hover:
    backgroundColor: "{colors.hover}"
  pulsante-piccolo:
    textColor: "{colors.foreground}"
    typography: "{typography.etichetta}"
    rounded: "{rounded.controllo}"
    padding: "0 10px"
    height: "28px"
  pulsante-icona:
    textColor: "{colors.muted}"
    rounded: "{rounded.riga}"
    size: "36px"
  pulsante-icona-piccolo:
    textColor: "{colors.muted}"
    rounded: "{rounded.riga}"
    size: "28px"
  campo-cerca:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.muted}"
    typography: "{typography.corpo}"
    rounded: "{rounded.riga}"
    padding: "0 12px"
    height: "36px"
  campo-cerca-attivo:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.foreground}"
    typography: "{typography.riga}"
    rounded: "{rounded.riga}"
    padding: "0 12px"
    height: "36px"
  riga-sessione:
    textColor: "{colors.foreground}"
    typography: "{typography.riga}"
    rounded: "{rounded.riga}"
    padding: "8px"
  riga-sessione-scelta:
    backgroundColor: "{colors.selected}"
  tessera:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    typography: "{typography.riga}"
    rounded: "{rounded.riquadro}"
    width: "190px"
  scheda-aperta:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    typography: "{typography.etichetta}"
    rounded: "{rounded.riga}"
    height: "32px"
  scheda:
    textColor: "{colors.muted}"
    typography: "{typography.etichetta}"
    rounded: "{rounded.riga}"
    height: "32px"
  riquadro-pannello:
    backgroundColor: "{colors.chrome}"
    rounded: "{rounded.riquadro}"
---

# Design System: Volta

## Overview

**Creative North Star: "L'osservatorio"**

Volta è una sala di osservazione notturna. Il terminale è il telescopio: sta al centro, in un riquadro arrotondato con la sua cornice, sopra un fondo di cielo stellato (`arturo/mods/arturo/img/volta.svg`, sfondo di `work-body` in `arturo/layouts/arturo.json`). Attorno al riquadro gli strumenti restano scuri e quieti: la colonna di sinistra, la testata, la fila delle schede, il pannello Da fare e la barra di stato stanno tutti sul fondo `chrome`. Il nome "Osservatorio" è il nome di lavoro del tema scuro: nel codice il tema si chiama `arturo`.

La densità è quella di uno strumento da usare tutto il giorno. Il testo va da 11,5 a 20 px, le righe sono strette e ogni cosa sta su una scala a base 4 (`arturo/mods/arturo/misure.js`). Il colore porta lo stato delle sessioni, non la decorazione: blu per chi lavora, arancio per chi aspetta, verde per chi ha finito, grigio per chi è fermo. I segni di stato sono fermi (dal 13/11/2026): la stella su chi lavora, il pallino sugli altri. Il movimento resta solo nella dissolvenza delle righe, che si spegne con l'interruttore o con "Riduci movimento".

Il tema chiaro `arturo-carta` (`arturo/themes/arturo-carta.json`) è lo stesso osservatorio di giorno: carta calda al posto del cielo, accento blu pieno. Ogni regola qui vale nei due temi.

**Key Characteristics:**
- Una cosa si dice una volta sola (22/12/2026): il nome della macchina solo se non è questa, il conto di un gruppo solo da due in su, niente tasti nella barra di stato. Le preferenze (elenco per progetto o per macchina, Nasce su, Sposta tutto su) stanno in Impostazioni.
- Il terminale al centro, in un riquadro di raggio 10 con bordo `border` e anello `ring` al fuoco.
- Una sola scala per spazi, raggi, testo, pulsanti e icone: `misure.js`.
- Colore e movimento dicono lo stato, e lo dicono nello stesso posto del pallino.
- Titoli in Arturo Archivo, tutto il resto in Atkinson Hyperlegible.
- Due temi con gli stessi nomi di token: il mod legge sempre `theme()`, mai un colore scritto.

## Colors

Una notte blu quasi nera, un solo accento azzurro e tre colori di stato; di giorno, carta grigio caldo con un blu pieno.

I token vengono da `arturo/themes/arturo.json` e `arturo/themes/arturo-carta.json`. I token che `arturo-carta` non scrive (foreground, popover, raised, hover, input) li ricava Herdr dallo sfondo (`resolve()` in `src/settings.rs`): i valori `carta-*` della frontmatter sono quelli ricavati.

### Primary
- **Azzurro Osservatorio** (`accent`): il pulsante forte (Nuova richiesta, Lavoraci, Trova i miei progetti), il bordo del campo di ricerca attivo, la linea in cima alla scheda aperta, la barra a sinistra della sessione scelta, la levetta del movimento accesa. Lo stesso valore fa da `ring` (fuoco del riquadro, tessera scelta) e da `working`.
- **Blu Carta** (`carta-accent`): lo stesso ruolo nel tema chiaro.

### Secondary
- **Arancio Attesa** (`blocked`): una sessione che aspetta una risposta. Il pallino è arancio, la frase di stato è arancio, il gruppo "tu" di Da fare ha il titolo arancio, una scadenza passata è arancio. È anche il colore del cursore del terminale.
- **Verde Finito** (`done`): la sessione che ha finito e la casella di un todo fatto.
- **Rosso di Chi Toglie** (`pericolo(t)` di `comuni.js`, cioè `ansi1` del tema): un comando che elimina, scarta o chiude, e la sua conferma. Non è un token nuovo: è il rosso della palette del terminale, lo stesso che Herdr usa per una riga tolta.

### Neutral
- **Notte Profonda** (`canvas`): il fondo della finestra dietro tutto.
- **Strumentazione** (`chrome`): colonna di sinistra, testata, schede, pannello Da fare, barra di stato.
- **Fondo del Terminale** (`background`): il riquadro della sessione, la scheda aperta, le tessere di ⌘T.
- **Rialzo** (`raised`): il campo "Cerca o chiedi" e il fondo della tessera "Sessione vuota".
- **Popover** (`popover`): finestre e menu sopra la finestra (Cerca, Impostazioni, Nasce su).
- **Riga Scelta** (`selected`): la riga scelta con la tastiera o la sessione aperta.
- **Velo di Passaggio** (`hover`): il fondo sotto il puntatore, trasparente.
- **Filo** (`border`): bordi di riquadri, pulsanti, campi, divisori.
- **Casella** (`input`): il bordo della casella di un todo.
- **Inchiostro** (`foreground`), **Grigio Strumento** (`muted`), **Grigio Lontano** (`dim`): testo primario, testo secondario e suggerimenti di tasti.
- **Fermo** (`idle`): il pallino di una sessione ferma o della finestra senza sessioni. Solo un pallino, mai un testo: sta sopra 3:1 e non sopra 4,5:1.

### Named Rules
**The Stato Parla Rule.** `working`, `blocked`, `done` e `idle` servono solo a dire lo stato di una sessione o di un todo. Un pulsante, un titolo o una decorazione non li prende in prestito. Due eccezioni: `blocked` vale anche per un errore, un rifiuto o un avviso scritto (`rp-rifiuto` e `rp-avviso` in `rinominaui.js`), che dicono "fermati e guarda", e per il segno di una nota aperta (`segnoNota()` in `comuni.js`), che aspetta qualcuno.

**The Pericolo Rule** (25/12/2026, #6929). Un comando che toglie (Elimina, Scarta, Cancella) o chiude (Chiudi con /fine nel menu) prende `pericolo(t)`, mai `blocked`: arancio vuol dire "ti aspetta", rosso vuol dire "questo toglie". Il pulsante pieno Elimina ha il testo in `background`. La X di una riga e le voci che non tolgono niente restano in `muted` o `foreground`.

**The Quattro E Mezzo Rule** (25/12/2026, #5517). Ogni colore che porta testo sta sopra 4,5:1 su `chrome`, `popover`, `raised`, `selected` e `background`, anche col velo `hover`, nei due temi. I casi più stretti: `dim` 4,67 nel tema scuro, `done` 4,54 nel chiaro. HZ550 rifà il conto a ogni giro.

**The Theme Only Rule.** Ogni colore del mod arriva da `theme()` col nome del token. Un colore scritto nel codice non cambia col tema chiaro.

**The Two Themes Rule.** Un colore nuovo si prova in `arturo` e in `arturo-carta` prima di entrare.

## Typography

**Display Font:** Arturo Archivo (Archivo SemiBold rinominato, `arturo/mods/arturo/fonts/Archivo-SemiBold.ttf`)
**Body Font:** Atkinson Hyperlegible Next (`ui_font` in `arturo/layouts/arturo.json`)
**Label/Mono Font:** Atkinson Hyperlegible Mono (`font` del terminale, 14 px; si cambia in Impostazioni)

**Character:** un grottesco stretto e deciso per i nomi delle cose, un sans pensato per la leggibilità per tutto quello che si legge. Il terminale resta monospazio e non cambia corpo.

### Hierarchy
I corpi vengono da `TESTO` in `misure.js`. Il codice non imposta `line_height`: vale quella di GPUI.
- **Titolo** (Arturo Archivo, 20 px, `TESTO.titolo`): il titolo di una finestra o di una vista intera: "Cerca" (`apri.js`), "Progetti" (`casa.js`), "Note sulla finestra", "Aggiungi un todo", "Contesto di…".
- **Testata** (Arturo Archivo, 16 px, `TESTO.testata`): il titolo del progetto in testata e "Da fare" nel pannello. In Atkinson Next, a 16 px, il messaggio dello stato vuoto delle tessere.
- **Riga** (Atkinson Next, 14 px, `TESTO.riga`): il titolo di una sessione, di una tessera, di una riga di Cerca, il testo scritto nei campi.
- **Corpo** (Atkinson Next, 13,5 px, `TESTO.corpo`): il testo dei pulsanti grandi, il titolo di un todo, i testi d'attesa e degli stati vuoti. Arturo Archivo a 13,5 px per il titolo di un gruppo di sessioni (`volta.js`).
- **Etichetta** (Atkinson Next, 12,5 px, `TESTO.etichetta`): la frase di stato, il testo dei pulsanti piccoli, i nomi delle schede, le righe di aiuto "Invio apre · Esc chiude".
- **Nota** (Atkinson Next, 11,5 px, `TESTO.nota`): il tasto nel campo Cerca, i conti, la macchina sotto il titolo di una riga, la versione del mod.

### Named Rules
**The Una Parola Per Concetto Rule** (25/12/2026, #7138). Nei testi a schermo: **todo** (non task, cose da fare), **comando** (non gesto), **richiesta** per ⌘N (non compito), **Copia la conversazione** (non Fork), **versione** (non mod, core), **appunti delle sessioni** (non handoff). L'assistente si chiama **Arturo**, Claude solo per chi usa Volta senza Arturo (`assistente()` di `sessioni.js`), e "Claude Code" resta il nome del programma. "Chiudi con /fine" resta per chi ha Arturo. Un errore è una frase con Riprova (`nonLetto()`), e il messaggio grezzo va nel registro (`annota()`). HZ442 e HZ443 lo controllano.

**The Archivo Per I Nomi Rule.** Arturo Archivo scrive solo nomi: il marchio, il titolo di una vista, di un progetto, di un gruppo. Una frase non usa mai Archivo.

**The Grassetto Per Le Intestazioni Rule.** Il semibold di Atkinson segna il testo del pulsante forte e un'intestazione breve: il titolo di un gruppo di Da fare, di una carta, di una nota, di un suggerimento. Una frase di testo resta regular: la gerarchia la fanno corpo e colore.

## Layout

Il layout è un albero fisso in `arturo/layouts/arturo.json`, senza barra del titolo (`titlebar: none`, semafori a 16, 18).

- **Colonna di sinistra** (`sidebar`): larga 292 px, fondo `chrome`. Dall'alto: il marchio (54 px), la barra coi progetti (il resto), il piede (44 px, `PIEDE`).
- **Area di lavoro** (`work`): testata (54 px), fila delle schede (38 px), corpo (`work-body`, padding 12, gap 12, sfondo `volta.svg`), barra di stato (30 px).
- **Corpo**: lo stack `lavoro` col terminale (`main`) o le tessere (`casa`), e a destra il pannello Da fare (340 px, fra 260 e 560).
- **Riquadro del terminale**: raggio 10, bordo 1 px `border`, fuoco 1 px `ring`, ombra `md`, gap 10 fra i riquadri, `terminal_padding` 18 per 16, `terminal_opacity` 0,93.

### Il bordo comune
`MARGINE` (12) è il bordo di tutto. Pulsanti, campo, gruppi e righe della colonna partono da `MARGINE`; il testo delle righe parte da `MARGINE + SPAZIO.m` (20). Il titolo della testata e le schede partono da `MARGINE` perché il corpo ha padding 12: titolo, schede e riquadro stanno sulla stessa verticale. Il pannello Da fare ripete lo stesso bordo.

### Ritmo
Gli spazi vengono da `SPAZIO` (2, 4, 8, 12, 16, 24). Il codice usa spesso due passi composti: `SPAZIO.s + 2` (6) per il gap fra pallino e testo, `SPAZIO.m + 2` (10) per il padding dei pulsanti piccoli e il gap delle righe di Da fare.

### Colonne senza griglia
Le tessere di ⌘T vanno a capo con `flex_wrap()`. La larghezza di ogni tessera si calcola in `tessere.js` e `casa.js`: almeno 190 px (`MIN_W`), 14 px fra le tessere (`GAP`), immagine a 16:10. Il kit di GPUI dei mod ha `grid()` ma non le colonne di griglia.

### Eccezioni commentate
Valori fuori scala che il codice spiega accanto:
- **Iniziali delle tessere** a 30 px (`casa.js`): fanno da immagine.
- **Righe di Cerca** alte 42 px (`apri.js`): portano due righe di testo.
- **X delle schede** a 11 px in un quadrato di 17, raggio `RAGGIO.controllo - 1` (`testata.js`): sta dentro la scheda.
- **Casella di un todo** a 18 px (`CASELLA`, `todo.js`): è un bersaglio da cliccare.
- **Scheda** alta 32 px (`ALTA`) e larga al più 240 (`LARGA`) in `testata.js`: tocca la linea in basso della fila da 38.
- **Larghezza misurata delle tessere**: 8 px in meno per la barra di scorrimento (`casa.js`).

### Limiti di Herdr
Il design li rispetta e non li aggira con patch al Rust (PRODUCT.md, Capabilities and Constraints):
- Il terminale cambia solo con tema, font, `font_size`, `terminal_padding`, `terminal_opacity`, `terminal_line_height`, `minimum_contrast` e la cornice del riquadro. Lampeggio del cursore e barra di scorrimento stanno nel Rust: niente lampeggio.
- Interlinea 1,2 e contrasto minimo 4,5 sono i valori di partenza di Volta (23/12/2026, #7503). Stanno in `settings.json` e non nel layout, perché un valore del layout vincerebbe su quello scelto in Impostazioni. Li scrive `volta_mod.py` una volta sola, dove la persona non ha scelto.
- Un'immagine di un mod si legge solo da dentro la cartella dell'app (`~/.config/herdr-app`), fino a 16 MiB. Per questo le immagini dei progetti arrivano in `immagini/` con `volta_mod.py`.
- Gli SVG li disegna resvg, che non legge variabili CSS: un disegno a colori esce in una copia per tema.
- Niente griglia a colonne: `flex_wrap()` con larghezze calcolate.

## Elevation & Depth

Volta è piatto a strati di tono. La profondità la fanno i fondi: `canvas` dietro, `chrome` per gli strumenti, `background` per il riquadro del terminale, `raised` per il campo, `popover` per ciò che sta sopra. L'unica ombra è `md` di GPUI, sul riquadro del terminale e sulle tessere (`shadow: "md"` in `layouts/arturo.json`). Il mod non disegna ombre.

### Shadow Vocabulary
- **Riquadro** (`shadow: "md"`, `shadow_md()` di GPUI): il riquadro del terminale e il blocco delle tessere, sopra il cielo.

### Named Rules
**The Tono Prima Dell'Ombra Rule.** Un livello nuovo si separa col fondo e col filo `border`. Un'ombra nuova non entra nel mod.

## Shapes

Tre raggi da `RAGGIO`: 6 per i controlli piccoli (pulsante piccolo, pastiglia, voce di menu), 8 per righe, pulsanti grandi, campi e schede, 10 per i riquadri (terminale, pannello Da fare, tessere, carta "Da dove partire"). Pallini, levetta e linee d'accento sono tondi (`rounded_full`). Le schede hanno solo gli angoli in alto arrotondati (`rounded_t(RAGGIO.riga)`) e il bordo su tre lati. I bordi sono sempre di 1 px.

Le icone sono a tratto, 24 per 24 con tratto 1,5 (`defaults/mods/workspace-chrome/`, `ICONA()` in `comuni.js`), a 14 o 16 px (`ICONA_MISURA`). I segni propri del mod stanno in `arturo/mods/arturo/`: la stella del marchio (`stella.svg`), la stella a quattro punte che gira (`stella-lavora.svg`), Chiedi, Skill, Settimana, Guida, Sposta, Microfono.

### La figura dello stato vuoto
Quando la ricerca delle tessere non trova niente, casa.js mostra uno schedario da biblioteca in isometria, 400 per 250 (`FIGURA`). Lo genera `scripts/volta-figura-vuoto.mjs` col kit di anatomy: camera isometrica (azimut 36, elevazione 32), solidi a facce tonali, linee di peso unico. Il cassetto è aperto e, al posto del progetto cercato, c'è la scheda di fuori: è l'unica parte accesa, nel colore dell'accento. Il disegno esce in due copie coi colori scritti dentro (`img/vuoto-scuro.svg`, `img/vuoto-chiaro.svg`, palette `TEMI` dello script). `FIGURA_VUOTO()` sceglie la copia dalla luminosità dello sfondo del tema.

## Components

### Buttons
Diretti e bassi: un'icona e un verbo. `pulsante()` e `pulsanteIcona()` in `comuni.js`.
- **Shape:** grande alto 36 (`PULSANTE.grande`) con raggio 8; piccolo alto 28 (`PULSANTE.piccolo`) con raggio 6. Dentro una riga della checklist le opzioni sono alte 24 (`PULSANTE.fitto`), con raggio 6 e testo `nota` o `etichetta`; la prima, "Fai ora", parte da sola e ha bordo e testo `accent` in semibold; nel Direttore i pulsanti della riga scelta sono piccoli (28).
- **Comando in carattere fisso:** la carta di un permesso nel Direttore mostra il comando in Atkinson Hyperlegible Mono 12,5 su `background`, bordo `border`, raggio 6, padding 10 e 8: è codice, non decorazione.
- **Primary (forte):** fondo `accent`, testo `accent_foreground` in semibold. Al passaggio l'opacità scende a 0,9. Uno solo per zona: Nuova richiesta nella colonna, Lavoraci in "Da dove partire", nel Direttore l'azione della riga scelta (Approva, "Rispondi: …", Apri la sessione), alta 28 col tasto dentro a 11,5 e opacità 0,85.
- **Tasto nel pulsante:** nel Direttore il tasto sta dentro il pulsante, a destra del testo, in `nota` e `dim` ("Nega 2", "Scrivi N"): non c'è una riga dei tasti in testa.
- **Quieto:** senza bordo, testo `muted` che diventa `foreground` col fondo `hover`. Per i gesti che servono di rado, in fondo alla riga scelta del Direttore (Nota, Già fatto, Scarta).
- **Secondary:** bordo 1 px `border`, testo `foreground`, fondo `hover` al passaggio. Grande: padding 12, gap 8, icona 16, testo `corpo`. Piccolo: padding 10, gap 6, icona 14, testo `etichetta`.
- **Capsula** (`capsula()` e `gesto()` in `comuni.js`, 22/12/2026): i comandi di una riga compaiono sotto il puntatore, sopra la riga, in un riquadro solo su `popover` col bordo `border`, padding e gap 2. Dentro, gesti di solo testo alti 24, padding 8, senza bordo, in `muted`; il gesto principale in `accent`, quello che aspetta il secondo clic in `pericolo(t)`. La usano le righe delle sessioni (Altro, X) e quelle di Da fare (Lavoraci, Scarta, Altro).
- **Solo icona:** quadrato 36 o 28, raggio 8, icona 16, testo `muted` che diventa `foreground` col fondo `hover`. Il nome sta nel suggerimento e nella lettura a voce (`accessibility_label`). Può portare un conto in `accent` a 11,5 o un pallino di 7 px nell'angolo (`segnale`).

### Chips
- **Nasce su** (`nasceSu()` in `comuni.js`): nella colonna compare solo se le richieste nascono su un'altra macchina o una sta nascendo (`nasceAltrove()`); la scelta sta in Impostazioni. Pastiglia alta 28, raggio 6, bordo `border`. "Nasce su" in `dim`, poi la macchina in `foreground` e una freccia giù. Durante una nascita la frase va in `working`. Apre un popup largo 230.
- **Gesti di una sessione** (`volta.js`): pastiglie a raggio 6 con bordo `border`, che diventa `pericolo(t)` quando chiedono conferma.

### Cards / Containers
- **Tessera di ⌘T** (`casa.js`): raggio 10, fondo `background`, bordo `border` (`muted` al passaggio, `ring` da scelta). Sopra l'immagine del progetto a 16:10, o le iniziali in Arturo Archivo su una tinta fra blu notte e viola spento (`tinta()` in `tessere.js`). Sotto, padding 12 e 8: titolo `riga`, poi pallino e frase di stato `etichetta` nel colore dello stato. La prima tessera è "Sessione vuota", su `raised` con l'icona in `accent`.
- **Da dove partire** (`todo.js`): raggio 10, bordo `border`, padding 8 e 12. Titolo `etichetta` semibold in `muted`, casella e todo in `riga`, il motivo in `muted`, Lavoraci piccolo e forte con Scarta e Altro accanto. Il todo della carta non si ripete nell'elenco sotto.
- **Pannello Da fare**: fondo `chrome`, raggio 10, bordo `border`, titolo "Da fare" in Arturo Archivo 16.

### Inputs / Fields
- **Cerca o chiedi** (`barra.js`): alto 36, raggio 8, fondo `raised`, bordo `border`, lente 16 e testo `corpo` in `muted`, il tasto (⌘K) a destra in `nota` e `dim`. È un campo finto: il clic apre la finestra Cerca.
- **Campo attivo** (Cerca in `apri.js`, filtro in `casa.js`): alto 36, raggio 8, fondo `raised`, bordo `accent`, lente 16 in `muted`, testo `riga`.
- **Casella di un todo**: 18 px, raggio 5, bordo `input`; da scelta fondo `accent` e spunta `accent_foreground`, da fatta fondo `done` e spunta nel colore dello sfondo. Sceglie, non segna fatto.

### Navigation
- **Righe delle sessioni** (`volta.js`): margine `MARGINE`, padding 8, raggio 8. Il segno di stato, poi titolo `riga` (in `muted` se la sessione è vecchia) e frase di stato `etichetta`: in `muted` se lavora (lo dice già la stella), nel colore dello stato negli altri casi, così spicca chi aspetta. La sessione aperta ha fondo `selected` e una barra `accent` larga 3 a sinistra; una riga aperta ha fondo `hover`.
- **Gruppi** (`volta.js`, `todo.js`): intestazione con padding 8 e 5 o 6, raggio 8, titolo `corpo` (Archivo nella colonna, Atkinson semibold in Da fare), conto in `dim` e freccia a destra.
- **Reparti** (`repartiui.js`, 28/12/2026): nella colonna per progetto, il nome grande è quello del reparto e il progetto è piccolo (#7957). Testata con la freccia piccola a sinistra e il titolo in Archivo `testata` `foreground`; il conto compare solo a reparto chiuso. Le righe dentro partono dove parte quel titolo (`RIENTRO`). Un progetto è in `etichetta`: semibold `foreground` se ha sessioni, normale `muted` se è fermo. Fra due progetti fermi nessuno spazio, sotto uno con sessioni 8 px. In fondo "Altri N progetti" in `nota` `dim`; un reparto vuoto dice "Trascina qui un progetto" in `etichetta` `dim`. Col puntatore sulla testata compare a destra la matita, in una capsula sopra la riga: il titolo non si sposta. In cima all'elenco l'interruttore Reparti | Sessioni, alto 28, col segmento scelto su `selected`, e a destra il `+` che crea un reparto; in Sessioni il `+` non c'è. Trascinando, il progetto preso va a metà opacità e una linea `accent` alta 2 dice dove finisce: le righe non si spostano.
- **Fasce di Da fare** (`fasce.js`, `todo.js`): dentro un gruppo i titoli "In ritardo", "Oggi" e "Questa settimana" in `nota` semibold `dim` ("In ritardo" in `blocked`). In fondo "Più avanti · N" in `etichetta` e `muted` con la freccia, piegato da quattro voci in su. Il conto del gruppo dice le voci in vista, mai quelle rimandate. Lavoraci, Scarta e Altro compaiono nella capsula sopra la riga, in basso a destra: il titolo non cambia larghezza. Un todo in corso dice "Arturo ci lavora", "Arturo ti aspetta" o "Sessione chiusa", e il primo comando è Vai o Riapri: parole corte, perché la capsula sta sulla stessa riga e non le deve coprire (S14 lo misura).
- **Todo scelti** (`todo.js`, 24/12/2026): tutta la riga è il bersaglio, casella compresa e capsula esclusa. Una riga scelta ha il fondo `selected` e la linea `accent` larga 3 a sinistra, come la sessione scelta nella colonna; così la carta "Da dove partire". La casella si riempie in `accent` (29/12/2026). Il piede compare solo con una scelta: una frase in `etichetta` `muted` che dice quanti sono, sotto il pulsante forte piccolo "Lavoraci", quello normale "Segna come fatti" e "Togli" come gesto.
- **Lista della sessione** (`listaui.js`): in testa a Da fare, un gruppo come gli altri col titolo della lista e i filoni scritti come le fasce. Al posto della casella c'è il numero della voce in una pastiglia tonda alta 20 e larga 26, bordo `input`: scelta, è piena in `accent` e la riga prende `raised`. Il numero sceglie e basta; il resto della riga la sceglie e la apre sul posto (31/12/2026): il perché in `etichetta`, il campo della nota alto 32 e i gesti Fai ora (in `accent`), Fatto, Scarta e Altro. Chiusa, la nota resta fra virgolette sotto il testo, in `muted`. Sotto il testo c'è sempre una riga di stato alta 18: il progetto e un solo stato fra chiusa, partita, mandata, chi ci lavora, scadenza. Com'è andata (chiusa, partita, mandata, non arrivata) sta prima del progetto, perché la capsula dei gesti copre la fine della riga. Ciò che la riga dice già non ha un avviso: coprirebbe "Manda". Una riga non sparisce e non cambia altezza da sola. In fondo al pannello, fuori dallo scorrimento, un piede col filo in alto: la nota per tutta la lista, cosa arriva alla sessione e il pulsante forte piccolo "Manda · N".
- **Schede** (`Schede` in `testata.js`): la scheda aperta prende il fondo del terminale, ha il bordo su tre lati e una linea `accent` alta 2 in cima. Le altre restano su `chrome` in `muted`. La X compare al passaggio o da aperta. In fondo un `+` piccolo apre le tessere.
- **Piede** (`Piede` in `barra.js`): una fila di icone piccole su `chrome` col filo in alto. Chiedi, Skill, Settimana, Note col conto, Guida; Impostazioni in fondo a destra col suo pallino.
- **Finestra Cerca** (`apri.js`): dialogo largo 560, fondo `popover`, padding 24. Righe alte 42, raggio 8, fondo `selected` sulla riga scelta.

### Segno di stato
Il segnale di Volta. `segno()` in `comuni.js` mette nello stesso posto del pallino (7 px, `PALLINO`):
- chi lavora: la stella a quattro punte, 4 px più grande, ferma (`motoDi` dà "gira" solo per lo stato working);
- gli altri, anche chi aspetta: il pallino nel colore dello stato.
I segni non si muovono: il 12/12/2026 sono usciti `PULSA` e `GIRO_MS`, che nessuno leggeva più dal 13/11/2026 (#5488). L'interruttore del movimento (`movimento()`) governa solo la dissolvenza delle righe. La levetta dell'interruttore scorre in 140 ms ease-out.

## Do's and Don'ts

### Do:
- **Do** prendi spazi, raggi, corpi, pulsanti e icone da `misure.js`. Un numero fuori scala ha accanto il commento che lo spiega.
- **Do** fai partire ogni pezzo della colonna e del pannello da `MARGINE` (12), e il testo delle righe da `MARGINE + SPAZIO.m` (20).
- **Do** usa `segno()` per lo stato di una sessione, così stella e pallino stanno nello stesso posto e seguono l'interruttore del movimento.
- **Do** dai a ogni pulsante di sola icona il suo nome in `tooltip` e `accessibility_label`.
- **Do** prova ogni colore nuovo in `arturo` e in `arturo-carta`.
- **Do** genera un disegno a colori in una copia per tema, con i colori scritti dentro.

### Don't:
- **Don't** scrivere un colore nel codice del mod: passa da `theme()`.
- **Don't** usare `working`, `blocked`, `done` o `idle` per cose che non sono uno stato, salvo le eccezioni di `blocked` scritte nella Stato Parla Rule (errori, rifiuti e note aperte).
- **Don't** mettere un loop o una rotazione senza `movimento()`: "Riduci movimento" non li ferma da solo.
- **Don't** aggiungere ombre nel mod o patch al Rust per cambiare il terminale.
- **Don't** usare Arturo Archivo per una frase.
- **Don't** coprire il riquadro del terminale con pannelli fissi: gli strumenti stanno attorno.

## Fuori dalla scala

Dal 25/12/2026 (#5517) ogni parte prende testi, raggi, spazi, pulsanti e icone da `misure.js`, e i colori dal tema. HZ552 boccia un numero o un colore scritto a mano che non sta in questo elenco:

- **Marchio** (`Marchio` in `barra.js`): nome a 17 e stella a 20.
- **Iniziali delle tessere** a 30 (`casa.js`) e icona di "Sessione vuota" a 28: stanno al posto dell'immagine.
- **X delle schede** (`testata.js`): 11 in un quadrato di 17, padding 3.
- **Schema della guida** (`guida.js`): un disegno in miniatura, con barre alte 5, raggio 3 e distanza 5.
- **Velo delle note** (`VELO` in `notaui.js`, `#05080c66`): è un'ombra, scura nei due temi.

Fuori da `misure.js`, senza un controllo: `terminal_padding` 18 per 16 e gap 10 fra i riquadri nel layout; il piede alto 44, scritto nel layout; `GAP` 14 e `MIN_W` 190 delle tessere.
