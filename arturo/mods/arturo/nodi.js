// La vista Nodi della schermata Progetti (#8097, in ordine dal #8103): i gruppi in colonne, e in ognuno i progetti dall'alto in basso
// lungo un tronco, coi sottoprogetti rientrati sotto il loro. Il colore di un cerchio dice da quanti giorni non fa un passo, la grandezza
// quanto lavoro c'è stato, il bordo arancio che tocca alla persona. Un clic mostra il dettaglio, un altro apre i Rami. I calcoli stanno in
// nodi-logica.js, i dati nella vista Linee che la tiene.

import { div, PathBuilder, Background } from "gpui-kit";
import { h_flex, v_flex, ScrollHandle } from "gpui-base";
import { theme, shared, setShared, notify } from "herdr";
import { gesto, scala } from "./comuni.js";
import { dataBreve } from "./linee-logica.js";
import { CORPO, CORPO_GRUPPO, DETTAGLIO, DETTAGLIO_STRETTO, GRADI, LARGO_TRE, ORDINI, RIENTRO, RIGA, TRONCO, accanto, comandi, conferme, dettaglio, larghezza, nodiDi, posa, righeDi, sintesi, trovati, vista } from "./nodi-logica.js";
import { apriMenuCentro } from "./menusessione.js";
import { FILTRI, comandiUi, filtri, pastiglia } from "./nodifiltri.js";
import { tappaCentro, temaCentro } from "./operazioni.js";
import { usoLinee } from "./linee.js";
import { PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";

const MISURA = "arturo.nodi.misura";
// Quanto è pieno il colore di ogni grado di calore, dal freddo al caldo.
const CALORE = [0.08, 0.2, 0.38, 0.6, 0.9];
// Quanto resta di un nodo spento: la tinta dei tracciati, e i testi.
const SPENTO = 0.28, TESTO_SPENTO = 0.35;
const LEGENDA_SOPRA = 1100, LEGENDA_INTERA = 760;
const ARCHIVO = "Arturo Archivo";
const SENZA_BORDO = "#00000000";   // il bordo di una riga a riposo lascia vedere il tronco: il kit non conosce "transparent"
// La riga dei temi nel dettaglio: il titolo accanto alle pastiglie, e quanto è alta ogni riga.
const TEMA_TITOLO = 46, TEMA_RIGA = PULSANTE.fitto + SPAZIO.s;

// Quattro curve e non arc_to, che schiaccia i cerchi piccoli (2/1/2027, finestra di prova). 0,5523: il braccio di un quarto di cerchio.
const cerchio = (b, x, y, r) => { const c = r * 0.5523; return b.move_to(x - r, y).cubic_bezier_to(x, y - r, x - r, y - c, x - c, y - r).cubic_bezier_to(x + r, y, x + c, y - r, x + r, y - c)
  .cubic_bezier_to(x, y + r, x + r, y + c, x + c, y + r).cubic_bezier_to(x - r, y, x - c, y + r, x - r, y + c).close(); };
const filo = (b, [x, y, a, c]) => b.move_to(x, y).line_to(a, c);

export class Nodi {
  constructor(linee) {
    this.linee = linee;
    this.posata = {};         // l'ultima posa, con la vista e la larghezza per cui vale
    this.scelto = null;       // la chiave del nodo col dettaglio aperto
    this.filtroVisto = "";    // la ricerca di quando è stato scelto: se cambia, il dettaglio si chiude
    this.mosso = false;       // il cursore si vede, dopo una freccia
    this.tappe = new Map();   // le tappe appena dette, per chiave: { n, scritta }. Valgono finché i dati riletti non le portano
    this.temi = new Map();    // i temi appena detti, come le tappe
    this.letti = {};          // i nodi dell'ultimo centro letto
    this.vista = {};          // quelli che passano i filtri, in ordine, coi gruppi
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

  misura() { return String(shared(MISURA) ?? "0x0").split("x").map(Number); }

  // La posa vale finché non cambiano i nodi in vista o la larghezza. Costa meno di un disegno, quindi si fa dentro.
  mappa() {
    const v = this.filtrati(), [W] = this.misura();
    if (this.posata.v !== v || this.posata.W !== W) this.posata = { v, W, ...posa(v.nodi, v.gruppi, W) };
    return this.posata;
  }

  riletto() { for (const m of [this.tappe, this.temi]) for (const [k, x] of m) if (x.scritta) m.delete(k); }

  // I progetti della vista per la ricerca: le frecce girano fra questi, e il cursore di casa.js è un posto qui dentro.
  elenco(filtro) { return this.linee.centro ? (trovati(this.nodi(), filtro) ?? this.nodi()).map((z) => z.p) : []; }

  // Il nodo col dettaglio aperto, o null: una ricerca nuova o un progetto sparito lo chiudono.
  vicino() { return this.scelto !== null && this.filtroVisto === this.linee.casa.filtro && this.nodi().some((z) => z.k === this.scelto) ? this.scelto : null; }

  intera() { this.scelto = null; this.mosso = false; }

  // Un filtro toccato: la mappa riparte dall'inizio, e la tastiera torna al campo.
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
    this.inVista(k);
  }

  // Il clic su un nodo: il primo apre il dettaglio, il secondo apre i Rami. La tastiera torna al campo, se no Invio non arriverebbe.
  clic(k, cx) {
    if (k === this.vicino()) return this.linee.entra(k, cx);
    usoLinee("avvicina");
    this.avvicina(k);
    this.linee.casa.input.focus();
    cx.notify();
  }

  // Invio: col dettaglio aperto apre i Rami, col cursore in vista apre il dettaglio, altrimenti mostra il cursore.
  invio(cx) {
    const k = this.vicino(), { filtro, at } = this.linee.casa;
    if (k) return this.linee.entra(k, cx);
    const p = this.elenco(filtro)[at];
    if (!p) return;
    if (filtro || this.mosso) { usoLinee("avvicina"); this.avvicina(p.k); } else this.mostra(filtro, at);
    cx.notify();
  }

  // Le frecce vanno alla riga accanto da quella parte; con una ricerca scritta destra e sinistra restano al campo.
  tasto(key) {
    const casa = this.linee.casa, k = this.vicino();
    if (key === "escape") { if (k === null) return false; this.intera(); return true; }
    if (!["left", "right", "up", "down"].includes(key) || (casa.filtro && (key === "left" || key === "right"))) return false;
    const l = this.elenco(casa.filtro).map((p) => p.k);
    if (k === null && !this.mosso && !casa.filtro) { this.mostra("", casa.at); return true; }
    const poi = accanto(this.mappa(), l, k ?? l[casa.at], key);
    if (!poi) return true;
    if (k !== null) this.avvicina(poi);
    else { casa.at = l.indexOf(poi); this.mostra(casa.filtro, casa.at); }
    return true;
  }

  // Il cursore in vista.
  mostra(filtro, at) {
    this.mosso = true;
    this.inVista(this.elenco(filtro)[at]?.k);
  }

  // Una mappa alta scorre, e i nodi sono i figli diretti di chi scorre, dopo i tracciati.
  inVista(k) {
    const i = this.nodi().findIndex((z) => z.k === k);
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

  // Nella testata quando c'è posto, altrimenti nel piede.
  legenda(t, largo, piede = false) {
    if (piede !== (largo < LEGENDA_SOPRA)) return div();
    return h_flex().id("nodi-legenda").flex_none().gap(SPAZIO.xl).items_center().text_size(TESTO.etichetta).text_color(t.muted)
      .when(largo >= LEGENDA_INTERA, (el) => el.child("Più grande, più lavoro"))
      .child(h_flex().id("nodi-l-tuo").flex_none().gap(SPAZIO.s + 2).items_center().child(div().size(12).rounded_full().border_2().border_color(t.blocked)).child("tocca a te"));
  }

  // I tracciati, dal basso: i tronchi, i rami verso i sottoprogetti, i cerchi coi loro colori, i bordi. Uno per stile, così novanta nodi
  // sono una ventina di strati. `vivi`: i trovati di una ricerca, o null.
  strati(t, nodi, m, vivi, W, H) {
    const strato = (path, colore) => window.paint_path(path, colore).absolute().left(0).top(0).w(W).h(H);
    const tinta = (colore, quanto, acceso = true) => Background.solid(colore).opacity(acceso ? quanto : quanto * SPENTO);
    const divisi = (l) => [l.filter((z) => !vivi || vivi.has(z.k)), l.filter((z) => vivi && !vivi.has(z.k))].map((x, i) => [x, i === 0]).filter(([x]) => x.length);
    const px = (k) => { const q = m.posti.get(k); return [q.x + TRONCO + q.liv * RIENTRO, q.y + RIGA / 2]; };
    const out = [], tondi = (l, b, piu = 0) => l.reduce((x, z) => cerchio(x, ...px(z.k), z.r + piu), b).build();
    out.push(strato(m.gruppi.reduce((b, g) => filo(b, [g.x + TRONCO, g.da, g.x + TRONCO, g.a]), PathBuilder.stroke(1.5)).build(), tinta(t.accent, 0.3)));
    // un gomito: dal cerchio del progetto giù, poi di lato fino al sottoprogetto
    const rami = nodi.filter((z) => z.padre);
    if (rami.length) out.push(strato(rami.reduce((b, z) => { const [x, y] = px(z.k), [a, c] = px(z.padre); return b.move_to(a, c).line_to(a, y).line_to(x, y); }, PathBuilder.stroke(1.5)).build(), tinta(t.accent, 0.6)));
    if (nodi.length) out.push(strato(tondi(nodi, PathBuilder.fill()), t.background));   // il tronco non si vede sotto un cerchio chiaro
    for (let g = 0; g < GRADI.length; g++) for (const [x, si] of divisi(nodi.filter((z) => z.grado === g))) out.push(strato(tondi(x, PathBuilder.fill()), tinta(t.accent, CALORE[g], si)));
    for (const [x, si] of divisi(nodi.filter((z) => !z.tuo))) out.push(strato(tondi(x, PathBuilder.stroke(1.2)), tinta(t.accent, 0.6, si)));
    for (const [x, si] of divisi(nodi.filter((z) => z.tuo))) out.push(strato(tondi(x, PathBuilder.stroke(2.5), 0.5), tinta(t.blocked, 1, si)));
    return out;
  }

  // Una riga della mappa: il cerchio è nei tracciati, qui il nome e a destra i giorni o la tappa. Il nome si accorcia da solo, e intero sta nel suggerimento.
  nodo(t, z, q, { dice, spento, cursore, scelto }) {
    const sinistra = q.liv * RIENTRO, testo = TRONCO + 14, posto = q.w - sinistra - testo - larghezza(dice, TESTO.etichetta) - 2 * SPAZIO.m;
    return h_flex().id(`no-${z.k}`).absolute().left(q.x + sinistra).top(q.y).w(q.w - sinistra).h(RIGA).pl(testo - SPAZIO.s).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .border_1().border_color(cursore || scelto ? t.ring : SENZA_BORDO).when(!(cursore || scelto), (el) => el.hover((st) => st.border_color(t.muted))).when(spento, (el) => el.opacity(TESTO_SPENTO))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { cx.stop_propagation(); this.clic(z.k, cx); })
      .on_mouse_down("right", (_e, cx) => { usoLinee("menu"); apriMenuCentro(z.p); cx.stop_propagation(); })
      .when(larghezza(z.nome) > posto, (el) => el.tooltip(z.nome))
      .child(h_flex().flex_1().min_w(0).h_full().px(SPAZIO.s).gap(SPAZIO.m).items_center().rounded(SPAZIO.s).when(scelto, (el) => el.bg(t.selected)).whitespace_nowrap()
        .child(div().flex_1().min_w(0).truncate().text_size(CORPO).text_color(t.foreground).when(!z.padre, (el) => el.font_semibold()).child(z.nome))
        .child(div().flex_none().text_size(TESTO.etichetta).text_color(z.tuo ? t.blocked : t.muted).child(dice)));
  }

  // Il dettaglio sta sotto la mappa, che resta com'è e scorre nello spazio che avanza.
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
        .child(bottone("nodi-intera", "Chiudi", (_e, cx) => { this.intera(); this.linee.casa.input.focus(); cx.notify(); })))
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

  // La mappa in una finestra W × H: se è più alta scorre, e con un nodo scelto sotto ha il dettaglio.
  piano(t, filtro, at, W, H) {
    const centro = this.centro(), nodi = this.nodi(), m = this.mappa(), k = this.vicino(), l = trovati(nodi, filtro), vivi = l && new Set(l.map((z) => z.k));
    const alto = k ? this.altoCarta(W, H) : 0, alta = Math.max(H - alto, m.H), { dice } = ORDINI[comandi(centro, [], filtri()).ordine];
    const cursore = k ? null : this.mosso || filtro ? this.elenco(filtro)[at]?.k : null;
    const titolo = (g) => div().absolute().left(g.x).top(g.y).w(g.w).truncate().font_family(ARCHIVO).text_size(CORPO_GRUPPO).text_color(t.foreground).child(g.nome);
    return [div().id("nodi-piano").absolute().left(0).top(0).w(W).h(H - alto).overflow_y_scroll().track_scroll(this.scorri)
      .on_click((_e, cx) => { if (this.scelto === null) return; this.intera(); cx.notify(); })
      .child(div().relative().flex_none().w(W).h(alta).children(this.strati(t, nodi, m, vivi, W, alta)).children(m.gruppi.map(titolo)))
      .children(nodi.map((z) => this.nodo(t, z, m.posti.get(z.k), { dice: dice(z, centro), spento: Boolean(vivi) && !vivi.has(z.k), cursore: z.k === cursore, scelto: z.k === k }))),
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
      .child(div().id("nodi-mappa").relative().flex_1().min_h(0).mx(SPAZIO.xxl).overflow_hidden()
        .on_size_change((m) => { const s = `${Math.floor(m.width / scala())}x${Math.floor(m.height / scala())}`; if (shared(MISURA) !== s) setShared(MISURA, s); })
        .children(vuota ? [h_flex().id("nodi-vuota").px(SPAZIO.l).py(SPAZIO.m).gap(SPAZIO.m).items_center().text_size(TESTO.corpo).text_color(t.muted).child("Nessun progetto con questi filtri.").child(togli("nodi-azzera"))]
          : W > 0 && H > 0 ? this.piano(t, filtro, at, W, H) : []))
      .child(h_flex().id("nodi-piede").flex_none().px(SPAZIO.xxl).py(SPAZIO.s).gap(SPAZIO.l).items_center()
        .child(div().id("nodi-regola").flex_none().text_size(TESTO.etichetta).text_color(t.muted).child(ORDINI[c.ordine].regola))
        .child(div().id("nodi-letto").flex_1().min_w(0).truncate().text_size(TESTO.nota).text_color(t.dim).child(`${tappe ? `${tappe} · ` : ""}dati del ${dataBreve(letto)}, ${letto.slice(-5)}`))
        .child(this.legenda(t, largo, true)));
  }
}
