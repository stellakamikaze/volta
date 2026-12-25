// I dati di Arturo per Herdr: configurazione, todo, progetti, le schede delle sessioni e il registro.
// Le aperture (schede che agganciano, nascite, apri e nuova) stanno in aperture.js, che importa da qui.
// Tutte le parti del mod leggono da qui, così dicono le stesse cose con le stesse parole.

import { exec, readTextFile, writeTextFile, appHome, home, hc, spaces, agents, run, notify, shared, setShared, terminals, panes } from "herdr";
import { TOLTI_MS, voloArturo, titolo, etichettaDice, suaScheda, doppi, percorsoWindows, shellPowerShell, promptPowerShell, shellNuda, shellIntatta, occupanti, idAggancio, slug, progettoDi, nomeMacchina as nomeMacchinaDi, etichettaVista, agganciataDa, macchinaIndirizzo, mia, daDi, segnoCanonico, chiave as chiaveSessione, sshDi } from "./sessioni.js";
import { tettoDi, entroDi } from "./sessioni.js";
import { nomeChi } from "./sessioni.js";
import { normalizza } from "./sessioni.js";

// arturo.json nella cartella di Herdr: lo scrive installa-herdr.sh.
// { "arturo": ["python3", "/Users/x/.claude/bin/arturo"], "radice": "/Users/x/.claude", "base": "/Users/x/Documents/ClaudeCode", "note_progetto": "arturo" }
export async function config() {
  let c = {};
  try {
    c = JSON.parse((await readTextFile(`${appHome()}/arturo.json`)) ?? "{}");
  } catch {
    c = {};
  }
  const arturo = await comandoVero(Array.isArray(c.arturo) && c.arturo.length
    ? c.arturo.map((a) => (typeof a === "string" ? casaDi(a) : a)) : ["python3", `${home()}/.claude/bin/arturo`]);
  // La cartella di Arturo, dove stanno shared/ e bin/: ~/.claude per chi usa il clone, un'altra cartella
  // per il plugin o per una copia di prova. Un arturo.json di prima ce l'ha solo nel bin: …/bin/arturo.
  // Chi ha Arturo come plugin non ha né l'una né l'altro (#6217): la dice il file che il plugin riscrive a
  // ogni sessione, poi la voce del plugin. Lo stesso ordine di radice_di() in volta_mod.py.
  const radice = (typeof c.radice === "string" && c.radice ? casaDi(c.radice) : null)
    ?? RADICE_BIN.exec(String(arturo[arturo.length - 1] ?? ""))?.[1]
    ?? (await radicePlugin())
    ?? `${home()}/.claude`;
  return {
    arturo,
    // L'interprete degli script di Volta (volta_sonda.py e gli altri), separato dal comando di Arturo (#6909). È il primo
    // pezzo di `arturo` quando quello è un Python, come lo scrive installa-herdr.sh. Con {"arturo": ["arturo"]} Volta
    // lanciava "arturo volta_sonda.py", e l'elenco delle sessioni restava vuoto.
    python: PYTHON.test(String(arturo[0])) ? arturo[0] : percorsoWindows(home()) ? "python" : "python3",
    radice,
    // Chi usa la finestra (#6217): l'autore delle note e il nome che Claude scrive in "Prossimo passo:".
    // Di serie "tu": il nome vero lo dà la chiave.
    chi: nomeChi(c.chi),
    // Cosa sa fare l'Arturo installato: { note, unisci, tasks }. Un gesto senza la sua capacità non si mostra.
    capacita: await capacitaDi(radice, arturo),
    // "~/Progetti" scritto a mano si apre qui: exec() usa la cartella così com'è e falliva in silenzio (#7161).
    base: typeof c.base === "string" && c.base ? casaDi(c.base) : `${home()}/Documents/ClaudeCode`,
    // Alla prima installazione la persona non l'ha ancora scelta: la chiede il benvenuto (sceltabase.js, #6976).
    baseDaScegliere: c.base_da_scegliere === true,
    // Il progetto delle note sulla finestra (⌘⇧N); senza, va al progetto aperto.
    note_progetto: typeof c.note_progetto === "string" && c.note_progetto ? c.note_progetto : null,
    // volta_sonda.py: "volta" in arturo.json (una copia di prova), altrimenti quello del mod. L'unico
    // punto che lo dice: lo usano l'elenco di Volta (volta.js) e la nascita su un'altra macchina.
    volta: typeof c.volta === "string" && c.volta ? c.volta : `${appHome()}/mods/arturo/volta_sonda.py`,
    // La macchina del capo (#5723): quella dove il giro orario di volta_capo.py scrive i giudizi sulle carte
    // delle sessioni. Il suo nome in herdr-core ("studio"); senza voce, o "qui", questa macchina.
    capo: typeof c.capo === "string" && c.capo ? c.capo : "qui",
    // La chiusura automatica delle sessioni che aspettano un comando (#5366): "prova" (scrive solo cosa
    // chiuderebbe, in congedo-auto.json di cacheVolta()), "acceso" o "spento". Senza voce vale "prova".
    congedo: {
      modo: ["prova", "acceso", "spento"].includes(c.congedo) ? c.congedo : "prova",
      dopoMin: numero(c.congedo_dopo_min, 60, 5),
      ora: numero(c.congedo_ora, 3, 0),
      giorno: numero(c.congedo_giorno, 12, 0),
    },
    // La ripresa da sola delle sessioni ferme per limite o connessione (#5882): "accesa" di serie, "spenta"
    // la toglie (approvata il 17/11/2026).
    ripresa: c.ripresa === "spenta" ? "spenta" : "accesa",
    // Il modello piccolo che propone il progetto di un compito nuovo (⌘N, volta_compito.py, #6186): "acceso"
    // di serie, "spento" lascia la sola proposta dalle parole del testo.
    compito_modello: c.compito_modello === "spento" ? "spento" : "acceso",
    // La sessione che ripara un'unione non riuscita (#6314): "accesa" di serie, "spenta" lascia l'errore nella riga.
    ripara_unione: c.ripara_unione === "spenta" ? "spenta" : "accesa",
  };
}

// La cartella dei file di Volta: elenco delle sessioni, registro dei congedi ("volta") e stato delle note
// ("volta-note"). La finestra vera, con la cartella di Herdr di serie (~/.config/herdr-app), usa ~/.cache/<nome>.
// Una finestra di prova (HERDR_APP_HOME altrove) usa <cartella di Herdr>/cache/<nome>: prima riscriveva
// l'elenco della finestra vera col suo core senza macchine, e le sessioni remote sparivano (#5449).
// La stessa regola sta in volta_sonda.py (la variabile vc), in cache() di volta_microfono.py e di volta_mod.py.
export function cacheVolta(nome = "volta") {
  const pulito = (p) => String(p).replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase();
  const vera = pulito(appHome()) === pulito(`${home()}/.config/herdr-app`);
  return vera ? `${home()}/.cache/${nome}` : `${appHome()}/cache/${nome}`;
}

// Un numero intero di arturo.json, non sotto `minimo`; altrimenti quello di serie.
const numero = (v, serie, minimo) => (Number.isInteger(v) && v >= minimo ? v : serie);

// La cartella di Arturo dal bin di un arturo.json di prima (…/bin/arturo, anche con le barre di Windows).
// Il 12/12/2026 è uscita radiceDa(), che la usava solo il banco: HZ33 prova config().
const RADICE_BIN = /^(.+)[\\/]bin[\\/]arturo$/;

// Un file c'è e si legge. Un errore di lettura vale no.
async function esiste(p) {
  try { return (await readTextFile(p)) != null; } catch { return false; }
}

// La cartella dell'Arturo installato come plugin, o null: ~/.claude/arturo/radice, che il plugin riscrive a
// ogni sessione, poi installPath della sua voce in installed_plugins.json di Claude Code.
const casaDi = (p) => (/^~(?=$|[\\/])/.test(p) ? `${home()}${p.slice(1)}` : p);
// La cartella scritta in ~/.claude/arturo/radice, o null: la legge anche il lanciatore `python3 -c` che
// installa-herdr.sh mette in arturo.json per chi ha Arturo come plugin.
async function radiceDalFile() {
  try {
    const r = String((await readTextFile(`${home()}/.claude/arturo/radice`)) ?? "").trim();
    if (r) return casaDi(r);
  } catch { /* il file non c'è */ }
  return null;
}

// Il comando che chiama davvero Arturo (#7161). Il lanciatore `python3 -c` guarda solo il file del plugin, che un
// clone in ~/.claude non ha: se lì non c'è bin/arturo si chiama quello della voce del plugin, poi quello del clone.
// Lo stesso ordine di argv_arturo() in volta_capo.py. Se non c'è da nessuna parte il comando resta com'era.
async function comandoVero(argv) {
  if (!argv.includes("-c")) return argv;
  const dalFile = await radiceDalFile();
  if (dalFile && await esiste(`${dalFile}/bin/arturo`)) return argv;
  for (const r of [await radiceVoce(), `${home()}/.claude`]) {
    if (r && await esiste(`${r}/bin/arturo`)) return [argv[0], `${r}/bin/arturo`];
  }
  return argv;
}

const radicePlugin = async () => (await radiceDalFile()) ?? (await radiceVoce());

// installPath della voce di Arturo in installed_plugins.json, o null.
async function radiceVoce() {
  const casa = casaDi;
  try {
    const d = JSON.parse((await readTextFile(`${home()}/.claude/plugins/installed_plugins.json`)) ?? "{}");
    const p = d?.plugins?.["arturo@arturo"]?.[0]?.installPath;
    if (typeof p === "string" && p) return casa(p);
  } catch { /* nessuno la dice */ }
  return null;
}

// La cartella di Claude: CLAUDE_CONFIG_DIR se Volta è partita con quella variabile, altrimenti ~/.claude (#6913). Herdr
// non dà l'ambiente ai mod: lo legge un Python, una volta per copia del mod. Una lettura caduta si rifà alla prossima.
const LEGGI_CASA = "import json, os; print(json.dumps(os.path.expanduser(os.environ.get('CLAUDE_CONFIG_DIR') or '~/.claude')))";
let casaLetta = null;
export async function casaClaude() {
  if (casaLetta) return casaLetta;
  try {
    const r = await exec((await config()).python, ["-c", LEGGI_CASA], { timeout: tettoDi("riga") });
    const d = r.code === 0 ? JSON.parse(r.stdout) : null;
    if (typeof d === "string" && d) return (casaLetta = d.replace(/\\/g, "/").replace(/\/+$/, ""));
  } catch { /* quella di serie */ }
  return `${home()}/.claude`;
}

// Le capacità dell'Arturo in `radice` (#6217): le note sulla finestra e l'unione di due progetti stanno in
// bin/, la procedura dei task è la skill tasks della persona o di Arturo. Si rileggono al più una volta al
// minuto: config() gira a ogni comando.
export const CAPACITA_MS = 60000;
let capacitaLetta = null;
async function capacitaDi(radice, comando = []) {
  const chiave = `${radice}|${JSON.stringify(comando)}`;
  if (capacitaLetta && capacitaLetta.chiave === chiave && Date.now() - capacitaLetta.quando < CAPACITA_MS) return capacitaLetta.valore;
  // La CLI di Arturo c'è (F5 del piano, #6827): l'ultimo pezzo del comando di arturo.json, se è un percorso,
  // è un file che si legge. Un comando senza percorso (sul PATH) vale sì. Senza la CLI Volta toglie i todo,
  // i progetti e il contesto, e con loro ogni gesto che chiama Arturo.
  // Il lanciatore `python3 -c` del plugin (#6917) finisce con la parola arturo, senza percorso: lì la CLI c'è
  // solo se ~/.claude/arturo/radice nomina una cartella con bin/arturo, come controlla il lanciatore stesso.
  const ultimo = String(comando[comando.length - 1] ?? "");
  const lanciatore = comando.includes("-c");
  const dalFile = lanciatore ? await radiceDalFile() : null;
  const cli = lanciatore ? (dalFile != null && await esiste(`${dalFile}/bin/arturo`))
    : (!/[\\/]/.test(ultimo) || await esiste(ultimo));
  // elimina e nuovo (22/11/2026): l'unione in Miscellanea e la scheda di un progetto nuovo, bin/elimina.py e
  // bin/nuovo_progetto.py. Un Arturo di prima unirebbe in Miscellanea anche la cartella del codice.
  const [note, unisci, sue, diArturo, elimina, nuovo, rinomina] = await Promise.all([
    esiste(`${radice}/bin/note_finestra.py`), esiste(`${radice}/bin/unisci.py`),
    esiste(`${home()}/.claude/skills/tasks/SKILL.md`), esiste(`${radice}/skills/tasks/SKILL.md`),
    esiste(`${radice}/bin/elimina.py`), esiste(`${radice}/bin/nuovo_progetto.py`), esiste(`${radice}/bin/rinomina.py`)]);
  // rinomina (#6681): bin/rinomina.py, arturo progetti rinomina VECCHIO NUOVO
  const valore = { note, unisci, tasks: sue || diArturo, elimina: unisci && elimina, nuovo, rinomina };
  // Senza la CLI si spengono i gesti che la chiamano. tasks resta: è la skill che Claude legge, non un comando.
  valore.arturo = cli;
  if (!cli) for (const k of ["note", "unisci", "elimina", "nuovo", "rinomina"]) valore[k] = false;
  capacitaLetta = { chiave, quando: Date.now(), valore };
  return valore;
}

// La guida di "Trova i miei progetti": la prima che esiste. Nell'Arturo di oggi, in uno di prima del
// 12/11/2026, e accanto al mod, dove la mette volta_mod.py per chi ha un Arturo che non la porta (#6217).
export const TROVA_PROGETTI = ["{radice}/shared/volta/trova-progetti.md", "{radice}/shared/volta-celeste/trova-progetti.md", "{app}/trova-progetti.md"];
export async function trovaProgetti(radice) {
  const candidati = TROVA_PROGETTI.map((p) => p.split("{radice}").join(radice).split("{app}").join(appHome()));
  for (const p of candidati) if (await esiste(p)) return p;
  return candidati[0];
}

// Il testo di un suggerimento con la cartella di Arturo al posto di {radice}.
export const richiesta = (prompt, radice) => (prompt ?? "").split("{radice}").join(radice);

// Il comando di Arturo con la cartella dei progetti di Volta (#7598): Arturo la legge da PROJECTS_BASE, e senza cerca
// in ~/Documents/ClaudeCode. L'installatore di Volta usa ~/Progetti: un progetto nuovo non compariva fino al primo
// todo. exec() di Herdr non passa variabili d'ambiente: la mette un Python davanti, solo se la cartella non è quella
// di serie. Su Windows execv non aspetta il figlio: lì si lancia, come nel lanciatore di installa-herdr.sh.
const LANCIA_BASE = ["import os, sys", "os.environ['PROJECTS_BASE'] = sys.argv[1]", "argv = [sys.executable] + sys.argv[2:]",
  "if os.name == 'nt':", "    import subprocess", "    sys.exit(subprocess.call(argv))", "os.execv(sys.executable, argv)"].join("\n");
const PYTHON = /(^|[\\/])py(thon)?[\d.]*(\.exe)?$/i;
export function conBase(c) {
  const [cmd, ...resto] = c.arturo;
  if (c.base === `${home()}/Documents/ClaudeCode` || !PYTHON.test(cmd)) return c.arturo;
  return [cmd, "-c", LANCIA_BASE, c.base, ...resto];
}

// arturo <comando> <args>: { ok, json, errore }. Mai un'eccezione verso l'interfaccia.
// Tempo massimo esplicito (13/11/2026): su un Mac `arturo todo --json` è rimasto appeso cinque ore su
// una richiesta di permesso di macOS mai vista. exec rifiuta allo scadere ma non ferma il processo:
// la risposta dice almeno perché, invece del solo "non riesco a leggere".
export const ARTURO_MAX_MS = tettoDi("arturo");
export const ARTURO_APPESO = "Arturo non risponde su questa macchina: forse macOS aspetta un permesso sullo schermo.";
// Un solo comando per argomenti in volo, e niente processi nuovi dopo uno appeso (13/11/2026): la barra
// ne lanciava fino a quattro ogni 30 s e i todo uno a ogni cambio di spazio, e su un Mac se ne erano
// accumulati decine. La regola sta in voloArturo() di sessioni.js.
const voli = {};
export async function arturo(comando, args, errore) {
  const chiave = JSON.stringify([comando, ...args]);
  const passo = voloArturo(voli[chiave], Date.now(), ARTURO_MAX_MS);
  if (passo.fai === "appeso") return { ok: false, errore: ARTURO_APPESO };
  if (passo.fai === "aspetta") return voli[chiave].p;
  const p = arturoUnaVolta(comando, args, errore);
  voli[chiave] = { da: Date.now(), p };
  const r = await p;
  // Solo la voce di questo lancio: una promessa vecchia che torna dopo il rilancio di voloArturo() cancellava
  // o segnava appesa la voce del comando nuovo, ancora in volo (revisione del 7/12, #7325).
  if (voli[chiave]?.p !== p) return r;
  // appeso: la voce resta, con l'ora, così per ARTURO_PAUSA_MS nessuno ne lancia un altro
  if (r.errore === ARTURO_APPESO) voli[chiave] = { da: voli[chiave].da, appeso: Date.now() };
  else delete voli[chiave];
  return r;
}
async function arturoUnaVolta(comando, args, errore) {
  const t0 = Date.now();
  try {
    const c = await config();
    const [cmd, ...pre] = conBase(c);
    const r = await exec(cmd, [...pre, comando, ...args], { cwd: c.base, timeout: ARTURO_MAX_MS });
    if (r.code !== 0 && Date.now() - t0 >= ARTURO_MAX_MS - 1000) return { ok: false, errore: ARTURO_APPESO, codice: r.code };
    if (r.code !== 0) return { ok: false, errore: prima(r.stderr) || prima(r.stdout) || `uscita ${r.code}`, codice: r.code };
    if (!args.includes("--json")) return { ok: true, testo: prima(r.stdout) };
    return { ok: true, json: JSON.parse(r.stdout) };
  } catch (e) {
    return { ok: false, errore: Date.now() - t0 >= ARTURO_MAX_MS - 1000 ? ARTURO_APPESO : errore };
  }
}

export const todo = (args) => arturo("todo", args, "Non riesco a leggere i todo di Arturo.");

// Rispondi, Risolta e Scarta del velo: arturo note <verbo> <id> --chi <chi di arturo.json>. La CLI riscrive
// nota.json rileggendolo se è cambiato, e porta il gesto sul todo: velo e Claude chiudono con lo stesso codice.
export const gestoNota = async (verbo, id, testo) => {
  const t = String(testo ?? "").trim();
  return arturo("note", [verbo, id, "--chi", (await config()).chi, "--json", ...(t ? ["--", t] : [])],
    "Non riesco a scrivere la nota con arturo note.");
};

export const prima = (s) => (s ?? "").split("\n").map((x) => x.trim()).find(Boolean) ?? "";

// L'esito di uno script che risponde con una riga JSON (volta_sonda.py, teletrasporto.py): l'ultima riga
// che inizia con "{". Un'uscita vuota, una riga che non è JSON o un codice diverso da 0 senza `errore`
// sono un errore, col motivo che lo script ha scritto: prima un `{}` passava per un sì, e un gesto
// fallito non diceva niente (revisione dell'11/11/2026). Di un Python caduto conta l'ultima riga.
export function esito(r) {
  const righe = String(r?.stdout ?? "").split("\n").map((x) => x.trim()).filter((x) => x.startsWith("{"));
  let d = null;
  try { d = righe.length ? JSON.parse(righe[righe.length - 1]) : null; } catch { d = null; }
  if (d && typeof d === "object" && !Array.isArray(d) && (r?.code === 0 || d.errore)) return d;
  const caduto = String(r?.stderr ?? "").trim().split("\n").map((x) => x.trim()).filter(Boolean);
  const detto = d ? "" : prima(r?.stdout); // un JSON letto con un'uscita storta non è il motivo
  const motivo = /^Traceback/.test(caduto[0] ?? "") ? caduto[caduto.length - 1] : prima(r?.stderr) || detto;
  return { errore: (motivo || (r?.code ? `uscita ${r.code}` : "nessuna risposta")).slice(0, 200) };
}

// Lo slug come lo fa Arturo: la copia sola sta in sessioni.js (slug, progettoDi).
export { slug };

// Lo spazio che raccoglie le sessioni senza progetto (aggancia). Fino al 12/11/2026 si chiamava "Volta";
// dal 17/11/2026 "volta" è lo slug del progetto Volta (prima herdr-arturo), e uno spazio "Volta" è il suo.
export const SPAZIO_LIBERO = "Senza progetto";
export const libero = (nome) => slug(nome) === "senza-progetto";

// Uno spazio è un progetto se sta su questo computer, ha un nome scritto e non è lo spazio libero: quello
// non ha todo e non va fra i progetti della barra.
export const eProgetto = (s) => Boolean(s) && !s.machine && Boolean(s.named) && !libero(s.name);

// Il progetto dello spazio `s`, anche su un'altra macchina (#5802), o null. È quello del pannello Da fare: i todo
// si leggono da qui per nome, dovunque stia lo spazio. Con eProgetto, il pannello restava vuoto
// davanti a ogni sessione di un'altra macchina (20/12/2026).
export const progettoSpazio = (s) => (s?.named && !libero(s.name) ? slug(s.name) : null);

// La chiave di un progetto: un nome alternativo ("volta-celeste") porta alla chiave della scheda ("volta"),
// così il progetto trova il suo spazio e non uno che ha per nome l'alternativo (progettoDi di sessioni.js).
export const canonico = (nome) => progettoDi(nome, shared("arturo.progetti")).chiave;

// Lo spazio di Herdr di un progetto: quello su questo computer col nome del progetto, anche se lo spazio
// porta un nome alternativo ("herdr-arturo" o "volta-celeste" per volta). Lo spazio libero non è mai di un
// progetto. La mappa dei progetti si legge una volta.
// `macchina`: lo spazio del progetto su quella macchina di Herdr (aggancia, #5802), invece che qui.
// `progetti`: la mappa arturo.progetti già letta dal chiamante, per non copiarla di nuovo (#7033).
export function spazio(nome, macchina = null, progetti = undefined) {
  const m = progetti !== undefined ? progetti : shared("arturo.progetti");
  const k = progettoDi(nome, m).chiave;
  const dove = (s) => (macchina ? s.machine === macchina : !s.machine);
  return k ? spaces().find((s) => dove(s) && !libero(s.name) && progettoDi(s.name, m).chiave === k) : undefined;
}

// Lo spazio del progetto dovunque sia: quello di questo computer, altrimenti quello nel core di un'altra macchina.
export function spazioOvunque(nome, progetti = undefined) {
  const m = progetti ?? shared("arturo.progetti");
  return spazio(nome, null, m) ?? spaces().map((x) => x.machine).filter(Boolean).map((h) => spazio(nome, h, m)).find(Boolean);
}

export const PAROLE = {
  tu: "Tocca a te",
  decidi: "Decidi tu, poi fa Arturo",
  io: "Ci pensa Arturo",
  fermo: "Fermi",
};

// Il nome di un progetto per le persone: il titolo della fonte, altrimenti lo slug ripulito
// ("due-monti" → "Due monti", "uf" → "UF").
export function bello(p) {
  if (p?.titolo) return p.titolo;
  const s = String(p?.nome ?? p ?? "").replace(/\s*\((commessa|area):[^)]*\)\s*$/, "");
  if (/[A-Z]/.test(s)) return s;
  const parole = s.split(/[-_\s]+/).filter(Boolean).map((w) => (w.length <= 2 ? w.toUpperCase() : w));
  const t = parole.join(" ");
  return t ? t[0].toUpperCase() + t.slice(1) : "Senza nome";
}

// Il titolo di un todo come si legge: via le code tecniche (percorsi, opzioni, rimandi a piani).
export function titoloTodo(t) {
  let s = String(t ?? "");
  s = s.replace(/\s*\(([^()]*)\)/g, (m, dentro) => (/[\/~#]|--|https?:|\.(md|py|sh|js|json)\b/.test(dentro) || dentro.length > 48 ? "" : m));
  s = s.replace(/\s*(Piano|Vedi|Fonte|Rif\.?)\s+[~\/][^\s]*.*$/i, "");
  // Solo i percorsi veri (~/x, /a/b): un comando come /fine o una pagina come /en/ resta, è parte della frase.
  s = s.replace(/\s+(~\/|\/[\w.-]+\/[\w.-])[\w.\/-]*/g, "");
  s = s.replace(/\s+/g, " ").replace(/\s+([,.;:])/g, "$1").replace(/[\s,;:]+$/, "").trim();
  if (s.length > 140) s = s.slice(0, 140).replace(/\s+\S*$/, "") + "…";
  return s ? s[0].toUpperCase() + s.slice(1) : String(t ?? "");
}

// La frase di un progetto: prima la sessione viva, poi la riga scritta da Arturo, poi i conti.
export function frase(stato, p) {
  if (stato === "blocked") return { testo: "Ti aspetta", colore: "blocked" };
  if (stato === "working") return { testo: "Sta lavorando", colore: "working" };
  if (stato === "done") return { testo: "Ha finito", colore: "done" };
  if (p) {
    if (p.riga && !p.calcolato) return { testo: p.riga.replace(/\s+$/, ""), colore: "muted" };
    if (p.tu) return { testo: `${p.tu} todo ${p.tu > 1 ? "toccano" : "tocca"} a te`, colore: "muted" };
    if (p.decidi) return { testo: `${p.decidi} ${p.decidi > 1 ? "scelte aspettano" : "scelta aspetta"} te`, colore: "muted" };
    if (p.io) return { testo: "Va avanti con Arturo", colore: "muted" };
    if (p.fermo) return { testo: "Fermo", colore: "muted" };
  }
  if (stato === "idle") return { testo: "Aspetta un tuo comando", colore: "muted" };
  return { testo: "Niente da fare", colore: "dim" };
}

// La chiave di un progetto: lo slug per /inizio e per lo spazio di Herdr, altrimenti il nome.
export const chiave = (p) => slug(p.slug || p.nome);

// Un progetto può avere più nomi nella fonte dei task (la commessa e l'area: "gare (commessa:31)" e "gare"). La
// voce `v` li tiene tutti in `nomi` e somma i conti: prima restava il primo, e il pannello Da fare perdeva i todo
// degli altri (#7699). `nome` serve a scrivere: con più nomi è la chiave del progetto, perché gli altri possono essere
// di un progetto unito a questo, e il todo nuovo finirebbe lì (#7702). La riga scritta vince sulla calcolata.
function stessoProgetto(v, p, c) {
  v.nomi.push(p.nome);
  for (const g of ["tu", "decidi", "io", "fermo"]) v[g] += c?.[g] ?? 0;
  v.nome = v.chiave;
  if (v.calcolato && !p.calcolato && p.riga) { v.riga = p.riga; v.calcolato = false; }
}

// Più viste di `arturo todo` in una: i gruppi per tipo, senza doppioni, e i blocchi dei progetti in fila.
export function unisciViste(viste) {
  if (viste.length === 1) return viste[0];
  const visti = new Set();
  const gruppi = new Map();
  for (const g of viste.flatMap((v) => v?.gruppi ?? [])) {
    if (!gruppi.has(g.tipo)) gruppi.set(g.tipo, { ...g, todo: [] });
    for (const t of g.todo ?? []) if (!visti.has(t.id)) { visti.add(t.id); gruppi.get(g.tipo).todo.push(t); }
  }
  return { ...viste[0], gruppi: [...gruppi.values()], progetti: viste.flatMap((v) => v?.progetti ?? []) };
}

// I todo di un progetto, sotto tutti i suoi nomi, o di tutti i progetti con p = TUTTI (il pannello nel Direttore).
// Senza un progetto la vista è null.
export const TUTTI = "*";
export async function todoDi(p) {
  if (!p) return { ok: true, json: null };
  if (p === TUTTI) return todo(["--json"]);
  const v = shared("arturo.progetti")?.[p];
  const r = await Promise.all((v?.nomi ?? [v?.nome ?? p]).map((n) => todo(["--progetto", n, "--json"])));
  return r.find((x) => !x.ok) ?? { ...r[0], json: unisciViste(r.map((x) => x.json)) };
}

// Tutti i progetti: la vista di Arturo (titolo, categoria, riga), i conti per chi agisce, la memoria
// di Arturo (extra.memoria) e gli spazi aperti. Ogni voce: { chiave, titolo, categoria, riga, tu, decidi, io, fermo, stato, aperto }.
export function progetti(vista, extra = {}) {
  const per = new Map();
  const conti = new Map();
  for (const g of vista?.gruppi ?? []) for (const t of g.todo ?? []) {
    const c = conti.get(t.progetto) ?? { tu: 0, decidi: 0, io: 0, fermo: 0 };
    c[g.tipo] = (c[g.tipo] ?? 0) + 1;
    conti.set(t.progetto, c);
  }
  // La memoria di Arturo (extra.memoria, da arturo progetti): un nome alternativo porta alla voce del suo
  // progetto, così il nome di prima nella fonte dei task e lo slug negli handoff sono una riga sola.
  const memoria = Array.isArray(extra.memoria) ? extra.memoria : null;
  const capo = new Map();
  for (const m of memoria ?? []) for (const a of m.alias ?? []) capo.set(a, m.slug);
  for (const p of vista?.progetti ?? []) {
    const k = capo.get(chiave(p)) ?? chiave(p);
    if (!k) continue;
    if (per.has(k)) { stessoProgetto(per.get(k), p, conti.get(p.nome)); continue; }
    per.set(k, { ...p, nomi: [p.nome], ...(conti.get(p.nome) ?? { tu: 0, decidi: 0, io: 0, fermo: 0 }), chiave: k, titolo: bello(p), categoria: p.categoria || "" });
  }
  const conCategorie = [...per.values()].some((v) => v.categoria);
  // I progetti della memoria senza todo aperti: stato e prossimo passo vengono dall'ultimo handoff. Quelli
  // con l'ultimo handoff più vecchio di un mese vanno in fondo (ferma); una cartella che Arturo non
  // conosce ancora (niente handoff, niente riga, niente titolo) resta fra le "Altre cartelle".
  const limite = giorniPrima(vista?.oggi, FERMA_GG);
  for (const m of memoria ?? []) {
    if (!m?.slug) continue;
    const v = per.get(m.slug);
    // il titolo della memoria (scheda del progetto, poi fonte) vince sul nome ricavato dallo slug
    if (v) { v.alias = m.alias ?? []; v.data = m.data || ""; v.macchine = m.macchine ?? []; if (m.titolo) v.titolo = m.titolo; continue; }
    const noto = Boolean(m.handoff || m.riga || m.titolo);
    per.set(m.slug, { chiave: m.slug, nome: m.cartella ? m.nome : m.slug, titolo: m.titolo || bello(m.nome || m.slug),
      categoria: m.categoria || (noto || !conCategorie ? "" : "Altre cartelle"), riga: m.riga ?? "", calcolato: !m.riga,
      tu: 0, decidi: 0, io: 0, fermo: 0, cartella: Boolean(m.cartella), alias: m.alias ?? [], data: m.data || "", macchine: m.macchine ?? [],
      ferma: noto && Boolean(limite) && (m.data || "") < limite });
  }
  // Con un Arturo senza il comando: le cartelle della base dei progetti senza todo, come prima.
  for (const nome of memoria ? [] : extra.cartelle ?? []) {
    const k = slug(nome);
    if (!k || per.has(k)) continue;
    const st = extra.stati?.[nome] ?? extra.stati?.[k];
    per.set(k, { chiave: k, nome, titolo: bello(nome), categoria: conCategorie ? "Altre cartelle" : "", riga: st?.riga ?? "", calcolato: !st?.riga, tu: 0, decidi: 0, io: 0, fermo: 0, cartella: true });
  }
  const noti = shared("arturo.progetti");
  for (const s of spaces()) {
    if (!eProgetto(s)) continue;
    const k = progettoDi(s.name, noti).chiave;
    if (!per.has(k)) per.set(k, { chiave: k, nome: s.name, titolo: bello(s.name), categoria: "", tu: 0, decidi: 0, io: 0, fermo: 0 });
  }
  // Gli spazi si leggono una volta sola: spaces() attraversa il confine con Herdr, e chiamarlo due volte
  // per ognuna delle cento e più voci (cartelle della base comprese) sfora i 50 ms del render.
  const locali = new Map();
  for (const s of spaces()) if (!s.machine && !libero(s.name)) { const k = progettoDi(s.name, noti).chiave; if (!locali.has(k)) locali.set(k, s); }
  return [...per.values()]
    .map((v) => { const s = locali.get(v.chiave); return { ...v, stato: statoSpazio(s), aperto: Boolean(s) }; })
    // L'ordine non cambia da solo (23/11/2026, richiesta: "l'ordine dei progetti non deve cambiare"): per
    // titolo. Prima lo stato dello spazio (lavora, aspetta, finito), i todo e l'ultimo handoff lo rimescolavano
    // a ogni giro. Le sezioni restano: un progetto passa in Adesso quando apri il suo spazio.
    .sort((a, b) => a.titolo.localeCompare(b.titolo, "it") || a.chiave.localeCompare(b.chiave));
}

// Dopo quanti giorni dall'ultimo handoff un progetto senza todo aperti scende fra le ferme.
const FERMA_GG = 30;
export const FERME = "Ferme da più di un mese";

// La data di N giorni prima di `oggi` (AAAA-MM-GG), o "" se oggi non si legge.
export function giorniPrima(oggi, n) {
  const d = new Date(`${String(oggi ?? "").slice(0, 10)}T12:00:00Z`);
  if (Number.isNaN(d.getTime())) return "";
  d.setUTCDate(d.getUTCDate() - n);
  return d.toISOString().slice(0, 10);
}

// I progetti in sezioni: "Adesso" (conversazioni aperte), poi le categorie della fonte.
export function sezioni(lista) {
  const adesso = lista.filter((p) => p.aperto);
  const ferme = lista.filter((p) => !p.aperto && p.ferma);
  const resto = lista.filter((p) => !p.aperto && !p.ferma);
  const per = new Map();
  for (const p of resto) {
    const c = p.categoria || "Progetti";
    if (!per.has(c)) per.set(c, []);
    per.get(c).push(p);
  }
  const out = [];
  if (adesso.length) out.push({ titolo: "Adesso", progetti: adesso });
  const cat = [...per.entries()].sort((a, b) => (a[0] === "Altre cartelle") - (b[0] === "Altre cartelle") || (a[1].length === b[1].length ? a[0].localeCompare(b[0]) : b[1].length - a[1].length));
  if (cat.length === 1 && !adesso.length) out.push({ titolo: "I tuoi progetti", progetti: cat[0][1] });
  else for (const [c, l] of cat) out.push({ titolo: c, progetti: l });
  // In fondo e chiusa: la barra la apre con un clic.
  if (ferme.length) out.push({ titolo: FERME, progetti: ferme, chiusa: true });
  return out;
}

// La scheda di uno spazio che aggancia una sessione con claude attach (qui o via ssh): Herdr non la vede
// come un agente, perché nella scheda gira ssh o attach e non claude. { terminal, tab } oppure null.
// Prima la scheda attiva: lo spazio libero ne tiene più d'una, e la testata parla di quella che vedi.
// Una scheda dove gira un'interattiva di questa macchina (occupate) è la scheda di quella sessione, non
// dell'aggancio con cui è nata: su Windows Herdr non la vede come agente, e senza questo la testata
// mostrava lo stato di un'altra scheda dello spazio (12/11/2026).
// `host`: la macchina della sessione come la chiama Volta (#5644), o null se la scheda non la dice.
export function schedaAgganciata(s) {
  const tabs = new Set((s?.tabs ?? []).map((tb) => tb.id));
  const attiva = s?.tabs?.find((tb) => tb.active)?.id;
  const occupate = shared("arturo.volta.dove")?.occupate ?? {};
  for (const p of [...panes()].sort((a, b) => (b.tab === attiva) - (a.tab === attiva))) {
    if (!tabs.has(p.tab)) continue;
    const t = terminals().find((x) => x.address === p.terminal);
    const x = agganciaDi(t, p.terminal, occupate);
    if (x) return { terminal: p.terminal, tab: p.tab, ...x };
  }
  return null;
}

// La sessione che il terminale aggancia: { id, host }, o null. Prima l'interattiva che ci gira (occupate, chiave
// macchina:id), poi l'argv dell'aggancio. La macchina la dice l'etichetta, poi l'indirizzo della scheda (nel core di
// un'altra macchina l'aggancio è in locale); un argv senza ssh aggancia di qui. Un ssh senza etichetta non la dice.
function agganciaDi(t, indirizzo, occupate) {
  const da = (k) => ({ id: k.slice(k.indexOf(":") + 1), host: k.includes(":") ? k.slice(0, k.indexOf(":")) : "qui" });
  if (occupate[indirizzo]) return da(String(occupate[indirizzo]));
  const id = idAggancio(t?.argv);
  if (!id) return null;
  const e = String(etichettaVista(t) ?? "");
  return { id, host: e.endsWith(`:${id}`) ? da(e).host : macchinaIndirizzo(indirizzo) ?? (sshDi(t.argv) ? null : "qui") };
}

// Le schede di uno spazio dove c'è Claude, l'attiva per prima (Lavoraci, #5485): { terminale, a } per un
// agente di Herdr, { terminale, g } per una scheda che aggancia una sessione (g come schedaAgganciata).
// Un agente che panes() non mostra (un core di un'altra macchina) va in fondo, col suo indirizzo.
export function schedeDiClaude(s) {
  const tabs = new Set((s?.tabs ?? []).map((tb) => tb.id));
  const attiva = s?.tabs?.find((tb) => tb.active)?.id;
  const occupate = shared("arturo.volta.dove")?.occupate ?? {};
  const qui = agents().filter((x) => x.space === s?.id);
  const terminale = (ind) => terminals().find((x) => x.address === ind) ?? { address: ind };
  const out = [];
  for (const p of [...panes()].sort((x, y) => Number(y.tab === attiva) - Number(x.tab === attiva))) {
    if (!tabs.has(p.tab)) continue;
    const t = terminale(p.terminal);
    const a = qui.find((x) => x.address === p.terminal);
    const x = a ? null : agganciaDi(t, p.terminal, occupate);
    if (a) out.push({ terminale: t, a });
    else if (x) out.push({ terminale: t, g: { terminal: p.terminal, tab: p.tab, ...x } });
  }
  for (const a of qui) if (!out.some((x) => x.a === a)) out.push({ terminale: terminale(a.address), a });
  return out;
}

// Gli stati di Volta (aspetta, lavora, ferma, errore) nelle parole di Herdr, per la barra e la testata.
// Un errore non ha una parola di Herdr: resta senza stato, e Volta lo mostra nel suo elenco.
// È l'inverso di DA_HERDR (sessioni.js): chi cambia una delle due tabelle cambia anche l'altra.
const DA_VOLTA = { aspetta: "blocked", lavora: "working", ferma: "idle" };

// Lo stato della sessione agganciata nella scheda `g` (schedaAgganciata). Prima quello che Herdr legge
// sulla scheda, se lì un agente dice di essere Claude Code (app=claude-code, l'OSC che l'aggancio scrive
// dal 25/11, #5587): arriva subito, mentre Volta rilegge ogni 30 s. Poi l'ultima lettura di Volta
// (shared arturo.volta.stati di statiCorti, per macchina:id). null se nessuno dei due la vede. Se la scheda non dice la
// macchina vale la copia che non è ferma.
export function statoAgganciata(g) {
  const a = g?.terminal ? agents().find((x) => x.address === g.terminal && x.app === "claude-code") : null;
  if (a?.status) return a.status;
  if (!g?.id) return null;
  const stati = shared("arturo.volta.stati") ?? {}, id = g.id.slice(0, 8);
  const l = g.host ? [stati[`${g.host}:${id}`]] : Object.keys(stati).filter((k) => k.endsWith(`:${id}`)).map((k) => stati[k]);
  return DA_VOLTA[(l.find((x) => x?.stato && x.stato !== "ferma") ?? l.find((x) => x?.stato))?.stato] ?? null;
}

// Le sessioni di questa macchina nell'ultima lettura di Volta: { <id corto>: aspetta|lavora|ferma|errore }.
// La barra le guarda come guarda gli agenti di Herdr, che non vedono le sessioni in background.
export function statiQui() {
  const out = {};
  for (const [k, v] of Object.entries(shared("arturo.volta.stati") ?? {})) if (k.startsWith("qui:")) out[k.slice(4)] = v?.stato;
  return out;
}

// Lo stato della scheda aperta di uno spazio, per la testata (12/11/2026 notte): quello di Volta se la
// scheda aggancia una sessione (Herdr lì vede solo attach o ssh, e il suo stato resta vecchio), poi
// quello di Herdr per la scheda, e solo per ultimo quello dello spazio, che somma tutte le schede: uno
// spazio "ti aspetta" se una sola scheda aspetta, e la testata lo diceva sopra una sessione che lavorava.
export function statoScheda(s, tab) {
  if (!s) return null;
  const g = schedaAgganciata(s);
  const volta = g && g.tab === tab?.id ? statoAgganciata(g) : null;
  return volta ?? tab?.status ?? s.status ?? null;
}

// Lo stato di uno spazio: quello di Herdr, oppure, per una scheda che aggancia una sessione in background
// (dove Herdr non vede un agente), quello che legge Volta. Lo usano barra e todo.
export function statoSpazio(s) {
  if (!s) return null;
  return s.status ?? statoAgganciata(schedaAgganciata(s));
}

// Le sessioni di tutte le macchine come le elenca Volta (sessioni.json in cacheVolta(), scritto da
// volta_sonda.py ogni 30 s), chiuse comprese: la ricerca di ⌘K (apri.js) le legge da qui, perché la
// finestra è un'altra copia del mod e non vede l'elenco della barra. Senza file: [].
export async function sessioniVolta() {
  return (await elencoVolta()).sessioni;
}

// L'elenco intero di Volta ({ macchine, sessioni }), l'unica lettura del file (#6911) oltre a quella della barra (leggi
// di volta.js, che lo tiene in memoria e lo rilegge quando cambia): le macchine portano `nascita` quando non fanno
// partire sessioni (riparteAlClic di sessioni.js). Vuoto se il file non si legge.
export async function elencoVolta() {
  try {
    const d = normalizza(JSON.parse((await readTextFile(`${cacheVolta()}/sessioni.json`)) ?? "{}"));
    return { macchine: d.macchine, sessioni: d.sessioni };
  } catch {
    return { macchine: [], sessioni: [] };
  }
}

// Le altre macchine dove può nascere una sessione: quelle con Claude nell'elenco di Volta, che volta.js
// pubblica in shared arturo.volta.macchine a ogni lettura: [{ host, macchina, giu }].
export const altreMacchine = () => {
  const l = shared("arturo.volta.macchine");
  return Array.isArray(l) ? l.filter((m) => m && !m.questa && m.host) : [];
};

// Dove nasce una sessione nuova (#5172 passo 4): "qui" oppure il nome di una macchina di Herdr, scelto
// nella riga "Nasce su" (shared arturo.dove). Una macchina che Volta non elenca più torna "qui".
export const dove = () => {
  const d = shared("arturo.dove");
  return typeof d === "string" && altreMacchine().some((m) => m.host === d) ? d : "qui";
};

// Porta davanti la scheda che mostra un terminale. false se nessun pannello lo mostra: chi chiama ripiega.
export function mostra(indirizzo) {
  const p = panes().find((x) => x.terminal === indirizzo);
  if (!p) return false;
  const sp = spaces().find((x) => x.tabs.some((tb) => tb.id === p.tab));
  if (sp) { run("space.select", { id: sp.id }); run("tab.select", { id: p.tab }); }
  run("pane.focus", { terminal: indirizzo });
  return true;
}

// L'id sta su due macchine nell'ultima lettura di Volta (statiCorti, shared arturo.volta.stati): allora
// un'etichetta vecchia col solo id non dice quale copia aggancia la scheda (etichettaDice di sessioni.js).
const ambiguo = (s, stati = shared("arturo.volta.stati")) => Boolean(stati?.[chiaveSessione(s)]?.doppio);

// La fotografia di pannelli, terminali e chiavi condivise per schedeDi (#7020, 1/12/2026). Ogni shared()
// copia la chiave intera, e schedeDi la leggeva per ogni coppia sessione e terminale: con molte sessioni il
// tratto di leggi superava i 500 ms che Herdr concede, e veniva interrotto. Fuori da conFoto schedeDi legge
// dal vivo, una volta per chiamata. Dentro conFoto (chi chiama schedeDi per ogni sessione in un giro) legge
// una volta sola; chi cambia una di quelle chiavi dentro il giro chiama scordaFoto, e il resto legge dal vivo.
// La foto porta l'ora dello scatto (#7132, 2/12/2026): QuickJS interrompe un turno oltre i 500 ms senza
// eseguire i finally, e la foto restava piena per sempre. Una foto più vecchia di FOTO_MS non vale più.
let foto = null;
export const FOTO_MS = 1000;
export function scordaFoto() { foto = null; }
const fotoViva = () => {
  if (foto && !(Date.now() - foto.da < FOTO_MS)) foto = null;
  return foto;
};
const leggiFoto = () => ({
  da: Date.now(),
  visti: new Set(panes().map((p) => p.terminal)),
  terminali: terminals(),
  tolti: shared("arturo.volta.tolti") ?? {},
  occupate: shared("arturo.volta.dove")?.occupate ?? {},
  stati: shared("arturo.volta.stati") ?? {},
  // schedeDi per sessione dentro la fotografia (#7077): idsGiro e ordinaAgentiOra la chiedevano due volte
  // per ogni sessione, e ognuna scorre tutti i terminali
  schede: new WeakMap(),
});
export function conFoto(fn) {
  if (fotoViva()) return fn();
  foto = leggiFoto();
  try { return fn(); } finally { foto = null; }
}

// Un argv come riga di comando per la shell di una scheda: fra apici ciò che non è una parola semplice.
// Su Windows la shell della scheda è PowerShell (il programma ha un percorso come C:\...): lì una riga
// che comincia con una stringa fra apici è un'espressione, e gli argomenti dopo danno ParserError
// ("Token imprevisto '-t'"). Serve l'operatore & e gli apici di PowerShell, dove ' si scrive ''.
export const comando = (argv) => {
  const a = (argv ?? []).map(String);
  if (percorsoWindows(a[0])) return "& " + a.map((x) => `'${x.replace(/'/g, "''")}'`).join(" ");
  return a.map((x) => (/^[\w@%+=:,./-]+$/.test(x) ? x : `'${x.replace(/'/g, `'\\''`)}'`)).join(" ");
};

// I terminali che agganciano la sessione e che un pannello mostra: per etichetta, poi per argv.
// Quelli di questa macchina e, dal 16/11/2026 (#5802), quelli del core della macchina della sessione
// ("studio/t21"), dove la scheda aggancia in locale: le schede di un'altra macchina valgono solo per le
// sessioni di quella macchina (etichettaVista, agganciataDa). Chiudere, staccare e mandare in congedo resta
// di chi l'ha aperta (mie). Un terminale che Volta ha appena chiuso (segnaTolto) non conta: Herdr lo elenca
// ancora per un attimo, e dopo Sposta la sessione arrivata ha lo stesso id della partita, quindi la
// scheda vecchia passava per la nuova e la nuova non si apriva (13/11/2026, #5537).
export function schedeDi(s) {
  if (!s?.id) return [];
  const f = fotoViva();
  const g = f?.schede.get(s);
  if (g) return g.slice();
  const { visti, terminali, tolti, occupate, stati } = f ?? leggiFoto();
  const casa = s.host ?? "qui";
  const l = terminali.filter((x) => visti.has(x.address) && [null, casa].includes(macchinaIndirizzo(x.address)) && !occupataDaAltra(x, s, occupate) &&
    !(tolti[x.address] && Date.now() - tolti[x.address] < TOLTI_MS));
  const amb = ambiguo(s, stati);
  const dice = (x) => etichettaDice(etichettaVista(x), s, amb);
  const etichetta = l.filter((x) => dice(x) === true);
  const r = etichetta.concat(l.filter((x) => !etichetta.includes(x) && dice(x) === null && agganciataDa(x.argv, s, x.address)));
  f?.schede.set(s, r.slice());
  return r;
}

// Le schede della sessione aperte da questa finestra (mia di sessioni.js): quelle che chiude, stacca e
// manda in congedo. Una scheda aperta dalla finestra di un'altra macchina la guarda quella: se la chiudesse
// questa, l'altra la vedrebbe sparire e manderebbe la sessione in congedo una seconda volta.
export function mie(s) {
  const io = ioQui();
  return schedeDi(s).filter((t) => mia(t, io, shared("arturo.volta.macchine")));
}

// Il nome di questa macchina per il segno delle schede (SEGNO_DA di sessioni.js), dall'elenco che volta.js
// pubblica in shared arturo.volta.macchine. null prima della prima lettura: le schede restano qui, con ssh.
export function ioQui() {
  const l = shared("arturo.volta.macchine");
  const q = Array.isArray(l) ? l.find((m) => m?.questa && m.macchina) : null;
  return q ? nomeFile(q.macchina) : null;
}

// I terminali di questa macchina che agganciano la sessione fuori dalla finestra: il core li tiene e
// nessun pannello li mostra. È una finestra del Terminale aperta col lanciatore volta-claude
// (hc run sh -c "claude attach <id>"). Vuoto se la sessione ha già una scheda qui (schedeDi): il clic
// porta davanti quella, e ogni altro terminale che la aggancia è per forza fuori dai pannelli. Senza
// questo controllo il clic apre un secondo aggancio, e i due si contendono la larghezza del terminale.
// Una scheda aperta dalla finestra di un'altra macchina (non mie) non conta come scheda di qui, e i terminali
// che un pannello mostra non sono mai fuori: così il Terminale fuori si trova e si stacca anche quando
// la sessione ha la scheda di un'altra finestra in questo core (#5811, 17/11/2026).
export function altrove(s) {
  if (!s?.id || mie(s).length) return [];
  const visti = new Set(panes().map((p) => p.terminal));
  const occupate = shared("arturo.volta.dove")?.occupate;
  const amb = ambiguo(s);
  return terminals().filter((x) => !String(x.address).includes("/") && !visti.has(x.address) && (x.state ?? "live") === "live" &&
    !occupataDaAltra(x, s, occupate) && suaScheda(x, s, amb));
}

// Nel terminale gira adesso un'altra sessione interattiva (occupanti di sessioni.js, che volta.js mette
// in shared arturo.volta.dove.occupate): etichetta e argv di nascita non valgono più. Il clic non la
// porta davanti, non ci scrive l'aggancio e non la chiude come se fosse sua.
function occupataDaAltra(x, s, occupate = shared("arturo.volta.dove")?.occupate) {
  const k = occupate?.[x.address];
  return Boolean(k) && k !== chiaveSessione(s);
}

// Stacca quei terminali: chiude l'aggancio, la sessione continua in background. Torna quanti erano.
export function stacca(s) {
  const l = altrove(s);
  for (const t of l) { segnaTolto(t.address); run("terminal.kill", { terminal: t.address }); }
  return l.length;
}

// Gli handoff delle macchine che non rispondono (salvaHandoff di volta.js): ~/.cache/volta-handoff per la
// finestra vera, <appHome>/cache/volta-handoff per una copia di prova. Fuori da cacheVolta(): un file
// nuovo lì fa rileggere l'elenco. giu.json tiene l'ora della caduta di ogni macchina fra una ricarica
// del mod e l'altra. writeTextFile vuole la cartella: la crea il Python di arturo.json.
export const cartellaHandoff = () => cacheVolta("volta-handoff");
export const nomeFile = (x) => String(x ?? "").replace(/[^\w.-]+/g, "-").replace(/^-+|-+$/g, "") || "senza-nome";
export async function creaCartella(cartella, py) {
  try { await exec(py ?? (await config()).python, ["-c", "import os,sys; os.makedirs(sys.argv[1], exist_ok=True)", cartella], { timeout: tettoDi("riga") }); }
  catch (e) { registra("cartella", { esito: "errore", errore: String(e?.message ?? e).slice(0, 120) }); }
}
export async function leggiGiu() {
  try { const d = JSON.parse((await readTextFile(`${cartellaHandoff()}/giu.json`)) ?? "{}"); return d && typeof d === "object" ? d : {}; }
  catch { return {}; }
}
// Il giudice voluto dall'ultimo G dell'Orchestratore (22/11/2026): { stato, quando, mancanti }, con gli host che
// G non ha raggiunto. rimettiGiudice di giudice.js lo rimette su quelle macchine quando tornano. Sta accanto a giu.json.
export async function leggiGiudiceVoluto() {
  try { const d = JSON.parse((await readTextFile(`${cartellaHandoff()}/giudice.json`)) ?? "null"); return d && typeof d === "object" ? d : null; }
  catch { return null; }
}
export async function scriviGiudiceVoluto(voluto, py) {
  const file = `${cartellaHandoff()}/giudice.json`;
  try {
    await creaCartella(cartellaHandoff(), py);
    const prima = await readTextFile(file).catch(() => null);
    await writeTextFile(file, JSON.stringify(voluto), prima ?? null);
  } catch { /* un'altra finestra l'ha scritto nel frattempo: vale il suo */ }
}
export async function scriviGiu(giu, py) {
  const file = `${cartellaHandoff()}/giu.json`;
  try {
    await creaCartella(cartellaHandoff(), py);
    const prima = await readTextFile(file).catch(() => null);
    await writeTextFile(file, JSON.stringify(giu), prima ?? null);
  } catch { /* un'altra finestra l'ha scritto nel frattempo: vale il giro dopo */ }
}

// Stacca l'aggancio di una scheda ferma e lascia la scheda (F3.2 di #5587, daStaccare di sessioni.js):
// Ctrl+Z, che claude attach legge come "torna alla shell". La sessione continua, la bozza resta, e
// all'uscita claude attach spegne mouse, schermo alternativo e tastiera kitty. Un segnale invece (TERM,
// HUP, INT) lo chiude senza spegnerli, e la shell riceverebbe il mouse come testo (prova del 14/11/2026).
// Il tasto parte solo se in primo piano gira davvero l'aggancio di `s` (anche dentro ssh): mai dentro
// un altro programma, a cui Ctrl+Z sospenderebbe il lavoro. Su Windows il primo piano resta pwsh:
// lì decide lo schermo, come in nuda(). Torna { ok }, { gia } se la scheda ha già la shell, o { errore }.
const STACCO_ATTESA = 500, STACCO_MAX_MS = 8000;
export async function staccaAggancio(indirizzo, s) {
  let d;
  try {
    const r = await hc(["get", indirizzo, "--json"]);
    if (r.code !== 0) return { errore: "la scheda non risponde" };
    d = JSON.parse(r.stdout);
  } catch (e) {
    return { errore: String(e?.message ?? e).slice(0, 120) };
  }
  if (d.state !== "live") return { errore: "la scheda non è viva" };
  if (shellPowerShell(d.argv?.[0])) {
    if (await nuda(indirizzo)) return { gia: true };
    if (!agganciataDa(d.argv, s, indirizzo)) return { errore: "la scheda non è nata per agganciare questa sessione" };
  } else {
    const f = d.foreground;
    if (!f || f.pid === d.pid) return { gia: true };
    if (!agganciataDa(f.argv, s, indirizzo)) return { errore: "in primo piano non c'è l'aggancio di questa sessione" };
  }
  const k = await hc(["keys", indirizzo, "ctrl+z"]);
  if (k.code !== 0) return { errore: "il tasto non arriva alla scheda" };
  // la shell torna in circa un secondo con un aggancio fresco, ma alla prova vera del 14/11 (sessione
  // ferma da 45 minuti) non era tornata dopo 1,5 s: si guarda più volte, fino a STACCO_MAX_MS
  for (let t = 0; t < STACCO_MAX_MS; t += STACCO_ATTESA) {
    await pausa(STACCO_ATTESA);
    if (await nuda(indirizzo)) return { ok: true };
  }
  return { errore: "claude attach non si è staccato" };
}

// I terminali che chiude Volta stessa (Stacca, Sposta, Cambia progetto, Chiudi del menu): la guardia del
// congedo (congedo.js, sparite() di sessioni.js) non li prende per una scheda chiusa da chi usa la finestra.
// In shared: le schede le chiude la barra, ma un comando può arrivare da un'altra copia del mod.
export function segnaTolto(indirizzo) {
  const ora = Date.now();
  const prima = shared("arturo.volta.tolti") ?? {};
  const tieni = Object.fromEntries(Object.entries(prima).filter(([, t]) => ora - t < 120000));
  setShared("arturo.volta.tolti", { ...tieni, [indirizzo]: ora });
  scordaFoto();
}

// Le schede di questa macchina che agganciano una sessione in background dell'elenco, con la sessione:
// { indirizzo: { sessionId, id, host, macchina, cartella, titolo } }. Conta solo il terminale vivo che un
// pannello mostra, come schedeDi: panes() di Herdr elenca i pannelli di ogni spazio e di ogni scheda, quindi
// cambiare spazio non chiude niente. Un terminale del core senza pannello (un claude attach aperto con
// hc run, o col lanciatore volta-claude) non è una scheda: chiuderlo non manda la sessione in congedo
// (#5630). Per etichetta, poi per argv (come schedeDi), con la macchina: lo stesso id su due macchine è di
// due sessioni (#5634). Dal 16/11/2026 (#5802) solo le schede aperte da questa finestra (mia), anche nel
// core di un'altra macchina: quella che ha aperto un'altra finestra la guarda l'altra.
export function schedeAgganciate(sessioni) {
  const out = {};
  // anche le righe vecchie (macchina che non risponde): la scheda resta aperta, e senza la sua riga
  // la guardia del congedo la prenderebbe per chiusa
  const fondo = (sessioni ?? []).filter((s) => s.tipo === "background" && s.id);
  const dentro = occupanti(sessioni);
  const visti = new Set(panes().map((p) => p.terminal));
  const io = ioQui();
  const mm = shared("arturo.volta.macchine");
  // gli id su più macchine una volta per giro (#6711), non una per sessione e per scheda
  const due = doppi(sessioni);
  for (const x of terminals()) {
    if (!visti.has(x.address) || !mia(x, io, mm) || (x.state ?? "live") !== "live" || dentro[x.address]) continue;
    const e = etichettaVista(x);
    const dice = (y) => etichettaDice(e, y, due.has(y.id));
    const s = fondo.find((y) => dice(y) === true) ?? fondo.find((y) => dice(y) === null && agganciataDa(x.argv, y, x.address));
    if (s) out[x.address] = { sessionId: s.sessionId, id: s.id, host: s.host, macchina: s.macchina, questa: Boolean(s.questa), cartella: s.cartella ?? null, titolo: titolo(s) };
  }
  return out;
}

// Il primo tempo del congedo: volta_sonda.py congeda (stop, poi la ripresa con /fine) sulla macchina della
// sessione. { ok } oppure { errore }. Attese: ATTESA_AZIONE più ATTESA_SERVIZIO più ATTESA_NASCITA.
export async function congedaSessione(c) {
  const cfg = await config();
  try {
    const r = await exec(cfg.python, [cfg.volta, ...entroDi("congeda"), "congeda", c.host ?? "qui", c.id, c.sessionId, ...(c.cartella ? ["--cartella", c.cartella] : []), ...(c.auto ? ["--auto"] : [])], { timeout: tettoDi("congeda") });
    return esito(r);
  } catch (e) {
    // `irraggiungibile` (#6904): la macchina non ha risposto, /fine non è partito e il congedo riprova
    return { errore: `${c.macchina ?? nomeMacchina(c.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})`, irraggiungibile: true };
  }
}

// La scheda è rimasta con la shell nuda: claude attach è uscito (sessione fermata altrove, connessione
// caduta, servizio spento) e Herdr ha lasciato la shell che lo aveva lanciato. Si riconosce dal programma
// in primo piano: è la shell del terminale (stesso pid) e non ha più l'argv con cui è nata, cioè ha già
// passato il comando. Mentre la shell si sta ancora avviando l'argv è quello di nascita: non è nuda.
// Su Windows (scheda con PowerShell) il primo piano resta sempre pwsh, con un percorso diverso
// dall'argv di nascita: il confronto la darebbe nuda anche con claude attach acceso, e il rilancio
// scriverebbe il comando dentro Claude come un messaggio. Lì decide lo schermo: è nuda solo se l'ultima
// riga è il prompt di PowerShell (promptPowerShell di sessioni.js).
export async function nuda(indirizzo) {
  try {
    const r = await hc(["get", indirizzo, "--json"]);
    if (r.code !== 0) return false;
    const d = JSON.parse(r.stdout);
    if (shellPowerShell(d.argv?.[0])) {
      if (d.state !== "live") return false;
      const s = await hc(["read", indirizzo]);
      return s.code === 0 && promptPowerShell(s.stdout);
    }
    // la shell rimessa dal core al riavvio ha l'argv di una shell semplice (#7228): nuda anche così
    return d.state === "live" && shellNuda(d.argv, d.pid, d.foreground);
  } catch (e) {
    registra("nuda", { esito: "eccezione", errore: String(e?.message ?? e) });
    return false;
  }
}

// Il registro eventi (#5549): gli eventi della finestra si accodano qui e svuotaRegistro li scrive a lotti
// con volta_registro.py, nel registro di questa macchina accanto a quelli della sonda. Un lotto resta sotto
// REGISTRO_LOTTO caratteri: exec di Herdr non ha stdin e su Windows la riga di comando ha un tetto. La coda
// tiene al più REGISTRO_CODA eventi: se il Python non parte, i più vecchi si perdono e Volta va avanti.
const REGISTRO_LOTTO = 6000, REGISTRO_CODA = 300;
const codaRegistro = [];
let registroInCorso = false;
export function registra(evento, campi = {}) {
  codaRegistro.push({ t: Date.now(), fonte: "finestra", evento, ...campi });
  if (codaRegistro.length > REGISTRO_CODA) codaRegistro.splice(0, codaRegistro.length - REGISTRO_CODA);
}
export function lottiRegistro(coda, tetto = REGISTRO_LOTTO) {
  const lotti = [];
  let lotto = [], n = 2;
  for (const e of coda) {
    const l = JSON.stringify(e).length + 1;
    if (l + 2 > tetto) continue; // un evento troppo lungo da solo non entra mai: si scarta
    if (n + l > tetto) { lotti.push(lotto); lotto = []; n = 2; }
    lotto.push(e);
    n += l;
  }
  if (lotto.length) lotti.push(lotto);
  return lotti;
}
// Le righe di routine (il debug e il giro andato bene) sono quasi tutto il registro: da sole aspettano
// ROUTINE_MS, o ROUTINE_RIGHE righe, perché ogni scrittura avvia un Python (#7036 P9, 16/12/2026). Ogni altra
// riga (un gesto, un avviso, un errore) parte al primo battito e porta con sé quelle in coda.
const ROUTINE_MS = 600000, ROUTINE_RIGHE = 150;
export function daScrivere(coda, ora = Date.now()) {
  if (!coda.length) return false;
  return coda.length >= ROUTINE_RIGHE || ora - coda[0].t >= ROUTINE_MS ||
    coda.some((e) => e.livello !== "debug" && !(e.evento === "giro" && e.esito === "ok"));
}
export async function svuotaRegistro(py) {
  // una scrittura che non torna non ferma il registro per sempre: dopo due tetti si riparte (19/11/2026)
  if (registroInCorso && Date.now() - registroInCorso < 2 * tettoDi("registro")) return;
  if (!daScrivere(codaRegistro)) return;
  const mio = (registroInCorso = Date.now());
  const coda = codaRegistro.splice(0, codaRegistro.length);
  // Un lotto che fallisce perde solo i suoi eventi: prima il primo errore saltava anche i lotti dopo, già tolti
  // dalla coda (revisione del 7/12, #7325).
  try {
    for (const lotto of lottiRegistro(coda)) {
      try {
        await exec(py, [`${appHome()}/mods/arturo/volta_registro.py`, ...entroDi("registro"), "scrivi", "--righe", JSON.stringify(lotto)], { timeout: tettoDi("registro") });
      } catch { /* il registro non ferma Volta */ }
    }
  } finally {
    if (registroInCorso === mio) registroInCorso = false;
  }
}
// Un errore da mostrare (#7140): a schermo va una frase che si capisce, il messaggio grezzo va qui, nel registro. Ogni
// parte e ogni finestra ha la sua coda, e la barra scrive solo la propria: per questo la riga parte subito.
export async function annota(dove, errore) {
  registra("errore mostrato", { azione: dove, errore: String(errore?.message ?? errore ?? ""), livello: "errore" });
  try { await svuotaRegistro((await config()).python); } catch { /* senza Python la riga aspetta il giro dopo */ }
}

// L'orologio del mod: cx.sleep del contesto che main.js riceve in init e che vale anche dopo un await
// (#5579, 14/11/2026). Prima ogni attesa lanciava un processo Python, fino a dieci per apertura, e senza
// Python la ricerca della scheda finiva subito. Senza orologio, o con il contesto di una copia ricaricata
// che non vale più, resta l'attesa con Python.
/** @type {((ms: number) => Promise<void>) | null} */
let orologio = null;
/** @param {((ms: number) => Promise<void>) | null} f */
export function impostaDormi(f) { orologio = typeof f === "function" ? f : null; }

export async function pausa(ms) {
  if (orologio) {
    try { return await orologio(ms); } catch (e) { orologio = null; registra("pausa", { esito: "orologio", errore: String(e instanceof Error ? e.message : e) }); }
  }
  try {
    const c = await config();
    await exec(c.python, ["-c", "import sys,time;time.sleep(float(sys.argv[1]))", String(ms / 1000)], { timeout: ms + 10000 });
  } catch (e) { registra("pausa", { esito: "eccezione", errore: String(e?.message ?? e) }); /* senza Python si va avanti senza attesa */ }
}

// Il nome di una macchina di "Nasce su" per le persone: "qui" è il nome vero di questa macchina, letto
// dall'elenco che volta.js pubblica (nomeMacchina di sessioni.js).
export const nomeMacchina = (m) => nomeMacchinaDi(m, shared("arturo.volta.macchine"));

// I nomi dati da Volta alle schede (daRinominare di sessioni.js, #6339): il `visti` del giro, su disco, così
// una ricarica del mod non li dimentica. Senza file, o con un file rotto: {}.
const fileNomiSchede = () => `${cacheVolta()}/nomi-schede.json`;
export async function leggiNomiSchede() {
  try {
    const d = JSON.parse((await readTextFile(fileNomiSchede())) ?? "{}");
    return d && typeof d === "object" && !Array.isArray(d) ? d : {};
  } catch { return {}; }
}

// Scrive `visti` solo se è cambiato dal file letto; false se non ci è riuscita (resta quello in memoria).
export async function salvaNomiSchede(visti) {
  try {
    const prima = await readTextFile(fileNomiSchede()).catch(() => null);
    const dati = JSON.stringify(visti ?? {});
    if (prima !== dati) await writeTextFile(fileNomiSchede(), dati, prima ?? null);
    return true;
  } catch { return false; }
}

// Chiude le schede che agganciano la sessione: la prima metà di "Chiudi", prima di claude stop. La
// scheda intera se dentro c'è solo quel terminale, altrimenti il solo terminale: i pannelli accanto
// restano. Solo quelle aperte da questa finestra (mie), anche nel core di un'altra macchina. Torna quante ne ha chiuse.
export function chiudiSchede(s) {
  let n = 0;
  for (const t of mie(s)) {
    if (!panes().some((x) => x.terminal === t.address)) continue;
    segnaTolto(t.address);
    chiudiTerminale(t.address);
    n++;
  }
  return n;
}

// confirmed: sull'ultima scheda di uno spazio Herdr chiederebbe "Close space?", e annullare lasciava
// la scheda aperta col congedo già partito (12/11/2026)
function chiudiTerminale(indirizzo) {
  const p = panes().find((x) => x.terminal === indirizzo);
  if (!p) return;
  if (panes().filter((x) => x.tab === p.tab).length === 1) run("tab.close", { id: p.tab, confirmed: true });
  else run("terminal.kill", { terminal: indirizzo });
}

// ⌘W su una scheda di un'altra finestra che nessuno guarda (#7302, 6/12/2026): la scheda di una sessione
// della macchina A, aperta dalla finestra della macchina B spenta e chiusa dalla macchina C. Nessuno l'avrebbe
// vista sparire, e la sessione restava accesa. Vale se la scheda è senza segno, o se la macchina del segno non risponde o non
// è nota: le stesse regole di chiudiAltrui. Allora la chiude questa finestra, segnata tolta, e fa lei il congedo.
export function chiudiOrfana(t) {
  if (!t?.address) return false;
  if (mia(t, ioQui(), shared("arturo.volta.macchine") ?? []) || !senzaPadrone(t)) return false;
  segnaTolto(t.address);
  chiudiTerminale(t.address);
  return true;
}

// La finestra che ha aperto la scheda non la guarda: la scheda è senza segno, o la macchina del segno non
// risponde o non è nota.
function senzaPadrone(t) {
  const mm = shared("arturo.volta.macchine") ?? [];
  const giu = new Set(mm.filter((m) => m?.giu && m.macchina).map((m) => nomeFile(m.macchina)));
  const note = new Set(mm.filter((m) => m?.macchina).map((m) => nomeFile(m.macchina)));
  const da = daDi(t.argv) ? segnoCanonico(daDi(t.argv), mm) : null;
  if (da && !giu.has(da) && note.has(da)) return false;
  return true;
}

// Gli indirizzi dei terminali `l` che questa finestra può chiudere da sola (#7482): i suoi e quelli senza
// padrone. Senza il nome di questa macchina, nessuno.
export function chiudibili(l) {
  const io = ioQui();
  const mm = shared("arturo.volta.macchine") ?? [];
  return new Set(io ? (l ?? []).filter((t) => mia(t, io, mm) || senzaPadrone(t)).map((t) => t.address) : []);
}

// Chiude la scheda rimasta con la sola shell di una sessione finita (#7482): solo se è nuda davvero e nessuno
// ci ha scritto (shellIntatta). Lo spazio rimasto vuoto se ne va con l'ultima scheda. true se l'ha chiusa.
export async function chiudiVuota(indirizzo) {
  if (!(await nuda(indirizzo))) return false;
  const r = await hc(["read", indirizzo]);
  if (r.code !== 0 || !shellIntatta(r.stdout)) return false;
  segnaTolto(indirizzo);
  chiudiTerminale(indirizzo);
  return true;
}

// Chiudi del menu su una sessione con la scheda aperta dalla finestra di un'altra macchina (#5811, 17/11/2026):
// prima questa finestra mandava la sessione in congedo e la scheda dell'altra restava aperta. Ora chiude anche
// quella scheda, senza segnarla tolta: la finestra che l'ha aperta la vede sparire e manda lei la sessione in
// congedo (guardaSchede di congedo.js), come col ⌘W. Due congedi farebbero due /fine. Se la macchina di una di
// quelle finestre non risponde, nessuno vedrebbe sparire la scheda: allora non chiude niente e torna 0, e il
// congedo lo fa questa finestra. Una scheda senza segno nel core di un'altra macchina non la guarda nessuno: si
// chiude come una di qui. Torna quante schede di altre finestre ha chiuso.
export function chiudiAltrui(s) {
  const io = ioQui();
  const mm = shared("arturo.volta.macchine") ?? [];
  const l = schedeDi(s).filter((t) => !mia(t, io, mm));
  const giu = new Set(mm.filter((m) => m?.giu && m.macchina).map((m) => nomeFile(m.macchina)));
  const note = new Set(mm.filter((m) => m?.macchina).map((m) => nomeFile(m.macchina)));
  // il segno col nome canonico (#6416): prima il segno (ComputerName) non combaciava mai coi nomi di Herdr
  const da = (t) => segnoCanonico(daDi(t.argv), mm);
  const padroni = l.filter((t) => daDi(t.argv));
  if (padroni.some((t) => giu.has(da(t)) || !note.has(da(t)))) return 0;
  for (const t of l) {
    if (!daDi(t.argv)) segnaTolto(t.address);
    chiudiTerminale(t.address);
  }
  return padroni.length;
}

// Rinomina e Cambia progetto (#5292): volta_sonda.py rinomina o progetto scrive il nome o il progetto
// sulla macchina della sessione, con fonte "persona". Vuole il sessionId intero: i file della cache
// portano quello. `opzioni`: ["--portato"] quando Claude Code ha già il nome. { ok } oppure { errore }.
export async function cambiaSessione(s, cosa, valore, opzioni = []) {
  const c = await config();
  try {
    const r = await exec(c.python, [c.volta, ...entroDi("cambia"), cosa === "nome" ? "rinomina" : "progetto", s.host ?? "qui", s.sessionId, ...opzioni,
      ...(valore ? ["--", valore] : [])], { timeout: tettoDi("cambia") });
    return esito(r);
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

// I terminali di questa finestra che mostrano la sessione: le schede che la agganciano e, per
// un'interattiva partita in una scheda di Herdr su questa macchina, quella scheda.
// `solo_mie`: solo le schede aperte da questa finestra (mie). Una scheda nel core di un'altra macchina la
// vedono due finestre, e /rename e /inizio li scrive solo chi l'ha aperta (#5810, 17/11/2026).
export function terminaliDi(s, soloMie = false) {
  const l = (soloMie ? mie(s) : schedeDi(s)).map((t) => t.address);
  if (s?.questa && s.terminale && !l.includes(s.terminale) && panes().some((p) => p.terminal === s.terminale)) l.push(s.terminale);
  return l;
}

// Il nome nuovo sulle schede della sessione, come le chiama aggancia(). Torna quante ne ha rinominate.
export function rinominaSchede(s, nome) {
  let n = 0;
  for (const a of terminaliDi(s)) {
    const p = panes().find((x) => x.terminal === a);
    if (!p || panes().filter((x) => x.tab === p.tab).length !== 1) continue;
    run("tab.rename", { id: p.tab, name: String(nome).slice(0, 40) });
    n++;
  }
  return n;
}

// I progetti dalla memoria che la persona ha già (arturo progetti --json): cartelle, handoff, righe di
// stato e catalogo della fonte dei task, uniti da Arturo. null se l'Arturo installato non ha il comando:
// chi chiama ricade sulle cartelle.
export async function progettiMemoria() {
  const r = await arturo("progetti", ["--json"], "");
  return r.ok && Array.isArray(r.json?.progetti) ? r.json.progetti : null;
}

// I nomi fra cui scegliere in "Apri un progetto" e "Cambia progetto", dal più recente: la memoria, o le
// cartelle con un Arturo che non ha ancora il comando.
export async function nomiProgetti() {
  const m = await progettiMemoria();
  return m ? m.map((p) => (p.cartella ? p.nome : p.slug)).filter(Boolean) : cartelle();
}

// Le cartelle della base dei progetti, dalla più recente. Python e non `ls`, che su Windows non c'è (#7492);
// in JSON, così un nome con gli accenti arriva intero da ogni console.
// Se la persona ha diviso la cartella in aree (data/progetti/cartelle.json nella cartella di Claude, lo stesso
// elenco che legge Arturo, #7665) scende nelle aree: un'area non è un progetto, e una cartella che nell'area ha
// un nome corto ("deck" dentro "rossi") esce col nome dell'elenco. Senza elenco resta il primo livello.
export const LEGGI_CARTELLE = [
  "import json, os, sys",
  "base, aree, posti = sys.argv[1], set(), {}",
  "try:",
  "    with open(os.path.join(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'), 'data', 'progetti', 'cartelle.json'), encoding='utf-8') as fh:",
  "        d = json.load(fh)",
  "    for a in d.get('aree') or []:",
  "        p = [x for x in str(a.get('id')).split('/') if x]",
  "        aree |= {'/'.join(p[:n]) for n in range(1, len(p) + 1)}",
  "    g = {}",
  "    for n, v in (d.get('cartelle') or {}).items():",
  "        g.setdefault((v.get('area'), v.get('progetto') or n), []).append(n)",
  "    for (a, p), nn in g.items():",
  "        if len(nn) > 1: aree.add('%s/%s' % (a, p))",
  "        for n in nn: posti['%s/%s' % (a, p) if len(nn) == 1 else '%s/%s/%s' % (a, p, d['cartelle'][n].get('nome') or n)] = n",
  "except Exception: aree, posti = set(), {}",
  "o = {}",
  "def giro(rel, fondo):",
  "    try: voci = os.listdir(os.path.join(base, rel))",
  "    except OSError: return",
  "    for n in voci:",
  "        r = rel + '/' + n if rel else n",
  "        p = os.path.join(base, r)",
  "        try:",
  "            if n[0] in '._' or not os.path.isdir(p): continue",
  "            if r in aree and fondo < 6: giro(r, fondo + 1)",
  "            else: o[posti.get(r, n)] = min(o.get(posti.get(r, n), 0), -os.path.getmtime(p))",
  "        except OSError: pass",
  "giro('', 0)",
  "print(json.dumps([n for _, n in sorted((t, n) for n, t in o.items())]))",
].join("\n");
export async function cartelle() {
  try {
    const c = await config();
    const r = await exec(c.python, ["-c", LEGGI_CARTELLE, c.base], { timeout: tettoDi("riga") });
    return r.code === 0 ? JSON.parse(r.stdout) : [];
  } catch {
    return [];
  }
}

// Un gesto su una sessione di Volta (sessioni.js azioni): volta_sonda.py azione, qui o via herdr-core.
// Torna { righe } per l'anteprima, { ok, testo } per gli altri, { errore } se non va.
// Riavvia accende prima il servizio di Claude (#5215): aspetta ATTESA_SERVIZIO più ATTESA_AZIONE di
// volta_sonda.py, più 30 s; gli altri gesti ATTESA_AZIONE più 30 s (il banco HZ42 tiene i conti).
// `congedo`: lo stop o l'rm li chiede il congedo, non la persona. Lo stop passa allora dal controllo fresco
// di volta_sonda.py (#5636): con un'altra scheda che la aggancia torna { errore, rifiutata }.
export async function azioneSessione(s, verbo, { congedo = false } = {}) {
  const c = await config();
  try {
    const r = await exec(c.python, [c.volta, ...entroDi(verbo === "respawn" ? "respawn" : "azione"), "azione", s.host ?? "qui", verbo, s.id, ...(congedo ? ["--congedo"] : [])], { timeout: tettoDi(verbo === "respawn" ? "respawn" : "azione") });
    return esito(r);
  } catch (e) {
    return { errore: `${s.macchina ?? nomeMacchina(s.host ?? "qui")} non risponde (${String(e?.message ?? e).slice(0, 120)})` };
  }
}

// Il contesto di un progetto per la finestra di contestoui.js: `arturo contesto <slug> --json` (le fonti
// che /inizio legge, nell'ordine). { ok, json } oppure { ok: false, errore }; un Arturo senza il comando
// risponde con un errore che la finestra mostra.
export async function contestoProgetto(progetto) {
  return arturo("contesto", [String(progetto ?? ""), "--json"], "Arturo non risponde");
}

// I giudizi del capo sulle carte delle sessioni e la misura della settimana (#5723): `volta_capo.py prendi
// <capo>` legge carte-uf.json dal capo con herdr-core, ne tiene una copia e, col capo giù, rende l'ultima con
// vecchia: true. { letto, carte (sempre vuota), giudizi, misura, vecchia?, errore? } oppure null se lo script
// non risponde.
export async function prendiCarteUf() {
  try {
    const c = await config();
    const r = await exec(c.python, [`${appHome()}/mods/arturo/volta_capo.py`, ...entroDi("capo"), "prendi", c.capo], { timeout: tettoDi("capo") });
    const d = JSON.parse(String(r.stdout ?? "").trim().split("\n").pop() || "null");
    return d && Array.isArray(d.carte) ? d : null;
  } catch {
    return null;
  }
}

// cmd legge questi caratteri come suoi segni: un percorso che li porta passa da rundll32, senza cmd
// (9/12/2026, revisione: "a&calc" apriva il pezzo prima e lanciava calc).
export const SEGNI_CMD = /[&|^%<>()"!]/;

// "Apri" di una fonte del contesto: il file nel programma di sistema (open sul Mac, start su Windows).
export async function apriFile(percorso) {
  if (!percorso) return;
  // un indirizzo https non dice il sistema: lo dice la cartella dell'app (#7503)
  const win = /^[A-Za-z]:[\\/]/.test(percorso.startsWith("https://") ? appHome() : percorso) || percorso.includes("\\");
  try {
    const r = !win ? await exec("open", [percorso], { timeout: tettoDi("sistema") })
      : SEGNI_CMD.test(percorso) ? await exec("rundll32", ["url.dll,FileProtocolHandler", percorso], { timeout: tettoDi("sistema") })
      : await exec("cmd", ["/c", "start", "", percorso], { timeout: tettoDi("sistema") });
    if (r.code !== 0) notify({ title: "Non riesco ad aprire il file", body: percorso, level: "warning" });
  } catch {
    notify({ title: "Non riesco ad aprire il file", body: percorso, level: "warning" });
  }
}
