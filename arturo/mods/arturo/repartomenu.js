// Il menu del tasto destro su un reparto della colonna e il dialogo del suo nome (#7957, 28/12/2026). Tutti e due sono
// un'altra copia del mod: il gesto parte come comando per la barra (comandoReparto), che lo fa fare alla colonna
// (cambiaReparto di repartiui.js), e la finestra si chiude. I nomi già presi li leggono da shared arturo.reparti.

import { div } from "gpui-kit";
import { h_flex, v_flex, Input, InputState } from "gpui-base";
import { closeOverlay, openOverlay, props, run, shared, theme } from "herdr";
import { elencoReparti, omonimo, titoloPulito } from "./reparti.js";
import { codifica, decodifica } from "./sessioni.js";
import { TASTI_CAMPO, avvisoEsci, conAvviso, pericolo, tastiMenu } from "./comuni.js";
import { PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";

// "arturo.reparto-nuovo-<titolo>", "arturo.reparto-rinomina-<id>[-<titolo>]" (senza titolo torna il nome di serie) e
// "arturo.reparto-elimina-<id>". Id e titolo in esadecimale: un comando non porta spazi, barre né accenti.
export const comandoReparto = (cosa, id, titolo = "") => `arturo.reparto-${[cosa, ...[id, titoloPulito(titolo)].filter(Boolean).map(codifica)].join("-")}`;

// "arturo.reparto-sposta-<id>-<progetto>": il progetto passa in quel reparto, dal menu della vista dei progetti (#8087).
export const comandoInReparto = (id, progetto) => `arturo.reparto-sposta-${codifica(id)}-${codifica(progetto)}`;

// Il comando come lo riceve la barra (senza "arturo."): { cosa, id, titolo }, { cosa: "sposta", id, progetto } o null.
export function leggiComandoReparto(c) {
  const [, cosa, a, b] = /^reparto-(nuovo|rinomina|elimina|sposta)-([0-9a-f]+)(?:-([0-9a-f]+))?$/.exec(String(c ?? "")) ?? [];
  if (!cosa) return null;
  if (cosa === "sposta") return b ? { cosa, id: decodifica(a), progetto: decodifica(b) } : null;
  return cosa === "nuovo" ? { cosa, id: null, titolo: titoloPulito(decodifica(a)) } : { cosa, id: decodifica(a), titolo: titoloPulito(decodifica(b)) };
}

// `r`: il reparto da rinominare ({ id, titolo }); senza, il dialogo ne crea uno.
export function apriNomeReparto(r = null) {
  openOverlay({ mod: "arturo", props: { parte: "nomereparto", id: r?.id ?? null, titolo: r?.titolo ?? "" }, kind: "dialog", width: 440, modal: true });
}

export function apriMenuReparto(r) {
  openOverlay({ mod: "arturo", props: { parte: "menureparto", id: r.id, titolo: r.titolo, mio: r.mio === true }, kind: "popup", width: 230 });
}

export class MenuReparto {
  init(_p, cx) {
    const { id, titolo, mio } = props() ?? {};
    this.r = { id, titolo };
    this.at = -1;
    this.voci = [{ verbo: "rinomina", testo: "Rinomina reparto…" }, { verbo: "nuovo", testo: "Nuovo reparto…" },
      ...(mio ? [{ verbo: "elimina", testo: "Elimina reparto", conferma: "Sì, elimina: i progetti restano" }] : [])];
    this.handle = cx.focus_handle();
    cx.timer.after(120, () => this.handle.focus());
  }

  chiudi() { closeOverlay(props().overlay); }

  // Elimina chiede il secondo clic sulla stessa voce, come nel menu di una sessione. La finestra nuova e il comando
  // vengono prima della chiusura: un overlay chiuso ferma il suo codice.
  scegli(v, cx) {
    if (v.conferma && this.chiedo !== v.verbo) { this.chiedo = v.verbo; return cx.notify(); }
    if (v.verbo === "elimina") run(comandoReparto("elimina", this.r.id));
    else apriNomeReparto(v.verbo === "rinomina" ? this.r : null);
    this.chiudi();
  }

  render() {
    const t = theme();
    return v_flex().id("menu-reparto").track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.xs).bg(t.popover)
      .on_key_down((e, cx) => tastiMenu(e, cx, { voci: this.voci, at: this.at, metti: (i) => { this.at = i; }, vai: (v) => this.scegli(v, cx), chiudi: () => this.chiudi() }))
      .child(div().px(SPAZIO.m + 2).pt(SPAZIO.s).pb(SPAZIO.xs).truncate().text_size(TESTO.etichetta).text_color(t.muted).child(this.r.titolo))
      .children(this.voci.map((v, i) => h_flex().id(`mr-${v.verbo}`).h(PULSANTE.piccolo).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer()
        .when(i === this.at, (el) => el.bg(t.selected))
        .hover((st) => st.bg(t.hover))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.scegli(v, cx))
        .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(v.conferma ? pericolo(t) : t.foreground).child(this.chiedo === v.verbo ? v.conferma : v.testo))));
  }
}

export class NomeReparto {
  init(_p, cx) {
    this.id = props()?.id ?? null;
    this.titolo = props()?.titolo ?? "";
    const d = shared("arturo.reparti");
    this.elenco = d?.aree ? elencoReparti(d.aree, d.ordine) : [];
    this.serie = this.elenco.find((r) => r.id === this.id)?.serie ?? "";   // il nome che torna lasciando vuoto
    this.input = InputState.new({ value: this.titolo, placeholder: this.serie || "Il nome del reparto" });
    if (this.titolo) this.input.set_selected_range?.({ start: 0, end: this.titolo.length });
    this.esci = false;   // l'avviso di Esc e del clic fuori (conAvviso)
    this.input.on("change", (_e, cx) => { this.esci = false; cx.notify(); });
    this.input.on("submit", () => this.conferma());
    this.input.focus();
    cx.timer.after(300, () => this.input.focus());
    this.handle = cx.focus_handle();
    cx.bind_keys(TASTI_CAMPO);
  }

  chiudi() { closeOverlay(props().overlay); }

  // Il reparto che ha già il nome scritto (o quello di serie, col campo vuoto), o null.
  gia() { return omonimo(this.elenco, titoloPulito(this.input.value()) || this.serie, this.id); }

  pronto() { return Boolean(titoloPulito(this.input.value()) || this.serie) && !this.gia(); }

  conferma() {
    if (!this.pronto()) return;
    const nome = titoloPulito(this.input.value());
    if (nome !== this.titolo) run(comandoReparto(this.id ? "rinomina" : "nuovo", this.id, nome));
    this.chiudi();
  }

  render() {
    const t = theme();
    const gia = this.gia(), pronto = this.pronto();
    const nota = !this.id ? "Nasce vuoto: i progetti ce li trascini tu. Le cartelle sul disco non cambiano."
      : this.serie && this.serie !== this.titolo ? `Cambia solo il nome che vedi. Lascia vuoto per tornare a ${this.serie}.` : "Cambia solo il nome che vedi.";
    return conAvviso(v_flex().id("nome-reparto"), this, () => this.input.value().trim() !== this.titolo).track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.l).bg(t.popover)
      .child(div().truncate().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child(this.id ? `Rinomina ${this.titolo}` : "Nuovo reparto"))
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
        .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))
      .child(div().id("nr-avviso").whitespace_normal().text_size(TESTO.etichetta).text_color(gia ? t.blocked : t.dim).child(gia ? `C'è già un reparto ${gia.titolo}: scegli un altro nome.` : nota))
      .when(this.esci, (el) => el.child(div().id("nr-esci").whitespace_normal().text_size(TESTO.etichetta).text_color(t.blocked).child(avvisoEsci(this.id ? "rinominare" : "creare il reparto"))))
      .child(h_flex().gap(SPAZIO.m + 2).items_center()
        .child(div().id("nr-fai").px(SPAZIO.xl).py(SPAZIO.m).rounded(RAGGIO.riga).text_size(TESTO.corpo).font_semibold()
          .bg(pronto ? t.accent : t.raised).text_color(pronto ? t.accent_foreground : t.dim)
          .when(pronto, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)))
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
          .on_click(() => this.conferma())
          .child(this.id ? "Rinomina" : "Crea"))
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Invio conferma · Esc chiude")));
  }
}
