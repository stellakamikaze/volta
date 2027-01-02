// La vista Linee dei progetti senza Herdr (#8087): dal JSON di pm/progetti/centro/dati.py ai progetti con il loro ritmo,
// alle sezioni, alle misure e ai punti di ogni linea. Niente import di Herdr: il banco la prova con node, linee.js disegna.

export const GIORNO = 864e5, SETTIMANA = 7 * GIORNO;
export const MESI = ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno", "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"];
// Quanto futuro sta a destra di oggi.
export const AVANTI_GG = 165;
// Dopo quanti giorni senza lavoro un progetto è fermo.
export const FERMO_GG = 14;
export const RITMI = { accelera: "Accelerano", regge: "Tengono il passo", rallenta: "Rallentano", appena: "Si muovono appena", fermo: "Fermi da più di due settimane" };

export const somma = (l) => l.reduce((a, b) => a + b, 0);
export const giorno = (s) => Date.parse(`${String(s).slice(0, 10)}T00:00:00Z`);
export const giorniFa = (s, oggi) => Math.round((giorno(oggi) - giorno(s)) / GIORNO);
export const dataBreve = (s) => { const d = new Date(giorno(s)); return `${d.getUTCDate()} ${MESI[d.getUTCMonth()].slice(0, 3).toLowerCase()}`; };

// Il ritmo: le ultime quattro settimane contro le quattro prima. `lav`: todo chiusi più sessioni, per settimana.
export function ritmo(lav, ultimo, oggi) {
  const ora = somma(lav.slice(-4)), prima = somma(lav.slice(-8, -4)), fermo = ultimo ? giorniFa(ultimo, oggi) : null;
  const passo = fermo === null || fermo > FERMO_GG ? "fermo" : ora < 4 && prima < 8 ? "appena" : ora > prima * 1.3 ? "accelera" : ora < prima * 0.7 ? "rallenta" : "regge";
  return { ora, prima, fermo, passo };
}

const fermoDa = (n) => (n === null ? "Nessun lavoro registrato" : `Fermo da ${n} giorni`);
export const maiuscola = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
// "31/1/2027 (ipotesi)": la data di una tappa com'è scritta nella rotta. Una data che non si legge non si disegna.
function tappa([fatta, quando, testo]) {
  const m = /(\d{1,2})\/(\d{1,2})\/(\d{4})/.exec(String(quando));
  return m ? { fatta: Boolean(fatta), testo, ipotesi: /ipotesi/.test(quando), giorno: `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}` } : null;
}

const todoAperti = (n) => (n === 1 ? "1 todo aperto" : `${n} todo aperti`);
// Un sottoprogetto come un progetto: la sua linea, e dalle righe del contenitore le sue sessioni e i suoi todo.
const dentro = (p, q, l) => ({ ...q, ...l, k: `${p.k}/${q.slug}`, padre: p.k, tappe: [], frase: l.passo === "fermo" ? fermoDa(l.fermo) : todoAperti(q.aperti),
  sess: (p.sess ?? []).filter((s) => s[6] === q.slug), todo: (p.todo ?? []).filter((s) => s[7] === q.slug), sotto: [],
  chiusi_recenti: (p.chiusi_recenti ?? []).filter((s) => s[3] === q.slug), scartati: (p.scartati ?? []).filter((s) => s[3] === q.slug) });

// Il JSON letto, pronto da disegnare; null se non è della versione che questa vista conosce.
export function leggiCentro(testo) {
  const d = JSON.parse(testo ?? "null");
  if (d?.versione !== 1 || !Array.isArray(d.progetti)) return null;
  const linea = (q, scad) => {
    const lav = q.chiusi.map((c, i) => c + (q.sess_sett[i] ?? 0));
    return { lav, ...ritmo(lav, q.ultimo, d.oggi), scaduti: q.scaduti, aperti: q.aperti, scad };
  };
  const progetti = d.progetti.map((p) => {
    const l = linea(p, p.scad);
    return { ...p, ...l, tappe: (p.tappe ?? []).map(tappa).filter(Boolean), segno: p.stato === "va" ? "working" : p.stato === "fermo" ? "idle" : "blocked",
      frase: l.passo === "fermo" ? fermoDa(l.fermo) : maiuscola((p.calcolato ? p.riassunto : p.riga) || todoAperti(p.aperti)),
      sotto: (p.sotto ?? []).map((q) => dentro(p, q, linea(q, p.scad.filter((s) => s[4] === q.slug)))) };
  });
  // i legami, i nomi delle tappe e le file dei reparti e dei temi servono alla mappa Nodi (nodi-logica.js)
  return { oggi: d.oggi, letto: d.letto, dal: d.dal, settimane: d.settimane, progetti, legami: d.legami ?? [], tappe: d.nomi_tappe ?? [], reparti: d.reparti ?? [], temi: d.temi ?? [] };
}

// Il progetto o il sottoprogetto con quella chiave.
export const trova = (centro, k) => (centro?.progetti ?? []).flatMap((p) => [p, ...p.sotto]).find((p) => p.k === k) ?? null;

// Lo slug con cui Arturo lavora su un progetto della vista, o null: cinque commesse non hanno una scheda.
export const slugDi = (p) => (p.padre ? p.slug : p.rinomina ?? p.slug) ?? null;

// Dove può andare un todo: ogni progetto e ogni sottoprogetto, per nome. { k, sotto, nome, dentro }: la chiave è sempre
// quella del progetto, e `sotto` lo slug del sottoprogetto.
export const mete = (centro) => (centro?.progetti ?? []).flatMap((p) => [{ k: p.k, sotto: null, nome: p.nome, dentro: null },
  ...p.sotto.map((q) => ({ k: p.k, sotto: q.slug, nome: q.nome, dentro: p.nome }))]).sort((a, b) => a.nome.localeCompare(b.nome, "it"));

// Le mete da mostrare per ciò che è scritto, senza il posto dove il todo è già.
export function filtraMete(l, testo, qui) {
  const q = String(testo ?? "").trim().toLowerCase();
  return (l ?? []).filter((m) => !(m.k === qui?.k && m.sotto === (qui?.sotto ?? null)) && (!q || [m.nome, m.dentro, m.sotto].some((x) => String(x ?? "").toLowerCase().includes(q))));
}

// Le righe della vista per il filtro `f`: [{ titolo, quanti }] e [{ p }], nell'ordine disegnato. Dentro un ritmo prima chi
// ha lavorato di più. Sotto un progetto in `aperti` ci sono i suoi sottoprogetti. Il filtro cerca anche nei loro nomi, e
// quelli trovati si vedono pure a progetto chiuso.
export function righe(centro, f = "", aperti = new Set()) {
  const q = String(f).trim().toLowerCase(), out = [];
  const trovato = (...nomi) => q && nomi.some((n) => String(n ?? "").toLowerCase().includes(q));
  const ordine = (l) => l.sort((a, b) => b.ora - a.ora || (a.fermo ?? 999) - (b.fermo ?? 999));
  const figli = (p) => (aperti.has(p.k) ? p.sotto : p.sotto.filter((s) => trovato(s.nome, s.slug)));
  for (const [passo, titolo] of Object.entries(RITMI)) {
    const l = ordine((centro?.progetti ?? []).filter((p) => p.passo === passo && (!q || trovato(p.nome, p.slug, ...p.sotto.flatMap((s) => [s.nome, s.slug])))));
    if (l.length) out.push({ titolo, passo, quanti: l.length }, ...l.flatMap((p) => [p, ...ordine([...figli(p)])]).map((p) => ({ p })));
  }
  return out;
}

// Le misure delle colonne per una vista larga `largo`: nome, passato, futuro e, se c'è posto, la frase.
export function misure(largo, centro) {
  const nome = largo < 760 ? 150 : 200, futuro = largo < 760 ? 120 : 170;
  const frase = largo < 900 ? 0 : Math.round(largo * 0.27);
  const sett = Math.max(8, Math.min(44, (largo - nome - futuro - frase - (frase ? 24 : 12)) / centro.settimane));
  const oggi = sett * (centro.settimane - 1) + (sett * (((giorno(centro.oggi) - giorno(centro.dal)) / GIORNO) % 7 + 1)) / 7;
  return { nome, frase, sett, oggi, disegno: Math.round(oggi + futuro), futuro };
}

// Dove cade un giorno: il passato in scala, il futuro con la radice, così le prossime settimane hanno più posto.
export function posto(s, m, centro) {
  const g = giorno(s), oggi = giorno(centro.oggi);
  if (g < oggi) return ((g - giorno(centro.dal)) / SETTIMANA) * m.sett;
  return m.oggi + 12 + Math.sqrt(Math.min(1, (g - oggi) / (AVANTI_GG * GIORNO))) * (m.futuro - 24);
}

// I mesi da scrivere sull'asse: [{ testo, x }]. Nel futuro il nome è corto, e chi non ha posto salta.
export function mesi(m, centro) {
  const out = [], d = new Date(giorno(centro.dal)), fine = giorno(centro.oggi) + AVANTI_GG * GIORNO;
  d.setUTCDate(1); d.setUTCMonth(d.getUTCMonth() + 1);
  for (; d.getTime() <= fine; d.setUTCMonth(d.getUTCMonth() + 1)) {
    const s = d.toISOString().slice(0, 10), dopo = s >= centro.oggi, x = posto(s, m, centro);
    if (dopo ? x < Math.max(m.oggi + 50, (out.at(-1)?.x ?? 0) + 40) : x > m.oggi - 64) continue;
    out.push({ testo: dopo ? MESI[d.getUTCMonth()].slice(0, 3) : MESI[d.getUTCMonth()], x, dopo });
  }
  return out;
}

// La linea di un progetto alta `h`: per ogni settimana [x, mezzo spessore], da sinistra a oggi.
export function spessori(lav, m, h) {
  const pt = lav.map((v, i) => [(i + 0.5) * m.sett, v ? Math.max(1.2, Math.min(h / 2 - 2, Math.sqrt(v) * 1.35)) : 0.6]);
  pt[pt.length - 1][0] = m.oggi;
  return [[0, pt[0][1]], ...pt];
}

// I segni a destra di oggi: le tappe, o le scadenze se il progetto non ha una rotta. Due scadenze vicine sono un segno solo.
export function segni(p, m, centro) {
  const tappe = (p.tappe ?? []).filter((t) => t.giorno >= centro.oggi).map((t) => posto(t.giorno, m, centro));
  const visti = new Set(), scadenze = [];
  if (!tappe.length) for (const s of p.scad ?? []) {
    if (s[0] < centro.oggi) continue;
    const x = posto(s[0], m, centro), k = Math.round(x / 9);
    if (!visti.has(k)) { visti.add(k); scadenze.push(x); }
  }
  return { tappe, scadenze, fine: Math.max(0, ...tappe, ...scadenze), scaduto: p.scaduti > 0 };
}
