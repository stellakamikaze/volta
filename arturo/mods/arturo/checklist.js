// La checklist della ripartenza (17/11/2026). Federico: "voglio poter vedere una checklist con spazio per
// eventuali note per poter indicare ad Arturo e Volta su cosa lavorare", e poi "vorrei si vedesse in
// sovrimpressione con un pulsante cliccabile, in maniera semplice". /inizio scrive l'elenco numerato
// (ripartenza-scrivi.py della config), la sonda lo porta in s.ripartenza, e la checklist compare da sola:
//
//   ripartenza  blocco sovrapposto alla sessione (floating del blocco "main" in layouts/arturo.json, in basso a
//               destra), per la sessione davanti finché la scelta non parte o la persona non la nasconde.
//               I dati arrivano da shared arturo.volta.davanti (volta.js davanti()).
//   checklist   lo stesso elenco come dialogo, da ⌘⇧S, dal pulsante della testata e dalla carta della Coda,
//               anche dopo "Nascondi". I dati arrivano nei props (volta.js checklist()).
//
// Una riga: casella, numero e testo sono un bersaglio solo; "Nota" apre il campo sotto. "Manda alla sessione"
// scrive la scelta nella sessione come se l'avesse scritta la persona ("Lavora su 2 5. Note: 7: …"), con lo
// stesso comando della Coda (comandoRisposta): la barra sceglie il canale. NocoDB non cambia. Invio manda;
// nel dialogo Esc con qualcosa di scelto avvisa e solo la seconda chiude.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared, setShared } from "herdr";
import { ICONA } from "./comuni.js";
import { vociRipartenza, testoChecklist, comandoRisposta, nomeProgetto, TESTO_NUOVA_MAX } from "./sessioni.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE } from "./misure.js";

// La casella è un bersaglio da cliccare, come quella dei todo (todo.js, DESIGN.md: 18 px, raggio 5).
const CASELLA = 18;
// Il blocco sovrapposto: largo quanto una colonna di lettura, l'elenco scorre oltre ALTO px.
const LARGO = 440;
const ALTO = 420;

// `s`: { chiave, sessionId, titolo, progetto, ripartenza }, da checklist() di volta.js.
export function apriChecklist(s) {
  openOverlay({ mod: "arturo", props: { parte: "checklist", sessione: s }, kind: "dialog", width: 720, height: 0.82 });
}

// Il segno su una sessione (shared arturo.checklist.<chi>): { [sessionId]: quando della ripartenza }.
const segna = (chi, s) => setShared(`arturo.checklist.${chi}`, { ...(shared(`arturo.checklist.${chi}`) ?? {}), [s.sessionId]: s.ripartenza?.quando });

export class Checklist {
  init(_p, cx) {
    this.galleggia = props()?.parte === "ripartenza";
    this.chi = null;      // sessionId + quando della ripartenza mostrata: se cambia, le scelte ripartono
    this.handle = cx.focus_handle();
    // il campo della nota in fondo nasce qui: InputState.new dentro render() non dà un campo
    this.generale = InputState.new({ placeholder: "Una nota per tutto l'elenco (facoltativa)" });
    this.generale.on("change", (_e, cx) => { this.esci = false; cx.notify(); });
    this.generale.on("submit", () => this.manda());
    if (!this.galleggia) {
      this.prepara(props()?.sessione ?? {});
      cx.timer.after(150, () => this.handle.focus());
    } else {
      // la sessione davanti cambia sotto il blocco: le scelte ripartono qui, nel timer, perché i campi
      // (InputState) nascono solo fuori da render()
      cx.timer.every(500, (cx) => {
        const s = this.davanti();
        const chi = s ? `${s.sessionId}:${s.ripartenza.quando}` : null;
        if (chi === this.chi) return;
        if (s) this.prepara(s);
        else this.chi = null;
        cx.notify();
      });
    }
  }

  // Le scelte di una sessione: caselle, un campo nota per riga (si vede dopo "+ Nota") e la nota in fondo.
  prepara(s) {
    this.s = s;
    this.r = s.ripartenza ?? {};
    this.voci = vociRipartenza(this.r);
    this.chi = `${s.sessionId}:${this.r.quando}`;
    this.spunte = new Set();
    this.aperte = new Set();
    this.esci = false;
    this.generale.set_value("");
    this.note = {};
    for (const v of this.voci) {
      const x = InputState.new({ placeholder: "Nota per questa riga" });
      x.on("change", (_e, cx) => { this.esci = false; cx.notify(); });
      x.on("submit", () => this.manda());
      this.note[v.n] = x;
    }
  }

  // Il blocco sovrapposto: la sessione davanti, se ha una ripartenza non mandata né nascosta.
  davanti() {
    const d = shared("arturo.volta.davanti");
    const r = d?.ripartenza;
    if (!d?.sessionId || !r || !vociRipartenza(r).length) return null;
    for (const chi of ["mandate", "nascoste"]) if (shared(`arturo.checklist.${chi}`)?.[d.sessionId] === r.quando) return null;
    return { chiave: d.chiave, sessionId: d.sessionId, titolo: d.titolo, progetto: d.progetto, ripartenza: r };
  }

  chiudi() { if (!this.galleggia) closeOverlay(props().overlay); }

  scelte() {
    const out = {};
    for (const v of this.voci) out[v.n] = { spunta: this.spunte.has(v.n), nota: this.note[v.n]?.value() ?? "" };
    return out;
  }

  testo() { return testoChecklist(this.r, this.scelte(), this.generale?.value() ?? ""); }

  // Prima il comando e il segno "mandata", poi la chiusura: un overlay chiuso ferma il suo codice.
  manda() {
    const testo = this.testo();
    if (!testo || testo.length > TESTO_NUOVA_MAX || !this.s.chiave) return;
    run(comandoRisposta(this.s.chiave, testo));
    if (this.s.sessionId) segna("mandate", this.s);
    this.chiudi();
  }

  nascondi(cx) {
    if (this.s?.sessionId) segna("nascoste", this.s);
    cx.notify();
  }

  gira(n, cx) {
    if (this.spunte.has(n)) this.spunte.delete(n);
    else this.spunte.add(n);
    this.esci = false;
    cx.notify();
  }

  // "+ Nota" sulla riga: mostra il campo e gli dà la tastiera.
  apriNota(n, cx) {
    this.aperte.add(n);
    this.note[n]?.focus();
    cx.notify();
  }

  // Esc nel dialogo: chiude subito se non c'è niente da perdere, altrimenti la prima volta avvisa.
  esc(cx) {
    if (!this.testo() || this.esci) return this.chiudi();
    this.esci = true;
    cx.notify();
  }

  render() {
    const t = theme();
    if (this.galleggia) {
      // niente da mostrare, o scelte non ancora pronte (il timer le prepara): il blocco sparisce
      const s = this.davanti();
      if (!s || `${s.sessionId}:${s.ripartenza.quando}` !== this.chi) return div();
    }
    const testo = this.testo();
    const troppo = testo.length > TESTO_NUOVA_MAX;
    const pronto = Boolean(testo) && !troppo;
    const testa = [this.s.progetto ? nomeProgetto(this.s.progetto) : "", this.s.titolo].filter(Boolean).join(" · ");
    const elenco = v_flex().gap(SPAZIO.m).children((this.r.filoni ?? []).map((f, i) => this.filone(t, f, i)));
    const corpo = this.galleggia
      ? div().id("ripartenza-corpo").max_h(ALTO).overflow_y_scroll().child(elenco)
      : div().id("checklist-corpo").flex_1().overflow_y_scroll().px(SPAZIO.xxl - SPAZIO.m).pb(SPAZIO.l).child(elenco);
    const radice = this.galleggia
      ? v_flex().id("ripartenza").w(LARGO).px(SPAZIO.l).pt(SPAZIO.m).pb(SPAZIO.s).gap(SPAZIO.m)
      : v_flex().id("checklist").size_full().bg(t.popover);
    return radice.track_focus(this.handle)
      .on_key_down((e, cx) => {
        if (e.key === "escape" && !this.galleggia) this.esc(cx);
        else if (e.key === "enter" && (e.modifiers?.platform || e.modifiers?.control)) this.manda();
        else return;
        cx.stop_propagation();
      })
      .child(this.galleggia
        ? h_flex().gap(SPAZIO.m).items_center()
          .child(v_flex().flex_1().min_w(0)
            .child(div().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child("Su cosa lavoro adesso?"))
            .child(div().truncate().text_size(TESTO.nota).text_color(t.muted).child(testa || "La ripartenza di /inizio")))
          .child(div().id("ripartenza-nascondi").flex_none().px(SPAZIO.m).h(PULSANTE.piccolo).flex().items_center().rounded(RAGGIO.controllo)
            .cursor_pointer().text_size(TESTO.etichetta).text_color(t.muted).hover((st) => st.bg(t.hover))
            .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
            .on_click((_e, cx) => this.nascondi(cx))
            .child("Nascondi"))
        : v_flex().flex_none().px(SPAZIO.xxl).pt(SPAZIO.xxl).pb(SPAZIO.l).gap(SPAZIO.xs + 1)
          .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Su cosa lavoro adesso?"))
          .child(div().truncate().text_size(TESTO.etichetta).text_color(t.muted).child(testa || "La ripartenza di /inizio")))
      .child(corpo)
      .child(this.piede(t, testo, troppo, pronto));
  }

  filone(t, f, i) {
    return v_flex().id(`ck-f-${i}`).gap(SPAZIO.xs)
      .when(Boolean(f.nome), (el) => el.child(div().px(SPAZIO.m).pt(SPAZIO.s).text_size(TESTO.nota).font_semibold().text_color(t.muted).child(f.nome)))
      .children((f.voci ?? []).map((v) => this.riga(t, v)));
  }

  riga(t, v) {
    const preso = this.spunte.has(v.n);
    const nota = this.aperte.has(v.n) ? this.note[v.n] : null;
    const parto = this.r.partenza?.n === v.n;
    // il rientro di marca e nota: casella + spazio + numero, così stanno sotto il testo
    const rientro = CASELLA + SPAZIO.m + 2 + 22 + SPAZIO.m;
    return v_flex().id(`ck-${v.n}`).w_full().px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.xs + 1).rounded(RAGGIO.riga)
      .when(preso, (el) => el.bg(t.raised))
      // casella, numero e testo: un bersaglio solo, senza zone morte fra la casella e il testo
      .child(h_flex().id(`ck-t-${v.n}`).w_full().gap(SPAZIO.m + 2).items_start().cursor_pointer()
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.gira(v.n, cx))
        .child(div().id(`ck-c-${v.n}`).mt(1).size(CASELLA).flex_none().rounded(RAGGIO.controllo - 1).border_1()
          .border_color(preso ? t.accent : t.input).when(preso, (el) => el.bg(t.accent))
          .flex().items_center().justify_center()
          .when(preso, (el) => el.child(svg(ICONA("check")).size(CASELLA - 5).text_color(t.accent_foreground))))
        .child(div().w(22).flex_none().text_size(TESTO.corpo).text_color(t.muted).child(`${v.n}.`))
        .child(div().flex_1().min_w(0).whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground).child(v.testo)))
      .child(h_flex().pl(rientro).gap(SPAZIO.m).items_center().flex_wrap()
        .when(Boolean(v.marca), (e) => e.child(div().text_size(TESTO.nota).text_color(t.muted).child(v.marca)))
        .when(parto, (e) => e.child(div().text_size(TESTO.nota).text_color(t.accent).child("Da dove partirei")))
        .when(!nota, (e) => e.child(div().id(`ck-n-${v.n}`).text_size(TESTO.nota).text_color(t.accent).cursor_pointer()
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
          .on_click((_e, cx) => this.apriNota(v.n, cx))
          .child("+ Nota"))))
      .when(Boolean(nota), (el) => el.child(div().pl(rientro).pt(SPAZIO.xs).child(h_flex().h(30).px(SPAZIO.m).items_center().rounded(RAGGIO.controllo)
        .border_1().border_color(t.accent).bg(t.background)
        .child(Input.new(nota).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground)))));
  }

  piede(t, testo, troppo, pronto) {
    const prese = this.spunte.size;
    const avviso = this.esci ? "Le scelte non sono partite. Esc di nuovo chiude senza mandarle."
      : troppo ? `Troppo lungo: ${testo.length} caratteri su ${TESTO_NUOVA_MAX}. Accorcia le note.`
        : testo ? `Arriva alla sessione: ${testo}` : "Spunta le righe su cui lavorare.";
    return v_flex().flex_none().gap(SPAZIO.m)
      .when(!this.galleggia, (el) => el.px(SPAZIO.xxl).pt(SPAZIO.l).pb(SPAZIO.xl).border_t(1).border_color(t.border))
      .when(this.galleggia, (el) => el.pt(SPAZIO.s))
      .when(!this.galleggia, (el) => el.child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).items_center().rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.raised)
        .child(Input.new(this.generale).flex_1().h_full().text_size(TESTO.corpo).text_color(t.foreground))))
      .child(div().whitespace_normal().text_size(TESTO.nota).text_color(troppo || this.esci ? t.blocked : t.dim).child(avviso))
      // il pulsante: grande e pieno, largo quanto il blocco, perché è l'unico gesto che serve
      .child(div().id("checklist-manda").w_full().h(PULSANTE.grande).flex().items_center().justify_center().rounded(RAGGIO.riga)
        .cursor_pointer().text_size(TESTO.riga).font_semibold()
        .bg(pronto ? t.accent : t.raised).text_color(pronto ? t.accent_foreground : t.dim)
        .when(pronto, (el) => el.hover((st) => st.opacity(0.9)))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click(() => this.manda())
        .child(prese ? `Manda alla sessione · ${prese}` : "Manda alla sessione"))
      .when(!this.galleggia, (el) => el.child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Invio manda · Esc chiude")));
  }
}
