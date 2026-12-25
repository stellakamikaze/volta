// "Dati d'uso" (#7503, 22/12/2026): il dialogo con la domanda, l'elenco di ciò che parte e i pulsanti. Si apre da
// Impostazioni, dall'avviso che compare una volta sola, o con "arturo.dati-uso". Finché la persona non sceglie vale il no.
// Un testo cambiato qui cambia ciò a cui la persona dice sì: se cambia l'elenco dei dati sale CONSENSO di volta_telemetria.py.

import { div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { closeOverlay, openOverlay, props, shared, theme } from "herdr";
import { pulsante } from "./comuni.js";
import { apriFile } from "./dati.js";
import { config } from "./config.js";
import { RAGGIO, SPAZIO, TESTO } from "./misure.js";
import { chiediUso } from "./uso.js";

export const DOMANDA = [
  "Volta può mandare a chi la mantiene un riassunto di ogni giorno in cui la usi. Serve a sapere quante persone usano Volta, anche senza Arturo, e quali parti usano.",
  "Non sono dati anonimi: il numero casuale resta lo stesso, e chi mantiene Volta può sapere che sei tu, se ti conosce.",
  "Se dici no, Volta funziona allo stesso modo. Puoi cambiare idea quando vuoi, da Impostazioni.",
];
export const PARTE = [
  "un numero casuale, creato dopo il tuo sì e diverso da quello di Arturo",
  "il giorno, mai l'ora",
  "la versione dell'app e quella della sua interfaccia",
  "il sistema: macOS, Windows o Linux",
  "se su questo computer c'è Arturo, e se manda i suoi dati",
  "quanti gesti fai in Volta, in fasce: nessuno, fino a 5, fino a 20, oltre",
  "quali parti usi, da un elenco di dodici: per esempio sessioni, note o checklist",
];
export const MAI = "Mai i testi, i nomi di progetti, sessioni, file o computer. I dati restano 12 mesi sul server di Stella Kamikaze, cioè di chi mantiene Volta e Arturo: nome e contatto stanno nella pagina sulla privacy.";
export const PRIVACY = "https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md#volta";

const RIGA = 1.5; // altezza di riga dei paragrafi: gpui la legge come multiplo del corpo, non in pixel
let aperto = null;
export function apriDatiUso() {
  if (aperto) closeOverlay(aperto);
  aperto = openOverlay({ mod: "arturo", props: { parte: "datiuso" }, kind: "dialog", width: 680, height: 0.88, frame: "none" });
}

export class DatiUso {
  init(_p, cx) {
    this.handle = cx.focus_handle();
    this.lavora = false;
    this.lotto = null;
    this.errore = "";
    cx.timer.after(120, () => this.handle.focus());
    this.chiedi(cx, "stato");
  }
  chiudi() { closeOverlay(props().overlay); }

  // `comando`: stato, si, no o mostra.
  chiedi(cx, comando) {
    if (this.lavora) return;
    this.lavora = true;
    this.errore = "";
    cx.notify();
    cx.spawn(async (cx) => {
      try {
        const d = await chiediUso((await config()).python, [comando]);
        if (d.errore) this.errore = `Non è riuscito: ${d.errore}`;
        else if (comando === "mostra") this.lotto = d;
        else if (comando !== "stato") this.lotto = null;
      } catch (e) { this.errore = `Non è riuscito: ${String(e?.message ?? e).slice(0, 160)}`; }
      this.lavora = false;
      cx.notify();
    });
  }

  render() {
    const t = theme(), u = shared("arturo.uso") ?? {};
    const acceso = u.stato === "si";
    // Un testo da leggere prima di dire sì: corpo 16 e righe distanti, non il 13,5 delle etichette (#7503, 23/12/2026).
    const testo = (s, colore = t.foreground) => div().whitespace_normal().text_size(TESTO.testata).line_height(RIGA).text_color(colore).child(s);
    const premi = (comando) => (_e, cx) => this.chiedi(cx, comando);
    const detto = u.spenta ? `Spenti da ${u.spenta}: finché c'è, non parte niente.`
      : u.cancellazione ? "Spenti. Il server non ha ancora confermato la cancellazione: Volta riprova da sola ogni ora."
        : acceso ? "Hai detto sì: i dati partono, un riassunto per ogni giorno finito."
          : u.stato === "no" ? "Hai detto no: non parte niente." : "";
    const blocco = (titolo, corpo) => v_flex().gap(SPAZIO.xs)
      .child(div().text_size(TESTO.corpo).text_color(t.muted).child(titolo))
      .children(JSON.stringify(corpo, null, 2).split("\n").map((r) => div().font_family("JetBrains Mono").text_size(TESTO.corpo).text_color(t.foreground).child(r || " ")));
    // I pulsanti stanno fuori dallo scorrimento: si vedono sempre, anche in una finestra bassa. "Fammi vedere cosa parte" mette il
    // testo al posto dell'elenco: sotto l'elenco finiva oltre il bordo, e il clic sembrava a vuoto (prova del 22/12/2026).
    const elenco = () => v_flex().gap(SPAZIO.xl + SPAZIO.s)
      .child(testo(DOMANDA[0]))
      .child(v_flex().gap(SPAZIO.m)
        .child(div().text_size(TESTO.riga).text_color(t.muted).child("Cosa parte"))
        .children(PARTE.map((r) => h_flex().gap(SPAZIO.m).items_start().child(testo("·", t.muted)).child(div().flex_1().min_w(0).child(testo(r))))))
      .child(testo(MAI))
      .child(testo(DOMANDA[1]))
      .child(testo(DOMANDA[2]))
      .child(div().id("du-privacy").whitespace_normal().cursor_pointer().text_size(TESTO.riga).text_color(t.muted).hover((s) => s.text_color(t.foreground))
        .on_click((_e, cx) => { cx.spawn(async () => { await apriFile(PRIVACY); }); }).child(`Apri la pagina sulla privacy: ${PRIVACY}`));
    const lotto = () => v_flex().id("du-lotto").gap(SPAZIO.m).p(SPAZIO.l).rounded(RAGGIO.riga).bg(t.raised)
      .children((this.lotto.coda ?? []).map((r) => blocco(this.lotto.esempio ? "Un esempio, con le voci di questo computer" : `In attesa: ${r.giorno}. Oggi cambia fino a mezzanotte.`, r)))
      .children(this.lotto.ultimo ? [blocco(`Ultimo partito: ${this.lotto.ultimo.giorno}`, this.lotto.ultimo)] : []);
    // La carta è alta quanto il testo, e al massimo quanto il riquadro (0,88 della finestra): in una finestra bassa scorre il
    // testo e i pulsanti restano. Con l'altezza lasciata a Herdr il riquadro tagliava il fondo. Il clic accanto chiude.
    const carta = v_flex().id("dati-uso").track_focus(this.handle).w_full().max_h_full().border(1).border_color(t.border).rounded(RAGGIO.riquadro).shadow_lg()
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation()).p(SPAZIO.xxl + SPAZIO.m).gap(SPAZIO.xl + SPAZIO.s).bg(t.popover)
      .on_key_down((e, cx) => { if (e.key === "escape") { this.chiudi(); cx.stop_propagation(); } })
      .child(div().flex_none().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Volta può contare chi la usa?"))
      .child(div().id("du-corpo").flex_1().min_h(0).overflow_y_scroll().child(this.lotto ? lotto() : elenco()))
      .when(Boolean(detto), (el) => el.child(div().id("du-stato").flex_none().whitespace_normal().text_size(TESTO.riga).text_color(t.muted).child(detto)))
      .when(Boolean(this.errore), (el) => el.child(div().id("du-errore").flex_none().whitespace_normal().text_size(TESTO.riga).text_color(t.blocked).child(this.errore)))
      .child(h_flex().flex_none().gap(SPAZIO.m).items_center()
        // Sì e No hanno lo stesso peso: nessuno dei due è il pulsante principale.
        .when(!acceso, (el) => el.child(pulsante("du-si", null, "Sì, mandali", premi("si"))).child(pulsante("du-no", null, "No", (e, cx) => {
          if (u.stato === "no") return this.chiudi();
          premi("no")(e, cx);
        })))
        .when(acceso, (el) => el.child(pulsante("du-spegni", null, "Spegni e cancella i dati", premi("no"))))
        .child(this.lotto ? pulsante("du-indietro", null, "Torna all'elenco", (_e, cx) => { this.lotto = null; cx.notify(); })
          : pulsante("du-mostra", null, "Fammi vedere cosa parte", premi("mostra")))
        .child(div().flex_1())
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(this.lavora ? "Un momento…" : "Esc chiude")));
    return v_flex().id("du-velo").size_full().justify_center().on_mouse_down("left", () => this.chiudi()).child(carta);
  }
}
