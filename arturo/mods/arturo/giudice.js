// Il giudice dei permessi e le risposte della Coda (#5585, settimo pezzo): G che accende o spegne il giudice
// su tutte le macchine e lo rimette su quelle tornate, la checklist di /inizio, la risposta su una carta della
// Coda (dialogo, permesso, gesto, carta UF) e la lettura delle carte UF dal capo. Metodi di Volta: volta.js li
// mette sulla classe.

import { RIMANDA_MS, appesa, canaleRisposta, checklistMandata, chiave, dopoRisposta, gestoCoda, gestoPermesso, giudiceDaRimettere, giudiceDopo, lascia, rigaRisposta, scriviA, statoGiudice, testoPerSessione, testoPiano, tettoDi, titolo, vociRipartenza } from "./sessioni.js";
import { apriChecklist } from "./checklist.js";
import { apriLink, esito, leggiGiudiceVoluto, nomeMacchina, prendiCarteUf, registra, scriviGiudiceVoluto, todo } from "./dati.js";
import { gestoUf } from "./azioni.js";
import { giudiceSu, registraRisposta, rispondiPermesso, rispondiSessione, scartaCarta, schedeRisposta } from "./risposte.js";
import { notify, setShared, shared } from "herdr";
import { nuova, portaSulTodo } from "./aperture.js";
import { terminale } from "./casa.js";

// I metodi di Volta (volta.js) staccati qui; volta.js li mette sulla classe con Object.assign.
export const giudice = {
  // G nell'Orchestratore (Fase 2 del piano del 20/11/2026, #6185): spegne il giudice dei permessi su tutte le
  // macchine che rispondono se è acceso almeno su una, altrimenti lo accende. Una macchina senza il campo
  // `giudice` (sonda di prima) non si tocca. L'esito va nella voce della macchina e in un avviso.
  // Dal 22/11/2026 l'avviso nomina le macchine non raggiunte (prima diceva "tutte le macchine" e saltava le
  // spente); lo stato voluto va in giudice.json e si rimette su quelle macchine quando tornano
  // (rimettiGiudice); dopo G parte un giro con letture nuove, così la testata dice lo stato vero.
  giudice(cx) {
    if (this.giudicando && !appesa(this.giudicando, tettoDi("giudice"))) return;
    const stato = giudiceDopo(statoGiudice(this.dati?.macchine));
    const mm = (this.dati?.macchine ?? []).filter((m) => !m.irraggiungibile && (m.giudice === "acceso" || m.giudice === "spento"));
    if (!mm.length) return notify({ title: "Il giudice dei permessi non si vede", body: "Nessuna macchina dice se il giudice è acceso: aggiorna il mod.", level: "warning" });
    const fuori = (this.dati?.macchine ?? []).filter((m) => m.irraggiungibile);
    const mio = (this.giudicando = Date.now());
    cx.spawn(async (cx) => {
      try {
        const ee = await Promise.all(mm.map((m) => giudiceSu(m.questa ? "qui" : m.host, stato)));
        const nuovo = new Map(mm.map((m, i) => [m.host, ee[i]?.giudice]));
        this.dati = { ...this.dati, macchine: (this.dati?.macchine ?? []).map((m) => (nuovo.get(m.host) ? { ...m, giudice: nuovo.get(m.host) } : m)) };
        const ko = mm.map((m, i) => (ee[i]?.errore ? `${m.macchina ?? m.host}: ${ee[i].errore}` : null)).filter(Boolean);
        const mancanti = [...fuori.map((m) => m.host), ...mm.filter((_m, i) => ee[i]?.errore).map((m) => m.host)];
        this.giudiceVoluto = { stato, quando: Date.now(), mancanti };
        scriviGiudiceVoluto(this.giudiceVoluto, this.py);
        registra("giudice", { stato, macchine: mm.length, errori: ko.length, fuori: fuori.length });
        const dove = mm.length - ko.length === 1 ? "su 1 macchina" : `su ${mm.length - ko.length} macchine`;
        const righe = [
          stato === "spento" ? `Il giudice è spento ${dove}: ogni permesso torna a te.` : `Il giudice è acceso ${dove}: i passi reversibili passano da soli, i freni restano a te.`,
          ko.length ? `Non cambiato su ${ko.join(" · ")}.` : "",
          fuori.length ? `Non raggiunte: ${fuori.map((m) => m.macchina ?? nomeMacchina(m.host)).join(", ")}. Lo cambio quando tornano.` : "",
        ];
        notify({ title: stato === "spento" ? "Permessi: decidi tu" : "Permessi: decide Arturo", body: righe.filter(Boolean).join(" "),
          level: ko.length || fuori.length ? "warning" : "info" });
        this.aggiornaCoda();
        this.aggiorna(cx);
        cx.notify();
      } finally { if (this.giudicando === mio) this.giudicando = null; }
    });
  },

  // Il giudice voluto dall'ultimo G, rimesso sulle macchine che allora non rispondevano (giudiceDaRimettere di
  // sessioni.js). Gira dopo ogni lettura, una volta alla volta; un host che non risponde ancora resta in lista.
  rimettiGiudice(cx) {
    if (this.rimetto) return;
    const mio = (this.rimetto = Date.now());
    cx.spawn(async (cx) => {
      try {
        if (this.giudiceVoluto === undefined) this.giudiceVoluto = await leggiGiudiceVoluto();
        const v = this.giudiceVoluto;
        if (!v?.mancanti?.length) return;
        const { applica, resta } = giudiceDaRimettere(v, this.dati?.macchine);
        const ancora = [...resta];
        for (const h of applica) {
          const m = (this.dati?.macchine ?? []).find((x) => x.host === h);
          const r = await giudiceSu(m?.questa ? "qui" : h, v.stato);
          registra("giudice rimesso", { macchina: h, stato: v.stato, esito: r?.errore ? "errore" : "ok" });
          if (r?.errore) { ancora.push(h); continue; }
          notify({ title: `${m?.macchina ?? nomeMacchina(h)} è tornata`, body: v.stato === "spento" ? "Ho spento il giudice dei permessi anche lì, come avevi chiesto." : "Ho acceso il giudice dei permessi anche lì, come avevi chiesto.", level: "info", timeout: 6000 });
          this.dati = { ...this.dati, macchine: (this.dati?.macchine ?? []).map((x) => (x.host === h ? { ...x, giudice: r.giudice ?? v.stato } : x)) };
        }
        // un G nuovo nel frattempo vale più di questo giro
        if (this.giudiceVoluto === v && ancora.length !== v.mancanti.length) {
          this.giudiceVoluto = { ...v, mancanti: ancora };
          scriviGiudiceVoluto(this.giudiceVoluto, this.py);
          this.aggiornaCoda();
          cx.notify();
        }
      } finally { lascia(this, "rimetto", mio); }
    });
  },

  // "arturo.checklist" (⌘⇧S) e "arturo.checklist-<chiave>" (17/11/2026): la ripartenza di /inizio come
  // checklist con le note, nel dialogo di checklist.js. Senza chiave vale la sessione della scheda davanti.
  // La scelta torna con arturo.coda-rispondi, cioè rispondiCoda qui sotto: stessi canali della Coda.
  checklist(k = null) {
    const davanti = shared("arturo.volta.davanti");
    const s = k ? this.trovaId(k) : davanti ? this.trovaId(`${davanti.host ?? "qui"}:${davanti.id}`) : null;
    if (!s) return notify({ title: "Nessuna sessione davanti", body: "La checklist è quella della sessione nella scheda in primo piano.", level: "info", timeout: 4000 });
    // senza ripartenza la lista sono i task del progetto della sessione (checklist.js); senza progetto non c'è
    if (!vociRipartenza(s.ripartenza).length && !s.progetto) return notify({ title: `${titolo(s)} non ha una checklist`, body: "La checklist viene dalla ripartenza di /inizio o dai task del progetto: questa sessione non ha un progetto.", level: "info", timeout: 5000 });
    const mandata = checklistMandata(s, shared("arturo.checklist.mandate"));
    apriChecklist({ chiave: chiave(s), sessionId: s.sessionId, titolo: titolo(s), progetto: s.progetto ?? null, ripartenza: mandata ? null : s.ripartenza });
  },

  // "arturo.coda-rispondi-<chiave>-<esadecimale>": la risposta scelta su una carta della Coda (#5720),
  // che torna alla sessione su qualunque macchina (#5721). Il canale lo sceglie canaleRisposta() di
  // sessioni.js: un dialogo aperto o un'interattiva fuori da Herdr si aprono nella scheda con un avviso
  // che dice il testo; con una scheda qui la risposta si scrive lì; in background la sonda ferma la
  // sessione e la riprende con la risposta. Se non arriva, la sessione si apre come per il dialogo.
  // Ogni risposta va nel registro (volta_carte.py risposta). La carta esce subito dalla Coda.
  rispondiCoda(k, testo, cx, p = null, riga = false) {
    if (/^(uf|bozza):/.test(String(k))) return this.rispondiUf(k, testo, cx, p);
    const s = this.trovaId(k);
    if (!s || !testo) return;
    const carta = (shared("arturo.coda") ?? []).find((x) => x?.chiave === k);
    // senza carta il testo viene da N sulla riga di una sessione (step 4 del piano, 22/11/2026): scriviA dice
    // se può partire, mai una sessione che lavora in background (rispondi la fermerebbe a metà turno)
    // una scelta o un gesto su una carta sparita nel frattempo non parte: arriverebbe come testo di chat (#7322)
    if (!carta && !riga) return notify({ title: "Questa carta non c'è più", body: "Il Direttore si rilegge fra poco: scegli di nuovo.", level: "warning" });
    if (!carta) {
      const w = scriviA({ vista: "sessione", sessione: k, vecchia: s.vecchia }, s, schedeRisposta(s));
      if (w.errore) return notify({ title: `Non scrivo a ${titolo(s)}`, body: `${w.errore[0].toUpperCase()}${w.errore.slice(1)}.`, level: "warning", timeout: 6000 });
    }
    const c = carta ?? { chiave: k, macchina: s.macchina, progetto: s.progetto ?? null };
    const canale = canaleRisposta(s, c, schedeRisposta(s));
    const apri = (perche) => {
      terminale();
      this.premi(s, cx);
      notify({ title: perche ? `Scrivi tu in ${titolo(s)}: ${perche}` : `Scrivi in ${titolo(s)}`, body: testoPerSessione(testo), level: perche ? "warning" : "info", timeout: 12000 });
    };
    this.risposte = { ...(this.risposte ?? {}), [k]: Date.now() };
    this.aggiornaCoda();
    // la checklist resta in bozza finché la risposta non arriva (dopoRisposta di sessioni.js)
    const esitoChecklist = (ok, errore) => {
      const st = dopoRisposta({ bozze: shared("arturo.checklist.bozze"), mandate: shared("arturo.checklist.mandate"), aperte: shared("arturo.checklist.aperte") },
        s.sessionId, { ok, errore, testo });
      if (!st) return;
      setShared("arturo.checklist.bozze", st.bozze);
      setShared("arturo.checklist.mandate", st.mandate);
      setShared("arturo.checklist.aperte", st.aperte);
    };
    if (canale === "permesso") return this.rispondiPermesso(s, c, testo, apri, cx, p);
    if (canale === "dialogo" || canale === "apri") {
      apri(null);
      esitoChecklist(false, canale === "dialogo" ? "la sessione era ferma su un dialogo: rispondi lì, poi rimanda" : "la sessione è fuori da Herdr: scrivila tu");
      registraRisposta(rigaRisposta(c, p?.scelta ?? testo, canale, "aperta", null, p?.nota));
      return;
    }
    cx.spawn(async (cx) => {
      let r;
      try { r = await rispondiSessione(s, testoPerSessione(testo), canale); } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 160) }; }
      esitoChecklist(Boolean(r?.ok), r?.errore);
      registraRisposta(rigaRisposta(c, p?.scelta ?? testo, canale, r?.ok ? "ok" : "errore", r?.errore, p?.nota));
      registra("risposta", { macchina: s.host ?? "qui", sid: s.id, esito: r?.ok ? "ok" : "errore", errore: r?.errore });
      if (r?.ok) return notify({ title: `Risposta a ${titolo(s)}`, body: testo, level: "info", timeout: 6000 });
      // non è arrivata: la carta torna in Coda e la sessione si apre, col testo da scrivere
      this.risposte = { ...(this.risposte ?? {}) };
      delete this.risposte[k];
      this.aggiornaCoda();
      apri(r?.errore ?? "non ha risposto");
      cx.notify();
    });
  },

  // Approva e Nega su una carta di permesso (#5501, step 4 del piano dell'Orchestratore, 22/11/2026). Senza una
  // scheda che mostri la sessione, la apre (anche su un'altra macchina, con l'aggancio di sempre); poi
  // rispondiPermesso di dati.js legge lo schermo, controlla che il dialogo chieda la stessa cosa della carta e
  // preme il tasto di Sì o di No. Se lo schermo non torna non preme niente: la sessione si apre e decidi lì.
  // Una nota o un'altra opzione su un permesso aprono la sessione col testo, come un dialogo.
  rispondiPermesso(s, c, testo, apri, cx, p = null) {
    const k = c.chiave;
    const g = gestoPermesso(p?.scelta ?? testo);
    if (!g || p?.nota) {
      apri("il permesso si approva o si nega nel suo dialogo");
      registraRisposta(rigaRisposta(c, p?.scelta ?? testo, "permesso", "aperta", null, p?.nota));
      return;
    }
    if (!schedeRisposta(s)) this.premi(s, cx);
    cx.spawn(async (cx) => {
      let r;
      try { r = await rispondiPermesso(s, c, g); } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 160) }; }
      registraRisposta(rigaRisposta(c, testo, "permesso", r?.ok ? "ok" : "errore", r?.errore));
      registra("permesso", { macchina: s.host ?? "qui", sid: s.id, gesto: g, esito: r?.ok ? "ok" : "errore", errore: r?.errore, tasto: r?.tasto });
      if (r?.ok) return notify({ title: g === "si" ? `Approvato in ${titolo(s)}` : `Negato in ${titolo(s)}`, body: testoPiano(c.domanda), level: "info", timeout: 6000 });
      this.risposte = { ...(this.risposte ?? {}) };
      delete this.risposte[k];
      this.aggiornaCoda();
      apri(r?.errore ?? "il dialogo non ha risposto");
      cx.notify();
    });
  },

  // "arturo.coda-gesto-<chiave>-<esadecimale>" (16/11/2026): Già fatto, Scarta, Note o un'opzione col
  // commento di C. gestoCoda() di sessioni.js dice cosa fa il gesto; Scarta di una sessione o di una bozza
  // toglie la carta da questa macchina (scartate.json), il resto passa da rispondiCoda e rispondiUf.
  gestoDaCoda(k, gesto, commento, cx) {
    const c = (shared("arturo.coda") ?? []).find((x) => x?.chiave === k);
    const p = gestoCoda(c, gesto, commento);
    if (!p) return notify({ title: c ? "Scrivi la nota prima di Invio" : "Questa carta non c'è più", body: c ? c.domanda : "Il Direttore si rilegge fra poco.", level: "warning" });
    if (p.azione !== "scarta") return this.rispondiCoda(k, p.testo, cx, p);
    const quando = Number(c.quando) || Date.now();
    this.scartate = { ...(this.scartate ?? {}), [k]: quando };
    this.aggiornaCoda();
    cx.spawn(async () => { await scartaCarta(k, quando); });
    registraRisposta(rigaRisposta(c, p.scelta, "scarta", "ok", null, p.nota));
    notify({ title: "Tolta dal Direttore", body: c.domanda, level: "info", timeout: 4000 });
  },

  // Le carte UF dal capo (volta_capo.py prendi, #5722). Un capo che non risponde lascia le carte di prima,
  // segnate vecchie dallo script; uno script che non risponde lascia le carte com'erano.
  leggiUf(cx) {
    if (this.leggoUf) return;
    const mio = (this.leggoUf = Date.now());
    cx.spawn(async (cx) => {
      try {
        const d = await prendiCarteUf();
        if (d) { this.uf = d; this.aggiornaCoda(); cx.notify(); }
      } finally { lascia(this, "leggoUf", mio); }
    });
  },

  // La risposta su una carta UF (#5722): il gesto di gestoUf() di azioni.js. Un task si scrive con
  // `arturo todo` su questa macchina (il titolo atteso ferma il gesto se il task è cambiato); Apri porta
  // Claude sul task, o Gmail in Firefox per una bozza; Riscrivi fa nascere Claude con /posta. La carta
  // resta fuori dalla Coda fino al giro dopo del capo (senzaRisposte); se il gesto non riesce, torna.
  rispondiUf(k, testo, cx, p = null) {
    const c = (shared("arturo.coda") ?? []).find((x) => x?.chiave === k);
    const g = gestoUf(c, testo, { nota: p?.nota });
    if (!g) return notify({ title: "Questa carta non c'è più", body: "Il Direttore si rilegge fra poco.", level: "warning" });
    const torna = (titoloAvviso, body) => {
      this.risposte = { ...(this.risposte ?? {}) };
      delete this.risposte[k];
      this.aggiornaCoda();
      notify({ title: titoloAvviso, body, level: "warning", timeout: 8000 });
      cx.notify();
    };
    this.risposte = { ...(this.risposte ?? {}), [k]: Date.now() + (g.azione === "rimanda" ? RIMANDA_MS : 0) };
    this.aggiornaCoda();
    registraRisposta(rigaRisposta(c, p?.scelta ?? testo, "uf", "ok", null, p?.nota));
    if (g.azione === "rimanda" || g.azione === "giafatto") return notify({ title: g.esito, body: c.domanda, level: "info", timeout: 4000 });
    cx.spawn(async () => {
      if (g.azione === "link") { if (!(await apriLink(g.url))) torna("Gmail non si apre", c.domanda); return; }
      if (g.azione === "nuova") { terminale(); await nuova(g.prompt); return; }
      // il commento della Coda va sul task prima del gesto: un gesto che chiude il task non lo perde
      for (const argv of g.prima ?? []) {
        const n = await todo(argv);
        if (!n.ok) return torna("Il commento non è arrivato sul task", n.errore ?? c.domanda);
      }
      if (g.azione === "apri") {
        terminale();
        await portaSulTodo(g.progetto, g.todo);
        return;
      }
      const r = await todo(g.argv);
      setShared("arturo.scritto", Date.now());
      // "A Claude": il task passa a Claude e Claude ci lavora subito, nella sessione del progetto se c'è,
      // altrimenti in una nuova con /inizio. La persona resta nella Coda.
      if (r.ok && g.poi) {
        notify({ title: g.esito, body: c.domanda, level: "success", timeout: 5000 });
        await portaSulTodo(g.poi.progetto, g.poi.todo);
        return;
      }
      if (r.ok) return notify({ title: g.esito, body: c.domanda, level: "success", timeout: 4000 });
      torna(r.codice === 2 ? "Questo task è cambiato nel frattempo" : "Non sono riuscito a scrivere il task",
        r.codice === 2 ? "La carta torna in Coda: riprova dopo il giro del capo." : r.errore);
    });
  },
};
