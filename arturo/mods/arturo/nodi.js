// La vista Nodi della schermata Progetti (#8097): ogni reparto al centro dei suoi progetti, i sottoprogetti legati al loro. Il
// colore di un nodo dice da quanti giorni non fa un passo, la grandezza quanto lavoro c'è stato, il bordo arancio che tocca alla
// persona. Un clic avvicina la famiglia e mostra il dettaglio, un altro apre i Rami. I calcoli stanno in nodi-logica.js, i dati
// nella vista Linee che la tiene. La posa si calcola fuori dal disegno, perché Volta ferma un disegno oltre i 50 ms.

import { div, PathBuilder, Background } from "gpui-kit";
import { h_flex, v_flex, ScrollHandle } from "gpui-base";
import { theme, shared, setShared, notify } from "herdr";
import { gesto, scala } from "./comuni.js";
import { annota } from "./registro.js";
import { dataBreve } from "./linee-logica.js";
import { CORPO, CORPO_REPARTO, DETTAGLIO, DETTAGLIO_STRETTO, GRADI, LARGO_TRE, accanto, accesi, comandi, conferme, dettaglio, firma, giorni, inquadra, nodiDi, posa, righeDi, sintesi, trovati, vista } from "./nodi-logica.js";
import { apriMenuCentro } from "./menusessione.js";
import { FILTRI, comandiUi, filtri, pastiglia } from "./nodifiltri.js";
import { tappaCentro, temaCentro } from "./operazioni.js";
import { usoLinee } from "./linee.js";
import { PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";

const MISURA = "arturo.nodi.misura";
// Quanto è pieno il colore di ogni grado di calore, dal freddo al caldo.
const CALORE = [0.06, 0.18, 0.34, 0.52, 0.72];
// Quanto resta di un nodo spento: la tinta dei tracciati, e i testi.
const SPENTO = 0.28, TESTO_SPENTO = 0.35;
const LEGENDA_SOPRA = 1100, LEGENDA_INTERA = 760;
// Dopo quanti ms di conti la posa cede il turno a Volta.
const CEDE_MS = 30;
const ARCHIVO = "Arturo Archivo";
// La riga dei temi nel dettaglio: il titolo accanto alle pastiglie, e quanto è alta ogni riga.
const TEMA_TITOLO = 46, TEMA_RIGA = PULSANTE.fitto + SPAZIO.s;

// Quattro curve e non arc_to, che schiaccia i cerchi piccoli (2/1/2027, finestra di prova). 0,5523: il braccio di un quarto di cerchio.
const cerchio = (b, x, y, r) => { const c = r * 0.5523; return b.move_to(x - r, y).cubic_bezier_to(x, y - r, x - r, y - c, x - c, y - r).cubic_bezier_to(x + r, y, x + c, y - r, x + r, y - c)
  .cubic_bezier_to(x, y + r, x + r, y + c, x + c, y + r).cubic_bezier_to(x - r, y, x - c, y + r, x - r, y + c).close(); };
const filo = (b, [x, y, a, c]) => b.move_to(x, y).line_to(a, c);

export class Nodi {
  constructor(linee) {
    this.linee = linee;
    this.mappa = null;        // l'ultima posa finita, con la sua `firma`
    this.corre = null;        // la firma della posa che si sta calcolando
    this.scelto = null;       // la chiave del nodo avvicinato
    this.filtroVisto = "";    // la ricerca di quando è stato scelto: se cambia, la mappa torna intera
    this.mosso = false;       // il cursore si vede, dopo una freccia
    this.tappe = new Map();   // le tappe appena dette, per chiave: { n, scritta }. Valgono finché i dati riletti non le portano
    this.temi = new Map();    // i temi appena detti, come le tappe
    this.letti = {};          // i nodi dell'ultimo centro letto
    this.vista = {};          // quelli che passano i filtri, con le file dei gruppi
    this.aperti = false;      // i filtri aperti, su una finestra stretta
    this.scorri = ScrollHandle.new();
  }

  attiva() { return this.linee.attiva() && this.linee.vista() === "nodi"; }

  // I dati della vista, con le tappe che la persona ha appena toccato.
  centro() { return this.leggi().centro; }

  // Ogni progetto e sottoprogetto, e quelli che i filtri lasciano: la mappa, le frecce e la ricerca girano su questi.
  tutti() { return this.leggi().nodi; }

  nodi() { return this.filtrati().nodi; }

  filtrati() {
    const letti = this.leggi(), f = filtri(), segno = JSON.stringify(f);
    if (this.vista.letti !== letti || this.vista.segno !== segno) this.vista = { letti, segno, ...vista(letti.centro, letti.nodi, f) };
    return this.vista;
  }

  // Le scelte appena toccate, in una riga: finché i dati riletti non le portano valgono sopra di loro.
  dette() { return [this.tappe, this.temi].map((m) => [...m].map(([k, x]) => `${k}=${x.n}`).join()).join("|"); }

  leggi() {
    const da = this.linee.centro, dette = this.dette();
    if (this.letti.da === da && this.letti.dette === dette) return this.letti;
    const tema = (p) => (this.temi.has(p.k) ? { ...p, tema: this.temi.get(p.k).n } : p);
    const tappa = (p) => (this.tappe.has(p.k) && p.avanza ? { ...p, avanza: { ...p.avanza, t: this.tappe.get(p.k).n, confermata: true } } : p);
    const centro = dette === "|" ? da : { ...da, progetti: da.progetti.map((p) => ({ ...tema(tappa(p)), sotto: p.sotto.map(tema) })) };
    this.letti = { da, dette, centro, nodi: nodiDi(centro) };
    return this.letti;
  }

  // Cosa cambia la posa: la misura della mappa, i dati riletti, i filtri e i temi toccati. Lo guarda casa.js a ogni disegno.
  segno() { return this.attiva() ? `|${shared(MISURA) ?? ""}|${this.linee.letture}|${JSON.stringify(filtri())}|${this.dette()}` : ""; }

  misura() { return String(shared(MISURA) ?? "0x0").split("x").map(Number); }

  // Una posa nuova solo se cambia la mappa; intanto resta quella di prima. Se ne parte un'altra, questa si ferma.
  segui(cx) {
    const [W, H] = this.misura();
    if (!this.attiva() || !this.linee.centro || W < 1 || H < 1) return;
    const { nodi, file } = this.filtrati(), f = `${firma(nodi, W, H)}|${JSON.stringify(file)}`;
    if (f === (this.corre ?? this.mappa?.firma)) return;
    this.corre = f;
    cx.spawn(async (cx) => {
      try {
        const giri = posa(nodi, file, W, H);
        let da = Date.now(), r = giri.next();
        while (!r.done) {
          if (Date.now() - da > CEDE_MS) { await cx.sleep(0); da = Date.now(); }
          if (this.corre !== f) return;
          r = giri.next();
        }
        this.mappa = { ...r.value, firma: f };
      } catch (e) { annota("nodi", e); }
      this.corre = null;
      cx.notify();
    });
  }

  riletto() { for (const m of [this.tappe, this.temi]) for (const [k, x] of m) if (x.scritta) m.delete(k); }

  // I progetti della vista per la ricerca: le frecce girano fra questi, e il cursore di casa.js è un posto qui dentro.
  elenco(filtro) { return this.linee.centro ? (trovati(this.nodi(), filtro) ?? this.nodi()).map((z) => z.p) : []; }

  // Il nodo avvicinato, o null: una ricerca nuova o un progetto sparito riportano la mappa intera.
  vicino() { return this.scelto !== null && this.filtroVisto === this.linee.casa.filtro && this.nodi().some((z) => z.k === this.scelto) ? this.scelto : null; }

  intera() { this.scelto = null; this.mosso = false; }

  // Un filtro toccato: la mappa torna intera dall'inizio, e la tastiera al campo.
  filtra(piu, cx) {
    usoLinee("filtri");
    setShared(FILTRI, { ...filtri(), ...piu });
    this.intera();
    this.linee.casa.at = 0;
    this.scorri.scroll_to_item(0);
    this.linee.casa.input.focus();
    cx.notify();
  }

  avvicina(k) {
    const casa = this.linee.casa, at = this.elenco(casa.filtro).findIndex((p) => p.k === k);
    this.scelto = k;
    this.filtroVisto = casa.filtro;
    if (at >= 0) casa.at = at;
  }

  // Il clic su un nodo: il primo avvicina, il secondo apre i Rami. La tastiera torna al campo, se no Invio non arriverebbe.
  clic(k, cx) {
    if (k === this.vicino()) return this.linee.entra(k, cx);
    usoLinee("avvicina");
    this.avvicina(k);
    this.linee.casa.input.focus();
    cx.notify();
  }

  // Invio: da vicino apre i Rami, col cursore in vista avvicina, altrimenti mostra il cursore.
  invio(cx) {
    const k = this.vicino(), { filtro, at } = this.linee.casa;
    if (k) return this.linee.entra(k, cx);
    const p = this.elenco(filtro)[at];
    if (!p) return;
    if (filtro || this.mosso) { usoLinee("avvicina"); this.avvicina(p.k); } else this.mostra(filtro, at);
    cx.notify();
  }

  // Le frecce vanno al nodo più vicino da quella parte; con una ricerca scritta destra e sinistra restano al campo.
  tasto(key) {
    const casa = this.linee.casa, k = this.vicino();
    if (key === "escape") { if (k === null) return false; this.intera(); return true; }
    if (!["left", "right", "up", "down"].includes(key) || (casa.filtro && (key === "left" || key === "right"))) return false;
    const l = this.elenco(casa.filtro).map((p) => p.k);
    if (k === null && !this.mosso && !casa.filtro) { this.mostra("", casa.at); return true; }
    const poi = accanto(this.mappa, l, k ?? l[casa.at], key);
    if (!poi) return true;
    if (k !== null) this.avvicina(poi);
    else { casa.at = l.indexOf(poi); this.mostra(casa.filtro, casa.at); }
    return true;
  }

  // Il cursore in vista: una mappa alta scorre, e i nodi sono i figli diretti di chi scorre, dopo i tracciati.
  mostra(filtro, at) {
    const k = this.elenco(filtro)[at]?.k, i = this.nodi().findIndex((z) => z.k === k);
    this.mosso = true;
    if (i >= 0) this.scorri.scroll_to_item(i + 1);
  }

  // La tappa giusta di un progetto, confermata o corretta, e il suo tema.
  tappa(k, n, cx) { usoLinee("tappa"); this.scrivi(this.tappe, k, n, tappaCentro, "La tappa non è cambiata", cx); }

  tema(k, n, cx) { usoLinee("tema"); this.scrivi(this.temi, k, n, temaCentro, "Il tema non è cambiato", cx); }

  // Una scelta toccata nel dettaglio: si vede subito, e torna com'era se non si salva.
  scrivi(dette, k, n, salva, titolo, cx) {
    const detta = { n, scritta: false };
    dette.set(k, detta);
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await salva(k, n);
      detta.scritta = true;
      if (r.ok) return this.linee.rifai(cx, true);
      if (dette.get(k) === detta) dette.delete(k);
      notify({ title: titolo, body: r.testo, level: "warning" });
      cx.notify();
    });
  }

  // Nella testata quando c'è posto, altrimenti nel piede; su una finestra stretta restano il colore e il bordo.
  legenda(t, largo, piede = false) {
    if (piede !== (largo < LEGENDA_SOPRA)) return div();
    const intera = largo >= LEGENDA_INTERA, voce = (id, segno, testo) => h_flex().id(id).flex_none().gap(SPAZIO.s + 2).items_center().child(segno).child(testo);
    return h_flex().id("nodi-legenda").flex_none().gap(SPAZIO.xl).items_center().text_size(TESTO.etichetta).text_color(t.muted)
      .child(h_flex().id("nodi-l-calore").flex_none().gap(SPAZIO.s + 2).items_center().child(intera ? "Ultimo passo: oltre 60 giorni" : "60 giorni")
        .child(h_flex().rounded(SPAZIO.xs).overflow_hidden().border_1().border_color(t.border).children(CALORE.map((c) => div().w(intera ? 18 : 12).h(10).bg(t.accent).opacity(c)))).child(intera ? "fino a 7" : "7"))
      .when(intera, (el) => el.child("Più grande, più lavoro"))
      .child(voce("nodi-l-tuo", div().size(12).rounded_full().border_2().border_color(t.blocked), "tocca a te"))
      .when(intera, (el) => el.child(voce("nodi-l-legame", h_flex().gap(SPAZIO.xs).children([0, 1, 2].map(() => div().w(5).h(1.5).bg(t.accent))), "si citano")));
  }

  // I tracciati, dal basso: i fili, i cerchi coi loro colori, i bordi. Uno per stile, così novanta nodi sono una ventina di strati.
  strati(t, nodi, vivi, px, W, H) {
    const strato = (path, colore) => window.paint_path(path, colore).absolute().left(0).top(0).w(W).h(H);
    const tinta = (colore, quanto, acceso) => Background.solid(colore).opacity(acceso ? quanto : quanto * SPENTO);
    const acceso = (k) => !vivi || vivi.has(k), divisi = (l) => [l.filter((z) => acceso(z.k)), l.filter((z) => !acceso(z.k))].map((x, i) => [x, i === 0]).filter(([x]) => x.length);
    const out = [], tondi = (l, b, piu = 0) => l.reduce((x, z) => { const q = px(z); return cerchio(x, q.x, q.y, q.r + piu); }, b).build();
    for (const [l, spessore, quanto, sotto] of [[nodi.filter((z) => !z.padre), 1.2, 0.2, false], [nodi.filter((z) => z.padre), 1.6, 0.6, true]])
      for (const [x, si] of divisi(l)) out.push(strato(x.reduce((b, z) => { const q = px(z), p = sotto ? px.di(z.padre) : px.hub(z.gruppo); return p ? filo(b, [p.x, p.y, q.x, q.y]) : b; }, PathBuilder.stroke(spessore)).build(), tinta(t.accent, quanto, si)));
    const io = this.vicino(), padre = io && (nodi.find((z) => z.k === io).padre ?? io);
    const legami = (this.linee.centro.legami ?? []).filter((x) => padre && x.includes(padre)).map(([a, b]) => [px.di(a), px.di(b)]).filter(([a, b]) => a && b);
    if (legami.length) out.push(strato(legami.reduce((b, [p, q]) => filo(b, [p.x, p.y, q.x, q.y]), PathBuilder.stroke(1.4)).dash_array([4, 4]).build(), t.accent));
    if (nodi.length) out.push(strato(tondi(nodi, PathBuilder.fill()), t.background));   // il filo non si vede sotto un cerchio chiaro
    for (let g = 0; g < GRADI.length; g++) for (const [x, si] of divisi(nodi.filter((z) => z.grado === g))) out.push(strato(tondi(x, PathBuilder.fill()), tinta(t.accent, CALORE[g], si)));
    for (const [x, si] of divisi(nodi.filter((z) => !z.tuo))) out.push(strato(tondi(x, PathBuilder.stroke(1)), tinta(t.accent, 0.45, si)));
    for (const [x, si] of divisi(nodi.filter((z) => z.tuo))) out.push(strato(tondi(x, PathBuilder.stroke(2.5), 1), tinta(t.blocked, 1, si)));
    return out;
  }

  nodo(t, z, q, { spento, cursore, scelto, oggi }) {
    const mezzo = Math.max(q.r + 2, 10.5), sotto = cursore || scelto;
    return h_flex().id(`no-${z.k}`).absolute().left(q.x - q.r - 4).top(q.y - mezzo - 1).h(2 * mezzo + 2).pl(q.r * 2 + SPAZIO.s + SPAZIO.xs).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .border_1().border_color(sotto ? t.ring : t.background).when(!sotto, (el) => el.hover((st) => st.border_color(t.muted))).when(spento, (el) => el.opacity(TESTO_SPENTO))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { cx.stop_propagation(); this.clic(z.k, cx); })
      .on_mouse_down("right", (_e, cx) => { usoLinee("menu"); apriMenuCentro(z.p); cx.stop_propagation(); })
      .when(q.testo !== z.nome, (el) => el.tooltip(z.nome))
      .child(h_flex().flex_none().h(SPAZIO.xl + SPAZIO.xs).px(SPAZIO.xs).gap(SPAZIO.s + 1).items_center().rounded(SPAZIO.s).bg(scelto ? t.selected : t.background).text_size(CORPO).whitespace_nowrap()
        .child(div().text_color(t.foreground).when(!z.padre, (el) => el.font_semibold()).child(q.testo))
        .child(div().text_color(z.tuo ? t.blocked : t.muted).child(giorni(z.quando, oggi))));
  }

  // Il dettaglio sta sopra la mappa, in basso: se le togliesse spazio la posa si rifarebbe a ogni clic.
  carta(t, centro, z, W, alto) {
    const d = dettaglio(centro, z), tre = W >= LARGO_TRE, nomi = this.nomiTemi(), tinte = { muted: t.muted, blocked: t.blocked };
    const titolo = (testo) => div().text_size(TESTO.etichetta).text_color(t.muted).child(testo);
    const riga = (r) => (r.tinta === "titolo" ? titolo(r.testo) : div().whitespace_normal().text_size(r.tinta === "muted" ? TESTO.etichetta : TESTO.corpo).text_color(tinte[r.tinta] ?? t.foreground).child(r.testo));
    const colonna = (...figli) => v_flex().gap(SPAZIO.s).when(tre, (el) => el.flex_1().min_w(0)).children(figli.flat().filter(Boolean));
    const passi = d.tappa && h_flex().id("nodi-tappe").flex_wrap().gap(SPAZIO.s).items_center().children(d.tappa.nomi.map((nome, i) => {
      const n = i + 1, qui = n === d.tappa.t, fatta = n < d.tappa.t;
      return h_flex().id(`nodi-t-${n}`).flex_none().h(PULSANTE.fitto).px(SPAZIO.m).items_center().rounded(RAGGIO.controllo).border_1().border_color(qui ? t.accent : t.border).cursor_pointer()
        .text_size(TESTO.etichetta).text_color(qui ? t.accent_foreground : fatta ? t.foreground : t.muted).when(qui, (el) => el.bg(t.accent)).when(fatta, (el) => el.bg(t.selected)).when(!qui, (el) => el.hover((st) => st.bg(t.hover)))
        .on_click((_e, cx) => this.tappa(z.k, n, cx)).child(nome);
    })).child(d.tappa.confermata ? div().px(SPAZIO.s).text_size(TESTO.etichetta).text_color(t.muted).child("Confermata")
      : gesto(t, "nodi-giusta", "È giusta", (_e, cx) => this.tappa(z.k, d.tappa.t, cx), t.accent));
    // su una finestra stretta la riga dei temi scorre con le colonne
    const temi = nomi.length > 0 && h_flex().id("nodi-tema").flex_none().items_start().child(h_flex().flex_none().w(TEMA_TITOLO).h(PULSANTE.fitto).items_center().child(titolo("Tema")))
      .child(h_flex().flex_1().min_w(0).flex_wrap().gap(SPAZIO.s).children(nomi.map((nome, i) => pastiglia(t, `nodi-s-${i}`, { nome, accesa: nome === z.p.tema }, (_e, cx) => { if (nome !== z.p.tema) this.tema(z.k, nome, cx); }))));
    const bottone = (id, testo, azione) => gesto(t, id, testo, azione).border_1().border_color(t.border);
    return v_flex().id("nodi-dettaglio").absolute().left(0).right(0).bottom(0).h(alto).px(SPAZIO.xl).pt(SPAZIO.l).pb(SPAZIO.m).gap(SPAZIO.m).bg(t.popover).rounded(RAGGIO.riquadro).border_1().border_color(t.border)
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation()).on_click((_e, cx) => cx.stop_propagation())
      .child(h_flex().flex_none().gap(SPAZIO.m).items_center()
        .child(div().id("nodi-nome").flex_1().min_w(0).truncate().font_family(ARCHIVO).text_size(TESTO.testata).text_color(t.foreground).child(d.nome))
        .child(gesto(t, "nodi-apri", "Apri", (_e, cx) => this.linee.entra(z.k, cx), t.accent).border_1().border_color(t.border))
        .child(bottone("nodi-altro", "Altro", () => { usoLinee("menu"); apriMenuCentro(z.p); }))
        .child(bottone("nodi-intera", "Tutta la mappa", (_e, cx) => { this.intera(); this.linee.casa.input.focus(); cx.notify(); })))
      .child(div().id("nodi-colonne").flex().when(tre, (el) => el.flex_row().gap(SPAZIO.xxl)).when(!tre, (el) => el.flex_col().gap(SPAZIO.m)).flex_1().min_h(0).overflow_y_scroll()
        .child(colonna(d.righe.map(riga)))
        .child(colonna(titolo(d.mezzo.titolo), passi, d.mezzo.righe.map(riga)).when(tre, (el) => el.flex_grow(1.5)))
        .child(colonna(titolo(d.fine.titolo), d.fine.righe.map(riga)))
        .when(temi && !tre, (el) => el.child(temi)))
      .when(temi && tre, (el) => el.child(temi));
  }

  nomiTemi() { return (this.centro().temi ?? []).flat(); }

  // Quanto è alto il dettaglio: su tre colonne la riga dei temi si aggiunge sotto.
  altoCarta(W, H) {
    const nomi = this.nomiTemi(), temi = nomi.length ? SPAZIO.m + TEMA_RIGA * righeDi(nomi, W - 2 * SPAZIO.xl - TEMA_TITOLO) : 0;
    return Math.min(W >= LARGO_TRE ? DETTAGLIO + temi : DETTAGLIO_STRETTO, Math.round(H * 0.6));
  }

  // La mappa dentro una finestra W × H: intera scorre, da vicino sta ferma e sotto ha il dettaglio.
  piano(t, filtro, at, W, H) {
    const centro = this.centro(), nodi = this.nodi(), m = this.mappa, k = this.vicino(), vivi = accesi(nodi, centro.legami ?? [], k, filtro);
    const alto = k ? this.altoCarta(W, H) : 0;
    const [s, dx, dy] = k ? inquadra(m, nodi, k, W, H - alto) : [1, 0, 0], rs = Math.sqrt(s), alta = k ? H : m.H, oggi = centro.oggi;
    const punti = new Map(nodi.map((z) => [z.k, m.posti.get(z.k), z]).filter((x) => x[1]).map(([c, q, z]) => [c, { x: q.x * s + dx, y: q.y * s + dy, r: z.r * rs, testo: q.testo }]));
    const px = (z) => punti.get(z.k);
    px.di = (c) => punti.get(c);
    px.hub = (g) => { const h = m.hub.find((x) => x.nome === g); return h && { x: h.x * s + dx, y: h.y * s + dy }; };
    // un nodo nato dopo l'ultima posa aspetta quella nuova; da vicino chi è fuori dalla finestra non si disegna
    const posati = nodi.filter((z) => punti.has(z.k)), dentro = (z) => { const q = px(z); return !k || (q.x > -260 && q.x < W + 40 && q.y > -40 && q.y < H - alto + 40); };
    const cursore = k ? null : this.mosso || filtro ? this.elenco(filtro)[at]?.k : null;
    const gruppo = k && nodi.find((z) => z.k === k).gruppo;
    const hub = (h) => { const q = px.hub(h.nome); return h_flex().absolute().left(q.x - h.w / 2 - SPAZIO.s).top(q.y - 11).w(h.w + SPAZIO.m).h(22).justify_center().items_center().rounded(SPAZIO.s).bg(t.background)
      .font_family(ARCHIVO).text_size(CORPO_REPARTO).whitespace_nowrap().text_color(t.foreground).when(gruppo ? gruppo !== h.nome : Boolean(vivi), (el) => el.opacity(TESTO_SPENTO)).child(h.nome); };
    const fondo = div().relative().flex_none().w(W).h(alta).children(this.strati(t, posati, vivi, px, W, alta)).children(m.hub.map(hub));
    return [div().id("nodi-piano").absolute().left(0).top(0).w(W).h(H).when(!k, (el) => el.overflow_y_scroll().track_scroll(this.scorri)).when(Boolean(k), (el) => el.overflow_hidden())
      .on_click((_e, cx) => { if (this.scelto === null) return; this.intera(); cx.notify(); })
      .child(fondo)
      .children(posati.filter(dentro).map((z) => this.nodo(t, z, px(z), { spento: Boolean(vivi) && !vivi.has(z.k), cursore: z.k === cursore, scelto: z.k === k, oggi }))),
    ...(k ? [this.carta(t, centro, this.tutti().find((z) => z.k === k), W, alto)] : [])];
  }

  corpo(filtro, at, largo) {
    const t = theme(), tutti = this.tutti(), [W, H] = this.misura(), [mossi, aspetta] = sintesi(tutti), c = comandi(this.centro(), tutti, filtri()), vuota = !this.nodi().length, tappe = conferme(this.centro()), { letto } = this.linee.centro;
    const niente = filtro.trim() && !this.elenco(filtro).length, nascosti = niente && c.filtrata && trovati(tutti, filtro).length > 0;
    const togli = (id) => gesto(t, id, "Togli i filtri", (_e, cx) => this.filtra({ mostra: "tutti", temi: [] }, cx), t.accent);
    return v_flex().id("nodi").flex_1().min_h(0)
      .child(h_flex().id("nodi-sintesi").flex_none().flex_wrap().px(SPAZIO.xxl).pb(SPAZIO.s).gap(SPAZIO.s + 1).text_size(TESTO.corpo)
        .child(div().font_semibold().text_color(t.foreground).child(nascosti ? "C'è, ma i filtri lo nascondono." : niente ? "Nessun progetto si chiama così." : mossi))
        .child(nascosti ? togli("nodi-togli") : div().text_color(t.muted).child(niente ? "Prova con meno lettere." : aspetta)))
      .child(comandiUi(t, c, largo, (piu, cx) => this.filtra(piu, cx), this.aperti, (cx) => { this.aperti = !this.aperti; cx.notify(); }))
      .child(div().id("nodi-mappa").relative().flex_1().min_h(0).mx(SPAZIO.l).overflow_hidden()
        .on_size_change((m) => { const s = `${Math.floor(m.width / scala())}x${Math.floor(m.height / scala())}`; if (shared(MISURA) !== s) setShared(MISURA, s); })
        .children(vuota ? [h_flex().id("nodi-vuota").px(SPAZIO.l).py(SPAZIO.m).gap(SPAZIO.m).items_center().text_size(TESTO.corpo).text_color(t.muted).child("Nessun progetto con questi filtri.").child(togli("nodi-azzera"))]
          : this.mappa && W > 0 ? this.piano(t, filtro, at, W, H) : [div().px(SPAZIO.l).py(SPAZIO.m).text_size(TESTO.corpo).text_color(t.muted).child("Dispongo la mappa…")]))
      .child(h_flex().id("nodi-piede").flex_none().px(SPAZIO.xxl).py(SPAZIO.s).gap(SPAZIO.l).items_center()
        .child(div().id("nodi-letto").flex_1().min_w(0).truncate().text_size(TESTO.nota).text_color(t.dim).child(`${tappe ? `${tappe} · ` : ""}dati del ${dataBreve(letto)}, ${letto.slice(-5)}`))
        .child(this.legenda(t, largo, true)));
  }
}
