// Il congedo delle sessioni (#5585, quinto pezzo): l'elenco visibile senza chiuse e congedi, l'annullo
// della chiusura (#5883), le schede chiuse che mandano la sessione in congedo, i passi del congedo e le
// sessioni ferme da riprendere, congedare o staccare. Metodi di Volta: volta.js li mette sulla classe.

import { ANNULLA_MS, CONGEDO_MAX_MS, CONGEDO_RIPROVA_MS, CONGEDO_TENTATIVI, SCHEDA_CHIUSA_MS, conAnnullo, congedoSullaCopia, daAnnullare, daCongedare, diProva, inAnnullo, passoCongedo, registroProva, restanti, senzaAnnullo, senzaProve } from "./congedo-logica.js";
import { ENTRA, ESCE, SCALA_MAX, chiave, chiusa, impostaRipresa, congedoDalVivo, daQuanto, daRiprendere, dimenticata, giaCongedata, macchinaQui, conArturo, ricordaChiuse, ritardo, testoRipresa, titolo, trova, uscenti, visibili, dorme } from "./sessioni.js";
import { daStaccare, unisciStaccate, mute, occupanti, sparite, guardateDaTutti, daDi, etichettaVista, segnoCanonico } from "./aggancio.js";
import { lascia, dormitiDa, tettoDi } from "./tetti.js";
import { agganciFalliti } from "./aperture.js";
import { azioneSessione, congedaSessione } from "./dati.js";
import { config } from "./config.js";
import { nuda, schedeAgganciate, scordaFoto, staccaAggancio } from "./terminali.js";
import { registra } from "./registro.js";
import { closeOverlay, focused, notify, panes, readTextFile, setShared, shared, terminals, writeTextFile } from "herdr";
import { movimento } from "./comuni.js";
import { congedaDalVivo, riprendiDaSola } from "./risposte.js";

// Ogni quanto si ridisegna la riga "Si chiude fra N s · Annulla" di una sessione appena chiusa (#5883).
export const OGNI_ANNULLO = 1000;

// la ripresa da sola (#5882): la stessa sessione non si riprova prima di due minuti
export const RIPROVA_MS = 2 * 60000;

export const SPARITE_MAX = 3;

// la chiusura automatica rifiutata (12/12/2026): la stessa sessione non si riprova prima di tre ore
export const AUTO_PAUSA_MS = 3 * 3600000;

// Le chiusure decise da Volta si fermano se l'ultima lettura buona dell'elenco è più vecchia di così (#6906): una
// sessione che lì risulta ferma può avere ripreso a lavorare. Conta anche il sonno: al risveglio si aspetta un giro.
export const DATI_VECCHI_MS = 5 * 60000;

// I metodi di Volta (volta.js) staccati qui; volta.js li mette sulla classe con Object.assign.
export const congedo = {
  // Le sessioni in congedo (shared, così restano anche se il mod si ricarica): { chiave: c }. Una voce
  // scritta prima del 14/11 sta sotto il sessionId: si legge sotto la sua chiave (#5634).
  congedi() {
    const m = shared("arturo.volta.congedi") ?? {};
    return Object.fromEntries(Object.entries(m).map(([k, c]) => [c?.id ? chiave(c) : k, c]));
  },

  // L'elenco come lo vede chi usa la finestra: senza chiuse, sessioni in congedo e prove di un'altra sessione.
  vis() {
    return senzaProve(visibili(this.dati, this.congedi(), this.chiuse()), this.conScheda());
  },

  // Le sessioni chiuse da chi usa la finestra e rimaste in claude agents (chiusaDaTe di sessioni.js, 16/11/2026):
  // shared arturo.volta.chiuse, così restano fuori anche se il mod si ricarica.
  chiuse() {
    return shared("arturo.volta.chiuse") ?? {};
  },

  // Segna chiuse le sessioni di un congedo finito: la sessione e, se il congedo era passato alla copia,
  // l'originale. Senza claude rm restano in claude agents, e l'elenco le rimostrava (16/11/2026).
  ricorda(c) {
    if (!c?.id) return;
    const voci = [{ host: c.host, id: c.id }, ...(c.copiaDi ? [{ host: c.host, id: c.copiaDi }] : [])];
    setShared("arturo.volta.chiuse", ricordaChiuse(this.chiuse(), voci, Date.now()));
  },

  // Riaperta da chi usa la finestra (clic, ⌘K): via dalle chiuse, torna nell'elenco.
  riapri(s) {
    const ch = this.chiuse();
    if (!s || !ch[chiave(s)]) return;
    const { [chiave(s)]: _, ...resto } = ch;
    setShared("arturo.volta.chiuse", resto);
  },

  // L'elenco disegnato a sinistra: come vis(), e in più le sessioni chiuse da meno di ANNULLA_MS, con la riga
  // "Si chiude fra N s · Annulla" in `annullo` (#5883). Solo per il disegno: Sposta, il giro e la ricerca
  // usano vis(), e una sessione che si sta chiudendo non entra nei loro elenchi.
  visLista(ora = Date.now()) {
    const tutti = this.congedi();
    return senzaProve(conAnnullo(visibili(this.dati, senzaAnnullo(tutti, ora), this.chiuse()), tutti, ora), this.conScheda());
  },

  // Il conto alla rovescia delle sessioni appena chiuse (#5883): un disegno al secondo finché ce n'è una, e
  // il passo del congedo appena un'attesa finisce, senza aspettare il giro delle schede.
  giraAnnullo(cx) {
    const ora = Date.now();
    const l = Object.entries(this.congedi()).filter(([, c]) => inAnnullo(c, ora));
    const n = l.length;
    // nell'ultimo secondo la riga si dissolve (#5410), come quella della chiusura automatica
    for (const [k, c] of l) {
      if (!movimento() || this.escono[k] || Number(c.annulla) - ora > OGNI_ANNULLO) continue;
      this.escono[k] = true;
      cx.timer.after(Number(c.annulla) - ora + ESCE.duration + 50, (cx) => { delete this.escono[k]; cx.notify(); });
    }
    if (!n && !this.annulli) return;
    const finita = n < (this.annulli ?? 0);
    this.annulli = n;
    cx.notify();
    if (finita) this.passiCongedo(cx);
  },

  // ⌘Z (Ctrl+Alt+Z su Windows) o il clic sulla riga "Si chiude fra N s · Annulla" (#5883): il congedo non è
  // ancora partito (passoCongedo aspetta), la sua voce si toglie e la sessione si riapre in una scheda, con
  // lo stesso gesto del clic. `k`: la chiave della riga; senza, l'ultima sessione chiusa. Scaduta l'attesa
  // non annulla più niente: /fine potrebbe essere partito. true se ha annullato.
  annulla(k, cx) {
    const tutti = this.congedi(), ora = Date.now();
    const voce = k ? (inAnnullo(tutti[k], ora) ? [k, tutti[k]] : null) : daAnnullare(tutti, ora);
    if (!voce) return false;
    const [kc, c] = voce;
    const { [kc]: _, ...resto } = tutti;
    setShared("arturo.volta.congedi", resto);
    delete this.escono[kc];
    if (this.avvisiChiusa?.[kc]) { closeOverlay(this.avvisiChiusa[kc]); delete this.avvisiChiusa[kc]; }
    registra("congedo", { macchina: c.host, sid: c.id, esito: "annullato" });
    const s = trova(this.dati?.sessioni, c);
    if (s) this.premi(s, cx);
    cx.notify();
    return true;
  },

  // L'elenco del giro ⌘↓/⌘↑: come vis(), e in più fuori le sessioni che stanno uscendo (la dissolvenza
  // prima del congedo) e quelle con la scheda appena sparita (`forse` di guardaSchede), così un ⌘↓ subito
  // dopo ⌘W non riaggancia la sessione che si sta chiudendo.
  visGiro() {
    return senzaProve(visibili(this.dati, uscenti(this.congedi(), this.escono, this.forse), this.chiuse()), this.conScheda());
  },

  // Una scheda che agganciava una sessione e non c'è più, chiusa da chi usa la finestra (⌘W, la X,
  // un'uscita della shell): la sessione va in congedo. Il primo giro dopo l'apertura solo guarda.
  // Sicure contro un congedo per sbaglio: un core che non risponde (nessun terminale, anche per un
  // attimo durante un aggiornamento) non chiude niente; una scheda conta come chiusa solo se manca per
  // due giri di fila; più di SPARITE_MAX schede sparite insieme non sono il gesto di chiudere una
  // sessione: dopo tre giri le si lascia andare senza congedo, e lo si dice.
  guardaSchede(cx) {
    if (!this.dati || !terminals().length) return;
    const adesso = schedeAgganciate(this.dati.sessioni);
    // chi gira davvero nel terminale vince sull'aggancio con cui la scheda è nata (occupanti): una scheda
    // occupata da un'altra sessione non è chiusa, e quella di prima non va in congedo (#5630)
    const dentro = occupanti(this.dati.sessioni);
    // le macchine che non rispondono (#6246): il core toglie da solo le loro schede dopo DIMENTICA_MS
    const muti = mute(this.dati);
    // gli agganci aperti da Volta in cui Claude non è comparso (#6467): nessuno li ha chiusi
    // i terminali che ci sono ancora (#6904): una scheda aperta che schedeAgganciate scarta non è chiusa
    const presenti = new Set(terminals().map((t) => t.address));
    const ora = sparite(this.schede, adesso, shared("arturo.volta.tolti") ?? {}, Date.now(), dentro, muti, agganciFalliti(), presenti);
    if (ora.length > SPARITE_MAX) {
      this.troppe = (this.troppe ?? 0) + 1;
      if (this.troppe < 3) return;
      notify({ title: `${ora.length} schede chiuse insieme`, body: "Le sessioni sono ancora vive: per chiuderle usa Chiudi dal menu di ognuna.", level: "info" });
      ora.length = 0;
    }
    this.troppe = 0;
    const forse = this.forse ?? {};
    const via = ora.filter((c) => forse[chiave(c)]);
    this.forse = Object.fromEntries(ora.filter((c) => !forse[chiave(c)]).map((c) => [chiave(c), c]));
    // una scheda vista sparire una volta sola resta nel giro di prima: al prossimo, se manca ancora, chiude
    for (const [ind, s] of Object.entries(this.schede ?? {})) if (this.forse[chiave(s)] && !(ind in adesso)) adesso[ind] = s;
    // una scheda scartata per un giro resta seguita finché il terminale c'è (#6904): chiusa dopo, va in congedo
    const tenute = Object.fromEntries(Object.entries(this.schede ?? {}).filter(([ind]) => !(ind in adesso) && presenti.has(ind) && !dentro[ind]));
    this.schede = { ...tenute, ...adesso };
    // Per la testata: la macchina di ogni scheda di questa finestra che mostra una sessione, anche
    // un'interattiva partita nella shell di una scheda; le altre schede sono di questa macchina.
    const qui = macchinaQui(this.dati);
    const dove = Object.fromEntries(Object.entries(adesso).map(([a, s]) => [a, s.questa ? qui : s.macchina]));
    for (const [a, s] of Object.entries(dentro)) dove[a] = s.questa ? qui : s.macchina;
    const occupate = Object.fromEntries(Object.entries(dentro).map(([a, s]) => [a, chiave(s)]));
    const m = { qui, schede: dove, occupate };
    if (JSON.stringify(m) !== JSON.stringify(shared("arturo.volta.dove") ?? null)) { setShared("arturo.volta.dove", m); scordaFoto(); }
    for (const c of via) this.congeda(c, cx);
    if (Object.keys(this.congedi()).length) this.passiCongedo(cx);
  },

  // Mette una sessione in congedo: /fine, poi claude stop (decisione, 12/11/2026). Se lavora
  // aspetta che finisca il turno. Una sessione già chiusa non ha niente da salvare. `c.auto`: la chiusura
  // automatica (#5366); se /fine è già in fondo lo dice la riga (passoCongedo). `c` porta id e
  // macchina della sessione: dopo Sposta su il solo sessionId c'è anche sulla copia ferma (#5634).
  congeda(c, cx) {
    const s = trova(this.dati?.sessioni, c);
    if (!s || s.tipo !== "background" || chiusa(s) || this.congedi()[chiave(s)] || giaCongedata(s, this.congedi(), this.chiuse())) return;
    // un gesto della persona aspetta ANNULLA_MS prima di /fine (#5883): la riga resta, senza dissolvenza
    const annulla = !c.auto;
    if (!annulla && !c.uscita && this.esce(s, c, cx)) return;
    const ora = Date.now();
    setShared("arturo.volta.congedi", { ...this.congedi(), [chiave(s)]: { sessionId: s.sessionId, id: s.id, host: s.host, macchina: s.macchina,
      cartella: s.cartella ?? null, titolo: titolo(s), fase: "attende", da: ora, dal: ora,
      ...(c.auto ? { auto: true } : {}), ...(!conArturo(shared("arturo.capacita")) ? { senzaFine: true } : {}), ...(annulla ? { annulla: ora + ANNULLA_MS } : {}) } });
    if (this.menu === chiave(s)) this.menu = null;
    cx.notify();
    this.passiCongedo(cx);
  },

  // Le righe che entrano (#5410): un disegno a opacità 0, poi 1 con la transizione. `ids` in ordine: la
  // scala dei ritardi segue l'elenco. Le voci si tolgono a transizione finita, mai a metà (il ritardo fa
  // parte della transizione: toglierlo prima la farebbe saltare).
  entra(ids, cx) {
    if (!ids?.length || !cx || !movimento()) return;
    ids.forEach((k, i) => this.entrano.set(k, { fase: "prima", ritardo: ritardo(i) }));
    cx.timer.after(50, (cx) => {
      for (const k of ids) { const e = this.entrano.get(k); if (e) this.entrano.set(k, { ...e, fase: "via" }); }
      cx.notify();
    });
    cx.timer.after(50 + SCALA_MAX + ENTRA.duration + 60, (cx) => { for (const k of ids) this.entrano.delete(k); cx.notify(); });
  },

  // La riga di una sessione che va in congedo si dissolve prima di sparire: il congedo vero parte dopo
  // ESCE. true se la dissolvenza è partita (o è già in corso), e allora il congedo lo rilancia il timer.
  esce(s, c, cx) {
    if (!movimento()) return false;
    const k = chiave(s);
    if (this.escono[k]) return true;
    this.escono[k] = true;
    cx.notify();
    cx.timer.after(ESCE.duration + 20, (cx) => { delete this.escono[k]; this.congeda({ ...c, uscita: true }, cx); });
    return true;
  },

  // Un passo per ogni sessione in congedo, dallo stato dell'ultima lettura (passoCongedo di congedo-logica.js).
  passiCongedo(cx) {
    const tutti = this.congedi();
    // Da quanto dura un passo, senza i sonni del Mac (#6906): al risveglio un congedo ancora in corso sembrava appeso, e
    // ne partiva un secondo. Il battito serve qui, perché le schede si guardano prima del giro dell'elenco.
    this.battito();
    const dura = (k) => Date.now() - this.congedo[k] - dormitiDa(this.congedo[k], this.sonni);
    // il passo appeso di un congedo già uscito dal registro (12/12/2026): la sua voce restava in this.congedo
    // per sempre, e occupato.json non tornava mai libero
    for (const k of Object.keys(this.congedo)) if (!(k in tutti) && dura(k) >= 2 * tettoDi("congeda")) delete this.congedo[k];
    for (const [kc, c] of Object.entries(tutti)) {
      // un congedo che non torna (19/11/2026) si lascia andare dopo due tetti: prima la sessione restava
      // fuori dall'elenco e accesa sulla sua macchina, senza /fine, fino al ricarico del mod.
      // Lasciato andare, esce da this.congedo (12/12/2026): un passo dopo che finisce in "togli" non lo
      // riscriveva, e occupato.json restava occupato per sempre.
      if (this.congedo[kc] && dura(kc) < 2 * tettoDi("congeda")) continue;
      if (this.congedo[kc]) { registra("congedo appeso", { sid: c.id, ms: dura(kc) }); delete this.congedo[kc]; }
      // la riga della stessa macchina e dello stesso id: prima bastava il sessionId o l'id, e dopo Sposta su
      // il congedo prendeva la copia ferma (#5634)
      const s = trova(this.dati?.sessioni, c) ?? undefined;
      const p = passoCongedo(c, s, Date.now());
      if (p.avviso) notify({ title: `${c.titolo ?? "Sessione"}: chiusa`, body: p.avviso, level: "warning" });
      if (p.fai === "attendi") continue;
      const scrivi = (cambio) => {
        const ora = this.congedi();
        if (!ora[kc]) return;
        if (cambio === null) { const { [kc]: _, ...resto } = ora; setShared("arturo.volta.congedi", resto); }
        else setShared("arturo.volta.congedi", { ...ora, [kc]: { ...ora[kc], ...cambio } });
      };
      // il congedo finisce e la sessione resta in claude agents: fuori dall'elenco lo stesso (chiuse)
      if (p.fai === "togli" && p.riaperta) {
        // riaperta durante il congedo (#5633): resta aperta, niente stop, e torna nell'elenco
        scrivi(null);
        this.riapri(s);
        registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "riaperta" });
        notify({ title: `${c.titolo ?? "Sessione"}: resta aperta`, body: "L'hai riaperta durante la chiusura: non la fermo.", level: "info" });
        continue;
      }
      if (p.fai === "togli" && p.lasciata) {
        // la chiusura automatica col /fine caduto su un errore (#7506): niente stop, la sessione resta viva e visibile
        scrivi(null);
        this.autoSalta(kc, s);
        registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "lasciata aperta", errore: p.perche });
        notify({ title: `${c.titolo ?? "Sessione"}: resta aperta`, body: p.perche, level: "warning" });
        continue;
      }
      if (p.fai === "togli" && p.scaduto) {
        // la macchina tace da ore (#6246, B3): niente /fine, e la sessione torna nell'elenco quando risponde
        scrivi(null);
        registra("congedo", { macchina: c.host, sid: c.id, esito: "scaduto" });
        notify({ title: `${c.titolo ?? "Sessione"}: non chiusa`, body: `${c.macchina ?? "La sua macchina"} non risponde da ore: la sessione resta aperta là. Chiudila quando la macchina torna.`, level: "warning" });
        continue;
      }
      if (p.fai === "togli") { scrivi(null); this.ricorda(c); continue; }
      // la ripresa con /fine si segna prima di lanciarla (16/11/2026): una ricarica del mod durante la
      // ripresa perdeva this.congedo, e la copia nuova del mod trovava ancora "attende". Toglieva il congedo
      // della sessione ferma (la ripresa poi la riaccendeva fuori dal registro, visibile) o rifaceva /fine.
      if (p.fai === "fine") scrivi({ fase: "fine", dal: Date.now() });
      // un /fine rifatto dopo un'interruzione si segna (#7506), anche per la copia che nasce dalla ripresa
      if (p.rifatta) scrivi({ rifatta: true });
      // nessuno ha chiesto la chiusura automatica: se l'elenco dava la sessione ferma, la macchina lo conferma prima dello
      // stop. Dopo un /fine di prima lo stop partiva dalla lettura vecchia, sopra un turno appena cominciato (#7885).
      const seFerma = c.auto === true && p.fai === "stop" && s?.stato === "ferma";
      const mio = (this.congedo[kc] = Date.now());
      cx.spawn(async (cx) => {
        let r;
        try {
          r = p.fai === "fine" ? await congedaSessione({ ...c, id: s?.id ?? c.id }) : await azioneSessione({ ...s, ...c, id: s?.id ?? c.id }, p.fai === "rm" ? "rm" : "stop", { congedo: true, seFerma });
        } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 120) }; }
        if (this.congedo[kc] !== mio) return;  // lasciato andare per appeso: un altro passo l'ha già ripreso
        delete this.congedo[kc];
        // una cartella non fidata con la sessione viva (#7228, difetto 2): /fine va nella sessione com'è,
        // senza stop prima. La fase resta "fine": passoCongedo la ferma a turno finito, come dopo la ripresa.
        if (r?.rifiutata && r.fiducia && r.prompt && p.fai === "fine" && congedoDalVivo(s, !c.auto && !(r.sparita && dorme(s)))) {
          const v = await congedaDalVivo({ ...s, id: s.id }, r.prompt, { svuota: !c.auto }).catch((e) => ({ errore: String(e?.message ?? e).slice(0, 120) }));
          if (v?.ok) {
            registra("congedo", { macchina: s.host, sid: s.id, esito: "dal vivo" });
            scrivi({ fase: "fine", dal: Date.now() });
            this.aggiorna(cx);
            cx.notify();
            return;
          }
          registra("congedo", { macchina: s.host, sid: s.id, esito: "dal vivo fallito", errore: v?.errore });
        }
        // la persona ha chiesto di chiuderla, e /fine non entra da nessuna parte (cartella non fidata o sparita, un
        // dialogo aperto): si ferma lo stesso, con l'avviso "chiusa senza /fine". Fino al 29/12/2026 il rifiuto la
        // rimetteva nell'elenco a ogni chiusura (sette volte in un giorno). La chiusura automatica la lascia aperta.
        if (r?.rifiutata && r.fiducia && !c.auto && p.fai === "fine") r = { errore: "Non sono riuscito a salvarla con /fine. La conversazione resta su disco.", fermata: false };
        // /fine lavora adesso (#7492): l'attesa non consuma i tentativi, se no al quarto giro lo stop lo tagliava a
        // metà. Vale fino a CONGEDO_MAX_MS dalla chiusura, lo stesso tetto di un /fine che non finisce.
        const lavora = r?.inCorso === true && Date.now() - (Number(c.da) || 0) < CONGEDO_MAX_MS;
        // gli stop falliti di fila; una macchina che non risponde ha già la sua scadenza (CONGEDO_VECCHIO_MS)
        const stopNo = p.fai === "stop" && r?.errore && !r.irraggiungibile ? (Number(c.stopNo) || 0) + 1 : 0;
        if (r?.gia && p.fai === "fine") {
          // un'altra finestra l'ha già congedata, e /fine l'ha fatto la copia (#7536): niente secondo /fine
          registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "già fatto" });
          scrivi(null);
          this.ricorda(c);
        } else if (r?.rifiutata && p.fai !== "rm") {
          // il controllo fresco sulla macchina (#5636): un'altra scheda la aggancia ancora, o l'hai riaperta
          // tu. La sessione resta aperta e il congedo finisce qui: niente stop dopo il rifiuto.
          // una cartella non fidata (#7076): la chiusura automatica riprova, l'avviso parte una volta. Dal
          // 12/12/2026 riprova dopo AUTO_PAUSA_MS (autoSalta), non a ogni giro.
          const sid = s?.id ?? c.id;
          this.fiduciaDetta ??= new Set();
          if (!(r.fiducia && c.auto && this.fiduciaDetta.has(sid)))
            notify({ title: `${c.titolo ?? "Sessione"}: resta aperta`, body: r.errore, level: r.fiducia ? "warning" : "info" });
          if (r.fiducia) this.fiduciaDetta.add(sid);
          registra("congedo", { macchina: s?.host, sid, esito: "rifiutato", errore: r.errore });
          if (c.auto) this.autoSalta(kc, s);
          scrivi(null);
        } else if (p.fai === "rm") {
          // /fine ha salvato e la sessione è ferma: claude rm la toglie anche da claude agents (#5401).
          // Se rm non va, la sessione resta lì, già fuori dall'elenco di Volta, e lo si dice.
          if (r?.errore) notify({ title: `${c.titolo ?? "Sessione"}: chiusa`, body: `Salvata con /fine, ma non riesco a eliminarla: ${r.errore}`, level: "warning" });
          scrivi(null);
          this.ricorda(c);
        } else if (r?.irraggiungibile && p.fai === "fine" && (lavora || (Number(c.tentativi) || 0) < CONGEDO_TENTATIVI)) {
          // la macchina non risponde (#6904): /fine non è partito. Il congedo torna ad attendere e riprova dopo
          // CONGEDO_RIPROVA_MS; prima partiva subito lo stop, e la sessione si fermava senza salvataggio.
          registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "riprova", errore: r.errore });
          scrivi({ fase: "attende", dal: Date.now(), tentativi: (Number(c.tentativi) || 0) + (lavora ? 0 : 1), riprova: Date.now() + CONGEDO_RIPROVA_MS, rifatta: c.rifatta === true });
        } else if (r?.errore && p.fai === "fine" && c.auto && !r.fermata) {
          // la chiusura automatica non ferma mai una sessione senza /fine (1/12/2026: "l'importante
          // è non perdere gli avanzamenti"): il congedo finisce qui, la sessione resta aperta e il giro dopo
          // la riprova da capo. Con r.fermata lo stop è già passato (#7076): la sessione è ferma, e il ramo
          // sotto lo dice con l'avviso "chiusa senza /fine" invece di registrare "lasciata aperta".
          registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "lasciata aperta", errore: r.errore });
          this.autoSalta(kc, s);
          scrivi(null);
        } else if (r?.errore && p.fai === "fine") {
          // la ripresa con /fine non parte: la sessione si ferma comunque, e lo si dice. Anche questo stop guarda gli
          // agganci: mentre la macchina non rispondeva qualcuno può averla riaperta da un altro computer (#7885)
          const via = (x) => azioneSessione(x, "stop", { congedo: true }).catch((e) => ({ errore: String(e?.message ?? e) }));
          const ferma = await via({ ...s, ...c, id: s?.id ?? c.id });
          // una copia nata dalla ripresa e rimasta senza processo si ferma anche lei
          if (congedoSullaCopia(c, r?.copia)) await via({ ...c, id: r.copia.id, sessionId: r.copia.sessionId });
          if (ferma?.rifiutata) {
            registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "rifiutato", errore: ferma.errore });
            notify({ title: `${c.titolo ?? "Sessione"}: resta aperta`, body: ferma.errore, level: "info" });
            if (c.auto) this.autoSalta(kc, s);
            scrivi(null);
          } else {
            notify({ title: `${c.titolo ?? "Sessione"}: chiusa senza /fine`, body: r.errore, level: "warning" });
            registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "senza fine", errore: r.errore });
            if (ferma?.errore) registra("congedo stop", { macchina: s?.host, sid: s?.id ?? c.id, esito: "errore", errore: ferma.errore });
            scrivi({ fase: "ferma", dal: Date.now() });
          }
        } else if (p.fai === "fine" && congedoSullaCopia(c, r?.copia)) {
          // la ripresa è nata come copia con un id nuovo: il congedo segue lei, che fa /fine e poi si ferma
          const nuovo = congedoSullaCopia(p.rifatta ? { ...c, rifatta: true } : c, r.copia, Date.now());
          const { [kc]: _, ...resto } = this.congedi();
          setShared("arturo.volta.congedi", { ...resto, [nuovo.chiave]: nuovo.voce });
          registra("congedo copia", { macchina: c.host, sid: c.id, copia: nuovo.voce.id, esito: "ok" });
        } else if (stopNo >= CONGEDO_TENTATIVI) {
          // la macchina risponde e la sessione non si ferma (#7885): lo stop si riprovava ogni due minuti senza dirlo, con la
          // sessione viva fuori dall'elenco. Al terzo errore di fila il congedo finisce, e la sessione torna
          registra("congedo", { macchina: s?.host, sid: s?.id ?? c.id, esito: "non si ferma", errore: r.errore });
          notify({ title: `${c.titolo ?? "Sessione"}: resta aperta`, body: `Ho provato ${stopNo} volte a fermarla, e non si ferma: ${r.errore}`, level: "warning" });
          if (c.auto) this.autoSalta(kc, s);
          scrivi(null);
        } else scrivi({ fase: p.fase ?? c.fase, dal: Date.now(), stopNo, ...(p.salvata ? { salvata: true } : {}) });
        this.aggiorna(cx);
        cx.notify();
      });
    }
  },

  // La ripresa da sola (#5882, 17/11/2026): dopo ogni giro, una sessione col turno chiuso dal limite
  // d'uso o dalla connessione persa riparte quando è ora (daRiprendere di sessioni.js). Una alla volta; la
  // stessa sessione non si riprova per RIPROVA_MS (la rete ancora giù, un'altra finestra), e il conto dei
  // tentativi lo tiene la macchina della sessione. Ogni esito va nel registro, la ripresa riuscita anche
  // in un avviso.
  riprendiFerme(cx) {
    if (this.riprendoDaSola || !this.dati) return;
    const adesso = Date.now();
    this.provate = Object.fromEntries(Object.entries(this.provate ?? {}).filter(([, t]) => adesso - t < RIPROVA_MS));
    const s = daRiprendere(this.dati, adesso, { congedi: this.congedi(), chiuse: this.chiuse() }).find((x) => !(chiave(x) in this.provate));
    if (!s) return;
    const mio = (this.riprendoDaSola = adesso);
    this.provate[chiave(s)] = adesso;
    cx.spawn(async (cx) => {
      try {
        const { ripresa } = await config();
        impostaRipresa(ripresa);
        if (ripresa === "spenta") return;
        let r;
        try { r = await riprendiDaSola(s, testoRipresa(s)); } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 160) }; }
        if (r.salta) return;
        registra("ripresa", { macchina: s.host ?? "qui", sid: s.id, tipo: s.errore?.tipo, tentativo: r.tentativo, canale: r.canale,
          esito: r.ok ? "ok" : r.rete === false ? "rete" : r.mancata ? "mancata" : r.rifiutata ? "rifiutata" : "errore", errore: r.errore });
        if (!r.ok) return;
        notify({ title: `${titolo(s)} è ripartita da sola`, body: s.errore?.tipo === "limite" ? "Il limite d'uso si è sbloccato." : s.errore?.tipo === "interrotta" ? "Il processo si era chiuso a metà del lavoro." : "La connessione è tornata.", level: "info", timeout: 6000 });
        this.aggiorna(cx);
      } finally { lascia(this, "riprendoDaSola", mio); }
    });
  },

  // Una chiusura automatica rifiutata o lasciata aperta (12/12/2026): la sessione tornava prima in fila a
  // ogni giro, rifaceva l'avviso "la chiudo" e consumava il tetto orario, e le altre ferme non si chiudevano
  // mai. Resta fuori dalla fila per AUTO_PAUSA_MS, o finché la sua interazione non cambia.
  autoSalta(kc, s) {
    (this.autoNo ??= {})[kc] = { interazione: s?.interazione || s?.ultimo || "", fino: Date.now() + AUTO_PAUSA_MS };
  },

  // La chiusura automatica (#5366, nota dell'11/11): una sessione di questa macchina che
  // aspetta un comando da più di un'ora va in congedo da sola, una alla volta, al più 3 all'ora e 12 al
  // giorno (arturo.json: congedo, congedo_dopo_min, congedo_ora, congedo_giorno). In modo "prova" scrive
  // soltanto chi chiuderebbe. Il registro sta in congedo-auto.json di cacheVolta(): lo scrive solo chi lo
  // ha letto per ultimo (writeTextFile con il testo di prima), così due finestre aperte sulla stessa
  // macchina non chiudono la stessa sessione e non sforano i tetti.
  // Senza schede lette (this.schede null: core muto dall'apertura, guardaSchede non ha mai finito un giro)
  // non si sa quali sessioni hanno una scheda aperta, e il congedo potrebbe chiuderne una (#7021).
  async congedaFerme(cx) {
    if (this.autoLavora || !this.dati || !this.schede) return;
    if (Date.now() - this.lettaDa > DATI_VECCHI_MS) return;
    const mio = (this.autoLavora = Date.now());
    try {
      const cfg = (await config()).congedo;
      if (cfg.modo === "spento") return;
      const file = `${this.cartella}/congedo-auto.json`;
      const testo = await readTextFile(file).catch(() => null);
      let reg = {};
      try { reg = JSON.parse(testo ?? "{}") ?? {}; } catch { reg = {}; }
      const adesso = Date.now();
      const conScheda = new Set(Object.values(this.schede ?? {}).filter((x) => x?.id).map(chiave));
      // le schede aperte qui da un altro Mac (#7506): staccate dopo 45 minuti non hanno più claude attach, e la
      // chiusura automatica fermava una sessione con la scheda aperta di là. Una macchina muta protegge per
      // DIMENTICA_MS, come in PRIMA: il 15/12/2026 una lettura a vuoto del portatile bastava a chiuderne una (#7417).
      const macchine = this.dati.macchine ?? [];
      const giu = new Set(macchine.filter((m) => dimenticata(this.dati.giuDa, m.host, adesso)).map((m) => String(m.macchina).toLowerCase()));
      for (const t of terminals()) {
        const da = segnoCanonico(daDi(t.argv), macchine), k = da && !giu.has(String(da).toLowerCase()) ? etichettaVista(t) : null;
        if (k) conScheda.add(k);
      }
      // una scheda appena chiusa (#7417): dall'altro Mac il suo congedo sta partendo, e chiuderla anche da qui
      // faceva due /fine nello stesso secondo. Dopo SCHEDA_CHIUSA_MS, se nessuno l'ha chiusa, tocca a questa.
      const viste = Object.fromEntries(Object.entries(this.conSchede ?? {}).filter(([, t]) => adesso - t < SCHEDA_CHIUSA_MS));
      for (const k of conScheda) viste[k] = adesso;
      this.conSchede = viste;
      for (const k of Object.keys(viste)) conScheda.add(k);
      const scelte = daCongedare(this.dati, adesso, { dopoMin: cfg.dopoMin, congedi: this.congedi(), chiuse: this.chiuse(), conScheda });
      const fatti = (reg.fatti ?? []).filter((x) => adesso - Number(x) < 86400000);
      if (cfg.modo === "prova") {
        // si scrive solo quando entra una sessione nuova: ogni scrittura fa rileggere la cartella
        const viste = new Set((reg.prova ?? []).map((v) => v.sessionId));
        if (!scelte.some((s) => !viste.has(s.sessionId))) return;
        const prova = registroProva(reg.prova, scelte, adesso);
        await writeTextFile(file, JSON.stringify({ ...reg, modo: "prova", prova }, null, 1), testo);
        return;
      }
      // fuori dalla fila chi ha appena rifiutato la chiusura automatica, con la stessa interazione (autoSalta)
      const libere = scelte.filter((x) => { const n = this.autoNo?.[chiave(x)]; return !n || n.fino <= adesso || n.interazione !== (x.interazione || x.ultimo || ""); });
      if (!libere.length || restanti(fatti, adesso, cfg) < 1) return;
      const s = libere[0];
      await writeTextFile(file, JSON.stringify({ ...reg, modo: "acceso", fatti: [...fatti, adesso],
        chiuse: [...(reg.chiuse ?? []).slice(-39), { sessionId: s.sessionId, titolo: titolo(s), quando: adesso, interazione: s.interazione || s.ultimo || "" }] }, null, 1), testo);
      notify({ title: `${titolo(s)}: la chiudo`, body: `Aspettava un comando ${daQuanto(s.interazione || s.ultimo, adesso)}: ${diProva(s) ? "è una prova, la elimino." : "faccio /fine e la fermo."}`, level: "info" });
      this.congeda({ sessionId: s.sessionId, id: s.id, host: s.host ?? "qui", auto: true }, cx);
      this.autoErrore = null;
    } catch (e) {
      // Un registro scritto da un'altra finestra nel frattempo: si riprova al giro dopo. Un disco pieno o un permesso negato
      // tornano a ogni giro e la chiusura automatica resta ferma: il registro lo dice, una riga per errore nuovo (#6906).
      const errore = String(e?.message ?? e).slice(0, 160);
      if (errore !== this.autoErrore) registra("congedo", { esito: "automatico saltato", errore, livello: "avviso" });
      this.autoErrore = errore;
    } finally { lascia(this, "autoLavora", mio); }
  },

  // Lo stacco delle schede ferme (F3.2 di #5587, daStaccare di aggancio.js): ogni minuto, le schede che
  // agganciano una sessione ferma da 45 minuti lasciano andare claude attach, così il servizio di Claude
  // la ritira dopo un'ora. La scheda resta con la shell. Le schede staccate da Volta stanno in shared
  // arturo.volta.staccate ({ indirizzo: { id, host, da } }, così restano anche se il mod si ricarica):
  // quando una torna in primo piano, riaggancia() rilancia l'aggancio. Una scheda che non si stacca non
  // si riprova finché il mod non si ricarica, e lo dice il registro.
  async staccaFerme(cx) {
    if (this.staccoLavora || !this.dati || !this.schede) return;
    const mio = (this.staccoLavora = Date.now());
    try {
      const prima = shared("arturo.volta.staccate") ?? {};
      // via le schede chiuse e quelle riagganciate da un'altra strada (il clic sulla riga)
      const tieni = {};
      for (const [a, v] of Object.entries(prima)) if (a in this.schede && (await nuda(a))) tieni[a] = v;
      const visti = new Set(panes().map((p) => p.terminal));
      const no = new Set([...this.noStacco, ...Object.keys(tieni)]);
      for (const a of Object.keys(this.guardate)) if (!(a in this.schede)) delete this.guardate[a];
      const l = daStaccare(this.schede, this.dati.sessioni, Date.now(), { davanti: focused()?.terminal ?? null, visti, no, guardate: guardateDaTutti(this.guardate, terminals(), Date.now()) });
      for (const { indirizzo, s } of l) {
        const r = await staccaAggancio(indirizzo, s).catch((e) => ({ errore: String(e?.message ?? e).slice(0, 120) }));
        // una scheda che ha già la shell (aggancio caduto da solo) non si segna: il clic sulla riga la riapre
        if (r.gia) continue;
        registra("stacco", { macchina: s.host, sid: s.id, terminale: indirizzo, esito: r.errore ? "errore" : "ok", errore: r.errore });
        if (r.errore) this.noStacco.add(indirizzo);
        else if (r.ok) tieni[indirizzo] = { id: s.id, host: s.host, da: Date.now() };
      }
      // solo le differenze di questo giro, sopra l'elenco di adesso: durante gli await riaggancia() può aver
      // tolto una scheda, e scrivere `tieni` intero la rimetteva (revisione, 9/12/2026)
      const ora = unisciStaccate(prima, tieni, shared("arturo.volta.staccate") ?? {});
      if (ora) setShared("arturo.volta.staccate", ora);
    } finally { lascia(this, "staccoLavora", mio); }
  },
};
