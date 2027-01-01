// Il menu di una sessione di Volta, dal tasto destro e da "Altro" (#5291): Apri, Duplica, Fork, Sposta in un progetto
// (#5292, apre il dialogo di cambio.js) e Sposta su… (il popup di sposta.js), poi Rinomina e Contesto del
// progetto, poi Chiudi con /fine e i gesti di "Altro" (Anteprima, Riavvia, Elimina). Le voci le decide menu() di sessioni.js. Il menu è un popup,
// cioè un'altra copia del mod: non ha l'elenco né i suoi stati, quindi manda il gesto alla barra come
// comando ("arturo.volta-gesto-<verbo>-<chiave>", lo stesso di herdr-app do) e si chiude. La chiave è
// macchina:id (#5643): dopo uno spostamento il solo id sta su due macchine.

import { div } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, run, shared } from "herdr";
import { menu, azioni, titolo, GRUPPI_MENU, chiave as chiaveSessione, conArturo, chiudiCon } from "./sessioni.js";
import { vociCon, comandoUnisci, comandoElimina, comandoRinomina, comandoTitolo } from "./progetti-logica.js";
import { pericolo, vociMacchina, tastiMenu } from "./comuni.js";
import { destinazioni } from "./sposta.js";
import { elencoReparti, repartoDi } from "./reparti.js";
import { comandoInReparto } from "./repartomenu.js";
import { apriNomeCentro } from "./rinominaui.js";
import { luogo } from "./luogo.js";
import { SPAZIO, RAGGIO, TESTO, PULSANTE } from "./misure.js";

// "Sposta su…" c'è solo se Volta conosce un'altra macchina dove la sessione `s` può andare.
const conMacchina = (s) => (v) => v.verbo !== "sposta" || destinazioni(s, vociMacchina()).length > 0;

// Apre il menu al puntatore. false se la sessione non ha voci (una riga vecchia).
export function apriMenuSessione(s) {
  if (!menu(s).filter(conMacchina(s)).length) return false;
  openOverlay({ mod: "arturo", props: { parte: "sessione", sessione: s }, kind: "popup", width: 230 });
  return true;
}

// Il comando che esegue una voce: lo legge barra.js e lo passa a gestoId di vista.js.
export const comandoGesto = (s, v) => `arturo.volta-gesto-${v.verbo}-${chiaveSessione(s)}`;

export class MenuSessione {
  init(_p, cx) {
    this.s = props()?.sessione ?? {};
    this.at = -1;   // la voce scelta con le frecce; -1 = nessuna
    // "Altro" sulla riga apre questo menu (22/12/2026), l'unico della sessione: per questo c'è anche Ferma
    this.voci = menu(this.s).concat(azioni(this.s).filter((v) => v.verbo === "stop"));
    this.voci = chiudiCon(this.voci, shared("arturo.capacita"));
    this.voci = this.voci.filter(conMacchina(this.s));
    // il contesto del progetto chiede la CLI di Arturo (F5 del piano, #6827); il progetto della sessione lo
    // scrive il modulo di Arturo, quindi senza anche "Sposta in un progetto…" non può riuscire (F8 lotto 7)
    if (!conArturo(shared("arturo.capacita"))) this.voci = this.voci.filter((v) => v.verbo !== "contesto" && v.verbo !== "progetto");
    this.handle = cx.focus_handle();
    cx.timer.after(120, () => this.handle.focus());
  }

  chiudi() { closeOverlay(props().overlay); }

  // Prima il comando, poi la chiusura: un overlay chiuso ferma il suo codice.
  // Elimina chiede il secondo clic qui, sulla stessa voce (#7141). La barra lo chiede anche a chi le manda il comando
  // (fare di vista.js): il sì già dato nel menu sono due comandi di fila.
  scegli(v, cx) {
    if (v.conferma && this.chiedo !== v.verbo) { this.chiedo = v.verbo; return cx.notify(); }
    if (v.conferma) run(comandoGesto(this.s, v));
    run(comandoGesto(this.s, v));
    this.chiudi();
  }

  render() {
    const t = theme();
    const voce = (v) => h_flex().id(`ms-${v.verbo}`).h(PULSANTE.piccolo).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .when(v === lista[this.at], (el) => el.bg(t.selected))
      .hover((st) => st.bg(t.hover))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.scegli(v, cx))
      .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(v.verbo === "rm" || v.verbo === "chiudi" ? pericolo(t) : t.foreground)
        .child(this.chiedo === v.verbo ? v.conferma : v.testo));
    // Tre gruppi (GRUPPI_MENU di sessioni.js): copiare e spostare, nome e contesto, poi chiudere e i
    // gesti di "Altro".
    const primi = this.voci.filter((v) => GRUPPI_MENU[0].includes(v.verbo));
    const cambi = this.voci.filter((v) => GRUPPI_MENU[1].includes(v.verbo));
    const altri = this.voci.filter((v) => !primi.includes(v) && !cambi.includes(v));
    const lista = [...primi, ...cambi, ...altri];   // l'ordine disegnato: lo seguono le frecce
    // dove lavora: il ramo e la cartella, sotto il titolo (#7115). Il percorso intero sta nel suggerimento.
    const qui = luogo(this.s);
    const riga = (id, testo) => div().id(id).w_full().truncate().text_size(TESTO.nota).text_color(t.dim).tooltip(qui.cartella).child(testo);
    const gruppo = (l) => v_flex().gap(SPAZIO.xs).pt(SPAZIO.s).border_t(1).border_color(t.border).children(l.map(voce));
    return v_flex().id("menu-sessione").track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.s).bg(t.popover)
      .on_key_down((e, cx) => tastiMenu(e, cx, { voci: lista, at: this.at, metti: (i) => { this.at = i; }, vai: (v) => this.scegli(v, cx), chiudi: () => this.chiudi() }))
      .child(div().px(SPAZIO.m + 2).pt(SPAZIO.s).pb(SPAZIO.xs).truncate().text_size(TESTO.etichetta).text_color(t.muted).child(titolo(this.s)))
      .when(Boolean(qui.breve), (el) => el.child(v_flex().px(SPAZIO.m + 2).pb(SPAZIO.s).gap(SPAZIO.xs)
        .when(Boolean(qui.ramo), (x) => x.child(riga("ms-ramo", `Ramo ${qui.ramo}`)))
        .child(riga("ms-cartella", `Cartella ${qui.breve}`))))
      .child(v_flex().gap(SPAZIO.xs).children(primi.map(voce)))
      .when(cambi.length > 0, (el) => el.child(gruppo(cambi)))
      .when(altri.length > 0, (el) => el.child(gruppo(altri)));
  }
}

// Il menu del tasto destro su un progetto: sull'intestazione nella colonna (vista per progetto, 12/11/2026) e
// su una tessera di ⌘T (#6187). Nella colonna: Apri il progetto (lo stesso clic), il suo contesto e "Unisci a…".
// Sulla tessera il clic apre già una conversazione nuova: restano il contesto e "Unisci a…". Manda il comando
// alla barra e si chiude.
export function apriMenuProgetto(chiave, titoloProgetto, dove = "colonna") {
  if (!chiave) return false;
  openOverlay({ mod: "arturo", props: { parte: "menuprogetto", chiave, titolo: titoloProgetto ?? chiave, dove }, kind: "popup", width: 230 });
  return true;
}
export const apriMenuTessera = (chiave, titoloProgetto) => apriMenuProgetto(chiave, titoloProgetto, "tessera");

// Il menu di un progetto della vista Linee e dei suoi Rami (#8087), `p` di linee-logica.js. Un'area o una commessa senza una
// scheda sua non si unisce e non si elimina: cambia solo il nome che la vista mostra, e si apre se ha almeno uno slug.
export function apriMenuCentro(p) {
  const suo = p.padre ? p.slug : p.rinomina;
  openOverlay({ mod: "arturo", props: { parte: "menuprogetto", chiave: suo ?? p.slug ?? "", titolo: p.nome, dove: suo ? "linee" : "voce", k: p.k }, kind: "popup", width: 230 });
  return true;
}

// "Elimina progetto…" (22/11/2026): la memoria del progetto entra in Miscellanea (comandoElimina di progetti-logica.js).
// "Rinomina progetto…" (#6681): il dialogo di rinominaui.js, con la capacità rinomina.
export const VOCI_PROGETTO = [{ verbo: "apri", testo: "Apri il progetto" }, { verbo: "contesto", testo: "Contesto del progetto" }, { verbo: "rinomina", testo: "Rinomina progetto…" }, { verbo: "unisci", testo: "Unisci a…" }, { verbo: "elimina", testo: "Elimina progetto…" }];
export const VOCI_TESSERA = VOCI_PROGETTO.filter((v) => v.verbo !== "apri");
// Sul titolo in alto (#6967): il nome che si vede e il contesto. Il resto sta nella colonna e nelle tessere.
export const VOCI_TESTATA = [{ verbo: "titolo", testo: "Rinomina…" }, VOCI_PROGETTO[1]];
// Dalla vista Linee "Rinomina…" è il nome che si vede, e c'è il reparto della colonna.
const [APRI, CONTESTO, , UNISCI, ELIMINA] = VOCI_PROGETTO;
export const VOCI_LINEE = [APRI, CONTESTO, VOCI_TESTATA[0], { verbo: "reparto", testo: "Sposta di reparto…" }, UNISCI, ELIMINA];
export const VOCI_VOCE = [APRI, CONTESTO, { verbo: "nome", testo: "Rinomina…" }];
export const vociProgetto = (dove) => ({ tessera: VOCI_TESSERA, testata: VOCI_TESTATA, linee: VOCI_LINEE, voce: VOCI_VOCE })[dove] ?? VOCI_PROGETTO;

// Il comando di una voce: "arturo.apri-<slug>", "arturo.contesto-<slug>" o quello di comandoUnisci di progetti-logica.js,
// l'unico posto che lo scrive (instrada di comandi.js li legge). Un verbo che non conosce non manda niente.
export const comandoProgetto = (chiave, v) => {
  if (v?.verbo === "unisci") return comandoUnisci(chiave);
  if (v?.verbo === "elimina") return comandoElimina(chiave);
  if (v?.verbo === "rinomina") return comandoRinomina(chiave);
  if (v?.verbo === "titolo") return comandoTitolo(chiave);
  return ["apri", "contesto"].includes(v?.verbo) ? `arturo.${v.verbo}-${chiave}` : null;
};

export class MenuProgetto {
  init(_p, cx) {
    this.chiave = props()?.chiave ?? "";
    this.at = -1;
    this.titolo = props()?.titolo ?? this.chiave;
    // senza bin/unisci.py nell'Arturo installato "Unisci a…" non si mostra (#6217)
    this.voci = vociCon(vociProgetto(props()?.dove), shared("arturo.capacita"), this.chiave);
    // senza uno slug non c'è niente da aprire; senza reparti nella colonna non c'è dove spostare
    const d = shared("arturo.reparti"), progetto = d?.aree && d.progetti?.find((p) => p.chiave === this.chiave);
    this.voci = this.voci.filter((v) => (this.chiave || v.verbo === "nome") && (v.verbo !== "reparto" || progetto));
    this.reparti = progetto ? elencoReparti(d.aree, d.ordine).filter((r) => r.id !== repartoDi(progetto, d.aree, d.ordine)).map((r) => ({ verbo: `in-${r.id}`, testo: r.titolo, reparto: r.id })) : [];
    this.handle = cx.focus_handle();
    cx.timer.after(120, () => this.handle.focus());
  }

  chiudi() { closeOverlay(props().overlay); }

  // "Sposta di reparto…" mette i reparti al posto delle voci.
  scegli(v, cx) {
    if (v.verbo === "reparto") { this.voci = this.reparti; this.at = -1; this.titolo = `${this.titolo}: in quale reparto?`; return cx.notify(); }
    if (v.verbo === "nome") apriNomeCentro(props()?.k, this.titolo);
    const c = v.reparto ? comandoInReparto(v.reparto, this.chiave) : comandoProgetto(this.chiave, v);
    if (c) run(c);
    this.chiudi();
  }

  render() {
    const t = theme();
    return v_flex().id("menu-progetto").track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.xs).bg(t.popover)
      .on_key_down((e, cx) => tastiMenu(e, cx, { voci: this.voci, at: this.at, metti: (i) => { this.at = i; }, vai: (v) => this.scegli(v, cx), chiudi: () => this.chiudi() }))
      .child(div().px(SPAZIO.m + 2).pt(SPAZIO.s).pb(SPAZIO.xs).truncate().text_size(TESTO.etichetta).text_color(t.muted).child(this.titolo))
      .children(this.voci.map((v, i) => h_flex().id(`mp-${v.verbo}`).h(PULSANTE.piccolo).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer()
        .when(i === this.at, (el) => el.bg(t.selected))
        .hover((st) => st.bg(t.hover))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.scegli(v, cx))
        .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(v.verbo === "elimina" ? pericolo(t) : t.foreground).child(v.testo))));
  }
}
