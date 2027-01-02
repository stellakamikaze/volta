// La mappa dei progetti senza Herdr (#8097, in ordine dal #8103): dai progetti di linee-logica.js ai nodi col loro calore, ai
// filtri, all'ordine dentro ogni gruppo, alle colonne e al dettaglio. Niente import di Herdr: il banco la prova con node, nodi.js disegna.

import { dataBreve, giorniFa, maiuscola, somma } from "./linee-logica.js";

// Dopo quanti giorni senza un passo un progetto con una fine, se il passo è della persona, aspetta lei.
export const FERMO_MESE = 30;
// I gradi di calore, dal freddo al caldo: fino a quanti giorni dall'ultimo passo.
export const GRADI = [Infinity, 60, 30, 14, 7];
// Il corpo dei nomi e quello dei titoli dei gruppi.
export const CORPO = 13.5, CORPO_GRUPPO = 16;
export const DETTAGLIO = 196, DETTAGLIO_STRETTO = 250, LARGO_TRE = 820;
// Le colonne: quanto è alta una riga e il titolo di un gruppo, lo spazio sotto, quello fra due colonne, e quanto è larga una colonna.
export const RIGA = 22;
const TITOLO = 30, SOTTO = 14, FRA = 34, LARGA_MIN = 200, LARGA_MAX = 340, COLONNE = 4, PASSI_MAX = 3000;
// Dalla colonna al centro del cerchio, e quanto rientra un sottoprogetto.
export const TRONCO = 10, RIENTRO = 20;
// Il corpo delle pastiglie, per contare le righe che fanno.
const CORPO_PASTIGLIA = 12.5;

// Larghezza dei caratteri in centesimi del corpo, Atkinson Hyperlegible Next SemiBold: il kit dei mod non misura un testo.
// Un carattere che manca vale quanto i più larghi comuni.
const LARGHEZZE = {};
for (const [n, l] of [[20, "'"], [25, "|"], [26, ",.:;j’"], [28, "`·"], [29, "iì"], [30, "!"], [31, " l"], [33, "()"], [34, "["], [35, "]f"], [36, "t"], [37, "\"-r{}"], [40, "_"], [42, "IÌ"],
  [43, "/1\\"], [49, "*"], [50, "syz"], [51, "cvç"], [53, "7?x"], [54, "k"], [55, "JLa~à"], [56, "euèéù"], [57, "2<>Fhnoò"], [58, "9^"], [59, "EbdgpÈÉ"], [60, "+3Tq"], [61, "$5S"], [62, "6=PZ"],
  [63, "48VY"], [64, "BR"], [66, "0CK"], [67, "AXÀ"], [69, "DUÙ"], [70, "H"], [71, "N"], [72, "G"], [73, "#&w"], [74, "OÒ"], [75, "Q…"], [78, "@"], [85, "M"], [87, "m"], [88, "W"], [96, "%"]]) for (const c of l) LARGHEZZE[c] = n;
export const larghezza = (testo, corpo = CORPO) => (somma([...String(testo)].map((c) => LARGHEZZE[c] ?? 75)) * corpo) / 100;
export const grado = (quando, oggi) => (quando ? GRADI.findLastIndex((g) => giorniFa(quando, oggi) <= g) : 0);
export const giorni = (quando, oggi) => { const g = quando ? giorniFa(quando, oggi) : null; return g === null ? "mai" : g < 1 ? "oggi" : `${Math.min(999, g)} g`; };
export const fa = (quando, oggi) => { const g = quando ? giorniFa(quando, oggi) : null; return g === null ? "mai" : g < 1 ? "oggi" : g === 1 ? "ieri" : `${g} giorni fa`; };
const quanti = (n, uno, tanti) => `${n} ${n === 1 ? uno : tanti}`;

// I nodi: ogni progetto e ogni sottoprogetto, per reparto e per nome, così ogni giorno sono nello stesso ordine.
// { k, nome, p, padre, figli, gruppo, lavoro, quando, grado, fermo, tuo, r }
export function nodiDi(centro) {
  const perNome = (a, b) => a.nome.localeCompare(b.nome, "it") || (a.k < b.k ? -1 : 1);
  const out = [], ordine = repartiDi(centro).flat();
  for (const p of [...(centro?.progetti ?? [])].sort((a, b) => ordine.indexOf(gruppo(a)) - ordine.indexOf(gruppo(b)) || perNome(a, b))) {
    const nodo = (q, quando, tuo, fermo = false) => {
      const lavoro = somma(q.lav) + q.aperti;
      return { k: q.k, nome: q.nome, p: q, padre: q.padre ?? null, figli: [], gruppo: gruppo(p), lavoro, quando, grado: grado(quando, centro.oggi), tuo: tuo || fermo, fermo,
        r: Math.max(4, Math.min(8.5, (q.padre ? 4 + Math.sqrt(lavoro) * 0.55 : 6 + Math.sqrt(lavoro) * 0.5) * 0.55)) };
    };
    const figli = [...p.sotto].sort(perNome).map((q) => nodo(q, q.ultimo, q.scaduti > 0));
    const quando = p.avanza ? p.avanza.passo?.[0] : p.ultimo;
    // gli scaduti di un sottoprogetto hanno il bordo sul suo nodo, non su quello del progetto
    const suo = p.scaduti > somma(p.sotto.map((q) => q.scaduti));
    const z = nodo(p, quando, suo, Boolean(p.avanza?.chi === "tu" && quando && giorniFa(quando, centro.oggi) > FERMO_MESE));
    z.figli = figli.map((f) => f.k);
    out.push(z, ...figli);
  }
  return out;
}

const ALTRI = "Altri";
const gruppo = (p) => p.gruppo ?? ALTRI;
// Le file di gruppi con almeno un nodo. Un gruppo che le file non nominano va in fondo.
function fileVive(file, gruppi) {
  const vivi = new Set(gruppi), out = file.map((f) => f.filter((r) => vivi.has(r))).filter((f) => f.length);
  const detti = new Set(out.flat()), altri = [...vivi].filter((r) => !detti.has(r)).sort();
  for (let i = 0; i < altri.length; i += 3) out.push(altri.slice(i, i + 3));
  return out;
}
export const repartiDi = (centro) => fileVive(centro?.reparti ?? [], (centro?.progetti ?? []).map(gruppo));

// I filtri della mappa (#8102). Un tema è una proprietà di ogni nodo, anche di un sottoprogetto; dati.py senza temi non ne ha.
const SENZA_TEMA = "Senza tema", SEMPRE = "Sempre aperti", PASSI = ["Questa settimana", "Nell'ultimo mese", "Fermi da un mese", "Fermi da due mesi"];
const temaDi = (z) => z.p.tema ?? SENZA_TEMA;
const fermoDa = (z, oggi) => (z.quando ? giorniFa(z.quando, oggi) : Infinity);
export const temiDi = (centro) => (centro?.temi ?? []).flat();

// Come si divide la mappa: nome, gruppo di un nodo (`su` è il suo progetto) e file dei gruppi.
const DIVISIONI = {
  tema: { nome: "Tema", di: temaDi, file: (c) => c.temi },
  tipo: { nome: "Tipo", di: (z) => z.gruppo, file: (c) => c.reparti },
  tappa: { nome: "Tappa", di: (_z, su, c) => (su.p.avanza ? c.tappe[su.p.avanza.t - 1]?.[0] ?? su.p.avanza.tappa : SEMPRE), file: (c) => { const l = [...c.tappe.map((x) => x[0]), SEMPRE]; return [l.slice(0, 3), l.slice(3)]; } },
  passo: { nome: "Ultimo passo", di: (z, _su, c) => PASSI[[7, 30, 60, Infinity].findIndex((g) => fermoDa(z, c.oggi) <= g)], file: () => [PASSI.slice(0, 2), PASSI.slice(2)] },
};
export const MOSTRA = {
  tutti: { nome: "Tutti", si: () => true },
  te: { nome: "Tocca a te", si: (z) => z.tuo },
  mossi: { nome: "Mossi in settimana", si: (z, oggi) => fermoDa(z, oggi) <= 7 },
  fermi: { nome: "Fermi da un mese", si: (z, oggi) => fermoDa(z, oggi) > FERMO_MESE },
  fine: { nome: "Con una fine", si: (z) => Boolean(z.p.avanza) },
};

// L'ordine dentro ogni gruppo, dall'alto (Federico, 2/1/2027, #8103: "non si capisce la sequenza"). `dice`: la colonna a destra del nome.
const tappaDi = (z) => z.p.avanza?.t ?? Infinity;
const recente = (a, b) => (b.quando ?? "").localeCompare(a.quando ?? "") || b.lavoro - a.lavoro || a.nome.localeCompare(b.nome, "it");
export const ORDINI = {
  passo: { nome: () => "Il più recente", corto: "Il più recente", regola: "In cima chi si è mosso per ultimo", prima: recente, dice: (z, c) => giorni(z.quando, c.oggi) },
  tappa: { nome: (c) => `La tappa, da ${c.tappe[0][0]} a ${c.tappe.at(-1)[0]}`, corto: "La tappa", regola: "Le tappe in fila, in fondo i lavori sempre aperti",
    prima: (a, b) => (tappaDi(a) === tappaDi(b) ? 0 : tappaDi(a) - tappaDi(b)) || recente(a, b), dice: (z, c) => (z.p.avanza ? c.tappe[z.p.avanza.t - 1]?.[0] ?? z.p.avanza.tappa : "") },
};

// Una scelta salvata che i dati non hanno più torna a quella di partenza.
export function filtriValidi(centro, { div, mostra, temi, ordine } = {}) {
  const ci = temiDi(centro);
  return { div: div in DIVISIONI && (div !== "tema" || ci.length) ? div : ci.length ? "tema" : "tipo", mostra: mostra in MOSTRA ? mostra : "tutti", temi: (Array.isArray(temi) ? temi : []).filter((t) => ci.includes(t)),
    ordine: ordine === "tappa" && centro?.tappe?.length ? ordine : "passo" };
}

// La mappa coi filtri: { nodi, gruppi }, copie dei nodi di `tutti` coi gruppi della divisione, nell'ordine in cui si leggono. Un sottoprogetto lontano dal suo progetto,
// in un altro gruppo o col progetto filtrato via, si lega al centro del gruppo. I nodi di partenza restano com'erano.
export function vista(centro, tutti, filtri) {
  const { div, mostra, temi, ordine } = filtriValidi(centro, filtri), { di, file } = DIVISIONI[div], per = new Map(tutti.map((z) => [z.k, z]));
  const nodi = tutti.filter((z) => MOSTRA[mostra].si(z, centro.oggi) && (!temi.length || temi.includes(temaDi(z)))).map((z) => ({ ...z, gruppo: di(z, per.get(z.padre) ?? z, centro), figli: [] }));
  const qui = new Map(nodi.map((z) => [z.k, z]));
  for (const z of nodi) {
    const padre = qui.get(z.padre);
    if (padre?.gruppo === z.gruppo) padre.figli.push(z.k); else z.padre = null;
  }
  const gruppi = fileVive(file(centro), nodi.map((z) => z.gruppo)).flat(), { prima } = ORDINI[ordine];
  const sotto = (z) => z.figli.map((k) => qui.get(k)).sort(prima);
  for (const z of nodi) z.figli = sotto(z).map((f) => f.k);
  return { gruppi, nodi: gruppi.flatMap((g) => nodi.filter((z) => z.gruppo === g && !z.padre).sort(prima).flatMap((z) => [z, ...sotto(z)])) };
}

// I comandi coi loro conti: quanti nodi darebbe ogni voce, tenendo ferma l'altra scelta. `accesa`: la voce scelta.
export function comandi(centro, tutti, filtri) {
  const f = filtriValidi(centro, filtri), conta = (mostra, t) => tutti.filter((z) => MOSTRA[mostra].si(z, centro.oggi) && (!t.length || t.includes(temaDi(z)))).length;
  return { ...f, filtrata: f.mostra !== "tutti" || f.temi.length > 0,
    ordini: Object.entries(ORDINI).filter(([k]) => k !== "tappa" || centro?.tappe?.length).map(([k, x]) => ({ k, nome: x.nome(centro), corto: x.corto, accesa: k === f.ordine })),
    dividi: Object.entries(DIVISIONI).filter(([k]) => k !== "tema" || temiDi(centro).length).map(([k, x]) => ({ k, nome: x.nome, accesa: k === f.div })),
    mostrare: Object.entries(MOSTRA).map(([k, x]) => ({ k, nome: x.nome, accesa: k === f.mostra, quanti: conta(k, f.temi) })),
    temi: temiDi(centro).map((t) => ({ k: t, nome: t, accesa: f.temi.includes(t), quanti: conta(f.mostra, [t]) })),
    scelti: f.temi };
}

// In quale colonna sta ogni gruppo: nell'ordine, uno sotto l'altro, e se così una colonna resta più lunga del dovuto ognuno dove la
// mappa viene più corta. Dieci gruppi sono poche centinaia di passi; PASSI_MAX tiene il conto sotto i 50 ms di un disegno di Volta.
function colonne(alti, n) {
  let meglio = null, alta = Infinity, passi = 0;
  const qui = [], alte = Array(n).fill(0);
  const metti = (i, scelte) => {
    if (++passi > PASSI_MAX || Math.max(...alte) >= alta) return;
    if (i === alti.length) { alta = Math.max(...alte); meglio = [...qui]; return; }
    for (const j of scelte(i)) { qui[i] = j; alte[j] += alti[i]; metti(i + 1, scelte); alte[j] -= alti[i]; }
    qui.length = i;
  };
  metti(0, (i) => (i ? [qui[i - 1] + 1, qui[i - 1]].filter((j) => j < n) : [0]));
  passi = 0;
  metti(0, () => [...alte.keys()].filter((j) => alte.indexOf(alte[j]) === j));   // due colonne alte uguali valgono una
  return meglio ?? [];
}

// Dove sta ogni nodo su una mappa larga W: { H, gruppi: [{ nome, x, y, w, da, a }], posti: Map(k → { x, y, w, col, liv }) }. (x, y) è
// l'angolo della riga, `w` quanto è larga, `liv` 1 per un sottoprogetto; `da` e `a` sono l'inizio e la fine del tronco di un gruppo.
export function posa(nodi, gruppi, W) {
  const n = Math.max(1, Math.min(COLONNE, gruppi.length, Math.floor((W + FRA) / (LARGA_MIN + FRA)))), w = Math.min(LARGA_MAX, Math.floor((W - FRA * (n - 1)) / n));
  const di = gruppi.map((g) => nodi.filter((z) => z.gruppo === g)), dove = colonne(di.map((l) => TITOLO + l.length * RIGA + SOTTO), n), alte = Array(n).fill(0), posti = new Map();
  const titoli = gruppi.map((nome, i) => {
    const col = dove[i], x = col * (w + FRA), y = alte[col], da = y + TITOLO;
    di[i].forEach((z, j) => posti.set(z.k, { x, y: da + j * RIGA, w, col, liv: z.padre ? 1 : 0 }));
    alte[col] = da + di[i].length * RIGA + SOTTO;
    return { nome, x, y, w, da: da - 6, a: da + (di[i].findLastIndex((z) => !z.padre) + 0.5) * RIGA };
  });
  return { H: Math.max(0, ...alte), gruppi: titoli, posti };
}

// Dove porta una freccia da `da`, fra le chiavi `fra`: su e giù la riga accanto nella colonna, di lato la più vicina della prima colonna
// che ne ha; null se da quella parte non c'è niente.
export function accanto(mappa, fra, da, freccia) {
  const q = mappa?.posti.get(da), passo = { left: -1, right: 1, up: -1, down: 1 }[freccia];
  if (!q || !passo) return null;
  const l = fra.map((k) => ({ k, ...mappa.posti.get(k) })).filter((n) => n.k !== da && n.w), lati = freccia === "left" || freccia === "right";
  const la = l.filter((n) => (lati ? (n.col - q.col) * passo > 0 : n.col === q.col && (n.y - q.y) * passo > 0));
  const lontano = (n) => (lati ? Math.abs(n.col - q.col) * 1e5 : 0) + Math.abs(n.y - q.y);
  return la.reduce((m, n) => (!m || lontano(n) < lontano(m) ? n : m), null)?.k ?? null;
}

// I nodi che una ricerca trova; null senza una ricerca.
export function trovati(nodi, f) {
  const q = String(f ?? "").trim().toLowerCase();
  return q ? nodi.filter((z) => [z.nome, z.p.slug].some((x) => String(x ?? "").toLowerCase().includes(q))) : null;
}

// I progetti che si citano con lui nelle sessioni, in una riga del dettaglio.
function citati(centro, p) {
  const l = (centro.legami ?? []).filter((x) => x.includes(p.k)).map(([a, b]) => centro.progetti.find((q) => q.k === (a === p.k ? b : a))?.nome).filter(Boolean);
  return !l.length ? [] : [{ testo: `Si cita con ${l.slice(0, 3).join(", ")}${l.length > 3 ? ` e altri ${l.length - 3}` : ""}`, tinta: "muted" }];
}

// La riga sopra la mappa: [cosa si è mosso, chi aspetta la persona].
export function sintesi(nodi) {
  const progetti = nodi.filter((z) => !z.padre), sotto = nodi.filter((z) => z.padre), vivi = (l) => l.filter((z) => z.grado === GRADI.length - 1).length;
  const tuoi = nodi.filter((z) => z.tuo).length, fermi = nodi.filter((z) => z.fermo).length, mossi = vivi(progetti);
  const aspetta = !tuoi ? "Niente aspetta te." : `${tuoi} ${tuoi === 1 ? "aspetta" : "aspettano"} te: ${[fermi && `${quanti(fermi, "fermo", "fermi")} da più di un mese`, tuoi - fermi && `${tuoi - fermi} con qualcosa di scaduto`].filter(Boolean).join(", ")}.`;
  return [`Questa settimana ${mossi === 1 ? "si è mosso 1 progetto" : `si sono mossi ${mossi} progetti`} su ${progetti.length}${sotto.length ? ` e ${quanti(vivi(sotto), "sottoprogetto", "sottoprogetti")} su ${sotto.length}` : ""}.`, aspetta];
}

// Le tappe proposte e quante ne ha confermate la persona, o null senza progetti con una fine.
export function conferme(centro) {
  const l = (centro?.progetti ?? []).filter((p) => p.avanza), si = l.filter((p) => p.avanza.confermata).length;
  return !l.length ? null : si === l.length ? "Le tappe sono tutte confermate" : `${quanti(l.length, "tappa proposta", "tappe proposte")} da Arturo, ${quanti(si, "confermata", "confermate")}`;
}

const minuscola = (s) => (s ? s[0].toLowerCase() + s.slice(1) : s);
const punto = (s) => (/[.!?…]$/.test(s) ? s : `${s}.`);
const voci = (l) => l.map((x) => ({ testo: x[1], quando: x[3] ?? null }));

// Quante righe di pastiglie fanno quei nomi in `largo` punti: la riga dei temi nel dettaglio decide quanto è alto.
export function righeDi(nomi, largo) {
  let righe = 1, x = 0;
  for (const nome of nomi) { const w = larghezza(nome, CORPO_PASTIGLIA) + 22; if (x && x + w > largo) { righe++; x = 0; } x += w; }
  return righe;
}

// Il dettaglio sotto la mappa: nome, una riga, e due blocchi [{ titolo, righe: [{ testo, tinta }] }]. Con `tappa` i cinque pulsanti.
export function dettaglio(centro, z) {
  const { p } = z, oggi = centro.oggi, riga = (testo, tinta = null) => ({ testo, tinta });
  const todo = (l) => voci(l).map((x) => riga(x.quando ? `${x.testo} · ${dataBreve(x.quando)}` : x.testo, x.quando && x.quando < oggi ? "blocked" : null));
  if (z.padre) {
    const padre = centro.progetti.find((q) => q.k === z.padre), ora = somma(p.chiusi.slice(-4));
    return { nome: p.nome, righe: [riga(`Dentro ${padre?.nome}`, "muted")], tappa: null,
      mezzo: { titolo: p.todo.length > 3 ? `Da fare, i primi 3 di ${p.todo.length}` : "Da fare", righe: p.todo.length ? todo(p.todo.slice(0, 3)) : [riga("Niente di aperto.")] },
      fine: { titolo: "Ultimo passo", righe: [riga(maiuscola(fa(p.ultimo, oggi))), riga(`${ora ? quanti(ora, "cosa chiusa", "cose chiuse") : "Niente di chiuso"} nell'ultimo mese`, "muted"),
        ...(p.scaduti ? [riga(quanti(p.scaduti, "scaduta", "scadute"), "blocked")] : [])] } };
  }
  const a = p.avanza;
  if (a) {
    const [nome, quando] = centro.tappe[a.t - 1] ?? [a.tappa, null];
    return { nome: p.nome, righe: [riga("Dove finisce", "titolo"), riga(punto(a.traguardo)), riga(a.fine ? `Entro il ${dataBreve(a.fine)}${a.ipotesi ? ", ipotesi" : ""}` : a.quando ? `Per ${a.quando}` : "Senza una data", "muted"), ...citati(centro, p)],
      tappa: { t: a.t, nomi: centro.tappe.map((x) => x[0]), confermata: Boolean(a.confermata) },
      mezzo: { titolo: "A che tappa è. Se è sbagliata, tocca quella giusta", righe: [...(quando ? [riga(`${nome} finisce quando ${punto(quando)}`, "muted")] : []), ...(a.manca ? [riga(`Manca: ${punto(minuscola(a.manca))}`)] : [])] },
      fine: { titolo: a.passo ? `Ultimo passo avanti, ${dataBreve(a.passo[0])}` : "Ultimo passo avanti", righe: [riga(a.passo ? punto(a.passo[1]) : "Ancora nessuno."), ...(a.nota ? [riga(punto(a.nota), "blocked")] : [])] } };
  }
  const tardi = p.scad.filter((s) => s[0] < oggi), fermo = p.ultimo ? giorniFa(p.ultimo, oggi) : null;
  return { nome: p.nome, righe: [riga("Sempre aperto: non ha una fine, conta che sia in pari.", "muted"), ...(p.sotto.length ? [riga(`Dentro ha ${quanti(p.sotto.length, "sottoprogetto", "sottoprogetti")}.`, "muted")] : []), ...citati(centro, p)], tappa: null,
    mezzo: { titolo: "Adesso", righe: [riga(maiuscola(p.riga || p.frase))] },
    fine: tardi.length ? { titolo: "Scaduti", righe: tardi.slice(0, 3).map((s) => riga(`${s[1]} · ${dataBreve(s[0])}`, "blocked")) }
      : { titolo: "Ultimo passo", righe: [riga(fermo === null ? "Ancora nessuno." : maiuscola(fa(p.ultimo, oggi)))] } };
}
