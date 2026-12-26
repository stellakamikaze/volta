// "Cosa posso chiedere": le richieste da imparare, come pulsanti. Le usa il benvenuto
// e la finestra che si apre da "Cosa posso chiedere" (in basso a sinistra e in alto).

import { div } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared } from "herdr";
import { SUGGERIMENTI, chiedi } from "./aperture.js";
import { suggerimentiCon } from "./sessioni.js";
import { apriFinestra } from "./comuni.js";
import { comandoSuggerimento } from "./comandi.js";
import { SPAZIO, RAGGIO, TESTO } from "./misure.js";

export function apriSuggerimenti() {
  openOverlay({ mod: "arturo", props: { parte: "chiedi" }, kind: "dialog", width: 620 });
}

// Esegue una richiesta nella parte che la chiama: lo fa solo la barra, che resta viva (voce() manda
// il comando).
export function esegui(sug) {
  if (sug.dove === "apri") return apriFinestra();
  return chiedi(sug);
}

// Una richiesta come scheda cliccabile: titolo e una riga che dice cosa succede.
export function voce(t, sug, prima, dopo) {
  return v_flex().id(`s-${sug.id}`).p(SPAZIO.l).gap(SPAZIO.s).rounded(RAGGIO.riquadro).cursor_pointer()
    .border_1().border_color(prima ? t.accent : t.border).bg(prima ? t.selected : t.raised)
    .hover((s) => s.border_color(t.accent))
    .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
    // La richiesta la esegue la barra: qui parte il comando, poi `dopo` chiude la finestra. Un overlay
    // chiuso ferma il suo codice al primo await, e il benvenuto sparisce appena nasce uno spazio: una
    // sessione fatta nascere da qui restava a metà (11/11/2026).
    .on_click(() => { if (sug.dove === "apri") apriFinestra(); else run(comandoSuggerimento(sug.id)); dopo?.(); })
    .child(div().id(`st-${sug.id}`).text_size(TESTO.riga).font_semibold().text_color(t.foreground).child(sug.titolo))
    .child(div().id(`sx-${sug.id}`).whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(sug.testo));
}

export class Chiedi {
  init(_p, cx) {
    this.handle = cx.focus_handle();
    cx.timer.after(150, () => this.handle.focus());
  }

  render() {
    const t = theme();
    const chiudi = () => closeOverlay(props().overlay);
    const coppie = [], sug = suggerimentiCon(SUGGERIMENTI, shared("arturo.capacita"));
    for (let i = 0; i < sug.length; i += 2) coppie.push(sug.slice(i, i + 2));
    return v_flex().id("chiedi").track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.xl).bg(t.popover)
      .on_key_down((e, cx) => { if (e.key === "escape") { chiudi(); cx.stop_propagation(); } })
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Cosa posso chiedere"))
        .child(div().text_size(TESTO.corpo).text_color(t.muted).child("Un clic e la richiesta parte. Puoi anche scriverla con parole tue.")))
      .child(v_flex().gap(SPAZIO.m + 2).children(coppie.map((c) => h_flex().items_stretch().gap(SPAZIO.m + 2).children(c.map((s) =>
        v_flex().flex_1().min_w(0).child(voce(t, s, false, chiudi).flex_1()))))))
      .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Esc chiude"));
  }
}
