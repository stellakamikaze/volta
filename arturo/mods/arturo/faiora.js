// "Fai ora" su una riga della checklist (#7992, 29/12/2026). Richiesta: "vorrei clicca su task 'entra in fattura in cloud'
// e far partire un subagente in questa sessione per svolgere quel compito". Un clic manda subito alla sessione quella
// sola voce, da affidare a un subagente in background; il resto del pannello non si muove.
// Modulo puro, senza herdr, come lista.js: lo prova il banco con node (HZ729). Il disegno sta in checklist.js e in listaui.js, l'esito
// lo segna rispondiCoda di giudice.js, che gira nella barra: il dialogo può chiudersi prima della risposta.
//
// `partite` (shared arturo.checklist.partite): { [sessionId]: [{ quando, chiave, rip, n, id, voce, titolo, testo, stato, errore? }] }
//
//   clic ──> viaggio ──> partita   la sessione ha il messaggio: il pulsante lascia il posto all'ora
//               ├──────> errore    non è arrivato, o è troppo lungo: la riga dice perché, il pulsante resta
//               └──────> (niente)  oltre `tetto`: non si sa, la riga lo dice, il pulsante resta

import { TESTO_CHECKLIST_MAX } from "./sessioni.js";

// Dopo mezza giornata una voce ancora aperta si può rimandare: il subagente di stamattina ha finito da un pezzo.
export const PARTITA_VALE = 12 * 3600 * 1000;

// L'ora di un invio, come la dice la riga: "Partita alle 10:05".
export const alle = (ms) => { const d = new Date(ms); return [d.getHours(), d.getMinutes()].map((x) => String(x).padStart(2, "0")).join(":"); };

const pulito = (x) => String(x ?? "").replace(/\s+/g, " ").trim();
const vive = (righe, ora) => (Array.isArray(righe) ? righe : []).filter((r) => r && ora - r.quando < PARTITA_VALE);

// Il messaggio alla sessione. Il codice manca se la voce non ne ha, o se il suo numero ora è di un altro todo (`cambiato`
// di listaChecklist). I freni sono scritti qui perché un subagente parte senza la conversazione.
export function testoFaiOra(v, nota = "") {
  const n = pulito(nota);
  return [
    `Fai ora la voce ${v.n} della lista: "${pulito(v.testo)}"${Number.isInteger(v.id) && !v.cambiato ? ` (todo #${v.id})` : ""}.`,
    ...(n ? [`Nota: ${n}${/[.!?…]$/.test(n) ? "" : "."}`] : []),
    "Affida solo questa voce a un subagente in background, in questa sessione: intanto io scrivo d'altro. Le altre voci non partono.",
    "Invii, pagamenti, cancellazioni e pubblicazioni: preparali e aspetta il mio sì. Password e codici li metto io: se servono, fermati e dimmelo.",
    "Passa queste regole al subagente, e quando ha finito dimmi l'esito.",
  ].join(" ");
}

// La riga di `partite` che parla della voce `v` della lista `l` (idLista di checklist.js: fonte, quando). Con la
// ripartenza vale lo stesso elenco e lo stesso numero; un /inizio nuovo riparte da capo. Coi todo del progetto i numeri
// cambiano a ogni rilettura e vale l'ID, se il titolo è ancora quello (#7885): il numero può essere passato a un altro.
function suaDi(righe, l, v) {
  if (l?.fonte !== "progetto") return righe.find((r) => r.rip !== null && r.rip === (l?.quando ?? null) && r.n === v.n) ?? null;
  return righe.find((r) => Number.isInteger(v.id) && r.id === v.id && (r.titolo === null || r.titolo === v.testo)) ?? null;
}

// Lo stato di una voce: null, { stato: "viaggio" | "partita" | "errore", quando, errore? }.
export function statoFaiOra(partite, sid, l, v, tetto, ora = Date.now()) {
  return comeVa(suaDi(vive(partite?.[sid], ora), l, v), tetto, ora);
}

// Lo stesso per la voce partita all'ora `quando`, senza cercarla fra le righe a schermo: cambiando progetto può non esserci
// più, e chi l'ha mandata deve sapere lo stesso com'è andata (#8067).
export const esitoPartita = (partite, sid, quando, tetto, ora = Date.now()) =>
  comeVa(vive(partite?.[sid], ora).find((r) => r.quando === quando) ?? null, tetto, ora);

function comeVa(r, tetto, ora) {
  if (!r) return null;
  if (r.stato === "viaggio" && ora - r.quando >= tetto) {
    return { stato: "errore", quando: r.quando, errore: "Non so se è arrivata: guarda nella sessione prima di riprovare." };
  }
  return { stato: r.stato, quando: r.quando, ...(r.errore ? { errore: r.errore } : {}) };
}

// La voce della sessione ancora in viaggio, o null. Ne parte una per volta: due messaggi insieme si mescolerebbero nella
// stessa casella, e a una sessione in background il secondo fermerebbe il turno del primo.
export const inViaggio = (partite, sid, tetto, ora = Date.now()) =>
  vive(partite?.[sid], ora).find((r) => r.stato === "viaggio" && ora - r.quando < tetto) ?? null;

// La bozza di "Manda" ancora in viaggio verso la sessione, o null (#8067). Finché c'è non parte altro, dalla lista di Da
// fare come dalla checklist: la bozza è una per sessione, e la seconda copriva l'errore della prima, che perdeva le note.
export function bozzaInViaggio(bozze, sid, tetto, ora = Date.now()) {
  const b = bozze?.[sid];
  return b && !b.errore && ora - b.quando < tetto ? b : null;
}
export const OCCUPATA = "Un altro messaggio sta arrivando a questa sessione. Scelte e note restano qui.";

// Il clic: la voce passa in viaggio, o in errore se il messaggio è troppo lungo. Torna { partite, testo }, con testo ""
// se non c'è niente da mandare. `s`: { sessionId, chiave }. `muta`: vedi esitoMuto.
export function parteFaiOra(partite, s, l, v, nota, ora = Date.now(), muta = false) {
  const testo = testoFaiOra(v, nota);
  const troppo = testo.length > TESTO_CHECKLIST_MAX;
  const altre = Object.fromEntries(Object.entries(partite ?? {}).map(([k, x]) => [k, vive(x, ora)]).filter(([, x]) => x.length));
  const mie = altre[s.sessionId] ?? [];
  const prima = suaDi(mie, l, v);
  const riga = { quando: ora, chiave: s.chiave, rip: l?.fonte === "progetto" ? null : l?.quando ?? null, n: v.n,
    id: Number.isInteger(v.id) && !v.cambiato ? v.id : null, voce: pulito(v.testo), titolo: l?.fonte === "progetto" ? v.testo : null, testo: troppo ? "" : testo, ...(muta ? { muta } : {}),
    ...(troppo ? { stato: "errore", errore: `Non è partita: il messaggio ha ${testo.length} caratteri su ${TESTO_CHECKLIST_MAX}. Accorcia la nota.` } : { stato: "viaggio" }) };
  return { partite: { ...altre, [s.sessionId]: [...mie.filter((r) => r !== prima), riga] }, testo: troppo ? "" : testo };
}

// Vero se il messaggio `testo` l'ha mandato la lista di Da fare (`muta`, su una partita o sulla bozza di "Manda"): che è
// arrivato lo dice la riga, e un avviso coprirebbe "Manda" per sei secondi (#8062). Dal dialogo l'avviso serve ancora, e
// serve se quando arriva la persona non ha la lista davanti (listaInVista di listaui.js, #8067).
export const esitoMuto = (partite, bozze, sid, testo) => [...(partite?.[sid] ?? []), bozze?.[sid]]
  .some((r) => r?.muta && String(r.testo ?? "").trim() === String(testo ?? "").trim());

// La risposta di rispondiCoda: { chiave, testo, ok, errore }. Vale per la voce in viaggio con quel testo; ogni altro
// messaggio (Manda, una carta del Direttore, una scheda) passa di lì e non la tocca. Torna { partite, riga }, o null.
export function dopoFaiOra(partite, esito) {
  const testo = String(esito?.testo ?? "").trim();
  for (const [sid, righe] of Object.entries(partite ?? {})) {
    const i = (Array.isArray(righe) ? righe : []).findIndex((r) => r?.stato === "viaggio" && r.chiave === esito?.chiave && r.testo === testo);
    if (i < 0) continue;
    // il testo serviva a riconoscere la risposta: dopo non resta in giro
    const r = esito.ok ? { ...righe[i], testo: "", stato: "partita" }
      : { ...righe[i], testo: "", stato: "errore", errore: `Non è arrivata: ${String(esito.errore || "la sessione non ha risposto").slice(0, 200).replace(/[.\s]+$/, "")}.` };
    return { partite: { ...partite, [sid]: righe.map((x, j) => (j === i ? r : x)) }, riga: r };
  }
  return null;
}
