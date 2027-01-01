// Le risposte di Volta alle sessioni: il nome e /inizio portati in Claude Code, la risposta della Coda e
// della checklist nella scheda o in background, Approva e Nega sui permessi, la ripresa da sola, il giudice
// dei permessi e il registro delle carte (volta_carte.py). Lo chiamano la Coda e la colonna di volta.js.
// Staccato da dati.js il 27/11/2026 (#5585): dati.js resta la base, con config.js, terminali.js e registro.js.

import { exec, appHome, hc, terminals } from "herdr";
import { attachLocale, percorsoWindows } from "./aggancio.js";
import { claudeDavanti, daIniziare, daPortare } from "./sessioni.js";
import { casellaVuota, eraSuggerimento, nonForzare, PROVA_SUGGERIMENTO, testoCasella, dialogoPermesso, percheNonEntra, permessoCombacia, permessoUguale } from "./coda-logica.js";
import { entroDi, tettoDi } from "./tetti.js";
import { altreMacchine, nuda, terminaliDi } from "./terminali.js";
import { cambiaSessione, nomeMacchina } from "./dati.js";
import { config, esito } from "./config.js";
import { pausa } from "./registro.js";

// Porta in Claude Code il nome scritto dalla persona: /rename nella scheda della sessione, così il
// nome compare anche in claude agents e in /resume. Solo se la sessione è ferma (daPortare), ha una
// scheda in questa finestra con Claude dentro e la casella vuota: mai sopra una bozza. Poi lo segna
// alla sonda (--portato), così non lo riscrive. Torna true se l'ha portato; altrimenti si riprova
// alla lettura dopo.
// Lo stesso nome non si riscrive per PORTA_MS: se la sonda non riesce a segnarlo (macchina lenta, rete
// giù) daPortare resta, e senza questa memoria /rename finiva nella conversazione a ogni lettura.
// In quel tempo si riprova solo a segnarlo.
export const PORTA_MS = 5 * 60 * 1000;
const portati = new Map(); // sessionId → { nome, quando }

// La casella mostra solo il suggerimento grigio di Claude Code (eraSuggerimento di coda-logica.js)? Scrive la
// lettera di prova, rilegge e la toglie: con una bozza vera la casella torna com'era. Torna true se era vuota.
// Si toglie anche se la rilettura lancia (rev-5/12): senza, la "x" restava nella bozza.
// Chi si metteva a scrivere in quei 300 ms perdeva l'ultima lettera e si teneva la "x": il backspace vale dove sta il
// cursore (1/1/2027). Se la "x" è in testa, o in mezzo a ciò che ha scritto, si toglie contando dall'inizio, e la fine della
// frase non conta. Sono tasti di un solo hc keys: fra l'uno e l'altro non entra una lettera della persona.
function togliProva(prima, dopo) {
  const bozza = testoCasella(prima), ora = dopo?.code === 0 ? testoCasella(dopo.stdout) ?? "" : "";
  const posto = !ora.startsWith(bozza) ? (ora.startsWith(PROVA_SUGGERIMENTO) ? 0 : -1)
    : ora.startsWith(bozza + PROVA_SUGGERIMENTO) && ora.length > bozza.length + 1 ? bozza.length : -1;
  return posto < 0 ? ["backspace"] : ["ctrl+a", ...Array(posto).fill("right"), "delete", "ctrl+e"];
}
async function soloSuggerimento(a, schermo) {
  if (!testoCasella(schermo) || dialogoPermesso(schermo)) return false;
  const k = await hc(["keys", a, PROVA_SUGGERIMENTO]);
  if (k.code !== 0) return false;
  let dopo;
  try {
    await pausa(300);
    dopo = await hc(["read", a]);
  } finally {
    await hc(["keys", a, ...togliProva(schermo, dopo)]);
  }
  return dopo.code === 0 && eraSuggerimento(schermo, dopo.stdout);
}

// La prova del suggerimento nei comandi che Volta scrive da sola a ogni lettura (/rename, /inizio). Lì la
// casella con testo può essere la persona che scrive: la "x" e il backspace a ogni lettura le rubavano un
// tasto (rev-5/12). Si prova solo un testo rimasto uguale per CASELLA_FERMA_MS, e una bozza provata non si
// riprova per PORTA_MS se il testo non cambia. Un suggerimento resta fermo, e alla lettura dopo passa.
export const CASELLA_FERMA_MS = 3000;
const caselle = new Map(); // scheda → { testo, da, bozza }
async function casellaLibera(a, schermo) {
  if (casellaVuota(schermo)) return true;
  const testo = testoCasella(schermo), ora = Date.now();
  let c = caselle.get(a);
  if (!c || c.testo !== testo) caselle.set(a, c = { testo, da: ora, bozza: 0 });
  if (!testo || ora - c.da < CASELLA_FERMA_MS || ora - c.bozza < PORTA_MS) return false;
  const libera = await soloSuggerimento(a, schermo);
  if (!libera) c.bozza = Date.now();
  return libera;
}

// Scrive un comando di Claude Code (/rename, /inizio) nella prima scheda buona della sessione, solo
// a casella vuota o col solo suggerimento (casellaLibera). Torna true se l'ha scritto.
async function scriviComando(s, testo) {
  let scritto = false;
  // la prima scheda buona: una sessione può averne più d'una, e una può essere rimasta con la shell
  for (const a of terminaliDi(s, true)) {
    if (await nuda(a)) continue;
    try {
      const schermo = await hc(["read", a]);
      if (schermo.code !== 0 || !(await casellaLibera(a, schermo.stdout))) continue;
      const r = await hc(["send", a, testo]);
      scritto = r.code === 0;
    } catch { /* si prova la scheda dopo */ }
    break;
  }
  return scritto;
}
const scriviNome = (s, nome) => scriviComando(s, `/rename ${nome}`);

// La risposta della Coda e della checklist nella scheda, come scriviComando, ma dice perché non entra:
// l'errore va nel registro e nell'avviso (17/11/2026). La casella vuota sullo schermo vuol dire che non
// c'è un dialogo aperto: se hc send rifiuta la scheda perché la conversazione aspetta la persona
// (stato blocked dopo una domanda), si riprova una volta con --force.
async function scriviRisposta(s, testo) {
  // Prima le schede di questa finestra, poi quelle aperte dalla finestra di un'altra macchina: la risposta la manda una
  // persona, da una finestra sola. Il limite alle proprie (#5810) vale per /rename e /inizio, che partirebbero da tutte e
  // due; qui faceva perdere le scelte di una scheda interattiva (29/12/2026).
  const schede = [...new Set([...terminaliDi(s, true), ...terminaliDi(s)])];
  if (!schede.length) return { errore: "la sessione non ha una scheda aperta", mancata: true };
  let errore = "la scheda ha solo la shell, senza Claude", mancata = true;
  for (const a of schede) {
    if (await nuda(a)) continue;
    try {
      const r = await scriviNella(a, testo);
      if (!r.avanti) return r;
      errore = r.errore;
    } catch (e) {
      errore = `la scheda non risponde (${String(e?.message ?? e).slice(0, 80)})`;
      mancata = false;
    }
  }
  return { errore, ...(mancata ? { mancata } : {}) };
}

// hc send tiene fermo l'invio finché crede che la persona abbia una bozza: fino a draft_wait secondi (60) dal suo ultimo
// tasto. La crede aperta anche a casella vuota, se il testo è uscito senza Invio, Ctrl+U o backspace: un numero premuto in
// un dialogo, Esc Esc, Ctrl+W (#8062, 31/12/2026: 21 secondi fra Manda e l'arrivo). Un Ctrl+U lo libera, e a casella vuota
// non toglie niente. Prima Ctrl+E, che non cambia il testo: hc keys lo trattiene finché la persona ha smesso da tre
// secondi. Così la rilettura vede chi si è messo a scrivere intanto, e Ctrl+U non gli cancella la frase.
// Resta chi comincia a scrivere subito dopo la rilettura (#8067, misurato il 31/12/2026: nei primi 10 ms): hc keys trattiene
// Ctrl+U finché ha smesso, poi gli cancella tutta la frase, e ucciderlo non lo ferma. Un Ctrl+U tornato tardi vuol dire
// quello: Ctrl+Y di Claude Code rimette la frase, e il messaggio non parte.
// Torna il motivo per non scrivere, o null. Uno schermo senza casella (un dialogo) lo giudica hc send, come prima.
const TRATTENUTO_MS = 1500;  // Ctrl+U arriva in 50 ms; trattenuto, in tre secondi o più
async function liberaInvio(a, prima) {
  if ((await hc(["keys", a, "ctrl+e"])).code !== 0) return null;
  const dopo = await hc(["read", a]);
  if (dopo.code !== 0 || dialogoPermesso(dopo.stdout) || testoCasella(dopo.stdout) === null) return null;
  if (testoCasella(dopo.stdout) !== "" && testoCasella(dopo.stdout) !== testoCasella(prima)) return percheNonEntra(dopo.stdout);
  const da = Date.now();
  await hc(["keys", a, "ctrl+u"]);
  if (Date.now() - da < TRATTENUTO_MS) return null;
  await hc(["keys", a, "ctrl+y"]);
  await pausa(300);
  const poi = await hc(["read", a]);
  if (poi.code !== 0) return "hc read non legge la scheda";
  // casella ancora vuota: era solo lenta la macchina, e non c'era niente da rimettere
  return testoCasella(poi.stdout) === testoCasella(prima) ? null : percheNonEntra(poi.stdout);
}

// Scrive `testo` nel terminale `a` con Claude dentro, a casella vuota. Torna { ok }, { errore } oppure
// { errore, avanti: true } quando lo schermo non lo lascia entrare e si può provare un altro terminale.
// `mancata` (#7598) vuol dire che il testo di sicuro non è entrato; senza, l'esito di un errore è incerto.
async function scriviNella(a, testo) {
  const schermo = await hc(["read", a]);
  if (schermo.code !== 0) return { errore: "hc read non legge la scheda", avanti: true };
  const perche = percheNonEntra(schermo.stdout);
  if (perche && !(await soloSuggerimento(a, schermo.stdout))) return { errore: perche, avanti: true };
  const scrive = await liberaInvio(a, schermo.stdout);
  if (scrive) return { errore: scrive, mancata: true };
  let r = await hc(["send", a, testo]);
  if (r.code !== 0) {
    // prima di --force si rilegge lo schermo (F8, #6905): dopo il rifiuto può essere comparso un dialogo di
    // permesso, e --force lo avrebbe risposto col testo. Si forza solo con la casella vuota e senza dialogo.
    const dopo = await hc(["read", a]);
    let no = dopo.code !== 0 ? "hc read non legge la scheda" : nonForzare(dopo.stdout);
    // un suggerimento comparso dopo il rifiuto non è una bozza (soloSuggerimento salta i dialoghi)
    if (no && dopo.code === 0 && await soloSuggerimento(a, dopo.stdout)) no = null;
    if (no) return { errore: no, mancata: true };
    r = await hc(["send", "--force", a, testo]);
  }
  return r.code === 0 ? { ok: true } : { errore: `hc send non scrive: ${String(r.stderr || r.stdout || "").trim().slice(0, 120)}` };
}

// Il congedo di una sessione viva in una cartella non fidata (#7228, difetto 2): claude --bg --resume rifiuta
// la cartella, e la sonda non la riprende con /fine. Il 4/12 il congedo è stato rifiutato tre volte, e la
// sessione tornava nell'elenco. Ora il testo di /fine va nella sessione viva, da un aggancio senza scheda
// (hc run): nessun pannello lo mostra, e chiuderlo non manda la sessione in congedo (#5630). Dopo l'invio
// l'aggancio si chiude e la sessione continua da sola: lo stop a turno finito lo fa passoCongedo.
// Torna { ok } oppure { errore }.
// Una sessione di un'altra macchina collegata (6/12/2026): l'aggancio nasce nel core di quella macchina con
// hc run --on, come le schede di aggancia() in aperture.js. Con ssh -t da qui Herdr vede ssh e non Claude:
// "Claude non compare" a ogni prova, il congedo rifiutato e la sessione di nuovo nell'elenco, in ciclo.
export const DAL_VIVO_ENTRO = 30000, DAL_VIVO_OGNI = 1000, DAL_VIVO_PROVE = 5;
export function argvDalVivo(s, macchine = altreMacchine()) {
  const loc = attachLocale(s?.attach);
  if (!loc || percorsoWindows(loc[0]) || !macchine.some((m) => m.host === s.host && !m.giu)) return s.attach;
  return ["--on", s.host, "--", ...loc];
}
// Una bozza nella casella (29/12/2026: due lettere battute per sbaglio) fermava la chiusura chiesta dalla persona. Con `svuota`
// si cancella con Ctrl+U, una riga per volta; con un dialogo o uno schermo senza casella non si tocca niente.
export const SVUOTA_PROVE = 12;
async function svuotaCasella(a) {
  for (let i = 0; i <= SVUOTA_PROVE; i++) {
    const r = await hc(["read", a]);
    if (r.code !== 0 || dialogoPermesso(r.stdout) || testoCasella(r.stdout) === null) return false;
    if (casellaVuota(r.stdout)) return true;
    if (i === SVUOTA_PROVE || (await hc(["keys", a, "ctrl+u"])).code !== 0) return false;
    await pausa(300);
  }
  return false;
}
export async function congedaDalVivo(s, testo, { svuota = false } = {}) {
  if (!Array.isArray(s?.attach) || !s.attach.length) return { errore: "la sessione non ha un aggancio" };
  let a = null;
  try {
    const argv = argvDalVivo(s);
    const r = await hc(["run", "--bg", "--json", "--no-parent", "--rm", "--label", `arturo.congedo=${s.id}`, ...(argv[0] === "--on" ? argv : ["--", ...argv])]);
    if (r.code === 0) { try { a = JSON.parse(r.stdout || "{}").address ?? null; } catch { a = null; } }
    if (!a) return { errore: "hc run non apre l'aggancio della sessione" };
    const davanti = () => claudeDavanti(terminals().find((t) => t.address === a) ?? null);
    // a giri contati, come aspettaClaude di aperture.js
    for (let i = 0; i < DAL_VIVO_ENTRO / DAL_VIVO_OGNI && !davanti(); i++) await pausa(DAL_VIVO_OGNI);
    if (!davanti()) return { errore: "Claude non compare nell'aggancio della sessione" };
    // appena agganciato lo schermo può non mostrare ancora la casella: qualche prova a un secondo
    let w = { errore: "la casella non compare", avanti: true };
    for (let i = 0; i < DAL_VIVO_PROVE && w.avanti; i++) {
      w = await scriviNella(a, testo);
      if (w.avanti) await pausa(DAL_VIVO_OGNI);
    }
    if (!w.ok && w.avanti && svuota && await svuotaCasella(a)) w = await scriviNella(a, testo);
    if (!w.ok) return { errore: w.errore };
    // il testo entra nella conversazione prima che l'aggancio si chiuda
    await pausa(2 * DAL_VIVO_OGNI);
    return { ok: true };
  } catch (e) {
    return { errore: `l'aggancio non risponde (${String(e?.message ?? e).slice(0, 80)})` };
  } finally {
    if (a) await hc(["kill", a]).catch(() => null);
  }
}

// Quante schede di questa finestra mostrano la sessione: per canaleRisposta() di coda-logica.js.
export const schedeRisposta = (s) => terminaliDi(s).length;

// La risposta della Coda alla sessione (#5721), sul canale scelto da canaleRisposta(): "scheda" la scrive
// nella scheda a casella vuota, "background" passa da volta_sonda.py rispondi (stop e ripresa con la
// risposta). Gli altri canali li apre chi chiama. Torna { ok } oppure { errore, rifiutata? }.
// Attesa: ATTESA_AZIONE più ATTESA_NASCITA della sonda, come iniziaSessione.
export async function rispondiSessione(s, testo, canale) {
  if (canale === "scheda") return scriviRisposta(s, testo);
  if (canale !== "background") return { errore: `canale ${canale}: la risposta non parte da qui` };
  const cfg = await config();
  try {
    const r = await exec(cfg.python, [cfg.volta, ...entroDi("rispondi"), "rispondi", s.host ?? "qui", s.id, s.sessionId,
      ...(s.cartella ? ["--cartella", s.cartella] : []), "--", testo], { timeout: tettoDi("rispondi") });
    return esito(r);
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

// Approva o Nega su una carta di permesso (#5501, step 4 del piano dell'Orchestratore, 22/11/2026). `scelta`:
// "si" o "no". Cerca la scheda che mostra la sessione (volta.js la apre prima se manca: su un'altra macchina
// compare quando il suo core risponde), legge lo schermo finché il dialogo arriva, controlla che chieda la
// stessa cosa della carta (permessoCombacia di coda-logica.js) e preme il numero di Yes o di No letto dallo
// schermo: il tasto sceglie subito, senza Invio (VOLTA.md, step 1). Poi rilegge: il dialogo deve essere
// sparito. Ogni dubbio torna { errore } senza aver premuto niente. Torna { ok, tasto } | { errore }.
// Il sì parte solo se la carta mostrava tutta la richiesta (permessoUguale) e se `vale()`, chiesto subito prima del tasto,
// dice che la richiesta della sessione è ancora quella (#8042): un comando identico chiesto dopo è un'altra richiesta.
export const PERMESSO_ENTRO_MS = 15000;
export const PERMESSO_OGNI_MS = 500;
export async function rispondiPermesso(s, c, scelta, vale = () => true) {
  let d = null, a = null, vuota = true;
  for (let t = 0; t <= PERMESSO_ENTRO_MS && !d; t += PERMESSO_OGNI_MS) {
    for (const x of terminaliDi(s)) {
      if (await nuda(x)) continue;
      vuota = false;
      let schermo;
      try { schermo = await hc(["read", x]); } catch { continue; }
      if (schermo.code !== 0) continue;
      d = dialogoPermesso(schermo.stdout);
      if (d) { a = x; break; }
    }
    if (!d) await pausa(PERMESSO_OGNI_MS);
  }
  if (!d) return { errore: vuota ? "la sua scheda non si è aperta in tempo" : "nella sua scheda non vedo il dialogo del permesso" };
  // il dialogo scrive i percorsi dalla cartella dove la sessione lavora adesso, o da quella dove è nata
  const cartelle = [s.lavoraIn, s.cartella];
  if (!permessoCombacia(c, d, cartelle)) return { errore: "il dialogo nella scheda chiede un'altra cosa: guarda tu" };
  if (scelta === "si" && !permessoUguale(c, d, cartelle)) return { errore: "la carta non mostrava tutta la richiesta: leggila e approva lì" };
  const n = scelta === "si" ? d.si : d.no;
  if (!n) return { errore: `nel dialogo non trovo ${scelta === "si" ? "Yes" : "No"}` };
  if (!vale()) return { errore: "intanto la richiesta è cambiata: guarda tu" };
  const k = await hc(["keys", a, String(n)]);
  if (k.code !== 0) return { errore: "il tasto non arriva alla scheda" };
  await pausa(PERMESSO_OGNI_MS * 2);
  try {
    const dopo = await hc(["read", a]);
    const ancora = dopo.code === 0 ? dialogoPermesso(dopo.stdout) : null;
    if (ancora && permessoCombacia(c, ancora, cartelle)) return { errore: "il dialogo è ancora lì dopo il tasto" };
  } catch { /* la rilettura non decide: il tasto è arrivato */ }
  return { ok: true, tasto: n };
}

// Il giudice dei permessi acceso o spento su una macchina (tasto G dell'Orchestratore, Fase 2 del piano del
// 20/11/2026): volta_sonda.py giudice scrive o toglie cache/giudice-spento. Torna { ok, giudice } | { errore }.
export async function giudiceSu(host, stato) {
  const cfg = await config();
  try {
    return esito(await exec(cfg.python, [cfg.volta, ...entroDi("giudice"), "giudice", host ?? "qui", stato], { timeout: tettoDi("giudice") }));
  } catch (e) {
    return { errore: `${nomeMacchina(host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

// La ripresa da sola (#5882): il canale come la risposta della Coda, ma solo dove arriva senza la persona.
// Una scheda di questa finestra: il testo si scrive lì. Una scheda di un'altra finestra: lo fa quella. In
// background senza schede: stop e ripresa col testo (rispondi). Prima volta_sonda.py ripresa conta il
// tentativo sulla macchina della sessione, e rifiuta con la rete giù o un tentativo già fatto.
// Un rifiuto certo (la casella occupata, un dialogo, la sonda che non ferma la sessione) si segna `mancata` nel
// registro dei tentativi (#7598), e quandoRipresa riprova; un esito incerto no, o il testo partirebbe due volte.
// Torna { ok, tentativo } | { errore, rifiutata?, rete?, salta?, mancata? }.
export async function riprendiDaSola(s, testo) {
  const canale = terminaliDi(s, true).length ? "scheda" : terminaliDi(s).length ? null : s.tipo === "background" ? "background" : null;
  if (!canale) return { errore: "la sessione la raggiunge un'altra finestra", salta: true };
  const cfg = await config();
  const conta = async (...altro) => esito(await exec(cfg.python, [cfg.volta, ...entroDi("ripresa"), "ripresa", s.host ?? "qui", s.sessionId, "--errore", s.errore.quando,
    "--tipo", s.errore.tipo, ...(s.riuscita ? ["--riuscita", s.riuscita] : []), ...altro], { timeout: tettoDi("ripresa") }));
  let r;
  try {
    r = await conta();
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
  if (r.errore) return r;
  const m = await rispondiSessione(s, testo, canale);
  const mancata = !m.ok && (m.mancata === true || (m.rifiutata === true && m.fermata === false));
  // se il segno non si scrive il tentativo resta contato: la riga dice comunque che la ripresa non è arrivata
  if (mancata) await conta("--mancata").catch(() => null);
  return { ...m, ...(mancata ? { mancata } : {}), tentativo: r.tentativo, canale };
}

// Una riga nel registro delle risposte (volta_carte.py risposta, rigaRisposta() di coda-logica.js): per la
// misura delle raccomandazioni accettate. Una scrittura che non riesce non ferma la Coda.
// Le carte scartate dalla Coda (16/11/2026): volta_carte.py le tiene in scartate.json accanto al registro.
export async function scartaCarta(chiaveCarta, quando) {
  try {
    const cfg = await config();
    await exec(cfg.python, [`${appHome()}/mods/arturo/volta_carte.py`, ...entroDi("carte"), "scarta", JSON.stringify({ chiave: chiaveCarta, quando })], { timeout: tettoDi("carte") });
  } catch { /* resta scartata fino al riavvio */ }
}
export async function leggiScartate() {
  try {
    const cfg = await config();
    const d = esito(await exec(cfg.python, [`${appHome()}/mods/arturo/volta_carte.py`, ...entroDi("carte"), "scartate"], { timeout: tettoDi("carte") }));
    return d.errore ? {} : d;
  } catch { return {}; }
}

export async function registraRisposta(riga) {
  try {
    const cfg = await config();
    await exec(cfg.python, [`${appHome()}/mods/arturo/volta_carte.py`, ...entroDi("carte"), "risposta", JSON.stringify(riga)], { timeout: tettoDi("carte") });
  } catch { /* il registro non ferma la Coda */ }
}

export async function portaNome(s) {
  const nome = daPortare(s);
  if (!nome) return false;
  const p = portati.get(s.sessionId);
  let scritto = Boolean(p) && p.nome === nome && Date.now() - p.quando < PORTA_MS;
  if (!scritto) {
    scritto = await scriviNome(s, nome);
    if (scritto) portati.set(s.sessionId, { nome, quando: Date.now() });
  }
  if (!scritto) return false;
  const esito = await cambiaSessione(s, "nome", nome, ["--portato"]);
  return Boolean(esito.ok);
}

// Una sessione spostata dalla persona in un altro progetto riparte da /inizio di quel progetto, così
// carica handoff, task e scheda (#5465, 12/11/2026: "Volta lancia /inizio a ogni spostamento").
// Solo a sessione ferma (daIniziare). Con una scheda in questa finestra /inizio si scrive lì, a casella
// vuota; in background senza scheda la sonda la ferma e la riprende col solo /inizio (inizia, come il
// congedo); un'interattiva in un Terminale non si raggiunge, e lo dice chi chiama (come "terminale").
// Poi il segno alla sonda (--iniziato). Lo stesso progetto non si riscrive per PORTA_MS, come il nome.
// `ripresa`: false nelle finestre che non hanno fatto lo spostamento. Lì vale solo la scheda: ogni
// finestra di Volta vede la stessa sessione, e la ripresa partirebbe una volta per finestra.
// Torna { fatto, come } con come = scheda | ripresa | terminale.
const iniziati = new Map(); // sessionId → { slug, quando, come }

export async function iniziaSessione(s, slug) {
  const cfg = await config();
  try {
    const r = await exec(cfg.python, [cfg.volta, ...entroDi("inizia"), "inizia", s.host ?? "qui", s.id, s.sessionId, slug, ...(s.cartella ? ["--cartella", s.cartella] : [])], { timeout: tettoDi("inizia") });
    return esito(r);
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

export async function portaInizio(s, ripresa = true) {
  const slug = daIniziare(s);
  if (!slug) return { fatto: false };
  const p = iniziati.get(s.sessionId);
  let come = p && p.slug === slug && Date.now() - p.quando < PORTA_MS ? p.come : null;
  // senza Arturo (F5 punto 2, #6827) /inizio non c'è: il progetto si segna e basta
  if (!come && (await config())?.capacita?.arturo === false) come = "senza";
  if (!come) {
    if (terminaliDi(s, true).length) come = (await scriviComando(s, `/inizio ${slug}`)) ? "scheda" : null;
    // una scheda c'è ma l'ha aperta un'altra finestra: /inizio lo scrive quella (#5810)
    else if (terminaliDi(s).length) return { fatto: false };
    else if (!ripresa) return { fatto: false };
    else if (s.tipo === "background") come = (await iniziaSessione(s, slug)).ok ? "ripresa" : null;
    else come = "terminale";
    if (come) iniziati.set(s.sessionId, { slug, quando: Date.now(), come });
  }
  if (!come) return { fatto: false };
  const esito = await cambiaSessione(s, "progetto", slug, ["--iniziato"]);
  return { fatto: Boolean(esito.ok), come };
}
