// Da dove partire: il todo da cui ripartire. Lo calcola Arturo (blocco "progetti" della vista: da_dove); qui si
// cerca solo il titolo nei gruppi. Modulo senza import di Herdr, così il banco lo prova con node (HZ10).

// vista: la vista di `arturo todo --progetto X --json`. fatti: i numeri segnati fatti in questo giro.
// Restituisce { todo, motivo } oppure null.
export function partenza(vista, fatti = new Set()) {
  const per_id = new Map();
  for (const g of vista?.gruppi ?? []) for (const t of g.todo ?? []) per_id.set(t.id, t);
  const p = (vista?.progetti ?? []).find((x) => x?.da_dove) ?? null;
  if (!p) return null;
  const todo = per_id.get(p.da_dove.id);
  if (!todo || fatti.has(todo.id)) return null;
  return { todo, motivo: p.da_dove.motivo || "" };
}
