// Le schede vere di Herdr che agganciano una sessione: quali sono, di chi sono, come si staccano e si chiudono. Le regole
// senza herdr stanno in aggancio.js. Fino al 25/12/2026 stava in dati.js (#7027).

import { shared, panes, terminals, agents, spaces, run, hc, setShared } from "herdr";
import { idAggancio, etichettaVista, macchinaIndirizzo, sshDi, percorsoWindows, TOLTI_MS, etichettaDice, agganciataDa, mia, suaScheda, shellPowerShell, occupanti, promptPowerShell, shellNuda, daDi, segnoCanonico, shellIntatta } from "./aggancio.js";
import { pausa, registra } from "./registro.js";
import { chiave as chiaveSessione, doppi, titolo } from "./sessioni.js";

// La scheda di uno spazio che aggancia una sessione con claude attach (qui o via ssh): Herdr non la vede
// come un agente, perché nella scheda gira ssh o attach e non claude. { terminal, tab } oppure null.
// Prima la scheda attiva: lo spazio libero ne tiene più d'una, e la testata parla di quella che vedi.
// Una scheda dove gira un'interattiva di questa macchina (occupate) è la scheda di quella sessione, non
// dell'aggancio con cui è nata: su Windows Herdr non la vede come agente, e senza questo la testata
// mostrava lo stato di un'altra scheda dello spazio (12/11/2026).
// `host`: la macchina della sessione come la chiama Volta (#5644), o null se la scheda non la dice.
export function schedaAgganciata(s) {
  const tabs = new Set((s?.tabs ?? []).map((tb) => tb.id));
  const attiva = s?.tabs?.find((tb) => tb.active)?.id;
  const occupate = shared("arturo.volta.dove")?.occupate ?? {};
  for (const p of [...panes()].sort((a, b) => (b.tab === attiva) - (a.tab === attiva))) {
    if (!tabs.has(p.tab)) continue;
    const t = terminals().find((x) => x.address === p.terminal);
    const x = agganciaDi(t, p.terminal, occupate);
    if (x) return { terminal: p.terminal, tab: p.tab, ...x };
  }
  return null;
}

// La sessione che il terminale aggancia: { id, host }, o null. Prima l'interattiva che ci gira (occupate, chiave
// macchina:id), poi l'argv dell'aggancio. La macchina la dice l'etichetta, poi l'indirizzo della scheda (nel core di
// un'altra macchina l'aggancio è in locale); un argv senza ssh aggancia di qui. Un ssh senza etichetta non la dice.
function agganciaDi(t, indirizzo, occupate) {
  const da = (k) => ({ id: k.slice(k.indexOf(":") + 1), host: k.includes(":") ? k.slice(0, k.indexOf(":")) : "qui" });
  if (occupate[indirizzo]) return da(String(occupate[indirizzo]));
  const id = idAggancio(t?.argv);
  if (!id) return null;
  const e = String(etichettaVista(t) ?? "");
  return { id, host: e.endsWith(`:${id}`) ? da(e).host : macchinaIndirizzo(indirizzo) ?? (sshDi(t.argv) ? null : "qui") };
}

// Le schede di uno spazio dove c'è Claude, l'attiva per prima (Lavoraci, #5485): { terminale, a } per un
// agente di Herdr, { terminale, g } per una scheda che aggancia una sessione (g come schedaAgganciata).
// Un agente che panes() non mostra (un core di un'altra macchina) va in fondo, col suo indirizzo.
export function schedeDiClaude(s) {
  const tabs = new Set((s?.tabs ?? []).map((tb) => tb.id));
  const attiva = s?.tabs?.find((tb) => tb.active)?.id;
  const occupate = shared("arturo.volta.dove")?.occupate ?? {};
  const qui = agents().filter((x) => x.space === s?.id);
  const terminale = (ind) => terminals().find((x) => x.address === ind) ?? { address: ind };
  const out = [];
  for (const p of [...panes()].sort((x, y) => Number(y.tab === attiva) - Number(x.tab === attiva))) {
    if (!tabs.has(p.tab)) continue;
    const t = terminale(p.terminal);
    const a = qui.find((x) => x.address === p.terminal);
    const x = a ? null : agganciaDi(t, p.terminal, occupate);
    if (a) out.push({ terminale: t, a });
    else if (x) out.push({ terminale: t, g: { terminal: p.terminal, tab: p.tab, ...x } });
  }
  for (const a of qui) if (!out.some((x) => x.a === a)) out.push({ terminale: terminale(a.address), a });
  return out;
}

// Gli stati di Volta (aspetta, lavora, ferma, errore) nelle parole di Herdr, per la barra e la testata.
// Un errore non ha una parola di Herdr: resta senza stato, e Volta lo mostra nel suo elenco.
// È l'inverso di DA_HERDR (sessioni.js): chi cambia una delle due tabelle cambia anche l'altra.
const DA_VOLTA = { aspetta: "blocked", lavora: "working", ferma: "idle" };

// Lo stato della sessione agganciata nella scheda `g` (schedaAgganciata). Prima quello che Herdr legge
// sulla scheda, se lì un agente dice di essere Claude Code (app=claude-code, l'OSC che l'aggancio scrive
// dal 25/11, #5587): arriva subito, mentre Volta rilegge ogni 30 s. Poi l'ultima lettura di Volta
// (shared arturo.volta.stati di statiCorti, per macchina:id). null se nessuno dei due la vede. Se la scheda non dice la
// macchina vale la copia che non è ferma.
export function statoAgganciata(g) {
  const a = g?.terminal ? agents().find((x) => x.address === g.terminal && x.app === "claude-code") : null;
  if (a?.status) return a.status;
  if (!g?.id) return null;
  const stati = shared("arturo.volta.stati") ?? {}, id = g.id.slice(0, 8);
  const l = g.host ? [stati[`${g.host}:${id}`]] : Object.keys(stati).filter((k) => k.endsWith(`:${id}`)).map((k) => stati[k]);
  return DA_VOLTA[(l.find((x) => x?.stato && x.stato !== "ferma") ?? l.find((x) => x?.stato))?.stato] ?? null;
}

// Le sessioni di questa macchina nell'ultima lettura di Volta: { <id corto>: aspetta|lavora|ferma|errore }.
// La barra le guarda come guarda gli agenti di Herdr, che non vedono le sessioni in background.
export function statiQui() {
  const out = {};
  for (const [k, v] of Object.entries(shared("arturo.volta.stati") ?? {})) if (k.startsWith("qui:")) out[k.slice(4)] = v?.stato;
  return out;
}

// Lo stato della scheda aperta di uno spazio, per la testata (12/11/2026 notte): quello di Volta se la
// scheda aggancia una sessione (Herdr lì vede solo attach o ssh, e il suo stato resta vecchio), poi
// quello di Herdr per la scheda, e solo per ultimo quello dello spazio, che somma tutte le schede: uno
// spazio "ti aspetta" se una sola scheda aspetta, e la testata lo diceva sopra una sessione che lavorava.
export function statoScheda(s, tab) {
  if (!s) return null;
  const g = schedaAgganciata(s);
  const volta = g && g.tab === tab?.id ? statoAgganciata(g) : null;
  return volta ?? tab?.status ?? s.status ?? null;
}

// La scheda mostra una sessione che in colonna ti aspetta o si è fermata con un errore (statiCorti di sessioni.js).
export function attendeScheda(tab) {
  const g = tab ? schedaAgganciata({ tabs: [tab] }) : null;
  const x = g?.host ? shared("arturo.volta.stati")?.[`${g.host}:${g.id.slice(0, 8)}`] : null;
  return Boolean(x?.attende) || x?.stato === "aspetta";
}

// Lo stato di uno spazio: quello di Herdr, oppure, per una scheda che aggancia una sessione in background
// (dove Herdr non vede un agente), quello che legge Volta. Lo usano barra e todo.
export function statoSpazio(s) {
  if (!s) return null;
  return s.status ?? statoAgganciata(schedaAgganciata(s));
}

// Le altre macchine dove può nascere una sessione: quelle con Claude nell'elenco di Volta, che volta.js
// pubblica in shared arturo.volta.macchine a ogni lettura: [{ host, macchina, giu }].
export const altreMacchine = () => {
  const l = shared("arturo.volta.macchine");
  return Array.isArray(l) ? l.filter((m) => m && !m.questa && m.host) : [];
};

// Dove nasce una sessione nuova (#5172 passo 4): "qui" oppure il nome di una macchina di Herdr, scelto
// nella riga "Nasce su" (shared arturo.dove). Una macchina che Volta non elenca più torna "qui".
export const dove = () => {
  const d = shared("arturo.dove");
  return typeof d === "string" && altreMacchine().some((m) => m.host === d) ? d : "qui";
};

// Porta davanti la scheda che mostra un terminale. false se nessun pannello lo mostra: chi chiama ripiega.
export function mostra(indirizzo) {
  const p = panes().find((x) => x.terminal === indirizzo);
  if (!p) return false;
  const sp = spaces().find((x) => x.tabs.some((tb) => tb.id === p.tab));
  if (sp) { run("space.select", { id: sp.id }); run("tab.select", { id: p.tab }); }
  run("pane.focus", { terminal: indirizzo });
  return true;
}

// L'id sta su due macchine nell'ultima lettura di Volta (statiCorti, shared arturo.volta.stati): allora
// un'etichetta vecchia col solo id non dice quale copia aggancia la scheda (etichettaDice di aggancio.js).
const ambiguo = (s, stati = shared("arturo.volta.stati")) => Boolean(stati?.[chiaveSessione(s)]?.doppio);

// La fotografia di pannelli, terminali e chiavi condivise per schedeDi (#7020, 1/12/2026). Ogni shared()
// copia la chiave intera, e schedeDi la leggeva per ogni coppia sessione e terminale: con molte sessioni il
// tratto di leggi superava i 500 ms che Herdr concede, e veniva interrotto. Fuori da conFoto schedeDi legge
// dal vivo, una volta per chiamata. Dentro conFoto (chi chiama schedeDi per ogni sessione in un giro) legge
// una volta sola; chi cambia una di quelle chiavi dentro il giro chiama scordaFoto, e il resto legge dal vivo.
// La foto porta l'ora dello scatto (#7132, 2/12/2026): QuickJS interrompe un turno oltre i 500 ms senza
// eseguire i finally, e la foto restava piena per sempre. Una foto più vecchia di FOTO_MS non vale più.
let foto = null;
export const FOTO_MS = 1000;
export function scordaFoto() { foto = null; }
const fotoViva = () => {
  if (foto && !(Date.now() - foto.da < FOTO_MS)) foto = null;
  return foto;
};
const leggiFoto = () => ({
  da: Date.now(),
  visti: new Set(panes().map((p) => p.terminal)),
  terminali: terminals(),
  tolti: shared("arturo.volta.tolti") ?? {},
  occupate: shared("arturo.volta.dove")?.occupate ?? {},
  stati: shared("arturo.volta.stati") ?? {},
  // schedeDi per sessione dentro la fotografia (#7077): idsGiro e ordinaAgentiOra la chiedevano due volte
  // per ogni sessione, e ognuna scorre tutti i terminali
  schede: new WeakMap(),
});
export function conFoto(fn) {
  if (fotoViva()) return fn();
  foto = leggiFoto();
  try { return fn(); } finally { foto = null; }
}

// Un argv come riga di comando per la shell di una scheda: fra apici ciò che non è una parola semplice.
// Su Windows la shell della scheda è PowerShell (il programma ha un percorso come C:\...): lì una riga
// che comincia con una stringa fra apici è un'espressione, e gli argomenti dopo danno ParserError
// ("Token imprevisto '-t'"). Serve l'operatore & e gli apici di PowerShell, dove ' si scrive ''.
export const comando = (argv) => {
  const a = (argv ?? []).map(String);
  if (percorsoWindows(a[0])) return "& " + a.map((x) => `'${x.replace(/'/g, "''")}'`).join(" ");
  return a.map((x) => (/^[\w@%+=:,./-]+$/.test(x) ? x : `'${x.replace(/'/g, `'\\''`)}'`)).join(" ");
};

// I terminali che agganciano la sessione e che un pannello mostra: per etichetta, poi per argv.
// Quelli di questa macchina e, dal 16/11/2026 (#5802), quelli del core della macchina della sessione
// ("studio/t21"), dove la scheda aggancia in locale: le schede di un'altra macchina valgono solo per le
// sessioni di quella macchina (etichettaVista, agganciataDa). Chiudere, staccare e mandare in congedo resta
// di chi l'ha aperta (mie). Un terminale che Volta ha appena chiuso (segnaTolto) non conta: Herdr lo elenca
// ancora per un attimo, e dopo Sposta la sessione arrivata ha lo stesso id della partita, quindi la
// scheda vecchia passava per la nuova e la nuova non si apriva (13/11/2026, #5537).
export function schedeDi(s) {
  if (!s?.id) return [];
  const f = fotoViva();
  const g = f?.schede.get(s);
  if (g) return g.slice();
  const { visti, terminali, tolti, occupate, stati } = f ?? leggiFoto();
  const casa = s.host ?? "qui";
  const l = terminali.filter((x) => visti.has(x.address) && [null, casa].includes(macchinaIndirizzo(x.address)) && !occupataDaAltra(x, s, occupate) &&
    !(tolti[x.address] && Date.now() - tolti[x.address] < TOLTI_MS));
  const amb = ambiguo(s, stati);
  const dice = (x) => etichettaDice(etichettaVista(x), s, amb);
  const etichetta = l.filter((x) => dice(x) === true);
  const r = etichetta.concat(l.filter((x) => !etichetta.includes(x) && dice(x) === null && agganciataDa(x.argv, s, x.address)));
  f?.schede.set(s, r.slice());
  return r;
}

// Le schede della sessione aperte da questa finestra (mia di aggancio.js): quelle che chiude, stacca e
// manda in congedo. Una scheda aperta dalla finestra di un'altra macchina la guarda quella: se la chiudesse
// questa, l'altra la vedrebbe sparire e manderebbe la sessione in congedo una seconda volta.
export function mie(s) {
  const io = ioQui();
  return schedeDi(s).filter((t) => mia(t, io, shared("arturo.volta.macchine")));
}

// Il nome di questa macchina per il segno delle schede (SEGNO_DA di aggancio.js), dall'elenco che volta.js
// pubblica in shared arturo.volta.macchine. null prima della prima lettura: le schede restano qui, con ssh.
export function ioQui() {
  const l = shared("arturo.volta.macchine");
  const q = Array.isArray(l) ? l.find((m) => m?.questa && m.macchina) : null;
  return q ? nomeFile(q.macchina) : null;
}

// I terminali di questa macchina che agganciano la sessione fuori dalla finestra: il core li tiene e
// nessun pannello li mostra. È una finestra del Terminale aperta col lanciatore volta-claude
// (hc run sh -c "claude attach <id>"). Vuoto se la sessione ha già una scheda qui (schedeDi): il clic
// porta davanti quella, e ogni altro terminale che la aggancia è per forza fuori dai pannelli. Senza
// questo controllo il clic apre un secondo aggancio, e i due si contendono la larghezza del terminale.
// Una scheda aperta dalla finestra di un'altra macchina (non mie) non conta come scheda di qui, e i terminali
// che un pannello mostra non sono mai fuori: così il Terminale fuori si trova e si stacca anche quando
// la sessione ha la scheda di un'altra finestra in questo core (#5811, 17/11/2026).
export function altrove(s) {
  if (!s?.id || mie(s).length) return [];
  const visti = new Set(panes().map((p) => p.terminal));
  const occupate = shared("arturo.volta.dove")?.occupate;
  const amb = ambiguo(s);
  return terminals().filter((x) => !String(x.address).includes("/") && !visti.has(x.address) && (x.state ?? "live") === "live" &&
    !occupataDaAltra(x, s, occupate) && suaScheda(x, s, amb));
}

// Nel terminale gira adesso un'altra sessione interattiva (occupanti di aggancio.js, che volta.js mette
// in shared arturo.volta.dove.occupate): etichetta e argv di nascita non valgono più. Il clic non la
// porta davanti, non ci scrive l'aggancio e non la chiude come se fosse sua.
function occupataDaAltra(x, s, occupate = shared("arturo.volta.dove")?.occupate) {
  const k = occupate?.[x.address];
  return Boolean(k) && k !== chiaveSessione(s);
}

// Stacca quei terminali: chiude l'aggancio, la sessione continua in background. Torna quanti erano.
export function stacca(s) {
  const l = altrove(s);
  for (const t of l) { segnaTolto(t.address); run("terminal.kill", { terminal: t.address }); }
  return l.length;
}
export const nomeFile = (x) => String(x ?? "").replace(/[^\w.-]+/g, "-").replace(/^-+|-+$/g, "") || "senza-nome";

// Stacca l'aggancio di una scheda ferma e lascia la scheda (F3.2 di #5587, daStaccare di aggancio.js):
// Ctrl+Z, che claude attach legge come "torna alla shell". La sessione continua, la bozza resta, e
// all'uscita claude attach spegne mouse, schermo alternativo e tastiera kitty. Un segnale invece (TERM,
// HUP, INT) lo chiude senza spegnerli, e la shell riceverebbe il mouse come testo (prova del 14/11/2026).
// Il tasto parte solo se in primo piano gira davvero l'aggancio di `s` (anche dentro ssh): mai dentro
// un altro programma, a cui Ctrl+Z sospenderebbe il lavoro. Su Windows il primo piano resta pwsh:
// lì decide lo schermo, come in nuda(). Torna { ok }, { gia } se la scheda ha già la shell, o { errore }.
const STACCO_ATTESA = 500, STACCO_MAX_MS = 8000;
export async function staccaAggancio(indirizzo, s) {
  let d;
  try {
    const r = await hc(["get", indirizzo, "--json"]);
    if (r.code !== 0) return { errore: "la scheda non risponde" };
    d = JSON.parse(r.stdout);
  } catch (e) {
    return { errore: String(e?.message ?? e).slice(0, 120) };
  }
  if (d.state !== "live") return { errore: "la scheda non è viva" };
  if (shellPowerShell(d.argv?.[0])) {
    if (await nuda(indirizzo)) return { gia: true };
    if (!agganciataDa(d.argv, s, indirizzo)) return { errore: "la scheda non è nata per agganciare questa sessione" };
  } else {
    const f = d.foreground;
    if (!f || f.pid === d.pid) return { gia: true };
    if (!agganciataDa(f.argv, s, indirizzo)) return { errore: "in primo piano non c'è l'aggancio di questa sessione" };
  }
  const k = await hc(["keys", indirizzo, "ctrl+z"]);
  if (k.code !== 0) return { errore: "il tasto non arriva alla scheda" };
  // la shell torna in circa un secondo con un aggancio fresco, ma alla prova vera del 14/11 (sessione
  // ferma da 45 minuti) non era tornata dopo 1,5 s: si guarda più volte, fino a STACCO_MAX_MS
  for (let t = 0; t < STACCO_MAX_MS; t += STACCO_ATTESA) {
    await pausa(STACCO_ATTESA);
    if (await nuda(indirizzo)) return { ok: true };
  }
  return { errore: "claude attach non si è staccato" };
}

// I terminali che chiude Volta stessa (Stacca, Sposta, Cambia progetto, Chiudi del menu): la guardia del
// congedo (congedo.js, sparite() di aggancio.js) non li prende per una scheda chiusa da chi usa la finestra.
// In shared: le schede le chiude la barra, ma un comando può arrivare da un'altra copia del mod.
export function segnaTolto(indirizzo) {
  const ora = Date.now();
  const prima = shared("arturo.volta.tolti") ?? {};
  const tieni = Object.fromEntries(Object.entries(prima).filter(([, t]) => ora - t < 120000));
  setShared("arturo.volta.tolti", { ...tieni, [indirizzo]: ora });
  scordaFoto();
}

// Le schede di questa macchina che agganciano una sessione in background dell'elenco, con la sessione:
// { indirizzo: { sessionId, id, host, macchina, cartella, titolo } }. Conta solo il terminale vivo che un
// pannello mostra, come schedeDi: panes() di Herdr elenca i pannelli di ogni spazio e di ogni scheda, quindi
// cambiare spazio non chiude niente. Un terminale del core senza pannello (un claude attach aperto con
// hc run, o col lanciatore volta-claude) non è una scheda: chiuderlo non manda la sessione in congedo
// (#5630). Per etichetta, poi per argv (come schedeDi), con la macchina: lo stesso id su due macchine è di
// due sessioni (#5634). Dal 16/11/2026 (#5802) solo le schede aperte da questa finestra (mia), anche nel
// core di un'altra macchina: quella che ha aperto un'altra finestra la guarda l'altra.
export function schedeAgganciate(sessioni) {
  const out = {};
  // anche le righe vecchie (macchina che non risponde): la scheda resta aperta, e senza la sua riga
  // la guardia del congedo la prenderebbe per chiusa
  const fondo = (sessioni ?? []).filter((s) => s.tipo === "background" && s.id);
  const dentro = occupanti(sessioni);
  const visti = new Set(panes().map((p) => p.terminal));
  const io = ioQui();
  const mm = shared("arturo.volta.macchine");
  // gli id su più macchine una volta per giro (#6711), non una per sessione e per scheda
  const due = doppi(sessioni);
  for (const x of terminals()) {
    if (!visti.has(x.address) || !mia(x, io, mm) || (x.state ?? "live") !== "live" || dentro[x.address]) continue;
    const e = etichettaVista(x);
    const dice = (y) => etichettaDice(e, y, due.has(y.id));
    const s = fondo.find((y) => dice(y) === true) ?? fondo.find((y) => dice(y) === null && agganciataDa(x.argv, y, x.address));
    if (s) out[x.address] = { sessionId: s.sessionId, id: s.id, host: s.host, macchina: s.macchina, questa: Boolean(s.questa), cartella: s.cartella ?? null, titolo: titolo(s) };
  }
  return out;
}

// La scheda è rimasta con la shell nuda: claude attach è uscito (sessione fermata altrove, connessione
// caduta, servizio spento) e Herdr ha lasciato la shell che lo aveva lanciato. Si riconosce dal programma
// in primo piano: è la shell del terminale (stesso pid) e non ha più l'argv con cui è nata, cioè ha già
// passato il comando. Mentre la shell si sta ancora avviando l'argv è quello di nascita: non è nuda.
// Su Windows (scheda con PowerShell) il primo piano resta sempre pwsh, con un percorso diverso
// dall'argv di nascita: il confronto la darebbe nuda anche con claude attach acceso, e il rilancio
// scriverebbe il comando dentro Claude come un messaggio. Lì decide lo schermo: è nuda solo se l'ultima
// riga è il prompt di PowerShell (promptPowerShell di aggancio.js).
export async function nuda(indirizzo) {
  try {
    const r = await hc(["get", indirizzo, "--json"]);
    if (r.code !== 0) return false;
    const d = JSON.parse(r.stdout);
    if (shellPowerShell(d.argv?.[0])) {
      if (d.state !== "live") return false;
      const s = await hc(["read", indirizzo]);
      return s.code === 0 && promptPowerShell(s.stdout);
    }
    // la shell rimessa dal core al riavvio ha l'argv di una shell semplice (#7228): nuda anche così
    return d.state === "live" && shellNuda(d.argv, d.pid, d.foreground);
  } catch (e) {
    registra("nuda", { esito: "eccezione", errore: String(e?.message ?? e) });
    return false;
  }
}

// Chiude le schede che agganciano la sessione: la prima metà di "Chiudi", prima di claude stop. La
// scheda intera se dentro c'è solo quel terminale, altrimenti il solo terminale: i pannelli accanto
// restano. Solo quelle aperte da questa finestra (mie), anche nel core di un'altra macchina. Torna quante ne ha chiuse.
export function chiudiSchede(s) {
  let n = 0;
  for (const t of mie(s)) {
    if (!panes().some((x) => x.terminal === t.address)) continue;
    segnaTolto(t.address);
    chiudiTerminale(t.address);
    n++;
  }
  return n;
}

// confirmed: sull'ultima scheda di uno spazio Herdr chiederebbe "Close space?", e annullare lasciava
// la scheda aperta col congedo già partito (12/11/2026)
function chiudiTerminale(indirizzo) {
  const p = panes().find((x) => x.terminal === indirizzo);
  if (!p) return;
  if (panes().filter((x) => x.tab === p.tab).length === 1) run("tab.close", { id: p.tab, confirmed: true });
  else run("terminal.kill", { terminal: indirizzo });
}

// ⌘W su una scheda di un'altra finestra che nessuno guarda (#7302, 6/12/2026): la scheda di una sessione
// della macchina A, aperta dalla finestra della macchina B spenta e chiusa dalla macchina C. Nessuno l'avrebbe
// vista sparire, e la sessione restava accesa. Vale se la scheda è senza segno, o se la macchina del segno non risponde o non
// è nota: le stesse regole di chiudiAltrui. Allora la chiude questa finestra, segnata tolta, e fa lei il congedo.
export function chiudiOrfana(t) {
  if (!t?.address) return false;
  if (mia(t, ioQui(), shared("arturo.volta.macchine") ?? []) || !senzaPadrone(t)) return false;
  segnaTolto(t.address);
  chiudiTerminale(t.address);
  return true;
}

// La finestra che ha aperto la scheda non la guarda: la scheda è senza segno, o la macchina del segno non
// risponde o non è nota.
function senzaPadrone(t) {
  const mm = shared("arturo.volta.macchine") ?? [];
  const giu = new Set(mm.filter((m) => m?.giu && m.macchina).map((m) => nomeFile(m.macchina)));
  const note = new Set(mm.filter((m) => m?.macchina).map((m) => nomeFile(m.macchina)));
  const da = daDi(t.argv) ? segnoCanonico(daDi(t.argv), mm) : null;
  if (da && !giu.has(da) && note.has(da)) return false;
  return true;
}

// Gli indirizzi dei terminali `l` che questa finestra può chiudere da sola (#7482): i suoi e quelli senza
// padrone. Senza il nome di questa macchina, nessuno.
export function chiudibili(l) {
  const io = ioQui();
  const mm = shared("arturo.volta.macchine") ?? [];
  return new Set(io ? (l ?? []).filter((t) => mia(t, io, mm) || senzaPadrone(t)).map((t) => t.address) : []);
}

// Chiude la scheda rimasta con la sola shell di una sessione finita (#7482): solo se è nuda davvero e nessuno
// ci ha scritto (shellIntatta). Lo spazio rimasto vuoto se ne va con l'ultima scheda. true se l'ha chiusa.
export async function chiudiVuota(indirizzo) {
  if (!(await nuda(indirizzo))) return false;
  const r = await hc(["read", indirizzo]);
  if (r.code !== 0 || !shellIntatta(r.stdout)) return false;
  segnaTolto(indirizzo);
  chiudiTerminale(indirizzo);
  return true;
}

// Chiudi del menu su una sessione con la scheda aperta dalla finestra di un'altra macchina (#5811, 17/11/2026):
// prima questa finestra mandava la sessione in congedo e la scheda dell'altra restava aperta. Ora chiude anche
// quella scheda, senza segnarla tolta: la finestra che l'ha aperta la vede sparire e manda lei la sessione in
// congedo (guardaSchede di congedo.js), come col ⌘W. Due congedi farebbero due /fine. Se la macchina di una di
// quelle finestre non risponde, nessuno vedrebbe sparire la scheda: allora non chiude niente e torna 0, e il
// congedo lo fa questa finestra. Una scheda senza segno nel core di un'altra macchina non la guarda nessuno: si
// chiude come una di qui. Torna quante schede di altre finestre ha chiuso.
export function chiudiAltrui(s) {
  const io = ioQui();
  const mm = shared("arturo.volta.macchine") ?? [];
  const l = schedeDi(s).filter((t) => !mia(t, io, mm));
  const giu = new Set(mm.filter((m) => m?.giu && m.macchina).map((m) => nomeFile(m.macchina)));
  const note = new Set(mm.filter((m) => m?.macchina).map((m) => nomeFile(m.macchina)));
  // il segno col nome canonico (#6416): prima il segno (ComputerName) non combaciava mai coi nomi di Herdr
  const da = (t) => segnoCanonico(daDi(t.argv), mm);
  const padroni = l.filter((t) => daDi(t.argv));
  if (padroni.some((t) => giu.has(da(t)) || !note.has(da(t)))) return 0;
  for (const t of l) {
    if (!daDi(t.argv)) segnaTolto(t.address);
    chiudiTerminale(t.address);
  }
  return padroni.length;
}

// I terminali di questa finestra che mostrano la sessione: le schede che la agganciano e, per
// un'interattiva partita in una scheda di Herdr su questa macchina, quella scheda.
// `solo_mie`: solo le schede aperte da questa finestra (mie). Una scheda nel core di un'altra macchina la
// vedono due finestre, e /rename e /inizio li scrive solo chi l'ha aperta (#5810, 17/11/2026).
export function terminaliDi(s, soloMie = false) {
  const l = (soloMie ? mie(s) : schedeDi(s)).map((t) => t.address);
  if (s?.questa && s.terminale && !l.includes(s.terminale) && panes().some((p) => p.terminal === s.terminale)) l.push(s.terminale);
  return l;
}

// Il nome nuovo sulle schede della sessione, come le chiama aggancia(). Torna quante ne ha rinominate.
export function rinominaSchede(s, nome) {
  let n = 0;
  for (const a of terminaliDi(s)) {
    const p = panes().find((x) => x.terminal === a);
    if (!p || panes().filter((x) => x.tab === p.tab).length !== 1) continue;
    run("tab.rename", { id: p.tab, name: String(nome).slice(0, 40) });
    n++;
  }
  return n;
}
