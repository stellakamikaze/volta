// I reparti disegnati nella colonna (#7946, 28/12/2026): la testata che si chiude, la riga "Altri N progetti", e i
// progetti che si trascinano fra i reparti. Con #7957 anche l'interruttore fra la vista Reparti e la vista Sessioni, la
// matita che rinomina e i reparti creati a mano (menu e dialogo: repartomenu.js). La logica pura sta in reparti.js; il
// gruppo di un progetto, fermo o no, lo disegna gruppo() di vista.js. Metodi di Volta: volta.js li mette sulla classe.

import { areaDi, arrivoProgetto, eliminaReparto, elencoReparti, inReparto, leggiOrdine, nuovoReparto, omonimo, ordineDopo, reparti, rinominaReparto } from "./reparti.js";
import { scriviReparti } from "./dati.js";
import { apriMenuReparto, apriNomeReparto } from "./repartomenu.js";
import { registra } from "./registro.js";
import { contaUso } from "./uso.js";
import { ICONA, capsula, gesto, pulsanteIcona } from "./comuni.js";
import { ICONA_MISURA, MARGINE, PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";
import { notify, setShared, shared } from "herdr";
import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";

// Un'area di cartelle.json può avere la barra ("studio/clienti"): negli id degli elementi diventa un trattino.
const pezzo = (area) => area.replace(/\//g, "-");
// chiudi, apri (il reparto), altri, sposta, progetto (il clic su un progetto fermo), rinomina, nuovo, elimina, vista:
// si vede se qualcuno li usa.
export const usoReparti = (gesto) => { registra("reparti", { gesto }); contaUso("progetti"); };

// Dentro un reparto le righe partono dove parte il suo nome, dopo la freccia: si vede che stanno lì dentro.
export const RIENTRO = SPAZIO.m + ICONA_MISURA.piccola + SPAZIO.s + 2;

const VISTE = { reparti: "Reparti", sessioni: "Sessioni" };

export const repartiui = {
  // Cosa mostra la colonna: "reparti" o "sessioni" (solo i progetti con sessioni aperte, o le macchine). Senza una scelta
  // chi aveva già l'elenco per macchina resta sulle sessioni.
  visione() {
    const v = shared("arturo.volta.vista");
    return Object.hasOwn(VISTE, v ?? "") ? v : shared("arturo.volta.gruppi") === "macchina" ? "sessioni" : "reparti";
  },

  // `v`: la vista da mettere; null la gira. Senza reparti da mostrare non cambia niente.
  giraVista(v = null) {
    if (!this.divisi?.aree) return;
    const nuova = v ?? (this.visione() === "reparti" ? "sessioni" : "reparti");
    if (nuova === this.visione()) return;
    setShared("arturo.volta.vista", nuova);
    usoReparti("vista");
  },

  // In cima all'elenco: Reparti o Sessioni, e nella vista Reparti il pulsante che ne crea uno.
  interruttore(t) {
    const adesso = this.visione();
    return h_flex().id("volta-viste").mx(MARGINE).h(PULSANTE.piccolo).items_center()
      .child(h_flex().h_full().p(SPAZIO.xs).gap(SPAZIO.xs).rounded(RAGGIO.riga).border_1().border_color(t.border)
        .children(Object.keys(VISTE).map((k) => h_flex().id(`volta-vista-${k}`).h_full().px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta)
          .text_color(k === adesso ? t.foreground : t.muted).when(k === adesso, (el) => el.bg(t.selected)).when(k !== adesso, (el) => el.hover((st) => st.bg(t.hover)))
          .on_click((_e, cx) => { this.giraVista(k); cx.notify(); })
          .child(VISTE[k]))))
      .child(div().flex_1())
      .when(adesso === "reparti", (el) => el.child(pulsanteIcona("volta-rep-nuovo", "plus", "Nuovo reparto", () => apriNomeReparto(), { misura: "piccolo" })));
  },

  // I reparti di adesso, da una lista di gruppi(…), o null: vista Sessioni, o cartella dei progetti non divisa in aree.
  divisa(lista, modo) {
    const d = this.divisi;
    if (modo !== "progetto" || !d?.aree || this.visione() !== "reparti") return null;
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

  // Testata del reparto, riga in fondo e riga di un reparto vuoto: un bersaglio del trascinamento e, con `clic`, un clic.
  // `rep`: l'id del reparto, solo dalla testata: col puntatore sopra compare la matita.
  rigaReparto(t, id, sopra, modo, clic = null, rep = null) {
    const lato = this.lato(sopra);
    return h_flex().id(id).relative().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.riga)
      .on_hover((h, cx) => {
        if (rep && (h || this.sopraRep === rep)) { this.sopraRep = h ? rep : null; cx.notify(); }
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
      .when(Boolean(clic), (el) => el.cursor_pointer().hover((st) => st.bg(t.hover)).on_click((_e, cx) => { if (this.eraMossa()) return; clic(); cx.notify(); }))
      .when(Boolean(lato), (el) => el.child(this.linea(t, lato, id)));
  },

  // Un reparto: testata, progetti in vista, e in fondo i vecchi dietro una riga. Le righe si toccano: fra due non c'è
  // un vuoto dove un progetto lasciato andrebbe perso.
  reparto(t, r, modo, cx, aperto) {
    const id = pezzo(r.id), vecchi = Boolean(this.altri?.[r.id]);
    const gruppo = (g) => this.gruppo(t, { ...g, reparto: r.id }, modo, cx, aperto);
    return v_flex().id(`rep-${id}`)
      .child(this.rigaReparto(t, `reph-${id}`, `reparto:${r.id}`, modo, () => {
        const chiusi = { ...(shared("arturo.reparti.chiusi") ?? {}) };
        if (r.chiuso) delete chiusi[r.id];
        else chiusi[r.id] = true;
        setShared("arturo.reparti.chiusi", chiusi);
        usoReparti(r.chiuso ? "apri" : "chiudi");
      }, r.id)
        .on_mouse_down("right", (_e, cx) => { apriMenuReparto(r); cx.stop_propagation(); })
        .child(svg(ICONA(r.chiuso ? "chevron-right" : "chevron-down")).size(ICONA_MISURA.piccola).flex_none().text_color(t.dim))
        .child(div().id(`rept-${id}`).flex_1().truncate().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child(r.titolo))
        .when(r.chiuso, (el) => el.child(div().id(`repn-${id}`).text_size(TESTO.nota).text_color(t.dim).child(String(r.tutti.length))))
        // la matita sta sopra la riga, come la X di una sessione: il titolo non si sposta quando appare
        .when(this.sopraRep === r.id && !this.trascino?.mosso, (el) => el.child(capsula(t, `repc-${id}`).top(SPAZIO.xs).right(SPAZIO.s)
          .child(gesto(t, `repm-${id}`, svg("mods/arturo/matita.svg").size(ICONA_MISURA.piccola).text_color(t.muted), (_e, cx) => { cx.stop_propagation(); apriNomeReparto(r); }).tooltip("Rinomina il reparto")))))
      .children(r.righe.map(gruppo))
      .when(!r.tutti.length && !r.chiuso, (el) => el.child(this.rigaReparto(t, `repv-${id}`, `altri:${r.id}`, modo).pl(RIENTRO)
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("Trascina qui un progetto"))))
      .when(r.altri.length > 0, (el) => el
        .child(this.rigaReparto(t, `repa-${id}`, `altri:${r.id}`, modo, () => { this.altri = { ...this.altri, [r.id]: !vecchi }; usoReparti("altri"); })
          .child(svg(ICONA(vecchi ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).flex_none().text_color(t.dim))
          .child(div().text_size(TESTO.nota).text_color(t.dim).child(vecchi ? "Nascondi gli altri progetti" : r.altri.length === 1 ? "Un altro progetto" : `Altri ${r.altri.length} progetti`)))
        .children(vecchi ? r.altri.map(gruppo) : []));
  },

  // La colonna coi reparti: in fondo Senza progetto, le macchine giù e l'avviso su quelle che non rispondono.
  righeReparti(t, rep, modo, cx, aperto) {
    return [...rep.reparti.map((r) => this.reparto(t, r, modo, cx, aperto)), ...rep.coda.map((g) => this.gruppo(t, { ...g, grande: true }, modo, cx, aperto)),
      ...(rep.nota ? [div().id("rep-nota").px(MARGINE + SPAZIO.m).text_size(TESTO.nota).text_color(t.dim).child(rep.nota)] : [])];
  },

  // Il progetto lasciato dove la linea lo mostrava.
  lasciaProgetto(tr, cx) {
    const a = arrivoProgetto(this.rep, tr.p, tr.sopra), d = this.divisi;
    if (!a || !d?.aree) return;
    const naturale = areaDi(d.progetti.find((p) => p.chiave === tr.p) ?? { chiave: tr.p }, d.aree);
    this.applica((x) => ordineDopo(x, tr.p, a, naturale), "sposta", `Non riesco a salvare il posto di ${tr.titolo}`, cx);
  },

  // Un gesto del menu o del dialogo di un reparto: { cosa: "nuovo"|"rinomina"|"elimina", id, titolo } (repartomenu.js).
  // Un nome che c'è già non passa: il dialogo lo dice prima, qui arriva solo da herdr-app do o da due finestre insieme.
  cambiaReparto({ cosa, id, titolo, progetto }, cx) {
    const d = this.divisi;
    if (!d?.aree) return;
    const elenco = elencoReparti(d.aree, d.ordine), suo = elenco.find((r) => r.id === id);
    if (cosa !== "nuovo" && !suo) return;
    if (cosa === "sposta") {
      const p = d.progetti.find((x) => x.chiave === progetto);
      if (p && this.applica((x) => inReparto(x, progetto, id, areaDi(p, d.aree)), "sposta", `Non riesco a salvare il posto di ${p.titolo}`, cx))
        notify({ title: `${p.titolo} ora sta in ${suo.titolo}`, level: "info", timeout: 4000 });
      return;
    }
    const nome = titolo || suo?.serie || "", gia = cosa === "elimina" ? null : omonimo(elenco, nome, id);
    if (gia) { notify({ title: `C'è già un reparto ${gia.titolo}`, body: "Scegli un altro nome.", level: "warning" }); return; }
    if (cosa === "elimina") {
      // un reparto nuovo con lo stesso nome non nasce chiuso
      const { [id]: _via, ...chiusi } = shared("arturo.reparti.chiusi") ?? {};
      setShared("arturo.reparti.chiusi", chiusi);
      return this.applica((x) => eliminaReparto(x, id), "elimina", `Non riesco a eliminare il reparto ${suo.titolo}`, cx);
    }
    if (cosa === "rinomina") return this.applica((x) => rinominaReparto(x, id, titolo), "rinomina", `Non riesco a rinominare il reparto ${suo.titolo}`, cx);
    // nasce sotto gli altri, che può essere fuori dalla vista: l'avviso dice dove
    if (this.applica((x) => nuovoReparto(x, titolo), "nuovo", `Non riesco a creare il reparto ${titolo}`, cx))
      notify({ title: `Reparto ${titolo} creato`, body: "Sta in fondo alla colonna, prima di Altri: trascinaci i progetti.", level: "info", timeout: 5000 });
  },

  // Un cambio di reparti.json: `cambia` è un'operazione di reparti.js. La colonna cambia subito; il file si scrive dopo, e
  // se non riesce torna com'era. `mosse` cresce anche a scrittura finita: una lettura partita nel mezzo ha i dati vecchi.
  applica(cambia, gesto, problema, cx) {
    const d = this.divisi, dopo = cambia(d.ordine);
    if (!dopo) return false;
    const ordina = (ordine) => { this.divisi = { ...this.divisi, ordine }; setShared("arturo.reparti", this.divisi); };
    const io = (this.ultimaMossa = {});
    this.mosse += 1;
    ordina(leggiOrdine(dopo));
    usoReparti(gesto);
    cx.notify();
    scriviReparti(cambia).catch((e) => ({ errore: String(e?.message ?? e).slice(0, 160) })).then((r) => {
      this.mosse += 1;
      if (r.errore) notify({ title: problema, body: r.errore, level: "warning" });
      // con un altro cambio fatto intanto, i dati giusti li porta la sua scrittura
      if (this.ultimaMossa === io && this.divisi) ordina(r.errore ? d.ordine : r.ordine);
      cx.notify();
    });
    return true;
  },
};
