// Dove sta Arturo e come si chiama: arturo.json, la cartella di Volta, le capacità dell'Arturo installato, il lancio della
// sua CLI e la lettura della risposta. Fino al 25/12/2026 stava in dati.js (#7027).

import { readTextFile, appHome, home, exec } from "herdr";
import { percorsoWindows } from "./aggancio.js";
import { nomeChi, voloArturo, voloMuto } from "./sessioni.js";
import { conOrologio, pausa } from "./registro.js";
import { tettoDi } from "./tetti.js";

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
    ?? (await radicePlugin(pythonDi(arturo)))
    ?? `${home()}/.claude`;
  return {
    arturo,
    // L'interprete degli script di Volta (volta_sonda.py e gli altri), separato dal comando di Arturo (#6909). È il primo
    // pezzo di `arturo` quando quello è un Python, come lo scrive installa-herdr.sh. Con {"arturo": ["arturo"]} Volta
    // lanciava "arturo volta_sonda.py", e l'elenco delle sessioni restava vuoto.
    python: pythonDi(arturo),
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
export async function esiste(p) {
  try { return (await readTextFile(p)) != null; } catch { return false; }
}

const pythonDi = (arturo) => (PYTHON.test(String(arturo[0])) ? arturo[0] : percorsoWindows(home()) ? "python" : "python3");

// La cartella dell'Arturo installato come plugin, o null: ~/.claude/arturo/radice, che il plugin riscrive a
// ogni sessione, poi installPath della sua voce in installed_plugins.json di Claude Code. Con CLAUDE_CONFIG_DIR tutti e
// due stanno in quella cartella (casaClaude, #7848). `py`: il Python con cui chiederla, perché config() passa da qui.
const casaDi = (p) => (/^~(?=$|[\\/])/.test(p) ? `${home()}${p.slice(1)}` : p);
// La cartella scritta in ~/.claude/arturo/radice, o null: la legge anche il lanciatore `python3 -c` che
// installa-herdr.sh mette in arturo.json per chi ha Arturo come plugin.
async function radiceDalFile(py) {
  try {
    const r = String((await readTextFile(`${await casaClaude(py)}/arturo/radice`)) ?? "").trim();
    if (r) return casaDi(r);
  } catch { /* il file non c'è */ }
  return null;
}

// Il comando che chiama davvero Arturo (#7161). Il lanciatore `python3 -c` guarda solo il file del plugin, che un
// clone in ~/.claude non ha: se lì non c'è bin/arturo si chiama quello della voce del plugin, poi quello del clone.
// Lo stesso ordine di argv_arturo() in volta_capo.py. Se non c'è da nessuna parte il comando resta com'era. Il lanciatore
// guarda sempre in ~/.claude: con CLAUDE_CONFIG_DIR si chiama il bin che il file nomina, senza passare da lui (#7848).
async function comandoVero(argv) {
  if (!argv.includes("-c")) return argv;
  const py = pythonDi(argv), dalFile = await radiceDalFile(py);
  if (dalFile && await casaClaude(py) !== casaDiSerie() && await esiste(`${dalFile}/bin/arturo`)) return [argv[0], `${dalFile}/bin/arturo`];
  if (dalFile && await esiste(`${dalFile}/bin/arturo`)) return argv;
  for (const r of [await radiceVoce(py), `${home()}/.claude`]) {
    if (r && await esiste(`${r}/bin/arturo`)) return [argv[0], `${r}/bin/arturo`];
  }
  return argv;
}

const radicePlugin = async (py) => (await radiceDalFile(py)) ?? (await radiceVoce(py));

// installPath della voce di Arturo in installed_plugins.json, o null.
async function radiceVoce(py) {
  const casa = casaDi;
  try {
    const d = JSON.parse((await readTextFile(`${await casaClaude(py)}/plugins/installed_plugins.json`)) ?? "{}");
    const p = d?.plugins?.["arturo@arturo"]?.[0]?.installPath;
    if (typeof p === "string" && p) return casa(p);
  } catch { /* nessuno la dice */ }
  return null;
}

// Un lavoro in volo che più copie del mod aspettano insieme (#6392, 26/12/2026). Le copie hanno gli stessi moduli, quindi
// le stesse variabili, ma ogni exec è della copia che l'ha lanciato: se quella si chiude, la sua promessa non torna più. E
// chi aspetta la promessa di un'altra copia riprende dentro quella, e si ferma quando lei si chiude. Per questo chi ha
// lanciato batte ogni secondo finché è vivo (`battito`), e gli altri guardano `esito` con un'attesa loro, mai `p`.
// Senza l'orologio di main.js (registro.js) non c'è battito, e resta l'attesa su `p`.
const VOLO_BATTE_MS = 1000, VOLO_GUARDA_MS = 200;
export function volo(p) {
  const v = { da: Date.now(), p, battito: conOrologio() ? Date.now() : 0, esito: null };
  p.then((r) => { v.esito = r; });
  if (v.battito) (async () => { while (!v.esito) { v.battito = Date.now(); await pausa(VOLO_BATTE_MS); } })();
  return v;
}

// La cartella di Claude: CLAUDE_CONFIG_DIR se Volta è partita con quella variabile, altrimenti ~/.claude (#6913). Herdr
// non dà l'ambiente ai mod: lo legge un Python, una volta per copia del mod. Una lettura caduta si rifà alla prossima.
// `py`: quel Python, per config() che la chiede mentre si legge; gli altri non lo passano.
const LEGGI_CASA = "import json, os; print(json.dumps(os.path.expanduser(os.environ.get('CLAUDE_CONFIG_DIR') or '~/.claude')))";
const casaDiSerie = () => `${String(home()).replace(/\\/g, "/")}/.claude`;
let casaLetta = null, casaInVolo = null;
export async function casaClaude(py = null) {
  if (casaLetta) return casaLetta;
  const python = py ?? (await config()).python;
  while (!casaLetta && casaInVolo && !voloMuto(casaInVolo, Date.now())) {
    const v = casaInVolo;
    if (!v.battito || !conOrologio()) return v.p;
    await pausa(VOLO_GUARDA_MS);
    if (v.esito) return v.esito;
  }
  if (casaLetta) return casaLetta;
  const v = casaInVolo = volo(leggiCasa(python));
  const r = await v.p;
  if (casaInVolo === v) casaInVolo = null;
  return r;
}
async function leggiCasa(python) {
  try {
    const r = await exec(python, ["-c", LEGGI_CASA], { timeout: tettoDi("riga") });
    const d = r.code === 0 ? JSON.parse(r.stdout) : null;
    if (typeof d === "string" && d) return (casaLetta = d.replace(/\\/g, "/").replace(/\/+$/, ""));
  } catch { /* quella di serie */ }
  return casaDiSerie();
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
  const dalFile = lanciatore ? await radiceDalFile(pythonDi(comando)) : null;
  const cli = lanciatore ? (dalFile != null && await esiste(`${dalFile}/bin/arturo`))
    : (!/[\\/]/.test(ultimo) || await esiste(ultimo));
  // elimina e nuovo (22/11/2026): l'unione in Miscellanea e la scheda di un progetto nuovo, bin/elimina.py e
  // bin/nuovo_progetto.py. Un Arturo di prima unirebbe in Miscellanea anche la cartella del codice.
  const [note, unisci, diArturo, elimina, nuovo, rinomina, dove, collega, copia] = await Promise.all([
    esiste(`${radice}/bin/note_finestra.py`), esiste(`${radice}/bin/unisci.py`),
    esiste(`${radice}/skills/tasks/SKILL.md`),
    esiste(`${radice}/bin/elimina.py`), esiste(`${radice}/bin/nuovo_progetto.py`), esiste(`${radice}/bin/rinomina.py`),
    esiste(`${radice}/bin/dove_task.py`), esiste(`${radice}/bin/collega.py`), esiste(`${radice}/bin/copia.py`)]);
  // la skill della persona si cerca solo se Arturo non ha la sua: la cartella di Claude si chiede a un Python (#7848)
  const sue = !diArturo && await esiste(`${await casaClaude(pythonDi(comando))}/skills/tasks/SKILL.md`);
  // rinomina (#6681): bin/rinomina.py, arturo progetti rinomina VECCHIO NUOVO
  // dove (#6982): bin/dove_task.py, arturo progetti dove, la scelta di dove tenere le cose da fare
  // collega (#6982): bin/collega.py, arturo collega, i todo in un database della persona con shared/collega-database.md
  // copia (#6982): bin/copia.py, arturo copia, la copia privata su GitHub con shared/copia-github.md
  const valore = { note, unisci, tasks: sue || diArturo, elimina: unisci && elimina, nuovo, rinomina, dove, collega, copia };
  // Senza la CLI si spengono i gesti che la chiamano. tasks resta: è la skill che Claude legge, non un comando.
  valore.arturo = cli;
  if (!cli) for (const k of ["note", "unisci", "elimina", "nuovo", "rinomina", "dove", "collega", "copia"]) valore[k] = false;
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
// Lo stesso per un comando che non comincia con un Python, come {"arturo": ["arturo"]} (#7027): davanti va il Python di Volta
// (`python` di config()), che cerca il comando nel PATH e lo dice in una riga se manca.
const LANCIA_COMANDO = ["import os, shutil, sys", "os.environ['PROJECTS_BASE'] = sys.argv[1]", "argv = [shutil.which(sys.argv[2])] + sys.argv[3:]",
  "if not argv[0]:", "    print(sys.argv[2] + ': comando non trovato', file=sys.stderr)", "    sys.exit(127)",
  "if os.name == 'nt':", "    import subprocess", "    sys.exit(subprocess.call(argv))", "os.execv(argv[0], argv)"].join("\n");
const PYTHON = /(^|[\\/])py(thon)?[\d.]*(\.exe)?$/i;
export function conBase(c) {
  const [cmd, ...resto] = c.arturo;
  if (c.base === `${home()}/Documents/ClaudeCode`) return c.arturo;
  if (!PYTHON.test(cmd)) return [c.python, "-c", LANCIA_COMANDO, c.base, ...c.arturo];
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
  if (passo.fai === "aspetta") {
    const v = voli[chiave];
    if (!v.battito || !conOrologio()) return v.p;
    while (!v.esito) {
      await pausa(VOLO_GUARDA_MS);
      // chi l'ha lanciato si è chiuso, o il tetto è passato: si decide da capo
      if (!v.esito && voloArturo(v, Date.now(), ARTURO_MAX_MS).fai !== "aspetta") return arturo(comando, args, errore);
    }
    return v.esito;
  }
  const p = arturoUnaVolta(comando, args, errore);
  voli[chiave] = volo(p);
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
