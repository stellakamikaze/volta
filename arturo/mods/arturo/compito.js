// Il dialogo "Nuova richiesta" (⌘N, Ctrl+Shift+N su Windows, #6186, 20/11/2026; un nome solo dal 25/12/2026, #6973): scrivi il compito, Volta
// propone il progetto mentre scrivi, Invio fa nascere la sessione che ci lavora. Decisione del
// 20/11: "Volta propone il progetto e Invio conferma".
// - La proposta viene dalle parole del testo (scelteCompito di compito-logica.js): slug, titolo, nomi alternativi e
//   riga di stato dei progetti. "nome: compito" dice il progetto a mano. Quando il testo non nomina un
//   progetto, dopo un secondo di pausa un modello piccolo (volta_compito.py) può cambiare la proposta,
//   finché la persona non ha scelto con le frecce.
// - ↑↓ scorrono: i progetti proposti, "Progetto nuovo: <slug>", "Senza progetto". Con gli a capo nel testo
//   muovono il cursore, e scelgono il progetto dalla prima riga in su e dall'ultima in giù (passoFreccia).
// - Invio: la sessione nasce in background e la finestra resta dov'è. ⌘Invio (Ctrl+Invio): nasce e si apre.
// - Shift+Invio va a capo. Il campo cresce fino a RIGHE_MAX righe, poi scorre.
// La nascita la fa la barra: il dialogo manda il comando e si chiude, perché un overlay chiuso ferma il suo
// codice al primo await (comandi.js). Se un'altra sessione sta nascendo, il compito aspetta il suo turno
// nella fila della barra (compito di aperture.js, #6198): il dialogo si può riaprire subito per il compito dopo.
// Il campo è la Textarea del kit, dove Invio va a capo, ↑↓ muovono il cursore e Tab scrive un rientro: TASTI dà
// quei tasti al dialogo prima che al campo (#6198). Il compito parte comunque su una riga sola (testoCompito).

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, TextareaState, Textarea } from "gpui-base";
import { theme, props, closeOverlay, run, shared, setShared, exec, appHome, writeTextFile, readTextFile } from "herdr";
import { config, cacheVolta } from "./config.js";
import { creaCartella } from "./dati.js";
import { progettoDavanti } from "./aperture.js";
import { ICONA, SOPRA, clicFuori, nasceSu, tasti } from "./comuni.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { scelteCompito, progettiPerCompito, comandoCompito, testoCompito, nomeDetto, serveModello, TESTO_COMPITO_MAX, COMPITO_PAUSA_MS } from "./compito-logica.js";
import { codifica, impostaProgetti, nomeProgetto, conArturo } from "./sessioni.js";
import { tettoDi, entroDi } from "./tetti.js";

// Le righe del campo prima che il testo scorra.
const RIGHE_MAX = 6;
// I tasti che il dialogo prende al campo. Valgono solo dentro CONTESTO: a parità di profondità Herdr usa la regola
// scritta per ultima, e quelle del kit nascono con l'app. Shift+Invio resta al kit, che va a capo.
const CONTESTO = "CompitoNuovo";
const TASTI = [["enter", "invio"], ["cmd-enter", "apri"], ["ctrl-enter", "apri"], ["up", "su"], ["down", "giu"], ["tab", "tab"], ["shift-tab", "tab"]]
  .map(([keystroke, a]) => ({ keystroke, action: `compito.${a}`, context: `${CONTESTO} > Input` }));
// Esc vale in tutto il dialogo: senza questa regola lo prende Herdr, che chiude al primo colpo anche col testo scritto.
TASTI.push({ keystroke: "escape", action: "compito.esc", context: CONTESTO });

// Dove porta ↑ (verso -1) o ↓ (verso 1) nel testo: la posizione nuova del cursore, stessa colonna, o null se da lì
// la freccia sceglie il progetto. Le righe sono quelle degli a capo: un testo senza a capo dà sempre null.
export function passoFreccia(testo, cursore, verso) {
  const righe = testo.split("\n");
  let r = 0, inizio = 0;
  while (r < righe.length - 1 && cursore > inizio + righe[r].length) inizio += righe[r++].length + 1;
  const meta = r + verso;
  if (meta < 0 || meta >= righe.length) return null;
  const da = verso < 0 ? inizio - righe[meta].length - 1 : inizio + righe[r].length + 1;
  return da + Math.min(cursore - inizio, righe[meta].length);
}

export class Compito {
  init(_p, cx) {
    this.testo = typeof props()?.testo === "string" ? props().testo : "";
    this.at = null;        // la riga scelta con le frecce; null = la proposta
    this.modello = null;   // { testo, slug }: la risposta del modello piccolo per quel testo
    this.chiesto = null;   // il testo dell'ultima domanda al modello
    this.inVolo = false;
    this.battuta = Date.now();
    this.partito = false;
    this.acceso = false;   // il modello piccolo: lo dice arturo.json (compito_modello)
    this.davanti = progettoDavanti();
    this.toccato();
    this.input = TextareaState.new({ value: this.testo, placeholder: "Cosa c'è da fare?" });
    this.input.set_auto_grow(1, RIGHE_MAX);
    this.input.on("change", (_e, cx) => { this.testo = this.input.value(); this.esci = false; this.at = null; this.battuta = Date.now(); this.toccato(); cx.notify(); });
    // a ogni apertura: rileggere keys.json toglie le regole dei mod
    cx.bind_keys(TASTI);
    this.input.focus();
    cx.timer.after(300, () => this.input.focus());
    this.handle = cx.focus_handle();
    cx.spawn(async () => {
      try {
        const c = await config();
        this.py = c.python;
        this.acceso = c.compito_modello === "acceso";
      } catch { /* senza configurazione resta la proposta dalle parole */ }
    });
    cx.timer.every(250, (cx) => this.chiedi(cx));
  }

  chiudi() { closeOverlay(props().overlay); }

  progetti() { return progettiPerCompito(shared("arturo.progetti"), shared("arturo.casa.progetti")); }

  // Le righe e quella scelta: la proposta, finché la persona non usa le frecce.
  scelte() {
    const m = this.modello?.testo === this.testo ? this.modello.slug : null;
    const s = scelteCompito(this.testo, this.progetti(), this.davanti, m);
    const at = this.at === null ? s.at : Math.max(0, Math.min(this.at, s.righe.length - 1));
    return { righe: s.righe, at };
  }

  // Il modello piccolo, una volta per testo, dopo la pausa: scrive i progetti in un file e lancia lo script.
  chiedi(cx) {
    const testo = this.testo;
    if (!this.acceso || !this.py || this.inVolo || this.partito || testo === this.chiesto) return;
    if (Date.now() - this.battuta < COMPITO_PAUSA_MS) return;
    const progetti = this.progetti();
    if (!serveModello(testo, progetti)) return;
    this.chiesto = testo;
    this.inVolo = true;
    cx.notify();
    cx.spawn(async (cx) => {
      try {
        const cartella = cacheVolta("volta-compito");
        const file = `${cartella}/progetti.json`;
        await creaCartella(cartella, this.py);
        const prima = await readTextFile(file).catch(() => null);
        const dati = JSON.stringify(progetti.map((p) => ({ chiave: p.chiave, titolo: p.titolo, riga: p.riga })));
        if (prima !== dati) await writeTextFile(file, dati, prima ?? null);
        const r = await exec(this.py, [`${appHome()}/mods/arturo/volta_compito.py`, ...entroDi("compito"), "proponi", file, codifica(testoCompito(testo))], { timeout: tettoDi("compito") });
        const d = JSON.parse(String(r.stdout ?? "").trim().split("\n").pop() || "{}");
        // una scelta già fatta con le frecce resta: la risposta arrivata dopo non sposta le righe sotto il cursore
        if (typeof d.slug === "string" && d.slug && this.at === null) this.modello = { testo, slug: d.slug };
      } catch { /* senza risposta resta la proposta dalle parole */ }
      this.inVolo = false;
      cx.notify();
    });
  }

  // ↑ e ↓: nel testo finché c'è una riga da quella parte, poi fra i progetti. Chi sta già scegliendo il progetto
  // continua a scegliere; una battuta nel testo ricomincia (l'evento change azzera `at`).
  freccia(verso, cx) {
    const c = this.input.selected_range();
    const nuovo = this.at === null ? passoFreccia(this.testo, verso < 0 ? c.start : c.end, verso) : null;
    if (nuovo !== null) return this.input.set_selected_range({ start: nuovo, end: nuovo });
    const { righe, at } = this.scelte();
    const n = Math.max(1, righe.length);
    this.at = (at + verso + n) % n;
    cx.notify();
  }

  // Col testo scritto il primo Esc avvisa e il secondo chiude, come in Nuovo progetto (#7506).
  annulla(cx, tasto = true) {
    if (!this.testo.trim() || this.esci) return this.chiudi();
    this.esci = true;
    if (tasto) cx.stop_propagation();
    cx.notify();
  }

  // Il dialogo è di nuovo davanti: il selettore della macchina, o il dialogo che ne aggiunge una, non c'è più.
  toccato() { if (shared(SOPRA)) setShared(SOPRA, false); }

  // Un clic fuori vale Esc, ma arriva anche a ciò che c'è sotto: un avviso cliccato apre lo stesso la sua sessione.
  fuori(e, cx) { if (clicFuori(e) && !shared(SOPRA)) this.annulla(cx, false); }

  // Prima il comando, poi la chiusura. `apri`: ⌘Invio, la scheda si apre.
  vai(apri, riga = null) {
    if (this.partito || !testoCompito(this.testo)) return;
    const s = this.scelte();
    const r = riga ?? s.righe[s.at];
    if (!r) return;
    this.partito = true;
    run(comandoCompito(r, this.testo, apri));
    this.chiudi();
  }

  render() {
    const t = theme();
    impostaProgetti(shared("arturo.progetti"));
    const scritto = Boolean(testoCompito(this.testo));
    const arturo = conArturo(shared("arturo.capacita"));
    const { righe, at } = this.scelte();
    const lungo = this.testo.length > TESTO_COMPITO_MAX;
    const perche = { testo: "Proposto · dal testo", modello: "Proposto da Arturo", davanti: "Proposto · il progetto aperto" };
    const riga = (r, i) => {
      const su = i === at;
      const icona = r.tipo === "progetto" ? "folder" : r.tipo === "nuovo" ? "folder-plus" : "square";
      const nome = r.tipo === "progetto" ? nomeProgetto(r.slug) : r.tipo === "nuovo" ? `Progetto nuovo: ${r.slug}` : "Senza progetto";
      const proposta = su && this.at === null && r.tipo === "progetto";
      const dopo = r.tipo === "progetto" ? (proposta ? perche[r.perche] ?? "Proposto" : r.slug)
        : r.tipo === "nuovo" ? (nomeDetto(this.testo) ? (arturo ? "Arturo crea la scheda e la voce dei todo" : "") : "nome dalle prime parole")
        : "parte dalla cartella dei progetti";
      return h_flex().id(`compito-r-${r.tipo}-${r.slug || "senza"}`).h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.l).items_center().rounded(RAGGIO.riga).cursor_pointer()
        .when(su, (el) => el.bg(t.selected)).hover((st) => st.bg(t.hover))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click(() => this.vai(false, r))
        .child(svg(ICONA(icona)).size(ICONA_MISURA.piccola).flex_none().text_color(su ? t.accent : t.muted))
        .child(div().flex_1().min_w(0).truncate().text_size(TESTO.riga).text_color(t.foreground).child(nome))
        .child(div().flex_none().max_w(260).truncate().text_size(TESTO.etichetta).text_color(proposta ? t.accent : t.dim).child(dopo));
    };
    const sotto = this.esci ? "Un altro Esc o un clic fuori chiude senza far partire la richiesta."
      : lungo ? `La richiesta è lunga: partono i primi ${TESTO_COMPITO_MAX} caratteri.`
      : this.inVolo ? "Arturo cerca il progetto…"
      : `Invio parte e resti qui · ${tasti().apriCompito} apre · Shift+Invio a capo · ↑↓ progetto · Esc chiude`;
    return v_flex().id("compito").key_context(CONTESTO).track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.l).bg(t.popover)
      .on_mouse_down_out((e, cx) => this.fuori(e, cx))
      .on_mouse_down("left", () => this.toccato())
      .on_action("compito.invio", () => this.vai(false))
      .on_action("compito.apri", () => this.vai(true))
      .on_action("compito.su", (_e, cx) => this.freccia(-1, cx))
      .on_action("compito.giu", (_e, cx) => this.freccia(1, cx))
      .on_action("compito.esc", (_e, cx) => this.annulla(cx))
      .on_action("compito.tab", () => {})   // un rientro in un compito non serve
      .on_key_down((e, cx) => {
        if (e.key === "escape") return this.annulla(cx);
        if (e.key === "enter" && (e.modifiers?.platform || e.modifiers?.control)) { cx.stop_propagation(); return this.vai(true); }
        if (e.key !== "down" && e.key !== "up") return;
        cx.stop_propagation();
        this.freccia(e.key === "up" ? -1 : 1, cx);
      })
      .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Nuova richiesta"))
      .when(Boolean(nasceSu(t)), (el) => el.child(nasceSu(t)))
      .child(h_flex().min_h(PULSANTE.grande).px(SPAZIO.l).py(SPAZIO.m).gap(SPAZIO.m).items_start().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
        .child(svg(ICONA("square-pen")).size(ICONA_MISURA.grande).text_color(t.muted))
        .child(Textarea.new(this.input).flex_1().text_size(TESTO.riga).text_color(t.foreground)))
      .when(scritto, (el) => el.child(v_flex().gap(SPAZIO.xs)
        .child(div().px(SPAZIO.xs).text_size(TESTO.etichetta).text_color(t.muted).child("In quale progetto"))
        .children(righe.map(riga))))
      .when(!scritto, (el) => el.child(div().px(SPAZIO.xs).text_size(TESTO.corpo).text_color(t.muted).whitespace_normal()
        .child(arturo ? "Scrivi cosa ti serve: Arturo propone il progetto mentre scrivi. Per dirlo tu: \"progetto: richiesta\"."
          : "Scrivi cosa ti serve. Per darle un progetto: \"progetto: richiesta\".")))
      .child(div().px(SPAZIO.xs).text_size(TESTO.etichetta).text_color(lungo || this.esci ? t.blocked : t.dim).child(sotto));
  }
}
