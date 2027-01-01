// Il dialogo "Nuovo progetto" (22/11/2026): si apre dal pulsante della schermata Progetti (⌘T, casa.js) o con
// "arturo.nuovoprogetto". Due campi, il nome e una riga che dice di cosa si tratta; il pulsante Crea chiede ad
// Arturo la scheda del progetto (nuovoProgetto di operazioni.js, arturo progetti nuovo). Un nome che è già un progetto, o
// un suo nome alternativo, si ferma qui (nuovoDa di progetti-logica.js) e poi in Arturo. A progetto creato il dialogo
// manda "arturo.rileggiprogetti" alla barra, così la tessera compare subito, e si chiude.
// La cartella del codice e la voce nella fonte dei task non nascono qui: le crea la prima sessione che ne ha bisogno.
// Sotto i due campi, dove tenere le cose da fare (dovetaskui.js, #6982): la scelta si salva prima di creare il progetto. Con un
// database approvato, a progetto creato, parte la sessione che lo collega (COMANDO_COLLEGA), e con la casella
// della copia privata quella che la accende (COMANDO_COPIA): le fa nascere la barra.
// Tab gira fra campi, scelte e pulsanti nell'ordine disegnato (`pulsanti` e `acceso`, come in comuni.js): su un campo dà la
// tastiera al campo, sul resto alla radice, dove Invio preme la voce col contorno.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared, notify } from "herdr";
import { ICONA, clicFuori, tastiPulsanti, giraPulsanti, premiAcceso, contorno } from "./comuni.js";
import { DoveTask } from "./dovetaskui.js";
import { COMANDO_COLLEGA, COMANDO_COPIA } from "./dovetask-logica.js";
import { registra } from "./registro.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { nuovoDa, COMANDO_RILEGGI_PROGETTI } from "./progetti-logica.js";
import { nuovoProgetto } from "./operazioni.js";

// Esc sta fra le regole perché dentro il campo su più righe il tasto non arriva a on_key_down (compito.js).
const CONTESTO = "NuovoProgetto";
const TASTI = [...tastiPulsanti(CONTESTO), { keystroke: "escape", action: "np.esc", context: CONTESTO }];

// Uno solo aperto.
let aperto = null;
export function apriNuovoProgetto() {
  if (aperto) closeOverlay(aperto);
  aperto = openOverlay({ mod: "arturo", props: { parte: "nuovoprogetto" }, kind: "dialog", width: 520, modal: true });
  return true;
}

export class NuovoProgetto {
  init(_p, cx) {
    this.errore = "";
    this.corso = false;
    this.nome = InputState.new({ placeholder: "Il nome del progetto" });
    this.cosa = InputState.new({ placeholder: "Di cosa si tratta, in una riga" });
    this.nome.on("change", (_e, cx) => this.toccato(cx));
    this.cosa.on("change", (_e, cx) => this.toccato(cx));
    this.nome.on("focus", (_e, cx) => { this.acceso = "np-nome"; cx.notify(); });
    this.cosa.on("focus", (_e, cx) => { this.acceso = "np-cosa"; cx.notify(); });
    // Invio crea dal campo dove sei; nel nome, con la riga ancora vuota, passa alla riga
    this.nome.on("submit", (_e, cx) => { if (this.cosa.value().trim()) this.crea(cx); else this.vaiA("np-cosa"); });
    this.esci = false;
    this.cosa.on("submit", (_e, cx) => this.crea(cx));
    this.handle = cx.focus_handle();
    this.pulsanti = [];
    this.acceso = "np-nome";
    this.visto = Date.now();
    this.senzaDove = false;   // il salvataggio della scelta è caduto una volta: il secondo Crea va avanti senza
    this.dove = new DoveTask();
    this.dove.init(this, cx);
    // a ogni apertura: rileggere keys.json toglie le regole dei mod
    cx.bind_keys(TASTI);
    cx.timer.after(200, () => this.nome.focus());
  }

  // Qualcosa è cambiato: gli avvisi di prima non valgono più.
  toccato(cx) { this.errore = ""; this.esci = false; this.senzaDove = false; cx.notify(); }

  // Una voce della tastiera; `campo`: lo stato del campo di testo che prende il fuoco.
  voce(id, azione, campo = null) { this.pulsanti.push({ id, azione, campo }); }

  // Sposta il contorno. Un Invio ancora giù non preme la voce nuova (PAUSA_INVIO di comuni.js).
  vaiA(id) {
    this.segui = true;   // dovetaskui.js la porta in vista, se è lì
    this.acceso = id;
    this.visto = Date.now();
    const campi = { "np-nome": this.nome, "np-cosa": this.cosa, "np-descrizione": this.dove.campo };
    (campi[id] ?? this.handle).focus();
  }

  gira(verso, cx) { giraPulsanti(this, verso); this.vaiA(this.acceso); cx.notify(); }

  // Esc chiude; con qualcosa di scritto il primo Esc avvisa e il secondo chiude
  annulla(cx, tasto = true) {
    if (tasto) cx.stop_propagation();
    const scritto = Boolean(this.nome.value().trim() || this.cosa.value().trim() || this.dove.scritto());
    if (scritto && !this.esci && !this.corso) { this.esci = true; this.errore = "Un altro Esc o un clic fuori chiude senza creare il progetto."; cx.notify(); return; }
    this.chiudi();
  }

  // Un clic fuori vale Esc, ma arriva anche a ciò che c'è sotto (compito.js).
  fuori(e, cx) { if (clicFuori(e)) this.annulla(cx, false); }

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
      if (!this.senzaDove) {
        const s = await this.dove.salva();
        if (!s.ok) { this.corso = false; this.senzaDove = true; this.errore = `${s.testo} Premi ancora Crea per andare avanti senza salvare la scelta.`; cx.notify(); return; }
      }
      const r = await nuovoProgetto(nome, cosa);
      this.corso = false;
      registra("nuovo progetto", { esito: r.ok ? "ok" : "errore", ...(this.senzaDove ? { azione: "non salvata" } : this.dove.uso) });
      if (!r.ok) { this.errore = r.testo; cx.notify(); return; }
      run(COMANDO_RILEGGI_PROGETTI);
      notify({ title: `${r.titolo} è un progetto`, body: "La sua tessera è nella schermata Progetti.", level: "info" });
      if (this.dove.daCollegare) run(COMANDO_COLLEGA);
      if (this.dove.daCopiare) run(COMANDO_COPIA);
      this.chiudi();
    });
  }

  render() {
    const t = theme();
    const no = this.nome.value().trim() ? this.manca() : "";
    this.pulsanti = [];
    const campo = (id, stato, icona) => { this.voce(id, () => {}, stato); return h_flex().id(id).h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(this.acceso === id ? t.ring : t.border).bg(t.raised)
      .child(svg(ICONA(icona)).size(ICONA_MISURA.grande).text_color(t.muted))
      .child(Input.new(stato).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)); };
    const acceso = !this.corso && !no && Boolean(this.cosa.value().trim());
    const disegna = (id, testo, azione, forte, on) => div().id(id).px(SPAZIO.xl).py(SPAZIO.m).rounded(RAGGIO.riga).text_size(TESTO.corpo)
      .when(forte, (el) => el.font_semibold().bg(on ? t.accent : t.raised).text_color(on ? t.accent_foreground : t.dim))
      .when(!forte, (el) => el.border_1().border_color(t.border).text_color(t.foreground))
      .when(on, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { if (on) azione(cx); })
      .child(testo);
    // i pulsanti sono anche del pezzo di dovetaskui.js
    this.bottone = (id, testo, azione, forte, on = true) => {
      if (on) this.voce(id, azione);
      return contorno(t, id, on && this.acceso === id, t.popover, disegna(id, testo, azione, forte, on));
    };
    const bottone = this.bottone;
    const campi = v_flex().flex_none().gap(SPAZIO.l).child(campo("np-nome", this.nome, "folder")).child(campo("np-cosa", this.cosa, "square-pen"));
    const dove = this.dove.render(t);
    const avviso = this.errore || no;
    const invio = this.acceso === "np-descrizione" ? "Invio va a capo" : ["np-nome", "np-cosa"].includes(this.acceso) ? "Invio crea" : "Invio preme";
    // min_h(0): in una finestra bassa il dialogo si stringe e scorre il pezzo di dovetaskui.js, non si tagliano i pulsanti
    return v_flex().id("nuovo-progetto").key_context(CONTESTO).track_focus(this.handle).w_full().min_h(0).p(SPAZIO.xxl).gap(SPAZIO.xl).bg(t.popover)
      .on_mouse_down_out((e, cx) => this.fuori(e, cx))
      .on_action("pulsanti.avanti", (_e, cx) => this.gira(1, cx))
      .on_action("pulsanti.indietro", (_e, cx) => this.gira(-1, cx))
      .on_action("np.esc", (_e, cx) => this.annulla(cx))
      .on_key_down((e, cx) => {
        if (e.key === "escape") return this.annulla(cx);
        if (e.key === "enter") premiAcceso(this, e, cx);
      })
      .child(v_flex().flex_none().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Nuovo progetto"))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
          .child("Arturo crea la scheda del progetto, e la tessera compare fra i progetti. La cartella del codice nasce quando serve.")))
      .child(campi)
      .when(Boolean(dove), (el) => el.child(dove))
      .when(Boolean(avviso), (el) => el.child(div().id("np-avviso").flex_none().whitespace_normal().text_size(TESTO.corpo).text_color(t.blocked).child(avviso)))
      .child(h_flex().flex_none().gap(SPAZIO.s).items_center()
        .child(bottone("np-crea", this.corso ? "Creo…" : "Crea", (cx) => this.crea(cx), true, acceso))
        .child(bottone("np-chiudi", "Annulla", () => this.chiudi(), false))
        .child(div().flex_1())
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(`Tab gira · ${invio}`)));
  }
}
