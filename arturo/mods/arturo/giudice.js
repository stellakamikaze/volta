// Il giudice dei permessi e le risposte della Coda (#5585, settimo pezzo): G che accende o spegne il giudice
// su tutte le macchine e lo rimette su quelle tornate, la checklist di /inizio, la risposta su una carta della
// Coda (dialogo, permesso, gesto) e la lettura dei giudizi del capo. Metodi di Volta: volta.js li
// mette sulla classe.

import { appesa, lascia, tettoDi } from "./tetti.js";
import { canaleRisposta, gestoCoda, gestoPermesso, giudiceDaRimettere, giudiceDopo, improntaCarta, rigaRisposta, scriviA, statoGiudice, testoPerSessione, testoPiano } from "./coda-logica.js";
import { daScheda } from "./scheda.js";
import { checklistMandata, chiave, dopoRisposta, titolo, vociRipartenza } from "./sessioni.js";
import { apriChecklist } from "./checklist.js";
import { dopoFaiOra, esitoMuto } from "./faiora.js";
import { listaInVista } from "./listaui.js";
import { leggiGiudiceVoluto, nomeMacchina, prendiCarteUf, scriviGiudiceVoluto } from "./dati.js";
import { registra } from "./registro.js";
import { giudiceSu, registraRisposta, rispondiPermesso, rispondiSessione, scartaCarta, schedeRisposta } from "./risposte.js";
import { notify, setShared, shared } from "herdr";
import { terminale } from "./casa.js";

// La carta non è più quella che la persona aveva davanti: la risposta non parte (improntaCarta, #7885).
const CAMBIATA = { title: "La richiesta è cambiata", body: "La sessione adesso chiede un'altra cosa: leggila nel Direttore e rispondi di nuovo.", level: "warning" };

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
    if (!mm.length) return notify({ title: "Non so chi decide i permessi", body: "Nessuna macchina lo dice: aggiorna Volta.", level: "warning" });
    const fuori = (this.dati?.macchine ?? []).filter((m) => m.irraggiungibile);
    const mio = (this.giudicando = Date.now());
    // la scelta nuova ferma il recupero di quella vecchia (rimettiGiudice, #7885)
    this.giudiceScelta = (this.giudiceScelta ?? 0) + 1;
    const vecchia = this.giudiceInVolo;
    cx.spawn(async (cx) => {
      try {
        const ee = await Promise.all(mm.map(async (m) => {
          // una scrittura vecchia già partita su questa macchina finisce prima, o arriverebbe dopo e varrebbe lei
          if (vecchia?.host === m.host) await vecchia.fine;
          return giudiceSu(m.questa ? "qui" : m.host, stato);
        }));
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
  // coda-logica.js). Gira dopo ogni lettura, una volta alla volta; un host che non risponde ancora resta in lista.
  // Un G nuovo lo ferma prima della macchina dopo (#7885): senza, il recupero riaccendeva il giudice già spento.
  rimettiGiudice(cx) {
    if (this.rimetto || (this.giudicando && !appesa(this.giudicando, tettoDi("giudice")))) return;
    const mio = (this.rimetto = Date.now());
    const scelta = this.giudiceScelta;
    cx.spawn(async (cx) => {
      try {
        if (this.giudiceVoluto === undefined) {
          const letto = await leggiGiudiceVoluto();
          if (this.giudiceVoluto === undefined) this.giudiceVoluto = letto;
        }
        if (this.giudiceScelta !== scelta) return;
        const v = this.giudiceVoluto;
        if (!v?.mancanti?.length) return;
        const { applica, resta } = giudiceDaRimettere(v, this.dati?.macchine);
        const ancora = [...resta];
        for (const h of applica) {
          const m = (this.dati?.macchine ?? []).find((x) => x.host === h);
          const fine = giudiceSu(m?.questa ? "qui" : h, v.stato);
          this.giudiceInVolo = { host: h, fine };
          const r = await fine;
          this.giudiceInVolo = null;
          if (this.giudiceScelta !== scelta) return;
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
    if (!vociRipartenza(s.ripartenza).length && !s.progetto) return notify({ title: `${titolo(s)} non ha una checklist`, body: "La checklist viene dalla ripartenza di /inizio o dai todo del progetto: questa sessione non ha un progetto.", level: "info", timeout: 5000 });
    const mandata = checklistMandata(s, shared("arturo.checklist.mandate"));
    apriChecklist({ chiave: chiave(s), sessionId: s.sessionId, titolo: titolo(s), progetto: s.progetto ?? null, ripartenza: mandata ? null : s.ripartenza });
  },

  // "arturo.coda-rispondi-<chiave>-<esadecimale>": la risposta scelta su una carta della Coda (#5720),
  // che torna alla sessione su qualunque macchina (#5721). Il canale lo sceglie canaleRisposta() di
  // coda-logica.js: un dialogo aperto o un'interattiva fuori da Herdr si aprono nella scheda con un avviso
  // che dice il testo; con una scheda qui la risposta si scrive lì; in background la sonda ferma la
  // sessione e la riprende con la risposta. Se non arriva, la sessione si apre come per il dialogo.
  // Ogni risposta va nel registro (volta_carte.py risposta). La carta esce subito dalla Coda.
  // `impronta`: la carta che la persona aveva davanti (improntaCarta). Se intanto la sessione chiede un'altra cosa la
  // risposta non parte: la chiave macchina:id è la stessa, e un sì dato a un permesso approvava quello dopo (#7885).
  rispondiCoda(k, testo, cx, p = null, riga = false, impronta = null) {
    const s = this.trovaId(k);
    // una voce partita con "Fai ora" (#7992) sa com'è andata anche a dialogo chiuso, e anche se la sessione non c'è più
    const esitoFaiOra = (ok, errore) => {
      const x = riga ? dopoFaiOra(shared("arturo.checklist.partite"), { chiave: k, testo, ok, errore }) : null;
      if (!x) return null;
      setShared("arturo.checklist.partite", x.partite);
      registra("fai-ora", { macchina: s?.host ?? "qui", sid: s?.id, esito: ok ? "ok" : "errore", ...(ok ? {} : { errore }) });
      return x.riga;
    };
    if (!s) { esitoFaiOra(false, "la sessione non è più nell'elenco"); return; }
    if (!testo) return;
    const carta = (shared("arturo.coda") ?? []).find((x) => x?.chiave === k);
    // senza carta il testo viene da N sulla riga di una sessione (step 4 del piano, 22/11/2026): scriviA dice
    // se può partire, mai una sessione che lavora in background (rispondi la fermerebbe a metà turno)
    // una scelta o un gesto su una carta sparita nel frattempo non parte: arriverebbe come testo di chat (#7322)
    if (!carta && !riga) return notify({ title: "Questa carta non c'è più", body: "Il Direttore si rilegge fra poco: scegli di nuovo.", level: "warning" });
    if (carta && impronta && improntaCarta(carta) !== impronta) return notify(CAMBIATA);
    // la checklist resta in bozza finché la risposta non arriva (dopoRisposta di sessioni.js)
    const esitoChecklist = (ok, errore) => {
      // chi ha mandato una riga sa se è arrivata: la scheda interattiva (schedaui.js, #7885) non ha una bozza qui sotto
      if (riga) setShared("arturo.riga.esito", { chiave: k, testo, ok, errore: errore ?? null, quando: Date.now() });
      const voce = esitoFaiOra(ok, errore);
      const st = dopoRisposta({ bozze: shared("arturo.checklist.bozze"), mandate: shared("arturo.checklist.mandate"), aperte: shared("arturo.checklist.aperte") },
        s.sessionId, { ok, errore, testo });
      if (!st) return voce;
      setShared("arturo.checklist.bozze", st.bozze);
      setShared("arturo.checklist.mandate", st.mandate);
      setShared("arturo.checklist.aperte", st.aperte);
    };
    if (!carta) {
      const w = scriviA({ vista: "sessione", sessione: k, vecchia: s.vecchia }, s, schedeRisposta(s));
      if (w.errore) {
        esitoChecklist(false, w.errore);  // senza, la scelta restava "in viaggio" per sempre (#7778)
        return notify({ title: `Non scrivo a ${titolo(s)}`, body: `${w.errore[0].toUpperCase()}${w.errore.slice(1)}.`, level: "warning", timeout: 6000 });
      }
    }
    const c = carta ?? { chiave: k, macchina: s.macchina, progetto: s.progetto ?? null };
    const canale = canaleRisposta(s, c, schedeRisposta(s));
    const apri = (perche) => {
      terminale();
      this.premi(s, cx);
      notify({ title: perche ? `Scrivi tu in ${titolo(s)}: ${perche}` : `Scrivi in ${titolo(s)}`, body: testoPerSessione(testo), level: perche ? "warning" : "info", timeout: 12000 });
    };
    // un testo scritto a mano (N su una riga, la checklist) non è una risposta a un permesso, nemmeno se dice "Approva":
    // il permesso può essere arrivato mentre la persona scriveva (#7885). La carta resta nel Direttore.
    if (riga && canale === "permesso") {
      apri("prima c'è un permesso da decidere");
      esitoChecklist(false, "la sessione aspetta un permesso: decidi lì, poi rimanda");
      registraRisposta(rigaRisposta(c, testo, canale, "aperta"));
      return;
    }
    this.risposte = { ...(this.risposte ?? {}), [k]: Date.now() };
    this.aggiornaCoda();
    if (canale === "permesso") return this.rispondiPermesso(s, c, testo, apri, cx, p);
    if (canale === "dialogo" || canale === "apri") {
      apri(null);
      esitoChecklist(false, canale === "dialogo" ? "la sessione era ferma su un dialogo: rispondi lì, poi rimanda" : "la sessione è fuori da Herdr: scrivila tu");
      registraRisposta(rigaRisposta(c, p?.scelta ?? testo, canale, "aperta", null, p?.nota));
      return;
    }
    const da = Date.now();
    const muto = riga && esitoMuto(shared("arturo.checklist.partite"), shared("arturo.checklist.bozze"), s.sessionId, testo);
    cx.spawn(async (cx) => {
      let r;
      try { r = await rispondiSessione(s, testoPerSessione(testo), canale); } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 160) }; }
      const voce = esitoChecklist(Boolean(r?.ok), r?.errore);
      registraRisposta(rigaRisposta(c, p?.scelta ?? testo, canale, r?.ok ? "ok" : "errore", r?.errore, p?.nota));
      // ms: quanto è passato fra il gesto e l'arrivo (#8062). Senza, un invio lento non lasciava traccia
      registra("risposta", { macchina: s.host ?? "qui", sid: s.id, come: canale, ms: Date.now() - da, esito: r?.ok ? "ok" : "errore", errore: r?.errore });
      if (r?.ok && muto && listaInVista(s.sessionId)) return;
      if (r?.ok && voce) return notify({ title: `Partita in ${titolo(s)}`, body: `${voce.n}. ${voce.voce}`, level: "info", timeout: 6000 });
      if (r?.ok && riga && daScheda(testo)) return;
      if (r?.ok) return notify({ title: `Risposta a ${titolo(s)}`, body: testo.length > 400 ? `${testo.slice(0, 399)}…` : testo, level: "info", timeout: 6000 });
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
    if (!schedeRisposta(s)) this.premi(s, cx, true);
    // aprire la scheda può durare secondi: se intanto la sessione ha un'altra carta, o nessuna, il tasto non parte (#8042)
    const vale = () => this.trovaId(k)?.carta?.quando === s.carta?.quando;
    cx.spawn(async (cx) => {
      let r;
      try { r = await rispondiPermesso(s, c, g, vale); } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 160) }; }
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
  // commento di C. gestoCoda() di coda-logica.js dice cosa fa il gesto; Scarta toglie la carta
  // da questa macchina (scartate.json), il resto passa da rispondiCoda.
  gestoDaCoda(k, gesto, commento, cx, impronta = null) {
    const c = (shared("arturo.coda") ?? []).find((x) => x?.chiave === k);
    if (c && impronta && improntaCarta(c) !== impronta) return notify(CAMBIATA);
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

  // I giudizi del capo sulle carte delle sessioni (volta_capo.py prendi, #5723). Un capo che non risponde lascia
  // quelli di prima, e così uno script che non risponde.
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
};
