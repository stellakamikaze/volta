// Le aperture di Volta: le schede che agganciano una sessione (apriSessione, aggancia, la veglia
// sull'aggancio), le nascite delle sessioni nuove (nasciSu, Duplica, Fork, la fila dei compiti) e i gesti
// che le aprono dalla barra, dall'Orchestratore e dai comandi (apri, nuova, compito, chiedi, spostaScheda).
// Staccato da dati.js il 27/11/2026 (#5585): dati.js, config.js, terminali.js e registro.js restano la base e non
// importano da qui.

import { exec, home, hc, spaces, run, notify, shared, setShared, terminals, focused } from "herdr";
import { ETICHETTA, suaScheda, argvScheda, motivoUscita, rigaRilancio, tastiPulizia, percorsoWindows, macchinaIndirizzo, argvRemoto, argvConStato, attachLocale, schedaDelProgetto, GUARDATA } from "./aggancio.js";
import { macchinaDelProgetto, riparteAlClic, titolo, chiave as chiaveSessione, unaPerConversazione, titoloFork, daAgganciare, gruppi, visibili, servizioAcceso, claudeDavanti, nomeProgetto as nomeProgettoDi, sa, senzaArturo, voloMuto } from "./sessioni.js";
import { senzaProve } from "./congedo-logica.js";
import { tettoDi, entroDi, dormitiDa } from "./tetti.js";
import { testoTodo, testoObiettivo } from "./coda-logica.js";
import { promptCompito, avvisoCompito, avvisoAttesa, comandoRiscrivi, testoCollega, SCHEDA_COLLEGA, testoCopia, SCHEDA_COPIA } from "./compito-logica.js";
import { SPAZIO_LIBERO, canonico, elencoVolta, libero, nomeMacchina, spazio, spazioOvunque } from "./dati.js";
import { altreMacchine, chiudiSchede, comando, dove, ioQui, mostra, nuda, schedeDi, schedeDiClaude, statoAgganciata } from "./terminali.js";
import { annota, pausa, registra } from "./registro.js";
import { config, esito, prima, richiesta, trovaProgetti, volo } from "./config.js";

// La sessione agganciata nella scheda `g` (schedaAgganciata di terminali.js) come la elenca Volta, o null: per macchina e
// id (#6911). Se la scheda non dice la macchina decide l'argv, poi la copia che non è ferma (#5634).
async function sessioneDi(g) {
  try {
    const l = (await elencoVolta()).sessioni.filter((x) => (g.host ? chiaveSessione(x) === `${g.host}:${g.id}` : x?.id === g.id) && Array.isArray(x.attach));
    if (l.length < 2) return l[0] ?? null;
    const t = terminals().find((x) => x.address === g.terminal);
    const sua = t ? l.find((x) => suaScheda(t, x, true)) : null;
    if (sua) return sua;
    const vive = unaPerConversazione(l);
    return vive.length === 1 ? vive[0] : null;
  } catch {
    return null;
  }
}

// Il nome di una sessione nata senza una richiesta: finché resta quello, daRinominare di aggancio.js dà alla scheda il
// titolo vero appena c'è (#6973).
const senzaTitolo = (macchina) => `Richiesta su ${nomeMacchina(macchina)}`;

// Un testo che non è arrivato alla sessione: cosa fare a schermo, il motivo di hc nel registro (#7140). Torna { errore }
// come `ferma` di apriSpazio: lavoraSu rimette il todo da fare (#7829).
function nonScritto(r, poi = "Riprova fra poco.") {
  annota("testo alla sessione", prima(r.stderr) || `uscita ${r.code}`);
  const errore = "Non sono riuscito a scrivere alla sessione";
  notify({ title: errore, body: poi, level: "warning" });
  return { errore };
}

// Prima di scrivere a Claude in una scheda agganciata: se claude attach è uscito, nella scheda c'è la
// shell, e il testo di un todo ci finirebbe come comando. true: la scheda ha la shell, il testo non
// parte. La sessione si riapre nella sua scheda (apriSessione) e la persona riprova: il testo non si
// manda dopo il rilancio, perché nessuno dice quando Claude è pronto a riceverlo.
export async function tornataShell(g) {
  if (!(await nuda(g.terminal))) return false;
  const s = await sessioneDi(g);
  if (!s) {
    notify({ title: "La sessione di questa scheda è chiusa", body: "Chiudi la scheda e riapri la sessione dall'elenco di Volta.", level: "warning" });
    return true;
  }
  // Una sessione che si sposta o aspetta di spostarsi (shared arturo.volta.sposto di codasposta.js): riaprirla
  // qui riaccenderebbe la copia di partenza, viva su due macchine (#5635).
  const verso = shared("arturo.volta.sposto")?.[chiaveSessione(s)];
  if (verso) {
    notify({ title: `La sposto su ${nomeMacchina(verso)}`, body: "Riprova a spostamento finito, nella scheda d'arrivo.", level: "warning" });
    return true;
  }
  const r = await apriSessione(s, s.attach);
  if (r.errore) notify({ title: "La sessione era chiusa e non si riapre", body: r.errore, level: "error" });
  else {
    notify({ title: "Ho riaperto la sessione", body: "Riprova fra qualche secondo.", level: "warning" });
    r.veglia?.then((v) => { if (v?.errore) notify({ title: "La sessione non resta aperta", body: v.errore, level: "error" }); }).catch(() => {});
  }
  return true;
}

// Apre il progetto (il clic nella barra, Lavoraci, Fai il punto, la finestra Apri e i todo): ogni volta le sue
// sessioni vive senza scheda entrano come schede, anche quelle di altre macchine (9/12/2026, richiesta: "ogni
// volta che il progetto si apre"), come al clic sul gruppo nella colonna (apriTutte). Senza todo è apriTutte.
// Con un todo (`todoScelto`, {id, titolo}) Claude va prima su quel todo (apriSpazio); le altre sessioni
// entrano dietro, solo se lo spazio c'era già: una sessione che nasce adesso apre lo spazio da sé, e
// un'aggancia in parallelo ne farebbe un secondo.
export async function apri(nome, todoScelto) {
  if (!todoScelto) return apriTutte(nome, await gruppoDel(nome));
  segnaPiano([todoScelto.id], null);
  const cera = Boolean(spazio(canonico(nome)));
  const r = await apriSpazio(nome, todoScelto);
  if (cera) apriTutte(nome, await gruppoDel(nome), true).catch(() => {});
  return r;
}

// Il gruppo del progetto come nella colonna di Volta, vista Per progetto (gruppi di sessioni.js), dall'elenco
// della sonda filtrato come la colonna (visibili): niente sessioni in congedo, in chiusura o chiuse da te, che
// altrimenti rientrerebbero come schede a ogni apertura. null se il progetto non ha sessioni.
async function gruppoDel(nome) {
  const k = canonico(nome);
  const elenco = senzaProve(visibili(await elencoVolta(), shared("arturo.volta.congedi") ?? {}, shared("arturo.volta.chiuse") ?? {}));
  return gruppi(elenco, "progetto").find((g) => !g.raccolta && canonico(g.chiave) === k) ?? null;
}

// Lo spazio del progetto se c'è, altrimenti una sessione nuova che parte da /inizio, sulla macchina di "Nasce
// su". `todoScelto` ({id, titolo}) porta Claude direttamente su quel todo. Se il todo non arriva a nessuno l'avviso lo
// dice e torna { errore }: lavoraSu lo rimette da fare (#7829).
async function apriSpazio(nome, todoScelto) {
  const ferma = (title, body, level = "warning") => { notify({ title, body, level }); return { errore: title }; };
  nome = canonico(nome);
  if (todoScelto) await aspettaNascita(nome);
  // senza uno spazio qui, quello del progetto nel core di un'altra macchina (aggancia, #5802)
  const s = spazioOvunque(nome);
  if (s) {
    run("space.select", { id: s.id });
    if (!todoScelto) return;
    const testo = testoTodo(todoScelto);
    // Il todo va solo a una scheda la cui sessione lavora su questo progetto (#5485): Claude in una
    // scheda (agente di Herdr) o la scheda che aggancia una sessione in background. Senza, nasce sotto.
    const schede = schedeDiClaude(s);
    // Una sessione nata da poco può mancare nell'elenco: senza, ne nascerebbe una seconda (#7817).
    const elenco = (await elencoVolta()).sessioni, nuove = nonElencate(elenco);
    const x = schedaDelProgetto(schede, nome, [...elenco, ...nuove], shared("arturo.progetti"));
    const a = x?.a ?? null;
    // Uno spazio nato su un'altra macchina: si scrive nella scheda che la aggancia. hc send non scrive
    // se il programma aspetta una risposta, e così non risponde al posto della persona.
    const g = x?.g ?? null;
    if (g) {
      run("tab.select", { id: g.tab });
      if (statoAgganciata(g) === "blocked") return ferma("La sessione aspetta una tua risposta", "Rispondi nella sessione, poi riprova.");
      // la scheda di una sessione appena nata: il testo scritto prima che Claude compaia può perdersi
      if (nuove.some((n) => n.id === g.id && (!g.host || (n.host ?? "qui") === g.host))) await aspettaDavanti(g.terminal);
      if (await tornataShell(g)) return { errore: "la sessione era chiusa" };
      const r = await hc(["send", g.terminal, testo]);
      if (r.code !== 0) return nonScritto(r, "Se aspetta una tua risposta, rispondi nella sessione e riprova.");
      return;
    }
    if (a) {
      if (a.status === "blocked") return ferma("La sessione aspetta una tua risposta", "Rispondi nella sessione, poi riprova.");
      const r = await hc(["send", a.address, testo]);
      if (r.code !== 0) return nonScritto(r);
      return;
    }
    // Nessuna sessione dello spazio lavora su questo progetto: il todo non va a quella di un altro, e
    // nasce una sessione nuova che parte da /inizio col todo, come per un progetto senza spazio.
    if (schede.length) notify({ title: "Apro una sessione nuova per questo todo", body: "Le sessioni di questo spazio lavorano su un altro progetto.", level: "info", timeout: 5000 });
  }
  const prompt = todoScelto ? `/inizio ${nome} -- #${todoScelto.id} ${pulito(todoScelto.titolo)}` : `/inizio ${nome}`;
  // Con "Nasce su" su questa macchina, un progetto la cui cartella sta solo altrove nasce lì (campo
  // macchina: della scheda del progetto). Una scelta esplicita in "Nasce su" vince sempre.
  const d = dove();
  const sua = d === "qui" ? macchinaDelProgetto(shared("arturo.progetti")?.[nome]?.macchine, shared("arturo.volta.macchine")) : null;
  return nasciSu(sua ?? d, prompt, nome);
}

// Lavoraci mentre nasce una sessione dello stesso progetto (#7817): aspetta che la sua scheda ci sia, e il todo va lì.
// A giri contati, come le altre attese; `inArrivo` ({ progetto: ora }) scade come il segno della nascita (NASCITA_MAX).
const ASPETTO_OGNI = 500;
const inArrivo = new Map();
async function aspettaNascita(nome) {
  const nasce = () => Date.now() - (inArrivo.get(nome) ?? 0) < NASCITA_MAX;
  if (!nasce()) return;
  notify({ title: "Il todo aspetta la sessione che sta nascendo", body: "Glielo mando appena è pronta.", level: "info" });
  for (let i = 0; i < NASCITA_MAX / ASPETTO_OGNI && nasce(); i++) await pausa(ASPETTO_OGNI);
}

// Aspetta che Claude compaia nella scheda, al più DAVANTI_ENTRO ms; poi si scrive lo stesso, come in ogni scheda.
const DAVANTI_ENTRO = 10000;
async function aspettaDavanti(indirizzo) {
  const visto = () => claudeDavanti(terminals().find((x) => x.address === indirizzo));
  for (let i = 0; i < DAVANTI_ENTRO / VISIBILE_OGNI && !visto(); i++) await pausa(VISIBILE_OGNI);
}

// "Lavoraci con un piano" del pannello Da fare (24/12/2026): sempre una sessione nuova, anche con una già aperta sul
// progetto. L'obiettivo di /goal occupa la sessione fino alla fine, e toglierebbe quello che ci fosse già.
// Torna { ok, id } o { errore, id? }: con l'id la sessione è nata, anche se la sua scheda non si apre.
// Un avviso dice scheda, progetto e macchina, e col clic la porta davanti (#7825): la scheda nasce dietro se nel
// frattempo ne hai guardata un'altra (apriSessione).
export async function apriPiano(nome, ids) {
  nome = canonico(nome);
  const d = dove();
  const sua = d === "qui" ? macchinaDelProgetto(shared("arturo.progetti")?.[nome]?.macchine, shared("arturo.volta.macchine")) : null;
  const host = sua ?? d, scheda = ids.length === 1 ? `Piano sul todo #${ids[0]}` : `Piano su ${ids.length} todo`;
  const r = await nasciSu(host, testoObiettivo(nome, ids), nome, scheda);
  if (r.id) segnaPiano(ids, chiaveSessione({ host, id: r.id }));
  if (r.ok) notify({ title: "Il piano è partito", body: `${nomeProgettoDi(nome)} · ${nomeMacchina(host)}, nella scheda "${scheda}". Clicca per aprirla.`, level: "info", ...alClic({ host, id: r.id }) });
  return r;
}

// Quale sessione lavora sui todo di un piano (#7829): shared arturo.volta.piani, { numero del todo: chiave della sessione },
// al più PIANI_MAX, e oltre escono i numeri più bassi. "Vai" porta alla sua scheda; senza, apriva lo spazio del
// progetto. Con `k` null il todo non è più del piano: Lavoraci lo ha dato a un'altra sessione.
const PIANI_MAX = 40;
function segnaPiano(ids, k) {
  const prima = shared("arturo.volta.piani") ?? {}, suoi = ids.map(String);
  if (!k && !suoi.some((id) => id in prima)) return;
  const altri = Object.entries(prima).filter(([id]) => !suoi.includes(id)).slice(-Math.max(1, PIANI_MAX - suoi.length));
  setShared("arturo.volta.piani", Object.fromEntries([...altri, ...(k ? suoi.map((id) => [id, k]) : [])]));
}

// La chiave della sessione del piano che ha il todo `id`, se è ancora aperta; altrimenti null.
export async function pianoDel(id) {
  const k = shared("arturo.volta.piani")?.[String(id)];
  if (!k) return null;
  const { sessioni } = visibili(await elencoVolta(), shared("arturo.volta.congedi") ?? {}, shared("arturo.volta.chiuse") ?? {});
  return nataDietro(k, sessioni) || sessioni.some((s) => chiaveSessione(s) === k) ? k : null;
}

// Il clic sul gruppo di un progetto nella colonna di Volta (#6686, 26/11/2026): mostra come schede tutte le
// sessioni vive del progetto. Apre il progetto come apri() e poi aggancia, una dopo l'altra e dietro, le
// sessioni del gruppo `g` (gruppi di sessioni.js) che non hanno ancora una scheda (daAgganciare). Anche
// quelle di un'altra macchina entrano nello spazio di qui, con ssh (aggancia con `qui`): lo spazio di quella
// macchina resta com'è. Senza spazio qui e con sessioni da agganciare non nasce una sessione nuova da
// /inizio: la prima scheda apre lo spazio e viene davanti, le altre restano dietro. Gli errori vanno in una
// notifica sola, col conto. Torna { agganciate, errori }. Un secondo clic sullo stesso gruppo mentre il primo
// aggancia ancora non fa niente: vedrebbe senza scheda le stesse sessioni e le aggancerebbe due volte.
// `soloDietro` (apri con un todo): lo spazio l'ha già aperto apriSpazio, qui si agganciano le altre, tutte dietro.
// Il segno è un volo (config.js) e batte finché la finestra del mod che aggancia è viva: se si chiude a metà la sua promessa non torna
// più, il segno tace e il clic dopo riparte (#7822). Le sessioni già agganciate hanno la scheda, e daAgganciare le salta.
const tuttiInCorso = new Map();

export async function apriTutte(nome, g, soloDietro = false) {
  const k = canonico(nome);
  const prima = tuttiInCorso.get(k);
  if (prima && !voloMuto(prima, Date.now())) return { agganciate: 0, errori: 0, gia: true };
  const v = volo(agganciaTutte(nome, g, soloDietro).then((r) => ({ r }), (e) => ({ e })));
  tuttiInCorso.set(k, v);
  const { r, e } = await v.p;
  if (tuttiInCorso.get(k) === v) tuttiInCorso.delete(k);
  if (e) throw e;
  return r;
}

async function agganciaTutte(nome, g, soloDietro) {
  const lista = daAgganciare(g, (s) => schedeDi(s).length > 0);
  const cera = soloDietro || Boolean(spazio(canonico(nome)));
  if (!soloDietro && (!lista.length || cera)) await apriSpazio(nome);
  const errori = [];
  let agganciate = 0;
  for (const [i, s] of lista.entries()) {
    const davanti = i === 0 && !cera;
    const r = await apriSessione(s, s.attach, false, { qui: true, dietro: !davanti }).catch((e) => ({ errore: String(e?.message ?? e) }));
    if (r?.errore) errori.push(`${titolo(s).slice(0, 40)}: ${r.errore}`);
    else agganciate++;
    r?.veglia?.catch?.(() => {});
  }
  if (errori.length) notify({ title: errori.length === 1 ? "Una sessione non si è aperta" : `${errori.length} sessioni non si sono aperte`, body: errori.slice(0, 3).join("\n"), level: "warning" });
  registra("apri-tutte", { progetto: canonico(nome), agganciate, errori: errori.length });
  return { agganciate, errori: errori.length };
}

// Una richiesta nuova, senza progetto: Claude nella cartella dei progetti, sulla macchina scelta in
// "Nasce su". `soloQui`: le richieste di "Cosa posso chiedere" restano su questa macchina, perché
// parlano dei suoi progetti, dei suoi todo e della sua configurazione (chiedi()).
export async function nuova(prompt, soloQui = false) {
  return nasciSu(soloQui ? "qui" : dove(), prompt, null);
}

// Una conversazione nuova in un progetto (la tessera di ⌘T, 12/11/2026): sempre una sessione nuova
// che parte da /inizio, sulla macchina di "Nasce su", in una scheda nuova dello spazio del progetto se c'è
// (aggancia), altrimenti in uno spazio nuovo. apri() invece porta allo spazio che c'è già.
export async function conversazione(nome) {
  nome = canonico(nome);
  return nasciSu(dove(), `/inizio ${nome}`, nome);
}

// La scheda nuova (Sessione vuota, la prima tessera di ⌘T, o ⌘T in un layout senza tessere; comando
// arturo.volta-nuova): una sessione di Claude vuota, non una shell. Nasce
// in background sulla macchina di "Nasce su" e si aggancia nello spazio che la persona sta guardando,
// col suo progetto; dallo spazio libero, o senza spazio, nasce senza progetto. Parte pulita, senza
// /inizio (21/11/2026: "deve aprire una sessione pulita senza alcun inizio"): /inizio resta ad Apri un
// progetto, alla tessera di un progetto e a Duplica.
export async function nuovaScheda() {
  return nasciSu(dove(), "", progettoDavanti(), senzaTitolo(dove()), null, false, true);
}

// Il progetto dello spazio che la persona sta guardando, o null dallo spazio libero o senza spazio.
// Anche uno spazio di un'altra macchina dà il progetto: lì Volta apre le sessioni di quella macchina (#5802).
export function progettoDavanti() {
  const s = spaces().find((x) => x.active);
  return s?.named && !libero(s.name) ? canonico(s.name) : null;
}

// Il compito di ⌘N (#6186, leggiCompito di compito-logica.js): un progetto noto parte da "/inizio <slug> -- <compito>"
// sulla macchina del progetto, come apri() con un todo; un progetto nuovo e un compito senza progetto nascono
// sulla macchina di "Nasce su". Con `apri` (⌘Invio) la scheda si apre, altrimenti la sessione lavora dietro.
//
// Più compiti di fila (#6198, 21/11/2026): le sessioni nascono una alla volta, e un compito mandato durante
// una nascita aspetta il suo turno invece di ricevere "Sta già nascendo un'altra sessione". I compiti in
// attesa stanno in `compitiInFila`, nell'ordine in cui sono arrivati, al più COMPITI_IN_FILA_MAX: il primo è
// quello che nasce. Un avviso dice che il compito aspetta; quando nasce arriva "Compito partito", come
// sempre. La fila sta nella memoria della barra: se Volta si chiude, i compiti non ancora nati si perdono.
// Il clic su una scheda nuova durante una nascita riceve ancora l'avviso: la fila vale per i compiti.
export const COMPITI_IN_FILA_MAX = 8;

const FILA_OGNI_MS = 1000;

const compitiInFila = [];

// L'ora dell'ultimo passo di chi svuota la fila, 0 se nessuno la svuota (#7296, 6/12/2026). Prima era un
// flag che solo il finally spegneva: un'interruzione del tetto di QuickJS o un reload saltano il finally, e
// ogni ⌘N dopo restava su "Compito in attesa" per sempre. Un passo più vecchio di NASCITA_MAX vuol dire che
// chi svuotava è morto: nasciSu ha un tetto più corto, quindi chi è vivo fa un passo prima.
let filaPasso = 0;
// Il gettone di chi svuota la fila e se il compito in testa è già dentro nasciSu (revisione della PR 41).
// Chi riprende una fila ferma cambia il gettone: uno svuotatore creduto morto che si risveglia lo trova
// cambiato e se ne va senza togliere niente dalla fila. Il compito in testa si toglie solo se era già
// dentro nasciSu, cioè se può essere nato; prima di nasciSu resta in testa e nasce col nuovo svuotatore.
// Dentro nasciSu l'ora non si aggiorna (exec e apertura possono superare NASCITA_MAX): lì vale il doppio.
let filaGiro = 0;
let filaNasce = false;

// L'avviso di una richiesta che non parte: il clic riapre il dialogo col suo testo (#7885). Resta RISCRIVI_MS, perché il
// testo non sta da nessun'altra parte.
const RISCRIVI_MS = 10 * 60000;
const daRiscrivere = (x, motivo) => ({ body: `${String(motivo).replace(/[.\s]+$/, "")}. Clicca per riaprire la richiesta.`, timeout: RISCRIVI_MS, action: { name: comandoRiscrivi(x) } });

// Gli argomenti di nasciSu per un compito. Si calcolano prima dell'attesa: fra la fine dell'attesa e
// nasciSu non c'è nessun await, così un'altra nascita non si infila in mezzo.
async function nascitaCompito(x) {
  const d = x.macchina ?? dove();
  if (x.tipo === "progetto") {
    const nome = canonico(x.slug);
    const sua = d === "qui" ? macchinaDelProgetto(shared("arturo.progetti")?.[nome]?.macchine, shared("arturo.volta.macchine")) : null;
    return [sua ?? d, promptCompito({ ...x, slug: nome }), nome, null, null, !x.apri, false, x];
  }
  // un progetto nuovo: senza la skill dei task la sessione crea la cartella e basta (#6217)
  return [d, promptCompito(x, sa((await config()).capacita, "tasks")), x.tipo === "nuovo" ? x.slug : null, x.scheda ?? null, null, !x.apri, false, x];
}

// Libera la fila se chi la svuotava è morto. `sonni`: i sonni del Mac (volta.js), che non contano nell'attesa.
function liberaFila(sonni = []) {
  if (filaPasso && Date.now() - filaPasso - dormitiDa(filaPasso, sonni) > (filaNasce ? 2 * NASCITA_MAX : NASCITA_MAX)) {
    const nasceva = filaNasce;
    registra("fila ripartita", { ms: Date.now() - filaPasso, persi: nasceva && compitiInFila.length ? 1 : 0 });
    filaGiro++;
    filaPasso = 0;
    filaNasce = false;
    // Il compito in testa stava nascendo quando chi svuotava è morto: può essere nato, quindi non si rifà.
    if (nasceva) {
      const x = compitiInFila.shift();
      if (x) notify({ title: "La richiesta di prima si è interrotta", level: "warning", ...daRiscrivere(x, "Cercala fra le sessioni prima di rifarla: può essere nata") });
    }
  }
}

// I compiti rimasti in attesa dietro uno svuotatore morto (#7309): volta.js lo chiama ogni minuto. Prima ripartivano
// solo col ⌘N dopo, e senza un altro ⌘N non nascevano più.
export async function riparteFila(sonni = []) {
  liberaFila(sonni);
  return filaPasso || !compitiInFila.length ? null : svuotaFila();
}

export async function compito(x) {
  if (!x?.testo) return { errore: "compito vuoto" };
  liberaFila();
  if (compitiInFila.length >= COMPITI_IN_FILA_MAX) {
    notify({ title: "Troppe richieste in attesa", level: "warning", ...daRiscrivere(x, `Ce ne sono già ${COMPITI_IN_FILA_MAX}: questa non parte. Riprova quando ne è nata una`) });
    return { errore: "troppi compiti in attesa" };
  }
  const prima = compitiInFila.length;
  // la macchina è quella che la richiesta nomina, o quella di adesso: quando tocca a lui, "Nasce su" può già servire alla richiesta dopo (#7885)
  compitiInFila.push({ ...x, macchina: x.macchina ?? dove() });
  // la fila la svuota chi l'ha fatta partire: gli altri lasciano il compito e tornano. Davanti a lui: i
  // compiti in attesa, senza quello che sta nascendo.
  if (filaPasso) {
    notify({ title: "Richiesta in attesa", body: avvisoAttesa(Math.max(0, prima - 1)), level: "info" });
    return { ok: true, attesa: prima };
  }
  return svuotaFila();
}

// La sessione "Collega il database" (#6982): dopo Crea di Nuovo progetto, con un database approvato. Nasce su questa macchina, dove
// Arturo tiene i todo, e davanti, perché chiede tre sì e la chiave. Passa dalla fila di ⌘N: se intanto ne nasce un'altra aspetta.
export async function collegaDatabase() {
  const c = await config();
  if (!c.capacita.collega) return { errore: "questo Arturo non collega i database" };
  return compito({ tipo: "senza", slug: "", testo: testoCollega(c.radice, c.python), apri: true, macchina: "qui", scheda: SCHEDA_COLLEGA });
}

// La sessione "Copia su GitHub" (#6982): dopo Crea, con la casella della copia privata accesa. Come quella del database, e il
// primo invio lo decide la persona lì dentro, dopo aver visto l'elenco.
export async function copiaGithub() {
  const c = await config();
  if (!c.capacita.copia) return { errore: "questo Arturo non fa la copia privata su GitHub" };
  return compito({ tipo: "senza", slug: "", testo: testoCopia(c.radice, c.python), apri: true, macchina: "qui", scheda: SCHEDA_COPIA });
}

// Fa nascere i compiti in fila, uno alla volta. Torna l'esito dell'ultimo.
async function svuotaFila() {
  const mio = ++filaGiro;
  const vivo = () => filaGiro === mio;
  filaPasso = Date.now();
  let esito = null;
  try {
    for (let primo = true; compitiInFila.length; primo = false) {
      filaPasso = Date.now();
      filaNasce = false;
      try {
        const args = await nascitaCompito(compitiInFila[0]);
        if (!vivo()) return esito;
        // un'altra nascita sulla stessa macchina (un clic, un'altra finestra): inNascita la conta al più
        // NASCITA_MAX, poi si parte. Una nascita su un'altra macchina non ferma il compito (#5586).
        // Il primo compito dice qui che aspetta: gli altri l'hanno detto entrando in fila.
        if (primo && inNascita(args[0])) notify({ title: "Richiesta in attesa", body: avvisoAttesa(0), level: "info" });
        // Una pausa che torna subito (né orologio né Python) non aspetta niente: si esce, e nasciSu dice lui
        // se la nascita di prima è ancora in corso.
        while (inNascita(args[0])) {
          const t0 = Date.now();
          await pausa(FILA_OGNI_MS);
          if (!vivo()) return esito;
          filaPasso = Date.now();
          if (Date.now() - t0 < FILA_OGNI_MS / 2) break;
        }
        filaPasso = Date.now();
        filaNasce = true;
        esito = await nasciSu(...args);
      } catch (e) {
        esito = { errore: String(e?.message ?? e).slice(0, 160) };
        notify({ title: "La richiesta non parte", level: "error", ...daRiscrivere(compitiInFila[0], esito.errore) });
      }
      if (!vivo()) return esito;
      compitiInFila.shift();
    }
  } finally {
    if (vivo()) { filaPasso = 0; filaNasce = false; }
  }
  return esito;
}

// Le richieste da imparare: i pulsanti del benvenuto e della finestra "Cosa posso chiedere".
// dove: "nuova" apre sempre una conversazione nuova; "qui" scrive nella conversazione aperta,
// e senza conversazione ne apre una; "apri" apre la finestra dei progetti.
export const SUGGERIMENTI = [
  { id: "trova", titolo: "Trova i miei progetti", testo: "Arturo cerca sul computer le cartelle di lavoro e te le propone come progetti.",
    prompt: "Trova i miei progetti sul computer e proponimeli. Segui {trova}: la cartella di Arturo è {radice}.", dove: "nuova" },
  { id: "guidami", titolo: "Cosa faccio adesso?", testo: "Arturo guarda il lavoro recente e ti propone da dove partire.", prompt: "/guidami", dove: "qui" },
  { id: "ricorda", titolo: "Ricordami una cosa", testo: "Un todo nuovo, per te o per Arturo, nel progetto giusto.",
    prompt: "Voglio aggiungere un todo. Chiedimi cosa, per quale progetto e chi lo fa.", dove: "qui" },
  { id: "riprendi", titolo: "Riprendi un progetto", testo: "Scegli fra le tue cartelle: si riparte da dove eri rimasto.", dove: "apri" },
  { id: "fine", titolo: "Chiudi la giornata", testo: "Arturo salva il punto, aggiorna i todo e ti dice cosa resta.", prompt: "/fine", dove: "qui" },
  { id: "diagnosi", titolo: "Controlla che Arturo funzioni", testo: "Arturo prova la configurazione e ti dice se c'è qualcosa da sistemare.", prompt: "/diagnosi", dove: "nuova" },
];

// Esegue un suggerimento: nella conversazione aperta se c'è e non aspetta una risposta, altrimenti in una
// nuova su questa macchina, qualunque sia "Nasce su": tutti parlano di questa macchina (nuova()).
// La conversazione aperta è quella della scheda davanti, presa al momento del gesto (#7885): con un'altra scheda dello
// stesso spazio come ripiego, /fine chiudeva una sessione che la persona non stava guardando.
export async function chiedi(sug) {
  const s = spaces().find((x) => x.active && !x.machine);
  const tab = s?.tabs.find((t) => t.active);
  const davanti = tab ? schedeDiClaude({ ...s, tabs: [tab] }).filter((x) => !x.a || x.a.tab === tab.id) : [];
  const fuoco = focused()?.terminal;
  const c = await config();
  // {trova}: la guida di "Trova i miei progetti" che c'è davvero su questa macchina (TROVA_PROGETTI)
  const testo = String(sug.prompt ?? "");
  const prompt = richiesta(testo.includes("{trova}") ? testo.split("{trova}").join(await trovaProgetti(c.radice)) : testo, c.radice);
  if (sug.dove === "nuova") return nuova(prompt, true);
  // un agente di Herdr, oppure la scheda che aggancia una sessione (Herdr lì vede ssh o attach)
  const { a = null, g = null } = davanti.find((x) => x.terminale.address === fuoco) ?? davanti[0] ?? {};
  if (!a && !g) return nuova(prompt, true);
  if ((a ? a.status : statoAgganciata(g)) === "blocked") return notify({ title: "La sessione aspetta una tua risposta", body: "Rispondi nella conversazione, poi riprova.", level: "warning" });
  if (!a && (await tornataShell(g))) return;
  const r = await hc(["send", a ? a.address : g.terminal, prompt]);
  if (r.code !== 0) nonScritto(r);
}

// Gli agganci che Volta ha aperto e in cui Claude non è comparso (#6467, 25/11/2026), in shared
// arturo.volta.falliti: { indirizzo: { fase: "veglia" | "fallito", da } }. La veglia segna "veglia" appena
// la scheda c'è, toglie il segno quando Claude compare o l'aggancio riesce, e scrive "fallito" se la scheda
// muore prima di mostrare Claude o se Claude non resta. sparite() di aggancio.js salta questi indirizzi.
// Un segno vive FALLITI_MS: dopo un riavvio del core gli indirizzi ricominciano, e uno vecchio non deve
// coprire una scheda nuova.
const FALLITI_MS = 6 * 3600000;

function segnaAggancio(indirizzo, fase) {
  const ora = Date.now();
  const prima = shared("arturo.volta.falliti") ?? {};
  const tieni = Object.fromEntries(Object.entries(prima).filter(([k, v]) => k !== indirizzo && ora - (v?.da ?? 0) < FALLITI_MS));
  setShared("arturo.volta.falliti", fase ? { ...tieni, [indirizzo]: { fase, da: ora } } : tieni);
}

// I segni per sparite(). Una scheda dove adesso Claude c'è (un aggancio rilanciato a mano nella shell
// rimasta) perde il segno: la sua chiusura torna un gesto della persona.
export function agganciFalliti() {
  const l = shared("arturo.volta.falliti") ?? {};
  const vivi = Object.keys(l).filter((k) => claudeDavanti(terminals().find((x) => x.address === k)));
  for (const k of vivi) segnaAggancio(k, null);
  return vivi.length ? (shared("arturo.volta.falliti") ?? {}) : l;
}

// La scheda non c'è più fra i terminali di Herdr, o c'è ma non è viva.
function morta(indirizzo) {
  try {
    const t = terminals().find((x) => x.address === indirizzo);
    return !t || (t.state ?? "live") !== "live";
  } catch {
    return false;
  }
}

// Sul core di un'altra macchina l'etichetta usa la chiave di là, "qui:<id>" (etichettaVista di aggancio.js):
// così anche la finestra di quella macchina riconosce la scheda della sua sessione.
async function etichetta(t, s) {
  const v = chiaveSessione(macchinaIndirizzo(t?.address) ? { ...s, host: "qui" } : s);
  if (!t || t.labels?.[ETICHETTA] === v) return;
  try { await hc(["label", t.address, `${ETICHETTA}=${v}`]); } catch { /* resta l'argv */ }
}

// volta_sonda.py apri: il servizio di Claude acceso sulla macchina della sessione, e con `riavvia` la
// sessione fatta ripartire (claude respawn). { ok, riavviata } oppure { errore }.
// Attese: ATTESA_SERVIZIO di volta_sonda.py più 30 s; con riavvia anche ATTESA_AZIONE (come Riavvia).
export async function prepara(s, riavvia = false) {
  const c = await config();
  try {
    const r = await exec(c.python, [c.volta, ...entroDi(riavvia ? "apri_riavvia" : "apri"), "apri", s.host ?? "qui", s.id, ...(riavvia ? ["--riavvia"] : [])], { timeout: tettoDi(riavvia ? "apri_riavvia" : "apri") });
    const e = esito(r);
    if (!e.errore) servizioVisto(s.host);
    return e;
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

// Il servizio di Claude trovato acceso su `host` adesso (prepara, una nascita): per SERVIZIO_VISTO_MS il clic
// su una sessione di quella macchina salta prepara (servizioAcceso di sessioni.js). In shared, così vale per
// tutte le copie del mod della finestra e resta dopo una ricarica.
export function servizioVisto(host, ora = Date.now()) {
  const v = shared("arturo.volta.servizio") ?? {};
  setShared("arturo.volta.servizio", { ...v, [host ?? "qui"]: ora });
}

// La scheda nuova che aggancia una sessione: nello spazio del progetto (lo stesso della barra) o nello
// spazio libero ("Senza progetto") per le sessioni senza progetto. Mai una scheda ritrovata per nome: quella la cerca
// apriSessione, per etichetta e per argv.
// Una sessione di un'altra macchina (#5802, 16/11/2026) apre la scheda in uno spazio di quella macchina, con
// claude attach in locale (argvRemoto): resta aperta anche a questa macchina spenta, e il telefono la vede.
// Resta qui con ssh se quella macchina non è fra le macchine di Volta o non risponde, se è Windows, o se
// non si sa ancora il nome di questa. Il terminale lo cerca chi chiama (apriSessione): run() non dice quale ha creato.
// `qui` (#6686): la scheda resta nello spazio del progetto di questa macchina, con ssh, anche per una sessione
// di un'altra macchina che risponde: lo chiede il clic sul gruppo del progetto (apriTutte).
export function aggancia(s, argv, davanti = true, qui = false) {
  const nome = titolo(s).slice(0, 40);
  // davanti false: la scheda nasce dietro e la vista resta dov'è (focus false di Herdr, 23/11/2026)
  const dietro = davanti ? {} : { focus: false };
  // lo spazio prende la chiave del progetto, mai il nome alternativo: uno spazio "volta" sarebbe preso per
  // quello libero e rinominato "Senza progetto" (#5487)
  const nomeSpazio = s.progetto ? canonico(s.progetto) : SPAZIO_LIBERO;
  const remoto = !qui && !s.questa && altreMacchine().some((m) => m.host === s.host && !m.giu) ? argvRemoto(argv, ioQui()) : null;
  if (remoto) {
    const sp = s.progetto ? spazio(nomeSpazio, s.host) : spaces().find((x) => x.machine === s.host && libero(x.name));
    // la cartella di un'altra macchina non si guarda da qui: la scheda parte dalla casa di là
    if (sp) {
      if (davanti) run("space.select", { id: sp.id });
      run("tab.new", { name: nome, space: sp.id, argv: remoto, ...dietro });
    } else run("space.new", { name: nomeSpazio, machine: s.host, tab: nome, argv: remoto, ...dietro });
    return;
  }
  const sp = s.progetto ? spazio(nomeSpazio) : spaces().find((x) => !x.machine && libero(x.name));
  // una cartella che non c'è più (un worktree tolto) non apre la scheda: la sonda dà la più vicina che c'è (#5669)
  const cartella = s.questa && s.cartella ? (s.cartellaViva || s.cartella) : home();
  // claude attach in locale parte con lo stato già noto (argvConStato, #5587); via ssh resta com'era
  const lancia = argvConStato(argvScheda(argv));
  if (sp) {
    if (davanti) run("space.select", { id: sp.id });
    run("tab.new", { name: nome, space: sp.id, folder: cartella, argv: lancia, ...dietro });
  } else run("space.new", { name: nomeSpazio, folder: cartella, machine: "", tab: nome, argv: lancia, ...dietro });
}

// L'aggancio da rilanciare nella scheda `indirizzo`: una scheda nel core della macchina della sessione
// aggancia in locale (attachLocale), una di qui con l'argv della sonda.
const argvPer = (indirizzo, argv) => (macchinaIndirizzo(indirizzo) ? attachLocale(argv) ?? argv : argv);

// Quanto si aspetta prima di guardare se claude attach è rimasto in piedi nella scheda (veglia).
const VEGLIA = 6000;

// La ricerca della scheda appena chiesta a Herdr (step 5, 17/11/2026): ogni CERCA_OGNI ms, fino a CERCA_ENTRO.
// Con 400 ms il clic aspettava in media 200 ms di troppo; il tetto resta quello di prima (20 giri da 400).
const CERCA_OGNI = 120, CERCA_ENTRO = 8000;

// Quanto la veglia guarda la scheda per dire quando Claude è davanti (l'evento apri): ogni VISIBILE_OGNI ms.
const VISIBILE_OGNI = 250;

// Apre una sessione in una scheda con Claude dentro (#5290). La usano il clic di Volta, la sessione
// spostata da un Terminale e quella appena nata (`pronta`: il servizio è già acceso, niente prepara).
// - La scheda c'è e Claude gira: la porta davanti e basta.
// - La scheda c'è ma è rimasta la shell nuda: accende il servizio e rilancia claude attach lì dentro.
// - La scheda non c'è: accende il servizio e la crea.
// Una sessione in errore riparte prima con claude respawn. Torna { errore } se non si può aprire,
// altrimenti { come: "davanti" | "rilanciata" | "nuova", veglia }: `veglia` è la promessa che guarda,
// dopo qualche secondo, se Claude è rimasto nella scheda. Se è uscito subito riavvia la sessione, una
// volta sola, e rilancia l'aggancio; se esce ancora torna { errore }.
// La scheda in primo piano adesso (il suo terminale), o null.
export const davantiOra = () => focused()?.terminal ?? null;

// Scrive sul terminale, nel core della sua macchina, che la persona lo guarda adesso (GUARDATA di aggancio.js):
// la finestra di ogni altra macchina non lo stacca. Torna false se il core non risponde.
export async function segnaGuardata(indirizzo, adesso = Date.now()) {
  try { return (await hc(["label", indirizzo, `${GUARDATA}=${adesso}`])).code === 0; } catch { return false; }
}

// Volta porta davanti una scheda solo per un tuo gesto, e solo se nel frattempo non hai cambiato scheda
// (23/11/2026, richiesta: "Volta cambia terminale visualizzato senza che glielo chieda"): un aggancio che
// aspetta il servizio, una nascita o uno Sposta la portavano davanti anche secondi o minuti dopo, e un
// giro automatico (allineaSpazi) sempre. `opz.dietro`: un giro automatico, mai davanti. `opz.fuoco`: la
// scheda che era davanti al momento del gesto, se il gesto è partito prima di apriSessione. `opz.qui`: la
// scheda nuova nello spazio di questa macchina anche per una sessione di un'altra (aggancia, apriTutte).
// Due aperture della stessa sessione insieme (il clic in Volta e il clic sul gruppo, o due copie del mod)
// facevano due schede: tutte e due non trovavano la scheda e ne chiedevano una (revisione, 9/12/2026). La
// seconda aspetta che la prima finisca, poi trova la scheda e la porta davanti. Il segno sta in shared,
// visibile a ogni copia del mod; un segno più vecchio di APRO_TETTO è di un'apertura caduta e non conta.
// Il tetto copre l'apertura più lunga: prepara col riavvio più la ricerca della scheda (12/12/2026). Con
// 30 s la seconda smetteva di aspettare mentre la prima era ancora in prepara, e le schede erano due.
const APRO_TETTO = tettoDi("apri_riavvia") + CERCA_ENTRO + 5000;
// Chi apre rinnova il segno ogni APRO_RINNOVO finché lavora: un segno fermo da APRO_ORFANO è di un'apertura
// interrotta da una ricarica, e il clic dopo non aspetta più tutto APRO_TETTO, 3 minuti e mezzo (#7506).
const APRO_RINNOVO = 5000, APRO_ORFANO = 30000;
export async function apriSessione(s, argv, pronta = false, opz = {}) {
  // la scheda davanti si legge al gesto, prima dell'attesa
  opz = { ...opz, fuoco: opz.fuoco !== undefined ? opz.fuoco : davantiOra() };
  const k = chiaveSessione(s);
  const inCorso = () => Date.now() - (shared("arturo.volta.aprendo")?.[k] ?? 0) < APRO_ORFANO;
  for (let i = 0; i <= APRO_TETTO / CERCA_OGNI && inCorso(); i++) await pausa(CERCA_OGNI);
  let mio = 0, finita = false;
  const segna = () => { mio = Date.now(); setShared("arturo.volta.aprendo", { ...(shared("arturo.volta.aprendo") ?? {}), [k]: mio }); };
  segna();
  // a giri contati, come le altre attese; si ferma se il segno è passato a un'altra apertura
  (async () => {
    for (let i = 0; i < APRO_TETTO / APRO_RINNOVO; i++) {
      await pausa(APRO_RINNOVO);
      if (finita || shared("arturo.volta.aprendo")?.[k] !== mio) return;
      segna();
    }
  })().catch(() => {});
  try {
    return await apriSessioneSola(s, argv, pronta, opz);
  } finally {
    finita = true;
    const v = { ...(shared("arturo.volta.aprendo") ?? {}) };
    if (v[k] === mio) delete v[k];
    setShared("arturo.volta.aprendo", v);
  }
}

async function apriSessioneSola(s, argv, pronta, opz) {
  const fuoco = opz.fuoco !== undefined ? opz.fuoco : davantiOra();
  const davanti = () => !opz.dietro && davantiOra() === fuoco;
  const schede = schedeDi(s);
  let scheda = null, rilancia = false;
  for (const x of schede) if (!(await nuda(x.address))) { scheda = x; break; }
  if (scheda) {
    await etichetta(scheda, s);
    if (davanti()) mostra(scheda.address);
    return { come: "davanti", indirizzo: scheda.address };
  }
  if (schede.length) { scheda = schede[0]; rilancia = true; }
  let riavviata = false;
  const elenco = await elencoVolta();
  // in errore su una macchina che non fa partire sessioni: niente respawn, cadrebbe ancora (13/11/2026)
  const rc = s.stato === "errore" ? riparteAlClic(s, elenco) : { riparte: false };
  if (rc.errore) return { errore: rc.errore };
  // il servizio già acceso su quella macchina (servizioAcceso di sessioni.js): niente prepara, che su un'altra
  // macchina costava un giro di hc exec prima della scheda (step 5). Una sessione in errore riparte sempre da lì.
  const servizio = pronta ? "pronta" : s.stato !== "errore" && servizioAcceso(elenco, s.host, shared("arturo.volta.servizio") ?? {}) ? "acceso" : "chiesto";
  if (servizio === "chiesto") {
    const a = await prepara(s, s.stato === "errore");
    if (a.errore) return { errore: `Non la apro: ${a.errore}.` };
    // conta il riavvio chiesto, non la risposta: la veglia non deve mai riavviare due volte
    riavviata = s.stato === "errore";
  }
  if (rilancia) {
    if (davanti()) mostra(scheda.address);
    const r = await rilanciaAggancio(scheda.address, argvPer(scheda.address, argv));
    if (r.code !== 0) return { errore: "Non riesco a rilanciare Claude nella sua scheda: chiudi la scheda e riprova." };
    await etichetta(scheda, s);
  } else {
    aggancia(s, argv, davanti(), Boolean(opz.qui));
    // run() non dice quale terminale ha creato: lo si cerca per argv appena Herdr lo elenca. Una scheda
    // nel core di un'altra macchina compare quando quella macchina risponde: l'attesa è più lunga.
    // a giri contati, non a orologio: una pausa che torna subito (l'orologio caduto, il banco) non gira a vuoto
    for (let i = 0; i <= CERCA_ENTRO / CERCA_OGNI && !scheda; i++) {
      scheda = schedeDi(s)[0] ?? null;
      if (!scheda) await pausa(CERCA_OGNI);
    }
    // run() non dice gli errori di Herdr: senza scheda dopo l'attesa il clic lo dice, non finisce in silenzio (#5669)
    if (!scheda) return { errore: "Herdr non ha aperto la scheda: riprova fra poco." };
    await etichetta(scheda, s);
  }
  const a = argvPer(scheda.address, argv);
  return { come: rilancia ? "rilanciata" : "nuova", servizio, riavviata, indirizzo: scheda.address, veglia: veglia(s, a, scheda.address, riavviata) };
}

// Aspetta `ms` guardando la scheda ogni VISIBILE_OGNI ms finché Claude non compare davanti (claudeDavanti di
// sessioni.js): torna l'istante in cui l'ha visto, o null. Legge terminals() di Herdr, in memoria: niente
// processi. Il giudizio su una scheda nuda resta a veglia, dopo tutta l'attesa: all'avvio la shell cambia
// argv (sh -c, poi zsh -lic) e una lettura presto la darebbe nuda con claude attach in arrivo.
async function aspettaClaude(indirizzo, ms) {
  // a giri contati, come la ricerca della scheda: con una pausa che torna subito il ciclo finisce lo stesso
  const giri = Math.ceil(ms / VISIBILE_OGNI);
  let giuPrima = false;
  for (let i = 0; i < giri; i++) {
    // La scheda morta senza Claude per due sguardi di fila (claude attach non è partito): la veglia lo dice
    // subito. Prima aspettava tutta l'attesa, e l'errore arrivava dopo 6,5 s (registro dell'8-9/12/2026).
    const giu = morta(indirizzo);
    if (giu && giuPrima) return null;
    giuPrima = giu;
    let t = null;
    try { t = terminals().find((x) => x.address === indirizzo) ?? null; } catch { t = null; }
    if (claudeDavanti(t)) {
      const visto = Date.now();
      // Claude c'è: da qui una chiusura della scheda è un gesto della persona (#6467)
      segnaAggancio(indirizzo, null);
      // il resto dell'attesa in una pausa sola: la veglia guarda dopo `ms`, come prima
      if (giri - i > 0) await pausa((giri - i) * VISIBILE_OGNI);
      return visto;
    }
    await pausa(VISIBILE_OGNI);
  }
  return null;
}

// Il rilancio dell'aggancio nella shell rimasta in una scheda (#5637): prima pulisce la riga (un mouse
// rimasto acceso ci scrive "35;16;1M"), poi scrive l'aggancio col segno e il reset dei modi
// (rigaRilancio di aggancio.js). Il codice d'uscita è quello di hc send.
// In locale l'aggancio rilanciato parte con lo stato già noto, come quello di una scheda nuova (argvConStato, #5587).
async function rilanciaAggancio(indirizzo, argv) {
  const a = argvConStato(argvScheda(argv));
  const powershell = percorsoWindows(a[0]);
  await hc(["keys", indirizzo, ...tastiPulizia(powershell)]);
  return hc(["send", indirizzo, rigaRilancio(comando(a), powershell)]);
}

// Perché Claude è uscito dalla scheda: lo dice lo schermo della scheda (motivoUscita di aggancio.js),
// letto con l'argv dell'aggancio che la scheda ha lanciato.
async function perche(s, indirizzo, argv) {
  try {
    const r = await hc(["read", indirizzo]);
    return r.code === 0 ? motivoUscita(r.stdout, s, argv) : null;
  } catch {
    return null;
  }
}

// Se Claude è uscito, la riga dice il motivo letto nella scheda. Una causa che sta nella macchina o
// nella connessione (`fermo`) non si riprova: il riavvio non la toglie, e terrebbe la riga occupata.
// La veglia non riavvia la sessione (#5636): da un elenco vecchio riavviava anche una sessione che
// lavorava. Rilancia solo l'aggancio, una volta, col servizio acceso; Riavvia resta un gesto del menu.
// Durante la veglia la scheda porta il segno dell'aggancio (segnaAggancio): se muore prima che Claude
// compaia, oppure Claude non resta, l'indirizzo diventa "aggancio fallito" e la sua sparizione non manda
// la sessione in congedo (#6467). Il registro lo scrive.
async function veglia(s, argv, indirizzo, riavviata) {
  segnaAggancio(indirizzo, "veglia");
  let v;
  // un'eccezione a metà (hc, prepara) lasciava il segno "veglia" fino al suo tetto di 6 ore (#7023 S5)
  try {
    v = await guardaAggancio(s, argv, indirizzo, riavviata);
  } catch (e) {
    v = { errore: `La sessione non si riapre: ${String(e?.message ?? e).slice(0, 160)}.` };
  }
  if (v.errore) {
    segnaAggancio(indirizzo, "fallito");
    registra("aggancio fallito", { macchina: s.host, sid: s.id, terminale: indirizzo, errore: v.errore });
  } else segnaAggancio(indirizzo, null);
  return v;
}

async function guardaAggancio(s, argv, indirizzo, riavviata) {
  // `visto`: quando Claude è comparso nella scheda, per l'evento apri (step 5)
  const visto = await aspettaClaude(indirizzo, VEGLIA);
  // la scheda è morta senza mostrare Claude: claude attach non è mai partito (cartella negata, EPERM)
  if (!visto && morta(indirizzo)) return { errore: "La scheda si è chiusa prima che la sessione comparisse: la sessione è ancora viva, aprila dall'elenco." };
  if (!(await nuda(indirizzo))) return visto ? { visto } : {};
  const fallita = (m) => ({ errore: m?.testo ?? "La sessione non resta aperta: riprova, oppure eliminala da Altro." });
  const m = await perche(s, indirizzo, argv);
  if (riavviata || m?.fermo) return fallita(m);
  const a = await prepara(s);
  if (a.errore) return { errore: `La sessione non si riapre: ${a.errore}.` };
  const r = await rilanciaAggancio(indirizzo, argv);
  if (r.code !== 0) return fallita(m);
  await pausa(VEGLIA);
  return (await nuda(indirizzo)) ? fallita((await perche(s, indirizzo, argv)) ?? m) : { rilanciata: true };
}

// Una sessione nuova in background (volta_sonda.py nasci), su questa macchina o su un'altra, agganciata
// qui in una scheda: continua a girare anche chiusa la scheda, e Volta la apre da ogni macchina. Anche
// qui nasce in background (#5072): lo stato in barra lo dà Volta (statoSpazio).
// Durante la nascita shared arturo.nascite dice dove e da quando, per la riga "Nasce su" (inNascita).
// `copia` ({ verbo: "duplica" | "fork", sessionId, cartella, titolo }) è il Duplica o il Fork di una
// sessione (#5291): stessa strada e stesse attese, coi verbi duplica e fork della sonda. Torna { ok } o
// { errore }; l'errore di una copia lo mostra la riga di Volta, ogni errore di una nascita un avviso
// (chi chiama non guarda l'esito: il clic nella barra, Lavoraci, i comandi).
// Riprendi su… (14/11/2026): una sessione nuova su `macchina` col prompt dell'handoff (promptRipresa di
// sessioni.js), nella cartella del progetto se c'è. Torna { ok, id } o { errore }, come nasciSu.
export const riprendiSu = (macchina, prompt, progetto, nome) => nasciSu(macchina, prompt, progetto, nome);

// Le sessioni appena nate, { chiave: { s, da } }: l'elenco della sonda le porta solo al giro dopo. Fino ad allora il
// clic sull'avviso "Compito partito" (#7301) e Lavoraci (#7817) le trovano qui, al più per NATA_MS: dopo, una sessione
// che l'elenco non ha è finita. L'avviso resta PARTITO_MS invece dei 5 s di Herdr.
const PARTITO_MS = 10000, NATA_MS = 5 * 60000;
const nate = new Map();
function alClic(s) {
  return { timeout: PARTITO_MS, action: { name: `arturo.volta-${chiaveSessione(s)}` } };
}
const nonElencate = (elenco) => [...nate.values()].filter((n) => Date.now() - n.da < NATA_MS
  && !(elenco ?? []).some((x) => chiaveSessione(x) === chiaveSessione(n.s))).map((n) => n.s);
export const nataDietro = (k, elenco) => nonElencate(elenco).some((s) => chiaveSessione(s) === k);
export async function apriNata(k) {
  const n = nate.get(k);
  const v = await apriSessione(n.s, n.s.attach, true);
  if (v.errore) notify({ title: "La sessione è nata, ma non si apre", body: v.errore, level: "error" });
  v.veglia?.then((x) => { if (x?.errore) notify({ title: "La sessione nuova non resta aperta", body: x.errore, level: "warning" }); }).catch(() => {});
}

// `dietro` (⌘N con Invio, #6186): la sessione nasce e lavora in background senza una scheda, e la finestra
// resta dov'è; un avviso dice dove è nata e col clic la apre, e la riga compare nell'elenco e nell'Orchestratore.
// `pulita` (la scheda nuova di ⌘T): la sessione nasce nel progetto ma senza prompt, nemmeno /inizio.
// `x`: la richiesta di ⌘N, da riaprire se la sessione non nasce.
export async function nasciSu(macchina, prompt, progetto, nomeScheda = null, copia = null, dietro = false, pulita = false, x = null) {
  const dico = (titolo, errore, level = "error") => {
    if (!copia) notify({ title: titolo, body: errore, level, ...(x ? daRiscrivere(x, errore) : {}) });
    return { errore };
  };
  if (inNascita(macchina)) return dico(`Sta già nascendo un'altra sessione su ${nomeMacchina(macchina)}`, "riprova fra poco, o scegli un'altra macchina in Nasce su", "warning");
  // la scheda davanti al gesto: la sessione nata viene davanti solo se nel frattempo resti lì (apriSessione)
  const fuoco = davantiOra();
  // Una sessione che nasce vuota in un progetto (Duplica) parte da /inizio di quel progetto, come Apri un
  // progetto (#5465). La Fork no: porta già la sua conversazione. La scheda nuova nemmeno: nasce pulita.
  if (progetto && !prompt && !pulita && copia?.verbo !== "fork") prompt = `/inizio ${progetto}`;
  const da = Date.now();
  segnaNascita(macchina, da);
  if (progetto) inArrivo.set(canonico(progetto), da);
  try {
    const c = await config();
    // senza la CLI di Arturo (F5 punto 2, #6827) /inizio e /fine non ci sono: resta il compito
    if (c?.capacita?.arturo === false) prompt = senzaArturo(prompt);
    const args = [c.volta, ...entroDi("nasci"), copia ? copia.verbo : "nasci", macchina, ...(copia?.verbo === "fork" ? [copia.sessionId] : []),
      ...(progetto ? ["--progetto", progetto] : []), ...(copia?.cartella ? ["--cartella", copia.cartella] : []),
      ...(copia?.titolo ? ["--titolo", copia.titolo] : []), ...(prompt ? ["--", prompt] : [])];
    let nata = {};
    const t0 = Date.now();
    try {
      // TETTI.comandi.nasci (sessioni.js): le attese di volta_sonda.py (macchine, servizio, nascita) più un
      // margine, così Volta non dice "non risponde" mentre la sessione sta ancora nascendo (#5214)
      nata = esito(await exec(c.python, args, { timeout: tettoDi("nasci") }));
    } catch (e) {
      registra("nascita", { macchina, ms: Date.now() - t0, esito: "eccezione", errore: String(e?.message ?? e) });
      nata = { errore: `${nomeMacchina(macchina)} non ha risposto in ${Math.round(tettoDi("nasci") / 60000)} minuti: se la sessione è nata, la trovi fra le sessioni` };
    }
    registra("nascita", { macchina, sid: nata.id, ms: Date.now() - t0, esito: nata.errore ? "errore" : "ok", errore: nata.errore });
    if (nata.attach?.length) {
      // la nascita accende il servizio di Claude su quella macchina: il clic dopo salta prepara (step 5)
      servizioVisto(macchina);
      x = null;  // la richiesta è già nella sessione: niente da riscrivere
      const s = { id: nata.id, sessionId: nata.sessionId, nome: nomeScheda ?? progetto ?? (prompt ? pulito(prompt) : senzaTitolo(macchina)),
        progetto, questa: macchina === "qui", host: macchina, attach: nata.attach };
      nate.set(chiaveSessione(s), { s, da: Date.now() });
      if (dietro) {
        // "zitta": chi l'ha chiesta (la riparazione di un'unione) lo dice già con un avviso suo
        if (dietro !== "zitta") notify({ title: "Richiesta partita", body: `${avvisoCompito(progetto ? nomeProgettoDi(progetto) : null, nomeMacchina(macchina))} Clicca per aprirla.`, level: "info",
          ...alClic(s) });
        return { ok: true, id: nata.id };
      }
      // La scheda parte dalla home anche qui: claude attach non ha bisogno della cartella della sessione.
      const v = await apriSessione(s, nata.attach, true, { fuoco });
      // la veglia non tiene occupata la nascita: se Claude non resta nella scheda arriva un avviso
      v.veglia?.then((x) => { if (x?.errore) notify({ title: "La sessione nuova non resta aperta", body: x.errore, level: "warning" }); })
        .catch((e) => registra("aggancio fallito", { macchina, sid: nata.id, errore: String(e?.message ?? e) }));
      return v.errore ? { ...dico("La sessione è nata, ma non si apre", v.errore), id: nata.id } : { ok: true, id: nata.id };
    }
    return dico(`La sessione non nasce su ${nomeMacchina(macchina)}`, nata.errore ?? "nessuna risposta");
  } catch (e) {
    return dico(`La sessione non nasce su ${nomeMacchina(macchina)}`, String(e?.message ?? e).slice(0, 160));
  } finally {
    // solo la propria: se questa è scaduta e ne è partita un'altra, quella resta segnata
    segnaNascita(macchina, da, false);
    if (progetto && inArrivo.get(canonico(progetto)) === da) inArrivo.delete(canonico(progetto));
  }
}

// Quanto dura al massimo una nascita: l'attesa della sonda (TETTI.comandi.nasci) più un minuto per
// l'aggancio della scheda.
export const NASCITA_MAX = tettoDi("nasci") + 60000;

// Le nascite in corso, una per macchina (#5586, 27/11/2026). shared arturo.nascite è { <macchina>: da },
// con "qui" per questa macchina e l'host di Herdr per le altre (gli stessi nomi di "Nasce su"). Una nascita
// blocca solo la sua macchina: mentre un'altra macchina è lenta, Nuova richiesta qui parte subito. Due
// nascite sulla stessa macchina restano una alla volta, come prima. Oltre NASCITA_MAX un segno non vale
// più, perché chi l'ha scritto può essere morto prima di toglierlo (una finestra chiusa a metà, Volta
// chiusa durante la nascita) e su quella macchina non nascerebbe più niente. Il segno della versione di
// prima (arturo.nascita, uno per tutta Volta) non si legge più.
function nasciteVive(ora = Date.now()) {
  const n = shared("arturo.nascite");
  // una stringa o un elenco danno chiavi senza un'ora che sia un numero: il filtro li scarta
  if (!n) return {};
  return Object.fromEntries(Object.entries(n).filter(([, da]) => Number.isFinite(da) && ora - da < NASCITA_MAX));
}

// Scrive (`acceso`) o toglie il segno della nascita su `macchina` partita alle `da`, e intanto toglie i
// segni scaduti. Toglie solo il proprio: se è scaduto e lì ne è partita un'altra, quella resta segnata.
// Fra lettura e scrittura non c'è await: un'altra nascita non si infila in mezzo.
function segnaNascita(macchina, da, acceso = true) {
  const n = nasciteVive();
  if (acceso) n[macchina] = da;
  else if (n[macchina] === da) delete n[macchina];
  setShared("arturo.nascite", Object.keys(n).length ? n : null);
}

// Con `macchina`: vero se lì sta nascendo una sessione. Senza: la macchina della nascita partita per
// prima, o null (la riga "Nasce su").
export function inNascita(macchina, ora = Date.now()) {
  const n = nasciteVive(ora);
  if (macchina !== undefined) return Object.hasOwn(n, macchina);
  return Object.keys(n).sort((a, b) => n[a] - n[b])[0] ?? null;
}

// Duplica e Fork del menu di una sessione (#5291), sulla macchina della sessione e non su "Nasce su":
// la copia sta accanto all'originale, nella sua cartella e nel suo progetto. Duplica nasce vuota; Fork
// porta la conversazione (serve il sessionId di adesso, non l'id del lavoro) e si chiama "<titolo> (copia)".
export function copiaSessione(s, verbo) {
  const fork = verbo === "fork";
  return nasciSu(s.host ?? "qui", "", s.progetto ? String(s.progetto) : null, fork ? titoloFork(s).slice(0, 40) : senzaTitolo(s.host ?? "qui"),
    { verbo: fork ? "fork" : "duplica", sessionId: s.sessionId, cartella: s.cartella || null, titolo: fork ? titoloFork(s) : null });
}

// La sessione nello spazio del progetto nuovo. Una scheda che la aggancia si chiude e si riapre là:
// chiudere un aggancio non ferma la sessione. Un'interattiva che gira dentro una scheda di Herdr non si
// sposta, perché chiudere quella scheda la fermerebbe: resta dov'è, e lo dice chi chiama.
// Torna { spostata } | { resta } | {} (nessuna scheda aperta) | { errore }.
// `dietro`: lo spostamento del giro automatico (allineaSpazi), che non cambia la scheda che guardi.
export async function spostaScheda(s, progetto, dietro = false) {
  if (s.tipo !== "background" || !Array.isArray(s.attach)) return s.terminale ? { resta: true } : {};
  if (!chiudiSchede(s)) return {};
  await pausa(600);
  const r = await apriSessione({ ...s, progetto }, s.attach, false, { dietro });
  // nessuno guarda la scheda nuova: se Claude non compare lo dice un avviso (#6467)
  r.veglia?.then((v) => { if (v?.errore) notify({ title: "La scheda spostata non si è aperta", body: v.errore, level: "warning" }); }).catch(() => {});
  // il giro automatico ha chiuso la scheda e non la riapre: lo dice un avviso, non solo il registro (12/12/2026).
  // Cambia progetto lo dice già nel suo avviso.
  if (dietro && r.errore) notify({ title: "La scheda spostata non si è riaperta", body: `${r.errore} La sessione è ancora viva: aprila dall'elenco.`, level: "warning" });
  return r.errore ? { errore: r.errore } : { spostata: true };
}

// Come bin/sessione.py: niente caratteri che rompono il prompt.
const pulito = (t) => (t ?? "").replace(/[`$"\\\n\r]/g, " ").replace(/\s+/g, " ").trim().slice(0, 160);
