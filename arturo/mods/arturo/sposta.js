// "Sposta su un'altra macchina" (12/11/2026: la RAM di una macchina finisce, la sessione
// continua su un'altra). Tre ingressi: il pulsante della testata, per la sessione della scheda in primo
// piano (shared arturo.volta.davanti di volta.js); "Sposta su…" nel menu del tasto destro di una sessione;
// "Sposta tutto su…" sotto "Nasce su" nella barra, per tutte le sessioni in background delle altre
// macchine. I popup sono altre copie del mod: elencano le macchine, chiedono conferma col secondo clic e
// mandano alla barra "arturo.volta-sposta-<chiave>-<macchina>" o "arturo.volta-spostatutto-<macchina>"
// (spostaId e spostaTutto di codasposta.js). Lo spostamento parte subito, anche a metà turno (richiesta dell'11/12/2026:
// "immediatamente, interrompendo il task in corso e facendo handoff"); di là la sessione scrive l'handoff e riprende.
// Lo spostamento vero sta in volta_sposta.py.

import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run } from "herdr";
import { vociMacchina, tastiMenu } from "./comuni.js";
import { titolo, nonSiSposta, alLavoro, spostabili, perSposta, contoTutto, chiave } from "./sessioni.js";
import { SPAZIO, RAGGIO, TESTO, PULSANTE, ICONA_MISURA } from "./misure.js";

// Le regole di Sposta stanno in sessioni.js (pure, provate con node): qui per chi le prende da sposta.js.
export { nonSiSposta, alLavoro, spostabili, perSposta, contoTutto };

export const ICONA_SPOSTA = "mods/arturo/sposta.svg";

// Il comando che sposta la sessione `id` su `macchina` ("qui" per questa).
export const comandoSposta = (macchina, s) => `arturo.volta-sposta-${chiave(s)}-${macchina}`;

// "Sposta tutto su <macchina>": ogni sessione spostabile delle altre macchine (spostabili di sessioni.js).
// "spostatutto" senza trattino: "volta-sposta-tutto-x" si leggerebbe come la sessione "x" su "tutto".
export const comandoSpostaTutto = (macchina) => `arturo.volta-spostatutto-${macchina}`;

// Le macchine dove la sessione `s` può andare: tutte quelle di Volta, tranne la sua.
export const destinazioni = (s, voci) => (voci ?? []).filter((m) => m.host !== (s?.host ?? "qui"));

// `modo` "riprendi" (14/11/2026): Riprendi su… di una sessione di una macchina che non risponde. Stesso popup,
// ma la sessione non si sposta: ne nasce una nuova dall'ultima lettura (riprendiId di volta.js).
export function apriSposta(s, modo = "sposta") {
  openOverlay({ mod: "arturo", props: { parte: "sposta", sessione: s, modo }, kind: "popup", width: 260 });
}
export const comandoRiprendi = (macchina, s) => `arturo.volta-riprendi-${chiave(s)}-${macchina}`;

// "Sposta tutto su…": `sessioni` è l'elenco visibile della barra, già ridotto con perSposta.
export function apriSpostaTutto(sessioni) {
  openOverlay({ mod: "arturo", props: { parte: "spostatutto", sessioni }, kind: "popup", width: 280 });
}

// La pastiglia "Sposta tutto su…" sotto "Nasce su" nella barra, con lo stesso disegno. Niente se Volta non
// conosce altre macchine o se nessuna sessione si può spostare. `coda`: quante aspettano di partire o
// stanno partendo (codaSposta di volta.js); allora dice quante e non riapre il popup.
// Nella colonna c'è solo mentre sposta (22/12/2026): il comando sta in Impostazioni.
export function pastigliaTutto(t, coda = 0) {
  if (!coda) return null;
  return h_flex().child(h_flex().id("sposta-tutto").h(PULSANTE.piccolo).px(SPAZIO.m).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.controllo).text_size(TESTO.etichetta)
    .border_1().border_color(t.border)
    .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
    .child(svg(ICONA_SPOSTA).size(ICONA_MISURA.piccola).text_color(t.working))
    .child(div().id("sposta-tutto-etichetta").text_color(t.working)
      .child(`Sposto ${coda === 1 ? "1 sessione" : `${coda} sessioni`}…`)));
}

export class SceltaSposta {
  init(_p, cx) {
    this.s = props()?.sessione ?? null;
    this.riprendi = props()?.modo === "riprendi";
    this.scelta = null;
    this.at = -1;            // la macchina scelta con le frecce; -1 = nessuna
    this.conInvio = false;   // la conferma si chiede col gesto di prima: Invio o clic
    this.handle = cx.focus_handle();
    cx.timer.after(120, () => this.handle.focus());
  }

  chiudi() { closeOverlay(props().overlay); }

  // Il primo clic (o Invio) sceglie, il secondo sposta. Prima il comando, poi la chiusura: un overlay chiuso
  // ferma il suo codice.
  scegli(m, cx, conInvio = false) {
    if (this.scelta !== m.host) {
      this.scelta = m.host;
      this.conInvio = conInvio;
      return cx.notify();
    }
    run(this.riprendi ? comandoRiprendi(m.host, this.s) : comandoSposta(m.host, this.s));
    this.chiudi();
  }

  render() {
    const t = theme();
    const no = this.riprendi ? null : nonSiSposta(this.s);
    // per riprendere servono macchine che rispondono
    const voci = destinazioni(this.s, vociMacchina()).filter((m) => !this.riprendi || !m.giu);
    const attive = no ? [] : voci;
    const voce = (m) => {
      const scelta = this.scelta === m.host;
      return h_flex().id(`sposta-${m.host}`).h(PULSANTE.piccolo).px(SPAZIO.m + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.controllo)
        .when(!no, (el) => el.cursor_pointer().hover((st) => st.bg(t.hover)).on_click((_e, cx) => this.scegli(m, cx)))
        .when(scelta || (this.scelta === null && m === attive[this.at]), (el) => el.bg(t.selected))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(no || m.giu ? t.dim : t.foreground).child(m.macchina))
        .when(scelta, (el) => el.child(div().flex_none().text_size(TESTO.etichetta).text_color(t.accent).child(`${this.conInvio ? "Invio" : "Clic"} per ${this.riprendi ? "riprendere" : "spostare"}`)))
        .when(!scelta && Boolean(m.giu), (el) => el.child(div().flex_none().text_size(TESTO.nota).text_color(t.dim).child("non risponde")));
    };
    return v_flex().id("scelta-sposta").track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.s).bg(t.popover)
      .on_key_down((e, cx) => tastiMenu(e, cx, { voci: attive, at: this.at, metti: (i) => { this.at = i; this.scelta = null; }, vai: (m) => this.scegli(m, cx, true), chiudi: () => this.chiudi() }))
      .child(h_flex().px(SPAZIO.m + 2).pt(SPAZIO.s).gap(SPAZIO.s + 2).items_center()
        .child(svg(ICONA_SPOSTA).size(ICONA_MISURA.piccola).text_color(t.muted))
        .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(this.riprendi ? "Riprendi su" : "Sposta su")))
      .child(div().px(SPAZIO.m + 2).pb(SPAZIO.xs).truncate().text_size(TESTO.etichetta).text_color(t.foreground).child(this.s ? titolo(this.s) : ""))
      .when(Boolean(no), (el) => el.child(div().px(SPAZIO.m + 2).pb(SPAZIO.xs).whitespace_normal().text_size(TESTO.etichetta).text_color(t.blocked).child(no)))
      .when(this.riprendi, (el) => el.child(div().px(SPAZIO.m + 2).pb(SPAZIO.xs).whitespace_normal().text_size(TESTO.etichetta).text_color(t.dim).child("Nasce una sessione nuova dall'ultima lettura. La conversazione resta sulla macchina spenta.")))
      .when(!no && !this.riprendi && alLavoro(this.s), (el) => el.child(div().px(SPAZIO.m + 2).pb(SPAZIO.xs).whitespace_normal().text_size(TESTO.etichetta).text_color(t.dim).child("Sta lavorando: la interrompo, e di là scrive a che punto è e riprende.")))
      .when(!voci.length, (el) => el.child(div().px(SPAZIO.m + 2).pb(SPAZIO.xs).text_size(TESTO.etichetta).text_color(t.dim).child("Volta non conosce altre macchine.")))
      .child(v_flex().gap(SPAZIO.xs).children(voci.map(voce)));
  }
}

// "Sposta tutto su…": una voce per macchina col conto di quello che ci andrebbe. Il primo clic (o Invio) sceglie e
// dice il conto, il secondo sposta. Una macchina senza niente da portare resta in grigio.
export class SceltaSpostaTutto {
  init(_p, cx) {
    this.sessioni = props()?.sessioni ?? [];
    this.scelta = null;
    this.at = -1;
    this.conInvio = false;
    this.handle = cx.focus_handle();
    cx.timer.after(120, () => this.handle.focus());
  }

  chiudi() { closeOverlay(props().overlay); }

  scegli(m, cx, conInvio = false) {
    if (this.scelta !== m.host) {
      this.scelta = m.host;
      this.conInvio = conInvio;
      return cx.notify();
    }
    run(comandoSpostaTutto(m.host));
    this.chiudi();
  }

  render() {
    const t = theme();
    const macchine = vociMacchina().map((m) => ({ m, c: contoTutto(this.sessioni, m.host) }));
    const attive = macchine.filter(({ m, c }) => c.n > 0 && !m.giu).map(({ m }) => m);
    const voce = ({ m, c }) => {
      const scelta = this.scelta === m.host;
      const vuota = !attive.includes(m);
      return h_flex().id(`sposta-tutto-${m.host}`).h(PULSANTE.piccolo).px(SPAZIO.m + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.controllo)
        .when(!vuota, (el) => el.cursor_pointer().hover((st) => st.bg(t.hover)).on_click((_e, cx) => this.scegli(m, cx)))
        .when(scelta || (this.scelta === null && m === attive[this.at]), (el) => el.bg(t.selected))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(vuota ? t.dim : t.foreground).child(m.macchina))
        .child(div().flex_none().text_size(TESTO.etichetta).text_color(scelta ? t.accent : t.dim)
          .child(scelta ? `${this.conInvio ? "Invio" : "Clic"} per spostare` : m.giu ? "non risponde" : c.testo));
    };
    const scelta = this.scelta ? contoTutto(this.sessioni, this.scelta) : null;
    return v_flex().id("scelta-sposta-tutto").track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.s).bg(t.popover)
      .on_key_down((e, cx) => tastiMenu(e, cx, { voci: attive, at: this.at, metti: (i) => { this.at = i; this.scelta = null; }, vai: (m) => this.scegli(m, cx, true), chiudi: () => this.chiudi() }))
      .child(h_flex().px(SPAZIO.m + 2).pt(SPAZIO.s).gap(SPAZIO.s + 2).items_center()
        .child(svg(ICONA_SPOSTA).size(ICONA_MISURA.piccola).text_color(t.muted))
        .child(div().text_size(TESTO.etichetta).text_color(t.muted).child("Sposta tutto su")))
      .child(div().px(SPAZIO.m + 2).pb(SPAZIO.xs).whitespace_normal().text_size(TESTO.etichetta).text_color(t.dim)
        .child(scelta ? `Sposto ${scelta.testo}. Chi lavora si interrompe, e di là riprende.` : "Le sessioni delle altre macchine, una alla volta."))
      .child(v_flex().gap(SPAZIO.xs).children(macchine.map(voce)));
  }
}
