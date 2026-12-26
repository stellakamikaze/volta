// La parte "nota": il velo su tutta la finestra per lasciare a Claude una nota su un punto preciso (⌘⇧N).
// All'apertura il velo mostra le note aperte del progetto come segni numerati: un clic su un segno apre la
// nota col suo filo, e da lì chi usa la finestra risponde, la dà per risolta o la scarta. Un clic altrove sceglie il
// punto di una nota nuova: il segno nel punto, le pastiglie del tipo e il campo accanto; Invio manda, Esc
// annulla. Lo screenshot lo fa apriNota() di comuni.js prima di aprire il velo; cartella ed esito arrivano nei props.

import { div } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { theme, props, closeOverlay, notify, setShared, shared, spaces, readTextFile, writeTextFile, layout, focused, panes, hc,
  exec } from "herdr";
import { todo, gestoNota, nomeSpazio } from "./dati.js";
import { config, casaClaude } from "./config.js";
import { assistente, nomeVisto, sa } from "./sessioni.js";
import { tettoDi } from "./tetti.js";
import { segnoNota, tasti } from "./comuni.js";
import { SPAZIO, RAGGIO, TESTO, PULSANTE } from "./misure.js";
import { nota, progettoNota, evidenza, misureDaLayout, ultimeRighe, TIPI, TIPO_PREDEFINITO, etichettaTipo,
  leggiNota, noteAperte, prossimoNumero, segno, cartellaNote, LEGGI_NOTE, gestoLocale, VELO_SENZA_NOTA } from "./nota.js";

// I bottoni della scheda e i verbi di arturo note.
const VERBI = { rispondi: "rispondi", risolta: "risolvi", scarta: "scarta" };

const CAMPO = 360;
const SCHEDA = 380;
const SEGNO = 22;
// Il velo è un'ombra: scura nei due temi, perché deve spegnere la finestra che copre.
const VELO = "#05080c66";
const PARTI = ["marchio", "barra", "piede", "testata", "todo", "stato", "benvenuto"];

const misure = (finestra) => misureDaLayout(layout(),
  Object.fromEntries(PARTI.map((x) => [x, shared(`arturo.misura.${x}`) ?? null])), finestra);

// Gli elementi sotto un punto, da Volta: window.elements() dice dove sta ogni elemento con un id,
// di qualunque parte. Herdr e una Volta più vecchia non ce l'hanno: lì il velo segue le parti, come prima.
const W = globalThis.window;
const ELEMENTI = typeof W?.elements === "function" && typeof W?.track_elements === "function";
function segui(acceso) {
  if (!ELEMENTI) return;
  try { W.track_elements(acceso); } catch { /* il velo segue le parti */ }
}
function elementi(punto) {
  if (!ELEMENTI || !punto) return [];
  try { return W.elements({ x: punto.x, y: punto.y }) ?? []; } catch { return []; }
}
// Ciò che sta sotto un punto: l'elemento se la finestra lo riporta, altrimenti la parte.
const sotto = (punto, finestra) => (punto && finestra ? evidenza(punto, misure(finestra), elementi(punto)) : null);
const chiave = (ev) => (ev ? `${ev.elemento?.id ?? ""}|${ev.blocco}|${ev.rettangolo.x},${ev.rettangolo.y},${ev.rettangolo.larghezza},${ev.rettangolo.altezza}` : "");

// Su cosa è la nota: l'elemento e la parte della finestra sotto il punto e, se è la sessione, il terminale
// attivo con le sue ultime 40 righe. Senza regione (misure assenti o vecchie) restano terminale e cwd.
async function doveNota(punto, misura) {
  const ev = sotto(punto, misura);
  const dove = { blocco: ev?.blocco ?? null, parte: ev?.parte ?? null, elemento: ev?.elemento ?? null,
    terminale: null, titolo: null, cwd: null, testo_terminale: null };
  if (dove.blocco && dove.blocco !== "main") return dove;
  const f = focused();
  if (!f?.terminal) return dove;
  dove.terminale = f.terminal;
  dove.cwd = f.cwd ?? null;
  dove.titolo = panes().find((x) => x.terminal === f.terminal)?.title ?? null;
  try {
    const out = await hc(["read", f.terminal]);
    if (out?.code === 0) dove.testo_terminale = ultimeRighe(out.stdout) || null;
  } catch { /* la nota parte senza il testo */ }
  return dove;
}

// Tutte le note della cartella: [{ nota, testo }] con il testo del file com'era, che serve per riscriverlo
// solo se nessun altro (la CLI di Claude) l'ha cambiato nel frattempo. null se la lettura non riesce: chi
// conta le risposte di Claude (la barra di stato) tiene allora l'ultima lettura buona.
export async function leggiTutte(py, chi) {
  try {
    const r = await exec(py, ["-c", LEGGI_NOTE, cartellaNote(await casaClaude())], { timeout: tettoDi("riga") });
    if (r.code !== 0) return null;
    return JSON.parse(r.stdout).map(([id, testo]) => ({ nota: leggiNota(testo, id, chi), testo })).filter((x) => x.nota);
  } catch {
    return null;
  }
}

const json = (d) => JSON.stringify(d, null, 2);

export class Nota {
  init(_p, cx) {
    this.punto = null;
    this.sopra = null;      // il punto sotto il puntatore: ciò che ha sotto prende il riquadro, come in Agentation
    this.vista = "";        // la chiave di ciò che il riquadro mostra: il velo si ridisegna solo quando cambia
    this.misura = null;
    this.dim = null;        // la misura del velo, da on_size_change: serve ai segni prima di ogni clic
    this.invio = false;
    this.tipo = TIPO_PREDEFINITO;
    this.tutte = [];        // [{ nota, testo }]
    this.aperte = [];       // le note aperte o prese del progetto, coi numeri
    this.aperta = null;     // la nota della scheda aperta
    this.progetto = null;
    this.cartella = props()?.cartella ?? null;  // quella dello screenshot di apriNota()
    this.py = props()?.py ?? "python3";  // già da apriNota(): il velo si può chiudere prima di config()
    this.input = InputState.new({ placeholder: "Cosa non va, o cosa vorresti?" });
    this.input.on("submit", (_e, cx) => this.manda(cx));
    this.bozze = {};        // { id: testo }: le risposte scritte e non mandate, una per nota (#7885)
    this.risposta = InputState.new({ placeholder: "Rispondi, o scrivi perché la chiudi" });
    this.risposta.on("submit", (_e, cx) => this.azione(cx, "rispondi"));
    segui(true);
    cx.spawn(async (cx) => {
      const c = await config();
      this.py = c.python;
      this.chi = c.chi;
      const s = spaces().find((x) => x.active);
      this.progetto = progettoNota(c.note_progetto, nomeSpazio(s));
      await this.ricarica();
      // props.apri: il velo si apre già sulla scheda di quella nota (dall'elenco delle note, noteui.js).
      const apri = props().apri;
      if (apri) this.mostra(this.aperte.find((n) => n.id === apri) ?? null);
      cx.notify();
    });
  }

  async ricarica() {
    this.tutte = (await leggiTutte(this.py, this.chi)) ?? [];
    this.aperte = noteAperte(this.tutte.map((x) => x.nota), this.progetto);
    if (!this.aperta) return;
    const riletta = this.aperte.find((n) => n.id === this.aperta.id);
    if (riletta) this.aperta = riletta; else this.mostra(null);
  }

  // Apre la scheda della nota `n`, o la chiude con null. Il campo della risposta è uno solo: il testo scritto resta
  // della nota di prima e torna con lei (#7885).
  mostra(n) {
    if (this.aperta) this.bozze[this.aperta.id] = this.risposta.value();
    this.aperta = n;
    this.risposta.set_value((n && this.bozze[n.id]) ?? "");
  }

  chiudi() { closeOverlay(props().overlay); }
  // Esc e ogni altra chiusura passano di qui (main.js): la finestra smette di annotare gli elementi.
  // Senza nota.json la cartella dello screenshot si toglie (VELO_SENZA_NOTA di nota.js, rev-5/12 n.6).
  async close() {
    segui(false);
    if (!this.cartella) return;
    try { await exec(this.py, ["-c", VELO_SENZA_NOTA, this.cartella], { timeout: tettoDi("riga") }); } catch { /* resta la cartella */ }
  }

  manda(cx) {
    if (this.invio || !this.punto) return;
    // il campo vuoto lo dice, prima di leggere il terminale (12/12/2026): il clic sembrava non fare niente
    if (!String(this.input.value() ?? "").trim()) return notify({ title: "Scrivi la nota prima di mandarla", level: "info", timeout: 4000 });
    const s = spaces().find((x) => x.active);
    const schermo = s ? s.name : null;
    this.invio = true;
    // Un errore a metà (config, doveNota, todo) non lascia invio acceso: la finestra non manderebbe più
    // niente fino alla riapertura (revisione del 7/12, #7325).
    cx.spawn(async (cx) => {
      try { await this.mandaDentro(s, schermo); } catch (e) {
        notify({ title: "La nota non è partita", body: String(e?.message ?? e).slice(0, 160), level: "warning", timeout: 6000 });
      } finally { this.invio = false; cx.notify(); }
    });
  }

  async mandaDentro(s, schermo) {
    const c = await config();
    const progetto = progettoNota(c.note_progetto, nomeSpazio(s));
    const cartella = props().cartella;
    const dove = await doveNota(this.punto, this.misura);
    const aperte = progetto === this.progetto ? this.aperte : noteAperte(this.tutte.map((x) => x.nota), progetto);
    const n = nota({ testo: this.input.value(), ...this.punto, ...this.misura, progetto, cartella, schermo,
      quando: new Date().toISOString(), dove, tipo: this.tipo,
      scatto: props().scatto === true, numero: prossimoNumero(aperte), chi: c.chi });
    if (!n) return;
    const file = `${cartella}/nota.json`;
    const scritto = json(n.dati);
    // Una nota che non si scrive si ferma qui (#7598): manda() avvisa, la bozza resta aperta e il todo non nasce.
    // Al secondo invio il file può essere rimasto a metà: la cartella è solo di questa nota, e si riscrive sopra.
    try { await writeTextFile(file, scritto, this.ritenta ? await readTextFile(file) : null); } catch (e) {
      this.ritenta = true;
      throw new Error(`Non riesco a scriverla sul disco: il testo è ancora qui, riprova. ${String(e?.message ?? e)}`);
    }
    let r = { ok: true };
    // Senza le note nell'Arturo installato (F5 del piano, #6827) la nota resta nella cartella, senza todo.
    const conNote = sa(c.capacita, "note");
    if (n.argv && conNote) r = await todo(n.argv);
    // L'id del todo nella nota: Claude e la finestra chiudono l'uno con l'altra.
    let slegata = false;
    if (r.ok && r.json?.id != null) {
      try { await writeTextFile(file, json({ ...n.dati, todo: r.json.id }), scritto); } catch { slegata = true; }
    }
    setShared("arturo.scritto", Date.now());
    this.chiudi();
    if (n.argv && !conNote) notify({ title: `Nota ${n.dati.numero} salvata`, body: `La trovi nell'elenco delle note (${tasti().elenco}).`, level: "success", timeout: 4000 });
    else if (!n.argv) notify({ title: "Nota salvata", body: `Nessun progetto aperto: la trovi nell'elenco delle note (${tasti().elenco}).`, level: "info", timeout: 6000 });
    else if (slegata) notify({ title: `Nota ${n.dati.numero} mandata, ma non collegata`, body: `Quando la risolvi, il todo ${r.json.id} di ${nomeVisto(progetto, shared("arturo.progetti"))} resta aperto: chiudilo tu.`, level: "warning" });
    else if (r.ok) notify({ title: `Nota ${n.dati.numero} mandata`, body: `La trovi fra i todo di ${nomeVisto(progetto, shared("arturo.progetti"))}.`, level: "success", timeout: 4000 });
    else notify({ title: "Nota salvata, ma non fra i todo", body: `${r.errore} · La trovi nell'elenco delle note (${tasti().elenco}).`, level: "warning" });
  }

  // Rispondi, Risolta o Scarta senza la CLI di Arturo (F5 del piano, #6827): il velo riscrive da sé nota.json
  // con gestoLocale() di nota.js, solo se il file è ancora quello letto. L'esito ha la forma di gestoNota().
  async gestoSenzaArturo(verbo, n, testo) {
    await this.ricarica();
    const x = this.tutte.find((y) => y.nota.id === n.id);
    if (!x) return { ok: false, errore: "La nota non c'è più." };
    const g = gestoLocale({ ...x.nota, numero: x.nota.numero ?? n.numero }, verbo, testo, this.chi, new Date().toISOString());
    if (g.errore) return { ok: false, errore: g.errore };
    try {
      await writeTextFile(`${cartellaNote(await casaClaude())}/${n.id}/nota.json`, json(g.nota), x.testo);
    } catch {
      return { ok: false, errore: "La nota è cambiata mentre la scrivevo: riprova." };
    }
    return { ok: true, json: g.nota };
  }

  // Rispondi, Risolta o Scarta sulla nota aperta: con Arturo tutto passa da `arturo note <verbo> --chi <chi>`, lo
  // stesso codice con cui Claude chiude le note. La CLI riscrive nota.json e porta il gesto sul todo
  // collegato (una nota, fatto o scartato); se Claude l'ha già chiusa, lo dice e il velo rilegge.
  azione(cx, che) {
    const n = this.aperta;
    if (!n || this.invio) return;
    const testo = this.risposta.value();
    if (che === "rispondi" && !String(testo ?? "").trim()) return notify({ title: "Scrivi la risposta prima di mandarla", level: "info", timeout: 4000 });
    this.invio = true;
    cx.notify();
    cx.spawn(async (cx) => {
      const gesto = async () => {
        if (!sa((await config()).capacita, "note")) return this.gestoSenzaArturo(VERBI[che], n, testo);
        const r = await gestoNota(VERBI[che], n.id, testo);
        return r;
      };
      // Un'eccezione nel gesto (config, CLI, scrittura) diventa un esito: invio non resta acceso (#7325).
      let r;
      try { r = await gesto(); } catch (e) { r = { ok: false, errore: String(e?.message ?? e).slice(0, 160) }; }
      this.invio = false;
      if (!r.ok) {
        await this.ricarica();
        notify({ title: `La nota ${n.numero} non è cambiata`, body: r.errore, level: "warning", timeout: 6000 });
        cx.notify();
        return;
      }
      if (n.todo != null) setShared("arturo.scritto", Date.now());
      // intanto la persona può aver aperto un'altra nota, o scritto ancora qui: si toglie solo il testo partito
      const davanti = this.aperta?.id === n.id;
      if (davanti && this.risposta.value() === testo) this.risposta.set_value("");
      else if (!davanti && this.bozze[n.id] === testo) delete this.bozze[n.id];
      if (che !== "rispondi" && davanti) this.mostra(null);
      await this.ricarica();
      const esito = r.json?.todo_esito ?? "";
      if (esito.startsWith("Attenzione")) notify({ title: `Nota ${n.numero}: il todo non è cambiato`, body: esito, level: "warning", timeout: 6000 });
      else if (che !== "rispondi") notify({ title: `Nota ${n.numero} ${che === "risolta" ? "risolta" : "scartata"}`, body: n.testo, level: "success", timeout: 3000 });
      cx.notify();
    });
  }

  // Un riquadro largo w e alto h accanto al punto p: a destra, o a sinistra se non ci entra; sotto, o sopra
  // vicino al fondo.
  accanto(p, w, h) {
    const m = this.misura ?? this.dim;
    if (!p || !m) return { x: 0, y: 0 };
    const x = p.x + 24 + w > m.larghezza ? Math.max(12, p.x - 24 - w) : p.x + 24;
    const y = p.y + h > m.altezza ? Math.max(12, m.altezza - h - 12) : Math.max(12, p.y - 8);
    return { x, y };
  }

  // Cosa mettere in luce: ciò che sta sotto la nota aperta, poi sotto il punto scelto, poi sotto il
  // puntatore. null se mancano sia gli elementi sia le misure delle parti: il velo resta intero.
  inLuce() {
    const f = this.misura?.larghezza ? this.misura : this.dim;
    if (!f) return null;
    const p = this.aperta ? segno(this.aperta, this.dim) : (this.punto ?? this.sopra);
    return sotto(p, f);
  }

  // Il riquadro e l'etichetta di ciò che è in luce. Niente id né gestori: i clic passano al velo.
  riquadro(t, ev) {
    const q = ev.rettangolo, e = ev.etichetta;
    return [
      div().absolute().left(q.x).top(q.y).w(q.larghezza).h(q.altezza).rounded(RAGGIO.controllo).border_2().border_color(segnoNota(t).fondo).bg(`${segnoNota(t).fondo}14`),
      div().absolute().left(e.x + (e.dentro ? 4 : 0)).top(e.y).px(SPAZIO.m).py(SPAZIO.xs).rounded(RAGGIO.controllo).bg(segnoNota(t).fondo)
        .text_size(TESTO.nota).font_semibold().text_color(segnoNota(t).testo).child(ev.nome),
    ];
  }

  pastiglie(t) {
    return h_flex().gap(SPAZIO.s + 2).flex_wrap().children(TIPI.map((k) => {
      const scelto = k.id === this.tipo;
      return div().id(`nota-tipo-${k.id}`).px(SPAZIO.m).py(SPAZIO.s).rounded_full().cursor_pointer().text_size(TESTO.etichetta)
        .border_1().border_color(scelto ? t.accent : t.border).bg(scelto ? t.accent : t.raised)
        .text_color(scelto ? t.accent_foreground : t.muted)
        .hover((s) => s.opacity(0.9))
        .on_click((_e, cx) => { this.tipo = k.id; cx.notify(); })
        .child(k.etichetta);
    }));
  }

  segni(t) {
    return this.aperte.map((n) => {
      const q = segno(n, this.dim);
      const presa = n.stato === "presa";
      const scelto = this.aperta?.id === n.id;
      return h_flex().id(`nota-segno-${n.id}`).absolute().left(q.x - SEGNO / 2).top(q.y - SEGNO / 2).size(SEGNO)
        .items_center().justify_center().rounded_full().cursor_pointer().border_2()
        .border_color(scelto ? t.foreground : t.accent).bg(presa ? t.popover : segnoNota(t).fondo)
        .text_size(TESTO.nota).font_semibold().text_color(presa ? t.foreground : segnoNota(t).testo)
        .on_mouse_down("left", (_e, cx) => {
          cx.stop_propagation();
          if (this.punto) return;
          this.mostra(scelto ? null : n);
          cx.notify();
        })
        .child(String(n.numero));
    });
  }

  scheda(t) {
    const n = this.aperta;
    const q = segno(n, this.dim);
    const pos = this.accanto(q, SCHEDA, 300);
    const voce = (v) => v_flex().gap(SPAZIO.xs)
      .child(div().text_size(TESTO.nota).text_color(v.chi === "claude" ? t.accent : t.muted).child(v.chi === "claude" ? assistente(shared("arturo.capacita")) : "Tu"))
      .child(div().text_size(TESTO.corpo).text_color(t.foreground).child(v.testo));
    const bottone = (id, testo, primario, fa) => div().id(id).px(primario ? SPAZIO.l : SPAZIO.m + 2).py(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer()
      .text_size(TESTO.etichetta).when(primario, (s) => s.bg(t.accent).text_color(t.accent_foreground).font_semibold())
      .when(!primario, (s) => s.text_color(t.muted).hover((x) => x.bg(t.hover)))
      .on_click((_e, cx) => fa(cx)).child(testo);
    return v_flex().id("nota-scheda").absolute().left(pos.x).top(pos.y).w(SCHEDA).p(SPAZIO.l).gap(SPAZIO.m + 2).rounded(RAGGIO.riquadro)
      .bg(t.popover).border_1().border_color(t.border).cursor_default()
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .child(h_flex().gap(SPAZIO.m).items_center()
        .child(div().text_size(TESTO.etichetta).font_semibold().text_color(t.foreground).child(`Nota ${n.numero}`))
        .child(div().px(SPAZIO.m).py(SPAZIO.xs).rounded_full().bg(t.raised).text_size(TESTO.nota).text_color(t.muted).child(etichettaTipo(n.tipo)))
        .when(n.stato === "presa", (el) => el.child(div().text_size(TESTO.nota).text_color(t.accent).child(`${assistente(shared("arturo.capacita"))} ci lavora`))))
      .child(v_flex().gap(SPAZIO.m).children(n.filo.slice(-6).map(voce)))
      // Rispondi, Risolta e Scarta: con Arturo passano da `arturo note`, senza il velo scrive da sé (#6827)
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.raised)
        .child(Input.new(this.risposta).flex_1().h_full().text_size(TESTO.corpo).text_color(t.foreground)))
      .child(h_flex().gap(SPAZIO.s + 2).justify_end()
        .child(bottone("nota-scarta", "Scarta", false, (cx) => this.azione(cx, "scarta")))
        .child(bottone("nota-risolta", "Risolta", false, (cx) => this.azione(cx, "risolta")))
        .child(bottone("nota-rispondi", this.invio ? "Scrivo…" : "Rispondi", true, (cx) => this.azione(cx, "rispondi"))));
  }

  render() {
    const t = theme();
    const p = this.punto;
    const campo = this.accanto(p, CAMPO, 150);
    const quante = this.aperte.length;
    const ev = this.inLuce();
    this.vista = chiave(ev);
    const invito = (ev ? (ELEMENTI ? "Passa su un elemento e clicca quello di cui vuoi parlare" : "Passa su una parte e clicca il punto di cui vuoi parlare") : "Clicca il punto di cui vuoi parlare") +
      (quante ? ` · ${quante === 1 ? "1 nota aperta" : `${quante} note aperte`}: clicca un numero per leggerla` : "") +
      " · Esc annulla";
    return v_flex().id("nota-velo").size_full().relative().cursor_crosshair().when(!ev, (el) => el.bg(VELO))
      .on_mouse_move((e, cx) => {
        if (this.punto || this.aperta) return;
        this.sopra = { x: e.position.x, y: e.position.y };
        if (chiave(sotto(this.sopra, this.dim)) !== this.vista) cx.notify();
      })
      .on_size_change((m, cx) => {
        const d = { larghezza: Math.round(m.width), altezza: Math.round(m.height) };
        if (d.larghezza === this.dim?.larghezza && d.altezza === this.dim?.altezza) return;
        this.dim = d;
        cx?.notify?.();
      })
      .on_mouse_down("left", (e, cx) => {
        if (this.punto) return;
        if (this.aperta) { this.mostra(null); cx.notify(); return; }
        const b = e.bounds;
        this.punto = { x: e.position.x, y: e.position.y };
        this.misura = { larghezza: b ? b.width : 0, altezza: b ? b.height : 0 };
        this.input.focus();
        cx.notify();
      })
      .when(Boolean(ev), (el) => el
        .children(ev.fasce.map((f) => div().absolute().left(f.x).top(f.y).w(f.larghezza).h(f.altezza).bg(VELO)))
        .children(this.riquadro(t, ev)))
      .when(!p, (el) => el.children(this.segni(t)))
      .when(!p && !this.aperta, (el) => el.child(h_flex().absolute().top(18).left(0).w_full().justify_center()
        .child(div().px(SPAZIO.xl).py(SPAZIO.m).rounded(RAGGIO.riga).bg(t.popover).border_1().border_color(t.border)
          .text_size(TESTO.corpo).text_color(t.foreground).child(invito))))
      .when(!p && Boolean(this.aperta), (el) => el.child(this.scheda(t)))
      .when(Boolean(p), (el) => el
        .child(div().absolute().left(p.x - 9).top(p.y - 9).size(18).rounded_full().border_2().border_color(t.accent).bg(segnoNota(t).fondo))
        .child(v_flex().absolute().left(campo.x).top(campo.y).w(CAMPO).p(SPAZIO.l).gap(SPAZIO.m).rounded(RAGGIO.riquadro).bg(t.popover)
          .border_1().border_color(t.border).cursor_default()
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
          .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(`Nota ${prossimoNumero(this.aperte)}${ev ? ` su ${ev.nome}` : " su questo punto"}`))
          .child(this.pastiglie(t))
          .child(h_flex().h(PULSANTE.grande).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
            .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.corpo).text_color(t.foreground)))
          .child(h_flex().gap(SPAZIO.m).justify_end()
            .child(div().id("nota-annulla").px(SPAZIO.m + 2).py(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta).text_color(t.muted)
              .hover((s) => s.bg(t.hover)).on_click(() => this.chiudi()).child("Annulla"))
            .child(div().id("nota-manda").px(SPAZIO.l).py(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer().bg(t.accent)
              .text_color(t.accent_foreground).text_size(TESTO.etichetta).font_semibold()
              .hover((s) => s.opacity(0.9)).on_click((_e, cx) => this.manda(cx))
              .child(this.invio ? "Mando…" : "Manda")))));
  }
}
