// La vista della colonna di Volta (#5585, ottavo pezzo): i gesti per id che arrivano da herdr-app do (Altro,
// menu, gesto, cambio di nome o progetto), la chiusura delle schede, il riquadro dei gesti di "Altro", le righe
// delle sessioni col trascinamento, l'interruttore dei modi, i gruppi e render. Metodi di Volta: volta.js li
// mette sulla classe.

import { chiudiCon, conArturo, CAMBIA, GESTI_MAX, SOLO_MENU, anteprima, arrivoTrascino, azioni, chiave, chiusa, dettaglio, gruppi, inAttesa, leggiCambio, menu, mosso, mostrate, motoRiga, nomeProgetto, progettiNoti, progettoApribile, progettoDi, sbirciabile, titolo, xRiga } from "./sessioni.js";
import { ANNULLA_MS, inAnnullo } from "./congedo-logica.js";
import { RICLIC_MS } from "./coda-logica.js";
import { corrente, mia, sessioneDavanti, sessioneDi } from "./aggancio.js";
import { ICONA, capsula, colore, gesto, motoDi, movimento, pericolo, segno, tasti } from "./comuni.js";
import { ICONA_MISURA, MARGINE, RAGGIO, SPAZIO, TESTO } from "./misure.js";
import { apriSposta, perSposta } from "./sposta.js";
import { apriCambio } from "./cambio.js";
import { apriContesto } from "./contestoui.js";
import { apriMenuProgetto, apriMenuSessione } from "./menusessione.js";
import { apriTutte, copiaSessione, spostaScheda } from "./aperture.js";
import { azioneSessione, cambiaSessione, nomeMacchina, nomiProgetti, slug } from "./dati.js";
import { chiudiAltrui, chiudiOrfana, chiudiSchede, ioQui, rinominaSchede, schedeDi } from "./terminali.js";
import { div, svg } from "gpui-kit";
import { focused, layout, notify, panes, run, setShared, settings, shared, spaces, terminals, theme } from "herdr";
import { h_flex, v_flex } from "gpui-base";
import { rigaMicrofono } from "./microfono.js";
import { contaUso } from "./uso.js";
import { RIENTRO, usoReparti } from "./repartiui.js";
import { scopriScheda, terminale } from "./casa.js";
import { CASA, CODA, STACK, nodoLayout } from "./tessere.js";

export const FATTO = { stop: "Fermata: un clic la riapre.", respawn: "Riavviata.", rm: "Eliminata.",
  chiudi: "Chiusa: Arturo salva con /fine, poi si ferma.", duplica: "La sessione nuova è nella sua scheda.",
  fork: "Copiata: la copia è nella sua scheda." };

// La frase della riga mentre un gesto del menu lavora, e quella che resta qualche secondo a gesto fatto.
// Il progetto di una sessione lo scrive Arturo: senza, Sposta in un progetto e il trascinamento lo dicono così.
export const SPOSTA_SENZA_ARTURO = "Spostare una sessione in un progetto chiede Arturo: senza, le sessioni restano in Senza progetto.";

// Un gesto durante la riapertura del giro (allineaSpazi): prima si perdeva in silenzio (#7506).
export const RIAPRO = "La sua scheda si sta riaprendo nel progetto giusto: riprova fra poco.";

export const LAVORO = { chiudi: "La chiudo…", duplica: "Apro la sessione nuova…", fork: "Copio la conversazione…", nome: "Cambio il nome…", progetto: "Cambio il progetto…" };

// Il font del terminale come lo dicono le impostazioni (font del layout), per lo schermo di claude logs
// nel riquadro dei gesti: prima era scritto qui fisso (fase 4, #5371).
export const fontTerminale = () => {
  try { const f = settings()?.font_family; return typeof f === "string" && f ? f : "Atkinson Hyperlegible Mono"; } catch { return "Atkinson Hyperlegible Mono"; }
};

// I metodi di Volta (volta.js) staccati qui; volta.js li mette sulla classe con Object.assign.
export const vista = {
  // "arturo.volta-altro-<chiave>" e "arturo.volta-gesto-<verbo>-<chiave>": il clic su "Altro" e su un suo
  // bottone, da herdr-app do. Herdr non ha clic simulati: le prove dei gesti passano da qui (#5203).
  altroId(id, cx) {
    const s = this.trovaId(id);
    if (!s) return;
    if (!azioni(s).length) return notify({ title: "Questa sessione non ha altri comandi", body: "Gira in un Terminale fuori da Volta: da qui si apre e basta.", level: "warning" });
    this.menu = this.menu === chiave(s) ? null : chiave(s);
    this.scopri(s);
    cx.notify();
  },

  // Una sessione di una macchina giù sta nel gruppo piegato: il comando che ne apre i gesti apre anche il
  // suo gruppo. Le altre sono sempre a vista (#6817).
  scopri(s) {
    const g = gruppi(this.vis(), this.modo()).find((x) => x.sessioni.some((y) => chiave(y) === chiave(s)));
    if (g?.raccolta) this.aperti[g.chiave] = true;
  },

  // "arturo.volta-menu-<id>": il menu del tasto destro, da herdr-app do (si apre al puntatore).
  menuId(id) {
    const s = this.trovaId(id);
    if (s && !apriMenuSessione(s)) notify({ title: "Niente menu su questa sessione", body: "La sua macchina non risponde.", level: "warning" });
  },

  // Un gesto per nome: dal menu del tasto destro (che è un'altra copia del mod) e da herdr-app do.
  gestoId(verbo, id, cx) {
    const s = this.trovaId(id);
    if (!s) return;
    const voci = menu(s).concat(azioni(s).filter((x) => x.verbo === "stop"));
    const a = voci.find((x) => x.verbo === verbo);
    if (!a) return notify({ title: "Questo comando qui non c'è", body: voci.length ? `Su questa sessione: ${voci.map((x) => x.testo).join(", ")}.` : "Questa sessione si apre e basta.", level: "warning" });
    if (verbo in CAMBIA) return this.chiedi(s, CAMBIA[verbo]);
    // Sposta su… del menu: il popup delle macchine (sposta.js), per la copia che l'elenco mostra.
    if (verbo === "sposta") return apriSposta(perSposta(s));
    if (verbo === "riprendi") return apriSposta(perSposta(s), "riprendi");
    if (SOLO_MENU.has(verbo)) return this.fare(s, a, cx);
    this.menu = chiave(s);
    this.scopri(s);
    this.fare(s, a, cx);
  },

  // Rinomina e Cambia progetto: il dialogo di cambio.js, coi progetti fra cui scegliere (quelli
  // dell'elenco e le cartelle della base). Il dialogo risponde col comando "arturo.volta-cambia-…".
  chiedi(s, cosa) {
    if (s.vecchia) return notify({ title: "Non la posso cambiare adesso", body: `${s.macchina} non risponde.`, level: "warning" });
    if (cosa !== "progetto") return apriCambio(s, cosa, []);
    nomiProgetti().catch(() => []).then((l) => apriCambio(s, cosa, progettiNoti(this.dati, l)));
  },

  // "arturo.volta-cambia-<nome|progetto>-<esadecimale>-<id>": il cambio deciso nel dialogo, o da herdr-app do.
  cambiaComando(c, cx) {
    const d = leggiCambio(c);
    if (!d) return notify({ title: "Cambio non valido", body: "Serve un nome, oppure un progetto con lettere, numeri e trattini.", level: "warning" });
    const s = this.trovaId(d.id);
    if (s) this.cambia(s, d.cosa, d.valore, cx);
  },

  // Scrive il nome o il progetto nuovo sulla macchina della sessione, poi lo porta dove si vede: il
  // nome sulla scheda e in Claude Code (subito se è ferma, altrimenti alla prima lettura in cui lo è),
  // il progetto spostando la scheda nel suo spazio. L'elenco si rilegge subito.
  cambia(s, cosa, valore, cx) {
    const k = chiave(s);
    if (this.faccio[k] === "allinea") return this.avvisa(s, RIAPRO, cx);
    if (this.faccio[k]) return;
    if (s.vecchia) return this.avvisa(s, `${s.macchina} non risponde: riprova quando torna.`, cx);
    // il progetto di una sessione lo scrive il modulo di Arturo (volta_sonda.py, scheda_file): senza Arturo
    // il gesto non può riuscire, anche dal trascinamento (F8 lotto 7)
    if (cosa === "progetto" && !conArturo(shared("arturo.capacita"))) return this.avvisa(s, SPOSTA_SENZA_ARTURO, cx);
    this.faccio[k] = cosa;
    cx.notify();
    cx.spawn(async (cx) => {
      let r, dopo = {};
      try {
        r = await cambiaSessione(s, cosa, valore);
        if (r.ok && cosa === "nome" && valore) rinominaSchede(s, valore);
        if (r.ok && cosa === "progetto" && String(s.progetto ?? "") !== valore) dopo = await spostaScheda(s, valore);
        // la ripresa da /inizio la fa questa finestra, alla prima lettura in cui la sessione è ferma (#5465)
        if (r.ok && cosa === "progetto" && r.iniziato === false) this.spostate[k] = valore;
      } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 120) }; }
      delete this.faccio[k];
      if (r.errore) this.avvisa(s, `Non riesco: ${r.errore}`, cx);
      else {
        const inizio = cosa === "progetto" && r.iniziato === false ? ` Riparte da /inizio ${valore} appena è ferma.` : "";
        const frase = cosa === "nome" ? (valore ? `Ora si chiama "${valore}".` : "Nome tolto: torna il titolo automatico.")
          : (dopo.errore ? `Ora è in ${nomeProgetto(valore)}, ma la scheda non si riapre: ${dopo.errore}`
          : dopo.resta ? `Ora è in ${nomeProgetto(valore)}. La sua scheda resta dov'è: chiuderla fermerebbe la sessione.`
          : `Ora è in ${nomeProgetto(valore)}.`) + inizio;
        this.avvisa(s, frase, cx);
        this.aggiorna(cx);
      }
      cx.notify();
    });
  },

  // ⌘W (Ctrl+W su Windows): il comando "arturo.volta-chiudi" (12/11/2026: "quella sessione va
  // in chiusura e non deve più apparirmi nelle freccette e nell'elenco"). Se la scheda davanti aggancia
  // una sessione in background non chiusa, anche di una macchina che non risponde, è Chiudi del menu: via
  // la scheda, congedo, fuori da elenco e giro subito. Una scheda senza sessione (una shell,
  // un'interattiva) si chiude come il ⌘W di Herdr.
  // `scheda`: la X di una scheda nella fila delle schede (testata.js); senza, la scheda in primo piano.
  // Con le tessere o il Direttore davanti ⌘W torna alla scheda e si ferma: la sessione nascosta dietro restava
  // la scheda attiva, e si chiudeva senza vederla (#7506).
  chiudiDavanti(cx, scheda = null) {
    if (!scheda && [CASA, CODA].includes(nodoLayout(layout(), STACK)?.active)) return terminale();
    const f = focused();
    const tab = scheda ?? f?.tab ?? null;
    const indirizzo = scheda ? panes().find((p) => p.tab === scheda)?.terminal : f?.terminal;
    const t = indirizzo ? terminals().find((x) => x.address === indirizzo) ?? null : null;
    const s = t ? sessioneDi(t, this.dati?.sessioni ?? []) : null;
    // anche la sessione di una macchina che non risponde: il congedo aspetta che torni (passoCongedo, fino a
    // CONGEDO_VECCHIO_MS). Prima ⌘W chiudeva solo la scheda, e la sessione restava accesa su quella macchina
    // e tornava nell'elenco (14/11/2026: "con CMD + W non chiude davvero alcune schede").
    // Una scheda aperta dalla finestra di un'altra macchina (#5802) si chiude soltanto: il congedo lo fa la
    // finestra che l'ha aperta, quando la vede sparire. Due congedi della stessa sessione farebbero due /fine.
    if (s && s.tipo === "background" && !chiusa(s) && mia(t, ioQui(), shared("arturo.volta.macchine"))) return this.fare(s, { verbo: "chiudi", testo: "Chiudi" }, cx);
    // la scheda di un'altra finestra che nessuno guarda (#7302): la chiude questa, e il congedo è suo
    if (s && s.tipo === "background" && !chiusa(s) && chiudiOrfana(t)) return this.fare(s, { verbo: "chiudi", testo: "Chiudi" }, cx);
    // confirmed (#7302): sull'ultima scheda di uno spazio Herdr chiedeva "Close space?". ⌘W chiude e basta,
    // come sulle altre schede: lo spazio rimasto vuoto se ne va con lei.
    run("tab.close", tab ? { id: tab, confirmed: true } : { confirmed: true });
  },

  // Chiudi del menu: via la scheda, poi il congedo (/fine e claude stop), come ⌘W sulla scheda.
  // Con la scheda aperta dalla finestra di un'altra macchina (#5811) chiude anche quella, e il congedo lo fa
  // l'altra finestra quando la vede sparire (chiudiAltrui di terminali.js): qui niente congedo, o sarebbero due /fine.
  async chiudi(s, cx) {
    if (chiudiAltrui(s)) {
      chiudiSchede(s);
      return { ok: true };
    }
    chiudiSchede(s);
    this.congeda(s, cx);
    return { ok: true };
  },

  // Un gesto di "Altro" o del menu: l'anteprima resta sotto la riga, gli altri rileggono l'elenco.
  // Elimina chiede prima la conferma, con un secondo clic sullo stesso bottone.
  fare(s, a, cx) {
    const k = chiave(s);
    if (this.faccio[k] === "allinea") return this.avvisa(s, RIAPRO, cx);
    if (this.faccio[k]) return;
    if (a.verbo === "apri") return this.premi(s, cx);
    if (a.verbo === "contesto") return apriContesto(s.progetto);
    if (a.conferma && this.chiedo[k] !== a.verbo) { this.chiedo[k] = a.verbo; return cx.notify(); }
    delete this.chiedo[k];
    if (a.verbo === "logs" && this.anteprime[k]) { delete this.anteprime[k]; return cx.notify(); }
    // Con una scheda viva l'Anteprima è la vista dal vivo di Herdr, sopra la scheda (#5587 F3.3c).
    const vivo = a.verbo === "logs" ? sbirciabile(schedeDi(s)) : null;
    if (vivo) return run("terminal.peek", { terminal: vivo });
    // L'anteprima viene dalla riga già letta (#5240): niente comando, e segue le letture dopo.
    if (a.verbo === "logs" && anteprima(s)) { this.anteprime[k] = true; return cx.notify(); }
    this.faccio[k] = a.verbo;
    cx.notify();
    cx.spawn(async (cx) => {
      let r;
      try {
        r = a.verbo === "chiudi" ? await this.chiudi(s, cx)
          : a.verbo === "duplica" || a.verbo === "fork" ? await copiaSessione(s, a.verbo)
          : await azioneSessione(s, a.verbo);
      } catch (e) { r = { errore: String(e?.message ?? e).slice(0, 120) }; }
      delete this.faccio[k];
      // Nuova richiesta qui e Copia la conversazione dicono sempre com'è andata anche fuori dalla riga: la copia nasce in un'altra
      // scheda, e un errore sulla sola riga passava inosservato (12/11/2026).
      if (a.verbo === "duplica" || a.verbo === "fork") notify(r.errore
        ? { title: a.verbo === "fork" ? "La conversazione non si è copiata" : "La sessione nuova non è partita", body: r.errore, level: "warning" }
        : { title: FATTO[a.verbo], body: titolo(s), level: "info", timeout: 4000 });
      if (r.errore) this.avvisa(s, `Non riesco: ${r.errore}`, cx);
      else if (a.verbo === "logs") this.anteprime[k] = r.righe?.length ? r.righe : ["(niente da mostrare)"];
      else {
        // la riga di una sessione chiusa dice già "Si chiude fra N s · Annulla" (#5883): niente avviso sotto
        if (a.verbo !== "chiudi") this.avvisa(s, FATTO[a.verbo], cx);
        // l'esito va in un avviso, col modo di annullare finché l'attesa dura
        // senza Arturo anche la macchina giù non promette /fine, come chiudiCon (12/12/2026)
        const giu = `Chiusa: ${s.macchina ?? "la sua macchina"} non risponde`;
        // l'id dell'avviso: annulla() lo toglie, o direbbe "Chiusa" di una sessione riaperta (#7822)
        if (a.verbo === "chiudi") (this.avvisiChiusa ??= {})[k] = notify({ title: titolo(s), level: "info", timeout: 5000,
          body: (s.vecchia ? (conArturo(shared("arturo.capacita")) ? `${giu}, Arturo salva con /fine e si ferma quando torna.` : `${giu}, la sessione si ferma quando torna e la conversazione resta.`)
            : chiudiCon(FATTO.chiudi, shared("arturo.capacita")))
            + (inAnnullo(this.congedi()[chiave(s)]) ? ` Fra ${Math.round(ANNULLA_MS / 1000)} s: per annullare clicca la riga o premi ${tasti().annulla}.` : "") });
        if (a.verbo === "rm") this.menu = null;
        this.aggiorna(cx);
      }
      cx.notify();
    });
  },

  gesti(t, s, az) {
    const k = chiave(s);
    const bottone = (a) => {
      const testo = this.faccio[k] === a.verbo ? "…" : this.chiedo[k] === a.verbo ? a.conferma
        : a.verbo === "logs" && this.anteprime[k] ? "Chiudi l'anteprima" : a.testo;
      return div().id(`vg-${s.host}-${s.id}-${a.verbo}`).px(SPAZIO.m).py(SPAZIO.s).rounded(RAGGIO.controllo).cursor_pointer()
        .text_size(TESTO.etichetta).border_1().border_color(this.chiedo[k] === a.verbo ? pericolo(t) : t.border)
        .text_color(this.chiedo[k] === a.verbo ? pericolo(t) : t.muted)
        .hover((st) => st.bg(t.selected))
        .on_click((_e, cx) => this.fare(s, a, cx))
        .child(testo);
    };
    // Risposta e azione vanno a capo; lo schermo di claude logs (senza trascrizione) resta a righe fisse.
    const vista = this.anteprime[k];
    const blocchi = vista === true ? anteprima(s) : vista ? [{ schermo: true, righe: vista }] : null;
    const rigo = (b, r, id) => b.schermo
      ? div().id(id).truncate().font_family(fontTerminale()).text_size(TESTO.nota).text_color(t.muted).child(r || " ")
      : div().id(id).whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(r);
    return v_flex().gap(SPAZIO.s + 2)
      .child(h_flex().gap(SPAZIO.s + 2).flex_wrap().children(az.map(bottone)))
      .when(Boolean(blocchi), (el) => el.child(v_flex().p(SPAZIO.m).gap(SPAZIO.m).rounded(RAGGIO.controllo).bg(t.hover).overflow_hidden()
        .children(blocchi.map((b, i) => v_flex().gap(SPAZIO.xs)
          .when(Boolean(b.etichetta), (e) => e.child(div().text_size(TESTO.nota).text_color(t.dim).child(b.etichetta)))
          .children(b.righe.map((r, j) => rigo(b, r, `vl-${s.id}-${i}-${j}`)))))));
  },

  // I gesti di "Altro" stanno sotto l'elenco, fuori dalla parte che scorre (#5241): sotto una riga in
  // fondo finivano oltre il bordo dei 360 px, e Herdr non ha uno scorrimento comandato per un elenco
  // semplice. Qui si vedono sempre, col titolo della sessione a cui valgono.
  pannello(t) {
    const s = this.menu ? (this.dati?.sessioni ?? []).find((x) => chiave(x) === this.menu) : null;
    const az = s ? azioni(s) : [];
    if (!az.length) return null;
    const avviso = this.avvisi[chiave(s)];
    // Al più 160 px (GESTI_MAX): un'anteprima lunga scorre nel riquadro e non spinge via i progetti.
    return v_flex().id("volta-gesti").max_h(GESTI_MAX).flex_none().overflow_y_scroll().mx(MARGINE).mt(SPAZIO.xs).px(SPAZIO.m + 2).py(SPAZIO.m).gap(SPAZIO.s + 2).rounded(RAGGIO.riga).border_1().border_color(t.border)
      .child(h_flex().gap(SPAZIO.s + 2).items_start()
        .child(div().id("volta-gesti-titolo").flex_1().min_w(0).truncate().text_size(TESTO.etichetta).font_semibold().text_color(t.foreground).child(titolo(s)))
        .child(div().id("volta-gesti-chiudi").px(SPAZIO.s + 2).rounded(RAGGIO.controllo).cursor_pointer().text_size(TESTO.etichetta).text_color(t.dim)
          .hover((st) => st.bg(t.selected))
          .on_click((_e, cx) => { this.menu = null; cx.notify(); })
          .child("Chiudi")))
      .child(this.gesti(t, s, az))
      .when(Boolean(avviso), (el) => el.child(div().id("volta-gesti-avviso").whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(avviso)));
  },

  riga(t, s, modo, cx) {
    const k = chiave(s);
    const sposto = this.sposto[k];
    const apro = this.apro[k];
    const su = nomeMacchina(this.spostoSu?.[k] ?? "qui");
    const lavoro = this.faccio[k] === "sposta" ? `La sposto su ${su}…`
      : this.codaSposta[k] ? `In coda per ${su}…`
      : LAVORO[this.faccio[k]];
    const d = sposto ? { testo: "La sposto nella finestra…", colore: "working" }
      : apro ? { testo: "La apro…", colore: "working" }
      : this.veglio[k] ? { testo: "Aperta: controllo che resti nella scheda…", colore: "working" }
      : lavoro ? { testo: lavoro, colore: "working" }
      : s.annullo ? { testo: s.annullo, colore: "accent" } : dettaglio(s, modo);
    const avviso = this.avvisi[chiave(s)];
    // il pallino per chi lavora, ti aspetta o è in errore; niente per chi aspetta solo un comando (#5366)
    const vivo = !s.vecchia && !inAttesa(s) && !s.annullo;
    // la riga di una sessione appena chiusa (#5883): niente "Altro" e niente X, il clic annulla la chiusura
    const az = s.annullo ? [] : azioni(s);
    const aperto = this.menu === k && az.length > 0;
    // La X compare col puntatore sopra la riga (xRiga di sessioni.js). Su una sessione viva chiude con /fine, come ⌘W
    // (12/11/2026), e la riga dice come annullare; su una chiusa o in errore la elimina col secondo clic (claude rm, lo
    // stesso Elimina di "Altro"). Sta sopra la riga: il titolo
    // non va a capo in modo diverso quando appare.
    const xa = s.annullo ? null : xRiga(s);
    if (xa) Object.assign(xa, chiudiCon(xa, shared("arturo.capacita")));
    const chiedoX = Boolean(xa) && this.chiedo[k] === xa.verbo, faccioX = Boolean(xa) && this.faccio[k] === xa.verbo;
    const vediX = Boolean(xa) && (this.sopra === k || chiedoX || faccioX);
    const x = xa ? gesto(t, `vx-${s.host}-${s.id}`, faccioX ? "…" : chiedoX ? xa.conferma : svg(ICONA("x")).size(ICONA_MISURA.piccola).text_color(t.muted),
      (_e, cx) => this.fare(s, xa, cx), chiedoX ? pericolo(t) : null).tooltip(xa.aiuto) : null;
    // Altro e la X in un riquadro solo sopra la riga, col puntatore (22/12/2026): "Altro" scritto su ogni riga
    // stringeva i titoli e riempiva la colonna. Altro apre il menu del tasto destro.
    const comandi = !s.annullo && (this.sopra === k || vediX) && (az.length > 0 || Boolean(x));
    // Il clic sulla riga apre la sessione; "Altro" sta a fianco, fuori dall'area che apre.
    // Entrata e uscita in dissolvenza (#5410): solo opacità, l'altezza della riga non cambia.
    const mr = movimento() ? motoRiga(this.entrano.get(k), this.escono[k]) : null;
    // La sessione che hai davanti (corrente di aggancio.js): una barra accesa sul bordo sinistro e il fondo
    // della selezione. La barra sta sopra il padding, così il testo non si sposta.
    const acceso = this.acceso === k;
    const trascinata = Boolean(this.trascino?.mosso) && chiave(this.trascino.s) === k;
    return v_flex().id(`vr-${s.host}-${s.id}`).relative().mx(MARGINE).px(SPAZIO.m).py(SPAZIO.m).gap(SPAZIO.xs).rounded(RAGGIO.riga).when(aperto, (el) => el.bg(t.hover))
      .when(acceso, (el) => el.bg(t.selected).child(div().id(`vacc-${s.host}-${s.id}`).absolute().left(2).top(SPAZIO.m).bottom(SPAZIO.m).w(3).rounded_full().bg(t.accent)))
      .when(Boolean(mr), (el) => el.opacity(mr.opacita))
      .when(Boolean(mr?.politica), (el) => el.transition("opacity", mr.politica))
      .when(trascinata, (el) => el.opacity(0.5))
      // La pressione può cominciare un trascinamento verso un altro progetto (vista per progetto): diventa
      // tale solo dopo MOSSA_PX di movimento sull'elenco; altrimenti resta un clic.
      .on_mouse_down("left", (e) => { if (modo === "progetto") this.trascino = { s, da: e.position, mosso: false, sopra: null }; })
      .on_hover((h, cx) => {
        // ridisegna solo se cambia qualcosa: col puntatore che scorre l'elenco ogni riga attraversata
        // ridisegnava tutta la colonna due volte (revisione, 9/12/2026)
        const prima = this.sopra, chiesto = this.chiedo[k];
        if (h) this.sopra = k;
        else if (this.sopra === k) {
          this.sopra = null;
          // Una conferma chiesta dalla X e lasciata lì non resta armata; quella del pannello sì.
          if (this.chiedo[k] === "rm" && this.menu !== k) delete this.chiedo[k];
        }
        if (this.sopra !== prima || this.chiedo[k] !== chiesto) cx.notify();
      })
      // Il tasto destro, ovunque sulla riga: il menu della sessione al puntatore.
      .on_mouse_down("right", (_e, cx) => { if (apriMenuSessione(s)) cx.stop_propagation(); })
      .child(h_flex().gap(SPAZIO.s + 2).items_start()
        .child(h_flex().id(`v-${s.host}-${s.id}`).flex_1().min_w(0).gap(SPAZIO.m + 2).items_start().cursor_pointer()
          // Un clic apre la sessione; il doppio clic sul titolo apre anche il dialogo del nome.
          .on_click((e, cx) => {
            if (this.trascino?.mosso || Date.now() - this.trascinata < 500) return;  // un trascinamento non apre
            contaUso("sessione"); // anche il clic su una scheda già aperta, che il registro non vede (#7503)
            // il secondo clic di un doppio clic sulla X cade sulla riga, che annullerebbe la chiusura
            if (s.annullo) return Date.now() - (this.congedi()[k]?.da ?? 0) < RICLIC_MS ? undefined : this.annulla(k, cx);
            return e?.click_count >= 2 ? this.chiedi(s, "nome") : this.premi(s, cx);
          })
          .child(div().pt(SPAZIO.s + 2).child(vivo || sposto || apro || lavoro || this.veglio[k] ? segno(colore(t, d.colore), motoDi(d.colore)) : div().size(8).flex_none()))
          .child(v_flex().flex_1().min_w(0).gap(SPAZIO.xs)
            // Un titolo scritto (al più 60 caratteri) va a capo su due righe; gli altri si tagliano.
            .child((s.titolo ? div().whitespace_normal() : div().truncate()).id(`vt-${s.host}-${s.id}`).text_size(TESTO.riga).text_color(s.vecchia || s.annullo ? t.muted : t.foreground).child(titolo(s)))
            .child(div().id(`vd-${s.host}-${s.id}`).truncate().text_size(TESTO.etichetta).text_color(d.colore === "working" && !lavoro && !sposto && !apro ? t.muted : colore(t, d.colore)).child(d.testo)))))
      .when(comandi, (el) => el.child(capsula(t, `vc-${s.host}-${s.id}`).top(SPAZIO.s).right(SPAZIO.s)
        .when(!chiedoX && az.length > 0, (e) => e.child(gesto(t, `va-${s.host}-${s.id}`, "Altro", () => apriMenuSessione(s))))
        .when(Boolean(x), (e) => e.child(x))))
      .when(Boolean(avviso) && !aperto, (el) => el.child(div().id(`vw-${s.host}-${s.id}`).pl(SPAZIO.m * 2 + 2).whitespace_normal().text_size(TESTO.etichetta).text_color(t.foreground).child(avviso)));
  },

  // Fine di un trascinamento. Lasciata su un gruppo che la può ricevere (arrivoTrascino), la sessione
  // cambia progetto come da Cambia progetto: scheda spostata, avviso e ripartenza da /inizio (#5465).
  finisciTrascino(g, modo, cx) {
    const tr = this.trascino;
    this.trascino = null;
    if (!tr) return;
    if (tr.mosso) this.trascinata = Date.now();
    if (tr.p && tr.mosso && g) this.lasciaProgetto(tr, cx); // un progetto, su un altro o su un reparto (repartiui.js)
    const arrivo = g ? arrivoTrascino(tr, g, modo) : null;
    if (arrivo) this.cambia(tr.s, "progetto", arrivo, cx);
    cx.notify();
  },

  // Un gruppo: tutte le sue sessioni, anche quelle che aspettano un comando (#6817). Solo il gruppo di una
  // macchina giù resta piegato dietro "Mostra le sessioni salvate".
  gruppo(t, g, modo, cx, aperto = null) {
    const mostra = mostrate(g, this.aperti[g.chiave]);
    // Per progetto l'intestazione è il progetto: un clic lo apre (il suo spazio, con /inizio), come la
    // riga di "Adesso" che c'era sotto. Quello dello spazio aperto ha il fondo della selezione.
    const progetto = modo === "progetto" && !g.raccolta && progettoApribile(g.chiave);
    const attivo = progetto && aperto === slug(g.chiave);
    // Il gruppo dove una sessione trascinata può finire, col puntatore sopra: bordo acceso e la frase.
    const arrivo = this.trascino?.sopra === g.chiave ? arrivoTrascino(this.trascino, g, modo) : null;
    // Un progetto trascinato, invece, finisce sopra o sotto questo: lo dice una linea (repartiui.js, #7946).
    const lato = g.vecchio ? null : this.lato(g.chiave);
    const preso = Boolean(this.trascino?.mosso && this.trascino.p) && this.trascino.p === g.chiave;
    return v_flex().id(`vg-${g.chiave || "senza"}`).relative().when(preso, (el) => el.opacity(0.5)).when(Boolean(g.reparto) && g.sessioni.length > 0, (el) => el.pb(SPAZIO.m)).gap(SPAZIO.xs).mx(arrivo ? 4 : 0).rounded(RAGGIO.riquadro)
      .when(Boolean(arrivo), (el) => el.border_1().border_color(t.accent))
      .on_hover((h, cx) => {
        if (!this.trascino?.mosso) return;
        const qui = this.bersaglio(g);
        if (h) this.trascino.sopra = qui;
        else if (this.trascino.sopra === qui) this.trascino.sopra = null;
        cx.notify();
      })
      .on_mouse_up("left", (_e, cx) => {
        if (!this.trascino?.mosso) return;
        this.finisciTrascino(g, modo, cx);
        cx.stop_propagation();
      })
      .child(h_flex().id(`vgh-${g.chiave || "senza"}`).mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s + 1).gap(SPAZIO.s + 2).items_center().rounded(RAGGIO.riga)
        .when(Boolean(g.reparto), (el) => el.pl(RIENTRO))
        .when(attivo, (el) => el.bg(t.selected))
        .when(progetto && !attivo, (el) => el.cursor_pointer().hover((st) => st.bg(t.hover)))
        // il clic apre il progetto e aggancia come schede le sue sessioni vive senza scheda (apriTutte, #6686)
        .when(progetto, (el) => el.on_click(() => { if (this.eraMossa()) return; if (g.fermo) usoReparti("progetto"); scopriScheda(); apriTutte(g.chiave, g).catch((e) => notify({ title: `Non riesco ad aprire ${g.titolo}`, body: String(e?.message ?? e).slice(0, 160), level: "warning" })); })
          // il tasto destro: il menu del progetto (VOCI_PROGETTO di menusessione.js)
          .on_mouse_down("right", (_e, cx) => { if (apriMenuProgetto(slug(g.chiave), g.titolo)) cx.stop_propagation(); }))
        // coi reparti un progetto si trascina dove lo vuoi; i vecchi no, tornerebbero dietro la loro riga
        .when(progetto && Boolean(g.reparto) && !g.vecchio, (el) => el.on_mouse_down("left", (e) => { this.trascino = { p: g.chiave, titolo: g.titolo, da: e.position, mosso: false, sopra: null }; }))
        // dentro un reparto il nome grande è il suo e quello del progetto è piccolo (#7957); fuori, il progetto è il titolo
        .child(div().id(`vgt-${g.chiave || "senza"}`).flex_1().truncate().text_color(g.fermo ? t.muted : t.foreground)
          .text_size(g.reparto ? TESTO.etichetta : g.grande ? TESTO.testata : TESTO.corpo)
          .when(!g.reparto, (el) => el.font_family("Arturo Archivo")).when(Boolean(g.reparto) && !g.fermo, (el) => el.font_semibold()).child(g.titolo))
        .when(g.sessioni.length > 1, (el) => el.child(div().id(`vgn-${g.chiave || "senza"}`).text_size(TESTO.nota).text_color(t.dim).child(String(g.sessioni.length)))))
      .when(Boolean(arrivo), (el) => el.child(div().id(`vgl-${g.chiave || "senza"}`).px(MARGINE + SPAZIO.m).pb(SPAZIO.xs).text_size(TESTO.nota).text_color(t.accent)
        .child(`Lascia qui per spostarla in ${g.titolo}`)))
      .when(Boolean(g.nota), (el) => el.child(div().id(`vgo-${g.chiave || "senza"}`).px(MARGINE + SPAZIO.m).pb(SPAZIO.xs).text_size(TESTO.nota).text_color(t.dim).child(g.nota)))
      .when(Boolean(lato), (el) => el.child(this.linea(t, lato, g.chiave)))
      .children(mostra.map((s) => this.riga(t, s, modo, cx)))
      .when(g.raccolta && g.sessioni.length > 0, (el) => el.child(h_flex().id(`vf-${g.chiave || "senza"}`).mx(MARGINE).px(SPAZIO.m).py(SPAZIO.s + 1).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).cursor_pointer()
        .hover((st) => st.bg(t.hover))
        .on_click((_e, cx) => {
          const prima = new Set(mostrate(g, this.aperti[g.chiave]).map(chiave));
          this.aperti[g.chiave] = !this.aperti[g.chiave];
          // le righe che il gruppo aperto mostra in più entrano una dopo l'altra (#5410)
          if (this.aperti[g.chiave]) this.entra(mostrate(g, true).map(chiave).filter((k) => !prima.has(k)), cx);
          cx.notify();
        })
        .child(svg(ICONA(this.aperti[g.chiave] ? "chevron-down" : "chevron-right")).size(ICONA_MISURA.piccola).text_color(t.dim))
        .child(div().text_size(TESTO.etichetta).text_color(t.muted).child(this.aperti[g.chiave] ? "Nascondi le sessioni salvate" : "Mostra le sessioni salvate"))));
  },

  // null quando la sezione non serve (manca lo script dell'elenco). La sezione prende tutta l'altezza
  // della colonna sotto i pulsanti (12/11/2026): i gruppi che scorrono, poi
  // il riquadro dei gesti di "Altro" quando è aperto.
  render(cx) {
    if (!this.script) return null;
    const t = theme();
    const modo = this.modo();
    const lista = gruppi(this.visLista(), modo);
    const rep = (this.rep = this.divisa(lista, modo)); // i reparti, o null: la colonna resta un elenco di progetti
    // lo spazio aperto, letto una volta sola: spaces() passa il confine con Herdr, e una chiamata per
    // gruppo faceva sforare il tempo del disegno ("This view could not be re-rendered", 12/11/2026)
    const aperto = progettoDi(spaces().find((x) => x.active)?.name).chiave;
    // la riga accesa a sinistra: l'ultima del giro, altrimenti quella della scheda in primo piano
    const f = focused();
    const tt = terminals();
    const scheda = f?.terminal ? tt.find((x) => x.address === f.terminal) ?? { address: f.terminal } : null;
    const davanti = sessioneDavanti(scheda, this.dati?.sessioni ?? []);
    this.acceso = corrente(this.giroSt, davanti ? chiave(davanti) : null, Date.now(), tt, this.dati?.sessioni ?? []);
    // il guasto del giro della sonda, o quello della lettura dell'elenco dopo il giro (#5575): prima il
    // secondo restava nel registro, e la colonna mostrava un elenco vecchio come se fosse fresco
    const guasto = this.errore || this.erroreLettura;
    let corpo;
    if (!this.dati) corpo = div().id("volta-vuoto").px(MARGINE + SPAZIO.m).py(SPAZIO.s).text_size(TESTO.corpo).text_color(t.muted).child(guasto ? "Non riesco a leggere le sessioni delle macchine." : "Leggo le sessioni delle macchine…");
    else if (!lista.length && !rep?.reparti.length) corpo = div().id("volta-vuoto").px(MARGINE + SPAZIO.m).py(SPAZIO.s).text_size(TESTO.corpo).text_color(t.muted).whitespace_normal().child(conArturo(shared("arturo.capacita"))
      ? `Nessuna sessione aperta. Nuova richiesta ne apre una; un progetto si apre da Cerca (${tasti().apri}) o dalle tessere (${tasti().tessere}).`
      : `Nessuna sessione aperta. Nuova richiesta (${tasti().compito}) ne apre una.`);
    // overflow_y_scroll e non overflow_y_scrollbar, che avvolge l'elenco in un contenitore a cui l'altezza
    // non arriva: lì non scorreva.
    else corpo = v_flex().id("volta-elenco").flex_1().min_h(0).overflow_y_scroll().pb(SPAZIO.l).gap(SPAZIO.l)
      // Il trascinamento vive sull'elenco: il movimento lo fa partire oltre MOSSA_PX; un rilascio fuori
      // da un gruppo, o il puntatore che esce dall'elenco, lo chiude senza spostare niente.
      .on_mouse_move((e, cx) => {
        if (this.trascino && !this.trascino.mosso && mosso(this.trascino.da, e.position)) { this.trascino.mosso = true; cx.notify(); }
      })
      .on_mouse_up("left", (_e, cx) => { if (this.trascino) this.finisciTrascino(null, modo, cx); })
      .on_hover((h, cx) => { if (!h && this.trascino) this.finisciTrascino(null, modo, cx); })
      .children(rep ? this.righeReparti(t, rep, modo, cx, aperto) : lista.map((g) => this.gruppo(t, g, modo, cx, aperto)));
    const ultima = this.giroBuono ?? this.dati?.letto;
    const vecchio = this.dati && guasto && ultima ? `Non riesco ad aggiornare: lettura delle ${String(ultima).slice(11, 16)}.` : null;
    const gesti = this.pannello(t);
    return v_flex().id("volta").flex_1().min_h(0).gap(SPAZIO.s + 2)
      // Il ponte del microfono (microfono.js): dove va la voce adesso. Un clic lo spegne o lo riaccende.
      .when(Boolean(rigaMicrofono(shared("arturo.microfono"))), (el) => { const r = rigaMicrofono(shared("arturo.microfono")); return el.child(h_flex().id("volta-microfono").px(MARGINE + SPAZIO.m).gap(SPAZIO.s + 2).items_center().cursor_pointer()
        .on_click(() => setShared("arturo.microfono.spento", shared("arturo.microfono.spento") !== true))
        .child(svg("mods/arturo/microfono.svg").size(ICONA_MISURA.piccola).flex_none().text_color(r.avviso ? t.blocked : t.accent))
        .child(div().text_size(TESTO.nota).text_color(r.avviso ? t.blocked : t.muted).child(r.testo))); })
      .when(Boolean(vecchio), (el) => el.child(div().id("volta-vecchio").px(MARGINE + SPAZIO.m).text_size(TESTO.nota).text_color(t.blocked).child(vecchio)))
      .when(Boolean(this.divisi?.aree), (el) => el.child(this.interruttore(t)))
      .child(corpo)
      .when(Boolean(gesti), (el) => el.child(gesti.mb(SPAZIO.m + 2)));
  },
};
