# Volta

Volta è la finestra di Arturo (fino al 12/11/2026 Volta Celeste): una versione di [Herdr](https://github.com/herdrdev/herdr-app)
che mostra e apre le sessioni di Claude Code di tutte le macchine. Basata su Herdr, Apache 2.0.

## Come è fatta

- Ramo `volta`: l'ultimo tag di Herdr (`upstream`) più una serie corta di patch, una per tema
  (nome e icona, canale di aggiornamento, firma locale, NOTICE). L'elenco sta in `NOTICE`.
- Una modifica grossa a un file di Herdr sta in un file nostro, e in quello di Herdr resta solo la chiamata
  (#7024): `src/volta_microfono.rs`, `src/volta_eventi.rs`, `src/volta_marchio.rs` (nome e testi di `window.rs`).
  Un testo nuovo della finestra va in `volta_marchio.rs`.
- Restano di Herdr, per compatibilità: la CLI `herdr-app`, `herdr-core` e `hc`, `~/.config/herdr-app`,
  l'API dei mod e i layout. `volta` è un alias di `herdr-app`.
- Restano col nome vecchio, perché macOS e Windows ci legano permessi e attività: l'id del pacchetto
  `org.stellakamikaze.volta-celeste`, le etichette dei LaunchAgent, l'attività `VoltaCelesteMod`, la cartella
  `Programs\volta-celeste` su Windows e il segnaposto `>>> Volta Celeste` nel file di avvio della shell.
  Herdr compare davanti alla persona solo come "core di Volta".
- Versione: la stessa del tag di Herdr da cui parte (`herdr-app --version`).

## Il mod di Arturo (cartella `arturo/`)

- `arturo/` è la fonte del mod `arturo`, del layout, dei temi e dei lanciatori, e l'unica: dal 23/11/2026
  Arturo non ne tiene più una copia (era `shared/volta/` nel ramo `herdr`, prima `shared/volta-celeste/`; il
  ramo `herdr` è archiviato col tag `herdr-archiviato-2026-11-23`). Dello strato che Volta usa, in Arturo
  restano i verbi che Volta chiama: `arturo progetti` (anche `doppioni`, `unisci`, `elimina`, `nuovo`),
  `arturo note`, `arturo contesto --json`, `arturo sessione progetto`, e gli hook `herdr-stato.sh` e
  `titolo-sessione.py`. Volta cerca Arturo con `radice_di` di `volta_mod.py`.
- Cerca doppioni non calcola nel mod (23/11/2026): `cercaDoppioni` di `operazioni.js` chiama
  `arturo progetti doppioni --json --scartate <doppioni-scartati.json>`, e Arturo dà le coppie, il motivo e il
  progetto che resta. Il banco del calcolo sta in Arturo; qui HZ213 prova la chiamata e HZ187 le sole funzioni
  pure di `doppioni.js`. Il file delle scartate, il suo conto dei gesti e lo scarto restano di Volta.
- Ogni macchina con `mod_sorgente` in `~/.config/herdr-app/arturo.json` lo scarica da sola:
  `arturo/volta_mod.py controlla` gira all'apertura di Volta, ogni ora dal mod e ogni ora da un'attività
  del sistema (LaunchAgent `org.stellakamikaze.volta.mod`, o `VoltaCelesteMod` su Windows). Tiene un clone
  leggero in `~/.cache/volta/mod-git`, prende il tag firmato `volta-mod-<N>` più alto (vedi "La firma del
  mod"), passa `herdr-app check` sulla copia e scambia; il mod di prima resta
  in `~/.config/herdr-app/volta-mod/prima`. Si accende con `python3 arturo/volta_mod.py attiva <url>`, si
  spegne con `volta_mod.py manuale`; `volta_mod.py stato` dice versione ed ultimo esito, e alla voce `firma`
  l'ultimo tag verificato e installato.
- Un `contorno()` interrotto dopo lo scambio (6/12/2026) si rifà al giro dopo: `volta.js` uccide il controllo
  a 300 s, e VERSIONE dice già la versione nuova. `installa()` segna in `volta-mod/contorno.json` la versione
  il cui contorno è arrivato in fondo; il giro ALLINEATO senza quel segno rifà `contorno()` intero (layout,
  temi, firme, lanciatori, `volta_mod.py`), altrimenti solo tasti, aiutante e linea. Se `contorno()` fallisce
  ancora (un file bloccato), il giro lo dice con `CONTORNO:`, resta ALLINEATO, riallinea tasti e aiutante e
  riprova al giro dopo (rev-5/12 n.25). Banco VM87.
- **Un passo secondario rotto non ferma il giro (25/12/2026, #7028).** Linea, agente, riparazione, immagini, generatore,
  telemetria, leggibilità, comando, tasti, aiutante e log passano da `passo(nome, fare)` di `volta_mod.py`: il motivo va
  nell'uscita e in `guasti` di `mod-stato.json`, che `volta stato` mostra, e il mod si aggiorna lo stesso. Configurazione,
  tag e firma, versione, controllo e scambio restano fuori e fermano il giro. Un passo nuovo si scrive così. Banco VM125.
- **Il core si aggiorna fuori dalla sandbox (24/11/2026, #6466).** Il controllo orario gira in `sandbox-exec`
  senza Documenti. Lì `hc update` non riesce a passare da launchd e avvia il core "directly": il core nuovo
  eredita la sandbox, le schede in `~/Documents` danno EPERM e Volta le manda in congedo (MacBook, 22/11).
  Ora `core()` in sandbox scrive solo `~/.cache/volta/core-richiesta.json` ed esce con `rimandato`.
  L'aggiornamento lo fa il secondo LaunchAgent `org.stellakamikaze.volta.core`, senza sandbox, con
  `WatchPaths` sulla richiesta e un giro ogni ora: `volta_mod.py core-aggiorna`, che non tocca Documenti.
  Un aggiornamento riavvia il core e lascia vivi i terminali (`hc update --help`: "terminals keep running"): li tiene un
  processo a parte, l'holder, e l'app si ricollega. Le schede le chiude `hc server stop`. Fino al 25/12/2026 qui c'era
  scritto il contrario; la prova è un `hc server restart` in una `HC_SESSION` a parte: stesso holder, stesso programma.
  Il riavvio stacca comunque tutte le finestre per qualche secondo: come l'app, avviene solo fra le 2 e le 6
  e, sul Mac, col computer fermo da 30 minuti. Dopo l'aggiornamento un core in sandbox è `errore`. Il campo
  `core` di `programmi-stato.json` dice `libero` e `da`. `attiva` e `disattiva` scrivono e tolgono i due
  agenti; chi ha già il mod riceve il secondo al primo giro fuori dalla sandbox. A core spento l'agente
  non chiama `hc` (6/12/2026): `hc server status` lo riaccenderebbe, e un core fermato apposta tornava
  acceso entro un'ora. Banco VM65-VM69, VM86.
- **Chi aggiorna che cosa (25/12/2026, #7025).** Ogni pezzo ha un proprietario solo.
  - `Volta.app`: la scarica, la controlla e la scambia solo l'app (`src/update.rs`). `volta_mod.py` di notte le chiede
    soltanto di riavviarsi (`herdr-app do app.update`). Due eccezioni: `sposta_app()`, una volta sola, per chi ha ancora
    `Volta Celeste.app`, e gli installatori, solo se l'app manca.
  - Il core: `hc update` lo lancia chi ha il turno, cioè la cartella `~/.cache/volta/programmi.lucchetto`. La prendono
    `programmi()` e `core-aggiorna` di `volta_mod.py`, e l'app per i suoi tre `hc update` (il clic della persona, il primo
    avvio dopo un aggiornamento, un core troppo vecchio): passano tutti da `core_bin::update_to`, che chiede il turno a
    `src/volta_turno.rs`. Chi ha il turno rinnova la data della cartella ogni 10 s. Chi arriva secondo aspetta fino a 10
    minuti e trova il core già nuovo; oltre, l'app dice che un altro aggiornamento è in corso. Prima di questo turno il
    riavvio notturno dell'app e l'agente del core potevano lanciare `hc update` insieme, fra le 2 e le 6.
  - Un programma nuovo che aggiorna il core prende lo stesso turno. Test: `volta_turno::` in `src/volta_turno.rs`, VM114.
- **La linea fra i core su rete instabile (4/12/2026).** Tutte le sessioni di un'altra macchina passano da una
  sola linea ssh del core: herdr-core la chiude dopo `machine_timeout` + 15 s senza dati, e dopo una caduta
  riprova con un'attesa che sale fino a `HC_RECONNECT_MS` (default 30 s e 30 s). `linea_core()` di
  `volta_mod.py`, in testa a ogni controllo (anche senza rete: prima di scaricare, #7243) e a ogni
  installazione a mano, scrive `machine_timeout = 60` nel `config.toml` del core (un valore già scelto resta;
  `~/.config/herdr-core/config.toml`, su Windows `%APPDATA%/herdr-core/config.toml` come dice l'aiuto di hc,
  dove `installa-herdr.sh` scrive anche la shell Git Bash, rev-5/12 n.27)
  e mette `HC_RECONNECT_MS=2000` in launchd (`launchctl setenv`), nei due LaunchAgent e, su Windows, nelle
  variabili dell'utente, con l'avviso `WM_SETTINGCHANGE` a Explorer (6/12/2026, banco VM89): senza, Volta
  aperta da Start non la vedeva fino al prossimo accesso. Un valore già scritto senza avviso lo riceve una
  volta (segno `linea-avvisata.json` nella cache). Il core legge `machine_timeout` a ogni linea nuova, `HC_RECONNECT_MS` solo quando
  parte: al login parte prima del controllo, dal LaunchAgent herdr-core di `servizi-gui.sh`, che porta la
  variabile nel plist, oppure dall'app con `hc connect`, che gliela aggiunge se manca (`src/hc.rs`). Il
  controllo la mette anche senza aggiornamento automatico del mod, con `SPENTO` e `MANUALE` (rev-5/12 n.24). Oltre 75 s di buco il tetto è ssh (`ServerAliveCountMax=4`, nel codice del core). Banco VM84; VM91 prova
  i rami launchctl e registro con finti, che il Banco salta con `VOLTA_LINEA_PROVA`: la variabile si scrive solo se
  manca o è diversa.
- **L'aiutante firmato del core (25/11/2026, #6466; senza Python dal 25/12/2026, #7847).** Da launchd macOS nega a
  python3 la scrittura nel bundle di Herdr Core (protezione Gestione app), e `hc update` rifiuta con "update herdr-core
  the way it was installed". Il permesso va al programma che launchd lancia, e i figli lo ereditano. Lo ha
  `<app_home>/Volta Core.app`, un programma C firmato "Arturo firma locale" (`arturo/volta-core/`, requisito in
  `arturo/firme/volta-core.requisito`). Fino al 25/12 l'aiutante lanciava `volta_mod.py`, e il permesso di riscrivere le
  app passava a python3 e a ciò che python3 carica. Ora i compiti sono divisi:
  - L'agente `org.stellakamikaze.volta.core` lancia sempre python3, senza permesso: decide versione, fascia e computer
    fermo, tiene il turno e scrive l'esito.
  - `lancia_aiutante()` scrive la sola versione in `~/.cache/volta/core-ora.txt`, fa caricare a launchd il job
    `org.stellakamikaze.volta.core-ora`, che lancia l'aiutante una volta, e aspetta `core-esito.txt` fino a 330 s. Poi
    toglie job e file. Il job non sta in LaunchAgents: launchd lega un job caricato all'impronta del programma di
    allora, e un bundle nuovo sotto un job vecchio non parte.
  - `main.c` accetta solo numeri e punti, al più 32 caratteri, da una richiesta di meno di 10 minuti che non sia un
    collegamento. Ignora argomenti, `HOME` e ambiente. Fa nascere hc fermo, controlla che quel processo sia di Herdr
    (`dev.herdr.core`, team 2W9652Q7QR) e solo allora lo lascia partire con `update --version X --json`. Una richiesta
    falsa ottiene al più un core di Herdr più nuovo.
  Senza bundle, o con la firma che non regge, `hc update` lo lancia python3 e il campo `aiutante` dell'esito dice perché.
  Il rifiuto diventa l'esito `serve Gestione app`: la persona accende Volta Core in Impostazioni > Privacy e sicurezza >
  Gestione app, una volta per Mac. Una firma nuova con lo stesso certificato tiene il permesso: provato il 25/12 sul
  MacBook con un `hc update` vero da 0.1.22 a 0.1.23 in una casa finta. La decisione di macOS si legge con
  `/usr/bin/log show --last 5m --info --debug --predicate 'process == "tccd"'`, riga `kTCCServiceSystemPolicyAppBundles`.
  Dopo un cambio a `main.c` si lancia `sh arturo/volta-core/costruisci.sh` sul Mac col certificato: scrive l'impronta del
  sorgente nel bundle, e VM74 è rosso se non torna. `passo_aiutante()` porta il bundle anche al giro ALLINEATO, confronta
  byte e bit di esecuzione, e un suo rifiuto non fa fallire il mod. Col lucchetto dei programmi tenuto
  `agente_core_aggiorna` non fa bootout; ricarica l'agente se launchd ha ancora il job di prima, quello che lanciava
  l'aiutante. Il `rimandato` del giro in sandbox non copre un rifiuto dell'agente verso la stessa versione
  (`copre_agente`). Nel mod, `rigaMod` scrive "il core non si aggiorna" nel menu di Impostazioni con il gesto come avviso,
  e `controllaMod` manda una notifica una volta per versione (`avvisoCore` di sessioni.js, versione avvisata in shared
  `arturo.mod.core_avvisato`, che Herdr salva in shared.json). Banco: VM70-VM76, VM127 (`main.c` compilato con un hc di
  prova) e VM128 (il giro intero con un launchctl finto) in `volta/test-volta-mod.py`, HZ57 in `volta/test_herdr.py`.
- **La firma del mod (21/11/2026, #6244).** Il mod arriva solo da un tag annotato `volta-mod-<N>` firmato
  SSH, non più dalla punta del ramo `volta`. `scarica()` di `volta_mod.py` legge i tag del remoto
  (`ls-remote --tags`), porta il più alto con `fetch --depth 1` e lo verifica con `verifica_tag()` (copiata
  da `bin/aggiornamenti.py` di Arturo) e con `firme/volta.allowed_signers` della copia già installata. Solo
  dopo prende i file.
  - Chi firma: le chiavi `~/.ssh/volta-rilasci` del Mac fisso (`volta-fisso` dal 21/11, #6196: il file
    finisce nel repository pubblico di Arturo) e di un portatile (`volta-firma`), elencate in `arturo/firme/volta.allowed_signers`. La macchina Windows non firma.
  - Esito `compromesso` in `mod-stato.json`, mod invariato, "possibile compromissione" nel piede e in
    Impostazioni: tag leggero, nome dentro il tag diverso dal ref, chiave fuori elenco, N più basso di quello
    installato (`mod-tag.json` nella cache), stesso N con un altro oggetto. Si ricontrolla a ogni giro, e il mod
    riparte da solo quando il tag più alto torna firmato.
  - L'oggetto del tag si confronta solo con la stessa sorgente (6/12/2026): `mod-tag.json` la segna, e il
    repository dei tester firma di nuovo lo stesso `volta-mod-<N>`. Dopo `attiva <url>` con un'altra sorgente
    resta il pavimento di N, non l'oggetto. Un N più basso su un'altra sorgente (chi torna all'installatore
    pubblico, più indietro dei tester) non si installa, ma è un errore e non una compromissione: il mod resta
    quello installato finché la sorgente non arriva a N. Banco VM88.
  - Una verifica che non parte (git prima della 2.34, OpenSSH prima della 8.2) è un errore, non una
    compromissione: il mod resta fermo e si riprova.
  - Una chiave nuova entra solo dentro un mod firmato da una chiave già in elenco. Persa una chiave, l'altra
    firma il mod che porta la sostituta; perse tutte e due, il mod si reinstalla a mano.
  - Primo passaggio: le macchine col `volta_mod.py` di prima prendono la versione che porta la verifica
    ancora dalla punta del ramo, una volta sola. Da lì vale il tag.
- Il controllo usa il programma di Volta, non il primo `herdr-app` del PATH (#6233, 20/11/2026): prima
  `~/Applications/Volta.app` sui Mac e `%LOCALAPPDATA%\Programs\volta-celeste\herdr-app.exe` su Windows,
  poi il PATH, poi `~/.local/bin`. Dove c'è anche Herdr, il suo `herdr-app` boccia il mod di Volta e la
  versione restava rifiutata per 24 ore (sulla macchina Windows, Herdr 0.1.14). `volta_mod.py stato` dice quale programma
  ha scelto alla voce `herdr_app`. Lo stesso programma riceve `do app.update` del riavvio notturno.
- Le immagini dei progetti (12/11/2026): a ogni controllo `volta_mod.py` copia i WebP di
  `~/.claude/data/volta-immagini` (repo della config, `scripts/volta-immagini.py`) in
  `~/.config/herdr-app/immagini/<slug>.webp`, dove il mod li apre con `image("immagini/<slug>.webp")`.
  Solo i nuovi e i cambiati; si tolgono quelli spariti dalla fonte, e senza fonte non si tocca niente.
  L'esito sta in `~/.cache/volta/immagini-stato.json`; `volta_mod.py immagini` copia subito.
- Le tessere dei progetti (12/11/2026): ⌘T (Ctrl+T su Windows dal 22/11/2026, e resta Ctrl+Shift+T; `arturo.casa`) mostra la parte `casa`
  nello stack `lavoro` del layout, al posto del terminale; la prima tessera, Sessione vuota, apre una
  sessione vuota (`arturo.volta-nuova`). Elenco, filtro e tastiera stanno in `tessere.js`, il disegno in
  `casa.js`. Un layout senza lo stack `lavoro` col figlio `casa` non ha tessere: lì ⌘T apre subito la
  sessione vuota. Una nota (⌘⇧N) sulle tessere va alla parte "Tessere dei progetti", non al terminale.
- Il muto (21/11/2026): ⌘⇧M (Ctrl+Alt+M su Windows, `arturo.muto`) o la voce Muto di Impostazioni nel
  piede spengono e riaccendono i suoni di Herdr quando una sessione aspetta o finisce. Gli avvisi a schermo
  restano. Lo stato sta in `sounds.enabled` di `~/.config/herdr-app/settings.json` (`conMuto` di
  `sessioni.js`, `giraMuto` di `comuni.js`), quindi resta dopo un riavvio e lo vede anche Impostazioni
  dell'app. `herdr-app do arturo.muto-acceso` e `arturo.muto-spento` lo mettono senza tasti.
- I terminali partono leggibili (23/12/2026, #7503): interlinea 1,2 e contrasto minimo 4,5, scritti una volta sola in
  `settings.json` da `leggibilita()` di `volta_mod.py`, solo dove la persona non ha scelto. Non stanno nel layout, dove
  vincerebbero su Impostazioni. Banco VM102.
- La nota su Windows (#6423, 23/11/2026): oggi è Ctrl+Shift+M (`nota` in `comuni.js`, `keys-ctrl.json`), mentre sul Mac
  è ⌘⇧N, che su Windows è già il compito nuovo. Ctrl+Alt+N le darebbe la stessa lettera del Mac, ma su Windows
  Ctrl+Alt è AltGr (`defaults/AGENTS.md`): su certe tastiere AltGr+N scrive un carattere nel terminale e il tasto
  lo ruberebbe. Il tasto non si sposta finché una persona su una tastiera di Windows non prova che
  AltGr+N non scrive niente (Ctrl+Alt+M e Ctrl+Alt+Z ci sono già e non hanno dato problemi). Dopo la prova si
  cambiano insieme `keys-ctrl.json`, `TASTI_NUOVI` di `volta_mod.py`, `comuni.js` e questa riga.
- Per provare un mod non ancora pubblicato: `volta_mod.py installa --da <cartella arturo/>`. Resta sei ore,
  poi torna quello del repository.
- Pubblicare: salva in `arturo/`, lancia `python3 volta/pubblica-mod.py` (controlla che `arturo/` sia salvata,
  passa `herdr-app check` e lancia il banco di qui con python3.13; esce 0 solo col riassunto del banco tutto
  verde, #6041; dal 23/11/2026 non copia più niente in Arturo), poi push qui. Poi
  `python3 volta/dirama.py`, da un clone di Volta su una macchina con la chiave di firma: firma sulla punta di
  `origin/volta` il tag `volta-mod-<N>` (N uno più dell'ultimo del remoto), lo pubblica e porta il mod su
  tutte le macchine. **Pubblicare il mod vuol dire lanciare `dirama.py`: un push sul ramo da solo non arriva
  alle macchine.** Se l'ultimo tag è già sulla punta, non firma niente. Il tag vale per tutto il repository, non solo
  per `arturo/` (#7404, 16/12/2026): la build della notte e i tester partono da lì, quindi anche un cambio a `src/`
  o a `volta/` chiede `dirama.py`. Si ferma (exit 3) se i file del checkout non sono quelli della punta di
  `origin/volta` o se la chiave della macchina non è in elenco. Su una macchina senza chiave, o con `--senza-tag`, dirama l'ultimo tag senza firmare.
  Dal 24/11/2026 `dirama.py` pubblica anche per i tester: sulla prima macchina raggiunta con la build del
  canale (`~/volta-canale`, il Mac che pubblica) porta il clone `~/src/volta-celeste` all'ultima versione firmata
  (`volta/firmato.py`) e lancia `volta/pubblica-beta.py`; senza una versione firmata non lancia niente. Prima i tester aspettavano le 6:30 del giorno dopo. Il passo salta con `--solo`
  e con `--senza-tester`; se fallisce con le macchine a posto, lo script esce 4. Banco:
  `python3 volta/test-volta-dirama.py` (DR01-DR16). Gotcha: `hc exec --timeout` accetta al massimo 600 s:
  fetch, firma e `pubblica-beta.py` stanno tutti in 540 s, e uno scadere torna come errore "scaduto", non
  come macchina saltata. Il ripiego da `python3` a `python` scatta solo se `python3` manca, mai dopo un
  traceback (rev-5/12 n.32-33).
- Il controllo dei nomi privati (#6196, 21/11/2026) sta in `pubblica-beta.py`, sul commit che va ai tester: il
  repository dei tester è pubblico, e in `arturo/` non va nessun nome della config privata (macchine, vault,
  servizi). Prima passava da `tests/igiene.py` di Arturo sulla copia, che non c'è più.
- Banchi qui: `python3 volta/test_herdr.py` (HZ01-HZ197, il banco del mod; dal 14/11/2026 la fonte sta qui e, fino al
  22/11/2026, `pubblica-mod.py` la copiava in Arturo; ora gira solo qui. I casi che
  chiedono file di Arturo, o una macchina o un programma che qui non c'è, escono dal conto dei verdi, e il
  riassunto li nomina col motivo), `python3 volta/test-volta-beta.py` (VB, l'installazione dei tester), `python3 volta/test-volta-mod.py`, `python3 volta/test-volta-note.py` e `python3 volta/test-volta-davanti.py` (tutti
  anche con `--avvelena`), `python3 volta/test-volta-microfono.py` (i tempi della barra con un orologio finto, anche con `--avvelena`), `python3 volta/test-volta-registro.py` (RG, anche con `--avvelena`),
  `python3 volta/test-volta-pubblica.py` (PB, l'esito di pubblica-mod.py e pubblica-beta.py, anche con `--avvelena`),
  `python3 volta/test-volta-prova.py` (PV, gli script della prova dal vero senza aprire finestre, anche con
  `--avvelena`; solo macOS, vedi "Prova dal vero"), `bash volta/test-volta-sync.sh` (VS, solo macOS; con `--avvelena`
  VS01 gira senza `git rebase --abort` e gli altri casi sullo script sano: esce 0 solo se cade VS01 e basta,
  altrimenti "VELENO NON ATTACCA"), `python3 volta/test-volta-install.py`
  (VI), `python3 volta/test-volta-sonda.py` (VS), `python3 volta/test-volta-telemetria.py` (TL), `python3 volta/test-volta-igiene.py` (IG),
  `python3 volta/test-volta-dirama.py` (DR), `python3 volta/test-volta-notice.py` (NT, il NOTICE sul ramo vero)
  e `python3 volta/test-herdr-dev-guard.py` (HD, solo macOS). Prima
  del push lancia in locale solo i casi che hai toccato (`test_herdr.py --solo HZ322,HZ323`, anche con `--avvelena`)
  e il banco del file che hai cambiato: il giro intero lo fa la CI (16/12/2026; prima si facevano tutti e due, e
  ogni sessione aspettava due volte). La CI si aspetta in background, mentre si lavora al passo dopo. `test_herdr.py`
  prova più casi insieme, uno per processore fino a 8 (`--insieme 1` per la fila): 57 secondi al posto di 391 su un
  Mac a 8 processori. Un rosso si ripete da solo e, se passa, esce come INSTABILE. Gli altri banchi la CI li
  lancia insieme con `volta/insieme.py`, che legge un comando per riga. Senza node nel PATH `test_herdr.py` e `test-volta-mod.py` escono rossi prima dei casi
  (HZ253, VM90): i casi dei moduli JS uscirebbero verdi senza provare niente, e `pubblica-mod.py` salverebbe un mod
  non provato. La CI (`.github/workflows/volta.yml`) li lancia tutti, ma dal 16/11/2026 parte solo a
  mano e sulle pull request, sul runner macOS di GitHub (dall'11/12/2026, gratuito sul repository pubblico).
  Un banco nuovo in `volta/` entra in questo elenco e in `volta.yml` (PB22 lo controlla). Il banco del mod
  gira su Linux, dove non c'è coda; sul Mac girano gli altri e i casi del mod che chiedono un Mac. La prova dell'app Rust (`ci.yml`) parte solo se cambia un file che l'app legge: lo decide
  `volta/serve-rust.sh` (PB26). Il push su `volta` salva la copia compilata, e le PR ripartono da quella.
- **I banchi su Windows (25/12/2026, #7029, #6396, #5548).** Partono solo a mano, su sei computer di GitHub, e non fermano
  nessuna PR: `gh workflow run volta.yml -R stellakamikaze/volta --ref <ramo> -f sistema=windows`, una decina di minuti.
  Ogni caso gira in un processo suo, e un caso che si appende dà un rosso solo. Un caso che su Windows non ha cosa provare
  lo dice: `NON_SU_WINDOWS` in `test_herdr.py`, `niente_windows()` in `test-volta-mod.py`. Un programma finto con lo
  shebang diventa lanciabile con `eseguibile()`. Quel computer può creare link simbolici e non ha Volta aperta: ciò che
  dipende dal PC della persona resta da provare lì.
- Il ciclo di vita di una sessione chiusa (17/11/2026, #5875): ⌘W, la X o Chiudi fanno il congedo
  (`passoCongedo` di `congedo-logica.js`, applicato da `passiCongedo` di `congedo.js`): /fine una volta sola, poi
  `claude stop` e `claude rm`; la copia nata dalla ripresa riceve il congedo (`congedoSullaCopia`). L'originale
  non si congeda di nuovo, né qui (`giaCongedata`) né da un'altra finestra (`volta-congedi`, #7536). Due
  congedi nello stesso momento non fanno due /fine (#7417, HZ352): il primo lo prenota (`<id>.presa`, 55 secondi),
  l'altro riprova dopo un minuto. La ripresa che resta nella stessa trascrizione, o /fine scritto dal vivo, non
  lascia il segno in `volta-congedi`: `congedo_qui` di `volta_sonda.py` guarda l'ultimo messaggio della persona (#7492,
  HZ364). Se è il /fine di Volta e il turno è chiuso, non si rifà; se ci lavora ancora, si aspetta senza stop, al più
  per 20 minuti; se è tagliato o caduto su un errore API, riparte. La chiusura automatica lascia stare per 10 minuti una sessione con la scheda
  appena chiusa (`SCHEDA_CHIUSA_MS`), e un altro Mac protegge le sue schede finché non tace da 10 minuti
  (`dimenticata`). /fine nella sessione viva parte solo se nessun'altra scheda la aggancia. Una
  sessione riaperta durante il congedo resta aperta e torna nell'elenco: la sonda dà in `persona` l'ora
  dell'ultimo messaggio della persona che non è /fine, senza i messaggi di un'altra sessione, e un messaggio
  dopo il gesto di chiusura (oltre 30 secondi) toglie il congedo senza stop. A spostamento fatto
  `spegni_partenza` di `volta_sposta.py` guarda la copia di partenza e la ferma di nuovo se un aggancio aperto
  altrove l'ha riaccesa. La ripresa su A parte dalla cartella della trascrizione anche per una sessione che
  lavora in un worktree: `claude --bg` parte solo da una cartella fidata per nome. Un worktree lo è solo se il suo
  repository è fidato, perché Volta gli passa quella fiducia (`fida_worktree`, 7/12/2026). Il banco unico è HZ152: sette linee del tempo dai casi veri, più la
  sonda, gli orfani, le schede occupate e Sposta.
- Il nome della scheda dopo /inizio o una rotazione (20/11/2026, #5547): ogni minuto `allineaSpazi` di
  `volta.js` sposta la scheda nello spazio del progetto (`daAllineare`, HZ125) e le dà il titolo scritto
  della sessione (`daRinominare` di `aggancio.js`). Rinomina un segnaposto della nascita ("/inizio x",
  "Richiesta su …") o, dopo un /clear, un nome dato da Volta; un nome scelto dalla persona resta, e un
  titolo rifatto a metà lavoro non cambia la scheda. Banco HZ179.
  Dal 21/11/2026 (#6339) i nomi dati da Volta sopravvivono alla ricarica del mod: stanno in
  `~/.cache/volta/nomi-schede.json` (`leggiNomiSchede` e `salvaNomiSchede` di `dati.js`), e l'ultimo nome dato
  resta fuori dalla finestra degli otto titoli visti. Prima un aggiornamento del mod, o sette titoli rifatti
  dal modello, lasciava la scheda col nome di prima per sempre. Banco HZ197.
- Una chiusura chiesta dalla persona chiude sempre (29/12/2026). Dal 24 al 29/12 la finestra di un portatile ne aveva rifiutate
  18. Un comando in sottofondo tiene `claude agents` su "busy" a turno finito: `passoCongedo` aspettava 20 minuti, poi la
  cartella non fidata faceva rifiutare la chiusura, e la riga tornava. Ora i 20 minuti si contano dall'ultima parola di
  Claude (`inMoto`), /fine entra anche in una sessione occupata o ritirata (`congedoDalVivo` con `chiesta`), una bozza nella
  casella si cancella (`svuotaCasella`), e se /fine non entra la sessione si ferma con l'avviso "chiusa senza /fine". La
  chiusura automatica la lascia ancora aperta. Resta il rifiuto "è aperta in un'altra scheda", che ora dice su quale
  macchina. Banco HZ737.
- ⌘W da annullare (17/11/2026, #5883): la scheda si chiude subito, ma /fine, stop e rm aspettano 10 secondi
  (`ANNULLA_MS` di `congedo-logica.js`). La voce del congedo di un gesto della persona porta `annulla`, l'ora in cui
  il congedo parte, e `passoCongedo` aspetta fino ad allora; la chiusura automatica non ha l'attesa. Nei 10
  secondi la riga resta nell'elenco disegnato (`visLista` di `congedo.js`, con `senzaAnnullo` e `conAnnullo`)
  e dice "Si chiude fra N s · Annulla"; Sposta, il giro ⌘↓/⌘↑ e la ricerca usano `vis()` e non la vedono.
  Il clic sulla riga o ⌘Z (Ctrl+Alt+Z su Windows, comando `arturo.volta-annulla`) toglie il congedo e
  riapre la sessione con lo stesso gesto del clic. Niente conferma prima. Banco HZ159.
- La scheda in primo piano dopo un riavvio della sua sessione (18/12/2026, #7650): Arturo riavvia da sola una
  sessione in background dopo un aggiornamento, e `claude attach` esce. `riagganciaNude` pensa alle schede dietro,
  `riagganciaDavanti` di `volta.js` a quella che guardi: sullo schermo c'è l'uscita di quella sessione e dopo solo
  il prompt (`uscitaIntatta`), e una lettura dell'elenco partita dopo dice che la sessione è viva
  (`passoDavanti`). Una sessione chiusa apposta resta chiusa. L'uscita ha due forme: "has exited." e "has exited —
  run `claude attach`…". Banco HZ358.
- Il clic su una sessione che gira nel core senza un pannello (24/12/2026, #7042), come dopo `hc run --bg claude`:
  `daiScheda` di `volta.js` le dà una scheda con `terminal.keep`, nello spazio del progetto e sulla sua macchina;
  senza spazi là la mostra con `terminal.peek`. L'avviso "nel suo Terminale" resta per chi gira fuori dal core. Banco HZ374.
- La ripresa dopo lo stop non crea una copia (18/12/2026, #7651): dopo `claude stop` l'elenco toglie subito il pid,
  ma il processo vive ancora circa un secondo, e `claude --bg --resume` in quel momento dice "already running" e
  copia la conversazione. Lo stop che passa da `PRIMA` di `volta_sonda.py` torna a processo finito, al più dopo
  `USCITA_S` secondi. Congedo vero su sessioni di prova: prima 3 copie su 4, dopo 0 su 4. Banco HZ359.
- Le sessioni di prova avviate da un'altra sessione non stanno nella colonna (28/12/2026). I lanci di `claude -p` e
  dell'Agent SDK li toglie la sonda (`comandata`: `entrypoint` che comincia per `sdk-` in `sessions/<pid>.json`), quindi
  non contano neanche nella barra e nel Direttore. Le sessioni in background col nome dato `prova-…` le toglie
  `senzaProve` di `congedo-logica.js` finché qui non hanno una scheda; la chiusura automatica le elimina come prima.
  Non provato: le sessioni nate da `claude remote-control` in modo server. Banchi HZ718 e HZ719.
- La chiusura automatica e l'rm dei congedi rimasti a metà si fermano se l'ultima lettura buona dell'elenco ha più di
  `DATI_VECCHI_MS`, cinque minuti, sonno compreso (25/12/2026, #6906): una sessione ferma in un elenco vecchio può avere
  ripreso a lavorare. Una chiusura automatica che non riesce a scrivere il suo file lascia "automatico saltato" nel
  registro. Banco HZ424.
- Un worktree prende la fiducia dal suo repository, se la persona ha già fidato quello (`fida_worktree` di
  `volta_sonda.py`, 7/12/2026, #7320); un repository mai fidato resta com'è. Dal 25/12/2026 ogni cartella trovata non
  fidata lascia nel registro la riga "fiducia", anche dalla prova prima dello stop: cosa ha fatto `fida_worktree`, e cosa
  legge `fidata()` dopo. Banco HZ89 e HZ425.
- L'aggancio di servizio del congedo (22/12/2026): in una cartella non fidata `congedaDalVivo` scrive /fine da un aggancio
  senza scheda, etichettato `arturo.congedo=<id>`, e poi lo chiude. Se la finestra muore prima di chiuderlo (il suo
  computer si riavvia), l'aggancio resta sulla macchina della sessione e ogni chiusura veniva rifiutata con "è aperta in
  un'altra scheda". Ora il controllo fresco (`PRIMA` di `volta_sonda.py`, `chiudi_orfane`) chiude quelli più vecchi di
  `ORFANA_MS`, 2 minuti. Banco VS21.
- La ripresa da sola (17/11/2026, #5882): una sessione riparte da sola solo se il turno è finito con un
  errore. La sonda legge dalla trascrizione l'ultimo messaggio di errore di Claude Code (`errore_api`):
  `rate_limit` è il limite d'uso, con l'ora di sblocco (`resetsAt`), e `server_error` è la connessione persa,
  anche col Mac andato in stop. Il login scaduto e gli altri errori aspettano la persona. Un messaggio dopo
  l'errore lo toglie. `daRiprendere` di `sessioni.js` sceglie l'ora: lo sblocco più un minuto, oppure uno e
  poi cinque minuti dopo la connessione persa. Mai se la sessione aspetta la persona (dialogo, carta della
  Coda), lavora, è in congedo, è vecchia o è un'interattiva fuori da Herdr. Prima di riprendere,
  `volta_sonda.py ripresa` (lo script `RIPRESA`) gira sulla macchina della sessione e conta il tentativo in
  `cache/volta-ripresa/<sessionId>.json`. Rifiuta con la rete che non arriva ad Anthropic (si riprova dopo,
  senza contare), con un tentativo già fatto per quell'errore (due finestre vedono la stessa sessione) e
  oltre due tentativi per fermata. La fermata finisce con un turno riuscito dopo l'ultimo tentativo. Poi il
  testo arriva come la risposta della Coda: nella scheda di questa finestra, o con stop e ripresa in
  background. La riga dice "Limite d'uso: riparte da sola alle HH:MM", poi "ripresa da sola alle HH:MM" per
  un'ora, e dopo due tentativi a vuoto "riprendila tu". Un rifiuto certo (una bozza nella casella, un dialogo, la
  sessione che lavora) si segna `mancata`: non conta fra i due tentativi e si riprova dopo due minuti, al più tre
  volte per errore. Un esito incerto non si riprova, e dopo due minuti la riga dice "la ripresa non è arrivata,
  riprendila tu" (#7598, banco HZ355). Con la ripresa spenta la riga dice subito "riprendila tu". La chiusura automatica lascia stare le sessioni
  ferme per errore. `"ripresa": "spenta"` in `arturo.json` la toglie. Banco HZ163. Una sessione che tocca a te
  (login, riprese finite) entra nel giro ⌘↓/⌘↑ anche senza scheda (#5979, HZ86). Sposta porta il conto dei
  tentativi sull'altra macchina (HZ102), e l'handoff di una macchina giù dice l'errore (#5980, HZ128).
- Dove lavora una sessione (25/12/2026, #7115). `cartella` è quella di partenza, uguale per quasi tutte le sessioni.
  `lavoraIn` e `ramo` vengono dall'ultima riga della trascrizione (`passa()` della sonda, "HEAD" vuol dire senza ramo).
  Il menu della sessione li mostra sempre, sotto il titolo. La testata dice "ramo x" o "cartella y" solo se un'altra
  sessione viva dello stesso progetto lavora altrove (`luogoDiverso` di `luogo.js`). Banchi HZ601 e HZ602.
- Una sessione aperta in due schede di misura diversa (25/12/2026, #5626). Claude disegna per l'ultima misura che riceve da
  uno qualsiasi dei suoi client (provato con 2.1.358), e la scheda più stretta mostra le righe spezzate finché l'altra resta
  agganciata; staccata quella, Claude si rimette a posto da sé. Quando una scheda torna sotto gli occhi, da un'altra
  scheda o da un altro programma, `rimisura` di `volta.js` chiama `volta_sonda.py rimisura`, al più ogni 10 s: conta le
  schede dove gira la sessione e, se sono almeno due, toglie e ridà una riga al tty di quella davanti. Con una scheda sola
  non tocca niente, perché il ridisegno riscrive la conversazione. Windows non ce l'ha. Banchi HZ606 e HZ607, scenario S18.
- L'Orchestratore (20/11/2026, #6185): ⌘⇧J apre al posto della Coda tutte le sessioni per stato. In cima "Ti
  aspettano" (le carte, coi permessi lasciati a te in cima), poi "Lavorano", "Aspettano un comando" ed
  "Errori", poi bozze, tocca a te e decidi tu, in fondo "Approvati da Arturo (oggi)", chiuso di serie. Le
  chiuse e le addormentate restano fuori. I gruppi li fa `gruppiOrchestra` di `coda-logica.js` dalle carte
  (shared `arturo.coda`) e dalle righe di `righeOrchestra` (shared `arturo.orchestra`, scritto da
  `aggiornaCoda` di `codasposta.js`). La sonda legge per sessione i giudizi di oggi da
  `cache/giudizi/<sessionId>.jsonl` (hook `giudice-permessi.py` della config) e per macchina lo stato del
  giudice (`cache/giudice-spento`). G, o il clic sulla riga "Permessi", lo spegne o lo accende su tutte le
  macchine con `volta_sonda.py giudice <macchina> acceso|spento`. Banchi HZ173 e HZ174.
- L'Orchestratore dice il vero (22/11/2026, step 2 del piano, #6357). Le sessioni di una macchina che non
  risponde stanno in "Non rispondono", prima di "Errori", chiuso di serie e fuori dal conto. "Approvati da
  Arturo" e il conto dei sì partono da mezzanotte, senza le righe vecchie; la sonda porta fino a 20 sì per
  sessione (`GIUDIZI_SI`, come `APPROVATI_MAX`). Un turno finito col limite d'uso, la connessione persa o il
  login scaduto (tipo `login` da `authentication_failed`, che non riparte da solo) sta in "Errori". Se la riga
  sotto il cursore cambia senza un tasto, i tasti che agiscono (Invio, 1-6, T, F, X, N, C) aspettano che la
  persona si muova. Il giudice vuole Maiusc+G due volte entro 2 s; le macchine che non rispondono non contano
  nello stato, l'avviso le nomina e lo stato voluto (`volta-handoff/giudice.json`) si rimette quando tornano.
  Le carte vengono solo dalle sessioni visibili; prima della prima lettura `aggiornaCoda` non scrive niente e
  la vista dice "Leggo le sessioni…"; la sessione di una carta fusa con `fondiDoppie` resta fra chi ti aspetta.
  Banchi HZ203-HZ207.
- Il dialogo dei permessi di Claude Code, visto dal vivo il 22/11/2026 (Claude Code 2.1.330, #6357): in fondo allo
  schermo un riquadro col tipo ("Bash command", "Create file"), la descrizione, il comando o il percorso fra due
  righe tratteggiate, poi la domanda ("Do you want to proceed?", "Do you want to create <file>?") e le opzioni
  numerate col cursore `❯` sulla prima, chiuse da "Esc to cancel · Tab to amend". "1. Yes" è sempre la prima;
  "No" è l'ultima e il suo numero cambia (3 per un file, 4 per un Bash con "always allow" e "auto mode"). Il
  tasto del numero sceglie subito, senza Invio: `hc keys <t> 1` approva; il numero del No nega, e la sessione
  si ferma con "Interrupted · What should Claude do instead?" (aspetta un comando). Uguale su una sessione in
  background agganciata con `claude attach`: i tasti passano dall'aggancio. Il numero del No si legge dallo
  schermo, mai a memoria. Prima di un permesso, in una cartella nuova, Claude chiede la fiducia nella cartella
  ("Yes, I trust this folder", con le frecce e Invio). Un `hc send --force` con un dialogo aperto lo approva:
  l'Invio del testo sceglie l'opzione sotto il cursore. Dopo un No hc segna la scheda "blocked".
- Agire dall'Orchestratore (22/11/2026, step 4 del piano, #5501). La carta di un permesso lasciato a te ha
  Approva (1) e Nega (2), senza raccomandata: Invio da solo non fa niente, e il capo non ne aggiunge una.
  `canaleRisposta` dà il canale "permesso"; `rispondiPermesso` di `risposte.js` cerca la scheda della sessione
  (se manca, `volta.js` la apre col clic di sempre, anche su un'altra macchina), legge lo schermo fino a 15 s,
  legge il dialogo con `dialogoPermesso` di `coda-logica.js` e controlla con `permessoCombacia` che chieda la
  stessa cosa della carta: lo stesso comando Bash (senza spazi, o il suo inizio se la carta è accorciata con
  "…"; per Approva non basta, vedi sotto), lo stesso file col suo percorso (`stessoFile`, #7885: il dialogo lo scrive dalla cartella della sessione e può
  tagliarne l'inizio; il solo nome non basta). La carta davanti alla persona viaggia nel comando con la sua
  impronta (`improntaCarta`): se la sessione intanto chiede un'altra cosa, la risposta non parte. Poi preme il numero di Yes o di No letto dallo schermo e rilegge: il dialogo deve
  essere sparito. Ogni dubbio non preme niente: la sessione si apre e la carta torna. Una nota su un permesso
  apre la sessione. Approva chiede di più (#8042, `permessoUguale`): la carta deve aver mostrato tutta la richiesta. Una
  carta accorciata, un comando su più righe o con spazi diversi, uno strumento MCP si approvano nella loro scheda, che si
  apre. Subito prima del tasto la richiesta della sessione dev'essere ancora quella della carta. Sulla riga di una sessione "Scrivi · N" manda un testo alla sessione (stessi canali della
  Coda; `scriviA` rifiuta una sessione che lavora in background senza scheda qui, perché `rispondi` la
  fermerebbe, e una macchina che non risponde) e "Menu · M" apre il menu del tasto destro. In testa lo stato
  delle macchine (`statoMacchine`, in shared `arturo.orchestra.macchine`): questa prima, chi non risponde e da
  quando, chi decide i permessi. Banchi HZ209-HZ211; HZ209 legge due catture vere del dialogo. Provato dal
  vivo il 22/11 su una sessione di prova: Approva ha premuto 1 e il comando è partito, Nega ha premuto 4 e la
  sessione si è fermata, una carta con un altro comando non ha premuto niente.
- Il Direttore (22/11/2026, step 5 del piano, #6357): l'Orchestratore cambia nome (scelta di chi mantiene Volta) e si
  capisce senza istruzioni. Sul Mac si apre con ⌘J (`cmd-j`, in fondo a `keys.json`); su Windows resta
  Ctrl+Shift+J, perché Ctrl+J va a capo nei terminali. Chi ha già Volta riceve ⌘J da `tasti()` di
  `volta_mod.py` (`arturo.coda` sta in `TASTI_NUOVI`, il tasto è libero): ⌘⇧J resta nel suo `keys.json` e apre
  ancora il Direttore. Il tasto nuovo entra al secondo giro di `dirama.py` (errore comune
  `volta-tasto-preso-a-herdr-non-arriva`). Niente più riga dei tasti in testa: la riga scelta ha un solo
  pulsante forte, col tasto dentro (`azioniCarta` di `coda-logica.js`): Approva (1) su un permesso, "Rispondi:
  <raccomandata>" (Invio) su una carta con la raccomandata, altrimenti Apri (Invio sulle sessioni, T sui task
  UF; Invio senza raccomandata ora apre la sessione, mai su un permesso). Poi i pulsanti secondari (le altre
  opzioni coi numeri, Nega, Apri, Scrivi, Menu) e in fondo, quieti, Nota, Già fatto e Scarta, che su un permesso
  non ci sono. Le righe non scelte non hanno pulsanti. La carta di un permesso mostra il comando intero in
  carattere fisso (`comandoPermesso`) e "Arturo non lo approva da solo: <motivo>" senza le sigle dei freni
  (`motivoPermesso`); la riga non scelta mostra il comando su una riga. Un permesso che non è passato dal giudice
  (modalità auto, giudice spento, macchina senza hook) ha la carta minima "Aspetta un tuo permesso"
  (`chiedePermesso`) e si apre: Approva e Nega restano sulle carte del giudice, che portano il comando da
  confrontare. Ogni gruppo dice in quattro parole cosa c'è dentro (`DENTRO_GRUPPO`). In testa: il nome,
  il conto per gruppo, le macchine e a destra l'interruttore dei permessi, che dice chi decide adesso e quanti
  Arturo ne ha approvati oggi (#6973, 25/12/2026; Maiusc+G due volte da tastiera). Mentre il Direttore è aperto il
  pannello Da fare elenca i todo di tutti i progetti, ogni riga col suo (`TUTTI` di `dati.js`, 20/12/2026, #7699), e
  torna com'era all'uscita; con la schermata Progetti davanti si nasconde, e all'uscita torna (`pannelloDavanti` di `tessere.js`,
  chiamato dalla testata a ogni cambio del layout, 2/1/2027, #8103). Davanti a un
  progetto mostra solo i suoi, sotto tutti i nomi che ha nella fonte (`nomi`, `todoDi`). Un'eccezione (23/12/2026, #7778):
  se la sessione davanti ha una lista (`ripartenza`, da /inizio o dal report di /monitor) con voci che il progetto non
  mostra, stanno in testa in un gruppo che si piega (`lista.js`, `listaui.js`). Manda porta alla sessione i
  numeri scelti e le note, come la checklist; Fatto, Scarta e Altro vanno sul todo vero. Dal 31/12/2026 (#8062) un clic apre la
  riga col perché, la nota e Fai ora, e le righe non si muovono: una voce chiusa altrove o già mandata resta al suo posto e lo
  dice (`viste` di `listaFuori`), e la lista non si piega da sola dopo Manda. Un esito che si legge sulla riga non ha un avviso, che per sei secondi copriva
  Manda (`esitoMuto` di `faiora.js`, `mostra` di `listaui.js`). Se però quando il messaggio arriva la lista non è in vista
  (piegata, pannello nascosto, un'altra sessione davanti), l'avviso esce: lo decide `listaInVista` all'arrivo, non al clic
  (#8067). La sola nota generale la conferma il piede, "Mandata alle". Un messaggio alla volta per sessione: mentre uno
  viaggia, lista e checklist lo dicono e non mandano (`bozzaInViaggio` di `faiora.js`). Se chi scrive comincia una frase nell'istante
  in cui `liberaInvio` di `risposte.js` svuota la casella, Ctrl+Y gliela rimette e il messaggio non parte.
  Banco HZ361, HZ738, HZ739, HZ740 e HZ741, scenario S26.
  Intanto la testata dice "Direttore" e niente della scheda nascosta, la barra in basso dice "Direttore ·
  N". La barra dice "Nessuna scheda aperta" al posto di "Nessuna sessione aperta". Banco HZ212. La sonda finta
  della prova dal vero accetta in `nascite.jsonl` un campo `sessione` che cambia i campi della sessione finta
  (stato, carta): così il Direttore si prova con un permesso che aspetta.
- Il Direttore compatto (22/11/2026): due liste, Sessioni (gruppi aspettano, lavorano,
  comando, errori, non rispondono, approvati) e Compiti (bozze, Tocca a te, Decidi tu), da `sezioniDirettore` di
  `coda-logica.js`. In testa, su una riga, l'interruttore "Per stato | Per progetto" (anche P da tastiera): per
  progetto i gruppi sono i progetti, prima quelli con qualcosa che ti aspetta, poi per nome, "Senza progetto" in
  fondo; ogni riga dice allora il suo stato, e il dove non ripete il progetto. La scelta resta in
  `direttore.json` nella cartella dell'app. Ogni riga sta su una linea; sotto il puntatore, al posto dello
  stato, ci sono i comandi rapidi (`rapidiRiga`): su una sessione Apri, Scrivi, Ferma (se lavora), Chiudi con
  /fine e Menu; su un task UF Apri, Nota, Già fatto, Scarta; su un permesso Approva, Nega, Apri. Chiudi con
  /fine parte al primo clic e si annulla per dieci secondi, come dalla X, dal menu e con ⌘W; Elimina vuole ovunque il
  secondo clic su "Sì, elimina" (#7141, 25/12/2026). La riga di sessione
  scelta ha gli stessi comandi come pulsanti (`PULSANTI_SESSIONE` di `coda.js`). `righeOrchestra` porta i
  `verbi` della sessione (menu e Ferma). Banco HZ216.
- Lo strumento note su ogni schermata (22/11/2026): il velo (⌘⇧N) riconosce il Direttore e ogni dialogo o menu
  dalla radice della sua vista (`SCHERMATE` di `nota.js`) e scrive "Elemento · Schermata"; blocco
  `direttore` o `dialogo`, e la nota non legge il terminale. Prima sceglie la vista disegnata in cima al punto,
  poi l'elemento più piccolo lì dentro: sopra un dialogo vinceva la riga del Direttore sotto, più piccola.
  L'`order` di `window.elements()` resta giusto anche se il Direttore si ridisegna sotto un dialogo fermo (6/12/2026):
  ogni `ShellRoot` timbra il suo strato a ogni frame (`element_registry::layer`), e una vista chiusa esce dal
  registro. Un elemento `deferred` (dialogo, sheet, popup, tooltip) sta sopra tutto l'albero, anche sopra
  le radici più in alto della sua. Banco `elements_rank_roots_by_what_is_drawn_on_top`. Fra
  i prefissi di `PREFISSI` vince il più lungo. Senza `window.elements()` lo stack `lavoro` su `coda` dà il
  blocco `direttore`. HZ217 legge ogni id del mod (`.id(...)` e il primo argomento dei pulsanti) e boccia un
  id senza nome: una schermata nuova deve dare un nome ai suoi id. Provato dal vero: ⌘⇧N si apre anche sopra
  Nuova richiesta.
- Il compito nuovo (20/11/2026, #6186): ⌘N (Ctrl+Shift+N su Windows, comando `arturo.compito`) apre il dialogo
  di `compito.js`; lo apre anche "+ Compito" nella testata dell'Orchestratore. Scrivi il compito e Volta propone
  il progetto mentre scrivi (`scelteCompito` di `compito-logica.js`): prima i progetti che il testo nomina (slug,
  titolo, nomi alternativi, riga di stato), poi il progetto aperto, "Progetto nuovo" e "Senza progetto".
  "nome: compito" dice il progetto a mano. Se il testo non nomina un progetto, dopo un secondo di pausa
  `volta_compito.py` chiede a Haiku (senza strumenti, hook e MCP) e la sua risposta va in cima, solo se è un
  progetto dell'elenco e finché la persona non ha usato le frecce; `"compito_modello": "spento"` in
  `arturo.json` lo toglie. Invio fa nascere la sessione in background, senza scheda, e la finestra resta dov'è;
  ⌘Invio la fa nascere e la apre. Il dialogo manda `arturo.compito-<slug|nuovo-slug|senza-progetto>-<testo
  esadecimale>` (`compitoapri-` con ⌘Invio, al più 1.000 caratteri) e la barra fa nascere la sessione
  (`compito` di `aperture.js`): un progetto noto parte da `/inizio <slug> -- <compito>` sulla macchina del
  progetto, gli altri sulla macchina di "Nasce su". Il tasto prende lo spazio nuovo di Herdr (`space.new`,
  `PRENDE` di `volta_mod.py` e di `installa-herdr.sh`), che resta nel menu File. Per le prove senza tastiera:
  `herdr-app do arturo.compitoscritto-<testo esadecimale>` apre il dialogo col testo già scritto. Banchi HZ175
  e HZ176.
  Più compiti di fila (21/11/2026, #6198): le sessioni nascono una alla volta, e un compito mandato durante una
  nascita aspetta il suo turno (`compitiInFila` di `aperture.js`, al più 8). Chi aspetta riceve l'avviso "Compito
  in attesa", e quando nasce "Compito partito", che resta 10 secondi e col clic apre la sessione (`apriNata`,
  #7301). La fila sta nella memoria della barra: se Volta si chiude, i
  compiti non ancora nati si perdono. Il clic su una scheda nuova durante una nascita riceve ancora "Sta già
  nascendo un'altra sessione". Se chi svuota la fila si interrompe, `riparteFila` la fa ripartire: `volta.js` la
  chiama ogni minuto (#7309). Banchi HZ193, HZ249 e HZ564.
  Il campo è su più righe (`Textarea` di `gpui-base`) e cresce da una a sei. Da solo quel campo va a capo con
  Invio e tiene per sé ↑, ↓ e Tab: `TASTI` di `compito.js` li dà al dialogo con `cx.bind_keys` nel contesto
  `CompitoNuovo > Input`, che a parità di profondità vince sulle regole del kit, scritte prima. Invio manda,
  Shift+Invio va a capo, Tab non fa niente. ↑ e ↓ si muovono fra gli a capo del testo e, dalla prima e
  dall'ultima riga, scelgono il progetto (`passoFreccia`). Il compito parte su una riga sola (`testoCompito`):
  gli a capo diventano spazi. Le regole si riscrivono a ogni apertura, perché rileggere `keys.json` le toglie.
  Una regola di `keys.json` non basta: le sue sezioni non arrivano dentro un campo. Banco HZ370.
- Unisci a… (20/11/2026, #6187): il tasto destro su una tessera di ⌘T e sull'intestazione di un progetto nella
  colonna ha la voce "Unisci a…" (`menusessione.js`), che apre il dialogo di `unisci.js`: scegli il progetto che
  resta, poi l'anteprima di `arturo progetti unisci PERDENTE VINCITORE --prova --json` (`unione` di `operazioni.js`,
  letta da `vistaUnione` di `progetti-logica.js`), che non scrive niente. L'unione vera parte solo dal
  pulsante Unisci, che è il sì della persona, col clic o dalla tastiera (26/12/2026, #7889): Tab e Maiusc+Tab girano fra
  i pulsanti, Invio preme quello col contorno, e l'anteprima parte da Annulla. Un Invio entro 300 ms dal passo nuovo, o
  tenuto giù, non preme niente (`premiAcceso` di `comuni.js`). Banco HZ697. Al sì il dialogo manda `arturo.uniscivai-<perdente esadecimale>-<vincitore
  esadecimale>` e la barra la esegue (`unisci` di `operazioni.js`), una alla volta; lo stato sta in shared
  `arturo.unione` e a fine lavoro la barra rilegge i progetti. Serve un Arturo che conosce `progetti unisci`
  (dev dal 20/11/2026): con uno più vecchio il dialogo dice che va aggiornato. Per le prove senza tastiera:
  `herdr-app do arturo.unisci-<slug>` apre il dialogo, `arturo.unisciprova-<esadecimale>-<esadecimale>` lo apre
  già sull'anteprima, `arturo.menuprogetto-<slug>` apre il menu del tasto destro di un progetto della colonna
  e `arturo.menutessera-<slug>` quello di una tessera di ⌘T. Mai `uniscivai` in una prova sui dati veri. Il
  comando `arturo.unisci-<slug>` lo scrive solo `comandoUnisci` di `progetti-logica.js`. Banchi HZ177, HZ178 e HZ192.
- La mappa Nodi (2/1/2027, #8097, in colonne dal #8103, da rivedere il 1/2/2027): nell'interruttore Tessere | Nodi | Linee è la prima vista del
  centro, e chi aveva lasciato le Linee trova lei finché non sceglie (`arturo.casa.nodi`). Da fuori `herdr-app do arturo.casa-nodi`. I gruppi
  stanno in colonne, al più quattro, e in ognuno i progetti vanno dall'alto in basso lungo un tronco, coi sottoprogetti rientrati sotto il loro.
  "Dall'alto" dice la sequenza: il più recente (partenza) o la tappa, coi lavori sempre aperti in fondo; a destra del nome ci sono i giorni o la
  tappa. Il colore del cerchio è da quanti giorni non c'è un passo, la grandezza il lavoro, il bordo arancio dice che tocca alla persona. Il primo
  clic o Invio apre il dettaglio sotto la mappa, che resta com'è e scorre: lì si conferma o si corregge la tappa (`dati.py --tappa`); il secondo
  apre i Rami; Esc torna indietro di un passo. I calcoli stanno in `nodi-logica.js`, il disegno in `nodi.js`. La posa si fa dentro il disegno, che
  Volta ferma oltre 50 ms: un gruppo resta nell'ordine finché la mappa non si allunga, e `PASSI_MAX` mette un tetto ai tentativi. Le larghezze dei
  nomi vengono da una tabella, il kit non misura un testo: un carattere nuovo dell'interfaccia la vuole rifatta. Sopra la mappa stanno i filtri
  (#8102): "Dividi per" tema, tipo, tappa o ultimo passo, "Mostra" e uno o più temi; si combinano, restano alla riapertura (`arturo.nodi.filtri`)
  e sotto i 1.400 punti stanno dietro un pulsante, tranne l'ordine (`nodifiltri.js`). I temi e chi sta dove vengono da `dati.py`, mai dal
  repository; nel dettaglio il tema si corregge (`dati.py --tema`). Un sottoprogetto in un altro gruppo sta lì come un progetto: `vista` lavora su
  copie, il dettaglio sul nodo di partenza. Il MacBook ha circa 1.013 punti per la mappa: una modifica alla posa si guarda anche a quella misura.
  Banchi HZ747 e HZ748, scenario S28.
- La vista Linee (1/1/2027, #8087, da rivedere il 1/2/2027): terza voce dell'interruttore accanto al titolo Progetti; da fuori
  `herdr-app do arturo.casa-linee` e `arturo.casa-tessere` aprono la schermata già su quella vista. Una riga per
  progetto: il lavoro delle ultime 14 settimane è una linea più o meno spessa, a destra di oggi ci sono tappe o scadenze, e le righe sono
  divise per ritmo. I dati li scrive `pm/progetti/centro/dati.py` nella cartella di Claude (`cache/centro-dati.json`, al più 1 MiB, il tetto
  di `readTextFile`): dove lo script non c'è, l'interruttore non si mostra. All'apertura i dati più vecchi di dieci minuti si rifanno. I calcoli
  stanno in `linee-logica.js`, il disegno in `linee.js`, con tracciati nativi (`window.paint_path`): 51 righe in una dozzina di ms. Evento
  d'uso `linee`. Un clic o Invio su una riga apre i Rami di quel progetto al posto dell'elenco (`rami-logica.js` e `rami.js`): un ramo per
  filone o sottoprogetto, un punto per sessione, a destra tappe e todo; su e giù cambiano progetto, destra e sinistra la sessione, Esc torna
  alle Linee. Destra e sinistra nelle Linee, o la freccia della riga, aprono i sottoprogetti. Su un todo dei Rami il puntatore mostra Fatto, Lavoraci e
  Altro; un clic o il tasto destro apre il menu, che qui ha anche Rinomina, Scadenza, Priorità e Sposta in un altro progetto
  (`spostatodo.js`): voci di `azioni.js` solo per i todo con `centro`, perché le altre fonti possono non conoscere quegli argomenti di
  `arturo todo modifica`. In fondo "Chiusi da poco" con Riapri. Il tasto destro su una riga, o Altro nei Rami, apre il menu del progetto, col
  reparto (`arturo.reparto-sposta-…`); una voce senza scheda si rinomina e basta (`dati.py --nome`). Dopo ogni comando i dati si rifanno
  con `--adesso` (tre secondi) e la riga toccata resta spenta. Banchi HZ744, HZ745 e HZ746, scenario S27. Per la finestra di prova: i due file nella casa finta, con progetti inventati.
- Più progetti insieme (26/11/2026, #6681): nella schermata Progetti (⌘T) ⌘-clic (Ctrl-clic su Windows) sceglie
  o toglie una tessera, Maiusc-clic sceglie l'intervallo dall'ultima scelta, Maiusc+Spazio la tessera sotto il
  cursore, Esc svuota la scelta. Con una scelta il clic semplice sceglie invece di aprire, e la barra della
  selezione prende il posto della riga d'aiuto: "N progetti scelti", Unisci…, Rinomina…, Elimina… e Annulla
  (`azioniScelta` di `tessere.js`). Le azioni spente restano grigie col motivo al passaggio del mouse:
  Miscellanea fra gli scelti, una capacità che l'Arturo installato non ha, Rinomina con più di un progetto,
  Unisci ed Elimina oltre i 30 progetti (`SCELTA_MAX`, uguale a `LOTTO_MAX` di `progetti-logica.js`). Con un solo
  progetto Unisci ed Elimina aprono i dialoghi del menu della tessera. Con una scelta Tab gira fra i pulsanti accesi
  della barra e Invio preme quello col contorno (#7889); frecce, testo e scelte nuove lo spengono. Con più progetti si apre il dialogo del lotto
  (`lotto.js`): Unisci parte dalla scelta del progetto che resta, Elimina dall'anteprima verso Miscellanea. Il
  dialogo chiede l'anteprima (`--prova`) per ogni progetto; il pulsante si accende solo con tutte le anteprime
  pronte, e un rifiuto di Arturo si toglie dal lotto. Il pulsante manda `arturo.lottovai-<vincitore>-<p1>-<p2>…`
  (ogni slug in esadecimale, `comandoLottoVai`), e la barra unisce uno alla volta (`unisciLotto` di `operazioni.js`):
  al primo errore si ferma, e i progetti dopo restano com'erano. Lo stato sta in shared `arturo.lotto`, un lotto
  rifiutato perché un altro gira in `arturo.lotto.rifiuto`; a lotto finito un solo avviso e la rilettura dei
  progetti. Per le prove senza mouse: `herdr-app do arturo.lottoprova-<vincitore>-<p1>-…` apre il dialogo
  sull'anteprima. Mai `lottovai` in una prova sui dati veri.
  Il solo nome che si vede (#6967, 25/12/2026): tasto destro sul titolo in alto, Rinomina. Il dialogo è lo stesso, senza
  anteprima: Invio manda `arturo progetti titolo <slug> "<Titolo>"`, e slug, todo, cartella e la fonte dei task restano.
  Rinomina progetto (#6681): dalla barra con un progetto scelto e dal menu del tasto destro della tessera e
  dell'intestazione del progetto (`arturo.rinomina-<slug>`, `rinominaui.js`). Il campo è controllato da
  `rinominaDa` di `progetti-logica.js`; il pulsante prima dice "Controlla" (`arturo progetti rinomina VECCHIO NUOVO
  --prova`) e mostra cosa sposta Arturo, poi "Rinomina". Un nome cambiato spegne l'anteprima. Rinomina scrive
  anche il titolo nella scheda (`arturo progetti titolo`). Il nome vecchio resta valido in /inizio. Un progetto
  con la sua cartella nella base Arturo lo rifiuta, e il dialogo mostra le sue parole. Miscellanea non si
  rinomina. Banchi HZ221, HZ222, HZ223 e HZ224.
- Skill (18/12/2026): l'icona nel piede, o `arturo.skill`, apre il pannello di `skillui.js` con tutte le skill che si
  possono attivare su questa macchina, divise in sette categorie, con ricerca, descrizione, chi le fa partire e da dove
  vengono. Invio o "Copia /nome" mette il comando negli appunti: il pannello non lancia e non spegne niente. L'elenco
  lo legge `volta_skill.py` dai file di Claude Code a ogni apertura, e rispetta `enabledPlugins`, `skillOverrides` e
  i `deny` di `settings.json`. Le skill di serie non hanno un file: stanno nella tabella `SERIE` dello script, da
  rivedere quando Claude Code ne aggiunge (elenco vero: il messaggio `init` di `claude -p "/context" --output-format
  stream-json --verbose`). Una skill nuova prende la categoria dalle parole di nome e descrizione (`PAROLE`). Quelle
  di un solo progetto non ci sono. Le funzioni pure stanno in `skill.js`. Banco HZ357.
- Schede (21/12/2026, da rivedere il 21/1/2027): un elenco che Claude prepara e la persona usa nel pannello laterale,
  al posto di Da fare, solo con quella sessione davanti. Si cerca, si filtra, si ordina; le righe si scelgono con clic,
  Shift (intervallo), Cmd o Ctrl (aggiunge) e con la casella; ogni riga riceve un'azione, e "Manda ad Arturo" porta le
  scelte nella sessione come messaggio. Il pannello non esegue niente. Da una sessione: `python3 volta_scheda.py apri
  FILE.json` (il formato sta in testa allo script) la scrive in `~/.cache/volta-schede/<sessione>.json` qui e sulle
  macchine collegate; `nomi ID@VERSIONE azione=1-3,7` rilegge i nomi dalla copia di quella versione; `chiudi` la toglie.
  "Tutto schermo" (24/12/2026, #7805) apre la stessa scheda in un dialogo grande quanto la finestra; "Riporta di lato" o
  Esc la chiudono, e il pannello riprende filtri, ordine e selezione. Il layout non si tocca: con `layout.hide` sul
  terminale un'uscita a metà lo lascerebbe nascosto. Con una sola riga scelta compare il campo della sua nota; la nota
  generale sta sopra il pulsante. Le note arrivano per intero nel messaggio, al più `TESTO_SCHEDA_MAX` caratteri: oltre,
  il pulsante si spegne e dice di accorciarle. `TESTO_RISPOSTA_MAX` di `volta_sonda.py` ripete quel tetto per una
  sessione in background; con 400, com'era, si perdevano anche le note della checklist.
  Il perché di ogni riga (29/12/2026, #7987): `perche` (al più 300 caratteri) e `link` (solo https, perché va a `open`)
  stanno nella riga e non in una colonna, che nel pannello stretto schiaccerebbe i nomi. Un clic sulla riga li mostra
  sotto l'elenco, di lato e a tutto schermo. Una scheda col perché tiene da subito quel posto: `uniform_list` non si fa
  scorrere da codice, e un elenco che si accorcia al clic nasconde la riga appena cliccata. Fino a 12 righe la casella
  Cerca non c'è.
  Una scheda riscritta con lo stesso `id` (29/12/2026, #7987) tiene le scelte e le note delle righe che hanno ancora lo
  stesso nome, anche se cambiano posto (`lascito` ed `eredita` di `scheda.js`). Una nota già arrivata alla sessione non torna, e un nome doppio non si porta.
  Una proposta non è una scelta (29/12/2026): la `scelta` scritta nel file si vede in grigio col punto di domanda
  ("Sì?"), la scheda si apre senza scelte e il messaggio conta solo le righe segnate dalla persona, col numero delle
  proposte non confermate. "Accetta le N proposte" le prende per le righe a schermo ancora senza scelta. Prima
  entravano da sole: sette Sì proposti sono arrivati come sette Sì di una persona, e una pagina è uscita per quello.
  Le scelte stanno in shared `arturo.scheda.segnate`: `arturo.scheda.scelte`, di prima, può contenere proposte e non si legge.
  Le linguette (29/12/2026, #7990, da rivedere il 29/1/2027): con almeno una lista il pannello mostra in testa Da fare e una
  linguetta per lista, fino a cinque per sessione. Nel file della sessione l'ultima lista sta in cima e le altre in `altre`,
  così un mod di prima ne legge ancora una; `quando` dice l'arrivo e sta fuori dalla versione. Una lista mai vista viene
  davanti da sola, e ognuna tiene riga aperta, filtri, scelte e commenti mentre se ne guarda un'altra. La × di una lista con
  qualcosa di non mandato chiede un secondo clic; chiusa, torna solo se Arturo la riapre. `chiudi ID` ne toglie una da
  riga di comando. Il pannello resta largo finché c'è una lista, poi torna com'era.
  Fino a 40 righe (`POSTO_MAX`) un clic apre la riga sul posto, col perché, il commento e le azioni; un secondo clic, o Invio nel
  commento, la richiude. Oltre l'elenco è virtuale, vuole righe alte uguali e resta come sopra, anche a tutto schermo. Con al
  più 12 righe e 2 colonne spariscono caselle, intestazioni e conti. `azioni` può mancare: è una lista di soli commenti.
  "Aggiungi una riga" tiene le righe della persona in shared `arturo.scheda.mie`: arrivano nel messaggio come "Righe che
  aggiungo io", non contano come scelte e non hanno le azioni delle altre righe.
  Il disegno sta in `schedaui.js`, i calcoli in `scheda.js`. Evento d'uso `scheda` (aperta, mandata). Banco HZ360, HZ726, HZ727 e
  da HZ731 a HZ734, scenari S13 e S25. Volta non ha un componente web: una pagina HTML nel pannello chiederebbe una patch al core.
- Aggiungi un todo quasi uguale a uno aperto (29/12/2026, #7990): Arturo lo rifiuta con il codice 4. La finestrella resta
  aperta e nomina il todo che c'è già (`fraseGemello` di `azioni.js`): prima diceva "riprova fra poco", e riprovare non
  serviva mai. Banco HZ728, scenario S23, che prova anche il passaggio fra i todo e una scheda senza perdere niente.
  Un todo scritto si legge in alto nel pannello per sei secondi (shared `arturo.todo.nuovo`): l'avviso copriva "Manda ad Arturo". Banco HZ735.
- Fai ora (29/12/2026, #7992, da rivedere il 29/1/2027): su ogni riga della checklist (⌘⇧S) un pulsante manda subito alla
  sessione quella voce sola, da affidare a un subagente in background, e la lista resta aperta. Il messaggio
  (`testoFaiOra` di `faiora.js`) porta numero, testo, codice e nota, e ripete i freni: invii, pagamenti, cancellazioni e
  pubblicazioni aspettano un sì, password e codici li mette la persona. Passa da `comandoRiga` come Manda, ma senza
  bozza: `dopoRisposta` non segna la lista come mandata e le altre scelte restano. L'esito lo scrive la barra
  (`esitoFaiOra` in `rispondiCoda` di `giudice.js`) in shared `arturo.checklist.partite`, perché il dialogo può chiudersi
  prima. Partita, la riga mostra l'ora per 12 ore, o fino al prossimo /inizio; non arrivata, dice perché e il pulsante
  resta. Una voce per volta: due messaggi insieme finirebbero nella stessa casella. Se la sessione gira senza una scheda
  qui e sta lavorando, il messaggio non parte e la riga lo dice. La lista in testa a Da fare (`listaui.js`) ha lo stesso pulsante e lo stesso stato (#8062). Evento
  d'uso `fai-ora` (ok, errore). Banco HZ729 e HZ730, scenario S24.
- Più todo scelti in Da fare (24/12/2026, da rivedere il 24/1/2027): un clic sulla riga o sulla casella sceglie il todo, e con
  una scelta compaiono in fondo Lavoraci e "Segna come fatti". La casella non segna più fatto (Federico, 29/12/2026: "voglio
  solo selezionare"). "Segna come fatti" scrive i todo uno alla volta e dice in alto quanti ne ha chiusi, perché un avviso copriva
  i pulsanti in basso; chi non si segna resta scelto, con un avviso (HZ736). Con Lavoraci i todo scelti passano in corso e nasce una sessione nuova, una per
  progetto, il cui primo messaggio è `/goal` (`testoObiettivo` di `coda-logica.js`): scrive il piano in chat, lo esegue e si
  ferma quando ogni todo è fatto con la sua prova o aspetta la persona. A contesto pieno ruota come le altre: il `/clear`
  toglie l'obiettivo, quindi la rotazione armata vale come obiettivo raggiunto e i todo rimasti passano nel compito (2/1/2027:
  prima il testo vietava di ruotare, e due sessioni sono arrivate oltre il 100%). Riceve solo i numeri dei todo, mai i titoli
  (#6898). Una sessione già aperta non si usa: `/goal` ne occupa una intera e toglie l'obiettivo che avesse già. Se la
  sessione non nasce i todo tornano da fare e restano scelti. `/goal` vuole una cartella fidata, come `claude --bg`.
  Evento d'uso `piano` (partito, fallito). Quando la sessione è nata un avviso dice progetto, macchina e scheda, e il
  clic la porta davanti: la scheda nasce dietro se intanto guardi altro, e resta coperta dal Direttore (#7825). La
  sessione di ogni todo del piano sta in shared `arturo.volta.piani`: "Vai" porta alla sua scheda, e allo
  spazio del progetto quando quella sessione è finita (`pianoDel` di `aperture.js`, #7829). Banco HZ363, HZ380 e HZ422,
  scenario S14.
- Nuovo progetto chiede dove tenere le cose da fare (26/12/2026, #6982, da rivedere il 26 gennaio 2027): una scelta sola per
  persona, "Su questo computer" o "In un database che uso già". La domanda (`dovetaskui.js`, conti in `dovetask-logica.js`)
  torna finché non si crea un progetto; poi resta la riga "I todo vanno in", con Cambia. Il database si descrive a parole:
  `volta_esempio.py` chiede a Sonnet tre todo inventati, ognuno col campo da cui verrebbe, e la persona dice "Sì, è così" o
  corregge la descrizione. Nessuno legge il database: i todo restano su questo computer finché non è collegato, e il
  dialogo lo dice. Con una fonte già collegata (`fonte-task.local` di Arturo, riga `nome = …`) c'è solo la riga, senza Cambia.
  La scelta la salva Arturo (`arturo progetti dove`), prima di creare il progetto; una descrizione con una password è
  rifiutata, e un secondo Crea va avanti senza salvarla. Con un Arturo senza `bin/dove_task.py` il dialogo resta quello di
  prima. In una finestra bassa scorre il mezzo del dialogo (`min_h(0)` sulla radice), e Crea resta a schermo: Herdr taglia un
  dialogo oltre l'85% della finestra. Evento d'uso `nuovo progetto`: azione (domanda, riga, fonte, senza, non salvata), tipo
  (computer, database, descritto), righe (esempi chiesti). Banchi HZ710 e HZ711, scenario S21.
- Dopo Crea con un database approvato si apre da sola la sessione "Collega il database" (26/12/2026, #6982): il dialogo lo
  dice prima, e a progetto creato manda `arturo.collegadatabase` alla barra (`collegaDatabase` di `aperture.js`). Nasce su
  questa macchina, davanti, nella fila di ⌘N, con la guida `shared/collega-database.md` e il comando dell'Arturo in uso.
  Parte una volta per ogni sì sull'esempio: dal progetto dopo la riga dice di scrivere ad Arturo "collega il mio
  database". Con un Arturo senza `bin/collega.py` non cambia niente. Banco HZ712, scenario S21.
- Sotto "Su questo computer" una casella, spenta di serie, offre la copia privata su GitHub (27/12/2026, #6982). Si vede solo se
  `arturo copia --json` dice che la copia è possibile e spenta, cioè a chi ha Arturo come plugin. La casella non invia niente: a
  progetto creato manda `arturo.copiagithub` alla barra (`copiaGithub` di `aperture.js`), e nasce la sessione "Copia su GitHub"
  con la guida `shared/copia-github.md` di Arturo, che mostra cosa esce e aspetta il sì. Vale solo con "Su questo computer".
  Con un Arturo senza `bin/copia.py` non c'è. Banco HZ713, scenario S21.
- Col Direttore o le tessere davanti il clic su una sessione, ⌘↓ e ⌘⇧↓ tornano al terminale (`scopriScheda` di `casa.js`,
  25/12/2026, #7829); Approva e Nega dal Direttore lo lasciano davanti. Banco HZ420, scenario S14.
- Lavoraci che non arriva a nessuna sessione (un'altra nascita sulla stessa macchina, Claude che aspetta una risposta, il
  testo non scritto) rimette il todo da fare: restava in corso senza nessuno (25/12/2026, #7829). Banco HZ421.
- Lavoraci mentre nasce una sessione del progetto, o prima che l'elenco la porti (#7817): il todo la aspetta e va lì, non
  ne nasce una seconda (`aspettaNascita` e `nonElencate` di `aperture.js`). Banco HZ381, scenario S15.
- Cerca doppioni (21/11/2026, #6188): nella schermata Progetti (⌘T), accanto al titolo, il pulsante "Cerca
  doppioni" apre la revisione di `doppioniui.js` (`arturo.doppioni`). Legge `arturo progetti --json` e mostra le
  coppie che `doppioni()` di `doppioni.js` dà per probabili: un nome alternativo che è anche un progetto, lo
  stesso nome scritto in due modi, lo stesso titolo, la stessa riga di stato dello stesso giorno, lo stesso
  repository, una o due lettere di differenza, un nome dentro l'altro quando uno dei due ha handoff ma non ha la
  scheda. Un progetto senza scheda e senza handoff non entra in nessuna coppia: `arturo progetti unisci` lo
  rifiuta, perché non ha niente da unire (prova del 21/11: erano 18 coppie su 22). Un nome contenuto non vale
  se lega lo stesso progetto a più candidati o se quel progetto ha già una coppia forte; due nomi che cambiano
  solo nelle cifre sono due edizioni; un repository condiviso da più di due progetti non conta. Ogni riga dice perché e
  quale resta (`vincitoreProposto`: nome alternativo, scheda, filoni, handoff, data, cartella, nome corto). Quattro
  gesti: "Unisci" unisce dalla riga, "Guarda cosa passa" apre "Unisci a…" già sull'anteprima
  (`arturo.unisciprova-…`), "Al contrario" scambia i due, "Non sono doppioni" scarta la coppia. Unisci dalla
  riga (21/11/2026: niente altre schermate): il clic è il sì; il dialogo chiede prima il
  conto ad Arturo (`--prova`, `dopoProva` di `doppioni.js`) e manda `arturo.uniscivai-…` alla barra solo se il
  conto è buono e la fonte dei task risponde. La riga dice "Arturo controlla cosa passa…", poi "Arturo copia
  tutto, poi unisce…", poi "Uniti" con la copia di prima, oppure "Non uniti" col motivo e i pulsanti di nuovo.
  Una alla volta; una coppia unita non apre più l'anteprima (Arturo direbbe "già unito"). Se la barra rifiuta
  l'unione prima di cominciarla (non conosce ancora il progetto, o un'altra unione gira) scrive il motivo in shared
  `arturo.unione.rifiuto` e la riga passa a "Non uniti" (#6290). Se la barra tace, o resta su "corso", oltre due
  volte il tetto dell'unione (2 x 420 s) dall'ultima parola, la riga passa a "Non uniti" e gli altri Unisci tornano:
  il comando si può perdere, per esempio se la barra si ricarica (rev-5/12). Banchi HZ195 e HZ196. Le coppie scartate stanno in `~/.config/herdr-app/doppioni-scartati.json`
  (`scartaDoppione` di `operazioni.js`, lo scrive la barra con `arturo.doppioniscarta-<esadecimale>-<esadecimale>`) e
  non tornano. Un file che non si legge più come JSON non viene riscritto: lo scarto avvisa e non si salva.
  Senza un Arturo che sa unire il pulsante non c'è. Banchi HZ187, HZ188 e HZ189.
- Le coppie scartate su tutte le macchine, e ripensarci (21/11/2026, #6268): ogni voce del file è
  `{ "n": N, "quando": ms }`, dove `n` conta i gesti sulla coppia: dispari è scartata, pari è rimessa fra i
  doppioni. Un numero solo (il file del 21/11) vale `n` 1. Il giro delle note (`volta_note.py sincronizza`, ogni
  2 minuti) porta il file fra le macchine collegate: la lettura delle note porta anche quello, senza una chiamata
  in più, e se le due copie dicono cose diverse su ogni lato va l'unione (`unisci_scarti`: vale il conto più
  alto, non l'orologio), con un compare-and-swap. Un file rotto non si unisce e non si riscrive; una macchina
  senza la cartella di Volta non riceve niente; una finestra di prova (`HERDR_APP_HOME` fuori da
  `~/.config/herdr-app`) non manda i suoi scarti. Per ripensarci, nel dialogo: "Rivedi le scartate" mostra
  l'elenco, "Rimetti fra i doppioni" alza il conto (`riprendiDoppione`, comando
  `arturo.doppioniriprendi-<esadecimale>-<esadecimale>`) e la coppia torna fra le probabili su tutte le macchine.
  La voce non si toglie mai dal file: tolta a mano, tornerebbe da un'altra macchina. Banchi HZ190 e HZ191.
- Unisci che si ripara (21/11/2026, #6314): un errore di Unisci non resta un vicolo. `arturo progetti unisci
  --json` dà a ogni errore un `tipo` (gia_unito, transitorio, scelta, riparabile), la `fase` e la copia di
  prima; ogni giro scrive `esito.json` nella copia, un guasto a metà anche `errore.txt`. `smistaUnione` di
  `progetti-logica.js` decide cosa fa `unisci()` della barra: già unito diventa "Già uniti"; transitorio (la fonte dei
  task giù) fa un secondo giro dopo due minuti, uno solo; riparabile (una scheda rotta, una cartella degli
  handoff collegata altrove, un Arturo caduto senza JSON) fa nascere su questa macchina, in background nel
  vincitore, la sessione col compito di `testoRipara`: errore, fase, copia, il conto prima dell'unione,
  nessuna altra coppia, niente cancellato, la scelta alla persona se serve. La sessione rilancia lo stesso
  Arturo della barra (`comandoArturo`). Una coppia si ripara al più una volta ogni sei ore
  (`riparazioni-unione.json` nella cache di Volta); `"ripara_unione": "spenta"` in `arturo.json` la toglie. Un
  conto rifiutato come riparabile va lo stesso alla barra: nella riga, e nel dialogo col pulsante "Ripara e
  unisci". Un vincitore che la barra non ha ancora letto si rilegge prima del "Non conosco il progetto"
  (`rileggiProgetti`). Un'unione scaduta non è ancora in corso: al tetto exec di Herdr uccide Arturo con
  tutto il gruppo, forse a metà, e l'unione va alla riparazione, che riprende dalla copia di prima (#7234).
  Rinomina e Nuovo progetto scaduti dicono che possono essere rimasti a metà. Il clic su Unisci
  è il sì della persona per quella coppia sola. Banchi HZ198, HZ199, HZ200; prova dal vero S5 e S6.
- Le schede delle sessioni di un'altra macchina (16/11/2026, #5802): nascono in uno spazio di quella macchina
  (`space.new` con `machine`), con `/usr/bin/env VOLTA_DA=<questa macchina> claude attach <id>` lanciato là
  (`argvRemoto` di `aggancio.js`). Così restano aperte a questa macchina spenta, e l'app Herdr del telefono,
  che parla col core di quella macchina, le vede. Il segno `VOLTA_DA` dice quale finestra ha aperto la scheda:
  solo quella la chiude, la stacca e la manda in congedo quando sparisce (`mia`, `mie`); le altre la portano
  soltanto davanti. Restano qui con ssh le sessioni di una macchina giù o Windows, e quelle aperte prima che
  Volta conosca il nome di questa macchina. Il pannello Da fare segue anche questi spazi (`progettoSpazio` e
  `spazioOvunque` di `dati.js`, 20/12/2026), e dal 26/12/2026 anche le note, la testata, il contesto e l'elenco dei progetti
  (`nomeSpazio`, #5812): prima guardavano solo questo computer. Banchi HZ84 e HZ255.
- Le note sulla finestra fra le macchine (12/11/2026): dopo ogni giro dell'elenco `volta.js` lancia
  `arturo/mods/arturo/volta_note.py sincronizza`. Per ogni macchina di `hc machine ls` legge le note di là,
  scarica le mancanti, porta di là quelle di qui e sulle comuni scrive l'unione (`unisci`: filo unito,
  stato più avanti, niente orologi), ogni scrittura solo se il file è ancora quello letto. Prende `hc()`,
  `macchine()` e le altre funzioni da `volta_sonda.py`. L'esito sta in `~/.cache/volta-note/stato.json`,
  fuori da `~/.cache/volta` che la finestra guarda. Le note non si cancellano: una cartella tolta torna.
- La scheda davanti la sceglie la persona (23/11/2026, HZ218): `apriSessione` di `aperture.js` porta davanti una scheda
  solo se la scheda in primo piano è ancora quella del gesto (`opz.fuoco`, o quella letta all'inizio). Il giro di
  `allineaSpazi` passa `dietro`; la nascita e lo Sposta passano il fuoco del gesto, e una voce di `volo.json`
  senza fuoco apre dietro. Dietro vuol dire `focus: false` di `tab.new` e `space.new`, senza `space.select`.
- L'ordine dei progetti nella colonna è per titolo (23/11/2026, HZ219): `progetti()` di `dati.js` non guarda più
  lo stato degli spazi, i todo né la data dell'handoff, che lo rimescolavano a ogni giro. Le sezioni restano.
- I reparti della colonna (28/12/2026, #7946, da rivedere il 28/1/2027). Nella vista per progetto i progetti stanno divisi per area, anche
  quelli senza sessioni. `reparti.js` è la logica pura, `repartiui.js` il disegno e il trascinamento, `gruppo()` di `vista.js` la riga
  del progetto. Le aree vengono da `data/progetti/cartelle.json` nella cartella di Claude, che Volta legge soltanto: senza quel file, e
  nella vista per macchina, la colonna resta un elenco. In vista i progetti con una sessione o con un handoff degli ultimi 30 giorni
  (`VISTA_GG`); gli altri dietro "Altri N progetti". Un reparto chiuso (`arturo.reparti.chiusi`, uno per computer) tiene a vista chi ha una
  sessione. Un progetto trascinato cambia solo `data/progetti/reparti.json` (ordine e reparto), mai la sua cartella; i vecchi non si
  trascinano. ⌘↑ e ⌘↓ seguono lo stesso ordine (`inFila`). La copia in `arturo.reparti` fa nascere la colonna già intera. Evento `reparti`
  con `gesto`: chiudi, apri, altri, sposta, progetto, rinomina, nuovo, elimina, vista. Banchi HZ720-HZ725, scenario S22.
- I reparti si rinominano, si creano e si alternano alle sessioni (28/12/2026, #7957). `reparti.json` tiene anche `nomi` (reparto e titolo
  scelto) e `nuovi` (gli id di quelli creati a mano, `mio-…`): `cartelle.json` resta in sola lettura, e un nome tolto fa tornare quello di
  serie. Si rinomina con la matita sulla testata o col tasto destro; Elimina c'è solo per un reparto creato a mano, vuole un secondo clic e
  rimanda i progetti al loro reparto di serie. Menu e dialogo (`repartomenu.js`) sono un'altra copia del mod: mandano alla barra
  `arturo.reparto-<nuovo|rinomina|elimina>-…`, con id e titolo in esadecimale. Ogni gesto passa da `applica()` di `repartiui.js`: la colonna
  cambia subito e torna com'era se il file non si scrive. L'interruttore è `arturo.volta.vista`, uno per computer (comando
  `arturo.volta-vista`): in Sessioni la colonna è quella di prima, per progetto o per macchina. Un mod prima di questo, spostando un
  progetto, toglie `nomi` e `nuovi` dal file: le macchine si aggiornano prima di usarli.
- La macchina davanti (17/11/2026, #5881): una sessione in background, o agganciata da un'altra macchina, non
  sa dove sta la persona. Al più ogni minuto, dopo il giro delle note, `volta.js` lancia
  `arturo/mods/arturo/volta_davanti.py giro`: ogni macchina di `hc machine ls` dice da quanto nessuno tocca
  tastiera o mouse (HIDIdleTime sul Mac, GetLastInputInfo su Windows fuori dalla sessione 0), e su ognuna va lo
  stesso `~/.cache/volta-davanti/davanti.json`, con l'ultimo tocco per host. L'unione tiene il tocco più recente
  di ogni host, così una Volta che non raggiunge una macchina non cancella quello che sa l'altra. La sessione
  lancia `python3 ~/.config/herdr-app/mods/arturo/volta_davanti.py leggi`: dice "qui", "un'altra" col nome
  `hc exec --on` per raggiungerla, o "ignota" senza file o con l'ultimo tocco oltre 15 minuti, e allora Claude
  chiede una volta. Il disegno sta in `docs/browser-e-macchina.md` di Arturo. Banco DV in
  `volta/test-volta-davanti.py`.
- Il microfono (11/11/2026): Claude Code registra la dettatura dall'ingresso audio predefinito della
  macchina dove gira la sessione. `arturo/mods/arturo/volta_microfono.py` porta là il microfono di
  questa macchina: ffmpeg lo cattura, ssh lo manda, il ricevitore lo suona in BlackHole 2ch e per la
  durata del ponte mette BlackHole come ingresso predefinito, poi rimette quello di prima. Lo accende
  `volta.js` (decisioni in `microfono.js`) quando la scheda in primo piano aggancia una sessione
  di un'altra macchina. Solo fra Mac; la macchina della sessione deve avere BlackHole e ffmpeg.
  La cattura passa da `aresample=async` (`comando_cattura`, 15/11/2026): avfoundation lascia buchi nei
  campioni, il PCM grezzo non porta i tempi, e senza il filtro l'altra macchina suona solo silenzio.
  Dal 27/11/2026 (#6757) il microfono si apre solo con la barra spaziatrice tenuta. Il ponte resta acceso
  ma manda silenzio (640 byte di zeri ogni 20 ms), e ffmpeg non gira: la luce della webcam resta spenta.
  `src/volta_microfono.rs` (agganciato in `src/terminal.rs`) manda `1` a ogni ripetizione della barra e `0` al rilascio sul socket datagram
  `~/.cache/volta/microfono.sock`. Al primo `1` il ponte apre la cattura e, al primo byte d'audio, crea
  `microfono.pronto`; la chiude 400 ms dopo `0`, o dopo 500 ms senza `1`. Finché `microfono.pronto`
  manca, il terminale trattiene gli spazi ripetuti (al massimo 1,5 s), così il "listening" di Claude
  Code parte quando l'audio passa e le prime parole non si perdono. Senza socket la barra scrive come
  prima. La Brio 300 impiega circa 870 ms ad aprirsi, il microfono integrato circa 340 ms.
  Dal 5/12/2026 tutto questo vale solo nella scheda servita dal ponte: `volta.js` scrive il suo indirizzo
  in `terminale` di shared `arturo.microfono`, e il terminale lo confronta col suo. Nelle altre schede
  (una shell, vim, una sessione di questa macchina) la barra scrive come prima anche col ponte acceso, e
  il microfono resta chiuso. Nella scheda servita una barra rilasciata prima dell'audio butta gli spazi
  ripetuti trattenuti: è la dettatura di Claude Code, e quegli spazi non erano testo.
  Dal 25/12/2026 (#6659) gli spazi ripetuti non viaggiano più in rete. Claude Code smette di ascoltare
  dopo 200 ms senza uno spazio. Da un portatile in Wi-Fi (ping medio 47 ms, punte di 157) 4 pressioni di
  3 s su 6 si fermavano a metà, e un quarto d'ora dopo nessuna su 15: dipende dal momento. Ora il ponte tiene un secondo ssh verso `volta_microfono.py
  barra` dell'altra macchina, che scrive uno spazio ogni 30 ms nel terminale con `hc connect`, come input
  automatico: la misura del terminale non cambia. Finché `barra` risponde c'è `microfono.ritmo`, e
  `src/volta_microfono.rs` manda al ponte `1 <terminale>` senza scrivere le ripetizioni; il ponte le
  passa da quando arriva l'audio (o dopo 1,5 s). Gli spazi smettono con lo `0`, o dopo 1,5 s senza notizie.
  Serve la parte nuova da tutte e due le parti: con il mod vecchio di là, con l'app vecchia di qua o con
  una scheda locale che aggancia con ssh, le ripetizioni passano dalla rete come prima.
  Per misurarlo: un terminale di là che annota l'ora di ogni byte, e `herdr-app prova hold space 3000`.
  Guida del ponte (#5335, 26/11/2026):
  - Sul computer che hai davanti serve la chiave ssh verso l'altra macchina. Se è un Mac servono anche ffmpeg
    (`brew install ffmpeg`) e il permesso Microfono per Volta. Su Windows (#7996, 29/12/2026) basta che in
    Impostazioni di Windows le app desktop possano usare il microfono. Su Linux Volta non accende il ponte e non
    mostra la riga.
  - Su Windows la cattura è `volta_microfono.py cattura` (waveIn, ingresso predefinito), e la barra tenuta arriva al
    ponte in UDP su 127.0.0.1: porta e chiave stanno in `microfono.porta`, che Windows toglie quando il ponte
    finisce. Vuole l'app nuova: con quella di prima la riga c'è ma la barra non apre il microfono.
  - Se il collegamento cade, il ponte non muore: si rifà da solo (`riprende`, #8019, 29/12/2026). Al risveglio del computer
    parte subito, poi a pause da 1 a 30 s; la barra tenuta, o il primo tocco dopo 10 s di pausa, accorciano l'attesa. La
    riga dice "ricollego", e dal quinto tentativo il motivo. Restano un errore, e si riprovano ogni 30 s, solo i guasti
    che non passano da soli: manca BlackHole, chiave ssh rifiutata, cattura finita.
  - Il ponte manda `v` a `barra` ogni 5 s (#8000, 29/12/2026). Dopo 30 s senza righe `barra` finisce: prima, se un portatile
    usciva dalla rete senza chiudere, restava accesa per ore sull'altra macchina.
  - Il microfono dell'altra macchina è uno, e va al computer che tocchi. Un computer lasciato aperto su una scheda di là
    cede il posto (stato `riposo`) e lo riprende al primo tocco di tastiera o mouse, o alla barra tenuta.
  - Sull'altra macchina servono macOS, BlackHole 2ch (`brew install blackhole-2ch`, chiede la password
    di amministratore), ffmpeg e python3. Finché il ponte è acceso l'ingresso audio predefinito di là è
    BlackHole: una chiamata o una registrazione su quella macchina in quel momento sente la tua voce, e
    non il suo microfono. Il ponte si spegne un minuto dopo che lasci la scheda, e l'ingresso di prima torna.
  - Se il ricevitore muore male (kill -9, riavvio), la sonda delle sessioni lancia `ripara` alla lettura
    dopo, e l'ingresso di prima torna. A mano: `python3 ~/.config/herdr-app/mods/arturo/volta_microfono.py
    ripara` sull'altra macchina.
  - Per spegnerlo: un clic sulla riga "Microfono" sotto "Tutte le sessioni" (interruttore
    `arturo.microfono.spento`). Per toglierlo del tutto: `brew uninstall blackhole-2ch` sull'altra macchina.
  - Registri: `microfono.log`, `microfono.err` e `microfono-ricevi.log` in `~/.cache/volta`; oltre 512 KB
    un registro passa a `.1` e riparte vuoto.
  - Due finestre di Volta sulla stessa macchina non si chiudono più il ponte a vicenda: dal 12/11 (#5449)
    una Volta di prova ha la sua cartella, quindi il suo `spegni` d'avvio non tocca il ponte della vera.
    Sull'altra macchina il primo `ricevi` tiene `microfono.lock` finché vive (5/12/2026): un secondo ricevitore
    partito nello stesso istante risponde "microfono usato" e non tocca l'ingresso.
- Le attese del mod (19/11/2026, #6109): ogni lavoro "in corso" di `volta.js` (note, macchina davanti,
  microfono, carte UF, chiusura automatica, ripresa, handoff, stacco, allinea, orfani, Sposta, apri, porta,
  nomi, inizi) salva l'ora di partenza al posto di `true`. A ogni giro dell'elenco `sciogliAppese` spegne
  quelle accese da due tetti (`TETTI_ATTESE`, con `liberaAppese` di `tetti.js`) e il registro scrive
  "attesa appesa". `lascia` spegne un'attesa solo se è ancora la sua: una vecchia tornata tardi non spegne
  la nuova. Uno Sposta appeso libera anche la sessione e la sua voce in coda. La barra dei progetti, le
  note della testata e il controllo del mod hanno lo stesso tetto all'ingresso. Banco VM50.
- Il sonno del Mac non è un'attesa appesa (21/11/2026, #6107). Col coperchio chiuso il MacBook dorme e si
  sveglia pochi secondi ogni tanto: l'orologio salta, il giro in corso no, e torna da sé al risveglio. Dal
  19 al 21/11 sul MacBook 18 "giro appeso" su 25 erano sonni (confronto con `pmset -g log`), e a ogni
  risveglio partiva un secondo giro accanto al primo. `battito` di `volta.js` gira a ogni `aggiorna`: un
  salto fra due battiti oltre `OGNI` più `SONNO_MS` (`dormito` di `tetti.js`) è un sonno, va nel registro
  come "sonno" e in `this.sonni`. Il giro e `liberaAppese` tolgono dall'età i sonni finiti dopo la partenza
  (`dormitiDa`): i due tetti si contano da svegli. L'ora di partenza non cambia, perché `lascia` la usa per
  riconoscere la sua attesa. "giro appeso" e "attesa appesa" hanno il livello avviso, e "attesa appesa"
  dice quale attesa nel campo `errore`: `volta_registro.py riassunto --livello avviso` li mostra, e da qui un "giro
  appeso" vuol dire appeso da sveglio. Dal 25/12/2026 (#6906) conta così anche il passo del congedo (`passiCongedo`,
  banco HZ423). Banco VM60 e VM48, coi veleni sui file JS (`VELENI_JS`).
  Dal vero: `python3 volta/sonno-dal-vero.py rotto corretto` ferma con SIGSTOP una finestra di prova per 150 s
  durante un giro; col conto del sonno spento il registro scrive "giro appeso", col mod com'è scrive "sonno".
  Un SIGTERM durante il fermo rimanda SIGCONT e chiama `chiudi`: niente processi fermi né corsa aperta (PV07).
  La riga della corsa esce lo stesso, con `interrotto` e i `resti` di `chiudi`; le parole dopo saltano (exit 130).
- "Non letto" vale "occupato" (19/11/2026, #6110). `TROVA` di `volta_sposta.py` dice "nessuno" solo dopo un
  elenco di `claude agents` letto davvero; se cade, scade o stampa altro risponde `{errore, nonLetto}`. Sposta
  tratta quel turno come in corso: non chiude le schede e non lancia `claude stop`. `riprovaSposta` di
  `sessioni.js` lo riprova ogni minuto, al più `SPOSTA_NON_LETTO_MAX` volte, poi avvisa. Il capo, con l'elenco
  delle sessioni illeggibile o con questa macchina irraggiungibile, non fa nascere lead e lascia
  `capo-lead.json` com'è. Banco HZ168. Con Volta chiusa la sonda del capo parte da una copia di `sessioni.json`,
  anche vecchia (`capo-sessioni.json`): una macchina che dorme resta nell'elenco con le sue sessioni, e il suo
  progetto non riceve un lead doppio. La base è la più recente fra `capo-sessioni.json` e `sessioni.json` (ora
  del file): le sessioni e le macchine che il capo vede dopo la chiusura di Volta restano anche quando dormono. Le righe del suo registro restano in `capo-registri.json` fino alla fine della
  settimana, anche con l'elenco che non si legge (revisione del 5/12/2026, n.11 e n.12, banco HZ256). Dal 19/11 (#6126) il segno arriva alla coda anche dal secondo controllo
  (`fineSposta` di `spostamento.js`, dopo la preparazione della cartella), e un errore certo di `--controlla` (`certo`,
  l'id non valido) esce subito invece di tornare in coda. Banchi HZ122 e HZ168.
- Un task tenuto da una sessione viva non riceve un lead, anche mentre la sessione ruota (2/1/2027, #8090). Fra il
  `/clear` e il nuovo `/inizio` la sonda dà titolo e primo messaggio vuoti: `task_tenuti` di `volta_capo.py` legge
  allora il numero fra trattini nel nome (`x-8087-centro-di`) e i task che la sessione teneva al giro prima, scritti
  per id in `tenuti` di `capo-lead.json` (dopo `/clear` cambia il sessionId, l'id del lavoro no). Banco HZ225.

### Chi scrive quale file (25/12/2026, #7026)

Un file condiviso fra Python, JavaScript, shell e Rust ha uno scrittore solo, o una regola per dividerselo. Il modello è
`sessioni.json`: una versione nel file, una sola funzione che lo legge e un banco che lega i due lati. Uno scrittore nuovo
di uno di questi file si aggiunge qui.

| File | Chi lo scrive | Regola |
|---|---|---|
| `~/.config/herdr-app/arturo.json` | `scrivi_config()` di `volta_mod.py`, e la persona a mano. `installa-herdr.sh`, `volta/install.sh` e `volta/beta/installa.sh` gli passano le voci con `volta_mod.py config` | Se il file cambia fra lettura e scrittura si rilegge e si rifà; uno che non si legge resta com'è, con una copia accanto. Banchi VM96, VM120, HZ500, VI14, VB03 |
| `keys.json` | l'app; `installa-herdr.sh` alla prima installazione; `tasti()` di `volta_mod.py` | Un tasto nuovo si offre una volta sola (`volta-mod/tasti-offerti.json`), quelli della persona restano |
| `settings.json` | l'app; il mod dal menu Impostazioni (`comuni.js`); `telemetria()` e `leggibilita()` di `volta_mod.py`; `installa-herdr.sh` | Python e installatore scrivono solo le voci che mancano; il mod rilegge se il file è cambiato |
| `shared.json`, `update-notes.json` | l'app; `installa-herdr.sh` solo se mancano | |
| `mods/arturo/`, `layouts/`, `themes/`, `firme/`, i lanciatori | `volta_mod.py`, col lucchetto `mod.lucchetto`; `installa-herdr.sh` alla prima installazione | Nessuno li modifica a mano |
| `doppioni-scartati.json` | `volta_note.py`, chiamato dal mod | |
| `~/.cache/volta/sessioni.json` | `volta_sonda.py --scrivi` | Il mod lo legge solo da `normalizza()` di `sessioni.js`; un campo nuovo va nelle due liste insieme (HZ231) |
| `mod-stato.json`, `mod-tag.json` | `volta_mod.py` | |
| `programmi-stato.json` | `volta_mod.py` (`programmi()`, `core-aggiorna` e `specchio`) | Col turno `programmi.lucchetto`, che prende anche l'app |
| `core-richiesta.json` | `core()` di `volta_mod.py` in sandbox | Sveglia l'agente del core |
| `occupato.json`, `nomi-schede.json` | il mod (`volta.js`, `dati.js`) | `volta_mod.py` legge `occupato.json` e non lo scrive |
| `config.toml` di herdr-core | `linea_core()` di `volta_mod.py` (`machine_timeout`); `installa-herdr.sh` su Windows (`shell`) | Una voce già scelta resta |

L'ordine con cui Volta trova Arturo è scritto due volte, perché il mod non può chiamare Python a ogni avvio: `radice_di()`
di `volta_mod.py` e `config()` di `config.js`. Chi ne cambia uno cambia anche l'altro.

## I dati d'uso di Volta (22/12/2026, #7503)

Servono a sapere quante persone usano Volta, anche senza Arturo. Senza un sì non si segna e non si manda niente, e l'id non esiste.

- **Chi conta.** `uso.js`: `contaUso(parte)` a ogni gesto con la finestra in primo piano, e un giro ogni ora (dieci minuti se c'è
  qualcosa da segnare) che passa i gesti a `volta_telemetria.py giro`. I comandi arrivati da `herdr-app do` con la finestra dietro non contano.
- **Chi segna e manda.** `volta_telemetria.py`, un rapporto per ogni giorno finito, a `POST /v1/volta` del server di Arturo. Gli elenchi
  chiusi stanno lì e in `validaVolta` di `server/logica.js`, nel repository di Arturo: si cambiano insieme.
- **La domanda.** `usoui.js` (`DOMANDA`, `PARTE`, `MAI`). Se cambia l'elenco dei dati sale `CONSENSO` di `volta_telemetria.py`, e cambia
  la sezione Volta di `docs/privacy.md` nel repository di Arturo (https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md#volta).
- **Il campo `arturo`.** Viene da `arturo telemetria stato --json`, che legge e basta. Un Arturo che non conosce `--json` dà `non-so`.
- **Lo stato.** `<HERDR_APP_HOME>/volta-telemetria.json`, permessi 600. Una finestra di prova non raggiunge mai il server vero:
  serve `VOLTA_TELEMETRIA_URL`. Le altre variabili di prova stanno in testa allo script.
- **L'ordine di uscita.** Prima il server, poi il mod firmato: un mod senza la sua rotta riproverebbe a ogni giro.
- Banco: `python3 volta/test-volta-telemetria.py` (`--avvelena` per i veleni).

## Funzioni nuove e potatura (23/11/2026, revisione, passo 9d)

Volta ha già più funzioni di quante la persona ne usi (revisione del 22/11/2026, V7: 434 commit in 15 giorni,
0 eventi Sposta in 10 giorni sul Mac fisso). Due regole fermano la crescita.

- **Regola d'ingresso.** Una funzione nuova di Volta nasce con due cose, scritte nello stesso commit:
  1. un evento d'uso nel registro (`registra(...)` di `volta_registro.py`), così si vede se qualcuno la usa;
  2. una data di revisione nella sua voce di questo file: "da rivedere il <data, un mese dopo>".
  Senza tutte e due la funzione non entra. Se il lavoro è utile anche a chi non ha Volta (calcoli, ripresa,
  carta di sessione), non si scrive nel mod: va in Arturo, con i suoi banchi, e Volta lo chiama e lo disegna.
  Cerca doppioni è il modello: il calcolo sta in `arturo progetti doppioni`.
- **Potatura mensile.** Il primo lunedì del mese: `python3 arturo/mods/arturo/volta_registro.py riassunto
  --ore 720 --tutte` (30 giorni, tutte le macchine). Una funzione con zero eventi in 30 giorni si spegne di
  serie nel commit della potatura, e la sua voce passa da questo file a una riga sola, "spenta il <data>".
  Il registro tiene 35 giorni (`TENUTA`, #8042). Fino al 31/12/2026 ne teneva 14: il 4/1/2027 non ci sono ancora 30 giorni
  da leggere, e zero eventi non vuol dire che nessuno la usa. La prima potatura è quella dell'1/2/2027.
  Una funzione con la data di revisione scaduta e nessun evento si pota allo stesso modo. Nella scheda del
  progetto restano solo i gotcha delle funzioni accese.
- **Una promessa non si divide fra finestre del mod (#6392, 26/12/2026).** Barra, testata e dialoghi hanno gli stessi moduli, quindi le stesse
  variabili, ma ogni `exec` e ogni attesa sono della finestra che li ha chiesti: se si chiude, la sua promessa non torna più. E chi
  aspetta la promessa di un'altra finestra riprende dentro quella. Chi aspetta un lavoro altrui guarda `esito` con un'attesa sua:
  `volo()` di `config.js`. Banco HZ698, scenario S20. Vale anche per un segno "in corso": con un `finally` resta acceso per
  sempre, con `volo()` tace e il gesto dopo riparte (HZ714, #7822).
- **Un esito, un posto solo (#7822, 27/12/2026).** Un dialogo che mostra l'esito di un'unione lo segna con `segnaEsitoVisto(quando)`, e la
  barra non lo ripete in un avviso. Col dialogo chiuso l'avviso arriva dopo un secondo. Banco HZ716, scenario S3.
- **Budget del mod.** Un pezzo di codice del mod che gira più di 50 ms in un render, o 500 ms in un evento,
  lo ferma Herdr senza errore (QuickJS, `sandbox.rs`). In node il banco non lo vede. Il calcolo lungo non va
  nel mod; se resta, cede il turno con `await cx.sleep(0)`. Il 22/11/2026 il dialogo dei doppioni restava
  su "Cerco i doppioni…" per questo.
- **Ciclo eventi dell'app (#7036).** La finestra rilegge sessioni e layout appena il core manda una novità, e ogni
  500 ms se tace. Fra due giri passano almeno 100 ms. I battiti del core e i titoli che cambiano solo la
  rotellina non fanno partire un giro. Codice e test in `src/volta_eventi.rs`, agganciato in `src/window.rs`.
- **Niente connessione ssh condivisa fra le schede (#7036, 16/12/2026).** Con `ControlMaster` l'apertura di ssh verso un
  altro Mac scende da circa 0,75 s a 0,15 s. Se però la linea condivisa muore in silenzio, come dopo il sonno del
  portatile, la scheda dopo ha aspettato 60 s, contro 0,9 s di una connessione nuova nello stesso momento:
  `ConnectTimeout` non vale per chi riusa una linea. Ogni scheda e il ponte del microfono tengono la loro.

## Prova dal vero (tasti e clic veri in una finestra di prova)

Dal 21/11/2026 (#6197, #6267, #6214) Volta si prova da sola con tasti e clic veri. macOS rifiuta l'input
finto a un processo senza il permesso di Accessibilità, quindi l'input entra da dentro l'app:
`herdr-app prova` (`src/prova.rs`) lo consegna a GPUI nello stesso punto in cui arriva un tasto vero. Nessun
permesso di macOS, nessun input sulla Volta della persona.

- Il verbo: `herdr-app prova elements [--id ID | --prefix P]`, `prova key <tasto>...` (sintassi di
  `keys.json`: `cmd-n`, `down`, `enter`, `cmd-enter`, `escape`), `prova hold <tasto> <ms>` (il tasto tenuto: ripetizioni
  e rilascio, dal 25/12/2026), `prova type <testo>`,
  `prova click --id ID [--right]`, `prova click <x> <y> [--right]`. Ogni risposta è JSON, e un `error` esce 1.
  Al più 20 tasti e 200 caratteri per richiesta. `herdr-app prova --help` dà l'elenco.
- La guardia: la finestra risponde solo con tre condizioni insieme, lette a ogni richiesta: `HERDR_PROVA=1`,
  una `HERDR_APP_HOME` diversa da `~/.config/herdr-app`, una `HC_SESSION` non vuota. La Volta della persona
  rifiuta sempre.
- **Un bersaglio ha un id sul suo `div`.** `prova elements` e `prova click --id` vedono solo un `div`, un
  `h_flex` o un `v_flex` con un `.id("…")` suo. Non vedono l'id di un componente (`Button`, `Input`) né le
  righe di un elenco virtuale. Chi aggiunge un pulsante, una riga o una voce di menu al mod mette l'id sul
  `div` che riceve il clic, come `bottone()` di `unisci.js` e di `doppioniui.js`. Senza id il bersaglio si
  raggiunge solo con le coordinate, e la prova si rompe al primo cambio di disegno. Un clic su un id coperto
  risponde `is covered by <id>`, su un id fuori dal fotogramma `is not visible`.

### La ricetta

1. **Il binario di prova.** `cargo` non gira mai dentro `~/Documents`, worktree compreso: build e test Rust
   stanno nel clone `~/src/volta-celeste`, con `volta/prova-build.sh`. Un comando per chiamata:
   ```
   bash volta/prova-build.sh stato                          # ramo e punta del clone
   bash volta/prova-build.sh entra <commit>...              # ramo prova-dalvero da origin/volta, coi commit sopra
   bash volta/prova-build.sh copia <worktree> <file>...     # i file ancora in lavorazione
   bash volta/prova-build.sh cargo test --release --locked prova::
   bash volta/prova-build.sh cargo build --release --locked
   cp ~/src/volta-celeste/target/release/herdr-app ~/.cache/prova-dal-vero-build/herdr-app-prova
   bash volta/prova-build.sh esci                           # il clone torna al ramo di prima, pulito
   ```
   `esci` è obbligatorio: la build notturna usa lo stesso clone. Toglie anche i programmi di test compilati. `cargo`
   qui vuole `--release` (in debug `target` cresce di 10 GB) e non parte sotto 9 GB liberi (#7833, banco PV09). I
   veleni dei test Rust stanno in `python3 volta/prova-veleni-rust.py`, da lanciare fra `entra` ed `esci`: tutti, quelli
   di un file (`update`), o solo alcuni (`--solo update/percorsi`).
2. **Il giro corto.** `python3 volta/prova-dal-vero.py fumo` prepara la corsa, apre la finestra, manda un
   tasto e uno scatto, chiude e pulisce. Esce 0 se regge.
3. **Gli scenari.** `python3 volta/prova-dal-vero.py tutto` esegue S1 (un compito da ⌘N), S2 (Cerca doppioni
   col mouse), S3 (Unisci a… dal tasto destro), S4 (Unisci dalla riga di Cerca doppioni), S5 (Unisci su un
   progetto che la barra non ha ancora letto, #6290 e #6314), S6 (un errore riparabile fa nascere la sessione
   che ripara, #6314) e S7 (il Direttore con un permesso che aspetta: comando, Approva, Nega, Apri, pannello Da
   fare nascosto e ripristinato, #6357). Ogni passo lascia uno scatto. Esce 0 se i sette sono verdi. `PROVA_ARTURO=<cartella>`
   copia nella casa finta un altro Arturo, per provare un ramo di Arturo prima di pubblicarlo (S21 lo vuole, finché
   l'Arturo installato non ha `bin/dove_task.py`).
4. **I veleni dal vero.** `python3 volta/prova-dal-vero.py avvelena` (anche `--avvelena`) rilancia ogni
   scenario su una copia rotta del mod. Ogni veleno deve dare "rosso giusto"; "NON ATTACCA" vuol dire che lo
   scenario non sorveglia quel punto.
5. **La casa finta.** `python3 volta/prova-dal-vero.py finta` esegue le quattro prove della casa finta, senza
   finestra.
6. **I resti.** `python3 volta/prova-dal-vero.py resti` elenca processi e cartelle di prova rimasti. Esce 0
   solo se non c'è niente.

Una sessione che ha cambiato qualcosa segue la skill `verify` del repository (`.claude/skills/verify/SKILL.md`): quali
banchi, quali scenari, cosa guardare negli scatti e la forma dell'esito.

`fumo`, `tutto` e `avvelena` prendono `--app build` (di serie: il binario del punto 1) o `--app installata`
(`~/Applications/Volta.app`, valida solo quando la Volta installata ha il verbo `prova`). Per lavorare a
mano, un passo alla volta: `prepara`, `lancia`, `passo <argomenti di herdr-app>` (`passo prova key cmd-n`,
`passo prova click --id X`, `passo shot f.png`), `chiudi`.

### Dove sta tutto

- La corsa: `~/.cache/prova-dal-vero/<corsa>/`, con `app` (la casa della finestra), `base` (dove nascono le
  sessioni), `lavoro`, `Volta Prova.app` (il bundle), `home` (la HOME finta di Arturo) e `finti`. Alla
  chiusura la corsa sparisce.
- Gli esiti: `~/.cache/prova-dal-vero/esiti/<data_ora>/`, con gli scatti, `esito.json` e i registri della
  corsa. Restano, e si guardano dopo ogni `tutto`: uno scenario verde con uno scatto sbagliato non è provato.
- La casa finta: in `arturo.json` della casa di prova la chiave `arturo` punta a `volta/arturo-finto.py`, che
  lancia una copia di Arturo con HOME = `<corsa>/home`. Lì ci sono due progetti doppioni, `fenice-vecchia` e
  `fenice`; S3 li unisce, e S4 semina a finestra aperta una seconda coppia, `grifone-vecchio` e `grifone`
  (`semina_coppia`), poi aspetta che la barra ne mostri le tessere. S5 semina prima un progetto spia, `spia-giro`:
  quando la sua tessera compare, la barra ha appena riletto i progetti, e il giro dopo arriva fra 30 secondi. In
  quella finestra di tempo S5 semina una terza coppia, `cervo-vecchio` e `cervo`, e clicca Unisci: il dialogo la
  conosce, la barra no: la barra rilegge i progetti, unisce, e la riga deve dire "Uniti" (`dp-uniti-<chiave>`).
  Fino al 21/11 qui la riga diceva "Non uniti" (#6290). Se il dialogo è troppo lento, S5 esce rosso e lo dice:
  la prova non vale. S6 semina `airone-vecchio` e `airone`, con la cartella degli handoff di `airone-vecchio`
  collegata ad `airone-archivio`: il clic su Unisci deve far nascere la sessione che ripara in `airone`, e la
  riga dire "Arturo la ripara" (`dp-ripara-<chiave>`). La chiave `volta` punta a `volta/sonda-finta.py`: una nascita diventa una riga di
  `<corsa>/nascite.jsonl`, dell'elenco restano le macchine della sonda vera e le sole sessioni finte (#7828: quelle vere
  mandavano avvisi loro, e i loro titoli finivano negli scatti), ogni altro gesto è rifiutato. Le chiamate stanno in
  `<corsa>/arturo.jsonl` e `<corsa>/sonda.jsonl`. Il modello piccolo degli script del mod è `volta/claude-finto.py`
  (`VOLTA_COMPITO_CLAUDE`): la prova non chiama nessun modello. A fine `tutto` lo script controlla che la HOME vera sia
  uguale a prima.

### Regole

- Casa, base, cartella di lavoro e bundle stanno fuori da Documenti, Scrivania e Download. `prepara` passa
  ogni percorso dalla guardia e rifiuta anche la casa vera di Volta.
- Il binario di prova non è firmato e non si lancia mai da solo, nemmeno per `--version`. Entra in una copia
  di `Volta.app`, firmata con "Arturo firma locale" e verificata prima del lancio.
- Il bundle si chiama "Volta Prova.app": con `Volta.app` nel percorso l'app sposta `~/.local/bin/herdr-app`
  sul bundle di prova, che poi sparisce.
- `hc server status` accende un core spento: lo stato del core di prova (`HC_SESSION=hzp-dalvero`) si legge
  dai processi.
- Una corsa alla volta (`corsa.json`) e un comando alla volta (`lucchetto`). Con `--attendi 3000` un comando che apre
  una corsa si mette in fila invece di uscire con 2: serve quando più sessioni provano insieme (#7822). La fila va in
  ordine di arrivo (`fila/`, un biglietto per chi aspetta, #7828), e chi arriva senza `--attendi` non la salta. La
  pulizia gira sempre: in `finally`, e su SIGINT e SIGTERM.
- La finestra risponde prima di avere caricato l'elenco: uno scenario aspetta l'elemento che gli serve
  (`c_e`, `aspetta` di `Banco`) e giudica dagli effetti (file, registri), non dal disegno.
- Uno scenario nuovo entra in `SCENARI` con almeno un veleno in `VELENI`; il testo da rompere sta una volta
  sola nel mod (lo controlla PV06).

### Il banco PV

`python3 volta/test-volta-prova.py` (PV01-PV10, `--solo PV03` per un caso, `--avvelena` per i veleni) prova
gli script senza aprire finestre: la guardia di `prepara`, il contratto della sonda finta, l'involucro di
Arturo, l'ambiente di lancio, la pulizia, che ogni scenario abbia il suo veleno e la pulizia di
`sonno-dal-vero.py` dopo un SIGTERM. Lavora in una cartella
temporanea; solo PV03 usa `~/.cache/prova-dal-vero`, col lucchetto. PV09 e PV10 provano `prova-build.sh` e
`prova-veleni-rust.py` con un cargo finto. Gira solo su macOS, nella CI sul Mac: lancialo in locale prima di ogni push
che tocca uno di questi script.

### Cosa la prova non copre

- Il livello di macOS: la barra dei menu nativa, il primo piano della finestra, hover e trackpad veri.
- Gli accenti composti con un tasto tenuto e la dettatura.
- L'unione di un doppione vero e la nascita di una sessione Claude vera: la prova lavora solo sulla casa finta.

## Log e diagnosi (18/11/2026, step 7 della revisione)

- L'app scrive ogni riga di `tracing` anche in `volta.log` (`src/applog.rs`): `~/Library/Logs/Volta/` sul
  Mac, `%LOCALAPPDATA%\Volta\Logs\` su Windows, `<HERDR_APP_HOME>/logs` per una casa di prova,
  `VOLTA_LOG_DIR` sopra tutte. Oltre 2 MB passa a `volta.1.log`, fino a `volta.4.log`. Ore in UTC. Il livello
  si sceglie con `HERDR_APP_LOG` (di serie `warn,herdr_app=info,gpui_shell=info`); un panic entra nel log.
- I log dei LaunchAgent (`volta-mod.log`, `volta-sync.log`, `volta-canale.log` in `~/Library/Logs`) si
  ruotano a ogni `volta_mod.py controlla`: oltre 1 MB la copia va in `<nome>.1.log`, fino a `.3`, e il file
  si svuota sul posto, perché launchd lo tiene aperto in coda.
- Ogni riga del registro (`volta_registro.py`) porta `livello`: debug, info, avviso, errore. Senza, viene
  dall'esito (ok è info, ripiego è avviso, il resto è errore). La bozza che la persona ha nella casella sta nell'avviso a
  schermo, mai nei registri (`BOZZA` qui, `senzaBozza` in `coda-logica.js`, #8042). `riassunto --livello avviso` tiene avvisi ed
  errori, anche sulle altre macchine con `--tutte`.
- Il giro di `volta.js` scrive "giro exec" (quanto ha aspettato `volta_sonda.py volta`) e "giro lettura"
  (quanto la lettura di `sessioni.json`), a livello debug, prima del "giro" (D3, 24/11/2026). Se exec non
  torna, manca "giro exec". Servono a trovare i blocchi da 120 s dopo la fine della sonda.
- Le righe di routine (debug, e "giro" con esito ok) da sole si scrivono ogni 10 minuti, o ogni 150 righe: ogni
  scrittura avvia un Python (#7036 P9, 16/12/2026, `daScrivere` di `registro.js`, banco RG13). Un gesto, un avviso o
  un errore parte entro 30 s con tutta la coda. Chiudere la finestra o ricaricare il mod perde al più 10 minuti di
  routine: per un giro recente guarda la riga "giro" della sonda, che resta immediata.
- Guardati e lasciati come sono (#7036, 16/12/2026). P10, `arturo.json` riletto a ogni comando: le tre letture di
  `config()` costano circa 0,03 ms in tutto (misura con node sul Mac fisso), e una copia in memoria farebbe ignorare
  una modifica al file. P11, il controllo del mod a ogni ricarica: gira in background, solo all'apertura e quando il
  mod cambia, e serve a rimettere in `arturo.mod` lo stato della versione appena installata.
- `volta_sonda.py volta --scrivi` scrive `sessioni.json` appena risponde questa macchina, e di nuovo a ogni
  altra che risponde (D1, 24/11/2026). Una macchina ancora in lettura tiene le righe di prima, segnate
  `vecchia`, senza "Non risponde". La scrittura parziale parte solo se le macchine che hanno risposto
  cambiano qualcosa.
- `volta diagnosi` (o `python3 ~/.config/herdr-app/volta_mod.py diagnosi [--uscita DIR]`) scrive sulla
  Scrivania `volta-diagnosi-<data>.zip`: versioni di app, mod, core e claude, gli stati dei controlli, tre
  giorni di registro con gli errori a parte, la coda dei log. Non entrano sessioni, titoli né
  valori delle impostazioni; la casa diventa `~`, i segreti `<segreto>`, le email `<email>`. Progetti, cartelle
  e macchine diventano etichette (`progetto-1`, `cartella-1`, `macchina-1`), uguali in tutto l'archivio (classe
  `Etichette`, VM100). Restano in chiaro i percorsi di Volta e del sistema (`VIE_NOTE`) e un progetto che si
  chiama come un programma (`NOMI_COMUNI`). Limite: in una riga di log, l'ultima parola di un percorso con uno
  spazio resta se Volta non conosce quella cartella. `errori.jsonl` legge i giorni interi e tiene le ultime 100 righe
  per evento ed esito, 5 per i giri parziali; quelle tolte si contano nel campo `altre` (VM101). Il comando
  `volta` lo scrive `volta_mod.py` in `~/.local/bin` (Mac e Linux): i sottocomandi di `volta_mod.py` vanno
  a lui, il resto a `herdr-app`. Su Windows si lancia `volta_mod.py` con Python.

## Build e aggiornamenti (il Mac che pubblica)

- **Solo versioni firmate (#7404, deciso il 16/12/2026).** La build delle 5:30, l'invio ai tester delle 6:30 e il passo
  dei tester di `dirama.py` partono dal tag `volta-mod-<N>` più alto di `origin`, verificato da `volta/firmato.py` con
  le firme della copia di Volta installata, mai dalla punta di `origin/volta`. Chi può spingere su GitHub senza la
  chiave `~/.ssh/volta-rilasci` non arriva né al Mac che firma né ai tester. Conseguenze pratiche:
  - un commit su `volta` entra nella build e va ai tester solo dopo `python3 volta/dirama.py`;
  - il tag più alto senza una firma buona ferma tutto con ERRORE: lo script non ripiega su quello prima;
  - un tag nuovo di Herdr con commit non firmati sulla punta dà `IN ATTESA` e un avviso: si lancia `dirama.py`, e la
    corsa dopo va avanti. Il ramo portato sul tag nuovo riceve da `volta-sync.sh` il suo `volta-mod-<N+1>`;
  - le versioni di Herdr si leggono solo dai tag di `upstream`: di Herdr ci si fida com'è, i suoi tag non si verificano;
  - un ramo risolto a mano (`volta-<tag>-da-<commit>`) vale solo se la sua punta è firmata:
    `git -c gpg.format=ssh -c user.signingkey=~/.ssh/volta-rilasci commit --amend --no-edit -S`;
  - per provare una build non firmata c'è `volta/prova-build.sh`.
  Banchi: VS20-VS24 in `volta/test-volta-sync.sh`, DR04 e DR16 in `volta/test-volta-dirama.py`, PB15 in
  `volta/test-volta-pubblica.py`.
- `volta/volta-sync.sh`: se Herdr ha un tag nuovo, rebase del ramo `volta`, build con
  `scripts/package`, controllo dei mod, pubblicazione di pacchetto e `app/latest.json` nel canale.
  Se il rebase va in conflitto, la versione resta quella di prima e lo script lo dice.
  Senza un tag nuovo costruisce e pubblica lo stesso se il programma è cambiato dalla build pubblicata (`app_cambiata()`:
  tutto tranne `arturo/`, `volta/`, documenti e CI, più `arturo/firme`). Fino al 29/12/2026 guardava solo il tag di
  Herdr, e i cambi a `src/` uscivano solo con `--forza` (banco VS25).
  Dopo il rebase controlla anche che `NOTICE` elenchi tutti i file Rust diversi dal tag di Herdr (Apache 2.0:
  ogni file cambiato lo dichiara): un file in più o in meno ferma la corsa con ERRORE e dice quale. Sul tag
  nuovo l'elenco si rifà con `git diff --name-only <tag> HEAD -- '*.rs'` (#6423, banco VS14). Lo stesso
  confronto sul ramo vero parte in `volta.yml` su ogni pull request (banco NT01-NT03 in `volta/test-volta-notice.py`).
  Prima del push lancia i test Rust delle parti di Volta (`update`, `prova`, `volta_eventi`, `volta_marchio` e `volta_microfono` in `herdr-app`,
  `quickjs` e registro degli elementi in `herdr-shell`). Un rosso ferma la corsa: resta pubblicata la versione di
  prima, e `VOLTA_AVVISO` parte una volta per tag (banco VS19).
- Su Windows l'app non si aggiorna da sola: `app_windows()` di `volta_mod.py` confronta `herdr-app --version`
  con `app/latest.json` del canale. Se il canale è più nuovo, la riga del mod in Impostazioni dice "Volta da
  ricompilare" e `versione` ne spiega il motivo (#6423, HZ57). `volta/installa-windows.ps1` ricompila e
  installa: prima di sostituire l'app lancia `scripts/test-install-windows.ps1` (sostituzione e ripristino di
  `Install-HerdrAppFiles`), e con quel banco rosso si ferma con l'app di prima. Nessuna CI ha un runner Windows
  (banco VI09 in `volta/test-volta-install.py`, che fuori dal Mac lancia solo quel caso).
- Canale delle macchine di chi mantiene Volta: un indirizzo nella sua rete privata, fuori da questo repository.
  Lo scrive `volta-sync.sh` in `app/latest.json`, e le macchine lo leggono da `app_canale` di `arturo.json`.
  Dal 29/11/2026 l'indirizzo scritto nella build è un altro: le Releases del repo pubblico (vedi "Il canale
  dell'app"). `VOLTA_RELEASES_URL` cambia l'indirizzo al build o a runtime.
- `.github/workflows/release.yml` di Herdr non parte più sui tag (F7, 29/11/2026): pubblicava nel bucket di
  Herdr con segreti che Volta non ha. Resta la build di cache su `master` e a mano.
- Firma: identità "Arturo firma locale" del portachiavi (`firma-locale.sh` del ramo `herdr` di Arturo);
  `VOLTA_FIRMA=adhoc` firma ad hoc, solo per le prove. Dal 21/11/2026 (#6244) l'app di rilascio installa solo
  una build che soddisfa `arturo/firme/volta-app.requisito`, cioè l'impronta del certificato del Mac che pubblica:
  una build ad hoc o non firmata non entra dal canale, e l'app non la rifirma più. Dal 25/12/2026 (#6901) l'app
  rifiuta un pacchetto con dentro un collegamento, e controlla di nuovo la firma della versione già scaricata
  (`Volta.app.new.noindex`) prima di lanciarla.
- NON lanciare la build di prova non firmata (`target/release/herdr-app`, anche con `cargo run`) con Documenti
  a portata: cwd, mod o casa di Herdr sotto `~/Documents`. macOS apre il dialogo dei permessi, e senza risposta ogni accesso a
  Documenti della macchina scade con EINTR, ssh compreso (18/11/2026, due ore). Usa la build firmata, oppure
  `check` da `~/src`. Nelle sessioni di Claude lo ferma `hooks/herdr-dev-guard.py` della config; per `cargo run`
  la firma non conta, perché Cargo può ricostruire il binario senza firma. La barra dice
  "Un permesso di macOS aspetta una risposta sullo schermo" (HZ166).
- Con Documenti appeso anche `os.path.isdir` aspetta 20-40 s e poi dà False (19/11/2026, #6111). La nascita
  prova con `ls` la cartella e la base dei progetti prima di ogni `isdir`, così non nasce nella casa. Il giro
  guarda le cartelle delle sessioni tutte insieme entro `CARTELLE_S` (3 s, `cartelle_vive`): oltre il tetto
  segna la macchina col permesso. Con il permesso già noto dalla SONDA non le guarda. Banco HZ169.

## Distribuzione beta (tester fuori dalla rete)

Piano del 20/11/2026: i tester ricevono Volta dal repo privato di distribuzione `stellakamikaze/volta-beta`
(release con l'app, installatore, copia di `arturo/`, guida). Non vedono questo repo. Primo tester: un Mac
Apple Silicon con Claude Code e il plugin pubblico di Arturo, senza Tailscale.

### Spike del 20/11/2026: firma e `gh` nel LaunchAgent

- **Firma, caso A.** Una build firmata sul Mac che pubblica con "Arturo firma locale" passa la verifica su un Mac che
  non ha quel certificato. Prova su un MacBook Air: il suo portachiavi ha un'identità con lo stesso nome ma
  un'altra chiave (SHA-1 `AD5F404D…`), e il certificato del Mac che pubblica (`CB7B0DBE…`) non c'è. Sull'app
  arrivata dal canale: `codesign --verify --deep --strict ~/Applications/Volta.app` esce 0. Il requisito
  designato è `identifier "org.stellakamikaze.volta-celeste" and certificate leaf = H"cb7b0dbe…"`, senza
  `anchor`: è legato alla chiave del Mac che pubblica e resta uguale fra le build. Quindi il codice di firma non
  cambia per i tester. Dal 21/11/2026 (#6244) questo requisito sta in `arturo/firme/volta-app.requisito`, e
  l'app di rilascio (`src/update.rs`, `APP_REQUIREMENT`) e `volta_mod.py` (`firma_buona`) accettano solo le
  build che lo soddisfano: niente nome senza impronta, niente ad hoc, niente rifirma.
- **Gatekeeper.** `spctl -a -vv` sulla stessa app dice `rejected`: un'app scaricata con la quarantena non
  si apre. L'installatore scarica con `gh` e toglie `com.apple.quarantine`.
- **Il certificato del Mac che pubblica non si rigenera.** Se cambia, il requisito designato cambia e ogni tester
  perde i permessi di macOS. Serve una copia `.p12` fuori dalla macchina: al 20/11/2026 non c'è ancora.
- **`gh` e git https dal LaunchAgent in sandbox.** Un LaunchAgent di prova nel dominio `gui`, col profilo di
  `profilo_sandbox()`, ha dato: `gh auth status` 0, `gh api repos/stellakamikaze/volta --jq .private` =
  `true`, `gh release list` 0, e un clone https sparso del repo privato riuscito con
  `-c credential.https://github.com.helper= -c credential.https://github.com.helper='!gh auth git-credential'`.
  Documenti negato come atteso. Lo specchio delle release e il clone del mod girano quindi dentro la
  sandbox, senza `gh auth setup-git`.
- **Non provato qui:** un utente macOS nuovo senza nessuna identità "Arturo firma locale" nel portachiavi,
  e i dialoghi dei permessi fra due build su quell'utente. Li copre la prova su ambiente pulito.

### Il canale dell'app (#6217)

`app_releases()` in `src/update.rs` sceglie il canale a ogni controllo, in quest'ordine: la variabile
`VOLTA_RELEASES_URL` (una build di rilascio la ignora, #6902), poi `app_canale` di `arturo.json` nella casa
dell'app, poi l'indirizzo scritto nella build. Un file assente o rotto, o un valore vuoto, vale come nessun canale. La stessa build serve le
macchine di chi mantiene Volta e i tester: a un tester `app_canale` indica lo specchio locale (`file://…`). Test:
`app_channel_env_wins_then_arturo_json_then_build`, `check_from_reads_a_file_channel`.

**La forma GitHub (F7, 29/11/2026).** L'indirizzo scritto nella build è
`https://github.com/stellakamikaze/volta/releases/latest/download`: fuori dalla rete privata il Mac che pubblica
non risponde. Le Releases di GitHub sono piatte per tag, senza la cartella `app/`. Quindi `channel_url()` di
`src/update.rs` sceglie i percorsi dalla fine dell'indirizzo:

| Canale | `latest.json` | `changelog.md` della versione |
|---|---|---|
| finisce in `/releases/latest/download` | `<canale>/latest.json` | `<repo>/releases/download/v<versione>/changelog.md` |
| ogni altro (rete Tailscale, `file://` dei tester) | `<canale>/app/latest.json` | `<canale>/app/<versione>/changelog.md` |

L'indirizzo del pacchetto resta quello assoluto scritto in `latest.json`, e deve stare sullo stesso host del
canale. `origin()` accetta solo https, `file://` (lo specchio) e http su `127.0.0.1` con la porta (i test); anche
`volta/install.sh` scarica solo da https o `file://` (#6902, #6893, 24/12/2026, banco VI16). `curl` segue i
redirect di GitHub (`-L`), mai verso http. `file_canale()` di `arturo/volta_mod.py` usa la stessa regola per `sposta_app()` e
`versione_canale_app()`. Le macchine di oggi hanno tutte `app_canale`, quindi il cambio non le tocca.
Test: `channel_url_maps_github_releases_and_app_folders`, `check_from_reads_a_github_channel` (server locale),
VM79 in `volta/test-volta-mod.py`.

**Windows.** Nessuna build Windows è mai uscita su un canale, e l'app su Windows non si aggiorna da sola
(`app_windows()`, sezione "Build e aggiornamenti"). Una build pubblica per Windows chiede la macchina Windows o un
runner Windows di GitHub Actions.

### Lo specchio delle release (#6217)

`specchio()` in `arturo/volta_mod.py` porta l'ultima release del repo dei tester sul Mac del tester. È
acceso solo se `arturo.json` ha `app_specchio` (il repo, `proprietario/nome`). Lo lancia il giro orario del
sistema in `programmi()`, prima dell'app, e a mano `python3 volta_mod.py specchio` (esce 1 se c'è un errore, o se per 10 minuti il turno resta a un altro
giro).

- Scarica con `gh release download --repo <repo>`: prima `latest.json`, poi il pacchetto e `changelog.md`
  solo se la versione è nuova. L'accesso è quello di `gh`: nessun token passa dallo script né dall'app.
- `latest.json` della release porta versione e `sha256` (`targets.macos-aarch64.sha256`), senza indirizzo.
- Il pacchetto entra solo se passa `pacco_buono`: sha256 uguale, nessun percorso fuori posto, dentro c'è
  `Volta.app/Contents/MacOS/Volta`. Una release guasta lascia lo specchio di prima.
- Arrivo: `~/.cache/volta/canale/app/<versione>/`. Per ultimo si scrive `canale/app/latest.json` con
  l'indirizzo `file://` del pacchetto. Il tester ha `app_canale` = `file://<casa>/.cache/volta/canale`.
- Mai verso una versione più vecchia. Restano la versione nuova e quella di prima.
- L'esito sta in `programmi-stato.json` alla voce `specchio` e in `volta_mod.py stato`. Spento non lascia
  traccia: le macchine col canale in rete non lo vedono.

Banco: VM51 (giro buono) e VM52 (release guaste, `gh` assente, spento) in `volta/test-volta-mod.py`, con
`gh` finto in `VOLTA_GH`.

### Il mod via https, `disattiva`, Arturo dal plugin (#6217)

- **Clone https con `gh`.** Se `mod_sorgente` comincia con `https://github.com/`, `scarica()` passa a clone e
  fetch gli argomenti di `accesso_gh()`: un `-c credential.https://github.com.helper=` vuoto, che toglie gli
  aiutanti della macchina, e uno con `!<gh> auth git-credential`. `~/.gitconfig` non cambia. Le sorgenti ssh
  e `file://` girano come prima, senza argomenti in più. Senza `gh` il motivo di git porta in coda il rimedio.
  Sonda del 20/11/2026 sul Mac fisso, con la config globale di git vuota: `git ls-remote` https sul repo
  privato esce 0 con `accesso_gh()` e 128 senza.
- **`volta_mod.py disattiva`.** Toglie il LaunchAgent (o l'attività di Windows) e scrive `mod_modo:
  "manuale"`. Da lì il controllo si ferma, e con lui core, plugin, specchio e app. Sorgente, mod installato e
  le altre voci di `arturo.json` restano. `volta_mod.py attiva <url>` riaccende tutto.
- **Dove sta Arturo.** `radice_di()` guarda nell'ordine: `radice` di `arturo.json` (o la voce `arturo`), il
  file `~/.claude/arturo/radice` che il plugin riscrive a ogni sessione, `installPath` di
  `installed_plugins.json`. `volta_mod.py stato` lo mostra alla voce `arturo`, con la fonte. Il
  fast-forward orario tocca solo la copia che `arturo.json` nomina: l'Arturo installato come plugin si
  aggiorna con la sua procedura.
- **`trova-progetti.md`** arriva accanto al mod (`~/.config/herdr-app/trova-progetti.md`) a ogni
  installazione: il plugin pubblico non lo porta.

Banco: VM53 (git https), VM54 (`disattiva`), VM55 (Arturo e `trova-progetti.md`).

### Il mod fuori dalle macchine di chi mantiene Volta (#6217)

- **Dove sta Arturo.** `config()` di `mods/arturo/config.js` usa lo stesso ordine di `radice_di()`: `radice` di
  `arturo.json`, la cartella sopra `bin/arturo` della voce `arturo`, il file `~/.claude/arturo/radice`,
  `installPath` di `installed_plugins.json`, poi `~/.claude`. Il file e la voce del plugin stanno in `CLAUDE_CONFIG_DIR`,
  se Volta è partita con quella variabile (`casaClaude()` di `config.js`, `casa_claude()` di `volta_mod.py`, #7848, HZ631).
- **`chi` in `arturo.json`.** È il nome di chi usa la finestra: lettere minuscole, cifre e trattini. Senza
  chiave vale `tu`: nel mod non c'è il nome di nessuno (#6212, banchi HZ185 e HZ186). Lo usano l'autore delle note (`nota.js`), `arturo note --chi` (`gestoNota`) e
  `chiede()` di `sessioni.js`, che cerca quel nome in "Prossimo passo:". Ogni copia del mod lo imposta
  all'avvio con `impostaChi` (`main.js`).
- **Capacità.** `config().capacita` dice cosa sa fare l'Arturo installato: `note` (`bin/note_finestra.py`),
  `unisci` (`bin/unisci.py`), `tasks` (`skills/tasks/SKILL.md` della persona o di Arturo). Si rilegge al più
  una volta al minuto. `main.js` la pubblica in shared `arturo.capacita`; `sa()` di `sessioni.js` la legge, e
  una capacità non ancora letta vale sì.
- **Senza capacità il gesto non si mostra.** Senza `note`: niente pulsante Note nel piede, niente Rispondi,
  Risolta e Scarta nella scheda di una nota, e ⌘⇧N e ⌘⇧E dicono che le note non ci sono. Senza `unisci`:
  niente "Unisci a…" nel menu del progetto. Senza `tasks`: un progetto nuovo di ⌘N chiede solo la cartella.
- **"Trova i miei progetti"** segue la prima guida che esiste (`TROVA_PROGETTI`): quella dell'Arturo
  installato, quella di un Arturo di prima del 12/11/2026, poi la copia accanto al mod.
- **Giudice dei permessi.** `volta_sonda.py` mette il campo `giudice` solo dove esiste
  `hooks/giudice-permessi.py` nella config di Claude. Senza campo la riga "Permessi" dell'Orchestratore non
  compare e il tasto G avvisa che nessuna macchina dice lo stato del giudice.

Banco: HZ183 (Arturo, `chi`, capacità, guida), HZ180 (autore e nome), HZ181 (gesti senza capacità), HZ09 e
HZ174 aggiornati in `volta/test_herdr.py`; VS10 in `volta/test-volta-sonda.py`.

### `installa-herdr.sh` per chi ha Arturo come plugin (#6217)

`ARTURO_HERDR_PLUGIN=1 sh arturo/installa-herdr.sh` scrive un `arturo.json` che non nomina una cartella di
Arturo. Senza la variabile lo script fa quello che faceva prima.

- **La voce `arturo`** diventa `[<python>, "-c", <codice>, "arturo"]`. A ogni chiamata il codice legge
  `~/.claude/arturo/radice`, il file che il plugin riscrive a ogni sessione, e lancia `bin/arturo` di quella
  cartella con gli stessi argomenti e la stessa uscita. Così un aggiornamento del plugin non lascia la voce
  puntata a una versione tolta. Se il file manca o la cartella non c'è più, esce diversa da 0 e scrive
  "Arturo non trovato".
- **Due vincoli sulla voce.** Comincia col Python, perché il mod lancia i suoi script con quello
  (`config().python`; se il primo pezzo non è un Python vale `python3`, su Windows `python`, #6909). Non
  finisce in `bin/arturo`, perché lì `config()` e `radice_di()` leggerebbero una cartella. L'ultimo pezzo,
  `arturo`, è un segnaposto: il codice lancia ciò che viene dopo.
- **Niente `radice`.** Non si scrive, e una `radice` di un giro di prima si toglie: la cartella la dà il file
  del plugin, per il mod e per `volta_mod.py`.
- **Niente proposte.** Le righe `HERDR NASCITA` e `HERDR SERVIZIO` non escono: i loro comandi li conosce
  `/setup` del clone. I file della nascita si copiano lo stesso.

**La cartella dei progetti (#6976, 25/12/2026).** Alla prima installazione `installa-herdr.sh` scrive `base` e segna
`base_da_scegliere`. Il benvenuto mostra quella cartella e la persona la tiene o ne scrive un'altra (`sceltabase.js`, che
salva con `volta_mod.py config`). La proposta è `~/Documents/ClaudeCode`; `volta/install.sh` e l'installatore dei tester
passano `~/Progetti`, perché in Documenti macOS chiede un permesso a Volta e uno a Herdr Core (#6740). Chi ha già una
`base` non vede la domanda, e un rilancio senza `PROJECTS_BASE` tiene la sua. Banchi HZ603 e HZ604.

Banco: HZ182 in `volta/test_herdr.py`. Su Windows il caso si salta: la prima versione è solo per il Mac.

**`ARTURO_HERDR_PROGRAMMA=<eseguibile>`.** Chi chiama ha già installato l'app e passa il suo eseguibile.
Herdr non si scarica e `Arturo.app` non si costruisce. La versione e il controllo del mod (`check`) li dà
quell'eseguibile, non l'`herdr-app` del PATH. L'app non si apre: la apre chi chiama. Banco HZ184.

### Installatore, disinstallatore e `volta-beta` (#6217)

I tre file stanno in `volta/beta/`. Nel repository dei tester stanno alla radice, accanto ad `arturo/`.

- **Comando di una riga:**
  `gh release download --repo stellakamikaze/volta-beta --pattern installa.sh --output - | sh`
- **`installa.sh`, nell'ordine.** Controlla i prerequisiti e li dice tutti insieme, ognuno col rimedio: Mac
  con processore Apple, strumenti da riga di comando, `python3`, `gh` con l'accesso, accesso al repository,
  Claude Code, plugin Arturo 0.2.20 o successivo con `~/.claude/arturo/radice`. Con un prerequisito rosso
  non scrive niente. Poi clona il repository con l'accesso di `gh` al tag `volta-mod-<N>` più alto e ne controlla la
  firma con le chiavi scritte nell'installatore (`FIRMATARI_VOLTA`, come `volta/install.sh`; #8042, banco VB09), prima
  di eseguire un file del clone. Scrive le voci di `arturo.json` che mancano, scarica l'app con `volta_mod.py specchio`, controlla la firma, mette `~/Applications/Volta.app`,
  installa il core di Herdr se manca, lancia `arturo/installa-herdr.sh` in modo plugin, accende il controllo
  orario (`attiva` e `controlla --forza`), mette `volta-beta` e apre Volta.
- **Voci di `arturo.json`, solo se mancano:** `ripresa: "spenta"`, `compito_modello: "spento"`,
  `congedo: "spento"`, `chi` (il nome utente del Mac, minuscolo), `app_specchio` (il repository) e
  `app_canale` (`file://<casa>/.cache/volta/canale`). Una `base` già scritta resta.
- **Firma.** `codesign --verify --deep --strict -R=<requisito>`, dove il requisito è l'identificatore
  `org.stellakamikaze.volta-celeste` più l'impronta del certificato del Mac che pubblica (`cb7b0dbe…`), letto da
  `arturo/firme/volta-app.requisito` del clone (#6244). Un'app firmata da un altro certificato non si
  installa. Se il certificato cambia, cambia quel file. Poi `xattr -dr com.apple.quarantine`.
- **Firme del mod.** Prima del primo controllo `installa.sh` copia `arturo/firme/` accanto a `volta_mod.py`:
  il mod del tester arriva solo da un tag `volta-mod-<N>` firmato (vedi "La firma del mod").
- **Un'app già installata resta.** Una seconda corsa non la sostituisce: le versioni nuove le prende l'app.
- **`~/.local/bin/herdr-app`.** Nasce solo se manca. Se porta a un altro programma (Herdr ufficiale) resta
  com'è: il riavvio notturno non parte e la versione nuova entra alla riapertura.
- **`volta-beta`** (Python, in `~/.local/share/volta-beta`, collegamento in `~/.local/bin`): `stato` dice
  app, mod, scarico, controllo orario e Arturo, ed esce 1 con un guasto (`--json` per le macchine);
  `aggiorna` lancia subito `specchio` e `controlla --forza`; `segnala [testo]` apre
  `gh issue create --web` sul repository dei tester, col corpo già compilato e senza percorsi della casa;
  `disinstalla [--si]` lancia `disinstalla.sh`.
- **`disinstalla.sh`.** Senza `--si` chiede conferma, e senza terminale non toglie niente. Toglie app,
  ricevute degli aggiornamenti, controllo orario, `~/.cache/volta`, registro e collegamenti (`herdr-app`
  solo se porta a Volta). Accanto all'app toglie solo i nomi che scrive Volta (`.new`, `.new.json`, `.old`, `.installa`,
  `.scarico`, tutti `.noindex`): un `Volta.app.zip` o `.backup` resta (#8042). Sposta `~/.config/herdr-app` in `~/.config/herdr-app.tolta-<data>`. Lascia Claude
  Code, Arturo e il core.
- **Variabili del banco:** `VOLTA_BETA_SORGENTE` (indirizzo git al posto di GitHub), `VOLTA_BETA_FIRMATARI`, `VOLTA_BETA_SISTEMA`,
  `VOLTA_BETA_NON_APRIRE=1`, più `VOLTA_AGENTE_PROVA` di `volta_mod.py`.

- **Guida e README dei tester** (`volta/beta/GUIDA.md`, `volta/beta/README.md`, 21/11/2026): prerequisiti,
  comando di una riga, permessi di macOS, cartella dei progetti, tasti presi, cosa funziona e cosa no,
  aggiornamenti, `volta-beta`, disinstallazione. Sono scritti in Italiano Tecnico Semplificato. Il caso VB06
  li lega agli script: ogni comando, percorso, tasto e frase fra accenti gravi deve stare in `installa.sh`,
  `disinstalla.sh`, `volta-beta` o `arturo/installa-herdr.sh`; la versione minima di Arturo e la fascia del
  riavvio notturno sono quelle delle costanti; nessun nome interno. Chi cambia un comando, un tasto o una
  costante aggiorna anche la guida, altrimenti VB06 esce rosso.

Banco: `python3 volta/test-volta-beta.py` (VB01-VB09, anche con `--avvelena`): casa finta, `gh`, `codesign`,
`curl` e `open` finti, il repository dei tester in una cartella git locale. Solo sul Mac. Sonda dal vero del
20/11/2026 sul Mac fisso: i prerequisiti passano tutti e l'installatore si ferma sull'accesso a un
repository che non esiste, senza scrivere niente. La prova intera è quella su utente pulito.

### La pubblicazione per i tester (#6217)

`python3 volta/pubblica-beta.py [--commit <commit>] [--prova]` porta build e mod nel repository dei tester.
Gira sul Mac che pubblica dal terzo LaunchAgent di `volta/volta-agente.sh`, `org.stellakamikaze.volta.beta`, ogni
giorno alle 6:30: un'ora dopo `volta-sync.sh`. Registro: `~/Library/Logs/volta-beta.log`.

- **Su `main`, solo i file ammessi.** La cartella `arturo/` e, alla radice, `installa.sh`, `disinstalla.sh`,
  `volta-beta`, `GUIDA.md` e `README.md` di `volta/beta/`. Vengono da `git archive <commit>`, mai dal disco.
  Il commit è quello dell'ultimo tag `volta-mod-<N>` firmato (#7404), oppure quello di `--commit`. Ogni altro file di `main` si toglie.
  Un giro senza differenze non salva niente.
- **Il tag del mod (#6244).** Sul commit di `main` va lo stesso `volta-mod-<N>` della fonte: il tag più alto
  di `origin` con la stessa cartella `arturo/`, verificato con le firme della copia di Volta installata su
  quel Mac (`~/.config/herdr-app/firme`, `VOLTA_FIRME`) e firmato di nuovo con `~/.ssh/volta-rilasci`. Mai
  con le firme del commit: le sceglie chi spinge, e la chiave vera rifirmava il suo tag (#7233, 5/12/2026,
  banco PB21). Senza l'elenco installato lo script si ferma. Se la cartella non ha ancora un tag firmato, lo script si ferma: prima va lanciato
  `volta/dirama.py`. Senza la chiave si ferma anche lui, perché senza tag i tester non prendono il mod.
- **La release `v<versione>`** porta la build del canale (`~/volta-canale`): il pacchetto, `latest.json` con
  versione e `sha256` e senza indirizzo, `changelog.md` se non è vuoto, `installa.sh`. Punta al commit di
  `main` appena pubblicato.
- **Lo script deve essere quello del commit (#6358).** Se `volta/pubblica-beta.py` che gira è una versione
  più vecchia di quella del commit da pubblicare, lo script si ferma prima di ogni altro passo: va portato il
  clone a quel commit (`python3 volta/firmato.py . --porta`), poi si rilancia. Il 22/11/2026 alle 6:30 il clone
  era a 5584231, rimasto alla corsa delle 5:30, e ha pubblicato 5425a8a senza il tag `volta-mod-1`: lo script
  vecchio non sapeva dei tag, e l'installazione dei tester si fermava. Il confronto è sul contenuto, così
  regge al ribasamento di `volta-sync.sh`; una copia fuori dalla cronologia del file gira e lo dice.
- **Si ferma senza scrivere niente** se: il canale non ha una build leggibile o il pacchetto non passa
  `pacco_buono`; `herdr-app check` boccia il mod; su `main` c'è un commit che non è suo (autore
  "Volta pubblicazione" e oggetto "Pubblicazione da volta <commit>"); il controllo dei nomi privati
  (`volta/igiene.py --repo <clone>`) è rosso o manca; `gh` manca o non dice se la release
  esiste; il pacchetto di una release nuova porta un host della tailnet o una casa `/Users/` (lo stesso
  `binario_pulito` di `--pubblico`: i tester sono fuori dalla rete; revisione del 5/12/2026, banco PB23). Il
  controllo dei nomi legge i file di `main`, il messaggio del commit e il changelog della release.
- **Non cancella e non riscrive.** Il push è senza forza. Una release che c'è già non si rifà: si
  sostituisce solo l'asset `installa.sh`, quando è cambiato, perché il comando di una riga lo scarica da lì.
- **`--prova`** fa tutti i controlli e dice cosa pubblicherebbe, senza push e senza toccare le release.
- **Ultima riga:** `VOLTA BETA OK`, `ALLINEATA`, `PROVA` o `ERRORE` (esce 1).
- **L'agente gira dentro `sandbox-exec`** con Documenti, Scrivania e Download negati, come `volta-sync.sh`.
- **Variabili:** `VOLTA_REPO`, `VOLTA_CANALE`, `VOLTA_BETA_REPO`, `VOLTA_BETA_SORGENTE` (un indirizzo git al
  posto di GitHub), `VOLTA_IGIENE`, più `VOLTA_GH` e `VOLTA_HERDR_APP` di `volta_mod.py`.
- **Un nome privato in `arturo/` ferma ogni pubblicazione**, finché non si toglie alla fonte. Il 21/11/2026 la
  sonda dal vero ha trovato un nome di macchina in un commento di `sessioni.js`, già tolto su `volta`.
- **`--pubblico` (F7, 29/11/2026)**, dalla punta di `origin/volta` o da `--commit`, pubblica nel repository pubblico (`VOLTA_PUBBLICO_REPO`, di serie
  `stellakamikaze/volta`) solo la release `v<versione>`: il pacchetto, `latest.json` con l'indirizzo assoluto
  del pacchetto (`.../releases/download/v<versione>/herdr-app-macos-aarch64.tar.gz`), `changelog.md` se non
  è vuoto e `install.sh`, l'installatore pubblico preso da `volta/install.sh` del commit (30/11/2026). Niente
  `main`, niente tag del mod, niente `installa.sh` dei tester. Il tag nasce sul ramo di serie del repository
  pubblico. Se la release c'è già, sostituisce solo l'asset `install.sh`, quando è cambiato. Restano i controlli
  dello script, della build, del mod e dei nomi privati (su `latest.json`, sul changelog e su `install.sh`).
  L'ultima riga comincia con `VOLTA PUBBLICO`. Nessun LaunchAgent lo lancia: il primo rilascio pubblico è una
  decisione di chi mantiene Volta (F9). Banchi PB17 e PB18.

Banco: PB08-PB12, PB15-PB18, PB20-PB23 in `volta/test-volta-pubblica.py` (repository git finti, `gh`, `herdr-app` e
controllo dei nomi finti; veleni con `--avvelena`) e VS13 in `volta/test-volta-sync.sh` (i tre LaunchAgent, con
`launchctl` finto).

## Nomi privati (F7, 30/11/2026)

Il repository è pubblico: codice, commenti, banchi e documenti non nominano persone, macchine, azienda o
servizi privati di chi mantiene Volta, né i suoi progetti. I banchi usano nomi di prova: le persone `ada` e
`dora`, le macchine `atelier`, `faro`, `imac`, `studio` e `torre`, progetti come `due-monti`, `tettorosso`,
`porto-ombra` e `sito-ab` (dal 30/11/2026 al posto dei progetti veri, #6915). Le eccezioni attese:

- `NOTICE`: il titolare del copyright. `THIRD-PARTY-NOTICES`: un omonimo, autore di una libreria.
- Due file di Herdr non toccati, per non portare conflitti al rebase: `defaults/frame/welcome/main.js` e
  `defaults/mods/machine-add/main.js` (un modello di Mac come tipo di computer). Sono le `ECCEZIONI` di
  `volta/igiene.py`.

I banchi che controllano i nomi li tengono solo come impronte sha256 del termine normalizzato (`PRIVATI` in
`volta/test-volta-beta.py`, `PERSONE` in `volta/test_herdr.py`), come `tests/igiene.py` di Arturo. I loro
veleni scrivono un nome finto, `NOME_FINTO`.

Il controllo dell'albero sta nel repository (F8 lotto 8, 30/11/2026): `volta/igiene.py`, copia di
`tests/igiene.py` di Arturo con in più l'elenco `PROGETTI` e le `ECCEZIONI`. Un termine nuovo di Arturo va
copiato anche qui, sempre come impronta (`python3 volta/igiene.py --impronta < file`).

- Il job `nomi-privati` di `.github/workflows/ci.yml` lo lancia su ogni pull request:
  file del commit di testa (`--commit`, mai la cartella di lavoro, dove restano i file della build) e
  messaggi dei commit della pull request.
- `volta/pubblica-beta.py` lo lancia sul clone prima di pubblicare (sezione precedente). `VOLTA_IGIENE`
  sceglie un altro script.
- In locale, prima del push: `python3 volta/igiene.py --repo .` (file e commit non ancora su un remoto).
- Banco: IG01-IG07 in `volta/test-volta-igiene.py`, con `--avvelena`.

## L'installatore pubblico (F7, 30/11/2026)

`volta/install.sh` installa Volta per chi non è tester, con una riga sola (la stessa del README):

    curl -fsSL https://github.com/stellakamikaze/volta/releases/latest/download/install.sh | sh

- Sta fra gli asset di ogni release del repository pubblico come `install.sh`: lo carica
  `volta/pubblica-beta.py --pubblico`, dal commit e mai dal disco (sezione precedente, banco PB18).
- Modello: `volta/beta/installa.sh` dei tester, senza `gh`, senza account GitHub e senza Arturo. Serve un Mac con
  processore Apple, gli strumenti da riga di comando di Apple, python3 3.8+ e Claude Code: quelli che mancano
  escono tutti insieme, col rimedio, e non si installa niente.
- Clona la sola cartella `arturo/` del repository pubblico al tag `volta-mod-<N>` più alto. Scarica l'app da
  `latest.json` del canale (`VOLTA_RELEASES_URL`, di serie le Releases del repository pubblico), con sha256 e
  firma controllati col requisito di `arturo/firme/volta-app.requisito`, senza quarantena, in
  `~/Applications/Volta.app`. Nessun `app_canale` né `app_specchio` in `arturo.json`.
- Poi: core di Herdr se manca, layout e mod con `installa-herdr.sh` in modo plugin, `volta_mod.py attiva` e
  `controlla --forza`, progetti in `~/Progetti` se non c'è già una scelta, apertura. Senza Arturo una riga dice
  cosa aggiunge e come si installa.
- Messaggi in italiano se `LC_ALL`, `LC_MESSAGES` o `LANG` comincia con `it`, altrimenti in inglese. Si rilancia
  senza danni.
- I tag `volta-mod-<N>` nel repository pubblico arrivano con F9: fino ad allora l'installatore si prova solo col
  banco.

Banco: VI01-VI09 in `volta/test-volta-install.py` (casa finta, canale `file://`, tag firmato con una chiave di
prova, `codesign` finto), con `--avvelena`. La CI (`volta.yml`) lancia `sh -n volta/install.sh` e il banco.

## Errori comuni

- NON affidare a `finally` lo sblocco di un flag nel mod: un'interruzione del tetto di QuickJS o un reload lo
  saltano, e il flag resta acceso per sempre. Usa l'ora dell'ultimo passo più una scadenza (`filaPasso` di
  `aperture.js`, #7296).
- NON eseguire il comando dentro la continuazione di un ciclo `for (;;) { await nextCommand(); ... }`: se il
  tetto lo interrompe, il ciclo muore e Cmd+N tace fino al reload. Affidalo a `cx.spawn` con
  `await cx.sleep(0)` prima (`barra.js`, `testata.js`, #7295, HZ248).
- NON cercare il pacchetto `gpui-shell` per provare il motore dei mod: si chiama `herdr-shell` (`crates/herdr-shell`)
  e sta nel workspace di Volta. Dopo `entra`: `bash volta/prova-build.sh cargo test --release --locked
  -p herdr-shell --lib -- quickjs:: materialize::element_registry`. Quei moduli, dove stanno le patch di
  Volta, girano anche in `ci.yml` (passo "Mod engine") e nella corsa notturna. `--release` riusa le dipendenze della
  build: in debug `target` cresce di oltre 4 GB.
- NON lanciare `volta/test_herdr.py` con il python3 3.9 di sistema: HZ23, HZ35 e HZ36 cadono su
  `write_text(newline=)`. Usa `/opt/homebrew/bin/python3.13`.
