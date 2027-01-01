// I reparti della colonna, vista per progetto (#7946, 28/12/2026, richiesta: "reparti e progetti sempre visibili"):
// i progetti divisi per area, anche quelli senza sessioni aperte. Solo logica: niente herdr e niente disegno (vista.js).
//
// Le aree sono quelle di data/progetti/cartelle.json nella cartella di Claude, le stesse di Arturo. L'ordine e gli
// spostamenti fatti a mano stanno in data/progetti/reparti.json: { versione, ordine: { area: [slug] }, posto: { slug: area },
// nomi: { area: titolo }, nuovi: [id] }. `nomi` e `nuovi` (#7957) sono i reparti rinominati e quelli creati dalla persona.
// Ogni gesto cambia solo quel file, mai la cartella del progetto e mai cartelle.json.

// L'area di chi non ne ha una, o sta in un'area di servizio (_arrivi, _archivio).
export const ALTRI = "altri";
// Un progetto senza sessioni resta a vista per tanti giorni dopo l'ultimo handoff; poi va dietro "Altri N progetti".
export const VISTA_GG = 30;
// Il nome di un reparto è al più lungo così, come quello di una sessione.
export const TITOLO_MAX = 60;
// L'id di un reparto creato dalla persona comincia così: non può essere quello di un'area di cartelle.json.
const MIO = "mio-";

const testo = (v) => (typeof v === "string" ? v : "");
const maiuscola = (t) => (t ? t[0].toUpperCase() + t.slice(1) : t);
export const titoloPulito = (v) => testo(v).replace(/\s+/g, " ").trim().slice(0, TITOLO_MAX).trim();

// Le aree di cartelle.json: { aree: [{ id, titolo }], di: { nome: area } }, o null senza un elenco che si legge
// (chi non ha diviso la cartella: la colonna resta quella di prima). Il titolo è l'ultimo pezzo dell'id
// ("studio/clienti" è Clienti), o il titolo intero se due aree finiscono uguali.
export function leggiAree(d) {
  const valide = (Array.isArray(d?.aree) ? d.aree : []).filter((a) => testo(a?.id) && !a.id.startsWith("_") && a.id !== ALTRI);
  if (!valide.length) return null;
  const corto = (id) => maiuscola(id.split("/").filter(Boolean).pop().replace(/[-_]+/g, " "));
  const quanti = new Map();
  for (const a of valide) quanti.set(corto(a.id), (quanti.get(corto(a.id)) ?? 0) + 1);
  const aree = valide.map((a) => ({ id: a.id, titolo: quanti.get(corto(a.id)) > 1 ? testo(a.titolo) || a.id : corto(a.id) }));
  const note = new Set(aree.map((a) => a.id));
  const di = {}, diProgetto = {};
  for (const [nome, v] of Object.entries(d.cartelle ?? {})) {
    const area = note.has(v?.area) ? v.area : ALTRI;
    di[nome.toLowerCase()] = area;
    // più cartelle di uno stesso progetto: vince la prima con un'area vera
    const p = testo(v?.progetto).toLowerCase();
    if (p && (!diProgetto[p] || diProgetto[p] === ALTRI)) diProgetto[p] = area;
  }
  return { aree, di, diProgetto };
}

// L'area di un progetto: prima lo slug esatto fra le cartelle, poi il campo `progetto`, poi l'area che si chiama come
// lui, e solo dopo gli alias. Con gli alias per primi un nome generico ("personale") finiva nell'area di un cliente.
export function areaDi(p, aree) {
  const k = testo(p?.chiave).toLowerCase();
  const alias = (p?.alias ?? []).map((a) => testo(a).toLowerCase());
  for (const mappa of [aree.di, aree.diProgetto]) if (Object.hasOwn(mappa, k)) return mappa[k];
  const omonima = aree.aree.find((a) => a.id.toLowerCase() === k);
  if (omonima) return omonima.id;
  for (const mappa of [aree.di, aree.diProgetto]) for (const a of alias) if (Object.hasOwn(mappa, a)) return mappa[a];
  return ALTRI;
}

// Il file dell'ordine ripulito: un file rotto o scritto a mano male vale come vuoto, mai un errore nel disegno.
export function leggiOrdine(d) {
  const oggetto = (v) => (v && typeof v === "object" && !Array.isArray(v) ? v : {});
  const ordine = {}, posto = {}, nomi = {};
  for (const [a, l] of Object.entries(oggetto(d?.ordine))) if (Array.isArray(l)) ordine[a] = [...new Set(l.filter(testo))];
  for (const [k, a] of Object.entries(oggetto(d?.posto))) if (testo(a)) posto[k] = a;
  for (const [a, n] of Object.entries(oggetto(d?.nomi))) if (titoloPulito(n)) nomi[a] = titoloPulito(n);
  const nuovi = [...new Set((Array.isArray(d?.nuovi) ? d.nuovi : []).filter((id) => testo(id).startsWith(MIO)))];
  return { ordine, posto, nomi, nuovi };
}

// Tutti i reparti che si possono vedere, col nome scelto dalla persona: le aree, quelli creati a mano e Altri in fondo.
// [{ id, titolo, serie, mio? }]: `serie` è il nome che torna togliendo quello scelto ("" per un reparto creato a mano).
export function elencoReparti(aree, ordine) {
  const { nomi = {}, nuovi = [] } = ordine ?? {};
  const note = new Set(aree.aree.map((a) => a.id));
  return [...aree.aree.map((a) => ({ id: a.id, serie: a.titolo })), ...nuovi.filter((id) => !note.has(id)).map((id) => ({ id, serie: "", mio: true })),
    { id: ALTRI, serie: "Altri" }].map((r) => ({ ...r, titolo: nomi[r.id] ?? (r.serie || maiuscola(r.id.slice(MIO.length).replace(/-/g, " "))) }));
}

// Il reparto che ha già quel nome, senza guardare maiuscole e minuscole, o null. `id`: quello che si sta rinominando.
export const omonimo = (elenco, titolo, id = null) =>
  elenco.find((r) => r.id !== id && r.titolo.toLocaleLowerCase("it") === titoloPulito(titolo).toLocaleLowerCase("it")) ?? null;

// I reparti da disegnare, o null se la colonna resta quella di prima (niente aree, o la vista per macchina).
// `gruppi`: quelli di gruppi(dati, "progetto"). `progetti`: [{ chiave, titolo, data, alias }] dalla barra.
// `ordine`: leggiOrdine(). `chiusi`: { area: true }. `limite`: AAAA-MM-GG, prima del quale un progetto è vecchio.
// Torna { reparti: [{ id, titolo, mio?, chiuso, righe, altri }], coda, nota }: una riga è un gruppo (con sessioni) o
// { chiave, titolo, sessioni: [], fermo: true }; `altri` sono i progetti vecchi; `coda` i gruppi senza progetto e
// quelli delle macchine giù; `nota` l'avviso sulle macchine, che gruppi() attacca all'ultimo progetto.
// Chiuso, un reparto tiene a vista i progetti con una sessione: una che aspetta la persona non si nasconde mai.
export function reparti(gruppi, progetti, aree, ordine, chiusi = {}, limite = "") {
  if (!aree) return null;
  const { ordine: liste = {}, posto = {} } = ordine ?? {};
  const note = new Map(elencoReparti(aree, ordine).map((r) => [r.id, { ...r, voci: [] }]));
  const coda = [], visti = new Set(), noti = new Map((progetti ?? []).map((p) => [p.chiave, p]));
  let nota = null;
  const metti = (v, p) => {
    visti.add(v.chiave);
    const scelto = note.has(posto[v.chiave]) ? posto[v.chiave] : null;
    note.get(scelto ?? areaDi(p, aree)).voci.push(v);
  };
  for (const g of gruppi ?? []) {
    if (g.raccolta) { coda.push(g); continue; }
    const { nota: sua, ...senza } = g;
    if (sua) nota = sua;
    if (g.chiave) metti(senza, noti.get(g.chiave) ?? g);
    else coda.push(senza);
  }
  for (const p of progetti ?? []) {
    if (!p?.chiave || visti.has(p.chiave)) continue;
    metti({ chiave: p.chiave, titolo: p.titolo, sessioni: [], fermo: true, vecchio: !p.data || p.data < limite }, p);
  }
  const out = [];
  for (const r of note.values()) {
    if (!r.voci.length && !r.mio) continue; // un reparto creato a mano si vede anche vuoto: ci si trascina il primo progetto
    const posti = new Map((liste[r.id] ?? []).map((k, i) => [k, i]));
    const dove = (v) => posti.get(v.chiave) ?? Infinity;
    // Alfabetico finché la persona non trascina; poi il suo ordine, e chi arriva dopo in fondo.
    r.voci.sort((a, b) => (dove(a) === dove(b) ? 0 : dove(a) - dove(b)) || a.titolo.localeCompare(b.titolo, "it") || a.chiave.localeCompare(b.chiave));
    const chiuso = chiusi?.[r.id] === true;
    out.push({ id: r.id, titolo: r.titolo, ...(r.mio ? { mio: true } : {}), chiuso, tutti: r.voci.map((v) => v.chiave),
      righe: r.voci.filter((v) => (v.fermo ? !chiuso && !v.vecchio : true)), altri: chiuso ? [] : r.voci.filter((v) => v.vecchio) });
  }
  return { reparti: out, coda, nota };
}

// I gruppi con sessioni nell'ordine in cui si vedono: li seguono ⌘↑ e ⌘↓.
export const inFila = (r) => [...r.reparti.flatMap((x) => x.righe.filter((v) => !v.fermo)), ...r.coda];

// Dove finisce il progetto `chiave` lasciato su `sopra`: la chiave di un altro progetto, "reparto:<area>" (la testata:
// in cima) o "altri:<area>" (la riga in fondo). Torna { area, ordine: [slug] } con l'elenco intero dell'area, vecchi
// compresi, o null se non cambia niente. Trascinato in giù nel suo reparto va dopo quello su cui lo lasci, altrimenti prima.
export function arrivoProgetto(r, chiave, sopra) {
  if (!r || !chiave || !sopra || sopra === chiave) return null;
  const m = /^(reparto|altri):(.+)$/.exec(sopra);
  const arrivo = r.reparti.find((x) => (m ? x.id === m[2] : x.tutti.includes(sopra)));
  if (!arrivo) return null;
  const senza = arrivo.tutti.filter((k) => k !== chiave);
  let i = m ? (m[1] === "reparto" ? 0 : senza.length) : senza.indexOf(sopra);
  const era = arrivo.tutti.indexOf(chiave);
  if (!m && era >= 0 && era < arrivo.tutti.indexOf(sopra)) i++;
  const ordine = [...senza.slice(0, i), chiave, ...senza.slice(i)];
  return ordine.join("\n") === arrivo.tutti.join("\n") ? null : { area: arrivo.id, ordine };
}

// Il file dell'ordine dopo lo spostamento `a` di arrivoProgetto, a partire da quello letto adesso. `naturale`: l'area del
// progetto secondo cartelle.json; tornato lì, il suo posto a mano si toglie.
export function ordineDopo(d, chiave, a, naturale) {
  const { ordine, posto, nomi, nuovi } = leggiOrdine(d);
  for (const k of Object.keys(ordine)) ordine[k] = ordine[k].filter((x) => x !== chiave);
  ordine[a.area] = a.ordine;
  if (a.area === naturale) delete posto[chiave];
  else posto[chiave] = a.area;
  return { versione: 1, ordine, posto, nomi, nuovi };
}

// Il reparto dove si vede adesso il progetto `p`: quello scelto a mano, se c'è ancora, o la sua area.
export function repartoDi(p, aree, ordine) {
  const scelto = ordine?.posto?.[p?.chiave];
  return elencoReparti(aree, ordine).some((r) => r.id === scelto) ? scelto : areaDi(p, aree);
}

// Il file dell'ordine col progetto in un altro reparto, scelto da un menu (#8087): in fondo a chi la persona ha ordinato a
// mano, al suo posto alfabetico dove non ha ordinato niente.
export function inReparto(d, chiave, area, naturale) {
  const o = leggiOrdine(d);
  for (const k of Object.keys(o.ordine)) o.ordine[k] = o.ordine[k].filter((x) => x !== chiave);
  if (o.ordine[area]?.length) o.ordine[area].push(chiave);
  if (area === naturale) delete o.posto[chiave];
  else o.posto[chiave] = area;
  return { versione: 1, ...o };
}

// Le operazioni sui reparti (#7957), anche queste a partire dal file letto adesso. null: non c'è niente da scrivere.
// Un nome vuoto rimette quello di serie; un reparto creato a mano non ne ha uno, e il nome vuoto non vale.
export function rinominaReparto(d, id, titolo) {
  const o = leggiOrdine(d), nome = titoloPulito(titolo), mio = id.startsWith(MIO);
  if (mio && (!nome || !o.nuovi.includes(id))) return null;
  if (nome) o.nomi[id] = nome;
  else delete o.nomi[id];
  return { versione: 1, ...o };
}

export function nuovoReparto(d, titolo) {
  const o = leggiOrdine(d), nome = titoloPulito(titolo);
  if (!nome) return null;
  const base = MIO + (nome.normalize("NFD").toLowerCase().replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "reparto");
  let id = base;
  for (let n = 2; o.nuovi.includes(id); n++) id = `${base}-${n}`;
  return { versione: 1, ...o, nomi: { ...o.nomi, [id]: nome }, nuovi: [...o.nuovi, id] };
}

// Solo un reparto creato a mano: i suoi progetti tornano nel reparto della loro area.
export function eliminaReparto(d, id) {
  const o = leggiOrdine(d);
  if (!o.nuovi.includes(id)) return null;
  delete o.nomi[id];
  delete o.ordine[id];
  for (const [k, a] of Object.entries(o.posto)) if (a === id) delete o.posto[k];
  return { versione: 1, ...o, nuovi: o.nuovi.filter((x) => x !== id) };
}
