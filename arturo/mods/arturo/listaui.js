// La lista della sessione davanti, in testa al pannello Da fare (#7778, 23/12/2026): un gruppo che si piega, col titolo
// della lista e le voci che il progetto aperto non mostra (lista.js). Un clic sulla riga la sceglie; "Manda", in fondo al
// pannello, porta i numeri scelti alla sessione come la checklist (testoChecklist, consegna di checklist.js).
// Fatto, Scarta e Altro agiscono sul todo della voce, nel suo progetto: sono i gesti del pannello (todo.js). Una voce
// senza todo si può solo scegliere.

import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { shared } from "herdr";
import { ICONA, capsula, gesto, pulsante } from "./comuni.js";
import { SPAZIO, MARGINE, RAGGIO, TESTO, ICONA_MISURA, colonnaNumero } from "./misure.js";
import { testoChecklist, TESTO_CHECKLIST_MAX } from "./sessioni.js";
import { tettoDi } from "./tetti.js";
import { consegna, idLista, ricordaTodi } from "./checklist.js";
import { listaFuori, mancano } from "./lista.js";

// Il numero della voce: un bersaglio come la casella di un todo (todo.js), ma tondo e col numero, perché sceglie e non
// segna fatto. Largo quanto il numero più lungo della lista (colonnaNumero).
const NUMERO = { alto: 20, largo: 26, aria: 8 };

export class ListaDavanti {
  constructor(pannello) {
    this.pannello = pannello;  // il Todo che la disegna: suoi i gesti, i segni e i nomi dei progetti
    this.s = null;             // { chiave, sessionId, ripartenza } della sessione davanti, se ha una lista
    this.chi = null;           // sessione e lista: quando cambia, il pannello rilegge
    this.mandata = false;      // una lista già mandata resta, piegata
    this.svuota();
    this.stati = {};           // per lista: { scelte, aperta, mando, errore }. Cambiando scheda le scelte restano
  }

  // `fuori`: le voci da mostrare (listaFuori). `todi`: i numeri dei loro todo, che il pannello chiede per ogni riga.
  svuota() { this.fuori = null; this.todi = new Set(); }

  // Dal timer del pannello. `ferma`: nel Direttore la sessione non è davanti. Torna "leggi" se la lista è un'altra,
  // "disegna" se è cambiato solo il suo stato, null se niente.
  giro(ferma) {
    const d = ferma ? null : shared("arturo.volta.davanti");
    const r = d?.sessionId && d.chiave ? d.ripartenza ?? d.mandata ?? null : null;
    const chi = r ? `${d.sessionId}|${r.quando}` : null;
    const mandata = Boolean(r) && !d.ripartenza;
    if (chi !== this.chi) {
      this.svuota();
      Object.assign(this, { chi, mandata, s: r ? { chiave: d.chiave, sessionId: d.sessionId, ripartenza: r } : null });
      return "leggi";
    }
    const altro = mandata !== this.mandata;
    this.mandata = mandata;
    return this.esito() || altro ? "disegna" : null;
  }

  get stato() { return (this.stati[this.chi] ??= { scelte: new Set(), aperta: null, mando: null, errore: null }); }

  mancano(vista) { return Boolean(this.s) && mancano(this.s.ripartenza, vista); }

  prepara(vista, tutti) {
    this.svuota();
    if (this.s) this.fuori = listaFuori(this.s.ripartenza, vista, tutti, ricordaTodi(this.s.ripartenza, vista, tutti));
    for (const f of this.fuori?.filoni ?? []) for (const v of f.voci) if (v.todo) this.todi.add(v.id);
  }

  // Le scelte come le vuole testoChecklist. Una voce uscita dall'elenco, o segnata fatta o scartata, non parte più.
  scelte() {
    const out = {};
    for (const v of this.fuori?.filoni.flatMap((f) => f.voci) ?? []) {
      if (this.stato.scelte.has(v.n) && !this.via(v)) out[v.n] = { spunta: true, gesto: null, nota: "" };
    }
    return out;
  }

  via(v) { return Boolean(v.todo) && (this.pannello.fatti.has(v.id) || this.pannello.scartati.has(v.id)); }

  scegli(n, cx) {
    const x = this.stato;
    if (x.mando) return;
    if (!x.scelte.delete(n)) x.scelte.add(n);
    x.errore = null;
    cx.notify();
  }

  manda(cx) {
    const x = this.stato;
    const scelte = this.scelte();
    const testo = this.fuori ? testoChecklist(this.fuori, scelte) : "";
    if (x.mando || !testo || testo.length > TESTO_CHECKLIST_MAX) return;
    x.mando = Date.now();
    x.errore = null;
    consegna(this.s, { quando: x.mando, ripartenza: this.s.ripartenza.quando, lista: idLista(this.s, this.fuori), scelte, generale: "", tutto: false, testo }, testo);
    cx.notify();
  }

  // Com'è andato "Manda": la bozza esce quando la risposta arriva, e resta con l'errore se non arriva (dopoRisposta di
  // sessioni.js). Le scelte si tolgono solo quando è arrivata. Vero se c'è da ridisegnare.
  esito() {
    const x = this.chi && this.stati[this.chi];
    if (!x?.mando) return false;
    const b = shared("arturo.checklist.bozze")?.[this.s.sessionId];
    const mia = b?.quando === x.mando;
    if (mia && !b.errore && Date.now() - x.mando < tettoDi("rispondi")) return false;
    if (!mia) x.scelte.clear();
    else x.errore = b.errore ? `Non è arrivata: ${b.errore}. Le scelte sono rimaste.` : "Non so se è arrivata: guarda nella sessione prima di rimandare.";
    x.mando = null;
    return true;
  }

  riga(t, v) {
    const p = this.pannello;
    const chi = v.todo ? v.id : `n${v.n}`;
    const sopra = p.sopra === chi;
    const via = this.via(v);
    const scelta = this.stato.scelte.has(v.n) && !via;
    const lavoro = v.todo ? p.lavoro(v.todo) : null;
    const tardi = typeof v.todo?.giorni === "number" && v.todo.giorni < 0;
    return h_flex().id(`ls-${v.n}`).relative().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.m).gap(SPAZIO.m).items_start().rounded(RAGGIO.riga).cursor_pointer()
      .on_hover((h, cx) => { p.sopra = h ? chi : p.sopra === chi ? null : p.sopra; cx.notify(); })
      .on_click((_e, cx) => { if (!via) this.scegli(v.n, cx); })
      .when(scelta || sopra, (el) => el.bg(scelta ? t.raised : t.hover))
      .child(div().id(`ls-n-${v.n}`).flex_none().w(colonnaNumero(this.fuori.filoni, TESTO.nota, NUMERO.largo, NUMERO.aria)).h(NUMERO.alto).flex().items_center().justify_center().rounded_full().border_1()
        .border_color(scelta ? t.accent : t.input).when(scelta, (el) => el.bg(t.accent))
        .text_size(TESTO.nota).text_color(scelta ? t.accent_foreground : t.muted).child(String(v.n)))
      .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs + 1)
        .child(div().id(`ls-t-${v.n}`).whitespace_normal().text_size(TESTO.corpo).text_color(via ? t.dim : t.foreground).child(v.testo))
        // progetto e scadenza su una riga: una lista di /monitor ha una quindicina di voci
        .when(Boolean(v.todo) || Boolean(v.marca), (el) => el.child(h_flex().gap(SPAZIO.s).text_size(TESTO.etichetta).text_color(t.muted)
          .when(Boolean(v.todo), (e) => e.child(div().id(`ls-p-${v.n}`).min_w(0).truncate().child(p.nomeProgetto(v.todo))))
          .when(Boolean(v.marca), (e) => e.child(div().id(`ls-q-${v.n}`).flex_none().text_color(tardi ? t.blocked : t.muted).child(v.todo ? `· ${v.marca}` : v.marca)))))
        .when(Boolean(lavoro), (el) => el.child(p.segnoLavoro(t, `ls-l-${v.n}`, lavoro))))
      .when(sopra && Boolean(v.todo) && !via, (el) => el.child(capsula(t, `tg-${v.id}`).bottom(SPAZIO.xs).right(SPAZIO.xs)
        .child(gesto(t, `ls-ok-${v.n}`, "Fatto", (_e, cx) => p.fatto(v.todo, cx)))
        .children(p.altri(t, v.todo))));
  }

  // Il gruppo in testa all'elenco, o null: senza lista il pannello resta com'è.
  gruppo(t) {
    if (!this.fuori) return null;
    const x = this.stato;
    const aperta = x.aperta ?? !this.mandata;
    const quante = this.fuori.filoni.flatMap((f) => f.voci).filter((v) => !this.via(v)).length;
    return v_flex().id("lista").gap(SPAZIO.xs).pb(SPAZIO.l)
      .child(h_flex().id("lista-testa").mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).cursor_pointer()
        .hover((s) => s.bg(t.hover))
        .on_click((_e, cx) => { x.aperta = !aperta; cx.notify(); })
        .child(div().id("lista-titolo").flex_1().min_w(0).truncate().text_size(TESTO.corpo).font_semibold().text_color(t.foreground).child(this.fuori.titolo))
        .child(div().id("lista-conto").text_size(TESTO.etichetta).text_color(t.muted).child(String(quante)))
        .child(svg(ICONA(aperta ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).text_color(t.dim)))
      .when(aperta, (el) => el.children(this.fuori.filoni.flatMap((f, i) => [
        ...(f.nome ? [div().id(`ls-f-${i}`).mx(MARGINE).px(SPAZIO.m).pt(SPAZIO.s).text_size(TESTO.nota).font_semibold().text_color(t.dim).child(f.nome)] : []),
        ...f.voci.map((v) => this.riga(t, v))])));
  }

  // Il piede del pannello, fuori dallo scorrimento: c'è solo con una voce scelta, mentre parte, o se non è arrivata.
  piede(t) {
    if (!this.fuori) return null;
    const x = this.stato;
    const scelte = this.scelte();
    const quante = Object.keys(scelte).length;
    if (!quante && !x.errore) return null;
    const testo = testoChecklist(this.fuori, scelte);
    const troppo = testo.length > TESTO_CHECKLIST_MAX;
    const avviso = x.mando ? "Mando…" : x.errore ?? (troppo ? "Sono troppe per un messaggio solo: togline qualcuna." : `Arriva alla sessione: ${testo}`);
    return h_flex().id("lista-piede").flex_none().px(MARGINE + SPAZIO.m).py(SPAZIO.m + 2).gap(SPAZIO.m).items_center().border_t(1).border_color(t.border)
      .child(div().id("lista-avviso").flex_1().min_w(0).whitespace_normal().text_size(TESTO.etichetta).text_color(x.errore || troppo ? t.blocked : t.muted).child(avviso))
      .when(quante > 0 && !x.mando && !troppo, (el) => el.child(pulsante("lista-manda", null, `Manda · ${quante}`, (_e, cx) => this.manda(cx), true, "piccolo")));
  }
}
