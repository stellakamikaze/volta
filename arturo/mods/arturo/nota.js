// Le note sulla finestra (⌘⇧N): da testo, punto e misura della finestra, il contenuto di nota.json e gli
// argomenti di `arturo todo aggiungi`. Modulo puro, senza herdr: lo usa la parte `nota`, lo prova il banco
// HZ14 con node. La nota diventa una cosa da fare di Claude nel progetto delle note, con l'oggi come quando:
// Claude la trova nel pannello Da fare e a /inizio, e dalle note risale alla cartella con lo screenshot.

const due = (n) => String(n).padStart(2, "0");

// La cartella di una nota: <cartella di Claude>/data/note-finestra/AAAA-MM-GG_HH-MM-SS-<quattro lettere o cifre>. In fondo
// il caso (#8042): due note aperte nello stesso secondo, anche su due macchine, avevano lo stesso nome, e il giro delle note
// ne faceva una sola. Le note di prima senza la coda valgono come le altre. `claude` è casaClaude() di
// config.js (#6913): con CLAUDE_CONFIG_DIR le note stanno lì, come per volta_note.py e per arturo note.
export const cartellaNote = (claude) => `${claude}/data/note-finestra`;
export function cartellaNota(claude, d = new Date(), caso = Math.random()) {
  const quando = `${d.getFullYear()}-${due(d.getMonth() + 1)}-${due(d.getDate())}_${due(d.getHours())}-${due(d.getMinutes())}-${due(d.getSeconds())}`;
  return `${cartellaNote(claude)}/${quando}-${Math.floor(caso * 36 ** 4).toString(36).padStart(4, "0")}`;
}

// La cartella di un velo chiuso senza nota (Esc, annulla, o solo una risposta a una nota esistente): apriNota()
// ci ha già messo finestra.png, e senza nota.json nessuno la legge né la toglie (rev-5/12 n.6). Toglie solo lo
// screenshot e la cartella vuota: con nota.json o con altri file la cartella resta.
// Python e non sh, che su Windows non c'è (#7492): lo lancia il Python di arturo.json, come LEGGI_NOTE.
export const VELO_SENZA_NOTA = [
  "import os, sys",
  "d = sys.argv[1]",
  "if not os.path.exists(os.path.join(d, 'nota.json')):",
  "    for fai, p in ((os.remove, os.path.join(d, 'finestra.png')), (os.rmdir, d)):",
  "        try: fai(p)",
  "        except OSError: pass",
].join("\n");

// Lo screenshot della finestra prima del velo: crea la cartella della nota e lancia `shot` con il programma di
// Volta, cercato nell'ordine di herdr_app() di volta_mod.py (la Volta installata, il PATH, ~/.local/bin).
// Esce 0 solo se finestra.png c'è davvero: da lì nota.json sa se dichiararla.
export const SCATTA = [
  "import os, shutil, subprocess, sys",
  "d, casa, win = sys.argv[1], os.path.expanduser('~'), os.name == 'nt'",
  "os.makedirs(d, exist_ok=True)",
  "if win: volta = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(casa, 'AppData', 'Local'), 'Programs', 'volta-celeste', 'herdr-app.exe')",
  "else: volta = os.path.join(casa, 'Applications', 'Volta.app', 'Contents', 'MacOS', 'Volta')",
  "posti = [volta, shutil.which('herdr-app'), os.path.join(casa, '.local', 'bin', 'herdr-app' + ('.exe' if win else ''))]",
  "app = next((p for p in posti if p and os.path.isfile(p)), None)",
  "if not app: sys.exit('herdr-app non trovato')",
  "png = os.path.join(d, 'finestra.png')",
  "r = subprocess.run([app, 'shot', png], stdin=subprocess.DEVNULL, timeout=25, creationflags=0x08000000 if win else 0)",
  "sys.exit(0 if r.returncode == 0 and os.path.isfile(png) else 1)",
].join("\n");

// Le misure che servono a regione(), dal layout vivo (layout() di herdr) e dalle misure che le parti riportano
// in shared arturo.misura.<parte>: divisore fra barra e lavoro, padding e gap attorno alla sessione, pannello
// Da fare nascosto, tessere di ⌘T al posto del terminale. Senza un nodo, valgono i numeri di layouts/arturo.json.
// Il pannello changes di Herdr (#5592) non è una parte di Arturo e non riporta la misura: la sua larghezza è
// size.px del nodo "cambiamenti", che layout.resize riscrive (src/window.rs); 0 se nascosto o assente.
export function misureDaLayout(lay, parti, finestra) {
  const trova = (n, id) => {
    if (n?.id === id) return n;
    for (const c of n?.children ?? []) { const x = trova(c, id); if (x) return x; }
    return null;
  };
  const corpo = trova(lay, "work-body");
  return { ...parti, finestra,
    divisore: lay?.divider?.width ?? 1, padding: corpo?.padding ?? 12, gap: corpo?.gap ?? 12,
    pannello_nascosto: Boolean(trova(lay, "pannello")?.hidden),
    cambiamenti: larghezzaCambiamenti(trova(lay, "cambiamenti")),
    // Lo stack "lavoro" mostra "casa", le tessere (STACK e CASA di tessere.js: qui niente import, il banco
    // prova nota.js da sola con node).
    tessere: trova(lay, "lavoro")?.active === "casa",
    // e "coda", il Direttore di ⌘J (22/11/2026): una nota lì va al Direttore, non al terminale
    direttore: trova(lay, "lavoro")?.active === "coda" };
}

const larghezzaCambiamenti = (n) => (n && !n.hidden && Number(n.size?.px) > 0 ? Number(n.size.px) : 0);

// Il benvenuto galleggia in cima alla sessione, 12 px sotto il bordo (herdr-app status: y 78 su main.y 66).
const MARGINE_FLOAT = 12;
const dentro = (p, r) => r && p.x >= r.x && p.x < r.x + r.larghezza && p.y >= r.y && p.y < r.y + r.altezza;
const rett = (x, y, larghezza, altezza) => ({ x, y, larghezza, altezza });

// Su quale parte della finestra cade il punto: { blocco, parte, rettangolo } coi nomi di layouts/arturo.json,
// oppure null se le misure mancano o non tornano con la finestra (la nota tiene allora solo terminale e cwd).
// A sinistra marchio, progetti e piede; a destra testata, sessione (main) col benvenuto sopra, Cosa è cambiato
// (cambiamenti, fra sessione e Da fare), Da fare (pannello) e stato. Padding e gap attorno alla sessione vanno alla parte più vicina. Misure provate
// nell'istanza di prova il 10/11/2026: 292+1+1147 = 1440 e 54+690+156 = 900, rettangoli uguali allo scatto.
export function regione(punto, m) {
  const f = m?.finestra;
  const { marchio, barra, piede, testata, stato, todo } = m ?? {};
  if (!f || !marchio || !barra || !piede || !testata || !stato || (!todo && !m.pannello_nascosto)) return null;
  const W = f.larghezza, H = f.altezza;
  const S = barra.larghezza;
  // Misure vecchie (finestra cambiata dopo l'ultimo giro delle parti): meglio nessuna regione che una sbagliata.
  if (Math.abs(marchio.altezza + barra.altezza + piede.altezza - H) > 2) return null;
  if (Math.abs(S + (m.divisore ?? 1) + testata.larghezza - W) > 2) return null;
  const p = { x: punto.x, y: punto.y };
  if (p.x < 0 || p.y < 0 || p.x >= W || p.y >= H) return null;
  const x0 = W - testata.larghezza;
  const pad = m.padding ?? 12, gap = m.gap ?? 12;
  const corpoY = testata.altezza, corpoH = H - testata.altezza - stato.altezza;
  const pannelloW = m.pannello_nascosto ? 0 : todo.larghezza;
  const mainW = testata.larghezza - 2 * pad - (pannelloW ? pannelloW + gap : 0);
  // il pannello changes toglie la sua larghezza e un gap alla sessione: Da fare resta al bordo destro
  const cambiW = m.cambiamenti > 0 ? m.cambiamenti : 0;
  const main = rett(x0 + pad, corpoY + pad, mainW - (cambiW ? cambiW + gap : 0), corpoH - 2 * pad);
  const cambi = cambiW ? rett(main.x + main.larghezza + gap, main.y, cambiW, main.altezza) : null;
  const b = m.benvenuto;
  const benvenuto = b && b.larghezza > 0 && b.altezza > 0
    ? rett(main.x + Math.round((main.larghezza - b.larghezza) / 2), main.y + MARGINE_FLOAT, b.larghezza, b.altezza) : null;
  const blocchi = [
    ["marchio", "marchio", rett(0, 0, S, marchio.altezza)],
    ["progetti", "barra", rett(0, marchio.altezza, S, barra.altezza)],
    ["piede", "piede", rett(0, H - piede.altezza, S, piede.altezza)],
    ["testata", "testata", rett(x0, 0, testata.larghezza, testata.altezza)],
    ["stato", "stato", rett(x0, H - stato.altezza, testata.larghezza, stato.altezza)],
    ["benvenuto", "benvenuto", benvenuto],
    // Con le tessere di ⌘T mostrate, il posto della sessione è loro: una nota lì non va sul terminale (#5456).
    m.tessere ? ["tessere", "casa", main] : m.direttore ? ["direttore", "coda", main] : ["main", null, main],
    ["pannello", "todo", pannelloW ? rett(W - pad - pannelloW, main.y, pannelloW, main.altezza) : null],
  ];
  for (const [blocco, parte, r] of blocchi) if (dentro(p, r)) return { blocco, parte, rettangolo: r };
  // Il divisore va alla barra; padding e gap del corpo alla sessione, a Cosa è cambiato o a Da fare, il più vicino:
  // anche il pannello changes, che non riporta la misura, si riconosce da qui.
  if (p.x < x0) return { blocco: "progetti", parte: "barra", rettangolo: blocchi[1][2] };
  const pannello = blocchi[7][2];
  if (pannello && p.x >= pannello.x - gap / 2) return { blocco: "pannello", parte: "todo", rettangolo: pannello };
  if (cambi && p.x >= main.x + main.larghezza + gap / 2) return { blocco: "cambiamenti", parte: null, rettangolo: cambi };
  return m.tessere ? { blocco: "tessere", parte: "casa", rettangolo: main }
    : m.direttore ? { blocco: "direttore", parte: "coda", rettangolo: main } : { blocco: "main", parte: null, rettangolo: main };
}

// I nomi delle parti come li legge la persona: l'etichetta del riquadro che segue il puntatore.
export const NOMI_BLOCCO = { marchio: "Marchio", progetti: "Barra dei progetti", piede: "Piede della barra",
  testata: "Testata", stato: "Barra di stato", benvenuto: "Benvenuto", main: "Sessione", pannello: "Da fare",
  cambiamenti: "Cosa è cambiato",
  tessere: "Tessere dei progetti", direttore: "Direttore", dialogo: "Finestra" };

// Le schermate che non sono parti del layout (22/11/2026, "tutte le schermate di Volta selezionabili con il tool
// note"): il Direttore e ogni dialogo o menu, per l'id della loro radice. Un elemento dentro una di queste
// prende il nome "Elemento · Schermata". Il Direttore è il blocco "direttore", gli altri sono "dialogo".
export const SCHERMATE = {
  coda: "Direttore", checklist: "Su cosa lavorare", ripartenza: "Su cosa lavorare", compito: "Nuova richiesta",
  doppioni: "Cerca doppioni", unisci: "Unisci a…", lotto: "Unisci o elimina più progetti", contesto: "Contesto del progetto", guida: "Guida",
  settimana: "La settimana", chiedi: "Cosa posso chiedere", note: "Note", apri: "Apri un progetto",
  cambio: "Rinomina o sposta", nuovo: "Aggiungi un todo", azioni: "Menu del todo", "menu-sessione": "Menu della sessione",
  "menu-progetto": "Menu del progetto", "scelta-sposta": "Sposta su…", "scelta-sposta-tutto": "Sposta tutto su…",
  "scelta-macchina": "Nasce su", "impostazioni-menu": "Impostazioni", casa: "Tessere dei progetti",
  "nuovo-progetto": "Nuovo progetto", skill: "Skill", "dati-uso": "Dati d'uso", schedapiena: "Scheda a tutto schermo",
};

// I nomi degli elementi come li legge la persona. Un elemento è un pezzo di una parte con un id suo: la
// finestra dice dove sta (window.elements() di Volta), qui prende il nome. Prima gli id fissi, poi
// i prefissi degli id che portano una chiave (una sessione, un progetto, un todo).
// Un prefisso può essere l'inizio di un altro ("sposta-" e "sposta-tutto-"): vince il più lungo.
export const NOMI_ELEMENTO = {
  scheda: "Scheda interattiva", "ling-fare": "Linguetta Da fare", "todo-nuovo": "Todo appena aggiunto", "todo-chiusi": "Todo appena segnati fatti",
  nuova: "Nuova richiesta", cerca: "Cerca o chiedi", apri: "Apri un progetto", trova: "Trova i miei progetti", "progetti-elenco": "Elenco dei progetti",
  "volta-testa": "Tutte le sessioni", "volta-macchina": "Vista per macchina", "volta-progetto": "Vista per progetto",
  "volta-viste": "Reparti o sessioni", "volta-vista-reparti": "Vista dei reparti", "volta-vista-sessioni": "Vista delle sessioni", "volta-rep-nuovo": "Nuovo reparto",
  "nome-reparto": "Nome del reparto", "nr-fai": "Conferma", "nr-avviso": "Avviso del nome", "nr-esci": "Nome del reparto non salvato", "cambio-esci": "Cambio della sessione non salvato", "menu-reparto": "Menu del reparto",
  "rep-nota": "Avviso sulle macchine", "volta-elenco": "Elenco delle sessioni", "volta-gesti": "Comandi della sessione", "volta-gesti-chiudi": "Chiudi i comandi",
  chiedi: "Cosa posso chiedere", settimana: "La settimana", note: "Note", guida: "Guida", impostazioni: "Impostazioni",
  "testata-titolo": "Titolo del progetto", "testata-stato": "Stato della sessione",
  dafare: "Mostra o nascondi Da fare", cambiamenti: "Mostra o nascondi cosa è cambiato",
  "stato-sessioni": "Sessioni aperte", "stato-aspettano": "Sessioni che ti aspettano", "stato-lavoro": "Sessioni al lavoro",
  "imp-elenco": "Sessioni per progetto o per macchina",
  "stato-finito": "Sessioni che hanno finito", "stato-note": "Note aperte",
  "todo-titolo": "Titolo di Da fare", "todo-tutti": "Tutti i progetti in Da fare", "todo-riga": "Stato del progetto", "todo-conto": "Conto dei todo per te",
  "todo-aggiungi": "Aggiungi un todo", "nuovo-gemello": "Todo quasi uguale", "nuovo-esci": "Todo non aggiunto", "azioni-esci": "Testo del menu non salvato", "lista-testa": "Lista della sessione", "lista-titolo": "Titolo della lista",
  "lista-conto": "Conto della lista", "lista-piede": "Manda la scelta", "lista-avviso": "Cosa arriva alla sessione", "lista-mandata": "Quando è partita la lista", "lista-manda": "Manda la scelta", "lista-generale": "Nota per tutta la lista",
  "scelta-piede": "Azioni sui todo scelti", "scelta-avviso": "Cosa succede ai todo scelti", "scelta-piano": "Lavoraci sui todo scelti", "scelta-fatti": "Segna come fatti", "scelta-togli": "Togli la scelta",
  partenza: "Da dove partire", "partenza-lavoraci": "Lavoraci",
  "marchio-nome": "Nome dell'app", "progetti-vuoto": "Elenco dei progetti vuoto", "progetti-errore": "Elenco dei progetti non letto", "dove-etichetta": "Etichetta Nasce su",
  "volta-titolo": "Titolo Tutte le sessioni", "volta-conto": "Conto delle sessioni", "volta-vuoto": "Elenco delle sessioni vuoto",
  "volta-vecchio": "Avviso di lettura vecchia", "volta-microfono": "Microfono", "volta-gesti-titolo": "Sessione dei comandi",
  "volta-gesti-avviso": "Avviso dei comandi", "todo-vuoto": "Da fare vuoto", "partenza-titolo": "Titolo Da dove partire",
  "partenza-todo": "Todo da cui partire", "partenza-motivo": "Motivo della partenza",
  "benvenuto-titolo": "Titolo del benvenuto", "benvenuto-testo": "Testo del benvenuto", "b-nuova": "Nuova richiesta",
  "benvenuto-base": "Cartella dei progetti", "base-campo": "Percorso della cartella dei progetti", "base-usa": "Usa questa cartella", "base-errore": "Errore della cartella dei progetti",
  "casa-viste": "Vista dei progetti", linee: "Linee dei progetti", "linee-asse": "Mesi", "linee-elenco": "Elenco delle linee", "linee-legenda": "Legenda delle linee", "linee-letto": "Data dei dati", "linee-piede": "Piede delle linee",
  "linee-errore": "Dati dei progetti non letti", "linee-riprova": "Riprova", "linee-vuoto": "Nessuna linea",
  nodi: "Mappa dei progetti", "nodi-sintesi": "Chi si è mosso e chi aspetta te", "nodi-mappa": "Mappa", "nodi-piano": "Mappa", "nodi-piede": "Piede della mappa", "nodi-letto": "Tappe confermate e data dei dati", "nodi-legenda": "Legenda della mappa",
  "nodi-dettaglio": "Dettaglio del progetto", "nodi-nome": "Nome del progetto", "nodi-colonne": "Dettaglio del progetto", "nodi-tappe": "Tappe del progetto", "nodi-giusta": "È giusta", "nodi-apri": "Apri il progetto", "nodi-altro": "Menu del progetto", "nodi-intera": "Chiudi il dettaglio",
  "nodi-comandi": "Filtri della mappa", "nodi-scelte": "Come si divide e chi si vede", "nodi-dividi": "Dividi per", "nodi-mostra": "Mostra", "nodi-ordine": "Ordine dall'alto", "nodi-regola": "Ordine della mappa", "nodi-temi": "Temi", "nodi-filtri": "Filtri", "nodi-riassunto": "Filtri scelti", "nodi-vuota": "Nessun progetto coi filtri", "nodi-azzera": "Togli i filtri", "nodi-togli": "Togli i filtri", "nodi-tema": "Tema del progetto",
  rami: "Rami del progetto", "rami-torna": "Torna alla vista di prima", "rami-testata": "Nome del progetto", "rami-frase": "A che punto è", "rami-dentro": "Sottoprogetti", "rami-disegno": "Storia del progetto",
  "rami-lettura": "Sessione letta", "rami-testo": "Riassunto della sessione", "rami-avanti": "Tappe e todo", "rami-menu": "Menu del progetto", "rami-aggiungi": "Aggiungi un todo", "rami-chiusi": "Todo chiusi da poco", "sposta-todo": "Sposta in un altro progetto", "sposta-elenco": "Progetti dove spostare",
  "casa-tessere": "Elenco delle tessere", "casa-nuova": "Tessera Sessione vuota",
  "barra-cima": "Cima della colonna", "casa-doppioni": "Cerca doppioni", "casa-vuoto": "Nessuna tessera",
  sposta: "Sposta la sessione", "testata-sintesi": "Sintesi della sessione", "testata-dove": "Dove gira la sessione", "sposta-in-corso": "Spostamento in corso",
  "stato-coda": "Direttore", volta: "Tutte le sessioni",
  // il Direttore (coda.js)
  "coda-corpo": "Elenco del Direttore", "coda-conti": "Cosa c'è da guardare", "coda-macchine": "Stato delle macchine",
  "coda-vuota": "Direttore vuoto", "coda-vista": "Vista per stato o per progetto",
  "coda-vista-stato": "Vista per stato", "coda-vista-progetto": "Vista per progetto",
  "coda-giudice": "Chi decide i permessi", "coda-apri": "Apri la sessione", "coda-scrivi": "Scrivi alla sessione",
  "coda-stop": "Ferma la sessione", "coda-chiudi": "Chiudi con /fine", "coda-menu": "Altri comandi",
  "coda-checklist": "Su cosa lavorare", "coda-comando": "Comando del permesso", "coda-prove": "Prove della carta",
  // Su cosa lavorare (checklist.js)
  "checklist-corpo": "Elenco dei todo", "checklist-manda": "Manda la scelta", "checklist-avviso": "Cosa succede premendo Manda", "checklist-esci": "Avviso di Esc", "checklist-tutto": "Su tutto", "ripartenza-corpo": "Elenco dei todo",
  "ripartenza-barra": "Su cosa lavorare, chiusa", "ripartenza-apri": "Apri Su cosa lavorare", "ripartenza-riduci": "Riduci Su cosa lavorare",
  // un errore di lettura (nonLetto di comuni.js)
  "todo-errore": "Todo non letti", "todo-riprova": "Riprova", "settimana-riprova": "Riprova", "cx-riprova": "Riprova", "checklist-riprova": "Riprova", "note-riprova": "Riprova",
  // gli altri dialoghi
  "cx-elenco": "Fonti del contesto", "cx-stato": "Stato del contesto", "cx-titolo": "Titolo del contesto", "cx-chiudi": "Chiudi",
  "apri-skill": "Skill", "sk-elenco": "Elenco delle skill", "sk-categorie": "Categorie delle skill",
  "dp-elenco": "Coppie di doppioni", "dp-scartate": "Coppie scartate", "nuovo-aggiungi": "Aggiungi", "cambio-fai": "Conferma",
  "imp-versione": "Versione di Volta", "imp-grandezza": "Grandezza del testo", "imp-interlinea": "Interlinea del testo", "imp-contrasto": "Contrasto del testo", "note-elenco": "Elenco delle note", "settimana-elenco": "Elenco della settimana",
  "ms-ramo": "Ramo della sessione", "ms-cartella": "Cartella della sessione",
  "sposta-tutto-etichetta": "Sposta tutto su", "sposta-tutto": "Sposta tutto su",
  "un-chiudi": "Chiudi", "un-indietro": "Scegli un altro progetto", "un-vai": "Unisci", "un-annulla": "Annulla",
  "lt-chiudi": "Chiudi", "lt-indietro": "Scegli un altro progetto", "lt-vai": "Unisci o elimina il lotto", "lt-righe": "Progetti del lotto",
  "np-crea": "Crea il progetto", "np-chiudi": "Chiudi", "np-avviso": "Avviso del nuovo progetto", "np-nome": "Nome del progetto", "np-cosa": "Di cosa si tratta",
  "np-dove": "Dove vanno i todo", "np-cambia": "Cambia dove vanno i todo", "np-copia": "Copia privata su GitHub", "np-descrizione": "Descrizione del database", "np-esempio": "Mostrami un esempio",
  "np-manca": "Cosa manca alla descrizione", "np-annuncio": "Dove restano i todo", "np-todo": "Esempio inventato", "np-esempio-si": "Sì, è così", "np-correggi": "Correggo la descrizione",
  "rinomina-progetto": "Rinomina progetto", "rp-vai": "Controlla o rinomina", "rp-chiudi": "Chiudi", "rp-prova": "Cosa cambia",
  "rp-rifiuto": "Rifiuto di Arturo", "rp-avviso": "Avviso della rinomina",
  "du-velo": "Fondo dei dati d'uso", "du-privacy": "Pagina sulla privacy", "du-stato": "Stato dei dati d'uso", "du-errore": "Errore dei dati d'uso", "du-lotto": "Cosa parte",
  "du-si": "Sì, mandali", "du-no": "No", "du-spegni": "Spegni e cancella i dati", "du-mostra": "Fammi vedere cosa parte", "du-indietro": "Torna all'elenco", "du-corpo": "Elenco dei dati d'uso",
};
const PREFISSI = [
  ["todo-elenco-", "Elenco dei todo"], ["scheda-", "Scheda"], ["ling-l-", "Linguetta di una lista"], ["ling-x-", "Chiudi la lista"], ["dove-", "Dove nasce la sessione"], ["macchina-", "Macchina dove nasce la sessione"],
  ["sez-", "Titolo di sezione"],
  ["rep-", "Reparto"], ["reph-", "Testata del reparto"], ["rept-", "Nome del reparto"], ["repn-", "Conto del reparto"],
  ["repc-", "Comandi del reparto"], ["repm-", "Rinomina il reparto"], ["repv-", "Reparto vuoto"], ["mr-", "Voce del menu del reparto"],
  ["repa-", "Altri progetti del reparto"], ["repl-", "Dove finisce il progetto trascinato"],
  ["vgt-", "Nome del gruppo (macchina o progetto)"], ["vgn-", "Conto del gruppo"], ["vgo-", "Nota del gruppo"],
  ["vt-", "Titolo della sessione"], ["vd-", "Macchina e stato della sessione"], ["vw-", "Avviso della sessione"],
  ["pt-", "Nome del progetto"], ["ps-", "Stato del progetto"],
  ["tt-", "Testo del todo"], ["tb-", "Todo scelto"], ["tl-", "Chi lavora al todo"], ["tq-", "Scadenza del todo"],
  ["tf-", "Fascia di Da fare"], ["tp-", "Più avanti, nel gruppo di todo"], ["ta-", "Mostra gli altri todo"], ["tg-", "Pulsanti del todo"],
  ["ls-", "Voce della lista della sessione"], ["ls-n-", "Numero della voce"], ["ls-t-", "Testo della voce"], ["ls-p-", "Progetto della voce"],
  ["ls-l-", "Chi lavora alla voce"], ["ls-q-", "Scadenza della voce"], ["ls-f-", "Filone della lista"], ["ls-ok-", "Segna fatto"],
  ["ls-o-", "Fai ora"], ["ls-v-", "Voce partita o mandata"], ["ls-e-", "Voce non arrivata"], ["ls-st-", "Stato della voce"], ["ls-d-", "Voce aperta"],
  ["ls-s-", "Perché della voce"], ["ls-c-", "Nota sulla voce"], ["ls-m-", "Nota scritta sulla voce"],
  ["gt-", "Nome del gruppo di todo"], ["gn-", "Conto del gruppo di todo"],
  ["st-", "Titolo del suggerimento"], ["sx-", "Testo del suggerimento"],
  ["vr-", "Riga di sessione"], ["va-", "Azioni della sessione"], ["vc-", "Comandi della sessione"], ["vx-", "Togli la sessione"], ["vf-", "Sessioni ferme"],
  ["vg-", "Comando della sessione"], ["vl-", "Anteprima della sessione"], ["v-", "Sessione"],
  ["li-", "Linea del progetto"], ["li-s-", "Ritmo dei progetti"], ["li-f-", "Apri i sottoprogetti"], ["rm-s-", "Sottoprogetto"], ["rm-p-", "Sessione del progetto"], ["rm-r-", "Ramo del progetto"], ["rm-c-", "Comandi del todo"], ["rm-n-", "Scadenza e chi lo fa"], ["rm-fatto-", "Segna come fatto"], ["rm-lavora-", "Lavoraci"], ["rm-altro-", "Altro sul todo"], ["rm-riapri-", "Riapri il todo"], ["sp-", "Progetto dove spostare"], ["rm-t-", "Todo del progetto"], ["linee-l-", "Voce della legenda"], ["nodi-l-", "Voce della legenda"], ["nodi-t-", "Tappa del progetto"], ["nodi-d-", "Dividi per"], ["nodi-o-", "Ordine dall'alto"], ["nodi-v-", "Mostra"], ["nodi-a-", "Tema"], ["nodi-s-", "Tema del progetto"], ["no-", "Progetto nella mappa"], ["casa-vista-", "Vista dei progetti"], ["casa-", "Tessera del progetto"], ["p-", "Progetto"], ["g-", "Gruppo di todo"], ["t-", "Todo"], ["c-", "Casella del todo"],
  ["l-", "Lavoraci"], ["tx-", "Scarta il todo"], ["m-", "Altro sul todo"], ["s-", "Suggerimento"],
  ["vacc-", "Sessione scelta"], ["vgh-", "Gruppo di sessioni"], ["vgl-", "Arrivo nel gruppo"], ["volta-", "Tutte le sessioni"],
  // il Direttore
  ["coda-g-", "Gruppo del Direttore"], ["coda-g-p:", "Progetto nel Direttore"], ["coda-sez-", "Lista del Direttore"],
  ["coda-sez-sessioni", "Sessioni"], ["coda-sez-compiti", "Compiti"],
  ["coda-r-", "Riga del Direttore"], ["coda-r-s:", "Sessione nel Direttore"], ["coda-r-g:", "Permesso approvato"],
  ["coda-rt-", "Titolo della carta"], ["coda-q-", "Comandi rapidi"], ["coda-q-apri-", "Apri"], ["coda-q-scrivi-", "Scrivi alla sessione"],
  ["coda-q-stop-", "Ferma"], ["coda-q-chiudi-", "Chiudi con /fine"], ["coda-q-menu-", "Altri comandi"], ["coda-q-si-", "Approva"],
  ["coda-q-no-", "Nega"], ["coda-q-nota-", "Nota"], ["coda-q-fatto-", "Già fatto"], ["coda-q-scarta-", "Scarta"],
  ["coda-a-", "Risposta della carta"], ["coda-vista-", "Vista"], ["coda-a-apri", "Apri"], ["coda-a-rac", "Rispondi con la raccomandata"], ["coda-a-nota", "Nota"],
  ["coda-a-fatto", "Già fatto"], ["coda-a-scarta", "Scarta"], ["coda-m-", "Macchina"], ["coda-prova-", "Prova della carta"],
  // Su cosa lavorare
  ["ck-", "Todo da scegliere"], ["ck-t-", "Testo del todo"], ["ck-c-", "Casella del todo"], ["ck-f-", "Filone"], ["ck-fn-", "Nome del filone"], ["ck-g-", "Comando sul todo"], ["ck-n-", "Nota sul todo"], ["ck-o-", "Fai ora"], ["ck-p-", "Voce partita"], ["ck-e-", "Voce non arrivata"],
  // gli altri dialoghi e i menu
  ["compito-r-", "Dove parte la richiesta"], ["cp-", "Progetto da scegliere"],
  ["cx-", "Fonte del contesto"], ["cx-t-", "Nome della fonte"], ["cx-d-", "Dettaglio della fonte"], ["cx-v-", "Anteprima della fonte"],
  ["cx-a-", "Apri la fonte"], ["cx-r-", "Riga dell'anteprima"], ["cx-w-", "Avviso del contesto"],
  ["sk-", "Skill"], ["sk-cat-", "Categoria di skill"], ["sk-copia-", "Copia il comando"],
  ["dp-", "Coppia di doppioni"], ["dp-via-", "Coppia scartata"],
  ["np-dove-", "Dove tieni le cose da fare"], ["np-todo-", "Todo inventato"],
  ["acceso-", "Pulsante acceso dalla tastiera"], ["un-", "Progetto da unire"], ["un-r-", "Cosa cambia"], ["un-a-", "Avviso dell'unione"],
  ["lt-", "Progetto che resta"], ["lt-r-", "Progetto del lotto"], ["lt-x-", "Togli dal lotto"], ["lt-a-", "Avviso del lotto"],
  ["n-", "Scelta del todo"], ["ms-", "Voce del menu della sessione"], ["mp-", "Voce del menu del progetto"],
  ["note-filtro-", "Filtro delle note"], ["note-riga-", "Nota"],
  ["r-", "Proposta della settimana"], ["r-punto-", "Comando della proposta"], ["r-altri-", "Mostra le altre"],
  ["sposta-", "Macchina dove spostare"], ["sposta-tutto-", "Macchina dove spostare tutto"],
];

// Il nome di un elemento dal suo id, o null se l'id non è fra quelli di Arturo. Fra i prefissi vince il più lungo.
export function nomeElemento(id) {
  const k = String(id ?? "");
  if (Object.hasOwn(NOMI_ELEMENTO, k)) return NOMI_ELEMENTO[k];
  let meglio = null;
  for (const [p, n] of PREFISSI) if (k.startsWith(p) && (!meglio || p.length > meglio[0].length)) meglio = [p, n];
  return meglio?.[1] ?? null;
}

// Le parti del layout e il loro blocco: la radice di ogni parte ha l'id misura-<parte> (main.js).
const RADICE = "misura-";
const PARTE_BLOCCO = { marchio: "marchio", barra: "progetti", piede: "piede", testata: "testata", todo: "pannello",
  stato: "stato", benvenuto: "benvenuto", casa: "tessere" };

// L'elemento più piccolo sotto il punto, fra quelli che la finestra riporta: { id, nome, blocco, parte,
// rettangolo } oppure null. Restano fuori gli elementi del velo stesso (own, nota-*) e quelli vuoti. A pari
// area vince chi è disegnato dopo, cioè chi sta dentro. La parte viene dalla radice della stessa vista: due
// parti possono usare lo stesso id (chiedi sta nel piede e nella testata), e il nome le distingue.
export function elementoSotto(punto, elementi) {
  if (!punto) return null;
  const validi = (elementi ?? []).filter((e) => e && typeof e.id === "string" && !e.own && !e.id.startsWith("nota-") &&
    e.width > 0 && e.height > 0);
  const qui = validi.filter((e) => punto.x >= e.x && punto.x < e.x + e.width && punto.y >= e.y && punto.y < e.y + e.height);
  if (!qui.length) return null;
  // Prima la vista disegnata in cima al punto (un dialogo sopra il Direttore, 22/11/2026: vinceva la riga sotto
  // il dialogo, più piccola), poi l'elemento più piccolo dentro quella vista.
  const cima = qui.reduce((a, b) => ((b.order ?? 0) > (a.order ?? 0) ? b : a));
  const sotto = qui.filter((e) => e.view === cima.view)
    .sort((a, b) => a.width * a.height - b.width * b.height || (b.order ?? 0) - (a.order ?? 0));
  const e = sotto[0];
  if (!e) return null;
  const radice = e.id.startsWith(RADICE) ? e : validi.find((x) => x.view === e.view && x.id.startsWith(RADICE));
  // Senza una parte del layout (il Direttore, un dialogo, un menu), la schermata dalla radice della stessa vista:
  // l'elemento più grande della vista con un id di SCHERMATE.
  const schermo = radice ? null : (Object.hasOwn(SCHERMATE, e.id) ? e : validi.filter((x) => x.view === e.view && Object.hasOwn(SCHERMATE, x.id))
    .sort((a, b) => b.width * b.height - a.width * a.height)[0] ?? null);
  if (schermo) {
    const blocco = schermo.id === "coda" ? "direttore" : "dialogo";
    const nomeSchermo = SCHERMATE[schermo.id];
    const proprio = e === schermo ? null : nomeElemento(e.id);
    return { id: e.id, nome: proprio ? `${proprio} · ${nomeSchermo}` : nomeSchermo, blocco, parte: schermo.id,
      rettangolo: rett(Math.round(e.x), Math.round(e.y), Math.round(e.width), Math.round(e.height)) };
  }
  const parte = radice ? radice.id.slice(RADICE.length) : null;
  const blocco = PARTE_BLOCCO[parte] ?? null;
  const nomeBlocco = blocco ? NOMI_BLOCCO[blocco] : null;
  const proprio = e === radice ? null : nomeElemento(e.id);
  const nome = proprio ? (nomeBlocco ? `${proprio} · ${nomeBlocco}` : proprio) : (nomeBlocco ?? e.id);
  return { id: e.id, nome, blocco, parte: blocco ? parte : null,
    rettangolo: rett(Math.round(e.x), Math.round(e.y), Math.round(e.width), Math.round(e.height)) };
}

// Il riquadro da disegnare attorno a ciò che sta sotto il puntatore, alla maniera di Agentation: { blocco,
// parte, elemento, nome, rettangolo, fasce, etichetta }. Prima l'elemento (riga, bottone, scheda), se la
// finestra li riporta; altrimenti la parte, da regione(). Le fasce sono i quattro rettangoli del velo
// attorno al riquadro, che resta così in piena luce. null senza elemento né regione: il velo resta intero e il clic sceglie il punto.
const ALTEZZA_ETICHETTA = 22;
export function evidenza(punto, m, elementi = []) {
  const f = m?.finestra;
  if (!punto || !f) return null;
  const r = regione(punto, m);
  const el = elementoSotto(punto, elementi);
  if (!el && !r?.rettangolo) return null;
  const q = el ? el.rettangolo : r.rettangolo, W = f.larghezza, H = f.altezza;
  const blocco = el?.blocco ?? r?.blocco ?? null;
  const fasce = [rett(0, 0, W, q.y), rett(0, q.y + q.altezza, W, H - q.y - q.altezza),
    rett(0, q.y, q.x, q.altezza), rett(q.x + q.larghezza, q.y, W - q.x - q.larghezza, q.altezza)]
    .filter((x) => x.larghezza > 0 && x.altezza > 0);
  const nome = el ? el.nome : (NOMI_BLOCCO[blocco] ?? blocco);
  // L'etichetta sta sopra il riquadro; in cima alla finestra va sotto, se il riquadro è basso (un bottone
  // resta leggibile), altrimenti dentro. A destra non esce dalla finestra: la larghezza è una stima dal nome.
  const sopra = q.y >= ALTEZZA_ETICHETTA + 2;
  const sotto = !sopra && q.altezza < 60 && q.y + q.altezza + ALTEZZA_ETICHETTA + 2 <= H;
  const larga = Math.round(String(nome).length * 6.6 + 16);
  const dentro = !sopra && !sotto;
  return { blocco, parte: el ? el.parte : r.parte, elemento: el ? { id: el.id, nome: el.nome, rettangolo: q } : null,
    nome, rettangolo: q, fasce,
    etichetta: { x: Math.max(0, Math.min(q.x, W - larga - 4 - (dentro ? 4 : 0))),
      y: sopra ? q.y - ALTEZZA_ETICHETTA - 2 : (sotto ? q.y + q.altezza + 2 : q.y + 4), dentro } };
}

// Il terminale sotto la nota, quando il punto cade sulla sessione: le ultime `n` righe non vuote del testo.
export function ultimeRighe(testo, n = 40) {
  const righe = String(testo ?? "").replace(/\r/g, "").split("\n");
  while (righe.length && !righe[righe.length - 1].trim()) righe.pop();
  return righe.slice(-n).join("\n");
}

// Il progetto a cui va la nota: quello scelto in arturo.json (note_progetto), altrimenti quello aperto.
export const progettoNota = (scelto, aperto) => (scelto || aperto || null);

// I tipi di nota, gli intenti di Agentation in italiano: le pastiglie sopra il campo, nell'ordine.
export const TIPI = [
  { id: "correggere", etichetta: "Correggere" },
  { id: "cambiare", etichetta: "Cambiare" },
  { id: "domanda", etichetta: "Domanda" },
  { id: "va-bene", etichetta: "Va bene così" },
];
export const TIPO_PREDEFINITO = "correggere";
const tipoValido = (t) => (TIPI.some((x) => x.id === t) ? t : TIPO_PREDEFINITO);
export const etichettaTipo = (t) => TIPI.find((x) => x.id === tipoValido(t)).etichetta;
// Gli stati aperti e il dove vuoto: bin/note_finestra.py ne tiene una copia, e HZ32 le confronta.
export const APERTE = new Set(["aperta", "presa"]);
export const VUOTO = { blocco: null, parte: null, elemento: null, terminale: null, titolo: null, cwd: null, testo_terminale: null };

// L'ultimo pezzo di un percorso: l'id della nota è il nome della sua cartella.
const ultimo = (c) => String(c ?? "").split(/[\\/]/).filter(Boolean).pop() ?? null;

// { dati, argv } oppure null se il testo è vuoto. argv è null senza progetto: la nota resta nella cartella.
// nota.json versione 2: id, numero fra le note aperte, tipo, dove, stato, filo delle risposte, todo.
// `scatto`: finestra.png c'è; senza, screenshot è null e la riga del todo non la promette.
// `chi`: l'autore, cioè chi usa la finestra (chiave chi di arturo.json; senza, il nome di serie).
export const AUTORE_DI_SERIE = "tu";
export function nota({ testo, x, y, larghezza, altezza, progetto, cartella, schermo, quando, dove, tipo, numero, chi, scatto }) {
  const t = String(testo ?? "").replace(/\s+/g, " ").trim();
  if (!t) return null;
  const punto = { x: Math.round(x), y: Math.round(y) };
  const finestra = { larghezza: Math.round(larghezza), altezza: Math.round(altezza) };
  const k = tipoValido(tipo);
  const dati = { versione: 2, id: ultimo(cartella), numero: Number.isInteger(numero) ? numero : 1, quando, tipo: k,
    testo: t, punto, finestra, progetto: progetto || null, schermo: schermo || null, dove: { ...VUOTO, ...(dove ?? {}) },
    stato: "aperta", chiusa_quando: null, riassunto: null, motivo: null,
    filo: [{ chi: chi || AUTORE_DI_SERIE, quando, testo: t }], todo: null, screenshot: scatto ? "finestra.png" : null };
  const breve = t.length > 110 ? t.slice(0, 110).replace(/\s+\S*$/, "") + "…" : t;
  const riga = `Tipo: ${etichettaTipo(k).toLowerCase()}. Punto ${punto.x},${punto.y} su una finestra di ${finestra.larghezza}x${finestra.altezza}` +
    (schermo ? `, schermata ${schermo}` : "") +
    (dove?.blocco ? `, parte ${dove.blocco}` : "") +
    (dove?.elemento?.id ? `, su ${dove.elemento.nome ?? dove.elemento.id} (${dove.elemento.id})` : "") + (dove?.cwd ? ` (terminale in ${dove.cwd})` : "") +
    `. ${scatto ? "Nota e screenshot" : "Nota, senza screenshot,"} in ${cartella}. Per partire: arturo note mostra ${dati.id}`;
  const argv = progetto
    ? ["aggiungi", "--progetto", progetto, "--chi", "io", "--quando", "oggi", "--note", riga, "--json", "--", `Nota sulla finestra: ${breve}`]
    : null;
  return { dati, argv };
}

// Il testo di un nota.json, versione 1 o 2, come nota versione 2; null se non si legge. Una nota versione 1
// è aperta, di tipo predefinito, senza dove, col suo testo come prima voce del filo, a nome di `chi`.
export function leggiNota(testo, id, chi) {
  let d;
  try { d = JSON.parse(testo); } catch { return null; }
  if (!d || typeof d !== "object" || !d.punto || !d.finestra || typeof d.testo !== "string") return null;
  const filo = Array.isArray(d.filo) && d.filo.length ? d.filo : [{ chi: chi || AUTORE_DI_SERIE, quando: d.quando ?? null, testo: d.testo }];
  return { ...d, versione: 2, id: d.id || id, numero: Number.isInteger(d.numero) ? d.numero : null,
    tipo: tipoValido(d.tipo), dove: { ...VUOTO, ...(d.dove ?? {}) },
    stato: Object.hasOwn(STATI, d.stato) ? d.stato : "aperta",
    chiusa_quando: d.chiusa_quando ?? null, riassunto: d.riassunto ?? null, motivo: d.motivo ?? null,
    filo, todo: d.todo ?? null };
}

// Le note aperte o prese di un progetto, nell'ordine dei numeri. Una nota senza numero (versione 1) prende
// il primo libero, nell'ordine in cui è nata, così ogni segno ha un numero e due segni non lo dividono.
// Due note nate su due macchine possono avere lo stesso numero (volta_note.py le porta l'una dall'altra):
// lo tiene la più vecchia, la più nuova prende il primo libero.
export function noteAperte(lista, progetto) {
  const qui = (lista ?? []).filter((n) => n && APERTE.has(n.stato) && (n.progetto || null) === (progetto || null))
    .sort((a, b) => String(a.quando ?? a.id).localeCompare(String(b.quando ?? b.id)));
  const presi = new Set(qui.map((n) => n.numero).filter(Number.isInteger));
  const tenuti = new Set();
  let libero = 1;
  const out = qui.map((n) => {
    if (Number.isInteger(n.numero) && !tenuti.has(n.numero)) { tenuti.add(n.numero); return n; }
    while (presi.has(libero)) libero++;
    presi.add(libero);
    return { ...n, numero: libero };
  });
  return out.sort((a, b) => a.numero - b.numero);
}

// Il numero di una nota nuova: uno più del più alto fra le aperte, 1 se non ce ne sono.
export const prossimoNumero = (aperte) => (aperte ?? []).reduce((m, n) => Math.max(m, n.numero ?? 0), 0) + 1;

// Dove sta il segno di una nota sulla finestra di adesso: il punto riportato in scala se la finestra è
// cambiata, e tenuto dentro i bordi.
export function segno(n, finestra) {
  const f = n.finestra, W = finestra?.larghezza, H = finestra?.altezza;
  if (!W || !H || !f?.larghezza || !f?.altezza) return { x: n.punto.x, y: n.punto.y };
  const dentroDi = (v, max) => Math.min(Math.max(Math.round(v), 0), max - 1);
  return { x: dentroDi(n.punto.x * W / f.larghezza, W), y: dentroDi(n.punto.y * H / f.altezza, H) };
}

// Lo script che legge in un colpo tutte le note: [[id, testo di nota.json], ...], in ordine di nome. Lo
// lancia il Python di arturo.json, perché i mod di Herdr non leggono le cartelle senza un permesso.
export const LEGGI_NOTE = [
  "import json, os, sys",
  "d = sys.argv[1]",
  "o = []",
  "for n in (sorted(os.listdir(d)) if os.path.isdir(d) else []):",
  "    try:",
  "        with open(os.path.join(d, n, 'nota.json'), encoding='utf-8') as f: o.append([n, f.read()])",
  "    except OSError: pass",
  "print(json.dumps(o))",
].join("\n");

// L'elenco delle note (⌘⇧E, noteui.js). L'età di una nota: "adesso", "12 min fa", "3 ore fa", "ieri",
// "4 giorni fa"; vuota se una delle due date non si legge.
export function eta(quando, ora) {
  const t = Date.parse(quando ?? ""), n = ora instanceof Date ? ora.getTime() : Date.parse(ora ?? "");
  if (!Number.isFinite(t) || !Number.isFinite(n)) return "";
  const min = Math.max(0, Math.floor((n - t) / 60000));
  if (min < 1) return "adesso";
  if (min < 60) return `${min} min fa`;
  const ore = Math.floor(min / 60);
  if (ore < 24) return ore === 1 ? "1 ora fa" : `${ore} ore fa`;
  const g = Math.floor(ore / 24);
  return g === 1 ? "ieri" : `${g} giorni fa`;
}

export const STATI = { aperta: "Aperta", presa: "Claude ci lavora", risolta: "Risolta", scartata: "Scartata" };
const vociClaude = (n) => (n.filo ?? []).filter((v) => v.chi === "claude");

// Le righe dell'elenco per un progetto: prima le aperte coi numeri dei segni, poi, con filtro "tutte", le
// chiuse dalla più recente. Una chiusa non ha numero: il suo l'ha già ripreso una nota nuova.
export function righeElenco(lista, progetto, filtro, ora, chi = "Arturo") {
  const qui = (lista ?? []).filter((n) => n && (n.progetto || null) === (progetto || null));
  const recente = (n) => String(n.chiusa_quando ?? n.quando ?? n.id);
  const chiuse = filtro === "tutte"
    ? qui.filter((n) => !APERTE.has(n.stato)).sort((a, b) => recente(b).localeCompare(recente(a))) : [];
  return [...noteAperte(qui, progetto), ...chiuse].map((n) => {
    const aperta = APERTE.has(n.stato);
    const claude = vociClaude(n);
    return { id: n.id, numero: aperta ? n.numero : null, aperta, stato: n.stato, etichettaStato: n.stato === "presa" ? `${chi} ci lavora` : STATI[n.stato],
      tipo: etichettaTipo(n.tipo), testo: n.testo, risposta: claude.length ? claude[claude.length - 1].testo : null,
      chiusura: n.riassunto ?? n.motivo ?? null, filo: n.filo ?? [],
      eta: eta(aperta ? n.quando : (n.chiusa_quando ?? n.quando), ora) };
  });
}

// Quante note ha un progetto: { aperte, tutte }.
export function contaNote(lista, progetto) {
  const qui = (lista ?? []).filter((n) => n && (n.progetto || null) === (progetto || null));
  return { aperte: qui.filter((n) => APERTE.has(n.stato)).length, tutte: qui.length };
}

// Rispondi, Risolta e Scarta senza la CLI di Arturo (F5 del piano, #6827): la nota com'è dopo il gesto, da
// scrivere in nota.json. Copia di rispondi() e chiudi() di bin/note_finestra.py, senza il todo, che senza
// Arturo non c'è. { nota } oppure { errore }: una nota già chiusa non si chiude due volte, e una risposta vuole
// il testo. verbo: rispondi, risolvi o scarta. quando: l'ora del gesto, come toISOString().
export function gestoLocale(n, verbo, testo, chi, quando) {
  if (!n) return { errore: "la nota non c'è più" };
  const t = String(testo ?? "").replace(/\s+/g, " ").trim();
  const v = t ? { chi: chi || AUTORE_DI_SERIE, quando, testo: t } : null;
  if (verbo === "rispondi") {
    if (!v) return { errore: "scrivi la risposta" };
    return { nota: { ...n, filo: [...(n.filo ?? []), v] } };
  }
  const stato = verbo === "risolvi" ? "risolta" : verbo === "scarta" ? "scartata" : null;
  if (!stato) return { errore: `gesto sconosciuto: ${verbo}` };
  if (!APERTE.has(n.stato)) return { errore: `la nota ${n.id} è già ${n.stato}` };
  return { nota: { ...n, stato, chiusa_quando: quando, riassunto: stato === "risolta" ? (t || null) : null,
    motivo: stato === "scartata" ? (t || null) : null, filo: v ? [...(n.filo ?? []), v] : (n.filo ?? []) } };
}

// Le risposte di Claude già viste, per nota: { id: quante }. Le note con più risposte di prima sono quelle
// da annunciare; alla prima lettura (prima null) nessuna, se no ogni avvio annuncerebbe tutto.
export const risposteClaude = (lista) => Object.fromEntries((lista ?? []).map((n) => [n.id, vociClaude(n).length]));
export function risposteNuove(prima, lista) {
  if (!prima) return [];
  return (lista ?? []).filter((n) => vociClaude(n).length > (prima[n.id] ?? 0));
}
