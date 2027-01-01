// Il dialogo "Rinomina progetto" (#6681, passo 4): si apre dal menu della tessera, dalla barra della selezione di
// ⌘T (casa.js) o con "arturo.rinomina-<slug>". Un campo col nome nuovo, controllato da rinominaDa di progetti-logica.js
// (gli stessi rifiuti di Nuovo progetto, più lo stesso nome e Miscellanea). Il primo pulsante chiede ad Arturo
// cosa cambierebbe (rinominaProgetto con `prova`, arturo progetti rinomina … --prova) e lo mostra; il secondo è
// il sì della persona e rinomina davvero. Un progetto con la sua cartella nella base Arturo lo rifiuta, e il
// dialogo mostra le sue parole. A rinomina fatta il dialogo scrive shared arturo.rinomina.fatto (la selezione di
// casa.js passa al nome nuovo), manda "arturo.rileggiprogetti" alla barra e si chiude.
// Dal tasto destro sul titolo in alto (`solo`, #6967) lo stesso dialogo cambia il solo nome che si vede: niente
// anteprima, Invio lo salva (titoloProgetto).

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared, setShared, notify } from "herdr";
import { ICONA, clicFuori } from "./comuni.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { rinominaDa, COMANDO_RILEGGI_PROGETTI } from "./progetti-logica.js";
import { nomeNuovo, nomeProgetto, slug } from "./sessioni.js";
import { nomeCentro, rinominaProgetto, titoloProgetto, frasiRinomina } from "./operazioni.js";

// Esc sta fra le regole perché senza lo prende Herdr, che chiude il dialogo al primo colpo anche col nome cambiato (compito.js).
const CONTESTO = "RinominaProgetto";
const TASTI = [{ keystroke: "escape", action: "rinomina.esc", context: CONTESTO }];

// Uno solo aperto.
let aperto = null;
export function apriRinomina(chiave, titolo = "", solo = false) {
  const k = slug(chiave);
  if (!k) return false;
  if (aperto) closeOverlay(aperto);
  aperto = openOverlay({ mod: "arturo", props: { parte: "rinominaprogetto", solo, chiave: k, titolo: titolo || shared("arturo.progetti")?.[k]?.titolo || nomeProgetto(k) }, kind: "dialog", width: 520, modal: true });
  return true;
}

// Il nome di una voce della vista Linee senza una scheda sua (#8087), `k` è la sua chiave. Vuoto torna quello di serie.
export function apriNomeCentro(k, titolo) {
  if (aperto) closeOverlay(aperto);
  aperto = openOverlay({ mod: "arturo", props: { parte: "rinominaprogetto", solo: true, centro: k, chiave: k, titolo }, kind: "dialog", modal: true, width: 520 });
}

export class RinominaProgetto {
  init(_p, cx) {
    this.chiave = props()?.chiave ?? "";
    this.titolo = props()?.titolo ?? this.chiave;
    this.solo = props()?.solo === true;
    this.centro = props()?.centro ?? null;
    this.errore = "";
    this.corso = false;
    this.esci = false;
    // l'anteprima di Arturo per il nome `per` (lo slug): un nome cambiato la spegne
    this.prova = null;
    this.nome = InputState.new({ placeholder: "Il nome nuovo del progetto" });
    this.nome.set_value(this.titolo);
    if (this.solo) this.nome.set_selected_range?.({ start: 0, end: this.titolo.length });
    this.nome.on("change", (_e, cx) => { this.errore = ""; this.esci = false; cx.notify(); });
    this.nome.on("submit", (_e, cx) => this.avanti(cx));
    this.handle = cx.focus_handle();
    cx.bind_keys(TASTI);
    cx.timer.after(200, () => this.nome.focus());
  }

  // Il segno della chiusura: la schermata Progetti che ha aperto il dialogo ridà la tastiera al suo campo (casa.js).
  chiudi() { closeOverlay(props().overlay); }

  // Esc e il clic fuori chiudono; con un nome cambiato la prima volta avvisano, la seconda chiudono.
  annulla(cx) {
    const cambiato = this.nome.value().trim() !== this.titolo;
    if (cambiato && !this.esci && !this.corso) { this.esci = true; this.errore = "Un altro Esc o un clic fuori chiude senza rinominare."; cx.notify(); return; }
    this.chiudi();
  }

  fuori(e, cx) { if (clicFuori(e)) this.annulla(cx); }

  // { slug } del nome scritto, oppure { errore }.
  scelta() {
    const nome = this.nome.value().trim();
    if (!nome && this.centro) return { slug: this.chiave };
    if (!nome) return { errore: "Scrivi il nome nuovo del progetto." };
    if (this.solo) return nomeNuovo(nome) === this.titolo ? {} : { slug: this.chiave };
    return rinominaDa(this.chiave, nome, shared("arturo.progetti"));
  }

  // L'anteprima vale solo per il nome per cui è arrivata.
  provaValida() { const s = this.scelta().slug; return Boolean(s && this.prova?.per === s); }

  // Invio e il pulsante: prima l'anteprima, poi la rinomina vera.
  avanti(cx) {
    if (this.corso) return;
    const d = this.scelta();
    if (d.errore) { this.errore = d.errore; cx.notify(); return; }
    if (this.solo) return d.slug ? this.titola(nomeNuovo(this.nome.value()), cx) : this.chiudi();
    const vero = this.provaValida() && this.prova.ok;
    const titolo = this.nome.value().trim();
    this.corso = true;
    this.errore = "";
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await rinominaProgetto(this.chiave, d.slug, !vero, titolo);
      this.corso = false;
      if (!vero) { this.prova = { ...r, per: d.slug }; cx.notify(); return; }
      if (!r.ok) { this.errore = r.testo; this.prova = null; cx.notify(); return; }
      setShared("arturo.rinomina.fatto", { vecchio: this.chiave, nuovo: d.slug, quando: Date.now() });
      run(COMANDO_RILEGGI_PROGETTI);
      notify({ title: `${this.titolo} ora si chiama ${titolo}`, body: r.avvisi.length ? `Attenzione: ${r.avvisi.join("; ")}.` : `Il nome vecchio resta valido in /inizio.`, level: r.avvisi.length ? "warning" : "info" });
      this.chiudi();
    });
  }

  // Il solo nome che si vede: Arturo lo scrive nella scheda, poi la barra rilegge i progetti.
  titola(titolo, cx) {
    this.corso = true;
    this.errore = "";
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await (this.centro ? nomeCentro(this.centro, titolo) : titoloProgetto(this.chiave, titolo));
      this.corso = false;
      if (!r.ok) { this.errore = r.testo; cx.notify(); return; }
      if (this.centro) setShared("arturo.centro.nome", Date.now());
      else run(COMANDO_RILEGGI_PROGETTI);
      notify({ title: titolo ? `${this.titolo} ora si chiama ${titolo}` : `${this.titolo} torna al nome di serie`, level: "info", timeout: 4000 });
      this.chiudi();
    });
  }

  render() {
    const t = theme();
    const d = this.nome.value().trim() || this.centro ? this.scelta() : {};
    const valida = this.provaValida();
    const pronta = valida && this.prova.ok;
    const acceso = !this.corso && Boolean(d.slug) && !(valida && !this.prova.ok);
    const ultimo = pronta || this.solo;   // il prossimo clic rinomina davvero
    const testo = this.corso ? (ultimo ? "Rinomino…" : "Controllo…") : ultimo ? "Rinomina" : "Controlla";
    const bottone = (id, scritta, azione, forte, on = true) => div().id(id).px(SPAZIO.xl).py(SPAZIO.m).rounded(RAGGIO.riga).text_size(TESTO.corpo)
      .when(forte, (el) => el.font_semibold().bg(on ? t.accent : t.raised).text_color(on ? t.accent_foreground : t.dim))
      .when(!forte, (el) => el.border_1().border_color(t.border).text_color(t.foreground))
      .when(on, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { if (on) azione(cx); })
      .child(scritta);
    // l'anteprima: cosa cambia, oppure il rifiuto di Arturo con le sue parole
    const anteprima = !valida ? null : this.prova.ok
      ? v_flex().id("rp-prova").gap(SPAZIO.xs).p(SPAZIO.l).rounded(RAGGIO.riga).bg(t.raised)
        .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(`${this.chiave} diventa ${this.prova.per}. Cosa cambia:`))
        .children(frasiRinomina(this.prova.righe).map((r) => div().text_size(TESTO.corpo).text_color(t.foreground).child(r)))
      : div().id("rp-rifiuto").whitespace_normal().text_size(TESTO.corpo).text_color(t.blocked).child(this.prova.testo);
    const avviso = this.errore || d.errore || "";
    return v_flex().id("rinomina-progetto").key_context(CONTESTO).track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.xl).bg(t.popover)
      .on_mouse_down_out((e, cx) => this.fuori(e, cx))
      .on_action("rinomina.esc", (_e, cx) => this.annulla(cx))
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child(`Rinomina ${this.titolo}`))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
          .child(this.centro ? "Cambia il nome che vedi in questa vista. Lascia vuoto per tornare a quello di serie."
            : this.solo ? "Cambia il nome che vedi. Todo, appunti e cartella restano dove sono."
            : "Arturo sposta todo, appunti delle sessioni e scheda sotto il nome nuovo. Il nome vecchio resta valido in /inizio.")))
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.raised)
        .child(svg(ICONA("square-pen")).size(ICONA_MISURA.grande).text_color(t.muted))
        .child(Input.new(this.nome).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))
      .when(Boolean(anteprima), (el) => el.child(anteprima))
      .when(Boolean(avviso), (el) => el.child(div().id("rp-avviso").whitespace_normal().text_size(TESTO.corpo).text_color(t.blocked).child(avviso)))
      .child(h_flex().gap(SPAZIO.l).items_center()
        .child(bottone("rp-vai", testo, (cx) => this.avanti(cx), true, acceso))
        .child(bottone("rp-chiudi", "Annulla", () => this.chiudi(), false))
        .child(div().flex_1())
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(this.solo ? "Invio salva · Esc chiude" : "Invio prosegue")));
  }
}
