// Pezzi d'interfaccia comuni alle parti.

import { div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { theme, props, openOverlay, closeOverlay, window, exec, shared, setShared, notify, run, settings, appHome, readTextFile, writeTextFile, layout } from "herdr";
import * as herdr from "herdr";
import { cartellaNota, SCATTA } from "./nota.js";
import { ARTURO_APPESO, casaClaude, config } from "./config.js";
import { altreMacchine, dove } from "./terminali.js";
import { annota, registra } from "./registro.js";
import { nomeMacchina } from "./dati.js";
import { inNascita } from "./aperture.js";
import { SPAZIO, RAGGIO, TESTO, PULSANTE, ICONA_MISURA, PALLINO } from "./misure.js";
import { MODI, rigaMod, statoUso, inMuto, conMuto, conOpzione, sceltaAccanto, conMisura, misuraAccanto } from "./sessioni.js";
import { tettoDi } from "./tetti.js";

export const ICONA = (nome) => `mods/workspace-chrome/${nome}.svg`;

// I tasti come li scrivono i testi: sui Mac quelli di keys.json, altrove quelli di keys-ctrl.json e di
// Herdr (Alt+↓ per la sessione che aspetta), perché su Windows ⌘ sarebbe il tasto Windows.
export function tasti() {
  return window()?.platform === "macos"
    ? { apri: "⌘K", giro: "⌘↓ ⌘↑", prossima: "⌘⇧↓", impostazioni: "⌘,", nota: "⌘⇧N", elenco: "⌘⇧E", tessere: "⌘T", coda: "⌘J", checklist: "⌘⇧S", compito: "⌘N", apriCompito: "⌘Invio", muto: "⌘⇧M", annulla: "⌘Z" }
    : { apri: "Ctrl+Shift+A", giro: "Ctrl+↓ Ctrl+↑", prossima: "Alt+↓", impostazioni: "Ctrl+,", nota: "Ctrl+Shift+M", elenco: "Ctrl+Shift+I", tessere: "Ctrl+T", coda: "Ctrl+Shift+J", checklist: "Ctrl+Shift+S", compito: "Ctrl+Shift+N", apriCompito: "Ctrl+Invio", muto: "Ctrl+Alt+M", annulla: "Ctrl+Alt+Z" };
}

// I tasti di un menu (lotto 10 della revisione del 12/12/2026): le frecce girano fra `voci`, Invio fa quella
// scelta, Esc chiude. `voci` sono solo quelle che si possono scegliere, nell'ordine disegnato. `at` parte da -1,
// così Invio appena aperto non chiude e non elimina niente. Un Invio tenuto premuto vale una volta sola: in
// Sposta su… il secondo è la conferma. Il tasto si ferma prima del gesto: un overlay chiuso ferma il suo codice.
export function tastiMenu(e, cx, { voci, at, metti, vai, chiudi }) {
  const n = voci.length;
  if (e.key === "escape") { cx.stop_propagation(); return chiudi(); }
  if (e.key === "enter") {
    cx.stop_propagation();
    if (!e.is_held && voci[at]) vai(voci[at]);
    return;
  }
  if (!n || (e.key !== "down" && e.key !== "up")) return;
  cx.stop_propagation();
  metti(e.key === "down" ? (at + 1) % n : at < 0 ? n - 1 : (at + n - 1) % n);
  cx.notify();
}

// Una lettura non riuscita, uguale in ogni pannello: la frase e Riprova. `id` è quello del pulsante. Arturo che non
// risponde ha già una frase sua, che dice cosa guardare: con quell'`errore` vale quella.
export const nonLetto = (t, id, frase, riprova, errore = null) => v_flex().gap(SPAZIO.m).items_start()
  .child(div().whitespace_normal().text_size(TESTO.corpo).text_color(t.muted).child(errore === ARTURO_APPESO ? errore : frase))
  .child(pulsante(id, null, "Riprova", riprova, false, "piccolo"));

// Il colore di un comando che toglie o chiude: Elimina, Scarta, Chiudi e il loro "Sì, elimina". È il rosso della palette
// del tema (ansi 1), non `blocked`, che dice "ti aspetta" (#6929).
export const pericolo = (t) => t.ansi1 ?? t.blocked;

// I colori del segno di una nota aperta, uguali sul velo, nell'elenco e nella barra di stato: l'arancio di chi aspetta
// qualcuno, col numero nel colore dello sfondo (#5517). Prima erano due colori scritti, che col tema chiaro restavano.
export const segnoNota = (t) => ({ fondo: t.blocked, testo: t.background });

// Un pallino di stato disegnato, non un carattere.
export const punto = (colore, d = 8) => div().size(d).flex_none().rounded_full().bg(colore);

// Il movimento della finestra (#5410): acceso salvo l'interruttore di Impostazioni (shared arturo.movimento,
// false = spento) o "Riduci movimento" del sistema (shared arturo.movimento.ridotto, lo legge volta.js).
// Transizioni e molle seguono già da sole "Riduci movimento"; loop e rotazioni no, per questo serve qui.
export const movimento = () => shared("arturo.movimento") !== false && shared("arturo.movimento.ridotto") !== true;

// Quale segno ha uno stato: chi lavora ha la stella ("gira"), gli altri il pallino (null). `chiave` è il
// colore del tema della frase di stato (working, blocked, …), come lo dà dettaglio(). Il 12/12/2026 sono
// usciti "pulsa", PULSA e GIRO_MS: dal 13/11/2026 (#5488) i segni sono fermi e nessuno li leggeva più.
export const motoDi = (chiave) => (chiave === "working" ? "gira" : null);

// La levetta di un interruttore: scorre in 140 ms. Il clic lo prende la riga che la contiene.
export const levetta = (t, su) => div().relative().w(30).h(18).flex_none().rounded_full().bg(su ? t.accent : t.border)
  .child(div().absolute().top(2).left(su ? 14 : 2).size(14).rounded_full().bg(su ? t.accent_foreground : t.muted)
    .transition("left", { duration: 140, easing: "ease-out" }));

// L'interruttore: `acceso` true o false lo mette, null lo gira. Lo dice con un avviso breve.
export function giraMovimento(acceso = null) {
  const v = acceso === null ? shared("arturo.movimento") === false : Boolean(acceso);
  setShared("arturo.movimento", v);
  notify({ title: v ? "Movimento acceso" : "Movimento spento", body: v ? undefined : "Le righe entrano ed escono senza dissolvenza.", level: "info", timeout: 3000 });
}

// Il muto (21/11/2026): spegne i suoni di Herdr quando una sessione ti aspetta o finisce; gli avvisi a
// schermo restano. Vive in settings.json (conMuto di sessioni.js), così vale anche per Impostazioni
// dell'app e resta dopo un riavvio. `muto` true o false lo mette, null lo gira. Scrive solo se il file non
// è cambiato nel frattempo, come la pagina di Impostazioni di Herdr: al terzo giro andato a vuoto lo dice.
export const muto = () => settings()?.sounds?.enabled === false;
// Le misure di on_size_change sono punti della finestra, quelle del disegno no: con ⌘+ si divide per l'ingrandimento (#8087).
export const scala = () => Number(settings()?.zoom) || 1;
async function cambiaPersona(cambia) {
  const file = `${appHome()}/settings.json`;
  let errore = null, rotto = false;
  for (let giro = 0; giro < 3; giro++) {
    let prima, persona;
    try {
      prima = await readTextFile(file);
      persona = prima ? JSON.parse(prima) : {};
    } catch (e) {
      errore = e;
      rotto = e instanceof SyntaxError;
      break;
    }
    if (!persona || typeof persona !== "object" || Array.isArray(persona)) { errore = "settings.json non è un oggetto"; rotto = true; break; }
    const dopo = cambia(persona);
    try {
      await writeTextFile(file, JSON.stringify(dopo, null, 2) + "\n", prima ?? null);
      return { dopo };
    } catch (e) {
      errore = e;
    }
  }
  annota("impostazioni", errore);
  // un file rotto non si sistema riprovando
  return rotto ? { errore: "Il file settings.json di Volta ha un errore: chiedi in una sessione di correggerlo.", rotto }
    : { errore: "Le impostazioni non si sono salvate: riprova." };
}
export async function giraMuto(v = null) {
  const { dopo, errore, rotto } = await cambiaPersona((persona) => conMuto(persona, v));
  if (errore) {
    notify({ title: "Non ho cambiato il muto", level: "error",
      ...(rotto ? { body: errore } : { body: "Le impostazioni non si sono salvate. Clicca per riprovare.", action: { name: `arturo.muto-${v ?? !muto() ? "acceso" : "spento"}` } }) });
    return null;
  }
  const zitto = inMuto(dopo);
  notify({ title: zitto ? "Volta in muto" : "Suoni accesi", body: zitto ? "Niente suoni quando una sessione ti aspetta o finisce." : undefined, level: "info", timeout: 3000 });
  return zitto;
}

// Il carattere e la grandezza del testo delle sessioni (11/12/2026): le opzioni "carattere" e "grandezza"
// del layout. Le stesse voci stanno anche in Impostazioni dell'app, Look. Ogni scelta va nel registro d'uso.
export async function scegliOpzione(chiave, valore) {
  const { errore } = await cambiaPersona((persona) => conOpzione(persona, shared("layout") || "arturo", chiave, valore));
  if (errore) { notify({ title: "Non ho cambiato il carattere", body: errore, level: "error" }); return false; }
  registra("carattere", { [chiave]: valore });
  return true;
}
// L'interlinea e il contrasto minimo (MISURE di sessioni.js).
export async function scegliMisura(chiave, valore) {
  const { errore } = await cambiaPersona((persona) => conMisura(persona, chiave, valore));
  if (errore) { notify({ title: "Non ho cambiato il testo delle sessioni", body: errore, level: "error" }); return false; }
  registra("carattere", { [chiave]: valore });
  return true;
}

// Il menu di "Impostazioni" nel piede: è un popup, cioè un'altra copia del mod (parte "impostazioni").
export function apriImpostazioni() {
  openOverlay({ mod: "arturo", props: { parte: "impostazioni" }, kind: "popup", width: 284 });
}

// Il menu: gli interruttori del movimento e del muto, disegnati (la levetta scorre in 140 ms), poi le
// impostazioni dell'app. Il popup scrive lo shared o settings.json e si chiude solo per le impostazioni dell'app.
export class Impostazioni {
  init(_p, cx) {
    this.handle = cx.focus_handle();
    cx.timer.after(120, () => this.handle.focus());
  }
  chiudi() { closeOverlay(props().overlay); }
  // Carattere e grandezza delle sessioni. Un clic su Carattere apre l'elenco, ogni nome scritto col suo
  // carattere; la grandezza va su e giù con due pulsanti. Con un layout senza queste opzioni non si vedono.
  carattere(t, voce) {
    const { carattere, grandezza } = layout()?.options ?? {};
    // Un'app vecchia (0.1.18) non ha layoutOptions: importarla per nome fa bocciare tutto il mod.
    if (!carattere || !grandezza || !herdr.layoutOptions) return [];
    const scelte = { ...herdr.layoutOptions(), ...this.scelte };
    const scegli = (chiave, valore) => (_e, cx) => {
      if (!valore) return;
      const prima = scelte[chiave];
      this.scelte = { ...this.scelte, [chiave]: valore };
      cx.notify();
      cx.spawn(async (cx) => { if (!(await scegliOpzione(chiave, valore))) { this.scelte = { ...this.scelte, [chiave]: prima }; cx.notify(); } });
    };
    const nome = (carattere.choices.find((c) => c.value === scelte.carattere) ?? carattere.choices[0]).label;
    const passo = (id, segno, dice, valore) => this.passo(t, id, segno, dice, valore, scegli("grandezza", valore));
    return [
      voce("imp-carattere").py(SPAZIO.m).items_center()
        .on_click((_e, cx) => { this.elenco = !this.elenco; cx.notify(); })
        .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child("Carattere"))
        .child(div().font_family(nome).text_size(TESTO.etichetta).text_color(t.muted).child(`${nome} ${this.elenco ? "▴" : "▾"}`)),
      ...(this.elenco ? carattere.choices : []).map((c) => voce(`imp-carattere-${c.value}`).h(PULSANTE.piccolo).items_center()
        .on_click(scegli("carattere", c.value))
        .child(div().flex_1().font_family(c.label).text_size(TESTO.corpo).text_color(t.foreground).child(c.label))
        .when(c.value === scelte.carattere, (el) => el.child(div().text_size(TESTO.etichetta).text_color(t.accent).child("✓")))),
      h_flex().id("imp-grandezza").px(SPAZIO.m + 2).py(SPAZIO.m).gap(SPAZIO.m).items_center()
        .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child("Grandezza"))
        .child(passo("imp-grandezza-meno", "−", "Testo più piccolo", sceltaAccanto(grandezza, scelte.grandezza, -1)))
        .child(div().w(48).text_center().text_size(TESTO.corpo).text_color(t.foreground).child(String(scelte.grandezza)))
        .child(passo("imp-grandezza-piu", "+", "Testo più grande", sceltaAccanto(grandezza, scelte.grandezza, 1))),
    ];
  }
  // Un pulsante − o +, spento senza un valore da mettere.
  passo(t, id, segno, dice, valore, premi) {
    return div().id(id).w(PULSANTE.fitto).h(PULSANTE.fitto).flex().items_center().justify_center()
      .rounded(RAGGIO.controllo).border_1().border_color(t.border).text_size(TESTO.corpo).text_color(valore ? t.foreground : t.dim)
      .tooltip(dice).accessibility_label(dice)
      .when(Boolean(valore), (el) => el.cursor_pointer().hover((st) => st.bg(t.hover)).on_click(premi))
      .child(segno);
  }
  // Interlinea e contrasto delle sessioni. Herdr rilegge settings.json da sé, poco dopo: il menu mostra subito
  // ciò che ha scritto.
  misure(t) {
    const riga = (id, titolo, chiave, meno, piu, scrivi) => {
      const adesso = this.scelte?.[chiave] ?? settings()?.[chiave];
      if (!Number.isFinite(adesso)) return null;
      const premi = (valore) => (_e, cx) => {
        this.scelte = { ...this.scelte, [chiave]: valore };
        cx.notify();
        cx.spawn(async (cx) => { if (!(await scegliMisura(chiave, valore))) { this.scelte = { ...this.scelte, [chiave]: adesso }; cx.notify(); } });
      };
      const giu = misuraAccanto(chiave, adesso, -1), su = misuraAccanto(chiave, adesso, 1);
      return h_flex().id(id).px(SPAZIO.m + 2).py(SPAZIO.m).gap(SPAZIO.m).items_center()
        .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child(titolo))
        .child(this.passo(t, `${id}-meno`, "−", meno, giu, premi(giu)))
        .child(div().w(48).text_center().text_size(TESTO.corpo).text_color(t.foreground).child(scrivi(adesso)))
        .child(this.passo(t, `${id}-piu`, "+", piu, su, premi(su)));
    };
    const numero = (v) => String(Math.round(v * 10) / 10).replace(".", ",");
    return [
      riga("imp-interlinea", "Interlinea", "terminal_line_height", "Righe più vicine", "Righe più distanti", numero),
      riga("imp-contrasto", "Contrasto", "minimum_contrast", "Meno contrasto", "Più contrasto", (v) => (v <= 1 ? "Spento" : numero(v))),
    ].filter(Boolean);
  }
  render() {
    const t = theme();
    const acceso = shared("arturo.movimento") !== false;
    const ridotto = shared("arturo.movimento.ridotto") === true;
    const zitto = this.muto ?? muto();
    const voce = (id) => h_flex().id(id).px(SPAZIO.m + 2).gap(SPAZIO.m + 2).rounded(RAGGIO.controllo).cursor_pointer().hover((st) => st.bg(t.hover))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation());
    return v_flex().id("impostazioni-menu").track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.s).bg(t.popover)
      .on_key_down((e, cx) => { if (e.key === "escape") { this.chiudi(); cx.stop_propagation(); } })
      .child(voce("imp-movimento").py(SPAZIO.m).items_center()
        .on_click(() => giraMovimento())
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
          .child(div().text_size(TESTO.corpo).text_color(t.foreground).child("Movimento"))
          .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
            .child(ridotto ? "Spento da Riduci movimento del sistema." : acceso ? "Le righe entrano ed escono in dissolvenza." : "Righe senza dissolvenza.")))
        .child(levetta(t, acceso)))
      // Il muto: la levetta accesa vuol dire muto, come "Non disturbare" del sistema.
      .child(voce("imp-muto").py(SPAZIO.m).items_center()
        // Herdr rilegge settings.json da sé, poco dopo: il menu mostra subito ciò che ha scritto.
        .on_click((_e, cx) => cx.spawn(async (cx) => { const v = await giraMuto(); if (v !== null) this.muto = v; cx.notify(); }))
        .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
          .child(h_flex().gap(SPAZIO.m).items_center()
            .child(div().text_size(TESTO.corpo).text_color(t.foreground).child("Muto"))
            .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(tasti().muto)))
          .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
            .child(zitto ? "Niente suoni: gli avvisi restano a schermo." : "Un suono quando una sessione ti aspetta o finisce.")))
        .child(levetta(t, zitto)))
      .children(this.carattere(t, voce))
      .children(this.misure(t))
      .child(div().h(1).mx(SPAZIO.s + 2).bg(t.border))
      // L'elenco per progetto o per macchina: una preferenza, dal 22/12/2026 qui e non più in cima alla colonna.
      .child(h_flex().id("imp-elenco").px(SPAZIO.m + 2).py(SPAZIO.s + 2).gap(SPAZIO.m).items_center()
        .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child("Sessioni"))
        .child(h_flex().h(PULSANTE.piccolo).p(SPAZIO.xs).gap(SPAZIO.xs).rounded(RAGGIO.riga).border_1().border_color(t.border)
          .children(["progetto", "macchina"].map((k) => {
            const scelto = (shared("arturo.volta.gruppi") === "macchina" ? "macchina" : "progetto") === k;
            return h_flex().id(`volta-${k}`).h_full().px(SPAZIO.m).items_center().rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta)
              .text_color(scelto ? t.foreground : t.muted).when(scelto, (el) => el.bg(t.selected)).when(!scelto, (el) => el.hover((st) => st.bg(t.hover)))
              .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
              // per macchina i reparti non ci sono: si passa alla vista Sessioni, o il clic non cambierebbe niente (#7957)
              .on_click((_e, cx) => { setShared("arturo.volta.gruppi", k); if (k === "macchina") setShared("arturo.volta.vista", "sessioni"); cx.notify(); })
              .child(MODI[k]);
          }))))
      .when(vociMacchina().length > 1, (el) => el
        .child(voce("imp-dove").h(PULSANTE.piccolo).items_center()
          .on_click(() => { apriSceltaMacchina(); this.chiudi(); })
          .child(div().flex_none().text_size(TESTO.corpo).text_color(t.foreground).child("Nasce su"))
          .child(div().flex_1().min_w(0).truncate().text_right().text_size(TESTO.etichetta).text_color(t.muted).child(vociMacchina().find((m) => m.host === dove())?.macchina ?? "questa macchina")))
        .child(voce("imp-sposta-tutto").h(PULSANTE.piccolo).items_center()
          .on_click(() => { run("arturo.volta-spostatutto"); this.chiudi(); })
          .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child("Sposta tutto su…"))))
      // Le macchine le aggiunge il dialogo di Herdr (#5591): Volta legge le stesse con `hc machine ls`.
      .child(voce("imp-macchina").h(PULSANTE.piccolo).items_center()
        .on_click(() => { apriAggiungiMacchina(); this.chiudi(); })
        .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child("Aggiungi una macchina")))
      // usoui.js importa questo file: il dialogo si apre col comando, che passa dalla barra.
      .child(voce("imp-dati").h(PULSANTE.piccolo).items_center()
        .on_click(() => { run("arturo.dati-uso"); this.chiudi(); })
        .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child("Dati d'uso"))
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(statoUso(shared("arturo.uso")))))
      .child(voce("imp-app").h(PULSANTE.piccolo).items_center()
        .on_click(() => { run("app.settings"); this.chiudi(); })
        .child(div().flex_1().text_size(TESTO.corpo).text_color(t.foreground).child("Impostazioni dell'app"))
        .child(div().text_size(TESTO.etichetta).text_color(t.dim).child(tasti().impostazioni)))
      // La versione del mod sta qui dal 13/11 (#5371): il piede è una fila di icone e non ha più la riga.
      // In rosso se il controllo è fermo o un aggiornamento di Arturo è bloccato, col motivo sotto.
      .when(Boolean(rigaMod(shared("arturo.mod"))), (el) => {
        const r = rigaMod(shared("arturo.mod"));
        return el.child(v_flex().id("imp-versione").px(SPAZIO.m + 2).pt(SPAZIO.s).pb(SPAZIO.xs).gap(SPAZIO.xs)
          .child(div().text_size(TESTO.nota).text_color(r.avviso ? t.blocked : t.dim).child(r.testo))
          .when(Boolean(r.avviso), (e) => e.child(div().whitespace_normal().text_size(TESTO.nota).text_color(t.muted).child(r.avviso))));
      });
  }
}

// Il segnale sull'icona di Impostazioni: rosso per un avviso del mod, accento per una versione dell'app pronta.
export function segnaleImpostazioni(app = false) {
  if (rigaMod(shared("arturo.mod"))?.avviso) return "blocked";
  return app ? "accent" : null;
}
// Segni fermi (13/11/2026, #5488): ogni segno che girava o pulsava faceva ridisegnare tutta la
// finestra 30 volte al secondo, il 35% di un processore contro il 4% (misura del 12/11). Chi lavora ha la
// stella, gli altri il pallino; il colore dice lo stato. `moto` resta per chi chiama: "gira" = la stella.
export function segno(colore, moto = null, d = 8) {
  if (moto !== "gira") return punto(colore, d);
  return div().size(d).flex_none().flex().items_center().justify_center()
    .child(svg("mods/arturo/stella-lavora.svg").size(d + 4).flex_none().text_color(colore));
}

// Un pulsante con icona e testo, in due misure (misure.js): `grande` per le azioni della colonna,
// `piccolo` dentro una riga o un pannello. `forte`: il pulsante principale, col fondo dell'accento.
export function pulsante(id, icona, testo, azione, forte = false, misura = "grande") {
  const t = theme();
  const grande = misura !== "piccolo";
  return h_flex().id(id).h(PULSANTE[grande ? "grande" : "piccolo"]).px(grande ? SPAZIO.l : SPAZIO.m + 2).gap(grande ? SPAZIO.m : SPAZIO.s + 2)
    .items_center().rounded(grande ? RAGGIO.riga : RAGGIO.controllo).cursor_pointer()
    .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
    .when(forte, (el) => el.bg(t.accent).text_color(t.accent_foreground).font_semibold().hover((s) => s.opacity(0.9)))
    .when(!forte, (el) => el.border_1().border_color(t.border).text_color(t.foreground).hover((s) => s.bg(t.hover)))
    .on_click(azione)
    // senza icona (icona null) resta il solo testo: Lavoraci e Altro nelle righe di Da fare
    .when(Boolean(icona), (el) => el.child(svg(ICONA(icona)).size(grande ? ICONA_MISURA.grande : ICONA_MISURA.piccola)))
    .child(div().text_size(grande ? TESTO.corpo : TESTO.etichetta).child(testo));
}

// I pulsanti di un dialogo dalla tastiera (#7889, 26/12/2026): Tab e Maiusc+Tab girano fra quelli accesi, nell'ordine
// disegnato, e Invio preme quello col contorno. Tab lo prende prima la radice di Herdr: per questo serve una
// regola col contesto della parte. Quella dentro Input passa davanti al Tab del kit, che in un campo a una riga oggi lascia
// passare il tasto (S8, 26/12/2026). La parte tiene `pulsanti` ([{ id, azione }], riscritto a
// ogni disegno) e `acceso` (l'id di quello col contorno, o null).
export const tastiPulsanti = (contesto) => [contesto, `${contesto} > Input`].flatMap((context) =>
  [{ keystroke: "tab", action: "pulsanti.avanti", context }, { keystroke: "shift-tab", action: "pulsanti.indietro", context }]);
export function giraPulsanti(d, verso) {
  const ids = d.pulsanti.map((x) => x.id), i = ids.indexOf(d.acceso);
  d.acceso = ids.length ? ids[i < 0 ? (verso > 0 ? 0 : ids.length - 1) : (i + verso + ids.length) % ids.length] : null;
}
// All'inizio di ogni disegno di un dialogo a passi: a un passo nuovo si accende il suo pulsante di partenza.
export function passoPulsanti(d, partenza) {
  d.pulsanti = [];
  if (d.passo === d.passoVisto) return;
  d.passoVisto = d.passo;
  d.visto = Date.now();
  d.acceso = partenza[d.passo] ?? null;
}
// L'Invio che ha portato a un passo arriva anche al passo nuovo, perché il campo lo lascia passare: per questi ms, e
// finché il tasto resta giù, non preme niente. Così due Invio di fila non danno un sì.
export const PAUSA_INVIO = 300;
export function premiAcceso(d, e, cx) {
  const p = d.pulsanti.find((x) => x.id === d.acceso);
  if (p && !e.is_held && Date.now() - d.visto >= PAUSA_INVIO) p.azione(cx);
}
// Il contorno sta staccato dal pulsante: su quello forte, che ha lo stesso colore, attaccato non si vedrebbe. Spento
// tiene il suo posto col colore del fondo, così i pulsanti non si spostano.
export const contorno = (t, id, acceso, fondo, el) => div().flex_none().p(SPAZIO.xs).rounded(RAGGIO.riga + SPAZIO.s).border_2().border_color(acceso ? t.ring : fondo)
  .when(acceso, (x) => x.id(`acceso-${id}`)).child(el);

// I gesti di una riga (22/12/2026): compaiono sotto il puntatore, sopra la riga, in un riquadro solo. Tre pulsanti
// col bordo, uno accanto all'altro sopra il testo, non si distinguevano dal titolo né fra loro.
export const capsula = (t, id) => h_flex().id(id).absolute().p(SPAZIO.xs).gap(SPAZIO.xs).items_center()
  .rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.popover);

// Un gesto dentro la capsula: solo testo, senza bordo. `tinta`: il colore del testo, `muted` se manca.
export const gesto = (t, id, testo, azione, tinta = null) => h_flex().id(id).flex_none().h(PULSANTE.fitto).px(SPAZIO.m).items_center()
  .rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta).text_color(tinta ?? t.muted)
  .hover((s) => (tinta ? s.bg(t.hover) : s.bg(t.hover).text_color(t.foreground)))
  .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
  .on_click(azione)
  .child(testo);

// Un pulsante di sola icona, quadrato, col nome nel suggerimento e per la lettura a voce. `forte` come
// sopra; `segnale` è un pallino nell'angolo (un colore del tema), `numero` un conto accanto all'icona.
export function pulsanteIcona(id, icona, testo, azione, { forte = false, misura = "grande", segnale = null, numero = 0 } = {}) {
  const t = theme();
  const lato = PULSANTE[misura === "piccolo" ? "piccolo" : "grande"];
  const conto = numero > 0 ? String(numero) : null;
  return h_flex().id(id).relative().h(lato).min_w(lato).px(conto ? SPAZIO.m : 0).gap(SPAZIO.s + 2).flex_none()
    .justify_center().items_center().rounded(RAGGIO.riga).cursor_pointer()
    .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
    .when(forte, (el) => el.bg(t.accent).text_color(t.accent_foreground).hover((s) => s.opacity(0.9)))
    .when(!forte, (el) => el.text_color(t.muted).hover((s) => s.bg(t.hover).text_color(t.foreground)))
    .on_click(azione)
    .tooltip(testo)
    .accessibility_label(testo)
    .child(svg(icona.includes("/") ? icona : ICONA(icona)).size(ICONA_MISURA.grande))
    .when(Boolean(conto), (el) => el.child(div().text_size(TESTO.nota).text_color(t.accent).child(conto)))
    .when(Boolean(segnale), (el) => el.child(div().absolute().top(SPAZIO.s).right(SPAZIO.s).size(PALLINO).rounded_full().bg(colore(t, segnale))));
}

export const colore = (t, nome) => t[nome] ?? nome;

// "Nasce su": la macchina dove nascono Nuova richiesta e Apri un progetto (#5172 passo 4), nella barra,
// nella testata e nella finestra Apri. Una pastiglia sola, che dice la macchina scelta e apre il
// selettore (SceltaMacchina): la fila con una voce per macchina occupava due righe (#5368). Niente
// pastiglia se Volta non conosce altre macchine con Claude. Durante una nascita dice dove sta nascendo.
export const vociMacchina = () => [{ host: "qui", macchina: "questa macchina", giu: false }, ...altreMacchine()];

export function nasceSu(t) {
  const voci = vociMacchina();
  if (voci.length < 2) return null;
  const d = dove();
  // le nascite sono una per macchina (#5586): con più di una, la riga dice quella della macchina scelta
  const nascita = inNascita(d) ? d : inNascita();
  const scelta = voci.find((m) => m.host === d) ?? voci[0];
  return h_flex().child(h_flex().id("dove-scelta").h(PULSANTE.piccolo).px(SPAZIO.m).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta)
    .border_1().border_color(t.border).hover((s) => s.bg(t.hover))
    .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
    .on_click(() => apriSceltaMacchina())
    .child(div().id("dove-etichetta").text_color(nascita ? t.working : t.dim).child(nascita ? `Nasce su ${nomeMacchina(nascita)}…` : "Nasce su"))
    .when(!nascita, (el) => el.child(div().truncate().text_color(scelta.giu ? t.dim : t.foreground).child(scelta.macchina)))
    .child(svg(ICONA("chevron-down")).size(ICONA_MISURA.piccola).text_color(t.muted)));
}

// Nella colonna la pastiglia c'è solo quando dice qualcosa (22/12/2026): le richieste nascono su un'altra macchina, o
// una sta nascendo. La scelta si cambia da Impostazioni.
export const nasceAltrove = () => dove() !== "qui" || Boolean(inNascita());

// Il selettore di "Nasce su": un popup al puntatore, come il menu di una sessione (menusessione.js).
export function apriSceltaMacchina() {
  setShared(SOPRA, true);
  openOverlay({ mod: "arturo", props: { parte: "macchina" }, kind: "popup", width: 230 });
}

// Il popup è un'altra copia del mod: legge le macchine e la scelta dagli stessi shared della barra, scrive
// arturo.dove e si chiude. Una macchina giù resta in elenco, in grigio: la nascita dirà perché non parte.
// SOPRA dice a Nuova richiesta che ha qualcosa davanti: un clic lì non è un clic fuori (#8089). Il dialogo di Herdr che
// aggiunge una macchina non dice quando si chiude: il segno resta, e lo toglie Nuova richiesta quando la si tocca.
export const SOPRA = "arturo.macchina.sopra";
export class SceltaMacchina {
  init(_p, cx) {
    this.at = -1;
    this.handle = cx.focus_handle();
    cx.timer.after(120, () => this.handle.focus());
  }

  close() { setShared(SOPRA, this.aggiunge === true); }

  chiudi() { closeOverlay(props().overlay); }

  // Prima la scrittura, poi la chiusura: un overlay chiuso ferma il suo codice.
  scegli(host) {
    setShared("arturo.dove", host);
    this.chiudi();
  }

  aggiungi() { this.aggiunge = true; apriAggiungiMacchina(); this.chiudi(); }

  render() {
    const t = theme();
    const d = dove();
    const macchine = vociMacchina();
    const voci = [...macchine.map((m) => () => this.scegli(m.host)), () => this.aggiungi()];
    const voce = (m, i) => h_flex().id(`macchina-${m.host}`).h(PULSANTE.piccolo).px(SPAZIO.m + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.controllo).cursor_pointer()
      .when(i === this.at, (el) => el.bg(t.selected))
      .hover((st) => st.bg(t.hover))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(() => this.scegli(m.host))
      .child(div().w(14).flex_none().when(d === m.host, (el) => el.child(svg(ICONA("check")).size(ICONA_MISURA.piccola).text_color(t.accent))))
      .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(m.giu ? t.dim : t.foreground).child(m.macchina))
      .when(Boolean(m.giu), (el) => el.child(div().flex_none().text_size(TESTO.nota).text_color(t.dim).child("non risponde")));
    return v_flex().id("scelta-macchina").track_focus(this.handle).w_full().p(SPAZIO.m).gap(SPAZIO.s).bg(t.popover)
      .on_key_down((e, cx) => tastiMenu(e, cx, { voci, at: this.at, metti: (i) => { this.at = i; }, vai: (fai) => fai(), chiudi: () => this.chiudi() }))
      .child(div().px(SPAZIO.m + 2).pt(SPAZIO.s).pb(SPAZIO.xs).text_size(TESTO.etichetta).text_color(t.muted).child("Nasce su"))
      .child(v_flex().gap(SPAZIO.xs).children(macchine.map(voce)))
      .child(div().h(1).mx(SPAZIO.s + 2).bg(t.border))
      .child(h_flex().id("macchina-aggiungi").h(PULSANTE.piccolo).px(SPAZIO.m + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.controllo).cursor_pointer()
        .when(this.at === macchine.length, (el) => el.bg(t.selected))
        .hover((st) => st.bg(t.hover))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click(() => this.aggiungi())
        .child(div().w(14).flex_none().child(svg(ICONA("plus")).size(ICONA_MISURA.piccola).text_color(t.muted)))
        .child(div().flex_1().truncate().text_size(TESTO.corpo).text_color(t.foreground).child("Aggiungi una macchina")));
  }
}

// Il dialogo "Add a machine" di Herdr (mod machine-add, #5591): sceglie un host di ~/.ssh/config, lo prova
// e lo aggiunge a Herdr. Volta lo vede al giro dopo della sonda, che legge `hc machine ls`. Prima l'apertura,
// poi la chiusura del popup che la chiede: un overlay chiuso ferma il suo codice.
export function apriAggiungiMacchina() {
  run("mod.open", { name: "machine-add" });
}

// La finestra "Cerca" (⌘K e ⌘O). Herdr non sostituisce un dialogo già aperto: ⌘K premuto due volte ne
// apriva due, uno sopra l'altro. Chi la apre chiude prima quella che ha aperto lui (chiudere un id già
// chiuso con Esc non fa niente). Ogni copia del mod tiene la sua: i tasti passano tutti dalla barra.
let cercaAperta = null;
export function apriFinestra() {
  if (cercaAperta) closeOverlay(cercaAperta);
  cercaAperta = openOverlay({ mod: "arturo", props: { parte: "apri" }, kind: "dialog", width: 560 });
}

// Un clic fuori da un dialogo aperto con `modal` (#8085, #8089): Herdr non lo chiude, e il dialogo fa ciò che fa con Esc.
// Il secondo colpo di un doppio clic non conta: chiuderebbe prima di aver letto l'avviso. Il tasto destro mai.
export const clicFuori = (e) => e.button === "left" && !(e.click_count > 1);

// I dialoghi con un campo solo (Aggiungi un todo, il nome o il progetto di una sessione, il nome di un reparto, #8101):
// Esc e il clic fuori chiudono, e con qualcosa di scritto la prima volta avvisano. Chi lo usa lega TASTI_CAMPO in init,
// rimette `esci` a false a ogni battuta e mostra l'avviso quando `esci` è vero. Esc sta fra le regole perché senza lo
// prende Herdr, che chiude al primo colpo (compito.js). `menu`: il campo sta in un popup (il menu Altro di un todo, #8105), che
// Herdr chiude a ogni clic fuori anche con `modal`. Il clic arriva prima qui, e con qualcosa di scritto si ferma.
const CONTESTO_CAMPO = "DialogoCampo";
export const TASTI_CAMPO = [{ keystroke: "escape", action: "campo.esc", context: CONTESTO_CAMPO }];
export function conAvviso(el, d, scritto, menu = false) {
  const annulla = (cx) => { if (scritto() && !d.esci) { d.esci = true; cx.notify(); } else d.chiudi(); };
  return el.key_context(CONTESTO_CAMPO).on_action("campo.esc", (_e, cx) => annulla(cx))
    .on_mouse_down_out((e, cx) => {
    if (menu) { if (!scritto()) return; cx.stop_propagation(); }
    if (clicFuori(e)) annulla(cx);
  });
}
export const avvisoEsci = (fine) => `Un altro Esc o un clic fuori chiude senza ${fine}.`;

// Il dialogo del compito nuovo (⌘N, compito.js, #6186): uno solo aperto, come la ricerca.
let compitoAperto = null;
// `testo`: il compito già scritto nel campo (comando arturo.compitoscritto-<esadecimale>).
export function apriCompito(testo = "") {
  if (compitoAperto) closeOverlay(compitoAperto);
  compitoAperto = openOverlay({ mod: "arturo", props: { parte: "compito", testo }, kind: "dialog", width: 560, modal: true });
}

// ⌘⇧N: prima lo screenshot della finestra com'è, poi il velo per scegliere il punto (notaui.js). Con `apri`
// (l'id di una nota, dall'elenco) il velo si apre già sulla scheda di quella nota.
export async function apriNota(apri = null) {
  const cartella = cartellaNota(await casaClaude());
  const py = (await config()).python;
  let scatto = false;
  try {
    scatto = (await exec(py, ["-c", SCATTA, cartella], { timeout: tettoDi("scatto") })).code === 0;
  } catch { /* senza screenshot la nota parte lo stesso */ }
  openOverlay({ mod: "arturo", props: { parte: "nota", cartella, apri, scatto, py }, kind: "dialog", width: 1, height: 1, frame: "none", modal: true });
}

// ⌘⇧E, o il conteggio nella barra di stato: l'elenco delle note del progetto (noteui.js).
export function apriElenco() {
  openOverlay({ mod: "arturo", props: { parte: "note" }, kind: "dialog", width: 660, height: 0.78 });
}
