// Le schede (21/12/2026): un elenco che Claude prepara e la persona usa nel pannello laterale, con cerca, filtri,
// ordine, selezione e un'azione per riga. Qui solo i calcoli, senza Herdr, così il banco li prova con node; il
// disegno sta in schedaui.js, il file lo scrive volta_scheda.py (che lo controlla: qui si rilegge e basta).
//
// { id, versione, titolo, sotto, colonne: [{ id, nome, tipo: "testo"|"numero", largo, filtro, somma, unita }],
//   azioni?: [{ id, nome, tono }], righe: [{ <colonna>: valore, scelta?, perche?, link? }] }
// Senza azioni è una lista di soli commenti. Il file della sessione tiene più liste (29/12/2026, #7990): in cima l'ultima
// arrivata, le altre in `altre`, dalla più vecchia; `quando` dice l'arrivo.
// Una riga si nomina col suo numero `n`, da 1, nell'ordine del file: ordinare e filtrare non lo cambiano.

export function leggiListe(testo) {
  let base;
  try { base = JSON.parse(testo ?? "null"); } catch { return []; }
  if (!base || typeof base !== "object") return [];
  const { altre, ...ultima } = base;
  return [...(Array.isArray(altre) ? altre : []), ultima]
    .filter((d) => d?.id && d.versione && [d.colonne, d.righe].every((x) => Array.isArray(x) && x.length))
    .map((d) => ({ ...d, azioni: Array.isArray(d.azioni) ? d.azioni : [] }));
}

export const chiaveScheda = (d) => `${d.id}@${d.versione}`;
// Un arrivo: la stessa lista riaperta uguale ha un altro `quando`, e torna davanti.
export const segnoLista = (d) => `${chiaveScheda(d)}|${d.quando ?? ""}`;

const piano = (v) => String(v ?? "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

// Un numero come lo scrive un italiano: 12,5. toLocaleString in QuickJS non conosce le lingue.
export const numero = (v) => (typeof v === "number" ? String(Math.round(v * 10) / 10).replace(".", ",") : String(v ?? ""));

export const valori = (d, col) => [...new Set(d.righe.map((r) => r[col]).filter((v) => v != null && v !== ""))];

// Le righe da mostrare, [{ n, r }]. `vista`: { cerca, filtri: { <colonna>: valore }, ordine, giu, stato }.
// `stato`: l'id di un'azione, o "nessuna" per le righe ancora senza scelta.
export function mostra(d, vista = {}, scelte = {}) {
  const parole = piano(vista.cerca).split(/\s+/).filter(Boolean);
  const l = d.righe.map((r, i) => ({ n: i + 1, r })).filter(({ n, r }) => {
    if (vista.stato && (scelte[n] ?? "nessuna") !== vista.stato) return false;
    if (Object.entries(vista.filtri ?? {}).some(([c, v]) => v != null && r[c] !== v)) return false;
    const testo = piano(d.colonne.map((c) => r[c.id]).join(" "));
    return parole.every((p) => testo.includes(p));
  });
  const col = d.colonne.find((c) => c.id === vista.ordine);
  if (!col) return l;
  const verso = vista.giu ? -1 : 1;
  // una cella vuota resta in fondo nei due versi; a pari valore vale l'ordine del file
  return l.sort((a, b) => {
    const x = a.r[col.id], y = b.r[col.id];
    if (x == null || y == null) return (x == null) - (y == null) || a.n - b.n;
    const p = [piano(x), piano(y)];
    const c = col.tipo === "numero" ? x - y : p[0] < p[1] ? -1 : p[0] > p[1] ? 1 : 0;
    return c * verso || a.n - b.n;
  });
}

// Un clic sulla riga `n`. `sel`: { righe: [n], ancora }. `visti`: i numeri mostrati, nell'ordine a schermo.
// Clic: solo quella. Shift: dall'ancora fin qui, come la persona le vede. Cmd o Ctrl, e la casella: aggiunge o
// toglie. Shift con Cmd, o Shift sulla casella: aggiunge l'intervallo a quelle già scelte.
export function clic(sel, visti, n, { shift = false, piu = false } = {}) {
  const prima = new Set(sel.righe);
  const da = visti.indexOf(sel.ancora), a = visti.indexOf(n);
  if (shift && da >= 0 && a >= 0) {
    const tratto = visti.slice(Math.min(da, a), Math.max(da, a) + 1);
    return { righe: [...(piu ? new Set([...prima, ...tratto]) : tratto)], ancora: sel.ancora };
  }
  if (!piu) return { righe: [n], ancora: n };
  if (!prima.delete(n)) prima.add(n);
  return { righe: [...prima], ancora: n };
}

// La pressione cade sulla casella? `premuto`: l'evento del contenitore, in pixel dello schermo; `largo` e `bordo` sono
// misure del layout. Con la finestra ingrandita i pixel sono di più: lo zoom è la larghezza vera divisa per quella del
// layout (21/12/2026: a 1,4 mezza casella contava come riga, e la seconda spunta toglieva la prima).
export function suCasella(premuto, largo, bordo) {
  const x = premuto?.local_position?.x, w = premuto?.bounds?.width;
  return x != null && x < bordo * (w > 0 && largo > 0 ? w / largo : 1);
}

// Il perché e il link di una riga (29/12/2026, #7987), da mostrare quando è l'unica selezionata; null se non ne ha.
// Il link va a `open`, che lancia anche un file o un'app: passa solo un indirizzo https, come LINK di volta_scheda.py.
const LINK = /^https:\/\/([^\s"'<>\\/?#]+)[^\s"'<>\\]*$/;
export function spiega(d, sel) {
  const r = sel.righe.length === 1 ? d.righe[sel.righe[0] - 1] : null;
  const perche = String(r?.perche ?? "").trim(), sito = LINK.exec(r?.link ?? "")?.[1];
  return perche || sito ? { perche, link: sito ? r.link : null, sito: sito ?? null } : null;
}
export const spiegata = (d) => d.righe.some((r) => r.perche || r.link);
// Le righe di testo del perché più lungo, a `lettere` per riga: il pannello tiene quel posto da subito, così l'elenco
// non si accorcia sotto il puntatore a ogni clic.
export const righePerche = (d, lettere) => Math.ceil(Math.max(0, ...d.righe.map((r) => String(r.perche ?? "").length)) / lettere);

// L'azione sulle righe selezionate; `azione` null toglie la scelta.
export function segna(scelte, righe, azione) {
  const s = { ...scelte };
  for (const n of righe) { if (azione) s[n] = azione; else delete s[n]; }
  return s;
}

// Quello che Claude propone nel campo `scelta` di una riga. Si vede, ma non è una scelta: la scheda si apre senza scelte
// e il messaggio conta solo le righe segnate dalla persona. Prima le due cose erano una sola: sette Sì proposti sono
// arrivati come sette Sì della persona, e una sessione ha pubblicato una pagina mai chiesta (29/12/2026).
export const proposte = (d) => Object.fromEntries(d.righe.map((r, i) => [i + 1, r.scelta])
  .filter(([, a]) => d.azioni.some((x) => x.id === a)));

// Le proposte prese dalla persona col pulsante, fra le righe `visti` che non hanno ancora una scelta.
export const daAccettare = (d, scelte, visti) => Object.fromEntries(Object.entries(proposte(d)).filter(([n]) => !scelte[n] && visti.includes(Number(n))));

// Quante righe e quanto sommano, per la colonna con `somma`. "3 righe · 52,1 GB"
export function peso(d, righe) {
  const col = d.colonne.find((c) => c.somma);
  const tot = col ? righe.reduce((s, n) => s + (Number(d.righe[n - 1]?.[col.id]) || 0), 0) : null;
  return { quante: righe.length, somma: tot === null ? "" : `${numero(tot)}${col.unita ? ` ${col.unita}` : ""}` };
}

const di = (scelte, azione) => Object.keys(scelte).filter((n) => scelte[n] === azione).map(Number).sort((a, b) => a - b);
export const conti = (d, scelte) => d.azioni.map((a) => ({ ...a, righe: di(scelte, a.id), ...peso(d, di(scelte, a.id)) }));

// [1, 2, 3, 7] → "1-3,7"
export function intervalli(l) {
  const f = [];
  for (const n of [...l].sort((a, b) => a - b)) {
    const u = f[f.length - 1];
    if (u && u[1] === n - 1) u[1] = n; else f.push([n, n]);
  }
  return f.map(([a, b]) => (a === b ? `${a}` : `${a}-${b}`)).join(",");
}

// Le note della persona (24/12/2026, #7805): { righe: { [n]: testo }, generale }. `n` null è la nota generale; un testo
// vuoto toglie la nota.
export function annota(note, n, testo) {
  const vuota = !riga(testo);
  if (n == null) return { righe: note?.righe ?? {}, generale: vuota ? "" : testo };
  const righe = { ...note?.righe };
  if (vuota) delete righe[n]; else righe[n] = testo;
  return { righe, generale: note?.generale ?? "" };
}
const riga = (t) => String(t ?? "").replace(/\s+/g, " ").trim();
const corto = (t) => (t.length > 60 ? `${t.slice(0, 59).trim()}…` : t);
export const quanteNote = (note) => Object.keys(note?.righe ?? {}).length + (note?.generale ? 1 : 0);

// Una scheda riscritta con lo stesso id ha un'altra versione e altri numeri di riga (29/12/2026, #7987). Il lascito è ciò
// che la persona ha messo di suo, per nome di riga: le scelte e le note. Un nome
// doppio non dice quale riga è, e resta fuori.
function perNome(d) {
  const m = new Map();
  d.righe.forEach((r, i) => { const k = riga(r[d.colonne[0].id]); m.set(k, m.has(k) ? null : i + 1); });
  return new Map([...m].filter(([, n]) => n));
}
export function lascito(d, scelte, note = {}, mie = []) {
  const l = [...perNome(d)];
  return { versione: d.versione, nomi: l.map(([k]) => k), generale: note.generale ?? "", mie,
    scelte: l.map(([k, n]) => [k, scelte[n]]),
    note: l.filter(([, n]) => note.righe?.[n]).map(([k, n]) => [k, note.righe[n]]) };
}
// Scelte, note e righe della persona per la versione nuova (una riga sua che ora sta nell'elenco non si ripete); null se non c'è niente da portare. Senza una riga in comune è un altro elenco.
export function eredita(d, l) {
  const m = perNome(d);
  if (!l || l.versione === d.versione || !l.nomi.some((k) => m.has(k))) return null;
  const scelte = {}, righe = {};
  for (const [k, a] of l.scelte) {
    if (m.has(k) && d.azioni.some((x) => x.id === a)) scelte[m.get(k)] = a;
  }
  for (const [k, t] of l.note) if (m.has(k)) righe[m.get(k)] = t;
  return { scelte, note: { righe, generale: l.generale }, mie: (l.mie ?? []).filter((x) => !m.has(riga(x))) };
}

// Il tetto del messaggio. Con quello di serie di comandoRiga (400) le note, e anche la coda del messaggio con tre
// azioni, si perdevano. La sonda lo ripete per una sessione in background (TESTO_RISPOSTA_MAX, li lega HZ360).
export const TESTO_SCHEDA_MAX = 3000;

// Il messaggio che arriva alla sessione. I nomi delle righe scelte non ci stanno (la casella ha un tetto): i numeri si
// leggono con `volta_scheda.py nomi`, che rifiuta una versione diversa della scheda. Le note ci sono per intero, col nome
// della loro riga. `mie`: le righe aggiunte dalla persona, che non contano come scelte. Vuoto se non c'è niente di suo.
// Un testo scritto qui sotto: il pannello dice da sé che è arrivato, e un avviso coprirebbe "Manda ad Arturo" (#7990).
export const daScheda = (testo) => /^(Scelte|Note) dalla scheda "/.test(testo);
export function messaggio(d, scelte, note = {}, mie = []) {
  const c = conti(d, scelte).filter((a) => a.quante);
  const righe = Object.entries(note.righe ?? {}).map(([n, t]) => `riga ${n}, ${corto(riga(d.righe[n - 1]?.[d.colonne[0].id]))}: "${riga(t)}"`);
  if (!c.length && !quanteNote(note) && !mie.length) return "";
  const senza = d.righe.length - c.reduce((s, a) => s + a.quante, 0), idee = Object.keys(proposte(d)).filter((n) => !scelte[n]).length;
  return (c.length
    ? `Scelte dalla scheda "${d.titolo}": ${c.map((a) => `${a.nome} ${a.quante}${a.somma ? ` (${a.somma})` : ""}`).join(", ")}, senza scelta ${senza}${idee ? ` (${idee} con la tua proposta, che non ho confermato)` : ""}. `
      + `Leggi i nomi con: python3 ~/.config/herdr-app/mods/arturo/volta_scheda.py nomi ${chiaveScheda(d)} ${c.map((a) => `${a.id}=${intervalli(a.righe)}`).join(" ")} `
    : `Note dalla scheda "${d.titolo}" (${chiaveScheda(d)})${d.azioni.length ? ", nessuna riga scelta" : ""}. `)
    + (mie.length ? `Righe che aggiungo io: ${mie.map((x) => `"${riga(x)}"`).join("; ")}. ` : "")
    + (note.generale ? `Nota generale: "${riga(note.generale)}". ` : "")
    + (righe.length ? `Note sulle righe: ${righe.join("; ")}. ` : "")
    + "La scheda non ha eseguito niente: prima di un'azione che non si annulla mostrami l'elenco coi nomi e aspetta il mio sì.";
}
