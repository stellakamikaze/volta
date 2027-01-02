// Le tessere su ⌘T (#5371): al posto del terminale, una tessera per progetto con la sua immagine, il
// titolo e lo stato. La prima tessera è "Sessione vuota", così ⌘T e Invio fanno quello che faceva ⌘T.
// Scrivi per filtrare, frecce per muoverti, Invio apre, Esc torna al terminale. L'elenco lo scrive la
// barra (shared arturo.casa.progetti, barra.js); le immagini le copia volta_mod.py in immagini/ con
// l'elenco in immagini/elenco.json. Ordine, filtro e tastiera stanno in tessere.js, senza Herdr.
// Con una selezione Tab gira fra Unisci, Rinomina, Elimina e Annulla, e Invio preme quello acceso (#7889).
// Accanto al titolo, "Cerca doppioni" (#6188): apre la revisione delle coppie di progetti che sembrano lo stesso
// (doppioniui.js). Senza un Arturo che sa unire due progetti il pulsante non c'è, come "Unisci a…" nel menu.

import { div, image, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, shared, setShared, run, readTextFile, appHome, layout } from "herdr";
import { comandoConversazione } from "./comandi.js";
import { ICONA, punto, colore, pericolo, tasti, tastiPulsanti, giraPulsanti, contorno, scala } from "./comuni.js";
import { tessere, passo, colonne, iniziali, tinta, immagine, senzaTessere, alterna, fino, azioniScelta, nodoLayout, STACK, TERMINALE, CASA, CODA, GAP, MIN_W } from "./tessere.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA, PALLINO } from "./misure.js";
import { apriMenuTessera } from "./menusessione.js";
import { COMANDO_DOPPIONI, COMANDO_NUOVO_PROGETTO, comandoUnisci, comandoElimina, comandoLottoProva, comandoRinomina, MISCELLANEA } from "./progetti-logica.js";
import { sa } from "./sessioni.js";
import { apriLotto } from "./lotto.js";
import { Linee } from "./linee.js";

// La figura della ricerca senza risultati, in due copie coi colori scritti dentro (resvg non legge le
// variabili CSS): si sceglie dalla luminosità dello sfondo del tema. La misura è quella dell'SVG.
export const FIGURA = { w: 400, h: 250 };
export const temaChiaro = (t) => {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(String(t?.background ?? ""));
  if (!m) return false;
  const [r, g, b] = m.slice(1).map((h) => parseInt(h, 16));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 140;
};
export const FIGURA_VUOTO = (t) => `mods/arturo/img/vuoto-${temaChiaro(t) ? "chiaro" : "scuro"}.svg`;

// Il contesto dei tasti della barra della selezione: c'è solo con una tessera scelta, senza Tab resta a Herdr.
const CONTESTO = "ProgettiScelti";
// Dopo un pulsante premuto con Invio, un Invio tenuto giù non sceglie e non apre la tessera sotto il cursore: il campo
// non dice se il tasto è tenuto, quindi si guarda quanto è vicino al precedente, in ms.
export const INVIO_TENUTO = 700;

// Torna al terminale: lo stack del layout mostra di nuovo la scheda. Un layout senza tessere non ha lo
// stack: niente comando, che aprirebbe un avviso d'errore a ogni avvio della barra (#5456).
// Quanto può essere vecchio il segno di ⌘T quando la parte Casa nasce perché lui l'ha mostrata, in ms.
export const NATA_DA_CMD_T = 5000;

export const terminale = () => { if (!senzaTessere(layout())) run("layout.select", { stack: STACK, child: TERMINALE }); };

// Col Direttore o le tessere davanti torna al terminale, altrimenti non fa niente: è il passo prima di mostrare una
// scheda, che resterebbe coperta (#7829).
export const scopriScheda = () => { if ([CASA, CODA].includes(nodoLayout(layout(), STACK)?.active)) terminale(); };

export class Casa {
  init(_p, cx) {
    this.filtro = "";
    this.at = 0;
    // La selezione (#6681): le chiavi scelte con ⌘-clic, Maiusc-clic, il cerchio o Maiusc+Spazio, nell'ordine di
    // scelta. Si svuota a ogni ⌘T. `sopra`: la tessera sotto il puntatore, che mostra il suo cerchio.
    this.scelti = new Set();
    this.sopra = null;
    // I pulsanti accesi della barra e quello col contorno (comuni.js). Frecce, testo e scelte nuove lo spengono.
    this.pulsanti = [];
    this.acceso = null;
    this.premuto = 0;
    this.arrivate = new Set();
    // La parte nasce al primo ⌘T, dopo che la barra ha già scritto il segno (barra.js): un segno di pochi
    // secondi fa vuol dire "nata da ⌘T", e il giro dopo il primo disegno (guarda) dà il fuoco al campo. Un
    // input.focus() qui non basta: il campo non è ancora disegnato, e la tastiera resta alla finestra (#6681, 26/11/2026).
    const segno = shared("arturo.casa.apri") ?? 0;
    this.aperta = segno && Date.now() - segno < NATA_DA_CMD_T ? 0 : segno;
    this.lottoVisto = shared("arturo.lotto")?.quando ?? 0;
    this.rinominaVista = shared("arturo.rinomina.fatto")?.quando ?? 0;
    this.input = InputState.new({ placeholder: "Cerca un progetto" });
    this.input.on("change", (_e, cx) => { this.filtro = this.input.value(); this.at = 0; this.acceso = null; if (this.filtro && this.linee.nodi.attiva()) this.linee.nodi.mostra(this.filtro, 0); cx.notify(); });
    // la stessa regola del clic: con una selezione Invio sceglie o toglie, non apre una conversazione (#7506)
    this.input.on("submit", (_e, cx) => { if (this.premi(cx)) return; if (this.linee.attiva()) return this.linee.invio(cx); const l = this.elenco(), tt = l[this.at]; if (tt) this.clic(tt, null, l, cx); });
    this.handle = cx.focus_handle();
    // le altre due viste dei progetti, Nodi e Linee, con l'interruttore accanto al titolo (#8087, #8097)
    this.linee = new Linee(this);
    this.linee.apri(cx);
    // Niente terminale() qui: la parte nasce la prima volta che si mostra, cioè a ⌘T, e la rimanderebbe
    // subito al terminale. Il ritorno al terminale all'avvio lo fa la barra (barra.js, init).
    this.leggiImmagini(cx);
    cx.timer.every(60000, (cx) => this.leggiImmagini(cx));
  }

  // I segni scritti dalle altre parti (⌘T, un lotto, una rinomina) si guardano a ogni disegno, senza timer (#7299):
  // Herdr ridisegna la parte quando cambia una chiave che ha letto, e se è nascosta la disegna appena torna in
  // vista. Prima un timer li leggeva 5 volte al secondo anche con le tessere nascoste. Lo stato di un campo non si
  // tocca durante un disegno: i segni nuovi si seguono in un giro a parte, subito dopo.
  guarda(cx) {
    const lt = shared("arturo.lotto"), rn = shared("arturo.rinomina.fatto");
    const segni = [shared("arturo.casa.apri") ?? 0, lt?.quando, lt?.stato, rn?.quando].join("|") + this.linee.segno() + this.linee.nodi.segno();
    if (segni === this.segni) return;
    this.segni = segni;
    cx.timer.after(0, (cx) => this.segui(cx));
  }

  segui(cx) {
    this.linee.segui(cx);
    // a lotto finito (#6681) i progetti passati escono dalla selezione: le loro tessere non ci sono più
    const lt = shared("arturo.lotto");
    if (lt?.quando && lt.quando !== this.lottoVisto && lt.stato !== "corso") {
      this.lottoVisto = lt.quando;
      const via = new Set(lt.fatti ?? []);
      if ([...this.scelti].some((k) => via.has(k))) { this.scelti = new Set([...this.scelti].filter((k) => !via.has(k))); cx.notify(); }
    }
    // a rinomina fatta (rinominaui.js) il progetto scelto passa al nome nuovo
    const rn = shared("arturo.rinomina.fatto");
    if (rn?.quando && rn.quando !== this.rinominaVista) {
      this.rinominaVista = rn.quando;
      if (this.scelti.has(rn.vecchio)) { this.scelti = new Set([...this.scelti].map((k) => (k === rn.vecchio ? rn.nuovo : k))); cx.notify(); }
    }
    // ⌘T scrive arturo.casa.apri (barra.js): campo vuoto, prima tessera, tastiera nel campo
    const a = shared("arturo.casa.apri") ?? 0;
    if (a === this.aperta) return;
    this.aperta = a;
    this.linee.rami.chiudi();
    this.linee.nodi.intera();
    this.acceso = null;
    this.filtro = "";
    this.at = 0;
    this.scelti = new Set();
    this.input.set_value("");
    this.input.focus();
    this.linee.apri(cx);
    cx.notify();
  }

  leggiImmagini(cx) {
    cx.spawn(async (cx) => {
      try {
        const l = JSON.parse((await readTextFile(`${appHome()}/immagini/elenco.json`)) ?? "[]");
        const nuove = new Set(Array.isArray(l) ? l.filter((x) => typeof x === "string") : []);
        if ([...nuove].join() !== [...this.arrivate].join()) { this.arrivate = nuove; cx.notify(); }
      } catch {
        // niente elenco: le tessere mostrano le iniziali
      }
    });
  }

  elenco() {
    return tessere(shared("arturo.casa.progetti"), this.filtro);
  }

  // Apre la tessera: la esegue la barra, come la finestra Apri. La tessera di un progetto fa nascere sempre
  // una conversazione nuova nel progetto, anche col suo spazio già aperto (12/11/2026: "ho scelto
  // Volta ma non mi apre una nuova convo").
  vai(t) {
    if (!t) return;
    terminale();
    run(t.tipo === "nuova" ? "arturo.volta-nuova" : comandoConversazione(t.chiave));
  }

  // Il clic su una tessera. ⌘-clic (Ctrl-clic su Windows) sceglie o toglie, Maiusc-clic sceglie fino a lì
  // dall'ultima scelta. Con una selezione il clic semplice sceglie o toglie anche lui, così nessun clic apre
  // per sbaglio una conversazione mentre scegli. "Sessione vuota" non si sceglie, e con una selezione non apre.
  clic(tt, m, l, cx) {
    const scegli = m?.platform || m?.control;
    if (!m?.shift && !scegli && !this.scelti.size) return this.vai(tt);
    if (tt.tipo === "nuova") return;
    this.scelti = m?.shift ? fino(this.scelti, l, tt.chiave) : alterna(this.scelti, tt.chiave);
    this.scelta(cx);
  }

  // Una scelta cambiata coi gesti: il contorno si spegne, e i tasti della barra si legano adesso, perché rileggere
  // keys.json toglie le regole dei mod.
  scelta(cx) {
    this.acceso = null;
    if (this.scelti.size) cx.bind_keys(tastiPulsanti(CONTESTO));
    cx.notify();
  }

  // Tab e Maiusc+Tab. La tastiera torna al campo: dopo un clic su una tessera Invio non arriverebbe a "submit".
  gira(verso, cx) {
    giraPulsanti(this, verso);
    this.input.focus();
    cx.notify();
  }

  // Invio col contorno su un pulsante lo preme. Dice se l'Invio è finito qui.
  premi(cx) {
    const p = this.acceso && this.pulsanti.find((x) => x.id === this.acceso);
    if (!p && Date.now() - this.premuto >= INVIO_TENUTO) return false;
    this.premuto = Date.now();
    this.acceso = null;
    p?.azione(cx);
    cx.notify();
    return true;
  }

  render(cx) {
    this.guarda(cx);
    const t = theme();
    const linee = this.linee.attiva();
    const l = linee ? this.linee.elenco(this.filtro) : this.elenco();
    this.at = Math.max(0, Math.min(this.at, l.length - 1));
    const lw = shared("arturo.casa.larghezza") ?? 0;
    const col = colonne(lw);
    const w = lw ? Math.floor((lw - GAP * (col - 1)) / col) : MIN_W;
    const h = Math.round((w * 10) / 16);

    const figura = (tt) => {
      if (tt.tipo === "nuova") {
        return v_flex().w(w).h(h).items_center().justify_center().gap(SPAZIO.m).bg(t.raised)
          // 28, fuori dalla scala delle icone: sta al posto dell'immagine, come le iniziali
          .child(svg(ICONA("terminal")).size(28).text_color(t.accent));
      }
      const img = immagine(tt.chiave, this.arrivate);
      if (img) return image(img).w(w).h(h);
      // 30: le iniziali fanno da immagine, fuori dalla scala del testo. La tinta è scura nei due temi: col tema chiaro il
      // colore chiaro è quello dello sfondo (#7885)
      return v_flex().w(w).h(h).items_center().justify_center().bg(tinta(tt.chiave))
        .child(div().font_family("Arturo Archivo").text_size(30).text_color(temaChiaro(t) ? t.background : t.foreground).opacity(0.85).child(iniziali(tt.titolo)));
    };

    // Il cerchio di spunta nell'angolo della tessera (#6681): si vede sotto il puntatore, e su ogni tessera quando
    // la selezione non è vuota. Il clic sul cerchio sceglie o toglie senza aprire.
    const cerchio = (tt, presa) => h_flex().id(`casa-scegli-${tt.chiave}`).absolute().top(SPAZIO.m).right(SPAZIO.m)
      .size(22).rounded_full().items_center().justify_center().cursor_pointer()
      .border_1().border_color(presa ? t.accent : t.foreground).bg(presa ? t.accent : t.background).opacity(presa ? 1 : 0.85)
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { this.scelti = alterna(this.scelti, tt.chiave); this.scelta(cx); })
      .when(presa, (el) => el.child(svg(ICONA("check")).size(ICONA_MISURA.piccola).text_color(t.accent_foreground)));

    const tessera = (tt, i) => {
      const sotto = i === this.at;
      const presa = this.scelti.has(tt.chiave);
      const f = tt.frase ?? null;
      const bordo = sotto ? t.ring : presa ? t.accent : t.border;
      return v_flex().id(`casa-${tt.chiave || "nuova"}`).w(w).flex_none().rounded(RAGGIO.riquadro).overflow_hidden().cursor_pointer()
        .bg(t.background).border_1().border_color(bordo)
        .hover((st) => st.border_color(sotto ? t.ring : presa ? t.accent : t.muted))
        .when(tt.tipo !== "nuova", (el) => el.on_hover((h, cx) => {
          const dopo = h ? tt.chiave : this.sopra === tt.chiave ? null : this.sopra;
          if (dopo !== this.sopra) { this.sopra = dopo; cx.notify(); }
        }))
        .on_click((e, cx) => this.clic(tt, e?.modifiers, l, cx))
        // tasto destro: il contesto del progetto e "Unisci a…" (#6187). "Sessione vuota" non ha menu.
        .on_mouse_down("right", (_e, cx) => { if (tt.tipo !== "nuova" && apriMenuTessera(tt.chiave, tt.titolo)) cx.stop_propagation(); })
        .child(div().relative().child(figura(tt))
          .when(tt.tipo !== "nuova" && (presa || this.scelti.size > 0 || this.sopra === tt.chiave), (el) => el.child(cerchio(tt, presa))))
        .child(v_flex().px(SPAZIO.l).pt(SPAZIO.m).pb(SPAZIO.l).gap(SPAZIO.xs)
          .child(div().truncate().text_size(TESTO.riga).text_color(t.foreground).child(tt.titolo))
          .child(h_flex().gap(SPAZIO.m).items_center()
            .when(tt.tipo !== "nuova", (el) => el.child(punto(f ? colore(t, f.colore) : t.border, PALLINO)))
            .child(div().flex_1().truncate().text_size(TESTO.etichetta).text_color(f ? colore(t, f.colore) : t.muted)
              .child(tt.tipo === "nuova" ? "Una sessione da zero" : f?.testo ?? ""))));
    };

    // Ricerca senza risultati: la figura dello schedario (scripts/volta-figura-vuoto.mjs), col tema della
    // finestra. Finché l'elenco non c'è, solo la riga d'attesa.
    const vuoto = !shared("arturo.casa.progetti")
      ? div().px(SPAZIO.s).py(SPAZIO.m).text_size(TESTO.corpo).text_color(t.muted).child("Leggo i tuoi progetti…")
      : v_flex().id("casa-vuoto").w_full().pt(SPAZIO.xl).items_center().gap(SPAZIO.l)
        .child(image(FIGURA_VUOTO(t)).w(FIGURA.w).h(FIGURA.h))
        .child(v_flex().items_center().gap(SPAZIO.s)
          .child(div().text_size(TESTO.testata).text_color(t.foreground).child("Nessun progetto si chiama così"))
          .child(div().text_size(TESTO.etichetta).text_color(t.muted)
            .child("Prova con meno lettere, o Esc per tornare alla sessione.")));

    // I pulsanti accanto al titolo: Nuovo progetto e Cerca doppioni
    const pulsante = (id, icona, testo, comando) => h_flex().id(id).h(PULSANTE.piccolo).px(SPAZIO.l).gap(SPAZIO.m).items_center()
      .rounded(RAGGIO.controllo).border_1().border_color(t.border).cursor_pointer().hover((st) => st.bg(t.hover))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(() => run(comando))
      .child(svg(ICONA(icona)).size(ICONA_MISURA.piccola).text_color(t.muted))
      .child(div().text_size(TESTO.etichetta).text_color(t.foreground).child(testo));

    // La barra della selezione (#6681, passo 2): con almeno una tessera scelta prende il posto della riga d'aiuto.
    // Le azioni spente restano visibili, grigie, col motivo al passaggio del mouse. Con un solo progetto scelto
    // Unisci ed Elimina aprono i dialoghi del menu della tessera; con più progetti il dialogo del lotto (lotto.js,
    // passo 3b): Unisci parte dalla scelta del progetto che resta, Elimina dall'anteprima verso Miscellanea.
    // Rinomina (passo 4) apre il dialogo di rinominaui.js, con un solo progetto scelto.
    const az = azioniScelta(this.scelti, shared("arturo.capacita"));
    const sc = [...this.scelti];
    const uno = sc.length === 1 ? sc[0] : null;
    const comandi = {
      unisci: uno ? () => run(comandoUnisci(uno)) : () => apriLotto(sc, null),
      elimina: () => run(uno ? comandoElimina(uno) : comandoLottoProva(sc, MISCELLANEA)),
      rinomina: uno ? () => run(comandoRinomina(uno)) : null,
    };
    this.pulsanti = [];
    // un pulsante della barra, col contorno quando Tab è arrivato a lui
    const tasto = (id, premi, el) => {
      if (premi) this.pulsanti.push({ id, azione: premi });
      return contorno(t, id, Boolean(premi) && this.acceso === id, t.background, el);
    };
    const azione = (verbo, testo, rosso = false) => {
      const a = az[verbo];
      const acceso = a.ok && Boolean(comandi[verbo]);
      return tasto(`casa-scelta-${verbo}`, acceso ? comandi[verbo] : null, h_flex().id(`casa-scelta-${verbo}`).h(PULSANTE.piccolo).px(SPAZIO.l).items_center().rounded(RAGGIO.controllo)
        .border_1().border_color(acceso && rosso ? pericolo(t) : t.border)
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .when(acceso, (el) => el.cursor_pointer().hover((st) => st.bg(t.hover)).on_click(() => comandi[verbo]()))
        .when(!acceso, (el) => el.opacity(0.5).tooltip(a.perche ?? "Si rinomina un progetto alla volta."))
        .child(div().text_size(TESTO.etichetta).text_color(rosso ? pericolo(t) : t.foreground).child(testo)));
    };
    const n = this.scelti.size;
    const svuota = (cx) => { this.scelti = new Set(); this.acceso = null; cx.notify(); };
    const barra = h_flex().id("casa-scelta").items_center().gap(SPAZIO.xs)
      .child(div().text_size(TESTO.etichetta).text_color(t.foreground).pr(SPAZIO.m).child(`${n === 1 ? "1 progetto scelto" : `${n} progetti scelti`} · Tab e Invio`))
      .child(azione("unisci", "Unisci…"))
      .child(azione("rinomina", "Rinomina…"))
      .child(azione("elimina", "Elimina…", true))
      .child(tasto("casa-scelta-annulla", svuota, h_flex().id("casa-scelta-annulla").h(PULSANTE.piccolo).px(SPAZIO.l).items_center().rounded(RAGGIO.controllo)
        .cursor_pointer().hover((st) => st.bg(t.hover))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => svuota(cx))
        .child(div().text_size(TESTO.etichetta).text_color(t.muted).child("Annulla"))));
    // la riga d'aiuto corta (#6431): quella lunga era tagliata a destra
    const scegli = tasti().tessere.startsWith("⌘") ? "⌘-clic" : "Ctrl-clic";
    const aiuto = div().text_size(TESTO.etichetta).text_color(t.dim).child(`Invio apre · ${scegli} sceglie · Esc torna`);

    return v_flex().id("casa").when(n > 0, (el) => el.key_context(CONTESTO)).track_focus(this.handle).size_full().bg(t.background).rounded(RAGGIO.riquadro)
      .border_1().border_color(t.border).overflow_hidden()
      .on_action("pulsanti.avanti", (_e, cx) => this.gira(1, cx))
      .on_action("pulsanti.indietro", (_e, cx) => this.gira(-1, cx))
      .on_key_down((e, cx) => {
        if (this.linee.tasto(e.key, cx)) return cx.stop_propagation();
        // Esc con una selezione la svuota; senza, torna al terminale come prima
        if (e.key === "escape") {
          if (this.scelti.size) this.scelti = new Set();
          else terminale();
          cx.stop_propagation();
          cx.notify();
          return;
        }
        // Maiusc+Spazio sceglie o toglie la tessera sotto il cursore; Spazio da solo scrive nel campo
        if (e.key === "space" && e.modifiers?.shift) {
          const tt = l[this.at];
          if (tt && tt.tipo !== "nuova") this.scelti = alterna(this.scelti, tt.chiave);
          cx.stop_propagation();
          this.scelta(cx);
          return;
        }
        const dopo = passo(this.at, e.key, l.length, linee ? 1 : col);
        if (dopo === this.at && !["left", "right", "up", "down"].includes(e.key)) return;
        // a destra e a sinistra il cursore del campo vince finché c'è testo: le frecce muovono le tessere
        // solo col campo vuoto
        if ((e.key === "left" || e.key === "right") && this.filtro) return;
        this.at = dopo;
        this.acceso = null;
        if (linee) this.linee.mostra(this.filtro, dopo);
        cx.stop_propagation();
        cx.notify();
      })
      // coi Rami di un progetto davanti la testata è la loro (rami.js)
      .when(!this.linee.dentro(), (el) => el.child(v_flex().flex_none().px(SPAZIO.xxl).pt(SPAZIO.xxl).pb(SPAZIO.xl).gap(SPAZIO.l)
        .child(h_flex().items_center().gap(SPAZIO.l)
          .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Progetti"))
          .when(this.linee.ci, (el) => el.child(this.linee.interruttore(t)))
          .child(div().flex_1())
          // Con una scelta la barra prende anche il posto di Nuovo progetto e Cerca doppioni: accanto a loro usciva
          // dal bordo a 1280 px, e Rinomina ed Elimina non si vedevano (26/11/2026, S8 della prova dal vero).
          .when(!n && sa(shared("arturo.capacita"), "nuovo"), (el) => el.child(pulsante("casa-nuovo-progetto", "plus", "Nuovo progetto", COMANDO_NUOVO_PROGETTO)))
          .when(!n && !linee && sa(shared("arturo.capacita"), "unisci"), (el) => el.child(pulsante("casa-doppioni", "layers", "Cerca doppioni", COMANDO_DOPPIONI)))
          .child(n ? barra : linee ? this.linee.legenda(t, lw) : aiuto))
        .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
          .child(svg(ICONA("search")).size(ICONA_MISURA.grande).text_color(t.muted))
          .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))))
      .when(linee, (el) => el.child(this.linee.corpo(this.filtro, this.at, lw)))
      .child(div().id("casa-tessere").when(!linee, (el) => el.flex_1()).when(!linee, (el) => el.pb(SPAZIO.xxl)).overflow_y_scroll().px(SPAZIO.xxl)
        .on_size_change((m) => {
          // 48: il margine a destra e a sinistra; 8 in più per la barra di scorrimento e gli arrotondamenti,
          // che altrimenti mandano a capo l'ultima tessera della riga (12/11/2026, scatto di hzp)
          // La misura passa da shared: un campo della parte cambiato qui non ridisegna, shared sì.
          const lw = Math.max(0, Math.floor(m.width / scala()) - SPAZIO.xxl * 2 - 8);
          if (shared("arturo.casa.larghezza") !== lw) setShared("arturo.casa.larghezza", lw);
        })
        .child(linee ? div() : l.length
          ? h_flex().flex_wrap().gap(GAP).items_start().children(l.map(tessera))
          : vuoto));
  }
}
