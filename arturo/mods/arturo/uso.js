// I dati d'uso di Volta, la parte nella finestra (#7503, 22/12/2026): conta i gesti della persona e ogni tanto li passa a
// volta_telemetria.py, che senza un sì non segna e non manda niente. La domanda e l'interruttore stanno in usoui.js.
// Un gesto conta solo con la finestra in primo piano: gli stessi comandi arrivano anche da `herdr-app do`, cioè da uno
// script. I riagganci e le aperture che Volta fa da sola non passano di qui.

import { appHome, exec, notify, setShared, shared, window } from "herdr";
import { esito } from "./dati.js";
import { appesa, entroDi, tettoDi } from "./sessioni.js";

// Un'ora fra due giri; dieci minuti se c'è qualcosa da segnare. Ogni giro lancia un Python.
const GIRO_USO_MS = 3600000, SEGNA_MS = 600000;
// Il primo giro aspetta che la finestra si sia avviata: lì può comparire la domanda.
const PRIMO_MS = 60000;

const script = () => `${appHome()}/mods/arturo/volta_telemetria.py`;
const conto = { gesti: 0, funzioni: new Set(), nato: Date.now(), ultimo: 0, corso: 0, giorno: "" };

export function contaUso(funzione = null) {
  if (shared("arturo.uso")?.stato !== "si" || !window()?.active) return;
  conto.gesti += 1;
  if (funzione) conto.funzioni.add(funzione);
}

// Se il giro va fatto adesso. `segnato`: oggi risulta già un giorno d'uso, quindi la sola presenza non aggiunge niente.
export function giroDaFare({ ora, nato, ultimo, gesti, segnato, davanti, si }) {
  if (!ultimo) return ora - nato >= PRIMO_MS;
  if (ora - ultimo >= GIRO_USO_MS) return true;
  return si && ora - ultimo >= SEGNA_MS && (gesti > 0 || (davanti && !segnato));
}

// Una chiamata allo script: torna lo stato e lo scrive in shared, che le altre copie del mod leggono (il menu, il dialogo).
export async function chiediUso(py, argomenti) {
  const d = esito(await exec(py, [script(), ...entroDi("uso"), ...argomenti], { timeout: tettoDi("uso") }));
  if (d.stato) {
    const v = { stato: d.stato, spenta: d.spenta || "", cancellazione: d.cancellazione || "" };
    if (JSON.stringify(v) !== JSON.stringify(shared("arturo.uso") ?? null)) setShared("arturo.uso", v);
  }
  return d;
}

export async function giroUso(py, ora = Date.now()) {
  const davanti = Boolean(window()?.active), oggi = new Date(ora).toDateString();
  if (conto.corso && !appesa(conto.corso, tettoDi("uso"), ora)) return;
  if (!giroDaFare({ ora, nato: conto.nato, ultimo: conto.ultimo, gesti: conto.gesti, segnato: conto.giorno === oggi, davanti,
    si: shared("arturo.uso")?.stato === "si" })) return;
  const mio = (conto.corso = conto.ultimo = ora);
  const { gesti } = conto, funzioni = [...conto.funzioni];
  conto.gesti = 0;
  conto.funzioni = new Set();
  try {
    const d = await chiediUso(py, ["giro", "--gesti", String(gesti), "--funzioni", funzioni.join(","), ...(davanti ? ["--davanti"] : [])]);
    if (d.errore) throw new Error(d.errore);
    if (d.oggi) conto.giorno = oggi;
    if (d.chiedere && davanti) {
      notify({ title: "Volta può contare chi la usa?", body: "Non parte niente senza il tuo sì. Clicca per leggere quali dati e scegliere.", level: "info",
        action: { name: "arturo.dati-uso" } });
      await chiediUso(py, ["chiesta"]);
    }
  } catch {
    // il giro dopo riprova, coi gesti di questo
    conto.gesti += gesti;
    for (const f of funzioni) conto.funzioni.add(f);
  }
  if (conto.corso === mio) conto.corso = 0;
}
