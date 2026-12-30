#!/usr/bin/env python3
"""schermate: le immagini dei README di Volta, fotografate in una finestra di prova con dati inventati.

  python3 volta/schermate.py [CARTELLA] [--app installata|build] [--tieni]

CARTELLA è docs/img, se non la dici. La finestra è quella di prova-dal-vero.py: casa, core e Arturo finti. Qui cambia
quello che ci sta dentro: progetti, sessioni, macchine, cose da fare e testi sono tutti inventati, e della casa della
persona resta solo l'aspetto. Con --tieni la finestra resta aperta a fine giro: si chiude con
`python3 volta/prova-dal-vero.py chiudi`.

Dopo ogni giro le immagini si guardano una per una: un nome vero in una foto finisce in un repository pubblico.
Solo libreria standard, solo macOS.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("prova_dal_vero", QUI / "prova-dal-vero.py")
pv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pv)

LARGA, ALTA = 1600, 1000
MACCHINE = [{"macchina": "Studio", "host": "qui", "questa": True}, {"macchina": "Portatile", "host": "Portatile", "questa": False}]

# slug: (titolo, reparto, giorni dall'ultimo riepilogo, prossimo passo, descrizione)
PROGETTI = {
    "guida-dei-fiumi": ("Guida dei fiumi", "libri", 0, "rileggo il capitolo sulle sorgenti.", "una guida tascabile a dodici fiumi da camminare"),
    "atlante-dei-semi": ("Atlante dei semi", "libri", 1, "ordino le schede per famiglia.", "duecento schede di semi antichi, con le foto"),
    "mostra-lanterne": ("Mostra delle lanterne", "eventi", 0, "confronto i due preventivi delle luci.", "una mostra di lanterne di carta in un ex mulino"),
    "festa-del-raccolto": ("Festa del raccolto", "eventi", 2, "scrivo il programma della domenica.", "due giorni di mercato, musica e laboratori"),
    "podcast-mercato": ("Podcast del mercato", "voci", 0, "taglio la terza puntata.", "sei puntate fra i banchi di un mercato rionale"),
    "sito-libreria": ("Sito della libreria", "voci", 3, "provo la pagina degli incontri.", "il sito di una libreria di quartiere"),
}
REPARTI = (("libri", "Libri"), ("eventi", "Eventi"), ("voci", "Voci e siti"))

# (progetto, titolo, opzioni)
TODO = (
    ("guida-dei-fiumi", "Scegliere la foto di copertina fra le tre rimaste", ("--chi", "decidi", "--scadenza", "+1", "--priorita", "alta")),
    ("guida-dei-fiumi", "Telefonare alla tipografia per la prova di stampa", ("--chi", "tu", "--scadenza", "+2")),
    ("guida-dei-fiumi", "Controllare i chilometri di ogni tappa sulla mappa", ("--chi", "io")),
    ("guida-dei-fiumi", "Uniformare i nomi dei sentieri nei dodici capitoli", ("--chi", "io")),
    ("guida-dei-fiumi", "Scrivere la nota sull'acqua potabile", ("--chi", "io")),
    ("mostra-lanterne", "Scegliere fra i due preventivi delle luci", ("--chi", "decidi", "--scadenza", "+1", "--priorita", "alta")),
    ("mostra-lanterne", "Preparare i cartellini delle ventiquattro lanterne", ("--chi", "io")),
    ("atlante-dei-semi", "Rifare le quattro foto sfocate", ("--chi", "tu", "--scadenza", "+5")),
    ("podcast-mercato", "Scrivere la descrizione della terza puntata", ("--chi", "io", "--scadenza", "+3")),
    ("festa-del-raccolto", "Chiedere il permesso per il palco", ("--chi", "tu", "--scadenza", "+4", "--priorita", "alta")),
)

B, D, V, G, R, A, F = "\033[1m", "\033[2m", "\033[32m", "\033[33m", "\033[31m", "\033[36m", "\033[0m"
PALLA, SOTTO = "\033[37m⏺\033[0m", "  \033[2m⎿\033[0m  "

FIUMI = f"""{D}>{F} Controlla le tappe del capitolo 4 sulla mappa e dimmi dove i chilometri non tornano

{PALLA} Leggo il capitolo e confronto ogni tappa con la traccia nella cartella mappe.

{PALLA} {B}Leggo{F}(capitoli/04-sorgenti.md)
{SOTTO}186 righe

{PALLA} {B}Eseguo{F}(python3 mappe/misura.py capitoli/04-sorgenti.md)
{SOTTO}tappa 1   testo 11,2 km   traccia 11,3 km   {V}torna{F}
     tappa 2   testo  9,0 km   traccia  9,1 km   {V}torna{F}
     tappa 3   testo 14,5 km   traccia 17,8 km   {R}non torna{F}
     tappa 4   testo  8,4 km   traccia  8,4 km   {V}torna{F}

{PALLA} Trovato: la tappa 3 è più lunga di 3,3 km. Il testo salta la deviazione
  per il mulino, che la mappa segna come unico passaggio col fiume alto.

{PALLA} {B}Modifico{F}(capitoli/04-sorgenti.md)
{SOTTO}1 riga tolta, 2 aggiunte
     {R}- La tappa misura 14,5 km e segue sempre la riva sinistra.{F}
     {V}+ La tappa misura 17,8 km. Al ponte di legno si lascia la riva{F}
     {V}+ sinistra e si passa dal mulino.{F}

{PALLA} Fatto: la tappa 3 ora dice 17,8 km, e il totale del capitolo passa da
  43,1 a 46,4 km. Le altre tre tappe tornano.

  La tabella in fondo al libro riporta ancora il totale vecchio.
  La correggo adesso.

"""
SEMI = f"""{D}>{F} Metti in ordine le foto della cartella nuove

{PALLA} Ho guardato le {B}18{F} foto. Ti ho messo l'elenco qui accanto: per ognuna
  c'è una proposta, e il perché si legge cliccando la riga.

  Quando hai scelto premi {B}Manda ad Arturo{F}: sposto le foto nelle schede e
  metto da parte le altre, senza cancellarle.

"""
ALTRE = f"""{D}>{F} %s

{PALLA} %s

"""


def adesso(meno: float = 0) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - meno))


def iso(meno: float = 0) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - meno))


def carta(tipo: str, esito: str, domanda: str, opzioni: list, consiglio: str, meno: float, **altro) -> dict:
    return {"versione": 1, "quando": time.time() - meno, "fonte": altro.pop("fonte", "testo"), "tipo": tipo, "esito": esito, "domanda": domanda,
            "opzioni": opzioni, "raccomandazione": consiglio, "prove": [], "link": [], "menu": False, **altro}


# (id, progetto, titolo, macchina, stato, minuti fa, testo del terminale, altri campi)
SESSIONI = (
    ("fiumi001", "guida-dei-fiumi", "Tappe e chilometri del capitolo 4", 0, "lavora", 6, FIUMI, {"azione": "corregge la tabella dei totali"}),
    ("fiumi002", "guida-dei-fiumi", "Indice dei nomi dei sentieri", 1, "ferma", 48, ALTRE % ("Fai l'indice dei sentieri", "Fatto: 64 sentieri in ordine alfabetico, ognuno con la sua pagina."),
     {"risposta": "Fatto: 64 sentieri in ordine alfabetico, ognuno con la sua pagina."}),
    ("lanter01", "mostra-lanterne", "Preventivi delle luci", 0, "aspetta", 12, ALTRE % ("Confronta i due preventivi delle luci", "I due preventivi hanno la stessa spesa finale, ma il secondo comprende il montaggio."),
     {"chi": "claude", "risposta": "I due preventivi hanno la stessa spesa finale, ma il secondo comprende il montaggio.",
      "carta": carta("scelta", "I due preventivi hanno la stessa spesa finale, ma il secondo comprende il montaggio.",
                     "Quale preventivo tengo per le luci della mostra?", ["Il secondo, col montaggio compreso", "Il primo, e il montaggio lo fate voi"],
                     "Il secondo: a parità di spesa toglie due giorni di lavoro prima dell'apertura.", 700)}),
    ("lanter02", "mostra-lanterne", "Cartellini delle lanterne", 0, "aspetta", 4, ALTRE % ("Prepara i cartellini", "Per rifare i cartellini devo togliere la cartella delle prove vecchie."),
     {"chi": "claude", "aspetta": "Bash", "carta": carta("permesso", "Permesso", "Bash: rm -r cartellini/prove-vecchie", [], "", 240, fonte="permesso", motivo="cancellazione di una cartella")}),
    ("podcast1", "podcast-mercato", "Taglio della terza puntata", 1, "lavora", 9, ALTRE % ("Taglia le pause lunghe", "Ascolto la traccia e segno le pause oltre i due secondi."), {"azione": "segna le pause lunghe"}),
    ("semi0001", "atlante-dei-semi", "Foto da mettere nelle schede", 0, "ferma", 3, SEMI, {"risposta": "Ho guardato le 18 foto: l'elenco è qui accanto."}),
)

FOTO = {"id": "foto", "titolo": "Foto nuove dell'atlante", "sotto": "Diciotto foto. In grigio la mia proposta.",
        "colonne": [{"id": "nome", "nome": "Foto"}, {"id": "famiglia", "nome": "Famiglia", "filtro": True, "largo": 96},
                    {"id": "mb", "nome": "MB", "tipo": "numero", "somma": True, "unita": "MB", "largo": 48}],
        "azioni": [{"id": "scheda", "nome": "Nella scheda"}, {"id": "parte", "nome": "Da parte", "tono": "attenzione"}],
        "righe": [{"nome": n, "famiglia": f, "mb": m, "scelta": s, "perche": p} for n, f, m, s, p in (
            ("Fagiolo screziato 1", "Legumi", 4.2, "scheda", "È a fuoco su tutto il seme, e lo sfondo è quello delle altre schede."),
            ("Fagiolo screziato 2", "Legumi", 4.1, "parte", "È quasi uguale alla prima, ma l'ombra copre metà del seme."),
            ("Cece nero", "Legumi", 3.8, "scheda", "La scheda del cece nero non ha ancora una foto."),
            ("Lenticchia di montagna", "Legumi", 3.9, "scheda", "Si vede bene la grandezza, col righello accanto."),
            ("Farro piccolo", "Cereali", 5.0, "scheda", "La spiga e il seme stanno nella stessa immagine."),
            ("Orzo nudo 1", "Cereali", 4.7, "parte", "È mossa: il bordo del seme non si legge."),
            ("Orzo nudo 2", "Cereali", 4.8, "scheda", "Stessa inquadratura della prima, a fuoco."),
            ("Grano saraceno", "Cereali", 4.4, "scheda", "I tre spigoli del seme si contano."),
            ("Miglio rosso", "Cereali", 3.6, "scheda", "Il colore torna con la descrizione della scheda."),
            ("Zucca costoluta", "Orto", 5.3, "scheda", "Mostra il seme aperto, che nella scheda manca."),
            ("Pomodoro giallo", "Orto", 3.1, "parte", "I semi sono ancora bagnati e sembrano più scuri."),
            ("Bietola a coste", "Orto", 3.3, "scheda", "Il glomerulo si vede intero."),
            ("Lattuga riccia", "Orto", 2.9, "scheda", "Il seme è lungo quattro millimetri, e il righello lo dice."),
            ("Cavolo nero", "Orto", 3.0, "parte", "Lo sfondo è verde, le altre schede lo hanno grigio."),
            ("Girasole basso", "Fiori", 4.6, "scheda", "Le righe del guscio sono nitide."),
            ("Calendula", "Fiori", 3.7, "scheda", "Tre forme dello stesso seme, una accanto all'altra."),
            ("Papavero", "Fiori", 2.8, "scheda", "L'ingrandimento mostra la rete sulla superficie."),
            ("Fiordaliso", "Fiori", 3.2, "parte", "Il ciuffo è tagliato dal bordo."))]}

# La sonda che risponde al posto di quella vera: due macchine inventate, e le sessioni le mette sonda-finta.py.
SONDA = '''import json, sys
d = {"versione": 1, "letto": __import__("time").strftime("%%Y-%%m-%%dT%%H:%%M:%%S"), "macchine": json.loads(%r), "sessioni": []}
a = sys.argv
if "--scrivi" in a[:-1]:
    open(a[a.index("--scrivi") + 1], "w", encoding="utf-8").write(json.dumps(d))
else:
    print(json.dumps(d))
'''
TERMINALE = ("printf '\\033]7501;state=%s:app=claude-code\\033\\\\'; printf '\\033[?25l'; clear; cat '%s'; "
             "printf '\\033[2m" + "─" * 60 + "\\033[0m\\n❯ \\n\\033[2m" + "─" * 60 + "\\033[0m\\n'; : attach %s; exec sleep 3600")


def riempi(c: dict) -> None:
    """La casa di prova coi soli dati inventati: toglie quelli degli scenari e tutto ciò che la persona ha di suo."""
    casa, cl = Path(c["casa"]), Path(c["home"]) / ".claude"
    pv.guardia(casa)
    pv.guardia(cl)
    for via in (casa / "immagini", casa / "data", casa / "seen.json", casa / "installed.json", cl / "data", cl / "cache"):
        if via.is_dir():
            shutil.rmtree(via)
        elif via.exists():
            via.unlink()
    arturo = json.loads((casa / "arturo.json").read_text(encoding="utf-8"))
    arturo.pop("base_da_scegliere", None)
    pv.scrivi_json(casa / "arturo.json", {**arturo, "chi": "Vera"})
    # il carattere e l'interlinea di chi installa Volta oggi, non quelli scelti da chi fotografa
    pv.scrivi_json(casa / "settings.json", {"telemetry": False, "sounds": {"enabled": False}})
    pv.scrivi_json(casa / "window.json", {"state": "windowed", "bounds": [120.0, 40.0, float(LARGA), float(ALTA)]})
    progetti = cl / "data" / "progetti"
    for d in (progetti, cl / "data" / "handoffs", cl / "data" / "memory" / "progetti"):
        d.mkdir(parents=True)
    (cl / "data" / "handoffs" / "INDEX.md").write_text("| Progetto | Ultimo handoff | Data | Stato | Prossimo passo |\n|---|---|---|---|---|\n", encoding="utf-8")
    pv.semina_progetti(c, tuple((s, time.strftime("%Y-%m-%d_09-10", time.localtime(time.time() - g * 86400)), passo, cosa, "esempio/%s" % s)
                                for s, (_t, _r, g, passo, cosa) in PROGETTI.items()))
    for s, (titolo, *_) in PROGETTI.items():
        f = cl / "data" / "memory" / "progetti" / ("progetto-%s.md" % s)
        f.write_text(f.read_text(encoding="utf-8").replace("status: active", "titolo: %s\nstatus: active" % titolo), encoding="utf-8")
    pv.scrivi_json(progetti / "cartelle.json", {"aree": [{"id": i, "titolo": t} for i, t in REPARTI], "cartelle": {s: {"area": v[1]} for s, v in PROGETTI.items()}})
    for progetto, titolo, opzioni in TODO:
        opzioni = [time.strftime("%Y-%m-%d", time.localtime(time.time() + int(o[1:]) * 86400)) if o.startswith("+") else o for o in opzioni]
        rc, out, err = pv.arturo_finto(c, "todo", "aggiungi", titolo, "--progetto", progetto, *opzioni)
        if rc != 0:
            raise pv.Errore("il todo %r non entra: %s" % (titolo, (err or out).strip()[-300:]))
    # la sonda: niente macchine vere nell'elenco
    sonda = Path(c["finti"]) / "sonda-schermate.py"
    sonda.write_text(SONDA % json.dumps(MACCHINE), encoding="utf-8")
    finti = Path(c["finti"]) / "finti.json"
    pv.scrivi_json(finti, {**json.loads(finti.read_text(encoding="utf-8")), "sonda_vera": str(sonda)})
    with open(c["nascite"], "w", encoding="utf-8") as f:
        for n, (ident, progetto, titolo, dove, stato, minuti, testo, altro) in enumerate(SESSIONI):
            video = Path(c["cartella"]) / ("%s.txt" % ident)
            video.write_text(testo, encoding="utf-8")
            m, segno = MACCHINE[dove], {"lavora": "working", "aspetta": "blocked"}.get(stato, "idle")
            f.write(json.dumps({"quando": adesso(minuti * 60), "id": ident, "sessionId": sid(n), "macchina": m["macchina"], "progetto": progetto, "prompt": titolo,
                                "sessione": {**m, "titolo": titolo, "stato": stato, "ultimo": iso(minuti * 60), "nata": iso(minuti * 60 + 3600 - n),
                                             "interazione": iso(minuti * 60), "persona": iso(minuti * 60 + 60), "risposta": titolo,
                                             "attach": ["/bin/sh", "-c", TERMINALE % (segno, video, ident)], **altro}}, ensure_ascii=False) + "\n")


def sid(n: int) -> str:
    return "80320000-0000-4000-8000-%012d" % n


def fai(b, *argomenti: str) -> None:
    rc, out = pv.comando(b.c, ["do", *argomenti])
    if rc != 0:
        raise pv.Errore("%s non riesce: %s" % (argomenti[0], out[-300:]))


def apri(b, ident: str) -> None:
    fai(b, "arturo.volta-%s" % ident)
    b.aspetta(lambda: pv.davanti(b.c) == ident, "la sessione %s davanti" % ident, 45)
    time.sleep(3)


def foto(b, cartella: Path) -> None:
    def scatta(nome: str) -> None:
        time.sleep(1.2)
        rc, out = pv.comando(b.c, ["shot", str(cartella / (nome + ".png"))])
        if rc != 0:
            raise pv.Errore("lo scatto %s non riesce: %s" % (nome, out[-300:]))
        print("  %s.png" % nome, flush=True)
    b.c_e("vr-qui-fiumi001", tetto=90)
    fai(b, "arturo.volta-gruppi-progetto")
    for ident in ("lanter01", "podcast1", "semi0001", "fiumi001"):
        apri(b, ident)
    b.c_e("todo-titolo", tetto=60)
    time.sleep(4)
    scatta("finestra")
    fai(b, "arturo.compito")
    time.sleep(1)
    b.scrivi("Prepara il programma della domenica della festa, un'ora per riga")
    scatta("nuova-richiesta")
    b.tasto("escape")
    b.tasto("escape")
    time.sleep(1)
    b.tasto("cmd-t")
    b.c_e("casa-doppioni", tetto=30)
    scatta("progetti")
    b.tasto("escape")
    time.sleep(1)
    fai(b, "arturo.coda")
    b.c_e("coda", "todo-tutti", tetto=60)
    b.clic("coda-rt-qui:lanter01")
    scatta("direttore-scelta")
    b.clic("coda-rt-qui:lanter02")
    b.c_e("coda-comando")
    scatta("direttore-permesso")
    b.tasto("escape")
    schede = Path(b.c["casa"]) / "cache" / "volta-schede"
    pv.guardia(schede)
    schede.mkdir(parents=True, exist_ok=True)
    n = [s[0] for s in SESSIONI].index("semi0001")
    pv.scrivi_json(schede / ("%s.json" % sid(n)), {**FOTO, "versione": "80328032"})
    apri(b, "semi0001")
    b.c_e("ling-l-foto", "scheda-manda", tetto=45)
    b.clic("scheda-r-2")
    scatta("scheda")
    pv.riavvia(b, "arturo-carta")
    b.c_e("vr-qui-fiumi001", tetto=90)
    apri(b, "fiumi001")
    b.c_e("todo-titolo", tetto=60)
    time.sleep(4)
    scatta("tema-chiaro")


def main(argv: list) -> int:
    app = argv[argv.index("--app") + 1] if "--app" in argv[:-1] else "installata"
    liberi = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--app")]
    cartella = Path(liberi[0]).resolve() if liberi else pv.REPO / "docs" / "img"
    cartella.mkdir(parents=True, exist_ok=True)
    try:
        c = pv.prepara(app)
        riempi(c)
        foto(pv.Banco(pv.lancia(), cartella), cartella)
        return 0
    except pv.Errore as e:
        print("SCHERMATE: %s" % e, file=sys.stderr)
        return 1
    finally:
        if "--tieni" not in argv and pv.leggi_corsa():
            pv.chiudi()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
