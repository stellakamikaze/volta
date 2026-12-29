// La guida di Volta, la finestra di Arturo: quattro passi, con lo schema della finestra e la zona di cui si parla.
// Si apre da sola al primo avvio (shared "arturo.guida") e si riapre da "Guida" in basso a sinistra.
// Frecce o Invio per andare avanti, Esc per chiudere.

import { div, image } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, setShared, shared } from "herdr";
import { conArturo } from "./sessioni.js";
import { punto, tasti, segno } from "./comuni.js";
import { SPAZIO, RAGGIO, TESTO, PULSANTE } from "./misure.js";

// `passo` (da 0) apre la guida a quel punto: "arturo.guida3" dai tasti o da herdr-app do.
export function apriGuida(passo = 0) {
  openOverlay({ mod: "arturo", props: { parte: "guida", passo }, kind: "dialog", width: 680 });
}

// `senza`: il passo quando Arturo non c'è (#7506), col titolo e le righe di ciò che Volta fa da sola; null lo toglie.
export const PASSI = [
  {
    zona: null,
    titolo: "Arturo ha una finestra sua",
    righe: [
      "Scrivi ad Arturo come in una chat. Le regole, la memoria e i todo sono quelli di sempre.",
    ],
    senza: { titolo: "Le tue sessioni in una finestra", righe: ["Scrivi a Claude come in una chat. Ogni conversazione è una riga a sinistra."] },
  },
  {
    zona: "progetti",
    titolo: "Più progetti alla volta",
    righe: [
      () => `Apri un progetto e passa al prossimo: Arturo lavora su tutti insieme. ${tasti().apri} cerca sessioni e progetti, ${tasti().giro} passa da una sessione all'altra.`,
      () => `Quando uno ha bisogno di te, senti un suono e il suo pallino diventa arancio. ${tasti().prossima} ti porta lì. ${tasti().muto} spegne e riaccende il suono.`,
    ],
    senza: {
      titolo: "Più conversazioni alla volta",
      righe: [
        () => `Aprine una e passa alla prossima: Claude lavora su tutte insieme. ${tasti().apri} cerca fra le sessioni, ${tasti().giro} passa da una all'altra.`,
        () => `Quando una ha bisogno di te, senti un suono e il suo pallino diventa arancio. ${tasti().prossima} ti porta lì. ${tasti().muto} spegne e riaccende il suono.`,
      ],
    },
    legenda: true,
  },
  {
    zona: "centro",
    titolo: "Chiudi pure la finestra",
    righe: [
      "Le conversazioni continuano anche a finestra chiusa, e le ritrovi dove le avevi lasciate.",
      () => `${tasti().tessere} mostra le tessere dei progetti, una per progetto: scrivi per cercarne uno, Invio lo apre, Esc torna alla sessione. La prima tessera, Sessione vuota, apre una conversazione da zero.`,
      "Il tasto destro su una tessera, su un progetto o su una sessione a sinistra apre il suo menu: da lì vedi il contesto che Arturo legge.",
    ],
    senza: {
      righe: [
        "Le conversazioni continuano anche a finestra chiusa, e le ritrovi dove le avevi lasciate.",
        () => `${tasti().tessere} apre una conversazione nuova. Con ${tasti().nota} lasci a Claude una nota su un punto della finestra.`,
      ],
    },
  },
  {
    zona: "dafare",
    titolo: "Da fare, accanto ad Arturo",
    righe: [
      () => `I todo del progetto, divisi fra te e Arturo. Col puntatore su una riga, Lavoraci lo affida a un subagente della sessione aperta, o apre una sessione se non c'è, e lo segna in corso; Scarta, premuto due volte, lo toglie dall'elenco; Altro cambia chi lo fa e quando. La spunta sceglie e basta: per i todo scelti, uno o più, in basso premi Segna come fatti, o Lavoraci: nasce una sessione che scrive il piano e lavora finché ogni todo è fatto o aspetta te. Se Arturo ti ha dato una lista con todo di altri progetti, sta in testa: clicca quelle da fare e premi Manda. Con ${tasti().nota} lasci ad Arturo una nota su un punto della finestra: la ritrovi su ogni macchina collegata.`,
      "La settimana, in basso a sinistra, raccoglie i progetti da guardare. Si apre da sola alla prima apertura di ogni settimana.",
      "Cosa posso chiedere ti suggerisce le richieste. A fine giornata scrivi /fine.",
    ],
    senza: null,
  },
];

export const passiCon = (passi, capacita) => (conArturo(capacita) ? passi
  : passi.filter((p) => p.senza !== null).map((p) => ({ ...p, ...p.senza })));

// Lo schema della finestra: tre colonne, la zona del passo accesa. È un disegno in miniatura: le sue barre (alte 5,
// raggio 3, distanti 5) sono fuori dalla scala. Senza Arturo il pannello Da fare non c'è.
function schema(t, zona, arturo) {
  const acceso = (nome) => zona === nome;
  const blocco = (nome, w) => div().h_full().rounded(RAGGIO.controllo).border_1()
    .when(w, (el) => el.w(w)).when(!w, (el) => el.flex_1())
    .border_color(acceso(nome) ? t.accent : t.border)
    .bg(acceso(nome) ? t.selected : t.raised);
  const righe = (n, chiaro, largo) => v_flex().gap(5).p(7).children(Array.from({ length: n }, (_, i) =>
    div().h(5).rounded(3).w(i % 2 ? largo * 0.7 : largo).bg(chiaro ? t.muted : t.border)));
  if (!zona) {
    return v_flex().w(220).h(132).flex_none().items_center().justify_center().gap(SPAZIO.m + 2).rounded(RAGGIO.riga).bg(t.canvas).border_1().border_color(t.border)
      .child(image("mods/arturo/stella.svg").size(54))
      .child(div().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child("Volta"));
  }
  return h_flex().w(220).h(132).flex_none().p(SPAZIO.m).gap(SPAZIO.s + 2).rounded(RAGGIO.riga).bg(t.canvas).border_1().border_color(t.border)
    .child(blocco("progetti", 54).child(righe(5, acceso("progetti"), 36)))
    .child(blocco("centro").child(righe(3, acceso("centro"), 56)))
    .when(arturo, (el) => el.child(blocco("dafare", 50).child(righe(4, acceso("dafare"), 32))));
}

export class Guida {
  init(_p, cx) {
    this.passo = Math.max(0, Math.min(PASSI.length - 1, Number(props()?.passo) || 0));
    this.handle = cx.focus_handle();
    cx.timer.after(150, () => this.handle.focus());
    setShared("arturo.guida.aperta", true);
  }

  chiudi() { closeOverlay(props().overlay); }

  close() { setShared("arturo.guida.aperta", false); }

  render() {
    const t = theme();
    // qui e non in init(): la guida parte dopo 900 ms, e le capacità di Arturo possono arrivare dopo
    const capacita = shared("arturo.capacita");
    const passi = passiCon(PASSI, capacita);
    this.passo = Math.min(this.passo, passi.length - 1);
    const p = passi[this.passo];
    const ultimo = this.passo === passi.length - 1;
    const avanti = (cx) => { if (ultimo) return this.chiudi(); this.passo++; cx.notify(); };
    const indietro = (cx) => { if (this.passo > 0) { this.passo--; cx.notify(); } };
    const tasto = (id, testo, forte, azione) => div().id(id).h(PULSANTE.grande).px(SPAZIO.xl).flex().items_center().rounded(RAGGIO.riga).cursor_pointer()
      .text_size(TESTO.corpo)
      .when(forte, (el) => el.bg(t.accent).text_color(t.accent_foreground).font_semibold().hover((s) => s.opacity(0.9)))
      .when(!forte, (el) => el.border_1().border_color(t.border).text_color(t.foreground).hover((s) => s.bg(t.hover)))
      .on_click((_e, cx) => azione(cx)).child(testo);
    const legenda = h_flex().gap(SPAZIO.xl).pt(SPAZIO.xs)
      .child(h_flex().gap(SPAZIO.s + 2).items_center().child(segno(t.blocked)).child(div().text_size(TESTO.etichetta).text_color(t.foreground).child("ti aspetta")))
      .child(h_flex().gap(SPAZIO.s + 2).items_center().child(segno(t.working, "gira")).child(div().text_size(TESTO.etichetta).text_color(t.foreground).child("sta lavorando")))
      .child(h_flex().gap(SPAZIO.s + 2).items_center().child(punto(t.done)).child(div().text_size(TESTO.etichetta).text_color(t.foreground).child("ha finito")));
    return v_flex().id("guida").track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.xxl).bg(t.popover)
      .on_key_down((e, cx) => {
        if (e.key === "escape") return this.chiudi();
        if (e.key === "right" || e.key === "enter") avanti(cx);
        else if (e.key === "left") indietro(cx);
        else return;
        cx.stop_propagation();
      })
      .child(h_flex().gap(SPAZIO.xxl).items_start()
        .child(schema(t, p.zona, conArturo(capacita)))
        .child(v_flex().w(360).gap(SPAZIO.m + 2)
          .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(`${this.passo + 1} di ${passi.length}`))
          .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child(p.titolo))
          // una riga che nomina un tasto è una funzione: il tasto dipende dal sistema (tasti())
          .children(p.righe.map((r) => div().w(360).whitespace_normal().text_size(TESTO.riga).text_color(t.muted).child(typeof r === "function" ? r() : r)))
          .when(Boolean(p.legenda), (el) => el.child(legenda))))
      .child(h_flex().items_center().gap(SPAZIO.m + 2)
        .child(h_flex().gap(SPAZIO.s + 2).children(passi.map((_, i) => div().h(SPAZIO.s + 2).w(i === this.passo ? SPAZIO.xl : SPAZIO.s + 2).rounded_full()
          .bg(i === this.passo ? t.accent : t.border))))
        .child(div().flex_1())
        .child(tasto("g-salta", ultimo ? "Rileggi" : "Salta", false, (cx) => { if (ultimo) { this.passo = 0; cx.notify(); } else this.chiudi(); }))
        .when(this.passo > 0 && !ultimo, (el) => el.child(tasto("g-indietro", "Indietro", false, indietro)))
        .child(tasto("g-avanti", ultimo ? "Comincia" : "Avanti", true, avanti)));
  }
}
