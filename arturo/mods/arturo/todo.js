// Il pannello "Da fare": i todo del progetto aperto, divisi per chi agisce e, dentro, per quando (fasce.js):
// in vista oggi e la settimana, "Più avanti" piegato in fondo al gruppo (#7626).
// "Lavoraci" su una riga: segna il todo in corso e lo dà alla sessione aperta del progetto, che lo
// affida a un subagente (testoTodo di coda-logica.js); senza sessione ne nasce una su quel todo. Finché è in
// corso la riga dice cosa fa Claude, e /fine lo chiude (#4994). "Scarta": il secondo clic scarta il todo senza
// chiedere il motivo. "Altro": chi lo fa, quando, fermo, nota, scarta col motivo (menu.js).
// Un clic sulla riga o sulla casella la sceglie, e non segna fatto (29/12/2026). Con una scelta, in fondo ci sono
// "Lavoraci", una sessione nuova su tutti i todo scelti con un obiettivo solo (testoObiettivo di coda-logica.js,
// 24/12/2026), e "Segna come fatti".
// "Aggiungi" in alto: un todo nuovo senza passare da Claude.
// Col Direttore aperto il pannello elenca i todo di tutti i progetti (TUTTI), e ogni riga dice il suo (#7699).
// In testa, se la sessione davanti ha una lista con voci di altri progetti, quelle voci (listaui.js, #7778).

import { div, svg } from "gpui-kit";
import { h_flex, v_flex, ScrollHandle } from "gpui-base";
import { theme, spaces, shared, setShared, notify, layout, run } from "herdr";
import { annota } from "./registro.js";
import { todo, todoDi, TUTTI, slug, spazioOvunque, progettoSpazio, PAROLE, titoloTodo } from "./dati.js";
import { ARTURO_MAX_MS } from "./config.js";
import { progettoTestata } from "./sessioni.js";
import { statoSpazio } from "./terminali.js";
import { apri, apriPiano, pianoDel, NASCITA_MAX } from "./aperture.js";
import { ICONA, capsula, colore, gesto, nonLetto, pericolo, pulsante } from "./comuni.js";
import { SPAZIO, MARGINE, RAGGIO, TESTO, PALLINO, ICONA_MISURA } from "./misure.js";
import { partenza } from "./partenza.js";
import { FASCE, POI_APERTE, IO_MAX, ALTRE, dividi, ordina, contoGruppo, riassunto } from "./fasce.js";
import { fatto, inizia, riprendi, scarta, ancoraFatti } from "./azioni.js";
import { codaMostrata } from "./tessere.js";
import { scopriScheda } from "./casa.js";
import { ListaDavanti } from "./listaui.js";
import { apriMenu, apriNuovo, scrivi } from "./menu.js";
import { toccoDoppio, GIUDICE_TOCCO_MS } from "./coda-logica.js";
import { lascia } from "./tetti.js";

const ORDINE = ["tu", "decidi", "io", "fermo"];
// La casella che sceglie un todo: un bersaglio da cliccare, più grande delle icone della scala.
const CASELLA = 18;
// Quanto resta "Aggiunto: …" in alto e il segno sulla riga nuova: la rilettura dell'elenco ne prende un paio.
const NUOVO_MS = 6000;
// Quanto dura al massimo lavoraSu: la scrittura del todo e il suo ritorno a da fare, l'attesa di una sessione che sta
// già nascendo, poi la nascita della sua. Mandare il testo a una sessione aperta dura meno.
const LAVORA_MAX = 2 * ARTURO_MAX_MS + 2 * NASCITA_MAX;
// Quanto dura al massimo pianoSu su `n` todo di un progetto: ognuno passa in corso e, se la sessione non nasce, torna
// da fare.
const pianoMax = (n) => 2 * n * ARTURO_MAX_MS + NASCITA_MAX;

// Claude parte su un todo del progetto (slug): prima il todo passa in corso, poi Claude parte. Lo usano Lavoraci e
// il menu "Chi lo fa", che passa dalla barra (#6981). Se il todo è cambiato nel frattempo (codice 2) Claude non
// parte: lavorerebbe sul todo sbagliato. Con la fonte giù parte lo stesso, e l'avviso lo dice. Un todo già in
// corso con la sessione aperta porta solo alla sessione: quella del piano, se il todo è di un piano ancora aperto. Se il
// todo non arriva a nessuna sessione torna da fare (#7829).
export async function lavoraSu(progetto, item) {
  const scelto = { id: item.id, titolo: item.titolo };
  const g = inizia(item);
  const piano = g ? null : await pianoDel(item.id);
  if (piano) return run(`arturo.volta-${piano}`);
  // la sessione viene davanti: le tessere di ⌘T o il Direttore la coprirebbero (#7822)
  if (!g) { scopriScheda(); return apri(progetto, spazioOvunque(progetto) ? undefined : scelto); }
  const r = await todo(g.argv);
  setShared("arturo.scritto", Date.now());
  if (!r.ok && r.codice === 2) {
    notify({ title: "Arturo non è partito", body: /cambiat|aspettavi/i.test(r.errore) ? "Questo todo è cambiato nel frattempo: ho riletto l'elenco, riprova." : r.errore, level: "warning" });
    return;
  }
  if (!r.ok) {
    annota("todo in corso", r.errore);
    notify({ title: "Arturo parte, ma il todo non risulta in corso", body: "Non sono riuscito a segnarlo. Il lavoro va avanti lo stesso.", level: "warning" });
  }
  // scritto: la riga mostrata lo sa prima della rilettura, e un clic in quell'attesa porta solo alla sessione
  else item.stato = "in corso";
  scopriScheda();
  const e = await apri(progetto, scelto);
  if (!r.ok || !e?.errore || e.id) return;
  if ((await todo(riprendi(item).argv)).ok) item.stato = "da fare";
  setShared("arturo.scritto", Date.now());
}

// Una sessione nuova con un piano sui todo scelti di un progetto (slug). Come Lavoraci, i todo passano in corso prima
// che Claude parta. Un todo che non si può segnare resta fuori e resta scelto: è cambiato, o la fonte è giù e la
// sessione, che riceve solo i numeri, non saprebbe leggerlo. Se la sessione non nasce i todo tornano da fare.
// Torna gli id partiti; gli errori li ha già detti un avviso.
export async function pianoSu(progetto, items) {
  const presi = [], segnati = [], fuori = [];
  for (const item of items) {
    const segna = inizia(item);
    const r = segna ? await todo(segna.argv) : { ok: true };
    if (!r.ok) { fuori.push(r); continue; }
    presi.push(item.id);
    if (segna) segnati.push(item);
  }
  if (fuori.length) {
    const cambiati = fuori.every((r) => r.codice === 2);
    if (!cambiati) annota("piano", fuori.find((r) => r.codice !== 2).errore);
    notify({ title: presi.length ? `Il piano parte senza ${fuori.length} todo` : "Il piano non è partito", level: "warning",
      body: cambiati ? "Sono cambiati nel frattempo: ho riletto l'elenco, riprova con quelli rimasti scelti." : "Non riesco a segnarli in corso: riprova fra poco con quelli rimasti scelti." });
  }
  let nata = null;
  if (presi.length) {
    nata = await apriPiano(progetto, presi);
    if (!nata?.ok && !nata?.id) for (const item of segnati) await todo(riprendi(item).argv);
  }
  setShared("arturo.scritto", Date.now());
  const partito = Boolean(nata?.ok || nata?.id);
  run(`arturo.piano-${partito ? "partito" : "fallito"}-${items.length}`);
  return partito ? presi : [];
}

export class Todo {
  init(_p, cx) {
    this.progetto = null;
    this.vista = null;
    this.errore = null;
    this.lista = new ListaDavanti(this);
    this.fuoco = cx.focus_handle();  // dove torna il fuoco quando si chiude la nota di una voce (listaui.js)
    this.piega();
    this.sopra = null;
    this.letto = null;
    this.fatti = new Set();
    this.scartati = new Set();  // scartati dalla riga, finché la rilettura non li toglie dall'elenco
    this.toccoS = null;         // il primo clic su Scarta, che aspetta il secondo
    this.partiti = {};          // i todo che Lavoraci sta dando a Claude: { numero: ora della partenza }
    this.sessione = null;
    this.scelte = {};           // per progetto (o TUTTI): { numero: titolo } dei todo scelti. Cambiando progetto restano
    this.segnati = null;        // { testo, quando }: cosa ha appena chiuso "Segna come fatti", scritto in alto per NUOVO_MS
    this.inPiano = null;        // il piano che sta nascendo: { da: ora della partenza, max: durata massima, id: i suoi todo }
    cx.timer.every(1500, (cx) => {
      const p = this.attivo();
      let lista = this.lista.giro(p === TUTTI);
      const letto = `${shared("arturo.letto")}:${shared("arturo.scritto")}`;
      if (p !== this.progetto || letto !== this.letto) { if (p !== this.progetto) this.piega(); this.progetto = p; this.letto = letto; lista = "leggi"; }
      if (lista === "leggi") this.carica(cx);
      else if (lista) cx.notify();
      // La riga di un todo in corso segue la sessione: lavora, aspetta te, chiusa.
      const sessione = p ? statoSpazio(spazioOvunque(p)) ?? "chiusa" : null;
      if (sessione !== this.sessione) { this.sessione = sessione; cx.notify(); }
      const nuovo = Boolean(this.nuovo() || this.chiusi());
      if (nuovo !== this.eraNuovo) { this.eraNuovo = nuovo; cx.notify(); }
    });
    this.progetto = this.attivo();
    this.lista.giro(this.progetto === TUTTI);
    this.carica(cx);
  }

  // Cosa è aperto all'avvio e a ogni cambio di progetto. `poi`: i "Più avanti" toccati dalla persona.
  piega() {
    this.aperti = { tu: true, decidi: true, io: false, fermo: false };
    this.poi = {};
    this.vista = null;  // mai i todo del progetto di prima sotto il nome di quello nuovo
    this.lista.svuota();
    this.limiti = {};   // quante voci mostra un gruppo, dopo "Mostra le altre"
    this.scorri = ScrollHandle.new();  // nuovo a ogni progetto: l'elenco riparte dall'alto
  }

  // Porta in vista una voce della lista appena aperta: in fondo all'elenco la nota nasceva sotto il piede.
  mostraRiga(n) { const i = this.lista.posti?.[n]; if (i !== undefined) this.scorri.scroll_to_item(i); }

  // Il todo appena scritto dalla finestrella Aggiungi (menu.js), finché si segnala.
  nuovo() {
    const n = shared("arturo.todo.nuovo");
    return n && Date.now() - n.quando < NUOVO_MS ? n : null;
  }

  // I todo appena chiusi dal piede, finché si dicono: nel pannello, perché un avviso copriva i pulsanti in basso.
  chiusi() { return this.segnati && Date.now() - this.segnati.quando < NUOVO_MS ? this.segnati.testo : null; }

  // Quanti ne conta la linguetta Da fare: quelli che qualcuno può fare adesso, senza i fermi. null prima della lettura.
  quanti() {
    if (!this.vista || this.errore) return null;
    return (this.vista.gruppi ?? []).filter((g) => g.tipo !== "fermo").flatMap((g) => g.todo ?? []).filter((x) => this.sceglibile(x)).length;
  }

  attivo() {
    if (codaMostrata(layout())) return TUTTI;
    const s = spaces().find((x) => x.active), suo = progettoSpazio(s);
    // Una sessione passata a un altro progetto può restare nella scheda di prima (vista.js): la testata dice il progetto
    // della sessione, e il pannello lo segue (#7885). La mappa si legge solo quando i due nomi non sono uguali.
    const davanti = s && !s.machine ? shared("arturo.volta.davanti") : null;
    if (!davanti?.progetto || slug(davanti.progetto) === suo) return suo;
    const noti = shared("arturo.progetti");
    const p = progettoTestata(s.name, davanti, noti)?.chiave;
    return !p || p === noti?.[suo]?.chiave ? suo : p;
  }

  carica(cx) {
    const p = this.progetto;
    const lista = this.lista.chi;
    if (!p) { this.vista = null; this.errore = null; cx.notify(); if (!lista) return; }
    cx.spawn(async (cx) => {
      const r = await todoDi(p);
      // i todo di tutti i progetti si leggono solo se la lista della sessione davanti ne ha uno che qui manca
      const servono = this.lista.mancano(r.json);
      const tutti = servono ? (await todoDi(TUTTI)).json ?? null : null;
      if (p !== this.progetto) return;
      if (lista === this.lista.chi) this.lista.prepara(r.json, tutti, !r.ok || (servono && !tutti));
      if (r.ok) { this.vista = r.json; this.errore = null; this.riguardaScelti(); this.fatti = ancoraFatti(this.fatti, r.json, tutti); this.scartati = ancoraFatti(this.scartati, r.json, tutti); }
      else { if (r.errore !== this.errore) annota("lettura todo", r.errore); this.errore = r.errore; }
      // un errore chiede alla barra di riscrivere arturo.letto al giro dopo, anche coi todo uguali (12/12/2026)
      if (!r.ok && !shared("arturo.todo.errore")) setShared("arturo.todo.errore", true);
      cx.notify();
    });
  }

  fatto(t, cx) {
    const detto = this.lista.mostra(t.id);  // lo dice la riga: l'avviso coprirebbe "Manda" (#8062)
    this.fatti.add(t.id);
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await todo(fatto(t).argv);
      // la barra rilegge i conti subito, come dopo ogni altro gesto del pannello
      setShared("arturo.scritto", Date.now());
      if (r.ok && !detto) notify({ title: "Fatto", body: t.titolo, level: "success", timeout: 4000 });
      else if (!r.ok) {
        this.fatti.delete(t.id);
        if (r.codice !== 2) annota("todo fatto", r.errore);
        notify({ title: r.codice === 2 ? "Questo todo è cambiato nel frattempo" : "Non sono riuscito a segnarlo", body: r.codice === 2 ? "Ho riletto l'elenco: riprova." : "Il todo è ancora da fare: riprova fra poco.", level: "warning" });
      }
      this.carica(cx);
    });
  }

  // "Segna come fatti", dal piede: i todo scelti, uno dopo l'altro. Quanti sono fatti si
  // legge in alto nel pannello. Chi non si segna torna da fare e resta scelto, con un avviso solo.
  segnaFatti(cx) {
    const items = [...this.daPianificare().values()].flat();
    if (this.pianifico || !items.length) return;
    const scelti = this.scelti;
    for (const x of items) this.fatti.add(x.id);
    cx.notify();
    cx.spawn(async (cx) => {
      const no = [];
      for (const x of items) {
        const r = await todo(fatto(x).argv);
        if (r.ok) scelti.delete(x.id);
        else { this.fatti.delete(x.id); no.push(r); }
      }
      setShared("arturo.scritto", Date.now());
      const si = items.length - no.length;
      if (!no.length) this.segnati = { testo: si === 1 ? `Fatto: ${titoloTodo(items[0].titolo)}` : `Fatti ${si} todo`, quando: Date.now() };
      else {
        const guasto = no.find((r) => r.codice !== 2);
        if (guasto) annota("todo fatti", guasto.errore);
        notify({ title: si ? `Fatti ${si} todo, ${no.length} no` : items.length === 1 ? "Non sono riuscito a segnarlo" : "Non sono riuscito a segnarli", level: "warning",
          body: guasto ? "Quelli rimasti scelti sono ancora da fare: riprova fra poco." : "Sono cambiati nel frattempo: ho riletto l'elenco, riprova." });
      }
      this.carica(cx);
    });
  }

  // Scarta dalla riga: il primo clic chiede "Sì, scarta", il secondo entro due secondi scarta. Un clic solo
  // sbagliato, accanto a Lavoraci, toglierebbe il todo dall'elenco.
  scarta(item, cx) {
    if (this.scartati.has(item.id)) return;
    const tt = toccoDoppio(this.toccoS, item.id);
    this.toccoS = tt.prima;
    cx.notify();
    if (!tt.fai) { cx.timer.after(GIUDICE_TOCCO_MS + 100, (cx) => cx.notify()); return; }
    const detto = this.lista.mostra(item.id) ? () => {} : null;
    this.scartati.add(item.id);
    const g = scarta(item);
    cx.spawn(async (cx) => {
      if (!(await scrivi(g.argv, g.esito, item.titolo, null, detto))) this.scartati.delete(item.id);
      this.carica(cx);
    });
  }

  // Vero fra il primo e il secondo clic su Scarta di questo todo.
  daConfermare(item) {
    return this.toccoS?.chiave === item.id && Date.now() - this.toccoS.ora <= GIUDICE_TOCCO_MS;
  }

  // Il piano sta nascendo: le scelte sono ferme. Scade da solo, come `partiti`: un'interruzione salta il finally (#7296).
  get pianifico() { return Boolean(this.inPiano) && Date.now() - this.inPiano.da < this.inPiano.max; }

  // Un todo che Lavoraci o un piano sta dando a Claude: un altro clic lo darebbe due volte.
  inViaggio(id) { return Date.now() - (this.partiti[id] ?? 0) < LAVORA_MAX || (this.pianifico && this.inPiano.id.has(id)); }

  // Lavoraci: il pannello si rilegge alla fine, anche quando Claude non è partito. Finché il todo è in viaggio un
  // altro clic non fa niente: un doppio clic lo mandava due volte alla sessione (24/12/2026, #6981). Una consegna che
  // non torna mai (un'interruzione salta il finally, #7296) blocca il todo solo fino a LAVORA_MAX.
  lavoraci(item, cx) {
    if (this.inViaggio(item.id)) return;
    const ora = this.partiti[item.id] = Date.now();
    const progetto = this.progettoDi(item);
    cx.spawn(async (cx) => {
      try { await lavoraSu(progetto, item); } finally { lascia(this, "partiti", ora, item.id); }
      this.carica(cx);
    });
  }

  get scelti() { return (this.scelte[this.progetto] ??= new Map()); }

  // Un numero può passare a un altro todo, anche di un altro progetto (due computer senza rete, #7885): la scelta vale
  // per il todo che la persona ha letto, e se non è più quello si toglie.
  riguardaScelti() {
    const scelti = this.scelti;
    const cambiati = (this.vista?.gruppi ?? []).flatMap((g) => g.todo ?? []).filter((x) => scelti.has(x.id) && scelti.get(x.id) !== x.titolo);
    for (const x of cambiati) scelti.delete(x.id);
    if (cambiati.length === 1) notify({ title: "Ho tolto un todo dai tuoi scelti", body: "È cambiato nel frattempo: guarda l'elenco prima di sceglierlo di nuovo.", level: "warning" });
    else if (cambiati.length) notify({ title: `Ho tolto ${cambiati.length} todo dai tuoi scelti`, body: "Sono cambiati nel frattempo: guarda l'elenco prima di sceglierli di nuovo.", level: "warning" });
  }

  // Anche un todo in corso si sceglie: spesso lo è da ieri, e se ci lavora un'altra sessione il piano lo lascia a lei.
  sceglibile(item) { return !this.fatti.has(item.id) && !this.scartati.has(item.id); }

  scelto(item) { return this.scelti.has(item.id) && this.sceglibile(item); }

  scegli(item, cx) {
    if (this.pianifico || !this.sceglibile(item)) return;
    if (!this.scelti.delete(item.id)) this.scelti.set(item.id, item.titolo);
    cx.notify();
  }

  // I todo scelti che ci sono ancora, divisi per progetto (slug), nell'ordine dell'elenco.
  daPianificare() {
    const out = new Map();
    if (this.errore || !this.scelti.size) return out;
    for (const tipo of ORDINE) for (const g of this.vista?.gruppi ?? []) if (g.tipo === tipo) for (const x of g.todo ?? []) {
      if (!this.scelto(x)) continue;
      const p = this.progettoDi(x);
      out.set(p, [...(out.get(p) ?? []), x]);
    }
    return out;
  }

  // Una sessione per progetto, una dopo l'altra: su una macchina ne nasce una alla volta.
  piano(cx) {
    const gruppi = this.daPianificare();
    if (this.pianifico || !gruppi.size) return;
    const scelti = this.scelti;
    const liste = [...gruppi.values()];
    const mio = this.inPiano = { da: Date.now(), max: liste.reduce((ms, l) => ms + pianoMax(l.length), 0), id: new Set(liste.flat().map((x) => x.id)) };
    cx.notify();
    cx.spawn(async (cx) => {
      try {
        for (const [p, items] of gruppi) {
          for (const id of await pianoSu(p, items)) {
            scelti.delete(id);
            items.find((x) => x.id === id).stato = "in corso";
          }
        }
      } finally {
        if (this.inPiano === mio) this.inPiano = null;
        this.carica(cx);
      }
    });
  }

  // Il piede con la scelta, fuori dallo scorrimento: c'è solo con un todo scelto. Il pulsante sta sotto il testo, perché
  // il pannello è stretto.
  piedeScelta(t) {
    const gruppi = this.daPianificare();
    const quanti = [...gruppi.values()].reduce((n, l) => n + l.length, 0);
    if (!quanti && !this.pianifico) return null;
    const avviso = this.pianifico ? "Segno i todo in corso e apro la sessione…"
      : `${quanti === 1 ? "1 scelto" : `${quanti} scelti`}. Con Lavoraci ${gruppi.size > 1 ? `nascono ${gruppi.size} sessioni, una per progetto: ognuna` : "nasce una sessione che"} scrive il piano e lavora finché ${quanti === 1 ? "il todo è fatto o aspetta" : "ogni todo è fatto o aspetta"} te.`;
    return v_flex().id("scelta-piede").flex_none().px(MARGINE + SPAZIO.m).py(SPAZIO.m + 2).gap(SPAZIO.m).border_t(1).border_color(t.border)
      .child(div().id("scelta-avviso").whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(avviso))
      .when(!this.pianifico, (el) => el.child(h_flex().gap(SPAZIO.s).items_center()
        .child(pulsante("scelta-piano", null, "Lavoraci", (_e, cx) => this.piano(cx), true, "piccolo"))
        .child(pulsante("scelta-fatti", null, quanti === 1 ? "Segna come fatto" : "Segna come fatti", (_e, cx) => this.segnaFatti(cx), false, "piccolo"))
        .child(gesto(t, "scelta-togli", "Togli", (_e, cx) => { this.scelti.clear(); cx.notify(); }))));
  }

  // La linea d'accento di un todo scelto, come nella riga della sessione scelta (vista.js).
  segnoScelto(t, item) {
    return div().id(`tb-${item.id}`).absolute().left(2).top(SPAZIO.m).bottom(SPAZIO.m).w(3).rounded_full().bg(t.accent);
  }

  // Lo spazio del progetto, letto una volta per disegno da render(): spazioOvunque() copia arturo.progetti
  // (decine di KB) a ogni chiamata, e lavoro() e parola() lo chiedevano per ogni riga (#7033).
  qui() {
    return this.spazioDisegno !== undefined ? this.spazioDisegno : spazioOvunque(this.progetto);
  }

  // Un todo che può essere di un altro progetto: nel Direttore, o nella lista della sessione davanti (listaui.js).
  altrove(item) {
    return this.progetto === TUTTI || this.lista.todi.has(item.id);
  }

  nomeProgetto(item) {
    return this.noti?.[this.progettoDi(item)]?.titolo ?? item.progetto;
  }

  // Il progetto di un todo: quello aperto, o altrove quello del nome che porta nella fonte.
  progettoDi(item) {
    if (!this.altrove(item)) return this.progetto;
    return this.perNome?.get(item.progetto) ?? slug(item.progetto);
  }

  // Cosa fa Claude su un todo in corso: lo dice la sessione del progetto, se è aperta. Frasi e pulsanti corti: sotto il
  // puntatore la capsula sta sulla stessa riga, e con parole più lunghe le copriva (#7833).
  lavoro(item) {
    if (item.stato !== "in corso") return null;
    const s = this.spazioDi(item);
    if (!s) return { testo: "Sessione chiusa", colore: "muted" };
    return statoSpazio(s) === "blocked" ? { testo: "Arturo ti aspetta", colore: "blocked" } : { testo: "Arturo ci lavora", colore: "working" };
  }

  spazioDi(item) {
    return this.altrove(item) ? spazioOvunque(this.progettoDi(item), this.noti) : this.qui();
  }

  // Il pulsante della riga e della scheda in cima: "Vai" alla sessione che ci lavora già, "Riapri" se è chiusa.
  parola(item) {
    return item.stato !== "in corso" ? "Lavoraci" : this.spazioDi(item) ? "Vai" : "Riapri";
  }

  riga(t, item) {
    const sopra = this.sopra === item.id;
    const fatto = this.fatti.has(item.id);
    const via = this.scartati.has(item.id);
    const scelto = this.scelto(item);
    const scaduto = typeof item.giorni === "number" && item.giorni < 0;
    const quando = item.scadenza_testo ? `${item.scadenza_testo}${scaduto && item.quando === "più avanti" ? " · era rimandato" : ""}` : "";
    const lavoro = this.lavoro(item);
    const nuovo = this.appena?.titolo === item.titolo;
    return h_flex().id(`t-${item.id}`).relative().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.m).gap(SPAZIO.m + 2).items_start().rounded(RAGGIO.riga)
      .on_hover((h, cx) => { this.sopra = h ? item.id : this.sopra === item.id ? null : this.sopra; cx.notify(); })
      .on_click((_e, cx) => this.scegli(item, cx))
      .when(this.sceglibile(item), (el) => el.cursor_pointer())
      .when(scelto || sopra || nuovo, (el) => el.bg(scelto || nuovo ? t.selected : t.hover))
      .when(scelto, (el) => el.child(this.segnoScelto(t, item)))
      .child(this.casella(t, item))
      .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs + 1)
        .child(div().id(`tt-${item.id}`).whitespace_normal().text_size(TESTO.corpo).text_color(fatto || via ? t.dim : t.foreground).child(titoloTodo(item.titolo)))
        .when(this.progetto === TUTTI, (el) => el.child(div().id(`tp-${item.id}`).truncate().text_size(TESTO.etichetta).text_color(t.muted)
          .child(this.nomeProgetto(item))))
        .when(Boolean(lavoro), (el) => el.child(this.segnoLavoro(t, `tl-${item.id}`, lavoro)))
        .when(Boolean(quando), (el) => el.child(div().id(`tq-${item.id}`).text_size(TESTO.etichetta).text_color(scaduto ? t.blocked : t.muted).child(quando))))
      // Lavoraci, Scarta e Altro stanno sopra la riga, in basso a destra: accanto al titolo lo stringevano, e la riga
      // cambiava altezza sotto il puntatore (#7626). In un riquadro solo dal 22/12/2026 (capsula di comuni.js).
      .when(sopra && !fatto && !via, (el) => el.child(capsula(t, `tg-${item.id}`).bottom(SPAZIO.xs).right(SPAZIO.xs)
        .child(gesto(t, `l-${item.id}`, this.parola(item), (_e, cx) => this.lavoraci(item, cx), t.accent))
        .children(this.altri(t, item))));
  }

  segnoLavoro(t, id, lavoro) {
    return h_flex().id(id).gap(SPAZIO.s + 2).items_center()
      .child(div().size(PALLINO).flex_none().rounded_full().bg(colore(t, lavoro.colore)))
      .child(div().id(`tl-testo-${id}`).text_size(TESTO.etichetta).text_color(colore(t, lavoro.colore)).child(lavoro.testo));
  }

  // La casella di un todo dice se è scelto, e non segna fatto (29/12/2026): "Segna come fatti" sta nel piede. Il
  // clic lo prende la riga, o la carta in cima. È di 18 px, fuori dalla scala delle icone: è un bersaglio, non un segno.
  casella(t, item) {
    const fatto = this.fatti.has(item.id);
    const scelto = this.scelto(item);
    return div().id(`c-${item.id}`).mt(1).size(CASELLA).flex_none().rounded(RAGGIO.controllo - 1).border_1().cursor_pointer()
      .border_color(fatto ? t.done : scelto ? t.accent : t.input).when(fatto || scelto, (el) => el.bg(fatto ? t.done : t.accent))
      .flex().items_center().justify_center()
      .when(!fatto, (el) => el.hover((s) => s.border_color(t.accent)))
      .when(fatto || scelto, (el) => el.child(svg(ICONA("check")).size(CASELLA - 5).text_color(fatto ? t.background : t.accent_foreground)));
  }

  // Scarta e Altro, nella capsula di una riga e nella carta in cima.
  altri(t, item) {
    const conferma = this.daConfermare(item);
    return [gesto(t, `tx-${item.id}`, conferma ? "Sì, scarta" : "Scarta", (_e, cx) => this.scarta(item, cx), conferma ? pericolo(t) : null),
      gesto(t, `m-${item.id}`, "Altro", () => apriMenu(item, this.progettoDi(item)))];
  }

  // Una riga di solo testo che apre o chiude delle voci: "Più avanti · 19" e "Mostra le altre 64".
  piegata(t, id, testo, azione, freccia = null) {
    return h_flex().id(id).mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).cursor_pointer()
      .hover((s) => s.bg(t.hover))
      .on_click((_e, cx) => { azione(); cx.notify(); })
      .child(div().flex_1().text_size(TESTO.etichetta).text_color(t.muted).child(testo))
      .when(Boolean(freccia), (el) => el.child(svg(ICONA(freccia)).size(ICONA_MISURA.piccola).text_color(t.dim)));
  }

  // Le voci di un gruppo aperto: le fasce in vista col loro titolo, poi "Più avanti". I fermi aspettano
  // qualcosa, non un giorno: restano un elenco solo.
  voci(t, tipo, lista) {
    const tutti = this.progetto === TUTTI;
    const max = this.limiti[tipo] ?? (tutti || tipo === "io" ? IO_MAX : Infinity);
    const altre = (id, n, vale) => this.piegata(t, id, tutti && n > ALTRE ? `Mostra altre ${ALTRE} di ${n}` : n === 1 ? "Mostra l'altra" : `Mostra le altre ${n}`,
      () => { this.limiti[vale] = tutti ? (this.limiti[vale] ?? IO_MAX) + ALTRE : Infinity; });
    if (tipo === "fermo") {
      const l = ordina(lista);
      return [...l.slice(0, max).map((x) => this.riga(t, x)), ...(l.length > max ? [altre("ta-fermo", l.length - max, tipo)] : [])];
    }
    const d = dividi(lista);
    const out = [];
    let posti = max;
    let nascoste = 0;
    for (const [f, nome] of FASCE) {
      const qui = d[f].slice(0, posti);
      posti -= qui.length;
      nascoste += d[f].length - qui.length;
      if (!qui.length) continue;
      out.push(div().id(`tf-${tipo}-${f}`).mx(MARGINE).px(SPAZIO.m).pt(SPAZIO.s).text_size(TESTO.nota).font_semibold()
        .text_color(f === "ritardo" ? t.blocked : t.dim).child(nome));
      for (const x of qui) out.push(this.riga(t, x));
    }
    if (nascoste) out.push(altre(`ta-${tipo}`, nascoste, tipo));
    if (d.poi.length) {
      const aperto = this.poi[tipo] ?? d.poi.length <= POI_APERTE;
      out.push(this.piegata(t, `tp-${tipo}`, `Più avanti · ${d.poi.length}`, () => { this.poi[tipo] = !aperto; }, aperto ? "chevron-down" : "chevron-right"));
      const quante = tutti ? this.limiti[`poi-${tipo}`] ?? IO_MAX : Infinity;
      if (aperto) for (const x of d.poi.slice(0, quante)) out.push(this.riga(t, x));
      if (aperto && d.poi.length > quante) out.push(altre(`tap-${tipo}`, d.poi.length - quante, `poi-${tipo}`));
    }
    return out;
  }

  gruppo(t, tipo, lista) {
    const aperto = this.aperti[tipo];
    const conto = tipo === "fermo" ? String(lista.length) : contoGruppo(lista, this.fatti, aperto);
    // a gruppo chiuso restano le voci in corso: un todo appena dato a Claude non sparisce dal pannello
    const inCorso = aperto ? [] : lista.filter((x) => x.stato === "in corso");
    // l'intestazione di un gruppo come quella dei gruppi della colonna (volta.js): stesso bordo, stesso raggio
    return v_flex().gap(SPAZIO.xs)
      .child(h_flex().id(`g-${tipo}`).mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).cursor_pointer()
        .hover((s) => s.bg(t.hover))
        .on_click((_e, cx) => { this.aperti[tipo] = !aperto; cx.notify(); })
        .child(div().id(`gt-${tipo}`).flex_1().text_size(TESTO.corpo).font_semibold().text_color(tipo === "tu" ? t.blocked : t.foreground).child(PAROLE[tipo]))
        .child(div().id(`gn-${tipo}`).text_size(TESTO.etichetta).text_color(t.muted).child(conto))
        .child(svg(ICONA(aperto ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).text_color(t.dim)))
      .when(aperto, (el) => el.children(this.voci(t, tipo, lista)))
      .when(inCorso.length > 0, (el) => el.children(ordina(inCorso).map((x) => this.riga(t, x))));
  }

  // In cima: il todo da cui ripartire, col motivo e Lavoraci sempre visibile. Sta solo qui: l'elenco sotto non lo
  // ripete, e i passi che seguono sono le sue righe (22/12/2026).
  partenza(t, p) {
    if (!p) return null;
    const { todo: item, motivo } = p;
    const lavoro = this.lavoro(item);
    // il testo della carta parte dallo stesso bordo delle righe (MARGINE + SPAZIO.m); Lavoraci è l'unico pulsante
    // forte del pannello, con Manda quando si sceglie dalla lista della sessione (listaui.js)
    const scelto = this.scelto(item);
    return v_flex().id("partenza").relative().px(SPAZIO.m).py(SPAZIO.l).gap(SPAZIO.m).rounded(RAGGIO.riquadro).border_1().border_color(t.border)
      .on_click((_e, cx) => this.scegli(item, cx))
      .when(this.sceglibile(item), (el) => el.cursor_pointer())
      .when(scelto, (el) => el.bg(t.selected).child(this.segnoScelto(t, item)))
      .child(div().id("partenza-titolo").text_size(TESTO.etichetta).font_semibold().text_color(t.muted).child("Da dove partire"))
      .child(h_flex().gap(SPAZIO.m + 2).items_start()
        .child(this.casella(t, item))
        .child(div().id("partenza-todo").flex_1().min_w(0).whitespace_normal().text_size(TESTO.riga).text_color(t.foreground).child(titoloTodo(item.titolo))))
      .when(Boolean(motivo) && !lavoro, (el) => el.child(div().id("partenza-motivo").whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(motivo)))
      .when(Boolean(lavoro), (el) => el.child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(colore(t, lavoro.colore)).child(lavoro.testo)))
      .child(h_flex().gap(SPAZIO.s).items_center()
        .child(pulsante("partenza-lavoraci", null, this.parola(item), (_e, cx) => this.lavoraci(item, cx), true, "piccolo"))
        .children(this.altri(t, item)));
  }

  vuoto(t, testo) {
    return div().id("todo-vuoto").px(MARGINE + SPAZIO.m).py(SPAZIO.m + 2).whitespace_normal().text_size(TESTO.corpo).text_color(t.muted).child(testo);
  }

  // `sotto`: vero quando il pannello ha le linguette (schedaui.js), che portano già il nome e la cornice.
  render(_cx, sotto = false) {
    const t = theme();
    this.appena = this.nuovo();
    const progetti = this.progetto || this.lista.fuori ? shared("arturo.progetti") : null;
    this.spazioDisegno = this.progetto ? spazioOvunque(this.progetto, progetti) ?? null : null;
    const tutti = this.progetto === TUTTI;
    this.noti = progetti;
    if (tutti || this.lista.fuori) {
      this.perNome = new Map();
      for (const v of Object.values(progetti ?? {})) for (const n of v.nomi ?? [v.nome]) if (!this.perNome.has(n)) this.perNome.set(n, v.chiave);
    }
    const info = tutti ? { titolo: "Tutti i progetti" } : progetti?.[this.progetto];
    // da dove partire vale per un progetto: con tutti insieme non c'è un primo todo
    const primo = this.vista && !this.errore && !tutti ? partenza(this.vista, new Set([...this.fatti, ...this.scartati])) : null;
    const cima = this.partenza(t, primo);
    const perTe = this.vista && !this.errore ? riassunto(this.vista, this.fatti) : null;
    const lista = this.lista.gruppo(t);
    const piede = lista ? this.lista.piede(t) : null;
    const scelta = this.piedeScelta(t);
    let corpo;
    if (!this.progetto) corpo = lista ? null : this.vuoto(t, "Apri un progetto: qui vedi cosa c'è da fare e chi lo fa.");
    else if (this.errore) corpo = div().id("todo-errore").px(MARGINE + SPAZIO.m).py(SPAZIO.m + 2)
      .child(nonLetto(t, "todo-riprova", "Non riesco a leggere i todo adesso.", (_e, cx) => { this.errore = null; cx.notify(); this.carica(cx); }, this.errore));
    else if (!this.vista) corpo = this.vuoto(t, "Leggo i todo…");
    else {
      const gruppi = ORDINE.map((tipo) => [tipo, (this.vista.gruppi ?? []).find((g) => g.tipo === tipo)?.todo?.filter((x) => x.id !== primo?.todo.id) ?? []]).filter(([, l]) => l.length);
      corpo = gruppi.length
        ? v_flex().gap(SPAZIO.m).children(gruppi.map(([tipo, l]) => this.gruppo(t, tipo, l)))
        : cima || lista ? null : this.vuoto(t, "Niente da fare qui. Quando tu o Arturo aggiungete un todo, compare in questo pannello.");
    }
    // Il pannello ha il raggio del riquadro della sessione (radius 10 in layouts/arturo.json); titolo,
    // carta in cima, gruppi e righe partono tutti da MARGINE + SPAZIO.m, come nella colonna di sinistra.
    return v_flex().size_full().when(!sotto, (el) => el.bg(t.chrome).rounded(RAGGIO.riquadro).border_1().border_color(t.border))
      .child(v_flex().pl(MARGINE + SPAZIO.m).pr(MARGINE).pt(SPAZIO.l).pb(SPAZIO.m + 2).gap(SPAZIO.xs)
        .child(h_flex().items_center().gap(SPAZIO.m)
          .child(sotto ? div().id("todo-titolo").flex_1().text_size(TESTO.corpo).text_color(t.muted).child("I todo di questo progetto")
            : div().id("todo-titolo").flex_1().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child("Da fare"))
          .when(Boolean(this.progetto) && !tutti && !this.errore, (el) => el.child(pulsante("todo-aggiungi", "plus", "Aggiungi",
            () => apriNuovo(info?.nome ?? this.progetto, info?.titolo), false, "piccolo"))))
        .when(Boolean(this.appena), (el) => el.child(div().id("todo-nuovo").pt(SPAZIO.s).truncate().text_size(TESTO.etichetta).text_color(t.done).child(`Aggiunto: ${titoloTodo(this.appena.titolo)}`)))
        .when(Boolean(this.chiusi()), (el) => el.child(div().id("todo-chiusi").pt(SPAZIO.s).truncate().text_size(TESTO.etichetta).text_color(t.done).child(this.chiusi())))
        .when(Boolean(this.progetto), (el) => {
          // il nome del progetto lo dice già la testata: qui si scrive solo "Tutti i progetti" (22/12/2026)
          return el.when(tutti, (e) => e.child(div().id("todo-tutti").truncate().text_size(TESTO.etichetta).text_color(t.foreground).child(info.titolo)))
            .when(Boolean(info?.riga), (e) => e.child(div().id("todo-riga").pt(SPAZIO.s).whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(info.riga)))
            .when(Boolean(perTe), (e) => e.child(div().id("todo-conto").pt(SPAZIO.s).whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(perTe)));
        }))
      // Uno scorrimento per progetto: cambiando progetto l'elenco riparte dall'alto.
      .child(v_flex().id(`todo-elenco-${this.progetto ?? ""}`).flex_1().min_h(0).overflow_y_scrollbar().track_scroll(this.scorri).pb(SPAZIO.l)
        // primi figli diretti dell'elenco: mostraRiga conta su questo
        .when(Boolean(lista), (el) => el.children(lista))
        // la carta scorre con l'elenco: ferma in cima, su una finestra bassa lasciava poche righe (#7626)
        .when(Boolean(cima), (el) => el.child(div().px(MARGINE).pb(SPAZIO.m).child(cima)))
        .when(Boolean(corpo), (el) => el.child(corpo)))
      .when(Boolean(piede), (el) => el.child(piede))
      .when(Boolean(scelta), (el) => el.child(scelta));
  }
}
