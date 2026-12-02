// Quando la barra rilegge i todo di Arturo (#7032, revisione del 1/12 P2). `arturo todo --json` pesa
// 600 KB e più: la barra lo rileggeva a ogni cambio di stato di qualunque sessione, anche quando una
// sessione si limitava ad aprirsi o a chiedere un permesso. Un todo cambia quando una sessione finisce
// di lavorare: si rilegge solo allora, RITARDO_MS dopo, così più sessioni che finiscono insieme danno
// una lettura sola. Nessun import: il banco lo prova con node (VM81).

// "working" è lo stato di Herdr, "lavora" quello che Volta legge per le sessioni in background.
const LAVORA = new Set(["working", "lavora"]);

export const RITARDO_MS = 10000;

// Gli stati di adesso, { <chiave>: <stato> }: gli agenti di Herdr per indirizzo, le sessioni di questa
// macchina viste da Volta (statiQui) con la chiave "qui:<id>".
export function statiOra(agenti, qui) {
  const out = {};
  for (const a of agenti ?? []) if (a?.address) out[a.address] = a.status;
  for (const [id, s] of Object.entries(qui ?? {})) out[`qui:${id}`] = s;
  return out;
}

// Vero se almeno una sessione che prima lavorava ora non lavora più, o è sparita.
export function finitoLavoro(prima, ora) {
  for (const [k, s] of Object.entries(prima ?? {})) if (LAVORA.has(s) && !LAVORA.has(ora?.[k])) return true;
  return false;
}

// La vista dei todo ridotta a ciò che la barra usa: i conti per chi agisce (progetti di dati.js) e i
// giorni alla scadenza (revisione di settimana.js). Le note e le storie dei todo restavano in memoria
// per tutta la vita della barra.
export function snella(vista) {
  if (!vista || typeof vista !== "object") return vista;
  const gruppi = (vista.gruppi ?? []).map((g) => ({ tipo: g?.tipo, todo: (g?.todo ?? []).map((t) => ({ progetto: t?.progetto, giorni: t?.giorni })) }));
  return { oggi: vista.oggi, progetti: vista.progetti ?? [], gruppi };
}

// Un passo del controllo: dagli stati di prima e di adesso, dal segno `scritto` (un todo scritto dal
// pannello, shared arturo.scritto) e dalla scadenza già fissata, dice se rileggere subito e la scadenza
// nuova. Un todo scritto dal pannello si rilegge subito; una sessione che finisce fissa la scadenza a
// RITARDO_MS, senza spostarne una già fissata.
export function passo({ prima, ora, scrittoPrima, scritto, scadenza, adesso }) {
  if (scritto !== scrittoPrima) return { leggi: true, scadenza: null };
  let s = scadenza ?? null;
  if (s === null && prima && finitoLavoro(prima, ora)) s = adesso + RITARDO_MS;
  if (s !== null && adesso >= s) return { leggi: true, scadenza: null };
  return { leggi: false, scadenza: s };
}
