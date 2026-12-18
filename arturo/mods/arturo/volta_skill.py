"""Volta: le skill che si possono attivare su questa macchina, per il pannello Skill (skillui.js, 18/12/2026).

  python3 volta_skill.py

Stampa una riga JSON: {"skill": [{nome, breve, descrizione, quando, argomenti, chi, da, categoria}], "categorie": [...]}.
Legge i file che legge Claude Code, senza lanciarlo: ~/.claude/skills e ~/.claude/commands, i plugin accesi, le
skill scaricate da claude.ai (skills/synced). Quelle di serie stanno dentro il programma e non in un file: le dice
SERIE, con le descrizioni prese dalla documentazione di Claude Code (code.claude.com/docs/en/commands, 18/12/2026).
Le skill di un solo progetto (.claude/skills della sua cartella) non ci sono: valgono solo lì.

`chi` dice chi la fa partire: "tutti" (la persona con /nome, o Claude da solo), "persona" (solo /nome) o "claude"
(solo Claude). Una skill spenta in skillOverrides non esce. VOLTA_SKILL_CASA: la cartella .claude (banchi).
Solo libreria standard, Python 3.8+.
"""
import json
import os
import re
import sys
from pathlib import Path

# Niente .pyc nella cartella del mod: Herdr ricarica il mod a ogni file nuovo (#5556, come volta_note.py).
sys.dont_write_bytecode = True

BREVE_MAX = 170   # caratteri della riga breve: due righe del pannello

GIORNATA, TESTI, DESIGN, CODICE, WEB, CONFIG, ALTRO = (
    "Giornata e progetti", "Testi e documenti", "Design e immagini", "Codice", "Ricerca e browser",
    "Claude e Arturo", "Altro")
CATEGORIE = (GIORNATA, TESTI, DESIGN, CODICE, WEB, CONFIG, ALTRO)

# Le skill di serie di Claude Code: nome, categoria, chi, descrizione.
SERIE = (
    ("batch", CODICE, "persona", "Divide una modifica grande in 5-30 parti indipendenti, mostra il piano e le affida a più agenti in parallelo."),
    ("claude-api", CODICE, "tutti", "Carica la documentazione dell'API di Claude: modelli, prezzi, parametri, strumenti e migrazioni."),
    ("claude-approvals", CONFIG, "persona", "Scrive, spiega o regola le politiche di approvazione di Claude (Claude Approvals)."),
    ("claude-in-chrome", WEB, "tutti", "Fa lavorare Claude nel tuo Chrome: apre pagine, compila moduli, legge la console."),
    ("code-review", CODICE, "tutti", "Cerca gli errori nelle modifiche in corso, in una PR o in un ramo. Con --fix li corregge."),
    ("dataviz", DESIGN, "tutti", "Le regole per grafici e dashboard: forma giusta per i dati, colori leggibili, etichette."),
    ("debug", CODICE, "persona", "Accende il registro della sessione e lo legge per capire cosa non funziona."),
    ("deep-research", WEB, "tutti", "Cerca sul web con più agenti, confronta le fonti e scrive un rapporto con le citazioni."),
    ("design-sync", DESIGN, "persona", "Pubblica su claude.ai il design system React del progetto."),
    ("doctor", CONFIG, "persona", "Controlla installazione, impostazioni, estensioni e CLAUDE.md, e propone le correzioni."),
    ("eval-builder", CODICE, "tutti", "Misura quanto funziona la revisione del codice sugli errori passati del progetto."),
    ("fewer-permission-prompts", CONFIG, "persona", "Trova i comandi di sola lettura che chiedono spesso il permesso e propone di approvarli."),
    ("init", CODICE, "persona", "Crea il CLAUDE.md di un progetto, con le istruzioni per Claude."),
    ("loop", GIORNATA, "tutti", "Ripete una richiesta a intervalli finché la sessione resta aperta."),
    ("plugin-authoring", CONFIG, "tutti", "Le istruzioni per scrivere un mod: temi, pannelli, comandi e agganci di Claude Code."),
    ("run", CODICE, "tutti", "Avvia l'app del progetto e la usa, per vedere una modifica funzionare."),
    ("run-skill-generator", CODICE, "persona", "Insegna a /run e /verify come si avvia l'app di questo progetto."),
    ("schedule", GIORNATA, "tutti", "Crea e gestisce lavori di Claude nel cloud, a orario fisso o una volta sola."),
    ("security-review", CODICE, "persona", "Cerca i problemi di sicurezza nelle modifiche del ramo."),
    ("simplify", CODICE, "tutti", "Rilegge il codice cambiato e lo semplifica. Non cerca errori."),
    ("update-config", CONFIG, "tutti", "Cambia le impostazioni di Claude Code: permessi, variabili, agganci automatici."),
    ("verify", CODICE, "persona", "Avvia l'app e controlla che una modifica faccia quello che deve."),
    ("workflow-authoring", CODICE, "tutti", "La guida per scrivere un lavoro con più agenti (workflow)."),
)

# La riga in italiano delle skill di Anthropic scaricate da claude.ai, che hanno la descrizione in inglese.
ANTHROPIC = {
    "android-widget-builder": (DESIGN, "Crea o corregge un widget per la schermata Home di Android, nell'app di Claude."),
    "built-in-browser": (WEB, "Le istruzioni per usare il browser interno dell'app desktop di Claude."),
    "chrome-browser": (WEB, "Le istruzioni per lavorare nel tuo Chrome con l'estensione di Claude."),
    "computer-use": (WEB, "Le istruzioni per usare le app del computer con mouse, tastiera e schermo."),
    "deep-research": (WEB, "Ricerca su molte fonti e le unisce in un rapporto completo."),
    "iphone-widget-builder": (DESIGN, "Crea o corregge un widget per iPhone o iPad, nell'app di Claude."),
    "pdf": (TESTI, "Legge, unisce, divide, compila e crea file PDF, anche da scansioni."),
}

# Le parole che dicono la categoria. Nel nome valgono più che nella descrizione; a parità vince l'ordine scritto qui.
PAROLE = (
    (DESIGN, r"design|grafic\w*|diagramm\w*|slide|deck|render\w*|3d|svg|illustrazion\w*|interfacci\w*|landing|canvas|theme|frontend|ui|keynote|pagina web|schermo|spaziatura|tipografi\w*"),
    (TESTI, r"email|test[oi]|document[oi]|docs?|docx|pdf|scriv\w*|riscriv\w*|impagin\w*|voce|post|prompt|preventiv\w*|italiano"),
    (WEB, r"ricerca|research|browser|web|radar|annunc\w*|cerca|prospect"),
    (CONFIG, r"arturo|config\w*|settings|hook|plugin|mod|skill|system|audit|setup|permess\w*|aggiorna\w*|novit\w*|claude code|memoria|sicurezza"),
    (GIORNATA, r"session[ei]|todo|task|agenda|calendario|riunion\w*|call|giornata|settimana|progett[oi]|inizio|fine|decision\w*|monitor"),
    (CODICE, r"codice|code|bug|test|deploy|repository|api|refactor\w*|debug|review|github"),
)
NOTE_ARTURO = {
    "aggiorna": CONFIG, "concetti": CONFIG, "creaskill": CONFIG, "diagnosi": CONFIG, "dichiarazione": TESTI, "fine": GIORNATA,
    "guidami": CONFIG, "humanizer": TESTI, "inizio": GIORNATA, "italiano-semplificato": TESTI, "monitor": GIORNATA,
    "novita": CONFIG, "prompt-master": TESTI, "proponi": CONFIG, "revisione": CONFIG, "segnala": CONFIG, "setup": CONFIG,
    "sparring": GIORNATA, "system-audit": CONFIG, "todo": GIORNATA, "voce": TESTI, "anatomy": DESIGN, "diagram-design": DESIGN,
}


def leggi(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def leggi_json(p: Path) -> dict:
    try:
        d = json.loads(leggi(p) or "{}")
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def testata(testo: str) -> dict:
    """Le chiavi del primo livello del frontmatter: valori su una riga, fra virgolette, o a blocco (> e |)."""
    righe = testo.splitlines()
    if not righe or righe[0].strip() != "---":
        return {}
    fuori, chiave = {}, None
    for r in righe[1:]:
        if r.strip() == "---":
            break
        m = re.match(r"([A-Za-z_][\w-]*):(?:\s+(.*))?$", r)
        if m:
            chiave = m.group(1)
            v = (m.group(2) or "").strip()
            fuori[chiave] = [] if re.fullmatch(r"[>|][+-]?\d?", v) else [v]
        elif chiave and r[:1] in (" ", "\t"):
            fuori[chiave].append(r.strip())
    return {k: pulisci(" ".join(x for x in v if x)) for k, v in fuori.items()}


def pulisci(v: str) -> str:
    v = re.sub(r"\s+", " ", v).strip()
    if len(v) > 1 and v[0] == v[-1] == '"':
        try:
            return str(json.loads(v))
        except ValueError:
            return v[1:-1]
    if len(v) > 1 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def corpo(testo: str) -> str:
    """La prima riga di testo dopo il frontmatter: la descrizione di chi non ne ha una, come in Claude Code."""
    parti = re.split(r"^---\s*$", testo, maxsplit=2, flags=re.M)
    resto = parti[2] if testo.startswith("---") and len(parti) == 3 else testo
    return next((r.strip().lstrip("# ") for r in resto.splitlines() if r.strip()), "")


def breve(testo: str) -> str:
    """Le prime frasi intere che stanno in BREVE_MAX; una prima frase più lunga si taglia a una parola intera."""
    frasi = [f.strip() for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÈÀ/])|\s+[-–—]\s+(?=[A-Z])", testo) if f.strip()]
    frase = frasi[0] if frasi else ""
    for f in frasi[1:]:
        if len(frase) + 1 + len(f) > BREVE_MAX or not frase.endswith((".", "!", "?")):
            break
        frase += " " + f
    if len(frase) <= BREVE_MAX:
        return frase
    return frase[:BREVE_MAX].rsplit(" ", 1)[0].rstrip(" ,;:(") + "…"


def categoria(nome: str, descrizione: str) -> str:
    punti = []
    for i, (c, parole) in enumerate(PAROLE):
        r = re.compile(r"(?<!\w)(?:%s)(?!\w)" % parole, re.I)
        n = 4 * len(r.findall(nome.replace("-", " "))) + len({x.lower() for x in r.findall(descrizione)})
        punti.append((-n, i, c))
    meglio = min(punti)
    return meglio[2] if meglio[0] < 0 else ALTRO


def voce(file: Path, nome: str, da: str, categoria_nota: str = "") -> dict:
    testo = leggi(file)
    t = testata(testo)
    d = t.get("description") or corpo(testo)
    si = lambda k: t.get(k, "").lower() in ("true", "yes", "on")  # noqa: E731
    chi = "persona" if si("disable-model-invocation") else "claude" if t.get("user-invocable", "").lower() in ("false", "no", "off") else "tutti"
    return {"nome": nome, "breve": breve(d), "descrizione": d, "quando": t.get("when_to_use", ""),
            "argomenti": t.get("argument-hint", ""), "chi": chi, "da": da, "categoria": categoria_nota or categoria(nome, d)}


def cartella(radice: Path, da: str, prefisso: str = "", note: "dict | None" = None) -> list:
    """Le skill e i comandi di una cartella: skills/<nome>/SKILL.md e commands/<nome>.md."""
    fuori = {}
    for f in sorted(radice.glob("commands/*.md")):
        fuori[f.stem] = f
    # a parità di nome la skill vince sul comando, come in Claude Code
    for f in sorted(radice.glob("skills/*/SKILL.md")):
        if f.parent.name.lower() != "synced":
            fuori[f.parent.name] = f
    return [voce(f, prefisso + n, da, (note or {}).get(n, "")) for n, f in sorted(fuori.items())]


def dei_plugin(casa: Path, accesi: dict) -> list:
    installati = leggi_json(casa / "plugins" / "installed_plugins.json").get("plugins") or {}
    fuori = []
    for chiave, acceso in sorted(accesi.items()):
        if acceso is False:
            continue
        nome, _, mercato = chiave.partition("@")
        if mercato == "synced":
            cartelle = sorted((casa / "plugins" / "synced").glob("*/" + nome))
        else:
            voci = installati.get(chiave) or []
            cartelle = [Path(v["installPath"]) for v in voci[:1] if isinstance(v, dict) and v.get("installPath")]
        for c in cartelle[:1]:
            note = NOTE_ARTURO if mercato == "arturo" else {}
            fuori += cartella(c, "Arturo" if mercato == "arturo" else "Plugin " + nome, nome + ":", note)
    return fuori


def da_claude_ai(casa: Path) -> list:
    fuori = []
    for manifesto in sorted((casa / "skills" / "synced").glob("*/manifest.json")):
        for s in leggi_json(manifesto).get("skills") or []:
            nome = str(s.get("name") or "") if isinstance(s, dict) else ""
            file = manifesto.parent / nome / "SKILL.md"
            if not re.fullmatch(r"[\w-]+", nome) or not file.is_file():
                continue
            di_anthropic = str(s.get("source") or "").startswith("anthropic")
            v = voce(file, ("anthropic-skills:" if di_anthropic else "") + nome, "claude.ai")
            if di_anthropic and nome in ANTHROPIC:
                v["categoria"], v["breve"] = ANTHROPIC[nome]
            fuori.append(v)
    return fuori


def elenco(casa: Path) -> list:
    impostazioni = leggi_json(casa / "settings.json")
    accesi = impostazioni.get("enabledPlugins")
    scelte = impostazioni.get("skillOverrides")
    scelte = scelte if isinstance(scelte, dict) else {}
    permessi = impostazioni.get("permissions")
    negate = {m.group(1) for r in ((permessi if isinstance(permessi, dict) else {}).get("deny") or [])
              for m in [re.fullmatch(r"Skill\(([^()]+)\)", str(r))] if m}
    serie = [{"nome": n, "breve": d, "descrizione": d, "quando": "", "argomenti": "", "chi": chi, "da": "Di serie", "categoria": c}
             for n, c, chi, d in SERIE]
    if impostazioni.get("disableBundledSkills") is True:
        serie = [v for v in serie if v["nome"] == "doctor"]
    tutte, visti = [], set()
    # una skill della persona copre quella di serie con lo stesso nome
    for v in (cartella(casa, "Tue") + dei_plugin(casa, accesi if isinstance(accesi, dict) else {}) + da_claude_ai(casa) + serie):
        if v["nome"] in visti:
            continue
        visti.add(v["nome"])
        plugin = ":" in v["nome"] and v["da"] != "claude.ai"
        scelta = None if plugin else scelte.get(v["nome"], scelte.get(v["nome"].split(":")[-1]))
        if scelta == "off":
            continue
        if scelta == "user-invocable-only" or v["nome"] in negate:
            if v["chi"] == "claude":
                continue   # né la persona né Claude la possono attivare
            v["chi"] = "persona"
        tutte.append(v)
    ordine = {c: i for i, c in enumerate(CATEGORIE)}
    return sorted(tutte, key=lambda v: (ordine[v["categoria"]], v["nome"].split(":")[-1], ":" in v["nome"], v["nome"]))


def main() -> int:
    casa = Path(os.environ.get("VOLTA_SKILL_CASA") or Path.home() / ".claude")
    sys.stdout.buffer.write((json.dumps({"skill": elenco(casa), "categorie": list(CATEGORIE)}, ensure_ascii=False) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
