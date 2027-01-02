// I comandi del mod: "arturo.<nome>", da un tasto, da herdr-app do o da una finestra del mod. Herdr li
// consegna a nextCommand() delle sole parti mostrate. Li esegue la barra (barra.js), che resta viva: una
// finestra che fa nascere una sessione manda il comando e si chiude, perché un overlay chiuso ferma il suo
// codice al primo await e la nascita resterebbe a metà. Qui c'è solo cosa chiede ogni comando: niente
// Herdr, così il banco lo prova con node.

// Il comando con cui la barra di stato chiede alla barra se riceve i comandi (testata.js, barra nascosta).
export const PING = "ci-sei";

// Il comando che apre un progetto (la finestra "Apri un progetto", "Fai il punto" della settimana).
export const comandoApri = (slug) => `arturo.apri-${slug}`;

// Il comando che fa nascere una conversazione nuova in un progetto (la tessera di ⌘T, 12/11/2026).
export const comandoConversazione = (slug) => `arturo.conversazione-${slug}`;

// Il comando che fa partire Claude su un todo (menu "Chi lo fa" del pannello Da fare, #6981). `hex`: il titolo
// mostrato, scritto con codifica() di sessioni.js, perché il nome di un comando non porta spazi né accenti.
export const comandoTodo = (slug, id, hex) => `arturo.lavoratodo-${slug}-${id}-${hex}`;

// Lo stesso per un todo già in corso: porta alla sessione che ci lavora, o la riapre (vista dei progetti, #8087).
export const comandoVaiTodo = (slug, id, hex) => `arturo.vaitodo-${slug}-${id}-${hex}`;

// Il comando che esegue una richiesta di "Cosa posso chiedere".
export const comandoSuggerimento = (id) => `arturo.suggerimento-${id}`;

// Cosa chiede il comando `c` (senza "arturo."): { verbo, arg, lungo }. `lungo`: il comando aspetta una
// nascita o uno scatto della finestra, e chi lo esegue non lo aspetta, altrimenti i comandi dopo restano
// in coda per minuti. L'ordine conta: "volta-nuova" e "volta-menu-<id>" vengono prima di "volta-<id>".
// Un comando che nessuno conosce ha verbo null.
export function instrada(c) {
  c = String(c ?? "");
  const dopo = (prefisso) => c.slice(prefisso.length);
  if (c === PING) return { verbo: "ci-sei", arg: null, lungo: false };
  if (c === "apri") return { verbo: "apri", arg: null, lungo: false };
  // "apri-<slug>": il progetto, nel suo spazio o in una sessione nuova.
  if (c.startsWith("apri-")) return { verbo: "progetto", arg: dopo("apri-"), lungo: true };
  // "conversazione-<slug>": una conversazione nuova nel progetto, anche se il suo spazio c'è già.
  if (c.startsWith("conversazione-")) return { verbo: "conversazione", arg: dopo("conversazione-"), lungo: true };
  // "lavoratodo-<slug>-<id>-<esadecimale>": Claude parte su quel todo, come col pulsante Lavoraci (#6981).
  const lt0 = /^lavoratodo-([a-z0-9][a-z0-9-]*)-(\d+)-((?:[0-9a-f]{4})+)$/.exec(c);
  if (lt0) return { verbo: "lavora-todo", arg: { slug: lt0[1], id: Number(lt0[2]), hex: lt0[3] }, lungo: true };
  const vt = /^vaitodo-([a-z0-9][a-z0-9-]*)-(\d+)-((?:[0-9a-f]{4})+)$/.exec(c);
  if (vt) return { verbo: "vai-todo", arg: { slug: vt[1], id: Number(vt[2]), hex: vt[3] }, lungo: true };
  // "compito": ⌘N, il dialogo del compito nuovo (compito.js, #6186). "compito-<progetto>-<esadecimale>" e
  // "compitoapri-…": il compito scritto, col progetto scelto (comandoCompito di compito-logica.js); l'argomento è il
  // comando intero, che la barra legge con leggiCompito.
  if (c === "compito") return { verbo: "compito", arg: null, lungo: false };
  // "compitoscritto-<esadecimale>": il dialogo aperto con quel testo già scritto (prove senza tastiera, herdr-app do).
  if (/^compitoscritto-(?:[0-9a-f]{4})+$/.test(c)) return { verbo: "compito", arg: dopo("compitoscritto-"), lungo: false };
  if (/^compito(apri)?-[a-z0-9-]+-(?:[0-9a-f]{4})+$/.test(c)) return { verbo: "compito-vai", arg: c, lungo: true };
  // "unisciprova-<esadecimale>-<esadecimale>": il dialogo dell'unione aperto già sull'anteprima di quei due progetti
  // (prove senza tastiera). "uniscivai-…": l'unione vera, che manda solo il pulsante Unisci (#6187). L'argomento è
  // il comando intero: lo legge leggiUnisci di progetti-logica.js. "unisci-<slug>": il dialogo, per scegliere dove entra.
  if (/^unisciprova-(?:[0-9a-f]{4})+-(?:[0-9a-f]{4})+$/.test(c)) return { verbo: "unisci-prova", arg: c, lungo: false };
  if (/^uniscivai-(?:[0-9a-f]{4})+-(?:[0-9a-f]{4})+$/.test(c)) return { verbo: "unisci-vai", arg: c, lungo: true };
  if (/^unisci-[a-z0-9][a-z0-9-]*$/.test(c)) return { verbo: "unisci", arg: dopo("unisci-"), lungo: false };
  // "rinomina-<slug>": il dialogo Rinomina di un progetto (rinominaui.js, #6681). Le sessioni usano "volta-gesto-rinomina-…".
  if (/^rinomina-[a-z0-9][a-z0-9-]*$/.test(c)) return { verbo: "rinomina-progetto", arg: dopo("rinomina-"), lungo: false };
  // "titolo-<slug>": lo stesso dialogo per il solo nome che si vede (#6967).
  if (/^titolo-[a-z0-9][a-z0-9-]*$/.test(c)) return { verbo: "titolo-progetto", arg: dopo("titolo-"), lungo: false };
  // "lottoprova-<esadecimale>-<esadecimale>…" e "lottovai-…": Unisci ed Elimina su più progetti (#6681). Il primo
  // pezzo è il progetto che resta, poi i perdenti. L'argomento è il comando intero: lo legge leggiLotto di progetti-logica.js.
  const lt = /^lotto(prova|vai)-(?:[0-9a-f]{4})+(?:-(?:[0-9a-f]{4})+)+$/.exec(c);
  if (lt) return { verbo: lt[1] === "vai" ? "lotto-vai" : "lotto-prova", arg: c, lungo: lt[1] === "vai" };
  // "doppioni": la revisione delle coppie di progetti che sembrano lo stesso (doppioniui.js, #6188).
  // "doppioniscarta-<esadecimale>-<esadecimale>": quella coppia non è un doppione e non torna. L'argomento è il
  // comando intero: lo legge leggiScartaDoppione di progetti-logica.js.
  if (c === "doppioni") return { verbo: "doppioni", arg: null, lungo: false };
  // "nuovoprogetto": il dialogo Nuovo progetto della schermata Progetti (nuovoui.js). "rileggiprogetti": la barra
  // rilegge i progetti, dopo che il dialogo ne ha creato uno (22/11/2026).
  if (c === "nuovoprogetto") return { verbo: "nuovo-progetto", arg: null, lungo: false };
  // "collegadatabase": la sessione che collega il database approvato in Nuovo progetto (collegaDatabase di aperture.js, #6982).
  if (c === "collegadatabase") return { verbo: "collega-database", arg: null, lungo: true };
  // "copiagithub": la sessione che accende la copia privata chiesta in Nuovo progetto (copiaGithub di aperture.js, #6982).
  if (c === "copiagithub") return { verbo: "copia-github", arg: null, lungo: true };
  if (c === "rileggiprogetti") return { verbo: "rileggi-progetti", arg: null, lungo: false };
  if (/^doppioniscarta-(?:[0-9a-f]{4})+-(?:[0-9a-f]{4})+$/.test(c)) return { verbo: "doppioni-scarta", arg: c, lungo: true };
  // "doppioniscartate": la revisione aperta già sull'elenco delle coppie scartate (prove senza tastiera, #6268).
  if (c === "doppioniscartate") return { verbo: "doppioni-scartate", arg: null, lungo: false };
  // "doppioniriprendi-<esadecimale>-<esadecimale>": la coppia scartata torna fra le probabili (#6268).
  if (/^doppioniriprendi-(?:[0-9a-f]{4})+-(?:[0-9a-f]{4})+$/.test(c)) return { verbo: "doppioni-riprendi", arg: c, lungo: true };
  // "menuprogetto-<slug>", "menutessera-<slug>" e "menutestata-<slug>": il menu del tasto destro su un progetto della
  // colonna, su una tessera di ⌘T e sul titolo in alto, senza clic (prove, herdr-app do).
  const mp = /^menu(progetto|tessera|testata)-([a-z0-9][a-z0-9-]*)$/.exec(c);
  if (mp) return { verbo: "menu-progetto", arg: { dove: mp[1] === "progetto" ? "colonna" : mp[1], slug: mp[2] }, lungo: false };
  if (c === "chiedi") return { verbo: "chiedi", arg: null, lungo: false };
  // "suggerimento-<id>": una richiesta di "Cosa posso chiedere".
  if (c.startsWith("suggerimento-")) return { verbo: "suggerimento", arg: dopo("suggerimento-"), lungo: true };
  // "skill": il pannello con tutte le skill attivabili su questa macchina (skillui.js, 18/12/2026).
  if (c === "skill") return { verbo: "skill", arg: null, lungo: false };
  // "scheda-aperta-<righe>" e "scheda-mandata-<scelte>": l'uso delle schede (schedaui.js), per il registro eventi.
  const us = /^scheda-(aperta|mandata)-(\d+)$/.exec(c);
  if (us) return { verbo: "scheda-uso", arg: { azione: us[1], righe: Number(us[2]) }, lungo: false };
  // "piano-partito-<todo>" e "piano-fallito-<todo>": l'uso di "Lavoraci con un piano" (todo.js), per il registro eventi.
  const up = /^piano-(partito|fallito)-(\d+)$/.exec(c);
  if (up) return { verbo: "piano-uso", arg: { azione: up[1], righe: Number(up[2]) }, lungo: false };
  if (c === "settimana") return { verbo: "settimana", arg: null, lungo: false };
  // "guida" e "guida<N>": la guida, alla pagina N (da 1).
  if (/^guida\d?$/.test(c)) return { verbo: "guida", arg: Math.max(0, Number(dopo("guida") || 1) - 1), lungo: false };
  if (c === "nuova") return { verbo: "nuova", arg: null, lungo: true };
  // "nuova-<esadecimale>": Nuova richiesta col testo scritto nella ricerca (⌘K, #5369), quattro cifre
  // per carattere (comandoNuova di sessioni.js); la barra lo decodifica.
  if (/^nuova-(?:[0-9a-f]{4})+$/.test(c)) return { verbo: "nuova", arg: dopo("nuova-"), lungo: true };
  // "dove-scelta": apre il selettore di "Nasce su" (prove senza clic). Viene prima di "dove-<macchina>".
  if (c === "dove-scelta") return { verbo: "dove-scelta", arg: null, lungo: false };
  // "dove-<macchina>": la scelta di "Nasce su" (dove-qui per questa macchina).
  if (c.startsWith("dove-")) return { verbo: "dove", arg: dopo("dove-"), lungo: false };
  if (c === "nota") return { verbo: "nota", arg: null, lungo: true };
  // "nota-<id>": il velo aperto sulla nota <id>, dall'elenco delle note.
  if (c.startsWith("nota-")) return { verbo: "nota", arg: dopo("nota-"), lungo: true };
  if (c === "note") return { verbo: "note", arg: null, lungo: false };
  // "versione": la versione del mod e l'ultimo controllo, in un avviso (prove senza clic).
  if (c === "versione") return { verbo: "versione", arg: null, lungo: false };
  // "movimento", "movimento-acceso", "movimento-spento": l'interruttore delle animazioni (#5410); il primo
  // lo gira, gli altri due lo mettono (prove senza clic, herdr-app do).
  // "impostazioni": il menu di Impostazioni del piede (prove senza clic).
  // "dati-uso": il dialogo coi dati d'uso di Volta e la scelta (usoui.js, #7503).
  if (c === "dati-uso") return { verbo: "dati-uso", arg: null, lungo: false };
  if (c === "impostazioni") return { verbo: "impostazioni", arg: null, lungo: false };
  if (c === "movimento" || c === "movimento-acceso" || c === "movimento-spento") return { verbo: "movimento", arg: c === "movimento" ? null : c.endsWith("acceso"), lungo: false };
  // "muto", "muto-acceso", "muto-spento": i suoni degli avvisi (21/11/2026); il primo lo gira, "muto-acceso"
  // zittisce, "muto-spento" riaccende i suoni (dal menu, dal tasto, da herdr-app do).
  if (c === "muto" || c === "muto-acceso" || c === "muto-spento") return { verbo: "muto", arg: c === "muto" ? null : c.endsWith("acceso"), lungo: false };
  // "volta-gruppi-<macchina|progetto>": l'interruttore dell'elenco.
  if (c === "volta-gruppi-macchina" || c === "volta-gruppi-progetto") return { verbo: "gruppi", arg: dopo("volta-gruppi-"), lungo: false };
  // "volta-vista", "volta-vista-reparti", "volta-vista-sessioni": cosa mostra la colonna (#7957); il primo la gira.
  if (/^volta-vista(-reparti|-sessioni)?$/.test(c)) return { verbo: "vista", arg: c === "volta-vista" ? null : dopo("volta-vista-"), lungo: false };
  // "reparto-nuovo-<titolo>", "reparto-rinomina-<id>[-<titolo>]" e "reparto-elimina-<id>", "reparto-sposta-<id>-<progetto>": i gesti sui reparti, dal menu e
  // dal dialogo di repartomenu.js (#7957). Id e titolo in esadecimale: li legge leggiComandoReparto, sull'intero comando.
  if (/^reparto-(nuovo-(?:[0-9a-f]{4})+|rinomina-(?:[0-9a-f]{4})+(?:-(?:[0-9a-f]{4})+)?|elimina-(?:[0-9a-f]{4})+|sposta-(?:[0-9a-f]{4})+-(?:[0-9a-f]{4})+)$/.test(c)) return { verbo: "reparto", arg: c, lungo: false };
  // "casa": le tessere dei progetti al posto del terminale (⌘T dal 12/11/2026, #5371); "casa-chiudi" torna
  // al terminale (prove senza clic, herdr-app do).
  if (c === "casa" || c === "casa-chiudi") return { verbo: c, arg: null, lungo: false };
  // "casa-nodi", "casa-linee" e "casa-tessere": la schermata Progetti già su quella vista (#8087), come l'interruttore accanto al titolo.
  if (/^casa-(nodi|linee|tessere)$/.test(c)) return { verbo: "casa", arg: dopo("casa-"), lungo: false };
  // "coda": la Coda delle decisioni al posto del terminale (⌘J, #5720); "coda-rispondi-<chiave>-<esadecimale>":
  // la risposta scelta su una carta (comandoRisposta di coda-logica.js), per macchina:id.
  if (c === "coda") return { verbo: "coda", arg: null, lungo: false };
  // "giudice": il tasto G dell'Orchestratore, spegne o accende il giudice dei permessi su tutte le macchine.
  if (c === "giudice") return { verbo: "giudice", arg: null, lungo: false };
  // In fondo, se c'è, l'impronta della carta che la persona aveva davanti (improntaCarta, #7885).
  const cr = /^coda-rispondi-([^:]+:[0-9A-Za-z]+)-((?:[0-9a-f]{4})+)(?:-([0-9a-z]+))?$/.exec(c);
  if (cr) return { verbo: "coda-rispondi", arg: { chiave: cr[1], testo: cr[2], impronta: cr[3] ?? null }, lungo: false };
  // "coda-riga-<macchina:id>-<esadecimale>": il testo di N sulla riga di una sessione (comandoRiga, #7322).
  const cq = /^coda-riga-([^:]+:[0-9A-Za-z]+)-((?:[0-9a-f]{4})+)$/.exec(c);
  if (cq) return { verbo: "coda-riga", arg: { chiave: cq[1], testo: cq[2] }, lungo: false };
  // "coda-gesto-<chiave>-<esadecimale>": un gesto della carta col suo commento (comandoGesto di coda-logica.js).
  const cg = /^coda-gesto-([^:]+:[0-9A-Za-z]+)-((?:[0-9a-f]{4})+)$/.exec(c);
  if (cg) return { verbo: "coda-gesto", arg: { chiave: cg[1], dati: cg[2] }, lungo: false };
  // "checklist" (⌘⇧S): la ripartenza di /inizio della sessione davanti come checklist con le note
  // (checklist.js, 17/11/2026); "checklist-<chiave>" quella della sessione macchina:id, dalla Coda.
  if (c === "checklist") return { verbo: "checklist", arg: null, lungo: false };
  // "checklist-prova-<esadecimale>": i gesti di una persona sulla checklist sovrapposta, senza mouse (comandoProvaChecklist
  // di sessioni.js): Herdr non simula i clic, e così una prova vera passa dallo stesso codice del pulsante.
  const cp = /^checklist-prova-((?:[0-9a-f]{4})+)$/.exec(c);
  if (cp) return { verbo: "checklist-prova", arg: cp[1], lungo: false };
  const ck = /^checklist-([^:]+:[0-9A-Za-z-]+)$/.exec(c);
  if (ck) return { verbo: "checklist", arg: ck[1], lungo: false };
  // "volta-nuova": la scheda nuova (la prima tessera di ⌘T) è una sessione di Claude, non una shell (#5290).
  if (c === "volta-nuova") return { verbo: "volta-nuova", arg: null, lungo: true };
  // "volta-giro-avanti" e "volta-giro-indietro": ⌘↓ e ⌘↑, la sessione dopo o prima nell'elenco.
  if (c === "volta-giro-avanti" || c === "volta-giro-indietro") return { verbo: "volta-giro", arg: c.endsWith("avanti") ? 1 : -1, lungo: false };
  // "volta-aspetta": ⌘⇧↓ (Alt+↓ su Windows), la prossima sessione ferma su di te, anche senza scheda (#7506).
  if (c === "volta-aspetta") return { verbo: "volta-aspetta", arg: null, lungo: false };
  // "volta-chiudi": ⌘W (Ctrl+W su Windows) sulla scheda davanti: una sessione in background va in congedo
  // e fuori dall'elenco subito, il resto si chiude come in Herdr (12/11/2026).
  if (c === "volta-chiudi") return { verbo: "volta-chiudi", arg: null, lungo: false };
  // "volta-chiudi-<scheda>": la X di una scheda nella fila delle schede, lo stesso gesto su quella scheda.
  if (c.startsWith("volta-chiudi-")) return { verbo: "volta-chiudi", arg: dopo("volta-chiudi-"), lungo: false };
  // "volta-annulla": ⌘Z (Ctrl+Alt+Z su Windows) riapre l'ultima sessione chiusa mentre la riga dice ancora "Si
  // chiude fra N s · Annulla" (#5883); da herdr-app do è la prova senza mouse dello stesso gesto.
  if (c === "volta-annulla") return { verbo: "volta-annulla", arg: null, lungo: false };
  // "contesto" e "contesto-<slug>": la finestra del contesto di un progetto (contestoui.js); senza slug
  // quello dello spazio aperto.
  if (c === "contesto") return { verbo: "contesto", arg: null, lungo: false };
  if (c.startsWith("contesto-")) return { verbo: "contesto", arg: dopo("contesto-"), lungo: false };
  // "volta-menu-<id>": il menu del tasto destro su una sessione (#5291).
  if (c.startsWith("volta-menu-")) return { verbo: "volta-menu", arg: dopo("volta-menu-"), lungo: false };
  // "volta-altro-<id>": il riquadro "Altro" di una sessione.
  if (c.startsWith("volta-altro-")) return { verbo: "volta-altro", arg: dopo("volta-altro-"), lungo: false };
  // "volta-cambia-<nome|progetto>-<esadecimale>-<id>": il nome o il progetto nuovo di una sessione, dal
  // dialogo di cambio.js (#5292). L'argomento è il comando intero: lo legge cambiaComando di vista.js.
  if (c.startsWith("volta-cambia-")) return { verbo: "volta-cambia", arg: c, lungo: false };
  // "volta-spostatutto-<macchina>": tutte le sessioni spostabili su <macchina> (Sposta tutto su…, sposta.js).
  // Senza macchina: apre il popup che la chiede, da Impostazioni (22/12/2026).
  if (c === "volta-spostatutto") return { verbo: "volta-spostatutto", arg: null, lungo: false };
  if (c.startsWith("volta-spostatutto-")) return { verbo: "volta-spostatutto", arg: dopo("volta-spostatutto-"), lungo: false };
  // "volta-sposta-<chiave>-<macchina>": la sessione <chiave> (macchina:id, chiave di sessioni.js, #5643)
  // su un'altra macchina (sposta.js). La chiave viene prima: il nome di una macchina può avere trattini, e
  // l'id non ne ha, quindi il primo trattino dopo i due punti chiude la chiave. La forma di prima del
  // 14/11, "volta-sposta-<macchina>-<id>" senza due punti, vale ancora per herdr-app do: lì l'id è l'ultimo pezzo.
  // "volta-riprendi-<chiave>-<macchina>": Riprendi su… di una sessione di una macchina che non risponde
  const rk = /^volta-riprendi-([^:]+:[0-9A-Za-z]+)-(.+)$/.exec(c);
  if (rk) return { verbo: "volta-riprendi", arg: { macchina: rk[2], id: rk[1] }, lungo: false };
  const sk = /^volta-sposta-([^:]+:[0-9A-Za-z]+)-(.+)$/.exec(c);
  if (sk) return { verbo: "volta-sposta", arg: { macchina: sk[2], id: sk[1] }, lungo: false };
  const sp = /^volta-sposta-([^:]+)-([0-9A-Za-z]+)$/.exec(c);
  if (sp) return { verbo: "volta-sposta", arg: { macchina: sp[1], id: sp[2] }, lungo: false };
  // "volta-gesto-<verbo>-<chiave>": un gesto di "Altro" o del menu, per macchina:id (o il solo id, da herdr-app do).
  const g = /^volta-gesto-([a-z]+)-(.+)$/.exec(c);
  if (g) return { verbo: "volta-gesto", arg: { verbo: g[1], id: g[2] }, lungo: false };
  // "volta-<id>": lo stesso clic di una sessione di Volta, da tastiera o da herdr-app do.
  if (c.startsWith("volta-")) return { verbo: "volta", arg: dopo("volta-"), lungo: false };
  return { verbo: null, arg: null, lungo: false };
}

// Con la barra nascosta (⌘B) nessuno esegue i comandi: la barra di stato la mostra e rimanda il comando.
// Con la barra mostrata non fa niente, e il comando di controllo non si rimanda mai.
// La parte di Volta che un comando usa, per i dati d'uso (uso.js, #7503): un nome dell'elenco chiuso, null per un gesto che
// non ne ha uno (il muto, le impostazioni), false per un comando di servizio o di prova, che non è un gesto.
const PARTI_USO = {
  sessione: ["nuova", "volta-nuova", "conversazione", "volta", "volta-giro", "volta-aspetta", "volta-chiudi", "volta-annulla", "volta-riprendi",
    "volta-menu", "volta-altro", "volta-cambia", "volta-gesto"],
  compito: ["compito", "compito-vai", "lavora-todo", "vai-todo"],
  progetti: ["apri", "progetto", "casa", "casa-chiudi", "nuovo-progetto", "collega-database", "copia-github", "rinomina-progetto", "titolo-progetto", "contesto", "menu-progetto", "reparto", "vista"],
  coda: ["coda", "coda-rispondi", "coda-riga", "coda-gesto", "giudice"],
  checklist: ["checklist"],
  note: ["nota", "note"],
  sposta: ["volta-sposta", "volta-spostatutto"],
  unisci: ["unisci", "unisci-vai", "lotto-vai", "doppioni", "doppioni-scarta", "doppioni-scartate", "doppioni-riprendi"],
  suggerimenti: ["chiedi", "suggerimento"],
  skill: ["skill"],
  settimana: ["settimana"],
  guida: ["guida"],
};
const SERVIZIO = new Set([PING, "rileggi-progetti", "scheda-uso", "piano-uso", "versione", "dati-uso"]);
export function parteUso(verbo) {
  if (!verbo || SERVIZIO.has(verbo) || verbo.endsWith("-prova")) return false;
  return Object.keys(PARTI_USO).find((k) => PARTI_USO[k].includes(verbo)) ?? null;
}

export const daRimandare = (c, nascosta) => Boolean(nascosta) && c !== PING && instrada(c).verbo !== null;
