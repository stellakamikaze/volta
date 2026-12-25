// Sposta di Volta: una sessione in background passa su un'altra macchina (volta_sposta.py), con il suo
// volo su disco (cacheVolta()/sposta/volo.json) e la traccia dei passi. Lo chiama la coda di volta.js.
// Staccato da dati.js il 27/11/2026 (#5585): dati.js resta la base, con config.js, terminali.js e registro.js.

import { exec, readTextFile, writeTextFile } from "herdr";
import { SPOSTA_OGNI_MS, esitoSposta, titolo } from "./sessioni.js";
import { dormito, entroDi, tettoDi } from "./tetti.js";
import { cacheVolta, config, esito } from "./config.js";
import { chiudiSchede, schedeDi, stacca } from "./terminali.js";
import { nomeMacchina } from "./dati.js";
import { pausa } from "./registro.js";
import { apriSessione, davantiOra } from "./aperture.js";

// Sposta una sessione in background su un'altra macchina (volta_sonda.py sposta, 12/11/2026): la stessa
// conversazione riparte là, la scheda che la agganciava qui si chiude e una scheda nuova aggancia quella
// di là. 20 minuti: una trascrizione grande e un git clone ci mettono. { ok } oppure { errore }.
// Lo spostamento parte staccato e scrive l'esito in cacheVolta()/sposta/<sessionId>.json (13/11/2026): exec
// di Herdr si ferma a 10 minuti, uno spostamento ne può chiedere di più, e lo script restava a girare da
// solo. `dormi(ms)`: l'attesa fra due letture (cx.sleep di chi chiama); senza, pausa().
export async function spostaSessione(s, macchina, dormi = null) {
  const c = await config();
  const file = `${cacheVolta()}/sposta/${nomeSposta(s)}.json`;
  const traccia = (passo, dati) => tracciaSposta(s, passo, dati);
  const argv = [c.volta, ...entroDi("sposta"), "sposta", s.host ?? "qui", macchina, s.id, s.sessionId, "--cartella", s.cartella || ""];
  // Prima di chiudere le schede, la macchina della sessione dice che risponde (#5635). Un turno in corso non
  // ferma lo spostamento (11/12/2026): volta_sposta.py lo interrompe. Un controllo che non torna (exec
  // caduto, uscita storta, macchina che non risponde) vale come un turno in corso, `nonLetto` (#6110): prima
  // valeva come via libera, e le schede si chiudevano su una sessione forse a metà turno.
  // Un errore certo (`certo`: l'id non valido, #6126) non si riprova: ogni tentativo darebbe lo stesso.
  let prima;
  try { prima = esito(await exec(c.python, [...argv, "--controlla"], { timeout: tettoDi("sposta") })); } catch (e) {
    prima = { errore: String(e?.message ?? e).slice(0, 120) };
  }
  if (prima?.certo === true && prima.errore && !prima.lavora) {
    await traccia("rifiuto", { da: s.host ?? "qui", a: macchina, id: s.id, errore: prima.errore });
    return { errore: String(prima.errore) };
  }
  if (prima?.lavora || prima?.errore) {
    const nonLetto = !prima.lavora || prima.nonLetto === true;
    await traccia("lavora", { da: s.host ?? "qui", a: macchina, id: s.id, ...(nonLetto ? { nonLetto: true } : {}) });
    return { errore: prima.lavora ? prima.errore || "sta lavorando: la sposto a turno finito" : `non so se lavora (${prima.errore}): riprovo`,
      lavora: true, ...(nonLetto ? { nonLetto: true } : {}) };
  }
  // Le schede che la agganciano si chiudono prima: un claude attach rimasto aperto riaccende la sessione
  // dopo claude stop, e la conversazione resta viva su tutte e due le macchine (#5537, 13/11/2026). Se lo
  // spostamento non va, la scheda si riapre sulla sessione rimasta qui. Si staccano anche gli agganci di
  // questa macchina fuori dalle schede (hc run, una finestra del Terminale): stacca() dopo chiudiSchede,
  // perché altrove() vede quei terminali solo quando la sessione non ha più schede.
  // Prima di chiudere, lo spostamento va in volo.json (#7080, 25/12/2026): una ricarica del mod fra la chiusura
  // e la risposta di exec lasciava la sessione senza scheda, qui o di là. `partito: false`, qui e nel file
  // d'esito, dice che volta_sposta.py non è ancora partito: appena parte riscrive il file d'esito.
  const schede = schedeDi(s).map((t) => t.address);
  const k = nomeSposta(s), ora = Date.now();
  if (await scriviFile(file, () => JSON.stringify({ finito: false, partito: false })))
    await cambiaVolo((d) => { d[k] = { s, macchina, file, dal: ora, chiuse: schede.length, preso: ora, partito: false }; });
  const chiuse = chiudiSchede(s);
  const staccati = stacca(s);
  await traccia("inizio", { da: s.host ?? "qui", a: macchina, id: s.id, attach: s.attach ?? null, schede, chiuse, staccati });
  // la scheda che guardi a schede chiuse: la scheda d'arrivo viene davanti solo se resti lì (apriSessione)
  const fuoco = davantiOra();
  const nonPartito = async (r) => {
    const x = await fineSposta(s, macchina, r, chiuse, { fuoco });
    await togliVolo(k);
    return x;
  };
  let r;
  try {
    r = esito(await exec(c.python, [...argv, ...(s.progetto ? ["--progetto", String(s.progetto)] : []),
      "--titolo", titolo(s).slice(0, 60), "--esito", file], { timeout: tettoDi("sposta") }));
  } catch (e) {
    // exec è caduto dopo aver forse lanciato lo spostamento: non si sa dove sia la sessione (nonSiSa)
    return nonPartito({ errore: `non riesco a far partire lo spostamento su ${nomeMacchina(macchina)} (${String(e?.message ?? e).slice(0, 80)})`, nonSiSa: true });
  }
  await traccia("avvio", { risposta: r });
  if (!r.avviato) return nonPartito(r);
  const v = { s, macchina, file, dal: Date.now(), chiuse, fuoco };
  await cambiaVolo((d) => { d[k] = { ...v, preso: Date.now() }; });
  return attendiSposta(v, dormi);
}

// Uno spostamento rimasto in volo da una ricarica del mod (#5559, voloSposta di sessioni.js): riprende
// l'attesa dell'esito dove l'aveva lasciata la copia di prima, poi apre la scheda d'arrivo o riapre quella
// chiusa. `v`: la voce di volo.json. Torna come spostaSessione.
export async function riprendiSposta(v, dormi = null) {
  await tracciaSposta(v.s, "ripresa", { a: v.macchina, dal: v.dal, chiuse: v.chiuse ?? 0 });
  if (v.partito === false && !(await partito(v.file))) {
    const x = await fineSposta(v.s, v.macchina, { errore: "Volta si è ricaricata prima di cominciare: è rimasta dov'era, riprova" }, v.chiuse, { dietro: true });
    await togliVolo(nomeSposta(v.s));
    return x;
  }
  return attendiSposta(v, dormi);
}

// volta_sposta.py è partito? Il file d'esito non è più quello scritto da spostaSessione. Un file che non si legge
// vale come partito: riaprire la scheda di partenza di una sessione già di là la terrebbe viva su due macchine.
async function partito(file) {
  try { return JSON.parse(await readTextFile(file))?.partito !== false; } catch { return true; }
}

// Gli spostamenti in volo di questa macchina: le voci di volo.json, rotte comprese (le scarta chi chiama).
export async function spostamentiInVolo() {
  try {
    const d = JSON.parse((await readTextFile(fileVolo())) ?? "{}");
    return d && typeof d === "object" && !Array.isArray(d) ? Object.entries(d).map(([k, v]) => ({ k, v })) : [];
  } catch { return []; }
}

// Toglie da volo.json la voce `k`: uno spostamento finito, o rotto.
export const togliVolo = (k) => cambiaVolo((d) => { delete d[k]; });

const fileVolo = () => `${cacheVolta()}/sposta/volo.json`;

// Scrive `file` col testo che `f(prima)` ricava da quello di adesso (null se manca), solo se nel frattempo non è
// cambiato: un'altra copia del mod può scrivere in mezzo. Tre tentativi; false se non ci è riuscita.
async function scriviFile(file, f) {
  for (let i = 0; i < 3; i++) {
    try {
      const prima = await readTextFile(file).catch(() => null);
      await writeTextFile(file, f(prima), prima);
      return true;
    } catch { /* scritto in mezzo, o la cartella manca: si riprova */ }
  }
  return false;
}

// Cambia volo.json con `f(d)`; false se non ci è riuscita (lo spostamento va avanti lo stesso).
const cambiaVolo = (f) => scriviFile(fileVolo(), (prima) => {
  let d = {};
  try { d = JSON.parse(prima ?? "{}"); } catch { d = {}; }
  if (!d || typeof d !== "object" || Array.isArray(d)) d = {};
  f(d);
  return JSON.stringify(d, null, 1);
});

// L'attesa dell'esito di uno spostamento staccato e la sua fine, per spostaSessione e per riprendiSposta.
// A ogni giro segna `preso` in volo.json (questa copia del mod è viva); la voce si toglie dopo la fine, così
// una ricarica durante l'apertura della scheda la rifà: apriSessione porta davanti una scheda già aperta.
// Il tetto di SPOSTA_MAX_MS conta il tempo da sveglio (12/12/2026): col coperchio chiuso volta_sposta.py
// si ferma col Mac, e al risveglio l'attesa dava lo spostamento per perso mentre lavorava ancora. La coda
// faceva partire il prossimo accanto al primo. I sonni (dormito di tetti.js) stanno in volo.json, `dormiti`.
// In una ripresa il primo battito parte da `preso` (12/12/2026): un sonno fra l'ultimo giro della copia di
// prima e la ricarica del mod contava come tempo da sveglio, e la ripresa dava subito nonSiSa. L'attesa della
// ricarica (VOLO_FRESCO_MS, decine di secondi) conta come sonno: il tetto arriva un po' dopo, mai prima.
async function attendiSposta(v, dormi) {
  const { s, macchina, file, dal } = v;
  const k = nomeSposta(s);
  let dormiti = Number(v.dormiti) || 0, ultimo = Number.isFinite(v.preso) ? v.preso : Date.now();
  for (let giri = 1; ; giri++) {
    await (dormi ? dormi(SPOSTA_OGNI_MS) : pausa(SPOSTA_OGNI_MS));
    dormiti += dormito(ultimo, Date.now(), SPOSTA_OGNI_MS);
    ultimo = Date.now();
    const p = esitoSposta(await readTextFile(file).catch(() => null), dal + dormiti, Date.now(), nomeMacchina(macchina));
    await cambiaVolo((d) => { if (d[k]) { d[k].preso = Date.now(); d[k].dormiti = dormiti; } });
    // l'attesa una volta al minuto: 25 minuti di giri ogni 5 secondi riempirebbero la traccia
    if (p.attendi) { if (giri === 1 || giri % 12 === 0) await tracciaSposta(s, "attesa", { giri }); continue; }
    await tracciaSposta(s, "esito", { giri, esito: p.fatto ?? p });
    // una voce di volo.json di prima del 23/11/2026 non ha il fuoco: la scheda d'arrivo nasce dietro
    const opz = "fuoco" in v ? { fuoco: v.fuoco } : { dietro: true };
    const x = await fineSposta(s, macchina, p.errore ? { errore: p.errore, nonSiSa: p.nonSiSa === true } : p.fatto, v.chiuse, opz);
    await togliVolo(k);
    return x;
  }
}

// La fine di uno spostamento con la risposta `r` di volta_sposta.py: con l'aggancio apre la scheda
// d'arrivo; senza, riapre la scheda chiusa all'inizio (`chiuse`) sulla sessione rimasta qui. Con `nonSiSa`
// (exec caduto, nessun esito in 25 minuti) la sessione può già vivere di là: riaprire la scheda di partenza
// la riaccenderebbe anche qui (#5635), e la scheda resta chiusa. `avviso`: spostata, con un segno non scritto.
// `opz`: come apriSessione, per la scheda riaperta o quella d'arrivo.
async function fineSposta(s, macchina, r, chiuse, opz = {}) {
  // `lavora`: la sessione ha cominciato un turno, e volta_sposta.py non l'ha toccata (si riprova dopo).
  // `nonLetto`: il secondo controllo, dopo la preparazione della cartella, non ha letto il turno (#6110):
  // passa alla coda, che lo riprova al più SPOSTA_NON_LETTO_MAX volte (#6126). Senza, la coda riprovava
  // senza limite e riapriva ogni volta la scheda.
  if (!r?.attach?.length) {
    const nonSiSa = r?.nonSiSa === true;
    const lavora = r?.lavora === true;
    const x = { errore: (r?.errore ?? "nessuna risposta") + (nonSiSa && chiuse ? "; non riapro la scheda di partenza" : ""), lavora,
      ...(nonSiSa ? { nonSiSa: true } : {}),
      ...(lavora && r?.nonLetto === true ? { nonLetto: true } : {}) };
    let riaperta = null;
    if (chiuse && !nonSiSa && Array.isArray(s.attach) && s.attach.length) riaperta = await apriSessione(s, s.attach, false, opz).catch((e) => ({ errore: String(e?.message ?? e) }));
    await tracciaSposta(s, "male", { esito: x, riaperta: riaperta && { come: riaperta.come, errore: riaperta.errore } });
    return x;
  }
  const traccia = (passo, dati) => tracciaSposta(s, passo, dati);
  const dopo = chiudiSchede(s);
  const nuova = { id: r.id, sessionId: r.sessionId, nome: titolo(s), progetto: s.progetto ?? null, questa: macchina === "qui", host: macchina };
  await traccia("apro", { nuova, attach: r.attach, chiuseDopo: dopo, schedeNuova: schedeDi(nuova).map((t) => t.address) });
  const v = await apriSessione(nuova, r.attach, true, opz);
  await traccia("aperta", { come: v.come ?? null, errore: v.errore ?? null, schedeNuova: schedeDi(nuova).map((t) => t.address) });
  if (v.errore) return { errore: `è su ${nomeMacchina(macchina)}, ma non si apre: ${v.errore}` };
  return r.avviso ? { ok: true, avviso: String(r.avviso) } : { ok: true };
}

// Il nome dei file di uno spostamento in cacheVolta()/sposta: il sessionId senza caratteri strani.
const nomeSposta = (s) => String(s?.sessionId ?? s?.id ?? "").replace(/[^0-9A-Za-z-]/g, "");

// La traccia di Sposta (#5556): i passi di uno spostamento, in cacheVolta()/sposta/<sessionId>.traccia.json,
// perché le notifiche di Volta non si leggono da fuori. `nuova`: il primo passo (il comando), che toglie la
// traccia di prima. Ogni passo rilegge il file prima di scriverlo: la barra che sposta e chi la chiama
// possono essere copie diverse del mod. Una traccia che non si scrive non ferma lo spostamento: torna false.
export async function tracciaSposta(s, passo, dati = {}, nuova = false) {
  const file = `${cacheVolta()}/sposta/${nomeSposta(s)}.traccia.json`;
  for (let i = 0; i < 3; i++) {
    try {
      const prima = await readTextFile(file).catch(() => null);
      let l = [];
      if (!nuova) { try { l = JSON.parse(prima ?? "[]"); } catch { l = []; } }
      if (!Array.isArray(l)) l = [];
      l.push({ ora: new Date().toISOString(), passo, ...dati });
      await writeTextFile(file, JSON.stringify(l.slice(-100), null, 1), prima);
      return true;
    } catch { /* un'altra copia ha scritto in mezzo, o la cartella manca: si riprova */ }
  }
  return false;
}
