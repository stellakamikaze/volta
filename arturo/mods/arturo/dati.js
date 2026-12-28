// I dati di Arturo per Herdr: todo, progetti, spazi, le sessioni lette dal disco e i comandi della sonda.
// Dove sta Arturo e come si chiama sta in config.js, le schede delle sessioni in terminali.js, il registro in registro.js.
// Le aperture (schede che agganciano, nascite, apri e nuova) stanno in aperture.js, che importa da qui.
// Tutte le parti del mod leggono da qui, così dicono le stesse cose con le stesse parole.

import { shared, spaces, readTextFile, exec, writeTextFile, appHome, notify } from "herdr";
import { arturo, config, cacheVolta, casaClaude, esito } from "./config.js";
import { registra } from "./registro.js";
import { slug, progettoDi, normalizza, nomeMacchina as nomeMacchinaDi } from "./sessioni.js";
import { statoSpazio } from "./terminali.js";
import { tettoDi, entroDi } from "./tetti.js";
import { leggiAree, leggiOrdine } from "./reparti.js";

export const todo = (args) => arturo("todo", args, "Non riesco a leggere i todo di Arturo.");

// Rispondi, Risolta e Scarta del velo: arturo note <verbo> <id> --chi <chi di arturo.json>. La CLI riscrive
// nota.json rileggendolo se è cambiato, e porta il gesto sul todo: velo e Claude chiudono con lo stesso codice.
export const gestoNota = async (verbo, id, testo) => {
  const t = String(testo ?? "").trim();
  return arturo("note", [verbo, id, "--chi", (await config()).chi, "--json", ...(t ? ["--", t] : [])],
    "Non riesco a scrivere la nota con arturo note.");
};

// Lo slug come lo fa Arturo: la copia sola sta in sessioni.js (slug, progettoDi).
export { slug };

// Lo spazio che raccoglie le sessioni senza progetto (aggancia). Fino al 12/11/2026 si chiamava "Volta";
// dal 17/11/2026 "volta" è lo slug del progetto Volta (prima herdr-arturo), e uno spazio "Volta" è il suo.
export const SPAZIO_LIBERO = "Senza progetto";
export const libero = (nome) => slug(nome) === "senza-progetto";

// Il nome del progetto dello spazio `s`, o null. Uno spazio è un progetto se ha un nome scritto e non è lo spazio
// libero, dovunque stia (#5802): todo e note si leggono da qui per nome, anche se lo spazio è su un'altra macchina.
// Lo usano le note, la testata e l'elenco dei progetti (#5812, 26/12/2026): prima guardavano solo questo computer.
export const nomeSpazio = (s) => (s?.named && !libero(s.name) ? s.name : null);

// Lo stesso, come slug: è il progetto del pannello Da fare.
export const progettoSpazio = (s) => { const n = nomeSpazio(s); return n === null ? null : slug(n); };

// La chiave di un progetto: un nome alternativo ("volta-celeste") porta alla chiave della scheda ("volta"),
// così il progetto trova il suo spazio e non uno che ha per nome l'alternativo (progettoDi di sessioni.js).
export const canonico = (nome) => progettoDi(nome, shared("arturo.progetti")).chiave;

// Lo spazio di Herdr di un progetto: quello su questo computer col nome del progetto, anche se lo spazio
// porta un nome alternativo ("herdr-arturo" o "volta-celeste" per volta). Lo spazio libero non è mai di un
// progetto. La mappa dei progetti si legge una volta.
// `macchina`: lo spazio del progetto su quella macchina di Herdr (aggancia, #5802), invece che qui.
// `progetti`: la mappa arturo.progetti già letta dal chiamante, per non copiarla di nuovo (#7033).
export function spazio(nome, macchina = null, progetti = undefined) {
  const m = progetti !== undefined ? progetti : shared("arturo.progetti");
  const k = progettoDi(nome, m).chiave;
  const dove = (s) => (macchina ? s.machine === macchina : !s.machine);
  return k ? spaces().find((s) => dove(s) && !libero(s.name) && progettoDi(s.name, m).chiave === k) : undefined;
}

// Lo spazio del progetto dovunque sia: quello di questo computer, altrimenti quello nel core di un'altra macchina.
export function spazioOvunque(nome, progetti = undefined) {
  const m = progetti ?? shared("arturo.progetti");
  return spazio(nome, null, m) ?? spaces().map((x) => x.machine).filter(Boolean).map((h) => spazio(nome, h, m)).find(Boolean);
}

export const PAROLE = {
  tu: "Tocca a te",
  decidi: "Decidi tu, poi fa Arturo",
  io: "Ci pensa Arturo",
  fermo: "Fermi",
};

// Il nome di un progetto per le persone: il titolo della fonte, altrimenti lo slug ripulito
// ("due-monti" → "Due monti", "uf" → "UF").
export function bello(p) {
  if (p?.titolo) return p.titolo;
  const s = String(p?.nome ?? p ?? "").replace(/\s*\((commessa|area):[^)]*\)\s*$/, "");
  if (/[A-Z]/.test(s)) return s;
  const parole = s.split(/[-_\s]+/).filter(Boolean).map((w) => (w.length <= 2 ? w.toUpperCase() : w));
  const t = parole.join(" ");
  return t ? t[0].toUpperCase() + t.slice(1) : "Senza nome";
}

// Il titolo di un todo come si legge: via le code tecniche (percorsi, opzioni, rimandi a piani).
export function titoloTodo(t) {
  let s = String(t ?? "");
  s = s.replace(/\s*\(([^()]*)\)/g, (m, dentro) => (/[\/~#]|--|https?:|\.(md|py|sh|js|json)\b/.test(dentro) || dentro.length > 48 ? "" : m));
  s = s.replace(/\s*(Piano|Vedi|Fonte|Rif\.?)\s+[~\/][^\s]*.*$/i, "");
  // Solo i percorsi veri (~/x, /a/b): un comando come /fine o una pagina come /en/ resta, è parte della frase.
  s = s.replace(/\s+(~\/|\/[\w.-]+\/[\w.-])[\w.\/-]*/g, "");
  s = s.replace(/\s+/g, " ").replace(/\s+([,.;:])/g, "$1").replace(/[\s,;:]+$/, "").trim();
  if (s.length > 140) s = s.slice(0, 140).replace(/\s+\S*$/, "") + "…";
  return s ? s[0].toUpperCase() + s.slice(1) : String(t ?? "");
}

// La frase di un progetto: prima la sessione viva, poi la riga scritta da Arturo, poi i conti.
export function frase(stato, p) {
  if (stato === "blocked") return { testo: "Ti aspetta", colore: "blocked" };
  if (stato === "working") return { testo: "Sta lavorando", colore: "working" };
  if (stato === "done") return { testo: "Ha finito", colore: "done" };
  if (p) {
    if (p.riga && !p.calcolato) return { testo: p.riga.replace(/\s+$/, ""), colore: "muted" };
    if (p.tu) return { testo: `${p.tu} todo ${p.tu > 1 ? "toccano" : "tocca"} a te`, colore: "muted" };
    if (p.decidi) return { testo: `${p.decidi} ${p.decidi > 1 ? "scelte aspettano" : "scelta aspetta"} te`, colore: "muted" };
    if (p.io) return { testo: "Va avanti con Arturo", colore: "muted" };
    if (p.fermo) return { testo: "Fermo", colore: "muted" };
  }
  if (stato === "idle") return { testo: "Aspetta un tuo comando", colore: "muted" };
  return { testo: "Niente da fare", colore: "dim" };
}

// La chiave di un progetto: lo slug per /inizio e per lo spazio di Herdr, altrimenti il nome.
export const chiave = (p) => slug(p.slug || p.nome);

// Un progetto può avere più nomi nella fonte dei task (la commessa e l'area: "gare (commessa:31)" e "gare"). La
// voce `v` li tiene tutti in `nomi` e somma i conti: prima restava il primo, e il pannello Da fare perdeva i todo
// degli altri (#7699). `nome` serve a scrivere: con più nomi è la chiave del progetto, perché gli altri possono essere
// di un progetto unito a questo, e il todo nuovo finirebbe lì (#7702). La riga scritta vince sulla calcolata.
function stessoProgetto(v, p, c) {
  v.nomi.push(p.nome);
  for (const g of ["tu", "decidi", "io", "fermo"]) v[g] += c?.[g] ?? 0;
  v.nome = v.chiave;
  if (v.calcolato && !p.calcolato && p.riga) { v.riga = p.riga; v.calcolato = false; }
}

// Più viste di `arturo todo` in una: i gruppi per tipo, senza doppioni, e i blocchi dei progetti in fila.
export function unisciViste(viste) {
  if (viste.length === 1) return viste[0];
  const visti = new Set();
  const gruppi = new Map();
  for (const g of viste.flatMap((v) => v?.gruppi ?? [])) {
    if (!gruppi.has(g.tipo)) gruppi.set(g.tipo, { ...g, todo: [] });
    for (const t of g.todo ?? []) if (!visti.has(t.id)) { visti.add(t.id); gruppi.get(g.tipo).todo.push(t); }
  }
  return { ...viste[0], gruppi: [...gruppi.values()], progetti: viste.flatMap((v) => v?.progetti ?? []) };
}

// I todo di un progetto, sotto tutti i suoi nomi, o di tutti i progetti con p = TUTTI (il pannello nel Direttore).
// Senza un progetto la vista è null.
export const TUTTI = "*";
export async function todoDi(p) {
  if (!p) return { ok: true, json: null };
  if (p === TUTTI) return todo(["--json"]);
  const v = shared("arturo.progetti")?.[p];
  const r = await Promise.all((v?.nomi ?? [v?.nome ?? p]).map((n) => todo(["--progetto", n, "--json"])));
  return r.find((x) => !x.ok) ?? { ...r[0], json: unisciViste(r.map((x) => x.json)) };
}

// Tutti i progetti: la vista di Arturo (titolo, categoria, riga), i conti per chi agisce, la memoria
// di Arturo (extra.memoria) e gli spazi aperti. Ogni voce: { chiave, titolo, categoria, riga, tu, decidi, io, fermo, stato, aperto }.
export function progetti(vista, extra = {}) {
  const per = new Map();
  const conti = new Map();
  for (const g of vista?.gruppi ?? []) for (const t of g.todo ?? []) {
    const c = conti.get(t.progetto) ?? { tu: 0, decidi: 0, io: 0, fermo: 0 };
    c[g.tipo] = (c[g.tipo] ?? 0) + 1;
    conti.set(t.progetto, c);
  }
  // La memoria di Arturo (extra.memoria, da arturo progetti): un nome alternativo porta alla voce del suo
  // progetto, così il nome di prima nella fonte dei task e lo slug negli handoff sono una riga sola.
  const memoria = Array.isArray(extra.memoria) ? extra.memoria : null;
  const capo = new Map();
  for (const m of memoria ?? []) for (const a of m.alias ?? []) capo.set(a, m.slug);
  for (const p of vista?.progetti ?? []) {
    const k = capo.get(chiave(p)) ?? chiave(p);
    if (!k) continue;
    if (per.has(k)) { stessoProgetto(per.get(k), p, conti.get(p.nome)); continue; }
    per.set(k, { ...p, nomi: [p.nome], ...(conti.get(p.nome) ?? { tu: 0, decidi: 0, io: 0, fermo: 0 }), chiave: k, titolo: bello(p), categoria: p.categoria || "" });
  }
  const conCategorie = [...per.values()].some((v) => v.categoria);
  // I progetti della memoria senza todo aperti: stato e prossimo passo vengono dall'ultimo handoff. Quelli
  // con l'ultimo handoff più vecchio di un mese vanno in fondo (ferma); una cartella che Arturo non
  // conosce ancora (niente handoff, niente riga, niente titolo) resta fra le "Altre cartelle".
  const limite = giorniPrima(vista?.oggi, FERMA_GG);
  for (const m of memoria ?? []) {
    if (!m?.slug) continue;
    const v = per.get(m.slug);
    // il titolo della memoria (scheda del progetto, poi fonte) vince sul nome ricavato dallo slug
    if (v) { v.alias = m.alias ?? []; v.data = m.data || ""; v.macchine = m.macchine ?? []; if (m.titolo) v.titolo = m.titolo; continue; }
    const noto = Boolean(m.handoff || m.riga || m.titolo);
    per.set(m.slug, { chiave: m.slug, nome: m.cartella ? m.nome : m.slug, titolo: m.titolo || bello(m.nome || m.slug),
      categoria: m.categoria || (noto || !conCategorie ? "" : "Altre cartelle"), riga: m.riga ?? "", calcolato: !m.riga,
      tu: 0, decidi: 0, io: 0, fermo: 0, cartella: Boolean(m.cartella), alias: m.alias ?? [], data: m.data || "", macchine: m.macchine ?? [],
      ferma: noto && Boolean(limite) && (m.data || "") < limite });
  }
  // Con un Arturo senza il comando: le cartelle della base dei progetti senza todo, come prima.
  for (const nome of memoria ? [] : extra.cartelle ?? []) {
    const k = slug(nome);
    if (!k || per.has(k)) continue;
    const st = extra.stati?.[nome] ?? extra.stati?.[k];
    per.set(k, { chiave: k, nome, titolo: bello(nome), categoria: conCategorie ? "Altre cartelle" : "", riga: st?.riga ?? "", calcolato: !st?.riga, tu: 0, decidi: 0, io: 0, fermo: 0, cartella: true });
  }
  const noti = shared("arturo.progetti");
  for (const s of spaces()) {
    if (!nomeSpazio(s)) continue;
    const k = progettoDi(s.name, noti).chiave;
    if (!per.has(k)) per.set(k, { chiave: k, nome: s.name, titolo: bello(s.name), categoria: "", tu: 0, decidi: 0, io: 0, fermo: 0 });
  }
  // Gli spazi si leggono una volta sola: spaces() attraversa il confine con Herdr, e chiamarlo due volte
  // per ognuna delle cento e più voci (cartelle della base comprese) sfora i 50 ms del render.
  // Uno spazio di questo computer vince su quello di un'altra macchina, come in spazioOvunque().
  const aperti = new Map();
  for (const s of spaces()) if (!libero(s.name)) { const k = progettoDi(s.name, noti).chiave; if (!aperti.has(k) || (aperti.get(k).machine && !s.machine)) aperti.set(k, s); }
  return [...per.values()]
    .map((v) => { const s = aperti.get(v.chiave); return { ...v, stato: statoSpazio(s), aperto: Boolean(s) }; })
    // L'ordine non cambia da solo (23/11/2026, richiesta: "l'ordine dei progetti non deve cambiare"): per
    // titolo. Prima lo stato dello spazio (lavora, aspetta, finito), i todo e l'ultimo handoff lo rimescolavano
    // a ogni giro. Le sezioni restano: un progetto passa in Adesso quando apri il suo spazio.
    .sort((a, b) => a.titolo.localeCompare(b.titolo, "it") || a.chiave.localeCompare(b.chiave));
}

// Dopo quanti giorni dall'ultimo handoff un progetto senza todo aperti scende fra le ferme.
const FERMA_GG = 30;
export const FERME = "Ferme da più di un mese";

// La data di N giorni prima di `oggi` (AAAA-MM-GG), o "" se oggi non si legge.
export function giorniPrima(oggi, n) {
  const d = new Date(`${String(oggi ?? "").slice(0, 10)}T12:00:00Z`);
  if (Number.isNaN(d.getTime())) return "";
  d.setUTCDate(d.getUTCDate() - n);
  return d.toISOString().slice(0, 10);
}

// I progetti in sezioni: "Adesso" (conversazioni aperte), poi le categorie della fonte.
export function sezioni(lista) {
  const adesso = lista.filter((p) => p.aperto);
  const ferme = lista.filter((p) => !p.aperto && p.ferma);
  const resto = lista.filter((p) => !p.aperto && !p.ferma);
  const per = new Map();
  for (const p of resto) {
    const c = p.categoria || "Progetti";
    if (!per.has(c)) per.set(c, []);
    per.get(c).push(p);
  }
  const out = [];
  if (adesso.length) out.push({ titolo: "Adesso", progetti: adesso });
  const cat = [...per.entries()].sort((a, b) => (a[0] === "Altre cartelle") - (b[0] === "Altre cartelle") || (a[1].length === b[1].length ? a[0].localeCompare(b[0]) : b[1].length - a[1].length));
  if (cat.length === 1 && !adesso.length) out.push({ titolo: "I tuoi progetti", progetti: cat[0][1] });
  else for (const [c, l] of cat) out.push({ titolo: c, progetti: l });
  // In fondo e chiusa: la barra la apre con un clic.
  if (ferme.length) out.push({ titolo: FERME, progetti: ferme, chiusa: true });
  return out;
}

// Le sessioni di tutte le macchine come le elenca Volta (sessioni.json in cacheVolta(), scritto da
// volta_sonda.py ogni 30 s), chiuse comprese: la ricerca di ⌘K (apri.js) le legge da qui, perché la
// finestra è un'altra copia del mod e non vede l'elenco della barra. Senza file: [].
export async function sessioniVolta() {
  return (await elencoVolta()).sessioni;
}

// L'elenco intero di Volta ({ macchine, sessioni }), l'unica lettura del file (#6911) oltre a quella della barra (leggi
// di volta.js, che lo tiene in memoria e lo rilegge quando cambia): le macchine portano `nascita` quando non fanno
// partire sessioni (riparteAlClic di sessioni.js). Vuoto se il file non si legge.
export async function elencoVolta() {
  try {
    const d = normalizza(JSON.parse((await readTextFile(`${cacheVolta()}/sessioni.json`)) ?? "{}"));
    return { macchine: d.macchine, sessioni: d.sessioni };
  } catch {
    return { macchine: [], sessioni: [] };
  }
}

// Gli handoff delle macchine che non rispondono (salvaHandoff di volta.js): ~/.cache/volta-handoff per la
// finestra vera, <appHome>/cache/volta-handoff per una copia di prova. Fuori da cacheVolta(): un file
// nuovo lì fa rileggere l'elenco. giu.json tiene l'ora della caduta di ogni macchina fra una ricarica
// del mod e l'altra. writeTextFile vuole la cartella: la crea il Python di arturo.json.
export const cartellaHandoff = () => cacheVolta("volta-handoff");
export async function creaCartella(cartella, py) {
  try { await exec(py ?? (await config()).python, ["-c", "import os,sys; os.makedirs(sys.argv[1], exist_ok=True)", cartella], { timeout: tettoDi("riga") }); }
  catch (e) { registra("cartella", { esito: "errore", errore: String(e?.message ?? e).slice(0, 120) }); }
}
export async function leggiGiu() {
  try { const d = JSON.parse((await readTextFile(`${cartellaHandoff()}/giu.json`)) ?? "{}"); return d && typeof d === "object" ? d : {}; }
  catch { return {}; }
}
// Il giudice voluto dall'ultimo G dell'Orchestratore (22/11/2026): { stato, quando, mancanti }, con gli host che
// G non ha raggiunto. rimettiGiudice di giudice.js lo rimette su quelle macchine quando tornano. Sta accanto a giu.json.
export async function leggiGiudiceVoluto() {
  try { const d = JSON.parse((await readTextFile(`${cartellaHandoff()}/giudice.json`)) ?? "null"); return d && typeof d === "object" ? d : null; }
  catch { return null; }
}
export async function scriviGiudiceVoluto(voluto, py) {
  const file = `${cartellaHandoff()}/giudice.json`;
  try {
    await creaCartella(cartellaHandoff(), py);
    const prima = await readTextFile(file).catch(() => null);
    await writeTextFile(file, JSON.stringify(voluto), prima ?? null);
  } catch { /* un'altra finestra l'ha scritto nel frattempo: vale il suo */ }
}
export async function scriviGiu(giu, py) {
  const file = `${cartellaHandoff()}/giu.json`;
  try {
    await creaCartella(cartellaHandoff(), py);
    const prima = await readTextFile(file).catch(() => null);
    await writeTextFile(file, JSON.stringify(giu), prima ?? null);
  } catch { /* un'altra finestra l'ha scritto nel frattempo: vale il giro dopo */ }
}

// Il primo tempo del congedo: volta_sonda.py congeda (stop, poi la ripresa con /fine) sulla macchina della
// sessione. { ok } oppure { errore }. Attese: ATTESA_AZIONE più ATTESA_SERVIZIO più ATTESA_NASCITA.
export async function congedaSessione(c) {
  const cfg = await config();
  try {
    const r = await exec(cfg.python, [cfg.volta, ...entroDi("congeda"), "congeda", c.host ?? "qui", c.id, c.sessionId, ...(c.cartella ? ["--cartella", c.cartella] : []), ...(c.auto ? ["--auto"] : [])], { timeout: tettoDi("congeda") });
    return esito(r);
  } catch (e) {
    // `irraggiungibile` (#6904): la macchina non ha risposto, /fine non è partito e il congedo riprova
    return { errore: `${c.macchina ?? nomeMacchina(c.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})`, irraggiungibile: true };
  }
}

// Il nome di una macchina di "Nasce su" per le persone: "qui" è il nome vero di questa macchina, letto
// dall'elenco che volta.js pubblica (nomeMacchina di sessioni.js).
export const nomeMacchina = (m) => nomeMacchinaDi(m, shared("arturo.volta.macchine"));

// I nomi dati da Volta alle schede (daRinominare di aggancio.js, #6339): il `visti` del giro, su disco, così
// una ricarica del mod non li dimentica. Senza file, o con un file rotto: {}.
const fileNomiSchede = () => `${cacheVolta()}/nomi-schede.json`;
export async function leggiNomiSchede() {
  try {
    const d = JSON.parse((await readTextFile(fileNomiSchede())) ?? "{}");
    return d && typeof d === "object" && !Array.isArray(d) ? d : {};
  } catch { return {}; }
}

// Scrive `visti` solo se è cambiato dal file letto; false se non ci è riuscita (resta quello in memoria).
export async function salvaNomiSchede(visti) {
  try {
    const prima = await readTextFile(fileNomiSchede()).catch(() => null);
    const dati = JSON.stringify(visti ?? {});
    if (prima !== dati) await writeTextFile(fileNomiSchede(), dati, prima ?? null);
    return true;
  } catch { return false; }
}

// I reparti della colonna (#7946, reparti.js): le aree di cartelle.json, che è di Arturo e qui si legge soltanto, e
// l'ordine scelto a mano in reparti.json. Un file che manca o non si legge vale come vuoto.
const fileProgetti = async (nome) => `${await casaClaude()}/data/progetti/${nome}.json`;
const leggiJson = (testo) => { try { return JSON.parse(testo ?? "null"); } catch { return null; } };
const testoDi = (file) => readTextFile(file).catch(() => null);
export async function leggiReparti() {
  const [aree, ordine] = await Promise.all(["cartelle", "reparti"].map(async (n) => leggiJson(await testoDi(await fileProgetti(n)))));
  return { aree: leggiAree(aree), ordine: leggiOrdine(ordine) };
}

// Scrive in reparti.json ciò che `cambia` fa del file letto adesso (ordineDopo, rinominaReparto, nuovoReparto o
// eliminaReparto di reparti.js); con null non c'è niente da scrivere e vale il file com'è. Herdr rifiuta la scrittura se il
// file è cambiato dopo la lettura (un'altra finestra, il giro di git): si rilegge e si riprova. Torna { ordine } o { errore }.
export async function scriviReparti(cambia) {
  const file = await fileProgetti("reparti");
  let errore = "";
  for (let i = 0; i < 3; i++) {
    const prima = await testoDi(file);
    const dopo = cambia(leggiJson(prima));
    if (!dopo) return { ordine: leggiOrdine(leggiJson(prima)) };
    try {
      // una voce per riga: due macchine che spostano progetti diversi si uniscono da sole in git
      await writeTextFile(file, `${JSON.stringify(dopo, null, 2)}\n`, prima ?? null);
      return { ordine: leggiOrdine(dopo) };
    } catch (e) { errore = String(e?.message ?? e).slice(0, 160); }
  }
  return { errore };
}

// Rinomina e Cambia progetto (#5292): volta_sonda.py rinomina o progetto scrive il nome o il progetto
// sulla macchina della sessione, con fonte "persona". Vuole il sessionId intero: i file della cache
// portano quello. `opzioni`: ["--portato"] quando Claude Code ha già il nome. { ok } oppure { errore }.
export async function cambiaSessione(s, cosa, valore, opzioni = []) {
  const c = await config();
  try {
    const r = await exec(c.python, [c.volta, ...entroDi("cambia"), cosa === "nome" ? "rinomina" : "progetto", s.host ?? "qui", s.sessionId, ...opzioni,
      ...(valore ? ["--", valore] : [])], { timeout: tettoDi("cambia") });
    return esito(r);
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

// I progetti dalla memoria che la persona ha già (arturo progetti --json): cartelle, handoff, righe di
// stato e catalogo della fonte dei task, uniti da Arturo. null se l'Arturo installato non ha il comando:
// chi chiama ricade sulle cartelle.
export async function progettiMemoria() {
  const r = await arturo("progetti", ["--json"], "");
  return r.ok && Array.isArray(r.json?.progetti) ? r.json.progetti : null;
}

// I nomi fra cui scegliere in "Apri un progetto" e "Cambia progetto", dal più recente: la memoria, o le
// cartelle con un Arturo che non ha ancora il comando.
export async function nomiProgetti() {
  const m = await progettiMemoria();
  return m ? m.map((p) => (p.cartella ? p.nome : p.slug)).filter(Boolean) : cartelle();
}

// Le cartelle della base dei progetti, dalla più recente. Python e non `ls`, che su Windows non c'è (#7492);
// in JSON, così un nome con gli accenti arriva intero da ogni console.
// Se la persona ha diviso la cartella in aree (data/progetti/cartelle.json nella cartella di Claude, lo stesso
// elenco che legge Arturo, #7665) scende nelle aree: un'area non è un progetto, e una cartella che nell'area ha
// un nome corto ("deck" dentro "rossi") esce col nome dell'elenco. Senza elenco resta il primo livello.
export const LEGGI_CARTELLE = [
  "import json, os, sys",
  "base, aree, posti = sys.argv[1], set(), {}",
  "try:",
  "    with open(os.path.join(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'), 'data', 'progetti', 'cartelle.json'), encoding='utf-8') as fh:",
  "        d = json.load(fh)",
  "    for a in d.get('aree') or []:",
  "        p = [x for x in str(a.get('id')).split('/') if x]",
  "        aree |= {'/'.join(p[:n]) for n in range(1, len(p) + 1)}",
  "    g = {}",
  "    for n, v in (d.get('cartelle') or {}).items():",
  "        g.setdefault((v.get('area'), v.get('progetto') or n), []).append(n)",
  "    for (a, p), nn in g.items():",
  "        if len(nn) > 1: aree.add('%s/%s' % (a, p))",
  "        for n in nn: posti['%s/%s' % (a, p) if len(nn) == 1 else '%s/%s/%s' % (a, p, d['cartelle'][n].get('nome') or n)] = n",
  "except Exception: aree, posti = set(), {}",
  "o = {}",
  "def giro(rel, fondo):",
  "    try: voci = os.listdir(os.path.join(base, rel))",
  "    except OSError: return",
  "    for n in voci:",
  "        r = rel + '/' + n if rel else n",
  "        p = os.path.join(base, r)",
  "        try:",
  "            if n[0] in '._' or not os.path.isdir(p): continue",
  "            if r in aree and fondo < 6: giro(r, fondo + 1)",
  "            else: o[posti.get(r, n)] = min(o.get(posti.get(r, n), 0), -os.path.getmtime(p))",
  "        except OSError: pass",
  "giro('', 0)",
  "print(json.dumps([n for _, n in sorted((t, n) for n, t in o.items())]))",
].join("\n");
export async function cartelle() {
  try {
    const c = await config();
    const r = await exec(c.python, ["-c", LEGGI_CARTELLE, c.base], { timeout: tettoDi("riga") });
    return r.code === 0 ? JSON.parse(r.stdout) : [];
  } catch {
    return [];
  }
}

// Un gesto su una sessione di Volta (sessioni.js azioni): volta_sonda.py azione, qui o via herdr-core.
// Torna { righe } per l'anteprima, { ok, testo } per gli altri, { errore } se non va.
// Riavvia accende prima il servizio di Claude (#5215): aspetta ATTESA_SERVIZIO più ATTESA_AZIONE di
// volta_sonda.py, più 30 s; gli altri gesti ATTESA_AZIONE più 30 s (il banco HZ42 tiene i conti).
// `congedo`: lo stop o l'rm li chiede il congedo, non la persona. Lo stop passa allora dal controllo fresco
// di volta_sonda.py (#5636): con un'altra scheda che la aggancia torna { errore, rifiutata }.
// `seFerma`: lo stop della chiusura automatica si rifiuta anche se la sessione si è rimessa al lavoro (#7885).
export async function azioneSessione(s, verbo, { congedo = false, seFerma = false } = {}) {
  const c = await config();
  try {
    const r = await exec(c.python, [c.volta, ...entroDi(verbo === "respawn" ? "respawn" : "azione"), "azione", s.host ?? "qui", verbo, s.id, ...(congedo ? ["--congedo"] : []), ...(seFerma ? ["--se-ferma"] : [])], { timeout: tettoDi(verbo === "respawn" ? "respawn" : "azione") });
    return esito(r);
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

// Il contesto di un progetto per la finestra di contestoui.js: `arturo contesto <slug> --json` (le fonti
// che /inizio legge, nell'ordine). { ok, json } oppure { ok: false, errore }; un Arturo senza il comando
// risponde con un errore che la finestra mostra.
export async function contestoProgetto(progetto) {
  return arturo("contesto", [String(progetto ?? ""), "--json"], "Arturo non risponde");
}

// I giudizi del capo sulle carte delle sessioni e la misura della settimana (#5723): `volta_capo.py prendi
// <capo>` legge carte-uf.json dal capo con herdr-core, ne tiene una copia e, col capo giù, rende l'ultima con
// vecchia: true. { letto, carte (sempre vuota), giudizi, misura, vecchia?, errore? } oppure null se lo script
// non risponde.
export async function prendiCarteUf() {
  try {
    const c = await config();
    const r = await exec(c.python, [`${appHome()}/mods/arturo/volta_capo.py`, ...entroDi("capo"), "prendi", c.capo], { timeout: tettoDi("capo") });
    const d = JSON.parse(String(r.stdout ?? "").trim().split("\n").pop() || "null");
    return d && Array.isArray(d.carte) ? d : null;
  } catch {
    return null;
  }
}

// cmd legge questi caratteri come suoi segni: un percorso che li porta passa da rundll32, senza cmd
// (9/12/2026, revisione: "a&calc" apriva il pezzo prima e lanciava calc).
export const SEGNI_CMD = /[&|^%<>()"!]/;

// "Apri" di una fonte del contesto: il file nel programma di sistema (open sul Mac, start su Windows).
export async function apriFile(percorso) {
  if (!percorso) return;
  // un indirizzo https non dice il sistema: lo dice la cartella dell'app (#7503)
  const win = /^[A-Za-z]:[\\/]/.test(percorso.startsWith("https://") ? appHome() : percorso) || percorso.includes("\\");
  try {
    const r = !win ? await exec("open", [percorso], { timeout: tettoDi("sistema") })
      : SEGNI_CMD.test(percorso) ? await exec("rundll32", ["url.dll,FileProtocolHandler", percorso], { timeout: tettoDi("sistema") })
      : await exec("cmd", ["/c", "start", "", percorso], { timeout: tettoDi("sistema") });
    if (r.code !== 0) notify({ title: "Non riesco ad aprire il file", body: percorso, level: "warning" });
  } catch {
    notify({ title: "Non riesco ad aprire il file", body: percorso, level: "warning" });
  }
}
