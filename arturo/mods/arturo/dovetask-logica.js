// Dove la persona tiene le cose da fare: i conti della domanda di Nuovo progetto (#6982, 26/12/2026). La scelta è una sola per
// persona e la ricorda Arturo (arturo progetti dove). Il disegno sta in dovetaskui.js. Modulo puro, senza herdr.

import { leggiUnione } from "./progetti-logica.js";

// Come DESCRIZIONE_MAX di volta_esempio.py e di bin/dove_task.py di Arturo, che rifiuta una descrizione più lunga.
export const DESCRIZIONE_MAX = 1500;
export const PARTI = ["titolo", "progetto", "scadenza", "stato"];
const MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"];

const testo = (v) => (typeof v === "string" ? v.trim() : "");

// La risposta di `arturo progetti dove --json`: { fonte, scelta, strumento, descrizione }, o null se non si legge.
export function letturaDove(d) {
  if (!d || typeof d !== "object" || !("scelta" in d)) return null;
  return { fonte: testo(d.fonte) || null, scelta: ["computer", "database"].includes(d.scelta) ? d.scelta : null,
    strumento: testo(d.strumento), descrizione: testo(d.descrizione) };
}

// Cosa mostra il dialogo: "fonte" (un database già collegato: solo la riga), "riga" (scelta già fatta), "domanda", o null.
export const vistaDove = (d) => (!d ? null : d.fonte ? "fonte" : d.scelta ? "riga" : "domanda");

// La riga "I todo vanno in", con ciò che manca a un database descritto e non collegato. `collega`: questo Arturo sa collegarlo.
export function rigaDove(d, collega = false) {
  if (d.fonte) return { dove: d.fonte, nota: "" };
  return { dove: "questo computer", nota: d.scelta === "database"
    ? `${nomeStrumento(d.strumento)} non è ancora collegato.${collega ? ' Per collegarlo scrivi ad Arturo "collega il mio database".' : ""}` : "" };
}

// "database" è il nome che dà volta_esempio.py quando la persona non lo dice.
export const nomeStrumento = (s) => (!testo(s) || testo(s).toLowerCase() === "database" ? "Il tuo database" : testo(s));
const inMezzo = (s) => nomeStrumento(s).replace(/^Il tuo/, "il tuo");

// L'ultima riga JSON di volta_esempio.py: { esempio }, { domanda } o { perche }. Una forma diversa è un { perche }.
export function letturaEsempio(r) {
  const d = r?.code === 0 ? leggiUnione(r.stdout) : null;
  const e = d?.esempio;
  if (e && testo(e.campi?.titolo) && Array.isArray(e.task) && e.task.length && e.task.every((x) => testo(x?.titolo))) return { esempio: e };
  if (testo(d?.domanda)) return { domanda: testo(d.domanda) };
  return { perche: testo(d?.perche) || "nessuna risposta" };
}

// La risposta di Arturo a una scelta scritta: { ok, dove } o { ok: false, testo }.
export function letturaSalva(r) {
  const d = leggiUnione(r?.stdout);
  const dove = r?.code === 0 ? letturaDove(d) : null;
  if (dove?.scelta) return { ok: true, dove };
  const no = testo(d?.rifiuto);
  return { ok: false, testo: no ? `${no[0].toUpperCase()}${no.slice(1)}.` : "Arturo non ha salvato dove tieni i todo." };
}

// Gli argomenti dopo `progetti dove`, o null se non c'è niente di nuovo da scrivere. `prima`: la scelta salvata.
// `approvato`: l'esempio di questa descrizione ha avuto il sì. Senza, il database non vale e si salva il computer, con la
// descrizione per la prossima volta. Chi sceglie il computer tiene la descrizione di prima e non manda quella appena scritta.
export function daSalvare({ scelta, descrizione, esempio, approvato, prima }) {
  const scritta = testo(descrizione);
  if (scelta === "database" && approvato && esempio) {
    return ["database", "--descrizione", scritta, "--campi", JSON.stringify(esempio.campi), "--strumento", testo(esempio.strumento), "--json"];
  }
  if (scelta === prima?.scelta && (scelta === "computer" || scritta === prima.descrizione)) return null;
  const tiene = scelta === "database" ? scritta : prima?.descrizione ?? "";
  return ["computer", ...(tiene ? ["--descrizione", tiene] : []), "--json"];
}

// Cosa succede premendo Crea adesso, col database scelto. "" quando non c'è niente da dire.
export function annuncio({ scelta, descrizione, esempio, approvato, prima, collega = false }) {
  if (scelta !== "database") return "";
  if (approvato && esempio && collega) return `Bene. Dopo Crea si apre la sessione che collega ${inMezzo(esempio.strumento)}. Fino ad allora i todo restano su questo computer.`;
  if (approvato && esempio) return `Bene. Finché ${inMezzo(esempio.strumento)} non è collegato, i todo restano su questo computer.`;
  if (prima?.scelta === "database" && testo(descrizione) === prima.descrizione) return "";
  return `Se crei adesso, i todo restano su questo computer${testo(descrizione) ? ". La descrizione resta salvata: la riprendi con Cambia." : "."}`;
}

// A progetto creato, con un database approvato: la barra fa nascere la sessione che lo collega (collegaDatabase di aperture.js).
export const COMANDO_COLLEGA = "arturo.collegadatabase";
// A progetto creato, con la casella della copia privata accesa: la sessione che mostra cosa esce e chiede il sì (copiaGithub).
export const COMANDO_COPIA = "arturo.copiagithub";

// La risposta di `arturo copia --json`: la casella si offre solo a chi può avere la copia e non ce l'ha già.
export const offreCopia = (d) => d?.possibile === true && d.accesa === false;

// "2026-12-31" → "31 dicembre", o "" se non è una data.
export function giorno(iso) {
  const m = /^\d{4}-(\d\d)-(\d\d)$/.exec(String(iso ?? ""));
  return m && MESI[Number(m[1]) - 1] ? `${Number(m[2])} ${MESI[Number(m[1]) - 1]}` : "";
}

// Un todo inventato com'è a schermo: il titolo col suo campo, e sotto le altre parti, ognuna dopo il nome del suo campo.
export function vistaTodo(x, campi) {
  const parti = PARTI.slice(1).filter((p) => testo(campi?.[p]) && testo(x?.[p]))
    .map((p) => ({ campo: testo(campi[p]), valore: p === "scadenza" ? giorno(x[p]) || testo(x[p]) : testo(x[p]) }));
  return { titolo: testo(x?.titolo), campo: testo(campi?.titolo), parti };
}

// Le parti che la descrizione non nomina: "Nella descrizione non trovo la scadenza e lo stato. Se ci sono, aggiungili."
export function mancano(campi) {
  const nomi = { progetto: "il progetto", scadenza: "la scadenza", stato: "lo stato" };
  const l = PARTI.slice(1).filter((p) => !testo(campi?.[p])).map((p) => nomi[p]);
  if (!l.length) return "";
  if (l.length === 1) return `Nella descrizione non trovo ${l[0]}. Se c'è, aggiungi${l[0].startsWith("la ") ? "la" : "lo"}.`;
  return `Nella descrizione non trovo ${l.slice(0, -1).join(", ")} e ${l[l.length - 1]}. Se ci sono, aggiungili.`;
}
