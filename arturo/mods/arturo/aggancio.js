// Le schede e le sessioni che mostrano: quale sessione aggancia un terminale, quali schede si staccano, si riagganciano,
// cambiano spazio o nome, il giro ⌘↓/⌘↑, la riga che rilancia un aggancio e il motivo per cui è uscito. Modulo puro,
// senza herdr: lo stato vero delle schede lo legge terminali.js. Fino al 25/12/2026 stava in sessioni.js (#7027).

import { chiave, chiusa, lavoroInCorso, interazione, progettoApribile, chiaveProgetto, titolo, fase, toccaATe, clic, chiaviDi, doppi, NOTI, progettoDi } from "./sessioni.js";

// Le schede chiuse da chi usa la finestra: i terminali che agganciavano una sessione al giro di prima e
// ora non ci sono più, tolti quelli che ha chiuso Volta stessa (`tolti`: indirizzo → ms, per Sposta,
// Cambia progetto, Stacca) negli ultimi TOLTI_MS. `prima` e `adesso`: { indirizzo: sessione }.
// `occupate`: { indirizzo: sessione } di occupanti(). Una scheda dove ora gira un'altra sessione (claude
// lanciato a mano nella shell rimasta dopo lo stacco) non è chiusa: la scheda c'è ancora, mostra solo
// un'altra sessione, e quella di prima non va in congedo (#5630).
// `muti`: { host: vero } delle macchine che non rispondono (#6246, 21/11/2026). Dopo DIMENTICA_MS il core
// toglie da solo le loro schede: nessuno le ha chiuse, e le loro sessioni non vanno in congedo. Prima
// Volta le metteva in congedo e, al ritorno della macchina, faceva /fine e stop a sessioni ancora in uso.
export const TOLTI_MS = 60000;
// Le macchine che non rispondono, per sparite(): giù da giuDa, irraggiungibili nell'ultima lettura, o con
// righe vecchie (l'ultima lettura buona). { host: true }.
export function mute(dati) {
  const out = {};
  for (const h of Object.keys(dati?.giuDa ?? {})) out[h] = true;
  for (const m of dati?.macchine ?? []) if (m?.irraggiungibile && m.host) out[m.host] = true;
  for (const s of dati?.sessioni ?? []) if (s?.vecchia) out[s.host ?? "qui"] = true;
  return out;
}
// `falliti`: { indirizzo: { fase, da } } di agganciFalliti() in aperture.js (#6467, 25/11/2026). Una scheda che
// Volta ha aperto e in cui Claude non è mai comparso (claude attach uscito con EPERM, la scheda morta) non
// l'ha chiusa la persona: la sessione non va in congedo. Prima allineaSpazi spostava la scheda, quella nuova
// moriva, e dieci minuti dopo Volta mandava /fine a una sessione che nessuno aveva chiuso.
// `presenti`: Set degli indirizzi di terminals() (F8, #6904, 30/11/2026). schedeAgganciate scarta anche le schede
// ancora aperte: un terminale non live, una scheda che mia() non dà di qui (ioQui nullo per un attimo), una
// sessione senza riga. Senza questo controllo quelle schede risultavano chiuse, e dopo due giri partivano
// /fine e stop su sessioni con la scheda aperta. Una scheda è chiusa solo se il suo terminale non c'è più.
export function sparite(prima, adesso, tolti = {}, ora = Date.now(), occupate = {}, muti = {}, falliti = {}, presenti = null) {
  if (prima == null) return [];  // il primo giro dopo l'apertura solo guarda
  const viste = new Set();
  const out = [];
  for (const [ind, s] of Object.entries(prima)) {
    if (ind in (adesso ?? {}) || occupate?.[ind] || (tolti?.[ind] && ora - tolti[ind] < TOLTI_MS) || !s?.id || viste.has(chiave(s))) continue;
    if (presenti?.has(ind)) continue;
    if (muti?.[s.host ?? "qui"]) continue;
    if (falliti?.[ind]) continue;
    // un'altra scheda aggancia ancora la stessa sessione: chiusa una copia, la sessione resta aperta
    if (Object.values(adesso ?? {}).some((x) => x?.id && chiave(x) === chiave(s))) continue;
    viste.add(chiave(s));
    out.push(s);
  }
  return out;
}

// Le schede staccate dopo un giro di staccaFerme (congedo.js): `prima` è l'elenco letto all'inizio, `tieni`
// quello del giro, `ora` quello in shared adesso. Si applicano solo le differenze del giro, sopra `ora`:
// durante gli await riaggancia() può aver tolto una scheda, e `tieni` intero la rimetteva (revisione,
// 9/12/2026). Torna il nuovo elenco, o null se il giro non cambia niente.
export function unisciStaccate(prima, tieni, ora) {
  const v = { ...ora };
  let cambia = false;
  for (const a of Object.keys(prima)) if (!(a in tieni) && a in v) { delete v[a]; cambia = true; }
  for (const [a, x] of Object.entries(tieni)) if (!(a in prima)) { v[a] = x; cambia = true; }
  return cambia ? v : null;
}


// Lo stacco delle schede ferme (F3.2 di #5587, deciso il 14/11/2026): un claude attach aperto
// impedisce al servizio di Claude di ritirare la sessione dopo un'ora ferma, e la sessione tiene 350-600 MB.
// Una scheda che aggancia una sessione ferma da STACCA_DOPO_MS si stacca con Ctrl+Z di claude attach: esce
// pulito, spegne i modi del terminale e la bozza resta nella sessione. La scheda resta con la shell, e il
// clic sulla riga o sulla scheda rilancia l'aggancio. `schede`: { indirizzo: sessione } di schedeAgganciate.
// `opz`: { davanti: l'indirizzo in primo piano, che chi guarda sta usando; visti: Set dei terminali in un
// pannello, perché un terminale fuori dalle schede (un Terminale col lanciatore) non è una scheda;
// no: Set di indirizzi da non riprovare; guardate: { indirizzo: ms } dell'ultima volta in primo piano }.
// Torna [{ indirizzo, s }], prima la più vecchia.
// Una scheda guardata negli ultimi STACCA_DOPO_MS non si stacca (27/11/2026): guardare non tocca
// l'interazione della sessione, e la scheda riagganciata al clic si staccava di nuovo al minuto dopo
// l'uscita dal primo piano. Il 27/11 su un portatile una sessione di un'altra macchina si è staccata 8 volte in 3 ore.
export const STACCA_DOPO_MS = 45 * 60000;
// Una scheda guardata dalla finestra di un'altra macchina vale come guardata qui (11/12/2026): la finestra del
// Mac staccava la scheda che la persona leggeva da un'altra macchina 18-37 secondi dopo ogni apertura, e il
// riaggancio ristampava la conversazione. Ogni finestra scrive sul terminale, nel suo core, l'etichetta
// arturo.guardata con l'ora, al più ogni GUARDATA_OGNI_MS.
export const GUARDATA = "arturo.guardata";
export const GUARDATA_OGNI_MS = 60000;
// Le ore guardate per indirizzo: quelle di questa finestra e quelle scritte sui terminali, la più recente.
// Un'ora nel futuro (l'orologio di un'altra macchina avanti) vale adesso.
export function guardateDaTutti(guardate, terminali, adesso) {
  const out = { ...(guardate ?? {}) };
  for (const t of terminali ?? []) {
    const v = Number(t?.labels?.[GUARDATA]);
    if (Number.isFinite(v) && v > 0) out[t.address] = Math.max(out[t.address] ?? 0, Math.min(v, adesso));
  }
  return out;
}
export function daStaccare(schede, sessioni, adesso, opz = {}) {
  const soglia = adesso - STACCA_DOPO_MS;
  const l = sessioni ?? [];
  const out = [];
  for (const [indirizzo, c] of Object.entries(schede ?? {})) {
    if (!c || indirizzo === opz.davanti || opz.no?.has(indirizzo) || (opz.visti && !opz.visti.has(indirizzo))) continue;
    if ((opz.guardate?.[indirizzo] ?? 0) > soglia) continue;
    // macchina e id insieme: dopo uno spostamento lo stesso id c'è su due macchine (#5634)
    const s = l.find((x) => x.id === c.id && x.host === c.host);
    if (!s || s.tipo !== "background" || s.vecchia || chiusa(s) || s.stato !== "ferma" || s.aspetta || lavoroInCorso(s.coda)) continue;
    const t = interazione(s);
    if (t > 0 && t <= soglia) out.push({ indirizzo, s, t });
  }
  return out.sort((a, b) => a.t - b.t).map(({ indirizzo, s }) => ({ indirizzo, s }));
}

// L'argv di un terminale è una shell semplice (zsh, bash, sh, fish, anche "-zsh" di login) senza un comando
// di Claude: dopo un riavvio del core (#7228, 4/12/2026) hc 0.1.23 rimette la shell e riscrive anche l'argv
// del terminale (["/bin/zsh", "-l"]). L'argv di nascita della scheda resta claude attach, anche dentro sh -c.
export function shellSemplice(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (!a.length || !/(^|\/)-?(zsh|bash|sh|fish)$/.test(a[0])) return false;
  return !a.some((x) => /claude|attach/.test(x));
}
// La shell in primo piano `f` del terminale nato con `argv` e `pid` è nuda: è la shell del terminale (stesso
// pid), e non ha più l'argv di nascita oppure il core l'ha rimessa al riavvio (shellSemplice). La usano
// forseNuda e nuda() di terminali.js.
export const shellNuda = (argv, pid, f) => Boolean(f) && f.pid === pid && (JSON.stringify(f.argv) !== JSON.stringify(argv) || shellSemplice(argv));

// Il terminale `t` di terminals() forse ha la shell nuda (nuda() di terminali.js, senza processi): la shell in
// primo piano non ha più l'argv di nascita, o è la shell rimessa dal core (shellNuda). Su Windows il primo
// piano resta pwsh: lì forse sempre, e decide nuda() dallo schermo.
export function forseNuda(t) {
  if (!t || (t.state ?? "live") !== "live") return false;
  if (shellPowerShell(t.argv?.[0])) return true;
  return shellNuda(t.argv, t.pid, t.foreground);
}

// Le schede rimaste con la shell dopo un riavvio del core (#6475, 25/11/2026): hc server stop parcheggia le
// schede, e al riavvio il core mette una shell al posto di claude attach, nella stessa scheda con la sua
// etichetta. Il 23/11 su un portatile la sessione di un progetto era viva e la sua scheda è rimasta vuota.
// `schede`: { indirizzo: sessione } di schedeAgganciate. `opz`: { terminali: terminals() di Herdr; davanti:
// la scheda in primo piano, dove la persona forse scrive nella shell; visti: Set dei terminali in un
// pannello; staccate: arturo.volta.staccate, nude apposta; no: Set di indirizzi già rilanciati; occupate:
// Set di chiavi di sessioni con un gesto in corso (apri, sposta, congedo) }. Torna [{ indirizzo, s, come }]:
// "rilancia" rilancia l'aggancio dietro; "staccata" per una sessione che lo stacco staccherebbe (ferma da
// STACCA_DOPO_MS) o che il servizio ha già ritirato: la si segna fra le staccate e l'aggancio riparte
// quando la scheda torna in primo piano, senza risvegliarla prima. Al più opz.max (RIAGGANCIO_MAX) per giro.
export const RIAGGANCIO_MAX = 4;
export function daRiagganciare(schede, sessioni, adesso, opz = {}) {
  const max = opz.max ?? RIAGGANCIO_MAX;
  const l = sessioni ?? [];
  const terminali = new Map((opz.terminali ?? []).map((t) => [t.address, t]));
  const soglia = adesso - STACCA_DOPO_MS;
  const out = [], viste = new Set();
  for (const [indirizzo, c] of Object.entries(schede ?? {})) {
    if (!c || indirizzo === opz.davanti || opz.staccate?.[indirizzo] || opz.no?.has(indirizzo) || (opz.visti && !opz.visti.has(indirizzo))) continue;
    if (!forseNuda(terminali.get(indirizzo))) continue;
    // macchina e id insieme, come daStaccare (#5634)
    const s = l.find((x) => x.host === c.host && x.id === c.id);
    // una macchina che non risponde (vecchia) o una sessione in errore: il clic sulla riga, non il giro
    if (!s || s.tipo !== "background" || s.vecchia || chiusa(s) || s.stato === "errore" || !Array.isArray(s.attach) || !s.attach.length) continue;
    if (opz.occupate?.has(chiave(s)) || viste.has(chiave(s))) continue;
    viste.add(chiave(s));
    const t = interazione(s);
    const ferma = s.dorme || (s.stato === "ferma" && !s.aspetta && !lavoroInCorso(s.coda) && t > 0 && t <= soglia);
    out.push({ indirizzo, s, come: ferma ? "staccata" : "rilancia" });
    if (out.length >= max) break;
  }
  return out;
}

// I candidati di daRiagganciare da guardare con nuda() di terminali.js, al più `max` per giro (12/12/2026). Su
// Windows forseNuda dice sì a ogni scheda con PowerShell: col tetto dentro daRiagganciare il giro guardava
// sempre le stesse prime 4 schede vive, e una scheda nuda dalla quinta in poi non si riagganciava mai. Qui
// passano prima le schede guardate da più tempo (`provate`: Map indirizzo -> ora dell'ultimo sguardo): in
// pochi giri le guarda tutte, con le stesse chiamate a hc di prima. Torna i candidati davvero nudi.
export async function primeNude(candidati, nuda, provate, adesso, max = RIAGGANCIO_MAX) {
  const l = [...candidati].sort((a, b) => (provate.get(a.indirizzo) ?? 0) - (provate.get(b.indirizzo) ?? 0));
  const out = [];
  for (const x of l.slice(0, max)) {
    provate.set(x.indirizzo, adesso);
    if (await nuda(x.indirizzo)) out.push(x);
  }
  return out;
}

// Le schede rimaste con la sola shell dopo la fine della loro sessione (#7482, 11/12/2026: "se chiudo l'ultima
// sessione di uno spazio deve chiudersi anche lo spazio"). Con /exit, claude stop o un congedo fatto altrove
// claude attach esce ("Session a1 has exited.") e nella scheda resta la shell: la scheda teneva vivo lo spazio.
// Una scheda nuda, in un pannello, con l'etichetta di una sessione finita: la riga è chiusa, oppure la macchina
// risponde e la riga non c'è. Una sessione viva, addormentata, in errore o staccata non è finita. `prima`:
// { indirizzo: { da, perche } } del giro di prima; si chiude solo se la sessione resta finita per FINITA_MS
// (chiusa) o ASSENTE_MS (senza riga: una lettura può perderla). `opz`: { terminali, visti, occupate (chiavi con
// un gesto in corso), miei: indirizzi che questa finestra può chiudere }. Torna { chiudi: [indirizzo], viste }.
export const FINITA_MS = 10000, ASSENTE_MS = 90000;
export function daChiudereVuote(dati, prima, adesso, opz = {}) {
  const chiudi = [], viste = {};
  if (!dati) return { chiudi, viste };
  const l = dati.sessioni ?? [];
  const muti = mute(dati);
  const note = new Set((dati.macchine ?? []).map((m) => m?.host));
  const dentro = occupanti(l);
  for (const t of opz.terminali ?? []) {
    const a = t?.address;
    const k = etichettaVista(t);
    if (!k || !String(k).includes(":") || !opz.visti?.has(a) || !opz.miei?.has(a) || dentro[a] || opz.occupate?.has(k) || !forseNuda(t)) continue;
    const s = l.find((x) => chiave(x) === k);
    const host = String(k).slice(0, String(k).indexOf(":"));
    if (s ? !chiusa(s) : muti[host] || !note.has(host)) continue;
    const perche = s ? "chiusa" : "assente";
    const v = prima?.[a];
    const da = v?.perche === perche && v.k === k ? v.da : adesso;
    viste[a] = { da, perche, k };
    if (adesso - da >= (s ? FINITA_MS : ASSENTE_MS)) chiudi.push(a);
  }
  return { chiudi, viste };
}
// Claude Code scrive l'uscita in due forme: "Session a1 has exited." e, dalla 2.1.352, anche "Session a1 has exited —
// run `claude attach a1` to resume it." (#7650, 18/12/2026).
// Nella shell rimasta nessuno ha scritto: dopo l'uscita della sessione c'è solo il prompt (al più la riga di
// ssh e un prompt su due righe), o nient'altro che il prompt. Chi usa quella shell la tiene.
export function shellIntatta(schermo) {
  const righe = String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").split(/\r?\n/).filter((r) => r.trim());
  const i = righe.reduce((u, r, j) => (/^\s*Session [\w-]+ has exited(?:\.|\s+[—–-])/.test(r) ? j : u), -1);
  const dopo = righe.slice(i + 1).filter((r) => !/^\s*Connection to \S+ closed\./.test(r));
  return dopo.length >= 1 && dopo.length <= (i >= 0 ? 2 : 1) && /[%$#>❯]\s*$/.test(dopo[dopo.length - 1]);
}

// La scheda in primo piano dopo un riavvio della sua sessione (#7650, 18/12/2026): claude attach esce ("Session a1
// has exited.") e la sessione continua in un processo nuovo. daRiagganciare lascia stare quella scheda, perché lì
// la persona forse scrive nella shell. Vero solo se l'uscita è di quella sessione e dopo c'è solo il prompt.
export function uscitaIntatta(schermo, id) {
  const uscite = [...String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").matchAll(/^\s*Session ([\w-]+) has exited(?:\.|\s+[—–-])/gm)];
  return uscite.length > 0 && uscite[uscite.length - 1][1] === id && shellIntatta(schermo);
}

// Il passo del riaggancio davanti. `n`: { a, vista, fatta } della scheda in primo piano, `lettaDa` quando è partita
// l'ultima lettura buona dell'elenco. "guarda": la shell non è ancora stata vista. "aspetta": l'elenco è di prima
// dell'uscita, e dice viva anche una sessione appena chiusa dalla persona: un aggancio la sveglierebbe.
// "rilancia": una lettura partita dopo l'uscita. "fatta": già rilanciata, non si riprova finché Claude non torna.
export function passoDavanti(n, lettaDa) {
  if (n?.fatta) return "fatta";
  if (!n?.vista) return "guarda";
  return (lettaDa ?? 0) > n.vista ? "rilancia" : "aspetta";
}

// La scheda che va nello spazio del suo progetto (14/11/2026: "il progetto associato alle sessioni
// non viene aggiornato in tempo reale"). aggancia() di aperture.js sceglie lo spazio solo quando apre la scheda:
// se il progetto arriva dopo (un file scritto, il progetto dedotto dal contenuto), la scheda restava in
// "Senza progetto" o nello spazio di prima. `voci`: [{ indirizzo, s, spazio: { nome, libero } }], una per
// scheda che aggancia una sessione. `prima`: { chiave: { progetto, letto } } del giro di prima, `letto`
// quello dell'elenco di adesso. Una scheda si sposta solo se il progetto è lo stesso in due letture
// diverse dell'elenco, è un progetto noto, la scheda non è quella in primo piano (dove la persona
// scrive) e quello spostamento non è già stato fatto (`fatti`: "chiave|progetto"). Un progetto vuoto
// non sposta mai: una lettura che lo perde per un attimo non deve svuotare lo spazio. Al più una
// scheda per giro. Torna { sposta: [{ indirizzo, s, progetto }], visti } con `visti` da ridare come `prima`.
export function daAllineare(voci, opz = {}) {
  const prima = opz.prima ?? {}, letto = opz.letto ?? "", fatti = opz.fatti ?? new Set();
  const sposta = [], visti = {};
  for (const { indirizzo, s, spazio, visibile } of voci ?? []) {
    if (!s?.id || s.vecchia || s.tipo !== "background" || !Array.isArray(s.attach)) continue;
    const p = String(s.progetto ?? "").trim();
    if (!p) continue;
    const k = chiave(s), v = prima[k];
    const uguale = Boolean(v) && v.progetto === p;
    visti[k] = uguale ? v : { progetto: p, letto };
    if (!uguale || v.letto === letto || indirizzo === opz.davanti || !spazio || !progettoApribile(p)) continue;
    // lo spostamento chiude e riapre la scheda (Herdr non sposta una scheda fra spazi): il 4/12 è successo
    // 9 volte, e da fuori sembrava una disconnessione (#7228, difetto 3). Si sposta solo una sessione ferma,
    // che non aspetta la persona, con la scheda fuori vista: le altre aspettano un giro dopo.
    if (s.stato === "lavora" || s.aspetta || visibile) continue;
    const kp = chiaveProgetto(p);
    if (!spazio.libero && chiaveProgetto(spazio.nome) === kp) continue;
    if (fatti.has(`${k}|${kp}`)) continue;
    sposta.push({ indirizzo, s, progetto: p });
  }
  return { sposta: sposta.slice(0, 1), visti };
}

// Il nome della scheda dopo /inizio o una rotazione (#5547, 20/11/2026). La scheda prende il nome una
// volta sola, quando aggancia() la apre: poi la colonna dice il titolo nuovo e la scheda quello vecchio.
// Lo spostamento di daAllineare la riapre col titolo di adesso; qui la scheda che resta nel suo spazio.
// Volta rinomina la scheda col titolo scritto della sessione (s.titolo, stesso in due letture) in due casi:
// - il nome è un segnaposto della nascita ("/inizio arturo", "Richiesta su studio", "Sessione a1", lo
//   slug del progetto) o nessuno l'ha nominata;
// - la sessione ha cambiato sessionId (/clear, rotazione) e il nome è uno che Volta le ha già dato.
// Un titolo che cambia a metà lavoro (il modello lo rifà ogni tanto) non rinomina: la scheda resta sul
// compito. Un nome che la persona ha dato alla scheda non è mai fra quelli di Volta, e resta. Solo le
// schede di un riquadro, come rinominaSchede di terminali.js. `voci`: [{ indirizzo, s, scheda: { id, nome,
// named, panes } }]; `opz.salta`: gli indirizzi che daAllineare riapre in questo giro; `opz.ora`: adesso, in ms.
// Torna { rinomina: [{ indirizzo, tab, nome, s }], visti }: `visti` è il `prima` del giro dopo.
// Il nome dato (#6339, 21/11/2026): l'ultimo nome che Volta ha dato alla scheda sta in `dato`, fuori dalla
// finestra di NOMI_VISTI titoli, che dopo sette titoli rifatti dal modello lo perdeva (circa 70 minuti).
// `visti` va su disco (nomi-schede.json, salvaNomiSchede di dati.js) e si rilegge a ogni ricarica del mod:
// in memoria, un aggiornamento lo azzerava e la scheda restava col nome di prima per sempre. Una sessione
// che manca da un giro (elenco letto a metà, schede non ancora riagganciate dopo la ricarica) resta in
// `visti` per NOMI_TIENI_MS dall'ultima volta vista. `visto` si rinfresca una volta l'ora: il file si
// riscrive solo quando cambia qualcosa.
export const NOME_SCHEDA_MAX = 40;
const NOMI_VISTI = 8;
export const NOMI_TIENI_MS = 2 * 86400000;
const NOMI_VISTO_MS = 3600000;
const segnaposto = (nome, s) => /^(\/|Richiesta su |Sessione )/.test(nome) || (Boolean(s.progetto) && nome === String(s.progetto).trim());
export function daRinominare(voci, opz = {}) {
  const prima = opz.prima ?? {}, letto = opz.letto ?? "", salta = opz.salta ?? new Set(), ora = opz.ora ?? Date.now();
  const rinomina = [], visti = {};
  for (const { indirizzo, s, scheda } of voci ?? []) {
    if (!s?.id || s.vecchia) continue;
    const k = chiave(s), v = prima[k];
    const t = String(s.titolo ?? "").replace(/\s+/g, " ").trim().slice(0, NOME_SCHEDA_MAX);
    const sid = s.sessionId ?? "";
    const nomi = [...new Set([...(v?.nomi ?? []), titolo(s).slice(0, NOME_SCHEDA_MAX)])].slice(-NOMI_VISTI);
    const fermo = Boolean(v) && v.titolo === t;
    const visto = Number.isFinite(v?.visto) && ora - v.visto < NOMI_VISTO_MS ? v.visto : ora;
    visti[k] = { titolo: t, letto: fermo ? v.letto : letto, sid0: v?.sid0 ?? sid, nomi, visto, ...(v?.dato ? { dato: v.dato } : {}) };
    if (!fermo || !t || v.letto === letto || !scheda?.id || salta.has(indirizzo)) continue;
    const nome = String(scheda.nome ?? "");
    // la scheda dice già il titolo: il giro è chiuso anche così, e un titolo dopo non rinomina
    if (nome === t) { visti[k].sid0 = sid; visti[k].dato = t; continue; }
    if (scheda.panes !== 1) continue;
    const giro = sid !== v.sid0 && (nomi.includes(nome) || nome === v.dato);
    if (!giro && !segnaposto(nome, s) && scheda.named !== false) continue;
    rinomina.push({ indirizzo, tab: scheda.id, nome: t, s });
    visti[k] = { ...visti[k], sid0: sid, dato: t, nomi: [...new Set([...nomi, t])].slice(-NOMI_VISTI) };
  }
  for (const [k, v] of Object.entries(prima)) {
    if (!(k in visti) && v && Number.isFinite(v.visto) && ora - v.visto < NOMI_TIENI_MS) visti[k] = v;
  }
  return { rinomina, visti };
}

// Il giro fra le sessioni (⌘↓ e ⌘↑, Ctrl+↓ e Ctrl+↑ su Windows), nell'ordine dell'elenco: le sessioni
// che hanno una scheda in questa finestra (`conScheda`, le chiavi), in ogni stato, e quelle in
// background senza scheda che lavorano o ti aspettano (fase attiva o stasi), che il tasto apre. Una
// ferma senza scheda resta fuori: l'hai chiusa, e il tasto la riaprirebbe (14/11/2026: "mi apre
// schede chiuse"). Alle 20:27 dello stesso giorno, con le sole schede, il tasto non arrivava a una
// sessione che lavorava ("non mi apre Eseguire S4") e saltava quelle di un'altra macchina che ti
// aspettavano. Un'interattiva entra solo con la scheda: in un terminale senza pannello (un hc run) il
// tasto non la mostra. Il giro prende le sessioni di ogni gruppo nell'ordine dell'elenco, piegato o no:
// un gruppo piegato ha solo righe `vecchia` di una macchina giù, che clic() lascia fuori (#6824, 28/11/2026;
// prima il giro rimetteva in fondo le righe nascoste di mostrate(), un ramo che dopo #6817 non cambiava
// niente). Le schede delle sessioni chiuse o di una macchina che non risponde le aggiunge schedeSpente().
// Una in background ferma su un errore che tocca alla persona (toccaATe) aspetta te come una in stasi, ed entra
// (#5979, 22/12/2026): la sua fase resta "attesa", e nel Direttore sta già in "Errori".
// `aperti` resta nella firma per chi lo passa già.
export function ordineGiro(lista, aperti = {}, conScheda = new Set()) {
  return (lista ?? []).flatMap((g) => g.sessioni)
    .filter((s) => conScheda.has(chiave(s)) || (s.tipo === "background" && (["attiva", "stasi"].includes(fase(s)) || toccaATe(s))))
    .filter((s) => ["aggancia", "mostra"].includes(clic(s).azione)).map(chiave);
}

// Le schede di questa finestra che mostrano una sessione chiusa o di una macchina che non risponde: nel
// giro vengono dopo le sessioni, nell'ordine dei pannelli, come "scheda:<indirizzo>", e il tasto le porta
// davanti senza riagganciare niente (14/11/2026: "non va su determinate schede"). Prima il giro
// le saltava: restavano aperte e non si raggiungevano coi tasti. `terminali`: quelli dei pannelli, in ordine.
// `uscita`: le sessioni che stanno uscendo (uscenti(), lo stesso filtro di visGiro): dopo ⌘W su una sessione
// di una macchina giù la sua scheda non rientra nel giro mentre il pannello sparisce.
export const SCHEDA = "scheda:";
export function schedeSpente(terminali, sessioni, uscita = {}) {
  const via = chiaviDi(uscita);
  const out = [];
  for (const t of terminali ?? []) {
    const s = sessioneDi(t, sessioni);
    if (s && (s.vecchia || chiusa(s)) && !via.has(chiave(s)) && !out.includes(SCHEDA + t.address)) out.push(SCHEDA + t.address);
  }
  return out;
}

// L'ordine vale per tutta una raffica di tasti. L'elenco non segue più il lavoro (colonna ferma, 27/11/2026),
// ma cambia lo stesso mentre giri: una sessione nasce, sparisce o perde la scheda. Dopo GIRO_MS senza tasti
// il giro riparte dall'elenco di adesso. `adesso` sono gli id del giro di adesso: una sessione sparita esce,
// una nuova entra al prossimo giro.
export const GIRO_MS = 8000;
export function statoGiro(prima, adesso, ora) {
  const tiene = prima && ora - prima.quando <= GIRO_MS;
  const ids = tiene ? prima.ids.filter((id) => adesso.includes(id)) : adesso;
  return { ids: ids.length ? ids : adesso, ultimo: tiene ? prima.ultimo ?? null : null, quando: ora };
}

// La sessione che l'elenco accende a sinistra (12/11/2026: "evidenziarmi su quale sto
// lavorando"). Dentro una raffica di ⌘↓ e ⌘↑ è l'ultima chiesta col giro, perché la scheda ci mette
// qualche secondo ad aprirsi; fuori dalla raffica è quella della scheda in primo piano. Chiavi (chiave()),
// null se nessuna. Il giro può stare su una scheda spenta ("scheda:<indirizzo>", schedeSpente): lì si accende
// la riga della sessione che quella scheda mostra, cercata fra `terminali` e `sessioni`, o la scheda davanti.
export function corrente(giroSt, idScheda, ora, terminali = [], sessioni = []) {
  const u = giroSt?.ultimo && ora - giroSt.quando <= GIRO_MS ? giroSt.ultimo : null;
  if (!u) return idScheda ?? null;
  if (!u.startsWith(SCHEDA)) return u;
  const a = u.slice(SCHEDA.length);
  const s = sessioneDi((terminali ?? []).find((t) => t?.address === a) ?? { address: a }, sessioni);
  return s ? chiave(s) : idScheda ?? null;
}

// La sessione che una scheda mostra, anche quando la scheda sta in uno spazio di un'altra macchina
// (indirizzo "altra/t13"): là Claude gira nel terminale t13 della macchina "altra", che la sonda di quella
// macchina scrive nel campo terminale. Chi gira nel terminale vince sull'etichetta, come in occupanti:
// una scheda nata per una sessione può ospitarne dopo un'altra. Poi vale sessioneDi.
export function sessioneDavanti(terminale, sessioni) {
  if (!terminale) return null;
  const [m, t] = String(terminale.address ?? "").split("/");
  const li = t ? (sessioni ?? []).find((s) => s.host === m && s.terminale === t && s.tipo !== "background") : null;
  return li ?? sessioneDi(terminale, sessioni);
}

// La sessione dopo (verso 1) o prima (verso -1) di `corrente`, in tondo. Senza corrente, o con una
// corrente fuori dal giro: la prima andando avanti, l'ultima andando indietro. null a giro vuoto.
export function passoGiro(ids, corrente, verso) {
  if (!ids?.length) return null;
  const i = ids.indexOf(corrente);
  if (i < 0) return verso < 0 ? ids[ids.length - 1] : ids[0];
  return ids[(i + (verso < 0 ? -1 : 1) + ids.length) % ids.length];
}

// I terminali dove gira adesso una sessione interattiva (la sonda lo legge dal
// processo, campo terminale): { indirizzo: sessione }. Vincono su etichetta e argv. Una scheda nata per
// agganciare una sessione può ospitare dopo un'altra sessione, avviata a mano nella sua shell: allora
// mostra quella, col suo progetto e la sua macchina (12/11/2026, Porto Ombra al posto di Volta).
// Dal 26/12/2026 (#7885) anche quelli di un'altra macchina, con l'indirizzo intero ("altra/t13"): la testata li conosceva
// già (sessioneDavanti) e ⌘W no, così chiudeva la scheda di una sessione e mandava in congedo quella di prima.
export function occupanti(sessioni) {
  const out = {};
  for (const s of sessioni ?? []) if (s?.terminale && s.tipo !== "background" && (s.questa || s.host)) out[s.questa ? s.terminale : `${s.host}/${s.terminale}`] = s;
  return out;
}

// La sessione che una scheda mostra: quella che ci gira (occupanti), poi l'etichetta di Herdr (hc label
// arturo.sessione), poi l'argv dell'aggancio. null se la scheda non è di una sessione.
export function sessioneDi(terminale, sessioni) {
  if (!terminale) return null;
  const l = sessioni ?? [];
  const e = etichettaVista(terminale);
  // la stessa scheda con lo stesso elenco dà la stessa sessione (#6711): davanti() la chiede ogni secondo.
  // Occupanti e doppi una volta per elenco (#7134): prima scorrevano l'elenco a ogni chiamata.
  let memo = MEMO_SCHEDE.get(l);
  if (!memo || memo.n !== l.length) { memo = { n: l.length, m: new Map(), occ: occupanti(l), d: null }; if (l.length) MEMO_SCHEDE.set(l, memo); }
  const occ = memo.occ[terminale.address];
  if (occ) return occ;
  const k = `${terminale.address}\u0001${e ?? ""}\u0001${Array.isArray(terminale.argv) ? terminale.argv.join("\u0000") : ""}`;
  if (memo.m.has(k)) return memo.m.get(k);
  const d = (memo.d ??= doppi(l));
  const r = l.find((s) => etichettaDice(e, s, d.has(s.id)) === true)
    ?? l.find((s) => etichettaDice(e, s, d.has(s.id)) === null && agganciataDa(terminale.argv, s, terminale.address)) ?? null;
  if (memo.m.size > 200) memo.m.clear();
  memo.m.set(k, r);
  return r;
}
// Il ricordo di sessioneDi per elenco: dati.js rilegge sessioni.json in un array nuovo, e il ricordo vecchio
// se ne va con lui. La lunghezza nella voce copre un elenco allungato sul posto.
const MEMO_SCHEDE = new WeakMap();

// La scheda che riceve il todo di Lavoraci (#5485, 19/11/2026). Lo spazio prende il nome del progetto, ma
// una sua scheda può ospitare una sessione di un altro progetto: un todo di Porto Ombra finiva nella
// sessione che lavorava su Volta. `schede`: le schede di Claude dello spazio, in ordine di preferenza,
// ognuna con `terminale` (di terminals()). Torna la prima la cui sessione (sessioneDi) ha la chiave di
// `nome`, o null: una sessione di un altro progetto, o senza progetto, non riceve il todo.
export function schedaDelProgetto(schede, nome, sessioni, noti = NOTI) {
  const k = progettoDi(nome, noti).chiave;
  if (!k) return null;
  return (schede ?? []).find((x) => {
    const s = sessioneDi(x?.terminale, sessioni);
    return Boolean(s?.progetto) && progettoDi(s.progetto, noti).chiave === k;
  }) ?? null;
}

// Le schede nel core della macchina della sessione (#5802, 16/11/2026). Una sessione di un'altra macchina
// si apriva in una scheda di qui con ssh -t <macchina> claude attach: a portatile chiuso la scheda spariva,
// e il telefono, che parla col core di quella macchina, non vedeva la sessione. Ora la scheda nasce in uno
// spazio di quella macchina e aggancia in locale. Da qui il suo indirizzo è "<macchina>/tNN".
// La macchina di un indirizzo di Herdr: "studio/t21" dà "studio", un indirizzo di qui dà null.
export function macchinaIndirizzo(a) {
  const s = String(a ?? "");
  const i = s.indexOf("/");
  return i > 0 ? s.slice(0, i) : null;
}
// L'etichetta come la legge questa macchina. Sul core di un'altra macchina l'etichetta è scritta con le
// chiavi di là: "qui:<id>" (la chiave che quella macchina dà alle sue sessioni), così la finestra di là
// riconosce la scheda come sua. Da qui vale "<macchina>:<id>". Il solo id di prima vale per la sua macchina.
export function etichettaVista(t) {
  const v = t?.labels?.[ETICHETTA];
  const m = macchinaIndirizzo(t?.address);
  if (!v || !m) return v;
  const x = String(v);
  if (x.startsWith("qui:")) return `${m}:${x.slice(4)}`;
  return x.includes(":") ? x : `${m}:${x}`;
}
// L'aggancio sul core della macchina della sessione: dall'argv della sonda (ssh, -t, opzioni, target,
// claude, attach, id) resta claude attach <id>. null se l'argv non passa da ssh o non finisce con attach.
export function attachLocale(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (a.length < 4 || !/(^|[\\/])ssh(\.exe)?$/i.test(a[0]) || a[1] !== "-t") return null;
  let j = 2;
  while (j < a.length && a[j].startsWith("-")) j += a[j].length === 2 && OPZIONI_CON_VALORE.has(a[j][1]) ? 2 : 1;
  const resto = a.slice(j + 1);
  return resto.length === 3 && resto[1] === "attach" && resto[2] ? resto : null;
}
// L'argv aggancia `s` dal terminale `indirizzo`: un terminale di un'altra macchina aggancia in locale, e
// vale solo per una sessione di quella macchina; uno di qui come sempre (agganciata).
export function agganciataDa(argv, s, indirizzo) {
  const m = macchinaIndirizzo(indirizzo);
  if (!m) return agganciata(argv, s);
  const loc = (s?.host ?? "qui") === m ? attachLocale(s.attach) : null;
  return Boolean(loc) && agganciata(argv, { ...s, attach: loc });
}
// Chi ha aperto la scheda: la finestra di quella macchina la guarda, la stacca e la manda in congedo
// quando sparisce. Lo dice l'argv di nascita, che il core tiene: env VOLTA_DA=<macchina> davanti a
// claude attach. Un'etichetta arriverebbe dopo la nascita, e nel frattempo la finestra della macchina
// della sessione la prenderebbe per sua e la manderebbe in congedo quando cambia padrone.
export const SEGNO_DA = "VOLTA_DA=";
export function daDi(argv) {
  for (const a of Array.isArray(argv) ? argv : []) if (typeof a === "string" && a.startsWith(SEGNO_DA)) return a.slice(SEGNO_DA.length) || null;
  return null;
}
// Il segno `d` col nome canonico della macchina (#6416, 26/11/2026). `macchine`: l'elenco di shared
// arturo.volta.macchine, dove una voce porta `alias` (minuscoli, da data/macchine.json) quando la macchina ha un
// nome canonico. Una scheda firmata col nome di prima (il nome del computer) vale per la macchina canonica.
// Un segno che nessuna voce conosce resta com'è.
export function segnoCanonico(d, macchine) {
  if (!d) return d;
  const b = String(d).toLowerCase();
  const m = (Array.isArray(macchine) ? macchine : []).find((x) => x?.macchina && Array.isArray(x.alias) && x.alias.includes(b));
  return m ? m.macchina : d;
}
// La scheda è di questa finestra (`io`: il nome di questa macchina, ioQui di terminali.js): una scheda di qui
// senza segno, come prima del 16/11/2026, o col segno di qui; una scheda di un'altra macchina solo col segno di qui.
// `macchine` legge anche i segni col nome di prima (segnoCanonico).
export function mia(t, io, macchine) {
  const d = segnoCanonico(daDi(t?.argv), macchine);
  return macchinaIndirizzo(t?.address) ? Boolean(io) && d === io : !d || d === io;
}
// L'argv della scheda nel core della macchina della sessione: env col segno di chi la apre, poi claude
// attach in locale. null quando la scheda resta qui con ssh: senza il nome di questa macchina, senza un
// aggancio ssh, o con una macchina Windows (lì env non c'è, e la scheda ha PowerShell).
export function argvRemoto(argv, io) {
  const loc = attachLocale(argv);
  if (!io || !loc || percorsoWindows(loc[0])) return null;
  return ["/usr/bin/env", SEGNO_DA + io, ...argvConStato(loc)];
}

// Lo stato iniziale della scheda (#5587, 25/11/2026). L'hook herdr-stato di Arturo scrive lo stato di una
// sessione in background in ~/.cache/herdr-stato/<id> e sul tty dei claude attach, ma solo quando cambia:
// una scheda aperta adesso resterebbe senza stato fino al cambio dopo. Una shell lancia un processo staccato
// e poi diventa claude attach (exec, stesso PID). Il processo staccato aspetta ~300 ms, poi che attach sia
// fermo (tempo CPU invariato per ~200 ms, al massimo ~3 s), rilegge il file e scrive l'OSC 7501 su /dev/tty.
// Scrive solo se attach è ancora vivo: un aggancio fallito non lascia nella scheda uno stato vecchio, e Claude
// non risulta davanti prima di esserci. Doppio fork: il processo non resta figlio di attach (niente zombie),
// e con stdin e stdout su /dev/null non tiene aperto il pty. "attach" e l'id restano parole a sé dell'argv:
// agganciata, idAggancio, programmaClaude e il microfono riconoscono la scheda come prima. Solo per claude
// attach <id> in locale: un aggancio via ssh mostra un'altra macchina, dove il file sta di là, e Windows non
// ha /bin/sh. Senza file, o con un valore strano, non scrive niente. VOLTA_STATO_TTY sposta la scrittura su
// un file (solo il banco).
export const SCRIPT_STATO = "p=$$; f=\"$HOME/.cache/herdr-stato/$2\"; " +
  "( ( sleep 0.3 2>/dev/null || sleep 1; " +
  "vivo() { kill -0 $p 2>/dev/null; }; cpu() { if [ -r /proc/$p/stat ]; then sed 's/^.*) //' /proc/$p/stat | awk '{ print $12 + $13 }'; else ps -o time= -p $p | tr -d ' '; fi; }; " +
  "c=; n=0; i=0; " +
  "while [ $i -lt 30 ]; do vivo || exit 0; d=$(cpu); " +
  "if [ -n \"$d\" ] && [ \"$d\" = \"$c\" ]; then n=$((n + 1)); [ $n -ge 2 ] && break; else n=0; c=$d; fi; " +
  "sleep 0.1 2>/dev/null || break; i=$((i + 1)); done; " +
  "vivo || exit 0; s=$(cat \"$f\" 2>/dev/null); " +
  "case \"$s\" in idle|working|blocked|done|error) printf '\\033]7501;state=%s:app=claude-code\\033\\\\' \"$s\" >> \"${VOLTA_STATO_TTY:-/dev/tty}\" ;; esac " +
  ") </dev/null >/dev/null 2>&1 & ); " +
  "exec \"$0\" \"$@\"";
export function argvConStato(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (a.length !== 3 || a[1] !== "attach" || !/^[\w-]+$/.test(a[2]) || percorsoWindows(a[0]) || /(^|[\\/])ssh(\.exe)?$/i.test(a[0])) return a;
  return ["/bin/sh", "-c", SCRIPT_STATO, ...a];
}

// L'etichetta di Herdr sul terminale che aggancia una sessione (hc label): dal 14/11/2026 la chiave
// macchina:id (#5634). Cosa dice su `s`: true è sua, false è di un'altra sessione, null non lo dice. Non lo
// dice una scheda senza etichetta, e un'etichetta di prima col solo id quando l'id sta su due macchine
// (`ambiguo`): lì decide l'argv. Un'etichetta vecchia con un id che una macchina sola ha vale ancora: le
// schede aperte prima restano riconosciute. Il nome dell'etichetta sta solo qui (#5644): lo usano aperture.js, che la
// scrive, ed etichettaVista.
export const ETICHETTA = "arturo.sessione";
export function etichettaDice(valore, s, ambiguo = false) {
  if (!valore || !s?.id) return null;
  const v = String(valore);
  if (v.includes(":")) return v === chiave(s);
  if (v !== s.id) return false;
  return ambiguo ? null : true;
}
// Il terminale `t` mostra la sessione `s`: per etichetta, poi per argv.
export const suaScheda = (t, s, ambiguo = false) => {
  const e = etichettaDice(etichettaVista(t), s, ambiguo);
  return e ?? agganciataDa(t?.argv, s, t?.address);
};

// La chiave che riconosce una sessione già agganciata in una scheda: l'id corto nell'argv, come
// parola a sé oppure dentro un comando di shell: "sh -c 'while :; do ssh … claude attach <id>; …'"
// delle schede aperte da altre strade, "pwsh -Command & '…claude.exe' 'attach' '<id>'" su Windows.
// Senza, il clic apre un secondo aggancio della stessa sessione e le due schede si contendono la
// larghezza del terminale.
// Dal 14/11/2026 (#5634) conta anche la macchina: l'argv aggancia `s` solo se raggiunge con ssh la stessa
// macchina del suo aggancio (campo attach), o se nessuno dei due passa da ssh. Dopo Sposta su lo stesso id
// c'è su due macchine: "claude attach a1" è la copia di qui, "ssh -t studio … attach a1" quella di studio.
// Le espressioni stanno in RE_DENTRO, una per id (#6711): prima nasceva una RegExp per ogni parola
// dell'argv, per ogni sessione, a ogni giro. Una parola senza l'id non la prova nemmeno.
const RE_DENTRO = new Map();
const dentro = (a, id) => {
  if (typeof a !== "string") return false;
  const p = id.replace(/[^\w-]/g, "");
  if (!a.includes(p)) return false;
  let re = RE_DENTRO.get(p);
  if (!re) {
    if (RE_DENTRO.size > 500) RE_DENTRO.clear();
    re = new RegExp(`\\battach['"]?\\s+['"]?${p}\\b`);
    RE_DENTRO.set(p, re);
  }
  return re.test(a);
};
export const agganciata = (argv, s) => Array.isArray(argv) && !!s?.id &&
  ((argv.includes("attach") && argv.includes(s.id)) || argv.some((a) => dentro(a, s.id))) && stessoPosto(argv, s);

// La macchina che un argv raggiunge con ssh: il primo argomento di ssh che non è un'opzione, senza
// "utente@", in minuscolo. null se l'argv non passa da ssh. Vale anche dentro la riga di una shell
// (sh -c "while :; do ssh … attach <id>; …", pwsh -Command "& '…ssh.exe' '-t' 'studio' …").
const OPZIONI_CON_VALORE = new Set("bBcDEeFIiJLlmOoPpQRSWw");
// sshDi ricorda l'esito per argv (#6711): lo stesso attach di una sessione torna a ogni giro.
const MEMO_SSH = new Map();
export function sshDi(argv) {
  if (!Array.isArray(argv)) return null;
  const k = argv.map((a) => String(a ?? "")).join("\u0000");
  if (MEMO_SSH.has(k)) return MEMO_SSH.get(k);
  const r = sshCalcola(argv);
  if (MEMO_SSH.size > 500) MEMO_SSH.clear();
  MEMO_SSH.set(k, r);
  return r;
}
function sshCalcola(argv) {
  const p = argv.flatMap((a) => (/\s/.test(String(a ?? "")) ? String(a).split(/[\s;&|()]+/) : [String(a ?? "")]))
    .map((x) => x.replace(/^['"]+|['"]+$/g, "")).filter(Boolean);
  const i = p.findIndex((x) => /(^|[\\/])ssh(\.exe)?$/i.test(x));
  if (i < 0) return null;
  for (let j = i + 1; j < p.length; j++) {
    const x = p[j];
    if (x.startsWith("-")) { if (x.length === 2 && OPZIONI_CON_VALORE.has(x[1])) j++; continue; }
    return x.replace(/^[^@]*@/, "").toLowerCase();
  }
  return null;
}
// L'argv raggiunge la macchina di `s`. Una riga senza argv d'aggancio (un'interattiva) non lo dice: vale.
export const stessoPosto = (argv, s) => !Array.isArray(s?.attach) || !s.attach.length || sshDi(argv) === sshDi(s.attach);

// L'id della sessione che l'argv di una scheda aggancia, nelle stesse due forme: "attach" come parola a
// sé (Mac, Linux) o dentro la riga di una shell, come pwsh -Command "& '…' 'attach' '<id>'" su Windows.
// Senza la seconda forma, su Windows la testata, il pannello Da fare e Lavoraci non vedevano mai la
// sessione agganciata (12/11/2026). "" se l'argv non aggancia niente.
export function idAggancio(argv) {
  if (!Array.isArray(argv)) return "";
  const i = argv.indexOf("attach");
  if (i >= 0) return String(argv[i + 1] ?? "");
  for (const a of argv) {
    const m = typeof a === "string" && a.match(/\battach['"]?\s+['"]?([\w-]{4,})/);
    if (m) return m[1];
  }
  return "";
}

// L'argv con cui la scheda lancia l'aggancio. Per ssh aggiunge un tetto alla connessione e il battito:
// senza, una macchina spenta tiene la scheda vuota per più di un minuto, e dopo il sonno del portatile
// la scheda resta ferma su una connessione morta, che il clic riporta davanti com'è. Col battito ssh
// esce entro 45 secondi, la scheda resta con la shell e il clic dopo rilancia l'aggancio.
// L'argv dell'elenco (campo attach) resta quello della sonda: lo leggono microfono.js e i confronti.
export const OPZIONI_SSH = ["-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3"];
export function argvScheda(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  if (a.length < 3 || !/(^|[\\/])ssh(\.exe)?$/.test(a[0]) || a[1] !== "-t" || a.includes("ServerAliveInterval=15")) return a;
  return [a[0], "-t", ...OPZIONI_SSH, ...a.slice(2)];
}

// Windows. Un programma con un percorso di Windows (C:\... o C:/...): la scheda che lo lancia ha PowerShell.
export const percorsoWindows = (a) => /^[A-Za-z]:[\\/]/.test(String(a ?? ""));
// La shell di una scheda è PowerShell (pwsh.exe, powershell.exe, anche col percorso intero).
export const shellPowerShell = (a) => /(^|[\\/])(pwsh|powershell)(\.exe)?$/i.test(String(a ?? ""));
// Lo schermo di una scheda PowerShell finisce col prompt ("PS C:\Users\x>"): il comando è uscito e la
// shell aspetta. Con Claude acceso l'ultima riga è la sua barra; mentre ssh si collega è la riga lanciata.
export function promptPowerShell(schermo) {
  const righe = String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").split(/\r?\n/).filter((r) => r.trim());
  return righe.length > 0 && /^PS [^>]*>\s*$/.test(righe[righe.length - 1]);
}

// Il rilancio dell'aggancio nella shell rimasta in una scheda (#5637). Prima si pulisce la riga
// (tastiPulizia: fine riga e Ctrl-U, Esc in PowerShell): un mouse rimasto acceso o un testo a metà
// finirebbero davanti al comando. Poi la riga scrive il segno, spegne i modi d'ingresso e lancia
// l'aggancio; quando l'aggancio esce (ssh caduto) li rispegne, come il wrapper delle schede di Herdr.
// motivoUscita legge solo il testo dopo l'ultimo segno.
export const SEGNO_AGGANCIO = "[volta-aggancio]";
// Copia di RESET_INPUT_MODES di src/window.rs (il banco le confronta): mouse, fuoco, incolla e tastiera kitty.
export const RESET_MODI = "test -t 1 && printf '\\033[?1000l\\033[?1002l\\033[?1003l\\033[?1006l\\033[?1015l\\033[?1004l\\033[?2004l\\033[<u'";
export const tastiPulizia = (powershell) => (powershell ? ["esc"] : ["ctrl+e", "ctrl+u"]);
export function rigaRilancio(riga, powershell) {
  if (powershell) return `Write-Host '${SEGNO_AGGANCIO}'; ${riga}`;
  return `printf '%s\\n' '${SEGNO_AGGANCIO}'; ${RESET_MODI}; ${riga}; ${RESET_MODI}`;
}
// Il programma claude dell'argv di aggancio: la parola prima di "attach" ("claude" se l'argv non c'è).
export function programmaClaude(argv) {
  const a = Array.isArray(argv) ? argv.map(String) : [];
  const i = a.indexOf("attach");
  return i > 0 ? a[i - 1] : "claude";
}

// Perché Claude è uscito dalla scheda appena agganciata, dallo schermo della scheda (hc read): la
// frase per la riga della sessione, e `fermo` quando riprovare o riavviare non cambia niente (la causa
// sta nella macchina o nella connessione). null se lo schermo non dice niente di riconoscibile.
// Conta solo l'ultimo tentativo: il testo dopo l'ultimo segno del rilancio, o senza segno dopo l'ultimo
// comando di aggancio scritto nella shell. "Non trovo claude" vale solo se la riga dell'errore nomina il
// programma claude dell'argv (#5629): un "No such file or directory" nel testo di Claude non è quello.
const USCITE = [
  [/EINTR|Interrupted system call/, (m) => `Su ${m} Claude non riesce a leggere la cartella della sessione (Interrupted system call): finché ${m} non torna a posto le sessioni ferme non ripartono.`],
  [/Host key verification failed/, (m) => `ssh non riconosce ${m} (Host key verification failed): collegati una volta a mano da un terminale.`],
  [/Permission denied \(/, (m) => `${m} rifiuta l'accesso via ssh (Permission denied).`],
  [/Could not resolve hostname|No route to host|Network is unreachable|Operation timed out|Connection timed out|Connection refused|Connection closed by|Connection reset/, (m) => `${m} non si raggiunge via ssh: è spenta, dorme o è fuori rete.`],
  [/No job matching/, (m) => `Su ${m} questa sessione non c'è più: eliminala da Altro.`],
  [/Not logged in/, (m) => `Su ${m} Claude non è collegato all'account (Not logged in): apri Claude su ${m} e fai /login.`],
  [/Workspace not trusted/, (m) => `Su ${m} la cartella della sessione non è fra quelle fidate di Claude (Workspace not trusted).`],
  [/command not found|No such file or directory|is not recognized as/i, (m) => `Su ${m} non trovo il programma claude dove lo cerca l'aggancio.`, true],
];
export function motivoUscita(schermo, s, argv = s?.attach) {
  const m = s?.questa ? "questa macchina" : (s?.macchina ?? s?.host ?? "quella macchina");
  const righe = String(schermo ?? "").replace(/\u001b\[[0-9;?<>]*[A-Za-z]/g, "").split("\n");
  let da = -1;
  righe.forEach((r, i) => { if (r.trim() === SEGNO_AGGANCIO) da = i; });
  // anche la riga di PowerShell, dove ogni argomento sta fra apici: "& '…ssh.exe' … 'attach' 'a8ee6d5e'"
  if (da < 0) { da = 0; righe.forEach((r, i) => { if (/[%$#>]\s.*\battach['"]?\s+['"]?[\w-]{4,}/.test(r)) da = i; }); }
  const dopo = righe.slice(da);
  const coda = dopo.join("\n");
  const claude = programmaClaude(argv).toLowerCase();
  for (const [re, frase, nomina] of USCITE) {
    if (!re.test(coda)) continue;
    if (nomina && !dopo.some((r) => re.test(r) && r.toLowerCase().includes(claude))) continue;
    return { testo: frase(m), fermo: true };
  }
  const u = [...coda.matchAll(/Session \S+ (?:has exited|can't start)\s*(?:\(|—|-)?\s*([^\n]*)/g)].pop();
  const perche = (u?.[1] ?? "").replace(/^[\s(—-]+|[\s).]+$/g, "").slice(0, 90);
  // "before init": il processo della sessione muore prima di caricare la conversazione; il resto del
  // messaggio è un pezzo di traccia interna, che alla persona non dice niente.
  if (/before init/.test(perche)) return { testo: `Su ${m} la sessione non riesce a partire: Claude esce prima di iniziare (${perche.match(/exit \d+ before init/)?.[0] ?? "before init"}). Prova da ${m}, o riavvia ${m}.`, fermo: false };
  if (perche) return { testo: `Su ${m} Claude esce appena parte (${perche}).`, fermo: false };
  return null;
}
