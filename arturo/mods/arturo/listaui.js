// La lista della sessione davanti, in testa al pannello Da fare (#7778, 23/12/2026): un gruppo che si piega, col titolo
// della lista e le voci che il progetto aperto non mostra (lista.js). Un clic sulla riga la sceglie e la apre sul posto:
// il perché, una nota e i gesti (#8062, 31/12/2026). "Manda", in fondo al pannello, porta alla sessione i numeri scelti, le
// note e la nota generale, come la checklist (testoChecklist, consegna di checklist.js). "Fai ora" manda subito una voce
// sola (faiora.js). Fatto, Scarta e Altro agiscono sul todo della voce, nel suo progetto: sono i gesti del pannello
// (todo.js). Una voce senza todo si può scegliere, annotare e mandare.
// Le righe non si muovono (31/12/2026: "cambia in tempo reale"): una voce chiusa altrove, o già mandata, resta al suo
// posto e lo dice nella riga di stato, che c'è sempre e ha un'altezza sola.

import { div, svg } from "gpui-kit";
import { h_flex, v_flex, InputState, Input } from "gpui-base";
import { shared, setShared, run, layout } from "herdr";
import { ICONA, capsula, gesto, pulsante } from "./comuni.js";
import { SPAZIO, MARGINE, RAGGIO, TESTO, PULSANTE, ICONA_MISURA, colonnaNumero } from "./misure.js";
import { testoChecklist, TESTO_CHECKLIST_MAX } from "./sessioni.js";
import { comandoRiga } from "./coda-logica.js";
import { tettoDi } from "./tetti.js";
import { consegna, idLista, ricordaTodi } from "./checklist.js";
import { alle, bozzaInViaggio, esitoPartita, inViaggio, OCCUPATA, parteFaiOra, statoFaiOra } from "./faiora.js";
import { listaFuori, mancano } from "./lista.js";
import { TUTTI } from "./dati.js";
import { codaMostrata, nodoLayout } from "./tessere.js";

// Il numero della voce: un bersaglio come la casella di un todo (todo.js), ma tondo e col numero, perché sceglie e non
// segna fatto. Largo quanto il numero più lungo della lista (colonnaNumero).
const NUMERO = { alto: 20, largo: 26, aria: 8 };
const STATO = 18;          // la riga di stato, alta uguale anche vuota
const FUOCO_MS = 60;       // il campo di una riga appena aperta esiste dal disegno dopo
const SEGUI_MS = 500;      // ogni quanto si guarda com'è andato un invio: il timer del pannello lo diceva tardi
const STATI_MS = 2 * 24 * 3600 * 1000;  // dopo due giorni una lista non più guardata si dimentica, se non ha niente di scritto
const AVVISO_MAX = 120;    // quanto si vede, nel piede, del messaggio che parte

const ferma = (el) => el.on_mouse_down("left", (_e, cx) => cx.stop_propagation());
const corto = (x) => (x.length > AVVISO_MAX ? `${x.slice(0, AVVISO_MAX).trimEnd()}…` : x);

// Vero se adesso la persona vede la lista della sessione `sid`, aperta: solo allora l'esito di un invio basta scriverlo lì
// (#8067). Lo chiede la barra quando il messaggio arriva, anche mezzo minuto dopo il clic.
export function listaInVista(sid) {
  const lay = layout();
  return shared("arturo.volta.davanti")?.sessionId === sid && shared("arturo.lista.aperta") === sid
    && !codaMostrata(lay) && !nodoLayout(lay, "pannello")?.hidden && !shared("arturo.scheda.aperte")?.[sid]?.davanti;
}

export class ListaDavanti {
  constructor(pannello) {
    this.pannello = pannello;  // il Todo che la disegna: suoi i gesti, i segni e i nomi dei progetti
    this.s = null;             // { chiave, sessionId, ripartenza } della sessione davanti, se ha una lista
    this.chi = null;           // sessione e lista: quando cambia, il pannello rilegge
    this.svuota();
    this.stati = {};           // per lista (nuovo()). Cambiando scheda scelte, note e righe aperte restano
  }

  // `fuori`: le voci da mostrare (listaFuori). `todi`: i numeri dei loro todo, che il pannello chiede per ogni riga.
  svuota() { this.fuori = null; this.todi = new Set(); }

  // Quale lista è a schermo, aperta: la legge listaInVista.
  segnaAperta() {
    const sid = this.fuori && this.stato.aperta ? this.s.sessionId : null;
    if ((shared("arturo.lista.aperta") ?? null) !== sid) setShared("arturo.lista.aperta", sid);
  }

  // Le liste che la persona non guarda da STATI_MS escono, salvo quelle con una nota o con un invio di cui non si sa ancora.
  dimentica(chi) {
    const ora = Date.now();
    if (this.stati[this.chi]) this.stati[this.chi].vista = ora;
    for (const [k, x] of Object.entries(this.stati)) {
      const suo = x.mando || x.partita || [x.generale, ...Object.values(x.campi)].some((c) => (c.value() ?? "").trim());
      if (k !== chi && !suo && ora - x.vista > STATI_MS) delete this.stati[k];
    }
  }

  // Dal timer del pannello. `ferma`: nel Direttore la sessione non è davanti. Torna "leggi" se la lista è un'altra,
  // "disegna" se è cambiato solo il suo stato, null se niente.
  giro(ferma) {
    const d = ferma ? null : shared("arturo.volta.davanti");
    const r = d?.sessionId && d.chiave ? d.ripartenza ?? d.mandata ?? null : null;
    const chi = r ? `${d.sessionId}|${r.quando}` : null;
    if (chi !== this.chi) {
      this.dimentica(chi);
      this.svuota();
      Object.assign(this, { chi, s: r ? { chiave: d.chiave, sessionId: d.sessionId, ripartenza: r } : null });
      // Una lista già mandata la prima volta che si vede sta piegata. Poi aperta e chiusa le decide la persona: piegarla
      // dopo "Manda" toglieva le righe da sotto il puntatore.
      if (r) this.stato.aperta ??= Boolean(d.ripartenza);
      this.segnaAperta();
      return "leggi";
    }
    const mandata = this.esito(), ora = this.esitoOra();
    return mandata || ora ? "disegna" : null;
  }

  // I campi nascono qui, dal timer, e in premi(), da un clic: Herdr vieta di crearli mentre disegna.
  nuovo() {
    const x = { scelte: new Set(), aperte: new Set(), aperta: null, mando: null, errore: null,
      vista: Date.now(),   // l'ultima volta davanti (dimentica)
      mandata: null,  // quando è arrivato l'ultimo "Manda": lo dice il piede, che con la sola nota generale nessuna riga può
      campi: {},      // il campo nota di ogni riga aperta almeno una volta
      viste: {},      // per progetto aperto: i numeri già mostrati, che non spariscono più
      todi: {},       // l'ultimo todo letto di ogni voce: una riga chiusa altrove dice ancora il suo progetto
      chiuse: {},     // come si è chiusa una voce il cui todo non è più aperto
      mandate: {},    // quando è partita ogni voce mandata con "Manda"
      dette: {},      // la nota arrivata alla sessione: resta sotto la riga, che così non cambia altezza
      parte: null,    // cosa sta portando "Manda": { scelte, generale }
      partita: null };  // la voce mandata da qui con "Fai ora": { n, quando, nota }, finché non si sa com'è andata
    x.generale = this.campo("Una nota per tutta la lista", (cx) => this.manda(cx));
    return x;
  }

  get stato() { return (this.stati[this.chi] ??= this.nuovo()); }

  campo(frase, invio) {
    const c = InputState.new({ placeholder: frase });
    c.on("change", (_e, cx) => cx.notify());
    c.on("submit", (_e, cx) => invio(cx));
    return c;
  }

  voci() { return this.fuori?.filoni.flatMap((f) => f.voci) ?? []; }
  nota(n) { return (this.stato.campi[n]?.value() ?? "").trim(); }

  // Le voci con qualcosa della persona, o in viaggio: non escono dall'elenco cambiando progetto, o "Manda" le perderebbe.
  tenute() {
    const x = this.stato;
    return [...x.scelte, ...Object.keys(x.campi).map(Number).filter((n) => this.nota(n)), ...Object.keys(x.parte?.scelte ?? {}).map(Number), ...(x.partita ? [x.partita.n] : [])];
  }

  mancano(vista) { return Boolean(this.s) && mancano(this.s.ripartenza, vista); }

  // `caduta`: una lettura non è riuscita. L'elenco mostrato resta: da una lettura a metà una voce sembrerebbe chiusa.
  // Gira prima di ancoraFatti (todo.js): dopo, non si sa più se una voce chiusa l'ha chiusa la persona da qui.
  prepara(vista, tutti, caduta = false) {
    if (!this.s) return this.svuota();
    if (caduta && this.fuori) return;
    const x = this.stato, p = this.pannello, rip = this.s.ripartenza, dove = p.progetto ?? "";
    this.fuori = listaFuori(rip, vista, tutti, ricordaTodi(rip, vista, tutti), new Set([...(x.viste[dove] ?? []), ...this.tenute()]));
    this.todi = new Set();
    for (const v of this.voci()) {
      if (v.todo) x.todi[v.n] = v.todo;
      else if (!caduta && Number.isInteger(v.id) && !v.cambiato) {
        const id = x.todi[v.n]?.id ?? v.id;
        x.chiuse[v.n] = p.fatti.has(id) ? "Fatto" : p.scartati.has(id) ? "Scartato" : x.chiuse[v.n] ?? "Chiuso";
      }
      const suo = this.todoDi(v);
      if (suo) this.todi.add(suo.id);
    }
    // anche a lettura caduta: una riga mostrata non sparisce quando poi i todo si leggono
    x.viste[dove] = new Set([...(x.viste[dove] ?? []), ...this.voci().map((v) => v.n)]);
    this.segnaAperta();
  }

  // Vero se la riga del todo `id` è a schermo: com'è andata lo dice lei.
  mostra(id) { return Boolean(this.fuori && this.stato.aperta && this.voci().some((v) => v.todo?.id === id)); }

  todoDi(v) { return v.todo ?? (v.cambiato ? null : this.stato.todi[v.n] ?? null); }

  // Come si è chiusa una voce, o null: su una voce chiusa non si lavora più e "Manda" non la porta.
  fine(v) {
    const p = this.pannello;
    if (v.todo) return p.fatti.has(v.id) ? "Fatto" : p.scartati.has(v.id) ? "Scartato" : null;
    return v.cambiato ? null : this.stato.chiuse[v.n] ?? null;
  }

  // Arrivata con "Fai ora", ma il giro che toglie scelta e nota (esitoOra) deve ancora passare: "Manda" la ripeterebbe.
  giaPartita(v) { return this.stato.partita?.n === v.n && this.ora(v)?.stato === "partita"; }

  // Le scelte come le vuole testoChecklist. Una nota parte anche senza la scelta, come nella checklist.
  scelte() {
    const out = {};
    for (const v of this.voci()) {
      if (this.giaPartita(v)) continue;
      const spunta = this.stato.scelte.has(v.n) && !this.fine(v), nota = this.nota(v.n);
      if (spunta || nota) out[v.n] = { spunta, gesto: null, nota };
    }
    return out;
  }

  // Il clic sul numero: sceglie e basta.
  scegli(v, cx) {
    const x = this.stato;
    if (x.mando || this.fine(v)) return;
    if (!x.scelte.delete(v.n)) x.scelte.add(v.n);
    x.errore = null;
    cx.notify();
  }

  // Il clic sulla riga: la apre e la sceglie, e sulla riga aperta la chiude. Richiusa resta scelta solo se ha una nota.
  // Le altre righe aperte restano aperte: chiuderne una più in alto sposterebbe questa da sotto il puntatore.
  premi(v, cx) {
    const x = this.stato, n = v.n;
    if (x.aperte.has(n)) return this.chiudi(n, cx, !this.nota(n));
    x.aperte.add(n);
    x.campi[n] ??= this.campo("Nota per questa voce", (cx) => this.chiudi(n, cx));
    // una voce già partita, con "Fai ora" o con "Manda", si apre senza sceglierla: "Manda" la chiederebbe due volte. Chi la
    // vuole rimandare preme il numero
    this.leggiPartite();
    if (!x.mando && !this.fine(v) && !x.mandate[n] && !["viaggio", "partita"].includes(this.ora(v)?.stato)) { x.scelte.add(n); x.errore = null; }
    cx.timer.after(FUOCO_MS, (cx) => {
      if (!x.aperte.has(n) || x !== this.stati[this.chi]) return;
      x.campi[n].focus();
      this.pannello.mostraRiga(n);
      cx.notify();   // lo scorrimento si vede al disegno dopo: senza, a volte la nota restava sotto il piede (1/1/2027)
    });
    cx.notify();
  }

  // Il fuoco torna al pannello: il campo della nota sparisce con la riga aperta.
  chiudi(n, cx, togli = false) {
    const x = this.stato;
    x.aperte.delete(n);
    if (togli && !x.mando) x.scelte.delete(n);
    this.pannello.fuoco.focus();
    cx.notify();
  }

  // "Fai ora" lo tiene shared, non il pannello: vale anche per chi l'ha premuto nella checklist. Una lettura per disegno.
  // `occupata`: viaggia un "Manda", di qui o di un altro pannello.
  leggiPartite() {
    this.partite = shared("arturo.checklist.partite");
    this.inPartenza = inViaggio(this.partite, this.s?.sessionId, tettoDi("rispondi"));
    this.occupata = bozzaInViaggio(shared("arturo.checklist.bozze"), this.s?.sessionId, tettoDi("rispondi"));
  }
  ora(v) { return statoFaiOra(this.partite, this.s?.sessionId, idLista(this.s, this.fuori), v, tettoDi("rispondi")); }

  // Prima di ogni invio (#8067): il timer passa ogni secondo e mezzo, e intanto la sessione può aver riscritto la lista, o
  // una voce può essere arrivata. Falso se la lista a schermo non è più quella: si rilegge e non parte niente.
  fresca(cx) {
    const g = this.giro(this.pannello.progetto === TUTTI);
    if (g === "leggi") this.pannello.carica(cx);
    if (g) cx.notify();
    this.leggiPartite();
    return g !== "leggi";
  }

  faiOra(v, cx) {
    if (!this.fresca(cx)) return;
    const x = this.stato;
    if (x.mando || this.occupata || this.inPartenza || this.fine(v) || this.ora(v)?.stato === "partita") return;
    const nota = this.nota(v.n), quando = Date.now();
    const r = parteFaiOra(this.partite, this.s, idLista(this.s, this.fuori), v, nota, quando, true);
    setShared("arturo.checklist.partite", r.partite);
    x.errore = null;
    x.partita = { n: v.n, quando, nota };
    if (r.testo) run(comandoRiga(this.s.chiave, r.testo, TESTO_CHECKLIST_MAX));
    this.segui(cx);
    cx.notify();
  }

  manda(cx) {
    if (!this.fresca(cx)) return;
    const x = this.stato;
    const scelte = this.scelte(), generale = x.generale.value().trim();
    const testo = this.fuori ? testoChecklist(this.fuori, scelte, generale) : "";
    if (x.mando || this.occupata || this.inPartenza || !testo || testo.length > TESTO_CHECKLIST_MAX) return;
    x.mando = Date.now();
    x.errore = null;
    x.parte = { scelte, generale };
    consegna(this.s, { quando: x.mando, ripartenza: this.s.ripartenza.quando, lista: idLista(this.s, this.fuori), scelte, generale, tutto: false, testo, muta: true }, testo);
    this.segui(cx);
    cx.notify();
  }

  // Finché qualcosa viaggia si guarda più spesso, e poi basta.
  segui(cx) {
    cx.timer.after(SEGUI_MS, (cx) => {
      const x = this.stati[this.chi];
      if (!x?.mando && !x?.partita) return;
      const g = this.giro(this.pannello.progetto === TUTTI);
      if (g === "leggi") return this.pannello.carica(cx);
      if (g) cx.notify();
      this.segui(cx);
    });
  }

  // La nota è arrivata: il campo si svuota, se intanto non è cambiata, e resta scritta sotto la riga.
  arrivata(x, n, nota) {
    x.scelte.delete(Number(n));
    if (!nota) return;
    x.dette[n] = nota;
    if ((x.campi[n]?.value() ?? "").trim() === nota) x.campi[n]?.set_value("");
  }

  // Com'è andato "Manda": la bozza esce quando la risposta arriva, e resta con l'errore se non arriva (dopoRisposta di
  // sessioni.js). Scelte e note si tolgono solo quando è arrivata: al suo posto può esserci la bozza di un altro invio, e
  // allora non si sa. Vero se c'è da ridisegnare.
  esito() {
    const x = this.chi && this.stati[this.chi];
    if (!x?.mando) return false;
    const b = shared("arturo.checklist.bozze")?.[this.s.sessionId];
    const mia = b?.quando === x.mando;
    if (mia && !b.errore && Date.now() - x.mando < tettoDi("rispondi")) return false;
    if (!b) {
      for (const [n, s] of Object.entries(x.parte.scelte)) { if (s.spunta) x.mandate[n] = Date.now(); this.arrivata(x, n, s.nota); }
      if (x.generale.value().trim() === x.parte.generale) x.generale.set_value("");
      x.mandata = Date.now();
    } else x.errore = mia && b.errore ? `Non è arrivata: ${b.errore}. Scelte e note sono rimaste.` : "Non so se è arrivata: guarda nella sessione prima di rimandare.";
    x.mando = x.parte = null;
    return true;
  }

  // Com'è andato "Fai ora": lo scrive la barra (dopoFaiOra di faiora.js). Vero se c'è da ridisegnare.
  esitoOra() {
    if (!this.s) return false;
    this.leggiPartite();
    const x = this.stato;
    if (x.partita) {
      const { n, quando, nota } = x.partita, r = esitoPartita(this.partite, this.s.sessionId, quando, tettoDi("rispondi"));
      if (r?.stato === "partita") this.arrivata(x, n, nota);
      else if (r?.stato === "errore") x.errore = `Voce ${n}. ${r.errore}`;
      if (r?.stato !== "viaggio") x.partita = null;
    }
    if (!this.fuori) return false;
    const stati = this.voci().map((v) => this.ora(v));
    const visto = JSON.stringify([this.chi, stati, this.inPartenza?.quando ?? null, this.occupata?.quando ?? null]);
    if (visto === this.vistoOra) return false;
    this.vistoOra = visto;
    return true;
  }

  // Lo stato di una voce, uno solo: chiusa, partita, mandata, chi ci lavora, quando scade. Com'è andata sta prima del
  // progetto: dopo un clic su "Fai ora" il puntatore è ancora lì, e la capsula copre la fine della riga.
  statoRiga(t, v) {
    const p = this.pannello, todo = this.todoDi(v), fine = this.fine(v), ora = this.ora(v), mandata = this.stato.mandate[v.n];
    const lavoro = v.todo && !fine ? p.lavoro(v.todo) : null;
    const tardi = typeof v.todo?.giorni === "number" && v.todo.giorni < 0;
    const dice = (id, testo, colore) => div().id(id).flex_none().text_color(colore).child(testo);
    let esito = null, cosa = null;
    if (fine) esito = dice(`ls-st-${v.n}`, fine, t.muted);
    else if (ora?.stato === "viaggio") esito = dice(`ls-st-${v.n}`, "Parte…", t.muted);
    else if (ora?.stato === "partita") esito = dice(`ls-v-${v.n}`, `Partita alle ${alle(ora.quando)}`, t.accent);
    else if (ora?.stato === "errore" && !(mandata > ora.quando)) esito = dice(`ls-e-${v.n}`, ora.errore.split(":")[0], t.blocked);
    else if (mandata) esito = dice(`ls-v-${v.n}`, `Mandata alle ${alle(mandata)}`, t.accent);
    else if (lavoro) cosa = p.segnoLavoro(t, `ls-l-${v.n}`, lavoro);
    else if (v.marca) cosa = dice(`ls-q-${v.n}`, todo ? `· ${v.marca}` : v.marca, tardi ? t.blocked : t.muted);
    return h_flex().h(STATO).gap(SPAZIO.s).items_center().text_size(TESTO.etichetta).text_color(t.muted)
      .when(Boolean(esito), (el) => el.child(esito))
      .when(Boolean(todo), (el) => el.child(div().id(`ls-p-${v.n}`).min_w(0).truncate().child(`${esito ? "· " : ""}${p.nomeProgetto(todo)}`)))
      .when(Boolean(cosa), (el) => el.child(cosa));
  }

  // I gesti di una voce, nella capsula sotto il puntatore o dentro la riga aperta. "Fai ora" sparisce quando è partita.
  gesti(t, v) {
    if (this.fine(v)) return [];
    const p = this.pannello, ora = this.ora(v), fermo = Boolean(this.stato.mando || this.occupata || this.inPartenza);
    return [
      ...(ora?.stato === "partita" ? [] : [gesto(t, `ls-o-${v.n}`, "Fai ora", (_e, cx) => this.faiOra(v, cx), fermo ? t.dim : t.accent)]),
      ...(v.todo ? [gesto(t, `ls-ok-${v.n}`, "Fatto", (_e, cx) => p.fatto(v.todo, cx)), ...p.altri(t, v.todo)] : []),
    ];
  }

  campoTesto(t, id, stato) {
    return ferma(h_flex().id(id)).h(PULSANTE.piccolo + 4).px(SPAZIO.m).items_center().rounded(RAGGIO.controllo).border_1().border_color(t.input).bg(t.background)
      .child(Input.new(stato).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground));
  }

  // La riga aperta. I gesti tengono la loro altezza anche quando non ce ne sono più.
  dettagli(t, v) {
    return ferma(v_flex().id(`ls-d-${v.n}`)).pt(SPAZIO.xs).gap(SPAZIO.m).cursor_default()
      .when(Boolean(v.sotto), (el) => el.child(div().id(`ls-s-${v.n}`).whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(v.sotto)))
      .child(this.campoTesto(t, `ls-c-${v.n}`, this.stato.campi[v.n]))
      .child(h_flex().h(PULSANTE.fitto).ml(-SPAZIO.m).gap(SPAZIO.xs).items_center().children(this.gesti(t, v)));
  }

  riga(t, v) {
    const p = this.pannello, x = this.stato;
    const chi = v.todo ? v.id : `n${v.n}`;
    const sopra = p.sopra === chi, su = x.aperte.has(v.n);
    const via = Boolean(this.fine(v));
    const scelta = x.scelte.has(v.n) && !via && !this.giaPartita(v);
    const nota = this.nota(v.n) || x.dette[v.n];
    const gesti = sopra && !su ? this.gesti(t, v) : [];
    return h_flex().id(`ls-${v.n}`).relative().mx(MARGINE).mb(SPAZIO.xs).px(SPAZIO.m).py(SPAZIO.m).gap(SPAZIO.m).items_start().rounded(RAGGIO.riga).cursor_pointer()
      .on_hover((h, cx) => { p.sopra = h ? chi : p.sopra === chi ? null : p.sopra; cx.notify(); })
      .on_click((_e, cx) => this.premi(v, cx))
      .when(scelta || sopra, (el) => el.bg(scelta ? t.raised : t.hover))
      .child(ferma(div().id(`ls-n-${v.n}`)).flex_none().w(colonnaNumero(this.fuori.filoni, TESTO.nota, NUMERO.largo, NUMERO.aria)).h(NUMERO.alto).flex().items_center().justify_center().rounded_full().border_1()
        .on_click((_e, cx) => this.scegli(v, cx))
        .border_color(scelta ? t.accent : t.input).when(scelta, (el) => el.bg(t.accent))
        .text_size(TESTO.nota).text_color(scelta ? t.accent_foreground : t.muted).child(String(v.n)))
      .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs + 1)
        .child(div().id(`ls-t-${v.n}`).whitespace_normal().text_size(TESTO.corpo).text_color(via ? t.dim : t.foreground).child(v.testo))
        .child(this.statoRiga(t, v))
        .when(Boolean(nota) && !su, (el) => el.child(div().id(`ls-m-${v.n}`).truncate().text_size(TESTO.etichetta).text_color(t.muted).child(`"${nota}"`)))
        .when(su, (el) => el.child(this.dettagli(t, v))))
      .when(gesti.length > 0, (el) => el.child(capsula(t, `tg-${chi}`).bottom(SPAZIO.xs).right(SPAZIO.xs).children(gesti)));
  }

  // Il gruppo in testa all'elenco, o null: senza lista il pannello resta com'è. Sono figli diretti dell'elenco, perché lo
  // scorrimento porta in vista solo quelli (mostraRiga di todo.js); `posti`: a che posto sta ogni voce.
  gruppo(t) {
    if (!this.fuori) return null;
    this.leggiPartite();
    const x = this.stato;
    const quante = this.voci().filter((v) => !this.fine(v)).length;
    const out = [h_flex().id("lista-testa").flex_none().mx(MARGINE).mb(SPAZIO.xs).px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).cursor_pointer()
      .hover((s) => s.bg(t.hover))
      .on_click((_e, cx) => { x.aperta = !x.aperta; this.segnaAperta(); cx.notify(); })
      .child(div().id("lista-titolo").flex_1().min_w(0).truncate().text_size(TESTO.corpo).font_semibold().text_color(t.foreground).child(this.fuori.titolo))
      .child(div().id("lista-conto").text_size(TESTO.etichetta).text_color(t.muted).child(String(quante)))
      .child(svg(ICONA(x.aperta ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).text_color(t.dim))];
    this.posti = {};
    if (x.aperta) for (const [i, f] of this.fuori.filoni.entries()) {
      if (f.nome) out.push(div().id(`ls-f-${i}`).flex_none().mx(MARGINE).mb(SPAZIO.xs).px(SPAZIO.m).pt(SPAZIO.s).text_size(TESTO.nota).font_semibold().text_color(t.dim).child(f.nome));
      for (const v of f.voci) { this.posti[v.n] = out.length; out.push(this.riga(t, v).flex_none()); }
    }
    // in fondo lo spazio prima dei todo, che tiene anche il fuoco: su un elemento da cliccare lo ruberebbe al terminale
    out.push(div().flex_none().h(SPAZIO.l).track_focus(this.pannello.fuoco));
    return out;
  }

  // Il piede del pannello, fuori dallo scorrimento: la nota generale e "Manda". A lista piegata c'è solo se qualcosa può
  // partire, sta partendo o non è arrivato.
  piede(t) {
    if (!this.fuori) return null;
    const x = this.stato, scelte = this.scelte();
    const quante = Object.values(scelte).filter((s) => s.spunta).length;
    const testo = testoChecklist(this.fuori, scelte, x.generale.value());
    if (!x.aperta && !testo && !x.errore && !x.mando) return null;
    const troppo = testo.length > TESTO_CHECKLIST_MAX, viaggia = this.inPartenza, fermo = Boolean(x.mando || this.occupata || viaggia);
    const mandata = !x.mando && !viaggia && !this.occupata && !x.errore && !testo && x.mandata;
    const avviso = x.mando ? "Mando…" : viaggia ? `Mando la ${viaggia.n} alla sessione. Il resto rimane qui.`
      : this.occupata ? OCCUPATA : x.errore ?? (troppo ? "È troppo lungo per un messaggio solo: togli una voce o accorcia le note."
        : testo ? `Arriva alla sessione: ${corto(testo)}` : mandata ? div().id("lista-mandata").child(`Mandata alle ${alle(mandata)}.`) : "Scegli una voce, o scrivi una nota.");
    const rosso = !fermo && (Boolean(x.errore) || troppo);
    return v_flex().id("lista-piede").flex_none().px(MARGINE + SPAZIO.m).py(SPAZIO.m + 2).gap(SPAZIO.m).border_t(1).border_color(t.border)
      .child(this.campoTesto(t, "lista-generale", x.generale))
      .child(h_flex().min_h(PULSANTE.piccolo).gap(SPAZIO.m).items_center()
        .child(div().id("lista-avviso").flex_1().min_w(0).whitespace_normal().text_size(TESTO.etichetta).text_color(rosso ? t.blocked : t.muted).child(avviso))
        .when(Boolean(testo) && !fermo && !troppo, (el) => el.child(pulsante("lista-manda", null, quante ? `Manda · ${quante}` : "Manda", (_e, cx) => this.manda(cx), true, "piccolo"))));
  }
}
