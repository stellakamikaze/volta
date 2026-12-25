// I gesti sui progetti senza effetti: unisci, elimina, rinomina, nuovo, i doppioni e un'unione che non riesce. Li esegue
// operazioni.js. Modulo puro, senza herdr. Fino al 25/12/2026 stava in sessioni.js (#7027).

import { TESTO_COMPITO_MAX } from "./compito-logica.js";
import { sa, slug, conArturo, NOTI, progettoNuovo, progettoDi, nomeProgetto, codifica, decodifica } from "./sessioni.js";
import { tettoDi } from "./tetti.js";

// Le voci del menu di un progetto senza quelle che l'Arturo installato non sa fare ("Unisci a…", "Elimina
// progetto…"). Miscellanea non si elimina e non entra in un altro progetto: raccoglie i progetti eliminati, e Arturo
// rifiuta tutte e due le cose (`chiave`, lo slug del progetto).
export const vociCon = (voci, capacita, chiave = "") => (voci ?? []).filter((v) =>
  (v?.verbo !== "unisci" || sa(capacita, "unisci"))
  && !(slug(chiave) === MISCELLANEA && ["unisci", "elimina", "rinomina", "titolo"].includes(v?.verbo))
  && (v?.verbo !== "elimina" || sa(capacita, "elimina"))
  && ((v?.verbo !== "contesto" && v?.verbo !== "titolo") || conArturo(capacita))
  && (v?.verbo !== "rinomina" || sa(capacita, "rinomina")));

// --- Unisci due progetti doppioni (#6187, Fase 4 del piano del 20/11/2026) ---------------------------
// Il menu di un progetto apre il dialogo (unisci.js) con "arturo.unisci-<perdente>": lo scrive solo comandoUnisci,
// e comandoProgetto di menusessione.js lo prende da qui. Il dialogo chiede ad
// Arturo l'anteprima (arturo progetti unisci PERDENTE VINCITORE --prova --json) e la mostra. L'unione vera
// parte solo dal pulsante Unisci, che è il sì della persona: manda "arturo.uniscivai-…" alla barra.
// I due slug viaggiano in esadecimale, perché uno slug ha i trattini e non si sa dove finisce.

// Le attese: l'anteprima chiede alla fonte dei task quanti ne sposterebbe; l'unione vera li sposta uno
// per uno (ATTESA_FONTE di unisci.py è 300 s).
export const UNIONE_PROVA_MS = tettoDi("arturo_unisci_prova");
export const UNIONE_MS = tettoDi("arturo_unisci");

export const comandoUnisci = (perdente) => `arturo.unisci-${slug(perdente)}`;

// Elimina progetto (22/11/2026): un progetto eliminato entra in Miscellanea, il progetto che raccoglie la memoria
// dei progetti eliminati. È un'unione con Miscellanea come vincitore: Arturo (bin/unisci.py) crea Miscellanea
// se manca e non le dà la cartella né il repo del codice, che restano su disco. Il menu apre il dialogo già
// sull'anteprima, e il pulsante Elimina è il sì della persona.
export const MISCELLANEA = "miscellanea";
export const eliminazione = (vincitore) => slug(vincitore) === MISCELLANEA;
export const comandoElimina = (perdente) => comandoUnisciProva(perdente, MISCELLANEA);

// Nuovo progetto (22/11/2026): "arturo.nuovoprogetto" apre il dialogo dalla schermata Progetti; a progetto
// creato il dialogo manda "arturo.rileggiprogetti" alla barra, così la tessera compare subito.
export const COMANDO_NUOVO_PROGETTO = "arturo.nuovoprogetto";
export const COMANDO_RILEGGI_PROGETTI = "arturo.rileggiprogetti";
// Il progetto che il dialogo creerebbe per `nome`, o il motivo per cui no. `noti`: la mappa di shared
// arturo.progetti, coi nomi alternativi. { slug } oppure { errore }.
export function nuovoDa(nome, noti = NOTI) {
  const s = progettoNuovo(nome);
  if (!s) return { errore: "Scrivi un nome con almeno una lettera o una cifra." };
  if (s === MISCELLANEA) return { errore: "Miscellanea c'è già: raccoglie i progetti eliminati." };
  if (s === "senza-progetto") return { errore: "Questo nome è dello spazio delle sessioni senza progetto." };
  const k = progettoDi(s, noti).chiave;
  if (k === MISCELLANEA) return { errore: `${s} è un progetto eliminato, ora in Miscellanea: scegli un altro nome.` };
  if (noti?.[s]) return { errore: `${noti[s]?.titolo || nomeProgetto(k)} c'è già.` };
  return { slug: s };
}
// Rinomina un progetto (#6681, passo 4): "arturo.rinomina-<slug>" apre il dialogo (rinominaui.js) dal menu della
// tessera o dalla barra della selezione. Il dialogo chiama Arturo da sé, come Nuovo progetto. Miscellanea non si
// rinomina: Elimina la cerca con quel nome.
export const comandoRinomina = (chiave) => `arturo.rinomina-${slug(chiave)}`;
// "arturo.titolo-<slug>" (#6967): lo stesso dialogo per il solo nome che si vede, dal tasto destro sul titolo in alto.
export const comandoTitolo = (chiave) => `arturo.titolo-${slug(chiave)}`;
// Il nome nuovo di `vecchio`, o il motivo per cui no: le regole di nuovoDa, più lo stesso nome e Miscellanea. Un
// nome alternativo dello stesso progetto va bene: Arturo lo toglie dagli alias. { slug } oppure { errore }.
export function rinominaDa(vecchio, nome, noti = NOTI) {
  const v = slug(vecchio);
  if (v === MISCELLANEA) return { errore: "Miscellanea non si rinomina: raccoglie i progetti eliminati." };
  const s = progettoNuovo(nome);
  if (s && s === v) return { errore: `${s} è già il suo nome.` };
  if (s && progettoDi(s, noti).chiave === v && !noti?.[s]) return { slug: s };
  return nuovoDa(nome, noti);
}
const coppia = (verbo, perdente, vincitore) => `arturo.${verbo}-${codifica(slug(perdente))}-${codifica(slug(vincitore))}`;
// "unisciprova": il dialogo aperto già sull'anteprima (prove senza tastiera, herdr-app do).
export const comandoUnisciProva = (perdente, vincitore) => coppia("unisciprova", perdente, vincitore);
// "uniscivai": l'unione vera. Lo manda solo il pulsante Unisci del dialogo.
export const comandoUnisciVai = (perdente, vincitore) => coppia("uniscivai", perdente, vincitore);

// Unisci ed Elimina su più progetti in lotto (#6681, passo 3): "arturo.lottoprova-<v>-<p1>-<p2>…" apre il dialogo
// del lotto sull'anteprima, "arturo.lottovai-…" è il sì della persona e lo manda solo il pulsante del dialogo.
// Il primo pezzo è il progetto che resta (Miscellanea per Elimina), poi i perdenti nell'ordine in cui la barra li
// unisce. Ogni slug in esadecimale, come nella coppia. Al più LOTTO_MAX perdenti.
export const LOTTO_MAX = 30;
const lotto = (verbo, perdenti, vincitore) => `arturo.${verbo}-${[vincitore, ...(perdenti ?? [])].map((x) => codifica(slug(x))).join("-")}`;
export const comandoLottoProva = (perdenti, vincitore) => lotto("lottoprova", perdenti, vincitore);
export const comandoLottoVai = (perdenti, vincitore) => lotto("lottovai", perdenti, vincitore);
// { vincitore, perdenti } di un comando "lottoprova-…" o "lottovai-…" (senza "arturo."), o null: slug veri, almeno
// un perdente e al più LOTTO_MAX, niente doppioni, il vincitore fuori dai perdenti.
export function leggiLotto(c) {
  const m = /^lotto(?:prova|vai)-((?:[0-9a-f]{4})+(?:-(?:[0-9a-f]{4})+)+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const tutti = m[1].split("-").map(decodifica);
  const [vincitore, ...perdenti] = tutti;
  if (!perdenti.length || perdenti.length > LOTTO_MAX) return null;
  if (tutti.some((x) => !x || slug(x) !== x) || new Set(tutti).size !== tutti.length) return null;
  return { vincitore, perdenti };
}
// Le scelte del progetto che resta nel dialogo del lotto (lotto.js): come scelteUnione, con gli scelti in cima
// e segnati `scelto`. Con un solo progetto scelto quello non resta in sé stesso, e sparisce dalle scelte.
export function scelteLotto(scelti, progetti, testo, quanti = 8) {
  const s = (scelti ?? []).map((x) => slug(x));
  const tutte = scelteUnione(null, progetti, testo, Infinity).filter((x) => s.length > 1 || !s.includes(x.chiave));
  const dentro = s.map((k) => tutte.find((x) => x.chiave === k)).filter(Boolean).map((x) => ({ ...x, scelto: true }));
  return [...dentro, ...tutte.filter((x) => !s.includes(x.chiave))].slice(0, quanti);
}

// Cerca doppioni (#6188): "arturo.doppioni" apre la revisione delle coppie probabili (doppioniui.js), dal pulsante
// della schermata Progetti. "arturo.doppioniscarta-<esadecimale>-<esadecimale>": quei due progetti non sono
// doppioni, e la coppia non torna; i due slug vanno in ordine alfabetico, così i due versi danno lo stesso comando.
export const COMANDO_DOPPIONI = "arturo.doppioni";
export const comandoScartaDoppione = (a, b) => coppia("doppioniscarta", ...[slug(a), slug(b)].sort());
// "arturo.doppioniscartate" (#6268): la revisione aperta già sull'elenco delle coppie scartate.
export const COMANDO_DOPPIONI_SCARTATE = "arturo.doppioniscartate";
// "arturo.doppioniriprendi-<esadecimale>-<esadecimale>" (#6268): la coppia scartata torna fra le probabili.
export const comandoRiprendiDoppione = (a, b) => coppia("doppioniriprendi", ...[slug(a), slug(b)].sort());
// I due progetti di un comando "doppioniscarta-…" o "doppioniriprendi-…" (senza "arturo."), o null: due slug
// veri e diversi.
export function leggiScartaDoppione(c) {
  const m = /^doppioni(?:scarta|riprendi)-((?:[0-9a-f]{4})+)-((?:[0-9a-f]{4})+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const a = decodifica(m[1]), b = decodifica(m[2]);
  if (!a || !b || slug(a) !== a || slug(b) !== b || a === b) return null;
  return { a, b };
}

// I due progetti di un comando "unisciprova-…" o "uniscivai-…" (senza "arturo."), o null: due slug veri e diversi.
export function leggiUnisci(c) {
  const m = /^unisci(?:prova|vai)-((?:[0-9a-f]{4})+)-((?:[0-9a-f]{4})+)$/.exec(String(c ?? ""));
  if (!m) return null;
  const perdente = decodifica(m[1]), vincitore = decodifica(m[2]);
  if (!perdente || !vincitore || slug(perdente) !== perdente || slug(vincitore) !== vincitore || perdente === vincitore) return null;
  return { perdente, vincitore };
}

// I progetti in cui `perdente` può entrare, per ciò che la persona scrive: tutti i progetti noti (la forma di
// progettiPerCompito) tranne lui e i suoi nomi alternativi. Prima chi comincia così, poi chi lo contiene, nello
// slug, nel titolo e nei nomi alternativi.
export function scelteUnione(perdente, progetti, testo, quanti = 8) {
  const p = slug(perdente);
  const l = (progetti ?? []).filter((x) => x?.chiave && x.chiave !== p && !(x.alias ?? []).includes(p));
  const f = progettoNuovo(testo);
  if (!f) return l.slice(0, quanti);
  const nomi = (x) => [x.chiave, slug(x.titolo ?? ""), ...(x.alias ?? [])].filter(Boolean);
  const inizia = (x) => nomi(x).some((n) => n.startsWith(f));
  return [...l.filter(inizia), ...l.filter((x) => !inizia(x) && nomi(x).some((n) => n.includes(f)))].slice(0, quanti);
}

// La risposta di arturo progetti unisci … --json: l'ultima riga che è un oggetto JSON, o null.
export function leggiUnione(uscita) {
  const righe = String(uscita ?? "").split("\n").map((x) => x.trim()).filter((x) => x.startsWith("{"));
  try {
    const d = righe.length ? JSON.parse(righe[righe.length - 1]) : null;
    return d && typeof d === "object" && !Array.isArray(d) ? d : null;
  } catch { return null; }
}

const quanti = (n, uno, tanti) => `${n} ${n === 1 ? uno : tanti}`;

// Cosa mostra il dialogo per la risposta `d` di Arturo all'unione di `perdente` in `vincitore`:
// { stato, testo, righe: [{ cosa, quanto }], avvisi, pronta, backup }.
// stato: "anteprima" (niente scritto), "fatto", "rifiuto" (Arturo dice perché non si può), "vecchio" (l'Arturo
// di questa Volta non conosce il comando e risponde altro), "errore". `pronta`: il pulsante Unisci si accende.
// Una risposta che parla di altri progetti, o un "fatto" senza la copia di prima, è un errore: il dialogo non
// mostra mai come riuscita un'unione che Arturo non ha confermato.
// Un errore porta anche `tipo` (#6314), che dice cosa farne (smistaUnione): "gia_unito" diventa lo stato "gia",
// e un rifiuto porta la `fase` raggiunta e la copia di prima, se Arturo l'aveva già fatta. Un Arturo di prima
// del 21/11 non dice il tipo: un "è già unito" vale lo stesso come gia_unito, il resto come scelta.
export function vistaUnione(d, perdente, vincitore) {
  const fuori = (stato, testo, extra = {}) => ({ stato, testo, righe: [], avvisi: [], pronta: false, backup: null, ...extra });
  if (!d || typeof d !== "object" || Array.isArray(d)) return fuori("errore", "Arturo non ha risposto.");
  if (typeof d.rifiuto === "string" && d.rifiuto.trim()) {
    const testo = d.rifiuto.trim();
    const tipo = TIPI_UNIONE.includes(d.tipo) ? d.tipo : / è già unito in /.test(testo) ? "gia_unito" : "scelta";
    const extra = { tipo, fase: typeof d.fase === "string" ? d.fase : null, backup: typeof d.backup === "string" && d.backup ? d.backup : null };
    return fuori(tipo === "gia_unito" ? "gia" : "rifiuto", testo, extra);
  }
  if (typeof d.perdente !== "string" || typeof d.vincitore !== "string" || !Number.isFinite(d.handoff) || !Number.isFinite(d.todo))
    return fuori("vecchio", "L'Arturo di questa Volta non sa ancora unire due progetti: va aggiornato.");
  if (slug(d.perdente) !== slug(perdente) || slug(d.vincitore) !== slug(vincitore))
    return fuori("errore", `Arturo ha risposto per ${d.perdente} e ${d.vincitore}, non per i progetti scelti.`);
  const fatto = d.fatto === true;
  if (fatto && !(typeof d.backup === "string" && d.backup)) return fuori("errore", "Arturo dice fatto ma non dice dov'è la copia di prima.");
  if (!fatto && d.prova !== true) return fuori("errore", "Arturo non ha né provato né unito.");
  // Cosa passa, in parole di chi usa Volta (#6928): i todo di Arturo e quelli della sua fonte sono un conto solo, una voce
  // a zero non si scrive, niente nomi di file né percorsi.
  const f = d.fonte && typeof d.fonte === "object" ? d.fonte : null;
  const giu = Boolean(f?.giu);
  const passa = (n) => (fatto ? quanti(n, "passato", "passati") : quanti(n, "passa", "passano"));
  const todo = d.todo + (Number(f?.task) || 0);
  const nuovi = (Array.isArray(d.rinominati) ? d.rinominati : []).filter((x) => x?.da && x?.a).length;
  const scheda = String(d.scheda ?? "");
  const righe = [
    { cosa: "Todo", quanto: giu ? "adesso non si leggono" : todo ? `${passa(todo)}${f?.riassunto && !d.todo ? ` (${f.riassunto})` : ""}` : "nessuno" },
    d.handoff && { cosa: "Appunti delle sessioni", quanto: [passa(d.handoff), d.altri_file && `con ${quanti(d.altri_file, "altro file", "altri file")}`,
      nuovi && `${nuovi} con un nome nuovo`].filter(Boolean).join(", ") },
    d.stato && { cosa: "A che punto è", quanto: `vale ciò che dice ${nomeProgetto(d.perdente)}, più recente` },
    /\.md\b/.test(scheda) && !/solo una cartella/.test(scheda) && { cosa: "Scheda", quanto: / diventa /.test(scheda)
      ? `${fatto ? "ha preso" : "prende"} il nome di ${nomeProgetto(d.vincitore)}` : `${fatto ? "è entrata" : "entra"} in quella di ${nomeProgetto(d.vincitore)}` },
    d.link && { cosa: "Rimandi nelle note", quanto: fatto ? quanti(d.link, "aggiornato", "aggiornati") : `${d.link} da aggiornare` },
    d.terminali && { cosa: "Sessioni", quanto: fatto ? quanti(d.terminali, "passata", "passate") : passa(d.terminali) },
  ].filter(Boolean);
  const avvisi = (Array.isArray(d.avvisi) ? d.avvisi : []).map((a) => String(a).trim().replace(/(?:~|(?<![\w.]))\/[^\s:,;]*\/([^\s/:,;]+)\/?/g, "$1")).filter(Boolean);
  return { stato: fatto ? "fatto" : "anteprima", testo: "", righe, avvisi, pronta: !fatto && !giu, backup: fatto ? d.backup : null };
}

// Si può mandare l'unione di `perdente` in `vincitore`? null se sì, altrimenti il motivo. `noti`: la mappa di
// shared arturo.progetti. Due nomi dello stesso progetto sono già uniti; il vincitore deve essere un progetto noto.
export function percheNonUnire(perdente, vincitore, noti = NOTI) {
  const p = progettoDi(perdente, noti).chiave, v = progettoDi(vincitore, noti).chiave;
  if (!p || !v) return "Manca uno dei due progetti.";
  if (p === v) return `${perdente} e ${vincitore} sono già lo stesso progetto.`;
  if (p === MISCELLANEA) return "Miscellanea non si elimina: raccoglie i progetti eliminati.";
  // Miscellanea la crea Arturo alla prima eliminazione: la mappa può non averla ancora
  if (!noti?.[v] && v !== MISCELLANEA) return `Non conosco il progetto ${vincitore}.`;
  return null;
}

// --- Un'unione che non riesce (#6314) ------------------------------------------------------------------
// Chiesto il 21/11/2026: "quando Unisci dà errore, Arturo lo analizza, lo risolve e permette l'unione".
// I tipi d'errore di arturo progetti unisci --json (bin/unisci.py): gia_unito non è un guasto; transitorio si
// riprova una volta; scelta chiede una decisione alla persona; riparabile lo sistema una sessione di Arturo.
export const TIPI_UNIONE = ["gia_unito", "transitorio", "scelta", "riparabile"];
// Dopo un errore transitorio (la fonte dei task giù) la barra riprova una volta, dopo questa pausa.
export const UNIONE_RIPROVA_MS = 2 * 60000;
// Una coppia si ripara da sola al massimo una volta in questo tempo: una riparazione che non riesce non
// riparte in giro, e la riga lo dice.
export const RIPARA_MS = 6 * 3600000;

// Cosa fa la barra dopo l'unione vera, dalla vista di vistaUnione: "fatto", "gia" (era già unito: niente da
// fare), "riprova" (transitorio), "ripara" (una sessione di Arturo), "ferma" (resta l'errore, con le parole di
// Arturo). Un'unione che non ha risposto entro il tetto (`tempo`) non è ancora in corso: exec di Herdr ha ucciso
// Arturo con tutto il suo gruppo (src/mods.rs, #7023 S6), forse a metà, e va riparata (#7234). Un altro giro
// subito no: la causa della lentezza resta. Un Arturo caduto senza JSON (`guasto`, uscita diversa da 0) va
// riparato come un riparabile.
export function smistaUnione(vista) {
  if (vista?.stato === "fatto") return "fatto";
  if (vista?.stato === "gia") return "gia";
  if (vista?.tempo) return "ripara";
  if (vista?.stato === "rifiuto" && vista.tipo === "transitorio") return "riprova";
  if (vista?.stato === "rifiuto" && vista.tipo === "riparabile") return "ripara";
  if (vista?.stato === "errore" && vista.guasto) return "ripara";
  return "ferma";
}

// La chiave di una coppia per il limite delle riparazioni: perdente e vincitore, nel loro verso.
export const chiaveRipara = (perdente, vincitore) => `${slug(perdente)}>${slug(vincitore)}`;
// Si può far partire una riparazione per la coppia? `fatte`: { chiave: quando } delle riparazioni partite.
export const riparaLibera = (fatte, perdente, vincitore, ora = Date.now()) => !(ora - (Number(fatte?.[chiaveRipara(perdente, vincitore)]) || 0) < RIPARA_MS);

// Il compito della sessione che ripara: una riga sola, sotto TESTO_COMPITO_MAX, che parte da /inizio del
// vincitore. Dice l'errore, la fase, la copia di prima e le regole: leggere la copia prima di toccare, riparare
// solo la causa, il conto (--prova) prima dell'unione vera, nessuna altra coppia, niente cancellato, e la scelta
// alla persona se serve. `chi` è il nome di chi usa Volta (config().chi). `comando` è l'Arturo che ha fatto l'unione
// (config().arturo): la sessione rilancia quello, non l'arturo che trova nel PATH, che può essere un'altra copia.
export const comandoArturo = (argv) => (Array.isArray(argv) && argv.length ? argv : ["arturo"])
  .map((a) => (/^[\w@%+=:,./~-]+$/.test(String(a)) ? String(a) : `'${String(a).replace(/'/g, "")}'`)).join(" ");
export function testoRipara(perdente, vincitore, vista, chi = "tu", comando = "arturo") {
  const p = slug(perdente), v = slug(vincitore);
  const pulisci = (x, n) => String(x ?? "").replace(/[`$"\\]/g, "'").replace(/\s+/g, " ").trim().slice(0, n);
  const errore = pulisci(vista?.testo || "Arturo non ha detto perché", 300);
  // fermata al tetto (#7234): Arturo non ha potuto dire dov'è la copia, che c'è se l'unione ha passato la raccolta
  const dove = vista?.backup ? `Copia di prima: ${pulisci(vista.backup, 200)} (leggi esito.json, errore.txt e manifesto.json).`
    : vista?.tempo ? `Volta ha fermato Arturo a metà, senza la sua risposta: la copia di prima, se c'è, è la cartella più recente che finisce in ${p}-in-${v} sotto data/progetti/unioni della Orsa (leggi esito.json per la fase e manifesto.json).`
    : "Arturo non ha fatto la copia: niente è stato scritto.";
  const testo = `Riparazione automatica di Volta (#6314): l'unione di ${p} in ${v} non è riuscita${vista?.fase ? ` nella fase ${pulisci(vista.fase, 20)}` : ""}. Errore: ${errore}. ${dove} `
    + `Trova la causa e ripara solo quella. Poi lancia ${pulisci(comando, 200) || "arturo"} progetti unisci ${p} ${v} --prova --json e, se il conto torna, lo stesso comando senza --prova. `
    + `Verifica che di ${p} non restino todo, stato, handoff e scheda. Non toccare altre coppie e non cancellare niente. Se serve una scelta, fermati e scrivila in Prossimo passo: ${pulisci(chi, 30) || "tu"}.`;
  return `/inizio ${v} -- ${testo.slice(0, TESTO_COMPITO_MAX)}`;
}
