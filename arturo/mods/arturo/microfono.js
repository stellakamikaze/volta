// Il microfono di questa macchina per le sessioni che girano su un'altra (11/11/2026).
// Claude Code registra la dettatura dall'ingresso audio della macchina dove gira la sessione. Quando
// la scheda in primo piano aggancia una sessione di un'altra macchina, volta.js accende il ponte di
// volta_microfono.py (accanto a questo file): cattura qui, ssh, microfono virtuale là. La barra
// spaziatrice tenuta premuta resta quella di Claude Code. Qui stanno solo le decisioni, senza Herdr:
// a chi va il ponte, quando accenderlo e spegnerlo, cosa dice la riga.

import { macchinaIndirizzo, sessioneDi } from "./aggancio.js";

// Ogni quanto il ponte acceso va rinnovato (volta_microfono.py lo chiude dopo 100 s senza rinnovo),
// ogni quanto si richiede lo stato mentre si collega, e quanto resta acceso dopo che il fuoco è
// passato altrove: cambiare scheda per un attimo non deve toccare l'ingresso dell'altra macchina.
export const RINNOVO = 30000;
export const IN_AVVIO = 2000;
export const TENUTA = 60000;
// Il ponte che si ricollega da solo dopo una caduta (#8019): ogni quanto si richiede lo stato, per la riga. E il
// salto fra due giri che vuol dire computer addormentato, o scheda ritrovata dopo un po': si guarda subito, senza
// aspettare RINNOVO, perché il ponte può essere finito nel frattempo.
export const RIPRENDE = 5000;
export const SALTO = 10000;

// La macchina a cui portare il microfono: { target, macchina, terminale } se il terminale in primo piano aggancia
// una sessione di un'altra macchina, altrimenti null. La sessione della scheda la dice sessioneDi di aggancio.js:
// l'interattiva che ci gira, poi l'etichetta, poi l'argv. Fino al 25/12/2026 qui c'era una regola a parte (#5644).
// La scheda sta in questo core e passa da ssh, oppure nel core di quella macchina ("studio/t21", #5802) e aggancia in
// locale: il ponte serve lo stesso, perché Claude registra dalla macchina dove gira. Una scheda di là che mostra
// una sessione di una terza macchina non è nostra.
// `target` è il nome che ssh usa già per l'aggancio (argv_attach di volta_sonda.py: ssh, -t, target, claude, attach, id).
// Una macchina Windows non ha il ricevitore (niente microfono virtuale, e la sua shell ssh è PowerShell):
// si riconosce dal percorso di claude nell'argv, e il ponte non parte invece di dare un errore a ogni giro.
// `terminale` è l'indirizzo della scheda: la barra tenuta apre il microfono solo lì (revisione del 5/12/2026).
export function bersaglio(terminale, sessioni) {
  if (typeof terminale?.address !== "string") return null;
  const remota = macchinaIndirizzo(terminale.address);
  const s = sessioneDi(terminale, sessioni);
  if (!s || s.questa || !Array.isArray(s.attach) || (remota && s.host !== remota)) return null;
  const a = s.attach;
  if (a.length !== 6 || !/(^|[\\/])ssh(\.exe)?$/.test(String(a[0])) || a[1] !== "-t" || a[4] !== "attach") return null;
  if (/\.exe$/i.test(String(a[3])) || /^[a-z]:[\\/]/i.test(String(a[3]))) return null;
  const target = String(a[2] ?? "");
  if (!target || target.startsWith("-")) return null;
  return { target, macchina: s.macchina ?? target, terminale: terminale.address };
}

// Un giro del controllo. `st` è { target, macchina, terminale, visto, rinnovato, stato } (null all'inizio), `b` il
// bersaglio di adesso (o null), `spento` l'interruttore della persona. Torna { st, azione }: azione è
// null, { verbo: "accendi", target } o { verbo: "spegni" }.
export function passo(st, b, adesso, spento = false) {
  const acceso = Boolean(st?.target);
  if (spento) return { st: null, azione: acceso ? { verbo: "spegni" } : null };
  if (b) {
    if (!acceso || st.target !== b.target)
      return { st: { target: b.target, macchina: b.macchina, terminale: b.terminale, visto: adesso, rinnovato: adesso, stato: "avvio" }, azione: { verbo: "accendi", target: b.target } };
    // un'altra scheda verso la stessa macchina: il ponte resta, e la barra passa a lei
    const ogni = st.stato === "avvio" ? IN_AVVIO : st.stato === "riprendo" ? RIPRENDE : RINNOVO;
    if (adesso - st.rinnovato >= ogni || adesso - st.visto >= SALTO) return { st: { ...st, terminale: b.terminale, visto: adesso, rinnovato: adesso }, azione: { verbo: "accendi", target: st.target } };
    return { st: { ...st, terminale: b.terminale, visto: adesso }, azione: null };
  }
  if (!acceso) return { st: null, azione: null };
  if (adesso - st.visto > TENUTA) return { st: null, azione: { verbo: "spegni" } };
  // fuoco altrove da poco: il ponte resta, e va rinnovato perché non scada da solo
  if (adesso - st.rinnovato >= RINNOVO) return { st: { ...st, rinnovato: adesso }, azione: { verbo: "accendi", target: st.target } };
  return { st, azione: null };
}

// La riga sotto "Tutte le sessioni": { testo, avviso } oppure null se non c'è niente da dire.
// `m` è shared arturo.microfono: { stato, macchina, motivo, qui, spento }.
export function rigaMicrofono(m) {
  if (!m) return null;
  if (m.spento) return { testo: "Microfono: spento, le sessioni delle altre macchine sentono il loro" };
  if (m.stato === "attivo") return { testo: `Microfono: ${m.qui ?? "questa macchina"} → ${m.macchina}` };
  if (m.stato === "avvio") return { testo: `Microfono: collego ${m.macchina}…` };
  // caduto e in ripresa: il motivo arriva solo se i primi tentativi non bastano (#8019)
  if (m.stato === "riprendo") return m.motivo ? { testo: `Microfono: ${m.motivo}, riprovo (${m.macchina})`, avviso: true } : { testo: `Microfono: ricollego ${m.macchina}…` };
  // un'altra macchina toccata dopo questa ha preso il microfono: torna qui da solo (#7996)
  if (m.stato === "riposo") return { testo: "Microfono: lo usa un'altra macchina, torna qui al primo tocco" };
  if (m.stato === "errore") return { testo: `Microfono: ${m.motivo ?? "il ponte si è chiuso"}${m.macchina ? ` (${m.macchina})` : ""}`, avviso: true };
  return null;
}
