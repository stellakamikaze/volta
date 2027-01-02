// Le tessere di ⌘T senza Herdr: quali tessere, in che ordine, come si muove la tastiera, le iniziali e la
// tinta di un progetto senza immagine. Niente import di Herdr, così il banco le prova con node (casa.js le
// disegna).

// La prima tessera: "Sessione vuota". ⌘T e Invio fanno quello che faceva ⌘T prima (12/11/2026). "Nuova richiesta" è
// solo il dialogo di ⌘N (26/12/2026, #7889).
export const NUOVA = { tipo: "nuova", chiave: "", titolo: "Sessione vuota" };

// Lo stack del layout che tiene il terminale e le tessere, e i suoi due figli (layouts/arturo.json).
export const STACK = "lavoro";
export const TERMINALE = "main";
export const CASA = "casa";
// Il terzo figlio: la Coda delle decisioni (coda.js, ⌘J, #5720).
export const CODA = "coda";

// Il nodo `id` nell'albero del layout vivo (layout() di Herdr), o null.
function nodo(n, id) {
  if (n?.id === id) return n;
  for (const c of n?.children ?? []) { const x = nodo(c, id); if (x) return x; }
  return null;
}

// Il layout ha le tessere: lo stack "lavoro" con il figlio "casa". Un layout fatto a mano o di Herdr non le
// ha, e allora ⌘T apre una sessione nuova, come prima del 12/11/2026 (#5456).
export const haTessere = (lay) => (nodo(lay, STACK)?.children ?? []).some((c) => c?.id === CASA);

// Il layout è noto e non ha le tessere. Prima che Herdr pubblichi il layout, layout() è null: lì si prova lo
// stesso a mostrare le tessere, come prima. layout.select su uno stack che non c'è apre un avviso d'errore.
export const senzaTessere = (lay) => Boolean(lay) && !haTessere(lay);

// Il layout ha la Coda: un layout installato prima del 15/11/2026 non ce l'ha, e ⌘J lo dice invece di
// chiedere a Herdr uno stack senza quel figlio (avviso d'errore, come #5456).
export const haCoda = (lay) => (nodo(lay, STACK)?.children ?? []).some((c) => c?.id === CODA);
export const senzaCoda = (lay) => Boolean(lay) && !haCoda(lay);

// Le tessere mostrate al posto del terminale (lo stack "lavoro" con "casa" attivo) le calcola nota.js da sola,
// senza import: il 12/12/2026 è uscita tessereMostrate(), che la chiamava solo il banco.

// Il Direttore è mostrato: lo stack "lavoro" ha "coda" come figlio attivo.
export const codaMostrata = (lay) => haCoda(lay) && nodo(lay, STACK).active === CODA;

// Chi sta al posto del terminale: CASA (la schermata Progetti), CODA (il Direttore) o null.
export const davantiDi = (lay) => { const a = nodo(lay, STACK)?.active; return a === CASA || a === CODA ? a : null; };

// Il pannello Da fare segue chi sta davanti. Con Progetti si nasconde, e la schermata prende tutta la larghezza
// (2/1/2027, #8103). Col Direttore si mostra, perché elenca i todo di tutti i progetti (#7699, 20/12/2026).
// Tornati al terminale, il pannello è com'era. Una regola sola per i due: con due, passando da uno all'altro ognuno
// prendeva per scelta della persona ciò che aveva appena fatto l'altro. `stato`: { dove, prima } del giro prima, con
// `prima` il pannello da rimettere (true: nascosto), o null se non c'è niente da rimettere; `ora`: davantiDi adesso;
// `nascosto`: il pannello adesso; `arturo`: la CLI c'è, e senza il pannello resta nascosto (pannelloConArturo). Torna
// { fai, dove, prima }: fai è il comando di Herdr da lanciare o null. Un pannello aperto o chiuso a mano nel frattempo
// resta come l'ha messo la persona: il pannello ha due stati soli, e chi annulla il comando di Volta lo rimette com'era.
export function pannelloDavanti(stato, ora, nascosto, arturo = true) {
  const dove = stato?.dove ?? null, prima = stato?.prima ?? null;
  if (ora === dove) return { fai: null, dove, prima };
  const suo = prima ?? nascosto;
  const va = ora === CASA ? true : ora === CODA && arturo ? false : suo;
  return { fai: va === nascosto ? null : va ? "layout.hide" : "layout.show", dove: ora, prima: va === suo ? null : suo };
}

// Il pannello Da fare senza la CLI di Arturo (F5 del piano, #6827): si nasconde, e torna solo se l'aveva
// nascosto Volta e Arturo è arrivato. `arturo`: la CLI c'è; `nascosto`: il pannello adesso; `mio`: l'ha
// nascosto questa regola. Torna { fai, mio }: il comando di Herdr da lanciare, o null, e il `mio` del giro dopo.
export function pannelloConArturo(arturo, nascosto, mio) {
  if (!arturo) return nascosto ? { fai: null, mio: Boolean(mio) } : { fai: "layout.hide", mio: true };
  return { fai: mio && nascosto ? "layout.show" : null, mio: false };
}

// Il nodo `id` del layout vivo, per le parti che lo leggono (il pannello Da fare della barra).
export const nodoLayout = nodo;

// Larghezza minima di una tessera e spazio fra le tessere, in px logici: dalla larghezza dell'area
// si ricava quante tessere stanno in una riga, per le frecce su e giù.
export const MIN_W = 190;
export const GAP = 14;

// Le tessere per il filtro `f`: prima "Sessione vuota", poi i progetti nell'ordine della barra (sessioni
// vive, poi conversazioni aperte, poi per ultima attività). Il filtro cerca nel titolo e nello slug:
// prima chi comincia così, poi chi lo contiene. Con un filtro "Sessione vuota" resta solo se il filtro
// è vuoto, così Invio apre il primo progetto trovato.
export function tessere(lista, f) {
  const l = Array.isArray(lista) ? lista.filter((p) => p && p.chiave) : [];
  const q = String(f ?? "").trim().toLowerCase();
  if (!q) return [NUOVA, ...l];
  const testo = (p) => `${String(p.titolo ?? "").toLowerCase()} ${p.chiave}`;
  const inizia = (p) => String(p.titolo ?? "").toLowerCase().startsWith(q) || p.chiave.startsWith(q);
  return [...l.filter(inizia), ...l.filter((p) => !inizia(p) && testo(p).includes(q))];
}

// Quante tessere stanno in una riga larga `w` px.
export const colonne = (w) => Math.max(1, Math.floor(((Number(w) || 0) + GAP) / (MIN_W + GAP)));

// La tessera dopo un tasto: frecce a destra e sinistra di una, su e giù di una riga. Fuori dai bordi
// resta dov'è (niente giro: chi tiene premuta la freccia si ferma in fondo).
export function passo(at, tasto, n, col) {
  const c = Math.max(1, col | 0);
  const d = { right: 1, left: -1, down: c, up: -c }[tasto];
  if (d === undefined || n <= 0) return at;
  const dopo = at + d;
  if (dopo < 0) return tasto === "up" ? at : 0;
  if (dopo >= n) return tasto === "down" ? at : n - 1;
  return dopo;
}

// La selezione di più tessere (#6681, 25/11/2026): le chiavi scelte, nell'ordine di scelta. Ogni gesto torna
// un Set nuovo, che la parte tiene al posto del vecchio. "Sessione vuota" (chiave vuota) non si sceglie.
export function alterna(scelti, chiave) {
  const s = new Set(scelti ?? []);
  if (!chiave) return s;
  if (s.has(chiave)) s.delete(chiave);
  else s.add(chiave);
  return s;
}

// Le chiavi da `da` ad `a` compresi, nell'ordine delle tessere mostrate (`lista`, già filtrata), a partire da
// `da`. Con `da` fuori dalle mostrate (nessuna scelta, o nascosta dal filtro) resta solo `a`; con `a` fuori,
// niente. "Sessione vuota" resta fuori.
export function intervallo(lista, da, a) {
  const chiavi = (Array.isArray(lista) ? lista : []).map((t) => t?.chiave).filter(Boolean);
  const j = chiavi.indexOf(a);
  if (!a || j < 0) return [];
  const i = da ? chiavi.indexOf(da) : -1;
  if (i < 0) return [a];
  return i <= j ? chiavi.slice(i, j + 1) : chiavi.slice(j, i + 1).reverse();
}

// Maiusc-clic su `a`: aggiunge l'intervallo dall'ultima tessera scelta fino ad `a`. Le scelte di prima restano.
export function fino(scelti, lista, a) {
  const s = new Set(scelti ?? []);
  for (const k of intervallo(lista, [...s].pop(), a)) s.add(k);
  return s;
}

// Le azioni della barra sulla selezione: { unisci, elimina, rinomina }, ognuna { ok, perche } col motivo quando
// è spenta. Le regole sono quelle del menu della tessera (vociCon di progetti-logica.js e sa di sessioni.js, qui ricopiate perché
// tessere.js gira con node senza altri file): una capacità che manca vale sì, Miscellanea non entra in un altro
// progetto e non si elimina. Rinomina vale per un progetto alla volta. Unisci ed Elimina prendono al più
// SCELTA_MAX progetti, il tetto del lotto (LOTTO_MAX di progetti-logica.js): oltre, il lotto ne prenderebbe una parte
// senza dirlo, e l'azione resta spenta col motivo.
const MISCELLANEA = "miscellanea";
export const SCELTA_MAX = 30;
export function azioniScelta(scelti, capacita) {
  const s = [...(scelti ?? [])];
  const sa = (cosa) => capacita?.[cosa] !== false;
  const no = (perche) => ({ ok: false, perche });
  const si = { ok: true, perche: null };
  const nessuno = s.length === 0 ? no("Scegli almeno un progetto.") : null;
  const misc = s.includes(MISCELLANEA);
  const troppi = s.length > SCELTA_MAX ? no(`Al più ${SCELTA_MAX} progetti alla volta: ne hai scelti ${s.length}.`) : null;
  return {
    unisci: nessuno ?? (!sa("unisci") ? no("L'Arturo installato non sa unire i progetti.")
      : misc ? no("Miscellanea non entra in un altro progetto: toglila dalla scelta.") : troppi ?? si),
    elimina: nessuno ?? (!sa("unisci") || !sa("elimina") ? no("L'Arturo installato non sa eliminare i progetti.")
      : misc ? no("Miscellanea non si elimina: toglila dalla scelta.") : troppi ?? si),
    rinomina: nessuno ?? (!sa("rinomina") ? no("L'Arturo installato non sa rinominare i progetti.")
      : misc ? no("Miscellanea non si rinomina: raccoglie i progetti eliminati.")
      : s.length > 1 ? no("Si rinomina un progetto alla volta.") : si),
  };
}

// Le iniziali di un progetto senza immagine: due lettere, dalle prime due parole o dalla prima.
export function iniziali(titolo) {
  const parole = String(titolo ?? "").split(/[\s\-_]+/).filter((w) => /[\p{L}\p{N}]/u.test(w));
  if (!parole.length) return "?";
  const prima = (w) => [...w].find((ch) => /[\p{L}\p{N}]/u.test(ch)) ?? "";
  const s = parole.length > 1 ? prima(parole[0]) + prima(parole[1]) : [...parole[0]].filter((ch) => /[\p{L}\p{N}]/u.test(ch)).slice(0, 2).join("");
  return s.toUpperCase() || "?";
}

// La tinta di un progetto senza immagine: sempre la stessa per lo stesso slug, fra blu notte e viola
// spento, così le iniziali stanno fra le immagini senza gridare.
export function tinta(chiave) {
  let h = 0;
  for (const ch of String(chiave ?? "")) h = (h * 31 + ch.codePointAt(0)) >>> 0;
  return hex(200 + (h % 70), 0.38, 0.22);
}

// Un colore HSL (tono in gradi, saturazione e luce da 0 a 1) in #rrggbb, la forma dei colori del tema.
function hex(tono, s, l) {
  const k = (n) => (n + tono / 30) % 12;
  const a = s * Math.min(l, 1 - l);
  const f = (n) => l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1));
  return "#" + [f(0), f(8), f(4)].map((x) => Math.round(x * 255).toString(16).padStart(2, "0")).join("");
}

// Il percorso dell'immagine di un progetto, relativo alla cartella dell'app (volta_mod.py la copia lì),
// o null se l'elenco delle immagini arrivate non la nomina.
export function immagine(chiave, arrivate) {
  return chiave && arrivate instanceof Set && arrivate.has(chiave) ? `immagini/${chiave}.webp` : null;
}
