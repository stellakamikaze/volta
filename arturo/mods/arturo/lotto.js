// Il dialogo del lotto (#6681, passo 3b): Unisci ed Elimina su più progetti scelti nella schermata Progetti (⌘T).
// Si apre dalla barra della selezione di casa.js, o col comando arturo.lottoprova-… (barra.js). Tre passi:
// 1. Unisci: scegli il progetto che resta, fra gli scelti in cima o fra tutti. Elimina parte già da Miscellanea;
// 2. l'anteprima: Arturo conta cosa passa per ogni progetto (unione(…, true) di dati.js), uno dopo l'altro, e non
//    scrive niente. Un progetto che Arturo rifiuta si toglie dal lotto con la X sulla sua riga;
// 3. il pulsante "Unisci N progetti" / "Elimina N progetti", acceso solo con tutte le anteprime pronte: è il sì
//    della persona, col clic o con Tab fino a lui e Invio (il contorno parte da Annulla, #7889). Il lotto vero lo fa la barra (unisciLotto di operazioni.js), uno alla volta, e si ferma al primo
//    errore. Il dialogo legge shared arturo.lotto e mostra, per ogni progetto, fatto, errore o rimasto com'era.
//    Se la persona lo chiude prima, l'avviso della barra a fine lotto dice com'è andata.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared } from "herdr";
import { ICONA, pericolo, tastiPulsanti, giraPulsanti, passoPulsanti, premiAcceso, contorno } from "./comuni.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { scelteLotto, comandoLottoVai, eliminazione, LOTTO_MAX } from "./progetti-logica.js";
import { progettiPerCompito } from "./compito-logica.js";
import { impostaProgetti, nomeProgetto, slug } from "./sessioni.js";
import { unione, segnaEsitoVisto } from "./operazioni.js";

const quanti = (n) => (n === 1 ? "1 progetto" : `${n} progetti`);
// Le righe dell'anteprima che dicono quanto pesa un progetto: le altre le mostra il dialogo della coppia.
const CONTI = ["Todo", "Appunti delle sessioni", "Scheda"];
const stessi = (a, b) => Array.isArray(a) && a.length === b.length && a.every((x, i) => x === b[i]);

// Il contesto dei tasti e il pulsante acceso all'inizio di ogni passo: dall'anteprima si parte da Annulla.
const CONTESTO = "LottoProgetti";
const PARTENZA = { anteprima: "lt-annulla", esito: "lt-chiudi" };

// Uno solo aperto. `scelti`: i progetti scelti, nell'ordine di scelta. Con `vincitore` il dialogo parte
// dall'anteprima: Miscellanea per Elimina, o il progetto del comando arturo.lottoprova-….
let aperto = null;
export function apriLotto(scelti, vincitore = null) {
  const l = [...new Set((scelti ?? []).map((x) => slug(x)).filter(Boolean))].slice(0, LOTTO_MAX + 1);
  if (!l.length) return false;
  if (aperto) closeOverlay(aperto);
  aperto = openOverlay({ mod: "arturo", props: { parte: "lotto", scelti: l, vincitore: vincitore ? slug(vincitore) : null }, kind: "dialog", width: 600 });
  return true;
}

export class Lotto {
  init(_p, cx) {
    const p = props() ?? {};
    this.scelti = Array.isArray(p.scelti) ? p.scelti.map(String) : [];
    this.vincitore = null;
    this.perdenti = [];
    this.viste = {};         // perdente → la vista dell'anteprima (vistaUnione), assente mentre Arturo conta
    this.giro = 0;           // ogni nuova anteprima ferma quella di prima
    this.passo = "scegli";   // scegli · anteprima · corso · esito
    this.lotto = null;       // shared arturo.lotto di questo lotto
    this.rifiuto = null;     // il lotto rifiutato dalla barra prima di cominciare
    this.at = 0;
    this.aperto = Date.now();
    this.input = InputState.new({ placeholder: "Scrivi o scegli il progetto che resta" });
    this.input.on("change", (_e, cx) => { this.at = 0; cx.notify(); });
    this.input.on("submit", (_e, cx) => this.scegli(cx));
    // a ogni apertura: rileggere keys.json toglie le regole dei mod
    cx.bind_keys(tastiPulsanti(CONTESTO));
    this.input.focus();
    this.handle = cx.focus_handle();
    cx.timer.after(300, () => { if (this.passo === "scegli") this.input.focus(); else this.handle.focus(); });
    cx.timer.every(300, (cx) => this.guarda(cx));
    if (p.vincitore) this.prova(p.vincitore, cx);
  }

  // Il segno della chiusura: la schermata Progetti che ha aperto il dialogo ridà la tastiera al suo campo (casa.js).
  chiudi() { closeOverlay(props().overlay); }

  scelte() {
    return scelteLotto(this.scelti, progettiPerCompito(shared("arturo.progetti"), shared("arturo.casa.progetti")), this.input.value());
  }

  scegli(cx, x = null) {
    const l = this.scelte();
    const v = x ?? l[Math.max(0, Math.min(this.at, l.length - 1))];
    if (v?.chiave) this.prova(v.chiave, cx);
  }

  // Passo 2: le anteprime, una dopo l'altra. Il progetto che resta esce dal lotto.
  prova(vincitore, cx) {
    this.vincitore = vincitore;
    this.perdenti = this.scelti.filter((x) => x !== vincitore).slice(0, LOTTO_MAX);
    this.viste = {};
    this.passo = "anteprima";
    const giro = ++this.giro;
    this.handle?.focus();
    cx.notify();
    cx.spawn(async (cx) => {
      for (const p of [...this.perdenti]) {
        if (this.giro !== giro || this.passo !== "anteprima") return;
        if (!this.perdenti.includes(p)) continue;
        const vista = await unione(p, vincitore, true);
        if (this.giro !== giro) return;
        this.viste = { ...this.viste, [p]: vista };
        cx.notify();
      }
    });
  }

  togli(p, cx) {
    this.perdenti = this.perdenti.filter((x) => x !== p);
    cx.notify();
  }

  indietro(cx) {
    this.giro++;
    this.passo = "scegli";
    this.vincitore = null;
    this.perdenti = [];
    this.viste = {};
    this.input.focus();
    cx.notify();
  }

  pronto() {
    return this.perdenti.length > 0 && this.perdenti.every((p) => this.viste[p]?.pronta);
  }

  // Passo 3: il sì. Parte solo con tutte le anteprime che Arturo ha dato per buone.
  vai(cx) {
    if (this.passo !== "anteprima" || !this.pronto()) return;
    this.passo = "corso";
    this.partita = Date.now();
    run(comandoLottoVai(this.perdenti, this.vincitore));
    cx.notify();
  }

  // Il lotto di questi progetti partito dopo l'apertura del dialogo: in corso, poi l'esito. Dice se è cambiato.
  // La chiama anche render: il setShared della barra ridisegna il dialogo, che mostra l'esito nello stesso
  // disegno dell'avviso, senza aspettare il giro di guarda (26/11: la prova dal vero lo fotografava indietro).
  leggi() {
    if (this.passo !== "corso") return false;
    const r = shared("arturo.lotto.rifiuto");
    if (r && r.vincitore === this.vincitore && stessi(r.perdenti, this.perdenti) && r.quando >= this.partita) {
      this.rifiuto = String(r.testo || "La barra ha rifiutato il lotto.");
      segnaEsitoVisto(r.quando);
      this.passo = "esito";
      return true;
    }
    const l = shared("arturo.lotto");
    if (!l || l.vincitore !== this.vincitore || !stessi(l.perdenti, this.perdenti) || !(l.partito >= this.aperto)) return false;
    if (this.lotto?.quando === l.quando) return false;
    this.lotto = l;
    if (l.stato !== "corso") { this.passo = "esito"; segnaEsitoVisto(l.quando); }
    return true;
  }

  guarda(cx) {
    if (this.leggi()) cx.notify();
  }

  // Il nome di un progetto come era prima del lotto: a lotto finito il suo slug è un alias del progetto che resta,
  // e nomeProgetto darebbe quel nome a tutte le righe. Si fissa al primo disegno, che è sempre prima del sì.
  nome(p) {
    this.nomi ??= {};
    return (this.nomi[p] ??= nomeProgetto(p));
  }

  render() {
    const t = theme();
    impostaProgetti(shared("arturo.progetti"));
    this.leggi();
    passoPulsanti(this, PARTENZA);
    const l = this.passo === "scegli" ? this.scelte() : [];
    this.at = Math.max(0, Math.min(this.at, l.length - 1));
    const via = this.passo !== "scegli" && eliminazione(this.vincitore);
    const V = this.vincitore ? nomeProgetto(this.vincitore) : "";
    const n = this.perdenti.length;
    const lt = this.lotto;
    const fatti = lt?.fatti ?? [];

    const disegna = (id, testo, azione, forte, acceso, rosso) => div().id(id).px(SPAZIO.xl).py(SPAZIO.m).rounded(RAGGIO.riga).text_size(TESTO.corpo)
      .when(forte, (el) => el.font_semibold().bg(acceso ? (rosso ? pericolo(t) : t.accent) : t.raised).text_color(acceso ? (rosso ? t.background : t.accent_foreground) : t.dim))
      .when(!forte, (el) => el.border_1().border_color(t.border).text_color(t.foreground))
      .when(acceso, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { if (acceso) azione(cx); })
      .child(testo);
    const bottone = (id, testo, azione, forte, acceso = true, rosso = false) => {
      if (acceso) this.pulsanti.push({ id, azione });
      return contorno(t, id, acceso && this.acceso === id, t.popover, disegna(id, testo, azione, forte, acceso, rosso));
    };

    const voce = (x, i) => h_flex().id(`lt-${x.chiave}`).h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.l).items_center().rounded(RAGGIO.riga).cursor_pointer()
      .when(i === this.at, (el) => el.bg(t.selected)).hover((st) => st.bg(t.hover))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.scegli(cx, x))
      .child(svg(ICONA("folder")).size(ICONA_MISURA.piccola).flex_none().text_color(i === this.at ? t.accent : t.muted))
      .child(div().flex_1().min_w(0).truncate().text_size(TESTO.riga).text_color(t.foreground).child(nomeProgetto(x.chiave)))
      .child(div().flex_none().text_size(TESTO.etichetta).text_color(x.scelto ? t.accent : t.dim).child(x.scelto ? "scelto" : x.chiave));

    // Una riga per progetto del lotto: nell'anteprima il conto o il rifiuto di Arturo, con la X per toglierlo;
    // durante e dopo il lotto lo stato: fatto, in corso, non riuscito, resta com'era.
    const riga = (p) => {
      const vista = this.viste[p];
      let stato, colore, sotto = null, avvisi = [];
      if (this.passo === "anteprima") {
        if (!vista) { stato = "Arturo conta…"; colore = t.muted; }
        else if (vista.pronta) {
          stato = vista.righe.filter((r) => CONTI.includes(r.cosa)).map((r) => `${r.cosa}: ${r.quanto}`).join(" · ");
          colore = t.foreground;
          avvisi = vista.avvisi ?? [];
        } else { stato = vista.stato === "anteprima" ? "I todo adesso non si leggono: riprova fra poco." : vista.testo || "Arturo non ha detto perché."; colore = t.blocked; }
      } else if (this.rifiuto) { stato = "Resta com'era"; colore = t.dim; }
      else if (fatti.includes(p)) { stato = via ? "Eliminato" : `Ora è in ${V}`; colore = t.accent; }
      else if (lt?.errore?.perdente === p) { stato = "Non riuscito"; colore = t.blocked; sotto = lt.errore.testo; }
      else if (lt?.corrente === p) { stato = "In corso…"; colore = t.foreground; }
      else { stato = this.passo === "esito" ? "Resta com'era" : "In attesa"; colore = t.dim; }
      const togli = this.passo === "anteprima" && vista && !vista.pronta;
      // L'id dello stato dice alla prova dal vero l'esito di ogni riga: lt-fatto-<p>, lt-errore-<p>, lt-stato-<p>.
      const sid = this.rifiuto ? `lt-stato-${p}` : fatti.includes(p) ? `lt-fatto-${p}` : lt?.errore?.perdente === p ? `lt-errore-${p}` : `lt-stato-${p}`;
      return v_flex().id(`lt-r-${p}`).gap(SPAZIO.xs)
        .child(h_flex().gap(SPAZIO.l).items_start()
          .child(div().flex_none().w(170).truncate().text_size(TESTO.corpo).text_color(t.foreground).child(this.nome(p)))
          .child(div().id(sid).flex_1().min_w(0).whitespace_normal().text_size(TESTO.corpo).text_color(colore).child(stato))
          .when(togli, (el) => el.child(h_flex().id(`lt-x-${p}`).flex_none().size(PULSANTE.piccolo).items_center().justify_center().rounded(RAGGIO.controllo)
            .cursor_pointer().hover((st) => st.bg(t.hover)).tooltip("Togli dal lotto")
            .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
            .on_click((_e, cx) => this.togli(p, cx))
            .child(svg(ICONA("x")).size(ICONA_MISURA.piccola).text_color(t.muted)))))
        .when(Boolean(sotto), (el) => el.child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(sotto)))
        .children(avvisi.map((a, i) => h_flex().id(`lt-a-${p}-${i}`).gap(SPAZIO.m).items_start()
          .child(div().flex_none().text_size(TESTO.etichetta).text_color(t.blocked).child("Attenzione"))
          .child(div().flex_1().min_w(0).whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(a))));
    };

    const finito = this.passo === "esito";
    const ok = finito && !this.rifiuto && lt?.stato === "fatto";
    const titolo = this.passo === "scegli" ? `Unisci ${quanti(this.scelti.length)} a…`
      // al singolare come l'avviso della barra (operazioni.js): "1 progetto ora è X" (12/12/2026)
      : ok ? (via ? `${quanti(fatti.length)} ${fatti.length === 1 ? "eliminato" : "eliminati"}` : `${quanti(fatti.length)} ${fatti.length === 1 ? "ora è" : "ora sono"} ${V}`)
      : finito ? (this.rifiuto ? "Il lotto non è partito" : `Il lotto si è fermato a ${this.nome(lt?.errore?.perdente ?? "")}`)
      : via ? `Elimina ${quanti(n)}` : `Unisci ${quanti(n)} a ${V}`;
    const sottotitolo = this.passo === "scegli" ? "Scegli il progetto che resta: gli altri entrano in lui, e i loro nomi restano validi e aprono quel progetto."
      : via ? "La memoria di questi progetti (todo, appunti delle sessioni, scheda) entra in Miscellanea, il progetto che raccoglie quelli eliminati. Le cartelle del codice restano dove sono."
      : `La memoria di questi progetti entra in ${V}. I loro nomi restano validi e aprono ${V}.`;

    const corpo = () => {
      if (this.passo === "scegli") {
        return v_flex().gap(SPAZIO.l)
          .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
            .child(svg(ICONA("search")).size(ICONA_MISURA.grande).text_color(t.muted))
            .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))
          .child(l.length
            ? v_flex().gap(SPAZIO.xs).children(l.map(voce))
            : div().px(SPAZIO.xs).text_size(TESTO.corpo).text_color(t.muted).child("Nessun altro progetto si chiama così."))
          .child(div().px(SPAZIO.xs).text_size(TESTO.etichetta).text_color(t.dim).child("Invio mostra cosa passa, senza scrivere niente · ↑↓ scegli · Esc chiude"));
      }
      const nota = this.passo === "anteprima"
        ? (!n ? "Nel lotto non resta nessun progetto."
          : this.pronto() ? `Niente è ancora scritto. Con ${via ? "Elimina" : "Unisci"}, Arturo salva prima una copia di tutto, poi passa un progetto alla volta. Se uno non riesce, il lotto si ferma lì e quelli dopo restano com'erano.`
          : this.perdenti.every((p) => this.viste[p]) ? "Togli dal lotto i progetti che Arturo rifiuta, con la X sulla loro riga." : "")
        : this.passo === "corso" ? "Arturo passa un progetto alla volta. Puoi chiudere questa finestra: un avviso ti dice com'è andata."
        : this.rifiuto ? this.rifiuto
        : lt?.errore ? "Arturo ha tenuto una copia di prima: chiedigli di guardarla, poi riprova." : "";
      return v_flex().gap(SPAZIO.l)
        .child(v_flex().id("lt-righe").max_h(360).overflow_y_scroll().p(SPAZIO.l).gap(SPAZIO.m).rounded(RAGGIO.riga).border_1().border_color(t.border)
          .children(this.perdenti.map(riga)))
        .when(Boolean(nota), (el) => el.child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(this.rifiuto ? t.blocked : t.muted).child(nota)));
    };

    const piede = () => {
      if (this.passo === "scegli") return div();
      if (this.passo === "corso") return h_flex().child(bottone("lt-chiudi", "Chiudi", () => this.chiudi(), false));
      if (finito) return h_flex().child(bottone("lt-chiudi", "Chiudi", () => this.chiudi(), true));
      return v_flex().gap(SPAZIO.m).child(h_flex().gap(SPAZIO.s).items_center()
        .child(bottone("lt-vai", `${via ? "Elimina" : "Unisci"} ${quanti(n)}`, (cx) => this.vai(cx), true, this.pronto(), via))
        .when(!via, (el) => el.child(bottone("lt-indietro", "Scegli un altro progetto", (cx) => this.indietro(cx), false)))
        .child(bottone("lt-annulla", "Annulla", () => this.chiudi(), false)))
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Tab cambia pulsante · Invio preme"));
    };

    return v_flex().id("lotto").key_context(CONTESTO).track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.xl).bg(t.popover)
      .on_action("pulsanti.avanti", (_e, cx) => { giraPulsanti(this, 1); cx.notify(); })
      .on_action("pulsanti.indietro", (_e, cx) => { giraPulsanti(this, -1); cx.notify(); })
      .on_key_down((e, cx) => {
        if (e.key === "escape") return this.chiudi();
        if (e.key === "enter") return premiAcceso(this, e, cx);
        if (this.passo !== "scegli" || !l.length) return;
        if (e.key === "down") this.at = (this.at + 1) % l.length;
        else if (e.key === "up") this.at = (this.at + l.length - 1) % l.length;
        else return;
        cx.stop_propagation();
        cx.notify();
      })
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child(titolo))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(sottotitolo)))
      .child(corpo())
      .child(piede());
  }
}
