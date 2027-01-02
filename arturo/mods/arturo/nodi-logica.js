// La mappa Nodi dei progetti senza Herdr (#8097): dai progetti di linee-logica.js ai nodi col loro calore, alla posa sulla
// mappa, alla famiglia avvicinata e al dettaglio. Niente import di Herdr: il banco la prova con node, nodi.js disegna.

import { dataBreve, giorniFa, maiuscola, somma } from "./linee-logica.js";

// Dopo quanti giorni senza un passo un progetto con una fine, se il passo è della persona, aspetta lei.
export const FERMO_MESE = 30;
// I gradi di calore, dal freddo al caldo: fino a quanti giorni dall'ultimo passo.
export const GRADI = [Infinity, 60, 30, 14, 7];
// Il corpo dei nomi e quello dei reparti: le larghezze della posa valgono per questi.
export const CORPO = 12.5, CORPO_REPARTO = 15;
export const DETTAGLIO = 196, DETTAGLIO_STRETTO = 250, LARGO_TRE = 820;
const AVVICINA = 1.8, BORDO = 40, NOME_MAX = 200, REPARTO_MIN = 200, CEDE_OGNI = 4, POSTO = 2.3, FILA_MIN = 64, PARTENZE = 4, GIRI_ALTEZZA = 16;

// Larghezza dei caratteri in centesimi del corpo, Atkinson Hyperlegible Next SemiBold: il kit dei mod non misura un testo.
// Archivo, il carattere dei reparti, è più largo di un ottavo. Un carattere che manca vale quanto i più larghi comuni.
const LARGHEZZE = {};
for (const [n, l] of [[20, "'"], [25, "|"], [26, ",.:;j’"], [28, "`·"], [29, "iì"], [30, "!"], [31, " l"], [33, "()"], [34, "["], [35, "]f"], [36, "t"], [37, "\"-r{}"], [40, "_"], [42, "IÌ"],
  [43, "/1\\"], [49, "*"], [50, "syz"], [51, "cvç"], [53, "7?x"], [54, "k"], [55, "JLa~à"], [56, "euèéù"], [57, "2<>Fhnoò"], [58, "9^"], [59, "EbdgpÈÉ"], [60, "+3Tq"], [61, "$5S"], [62, "6=PZ"],
  [63, "48VY"], [64, "BR"], [66, "0CK"], [67, "AXÀ"], [69, "DUÙ"], [70, "H"], [71, "N"], [72, "G"], [73, "#&w"], [74, "OÒ"], [75, "Q…"], [78, "@"], [85, "M"], [87, "m"], [88, "W"], [96, "%"]]) for (const c of l) LARGHEZZE[c] = n;
export const larghezza = (testo, corpo = CORPO) => (somma([...String(testo)].map((c) => LARGHEZZE[c] ?? 75)) * corpo) / 100;
const larghezzaReparto = (testo) => larghezza(testo, CORPO_REPARTO) * 1.12;

// Il nome che sta in `max` punti, coi puntini se è tagliato.
export function accorcia(nome, max) {
  if (larghezza(nome) <= max) return nome;
  let s = [...nome];
  while (s.length > 1 && larghezza(`${s.join("").trimEnd()}…`) > max) s = s.slice(0, -1);
  return `${s.join("").trimEnd()}…`;
}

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
        r: q.padre ? 4 + Math.sqrt(lavoro) * 0.55 : 6 + Math.sqrt(lavoro) * 0.5 };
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

// Una scelta salvata che i dati non hanno più torna a quella di partenza.
export function filtriValidi(centro, { div, mostra, temi } = {}) {
  const ci = temiDi(centro);
  return { div: div in DIVISIONI && (div !== "tema" || ci.length) ? div : ci.length ? "tema" : "tipo", mostra: mostra in MOSTRA ? mostra : "tutti", temi: (Array.isArray(temi) ? temi : []).filter((t) => ci.includes(t)) };
}

// La mappa coi filtri: { nodi, file }, copie dei nodi di `tutti` coi gruppi della divisione. Un sottoprogetto lontano dal suo progetto,
// in un altro gruppo o col progetto filtrato via, si lega al centro del gruppo. I nodi di partenza restano com'erano.
export function vista(centro, tutti, filtri) {
  const { div, mostra, temi } = filtriValidi(centro, filtri), { di, file } = DIVISIONI[div], per = new Map(tutti.map((z) => [z.k, z]));
  const nodi = tutti.filter((z) => MOSTRA[mostra].si(z, centro.oggi) && (!temi.length || temi.includes(temaDi(z)))).map((z) => ({ ...z, gruppo: di(z, per.get(z.padre) ?? z, centro), figli: [] }));
  const qui = new Map(nodi.map((z) => [z.k, z]));
  for (const z of nodi) {
    const padre = qui.get(z.padre);
    if (padre?.gruppo === z.gruppo) padre.figli.push(z.k); else z.padre = null;
  }
  return { nodi, file: fileVive(file(centro), nodi.map((z) => z.gruppo)) };
}

// I comandi coi loro conti: quanti nodi darebbe ogni voce, tenendo ferma l'altra scelta. `accesa`: la voce scelta.
export function comandi(centro, tutti, filtri) {
  const f = filtriValidi(centro, filtri), conta = (mostra, t) => tutti.filter((z) => MOSTRA[mostra].si(z, centro.oggi) && (!t.length || t.includes(temaDi(z)))).length;
  return { ...f, filtrata: f.mostra !== "tutti" || f.temi.length > 0,
    dividi: Object.entries(DIVISIONI).filter(([k]) => k !== "tema" || temiDi(centro).length).map(([k, x]) => ({ k, nome: x.nome, accesa: k === f.div })),
    mostrare: Object.entries(MOSTRA).map(([k, x]) => ({ k, nome: x.nome, accesa: k === f.mostra, quanti: conta(k, f.temi) })),
    temi: temiDi(centro).map((t) => ({ k: t, nome: t, accesa: f.temi.includes(t), quanti: conta(f.mostra, [t]) })),
    scelti: f.temi };
}

// Le file per una mappa larga W: intere da 900 punti, due reparti per fila da 620, uno sotto.
function fileDi(reparti, W) {
  if (W >= 900) return reparti;
  const l = reparti.flat(), n = W >= 620 ? 2 : 1;
  return Array.from({ length: Math.ceil(l.length / n) }, (_, i) => l.slice(i * n, i * n + n));
}

// Il raggio nella posa va a passi di 3: il lavoro di un giorno non sposta la mappa.
const raggioPosa = (z) => Math.ceil(z.r / 3) * 3;
export const firma = (nodi, W, H) => `${W}x${H}|${nodi.map((z) => `${z.k}=${z.nome}=${z.gruppo}=${raggioPosa(z)}`).join("|")}`;

// Dove sta ogni nodo su una mappa larga W e alta almeno H: { W, H, hub: [{ nome, x, y, w }], posti: Map(k → { x, y, a, b, h, testo }) }.
// (x, y) è il centro del cerchio, `a` quanto occupa a sinistra, `b` a destra col nome e i giorni, `h` sopra e sotto.
// È un generatore: cede il turno ogni pochi giri, perché Volta ferma un calcolo di mezzo secondo senza dirlo. Se le scritte
// non ci stanno, la mappa si allunga e scorre.
export function* posa(nodi, reparti, W, H) {
  // si parte già dall'altezza che di solito basta: su una finestra stretta risparmia i giri a vuoto
  const terra = somma(nodi.map((z) => (2 * raggioPosa(z) + Math.min(NOME_MAX, larghezza(z.nome)) + 56) * Math.max(21, 2 * raggioPosa(z) + 4)));
  const file = fileDi(reparti, W);
  let m = null;
  for (let giro = 0, alta = Math.max(H, Math.round((POSTO * terra) / W), FILA_MIN * file.length); giro < GIRI_ALTEZZA; giro++, alta = Math.round(alta * 1.08)) {
    m = yield* stendi(nodi, file, W, alta, giro === GIRI_ALTEZZA - 1);
    if (!m.urti) break;
  }
  return m;
}

// Quanto è alta ogni fila: in proporzione al suo peso, ma mai meno di FILA_MIN. Coi filtri un gruppo può avere un nodo solo, e in
// una fila più bassa di lui finirebbe sopra quella accanto.
function altezze(pesi, H) {
  const basse = new Set();
  for (;;) {
    const resto = H - FILA_MIN * basse.size, t = somma(pesi.filter((_p, i) => !basse.has(i))), nuove = pesi.flatMap((p, i) => (!basse.has(i) && (resto * p) / t < FILA_MIN ? [i] : []));
    if (!nuove.length || nuove.length + basse.size === pesi.length) return pesi.map((p, i) => (basse.has(i) ? FILA_MIN : (resto * p) / t));
    for (const i of nuove) basse.add(i);
  }
}

// Al primo gruppo che non ci sta si ferma, e si prova con una mappa più alta; `fine`: l'ultima prova, che va fino in fondo.
function* stendi(nodi, file, W, H, fine) {
  const peso = (g) => somma(nodi.filter((z) => z.gruppo === g).map((z) => 4 + Math.min(NOME_MAX, larghezza(z.nome)) / 20 + raggioPosa(z) / 5)) || 1;
  const alte = altezze(file.map((f) => somma(f.map(peso))), H), hub = [], posti = new Map();
  let y = 0, urti = 0;
  for (const [i, fila] of file.entries()) {
    const t = somma(fila.map(peso)), h = alte[i], libero = W - REPARTO_MIN * fila.length;
    let x = 0;
    for (const g of fila) {
      const w = libero > 0 ? REPARTO_MIN + (libero * peso(g)) / t : W / fila.length;
      // un gruppo che non ci sta riprova da altre partenze, prima che la mappa si allunghi
      let passo = null;
      for (let da = 0; da < PARTENZE && (!passo || passo.value.urti); da++) {
        const r = reparto(nodi.filter((z) => z.gruppo === g), g, [x + 6, y + 4, x + w - 6, y + h - 4], da);
        passo = r.next();
        while (!passo.done) { yield; passo = r.next(); }
      }
      urti += passo.value.urti;
      if (urti && !fine) return { urti };
      hub.push({ nome: g, x: passo.value.centro.x, y: passo.value.centro.y, w: larghezzaReparto(g) });
      for (const n of passo.value.nodi) posti.set(n.k, { x: n.x, y: n.y, a: n.a, b: n.b, h: n.h, testo: n.testo });
      x += w;
      yield;
    }
    y += h;
  }
  return { W, H, hub, posti, urti };
}

// Un reparto dentro il suo riquadro: i progetti legati al centro, i sottoprogetti al loro progetto, tutti si respingono.
function* reparto(nodi, nome, [x0, y0, x1, y1], da) {
  const largo = x1 - x0, meta = larghezzaReparto(nome) / 2 + 6, centro = { x: (x0 + x1) / 2, y: (y0 + y1) / 2, a: meta, b: meta, h: 12, fisso: true };
  const N = [centro], di = {};
  const metti = (z, pa, x, y, fratelli) => {
    const r = raggioPosa(z), testo = accorcia(z.nome, Math.max(40, Math.min(NOME_MAX, largo - 2 * r - 60)));
    N.push(di[z.k] = { k: z.k, testo, pa, x, y, r, fratelli, sotto: Boolean(z.padre), a: r + 4, b: r + 10 + larghezza(testo) + 6 + larghezza("999 g") + 4, h: Math.max(r + 2, 10.5) });
  };
  const padri = nodi.filter((z) => !z.padre);
  padri.forEach((z, i) => { const a = i * 2.39996 + da * 0.9, r = 40 + 22 * Math.sqrt(i); metti(z, centro, centro.x + r * Math.cos(a) * 1.5, centro.y + r * Math.sin(a), 0);
    nodi.filter((f) => f.padre === z.k).forEach((f, j, l) => { const b = (j / l.length) * 2 * Math.PI + a, m = di[z.k]; metti(f, m, m.x + 70 * Math.cos(b), m.y + 60 * Math.sin(b), l.length); }); });
  // due riquadri che si toccano si allontanano per la via più corta, e nessuno esce dal reparto; torna quante coppie si toccavano.
  // `via`: "giu" solo in alto e in basso, per chi di lato è già contro il bordo e tornerebbe sempre addosso all'altro;
  // "lato" solo di lato, per una colonna piena dall'alto in basso che ha posto accanto.
  const stringi = (via = null) => {
    let n = 0;
    for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) {
      const p = N[i], q = N[j], ox = Math.min(p.x + p.b, q.x + q.b) - Math.max(p.x - p.a, q.x - q.a) + 6, oy = p.h + q.h + 2 - Math.abs(p.y - q.y);
      // chi si tocca appena resta dov'è: spostato di lato per mezzo punto finirebbe addosso a un altro, senza entrare nel conto
      if (ox <= 1 || oy <= 1) continue;
      n++;
      const mi = p.fisso ? 0 : 0.5, mj = p.fisso ? 1 : 0.5;
      if (via === "giu" || (via !== "lato" && oy < ox * 0.8) || p.b + p.a + q.b + q.a + 6 > largo) { const s = (p.y < q.y || p.y === q.y ? -1 : 1) * oy; p.y += s * mi; q.y -= s * mj; }
      else { const s = (p.x + (p.b - p.a) / 2 < q.x + (q.b - q.a) / 2 ? -1 : 1) * ox; p.x += s * mi; q.x -= s * mj; }
    }
    for (const p of N) if (!p.fisso) { p.x = Math.max(x0 + p.a, Math.min(x1 - p.b, p.x)); p.y = Math.max(y0 + p.h, Math.min(y1 - p.h, p.y)); }
    return n;
  };
  const GIRI = 500, lato = Math.min(largo, y1 - y0) * 0.3;
  for (let g = 0; g < GIRI; g++) {
    const resto = 1 - g / GIRI, k = 0.05 * resto;
    for (const n of N) {
      if (n.fisso) continue;
      const q = n.pa, dx = q.x - n.x, dy = q.y - n.y, d = Math.hypot(dx, dy) || 1, f = ((d - (q.fisso ? lato : q.r + 40 + 4 * n.fratelli)) / d) * k * (n.sotto ? 2 : 1);
      n.x += dx * f; n.y += dy * f;
    }
    for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) {
      const p = N[i], q = N[j], dx = p.x + (p.b - p.a) / 2 - q.x - (q.b - q.a) / 2, dy = (p.y - q.y) * 2.2, d2 = Math.max(400, dx * dx + dy * dy), f = (9000 * resto) / d2 / Math.sqrt(d2);
      if (!p.fisso) { p.x += dx * f; p.y += dy * f; }
      q.x -= dx * f; q.y -= dy * f;
    }
    if (g % 4 === 0 || g > GIRI * 0.85) stringi();
    if (g % CEDE_OGNI === 0) yield;
  }
  const VIE = ["lato", "giu", null];
  let urti = 1;
  for (let g = 0; g < 600 && urti; g++) { urti = stringi(g < 100 ? null : VIE[Math.floor(g / 25) % 3]); if (g % (CEDE_OGNI * 4) === 0) yield; }
  return { centro, nodi: N.slice(1), urti };
}

// La famiglia di un nodo: il progetto e i suoi sottoprogetti.
export const famiglia = (nodi, k) => { const z = nodi.find((x) => x.k === k), t = z?.padre ?? k; return nodi.filter((x) => x.k === t || x.padre === t); };

// Ingrandimento e spostamento che portano la famiglia di `k` al centro di una finestra W × H: [scala, dx, dy]. Mai sotto 1, dove
// i nomi si toccherebbero: una famiglia più larga della finestra si centra sul nodo scelto.
export function inquadra(mappa, nodi, k, W, H) {
  const l = famiglia(nodi, k).map((z) => mappa.posti.get(z.k)).filter(Boolean), q = mappa.posti.get(k);
  if (!l.length || !q) return [1, 0, 0];
  const x0 = Math.min(...l.map((n) => n.x - n.a)), x1 = Math.max(...l.map((n) => n.x + n.b)), y0 = Math.min(...l.map((n) => n.y - n.h)), y1 = Math.max(...l.map((n) => n.y + n.h));
  const s = Math.max(1, Math.min(AVVICINA, (W - 2 * BORDO) / (x1 - x0), (H - 2 * BORDO) / (y1 - y0)));
  const asse = (lungo, da, a, mio) => (s * (a - da) <= lungo ? lungo / 2 - (s * (da + a)) / 2 : Math.min(BORDO / 2 - s * da, Math.max(lungo - BORDO / 2 - s * a, lungo / 2 - s * mio)));
  return [s, asse(W, x0, x1, q.x), asse(H, y0, y1, q.y)];
}

// Il nodo più vicino a `da` nella direzione di una freccia, fra le chiavi `fra`; null se da quella parte non c'è niente.
export function accanto(mappa, fra, da, freccia) {
  const q = mappa?.posti.get(da), [vx, vy] = { left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1] }[freccia] ?? [0, 0];
  let meglio = null, costo = Infinity;
  if (q) for (const k of fra) {
    const n = mappa.posti.get(k);
    if (!n || k === da) continue;
    const dx = n.x - q.x, dy = n.y - q.y, lungo = dx * vx + dy * vy, lato = Math.abs(dx * vy) + Math.abs(dy * vx);
    if (lungo > 1 && lungo + 2.2 * lato < costo) { costo = lungo + 2.2 * lato; meglio = k; }
  }
  return meglio;
}

// I nodi che una ricerca trova; null senza una ricerca.
export function trovati(nodi, f) {
  const q = String(f ?? "").trim().toLowerCase();
  return q ? nodi.filter((z) => [z.nome, z.p.slug].some((x) => String(x ?? "").toLowerCase().includes(q))) : null;
}

// Cosa resta acceso: con un nodo scelto la famiglia e i progetti che si citano con lei, con una ricerca i trovati, altrimenti tutto (null).
export function accesi(nodi, legami, scelto, f) {
  if (scelto) {
    const l = famiglia(nodi, scelto), padre = l.find((z) => !z.padre)?.k;
    return new Set([...l.map((z) => z.k), ...legami.filter((x) => x.includes(padre)).flat()]);
  }
  const l = trovati(nodi, f);
  return l && new Set(l.map((z) => z.k));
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
  for (const nome of nomi) { const w = larghezza(nome) + 22; if (x && x + w > largo) { righe++; x = 0; } x += w; }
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
    return { nome: p.nome, righe: [riga("Dove finisce", "titolo"), riga(punto(a.traguardo)), riga(a.fine ? `Entro il ${dataBreve(a.fine)}${a.ipotesi ? ", ipotesi" : ""}` : a.quando ? `Per ${a.quando}` : "Senza una data", "muted")],
      tappa: { t: a.t, nomi: centro.tappe.map((x) => x[0]), confermata: Boolean(a.confermata) },
      mezzo: { titolo: "A che tappa è. Se è sbagliata, tocca quella giusta", righe: [...(quando ? [riga(`${nome} finisce quando ${punto(quando)}`, "muted")] : []), ...(a.manca ? [riga(`Manca: ${punto(minuscola(a.manca))}`)] : [])] },
      fine: { titolo: a.passo ? `Ultimo passo avanti, ${dataBreve(a.passo[0])}` : "Ultimo passo avanti", righe: [riga(a.passo ? punto(a.passo[1]) : "Ancora nessuno."), ...(a.nota ? [riga(punto(a.nota), "blocked")] : [])] } };
  }
  const tardi = p.scad.filter((s) => s[0] < oggi), fermo = p.ultimo ? giorniFa(p.ultimo, oggi) : null;
  return { nome: p.nome, righe: [riga("Sempre aperto: non ha una fine, conta che sia in pari.", "muted"), ...(p.sotto.length ? [riga(`Dentro ha ${quanti(p.sotto.length, "sottoprogetto", "sottoprogetti")}.`, "muted")] : [])], tappa: null,
    mezzo: { titolo: "Adesso", righe: [riga(maiuscola(p.riga || p.frase))] },
    fine: tardi.length ? { titolo: "Scaduti", righe: tardi.slice(0, 3).map((s) => riga(`${s[1]} · ${dataBreve(s[0])}`, "blocked")) }
      : { titolo: "Ultimo passo", righe: [riga(fermo === null ? "Ancora nessuno." : maiuscola(fa(p.ultimo, oggi)))] } };
}
