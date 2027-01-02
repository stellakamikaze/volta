// Il pannello laterale di destra (21/12/2026): "Da fare" (todo.js) e, quando la sessione davanti ha una scheda, la
// scheda al suo posto. Una scheda è un elenco preparato da Claude con volta_scheda.py: si cerca, si filtra, si
// ordina, si scelgono righe con clic, Shift e Cmd (Ctrl su Windows), si dà a ognuna un'azione e "Manda ad Arturo"
// porta le scelte nella sessione come messaggio. Il pannello non esegue niente. I calcoli stanno in scheda.js.
//
// Le linguette (29/12/2026, #7990): Da fare e una per lista, fino a cinque per sessione. Una lista che arriva si apre da
// sola; largo LARGO finché ce n'è una, poi torna com'era. Ogni lista tiene riga aperta, filtri, scelte, commenti e righe
// della persona mentre se ne guarda un'altra. Fino a POSTO_MAX righe un clic apre la riga sul posto, col perché, il
// commento e le azioni; con un elenco semplice (CERCA_DA righe, due colonne) non ci sono caselle, intestazioni e conti.
// "Aggiungi una riga": shared arturo.scheda.mie, nel messaggio a parte e mai fra le scelte. Le scelte restano in
// shared arturo.scheda.segnate finché la scheda non cambia, per sessione: due sessioni possono avere la stessa scheda, con
// la stessa versione (#7885).
//
// Le note (24/12/2026, #7805): una per riga, nel campo che compare con una sola riga selezionata, e una generale.
// Stanno in shared arturo.scheda.note e partono col messaggio. "Tutto schermo" apre la stessa scheda in un dialogo
// grande quanto la finestra (SchedaPiena): il layout non si tocca, e alla chiusura, anche con Esc, il pannello
// riprende filtri, ordine e selezione da shared arturo.scheda.torna (ogni parte del mod ha la sua memoria).
//
// Quello che Claude propone per una riga si legge in grigio col punto di domanda ("Sì?") e non entra nelle scelte: ci
// entra solo se la persona segna la riga o preme "Accetta le proposte" (29/12/2026).
//
// Una scheda riscritta con lo stesso id tiene scelte e note delle righe che hanno ancora quel nome (29/12/2026, #7987):
// stanno in shared arturo.scheda.lascito, per sessione e id. Le note già arrivate alla sessione non si ripetono.
//
// Il perché di una riga (29/12/2026, #7987) compare per intero sotto l'elenco quando è l'unica selezionata, col suo
// link: una colonna di testo lungo schiaccerebbe i nomi nel pannello stretto. Una scheda col perché tiene da subito
// il posto del testo e della nota: se no a ogni clic l'elenco si accorcia e la riga cliccata finisce fuori vista.

import { div, svg, uniform_list } from "gpui-kit";
import { v_flex, h_flex, InputState, Input, ScrollHandle } from "gpui-base";
import { theme, shared, setShared, run, layout, readTextFile, openOverlay, closeOverlay, props, window } from "herdr";
import { cacheVolta } from "./config.js";
import { apriFile } from "./dati.js";
import { Todo } from "./todo.js";
import { ICONA, pericolo, pulsanteIcona } from "./comuni.js";
import { comandoRiga, toccoDoppio, GIUDICE_TOCCO_MS } from "./coda-logica.js";
import { CASA, codaMostrata, davantiDi, nodoLayout } from "./tessere.js";
import { tettoDi } from "./tetti.js";
import { SPAZIO, MARGINE, TESTO, RAGGIO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { leggiListe, chiaveScheda, segnoLista, mostra, valori, numero, clic, suCasella, spiega, spiegata, righePerche, segna, proposte, daAccettare, peso, conti, messaggio, annota, quanteNote, lascito, eredita, TESTO_SCHEDA_MAX } from "./scheda.js";

const LARGO = 560;       // il massimo del nodo "pannello"
const NORMALE = 340;       // la misura del nodo "pannello" in layouts/arturo.json
const GIRO_MS = 1000;
const TORNA_MS = 250;      // quanto aspetta il pannello per riprendere la vista dopo il tutto schermo
const SEMAFORO = 34;       // i tre pulsanti della finestra del Mac, sopra la scheda a tutto schermo
const ANCORA_MS = 3000;
const RIGA = 30;
const CASELLA = 16;
const BORDO_CASELLA = MARGINE + SPAZIO.m + CASELLA + SPAZIO.s;  // a sinistra di qui il clic è sulla casella
const MIE_ALTO = 110;      // le righe della persona sotto un elenco virtuale: tre, poi scorrono
const STATO = 84;          // la colonna con l'azione scelta
const PERCHE_RIGA = Math.ceil(TESTO.etichetta * 1.62);  // l'interlinea di serie
const PERCHE_LARGO = 760;  // a tutto schermo una riga più lunga non si legge
const LETTERE = { lato: 80, piena: 100 };  // quante ne stanno in una riga del perché, con un po' d'aria
const CERCA_DA = 12;       // fin qui le righe si vedono tutte: la casella Cerca toglierebbe posto e basta
const POSTO_MAX = 40;      // fin qui la riga cliccata si apre sul posto; oltre, l'elenco è virtuale
const FUOCO_MS = 60;       // il campo di una riga appena aperta esiste dal disegno dopo
const RICORDA = 20;        // quante schede tengono le loro scelte
const ferma = (el) => el.on_mouse_down("left", (_e, cx) => cx.stop_propagation());

const filtriDi = (d) => d.colonne.filter((x) => x.filtro);
const fileScheda = (sid) => `${cacheVolta("volta-schede")}/${sid}.json`;
// Un valore per scheda in shared `dove`, per le ultime RICORDA.
const ricorda = (dove, k, valore) => setShared(dove,
  { ...Object.fromEntries(Object.entries(shared(dove) ?? {}).filter(([x]) => x !== k).slice(1 - RICORDA)), [k]: valore });
const buonSid = (s) => (/^[0-9A-Za-z-]{8,64}$/.test(s?.sessionId ?? "") ? s.sessionId : null);
const quanti = (n, uno, tanti) => (n ? `${n} ${n === 1 ? uno : tanti}` : "");

// Le liste di una sessione che la persona ha già visto o chiuso, e quella davanti (null: Da fare), per segno
// (segnoLista). La forma di prima, { scheda, aperta }, vale come mai vista.
const aperteDi = (sid) => {
  const a = shared("arturo.scheda.aperte")?.[sid];
  return a?.viste ? a : { viste: [], chiuse: [], davanti: null };
};
const maiVista = (sid, d) => { const a = aperteDi(sid); return !a.viste.includes(segnoLista(d)) && !a.chiuse.includes(segnoLista(d)); };

// Se la finestra si apre col pannello chiuso Laterale non nasce e non vede arrivare una scheda
// (21/12/2026, la prima scheda vera). Lo guarda la barra, che resta viva: mostra il pannello per una lista mai vista, e
// Laterale la apre. Con Progetti davanti aspetta l'uscita (#8103). Un pannello richiuso dopo resta chiuso, perché la lista è già in arturo.scheda.aperte.
export async function chiamaScheda() {
  const sid = buonSid(shared("arturo.volta.davanti"));
  if (!sid || davantiDi(layout()) || !nodoLayout(layout(), "pannello")?.hidden) return;
  let liste = [];
  try { liste = leggiListe(await readTextFile(fileScheda(sid))); } catch { return; }
  if (liste.some((d) => maiVista(sid, d))) run("layout.show", { id: "pannello" });
}

// Progetti davanti e il pannello nascosto: una lista che arriva adesso aprirebbe il pannello sopra la schermata, e si legge all'uscita.
const coperto = (lay) => davantiDi(lay) === CASA && Boolean(nodoLayout(lay, "pannello")?.hidden);

// Quello che il pannello ricorda di una lista mentre se ne guarda un'altra: `sel` con una riga sola è la riga aperta;
// `mando` è { quando, testo } finché la sessione non risponde; `persa` è perché l'ultimo Manda non è arrivato; `scrivo`
// è il posto della riga che la persona sta scrivendo fra le sue, e `bozza` il testo.
const nuovoStato = (di, d) => ({ di, d, sel: { righe: [], ancora: null }, vista: { cerca: "", filtri: {}, ordine: null, giu: false, stato: null },
  mandata: null, mando: null, persa: null, scrivo: null, bozza: "", scroll: ScrollHandle.new() });

export class Laterale {
  init(p, cx) {
    this.todo = new Todo();
    this.todo.init(p, cx);
    this.tornato = shared("arturo.scheda.torna")?.quando;  // un ritorno di prima della finestra non conta
    cx.timer.every(TORNA_MS, (cx) => this.riprendi(cx));
    this.comincia(cx);
  }

  comincia(cx) {
    this.pre = this.piena ? "piena-" : "";  // gli id: sotto il tutto schermo il pannello c'è ancora
    this.scheda = null;       // la lista davanti; null con Da fare davanti
    this.liste = [];          // quelle della sessione che la persona non ha chiuso, dalla più vecchia
    this.stati = new Map();   // per lista e versione, vedi nuovoStato
    this.st = nuovoStato(null, null);
    this.di = this.piena ? props().di : null;  // la sessione { chiave, sessionId } della scheda
    this.testo = null;        // il file letto, per non rifare niente se non cambia
    this.toccoX = null;       // il primo clic sulla × di una lista con qualcosa da mandare
    this.handle = cx.focus_handle();
    this.input = InputState.new({ placeholder: "Cerca" });
    this.input.on("change", (_e, cx) => { this.vista.cerca = this.input.value(); cx.notify(); });
    this.campo = InputState.new({ placeholder: "Scrivi un commento" });
    this.campo.on("change", (_e, cx) => { if (this.notaDi) this.scrivi(this.notaDi, this.campo.value(), cx); });
    this.campo.on("submit", (_e, cx) => { if (this.sulPosto()) this.scegliRighe([], cx); this.handle.focus(); });
    this.generale = InputState.new({ placeholder: "Un commento su tutta la lista" });
    this.generale.on("change", (_e, cx) => this.scrivi(null, this.generale.value(), cx));
    this.generale.on("submit", (_e, cx) => this.manda(cx));
    this.nuova = InputState.new({ placeholder: "La tua riga, poi Invio" });
    this.nuova.on("change", () => { this.st.bozza = this.nuova.value(); });
    this.nuova.on("submit", (_e, cx) => this.aggiungiMia(cx));
    this.azzera();
    cx.timer.every(GIRO_MS, (cx) => this.giro(cx));
    this.giro(cx);
  }

  get sel() { return this.st.sel; }
  set sel(v) { this.st.sel = v; }
  get vista() { return this.st.vista; }
  set vista(v) { this.st.vista = v; }
  get mandata() { return this.st.mandata; }
  set mandata(v) { this.st.mandata = v; }
  get mando() { return this.st.mando; }
  set mando(v) { this.st.mando = v; }
  get persa() { return this.st.persa; }
  set persa(v) { this.st.persa = v; }

  // La scheda di questa sessione: la chiave delle sue scelte, delle sue note e delle righe della persona.
  mia(d = this.scheda, di = this.di) { return `${di?.sessionId}|${chiaveScheda(d)}`; }
  scelte(st = this.st) { return (st.d && shared("arturo.scheda.segnate")?.[this.mia(st.d, st.di)]) || {}; }
  mie(st = this.st) { return (st.d && shared("arturo.scheda.mie")?.[this.mia(st.d, st.di)]) || []; }
  noteDi(st) { return st === this.st ? this.note : shared("arturo.scheda.note")?.[this.mia(st.d, st.di)] ?? { righe: {}, generale: "" }; }

  // Lo stesso elenco nelle sue versioni.
  filo(d, di = this.di) { return `${di?.sessionId}|${d.id}`; }
  lascia(st = this.st, note = this.noteDi(st), mie = this.mie(st)) { ricorda("arturo.scheda.lascito", this.filo(st.d, st.di), lascito(st.d, this.scelte(st), note, mie)); }
  porta(d) {
    const e = eredita(d, shared("arturo.scheda.lascito")?.[this.filo(d)]);
    if (!e) return;
    ricorda("arturo.scheda.segnate", this.mia(d), e.scelte);
    ricorda("arturo.scheda.note", this.mia(d), e.note);
    ricorda("arturo.scheda.mie", this.mia(d), e.mie);
    ricorda("arturo.scheda.lascito", this.filo(d), lascito(d, e.scelte, e.note, e.mie));
  }

  // Mette davanti una lista, o Da fare con null, e riprende da dove la persona l'aveva lasciata.
  metti(d) {
    const k = d && this.mia(d);
    if (d && !this.stati.has(k)) {
      this.stati.set(k, { ...nuovoStato(this.di, d), ...this.da });
      this.da = null;
      const via = this.stati.size > RICORDA ? [...this.stati.keys()][0] : null;
      if (via) { this.stati.get(via).scroll.release(); this.stati.delete(via); }
    }
    this.scheda = d;
    this.st = d ? this.stati.get(k) : nuovoStato(null, null);
    this.azzera();
  }

  // I campi e le note come stanno per la lista davanti.
  azzera() {
    this.note = (this.scheda && shared("arturo.scheda.note")?.[this.mia()]) ?? { righe: {}, generale: "" };
    this.sporca = false;
    this.notaDi = null;
    this.input.set_value(this.vista.cerca);
    this.generale.set_value(this.note.generale);
    this.nuova.set_value(this.st.bozza);
    this.punta();
  }

  // Il campo della nota segue la selezione: c'è solo con una riga.
  punta() {
    const n = this.sel.righe.length === 1 ? this.sel.righe[0] : null;
    if (n === this.notaDi) return;
    this.notaDi = n;
    this.campo.set_value((n && this.note.righe[n]) || "");
  }

  scrivi(n, testo, cx) {
    if (!this.scheda || testo === ((n ? this.note.righe[n] : this.note.generale) ?? "")) return;
    this.note = annota(this.note, n, testo);
    this.sporca = true;
    this.mandata = this.persa = null;
    cx.notify();
  }

  // In shared al giro dopo e non a ogni tasto: setShared ridisegna tutte le parti del mod.
  salvaNote() {
    if (!this.sporca || !this.scheda) return;
    this.sporca = false;
    ricorda("arturo.scheda.note", this.mia(), this.note);
    this.lascia();
  }

  // Le righe della persona. `i` oltre l'ultima: una riga nuova.
  scriviMia(i, cx) {
    this.st.scrivo = i;
    this.st.bozza = this.mie()[i] ?? "";
    this.nuova.set_value(this.st.bozza);
    cx.notify();
    cx.timer.after(FUOCO_MS, () => this.nuova.focus());
  }

  // Un testo vuoto toglie la riga che si stava correggendo.
  aggiungiMia(cx) {
    const l = [...this.mie()], testo = this.nuova.value().replace(/\s+/g, " ").trim(), i = this.st.scrivo ?? l.length;
    this.st.scrivo = null;
    this.st.bozza = "";
    this.nuova.set_value("");
    if (testo !== (l[i] ?? "")) this.salvaMie(testo ? [...l.slice(0, i), testo, ...l.slice(i + 1)] : l.filter((_x, j) => j !== i));
    this.handle.focus();
    cx.notify();
  }

  salvaMie(l) {
    ricorda("arturo.scheda.mie", this.mia(), l);
    this.lascia();
    this.mandata = this.persa = null;
  }

  apriPiena() {
    this.salvaNote();
    openOverlay({ mod: "arturo", props: { parte: "schedapiena", di: this.di, lista: this.scheda.id, da: { vista: this.vista, sel: this.sel, mandata: this.mandata, mando: this.mando } },
      kind: "dialog", width: 1, height: 1, frame: "none", modal: true });
  }

  riprendi(cx) {
    const da = shared("arturo.scheda.torna");
    if (!da || da.quando === this.tornato) return;
    this.tornato = da.quando;
    if (!this.scheda || da.chiave !== this.mia()) return;
    Object.assign(this.st, { vista: da.vista, sel: da.sel, mandata: da.mandata, mando: da.mando, persa: null });
    this.azzera();
    cx.notify();
  }

  // Le liste della sessione davanti: il file porta il nome della sessione, su questa macchina.
  giro(cx) {
    const s = this.piena ? this.di : codaMostrata(layout()) ? null : shared("arturo.volta.davanti");
    const sid = buonSid(s);
    this.salvaNote();
    for (const st of this.stati.values()) this.esito(st, cx);
    if (this.leggo || (!this.piena && coperto(layout()))) return;
    this.leggo = true;
    cx.spawn(async (cx) => {
      let testo = null;
      try { testo = sid ? await readTextFile(fileScheda(sid)) : null; }
      catch { testo = null; }  // nessuna scheda per questa sessione
      this.leggo = false;
      this.salvaNote();  // prima di cambiare sessione: la nota è di quella di prima
      const passata = Boolean(sid) && sid !== this.di?.sessionId;
      if (sid) this.di = { chiave: s.chiave, sessionId: sid };
      if (testo !== this.testo || (passata && testo)) {
        this.testo = testo;
        if (this.arrivate(leggiListe(testo))) return this.chiudi();
        cx.notify();
      }
      this.misura();
    });
  }

  // Le liste appena lette. Una mai vista viene davanti; torna vero se il tutto schermo non ha più la sua.
  arrivate(tutte) {
    for (const d of tutte) this.porta(d);
    if (this.piena) {
      const d = tutte.find((x) => x.id === props().lista) ?? null;
      this.metti(d);
      return !d;
    }
    const sid = this.di?.sessionId, nuova = tutte.filter((d) => maiVista(sid, d)).at(-1);
    this.liste = tutte.filter((d) => !aperteDi(sid).chiuse.includes(segnoLista(d)));
    if (nuova) this.apri(nuova);
    else this.metti(this.liste.find((d) => d.id === aperteDi(sid).davanti) ?? null);
    return false;
  }

  // Una linguetta: `d` null è Da fare. Le altre liste restano come sono.
  apri(d) {
    const { chiuse } = aperteDi(this.di.sessionId);
    ricorda("arturo.scheda.aperte", this.di.sessionId, { viste: this.liste.map(segnoLista), chiuse: chiuse.slice(-RICORDA), davanti: d?.id ?? null });
    this.metti(d);
    if (d) {
      const lay = layout();
      if (nodoLayout(lay, "pannello")?.hidden && !coperto(lay)) run("layout.show", { id: "pannello" });
      run(`arturo.scheda-aperta-${d.righe.length}`);
    }
    this.misura();
  }

  passa(d, cx) {
    if (d?.id === this.scheda?.id) return;
    this.salvaNote();
    this.apri(d);
    cx.notify();
  }

  // La × di una linguetta. Con qualcosa di suo non ancora mandato chiede un secondo clic: una lista chiusa torna solo se
  // Arturo la riapre.
  chiudiLista(d, cx) {
    this.salvaNote();
    const st = this.stati.get(this.mia(d)) ?? { di: this.di, d };
    const tt = !this.testoMessaggio(st) || st.mandata ? { fai: true, prima: null } : toccoDoppio(this.toccoX, d.id);
    this.toccoX = tt.prima;
    cx.notify();
    if (!tt.fai) { cx.timer.after(GIUDICE_TOCCO_MS + 100, (cx) => cx.notify()); return; }
    const sid = this.di.sessionId, a = aperteDi(sid);
    ricorda("arturo.scheda.aperte", sid, { ...a, chiuse: [...a.chiuse, segnoLista(d)].slice(-RICORDA) });
    this.liste = this.liste.filter((x) => x.id !== d.id);
    if (this.scheda?.id === d.id) this.apri(null);
    this.misura();
  }

  daConfermare(d) { return this.toccoX?.chiave === d.id && Date.now() - this.toccoX.ora <= GIUDICE_TOCCO_MS; }

  aperta() { return Boolean(this.scheda); }

  // Largo finché la sessione ha una lista, qualunque linguetta sia davanti; poi com'era. La misura di prima sta in
  // shared: una ricarica del mod non la perde.
  misura() {
    const px = nodoLayout(layout(), "pannello")?.size?.px;
    if (!px) return;
    if (this.liste.length && px !== LARGO) { setShared("arturo.scheda.prima", px); run("layout.resize", { id: "pannello", px: LARGO }); }
    else if (!this.liste.length && px === LARGO) run("layout.resize", { id: "pannello", px: shared("arturo.scheda.prima") ?? NORMALE });
  }

  largo() { return nodoLayout(layout(), "pannello")?.size?.px; }

  // La riga cliccata si apre sul posto. Un elenco lungo resta virtuale: vuole righe alte uguali, e il perché sta in fondo.
  sulPosto() { return !this.piena && Boolean(this.scheda) && this.scheda.righe.length <= POSTO_MAX; }

  scegli(azione, cx) {
    if (!this.sel.righe.length) return;
    ricorda("arturo.scheda.segnate", this.mia(), segna(this.scelte(), this.sel.righe, azione));
    this.lascia();
    this.mandata = this.persa = null;
    cx.notify();
  }

  accetta(prese, cx) {
    ricorda("arturo.scheda.segnate", this.mia(), { ...this.scelte(), ...prese });
    this.lascia();
    this.mandata = this.persa = null;
    cx.notify();
  }

  testoMessaggio(st = this.st) { return st.d ? messaggio(st.d, this.scelte(st), this.noteDi(st), this.mie(st)) : ""; }

  manda(cx) {
    // il ritorno dal tutto schermo arriva fino a TORNA_MS dopo: preso qui, non cancella l'esito di questo invio (#7885)
    if (!this.piena) this.riprendi(cx);
    if (!this.scheda) return;
    const testo = this.testoMessaggio();
    // un doppio clic manda una volta sola; dopo si può rimandare, perché l'invio può fallire (lo dice esito())
    if (!testo || testo.length > TESTO_SCHEDA_MAX || this.mando || Date.now() - (this.mandata ?? 0) < ANCORA_MS) return;
    // la riga di sessione: la barra la scrive nella scheda o in background, e avvisa se non arriva
    run(comandoRiga(this.di.chiave, testo, TESTO_SCHEDA_MAX));
    run(`arturo.scheda-mandata-${conti(this.scheda, this.scelte()).reduce((s, a) => s + a.quante, 0)}`);
    this.mandata = this.persa = null;
    this.mando = { quando: Date.now(), testo };
    if (this.piena) return this.chiudi();  // si torna alla sessione, dove il messaggio arriva
    cx.notify();
  }

  // Com'è andato "Manda" (#7885): lo scrive la barra in shared arturo.riga.esito (rispondiCoda di giudice.js). Prima la
  // scheda diceva "Mandata" al clic, anche se la casella aveva un testo e il messaggio non entrava. Vale anche per una
  // lista che non è più davanti.
  esito(st, cx) {
    const m = st.mando;
    if (!m) return;
    const e = shared("arturo.riga.esito");
    const mio = e?.chiave === st.di?.chiave && e.quando >= m.quando && String(e.testo).trim() === m.testo.trim();
    if (!mio && Date.now() - m.quando < tettoDi("rispondi")) return;
    st.mando = null;
    // scelte cambiate nel frattempo: quelle mandate erano altre, e il pulsante resta "Manda"
    const stesse = this.testoMessaggio(st) === m.testo;
    if (mio && e.ok) st.mandata = stesse ? Date.now() : null;
    else st.persa = mio ? `Non è arrivata: ${e.errore || "la sessione non ha risposto"}. Scelte e commenti sono rimasti.`
      : "Non so se è arrivata: guarda nella sessione prima di rimandare.";
    // la sessione ha note e righe: una scheda riscritta non le ripete. Se è già riscritta il lascito è della versione nuova
    const ultima = shared("arturo.scheda.lascito")?.[this.filo(st.d, st.di)]?.versione ?? st.d.versione;
    if (st.mandata && ultima === st.d.versione) this.lascia(st, {}, []);
    cx.notify();
  }

  // Un clic su una riga che si apre sul posto: sulla riga già aperta la richiude.
  premiPosto(n, cx, piu = false) {
    const m = this.premuto?.modifiers ?? {}, sola = !piu && !m.shift && !m.platform && !m.control;
    if (sola && this.sel.righe.length === 1 && this.sel.righe[0] === n) return this.scegliRighe([], cx);
    const visti = mostra(this.scheda, this.vista, this.scelte()).map((x) => x.n);
    this.sel = clic(this.sel, visti, n, { shift: Boolean(m.shift), piu: piu || Boolean(m.platform || m.control) });
    this.punta();
    this.handle.focus();
    if (this.notaDi) {
      this.st.scroll.scroll_to_item(visti.indexOf(this.notaDi));   // la riga aperta è più alta: tutta in vista
      if (sola) cx.timer.after(FUOCO_MS, () => this.campo.focus());
    }
    cx.notify();
  }

  scegliRighe(righe, cx) {
    this.sel = { righe, ancora: null };
    this.punta();
    cx.notify();
  }

  // Il clic su una riga. Herdr rifiuta i gestori dentro le righe di un elenco virtuale e on_item_click dà solo la
  // chiave: tasti e posizione vengono dalla pressione che il contenitore ha appena visto (this.premuto).
  premi(n, cx) {
    const m = this.premuto?.modifiers ?? {};
    const casella = suCasella(this.premuto, this.largo(), BORDO_CASELLA);
    const visti = mostra(this.scheda, this.vista, this.scelte()).map((x) => x.n);
    this.sel = clic(this.sel, visti, n, { shift: Boolean(m.shift), piu: casella || Boolean(m.platform || m.control) });
    this.punta();
    this.handle.focus();
    cx.notify();
  }

  render(cx) {
    if (!this.liste.length) return this.todo.render(cx);
    const t = theme();
    return v_flex().size_full().bg(t.chrome).rounded(RAGGIO.riquadro).border_1().border_color(t.border)
      .child(this.linguette(t))
      .child(div().flex_1().min_h(0).child(this.scheda ? this.disegna(t) : this.todo.render(cx, true)));
  }

  // Da fare e le liste della sessione (29/12/2026, #7990). Con più liste i titoli si accorciano, quello davanti per ultimo.
  linguette(t) {
    const una = (id, testo, conto, qui, azione, x = null) => ferma(h_flex().id(id)).h(PULSANTE.grande).min_w(0).px(SPAZIO.m + 2).gap(SPAZIO.m).items_center().cursor_pointer()
      .rounded_t(RAGGIO.riga).border_b(2).border_color(qui ? t.accent : t.chrome).text_size(TESTO.corpo).text_color(qui ? t.foreground : t.muted)
      .when(qui, (el) => el.bg(t.selected)).when(!qui, (el) => el.hover((s) => s.text_color(t.foreground)))
      .on_click(azione).tooltip(testo)
      .child(div().min_w(0).truncate().child(testo))
      .when(conto != null, (el) => el.child(div().flex_none().text_color(t.muted).child(String(conto))))
      .when(Boolean(x), (el) => el.child(x));
    const chiudi = (d) => ferma(div().id(`ling-x-${d.id}`)).flex_none().px(SPAZIO.xs).cursor_pointer().text_color(t.muted).hover((s) => s.text_color(t.foreground))
      .tooltip("Chiudi la lista").on_click((_e, cx) => { cx.stop_propagation(); this.chiudiLista(d, cx); })
      .child(this.daConfermare(d) ? div().text_size(TESTO.etichetta).text_color(pericolo(t)).child("Sì, chiudi") : svg(ICONA("x")).size(ICONA_MISURA.piccola).text_color(t.muted));
    return h_flex().flex_none().px(SPAZIO.m).pt(SPAZIO.s + 2).gap(SPAZIO.s).items_end().border_b(1).border_color(t.border)
      .child(una("ling-fare", "Da fare", this.todo.quanti(), !this.scheda, (_e, cx) => this.passa(null, cx)).flex_none())
      .children(this.liste.map((d) => una(`ling-l-${d.id}`, d.titolo, d.righe.length + this.mie({ di: this.di, d }).length, d.id === this.scheda?.id, (_e, cx) => this.passa(d, cx), chiudi(d))))
      .child(div().flex_1())
      .when(Boolean(this.scheda), (el) => el.child(div().flex_none().pb(SPAZIO.s)
        .child(pulsanteIcona(`scheda-${this.pre}piena`, "mods/arturo/schermo.svg", "Tutto schermo", () => this.apriPiena(), { misura: "piccolo" }))));
  }

  bottone(t, id, testo, azione, { acceso = false, spento = false, attenzione = false, pieno = false } = {}) {
    return ferma(h_flex().id(id)).flex_none().h(PULSANTE.piccolo).px(SPAZIO.m + 2).items_center().rounded(RAGGIO.controllo)
      .border_1().border_color(acceso || pieno ? t.accent : t.border).text_size(TESTO.etichetta)
      .text_color(pieno ? t.accent_foreground : spento ? t.dim : attenzione ? pericolo(t) : t.foreground).when(acceso, (el) => el.bg(t.selected)).when(pieno, (el) => el.bg(t.accent).font_semibold())
      .when(!spento, (el) => el.cursor_pointer().hover((s) => (pieno ? s.opacity(0.9) : s.bg(t.hover))).on_click(azione))
      .child(testo);
  }

  casella(t, piena) {
    return div().size(CASELLA).flex_none().rounded(RAGGIO.controllo - 2).border_1().border_color(piena ? t.accent : t.input)
      .when(piena, (el) => el.bg(t.accent)).flex().items_center().justify_center()
      .when(piena, (el) => el.child(svg(ICONA("check")).size(CASELLA - 4).text_color(t.accent_foreground)));
  }

  campoTesto(t, id, stato) {
    return ferma(h_flex().id(id)).h(PULSANTE.piccolo + 4).px(SPAZIO.m).items_center().rounded(RAGGIO.controllo).border_1().border_color(t.input).bg(t.background)
      .child(Input.new(stato).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground));
  }

  versoLink(perche) { return (_e, cx) => { cx.spawn(async () => { await apriFile(perche.link); }); }; }

  // Una riga che si apre sul posto: chiusa mostra il commento sotto il nome, aperta il perché, il campo e le azioni.
  rigaPosto(t, { n, r }, { sel, scelte, idee, semplice }) {
    const d = this.scheda, su = this.notaDi === n, nota = this.note.righe[n];
    const a = d.azioni.find((x) => x.id === scelte[n]), idea = d.azioni.find((x) => x.id === idee[n]), perche = su ? spiega(d, this.sel) : null;
    return v_flex().flex_none().rounded(RAGGIO.riga).when(sel.has(n), (el) => el.bg(t.selected))
      .child(h_flex().id(`scheda-r-${n}`).px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.m + 2).items_center().cursor_pointer().rounded(RAGGIO.riga).text_size(TESTO.corpo).text_color(t.foreground)
        .when(!sel.has(n), (el) => el.hover((s) => s.bg(t.hover)))
        .on_click((_e, cx) => this.premiPosto(n, cx))
        .when(!semplice, (el) => el.child(div().id(`scheda-c-${n}`).on_mouse_down("left", (e, cx) => { this.premuto = e; cx.stop_propagation(); })
          .on_click((_e, cx) => this.premiPosto(n, cx, true)).child(this.casella(t, sel.has(n)))))
        .child(v_flex().flex_1().min_w(0)
          .child((su ? div().whitespace_normal() : div().truncate()).child(String(r[d.colonne[0].id] ?? "")))
          .when(Boolean(nota) && !su, (el) => el.child(div().id(`scheda-cm-${n}`).truncate().text_size(TESTO.etichetta).text_color(t.muted).child(`"${nota}"`))))
        .children(d.colonne.slice(1).map((col) => div().w(col.largo ?? 84).flex_none().truncate().text_color(t.muted).when(semplice || col.tipo === "numero", (x) => x.text_right())
          .child(col.tipo === "numero" ? numero(r[col.id]) : r[col.id] ?? "")))
        .when(d.azioni.length > 0, (el) => el.child(div().w(STATO).flex_none().truncate().text_right().text_color(!a ? t.dim : a.tono === "attenzione" ? pericolo(t) : t.accent)
          .child(a?.nome ?? (idea ? `${idea.nome}?` : "")))))
      .when(su, (el) => el.child(v_flex().px(SPAZIO.m).pb(SPAZIO.m + 2).gap(SPAZIO.m)
        .when(Boolean(perche?.perche), (x) => x.child(div().id("scheda-perche").whitespace_normal().text_size(TESTO.corpo).text_color(t.foreground).child(perche.perche)))
        .when(Boolean(perche?.link), (x) => x.child(h_flex().child(this.bottone(t, "scheda-link", `Apri ${perche.sito}`, this.versoLink(perche)))))
        .child(this.campoTesto(t, "scheda-nota", this.campo))
        .when(d.azioni.length > 0, (x) => x.child(h_flex().flex_wrap().gap(SPAZIO.s + 2).children(d.azioni.map((z) => this.bottone(t, `scheda-a-${z.id}`, z.nome,
          (_e, cx) => this.scegli(scelte[n] === z.id ? null : z.id, cx), { pieno: scelte[n] === z.id, attenzione: z.tono === "attenzione" })))))));
  }

  // Le righe della persona e il modo di aggiungerne. Non contano come scelte; un clic le corregge.
  righeMie(t) {
    const pre = this.pre, mie = this.mie(), i = this.st.scrivo;
    const campo = () => this.campoTesto(t, `scheda-${pre}riga-nuova`, this.nuova);
    return v_flex().flex_none().gap(SPAZIO.xs)
      .children(mie.map((x, j) => (i === j ? campo() : h_flex().id(`scheda-${pre}m-${j}`).px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.m + 2).items_center().cursor_pointer().rounded(RAGGIO.riga)
        .text_size(TESTO.corpo).text_color(t.foreground).hover((s) => s.bg(t.hover)).on_click((_e, cx) => this.scriviMia(j, cx))
        .child(div().flex_1().min_w(0).whitespace_normal().child(x))
        .child(div().flex_none().text_color(t.muted).child("tua"))
        .child(ferma(div().id(`scheda-${pre}mx-${j}`)).flex_none().cursor_pointer().tooltip("Togli la riga")
          .on_click((_e, cx) => { cx.stop_propagation(); this.st.scrivo = null; this.salvaMie(mie.filter((_x, k) => k !== j)); cx.notify(); })
          .child(svg(ICONA("x")).size(ICONA_MISURA.piccola).text_color(t.muted))))))
      .child(i !== null && i >= mie.length ? campo() : ferma(h_flex().id(`scheda-${pre}aggiungi`)).px(SPAZIO.m).py(SPAZIO.s + 2).gap(SPAZIO.s + 2).items_center().cursor_pointer().rounded(RAGGIO.riga)
        .text_size(TESTO.corpo).text_color(t.muted).hover((s) => s.bg(t.hover).text_color(t.foreground)).on_click((_e, cx) => this.scriviMia(mie.length, cx))
        .child(svg(ICONA("plus")).size(ICONA_MISURA.piccola).text_color(t.muted)).child("Aggiungi una riga"));
  }

  disegna(t) {
    const d = this.scheda, v = this.vista, scelte = this.scelte(), pre = this.pre;
    const l = mostra(d, v, scelte);
    const visti = l.map((x) => x.n);
    const sel = new Set(this.sel.righe);
    const tutte = visti.length > 0 && visti.every((n) => sel.has(n));
    const c = conti(d, scelte);
    const fatte = c.reduce((s, a) => s + a.quante, 0);
    const scelta = peso(d, this.sel.righe), perche = spiega(d, this.sel), conPerche = spiegata(d);
    const alto = righePerche(d, this.piena ? LETTERE.piena : LETTERE.lato) * PERCHE_RIGA;
    const posto = this.sulPosto(), semplice = posto && d.righe.length <= CERCA_DA && d.colonne.length <= 2 && !v.cerca, mie = this.mie().length;
    const conFiltri = filtriDi(d), idee = proposte(d), prese = daAccettare(d, scelte, visti), quante = Object.keys(prese).length;
    const nascoste = this.sel.righe.filter((n) => !visti.includes(n)).length;
    const cella = (col, i) => (el) => (i === 0 ? el.flex_1().min_w(0) : el.w(col.largo ?? 84).flex_none()).truncate()
      .when(col.tipo === "numero", (x) => x.text_right());

    const colonna = (col, i) => ferma(cella(col, i)(div().id(`scheda-${pre}col-${col.id}`))).cursor_pointer().hover((s) => s.text_color(t.foreground))
      .on_click((_e, cx) => {
        // primo clic: i numeri dal più grande, i testi dalla A; poi il contrario; poi l'ordine del file
        const primo = col.tipo === "numero";
        if (v.ordine !== col.id) { v.ordine = col.id; v.giu = primo; }
        else if (v.giu === primo) v.giu = !primo;
        else { v.ordine = null; v.giu = false; }
        cx.notify();
      })
      .child(`${col.nome}${v.ordine === col.id ? (v.giu ? " ↓" : " ↑") : ""}`);

    const riga = ({ n, r }) => {
      const a = d.azioni.find((x) => x.id === scelte[n]), idea = d.azioni.find((x) => x.id === idee[n]);
      return h_flex().w_full().h(RIGA).px(SPAZIO.m).gap(SPAZIO.m).items_center().cursor_pointer().rounded(RAGGIO.controllo)
        .when(sel.has(n), (el) => el.bg(t.selected)).when(!sel.has(n), (el) => el.hover((s) => s.bg(t.hover)))
        .text_size(TESTO.etichetta).text_color(t.foreground)
        .child(this.casella(t, sel.has(n)))
        .children(d.colonne.map((col, i) => cella(col, i)(div()).when(i > 0, (el) => el.text_color(t.muted))
          .child(col.tipo === "numero" ? numero(r[col.id]) : r[col.id] ?? "")))
        // la nota per intero dove c'è posto, nel pannello stretto il suo segno
        .child(this.piena ? div().flex_1().min_w(0).truncate().text_color(t.muted).child(this.note.righe[n] ?? "")
          : div().size(ICONA_MISURA.piccola).flex_none().when(Boolean(this.note.righe[n]), (el) => el.child(svg(ICONA("square-pen")).size(ICONA_MISURA.piccola).text_color(t.accent))))
        .child(div().w(STATO).flex_none().truncate().text_color(!a ? t.dim : a.tono === "attenzione" ? pericolo(t) : t.accent).child(a?.nome ?? (idea ? `${idea.nome}?` : "—")));
    };

    // un filtro per valore: un clic lo accende, un altro lo spegne
    const filtro = (id, testo, acceso, gira) => this.bottone(t, id, testo, (_e, cx) => { gira(); cx.notify(); }, { acceso });
    const filtri = conFiltri.flatMap((col) => valori(d, col.id).map((x, i) => filtro(`scheda-${pre}f-${col.id}-${i}`, String(x),
      v.filtri[col.id] === x, () => { v.filtri = { ...v.filtri, [col.id]: v.filtri[col.id] === x ? null : x }; })));
    const stati = [...c.map((a) => [a.id, `${a.nome} ${a.quante}${a.quante && a.somma ? ` · ${a.somma}` : ""}`]), ["nessuna", `Senza scelta ${d.righe.length - fatte}`]]
      .map(([id, testo]) => filtro(`scheda-${pre}s-${id}`, testo, v.stato === id, () => { v.stato = v.stato === id ? null : id; }));
    const testo = this.testoMessaggio(), troppo = testo.length > TESTO_SCHEDA_MAX, note = quanteNote(this.note);
    const pronto = Boolean(testo) && !troppo && !this.mando, primo = pronto && !this.mandata;
    const quanto = [quanti(fatte, "scelta", "scelte"), quanti(mie, "riga tua", "righe tue"), quanti(note, "commento", "commenti")].filter(Boolean).join(" · ");
    const semaforo = this.piena && window()?.platform === "macos" && !window()?.fullscreen;

    return v_flex().id(this.piena ? "schedapiena" : "scheda").track_focus(this.handle).size_full().when(this.piena, (el) => el.bg(t.chrome)).when(semaforo, (el) => el.pt(SEMAFORO))
      .on_key_down((e, cx) => {
        const m = e.modifiers ?? {};
        if (e.key === "a" && (m.platform || m.control)) this.sel = { righe: visti, ancora: visti[0] ?? null };
        else if (e.key === "escape" && this.st.scrivo !== null) this.st.scrivo = null;
        else if (e.key === "escape" && this.sel.righe.length) this.sel = { righe: [], ancora: null };
        else return;
        this.punta();
        cx.stop_propagation();
        cx.notify();
      })
      .when(!semplice || Boolean(d.sotto), (tutto) => tutto.child(v_flex().flex_none().px(MARGINE + SPAZIO.m).pt(SPAZIO.l).pb(semplice ? 0 : SPAZIO.m).gap(SPAZIO.m)
        .when(this.piena, (el) => el.child(h_flex().items_center().gap(SPAZIO.m)
          .child(div().id(`scheda-${pre}titolo`).flex_1().min_w(0).truncate().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child(d.titolo))
          .child(this.bottone(t, `scheda-${pre}laterale`, "Riporta di lato", () => this.chiudi()))))
        .when(Boolean(d.sotto), (el) => el.child(div().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted).child(d.sotto)))
        .when(d.righe.length > CERCA_DA || Boolean(v.cerca), (el) => el.child(h_flex().id(`scheda-${pre}cerca`).h(PULSANTE.piccolo + 2).px(SPAZIO.m).gap(SPAZIO.s).items_center().rounded(RAGGIO.controllo).border_1().border_color(t.border).bg(t.background)
          .child(svg(ICONA("search")).size(ICONA_MISURA.piccola).flex_none().text_color(t.dim))
          .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.etichetta).text_color(t.foreground))))
        .when(filtri.length > 0, (el) => el.child(h_flex().flex_wrap().gap(SPAZIO.s).children(filtri)))
        .when(!semplice && d.azioni.length > 0, (el) => el.child(h_flex().flex_wrap().gap(SPAZIO.s).children(stati)))))
      .when(!semplice, (tutto) => tutto.child(h_flex().flex_none().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s).gap(SPAZIO.m).items_center().border_b(1).border_color(t.border)
        .text_size(TESTO.nota).text_color(t.muted)
        .child(ferma(div().id(`scheda-${pre}tutte`)).cursor_pointer().child(this.casella(t, tutte))
          .on_click((_e, cx) => { this.sel = { righe: tutte ? [] : visti, ancora: null }; this.punta(); cx.notify(); }))
        .children(d.colonne.map(colonna))
        .when(!posto, (el) => el.child(this.piena ? div().flex_1().min_w(0).child("Commento") : div().w(ICONA_MISURA.piccola).flex_none()))
        .when(d.azioni.length > 0, (el) => el.child(div().w(STATO).flex_none().when(posto, (x) => x.text_right()).child("Scelta")))))
      .child(div().id(`scheda-${pre}elenco`).flex_1().min_h(0).px(MARGINE).py(SPAZIO.s)
        .on_mouse_down("left", (e, cx) => { this.premuto = e; cx.stop_propagation(); })
        .child(posto ? v_flex().id("scheda-posto").size_full().overflow_y_scroll().track_scroll(this.st.scroll).gap(SPAZIO.xs)
          .children(l.map((x) => this.rigaPosto(t, x, { sel, scelte, idee, semplice })))
          .when(!l.length, (el) => el.child(div().p(SPAZIO.m).text_size(TESTO.corpo).text_color(t.muted).child("Nessuna riga con questi filtri.")))
          .child(this.righeMie(t))
          : l.length
          ? uniform_list(`scheda-${pre}righe`, l.length, (i) => String(l[i].n), (tratto) => l.slice(tratto.start, tratto.end).map(riga)).size_full()
            .on_item_click((k, cx) => this.premi(Number(k), cx))
          : div().p(SPAZIO.m).text_size(TESTO.corpo).text_color(t.muted).child("Nessuna riga con questi filtri.")))
      .when(!posto, (el) => el.child(div().id(`scheda-${pre}mie`).flex_none().max_h(MIE_ALTO).overflow_y_scroll().px(MARGINE).child(this.righeMie(t))))
      .child(v_flex().flex_none().px(MARGINE + SPAZIO.m).py(SPAZIO.l).gap(SPAZIO.m).border_t(1).border_color(t.border)
        .when(!posto || scelta.quante > 1, (el) => el.child(h_flex().gap(SPAZIO.m).items_center().when(conPerche && !posto, (x) => x.min_h(PULSANTE.piccolo))
         .child(div().id(`scheda-${pre}selezione`).flex_1().min_w(0).whitespace_normal().text_size(TESTO.etichetta).text_color(nascoste ? t.blocked : t.muted)
          .child(scelta.quante ? `${scelta.quante === 1 ? d.righe[this.sel.righe[0] - 1]?.[d.colonne[0].id] : `${scelta.quante} selezionate`}${scelta.somma ? ` · ${scelta.somma}` : ""}${nascoste ? ` · ${nascoste} fuori dai filtri` : ""}`
            : conPerche ? "Clicca una riga per leggere il perché e lasciare un commento."
            : "Seleziona le righe: Shift per un intervallo, Cmd o Ctrl per aggiungerne. Con una sola puoi lasciare un commento."))
         .when(!posto && Boolean(perche?.link), (x) => x.child(this.bottone(t, `scheda-${pre}link`, `Apri ${perche.sito}`, this.versoLink(perche))))))
        .when(!posto && alto > 0, (el) => el.child(div().id(`scheda-${pre}posto`).h(alto).max_w(PERCHE_LARGO).overflow_y_scroll()
          .when(Boolean(perche?.perche), (x) => x.child(div().id(`scheda-${pre}perche`).whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(perche.perche)))))
        .when(!posto && this.notaDi !== null, (el) => el.child(this.campoTesto(t, `scheda-${pre}nota`, this.campo)))
        .when(!posto && conPerche && this.notaDi === null, (el) => el.child(div().h(PULSANTE.piccolo + 4)))
        .when(d.azioni.length > 0 && (!posto || scelta.quante > 1), (tutto) => tutto.child(h_flex().flex_wrap().gap(SPAZIO.s)
          .children(d.azioni.map((a) => this.bottone(t, `scheda-${pre}a-${a.id}`, a.nome, (_e, cx) => this.scegli(a.id, cx), { spento: !scelta.quante, attenzione: a.tono === "attenzione" })))
          .child(this.bottone(t, `scheda-${pre}a-nessuna`, "Togli scelta", (_e, cx) => this.scegli(null, cx), { spento: !scelta.quante }))))
        .when(quante > 0, (el) => el.child(h_flex().child(this.bottone(t, `scheda-${pre}accetta`, quante === 1 ? "Accetta la proposta" : `Accetta le ${quante} proposte`, (_e, cx) => this.accetta(prese, cx)))))
        .child(this.campoTesto(t, `scheda-${pre}generale`, this.generale))
        .child(ferma(h_flex().id(`scheda-${pre}manda`)).h(PULSANTE.grande).items_center().justify_center().rounded(RAGGIO.riga)
          .text_size(TESTO.riga).font_semibold().bg(primo ? t.accent : t.raised).text_color(primo ? t.accent_foreground : pronto ? t.foreground : t.dim)
          .when(pronto, (el) => el.cursor_pointer().hover((s) => s.opacity(0.9)).on_click((_e, cx) => this.manda(cx)))
          .child(this.mando ? "Mando…" : this.mandata ? "Mandata · Manda di nuovo" : this.persa ? `Riprova · ${quanto}` : quanto ? `Manda ad Arturo · ${quanto}` : "Manda ad Arturo"))
        .when(troppo || Boolean(this.persa), (el) => el.child(div().id(`scheda-${pre}guaio`).whitespace_normal().text_size(TESTO.nota).text_color(t.blocked)
          .child(troppo ? `Troppo lungo: ${testo.length} caratteri su ${TESTO_SCHEDA_MAX}. Accorcia i commenti.` : this.persa))));
  }
}

// La stessa scheda grande quanto la finestra (24/12/2026, #7805): un dialogo, aperto da apriPiena.
export class SchedaPiena extends Laterale {
  init(_p, cx) {
    this.piena = true;
    this.da = props().da;  // filtri, ordine e selezione del pannello
    this.comincia(cx);
    cx.timer.after(150, () => this.handle.focus());
  }

  misura() {}
  largo() { return this.larga; }
  chiudi() { closeOverlay(props().overlay); }

  // Passa di qui ogni chiusura, anche Esc: il pannello riprende da dove si è arrivati.
  close() {
    if (!this.scheda) return;
    this.salvaNote();
    setShared("arturo.scheda.torna", { chiave: this.mia(), vista: this.vista, sel: this.sel, mandata: this.mandata, mando: this.mando, quando: Date.now() });
  }

  // la larghezza in px del layout, per sapere se un clic cade sulla casella: qui non la dà il nodo "pannello"
  render() { return (this.scheda ? this.disegna(theme()) : v_flex().id("schedapiena").size_full().bg(theme().chrome)).on_size_change((m) => { this.larga = m.width; }); }
}
