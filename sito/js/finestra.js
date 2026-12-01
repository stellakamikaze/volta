// La finestra di prova di Volta: dati finti, gesti veri (sessioni, Cerca, Direttore, per macchina).
// Senza script la pagina mostra lo stato iniziale scritto nell'HTML.
(() => {
  const lingua = document.documentElement.lang === "en" ? "en" : "it";
  const T = {
    it: {
      stati: { aspetta: "ti aspetta", lavora: "sta lavorando", finito: "ha finito", fermo: "aspetta un comando" },
      da: (m) => `da ${m} min`, su: "su", conta: { aspetta: (n) => `${n} ti ${n === 1 ? "aspetta" : "aspettano"}`, lavora: (n) => `${n} al lavoro`, finito: (n) => `${n} ${n === 1 ? "ha" : "hanno"} finito` },
      tasti: "⌘K cerca, ⌘J Direttore", direttore: "Direttore", direttoreSotto: "Tutte le sessioni per stato",
      gruppi: { aspetta: "Ti aspettano", lavora: "Lavorano", finito: "Hanno finito", fermo: "Aspettano un comando" },
      vuoto: "Nessuna sessione con questo nome", progetto: "progetto", copiato: "Copiato", copia: null,
      tu: "Tu", segnaposto: "Scrivi una risposta e premi Invio", fermo: "Questa sessione aspetta un tuo comando.",
      lavoro: "● Ricevuto. Ci lavoro.", fatto: "● Fatto. Ho aggiornato il file e chiuso il passo.",
    },
    en: {
      stati: { aspetta: "waiting for you", lavora: "working", finito: "done", fermo: "waiting for a command" },
      da: (m) => `for ${m} min`, su: "on", conta: { aspetta: (n) => `${n} waiting for you`, lavora: (n) => `${n} working`, finito: (n) => `${n} done` },
      tasti: "⌘K search, ⌘J Director", direttore: "Director", direttoreSotto: "Every session by state",
      gruppi: { aspetta: "Waiting for you", lavora: "Working", finito: "Done", fermo: "Waiting for a command" },
      vuoto: "No session with that name", progetto: "project", copiato: "Copied", copia: null,
      tu: "You", segnaposto: "Type a reply and press Enter", fermo: "This session is waiting for a command.",
      lavoro: "● Got it. Working on it.", fatto: "● Done. File updated, step closed.",
    },
  }[lingua];

  const it = lingua === "it";
  const sessioni = [
    { id: "bando", progetto: "Porto Ombra", macchina: "atelier", stato: "aspetta", min: 3,
      nome: it ? "Bozza del bando per la residenza" : "Draft of the residency call",
      righe: it
        ? [["", "● Ho scritto la bozza del bando in <span class=\"t-blu\">bando-residenza.md</span>: requisiti, scadenza e cosa mandare."], ["", "Prima di chiuderla mi serve una scelta."], ["t-domanda", "La scadenza la metto al 31 gennaio o al 15 febbraio?"]]
        : [["", "● I wrote the draft call in <span class=\"t-blu\">residency-call.md</span>: requirements, deadline and what to send."], ["", "Before I close it I need a choice."], ["t-domanda", "Should the deadline be 31 January or 15 February?"]] },
    { id: "fornitori", progetto: "Porto Ombra", macchina: "faro", stato: "lavora",
      nome: it ? "Elenco dei fornitori" : "List of suppliers",
      righe: it ? [["", "● Leggo i preventivi della cartella <span class=\"t-blu\">fornitori/</span> e li metto in una tabella."], ["t-muto", "Lettura di 6 file…"]]
        : [["", "● Reading the quotes in <span class=\"t-blu\">suppliers/</span> and putting them in a table."], ["t-muto", "Reading 6 files…"]] },
    { id: "menu", progetto: it ? "Il forno di via Lunga" : "The bakery on Long Street", macchina: "atelier", stato: "lavora",
      nome: it ? "Menu della settimana sul sito" : "This week's menu on the site",
      righe: it ? [["", "● Aggiorno la pagina del menu con i pani di questa settimana."], ["t-muto", "Modifica di menu.html…"]]
        : [["", "● Updating the menu page with this week's breads."], ["t-muto", "Editing menu.html…"]] },
    { id: "foto", progetto: it ? "Il forno di via Lunga" : "The bakery on Long Street", macchina: "atelier", stato: "finito",
      nome: it ? "Foto nuove nella galleria" : "New photos in the gallery",
      righe: it ? [["t-verde", "● Fatto: 12 foto ridimensionate e messe nella galleria, con il testo alternativo."]]
        : [["t-verde", "● Done: 12 photos resized and added to the gallery, with alt text."]] },
    { id: "capitolo", progetto: it ? "Tesi di Ada" : "Ada's thesis", macchina: "faro", stato: "aspetta", min: 12,
      nome: it ? "Note sul capitolo 2" : "Notes on chapter 2",
      righe: it ? [["", "● Ho letto il capitolo 2 e segnato tre passaggi poco chiari."], ["t-domanda", "Li riscrivo io o ti lascio solo le note a margine?"]]
        : [["", "● I read chapter 2 and marked three unclear passages."], ["t-domanda", "Should I rewrite them or just leave notes in the margin?"]] },
    { id: "bibliografia", progetto: it ? "Tesi di Ada" : "Ada's thesis", macchina: "faro", stato: "fermo",
      nome: it ? "Bibliografia in ordine" : "Bibliography in order",
      righe: it ? [["", "● Ho messo in ordine 48 voci della bibliografia."]] : [["", "● I sorted 48 bibliography entries."]] },
  ];

  const finestra = document.querySelector("[data-finestra]");
  if (!finestra) return;
  const $ = (s) => finestra.querySelector(s);
  const elenco = $("[data-elenco]"), area = $("[data-area]"), piede = $("[data-piede]");
  const cerca = $("[data-cerca]"), campoCerca = $("#campo-cerca"), esiti = $("[data-esiti]");
  let vista = "progetto", scelta = "bando", modo = "sessione", indiceCerca = 0;

  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const statoTesto = (s) => `${s.macchina}, ${T.stati[s.stato]}${s.stato === "aspetta" && s.min ? " " + T.da(s.min) : ""}`;
  const voce = (s) => `<button type="button" class="sessione sessione--${s.stato}" data-id="${s.id}"${s.id === scelta && modo === "sessione" ? ' aria-current="true"' : ""}><span class="sessione__nome">${esc(s.nome)}</span><span class="sessione__stato">${esc(statoTesto(s))}</span></button>`;

  function disegnaElenco() {
    const chiave = vista === "progetto" ? "progetto" : "macchina";
    const gruppi = [];
    for (const s of sessioni) {
      let g = gruppi.find((x) => x.nome === s[chiave]);
      if (!g) gruppi.push((g = { nome: s[chiave], voci: [] }));
      g.voci.push(s);
    }
    elenco.innerHTML = gruppi.map((g) => `<h3 class="gruppo">${esc(g.nome)}</h3>${g.voci.map(voce).join("")}`).join("");
    finestra.querySelectorAll("[data-vista]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.vista === vista)));
  }

  function disegnaPiede() {
    const n = (st) => sessioni.filter((s) => s.stato === st).length;
    piede.innerHTML = ["aspetta", "lavora", "finito"].filter((st) => n(st)).map((st) => `<span class="conta">${T.conta[st](n(st))}</span>`).join("") + `<span class="finestra__tasti">${T.tasti}</span>`;
  }

  function disegnaSessione() {
    const s = sessioni.find((x) => x.id === scelta);
    const righe = s.righe.map(([c, h]) => `<p${c ? ` class="${c}"` : ""}>${h}</p>`).join("");
    const puoi = s.stato === "aspetta" || s.stato === "fermo";
    area.innerHTML = `<div class="area__testata"><p class="area__titolo">${esc(s.progetto)}</p><p class="area__sotto">${esc(s.nome)}, ${T.su} ${esc(s.macchina)}</p></div>
      <div class="terminale" data-terminale aria-live="polite">${righe}</div>
      <form class="risposta" data-risposta><label class="visually-hidden" for="campo-risposta">${T.segnaposto}</label><span class="risposta__segno" aria-hidden="true">›</span><input id="campo-risposta" autocomplete="off" placeholder="${T.segnaposto}"${puoi ? "" : " disabled"}></form>`;
    const term = area.querySelector("[data-terminale]");
    term.scrollTop = term.scrollHeight;
    area.querySelector("[data-risposta]").addEventListener("submit", (e) => {
      e.preventDefault();
      const campo = e.target.querySelector("input");
      const testo = campo.value.trim();
      if (!testo) return;
      rispondi(s, testo);
    });
  }

  function rispondi(s, testo) {
    s.righe.push(["t-tu", `› ${esc(testo)}`], ["", T.lavoro]);
    s.stato = "lavora";
    tutto();
    setTimeout(() => {
      s.righe.push(["t-verde", T.fatto]);
      s.stato = "finito";
      tutto();
    }, 2200);
  }

  function disegnaDirettore() {
    const ordine = ["aspetta", "lavora", "fermo", "finito"];
    const blocchi = ordine.map((st) => {
      const v = sessioni.filter((s) => s.stato === st);
      return v.length ? `<div><h4>${T.gruppi[st]}</h4><ul role="list">${v.map((s) => `<li>${voce(s)}</li>`).join("")}</ul></div>` : "";
    }).join("");
    area.innerHTML = `<div class="area__testata"><p class="area__titolo">${T.direttore}</p><p class="area__sotto">${T.direttoreSotto}</p></div><div class="direttore">${blocchi}</div><div></div>`;
  }

  function tutto() {
    disegnaElenco();
    disegnaPiede();
    modo === "direttore" ? disegnaDirettore() : disegnaSessione();
  }

  function apri(id) { scelta = id; modo = "sessione"; tutto(); }

  function apriCerca() {
    cerca.hidden = false;
    campoCerca.value = "";
    indiceCerca = 0;
    disegnaEsiti();
    campoCerca.focus();
  }
  function chiudiCerca() { cerca.hidden = true; $(".colonna__cerca").focus(); }
  function trovati() {
    const q = campoCerca.value.trim().toLowerCase();
    const v = sessioni.filter((s) => !q || s.nome.toLowerCase().includes(q) || s.progetto.toLowerCase().includes(q));
    return v.sort((a, b) => (a.nome.toLowerCase().startsWith(q) ? 0 : 1) - (b.nome.toLowerCase().startsWith(q) ? 0 : 1));
  }
  function disegnaEsiti() {
    const v = trovati();
    indiceCerca = Math.min(indiceCerca, Math.max(v.length - 1, 0));
    esiti.innerHTML = v.length
      ? v.map((s, i) => `<li role="option" id="esito-${s.id}" data-id="${s.id}" aria-selected="${i === indiceCerca}"><span>${esc(s.nome)}</span><small>${esc(s.progetto)}</small></li>`).join("")
      : `<li aria-disabled="true"><span>${T.vuoto}</span></li>`;
    if (v.length) campoCerca.setAttribute("aria-activedescendant", `esito-${v[indiceCerca].id}`);
  }

  finestra.addEventListener("click", (e) => {
    const sess = e.target.closest(".sessione");
    if (sess) return apri(sess.dataset.id);
    const v = e.target.closest("[data-vista]");
    if (v) { vista = v.dataset.vista; return disegnaElenco(); }
    if (e.target.closest("[data-azione=cerca]")) return apriCerca();
    const es = e.target.closest(".cerca__esiti li[data-id]");
    if (es) { cerca.hidden = true; return apri(es.dataset.id); }
    if (e.target === cerca) chiudiCerca();
  });
  campoCerca.addEventListener("input", () => { indiceCerca = 0; disegnaEsiti(); });
  campoCerca.addEventListener("keydown", (e) => {
    const v = trovati();
    if (e.key === "ArrowDown") { e.preventDefault(); indiceCerca = Math.min(indiceCerca + 1, v.length - 1); disegnaEsiti(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); indiceCerca = Math.max(indiceCerca - 1, 0); disegnaEsiti(); }
    else if (e.key === "Enter" && v[indiceCerca]) { e.preventDefault(); cerca.hidden = true; apri(v[indiceCerca].id); }
    else if (e.key === "Escape") { e.preventDefault(); chiudiCerca(); }
  });

  // ⌘K e ⌘J (Ctrl su Windows e Linux) valgono solo quando la finestra di prova è in vista o ha il fuoco.
  let inVista = false;
  if ("IntersectionObserver" in window) new IntersectionObserver(([x]) => { inVista = x.isIntersecting; }, { threshold: 0.4 }).observe(finestra);
  document.addEventListener("keydown", (e) => {
    if (!(e.metaKey || e.ctrlKey) || !(inVista || finestra.contains(document.activeElement))) return;
    const k = e.key.toLowerCase();
    if (k === "k") { e.preventDefault(); apriCerca(); }
    if (k === "j") { e.preventDefault(); modo = modo === "direttore" ? "sessione" : "direttore"; tutto(); }
  });

  // I gesti a fianco guidano la stessa finestra.
  const gesti = document.querySelectorAll("[data-gesto]");
  gesti.forEach((g) => g.addEventListener("click", () => {
    gesti.forEach((x) => x.setAttribute("aria-pressed", String(x === g)));
    const cosa = g.dataset.gesto;
    cerca.hidden = true;
    if (cosa === "aspetta") {
      const s = sessioni.find((x) => x.stato === "aspetta") || sessioni[0];
      apri(s.id);
      const c = area.querySelector("#campo-risposta");
      if (c && !c.disabled) c.focus({ preventScroll: true });
    } else if (cosa === "cerca") { modo = "sessione"; tutto(); apriCerca(); }
    else if (cosa === "direttore") { modo = "direttore"; tutto(); }
    else if (cosa === "macchina") { vista = vista === "macchina" ? "progetto" : "macchina"; disegnaElenco(); }
    if (window.matchMedia("(max-width: 68rem)").matches) finestra.scrollIntoView({ behavior: "smooth", block: "start" });
  }));
  gesti.forEach((g) => g.setAttribute("aria-pressed", "false"));

  tutto();

  // Copia dei comandi.
  document.querySelectorAll("[data-copia]").forEach((b) => {
    const etichetta = b.textContent;
    b.addEventListener("click", async () => {
      const testo = document.getElementById(b.dataset.copia).textContent;
      try { await navigator.clipboard.writeText(testo); } catch { const r = document.createRange(); r.selectNodeContents(document.getElementById(b.dataset.copia)); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); return; }
      b.textContent = T.copiato; b.setAttribute("data-fatto", "");
      setTimeout(() => { b.textContent = etichetta; b.removeAttribute("data-fatto"); }, 1800);
    });
  });
})();
