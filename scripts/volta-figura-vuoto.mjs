// La figura della ricerca senza risultati nelle tessere di ⌘T (#5371, fase 6 del piano di design).
// Uno schedario da biblioteca: un cassetto tolto dal mobile e posato sul ripiano estraibile, con le schede
// dei progetti in fila sull'asta. Dove dovrebbe stare il progetto cercato le schede si aprono, e al loro
// posto c'è la scheda di fuori (out guide): il segnaposto che in biblioteca dice "qui non c'è niente".
// È l'unica parte accesa. Tutto il resto viene dal kit di anatomy (camera isometrica, solidi, toni).
//
// Herdr disegna l'SVG con resvg: niente CSS con variabili né vector-effect. Per questo il disegno esce
// con i colori scritti dentro, una volta per tema: img/vuoto-scuro.svg e img/vuoto-chiaro.svg. casa.js
// sceglie dalla luminosità dello sfondo del tema.
//
//   node scripts/volta-figura-vuoto.mjs [--kit <cartella di anatomy>] [--png]
//
// Il kit sta nella skill anatomy (di serie ~/.claude/skills/anatomy, o ANATOMY_KIT). --png scrive anche
// le anteprime con rsvg-convert nella cartella temporanea, per guardarle.

import { writeFileSync, mkdtempSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { homedir, tmpdir } from "node:os";

const QUI = dirname(fileURLToPath(import.meta.url));
const arg = (nome) => { const i = process.argv.indexOf(nome); return i > 0 ? process.argv[i + 1] : null; };
const KIT = arg("--kit") ?? process.env.ANATOMY_KIT ?? join(homedir(), ".claude/skills/anatomy");
const k = await import(pathToFileURL(join(KIT, "kit/iso-kit.mjs")).href);
const G = await import(pathToFileURL(join(KIT, "kit/lathe.mjs")).href);

const W = 400;
const H = 250;

// --- il mondo (unità di circa 1 px; x e y sul pavimento, z in alto; il fronte del mobile guarda +y) ---

const MOBILE = { x: -74, y: -46, w: 148, d: 46, r: 2 };
const ZOCCOLO = 7;
const COL = [[-70, -2], [2, 70]];
const FILE = [[10, 31], [62, 83]];
const CIMA = 85;
const FESSURA = [33, 38];
const RIPIANO = { x: -70, y: 0, w: 140, d: 84, r: 1.5 };
const RIP_Z = 34;
const RIP_H = 3;
const BASE = RIP_Z + RIP_H;

const CASSETTO = { x: -66, y: 10, w: 60, d: 70, r: 1.2 };
const PARETE = 2;
const ALTO = 21;
const DENTRO = { x0: CASSETTO.x + PARETE, x1: CASSETTO.x + CASSETTO.w - PARETE, y0: CASSETTO.y + PARETE, y1: CASSETTO.y + CASSETTO.d - 3 };
const SCHEDA_H = 26;
const PASSO = 2.3;
const SPESSORE = 0.7;
const BUCO = [40.5, 53.5];
const FUORI_Y = (BUCO[0] + BUCO[1]) / 2;

const P = k.fitProjection(
  [...k.boxCorners(MOBILE, 0, CIMA + 3), ...k.boxCorners(RIPIANO, RIP_Z - 4, BASE), [CASSETTO.x, CASSETTO.y + CASSETTO.d + 4, BASE]],
  W, H, { pad: 14, azimuth: 36, elevation: 32 },
);

const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const piano = (x0, x1, y0, y1, r = 0.6) => ({ x: x0, y: y0, w: x1 - x0, d: y1 - y0, r });

// Un rettangolo sul piano del fronte (y fisso), per le fessure scure.
const sulFronte = (x0, x1, z0, z1, y) => k.pathOf([at([x0, y, z0]), at([x1, y, z0]), at([x1, y, z1]), at([x0, y, z1])], true);
const buio = (d) => `<path class="vt-buio" d="${d}"/>`;

// Un pomolo tornito che esce dal fronte lungo +y.
function pomolo(x, y, z, r, lungo) {
  const F = G.frameAlong([x, y, z], [0, 1, 0]);
  return S(G.lathe([[0, r * 0.62], [lungo * 0.35, r * 0.62], [lungo * 0.45, r], [lungo * 0.85, r, 1], [lungo, r * 0.7]], F, P), { tone: "mid" });
}

// Il portaetichetta: una cornice d'ottone con la carta dentro e tre righe stampate.
function portaetichetta(cx, y, z0, w, h) {
  const out = [];
  const x0 = cx - w / 2;
  out.push(S(k.slabOf(piano(x0, x0 + w, y, y + 0.7, 0.4), z0, h, P, 3, 0.2), { tone: "mid" }));
  const carta = [[x0 + 1.4, z0 + 1.2], [x0 + w - 1.4, z0 + h - 1.2]];
  out.push(`<path class="vt-carta" d="${sulFronte(carta[0][0], carta[1][0], carta[0][1], carta[1][1], y + 0.7)}"/>`);
  const righe = [0.68, 0.48, 0.28].map((f, i) => {
    const z = z0 + h * f;
    const fine = carta[0][0] + (carta[1][0] - carta[0][0]) * [0.78, 0.62, 0.7][i];
    return k.segment([carta[0][0] + 1.2, y + 0.75, z], [fine, y + 0.75, z], P);
  });
  out.push(L(righe.join(""), { tone: "lo", free: "end" }));
  out.push(D([at([x0 + 0.7, y + 0.7, z0 + h / 2]), at([x0 + w - 0.7, y + 0.7, z0 + h / 2])], { size: 0.45, tone: "mid" }));
  return out.join("");
}

// Il fronte di un cassetto chiuso nel mobile.
function fronteChiuso([x0, x1], [z0, z1]) {
  const out = [];
  out.push(S(k.slabOf(piano(x0 + 0.6, x1 - 0.6, 0, 1.4, 1), z0 + 0.6, z1 - z0 - 1.2, P, 3, 0.5), { tone: "mid" }));
  const cx = (x0 + x1) / 2;
  out.push(portaetichetta(cx, 1.4, z0 + (z1 - z0) * 0.6, 22, 6));
  out.push(pomolo(cx, 1.4, z0 + (z1 - z0) * 0.36, 2.6, 3));
  out.push(D([at([cx, 1.45, z0 + 3])], { size: 0.8, tone: "mid" }));
  return out.join("");
}

// Un rettangolo ruotato sul pavimento: centro, misure, angolo in gradi.
function ruotato([cx, cy], w, d, gradi) {
  const a = (gradi * Math.PI) / 180;
  const c = Math.cos(a);
  const n = Math.sin(a);
  return [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]].map(([x, y]) => [cx + x * c - y * n, cy + x * n + y * c]);
}
const punto2 = ([cx, cy], gradi, u, v) => { const a = (gradi * Math.PI) / 180; return [cx + u * Math.cos(a) - v * Math.sin(a), cy + u * Math.sin(a) + v * Math.cos(a)]; };

// Una scheda bianca posata: carta sottile con le righe stampate.
function schedaPosata(centro, gradi, z, righe = true) {
  const out = [S(k.extrude(ruotato(centro, 30, 18, gradi), z, 0.5, P), { tone: "hi", crease: "none" })];
  if (righe) {
    const linee = [-5, -1.5, 2, 5.5].map((v, i) => k.pathOf([at([...punto2(centro, gradi, -12, v), z + 0.5]), at([...punto2(centro, gradi, [9, 12, 6, 10][i], v), z + 0.5])]));
    out.push(L(linee[0], { tone: "mid", free: "end" }), L(linee.slice(1).join(""), { tone: "lo", free: "end" }));
  }
  return out.join("");
}

// Una matita esagonale coricata, con la ghiera e la gomma.
function matita(da, gradi, lungo, z) {
  const a = (gradi * Math.PI) / 180;
  const dir = [Math.cos(a), Math.sin(a), 0];
  const F = G.frameAlong([da[0], da[1], z], dir);
  return [
    S(G.lathe([[0, 0.25], [3.2, 1.25], [lungo - 5, 1.25], [lungo - 5, 1.3]], F, P, { steps: 6 }), { tone: "hi" }),
    S(G.lathe([[lungo - 5, 1.32], [lungo - 2.4, 1.32]], { ...F }, P), { tone: "mid" }),
    S(G.lathe([[lungo - 2.4, 1.2], [lungo - 0.4, 1.2], [lungo, 0.9, 1]], F, P), { tone: "mid" }),
  ].join("");
}

// Sulla cima del mobile: il vassoio delle schede bianche.
function vassoio() {
  const v = { x: -44, y: -36, w: 40, d: 26, r: 1.2 };
  const z = CIMA + 3;
  const out = [];
  out.push(S(k.slabOf(v, z, 4, P, 3, 0.4), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(v, 1.6), z + 4, P, 3), { tone: "lo" }));
  out.push(schedaPosata([v.x + v.w / 2 - 1, v.y + v.d / 2], 0, z + 1.6, false));
  out.push(schedaPosata([v.x + v.w / 2 + 0.5, v.y + v.d / 2 - 0.5], -3, z + 2.1));
  return out.join("");
}

function mobile() {
  const out = [`<path class="iso-halo" d="${k.haloOf(MOBILE, 0, 2, P)}"/>`];
  out.push(S(k.slabOf(k.insetPlan(MOBILE, 3), 0, ZOCCOLO, P, 4, 0.4), { tone: "lo" }));
  out.push(S(k.slabOf(MOBILE, ZOCCOLO, CIMA - ZOCCOLO, P, 4, 0.8), { tone: "mid" }));
  out.push(S(k.slabOf({ ...MOBILE, x: MOBILE.x - 1.5, y: MOBILE.y - 1.5, w: MOBILE.w + 3, d: MOBILE.d + 3, r: 3 }, CIMA, 3, P, 4, 0.8), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(MOBILE, 6), CIMA + 3, P, 4), { tone: "faint" }));
  // le traverse fra le file e la colonna di mezzo, incise sul fronte
  const solchi = [
    k.segment([MOBILE.x + 2, 0, FILE[0][1] + 1], [MOBILE.x + MOBILE.w - 2, 0, FILE[0][1] + 1], P),
    k.segment([MOBILE.x + 2, 0, FILE[1][0] - 1], [MOBILE.x + MOBILE.w - 2, 0, FILE[1][0] - 1], P),
    k.segment([0, 0, ZOCCOLO + 2], [0, 0, CIMA - 2], P),
  ];
  out.push(L(solchi.join(""), { tone: "faint" }));
  // la fila di mezzo: la fessura del ripiano e, sopra, i due cassetti tirati dentro
  out.push(buio(sulFronte(MOBILE.x + 4, MOBILE.x + MOBILE.w - 4, FESSURA[0], FESSURA[1], 0)));
  for (const c of COL) out.push(fronteChiuso(c, FILE[0]));
  out.push(fronteChiuso(COL[1], FILE[1]));
  // il vano del cassetto tolto: buio, con le guide sui fianchi
  const [vx0, vx1] = COL[0];
  out.push(buio(sulFronte(vx0 + 1, vx1 - 1, FILE[1][0] + 1, FILE[1][1] - 1, 0)));
  out.push(L([k.segment([vx0 + 1, 0, FILE[1][0] + 4], [vx0 + 1, -6, FILE[1][0] + 4], P), k.segment([vx1 - 1, 0, FILE[1][0] + 4], [vx1 - 1, -6, FILE[1][0] + 4], P)].join(""), { tone: "lo" }));
  // le cerniere delle file: viti agli angoli del fronte
  const viti = [[MOBILE.x + 3, ZOCCOLO + 3], [MOBILE.x + MOBILE.w - 3, ZOCCOLO + 3], [MOBILE.x + 3, CIMA - 3], [MOBILE.x + MOBILE.w - 3, CIMA - 3]];
  out.push(D(viti.map(([x, z]) => at([x, 0, z])), { size: 0.5, tone: "mid" }));
  // il fianco: una specchiatura incisa con la targhetta dentro
  const fx = MOBILE.x + MOBILE.w;
  const riquadro = (a, b, c, d) => k.pathOf([at([fx, a, c]), at([fx, b, c]), at([fx, b, d]), at([fx, a, d])], true);
  out.push(L(riquadro(MOBILE.y + 5, -5, ZOCCOLO + 5, CIMA - 5), { tone: "faint" }));
  out.push(L(riquadro(MOBILE.y + 7, -7, ZOCCOLO + 7, CIMA - 7), { tone: "lo" }));
  const t = { y0: -32, y1: -14, z0: CIMA - 22, z1: CIMA - 14 };
  out.push(`<path class="vt-carta" d="${riquadro(t.y0, t.y1, t.z0, t.z1)}"/>`);
  out.push(L(riquadro(t.y0, t.y1, t.z0, t.z1), { tone: "lo" }));
  out.push(L([0.66, 0.34].map((f) => k.segment([fx, t.y0 + 3, t.z0 + (t.z1 - t.z0) * f], [fx, t.y1 - 3 - f * 4, t.z0 + (t.z1 - t.z0) * f], P)).join(""), { tone: "lo", free: "end" }));
  out.push(D([at([fx, t.y0 + 1.2, (t.z0 + t.z1) / 2]), at([fx, t.y1 - 1.2, (t.z0 + t.z1) / 2])], { size: 0.4, tone: "mid" }));
  out.push(vassoio());
  return out.join("");
}

function ripiano() {
  const out = [];
  // le due guide sotto il ripiano, che escono dalla fessura
  for (const x of [RIPIANO.x + 6, RIPIANO.x + RIPIANO.w - 10]) {
    out.push(S(k.slabOf(piano(x, x + 4, 0, 62, 0.4), RIP_Z - 2.4, 2.4, P, 2, 0.2), { tone: "lo" }));
    out.push(D([at([x + 2, 58, RIP_Z - 2.4])], { size: 0.4, tone: "lo" }));
  }
  out.push(`<path class="iso-halo" d="${k.haloOf(k.insetPlan(RIPIANO, 8), RIP_Z - 30, 1, P)}" style="opacity:.45"/>`);
  out.push(S(k.slabOf(RIPIANO, RIP_Z, RIP_H, P, 3, 0.5), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(RIPIANO, 3.5), BASE, P, 3), { tone: "faint" }));
  // il labbro davanti, con l'incavo per le dita
  const labbro = piano(RIPIANO.x, RIPIANO.x + RIPIANO.w, RIPIANO.y + RIPIANO.d, RIPIANO.y + RIPIANO.d + 2.2, 0.6);
  out.push(S(k.slabOf(labbro, RIP_Z - 2, RIP_H + 4, P, 3, 0.4), { tone: "mid" }));
  const yl = labbro.y + labbro.d;
  out.push(L(k.pathOf([at([-14, yl, BASE + 0.6]), at([-11, yl, BASE - 1.6]), at([11, yl, BASE - 1.6]), at([14, yl, BASE + 0.6])]), { tone: "lo" }));
  // un righello inciso lungo il bordo destro del ripiano
  const yr0 = 8;
  const yr1 = RIPIANO.d - 6;
  const xr = RIPIANO.x + RIPIANO.w - 5;
  const tacche = k.topTicks(yr0, yr1, 4, 5, xr, BASE, [1.4, 2.8], P, "y");
  out.push(L(k.lineOnTop([xr, yr0], [xr, yr1], BASE, P), { tone: "faint" }));
  out.push(L(tacche.minor, { tone: "faint" }), L(tacche.major, { tone: "lo" }));
  // le schede tirate fuori per cercare, e la matita
  out.push(schedaPosata([22, 34], -14, BASE, false));
  out.push(schedaPosata([26, 40], 6, BASE + 0.5, false));
  out.push(schedaPosata([30, 47], 21, BASE + 1));
  out.push(matita([8, 66], -8, 34, BASE + 1.3));
  return out.join("");
}

// Le schede in fila: y crescente = più vicina. Ogni sesta è una guida con la linguetta.
function fila() {
  const ys = [];
  for (let y = DENTRO.y0 + 1.6; y < DENTRO.y1 - 1.2; y += PASSO) if (y + SPESSORE < BUCO[0] || y > BUCO[1]) ys.push(y);
  return ys;
}

function cassetto() {
  const out = [`<path class="iso-halo" d="${k.haloOf(k.insetPlan(CASSETTO, 2), BASE, 0.5, P)}" style="opacity:.7"/>`];
  const { x0, x1, y0, y1 } = DENTRO;
  const top = BASE + ALTO;
  // fondo, schienale e fianco lontano
  out.push(S(k.slabOf(CASSETTO, BASE, 1.2, P, 3, 0.2), { tone: "lo" }));
  out.push(S(k.slabOf(piano(CASSETTO.x, CASSETTO.x + CASSETTO.w, CASSETTO.y, CASSETTO.y + PARETE, 0.5), BASE, ALTO, P, 3, 0.4), { tone: "mid" }));
  out.push(S(k.slabOf(piano(CASSETTO.x, x0, CASSETTO.y, CASSETTO.y + CASSETTO.d, 0.5), BASE, ALTO, P, 3, 0.4), { tone: "mid" }));
  // l'asta, vista solo nel buco fra le schede
  const asta = G.frameAlong([(x0 + x1) / 2, y0, BASE + 5], [0, 1, 0]);
  out.push(S(G.lathe([[BUCO[0] - y0 - 2, 1.1], [BUCO[1] - y0 + 2, 1.1]], asta, P, { rims: "none" }), { tone: "mid", crease: "none" }));
  // le schede
  const guide = new Set();
  const ys = fila();
  ys.forEach((y, i) => { if (i % 6 === 2) guide.add(y); });
  const lati = [0.08, 0.42, 0.74];
  let g = 0;
  for (const y of ys) {
    if (y > FUORI_Y && !out.fuori) { out.push(fuori()); out.fuori = true; }
    const pianoScheda = piano(x0 + 1.2, x1 - 1.2, y, y + SPESSORE, 0.2);
    const guida = guide.has(y);
    out.push(S(k.slabOf(pianoScheda, BASE + 1.2, SCHEDA_H, P, 2), { tone: guida ? "mid" : "hi", crease: "none" }));
    if (guida) {
      const lx = x0 + 1.2 + (x1 - x0 - 2.4 - 13) * lati[g++ % 3];
      out.push(S(k.slabOf(piano(lx, lx + 13, y, y + SPESSORE, 0.6), BASE + 1.2 + SCHEDA_H - 0.2, 4.2, P, 2), { tone: "mid", crease: "none" }));
      out.push(L(k.segment([lx + 2.5, y + SPESSORE, BASE + SCHEDA_H + 3], [lx + 9, y + SPESSORE, BASE + SCHEDA_H + 3], P), { tone: "lo", free: "end" }));
    }
  }
  // fianco vicino e fronte
  out.push(S(k.slabOf(piano(x1, CASSETTO.x + CASSETTO.w, CASSETTO.y, CASSETTO.y + CASSETTO.d, 0.5), BASE, ALTO, P, 3, 0.4), { tone: "mid" }));
  out.push(L(k.lineOnTop([x1 + 1, CASSETTO.y + 4], [x1 + 1, CASSETTO.y + CASSETTO.d - 4], top, P), { tone: "faint" }));
  const fronte = piano(CASSETTO.x - 0.6, CASSETTO.x + CASSETTO.w + 0.6, y1, CASSETTO.y + CASSETTO.d + 0.6, 0.8);
  out.push(S(k.slabOf(fronte, BASE, ALTO + 2, P, 3, 0.6), { tone: "mid" }));
  const yf = fronte.y + fronte.d;
  const cx = CASSETTO.x + CASSETTO.w / 2;
  out.push(portaetichetta(cx, yf, BASE + 13.5, 24, 7));
  out.push(pomolo(cx, yf, BASE + 9, 2.8, 3.4));
  // il dado dell'asta, sotto il pomolo
  out.push(pomolo(cx, yf, BASE + 3.6, 1.5, 1.4));
  out.push(D([[CASSETTO.x + 2, BASE + ALTO - 1.5], [CASSETTO.x + CASSETTO.w - 2, BASE + ALTO - 1.5]].map(([x, z]) => at([x, yf, z])), { size: 0.45, tone: "mid" }));
  return out.join("");
}

// La scheda di fuori: più spessa, più alta, con la linguetta larga al centro. È l'unica parte accesa.
function fuori() {
  const { x0, x1 } = DENTRO;
  const y = FUORI_Y - 0.6;
  const out = [];
  out.push(S(k.slabOf(piano(x0 + 0.8, x1 - 0.8, y, y + 1.2, 0.3), BASE + 1.2, SCHEDA_H + 1, P, 2), { tone: "lit", lit: true, crease: "none" }));
  const lx = (x0 + x1) / 2 - 10;
  out.push(S(k.slabOf(piano(lx, lx + 20, y, y + 1.2, 1), BASE + SCHEDA_H + 2, 6.5, P, 3), { tone: "lit", lit: true, crease: "none" }));
  out.push(L(k.segment([lx + 4, y + 1.2, BASE + SCHEDA_H + 5.3], [lx + 16, y + 1.2, BASE + SCHEDA_H + 5.3], P), { tone: "lit", free: "end" }));
  return out.join("");
}

const corpo = k.figureSvg({
  width: W,
  height: H,
  label: "Uno schedario: nel cassetto le schede dei progetti si aprono e al posto di quello cercato c'è la scheda di fuori.",
  body: [mobile(), ripiano(), cassetto()],
});

// --- dai toni del kit ai colori scritti: resvg non legge le variabili CSS ---

const TEMI = {
  scuro: {
    paper: "#0e1723", face: "#16243a", top: "#162131", shade: ["#0a111b", "#0c1520", "#0f1926", "#121d2c"],
    litTop: "#1d3556", litShade: "#16294a", hi: "#c4ccd6", mid: "#5d6e86", lo: "#33445a", faint: "#1f2e43", lit: "#8cc2ff",
    halo: "#02050a", haloOp: 0.9, dot: "#e2eaf4", buio: "#05080c", carta: "#1b2430",
  },
  chiaro: {
    paper: "#fbfbfa", face: "#ffffff", top: "#ffffff", shade: ["#dcdcd9", "#e5e5e2", "#ededea", "#f4f4f1"],
    litTop: "#eef5ff", litShade: "#d9e8ff", hi: "#2a2e35", mid: "#868b93", lo: "#b4b8be", faint: "#d6d8d4", lit: "#0b5fff",
    halo: "#8a8a80", haloOp: 0.32, dot: "#3a3e45", buio: "#c9cac6", carta: "#f1f1ee",
  },
};
const PESO = 0.75;
const DOT = { hi: 0.85, mid: 0.45, lo: 0.22, faint: 0.12 };

function colora(svg, c) {
  let s = svg.replace(/ class="iso-svg"/, "").replace(/ role="img"/, "");
  // i gruppi accesi: fill e ombre coi toni "lit"
  s = s.replace(/<g class="iso-solid"( data-lit="")?( data-seamless="")?>([\s\S]*?)<\/g>/g, (_m, lit, seam, dentro) => {
    const tinta = (sh) => (lit ? (sh === "top" ? c.litTop : c.litShade) : sh === "top" ? c.top : c.shade[sh]);
    const r = dentro
      .replace(/<path class="iso-fill"/g, `<path fill="${lit ? c.face : c.paper}"`)
      .replace(/<path class="iso-shade" data-shade="(\d)"/g, (_x, n) => `<path fill="${tinta(Number(n))}"${seam ? ` stroke="${tinta(Number(n))}" stroke-width="0.4" stroke-linejoin="round"` : ""}`)
      .replace(/<path class="iso-top"/g, `<path fill="${tinta("top")}"${seam ? ` stroke="${tinta("top")}" stroke-width="0.4"` : ""}`)
      .replace(/<path class="iso-line iso-edge" data-tone="(\w+)"/g, (_x, tone) => `<path fill="none" stroke="${lit ? c.lit : c[tone]}" stroke-width="${PESO}" stroke-linecap="round" stroke-linejoin="round"`);
    return `<g>${r}</g>`;
  });
  s = s.replace(/<path class="iso-line(?: [\w-]+)*" data-tone="(\w+)"(?: data-free="\w+")?/g, (_x, tone) => `<path fill="none" stroke="${c[tone]}" stroke-width="${PESO}" stroke-linecap="round" stroke-linejoin="round"`);
  s = s.replace(/<g class="iso-dots" data-tone="(\w+)">/g, (_x, tone) => `<g fill="${c.dot}" opacity="${DOT[tone] ?? 0.32}">`);
  s = s.replace(/<path class="iso-halo"( d="[^"]*")( style="opacity:([\d.]+)")?\/>/g, (_x, d, _st, op) => `<path fill="${c.halo}" opacity="${(c.haloOp * Number(op ?? 1)).toFixed(2)}" filter="url(#alone)" transform="translate(0 3)"${d}/>`);
  s = s.replace(/<path class="vt-buio"/g, `<path fill="${c.buio}"`).replace(/<path class="vt-carta"/g, `<path fill="${c.carta}"`);
  s = s.replace(/<path class="iso-[^"]*"[^>]*d=""\/>/g, "");
  const filtro = `<defs><filter id="alone" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="${(5 * W / 400).toFixed(1)}"/></filter></defs>`;
  s = s.replace(/(<svg[^>]*?)>/, `$1 width="${W}" height="${H}">${filtro}`);
  if (/class="|var\(/.test(s)) throw new Error("resta una classe o una variabile CSS: " + (s.match(/.{60}(class="|var\().{40}/) ?? [""])[0]);
  return s;
}

const IMG = join(QUI, "../arturo/mods/arturo/img");
const scritti = [];
for (const [nome, c] of Object.entries(TEMI)) {
  const file = join(IMG, `vuoto-${nome}.svg`);
  writeFileSync(file, colora(corpo, c) + "\n");
  scritti.push(file);
}
console.log("scritti:", scritti.map((f) => f.split("/").slice(-1)[0]).join(", "), `(${W}×${H})`);
if (process.argv.includes("--png")) {
  const dir = mkdtempSync(join(process.env.CLAUDE_JOB_DIR ? join(process.env.CLAUDE_JOB_DIR, "tmp") : tmpdir(), "vuoto-"));
  for (const f of scritti) {
    const png = join(dir, f.split("/").slice(-1)[0].replace(".svg", ".png"));
    execFileSync("rsvg-convert", ["-z", "3", "-o", png, f]);
    console.log("anteprima:", png);
  }
}
