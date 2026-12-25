// La coda di Sposta e la Coda delle carte (#5585, sesto pezzo): "Sposta su" e "Sposta tutto su…", la coda
// che sposta una sessione alla volta, gli spostamenti rimasti in volo da una ricarica, e le carte della Coda
// con le righe dell'Orchestratore in shared. Metodi di Volta: volta.js li mette sulla classe.

import { VOLO_FRESCO_MS, chiave, esitoSposta, riprovaSposta, titolo, voloSposta } from "./sessioni.js";
import { carte, conCapo, fondiDoppie, ordineCoda, rigaMisura, righeOrchestra, senzaRisposte, senzaScartate, siOggi, statoGiudice, statoMacchine } from "./coda-logica.js";
import { alLavoro, nonSiSposta, spostabili } from "./sposta.js";
import { esito } from "./config.js";
import { nomeMacchina } from "./dati.js";
import { notify, readTextFile, setShared, shared } from "herdr";
import { riprendiSposta, spostaSessione, spostamentiInVolo, togliVolo, tracciaSposta } from "./spostamento.js";

// Il giro dell'elenco: ogni 30 s, e subito dopo un gesto (aggiorna chiesto durante un giro ne fa partire un
// altro alla fine). Dal 17/11 girava ogni 10 s; dal 27/11 (#5587 F3.4) lo stato delle sessioni con una scheda
// viene da Herdr (guardaAgenti, ogni OGNI_AGENTI), e la sonda serve solo per ciò che Herdr non sa.
export const OGNI = 30000;

// Il testo di uno Sposta di cui non si sa la fine (`nonSiSa`, 13/12/2026, #7506): la sessione può essere ferma a
// metà, e l'elenco nasconde una sessione ferma per lo spostamento. La ricerca la trova lo stesso.
const cercala = (s, errore) => `"${titolo(s)}": ${errore}. Se non è nell'elenco, cercala con la ricerca.`;

// I metodi di Volta (volta.js) staccati qui; volta.js li mette sulla classe con Object.assign.
export const codasposta = {
  // Quante sessioni aspettano di spostarsi o si stanno spostando (la pastiglia "Sposta tutto su…").
  inCoda() {
    return Object.keys(this.codaSposta ?? {}).length;
  },

  // "arturo.volta-sposta-<chiave>-<macchina>": "Sposta su" della testata o del menu (sposta.js) o herdr-app
  // do. La sessione entra nella coda: riparte sull'altra macchina con la stessa conversazione
  // (volta_sposta.py), subito anche se sta lavorando. Intanto la riga dice dove va, e a fine lavoro un
  // avviso dice com'è andata. `zitto`: niente avvisi per la singola sessione (Sposta tutto ne dà uno).
  // true se la sessione è entrata in coda.
  spostaId(macchina, id, cx, zitto = false) {
    const s = this.trovaId(id);
    if (!s) return false;
    const no = nonSiSposta(s) ?? ((s.host ?? "qui") === macchina ? `È già su ${nomeMacchina(macchina)}.` : null);
    if (no) {
      if (!zitto) notify({ title: "Non la sposto", body: no, level: "warning" });
      tracciaSposta(s, "comando", { a: macchina, id, no }, true);
      return false;
    }
    const k = chiave(s);
    // "allinea" è la riapertura di allineaSpazi: la richiesta entra in coda, e giraCoda aspetta che finisca
    // (12/12/2026). Prima del segno in faccio entrava in coda; col segno si perdeva senza avviso.
    if ((this.faccio[k] && this.faccio[k] !== "allinea") || this.codaSposta[k]) {
      tracciaSposta(s, "comando", { a: macchina, id, no: "già in corso o in coda", faccio: this.faccio[k] ?? null, coda: this.codaSposta[k] ?? null });
      return false;
    }
    tracciaSposta(s, "comando", { a: macchina, id, da: s.host ?? "qui", alLavoro: alLavoro(s) }, true);
    this.codaSposta[k] = { macchina, id: s.id, da: s.host ?? "qui", dopo: 0 };
    this.spostoSu = { ...(this.spostoSu ?? {}), [k]: macchina };
    if (!zitto && alLavoro(s)) notify({ title: `La interrompo e la sposto su ${nomeMacchina(macchina)}`, body: titolo(s), level: "info", timeout: 5000 });
    cx.notify();
    this.giraCoda(cx);
    return true;
  },

  // "arturo.volta-spostatutto-<macchina>": "Sposta tutto su…" della barra. Ogni sessione spostabile
  // delle altre macchine entra nella coda (spostabili di sposta.js); un avviso solo dice quante.
  spostaTutto(macchina, cx) {
    const l = spostabili(this.vis()?.sessioni ?? [], macchina);
    const prese = l.filter((s) => this.spostaId(macchina, chiave(s), cx, true));
    if (!prese.length) return notify({ title: "Niente da spostare", body: `Nessuna sessione da portare su ${nomeMacchina(macchina)}.`, level: "info", timeout: 4000 });
    const alLavoroOra = prese.filter(alLavoro).length;
    notify({ title: `Sposto ${prese.length === 1 ? "1 sessione" : `${prese.length} sessioni`} su ${nomeMacchina(macchina)}`,
      body: `Una alla volta${alLavoroOra ? `; ${alLavoroOra} a metà lavoro, che riprende di là` : ""}.`, level: "info", timeout: 6000 });
  },

  // La coda di Sposta: una sessione alla volta, perché due spostamenti nello stesso repository farebbero
  // git pull e worktree add insieme. Una che lavora parte come le altre (11/12/2026):
  // volta_sposta.py interrompe il turno, e di là la sessione scrive l'handoff e riprende.
  // Un turno che non si legge (`nonLetto`, #6110) si riprova ogni minuto, al più SPOSTA_NON_LETTO_MAX volte
  // (riprovaSposta di sessioni.js), dal primo controllo e dal secondo (#6126). Una sessione sparita dall'elenco, chiusa o già altrove esce dalla coda. La coda vive in questa
  // finestra: chiudere Volta la svuota, e le sessioni restano dove sono.
  giraCoda(cx) {
    this.pubblicaSposto();
    if (this.spostando) return;
    const vive = this.vis()?.sessioni ?? [];
    const ora = Date.now();
    for (const [k, v] of Object.entries(this.codaSposta)) {
      const s = vive.find((x) => chiave(x) === k);
      if (!s || nonSiSposta(s)) { delete this.codaSposta[k]; continue; }
      // un aggancio che si sta aprendo (clic in coda, veglia) non ha ancora la scheda che Sposta chiude:
      // partirebbe dopo claude stop e riaccenderebbe la copia di partenza (#5635). Si aspetta il giro dopo.
      if (v.dopo > ora || this.apro[k] || this.veglio[k] || this.sposto[k]) continue;
      // Anche un gesto in corso sulla sessione (12/12/2026): Cambia progetto e allineaSpazi chiudono la scheda e
      // la riaprono (spostaScheda), e fra le due la coda partiva e la riapertura riaccendeva la partenza.
      if (this.faccio[k]) continue;
      const mio = (this.spostando = Date.now());
      this.faccio[k] = "sposta";
      this.pubblicaSposto();
      cx.notify();
      cx.spawn(async (cx) => {
        let r;
        try { r = await spostaSessione(s, v.macchina, (ms) => cx.sleep(ms)); } catch (e) {
          r = { errore: String(e?.message ?? e).slice(0, 160) };
          await tracciaSposta(s, "caduto", { errore: r.errore });
        }
        await tracciaSposta(s, "fine", { esito: r });
        this.finitoSposta(s, v, r, cx, mio);
      });
      return;
    }
    this.pubblicaSposto();
  },

  // Le sessioni che si spostano o aspettano in coda, in shared arturo.volta.sposto ({ chiave: macchina }):
  // tornataShell di aperture.js gira anche nelle altre copie del mod, e non riapre la copia di partenza (#5635).
  pubblicaSposto() {
    const m = Object.fromEntries(Object.entries(this.codaSposta ?? {}).map(([k, v]) => [k, v.macchina]));
    for (const [k, v] of Object.entries(this.faccio ?? {})) if (v === "sposta") m[k] = this.spostoSu?.[k] ?? m[k] ?? "?";
    if (JSON.stringify(m) !== JSON.stringify(shared("arturo.volta.sposto") ?? {})) setShared("arturo.volta.sposto", m);
  },

  // Dopo uno spostamento (dalla coda o ripreso): libera la coda, dice com'è andata e passa al prossimo.
  // `v` = { macchina, id, da, nonLetti }. Una sessione che ha cominciato un turno (`lavora`) torna in coda;
  // una con il turno non letto (`nonLetto`) ci torna per un numero limitato di volte (riprovaSposta).
  finitoSposta(s, v, r, cx, mio) {
    const k = chiave(s);
    // uno Sposta appeso e già lasciato andare (sciogliAppese) non tocca quello partito dopo
    if (this.spostando !== mio) return;
    delete this.faccio[k];
    this.spostando = false;
    const ancora = riprovaSposta(v, r, Date.now(), OGNI);
    if (ancora) this.codaSposta[k] = ancora;
    else {
      delete this.codaSposta[k];
      if (r.errore) {
        if (r.nonSiSa) notify({ title: `Non so se è su ${nomeMacchina(v.macchina)}`, body: cercala(s, r.errore), level: "error" });
        else notify({ title: `Non la sposto su ${nomeMacchina(v.macchina)}`, body: r.errore, level: "error" });
        this.avvisa(s, r.nonSiSa ? `Non so dov'è finita: ${r.errore}` : `Non la sposto: ${r.errore}`, cx);
      } else if (r.avviso) notify({ title: `Spostata su ${nomeMacchina(v.macchina)}, con un problema`, body: r.avviso, level: "warning" });
      else notify({ title: `Spostata su ${nomeMacchina(v.macchina)}`, body: titolo(s), level: "info", timeout: 5000 });
    }
    this.aggiorna(cx);
    cx.notify();
    this.giraCoda(cx);
  },

  // Una voce di volo.json scartata perché vecchia (13/12/2026, #7506): il Mac è rimasto spento più di due ore a
  // metà Sposta, e nessuno diceva com'era andata. Se il file d'esito dice spostata, la sessione sta nell'elenco e
  // l'avviso non serve. Una voce rotta non ha un titolo da dire, ed esce in silenzio.
  async avvisaScartata(v) {
    if (voloSposta(v, v?.dal) === "scarta") return;
    const p = esitoSposta(await readTextFile(v.file).catch(() => null), v.dal, Date.now(), nomeMacchina(v.macchina));
    if (p.fatto?.attach?.length) return;
    const errore = p.fatto?.errore ?? p.errore ?? "nessuna risposta";
    notify({ title: `Non so se è su ${nomeMacchina(v.macchina)}`, body: cercala(v.s, errore), level: "error" });
  },

  // Gli spostamenti rimasti in volo da una ricarica del mod (#5559, voloSposta di sessioni.js): al
  // caricamento Volta li riprende uno alla volta, come la coda. Uno che un'altra copia viva segue
  // ("altrui") si riguarda dopo VOLO_FRESCO_MS, finché non finisce o resta senza nessuno; per al più un'ora.
  riprendiVolo(cx) {
    if (this.riprendo) return;
    this.riprendo = true;
    cx.spawn(async (cx) => {
      try {
        for (let giri = 0; giri < 180; giri++) {
          let altrui = false;
          for (const { k, v } of await spostamentiInVolo()) {
            const che = voloSposta(v, Date.now());
            if (che === "scarta") { await togliVolo(k); await this.avvisaScartata(v); continue; }
            if (che === "altrui" || this.faccio[chiave(v.s)]) { altrui = true; continue; }
            while (this.spostando) await cx.sleep(1000);
            const s = v.s, k2 = chiave(s);
            const mio = (this.spostando = Date.now());
            this.faccio[k2] = "sposta";
            this.spostoSu = { ...(this.spostoSu ?? {}), [k2]: v.macchina };
            this.pubblicaSposto();
            cx.notify();
            let r;
            try { r = await riprendiSposta(v, (ms) => cx.sleep(ms)); } catch (e) {
              r = { errore: String(e?.message ?? e).slice(0, 160) };
              await tracciaSposta(s, "caduto", { errore: r.errore });
            }
            await tracciaSposta(s, "fine", { esito: r, ripreso: true });
            this.finitoSposta(s, { macchina: v.macchina, id: s.id, da: s.host ?? "qui" }, r, cx, mio);
          }
          if (!altrui) break;
          await cx.sleep(VOLO_FRESCO_MS);
        }
      } finally { this.riprendo = false; }
    });
  },

  premiId(id, cx) {
    const s = this.trovaId(id);
    if (s) this.premi(s, cx);
  },

  // Le carte della Coda (#5720), già in ordine, senza quelle appena risposte (senzaRisposte) o scartate: la
  // parte coda.js e la barra di stato le leggono da shared arturo.coda. Il capo (#5723) mette i suoi giudizi
  // sulle carte delle sessioni (conCapo) e fonde le doppie; la misura della settimana va in
  // arturo.coda.misura, per la testata. Le righe delle sessioni dell'Orchestratore vanno in arturo.orchestra.
  // Prima della prima lettura non scrive niente (22/11/2026): a mod ricaricato le scritture vuote di init()
  // svuotavano l'Orchestratore fino al giro dopo. Le carte vengono dalle sessioni visibili, come le righe: una
  // sessione chiusa da te o in congedo non ha carta.
  aggiornaCoda() {
    // dal 10/12/2026 il Direttore tiene solo le sessioni: i task e le bozze stanno in Da fare
    if (!this.dati) return;
    const inVista = this.vis()?.sessioni;
    const cc = fondiDoppie(senzaScartate(senzaRisposte(ordineCoda(conCapo(carte(inVista), this.uf)), this.risposte), this.scartate));
    this.scriviSeCambia("arturo.coda", cc);
    const m = rigaMisura(this.uf?.misura);
    if (m !== (shared("arturo.coda.misura") ?? null)) setShared("arturo.coda.misura", m);
    // l'Orchestratore (Fase 2, #6185): tutte le sessioni visibili, i sì di oggi e lo stato del giudice
    // in testa lo stato delle macchine (step 4 del piano, 22/11/2026): chi risponde, da quando no, chi decide
    const o = { righe: righeOrchestra(inVista), si: siOggi(this.dati?.sessioni), giudice: statoGiudice(this.dati?.macchine),
      macchine: statoMacchine(this.dati?.macchine, this.dati?.giuDa, nomeMacchina) };
    this.scriviSeCambia("arturo.orchestra", o);
  },

  // Scrive una chiave grande di shared solo se cambia, dal confronto col testo scritto l'ultima volta (#7298): prima
  // ogni giro la rileggeva intera da Herdr e ne rifaceva il testo per confrontarla. Vale per arturo.coda e
  // arturo.orchestra, che scrive solo questo metodo. La prima volta scrive sempre, e Herdr scarta un valore uguale.
  scriviSeCambia(k, v) {
    const testo = JSON.stringify(v);
    this.scritti ??= {};
    if (this.scritti[k] === testo) return;
    this.scritti[k] = testo;
    setShared(k, v);
  },
};
