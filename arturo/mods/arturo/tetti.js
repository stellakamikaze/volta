// I tetti di tempo di Volta e le attese che li superano: quanto aspetta un comando, quando un'attesa è appesa, quanto
// ha dormito il computer, quali lavori tengono occupata la finestra. Modulo puro, senza herdr. Fino al 25/12/2026 stava
// in sessioni.js (#7027).

// I tetti di tempo di Volta, in secondi: una tabella sola per il mod JS e per gli script Python (#5581,
// 17/11/2026). Sta da sola in un modulo senza import, così la carica chiunque. volta_sonda.py legge
// l'oggetto TETTI di questo file come JSON: fra le due graffe di TETTI
// solo JSON, chiavi fra virgolette e niente commenti.
//
// `comandi`: quanto Volta aspetta un comando (exec di Herdr), tutti (#6910). Allo scadere Herdr uccide il figlio
// col suo gruppo sui Mac (src/mods.rs, #7023), e su Windows solo il figlio diretto: lì hc, ssh e claude lanciati da
// Python restano orfani. Per questo Volta passa a ogni suo script `--entro`, il tetto meno `margine`: Python si ferma
// prima e chiude da sé i suoi figli. Le voci senza `--entro`: `arturo*` (la CLI di Arturo, che non lo conosce; nella
// barra sono tre di fila, LETTURA_MS di barra.js), `mod` e `mod_stato` (volta_mod.py, che ha i suoi tetti), `skill`
// (nessun figlio), `riga` (poche righe di Python con -c), `scatto` (lo screenshot di una nota),
// `cartella_base` (la scelta nel benvenuto: macOS può chiedere un permesso su Documenti) e `sistema` (open, defaults, rundll32).
// `fasi`: i tetti dentro Python. Le somme stanno sotto i comandi (il banco HZ42 tiene i conti):
// nasci aspetta macchine + servizio + nascita, Riavvia servizio + azione, gli altri gesti azione.
// `risveglio`: dopo il sonno del Mac, l'attesa di una macchina prima di nascere, solo nel tempo che avanza (#7297).
// Lo spostamento (volta_sposta.py) lavora staccato, senza la scadenza del comando: `pacco` per ogni pezzo
// che viaggia, `prepara` per la cartella sulla macchina d'arrivo (`clone` il git clone lì dentro), `agenti`
// per una lettura di claude agents, `riparte` per l'attesa della sessione ripresa. Il capo (volta_capo.py)
// gira da launchd: `todo`, `lettura_capo` (la sonda delle sessioni) e `modello` (claude -p).
// `dorme` e `riprova`: una macchina che non ha risposto all'ultima lettura si legge col tetto corto
// `dorme` (il giro non aspetta 40 s un Mac che dorme), e col tetto pieno solo ogni `riprova` secondi.
export const TETTI = {
  "margine": 5,
  "fasi": {
    "macchine": 15,
    "servizio": 120,
    "nascita": 180,
    "risveglio": 60,
    "azione": 60,
    "lettura": 45,
    "margine_lettura": 3,
    "chiamata_note": 25,
    "giro_note": 50,
    "giro_davanti": 40,
    "remoto": 40,
    "pacco": 300,
    "prepara": 360,
    "clone": 300,
    "agenti": 15,
    "riparte": 90,
    "todo": 120,
    "lettura_capo": 120,
    "modello": 300,
    "dorme": 5,
    "silenzio": 20,
    "riprova": 600
  },
  "comandi": {
    "volta": 60,
    "note": 60,
    "davanti": 60,
    "prova": 60,
    "capo": 60,
    "apri": 150,
    "apri_riavvia": 210,
    "azione": 90,
    "respawn": 210,
    "cambia": 90,
    "ripresa": 90,
    "giudice": 90,
    "rimisura": 90,
    "nasci": 360,
    "sposta": 60,
    "congeda": 400,
    "rispondi": 400,
    "inizia": 400,
    "carte": 15,
    "registro": 15,
    "uso": 60,
    "microfono": 30,
    "porta": 60,
    "compito": 30,
    "esempio": 60,
    "centro": 120,
    "arturo": 45,
    "arturo_nuovo": 30,
    "arturo_rinomina": 60,
    "arturo_unisci_prova": 90,
    "arturo_unisci": 420,
    "mod": 480,
    "mod_stato": 20,
    "skill": 15,
    "riga": 15,
    "scatto": 30,
    "cartella_base": 60,
    "sistema": 10
  }
};

// Il tetto di un comando in millisecondi, per exec.
export function tettoDi(nome) {
  return TETTI.comandi[nome] * 1000;
}

// Gli argomenti `--entro` per lo script: il tetto del comando meno il margine, in secondi. Vanno subito
// dopo il percorso dello script, prima del sottocomando.
export function entroDi(nome) {
  return ["--entro", String(TETTI.comandi[nome] - TETTI.margine)];
}

// Le attese del mod (#6109, 19/11/2026). Un lavoro "in corso" (un exec, una lettura, uno Sposta) tiene un
// campo acceso finché non torna. Se non torna mai (un exec appeso, un cx.sleep cancellato da un ricarico) il
// campo restava acceso, e quel lavoro non ripartiva più fino al ricarico del mod: è successo il 18/11 al giro
// della barra (VM48). Ogni attesa vale l'ora di partenza: un campo (`this.x = ora`) o una mappa
// (`this.x[k] = ora`). liberaAppese spegne quelle accese da due tetti o più e le elenca per il registro.
// lascia spegne un'attesa solo se è ancora la sua: un'attesa vecchia che torna tardi non spegne la nuova.
// Un valore che non è un numero (true, un indirizzo) non scade mai.
export const appesa = (da, tetto, ora = Date.now()) => typeof da === "number" && ora - da >= 2 * tetto;

// Il sonno del Mac non è un'attesa appesa (#6107, 21/11/2026). Col coperchio chiuso un portatile dorme e si
// sveglia pochi secondi ogni tanto: l'orologio salta di minuti, ma il lavoro in corso non è andato avanti
// e torna da sé poco dopo il risveglio. Dal 19 al 21/11 su un portatile 18 "giro appeso" su 25 erano sonni, e a
// ogni risveglio partiva un secondo giro accanto al primo. Il mod conta il tempo da sveglio: un salto fra
// due battiti del timer più lungo del passo più SONNO_MS è un sonno, e i suoi millisecondi si tolgono
// dall'età di ogni attesa partita prima. L'ora di partenza non si tocca: `lascia` la usa per riconoscere
// la sua attesa. SONNO_MS è basso perché un portatile fa anche sonni di 27 s, uno dopo l'altro (20/11, 23:16).
export const SONNO_MS = 10000;
// I millisecondi dormiti fra il battito di `prima` e quello di `ora`; 0 da svegli o al primo battito.
export const dormito = (prima, ora, passo) => (typeof prima === "number" && ora - prima > passo + SONNO_MS ? ora - prima - passo : 0);
// `sonni`: [{ fine, ms }], i sonni visti. Quanti millisecondi ha dormito un'attesa partita a `da`.
export const dormitiDa = (da, sonni = []) => sonni.reduce((n, s) => (s.fine > da ? n + s.ms : n), 0);

// `tetti`: { campo: ms } con il tetto di ogni attesa. Torna [{ attesa, chiave?, ms }] delle attese spente;
// `ms` è il tempo da sveglio.
export function liberaAppese(o, tetti, ora = Date.now(), sonni = []) {
  const via = [];
  const sveglia = (da) => (typeof da === "number" ? ora - dormitiDa(da, sonni) : ora);
  for (const [campo, tetto] of Object.entries(tetti)) {
    const v = o?.[campo];
    if (v && typeof v === "object") {
      for (const [k, da] of Object.entries(v)) if (appesa(da, tetto, sveglia(da))) { delete v[k]; via.push({ attesa: campo, chiave: k, ms: sveglia(da) - da }); }
    } else if (appesa(v, tetto, sveglia(v))) {
      o[campo] = false;
      via.push({ attesa: campo, ms: sveglia(v) - v });
    }
  }
  return via;
}

// Spegne l'attesa `campo` (o la voce `k` della mappa `campo`) se vale ancora `mio`, l'ora con cui è partita.
export function lascia(o, campo, mio, k = undefined) {
  if (k === undefined) { if (o[campo] === mio) o[campo] = false; }
  else if (o[campo]?.[k] === mio) delete o[campo][k];
}

// Il mod non si aggiorna a metà di un lavoro (#5582, 27/11/2026). Con dirama.py il mod si ricarica su tutte le
// macchine insieme, e una ricarica a metà lascia una scheda aperta senza Claude, un congedo o uno Sposta a metà.
// volta.js scrive in cacheVolta()/occupato.json i lavori in corso, e volta_mod.py controlla rimanda
// l'installazione finché la lista non è vuota. Le letture (giro dell'elenco, note, microfono) non contano:
// una ricarica le rifà da sola. I campi sono quelli di Volta in volta.js: numeri, true o mappe per chiave.
export const LAVORI_OCCUPATO = ["apro", "veglio", "faccio", "sposto", "spostando", "codaSposta", "porto", "inizio", "congedo",
  "escono", "autoLavora", "staccoLavora", "riaggancioLavora", "vuoteLavora", "allineaLavora", "orfaniLavora", "handoffLavora"];
export function lavoriInCorso(o, campi = LAVORI_OCCUPATO) {
  return campi.filter((c) => { const v = o?.[c]; return v && typeof v === "object" ? Object.keys(v).length > 0 : Boolean(v); });
}
// Mentre lavora, il file si riscrive ogni OCCUPATO_RISCRIVI_MS: volta_mod.py ignora un file più vecchio di 30 s
// (Volta chiusa o mod fermo). `da` è l'inizio dei lavori di fila: dopo 30 minuti volta_mod.py lo vede appeso.
export const OCCUPATO_RISCRIVI_MS = 10000;
// Il contenuto nuovo di occupato.json, o null se il file non va riscritto. `prima`: l'ultimo scritto.
export function occupatoDa(lavori, prima, ora = Date.now()) {
  const uguale = prima && prima.lavori.join() === lavori.join();
  if (uguale && (!lavori.length || ora - prima.scritto < OCCUPATO_RISCRIVI_MS)) return null;
  return { lavori, scritto: ora, da: lavori.length ? (prima?.lavori.length ? prima.da : ora) : null };
}
