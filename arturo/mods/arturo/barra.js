// La colonna di sinistra: il marchio, i progetti, il piede.

import { div, image, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { theme, run, agents, window, shared, setShared, nextCommand, updates, notify, layout } from "herdr";
import { todo, progetti, cartelle, progettiMemoria, frase, leggiReparti, giorniPrima } from "./dati.js";
import { VISTA_GG } from "./reparti.js";
import { statiQui } from "./terminali.js";
import { registra, annota } from "./registro.js";
import { STACK, CASA, CODA, senzaTessere, senzaCoda, pannelloConArturo, davantiDi, nodoLayout } from "./tessere.js";
import { scopriScheda, terminale } from "./casa.js";
import { ICONA, pulsante, pulsanteIcona, segnaleImpostazioni, apriFinestra, apriNota, apriElenco, nasceSu, nasceAltrove, apriSceltaMacchina, tasti, giraMovimento, giraMuto, apriImpostazioni } from "./comuni.js";
import { SPAZIO, MARGINE, RAGGIO, TESTO, PULSANTE, ICONA_MISURA } from "./misure.js";
import { contaNote } from "./nota.js";
import { progettoAdesso } from "./testata.js";
import { apriGuida } from "./guida.js";
import { apriSuggerimenti, esegui } from "./suggerimenti.js";
import { apriRevisione } from "./revisione.js";
import { revisione, settimanaDi } from "./settimana.js";
import { Volta } from "./volta.js";
import { impostaProgetti, rigaMod, decodifica, leggiProvaChecklist } from "./sessioni.js";
import { appesa } from "./tetti.js";
import { leggiGesto } from "./coda-logica.js";
import { leggiCompito } from "./compito-logica.js";
import { lavoraSu } from "./todo.js";
import { apri, nuova, nuovaScheda, conversazione, SUGGERIMENTI, compito, collegaDatabase, copiaGithub, apriNata, nataDietro } from "./aperture.js";
import { apriCompito } from "./comuni.js";
import { leggiUnisci, leggiLotto, leggiScartaDoppione } from "./progetti-logica.js";
import { conArturo } from "./sessioni.js";
import { apriUnisci } from "./unisci.js";
import { apriLotto } from "./lotto.js";
import { apriDoppioni } from "./doppioniui.js";
import { apriSkill } from "./skillui.js";
import { chiamaScheda } from "./schedaui.js";
import { apriNuovoProgetto } from "./nuovoui.js";
import { apriRinomina } from "./rinominaui.js";
import { chiaveCoppia } from "./doppioni.js";
import { apriMenuProgetto } from "./menusessione.js";
import { leggiComandoReparto } from "./repartomenu.js";
import { instrada, parteUso } from "./comandi.js";
import { contaUso } from "./uso.js";
import { apriDatiUso } from "./usoui.js";
import { apriSpostaTutto, pastigliaTutto, perSposta } from "./sposta.js";
import { apriContesto } from "./contestoui.js";
import { unisci, unisciLotto, scartaDoppione, riprendiDoppione, rileggiProgetti } from "./operazioni.js";
import { statiOra, passo, snella } from "./rilettura.js";

export class Marchio {
  render() {
    const t = theme();
    // ferma anche quando una sessione aspetta un permesso: il pulsare ridisegnava la finestra (#5488)
    const stella = image("mods/arturo/stella.svg").size(20).flex_none();
    const mac = window()?.platform === "macos" && !window()?.fullscreen;
    // il nome a 17 e la stella a 20 sono il marchio, fuori dalla scala dei testi; 84 lascia il posto ai semafori
    return h_flex().size_full().bg(t.chrome).pl(mac ? 84 : MARGINE + SPAZIO.m).pr(SPAZIO.l).gap(SPAZIO.m + 2).items_center()
      .child(stella)
      .child(div().id("marchio-nome").font_family("Arturo Archivo").text_size(17).text_color(t.foreground).child("Volta"));
  }
}

export class Barra {
  init(_p, cx) {
    this.chiesto = {};   // l'ultimo comando arrivato per ogni verbo, per rifarlo dall'avviso di rotto()
    this.vista = null;
    this.errore = null;
    // I progetti noti per la colonna, letti da shared una volta sola (#7298): 65 KB che ogni disegno e ogni giro
    // rileggevano. Li scrive solo carica(), che da lì in poi li dà alla colonna da sé.
    impostaProgetti(shared("arturo.progetti"));
    // In cima alla barra: tutte le sessioni di tutte le macchine (Volta, volta.js).
    this.volta = new Volta();
    this.volta.init(cx);
    // All'avvio lo stack "lavoro" mostra il terminale anche se .state/ ha salvato le tessere (sonda D2 del
    // 12/11): la barra c'è sempre, la parte Casa nasce solo a ⌘T.
    terminale();
    this.carica(cx);
    // La guida si apre da sola la prima volta, per chi arriva da /setup e per chi usa già Arturo.
    this.primoAvvio = !shared("arturo.guida");
    if (this.primoAvvio) cx.timer.after(900, () => { setShared("arturo.guida", "vista"); apriGuida(); });
    // Il giro lungo prende i todo cambiati altrove (un'altra macchina, la fonte del team). Era di 30 s: con
    // 600 KB a lettura (#7032) erano quasi 3000 letture al giorno.
    cx.timer.every(GIRO_MS, (cx) => this.carica(cx));
    // I todo cambiano quando una sessione finisce di lavorare, anche una in background di questa macchina
    // che Herdr non vede (statiQui), o quando il pannello ne scrive uno (shared arturo.scritto). Prima la
    // barra rileggeva a ogni cambio di stato di qualunque sessione (#7032): rilettura.js dice quando.
    this.scritto = shared("arturo.scritto") ?? "";
    cx.timer.every(3000, (cx) => {
      const ora = statiOra(agents(), statiQui());
      const scritto = shared("arturo.scritto") ?? "";
      const p = passo({ prima: this.statiPrima, ora, scrittoPrima: this.scritto, scritto, scadenza: this.scadenza, adesso: Date.now() });
      this.statiPrima = ora;
      this.scritto = scritto;
      this.scadenza = p.scadenza;
      if (p.leggi) this.carica(cx);
      this.pannelloArturo(cx);
      chiamaScheda().catch(() => {});
    });
    // I comandi "arturo.<nome>" (comandi.js dice cosa chiede ognuno). Un comando che si rompe non ferma
    // il ciclo: senza il try la barra smetteva di rispondere ai tasti fino al riavvio.
    // Il comando gira in un lavoro suo, dopo uno sleep(0) (#7295): il tetto di QuickJS non si cattura, e se
    // scattava dentro il ciclo il ciclo moriva senza catch, con ⌘N e ⌘K muti fino al reload del mod.
    // cx.spawn chiama il corpo subito: senza lo sleep(0) il comando resterebbe nella continuazione del ciclo.
    cx.spawn(async (cx) => {
      for (;;) {
        const c = await nextCommand();
        const x = instrada(c);
        // il percorso di ⌘N lasciava zero righe nel registro (6/12): ora ogni comando ne lascia una
        if (x.verbo !== "ci-sei") registra("comando", { verbo: x.verbo });
        this.chiesto[x.verbo] = c;
        const parte = parteUso(x.verbo);
        if (parte !== false) contaUso(parte);
        cx.spawn(async (cx) => {
          await cx.sleep(0);
          try { this.comando(x, cx); } catch (e) { this.rotto(c, e); }
          cx.notify();
        });
      }
    });
  }

  // Senza la CLI di Arturo il pannello Da fare si nasconde (pannelloConArturo di tessere.js); quando Arturo
  // arriva torna, e la barra rilegge todo e progetti. Al primo avvio la prima lettura parte prima che si sappia
  // che Arturo non c'è: il suo errore si toglie qui, entro 3 s, e non al giro di GIRO_MS (14/12/2026, #7506).
  pannelloArturo(cx) {
    const con = conArturo(shared("arturo.capacita"));
    if (con && this.senza) { this.senza = false; this.carica(cx); }
    else if (!con && !this.senza) { this.carica(cx); cx.notify(); }
    const lay = layout(), p = nodoLayout(lay, "pannello");
    if (!p || (con && davantiDi(lay) === CASA)) return;   // con Progetti davanti resta nascosto: torna all'uscita
    const d = pannelloConArturo(con, Boolean(p.hidden), this.pannelloMio);
    this.pannelloMio = d.mio;
    if (d.fai) run(d.fai, { id: "pannello" });
  }

  // `c`: il comando, o il suo verbo da lungo(). Il clic sull'avviso rimanda il comando com'era arrivato (#7140).
  rotto(c, e) {
    annota(c, e);
    notify({ title: "Un comando di Volta non è riuscito", body: "Clicca per riprovare. Se torna, chiedi in una sessione di guardare il registro di Volta.", level: "error",
      action: { name: `arturo.${this.chiesto[c] ?? c}` } });
  }

  // ⌘T senza Arturo apre una sessione nuova al posto delle tessere: la prima volta lo dice (#7161), perché chi ha
  // Arturo e vede questo avviso sa che Volta non lo trova. Una volta per finestra: senza Arturo Volta va lo stesso.
  avvisaSenza() {
    if (this.dettoSenza) return;
    this.dettoSenza = true;
    notify({ title: "Volta non trova Arturo", body: "Apro una sessione nuova. I progetti e i todo compaiono quando Arturo è installato su questa macchina.", level: "info" });
  }

  // Un comando lungo (una nascita, lo scatto della finestra per una nota) parte e il ciclo non lo
  // aspetta: con l'await una sessione che nasce in sei minuti teneva in coda tutti i comandi dopo.
  lungo(c, cx, lavoro) {
    cx.spawn(async (cx) => {
      try { await lavoro(); } catch (e) { this.rotto(c, e); }
      cx.notify();
    });
  }

  // Un gesto della persona che porta davanti una sessione: prima toglie le tessere o il Direttore, che la coprirebbero
  // (#7822). Subito e non a sessione nata: chi intanto riapre le tessere le tiene.
  davanti(c, cx, lavoro) { scopriScheda(); this.lungo(c, cx, lavoro); }

  // Esegue un comando già letto da instrada(). Niente await: i lunghi passano da lungo().
  comando({ verbo, arg }, cx) {
    const c = verbo;
    if (c === "casa" && arg) { setShared("arturo.casa.vista", arg); setShared("arturo.casa.nodi", true); }
    if (c === "ci-sei") setShared("arturo.barra.viva", Date.now());
    else if (c === "apri") apriFinestra();
    else if (c === "progetto") { if (arg) this.davanti(c, cx, () => apri(arg)); }
    else if (c === "conversazione") { if (arg) this.lungo(c, cx, () => conversazione(arg)); }
    // "Chi lo fa: Claude" nel pannello Da fare: il todo è da fare, lavoraSu lo mette in corso e fa partire Claude (#6981).
    else if (c === "lavora-todo") this.lungo(c, cx, () => lavoraSu(arg.slug, { id: arg.id, titolo: decodifica(arg.hex), stato: "da fare" }));
    else if (c === "vai-todo") this.lungo(c, cx, () => lavoraSu(arg.slug, { id: arg.id, titolo: decodifica(arg.hex), stato: "in corso" }));
    // ⌘N: il dialogo del compito nuovo; il compito scritto fa nascere la sessione nel progetto scelto (#6186).
    else if (c === "compito") apriCompito(arg ? decodifica(arg) : "");
    else if (c === "compito-vai") { const x = leggiCompito(arg, shared("arturo.progetti")); if (x) this[x.apri ? "davanti" : "lungo"](c, cx, () => compito(x)); }
    // Unisci a… (#6187): il dialogo dal menu di un progetto; l'unione vera solo dal suo pulsante Unisci. Dopo
    // un'unione riuscita la barra rilegge i progetti, così il doppione sparisce subito.
    else if (c === "unisci") apriUnisci(arg);
    else if (c === "menu-progetto") apriMenuProgetto(arg.slug, shared("arturo.progetti")?.[arg.slug]?.titolo, arg.dove);
    else if (c === "unisci-prova") { const x = leggiUnisci(arg); if (x) apriUnisci(x.perdente, x.vincitore); }
    // Un progetto che la barra non ha ancora letto si rilegge prima di dire "Non conosco" (#6314).
    else if (c === "unisci-vai") { const x = leggiUnisci(arg); if (x) this.lungo(c, cx, () => unisci(x.perdente, x.vincitore, rileggiProgetti(() => this.carica(cx, true))).then((v) => { if (v.stato === "fatto" || v.stato === "gia") this.carica(cx); })); }
    // Unisci ed Elimina su più progetti (#6681). "lotto-prova" apre il dialogo del lotto sull'anteprima.
    else if (c === "lotto-prova") { const x = leggiLotto(arg); if (x) apriLotto(x.perdenti, x.vincitore); }
    // "lotto-vai" è il lotto vero, uno alla volta, che si ferma al primo errore. La barra rilegge i progetti a
    // lotto finito, se almeno uno è passato.
    else if (c === "lotto-vai") { const x = leggiLotto(arg); if (x) this.lungo(c, cx, () => unisciLotto(x.perdenti, x.vincitore, rileggiProgetti(() => this.carica(cx, true))).then((s) => { if (s.fatti?.length) this.carica(cx); })); }
    // Cerca doppioni (#6188): la revisione delle coppie probabili; lo scarto di una coppia lo scrive la barra.
    else if (c === "doppioni") apriDoppioni();
    // Nuovo progetto (22/11/2026): il dialogo crea il progetto con Arturo, poi chiede alla barra di rileggere.
    else if (c === "nuovo-progetto") apriNuovoProgetto();
    else if (c === "collega-database") this.davanti(c, cx, () => collegaDatabase());
    else if (c === "copia-github") this.davanti(c, cx, () => copiaGithub());
    else if (c === "rileggi-progetti") this.carica(cx);
    // Rinomina un progetto (#6681): il dialogo chiama Arturo da sé, poi chiede alla barra di rileggere.
    else if (c === "rinomina-progetto") apriRinomina(arg);
    else if (c === "titolo-progetto") apriRinomina(arg, "", true);
    else if (c === "doppioni-scarta") { const x = leggiScartaDoppione(arg); if (x) this.lungo(c, cx, () => scartaDoppione(chiaveCoppia(x.a, x.b))); }
    else if (c === "doppioni-scartate") apriDoppioni(true);
    else if (c === "doppioni-riprendi") { const x = leggiScartaDoppione(arg); if (x) this.lungo(c, cx, () => riprendiDoppione(chiaveCoppia(x.a, x.b))); }
    // i gesti fatti coi todo e la memoria di Arturo, senza la sua CLI (F5 del piano, #6827): lo dice
    else if (CHIEDONO_ARTURO.has(c) && !conArturo(shared("arturo.capacita"))) notify({ title: "Questo comando chiede Arturo", body: "Volta funziona anche senza: todo, progetti e contesto arrivano con Arturo installato.", level: "info", timeout: 4000 });
    else if (c === "chiedi") apriSuggerimenti();
    else if (c === "suggerimento") { const s = SUGGERIMENTI.find((x) => x.id === arg); if (s) this.lungo(c, cx, () => esegui(s)); }
    else if (c === "settimana") apriRevisione();
    else if (c === "guida") apriGuida(arg);
    else if (c === "skill") apriSkill();
    else if (c === "scheda-uso") registra("scheda", arg);
    else if (c === "piano-uso") registra("piano", arg);
    else if (c === "nuova") this.davanti(c, cx, () => (arg ? nuova(decodifica(arg)) : nuova()));
    else if (c === "dove-scelta") apriSceltaMacchina();
    else if (c === "dove") setShared("arturo.dove", arg);
    else if (c === "nota") this.lungo(c, cx, () => apriNota(arg));
    else if (c === "note") apriElenco();
    else if (c === "versione") { const m = shared("arturo.mod"); notify({ title: rigaMod(m)?.testo ?? "Volta non ha ancora una versione", body: (m?.programmi?.app?.esito === "ricompila" ? m.programmi.app.motivo : null) ?? m?.motivo ?? `Ultimo controllo: ${m?.esito ?? "mai"}.`, level: "info" }); }
    else if (c === "gruppi") { setShared("arturo.volta.gruppi", arg); if (arg === "macchina") setShared("arturo.volta.vista", "sessioni"); }
    else if (c === "vista") { this.volta.giraVista(arg); cx.notify(); }
    else if (c === "reparto") { const x = leggiComandoReparto(arg); if (x) this.volta.cambiaReparto(x, cx); }
    else if (c === "movimento") giraMovimento(arg);
    else if (c === "muto") giraMuto(arg);
    else if (c === "impostazioni") apriImpostazioni();
    else if (c === "dati-uso") apriDatiUso();
    // ⌘T: le tessere al posto del terminale; il segno dice alla parte Casa di ripartire dal campo vuoto.
    // Un layout senza tessere (fatto a mano, di Herdr) apre la sessione nuova, la prima tessera (#5456).
    // Senza la CLI di Arturo non ci sono progetti da mostrare: ⌘T apre la sessione nuova, come senza tessere.
    else if (c === "casa" && !conArturo(shared("arturo.capacita"))) { this.avvisaSenza(); this.lungo("volta-nuova", cx, () => nuovaScheda()); }
    else if (c === "casa" && senzaTessere(layout())) this.lungo("volta-nuova", cx, () => nuovaScheda());
    else if (c === "casa") { run("layout.select", { stack: STACK, child: CASA }); setShared("arturo.casa.apri", Date.now()); }
    else if (c === "casa-chiudi") terminale();
    // ⌘J: l'Orchestratore (la Coda, coda.js) al posto del terminale (#5720, #6185); il segno dice alla parte
    // di ripartire dalla prima riga. Un layout di prima del 15/11 non ha la Coda: lo dice, senza avviso d'errore.
    else if (c === "coda" && senzaCoda(layout())) notify({ title: "Il Direttore non c'è in questa finestra", body: "Questa finestra è di una versione vecchia: aggiorna Volta e riaprila.", level: "warning" });
    else if (c === "coda") { run("layout.select", { stack: STACK, child: CODA }); setShared("arturo.coda.apri", Date.now()); }
    else if (c === "coda-rispondi") this.volta.rispondiCoda(arg.chiave, decodifica(arg.testo), cx, null, false, arg.impronta);
    else if (c === "coda-riga") this.volta.rispondiCoda(arg.chiave, decodifica(arg.testo), cx, null, true);
    else if (c === "giudice") this.volta.giudice(cx);
    // ⌘⇧S: la checklist della ripartenza (checklist.js); dalla Coda con la chiave della sessione.
    else if (c === "checklist") this.volta.checklist(arg);
    else if (c === "checklist-prova") { const p = leggiProvaChecklist(arg); if (p) setShared("arturo.checklist.prova", { ...p, quando: Date.now() }); }
    else if (c === "coda-gesto") { const x = leggiGesto(arg.dati); if (x) this.volta.gestoDaCoda(arg.chiave, x.gesto, x.commento, cx, x.impronta); }
    else if (c === "volta-nuova") this.lungo(c, cx, () => nuovaScheda());
    else if (c === "volta-giro") this.volta.giro(arg, cx);
    else if (c === "volta-aspetta") this.volta.prossimaCheAspetta(cx);
    else if (c === "volta-chiudi") this.volta.chiudiDavanti(cx, arg);
    else if (c === "volta-annulla") this.volta.annulla(null, cx);
    else if (c === "contesto") apriContesto(arg);
    else if (c === "volta-menu") this.volta.menuId(arg);
    else if (c === "volta-altro") this.volta.altroId(arg, cx);
    else if (c === "volta-cambia") this.volta.cambiaComando(arg, cx);
    else if (c === "volta-gesto") this.volta.gestoId(arg.verbo, arg.id, cx);
    else if (c === "volta-sposta") this.volta.spostaId(arg.macchina, arg.id, cx);
    else if (c === "volta-riprendi") this.volta.riprendiId(arg.macchina, arg.id, cx);
    else if (c === "volta-spostatutto" && !arg) apriSpostaTutto((this.volta.vis()?.sessioni ?? []).map(perSposta));
    else if (c === "volta-spostatutto") this.volta.spostaTutto(arg, cx);
    // una sessione appena nata da ⌘N non è ancora nell'elenco: la apre chi l'ha fatta nascere (#7301). Il Direttore e le
    // tessere la coprirebbero (#7825); per le altre li toglie premi()
    else if (c === "volta" && nataDietro(arg, this.volta.dati?.sessioni)) { scopriScheda(); this.lungo(c, cx, () => apriNata(arg)); }
    else if (c === "volta") this.volta.premiId(arg, cx);
  }

  // Una lettura alla volta. Una che non torna si lascia andare dopo due volte LETTURA_MS (#6109): prima la
  // barra dei progetti restava ferma fino al ricarico del mod. Solo l'ultima partita spegne inCorso.
  // `forza`: arturo.letto si scrive anche se i todo sono gli stessi, per chi aspetta la lettura (rileggiProgetti).
  carica(cx, forza = false) {
    if (forza) this.forza = true;
    // Senza la CLI di Arturo niente todo né progetti da leggere: una volta le mappe vuote, poi niente. Vale anche
    // con una lettura in corso, che tornando trova ultimaCarica cambiata e non scrive il suo errore.
    if (!conArturo(shared("arturo.capacita"))) {
      // Nessuna lettura parte: inCorso si spegne subito, o la prima carica dopo l'arrivo di Arturo aspetterebbe
      // due volte LETTURA_MS (revisione del 7/12, #7325).
      this.ultimaCarica = Math.max(Date.now(), (this.ultimaCarica ?? 0) + 1);
      this.inCorso = false;
      if (!this.senza) { this.senza = true; this.vista = null; this.errore = null; this.quanti = 0; impostaProgetti({}); setShared("arturo.progetti", {}); setShared("arturo.casa.progetti", []); this.mettiReparti([], null); }
      return;
    }
    if (this.inCorso && !appesa(this.inCorso, LETTURA_MS)) return;
    const mio = (this.inCorso = this.ultimaCarica = Date.now());
    cx.spawn(async (cx) => {
      let r = { ok: false, errore: "la lettura dei todo non è riuscita" }, divisi = null;
      const mosse = this.volta?.mosse;
      try {
        // I todo e i progetti dalla memoria di Arturo insieme: sono due processi indipendenti, e in fila il
        // giro aspettava la somma (revisione, 9/12/2026). Con un Arturo che non ha ancora il comando: le
        // cartelle dei progetti e le righe di stato del suo archivio, come prima (una fonte esterna può non averle).
        [r, this.memoria] = await Promise.all([todo(["--json"]), progettiMemoria()]);
        if (!this.memoria) {
          this.cartelle = await cartelle();
          const st = await todo(["progetti", "--json"]);
          this.stati = st.ok ? st.json?.stati ?? {} : {};
        }
        divisi = await leggiReparti();
      } catch (e) {
        r = { ok: false, errore: String(e?.message ?? e).slice(0, 160) };
      } finally {
        if (this.inCorso === mio) this.inCorso = false;
      }
      // una lettura lasciata andare e tornata tardi non scrive sopra quella partita dopo
      if (this.ultimaCarica !== mio) return;
      if (r.ok) {
        this.vista = snella(r.json);
        this.errore = null;
        // Per la testata e il pannello Da fare: il nome per la fonte, il titolo e la riga di ogni progetto.
        const mappa = {};
        const tutti = progetti(this.vista, this.extra());
        this.quanti = tutti.length;
        for (const p of tutti) {
          mappa[p.chiave] = { chiave: p.chiave, nome: p.nome ?? p.chiave, titolo: p.titolo, riga: p.calcolato ? "" : (p.riga ?? ""), macchine: p.macchine ?? [],
            ...(p.nomi?.length > 1 ? { nomi: p.nomi } : {}) };
          // Uno spazio aperto col nome alternativo trova lo stesso progetto.
          for (const a of p.alias ?? []) if (!(a in mappa)) mappa[a] = mappa[p.chiave];
        }
        impostaProgetti(mappa);
        // in shared solo se cambiano: ogni scrittura ridisegna le parti che le leggono (revisione, 9/12/2026)
        if (JSON.stringify(mappa) !== JSON.stringify(shared("arturo.progetti") ?? null)) setShared("arturo.progetti", mappa);
        this.mettiReparti(tutti, divisi, mosse);
        // Per le tessere di ⌘T (casa.js): i progetti nell'ordine della barra, con la frase dello stato.
        const casa = tutti.map((p) => ({ chiave: p.chiave, titolo: p.titolo, frase: frase(p.stato, p) }));
        if (JSON.stringify(casa) !== JSON.stringify(shared("arturo.casa.progetti") ?? null)) setShared("arturo.casa.progetti", casa);
        // arturo.letto solo se i todo sono cambiati (12/12/2026): a ogni valore nuovo il pannello Da fare e la
        // checklist rilanciano `arturo todo --progetto`, e ogni giro di GIRO_MS li rilanciava per niente.
        const impronta = JSON.stringify(r.json ?? null);
        // anche a impronta uguale se il pannello Da fare o la checklist non sono riusciti a leggere: rileggono al giro dopo
        if (this.forza || impronta !== this.impronta || shared("arturo.todo.errore")) {
          this.impronta = impronta; this.forza = false;
          if (shared("arturo.todo.errore")) setShared("arturo.todo.errore", false);
          setShared("arturo.letto", Date.now());
        }
        this.settimana();
      }
      else this.errore = r.errore;
      cx.notify();
    });
  }

  // I reparti per la colonna (#7946): le aree, l'ordine scelto a mano e i progetti in breve. La copia in shared resta su
  // disco: all'avvio la colonna nasce già intera, e non cresce qualche secondo dopo. `mosse`: quanti progetti erano stati
  // trascinati quando la lettura è partita; se intanto ne è stato trascinato un altro, l'ordine letto è già vecchio.
  mettiReparti(tutti, divisi, mosse) {
    if (!this.volta) return;
    const prima = this.volta.divisi;
    const d = divisi?.aree ? { ...divisi, ordine: prima && mosse !== this.volta.mosse ? prima.ordine : divisi.ordine,
      progetti: tutti.map((p) => ({ chiave: p.chiave, titolo: p.titolo, data: p.data ?? "", alias: p.alias ?? [] })), limite: giorniPrima(this.vista?.oggi, VISTA_GG) } : null;
    this.volta.divisi = d;
    if (JSON.stringify(d) !== JSON.stringify(shared("arturo.reparti") ?? null)) setShared("arturo.reparti", d);
  }

  // La revisione della settimana si apre da sola alla prima lettura di ogni settimana, se c'è qualcosa
  // da guardare. Al primo avvio no: c'è già la guida.
  settimana() {
    const ora = settimanaDi(this.vista?.oggi ?? "");
    if (!ora || shared("arturo.settimana") === ora) return;
    setShared("arturo.settimana", ora);
    const l = revisione(this.vista);
    if (!this.primoAvvio && (l.scaduti.length || l.te.length || l.fermi.length)) apriRevisione();
  }

  extra() {
    return { cartelle: this.cartelle ?? [], stati: this.stati ?? {}, memoria: this.memoria ?? null };
  }

  // Una colonna sola (12/11/2026, scelta): sotto i pulsanti, l'elenco di Volta per progetto a
  // tutta altezza. La sezione dei progetti aperti ("Adesso") doppiava i gruppi e lasciava all'elenco
  // metà colonna: un progetto senza sessioni si apre da Apri un progetto. I progetti si leggono ancora
  // qui (carica), per i titoli in shared arturo.progetti e per lo stato vuoto.
  render(cx) {
    const t = theme();
    // progetti() costa (cento e più voci, spazi di Herdr): il conto lo scrive carica()
    const quanti = this.quanti ?? 0;
    const v = this.volta ? this.volta.render(cx) : null;
    // Nasce su e Sposta tutto stanno in Impostazioni (22/12/2026): qui solo quando dicono qualcosa di adesso.
    const dove = nasceAltrove() ? nasceSu(t) : null;
    const tutto = this.volta ? pastigliaTutto(t, this.volta.inCoda()) : null;
    const NON_LEGGO = "Non riesco a leggere i todo di Arturo. Le conversazioni funzionano lo stesso.";
    let vuoto = null;
    if (this.senza) vuoto = null;
    // la prima lettura non è riuscita: vista resta null finché una non riesce, e prima la barra taceva (#7506)
    else if (this.vista === null && this.errore) vuoto = div().id("progetti-errore").px(MARGINE + SPAZIO.m).py(SPAZIO.s + 2).text_size(TESTO.corpo).text_color(t.muted).whitespace_normal().child(NON_LEGGO);
    else if (this.vista === null && !this.errore && !v) vuoto = div().id("progetti-vuoto").px(MARGINE + SPAZIO.m).py(SPAZIO.s + 2).text_size(TESTO.corpo).text_color(t.muted).child("Leggo i tuoi progetti…");
    else if (!quanti && this.vista !== null) vuoto = v_flex().px(MARGINE).gap(SPAZIO.l)
      .child(div().px(SPAZIO.s).text_size(TESTO.corpo).text_color(t.muted).whitespace_normal()
        .child(this.errore ? NON_LEGGO : "Non hai ancora progetti. Arturo può cercarli sul tuo computer e proporteli."))
      .when(!this.errore, (el) => el.child(pulsante("trova", "search", "Trova i miei progetti", () => esegui(SUGGERIMENTI[0]), true)));
    // In cima (fase 4 del piano di design, #5371): il campo "Cerca o chiedi" apre la ricerca (⌘K), che trova
    // sessioni e progetti e manda anche una richiesta scritta; accanto, Nuova richiesta come icona, che apre lo stesso dialogo di ⌘N (#7889). "Apri un
    // progetto" stava qui come secondo pulsante: oggi lo fanno la ricerca e le tessere di ⌘T.
    const forte = quanti > 0 || Boolean(this.errore);
    const campo = h_flex().id("cerca").flex_1().min_w(0).h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center()
      .rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.raised).cursor_pointer()
      .hover((s) => s.bg(t.hover))
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
      .on_click(() => apriFinestra())
      .accessibility_label("Cerca o chiedi")
      .child(svg(ICONA("search")).size(ICONA_MISURA.grande).flex_none().text_color(t.muted))
      .child(div().flex_1().min_w(0).truncate().text_size(TESTO.corpo).text_color(t.muted).child("Cerca o chiedi"))
      .child(div().flex_none().text_size(TESTO.nota).text_color(t.dim).child(tasti().apri));
    const fila = [dove, tutto].filter(Boolean);
    // overflow_hidden sulla radice: quello che non entra si taglia qui e la barra non chiede più altezza
    // del suo posto nel layout.
    return v_flex().size_full().overflow_hidden().bg(t.chrome)
      .child(v_flex().id("barra-cima").flex_none().px(MARGINE).pt(SPAZIO.s).pb(SPAZIO.l).gap(SPAZIO.m)
        .on_size_change((m) => {
          const v = { altezza: Math.round(m.height) };
          if (shared("arturo.misura.cima")?.altezza !== v.altezza) setShared("arturo.misura.cima", v);
        })
        .child(h_flex().gap(SPAZIO.m).items_center()
          .child(campo)
          .child(pulsanteIcona("nuova", "square-pen", `Nuova richiesta · ${tasti().compito}`, () => apriCompito(), { forte })))
        .when(fila.length > 0, (el) => el.child(h_flex().flex_wrap().gap(SPAZIO.s + 2).children(fila))))
      .when(Boolean(vuoto), (el) => el.child(vuoto))
      .when(Boolean(v), (el) => el.child(v));
  }
}

// il tetto di una lettura della barra: tre comandi di Arturo (ARTURO_MAX_MS di config.js, 45 s) e le cartelle
const LETTURA_MS = 150000;
// Ogni quanto la barra rilegge i todo anche senza sessioni che finiscono (#7032).
const GIRO_MS = 120000;
// I comandi che senza la CLI di Arturo non hanno dati: il contesto, la settimana dei todo, la checklist.
const CHIEDONO_ARTURO = new Set(["contesto", "settimana", "checklist"]);
// Le note ancora da guardare (aperte o prese da Claude), da shared arturo.note della barra di stato: quelle che il clic
// mostra, cioè del progetto delle note. Prima contava ogni progetto, e diceva 6 accanto alle 5 della barra (26/12/2026).
const aperteNote = () => contaNote(shared("arturo.note"), progettoAdesso(shared("arturo.note.progetto"))).aperte;

export class Piede {
  // Una fila di icone alta PIEDE px (fase 4, #5371): prima erano cinque righe in 192 px, che toglievano
  // spazio all'elenco delle sessioni. Il nome di ogni voce sta nel suggerimento; Note porta il conto delle
  // note da guardare; Impostazioni un pallino (rosso per un avviso del mod, accento per un'app nuova
  // pronta) e, nel suo menu, la versione del mod.
  render() {
    const t = theme();
    const note = aperteNote();
    return h_flex().size_full().bg(t.chrome).border_t(1).border_color(t.border).px(MARGINE - SPAZIO.s).gap(SPAZIO.xs).items_center()
      .child(pulsanteIcona("chiedi", "mods/arturo/chiedi.svg", "Cosa posso chiedere", () => { contaUso("suggerimenti"); apriSuggerimenti(); }, { misura: "piccolo" }))
      .child(pulsanteIcona("apri-skill", "mods/arturo/skill.svg", "Skill", () => { contaUso("skill"); apriSkill(); }, { misura: "piccolo" }))
      .when(conArturo(shared("arturo.capacita")), (el) => el
      .child(pulsanteIcona("settimana", "mods/arturo/settimana.svg", "La settimana", () => { contaUso("settimana"); apriRevisione(); }, { misura: "piccolo" })))
      // Le note alla maniera di Agentation: il clic apre l'elenco; la nota nuova parte dallo scatto della
      // finestra, col tasto scritto nel suggerimento (#5156).
      // Senza Arturo le note restano sulla finestra, senza todo (F5 del piano, #6827).
      .child(pulsanteIcona("note", "pin", `Note · ${tasti().nota} nuova · ${tasti().elenco} elenco`, () => { contaUso("note"); apriElenco(); }, { misura: "piccolo", numero: note }))
      .child(pulsanteIcona("guida", "mods/arturo/guida.svg", "Guida", () => { contaUso("guida"); apriGuida(); }, { misura: "piccolo" }))
      .child(div().flex_1())
      // Un clic apre il menu col movimento, il muto, le impostazioni dell'app (⌘, le apre dirette) e la versione del mod.
      .child(pulsanteIcona("impostazioni", "settings", `Impostazioni · ${rigaMod(shared("arturo.mod"))?.testo ?? tasti().impostazioni}`, () => apriImpostazioni(),
        { misura: "piccolo", segnale: segnaleImpostazioni(Boolean(updates().app.ready)) }));
  }
}
