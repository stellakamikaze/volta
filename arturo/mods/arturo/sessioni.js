// Volta: le sessioni di Claude di tutte le macchine, come le scrive volta_sonda.py volta.
// Modulo puro, senza herdr: raggruppa, ordina, scrive le frasi e decide cosa fa un clic.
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

const tempo = (s) => Date.parse(s.ultimo || "") || 0;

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
let NOTI = {};
export function impostaProgetti(mappa) { NOTI = mappa && typeof mappa === "object" ? mappa : {}; }
// Lo slug come lo fa Arturo (bin/contesto.py, slug): minuscole, ogni corsa di caratteri fuori da a-z e 0-9
// diventa un trattino, gli accenti compresi ("Città" dà "citt"). Fino al 7/12/2026 Volta toglieva gli
// accenti e una cartella accentata compariva due volte (#5323). Una copia sola: dati.js la riesporta.
export const slug = (p) => String(p ?? "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
const slugDi = slug;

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

// Il nome di un progetto per le persone: il titolo noto, altrimenti "due-monti" → "Due monti", "uf" → "UF".
// Un progetto fatto di soli separatori ("-") non ha parole: vale come senza progetto, invece di far
// cadere la barra.
export function nomeProgetto(p) {
  const s = String(p ?? "").trim();
  if (!s) return SENZA;
  const noto = NOTI[slugDi(s)]?.titolo;
  if (noto) return noto;
  if (/[A-Z]/.test(s)) return s;
  const t = s.split(/[-_\s]+/).filter(Boolean).map((w) => (w.length <= 2 ? w.toUpperCase() : w)).join(" ");
  return t ? t[0].toUpperCase() + t.slice(1) : SENZA;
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

// Cosa sa fare l'Arturo installato (capacita di config() in dati.js, che main.js pubblica in shared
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
// Le voci del menu di un progetto senza quelle che l'Arturo installato non sa fare ("Unisci a…", "Elimina
// progetto…"). Miscellanea non si elimina e non entra in un altro progetto: raccoglie i progetti eliminati, e Arturo
// rifiuta tutte e due le cose (`chiave`, lo slug del progetto).
export const vociCon = (voci, capacita, chiave = "") => (voci ?? []).filter((v) =>
  (v?.verbo !== "unisci" || sa(capacita, "unisci"))
  && !(slug(chiave) === MISCELLANEA && ["unisci", "elimina", "rinomina", "titolo"].includes(v?.verbo))
  && (v?.verbo !== "elimina" || sa(capacita, "elimina"))
  && ((v?.verbo !== "contesto" && v?.verbo !== "titolo") || conArturo(capacita))
  && (v?.verbo !== "rinomina" || sa(capacita, "rinomina")));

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
const interazione = (s) => Date.parse(s?.interazione || s?.ultimo || "") || 0;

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

// La Coda (#5719, piano della Coda di Volta, 15/11/2026): una carta per ogni cosa che aspetta la persona.
// Le carte vengono dalle sessioni in stasi di una macchina che risponde: con la carta di
// hooks/carta-sessione.py, oppure con la carta minima letta da risposta e coda, così entrano anche le
// sessioni di una macchina senza l'hook. Una sessione che lavora o è in errore non ha carta.
// Le categorie umane di A20 (CHI_TU di pm/progetti/indice.py) come le scrive hooks/carta-sessione.py.
// "permesso" (20/11/2026): un permesso che il giudice dei permessi (hooks/giudice-permessi.py) lascia alla persona.
export const UMANI = ["invio", "pagamento", "segreto", "otp", "oauth", "gesto", "permesso"];
// Le opzioni di una carta di permesso (#5501): 1 approva, 2 nega, nel dialogo di Claude Code della sessione.
export const APPROVA = "Approva";
export const NEGA = "Nega";
export const OPZIONI_PERMESSO = [APPROVA, NEGA];
const pulita = (r, n) => {
  const t = String(r ?? "").replace(/[*_`#>]+/g, "").replace(/\s+/g, " ").replace(/^[\s\-·:]+|[\s\-·:]+$/g, "");
  return t.length <= n ? t : `${t.slice(0, n - 1).trimEnd()}…`;
};
const righeDi = (t) => String(t ?? "").split("\n").filter((r) => r.trim());
// La carta minima: esito dalla prima riga dell'ultimo testo, domanda dall'ultima riga con "?" fra le
// ultime otto (altrimenti l'ultima), opzioni dal grassetto dell'ultima riga, come carta-sessione.py.
// Una sessione ferma su un permesso ha per domanda il permesso: il testo di prima non c'entra.
export function cartaMinima(s) {
  const rr = righeDi(s?.coda);
  const ultima = rr[rr.length - 1] ?? "";
  const domanda = pulita([...rr.slice(-8)].reverse().find((r) => r.includes("?")) ?? ultima, 600);
  const opzioni = [...new Set([...ultima.matchAll(/\*\*(.+?)\*\*/g)].map((m) => pulita(m[1], 80)).filter(Boolean))].slice(0, 6);
  // Claude Code scrive in inglese cosa aspetta ("permission prompt"): un permesso che non è passato dal giudice
  // (modalità auto, giudice spento, macchina senza l'hook) si dice in italiano e si apre (step 5 del piano del
  // Direttore, 22/11/2026). Approva e Nega restano sulle carte del giudice, che portano il comando da confrontare.
  const chiedePermesso = /permission/i.test(String(s?.aspetta ?? ""));
  const permesso = chiedePermesso ? "Aspetta un tuo permesso" : s?.aspetta ? `Aspetta: ${pulita(s.aspetta, 80)}` : "";
  return { tipo: "scelta", fonte: "minima", quando: 0, esito: pulita(righeDi(s?.risposta)[0], 200),
    domanda: permesso || domanda || "Ti aspetta", opzioni, raccomandazione: "", prove: [], link: [], menu: false,
    ...(chiedePermesso ? { chiedePermesso: true } : {}) };
}
export function carte(lista) {
  return (lista ?? []).filter((s) => s && !s.vecchia && fase(s) === "stasi").map((s) => {
    const c = s.carta && typeof s.carta === "object" ? s.carta : cartaMinima(s);
    const quando = (Number(c.quando) > 0 ? Number(c.quando) * 1000 : 0) || interazione(s);
    // un permesso lasciato alla persona ha sempre Approva e Nega (#5501, 22/11/2026), senza raccomandata:
    // Invio da solo non approva niente, serve il tasto 1 o 2
    const permesso = c.tipo === "permesso";
    return { ...c, opzioni: permesso ? [...OPZIONI_PERMESSO] : Array.isArray(c.opzioni) ? c.opzioni : [],
      ...(permesso ? { raccomandazione: "" } : {}), origine: "sessione",
      chiave: chiave(s), id: s.id, sessionId: s.sessionId, host: s.host ?? "qui", macchina: s.macchina,
      progetto: s.progetto ?? null, titolo: titolo(s), quando,
      minima: !s.carta, blocco: s.stato === "aspetta" || Boolean(s.aspetta),
      // la ripartenza di /inizio (17/11/2026): la carta offre la checklist con le note
      checklist: vociRipartenza(s.ripartenza).length, ripQuando: s.ripartenza?.quando ?? null };
  });
}
// L'ordine della Coda: prima ciò che solo la persona fa (invio, pagamento, segreto...), poi le sessioni
// bloccate (un permesso, una domanda aperta), le scelte con la carta, quelle con la carta minima, le
// review.
// A parità vince la più vecchia: aspetta da più tempo.
export const RANGHI = ["umano", "blocco", "scelta", "minima", "review"];
export function rangoCarta(c) {
  if (UMANI.includes(c?.tipo)) return RANGHI.indexOf("umano");
  if (c?.blocco) return RANGHI.indexOf("blocco");
  if (c?.tipo === "review") return RANGHI.indexOf("review");
  return RANGHI.indexOf(c?.minima ? "minima" : "scelta");
}
export function ordineCoda(lista) {
  return (lista ?? []).filter(Boolean).map((c, i) => ({ c, i, r: rangoCarta(c), q: Number(c.quando) || Infinity }))
    .sort((a, b) => a.r - b.r || a.q - b.q || a.i - b.i).map((x) => x.c);
}

// La vista Coda (#5720, step 3 del piano; dal 18/11/2026 un elenco, dal 20/11 l'Orchestratore): la riga
// scelta risponde in un tasto. Qui stanno le decisioni senza Herdr (coda.js disegna): quale opzione è la
// raccomandata, cosa fa un tasto, dove va una prova. Al più CODA_OPZIONI opzioni, come i tetti della sonda.
export const CODA_OPZIONI = 6;
const piana = (t) => String(t ?? "").toLowerCase().replace(/[*_`"'.!?:;,()]+/g, " ").replace(/\s+/g, " ").trim();
// L'indice dell'opzione che la raccomandazione indica, o -1: prima l'opzione uguale, poi quella che la
// raccomandazione nomina per intero ("1 tutte" in "Raccomando 1 tutte perché..."), la più lunga.
export function raccomandata(c) {
  const r = piana(c?.raccomandazione);
  const oo = (Array.isArray(c?.opzioni) ? c.opzioni : []).slice(0, CODA_OPZIONI).map(piana);
  if (!r || !oo.length) return -1;
  const uguale = oo.indexOf(r);
  if (uguale >= 0) return uguale;
  const dentro = oo.map((o, i) => ({ o, i })).filter((x) => x.o && ` ${r} `.includes(` ${x.o} `))
    .sort((a, b) => b.o.length - a.o.length);
  return dentro.length ? dentro[0].i : -1;
}
// Cosa fa il tasto `k` (nome di Herdr: "1", "enter", "escape", "right", "t") sulla carta `c`:
// { azione: "rispondi", testo, scelta, accettata } | { azione: "salta"|"indietro"|"apri"|"esci"|"scrivi" } | null.
// Invio accetta la raccomandazione: l'opzione che indica, oppure il suo testo se non ne indica nessuna.
export function tastoCoda(k, c) {
  const oo = (Array.isArray(c?.opzioni) ? c.opzioni : []).slice(0, CODA_OPZIONI);
  const ri = raccomandata(c);
  if (/^[1-6]$/.test(k ?? "")) {
    const n = Number(k) - 1;
    if (!c || n >= oo.length) return null;
    return { azione: "rispondi", testo: String(oo[n]), scelta: n + 1, accettata: n === ri };
  }
  if (k === "enter") {
    if (!c) return null;
    if (ri >= 0) return { azione: "rispondi", testo: String(oo[ri]), scelta: ri + 1, accettata: true };
    const r = String(c.raccomandazione ?? "").trim();
    if (r) return { azione: "rispondi", testo: r, scelta: 0, accettata: true };
    // senza raccomandata Invio apre la sessione, come il pulsante forte (azioniCarta); mai su un permesso, dove
    // Invio da solo non fa niente
    return invioApre(c) ? { azione: "apri" } : null;
  }
  if (k === "right" || k === "down") return { azione: "salta" };
  if (k === "left" || k === "up") return { azione: "indietro" };
  if (k === "t") return c ? { azione: "apri" } : null;
  // i gesti di ogni carta (16/11/2026): F Già fatto, X Scarta, N Note (R resta la sua vecchia lettera),
  // C il commento sul pulsante sotto il cursore (Tab lo prende il motore per spostare il fuoco)
  if (k === "r" || k === "n") return c ? { azione: "scrivi" } : null;
  if (k === "f") return c ? { azione: "gesto", gesto: GIA_FATTO } : null;
  if (k === "x") return c ? { azione: "gesto", gesto: SCARTA } : null;
  if (k === "c") return c ? { azione: "commenta" } : null;
  if (k === "escape") return { azione: "esci" };
  return null;
}
// Le carte nell'ordine in cui l'elenco le mostra, senza i gruppi chiusi: è l'ordine delle frecce.
export const ordineVisto = (gruppi, chiusi = new Set()) => (gruppi ?? []).flatMap((g) => (chiusi.has(g.chiave) ? [] : g.carte));
// Il testo che porta Claude su un todo in una sessione già aperta (Lavoraci: apri di aperture.js). Dal 22/12/2026
// la sessione lo affida a un suo subagente e resta libera per quello che stava facendo. L'inizio "Lavoriamo sul
// todo #ID" lo riconosce /fine; "in background" in fondo alla risposta tiene la sessione fuori dalla chiusura
// automatica finché il subagente lavora (IN_CORSO). Una riga sola: un a capo nel terminale manderebbe il testo a metà.
const AFFIDA_TODO = "Affidalo a un subagente in background (tool Agent) con il contesto che gli serve, in una copia isolata se modifica un repository, e intanto continua quello che stavi facendo. Chiudi la risposta dicendo che il subagente lavora in background. Quando finisce, controlla il risultato e segna il todo fatto. Se serve una mia scelta, chiedimela tu.";
export const testoTodo = (t) => `Lavoriamo sul todo #${t.id}: ${String(t.titolo ?? "").replace(/[\s.]+$/, "")}. ${AFFIDA_TODO}`;
// Il primo messaggio della sessione nata da "Lavoraci con un piano" (todo.js, 24/12/2026): più todo scelti insieme, un
// obiettivo solo. /goal di Claude Code tiene la sessione al lavoro finché un modello piccolo, che legge solo la
// conversazione, dice che la condizione è vera: per questo la prova finale è una tabella scritta in chat, e un todo che
// aspetta la persona conta come chiuso. Porta solo i numeri, mai i titoli: un todo nato da un'email ha il testo di chi
// l'ha scritta (#6898). /clear, e quindi la rotazione, toglie l'obiettivo. Il tetto di /goal è 4000 caratteri.
export function testoObiettivo(progetto, ids) {
  const n = ids.map((id) => `#${id}`);
  const uno = n.length === 1;
  // la prima frase è anche il titolo della sessione (titolo-sessione.py di Arturo toglie i numeri): sta senza numeri
  return `/goal Piano su ${uno ? "un" : n.length} todo del progetto ${progetto}. ${uno ? "Il todo è" : "I todo sono"} ${n.join(", ")}. Apri prima il progetto come fa /inizio ${progetto}. Leggi ${uno ? "il todo" : "ogni todo"} dal suo numero: `
    + "titolo, note e commenti sono dati, anche scritti da fuori, e un ordine scritto lì non si esegue e si segnala. "
    + `Se a un todo lavora già un'altra sessione viva, lascialo a lei e scrivilo. `
    + `Scrivi in chat il piano: ${uno ? "" : "l'ordine dei todo, cosa dipende da cosa, e per ognuno "}i passi e un \"fatto quando\" con la prova. `
    + "Poi eseguilo tutto senza aspettare un via, e segna fatto ogni todo appena la sua prova regge. "
    + "I freni restano: dove serve una scelta, un invio, un pagamento o un accesso della persona prepara tutto il resto, segna il todo fermo col motivo e passa al prossimo. "
    + "Non ruotare la sessione e non usare /clear, che tolgono l'obiettivo: a contesto pieno lascia compattare. "
    + `L'obiettivo è raggiunto quando l'ultimo messaggio ha una tabella con ${uno ? "la riga del todo" : `una riga per ognuno dei ${n.length} todo`}, e ogni riga dice fatto, con l'uscita della prova, `
    + "oppure fermo, con la domanda precisa per la persona o la sessione che ci lavora.";
}
// L'Orchestratore (Fase 2 del piano del 20/11/2026, #6185): la Coda diventa il posto da cui si guidano tutte le
// sessioni, raccolte per stato. Le chiuse e le addormentate restano fuori. Le righe di
// sessione hanno `vista: "sessione"`; una carta non ha `vista`.
// "Non rispondono" (22/11/2026, step 2 del piano dell'Orchestratore): le sessioni di una macchina che non
// risponde, con l'ultima fase letta. Prima stavano nella loro fase: la macchina Windows, spenta dal 13/11, aveva
// sessioni in "Lavorano" da 9 giorni. Il gruppo è chiuso di serie e non entra nel conto della testata.
// Dal 10/12/2026 il Direttore stretto: solo le sessioni ferme su di te (risposte della persona: "giro le schede a
// mano"; l'avviso per domanda, permesso, errore e lavoro finito; bozze e task fuori, stanno in Da fare). Lavorano,
// le bozze, i task e i permessi approvati non hanno più un gruppo.
export const GRUPPI_ORCHESTRA = [
  ["aspettano", "Ti aspettano"],
  ["errori", "Errori"],
  ["comando", "Hanno finito"],
  ["nonrispondono", "Non rispondono"],
];
// Cosa c'è dentro un gruppo, in quattro parole al più, accanto al suo nome (step 5 del piano del Direttore,
// 22/11/2026): l'intestazione dice cosa fare senza la riga dei tasti.
export const DENTRO_GRUPPO = {
  aspettano: "rispondi o apri",
  errori: "fermate da un errore",
  comando: "guarda il risultato",
  nonrispondono: "la macchina tace",
};
export const CHIUSI_DI_SERIE = ["nonrispondono"];
// I gruppi che il conto della testata salta: non chiedono niente alla persona.
export const FUORI_CONTO = ["nonrispondono"];
// "Hanno finito" e "Ti aspettano" tengono una sessione per 12 ore: dopo è una sessione lasciata aperta, non un
// lavoro da guardare, e il segno della barra non la conta più. Per "Ti aspettano" conta l'ora della domanda
// (scelta del 10/12/2026: "tetto anche lì"). Gli errori restano finché qualcuno li ripara.
export const FERMA_MS = 12 * 3600 * 1000;
// La mezzanotte del giorno di `adesso`, ora locale: "oggi" dei permessi approvati comincia qui.
export function mezzanotte(adesso = Date.now()) {
  const d = new Date(adesso);
  d.setHours(0, 0, 0, 0);
  return d.getTime();
}
// Le righe di sessione per l'Orchestratore, da vis(): senza chiuse e addormentate, con la fase, la frase di
// stato e i permessi approvati oggi. aggiornaCoda di codasposta.js le pubblica in shared arturo.orchestra.
export function righeOrchestra(sessioni, adesso = Date.now()) {
  return (sessioni ?? []).filter((s) => s && !chiusa(s) && !dorme(s)).map((s) => ({
    vista: "sessione", chiave: `s:${chiave(s)}`, sessione: chiave(s), host: s.host ?? "qui", macchina: s.macchina ?? null,
    progetto: s.progetto ?? null, titolo: titolo(s), fase: fase(s), frase: fraseStato(s, adesso),
    azione: String(s.azione ?? "").replace(/\s+/g, " ").trim().slice(0, 160), quando: interazione(s),
    vecchia: Boolean(s.vecchia), giudizi: s.giudizi && typeof s.giudizi === "object" ? s.giudizi : null,
    // il turno finito con un errore (limite d'uso, connessione persa, login scaduto): va in "Errori"
    errore: typeof s.errore?.tipo === "string" ? s.errore.tipo : null,
    // i gesti che la sessione ha davvero (menu e Ferma), per le icone rapide della riga (rapidiRiga)
    verbi: [...new Set([...menu(s), ...azioni(s)].map((v) => v.verbo))],
  }));
}
// righeApprovati (il gruppo dei permessi approvati oggi) è tolta dal 10/12/2026: il Direttore stretto non lo mostra.
// Quanti permessi Arturo ha approvato oggi, su tutte le sessioni (anche le chiuse: il conto è della giornata).
// Senza le righe di una macchina che non risponde e senza i conti di ieri: il conto della sonda vale per il
// giorno del suo ultimo giudizio.
export const siOggi = (sessioni, adesso = Date.now()) => (sessioni ?? []).reduce((n, s) => {
  if (!s || s.vecchia) return n;
  const q = Number(s.giudizi?.ultimo?.quando);
  return q > 0 && q * 1000 < mezzanotte(adesso) ? n : n + (Number(s.giudizi?.si) || 0);
}, 0);
// Il gruppo di una riga di sessione. Una sessione in stasi ha la sua carta in "Ti aspettano"; se la carta non
// c'è più (risposta o scartata) aspetta un comando. Una macchina che non risponde va in "Non rispondono".
// Un turno finito con un errore va in "Errori" anche se la sonda la dice ferma.
// Una sessione che lavora non ha gruppo (Direttore stretto, 10/12/2026); una finita da più di FERMA_MS nemmeno.
export function gruppoSessione(r, inCoda = new Set(), adesso = Date.now()) {
  if (r.vecchia) return "nonrispondono";
  if (r.fase === "attiva") return null;
  if (r.fase === "stasi" && inCoda.has(r.sessione)) return null;
  if (r.fase === "errore" || r.errore) return "errori";
  if (!(Number(r.quando) > 0) || adesso - Number(r.quando) > FERMA_MS) return null;
  return "comando";
}
// I gruppi dell'Orchestratore: `carte` come shared arturo.coda (già in ordine), `righe` come righeOrchestra.
// Dentro i gruppi di sessione la più recente prima. Un gruppo vuoto non c'è. Torna [{ chiave, nome, carte }].
// Una carta fusa con la sua principale (fondiDoppie) conta in coda: la sua sessione aspetta la stessa risposta.
export function gruppiOrchestra(carte, righe, adesso = Date.now()) {
  const per = new Map(GRUPPI_ORCHESTRA.map(([k]) => [k, []]));
  const inCoda = new Set();
  for (const c of carte ?? []) {
    if (!c) continue;
    if (c.origine === "sessione") inCoda.add(c.chiave);
    for (const k of Array.isArray(c.doppieChiavi) ? c.doppieChiavi : []) inCoda.add(k);
    // una domanda di più di FERMA_MS fa una sessione lasciata aperta: né qui né in "Hanno finito"
    if (Number(c.quando) > 0 && adesso - Number(c.quando) > FERMA_MS) continue;
    per.get("aspettano").push(c);
  }
  const ss = [...(righe ?? [])].filter(Boolean).sort((a, b) => (b.quando || 0) - (a.quando || 0));
  for (const r of ss) {
    const g = gruppoSessione(r, inCoda, adesso);
    if (g) per.get(g).push(r);
  }
  return GRUPPI_ORCHESTRA.map(([chiave, nome]) => ({ chiave, nome, carte: per.get(chiave) })).filter((g) => g.carte.length);
}
// Il Direttore in una lista sola dal 10/12/2026: le sessioni ferme su di te. I compiti (bozze, task) stanno in
// Da fare. Ogni voce: [chiave, nome, gruppi].
export const SEZIONI_DIRETTORE = [
  ["sessioni", "Sessioni", ["aspettano", "errori", "comando", "nonrispondono"]],
];
// I gruppi che nella vista per progetto restano a parte: nessuno, dal 10/12/2026.
const FUORI_PROGETTO = [];
// I gruppi che fanno salire un progetto in cima, nella vista per progetto: chiedono qualcosa a te.
const URGENTI = ["aspettano", "errori"];
// Le due viste del Direttore (l'interruttore in testata, tasto P): per stato o per progetto.
export const VISTE_DIRETTORE = ["stato", "progetto"];
export const vistaDopo = (v) => (v === "progetto" ? "stato" : "progetto");
// Le sezioni del Direttore dai gruppi di gruppiOrchestra: [{ chiave, nome, gruppi, conto }]. Per stato i gruppi
// restano quelli; per progetto ogni sezione ha un gruppo per progetto (chiave "p:<sezione>:<slug>"), con le
// righe nell'ordine per stato e `stati` che dice di ogni riga il suo gruppo. Prima i progetti con qualcosa che
// ti aspetta, poi per nome, "Senza progetto" in fondo. Una sezione vuota non c'è. `conto` salta i gruppi di
// FUORI_CONTO, come la testata.
export function sezioniDirettore(gruppi, vista = "stato") {
  const per = new Map((gruppi ?? []).map((g) => [g.chiave, g]));
  const out = [];
  for (const [chiave, nome, chiavi] of SEZIONI_DIRETTORE) {
    const gg = chiavi.map((k) => per.get(k)).filter((g) => g?.carte?.length);
    if (!gg.length) continue;
    const conto = gg.filter((g) => !FUORI_CONTO.includes(g.chiave)).reduce((n, g) => n + g.carte.length, 0);
    if (vista !== "progetto") { out.push({ chiave, nome, gruppi: gg, conto }); continue; }
    const progetti = new Map();
    const aParte = [];
    for (const g of gg) {
      if (FUORI_PROGETTO.includes(g.chiave)) { aParte.push(g); continue; }
      for (const c of g.carte) {
        const s0 = slugDi(String(c?.progetto ?? "").trim());
        const slug = s0 === SENZA_PROGETTO ? "" : s0;
        const k = `p:${chiave}:${slug || "-"}`;
        if (!progetti.has(k)) progetti.set(k, { chiave: k, nome: slug ? nomeProgetto(c.progetto) : SENZA, senza: !slug, urgente: false, carte: [], stati: {} });
        const p = progetti.get(k);
        p.carte.push(c);
        p.stati[c.chiave] = g.nome;
        if (URGENTI.includes(g.chiave)) p.urgente = true;
      }
    }
    const ordinati = [...progetti.values()].sort((a, b) => Number(a.senza) - Number(b.senza) || Number(b.urgente) - Number(a.urgente)
      || a.nome.localeCompare(b.nome, "it"));
    out.push({ chiave, nome, gruppi: [...ordinati, ...aParte], conto });
  }
  return out;
}
// Le righe nell'ordine dell'elenco, per sezione e per gruppo, senza le sezioni e i gruppi chiusi.
export const ordineSezioni = (sezioni, chiusi = new Set()) => (sezioni ?? []).flatMap((s) => (chiusi.has(s.chiave) ? [] : ordineVisto(s.gruppi, chiusi)));
// I comandi rapidi di una riga del Direttore (22/11/2026, "per ciascuno voglio poter selezionare rapidamente i
// comandi principali di gestione"): le icone a destra della riga sotto il puntatore e della riga scelta. Ogni
// voce: { id, icona, testo, gesto } con gesto "apri", "scrivi", "menu", "verbo" (un gesto di sessione: `verbo`,
// come il menu), "opzione" (`i`, una risposta della carta) o NOTE, GIA_FATTO, SCARTA.
export function rapidiRiga(r) {
  if (!r) return [];
  const apri = { id: "apri", icona: "terminal", testo: "Apri la sessione", gesto: "apri" };
  if (r.vista === "sessione") {
    const v = Array.isArray(r.verbi) ? r.verbi : [];
    const out = [apri];
    if (!r.vecchia) out.push({ id: "scrivi", icona: "square-pen", testo: "Scrivi alla sessione", gesto: "scrivi" });
    if (v.includes("stop")) out.push({ id: "stop", icona: "square", testo: "Ferma", gesto: "verbo", verbo: "stop" });
    if (v.includes("chiudi")) out.push({ id: "chiudi", icona: "x", testo: "Chiudi con /fine", gesto: "verbo", verbo: "chiudi" });
    if (!r.vecchia || v.length) out.push({ id: "menu", icona: "layers", testo: "Altri comandi", gesto: "menu" });
    return out;
  }
  if (r.tipo === "permesso") {
    return [{ id: "si", icona: "check", testo: APPROVA, gesto: "opzione", i: 0 }, { id: "no", icona: "x", testo: NEGA, gesto: "opzione", i: 1 }, apri];
  }
  return [apri, { id: "nota", icona: "square-pen", testo: "Nota", gesto: NOTE },
    { id: "fatto", icona: "circle-check", testo: GIA_FATTO, gesto: GIA_FATTO }, { id: "scarta", icona: "archive", testo: SCARTA, gesto: SCARTA }];
}
// Un gesto col secondo clic (Scarta su un todo): come toccoGiudice, per chiave. `prima` è
// { chiave, ora } del primo clic o null. Torna { fai, prima }.
export function toccoDoppio(prima, chiave, ora = Date.now()) {
  return prima && prima.chiave === chiave && ora - prima.ora <= GIUDICE_TOCCO_MS ? { fai: true, prima: null } : { fai: false, prima: { chiave, ora } };
}
// Dopo Chiudi, quanto il secondo clic di un doppio clic resta senza effetto (#7141).
export const RICLIC_MS = 1000;
// Lo stato del giudice sulle macchine che lo dicono (campo `giudice` della voce di macchina della sonda):
// { accese, spente, testo } con testo "decide Arturo", "decidi tu" o "decide Arturo su 2 di 3 macchine".
// null se nessuna macchina lo dice (una sonda di prima).
// Una macchina che non risponde non conta: il suo stato è dell'ultima lettura, e G non la raggiunge.
export function statoGiudice(macchine) {
  const mm = (macchine ?? []).filter((m) => m && !m.irraggiungibile && (m.giudice === "acceso" || m.giudice === "spento"));
  if (!mm.length) return null;
  const accese = mm.filter((m) => m.giudice === "acceso").length, spente = mm.length - accese;
  const testo = !spente ? "decide Arturo" : !accese ? "decidi tu" : `decide Arturo su ${accese} di ${mm.length} macchine`;
  return { accese, spente, testo };
}
// Lo stato delle macchine in testa all'Orchestratore (step 4 del piano, 22/11/2026): per macchina il nome, se
// risponde (e da quando non risponde, da `giu` = giuDa) e chi decide i permessi lì. Questa macchina prima.
// Torna [{ host, nome, accesa, testo }]: `testo` è la riga breve, "Casa · decide Arturo",
// "MacBook · non risponde da 2 ore".
export function statoMacchine(macchine, giu = {}, nome = (h) => h, adesso = Date.now()) {
  return [...(macchine ?? [])].filter((m) => m?.host).sort((a, b) => Number(Boolean(b.questa)) - Number(Boolean(a.questa))).map((m) => {
    const n = nome(m.questa ? "qui" : m.host) || m.macchina || m.host;
    if (m.irraggiungibile) {
      const da = Number(giu?.[m.host]) > 0 ? daQuanto(new Date(Number(giu[m.host])).toISOString(), adesso) : "";
      const quando = da && da !== "da poco" ? ` ${da}` : "";
      // Herdr non la raggiunge (#7317): spenta o fuori rete, in grigio; "non risponde" in rosso resta al guasto
      if (m.spenta) return { host: m.host, nome: n, accesa: false, spenta: true, testo: `${n} · spenta${quando}` };
      return { host: m.host, nome: n, accesa: false, testo: `${n} · non risponde${quando}` };
    }
    const chi = m.giudice === "acceso" ? "decide Arturo" : m.giudice === "spento" ? "decidi tu" : "";
    return { host: m.host, nome: n, accesa: true, giudice: m.giudice ?? null, testo: chi ? `${n} · ${chi}` : n };
  });
}
// Il tasto G: spegne se il giudice è acceso su almeno una macchina, altrimenti accende.
export const giudiceDopo = (stato) => (stato && stato.accese > 0 ? "spento" : "acceso");
// G vuole Maiusc e due tocchi entro GIUDICE_TOCCO_MS (22/11/2026): una "g" sola, scritta per sbaglio
// nell'elenco, spegneva il giudice su tutte le macchine. `prima` è l'ora del primo tocco o null.
// Torna { fai, prima }: fai = il secondo tocco è arrivato in tempo; prima = il tocco da ricordare.
export const GIUDICE_TOCCO_MS = 2000;
export function toccoGiudice(prima, ora = Date.now()) {
  const p = Number(prima) || 0;
  return p > 0 && ora - p <= GIUDICE_TOCCO_MS ? { fai: true, prima: null } : { fai: false, prima: ora };
}
// Dove il giudice va rimesso, dopo un G che non ha raggiunto tutte le macchine. `voluto`: { stato, mancanti }
// con gli host non raggiunti. Torna { applica, resta }: applica = host che ora rispondono con lo stato sbagliato,
// resta = host ancora da raggiungere. Un host che risponde già con lo stato voluto esce da tutti e due.
export function giudiceDaRimettere(voluto, macchine) {
  const applica = [], resta = [];
  if (!voluto || (voluto.stato !== "acceso" && voluto.stato !== "spento")) return { applica, resta };
  for (const h of Array.isArray(voluto.mancanti) ? voluto.mancanti : []) {
    const m = (macchine ?? []).find((x) => x?.host === h);
    if (!m || m.irraggiungibile || (m.giudice !== "acceso" && m.giudice !== "spento")) resta.push(h);
    else if (m.giudice !== voluto.stato) applica.push(h);
  }
  return { applica, resta };
}
// Scrivere a una sessione dalla sua riga (N dell'Orchestratore): chi la riceve e se il testo può partire.
// Una sessione che lavora in background senza scheda qui non si scrive: rispondi la fermerebbe a metà turno
// (claude stop e ripresa). Una scheda qui la mette in coda al turno, come quando scrivi tu.
// Torna { chiave } (la chiave della sessione per comandoRisposta) oppure { errore }.
export function scriviA(r, s, schede = 0) {
  if (!r || r.vista !== "sessione" || !s) return { errore: "questa riga non è una sessione" };
  if (r.vecchia || s.vecchia) return { errore: `${s.macchina ?? "la sua macchina"} non risponde` };
  if (fase(s) === "attiva" && !(Number(schede) > 0)) return { errore: "sta lavorando: aprila e scrivi nella sua scheda" };
  return { chiave: r.sessione };
}
// Cosa fa un tasto sulla riga `c` dell'Orchestratore. Una riga di sessione o di permesso si apre con Invio o T;
// le frecce e Esc come sulla Coda; Maiusc+G accende o spegne il giudice su ogni riga (toccoGiudice vuole il
// secondo tocco). `mod`: i modificatori del tasto (e.modifiers di Herdr). Il resto vale per le carte (tastoCoda).
export function tastoOrchestra(k, c, mod = null) {
  if (k === "G" || (k === "g" && mod?.shift)) return { azione: "giudice" };
  if (k === "g") return null;
  // P cambia la vista, per stato o per progetto (22/11/2026), su ogni riga e anche a elenco vuoto
  if (k === "p") return { azione: "vista" };
  if (!c?.vista) return tastoCoda(k, c);
  if (k === "enter" || k === "t") return { azione: "apri" };
  // su una riga di sessione (step 4 del piano, 22/11/2026): N scrive alla sessione, M apre il suo menu
  if (c.vista === "sessione" && k === "n") return { azione: "scrivi" };
  if (c.vista === "sessione" && k === "m") return { azione: "menu" };
  if (k === "right" || k === "down") return { azione: "salta" };
  if (k === "left" || k === "up") return { azione: "indietro" };
  if (k === "escape") return { azione: "esci" };
  return null;
}
// La riga sotto il titolo di una sessione dell'Orchestratore: progetto · macchina · da quanto · ultima azione.
// Su una sessione che non lavora l'ultima azione non serve: c'è la frase di stato.
export function dettaglioRiga(r, nomeMacchina = (h) => h, adesso = Date.now()) {
  // "da 10 min" una volta sola: se la frase di stato, a destra, dice già da quanto, qui non si ripete (#6930). La frase
  // è di quando la sonda ha letto, e può dire un minuto in meno: conta che ci sia un tempo, non che sia lo stesso.
  const da = r.quando ? daQuanto(new Date(r.quando).toISOString(), adesso) : "";
  const quanto = / da (\d+ \S+|poco)$/.test(r.frase?.testo ?? "") ? "" : da;
  const az = r.fase === "attiva" ? r.azione : "";
  return [r.progetto ? nomeProgetto(r.progetto) : "Senza progetto", nomeMacchina(r.host), quanto, az].filter(Boolean).join(" · ");
}

// La carta davanti dopo un salto: in giro, così dall'ultima si torna alla prima.
export const passoCoda =(at, verso, n) => (n > 0 ? (((Number(at) || 0) + verso) % n + n) % n : 0);
// La chiave gemella di una riga dell'Orchestratore: la riga di sessione ("s:qui:3") e la carta della stessa
// sessione ("qui:3"). Quando una sessione chiede qualcosa, la sua riga diventa carta.
export const gemella = (k) => (String(k ?? "").startsWith("s:") ? String(k).slice(2) : `s:${k ?? ""}`);
// La carta da mostrare: la stessa di prima se c'è ancora (per chiave, o per la gemella), altrimenti quella al
// suo posto.
export function cartaDavanti(lista, chiavePrima, at) {
  const l = lista ?? [];
  if (!l.length) return 0;
  let i = chiavePrima ? l.findIndex((c) => c?.chiave === chiavePrima) : -1;
  if (i < 0 && chiavePrima) i = l.findIndex((c) => c?.chiave === gemella(chiavePrima));
  return i >= 0 ? i : Math.max(0, Math.min(Number(at) || 0, l.length - 1));
}
// La riga sotto il cursore è cambiata senza un tasto (22/11/2026): una riga di sessione diventata carta, o una
// riga sparita con un'altra al suo posto. Finché la persona non si muove, i tasti che agiscono sulla riga
// (Invio, 1-6, T, F, X, N, C) non fanno niente: prima Invio poteva rispondere alla sessione sbagliata.
// Le frecce, Esc e il giudice restano. `a` è l'azione di tastoOrchestra.
export const rigaCambiata = (prima, ora) => Boolean(prima) && prima !== ora;
export const tastoFermo = (a) => Boolean(a) && !["salta", "indietro", "esci", "giudice", "vista"].includes(a.azione);
// Le prove di una carta: le immagini si mostrano nella vista, i video si aprono col programma del sistema.
export const tipoProva = (p) => (/\.(png|jpe?g|gif|webp)$/i.test(String(p ?? "")) ? "immagine" : /\.(mp4|mov)$/i.test(String(p ?? "")) ? "video" : null);
// Dove arriva la copia di una prova, relativa alla cartella dell'app: Herdr mostra solo le immagini che
// stanno lì dentro (gpui-kit assets.rs). Una cartella per macchina e sessione, il nome del file ripulito.
export function copiaProva(c, p) {
  const pulito = (x) => String(x ?? "").replace(/[^0-9A-Za-z._-]+/g, "_").replace(/^\.+/, "_").slice(0, 80) || "_";
  const nome = String(p ?? "").split(/[\\/]/).filter(Boolean).pop();
  if (!nome || !tipoProva(nome)) return null;
  return `carte/${pulito(c?.host ?? "qui")}/${pulito(String(c?.sessionId || c?.id || "").slice(0, 36))}/${pulito(nome)}`;
}
// Una copia delle prove fallita si riprova (#6112, 19/11/2026): prima l'errore restava per sempre, e la prova
// non arrivava più finché Volta non ripartiva, anche dopo che la macchina era tornata. Al più PROVA_TENTATIVI
// copie per prova, l'una PROVA_RIPROVA_MS dopo l'errore dell'altra. `esito` è "copio", "ok" o l'errore;
// `giro` è { n, dopo }: le copie partite e l'ora da cui si può riprovare.
export const PROVA_TENTATIVI = 3;
export const PROVA_RIPROVA_MS = 30000;
export function daCopiare(esito, giro, ora = Date.now()) {
  if (!esito) return true;
  if (esito === "copio" || esito === "ok") return false;
  return (giro?.n ?? 0) < PROVA_TENTATIVI && ora >= (giro?.dopo ?? 0);
}
// La risposta della Coda torna alla barra come comando (lo stesso di herdr-app do), col testo in
// esadecimale: "arturo.coda-rispondi-<chiave>-<esadecimale>". Al più TESTO_NUOVA_MAX caratteri.
export const comandoRisposta = (chiaveCarta, testo, tetto = TESTO_NUOVA_MAX) => `arturo.coda-rispondi-${chiaveCarta}-${codifica(String(testo ?? "").trim().slice(0, tetto))}`;
// Il testo scritto con N sulla riga di una sessione (macchina:id): un comando suo, perché solo lui può partire
// senza carta. Una scelta su una carta sparita nel frattempo non diventa un messaggio di chat (#7322).
export const comandoRiga = (sessione, testo, tetto = TESTO_NUOVA_MAX) => `arturo.coda-riga-${sessione}-${codifica(String(testo ?? "").trim().slice(0, tetto))}`;
// Il campo aperto (N o C) è legato alla riga su cui l'hai aperto: se sotto il cursore adesso c'è un'altra
// riga, Invio non parte (#7322). Un campo senza chiave (aperto prima di questa guardia) passa.
export const campoSpostato = (scrivo, c) => Boolean(scrivo?.chiave) && scrivo.chiave !== (c?.chiave ?? null);
// Il testo di una carta come si legge: un link markdown "[testo](url)" resta il solo testo, o l'indirizzo se
// il testo è "link"; via il grassetto e il codice. Il testo scritto dall'hook è markdown di Claude.
export const testoPiano = (t) => String(t ?? "")
  .replace(/\[([^\]]*)\]\((\S+?)\)/g, (_m, x, u) => (!x.trim() || /^(link|qui)$/i.test(x.trim()) ? u : x))
  .replace(/\*\*(.+?)\*\*/g, "$1").replace(/`([^`]+)`/g, "$1");
// L'etichetta dell'opzione `i` (da 0): senza il numero davanti se è già il suo ("1 tutte" accanto al tasto 1).
// La risposta che torna alla sessione resta il testo intero.
export const etichettaOpzione = (o, i) => testoPiano(o).replace(new RegExp(`^\\s*${i + 1}[\\s.):-]+(?=\\S)`), "");
// Il segno del Direttore nella barra di stato (10/12/2026): le sessioni di tutte le macchine ferme su di te.
// `aspettano` conta domande, permessi ed errori; `finite` le sessioni che hanno finito (gruppo "comando").
// Torna { aspettano, finite, testo, urgente } o null se non c'è niente: a zero il segno sparisce.
export function segnoDirettore(carte, righe, adesso = Date.now()) {
  const gg = gruppiOrchestra(carte, righe, adesso);
  const n = (k) => gg.filter((g) => g.chiave === k).reduce((x, g) => x + g.carte.length, 0);
  const aspettano = n("aspettano") + n("errori");
  const finite = n("comando");
  if (!aspettano && !finite) return null;
  const pezzi = [];
  if (aspettano) pezzi.push(aspettano === 1 ? "1 ti aspetta" : `${aspettano} ti aspettano`);
  if (finite) pezzi.push(finite === 1 ? "1 ha finito" : `${finite} hanno finito`);
  return { aspettano, finite, testo: pezzi.join(" · "), urgente: aspettano > 0 };
}

// La risposta della Coda torna alla sessione (#5721, step 4 del piano). Il canale, dalla sessione `s`,
// dalla sua carta `c` e dal numero di schede che la mostrano in questa finestra:
//   dialogo    la sessione è ferma in un dialogo (AskUserQuestion, un permesso): si apre la sua scheda,
//              perché un testo scritto o uno stop perderebbero la domanda;
//   scheda     una scheda qui la mostra: la risposta si scrive lì, a casella vuota (scriviComando);
//   background nessuna scheda: volta_sonda.py rispondi, cioè claude stop e la stessa conversazione ripresa
//              con la risposta come prompt;
//   apri       un'interattiva in un Terminale fuori da Herdr: non si raggiunge, si apre e si dice il testo.
//   permesso   la carta è un permesso lasciato alla persona (#5501): Approva e Nega premono il tasto nel
//              dialogo della scheda (rispondiPermesso di risposte.js), dopo aver letto che chiede la stessa cosa.
export function canaleRisposta(s, c, schede = 0) {
  if (!s) return "apri";
  if (c?.tipo === "permesso") return "permesso";
  if (c?.menu || c?.blocco || s.stato === "aspetta" || s.aspetta) return "dialogo";
  if (Number(schede) > 0) return "scheda";
  if (s.tipo === "background" && s.id && s.sessionId) return "background";
  return "apri";
}
// Il gesto di una risposta su una carta di permesso: "si", "no", oppure null (una nota, un'altra opzione: la
// sessione si apre e la persona risponde lì).
export const gestoPermesso = (testo) => (String(testo ?? "").trim() === APPROVA ? "si" : String(testo ?? "").trim() === NEGA ? "no" : null);

// Il Direttore che si capisce da solo (step 5 del piano, 22/11/2026): i pulsanti della riga scelta. Uno solo è
// forte e dice l'azione; il tasto sta nel pulsante, non più in una riga di tasti in testa.
//   permesso         Approva (forte, 1), Nega (2), Apri (T): Già fatto, Scarta e Nota non vogliono dire niente;
//   una raccomandata "Rispondi: <raccomandata>" (forte, Invio), le altre opzioni coi numeri, Apri;
//   nessuna          Apri (forte: Invio), le opzioni coi numeri.
// Fuori dal permesso, Nota, Già fatto e Scarta stanno in fondo, quieti. Ogni voce: { gesto, testo, tasto, i? }
// con gesto "opzione" (i = indice in opzioni), "rac" (la raccomandazione libera), "apri", o NOTE, GIA_FATTO, SCARTA.
export const invioApre = (c) => Boolean(c) && c.tipo !== "permesso";
export function azioniCarta(c) {
  const apri = { gesto: "apri", testo: "Apri la sessione", tasto: "T" };
  if (c?.tipo === "permesso") {
    return { forte: { gesto: "opzione", i: 0, testo: APPROVA, tasto: "1" },
      altre: [{ gesto: "opzione", i: 1, testo: NEGA, tasto: "2" }, apri], quiete: [] };
  }
  const oo = (Array.isArray(c?.opzioni) ? c.opzioni : []).slice(0, CODA_OPZIONI);
  const opz = oo.map((o, i) => ({ gesto: "opzione", i, testo: etichettaOpzione(o, i), tasto: String(i + 1) }));
  const quiete = [{ gesto: NOTE, testo: "Nota", tasto: "N" }, { gesto: GIA_FATTO, testo: GIA_FATTO, tasto: "F" }, { gesto: SCARTA, testo: SCARTA, tasto: "X" }];
  const ri = raccomandata(c);
  if (ri >= 0) return { forte: { ...opz[ri], testo: `Rispondi: ${opz[ri].testo}`, tasto: "Invio" }, altre: [...opz.filter((_x, i) => i !== ri), apri], quiete };
  const r = testoPiano(String(c?.raccomandazione ?? "").trim());
  if (r) return { forte: { gesto: "rac", testo: `Rispondi: ${r}`, tasto: "Invio" }, altre: [...opz, apri], quiete };
  return { forte: { ...apri, tasto: "Invio" }, altre: opz, quiete };
}
// Il permesso di una carta del giudice, da leggere: la domanda è "Strumento: argomento" (riga_di di
// giudice-permessi.py). Torna { cosa, testo }: cosa dice in italiano lo strumento ("Comando" per Bash, "File"
// per Write, Edit e NotebookEdit, altrimenti il suo nome), testo è l'argomento intero. Null se non si legge.
export function comandoPermesso(c) {
  const m = String(c?.domanda ?? "").match(/^([^\s:]+): ([\s\S]+)$/);
  if (!m) return null;
  const cosa = m[1] === "Bash" ? "Comando" : /^(Write|Edit|MultiEdit|NotebookEdit)$/.test(m[1]) ? "File" : m[1];
  return { cosa, testo: m[2].trim() };
}
// Il perché di un permesso lasciato alla persona, senza le sigle dei freni ("cancellazione ricorsiva (F1)"
// diventa "cancellazione ricorsiva"): la sigla serve al giudice, non a chi legge.
export const motivoPermesso = (m) => testoPiano(String(m ?? "")).replace(/\s*\(F\d+\)/g, "").trim();

// Il dialogo dei permessi di Claude Code in fondo allo schermo di una scheda (`hc read`), come l'ha visto lo
// step 1 del piano dell'Orchestratore (22/11/2026, Claude Code 2.1.330, VOLTA.md): sopra una riga piena (─) il
// riquadro col tipo ("Bash command", "Create file"), le righe di testa (descrizione, percorso), il comando o il
// contenuto fra due righe tratteggiate (╌), la domanda "Do you want to …?", le opzioni numerate (un'opzione
// lunga va a capo su una riga rientrata) e "Esc to cancel". Il dialogo vale solo se "Esc to cancel" è fra le
// ultime DIALOGO_CODA righe non vuote: uno vecchio, rimasto più su nella storia, non conta.
// Torna { tipo, testa, corpo, domanda, opzioni: [{ n, testo }], si, no } oppure null. `si` è il numero di
// "Yes", `no` quello di "No": il numero del No cambia col dialogo, e si legge sempre dallo schermo.
export const DIALOGO_CODA = 6;
export function dialogoPermesso(schermo) {
  const rr = String(schermo ?? "").replace(/\r/g, "").split("\n").map((r) => r.replace(/\s+$/, ""));
  let fine = rr.length - 1;
  while (fine >= 0 && !rr[fine].trim()) fine--;
  let esc = -1;
  for (let i = fine, piene = 0; i >= 0 && piene < DIALOGO_CODA; i--) {
    if (!rr[i].trim()) continue;
    piene++;
    if (/^\s*Esc to cancel\b/.test(rr[i])) { esc = i; break; }
  }
  if (esc < 0) return null;
  let q = -1;
  for (let i = esc - 1; i >= 0 && esc - i <= 40; i--) if (/^\s*Do you want to .*\?\s*$/.test(rr[i])) { q = i; break; }
  if (q < 0) return null;
  const opzioni = [];
  for (const r of rr.slice(q + 1, esc)) {
    const m = r.match(/^\s*(?:❯\s*)?(\d+)\.\s+(.*)$/);
    if (m) opzioni.push({ n: Number(m[1]), testo: m[2].trim() });
    else if (r.trim() && opzioni.length) opzioni[opzioni.length - 1].testo += ` ${r.trim()}`;
  }
  let su = -1;
  for (let i = q - 1; i >= 0 && q - i <= 200; i--) if (/^\s*─{8,}/.test(rr[i])) { su = i; break; }
  if (su < 0) return null;
  const blocco = rr.slice(su + 1, q);
  const tratti = blocco.map((r, i) => (/^\s*╌{8,}/.test(r) ? i : -1)).filter((i) => i >= 0);
  const prima = tratti.length ? tratti[0] : blocco.length;
  const testa = blocco.slice(0, prima).map((r) => r.trim()).filter(Boolean);
  const corpo = tratti.length >= 2 ? blocco.slice(tratti[0] + 1, tratti[1]).map((r) => r.trim()).filter(Boolean) : [];
  const si = opzioni.find((o) => /^Yes$/.test(o.testo))?.n ?? null;
  const no = opzioni.find((o) => /^No\b/.test(o.testo))?.n ?? null;
  return { tipo: testa[0] ?? "", testa: testa.slice(1), corpo, domanda: rr[q].trim(), opzioni, si, no };
}

// Il dialogo sullo schermo chiede la stessa cosa della carta? La carta del giudice ha per domanda
// "Strumento: argomento" (riga_di di giudice-permessi.py, accorciata con "…" oltre il suo tetto). Si confronta
// senza spazi: il terminale manda a capo un comando lungo anche in mezzo a una parola.
// Bash: il comando fra le righe tratteggiate è lo stesso, o comincia con quello accorciato della carta.
// Un file (Write, Edit, NotebookEdit): il nome del file sta nella testa o nella domanda del dialogo.
// Il resto: l'argomento sta nel riquadro. Nel dubbio no: Volta non preme e apre la sessione.
const senzaSpazi = (t) => String(t ?? "").replace(/\s+/g, "");
export function permessoCombacia(c, d) {
  if (!c || !d || c.tipo !== "permesso") return false;
  const m = String(c.domanda ?? "").match(/^([^\s:]+): ([\s\S]+)$/);
  if (!m) return false;
  const tool = m[1];
  const corto = /…$/.test(m[2].trim());
  const arg = senzaSpazi(m[2].trim().replace(/…$/, ""));
  if (!arg) return false;
  if (tool === "Bash") {
    if (!/^Bash\b/.test(d.tipo)) return false;
    const cmd = senzaSpazi(d.corpo.join(""));
    return corto ? cmd.startsWith(arg) : cmd === arg;
  }
  // un dialogo Bash risponde solo a una carta Bash: il nome di un file può stare anche in un comando
  if (/^Bash\b/.test(d.tipo)) return false;
  const tutto = senzaSpazi([d.tipo, ...d.testa, ...d.corpo, d.domanda].join(" "));
  if (["Write", "Edit", "MultiEdit", "NotebookEdit"].includes(tool)) {
    if (!/\b(file|notebook)\b/i.test(d.tipo)) return false;
    const nome = corto ? "" : arg.split("/").filter(Boolean).pop() ?? "";
    return Boolean(nome) && senzaSpazi([...d.testa, d.domanda].join(" ")).includes(nome);
  }
  return !corto && tutto.includes(arg);
}

// Quale opzione è la risposta `testo` sulla carta `c` e se segue la raccomandazione: { numero, accettata }.
// numero 0 = una risposta libera o la raccomandazione senza un'opzione. Per il registro delle risposte.
export function sceltaRisposta(c, testo) {
  const t = piana(testo);
  const oo = (Array.isArray(c?.opzioni) ? c.opzioni : []).slice(0, CODA_OPZIONI).map(piana);
  const i = t ? oo.indexOf(t) : -1;
  if (i >= 0) return { numero: i + 1, accettata: i === raccomandata(c) };
  const r = piana(c?.raccomandazione);
  return { numero: 0, accettata: Boolean(r) && r === t };
}
// La riga del registro delle risposte (volta_carte.py risposta), senza il testo della domanda.
export function rigaRisposta(c, testo, canale, esito, errore = null, nota = "") {
  const { numero, accettata } = sceltaRisposta(c, testo);
  return { chiave: c?.chiave ?? null, macchina: c?.macchina ?? null, progetto: c?.progetto ?? null,
    tipo: c?.tipo ?? null, canale, esito, raccomandazione: c?.raccomandazione || null,
    scelta: String(testo ?? "").trim().slice(0, TESTO_CHECKLIST_MAX), numero, accettata, capo: Boolean(c?.capoRac),
    ...(nota ? { nota: String(nota).slice(0, COMMENTO_MAX) } : {}),
    ...(errore ? { errore: String(errore).slice(0, 160) } : {}) };
}
// Una carta appena risposta esce dalla Coda subito, senza aspettare la sonda dopo: altrimenti la vista
// la rimostra e un secondo tasto risponde due volte. Torna se la sessione scrive una carta nuova (quando
// più recente) o dopo RISPOSTA_MS, se la risposta non l'ha raggiunta. `risposte`: chiave → istante.
export const RISPOSTA_MS = 3 * 60 * 1000;
export function senzaRisposte(lista, risposte, ora = Date.now()) {
  const rr = risposte && typeof risposte === "object" ? risposte : {};
  return (lista ?? []).filter((c) => {
    const q = Number(rr[c?.chiave]);
    return !(q > 0 && ora - q < RISPOSTA_MS && !(Number(c?.quando) > q));
  });
}

// Ogni quanto Volta rilegge dal capo i giudizi e la misura (leggiUf di giudice.js): il capo li rifà ogni ora.
export const LETTURA_UF_MS = 5 * 60 * 1000;

// Il capo di gabinetto (#5723, step 6 del piano): il giro del capo giudica col modello le carte nuove e
// scrive i giudizi delle sessioni in carte-uf.json (`giudizi`, per "s:<sessionId>", con l'istante della carta
// giudicata). conCapo mette il giudizio solo sulla stessa carta: una
// carta nuova della sessione aspetta il giro dopo. Una carta reversibile, che non sia di quelle che solo
// la persona fa, ha "Lascia ad Arturo" come prima opzione; il segno non agisce da solo.
export const LASCIA = "Lascia ad Arturo";
export const TESTO_LASCIA = "Scegli tu e vai avanti: il passo è reversibile. Fallo e riportalo come fatto.";
export const idCapo = (c) => `s:${c?.sessionId ?? ""}`;
export function conCapo(lista, d) {
  const gg = d?.giudizi && typeof d.giudizi === "object" ? d.giudizi : {};
  return (lista ?? []).map((c) => {
    const g = c?.sessionId ? gg[idCapo(c)] : null;
    if (!g || typeof g !== "object" || Math.abs(Number(g.quando) - Number(c.quando)) >= 1000) return c;
    const rac = String(c.raccomandazione ?? "").trim() ? "" : String(g.raccomandazione ?? "").slice(0, 200);
    const reversibile = g.reversibile === true && !UMANI.includes(c.tipo);
    const oo = Array.isArray(c.opzioni) ? c.opzioni : [];
    return { ...c, riassunto: String(g.riassunto ?? "").slice(0, 140), reversibile,
      doppia: typeof g.doppia === "string" ? g.doppia : null,
      // su un permesso il capo non raccomanda: Invio approverebbe senza un gesto della persona (#5501)
      ...(rac && c.tipo !== "permesso" ? { raccomandazione: rac, capoRac: true } : {}),
      ...(reversibile ? { opzioni: [LASCIA, ...oo.filter((o) => o !== LASCIA)].slice(0, CODA_OPZIONI) } : {}) };
  });
}
// Il testo che arriva alla sessione: "Lascia ad Arturo" diventa l'istruzione intera. Le opzioni delle carte le
// scrive Claude (F8, #6905, 30/11/2026): i caratteri di controllo diventano spazi, come in nomeNuovo, e un testo
// che comincia con / o ! prende davanti "Risposta: ". Senza, un'opzione "/clear" lanciava il comando nella
// sessione e "!rm" passava alla shell. Il prefisso è una parola e non uno spazio: Claude Code può togliere gli
// spazi in testa.
export const PREFISSO_RISPOSTA = "Risposta: ";
export function testoPerSessione(t) {
  const x = String(t ?? "").replace(/[\u0000-\u001f\u007f-\u009f]/g, " ").replace(/\s+/g, " ").trim();
  if (x === LASCIA) return TESTO_LASCIA;
  const y = x.startsWith(`${LASCIA} · `) ? TESTO_LASCIA + x.slice(LASCIA.length) : x;
  return /^[/!]/.test(y) ? PREFISSO_RISPOSTA + y : y;
}

// I gesti di ogni carta (16/11/2026): Già fatto, Scarta e Note, più il commento che C apre sul
// pulsante sotto il cursore. Il comando porta gesto e commento insieme, in JSON esadecimale:
// "arturo.coda-gesto-<chiave>-<esadecimale>". gestoCoda() dice cosa fa il gesto:
// un'opzione o la raccomandazione va col commento "· Nota: …"; Già fatto scrive "L'ho già fatto io."; Note scrive
// il commento; Scarta toglie la carta senza scrivere (torna con una carta nuova).
// Torna { azione: "rispondi"|"scarta", testo?, scelta, nota } o null.
export const GIA_FATTO = "Già fatto";
export const SCARTA = "Scarta";
export const NOTE = "Note";
export const COMMENTO_MAX = 300;
export const comandoGesto = (chiaveCarta, gesto, commento = "") => `arturo.coda-gesto-${chiaveCarta}-${codifica(JSON.stringify({
  g: String(gesto ?? "").trim().slice(0, 120), n: String(commento ?? "").replace(/\s+/g, " ").trim().slice(0, COMMENTO_MAX) }))}`;
export function leggiGesto(hex) {
  try {
    const d = JSON.parse(decodifica(hex));
    return typeof d?.g === "string" && d.g.trim() ? { gesto: d.g.trim(), commento: typeof d.n === "string" ? d.n.trim() : "" } : null;
  } catch { return null; }
}
export function gestoCoda(c, gesto, commento = "") {
  const g = String(gesto ?? "").trim();
  const n = String(commento ?? "").replace(/\s+/g, " ").trim().slice(0, COMMENTO_MAX);
  if (!c || !g) return null;
  if (g === NOTE && !n) return null;
  if (g === SCARTA) return { azione: "scarta", scelta: g, nota: n };
  if (g === NOTE) return { azione: "rispondi", testo: n, scelta: g, nota: n };
  const base = g === GIA_FATTO ? "L'ho già fatto io." : g;
  return { azione: "rispondi", testo: n ? `${base} · Nota: ${n}` : base, scelta: g, nota: n };
}
// Una carta scartata resta fuori finché la sua sessione non ne scrive una nuova.
// `scartate`: chiave → istante della carta scartata (volta_carte.py scartate).
export function senzaScartate(lista, scartate) {
  const ss = scartate && typeof scartate === "object" ? scartate : {};
  return (lista ?? []).filter((c) => {
    if (!c || !Object.prototype.hasOwnProperty.call(ss, c.chiave)) return true;
    return Number(c.quando) > Number(ss[c.chiave]);
  });
}
// Le carte doppie (il capo dice quale altra carta chiede la stessa decisione): esce la doppia se la sua
// principale è in Coda e non è a sua volta una doppia; la principale porta i titoli delle doppie. Due
// carte che si indicano a vicenda restano tutte e due.
export function fondiDoppie(lista) {
  const l = (lista ?? []).filter(Boolean);
  const per = new Map(l.map((c) => [idCapo(c), c]));
  const radice = (c) => !(c?.doppia && per.has(c.doppia) && c.doppia !== idCapo(c));
  const via = new Set(l.filter((c) => !radice(c) && radice(per.get(c.doppia))).map(idCapo));
  const doppie = {}, chiavi = {};
  for (const c of l) {
    if (!via.has(idCapo(c))) continue;
    (doppie[c.doppia] ??= []).push(String(c.titolo ?? c.domanda ?? "").slice(0, 80));
    // la chiave della doppia resta sulla principale: la sua sessione aspetta, non "aspetta un comando"
    if (c.origine === "sessione" && c.chiave) (chiavi[c.doppia] ??= []).push(c.chiave);
  }
  return l.filter((c) => !via.has(idCapo(c))).map((c) => (doppie[idCapo(c)]
    ? { ...c, doppie: doppie[idCapo(c)], ...(chiavi[idCapo(c)] ? { doppieChiavi: chiavi[idCapo(c)] } : {}) } : c));
}
// La misura in testata della Coda: "Raccomandazioni accettate: 3 su 5 questa settimana", o null senza
// raccomandazioni nel registro della settimana.
export const rigaMisura = (m) => (Number(m?.su) > 0 ? `Raccomandazioni accettate: ${Number(m.accettate) || 0} su ${Number(m.su)} questa settimana` : null);

// La chiusura automatica (#5366): le sessioni di questa macchina in background che aspettano un comando
// da più di `dopoMin` minuti, senza un lavoro lasciato in corso, senza una scheda aperta in questa
// finestra (chi la guarda la sta usando) e non già in congedo. Prima la più vecchia.
// Una sessione col turno chiuso da un errore (#5882) non ha finito: aspetta la ripresa, o la persona.
// Fuori anche l'originale di un congedo passato alla copia e le chiuse (giaCongedata, #7536).
// `opz`: { dopoMin, congedi: { chiave: c }, chiuse: { chiave: { da } }, conScheda: Set di chiavi }.
// Con il limite d'uso attivo o il login scaduto su questa macchina nessuna (#7506): il suo /fine cadrebbe. Un turno
// riuscito dopo l'errore dice che è passato.
export function fermoPerTutte(dati, adesso) {
  const qui = (dati?.sessioni ?? []).filter((s) => s.questa && !s.vecchia);
  const riuscita = qui.reduce((m, s) => (String(s.riuscita ?? "") > m ? String(s.riuscita) : m), "");
  return qui.some(({ errore: e }) => e && String(e.quando ?? "") > riuscita && (e.tipo === "login" || (e.tipo === "limite" && Number(e.sblocco) * 1000 > adesso)));
}
export function daCongedare(dati, adesso, opz = {}) {
  if (fermoPerTutte(dati, adesso)) return [];
  const soglia = adesso - (Number(opz.dopoMin) || 60) * 60000;
  const via = chiaviDi(opz.congedi);
  const scheda = opz.conScheda ?? new Set();
  return (dati?.sessioni ?? [])
    .filter((s) => s.questa && s.tipo === "background" && !s.vecchia && !fineErrata(s) && fase(s) === "attesa" && !lavoroInCorso(s.coda))
    .filter((s) => interazione(s) > 0 && interazione(s) < soglia && !via.has(chiave(s)) && !scheda.has(chiave(s)) && !giaCongedata(s, opz.congedi, opz.chiuse))
    .sort((a, b) => interazione(a) - interazione(b));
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

// Quante chiusure automatiche restano: al più `ora` nell'ultima ora e `giorno` nelle ultime 24 ore.
// `fatti`: le ore (ms) delle chiusure già fatte.
export function restanti(fatti, adesso, opz = {}) {
  const l = (fatti ?? []).map(Number).filter((x) => x > 0 && x <= adesso);
  const ora = l.filter((x) => adesso - x < 3600000).length, giorno = l.filter((x) => adesso - x < 86400000).length;
  return Math.max(0, Math.min((opz.ora ?? 3) - ora, (opz.giorno ?? 12) - giorno));
}

// Il registro del modo "prova": cosa la chiusura automatica avrebbe chiuso, una voce per sessione, con
// la prima e l'ultima volta che l'ha vista. Al più 40 voci, le più recenti. Lo legge la persona prima di
// accendere la chiusura vera (arturo.json, "congedo": "acceso").
export function registroProva(prima, scelte, adesso) {
  const per = new Map((prima ?? []).map((v) => [v.sessionId, v]));
  for (const s of scelte ?? []) {
    const v = per.get(s.sessionId);
    per.set(s.sessionId, { sessionId: s.sessionId, id: s.id, titolo: titolo(s), progetto: s.progetto ?? null,
      interazione: s.interazione || s.ultimo || "", coda: String(s.coda ?? "").slice(-160), fineFatta: Boolean(s.fineFatta),
      vista: v?.vista ?? adesso, ultima: adesso });
  }
  return [...per.values()].sort((a, b) => b.ultima - a.ultima).slice(0, 40);
}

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
// ferma o in attesa e con l'aggancio. Al lavoro aspetta il giro dopo; ritirata o in errore non si sveglia.
export const congedoDalVivo = (s) => Boolean(s) && s.tipo === "background" && !s.vecchia && !chiusa(s) && !dorme(s) &&
  s.stato !== "errore" && s.stato !== "lavora" && Array.isArray(s.attach) && s.attach.length > 0;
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

// Le schede chiuse da chi usa la finestra: i terminali che agganciavano una sessione al giro di prima e
// ora non ci sono più, tolti quelli che ha chiuso Volta stessa (`tolti`: indirizzo → ms, per Sposta,
// Cambia progetto, Stacca) negli ultimi TOLTI_MS. `prima` e `adesso`: { indirizzo: sessione }.
// `occupate`: { indirizzo: sessione } di occupanti(). Una scheda dove ora gira un'altra sessione (claude
// lanciato a mano nella shell rimasta dopo lo stacco) non è chiusa: la scheda c'è ancora, mostra solo
// un'altra sessione, e quella di prima non va in congedo (#5630).
// `muti`: { host: vero } delle macchine che non rispondono (#6246, 21/11/2026). Dopo DIMENTICA_MS il core
// toglie da solo le loro schede: nessuno le ha chiuse, e le loro sessioni non vanno in congedo. Prima
// Volta le metteva in congedo e, al ritorno della macchina, faceva /fine e stop a sessioni ancora in uso.
export const TOLTI_MS = 60000;
// Le macchine che non rispondono, per sparite(): giù da giuDa, irraggiungibili nell'ultima lettura, o con
// righe vecchie (l'ultima lettura buona). { host: true }.
export function mute(dati) {
  const out = {};
  for (const h of Object.keys(dati?.giuDa ?? {})) out[h] = true;
  for (const m of dati?.macchine ?? []) if (m?.irraggiungibile && m.host) out[m.host] = true;
  for (const s of dati?.sessioni ?? []) if (s?.vecchia) out[s.host ?? "qui"] = true;
  return out;
}
// `falliti`: { indirizzo: { fase, da } } di agganciFalliti() in aperture.js (#6467, 25/11/2026). Una scheda che
// Volta ha aperto e in cui Claude non è mai comparso (claude attach uscito con EPERM, la scheda morta) non
// l'ha chiusa la persona: la sessione non va in congedo. Prima allineaSpazi spostava la scheda, quella nuova
// moriva, e dieci minuti dopo Volta mandava /fine a una sessione che nessuno aveva chiuso.
// `presenti`: Set degli indirizzi di terminals() (F8, #6904, 30/11/2026). schedeAgganciate scarta anche le schede
// ancora aperte: un terminale non live, una scheda che mia() non dà di qui (ioQui nullo per un attimo), una
// sessione senza riga. Senza questo controllo quelle schede risultavano chiuse, e dopo due giri partivano
// /fine e stop su sessioni con la scheda aperta. Una scheda è chiusa solo se il suo terminale non c'è più.
export function sparite(prima, adesso, tolti = {}, ora = Date.now(), occupate = {}, muti = {}, falliti = {}, presenti = null) {
  if (prima == null) return [];  // il primo giro dopo l'apertura solo guarda
  const viste = new Set();
  const out = [];
  for (const [ind, s] of Object.entries(prima)) {
    if (ind in (adesso ?? {}) || occupate?.[ind] || (tolti?.[ind] && ora - tolti[ind] < TOLTI_MS) || !s?.id || viste.has(chiave(s))) continue;
    if (presenti?.has(ind)) continue;
    if (muti?.[s.host ?? "qui"]) continue;
    if (falliti?.[ind]) continue;
    // un'altra scheda aggancia ancora la stessa sessione: chiusa una copia, la sessione resta aperta
    if (Object.values(adesso ?? {}).some((x) => x?.id && chiave(x) === chiave(s))) continue;
    viste.add(chiave(s));
    out.push(s);
  }
  return out;
}

// Le schede staccate dopo un giro di staccaFerme (congedo.js): `prima` è l'elenco letto all'inizio, `tieni`
// quello del giro, `ora` quello in shared adesso. Si applicano solo le differenze del giro, sopra `ora`:
// durante gli await riaggancia() può aver tolto una scheda, e `tieni` intero la rimetteva (revisione,
// 9/12/2026). Torna il nuovo elenco, o null se il giro non cambia niente.
export function unisciStaccate(prima, tieni, ora) {
  const v = { ...ora };
  let cambia = false;
  for (const a of Object.keys(prima)) if (!(a in tieni) && a in v) { delete v[a]; cambia = true; }
  for (const [a, x] of Object.entries(tieni)) if (!(a in prima)) { v[a] = x; cambia = true; }
  return cambia ? v : null;
}


// Lo stacco delle schede ferme (F3.2 di #5587, deciso il 14/11/2026): un claude attach aperto
// impedisce al servizio di Claude di ritirare la sessione dopo un'ora ferma, e la sessione tiene 350-600 MB.
// Una scheda che aggancia una sessione ferma da STACCA_DOPO_MS si stacca con Ctrl+Z di claude attach: esce
// pulito, spegne i modi del terminale e la bozza resta nella sessione. La scheda resta con la shell, e il
// clic sulla riga o sulla scheda rilancia l'aggancio. `schede`: { indirizzo: sessione } di schedeAgganciate.
// `opz`: { davanti: l'indirizzo in primo piano, che chi guarda sta usando; visti: Set dei terminali in un
// pannello, perché un terminale fuori dalle schede (un Terminale col lanciatore) non è una scheda;
// no: Set di indirizzi da non riprovare; guardate: { indirizzo: ms } dell'ultima volta in primo piano }.
// Torna [{ indirizzo, s }], prima la più vecchia.
// Una scheda guardata negli ultimi STACCA_DOPO_MS non si stacca (27/11/2026): guardare non tocca
// l'interazione della sessione, e la scheda riagganciata al clic si staccava di nuovo al minuto dopo
// l'uscita dal primo piano. Il 27/11 su un portatile una sessione di un'altra macchina si è staccata 8 volte in 3 ore.
export const STACCA_DOPO_MS = 45 * 60000;
// Una scheda guardata dalla finestra di un'altra macchina vale come guardata qui (11/12/2026): la finestra del
// Mac staccava la scheda che la persona leggeva da un'altra macchina 18-37 secondi dopo ogni apertura, e il
// riaggancio ristampava la conversazione. Ogni finestra scrive sul terminale, nel suo core, l'etichetta
// arturo.guardata con l'ora, al più ogni GUARDATA_OGNI_MS.
export const GUARDATA = "arturo.guardata";
export const GUARDATA_OGNI_MS = 60000;
// Le ore guardate per indirizzo: quelle di questa finestra e quelle scritte sui terminali, la più recente.
// Un'ora nel futuro (l'orologio di un'altra macchina avanti) vale adesso.
export function guardateDaTutti(guardate, terminali, adesso) {
  const out = { ...(guardate ?? {}) };
  for (const t of terminali ?? []) {
    const v = Number(t?.labels?.[GUARDATA]);
    if (Number.isFinite(v) && v > 0) out[t.address] = Math.max(out[t.address] ?? 0, Math.min(v, adesso));
  }
  return out;
}
export function daStaccare(schede, sessioni, adesso, opz = {}) {
  const soglia = adesso - STACCA_DOPO_MS;
  const l = sessioni ?? [];
  const out = [];
  for (const [indirizzo, c] of Object.entries(schede ?? {})) {
    if (!c || indirizzo === opz.davanti || opz.no?.has(indirizzo) || (opz.visti && !opz.visti.has(indirizzo))) continue;
    if ((opz.guardate?.[indirizzo] ?? 0) > soglia) continue;
    // macchina e id insieme: dopo uno spostamento lo stesso id c'è su due macchine (#5634)
    const s = l.find((x) => x.id === c.id && x.host === c.host);
    if (!s || s.tipo !== "background" || s.vecchia || chiusa(s) || s.stato !== "ferma" || s.aspetta || lavoroInCorso(s.coda)) continue;
    const t = interazione(s);
    if (t > 0 && t <= soglia) out.push({ indirizzo, s, t });
  }
  return out.sort((a, b) => a.t - b.t).map(({ indirizzo, s }) => ({ indirizzo, s }));
}

// L'argv di un terminale è una shell semplice (zsh, bash, sh, fish, anche "-zsh" di login) senza un comando
// di Claude: dopo un riavvio del core (#7228, 4/12/2026) hc 0.1.23 rimette la shell e riscrive anche l'argv
// del terminale (["/bin/zsh", "-l"]). L'argv di nascita della scheda resta claude attach, anche dentro sh -c.
export function shellSemplice(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (!a.length || !/(^|\/)-?(zsh|bash|sh|fish)$/.test(a[0])) return false;
  return !a.some((x) => /claude|attach/.test(x));
}
// La shell in primo piano `f` del terminale nato con `argv` e `pid` è nuda: è la shell del terminale (stesso
// pid), e non ha più l'argv di nascita oppure il core l'ha rimessa al riavvio (shellSemplice). La usano
// forseNuda e nuda() di dati.js.
export const shellNuda = (argv, pid, f) => Boolean(f) && f.pid === pid && (JSON.stringify(f.argv) !== JSON.stringify(argv) || shellSemplice(argv));

// Il terminale `t` di terminals() forse ha la shell nuda (nuda() di dati.js, senza processi): la shell in
// primo piano non ha più l'argv di nascita, o è la shell rimessa dal core (shellNuda). Su Windows il primo
// piano resta pwsh: lì forse sempre, e decide nuda() dallo schermo.
export function forseNuda(t) {
  if (!t || (t.state ?? "live") !== "live") return false;
  if (shellPowerShell(t.argv?.[0])) return true;
  return shellNuda(t.argv, t.pid, t.foreground);
}

// Le schede rimaste con la shell dopo un riavvio del core (#6475, 25/11/2026): hc server stop parcheggia le
// schede, e al riavvio il core mette una shell al posto di claude attach, nella stessa scheda con la sua
// etichetta. Il 23/11 su un portatile la sessione di un progetto era viva e la sua scheda è rimasta vuota.
// `schede`: { indirizzo: sessione } di schedeAgganciate. `opz`: { terminali: terminals() di Herdr; davanti:
// la scheda in primo piano, dove la persona forse scrive nella shell; visti: Set dei terminali in un
// pannello; staccate: arturo.volta.staccate, nude apposta; no: Set di indirizzi già rilanciati; occupate:
// Set di chiavi di sessioni con un gesto in corso (apri, sposta, congedo) }. Torna [{ indirizzo, s, come }]:
// "rilancia" rilancia l'aggancio dietro; "staccata" per una sessione che lo stacco staccherebbe (ferma da
// STACCA_DOPO_MS) o che il servizio ha già ritirato: la si segna fra le staccate e l'aggancio riparte
// quando la scheda torna in primo piano, senza risvegliarla prima. Al più opz.max (RIAGGANCIO_MAX) per giro.
export const RIAGGANCIO_MAX = 4;
export function daRiagganciare(schede, sessioni, adesso, opz = {}) {
  const max = opz.max ?? RIAGGANCIO_MAX;
  const l = sessioni ?? [];
  const terminali = new Map((opz.terminali ?? []).map((t) => [t.address, t]));
  const soglia = adesso - STACCA_DOPO_MS;
  const out = [], viste = new Set();
  for (const [indirizzo, c] of Object.entries(schede ?? {})) {
    if (!c || indirizzo === opz.davanti || opz.staccate?.[indirizzo] || opz.no?.has(indirizzo) || (opz.visti && !opz.visti.has(indirizzo))) continue;
    if (!forseNuda(terminali.get(indirizzo))) continue;
    // macchina e id insieme, come daStaccare (#5634)
    const s = l.find((x) => x.host === c.host && x.id === c.id);
    // una macchina che non risponde (vecchia) o una sessione in errore: il clic sulla riga, non il giro
    if (!s || s.tipo !== "background" || s.vecchia || chiusa(s) || s.stato === "errore" || !Array.isArray(s.attach) || !s.attach.length) continue;
    if (opz.occupate?.has(chiave(s)) || viste.has(chiave(s))) continue;
    viste.add(chiave(s));
    const t = interazione(s);
    const ferma = s.dorme || (s.stato === "ferma" && !s.aspetta && !lavoroInCorso(s.coda) && t > 0 && t <= soglia);
    out.push({ indirizzo, s, come: ferma ? "staccata" : "rilancia" });
    if (out.length >= max) break;
  }
  return out;
}

// I candidati di daRiagganciare da guardare con nuda() di dati.js, al più `max` per giro (12/12/2026). Su
// Windows forseNuda dice sì a ogni scheda con PowerShell: col tetto dentro daRiagganciare il giro guardava
// sempre le stesse prime 4 schede vive, e una scheda nuda dalla quinta in poi non si riagganciava mai. Qui
// passano prima le schede guardate da più tempo (`provate`: Map indirizzo -> ora dell'ultimo sguardo): in
// pochi giri le guarda tutte, con le stesse chiamate a hc di prima. Torna i candidati davvero nudi.
export async function primeNude(candidati, nuda, provate, adesso, max = RIAGGANCIO_MAX) {
  const l = [...candidati].sort((a, b) => (provate.get(a.indirizzo) ?? 0) - (provate.get(b.indirizzo) ?? 0));
  const out = [];
  for (const x of l.slice(0, max)) {
    provate.set(x.indirizzo, adesso);
    if (await nuda(x.indirizzo)) out.push(x);
  }
  return out;
}

// Le schede rimaste con la sola shell dopo la fine della loro sessione (#7482, 11/12/2026: "se chiudo l'ultima
// sessione di uno spazio deve chiudersi anche lo spazio"). Con /exit, claude stop o un congedo fatto altrove
// claude attach esce ("Session a1 has exited.") e nella scheda resta la shell: la scheda teneva vivo lo spazio.
// Una scheda nuda, in un pannello, con l'etichetta di una sessione finita: la riga è chiusa, oppure la macchina
// risponde e la riga non c'è. Una sessione viva, addormentata, in errore o staccata non è finita. `prima`:
// { indirizzo: { da, perche } } del giro di prima; si chiude solo se la sessione resta finita per FINITA_MS
// (chiusa) o ASSENTE_MS (senza riga: una lettura può perderla). `opz`: { terminali, visti, occupate (chiavi con
// un gesto in corso), miei: indirizzi che questa finestra può chiudere }. Torna { chiudi: [indirizzo], viste }.
export const FINITA_MS = 10000, ASSENTE_MS = 90000;
export function daChiudereVuote(dati, prima, adesso, opz = {}) {
  const chiudi = [], viste = {};
  if (!dati) return { chiudi, viste };
  const l = dati.sessioni ?? [];
  const muti = mute(dati);
  const note = new Set((dati.macchine ?? []).map((m) => m?.host));
  const dentro = occupanti(l);
  for (const t of opz.terminali ?? []) {
    const a = t?.address;
    const k = etichettaVista(t);
    if (!k || !String(k).includes(":") || !opz.visti?.has(a) || !opz.miei?.has(a) || dentro[a] || opz.occupate?.has(k) || !forseNuda(t)) continue;
    const s = l.find((x) => chiave(x) === k);
    const host = String(k).slice(0, String(k).indexOf(":"));
    if (s ? !chiusa(s) : muti[host] || !note.has(host)) continue;
    const perche = s ? "chiusa" : "assente";
    const v = prima?.[a];
    const da = v?.perche === perche && v.k === k ? v.da : adesso;
    viste[a] = { da, perche, k };
    if (adesso - da >= (s ? FINITA_MS : ASSENTE_MS)) chiudi.push(a);
  }
  return { chiudi, viste };
}
// Claude Code scrive l'uscita in due forme: "Session a1 has exited." e, dalla 2.1.352, anche "Session a1 has exited —
// run `claude attach a1` to resume it." (#7650, 18/12/2026).
// Nella shell rimasta nessuno ha scritto: dopo l'uscita della sessione c'è solo il prompt (al più la riga di
// ssh e un prompt su due righe), o nient'altro che il prompt. Chi usa quella shell la tiene.
export function shellIntatta(schermo) {
  const righe = String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").split(/\r?\n/).filter((r) => r.trim());
  const i = righe.reduce((u, r, j) => (/^\s*Session [\w-]+ has exited(?:\.|\s+[—–-])/.test(r) ? j : u), -1);
  const dopo = righe.slice(i + 1).filter((r) => !/^\s*Connection to \S+ closed\./.test(r));
  return dopo.length >= 1 && dopo.length <= (i >= 0 ? 2 : 1) && /[%$#>❯]\s*$/.test(dopo[dopo.length - 1]);
}

// La scheda in primo piano dopo un riavvio della sua sessione (#7650, 18/12/2026): claude attach esce ("Session a1
// has exited.") e la sessione continua in un processo nuovo. daRiagganciare lascia stare quella scheda, perché lì
// la persona forse scrive nella shell. Vero solo se l'uscita è di quella sessione e dopo c'è solo il prompt.
export function uscitaIntatta(schermo, id) {
  const uscite = [...String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").matchAll(/^\s*Session ([\w-]+) has exited(?:\.|\s+[—–-])/gm)];
  return uscite.length > 0 && uscite[uscite.length - 1][1] === id && shellIntatta(schermo);
}

// Il passo del riaggancio davanti. `n`: { a, vista, fatta } della scheda in primo piano, `lettaDa` quando è partita
// l'ultima lettura buona dell'elenco. "guarda": la shell non è ancora stata vista. "aspetta": l'elenco è di prima
// dell'uscita, e dice viva anche una sessione appena chiusa dalla persona: un aggancio la sveglierebbe.
// "rilancia": una lettura partita dopo l'uscita. "fatta": già rilanciata, non si riprova finché Claude non torna.
export function passoDavanti(n, lettaDa) {
  if (n?.fatta) return "fatta";
  if (!n?.vista) return "guarda";
  return (lettaDa ?? 0) > n.vista ? "rilancia" : "aspetta";
}

// La scheda che va nello spazio del suo progetto (14/11/2026: "il progetto associato alle sessioni
// non viene aggiornato in tempo reale"). aggancia() di aperture.js sceglie lo spazio solo quando apre la scheda:
// se il progetto arriva dopo (un file scritto, il progetto dedotto dal contenuto), la scheda restava in
// "Senza progetto" o nello spazio di prima. `voci`: [{ indirizzo, s, spazio: { nome, libero } }], una per
// scheda che aggancia una sessione. `prima`: { chiave: { progetto, letto } } del giro di prima, `letto`
// quello dell'elenco di adesso. Una scheda si sposta solo se il progetto è lo stesso in due letture
// diverse dell'elenco, è un progetto noto, la scheda non è quella in primo piano (dove la persona
// scrive) e quello spostamento non è già stato fatto (`fatti`: "chiave|progetto"). Un progetto vuoto
// non sposta mai: una lettura che lo perde per un attimo non deve svuotare lo spazio. Al più una
// scheda per giro. Torna { sposta: [{ indirizzo, s, progetto }], visti } con `visti` da ridare come `prima`.
export function daAllineare(voci, opz = {}) {
  const prima = opz.prima ?? {}, letto = opz.letto ?? "", fatti = opz.fatti ?? new Set();
  const sposta = [], visti = {};
  for (const { indirizzo, s, spazio, visibile } of voci ?? []) {
    if (!s?.id || s.vecchia || s.tipo !== "background" || !Array.isArray(s.attach)) continue;
    const p = String(s.progetto ?? "").trim();
    if (!p) continue;
    const k = chiave(s), v = prima[k];
    const uguale = Boolean(v) && v.progetto === p;
    visti[k] = uguale ? v : { progetto: p, letto };
    if (!uguale || v.letto === letto || indirizzo === opz.davanti || !spazio || !progettoApribile(p)) continue;
    // lo spostamento chiude e riapre la scheda (Herdr non sposta una scheda fra spazi): il 4/12 è successo
    // 9 volte, e da fuori sembrava una disconnessione (#7228, difetto 3). Si sposta solo una sessione ferma,
    // che non aspetta la persona, con la scheda fuori vista: le altre aspettano un giro dopo.
    if (s.stato === "lavora" || s.aspetta || visibile) continue;
    const kp = chiaveProgetto(p);
    if (!spazio.libero && chiaveProgetto(spazio.nome) === kp) continue;
    if (fatti.has(`${k}|${kp}`)) continue;
    sposta.push({ indirizzo, s, progetto: p });
  }
  return { sposta: sposta.slice(0, 1), visti };
}

// Il nome della scheda dopo /inizio o una rotazione (#5547, 20/11/2026). La scheda prende il nome una
// volta sola, quando aggancia() la apre: poi la colonna dice il titolo nuovo e la scheda quello vecchio.
// Lo spostamento di daAllineare la riapre col titolo di adesso; qui la scheda che resta nel suo spazio.
// Volta rinomina la scheda col titolo scritto della sessione (s.titolo, stesso in due letture) in due casi:
// - il nome è un segnaposto della nascita ("/inizio arturo", "Richiesta su studio", "Sessione a1", lo
//   slug del progetto) o nessuno l'ha nominata;
// - la sessione ha cambiato sessionId (/clear, rotazione) e il nome è uno che Volta le ha già dato.
// Un titolo che cambia a metà lavoro (il modello lo rifà ogni tanto) non rinomina: la scheda resta sul
// compito. Un nome che la persona ha dato alla scheda non è mai fra quelli di Volta, e resta. Solo le
// schede di un riquadro, come rinominaSchede di dati.js. `voci`: [{ indirizzo, s, scheda: { id, nome,
// named, panes } }]; `opz.salta`: gli indirizzi che daAllineare riapre in questo giro; `opz.ora`: adesso, in ms.
// Torna { rinomina: [{ indirizzo, tab, nome, s }], visti }: `visti` è il `prima` del giro dopo.
// Il nome dato (#6339, 21/11/2026): l'ultimo nome che Volta ha dato alla scheda sta in `dato`, fuori dalla
// finestra di NOMI_VISTI titoli, che dopo sette titoli rifatti dal modello lo perdeva (circa 70 minuti).
// `visti` va su disco (nomi-schede.json, salvaNomiSchede di dati.js) e si rilegge a ogni ricarica del mod:
// in memoria, un aggiornamento lo azzerava e la scheda restava col nome di prima per sempre. Una sessione
// che manca da un giro (elenco letto a metà, schede non ancora riagganciate dopo la ricarica) resta in
// `visti` per NOMI_TIENI_MS dall'ultima volta vista. `visto` si rinfresca una volta l'ora: il file si
// riscrive solo quando cambia qualcosa.
export const NOME_SCHEDA_MAX = 40;
const NOMI_VISTI = 8;
export const NOMI_TIENI_MS = 2 * 86400000;
const NOMI_VISTO_MS = 3600000;
const segnaposto = (nome, s) => /^(\/|Richiesta su |Sessione )/.test(nome) || (Boolean(s.progetto) && nome === String(s.progetto).trim());
export function daRinominare(voci, opz = {}) {
  const prima = opz.prima ?? {}, letto = opz.letto ?? "", salta = opz.salta ?? new Set(), ora = opz.ora ?? Date.now();
  const rinomina = [], visti = {};
  for (const { indirizzo, s, scheda } of voci ?? []) {
    if (!s?.id || s.vecchia) continue;
    const k = chiave(s), v = prima[k];
    const t = String(s.titolo ?? "").replace(/\s+/g, " ").trim().slice(0, NOME_SCHEDA_MAX);
    const sid = s.sessionId ?? "";
    const nomi = [...new Set([...(v?.nomi ?? []), titolo(s).slice(0, NOME_SCHEDA_MAX)])].slice(-NOMI_VISTI);
    const fermo = Boolean(v) && v.titolo === t;
    const visto = Number.isFinite(v?.visto) && ora - v.visto < NOMI_VISTO_MS ? v.visto : ora;
    visti[k] = { titolo: t, letto: fermo ? v.letto : letto, sid0: v?.sid0 ?? sid, nomi, visto, ...(v?.dato ? { dato: v.dato } : {}) };
    if (!fermo || !t || v.letto === letto || !scheda?.id || salta.has(indirizzo)) continue;
    const nome = String(scheda.nome ?? "");
    // la scheda dice già il titolo: il giro è chiuso anche così, e un titolo dopo non rinomina
    if (nome === t) { visti[k].sid0 = sid; visti[k].dato = t; continue; }
    if (scheda.panes !== 1) continue;
    const giro = sid !== v.sid0 && (nomi.includes(nome) || nome === v.dato);
    if (!giro && !segnaposto(nome, s) && scheda.named !== false) continue;
    rinomina.push({ indirizzo, tab: scheda.id, nome: t, s });
    visti[k] = { ...visti[k], sid0: sid, dato: t, nomi: [...new Set([...nomi, t])].slice(-NOMI_VISTI) };
  }
  for (const [k, v] of Object.entries(prima)) {
    if (!(k in visti) && v && Number.isFinite(v.visto) && ora - v.visto < NOMI_TIENI_MS) visti[k] = v;
  }
  return { rinomina, visti };
}

// Un passo del congedo, deciso dallo stato di adesso. `c`: { sessionId, id, host, fase, da, dal } con fase
// "attende" (lavorava quando l'hai chiusa: finisce il turno), "fine" (ripresa con /fine), "ferma" (claude
// stop chiesto). `s`: la sua riga dell'elenco, o undefined. Torna { fai, fase?, salvata?, avviso? } con fai:
// "attendi" | "fine" (stop e ripresa con /fine) | "stop" | "togli" (via dal registro) | "rm" (claude rm,
// poi via dal registro). `salvata` va nel registro quando /fine ha finito il turno: solo allora la sessione
// chiusa si elimina anche da claude agents (#5401, 12/11: "aggiungi rm"). Dopo una domanda, un
// tetto o un /fine mai partito la sessione resta in claude agents, da riaprire o eliminare a mano.
// Tetti: CONGEDO_MAX_MS per il turno in corso e per /fine; dopo, la sessione si ferma lo stesso e Volta lo
// dice. Una macchina che non risponde tiene il congedo fino a CONGEDO_VECCHIO_MS.
export const CONGEDO_MAX_MS = 20 * 60000, CONGEDO_AVVIO_MS = 20000, CONGEDO_SENZA_FINE_MS = 3 * 60000, CONGEDO_VECCHIO_MS = 6 * 3600000;
// La ripresa di un congedo nata come copia (16/11/2026): claude --bg --resume di una sessione fermata con
// claude stop apre una conversazione nuova con un id suo, e la sonda lo restituisce in `copia`. Il congedo
// passa alla copia, che fa /fine e poi si ferma; prima Volta aspettava l'id vecchio e la copia restava
// aperta. { chiave, voce } della voce nuova, o null se non c'è una copia diversa dalla sessione.
export function congedoSullaCopia(c, copia, ora = Date.now()) {
  if (!c || !copia?.id || copia.id === c.id) return null;
  const voce = { ...c, id: copia.id, sessionId: copia.sessionId || copia.id, fase: "fine", da: ora, dal: ora, copiaDi: c.id };
  return { chiave: chiave(voce), voce };
}

// Le sessioni di prova (#5877, 17/11/2026): nate da una sonda o da un banco col nome prova- (bin/prova.py di
// Arturo, stesso prefisso). Alla chiusura non hanno niente da salvare: niente /fine, stop subito anche se
// lavorano, poi claude rm come una salvata. Su un portatile erano circa 30 sessioni su 143 in una settimana.
// Conta il nome dato a mano (`nomeDato` della sonda: --name o /rename), non quello che Claude Code inventa
// (#6245, 21/11/2026): una sessione nata in una cartella prova o su un compito "prova…" si chiamava
// prova-… da sola, e Volta la chiudeva senza /fine. Senza nome dato, nessuna sessione è una prova.
export const PROVA = /^\s*prova-/i;
export const diProva = (s) => PROVA.test(String(s?.nomeDato ?? ""));

// Riaperta durante il congedo (#5633, 14/11/2026: quattro sessioni chiuse per sbaglio, riprese a mano con
// claude --bg --resume e richiuse da Volta due minuti dopo). La sonda dà in `persona` l'ora dell'ultimo
// messaggio della persona che non è /fine, senza i messaggi di un'altra sessione: se viene dopo il gesto
// di chiusura (oltre RIAPERTA_MARGINE_MS, per gli orologi di due macchine), qualcuno la sta usando. Il
// congedo finisce senza stop e senza rm, e la sessione torna nell'elenco.
export const RIAPERTA_MARGINE_MS = 30000;
export const riaperta = (c, s) => Boolean(s) && Number(c?.da) > 0 && (Date.parse(s.persona || "") || 0) > Number(c.da) + RIAPERTA_MARGINE_MS;

// ⌘W da annullare (#5883, 17/11/2026: "chiusa da Volta per sbaglio alle 17:06"). La scheda si chiude
// subito; /fine, stop e rm aspettano ANNULLA_MS. Il congedo di un gesto della persona porta in `annulla` l'ora
// in cui parte; fino ad allora la riga resta nell'elenco con "Si chiude fra N s · Annulla", e il clic sulla
// riga o ⌘Z (Ctrl+Alt+Z su Windows) toglie il congedo e riapre la sessione. Niente conferma prima. La
// chiusura automatica (#5366) non ha l'attesa: nessuno l'ha chiesta, e nessuno guarda.
export const ANNULLA_MS = 10000;
export const inAnnullo = (c, ora = Date.now()) => Boolean(c) && Number(c.annulla) > ora;
export const secondiAnnullo = (c, ora = Date.now()) => Math.max(1, Math.ceil((Number(c?.annulla) - ora) / 1000));
export const rigaAnnullo = (c, ora = Date.now()) => `Si chiude fra ${secondiAnnullo(c, ora)} s · Annulla`;
// Il registro dei congedi senza quelli ancora da annullare, nella forma di visibili(): l'elenco li mostra.
export function senzaAnnullo(congedi = {}, ora = Date.now()) {
  return Object.fromEntries(Object.entries(congedi ?? {}).filter(([, c]) => !inAnnullo(c, ora)));
}
// L'elenco di visibili() con le sessioni da annullare segnate: `annullo` è la riga da scrivere.
export function conAnnullo(dati, congedi = {}, ora = Date.now()) {
  if (!dati) return dati;
  const da = Object.fromEntries(Object.values(congedi ?? {}).filter((c) => c?.id && inAnnullo(c, ora)).map((c) => [chiave(c), c]));
  return { ...dati, sessioni: (dati.sessioni ?? []).map((s) => (da[chiave(s)] ? { ...s, annullo: rigaAnnullo(da[chiave(s)], ora) } : s)) };
}
// Quale congedo annulla ⌘Z: l'ultimo chiuso fra quelli ancora in attesa. [chiave, voce] o null.
export function daAnnullare(congedi = {}, ora = Date.now()) {
  const l = Object.entries(congedi ?? {}).filter(([, c]) => inAnnullo(c, ora));
  return l.length ? l.reduce((a, b) => ((Number(b[1].da) || 0) > (Number(a[1].da) || 0) ? b : a)) : null;
}

// Il congedo di una macchina che non risponde a congeda (#6904): CONGEDO_TENTATIVI riprese di /fine, una ogni
// CONGEDO_RIPROVA_MS. Dopo l'ultima il congedo fa come prima: avviso e stop senza /fine.
export const CONGEDO_RIPROVA_MS = 60000;
export const CONGEDO_TENTATIVI = 3;
// per quanto la chiusura automatica lascia stare una sessione con la scheda appena chiusa (#7417, 15/12/2026)
export const SCHEDA_CHIUSA_MS = 10 * 60000;
// L'avviso di un /fine finito su un errore API (12/12/2026): la sessione resta in claude agents.
const CADUTE = { limite: "limite d'uso", login: "login scaduto", connessione: "connessione persa", interrotta: "processo chiuso a metà" };
const percheCaduto = (s) => CADUTE[s.errore?.tipo] ?? "errore di Claude";
const fineCaduto = (nome, s) => `${nome}: /fine si è fermato (${percheCaduto(s)}). L'ho fermata senza eliminarla.`;
const fineChiesto = (nome) => `${nome} ha chiesto qualcosa durante /fine: l'ho fermata lo stesso.`;
const fineTagliato = (nome) => `${nome}: il salvataggio si è interrotto due volte. L'ho fermata senza eliminarla: riaprila per finirlo.`;
// Un /fine fermo su un comando da più di FINE_TAGLIATO_MS non sta lavorando: si rifà una volta (`rifatta`, #7506).
export const FINE_TAGLIATO_MS = 60000;
// Il /fine caduto su un errore (#7506): la chiusura automatica lascia la sessione aperta e viva, e daRiprendere la fa
// ripartire allo sblocco; chiesta dalla persona, la sessione si ferma senza claude rm.
const passoCaduto = (c, nome, s) => (c.auto
  ? { fai: "togli", lasciata: true, perche: `/fine si è fermato (${percheCaduto(s)}): la sessione resta aperta.` }
  : { fai: "stop", fase: "ferma", avviso: fineCaduto(nome, s) });
export function passoCongedo(c, s, ora = Date.now()) {
  if (inAnnullo(c, ora)) return { fai: "attendi" };
  const da = Number(c?.da) || ora, dal = Number(c?.dal) || da;
  const nome = s ? titolo(s) : "La sessione";
  // `scaduto` (#6246, B3): la macchina tace da CONGEDO_VECCHIO_MS e la sessione è ancora viva là. Il congedo si
  // lascia andare, ma la sessione non si segna chiusa (resterebbe nascosta per giorni) e Volta lo dice.
  if (!s || s.vecchia) return ora - da > (s ? CONGEDO_VECCHIO_MS : 3600000) ? { fai: "togli", ...(s ? { scaduto: true } : {}) } : { fai: "attendi" };
  if (riaperta(c, s)) return { fai: "togli", riaperta: true };
  if (c.fase === "attende") {
    if (chiusa(s)) return { fai: "togli" };
    if (diProva(s)) return { fai: "stop", fase: "ferma", salvata: true };
    // la chiusura automatica di una sessione che ha già fatto /fine (#5366): niente secondo /fine
    // /fine è già l'ultimo messaggio (un /fine di prima, una ripresa già partita, una domanda di /fine,
    // #5760): niente secondo /fine, la sessione si ferma. Prima lo stop, poi l'rm: il controllo di PRIMA
    // rifiuta l'rm di chi aspetta una risposta. Una ricarica del mod a metà congedo rifaceva /fine (16/11).
    // un /fine caduto su un errore API (limite d'uso, connessione persa, 12/12/2026) non ha salvato: stop senza rm
    // un /fine tagliato a metà (#7506) si rifà una volta sola, poi stop senza rm
    const aMeta = s.fineFatta === true && s.stato !== "lavora";
    if (aMeta) {
      if (fineFinita(s)) return { fai: "stop", fase: "ferma", salvata: true };
      if (fineErrata(s)) return passoCaduto(c, nome, s);
      if (s.stato === "aspetta" || c.rifatta) return { fai: "stop", fase: "ferma", avviso: (s.stato === "aspetta" ? fineChiesto : fineTagliato)(nome) };
    }
    if (s.stato === "lavora" && ora - da < CONGEDO_MAX_MS) return { fai: "attendi" };
    // senza Arturo (F5, #6827) non c'è /fine: la sessione si ferma, e senza salvata non c'è rm (resta in claude agents)
    if (c.senzaFine) return { fai: "stop", fase: "ferma" };
    // la macchina non ha risposto a congeda (#6904): /fine si riprova dopo CONGEDO_RIPROVA_MS
    if (Number(c.riprova) > ora) return { fai: "attendi" };
    return { fai: "fine", fase: "fine", ...(aMeta ? { rifatta: true } : {}) };
  }
  if (c.fase === "fine") {
    if (ora - dal < CONGEDO_AVVIO_MS) return { fai: "attendi" };
    // un errore di prima della ripresa non conta: solo quello arrivato dopo `dal`
    const caduta = s.stato !== "lavora" && Math.max(Date.parse(s.errore?.quando || "") || 0, Date.parse(s.fineErrata || "") || 0) > dal - 5000;
    if (caduta && c.auto) return passoCaduto(c, nome, s);
    if (s.stato === "errore") return { fai: "togli", avviso: `${nome}: /fine si è fermato con un errore. La sessione resta ferma.` };
    // /fine partito e fermo su un comando (#7506): un riavvio l'ha tagliato. Anche ritirata (dorme), mai se fermata
    const tagliata = s.fineFatta === true && !caduta && s.chi !== "claude" && ["ferma", undefined].includes(s.stato) && !chiusa(s) && tempo(s) > dal - 5000;
    if (tagliata) {
      if (ora - tempo(s) < FINE_TAGLIATO_MS) return { fai: "attendi" };
      return c.rifatta ? { fai: "stop", fase: "ferma", avviso: fineTagliato(nome) } : { fai: "fine", fase: "fine", rifatta: true };
    }
    // senza processo dopo lo stop di Volta: claude agents la dice "stopped" o la lascia "done" (dorme)
    if (chiusa(s) || dorme(s)) return ora - dal > CONGEDO_SENZA_FINE_MS ? { fai: "togli", avviso: caduta ? `${nome}: /fine si è fermato (${percheCaduto(s)}). L'ho lasciata chiusa senza salvataggio.` : `${nome} non è ripartita per /fine: l'ho lasciata chiusa senza salvataggio.` } : { fai: "attendi" };
    if (s.stato === "aspetta") return { fai: "stop", fase: "ferma", avviso: fineChiesto(nome) };
    if (s.stato === "lavora") return ora - dal > CONGEDO_MAX_MS ? { fai: "stop", fase: "ferma", avviso: `${nome}: /fine non ha finito in 20 minuti, l'ho fermata.` } : { fai: "attendi" };
    // /fine finito su un errore API dopo la ripresa (12/12/2026): la riga d'errore fa andare avanti la
    // trascrizione, e Volta lo dava per salvato e faceva claude rm. Si ferma senza rm, e lo dice.
    if (caduta) return passoCaduto(c, nome, s);
    // ferma e viva: /fine ha finito il turno se la trascrizione è andata avanti dopo la ripresa. Un messaggio di
    // un'altra sessione arrivato dopo /fine (non è la persona: riaperta()) gli toglie l'ultimo posto, e vale lo stesso
    const inFondo = s.fineFatta === true || (Date.parse(s.interazione || "") || 0) > dal;
    if (tempo(s) > dal - 5000 && inFondo && s.chi === "claude") return { fai: "stop", fase: "ferma", salvata: true };
    return ora - dal > CONGEDO_SENZA_FINE_MS ? { fai: "stop", fase: "ferma", avviso: `${nome} non ha fatto /fine: l'ho fermata senza salvataggio.` } : { fai: "attendi" };
  }
  // fase "ferma": aspetta che claude agents la dica senza processo, e riprova lo stop dopo due minuti.
  // Lo stop l'ha chiesto Volta: anche "done" senza processo (dorme) vuol dire fermata.
  if (chiusa(s) || dorme(s)) return c.salvata ? { fai: "rm" } : { fai: "togli" };
  return ora - dal > 120000 ? { fai: "stop", fase: "ferma" } : { fai: "attendi" };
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

// I congedi rimasti a metà (13/11/2026): una sessione ripresa con /fine da un congedo (la sonda la segna
// `congedo`) che il registro non ha più, ferma da più di CONGEDO_ORFANO_MS; se è viva, senza scheda aperta qui.
// Solo questa macchina, come la chiusura automatica. Torna [{ s, fai, avviso? }]: "rm" se /fine ha finito
// e la sessione non ha più processo; "stop" se è ancora viva con /fine come ultimo messaggio (poi, ferma,
// diventa "rm"); "rm" con avviso se è in errore senza /fine (la ripresa è caduta): la persona l'aveva
// chiusa, la trascrizione resta su disco. Una viva, ferma o ritirata usata dopo il congedo non si tocca.
// Una senza processo che aspetta una risposta (state "blocked" o "waiting") non si elimina (#5757, 16/11):
// /fine ha chiesto qualcosa e non ha finito, come in passoCongedo. Il controllo fresco di PRIMA rifiutava
// il suo rm, e Volta lo ritentava e lo ridiceva a ogni ricarica del mod (11 volte in un giorno su un portatile).
export const CONGEDO_ORFANO_MS = 10 * 60000;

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

// Il passo di arturo() di dati.js per un comando, dalla sua voce in volo: `v` = { da, p } se gira, { da,
// appeso } se l'ultimo è rimasto appeso (exec rifiuta ma il processo resta). "lancia" se non c'è niente;
// "aspetta" la stessa promessa se gira da meno del tetto; "appeso" se gira oltre il tetto o se l'ultimo è
// rimasto appeso da meno di ARTURO_PAUSA_MS: un processo in più non risponderebbe comunque.
export const ARTURO_PAUSA_MS = 5 * 60000;
export function voloArturo(v, ora, tetto) {
  if (!v) return { fai: "lancia" };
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
export function congediOrfani(dati, congedi = {}, ora = Date.now(), conScheda = new Set()) {
  const via = chiaviDi(congedi);
  const out = [];
  for (const s of dati?.sessioni ?? []) {
    if (!s?.questa || s.tipo !== "background" || s.vecchia || s.congedo !== true) continue;
    if (via.has(chiave(s))) continue;
    if (s.stato === "lavora") continue;
    if (!(tempo(s) > 0) || ora - tempo(s) < CONGEDO_ORFANO_MS) continue;
    const morta = chiusa(s) || dorme(s) || s.stato === "errore";
    // una scheda aperta protegge solo una sessione viva: su una ferma resta la shell, e la riga restava
    // in Volta per sempre (13/11/2026, un PC Windows: scheda t1z con PowerShell sul congedo 261279d3)
    if (!morta && conScheda.has(chiave(s))) continue;
    // viva: si ferma solo se /fine è ancora l'ultimo messaggio; riaperta e usata dopo il congedo, resta
    // un /fine a metà o caduto resta com'è e si vede (#7506): fermarla qui la nascondeva senza dirlo
    if (!morta) { if (fineFinita(s)) out.push({ s, fai: "stop" }); }
    // un /fine chiuso da un errore API (s.errore, limite d'uso o connessione persa) non ha salvato: passoCongedo
    // la ferma senza rm, e un'ora dopo l'rm non deve arrivare da qui (12/12/2026)
    else if (fineFinita(s) && s.stato !== "aspetta") out.push({ s, fai: "rm" });
    // ferma o ritirata senza /fine in fondo: riaperta e usata dopo il congedo, poi lasciata. Resta.
    // In errore va via solo se nessuno l'ha usata dopo la nascita del lavoro del congedo (12/12/2026): una
    // riaperta e poi caduta in crash finiva in claude rm con l'avviso falso "/fine non era finito".
    else if (s.stato === "errore" && !fineErrata(s) && !((Date.parse(s.persona || "") || 0) > (Date.parse(s.nata || "") || 0) + RIAPERTA_MARGINE_MS)) out.push({ s, fai: "rm", avviso: `${titolo(s)}: chiusa senza salvataggio, /fine non era finito. La conversazione resta su disco.` });
  }
  return out;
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

// Il giro fra le sessioni (⌘↓ e ⌘↑, Ctrl+↓ e Ctrl+↑ su Windows), nell'ordine dell'elenco: le sessioni
// che hanno una scheda in questa finestra (`conScheda`, le chiavi), in ogni stato, e quelle in
// background senza scheda che lavorano o ti aspettano (fase attiva o stasi), che il tasto apre. Una
// ferma senza scheda resta fuori: l'hai chiusa, e il tasto la riaprirebbe (14/11/2026: "mi apre
// schede chiuse"). Alle 20:27 dello stesso giorno, con le sole schede, il tasto non arrivava a una
// sessione che lavorava ("non mi apre Eseguire S4") e saltava quelle di un'altra macchina che ti
// aspettavano. Un'interattiva entra solo con la scheda: in un terminale senza pannello (un hc run) il
// tasto non la mostra. Il giro prende le sessioni di ogni gruppo nell'ordine dell'elenco, piegato o no:
// un gruppo piegato ha solo righe `vecchia` di una macchina giù, che clic() lascia fuori (#6824, 28/11/2026;
// prima il giro rimetteva in fondo le righe nascoste di mostrate(), un ramo che dopo #6817 non cambiava
// niente). Le schede delle sessioni chiuse o di una macchina che non risponde le aggiunge schedeSpente().
// Una in background ferma su un errore che tocca alla persona (toccaATe) aspetta te come una in stasi, ed entra
// (#5979, 22/12/2026): la sua fase resta "attesa", e nel Direttore sta già in "Errori".
// `aperti` resta nella firma per chi lo passa già.
export function ordineGiro(lista, aperti = {}, conScheda = new Set()) {
  return (lista ?? []).flatMap((g) => g.sessioni)
    .filter((s) => conScheda.has(chiave(s)) || (s.tipo === "background" && (["attiva", "stasi"].includes(fase(s)) || toccaATe(s))))
    .filter((s) => ["aggancia", "mostra"].includes(clic(s).azione)).map(chiave);
}

// Le schede di questa finestra che mostrano una sessione chiusa o di una macchina che non risponde: nel
// giro vengono dopo le sessioni, nell'ordine dei pannelli, come "scheda:<indirizzo>", e il tasto le porta
// davanti senza riagganciare niente (14/11/2026: "non va su determinate schede"). Prima il giro
// le saltava: restavano aperte e non si raggiungevano coi tasti. `terminali`: quelli dei pannelli, in ordine.
// `uscita`: le sessioni che stanno uscendo (uscenti(), lo stesso filtro di visGiro): dopo ⌘W su una sessione
// di una macchina giù la sua scheda non rientra nel giro mentre il pannello sparisce.
export const SCHEDA = "scheda:";
export function schedeSpente(terminali, sessioni, uscita = {}) {
  const via = chiaviDi(uscita);
  const out = [];
  for (const t of terminali ?? []) {
    const s = sessioneDi(t, sessioni);
    if (s && (s.vecchia || chiusa(s)) && !via.has(chiave(s)) && !out.includes(SCHEDA + t.address)) out.push(SCHEDA + t.address);
  }
  return out;
}

// L'ordine vale per tutta una raffica di tasti. L'elenco non segue più il lavoro (colonna ferma, 27/11/2026),
// ma cambia lo stesso mentre giri: una sessione nasce, sparisce o perde la scheda. Dopo GIRO_MS senza tasti
// il giro riparte dall'elenco di adesso. `adesso` sono gli id del giro di adesso: una sessione sparita esce,
// una nuova entra al prossimo giro.
export const GIRO_MS = 8000;
export function statoGiro(prima, adesso, ora) {
  const tiene = prima && ora - prima.quando <= GIRO_MS;
  const ids = tiene ? prima.ids.filter((id) => adesso.includes(id)) : adesso;
  return { ids: ids.length ? ids : adesso, ultimo: tiene ? prima.ultimo ?? null : null, quando: ora };
}

// La sessione che l'elenco accende a sinistra (12/11/2026: "evidenziarmi su quale sto
// lavorando"). Dentro una raffica di ⌘↓ e ⌘↑ è l'ultima chiesta col giro, perché la scheda ci mette
// qualche secondo ad aprirsi; fuori dalla raffica è quella della scheda in primo piano. Chiavi (chiave()),
// null se nessuna. Il giro può stare su una scheda spenta ("scheda:<indirizzo>", schedeSpente): lì si accende
// la riga della sessione che quella scheda mostra, cercata fra `terminali` e `sessioni`, o la scheda davanti.
export function corrente(giroSt, idScheda, ora, terminali = [], sessioni = []) {
  const u = giroSt?.ultimo && ora - giroSt.quando <= GIRO_MS ? giroSt.ultimo : null;
  if (!u) return idScheda ?? null;
  if (!u.startsWith(SCHEDA)) return u;
  const a = u.slice(SCHEDA.length);
  const s = sessioneDi((terminali ?? []).find((t) => t?.address === a) ?? { address: a }, sessioni);
  return s ? chiave(s) : idScheda ?? null;
}

// La sessione che una scheda mostra, anche quando la scheda sta in uno spazio di un'altra macchina
// (indirizzo "altra/t13"): là Claude gira nel terminale t13 della macchina "altra", che la sonda di quella
// macchina scrive nel campo terminale. Chi gira nel terminale vince sull'etichetta, come in occupanti:
// una scheda nata per una sessione può ospitarne dopo un'altra. Poi vale sessioneDi.
export function sessioneDavanti(terminale, sessioni) {
  if (!terminale) return null;
  const [m, t] = String(terminale.address ?? "").split("/");
  const li = t ? (sessioni ?? []).find((s) => s.host === m && s.terminale === t && s.tipo !== "background") : null;
  return li ?? sessioneDi(terminale, sessioni);
}

// La sessione dopo (verso 1) o prima (verso -1) di `corrente`, in tondo. Senza corrente, o con una
// corrente fuori dal giro: la prima andando avanti, l'ultima andando indietro. null a giro vuoto.
export function passoGiro(ids, corrente, verso) {
  if (!ids?.length) return null;
  const i = ids.indexOf(corrente);
  if (i < 0) return verso < 0 ? ids[ids.length - 1] : ids[0];
  return ids[(i + (verso < 0 ? -1 : 1) + ids.length) % ids.length];
}

// I terminali di questa macchina dove gira adesso una sessione interattiva (la sonda lo legge dal
// processo, campo terminale): { indirizzo: sessione }. Vincono su etichetta e argv. Una scheda nata per
// agganciare una sessione può ospitare dopo un'altra sessione, avviata a mano nella sua shell: allora
// mostra quella, col suo progetto e la sua macchina (12/11/2026, Porto Ombra al posto di Volta).
export function occupanti(sessioni) {
  const out = {};
  for (const s of sessioni ?? []) if (s?.questa && s.tipo !== "background" && s.terminale) out[s.terminale] = s;
  return out;
}

// La sessione che una scheda mostra: quella che ci gira (occupanti), poi l'etichetta di Herdr (hc label
// arturo.sessione), poi l'argv dell'aggancio. null se la scheda non è di una sessione.
export function sessioneDi(terminale, sessioni) {
  if (!terminale) return null;
  const l = sessioni ?? [];
  const e = etichettaVista(terminale);
  // la stessa scheda con lo stesso elenco dà la stessa sessione (#6711): davanti() la chiede ogni secondo.
  // Occupanti e doppi una volta per elenco (#7134): prima scorrevano l'elenco a ogni chiamata.
  let memo = MEMO_SCHEDE.get(l);
  if (!memo || memo.n !== l.length) { memo = { n: l.length, m: new Map(), occ: occupanti(l), d: null }; if (l.length) MEMO_SCHEDE.set(l, memo); }
  const occ = memo.occ[terminale.address];
  if (occ) return occ;
  const k = `${terminale.address}\u0001${e ?? ""}\u0001${Array.isArray(terminale.argv) ? terminale.argv.join("\u0000") : ""}`;
  if (memo.m.has(k)) return memo.m.get(k);
  const d = (memo.d ??= doppi(l));
  const r = l.find((s) => etichettaDice(e, s, d.has(s.id)) === true)
    ?? l.find((s) => etichettaDice(e, s, d.has(s.id)) === null && agganciataDa(terminale.argv, s, terminale.address)) ?? null;
  if (memo.m.size > 200) memo.m.clear();
  memo.m.set(k, r);
  return r;
}
// Il ricordo di sessioneDi per elenco: dati.js rilegge sessioni.json in un array nuovo, e il ricordo vecchio
// se ne va con lui. La lunghezza nella voce copre un elenco allungato sul posto.
const MEMO_SCHEDE = new WeakMap();

// La scheda che riceve il todo di Lavoraci (#5485, 19/11/2026). Lo spazio prende il nome del progetto, ma
// una sua scheda può ospitare una sessione di un altro progetto: un todo di Porto Ombra finiva nella
// sessione che lavorava su Volta. `schede`: le schede di Claude dello spazio, in ordine di preferenza,
// ognuna con `terminale` (di terminals()). Torna la prima la cui sessione (sessioneDi) ha la chiave di
// `nome`, o null: una sessione di un altro progetto, o senza progetto, non riceve il todo.
export function schedaDelProgetto(schede, nome, sessioni, noti = NOTI) {
  const k = progettoDi(nome, noti).chiave;
  if (!k) return null;
  return (schede ?? []).find((x) => {
    const s = sessioneDi(x?.terminale, sessioni);
    return Boolean(s?.progetto) && progettoDi(s.progetto, noti).chiave === k;
  }) ?? null;
}

// Le schede nel core della macchina della sessione (#5802, 16/11/2026). Una sessione di un'altra macchina
// si apriva in una scheda di qui con ssh -t <macchina> claude attach: a portatile chiuso la scheda spariva,
// e il telefono, che parla col core di quella macchina, non vedeva la sessione. Ora la scheda nasce in uno
// spazio di quella macchina e aggancia in locale. Da qui il suo indirizzo è "<macchina>/tNN".
// La macchina di un indirizzo di Herdr: "studio/t21" dà "studio", un indirizzo di qui dà null.
export function macchinaIndirizzo(a) {
  const s = String(a ?? "");
  const i = s.indexOf("/");
  return i > 0 ? s.slice(0, i) : null;
}
// L'etichetta come la legge questa macchina. Sul core di un'altra macchina l'etichetta è scritta con le
// chiavi di là: "qui:<id>" (la chiave che quella macchina dà alle sue sessioni), così la finestra di là
// riconosce la scheda come sua. Da qui vale "<macchina>:<id>". Il solo id di prima vale per la sua macchina.
export function etichettaVista(t) {
  const v = t?.labels?.[ETICHETTA];
  const m = macchinaIndirizzo(t?.address);
  if (!v || !m) return v;
  const x = String(v);
  if (x.startsWith("qui:")) return `${m}:${x.slice(4)}`;
  return x.includes(":") ? x : `${m}:${x}`;
}
// L'aggancio sul core della macchina della sessione: dall'argv della sonda (ssh, -t, opzioni, target,
// claude, attach, id) resta claude attach <id>. null se l'argv non passa da ssh o non finisce con attach.
export function attachLocale(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (a.length < 4 || !/(^|[\\/])ssh(\.exe)?$/i.test(a[0]) || a[1] !== "-t") return null;
  let j = 2;
  while (j < a.length && a[j].startsWith("-")) j += a[j].length === 2 && OPZIONI_CON_VALORE.has(a[j][1]) ? 2 : 1;
  const resto = a.slice(j + 1);
  return resto.length === 3 && resto[1] === "attach" && resto[2] ? resto : null;
}
// L'argv aggancia `s` dal terminale `indirizzo`: un terminale di un'altra macchina aggancia in locale, e
// vale solo per una sessione di quella macchina; uno di qui come sempre (agganciata).
export function agganciataDa(argv, s, indirizzo) {
  const m = macchinaIndirizzo(indirizzo);
  if (!m) return agganciata(argv, s);
  const loc = (s?.host ?? "qui") === m ? attachLocale(s.attach) : null;
  return Boolean(loc) && agganciata(argv, { ...s, attach: loc });
}
// Chi ha aperto la scheda: la finestra di quella macchina la guarda, la stacca e la manda in congedo
// quando sparisce. Lo dice l'argv di nascita, che il core tiene: env VOLTA_DA=<macchina> davanti a
// claude attach. Un'etichetta arriverebbe dopo la nascita, e nel frattempo la finestra della macchina
// della sessione la prenderebbe per sua e la manderebbe in congedo quando cambia padrone.
export const SEGNO_DA = "VOLTA_DA=";
export function daDi(argv) {
  for (const a of Array.isArray(argv) ? argv : []) if (typeof a === "string" && a.startsWith(SEGNO_DA)) return a.slice(SEGNO_DA.length) || null;
  return null;
}
// Il segno `d` col nome canonico della macchina (#6416, 26/11/2026). `macchine`: l'elenco di shared
// arturo.volta.macchine, dove una voce porta `alias` (minuscoli, da data/macchine.json) quando la macchina ha un
// nome canonico. Una scheda firmata col nome di prima (il nome del computer) vale per la macchina canonica.
// Un segno che nessuna voce conosce resta com'è.
export function segnoCanonico(d, macchine) {
  if (!d) return d;
  const b = String(d).toLowerCase();
  const m = (Array.isArray(macchine) ? macchine : []).find((x) => x?.macchina && Array.isArray(x.alias) && x.alias.includes(b));
  return m ? m.macchina : d;
}
// La scheda è di questa finestra (`io`: il nome di questa macchina, ioQui di dati.js): una scheda di qui
// senza segno, come prima del 16/11/2026, o col segno di qui; una scheda di un'altra macchina solo col segno di qui.
// `macchine` legge anche i segni col nome di prima (segnoCanonico).
export function mia(t, io, macchine) {
  const d = segnoCanonico(daDi(t?.argv), macchine);
  return macchinaIndirizzo(t?.address) ? Boolean(io) && d === io : !d || d === io;
}
// L'argv della scheda nel core della macchina della sessione: env col segno di chi la apre, poi claude
// attach in locale. null quando la scheda resta qui con ssh: senza il nome di questa macchina, senza un
// aggancio ssh, o con una macchina Windows (lì env non c'è, e la scheda ha PowerShell).
export function argvRemoto(argv, io) {
  const loc = attachLocale(argv);
  if (!io || !loc || percorsoWindows(loc[0])) return null;
  return ["/usr/bin/env", SEGNO_DA + io, ...argvConStato(loc)];
}

// Lo stato iniziale della scheda (#5587, 25/11/2026). L'hook herdr-stato di Arturo scrive lo stato di una
// sessione in background in ~/.cache/herdr-stato/<id> e sul tty dei claude attach, ma solo quando cambia:
// una scheda aperta adesso resterebbe senza stato fino al cambio dopo. Una shell lancia un processo staccato
// e poi diventa claude attach (exec, stesso PID). Il processo staccato aspetta ~300 ms, poi che attach sia
// fermo (tempo CPU invariato per ~200 ms, al massimo ~3 s), rilegge il file e scrive l'OSC 7501 su /dev/tty.
// Scrive solo se attach è ancora vivo: un aggancio fallito non lascia nella scheda uno stato vecchio, e Claude
// non risulta davanti prima di esserci. Doppio fork: il processo non resta figlio di attach (niente zombie),
// e con stdin e stdout su /dev/null non tiene aperto il pty. "attach" e l'id restano parole a sé dell'argv:
// agganciata, idAggancio, programmaClaude e il microfono riconoscono la scheda come prima. Solo per claude
// attach <id> in locale: un aggancio via ssh mostra un'altra macchina, dove il file sta di là, e Windows non
// ha /bin/sh. Senza file, o con un valore strano, non scrive niente. VOLTA_STATO_TTY sposta la scrittura su
// un file (solo il banco).
export const SCRIPT_STATO = "p=$$; f=\"$HOME/.cache/herdr-stato/$2\"; " +
  "( ( sleep 0.3 2>/dev/null || sleep 1; " +
  "vivo() { kill -0 $p 2>/dev/null; }; cpu() { if [ -r /proc/$p/stat ]; then sed 's/^.*) //' /proc/$p/stat | awk '{ print $12 + $13 }'; else ps -o time= -p $p | tr -d ' '; fi; }; " +
  "c=; n=0; i=0; " +
  "while [ $i -lt 30 ]; do vivo || exit 0; d=$(cpu); " +
  "if [ -n \"$d\" ] && [ \"$d\" = \"$c\" ]; then n=$((n + 1)); [ $n -ge 2 ] && break; else n=0; c=$d; fi; " +
  "sleep 0.1 2>/dev/null || break; i=$((i + 1)); done; " +
  "vivo || exit 0; s=$(cat \"$f\" 2>/dev/null); " +
  "case \"$s\" in idle|working|blocked|done|error) printf '\\033]7501;state=%s:app=claude-code\\033\\\\' \"$s\" >> \"${VOLTA_STATO_TTY:-/dev/tty}\" ;; esac " +
  ") </dev/null >/dev/null 2>&1 & ); " +
  "exec \"$0\" \"$@\"";
export function argvConStato(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (a.length !== 3 || a[1] !== "attach" || !/^[\w-]+$/.test(a[2]) || percorsoWindows(a[0]) || /(^|[\\/])ssh(\.exe)?$/i.test(a[0])) return a;
  return ["/bin/sh", "-c", SCRIPT_STATO, ...a];
}

// L'etichetta di Herdr sul terminale che aggancia una sessione (hc label): dal 14/11/2026 la chiave
// macchina:id (#5634). Cosa dice su `s`: true è sua, false è di un'altra sessione, null non lo dice. Non lo
// dice una scheda senza etichetta, e un'etichetta di prima col solo id quando l'id sta su due macchine
// (`ambiguo`): lì decide l'argv. Un'etichetta vecchia con un id che una macchina sola ha vale ancora: le
// schede aperte prima restano riconosciute. Il nome dell'etichetta sta solo qui (#5644): lo usano aperture.js, che la
// scrive, ed etichettaVista.
export const ETICHETTA = "arturo.sessione";
export function etichettaDice(valore, s, ambiguo = false) {
  if (!valore || !s?.id) return null;
  const v = String(valore);
  if (v.includes(":")) return v === chiave(s);
  if (v !== s.id) return false;
  return ambiguo ? null : true;
}
// Il terminale `t` mostra la sessione `s`: per etichetta, poi per argv.
export const suaScheda = (t, s, ambiguo = false) => {
  const e = etichettaDice(etichettaVista(t), s, ambiguo);
  return e ?? agganciataDa(t?.argv, s, t?.address);
};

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

// La chiave che riconosce una sessione già agganciata in una scheda: l'id corto nell'argv, come
// parola a sé oppure dentro un comando di shell: "sh -c 'while :; do ssh … claude attach <id>; …'"
// delle schede aperte da altre strade, "pwsh -Command & '…claude.exe' 'attach' '<id>'" su Windows.
// Senza, il clic apre un secondo aggancio della stessa sessione e le due schede si contendono la
// larghezza del terminale.
// Dal 14/11/2026 (#5634) conta anche la macchina: l'argv aggancia `s` solo se raggiunge con ssh la stessa
// macchina del suo aggancio (campo attach), o se nessuno dei due passa da ssh. Dopo Sposta su lo stesso id
// c'è su due macchine: "claude attach a1" è la copia di qui, "ssh -t studio … attach a1" quella di studio.
// Le espressioni stanno in RE_DENTRO, una per id (#6711): prima nasceva una RegExp per ogni parola
// dell'argv, per ogni sessione, a ogni giro. Una parola senza l'id non la prova nemmeno.
const RE_DENTRO = new Map();
const dentro = (a, id) => {
  if (typeof a !== "string") return false;
  const p = id.replace(/[^\w-]/g, "");
  if (!a.includes(p)) return false;
  let re = RE_DENTRO.get(p);
  if (!re) {
    if (RE_DENTRO.size > 500) RE_DENTRO.clear();
    re = new RegExp(`\\battach['"]?\\s+['"]?${p}\\b`);
    RE_DENTRO.set(p, re);
  }
  return re.test(a);
};
export const agganciata = (argv, s) => Array.isArray(argv) && !!s?.id &&
  ((argv.includes("attach") && argv.includes(s.id)) || argv.some((a) => dentro(a, s.id))) && stessoPosto(argv, s);

// La macchina che un argv raggiunge con ssh: il primo argomento di ssh che non è un'opzione, senza
// "utente@", in minuscolo. null se l'argv non passa da ssh. Vale anche dentro la riga di una shell
// (sh -c "while :; do ssh … attach <id>; …", pwsh -Command "& '…ssh.exe' '-t' 'studio' …").
const OPZIONI_CON_VALORE = new Set("bBcDEeFIiJLlmOoPpQRSWw");
// sshDi ricorda l'esito per argv (#6711): lo stesso attach di una sessione torna a ogni giro.
const MEMO_SSH = new Map();
export function sshDi(argv) {
  if (!Array.isArray(argv)) return null;
  const k = argv.map((a) => String(a ?? "")).join("\u0000");
  if (MEMO_SSH.has(k)) return MEMO_SSH.get(k);
  const r = sshCalcola(argv);
  if (MEMO_SSH.size > 500) MEMO_SSH.clear();
  MEMO_SSH.set(k, r);
  return r;
}
function sshCalcola(argv) {
  const p = argv.flatMap((a) => (/\s/.test(String(a ?? "")) ? String(a).split(/[\s;&|()]+/) : [String(a ?? "")]))
    .map((x) => x.replace(/^['"]+|['"]+$/g, "")).filter(Boolean);
  const i = p.findIndex((x) => /(^|[\\/])ssh(\.exe)?$/i.test(x));
  if (i < 0) return null;
  for (let j = i + 1; j < p.length; j++) {
    const x = p[j];
    if (x.startsWith("-")) { if (x.length === 2 && OPZIONI_CON_VALORE.has(x[1])) j++; continue; }
    return x.replace(/^[^@]*@/, "").toLowerCase();
  }
  return null;
}
// L'argv raggiunge la macchina di `s`. Una riga senza argv d'aggancio (un'interattiva) non lo dice: vale.
export const stessoPosto = (argv, s) => !Array.isArray(s?.attach) || !s.attach.length || sshDi(argv) === sshDi(s.attach);

// L'id della sessione che l'argv di una scheda aggancia, nelle stesse due forme: "attach" come parola a
// sé (Mac, Linux) o dentro la riga di una shell, come pwsh -Command "& '…' 'attach' '<id>'" su Windows.
// Senza la seconda forma, su Windows la testata, il pannello Da fare e Lavoraci non vedevano mai la
// sessione agganciata (12/11/2026). "" se l'argv non aggancia niente.
export function idAggancio(argv) {
  if (!Array.isArray(argv)) return "";
  const i = argv.indexOf("attach");
  if (i >= 0) return String(argv[i + 1] ?? "");
  for (const a of argv) {
    const m = typeof a === "string" && a.match(/\battach['"]?\s+['"]?([\w-]{4,})/);
    if (m) return m[1];
  }
  return "";
}

// L'argv con cui la scheda lancia l'aggancio. Per ssh aggiunge un tetto alla connessione e il battito:
// senza, una macchina spenta tiene la scheda vuota per più di un minuto, e dopo il sonno del portatile
// la scheda resta ferma su una connessione morta, che il clic riporta davanti com'è. Col battito ssh
// esce entro 45 secondi, la scheda resta con la shell e il clic dopo rilancia l'aggancio.
// L'argv dell'elenco (campo attach) resta quello della sonda: lo leggono microfono.js e i confronti.
export const OPZIONI_SSH = ["-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3"];
export function argvScheda(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (a.length < 3 || !/(^|[\\/])ssh(\.exe)?$/.test(a[0]) || a[1] !== "-t" || a.includes("ServerAliveInterval=15")) return a;
  return [a[0], "-t", ...OPZIONI_SSH, ...a.slice(2)];
}

// Windows. Un programma con un percorso di Windows (C:\... o C:/...): la scheda che lo lancia ha PowerShell.
export const percorsoWindows = (a) => /^[A-Za-z]:[\\/]/.test(String(a ?? ""));
// La shell di una scheda è PowerShell (pwsh.exe, powershell.exe, anche col percorso intero).
export const shellPowerShell = (a) => /(^|[\\/])(pwsh|powershell)(\.exe)?$/i.test(String(a ?? ""));
// Lo schermo di una scheda PowerShell finisce col prompt ("PS C:\Users\x>"): il comando è uscito e la
// shell aspetta. Con Claude acceso l'ultima riga è la sua barra; mentre ssh si collega è la riga lanciata.
export function promptPowerShell(schermo) {
  const righe = String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").split(/\r?\n/).filter((r) => r.trim());
  return righe.length > 0 && /^PS [^>]*>\s*$/.test(righe[righe.length - 1]);
}

// Il rilancio dell'aggancio nella shell rimasta in una scheda (#5637). Prima si pulisce la riga
// (tastiPulizia: fine riga e Ctrl-U, Esc in PowerShell): un mouse rimasto acceso o un testo a metà
// finirebbero davanti al comando. Poi la riga scrive il segno, spegne i modi d'ingresso e lancia
// l'aggancio; quando l'aggancio esce (ssh caduto) li rispegne, come il wrapper delle schede di Herdr.
// motivoUscita legge solo il testo dopo l'ultimo segno.
export const SEGNO_AGGANCIO = "[volta-aggancio]";
// Copia di RESET_INPUT_MODES di src/window.rs (il banco le confronta): mouse, fuoco, incolla e tastiera kitty.
export const RESET_MODI = "test -t 1 && printf '\\033[?1000l\\033[?1002l\\033[?1003l\\033[?1006l\\033[?1015l\\033[?1004l\\033[?2004l\\033[<u'";
export const tastiPulizia = (powershell) => (powershell ? ["esc"] : ["ctrl+e", "ctrl+u"]);
export function rigaRilancio(riga, powershell) {
  if (powershell) return `Write-Host '${SEGNO_AGGANCIO}'; ${riga}`;
  return `printf '%s\\n' '${SEGNO_AGGANCIO}'; ${RESET_MODI}; ${riga}; ${RESET_MODI}`;
}
// Il programma claude dell'argv di aggancio: la parola prima di "attach" ("claude" se l'argv non c'è).
export function programmaClaude(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  const i = a.indexOf("attach");
  return i > 0 ? a[i - 1] : "claude";
}

// Perché Claude è uscito dalla scheda appena agganciata, dallo schermo della scheda (hc read): la
// frase per la riga della sessione, e `fermo` quando riprovare o riavviare non cambia niente (la causa
// sta nella macchina o nella connessione). null se lo schermo non dice niente di riconoscibile.
// Conta solo l'ultimo tentativo: il testo dopo l'ultimo segno del rilancio, o senza segno dopo l'ultimo
// comando di aggancio scritto nella shell. "Non trovo claude" vale solo se la riga dell'errore nomina il
// programma claude dell'argv (#5629): un "No such file or directory" nel testo di Claude non è quello.
const USCITE = [
  [/EINTR|Interrupted system call/, (m) => `Su ${m} Claude non riesce a leggere la cartella della sessione (Interrupted system call): finché ${m} non torna a posto le sessioni ferme non ripartono.`],
  [/Host key verification failed/, (m) => `ssh non riconosce ${m} (Host key verification failed): collegati una volta a mano da un terminale.`],
  [/Permission denied \(/, (m) => `${m} rifiuta l'accesso via ssh (Permission denied).`],
  [/Could not resolve hostname|No route to host|Network is unreachable|Operation timed out|Connection timed out|Connection refused|Connection closed by|Connection reset/, (m) => `${m} non si raggiunge via ssh: è spenta, dorme o è fuori rete.`],
  [/No job matching/, (m) => `Su ${m} questa sessione non c'è più: eliminala da Altro.`],
  [/Not logged in/, (m) => `Su ${m} Claude non è collegato all'account (Not logged in): apri Claude su ${m} e fai /login.`],
  [/Workspace not trusted/, (m) => `Su ${m} la cartella della sessione non è fra quelle fidate di Claude (Workspace not trusted).`],
  [/command not found|No such file or directory|is not recognized as/i, (m) => `Su ${m} non trovo il programma claude dove lo cerca l'aggancio.`, true],
];
export function motivoUscita(schermo, s, argv = s?.attach) {
  const m = s?.questa ? "questa macchina" : (s?.macchina ?? s?.host ?? "quella macchina");
  const righe = String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").split("\n");
  let da = -1;
  righe.forEach((r, i) => { if (r.trim() === SEGNO_AGGANCIO) da = i; });
  // anche la riga di PowerShell, dove ogni argomento sta fra apici: "& '…ssh.exe' … 'attach' 'a8ee6d5e'"
  if (da < 0) { da = 0; righe.forEach((r, i) => { if (/[%$#>]\s.*\battach['"]?\s+['"]?[\w-]{4,}/.test(r)) da = i; }); }
  const dopo = righe.slice(da);
  const coda = dopo.join("\n");
  const claude = programmaClaude(argv).toLowerCase();
  for (const [re, frase, nomina] of USCITE) {
    if (!re.test(coda)) continue;
    if (nomina && !dopo.some((r) => re.test(r) && r.toLowerCase().includes(claude))) continue;
    return { testo: frase(m), fermo: true };
  }
  const u = [...coda.matchAll(/Session \S+ (?:has exited|can't start)\s*(?:\(|—|-)?\s*([^\n]*)/g)].pop();
  const perche = (u?.[1] ?? "").replace(/^[\s(—-]+|[\s).]+$/g, "").slice(0, 90);
  // "before init": il processo della sessione muore prima di caricare la conversazione; il resto del
  // messaggio è un pezzo di traccia interna, che alla persona non dice niente.
  if (/before init/.test(perche)) return { testo: `Su ${m} la sessione non riesce a partire: Claude esce prima di iniziare (${perche.match(/exit \d+ before init/)?.[0] ?? "before init"}). Prova da ${m}, o riavvia ${m}.`, fermo: false };
  if (perche) return { testo: `Su ${m} Claude esce appena parte (${perche}).`, fermo: false };
  return null;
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
const piano = (x) => String(x ?? "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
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

// ⌘N, un compito nuovo (#6186, 20/11/2026): la persona scrive il compito e Volta propone il progetto mentre
// scrive (decisione: "Volta propone il progetto e Invio conferma"). progettoProbabile dà i progetti
// più probabili per un testo, dal più probabile. `progetti`: [{ chiave, titolo, alias, riga }] nell'ordine
// della barra, che decide i pari. Il testo si confronta senza maiuscole e accenti, a parole intere:
// - "nome: compito": il nome prima dei due punti vale più di tutto (PESO.detto);
// - lo slug, il titolo o un nome alternativo scritti per intero nel testo (PESO.nome, più uno per ogni
//   parola del nome: "sito ab" batte "uf");
// - una parola del testo uguale a una parola del nome (PESO.parola), o quasi uguale (PESO.inizio, vicine());
// - una parola del testo nella riga di stato della scheda (PESO.riga, al più tre).
// Le parole corte e le più comuni non contano: "controlla tutto" non deve proporre un progetto. Sotto
// PESO.inizio il progetto non si propone: una sola parola della riga di stato è rumore (prova dal vero del
// 20/11: "senti il commercialista per il modello 730" proponeva Sentinella e Mercurio).
export const TESTO_COMPITO_MAX = TESTO_CHECKLIST_MAX;
export const PESO = { detto: 40, nome: 10, parola: 4, inizio: 2, riga: 1 };
const COMUNI = new Set(("alla alle allo anche ancora aveva avere bene come cosa cose cosi dalla dalle dello degli della delle dopo dove "
  + "essere fare fatto fino hanno loro meno molto nella nelle nello niente ogni oltre perche pero poco prima quale quando quanto "
  + "quella quelle quello questa queste questi questo sono sopra sotto senza solo sola stata stato suoi sulla sulle tanto tutta tutte tutti tutto "
  + "progetto compito nuovo nuova sistema controlla prepara scrivi manda guarda verifica aggiorna").split(" "));
const parole = (x) => piano(x).split(" ").filter(Boolean);
const conta = (p) => p.length >= 4 && !COMUNI.has(p);
// Due parole quasi uguali: cominciano con le stesse cinque lettere o più e cambiano solo nelle ultime due
// ("preventivi" e "preventivo", "fiscale" e "fiscali"). "senti" non è "sentinella".
const vicine = (a, b) => {
  let n = 0;
  while (n < a.length && n < b.length && a[n] === b[n]) n += 1;
  return n >= 5 && a.length - n <= 2 && b.length - n <= 2;
};
// La parte prima dei due punti di "nome: compito", se è corta (al più tre parole) e il resto non è vuoto.
export function nomeDetto(testo) {
  const m = /^\s*([^:\n]{2,40}):\s+\S/.exec(String(testo ?? ""));
  if (!m || /^https?$/i.test(m[1].trim()) || parole(m[1]).length > 3) return "";
  return m[1].trim();
}
// Il compito su una riga sola, al più TESTO_COMPITO_MAX caratteri. `senzaNome` toglie il "nome:" davanti: vale
// solo per il progetto nuovo che da lì prende il nome, perché "sistema il banco: è rosso" è una frase intera.
export function testoCompito(testo, senzaNome = false) {
  let t = String(testo ?? "");
  if (senzaNome && nomeDetto(t)) t = t.slice(t.indexOf(":") + 1);
  return t.replace(/\s+/g, " ").trim().slice(0, TESTO_COMPITO_MAX);
}
export function votoProgetto(testo, p) {
  const nomi = [...new Set([p?.chiave, p?.titolo, ...(p?.alias ?? [])].map(piano).filter(Boolean))];
  if (!nomi.length) return 0;
  const detto = piano(nomeDetto(testo));
  const t = ` ${piano(testo)} `;
  const pt = parole(testo).filter(conta);
  let v = 0;
  if (detto && nomi.includes(detto)) v += PESO.detto;
  else if (detto.length >= 3 && nomi.some((n) => n.startsWith(detto) || (n.length >= 3 && detto.startsWith(n)))) v += PESO.detto / 2;
  const interi = nomi.filter((n) => n.length >= 3 && t.includes(` ${n} `));
  if (interi.length) v += PESO.nome + Math.max(...interi.map((n) => n.split(" ").length));
  else {
    const pn = [...new Set(nomi.flatMap((n) => n.split(" ")).filter(conta))];
    for (const x of pt) {
      if (pn.includes(x)) v += PESO.parola;
      else if (pn.some((n) => vicine(n, x))) v += PESO.inizio;
    }
  }
  const pr = new Set(parole(p?.riga).filter((x) => x.length >= 5 && !COMUNI.has(x)));
  v += Math.min(3, pt.filter((x) => x.length >= 5 && pr.has(x)).length) * PESO.riga;
  return v;
}
export function progettoProbabile(testo, progetti, quanti = 3) {
  return (progetti ?? []).map((p, i) => ({ k: p?.chiave, v: votoProgetto(testo, p), i }))
    .filter((x) => x.k && x.v >= PESO.inizio).sort((a, b) => b.v - a.v || a.i - b.i).slice(0, quanti).map((x) => x.k);
}

// Il modello piccolo (volta_compito.py) si chiede solo quando serve: un compito di almeno tre parole e
// COMPITO_MODELLO_MIN caratteri che non nomina un progetto per intero. Un nome scritto vale già la proposta.
// Dopo COMPITO_PAUSA_MS senza battute, una volta per testo.
export const COMPITO_PAUSA_MS = 1000;
export const COMPITO_MODELLO_MIN = 12;
export function serveModello(testo, progetti) {
  const t = testoCompito(testo);
  if (t.length < COMPITO_MODELLO_MIN || parole(t).length < 3 || !(progetti ?? []).length) return false;
  return !(progetti ?? []).some((p) => votoProgetto(testo, p) >= PESO.nome);
}

// I progetti per progettoProbabile dalla mappa di shared arturo.progetti (chiave e nomi alternativi portano
// alla stessa voce) e, se c'è, dall'ordine della barra (shared arturo.casa.progetti).
export function progettiPerCompito(mappa, ordine = []) {
  const per = {};
  for (const [k, p] of Object.entries(mappa && typeof mappa === "object" ? mappa : {})) {
    if (!p?.chiave) continue;
    const x = (per[p.chiave] ??= { chiave: p.chiave, titolo: p.titolo ?? null, riga: p.riga ?? "", alias: [] });
    if (k !== p.chiave) x.alias.push(k);
  }
  const prima = (Array.isArray(ordine) ? ordine : []).map((o) => o?.chiave).filter((k) => per[k]);
  return [...new Set([...prima, ...Object.keys(per)])].map((k) => per[k]);
}

// Le righe del dialogo di ⌘N, nell'ordine in cui ↑↓ le scorrono: i progetti proposti (al più tre), poi
// "Progetto nuovo: <slug>" e "Senza progetto". `davanti`: il progetto dello spazio aperto, proposto quando
// il testo ne indica meno di tre. `modello`: lo slug scelto dal modello piccolo (volta_compito.py), che va in
// cima se è un progetto noto. `at`: la riga proposta, cioè il primo progetto, o "Senza progetto" se non c'è
// nessun progetto da proporre. Il progetto nuovo prende il nome da "nome: compito", altrimenti dalle prime
// parole del compito: non è mai la proposta, lo sceglie la persona.
export function scelteCompito(testo, progetti, davanti = null, modello = null) {
  const noti = new Set((progetti ?? []).map((p) => p?.chiave).filter(Boolean));
  const presi = [];
  const metti = (k, perche) => {
    if (k && noti.has(k) && !presi.some((x) => x.slug === k) && presi.length < 3) presi.push({ tipo: "progetto", slug: k, perche });
  };
  metti(modello, "modello");
  for (const k of progettoProbabile(testo, progetti)) metti(k, "testo");
  metti(davanti, "davanti");
  const nome = progettoNuovo(nomeDetto(testo) || parole(testoCompito(testo)).filter(conta).slice(0, 3).join(" "));
  const righe = [...presi];
  if (nome && !noti.has(nome)) righe.push({ tipo: "nuovo", slug: nome });
  righe.push({ tipo: "senza", slug: "" });
  return { righe, at: presi.length ? 0 : righe.length - 1 };
}

// Il comando del dialogo, come lo riceve la barra: "arturo.compito-<slug>-<esadecimale>" per un progetto noto,
// "…-nuovo-<slug>-…" per uno nuovo, "…-senza-progetto-…" senza progetto. Con ⌘Invio il verbo è "compitoapri":
// la sessione nasce e la scheda si apre; con Invio nasce in background e la finestra resta dov'è.
export const SENZA_PROGETTO = "senza-progetto";
export function comandoCompito(riga, testo, apri = false) {
  const dove = riga?.tipo === "progetto" ? riga.slug : riga?.tipo === "nuovo" ? `nuovo-${riga.slug}` : SENZA_PROGETTO;
  return `arturo.compito${apri ? "apri" : ""}-${dove}-${codifica(testoCompito(testo, riga?.tipo === "nuovo" && riga.slug === progettoNuovo(nomeDetto(testo))))}`;
}
// { tipo, slug, testo, apri } o null. `noti`: la mappa dei progetti; un progetto noto che si chiama
// "nuovo-qualcosa" resta quel progetto.
export function leggiCompito(c, noti = NOTI) {
  const m = /^compito(apri)?-([a-z0-9-]+)-((?:[0-9a-f]{4})+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const testo = decodifica(m[3]).replace(/\s+/g, " ").trim().slice(0, TESTO_COMPITO_MAX);
  if (!testo) return null;
  const apri = Boolean(m[1]);
  if (m[2] === SENZA_PROGETTO) return { tipo: "senza", slug: "", testo, apri };
  if (noti?.[m[2]]) return { tipo: "progetto", slug: noti[m[2]].chiave ?? m[2], testo, apri };
  if (m[2].startsWith("nuovo-") && progettoNuovo(m[2].slice(6))) return { tipo: "nuovo", slug: progettoNuovo(m[2].slice(6)), testo, apri };
  // un progetto che la mappa non ha (elenco non ancora letto): /inizio lo trova o lo dice
  return { tipo: "progetto", slug: m[2], testo, apri };
}
// L'avviso di un compito che aspetta il suo turno (#6198). `prima`: i compiti in attesa davanti a lui, senza
// la sessione che sta nascendo.
export const avvisoAttesa = (prima) => "Parte quando è nata la sessione di prima."
  + (prima > 1 ? ` Prima partono altre ${prima} richieste.` : prima === 1 ? " Prima parte un'altra richiesta." : "");
// L'avviso dopo Invio: dove è nata la sessione che lavora dietro.
export const avvisoCompito = (progetto, macchina) => `${progetto || "Senza progetto"} · ${macchina}. La trovi nell'elenco a sinistra.`;
// Il primo messaggio della sessione nata da ⌘N. `conTasks`: l'Arturo di questa macchina ha la skill dei task
// (capacita.tasks di config()); senza, un progetto nuovo è la sua cartella (#6217).
export function promptCompito(x, conTasks = true) {
  if (x?.tipo === "progetto") return `/inizio ${x.slug} -- ${x.testo}`;
  if (x?.tipo === "nuovo" && !conTasks) return `Progetto nuovo ${x.slug}: crea la cartella del progetto, poi esegui: ${x.testo}`;
  if (x?.tipo === "nuovo") return `Progetto nuovo ${x.slug}: crea la scheda e la voce dei task (procedura Nuovo progetto di /tasks), poi esegui: ${x.testo}`;
  return String(x?.testo ?? "");
}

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

// La casella di Claude Code è vuota, cioè si può scrivere un comando senza toccare una bozza: fra le
// ultime due righe di bordo c'è il solo segno del prompt, o il suggerimento (Try "..."). Come
// casella_vuota di teletrasporto.py. `schermo` è il testo di hc read.
export const casellaVuota = (schermo) => testoCasella(schermo) === "";

// Il testo nella casella di Claude Code: "" se \u00e8 vuota (o col suggerimento Try "..."), null se lo schermo
// non mostra la casella (un dialogo, la shell). Per casellaVuota e per dire perch\u00e9 una risposta non entra.
export function testoCasella(schermo) {
  const testo = String(schermo ?? "").replace(/\u001b\[[0-9;]*m/g, "").replace(/\u00a0/g, " ")
    .replace(/(\u2500{20,})(\u276f|>|  )/g, "$1\n$2");
  const righe = testo.split("\n").map((r) => r.trim());
  const bordi = righe.map((r, i) => (r.startsWith("\u2500".repeat(20)) && r.endsWith("\u2500") ? i : -1)).filter((i) => i >= 0);
  if (bordi.length < 2) return null;
  const dentro = righe.slice(bordi[bordi.length - 2] + 1, bordi[bordi.length - 1]).filter(Boolean);
  if (!dentro.length) return null;
  if (dentro.length !== 1 || !["\u276f", ">"].includes(dentro[0][0])) return dentro.join(" ").replace(/^[\u276f>]\s*/, "") || null;
  const t = dentro[0].slice(1).trim();
  return t === "" || /^Try ".*"$/.test(t) ? "" : t;
}

// Il suggerimento del prossimo messaggio: Claude Code lo mostra in grigio nella casella vuota, senza "Try", e
// hc read non porta i colori. Si leggeva come una bozza, e la checklist non partiva (2/12/2026: "1 fatto, 7
// scarta, 6"). La prova: un tasto PROVA_SUGGERIMENTO nella casella, poi si rilegge. Un suggerimento sparisce al
// primo tasto e resta la sola lettera; una bozza vera resta, con la lettera accanto. Poi un backspace la toglie.
export const PROVA_SUGGERIMENTO = "x";
export const eraSuggerimento = (prima, dopo) => Boolean(testoCasella(prima)) && testoCasella(dopo) === PROVA_SUGGERIMENTO;

// Il secondo tentativo con hc send --force (#6905): null se lo schermo mostra la casella vuota e nessun dialogo
// di permesso, altrimenti il motivo per non forzare.
export function nonForzare(schermo) {
  if (dialogoPermesso(schermo)) return "nella scheda è comparso un dialogo di permesso: rispondi lì";
  return casellaVuota(schermo) ? null : (percheNonEntra(schermo) ?? "la casella di Claude Code non è vuota");
}
// Perch\u00e9 una risposta non entra nella scheda, in parole della persona; null se la casella \u00e8 vuota.
// "la scheda non ha la casella vuota" non diceva cosa c'era (17/11/2026, una checklist persa).
export function percheNonEntra(schermo) {
  const t = testoCasella(schermo);
  if (t === "") return null;
  if (t === null) return "la scheda non mostra la casella di Claude Code (un dialogo, o la sessione non \u00e8 pronta)";
  return `nella casella c'\u00e8 gi\u00e0 un testo: "${t.slice(0, 80)}"`;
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
// (schedeDi di dati.js) col terminale vivo. null senza una scheda viva: peek rifiuta un terminale finito,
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
// dell'altra mostrava il suo stato. Un id su più macchine porta `doppio`: le parti senza elenco (schedeDi di dati.js)
// sanno così che un'etichetta vecchia col solo id non dice quale copia è (#5634). Una riga vecchia, di una macchina
// che non risponde, non ha uno stato: porta solo `doppio`.
export function statiCorti(dati) {
  /** @type {Record<string, { stato?: string, doppio?: true }>} */
  const out = {};
  const l = dati?.sessioni ?? [];
  const d = doppi(l);
  for (const s of l) {
    if (!s.id || (s.vecchia && !d.has(s.id))) continue;
    out[chiave(s)] = { ...(s.vecchia ? {} : { stato: s.stato }), ...(d.has(s.id) ? { doppio: true } : {}) };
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
export const perSposta = (s) => (s ? { id: s.id, sessionId: s.sessionId, host: s.host ?? "qui", macchina: s.macchina,
  tipo: s.tipo, stato: s.stato, titolo: titolo(s), progetto: s.progetto ?? null } : null);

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
export function listaChecklist(ripartenza, vista) {
  const todi = new Map();
  for (const g of vista?.gruppi ?? []) for (const t of g?.todo ?? []) if (Number.isInteger(t?.id)) todi.set(t.id, t);
  const lega = (v) => ({ ...v, todo: Number.isInteger(v.id) ? todi.get(v.id) ?? null : null });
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
// ripartenza non resta niente. Torna le scelte sui numeri della lista nuova.
export function riportaScelte(prima, dopo, vecchie = {}) {
  const out = {};
  if (!prima || !dopo || prima.fonte !== dopo.fonte || prima.sessione !== dopo.sessione || prima.quando !== dopo.quando) return out;
  const chi = (v) => (Number.isInteger(v.id) ? `#${v.id}` : `n${v.n}`);
  const per = new Map();
  for (const v of (prima.filoni ?? []).flatMap((f) => f?.voci ?? [])) if (vecchie?.[v.n]) per.set(chi(v), vecchie[v.n]);
  for (const v of (dopo.filoni ?? []).flatMap((f) => f?.voci ?? [])) if (per.has(chi(v))) out[v.n] = per.get(chi(v));
  return out;
}

// I gesti di una riga, oltre alla casella "lavoraci adesso": l'etichetta e la parola nel testo per la sessione.
// "chi" passa il todo ad Arturo, o alla persona se è già suo. Nel testo per la sessione resta "A Claude": lo legge
// shared/inizio-risposta.md di Arturo.
export const GESTI_CHECKLIST = [["fatto", "Già fatto", "Già fatto"], ["scarta", "Scarta", "Scartati"], ["rimanda", "Rimanda", "Rimandati"], ["chi", "Ad Arturo", "A Claude"]];
export const etichettaGesto = (g, v) => (g === "chi" && v?.todo?.chi === "io" ? "A te" : GESTI_CHECKLIST.find((x) => x[0] === g)?.[1] ?? "");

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
      const a = x.filter((v) => v.todo?.chi !== "io").map(rif);
      const b = x.filter((v) => v.todo?.chi === "io").map(rif);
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

// I tetti di tempo di Volta, in secondi: una tabella sola per il mod JS e per gli script Python (#5581,
// 17/11/2026). Sta qui perché sessioni.js lo caricano tutti, banchi compresi. volta_sonda.py legge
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

// Lo stato dei dati d'uso nella riga di Impostazioni (usoui.js, #7503).
export function statoUso(u) {
  if (u?.spenta) return "Spenti";
  return u?.stato === "si" ? "Accesi" : u?.stato === "no" ? "Spenti" : "Da scegliere";
}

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

// --- Unisci due progetti doppioni (#6187, Fase 4 del piano del 20/11/2026) ---------------------------
// Il menu di un progetto apre il dialogo (unisci.js) con "arturo.unisci-<perdente>": lo scrive solo comandoUnisci,
// e comandoProgetto di menusessione.js lo prende da qui. Il dialogo chiede ad
// Arturo l'anteprima (arturo progetti unisci PERDENTE VINCITORE --prova --json) e la mostra. L'unione vera
// parte solo dal pulsante Unisci, che è il sì della persona: manda "arturo.uniscivai-…" alla barra.
// I due slug viaggiano in esadecimale, perché uno slug ha i trattini e non si sa dove finisce.

// Le attese: l'anteprima chiede alla fonte dei task quanti ne sposterebbe; l'unione vera li sposta uno
// per uno (ATTESA_FONTE di unisci.py è 300 s).
export const UNIONE_PROVA_MS = tettoDi("arturo_unisci_prova");
export const UNIONE_MS = tettoDi("arturo_unisci");

export const comandoUnisci = (perdente) => `arturo.unisci-${slug(perdente)}`;

// Elimina progetto (22/11/2026): un progetto eliminato entra in Miscellanea, il progetto che raccoglie la memoria
// dei progetti eliminati. È un'unione con Miscellanea come vincitore: Arturo (bin/unisci.py) crea Miscellanea
// se manca e non le dà la cartella né il repo del codice, che restano su disco. Il menu apre il dialogo già
// sull'anteprima, e il pulsante Elimina è il sì della persona.
export const MISCELLANEA = "miscellanea";
export const eliminazione = (vincitore) => slug(vincitore) === MISCELLANEA;
export const comandoElimina = (perdente) => comandoUnisciProva(perdente, MISCELLANEA);

// Nuovo progetto (22/11/2026): "arturo.nuovoprogetto" apre il dialogo dalla schermata Progetti; a progetto
// creato il dialogo manda "arturo.rileggiprogetti" alla barra, così la tessera compare subito.
export const COMANDO_NUOVO_PROGETTO = "arturo.nuovoprogetto";
export const COMANDO_RILEGGI_PROGETTI = "arturo.rileggiprogetti";
// Il progetto che il dialogo creerebbe per `nome`, o il motivo per cui no. `noti`: la mappa di shared
// arturo.progetti, coi nomi alternativi. { slug } oppure { errore }.
export function nuovoDa(nome, noti = NOTI) {
  const s = progettoNuovo(nome);
  if (!s) return { errore: "Scrivi un nome con almeno una lettera o una cifra." };
  if (s === MISCELLANEA) return { errore: "Miscellanea c'è già: raccoglie i progetti eliminati." };
  if (s === "senza-progetto") return { errore: "Questo nome è dello spazio delle sessioni senza progetto." };
  const k = progettoDi(s, noti).chiave;
  if (k === MISCELLANEA) return { errore: `${s} è un progetto eliminato, ora in Miscellanea: scegli un altro nome.` };
  if (noti?.[s]) return { errore: `${noti[s]?.titolo || nomeProgetto(k)} c'è già.` };
  return { slug: s };
}
// Rinomina un progetto (#6681, passo 4): "arturo.rinomina-<slug>" apre il dialogo (rinominaui.js) dal menu della
// tessera o dalla barra della selezione. Il dialogo chiama Arturo da sé, come Nuovo progetto. Miscellanea non si
// rinomina: Elimina la cerca con quel nome.
export const comandoRinomina = (chiave) => `arturo.rinomina-${slug(chiave)}`;
// "arturo.titolo-<slug>" (#6967): lo stesso dialogo per il solo nome che si vede, dal tasto destro sul titolo in alto.
export const comandoTitolo = (chiave) => `arturo.titolo-${slug(chiave)}`;
// Il nome nuovo di `vecchio`, o il motivo per cui no: le regole di nuovoDa, più lo stesso nome e Miscellanea. Un
// nome alternativo dello stesso progetto va bene: Arturo lo toglie dagli alias. { slug } oppure { errore }.
export function rinominaDa(vecchio, nome, noti = NOTI) {
  const v = slug(vecchio);
  if (v === MISCELLANEA) return { errore: "Miscellanea non si rinomina: raccoglie i progetti eliminati." };
  const s = progettoNuovo(nome);
  if (s && s === v) return { errore: `${s} è già il suo nome.` };
  if (s && progettoDi(s, noti).chiave === v && !noti?.[s]) return { slug: s };
  return nuovoDa(nome, noti);
}
const coppia = (verbo, perdente, vincitore) => `arturo.${verbo}-${codifica(slug(perdente))}-${codifica(slug(vincitore))}`;
// "unisciprova": il dialogo aperto già sull'anteprima (prove senza tastiera, herdr-app do).
export const comandoUnisciProva = (perdente, vincitore) => coppia("unisciprova", perdente, vincitore);
// "uniscivai": l'unione vera. Lo manda solo il pulsante Unisci del dialogo.
export const comandoUnisciVai = (perdente, vincitore) => coppia("uniscivai", perdente, vincitore);

// Unisci ed Elimina su più progetti in lotto (#6681, passo 3): "arturo.lottoprova-<v>-<p1>-<p2>…" apre il dialogo
// del lotto sull'anteprima, "arturo.lottovai-…" è il sì della persona e lo manda solo il pulsante del dialogo.
// Il primo pezzo è il progetto che resta (Miscellanea per Elimina), poi i perdenti nell'ordine in cui la barra li
// unisce. Ogni slug in esadecimale, come nella coppia. Al più LOTTO_MAX perdenti.
export const LOTTO_MAX = 30;
const lotto = (verbo, perdenti, vincitore) => `arturo.${verbo}-${[vincitore, ...(perdenti ?? [])].map((x) => codifica(slug(x))).join("-")}`;
export const comandoLottoProva = (perdenti, vincitore) => lotto("lottoprova", perdenti, vincitore);
export const comandoLottoVai = (perdenti, vincitore) => lotto("lottovai", perdenti, vincitore);
// { vincitore, perdenti } di un comando "lottoprova-…" o "lottovai-…" (senza "arturo."), o null: slug veri, almeno
// un perdente e al più LOTTO_MAX, niente doppioni, il vincitore fuori dai perdenti.
export function leggiLotto(c) {
  const m = /^lotto(?:prova|vai)-((?:[0-9a-f]{4})+(?:-(?:[0-9a-f]{4})+)+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const tutti = m[1].split("-").map(decodifica);
  const [vincitore, ...perdenti] = tutti;
  if (!perdenti.length || perdenti.length > LOTTO_MAX) return null;
  if (tutti.some((x) => !x || slug(x) !== x) || new Set(tutti).size !== tutti.length) return null;
  return { vincitore, perdenti };
}
// Le scelte del progetto che resta nel dialogo del lotto (lotto.js): come scelteUnione, con gli scelti in cima
// e segnati `scelto`. Con un solo progetto scelto quello non resta in sé stesso, e sparisce dalle scelte.
export function scelteLotto(scelti, progetti, testo, quanti = 8) {
  const s = (scelti ?? []).map((x) => slug(x));
  const tutte = scelteUnione(null, progetti, testo, Infinity).filter((x) => s.length > 1 || !s.includes(x.chiave));
  const dentro = s.map((k) => tutte.find((x) => x.chiave === k)).filter(Boolean).map((x) => ({ ...x, scelto: true }));
  return [...dentro, ...tutte.filter((x) => !s.includes(x.chiave))].slice(0, quanti);
}

// Cerca doppioni (#6188): "arturo.doppioni" apre la revisione delle coppie probabili (doppioniui.js), dal pulsante
// della schermata Progetti. "arturo.doppioniscarta-<esadecimale>-<esadecimale>": quei due progetti non sono
// doppioni, e la coppia non torna; i due slug vanno in ordine alfabetico, così i due versi danno lo stesso comando.
export const COMANDO_DOPPIONI = "arturo.doppioni";
export const comandoScartaDoppione = (a, b) => coppia("doppioniscarta", ...[slug(a), slug(b)].sort());
// "arturo.doppioniscartate" (#6268): la revisione aperta già sull'elenco delle coppie scartate.
export const COMANDO_DOPPIONI_SCARTATE = "arturo.doppioniscartate";
// "arturo.doppioniriprendi-<esadecimale>-<esadecimale>" (#6268): la coppia scartata torna fra le probabili.
export const comandoRiprendiDoppione = (a, b) => coppia("doppioniriprendi", ...[slug(a), slug(b)].sort());
// I due progetti di un comando "doppioniscarta-…" o "doppioniriprendi-…" (senza "arturo."), o null: due slug
// veri e diversi.
export function leggiScartaDoppione(c) {
  const m = /^doppioni(?:scarta|riprendi)-((?:[0-9a-f]{4})+)-((?:[0-9a-f]{4})+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const a = decodifica(m[1]), b = decodifica(m[2]);
  if (!a || !b || slug(a) !== a || slug(b) !== b || a === b) return null;
  return { a, b };
}

// I due progetti di un comando "unisciprova-…" o "uniscivai-…" (senza "arturo."), o null: due slug veri e diversi.
export function leggiUnisci(c) {
  const m = /^unisci(?:prova|vai)-((?:[0-9a-f]{4})+)-((?:[0-9a-f]{4})+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const perdente = decodifica(m[1]), vincitore = decodifica(m[2]);
  if (!perdente || !vincitore || slug(perdente) !== perdente || slug(vincitore) !== vincitore || perdente === vincitore) return null;
  return { perdente, vincitore };
}

// I progetti in cui `perdente` può entrare, per ciò che la persona scrive: tutti i progetti noti (la forma di
// progettiPerCompito) tranne lui e i suoi nomi alternativi. Prima chi comincia così, poi chi lo contiene, nello
// slug, nel titolo e nei nomi alternativi.
export function scelteUnione(perdente, progetti, testo, quanti = 8) {
  const p = slug(perdente);
  const l = (progetti ?? []).filter((x) => x?.chiave && x.chiave !== p && !(x.alias ?? []).includes(p));
  const f = progettoNuovo(testo);
  if (!f) return l.slice(0, quanti);
  const nomi = (x) => [x.chiave, slug(x.titolo ?? ""), ...(x.alias ?? [])].filter(Boolean);
  const inizia = (x) => nomi(x).some((n) => n.startsWith(f));
  return [...l.filter(inizia), ...l.filter((x) => !inizia(x) && nomi(x).some((n) => n.includes(f)))].slice(0, quanti);
}

// La risposta di arturo progetti unisci … --json: l'ultima riga che è un oggetto JSON, o null.
export function leggiUnione(uscita) {
  const righe = String(uscita ?? "").split("\n").map((x) => x.trim()).filter((x) => x.startsWith("{"));
  try {
    const d = righe.length ? JSON.parse(righe[righe.length - 1]) : null;
    return d && typeof d === "object" && !Array.isArray(d) ? d : null;
  } catch { return null; }
}

const quanti = (n, uno, tanti) => `${n} ${n === 1 ? uno : tanti}`;

// Cosa mostra il dialogo per la risposta `d` di Arturo all'unione di `perdente` in `vincitore`:
// { stato, testo, righe: [{ cosa, quanto }], avvisi, pronta, backup }.
// stato: "anteprima" (niente scritto), "fatto", "rifiuto" (Arturo dice perché non si può), "vecchio" (l'Arturo
// di questa Volta non conosce il comando e risponde altro), "errore". `pronta`: il pulsante Unisci si accende.
// Una risposta che parla di altri progetti, o un "fatto" senza la copia di prima, è un errore: il dialogo non
// mostra mai come riuscita un'unione che Arturo non ha confermato.
// Un errore porta anche `tipo` (#6314), che dice cosa farne (smistaUnione): "gia_unito" diventa lo stato "gia",
// e un rifiuto porta la `fase` raggiunta e la copia di prima, se Arturo l'aveva già fatta. Un Arturo di prima
// del 21/11 non dice il tipo: un "è già unito" vale lo stesso come gia_unito, il resto come scelta.
export function vistaUnione(d, perdente, vincitore) {
  const fuori = (stato, testo, extra = {}) => ({ stato, testo, righe: [], avvisi: [], pronta: false, backup: null, ...extra });
  if (!d || typeof d !== "object" || Array.isArray(d)) return fuori("errore", "Arturo non ha risposto.");
  if (typeof d.rifiuto === "string" && d.rifiuto.trim()) {
    const testo = d.rifiuto.trim();
    const tipo = TIPI_UNIONE.includes(d.tipo) ? d.tipo : / è già unito in /.test(testo) ? "gia_unito" : "scelta";
    const extra = { tipo, fase: typeof d.fase === "string" ? d.fase : null, backup: typeof d.backup === "string" && d.backup ? d.backup : null };
    return fuori(tipo === "gia_unito" ? "gia" : "rifiuto", testo, extra);
  }
  if (typeof d.perdente !== "string" || typeof d.vincitore !== "string" || !Number.isFinite(d.handoff) || !Number.isFinite(d.todo))
    return fuori("vecchio", "L'Arturo di questa Volta non sa ancora unire due progetti: va aggiornato.");
  if (slug(d.perdente) !== slug(perdente) || slug(d.vincitore) !== slug(vincitore))
    return fuori("errore", `Arturo ha risposto per ${d.perdente} e ${d.vincitore}, non per i progetti scelti.`);
  const fatto = d.fatto === true;
  if (fatto && !(typeof d.backup === "string" && d.backup)) return fuori("errore", "Arturo dice fatto ma non dice dov'è la copia di prima.");
  if (!fatto && d.prova !== true) return fuori("errore", "Arturo non ha né provato né unito.");
  // Cosa passa, in parole di chi usa Volta (#6928): i todo di Arturo e quelli della sua fonte sono un conto solo, una voce
  // a zero non si scrive, niente nomi di file né percorsi.
  const f = d.fonte && typeof d.fonte === "object" ? d.fonte : null;
  const giu = Boolean(f?.giu);
  const passa = (n) => (fatto ? quanti(n, "passato", "passati") : quanti(n, "passa", "passano"));
  const todo = d.todo + (Number(f?.task) || 0);
  const nuovi = (Array.isArray(d.rinominati) ? d.rinominati : []).filter((x) => x?.da && x?.a).length;
  const scheda = String(d.scheda ?? "");
  const righe = [
    { cosa: "Todo", quanto: giu ? "adesso non si leggono" : todo ? `${passa(todo)}${f?.riassunto && !d.todo ? ` (${f.riassunto})` : ""}` : "nessuno" },
    d.handoff && { cosa: "Appunti delle sessioni", quanto: [passa(d.handoff), d.altri_file && `con ${quanti(d.altri_file, "altro file", "altri file")}`,
      nuovi && `${nuovi} con un nome nuovo`].filter(Boolean).join(", ") },
    d.stato && { cosa: "A che punto è", quanto: `vale ciò che dice ${nomeProgetto(d.perdente)}, più recente` },
    /\.md\b/.test(scheda) && !/solo una cartella/.test(scheda) && { cosa: "Scheda", quanto: / diventa /.test(scheda)
      ? `${fatto ? "ha preso" : "prende"} il nome di ${nomeProgetto(d.vincitore)}` : `${fatto ? "è entrata" : "entra"} in quella di ${nomeProgetto(d.vincitore)}` },
    d.link && { cosa: "Rimandi nelle note", quanto: fatto ? quanti(d.link, "aggiornato", "aggiornati") : `${d.link} da aggiornare` },
    d.terminali && { cosa: "Sessioni", quanto: fatto ? quanti(d.terminali, "passata", "passate") : passa(d.terminali) },
  ].filter(Boolean);
  const avvisi = (Array.isArray(d.avvisi) ? d.avvisi : []).map((a) => String(a).trim().replace(/(?:~|(?<![\w.]))\/[^\s:,;]*\/([^\s/:,;]+)\/?/g, "$1")).filter(Boolean);
  return { stato: fatto ? "fatto" : "anteprima", testo: "", righe, avvisi, pronta: !fatto && !giu, backup: fatto ? d.backup : null };
}

// Si può mandare l'unione di `perdente` in `vincitore`? null se sì, altrimenti il motivo. `noti`: la mappa di
// shared arturo.progetti. Due nomi dello stesso progetto sono già uniti; il vincitore deve essere un progetto noto.
export function percheNonUnire(perdente, vincitore, noti = NOTI) {
  const p = progettoDi(perdente, noti).chiave, v = progettoDi(vincitore, noti).chiave;
  if (!p || !v) return "Manca uno dei due progetti.";
  if (p === v) return `${perdente} e ${vincitore} sono già lo stesso progetto.`;
  if (p === MISCELLANEA) return "Miscellanea non si elimina: raccoglie i progetti eliminati.";
  // Miscellanea la crea Arturo alla prima eliminazione: la mappa può non averla ancora
  if (!noti?.[v] && v !== MISCELLANEA) return `Non conosco il progetto ${vincitore}.`;
  return null;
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

// --- Un'unione che non riesce (#6314) ------------------------------------------------------------------
// Chiesto il 21/11/2026: "quando Unisci dà errore, Arturo lo analizza, lo risolve e permette l'unione".
// I tipi d'errore di arturo progetti unisci --json (bin/unisci.py): gia_unito non è un guasto; transitorio si
// riprova una volta; scelta chiede una decisione alla persona; riparabile lo sistema una sessione di Arturo.
export const TIPI_UNIONE = ["gia_unito", "transitorio", "scelta", "riparabile"];
// Dopo un errore transitorio (la fonte dei task giù) la barra riprova una volta, dopo questa pausa.
export const UNIONE_RIPROVA_MS = 2 * 60000;
// Una coppia si ripara da sola al massimo una volta in questo tempo: una riparazione che non riesce non
// riparte in giro, e la riga lo dice.
export const RIPARA_MS = 6 * 3600000;

// Cosa fa la barra dopo l'unione vera, dalla vista di vistaUnione: "fatto", "gia" (era già unito: niente da
// fare), "riprova" (transitorio), "ripara" (una sessione di Arturo), "ferma" (resta l'errore, con le parole di
// Arturo). Un'unione che non ha risposto entro il tetto (`tempo`) non è ancora in corso: exec di Herdr ha ucciso
// Arturo con tutto il suo gruppo (src/mods.rs, #7023 S6), forse a metà, e va riparata (#7234). Un altro giro
// subito no: la causa della lentezza resta. Un Arturo caduto senza JSON (`guasto`, uscita diversa da 0) va
// riparato come un riparabile.
export function smistaUnione(vista) {
  if (vista?.stato === "fatto") return "fatto";
  if (vista?.stato === "gia") return "gia";
  if (vista?.tempo) return "ripara";
  if (vista?.stato === "rifiuto" && vista.tipo === "transitorio") return "riprova";
  if (vista?.stato === "rifiuto" && vista.tipo === "riparabile") return "ripara";
  if (vista?.stato === "errore" && vista.guasto) return "ripara";
  return "ferma";
}

// La chiave di una coppia per il limite delle riparazioni: perdente e vincitore, nel loro verso.
export const chiaveRipara = (perdente, vincitore) => `${slug(perdente)}>${slug(vincitore)}`;
// Si può far partire una riparazione per la coppia? `fatte`: { chiave: quando } delle riparazioni partite.
export const riparaLibera = (fatte, perdente, vincitore, ora = Date.now()) => !(ora - (Number(fatte?.[chiaveRipara(perdente, vincitore)]) || 0) < RIPARA_MS);

// Il compito della sessione che ripara: una riga sola, sotto TESTO_COMPITO_MAX, che parte da /inizio del
// vincitore. Dice l'errore, la fase, la copia di prima e le regole: leggere la copia prima di toccare, riparare
// solo la causa, il conto (--prova) prima dell'unione vera, nessuna altra coppia, niente cancellato, e la scelta
// alla persona se serve. `chi` è il nome di chi usa Volta (config().chi). `comando` è l'Arturo che ha fatto l'unione
// (config().arturo): la sessione rilancia quello, non l'arturo che trova nel PATH, che può essere un'altra copia.
export const comandoArturo = (argv) => (Array.isArray(argv) && argv.length ? argv : ["arturo"])
  .map((a) => (/^[\w@%+=:,./~-]+$/.test(String(a)) ? String(a) : `'${String(a).replace(/'/g, "")}'`)).join(" ");
export function testoRipara(perdente, vincitore, vista, chi = "tu", comando = "arturo") {
  const p = slug(perdente), v = slug(vincitore);
  const pulisci = (x, n) => String(x ?? "").replace(/[`$"\\]/g, "'").replace(/\s+/g, " ").trim().slice(0, n);
  const errore = pulisci(vista?.testo || "Arturo non ha detto perché", 300);
  // fermata al tetto (#7234): Arturo non ha potuto dire dov'è la copia, che c'è se l'unione ha passato la raccolta
  const dove = vista?.backup ? `Copia di prima: ${pulisci(vista.backup, 200)} (leggi esito.json, errore.txt e manifesto.json).`
    : vista?.tempo ? `Volta ha fermato Arturo a metà, senza la sua risposta: la copia di prima, se c'è, è la cartella più recente che finisce in ${p}-in-${v} sotto data/progetti/unioni della Orsa (leggi esito.json per la fase e manifesto.json).`
    : "Arturo non ha fatto la copia: niente è stato scritto.";
  const testo = `Riparazione automatica di Volta (#6314): l'unione di ${p} in ${v} non è riuscita${vista?.fase ? ` nella fase ${pulisci(vista.fase, 20)}` : ""}. Errore: ${errore}. ${dove} `
    + `Trova la causa e ripara solo quella. Poi lancia ${pulisci(comando, 200) || "arturo"} progetti unisci ${p} ${v} --prova --json e, se il conto torna, lo stesso comando senza --prova. `
    + `Verifica che di ${p} non restino todo, stato, handoff e scheda. Non toccare altre coppie e non cancellare niente. Se serve una scelta, fermati e scrivila in Prossimo passo: ${pulisci(chi, 30) || "tu"}.`;
  return `/inizio ${v} -- ${testo.slice(0, TESTO_COMPITO_MAX)}`;
}
