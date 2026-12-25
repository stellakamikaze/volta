// La finestra "Contesto del progetto": come si forma il contesto che Claude legge quando apri un
// progetto con /inizio. Una sezione per fonte, nell'ordine di lettura: cos'è, perché c'è, il file, la
// data, il peso e le prime righe; "Apri" mostra il file. Il conto sta in contesto.js.
// Si apre dall'icona della testata (il progetto dello spazio aperto), dal menu del tasto destro su un
// progetto della colonna o su una tessera di ⌘T (VOCI_PROGETTO di menusessione.js) e dal menu di una
// sessione. È un dialogo, cioè un'altra copia del mod.

import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, spaces, notify, shared } from "herdr";
import { annota } from "./registro.js";
import { contestoProgetto, apriFile, slug } from "./dati.js";
import { vistaContesto } from "./contesto.js";
import { nomeVisto } from "./sessioni.js";
import { ICONA, nonLetto } from "./comuni.js";
import { TESTO, SPAZIO, RAGGIO, ICONA_MISURA } from "./misure.js";

// `progetto`: lo slug o il nome; senza, quello dello spazio aperto. false se non c'è un progetto.
export function apriContesto(progetto) {
  const s = spaces().find((x) => x.active);
  const p = progetto || (s && !s.machine && s.named ? s.name : null);
  if (!p) {
    notify({ title: "Nessun progetto aperto", body: "Apri un progetto, o usa il tasto destro su un progetto a sinistra.", level: "info", timeout: 4000 });
    return false;
  }
  openOverlay({ mod: "arturo", props: { parte: "contesto", progetto: slug(p) }, kind: "dialog", width: 680, height: 0.84 });
  return true;
}

// La colonna del numero di una fonte.
const NUMERO = 22;

export class Contesto {
  init(_p, cx) {
    this.progetto = props()?.progetto ?? "";
    this.vista = null;
    this.errore = null;
    this.aperte = {};
    this.handle = cx.focus_handle();
    cx.timer.after(150, () => this.handle.focus());
    this.leggi(cx);
  }

  leggi(cx) {
    this.errore = null;
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await contestoProgetto(this.progetto);
      if (r.ok) this.vista = vistaContesto(r.json);
      if (!this.vista) { this.errore = r.errore || "Arturo non ha risposto come mi aspettavo."; annota("contesto", this.errore); }
      cx.notify();
    });
  }

  chiudi() { closeOverlay(props().overlay); }

  fonte(t, f, i) {
    const aperta = Boolean(this.aperte[f.id]);
    const rientro = NUMERO + SPAZIO.m + 2;   // sotto il titolo, dopo il numero e il suo gap
    return v_flex().id(`cx-${f.id}`).px(SPAZIO.l).py(SPAZIO.m + 2).gap(SPAZIO.s + 2).rounded(RAGGIO.riga).border_1().border_color(t.border)
      .child(h_flex().gap(SPAZIO.m + 2).items_start()
        .child(div().flex_none().w(NUMERO).pt(SPAZIO.xs).text_size(TESTO.etichetta).text_color(t.dim).child(`${i + 1}.`))
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
          .child(div().id(`cx-t-${f.id}`).truncate().text_size(TESTO.riga).text_color(f.presente ? t.foreground : t.muted).child(f.titolo))
          .when(Boolean(f.perche), (el) => el.child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(f.perche)))
          .child(div().id(`cx-d-${f.id}`).truncate().text_size(TESTO.etichetta).text_color(f.presente ? t.dim : t.blocked).child(f.dettaglio)))
        .when(f.anteprima.length > 0, (el) => el.child(div().id(`cx-v-${f.id}`).flex_none().px(SPAZIO.m).py(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer()
          .text_size(TESTO.etichetta).text_color(t.muted).hover((s) => s.bg(t.hover))
          .on_click((_e, cx) => { this.aperte[f.id] = !aperta; cx.notify(); })
          .child(aperta ? "Nascondi" : "Anteprima")))
        .when(Boolean(f.percorso), (el) => el.child(div().id(`cx-a-${f.id}`).flex_none().px(SPAZIO.m).py(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer()
          .text_size(TESTO.etichetta).text_color(t.accent).border_1().border_color(t.border).hover((s) => s.bg(t.selected))
          .on_click(() => apriFile(f.percorso))
          .child("Apri"))))
      .when(Boolean(f.percorso), (el) => el.child(div().pl(rientro).truncate().font_family("Atkinson Hyperlegible Mono").text_size(TESTO.nota).text_color(t.dim).child(f.percorso)))
      .when(aperta, (el) => el.child(v_flex().ml(rientro).p(SPAZIO.m).gap(SPAZIO.xs).rounded(RAGGIO.controllo).bg(t.hover)
        .children(f.anteprima.map((r, j) => div().id(`cx-r-${f.id}-${j}`).truncate().font_family("Atkinson Hyperlegible Mono").text_size(TESTO.nota).text_color(t.muted).child(r || " ")))));
  }

  render() {
    const t = theme();
    const v = this.vista;
    const corpo = v
      ? v_flex().id("cx-elenco").flex_1().min_h(0).overflow_y_scrollbar().gap(SPAZIO.m).pr(SPAZIO.s)
        .children(v.fonti.map((f, i) => this.fonte(t, f, i)))
        .when(v.avvisi.length > 0, (el) => el.child(v_flex().gap(SPAZIO.xs).pt(SPAZIO.s).children(v.avvisi.map((a, i) => div().id(`cx-w-${i}`).whitespace_normal().text_size(TESTO.etichetta).text_color(t.blocked).child(a)))))
      : div().id("cx-stato").text_size(TESTO.corpo).text_color(t.muted).whitespace_normal()
        .child(this.errore ? nonLetto(t, "cx-riprova", "Non riesco a leggere il contesto adesso.", (_e, cx) => this.leggi(cx), this.errore) : "Leggo il contesto del progetto…");
    return v_flex().id("contesto").track_focus(this.handle).size_full().p(SPAZIO.xl).gap(SPAZIO.l).bg(t.popover)
      .on_key_down((e, cx) => { if (e.key === "escape") { this.chiudi(); cx.stop_propagation(); } })
      .child(h_flex().gap(SPAZIO.l).items_start()
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.s)
          .child(div().id("cx-titolo").truncate().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child(v ? `Contesto di ${v.titolo && v.titolo !== v.slug ? v.titolo : nomeVisto(this.progetto, shared("arturo.progetti"))}` : "Contesto del progetto"))
          .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
            .child(v ? `Cosa legge Arturo quando apri il progetto, nell'ordine. In tutto: ${v.totale}.` : "Cosa legge Arturo quando apri il progetto.")))
        .child(div().id("cx-chiudi").flex_none().p(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer().hover((s) => s.bg(t.hover))
          .on_click(() => this.chiudi())
          .child(svg(ICONA("x")).size(ICONA_MISURA.piccola).text_color(t.muted))))
      .child(corpo);
  }
}
