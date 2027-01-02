// Le azioni sui todo senza passare da Claude: il menu di una riga del pannello Da fare (chi lo fa,
// quando, fermo, nota, scarta) e la finestra "Aggiungi un todo". Gli argomenti vengono da azioni.js.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, notify, setShared, run } from "herdr";
import { annota } from "./registro.js";
import { todo, titoloTodo } from "./dati.js";
import { ICONA, TASTI_CAMPO, avvisoEsci, conAvviso, pericolo, tastiMenu } from "./comuni.js";
import { azioni, aggiungi, fraseGemello, GEMELLO, CHI, PRIORITA, QUANDO } from "./azioni.js";
import { apriSpostaTodo } from "./spostatodo.js";
import { TESTO, SPAZIO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { comandoTodo } from "./comandi.js";
import { codifica } from "./sessioni.js";

// Scrive con `arturo todo`, avvisa com'è andata e fa rileggere barra e pannello. `gemello`: chi dice alla persona che un
// todo quasi uguale c'è già, al posto dell'avviso. `detto`: chi mostra da sé che è scritto, senza avviso.
export async function scrivi(argv, esito, titolo, gemello = null, detto = null) {
  const r = await todo(argv);
  if (r.codice === GEMELLO && gemello) { gemello(fraseGemello(r.errore)); return false; }
  if (r.ok && detto) detto();
  else if (r.ok) notify({ title: esito, body: titolo ? titoloTodo(titolo) : undefined, level: "success", timeout: 4000 });
  else {
    // codice 2: Arturo dice perché non si può, con parole sue. Il resto è un guasto, e va nel registro (#7140)
    const rifiuto = r.codice === 2;
    if (!rifiuto) annota("todo scritto", r.errore);
    notify({ title: rifiuto ? "Non l'ho scritto" : "Non riesco a scrivere sui todo", level: "warning",
      body: !rifiuto ? "Niente è cambiato: riprova fra poco." : /cambiat|aspettavi/i.test(r.errore) ? "Questo todo è cambiato nel frattempo: ho riletto l'elenco, riprova." : r.errore });
  }
  setShared("arturo.scritto", Date.now());
  return r.ok;
}

// `mete`: dove si può spostare, solo dalla vista dei progetti (rami.js). Un popup è un'altra copia del mod e non ha i dati.
export function apriMenu(item, progetto, mete = null) {
  openOverlay({ mod: "arturo", props: { parte: "azioni", todo: item, progetto, ...(mete ? { mete } : {}) }, kind: "popup", width: 300 });
}

export function apriNuovo(progetto, titolo) {
  openOverlay({ mod: "arturo", props: { parte: "nuovo", progetto, titolo }, kind: "dialog", width: 520, modal: true });
}

const fermaClic = (el) => el.on_mouse_down("left", (_e, cx) => cx.stop_propagation());

// Il menu di una riga. Un gesto con una domanda (fermo, nota, scarta) apre il suo campo nel menu.
export class Azioni {
  init(_p, cx) {
    this.item = props()?.todo ?? {};
    this.voci = azioni(this.item);
    this.scelta = null;
    this.at = -1;   // la voce scelta con le frecce; -1 = nessuna
    this.inCorso = false;
    this.mancato = false;   // la scrittura non è riuscita: il campo resta col suo testo (#7885)
    this.esci = false;   // l'avviso di Esc e del clic fuori (conAvviso)
    this.input = InputState.new({ placeholder: "" });
    this.input.on("change", (_e, cx) => { this.esci = false; cx.notify(); });
    this.input.on("submit", (_e, cx) => this.conferma(cx));
    this.handle = cx.focus_handle();
    cx.bind_keys(TASTI_CAMPO);   // Esc
    cx.timer.after(120, () => { if (!this.scelta) this.handle.focus(); });   // una voce già scelta ha dato il fuoco al suo campo
  }

  chiudi() { closeOverlay(props().overlay); }

  scegli(v, cx) {
    if (v.apre) { apriSpostaTodo(this.item, props()?.mete); return this.chiudi(); }
    if (!v.chiede) return this.esegui(v, "", cx);
    this.scelta = v;
    this.mancato = false;
    this.esci = false;
    this.input.set_value(v.chiede.valore ?? "");
    cx.notify();
    cx.timer.after(60, () => this.input.focus());
  }

  conferma(cx) {
    const v = this.scelta;
    if (!v) return;
    const testo = this.input.value().replace(/\s+/g, " ").trim();
    if (v.chiede.obbligo && !testo) return;
    if (testo === v.chiede.valore) return this.chiudi();   // niente è cambiato
    this.esegui(v, testo, cx);
  }

  // Nel campo c'è qualcosa che chiudendo si perde: un testo diverso da quello di partenza, e non già in viaggio.
  scritto() { return Boolean(this.scelta) && !this.inCorso && this.input.value().trim() !== (this.scelta.chiede.valore ?? ""); }

  esegui(v, testo, cx) {
    if (this.inCorso) return;
    this.inCorso = true;
    this.esci = false;
    cx.notify();
    const titolo = this.item.titolo;
    // prima scrive, poi chiude: un overlay chiuso ferma il suo codice al primo await (9/11/2026)
    // dato a Claude, il todo parte: lo fa la barra, che resta viva quando il menu si chiude (#6981)
    const progetto = props()?.progetto;
    cx.spawn(async (cx) => {
      let ok = false;
      try { ok = await scrivi(v.argv(testo), v.esito, titolo); } catch (e) { annota("todo scritto", e); }
      if (ok && v.parte && progetto) run(comandoTodo(progetto, this.item.id, codifica(titolo)));
      if (ok || !testo) return this.chiudi();
      this.inCorso = false;
      this.mancato = true;
      cx.notify();
    });
  }

  render() {
    const t = theme();
    const gruppi = [];
    for (const v of this.voci) {
      const g = gruppi.find((x) => x.nome === v.gruppo) ?? (gruppi.push({ nome: v.gruppo, voci: [] }), gruppi.at(-1));
      g.voci.push(v);
    }
    const lista = gruppi.flatMap((g) => g.voci);
    const nome = (lista, v) => lista.find(([k]) => k === v)?.[1]?.replace(/^(?!Arturo)./, (x) => x.toLowerCase());
    const ora = { "Chi lo fa": nome(CHI, this.item.chi), "Quando": nome(QUANDO, this.item.quando), "Priorità": nome(PRIORITA, this.item.priorita) };
    const voce = (v) => fermaClic(h_flex().id(`m-${v.id}`).h(PULSANTE.piccolo).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .when(this.scelta ? this.scelta.id === v.id : v === lista[this.at], (el) => el.bg(t.selected))
      .hover((s) => s.bg(t.hover))
      .on_click((_e, cx) => this.scegli(v, cx))
      .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(v.id === "scarta" ? pericolo(t) : t.foreground).child(v.etichetta)));
    const campo = this.scelta && v_flex().px(SPAZIO.s + 2).pt(SPAZIO.s + 2).gap(SPAZIO.s + 2)
      .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(this.scelta.chiede.domanda))
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
        .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.corpo).text_color(t.foreground)))
      .when(this.mancato, (el) => el.child(div().whitespace_normal().text_size(TESTO.nota).text_color(t.blocked)
        .child("Non è scritto, e il testo è ancora qui. Invio riprova. Se il todo è cambiato, copia il testo e riapri il menu dalla sua riga.")))
      .child(this.esci ? div().id("azioni-esci").whitespace_normal().text_size(TESTO.nota).text_color(t.blocked).child(avvisoEsci(this.scelta.chiede.fine))
        : div().text_size(TESTO.nota).text_color(t.dim).child(this.inCorso ? "Scrivo…" : "Invio conferma · Esc chiude"));
    return conAvviso(v_flex().id("azioni"), this, () => this.scritto(), true).track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.s + 2).bg(t.popover)
      // col campo aperto Invio e frecce sono del campo; Esc è di conAvviso
      .on_key_down((e, cx) => {
        if (this.scelta) return;
        tastiMenu(e, cx, { voci: lista, at: this.at, metti: (i) => { this.at = i; }, vai: (v) => this.scegli(v, cx), chiudi: () => this.chiudi() });
      })
      .child(div().px(SPAZIO.m + 2).pt(SPAZIO.s).pb(SPAZIO.xs).whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(titoloTodo(this.item.titolo)))
      .children(gruppi.map((g) => v_flex().gap(SPAZIO.xs)
        .child(div().px(SPAZIO.m + 2).pt(SPAZIO.s).text_size(TESTO.nota).font_semibold().text_color(t.dim).child(ora[g.nome] ? `${g.nome} · ora ${ora[g.nome]}` : g.nome))
        .children(g.voci.map(voce))))
      .when(Boolean(campo), (el) => el.child(campo));
  }
}

// La finestra "Aggiungi un todo": il titolo, chi lo fa e quando. Invio aggiunge.
export class Nuovo {
  init(_p, cx) {
    const p = props() ?? {};
    this.progetto = p.progetto;
    this.titolo = p.titolo ?? this.progetto;
    this.chi = "tu";
    this.quando = "settimana";
    this.inCorso = false;
    this.gemello = null;   // la frase sul todo quasi uguale: resta finché il titolo non cambia
    this.input = InputState.new({ placeholder: "Cosa c'è da fare?" });
    this.esci = false;   // l'avviso di Esc e del clic fuori (conAvviso)
    this.input.on("change", (_e, cx) => { this.gemello = null; this.esci = false; cx.notify(); });
    this.input.on("submit", (_e, cx) => this.aggiungi(cx));
    this.input.focus();
    cx.timer.after(300, () => this.input.focus());
    this.handle = cx.focus_handle();
    cx.bind_keys(TASTI_CAMPO);
  }

  chiudi() { closeOverlay(props().overlay); }

  aggiungi(cx) {
    const a = aggiungi({ titolo: this.input.value(), progetto: this.progetto, chi: this.chi, quando: this.quando });
    if (!a || this.inCorso) return;
    this.inCorso = true;
    this.esci = false;
    cx.notify();
    const testo = this.input.value();
    cx.spawn(async (cx) => {
      const ok = await scrivi(a.argv, a.esito, testo, (frase) => { this.gemello = frase; },
        // lo dice il pannello, dove il todo compare: l'avviso copriva "Manda ad Arturo" (29/12/2026, #7990)
        () => setShared("arturo.todo.nuovo", { titolo: testo.replace(/\s+/g, " ").trim(), quando: Date.now() }));
      this.inCorso = false;
      if (ok) this.chiudi();
      else cx.notify();
    });
  }

  scelte(t, nome, opzioni, attuale, metti) {
    return v_flex().gap(SPAZIO.s + 2)
      .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(nome))
      .child(h_flex().gap(SPAZIO.s + 2).children(opzioni.map(([valore, etichetta]) => fermaClic(div().id(`n-${nome}-${valore}`)
        .px(SPAZIO.m + 2).py(SPAZIO.s + 2).rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.corpo)
        .border_1().border_color(valore === attuale ? t.accent : t.border)
        .when(valore === attuale, (el) => el.bg(t.selected))
        .text_color(t.foreground).hover((s) => s.bg(t.hover))
        .on_click((_e, cx) => { metti(valore); cx.notify(); })
        .child(etichetta)))));
  }

  render() {
    const t = theme();
    const pronto = Boolean(aggiungi({ titolo: this.input.value(), progetto: this.progetto }));
    return conAvviso(v_flex().id("nuovo"), this, () => this.input.value().trim() && !this.inCorso).track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.xl).bg(t.popover)
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Aggiungi un todo"))
        .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(this.titolo)))
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
        .child(svg(ICONA("plus")).size(ICONA_MISURA.grande).text_color(t.muted))
        .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))
      .when(Boolean(this.gemello), (el) => el.child(div().id("nuovo-gemello").whitespace_normal().text_size(TESTO.etichetta).text_color(t.blocked).child(this.gemello)))
      .when(this.esci, (el) => el.child(div().id("nuovo-esci").whitespace_normal().text_size(TESTO.etichetta).text_color(t.blocked).child(avvisoEsci("aggiungere il todo"))))
      .child(this.scelte(t, "Chi lo fa", CHI, this.chi, (v) => { this.chi = v; }))
      .child(this.scelte(t, "Quando", QUANDO, this.quando, (v) => { this.quando = v; }))
      .child(h_flex().gap(SPAZIO.m + 2).items_center()
        .child(fermaClic(div().id("nuovo-aggiungi").px(SPAZIO.xl).py(SPAZIO.m).rounded(RAGGIO.riga).cursor_pointer().text_size(TESTO.corpo).font_semibold()
          .bg(pronto ? t.accent : t.raised).text_color(pronto ? t.accent_foreground : t.dim)
          .when(pronto, (el) => el.hover((s) => s.opacity(0.9)))
          .on_click((_e, cx) => this.aggiungi(cx))
          .child(this.inCorso ? "Aggiungo…" : "Aggiungi")))
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Invio aggiunge · Esc chiude")));
  }
}
