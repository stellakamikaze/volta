// Cerca doppioni (#6188): il dialogo mostra le coppie di progetti che sono probabilmente lo stesso progetto.
// Dal 23/11/2026 (revisione, passo 9c) il calcolo non sta più qui: lo fa `arturo progetti doppioni --json
// --scartate FILE` (bin/doppioni.py di Arturo, coi suoi banchi), e dati.js lo chiama con cercaDoppioni().
// Qui restano le funzioni pure sulle coppie che il dialogo e la barra usano. Niente Herdr e niente import: il
// banco le prova con node. Il dialogo sta in doppioniui.js, l'unione in unisci.js.
//
// Una coppia è { chiave, perdente, vincitore, forza, motivo, perche }, come la dà Arturo.

// La chiave di una coppia, uguale nei due versi: gli slug non hanno la barra dritta. È la stessa di
// chiave_coppia di bin/doppioni.py.
export const chiaveCoppia = (a, b) => [String(a ?? ""), String(b ?? "")].sort().join("|");

// I motivi di una coppia li scrive Arturo (doppioni.py), con le sue parole: a schermo diventano quelle di Volta (#6928).
export const aParole = (t) => String(t ?? "").replace(/l'handoff più recente/g, "gli appunti più recenti").replace(/\bhandoff\b/g, "appunti")
  .replace(/\bfiloni\b(?! di)/g, "filoni di lavoro");

// La stessa coppia al contrario: lo sceglie la persona col pulsante, e allora il perché non è più quello di Volta.
export const alContrario = (c) => ({ ...c, perdente: c.vincitore, vincitore: c.perdente, perche: null });

// Unisci dalla riga di Cerca doppioni (21/11/2026): prima il conto di Arturo (--prova), poi l'unione vera.
// dopoProva legge il conto: si parte solo se Arturo lo dà per buono e la fonte dei task risponde, altrimenti
// la riga dice perché. `vista` è quella di vistaUnione (progetti-logica.js).
export function dopoProva(vista) {
  if (vista?.stato === "anteprima" && vista.pronta) return { vai: true, testo: "" };
  // già unito, per esempio da un'altra finestra: non è un errore, la riga lo dice come fatto (#6314)
  if (vista?.stato === "gia") return { vai: false, gia: true, testo: "" };
  // un errore che Arturo sa riparare (una scheda rotta, un collegamento) si vede già nel conto: il clic su Unisci
  // va lo stesso alla barra, che riprova, trova lo stesso errore prima di scrivere e fa nascere la riparazione
  if (vista?.stato === "rifiuto" && vista.tipo === "riparabile") return { vai: true, testo: "" };
  if (vista?.stato === "anteprima") return { vai: false, testo: "I todo adesso non si leggono: l'unione aspetta. Riprova fra poco." };
  return { vai: false, testo: String(vista?.testo || "Arturo non ha detto perché.") };
}

// L'esito dell'unione vera, che la barra scrive in shared arturo.unione. `da` è l'istante del clic: un'unione
// più vecchia non è questa. null finché la barra non ha scritto niente di nuovo. `rifiuto` è shared
// arturo.unione.rifiuto: la barra ha rifiutato quella `coppia` prima di cominciare, e allora non scrive altro (#6290).
// `ora` (rev-5/12, rilievo 7): una barra che tace, o resta su "corso", oltre UNIONE_MUTA_MS dall'ultima parola
// dà l'errore, così la riga non resta in corso per sempre e gli altri Unisci tornano. Il comando si può perdere
// (la barra si ricarica prima di scrivere).
export function dopoUnione(u, da, rifiuto = null, coppia = null, ora = null) {
  const suo = Boolean(rifiuto) && rifiuto.quando >= da && (!coppia || (rifiuto.perdente === coppia.perdente && rifiuto.vincitore === coppia.vincitore));
  if (suo && rifiuto.gia) return { stato: "gia", testo: "", backup: null, quando: rifiuto.quando };
  if (suo) return { stato: "errore", testo: String(rifiuto.testo || "La barra ha rifiutato l'unione."), backup: null, quando: rifiuto.quando };
  if (!u || !(u.quando >= da)) return muta(ora, da);
  if (u.stato === "corso") return muta(ora, u.quando) ?? { stato: "corso", testo: "", backup: null };
  if (u.stato === "fatto") return { stato: "fatto", testo: "", backup: u.vista?.backup ?? null, quando: u.quando };
  // #6314: "gia" era già unito; "ripara" è nata la sessione di Arturo che ripara l'errore e rifà l'unione
  if (u.stato === "gia") return { stato: "gia", testo: "", backup: null, quando: u.quando };
  if (u.stato === "ripara") return { stato: "ripara", testo: String(u.vista?.testo || ""), backup: u.vista?.backup ?? null, quando: u.quando };
  return { stato: "errore", testo: String(u.vista?.testo || "La barra non ha detto com'è andata."), backup: null, quando: u.quando };
}

// Il tetto di una barra muta: due volte UNIONE_MS di progetti-logica.js (420 s), più di una riprova (UNIONE_RIPROVA_MS
// più un'altra unione) dopo l'ultimo "corso" scritto. Qui un numero: doppioni.js non importa niente.
const UNIONE_MUTA_MS = 2 * 420000;
const muta = (ora, da) => (ora != null && ora - da >= UNIONE_MUTA_MS
  ? { stato: "errore", testo: "La barra non ha risposto: guarda nell'elenco dei progetti.", backup: null } : null);

// Una riga con l'unione in corso non si tocca, e mentre una gira le altre aspettano: Arturo ne fa una alla volta.
export const unioneInCorso = (unioni) => Object.values(unioni ?? {}).some((x) => x?.stato === "controllo" || x?.stato === "corso");
