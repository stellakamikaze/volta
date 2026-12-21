// Il pannello laterale di destra (21/12/2026): "Da fare" (todo.js) e, quando la sessione davanti ha una scheda, la
// scheda al suo posto. Una scheda è un elenco preparato da Claude con volta_scheda.py: si cerca, si filtra, si
// ordina, si scelgono righe con clic, Shift e Cmd (Ctrl su Windows), si dà a ognuna un'azione e "Manda ad Arturo"
// porta le scelte nella sessione come messaggio. Il pannello non esegue niente. I calcoli stanno in scheda.js.
//
// La scheda si apre da sola quando ne arriva una nuova; "Da fare" e "Scheda" passano dall'una all'altra. Largo LARGO
// con la scheda, poi torna com'era. Le scelte restano in shared arturo.scheda.scelte finché la scheda non cambia.

import { div, svg, uniform_list } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, shared, setShared, run, layout, readTextFile } from "herdr";
import { cacheVolta } from "./dati.js";
import { Todo } from "./todo.js";
import { ICONA } from "./comuni.js";
import { comandoRiga } from "./sessioni.js";
import { codaMostrata, nodoLayout } from "./tessere.js";
import { SPAZIO, MARGINE, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { leggiScheda, chiaveScheda, mostra, valori, numero, clic, suCasella, segna, proposte, peso, conti, messaggio } from "./scheda.js";

const LARGO = 560;       // il massimo del nodo "pannello"
const NORMALE = 340;       // la misura del nodo "pannello" in layouts/arturo.json
const GIRO_MS = 1000;
const ANCORA_MS = 3000;
const RIGA = 30;
const CASELLA = 16;
const BORDO_CASELLA = MARGINE + SPAZIO.m + CASELLA + SPAZIO.s;  // a sinistra di qui il clic è sulla casella
const STATO = 84;          // la colonna con l'azione scelta
const RICORDA = 20;        // quante schede tengono le loro scelte
const ferma = (el) => el.on_mouse_down("left", (_e, cx) => cx.stop_propagation());

const fileScheda = (sid) => `${cacheVolta("volta-schede")}/${sid}.json`;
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
    this.scheda = null;
    this.di = null;           // la sessione { chiave, sessionId } della scheda
    this.testo = null;        // il file letto, per non rifare niente se non cambia
    this.azzera();
    this.input = InputState.new({ placeholder: "Cerca" });
    this.input.on("change", (_e, cx) => { this.vista.cerca = this.input.value(); cx.notify(); });
    this.handle = cx.focus_handle();
    cx.timer.every(GIRO_MS, (cx) => this.giro(cx));
    this.giro(cx);
  }

  azzera() {
    this.sel = { righe: [], ancora: null };
    this.vista = { cerca: "", filtri: {}, ordine: null, giu: false, stato: null };
    this.mandata = null;
  }

  // La scheda della sessione davanti: il file porta il nome della sessione, su questa macchina.
  giro(cx) {
    const s = codaMostrata(layout()) ? null : shared("arturo.volta.davanti");
    const sid = buonSid(s);
    if (this.leggo) return;
    this.leggo = true;
    cx.spawn(async (cx) => {
      let testo = null;
      try { testo = sid ? await readTextFile(fileScheda(sid)) : null; }
      catch { testo = null; }  // nessuna scheda per questa sessione
      this.leggo = false;
      if (sid) this.di = { chiave: s.chiave, sessionId: sid };
      if (testo !== this.testo) {
        this.testo = testo;
        const d = leggiScheda(testo);
        const altra = (d && chiaveScheda(d)) !== (this.scheda && chiaveScheda(this.scheda));
        this.scheda = d;
        if (altra) { this.azzera(); this.input.set_value(""); }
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
    const prima = Object.entries(shared("arturo.scheda.aperte") ?? {}).filter(([k]) => k !== this.di.sessionId).slice(1 - RICORDA);
    setShared("arturo.scheda.aperte", { ...Object.fromEntries(prima), [this.di.sessionId]: { scheda: chiaveScheda(this.scheda), aperta } });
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

  scelte() { return (shared("arturo.scheda.scelte") ?? {})[chiaveScheda(this.scheda)] ?? proposte(this.scheda); }

  scegli(azione, cx) {
    if (!this.sel.righe.length) return;
    const k = chiaveScheda(this.scheda);
    const altre = Object.entries(shared("arturo.scheda.scelte") ?? {}).filter(([x]) => x !== k).slice(1 - RICORDA);
    setShared("arturo.scheda.scelte", { ...Object.fromEntries(altre), [k]: segna(this.scelte(), this.sel.righe, azione) });
    this.mandata = null;
    cx.notify();
  }

  manda(cx) {
    const testo = messaggio(this.scheda, this.scelte());
    // un doppio clic manda una volta sola; dopo si può rimandare, perché l'invio può fallire (lo dice un avviso)
    if (!testo || Date.now() - (this.mandata ?? 0) < ANCORA_MS) return;
    // la riga di sessione: la barra la scrive nella scheda o in background, e avvisa se non arriva
    run(comandoRiga(this.di.chiave, testo));
    run(`arturo.scheda-mandata-${conti(this.scheda, this.scelte()).reduce((s, a) => s + a.quante, 0)}`);
    this.mandata = Date.now();
    cx.notify();
  }

  // Il clic su una riga. Herdr rifiuta i gestori dentro le righe di un elenco virtuale e on_item_click dà solo la
  // chiave: tasti e posizione vengono dalla pressione che il contenitore ha appena visto (this.premuto).
  premi(n, cx) {
    const m = this.premuto?.modifiers ?? {};
    const casella = suCasella(this.premuto, nodoLayout(layout(), "pannello")?.size?.px, BORDO_CASELLA);
    const visti = mostra(this.scheda, this.vista, this.scelte()).map((x) => x.n);
    this.sel = clic(this.sel, visti, n, { shift: Boolean(m.shift), piu: casella || Boolean(m.platform || m.control) });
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
      .text_color(spento ? t.dim : attenzione ? t.blocked : t.foreground).when(acceso, (el) => el.bg(t.selected))
      .when(!spento, (el) => el.cursor_pointer().hover((s) => s.bg(t.hover)).on_click(azione))
      .child(testo);
  }

  casella(t, piena) {
    return div().size(CASELLA).flex_none().rounded(RAGGIO.controllo - 2).border_1().border_color(piena ? t.accent : t.input)
      .when(piena, (el) => el.bg(t.accent)).flex().items_center().justify_center()
      .when(piena, (el) => el.child(svg(ICONA("check")).size(CASELLA - 4).text_color(t.accent_foreground)));
  }

  disegna(t) {
    const d = this.scheda, v = this.vista, scelte = this.scelte();
    const l = mostra(d, v, scelte);
    const visti = l.map((x) => x.n);
    const sel = new Set(this.sel.righe);
    const tutte = visti.length > 0 && visti.every((n) => sel.has(n));
    const c = conti(d, scelte);
    const fatte = c.reduce((s, a) => s + a.quante, 0);
    const scelta = peso(d, this.sel.righe);
    const nascoste = this.sel.righe.filter((n) => !visti.includes(n)).length;
    const cella = (col, i) => (el) => (i === 0 ? el.flex_1().min_w(0) : el.w(col.largo ?? 84).flex_none()).truncate()
      .when(col.tipo === "numero", (x) => x.text_right());

    const colonna = (col, i) => ferma(cella(col, i)(div().id(`scheda-col-${col.id}`))).cursor_pointer().hover((s) => s.text_color(t.foreground))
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
      const a = d.azioni.find((x) => x.id === scelte[n]);
      return h_flex().w_full().h(RIGA).px(SPAZIO.m).gap(SPAZIO.m).items_center().cursor_pointer().rounded(RAGGIO.controllo)
        .when(sel.has(n), (el) => el.bg(t.selected)).when(!sel.has(n), (el) => el.hover((s) => s.bg(t.hover)))
        .text_size(TESTO.etichetta).text_color(t.foreground)
        .child(this.casella(t, sel.has(n)))
        .children(d.colonne.map((col, i) => cella(col, i)(div()).when(i > 0, (el) => el.text_color(t.muted))
          .child(col.tipo === "numero" ? numero(r[col.id]) : r[col.id] ?? "")))
        .child(div().w(STATO).flex_none().truncate().text_color(!a ? t.dim : a.tono === "attenzione" ? t.blocked : t.accent).child(a?.nome ?? "—"));
    };

    // un filtro per valore: un clic lo accende, un altro lo spegne
    const filtro = (id, testo, acceso, gira) => this.bottone(t, id, testo, (_e, cx) => { gira(); cx.notify(); }, { acceso });
    const filtri = d.colonne.filter((x) => x.filtro).flatMap((col) => valori(d, col.id).map((x, i) => filtro(`scheda-f-${col.id}-${i}`, String(x),
      v.filtri[col.id] === x, () => { v.filtri = { ...v.filtri, [col.id]: v.filtri[col.id] === x ? null : x }; })));
    const stati = [...c.map((a) => [a.id, `${a.nome} ${a.quante}${a.quante && a.somma ? ` · ${a.somma}` : ""}`]), ["nessuna", `Senza scelta ${d.righe.length - fatte}`]]
      .map(([id, testo]) => filtro(`scheda-s-${id}`, testo, v.stato === id, () => { v.stato = v.stato === id ? null : id; }));
    const pronto = fatte > 0, primo = pronto && !this.mandata;

    return v_flex().id("scheda").track_focus(this.handle).size_full().bg(t.chrome).rounded(RAGGIO.riquadro).border_1().border_color(t.border)
      .on_key_down((e, cx) => {
        const m = e.modifiers ?? {};
        if (e.key === "a" && (m.platform || m.control)) this.sel = { righe: visti, ancora: visti[0] ?? null };
        else if (e.key === "escape" && this.sel.righe.length) this.sel = { righe: [], ancora: null };
        else return;
        cx.stop_propagation();
        cx.notify();
      })
      .child(v_flex().flex_none().px(MARGINE + SPAZIO.m).pt(SPAZIO.l).pb(SPAZIO.m).gap(SPAZIO.m)
        .child(h_flex().items_center().gap(SPAZIO.m)
          .child(div().id("scheda-titolo").flex_1().min_w(0).truncate().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child(d.titolo))
          .child(this.bottone(t, "scheda-dafare", "Da fare", (_e, cx) => { this.apri(false); cx.notify(); })))
        .when(Boolean(d.sotto), (el) => el.child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(d.sotto)))
        .child(h_flex().h(PULSANTE.piccolo + 2).px(SPAZIO.m).gap(SPAZIO.s).items_center().rounded(RAGGIO.controllo).border_1().border_color(t.border).bg(t.background)
          .child(svg(ICONA("search")).size(ICONA_MISURA.piccola).flex_none().text_color(t.dim))
          .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground)))
        .when(filtri.length > 0, (el) => el.child(h_flex().flex_wrap().gap(SPAZIO.s).children(filtri)))
        .child(h_flex().flex_wrap().gap(SPAZIO.s).children(stati)))
      .child(h_flex().flex_none().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s).gap(SPAZIO.m).items_center().border_b(1).border_color(t.border)
        .text_size(TESTO.nota).text_color(t.muted)
        .child(ferma(div().id("scheda-tutte")).cursor_pointer().child(this.casella(t, tutte))
          .on_click((_e, cx) => { this.sel = { righe: tutte ? [] : visti, ancora: null }; cx.notify(); }))
        .children(d.colonne.map(colonna))
        .child(div().w(STATO).flex_none().child("Scelta")))
      .child(div().id("scheda-elenco").flex_1().min_h(0).px(MARGINE).py(SPAZIO.s)
        .on_mouse_down("left", (e, cx) => { this.premuto = e; cx.stop_propagation(); })
        .child(l.length
          ? uniform_list("scheda-righe", l.length, (i) => String(l[i].n), (tratto) => l.slice(tratto.start, tratto.end).map(riga)).size_full()
            .on_item_click((k, cx) => this.premi(Number(k), cx))
          : div().p(SPAZIO.m).text_size(TESTO.corpo).text_color(t.muted).child("Nessuna riga con questi filtri.")))
      .child(v_flex().flex_none().px(MARGINE + SPAZIO.m).py(SPAZIO.l).gap(SPAZIO.m).border_t(1).border_color(t.border)
        .child(div().id("scheda-selezione").whitespace_normal().text_size(TESTO.etichetta).text_color(nascoste ? t.blocked : t.muted)
          .child(scelta.quante ? `${scelta.quante} ${scelta.quante === 1 ? "selezionata" : "selezionate"}${scelta.somma ? ` · ${scelta.somma}` : ""}${nascoste ? ` · ${nascoste} fuori dai filtri` : ""}`
            : "Seleziona le righe: Shift per un intervallo, Cmd o Ctrl per aggiungerne."))
        .child(h_flex().flex_wrap().gap(SPAZIO.s)
          .children(d.azioni.map((a) => this.bottone(t, `scheda-a-${a.id}`, a.nome, (_e, cx) => this.scegli(a.id, cx), { spento: !scelta.quante, attenzione: a.tono === "attenzione" })))
          .child(this.bottone(t, "scheda-a-nessuna", "Togli scelta", (_e, cx) => this.scegli(null, cx), { spento: !scelta.quante })))
        .child(ferma(h_flex().id("scheda-manda")).h(PULSANTE.grande).items_center().justify_center().rounded(RAGGIO.riga)
          .text_size(TESTO.riga).font_semibold().bg(primo ? t.accent : t.raised).text_color(primo ? t.accent_foreground : pronto ? t.foreground : t.dim)
          .when(pronto, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)).on_click((_e, cx) => this.manda(cx)))
          .child(this.mandata ? "Mandata · Manda di nuovo" : fatte ? `Manda ad Arturo · ${fatte}` : "Manda ad Arturo"))
        .child(div().whitespace_normal().text_size(TESTO.nota).text_color(t.dim).child("Il pannello non esegue niente: le scelte arrivano nella sessione come messaggio.")));
  }
}
