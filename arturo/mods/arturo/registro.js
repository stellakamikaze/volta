// Il registro eventi della finestra e la pausa con l'orologio di main.js. Fino al 25/12/2026 stava in dati.js (#7027).

import { exec, appHome } from "herdr";
import { config } from "./config.js";
import { tettoDi, entroDi } from "./tetti.js";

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
export const conOrologio = () => orologio !== null;

export async function pausa(ms) {
  if (orologio) {
    try { return await orologio(ms); } catch (e) { orologio = null; registra("pausa", { esito: "orologio", errore: String(e instanceof Error ? e.message : e) }); }
  }
  try {
    const c = await config();
    await exec(c.python, ["-c", "import sys,time;time.sleep(float(sys.argv[1]))", String(ms / 1000)], { timeout: ms + 10000 });
  } catch (e) { registra("pausa", { esito: "eccezione", errore: String(e?.message ?? e) }); /* senza Python si va avanti senza attesa */ }
}
