// Il dialogo "Nuovo progetto" (22/11/2026): si apre dal pulsante della schermata Progetti (⌘T, casa.js) o con
// "arturo.nuovoprogetto". Due campi, il nome e una riga che dice di cosa si tratta; il pulsante Crea chiede ad
// Arturo la scheda del progetto (nuovoProgetto di operazioni.js, arturo progetti nuovo). Un nome che è già un progetto, o
// un suo nome alternativo, si ferma qui (nuovoDa di progetti-logica.js) e poi in Arturo. A progetto creato il dialogo
// manda "arturo.rileggiprogetti" alla barra, così la tessera compare subito, e si chiude.
// La cartella del codice e la voce nella fonte dei task non nascono qui: le crea la prima sessione che ne ha bisogno.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared, notify } from "herdr";
import { ICONA } from "./comuni.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { nuovoDa, COMANDO_RILEGGI_PROGETTI } from "./progetti-logica.js";
import { nuovoProgetto } from "./operazioni.js";

// Uno solo aperto.
let aperto = null;
export function apriNuovoProgetto() {
  if (aperto) closeOverlay(aperto);
  aperto = openOverlay({ mod: "arturo", props: { parte: "nuovoprogetto" }, kind: "dialog", width: 520 });
  return true;
}

export class NuovoProgetto {
  init(_p, cx) {
    this.errore = "";
    this.corso = false;
    this.nome = InputState.new({ placeholder: "Il nome del progetto" });
    this.cosa = InputState.new({ placeholder: "Di cosa si tratta, in una riga" });
    this.nome.on("change", (_e, cx) => { this.errore = ""; this.esci = false; cx.notify(); });
    this.cosa.on("change", (_e, cx) => { this.errore = ""; this.esci = false; cx.notify(); });
    // Invio crea dal campo dove sei; nel nome, con la riga ancora vuota, passa alla riga
    this.nome.on("submit", (_e, cx) => { if (this.cosa.value().trim()) this.crea(cx); else this.cosa.focus(); });
    this.esci = false;
    this.cosa.on("submit", (_e, cx) => this.crea(cx));
    this.handle = cx.focus_handle();
    cx.timer.after(200, () => this.nome.focus());
  }

  chiudi() { closeOverlay(props().overlay); }

  // Cosa manca per creare, o "" se si può.
  manca() {
    const nome = this.nome.value().trim();
    if (!nome) return "Scrivi il nome del progetto.";
    const d = nuovoDa(nome, shared("arturo.progetti"));
    if (d.errore) return d.errore;
    if (!this.cosa.value().trim()) return "Scrivi in una riga di cosa si tratta: Arturo la mette nella scheda.";
    return "";
  }

  crea(cx) {
    if (this.corso) return;
    const no = this.manca();
    if (no) { this.errore = no; cx.notify(); return; }
    this.corso = true;
    cx.notify();
    const nome = this.nome.value().trim();
    const cosa = this.cosa.value().trim();
    cx.spawn(async (cx) => {
      const r = await nuovoProgetto(nome, cosa);
      this.corso = false;
      if (!r.ok) { this.errore = r.testo; cx.notify(); return; }
      run(COMANDO_RILEGGI_PROGETTI);
      notify({ title: `${r.titolo} è un progetto`, body: "La sua tessera è nella schermata Progetti.", level: "info" });
      this.chiudi();
    });
  }

  render() {
    const t = theme();
    const no = this.nome.value().trim() ? this.manca() : "";
    const campo = (stato, icona) => h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.raised)
      .child(svg(ICONA(icona)).size(ICONA_MISURA.grande).text_color(t.muted))
      .child(Input.new(stato).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground));
    const acceso = !this.corso && !no && Boolean(this.cosa.value().trim());
    const bottone = (id, testo, azione, forte, on = true) => div().id(id).px(SPAZIO.xl).py(SPAZIO.m).rounded(RAGGIO.riga).text_size(TESTO.corpo)
      .when(forte, (el) => el.font_semibold().bg(on ? t.accent : t.raised).text_color(on ? t.accent_foreground : t.dim))
      .when(!forte, (el) => el.border_1().border_color(t.border).text_color(t.foreground))
      .when(on, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { if (on) azione(cx); })
      .child(testo);
    const avviso = this.errore || no;
    return v_flex().id("nuovo-progetto").track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.xl).bg(t.popover)
      // Esc chiude; con qualcosa di scritto il primo Esc avvisa e il secondo chiude
      .on_key_down((e, cx) => {
        if (e.key !== "escape") return;
        cx.stop_propagation();
        const scritto = Boolean(this.nome.value().trim() || this.cosa.value().trim());
        if (scritto && !this.esci && !this.corso) { this.esci = true; this.errore = "Premi di nuovo Esc per chiudere senza creare il progetto."; cx.notify(); return; }
        this.chiudi();
      })
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Nuovo progetto"))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
          .child("Arturo crea la scheda del progetto, e la tessera compare fra i progetti. La cartella del codice nasce quando serve.")))
      .child(v_flex().gap(SPAZIO.l).child(campo(this.nome, "folder")).child(campo(this.cosa, "square-pen")))
      .when(Boolean(avviso), (el) => el.child(div().id("np-avviso").whitespace_normal().text_size(TESTO.corpo).text_color(t.blocked).child(avviso)))
      .child(h_flex().gap(SPAZIO.l).items_center()
        .child(bottone("np-crea", this.corso ? "Creo…" : "Crea", (cx) => this.crea(cx), true, acceso))
        .child(bottone("np-chiudi", "Annulla", () => this.chiudi(), false))
        .child(div().flex_1())
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Invio crea")));
  }
}
