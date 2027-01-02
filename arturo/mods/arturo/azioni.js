// Le azioni sui todo del pannello Da fare: per ogni gesto, gli argomenti di `arturo todo`.
// Modulo puro, senza herdr: lo usa il pannello, lo prova il banco con node (HZ12) e il banco delle
// viste allineate (VA01-VA03) ne legge i verbi: il primo elemento di ogni `argv`.
// Ogni gesto che tocca un todo porta il titolo mostrato: se il numero ora indica un altro todo
// (dopo una rinumerazione), la CLI si ferma invece di scrivere sul todo sbagliato.

export const CHI = [["io", "Arturo"], ["tu", "Tu"], ["decidi", "Decidi tu, poi Arturo"]];
export const PRIORITA = [["alta", "Alta"], ["media", "Media"], ["bassa", "Bassa"]];
export const QUANDO = [["oggi", "Oggi"], ["settimana", "Questa settimana"], ["più avanti", "Più avanti"]];

const atteso = (t) => `--titolo-atteso=${t.titolo}`;

export const fatto = (t) => ({ argv: ["fatto", String(t.id), atteso(t)], esito: "Fatto" });

// "Scarta" sulla riga (22/12/2026): lo stesso gesto del menu Altro, con un motivo già scritto.
export const SCARTATO_DAL_PANNELLO = "Scartato dal pannello Da fare di Volta";
export const scarta = (t) => ({ argv: ["scarta", String(t.id), atteso(t), "--", SCARTATO_DAL_PANNELLO], esito: "Scartato" });

// Le spunte messe dalla persona che restano dopo una rilettura: quelle dei todo ancora in elenco. Una
// rilettura partita mentre "fatto" è in viaggio riporta il todo aperto, e la spunta non si toglie da
// sola; quando il todo esce dall'elenco la sua spunta non serve più. `viste`: il progetto aperto e, se la lista della
// sessione davanti ha voci di altri progetti, tutti i todo (listaui.js).
export function ancoraFatti(fatti, ...viste) {
  const vivi = new Set();
  for (const vista of viste) for (const g of vista?.gruppi ?? []) for (const t of g.todo ?? []) vivi.add(t.id);
  return new Set([...(fatti ?? [])].filter((id) => vivi.has(id)));
}

// "Lavoraci": il todo passa in corso prima che Claude parta. /fine lo chiude, o lo rimette da fare
// se il lavoro non è finito (#4994). Un todo già in corso non si riscrive: null.
export const inizia = (t) => (t.stato === "in corso" ? null : { argv: ["inizia", String(t.id), atteso(t)], esito: "Arturo ci lavora" });

// Il contrario di inizia: il todo torna da fare. Anche quando la sessione del piano non nasce (pianoSu di todo.js).
export const riprendi = (t) => ({ argv: ["riprendi", String(t.id), atteso(t)], esito: "Di nuovo da fare" });

// Dalla vista dei progetti (#8087): un todo chiuso o scartato torna da fare, e uno va in un altro progetto. `meta`: una di
// mete() in linee-logica.js.
export const riapri = (t) => ({ argv: ["ripristina", String(t.id), atteso(t), "--", "da fare"], esito: "Di nuovo da fare" });
export const sposta = (t, meta) => ({ argv: ["modifica", String(t.id), atteso(t), "--progetto", meta.k, ...(meta.sotto ? ["--sotto", meta.sotto] : [])], esito: `Spostato in ${meta.nome}` });

// "2027-01-10" come si scrive a mano: 10/1/2027.
const aMano = (g) => (g ? g.slice(0, 10).split("-").reverse().map(Number).join("/") : "");

// Il menu in più di un todo della vista dei progetti: solo lì la fonte sa prendere titolo, scadenza, priorità e progetto.
function delCentro(t) {
  const modifica = (...a) => ["modifica", String(t.id), atteso(t), ...a];
  return [
    { id: "titolo", gruppo: "Il todo", etichetta: "Rinomina…", esito: "Rinominato", chiede: { domanda: "Il titolo nuovo", obbligo: true, valore: t.titolo, fine: "rinominare" }, argv: (testo) => modifica("--titolo", testo) },
    { id: "scadenza", gruppo: "Il todo", etichetta: t.scadenza ? "Cambia la scadenza…" : "Metti una scadenza…", esito: "Scadenza cambiata",
      chiede: { domanda: `Entro quando? 10/1, domani, venerdì.${t.scadenza ? " Vuoto la toglie" : ""}`, obbligo: !t.scadenza, valore: aMano(t.scadenza), fine: t.scadenza ? "cambiare la scadenza" : "mettere la scadenza" }, argv: (testo) => modifica("--scadenza", testo) },
    { id: "sposta", gruppo: "Il todo", etichetta: "Sposta in un altro progetto…", apre: "sposta" },
    ...PRIORITA.filter(([p]) => p !== t.priorita).map(([p, etichetta]) => ({ id: `priorita-${p}`, gruppo: "Priorità", etichetta, esito: `Priorità ${p}`, argv: () => modifica("--priorita", p) })),
  ];
}

// I gesti del menu di una riga, nell'ordine in cui compaiono. Ognuno:
// { id, gruppo, etichetta, argv(testo), esito, chiede? }. Con `chiede` il menu mostra un campo
// prima di scrivere: { domanda, obbligo, fine } (obbligo: senza testo il gesto non parte; fine: cosa non succede
// chiudendo, per l'avviso di Esc).
export function azioni(t) {
  const out = t.centro ? delCentro(t) : [];
  for (const [chi, etichetta] of CHI) {
    if (chi === t.chi) continue;
    // Un todo da fare dato a Claude parte subito (1/12/2026, #6981); uno fermo aspetta qualcosa e non parte.
    const parte = chi === "io" && t.stato === "da fare" && !(t.centro && !t.slug);
    out.push({ id: `chi-${chi}`, gruppo: "Chi lo fa", etichetta: parte ? "Arturo, e parte subito" : etichetta, esito: parte ? "Dato ad Arturo: parte ora" : `Ora lo fa: ${etichetta}`, parte,
      argv: () => ["modifica", String(t.id), atteso(t), "--chi", chi] });
  }
  for (const [quando, etichetta] of QUANDO) {
    if (quando === t.quando) continue;
    out.push({ id: `quando-${quando}`, gruppo: "Quando", etichetta, esito: `Spostato a: ${etichetta.toLowerCase()}`,
      argv: () => ["modifica", String(t.id), atteso(t), "--quando", quando] });
  }
  if (t.stato === "fermo" || t.stato === "in corso") {
    const fermo = t.stato === "fermo";
    out.push({ id: "riprendi", gruppo: "Stato", etichetta: fermo ? "Riprendi" : "Arturo non ci lavora più", esito: fermo ? "Ripreso" : "Di nuovo da fare",
      argv: () => riprendi(t).argv });
  }
  if (t.stato !== "fermo") {
    out.push({ id: "ferma", gruppo: "Stato", etichetta: "Fermo: aspetta qualcosa", esito: "Fermato",
      chiede: { domanda: "Cosa aspetta? (si può lasciare vuoto)", obbligo: false, fine: "fermare il todo" },
      argv: (testo) => ["ferma", String(t.id), atteso(t), ...(testo ? ["--", testo] : [])] });
  }
  out.push({ id: "nota", gruppo: "Stato", etichetta: "Aggiungi una nota", esito: "Nota aggiunta",
    chiede: { domanda: "La nota", obbligo: true, fine: "aggiungere la nota" },
    argv: (testo) => ["nota", String(t.id), atteso(t), "--", testo] });
  out.push({ id: "scarta", gruppo: "Stato", etichetta: "Scarta", esito: "Scartato",
    chiede: { domanda: "Perché lo scarti?", obbligo: true, fine: "scartare il todo" },
    argv: (testo) => ["scarta", String(t.id), atteso(t), "--", testo] });
  return out;
}

// Un todo nuovo: titolo, progetto, chi lo fa e quando. Torna null se il titolo è vuoto.
export function aggiungi({ titolo, progetto, chi = "tu", quando = "settimana" }) {
  const testo = String(titolo ?? "").replace(/\s+/g, " ").trim();
  if (!testo || !progetto) return null;
  return { argv: ["aggiungi", "--progetto", progetto, "--chi", chi, "--quando", quando, "--", testo], esito: "Aggiunto" };
}

// Arturo non aggiunge un todo quasi uguale a uno aperto: esce con 4 e lo nomina, ogni fonte a modo suo ("simile a #1
// Titolo, aperto: …" o "GIA' SIMILE: general/1 (active) "Titolo" — …"). Riprovare non serve, un titolo diverso sì (#7990).
export const GEMELLO = 4;
export function fraseGemello(errore) {
  const m = /simile[^"]*"(.+)"/i.exec(errore) ?? /simile a #\d+ (.+), (?:aperto|in corso|fermo)\b/i.exec(errore);
  return `C'è già un todo quasi uguale${m ? `: "${m[1]}"` : ""}. Se è un altro lavoro, cambia il titolo.`;
}

// I gesti della checklist di Volta (checklist.js, 17/11/2026) sulle righe legate a un todo: gli argv di
// `arturo todo`, gli stessi del pannello e del menu Altro. `scelte`: { [n]: { gesto, nota } }. Scarta porta la
// nota della riga come motivo, altrimenti SCARTATA_DALLA_CHECKLIST. Una riga senza todo legato non ha gesti qui:
// la sua scelta arriva solo alla sessione, nel testo.
export const SCARTATA_DALLA_CHECKLIST = "Scartato dalla checklist di Volta";
export function gestiChecklist(lista, scelte = {}) {
  const out = [];
  for (const v of (lista?.filoni ?? []).flatMap((f) => f?.voci ?? [])) {
    const t = v.todo;
    const g = scelte?.[v.n]?.gesto;
    if (!g || !t || !Number.isInteger(t.id) || typeof t.titolo !== "string") continue;
    const nota = String(scelte?.[v.n]?.nota ?? "").replace(/\s+/g, " ").trim();
    if (g === "fatto") out.push({ n: v.n, ...fatto(t) });
    else if (g === "scarta") out.push({ n: v.n, argv: ["scarta", String(t.id), atteso(t), "--", nota || SCARTATA_DALLA_CHECKLIST], esito: "Scartato" });
    else if (g === "rimanda") out.push({ n: v.n, esito: "Spostato a più avanti", argv: ["modifica", String(t.id), atteso(t), "--quando", "più avanti"] });
    else if (g === "chi") {
      // a chi va lo dice la scelta (`a`, versoGesto di sessioni.js): già suo, non si riscrive (#7885)
      const chi = scelte[v.n].a ?? (t.chi === "io" ? "tu" : "io");
      if (chi !== t.chi) out.push({ n: v.n, argv: ["modifica", String(t.id), atteso(t), "--chi", chi], esito: chi === "io" ? "Ora lo fa: Arturo" : "Ora lo fai tu" });
    }
  }
  return out;
}
