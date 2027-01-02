// Le operazioni di Arturo sui progetti, chieste dai dialoghi di Volta: unisci due doppioni (anche a lotti),
// rinomina, crea un progetto nuovo, ripara un'unione non riuscita e tieni gli scarti dei doppioni.
// Staccate da dati.js il 27/11/2026 (#5585): dati.js resta la base, con arturo() in config.js.

import { exec, readTextFile, writeTextFile, appHome, notify, shared, setShared } from "herdr";
import { slug, nomeProgetto as nomeProgettoDi } from "./sessioni.js";
import { leggiUnione, vistaUnione, percheNonUnire, eliminazione, UNIONE_PROVA_MS, UNIONE_MS, smistaUnione, testoRipara, comandoArturo, riparaLibera, chiaveRipara, UNIONE_RIPROVA_MS } from "./progetti-logica.js";
import { tettoDi } from "./tetti.js";
import { annota, pausa, registra } from "./registro.js";
import { arturo, cacheVolta, casaClaude, conBase, config, prima } from "./config.js";
import { canonico } from "./dati.js";
import { nasciSu } from "./aperture.js";

// Unisci due progetti doppioni (#6187): arturo progetti unisci PERDENTE VINCITORE [--prova] --json, letto da
// vistaUnione di progetti-logica.js. Con `prova` Arturo conta e non scrive niente. Arturo esce 2 col motivo in JSON
// quando rifiuta: per questo non passa da arturo(), che di un'uscita diversa da 0 tiene solo la prima riga.
export async function unione(perdente, vincitore, prova) {
  const tetto = prova ? UNIONE_PROVA_MS : UNIONE_MS;
  const t0 = Date.now();
  try {
    const c = await config();
    const [cmd, ...pre] = conBase(c);
    const r = await exec(cmd, [...pre, "progetti", "unisci", perdente, vincitore, ...(prova ? ["--prova"] : []), "--json"], { cwd: c.base, timeout: tetto });
    const d = leggiUnione(r.stdout);
    if (d) return vistaUnione(d, perdente, vincitore);
    // caduto senza JSON (un Arturo di prima del 21/11 con un'eccezione): `guasto` lo manda alla riparazione (#6314)
    return { ...vistaUnione(null), testo: prima(r.stderr) || `Arturo si è fermato senza dire perché (uscita ${r.code}).`, guasto: r.code !== 0 };
  } catch (e) {
    const scaduto = alTetto(e) || Date.now() - t0 >= tetto - 1000;
    // `tempo` (#7234): al tetto exec di Herdr uccide Arturo con tutto il gruppo, forse a metà unione.
    // smistaUnione la manda alla riparazione, che riprende dalla copia di prima.
    return { ...vistaUnione(null), testo: scaduto ? `Volta ha fermato Arturo dopo ${Math.round(tetto / 1000)} secondi: l'unione può essere rimasta a metà.` : String(e?.message ?? e).slice(0, 160), tempo: scaduto };
  }
}

// exec di Herdr al tetto: ferma il comando con SIGKILL al gruppo e lancia "<cmd> took longer than N s and was
// stopped" (src/mods.rs). Il comando non è più in corso: quello che ha scritto resta com'è (#7234).
export const alTetto = (e) => / took longer than [\d.]+ s and was stopped/.test(String(e?.message ?? e));

// Nuovo progetto (22/11/2026): arturo progetti nuovo "<Nome>" --cosa "<riga>" --json crea la scheda del progetto.
// { ok, slug, titolo } oppure { ok: false, testo }: Arturo rifiuta un nome che è già un progetto o un suo nome
// alternativo, e lo dice. Il dialogo (nuovoui.js) lo chiama da sé, poi chiede alla barra di rileggere.
export const NUOVO_PROGETTO_MS = tettoDi("arturo_nuovo");
export async function nuovoProgetto(nome, cosa) {
  try {
    const c = await config();
    const [cmd, ...pre] = conBase(c);
    const r = await exec(cmd, [...pre, "progetti", "nuovo", String(nome ?? "").trim(), "--cosa", String(cosa ?? "").trim(), "--json"], { cwd: c.base, timeout: NUOVO_PROGETTO_MS });
    return letturaNuovo(r);
  } catch (e) {
    if (alTetto(e)) return { ok: false, testo: `Volta ha fermato Arturo dopo ${NUOVO_PROGETTO_MS / 1000} secondi: la scheda può essere nata lo stesso. Guarda fra i progetti prima di riprovare.` };
    return { ok: false, testo: String(e?.message ?? e).slice(0, 160) || "Arturo non ha risposto." };
  }
}
// La risposta di arturo progetti nuovo --json, letta: l'ultima riga JSON.
export function letturaNuovo(r) {
  const d = leggiUnione(r?.stdout);
  if (d?.fatto === true && typeof d.slug === "string" && d.slug) return { ok: true, slug: d.slug, titolo: String(d.titolo ?? d.slug) };
  if (typeof d?.rifiuto === "string" && d.rifiuto.trim()) return { ok: false, testo: d.rifiuto.trim() };
  return { ok: false, testo: prima(r?.stderr) || prima(r?.stdout) || `Arturo si è fermato senza dire perché (uscita ${r?.code}).` };
}

// Rinomina un progetto (#6681, passo 4): arturo progetti rinomina VECCHIO NUOVO [--prova] (bin/rinomina.py). Con
// `prova` Arturo dice cosa cambierebbe e non scrive niente. rinomina.py non ha --json: letturaRinomina legge
// l'uscita. A rinomina fatta, `titolo` (il nome come la persona l'ha scritto) va nella scheda con arturo progetti
// titolo, così la tessera lo mostra; un titolo non scritto resta un avviso, perché la rinomina è già fatta.
export const RINOMINA_MS = tettoDi("arturo_rinomina");
export async function rinominaProgetto(vecchio, nuovo, prova, titolo = "") {
  try {
    const c = await config();
    const [cmd, ...pre] = conBase(c);
    const r = letturaRinomina(await exec(cmd, [...pre, "progetti", "rinomina", String(vecchio ?? ""), String(nuovo ?? ""), ...(prova ? ["--prova"] : [])], { cwd: c.base, timeout: RINOMINA_MS }));
    if (prova || !r.ok || !String(titolo).trim() || !r.scheda) return r;
    const t = await exec(cmd, [...pre, "progetti", "titolo", slug(nuovo), String(titolo).trim()], { cwd: c.base, timeout: RINOMINA_MS });
    return t.code === 0 ? r : { ...r, avvisi: [...r.avvisi, `il titolo non è entrato nella scheda: ${prima(t.stderr) || `uscita ${t.code}`}`] };
  } catch (e) {
    if (alTetto(e)) return { ok: false, testo: `Volta ha fermato Arturo dopo ${RINOMINA_MS / 1000} secondi: la rinomina può essere rimasta a metà. Prima di riprovare, guarda il conto per vedere cosa resta da cambiare.` };
    return { ok: false, testo: String(e?.message ?? e).slice(0, 160) || "Arturo non ha risposto." };
  }
}
// Il solo nome che si vede (#6967): arturo progetti titolo SLUG "Titolo", che lo scrive nella scheda del progetto e
// vince sul titolo della fonte. Todo, appunti e slug restano. { ok } oppure { ok: false, testo }.
export async function titoloProgetto(chiave, titolo) {
  try {
    const c = await config();
    const [cmd, ...pre] = conBase(c);
    const r = await exec(cmd, [...pre, "progetti", "titolo", slug(chiave), titolo], { cwd: c.base, timeout: RINOMINA_MS });
    if (r.code === 0) return { ok: true };
    annota("titolo del progetto", prima(r.stderr) || `uscita ${r.code}`);
    if (r.code === 2) return { ok: false, testo: "Questo progetto non ha ancora una scheda, e il nome si scrive lì. Chiedi ad Arturo di crearla, poi riprova." };
  } catch (e) { annota("titolo del progetto", e); }
  return { ok: false, testo: "Il nome non è cambiato: riprova fra poco." };
}
// Il nome di una voce della vista Linee senza una scheda sua: lo tiene lo script dei dati (linee.js, #8087).
export async function nomeCentro(k, titolo) {
  try {
    const r = await exec((await config()).python, [`${await casaClaude()}/pm/progetti/centro/dati.py`, "--nome", k, titolo], { timeout: RINOMINA_MS });
    if (r.code === 0) return { ok: true };
    annota("nome nella vista", prima(r.stderr) || `uscita ${r.code}`);
  } catch (e) { annota("nome nella vista", e); }
  return { ok: false, testo: "Il nome non è cambiato: riprova fra poco." };
}

// La tappa di un progetto con una fine, toccata nella mappa Nodi (#8097): la tiene lo stesso script.
export const tappaCentro = (k, n) => sceltaCentro("tappa", k, String(n));
// Il tema di un progetto o di un sottoprogetto, toccato nello stesso dettaglio (#8102).
export const temaCentro = (k, tema) => sceltaCentro("tema", k, tema);

async function sceltaCentro(cosa, k, valore) {
  try {
    const r = await exec((await config()).python, [`${await casaClaude()}/pm/progetti/centro/dati.py`, `--${cosa}`, k, valore], { timeout: RINOMINA_MS });
    if (r.code === 0) return { ok: true };
    annota(`${cosa} nella vista`, prima(r.stderr) || `uscita ${r.code}`);
  } catch (e) { annota(`${cosa} nella vista`, e); }
  return { ok: false, testo: "Riprova fra poco." };
}

// L'uscita di rinomina.py, letta. Uscita 0: { ok: true, righe, avvisi, scheda }, con `righe` le voci di cosa cambia
// ("todo: 3", "handoff: 2 file…") e `scheda` vero se il progetto ha una scheda. Uscita 2 (non si può) e 3 (uso
// sbagliato): { ok: false, testo } con le parole di Arturo, senza "Errore: ".
export function letturaRinomina(r) {
  const righe = (s) => String(s ?? "").split("\n").map((x) => x.trim()).filter(Boolean);
  if (r?.code === 0) {
    const l = righe(r.stdout);
    const voci = l.filter((x) => /^(todo|riga di stato|handoff|scheda|link nelle altre note):/.test(x));
    const scheda = voci.find((x) => x.startsWith("scheda:"));
    return { ok: true, righe: voci, avvisi: l.filter((x) => x.startsWith("AVVISO:")).map((x) => x.slice(7).trim()), scheda: Boolean(scheda) && !/:\s*nessuna$/.test(scheda) };
  }
  // "poi rilancia (questo comando)" parla a chi usa il terminale: nel dialogo si riprova da qui
  const testo = (righe(r?.stderr).find((x) => !x.startsWith("Traceback")) ?? "").replace(/^Errore:\s*/, "").replace(/poi rilancia(?: questo comando)?\.?$/, "poi riprova da qui.");
  return { ok: false, testo: testo || prima(r?.stdout) || `Arturo si è fermato senza dire perché (uscita ${r?.code}).`, uso: r?.code === 3 };
}
// Le righe di letturaRinomina come frasi per il dialogo (rinominaui.js): "todo: 3" diventa "3 todo passano al nome
// nuovo", e una voce a zero, "no" o "nessuna" non si mostra. Una riga che non conosce resta com'è.
export function frasiRinomina(righe) {
  const n = (x, uno, tanti) => (Number(x) === 1 ? uno : tanti);
  const frasi = (righe ?? []).map((riga) => {
    const [, chiave, valore = ""] = /^([^:]+):\s*(.*)$/.exec(String(riga)) ?? [null, null, String(riga)];
    const v = valore.trim();
    if (chiave === "todo") return v === "0" ? null : `${v} todo ${n(v, "passa", "passano")} al nome nuovo`;
    if (chiave === "riga di stato") return v === "sì" ? "Il punto a cui è il progetto passa al nome nuovo" : null;
    if (chiave === "handoff") {
      const k = /^(\d+)/.exec(v)?.[1] ?? "0";
      return k === "0" ? null : `${k} ${n(k, "appunto", "appunti")} delle sessioni ${n(k, "passa", "passano")} al nome nuovo`;
    }
    if (chiave === "scheda") {
      if (!v || v === "nessuna") return null;
      const [, a] = v.split(/\s*→\s*/);
      return a ? "La scheda prende il nome nuovo" : `La scheda: ${v}`;
    }
    if (chiave === "link nelle altre note") return v === "0" ? null : `${v} ${n(v, "rimando nelle note passa", "rimandi nelle note passano")} al nome nuovo`;
    return String(riga);
  }).filter(Boolean);
  return frasi.length ? frasi : ["Cambia solo il nome."];
}

// L'unione vera, dalla barra: la manda solo il pulsante Unisci del dialogo (unisci.js), che è il sì della
// persona. Lo stato sta in shared arturo.unione, che il dialogo mostra: { perdente, vincitore, stato:
// "corso" | "fatto" | "errore", vista, quando }. Una alla volta. Un'unione che non risponde entro il tetto è
// morta, forse a metà (exec uccide il gruppo): va alla riparazione come un guasto (#7234).
// Un'unione che la barra rifiuta prima di cominciarla (#6290): il motivo va anche in shared
// arturo.unione.rifiuto, { perdente, vincitore, testo, quando }, coi nomi come sono arrivati. Il dialogo che
// l'ha chiesta lo legge e smette di aspettare. Non passa da arturo.unione: lì può esserci un'unione in corso.
// `gia` (#6314): i due nomi sono già lo stesso progetto, e la riga lo dice come un'unione fatta.
const rifiutaUnione = (perdente, vincitore, testo, gia = false, quando = Date.now()) => {
  setShared("arturo.unione.rifiuto", { perdente, vincitore, testo, quando, gia });
  return { stato: gia ? "gia" : "errore", testo };
};

const COPIA = "Arturo ha tenuto una copia di prima.";

// Un esito, un posto solo (#7822): il dialogo aperto che lo mostra lo segna con la sua ora (`quando`), e la barra non lo ripete in un
// avviso. La barra aspetta ESITO_VISTO_MS, più di un giro dei dialoghi (300 ms): chi li ha chiusi riceve l'avviso.
const ESITO_VISTO_MS = 1000;
export const segnaEsitoVisto = (quando) => { if (quando) setShared("arturo.unione.visto", quando); };
async function avvisaSeNonVisto(quando, avviso) {
  await pausa(ESITO_VISTO_MS);
  if (shared("arturo.unione.visto") !== quando) notify(avviso);
}

// Aspetta finché `pronto()` è vero, al più `ms`; torna l'ultimo valore.
async function finche(pronto, ms, passo = 1000) {
  const fine = Date.now() + ms;
  while (!pronto() && Date.now() < fine) await pausa(passo);
  return pronto();
}

// Un errore dell'unione vera non resta un vicolo (#6314). Prima di cominciare: un progetto che la barra non ha
// ancora letto si rilegge (`rileggi`, la lettura della barra), e due nomi dello stesso progetto sono già uniti. Dopo: smistaUnione di progetti-logica.js dice se era già unito, se riprovare una
// volta, se far nascere la sessione che ripara, o se resta l'errore con le parole di Arturo.
// `zitto` (il lotto, #6681): niente avvisi della singola unione; quello del lotto, alla fine, dice fatti ed errore.
export async function unisci(perdente, vincitore, rileggi = null, zitto = false) {
  let quando = Date.now();
  const avvisa = zitto ? () => {} : (x) => { avvisaSeNonVisto(quando, x); };
  let no = percheNonUnire(perdente, vincitore, shared("arturo.progetti"));
  if (no && /^Non conosco il progetto /.test(no) && rileggi) {
    await rileggi();
    no = percheNonUnire(perdente, vincitore, shared("arturo.progetti"));
  }
  quando = Date.now();
  if (no && / sono già lo stesso progetto\.$/.test(no)) {
    avvisa({ title: "Già uniti", body: no, level: "info" });
    return rifiutaUnione(perdente, vincitore, no, true, quando);
  }
  if (no) { avvisa({ title: eliminazione(vincitore) ? "Non elimino" : "Non unisco", body: no, level: "warning" }); return rifiutaUnione(perdente, vincitore, no, false, quando); }
  const p = canonico(perdente), v = canonico(vincitore);
  // Un nome che adesso apre un altro progetto (unito da un'altra finestra ad anteprima aperta, #7885): il sì della
  // persona valeva per quello di prima, e non passa al progetto che lo contiene.
  const mosso = p !== slug(perdente) ? perdente : v !== slug(vincitore) ? vincitore : null;
  if (mosso) {
    const testo = `${mosso} intanto è entrato in ${nomeProgettoDi(canonico(mosso))}. Non ho toccato niente: riapri questa finestra e rifai il conto.`;
    avvisa({ title: eliminazione(vincitore) ? "Non elimino" : "Non unisco", body: testo, level: "warning" });
    return rifiutaUnione(perdente, vincitore, testo, false, quando);
  }
  // Un'unione in corso non si aspetta qui: nella riga e nel dialogo gli altri Unisci sono spenti finché gira,
  // e una seconda arriva solo da un'altra finestra. Il rifiuto lo dice, e la riga torna ai pulsanti (#6290).
  const ora = shared("arturo.unione");
  if (ora?.stato === "corso" && Date.now() - ora.quando < UNIONE_MS) {
    avvisa({ title: "Un'unione è già in corso", body: `${ora.perdente} entra in ${ora.vincitore}: aspetta che finisca.`, level: "warning" });
    return rifiutaUnione(perdente, vincitore, "Un'unione è già in corso.", false, quando);
  }
  const scrivi = (stato, vista) => { quando = Date.now(); setShared("arturo.unione", { perdente: p, vincitore: v, stato, vista, quando }); };
  scrivi("corso", null);
  let vista = await unione(p, v, false);
  if (smistaUnione(vista) === "riprova") {
    scrivi("corso", null);
    await pausa(UNIONE_RIPROVA_MS);
    vista = await unione(p, v, false);
  }
  const via = smistaUnione(vista);
  // a schermo non vanno né il percorso della copia né l'errore grezzo di un'unione che si ripara (#6928): stanno qui
  registra("unione", { progetto: p, esito: via === "fatto" || via === "gia" ? "ok" : via, cartella: vista.backup, errore: vista.testo || undefined });
  if (via === "fatto") {
    scrivi("fatto", vista);
    // Elimina progetto (22/11/2026): l'unione in Miscellanea si racconta come eliminazione
    if (eliminazione(v)) avvisa({ title: `${nomeProgettoDi(p)} è eliminato`, body: `La sua memoria è in Miscellanea, la cartella del codice resta dov'era. ${COPIA}`, level: "info" });
    else avvisa({ title: `${nomeProgettoDi(p)} ora è ${nomeProgettoDi(v)}`, body: `Il nome ${p} resta valido. ${COPIA}`, level: "info" });
  } else if (via === "gia") {
    scrivi("gia", vista);
    avvisa({ title: `${nomeProgettoDi(p)} è già in ${nomeProgettoDi(v)}`, body: "Non resta niente da unire.", level: "info" });
  } else if (via === "ripara") {
    const r = await riparaUnione(p, v, vista);
    vista = { ...vista, ripara: r };
    scrivi(r.ok ? "ripara" : "errore", vista);
    if (r.ok) avvisa({ title: `Arturo ripara l'unione di ${nomeProgettoDi(p)}`, body: "Ha trovato un errore nei dati: lo ripara in una sessione sua, poi rifà l'unione.", level: "warning" });
    else avvisa({ title: "L'unione non è riuscita", body: `${vista.testo} ${r.errore}`, level: "error" });
  } else {
    scrivi("errore", vista);
    avvisa({ title: "L'unione non è riuscita", body: `${vista.testo || "Arturo non ha confermato."}${vista.backup ? ` ${COPIA}` : ""}`, level: "error" });
  }
  return vista;
}

// Unisci ed Elimina su più progetti in lotto (#6681, passo 3): la barra unisce i perdenti uno alla volta con
// unisci(), nell'ordine, e si ferma al primo che non riesce: quelli dopo restano com'erano, e l'avviso li elenca.
// Lo manda solo il pulsante del dialogo del lotto (lotto.js), che è il sì della persona. Lo stato sta in shared
// arturo.lotto, { vincitore, perdenti, fatti, corrente, errore: { perdente, testo } | null, stato: "corso" |
// "fatto" | "errore", partito, quando }, che il dialogo mostra. Un lotto alla volta.
export async function unisciLotto(perdenti, vincitore, rileggi = null) {
  const ora = shared("arturo.lotto");
  if (ora?.stato === "corso" && Date.now() - ora.quando < 2 * UNIONE_MS) {
    const quanti = (ora.perdenti ?? []).length;
    const testo = `${quantiProgetti(quanti)} ${quanti === 1 ? "entra" : "entrano"} in ${nomeProgettoDi(ora.vincitore)}: aspetta che finisca.`;
    const quando = Date.now();
    avvisaSeNonVisto(quando, { title: "Un'unione è già in corso", body: testo, level: "warning" });
    // il dialogo che l'ha chiesto smette di aspettare (lotto.js, guarda)
    setShared("arturo.lotto.rifiuto", { vincitore, perdenti: [...perdenti], testo: `Un'unione è già in corso: ${testo}`, quando });
    return { ...ora, rifiutato: true };
  }
  const st = { vincitore, perdenti: [...perdenti], fatti: [], corrente: null, errore: null, stato: "corso", partito: Date.now(), quando: Date.now() };
  const scrivi = () => { st.quando = Date.now(); setShared("arturo.lotto", { ...st, fatti: [...st.fatti] }); };
  scrivi();
  for (const p of perdenti) {
    st.corrente = p;
    scrivi();
    const v = await unisci(p, vincitore, rileggi, true);
    if (v?.stato === "fatto" || v?.stato === "gia") { st.fatti.push(p); continue; }
    st.errore = { perdente: p, testo: String(v?.testo || "Arturo non ha confermato.") };
    break;
  }
  st.corrente = null;
  st.stato = st.errore ? "errore" : "fatto";
  scrivi();
  const nomi = (l) => l.map((x) => nomeProgettoDi(x)).join(", ");
  const via = eliminazione(vincitore);
  if (!st.errore) avvisaSeNonVisto(st.quando, { title: via ? `${quantiProgetti(st.fatti.length)} ${st.fatti.length === 1 ? "eliminato" : "eliminati"}` : `${quantiProgetti(st.fatti.length)} ${st.fatti.length === 1 ? "ora è" : "ora sono"} ${nomeProgettoDi(vincitore)}`, body: nomi(st.fatti), level: "info" });
  else {
    const restano = perdenti.slice(st.fatti.length + 1);
    avvisaSeNonVisto(st.quando, { title: `Il lotto si è fermato a ${nomeProgettoDi(st.errore.perdente)}`,
      body: `${st.errore.testo}${st.fatti.length ? ` Fatti: ${nomi(st.fatti)}.` : ""}${restano.length ? ` Restano com'erano: ${nomi(restano)}.` : ""}`, level: "error" });
  }
  return st;
}
const quantiProgetti = (n) => (n === 1 ? "1 progetto" : `${n} progetti`);

// Le riparazioni partite, { chiave: quando }, nella cache di Volta: una coppia al massimo una volta ogni RIPARA_MS.
const fileRiparazioni = () => `${cacheVolta()}/riparazioni-unione.json`;

// La sessione che ripara un'unione non riuscita (#6314): nasce su questa macchina, dove stanno la copia, i todo
// e lo stato della coppia, in background nel progetto che resta. Il clic su Unisci è il sì della persona per
// questa coppia, e per nessun'altra. Spenta con "ripara_unione": "spenta" in arturo.json. Torna { ok } o { errore }.
export async function riparaUnione(perdente, vincitore, vista) {
  const c = await config();
  if (c.ripara_unione === "spenta") return { errore: "La riparazione automatica è spenta in arturo.json." };
  const prima = await readTextFile(fileRiparazioni()).catch(() => null);
  let fatte = {};
  try { fatte = JSON.parse(prima ?? "{}") ?? {}; } catch { fatte = {}; }
  if (!riparaLibera(fatte, perdente, vincitore)) {
    registra("ripara-unione", { perdente, vincitore, esito: "gia-provata" });
    return { errore: "Arturo ha già provato a ripararla nelle ultime sei ore: guarda la sua sessione prima di riprovare." };
  }
  const n = await nasciSu("qui", testoRipara(perdente, vincitore, vista, c.chi, comandoArturo(c.arturo)), vincitore, `Ripara unione ${perdente}`.slice(0, 60), null, "zitta");
  registra("ripara-unione", { perdente, vincitore, esito: n.ok ? "nata" : "errore", errore: n.errore, sid: n.id });
  if (!n.ok) return { errore: `La sessione che ripara non è nata: ${n.errore ?? "nessuna risposta"}.` };
  fatte[chiaveRipara(perdente, vincitore)] = Date.now();
  // writeTextFile scrive solo sopra il contenuto letto (null = file nuovo), come gli altri file di Volta
  try { await writeTextFile(fileRiparazioni(), JSON.stringify(fatte), prima ?? null); }
  catch (e) { registra("ripara-unione", { perdente, vincitore, esito: "limite-non-scritto", errore: String(e?.message ?? e).slice(0, 160) }); }
  return { ok: true, id: n.id };
}

// Rilegge i progetti con `carica`, la lettura della barra, e aspetta che arrivi (shared arturo.letto), al più
// 20 secondi. Per l'unione di un progetto che la barra non ha ancora letto (#6314).
export const rileggiProgetti = (carica) => async () => {
  const da = Date.now();
  carica();
  await finche(() => (shared("arturo.letto") ?? 0) >= da, 20000, 500);
};

// Cerca doppioni (#6188): le coppie che la persona ha scartato ("Non sono doppioni") stanno in
// doppioni-scartati.json nella cartella di Volta, { "<slug>|<slug>": { n, quando } }. `n` conta i gesti della
// persona sulla coppia: dispari è scartata, pari è rimessa fra i doppioni ("Rimetti fra i doppioni", #6268).
// volta_note.py porta il file sulle altre macchine a ogni giro delle note, e fra due copie vale il conto più
// alto: uno scarto e un ripensamento arrivano dappertutto senza guardare gli orologi delle macchine. Un numero
// solo (il file del 21/11/2026, per macchina) vale { n: 1, quando: quel numero }.
export const fileDoppioni = () => `${appHome()}/doppioni-scartati.json`;
// Una voce del file come { n, quando }, o null se non è una voce.
export function voceScarto(v) {
  if (typeof v === "number" && Number.isFinite(v)) return { n: 1, quando: v };
  if (!v || typeof v !== "object" || !Number.isInteger(v.n) || v.n < 1) return null;
  return { n: v.n, quando: Number.isFinite(v.quando) ? v.quando : 0 };
}
export const scartata = (v) => (voceScarto(v)?.n ?? 0) % 2 === 1;
// null se il file c'è e non si legge come un oggetto: chi scrive non lo sostituisce.
const leggiScartati = (testo) => {
  try { const d = JSON.parse(testo ?? "{}"); return d && typeof d === "object" && !Array.isArray(d) ? d : null; }
  catch { return null; }
};
// Le coppie scartate adesso, { chiave: quando }: quelle rimesse fra i doppioni restano nel file e non stanno qui.
export async function doppioniScartati() {
  const d = leggiScartati(await readTextFile(fileDoppioni()).catch(() => null)) ?? {};
  return Object.fromEntries(Object.entries(d).filter(([, v]) => scartata(v)).map(([k, v]) => [k, voceScarto(v).quando]));
}
// Le coppie probabili (23/11/2026, revisione passo 9c): il calcolo è di Arturo, `arturo progetti doppioni --json
// --scartate FILE`, e legge da sé il file delle scartate. Volta non calcola più nel mod. null se l'Arturo
// installato non ha il verbo o non risponde: il dialogo lo dice e chiede di aggiornare Arturo.
export async function cercaDoppioni() {
  const r = await arturo("progetti", ["doppioni", "--json", "--scartate", fileDoppioni()], "");
  return r.ok && Array.isArray(r.json?.coppie) ? r.json.coppie : null;
}
// Dopo "Rimetti fra i doppioni" la barra scrive il file con un po' di ritardo: prima di rifare le coppie si
// aspetta che la coppia non sia più fra le scartate, al più `ms`. Arturo rilegge il file, non lo stato del dialogo.
export async function aspettaRimessa(chiave, ms = 6000) {
  const fine = Date.now() + ms;
  while (Date.now() < fine) {
    if (!(chiave in (await doppioniScartati()))) return true;
    await pausa(300);
  }
  return false;
}
// Scarta la coppia `chiave` (chiaveCoppia di doppioni.js), o la rimette fra i doppioni. La esegue la barra: due
// gesti di fila si scrivono uno sull'altro, e writeTextFile rifiuta chi ha letto il file prima dell'altro. Allora
// rilegge e riprova. Un file che non si legge (una virgola sbagliata dopo una correzione a mano) non si riscrive:
// porterebbe via tutti gli scarti di prima. L'avviso dice di sistemarlo. La voce non si toglie mai: il conto sale
// di uno, e così il gesto vince sulle copie delle altre macchine.
export const SCARTA_TENTATIVI = 4;
const DETTO = {
  scarta: { titolo: "Non ho salvato lo scarto", poi: "scarta di nuovo la coppia", esito: "tornerà fra i doppioni probabili" },
  riprendi: { titolo: "Non ho rimesso la coppia fra i doppioni", poi: "rimettila di nuovo", esito: "resta fra le scartate" },
};
async function segnaDoppione(chiave, verso) {
  const detto = DETTO[verso];
  if (!/^[a-z0-9][a-z0-9-]*\|[a-z0-9][a-z0-9-]*$/.test(String(chiave ?? ""))) return false;
  for (let i = 0; i < SCARTA_TENTATIVI; i += 1) {
    const prima = await readTextFile(fileDoppioni()).catch(() => null);
    const d = leggiScartati(prima);
    if (!d) {
      notify({ title: detto.titolo, body: `${fileDoppioni()} non si legge: sistemalo o toglilo, poi ${detto.poi}.`, level: "warning" });
      return false;
    }
    if (scartata(d[chiave]) === (verso === "scarta")) return true;
    const voce = { n: (voceScarto(d[chiave])?.n ?? 0) + 1, quando: Date.now() };
    try { await writeTextFile(fileDoppioni(), JSON.stringify({ ...d, [chiave]: voce }, null, 1), prima ?? null); return true; }
    catch { /* un altro gesto ha scritto nel frattempo: si rilegge */ }
  }
  notify({ title: detto.titolo, body: `La coppia ${chiave.replace("|", " e ")} ${detto.esito}.`, level: "warning" });
  return false;
}
export const scartaDoppione = (chiave) => segnaDoppione(chiave, "scarta");
// "Rimetti fra i doppioni" (#6268): la coppia scartata torna fra le probabili, su tutte le macchine.
export const riprendiDoppione = (chiave) => segnaDoppione(chiave, "riprendi");
