// Il congedo senza effetti: quali sessioni chiudere da sole, il passo di un congedo aperto, l'annullo, i congedi rimasti a
// metà. Lo applica congedo.js. Modulo puro, senza herdr. Fino al 25/12/2026 stava in sessioni.js (#7027).

import { chiaviDi, fineErrata, fase, lavoroInCorso, interazione, chiave, giaCongedata, titolo, chiusa, fineFinita, tempo, dorme } from "./sessioni.js";

// La chiusura automatica (#5366): le sessioni di questa macchina in background che aspettano un comando
// da più di `dopoMin` minuti, senza un lavoro lasciato in corso, senza una scheda aperta in questa
// finestra (chi la guarda la sta usando) e non già in congedo. Prima la più vecchia.
// Una sessione col turno chiuso da un errore (#5882) non ha finito: aspetta la ripresa, o la persona.
// Fuori anche l'originale di un congedo passato alla copia e le chiuse (giaCongedata, #7536).
// `opz`: { dopoMin, congedi: { chiave: c }, chiuse: { chiave: { da } }, conScheda: Set di chiavi }.
// Con il limite d'uso attivo o il login scaduto su questa macchina nessuna (#7506): il suo /fine cadrebbe. Un turno
// riuscito dopo l'errore dice che è passato.
export function fermoPerTutte(dati, adesso) {
  const qui = (dati?.sessioni ?? []).filter((s) => s.questa && !s.vecchia);
  const riuscita = qui.reduce((m, s) => (String(s.riuscita ?? "") > m ? String(s.riuscita) : m), "");
  return qui.some(({ errore: e }) => e && String(e.quando ?? "") > riuscita && (e.tipo === "login" || (e.tipo === "limite" && Number(e.sblocco) * 1000 > adesso)));
}
export function daCongedare(dati, adesso, opz = {}) {
  if (fermoPerTutte(dati, adesso)) return [];
  const soglia = adesso - (Number(opz.dopoMin) || 60) * 60000;
  const via = chiaviDi(opz.congedi);
  const scheda = opz.conScheda ?? new Set();
  return (dati?.sessioni ?? [])
    .filter((s) => s.questa && s.tipo === "background" && !s.vecchia && !fineErrata(s) && fase(s) === "attesa" && !lavoroInCorso(s.coda))
    .filter((s) => interazione(s) > 0 && interazione(s) < soglia && !via.has(chiave(s)) && !scheda.has(chiave(s)) && !giaCongedata(s, opz.congedi, opz.chiuse))
    .sort((a, b) => interazione(a) - interazione(b));
}

// Quante chiusure automatiche restano: al più `ora` nell'ultima ora e `giorno` nelle ultime 24 ore.
// `fatti`: le ore (ms) delle chiusure già fatte.
export function restanti(fatti, adesso, opz = {}) {
  const l = (fatti ?? []).map(Number).filter((x) => x > 0 && x <= adesso);
  const ora = l.filter((x) => adesso - x < 3600000).length, giorno = l.filter((x) => adesso - x < 86400000).length;
  return Math.max(0, Math.min((opz.ora ?? 3) - ora, (opz.giorno ?? 12) - giorno));
}

// Il registro del modo "prova": cosa la chiusura automatica avrebbe chiuso, una voce per sessione, con
// la prima e l'ultima volta che l'ha vista. Al più 40 voci, le più recenti. Lo legge la persona prima di
// accendere la chiusura vera (arturo.json, "congedo": "acceso").
export function registroProva(prima, scelte, adesso) {
  const per = new Map((prima ?? []).map((v) => [v.sessionId, v]));
  for (const s of scelte ?? []) {
    const v = per.get(s.sessionId);
    per.set(s.sessionId, { sessionId: s.sessionId, id: s.id, titolo: titolo(s), progetto: s.progetto ?? null,
      interazione: s.interazione || s.ultimo || "", coda: String(s.coda ?? "").slice(-160), fineFatta: Boolean(s.fineFatta),
      vista: v?.vista ?? adesso, ultima: adesso });
  }
  return [...per.values()].sort((a, b) => b.ultima - a.ultima).slice(0, 40);
}

// Un passo del congedo, deciso dallo stato di adesso. `c`: { sessionId, id, host, fase, da, dal } con fase
// "attende" (lavorava quando l'hai chiusa: finisce il turno), "fine" (ripresa con /fine), "ferma" (claude
// stop chiesto). `s`: la sua riga dell'elenco, o undefined. Torna { fai, fase?, salvata?, avviso? } con fai:
// "attendi" | "fine" (stop e ripresa con /fine) | "stop" | "togli" (via dal registro) | "rm" (claude rm,
// poi via dal registro). `salvata` va nel registro quando /fine ha finito il turno: solo allora la sessione
// chiusa si elimina anche da claude agents (#5401, 12/11: "aggiungi rm"). Dopo una domanda, un
// tetto o un /fine mai partito la sessione resta in claude agents, da riaprire o eliminare a mano.
// Tetti: CONGEDO_MAX_MS per il turno in corso e per /fine; dopo, la sessione si ferma lo stesso e Volta lo
// dice. Una macchina che non risponde tiene il congedo fino a CONGEDO_VECCHIO_MS.
export const CONGEDO_MAX_MS = 20 * 60000, CONGEDO_AVVIO_MS = 20000, CONGEDO_SENZA_FINE_MS = 3 * 60000, CONGEDO_VECCHIO_MS = 6 * 3600000;
// La ripresa di un congedo nata come copia (16/11/2026): claude --bg --resume di una sessione fermata con
// claude stop apre una conversazione nuova con un id suo, e la sonda lo restituisce in `copia`. Il congedo
// passa alla copia, che fa /fine e poi si ferma; prima Volta aspettava l'id vecchio e la copia restava
// aperta. { chiave, voce } della voce nuova, o null se non c'è una copia diversa dalla sessione.
export function congedoSullaCopia(c, copia, ora = Date.now()) {
  if (!c || !copia?.id || copia.id === c.id) return null;
  const voce = { ...c, id: copia.id, sessionId: copia.sessionId || copia.id, fase: "fine", da: ora, dal: ora, copiaDi: c.id };
  return { chiave: chiave(voce), voce };
}

// Le sessioni di prova (#5877, 17/11/2026): nate da una sonda o da un banco col nome prova- (bin/prova.py di
// Arturo, stesso prefisso). Alla chiusura non hanno niente da salvare: niente /fine, stop subito anche se
// lavorano, poi claude rm come una salvata. Su un portatile erano circa 30 sessioni su 143 in una settimana.
// Conta il nome dato a mano (`nomeDato` della sonda: --name o /rename), non quello che Claude Code inventa
// (#6245, 21/11/2026): una sessione nata in una cartella prova o su un compito "prova…" si chiamava
// prova-… da sola, e Volta la chiudeva senza /fine. Senza nome dato, nessuna sessione è una prova.
export const PROVA = /^\s*prova-/i;
export const diProva = (s) => PROVA.test(String(s?.nomeDato ?? ""));
// L'elenco di visibili() senza le sessioni di prova (28/12/2026: "quando un'altra sessione avvia delle sessioni di
// test non voglio vederle a lato"). Restano quelle con una scheda aperta qui (`conScheda`, chiavi) e quelle appena
// chiuse, con la riga Annulla. `dati` del mod le tiene tutte: la chiusura automatica le elimina come prima.
export const senzaProve = (dati, conScheda = new Set()) => dati &&
  { ...dati, sessioni: (dati.sessioni ?? []).filter((s) => !diProva(s) || s.annullo || conScheda.has(chiave(s))) };

// Riaperta durante il congedo (#5633, 14/11/2026: quattro sessioni chiuse per sbaglio, riprese a mano con
// claude --bg --resume e richiuse da Volta due minuti dopo). La sonda dà in `persona` l'ora dell'ultimo
// messaggio della persona che non è /fine, senza i messaggi di un'altra sessione: se viene dopo il gesto
// di chiusura (oltre RIAPERTA_MARGINE_MS, per gli orologi di due macchine), qualcuno la sta usando. Il
// congedo finisce senza stop e senza rm, e la sessione torna nell'elenco.
export const RIAPERTA_MARGINE_MS = 30000;
export const riaperta = (c, s) => Boolean(s) && Number(c?.da) > 0 && (Date.parse(s.persona || "") || 0) > Number(c.da) + RIAPERTA_MARGINE_MS;

// ⌘W da annullare (#5883, 17/11/2026: "chiusa da Volta per sbaglio alle 17:06"). La scheda si chiude
// subito; /fine, stop e rm aspettano ANNULLA_MS. Il congedo di un gesto della persona porta in `annulla` l'ora
// in cui parte; fino ad allora la riga resta nell'elenco con "Si chiude fra N s · Annulla", e il clic sulla
// riga o ⌘Z (Ctrl+Alt+Z su Windows) toglie il congedo e riapre la sessione. Niente conferma prima. La
// chiusura automatica (#5366) non ha l'attesa: nessuno l'ha chiesta, e nessuno guarda.
export const ANNULLA_MS = 10000;
export const inAnnullo = (c, ora = Date.now()) => Boolean(c) && Number(c.annulla) > ora;
export const secondiAnnullo = (c, ora = Date.now()) => Math.max(1, Math.ceil((Number(c?.annulla) - ora) / 1000));
export const rigaAnnullo = (c, ora = Date.now()) => `Si chiude fra ${secondiAnnullo(c, ora)} s · Annulla`;
// Il registro dei congedi senza quelli ancora da annullare, nella forma di visibili(): l'elenco li mostra.
export function senzaAnnullo(congedi = {}, ora = Date.now()) {
  return Object.fromEntries(Object.entries(congedi ?? {}).filter(([, c]) => !inAnnullo(c, ora)));
}
// L'elenco di visibili() con le sessioni da annullare segnate: `annullo` è la riga da scrivere.
export function conAnnullo(dati, congedi = {}, ora = Date.now()) {
  if (!dati) return dati;
  const da = Object.fromEntries(Object.values(congedi ?? {}).filter((c) => c?.id && inAnnullo(c, ora)).map((c) => [chiave(c), c]));
  return { ...dati, sessioni: (dati.sessioni ?? []).map((s) => (da[chiave(s)] ? { ...s, annullo: rigaAnnullo(da[chiave(s)], ora) } : s)) };
}
// Quale congedo annulla ⌘Z: l'ultimo chiuso fra quelli ancora in attesa. [chiave, voce] o null.
export function daAnnullare(congedi = {}, ora = Date.now()) {
  const l = Object.entries(congedi ?? {}).filter(([, c]) => inAnnullo(c, ora));
  return l.length ? l.reduce((a, b) => ((Number(b[1].da) || 0) > (Number(a[1].da) || 0) ? b : a)) : null;
}

// Il congedo di una macchina che non risponde a congeda (#6904): CONGEDO_TENTATIVI riprese di /fine, una ogni
// CONGEDO_RIPROVA_MS. Dopo l'ultima il congedo fa come prima: avviso e stop senza /fine.
export const CONGEDO_RIPROVA_MS = 60000;
export const CONGEDO_TENTATIVI = 3;
// per quanto la chiusura automatica lascia stare una sessione con la scheda appena chiusa (#7417, 15/12/2026)
export const SCHEDA_CHIUSA_MS = 10 * 60000;
// L'avviso di un /fine finito su un errore API (12/12/2026): la sessione resta in claude agents.
const CADUTE = { limite: "limite d'uso", login: "login scaduto", connessione: "connessione persa", interrotta: "processo chiuso a metà" };
const percheCaduto = (s) => CADUTE[s.errore?.tipo] ?? "errore di Claude";
const fineCaduto = (nome, s) => `${nome}: /fine si è fermato (${percheCaduto(s)}). L'ho fermata senza eliminarla.`;
const fineChiesto = (nome) => `${nome} ha chiesto qualcosa durante /fine: l'ho fermata lo stesso.`;
const fineTagliato = (nome) => `${nome}: il salvataggio si è interrotto due volte. L'ho fermata senza eliminarla: riaprila per finirlo.`;
// Un /fine fermo su un comando da più di FINE_TAGLIATO_MS non sta lavorando: si rifà una volta (`rifatta`, #7506).
export const FINE_TAGLIATO_MS = 60000;
// Il /fine caduto su un errore (#7506): la chiusura automatica lascia la sessione aperta e viva, e daRiprendere la fa
// ripartire allo sblocco; chiesta dalla persona, la sessione si ferma senza claude rm.
const passoCaduto = (c, nome, s) => (c.auto
  ? { fai: "togli", lasciata: true, perche: `/fine si è fermato (${percheCaduto(s)}): la sessione resta aperta.` }
  : { fai: "stop", fase: "ferma", avviso: fineCaduto(nome, s) });
// Occupata solo da un comando in sottofondo (29/12/2026): il turno è finito, ma claude agents dice "busy" finché quel comando
// vive, anche per un giorno intero. Dopo CONGEDO_MAX_MS dall'ultima parola la chiusura non aspetta più.
const turnoFinito = (s) => s.chi === "claude" && tempo(s) > 0;
const inMoto = (s, ora) => s.stato === "lavora" && !(turnoFinito(s) && ora - tempo(s) >= CONGEDO_MAX_MS);
// /fine ha finito e tace da FINE_FERMA_MS, con un comando in sottofondo ancora vivo: è salvata, non al lavoro. Cinque minuti,
// perché dopo una frase Claude può scrivere a lungo un file, e la trascrizione non si muove finché non ha finito.
export const FINE_FERMA_MS = 5 * 60000;
const fineConSottofondo = (s, dal, ora) => s.stato === "lavora" && fineFinita(s) && turnoFinito(s) && !lavoroInCorso(s.coda) &&
  tempo(s) > dal - 5000 && ora - tempo(s) >= FINE_FERMA_MS;
export function passoCongedo(c, s, ora = Date.now()) {
  if (inAnnullo(c, ora)) return { fai: "attendi" };
  const da = Number(c?.da) || ora, dal = Number(c?.dal) || da;
  const nome = s ? titolo(s) : "La sessione";
  // `scaduto` (#6246, B3): la macchina tace da CONGEDO_VECCHIO_MS e la sessione è ancora viva là. Il congedo si
  // lascia andare, ma la sessione non si segna chiusa (resterebbe nascosta per giorni) e Volta lo dice.
  if (!s || s.vecchia) return ora - da > (s ? CONGEDO_VECCHIO_MS : 3600000) ? { fai: "togli", ...(s ? { scaduto: true } : {}) } : { fai: "attendi" };
  if (riaperta(c, s)) return { fai: "togli", riaperta: true };
  if (c.fase === "attende") {
    if (chiusa(s)) return { fai: "togli" };
    if (diProva(s)) return { fai: "stop", fase: "ferma", salvata: true };
    // la chiusura automatica di una sessione che ha già fatto /fine (#5366): niente secondo /fine
    // /fine è già l'ultimo messaggio (un /fine di prima, una ripresa già partita, una domanda di /fine,
    // #5760): niente secondo /fine, la sessione si ferma. Prima lo stop, poi l'rm: il controllo di PRIMA
    // rifiuta l'rm di chi aspetta una risposta. Una ricarica del mod a metà congedo rifaceva /fine (16/11).
    // un /fine caduto su un errore API (limite d'uso, connessione persa, 12/12/2026) non ha salvato: stop senza rm
    // un /fine tagliato a metà (#7506) si rifà una volta sola, poi stop senza rm
    const aMeta = s.fineFatta === true && !inMoto(s, ora);
    if (aMeta) {
      if (fineFinita(s)) return { fai: "stop", fase: "ferma", salvata: true };
      if (fineErrata(s)) return passoCaduto(c, nome, s);
      if (s.stato === "aspetta" || c.rifatta) return { fai: "stop", fase: "ferma", avviso: (s.stato === "aspetta" ? fineChiesto : fineTagliato)(nome) };
    }
    if (inMoto(s, ora) && ora - da < CONGEDO_MAX_MS) return { fai: "attendi" };
    // senza Arturo (F5, #6827) non c'è /fine: la sessione si ferma, e senza salvata non c'è rm (resta in claude agents)
    if (c.senzaFine) return { fai: "stop", fase: "ferma" };
    // la macchina non ha risposto a congeda (#6904): /fine si riprova dopo CONGEDO_RIPROVA_MS
    if (Number(c.riprova) > ora) return { fai: "attendi" };
    return { fai: "fine", fase: "fine", ...(aMeta ? { rifatta: true } : {}) };
  }
  if (c.fase === "fine") {
    if (ora - dal < CONGEDO_AVVIO_MS) return { fai: "attendi" };
    // un errore di prima della ripresa non conta: solo quello arrivato dopo `dal`
    const caduta = s.stato !== "lavora" && Math.max(Date.parse(s.errore?.quando || "") || 0, Date.parse(s.fineErrata || "") || 0) > dal - 5000;
    if (caduta && c.auto) return passoCaduto(c, nome, s);
    if (s.stato === "errore") return { fai: "togli", avviso: `${nome}: /fine si è fermato con un errore. La sessione resta ferma.` };
    // /fine partito e fermo su un comando (#7506): un riavvio l'ha tagliato. Anche ritirata (dorme), mai se fermata
    const tagliata = s.fineFatta === true && !caduta && s.chi !== "claude" && ["ferma", undefined].includes(s.stato) && !chiusa(s) && tempo(s) > dal - 5000;
    if (tagliata) {
      if (ora - tempo(s) < FINE_TAGLIATO_MS) return { fai: "attendi" };
      return c.rifatta ? { fai: "stop", fase: "ferma", avviso: fineTagliato(nome) } : { fai: "fine", fase: "fine", rifatta: true };
    }
    // senza processo dopo lo stop di Volta: claude agents la dice "stopped" o la lascia "done" (dorme)
    if (chiusa(s) || dorme(s)) return ora - dal > CONGEDO_SENZA_FINE_MS ? { fai: "togli", avviso: caduta ? `${nome}: /fine si è fermato (${percheCaduto(s)}). L'ho lasciata chiusa senza salvataggio.` : `${nome} non è ripartita per /fine: l'ho lasciata chiusa senza salvataggio.` } : { fai: "attendi" };
    if (s.stato === "aspetta") return { fai: "stop", fase: "ferma", avviso: fineChiesto(nome) };
    if (fineConSottofondo(s, dal, ora)) return { fai: "stop", fase: "ferma", salvata: true };
    if (s.stato === "lavora") return ora - dal > CONGEDO_MAX_MS ? { fai: "stop", fase: "ferma", avviso: `${nome}: /fine non ha finito in 20 minuti, l'ho fermata.` } : { fai: "attendi" };
    // /fine finito su un errore API dopo la ripresa (12/12/2026): la riga d'errore fa andare avanti la
    // trascrizione, e Volta lo dava per salvato e faceva claude rm. Si ferma senza rm, e lo dice.
    if (caduta) return passoCaduto(c, nome, s);
    // ferma e viva: /fine ha finito il turno se la trascrizione è andata avanti dopo la ripresa. Un messaggio di
    // un'altra sessione arrivato dopo /fine (non è la persona: riaperta()) gli toglie l'ultimo posto, e vale lo stesso
    const inFondo = s.fineFatta === true || (Date.parse(s.interazione || "") || 0) > dal;
    if (tempo(s) > dal - 5000 && inFondo && s.chi === "claude") return { fai: "stop", fase: "ferma", salvata: true };
    return ora - dal > CONGEDO_SENZA_FINE_MS ? { fai: "stop", fase: "ferma", avviso: `${nome} non ha fatto /fine: l'ho fermata senza salvataggio.` } : { fai: "attendi" };
  }
  // fase "ferma": aspetta che claude agents la dica senza processo, e riprova lo stop dopo due minuti.
  // Lo stop l'ha chiesto Volta: anche "done" senza processo (dorme) vuol dire fermata.
  if (chiusa(s) || dorme(s)) return c.salvata ? { fai: "rm" } : { fai: "togli" };
  return ora - dal > 120000 ? { fai: "stop", fase: "ferma" } : { fai: "attendi" };
}

// I congedi rimasti a metà (13/11/2026): una sessione ripresa con /fine da un congedo (la sonda la segna
// `congedo`) che il registro non ha più, ferma da più di CONGEDO_ORFANO_MS; se è viva, senza scheda aperta qui.
// Solo questa macchina, come la chiusura automatica. Torna [{ s, fai, avviso? }]: "rm" se /fine ha finito
// e la sessione non ha più processo; "stop" se è ancora viva con /fine come ultimo messaggio (poi, ferma,
// diventa "rm"); "rm" con avviso se è in errore senza /fine (la ripresa è caduta): la persona l'aveva
// chiusa, la trascrizione resta su disco. Una viva, ferma o ritirata usata dopo il congedo non si tocca.
// Una senza processo che aspetta una risposta (state "blocked" o "waiting") non si elimina (#5757, 16/11):
// /fine ha chiesto qualcosa e non ha finito, come in passoCongedo. Il controllo fresco di PRIMA rifiutava
// il suo rm, e Volta lo ritentava e lo ridiceva a ogni ricarica del mod (11 volte in un giorno su un portatile).
export const CONGEDO_ORFANO_MS = 10 * 60000;
export function congediOrfani(dati, congedi = {}, ora = Date.now(), conScheda = new Set()) {
  const via = chiaviDi(congedi);
  const out = [];
  for (const s of dati?.sessioni ?? []) {
    if (!s?.questa || s.tipo !== "background" || s.vecchia || s.congedo !== true) continue;
    if (via.has(chiave(s))) continue;
    if (s.stato === "lavora") continue;
    if (!(tempo(s) > 0) || ora - tempo(s) < CONGEDO_ORFANO_MS) continue;
    const morta = chiusa(s) || dorme(s) || s.stato === "errore";
    // una scheda aperta protegge solo una sessione viva: su una ferma resta la shell, e la riga restava
    // in Volta per sempre (13/11/2026, un PC Windows: scheda t1z con PowerShell sul congedo 261279d3)
    if (!morta && conScheda.has(chiave(s))) continue;
    // viva: si ferma solo se /fine è ancora l'ultimo messaggio; riaperta e usata dopo il congedo, resta
    // un /fine a metà o caduto resta com'è e si vede (#7506): fermarla qui la nascondeva senza dirlo
    if (!morta) { if (fineFinita(s)) out.push({ s, fai: "stop" }); }
    // un /fine chiuso da un errore API (s.errore, limite d'uso o connessione persa) non ha salvato: passoCongedo
    // la ferma senza rm, e un'ora dopo l'rm non deve arrivare da qui (12/12/2026)
    else if (fineFinita(s) && s.stato !== "aspetta") out.push({ s, fai: "rm" });
    // ferma o ritirata senza /fine in fondo: riaperta e usata dopo il congedo, poi lasciata. Resta.
    // In errore va via solo se nessuno l'ha usata dopo la nascita del lavoro del congedo (12/12/2026): una
    // riaperta e poi caduta in crash finiva in claude rm con l'avviso falso "/fine non era finito".
    else if (s.stato === "errore" && !fineErrata(s) && !((Date.parse(s.persona || "") || 0) > (Date.parse(s.nata || "") || 0) + RIAPERTA_MARGINE_MS)) out.push({ s, fai: "rm", avviso: `${titolo(s)}: chiusa senza salvataggio, /fine non era finito. La conversazione resta su disco.` });
  }
  return out;
}
