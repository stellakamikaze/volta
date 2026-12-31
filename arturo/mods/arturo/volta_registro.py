"""Volta: il registro degli eventi di questa macchina, per capire dove le sessioni si inceppano (#5549, 14/11/2026).

  python3 volta_registro.py scrivi [--righe JSON]   righe JSON da stdin, una per evento, o una lista JSON
                                                   come argomento (la manda volta.js a lotti)
  python3 volta_registro.py voce EVENTO [campo=valore ...]   una riga dagli argomenti, per volta-claude.sh e
                                                   .ps1 (#7054): niente JSON da comporre nella shell
  python3 volta_registro.py riassunto [--ore N] [--json] [--tutte] [--livello L]   cosa è successo nelle ultime N
                                                   ore (24 di serie); --tutte anche sulle macchine di hc machine ls;
                                                   --livello avviso tiene solo avvisi ed errori

Un file per giorno, eventi-AAAA-MM-GG.jsonl, in <cartella di Volta>-registro (come cacheVolta("volta-registro")
di config.js): ~/.cache/volta-registro per la finestra vera, <HERDR_APP_HOME>/cache/volta-registro per una
finestra di prova, VOLTA_REGISTRO per i banchi. Non in cacheVolta(): volta.js rilegge l'elenco a ogni cambio
di quella cartella. I file più vecchi di TENUTA giorni si tolgono alla prima scrittura del giorno.

Una riga tiene solo i campi di CAMPI, tagliati: verbo, macchina, id corto della sessione, durata, esito, la
prima riga dell'errore, la scheda (terminale), il progetto e il livello (LIVELLI). Un campo nuovo di registra()
va aggiunto qui, altrimenti pulisci() lo scarta. Mai prompt, testo delle conversazioni o segreti. Una scrittura che non riesce non
ferma chi scrive: registra() non solleva mai.
Lo importano volta_sonda.py e volta_sposta.py (stessa cartella); volta.js lo chiama con `scrivi`.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # come gli altri script del mod: niente __pycache__ nella cartella (#5556)

TENUTA = 35  # la potatura del mese legge 30 giorni (VOLTA.md): con 14 una funzione usata poteva sembrare ferma (#8042)
# come e servizio dell'evento apri (step 5 del piano, 17/11/2026): com'è andato il clic e se prepara è servito
CAMPI = {"ora": 32, "fonte": 20, "evento": 40, "macchina": 60, "sid": 12, "esito": 20, "errore": 160, "come": 20, "servizio": 20,
         "terminale": 40, "progetto": 40, "livello": 8,
         # i gesti della finestra (#7318, 7/12/2026): l'uso del Direttore (azione, vista, tipo di riga) e i nomi
         # dei comandi e dei tasti che comando e permesso già mandavano e pulisci() scartava
         "azione": 20, "vista": 20, "tipo": 20, "gesto": 30, "tasto": 20, "verbo": 30,
         # le schede (21/12/2026): quante righe ha la scheda aperta, o quante scelte sono partite
         "righe": 8,
         # ogni lancio di claude --bg (#7054, 7/12/2026): dove è partito, cosa diceva ~/.claude.json in quel
         # momento (fidata: true, false, o none se non si legge), con quale casa e config, il codice d'uscita
         "cartella": 200, "fidata": 8, "casa": 120, "config": 120, "rc": 8,
         # le macchine spente di un giro della sonda (#7317), come testo: una lista pulisci() la scartava (12/12/2026)
         "spente": 200,
         # la copia nata da un congedo, che fa /fine al posto dell'originale (#7536, 14/12/2026)
         "copia": 12}
# Il livello di ogni riga (step 7 del piano, 18/11/2026), dal più basso. Chi scrive lo può dare; senza, viene
# dall'esito: ok o nessun esito è info, ripiego è avviso (il tentativo dopo prova, #5758), il resto è errore.
LIVELLI = ("debug", "info", "avviso", "errore")
# i campi in millisecondi: ms (la durata) e visibile (dal clic a Claude nella scheda, evento apri)
DURATE = ("ms", "visibile")
ID = re.compile(r"[^0-9A-Za-z-]")
# La bozza che la persona ha nella casella sta nell'errore mostrato a schermo (percheNonEntra di coda-logica.js), e qui no:
# il registro finisce anche nell'archivio di diagnosi (#8042)
BOZZA = re.compile(r"""(c'è già un testo): ".*""", re.S)


def cartella() -> Path:
    if os.environ.get("VOLTA_REGISTRO"):
        return Path(os.environ["VOLTA_REGISTRO"])
    serie = Path.home() / ".config" / "herdr-app"
    app = Path(os.environ.get("HERDR_APP_HOME") or serie)
    if os.path.normcase(os.path.abspath(app)) != os.path.normcase(os.path.abspath(serie)):
        return app / "cache" / "volta-registro"
    return Path.home() / ".cache" / "volta-registro"


def pulisci(d) -> dict | None:
    """La riga come entra nel registro, o None se non è un evento (manca evento o non è un oggetto)."""
    if not isinstance(d, dict) or not isinstance(d.get("evento"), str) or not d["evento"]:
        return None
    r = {}
    for k, n in CAMPI.items():
        v = d.get(k)
        if v is None or isinstance(v, (dict, list)):
            continue
        v = str(v)
        if k == "errore":
            v = BOZZA.sub(r"\1", (v.strip().splitlines() or [""])[0])
        if k == "sid":
            v = ID.sub("", v)
        r[k] = v[:n]
    if r.get("livello") not in LIVELLI:
        esito = r.get("esito")
        r["livello"] = "info" if esito in (None, "ok") else "avviso" if esito == "ripiego" else "errore"
    for k in DURATE:
        ms = d.get(k)
        if isinstance(ms, (int, float)) and not isinstance(ms, bool) and ms >= 0:
            r[k] = int(ms)
    quando = d.get("t")  # dal JS: millisecondi dall'epoca; l'ora si scrive qui, nell'ora locale
    if isinstance(quando, (int, float)) and not isinstance(quando, bool) and quando > 0:
        r["ora"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(quando / 1000))
    r.setdefault("ora", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    return r


def file_del_giorno(c: Path, giorno: str) -> Path:
    return c / ("eventi-%s.jsonl" % giorno)


def togli_vecchi(c: Path, oggi: float) -> None:
    limite = time.strftime("%Y-%m-%d", time.localtime(oggi - TENUTA * 86400))
    for f in c.glob("eventi-*.jsonl"):
        if f.stem[len("eventi-"):] < limite:
            try:
                f.unlink()
            except OSError:
                pass


def scrivi_righe(righe) -> int:
    """Aggiunge le righe al file di oggi. Torna quante ne ha scritte; non solleva."""
    try:
        c = cartella()
        c.mkdir(parents=True, exist_ok=True)
        adesso = time.time()
        f = file_del_giorno(c, time.strftime("%Y-%m-%d", time.localtime(adesso)))
        if not f.exists():
            togli_vecchi(c, adesso)
        buone = [x for x in (pulisci(r) for r in righe) if x]
        if not buone:
            return 0
        testo = "".join(json.dumps(x, ensure_ascii=True, separators=(",", ":")) + "\n" for x in buone)
        with open(f, "a", encoding="utf-8") as fh:  # append: due scrittori insieme non si cancellano
            fh.write(testo)
        return len(buone)
    except (OSError, ValueError, TypeError):
        return 0


def registra(evento, fonte="sonda", **campi) -> None:
    """Un evento da Python. Non solleva mai: il registro non deve fermare Volta."""
    scrivi_righe([dict(campi, evento=evento, fonte=fonte)])


class Durata:
    """with Durata("giro", macchina=m) as d: ... ; d.esito = "errore"; d.errore = "..." -> una riga con ms."""

    def __init__(self, evento, fonte="sonda", **campi):
        self.evento, self.fonte, self.campi = evento, fonte, campi
        self.esito, self.errore = "ok", None

    def __enter__(self):
        self.t = time.monotonic()
        return self

    def __exit__(self, tipo, valore, _tb):
        if tipo is not None:
            self.esito, self.errore = "eccezione", "%s: %s" % (tipo.__name__, valore)
        registra(self.evento, self.fonte, ms=(time.monotonic() - self.t) * 1000, esito=self.esito,
                 errore=self.errore, **self.campi)
        return False


def livello(r: dict) -> int:
    """Il rango del livello di una riga; una riga scritta prima del 18/11 non ha il campo e lo prende dall'esito."""
    v = r.get("livello")
    if v not in LIVELLI:
        e = r.get("esito")
        v = "info" if e in (None, "ok") else "avviso" if e == "ripiego" else "errore"
    return LIVELLI.index(v)


def leggi(ore: float, minimo: str = "debug") -> list:
    c = cartella()
    soglia = LIVELLI.index(minimo) if minimo in LIVELLI else 0
    dal = time.time() - ore * 3600
    giorni = {time.strftime("%Y-%m-%d", time.localtime(dal + i * 86400)) for i in range(int(ore // 24) + 2)}
    righe = []
    for g in sorted(giorni):
        f = file_del_giorno(c, g)
        try:
            testo = f.read_text(encoding="utf-8")
        except OSError:
            continue
        for x in testo.splitlines():
            try:
                d = json.loads(x)
            except ValueError:
                continue  # una riga a metà (scrittura interrotta): si salta
            try:
                t = time.mktime(time.strptime(d.get("ora", "")[:19], "%Y-%m-%dT%H:%M:%S"))
            except (ValueError, TypeError):
                continue
            if t >= dal and livello(d) >= soglia:
                righe.append(d)
    return righe


def quantile(v: list, q: float) -> int:
    """Il quantile q col rango più vicino: la mediana di [1, 9] è 1, il p95 è 9."""
    s = sorted(v)
    return s[min(len(s) - 1, max(0, math.ceil(q * len(s)) - 1))] if s else 0


def riassunto(righe: list) -> dict:
    """Per fonte, evento e macchina: quante volte, quanti errori, durate (mediana, p95, massimo) e gli
    errori più frequenti. "ripiego" non è un errore: il tentativo non è partito e quello dopo prova (#5758)."""
    gruppi = {}
    for r in righe:
        k = (r.get("fonte", ""), r.get("evento", ""), r.get("macchina", ""))
        g = gruppi.setdefault(k, {"volte": 0, "errori": 0, "ms": [], "messaggi": {}})
        g["volte"] += 1
        if r.get("esito") not in (None, "ok", "ripiego"):
            g["errori"] += 1
            m = r.get("errore") or r.get("esito")
            g["messaggi"][m] = g["messaggi"].get(m, 0) + 1
        if isinstance(r.get("ms"), int):
            g["ms"].append(r["ms"])
    voci = []
    for (fonte, evento, macchina), g in sorted(gruppi.items()):
        voci.append({"fonte": fonte, "evento": evento, "macchina": macchina, "volte": g["volte"],
                     "errori": g["errori"], "mediana_ms": quantile(g["ms"], 0.5), "p95_ms": quantile(g["ms"], 0.95),
                     "max_ms": max(g["ms"]) if g["ms"] else 0,
                     "messaggi": sorted(g["messaggi"].items(), key=lambda x: -x[1])[:3]})
    return {"righe": len(righe), "voci": voci}


def stampa(r: dict, ore: float, qui: bool = True) -> str:
    if not r["righe"]:
        return "registro: nessun evento nelle ultime %g ore%s" % (ore, " (%s)" % cartella() if qui else "")
    out = ["registro: %d eventi nelle ultime %g ore" % (r["righe"], ore),
           "%-10s %-24s %-22s %6s %6s %8s %8s %8s" % ("fonte", "evento", "macchina", "volte", "errori", "mediana", "p95", "max")]
    for v in r["voci"]:
        out.append("%-10s %-24s %-22s %6d %6d %7.1fs %7.1fs %7.1fs" % (
            v["fonte"][:10], v["evento"][:24], (v["macchina"] or "-")[:22], v["volte"], v["errori"],
            v["mediana_ms"] / 1000, v["p95_ms"] / 1000, v["max_ms"] / 1000))
        for m, n in v["messaggi"]:
            out.append("    %dx %s" % (n, m))
    return "\n".join(out)


def altre_macchine(ore: float, minimo: str = "debug") -> list:
    """[(nome, riassunto o {"errore"})] delle macchine collegate di Herdr: questo file gira là con hc exec
    (remoto() di volta_sonda.py), così non serve che il mod di là sia aggiornato. Il file viaggia compresso
    e senza commenti, come la SONDA: in base64 semplice erano 17760 caratteri, oltre gli 8191 di una riga
    di cmd.exe, e da Windows il registro diceva sempre errore.
    Si leggono insieme e con una scadenza sola, FASI["remoto"] secondi (#7492): prima una dopo l'altra, 40 s per
    ogni macchina spenta. Una che non ha risposto da poco ha il tetto corto, come nel giro (raccogli)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import base64  # noqa: PLC0415
    import zlib  # noqa: PLC0415
    from concurrent.futures import ThreadPoolExecutor  # noqa: PLC0415
    import volta_sonda as vs  # noqa: PLC0415
    entro = time.monotonic() + vs.FASI["remoto"]
    testo = vs.senza_commenti(Path(__file__).read_text(encoding="utf-8"))
    codice = ("import base64,sys,zlib;sys.argv=['r','riassunto','--json','--ore',%r,'--livello',%r];"
              "exec(compile(zlib.decompress(base64.b64decode(%r)),'volta_registro','exec'))"
              % (str(ore), minimo, base64.b64encode(zlib.compress(testo.encode(), 9)).decode()))

    def una(m):
        if m.get("stato") != "connected":
            return m["nome"], {"errore": m.get("perche") or "Herdr non la raggiunge"}
        fine = min(entro, time.monotonic() + vs.FASI["dorme"] + 0.5) if vs.dorme(m["nome"]) else entro
        try:
            rc, so, se, py = vs.remoto(m["nome"], codice, entro=fine)
            d = {"errore": "nessun Python"} if py is None else json.loads(so.strip().splitlines()[-1])
        except vs.NonRisponde as e:
            d = {"errore": str(e)[:160]}
        except (ValueError, IndexError):
            d = {"errore": vs.ultima_riga(so, se, rc)[:160]}
        return m["nome"], d

    lista = vs.macchine() or []
    with ThreadPoolExecutor(max_workers=max(1, len(lista))) as ex:
        return list(ex.map(una, lista))


# Le risposte JSON per Volta escono in ASCII, come in volta_sonda.py (#5536, 12/12/2026): su Windows lo
# stdout verso una pipe è cp1252, un "→" faceva cadere print e un'accentata arrivava storta.
def main(argv: list) -> int:
    if argv[:1] == ["scrivi"]:
        righe = []
        if "--righe" in argv:  # volta.js: exec di Herdr non ha stdin, il lotto arriva come lista JSON
            try:
                d = json.loads(argv[argv.index("--righe") + 1])
                righe = d if isinstance(d, list) else []
            except (IndexError, ValueError):
                righe = []
        else:
            for x in sys.stdin.read().splitlines():
                try:
                    righe.append(json.loads(x))
                except ValueError:
                    pass
        print(json.dumps({"scritte": scrivi_righe(righe)}))
        return 0
    if argv[:1] == ["voce"] and len(argv) > 1:
        campi = dict(x.split("=", 1) for x in argv[2:] if "=" in x)
        campi.setdefault("fonte", "terminale")
        print(json.dumps({"scritte": scrivi_righe([dict(campi, evento=argv[1])])}))
        return 0
    if argv[:1] == ["riassunto"]:
        ore = 24.0
        if "--ore" in argv:
            try:
                ore = max(0.1, float(argv[argv.index("--ore") + 1]))
            except (IndexError, ValueError):
                print("--ore vuole un numero", file=sys.stderr)
                return 2
        minimo = "debug"
        if "--livello" in argv:
            minimo = (argv[argv.index("--livello") + 1:] or [""])[0]
            if minimo not in LIVELLI:
                print("--livello vuole uno di: " + ", ".join(LIVELLI), file=sys.stderr)
                return 2
        r = riassunto(leggi(ore, minimo))
        if "--tutte" not in argv:
            print(json.dumps(r, ensure_ascii=True) if "--json" in argv else stampa(r, ore))
            return 0
        tutte = [("questa macchina", r)] + altre_macchine(ore, minimo)
        if "--json" in argv:
            print(json.dumps(dict(tutte), ensure_ascii=True))
        else:
            print("\n\n".join("== %s\n%s" % (n, d["errore"] if "errore" in d else stampa(d, ore, n == "questa macchina"))
                               for n, d in tutte))
        return 0
    print(__doc__.strip().splitlines()[2], file=sys.stderr)
    return 2


if __name__ == "__main__":
    # --entro di Volta (TETTI di tetti.js): `scrivi` non lancia figli, e questo file gira anche da solo
    # su un'altra macchina (altre_macchine), senza volta_sonda.py accanto: qui basta toglierlo.
    argv = sys.argv[1:]
    raise SystemExit(main(argv[2:] if argv[:1] == ["--entro"] else argv))
