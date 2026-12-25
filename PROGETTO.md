# Volta

Questo file tiene le sezioni per il Grafo: Parti, Servizio, Persone e Strumenti. Le altre sezioni del metodo arrivano dopo.

## Parti
Sette parti. La sonda legge le sessioni, il core le tiene vive, il mod le disegna; le altre quattro portano Volta sulle macchine e la provano.

### Sonda delle sessioni
Cosa: gli script Python accanto al mod che leggono le sessioni di Claude Code di questa macchina e delle altre, le fanno nascere, le spostano e portano le note sulla finestra fra le macchine. I comandi verso le altre macchine passano da `hc exec --on`; solo il microfono usa ssh.
Dove: `arturo/mods/arturo/volta_sonda.py`, `volta_sposta.py`, `volta_note.py`, `volta_davanti.py`, `volta_registro.py`, `volta_microfono.py`, `volta_capo.py`, `volta_carte.py`, `volta_compito.py`.
Porte: il mod la lancia ogni 30 secondi e riceve l'elenco in `~/.cache/volta/sessioni.json`; per ogni gesto (nasci, sposta, congedo, ripresa) riceve dal mod un comando e restituisce una riga JSON; chiede al core le macchine e i comandi remoti.
Si prova con: `python3 volta/test-volta-sonda.py`, `python3 volta/test-volta-note.py`, `python3 volta/test-volta-davanti.py`, `python3 volta/test-volta-registro.py`, `python3 volta/test-volta-microfono.py`.

### Core di Volta
Cosa: l'app nativa in Rust, la fork di Herdr: finestra GPUI, terminali, mod in QuickJS e aggiornamento dell'app. Volta aggiunge poche patch, una per tema, elencate in `NOTICE`.
Dove: `src/` (fra le patch `update.rs`, `applog.rs`, `prova.rs`, `volta_microfono.rs` col suo aggancio in `terminal.rs`), `vendor/gpui-kit/`, `crates/ghostty-sys/`, `Cargo.toml`, `NOTICE`.
Porte: carica dal disco il mod, il layout e i temi; passa al mod `exec`, lo spazio `shared` e i comandi; scarica l'app nuova dal canale che pubblica la build; dà alla prova dal vero il verbo `herdr-app prova`.
Si prova con: `bash volta/prova-build.sh cargo test --locked` nel clone `~/src/volta-celeste`, mai dentro Documenti.

### Prova dal vero
Cosa: la prova con tasti e clic veri su una finestra di prova e su una casa finta di Arturo, senza toccare la Volta della persona. Sette scenari, ognuno con i suoi veleni.
Dove: `volta/prova-dal-vero.py`, `volta/arturo-finto.py`, `volta/sonda-finta.py`, `volta/prova-build.sh`, `volta/prova-veleni-rust.py`; nel core `src/prova.rs`.
Porte: riceve dal core il binario di prova e il verbo `prova`; lancia il mod in una casa finta e ne giudica gli effetti dai file e dai registri.
Si prova con: `python3 volta/test-volta-prova.py` e, dal vero, `python3 volta/prova-dal-vero.py fumo` (solo macOS).

### Mod dell'interfaccia
Cosa: il mod `arturo` in JavaScript che disegna tutto ciò che non è terminale: colonna dei progetti, testata, Da fare, tessere di ⌘T, Direttore, compito nuovo, note sulla finestra, Unisci e Cerca doppioni. Con layout, temi e tasti.
Dove: `arturo/mods/arturo/*.js`, `arturo/layouts/arturo.json`, `arturo/themes/`, `arturo/keys.json`, `arturo/keys-ctrl.json`.
Porte: legge l'elenco della sonda e le lancia i gesti; chiama i verbi di Arturo (`arturo progetti`, `arturo note`, `arturo contesto --json`); gira dentro il core; arriva sulle macchine dall'aggiornamento.
Si prova con: `python3 volta/test_herdr.py` e `herdr-app check` sulla cartella del mod.

### Build e pubblicazione
Cosa: sul Mac che pubblica tiene la fork sull'ultimo tag di Herdr, fa la build firmata e la mette nel canale. Firma il tag `volta-mod-<N>` del mod, lo dirama alle macchine e porta app e mod al repository dei tester e alle Releases pubbliche.
Dove: `volta/volta-sync.sh`, `volta/volta-agente.sh`, `volta/pubblica-mod.py`, `volta/dirama.py`, `volta/pubblica-beta.py`, `volta/igiene.py`, `scripts/package`, `scripts/mac-sign`.
Porte: prende i tag di Herdr e il codice del core; passa la build e `latest.json` al core e agli installatori; passa il tag firmato del mod all'aggiornamento sulle macchine.
Si prova con: `bash volta/test-volta-sync.sh`, `python3 volta/test-volta-dirama.py`, `python3 volta/test-volta-pubblica.py`, `python3 volta/test-volta-igiene.py`.

### Installatori
Cosa: i comandi di una riga che mettono Volta su un Mac nuovo: quello pubblico per chiunque e quello dei tester. Controllano i prerequisiti, scaricano l'app con sha256 e firma, installano core e mod e accendono il controllo orario.
Dove: `volta/install.sh`, `volta/beta/` (`installa.sh`, `disinstalla.sh`, `volta-beta`, `GUIDA.md`), `arturo/installa-herdr.sh`, `volta/installa-windows.ps1`.
Porte: ricevono app e mod dalla pubblicazione; consegnano la macchina all'aggiornamento con `volta_mod.py attiva`.
Si prova con: `python3 volta/test-volta-install.py` e `python3 volta/test-volta-beta.py`.

### Aggiornamento sulle macchine
Cosa: `volta_mod.py`, fuori dalla cartella del mod, che ogni ora e a ogni apertura prende il tag firmato più alto, lo verifica, passa `herdr-app check` e scambia il mod. Lo stesso giro aggiorna il core fuori dalla sandbox: decide python3, scrive l'aiutante firmato, il solo col permesso Gestione app, e porta le immagini dei progetti.
Dove: `arturo/volta_mod.py`, `arturo/volta-core/`, `arturo/firme/`, i LaunchAgent `org.stellakamikaze.volta.mod` e `org.stellakamikaze.volta.core`.
Porte: riceve dalla pubblicazione il tag `volta-mod-<N>` e la build; installa il mod per il core; scrive gli esiti che il mod mostra in Impostazioni.
Si prova con: `python3 volta/test-volta-mod.py`.

## Servizio
I momenti di Volta, dall'installazione al rilascio di una versione nuova.

### Installazione
Cosa: chi usa Volta incolla una riga nel Terminale. L'installatore controlla i prerequisiti, scarica l'app, installa core e mod e apre la finestra.
Con: Tester, Installatori, GitHub, Claude Code, macOS
Fonte: `README.md` (Installazione), `VOLTA.md` (L'installatore pubblico)

### Lettura dello stato
Cosa: ogni 30 secondi la sonda legge le sessioni di tutte le macchine. La colonna e il Direttore mostrano chi lavora, chi aspetta una risposta e chi è fermo.
Con: Chi mantiene Volta, Sonda delle sessioni, Mod dell'interfaccia, Herdr, Claude Code
Fonte: `arturo/mods/arturo/volta.js`, `PRODUCT.md` (Operating Context)

### Una richiesta nuova
Cosa: con ⌘T o ⌘N la persona scrive cosa vuole. Volta propone il progetto e fa nascere una sessione in background con `/inizio` sulla macchina scelta.
Con: Chi mantiene Volta, Mod dell'interfaccia, Sonda delle sessioni, Arturo, Claude in sessione
Fonte: `arturo/mods/arturo/volta_sonda.py` (nasci), `arturo/mods/arturo/volta_compito.py`, `VOLTA.md` (Il compito nuovo)

### Nota sulla finestra
Cosa: con ⌘⇧N la persona scatta la finestra e lascia a Claude una richiesta su un punto preciso. La nota arriva su tutte le macchine, e Claude la legge con `arturo note`.
Con: Chi mantiene Volta, Mod dell'interfaccia, Sonda delle sessioni, Arturo, Claude in sessione
Fonte: `arturo/mods/arturo/volta_note.py`, `PRODUCT.md` (Operating Context)

### Chiusura di una sessione
Cosa: ⌘W chiude la scheda subito. Dopo dieci secondi per annullare partono /fine, `claude stop` e `claude rm`.
Con: Chi mantiene Volta, Mod dell'interfaccia, Sonda delle sessioni, Claude Code
Fonte: `VOLTA.md` (Il ciclo di vita di una sessione chiusa, ⌘W da annullare)

### Rilascio di una versione
Cosa: chi mantiene Volta pubblica il mod e lancia `dirama.py`, che firma il tag e lo porta su ogni macchina e ai tester. Ogni mattina `volta-sync.sh` segue i tag di Herdr e pubblica la build nel canale.
Con: Chi mantiene Volta, Build e pubblicazione, Aggiornamento sulle macchine, Herdr, GitHub
Fonte: `volta/dirama.py`, `volta/volta-sync.sh`, `VOLTA.md` (Build e aggiornamenti)

## Persone

### Chi mantiene Volta
Cosa: un autore, non programmatore, che la usa tutto il giorno su tre macchine. Decide le funzioni, firma i rilasci e pubblica per i tester.
Con: Mod dell'interfaccia, Build e pubblicazione, GitHub
Fonte: `PRODUCT.md` (Users), `VOLTA.md` (La firma del mod)

### Tester
Cosa: chi usa Volta fuori dalla rete di chi la mantiene, su un Mac solo. Riceve app e mod dal repository dei tester o dall'installatore pubblico, e segnala con `volta-beta segnala`.
Con: Installatori, Aggiornamento sulle macchine, GitHub
Fonte: `PRODUCT.md` (Users), `VOLTA.md` (Distribuzione beta)

### Claude in sessione
Cosa: il modello che lavora dentro ogni sessione che Volta mostra. Scrive anche il codice di Volta, con i banchi del repository.
Con: Claude Code, Arturo, Sonda delle sessioni
Fonte: `PRODUCT.md` (Users), `VOLTA.md` (Banchi qui)

## Strumenti

### Herdr
Cosa: l'app open source da cui nasce Volta. Il suo core `herdr-core` tiene vivi i terminali e collega le macchine, e i suoi tag guidano la versione di Volta.
Con: Core di Volta, Sonda delle sessioni, Build e pubblicazione
Fonte: `README.md`, `NOTICE`, `VOLTA.md` (Come è fatta)

### Claude Code
Cosa: l'app di Anthropic delle sessioni che Volta mostra. La sonda ne legge le trascrizioni e le comanda con `claude --bg`, `claude stop` e `claude attach`.
Con: Sonda delle sessioni, Claude in sessione
Fonte: `arturo/mods/arturo/volta_sonda.py`, `README.md` (Cosa serve)

### Arturo
Cosa: l'harness di Claude Code a cui Volta fa da finestra. Volta ne chiama i verbi per progetti, note e contesto, e ne legge lo stato delle sessioni dagli hook.
Con: Mod dell'interfaccia, Claude in sessione
Fonte: `VOLTA.md` (Il mod di Arturo), `arturo/mods/arturo/config.js`

### GitHub
Cosa: tiene il codice, i tag firmati del mod, le Releases pubbliche dell'app e il repository dei tester.
Con: Build e pubblicazione, Installatori, Aggiornamento sulle macchine
Fonte: `VOLTA.md` (Il canale dell'app, La pubblicazione per i tester)

### macOS
Cosa: il sistema su cui Volta si pubblica: LaunchAgent per i giri orari, `sandbox-exec`, la firma con `codesign` e il permesso Gestione app per l'aiutante del core.
Con: Aggiornamento sulle macchine, Build e pubblicazione, Installatori
Fonte: `VOLTA.md` (Il core si aggiorna fuori dalla sandbox, L'aiutante firmato del core)
