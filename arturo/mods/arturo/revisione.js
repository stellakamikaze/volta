// La finestra "La settimana": i progetti con todo scaduti, quelli che aspettano te e quelli fermi
// da più di sette giorni. "Fai il punto" apre Claude sul progetto con /inizio.
// Si apre dal piede a sinistra, e da sola alla prima apertura di ogni settimana (barra.js).

import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run } from "herdr";
import { annota } from "./registro.js";
import { todo, bello, chiave } from "./dati.js";
import { comandoApri } from "./comandi.js";
import { ICONA, nonLetto } from "./comuni.js";
import { revisione, FERMO_GG } from "./settimana.js";
import { SPAZIO, RAGGIO, TESTO, ICONA_MISURA } from "./misure.js";

const MOSTRA = 5;

const LISTE = [
  { tipo: "scaduti", titolo: "Con todo scaduti", vuoto: "Nessun todo scaduto." },
  { tipo: "te", titolo: "Aspettano te", vuoto: "Nessun progetto aspetta una tua risposta." },
  { tipo: "fermi", titolo: `Fermi da più di ${FERMO_GG} giorni`, vuoto: "Nessun progetto fermo." },
];

export function apriRevisione() {
  openOverlay({ mod: "arturo", props: { parte: "settimana" }, kind: "dialog", width: 640, height: 0.82 });
}

export class Settimana {
  init(_p, cx) {
    this.liste = null;
    this.errore = null;
    this.tutti = {};
    this.handle = cx.focus_handle();
    cx.timer.after(150, () => this.handle.focus());
    this.leggi(cx);
  }

  leggi(cx) {
    this.errore = null;
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await todo(["--json"]);
      if (r.ok) this.liste = revisione(r.json);
      else { this.errore = r.errore; annota("settimana", r.errore); }
      cx.notify();
    });
  }

  chiudi() { closeOverlay(props().overlay); }

  riga(t, v) {
    const k = chiave(v.progetto);
    return h_flex().id(`r-${k}`).px(SPAZIO.l).py(SPAZIO.m).gap(SPAZIO.l).items_center().rounded(RAGGIO.riga).hover((s) => s.bg(t.hover))
      .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
        .child(div().truncate().text_size(TESTO.riga).text_color(t.foreground).child(bello(v.progetto)))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(v.motivo)))
      .child(div().id(`r-punto-${k}`).flex_none().px(SPAZIO.m + 2).py(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer()
        .text_size(TESTO.etichetta).text_color(t.accent).border_1().border_color(t.border)
        .hover((s) => s.bg(t.selected))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        // il progetto lo apre la barra: la finestra manda il comando e si chiude (apri.js)
        .on_click(() => { run(comandoApri(k)); this.chiudi(); })
        .child("Fai il punto"));
  }

  lista(t, { tipo, titolo, vuoto }) {
    const l = this.liste[tipo];
    const aperta = this.tutti[tipo];
    const mostrati = aperta ? l : l.slice(0, MOSTRA);
    return v_flex().gap(SPAZIO.xs)
      .child(h_flex().px(SPAZIO.l).pb(SPAZIO.xs).gap(SPAZIO.m).items_center()
        .child(div().flex_1().text_size(TESTO.corpo).font_semibold().text_color(tipo === "scaduti" && l.length ? t.blocked : t.foreground).child(titolo))
        .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(String(l.length))))
      .when(!l.length, (el) => el.child(div().px(SPAZIO.l).py(SPAZIO.s).text_size(TESTO.etichetta).text_color(t.dim).child(vuoto)))
      .children(mostrati.map((v) => this.riga(t, v)))
      .when(l.length > MOSTRA, (el) => el.child(h_flex().id(`r-altri-${tipo}`).px(SPAZIO.l).py(SPAZIO.s + 2).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer()
        .text_size(TESTO.etichetta).text_color(t.muted).hover((s) => s.bg(t.hover).text_color(t.foreground))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => { this.tutti[tipo] = !aperta; cx.notify(); })
        .child(svg(ICONA(aperta ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola))
        .child(aperta ? "Mostra meno" : `Mostra gli altri ${l.length - MOSTRA}`)));
  }

  render() {
    const t = theme();
    let corpo;
    if (this.errore) corpo = div().px(SPAZIO.l).child(nonLetto(t, "settimana-riprova", "Non riesco a leggere i todo adesso.", (_e, cx) => this.leggi(cx), this.errore));
    else if (!this.liste) corpo = div().px(SPAZIO.l).text_size(TESTO.corpo).text_color(t.muted).child("Leggo i progetti…");
    else if (!LISTE.some((x) => this.liste[x.tipo].length)) corpo = div().px(SPAZIO.l).text_size(TESTO.corpo).text_color(t.muted).child("Tutto in ordine: niente da guardare questa settimana.");
    else corpo = v_flex().gap(SPAZIO.xl).children(LISTE.map((x) => this.lista(t, x)));
    return v_flex().id("settimana").track_focus(this.handle).size_full().p(SPAZIO.xxl).gap(SPAZIO.l).bg(t.popover)
      .on_key_down((e, cx) => { if (e.key === "escape") { this.chiudi(); cx.stop_propagation(); } })
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("La settimana"))
        .child(div().whitespace_normal().text_size(TESTO.corpo).text_color(t.muted)
          .child("I progetti da guardare. Fai il punto apre Arturo sul progetto e ti dice da dove ripartire.")))
      .child(v_flex().id("settimana-elenco").flex_1().min_h(0).overflow_y_scrollbar().child(corpo))
      .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Esc chiude"));
  }
}
