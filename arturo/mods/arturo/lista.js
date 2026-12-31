// La lista della sessione davanti nel pannello Da fare (#7778, 23/12/2026). Il pannello mostra i todo del progetto
// aperto (#7699); un report di /monitor, o un elenco di /inizio, ha voci di altri progetti e lì non si vedevano.
// Modulo puro, senza herdr, come fasce.js: lo prova il banco con node (HZ361). Il disegno sta in listaui.js.

import { listaChecklist, vociRipartenza } from "./sessioni.js";

const numeri = (vista) => new Set((vista?.gruppi ?? []).flatMap((g) => g?.todo ?? []).map((t) => t.id));

// La lista ha un todo che la vista del progetto aperto non ha? Solo allora serve leggere i todo di tutti i progetti.
export function mancano(ripartenza, vista) {
  const qui = numeri(vista);
  return vociRipartenza(ripartenza).some((v) => Number.isInteger(v.id) && !qui.has(v.id));
}

// Le voci che il pannello non mostra già, coi numeri della lista: { fonte, titolo, filoni } per testoChecklist, o null.
// `vista`: i todo del progetto aperto. `tutti`: quelli di ogni progetto, da cui la voce prende il suo todo (`todo`),
// o null se non si leggono: allora la voce resta, senza gesti. Un todo che non è più aperto non si mostra.
// `legati`: i todo delle voci alla prima lettura (legaTodi di sessioni.js). `viste`: i numeri già mostrati (#8062). Restano al
// loro posto anche se il todo si chiude o passa al progetto aperto: una riga che sparisce sposta quelle sotto mentre la
// persona le usa.
export function listaFuori(ripartenza, vista, tutti, legati = null, viste = null) {
  const l = listaChecklist(ripartenza, tutti ?? vista, legati);
  if (l?.fonte !== "ripartenza") return null;
  const qui = numeri(vista);
  const resta = (v) => viste?.has(v.n) || !Number.isInteger(v.id) || (!qui.has(v.id) && (!tutti || Boolean(v.todo) || v.cambiato));
  const filoni = l.filoni.map((f) => ({ ...f, voci: f.voci.filter(resta) })).filter((f) => f.voci.length);
  return filoni.length ? { fonte: l.fonte, titolo: ripartenza.titolo || "La lista della sessione", filoni } : null;
}
