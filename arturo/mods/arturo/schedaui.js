// Il pannello laterale di destra (21/12/2026): "Da fare" (todo.js) e, quando la sessione davanti ha una scheda, la
// scheda al suo posto. Una scheda è un elenco preparato da Claude con volta_scheda.py: si cerca, si filtra, si
// ordina, si scelgono righe con clic, Shift e Cmd (Ctrl su Windows), si dà a ognuna un'azione e "Manda ad Arturo"
// porta le scelte nella sessione come messaggio. Il pannello non esegue niente. I calcoli stanno in scheda.js.
//
// La scheda si apre da sola quando ne arriva una nuova; "Da fare" e "Scheda" passano dall'una all'altra. Largo LARGO
// con la scheda, poi torna com'era. Le scelte restano in shared arturo.scheda.segnate finché la scheda non cambia, per
// sessione: due sessioni possono avere la stessa scheda, con la stessa versione (#7885).
//
// Le note (24/12/2026, #7805): una per riga, nel campo che compare con una sola riga selezionata, e una generale.
// Stanno in shared arturo.scheda.note e partono col messaggio. "Tutto schermo" apre la stessa scheda in un dialogo
// grande quanto la finestra (SchedaPiena): il layout non si tocca, e alla chiusura, anche con Esc, il pannello
// riprende filtri, ordine e selezione da shared arturo.scheda.torna (ogni parte del mod ha la sua memoria).
//
// Quello che Claude propone per una riga si legge in grigio col punto di domanda ("Sì?") e non entra nelle scelte: ci
// entra solo se la persona segna la riga o preme "Accetta le proposte" (29/12/2026).
//
// Una scheda riscritta con lo stesso id tiene scelte e note delle righe che hanno ancora quel nome (29/12/2026, #7987):
// stanno in shared arturo.scheda.lascito, per sessione e id. Le note già arrivate alla sessione non si ripetono.
//
// Il perché di una riga (29/12/2026, #7987) compare per intero sotto l'elenco quando è l'unica selezionata, col suo
// link: una colonna di testo lungo schiaccerebbe i nomi nel pannello stretto. Una scheda col perché tiene da subito
// il posto del testo e della nota: se no a ogni clic l'elenco si accorcia e la riga cliccata finisce fuori vista.

import { div, svg, uniform_list } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, shared, setShared, run, layout, readTextFile, openOverlay, closeOverlay, props, window } from "herdr";
import { cacheVolta } from "./config.js";
import { apriFile } from "./dati.js";
import { Todo } from "./todo.js";
import { ICONA, pericolo } from "./comuni.js";
import { comandoRiga } from "./coda-logica.js";
import { codaMostrata, nodoLayout } from "./tessere.js";
import { tettoDi } from "./tetti.js";
import { SPAZIO, MARGINE, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { leggiScheda, chiaveScheda, mostra, valori, numero, clic, suCasella, spiega, spiegata, righePerche, segna, proposte, daAccettare, peso, conti, messaggio, annota, quanteNote, lascito, eredita, TESTO_SCHEDA_MAX } from "./scheda.js";

const LARGO = 560;       // il massimo del nodo "pannello"
const NORMALE = 340;       // la misura del nodo "pannello" in layouts/arturo.json
const GIRO_MS = 1000;
const TORNA_MS = 250;      // quanto aspetta il pannello per riprendere la vista dopo il tutto schermo
const SEMAFORO = 34;       // i tre pulsanti della finestra del Mac, sopra la scheda a tutto schermo
const ANCORA_MS = 3000;
const RIGA = 30;
const CASELLA = 16;
const BORDO_CASELLA = MARGINE + SPAZIO.m + CASELLA + SPAZIO.s;  // a sinistra di qui il clic è sulla casella
const STATO = 84;          // la colonna con l'azione scelta
const PERCHE_RIGA = Math.ceil(TESTO.etichetta * 1.62);  // l'interlinea di serie
const PERCHE_LARGO = 760;  // a tutto schermo una riga più lunga non si legge
const LETTERE = { lato: 80, piena: 100 };  // quante ne stanno in una riga del perché, con un po' d'aria
const CERCA_DA = 12;       // fin qui le righe si vedono tutte: la casella Cerca toglierebbe posto e basta
const RICORDA = 20;        // quante schede tengono le loro scelte
const ferma = (el) => el.on_mouse_down("left", (_e, cx) => cx.stop_propagation());

const fileScheda = (sid) => `${cacheVolta("volta-schede")}/${sid}.json`;
// Un valore per scheda in shared `dove`, per le ultime RICORDA.
const ricorda = (dove, k, valore) => setShared(dove,
  { ...Object.fromEntries(Object.entries(shared(dove) ?? {}).filter(([x]) => x !== k).slice(1 - RICORDA)), [k]: valore });
const buonSid = (s) => (/^[0-9A-Za-z-]{8,64}$/.test(s?.sessionId ?? "") ? s.sessionId : null);

// Se la finestra si apre col pannello chiuso Laterale non nasce e non vede arrivare una scheda
// (21/12/2026, la prima scheda vera). Lo guarda la barra, che resta viva: mostra il pannello per una scheda mai aperta, e Laterale la
// apre. Un pannello richiuso dopo resta chiuso, perché la scheda è già in arturo.scheda.aperte.
export async function chiamaScheda() {
  const sid = buonSid(shared("arturo.volta.davanti"));
  if (!sid || codaMostrata(layout()) || !nodoLayout(layout(), "pannello")?.hidden) return;
  let d = null;
  try { d = leggiScheda(await readTextFile(fileScheda(sid))); } catch { return; }
  if (d && (shared("arturo.scheda.aperte") ?? {})[sid]?.scheda !== chiaveScheda(d)) run("layout.show", { id: "pannello" });
}

export class Laterale {
  init(p, cx) {
    this.todo = new Todo();
    this.todo.init(p, cx);
    this.tornato = shared("arturo.scheda.torna")?.quando;  // un ritorno di prima della finestra non conta
    cx.timer.every(TORNA_MS, (cx) => this.riprendi(cx));
    this.comincia(cx);
  }

  comincia(cx) {
    this.pre = this.piena ? "piena-" : "";  // gli id: sotto il tutto schermo il pannello c'è ancora
    this.scheda = null;
    this.di = this.piena ? props().di : null;  // la sessione { chiave, sessionId } della scheda
    this.testo = null;        // il file letto, per non rifare niente se non cambia
    this.handle = cx.focus_handle();
    this.input = InputState.new({ placeholder: "Cerca" });
    this.input.on("change", (_e, cx) => { this.vista.cerca = this.input.value(); cx.notify(); });
    this.campo = InputState.new({ placeholder: "Nota per questa riga (facoltativa)" });
    this.campo.on("change", (_e, cx) => { if (this.notaDi) this.scrivi(this.notaDi, this.campo.value(), cx); });
    this.campo.on("submit", () => this.handle.focus());
    this.generale = InputState.new({ placeholder: "Nota generale (facoltativa)" });
    this.generale.on("change", (_e, cx) => this.scrivi(null, this.generale.value(), cx));
    this.generale.on("submit", (_e, cx) => this.manda(cx));
    this.azzera();
    cx.timer.every(GIRO_MS, (cx) => this.giro(cx));
    this.giro(cx);
  }

  // La scheda di questa sessione: la chiave delle sue scelte e delle sue note.
  mia() { return `${this.di?.sessionId}|${chiaveScheda(this.scheda)}`; }

  // Lo stesso elenco nelle sue versioni.
  filo() { return `${this.di?.sessionId}|${this.scheda.id}`; }
  lascia(note = this.note) { ricorda("arturo.scheda.lascito", this.filo(), lascito(this.scheda, this.scelte(), note)); }
  porta() {
    const e = this.scheda && eredita(this.scheda, shared("arturo.scheda.lascito")?.[this.filo()]);
    if (!e) return;
    ricorda("arturo.scheda.segnate", this.mia(), e.scelte);
    ricorda("arturo.scheda.note", this.mia(), e.note);
  }

  // La vista da capo, o quella che arriva dall'altra misura (`da`), con le note già scritte su questa scheda.
  azzera(da = null) {
    this.sel = da?.sel ?? { righe: [], ancora: null };
    this.vista = da?.vista ?? { cerca: "", filtri: {}, ordine: null, giu: false, stato: null };
    this.mandata = da?.mandata ?? null;
    this.mando = da?.mando ?? null;   // { quando, testo } finché la sessione non risponde
    this.persa = null;                // perché l'ultimo Manda non è arrivato
    this.note = (this.scheda && shared("arturo.scheda.note")?.[this.mia()]) ?? { righe: {}, generale: "" };
    this.sporca = false;
    this.notaDi = null;
    this.input.set_value(this.vista.cerca);
    this.generale.set_value(this.note.generale);
    this.punta();
  }

  // Il campo della nota segue la selezione: c'è solo con una riga.
  punta() {
    const n = this.sel.righe.length === 1 ? this.sel.righe[0] : null;
    if (n === this.notaDi) return;
    this.notaDi = n;
    this.campo.set_value((n && this.note.righe[n]) || "");
  }

  scrivi(n, testo, cx) {
    if (!this.scheda || testo === ((n ? this.note.righe[n] : this.note.generale) ?? "")) return;
    this.note = annota(this.note, n, testo);
    this.sporca = true;
    this.mandata = this.persa = null;
    cx.notify();
  }

  // In shared al giro dopo e non a ogni tasto: setShared ridisegna tutte le parti del mod.
  salvaNote() {
    if (!this.sporca || !this.scheda) return;
    this.sporca = false;
    ricorda("arturo.scheda.note", this.mia(), this.note);
    this.lascia();
  }

  apriPiena() {
    this.salvaNote();
    openOverlay({ mod: "arturo", props: { parte: "schedapiena", di: this.di, da: { vista: this.vista, sel: this.sel, mandata: this.mandata, mando: this.mando } },
      kind: "dialog", width: 1, height: 1, frame: "none", modal: true });
  }

  riprendi(cx) {
    const da = shared("arturo.scheda.torna");
    if (!da || da.quando === this.tornato) return;
    this.tornato = da.quando;
    if (!this.scheda || da.chiave !== this.mia()) return;
    this.azzera(da);
    cx.notify();
  }

  // La scheda della sessione davanti: il file porta il nome della sessione, su questa macchina.
  giro(cx) {
    const s = this.piena ? this.di : codaMostrata(layout()) ? null : shared("arturo.volta.davanti");
    const sid = buonSid(s);
    this.salvaNote();
    this.esito(cx);
    if (this.leggo) return;
    this.leggo = true;
    cx.spawn(async (cx) => {
      let testo = null;
      try { testo = sid ? await readTextFile(fileScheda(sid)) : null; }
      catch { testo = null; }  // nessuna scheda per questa sessione
      this.leggo = false;
      this.salvaNote();  // prima di cambiare sessione: la nota è di quella di prima
      const passata = Boolean(sid) && sid !== this.di?.sessionId;
      if (sid) this.di = { chiave: s.chiave, sessionId: sid };
      if (testo !== this.testo || (passata && testo)) {
        this.testo = testo;
        const d = leggiScheda(testo);
        const altra = passata || (d && chiaveScheda(d)) !== (this.scheda && chiaveScheda(this.scheda));
        this.scheda = d;
        if (this.piena && !d) return this.chiudi();
        if (altra) { this.porta(); this.azzera(this.da); this.da = null; }
        if (d && !this.vistaGia(d)) this.apri(true);
        cx.notify();
      }
      this.misura();
    });
  }

  // Aperta o messa da parte, per scheda: { [sessione]: { scheda, aperta } }.
  segno() { return (shared("arturo.scheda.aperte") ?? {})[this.di?.sessionId]; }
  vistaGia(d) { return this.segno()?.scheda === chiaveScheda(d); }
  aperta() { return Boolean(this.scheda) && this.vistaGia(this.scheda) && this.segno().aperta; }

  apri(aperta) {
    ricorda("arturo.scheda.aperte", this.di.sessionId, { scheda: chiaveScheda(this.scheda), aperta });
    if (aperta) {
      if (nodoLayout(layout(), "pannello")?.hidden) run("layout.show", { id: "pannello" });
      run(`arturo.scheda-aperta-${this.scheda.righe.length}`);
    }
    this.misura();
  }

  // Largo con la scheda, come prima senza. La misura di prima sta in shared: una ricarica del mod non la perde.
  misura() {
    const px = nodoLayout(layout(), "pannello")?.size?.px;
    if (!px) return;
    if (this.aperta() && px !== LARGO) { setShared("arturo.scheda.prima", px); run("layout.resize", { id: "pannello", px: LARGO }); }
    else if (!this.aperta() && px === LARGO) run("layout.resize", { id: "pannello", px: shared("arturo.scheda.prima") ?? NORMALE });
  }

  largo() { return nodoLayout(layout(), "pannello")?.size?.px; }

  scelte() { return (shared("arturo.scheda.segnate") ?? {})[this.mia()] ?? {}; }

  scegli(azione, cx) {
    if (!this.sel.righe.length) return;
    ricorda("arturo.scheda.segnate", this.mia(), segna(this.scelte(), this.sel.righe, azione));
    this.lascia();
    this.mandata = this.persa = null;
    cx.notify();
  }

  accetta(prese, cx) {
    ricorda("arturo.scheda.segnate", this.mia(), { ...this.scelte(), ...prese });
    this.lascia();
    this.mandata = this.persa = null;
    cx.notify();
  }

  testoMessaggio() { return messaggio(this.scheda, this.scelte(), this.note); }

  manda(cx) {
    // il ritorno dal tutto schermo arriva fino a TORNA_MS dopo: preso qui, non cancella l'esito di questo invio (#7885)
    if (!this.piena) this.riprendi(cx);
    if (!this.scheda) return;
    const testo = this.testoMessaggio();
    // un doppio clic manda una volta sola; dopo si può rimandare, perché l'invio può fallire (lo dice esito())
    if (!testo || testo.length > TESTO_SCHEDA_MAX || this.mando || Date.now() - (this.mandata ?? 0) < ANCORA_MS) return;
    // la riga di sessione: la barra la scrive nella scheda o in background, e avvisa se non arriva
    run(comandoRiga(this.di.chiave, testo, TESTO_SCHEDA_MAX));
    run(`arturo.scheda-mandata-${conti(this.scheda, this.scelte()).reduce((s, a) => s + a.quante, 0)}`);
    this.mandata = this.persa = null;
    this.mando = { quando: Date.now(), testo };
    if (this.piena) return this.chiudi();  // si torna alla sessione, dove il messaggio arriva
    cx.notify();
  }

  // Com'è andato "Manda" (#7885): lo scrive la barra in shared arturo.riga.esito (rispondiCoda di giudice.js). Prima la
  // scheda diceva "Mandata" al clic, anche se la casella aveva un testo e il messaggio non entrava.
  esito(cx) {
    const m = this.mando;
    if (!m) return;
    const e = shared("arturo.riga.esito");
    const mio = e?.chiave === this.di?.chiave && e.quando >= m.quando && String(e.testo).trim() === m.testo.trim();
    if (!mio && Date.now() - m.quando < tettoDi("rispondi")) return;
    this.mando = null;
    // scelte cambiate nel frattempo: quelle mandate erano altre, e il pulsante resta "Manda"
    const stesse = Boolean(this.scheda) && this.testoMessaggio() === m.testo;
    if (mio && e.ok) this.mandata = stesse ? Date.now() : null;
    else this.persa = mio ? `Non è arrivata: ${e.errore || "la sessione non ha risposto"}. Scelte e note sono rimaste.`
      : "Non so se è arrivata: guarda nella sessione prima di rimandare.";
    if (this.mandata) this.lascia({});  // la sessione ha le note: una scheda riscritta non le ripete
    cx.notify();
  }

  // Il clic su una riga. Herdr rifiuta i gestori dentro le righe di un elenco virtuale e on_item_click dà solo la
  // chiave: tasti e posizione vengono dalla pressione che il contenitore ha appena visto (this.premuto).
  premi(n, cx) {
    const m = this.premuto?.modifiers ?? {};
    const casella = suCasella(this.premuto, this.largo(), BORDO_CASELLA);
    const visti = mostra(this.scheda, this.vista, this.scelte()).map((x) => x.n);
    this.sel = clic(this.sel, visti, n, { shift: Boolean(m.shift), piu: casella || Boolean(m.platform || m.control) });
    this.punta();
    this.handle.focus();
    cx.notify();
  }

  render(cx) {
    if (!this.aperta()) {
      if (!this.scheda) return this.todo.render(cx);
      const t = theme();
      return v_flex().size_full().gap(SPAZIO.m)
        .child(ferma(h_flex().id("scheda-riapri")).flex_none().h(PULSANTE.grande).px(MARGINE).gap(SPAZIO.m).items_center().cursor_pointer()
          .rounded(RAGGIO.riquadro).border_1().border_color(t.accent).bg(t.chrome).hover((s) => s.bg(t.hover))
          .on_click((_e, cx) => { this.apri(true); cx.notify(); })
          .child(div().flex_1().min_w(0).truncate().text_size(TESTO.corpo).text_color(t.foreground).child(this.scheda.titolo))
          .child(div().flex_none().text_size(TESTO.etichetta).text_color(t.accent).child("Apri la scheda")))
        .child(div().flex_1().min_h(0).child(this.todo.render(cx)));
    }
    return this.disegna(theme());
  }

  bottone(t, id, testo, azione, { acceso = false, spento = false, attenzione = false } = {}) {
    return ferma(h_flex().id(id)).flex_none().h(PULSANTE.piccolo).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo)
      .border_1().border_color(acceso ? t.accent : t.border).text_size(TESTO.etichetta)
      .text_color(spento ? t.dim : attenzione ? pericolo(t) : t.foreground).when(acceso, (el) => el.bg(t.selected))
      .when(!spento, (el) => el.cursor_pointer().hover((s) => s.bg(t.hover)).on_click(azione))
      .child(testo);
  }

  casella(t, piena) {
    return div().size(CASELLA).flex_none().rounded(RAGGIO.controllo - 2).border_1().border_color(piena ? t.accent : t.input)
      .when(piena, (el) => el.bg(t.accent)).flex().items_center().justify_center()
      .when(piena, (el) => el.child(svg(ICONA("check")).size(CASELLA - 4).text_color(t.accent_foreground)));
  }

  disegna(t) {
    const d = this.scheda, v = this.vista, scelte = this.scelte(), pre = this.pre;
    const l = mostra(d, v, scelte);
    const visti = l.map((x) => x.n);
    const sel = new Set(this.sel.righe);
    const tutte = visti.length > 0 && visti.every((n) => sel.has(n));
    const c = conti(d, scelte);
    const fatte = c.reduce((s, a) => s + a.quante, 0);
    const scelta = peso(d, this.sel.righe), perche = spiega(d, this.sel), conPerche = spiegata(d);
    const alto = righePerche(d, this.piena ? LETTERE.piena : LETTERE.lato) * PERCHE_RIGA;
    const idee = proposte(d), prese = daAccettare(d, scelte, visti), quante = Object.keys(prese).length;
    const nascoste = this.sel.righe.filter((n) => !visti.includes(n)).length;
    const cella = (col, i) => (el) => (i === 0 ? el.flex_1().min_w(0) : el.w(col.largo ?? 84).flex_none()).truncate()
      .when(col.tipo === "numero", (x) => x.text_right());

    const colonna = (col, i) => ferma(cella(col, i)(div().id(`scheda-${pre}col-${col.id}`))).cursor_pointer().hover((s) => s.text_color(t.foreground))
      .on_click((_e, cx) => {
        // primo clic: i numeri dal più grande, i testi dalla A; poi il contrario; poi l'ordine del file
        const primo = col.tipo === "numero";
        if (v.ordine !== col.id) { v.ordine = col.id; v.giu = primo; }
        else if (v.giu === primo) v.giu = !primo;
        else { v.ordine = null; v.giu = false; }
        cx.notify();
      })
      .child(`${col.nome}${v.ordine === col.id ? (v.giu ? " ↓" : " ↑") : ""}`);

    const riga = ({ n, r }) => {
      const a = d.azioni.find((x) => x.id === scelte[n]), idea = d.azioni.find((x) => x.id === idee[n]);
      return h_flex().w_full().h(RIGA).px(SPAZIO.m).gap(SPAZIO.m).items_center().cursor_pointer().rounded(RAGGIO.controllo)
        .when(sel.has(n), (el) => el.bg(t.selected)).when(!sel.has(n), (el) => el.hover((s) => s.bg(t.hover)))
        .text_size(TESTO.etichetta).text_color(t.foreground)
        .child(this.casella(t, sel.has(n)))
        .children(d.colonne.map((col, i) => cella(col, i)(div()).when(i > 0, (el) => el.text_color(t.muted))
          .child(col.tipo === "numero" ? numero(r[col.id]) : r[col.id] ?? "")))
        // la nota per intero dove c'è posto, nel pannello stretto il suo segno
        .child(this.piena ? div().flex_1().min_w(0).truncate().text_color(t.muted).child(this.note.righe[n] ?? "")
          : div().size(ICONA_MISURA.piccola).flex_none().when(Boolean(this.note.righe[n]), (el) => el.child(svg(ICONA("square-pen")).size(ICONA_MISURA.piccola).text_color(t.accent))))
        .child(div().w(STATO).flex_none().truncate().text_color(!a ? t.dim : a.tono === "attenzione" ? pericolo(t) : t.accent).child(a?.nome ?? (idea ? `${idea.nome}?` : "—")));
    };

    // un filtro per valore: un clic lo accende, un altro lo spegne
    const filtro = (id, testo, acceso, gira) => this.bottone(t, id, testo, (_e, cx) => { gira(); cx.notify(); }, { acceso });
    const filtri = d.colonne.filter((x) => x.filtro).flatMap((col) => valori(d, col.id).map((x, i) => filtro(`scheda-${pre}f-${col.id}-${i}`, String(x),
      v.filtri[col.id] === x, () => { v.filtri = { ...v.filtri, [col.id]: v.filtri[col.id] === x ? null : x }; })));
    const stati = [...c.map((a) => [a.id, `${a.nome} ${a.quante}${a.quante && a.somma ? ` · ${a.somma}` : ""}`]), ["nessuna", `Senza scelta ${d.righe.length - fatte}`]]
      .map(([id, testo]) => filtro(`scheda-${pre}s-${id}`, testo, v.stato === id, () => { v.stato = v.stato === id ? null : id; }));
    const testo = this.testoMessaggio(), troppo = testo.length > TESTO_SCHEDA_MAX, note = quanteNote(this.note);
    const pronto = Boolean(testo) && !troppo && !this.mando, primo = pronto && !this.mandata;
    const quanto = [fatte ? String(fatte) : "", note ? `${note} ${note === 1 ? "nota" : "note"}` : ""].filter(Boolean).join(" · ");
    const campo = (id, stato) => h_flex().id(id).h(PULSANTE.piccolo + 2).px(SPAZIO.m).items_center().rounded(RAGGIO.controllo).border_1().border_color(t.border).bg(t.background)
      .child(Input.new(stato).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground));
    const semaforo = this.piena && window()?.platform === "macos" && !window()?.fullscreen;

    return v_flex().id(this.piena ? "schedapiena" : "scheda").track_focus(this.handle).size_full().bg(t.chrome)
      .when(!this.piena, (el) => el.rounded(RAGGIO.riquadro).border_1().border_color(t.border)).when(semaforo, (el) => el.pt(SEMAFORO))
      .on_key_down((e, cx) => {
        const m = e.modifiers ?? {};
        if (e.key === "a" && (m.platform || m.control)) this.sel = { righe: visti, ancora: visti[0] ?? null };
        else if (e.key === "escape" && this.sel.righe.length) this.sel = { righe: [], ancora: null };
        else return;
        this.punta();
        cx.stop_propagation();
        cx.notify();
      })
      .child(v_flex().flex_none().px(MARGINE + SPAZIO.m).pt(SPAZIO.l).pb(SPAZIO.m).gap(SPAZIO.m)
        .child(h_flex().items_center().gap(SPAZIO.m)
          .child(div().id(`scheda-${pre}titolo`).flex_1().min_w(0).truncate().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child(d.titolo))
          .children(this.piena ? [this.bottone(t, `scheda-${pre}laterale`, "Riporta di lato", () => this.chiudi())]
            : [this.bottone(t, `scheda-${pre}piena`, "Tutto schermo", () => this.apriPiena()),
              this.bottone(t, `scheda-${pre}dafare`, "Da fare", (_e, cx) => { this.apri(false); cx.notify(); })]))
        .when(Boolean(d.sotto), (el) => el.child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(d.sotto)))
        .when(d.righe.length > CERCA_DA || Boolean(v.cerca), (el) => el.child(h_flex().id(`scheda-${pre}cerca`).h(PULSANTE.piccolo + 2).px(SPAZIO.m).gap(SPAZIO.s).items_center().rounded(RAGGIO.controllo).border_1().border_color(t.border).bg(t.background)
          .child(svg(ICONA("search")).size(ICONA_MISURA.piccola).flex_none().text_color(t.dim))
          .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground))))
        .when(filtri.length > 0, (el) => el.child(h_flex().flex_wrap().gap(SPAZIO.s).children(filtri)))
        .child(h_flex().flex_wrap().gap(SPAZIO.s).children(stati)))
      .child(h_flex().flex_none().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s).gap(SPAZIO.m).items_center().border_b(1).border_color(t.border)
        .text_size(TESTO.nota).text_color(t.muted)
        .child(ferma(div().id(`scheda-${pre}tutte`)).cursor_pointer().child(this.casella(t, tutte))
          .on_click((_e, cx) => { this.sel = { righe: tutte ? [] : visti, ancora: null }; this.punta(); cx.notify(); }))
        .children(d.colonne.map(colonna))
        .child(this.piena ? div().flex_1().min_w(0).child("Nota") : div().w(ICONA_MISURA.piccola).flex_none())
        .child(div().w(STATO).flex_none().child("Scelta")))
      .child(div().id(`scheda-${pre}elenco`).flex_1().min_h(0).px(MARGINE).py(SPAZIO.s)
        .on_mouse_down("left", (e, cx) => { this.premuto = e; cx.stop_propagation(); })
        .child(l.length
          ? uniform_list(`scheda-${pre}righe`, l.length, (i) => String(l[i].n), (tratto) => l.slice(tratto.start, tratto.end).map(riga)).size_full()
            .on_item_click((k, cx) => this.premi(Number(k), cx))
          : div().p(SPAZIO.m).text_size(TESTO.corpo).text_color(t.muted).child("Nessuna riga con questi filtri.")))
      .child(v_flex().flex_none().px(MARGINE + SPAZIO.m).py(SPAZIO.l).gap(SPAZIO.m).border_t(1).border_color(t.border)
        .child(h_flex().gap(SPAZIO.m).items_center().when(conPerche, (el) => el.min_h(PULSANTE.piccolo))
         .child(div().id(`scheda-${pre}selezione`).flex_1().min_w(0).whitespace_normal().text_size(TESTO.etichetta).text_color(nascoste ? t.blocked : t.muted)
          .child(scelta.quante ? `${scelta.quante === 1 ? d.righe[this.sel.righe[0] - 1]?.[d.colonne[0].id] : `${scelta.quante} selezionate`}${scelta.somma ? ` · ${scelta.somma}` : ""}${nascoste ? ` · ${nascoste} fuori dai filtri` : ""}`
            : conPerche ? "Clicca una riga per leggere il perché e scriverle una nota."
            : "Seleziona le righe: Shift per un intervallo, Cmd o Ctrl per aggiungerne. Con una sola puoi scriverle una nota."))
         .when(Boolean(perche?.link), (el) => el.child(this.bottone(t, `scheda-${pre}link`, `Apri ${perche.sito}`,
          (_e, cx) => { cx.spawn(async () => { await apriFile(perche.link); }); }))))
        .when(alto > 0, (el) => el.child(div().id(`scheda-${pre}posto`).h(alto).max_w(PERCHE_LARGO).overflow_y_scroll()
          .when(Boolean(perche?.perche), (x) => x.child(div().id(`scheda-${pre}perche`).whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(perche.perche)))))
        .when(this.notaDi !== null, (el) => el.child(campo(`scheda-${pre}nota`, this.campo)))
        .when(conPerche && this.notaDi === null, (el) => el.child(div().h(PULSANTE.piccolo + 2)))
        .child(h_flex().flex_wrap().gap(SPAZIO.s)
          .children(d.azioni.map((a) => this.bottone(t, `scheda-${pre}a-${a.id}`, a.nome, (_e, cx) => this.scegli(a.id, cx), { spento: !scelta.quante, attenzione: a.tono === "attenzione" })))
          .child(this.bottone(t, `scheda-${pre}a-nessuna`, "Togli scelta", (_e, cx) => this.scegli(null, cx), { spento: !scelta.quante }))
          .when(quante > 0, (el) => el.child(this.bottone(t, `scheda-${pre}accetta`, quante === 1 ? "Accetta la proposta" : `Accetta le ${quante} proposte`, (_e, cx) => this.accetta(prese, cx)))))
        .child(campo(`scheda-${pre}generale`, this.generale))
        .child(ferma(h_flex().id(`scheda-${pre}manda`)).h(PULSANTE.grande).items_center().justify_center().rounded(RAGGIO.riga)
          .text_size(TESTO.riga).font_semibold().bg(primo ? t.accent : t.raised).text_color(primo ? t.accent_foreground : pronto ? t.foreground : t.dim)
          .when(pronto, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)).on_click((_e, cx) => this.manda(cx)))
          .child(this.mando ? "Mando…" : this.mandata ? "Mandata · Manda di nuovo" : this.persa ? `Riprova · ${quanto}` : quanto ? `Manda ad Arturo · ${quanto}` : "Manda ad Arturo"))
        .child(div().whitespace_normal().text_size(TESTO.nota).text_color(troppo || this.persa ? t.blocked : t.dim)
          .child(this.persa && !troppo ? this.persa : troppo ? `Troppo lungo: ${testo.length} caratteri su ${TESTO_SCHEDA_MAX}. Accorcia le note.`
            : "Il pannello non esegue niente: scelte e note arrivano nella sessione come messaggio.")));
  }
}

// La stessa scheda grande quanto la finestra (24/12/2026, #7805): un dialogo, aperto da apriPiena.
export class SchedaPiena extends Laterale {
  init(_p, cx) {
    this.piena = true;
    this.da = props().da;  // filtri, ordine e selezione del pannello
    this.comincia(cx);
    cx.timer.after(150, () => this.handle.focus());
  }

  vistaGia() { return true; }
  aperta() { return Boolean(this.scheda); }
  misura() {}
  largo() { return this.larga; }
  chiudi() { closeOverlay(props().overlay); }

  // Passa di qui ogni chiusura, anche Esc: il pannello riprende da dove si è arrivati.
  close() {
    if (!this.scheda) return;
    this.salvaNote();
    setShared("arturo.scheda.torna", { chiave: this.mia(), vista: this.vista, sel: this.sel, mandata: this.mandata, mando: this.mando, quando: Date.now() });
  }

  // la larghezza in px del layout, per sapere se un clic cade sulla casella: qui non la dà il nodo "pannello"
  render() { return (this.scheda ? this.disegna(theme()) : v_flex().id("schedapiena").size_full().bg(theme().chrome)).on_size_change((m) => { this.larga = m.width; }); }
}
