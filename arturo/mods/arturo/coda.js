// La Coda delle decisioni (#5720, step 3 del piano della Coda di Volta, 15/11/2026): al posto del
// terminale, tutto ciò che le sessioni e i task aspettano dalla persona, di ogni macchina.
// Dal 18/11/2026 è un elenco e non più una carta per volta (richiesta: "non mi permette di capire chiaramente
// quali sono le cose pending, come nella schermata Su cosa lavorare"): i gruppi per chi agisce come nella
// checklist (gruppoCarta di sessioni.js), una riga per carta con le opzioni in pulsanti fitti, e la riga
// scelta aperta con la domanda intera, le prove e i gesti. Le carte le mette in ordine la barra (volta.js,
// shared arturo.coda, carte() e ordineCoda() di sessioni.js); ⌘J scrive il segno arturo.coda.apri
// (barra.js) e la vista riparte dalla prima riga.
// Tasti sulla riga scelta: ↑↓ scelgono la riga, 1-6 un'opzione, Invio la raccomandata, T apre la sessione,
// F Già fatto, X Scarta, N (o R) Note, C il commento sul pulsante sotto il cursore (16/11/2026: Tab lo prende
// il motore per il fuoco), Esc torna al terminale. Le decisioni dei tasti stanno in sessioni.js (tastoCoda),
// senza Herdr. Le prove (screenshot, video) arrivano qui con volta_carte.py: Herdr mostra solo le immagini
// dentro la cartella dell'app.
// Dal 20/11/2026 è l'Orchestratore (Fase 2 del piano dell'Orchestratore, #6185): in cima tutte le sessioni per
// stato (ti aspettano, lavorano, aspettano un comando, errori), sotto i gruppi di prima e in fondo i permessi
// approvati da Arturo oggi (gruppiOrchestra di sessioni.js, shared arturo.orchestra di codasposta.js). Su una riga di
// sessione Invio o T aprono la scheda; Maiusc+G due volte spegne o accende il giudice dei permessi sulle macchine
// che rispondono. Dal 22/11/2026 (step 2 del piano dell'Orchestratore) in più "Non rispondono", chiuso di serie,
// e una riga cambiata sotto il cursore ferma i tasti che agiscono finché la persona non si muove.
// Dal 22/11/2026 (step 4, #5501) un permesso si approva (1) o si nega (2) dalla sua carta; sulla riga di una
// sessione N le scrive e M apre il suo menu; in testa lo stato delle macchine.
// Dal 22/11/2026 (step 5) si chiama Direttore e si capisce senza istruzioni: la riga scelta ha un solo pulsante
// forte che dice l'azione (azioniCarta di sessioni.js), i tasti stanno nei pulsanti e non più in una riga in
// testa, ogni gruppo dice cosa c'è dentro, la carta di un permesso mostra il comando intero, e il pannello Da
// fare si nasconde mentre il Direttore è aperto (pannelloConCoda di tessere.js).
// Dal 10/12/2026 il Direttore è stretto: zero aperture nel registro dal 7/12, e 38 voci su 42 erano task già in
// Da fare. Restano le sessioni di tutte le macchine ferme su di te (Ti aspettano, Errori, Hanno finito da meno di
// 12 ore, Non rispondono chiuso); task, bozze, "Lavorano", i permessi approvati e "+ Compito" escono. Il segno
// nella barra di stato (segnoDirettore di sessioni.js, testata.js) le conta e sparisce a zero.

import { div, image, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input, ScrollHandle } from "gpui-base";
import { theme, shared, run, exec, appHome, notify, layout, readTextFile, writeTextFile } from "herdr";
import { ICONA, punto, tasti, colore } from "./comuni.js";
import { terminale } from "./casa.js";
import { config, apriFile, nomeMacchina, registra } from "./dati.js";
import { passoCoda, cartaDavanti, tipoProva, copiaProva, comandoRisposta, daQuanto, nomeProgetto, testoPiano, etichettaOpzione, CODA_OPZIONI } from "./sessioni.js";
import { comandoGesto, comandoChecklist, comandoRiga, campoSpostato, NOTE, GIA_FATTO, SCARTA, UMANI } from "./sessioni.js";

// I nomi da mostrare dei tipi di carta che solo la persona può chiudere (UMANI di sessioni.js): il segno della
// riga dice "Solo tu: codice di accesso", mai il nome interno (#7139).
export const NOMI_UMANI = { otp: "codice di accesso", oauth: "accesso a un servizio", invio: "invio", pagamento: "pagamento",
  segreto: "password", gesto: "un gesto a mano" };
import { sezioniDirettore, ordineSezioni, rapidiRiga, toccoDoppio, vistaDopo, VISTE_DIRETTORE, SENZA } from "./sessioni.js";
import { gruppiOrchestra, tastoOrchestra, dettaglioRiga, CHIUSI_DI_SERIE, FUORI_CONTO, rigaCambiata, tastoFermo, toccoGiudice } from "./sessioni.js";
import { azioniCarta, comandoPermesso, motivoPermesso, DENTRO_GRUPPO, gruppoCarta } from "./sessioni.js";
import { codaMostrata, pannelloConCoda } from "./tessere.js";
import { SPAZIO, TESTO, RAGGIO, PULSANTE, ICONA_MISURA, PALLINO } from "./misure.js";
import { tettoDi, entroDi, daCopiare, PROVA_RIPROVA_MS, chiudiCon } from "./sessioni.js";

// Altezza massima di uno screenshot nella riga aperta: il resto della riga deve restare in vista.
const PROVA_H = 300;
// il conto di un gruppo con una sola riga, nella testata del Direttore (nomi di GRUPPI_ORCHESTRA)
const SINGOLARE = { "Ti aspettano": "ti aspetta", "Errori": "errore", "Hanno finito": "ha finito", "Non rispondono": "non risponde" };
// Il rientro di tutto ciò che sta sotto il titolo: pallino più il suo spazio.
const RIENTRO = PALLINO + SPAZIO.m + 2;
// I pulsanti della riga di sessione scelta, dopo Apri: per comando rapido (rapidiRiga) l'id, il testo e il tasto.
// Gli id restano scritti per intero: lo strumento note li nomina (NOMI_ELEMENTO di nota.js, HZ217).
const PULSANTI_SESSIONE = {
  scrivi: ["coda-scrivi", "Scrivi", "N"], stop: ["coda-stop", "Ferma", null],
  chiudi: ["coda-chiudi", "Chiudi con /fine", null], menu: ["coda-menu", "Menu", "M"],
};

// Il nodo `id` nell'albero del layout vivo, o null (come trova() di testata.js).
// Gli eventi d'uso del Direttore (#7318): l'apertura, la vista e ciò che la persona preme, mai il testo
// scritto. Servono a capire quali pulsanti si usano: l'analisi del 7/12/2026 non trovava niente del Direttore
// nel registro e non poteva togliere né tenere un pulsante con i dati.
export const usoDirettore = (azione, campi = {}) => registra("direttore", { azione, ...campi });

function nodoDi(n, id) {
  if (n?.id === id) return n;
  for (const c of n?.children ?? []) { const x = nodoDi(c, id); if (x) return x; }
  return null;
}

export class Coda {
  init(_p, cx) {
    this.at = 0;
    this.chiave = null;   // la riga scelta, per chiave: l'elenco cambia sotto, la scelta resta
    this.scrivo = null;   // il campo aperto: { gesto } (N apre la nota, C il commento del pulsante sotto il cursore)
    this.sopra = null;    // il gesto del pulsante sotto il cursore (on_hover), per C
    this.copie = {};      // destinazione -> "copio" | "ok" | messaggio d'errore
    this.giri = {};       // destinazione -> { n, dopo }: le copie partite e da quando si riprova (daCopiare)
    this.chiusi = new Set(CHIUSI_DI_SERIE);   // i gruppi chiusi, per chiave: i permessi approvati di serie
    this.cambiata = false;  // la riga sotto il cursore è cambiata senza un tasto: Invio e 1-6 aspettano un passo
    this.toccoG = null;     // l'ora del primo Maiusc+G: il secondo entro 2 s cambia il giudice
    this.vista = "stato";   // per stato o per progetto (P, l'interruttore in testata): resta in direttore.json
    this.sotto = null;      // la riga sotto il puntatore: mostra i comandi rapidi al posto dello stato
    this.toccoQ = null;     // il primo clic su un comando rapido che vuole il secondo (Chiudi con /fine)
    this.scroll = ScrollHandle.new();
    this.py = "python3";
    this.script = `${appHome()}/mods/arturo/volta_carte.py`;
    this.aperta = shared("arturo.coda.apri") ?? 0;
    usoDirettore("apri", { come: "prima" });
    this.input = InputState.new({ placeholder: "Scrivi e premi Invio" });
    this.input.on("submit", () => {
      const c = this.davanti();
      const testo = this.input.value().trim();
      const gesto = this.scrivo?.gesto ?? NOTE;
      if (campoSpostato(this.scrivo, c)) {
        notify({ title: "La riga è cambiata", body: "Sotto il cursore adesso c'è un'altra riga: il testo resta nel campo. Torna sulla riga giusta e premi Invio.", level: "info", timeout: 5000 });
        return;
      }
      // su una riga di sessione (N, step 4 del piano) il testo va alla sessione come una risposta della Coda
      if (c?.vista === "sessione") { if (testo) this.scriviRiga(c.sessione, testo); return; }
      if (c && (testo || gesto !== NOTE)) this.esegui(c, gesto, testo);
    });
    this.handle = cx.focus_handle();
    cx.spawn(async () => { try { this.py = (await config()).arturo[0]; } catch { /* resta python3 */ } });
    cx.spawn(async (cx) => {
      try {
        const v = JSON.parse((await readTextFile(this.fileVista())) || "{}")?.vista;
        if (VISTE_DIRETTORE.includes(v) && v !== this.vista) { this.vista = v; cx.notify(); }
      } catch { /* resta per stato */ }
    });
    // La parte nasce la prima volta che si mostra, cioè al primo ⌘J: la tastiera va subito all'elenco.
    cx.timer.after(150, () => this.handle.focus());
    // ⌘J scrive arturo.coda.apri: prima riga, niente risposta libera, tastiera sull'elenco. La parte
    // resta viva anche nascosta (figlio di uno stack), come la casa: basta guardare il segno.
    // Il segno si guarda 5 volte al secondo; il layout, che copia tutto l'albero, una volta al secondo e
    // a ogni ⌘J subito e al giro dopo, quando layout.select è arrivato di sicuro (revisione 1/12/2026, P6, #7035).
    let giri = 0;
    cx.timer.every(200, (cx) => {
      const a = shared("arturo.coda.apri") ?? 0;
      if (a !== this.aperta) { this.pannello(); giri = 4; } else if (++giri >= 5) { giri = 0; this.pannello(); }
      if (a === this.aperta) return;
      this.aperta = a;
      usoDirettore("apri");
      this.at = 0;
      this.chiave = null;
      this.cambiata = false;
      this.scrivo = null;
      this.input.set_value("");
      this.handle.focus();
      this.scroll.scroll_to_item(0);
      cx.notify();
    });
  }

  // Il pannello Da fare: nascosto mentre il Direttore è aperto, com'era all'uscita (pannelloConCoda).
  pannello() {
    const lay = layout();
    if (!lay) return;
    const ora = codaMostrata(lay);
    const p = nodoDi(lay, "pannello");
    if (!p) return;
    const d = pannelloConCoda(Boolean(this.mostrata), ora, Boolean(p.hidden), this.pannelloMio);
    this.mostrata = ora;
    this.pannelloMio = d.mio;
    if (d.fai) run(d.fai, { id: "pannello" });
  }

  // I gruppi dell'Orchestratore: le carte della Coda e le righe delle sessioni (shared di volta.js).
  gruppi() {
    const l = shared("arturo.coda");
    const o = shared("arturo.orchestra");
    return gruppiOrchestra(Array.isArray(l) ? l : [], Array.isArray(o?.righe) ? o.righe : []);
  }

  // Le due liste (Sessioni, Compiti), per stato o per progetto (sezioniDirettore di sessioni.js).
  sezioni() {
    return sezioniDirettore(this.gruppi(), this.vista);
  }

  // Le righe nell'ordine dell'elenco: per sezione e per gruppo, senza quelli chiusi.
  elenco() {
    return ordineSezioni(this.sezioni(), this.chiusi);
  }

  // Dove resta la vista scelta, fra un riavvio e l'altro.
  fileVista() {
    return `${appHome()}/direttore.json`;
  }

  // P o l'interruttore: per stato o per progetto. La scelta resta, la riga scelta pure (per chiave).
  giraVista(cx, v = vistaDopo(this.vista)) {
    if (v === this.vista) return;
    this.vista = v;
    usoDirettore("vista", { vista: v });
    this.seguiScelta = true;
    cx.notify();
    cx.spawn(async () => {
      try {
        const prima = await readTextFile(this.fileVista()).catch(() => null);
        await writeTextFile(this.fileVista(), JSON.stringify({ vista: v }) + "\n", prima ?? null);
      } catch { /* la vista vale fino al riavvio */ }
    });
  }

  // La riga sotto il puntatore, per i comandi rapidi.
  passaRiga(k, dentro, cx) {
    if (dentro && this.sotto !== k) { this.sotto = k; cx.notify(); }
    else if (!dentro && this.sotto === k) { this.sotto = null; cx.notify(); }
  }

  // Un comando rapido (rapidiRiga di sessioni.js) sulla riga `r`. Chiudi con /fine vuole il secondo clic.
  rapido(r, q, cx) {
    usoDirettore("rapido", { gesto: q.verbo ?? q.id ?? q.gesto, tipo: r.vista ?? "carta" });
    if (q.conferma) {
      const tt = toccoDoppio(this.toccoQ, `${r.chiave}|${q.id}`);
      this.toccoQ = tt.prima;
      cx.notify();
      if (!tt.fai) { cx.timer.after(2100, (cx) => cx.notify()); return; }
    }
    if (q.gesto === "apri") return this.apri(r);
    if (q.gesto === "menu") return this.menu(r);
    if (q.gesto === "verbo") return run(`arturo.volta-gesto-${q.verbo}-${r.sessione}`);
    if (q.gesto === "opzione") return this.rispondi(r, String((r.opzioni ?? [])[q.i] ?? ""));
    if (q.gesto === "scrivi" || q.gesto === NOTE) {
      this.scegli(r, cx);
      this.apriCampo(NOTE);
      return cx.notify();
    }
    if (q.gesto === GIA_FATTO || q.gesto === SCARTA) return this.esegui(r, q.gesto);
  }

  // Il dove di una riga compatta: per progetto il nome del progetto lo dice già il gruppo, e la riga lo salta.
  dovePiano(testo, r) {
    if (this.vista !== "progetto") return testo;
    const p = `${r.progetto ? nomeProgetto(r.progetto) : SENZA} · `;
    return testo.startsWith(p) ? testo.slice(p.length) : testo;
  }

  // Il secondo clic che manca su un comando rapido, per l'etichetta "Clicca ancora".
  attende(r, q) {
    const p = this.toccoQ;
    return Boolean(q.conferma) && Boolean(p) && p.chiave === `${r.chiave}|${q.id}` && Date.now() - p.ora <= 2000;
  }

  // La riga sotto il cursore. Se è cambiata senza un tasto (rigaCambiata di sessioni.js: una riga di sessione
  // diventata carta, una riga sparita), Invio e 1-6 restano fermi finché la persona non si muove.
  davanti() {
    const l = this.elenco();
    const prima = this.chiave;
    this.at = cartaDavanti(l, prima, this.at);
    const c = l[this.at] ?? null;
    this.chiave = c?.chiave ?? null;
    if (rigaCambiata(prima, this.chiave)) this.cambiata = true;
    return c;
  }

  // Sceglie una riga col clic: la riga si apre, la tastiera resta sull'elenco.
  scegli(c, cx) {
    this.cambiata = false;
    if (this.chiave === c.chiave) return cx.notify();
    usoDirettore("scegli", { tipo: c.vista ?? "carta" });
    this.chiave = c.chiave;
    this.scrivo = null;
    this.input.set_value("");
    this.handle.focus();
    cx.notify();
  }

  // La risposta va alla barra, che la porta alla sessione (rispondiCoda di giudice.js). La riga dopo prende il
  // suo posto: la carta risposta sparisce quando la sessione riparte.
  rispondi(c, testo) {
    this.scrivo = null;
    this.input.set_value("");
    this.chiave = null;
    run(comandoRisposta(c.chiave, testo));
  }

  // N sulla riga di una sessione: il comando della riga, l'unico che parte senza carta (#7322).
  scriviRiga(sessione, testo) {
    this.scrivo = null;
    this.input.set_value("");
    this.chiave = null;
    run(comandoRiga(sessione, testo));
  }

  // Un gesto (Già fatto, Scarta, Note, o un'opzione) col commento: gestoDaCoda di giudice.js lo esegue.
  esegui(c, gesto, commento = "") {
    this.scrivo = null;
    this.input.set_value("");
    this.chiave = null;
    run(comandoGesto(c.chiave, gesto, commento));
  }

  // Il campo: N apre la nota, C il commento per il gesto sotto il cursore.
  apriCampo(gesto) {
    this.scrivo = { gesto, chiave: this.davanti()?.chiave ?? null };
    this.input.focus();
  }

  // Il pulsante sotto il cursore, per C.
  // Ridisegna solo se cambia il pulsante: ogni confine ridisegnava tutto il Direttore (12/12/2026).
  passa(gesto, dentro, cx) {
    const prima = this.sopra;
    if (dentro) this.sopra = String(gesto);
    else if (this.sopra === String(gesto)) this.sopra = null;
    if (this.sopra !== prima) cx.notify();
  }

  // T: la sessione nella sua scheda, con lo stesso gesto del clic sull'elenco. Su una carta UF (#5722) è
  // il gesto Apri: Claude sul task, Gmail per una bozza.
  apri(c) {
    if (c.origine === "uf") return this.rispondi(c, "Apri");
    terminale();
    // una riga di sessione o di permesso porta la chiave della sessione in `sessione`
    run(`arturo.volta-${c.vista ? c.sessione : c.chiave}`);
  }

  // M su una riga di sessione: il menu del tasto destro (Ferma, Sposta, Chiudi…), da menusessione.js.
  menu(r) {
    run(`arturo.volta-menu-${r.sessione}`);
  }

  // Apre o chiude un gruppo.
  giraGruppo(k, cx) {
    if (this.chiusi.has(k)) this.chiusi.delete(k);
    else this.chiusi.add(k);
    cx.notify();
  }

  // Le prove della riga scelta, copiate nella cartella dell'app. Una copia fallita riparte dopo
  // PROVA_RIPROVA_MS, al più PROVA_TENTATIVI volte (daCopiare di sessioni.js, #6112).
  copiaProve(c, cx) {
    for (const p of (c?.prove ?? []).slice(0, 4)) {
      const dest = copiaProva(c, p);
      if (!dest || !daCopiare(this.copie[dest], this.giri[dest])) continue;
      const giro = (this.giri[dest] = { n: (this.giri[dest]?.n ?? 0) + 1, dopo: 0 });
      this.copie[dest] = "copio";
      cx.spawn(async (cx) => {
        let esito;
        try {
          const r = await exec(this.py, [this.script, ...entroDi("prova"), "prova", c.host ?? "qui", String(p), `${appHome()}/${dest}`], { timeout: tettoDi("prova") });
          const d = JSON.parse(String(r.stdout ?? "").trim().split("\n").pop() || "{}");
          esito = d.ok ? "ok" : d.errore || "la copia non è riuscita";
        } catch (e) {
          esito = `la copia non è riuscita: ${String(e?.message ?? e).slice(0, 80)}`;
        }
        // l'errore resta scritto sulla riga; dopo l'attesa la vista si ridisegna e copiaProve riprova
        if (esito !== "ok") giro.dopo = Date.now() + PROVA_RIPROVA_MS;
        this.copie[dest] = esito;
        cx.notify();
        if (esito === "ok") return;
        await cx.sleep(PROVA_RIPROVA_MS);
        cx.notify();
      });
    }
  }

  tasto(e, c, n, cx) {
    if (this.scrivo) {
      if (e.key !== "escape") return;
      this.scrivo = null;
      cx.stop_propagation();
      return cx.notify();
    }
    const a = tastoOrchestra(e.key, c, e.modifiers);
    if (!a) return;
    cx.stop_propagation();
    // le frecce no: una per riga riempirebbero il registro senza dire niente sui pulsanti
    if (a.azione !== "salta" && a.azione !== "indietro") usoDirettore("tasto", { tasto: a.azione, gesto: a.gesto, tipo: c?.vista ?? "carta" });
    if (this.cambiata && tastoFermo(a)) {
      notify({ title: "La riga è cambiata", body: "Sotto il cursore adesso c'è un'altra riga: sceglila con le frecce o col clic, poi rispondi.", level: "info", timeout: 4000 });
      return cx.notify();
    }
    if (a.azione === "giudice") {
      const t = toccoGiudice(this.toccoG);
      this.toccoG = t.prima;
      if (t.fai) return run("arturo.giudice");
      return notify({ title: "Giudice dei permessi", body: "Premi di nuovo Maiusc+G entro 2 secondi per cambiarlo.", level: "info", timeout: 2000 });
    }
    if (a.azione === "esci") return terminale();
    if (a.azione === "vista") return this.giraVista(cx);
    if (a.azione === "rispondi") return this.rispondi(c, a.testo);
    if (a.azione === "apri") return this.apri(c);
    if (a.azione === "scrivi") { this.apriCampo(NOTE); return cx.notify(); }
    if (a.azione === "menu") return this.menu(c);
    if (a.azione === "gesto") return this.esegui(c, a.gesto);
    if (a.azione === "commenta") {
      if (!this.sopra) return;
      this.apriCampo(this.sopra);
      return cx.notify();
    }
    if (a.azione === "salta" || a.azione === "indietro") {
      this.at = passoCoda(this.at, a.azione === "salta" ? 1 : -1, n);
      this.chiave = this.elenco()[this.at]?.chiave ?? null;
      this.cambiata = false;
      this.seguiScelta = true;
      cx.notify();
    }
  }

  render(cx) {
    const t = theme();
    const gruppi = this.gruppi();
    const sezioni = sezioniDirettore(gruppi, this.vista);
    const l = ordineSezioni(sezioni, this.chiusi);
    const c = this.davanti();
    if (c && !c.vista) this.copiaProve(c, cx);
    // L'elenco ha figli piatti (sezioni, gruppi e righe), così scroll_to_item porta in vista la riga scelta.
    const figli = [];
    let scelta = -1;
    for (const s of sezioni) {
      figli.push(this.testaSezione(t, s));
      if (this.chiusi.has(s.chiave)) continue;
      for (const g of s.gruppi) {
        figli.push(this.intestazione(t, g));
        if (this.chiusi.has(g.chiave)) continue;
        for (const x of g.carte) {
          if (c && x.chiave === c.chiave) scelta = figli.length;
          const su = Boolean(c) && x.chiave === c.chiave;
          // per progetto la riga dice il suo stato, che l'intestazione non dice più
          const stato = g.stati?.[x.chiave] ?? null;
          figli.push(x.vista === "sessione" ? this.rigaSessione(t, x, su) : x.vista === "giudizio" ? this.rigaGiudizio(t, x, su) : this.riga(t, x, su, stato));
        }
      }
    }
    if (this.seguiScelta && scelta >= 0) { this.seguiScelta = false; this.scroll.scroll_to_item(scelta); }
    const quante = gruppi.reduce((n, g) => n + g.carte.length, 0);
    return v_flex().id("coda").track_focus(this.handle).size_full().bg(t.background).rounded(RAGGIO.riquadro)
      .border_1().border_color(t.border).overflow_hidden()
      .on_key_down((e, cx) => this.tasto(e, c, l.length, cx))
      .child(this.testa(t, gruppi, quante))
      .child(quante
        ? v_flex().id("coda-corpo").flex_1().overflow_y_scroll().track_scroll(this.scroll)
          .px(SPAZIO.l).pb(SPAZIO.xl).children(figli)
        : div().id("coda-corpo").flex_1().child(this.vuota(t)));
  }

  // La testata (step 5 del piano, 22/11/2026): il nome e quante righe chiedono uno sguardo, + Compito; sotto il
  // conto per gruppo; poi le macchine (chi risponde, chi decide i permessi) e a destra i sì di oggi col pulsante
  // che cambia chi decide. Niente riga dei tasti: i tasti stanno nei pulsanti. Se il capo l'ha contata (#5723),
  // la quota di raccomandazioni accettate.
  testa(t, gruppi, quante) {
    const misura = shared("arturo.coda.misura");
    const o = shared("arturo.orchestra");
    // le sessioni di una macchina che non risponde e i permessi già approvati non chiedono niente
    const daGuardare = gruppi.filter((g) => !FUORI_CONTO.includes(g.chiave));
    // al singolare come il segno della barra (segnoDirettore): "1 ha finito", non "1 hanno finito" (10/12/2026)
    const conti = daGuardare.map((g) => `${g.carte.length} ${(g.carte.length === 1 && SINGOLARE[g.nome]) || g.nome.toLowerCase()}`).join(" · ");
    const gd = o?.giudice;
    const mm = Array.isArray(o?.macchine) ? o.macchine : [];
    const si = Number(o?.si) || 0;
    const nGuardare = daGuardare.reduce((n, g) => n + g.carte.length, 0);
    // la vista compatta (22/11/2026): nome, conti, interruttore e + Compito su una riga; sotto, in piccolo, le
    // macchine e chi decide i permessi
    return v_flex().flex_none().px(SPAZIO.xl).pt(SPAZIO.l).pb(SPAZIO.m).gap(SPAZIO.xs).border_b(1).border_color(t.border)
      .child(h_flex().gap(SPAZIO.l).items_center()
        .child(div().flex_none().font_family("Arturo Archivo").text_size(TESTO.testata).text_color(t.foreground).child("Direttore"))
        .child(div().id("coda-conti").flex_1().min_w(0).truncate().text_size(TESTO.etichetta).text_color(t.muted)
          .child(quante > 0 ? (nGuardare > 0 ? conti : "Niente da guardare adesso") : ""))
        // dal 10/12/2026 niente "+ Compito": il Direttore tiene solo le sessioni ferme su di te
        .child(this.interruttore(t)))
      // lo stato delle macchine (step 4 del piano): chi risponde, da quando no, chi decide i permessi; a destra i
      // sì di Arturo oggi e il pulsante che cambia chi decide (Maiusc+G due volte da tastiera, toccoGiudice)
      .when(mm.length > 0 || Boolean(gd), (el) => el.child(h_flex().id("coda-macchine").gap(SPAZIO.l).items_center()
        .children(mm.map((m, i) => h_flex().id(`coda-m-${i}`).flex_none().gap(SPAZIO.s + 2).items_center()
          .child(punto(m.accesa ? t.done ?? t.accent : m.spenta ? t.dim : t.blocked, PALLINO))
          .child(div().text_size(TESTO.nota).text_color(m.accesa ? t.muted : m.spenta ? t.dim : t.blocked).child(m.testo))))
        .child(div().flex_1())
        .when(Boolean(gd), (e) => e.child(div().flex_none().text_size(TESTO.nota).text_color(t.dim)
          .child(si === 1 ? "1 permesso approvato oggi" : `${si} permessi approvati oggi`)))
        .when(Boolean(gd), (e) => e.child(this.quieto(t, "coda-giudice", gd.accese ? "Decidi tu i permessi" : "Lascia i permessi ad Arturo", "⇧G ⇧G",
          () => { usoDirettore("giudice"); run("arturo.giudice"); }, "Anche da tastiera: Maiusc+G due volte")))))
      .when(typeof misura === "string" && misura.length > 0, (el) => el.child(div().text_size(TESTO.nota).text_color(t.dim).child(misura)));
  }

  // Lo stato vuoto dice cosa fare. Prima della prima lettura (il mod appena ricaricato, 22/11/2026) non dice
  // "nessuna sessione": arturo.orchestra non c'è ancora, e codasposta.js lo scrive solo dopo aver letto l'elenco.
  vuota(t) {
    const letto = shared("arturo.orchestra") != null;
    return v_flex().id("coda-vuota").w_full().pt(SPAZIO.xxl * 2).items_center().gap(SPAZIO.l)
      .when(letto, (el) => el.child(svg(ICONA("circle-check")).size(40).text_color(t.done ?? t.accent)))
      .child(div().text_size(TESTO.testata).text_color(t.foreground).child(letto ? "Nessuna sessione ti aspetta" : "Leggo le sessioni…"))
      .child(div().text_size(TESTO.etichetta).text_color(t.muted)
        .child(letto ? "Qui compaiono le sessioni di tutte le macchine ferme su di te: una domanda, un permesso, un errore o un lavoro finito."
          : "Le sessioni di tutte le macchine arrivano fra qualche secondo."));
  }

  // L'interruttore della vista (22/11/2026): due segmenti, Per stato e Per progetto; anche P da tastiera.
  interruttore(t) {
    const segmento = (v, testo) => {
      const su = this.vista === v;
      return h_flex().id(`coda-vista-${v}`).flex_none().h(PULSANTE.fitto - 4).px(SPAZIO.m).items_center().rounded(RAGGIO.controllo - 2)
        .cursor_pointer().when(su, (el) => el.bg(t.selected).text_color(t.foreground)).when(!su, (el) => el.text_color(t.muted).hover((s) => s.text_color(t.foreground)))
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.giraVista(cx, v))
        .accessibility_label(`${testo}, tasto P`)
        .child(div().text_size(TESTO.nota).child(testo));
    };
    return h_flex().id("coda-vista").flex_none().h(PULSANTE.fitto).p(2).gap(2).items_center().rounded(RAGGIO.controllo)
      .border_1().border_color(t.border).tooltip("Cambia vista: tasto P")
      .child(segmento("stato", "Per stato"))
      .child(segmento("progetto", "Per progetto"));
  }

  // L'intestazione di una delle due liste: Sessioni o Compiti, col conto. Apre e chiude.
  testaSezione(t, s) {
    const chiusa = this.chiusi.has(s.chiave);
    return h_flex().id(`coda-sez-${s.chiave}`).px(SPAZIO.s).pt(SPAZIO.l).pb(SPAZIO.xs).gap(SPAZIO.s + 2).items_center().cursor_pointer()
      .border_b(1).border_color(t.border)
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.giraGruppo(s.chiave, cx))
      .child(svg(ICONA(chiusa ? "chevron-right" : "chevron-down")).size(12).text_color(t.muted))
      .child(div().text_size(TESTO.corpo).font_semibold().text_color(t.foreground).child(s.nome))
      .child(div().text_size(TESTO.nota).text_color(t.dim).child(String(s.conto)));
  }

  // L'intestazione di un gruppo: apre e chiude, col conto e cosa c'è dentro (DENTRO_GRUPPO di sessioni.js). Per
  // progetto il gruppo è un progetto.
  intestazione(t, g) {
    const chiuso = this.chiusi.has(g.chiave);
    return h_flex().id(`coda-g-${g.chiave}`).px(SPAZIO.s).pt(SPAZIO.m).pb(SPAZIO.xs).gap(SPAZIO.s + 2).items_center().cursor_pointer()
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.giraGruppo(g.chiave, cx))
      .child(svg(ICONA(chiuso ? "chevron-right" : "chevron-down")).size(12).text_color(t.dim))
      .child(div().text_size(TESTO.etichetta).font_semibold().text_color(g.chiave === "aspettano" || g.chiave === "errori" ? t.blocked : t.muted).child(g.nome))
      .child(div().text_size(TESTO.nota).text_color(t.dim).child(String(g.carte.length)))
      .when(Boolean(DENTRO_GRUPPO[g.chiave]), (el) => el.child(div().text_size(TESTO.nota).text_color(t.dim).child(`· ${DENTRO_GRUPPO[g.chiave]}`)));
  }

  // Cosa dice una riga: il titolo, la riga sotto e dove viene. Su un task UF il titolo è il task (domanda):
  // il titolo della carta ("Task #5256 · Decidi tu") è solo il gruppo, che l'intestazione dice già.
  testi(c) {
    const uf = c.origine === "uf";
    const bozza = uf && c.fonte === "bozza";
    const quando = c.quando ? daQuanto(new Date(c.quando).toISOString()) : "";
    if (uf && !bozza) {
      return { titolo: testoPiano(c.domanda) || c.titolo || "",
        sotto: "",
        dove: [c.progetto ? nomeProgetto(c.progetto) : "", c.todo?.id ? `#${c.todo.id}` : "", c.esito, c.vecchia ? "il capo non risponde, lettura vecchia" : ""].filter(Boolean).join(" · ") };
    }
    if (bozza) {
      return { titolo: c.titolo ?? "", sotto: testoPiano(c.domanda),
        dove: ["Gmail", c.esito, c.vecchia ? "il capo non risponde, lettura vecchia" : ""].filter(Boolean).join(" · ") };
    }
    return { titolo: c.titolo ?? "", sotto: testoPiano(c.riassunto || c.domanda),
      dove: [c.progetto ? nomeProgetto(c.progetto) : "Senza progetto", nomeMacchina(c.host), quando].filter(Boolean).join(" · ") };
  }

  // Una carta: pallino, titolo, dove viene e la riga sotto (su un permesso il comando, in carattere fisso). La
  // riga scelta ha il fondo selected, si apre col dettaglio e porta i pulsanti (azioni()): uno forte, che dice
  // l'azione, poi gli altri. Le righe non scelte non hanno pulsanti: si sceglie col clic o con le frecce.
  riga(t, c, scelta, stato = null) {
    const umano = UMANI.includes(c.tipo);
    const { titolo, sotto, dove } = this.testi(c);
    const cmd = c.tipo === "permesso" ? comandoPermesso(c) : null;
    // la vista compatta (22/11/2026): una linea sola, col dove in tenue e, sotto il puntatore, i comandi rapidi
    // al posto del segno di chi agisce; la riga scelta si apre col dettaglio e i pulsanti
    const segno = umano ? (c.tipo === "permesso" ? "Permesso" : `Solo tu: ${NOMI_UMANI[c.tipo] ?? "un gesto a mano"}`) : stato;
    return v_flex().id(`coda-r-${c.chiave}`).w_full().px(SPAZIO.m).py(SPAZIO.xs).gap(SPAZIO.xs).rounded(RAGGIO.riga)
      .when(scelta, (el) => el.bg(t.selected).py(SPAZIO.s + 2))
      .when(!scelta, (el) => el.hover((s) => s.bg(t.hover)))
      .on_hover((h, cx) => this.passaRiga(c.chiave, h, cx))
      // pallino, titolo e dove: un bersaglio solo, sceglie la riga
      .child(h_flex().id(`coda-rt-${c.chiave}`).w_full().min_h(PULSANTE.fitto).gap(SPAZIO.m + 2).items_center().cursor_pointer()
        .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
        .on_click((_e, cx) => this.scegli(c, cx))
        // #6929: una carta di sessione sta in "Ti aspettano", e il pallino blu del lavoro la contraddiceva
        .child(punto(c.blocco || umano || gruppoCarta(c) === "sessioni" ? t.blocked : t.accent, PALLINO))
        .child(div().flex_1().min_w(0).when(!scelta, (el) => el.truncate()).when(scelta, (el) => el.whitespace_normal())
          .text_size(TESTO.corpo).text_color(t.foreground).child(titolo))
        .when(!scelta, (el) => el.child(div().flex_shrink(1).min_w(0).max_w(260).truncate().text_size(TESTO.nota).text_color(t.dim)
          .child(cmd ? cmd.testo : this.dovePiano(dove, c))))
        .child(this.destra(t, c, scelta, segno, umano ? t.blocked : t.dim)))
      .when(scelta, (el) => el.child(div().pl(RIENTRO).truncate().text_size(TESTO.nota).text_color(t.muted).child(dove)))
      .when(scelta, (el) => el.child(this.dettaglio(t, c, sotto, cmd)))
      .when(scelta, (el) => el.child(this.azioni(t, c)));
  }

  // Il lato destro di una riga compatta: sotto il puntatore i comandi rapidi (rapidiRiga), altrimenti il segno
  // (lo stato, chi agisce). La riga scelta ha già i suoi pulsanti sotto: lì resta il segno.
  destra(t, r, scelta, segno, tinta) {
    if (!scelta && this.sotto === r.chiave) {
      const qq = chiudiCon(rapidiRiga(r), shared("arturo.capacita"));
      const corto = String(r.chiave).replace(/[^0-9A-Za-z_-]+/g, "_");
      return h_flex().id(`coda-q-${corto}`).flex_none().gap(2).items_center()
        .children(qq.map((q) => this.iconaRapida(t, `coda-q-${q.id}-${corto}`, q, this.attende(r, q), (_e, cx) => this.rapido(r, q, cx))));
    }
    return div().flex_none().text_size(TESTO.nota).text_color(tinta).child(segno ?? "");
  }

  // Un comando rapido: un'icona quieta col suggerimento. In attesa del secondo clic dice "Clicca ancora".
  iconaRapida(t, id, q, attesa, azione) {
    return h_flex().id(id).flex_none().h(PULSANTE.fitto).min_w(PULSANTE.fitto).px(attesa ? SPAZIO.m : 0).gap(SPAZIO.s).justify_center().items_center()
      .rounded(RAGGIO.controllo).cursor_pointer()
      .when(attesa, (el) => el.bg(t.blocked).text_color(t.background))
      .when(!attesa, (el) => el.text_color(t.muted).hover((s) => s.bg(t.raised).text_color(t.foreground)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(azione)
      .tooltip(q.testo)
      .accessibility_label(q.testo)
      .child(svg(ICONA(q.icona)).size(ICONA_MISURA.piccola).flex_none())
      .when(attesa, (el) => el.child(div().text_size(TESTO.nota).font_semibold().child(q.conferma)));
  }

  // Una sessione: pallino del colore della fase, titolo, progetto · macchina · da quanto in tenue, frase di stato
  // a destra (sotto il puntatore, i comandi rapidi). Il clic sceglie la riga, il doppio clic (o Invio, T) la
  // apre. Scelta, porta Apri (forte) e i comandi di rapidiRiga: Scrivi, Ferma, Chiudi con /fine, Menu.
  rigaSessione(t, r, scelta) {
    const f = r.frase ?? { testo: "", colore: "muted" };
    const altri = rapidiRiga(r).filter((q) => PULSANTI_SESSIONE[q.id]);
    return v_flex().id(`coda-r-${r.chiave}`).w_full().px(SPAZIO.m).py(SPAZIO.xs).gap(SPAZIO.xs).rounded(RAGGIO.riga).cursor_pointer()
      .when(scelta, (el) => el.bg(t.selected).py(SPAZIO.s + 2))
      .when(!scelta, (el) => el.hover((s) => s.bg(t.hover)))
      .on_hover((h, cx) => this.passaRiga(r.chiave, h, cx))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((e, cx) => (e?.click_count > 1 ? this.apri(r) : this.scegli(r, cx)))
      .child(h_flex().w_full().min_h(PULSANTE.fitto).gap(SPAZIO.m + 2).items_center()
        .child(punto(colore(t, f.colore), PALLINO))
        .child(div().flex_1().min_w(0).truncate().text_size(TESTO.corpo).text_color(r.vecchia ? t.muted : t.foreground).child(r.titolo ?? ""))
        .when(!scelta, (el) => el.child(div().flex_shrink(1).min_w(0).max_w(260).truncate().text_size(TESTO.nota).text_color(t.dim)
          .child(this.dovePiano(dettaglioRiga({ ...r, azione: "" }, nomeMacchina), r))))
        .child(this.destra(t, r, scelta, f.testo ?? "", colore(t, f.colore))))
      .when(scelta, (el) => el.child(div().pl(RIENTRO).truncate().text_size(TESTO.nota).text_color(t.muted).child(dettaglioRiga(r, nomeMacchina))))
      .when(scelta && Boolean(this.scrivo), (el) => el.child(this.campo(t, `${r.titolo ? `Scrivi a ${r.titolo}` : "Scrivi alla sessione"}: Invio la manda, Esc annulla`)))
      .when(scelta, (el) => el.child(h_flex().pl(RIENTRO).gap(SPAZIO.m).pt(SPAZIO.s).flex_wrap().items_center()
        .child(this.forte(t, "coda-apri", "Apri la sessione", "Invio", () => this.apri(r)))
        // step 4 del piano (22/11/2026): scrivere alla sessione e il suo menu, senza aprirla; dal 22/11 anche
        // Ferma e Chiudi con /fine (due clic), gli stessi comandi rapidi della riga
        .children(altri.map((q) => {
          const [id, testo0, tasto] = PULSANTI_SESSIONE[q.id];
          const testo = chiudiCon(testo0, shared("arturo.capacita"));
          return this.attende(r, q) ? this.iconaRapida(t, id, q, true, (_e, cx) => this.rapido(r, q, cx))
            : this.secondario(t, id, q.icona, testo, tasto, (_e, cx) => this.rapido(r, q, cx));
        }))));
  }

  // Il campo di testo della riga scelta: la nota di una carta, il commento di un gesto, il testo per una sessione.
  campo(t, etichetta) {
    return v_flex().pl(RIENTRO).gap(SPAZIO.xs).pt(SPAZIO.xs)
      .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(etichetta))
      .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center()
        .rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
        .child(svg(ICONA("square-pen")).size(ICONA_MISURA.grande).text_color(t.muted))
        .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)));
  }

  // Un permesso approvato da Arturo oggi: il passo, la sessione e il perché. Invio o T aprono la sessione.
  rigaGiudizio(t, r, scelta) {
    const quando = r.quando ? daQuanto(new Date(r.quando).toISOString()) : "";
    const di = [r.di, r.progetto ? nomeProgetto(r.progetto) : "", nomeMacchina(r.host), quando].filter(Boolean).join(" · ");
    return v_flex().id(`coda-r-${r.chiave}`).w_full().px(SPAZIO.m).py(SPAZIO.xs).gap(SPAZIO.xs).rounded(RAGGIO.riga).cursor_pointer()
      .when(scelta, (el) => el.bg(t.selected).py(SPAZIO.s + 2))
      .when(!scelta, (el) => el.hover((s) => s.bg(t.hover)))
      .on_hover((h, cx) => this.passaRiga(r.chiave, h, cx))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click((_e, cx) => this.scegli(r, cx))
      .child(h_flex().w_full().min_h(PULSANTE.fitto).gap(SPAZIO.m + 2).items_center()
        .child(svg(ICONA("circle-check")).size(12).flex_none().text_color(t.done ?? t.accent))
        .child(div().flex_1().min_w(0).when(!scelta, (el) => el.truncate()).when(scelta, (el) => el.whitespace_normal())
          .font_family("Atkinson Hyperlegible Mono").text_size(TESTO.nota).text_color(t.foreground).child(r.titolo ?? ""))
        .when(!scelta, (el) => el.child(div().flex_shrink(1).min_w(0).max_w(260).truncate().text_size(TESTO.nota).text_color(t.dim).child(di)))
        .when(!scelta, (el) => el.child(this.destra(t, r, false, "", t.dim))))
      .when(scelta, (el) => el.child(div().pl(RIENTRO).truncate().text_size(TESTO.nota).text_color(t.muted).child(di)))
      .when(scelta && Boolean(r.motivo), (el) => el.child(div().pl(RIENTRO).w_full().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
        .child(`Perché: ${motivoPermesso(r.motivo)}`)))
      .when(scelta, (el) => el.child(h_flex().pl(RIENTRO).gap(SPAZIO.m).pt(SPAZIO.s)
        .child(this.forte(t, "coda-apri", "Apri la sessione", "Invio", () => this.apri(r)))));
  }

  // La riga scelta, aperta. Un permesso: cosa vuole fare (il comando intero, in carattere fisso) e perché Arturo
  // lo lascia a te. Le altre carte: la domanda intera, il riassunto, le doppie, le prove. Poi il campo della nota.
  dettaglio(t, c, sotto, cmd) {
    const uf = c.origine === "uf";
    const domanda = testoPiano(c.domanda);
    const motivo = motivoPermesso(c.motivo);
    return v_flex().pl(RIENTRO).gap(SPAZIO.m).pt(SPAZIO.xs)
      .when(Boolean(cmd), (el) => el.child(v_flex().gap(SPAZIO.xs)
        .child(div().text_size(TESTO.nota).text_color(t.muted).child(cmd.cosa))
        .child(div().id("coda-comando").w_full().px(SPAZIO.m + 2).py(SPAZIO.m).rounded(RAGGIO.controllo).bg(t.background).border_1().border_color(t.border)
          .whitespace_normal().font_family("Atkinson Hyperlegible Mono").text_size(TESTO.etichetta).text_color(t.foreground).child(cmd.testo))))
      .when(!cmd && !uf && Boolean(domanda) && domanda !== sotto, (el) => el.child(div().w_full().whitespace_normal().text_size(TESTO.riga).text_color(t.foreground).child(domanda)))
      .when(Boolean(motivo), (el) => el.child(div().w_full().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
        .child(`Arturo non lo approva da solo: ${motivo}.`)))
      .when(Boolean(c.chiedePermesso), (el) => el.child(div().w_full().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
        .child("Questo permesso non è passato da Arturo: apri la sessione per vederlo e rispondere.")))
      .when(!cmd && Boolean(c.riassunto || c.esito), (el) => el.child(div().w_full().whitespace_normal().text_size(TESTO.corpo).text_color(t.muted).child(testoPiano(c.riassunto || c.esito))))
      .when((c.doppie ?? []).length > 0, (el) => el.child(div().w_full().whitespace_normal().text_size(TESTO.etichetta).text_color(t.dim)
        .child(`Chiede la stessa cosa anche: ${c.doppie.join(" · ")}`)))
      .when((c.prove ?? []).length > 0, (el) => el.child(this.prove(t, c)))
      .when(Boolean(this.scrivo), (el) => el.child(v_flex().gap(SPAZIO.xs)
        .child(div().text_size(TESTO.etichetta).text_color(t.muted)
          .child(this.scrivo?.gesto === NOTE ? "Nota: Invio la manda, Esc annulla"
            : `Commento per ${etichettaOpzione(this.scrivo?.gesto ?? "", -1)}: Invio esegue, Esc annulla`))
        .child(h_flex().h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center()
          .rounded(RAGGIO.riga).border_1().border_color(t.accent).bg(t.raised)
          .child(svg(ICONA("square-pen")).size(ICONA_MISURA.grande).text_color(t.muted))
          .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))));
  }

  // I pulsanti della riga scelta (azioniCarta di sessioni.js): il forte, gli altri, la checklist della
  // ripartenza se c'è, e in fondo Nota, Già fatto e Scarta, quieti. C sul pulsante sotto il cursore apre il
  // commento di quel gesto.
  azioni(t, c) {
    const a = azioniCarta(c);
    const oo = (c.opzioni ?? []).slice(0, CODA_OPZIONI);
    const fai = (v) => (e, cx) => {
      usoDirettore("pulsante", { gesto: v.gesto === "opzione" ? `opzione ${v.i + 1}` : v.gesto, tipo: c.vista ?? "carta" });
      return faiSenzaUso(v)(e, cx);
    };
    const faiSenzaUso = (v) => {
      if (v.gesto === "opzione") return () => this.rispondi(c, String(oo[v.i]));
      if (v.gesto === "rac") return () => this.rispondi(c, String(c.raccomandazione ?? "").trim());
      if (v.gesto === "apri") return () => this.apri(c);
      if (v.gesto === NOTE) return (_e, cx) => { this.apriCampo(NOTE); cx.notify(); };
      return () => this.esegui(c, v.gesto);
    };
    // il nome per C: il testo dell'opzione, o il gesto
    const nome = (v) => (v.gesto === "opzione" ? String(oo[v.i]) : v.gesto === "rac" ? String(c.raccomandazione ?? "").trim() : v.gesto === "apri" ? null : v.gesto);
    // l'id del pulsante, per la prova dal vero: o1-o6 le opzioni, apri, rac, nota, fatto, scarta
    const id = (v) => `coda-a-${v.gesto === "opzione" ? `o${v.i + 1}` : v.gesto === "apri" || v.gesto === "rac" ? v.gesto : ({ N: "nota", F: "fatto", X: "scarta" })[v.tasto] ?? "altro"}`;
    const ripartenza = c.checklist > 0 && shared("arturo.checklist.mandate")?.[c.sessionId] !== c.ripQuando;
    return h_flex().pl(RIENTRO).gap(SPAZIO.m).pt(SPAZIO.s).flex_wrap().items_center()
      .child(this.forte(t, id(a.forte), a.forte.testo, a.forte.tasto, fai(a.forte), nome(a.forte)))
      // la raccomandazione l'ha data il capo (#5723), non la sessione
      .when(Boolean(c.capoRac) && a.forte.tasto === "Invio", (el) => el.child(div().flex_none().text_size(TESTO.nota).text_color(t.dim).child("la raccomanda il capo")))
      .children(a.altre.map((v) => this.secondario(t, id(v), v.gesto === "apri" ? "terminal" : null, v.testo, v.tasto, fai(v), nome(v))))
      // la ripartenza di /inizio ancora da mandare: la checklist con le note (checklist.js)
      .when(ripartenza, (el) => el.child(this.secondario(t, "coda-checklist", "circle-check", `Su cosa lavorare · ${c.checklist}`, null, () => run(comandoChecklist(c.chiave)))))
      .when(a.quiete.length > 0, (el) => el.child(div().flex_1()))
      .children(a.quiete.map((v) => this.quieto(t, id(v), v.testo, v.tasto, fai(v), null, v.gesto)));
  }

  // Il tasto dentro un pulsante, più piccolo e più tenue del testo.
  etichettaTasto(t, k, colore) {
    return div().flex_none().text_size(TESTO.nota).text_color(colore).child(k);
  }

  // Il pulsante forte della riga scelta (DESIGN.md, Primary): fondo accent, testo accent_foreground in
  // semibold, il tasto dentro. Uno solo per riga. `nome` dice a C quale commento aprire.
  forte(t, id, testo, k, azione, nome = null) {
    return h_flex().id(id).flex_none().max_w(420).h(PULSANTE.piccolo).px(SPAZIO.m + 2).gap(SPAZIO.m).items_center().rounded(RAGGIO.controllo)
      .cursor_pointer().bg(t.accent).text_color(t.accent_foreground).hover((s) => s.opacity(0.9))
      .when(Boolean(nome), (el) => el.on_hover((h, cx) => this.passa(nome, h, cx)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(azione)
      .accessibility_label(k ? `${testo}, tasto ${k}` : testo)
      .child(div().min_w(0).truncate().text_size(TESTO.etichetta).font_semibold().child(testo))
      .when(Boolean(k), (el) => el.child(div().flex_none().text_size(TESTO.nota).opacity(0.7).child(k)));
  }

  // Un pulsante secondario (DESIGN.md, Secondary): bordo border, testo foreground, il tasto in dim.
  secondario(t, id, icona, testo, k, azione, nome = null) {
    return h_flex().id(id).flex_none().max_w(320).h(PULSANTE.piccolo).px(SPAZIO.m + 2).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.controllo)
      .cursor_pointer().border_1().border_color(t.border).text_color(t.foreground).hover((s) => s.bg(t.hover))
      .when(Boolean(nome), (el) => el.on_hover((h, cx) => this.passa(nome, h, cx)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(azione)
      .accessibility_label(k ? `${testo}, tasto ${k}` : testo)
      .when(Boolean(icona), (el) => el.child(svg(ICONA(icona)).size(ICONA_MISURA.piccola).flex_none()))
      .child(div().min_w(0).truncate().text_size(TESTO.etichetta).child(testo))
      .when(Boolean(k), (el) => el.child(this.etichettaTasto(t, k, t.dim)));
  }

  // Un pulsante quieto: senza bordo, testo muted, fondo hover al passaggio. Per i gesti che servono di rado
  // (Nota, Già fatto, Scarta) e per cambiare chi decide i permessi.
  quieto(t, id, testo, k, azione, suggerimento = null, nome = null) {
    return h_flex().id(id).flex_none().h(PULSANTE.piccolo).px(SPAZIO.m).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.controllo)
      .cursor_pointer().text_color(t.muted).hover((s) => s.bg(t.hover).text_color(t.foreground))
      .when(Boolean(nome), (el) => el.on_hover((h, cx) => this.passa(nome, h, cx)))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(azione)
      .when(Boolean(suggerimento), (el) => el.tooltip(suggerimento))
      .accessibility_label(k ? `${testo}, tasto ${k}` : testo)
      .child(div().text_size(TESTO.etichetta).child(testo))
      .when(Boolean(k), (el) => el.child(this.etichettaTasto(t, k, t.dim)))
      .when(Boolean(nome) && this.sopra === nome && nome !== NOTE, (el) => el.child(div().text_size(TESTO.nota).text_color(t.dim).child("C commenta")));
  }

  // Le prove: lo screenshot in linea appena la copia è arrivata, il video come riga che lo apre.
  prove(t, c) {
    const righe = (c.prove ?? []).slice(0, 4).map((p, i) => {
      const dest = copiaProva(c, p);
      const stato = dest ? this.copie[dest] : "non è un'immagine né un video";
      const nome = String(p).split(/[\\/]/).pop();
      if (stato === "ok" && tipoProva(p) === "immagine") {
        return v_flex().id(`coda-prova-${i}`).gap(SPAZIO.xs)
          .child(image(dest).max_h(PROVA_H).rounded(RAGGIO.riga))
          .child(div().text_size(TESTO.nota).text_color(t.dim).child(nome));
      }
      const testo = stato === "ok" ? `Apri il video ${nome}` : stato === "copio" ? `Prendo ${nome}…` : `${nome}: ${stato ?? "in arrivo"}`;
      return h_flex().id(`coda-prova-${i}`).gap(SPAZIO.m).items_center()
        .when(stato === "ok", (el) => el.cursor_pointer().on_click(() => apriFile(`${appHome()}/${dest}`)))
        .child(svg(ICONA("file-text")).size(ICONA_MISURA.piccola).text_color(t.muted))
        .child(div().text_size(TESTO.etichetta).text_color(stato === "ok" ? t.accent : t.muted).child(testo));
    });
    return v_flex().id("coda-prove").gap(SPAZIO.m).children(righe);
  }
}
