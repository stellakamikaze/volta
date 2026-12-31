// Volta nella barra: tutte le sessioni di Claude di tutte le macchine, per macchina o per
// progetto. L'elenco lo scrive volta_sonda.py (accanto a questo file) in ~/.cache/volta/sessioni.json ogni 30 s
// (una finestra di prova nella sua cartella di Herdr: cacheVolta() di config.js, #5449),
// con le macchine aggiunte a Herdr (#5172); un
// clic aggancia la sessione in una scheda (claude attach, via ssh se è su un'altra macchina), o la
// sposta prima in background se è aperta in un Terminale ed è ferma.
// Spostare in background una sessione aperta in un Terminale (porta-volta) resta a teletrasporto.py, se c'è.
// "Altro" su una sessione in background: anteprima (ultima risposta e ultima azione), ferma, riavvia, elimina (#5172 passo 4).
// Una sessione che passa a "ti aspetta", di qualunque macchina, dà un avviso; lo stato di ogni sessione
// va in shared arturo.volta.stati per le schede che agganciano una sessione in background.
// Il tasto destro su una riga apre il menu della sessione (menusessione.js): Apri, Chiudi, Duplica, Fork
// e i gesti di "Altro" (#5291). Il menu è un'altra copia del mod: manda il gesto qui come comando.
// Rinomina e Cambia progetto, dal menu o col doppio clic sul titolo, aprono il dialogo di cambio.js
// (#5292): il nome e il progetto nuovi vanno nei file della sessione con fonte "persona", sulla scheda
// e, appena la sessione è ferma, in Claude Code con /rename.
// Dopo ogni giro dell'elenco volta_note.py (accanto a questo file) porta le note della finestra (⌘⇧N)
// fra le macchine di Herdr, con l'esito in ~/.cache/volta-note/stato.json (sincronizzaNote, cacheVolta("volta-note")).
// Al più ogni minuto volta_davanti.py scrive su ogni macchina quale ha davanti la persona (l'ultima toccata, #5881),
// in ~/.cache/volta-davanti/davanti.json: le sessioni lo leggono prima di aprire una pagina (giraDavanti).

import { exec, hc, readTextFile, writeTextFile, appHome, home, shared, setShared, watchFolder, notify, focused, terminals, spaces, window, setAgentOrder } from "herdr";
import { gruppi, titolo, clic, fraseStato, nuoveInAttesa, statiCorti, daPortare, daIniziare, nomeProgetto, progettoDi, chiusa, chiave, vociRipartenza, checklistMandata, entrate, fase } from "./sessioni.js";
import { ordineGiro, statoGiro, passoGiro, GIRO_MS, sessioneDi, sessioneDavanti, GUARDATA_OGNI_MS } from "./aggancio.js";
import { segnaGuardata } from "./aperture.js";
import { config, casaClaude, esito, cacheVolta } from "./config.js";
import { mostra, altrove, stacca, conFoto, scordaFoto, schedeDi, nuda, chiudibili, chiudiVuota, nomeFile } from "./terminali.js";
import { azioneSessione, spazio, libero, nomeMacchina, leggiNomiSchede, salvaNomiSchede, cartellaHandoff, creaCartella, leggiGiu, scriviGiu } from "./dati.js";
import { registra, svuotaRegistro } from "./registro.js";
import { giuDa, dimenticata, testoHandoff, promptRipresa } from "./sessioni.js";
import { luogoDiverso } from "./luogo.js";
import { bersaglio, passo } from "./microfono.js";
import { run, panes, agents } from "herdr";
import { normalizza, VERSIONE_SESSIONI, uscenti, nascitePerAvviso, tocca, idsDaRileggere, avvisoCore, conAgenti, firmaAgenti, conStatiHook, statiHookVivi } from "./sessioni.js";
import { congediOrfani } from "./congedo-logica.js";
import { daRiagganciare, forseNuda, primeNude, uscitaIntatta, passoDavanti, shellPowerShell, daChiudereVuote, schedeSpente, SCHEDA, daAllineare, daRinominare } from "./aggancio.js";
import { LETTURA_UF_MS, gruppiOrchestra } from "./coda-logica.js";
import { apriSessione, spostaScheda, riprendiSu, riparteFila } from "./aperture.js";
import { portaNome, portaInizio, leggiScartate } from "./risposte.js";
import { scopriScheda } from "./casa.js";
import { conArturo, SPOSTA_MAX_MS } from "./sessioni.js";
import { tettoDi, entroDi, appesa, liberaAppese, lascia, dormito, dormitiDa, lavoriInCorso, occupatoDa } from "./tetti.js";
import { congedo, OGNI_ANNULLO, DATI_VECCHI_MS } from "./congedo.js";
import { codasposta, OGNI } from "./codasposta.js";
import { giudice } from "./giudice.js";
import { vista } from "./vista.js";
import { repartiui } from "./repartiui.js";
import { inFila } from "./reparti.js";
import { giroUso } from "./uso.js";

// Ogni quanto si guarda lo stato degli agenti di Herdr (agents(), una lettura in memoria, senza processi).
const OGNI_AGENTI = 2000;
// Una lettura dell'elenco dura meno di un secondo: oltre LETTURA_MS è stata interrotta (#7132).
const LETTURA_MS = 10000;
// il raggruppamento degli stati scritti dall'hook herdr-stato prima del giro (#7078)
const STATO_MS = 1000;
// Lo stesso testo di sessioni.json si rielabora comunque dopo questo tempo (#7077): salvaHandoff dipende dall'ora.
const RILEGGI_MS = 60000;
// Ogni 30 s si guarda se il registro ha righe da scrivere (daScrivere di registro.js). Le note
// ogni 2 minuti (step 6, #5583): volta_note.py va su tutte le macchine insieme, e una nota nuova non ha fretta.
const NOTE_MS = 120000, REGISTRO_MS = 30000;
// L'ora di adesso come la scrive la sonda in `letto` (ora locale, "AAAA-MM-GGTHH:MM:SS").
const oraQui = (d = new Date()) => {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
};
// Ogni quanto il mod chiede a volta_mod.py se nel repository c'è un mod nuovo (anche all'apertura).
const OGNI_MOD = 3600000;
// Ogni quanto si guarda se la scheda in primo piano aggancia una sessione di un'altra macchina (microfono.js).
const OGNI_MICROFONO = 2000;
// Ogni quanto si guarda se una scheda che agganciava una sessione è stata chiusa (⌘W, la X): il congedo.
const OGNI_SCHEDE = 3000;
// Ogni quanto si guarda se la scheda in primo piano è cambiata, per la riga accesa dell'elenco.
const OGNI_FUOCO = 1000;
// fra due controlli della misura della stessa scheda (#5626): passare avanti e indietro non lancia un processo ogni volta
const RIMISURA_OGNI_MS = 10000;
// Ogni quanto si guarda se c'è una sessione da chiudere da sola (#5366): una ferma da un'ora non ha fretta.
const OGNI_AUTO = 60000;
// il battito di occupato.json (#5582): la lista dei lavori in corso si guarda ogni 2 s
const OGNI_OCCUPATO = 2000;
// il giro della macchina davanti (#5881): al più uno al minuto
const DAVANTI_MS = 60000;
// La sessione è già agganciata in un Terminale fuori dalla finestra: la frase del primo clic, e per
// quanto resta sulla riga. Finché c'è, il clic dopo stacca quel Terminale e apre la scheda qui.
const ALTROVE = "È aperta in un Terminale. Un altro clic la porta qui.";
const ALTROVE_MS = 20000;
// L'avviso di una sessione che Herdr non vede: il clic la apre, come quello sulla sua riga. Prima mandava a
// "Tutte le sessioni", un posto che nella finestra non c'è (#7506). Il livello
// è "warning", il colore di chi aspetta: "info" dava il blu di chi lavora (#6926).
const avvisaAspetta = (s) => notify({ title: `${titolo(s)} ti aspetta`, body: `Su ${s.macchina}. Clicca per aprirla.`, level: "warning",
  action: { name: `arturo.volta-${chiave(s)}` } });
// Il tetto di ogni attesa del mod (#6109, liberaAppese di tetti.js): il tetto del comando che l'attesa
// aspetta, o il più lungo se ne aspetta più d'uno. Dopo due tetti l'attesa si spegne e il registro lo dice.
// Uno Sposta aspetta l'esito fino a SPOSTA_MAX_MS. Il giro dell'elenco (inCorso) e il congedo hanno la
// loro guardia, con giroN e this.congedo.
const TETTI_ATTESE = () => ({ noteInCorso: tettoDi("note"), davantiInCorso: tettoDi("davanti"), micLavora: tettoDi("microfono"),
  leggoUf: tettoDi("capo"), autoLavora: tettoDi("azione"), riprendoDaSola: tettoDi("ripresa"), handoffLavora: tettoDi("azione"),
  staccoLavora: tettoDi("congeda"), allineaLavora: tettoDi("congeda"), orfaniLavora: tettoDi("respawn"), spostando: SPOSTA_MAX_MS,
  apro: tettoDi("nasci"), sposto: tettoDi("porta"), porto: tettoDi("cambia"), inizio: tettoDi("inizia") });
// il controllo del mod: volta_mod.py controlla (480 s) più stato (20 s). Con 300 s un clone lento più il
// controllo del mod nuovo superava il tetto, e il controllo moriva a metà (revisione, 9/12/2026)
const TETTO_MOD = tettoDi("mod") + tettoDi("mod_stato");

// Il mod si aggiorna da solo: volta_mod.py (fuori dalla cartella del mod, così un mod rotto non lo
// ferma) scarica, controlla con herdr-app check e scambia; Herdr ricarica il mod a file cambiati.
// Poi la versione installata e l'ultimo esito vanno in shared arturo.mod, per il piede della barra:
// { corta, installato, esito, giu_da, rifiutata_da, motivo }. Senza volta_mod.py o senza sorgente non fa niente.
let controlloMod = false;
export async function controllaMod(py) {
  const script = `${appHome()}/volta_mod.py`;
  // un controllo che non torna non ferma l'aggiornamento del mod per sempre (#6109)
  if ((controlloMod && !appesa(controlloMod, TETTO_MOD)) || !(await esiste(script))) return;
  if (controlloMod) registra("attesa appesa", { attesa: "controlloMod", ms: Date.now() - controlloMod });
  const mio = (controlloMod = Date.now());
  try {
    await exec(py, [script, "controlla"], { timeout: tettoDi("mod") });
  } catch { /* l'esito sta in mod-stato.json */ }
  try {
    const r = await exec(py, [script, "stato"], { timeout: tettoDi("mod_stato") });
    // l'ultima riga JSON, come dati.js (#5578): un avviso stampato dopo il JSON non perde lo stato
    const d = esito(r);
    // con un arturo.json che non si legge la sorgente è vuota, ma l'errore va detto (12/12/2026)
    if (d.sorgente || d.config_rotta) setShared("arturo.mod", { corta: d.installato?.corta ?? null, installato: d.installato?.installato ?? null,
      esito: d.esito ?? null, giu_da: d.giu_da ?? null, rifiutata_da: d.rifiutata_da ?? null, motivo: d.motivo ?? null, modo: d.modo ?? null,
      programmi: d.programmi ?? null });
    // il core che macOS non lascia aggiornare (#6466): un avviso per versione, poi resta nel menu di Impostazioni.
    // La versione avvisata sta in shared: Herdr la salva in shared.json, e resta dopo la ricarica del mod o di Volta.
    const a = avvisoCore(d.programmi, shared("arturo.mod.core_avvisato") ?? null);
    if (a) { setShared("arturo.mod.core_avvisato", a.verso); notify(a.notifica); }
  } catch { /* resta l'ultimo stato letto */ }
  if (controlloMod === mio) controlloMod = false;
}


// "Riduci movimento" del sistema (Mac: Accessibilità > Schermo), in shared arturo.movimento.ridotto per
// movimento() di comuni.js. Le transizioni lo seguono già da sole; loop e rotazioni no. Si legge all'avvio:
// chi lo cambia riapre la finestra o aspetta il mod ricaricato. Altrove resta com'è.
// Su Windows è "Mostra animazioni in Windows" (Impostazioni > Accessibilità > Effetti visivi), letto con
// SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION) dal Python di arturo.json (12/11/2026: prima su
// Windows la stella girava e il pallino pulsava anche con le animazioni spente).
export const RIDOTTO_WINDOWS = "import ctypes\nb = ctypes.c_int(1)\nctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(b), 0)\nprint(0 if b.value else 1)";
async function ridotto(py = "python") {
  try {
    const p = window()?.platform;
    const r = p === "macos" ? await exec("defaults", ["read", "com.apple.universalaccess", "reduceMotion"], { timeout: tettoDi("sistema") })
      : p === "windows" ? await exec(py, ["-c", RIDOTTO_WINDOWS], { timeout: tettoDi("riga") }) : null;
    if (!r) return;
    const v = r.code === 0 && r.stdout.trim() === "1";
    if (shared("arturo.movimento.ridotto") !== v) setShared("arturo.movimento.ridotto", v);
  } catch { /* senza defaults o senza Python resta acceso */ }
}

async function esiste(p) {
  try { return (await readTextFile(p)) ? p : null; } catch { return null; }
}

// Lo script dell'elenco: volta_sonda.py come lo dice config() di config.js, se c'è.
// Un'interattiva che gira nel core senza un pannello (hc run --bg claude, spesso avviata da un'altra sessione): il
// clic le dà una scheda con terminal.keep, nello spazio del suo progetto. Prima diceva "Sta lavorando nel suo
// Terminale", ma quel Terminale non esiste e la sessione non si apriva (#7042, 24/12/2026). Herdr vuole la scheda in
// uno spazio della stessa macchina: se lì non ce n'è nessuno la mostra sopra la scheda (terminal.peek).
// false se il core non ha quel terminale vivo.
function daiScheda(s, indirizzo) {
  if (!terminals().some((t) => t.address === indirizzo && (t.state ?? "live") === "live")) return false;
  const dove = s.questa ? null : s.host;
  const li = spaces().filter((x) => (x.machine ?? null) === dove);
  const sp = (s.progetto && spazio(s.progetto, dove)) || li.find((x) => x.active) || li[0];
  if (!sp) { run("terminal.peek", { terminal: indirizzo }); return true; }
  if (!sp.active) run("space.select", { id: sp.id });
  run("terminal.keep", { terminal: indirizzo, place: "tab" });
  return true;
}

// Quello che sposta le sessioni del Terminale: teletrasporto.py della config, se c'è.
async function script(c) {
  return { elenco: await esiste(c.volta), sposta: await esiste(`${await casaClaude()}/scripts/teletrasporto.py`) };
}

export class Volta {
  init(cx) {
    this.cartella = cacheVolta();
    this.file = `${this.cartella}/sessioni.json`;
    this.dati = null;
    this.avvisi = {};
    this.sposto = {};
    this.apro = {};        // chiave -> ora di partenza mentre il clic prepara la scheda (servizio, respawn)
    this.veglio = {};      // chiave -> true mentre si guarda se Claude resta nella scheda appena aperta
    this.aperti = {};
    this.menu = null;      // la chiave della sessione con i gesti aperti
    // Le mappe delle sessioni vanno per chiave (macchina:id, chiave() di sessioni.js, #5634): dopo Sposta su
    // lo stesso sessionId c'è su due macchine, e un /clear lo cambia.
    this.rimisurate = {};  // terminale -> ora dell'ultimo controllo della misura (#5626)
    this.anteprime = {};   // chiave -> true (risposta e azione lette dalla riga) o righe di claude logs
    this.chiedo = {};      // chiave -> verbo che aspetta la conferma
    this.faccio = {};      // chiave -> verbo in corso
    this.codaSposta = {};  // chiave -> { macchina, id, da, dopo, nonLetti }: Sposta su e Sposta tutto, una alla volta
    this.sopra = null;     // la sessione sotto il puntatore: lì compare la X
    this.sopraRep = null;  // il reparto sotto il puntatore: lì compare la matita
    this.porto = {};       // chiave -> ora di partenza mentre il nome scritto dalla persona va in Claude Code
    this.inizio = {};      // chiave -> ora di partenza mentre la sessione spostata riparte da /inizio (#5465)
    this.trascino = null;  // { s, da, mosso, sopra }: la sessione che la persona sta trascinando su un progetto; { p, titolo, … } un progetto
    this.altri = {};       // area -> true: i progetti vecchi del reparto in vista, finché la finestra resta aperta
    this.rep = null;       // i reparti dell'ultimo disegno: il rilascio finisce dove la linea si vedeva
    this.divisi = shared("arturo.reparti") ?? null; // { aree, ordine, progetti, limite } dei reparti, o null: li rilegge la barra
    this.mosse = 0;        // quante volte la persona ha cambiato i reparti: una lettura partita prima non rimette l'ordine vecchio
    this.trascinata = 0;   // quando è finito l'ultimo trascinamento: il rilascio sulla riga non è un clic
    this.spostate = {};    // chiave -> slug: spostate da questa finestra, che sola può riprenderle
    this.script = undefined;
    this.py = "python3";
    this.mic = null;       // il ponte del microfono acceso da questa finestra (passo di microfono.js)
    this.micScript = null; // volta_microfono.py, se c'è
    this.micLavora = false;
    this.schede = null;    // { indirizzo: sessione } al giro di prima: una che sparisce è una scheda chiusa
    this.congedo = {};     // chiave -> ora di partenza mentre un passo del congedo lavora
    this.lettaDa = 0;      // quando è partita l'ultima lettura buona dell'elenco; 0: nessuna da quando il mod è acceso
    this.entrano = new Map(); // chiave -> { fase, ritardo } delle righe che entrano in dissolvenza (#5410)
    this.escono = {};      // chiave -> true mentre la riga di una sessione in congedo si dissolve
    this.noteScript = null; // volta_note.py, se c'è: le note della finestra uguali su tutte le macchine
    this.noteInCorso = false;
    this.davantiScript = null; // volta_davanti.py, se c'è: la macchina davanti alla persona (#5881)
    this.davantiInCorso = false;
    this.davantiUltimo = 0;
    this.autoLavora = false;   // l'ora di partenza mentre congedaFerme lavora: un giro alla volta
    this.staccoLavora = false; // l'ora di partenza mentre staccaFerme lavora
    this.noStacco = new Set(); // indirizzi delle schede che non si sono staccate: non si riprovano fino al ricarico
    this.guardate = {}; // indirizzo -> ms dell'ultima volta in primo piano: lo stacco le lascia stare per 45 minuti
    this.segnate = {}; // indirizzo -> ms dell'ultima etichetta arturo.guardata scritta sul terminale
    this.riaggancioLavora = false; // l'ora di partenza mentre riagganciaNude lavora
    this.rilanciate = new Set(); // schede nude già rilanciate da riagganciaNude: si riprovano solo dopo che Claude è tornato
    this.davantiNuda = null; // la scheda in primo piano rimasta con la shell: { a, vista, fatta } (riagganciaDavanti)
    this.provateNude = new Map(); // indirizzo -> ora dell'ultimo nuda() di riagganciaNude (primeNude, 12/12/2026)
    this.vuoteLavora = false; // l'ora di partenza mentre chiudiVuote lavora
    this.vuote = {}; // indirizzo -> { da, perche, k }: le schede nude di una sessione finita (daChiudereVuote)
    this.usate = new Map(); // indirizzo -> ms: schede nude in cui qualcuno ha scritto, riguardate ogni OGNI_AUTO
    this.allineaLavora = false; // l'ora di partenza mentre allineaSpazi lavora
    this.allineati = new Set(); // "chiave|progetto" degli spostamenti già fatti: non si ripetono fino al ricarico
    this.visteTitoli = null; // daRinominare: titolo, sessionId e nomi dati da Volta per sessione, dal giro prima; null = da leggere da nomi-schede.json (#6339)
    // "Riduci movimento" del sistema: sul Mac subito, su Windows col Python di arturo.json (sotto)
    cx.spawn(async (cx) => {
      // Il Python che installa-herdr.sh ha trovato e scritto in arturo.json: su Windows può essere "python".
      const c = await config();
      this.py = c.python;
      ridotto(this.py);
      controllaMod(this.py);
      const sc = await script(c);
      // Un ponte rimasto da prima (mod ricaricato, Volta riaperta) si chiude: lo riaccende il primo giro.
      this.micScript = await esiste(`${appHome()}/mods/arturo/volta_microfono.py`);
      if (this.micScript) { try { await exec(this.py, [this.micScript, ...entroDi("microfono"), "spegni"], { timeout: tettoDi("microfono") }); } catch { /* niente ponte */ } }
      this.noteScript = await esiste(`${appHome()}/mods/arturo/volta_note.py`);
      this.davantiScript = await esiste(`${appHome()}/mods/arturo/volta_davanti.py`);
      this.script = sc.elenco;
      this.sposta = sc.sposta;
      if (!this.script) return cx.notify();
      await this.leggiSenzaFermarsi(cx);
      cx.notify();
      this.aggiorna(cx);
      // uno spostamento lasciato a metà dalla ricarica che ha appena caricato questo mod (#5559)
      this.riprendiVolo(cx);
      // Un'altra Volta che riscrive il file: lo si rilegge subito. Solo per sessioni.json (o la cartella
      // intera, che per l'API vuol dire "rileggi tutto"): la cartella tiene anche il clone del mod e i file
      // del microfono, riscritti ogni 2 s, e ogni lotto rileggeva e ridisegnava l'elenco (13/11/2026).
      this.guardaElenco(cx);
    });
    // Lo stato scritto dall'hook herdr-stato (#7078): un giro entro STATO_MS, non al prossimo OGNI.
    cx.spawn(async (cx) => {
      const c = `${home()}/.cache/herdr-stato`;
      try {
        for (;;) {
          const l = await watchFolder(c), con = this.conScheda();
          const ids = idsDaRileggere(l, c, con);
          // lo stato di una sessione con la scheda aperta non si legge (lì lo dà Herdr): quello tenuto da prima è
          // vecchio, e alla chiusura della scheda copriva la sonda (revisione del 5/12/2026)
          if (ids !== null && this.statiHook) for (const id of idsDaRileggere(l, c)) if (con.has(`qui:${id}`)) delete this.statiHook[id];
          if (ids === null || ids.length) this.statoCambiato(cx, c, ids);
        }
      } catch { /* senza cartella (Windows, hook mai partito) resta il timer */ }
    });
    // il timer non mette in coda: con un giro più lungo di OGNI i giri andrebbero di fila
    cx.timer.every(OGNI, (cx) => this.aggiorna(cx, false));
    // il registro su disco anche quando il giro dell'elenco resta appeso (19/11/2026): prima si scriveva solo
    // a giro finito, e nelle 9 ore del giro appeso del 18/11 non ha scritto niente
    cx.timer.every(REGISTRO_MS, () => svuotaRegistro(this.py));
    cx.timer.every(OGNI_MOD, () => controllaMod(this.py));
    // i dati d'uso di Volta (#7503): giroUso decide se è ora; senza un sì della persona non parte niente
    cx.timer.every(OGNI_AUTO, () => giroUso(this.py));
    // la fila di ⌘N rimasta ferma riparte da sola (#7309); prima il battito, così un sonno appena finito non conta
    cx.timer.every(OGNI_AUTO, () => { this.battito(); riparteFila(this.sonni).catch((e) => registra("fila ripartita", { esito: "eccezione", errore: String(e?.message ?? e) })); });
    cx.timer.every(OGNI_MICROFONO, (cx) => this.microfono(cx));
    cx.timer.every(OGNI_SCHEDE, (cx) => this.guardaSchede(cx));
    cx.timer.every(OGNI_SCHEDE, () => this.chiudiVuote());
    cx.timer.every(OGNI_AGENTI, (cx) => this.guardaAgenti(cx));
    // la scheda in primo piano cambiata (un clic in testata, ⌘⇧↓): la riga accesa la segue
    cx.timer.every(OGNI_FUOCO, (cx) => {
      const k = focused()?.terminal ?? null;
      if (k) this.guardate[k] = Date.now();
      this.segnaGuardata(k);
      if (k !== this.fuoco) { this.fuoco = k; cx.notify(); this.riaggancia(k, cx); }
      // la scheda che torna sotto gli occhi, da un'altra scheda o da un altro programma (#5626)
      const visto = window()?.active ? k : null;
      if (visto !== this.visto) { this.visto = visto; this.rimisura(visto, cx); }
      this.davanti(k);
      this.riagganciaDavanti(cx);
    });
    cx.timer.every(OGNI_ANNULLO, (cx) => this.giraAnnullo(cx));
    cx.timer.every(OGNI_OCCUPATO, () => this.segnaOccupato());
    cx.timer.every(OGNI_AUTO, (cx) => this.congedaFerme(cx));
    cx.timer.every(OGNI_AUTO, (cx) => this.staccaFerme(cx));
    cx.timer.every(OGNI_AUTO, (cx) => this.riagganciaNude(cx));
    cx.timer.every(OGNI_AUTO, (cx) => this.allineaSpazi(cx));
    cx.timer.every(OGNI_AUTO, (cx) => { this.avvisaNascite(); this.chiudiOrfani(cx); });
    // i giudizi del capo sulle carte (#5723): subito e ogni cinque minuti; il capo li rifà ogni ora
    this.leggiUf(cx);
    cx.timer.every(LETTURA_UF_MS, (cx) => this.leggiUf(cx));
    // le carte scartate dalla Coda restano fuori anche dopo un riavvio (scartate.json, 16/11/2026)
    cx.spawn(async (cx) => { this.scartate = { ...(await leggiScartate()), ...(this.scartate ?? {}) }; this.aggiornaCoda(); cx.notify(); });
    // le carte appena risposte, chiave → istante (senzaRisposte): vuote a ogni avvio, la finestra è di RISPOSTA_MS
    this.risposte = {};
  }

  // La scheda che guardi vince sulla misura (#5626): se un'altra scheda, qui o su un altro computer, aggancia la stessa
  // sessione, Claude disegna per l'ultima che gliel'ha detta, e le righe qui si spezzano. Decide volta_sonda.py rimisura.
  rimisura(indirizzo, cx) {
    if (!indirizzo || !this.script || window()?.platform === "windows" || Date.now() - (this.rimisurate[indirizzo] ?? 0) < RIMISURA_OGNI_MS) return;
    const s = sessioneDavanti(terminals().find((x) => x.address === indirizzo) ?? { address: indirizzo }, this.dati?.sessioni ?? []);
    if (!s || s.tipo !== "background" || !s.attach?.length) return;
    this.rimisurate[indirizzo] = Date.now();
    cx.spawn(async () => {
      try {
        const r = esito(await exec(this.py, [this.script, ...entroDi("rimisura"), "rimisura", s.host ?? "qui", s.id, indirizzo], { timeout: tettoDi("rimisura") }));
        if (r?.rimessa || r?.errore) registra("rimisura", { macchina: s.host, sid: s.id, terminale: indirizzo, schede: r.schede, errore: r.errore });
      } catch (e) { registra("rimisura", { sid: s.id, terminale: indirizzo, errore: String(e?.message ?? e).slice(0, 120) }); }
    });
  }

  // La scheda in primo piano che aggancia una sessione porta l'ora in cui la guardi (11/12/2026): così la
  // finestra di un'altra macchina non la stacca. Al più ogni GUARDATA_OGNI_MS per scheda; un'etichetta che
  // non arriva si riscrive al giro dopo quel tempo.
  segnaGuardata(k) {
    if (!k || !this.schede || !(k in this.schede) || Date.now() - (this.segnate[k] ?? 0) < GUARDATA_OGNI_MS) return;
    this.segnate[k] = Date.now();
    segnaGuardata(k);
  }

  // Una macchina che smette di far partire sessioni (13/11/2026): un avviso solo per episodio, in shared
  // arturo.volta.nascite ({ host: true }), così un mod ricaricato non lo ripete.
  avvisaNascite() {
    if (!this.dati) return;
    const prima = shared("arturo.volta.nascite") ?? {};
    const { avvisi, viste } = nascitePerAvviso(this.dati, prima);
    for (const testo of avvisi) if (testo) notify({ title: "Sessioni che non partono", body: testo, level: "warning" });
    if (JSON.stringify(viste) !== JSON.stringify(prima)) setShared("arturo.volta.nascite", viste);
  }

  // Le chiavi delle sessioni che hanno una scheda aperta in questa finestra.
  conScheda() {
    return new Set(Object.values(this.schede ?? {}).filter((x) => x?.id).map(chiave));
  }

  // Un lotto di stati dall'hook (#7078): dopo STATO_MS, per gli hook che scrivono a raffica (Stop e Notification
  // vicini), si leggono i file toccati e lo stato va sulla riga (conStatiHook), senza un giro della sonda: il giro
  // lancia Python e claude agents (0,46 s, 157 MB), e a ogni stato ne partivano fino a 6 in più al minuto (R4 della
  // revisione del 2/12 sera). Solo un lotto sulla cartella intera (ids null) chiede il giro, come prima.
  statoCambiato(cx, cartella, ids) {
    this.hookDaLeggere = this.hookDaLeggere ?? new Set();
    if (ids === null) this.hookTutti = true;
    else for (const id of ids) this.hookDaLeggere.add(id);
    if (this.statoAtteso) return;
    this.statoAtteso = true;
    cx.timer.after(STATO_MS, (cx) => {
      this.statoAtteso = false;
      // Un lotto sulla cartella intera (rescan o overflow del watcher) non dice quali file: si rileggono anche
      // tutti gli stati tenuti, altrimenti uno vecchio copriva la sonda finché l'hook non riscriveva quel file
      // (revisione del 5/12/2026).
      const tutti = this.hookTutti, da = [...new Set([...this.hookDaLeggere, ...(tutti ? Object.keys(this.statiHook ?? {}) : [])])];
      this.hookTutti = false;
      this.hookDaLeggere.clear();
      if (tutti) { if (this.inCorso) this.ancora = true; else this.aggiorna(cx, false); }
      if (!da.length) return;
      cx.spawn(async (cx) => {
        this.statiHook = this.statiHook ?? {};
        for (const id of da) {
          try { this.statiHook[id] = String((await readTextFile(`${cartella}/${id}`)) ?? "").trim(); }
          catch { delete this.statiHook[id]; }
        }
        const prima = this.dati;
        this.dati = conStatiHook(this.dati, this.statiHook);
        if (this.dati === prima) return;
        // come leggi, solo per queste righe: l'avviso "ti aspetta" (senza scheda, Herdr non lo dà), gli stati
        // condivisi delle schede e la Coda
        for (const s of nuoveInAttesa(prima, this.dati, () => false))
          avvisaAspetta(s);
        const st = statiCorti(this.dati);
        if (JSON.stringify(st) !== JSON.stringify(shared("arturo.volta.stati") ?? {})) { setShared("arturo.volta.stati", st); scordaFoto(); }
        this.aggiornaCoda();
        cx.notify();
      });
    });
  }

  // I congedi rimasti a metà di questa macchina (congediOrfani di congedo-logica.js): uno alla volta, stop se è
  // ancora viva, rm se è ferma. Un rm rifiutato (un worktree con modifiche) si dice una volta e la riga resta.
  async chiudiOrfani(cx) {
    if (this.orfaniLavora || !this.dati || Date.now() - this.lettaDa > DATI_VECCHI_MS) return;
    const conScheda = this.conScheda();
    this.orfaniNo = this.orfaniNo ?? new Set();
    const p = congediOrfani(this.dati, this.congedi(), Date.now(), conScheda).find((x) => !this.orfaniNo.has(chiave(x.s)));
    if (!p) return;
    const mio = (this.orfaniLavora = Date.now());
    try {
      // lo stesso controllo fresco del congedo (#5636): rm e stop si rifiutano se la sessione gira o è agganciata
      const r = await azioneSessione(p.s, p.fai, { congedo: true, seFerma: p.fai === "stop" && p.s.stato === "ferma" }).catch((e) => ({ errore: String(e?.message ?? e).slice(0, 160) }));
      if (r?.errore) {
        this.orfaniNo.add(chiave(p.s));
        notify({ title: `${titolo(p.s)}: non riesco a chiuderla`, body: r.errore, level: "warning" });
      } else if (p.fai === "rm" && p.avviso) notify({ title: `${titolo(p.s)}: chiusa`, body: p.avviso, level: "info" });
      this.aggiorna(cx);
      cx.notify();
    } finally { lascia(this, "orfaniLavora", mio); }
  }

  // Lo spazio della scheda segue il progetto della sessione (daAllineare di aggancio.js, 14/11/2026): ogni
  // minuto, una scheda in "Senza progetto" o nello spazio di un altro progetto passa a quello del progetto
  // che l'elenco le dà da due letture. Lo spostamento è quello di "Cambia progetto" (spostaScheda): chiude
  // l'aggancio senza congedo e lo riapre nello spazio giusto. Uno spostamento fatto non si ripete finché il
  // mod non si ricarica, anche se non riesce: lo dice il registro.
  async allineaSpazi(cx) {
    if (this.allineaLavora || !this.dati || !this.schede) return;
    const mio = (this.allineaLavora = Date.now());
    try {
      const sp = spaces();
      // panes() una volta sola, non per ogni scheda (12/12/2026)
      const pp = panes();
      const voci = [];
      for (const [indirizzo, c] of Object.entries(this.schede)) {
        const s = c && this.dati.sessioni.find((x) => x.id === c.id && x.host === c.host);
        const p = pp.find((x) => x.terminal === indirizzo);
        // anche lo spazio di un'altra macchina: lì stanno le schede delle sue sessioni (#5802)
        const dove = p ? sp.find((x) => (!x.machine || x.machine === s?.host) && x.tabs.some((tb) => tb.id === p.tab)) : null;
        const tb = dove ? dove.tabs.find((x) => x.id === p.tab) : null;
        // in vista: la scheda attiva dello spazio attivo (#7228)
        if (s) voci.push({ indirizzo, s, spazio: dove ? { nome: dove.name, libero: libero(dove.name) } : null, visibile: Boolean(dove?.active && tb?.active),
          scheda: tb ? { id: tb.id, nome: tb.name, named: tb.named, panes: tb.panes } : null });
      }
      const r = daAllineare(voci, { prima: this.visteProgetti, letto: this.giroBuono ?? this.dati.letto, davanti: focused()?.terminal ?? null, fatti: this.allineati });
      this.visteProgetti = r.visti;
      // il nome della scheda dopo /inizio o una rotazione (daRinominare, #5547): non quella che si riapre adesso.
      // I nomi dati stanno su disco e si rileggono al primo giro dopo la ricarica del mod (#6339).
      if (this.visteTitoli === null) this.visteTitoli = await leggiNomiSchede();
      const n = daRinominare(voci, { prima: this.visteTitoli, letto: this.giroBuono ?? this.dati.letto, salta: new Set(r.sposta.map((x) => x.indirizzo)) });
      this.visteTitoli = n.visti;
      await salvaNomiSchede(n.visti);
      for (const { indirizzo, tab, nome, s } of n.rinomina) {
        run("tab.rename", { id: tab, name: nome });
        registra("rinomina scheda", { macchina: s.host, sid: s.id, terminale: indirizzo, nome });
      }
      if (n.rinomina.length && !r.sposta.length) cx.notify();
      for (const { indirizzo, s, progetto } of r.sposta) {
        this.allineati.add(`${chiave(s)}|${progettoDi(progetto).chiave}`);
        // la riapertura segnata in faccio: la coda di Sposta non parte fra chiusura e riapertura (12/12/2026)
        const k = chiave(s), segno = this.faccio[k] ? null : (this.faccio[k] = "allinea");
        // dietro: lo spostamento del giro non cambia la scheda che guardi (23/11/2026)
        const esito = await spostaScheda(s, progetto, true).catch((e) => ({ errore: String(e?.message ?? e).slice(0, 120) }));
        if (segno && this.faccio[k] === segno) delete this.faccio[k];
        registra("allinea", { macchina: s.host, sid: s.id, terminale: indirizzo, progetto, esito: esito.errore ? "errore" : esito.spostata ? "ok" : "niente", errore: esito.errore });
      }
      if (r.sposta.length) cx.notify();
    } finally { lascia(this, "allineaLavora", mio); }
  }

  // La scheda rimasta con la sola shell quando la sua sessione è finita si chiude (#7482, daChiudereVuote di
  // aggancio.js), e con l'ultima scheda si chiude lo spazio. Anche quella in primo piano: è il caso di /exit.
  async chiudiVuote() {
    if (this.vuoteLavora || !this.dati) return;
    const mio = (this.vuoteLavora = Date.now());
    try {
      const l = terminals();
      const occupate = new Set([this.congedi(), this.escono, this.sposto, this.apro, this.veglio, this.faccio].flatMap((o) => Object.keys(o ?? {})));
      const { chiudi, viste } = daChiudereVuote(this.dati, this.vuote, Date.now(), { terminali: l, visti: new Set(panes().map((p) => p.terminal)), occupate, miei: chiudibili(l) });
      this.vuote = viste;
      for (const a of [...this.usate.keys()]) if (!(a in viste)) this.usate.delete(a);
      for (const a of chiudi) {
        if (Date.now() - (this.usate.get(a) ?? 0) < OGNI_AUTO) continue;
        const ok = await chiudiVuota(a).catch(() => false);
        if (ok || !this.usate.has(a)) registra("scheda vuota", { terminale: a, sid: viste[a].k.split(":").pop(), come: viste[a].perche, esito: ok ? "chiusa" : "tenuta" });
        if (!ok) this.usate.set(a, Date.now());
      }
    } finally { lascia(this, "vuoteLavora", mio); }
  }

  // Le schede rimaste con la shell dopo un riavvio del core (#6475, daRiagganciare di aggancio.js): ogni
  // minuto l'aggancio riparte dietro, con la strada del clic (apri) e senza cambiare la scheda che guardi.
  // Una sessione ferma da 45 minuti o ritirata non si risveglia: la scheda va fra le staccate, e riaggancia()
  // la riapre quando torna in primo piano. Una scheda rilanciata e rimasta nuda (la veglia non ce l'ha
  // fatta, e lo dice la riga) non si riprova finché Claude non ci torna.
  async riagganciaNude(cx) {
    if (this.riaggancioLavora || !this.dati || !this.schede) return;
    const mio = (this.riaggancioLavora = Date.now());
    try {
      for (const a of [...this.rilanciate]) if (!(a in this.schede) || !(await nuda(a))) this.rilanciate.delete(a);
      const occupate = new Set([this.congedi(), this.escono, this.sposto, this.apro, this.veglio, this.faccio].flatMap((o) => Object.keys(o ?? {})));
      for (const a of [...this.provateNude.keys()]) if (!(a in this.schede)) this.provateNude.delete(a);
      // tutti i candidati, e il tetto sulle schede che nuda() guarda (primeNude, 12/12/2026): su Windows
      // forseNuda dice sì anche alle schede vive, e il tetto di daRiagganciare fermava il giro sulle stesse
      const c = daRiagganciare(this.schede, this.dati.sessioni, Date.now(), { terminali: terminals(), davanti: focused()?.terminal ?? null,
        visti: new Set(panes().map((p) => p.terminal)), staccate: shared("arturo.volta.staccate") ?? {}, no: this.rilanciate, occupate, max: Infinity });
      const l = await primeNude(c, nuda, this.provateNude, Date.now());
      const staccate = {};
      for (const { indirizzo, s, come } of l) {
        registra("riaggancio nudo", { macchina: s.host, sid: s.id, terminale: indirizzo, come });
        if (come === "staccata") { staccate[indirizzo] = { id: s.id, host: s.host, da: Date.now() }; continue; }
        this.rilanciate.add(indirizzo);
        // dietro: il giro non porta davanti la scheda che rilancia (23/11/2026)
        this.apri(s, s.attach, false, cx, { dietro: true });
      }
      if (Object.keys(staccate).length) setShared("arturo.volta.staccate", { ...(shared("arturo.volta.staccate") ?? {}), ...staccate });
    } finally { lascia(this, "riaggancioLavora", mio); }
  }

  // La scheda che guardi, quando la sua sessione si riavvia da sola dopo un aggiornamento di Arturo (#7650): ogni
  // secondo, senza processi finché la scheda non è nuda. Rilancia l'aggancio solo se sullo schermo c'è l'uscita di
  // quella sessione, nella shell non c'è scritto niente, e una lettura partita dopo dice che la sessione è viva
  // (passoDavanti). Una sessione chiusa dalla persona resta chiusa.
  async riagganciaDavanti(cx) {
    const a = focused()?.terminal ?? null;
    const t = a && this.schede && a in this.schede ? terminals().find((x) => x.address === a) : null;
    if (!t || !forseNuda(t)) { this.davantiNuda = null; return; }
    if (this.davantiNuda?.a !== a) this.davantiNuda = { a, vista: 0, fatta: false };
    const n = this.davantiNuda;
    const passo = passoDavanti(n, this.lettaDa);
    if (n.lavora || passo === "fatta" || passo === "aspetta" || !this.dati) return;
    // Su Windows forseNuda dice sì anche a una scheda viva: lì si guarda lo schermo una volta per lettura
    if (passo === "guarda" && shellPowerShell(t.argv?.[0]) && n.guardata === this.lettaDa) return;
    n.guardata = this.lettaDa;
    n.lavora = true;
    try {
      const occupate = new Set([this.congedi(), this.escono, this.sposto, this.apro, this.veglio, this.faccio].flatMap((o) => Object.keys(o ?? {})));
      const c = daRiagganciare({ [a]: this.schede[a] }, this.dati.sessioni, Date.now(), { terminali: [t], staccate: shared("arturo.volta.staccate") ?? {}, occupate })[0];
      if (passo === "rilancia" && c?.come !== "rilancia") return;
      const r = (await nuda(a)) ? await hc(["read", a]) : null;
      const intatta = r?.code === 0 && uscitaIntatta(r.stdout, this.schede[a]?.id);
      if (this.davantiNuda !== n || focused()?.terminal !== a) return;
      if (!intatta) { n.vista = 0; return; }
      if (passo === "guarda") { n.vista = Date.now(); this.aggiorna(cx); return; }
      n.fatta = true;
      registra("riaggancio nudo", { macchina: c.s.host, sid: c.s.id, terminale: a, come: "davanti" });
      this.apri(c.s, c.s.attach, false, cx, { dietro: true });
    } catch (e) {
      registra("riaggancio nudo", { terminale: a, come: "davanti", esito: "eccezione", errore: String(e?.message ?? e).slice(0, 160) });
    } finally { n.lavora = false; }
  }

  // Una scheda staccata da staccaFerme torna in primo piano (un clic sulla scheda, ⌘⇧↓, ⌘↓ e ⌘↑): l'aggancio
  // riparte da solo, con la strada del clic sulla riga (apri), che accende il servizio e risveglia una
  // sessione già ritirata.
  riaggancia(indirizzo, cx) {
    const st = shared("arturo.volta.staccate") ?? {};
    const v = indirizzo ? st[indirizzo] : null;
    if (!v) return;
    const resto = { ...st };
    delete resto[indirizzo];
    setShared("arturo.volta.staccate", resto);
    const s = (this.dati?.sessioni ?? []).find((x) => x.id === v.id && x.host === v.host);
    if (!s || chiusa(s) || !Array.isArray(s.attach) || !s.attach.length) return;
    if (this.sposto[chiave(s)] || this.apro[chiave(s)] || this.veglio[chiave(s)] || this.faccio[chiave(s)] === "sposta") return;
    registra("riaggancio", { macchina: s.host, sid: s.id, terminale: indirizzo });
    this.apri(s, s.attach, false, cx);
  }

  // Il ponte del microfono: acceso finché la scheda in primo piano aggancia una sessione di un'altra
  // macchina, spento un minuto dopo. Lo stato va in shared arturo.microfono, per la riga dell'elenco.
  async microfono(cx) {
    if (!this.micScript || this.micLavora) return;
    // Il ponte cattura su macOS e, dal 29/12/2026, su Windows (#7996). Su Linux non parte, e la riga resta vuota
    // invece di dare un errore rosso a ogni sessione di un'altra macchina (#5335, revisione dell'11/11/2026).
    if (!["macos", "windows"].includes(window()?.platform)) {
      if (shared("arturo.microfono") != null) { setShared("arturo.microfono", null); cx.notify(); }
      return;
    }
    const spento = shared("arturo.microfono.spento") === true;
    const f = focused();
    const t = f?.terminal ? terminals().find((x) => x.address === f.terminal) : null;
    const { st, azione } = passo(this.mic, spento ? null : bersaglio(t, this.dati?.sessioni), Date.now(), spento);
    this.mic = st;
    if (!azione) return this.dicoMicrofono(spento, cx);
    const mio = (this.micLavora = Date.now());
    let risposta = null;
    try {
      const r = await exec(this.py, [this.micScript, ...entroDi("microfono"), azione.verbo, ...(azione.target ? [azione.target] : [])], { timeout: tettoDi("microfono") });
      // l'ultima riga JSON, come dati.js (#5578): prima un avviso dopo il JSON dava "non riesco a lanciare il ponte"
      const d = esito(r);
      risposta = d.errore && !d.stato ? { stato: "errore", motivo: d.errore } : d;
    } catch { risposta = { stato: "errore", motivo: "non riesco a lanciare il ponte" }; }
    lascia(this, "micLavora", mio);
    if (this.mic && azione.verbo === "accendi") this.mic = { ...this.mic, stato: risposta.stato ?? "avvio", motivo: risposta.motivo ?? null };
    this.dicoMicrofono(spento, cx);
  }

  dicoMicrofono(spento, cx) {
    const qui = (this.dati?.macchine ?? []).find((x) => x.questa)?.macchina ?? null;
    // `terminale`: la scheda servita dal ponte; src/volta_microfono.rs apre il microfono solo con la barra tenuta lì
    const m = spento ? { spento: true } : this.mic ? { stato: this.mic.stato, macchina: this.mic.macchina, motivo: this.mic.motivo ?? null, qui, terminale: this.mic.terminale ?? null } : null;
    if (JSON.stringify(m) !== JSON.stringify(shared("arturo.microfono") ?? null)) { setShared("arturo.microfono", m); cx.notify(); }
  }

  // "arturo.volta-riprendi-<chiave>-<macchina>": Riprendi su… di una sessione di una macchina che non
  // risponde (sposta.js in modo "riprendi"). Nasce su `macchina` una sessione nuova col prompt
  // dell'ultima lettura; quella di partenza non si tocca, e la riga dice dove è ripresa.
  riprendiId(macchina, id, cx) {
    const s = this.trovaId(id);
    if (!s) return;
    const k = chiave(s);
    if (this.apro[k]) return;
    const mio = (this.apro[k] = Date.now());
    cx.notify();
    cx.spawn(async (cx) => {
      let r;
      try {
        const c = await config();
        const prompt = promptRipresa(s, testoHandoff(s, this.dati?.giuDa?.[s.host]), conArturo(c.capacita));
        r = await riprendiSu(macchina, prompt, s.progetto ?? null, `Ripresa: ${titolo(s)}`);
      } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 160) }; }
      lascia(this, "apro", mio, k);
      registra("riprendi", { macchina, sid: s.id, esito: r?.errore ? "errore" : "ok", errore: r?.errore });
      if (r?.errore) this.avvisa(s, `Non riprende: ${r.errore}`, cx);
      else this.avvisa(s, `Ripresa su ${nomeMacchina(macchina)}: la conversazione di qui resta com'è.`, cx, 600000);
      this.aggiorna(cx);
      cx.notify();
    });
  }

  // Gli handoff delle sessioni di una macchina giù da DIMENTICA_MS (testoHandoff di sessioni.js), uno per
  // sessione e per caduta, in ~/.cache/volta-handoff/<macchina>/<id>.md: fuori da cacheVolta(), che a ogni
  // file nuovo fa rileggere l'elenco. Un handoff della stessa caduta (riga "Giù da") non si riscrive.
  async salvaHandoff() {
    if (this.handoffLavora || !this.dati?.giuDa) return;
    const mio = (this.handoffLavora = Date.now());
    try {
      const ora = Date.now();
      for (const [host, da] of Object.entries(this.dati.giuDa)) {
        if (!dimenticata(this.dati.giuDa, host, ora)) continue;
        const l = (this.dati.sessioni ?? []).filter((s) => s.host === host && s.tipo === "background" && !chiusa(s) && s.id);
        if (!l.length) continue;
        const cartella = `${cartellaHandoff()}/${nomeFile(l[0].macchina ?? host)}`;
        await creaCartella(cartella, this.py);
        for (const s of l) {
          const file = `${cartella}/${nomeFile(s.id)}.md`;
          const prima = await readTextFile(file).catch(() => null);
          const testo = testoHandoff(s, da);
          if (prima && prima.includes(testo.split("\n").find((r) => r.startsWith("- Giù da:")))) continue;
          try { await writeTextFile(file, testo, prima ?? null); registra("handoff", { macchina: host, sid: s.id, esito: "ok" }); }
          catch (e) { registra("handoff", { macchina: host, sid: s.id, esito: "errore", errore: String(e?.message ?? e).slice(0, 120) }); }
        }
      }
    } finally { lascia(this, "handoffLavora", mio); }
  }

  async leggi(cx) {
    const prima = this.dati;
    // Un file a metà (JSON rotto) resta muto: la sonda lo riscrive fra poco. Un errore di lettura (permesso,
    // disco) va nel registro, una riga per errore nuovo (#7023 S7); in entrambi resta l'ultima lettura buona.
    let testo = null;
    this.letturaBuona = false;  // vero solo con un elenco intero, anche uguale a prima: lettaDa dipende da qui (#8042)
    try {
      testo = await readTextFile(this.file);
      if (this.letturaErrore) this.letturaErrore = null;
    } catch (e) {
      const errore = String(e?.message ?? e).slice(0, 160);
      if (errore !== this.letturaErrore) registra("lettura elenco", { esito: "errore", errore, livello: "avviso" });
      this.letturaErrore = errore;
    }
    // Lo stesso testo dell'ultima lettura (#7077): la sonda riscrive sessioni.json solo se cambia, e lo stesso
    // giro lo leggeva due volte (watchFolder e la fine di aggiorna). JSON.parse fa sempre un oggetto nuovo, e
    // ogni lettura rifaceva dalVivo, la Coda e gli avvisi su dati identici. Una volta al minuto si rielabora
    // lo stesso: l'handoff di una macchina giù da DIMENTICA_MS (salvaHandoff) dipende dall'ora, non dal file.
    try {
      if (testo && (testo !== this.testoLetto || Date.now() - (this.lettoIl ?? 0) >= RILEGGI_MS)) {
        this.dati = normalizza(JSON.parse(testo));
        this.testoLetto = testo;
        this.lettoIl = Date.now();
      }
      this.letturaBuona = Boolean(testo);
    } catch { /* un file a metà: resta l'ultima lettura buona */ }
    // un file di una versione che questo mod non conosce (una sonda più nuova del mod, #5584): si legge lo
    // stesso, e il registro lo dice una volta
    if (this.dati && this.dati !== prima && this.dati.versione > VERSIONE_SESSIONI && !this.versioneDetta) {
      this.versioneDetta = true;
      registra("lettura elenco", { esito: "versione", errore: `sessioni.json versione ${this.dati.versione}, il mod legge la ${VERSIONE_SESSIONI}` });
    }
    // le macchine che non rispondono, con l'ora della caduta (giuDa di sessioni.js): gruppi() piega le
    // loro sessioni dopo DIMENTICA_MS, e salvaHandoff ne scrive l'handoff
    if (this.dati && this.dati !== prima) {
      if (this.giu === undefined) this.giu = await leggiGiu();
      const giu = giuDa(this.giu, this.dati.macchine, Date.now());
      if (JSON.stringify(giu) !== JSON.stringify(this.giu)) { this.giu = giu; scriviGiu(giu, this.py); }
      this.dati.giuDa = giu;
      this.statiHook = statiHookVivi(this.statiHook, this.dati);
      this.dati = conStatiHook(this.dati, this.statiHook);
      this.dati = this.dalVivo(this.dati);
      this.salvaHandoff();
    }
    if (this.dati !== prima) {
      this.entra(entrate(prima, this.dati), cx);
      // Herdr avvisa da sé una sessione con la scheda nella finestra, se lì vede Claude Code (alert_for
      // di src/model.rs): Volta avvisa solo le altre, senza scheda o senza stato di Herdr (#5587 F3.3c).
      const daHerdr = new Set(agents().filter((a) => a.app === "claude-code").map((a) => a.address));
      const giaAvvisa = (s) => schedeDi(s).some((t) => daHerdr.has(t.address));
      for (const s of conFoto(() => nuoveInAttesa(prima, this.dati, giaAvvisa)))
        avvisaAspetta(s);
      const st = statiCorti(this.dati);
      if (JSON.stringify(st) !== JSON.stringify(shared("arturo.volta.stati") ?? {})) { setShared("arturo.volta.stati", st); scordaFoto(); }
      // un turno nuovo col suo tetto di 500 ms (#7077, AGENTS.md): la lettura intera in un turno solo superava
      // il tetto col Mac carico, e QuickJS la interrompeva a metà senza dirlo
      await cx.sleep(0);
      this.aggiornaCoda();
      this.rimettiGiudice(cx);
    }
    await cx.sleep(0);
    this.portaNomi();
    this.portaInizi();
    await cx.sleep(0);
    this.ordinaAgenti();
    // Le macchine per la riga "Nasce su" (terminali.js altreMacchine), scritte solo quando cambiano.
    const m = (this.dati?.macchine ?? []).map((x) => ({ host: x.host, macchina: x.macchina, questa: Boolean(x.questa), giu: Boolean(x.irraggiungibile),
      ...(Array.isArray(x.alias) ? { alias: x.alias } : {}) }));
    if (JSON.stringify(m) !== JSON.stringify(shared("arturo.volta.macchine") ?? [])) setShared("arturo.volta.macchine", m);
  }

  // Lo stato dal vivo di Herdr sull'elenco della sonda (conAgenti di sessioni.js, #5587 F3.4): le schede
  // vive della sessione, più il terminale dove gira un'interattiva, come in ordinaAgenti.
  dalVivo(d) {
    return conFoto(() => conAgenti(d, agents(), (s) => {
      const l = schedeDi(s).filter((t) => (t.state ?? "live") === "live").map((t) => t.address);
      if (s.terminale && s.tipo !== "background") l.push(s.questa ? s.terminale : `${s.host}/${s.terminale}`);
      return l;
    }));
  }

  // Ogni OGNI_AGENTI: se gli agenti di Herdr hanno cambiato stato, l'elenco lo prende subito, senza
  // aspettare il giro della sonda. Gli avvisi di queste sessioni li dà Herdr (F3.3c).
  guardaAgenti(cx) {
    if (!this.dati) return;
    const f = firmaAgenti(agents());
    if (f === this.firmaAgenti) return;
    this.firmaAgenti = f;
    const d = this.dalVivo(this.dati);
    if (d === this.dati) return;
    this.dati = d;
    const st = statiCorti(this.dati);
    if (JSON.stringify(st) !== JSON.stringify(shared("arturo.volta.stati") ?? {})) { setShared("arturo.volta.stati", st); scordaFoto(); }
    // la Coda in un turno suo, col suo tetto di 500 ms (#7134), come in leggi (#7077)
    cx.spawn(async (cx) => {
      await cx.sleep(0);
      this.aggiornaCoda();
      cx.notify();
    });
  }

  // leggi con l'errore tenuto da parte: un'eccezione dopo il parse (entra, portaNomi, ...) usciva dal giro
  // della sonda, dal primo caricamento e dall'attesa sulla cartella, e li fermava per sempre (#5550).
  // L'errore resta in erroreLettura finché una lettura riesce.
  // Una lettura alla volta (#7132, 2/12/2026): letturaDa è l'ora d'inizio di quella in corso, e una lettura
  // chiesta intanto si fa appena quella finisce (rileggi). Un'interruzione di QuickJS salta il resto della
  // lettura: letturaDa resta pieno, e dopo LETTURA_MS la lettura dopo la scioglie, lo dice il registro e
  // rielabora il file anche se il testo non è cambiato, perché la lettura interrotta può averlo lasciato a metà.
  async leggiSenzaFermarsi(cx) {
    const ora = Date.now();
    if (this.letturaDa) {
      if (ora - this.letturaDa < LETTURA_MS) {
        // La lettura chiesta intanto parte alla fine di quella in corso. Una lettura interrotta non finisce
        // mai, e la chiesta aspettava il giro dopo: fino a 30 s, 12 volte nel registro dell'8-9/12/2026.
        // Qui riprova appena quella in corso conta come appesa.
        if (!this.rileggi) {
          const da = this.letturaDa;
          cx.spawn(async (cx) => {
            await cx.sleep(da + LETTURA_MS - ora + 100);
            if (this.rileggi && this.letturaDa === da) await this.leggiSenzaFermarsi(cx);
          });
        }
        this.rileggi = true;
        return;
      }
      registra("lettura appesa", { ms: ora - this.letturaDa, livello: "avviso" });
      this.testoLetto = null;
    }
    const mia = (this.letturaDa = ora);
    this.rileggi = false;
    try {
      await this.leggi(cx);
      this.erroreLettura = null;
    } catch (e) {
      this.erroreLettura = String(e?.message ?? e).slice(0, 200);
      registra("lettura elenco", { esito: "eccezione", errore: this.erroreLettura });
    }
    if (this.letturaDa !== mia) return;
    this.letturaDa = null;
    if (this.rileggi) await this.leggiSenzaFermarsi(cx);
  }

  // L'attesa su sessioni.json (#7132, 2/12/2026): un'interruzione di QuickJS dentro la lettura fermava il
  // ciclo per sempre, senza errore. guardiaDa è l'ora in cui il ciclo è uscito da watchFolder per leggere:
  // rianimaGuardia, a ogni giro di OGNI, rilancia un ciclo fermo in una lettura da più di LETTURA_MS. Il ciclo
  // vecchio, se torna, esce (guardiaN). Senza cartella resta il timer.
  guardaElenco(cx) {
    const n = (this.guardiaN = (this.guardiaN ?? 0) + 1);
    this.guardiaDa = null;
    cx.spawn(async (cx) => {
      try {
        for (;;) {
          const l = await watchFolder(this.cartella);
          if (this.guardiaN !== n) return;
          if (!tocca(l, this.cartella, this.file)) continue;
          this.guardiaDa = Date.now();
          await this.leggiSenzaFermarsi(cx);
          if (this.guardiaN !== n) return;
          this.guardiaDa = null;
          cx.notify();
        }
      } catch { /* senza cartella resta il timer */ }
    });
  }
  rianimaGuardia(cx) {
    if (!this.guardiaDa || Date.now() - this.guardiaDa < LETTURA_MS) return;
    registra("guardia elenco", { ms: Date.now() - this.guardiaDa, esito: "rilanciata", livello: "avviso" });
    this.guardaElenco(cx);
  }

  // I nomi scritti dalla persona che Claude Code non ha ancora (campo daPortare): a ogni lettura si
  // prova a portarli con /rename, una sessione alla volta. Riesce quando la sessione è ferma e ha una
  // scheda in questa finestra; altrimenti si riprova alla lettura dopo.
  portaNomi() {
    for (const s of this.dati?.sessioni ?? []) {
      const k = chiave(s);
      if (!daPortare(s) || this.porto[k]) continue;
      const mio = (this.porto[k] = Date.now());
      portaNome(s).catch(() => false).then(() => lascia(this, "porto", mio, k));
    }
  }

  // Le sessioni spostate in un altro progetto (campo daIniziare) ripartono da /inizio appena sono
  // ferme (#5465). Ogni finestra lo scrive in una sua scheda; la ripresa senza scheda la fa solo la
  // finestra che ha fatto lo spostamento (spostate). Una alla volta per sessione; chiuse e in congedo no.
  portaInizi() {
    for (const s of this.vis()?.sessioni ?? []) {
      const k = chiave(s);
      if (!daIniziare(s) || this.inizio[k]) continue;
      const mio = (this.inizio[k] = Date.now());
      portaInizio(s, this.spostate[k] === s.daIniziare).catch(() => ({ fatto: false })).then((r) => {
        lascia(this, "inizio", mio, k);
        if (!r.fatto) return;
        delete this.spostate[k];
        if (r.come === "terminale")
          notify({ title: `${titolo(s)} è in ${nomeProgetto(s.daIniziare)}`, body: `Gira in un Terminale: scrivi lì /inizio ${s.daIniziare}.`, level: "info" });
      });
    }
  }

  // I lavori in corso in cacheVolta()/occupato.json (#5582, lavoriInCorso e occupatoDa di tetti.js):
  // volta_mod.py controlla non installa il mod finché la lista non è vuota. Quando la lista si svuota e
  // l'ultimo controllo ha rimandato (mod-stato.json, scritto da volta_mod.py nella stessa cartella),
  // il controllo riparte subito, senza aspettare il giro di OGNI_MOD.
  // writeTextFile di Herdr vuole il testo che il file ha adesso (null = file nuovo) e rifiuta se è cambiato
  // (#7019): senza, la riscrittura falliva sempre e il file restava fermo. this.occupato cambia solo a
  // scrittura riuscita, così un errore si riprova al battito dopo anche a lista vuota.
  async segnaOccupato() {
    const d = occupatoDa(lavoriInCorso(this), this.occupato);
    if (!d) return;
    const libero = Boolean(this.occupato?.lavori.length) && !d.lavori.length;
    const file = `${this.cartella}/occupato.json`;
    try {
      const prima = await readTextFile(file);
      await writeTextFile(file, JSON.stringify(d), prima ?? null);
      this.occupato = d;
      this.occupatoErrore = null;
    } catch (e) {
      // una riga per errore nuovo: col battito a 2 s un errore fisso riempirebbe il registro
      const errore = String(e?.message ?? e);
      if (errore !== this.occupatoErrore) registra("occupato", { errore, livello: "avviso" });
      this.occupatoErrore = errore;
      return;
    }
    if (!libero) return;
    try {
      const s = JSON.parse((await readTextFile(`${this.cartella}/mod-stato.json`)) ?? "{}");
      if (s?.esito === "rimandato") controllaMod(this.py);
    } catch { /* senza stato resta il giro di OGNI_MOD */ }
  }

  // Le attese appese del mod (#6109, liberaAppese di tetti.js): a ogni giro si spengono quelle accese da
  // due tetti, e il registro scrive "attesa appesa". Uno Sposta appeso libera anche la sua sessione
  // (faccio), che altrimenti non si apriva più, e la toglie dalla coda: dopo due volte SPOSTA_MAX_MS lo
  // spostamento staccato è finito da sé, e la coda non deve farne partire un secondo.
  sciogliAppese() {
    const via = liberaAppese(this, TETTI_ATTESE(), Date.now(), this.sonni);
    for (const a of via) registra("attesa appesa", { ...a, errore: [a.attesa, a.chiave].filter(Boolean).join(" "), livello: "avviso" });
    // la riapertura del giro appesa libera la sua sessione, ma non la coda: uno Sposta chiesto intanto parte (#7506)
    if (via.some((a) => a.attesa === "allineaLavora"))
      for (const [k, v] of Object.entries(this.faccio ?? {})) if (v === "allinea") delete this.faccio[k];
    if (!via.some((a) => a.attesa === "spostando")) return;
    for (const [k, v] of Object.entries(this.faccio ?? {})) if (v === "sposta") { delete this.faccio[k]; delete this.codaSposta?.[k]; }
    this.pubblicaSposto();
  }

  // Il battito del mod (#6107, 21/11/2026): ogni chiamata di aggiorna, quindi almeno una ogni OGNI da svegli.
  // Un salto dell'orologio fra due battiti è un sonno del Mac (dormito di tetti.js): va nel registro e
  // in this.sonni, da dove il giro e le attese lo tolgono dalla loro età. Bastano gli ultimi 50.
  battito() {
    const ora = Date.now();
    const ms = dormito(this.battitoUltimo, ora, OGNI);
    this.battitoUltimo = ora;
    if (!ms) return;
    this.sonni = [...(this.sonni ?? []).slice(-49), { fine: ora, ms }];
    registra("sonno", { ms });
  }

  // Un giro di volta_sonda.py volta, mai due insieme: con una macchina lenta un giro dura qualche secondo.
  aggiorna(cx, gesto = true) {
    // l'attesa su sessioni.json ferma da una lettura interrotta riparte (#7132)
    this.rianimaGuardia(cx);
    this.battito();
    this.sciogliAppese();
    if (!this.script) return;
    // Un giro appeso si lascia andare dopo due tetti (19/11/2026): il 18/11 alle 23:00 un giro non è più
    // tornato, nonostante il timeout di exec, e la barra è rimasta ferma sull'elenco della sera fino al
    // mattino dopo. Il giro vecchio, se torna, non tocca più inCorso (giroN). I due tetti si contano da
    // svegli: un giro partito prima di un sonno torna da sé al risveglio (battito).
    const sveglio = Date.now() - (this.inCorsoDa ?? 0) - dormitiDa(this.inCorsoDa ?? 0, this.sonni);
    if (this.inCorso && sveglio > 2 * tettoDi("volta")) {
      registra("giro appeso", { ms: sveglio, livello: "avviso" });
      this.inCorso = false;
    }
    // un gesto durante un giro (apri, Riavvia, Sposta): il giro dopo parte appena questo finisce, non fra 10 s
    if (this.inCorso) { if (gesto) this.ancora = true; return; }
    this.inCorso = true;
    this.inCorsoDa = Date.now();
    const giro = (this.giroN = (this.giroN ?? 0) + 1);
    this.ancora = false;
    cx.spawn(async (cx) => {
      // inCorso torna falso in ogni caso: un errore nella lettura dell'elenco fermava il giro per sempre (#5550)
      const t0 = Date.now();
      try {
        try {
          // un giro chiesto da un gesto vuole le altre macchine lette adesso; quello del timer accetta la loro
          // lettura di pochi secondi fa (step 6, #5583): con tre Volta aperte ogni macchina si legge una volta
          const r = await exec(this.py, [this.script, ...entroDi("volta"), "volta", ...(gesto ? ["--fresca"] : []), "--scrivi", this.file], { timeout: tettoDi("volta") });
          this.errore = r.code === 0 ? null : (r.stderr || r.stdout || "").trim().split("\n").pop();
          // l'ora dell'ultimo giro riuscito: la sonda riscrive sessioni.json solo se cambia qualcosa (step 5),
          // quindi `letto` del file può essere più vecchio del giro
          if (r.code === 0) this.giroBuono = oraQui();
        } catch (e) {
          this.errore = String(e?.message ?? e);
        }
        // D3 (24/11/2026), solo diagnosi: due blocchi da 120 s dopo la fine della sonda. Quanto ha aspettato
        // exec e quanto la lettura del file; se exec non torna, manca "giro exec".
        const t1 = Date.now();
        registra("giro exec", { ms: t1 - t0, livello: "debug" });
        // Il giro della sonda finisce qui (#7132, 2/12/2026): QuickJS interrompe un turno oltre i 500 ms senza
        // eseguire i finally, e un'interruzione dentro la lettura lasciava inCorso vero per due tetti (120 s).
        // La lettura ha la sua guardia, letturaDa di leggiSenzaFermarsi.
        if (this.giroN === giro) this.inCorso = false;
        await this.leggiSenzaFermarsi(cx);
        // quando è partita l'ultima lettura buona (riagganciaDavanti, e DATI_VECCHI_MS di congedo.js)
        if (!this.errore && this.letturaBuona) this.lettaDa = t0;
        registra("giro lettura", { ms: Date.now() - t1, livello: "debug" });
      } finally {
        if (this.giroN === giro) this.inCorso = false;
      }
      // il giro visto dalla finestra (#5549): la sonda registra il suo, qui anche l'attesa di exec
      registra("giro", { ms: Date.now() - t0, esito: this.errore ? "errore" : "ok", errore: this.errore });
      this.passiCongedo(cx);
      this.giraCoda(cx);
      this.riprendiFerme(cx);
      cx.notify();
      this.sincronizzaNote(cx);
      this.giraDavanti(cx);
      if (this.ancora) this.aggiorna(cx);
    });
  }

  // Le note della finestra (⌘⇧N) dopo ogni giro dell'elenco: volta_note.py porta qui quelle delle altre
  // macchine e di là quelle di qui (12/11/2026). Mai due giri insieme. Lo stato va fuori da cacheVolta(),
  // che questa finestra guarda: scriverci farebbe rileggere l'elenco a ogni giro. testata.js vede le note
  // nuove da solo, perché guarda la cartella delle note.
  sincronizzaNote(cx) {
    if (!this.noteScript || this.noteInCorso || Date.now() - (this.noteUltimo ?? 0) < NOTE_MS) return;
    const mio = (this.noteInCorso = Date.now());
    this.noteUltimo = mio;
    cx.spawn(async () => {
      try {
        await exec(this.py, [this.noteScript, ...entroDi("note"), "sincronizza", "--scrivi", `${cacheVolta("volta-note")}/stato.json`], { timeout: tettoDi("note") });
      } catch { /* il giro dopo riprova; l'esito sta in stato.json */ }
      lascia(this, "noteInCorso", mio);
    });
  }

  // La macchina davanti (17/11/2026, #5881): volta_davanti.py chiede a ogni macchina da quanto nessuno tocca
  // tastiera o mouse e scrive su tutte il file con l'ultimo tocco. Il giro dell'elenco dura 8 s: questo al più
  // ogni DAVANTI_MS, mai due insieme. Il tocco vale 15 minuti, quindi un minuto di ritardo non sposta niente.
  giraDavanti(cx) {
    if (!this.davantiScript || this.davantiInCorso || Date.now() - this.davantiUltimo < DAVANTI_MS) return;
    const mio = (this.davantiInCorso = Date.now());
    this.davantiUltimo = mio;
    cx.spawn(async () => {
      try {
        await exec(this.py, [this.davantiScript, ...entroDi("davanti"), "giro", "--scrivi", `${cacheVolta("volta-davanti")}/stato.json`], { timeout: tettoDi("davanti") });
      } catch { /* il giro dopo riprova; l'esito sta in stato.json */ }
      lascia(this, "davantiInCorso", mio);
    });
  }

  modo() {
    // la vista Reparti è sempre per progetto (#7957): "per macchina" vale nella vista Sessioni
    if (this.divisi?.aree && this.visione() === "reparti") return "progetto";
    // Senza una scelta della persona vale "per progetto": chi apre Volta cerca il lavoro, non la macchina.
    return shared("arturo.volta.gruppi") === "macchina" ? "macchina" : "progetto";
  }

  avvisa(s, testo, cx, ms = 7000) {
    const k = chiave(s);
    this.avvisi[k] = testo;
    cx.notify();
    cx.timer.after(ms, (cx) => { if (this.avvisi[k] === testo) { delete this.avvisi[k]; cx.notify(); } });
  }

  // Una sessione che non si apre: il motivo resta sulla riga due minuti (o fino al clic dopo) e arriva
  // anche come avviso, perché chi ha cliccato sta guardando la scheda e non l'elenco.
  nonApre(s, testo, cx) {
    this.avvisa(s, testo, cx, 120000);
    notify({ title: `${titolo(s)} non si apre`, body: testo, level: "warning" });
  }

  // Il clic su una sessione: aggancia, sposta e poi aggancia, oppure dice perché no. Il Direttore o le tessere
  // coprirebbero la scheda: quando la sessione si apre se ne vanno (#7829). `resta`: Approva e Nega dal Direttore, che
  // aprono la scheda solo per leggerla.
  premi(s, cx, resta = false) {
    const avanti = () => { if (!resta) scopriScheda(); };
    // un secondo clic mentre il primo lavora non lancia un secondo aggancio nella stessa scheda
    if (this.sposto[chiave(s)] || this.apro[chiave(s)]) return;
    // Durante la veglia la scheda c'è già: il clic la porta davanti (prima si perdeva in silenzio per 6 s)
    if (this.veglio[chiave(s)]) { if (typeof this.veglio[chiave(s)] === "string") { avanti(); mostra(this.veglio[chiave(s)]); } return; }
    // Durante uno Sposta l'aggancio riaccenderebbe la copia di partenza dopo claude stop: la stessa
    // conversazione resterebbe viva su due macchine (#5635). La scheda d'arrivo la apre la fine di Sposta.
    if (this.faccio[chiave(s)] === "sposta") return this.avvisa(s, `La sposto su ${nomeMacchina(this.spostoSu?.[chiave(s)] ?? "qui")}…`, cx);
    const secondo = this.avvisi[chiave(s)] === ALTROVE;
    delete this.avvisi[chiave(s)];
    let d = clic(s);
    // il core non ha vivo il terminale che la ospita: vale la regola di un'interattiva in un Terminale
    if (d.azione === "mostra") { if (mostra(d.terminale) || daiScheda(s, d.terminale)) return avanti(); d = clic({ ...s, terminale: null }); }
    if (d.azione === "no") return this.avvisa(s, d.motivo, cx);
    if (d.azione === "aggancia" && this.fuori(s, secondo, cx)) return;
    if (d.azione === "aggancia") avanti();
    if (d.azione === "aggancia") return this.apri(s, d.argv, false, cx);
    // senza teletrasporto.py nessuno sa scrivere /bg nel Terminale di quella sessione
    if (!this.sposta) return this.avvisa(s, "È aperta in un Terminale: aprila da lì.", cx);
    avanti();
    const mioSposto = (this.sposto[chiave(s)] = Date.now());
    cx.notify();
    cx.spawn(async (cx) => {
      let portata = null;
      try {
        portata = esito(await exec(this.py, [this.sposta, ...entroDi("porta"), "porta-volta", s.host, s.sessionId], { timeout: tettoDi("porta") }));
      } catch (e) {
        portata = { errore: `${s.macchina} non risponde` };
      }
      lascia(this, "sposto", mioSposto, chiave(s));
      if (portata?.attach?.length) {
        this.apri({ ...s, id: portata.id ?? s.id }, portata.attach, true, cx);
        this.aggiorna(cx);
      } else this.avvisa(s, `Non la sposto: ${String(portata?.errore ?? "risposta vuota").replace(/\.+$/, "")}.`, cx);
      cx.notify();
    });
  }

  // La sessione è già agganciata in un Terminale fuori dalla finestra (terminali.js altrove): il primo clic lo
  // dice sulla riga, il secondo (finché l'avviso è lì) stacca quel terminale e lascia aprire la scheda.
  // La sessione continua: si chiude solo l'aggancio. Torna true se il clic si ferma all'avviso.
  fuori(s, secondo, cx) {
    if (!altrove(s).length) return false;
    if (secondo) { stacca(s); return false; }
    this.avvisa(s, ALTROVE, cx, ALTROVE_MS);
    return true;
  }

  // Apre la sessione in una scheda con Claude dentro (aperture.js apriSessione): prima il servizio di Claude,
  // il riavvio se era in errore, poi la scheda. Se Claude esce subito dalla scheda, lo dice la riga.
  apri(s, argv, pronta, cx, opz = {}) {
    const k = chiave(s);
    this.riapri(s);
    const mio = (this.apro[k] = Date.now());
    cx.notify();
    cx.spawn(async (cx) => {
      let r;
      const t0 = Date.now();
      try { r = await apriSessione(s, argv, pronta, opz); } catch (e) { r = { errore: `Non la apro: ${String(e?.message ?? e).slice(0, 120)}.` }; }
      // l'evento apri (step 5): `ms` dal clic alla scheda davanti, `visibile` dal clic a Claude nella scheda
      // (letto dalla veglia; subito se la scheda c'era già), `servizio` se prepara è servito
      const apri = { macchina: s.host, sid: s.id, ms: Date.now() - t0, come: r.come, servizio: r.servizio, esito: r.errore ? "errore" : "ok", errore: r.errore };
      if (!r.veglia) registra("apri", { ...apri, visibile: r.come === "davanti" ? apri.ms : null });
      lascia(this, "apro", mio, k);
      if (r.errore) this.nonApre(s, r.errore, cx);
      // un'apertura cambia lo stato della sessione (dorme, ferma): l'elenco si rilegge subito
      if (!r.errore) this.aggiorna(cx);
      if (r.veglia) this.veglio[k] = r.indirizzo || true;
      cx.notify();
      let v = null;
      try { v = r.veglia ? await r.veglia : null; } catch { /* senza veglia la scheda resta com'è */ }
      if (r.veglia) registra("apri", { ...apri, visibile: v?.visto ? v.visto - t0 : null });
      if (v?.errore) registra("scheda vuota", { macchina: s.host, sid: s.id, ms: Date.now() - t0, esito: "errore", errore: v.errore });
      delete this.veglio[k];
      if (v?.errore) this.nonApre(s, v.errore, cx);
      cx.notify();
    });
  }

  // Dal comando `do` può arrivare l'id di una sessione appena nata, che il giro in corso non ha
  // ancora scritto nell'elenco: si dice, invece di non fare niente (#5078). Prima le righe visibili: dopo
  // Sposta la copia chiusa di partenza ha lo stesso id, e il clic (o ⌘K) la riaprirebbe lì (#5537). Vale
  // anche la chiave macchina:id (#5634), che dice da sola quale copia.
  trovaId(id) {
    // Un id nudo vale prima come id del lavoro, poi come inizio del sessionId: la prima conversazione di un
    // lavoro che rinasce come lavoro suo ha il sessionId che comincia con l'id del lavoro (#5907).
    const nudo = !String(id).includes(":");
    const esatti = (l) => (l ?? []).filter((x) => (nudo ? x.id === id : chiave(x) === id));
    const prefisso = (l) => (nudo ? (l ?? []).filter((x) => String(x.sessionId).startsWith(id)) : []);
    // Prima la riga visibile: la copia chiusa di partenza ha lo stesso id (#5537).
    const liste = [this.vis()?.sessioni, this.dati?.sessioni];
    const l = liste.map(esatti).find((x) => x.length) ?? liste.map(prefisso).find((x) => x.length) ?? [];
    const copie = [...new Set(l.map(chiave))];
    if (!l.length) notify({ title: `Non trovo la sessione ${id}`, body: "L'elenco si aggiorna fra pochi secondi: riprova.", level: "warning" });
    // Il solo id che sta su due macchine non dice quale copia (#5643): i comandi di Volta portano la chiave
    // macchina:id, e un id nudo da herdr-app do non sceglie a caso la prima.
    else if (copie.length > 1) notify({ title: `La sessione ${id} sta su due macchine`, body: `Scrivi anche la macchina: ${copie.join(" o ")}.`, level: "warning" });
    return copie.length === 1 ? l[0] : undefined;
  }

  // ⌘↓ e ⌘↑ ("arturo.volta-giro-avanti" e "-indietro"): la sessione dopo o prima nel giro (ordineGiro), di
  // ogni macchina: quelle con una scheda e quelle in background senza scheda che lavorano o ti aspettano,
  // aperte col gesto del clic. In coda le schede spente (schedeSpente), portate davanti con mostra. Parte
  // dalla scheda in primo piano; dentro una raffica di tasti parte dall'ultima chiesta, perché un aggancio
  // ci mette qualche secondo ad aprirsi.
  giro(verso, cx) {
    const { sessioni, ids } = conFoto(() => this.idsGiro());
    const st = statoGiro(this.giroSt, ids, Date.now());
    const f = focused();
    const scheda = f?.terminal ? terminals().find((x) => x.address === f.terminal) : null;
    const qui = sessioneDi(scheda, sessioni);
    const daQui = f?.terminal && st.ids.includes(SCHEDA + f.terminal) ? SCHEDA + f.terminal : qui ? chiave(qui) : null;
    const id = passoGiro(st.ids, st.ultimo ?? daQui, verso);
    this.giroSt = { ...st, ultimo: id };
    // la riga accesa (corrente) segue il tasto subito, e a raffica finita torna alla scheda in primo piano
    cx.notify();
    cx.timer.after(GIRO_MS + 50, (cx) => cx.notify());
    // la scheda di una sessione chiusa o di una macchina giù: davanti e basta, niente da riagganciare
    if (id?.startsWith(SCHEDA)) { scopriScheda(); mostra(id.slice(SCHEDA.length)); return; }
    const s = id ? sessioni.find((x) => chiave(x) === id) : null;
    if (s) { this.scopri(s); this.premi(s, cx); }
    else notify({ title: "Nessuna sessione da aprire", body: "L'elenco non ha sessioni che un tasto può mostrare.", level: "info", timeout: 3000 });
  }

  // ⌘⇧↓ (Alt+↓ su Windows, "arturo.volta-aspetta", #7506): la prossima sessione ferma su di te, nell'ordine di
  // "Ti aspettano" del Direttore, di ogni macchina e anche senza scheda. Prima il tasto era agent.next di Herdr,
  // che va alla scheda dopo. In fondo quelle che un clic non può aprire: la riga dice il perché, e il tasto va avanti.
  prossimaCheAspetta(cx) {
    const g = gruppiOrchestra(shared("arturo.coda"), shared("arturo.orchestra")?.righe).find((x) => x.chiave === "aspettano");
    const per = new Map((this.vis()?.sessioni ?? []).map((s) => [chiave(s), s]));
    const ids = [...new Set((g?.carte ?? []).flatMap((c) => [c.chiave, ...(c.doppieChiavi ?? [])]))].filter((k) => per.has(k));
    const apre = (k) => clic(per.get(k)).azione !== "no";
    const st = statoGiro(this.aspettaSt, [...ids.filter(apre), ...ids.filter((k) => !apre(k))], Date.now());
    const f = focused();
    const qui = sessioneDi(f?.terminal ? terminals().find((x) => x.address === f.terminal) : null, this.dati?.sessioni ?? []);
    const id = passoGiro(st.ids, st.ultimo ?? (qui ? chiave(qui) : null), 1);
    this.aspettaSt = { ...st, ultimo: id };
    const s = id ? per.get(id) : null;
    if (!s) return notify({ title: "Nessuna sessione ti aspetta", body: "Quando una ha bisogno di te, il suo pallino diventa arancio.", level: "info", timeout: 3000 });
    this.scopri(s);
    this.premi(s, cx);
  }

  // L'elenco del giro, per ⌘↓ e per l'ordine degli agenti di Herdr: le chiavi delle sessioni (ordineGiro),
  // poi le schede spente come "scheda:<indirizzo>".
  idsGiro() {
    const sessioni = this.dati?.sessioni ?? [];
    // Nel giro solo le sessioni con una scheda in un pannello di questa finestra (ordineGiro): l'aggancio
    // (schedeDi) o il terminale dove gira l'interattiva, qui o su un'altra macchina ("studio/t2s"). Un
    // terminale senza pannello (hc run) non è una scheda: il tasto lì non mostrava niente (14/11/2026).
    const pannelli = [...new Set(panes().map((p) => p.terminal))];
    const visti = new Set(pannelli);
    const conScheda = new Set(sessioni.filter((s) => (s.terminale && s.tipo !== "background" && visti.has(s.questa ? s.terminale : `${s.host}/${s.terminale}`))
      || schedeDi(s).length).map(chiave));
    // terminals() una volta sola (12/12/2026): chiamata per ogni pannello copiava in QuickJS tutti i
    // terminali tante volte quanti i pannelli, a ogni lettura dell'elenco e a ogni ⌘↓
    const tt = new Map(terminals().map((x) => [x.address, x]));
    const spente = schedeSpente(pannelli.map((a) => tt.get(a) ?? { address: a }), sessioni,
      uscenti(this.congedi(), this.escono, this.forse));
    // coi reparti il giro segue l'ordine che si vede nella colonna (#7946)
    const lista = gruppi(this.visGiro(), this.modo()), rep = this.divisa(lista, this.modo());
    return { sessioni, ids: ordineGiro(rep ? inFila(rep) : lista, this.aperti, conScheda).concat(spente) };
  }

  // L'ordine del giro anche per agent.next e agent.prev di Herdr (⌘⇧↑, setAgentOrder, #5587): gli
  // indirizzi delle schede nell'ordine di ⌘↓. Una sessione senza scheda non ha un agente e resta fuori;
  // gli agenti che Volta non elenca Herdr li mette in coda. Si manda solo quando l'ordine cambia.
  // schedeDi per ogni sessione dentro una fotografia sola (conFoto, #7020).
  ordinaAgenti() {
    conFoto(() => this.ordinaAgentiOra());
  }
  ordinaAgentiOra() {
    const { sessioni, ids } = this.idsGiro();
    const perChiave = new Map();
    for (const x of sessioni) { const k = chiave(x); if (!perChiave.has(k)) perChiave.set(k, x); }
    const out = new Set();
    for (const id of ids) {
      const s = id.startsWith(SCHEDA) ? null : perChiave.get(id);
      const l = id.startsWith(SCHEDA) ? [id.slice(SCHEDA.length)] : s ? schedeDi(s).map((x) => x.address) : [];
      if (s?.terminale && s.tipo !== "background") l.push(s.questa ? s.terminale : `${s.host}/${s.terminale}`);
      for (const a of l) out.add(a);
    }
    const f = [...out].join(",");
    if (f !== this.ordineAgenti) { this.ordineAgenti = f; setAgentOrder([...out]); }
  }

  // La sessione della scheda in primo piano, per "Sposta su" della testata (testata.js e sposta.js, che
  // sono altre copie del mod): shared arturo.volta.davanti, null se la scheda non mostra una sessione.
  davanti(indirizzo) {
    const t = indirizzo ? terminals().find((x) => x.address === indirizzo) ?? { address: indirizzo } : null;
    const s = sessioneDavanti(t, this.dati?.sessioni ?? []);
    const v = s ? { id: s.id, sessionId: s.sessionId, host: s.host ?? "qui", macchina: s.macchina, tipo: s.tipo,
      luogo: luogoDiverso(s, this.dati?.sessioni),
      stato: s.stato, titolo: titolo(s), progetto: s.progetto ?? null, sintesi: s.sintesi ?? null, fase: fase(s),
      // lo stato con le parole e il colore della riga in colonna: la testata ripete questo (#7862)
      frase: fraseStato(s),
      sposto: this.faccio?.[chiave(s)] === "sposta" || Boolean(this.codaSposta?.[chiave(s)]),
      // la checklist della ripartenza ancora da mandare (17/11/2026): quante voci, per la testata, e
      // l'elenco intero per il blocco sovrapposto (checklist.js, parte ripartenza)
      checklist: s.ripartenza && !checklistMandata(s, shared("arturo.checklist.mandate")) ? vociRipartenza(s.ripartenza).length : 0,
      chiave: chiave(s), ripartenza: s.ripartenza && !checklistMandata(s, shared("arturo.checklist.mandate")) ? s.ripartenza : null,
      // già mandata: la checklist non la mostra più, il pannello Da fare la tiene piegata (listaui.js, #7778)
      mandata: checklistMandata(s, shared("arturo.checklist.mandate")) ? s.ripartenza : null } : null;
    // ogni secondo, anche con Volta dietro (#6711): uguale all'ultimo giro, niente lettura di shared. Della lista di
    // /inizio, fino a 300 voci, si confronta solo `quando`, che ogni scrittura cambia (#7136, come listaui.js)
    const j = JSON.stringify(v && { ...v, ripartenza: v.ripartenza?.quando ?? null, mandata: v.mandata?.quando ?? null });
    if (j === this.davantiScritto) return;
    this.davantiScritto = j;
    if (JSON.stringify(v) !== JSON.stringify(shared("arturo.volta.davanti") ?? null)) setShared("arturo.volta.davanti", v);
  }
}
Object.assign(Volta.prototype, congedo);
Object.assign(Volta.prototype, codasposta);
Object.assign(Volta.prototype, giudice);
Object.assign(Volta.prototype, vista);
Object.assign(Volta.prototype, repartiui);
