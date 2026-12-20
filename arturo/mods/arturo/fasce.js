// Le fasce di tempo del pannello Da fare (#7626, 17/12/2026): cosa si vede subito e cosa sta piegato sotto
// "Più avanti". Prima le voci rimandate stavano in mezzo a quelle di oggi, e il conto del gruppo le sommava.
// Modulo puro, senza herdr, come partenza.js: lo prova il banco con node (HZ356).

// Le fasce in vista, nell'ordine del pannello. "poi" (Più avanti) sta piegata in fondo al gruppo.
export const FASCE = [["ritardo", "In ritardo"], ["oggi", "Oggi"], ["settimana", "Questa settimana"]];
// Una voce rimandata che scade entro questi giorni torna in vista: piegata, la scadenza arriverebbe senza avviso.
const PRESTO = 7;
// Fino a tante voci rimandate il gruppo le mostra senza piegarle.
export const POI_APERTE = 3;
// Quante voci di "Ci pensa Claude" si vedono prima di "Mostra le altre".
export const IO_MAX = 10;
// Nel Direttore, coi todo di tutti i progetti, ogni gruppo parte da IO_MAX voci e ne aggiunge tante per clic.
export const ALTRE = 40;

const PRIORITA = { alta: 0, media: 1, bassa: 2 };
const giorni = (t) => (typeof t?.giorni === "number" ? t.giorni : null);

// La fascia di una voce. La scadenza vince su `quando`; una voce in corso è di oggi, così un todo rimandato e
// appena dato a Claude resta in vista. Senza `quando` la voce sta nella settimana: mai nascosta per un dato che manca.
export function fascia(t) {
  const g = giorni(t);
  if (g !== null && g < 0) return "ritardo";
  if (g === 0 || t?.quando === "oggi" || t?.stato === "in corso") return "oggi";
  return t?.quando === "più avanti" && (g === null || g > PRESTO) ? "poi" : "settimana";
}

// Prima le voci in corso, poi la scadenza più vicina, poi la priorità; a parità resta l'ordine di Arturo.
export function ordina(lista) {
  const peso = (t) => [t.stato === "in corso" ? 0 : 1, giorni(t) ?? Infinity, PRIORITA[t.priorita] ?? 1];
  return (lista ?? []).map((t, i) => [...peso(t), i, t]).sort((a, b) => {
    for (let k = 0; k < 4; k++) if (a[k] !== b[k]) return a[k] < b[k] ? -1 : 1;
    return 0;
  }).map((x) => x[4]);
}

// Le voci di un gruppo divise per fascia: { ritardo, oggi, settimana, poi }. Il conto si tiene per elenco: il
// pannello ridisegna a ogni passaggio del puntatore, e nel Direttore le voci sono più di mille.
const divise = new WeakMap();
export function dividi(lista) {
  if (!lista) return dividi([]);
  if (!divise.has(lista)) divise.set(lista, spartisci(lista));
  return divise.get(lista);
}

function spartisci(lista) {
  const out = { ritardo: [], oggi: [], settimana: [], poi: [] };
  for (const t of ordina(lista)) out[fascia(t)].push(t);
  return out;
}

// I conti di un gruppo: `vista` le voci non rimandate, `ritardo` e `poi`. Le spuntate (`fatti`) non contano.
export function conti(lista, fatti = new Set()) {
  const d = dividi(lista);
  const n = (f) => d[f].filter((t) => !fatti.has(t.id)).length;
  const [ritardo, oggi, settimana, poi] = [n("ritardo"), n("oggi"), n("settimana"), n("poi")];
  return { ritardo, oggi, settimana, poi, vista: ritardo + oggi + settimana };
}

// Il conto accanto al nome del gruppo. Un gruppo chiuso dice anche i ritardi, che non si vedono.
export function contoGruppo(lista, fatti, aperto) {
  const c = conti(lista, fatti);
  const n = c.vista || !c.poi ? String(c.vista) : aperto ? "" : `${c.poi} più avanti`;
  return c.ritardo && !aperto ? `${c.ritardo} in ritardo · ${n}` : n;
}

// La riga sotto il nome del progetto: quante voci aspettano la persona (gesti e decisioni), per fascia.
// null se non ce ne sono. Ogni pezzo ha spazi che non vanno a capo: "34 più avanti" resta intero.
export function riassunto(vista, fatti = new Set()) {
  const c = { ritardo: 0, oggi: 0, settimana: 0, poi: 0 };
  for (const g of vista?.gruppi ?? []) {
    if (g.tipo !== "tu" && g.tipo !== "decidi") continue;
    const suoi = conti(g.todo, fatti);
    for (const f of Object.keys(c)) c[f] += suoi[f];
  }
  const pezzi = [[c.ritardo, "in ritardo"], [c.oggi, "oggi"], [c.settimana, "questa settimana"], [c.poi, "più avanti"]]
    .filter(([n]) => n > 0).map(([n, cosa]) => `${n} ${cosa}`.replaceAll(" ", "\u00a0"));
  return pezzi.length ? `Per te: ${pezzi.join(" · ")}` : null;
}
