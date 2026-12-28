// I reparti disegnati nella colonna, vista per progetto (#7946, 28/12/2026): la testata che si chiude, la riga
// "Altri N progetti", e i progetti che si trascinano fra i reparti. La logica pura sta in reparti.js; il gruppo di un
// progetto, fermo o no, lo disegna gruppo() di vista.js. Metodi di Volta: volta.js li mette sulla classe.

import { areaDi, arrivoProgetto, leggiOrdine, ordineDopo, reparti } from "./reparti.js";
import { salvaOrdine } from "./dati.js";
import { registra } from "./registro.js";
import { contaUso } from "./uso.js";
import { ICONA } from "./comuni.js";
import { ICONA_MISURA, MARGINE, RAGGIO, SPAZIO, TESTO } from "./misure.js";
import { notify, setShared, shared } from "herdr";
import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";

// Un'area di cartelle.json può avere la barra ("studio/clienti"): negli id degli elementi diventa un trattino.
const pezzo = (area) => area.replace(/\//g, "-");
// chiudi, apri (il reparto), altri, sposta, progetto (il clic su un progetto fermo): si vede se qualcuno li usa.
export const usoReparti = (gesto) => { registra("reparti", { gesto }); contaUso("progetti"); };

export const repartiui = {
  // I reparti di adesso, da una lista di gruppi(…), o null: vista per macchina, o cartella dei progetti non divisa in aree.
  divisa(lista, modo) {
    const d = this.divisi;
    if (modo !== "progetto" || !d?.aree) return null;
    return reparti(lista, d.progetti, d.aree, d.ordine, shared("arturo.reparti.chiusi") ?? {}, d.limite);
  },

  // Il rilascio di un trascinamento sullo stesso elemento della pressione arriva anche come clic: non apre niente.
  eraMossa() {
    return Boolean(this.trascino?.mosso) || Date.now() - this.trascinata < 500;
  },

  // Dove va un progetto lasciato sul gruppo `g`. I progetti vecchi stanno dietro la riga in fondo: lì vale quella.
  bersaglio(g) {
    return this.trascino?.p && g.vecchio ? `altri:${g.reparto}` : g.chiave;
  },

  // Da che parte di `sopra` finirebbe il progetto trascinato: "su", "giu", o null se lì non cambia niente.
  lato(sopra) {
    const tr = this.trascino;
    if (!tr?.p || !tr.mosso || tr.sopra !== sopra) return null;
    const a = arrivoProgetto(this.rep, tr.p, sopra);
    if (!a) return null;
    if (sopra.startsWith("reparto:")) return "giu";
    if (sopra.startsWith("altri:")) return "su";
    return a.ordine.indexOf(tr.p) < a.ordine.indexOf(sopra) ? "su" : "giu";
  },

  // La linea che lo mostra, sopra il bordo della riga: non sposta le altre mentre trascini.
  linea(t, lato, id) {
    const l = div().id(`repl-${id}`).absolute().left(MARGINE).right(MARGINE).h(2).rounded_full().bg(t.accent);
    return lato === "su" ? l.top(0) : l.bottom(0);
  },

  // Testata del reparto e riga in fondo: un bersaglio del trascinamento e un clic.
  rigaReparto(t, id, sopra, modo, cx, clic) {
    const lato = this.lato(sopra);
    return h_flex().id(id).relative().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.riga).cursor_pointer()
      .hover((st) => st.bg(t.hover))
      .on_hover((h, cx) => {
        if (!this.trascino?.p || !this.trascino.mosso) return;
        if (h) this.trascino.sopra = sopra;
        else if (this.trascino.sopra === sopra) this.trascino.sopra = null;
        cx.notify();
      })
      .on_mouse_up("left", (_e, cx) => {
        if (!this.trascino?.mosso) return;
        // una sessione qui non ha un progetto dove andare: il trascinamento si chiude e basta
        this.finisciTrascino(this.trascino.p ? { chiave: sopra } : null, modo, cx);
        cx.stop_propagation();
      })
      .on_click((_e, cx) => { if (this.eraMossa()) return; clic(); cx.notify(); })
      .when(Boolean(lato), (el) => el.child(this.linea(t, lato, id)));
  },

  // Un reparto: testata, progetti in vista, e in fondo i vecchi dietro una riga. Le righe si toccano: fra due non c'è
  // un vuoto dove un progetto lasciato andrebbe perso.
  reparto(t, r, modo, cx, aperto) {
    const id = pezzo(r.id), vecchi = Boolean(this.altri?.[r.id]);
    const gruppo = (g) => this.gruppo(t, { ...g, reparto: r.id }, modo, cx, aperto);
    return v_flex().id(`rep-${id}`)
      .child(this.rigaReparto(t, `reph-${id}`, `reparto:${r.id}`, modo, cx, () => {
        const chiusi = { ...(shared("arturo.reparti.chiusi") ?? {}) };
        if (r.chiuso) delete chiusi[r.id];
        else chiusi[r.id] = true;
        setShared("arturo.reparti.chiusi", chiusi);
        usoReparti(r.chiuso ? "apri" : "chiudi");
      })
        .child(svg(ICONA(r.chiuso ? "chevron-right" : "chevron-down")).size(ICONA_MISURA.piccola).flex_none().text_color(t.dim))
        .child(div().id(`rept-${id}`).flex_1().truncate().text_size(TESTO.nota).font_semibold().text_color(t.dim).child(r.titolo))
        .when(r.chiuso, (el) => el.child(div().id(`repn-${id}`).text_size(TESTO.nota).text_color(t.dim).child(String(r.tutti.length)))))
      .children(r.righe.map(gruppo))
      .when(r.altri.length > 0, (el) => el
        .child(this.rigaReparto(t, `repa-${id}`, `altri:${r.id}`, modo, cx, () => { this.altri = { ...this.altri, [r.id]: !vecchi }; usoReparti("altri"); })
          .child(svg(ICONA(vecchi ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).flex_none().text_color(t.dim))
          .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(vecchi ? "Nascondi gli altri progetti" : r.altri.length === 1 ? "Un altro progetto" : `Altri ${r.altri.length} progetti`)))
        .children(vecchi ? r.altri.map(gruppo) : []));
  },

  // La colonna coi reparti: in fondo Senza progetto, le macchine giù e l'avviso su quelle che non rispondono.
  righeReparti(t, rep, modo, cx, aperto) {
    return [...rep.reparti.map((r) => this.reparto(t, r, modo, cx, aperto)), ...rep.coda.map((g) => this.gruppo(t, g, modo, cx, aperto)),
      ...(rep.nota ? [div().id("rep-nota").px(MARGINE + SPAZIO.m).text_size(TESTO.nota).text_color(t.dim).child(rep.nota)] : [])];
  },

  // Il progetto lasciato dove la linea lo mostrava. La colonna cambia subito; il file si scrive dopo, e se non riesce
  // torna l'ordine di prima. `mosse` cresce anche a scrittura finita: una lettura partita nel mezzo ha l'ordine vecchio.
  lasciaProgetto(tr, cx) {
    const a = arrivoProgetto(this.rep, tr.p, tr.sopra), d = this.divisi;
    if (!a || !d?.aree) return;
    const naturale = areaDi(d.progetti.find((p) => p.chiave === tr.p) ?? { chiave: tr.p }, d.aree);
    const ordina = (ordine) => { this.divisi = { ...this.divisi, ordine }; setShared("arturo.reparti", this.divisi); };
    const io = (this.ultimaMossa = {});
    this.mosse += 1;
    ordina(leggiOrdine(ordineDopo(d.ordine, tr.p, a, naturale)));
    usoReparti("sposta");
    salvaOrdine(tr.p, a, naturale).catch((e) => ({ errore: String(e?.message ?? e).slice(0, 160) })).then((r) => {
      this.mosse += 1;
      if (r.errore) notify({ title: `Non riesco a salvare il posto di ${tr.titolo}`, body: r.errore, level: "warning" });
      // con un altro progetto trascinato intanto, l'ordine giusto lo porta la sua scrittura
      if (this.ultimaMossa === io && this.divisi) ordina(r.errore ? d.ordine : r.ordine);
      cx.notify();
    });
  },
};
