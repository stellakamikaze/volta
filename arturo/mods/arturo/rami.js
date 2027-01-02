// I Rami di un progetto (#8087): si aprono da una riga delle Linee o da un nodo della mappa, al loro posto. A sinistra la storia come un
// albero steso, un ramo per filone o sottoprogetto e un punto per sessione; a destra le tappe e i todo aperti. I calcoli
// stanno in rami-logica.js, lo stato (progetto aperto e sessione scelta) qui, i dati nella vista Linee che la tiene.

import { div, PathBuilder, Background, svg } from "gpui-kit";
import { h_flex, v_flex, ScrollHandle } from "gpui-base";
import { theme, shared, setShared, run } from "herdr";
import { ICONA, capsula, gesto, scala } from "./comuni.js";
import { fatto, riapri } from "./azioni.js";
import { comandoTodo, comandoVaiTodo } from "./comandi.js";
import { dataBreve, mete, trova } from "./linee-logica.js";
import { usoLinee } from "./linee.js";
import { apriMenu, apriNuovo, scrivi } from "./menu.js";
import { apriMenuCentro } from "./menusessione.js";
import { chiusiDi, disegno, lettura, risultato, todoDi } from "./rami-logica.js";
import { codifica } from "./sessioni.js";
import { ICONA_MISURA, PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";

const MISURA = "arturo.rami.misura";
const LETTURA = 118, NODO = 18, PUNTO = 8, NOTA = 20;
const ARCHIVO = "Arturo Archivo";

const titoletto = (t, testo, n = null) => h_flex().flex_none().gap(SPAZIO.m).items_center()
  .child(div().font_family(ARCHIVO).text_size(TESTO.corpo).text_color(t.foreground).child(testo))
  .when(n !== null, (el) => el.child(div().text_size(TESTO.etichetta).text_color(t.dim).child(String(n))));

export class Rami {
  constructor(linee) {
    this.linee = linee;
    this.k = null;         // la chiave del progetto aperto, null con le Linee davanti
    this.sess = -1;        // la sessione che si legge sotto il disegno
    this.scorri = ScrollHandle.new();
    this.sopra = null;     // il todo sotto il puntatore, che mostra i suoi comandi
    this.via = new Set();  // i todo toccati: spenti finché i dati nuovi non arrivano
    this.menu = null;      // il todo di cui si è aperto il menu: il comando lo scrive un'altra copia del mod
    this.chiusi = false;   // "Chiusi da poco" aperto
  }

  // Un todo è stato scritto: quello del menu si spegne. A dati riletti si riaccende tutto.
  scritto() { if (this.menu !== null) this.via.add(this.menu); this.menu = null; }

  riletto() { this.via.clear(); }

  // Fatto e Riapri: la riga si spegne subito, e torna com'era se la scrittura non riesce.
  scrive(g, x, uso, cx) {
    if (this.via.has(x.id)) return;
    usoLinee(uso);
    this.via.add(x.id);
    cx.notify();
    cx.spawn(async (cx) => {
      if (!(await scrivi(g.argv, g.esito, x.titolo))) this.via.delete(x.id);
      cx.notify();
    });
  }

  // Lo esegue la barra, che resta viva quando la sessione viene davanti. Un todo già in corso porta alla sua sessione.
  lavoraci(x, cx) {
    if (this.via.has(x.id)) return;
    usoLinee("lavoraci");
    if (x.stato !== "in corso") this.via.add(x.id);
    run((x.stato === "in corso" ? comandoVaiTodo : comandoTodo)(x.slug, x.id, codifica(x.titolo)));
    cx.notify();
  }

  apriMenu(x, cx) {
    if (this.via.has(x.id)) return;
    usoLinee("todo");
    this.menu = x.id;
    apriMenu(x, x.slug, mete(this.linee.centro));
    cx.stop_propagation();
  }

  progetto() { return this.k === null ? null : trova(this.linee.centro, this.k); }

  apri(k) {
    const p = trova(this.linee.centro, k);
    if (!p) return false;
    this.k = k;
    this.sess = p.sess.length - 1;
    this.scorri = ScrollHandle.new();
    return true;
  }

  chiudi() { this.k = null; }

  sessione(verso) {
    const p = this.progetto();
    if (p?.sess.length) this.sess = Math.max(0, Math.min(p.sess.length - 1, this.sess + verso));
  }

  // I sottoprogetti del contenitore, uguali da dentro e da fuori: si passa dall'uno all'altro senza tornare alle Linee.
  dentro(t, p) {
    const padre = p.padre ? trova(this.linee.centro, p.padre) : p;
    if (!padre?.sotto.length) return null;
    const voce = (q, testo, n) => h_flex().id(`rm-s-${q.slug}`).h(PULSANTE.fitto).px(SPAZIO.m).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .border_1().border_color(q.k === p.k ? t.accent : t.border).text_size(TESTO.etichetta).text_color(q.k === p.k ? t.foreground : t.muted)
      .when(q.k === p.k, (el) => el.bg(t.selected)).when(q.k !== p.k, (el) => el.hover((st) => st.bg(t.hover)))
      .on_click((_e, cx) => this.linee.entra(q.k, cx))
      .child(testo).when(n > 0, (el) => el.child(div().text_color(t.dim).child(String(n))));
    return h_flex().id("rami-dentro").flex_wrap().gap(SPAZIO.s + 2).items_center()
      .child(voce(padre, "Tutto", 0)).children(padre.sotto.map((q) => voce(q, q.nome, q.aperti)));
  }

  testata(t, p, largo) {
    const padre = p.padre ? trova(this.linee.centro, p.padre) : null;
    return v_flex().id("rami-testata").flex_none().px(SPAZIO.xxl).pt(SPAZIO.xxl).pb(SPAZIO.l).gap(SPAZIO.m)
      .child(h_flex().gap(SPAZIO.l).items_center()
        .child(h_flex().id("rami-torna").flex_none().h(PULSANTE.piccolo).pl(SPAZIO.m).pr(SPAZIO.l).gap(SPAZIO.s).items_center().rounded(RAGGIO.controllo).border_1().border_color(t.border)
          .cursor_pointer().hover((st) => st.bg(t.hover)).on_click((_e, cx) => this.linee.esci(cx))
          .child(svg(ICONA("chevron-left")).size(ICONA_MISURA.piccola).text_color(t.muted))
          .child(div().text_size(TESTO.etichetta).text_color(t.foreground).child(this.linee.nomeVista())))
        .child(div().min_w(0).truncate().font_family(ARCHIVO).text_size(TESTO.titolo).text_color(t.foreground).child(p.nome))
        .when(Boolean(padre), (el) => el.child(div().flex_none().text_size(TESTO.etichetta).text_color(t.muted).child(`dentro ${padre?.nome}`)))
        .child(gesto(t, "rami-menu", "Altro", () => { usoLinee("menu"); apriMenuCentro(p); }).flex_none().border_1().border_color(t.border))
        .child(div().flex_1())
        .when(largo >= 1100, (el) => el.child(div().flex_none().text_size(TESTO.etichetta).text_color(t.dim).child("Su e giù cambia progetto · destra e sinistra cambia sessione · Esc torna"))))
      .child(div().id("rami-frase").truncate().text_size(TESTO.corpo).text_color(t.muted).child(p.frase))
      .children([this.dentro(t, p)].filter(Boolean));
  }

  albero(t, p, d) {
    const strato = (path, colore) => window.paint_path(path, colore).absolute().left(0).top(0).w(d.W).h(d.H);
    const tinta = (quanto) => Background.solid(t.accent).opacity(quanto);
    const ramo = (b, r) => b.move_to(r.da, d.cy).cubic_bezier_to(r.a, r.y, r.da + 14, d.cy, r.a - 16, r.y).line_to(r.b, r.y)
      .cubic_bezier_to(r.fine, d.cy, r.b + 14, r.y, r.fine - 12, d.cy);
    const rette = (b, l) => l.reduce((x, r) => x.move_to(r.x, d.suolo - r.h).line_to(r.x + r.w, d.suolo - r.h).line_to(r.x + r.w, d.suolo).line_to(r.x, d.suolo).close(), b).build();
    const vivi = d.rami.filter((r) => r.viva), spenti = d.rami.filter((r) => !r.viva);
    const strati = [strato(rette(PathBuilder.fill(), d.barre), tinta(0.4)),
      strato(PathBuilder.stroke(3).move_to(d.x0, d.cy).line_to(d.xo, d.cy).build(), tinta(0.65))];
    for (const [l, quanto] of [[spenti, 0.4], [vivi, 1]]) if (l.length) strati.push(strato(l.reduce(ramo, PathBuilder.stroke(2)).build(), tinta(quanto)));
    // un punto: il fondo intorno lo stacca dalla linea, l'anello chiaro dice quale sessione si legge
    const punto = (q, y, quanto) => {
      const scelto = q.sess.includes(this.sess), lato = PUNTO + Math.min(4, Math.floor(Math.log2(q.n)) * 2) + (scelto ? 4 : 0), fuori = lato + 4;
      return div().id(`rm-p-${q.i}`).absolute().left(q.x - fuori / 2).top(y - fuori / 2).size(fuori).rounded_full().cursor_pointer().bg(t.background)
        .flex().items_center().justify_center().when(scelto, (el) => el.border_2().border_color(t.foreground))
        .on_click((_e, cx) => { this.sess = q.i; cx.notify(); })
        .child(div().size(scelto ? lato - 2 : lato).rounded_full().bg(t.accent).opacity(quanto));
    };
    const scritta = (x, y, testo, colore) => div().absolute().left(x).top(y).text_size(TESTO.etichetta).text_color(colore).child(testo);
    const nome = (r) => h_flex().id(`rm-r-${r.sess[0]}`).absolute().left(r.nomeX).top(r.y - 27).h(SPAZIO.xl + SPAZIO.xs).px(SPAZIO.s).gap(SPAZIO.s).items_center().rounded(RAGGIO.controllo).bg(t.background)
      .text_size(TESTO.corpo).text_color(r.viva ? t.foreground : t.muted)
      .when(Boolean(r.sotto), (el) => el.cursor_pointer().hover((st) => st.bg(t.hover)).on_click((_e, cx) => this.linee.entra(r.sotto, cx)))
      .child(r.testo).child(div().text_size(TESTO.etichetta).text_color(t.dim).child(String(r.sess.length)))
      .when(Boolean(r.sotto), (el) => el.child(svg(ICONA("chevron-right")).size(ICONA_MISURA.piccola).text_color(t.muted)));
    return div().absolute().left(0).top(0).w(d.W).h(d.H).children(strati)
      .children(d.tronco.map((q) => punto(q, d.cy, 0.65)))
      .children(d.rami.flatMap((r) => r.punti.map((q) => punto(q, r.y, r.viva ? 1 : 0.4))))
      .children(d.rami.map(nome))
      .child(div().absolute().left(d.xo - NODO / 2).top(d.cy - NODO / 2).size(NODO).rounded_full().bg(t.background).border_2().border_color(t[p.segno] ?? t.accent))
      .child(h_flex().absolute().left(d.xo - 24).top(d.cy + 12).w(48).justify_center().text_size(TESTO.etichetta).font_semibold().text_color(t.foreground)
        .child(div().px(SPAZIO.xs).rounded(RAGGIO.controllo).bg(t.background).child("Oggi")))
      .when(Boolean(d.generale), (el) => el.child(scritta(d.x0 + 2, d.sotto - 2, d.generale, t.dim)))
      .children(d.mesi.map((m) => scritta(m.x, d.suolo + 6, m.testo, t.muted)))
      .child(h_flex().absolute().left(d.xo - 200).top(d.suolo + 6).w(200).justify_end().text_size(TESTO.etichetta).text_color(t.muted).child(d.chiusi));
  }

  lettura(t, p, largo) {
    const l = lettura(p, this.sess, this.linee.centro.oggi, largo);
    return v_flex().id("rami-lettura").flex_none().h(LETTURA).pt(SPAZIO.m).gap(SPAZIO.s).border_t_1().border_color(t.border).overflow_hidden()
      .when(!l, (el) => el.child(div().text_size(TESTO.corpo).text_color(t.muted).child("Nessuna sessione da leggere.")))
      .when(Boolean(l), (el) => el
        .child(h_flex().gap(SPAZIO.m).items_center()
          .child(div().min_w(0).truncate().text_size(TESTO.corpo).font_semibold().text_color(t.foreground).child(l.titolo))
          .child(div().flex_none().text_size(TESTO.etichetta).text_color(t.muted).child(l.quando)))
        .child(div().id("rami-testo").whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground).child(l.testo))
        .when(Boolean(l.poi), (x) => x.child(div().truncate().text_size(TESTO.etichetta).text_color(t.muted).child(`Poi: ${l.poi}`))));
  }

  avanti(t, p, largo) {
    const oggi = this.linee.centro.oggi, todo = todoDi(p, oggi), fine = risultato(p);
    const carta = (titolo, nota, bordo) => v_flex().flex_none().px(SPAZIO.l).py(SPAZIO.m).gap(SPAZIO.xs).rounded(RAGGIO.riga).border_1().border_color(bordo)
      .child(div().whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground).child(titolo))
      .when(Boolean(nota), (el) => el.child(div().text_size(TESTO.etichetta).text_color(t.muted).child(nota)));
    const tappe = p.tappe.map((x) => carta(x.testo, `${x.fatta ? "fatta" : dataBreve(x.giorno)}${x.ipotesi ? ", ipotesi" : ""}`, x.fatta ? t.done : t.border));
    // I comandi stanno in una capsula accanto alla nota, che si accorcia e non ci finisce sotto. La sua riga è alta uguale
    // con e senza capsula: l'elenco non si muove sotto il puntatore.
    const riga = (x, comandi, clic = null) => {
      const via = this.via.has(x.id), sopra = this.sopra === x.id && !via;
      return v_flex().id(`rm-t-${x.id}`).relative().flex_none().px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.xs).rounded(RAGGIO.riga)
        .on_hover((h, cx) => { this.sopra = h ? x.id : this.sopra === x.id ? null : this.sopra; cx.notify(); })
        .when(sopra, (el) => el.bg(t.hover))
        .when(Boolean(clic) && !via, (el) => el.cursor_pointer().on_click((_e, cx) => clic(x, cx)).on_mouse_down("right", (_e, cx) => clic(x, cx)))
        .child(div().whitespace_normal().text_size(TESTO.corpo).text_color(via ? t.dim : t.foreground).child(x.titolo))
        .child(h_flex().h(NOTA).gap(SPAZIO.m).items_center()
          .child(div().id(`rm-n-${x.id}`).flex_1().min_w(0).truncate().text_size(TESTO.etichetta).text_color(via ? t.dim : x.scaduto ? t.blocked : t.muted).child(x.nota))
          .when(sopra, (el) => el.child(capsula(t, `rm-c-${x.id}`).relative().flex_none().mr(-SPAZIO.s).children(comandi(x)))));
    };
    const aperto = (x) => [gesto(t, `rm-fatto-${x.id}`, "Fatto", (_e, cx) => this.scrive(fatto(x), x, "fatto", cx)),
      ...(x.slug ? [gesto(t, `rm-lavora-${x.id}`, x.stato === "in corso" ? "Vai" : "Lavoraci", (_e, cx) => this.lavoraci(x, cx), t.accent)] : []),
      gesto(t, `rm-altro-${x.id}`, "Altro", (_e, cx) => this.apriMenu(x, cx))];
    const chiuso = (x) => [gesto(t, `rm-riapri-${x.id}`, "Riapri", (_e, cx) => this.scrive(riapri(x), x, "riapri", cx), t.accent)];
    const chiusi = chiusiDi(p);
    return v_flex().id("rami-avanti").flex_none().w(largo).min_h(0).overflow_y_scroll().track_scroll(this.scorri).pl(SPAZIO.xl).pr(SPAZIO.s).pb(SPAZIO.l).gap(SPAZIO.m).border_l_1().border_color(t.border)
      .when(tappe.length > 0 || Boolean(fine), (el) => el.child(titoletto(t, "Le tappe")).children(tappe)
        .when(Boolean(fine), (x) => x.child(carta(fine.testo, fine.entro, t.done))))
      .child(titoletto(t, "Todo", todo.length)
        .child(div().flex_1())
        .child(gesto(t, "rami-aggiungi", "Aggiungi", () => { usoLinee("aggiungi"); apriNuovo(p.padre ? p.slug : p.k, p.nome); })))
      .when(!todo.length, (el) => el.child(div().text_size(TESTO.corpo).text_color(t.muted).child("Nessun todo aperto.")))
      .child(v_flex().flex_none().mx(-SPAZIO.s).children(todo.map((x) => riga(x, aperto, (q, cx) => this.apriMenu(q, cx)))))
      .when(chiusi.length > 0, (el) => el.child(h_flex().id("rami-chiusi").flex_none().gap(SPAZIO.s + 2).items_center().cursor_pointer()
        .on_click((_e, cx) => { this.chiusi = !this.chiusi; cx.notify(); })
        .child(svg(ICONA(this.chiusi ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).text_color(t.muted))
        .child(titoletto(t, "Chiusi da poco", chiusi.length))))
      .when(this.chiusi && chiusi.length > 0, (el) => el.child(v_flex().flex_none().mx(-SPAZIO.s).children(chiusi.map((x) => riga(x, chiuso)))));
  }

  corpo(largo) {
    const t = theme(), p = this.progetto();
    const [W, H] = String(shared(MISURA) ?? "0x0").split("x").map(Number);
    const d = disegno(p, this.linee.centro, W, H);
    return v_flex().id("rami").flex_1().min_h(0)
      .child(this.testata(t, p, largo))
      .child(div().flex().flex_row().flex_1().min_h(0).px(SPAZIO.xxl).pb(SPAZIO.l).gap(SPAZIO.xl)
        .child(v_flex().flex_1().min_w(0).min_h(0)
          .child(div().id("rami-disegno").relative().flex_1().min_h(0)
            .on_size_change((m) => { const s = `${Math.floor(m.width / scala())}x${Math.floor(m.height / scala())}`; if (shared(MISURA) !== s) setShared(MISURA, s); })
            .children(d ? [this.albero(t, p, d)] : []))
          .child(this.lettura(t, p, W)))
        .child(this.avanti(t, p, largo < 900 ? 240 : Math.min(380, Math.round(largo * 0.3)))));
  }
}
