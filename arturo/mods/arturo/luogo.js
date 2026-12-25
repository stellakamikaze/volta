// Dove lavora adesso una sessione (#7115): la cartella e il ramo di git dell'ultima riga della sua trascrizione, che la
// sonda scrive in lavoraIn e ramo. Due sessioni dello stesso progetto hanno schede uguali, e un commit finiva sul ramo
// dell'altra. Il menu della sessione li dice sempre; la testata solo quando un'altra sessione viva dello stesso
// progetto lavora altrove. Modulo puro, senza herdr.

const pezzi = (p) => String(p ?? "").split(/[\\/]+/).filter(Boolean);

// Il nome corto di una cartella: l'ultimo pezzo. Una copia di lavoro di git (.claude/worktrees/<nome>) dice prima di chi è.
export function cartellaBreve(percorso) {
  const p = pezzi(percorso);
  const i = p.lastIndexOf("worktrees");
  if (i > 1 && p[i - 1] === ".claude" && p[i + 1]) return `${p[i - 2]} › ${p[i + 1]}`;
  return p.at(-1) ?? "";
}

// { cartella, breve, ramo } di una sessione, coi campi vuoti se non si sanno.
export function luogo(s) {
  const cartella = s?.lavoraIn || s?.cartella || "";
  return { cartella, breve: cartellaBreve(cartella), ramo: s?.lavoraIn ? s.ramo || "" : "" };
}

// Cosa scrive la testata per la sessione `s`: "ramo x" o "cartella y" se un'altra sessione viva del suo progetto sta su un
// altro ramo o in un'altra cartella, altrimenti null. Il percorso intero non si confronta: cambia da un computer all'altro.
const viva = (s) => Boolean(s?.lavoraIn) && !s.chiusa && !s.dorme && !s.congedo && !s.vecchia;
export function luogoDiverso(s, sessioni) {
  if (!viva(s) || !s.progetto) return null;
  const qui = luogo(s);
  const altri = (sessioni ?? []).filter((x) => x !== s && x.id !== s.id && x.progetto === s.progetto && viva(x)).map(luogo);
  if (qui.ramo && altri.some((x) => x.ramo !== qui.ramo)) return `ramo ${qui.ramo}`;
  return altri.some((x) => x.breve !== qui.breve || x.ramo !== qui.ramo) ? `cartella ${qui.breve}` : null;
}
