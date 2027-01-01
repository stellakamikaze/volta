// I Rami di un progetto senza Herdr (#8087): dalle sessioni e dai todo di un progetto letto da linee-logica.js alle
// coordinate del disegno. Al centro il lavoro generale, sopra e sotto un ramo per filone o sottoprogetto, in fondo i todo
// chiusi per settimana. Niente import di Herdr: il banco lo prova con node, rami.js disegna.

import { GIORNO, MESI, SETTIMANA, dataBreve, giorniFa, giorno, maiuscola, slugDi, somma } from "./linee-logica.js";

// Un ramo è vivo se ha lavorato in questi giorni: arriva fino a oggi. Uno spento rientra sulla linea centrale.
export const VIVO_GG = 14;
const BARRE = 34, PIEDE = 26, PASSO = 46, PASSO_MAX = 74, TESTA = 26, LETTERA = 6.9, VICINI = 9, NOME_MAX = 34;

// "Due-monti" e "due monti" sono lo stesso filone.
const chiave = (s) => String(s ?? "").trim().toLowerCase().replace(/[-_\s]+/g, " ");
const tronca = (s, n) => (s.length > n ? `${s.slice(0, s.lastIndexOf(" ", n) > 0 ? s.lastIndexOf(" ", n) : n)}…` : s);
// Un testo tagliato a metà parola da chi ha scritto i dati finisce sull'ultima parola intera.
const intera = (s) => (!s || /[.!?:;…)"]$/.test(s) ? s ?? "" : s.length < 200 ? s : tronca(s, s.length - 1));
const plurale = (n, uno, tanti) => `${n} ${n === 1 ? uno : tanti}`;
// L'istante di una sessione: [giorno, "10:35", …].
const istante = ([g, ora]) => giorno(g) + (Number(String(ora).slice(0, 2)) * 60 + Number(String(ora).slice(3, 5)) || 0) * 6e4;

export const quando = (s, oggi) => { const g = giorniFa(s, oggi); return g <= 0 ? "oggi" : g === 1 ? "ieri" : `${g} giorni fa`; };

// I filoni di un progetto: { tronco, rami, minori }, ognuno con gli indici delle sue sessioni. Le sessioni di un
// sottoprogetto fanno un ramo solo, col suo nome. Il tronco è il filone che si chiama come il progetto, o il più lungo.
// Al più `posti` rami: prima i sottoprogetti, poi chi è vivo, poi chi ha più sessioni. Gli altri stanno sul tronco.
export function filoni(p, oggi, posti) {
  const nomi = Object.fromEntries((p.sotto ?? []).map((s) => [s.slug, s]));
  const per = new Map();
  p.sess.forEach((s, i) => {
    const q = nomi[s[6]], k = q ? `/${q.slug}` : chiave(s[2]);
    if (!per.has(k)) per.set(k, { k, nome: q ? q.nome : maiuscola(String(s[2] ?? "").trim().replace(/[-_\s]+/g, " ")), sotto: q?.k ?? null, sess: [] });
    per.get(k).sess.push(i);
  });
  const tutti = [...per.values()], liberi = tutti.filter((f) => !f.sotto);
  const suo = liberi.filter((f) => f.k.replace(/ /g, "-") === p.slug);
  const tronco = suo.length ? suo : liberi.sort((a, b) => b.sess.length - a.sess.length).slice(0, 1);
  const viva = (f) => giorniFa(p.sess[f.sess.at(-1)][0], oggi) <= VIVO_GG;
  const altri = tutti.filter((f) => !tronco.includes(f)).map((f) => ({ ...f, viva: viva(f) }))
    .sort((a, b) => Boolean(b.sotto) - Boolean(a.sotto) || b.viva - a.viva || b.sess.length - a.sess.length);
  return { tronco: [...tronco, ...altri.slice(posti)].flatMap((f) => f.sess).sort((a, b) => a - b), nomeTronco: tronco[0]?.nome ?? null,
    rami: altri.slice(0, posti).sort((a, b) => a.sess[0] - b.sess[0]), minori: Math.max(0, altri.length - posti) };
}

// Due sessioni troppo vicine per cliccarle una per una sono un punto solo: { x, i, n }, con `i` la più recente.
function punti(sess, x) {
  const out = [];
  for (const i of sess) {
    const q = x(i), u = out.at(-1);
    if (u && q - u.da < VICINI) Object.assign(u, { x: (u.da + q) / 2, i, n: u.n + 1, sess: [...u.sess, i] });
    else out.push({ x: q, da: q, i, n: 1, sess: [i] });
  }
  return out;
}

// Il disegno in un riquadro largo W e alto H: null se non c'è posto.
export function disegno(p, centro, W, H) {
  if (!(W > 200 && H > 180)) return null;
  const oggi = giorno(centro.oggi) + GIORNO, dal = giorno(centro.dal);
  const suolo = H - PIEDE, sotto = suolo - BARRE - 22, cy = Math.round(sotto / 2) + 4, xo = W - 14, x0 = 6;
  // la scala parte dalla prima sessione, ma mostra sempre almeno quattro settimane
  const ini = p.sess.length ? Math.max(dal, Math.min(giorno(p.sess[0][0]), oggi - 28 * GIORNO)) : dal;
  const xt = (ms) => x0 + 10 + Math.max(0, Math.min(1, (ms - ini) / (oggi - ini))) * (xo - x0 - 34);
  const xs = (i) => xt(istante(p.sess[i]));
  const posti = Math.max(1, Math.floor((cy - TESTA) / PASSO)) * 2;
  const f = filoni(p, centro.oggi, posti), passo = Math.min(PASSO_MAX, (cy - TESTA) / Math.max(1, Math.ceil(f.rami.length / 2)));
  const rami = f.rami.map((r, i) => {
    // il primo nato sta più lontano dal centro: gli altri nascono dentro, e le curve non si incrociano
    const y = cy + (i % 2 ? 1 : -1) * passo * (Math.floor((f.rami.length - 1 - i) / 2) + 1);
    const a = xs(r.sess[0]), b = Math.max(a, xs(r.sess.at(-1))), fine = r.viva ? xo : Math.min(xo, b + 22);
    const testo = tronca(r.nome, NOME_MAX), largo = (testo.length + String(r.sess.length).length + 1) * LETTERA + 8, destra = a + largo > xo - 30;
    return { ...r, y, da: Math.max(x0, a - 22), a, b: r.viva ? Math.max(a, Math.min(b, xo - 26)) : b, fine, testo, largo,
      nomeX: destra ? Math.max(0, Math.min(b + 4, xo - 30) - largo) : Math.max(0, a - 4), punti: punti(r.sess, xs) };
  });
  const massimo = Math.sqrt(Math.max(9, ...p.chiusi)), barre = [];
  p.chiusi.forEach((n, i) => {
    const a = Math.max(x0, xt(dal + i * SETTIMANA)), b = Math.min(xo, xt(dal + (i + 1) * SETTIMANA));
    if (dal + (i + 1) * SETTIMANA > ini && b - a >= 3) barre.push({ x: a, w: b - a - 2, h: n ? Math.max(2, (Math.sqrt(n) / massimo) * BARRE) : 1 });
  });
  const mesi = [], chiusi = plurale(somma(p.chiusi), "todo chiuso", "todo chiusi");
  for (const d = new Date(dal); d.getTime() < oggi; d.setUTCMonth(d.getUTCMonth() + 1, 1)) {
    const x = xt(d.getTime());
    if (d.getUTCDate() === 1 && d.getTime() >= ini && x < xo - chiusi.length * LETTERA - 70) mesi.push({ testo: MESI[d.getUTCMonth()], x });
  }
  const generale = !p.sess.length ? "Nessuna sessione salvata in queste settimane"
    : f.minori ? `Sulla linea centrale ${f.nomeTronco ? "il lavoro generale e " : ""}${plurale(f.minori, "filone minore", "filoni minori")}` : rami.length ? "Sulla linea centrale il lavoro generale" : "";
  return { W, H, x0, xo, cy, suolo, sotto, rami, tronco: punti(f.tronco, xs), barre, mesi, chiusi, generale };
}

// Una sessione da leggere: titolo, quando, cosa è stato fatto in tre righe larghe `largo` al più, e il passo dopo.
export function lettura(p, i, oggi, largo) {
  const s = p.sess[i];
  if (!s) return null;
  return { titolo: maiuscola(String(s[2] ?? "")), quando: `${dataBreve(s[0])}, ${quando(s[0], oggi)}`,
    testo: tronca(intera(s[3]), Math.max(80, Math.floor((largo / LETTERA) * 2.7))) || "Il riassunto non è qui: si tengono quelli delle ultime trenta sessioni del progetto.", poi: intera(s[4]) };
}

// I todo nell'ordine in cui servono: scaduti e con una scadenza, poi la settimana, poi il resto. [id, titolo, chi, scadenza, …, quando, sottoprogetto]
const CHI = { claude: "lo fa Arturo", tu: "tocca a te", decidi: "decidi tu" };
const STATO = { Bloccato: "fermo", "In corso": "in corso" };
export function todoDi(p, oggi) {
  const peso = (x) => (x[3] ? 0 : /^(oggi|settimana)$/i.test(x[6] ?? "") ? 1 : 2);
  return [...(p.todo ?? [])].sort((a, b) => peso(a) - peso(b) || String(a[3] ?? "").localeCompare(String(b[3] ?? ""))).map((x) => {
    const scaduto = Boolean(x[3]) && x[3] < oggi;
    // `chi`, `quando` e `stato` con le parole di azioni.js; `centro`: la fonte sa anche rinominare, spostare e cambiare data
    return { id: Number(x[0]), titolo: x[1], chi: x[2] === "claude" ? "io" : x[2], scaduto, scadenza: x[3] ?? null, stato: STATO[x[4]] ?? "da fare",
      priorita: String(x[5] ?? "").toLowerCase(), quando: /^(oggi|settimana)$/i.test(x[6] ?? "") ? x[6].toLowerCase() : "più avanti",
      sotto: x[7] ?? null, k: p.padre ?? p.k, slug: x[7] ?? slugDi(p), centro: true,
      nota: [STATO[x[4]] ? maiuscola(STATO[x[4]]) : "", x[3] ? `${scaduto ? "scaduto il " : "entro il "}${dataBreve(x[3])}` : "", CHI[x[2]] ?? ""].filter(Boolean).join(" · ") };
  });
}

// I todo chiusi da poco, fatti e scartati, dal più recente: si possono riaprire.
export function chiusiDi(p) {
  const voce = (come) => ([g, id, titolo]) => ({ id: Number(id), titolo, giorno: g, nota: `${come} il ${dataBreve(g)}` });
  return [...(p.chiusi_recenti ?? []).map(voce("fatto")), ...(p.scartati ?? []).map(voce("scartato"))].sort((a, b) => b.giorno.localeCompare(a.giorno) || b.id - a.id);
}

// Il risultato scritto nella rotta: "testo · entro 31/5/2027 (ipotesi)".
export function risultato(p) {
  const [testo, entro] = String(p.risultato ?? "").split(" · ");
  return testo ? { testo: maiuscola(testo), entro: entro ?? "" } : null;
}
