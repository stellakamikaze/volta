// I comandi sopra la mappa Nodi (#8102): come si divide, in che ordine, chi si vede, quali temi. Si combinano fra loro e restano alla riapertura.
// I calcoli stanno in nodi-logica.js, lo stato in shared; nodi.js dice cosa fare quando si tocca una voce.

import { div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { shared } from "herdr";
import { gesto } from "./comuni.js";
import { righeDi } from "./nodi-logica.js";
import { PULSANTE, RAGGIO, SPAZIO, TESTO } from "./misure.js";

export const FILTRI = "arturo.nodi.filtri";
export const filtri = () => shared(FILTRI) ?? {};
// Sotto RIGA_INTERA le scelte andrebbero su più righe e mangerebbero la mappa: stanno dietro un pulsante, e resta fuori solo l'ordine.
const RIGA_INTERA = 1400, TUTTI = "Tutti i temi";
const VUOTO = 0.45;   // quanto resta di una voce che non darebbe nessun nodo

const voce = (t, id, x, azione, conto) => h_flex().id(id).flex_none().h(PULSANTE.fitto).px(SPAZIO.m).gap(SPAZIO.s).items_center().rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta).whitespace_nowrap()
  .text_color(x.accesa ? t.foreground : t.muted).when(x.accesa, (el) => el.bg(t.selected)).when(!x.accesa, (el) => el.hover((st) => st.bg(t.hover)))
  .when(x.quanti === 0 && !x.accesa, (el) => el.opacity(VUOTO)).on_click(azione)
  .child(x.nome).when(conto && x.quanti !== undefined, (el) => el.child(div().text_color(x.accesa ? t.foreground : t.dim).child(String(x.quanti))));

// Una scelta sola fra più voci, nello stesso bordo come l'interruttore delle viste.
const scelta = (t, id, titolo, voci) => h_flex().flex_none().gap(SPAZIO.m).items_center().child(div().flex_none().text_size(TESTO.etichetta).text_color(t.muted).child(titolo))
  .child(h_flex().id(id).flex_wrap().p(SPAZIO.xs).gap(SPAZIO.xs).rounded(RAGGIO.riga).border_1().border_color(t.border).children(voci));

// Le pastiglie dei temi, ognuna col suo bordo perché se ne accende più d'una. Le usa anche il dettaglio, per spostare un progetto.
export const pastiglia = (t, id, x, azione, conto = false) => voce(t, id, x, azione, conto).border_1().border_color(x.accesa ? t.accent : t.border);

// Cosa si vede adesso, in parole: il testo accanto al pulsante Filtri su una finestra stretta.
export function riassunto(c) {
  const nome = (l) => l.find((x) => x.accesa)?.nome ?? "";
  return `Divisa per ${nome(c.dividi).toLowerCase()} · ${nome(c.mostrare)}${c.temi.length ? ` · ${!c.scelti.length ? "tutti i temi" : c.scelti.length === 1 ? c.scelti[0] : `${c.scelti.length} temi`}` : ""}`;
}

// `c`: i comandi di nodi-logica.js; `cambia(piu, cx)` scrive la scelta; `aperti` e `apri` valgono su una finestra stretta.
export function comandiUi(t, c, largo, cambia, aperti, apri) {
  const stretta = largo < RIGA_INTERA, conti = righeDi([TUTTI, ...c.temi.map((x) => `${x.nome} ${x.quanti}`)], largo - 2 * SPAZIO.xxl) === 1;   // i conti dei temi, se la riga resta una
  const tema = (x) => ({ temi: x.accesa ? c.scelti.filter((k) => k !== x.k) : [...c.scelti, x.k] });
  const ordine = () => scelta(t, "nodi-ordine", "Dall'alto", c.ordini.map((x) => voce(t, `nodi-o-${x.k}`, { ...x, nome: stretta ? x.corto : x.nome }, (_e, cx) => cambia({ ordine: x.k }, cx))));
  const scelte = () => [
    h_flex().id("nodi-scelte").flex_none().flex_wrap().gap(SPAZIO.m).gap_x(SPAZIO.xl).items_center()
      .child(scelta(t, "nodi-dividi", "Dividi per", c.dividi.map((x) => voce(t, `nodi-d-${x.k}`, x, (_e, cx) => cambia({ div: x.k }, cx)))))
      .when(!stretta, (el) => el.child(ordine()))
      .child(scelta(t, "nodi-mostra", "Mostra", c.mostrare.map((x) => voce(t, `nodi-v-${x.k}`, x, (_e, cx) => cambia({ mostra: x.k }, cx), true)))),
    ...(!c.temi.length ? [] : [h_flex().id("nodi-temi").flex_none().flex_wrap().gap(SPAZIO.s).items_center()
      .child(pastiglia(t, "nodi-a-tutti", { nome: TUTTI, accesa: !c.scelti.length }, (_e, cx) => cambia({ temi: [] }, cx)))
      .children(c.temi.map((x, i) => pastiglia(t, `nodi-a-${i}`, x, (_e, cx) => cambia(tema(x), cx), conti)))]),
  ];
  return v_flex().id("nodi-comandi").flex_none().px(SPAZIO.xxl).pb(SPAZIO.m).gap(SPAZIO.m)
    .when(stretta, (el) => el.child(h_flex().gap(SPAZIO.m).items_center()
      .child(gesto(t, "nodi-filtri", aperti ? "Chiudi i filtri" : "Filtri", (_e, cx) => apri(cx), t.accent).border_1().border_color(t.border))
      .child(div().id("nodi-riassunto").flex_1().min_w(0).truncate().text_size(TESTO.etichetta).text_color(t.muted).child(riassunto(c)))
      .child(ordine())))
    .when(!stretta || aperti, (el) => el.children(scelte()));
}
