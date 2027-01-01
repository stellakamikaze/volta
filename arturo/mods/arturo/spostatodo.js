// "Sposta in un altro progetto" di un todo della vista dei progetti (#8087): si scrive o si sceglie un progetto o un
// sottoprogetto, e Invio sposta. Si apre dal menu della riga (menu.js). È un'altra copia del mod: le mete arrivano nelle
// props, da mete() di linee-logica.js, e scrive lei, come Aggiungi.

import { div } from "gpui-kit";
import { v_flex, h_flex, InputState, Input, ScrollHandle } from "gpui-base";
import { theme, props, closeOverlay, openOverlay } from "herdr";
import { annota } from "./registro.js";
import { titoloTodo } from "./dati.js";
import { sposta } from "./azioni.js";
import { filtraMete } from "./linee-logica.js";
import { scrivi } from "./menu.js";
import { PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";

// Dieci righe in vista, le altre scorrendo.
const ALTO = 10 * (PULSANTE.piccolo + SPAZIO.xs);

export function apriSpostaTodo(item, mete) {
  openOverlay({ mod: "arturo", props: { parte: "spostatodo", todo: item, mete: mete ?? [] }, kind: "dialog", width: 480 });
}

export class SpostaTodo {
  init(_p, cx) {
    this.item = props()?.todo ?? {};
    this.mete = props()?.mete ?? [];
    this.at = 0;
    this.inCorso = false;
    this.scorri = ScrollHandle.new();
    this.input = InputState.new({ placeholder: "Cerca un progetto" });
    this.input.on("change", (_e, cx) => { this.at = 0; cx.notify(); });
    this.input.on("submit", (_e, cx) => this.vai(this.scelte()[this.at], cx));
    this.input.focus();
    cx.timer.after(300, () => this.input.focus());
    this.handle = cx.focus_handle();
  }

  chiudi() { closeOverlay(props().overlay); }

  scelte() { return filtraMete(this.mete, this.input.value(), this.item); }

  // Prima scrive, poi chiude: un overlay chiuso ferma il suo codice. Se non riesce la finestra resta, e l'avviso dice perché.
  vai(m, cx) {
    if (!m || this.inCorso) return;
    this.inCorso = true;
    cx.notify();
    const g = sposta(this.item, m);
    cx.spawn(async (cx) => {
      let ok = false;
      try { ok = await scrivi(g.argv, g.esito, this.item.titolo); } catch (e) { annota("todo scritto", e); }
      this.inCorso = false;
      if (ok) return this.chiudi();
      cx.notify();
    });
  }

  render() {
    const t = theme(), l = this.scelte();
    const voce = (m, i) => h_flex().id(`sp-${m.sotto ?? m.k}`).flex_none().h(PULSANTE.piccolo).px(SPAZIO.m + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .when(i === this.at, (el) => el.bg(t.selected)).hover((st) => st.bg(t.hover))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.vai(m, cx))
      .child(div().flex_1().min_w(0).truncate().text_size(TESTO.corpo).text_color(t.foreground).child(m.nome))
      .when(Boolean(m.dentro), (el) => el.child(div().flex_none().text_size(TESTO.etichetta).text_color(t.dim).child(`dentro ${m.dentro}`)));
    return v_flex().id("sposta-todo").track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.l).bg(t.popover)
      .on_key_down((e, cx) => {
        if (e.key === "escape") this.chiudi();
        else if ((e.key === "down" || e.key === "up") && l.length) {
          this.at = (this.at + (e.key === "down" ? 1 : l.length - 1)) % l.length;
          this.scorri.scroll_to_item(this.at);
        } else return;
        cx.stop_propagation();
        cx.notify();
      })
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Sposta in un altro progetto"))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(titoloTodo(this.item.titolo))))
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
        .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))
      .child(v_flex().id("sposta-elenco").h(ALTO).gap(SPAZIO.xs).overflow_y_scroll().track_scroll(this.scorri).children(l.map(voce))
        .when(!l.length, (el) => el.child(div().text_size(TESTO.corpo).text_color(t.muted).child("Nessun progetto si chiama così. Prova con meno lettere."))))
      .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(this.inCorso ? "Sposto…" : "Invio sposta · frecce per scegliere · Esc chiude"));
  }
}
