// "Dove tieni le cose da fare?" dentro Nuovo progetto (#6982, 26/12/2026): la domanda esce una volta sola per persona, poi resta la
// riga "I todo vanno in". Chi usa un database lo descrive a parole e vede tre todo inventati, col campo da cui verrebbe ogni
// parte (volta_esempio.py). Nessuno legge il database: lo collega, dopo Crea, una sessione (`daCollegare`). I conti stanno in dovetask-logica.js.
// Sotto "Su questo computer" una casella, spenta, offre la copia privata su GitHub: non invia niente, dopo Crea apre la sessione
// che mostra cosa esce e chiede il sì (`daCopiare`, arturo copia).
// Serve `arturo progetti dove` (capacità `dove` di config.js): senza, il dialogo resta coi soli due campi.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, TextareaState, Textarea, ScrollHandle } from "gpui-base";
import { exec, appHome } from "herdr";
import { config, conBase, arturo } from "./config.js";
import { ICONA } from "./comuni.js";
import { codifica } from "./sessioni.js";
import { tettoDi, entroDi } from "./tetti.js";
import { DESCRIZIONE_MAX, letturaDove, vistaDove, rigaDove, letturaEsempio, letturaSalva, daSalvare, annuncio, vistaTodo, mancano, nomeStrumento, offreCopia } from "./dovetask-logica.js";
import { SPAZIO, RAGGIO, TESTO, ICONA_MISURA } from "./misure.js";

const RIGHE_MIN = 2, RIGHE_MAX = 5;
const ESEMPIO_CADUTO = "Non riesco a preparare l'esempio: riprova.";
const SCELTE = [["computer", "Su questo computer", "Le tiene Arturo. Non serve niente."],
  ["database", "In un database che uso già", "Notion, Airtable, un foglio di calcolo: lo descrivi a parole."]];

export class DoveTask {
  // `padre`: il dialogo. Dà `voce` e `bottone` (dalla tastiera) e `vaiA(id)`, che sposta il contorno.
  init(padre, cx) {
    this.padre = padre;
    this.dove = null;       // la scelta salvata, letta da Arturo
    this.vista = null;      // "fonte" · "riga" · "domanda"; null = il dialogo di sempre
    this.scelta = "computer";
    this.esempio = null;
    this.approvato = false;
    this.domanda = "";      // cosa manca alla descrizione, o perché l'esempio non c'è
    this.inVolo = null;     // la descrizione mandata, finché non torna
    this.esempi = 0;
    this.collega = false;       // questo Arturo ha `arturo collega`
    this.daCollegare = false;   // salvato un database appena approvato: a progetto creato parte la sessione che lo collega
    this.offre = false;         // la copia privata si può accendere ed è spenta: la casella si vede
    this.copia = false;         // la casella
    this.daCopiare = false;     // creato il progetto, parte la sessione della copia
    this.scroll = ScrollHandle.new();
    this.campo = TextareaState.new({ placeholder: "Una tabella Notion con titolo, cliente, scadenza e uno stato: da fare, in corso, finito" });
    this.campo.set_auto_grow(RIGHE_MIN, RIGHE_MAX);
    // un esempio vale per la descrizione da cui è nato: cambiata quella, il sì cade
    this.campo.on("change", (_e, cx) => { this.esempio = null; this.approvato = false; this.domanda = ""; padre.toccato(cx); });
    this.campo.on("focus", (_e, cx) => { padre.acceso = "np-descrizione"; cx.notify(); });
    cx.spawn(async (cx) => {
      const c = await config();
      if (!c.capacita.dove) return;
      this.py = c.python;
      this.collega = Boolean(c.capacita.collega);
      // insieme alla scelta, ma la domanda non l'aspetta
      if (c.capacita.copia) cx.spawn((cx) => this.leggiCopia(cx));
      const r = await arturo("progetti", ["dove", "--json"], "Arturo non dice dove vanno i todo.");
      this.dove = r.ok ? letturaDove(r.json) : null;
      this.vista = vistaDove(this.dove);
      cx.notify();
    });
  }

  async leggiCopia(cx) {
    const r = await arturo("copia", ["--json"], "Arturo non dice se c'è una copia privata.");
    this.offre = r.ok && offreCopia(r.json);
    cx.notify();
  }

  testo() { return String(this.campo.value() ?? "").trim(); }
  stato() { return { scelta: this.scelta, descrizione: this.testo(), esempio: this.esempio, approvato: this.approvato, prima: this.dove, collega: this.collega }; }
  // Qualcosa di scritto qui che Esc farebbe perdere.
  scritto() { return this.vista === "domanda" && this.scelta === "database" && this.testo() !== (this.dove?.descrizione ?? ""); }

  cambia(cx) {
    this.vista = "domanda";
    this.scelta = this.dove.scelta;
    this.campo.set_value(this.dove.descrizione);
    this.padre.vaiA(`np-dove-${this.scelta}`);
    cx.notify();
  }

  scegli(quale, cx) {
    this.scelta = quale;
    this.padre.vaiA(quale === "database" && !this.esempio ? "np-descrizione" : `np-dove-${quale}`);
    this.padre.toccato(cx);
  }

  giraCopia(cx) { this.copia = !this.copia; this.padre.vaiA("np-copia"); this.padre.toccato(cx); }

  mostra(cx) {
    const testo = this.testo();
    if (this.inVolo || !testo) return;
    this.inVolo = testo;
    this.domanda = "";
    this.esempi++;
    cx.notify();
    cx.spawn(async (cx) => {
      let r = null;
      try { r = await exec(this.py, [`${appHome()}/mods/arturo/volta_esempio.py`, ...entroDi("esempio"), "esempio", codifica(testo)], { timeout: tettoDi("esempio") }); } catch { /* sotto */ }
      this.inVolo = null;
      // la descrizione è cambiata mentre il modello rispondeva: quella risposta non la riguarda più
      if (testo === this.testo()) {
        const e = letturaEsempio(r);
        this.esempio = e.esempio ?? null;
        this.domanda = e.domanda ?? (e.esempio ? "" : ESEMPIO_CADUTO);
        // chi stava qui passa al sì, o torna alla descrizione; chi intanto scrive il nome resta dov'è
        if (["np-esempio", "np-descrizione"].includes(this.padre.acceso)) this.padre.vaiA(this.esempio ? "np-esempio-si" : "np-descrizione");
      }
      cx.notify();
    });
  }

  approva(cx) { this.approvato = true; this.padre.vaiA(this.padre.manca() ? "np-nome" : "np-crea"); cx.notify(); }
  correggi(cx) { this.esempio = null; this.approvato = false; this.padre.vaiA("np-descrizione"); cx.notify(); }

  // Prima di creare il progetto. { ok } anche quando non c'è niente da scrivere.
  async salva() {
    this.daCopiare = this.offre && this.copia && this.scelta === "computer";
    const args = this.vista === "domanda" ? daSalvare(this.stato()) : null;
    if (args) {
      let r = null;
      try {
        const c = await config();
        const [cmd, ...pre] = conBase(c);
        r = await exec(cmd, [...pre, "progetti", "dove", ...args], { cwd: c.base, timeout: tettoDi("arturo_nuovo") });
      } catch { /* letturaSalva dice che non è salvata */ }
      const s = letturaSalva(r);
      if (!s.ok) return s;
      this.dove = s.dove;
      this.daCollegare = this.collega && s.dove.scelta === "database";
    }
    // la scelta è fatta: se il progetto non nasce, il dialogo resta aperto con la riga
    this.uso = { azione: this.vista ?? "senza", ...(this.vista === "domanda" ? { tipo: this.scelta === "database" && !this.approvato && args ? "descritto" : this.scelta, righe: this.esempi } : {}) };
    if (this.vista === "domanda" && this.dove?.scelta) this.vista = "riga";
    return { ok: true };
  }

  // null quando non c'è niente da mostrare. Le voci della tastiera si aggiungono nell'ordine disegnato.
  render(t) {
    if (!this.vista) return null;
    const piccolo = (testo, colore = t.muted) => div().w_full().whitespace_normal().text_size(TESTO.etichetta).text_color(colore).child(testo);
    if (this.vista !== "domanda") {
      const r = rigaDove(this.dove, this.collega);
      return h_flex().id("np-dove").w_full().gap(SPAZIO.m).items_center()
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
          .child(div().whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground).child(`I todo vanno in: ${r.dove}`))
          .when(Boolean(r.nota), (el) => el.child(piccolo(r.nota))))
        .when(this.vista === "riga", (el) => el.child(this.padre.bottone("np-cambia", "Cambia", (cx) => this.cambia(cx), false)));
    }
    const scelta = ([quale, nome, cosa]) => {
      const id = `np-dove-${quale}`, su = this.scelta === quale;
      this.padre.voce(id, (cx) => this.scegli(quale, cx));
      return h_flex().id(id).w_full().p(SPAZIO.l).gap(SPAZIO.l).items_start().rounded(RAGGIO.riga).border_1().cursor_pointer()
        .border_color(this.padre.acceso === id ? t.ring : su ? t.accent : t.border).when(su, (el) => el.bg(t.selected)).hover((s) => s.bg(t.hover))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.scegli(quale, cx))
        .child(div().mt(SPAZIO.xs).size(ICONA_MISURA.piccola).flex_none().rounded_full().border_1().border_color(su ? t.accent : t.muted).flex().items_center().justify_center()
          .when(su, (el) => el.child(div().size(SPAZIO.m).rounded_full().bg(t.accent))))
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
          .child(div().text_size(TESTO.corpo).text_color(t.foreground).child(nome))
          .child(piccolo(cosa)));
    };
    // La casella della copia, sotto "Su questo computer" e in linea col suo testo: vale solo per quella scelta.
    const copia = () => {
      this.padre.voce("np-copia", (cx) => this.giraCopia(cx));
      return h_flex().id("np-copia").w_full().pl(SPAZIO.l * 2 + ICONA_MISURA.piccola).pr(SPAZIO.l).py(SPAZIO.m).gap(SPAZIO.l).items_start().rounded(RAGGIO.riga).border_1().cursor_pointer()
        .border_color(this.padre.acceso === "np-copia" ? t.ring : t.popover).hover((s) => s.bg(t.hover))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.giraCopia(cx))
        .child(div().mt(SPAZIO.xs).size(ICONA_MISURA.grande).flex_none().rounded(RAGGIO.controllo - 2).border_1().flex().items_center().justify_center()
          .border_color(this.copia ? t.accent : t.muted).when(this.copia, (el) => el.bg(t.accent)
            .child(svg(ICONA("check")).size(ICONA_MISURA.piccola - 2).text_color(t.accent_foreground))))
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
          .child(div().whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground).child("Tienine una copia privata su GitHub"))
          .child(piccolo("Memoria, todo e riepiloghi. Dopo Crea si apre una sessione che ti mostra cosa esce e aspetta il tuo sì.")));
    };
    const dice = annuncio(this.stato());
    // In una finestra bassa scorre il corpo, e annuncio e pulsanti restano a schermo. I pezzi sono figli piatti, ognuno col primo
    // id della tastiera che contiene: così scroll_to_item porta in vista la voce col contorno (come in coda.js).
    const pezzi = [["", div().text_size(TESTO.riga).font_semibold().text_color(t.foreground).child("Dove tieni le cose da fare?")],
      ...SCELTE.flatMap((s) => [[`np-dove-${s[0]}`, scelta(s)], ...(s[0] === "computer" && this.scelta === "computer" && this.offre ? [["np-copia", copia()]] : [])]),
      ...(this.scelta !== "database" ? [] : this.esempio ? this.vediEsempio(t, piccolo) : this.descrivi(t, piccolo))];
    // chi scrive la descrizione vede anche il pulsante dell'esempio, che le sta sotto
    const con = { "np-correggi": "np-esempio-si", "np-descrizione": "np-esempio" };
    const posto = pezzi.findIndex(([id]) => id && id === (con[this.padre.acceso] ?? this.padre.acceso));
    if (this.padre.segui && posto >= 0) this.scroll.scroll_to_item(posto);
    this.padre.segui = false;
    return v_flex().id("np-dove").w_full().flex_1().min_h(0).gap(SPAZIO.m)
      .child(v_flex().id("np-dove-corpo").w_full().flex_1().min_h(0).overflow_y_scroll().track_scroll(this.scroll).gap(SPAZIO.m)
        .children(pezzi.map(([, el]) => el.flex_none())))
      .when(Boolean(dice), (el) => el.child(div().id("np-annuncio").w_full().flex_none().child(piccolo(dice, this.approvato ? t.foreground : t.muted))));
  }

  descrivi(t, piccolo) {
    const lungo = this.testo().length > DESCRIZIONE_MAX;
    const pronto = Boolean(this.testo()) && !lungo && !this.inVolo;
    this.padre.voce("np-descrizione", () => {}, this.campo);
    return [["", piccolo("Descrivilo come lo diresti a un collega: che cos'è, e come si chiamano i suoi campi.", t.foreground)],
      ["np-descrizione", div().id("np-descrizione").w_full().px(SPAZIO.l).py(SPAZIO.m).rounded(RAGGIO.riga).border_1().bg(t.raised)
        .border_color(this.padre.acceso === "np-descrizione" ? t.ring : t.border)
        .child(Textarea.new(this.campo).w_full().text_size(TESTO.riga).text_color(t.foreground))],
      ["", piccolo("Non scrivere password o chiavi: la descrizione va a Claude Code, che prepara l'esempio.")],
      ...(lungo ? [["", piccolo(`La descrizione è lunga: accorciala sotto i ${DESCRIZIONE_MAX} caratteri.`, t.blocked)]] : []),
      ...(this.domanda ? [["", div().id("np-manca").w_full().child(piccolo(this.domanda, t.blocked))]] : []),
      ["np-esempio", h_flex().child(this.padre.bottone("np-esempio", this.inVolo ? "Preparo l'esempio…" : "Mostrami un esempio", (cx) => this.mostra(cx), false, pronto))]];
  }

  vediEsempio(t, piccolo) {
    const e = this.esempio, manca = mancano(e.campi);
    const todo = (x, i) => {
      const v = vistaTodo(x, e.campi);
      return h_flex().id(`np-todo-${i}`).w_full().gap(SPAZIO.m + 2).items_start()
        // la casella di un todo, disegnata e basta
        .child(div().mt(SPAZIO.xs).size(ICONA_MISURA.piccola).flex_none().rounded(RAGGIO.controllo - 2).border_1().border_color(t.input))
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
          .child(h_flex().w_full().gap(SPAZIO.m).items_start()
            .child(div().flex_1().min_w(0).whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground).child(v.titolo))
            .child(div().flex_none().max_w(150).truncate().text_size(TESTO.nota).text_color(t.dim).child(v.campo)))
          .when(v.parti.length > 0, (el) => el.child(piccolo(v.parti.map((p) => `${p.campo}: ${p.valore}`).join(" · ")))));
    };
    return [["", v_flex().id("np-todo").w_full().p(SPAZIO.l).gap(SPAZIO.l).rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.raised)
        .child(piccolo(`${nomeStrumento(e.strumento)} · Esempio inventato: Arturo non ha ancora letto il tuo database`))
        .children(e.task.map(todo))],
      ...(manca ? [["", piccolo(manca)]] : []),
      ["np-esempio-si", h_flex().gap(SPAZIO.s).items_center()
        .when(!this.approvato, (el) => el.child(this.padre.bottone("np-esempio-si", "Sì, è così", (cx) => this.approva(cx), false)))
        .child(this.padre.bottone("np-correggi", "Correggo la descrizione", (cx) => this.correggi(cx), false))]];
  }
}
