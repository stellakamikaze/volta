// La checklist della ripartenza (17/11/2026). Federico: "voglio poter vedere una checklist con spazio per
// eventuali note per poter indicare ad Arturo e Volta su cosa lavorare". /inizio scrive l'elenco numerato
// (ripartenza-scrivi.py della config), la sonda lo porta in s.ripartenza, ⌘⇧S (o la testata) apre questo
// dialogo con una casella e una nota per riga. "Manda" scrive la scelta nella sessione come se l'avesse
// scritta la persona ("Lavora su 2 5. Note: 7: …"), con lo stesso comando della Coda (comandoRisposta):
// la barra sceglie il canale, scheda aperta, background o un'altra macchina. NocoDB non cambia: la scelta
// la legge la sessione, come la risposta di FASE 3 di /inizio.
//
// È un'altra copia del mod (dialogo): la sessione arriva nei props, la scelta torna alla barra come
// comando, poi il dialogo si chiude. Tasti: Invio (anche ⌘Invio) manda da ogni campo; Esc chiude, ma con
// qualcosa di scelto o scritto la prima Esc avvisa e solo la seconda chiude (regole-interfaccia: niente
// modifiche perse in silenzio). Casella, numero e testo della riga sono un bersaglio solo.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared, setShared } from "herdr";
import { ICONA } from "./comuni.js";
import { vociRipartenza, testoChecklist, comandoRisposta, nomeProgetto, TESTO_NUOVA_MAX } from "./sessioni.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE } from "./misure.js";

// La casella è un bersaglio da cliccare, come quella dei todo (todo.js, DESIGN.md: 18 px, raggio 5).
const CASELLA = 18;

// `s`: { chiave, sessionId, titolo, progetto, ripartenza }, da checklist() di volta.js.
export function apriChecklist(s) {
  openOverlay({ mod: "arturo", props: { parte: "checklist", sessione: s }, kind: "dialog", width: 720, height: 0.82 });
}

export class Checklist {
  init(_p, cx) {
    const p = props() ?? {};
    this.s = p.sessione ?? {};
    this.r = this.s.ripartenza ?? {};
    this.voci = vociRipartenza(this.r);
    this.spunte = new Set();
    this.note = {};
    this.generale = InputState.new({ placeholder: "Una nota per tutto l'elenco (facoltativa)" });
    this.generale.on("change", (_e, cx) => cx.notify());
    this.generale.on("submit", () => this.manda());
    this.esci = false;   // la prima Esc con qualcosa di scelto avvisa, la seconda chiude
    for (const v of this.voci) {
      const x = InputState.new({ placeholder: "Nota" });
      x.on("change", (_e, cx) => { this.esci = false; cx.notify(); });
      x.on("submit", () => this.manda());
      this.note[v.n] = x;
    }
    this.handle = cx.focus_handle();
    cx.timer.after(150, () => this.handle.focus());
  }

  chiudi() { closeOverlay(props().overlay); }

  scelte() {
    const out = {};
    for (const v of this.voci) out[v.n] = { spunta: this.spunte.has(v.n), nota: this.note[v.n]?.value() ?? "" };
    return out;
  }

  testo() { return testoChecklist(this.r, this.scelte(), this.generale.value()); }

  // Prima il comando e il segno "mandata", poi la chiusura: un overlay chiuso ferma il suo codice.
  manda() {
    const testo = this.testo();
    if (!testo || testo.length > TESTO_NUOVA_MAX || !this.s.chiave) return;
    run(comandoRisposta(this.s.chiave, testo));
    if (this.s.sessionId) setShared("arturo.checklist.mandate", { ...(shared("arturo.checklist.mandate") ?? {}), [this.s.sessionId]: this.r.quando });
    this.chiudi();
  }

  gira(n, cx) {
    if (this.spunte.has(n)) this.spunte.delete(n);
    else this.spunte.add(n);
    this.esci = false;
    cx.notify();
  }

  // Esc: chiude subito se non c'è niente da perdere, altrimenti la prima volta avvisa nel piede.
  esc(cx) {
    if (!this.testo() || this.esci) return this.chiudi();
    this.esci = true;
    cx.notify();
  }

  render() {
    const t = theme();
    const testo = this.testo();
    const troppo = testo.length > TESTO_NUOVA_MAX;
    const pronto = Boolean(testo) && !troppo;
    const testa = [this.s.progetto ? nomeProgetto(this.s.progetto) : "", this.s.titolo].filter(Boolean).join(" · ");
    return v_flex().id("checklist").track_focus(this.handle).size_full().bg(t.popover)
      .on_key_down((e, cx) => {
        if (e.key === "escape") this.esc(cx);
        else if (e.key === "enter" && (e.modifiers?.platform || e.modifiers?.control)) this.manda();
        else return;
        cx.stop_propagation();
      })
      .child(v_flex().flex_none().px(SPAZIO.xxl).pt(SPAZIO.xxl).pb(SPAZIO.l).gap(SPAZIO.xs + 1)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Su cosa lavorare"))
        .child(div().truncate().text_size(TESTO.etichetta).text_color(t.muted).child(testa || "La ripartenza di /inizio"))
        .when(Boolean(this.r.titolo), (el) => el.child(div().truncate().text_size(TESTO.nota).text_color(t.dim).child(this.r.titolo))))
      .child(div().id("checklist-corpo").flex_1().overflow_y_scroll().px(SPAZIO.xxl - SPAZIO.m).pb(SPAZIO.l)
        .child(v_flex().gap(SPAZIO.l).children((this.r.filoni ?? []).map((f, i) => this.filone(t, f, i)))))
      .child(this.piede(t, testo, troppo, pronto));
  }

  filone(t, f, i) {
    return v_flex().id(`ck-f-${i}`).gap(SPAZIO.xs)
      .when(Boolean(f.nome), (el) => el.child(div().px(SPAZIO.m).pt(SPAZIO.s).text_size(TESTO.etichetta).font_semibold().text_color(t.muted).child(f.nome)))
      .children((f.voci ?? []).map((v) => this.riga(t, v)));
  }

  riga(t, v) {
    const preso = this.spunte.has(v.n);
    const nota = this.note[v.n];
    const parto = this.r.partenza?.n === v.n;
    // il rientro di marca, riga sotto e nota: casella + spazio + numero, così stanno sotto il testo
    const rientro = CASELLA + SPAZIO.m + 2 + 22 + SPAZIO.m;
    return v_flex().id(`ck-${v.n}`).w_full().px(SPAZIO.m).py(SPAZIO.m).gap(SPAZIO.s).rounded(RAGGIO.riga)
      .when(preso, (el) => el.bg(t.raised))
      // casella, numero e testo: un bersaglio solo, senza zone morte fra la casella e il testo
      .child(h_flex().id(`ck-t-${v.n}`).w_full().gap(SPAZIO.m + 2).items_start().cursor_pointer()
        .on_click((_e, cx) => this.gira(v.n, cx))
        .child(div().id(`ck-c-${v.n}`).mt(1).size(CASELLA).flex_none().rounded(RAGGIO.controllo - 1).border_1()
          .border_color(preso ? t.accent : t.input).when(preso, (el) => el.bg(t.accent))
          .flex().items_center().justify_center()
          .when(preso, (el) => el.child(svg(ICONA("check")).size(CASELLA - 5).text_color(t.accent_foreground))))
        .child(div().w(22).flex_none().text_size(TESTO.corpo).text_color(t.muted).child(`${v.n}.`))
        .child(div().flex_1().min_w(0).whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground)
          .child(v.id ? `${v.testo} · #${v.id}` : v.testo)))
      .when(Boolean(v.marca) || parto, (el) => el.child(h_flex().pl(rientro).gap(SPAZIO.m).items_center().flex_wrap()
        .when(Boolean(v.marca), (e) => e.child(div().text_size(TESTO.nota).text_color(t.muted).child(v.marca)))
        .when(parto, (e) => e.child(div().text_size(TESTO.nota).text_color(t.accent).child("Da dove partirei")))))
      .when(Boolean(v.sotto), (el) => el.child(div().pl(rientro).whitespace_normal().text_size(TESTO.nota).text_color(t.dim).child(v.sotto)))
      .when(Boolean(nota), (el) => el.child(div().pl(rientro).pt(SPAZIO.xs).child(h_flex().h(30).px(SPAZIO.m).items_center().rounded(RAGGIO.controllo)
        .border_1().border_color(nota.value() ? t.accent : t.border).bg(t.background)
        .child(Input.new(nota).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground)))));
  }

  piede(t, testo, troppo, pronto) {
    const prese = this.spunte.size;
    return v_flex().flex_none().px(SPAZIO.xxl).pt(SPAZIO.l).pb(SPAZIO.xl).gap(SPAZIO.m).border_t(1).border_color(t.border)
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).items_center().rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.raised)
        .child(Input.new(this.generale).flex_1().h_full().text_size(TESTO.corpo).text_color(t.foreground)))
      .child(div().whitespace_normal().text_size(TESTO.nota).text_color(troppo || this.esci ? t.blocked : t.dim)
        .child(this.esci ? "Le scelte non sono partite. Esc di nuovo chiude senza mandarle."
          : troppo ? `Troppo lungo: ${testo.length} caratteri su ${TESTO_NUOVA_MAX}. Accorcia le note.`
          : testo ? `Arriva alla sessione: ${testo}` : "Spunta le righe su cui lavorare o scrivi una nota."))
      .child(h_flex().gap(SPAZIO.m + 2).items_center()
        .child(div().id("checklist-manda").px(14).h(PULSANTE.piccolo + 4).flex().items_center().rounded(RAGGIO.controllo + 1).cursor_pointer()
          .text_size(TESTO.riga - 1).font_semibold()
          .bg(pronto ? t.accent : t.raised).text_color(pronto ? t.accent_foreground : t.dim)
          .when(pronto, (el) => el.hover((st) => st.opacity(0.9)))
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
          .on_click(() => this.manda())
          .child(prese ? `Manda alla sessione · ${prese}` : "Manda alla sessione"))
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Invio manda · Esc chiude")));
  }
}
