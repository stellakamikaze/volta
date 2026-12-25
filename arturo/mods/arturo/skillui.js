// Il pannello Skill (18/12/2026): tutte le skill che si possono attivare su questa macchina, divise per categoria,
// con la descrizione, chi le fa partire e da dove vengono. Si apre dall'icona nel piede o con "arturo.skill".
// A sinistra le categorie col conto, a destra l'elenco. Un clic o le frecce aprono una riga: descrizione intera,
// quando si usa e "Copia /nome", che Invio fa da tastiera. Il pannello guarda soltanto: non accende, non spegne
// e non lancia niente. L'elenco lo legge volta_skill.py dai file di Claude Code, a ogni apertura.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input, ScrollHandle } from "gpui-base";
import { theme, props, closeOverlay, openOverlay, exec, appHome } from "herdr";
import { config } from "./dati.js";
import { tettoDi } from "./sessioni.js";
import { ICONA } from "./comuni.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { cerca, conti, righe, chi, comando, inizia } from "./skill.js";

// L'altezza delle due colonne, la larghezza del dialogo e quella delle categorie.
const ALTO = 440;
const LARGO = 820;
const CATEGORIE = 196;

// Uno solo aperto.
let aperto = null;
export function apriSkill() {
  if (aperto) closeOverlay(aperto);
  aperto = openOverlay({ mod: "arturo", props: { parte: "skill" }, kind: "dialog", width: LARGO });
}

export class Skill {
  init(_p, cx) {
    this.skill = null;       // null mentre legge
    this.categorie = [];
    this.errore = null;
    this.filtro = "";
    this.categoria = null;   // null: tutte
    this.at = -1;            // la riga aperta; -1 nessuna
    this.copiata = null;
    this.scroll = ScrollHandle.new();
    this.input = InputState.new({ placeholder: "Cerca una skill: email, slide, riunione…" });
    this.input.on("change", (_e, cx) => { this.filtro = this.input.value(); this.categoria = null; this.daCapo(); cx.notify(); });
    this.input.on("submit", (_e, cx) => this.copia(this.scelta(), cx));
    this.input.focus();
    cx.timer.after(300, () => this.input.focus());
    this.handle = cx.focus_handle();
    cx.spawn(async (cx) => {
      try {
        const py = (await config()).python;
        const r = await exec(py, [`${appHome()}/mods/arturo/volta_skill.py`], { timeout: tettoDi("skill") });
        if (r.code !== 0) throw new Error(String(r.stderr ?? "").trim().split("\n").pop() || `uscita ${r.code}`);
        const d = JSON.parse(r.stdout);
        this.categorie = d.categorie;
        this.skill = d.skill;
      } catch (e) {
        this.errore = `Non riesco a leggere le skill. Chiudi e riapri il pannello. ${String(e?.message ?? e).slice(0, 160)}`;
      }
      cx.notify();
    });
  }

  chiudi() { closeOverlay(props().overlay); }

  daCapo() {
    this.at = -1;
    this.copiata = null;
    this.scroll.scroll_to_item(0);
  }

  elenco() { return righe(this.categorie, cerca(this.skill, this.filtro), this.categoria); }

  scelta() { return this.elenco().find((r) => r.tipo === "skill" && r.i === this.at)?.s ?? null; }

  copia(s, cx) {
    const c = comando(s);
    if (!c) return;
    cx.write_to_clipboard(`${c} `);
    this.copiata = s.nome;
    cx.notify();
  }

  render() {
    const t = theme();
    const trovate = cerca(this.skill, this.filtro);
    const l = righe(this.categorie, trovate, this.categoria);
    const voci = l.filter((r) => r.tipo === "skill");
    // qui e non nel tasto, come nel Direttore: la riga si cerca nell'elenco che si sta per disegnare
    if (this.segui && voci[this.at]) { this.segui = false; this.scroll.scroll_to_item(voci[this.at].posto); }
    const ferma = (el) => el.on_mouse_down("left", (_e, cx) => cx.stop_propagation());

    const categoria = (id, nome, n, quale) => ferma(h_flex().id(id)).h(PULSANTE.piccolo).px(SPAZIO.m).gap(SPAZIO.m).items_center().flex_none()
      .rounded(RAGGIO.controllo).cursor_pointer()
      .when(this.categoria === quale, (el) => el.bg(t.selected)).hover((s) => s.bg(t.hover))
      .on_click((_e, cx) => { this.categoria = quale; this.daCapo(); cx.notify(); })
      .child(div().flex_1().min_w(0).truncate().text_size(TESTO.etichetta).text_color(n ? t.foreground : t.dim).child(nome))
      .child(div().flex_none().text_size(TESTO.nota).text_color(t.dim).child(String(n)));

    const paragrafo = (titolo, testo) => v_flex().gap(SPAZIO.xs)
      .child(div().text_size(TESTO.nota).font_semibold().text_color(t.dim).child(titolo))
      .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(testo));

    const dettaglio = (s) => v_flex().gap(SPAZIO.m).pt(SPAZIO.s)
      .when(!inizia(s), (el) => el.child(paragrafo("Descrizione originale", s.descrizione)))
      .when(Boolean(s.quando), (el) => el.child(paragrafo("Quando si usa", s.quando)))
      .when(Boolean(s.argomenti), (el) => el.child(paragrafo("Cosa scrivere dopo il nome", s.argomenti)))
      .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(chi(s).lungo))
      .when(Boolean(comando(s)), (el) => el.child(h_flex()
        .child(ferma(h_flex().id(`sk-copia-${s.nome}`)).h(PULSANTE.piccolo).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo).cursor_pointer()
          .border_1().border_color(t.border).text_size(TESTO.etichetta).text_color(t.foreground).hover((x) => x.bg(t.hover))
          .on_click((_e, cx) => { cx.stop_propagation(); this.copia(s, cx); })
          .child(this.copiata === s.nome ? "Copiato: incollalo in una sessione" : `Copia ${comando(s)}`))));

    const riga = ({ s, i }) => {
      const aperta = i === this.at;
      return ferma(v_flex().id(`sk-${s.nome}`)).flex_none().px(SPAZIO.l).py(SPAZIO.m).gap(SPAZIO.xs).rounded(RAGGIO.riga).cursor_pointer()
        .when(aperta, (el) => el.bg(t.selected)).when(!aperta, (el) => el.hover((x) => x.bg(t.hover)))
        .on_click((_e, cx) => { this.at = aperta ? -1 : i; this.copiata = null; cx.notify(); })
        .child(h_flex().gap(SPAZIO.m).items_center()
          .child(div().flex_1().min_w(0).truncate().text_size(TESTO.riga).text_color(t.foreground).child(comando(s) ?? s.nome))
          .child(div().flex_none().text_size(TESTO.nota).text_color(t.dim).child([chi(s).corto, s.da].filter(Boolean).join(" · "))))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(aperta && inizia(s) ? s.descrizione : s.breve))
        .when(aperta, (el) => el.child(dettaglio(s)));
    };

    const titolo = (r) => div().flex_none().px(SPAZIO.l).pt(SPAZIO.m).pb(SPAZIO.s).font_family("Arturo Archivo").text_size(TESTO.corpo)
      .text_color(t.foreground).child(r.categoria);

    const messaggio = (testo, colore = t.muted) => div().px(SPAZIO.l).py(SPAZIO.m).whitespace_normal().text_size(TESTO.corpo).text_color(colore).child(testo);
    const corpo = this.errore ? messaggio(this.errore, t.blocked)
      : this.skill === null ? messaggio("Leggo le skill…")
      : !voci.length ? messaggio(this.categoria && trovate.length
        ? `Niente in ${this.categoria}. Nelle altre categorie: ${trovate.length}.` : "Nessuna skill con queste parole. Prova con una parola sola.")
      : v_flex().id("sk-elenco").size_full().overflow_y_scroll().track_scroll(this.scroll).children(l.map((r) => (r.tipo === "titolo" ? titolo(r) : riga(r))));

    const sotto = this.skill === null ? "Le skill su questo computer."
      : `${this.skill.length} skill su questo computer. Scrivi il comando in una sessione, oppure chiedi la cosa a parole tue: la skill giusta parte da sola, tranne quelle segnate "solo tu".`;

    return v_flex().id("skill").track_focus(this.handle).w_full().p(SPAZIO.xxl).gap(SPAZIO.l).bg(t.popover)
      .on_key_down((e, cx) => {
        if (e.key === "escape") return this.chiudi();
        if ((e.key !== "down" && e.key !== "up") || !voci.length) return;
        cx.stop_propagation();
        this.at = e.key === "down" ? (this.at + 1) % voci.length : this.at < 0 ? voci.length - 1 : (this.at + voci.length - 1) % voci.length;
        this.copiata = null;
        this.segui = true;
        cx.notify();
      })
      .child(v_flex().gap(SPAZIO.s)
        .child(div().font_family("Arturo Archivo").text_size(TESTO.titolo).text_color(t.foreground).child("Skill"))
        .child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(sotto)))
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
        .child(svg(ICONA("search")).size(ICONA_MISURA.grande).text_color(t.muted))
        .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))
      .child(h_flex().h(ALTO).gap(SPAZIO.l).items_start()
        .child(v_flex().id("sk-categorie").w(CATEGORIE).flex_none().gap(SPAZIO.xs)
          .when(this.skill !== null, (el) => el
            .child(categoria("sk-cat-tutte", "Tutte", trovate.length, null))
            .children(conti(this.categorie, this.skill, trovate).map((c, i) => categoria(`sk-cat-${i}`, c.categoria, c.n, c.categoria)))))
        .child(div().flex_1().min_w(0).h_full().child(corpo)))
      .child(div().text_size(TESTO.etichetta).text_color(t.dim).child("↑↓ apre una skill · Invio copia il comando · Esc chiude"));
  }
}
