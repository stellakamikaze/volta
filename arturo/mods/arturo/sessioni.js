

// Volta: le sessioni di Claude di tutte le macchine, come le scrive volta_sonda.py volta.
// Modulo puro, senza herdr: raggruppa, ordina, scrive le frasi e decide cosa fa un clic. Non importa niente: è la base dei
// moduli puri nati da qui il 25/12/2026 (#7027), aggancio.js, coda-logica.js, compito-logica.js, congedo-logica.js e
// progetti-logica.js. I tetti di tempo stanno in tetti.js.
// Lo prova il banco HZ17-HZ19 con node (tests/test_herdr_2026_11_08.py).
//
// Una riga del file (~/.cache/volta/sessioni.json, campo "sessioni"; l'elenco intero dei campi sta in RIGA_VUOTA):
// { macchina, host, questa, sessionId, id, nome, progetto, titolo, stato: aspetta|lavora|ferma|errore,
//   tipo: background|interattiva, attach: argv | null, cartella, ultimo, risposta, azione, vecchia?,
//   daPortare?: il nome scritto dalla persona che Claude Code non ha ancora (rinomina, #5292),
//   daIniziare?: il progetto dato dalla persona da cui la sessione non è ancora ripartita (/inizio, #5465),
//   carta?: la carta della Coda (#5719) { tipo, fonte, quando, esito, domanda, opzioni, raccomandazione,
//   prove, link, menu }, scritta da hooks/carta-sessione.py quando la sessione chiede qualcosa }

// sessioni.json ha una versione e una sola lettura (#5584, 27/11/2026): documento() di volta_sonda.py scrive
// { versione, letto, macchine, sessioni }, e ogni parte del mod lo legge da normalizza(). I campi di una riga
// stanno in RIGA_VUOTA, col valore che righe() scrive quando la sessione non li ha: un campo nuovo va in
// righe() e qui insieme, e HZ231 confronta le due liste. Un file senza versione è della versione 1.
export const VERSIONE_SESSIONI = 1;
export const RIGA_VUOTA = Object.freeze({
  macchina: "", host: null, questa: false, sessionId: "", id: "", nome: "", progetto: null, titolo: null, sintesi: null,
  stato: "ferma", aspetta: null, tipo: "interattiva", attach: null, terminale: null, cartella: null, ultimo: null, nata: "", lavoraIn: "", ramo: "",
  cartellaViva: null, risposta: "", azione: "", interazione: "", coda: "", chi: "", fineFatta: false, persona: "",
  nomeDato: "", primo: "", errore: null, fineErrata: "", riuscita: "", ripresa: [], congedo: false, daPortare: null, daIniziare: null,
  carta: null, ripartenza: null, giudizi: null, chiusa: false, dorme: false,
});
// Una riga che viene da una lettura di prima, per una macchina che non risponde (documento() di volta_sonda.py).
export const RIGA_FACOLTATIVI = ["vecchia"];
export const MACCHINA_VUOTA = Object.freeze({ macchina: "", host: null, questa: false });
export const MACCHINA_FACOLTATIVI = ["alias", "nascita", "giudice", "irraggiungibile"];
const ogg = (x) => Boolean(x) && typeof x === "object" && !Array.isArray(x);
// Il file letto, nella forma di questa versione: liste sempre presenti, righe senza id tolte, ogni campo di
// RIGA_VUOTA presente. I campi che il mod non conosce restano.
export function normalizza(d) {
  const o = ogg(d) ? d : {};
  const versione = Number.isInteger(o.versione) && o.versione > 0 ? o.versione : 1;
  const macchine = (Array.isArray(o.macchine) ? o.macchine : []).filter(ogg).map((m) => ({ ...MACCHINA_VUOTA, ...m }));
  const sessioni = (Array.isArray(o.sessioni) ? o.sessioni : []).filter((s) => ogg(s) && typeof s.id === "string" && s.id)
    .map((s) => { const r = { ...RIGA_VUOTA, ripresa: [], ...s }; if (!r.nome) r.nome = r.id; return r; });
  return { ...o, versione, letto: typeof o.letto === "string" ? o.letto : null, macchine, sessioni: conOre(sessioni) };
}
// Due sessioni senza titolo sulla stessa macchina si chiamerebbero uguale: `gemella` dice a titolo() di metterci l'ora.
function conOre(sessioni) {
  const quante = {};
  for (const s of sessioni) quante[titolo(s)] = (quante[titolo(s)] ?? 0) + 1;
  return sessioni.map((s) => (titolo(s).startsWith(SENZA_TITOLO) && quante[titolo(s)] > 1 && oraNata(s) ? { ...s, gemella: true } : s));
}

export const MODI = { macchina: "Per macchina", progetto: "Per progetto" };
export const SENZA = "Senza progetto";

// Il riquadro dei gesti di "Altro" sta sotto l'elenco con al più 160 px: un'anteprima lunga scorre lì
// dentro. L'elenco prende il resto della colonna (12/11/2026: niente più tetto, la sezione dei progetti
// aperti non c'è più).
export const GESTI_MAX = 160;

export const tempo = (s) => Date.parse(s.ultimo || "") || 0;

// La chiave di una sessione (#5634, 14/11/2026): macchina e id insieme. Dopo Sposta su lo stesso id c'è su
// due macchine, e un /clear cambia il sessionId: schede, congedi e mappe di volta.js passano da qui.
export const chiave = (s) => `${s?.host ?? "qui"}:${s?.id ?? ""}`;
// L'id `id` sta su più di una macchina dell'elenco `l`.
export const doppio = (l, id) => new Set((l ?? []).filter((x) => x?.id === id).map((x) => x.host ?? "qui")).size > 1;
// Gli id che stanno su più macchine, in un giro solo (#6711): doppio() dentro un find rifaceva il filtro
// per ogni sessione, n² sulle 46 sessioni di un portatile a ogni secondo.
export function doppi(l) {
  const dove = new Map();
  for (const x of l ?? []) {
    if (!x?.id) continue;
    if (!dove.has(x.id)) dove.set(x.id, new Set());
    dove.get(x.id).add(x.host ?? "qui");
  }
  return new Set([...dove].filter(([, h]) => h.size > 1).map(([id]) => id));
}
// Le chiavi delle sessioni di una mappa ({ chiave: c }): le chiavi e quelle delle voci con id. Così vale
// anche una voce scritta prima del 14/11, quando le mappe andavano per sessionId.
export const chiaviDi = (m) => new Set([...Object.keys(m ?? {}), ...Object.values(m ?? {}).filter((c) => c?.id).map(chiave)]);
// La riga di `l` che è la sessione `c`: per chiave se `c` ha l'id, altrimenti per sessionId (e macchina,
// se `c` la dice).
export const trova = (l, c) => (l ?? []).find((x) => (c?.id ? chiave(x) === chiave(c)
  : Boolean(c?.sessionId) && x.sessionId === c.sessionId && (c.host == null || (x.host ?? "qui") === c.host))) ?? null;

// I progetti noti, da shared arturo.progetti della barra: { slug o nome alternativo: { chiave, titolo } }.
// Il titolo vero ("Volta", "Porto Ombra") sta nella scheda del progetto (arturo progetti, campo titolo:) o
// nella fonte dei task; un nome alternativo porta alla chiave del suo progetto. Ogni parte del mod gira
// in una sua copia: chi mostra nomi di progetto li imposta prima del disegno (progettiNoti di volta.js e
// cambio.js). Senza, vale il nome ricavato dallo slug.
export let NOTI = {};
export function impostaProgetti(mappa) { NOTI = mappa && typeof mappa === "object" ? mappa : {}; }
// Lo slug come lo fa Arturo (bin/contesto.py, slug): minuscole, ogni corsa di caratteri fuori da a-z e 0-9
// diventa un trattino, gli accenti compresi ("Città" dà "citt"). Fino al 7/12/2026 Volta toglieva gli
// accenti e una cartella accentata compariva due volte (#5323). Una copia sola: dati.js la riesporta.
export const slug = (p) => String(p ?? "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
export const slugDi = slug;

// Il progetto di un nome (il progetto di una sessione, il nome di uno spazio di Herdr, una tessera): la
// chiave del suo progetto e il titolo noto, o null (#5487). Un nome alternativo ("volta", "volta-celeste")
// porta alla chiave della scheda ("volta"): colonna, spazi, testata, Da fare e tessere passano tutti
// da qui, così una sessione e il suo spazio non si separano. `noti` è la mappa di shared arturo.progetti:
// chi non chiama impostaProgetti (dati.js, testata.js) la passa letta da shared.
export function progettoDi(p, noti = NOTI) {
  const k = slug(p);
  const n = k ? noti?.[k] : null;
  return { chiave: n?.chiave ?? k, titolo: n?.titolo ?? null };
}
// La chiave del progetto: quella del suo gruppo anche quando la sessione porta un nome alternativo.
export const chiaveProgetto = (p) => progettoDi(p).chiave;
// Il titolo vero del progetto se è noto ("Volta" per volta), altrimenti null: chi ha un suo modo
// di scrivere il nome ricavato dallo slug (bello() di dati.js) lo usa solo quando il titolo manca.
export const titoloNoto = (p) => progettoDi(p).titolo;
// Il nome di un gruppo "Per progetto" apre il progetto (/inizio) solo se il progetto è noto: un nome
// nato da una cartella che non è un progetto ("arturo-inizio-5465", un worktree) aprirebbe una sessione
// su un progetto che non esiste (12/11/2026). Senza elenco dei progetti non si sa: resta apribile.
export const progettoApribile = (p) => Boolean(p) && (Object.keys(NOTI).length === 0 || Boolean(NOTI[slugDi(p)]));

// Il nome da mostrare per un progetto, dalla mappa di shared arturo.progetti: per i dialoghi, che sono un'altra copia del
// mod e non hanno NOTI (#7822).
export const nomeVisto = (p, noti) => progettoDi(p, noti).titolo ?? nomeProgetto(p);

// Lo slug come si legge: "due-monti" → "Due monti", "uf" → "UF", "fornitori-di-stampa" → "Fornitori di stampa" (#8085).
// Una parola di una o due lettere è una sigla, se non è fra queste. "ai" resta una sigla: nei nomi è quasi sempre AI.
const COMUNI = new Set("a ad al da di e ed i il in la le lo ma ne o od se si su un an at by of on or to".split(" "));
export function daSlug(s) {
  const t = s.split(/[-_\s]+/).filter(Boolean).map((w) => (w.length <= 2 && !COMUNI.has(w) ? w.toUpperCase() : w)).join(" ");
  return t ? t[0].toUpperCase() + t.slice(1) : "";
}

// Il nome di un progetto per le persone: il titolo noto, altrimenti "due-monti" → "Due monti", "uf" → "UF".
// Un progetto fatto di soli separatori ("-") non ha parole: vale come senza progetto, invece di far
// cadere la barra.
export function nomeProgetto(p) {
  const s = String(p ?? "").trim();
  if (!s) return SENZA;
  const noto = NOTI[slugDi(s)]?.titolo;
  if (noto) return noto;
  if (/[A-Z]/.test(s)) return s;
  return daSlug(s) || SENZA;
}

// Un nome di Claude è automatico se manca, se è l'id, oppure se è "<cartella>-xx": l'ultimo pezzo della
// cartella della sessione più due cifre esadecimali ("claudecode-8e" in C:\Users\x\Documents\ClaudeCode).
// Il confronto guarda solo lettere e numeri, in minuscolo. Un nome scritto dalla persona che finisce allo
// stesso modo ("bando-57") non è automatico. Senza la cartella vale la sola forma del nome.
const piatto = (x) => String(x ?? "").toLowerCase().replace(/[^a-z0-9]/g, "");
export function nomeAutomatico(s) {
  const nome = String(s?.nome ?? "").trim();
  if (!nome || nome === s.id) return true;
  const m = /^([\w.-]+)-[0-9a-f]{2}$/.exec(nome);
  if (!m) return false;
  const ultimo = String(s.cartella ?? "").split(/[\\/]+/).filter(Boolean).pop();
  return ultimo ? piatto(m[1]) === piatto(ultimo) : true;
}

// Il titolo di una sessione. Prima quello che hooks/titolo-sessione.py scrive a fine turno (poche
// parole in italiano sul lavoro in corso, campo "titolo"). Senza, il nome di Claude; i nomi automatici
// ("claudecode-ca": cartella più due lettere, nomeAutomatico) non dicono niente: al loro posto la prima
// riga dell'ultima risposta. Senza niente di tutto questo è "Richiesta su <macchina>", come alla nascita, con l'ora
// se un'altra si chiama uguale (#6973): prima era "Sessione" con l'id.
const SENZA_TITOLO = "Richiesta su ";
function oraNata(s) {
  const d = new Date(s.nata || s.interazione || s.ultimo || "");
  if (Number.isNaN(d.getTime())) return "";
  const giorno = d.toDateString() === new Date().toDateString() ? "" : `${d.getDate()}/${d.getMonth() + 1} `;
  return `${giorno}${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}
export function titolo(s) {
  // 22/11/2026: titoli già scritti come ": fare y" (compito() lasciava i due punti dopo il #): via la
  // punteggiatura in testa, come fa ora titolo-sessione.py.
  // "/inizio fenice -- fenice: apri la scheda" (#6927): è il prompt grezzo della nascita, col progetto due volte.
  // Resta il compito dopo " -- ", senza --rotazione e senza il nome del progetto; senza compito resta com'è.
  const grezzo = String(s.titolo ?? "").replace(/\s+/g, " ").trim();
  const inizio = /^\/inizio (\S+) -- (?:--rotazione\s+)?(.+)$/.exec(grezzo);
  const compito = !inizio ? grezzo : inizio[2].startsWith(`${inizio[1]}: `) ? inizio[2].slice(inizio[1].length + 2) : inizio[2];
  const scritto = compito.replace(/^[\s,;:.·|—–-]+/, "");
  if (scritto) return scritto;
  const nome = String(s.nome ?? "").trim();
  const nata = nome.startsWith(SENZA_TITOLO);
  if (!nata && !nomeAutomatico(s)) return nome;
  const riga = String(s.risposta ?? "").split("\n").map((r) => r.replace(/[*_`#>]/g, "").replace(/\s+/g, " ").trim()).find(Boolean);
  if (riga && !nata) return riga.length > 70 ? riga.slice(0, 70).replace(/\s+\S*$/, "") + "…" : riga;
  const base = s.macchina ? SENZA_TITOLO + macchinaBreve(s.macchina) : nata ? nome : `${SENZA_TITOLO}questa macchina`;
  const ora = s.gemella ? oraNata(s) : "";
  return ora ? `${base} · ${ora}` : base;
}

// "da 4 min", "da 3 ore", "da 2 giorni"; vuoto senza data.
export function daQuanto(iso, adesso = Date.now()) {
  const t = Date.parse(iso || "");
  if (!t) return "";
  const min = Math.max(0, Math.round((adesso - t) / 60000));
  if (min < 1) return "da poco";
  if (min < 60) return `da ${min} min`;
  const ore = Math.round(min / 60);
  if (ore < 24) return `da ${ore} ${ore === 1 ? "ora" : "ore"}`;
  const gg = Math.round(ore / 24);
  return `da ${gg} ${gg === 1 ? "giorno" : "giorni"}`;
}

// Le fasi di una sessione (#5366, nota dell'11/11: "le ferme devono essere diverse").
// "ferma" della sonda tiene insieme due casi: Claude ha chiuso il turno chiedendo qualcosa alla persona
// (stasi: ti aspetta) oppure ha finito e aspetta un comando nuovo (attesa). Lo dice la fine dell'ultimo
// testo di Claude (campo coda). Nel dubbio vale stasi: una sessione in stasi non si chiude da sola.
// "Prossimo passo:" conta solo se la mossa è della persona ("tu", o il suo nome); "Niente da fare per te" no.
const CHIEDE = [
  /\?[\s*_`)]*$/,
  /\?\s*\n/,
  /^\s*!\s*\S/m,
  /\b(scrivimi|scrivi|dimmi|dimmelo|rispondi|rispondimi|fammi sapere|conferma|confermi|scegli|decidi|lancia|tocca a te|serve il tuo|il tuo s[iì]|aspetto la tua|attendo la tua)\b/i,
];
// Chi usa la finestra (#6217): la chiave `chi` di arturo.json, lettere minuscole, cifre e trattini. Senza
// chiave, o con una chiave storta, vale "tu": nessun nome di persona sta nel mod (#6212). Una nota scritta
// prima col nome di allora resta leggibile: nel filo ogni autore diverso da "claude" è la persona.
export const CHI_DI_SERIE = "tu";
export const nomeChi = (chi) => (typeof chi === "string" && /^[a-z][a-z0-9-]{0,31}$/.test(chi) ? chi : CHI_DI_SERIE);
const mossaDi = (nome) => new RegExp(`prossimo passo:[^\\n]*(\\btu\\b|\\btuo\\b|\\btua\\b|\\b${nome}\\b|\\(tu\\))`, "i");
let MOSSA = mossaDi(CHI_DI_SERIE);
// Ogni copia del mod lo chiama all'avvio (main.js) col `chi` di config(): da lì chiede() cerca quel nome.
export function impostaChi(chi) {
  MOSSA = mossaDi(nomeChi(chi));
  return nomeChi(chi);
}
export function chiede(coda) {
  const c = String(coda ?? "").slice(-220);
  return CHIEDE.some((re) => re.test(c)) || MOSSA.test(c);
}

// Cosa sa fare l'Arturo installato (capacita di config() in config.js, che main.js pubblica in shared
// arturo.capacita): note, unisci, tasks. Una voce che manca vale sì: prima della prima lettura i gesti restano.
export const sa = (capacita, cosa) => capacita?.[cosa] !== false;
// La CLI di Arturo c'è (capacita.arturo, F5 del piano, #6827). Senza, Volta non mostra il pannello Da fare, le
// tessere dei progetti di ⌘T, il contesto, la checklist e la settimana: sono tutti fatti coi todo e la memoria di Arturo.
export const conArturo = (capacita) => sa(capacita, "arturo");
// Senza Arturo (F5 punto 2, #6827) /inizio e /fine non ci sono: il prompt di una nascita perde "/inizio X"
// e tiene il compito dopo " -- ", e un /fine sparisce. Il resto passa com'è.
export function senzaArturo(prompt) {
  const p = String(prompt ?? "").trim();
  const inizio = /^\/inizio(?:\s|$)/.exec(p);
  if (inizio) { const i = p.indexOf(" -- "); return i >= 0 ? p.slice(i + 4).trim() : ""; }
  return /^\/fine(?:\s|$)/.test(p) ? "" : p;
}
// I testi di Chiudi (menu, xRiga, rapidiRiga, pulsanti della Coda, avviso di vista.js) senza Arturo non
// promettono /fine: la chiusura ferma la sessione e la conversazione resta. Con Arturo restano com'erano.
export const TESTI_SENZA_FINE = { "Chiudi con /fine": "Chiudi",
  "Chiudi: Arturo salva con /fine, poi la sessione si ferma": "Chiudi: la sessione si ferma, la conversazione resta",
  "Chiusa: Arturo salva con /fine, poi si ferma.": "Chiusa: la sessione si ferma, la conversazione resta." };
const testoSenzaFine = (x) => TESTI_SENZA_FINE[x] ?? x;
export function chiudiCon(voci, capacita) {
  if (conArturo(capacita)) return voci;
  const una = (v) => (v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, typeof x === "string" ? testoSenzaFine(x) : x])) : testoSenzaFine(v));
  return Array.isArray(voci) ? voci.map(una) : una(voci);
}
// I suggerimenti che chiamano un comando o una procedura di Arturo (/fine, /guidami, /diagnosi, i todo, la
// guida di Trova): senza Arturo resta Riprendi un progetto.
export const SUGGERIMENTI_DI_ARTURO = new Set(["trova", "guidami", "ricorda", "fine", "diagnosi"]);
export const suggerimentiCon = (sug, capacita) => (sug ?? []).filter((x) => x && (conArturo(capacita) || !SUGGERIMENTI_DI_ARTURO.has(x.id)));

// Il nome dell'assistente nei testi (#7138, 25/12/2026): Arturo per chi ce l'ha, Claude per chi usa Volta da sola. Resta
// "Claude Code" dove si parla del programma. Le parti che chiedono Arturo (Da fare, la checklist) lo scrivono e basta.
export const assistente = (capacita) => (conArturo(capacita) ? "Arturo" : "Claude");

// Un lavoro lasciato in corso: Claude aspetta l'esito di qualcosa che gira da solo (un comando in
// background, un altro agente) e riprenderà da sé. Una sessione così non va chiusa, anche se tace.
const IN_CORSO = /\b(in background|appena finisce|quando finisce|appena arriva|ti aggiorno|ti avviso|riprendo da solo|aspetto (l'esito|il risultato|che finisca))\b/i;
export const lavoroInCorso = (coda) => IN_CORSO.test(String(coda ?? "").slice(-220));

// "attiva" (lavora), "stasi" (ti aspetta), "attesa" (aspetta un comando), "errore", "chiusa".
export function fase(s) {
  if (!s || chiusa(s)) return "chiusa";
  if (s.stato === "errore") return "errore";
  if (s.stato === "lavora") return "attiva";
  if (s.stato === "aspetta" || s.aspetta) return "stasi";
  // la carta della Coda (#5719) è il segno forte: la sessione ha chiesto qualcosa e nessuno ha risposto
  if (s.carta) return "stasi";
  // l'ultima parola non è un testo di Claude (un messaggio senza risposta, un comando interrotto,
  // nessuna trascrizione): nel dubbio, ti aspetta
  if (s.chi !== "claude" || chiede(s.coda)) return "stasi";
  return "attesa";
}

// L'ora dell'ultimo messaggio vero; una riga di una sonda di prima ha solo "ultimo".
export const interazione = (s) => Date.parse(s?.interazione || s?.ultimo || "") || 0;

// La frase di stato e il colore del tema (blocked, working, done, idle, muted, dim).
export function fraseStato(s, adesso = Date.now()) {
  if (s.vecchia) return { testo: "Ultima lettura: la macchina non risponde", colore: "dim" };
  // la ripresa da sola (#5882): l'errore e l'ora della ripresa al posto della fase; dopo, una coda alla fase
  const r = fraseRipresa(s, adesso);
  if (r?.colore) return r;
  const f0 = fraseFase(s, adesso);
  return r ? { testo: `${f0.testo} · ${r.testo}`, colore: f0.colore } : f0;
}
function fraseFase(s, adesso) {
  const f = fase(s);
  if (f === "attiva") return { testo: "Sta lavorando", colore: "working" };
  if (f === "errore") return { testo: "Si è fermata con un errore", colore: "blocked" };
  const q = daQuanto(s.interazione || s.ultimo, adesso);
  // addormentata (#5495): il servizio di Claude l'ha ritirata, il clic o il giro la riprendono
  const zz = dorme(s) ? ", addormentata" : "";
  if (f === "stasi" && chiestaInFine(s)) return { testo: q ? `Ha chiesto qualcosa durante /fine ${q}` : "Ha chiesto qualcosa durante /fine", colore: "blocked" };
  if (f === "stasi") return { testo: (q ? `Ti aspetta ${q}` : "Ti aspetta") + zz, colore: "blocked" };
  if (zz) return { testo: q ? `Addormentata ${q}` : "Addormentata", colore: "dim" };
  return { testo: q ? `Aspetta un comando ${q}` : "Aspetta un comando", colore: "muted" };
}

// La ripresa da sola (#5882, 17/11/2026, dalla prima /revisione: "Riprendi" dopo Connection lost,
// "Ho resettato, procedi" dopo il limite). Volta fa ripartire una sessione solo se il turno è finito con un
// errore (campo errore della sonda): il limite d'uso all'ora di sblocco, la connessione persa (anche il Mac
// andato in stop) quando la rete torna, cioè quando RIPRESA sulla sua macchina raggiunge Anthropic, e dal
// 14/12/2026 (#7537) il processo morto a metà turno e riaperto, che restava muto fino a "Riprendi". Mai se
// aspetta la persona (un dialogo, una carta della Coda), mai in congedo, mai un'interattiva fuori da Herdr.
// Al più RIPRESA_TENTATIVI tentativi per fermata: la fermata finisce con un turno riuscito dopo l'ultimo.
export const RIPRESA_TENTATIVI = 2; // come RIPRESA_MAX di volta_sonda.py (HZ163)
// dopo un limite: un minuto oltre lo sblocco. Dopo una connessione persa: un minuto, cinque al secondo tentativo.
export const RIPRESA_DOPO_SBLOCCO_MS = 60000;
export const RIPRESA_CONNESSIONE_MS = [60000, 5 * 60000];
// dopo un'interruzione (#7537): due minuti per chi la riapre con un suo messaggio (la persona, Sposta, il riavvio
// notturno), e mai oltre sei ore: una rimasta lì da ieri la riprende la persona.
export const RIPRESA_INTERROTTA_MS = 2 * 60000;
export const RIPRESA_INTERROTTA_MAX_MS = 6 * 3600000;
const ERRORI_RIPRESA = { limite: "Limite d'uso", connessione: "Connessione persa", interrotta: "Interrotta a metà" };
// per quanto la riga dice "ripresa da sola alle HH:MM" dopo l'ultimo tentativo
export const RIPRESA_RIGA_MS = 60 * 60000;

// Un tentativo `mancata` (#7598, 16/12/2026): la scheda o la macchina hanno rifiutato il testo, la sessione non ha
// ricevuto niente. Non conta fra i tentativi e si riprova dopo RIPRESA_MANCATA_MS, al più RIPRESA_MANCATE volte per
// errore (come `mancate` di RIPRESA). Lo stesso tempo vale per dire che un tentativo non è arrivato: un messaggio
// consegnato toglie l'errore dalla riga.
export const RIPRESA_MANCATE = 3;
export const RIPRESA_MANCATA_MS = 2 * 60000;

// La ripresa accesa o spenta in arturo.json: ogni copia del mod lo chiama all'avvio (main.js), come impostaChi.
// Cambia solo la frase della riga: chi riparte lo decide riprendiFerme() di congedo.js, che rilegge config().
let ripresaSpenta = false;
export function impostaRipresa(v) {
  ripresaSpenta = v === "spenta";
}

// I tentativi della fermata in corso: quelli dopo l'ultimo turno riuscito (le ore sono ISO UTC, si confrontano
// come stringhe, come fa RIPRESA).
function provateRipresa(s) {
  const tt = (Array.isArray(s?.ripresa) ? s.ripresa : []).filter((x) => typeof x?.ora === "string");
  return tt.length && String(s?.riuscita ?? "") > tt[tt.length - 1].ora ? [] : tt;
}
export const tentativiRipresa = (s) => provateRipresa(s).filter((x) => x.mancata !== true);
const mancateRipresa = (s) => provateRipresa(s).filter((x) => x.mancata === true && x.errore === s?.errore?.quando);

// La sessione è ferma su un errore da cui può ripartire da sola: senza la persona, e fuori da un congedo.
function riprendibile(s) {
  const e = s?.errore;
  // nata da un congedo riparte solo se è /fine a essere caduto: il salvataggio va finito (#7506)
  if (!s || s.vecchia || chiusa(s) || (s.congedo && !s.fineFatta) || !e || !Object.hasOwn(ERRORI_RIPRESA, e.tipo)) return false;
  if (s.stato === "lavora" || s.stato === "aspetta" || s.aspetta || s.carta) return false;
  return s.tipo === "background" || Boolean(s.terminale);
}

// Quando la sessione riparte da sola (ms), o null se non riparte. Dopo una consegna mancata non prima di
// RIPRESA_MANCATA_MS.
export function quandoRipresa(s) {
  if (!riprendibile(s)) return null;
  const mm = mancateRipresa(s), t = oraRipresa(s);
  if (t === null || mm.length >= RIPRESA_MANCATE) return null;
  return mm.length ? Math.max(t, (Date.parse(mm[mm.length - 1].ora) || 0) + RIPRESA_MANCATA_MS) : t;
}
function oraRipresa(s) {
  const e = s.errore, tt = tentativiRipresa(s);
  if (tt.length >= RIPRESA_TENTATIVI || tt.some((x) => x.errore === e.quando)) return null;
  if (e.tipo === "limite") return Number(e.sblocco) > 0 ? Number(e.sblocco) * 1000 + RIPRESA_DOPO_SBLOCCO_MS : null;
  const t = Date.parse(e.quando || "");
  if (e.tipo === "interrotta") return t ? t + RIPRESA_INTERROTTA_MS : null;
  return t ? t + RIPRESA_CONNESSIONE_MS[Math.min(tt.length, RIPRESA_CONNESSIONE_MS.length - 1)] : null;
}

// Un'interruzione troppo vecchia per ripartire da sola.
const tardi = (s, adesso) => s.errore?.tipo === "interrotta" && !(adesso - Date.parse(s.errore.quando) <= RIPRESA_INTERROTTA_MAX_MS);

// Le sessioni da riprendere adesso, la più vecchia prima; non quelle in congedo né quelle chiuse dalla persona.
// `opz`: { congedi, chiuse }.
export function daRiprendere(dati, adesso, opz = {}) {
  const via = chiaviDi(opz.congedi);
  return (dati?.sessioni ?? [])
    .map((s) => ({ s, quando: quandoRipresa(s) }))
    .filter((x) => x.quando !== null && x.quando <= adesso && !via.has(chiave(x.s)) && !tardi(x.s, adesso) && !chiusaDaTe(x.s, opz.chiuse))
    .sort((a, b) => a.quando - b.quando)
    .map((x) => x.s);
}

// Il testo che riceve la sessione: una riga, come la risposta della Coda.
export function testoRipresa(s) {
  if (s?.errore?.tipo === "interrotta")
    return "Riprendi da dove ti eri fermato: il processo si è chiuso a metà del turno. Controlla prima se l'ultimo comando era riuscito. Se aspettavi una risposta della persona, rifai la domanda. È una ripresa automatica di Volta.";
  const perche = s?.errore?.tipo === "limite" ? "il limite d'uso, che ora è sbloccato" : "la connessione persa";
  return `Riprendi da dove ti eri fermato: il turno di prima si è interrotto per ${perche}. È una ripresa automatica di Volta.`;
}

// La riga dell'elenco: prima della ripresa dice quando riparte, dopo che è ripartita da sola, e dopo due
// tentativi a vuoto che tocca alla persona. Con la ripresa spenta, o con un tentativo che non è arrivato, tocca
// alla persona subito (#7598). null se la ripresa non c'entra.
export function fraseRipresa(s, adesso = Date.now()) {
  const e = s?.errore, tt = tentativiRipresa(s);
  // il login scaduto (22/11/2026): non riparte da sola, serve /login della persona
  if (e?.tipo === "login") return { testo: "Login scaduto: rientra con /login", colore: "blocked" };
  if (e && Object.hasOwn(ERRORI_RIPRESA, e.tipo)) {
    const perche = ERRORI_RIPRESA[e.tipo];
    if (tardi(s, adesso)) return { testo: `${perche}: riprendila tu`, colore: "blocked" };
    const q = quandoRipresa(s);
    if (q !== null && ripresaSpenta) return { testo: `${perche}: riprendila tu${e.tipo === "limite" && q > adesso ? ` dopo le ${oraCorta(Number(e.sblocco) * 1000)}` : ""}`, colore: "blocked" };
    if (q !== null) return { testo: q > adesso ? `${perche}: riparte da sola alle ${oraCorta(q)}` : `${perche}: riparte da sola fra poco`, colore: "muted" };
    if (tt.length >= RIPRESA_TENTATIVI && !tt.some((x) => x.errore === e.quando))
      return { testo: `${perche} di nuovo dopo ${tt.length} riprese: riprendila tu`, colore: "blocked" };
    const u = provateRipresa(s).filter((x) => x.errore === e.quando).pop();
    if (u && riprendibile(s) && adesso - Date.parse(u.ora) > RIPRESA_MANCATA_MS)
      return { testo: `${perche}: la ripresa non è arrivata, riprendila tu`, colore: "blocked" };
    if (e.tipo === "limite" && !(Number(e.sblocco) > 0)) return { testo: `${perche}: non so quando si sblocca, riprendila tu`, colore: "blocked" };
    return null;
  }
  const u = tt[tt.length - 1], t = Date.parse(u?.ora ?? "");
  return t && adesso - t < RIPRESA_RIGA_MS ? { testo: `ripresa da sola alle ${oraCorta(t)}`, colore: null } : null;
}

// Il turno è finito con un errore che non riparte da solo (login, riprese finite, ripresa spenta): tocca alla
// persona. Una sessione al lavoro o già in congedo no.
export const toccaATe = (s, adesso = Date.now()) =>
  Boolean(s?.errore) && !s.vecchia && !s.congedo && !chiusa(s) && s.stato !== "lavora" && fraseRipresa(s, adesso)?.colore === "blocked";

// Il nome vero di questa macchina, dall'elenco delle macchine (`dati` di sessioni.json o shared
// arturo.volta.macchine): null se l'elenco non c'è ancora.
export const macchinaQui = (dati) => (Array.isArray(dati) ? dati : dati?.macchine ?? []).find((x) => x?.questa)?.macchina ?? null;
// Il nome di una macchina di "Nasce su" e dei messaggi: "qui" è il nome vero di questa macchina (#5534:
// gli errori dicevano "non parte su qui"), "questa macchina" solo finché l'elenco manca.
export const nomeMacchina = (m, macchine) => (m === "qui" ? macchinaQui(macchine) ?? "questa macchina" : m);

// Il nome di una macchina in una riga stretta: senza il proprietario e senza la coda fra parentesi che
// macOS aggiunge ("MacBook Air di Ada (156)" → "MacBook Air"). Il nome intero resta nei gruppi.
export function macchinaBreve(nome) {
  const s = String(nome ?? "").trim();
  const b = s.replace(/\s*\([^)]*\)\s*$/, "").replace(/\s+(di|de|of)\s+\S+$/i, "").replace(/^\S+['’]s\s+/, "").trim();
  return b || s;
}

// La seconda riga: ciò che il gruppo non dice già (il progetto per macchina, la macchina per progetto). La macchina
// si scrive solo se è un'altra (22/12/2026): su ogni riga il nome di questa non diceva niente. Prima lo stato, poi il
// dove: la riga si taglia a destra, e "MacBook Air · Aspetta un comando da 10…" perdeva l'unità (#6930).
export function dettaglio(s, modo, adesso = Date.now()) {
  const dove = modo === "progetto" ? (s.host === "qui" ? "" : macchinaBreve(s.macchina)) : (s.progetto ? nomeProgetto(s.progetto) : "");
  const f = fraseStato(s, adesso);
  return { testo: dove ? `${f.testo} · ${dove}` : f.testo, colore: f.colore };
}

// Le macchine che non rispondono (14/11/2026: le schede di una macchina spenta non si chiudono,
// "deve dimenticarle automaticamente, salvando però un handoff di quelle sessioni"). Dopo DIMENTICA_MS il
// core di Volta toglie le sue schede da questa finestra (mirror_sync.rs, stessa soglia), il mod salva un
// handoff per ogni sua sessione dall'ultima lettura e piega il suo gruppo in una riga. Al ritorno tutto
// riappare da solo. `giuDa`: { host: ms della prima lettura che l'ha vista giù }, tenuto fra un giro e
// l'altro (prima) e ripartito a ogni caduta.
export const DIMENTICA_MS = 10 * 60000;
export function giuDa(prima, macchine, ora = Date.now()) {
  const out = {};
  for (const m of macchine ?? []) if (m?.irraggiungibile && m.host) out[m.host] = Number(prima?.[m.host]) || ora;
  return out;
}
export const dimenticata = (giu, host, ora = Date.now()) => Boolean(giu?.[host]) && ora - giu[host] >= DIMENTICA_MS;

// L'handoff di una sessione rimasta su una macchina che non risponde: quello che Volta ha letto per ultimo
// (la conversazione vera resta sul disco di quella macchina). Markdown, in ~/.cache/volta-handoff/<macchina>/.
// La riga "Giù da" dice la caduta: un handoff della stessa caduta non si riscrive.
const ERRORI_HANDOFF = { limite: "limite d'uso", connessione: "connessione persa", interrotta: "interrotta a metà", login: "login scaduto" };
const ora8601 = (ms) => (ms ? new Date(ms).toISOString().replace(/\.\d+Z$/, "Z") : "");
export function testoHandoff(s, giuDaMs) {
  const righe = [`# ${titolo(s)}`, "",
    `- Macchina: ${s.macchina ?? s.host ?? "?"} (non risponde)`,
    `- Giù da: ${ora8601(giuDaMs)}`,
    `- Progetto: ${s.progetto || "nessuno"}`,
    `- Cartella: ${s.cartella || "?"}`,
    `- Sessione: ${s.sessionId ?? ""} (${s.id ?? ""})`,
    `- Ultimo messaggio: ${s.interazione || s.ultimo || "?"}`,
    `- Stato all'ultima lettura: ${s.stato ?? "?"}${s.aspetta ? ", ti aspettava" : ""}`];
  // l'errore che l'ha fermata (#5980): senza l'ora della ripresa, che su una macchina giù non arriva
  if (s.errore?.tipo) righe.push(`- Fermata da un errore: ${ERRORI_HANDOFF[s.errore.tipo] ?? "errore di Claude"}${s.errore.quando ? `, ${s.errore.quando}` : ""}`);
  if (s.azione) righe.push(`- Ultima azione: ${s.azione}`);
  righe.push("", "## Ultima risposta di Claude", "", String(s.risposta || s.coda || "(nessun testo letto)").trim());
  righe.push("", "## Come riprenderla", "",
    "La conversazione intera è sul disco di quella macchina: quando torna, la sessione riprende da sola.",
    "Per andare avanti subito altrove: \"Riprendi su…\" nel menu della riga, che fa nascere su un'altra macchina una sessione nuova con questo handoff.");
  return righe.join("\n") + "\n";
}

// Il prompt della sessione nuova di "Riprendi su…": con Arturo parte da /inizio del progetto, e il resto
// della riga è il compito; senza, il solo testo. Sta sotto PROMPT_RIPRESA_MAX caratteri. Verso un'altra
// macchina il prompt viaggia su stdin di hc exec (12/12/2026), fuori dal tetto della riga di cmd.exe.
export const PROMPT_RIPRESA_MAX = 3500;
export function promptRipresa(s, testo, conArturo) {
  const dove = s.macchina ?? s.host ?? "un'altra macchina";
  const testa = `Riprendi il lavoro della sessione "${titolo(s)}", rimasta su ${dove} che non risponde. Quello che Volta ha letto per ultimo:`;
  const inizio = conArturo && s.progetto ? `/inizio ${s.progetto} -- ` : "";
  const corpo = String(testo ?? "").replace(/\s+/g, " ").trim();
  const resto = PROMPT_RIPRESA_MAX - inizio.length - testa.length - 2;
  return `${inizio}${testa} ${corpo.length > resto ? `${corpo.slice(0, Math.max(0, resto - 1))}…` : corpo}`;
}

// I gruppi: [{ chiave, titolo, nota?, sessioni }]. L'ordine non segue il lavoro (27/11/2026, richiesta: "la
// colonna a sinistra continua a cambiare posizione alle sessioni, devono rimanere ferme"): prima le righe
// salivano in cima a ogni interazione. Dentro un gruppo le sessioni stanno per nascita (campo "nata", lo
// startedAt della sonda), la più vecchia in cima e la nuova in fondo; senza "nata" (una sonda vecchia)
// vengono dopo, per id. I progetti in ordine alfabetico con "Senza progetto" in fondo, le macchine
// nell'ordine del file (questa per prima). La macchina che non risponde porta una nota.
const nata = (s) => Date.parse(s?.nata || "") || 0;
export const ordineFermo = (a, b) => (nata(a) ? 0 : 1) - (nata(b) ? 0 : 1) || nata(a) - nata(b)
  || String(a.id ?? "").localeCompare(String(b.id ?? "")) || String(a.sessionId ?? "").localeCompare(String(b.sessionId ?? ""));
export function gruppi(dati, modo = "macchina", ora = Date.now()) {
  const righe = [...(dati?.sessioni ?? [])].sort(ordineFermo);
  const per = new Map();
  const metti = (chiave, tit, s) => {
    if (!per.has(chiave)) per.set(chiave, { chiave, titolo: tit, sessioni: [] });
    if (s) per.get(chiave).sessioni.push(s);
  };
  if (modo === "progetto") {
    // le sessioni di una macchina giù da DIMENTICA_MS escono dai progetti e vanno in fondo, in un gruppo
    // piegato per macchina: il menu si pulisce anche per progetto (14/11/2026, vista Per progetto)
    const via = new Set((dati?.macchine ?? []).filter((m) => m.irraggiungibile && dimenticata(dati?.giuDa, m.host, ora)).map((m) => m.host));
    const ferme = new Map();
    for (const s of righe) {
      if (via.has(s.host)) {
        if (!ferme.has(s.host)) ferme.set(s.host, { chiave: `giu:${s.host}`, titolo: s.macchina ?? s.host, sessioni: [], raccolta: true });
        ferme.get(s.host).sessioni.push(s);
      } else metti(chiaveProgetto(s.progetto), nomeProgetto(s.progetto), s);
    }
    for (const g of ferme.values()) {
      const q = daQuanto(new Date(dati.giuDa[g.sessioni[0].host]).toISOString(), ora);
      g.nota = `Non risponde${q ? ` ${q}` : ""}: ${g.sessioni.length === 1 ? "una sessione salvata" : `${g.sessioni.length} sessioni salvate`}, da riprendere su un'altra macchina`;
    }
    const out = [...per.values()];
    out.sort((a, b) => Number(a.titolo === SENZA) - Number(b.titolo === SENZA) || a.titolo.localeCompare(b.titolo, "it"));
    // una macchina col suo gruppo piegato lo dice lì: la nota in fondo ai progetti nomina le altre
    const giu = (dati?.macchine ?? []).filter((m) => m.irraggiungibile && !via.has(m.host)).map((m) => m.macchina);
    const rotte = (dati?.macchine ?? []).filter((m) => !m.irraggiungibile && m.nascita?.rotta === true).map((m) => m.macchina);
    const note = [giu.length ? `${giu.join(", ")} non ${giu.length > 1 ? "rispondono" : "risponde"}` : "",
      rotte.length ? `${rotte.join(", ")} non fa${rotte.length > 1 ? "nno" : ""} partire sessioni` : ""].filter(Boolean);
    if (note.length && out.length) out[out.length - 1].nota = note.join(" · ");
    return out.concat([...ferme.values()]);
  }
  for (const m of dati?.macchine ?? []) metti(m.host, m.macchina, null);
  for (const s of righe) metti(s.host, s.macchina, s);
  const out = [];
  for (const m of dati?.macchine ?? []) {
    const g = per.get(m.host);
    // giù da DIMENTICA_MS: le schede le ha tolte Volta, gli handoff ci sono, il gruppo si piega in una riga
    if (m.irraggiungibile && dimenticata(dati?.giuDa, m.host, ora)) {
      g.raccolta = true;
      const q = daQuanto(new Date(dati.giuDa[m.host]).toISOString(), ora);
      g.nota = `Non risponde${q ? ` ${q}` : ""}: ${g.sessioni.length === 1 ? "una sessione salvata" : `${g.sessioni.length} sessioni salvate`}, da riprendere su un'altra macchina`;
    } else if (m.irraggiungibile) g.nota = g.sessioni.length ? "Non risponde: mostro l'ultima lettura" : "Non risponde";
    else if (m.nascita?.rotta === true)
      g.nota = m.nascita.permesso === true ? "Un permesso di macOS aspetta una risposta sullo schermo" : "Non fa partire sessioni nuove";
    if (g.sessioni.length || g.nota) out.push(g);
    per.delete(m.host);
  }
  return out.concat([...per.values()].filter((g) => g.sessioni.length).sort((a, b) => String(a.titolo ?? "").localeCompare(String(b.titolo ?? ""), "it")));
}

// Le sessioni da agganciare come schede al clic sul gruppo di un progetto (#6686, 26/11/2026, richiesta:
// "al clic sullo spazio del progetto voglio vedere tutte le sue sessioni"). Dal gruppo di gruppi(dati,
// "progetto") tiene quelle vive: lavorano o ti aspettano, oppure hanno un annullo in corso, come le righe
// sempre in vista del gruppo. Restano fuori quelle in attesa di un comando, quelle in errore (riaprirle costa
// un claude respawn ciascuna) e l'ultima lettura di una macchina che non risponde. `haScheda(s)`: true se la
// sessione ha già una scheda, qui o nel core della sua macchina: quella si apre col suo clic e non si
// raddoppia. Prima le sessioni di questa macchina, poi le altre, al massimo `tetto`.
export function daAgganciare(g, haScheda = () => false, tetto = 12) {
  const vive = (g?.sessioni ?? []).filter((s) => (s.annullo || ["attiva", "stasi"].includes(fase(s))) && !s.vecchia && !haScheda(s));
  return vive.filter((s) => s.questa).concat(vive.filter((s) => !s.questa)).slice(0, Math.max(0, tetto));
}

// Chiudere una sessione (12/11/2026, decisione): ⌘W, la X della scheda o Chiudi del menu
// fanno il congedo, cioè /fine e poi claude stop. Una sessione chiusa o in congedo non compare più
// nell'elenco: si ritrova con Apri un progetto. Chiusa = in background, senza processo e senza status,
// fermata con claude stop o dopo /fine (il campo `chiusa` di volta_sonda.py); una in errore resta,
// perché Riavvia serve. Addormentata = senza processo per altro, di solito ritirata dal servizio di
// Claude dopo un'ora ferma (#5495, 13/11/2026): resta nell'elenco e nel giro, e claude attach la riprende.
export const chiusa = (s) => Boolean(s) && s.tipo === "background" && s.chiusa === true;
export const dorme = (s) => Boolean(s) && s.tipo === "background" && s.dorme === true && !chiusa(s);
// Il congedo scrive /fine nella sessione viva (#7228, difetto 2): una sessione in background con il processo,
// ferma o in attesa e con l'aggancio. Al lavoro aspetta il giro dopo; ritirata o in errore non si sveglia. Con `chiesta`
// (l'ha chiusa la persona, 29/12/2026) vale anche al lavoro, perché l'attesa di passoCongedo è già finita, e ritirata:
// claude attach la riaccende. Prima quelle chiusure erano rifiutate, e la sessione tornava nell'elenco dopo 20 minuti.
export const congedoDalVivo = (s, chiesta = false) => Boolean(s) && s.tipo === "background" && !s.vecchia && !chiusa(s) && (chiesta || !dorme(s)) &&
  s.stato !== "errore" && (chiesta || s.stato !== "lavora") && Array.isArray(s.attach) && s.attach.length > 0;
// /fine ha salvato (#7506, 12/12/2026): è l'ultimo messaggio della persona, il turno è chiuso da un testo di Claude e
// non da un errore. È l'unica regola per dire "salvata": la usano passoCongedo, inChiusura e congediOrfani, e
// fine_finita() di volta_sonda.py. `chi` da solo non basta, perché anche un errore API con un testo lo mette a "claude".
export const fineErrata = (s) => Boolean(s?.errore || s?.fineErrata);
export const fineFinita = (s) => Boolean(s) && s.fineFatta === true && s.chi === "claude" && !fineErrata(s) && s.stato !== "errore";
// Ferma su una domanda di /fine (#5760, 16/11/2026: sì): senza processo, /fine in fondo e
// claude agents la dice in attesa. La sonda non la segna più chiusa: resta nell'elenco e nella Coda con
// la sua domanda, così la persona risponde (clic, claude attach) o la chiude (il congedo la ferma e la
// elimina, senza un secondo /fine).
export const chiestaInFine = (s) => dorme(s) && s.fineFatta === true && s.stato === "aspetta";
// Una sessione chiusa non riappare mentre fa il /fine di chiusura (16/11/2026: "mentre fanno il
// fine di chiusura non devono riapparire"). Restano fuori: la sessione nata da un congedo di Volta (la
// sonda la segna `congedo`) finché /fine è il suo ultimo messaggio, anche mentre lavora, salvo errore
// (Riavvia) o una domanda di /fine (#5760); riaperta e usata dopo, torna. E l'originale di un congedo
// passato alla copia (`copiaDi`), finché quel congedo c'è.
// Dal 12/12/2026 (#7506) un /fine fermo a metà o caduto su un errore si vede: nasconde la riga solo un /fine in corso (con un processo) o finito.
export const inChiusura = (s) => Boolean(s) && s.congedo === true && s.fineFatta === true && s.stato !== "errore" && !chiestaInFine(s) &&
  ((s.stato === "lavora" && !dorme(s)) || fineFinita(s));
// Le sessioni chiuse da chi usa la finestra e rimaste in claude agents (16/11/2026: "continua ad
// aprire schede che ho chiuso", a sinistra, dopo un po'). Un congedo che finisce senza claude rm (la ripresa
// che non parte, /fine senza salvataggio, un errore, un tetto, un rm che non va) lascia la sessione ferma
// ma non chiusa, e appena il congedo usciva dal registro l'elenco la rimostrava; così anche l'originale di
// un congedo passato alla copia, quando la copia aveva finito. `chiuse`: { chiave: { da } } in shared
// arturo.volta.chiuse. Resta fuori finché nessuno la riusa: torna se lavora o se la trascrizione va avanti
// dopo `da` (oltre CHIUSE_MARGINE_MS), e Volta toglie la voce quando la riapri tu (clic, ⌘K). Una domanda
// di /fine resta visibile (#5760): la persona risponde o la richiude. Le voci durano CHIUSE_TENUTA_MS.
export const CHIUSE_TENUTA_MS = 7 * 86400000, CHIUSE_MARGINE_MS = 60000;
export function chiusaDaTe(s, chiuse = {}) {
  const v = chiuse?.[chiave(s)];
  if (!v || s.stato === "lavora" || chiestaInFine(s)) return false;
  return tempo(s) <= (Number(v.da) || 0) + CHIUSE_MARGINE_MS;
}
// Un solo congedo per conversazione (#7536, 14/12/2026). La ripresa con /fine nasce spesso come copia con un id
// nuovo: il registro segue la copia, e l'originale, ferma e senza /fine in fondo, sembrava da chiudere. La
// chiusura automatica la riprendeva un minuto dopo, o un'ora dopo: un'altra copia, un altro /fine, task e
// handoff doppi. Vera per l'originale di un congedo in corso e per una chiusa che nessuno ha più usato.
export const giaCongedata = (s, congedi = {}, chiuse = {}) => Boolean(s) &&
  (Object.values(congedi ?? {}).some((c) => c?.copiaDi && chiave({ host: c.host, id: c.copiaDi }) === chiave(s)) || chiusaDaTe(s, chiuse));
// Il registro delle chiuse con le sessioni `voci` ({ host, id }) segnate ad `ora`, senza le voci scadute.
export function ricordaChiuse(chiuse = {}, voci = [], ora = Date.now()) {
  const out = Object.fromEntries(Object.entries(chiuse ?? {}).filter(([, v]) => ora - (Number(v?.da) || 0) < CHIUSE_TENUTA_MS));
  for (const v of voci) if (v?.id) out[chiave(v)] = { da: ora };
  return out;
}
export function visibili(dati, congedi = {}, chiuse = {}) {
  if (!dati) return dati;
  const via = chiaviDi(congedi);
  for (const c of Object.values(congedi ?? {})) if (c?.copiaDi) via.add(chiave({ host: c.host, id: c.copiaDi }));
  const l = (dati.sessioni ?? []).filter((s) => !chiusa(s) && !inChiusura(s) && !via.has(chiave(s)) && !chiusaDaTe(s, chiuse));
  return { ...dati, sessioni: unaPerConversazione(l) };
}

// Al più `n` parole: la sintesi della testata ne vuole cinque (12/11/2026). Oltre, "…".
export function cinqueParole(testo, n = 5) {
  const p = String(testo ?? "").trim().split(/\s+/).filter(Boolean);
  return p.length > n ? `${p.slice(0, n).join(" ")}…` : p.join(" ");
}

// Cosa scrive la testata sotto il progetto: la sintesi della sessione davanti (shared arturo.volta.davanti,
// la scrive titolo-sessione.py a ogni turno), altrimenti il suo titolo, altrimenti il nome della scheda;
// sempre al più cinque parole. null se non c'è niente da dire.
export function sintesiTestata(davanti, nomeScheda = null) {
  const t = davanti?.sintesi || davanti?.titolo || nomeScheda;
  return t ? cinqueParole(t) || null : null;
}

// Il titolo della testata: il progetto della sessione in primo piano, se l'elenco gliene dà uno, altrimenti
// lo spazio (14/11/2026: "a sinistra è correttamente sistemato, mentre in alto no"). La scheda in
// primo piano non cambia spazio sotto le mani (daAllineare), quindi lo spazio può restare "Senza progetto"
// mentre la colonna dice già il progetto. `noti` è la mappa di shared arturo.progetti.
const nomeTestata = (nomeSpazio, davanti) => (typeof davanti?.progetto === "string" && davanti.progetto.trim()) || nomeSpazio || "";
export function titoloTestata(nomeSpazio, davanti, noti) {
  const nome = nomeTestata(nomeSpazio, davanti);
  if (!nome) return "Volta";
  return progettoDi(nome, noti).titolo ?? nome;
}

// Il progetto di quel titolo, per il menu del tasto destro (#6967): null se non è uno dei progetti noti.
export function progettoTestata(nomeSpazio, davanti, noti) {
  const { chiave: k, titolo: t } = progettoDi(nomeTestata(nomeSpazio, davanti), noti);
  return t && noti?.[k] ? { chiave: k, titolo: t } : null;
}

// Le sessioni che il giro ⌘↓/⌘↑ salta, nella forma dei congedi di visibili(): quelle in congedo, quelle
// la cui riga si sta dissolvendo (`escono`: { chiave: true }) e quelle con la scheda appena sparita
// (`forse`: { chiave: sessione }). Le chiavi bastano: visibili() le legge con chiaviDi.
export function uscenti(congedi = {}, escono = {}, forse = {}) {
  const out = { ...(congedi ?? {}) };
  for (const k of Object.keys(escono ?? {})) if (escono[k]) out[k] = { esce: true };
  for (const [k, s] of Object.entries(forse ?? {})) out[k] = s?.id ? { id: s.id, host: s.host ?? "qui" } : { esce: true };
  return out;
}

// Una conversazione spostata su un'altra macchina (Sposta su, 12/11/2026) c'è su due macchine: resta quella
// che non è ferma, cioè la copia viva. La stessa conversazione ha lo stesso sessionId, oppure lo stesso id
// su un'altra macchina: un /clear dopo lo spostamento cambia il sessionId e lascia l'id (#5634). Fra due
// ferme, o due vive, restano tutte e due.
export function unaPerConversazione(l) {
  const vive = l.filter((s) => s.stato !== "ferma");
  const stessa = (a, b) => (Boolean(a.sessionId) && a.sessionId === b.sessionId) || (Boolean(a.id) && a.id === b.id && (a.host ?? "qui") !== (b.host ?? "qui"));
  return l.filter((s) => s.stato !== "ferma" || !vive.some((x) => stessa(s, x)));
}

// Le nascite che cadono su una macchina (13/11/2026): la sonda scrive `nascita` nella voce della macchina
// quando le sessioni nuove escono prima di iniziare ("exit 1 before init"), come su un Mac con
// Documenti bloccato da macOS. Volta lo dice una volta per episodio e non fa ripartire al clic una
// sessione in errore di quella macchina: ogni ripartenza cadeva di nuovo, due volte per clic.
export function nascitaDi(dati, host) {
  const m = (dati?.macchine ?? []).find((x) => (x.host ?? "qui") === (host ?? "qui"));
  if (m?.nascita?.rotta !== true) return null;
  return { ...m.nascita, macchina: m.questa ? "questa macchina" : (m.macchina ?? m.host) };
}
const oraCorta = (iso) => {
  const d = new Date(iso ?? "");
  return Number.isNaN(d.getTime()) ? null : `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
};
export function avvisoNascita(n) {
  if (!n) return null;
  const m = n.macchina ?? "quella macchina", da = oraCorta(n.da);
  // Documenti appeso (18/11/2026): la sonda ha visto che la cartella non si legge
  if (n.permesso === true)
    return `Su ${m} un permesso di macOS aspetta una risposta sullo schermo${da ? ` dalle ${da}` : ""}: Documenti non si legge e le sessioni non partono. Rispondi lì, o riavvia ${m}.`;
  const volte = Number.isInteger(n.quante) && n.quante > 0 ? `${n.quante} volte` : "più volte";
  return `Su ${m} le sessioni non partono${da ? ` dalle ${da}` : ""}: Claude esce prima di iniziare (${volte}). Spesso macOS aspetta un permesso sullo schermo di ${m}: rispondi lì, o riavvia ${m}.`;
}
// Il clic su una sessione in errore la fa ripartire (claude respawn) solo se la sua macchina fa partire
// sessioni. Riavvia del menu resta: è un gesto esplicito.
export function riparteAlClic(s, dati) {
  if (s?.stato !== "errore") return { riparte: false };
  const n = nascitaDi(dati, s.host);
  return n ? { riparte: false, errore: avvisoNascita(n) } : { riparte: true };
}
// Il clic svelto (step 5 del piano di revisione, 17/11/2026): prima di ogni aggancio prepara chiedeva alla
// macchina se il servizio di Claude era acceso, e su un'altra macchina costava un giro di hc exec (1-2 s).
// Il servizio risulta acceso su `host` se prepara o una nascita l'hanno trovato acceso da meno di
// SERVIZIO_VISTO_MS (`visti`: { host: ms }), o se nell'elenco una sessione in background di quella macchina,
// letta da una macchina che risponde, lavora o aspetta: gira dentro il servizio. Allora il clic salta prepara;
// se il servizio fosse caduto nel frattempo, la veglia trova la scheda nuda e lo riaccende.
export const SERVIZIO_VISTO_MS = 5 * 60 * 1000;
export function servizioAcceso(dati, host, visti = {}, ora = Date.now()) {
  const h = host ?? "qui";
  if (ora - (Number(visti?.[h]) || 0) < SERVIZIO_VISTO_MS) return true;
  return (dati?.sessioni ?? []).some((s) => (s?.host ?? "qui") === h && s.tipo === "background" && !s.vecchia
    && !s.dorme && !s.chiusa && (s.stato === "lavora" || s.stato === "aspetta"));
}
// Claude è davanti nella scheda (l'evento apri, step 5): `t` è la voce di terminals() di Herdr, come la dà
// hc ls --json. Vale quando Herdr riconosce Claude Code nel programma della scheda (agent, app o program),
// anche su Windows, dove il primo piano resta pwsh.
export function claudeDavanti(t) {
  if (!t || t.state !== "live") return false;
  return t.agent === "claude-code" || t.app === "claude-code" || t.program?.key === "claude";
}

// Gli avvisi da dare: una macchina che ha appena smesso di far partire sessioni. `viste`: le macchine già
// avvisate in questo episodio ({ host: true }); torna anche le viste nuove, senza quelle tornate a posto.
export function nascitePerAvviso(dati, viste = {}) {
  const avvisi = [], tieni = {};
  for (const m of dati?.macchine ?? []) {
    if (m?.irraggiungibile || m?.nascita?.rotta !== true) continue;
    const k = m.host ?? "qui";
    tieni[k] = true;
    if (!viste?.[k]) avvisi.push(avvisoNascita(nascitaDi(dati, k)));
  }
  return { avvisi, viste: tieni };
}

// Lo spostamento staccato (13/11/2026): volta_sposta.py scrive l'esito in un file e Volta lo legge a giri.
// `testo`: il file (o null), `dal`: quando è partito, `ora`. Torna { fatto } con l'esito finito, { attendi }
// finché gira, { errore } oltre SPOSTA_MAX_MS: allora lo spostamento non si sa com'è andato.
export const SPOSTA_MAX_MS = 25 * 60000, SPOSTA_OGNI_MS = 5000;

// La coda di Sposta dopo un rifiuto `lavora` (finitoSposta di codasposta.js): la voce con il prossimo tentativo,
// o null se esce dalla coda. Un turno in corso si riprova al giro dopo (`ogni`), senza limite. Un turno che
// la macchina di partenza non dice (`nonLetto`, #6110) vale come in corso, ma si riprova ogni
// SPOSTA_NON_LETTO_OGNI_MS e al più SPOSTA_NON_LETTO_MAX volte: poi esce con l'errore, che arriva alla persona.
export const SPOSTA_NON_LETTO_MAX = 10, SPOSTA_NON_LETTO_OGNI_MS = 60000;
export function riprovaSposta(v, r, ora, ogni) {
  if (!r?.lavora) return null;
  if (!r.nonLetto) return { ...v, dopo: ora + ogni, nonLetti: 0 };
  const n = (v?.nonLetti ?? 0) + 1;
  return n >= SPOSTA_NON_LETTO_MAX ? null : { ...v, dopo: ora + SPOSTA_NON_LETTO_OGNI_MS, nonLetti: n };
}
export function esitoSposta(testo, dal, ora, macchina = "l'altra macchina") {
  let d = null;
  try { d = testo ? JSON.parse(testo) : null; } catch { d = null; }
  if (d && typeof d === "object" && d.finito === true) { const { finito: _, ...resto } = d; return { fatto: resto }; }
  // senza esito non si sa dove sia la sessione: fineSposta non riapre la scheda di partenza (#5635)
  if (ora - dal > SPOSTA_MAX_MS) return { errore: `${macchina} non ha finito in 25 minuti: guarda fra le sessioni dove è rimasta`, nonSiSa: true };
  return { attendi: true };
}

// Gli spostamenti in volo (#5559, 13/11/2026): una ricarica del mod (dirama, controllo orario) cancella
// l'attesa di cx.sleep, e nessuno apriva la scheda d'arrivo né riapriva quella chiusa. Ogni spostamento
// staccato resta segnato in cacheVolta()/sposta/volo.json finché la sua fine non è fatta, e al caricamento
// Volta riprende quelli rimasti. `v` = { s, macchina, file, dal, chiuse, preso }: `preso` è l'ultima volta
// che una copia del mod ci ha lavorato (ogni giro dell'attesa). Torna "mia" se tocca a chi legge, "altrui"
// se un'altra copia viva lo segue, "scarta" se è rotto o più vecchio di VOLO_MAX_MS: dopo ore la sessione
// sta dove l'elenco la mostra, e una scheda che si apre da sola sorprenderebbe.
export const VOLO_FRESCO_MS = 20000, VOLO_MAX_MS = 2 * 3600000;
export function voloSposta(v, ora) {
  if (!v || typeof v !== "object" || !v.s || typeof v.s !== "object" || !v.s.sessionId || !v.s.id) return "scarta";
  if (typeof v.macchina !== "string" || !v.macchina || typeof v.file !== "string" || !v.file || !Number.isFinite(v.dal)) return "scarta";
  if (ora - v.dal > VOLO_MAX_MS) return "scarta";
  return Number.isFinite(v.preso) && ora - v.preso < VOLO_FRESCO_MS ? "altrui" : "mia";
}

// Il passo di arturo() di config.js per un comando, dalla sua voce in volo: `v` = { da, p } se gira, { da,
// appeso } se l'ultimo è rimasto appeso (exec rifiuta ma il processo resta). "lancia" se non c'è niente;
// "aspetta" la stessa promessa se gira da meno del tetto; "appeso" se gira oltre il tetto o se l'ultimo è
// rimasto appeso da meno di ARTURO_PAUSA_MS: un processo in più non risponderebbe comunque.
export const ARTURO_PAUSA_MS = 5 * 60000;
// Un volo con `battito` (volo() di config.js) che non batte da VOLO_MUTO_MS è di una copia del mod chiusa: la sua risposta
// non arriva più, e si rilancia subito (#6392).
export const VOLO_MUTO_MS = 4000;
export const voloMuto = (v, ora) => Boolean(v?.battito) && ora - v.battito >= VOLO_MUTO_MS;
export function voloArturo(v, ora, tetto) {
  if (!v || voloMuto(v, ora)) return { fai: "lancia" };
  if (v.appeso) return ora - v.appeso < ARTURO_PAUSA_MS ? { fai: "appeso" } : { fai: "lancia" };
  if (ora - v.da < tetto) return { fai: "aspetta" };
  // una promessa che non torna mai (19/11/2026): la voce resta {da, p} per sempre e rispondeva "appeso" a
  // vita, con i todo e la barra dei progetti fermi fino al ricarico. Oltre tetto + pausa si rilancia.
  return ora - v.da < tetto + ARTURO_PAUSA_MS ? { fai: "appeso" } : { fai: "lancia" };
}

// Un percorso di watchFolder con le barre dritte e senza barra finale. Su Windows watchFolder canonicalizza la
// cartella (src/files.rs) e i percorsi arrivano col prefisso verbatim \\?\ (o \\?\UNC\): si toglie, altrimenti
// non sono mai uguali a quelli costruiti da home() (revisione del 5/12/2026).
const percorsoWatch = (p) =>
  String(p ?? "").replace(/\\/g, "/").replace(/^\/\/\?\/unc\//i, "//").replace(/^\/\/\?\//, "").replace(/\/+$/, "");
// Un lotto di watchFolder tocca l'elenco se contiene il file (o la cartella intera: rileggi tutto).
// I percorsi si confrontano senza barre finali e senza maiuscole: su Windows arrivano con \.
export function tocca(percorsi, cartella, file) {
  const n = (p) => percorsoWatch(p).toLowerCase();
  const c = n(cartella), f = n(file);
  return (percorsi ?? []).some((p) => { const x = n(p); return x === c || x === f; });
}
// Gli id di sessione che un lotto di watchFolder su ~/.cache/herdr-stato ha toccato, fra quelli senza scheda
// (revisione del 2/12 sera, R4 di #7078): il loro stato si legge dal file, senza un giro della sonda. null se il
// lotto tocca la cartella intera: lì non si sa quali file, e serve il giro.
export function idsDaRileggere(percorsi, cartella, conScheda = new Set()) {
  const n = percorsoWatch;
  const c = n(cartella).toLowerCase();
  const ids = new Set();
  for (const p of percorsi ?? []) {
    const x = n(p);
    if (x.toLowerCase() === c) return null;
    if (!x.toLowerCase().startsWith(`${c}/`)) continue;
    const id = x.slice(c.length + 1);
    if (/^[0-9A-Za-z_-]+$/.test(id) && !conScheda.has(`qui:${id}`)) ids.add(id);
  }
  return [...ids];
}
// Lo stato scritto dall'hook (una parola: working, blocked, done, idle) sulle sessioni in background di questa
// macchina, per id (#7078 R4). Come conAgenti: chiuse, addormentate, vecchie e in errore restano della sonda;
// una riga senza cambi resta lo stesso oggetto, e l'elenco senza cambi resta lo stesso elenco.
export function conStatiHook(dati, stati) {
  if (!Array.isArray(dati?.sessioni) || !stati) return dati;
  let cambiate = false;
  const sessioni = dati.sessioni.map((s) => {
    const st = (s?.host ?? "qui") === "qui" ? String(stati[s?.id] ?? "").trim() : "";
    const stato = DA_HERDR[st];
    if (!stato || s.vecchia || chiusa(s) || dorme(s) || s.stato === "errore") return s;
    const aspetta = stato === "aspetta" ? s.aspetta ?? null : null;
    if (stato === s.stato && aspetta === (s.aspetta ?? null)) return s;
    cambiate = true;
    return { ...s, stato, aspetta, daHook: st };
  });
  return cambiate ? { ...dati, sessioni } : dati;
}
// Gli stati dell'hook delle sessioni che l'elenco ha ancora fra quelle di questa macchina (revisione del 5/12/2026):
// la voce di una sessione sparita restava in memoria per sempre. Lo stesso oggetto se non si toglie niente.
export function statiHookVivi(stati, dati) {
  if (!stati || !Array.isArray(dati?.sessioni)) return stati;
  const qui = new Set(dati.sessioni.filter((s) => (s?.host ?? "qui") === "qui").map((s) => s?.id));
  const via = Object.keys(stati).filter((id) => !qui.has(id));
  if (!via.length) return stati;
  const vivi = { ...stati };
  for (const id of via) delete vivi[id];
  return vivi;
}

// Le sessioni di un gruppo che l'elenco mostra: tutte, anche quelle che aspettano un comando (fase
// "attesa", #5366). Fino al 27/11/2026 le ferme stavano dietro "N in attesa di comando" col gruppo chiuso,
// e una riga spariva appena la sessione finiva il lavoro; la decisione è di mostrarle sempre, così la
// colonna di sinistra non cambia righe col lavoro (#6817, dopo l'ordine fermo di #6804). Resta piegato
// solo il gruppo di una macchina giù da DIMENTICA_MS (giuDa, più sotto), che si apre col suo clic.
export const inAttesa = (s) => fase(s) === "attesa";
export function mostrate(g, aperto) {
  if (g.raccolta) return aperto ? g.sessioni : [];
  return g.sessioni;
}

// Cosa fa il clic: { azione: "aggancia", argv } per una sessione in background, { azione: "porta" }
// per un'interattiva ferma (prima /bg con porta-volta), { azione: "mostra", terminale } per
// un'interattiva che gira in una scheda di Herdr, { azione: "no", motivo } altrimenti.
export function clic(s) {
  if (s.vecchia) return { azione: "no", motivo: `${s.macchina} non risponde: riprova quando torna.` };
  if (s.tipo === "background") {
    if (!Array.isArray(s.attach) || !s.attach.length) return { azione: "no", motivo: "Non so come agganciare questa sessione." };
    return { azione: "aggancia", argv: s.attach };
  }
  // partita nella shell di una scheda di Herdr: sta già in Volta, il clic la porta davanti
  if (s.terminale) return { azione: "mostra", terminale: s.questa ? s.terminale : `${s.host}/${s.terminale}` };
  if (s.stato === "lavora") return { azione: "no", motivo: "Sta lavorando nel suo Terminale: la sposto quando si ferma." };
  if (s.stato === "aspetta") return { azione: "no", motivo: "Ti aspetta nel suo Terminale: rispondi lì, poi la sposto." };
  if (s.stato === "errore") return { azione: "no", motivo: "Si è fermata con un errore: aprila dal suo Terminale." };
  return { azione: "porta" };
}

// I gesti sulla riga di una sessione in background, oltre al clic che la apre (claude attach, anche se
// lavora): l'anteprima (anteprima() qui sotto, o claude logs senza trascrizione), ferma (stop) se è viva, riavvia (respawn) dopo un errore, elimina
// (rm, con conferma) se è chiusa o in errore. Un'interattiva e una riga vecchia non ne hanno: si aprono e basta.
export function azioni(s) {
  if (!s || s.vecchia || s.tipo !== "background") return [];
  const out = [{ verbo: "logs", testo: "Anteprima" }];
  if (s.stato === "lavora" || s.stato === "aspetta") out.push({ verbo: "stop", testo: "Ferma" });
  if (s.stato === "errore") out.push({ verbo: "respawn", testo: "Riavvia" });
  // Elimina solo su una sessione chiusa o in errore: una ferma ma viva si chiude con Chiudi (/fine e stop)
  if (s.stato === "errore" || chiusa(s)) out.push({ verbo: "rm", testo: "Elimina", conferma: "Sì, elimina" });
  return out;
}

// Il menu del tasto destro su una sessione (#5291), in tre gruppi (menusessione.js). Primo: Apri è il
// clic; "Nuova richiesta qui" (verbo duplica) ne apre una nuova e vuota nella stessa cartella, sulla stessa macchina, nello
// stesso progetto; "Copia la conversazione" (verbo fork) ne apre una con una copia della conversazione; "Sposta in un progetto…" è il taglia e
// incolla (12/11/2026: "tagliare"), il dialogo di cambio.js (#5292). Secondo: Rinomina e il
// contesto del progetto (contestoui.js), se la sessione ne ha uno. Terzo: Chiudi (/fine, poi stop, come
// ⌘W) e i gesti di "Altro", senza Ferma: qui la ferma Chiudi. Un'interattiva non ha un lavoro in
// background da fermare: resta senza Chiudi. Una riga vecchia ha solo Riprendi su… e Chiudi.
export function menu(s) {
  // una sessione di una macchina che non risponde: Riprendi su… (14/11/2026), una sessione nuova su
  // un'altra macchina dall'ultima lettura (promptRipresa), e Chiudi con /fine come ⌘W: il congedo aspetta
  // che la macchina torni (passoCongedo, fino a CONGEDO_VECCHIO_MS). La conversazione vera resta là.
  if (s?.vecchia) return s.tipo === "background" && !chiusa(s)
    ? [{ verbo: "riprendi", testo: "Riprendi su…" }, { verbo: "chiudi", testo: "Chiudi con /fine" }] : [];
  if (!s) return [];
  const out = [{ verbo: "apri", testo: "Apri" }, { verbo: "duplica", testo: "Nuova richiesta qui" }, { verbo: "fork", testo: "Copia la conversazione" },
    { verbo: "progetto", testo: "Sposta in un progetto…" }];
  // Sposta su… (12/11/2026): la stessa conversazione su un'altra macchina, col popup di sposta.js. Solo in
  // background; il menu la toglie se Volta non conosce altre macchine (menusessione.js).
  if (s.tipo === "background") out.push({ verbo: "sposta", testo: "Sposta su…" });
  out.push({ verbo: "rinomina", testo: "Rinomina…" });
  if (s.progetto) out.push({ verbo: "contesto", testo: "Contesto del progetto" });
  // in errore non c'è un /fine da fare: lì c'è Elimina (azioni)
  if (s.tipo === "background" && !chiusa(s) && s.stato !== "errore") out.push({ verbo: "chiudi", testo: "Chiudi con /fine" });
  return out.concat(azioni(s).filter((a) => a.verbo !== "stop"));
}

// I primi due gruppi del menu (copiare e spostare, nome e contesto); il resto va nel terzo, chiudere.
export const GRUPPI_MENU = [["apri", "duplica", "fork", "progetto", "sposta", "riprendi"], ["rinomina", "contesto"]];

// La X della riga (12/11/2026: "la X per chiudere e innescare il processo di fine"): su una
// sessione in background viva è Chiudi con /fine; su una chiusa o in errore è Elimina.
// Uno schema solo in tutta la finestra (#7141, 25/12/2026): Chiudi parte al primo clic e si annulla per ANNULLA_MS,
// come ⌘W; Elimina, che non si annulla, vuole il secondo clic su "Sì, elimina".
// Anche la riga di una macchina che non risponde ha Chiudi, come ⌘W: il congedo aspetta che torni.
// Un'interattiva non ha X: non ha un congedo. Una riga vecchia già chiusa neanche: Elimina vuole la macchina.
export function xRiga(s) {
  if (!s || s.tipo !== "background" || (s.vecchia && chiusa(s))) return null;
  const rm = azioni(s).find((a) => a.verbo === "rm");
  if (rm) return { ...rm, aiuto: "Elimina la sessione" };
  return { verbo: "chiudi", testo: "Chiudi", aiuto: "Chiudi: Arturo salva con /fine, poi la sessione si ferma" };
}

// I gesti che stanno solo nel menu: lavorano sulla riga, senza aprire il riquadro di "Altro".
export const SOLO_MENU = new Set(["apri", "chiudi", "duplica", "fork", "rinomina", "progetto", "sposta", "contesto", "riprendi"]);

// Le voci del menu che aprono il dialogo, e che cosa cambiano.
export const CAMBIA = { rinomina: "nome", progetto: "progetto" };

// Nome e progetto di una sessione si cambiano dalla finestra (#5292). Il nome scritto dalla persona:
// una riga, senza caratteri di controllo, al più 60 caratteri come un titolo. Vuoto vuol dire "torna
// al titolo automatico".
export const nomeNuovo = (testo) => String(testo ?? "").replace(/[\u0000-\u001f\u007f-\u009f]/g, " ").replace(/\s+/g, " ").trim().slice(0, 60).trim();

// Il progetto scritto dalla persona come slug, con la stessa regola di slug() in dati.js: "Due Monti"
// diventa "due-monti". Al più 40 caratteri, come la scheda del terminale. Vuoto se non resta niente.
export const progettoNuovo = (testo) => slug(testo).slice(0, 40).replace(/-+$/, "");

// I progetti fra cui scegliere nel dialogo: quelli delle sessioni dell'elenco e quelli che passa chi
// chiama (spazi aperti, cartelle della base), senza doppi, in ordine alfabetico. Un nome alternativo vale
// la chiave del suo progetto: una sessione nata nella cartella volta-celeste e il progetto volta
// sono una riga sola, "Volta" (#5506).
export function progettiNoti(dati, altri = []) {
  const visti = new Set();
  for (const p of [...(dati?.sessioni ?? []).map((s) => s.progetto), ...altri]) {
    const k = progettoNuovo(chiaveProgetto(p));
    if (k) visti.add(k);
  }
  return [...visti].sort((a, b) => a.localeCompare(b));
}

// I progetti noti che corrispondono a ciò che la persona sta scrivendo: prima quelli che cominciano così.
export function filtraProgetti(noti, testo, quanti = 8) {
  const f = progettoNuovo(testo);
  const l = noti ?? [];
  // cerca nello slug e nel titolo ("celeste" trova volta-celeste, che si chiama Volta)
  const nomi = (p) => [p, slugDi(nomeProgetto(p))];
  const presi = f ? [...l.filter((p) => nomi(p).some((x) => x.startsWith(f))), ...l.filter((p) => !nomi(p).some((x) => x.startsWith(f)) && nomi(p).some((x) => x.includes(f)))] : l;
  return presi.slice(0, quanti);
}

// La ricerca di ⌘K e ⌘O (#5369, nota dell'11/11: "accedere a chat e progetti"): un elenco
// solo di sessioni e progetti. Il testo si confronta senza maiuscole, accenti e trattini, col titolo e il
// nome della sessione, col suo progetto e col titolo, lo slug e i nomi alternativi (NOTI) di un progetto.
// Prima chi comincia col testo, poi chi lo contiene; le sessioni chiuse in fondo, perché si riaprono ma
// sono il caso raro. Senza testo: le sessioni vive più recenti (al più VIVE_SENZA_TESTO), poi i progetti
// nell'ordine dato. Con un testo l'ultima voce è sempre "Nuova richiesta" con quel testo, anche quando
// qualcosa corrisponde: chi scrive una frase intera vuole quasi sempre chiederla.
// Righe: { tipo: "sessione", s } | { tipo: "progetto", nome } | { tipo: "nuova", testo }.
export const VIVE_SENZA_TESTO = 5;
export const piano = (x) => String(x ?? "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
const alternativi = (p) => {
  const k = chiaveProgetto(p);
  return k ? Object.keys(NOTI).filter((a) => NOTI[a]?.chiave === k) : [];
};
export function cerca(sessioni, progetti, testo, quanti = 12) {
  const f = piano(testo);
  const ss = [...(sessioni ?? [])].filter((s) => s && s.sessionId).sort((a, b) => tempo(b) - tempo(a));
  const pp = [...new Set((progetti ?? []).filter(Boolean))];
  if (!f) {
    const vive = ss.filter((s) => !chiusa(s)).slice(0, VIVE_SENZA_TESTO).map((s) => ({ tipo: "sessione", s }));
    return [...vive, ...pp.map((nome) => ({ tipo: "progetto", nome }))].slice(0, quanti);
  }
  // 0: comincia col testo, 1: lo contiene, null: niente
  const voto = (campi) => {
    const c = campi.map(piano).filter(Boolean);
    return c.some((x) => x.startsWith(f)) ? 0 : c.some((x) => x.includes(f)) ? 1 : null;
  };
  const prese = [];
  ss.forEach((s, i) => {
    const v = voto([titolo(s), s.nome, s.progetto, s.progetto ? nomeProgetto(s.progetto) : "", ...alternativi(s.progetto), s.id]);
    if (v !== null) prese.push({ riga: { tipo: "sessione", s }, chiusa: chiusa(s) ? 1 : 0, v, i });
  });
  pp.forEach((nome, i) => {
    const v = voto([nome, nomeProgetto(nome), ...alternativi(nome)]);
    if (v !== null) prese.push({ riga: { tipo: "progetto", nome }, chiusa: 0, v, i: ss.length + i });
  });
  prese.sort((a, b) => a.chiusa - b.chiusa || a.v - b.v || a.i - b.i);
  return [...prese.slice(0, quanti - 1).map((x) => x.riga), { tipo: "nuova", testo: String(testo).trim() }];
}

// Il comando di "Nuova richiesta" dalla ricerca: il testo viaggia in esadecimale come in comandoCambio,
// al più TESTO_NUOVA_MAX caratteri (il resto la persona lo scrive nella sessione).
export const TESTO_NUOVA_MAX = 400;
// La checklist manda più righe e più note: il suo tetto è più largo (17/11/2026, provato sul canale background).
export const TESTO_CHECKLIST_MAX = 1000;
export const comandoNuova = (testo) => `arturo.nuova-${codifica(String(testo ?? "").trim().slice(0, TESTO_NUOVA_MAX))}`;

// Il dialogo è un'altra copia del mod: manda il cambio alla barra come comando, lo stesso di herdr-app
// do. Il testo viaggia in esadecimale (quattro cifre per carattere), perché il nome di un comando non
// porta spazi né accenti: "arturo.volta-cambia-<nome|progetto>-<esadecimale>-<chiave>", con la chiave
// macchina:id (#5643): dopo uno spostamento il solo id sta su due macchine.
export const codifica = (testo) => [...String(testo ?? "")].flatMap((c) => c.length === 2 ? [c.charCodeAt(0), c.charCodeAt(1)] : [c.charCodeAt(0)])
  .map((n) => n.toString(16).padStart(4, "0")).join("");
export const decodifica = (hex) => (String(hex ?? "").match(/[0-9a-f]{4}/g) ?? []).map((h) => String.fromCharCode(parseInt(h, 16))).join("");
export const comandoCambio = (s, cosa, valore) => `arturo.volta-cambia-${cosa}-${codifica(valore)}-${chiave(s)}`;

// Il comando di un cambio come lo riceve la barra (senza "arturo."): { cosa, valore, id } con il valore
// già ripulito, oppure null. Un progetto vuoto non è un cambio; un nome vuoto toglie il nome scritto.
export function leggiCambio(c) {
  const m = /^volta-cambia-(nome|progetto)-((?:[0-9a-f]{4})*)-(.+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const valore = m[1] === "nome" ? nomeNuovo(decodifica(m[2])) : progettoNuovo(decodifica(m[2]));
  if (m[1] === "progetto" && !valore) return null;
  return { cosa: m[1], valore, id: m[3] };
}

// Il nome scritto dalla persona va portato in Claude Code con /rename (campo daPortare della sonda):
// solo quando la sessione è ferma, perché un comando scritto mentre lavora finirebbe in coda al turno.
export const daPortare = (s) => (s && !s.vecchia && s.stato === "ferma" && typeof s.daPortare === "string" && s.daPortare.trim() ? s.daPortare.trim() : null);

// Il progetto da cui una sessione spostata deve ripartire con /inizio (#5465): solo a sessione ferma,
// mai mentre lavora o aspetta un permesso, e solo uno slug valido (va dentro un comando).
export const daIniziare = (s) => (s && !s.vecchia && s.stato === "ferma" && typeof s.daIniziare === "string"
  && /^[a-z0-9][a-z0-9-]{0,39}$/.test(s.daIniziare) ? s.daIniziare : null);

// Trascinare una sessione su un altro progetto, nella vista per progetto (12/11/2026: "voglio
// poter fare drag & drop"). Herdr non ha un trascinamento per i mod: volta.js lo costruisce con
// pressione, movimento e rilascio del mouse. Sotto MOSSA_PX di movimento è un clic, che apre la sessione.
export const MOSSA_PX = 6;
export const mosso = (da, a) => Boolean(da && a) && Math.hypot(a.x - da.x, a.y - da.y) >= MOSSA_PX;

// Lo slug del progetto dove finisce la sessione trascinata `t` ({ s, mosso }) lasciata sul gruppo `g`, o
// null: nella vista per macchina, su "Senza progetto", sul progetto dove sta già, senza movimento, con la
// macchina della sessione che non risponde.
export function arrivoTrascino(t, g, modo) {
  if (!t?.s || !t.mosso || t.s.vecchia || modo !== "progetto" || !g?.chiave) return null;
  if (chiaveProgetto(t.s.progetto) === g.chiave) return null;
  return progettoNuovo(g.chiave) || null;
}

// Il nome della copia di una conversazione: "<titolo> (copia)", entro i 60 caratteri di un titolo.
export const titoloFork = (s) => `${titolo(s).slice(0, 52).trim()} (copia)`;

// L'Anteprima di una sessione senza aprirla (#5240): l'ultima risposta e l'ultima azione che la sonda
// legge dalla trascrizione (campi risposta e azione), come blocchi { etichetta, righe } da mandare a
// capo. Del markdown toglie solo i segni (grassetto, codice, titoli, citazioni): i nomi col trattino
// basso restano interi. null se la trascrizione manca: allora Volta mostra lo schermo di claude logs.
const senzaSegni = (r) => r.replace(/\*\*|`/g, "").replace(/^\s*(#+|>)\s*/, "").replace(/\s+/g, " ").trim();
export function anteprima(s) {
  const righe = String(s?.risposta ?? "").split("\n").map(senzaSegni).filter(Boolean);
  const azione = senzaSegni(String(s?.azione ?? "").replace(/\s+/g, " ")).replace(/:$/, "");
  const out = [];
  if (righe.length) out.push({ etichetta: "Ultima risposta", righe });
  if (azione) out.push({ etichetta: "Ultima azione", righe: [azione] });
  return out.length ? out : null;
}

const conversazione = (s) => `${s.host}/${s.sessionId}`;

// Le sessioni che da una lettura all'altra sono passate a "ti aspetta", di qualunque macchina.
// Alla prima lettura nessuna: l'avviso è per un cambio, non per chi aspettava già all'apertura.
// `giaAvvisa(s)` vero toglie la sessione che avvisa già Herdr (#5587 F3.3c): quella con una scheda della
// finestra che Herdr vede come Claude Code, dove "needs you" e il suono arrivano da lui.
export function nuoveInAttesa(prima, dopo, giaAvvisa = () => false) {
  if (!prima) return [];
  const era = new Map((prima.sessioni ?? []).map((s) => [conversazione(s), s.stato]));
  return (dopo?.sessioni ?? []).filter((s) => !s.vecchia && s.stato === "aspetta" && era.get(conversazione(s)) !== "aspetta"
    && !giaAvvisa(s));
}

// L'indirizzo della scheda da guardare con terminal.peek di Herdr (#5587 F3.3c): la prima delle `schede`
// (schedeDi di terminali.js) col terminale vivo. null senza una scheda viva: peek rifiuta un terminale finito,
// e Volta mostra l'anteprima della sonda.
export function sbirciabile(schede) {
  return (schede ?? []).find((t) => t?.address && (t.state ?? "live") === "live")?.address ?? null;
}

// Lo stato dal vivo di Herdr (#5587 F3.4): una sessione con una scheda viva dove Herdr vede Claude Code
// prende lo stato da agents(), subito. La sonda gira ogni 30 s e resta la fonte di ciò che Herdr non sa:
// le sessioni senza scheda, addormentate, chiuse, in errore o di una macchina che non risponde, più
// progetto, titolo, nascite e congedi. `agenti`: agents() di Herdr; `indirizzi(s)`: le schede vive di s.
// Lo stato della sonda resta in `statoSonda`: un secondo passaggio riparte da lì, quindi si può ripetere.
export const DA_HERDR = { working: "lavora", blocked: "aspetta", done: "ferma", idle: "ferma" };
const PESO_HERDR = { blocked: 3, working: 2, done: 1, idle: 1 };
const daSonda = (s) => {
  if (!s?.statoSonda) return s;
  const { statoSonda, daHerdr: _, ...r } = s;
  return { ...r, stato: statoSonda.stato, aspetta: statoSonda.aspetta };
};
export const firmaAgenti = (agenti) => (agenti ?? []).filter((a) => a?.app === "claude-code")
  .map((a) => `${a.address}=${a.status}`).sort().join(",");
export function conAgenti(dati, agenti, indirizzi) {
  if (!Array.isArray(dati?.sessioni)) return dati;
  const vivi = new Map((agenti ?? []).filter((a) => a?.app === "claude-code" && DA_HERDR[a.status]).map((a) => [a.address, a.status]));
  let cambiate = false;
  const sessioni = dati.sessioni.map((s) => {
    const b = daSonda(s);
    let st = null;
    if (vivi.size && b && !b.vecchia && !chiusa(b) && !dorme(b) && b.stato !== "errore")
      for (const a of indirizzi(b) ?? []) { const v = vivi.get(a); if (v && (!st || PESO_HERDR[v] > PESO_HERDR[st])) st = v; }
    const stato = st ? DA_HERDR[st] : null;
    const aspetta = stato === "aspetta" ? b.aspetta ?? null : null;
    // Lo stesso stato di Herdr del giro prima tiene la stessa riga (#7134, 2/12/2026): una riga nuova a ogni
    // giro faceva un elenco nuovo, e il ricordo di sessioneDi (per elenco) ripartiva da zero ogni 2 s.
    const uguale = st && s.daHerdr === st && s.stato === stato && (s.aspetta ?? null) === aspetta
      && s.statoSonda?.stato === b.stato && (s.statoSonda?.aspetta ?? null) === (b.aspetta ?? null);
    const out = uguale ? s : !st || (stato === b.stato && aspetta === (b.aspetta ?? null)) ? b
      : { ...b, stato, aspetta, daHerdr: st, statoSonda: { stato: b.stato, aspetta: b.aspetta ?? null } };
    if (out !== s) cambiate = true;
    return out;
  });
  return cambiate ? { ...dati, sessioni } : dati;
}

// Lo stato di ogni sessione per chiave macchina:id (#5644), per le parti che agganciano una sessione in background
// in una scheda: lì Herdr non ha lo stato del terminale, e lo prendono da qui (shared arturo.volta.stati). Fino al
// 25/12/2026 la chiave era il solo id: di una sessione spostata (#5577) restava la copia che non è ferma, e la scheda
// dell'altra mostrava il suo stato. Un id su più macchine porta `doppio`: le parti senza elenco (schedeDi di terminali.js)
// sanno così che un'etichetta vecchia col solo id non dice quale copia è (#5634). Una riga vecchia, di una macchina
// che non risponde, non ha uno stato: porta solo `doppio`. `attende`: ferma, ma la riga della colonna è arancione (ti ha
// chiesto qualcosa, o un errore): il segno della sua scheda la segue (#7862).
export function statiCorti(dati) {
  /** @type {Record<string, { stato?: string, attende?: true, doppio?: true }>} */
  const out = {};
  const l = dati?.sessioni ?? [];
  const d = doppi(l);
  for (const s of l) {
    if (!s.id || (s.vecchia && !d.has(s.id))) continue;
    out[chiave(s)] = { ...(s.vecchia ? {} : { stato: s.stato }), ...(!s.vecchia && s.stato !== "aspetta" && fraseStato(s).colore === "blocked" ? { attende: true } : {}), ...(d.has(s.id) ? { doppio: true } : {}) };
  }
  return out;
}

// La versione del mod nel menu di "Impostazioni" (shared arturo.mod, lo scrive controllaMod di volta.js; la disegna Impostazioni di comuni.js):
// "versione abc1234 · 09:52", l'ora dell'ultima installazione (col giorno se non è oggi). Dopo un giorno
// senza riuscire a controllare lo dice, col motivo; così un plugin di Arturo bloccato perché forse manomesso. Dal 13/11 la riga sta nel menu di Impostazioni, e il piede ne mostra solo il pallino (#5371).
export function rigaMod(m, adesso = Date.now()) {
  if (!m?.corta) return null;
  const due = (n) => String(n).padStart(2, "0");
  // Un aggiornamento di Arturo fermato per una possibile compromissione (volta_mod.py programmi): non si riprova da solo.
  const plugin = m.programmi?.plugin;
  if (plugin?.esito === "compromesso") return { testo: `versione ${m.corta} · Arturo non si aggiorna`, avviso: plugin.motivo || "possibile compromissione: non aggiornare e segnalalo" };
  // Un mod nuovo senza la firma di Volta (#6244, volta_mod.py scarica): resta quello installato.
  if (m.esito === "compromesso") return { testo: `versione ${m.corta} · non si aggiorna`, avviso: `possibile compromissione: ${m.motivo || "la versione nuova non ha la firma di Volta"}. Non installarlo a mano e segnalalo` };
  if (m.esito === "errore" && m.giu_da && adesso / 1000 - m.giu_da > 86400) {
    const giorni = Math.floor((adesso / 1000 - m.giu_da) / 86400);
    return { testo: `versione ${m.corta} · non controllo da ${giorni} ${giorni === 1 ? "giorno" : "giorni"}`, avviso: m.motivo ?? "" };
  }
  // Il mod nuovo bocciato dal controllo dell'app da più di un giorno (#7506): prima la riga era quella di un mod a
  // posto. Vale anche se l'ultimo giro è caduto per altro (rete, Volta al lavoro): lì `motivo` non parla del rifiuto.
  if (m.rifiutata_da && adesso / 1000 - m.rifiutata_da > 86400) {
    return { testo: `versione ${m.corta} · quella nuova non si carica`, avviso: (m.esito === "rifiutato" && m.motivo) || "l'app installata non accetta la versione nuova" };
  }
  // Il core di Herdr che macOS non lascia aggiornare all'agente del core (volta_mod.py core, #6466): serve il
  // gesto in Gestione app. Dopo "non controllo da N giorni": con il controllo fermo l'esito del core è vecchio.
  const core = m.programmi?.core;
  if (core?.esito === "serve Gestione app") return { testo: `versione ${m.corta} · una parte non si aggiorna`, avviso: core.motivo || GESTO_CORE };
  // Su Windows l'app non si aggiorna da sola (volta_mod.py app_windows, #6423): se il canale ha una versione
  // più nuova di `herdr-app --version`, la riga lo dice. Niente avviso rosso: serve una ricompilazione, non un allarme.
  if (m.programmi?.app?.esito === "ricompila") return { testo: `versione ${m.corta} · Volta da ricompilare` };
  if (!m.installato) return { testo: `versione ${m.corta}` };
  const d = new Date(m.installato * 1000);
  const oggi = new Date(adesso);
  const giorno = d.toDateString() === oggi.toDateString() ? "" : `${d.getDate()}/${d.getMonth() + 1} `;
  return { testo: `versione ${m.corta} · ${giorno}${due(d.getHours())}:${due(d.getMinutes())}` };
}

// Il gesto che sblocca l'aggiornamento del core sul Mac (#6466), se l'esito non porta il suo motivo.
export const GESTO_CORE = "accendi Volta Core in Impostazioni > Privacy e sicurezza > Gestione app";

// L'avviso del core che non si aggiorna (controllaMod di volta.js), una volta per versione: `detto` è la
// versione già avvisata. Torna { verso, notifica } da mandare, o null.
export function avvisoCore(programmi, detto) {
  const c = programmi?.core;
  if (c?.esito !== "serve Gestione app") return null;
  const verso = String(c.verso ?? "");
  if (verso === detto) return null;
  return { verso, notifica: { title: "Una parte di Volta non si aggiorna", body: c.motivo || GESTO_CORE, level: "warning" } };
}

// Le animazioni delle righe (#5410). Le sessioni nuove fra due letture: entrano in dissolvenza. Alla prima
// lettura niente, altrimenti tutto l'elenco entrerebbe insieme all'apertura della finestra.
export function entrate(prima, dopo) {
  if (!prima?.sessioni) return [];
  const viste = new Set(prima.sessioni.filter((s) => s?.id).map(chiave));
  return (dopo?.sessioni ?? []).filter((s) => s?.id).map(chiave).filter((k) => !viste.has(k));
}

// I tempi: una riga entra in 180 ms e se ne va in 140 (uscire costa meno che entrare). Le righe di un
// gruppo che si apre entrano una dopo l'altra, 30 ms fra l'una e l'altra, al più 120 ms in tutto.
export const ENTRA = { duration: 180, easing: "ease-out" };
export const ESCE = { duration: 140, easing: "ease-in" };
export const SCALA_MS = 30;
export const SCALA_MAX = 120;

// Opacità e transizione di una riga. `entra`: { fase, ritardo } di una riga che entra, o undefined. In fase
// "prima" la riga disegna 0 senza transizione, così il motore parte da lì; in fase "via" chiede 1 con ENTRA
// e il ritardo della scala. `esce`: la riga se ne va, verso 0 con ESCE.
export function motoRiga(entra, esce) {
  if (esce) return { opacita: 0, politica: ESCE };
  if (entra?.fase === "prima") return { opacita: 0, politica: null };
  if (entra?.fase === "via") return { opacita: 1, politica: { ...ENTRA, delay: entra.ritardo ?? 0 } };
  return { opacita: 1, politica: ENTRA };
}
export const ritardo = (i) => Math.min(i * SCALA_MS, SCALA_MAX);

// Sposta su e Sposta tutto su (sposta.js, 12/11/2026): chi si sposta e come si conta.
// Perché la sessione non si può spostare, o null. Solo quelle in background: un'interattiva sta in un
// Terminale, e il suo processo non si ferma da qui. Una che lavora si sposta lo stesso, subito
// (11/12/2026): il turno si interrompe e riprende di là.
export function nonSiSposta(s) {
  if (!s) return "Nessuna sessione in questa scheda.";
  if (s.tipo !== "background") return "Questa sessione gira in un Terminale fuori da Volta: da qui non si sposta.";
  return null;
}

// Una sessione che sta facendo un turno: lo spostamento la interrompe, e i testi lo dicono.
export const alLavoro = (s) => s?.stato === "lavora";

// Le sessioni di "Sposta tutto su <dest>": in background, vive (né chiuse, né in errore, né di una
// macchina che non risponde), non già su `dest`. `sessioni` è l'elenco visibile di Volta (visibili()).
export const spostabili = (sessioni, dest) => (sessioni ?? []).filter((s) => !s.vecchia && !chiusa(s)
  && s.stato !== "errore" && !nonSiSposta(s) && (s.host ?? "qui") !== dest);

// Quello che passa al popup, che è un'altra copia del mod: i soli campi che servono, non la riga intera.
// `vecchia` serve al conto: senza, il popup contava le sessioni di una macchina che non risponde (#7885).
export const perSposta = (s) => (s ? { id: s.id, sessionId: s.sessionId, host: s.host ?? "qui", macchina: s.macchina,
  tipo: s.tipo, stato: s.stato, titolo: titolo(s), progetto: s.progetto ?? null, ...(s.vecchia ? { vecchia: true } : {}) } : null);

// Il conto di "Sposta tutto" su `dest`, per il popup: "3 sessioni", "3 sessioni, 1 al lavoro".
export function contoTutto(sessioni, dest) {
  const l = spostabili(sessioni, dest);
  if (!l.length) return { n: 0, testo: "niente da spostare" };
  const dopo = l.filter(alLavoro).length;
  return { n: l.length, testo: `${l.length === 1 ? "1 sessione" : `${l.length} sessioni`}${dopo ? `, ${dopo} al lavoro` : ""}` };
}

// La macchina dove nasce un progetto aperto da Volta. La scheda del progetto nella memoria dice in
// `macchina:` dove sta la sua cartella, con etichette corte scelte dalla persona ("ufficio", "portatile").
// Volta conosce le macchine coi nomi di Herdr (host e nome leggibile). Un'etichetta vale per una macchina
// quando, tolti spazi e segni, sta dentro il suo host o il suo nome. Torna l'host della prima macchina della
// scheda che risponde, oppure null: la cartella c'è anche qui, la scheda non lo dice, o nessuna risponde.
// Con null vale "Nasce su", come prima.
const compatto = (x) => String(x ?? "").toLowerCase().replace(/[^a-z0-9]/g, "");
export function macchinaDelProgetto(etichette, macchine) {
  const voglio = (etichette ?? []).map(compatto).filter(Boolean);
  const tutte = Array.isArray(macchine) ? macchine : [];
  const questa = tutte.find((m) => m?.questa);
  if (!voglio.length || !questa) return null;
  // anche gli alias (#6416): col nome canonico, l'etichetta col nome di prima vale ancora per quella macchina
  const tocca = (m, e) => compatto(m?.host).includes(e) || compatto(m?.macchina).includes(e) ||
    (Array.isArray(m?.alias) && m.alias.some((a) => compatto(a).includes(e)));
  if (voglio.some((e) => tocca(questa, e))) return null;
  for (const e of voglio) {
    const m = tutte.find((x) => x && !x.questa && !x.giu && x.host && tocca(x, e));
    if (m) return m.host;
  }
  return null;
}

// La checklist della ripartenza (17/11/2026). /inizio scrive l'elenco numerato (ripartenza-scrivi.py della
// config), la sonda lo porta in s.ripartenza, il dialogo di checklist.js lo mostra con una casella e una
// nota per riga. Richiesta: "voglio poter vedere una checklist con spazio per eventuali note per poter
// indicare ad Arturo e Volta su cosa lavorare".

// Le voci della ripartenza, in fila come nel terminale.
export const vociRipartenza = (r) => (Array.isArray(r?.filoni) ? r.filoni : []).flatMap((f) => (Array.isArray(f?.voci) ? f.voci : []));

// La lista della checklist, da due fonti (17/11: "deve funzionare associandola a tutte le convo e i
// progetti"). Con la ripartenza di /inizio vale quella, coi suoi numeri. Senza, le voci sono i task aperti del
// progetto della sessione (`vista`: l'uscita di `arturo todo --progetto X --json`, la stessa del pannello Da
// fare), divisi per chi agisce e numerati da 1. Ogni voce con un ID si lega al todo della vista (`todo`): da lì
// vengono titolo esatto e chi lo fa, che servono ai gesti. Torna { fonte, filoni, partenza } o null.
export const GRUPPI_CHECKLIST = [["tu", "Tocca a te"], ["decidi", "Decidi tu"], ["io", "Ci pensa Arturo"], ["fermo", "Fermi"]];
// Il testo della checklist senza voci (12/12/2026). Prima restava "Leggo i todo del progetto…" per sempre anche
// a lettura finita: progetto senza task aperti o errore di arturo todo. `letta`: il progetto della lettura finita.
export function checklistVuota(progetto, letta, errore) {
  if (!progetto) return "Questa sessione non ha un progetto né una ripartenza di /inizio.";
  if (letta !== progetto) return "Leggo i todo del progetto…";
  if (errore) return "Non riesco a leggere i todo adesso.";
  return `Nessun todo aperto in ${nomeProgetto(progetto)}.`;
}
// Il todo di ogni voce la prima volta che si legge, per ripartenza (#7885). Il numero può passare a un altro todo (due
// computer senza rete), e il testo della voce lo scrive la sessione: da solo non dice se il todo è ancora quello.
// `legati`: { "<quando>|<progetto>": { [id]: [titolo, progetto] } }, in shared arturo.lista.legati (ricordaTodi di checklist.js), perché
// ogni finestra è una copia del mod. Torna lo stesso oggetto se non c'è niente di nuovo. Restano due giorni, come le ripartenze.
const firmaTodo = (t) => [String(t.titolo ?? "").slice(0, 80), t.progetto ?? null];
const chiaveLegati = (r) => `${r?.quando}|${r?.progetto}`;
export function legaTodi(legati, ripartenza, ...viste) {
  const k = chiaveLegati(ripartenza), suoi = { ...(legati?.[k] ?? {}) };
  const servono = new Set(vociRipartenza(ripartenza).map((v) => v.id).filter((id) => Number.isInteger(id) && !(id in suoi)));
  let nuovi = 0;
  for (const vista of viste) for (const g of vista?.gruppi ?? []) for (const t of g?.todo ?? []) {
    if (servono.delete(t?.id)) { suoi[t.id] = firmaTodo(t); nuovi += 1; }
  }
  if (!nuovi) return legati ?? {};
  const vive = Object.entries(legati ?? {}).filter(([x]) => ripartenza.quando - Number(x.split("|")[0]) < 2 * 86400);
  return { ...Object.fromEntries(vive), [k]: suoi };
}
function todoDellaVoce(suo, v, todi) {
  const t = todi.get(v.id) ?? null;
  // stesso titolo in un altro progetto: è lo stesso todo, dopo un'unione o uno spostamento
  if (!t || !suo || firmaTodo(t)[0] === suo[0]) return { todo: t };
  const altrove = [...todi.values()].find((x) => firmaTodo(x)[0] === suo[0] && (x.progetto ?? null) === suo[1]);
  return altrove ? { id: altrove.id, todo: altrove } : { todo: null, cambiato: true, marca: "Il suo todo è cambiato" };
}
export function listaChecklist(ripartenza, vista, legati = null) {
  const todi = new Map();
  for (const g of vista?.gruppi ?? []) for (const t of g?.todo ?? []) if (Number.isInteger(t?.id)) todi.set(t.id, t);
  const suoi = legati?.[chiaveLegati(ripartenza)] ?? {};
  const lega = (v) => ({ ...v, ...(Number.isInteger(v.id) ? todoDellaVoce(suoi[v.id], v, todi) : { todo: null }) });
  if (vociRipartenza(ripartenza).length) {
    return { fonte: "ripartenza", partenza: ripartenza.partenza ?? null,
      filoni: ripartenza.filoni.map((f) => ({ nome: f.nome ?? "", voci: (f.voci ?? []).map(lega) })).filter((f) => f.voci.length) };
  }
  let n = 0;
  const filoni = GRUPPI_CHECKLIST.map(([tipo, nome]) => ({ nome,
    voci: ((vista?.gruppi ?? []).find((g) => g?.tipo === tipo)?.todo ?? []).filter((t) => Number.isInteger(t?.id))
      .map((t) => ({ n: ++n, id: t.id, testo: String(t.titolo ?? ""), marca: "", sotto: "", todo: t })) }))
    .filter((f) => f.voci.length);
  return filoni.length ? { fonte: "progetto", partenza: null, filoni } : null;
}

// Le scelte che restano quando la lista si rifà: un task nuovo nel progetto, uno chiuso altrove, una rilettura
// che cambia l'ordine. `vecchie`: { [n]: { spunta, gesto, nota, aperta } } sulla lista di prima. Una voce si
// riconosce dall'ID del task, o dal numero se non ne ha; con un'altra sessione, un'altra fonte o un'altra
// ripartenza non resta niente. Un task del progetto col titolo cambiato può essere un altro (#7885): resta la nota, che la
// persona rilegge accanto al titolo, e non la casella né il gesto. Torna le scelte sui numeri della lista nuova.
export function riportaScelte(prima, dopo, vecchie = {}) {
  const out = {};
  if (!prima || !dopo || prima.fonte !== dopo.fonte || prima.sessione !== dopo.sessione || prima.quando !== dopo.quando) return out;
  const chi = (v) => (Number.isInteger(v.id) ? `#${v.id}` : `n${v.n}`);
  const per = new Map();
  for (const v of (prima.filoni ?? []).flatMap((f) => f?.voci ?? [])) if (vecchie?.[v.n]) per.set(chi(v), [vecchie[v.n], v.testo]);
  for (const v of (dopo.filoni ?? []).flatMap((f) => f?.voci ?? [])) {
    if (!per.has(chi(v))) continue;
    const [x, testo] = per.get(chi(v));
    out[v.n] = dopo.fonte === "progetto" && testo !== v.testo ? { ...x, spunta: false, gesto: null } : x;
  }
  return out;
}

// I gesti di una riga, oltre alla casella "lavoraci adesso": l'etichetta e la parola nel testo per la sessione.
// "chi" passa il todo ad Arturo, o alla persona se è già suo. Nel testo per la sessione resta "A Claude": lo legge
// shared/inizio-risposta.md di Arturo.
export const GESTI_CHECKLIST = [["fatto", "Già fatto", "Già fatto"], ["scarta", "Scarta", "Scartati"], ["rimanda", "Rimanda", "Rimandati"], ["chi", "Ad Arturo", "A Claude"]];
// `x`: la scelta della riga. `x.a` ("io" o "tu") è a chi va il todo, fissato quando la persona preme (#7885): riprovando una
// checklist non arrivata il todo può essere già passato, e "il contrario di adesso" lo ridarebbe a chi lo aveva.
export const versoGesto = (v, x) => x?.a ?? (v?.todo?.chi === "io" ? "tu" : "io");
export const etichettaGesto = (g, v, x = null) => (g === "chi" && versoGesto(v, x) === "tu" ? "A te" : GESTI_CHECKLIST.find((x) => x[0] === g)?.[1] ?? "");

// Il testo che torna alla sessione. `lista`: quella di listaChecklist, oppure la sola ripartenza (le prove di
// prima). `scelte`: { [n]: { spunta, gesto, nota } }; `generale`: la nota in fondo. Solo le righe scelte, in
// ordine: "Lavora su 2 5. Già fatto: 3. Scartati: 4. Note: 7: testo. Nota generale". Con la ripartenza si
// usano i numeri, che la sessione conosce (FASE 3 di /inizio); coi task del progetto "#ID titolo corto",
// perché la sessione quei numeri non li ha visti. Niente di scelto né scritto: "".
// `tutto` (#6685, 25/11/2026: "troppi task in ballo"): la prima parte è "Lavora su tutto." al posto delle
// righe spuntate, che non entrano più nel testo; gesti, note e nota generale restano. Il testo non è mai vuoto:
// la FASE 3 di /inizio lo legge come una passata di scrematura sull'elenco intero.
export function testoChecklist(lista, scelte = {}, generale = "", tutto = false) {
  const pulito = (x) => String(x ?? "").replace(/\s+/g, " ").trim();
  const l = lista?.fonte ? lista : { fonte: "ripartenza", filoni: lista?.filoni ?? [] };
  const voci = (l.filoni ?? []).flatMap((f) => f?.voci ?? []);
  // il titolo corto si ferma a una parola intera, senza puntini: la frase chiude col suo punto
  const corto = (t) => (t.length > 40 ? t.slice(0, 41).replace(/\s+\S*$/, "").replace(/[\s,;:.(–-]+$/, "") : t);
  const rif = (v) => (l.fonte === "progetto" && Number.isInteger(v.id) ? `#${v.id} ${corto(pulito(v.testo))}` : String(v.n));
  const sep = l.fonte === "progetto" ? "; " : " ";
  const elenco = (filtro) => voci.filter(filtro).map(rif);
  const parti = [];
  const prese = elenco((v) => scelte?.[v.n]?.spunta);
  if (tutto) parti.push("Lavora su tutto.");
  else if (prese.length) parti.push(`Lavora su ${prese.join(sep)}.`);
  for (const [g, , parola] of GESTI_CHECKLIST) {
    const x = voci.filter((v) => scelte?.[v.n]?.gesto === g);
    if (g === "chi") {
      const a = x.filter((v) => versoGesto(v, scelte[v.n]) === "io").map(rif);
      const b = x.filter((v) => versoGesto(v, scelte[v.n]) === "tu").map(rif);
      if (a.length) parti.push(`A Claude: ${a.join(sep)}.`);
      if (b.length) parti.push(`A me: ${b.join(sep)}.`);
    } else if (x.length) parti.push(`${parola}: ${x.map(rif).join(sep)}.`);
  }
  const note = voci.map((v) => [v, pulito(scelte?.[v.n]?.nota)]).filter(([, t]) => t).map(([v, t]) => `${rif(v)}: ${t}`);
  if (note.length) parti.push(`Note: ${note.join("; ")}.`);
  const g = pulito(generale);
  if (g) parti.push(g);
  return parti.join(" ");
}

// La ripartenza è già stata mandata? `mandate`: { [sessionId]: quando } (shared arturo.checklist.mandate).
// Un /inizio nuovo scrive un quando nuovo: la checklist torna.
export const checklistMandata = (s, mandate) => Boolean(s?.ripartenza && mandate?.[s.sessionId] === s.ripartenza.quando);

// La checklist mandata resta in bozza finché la risposta non arriva (17/11/2026: "in tante
// sessioni la lista dei todo inviati non arriva"). Prima "Manda" segnava la ripartenza come mandata e
// azzerava scelte e note anche quando rispondiCoda falliva: la lista spariva. `stato`: { bozze, mandate,
// aperte } di shared arturo.checklist.*; `bozza` di una sessione: { quando, ripartenza, lista, scelte,
// generale, testo }. `esito`: { ok, errore, testo } di rispondiCoda: vale solo col testo della bozza, perché
// anche le carte della Coda passano di lì. Arrivata: la bozza esce e la ripartenza è mandata.
// Persa: la bozza resta con l'errore e il blocco si riapre, così la checklist rimette scelte e note.
export function dopoRisposta(stato, sid, esito, ora = Date.now()) {
  const bozze = { ...(stato?.bozze ?? {}) }, mandate = { ...(stato?.mandate ?? {}) }, aperte = { ...(stato?.aperte ?? {}) };
  const b = bozze[sid];
  if (!sid || !b || b.errore || String(b.testo ?? "").trim() !== String(esito?.testo ?? "").trim()) return null;
  if (esito?.ok) {
    delete bozze[sid];
    if (b.ripartenza) mandate[sid] = b.ripartenza;
  } else {
    bozze[sid] = { ...b, errore: String(esito?.errore || "la sessione non ha risposto").slice(0, 200), persa: ora };
    aperte[sid] = true;
  }
  return { bozze, mandate, aperte };
}

// Le scelte di una bozza persa sulla lista mostrata adesso, per numero di riga (riportaScelte: per ID del
// task), con la nota generale e il motivo. null se la bozza non è persa o è già stata ripresa.
export function bozzaPersa(bozza, lista, ripresa = null) {
  if (!bozza?.errore || !lista || bozza.quando === ripresa) return null;
  return { scelte: riportaScelte(bozza.lista, lista, bozza.scelte ?? {}), generale: String(bozza.generale ?? ""), tutto: bozza.tutto === true, errore: bozza.errore, quando: bozza.quando };
}

// La prova senza mouse della checklist sovrapposta (17/11/2026): `passi` sono i gesti di una persona, in ordine,
// ognuno { id | n, fai: "spunta" | "gesto" | "nota", gesto?, testo? }; con `manda` alla fine preme Manda. La parte
// li esegue nel suo timer, con lo stesso codice dei clic (checklist.js provaChecklist). Con `tutto` accende
// "Su tutto" prima di Manda (#6685).
export const comandoProvaChecklist = (passi, manda = true, tutto = false) => `arturo.checklist-prova-${codifica(JSON.stringify({ passi, manda, tutto }))}`;
export function leggiProvaChecklist(hex) {
  try {
    const d = JSON.parse(decodifica(hex));
    const passi = (Array.isArray(d?.passi) ? d.passi : []).filter((p) => p && ["spunta", "gesto", "nota"].includes(p.fai)
      && (Number.isInteger(p.id) || Number.isInteger(p.n)) && (p.fai !== "gesto" || GESTI_CHECKLIST.some((g) => g[0] === p.gesto))).slice(0, 60);
    return { passi, manda: d?.manda === true, tutto: d?.tutto === true };
  } catch { return null; }
}

// Il comando che apre la checklist: senza chiave quella della sessione davanti, con la chiave (dalla Coda)
// quella della sessione macchina:id.
export const comandoChecklist = (k = null) => (k ? `arturo.checklist-${k}` : "arturo.checklist");

// Lo stato dei dati d'uso nella riga di Impostazioni (usoui.js, #7503).
export function statoUso(u) {
  if (u?.spenta) return "Spenti";
  return u?.stato === "si" ? "Accesi" : u?.stato === "no" ? "Spenti" : "Da scegliere";
}

// Il muto di Volta (21/11/2026): i suoni di Herdr quando una sessione ti aspetta o finisce stanno in
// settings.json, campo sounds.enabled (false = muto), che Herdr rilegge da solo. `persona` è settings.json
// letto; `muto` true o false lo mette, null lo gira. Il resto del file, e i suoni scelti a mano in
// sounds.done e sounds.blocked, restano com'erano. Senza il campo i suoni sono accesi.
const oggetto = (x) => (x && typeof x === "object" && !Array.isArray(x) ? x : null);
export const inMuto = (persona) => oggetto(oggetto(persona)?.sounds)?.enabled === false;
export function conMuto(persona, muto = null) {
  const p = oggetto(persona) ?? {};
  const v = muto === null ? !inMuto(p) : Boolean(muto);
  return { ...p, sounds: { ...(oggetto(p.sounds) ?? {}), enabled: !v } };
}

// Il carattere e la grandezza delle sessioni (11/12/2026): opzioni del layout, e Herdr tiene la scelta in
// settings.json, campo layouts.<layout>.<chiave>. Il resto del file resta com'era.
export function conOpzione(persona, layout, chiave, valore) {
  const p = oggetto(persona) ?? {}, tutti = oggetto(p.layouts) ?? {};
  return { ...p, layouts: { ...tutti, [layout]: { ...(oggetto(tutti[layout]) ?? {}), [chiave]: valore } } };
}
// Il valore accanto a quello di adesso fra le scelte di un'opzione; null in fondo alla fila.
export function sceltaAccanto(opzione, adesso, passo) {
  const l = (opzione?.choices ?? []).map((c) => c.value), i = l.indexOf(adesso);
  return i < 0 ? null : l[i + passo] ?? null;
}
// L'interlinea e il contrasto minimo del testo delle sessioni (11/12/2026): campi di settings.json di Herdr, che
// vanno anche con un'app senza le opzioni del layout. 1 è il valore di Herdr: righe normali, colori intatti. Volta parte
// da 1,2 e 4,5: li scrive una volta volta_mod.py (leggibilita(), 23/12/2026, #7503) se la persona non ha scelto.
export const MISURE = {
  terminal_line_height: [1, 1.1, 1.2, 1.3, 1.4],
  minimum_contrast: [1, 3, 4.5, 7],
};
export const conMisura = (persona, chiave, valore) => ({ ...(oggetto(persona) ?? {}), [chiave]: valore });
// Il valore della fila accanto a quello di adesso, che può starne fuori (scritto a mano, o 1.2000000476 letto da
// Herdr): il primo più grande o il primo più piccolo. null in fondo alla fila o senza un numero.
export function misuraAccanto(chiave, adesso, passo) {
  if (!Number.isFinite(adesso)) return null;
  const l = (MISURE[chiave] ?? []).filter((v) => (passo > 0 ? v > adesso + 0.01 : v < adesso - 0.01));
  return (passo > 0 ? l[0] : l.at(-1)) ?? null;
}
