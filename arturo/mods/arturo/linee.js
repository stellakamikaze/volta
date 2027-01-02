// La vista Linee della schermata Progetti (#8087): una riga per progetto, col lavoro delle ultime 14 settimane come una
// linea più o meno spessa e a destra di oggi le tappe o le scadenze. I calcoli stanno in linee-logica.js. I dati li scrive
// pm/progetti/centro/dati.py nella cartella di Claude: dove non c'è, la vista e il suo interruttore non si mostrano.
// Le linee sono tracciati nativi (window.paint_path): 51 righe costano una dozzina di ms, e seguono il tema da sole.

import { div, PathBuilder, Background, svg } from "gpui-kit";
import { h_flex, v_flex, ScrollHandle } from "gpui-base";
import { theme, shared, setShared, readTextFile, exec } from "herdr";
import { casaClaude, config, esiste } from "./config.js";
import { annota, registra } from "./registro.js";
import { contaUso } from "./uso.js";
import { ICONA, nonLetto, punto } from "./comuni.js";
import { tettoDi } from "./tetti.js";
import { dataBreve, leggiCentro, mesi, misure, righe, segni, spessori } from "./linee-logica.js";
import { apriMenuCentro } from "./menusessione.js";
import { Nodi } from "./nodi.js";
import { Rami } from "./rami.js";
import { ICONA_MISURA, PALLINO, PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";

// Le viste dei progetti. Le due del centro leggono gli stessi dati: la mappa Nodi (nodi.js, #8097) e queste Linee.
const CENTRO = { nodi: "Nodi", linee: "Linee" }, VISTE = { tessere: "Tessere", ...CENTRO };
const ALTA = 30, ALTA_FERMO = 22, ASSE = 28, LEGENDA_SOPRA = 680;
// Dati più vecchi di così si rifanno quando la vista si apre.
export const VECCHI_MS = 10 * 60000;
export const usoLinee = (gesto) => { registra("linee", { gesto }); contaUso("progetti"); };

const tratto = (path, colore, w, h) => window.paint_path(path, colore).absolute().left(0).top(0).w(w).h(h);

export class Linee {
  constructor(casa) {
    this.casa = casa;
    this.ci = false;       // lo script dei dati c'è su questo computer
    this.centro = null;
    this.errore = false;
    this.rifatti = 0;      // quando è partito l'ultimo rifacimento dei dati
    this.corre = 0;        // quando è partito quello in corso, 0 se non ce n'è
    this.ancora = false;   // un comando arrivato mentre correva: alla fine si rifà
    this.visto = this.segno();
    this.scorri = ScrollHandle.new();
    this.aperti = new Set();   // i progetti coi sottoprogetti in vista
    this.letture = 0;          // quante volte i dati sono stati letti: la mappa Nodi si rifà quando cambia
    this.rami = new Rami(this);
    this.nodi = new Nodi(this);
  }

  // Una delle due viste del centro è davanti.
  attiva() { return this.ci && shared("arturo.casa.vista") in CENTRO; }

  // Quale vista: chi aveva lasciato le Linee prima della mappa la trova al loro posto, finché non sceglie lui.
  vista() {
    if (!this.attiva()) return "tessere";
    return shared("arturo.casa.nodi") ? shared("arturo.casa.vista") : "nodi";
  }

  nomeVista() { return VISTE[this.vista()]; }

  // Cosa cambia i dati da fuori: un todo scritto, un progetto rinominato, unito o eliminato. Lo guarda casa.js a ogni
  // disegno; se la schermata è nascosta vale quando torna in vista.
  segno() {
    const nomi = (shared("arturo.casa.progetti") ?? []).map((p) => `${p.chiave}=${p.titolo}`).sort().join();
    return [shared("arturo.scritto"), shared("arturo.rinomina.fatto")?.quando, shared("arturo.centro.nome"), nomi].join("|");
  }

  // Dopo un comando i dati si rifanno subito: durano tre secondi, e intanto la riga toccata è spenta (rami.js).
  segui(cx) {
    this.nodi.segui(cx);
    const s = this.segno();
    if (s === this.visto) return;
    const scritto = s.split("|")[0] !== this.visto.split("|")[0];
    this.visto = s;
    if (!this.attiva()) { this.vecchi = true; return; }
    if (scritto) this.rami.scritto();
    cx.spawn((cx) => this.rifai(cx, true));
  }

  // Dove stanno i dati, una volta; poi il file, e i dati nuovi se quelli letti sono vecchi.
  apri(cx) {
    cx.spawn(async (cx) => {
      this.dir = `${await casaClaude()}/pm/progetti/centro`;
      const ci = await esiste(`${this.dir}/dati.py`);
      if (ci !== this.ci) { this.ci = ci; cx.notify(); }
      if (!this.attiva()) return;
      await this.leggi(cx);
      const eta = this.centro ? Date.now() - new Date(this.centro.letto.replace(" ", "T")).getTime() : Infinity;
      if (this.vecchi || eta > VECCHI_MS) await this.rifai(cx, this.vecchi);
    });
  }

  async leggi(cx) {
    try {
      const d = leggiCentro(await readTextFile(`${await casaClaude()}/cache/centro-dati.json`));
      if (d) {
        // un progetto può cambiare ritmo, e quindi posto: il cursore resta sul suo
        const k = this.centro && this.elenco(this.casa.filtro)[this.casa.at]?.k;
        this.centro = d;
        this.letture += 1;
        this.errore = false;
        const at = k ? this.elenco(this.casa.filtro).findIndex((p) => p.k === k) : -1;
        if (at >= 0) this.casa.at = at;
      }
    } catch (e) { this.errore = !this.centro; annota("linee", e); }
    cx.notify();
  }

  // `adesso`: dopo un comando, senza la copia di pochi minuti fa. Uno alla volta; un'interruzione non lo ferma per sempre.
  async rifai(cx, adesso = false) {
    const max = tettoDi("centro");
    if (Date.now() - this.corre < max) { this.ancora ||= adesso; return; }
    if (Date.now() - this.rifatti < max && !adesso) return;
    try {
      do {
        this.ancora = false;
        this.corre = this.rifatti = Date.now();
        cx.notify();
        const r = await exec((await config()).python, [`${this.dir}/dati.py`, ...(adesso ? ["--adesso"] : [])], { timeout: max });
        if (r.code !== 0) throw new Error(r.stderr || `codice ${r.code}`);
        adesso = true;
      } while (this.ancora);
      this.vecchi = false;
      await this.leggi(cx);
      this.rami.riletto();
      this.nodi.riletto();
    } catch (e) { this.errore = !this.centro; annota("linee", e); }
    this.corre = 0;
    cx.notify();
  }

  interruttore(t) {
    if (!this.ci) return null;
    const adesso = this.vista();
    return h_flex().id("casa-viste").h(PULSANTE.piccolo).p(SPAZIO.xs).gap(SPAZIO.xs).rounded(RAGGIO.riga).border_1().border_color(t.border)
      .children(Object.keys(VISTE).map((k) => h_flex().id(`casa-vista-${k}`).h_full().px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta)
        .text_color(k === adesso ? t.foreground : t.muted).when(k === adesso, (el) => el.bg(t.selected)).when(k !== adesso, (el) => el.hover((st) => st.bg(t.hover)))
        .on_click((_e, cx) => this.cambia(k, cx))
        .child(VISTE[k])));
  }

  cambia(k, cx) {
    if (k === this.vista()) return;
    setShared("arturo.casa.vista", k);
    setShared("arturo.casa.nodi", true);
    this.rami.chiudi();
    this.nodi.intera();
    this.casa.at = 0;
    this.casa.scelti = new Set();
    usoLinee(k);
    if (k in CENTRO) this.apri(cx);
    this.casa.input.focus();
    cx.notify();
  }

  // I progetti della vista, nell'ordine disegnato: le frecce girano fra questi.
  elenco(filtro) { return this.nodi.attiva() ? this.nodi.elenco(filtro) : righe(this.centro, filtro, this.aperti).filter((r) => r.p).map((r) => r.p); }

  // I Rami di un progetto al posto dell'elenco. Il campo di ricerca sparisce, e la tastiera passa alla schermata.
  dentro() { return this.attiva() && Boolean(this.rami.progetto()); }

  entra(k, cx) {
    if (!this.rami.apri(k)) return;
    usoLinee("rami");
    if (this.nodi.attiva()) this.nodi.avvicina(k);   // Esc dai Rami torna alla sua famiglia
    const padre = this.rami.progetto().padre;
    if (padre) this.aperti.add(padre);
    const at = this.elenco(this.casa.filtro).findIndex((p) => p.k === k);
    if (at >= 0) this.casa.at = at;
    this.casa.handle.focus();
    cx.notify();
  }

  // Alla vista di prima, sul progetto lasciato. Il campo prende il fuoco quando è di nuovo disegnato.
  esci(cx) {
    this.rami.chiudi();
    if (!this.nodi.attiva()) this.mostra(this.casa.filtro, this.casa.at);
    cx.timer.after(0, () => this.casa.input.focus());
    cx.notify();
  }

  invio(cx) {
    if (!this.dentro() && this.nodi.attiva()) return this.nodi.invio(cx);
    const p = this.dentro() ? null : this.elenco(this.casa.filtro)[this.casa.at];
    if (p) this.entra(p.k, cx);
  }

  piega(k, cx) {
    if (!this.aperti.delete(k)) this.aperti.add(k);
    cx.notify();
  }

  // I tasti che la vista tiene per sé; false = li segue casa.js. Nei Rami le frecce cambiano progetto e sessione; nelle
  // Linee destra e sinistra, a campo vuoto, aprono e chiudono i sottoprogetti.
  tasto(key, cx) {
    if (!this.attiva()) return false;
    const l = this.elenco(this.casa.filtro), p = l[this.casa.at];
    if (this.dentro()) {
      if (key === "escape") this.esci(cx);
      else if (key === "left" || key === "right") this.rami.sessione(key === "left" ? -1 : 1);
      else if (key === "up" || key === "down") { const q = l[this.casa.at + (key === "up" ? -1 : 1)]; if (q) this.entra(q.k, cx); }
      else return false;
    } else if (this.nodi.attiva()) { if (!this.nodi.tasto(key)) return false; }
    else if (key === "right" && !this.casa.filtro && p?.sotto.length) this.aperti.add(p.k);
    else if (key === "left" && !this.casa.filtro && p && (p.padre || this.aperti.has(p.k))) {
      const k = p.padre ?? p.k;
      this.aperti.delete(k);
      this.casa.at = this.elenco("").findIndex((x) => x.k === k);
    } else return false;
    cx.notify();
    return true;
  }

  // La riga sotto il cursore in vista: l'indice conta anche i titoli delle sezioni.
  mostra(filtro, at) {
    if (this.nodi.attiva()) return this.nodi.mostra(filtro, at);
    let n = -1;
    const i = righe(this.centro, filtro, this.aperti).findIndex((r) => r.p && ++n === at);
    if (i >= 0) this.scorri.scroll_to_item(i);
  }

  // Sotto LEGENDA_SOPRA la legenda sta nel piede: accanto a Nuovo progetto usciva dal margine (1/1/2027, portatile col pannello).
  legenda(t, largo, piede = false) {
    if (this.nodi.attiva()) return this.nodi.legenda(t, largo, piede);
    if (piede !== (largo < LEGENDA_SOPRA)) return div();
    const voce = (id, path, colore, testo) => h_flex().id(id).gap(SPAZIO.s + 2).items_center()
      .child(div().relative().size(12).flex_none().child(tratto(path, colore, 12, 12))).child(testo);
    return h_flex().id("linee-legenda").gap(SPAZIO.xl).items_center().text_size(TESTO.etichetta).text_color(t.muted)
      .when(largo >= 1000, (el) => el.child("Più la linea è spessa, più lavoro c'è stato"))
      .child(voce("linee-l-scaduto", rombo(PathBuilder.fill(), 6, 6).build(), t.blocked, "scaduto"))
      .child(voce("linee-l-scadenza", rombo(PathBuilder.stroke(1.5), 6, 6).build(), t.blocked, "scadenza"))
      .child(voce("linee-l-tappa", bandiera(PathBuilder.fill(), 2, 8).build(), t.done, "tappa"));
  }

  asse(t, m) {
    const testo = (x, s, colore) => div().absolute().left(m.nome + x + SPAZIO.s).top(SPAZIO.s + 2).text_size(TESTO.etichetta).text_color(colore).child(s);
    return div().id("linee-asse").relative().flex_none().h(ASSE).mx(SPAZIO.xxl).border_b(1).border_color(t.border)
      .children(mesi(m, this.centro).map((x) => testo(x.x, x.testo, t.muted)))
      .child(testo(m.oggi, "Oggi", t.accent))
      .when(m.frase > 0, (el) => el.child(testo(m.disegno + SPAZIO.l, "A che punto è", t.muted)));
  }

  // Il disegno di una riga: la griglia dei mesi, la linea del lavoro, il filo verso l'ultimo segno e i segni.
  disegno(t, p, m, h, tacche) {
    const c = h / 2, w = m.disegno, s = segni(p, m, this.centro), fermo = p.passo === "fermo";
    const strati = [tratto(tacche.griglia, t.border, w, h), tratto(tacche.oggi, Background.solid(t.accent).opacity(0.5), w, h),
      tratto(fiume(spessori(p.lav, m, h), c), Background.solid(t.accent).opacity(fermo ? 0.35 : p.passo === "accelera" ? 1 : 0.65), w, h)];
    if (s.fine) strati.push(tratto(PathBuilder.stroke(1).move_to(m.oggi, c).line_to(s.fine, c).dash_array([3, 4]).build(), t.muted, w, h));
    if (s.scadenze.length) {
      // il fondo copre il filo dentro il rombo vuoto
      for (const [b, colore] of [[PathBuilder.fill(), t.background], [PathBuilder.stroke(1.5), t.blocked]]) strati.push(tratto(s.scadenze.reduce((x, q) => rombo(x, q, c), b).build(), colore, w, h));
    }
    if (s.tappe.length) strati.push(tratto(s.tappe.reduce((x, q) => bandiera(x, q, c), PathBuilder.fill()).build(), t.done, w, h));
    if (s.scaduto) strati.push(tratto(rombo(PathBuilder.fill(), m.oggi, c, 5.5).build(), t.blocked, w, h));
    return div().relative().flex_none().w(w).h(h).children(strati);
  }

  riga(t, p, m, sotto, tacche) {
    const fermo = p.passo === "fermo", h = fermo ? ALTA_FERMO : ALTA;
    return h_flex().id(`li-${p.k}`).flex_none().h(h).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .when(sotto, (el) => el.bg(t.selected)).when(!sotto, (el) => el.hover((st) => st.bg(t.hover)))
      .on_click((_e, cx) => this.entra(p.k, cx))
      .on_mouse_down("right", (_e, cx) => { usoLinee("menu"); apriMenuCentro(p); cx.stop_propagation(); })
      .child(h_flex().flex_none().w(m.nome).h_full().px(SPAZIO.m).gap(SPAZIO.m).items_center()
        // un sottoprogetto non ha uno stato suo: al posto del pallino c'è il rientro
        .child(p.padre ? div().flex_none().w(PALLINO + SPAZIO.xl) : punto(t[p.segno], PALLINO))
        .child(div().flex_1().min_w(0).truncate().text_size(fermo ? TESTO.etichetta : TESTO.corpo).text_color(fermo ? t.muted : t.foreground).child(p.nome))
        .when(p.sotto.length > 0, (el) => el.child(this.freccia(t, p))))
      .child(this.disegno(t, p, m, h, tacche[h]))
      .when(m.frase > 0, (el) => el.child(div().flex_1().min_w(0).pl(SPAZIO.l).pr(SPAZIO.m).truncate().text_size(TESTO.etichetta).text_color(t.muted).child(p.frase)));
  }

  // Apre e chiude i sottoprogetti senza entrare nel progetto.
  freccia(t, p) {
    return h_flex().id(`li-f-${p.k}`).flex_none().size(PULSANTE.fitto - SPAZIO.s).items_center().justify_center().rounded(RAGGIO.controllo).cursor_pointer().hover((st) => st.bg(t.border))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => { cx.stop_propagation(); this.piega(p.k, cx); })
      .child(svg(ICONA(this.aperti.has(p.k) ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).text_color(t.muted));
  }

  corpo(filtro, at, largo) {
    const t = theme();
    if (this.dentro() && largo) return this.rami.corpo(largo);
    if (this.errore) return div().id("linee-errore").px(SPAZIO.xxl).py(SPAZIO.m)
      .child(nonLetto(t, "linee-riprova", "Non riesco a leggere i dati dei progetti.", (_e, cx) => this.apri(cx)));
    const attesa = (testo) => div().id("linee-vuoto").px(SPAZIO.xxl).py(SPAZIO.m).text_size(TESTO.corpo).text_color(t.muted).child(testo);
    if (!this.centro || !largo) return attesa("Leggo i tuoi progetti…");
    if (this.nodi.attiva()) return this.nodi.corpo(filtro, at, largo);
    const l = righe(this.centro, filtro, this.aperti), m = misure(largo, this.centro);
    if (!l.length) return attesa("Nessun progetto si chiama così. Prova con meno lettere.");
    const verticali = (xs, h) => xs.reduce((b, x) => b.move_to(x, 0).line_to(x, h), PathBuilder.stroke(1)).build();
    const tacche = Object.fromEntries([ALTA, ALTA_FERMO].map((h) => [h, { griglia: verticali(mesi(m, this.centro).map((x) => x.x), h), oggi: verticali([m.oggi], h) }]));
    let n = -1;
    return v_flex().id("linee").flex_1().min_h(0)
      .child(this.asse(t, m))
      .child(v_flex().id("linee-elenco").flex_1().min_h(0).overflow_y_scroll().track_scroll(this.scorri).px(SPAZIO.xxl).pb(SPAZIO.xxl)
        .children(l.map((r) => (r.p ? this.riga(t, r.p, m, ++n === at, tacche)
          : h_flex().id(`li-s-${r.passo}`).flex_none().pt(SPAZIO.l).pb(SPAZIO.s).px(SPAZIO.m).gap(SPAZIO.m).items_center()
            .child(div().font_family("Arturo Archivo").text_size(TESTO.corpo).text_color(t.foreground).child(r.titolo))
            .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(String(r.quanti)))))))
      .child(h_flex().id("linee-piede").flex_none().px(SPAZIO.xxl).py(SPAZIO.s).gap(SPAZIO.l).items_center().child(div().id("linee-letto").flex_1().text_size(TESTO.nota).text_color(t.dim)
        .child(`${this.centro.progetti.length} progetti · dati del ${dataBreve(this.centro.letto)}, ${this.centro.letto.slice(-5)}`)).child(this.legenda(t, largo, true)));
  }
}

const rombo = (b, x, y, r = 4.5) => b.move_to(x, y - r).line_to(x + r, y).line_to(x, y + r).line_to(x - r, y).close();
const bandiera = (b, x, y) => b.move_to(x, y + 6).line_to(x, y - 8).line_to(x + 8, y - 4.5).line_to(x + 1.5, y - 1.5).line_to(x + 1.5, y + 6).close();

// La linea del lavoro: il bordo di sopra da sinistra a oggi, quello di sotto al ritorno, con curve orizzontali ai nodi.
function fiume(pt, c) {
  const b = PathBuilder.fill().move_to(pt[0][0], c - pt[0][1]);
  const lato = (l, verso) => { for (let i = 1; i < l.length; i++) { const [x, y] = l[i], [px, py] = l[i - 1], m = (x + px) / 2; b.cubic_bezier_to(x, c + verso * y, m, c + verso * py, m, c + verso * y); } };
  lato(pt, -1);
  const r = [...pt].reverse();
  b.line_to(r[0][0], c + r[0][1]);
  lato(r, 1);
  return b.close().build();
}
