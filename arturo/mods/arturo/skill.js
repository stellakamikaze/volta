// Le skill del pannello Skill (skillui.js, 18/12/2026): ricerca, conti per categoria e righe da disegnare.
// Modulo puro, senza herdr, come fasce.js: lo prova il banco con node (HZ357). L'elenco lo dà volta_skill.py.

// Senza accenti né maiuscole: "attivita" trova "attività".
const piano = (s) => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

// Le skill che contengono tutte le parole scritte, nel nome, nella descrizione, in quando si usa o nella
// categoria. Prima quelle che le hanno nel nome; a parità resta l'ordine dell'elenco. "/posta" vale "posta".
export function cerca(skill, testo) {
  const parole = piano(testo).replace(/^\s*\//, "").split(/\s+/).filter(Boolean);
  if (!parole.length) return [...(skill ?? [])];
  const trovate = (skill ?? []).filter((s) => {
    const tutto = piano([s.nome, s.breve, s.descrizione, s.quando, s.categoria, s.da].join(" "));
    return parole.every((p) => tutto.includes(p));
  });
  const nelNome = (s) => parole.every((p) => piano(s.nome).includes(p));
  return [...trovate.filter(nelNome), ...trovate.filter((s) => !nelNome(s))];
}

// Le categorie che hanno almeno una skill, nell'ordine dato, col conto di quelle trovate.
export const conti = (categorie, tutte, trovate) => (categorie ?? [])
  .filter((c) => (tutte ?? []).some((s) => s.categoria === c))
  .map((c) => ({ categoria: c, n: (trovate ?? []).filter((s) => s.categoria === c).length }));

// Le righe dell'elenco, piatte: un titolo per categoria e sotto le sue skill. `i` è il posto della skill fra
// quelle che si scelgono con le frecce, `posto` quello nell'elenco disegnato, per portarla in vista.
export function righe(categorie, trovate, scelta = null) {
  const fuori = [];
  let i = 0;
  for (const c of categorie ?? []) {
    if (scelta && c !== scelta) continue;
    const sue = (trovate ?? []).filter((s) => s.categoria === c);
    if (!sue.length) continue;
    fuori.push({ tipo: "titolo", categoria: c, n: sue.length });
    for (const s of sue) fuori.push({ tipo: "skill", s, i: i++, posto: fuori.length });
  }
  return fuori;
}

// Chi la fa partire. Di serie la persona e Claude: lo dice solo la riga aperta.
export const CHI = {
  tutti: { corto: null, lungo: "La attivi tu col comando, oppure Claude da solo quando serve." },
  persona: { corto: "solo tu", lungo: "La attivi solo tu, col comando: Claude non la fa partire da solo." },
  claude: { corto: "solo Claude", lungo: "La usa Claude da solo quando serve: il comando non c'è." },
};
export const chi = (s) => CHI[s?.chi] ?? CHI.tutti;

// La riga breve è l'inizio della descrizione? Non lo è per le skill in inglese, che hanno una riga in italiano:
// lì la riga aperta tiene la breve e mostra sotto il testo originale.
export const inizia = (s) => String(s?.descrizione ?? "").startsWith(String(s?.breve ?? "").replace(/…$/, ""));

// Il comando da scrivere in una sessione, o null per una skill che usa solo Claude.
export const comando = (s) => (s && s.chi !== "claude" ? `/${s.nome}` : null);
