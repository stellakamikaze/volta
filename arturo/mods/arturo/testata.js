// La testata sopra la sessione, la barra di stato in basso (solo stati: i tasti stanno nella Guida, 22/12/2026) e il benvenuto a finestra vuota. La barra di
// stato tiene d'occhio anche le note sulla finestra: ne mostra il conteggio, che apre l'elenco, e avvisa
// quando Claude risponde a una nota.

import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { theme, run, agents, spaces, panes, focused, layout, shared, setShared, watchFolder, notify, nextCommand, window } from "herdr";
import { frase, nomeSpazio } from "./dati.js";
import { config, casaClaude } from "./config.js";
import { attendeScheda, statoScheda } from "./terminali.js";
import { PING, daRimandare } from "./comandi.js";
import { ICONA, punto, pulsante, pulsanteIcona, colore, apriElenco, segnoNota, tasti, nasceSu, segno, motoDi } from "./comuni.js";
import { ICONA_SPOSTA } from "./sposta.js";
import { SPAZIO, MARGINE, RAGGIO, TESTO, PULSANTE, ICONA_MISURA, PALLINO } from "./misure.js";
import { leggiTutte } from "./notaui.js";
import { apriMenuProgetto } from "./menusessione.js";
import { macchinaBreve, progettoTestata, sintesiTestata, titoloTestata, conArturo, suggerimentiCon } from "./sessioni.js";
import { segnoDirettore, quanteLavorano } from "./coda-logica.js";
import { appesa } from "./tetti.js";
import { codaMostrata, davantiDi, pannelloDavanti } from "./tessere.js";
import { registra } from "./registro.js";
import { SUGGERIMENTI } from "./aperture.js";
import { cartellaNote, progettoNota, contaNote, noteAperte, risposteClaude, risposteNuove } from "./nota.js";

// il tetto di una lettura delle note (leggiTutte di notaui.js aspetta 15 s), con margine per il ciclo
const LETTURA_NOTE_MS = 30000;
// rimanda aspetta la barra al più 20 × 150 ms, più il tempo dei suoi comandi: al doppio il suo lavoro è morto (#7295,
// #7309: con 4 s bastava una finestra lenta, e due rimanda insieme mostrano e nascondono la barra)
const RIMANDA_MAX_MS = 6000;
// Le carte della Coda (#5720), come le pubblica la barra (volta.js).
// Una lettura sola: shared() copia la coda intera (decine di KB) a ogni chiamata (#7033).
// Il segno del Direttore (10/12/2026): le sessioni di tutte le macchine ferme su di te, da arturo.coda e
// arturo.orchestra (codasposta.js). Una lettura sola di ciascuna chiave per disegno.
const segnoInBarra = () => {
  const coda = shared("arturo.coda");
  const righe = shared("arturo.orchestra")?.righe;
  return { sd: segnoDirettore(Array.isArray(coda) ? coda : [], Array.isArray(righe) ? righe : []), righe };
};

// Il progetto delle note adesso: quello di arturo.json, altrimenti lo spazio aperto (come il velo).
export function progettoAdesso(scelto) {
  const s = spaces().find((x) => x.active);
  return progettoNota(scelto, nomeSpazio(s));
}
import { voce } from "./suggerimenti.js";
import { SceltaBase } from "./sceltabase.js";

const PANNELLO_MS = 1000;   // quanto si aspetta che il layout dica ciò che un comando ha fatto

function trova(nodo, id) {
  if (nodo?.id === id) return nodo;
  for (const c of nodo?.children ?? []) { const x = trova(c, id); if (x) return x; }
  return null;
}

// La testata (12/11/2026 sera: "si affastellano tante cose, non si capisce"): a sinistra il
// titolo del progetto, che non si taglia, e sotto cosa succede adesso nella sessione aperta, in al più
// cinque parole (la sintesi di titolo-sessione.py, sintesiTestata di sessioni.js), con macchina e stato.
// A destra: Su cosa lavorare se una ripartenza aspetta, poi due icone, cosa è cambiato e Da fare. Sposta su e Contesto del progetto stanno nel menu
// della sessione (22/12/2026). Le schede stanno nella fila sotto
// (Schede), non più qui.
export class Testata {
  // Il pannello Da fare segue chi sta davanti, Progetti o il Direttore (pannelloDavanti di tessere.js). Lo fa la testata:
  // è sempre in vista e Herdr la ridisegna a ogni cambio del layout, quindi niente timer (#7035, #7299). Un comando non
  // parte durante un disegno: si guarda in un giro a parte. Uno fermato da QuickJS dopo un secondo si rifà.
  seguiDavanti(cx) {
    if (davantiDi(layout()) === (shared("arturo.pannello.davanti")?.dove ?? null) || Date.now() - (this.chiesto ?? 0) < PANNELLO_MS) return;
    this.chiesto = Date.now();
    cx.timer.after(0, () => { this.chiesto = 0; this.pannello(); });
  }

  // `messo`: dove l'ultimo comando ha portato il pannello, finché il layout non lo dice. Chi apre e chiude Progetti in
  // fretta leggeva il pannello di prima, e restava nascosto. Lo stato sta in shared: una finestra chiusa su Progetti
  // riapre sul terminale, e il pannello deve tornare.
  pannello() {
    const lay = layout(), ora = davantiDi(lay), stato = shared("arturo.pannello.davanti"), p = trova(lay, "pannello");
    if (!p) return setShared("arturo.pannello.davanti", { dove: ora, prima: null });
    if (this.messo && (Boolean(p.hidden) === this.messo.nascosto || Date.now() - this.messo.quando > PANNELLO_MS)) this.messo = null;
    const { fai, dove, prima } = pannelloDavanti(stato, ora, this.messo ? this.messo.nascosto : Boolean(p.hidden), conArturo(shared("arturo.capacita")));
    setShared("arturo.pannello.davanti", { dove, prima });
    if (!fai) return;
    this.messo = { nascosto: fai === "layout.hide", quando: Date.now() };
    run(fai, { id: "pannello" });
  }

  render(cx) {
    this.seguiDavanti(cx);
    const t = theme();
    const s = spaces().find((x) => x.active);
    // col Direttore aperto (step 5 del suo piano, 22/11/2026) la testata dice "Direttore" e niente della sessione
    // nascosta dietro: prima diceva il progetto e lo stato di una scheda che non si vedeva
    const direttore = codaMostrata(layout());
    const tab = direttore ? null : s?.tabs.find((x) => x.active);
    // lo stato della scheda aperta, non quello dello spazio: uno spazio "ti aspetta" se una sola delle
    // sue schede aspetta, e la testata lo diceva sopra una sessione che lavorava
    const st = direttore ? null : statoScheda(s, tab);
    const davanti = direttore ? null : shared("arturo.volta.davanti");
    // di una sessione che Volta conosce si ripete la riga della colonna: Herdr dice "ferma" anche di una che ti ha
    // chiesto qualcosa, e la testata diceva "Aspetta un tuo comando" accanto a "Ti aspetta" (#7862)
    const f = (tab ? davanti?.frase : null) ?? (st ? frase(st) : null);
    const pannello = trova(layout(), "pannello");
    // il pannello changes di Herdr (#5592): cosa ha cambiato la sessione nei file del progetto
    const cambiamenti = trova(layout(), "cambiamenti");
    // La macchina dove gira la sessione della scheda aperta (shared arturo.volta.dove di volta.js): una
    // scheda che aggancia una sessione di un'altra macchina dice quella; le altre sono di questa macchina.
    const f2 = focused();
    const term = (f2?.terminal && panes().some((p) => p.terminal === f2.terminal && p.tab === tab?.id)) ? f2.terminal
      : panes().find((p) => p.tab === tab?.id)?.terminal;
    const dv = shared("arturo.volta.dove");
    const macchina = tab ? (dv?.schede?.[term] ?? dv?.qui ?? null) : null;
    // si dice solo una macchina che non è questa, e solo uno stato che il segno accanto non dice già (22/12/2026)
    const altrove = macchina && macchina !== dv?.qui ? macchinaBreve(macchina) : null;
    // su quale ramo o in quale cartella, solo se un'altra sessione viva del progetto lavora altrove (#7115)
    const luogo = tab ? davanti?.luogo ?? null : null;
    const sintesi = tab ? sintesiTestata(davanti, tab.named ? tab.name : null) : null;
    const stato = f && (f.colore !== "working" || !sintesi) ? f.testo : null;
    const noti = shared("arturo.progetti");
    const progetto = direttore ? "Direttore" : s ? titoloTestata(s.name, s.machine ? null : davanti, noti) : "Volta";
    // il tasto destro sul titolo: il menu di quel progetto, con Rinomina (#6967)
    const suo = !direttore && s ? progettoTestata(s.name, s.machine ? null : davanti, noti) : null;
    // le icone della testata sono quelle del piede della colonna (pulsanteIcona, 36 px): stessa misura,
    // stesso suggerimento e stessa lettura a voce
    const bottone = (id, icona, testo, azione) => pulsanteIcona(id, icona, testo, azione);
    // senza la CLI di Arturo (F5 del piano, #6827) niente checklist, contesto e Da fare
    const arturo = conArturo(shared("arturo.capacita"));
    // il titolo parte dal bordo del riquadro della sessione sotto (padding di work-body, 12 = MARGINE)
    return h_flex().size_full().bg(t.chrome).px(MARGINE).gap(SPAZIO.xs).items_center()
      .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs).pr(SPAZIO.m)
        .child(div().id("testata-titolo").flex_none()
          .when(Boolean(suo), (el) => el.on_mouse_down("right", (_e, cx) => { if (apriMenuProgetto(suo.chiave, suo.titolo, "testata")) cx.stop_propagation(); }))
          .font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child(progetto))
        .when(Boolean(sintesi) || Boolean(f) || Boolean(altrove) || Boolean(luogo), (el) => el.child(h_flex().id("testata-stato").min_w(0).gap(SPAZIO.s + 2).items_center()
          .when(Boolean(f), (e) => e.child(segno(colore(t, f.colore), motoDi(f.colore), PALLINO)))
          .when(Boolean(sintesi), (e) => e.child(div().id("testata-sintesi").flex_none().text_size(TESTO.etichetta).text_color(t.foreground).child(sintesi)))
          .child(div().id("testata-dove").min_w(0).truncate().text_size(TESTO.etichetta).text_color(t.dim)
            .child(rigaDove(Boolean(sintesi), altrove, stato, luogo))))))
      // La checklist (checklist.js, 17/11/2026), col suo numero: solo finché una ripartenza di /inizio aspetta la
      // scelta (#6973). Senza, i todo del progetto stanno in Da fare, e ⌘⇧S apre lo stesso la checklist.
      .when(arturo && Boolean(davanti?.checklist), (el) => el.child(div().flex_none().pr(SPAZIO.s)
        .child(pulsante("checklist", "circle-check", `Su cosa lavorare · ${davanti.checklist}`, () => run("arturo.checklist"), true, "piccolo"))))
      // Lo spostamento su un'altra macchina parte dal menu della sessione (Sposta su…): qui si vede mentre dura.
      .when(Boolean(davanti?.sposto), (el) => el.child(h_flex().id("sposta-in-corso").flex_none().h(PULSANTE.grande).px(SPAZIO.m).gap(SPAZIO.s + 2).items_center().text_size(TESTO.etichetta).text_color(t.working)
          .child(svg(ICONA_SPOSTA).size(ICONA_MISURA.grande)).child(div().child("La sposto…"))))
      // Cosa è cambiato (#5592): il diff git della cartella della sessione, anche senza Arturo. Col Direttore
      // davanti non c'è una sessione; un layout vecchio senza il nodo non ha il pannello da mostrare.
      .when(!direttore && Boolean(cambiamenti), (el) => el.child(bottone("cambiamenti", "git-compare",
        cambiamenti.hidden ? "Mostra cosa è cambiato" : "Nascondi cosa è cambiato", () => run("layout.toggle", { id: "cambiamenti" }))))
      .when(arturo, (el) => el.child(bottone("dafare", "panel-right", pannello?.hidden ? "Mostra Da fare" : "Nascondi Da fare", () => run("layout.toggle", { id: "pannello" }))));
  }
}

// La fila delle schede sotto la testata (parte "schede" del layout), disegnata come schede vere: la
// scheda aperta ha il fondo del terminale e si attacca alla linea sotto, le altre restano sul fondo della
// finestra. Ogni scheda ha il segno del suo stato e, col puntatore sopra o da aperta, la X che la chiude
// come ⌘W (arturo.volta-chiudi: una sessione di Volta va in congedo). In fondo il + delle tessere (⌘T).
export class Schede {
  init() { this.sopra = null; }

  render() {
    const t = theme();
    const s = spaces().find((x) => x.active);
    const tabs = s?.tabs ?? [];
    const fondo = t.background ?? t.surface;
    const scheda = (x, i) => {
      // ferma per Herdr, ma in colonna ti aspetta: il segno è quello della colonna (#7862)
      const sx = !["working", "blocked"].includes(x.status) && attendeScheda(x) ? "blocked" : x.status;
      const fx = sx ? frase(sx) : null;
      const vediX = x.active || this.sopra === x.id;
      return h_flex().id(`scheda-${x.id}`).flex_none().max_w(LARGA).min_w(0).h(ALTA).pl(SPAZIO.l).pr(SPAZIO.s + 2).gap(SPAZIO.s + 2).items_center().rounded_t(RAGGIO.riga).cursor_pointer()
        .border_t(1).border_l(1).border_r(1)
        .when(x.active, (el) => el.relative().bg(fondo).border_color(t.border).text_color(t.foreground)
          // la linea accesa in alto: la scheda aperta si vede anche con la coda dell'occhio
          .child(div().id(`scheda-acc-${x.id}`).absolute().top(0).left(SPAZIO.m).right(SPAZIO.m).h(SPAZIO.xs).rounded_full().bg(t.accent)))
        .when(!x.active, (el) => el.border_color(t.chrome).text_color(t.muted).hover((st) => st.bg(t.hover)))
        // ridisegna solo se cambia: passando alla scheda vicina l'uscita arriva dopo l'entrata (12/12/2026)
        .on_hover((h, cx) => { const prima = this.sopra; if (h) this.sopra = x.id; else if (this.sopra === x.id) this.sopra = null; if (this.sopra !== prima) cx.notify(); })
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click(() => run("tab.select", { id: x.id }))
        .when(Boolean(fx), (el) => el.child(segno(colore(t, fx.colore), motoDi(fx.colore), PALLINO)))
        .child(div().min_w(0).truncate().text_size(TESTO.etichetta).child(nomeScheda(x, i)))
        // la X è più piccola delle icone della scala (11 px in un quadrato di 17): sta dentro la scheda
        .child(div().id(`scheda-x-${x.id}`).flex_none().p(3).rounded(RAGGIO.controllo - 1)
          .when(!vediX, (el) => el.invisible())
          .when(vediX, (el) => el.cursor_pointer().hover((st) => st.bg(t.selected))
            .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
            .on_click((_e, cx) => { cx.stop_propagation(); chiudiScheda(x); }))
          .tooltip("Chiudi la scheda")
          .child(svg(ICONA("x")).size(11).text_color(t.dim)));
    };
    // le schede partono dallo stesso bordo del titolo della testata e del riquadro della sessione
    return h_flex().size_full().bg(t.chrome).px(MARGINE).gap(SPAZIO.xs).items_end().border_b(1).border_color(t.border)
      .children(tabs.map(scheda))
      // il + è un pulsante piccolo della scala, centrato sull'altezza della scheda (32 - 28 = 4: 2 sopra e 2 sotto)
      .child(div().flex_none().mb(SPAZIO.xs).child(pulsanteIcona("scheda-nuova", "plus", "Nuova scheda", () => run("arturo.casa"), { misura: "piccolo" })));
  }
}

// La larghezza massima di una scheda: oltre, il nome si taglia.
const LARGA = 240;
// L'altezza di una scheda: la fila è alta 38 (layouts/arturo.json), la scheda tocca la linea in basso.
const ALTA = 32;

// Il nome di una scheda: quello che le ha dato Herdr o Volta (il titolo della sessione), altrimenti un numero.
export const nomeScheda = (x, i) => (x.named && x.name ? x.name : `Scheda ${i + 1}`);

// La X di una scheda: la porta davanti e manda il comando di ⌘W, così fa lo stesso (congedo di una
// sessione di Volta, chiusura di Herdr per il resto).
function chiudiScheda(x) {
  run(`arturo.volta-chiudi-${x.id}`);
}

// Dopo la sintesi, macchina, ramo o cartella e stato in grigio: "· MacBook Air · ramo colori · Claude sta lavorando".
export function rigaDove(conSintesi, macchina, stato, luogo = null) {
  const r = [macchina, luogo, stato].filter(Boolean).join(" · ");
  return r && conSintesi ? `· ${r}` : r;
}

export class Stato {
  init(_p, cx) {
    this.note = [];
    this.scelto = null;
    this.py = "python3";
    this.viste = null;      // le risposte di Claude già viste, per nota
    cx.spawn(async (cx) => {
      const c = await config();
      this.py = c.python;
      this.chi = c.chi;
      this.scelto = c.note_progetto;
      setShared("arturo.note.progetto", this.scelto ?? null);   // per il conto del piede (barra.js)
      await this.leggi();
      cx.notify();
      this.guarda(cx);
    });
    // Senza la cartella delle note (nessuna nota ancora) il watch non parte: il timer rilegge e riprova.
    // Col watch attivo su macOS e Windows il timer non rilegge (12/12/2026): lì il watch è ricorsivo e vede
    // già ogni nota.json, e la rilettura era un Python ogni 30 s per niente. Su Linux non è ricorsivo.
    cx.timer.every(30000, (cx) => {
      // Una lettura caduta o appesa si riprova da qui anche col watch attivo: nessun file cambia, e il watch tace (#7506).
      if (this.guardo && this.letteBene && !this.leggo && window()?.platform !== "linux") return;
      cx.spawn(async (cx) => { await this.leggi(); cx.notify(); this.guarda(cx); });
    });
    // Con la barra nascosta (⌘B) i comandi non li legge nessuno: Herdr li consegna solo alle parti
    // mostrate, e i tasti (⌘O, ⌘T, ⌘⇧N) non facevano niente. La barra di stato resta mostrata: legge
    // i comandi anche lei e agisce solo a barra nascosta (daRimandare).
    cx.spawn(async (cx) => {
      for (;;) {
        const c = await nextCommand();
        // rimanda gira in un lavoro suo (#7295): un'interruzione del tetto lì dentro non uccide il ciclo. I
        // comandi restano uno alla volta (due rimanda insieme mostrerebbero e nasconderebbero la barra), ma
        // un lavoro interrotto non torna mai: dopo RIMANDA_MAX_MS il ciclo legge il comando dopo.
        const lavoro = new Promise((fatto) => cx.spawn(async (cx) => {
          await cx.sleep(0);
          try { await this.rimanda(c, cx); } catch { /* il comando dopo si legge lo stesso */ }
          fatto();
        }));
        // il tetto si toglie appena rimanda torna: prima ogni comando lasciava un'attesa di 4 s (#7309)
        let scade = () => {};
        const scaduto = new Promise((f) => { scade = f; });
        const tetto = cx.timer.after(RIMANDA_MAX_MS, () => scade());
        await Promise.race([lavoro, scaduto]);
        tetto.cancel();
      }
    });
  }

  // Mostra la barra, aspetta che riceva i comandi e le rimanda `c`. Che li riceve lo dice lei: risponde
  // al comando di controllo scrivendo l'ora in shared arturo.barra.viva. Al massimo 3 secondi.
  async rimanda(c, cx) {
    if (!daRimandare(c, Boolean(trova(layout(), "sidebar")?.hidden))) return;
    const da = Date.now();
    run("layout.toggle", { id: "sidebar" });
    for (let i = 0; i < 20; i++) {
      run(`arturo.${PING}`);
      await cx.sleep(150);
      if (Number(shared("arturo.barra.viva")) >= da) return run(`arturo.${c}`);
    }
    notify({ title: "La barra di sinistra non risponde", body: "Mostrala con il suo tasto e riprova.", level: "warning" });
  }

  // Un nota.json che cambia (il velo, o Claude con arturo note) si rilegge subito.
  guarda(cx) {
    if (this.guardo) return;
    this.guardo = true;
    cx.spawn(async (cx) => {
      try {
        // la lettura gira in un lavoro suo: una che non torna fermava il ciclo, e i cambi dopo non si vedevano (#7506)
        for (;;) { await watchFolder(cartellaNote(await casaClaude())); cx.spawn(async (cx) => { await this.leggi(); cx.notify(); }); }
      } catch { this.guardo = false; }
    });
  }

  // Una lettura alla volta; un cambio arrivato durante la lettura ne chiede un'altra subito dopo. Una lettura
  // che non torna si lascia andare dopo due volte LETTURA_NOTE_MS (#6109): prima le note restavano ferme.
  async leggi() {
    if (this.leggo && !appesa(this.leggo, LETTURA_NOTE_MS)) { this.ancora = true; return; }
    if (this.leggo) registra("attesa appesa", { attesa: "note della testata", ms: Date.now() - this.leggo });
    const mio = (this.leggo = Date.now());
    try {
      do {
        this.ancora = false;
        this.letteBene = false;
        const tutte = await leggiTutte(this.py, this.chi);
        if (!tutte) continue;
        this.letteBene = true;
        const note = tutte.map((x) => ({ ...x.nota, dove: { ...x.nota.dove, testo_terminale: null } }));
        const nuove = risposteNuove(this.viste, note);
        this.viste = risposteClaude(note);
        this.note = note;
        setShared("arturo.note", note);
        for (const n of nuove) {
          const numero = noteAperte(note, n.progetto).find((x) => x.id === n.id)?.numero;
          const ultima = n.filo.filter((v) => v.chi === "claude").pop();
          notify({ title: numero ? `Hai una risposta alla nota ${numero}` : "Hai una risposta a una nota",
            body: ultima?.testo ?? n.testo, level: "info", timeout: 8000, action: { name: "arturo.note" } });
        }
      } while (this.ancora && this.leggo === mio);
    } finally {
      if (this.leggo === mio) this.leggo = false;
    }
  }

  render() {
    const t = theme();
    const a = agents();
    const n = (st) => a.filter((x) => x.status === st).length;
    const pezzo = (id, c, testo) => h_flex().id(id).gap(SPAZIO.s + 2).items_center().child(punto(c, PALLINO)).child(testo);
    const k = tasti();
    const quante = contaNote(this.note, progettoAdesso(this.scelto)).aperte;
    const { sd, righe } = segnoInBarra();
    const lavorano = quanteLavorano(righe, n("working"));
    return h_flex().size_full().px(SPAZIO.xl).gap(SPAZIO.xl).items_center().bg(t.chrome).border_t(1).border_color(t.border).text_size(TESTO.etichetta).text_color(t.muted)
      // "scheda", non "sessione" (22/11/2026): le sessioni delle altre macchine ci sono anche senza schede qui
      // agents() conta le schede con Claude: con una scheda vuota aperta "Nessuna scheda aperta" era falso (#6926).
      // Una scheda agganciata Herdr può non riconoscerla: "Nessuna sessione nelle schede" stava sotto una sessione
      // aperta e accanto a "4 al lavoro" (26/12/2026). La frase esce solo se non c'è altro da dire, e parla di tutte.
      .when(a.length === 0 && !lavorano && !sd, (el) => el.child(pezzo("stato-sessioni", t.idle, "Nessuna sessione al lavoro")))
      // col segno del Direttore i conti delle sole schede di qui tacciono: due numeri diversi per "ti aspetta" confondono
      .when(!sd && n("blocked") > 0, (el) => el.child(pezzo("stato-aspettano", t.blocked, div().text_color(t.foreground).child(`${n("blocked")} ti aspett${n("blocked") > 1 ? "ano" : "a"}`))))
      .when(lavorano > 0, (el) => el.child(pezzo("stato-lavoro", t.working, `${lavorano} al lavoro`)))
      .when(!sd && n("done") > 0, (el) => el.child(pezzo("stato-finito", t.done, `${n("done")} hanno finito`.replace(/^1 hanno/, "1 ha"))))
      // senza "non ti aspetta" (#6919): la riga della colonna legge la sonda, e può dire "Ti aspetta" della stessa sessione
      .when(!sd && a.length > 0 && !n("blocked") && !lavorano && !n("done"), (el) => el.child(pezzo("stato-sessioni", t.idle, a.length > 1 ? `${a.length} sessioni aperte` : "1 sessione aperta")))
      .when(quante > 0, (el) => el.child(h_flex().id("stato-note").gap(SPAZIO.s + 2).items_center().cursor_pointer()
        .text_color(t.foreground).hover((s) => s.text_color(t.accent))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click(() => apriElenco())
        .child(punto(segnoNota(t).fondo, PALLINO)).child(`${quante === 1 ? "1 nota" : `${quante} note`} · ${k.elenco}`)))
      // il segno del Direttore (10/12/2026): le sessioni di tutte le macchine ferme su di te; rosso se una ti
      // aspetta o è in errore, verde se hanno solo finito. Il clic apre il Direttore come ⌘J e va nel registro.
      .when(Boolean(sd), (el) => el.child(h_flex().id("stato-coda").gap(SPAZIO.s + 2).items_center().cursor_pointer()
        .text_color(t.foreground).hover((s) => s.text_color(t.accent))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click(() => { registra("direttore", { azione: "segno", aspettano: sd.aspettano, finite: sd.finite }); run("arturo.coda"); })
        .child(punto(sd.urgente ? t.blocked : t.done ?? t.accent, PALLINO)).child(`${sd.testo} · ${k.coda}`)));
  }
}

export class Benvenuto {
  init(_p, cx) {
    this.base = new SceltaBase();   // la cartella dei progetti, alla prima installazione (#6976)
    this.base.init(cx);
  }

  render() {
    const t = theme();
    if (spaces().length > 0 || shared("arturo.guida.aperta")) return div();
    const haProgetti = Object.keys(shared("arturo.progetti") ?? {}).length > 0;
    // Chi non ha progetti parte dalla ricerca; chi li ha, da cosa fare adesso.
    const scelti = (haProgetti ? ["guidami", "riprendi", "ricorda", "trova"] : ["trova", "riprendi", "ricorda", "guidami"])
      .map((id) => SUGGERIMENTI.find((x) => x.id === id));
    const visti = suggerimentiCon(scelti, shared("arturo.capacita"));
    const base = this.base?.render(t) ?? null;
    // Largo 520 quando c'è spazio; in una finestra stretta si restringe e le carte vanno a capo (#5077).
    return v_flex().w_full().max_w(520).px(SPAZIO.xl).pt(SPAZIO.xxl).pb(SPAZIO.xxl).gap(SPAZIO.xl)
      .child(v_flex().gap(SPAZIO.m)
        .child(div().id("benvenuto-titolo").font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Cosa facciamo oggi?"))
        .child(div().id("benvenuto-testo").w_full().whitespace_normal().text_size(TESTO.riga).text_color(t.muted)
          .child(haProgetti
            ? `Parti da una di queste richieste, oppure cerca un progetto con ${tasti().apri}.`
            : conArturo(shared("arturo.capacita")) ? "Comincia facendo trovare ad Arturo i tuoi progetti. Oppure scrivigli cosa ti serve, come in una chat."
            : "Scrivi a Claude cosa ti serve, come in una chat.")))
      .when(Boolean(base), (el) => el.child(base))
      .child(h_flex().flex_wrap().gap(SPAZIO.m + 2)
        // due per riga quando entrano (almeno 200 l'una), altrimenti una sotto l'altra
        // le due carte di una riga sono alte uguali: quella col testo corto restava a metà altezza (26/12/2026)
        .items_stretch()
        .children(visti.map((s, i) => v_flex().flex_1().min_w(200).child(voce(t, s, i === 0).flex_1()))))
      .child(h_flex().flex_wrap().gap(SPAZIO.m + 2).items_center()
        // il dialogo di ⌘N, un nome per un gesto solo (#7889): lo apre la barra
        .child(pulsante("b-nuova", "square-pen", "Nuova richiesta", () => run("arturo.compito"), !haProgetti ? false : true))
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Altre richieste in Cosa posso chiedere, in basso a sinistra")))
      // la stessa scelta della barra: qui Nuova richiesta la segue, quindi si vede anche qui
      .when(Boolean(nasceSu(t)), (el) => el.child(nasceSu(t)));
  }
}
