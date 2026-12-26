#!/usr/bin/env python3
"""Banco di arturo/volta_mod.py su un repository git finto: niente rete, niente Volta vera.

  python3 volta/test-volta-mod.py              VM01-VM126 sullo script vero
  python3 volta/test-volta-mod.py --parte 1/3  un terzo dei casi: la CI lancia le tre parti insieme (16/12/2026)
  python3 volta/test-volta-mod.py --solo VM41,VM110   quei casi soli; con --avvelena, i loro veleni (#7828)
  python3 volta/test-volta-mod.py --avvelena   ogni veleno rompe una copia dello script: il suo caso deve uscire rosso

VM01 spento senza mod_sorgente: niente clone, exit 0
VM02 prima installazione: mod copiato, VERSIONE con l'impronta della cartella, layout, tema e lanciatore accanto
VM03 seconda corsa senza novità: ALLINEATO, il mod non viene riscritto
VM04 commit nuovo: AGGIORNATO, file nuovo presente, file tolto sparito, il mod di prima in volta-mod/prima
VM05 controllo del mod rosso: resta il mod di prima, la versione è rifiutata e non si riprova
VM06 repository irraggiungibile: exit 1, esito errore con giu_da, il mod resta
VM07 manuale: niente fetch; automatico lo riaccende
VM08 lucchetto preso: OCCUPATO, niente installazione; un lucchetto vecchio si ignora
VM09 rinomina rifiutata: i file si sostituiscono uno alla volta, main.js per ultimo, stesso risultato
VM10 installa --da: mod a mano con versione locale, che il controllo tiene per TENUTA_LOCALE ore e poi sostituisce
VM11 keys.json e arturo.json della persona restano com'erano
VM12 lo script si sostituisce solo con una copia che parte; la versione non cambia se il ramo viene ribasato
VM13 git parla con l'ssh che la macchina ha scelto (core.sshCommand), con BatchMode: su Windows quello di serie
     non vede l'agente dove sta la chiave
VM14 un controllo che non è girato (Volta non risponde, herdr-app assente) è un errore e si riprova al giro
     dopo; una versione bocciata davvero si riprova dopo RIPROVA_RIFIUTATA ore; un'installazione riuscita chiude il rifiuto
VM15 lo stato dice il vero anche con un mod a mano e con una versione rifiutata; installa --da rispetta il
     lucchetto, e una copia che si rompe lascia esito errore e lucchetto libero
VM16 la copia file per file che si rompe a metà rimette il mod di prima, intero; VERSIONE è l'ultimo file scritto
VM17 un lucchetto di git rimasto nel clone non blocca gli aggiornamenti: il clone si rifà
VM18 un lanciatore si sostituisce con una rinomina: chi lo sta leggendo tiene il file di prima
VM19 il LaunchAgent parte con /usr/bin/env python3, non col Python di chi l'ha acceso
VM20 un tasto di Arturo rimasto su un mod tolto (mod.open:arturo-progetti, -chrome, -stato) prende il comando
     della fonte a ogni installazione; un tasto che la persona usa per altro, un valore solo simile, un
     tasto che non è di Arturo e i tasti dell'altro sistema restano; senza tasti da riallineare keys.json
     non si riscrive
VM21 un git che non risponde scade davvero: git() torna 124 entro pochi secondi e chiude anche il figlio
     che git aveva lanciato (l'ssh), invece di lasciarlo vivo con l'uscita aperta; un git che risponde
     passa com'è, con uscita e codice
VM22 un clone da rifare con dentro file e cartelle di sola lettura (come gli oggetti di git su Windows) si
     toglie per intero e si rifà: prima restava a metà e ogni giro dava "already exists"
VM23 le immagini dei progetti: il controllo copia in immagini/ solo i WebP della fonte (niente prompt, niente
     prove), uguali byte per byte; una seconda corsa senza novità non riscrive niente
VM24 un WebP cambiato arriva (anche con la stessa dimensione), uno tolto dalla fonte sparisce, uno nuovo
     arriva; un file della cartella che non è un WebP resta
VM25 senza fonte, o con la fonte vuota, le immagini di prima restano; una copia che non riesce va nello
     stato ma non ferma l'aggiornamento del mod, e `immagini` da solo esce 1
VM26 installa --da porta anche le immagini, e `stato` dice l'esito della copia
VM27 core, plugin e app si aggiornano solo quando lancia il sistema (controlla --sistema, o il LaunchAgent):
     dal mod niente hc, niente plugin, niente programmi-stato.json
VM28 core: hc update --version <ultima> --json solo verso una versione più nuova del core che gira, mai
     --force; un core di Homebrew resta suo; un secondo giro entro l'ora non chiama hc
VM29 plugin: aggiornamenti.py applica del plugin installato, con ARTURO_ATTESA_MAX=0; una possibile
     compromissione resta compromessa e non si riprova per 24 ore; senza plugin non parte niente
VM30 app: herdr-app do app.update solo fra le 2 e le 6, a computer fermo da 30 minuti e con una versione
     scaricata (la ricevuta accanto al pacchetto); altrimenti resta l'esito di prima con il motivo dell'attesa
VM31 la prima volta Volta Celeste.app diventa Volta.app: pacchetto dal canale con sha256, firma e versione
     controllati, collegamento herdr-app spostato, il vecchio in volta-prima-<v>; senza app_canale in
     arturo.json aspetta; uno sha diverso, una firma rifiutata o un Volta.app già presente non toccano niente
VM32 senza immagini_genera in arturo.json il controllo non lancia niente e non scrive lo stato del generatore
VM33 con immagini_genera il controllo lancia il generatore staccato (sessione sua, ~ espansa) e non lo
     aspetta; immagini-genera.json e `stato` dicono il lancio
VM34 una voce che non è un elenco, o un generatore che non parte, va nello stato e non ferma il mod
VM37 la copia di Arturo che Volta legge (radice di arturo.json) va avanti con un fast-forward solo dal
     sistema; una seconda corsa è allineata; un file non tracciato non la ferma
VM38 un file tracciato modificato, un commit suo, un HEAD staccato o un ramo senza remoto la lasciano dov'è,
     con esito "ferma"
VM39 ~/.claude e una cartella dentro un altro repository non si toccano; senza radice vale il bin di
     arturo; senza voci è assente; core, plugin e copia girano ogni ora (un giro di un'ora fa riparte)
VM40 le tessere di ⌘T (#5371): la copia scrive immagini/elenco.json con gli slug arrivati, solo quando
     cambia e senza file a metà; il tasto che porta ancora arturo.volta-nuova passa al comando della fonte
     (arturo.casa), un tasto della persona che la fonte non nomina resta suo
VM41 una finestra di prova non scrive i file della vera (#5449): con HERDR_APP_HOME di serie (anche con la
     barra finale o con un passo indietro, che solo abspath riconosce) la cartella è ~/.cache/volta, con un'altra cartella di Herdr è <cartella>/cache/volta,
     VOLTA_CACHE vince; cache() di volta_mod.py e di volta_microfono.py e cacheVolta() di config.js (con
     node, se c'è) dicono lo stesso
VM42 un mod installato a mano tiene fermo `controlla` per le sue ore, non `controlla --forza` (volta/dirama.py la
     usa per portare una prova su tutte le macchine); un controllo già allineato riallinea i tasti (#5470)
VM43 il nome di un gruppo "Per progetto" apre /inizio solo per un progetto noto (progettoApribile di
     sessioni.js, con node se c'è): un worktree come "arturo-inizio-5465" no, un alias sì, senza elenco sì;
     l'intestazione di volta.js usa quel controllo
VM44 un progetto la cui scheda dice `macchina: [imac]` nasce sull'iMac quando "Nasce su" è su
     questa macchina; resta qui se la cartella c'è anche qui, se la macchina giusta non risponde o se la
     scheda non lo dice (macchinaDelProgetto di sessioni.js, con node se c'è; apri di aperture.js la usa)
VM45 il giro della sonda in volta.js riparte dopo un errore nella lettura dell'elenco: aggiorna e
     leggiSenzaFermarsi, presi dal file e lanciati con node se c'è, con una leggi che scoppia, lasciano
     inCorso falso, tengono l'errore in erroreLettura e il secondo giro parte (#5550)
VM46 i core di prova rimasti (prove di volta_mod.py, 14/11/2026): `prove` li elenca senza chiudere niente;
     `prove --chiudi` manda SIGTERM al core di prova vecchio e al suo hold, e lascia vivi il core default, un core di
     prova con un claude dentro, uno acceso da poco, uno senza socket leggibile, la sessione `lavoro` di chi usa
     HC_SESSION per sé (12/12/2026: solo i nomi che cominciano per hzp sono prove) e una riga che nomina solo
     --hc-launchd; il giro del sistema in programmi() chiude davvero
VM47 la telemetria di Herdr spenta (#5932, 17/11/2026): controlla e installa --da scrivono "telemetry": false in
     settings.json quando la voce manca (anche senza file), lasciano le altre voci, non riscrivono alla seconda
     corsa; un valore della persona e un file che non è JSON restano; src/telemetry.rs e src/feedback.rs non
     nominano telemetry.herdr.dev, src/settings.rs e le Impostazioni la tengono spenta quando manca la voce
VM35 i tasti di serie di Herdr in arturo/ (keys-herdr-macos.json, keys-herdr.json) sono uguali a defaults/:
     una copia rimasta indietro offrirebbe tasti che Herdr non ha più (#5369)
VM36 i tasti di serie che mancano a un keys.json scritto coi soli tasti di Arturo entrano, ⌘K entra se è
     libero, ⌘T passa alla sessione nuova solo se fa ancora la scheda di Herdr; ognuno si offre una volta
     sola (volta-mod/tasti-offerti.json): un tasto tolto o rimesso dalla persona resta com'è; senza
     keys.json non si scrive niente (#5369)
VM48 un giro della sonda che non torna (18/11/2026, 23:00) si lascia andare dopo due tetti: la barra riparte,
     un giro in corso da 30 s invece si aspetta, e il registro scrive "giro appeso"
VM49 in sandbox (VOLTA_SANDBOX) la copia di Arturo in Documenti si ferma col motivo, senza entrarci; fuori no
VM50 ogni attesa del mod ha il tetto del giro appeso (#6109): liberaAppese spegne un campo o una voce di mappa
     accesi da due tetti, e solo quelli; lascia spegne solo la sua; le note ripartono dopo un exec che non
     torna, e quello vecchio tornato tardi non spegne il nuovo; uno Sposta appeso libera la sessione e la coda;
     ogni campo di TETTI_ATTESE parte con l'ora e si spegne con lascia
VM51 lo specchio delle release (#6217, 20/11/2026): con app_specchio in arturo.json `specchio` porta con gh
     l'ultima release in <cache>/canale/app/<versione>/ e scrive latest.json con l'indirizzo file://, che si
     apre e ha lo sha atteso; il secondo giro è "allineato" e non riscarica il pacchetto; una release nuova
     entra e resta solo quella di prima; una più vecchia non entra; un pacchetto sparito torna; il giro dei
     programmi lo fa e `stato` lo mostra
VM52 lo specchio non si fida: sha256 diverso, percorso fuori posto, pacchetto senza Volta.app, versione che
     esce dalla cartella e gh che fallisce danno errore e lasciano lo specchio di prima; senza gh lo dice;
     senza app_specchio è spento, non chiama gh e non lascia traccia nello stato
VM53 una sorgente https di GitHub si clona con l'accesso di gh (#6217): clone e fetch portano davanti al comando
     l'aiutante `gh auth git-credential`, col vuoto prima che toglie quelli della macchina (git vero prende la
     credenziale da gh e non da un aiutante della macchina); senza gh resta il motivo di git più il rimedio;
     ssh, file e un altro sito girano com'erano
VM54 `disattiva` toglie il controllo orario e mette "manuale", le altre voci di arturo.json e il mod restano;
     dopo, controllo e giro del sistema non fanno niente; due volte non rompe; `attiva` riaccende
VM55 dove sta Arturo: `radice` di arturo.json, la voce `arturo`, ~/.claude/arturo/radice, installPath del
     plugin, il clone in ~/.claude (#7161), in quest'ordine, e `stato` lo dice; una copia git detta dal file del plugin non si porta avanti,
     quella di arturo.json sì; trova-progetti.md arriva accanto al mod e si aggiorna
VM56 il programma di Volta prima di herdr-app nel PATH (#6233, 20/11/2026): herdr_app() sceglie la Volta
     installata (Volta.app nelle Applicazioni della persona, Programs\\volta-celeste su Windows), poi herdr-app
     nel PATH, poi ~/.local/bin, e `stato` lo dice; con un Herdr nel PATH che boccia il mod, il controllo e
     il riavvio dell'app passano dalla Volta installata e l'altro non viene chiamato
VM57 i log dei LaunchAgent oltre VOLTA_LOG_MAX passano a <nome>.1.log e si svuotano sul posto (#6029): chi tiene
     il file aperto in coda scrive nel file vuoto; un log piccolo resta; al più LOG_TENUTI vecchi, il nuovo in .1
VM58 `diagnosi` scrive lo zip con versioni, stati, registro, errori a parte e coda dei log: un guasto provocato
     si ritrova, e non entrano segreti, email, la casa, sessioni.json né i valori delle impostazioni
VM100 nell'archivio di `diagnosi` progetti, cartelle e macchine sono etichette, le stesse in ogni file (#7503):
     campi del registro, errori, log, percorsi fuori dalla casa, con spazi, di Windows e nella forma -Users-…
VM101 errori.jsonl legge il giorno intero e ha un tetto per evento ed esito: i battiti e i giri parziali non
     coprono un guasto, e le righe tolte si contano
VM59 il controllo scrive il comando `volta` eseguibile: `volta stato` va a volta_mod.py, `volta status` a
     herdr-app, e un `volta` che non è suo resta com'è
VM60 il sonno del Mac non è un giro appeso (#6107): un salto dell'orologio fra due battiti va nel registro come
     "sonno" e non scavalca il giro né spegne un'attesa, nemmeno con cinque sonni corti di fila; il giro torna
     da sé e l'ora di partenza dell'attesa resta la sua. Da svegli i due tetti valgono come prima, anche dopo
     un sonno, e "giro appeso" e "attesa appesa" hanno il livello avviso
VM61 la firma dell'app per impronta (#6244, 21/11/2026): codesign riceve il requisito di
     arturo/firme/volta-app.requisito; un certificato col nome giusto e un'altra impronta, una firma ad hoc,
     nessuna firma o il file del requisito che manca non spostano niente; il controllo porta firme/ accanto
     al mod, e la copia installata le legge da lì
VM62 il mod arriva solo da un tag volta-mod-<N> firmato (#6244, 21/11/2026): un commit senza tag non arriva; un
     tag leggero, una chiave fuori elenco, un tag firmato ripubblicato con un altro nome, il tag più alto tolto,
     lo stesso N con un altro oggetto e un allowed_signers che manca danno "compromesso" e il mod resta; il
     primo rifiuto resta in `dal`; il tag buono chiude il rifiuto; senza tag è un errore che nomina dirama.py
VM63 su Windows ogni figlio di volta_mod.py parte con CREATE_NO_WINDOW e senza DETACHED_PROCESS, anche chi
     chiede DETACHED, e il generatore delle immagini nasce senza finestra (22/11/2026: l'attività oraria con
     pythonw apriva una finestra di Terminal per ogni git); altrove subprocess.Popen resta quello di Python.
     Nessun Python del mod lancia con DETACHED_PROCESS: Sposta apriva una finestra per ogni figlio (16/12/2026)
VM64 il giro di volta.js registra quanto ha aspettato exec ("giro exec") e quanto la lettura del file ("giro
     lettura"), a livello debug, prima del "giro"; anche quando exec scoppia (D3, 24/11/2026, con node)
VM65 dalla sandbox del controllo orario il core non si aggiorna (#6466, 24/11/2026): esito rimandato e la
     richiesta per l'agente del core, riscritta solo se cambia e tolta col core allineato
VM66 l'agente del core fuori fascia, o sul Mac col computer in uso, aspetta: niente update, la richiesta resta,
     e lo stato dice libero e da chi viene
VM67 di notte e a computer fermo l'agente del core aggiorna e toglie la richiesta; un core nuovo in sandbox è errore
VM68 attiva scrive l'agente del core senza sandbox, con WatchPaths sulla richiesta; disattiva lo toglie
VM69 col lucchetto dei programmi preso l'agente del core non lavora
VM70 l'agente del core lancia sempre python3, anche con l'aiutante Volta Core.app firmato accanto (#7847, 25/12/2026):
     il permesso Gestione app va al programma che launchd lancia, e python3 non lo deve avere
VM71 con l'aiutante firmato da un altro certificato, senza firma o assente, `hc update` lo lancia python3, e l'esito del
     core dice perché nel campo aiutante; codesign riceve il requisito di volta-core.requisito (#6466, 25/11/2026)
VM72 senza aiutante, il rifiuto "the way it was installed" di hc update dà "serve Gestione app", rc 1, la richiesta che
     resta e il gesto di reinstallare; un altro rifiuto resta errore
VM73 il "rimandato" del giro in sandbox non copre il rifiuto dell'agente verso la stessa versione (copre_agente);
     copre un esito buono e un rifiuto verso un'altra versione
VM74 (Mac) il controllo porta Volta Core.app accanto al mod: firmato, costruito dal main.c di adesso e senza python3
     dentro; senza richiesta esce 0, e non guarda HOME; il bundle mancante torna anche al giro ALLINEATO, e il bit di
     esecuzione perso si ripara
VM75 (Mac) un rifiuto mentre porta l'aiutante non fa fallire l'installazione del mod, lo dice, non lascia la copia
     a metà e lascia il bundle di prima
VM76 fuori dalla sandbox, col lucchetto dei programmi tenuto, l'agente del core non si riscrive né si ricarica; senza,
     un job di prima che lancia ancora l'aiutante si ricarica anche col file già giusto (#7847)
VM77 dalla sandbox, a core spento (socket assente o rimasto da un core caduto), il giro dei programmi e la diagnosi
     non chiamano hc, che avvierebbe il core in sandbox (#6740, 26/11/2026); a core acceso e fuori dalla
     sandbox hc server status resta
VM79 un canale in forma GitHub (<repo>/releases/latest/download, F7): file_canale legge latest.json lì e le note
     sotto il tag v<versione>, la versione del canale si legge e lo spostamento in Volta.app parte; la rete
     privata e il file:// dei tester tengono app/
VM80 occupato.json si riscrive dal mod anche quando esiste già (#7019): segnaOccupato passa a writeTextFile il
     testo letto, e un errore di scrittura lascia una riga nel registro e si riprova al battito dopoVM81 dentro conFoto schedeDi legge pannelli, terminali e chiavi condivise una volta per giro (#7020), una scheda
     tolta nel giro sparisce subito, fuori legge dal vivo; i giri di volta.js su ogni sessione usano conFotoVM82 il congedo automatico non sceglie niente finché le schede non sono lette (#7021, core muto dall'apertura)
VM83 la veglia di un aggancio con un'eccezione a metà toglie il segno "veglia", segna "fallito" e lo registra (#7023 S5)
VM84 la linea fra i core (4/12/2026): l'installazione scrive machine_timeout = 60 nel config.toml del core,
     prima della prima tabella, e non tocca un valore già scelto; i due agenti portano HC_RECONNECT_MS;
     il config va in XDG_CONFIG_HOME o ~/.config, su Windows in %APPDATA% (rev-5/12 n.27); la linea
     arriva anche con lo scarico fallito e con l'installazione a mano, e il plist herdr-core di servizi-gui.sh
     porta HC_RECONNECT_MS, perché al login il core parte prima del controllo (#7243); la linea arriva anche
     senza mod_sorgente e in modo manuale, e `hc connect` di src/hc.rs porta lo stesso valore (rev-5/12 n.24)
VM85 un pacchetto dell'app con un collegamento simbolico viene rifiutato prima dell'estrazione: il file
     scritto attraverso il collegamento non arriva fuori dalla cartella di lavoro (#7321)
VM86 (Mac) l'agente del core, fuori dalla sandbox, a core spento non chiama hc: `hc server status` lo
     riaccenderebbe, e un core fermato apposta tornava acceso entro un'ora; a core acceso lo status resta
VM87 un contorno() interrotto dopo lo scambio (volta.js uccide il controllo a 300 s) si rifà al giro ALLINEATO:
     layout e volta_mod.py tornano e contorno.json segna la versione; a contorno finito ALLINEATO non riscrive;
     un contorno che fallisce sempre lascia il giro ALLINEATO, senza segno, e si rifà tolto il guasto (rev-5/12 n.25)
VM88 un cambio di sorgente (`attiva` col repository dei tester, dove lo stesso volta-mod-<N> è firmato di nuovo)
     non è una compromissione: ALLINEATO e mod-tag.json con la sorgente nuova; sulla stessa sorgente lo stesso
     N con un altro oggetto resta COMPROMESSO; un N più basso su un'altra sorgente è un errore, non una compromissione,
     e il mod resta quello installato (rev-5/12 n.29)
VM89 su Windows (simulato con winreg e ctypes finti, gira su ogni sistema) HC_RECONNECT_MS scritta nel registro
     manda WM_SETTINGCHANGE "Environment" una volta; col valore già giusto niente scrittura e niente avviso,
     ma un valore già nel registro senza il segno dell'avviso lo riceve una volta (rev-5/12 n.40);
     machine_timeout va in %APPDATA%/herdr-core/config.toml e non in ~/.config (rev-5/12 n.27)
VM90 senza node nel PATH il banco esce rosso prima dei casi (rev-5/12 n.47): i casi dei moduli JS (VM81-VM83 e
     gli altri) uscirebbero verdi senza provare niente
VM91 i rami di linea_core() che il Banco salta con VOLTA_LINEA_PROVA (rev-5/12 n.49), con launchctl e registro
     finti: sul Mac setenv parte solo se getenv non dà LINEA_RIPROVA_MS, su Windows SetValueEx solo se il
     valore nell'utente è diverso
VM95 (con gpg) una firma GPG con una riga Comment "x\x1c-----BEGIN SSH SIGNATURE-----" è "compromesso": le
     righe si dividono solo su \n, come fa git (12/12/2026).
VM93 (con gpg) un tag firmato GPG col marcatore SSH scritto nel messaggio è "compromesso" (firma non SSH): conta
     l'ultimo marcatore, quello che git verifica (12/12/2026)
VM94 su Windows (simulato con ctypes.windll finto) il core si aggiorna solo a computer fermo da 30 minuti; nella
     sessione 0 o senza misura aspetta (12/12/2026)
VM96 un arturo.json che non si legge non è un arturo.json che manca (12/12/2026): attiva, disattiva, manuale e
     automatico si fermano con la riga dell'errore, il file resta com'è e una copia va in arturo.json.rotto-<data>,
     una sola per lo stesso testo; controlla dà "errore" col motivo e non SPENTO, e `stato` lo porta a Volta;
     un file vuoto vale come uno che manca
VM97 un mod bocciato si riprova subito se l'app è cambiata, se lo stato non dice quale app l'ha bocciato, o con
     --forza; con la stessa app no, e la versione dell'app si chiede solo quando c'è un rifiuto. `rifiutata_app`
     passa un errore di rete, e `rifiutata_da` resta il primo rifiuto finché un mod nuovo non entra (12/12/2026)
VM98 una sorgente https di GitHub senza gh: il consiglio di installarlo esce solo se GitHub ha chiesto un accesso
     (403, 404, repository non trovato), non con la rete giù (12/12/2026)
VM99 la seconda rinomina dello scambio che fallisce rimette il mod di prima, intero; i nanosecondi di ioreg diventano
     secondi di computer fermo, e senza la riga HIDIdleTime vale 0 (12/12/2026)
VM102 i terminali partono leggibili (#7503, 23/12/2026): controlla e installa --da scrivono in settings.json
     terminal_line_height 1.2 e minimum_contrast 4.5 solo dove la voce manca, una volta sola per computer: chi poi le
     toglie non le ritrova. Un valore della persona, anche 1, e un file che non è JSON restano
VM110 la copia file per file rotta da un file in uso (#6896, 25/12/2026; il rifiuto di Windows qui è simulato): gli
     altri file tornano quelli di prima e i nuovi spariscono, anche se quel file resta occupato; un file occupato per
     poco torna da sé; se uno non torna, l'errore dice quale
VM111 un lavoro di Volta cominciato durante il controllo del mod ferma lo scambio (#7080, 25/12/2026): controlla
     rimanda col mod di prima intero, installa --da aspetta e poi dice che Volta sta lavorando
VM112 un giro vivo tiene il suo lucchetto anche se sembra vecchio, come dopo un sonno del Mac a metà giro (#6899,
     25/12/2026): il secondo giro dice OCCUPATO, e a giro finito il lucchetto non torna
VM113 la cartella di Volta nella cache la legge solo la persona (#6899): nasce 700, e una nata aperta si chiude; anche
     quella degli handoff lì accanto (#7830)
VM114 il giro di core, plugin e app tiene il suo lucchetto dopo un sonno del Mac (#7830, 25/12/2026): un secondo giro,
     l'agente del core e il suo ricarico aspettano; quello di un giro morto si toglie
VM120 arturo.json ha uno scrittore solo (#7026, 25/12/2026): una voce che la persona salva mentre `manuale` o `attiva`
     riscrivono il file resta; senza niente da cambiare il file non si tocca; `config` legge le voci da stdin per gli
     installatori, scrive quelle di "se_manca" solo dove mancano, e con un file rotto esce 3 con riga e copia
VM125 un passo secondario che si rompe non ferma il giro (#7028, 25/12/2026): lo dicono l'uscita e `guasti` nello stato, e
     il mod si aggiorna; una firma estranea ferma il giro come prima, e un carattere fuori da cp1252 non fa cadere print
VM126 `specchio` da solo prende il lucchetto di programmi() (#7822, 25/12/2026): accanto a un giro vivo non scarica e non
     tocca programmi-stato.json; a giro finito funziona e lascia le voci degli altri
VM127 (Mac) l'aiutante del core, compilato da main.c con una casa e un hc di prova (#7847, 25/12/2026): lancia solo
     `hc update --version X --json` con l'ambiente suo, e scrive l'esito; con una versione storta, una richiesta assente,
     vecchia o che è un collegamento, un hc senza firma, di un altro o che è uno script non lancia niente
VM128 con l'aiutante firmato il giro dell'agente gli chiede l'aggiornamento (#7847): la sola versione nella richiesta, un
     job di launchd che lancia solo l'aiutante, niente hc update da python3; il suo rifiuto dà il gesto di accendere
     Volta Core; muto, con l'esito di un'altra versione o non caricato è errore; non lascia file né job
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import NIENTE_GPG, Salto, c_e_gpg, dichiara  # noqa: E402

SALTATI: dict = {}  # caso: motivo. Fuori dal conto dei verdi
A_META: set = set()  # i casi che girano senza la loro parte gpg

QUI = Path(__file__).resolve().parent
SCRIPT = QUI.parent / "arturo" / "volta_mod.py"
CASI = ["VM%02d" % i for i in range(1, 37)] + ["VM37", "VM38", "VM39", "VM40", "VM41", "VM42", "VM43", "VM44", "VM45", "VM46", "VM47", "VM48", "VM49", "VM50", "VM51", "VM52", "VM53", "VM54", "VM55", "VM56", "VM57", "VM58", "VM59", "VM60", "VM61", "VM62", "VM63", "VM64", "VM65", "VM66", "VM67", "VM68", "VM69", "VM70", "VM71", "VM72", "VM73", "VM74", "VM75", "VM76", "VM77", "VM78", "VM79", "VM80", "VM81", "VM82", "VM83", "VM84", "VM85", "VM86", "VM87", "VM88", "VM89", "VM90", "VM91", "VM92", "VM93", "VM94", "VM95", "VM96", "VM97", "VM98", "VM99", "VM100", "VM101", "VM102", "VM110", "VM111", "VM112", "VM113", "VM114", "VM120", "VM125", "VM126", "VM127", "VM128"]

# herdr-app finto: `check <cartella>` esce 1 se nella cartella c'è il file ROTTO, e segna la chiamata.
# `--version` risponde VM_HERDR_VERSIONE, e senza quella variabile fallisce: la versione si legge vuota.
# Con VM_HERDR=muta risponde come una Volta che non si fa trovare: il controllo non è girato.
HERDR_FINTO = r"""import os, sys
with open(os.environ["VM_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\n")
if sys.argv[1:] == ["--version"]:
    v = os.environ.get("VM_HERDR_VERSIONE")
    print("herdr-app " + v if v else "")
    sys.exit(0 if v else 1)
if os.environ.get("VM_LAVORO"):  # Volta comincia un congedo mentre il controllo gira
    with open(os.path.join(os.environ["VOLTA_CACHE"], "occupato.json"), "w", encoding="utf-8") as fh:
        fh.write('{"lavori": ["congedo"], "da": null}')
if os.environ.get("VM_HERDR") == "muta":
    print("herdr-app: isolated checker failed: checker job did not connect within 10 seconds")
    sys.exit(1)
sys.exit(1 if os.path.exists(os.path.join(sys.argv[2], "ROTTO")) else 0)
"""


def g(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=banco", "-c", "user.email=banco@example.invalid", *args],
                       cwd=str(cwd), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout.strip()


def niente_windows(perche: str) -> None:
    """Il caso prova una parte che su Windows non c'è: esce SALTATO col motivo, non verde né rosso (#6396)."""
    if os.name == "nt":
        raise Salto("su Windows " + perche)


class Banco:
    """Un repository finto con arturo/, una cartella di Volta di prova e lo script da provare."""

    def __init__(self, t: Path, script: Path):
        self.t, self.script = t, script
        self.repo = t / "repo"
        self.app = t / "app"
        self.cache = t / "cache"
        self.log = t / "herdr.log"
        finto = t / "herdr_finto.py"
        finto.write_text(HERDR_FINTO, encoding="utf-8")
        self.env = dict(os.environ, HERDR_APP_HOME=str(self.app), VOLTA_CACHE=str(self.cache), VM_LOG=str(self.log),
                        VOLTA_HERDR_APP=json.dumps([sys.executable, str(finto)]), VOLTA_NO_AGENTE="1",
                        VOLTA_IMMAGINI=str(t / "immagini-fonte"), VOLTA_LOGS=str(t / "logs"), VOLTA_BIN=str(t / "bin"),
                        VOLTA_REGISTRO=str(t / "reg"), VOLTA_LOG_DIR=str(t / "applog"),
                        XDG_CONFIG_HOME=str(t / "xdg"), APPDATA=str(t / "appdata"), VOLTA_LINEA_PROVA="1", VOLTA_LUCCHETTO_BATTE="0.4")
        self.env.pop("VOLTA_RINOMINA_NEGATA", None)
        a = self.repo / "arturo"
        (a / "mods/arturo").mkdir(parents=True)
        (a / "layouts").mkdir()
        (a / "themes").mkdir()
        (a / "mods/arturo/main.js").write_text("// uno\n", encoding="utf-8")
        (a / "mods/arturo/vecchio.js").write_text("// da togliere\n", encoding="utf-8")
        (a / "layouts/arturo.json").write_text("{}\n", encoding="utf-8")
        (a / "themes/arturo.json").write_text("{}\n", encoding="utf-8")
        (a / "volta-claude.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        shutil.copy2(str(script), str(a / "volta_mod.py"))
        (self.repo / "altro.txt").write_text("fuori dalla fonte\n", encoding="utf-8")
        g(self.repo.parent, "init", "-q", "-b", "volta", str(self.repo))
        g(self.repo, "config", "uploadpack.allowFilter", "true")
        # La firma del mod (#6244): una chiave di prova fatta al volo, e le firme della copia installata
        # (VOLTA_FIRME) con quella chiave e il requisito vero dell'app.
        self.chiave = t / "chiave-prova"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "banco", "-f", str(self.chiave)], check=True)
        self.firme = t / "firme"
        self.firme.mkdir()
        self.firmatari(self.chiave)
        shutil.copy2(str(SCRIPT.parent / "firme" / "volta-app.requisito"), str(self.firme / "volta-app.requisito"))
        self.env["VOLTA_FIRME"] = str(self.firme)
        self.n = 0
        self.salva("uno")
        self.app.mkdir()
        (self.app / "arturo.json").write_text(json.dumps({"base": "/x", "mod_sorgente": self.url()}), encoding="utf-8")
        (self.app / "keys.json").write_text('{"della":"persona"}', encoding="utf-8")

    def url(self) -> str:
        return self.repo.as_uri()

    def firmatari(self, *chiavi: Path) -> None:
        (self.firme / "volta.allowed_signers").write_text("".join(
            'banco namespaces="git" %s\n' % " ".join(c.with_name(c.name + ".pub").read_text(encoding="utf-8").split()[:2])
            for c in chiavi), encoding="utf-8")

    def tagga(self, chiave: Path | None = None, nome: str = "") -> str:
        """Il tag annotato volta-mod-<N+1> firmato sulla punta, come lo mette volta/dirama.py."""
        self.n += 1
        nome = nome or "volta-mod-%d" % self.n
        g(self.repo, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(chiave or self.chiave), "tag", "-s", "-m", nome, nome)
        return nome

    def salva(self, messaggio: str) -> None:
        g(self.repo, "add", "-A")
        g(self.repo, "commit", "-q", "-m", messaggio)
        self.tagga()

    def lancia(self, *args: str, **env: str) -> tuple[int, str]:
        if "HOME" in env:  # su Windows la casa è USERPROFILE: con la sola HOME un caso toccava ~/.claude vero (VM39)
            env.setdefault("USERPROFILE", env["HOME"])
        r = subprocess.run([sys.executable, str(self.script), *args], capture_output=True, text=True,
                           env={**self.env, **env}, timeout=120)
        return r.returncode, (r.stdout + r.stderr).strip()

    def mod(self) -> Path:
        return self.app / "mods/arturo"

    def versione(self) -> dict:
        try:
            return json.loads((self.mod() / "VERSIONE").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def stato(self) -> dict:
        try:
            return json.loads((self.cache / "mod-stato.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def controlli(self) -> int:
        return self.chiamate("check ")

    def chiamate(self, inizio: str) -> int:
        """Quante volte herdr-app è partito con quel comando."""
        return sum(r.startswith(inizio) for r in self.log.read_text(encoding="utf-8").splitlines()) if self.log.exists() else 0


def vm01(b: Banco):
    (b.app / "arturo.json").write_text('{"base": "/x"}', encoding="utf-8")
    rc, out = b.lancia("controlla")
    if rc != 0 or "SPENTO" not in out or (b.cache / "mod-git").exists() or b.mod().exists():
        return f"senza mod_sorgente: rc {rc}, {out}"


def vm02(b: Banco):
    rc, out = b.lancia("controlla")
    albero = g(b.repo, "rev-parse", "HEAD:arturo")
    v = b.versione()
    if rc != 0 or "AGGIORNATO" not in out:
        return f"prima installazione: rc {rc}, {out}"
    if v.get("versione") != albero or v.get("corta") != albero[:7] or not v.get("installato"):
        return f"VERSIONE {v}, attesa l'impronta {albero}"
    for f in ("mods/arturo/main.js", "layouts/arturo.json", "themes/arturo.json", "volta-claude", "volta_mod.py"):
        if not (b.app / f).is_file():
            return f"dopo la prima installazione manca {f}"
    if (b.cache / "mod-git/altro.txt").exists():
        return "il clone ha scaricato anche i file fuori dalla fonte"
    if b.controlli() != 1:
        return f"herdr-app check chiamato {b.controlli()} volte, attesa 1"


def vm03(b: Banco):
    b.lancia("controlla")
    prima = b.versione().get("installato")
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out or b.versione().get("installato") != prima or b.controlli() != 1:
        return f"seconda corsa: rc {rc}, {out}, controlli {b.controlli()}"
    if b.stato().get("esito") != "allineato":
        return f"stato {b.stato()}"


def vm04(b: Banco):
    b.lancia("controlla")
    (b.repo / "arturo/mods/arturo/main.js").write_text("// due\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/nuovo.js").write_text("// nuovo\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/vecchio.js").unlink()
    b.salva("due")
    rc, out = b.lancia("controlla")
    m = b.mod()
    if rc != 0 or "AGGIORNATO" not in out or (m / "main.js").read_text(encoding="utf-8") != "// due\n":
        return f"commit nuovo: rc {rc}, {out}"
    if not (m / "nuovo.js").exists() or (m / "vecchio.js").exists():
        return f"file dopo l'aggiornamento: {sorted(p.name for p in m.iterdir())}"
    if (b.app / "volta-mod/prima/arturo/main.js").read_text(encoding="utf-8") != "// uno\n":
        return "il mod di prima non sta in volta-mod/prima"
    if (b.app / "volta-mod/nuovo").exists():
        return "la copia di lavoro è rimasta in volta-mod/nuovo"
    if b.versione().get("versione") != g(b.repo, "rev-parse", "HEAD:arturo") or b.stato().get("esito") != "aggiornato":
        return f"VERSIONE o stato dopo l'aggiornamento: {b.versione()}, {b.stato()}"


def vm05(b: Banco):
    b.lancia("controlla")
    buona = b.versione()
    (b.repo / "arturo/mods/arturo/ROTTO").write_text("x", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/main.js").write_text("// rotto\n", encoding="utf-8")
    b.salva("rotto")
    rc, out = b.lancia("controlla")
    if rc != 1 or "RIFIUTATO" not in out:
        return f"mod rotto: rc {rc}, {out}"
    if b.versione() != buona or (b.mod() / "main.js").read_text(encoding="utf-8") != "// uno\n" or (b.mod() / "ROTTO").exists():
        return "un mod col controllo rosso ha preso il posto di quello buono"
    n = b.controlli()
    rc, out = b.lancia("controlla")
    if rc != 1 or "RIFIUTATA" not in out or b.controlli() != n:
        return f"la versione rifiutata è stata riprovata: rc {rc}, {out}"
    (b.repo / "arturo/mods/arturo/ROTTO").unlink()
    b.salva("riparato")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"dopo la riparazione: rc {rc}, {out}"


def vm06(b: Banco):
    b.lancia("controlla")
    buona = b.versione()
    shutil.move(str(b.repo), str(b.t / "repo-via"))
    rc, out = b.lancia("controlla")
    s = b.stato()
    if rc != 1 or "ERRORE" not in out or s.get("esito") != "errore" or not s.get("giu_da") or not s.get("motivo"):
        return f"repository sparito: rc {rc}, {out}, {s}"
    primo = s["giu_da"]
    b.lancia("controlla")
    if b.stato().get("giu_da") != primo:
        return "giu_da cambia a ogni errore: il mod non saprebbe da quanto manca il controllo"
    if b.versione() != buona:
        return "senza repository il mod è cambiato"
    shutil.move(str(b.t / "repo-via"), str(b.repo))
    rc, out = b.lancia("controlla")
    if rc != 0 or b.stato().get("giu_da"):
        return f"tornato il repository: rc {rc}, {out}, {b.stato()}"


def vm07(b: Banco):
    rc, out = b.lancia("manuale")
    rc2, out2 = b.lancia("controlla")
    if rc != 0 or rc2 != 0 or "MANUALE" not in out2 or b.mod().exists() or (b.cache / "mod-git").exists():
        return f"manuale: {out} / {out2}"
    b.lancia("automatico")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"automatico non riaccende: rc {rc}, {out}"
    if json.loads((b.app / "arturo.json").read_text(encoding="utf-8")).get("mod_sorgente") != b.url():
        return "manuale e automatico hanno perso la sorgente"


def vm08(b: Banco):
    l = b.cache / "mod.lucchetto"
    l.mkdir(parents=True)
    rc, out = b.lancia("controlla")
    if rc != 0 or "OCCUPATO" not in out or b.mod().exists():
        return f"lucchetto preso: rc {rc}, {out}"
    vecchio = time.time() - 3600
    os.utime(str(l), (vecchio, vecchio))
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or l.exists():
        return f"lucchetto vecchio: rc {rc}, {out}, resta {l.exists()}"


def vm09(b: Banco):
    b.lancia("controlla")
    (b.repo / "arturo/mods/arturo/main.js").write_text("// due\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/nuovo.js").write_text("// nuovo\n", encoding="utf-8")
    (b.repo / "arturo/mods/arturo/vecchio.js").unlink()
    b.salva("due")
    rc, out = b.lancia("controlla", VOLTA_RINOMINA_NEGATA="1")
    m = b.mod()
    if rc != 0 or "(file)" not in out:
        return f"rinomina rifiutata: rc {rc}, {out}"
    if (m / "main.js").read_text(encoding="utf-8") != "// due\n" or not (m / "nuovo.js").exists() or (m / "vecchio.js").exists():
        return f"un file alla volta: {sorted(p.name for p in m.iterdir())}"
    if [p.name for p in m.iterdir() if p.name.endswith(".nuovo")]:
        return "restano file .nuovo a metà"
    if b.versione().get("versione") != g(b.repo, "rev-parse", "HEAD:arturo"):
        return "VERSIONE non aggiornata nello scambio per file"
    if (b.app / "volta-mod/prima/arturo/main.js").read_text(encoding="utf-8") != "// uno\n":
        return "nello scambio per file il mod di prima non è stato tenuto"
    if (m / "main.js").stat().st_mtime < max(p.stat().st_mtime for p in m.iterdir() if p.name != "main.js" and p.name != "VERSIONE"):
        return "main.js non è l'ultimo file scritto: il mod ricaricherebbe a copia non finita"


def vm10(b: Banco):
    b.lancia("controlla")
    mano = b.t / "mano/arturo"
    (mano / "mods/arturo").mkdir(parents=True)
    (mano / "mods/arturo/main.js").write_text("// a mano\n", encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(mano))
    if rc != 0 or not str(b.versione().get("versione", "")).startswith("locale"):
        return f"installa --da: rc {rc}, {out}, {b.versione()}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "LOCALE" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// a mano\n":
        return f"il controllo ha sostituito un mod appena installato a mano: {out}"
    v = b.versione()
    v["installato"] = time.time() - 7 * 3600
    (b.mod() / "VERSIONE").write_text(json.dumps(v), encoding="utf-8")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// uno\n":
        return f"dopo le ore di tenuta il mod del repository non torna: {out}"
    rc, out = b.lancia("installa", "--da", str(b.t / "non-esiste"))
    if rc != 1:
        return f"installa da una cartella che non c'è: rc {rc}, {out}"


def vm11(b: Banco):
    b.lancia("controlla")
    if (b.app / "keys.json").read_text(encoding="utf-8") != '{"della":"persona"}':
        return "keys.json della persona è cambiato"
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    if c != {"base": "/x", "mod_sorgente": b.url()}:
        return f"arturo.json è cambiato: {c}"
    rc, out = b.lancia("attiva", "file:///altro", "--ramo", "prova")
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    if rc != 0 or c != {"base": "/x", "mod_sorgente": "file:///altro", "mod_ramo": "prova"}:
        return f"attiva: rc {rc}, {out}, {c}"


def vm12(b: Banco):
    b.lancia("controlla")
    buono = (b.app / "volta_mod.py").read_text(encoding="utf-8")
    albero = b.versione().get("versione")
    (b.repo / "arturo/volta_mod.py").write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
    b.salva("script rotto")
    rc, out = b.lancia("controlla")
    if rc != 0 or (b.app / "volta_mod.py").read_text(encoding="utf-8") != buono:
        return f"uno script che non parte ha sostituito quello buono: rc {rc}, {out}"
    # Un ramo ribasato: stessi file, commit diverso. Niente reinstallazione.
    g(b.repo, "reset", "-q", "--hard", "HEAD~1")
    g(b.repo, "commit", "-q", "--amend", "-m", "uno, riscritto")
    b.tagga()
    if g(b.repo, "rev-parse", "HEAD:arturo") != albero:
        return "il banco non ha ricostruito la stessa cartella"
    n = b.controlli()
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:  # dallo script rotto si torna al primo: una installazione
        return f"dopo il ritorno alla cartella di prima: rc {rc}, {out}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out or b.controlli() != n + 1:
        return f"un ramo riscritto con la stessa cartella ha fatto reinstallare: {out}"


def vm13(b: Banco):
    # Un ssh finto scelto con core.sshCommand: segna come è stato chiamato ed esce 1, come un accesso rifiutato.
    spia = b.t / "ssh-chiamato.txt"
    finto = b.t / "ssh_finto.py"
    finto.write_text("import sys\nopen(%r, 'a', encoding='utf-8').write(' '.join(sys.argv[1:]) + '\\n')\nsys.exit(1)\n"
                     % str(spia), encoding="utf-8")
    globale = b.t / "gitconfig"
    globale.write_text('[core]\n\tsshCommand = "\\"%s\\" \\"%s\\""\n'
                       % (Path(sys.executable).as_posix(), finto.as_posix()), encoding="utf-8")
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    c["mod_sorgente"] = "git@example.invalid:nessuno/niente.git"
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    env = {"GIT_CONFIG_GLOBAL": str(globale), "GIT_CONFIG_NOSYSTEM": "1"}
    rc, out = b.lancia("controlla", **env)
    chiamate = spia.read_text(encoding="utf-8") if spia.exists() else ""
    if rc != 1 or "BatchMode=yes" not in chiamate or "example.invalid" not in chiamate:
        return f"l'ssh di core.sshCommand non è stato usato: rc {rc}, {out}, chiamate {chiamate[:160]!r}"


def nuova_versione(b: Banco, testo: str, **file: str) -> None:
    (b.repo / "arturo/mods/arturo/main.js").write_text("// %s\n" % testo, encoding="utf-8")
    for nome, contenuto in file.items():
        (b.repo / "arturo/mods/arturo" / nome.replace("_", ".")).write_text(contenuto, encoding="utf-8")
    b.salva(testo)


def vm14(b: Banco):
    b.lancia("controlla")
    nuova_versione(b, "due")
    rc, out = b.lancia("controlla", VM_HERDR="muta")
    s = b.stato()
    if rc != 1 or "ERRORE" not in out or s.get("esito") != "errore" or "rifiutata" in s:
        return f"Volta che non risponde al controllo: rc {rc}, {out}, {s}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"dopo un controllo non girato la versione non si riprova: rc {rc}, {out}"
    nuova_versione(b, "tre")
    rc, out = b.lancia("controlla", VOLTA_HERDR_APP=json.dumps([str(b.t / "non-c-e")]))
    s = b.stato()
    if rc != 1 or s.get("esito") != "errore" or "rifiutata" in s:
        return f"herdr-app assente: rc {rc}, {out}, {s}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"dopo herdr-app assente la versione non si riprova: rc {rc}, {out}"
    # Un rifiuto vero scade: dopo RIPROVA_RIFIUTATA ore il controllo si rifà.
    nuova_versione(b, "rotto", ROTTO="x")
    rc, out = b.lancia("controlla")
    s = b.stato()
    if rc != 1 or "RIFIUTATO" not in out or not s.get("rifiutata") or not s.get("rifiutata_il"):
        return f"mod bocciato: rc {rc}, {out}, {s}"
    n = b.controlli()
    b.lancia("controlla")
    if b.controlli() != n:
        return "una versione appena bocciata è stata riprovata subito"
    s = b.stato()
    s["rifiutata_il"] = time.time() - 25 * 3600
    (b.cache / "mod-stato.json").write_text(json.dumps(s), encoding="utf-8")
    b.lancia("controlla")
    if b.controlli() != n + 1:
        return "dopo 25 ore la versione bocciata non è stata riprovata"
    (b.repo / "arturo/mods/arturo/ROTTO").unlink()
    b.salva("riparato")
    rc, out = b.lancia("controlla")
    if rc != 0 or "rifiutata" in b.stato():
        return f"un'installazione riuscita non chiude il rifiuto: rc {rc}, {out}, {b.stato()}"


def vm15(b: Banco):
    b.lancia("controlla")
    mano = b.t / "mano/arturo"
    (mano / "mods/arturo").mkdir(parents=True)
    (mano / "mods/arturo/main.js").write_text("// a mano\n", encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(mano))
    s = b.stato()
    if rc != 0 or s.get("esito") != "locale" or not s.get("fino"):
        return f"dopo installa --da lo stato non dice locale: rc {rc}, {out}, {s}"
    (b.cache / "mod-stato.json").write_text(json.dumps({"esito": "allineato", "controllato": 1.0}), encoding="utf-8")
    b.lancia("controlla")
    s = b.stato()
    if s.get("esito") != "locale" or s.get("controllato", 0) < time.time() - 60:
        return f"il controllo che tiene un mod a mano non scrive lo stato: {s}"
    # Lucchetto preso: installa --da aspetta il suo turno.
    l = b.cache / "mod.lucchetto"
    l.mkdir()
    (mano / "mods/arturo/main.js").write_text("// a mano, due\n", encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(mano))
    if rc != 1 or "OCCUPATO" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// a mano\n":
        return f"installa --da col lucchetto preso: rc {rc}, {out}"
    l.rmdir()
    # Una copia che si rompe: esito errore, lucchetto libero, niente cartella di lavoro.
    rc, out = b.lancia("installa", "--da", str(mano), VOLTA_RINOMINA_NEGATA="1", VOLTA_COPIA_ROTTA="main.js")
    s = b.stato()
    if rc != 1 or s.get("esito") != "errore" or l.exists() or (b.app / "volta-mod/nuovo").exists():
        return f"installa --da con la copia rotta: rc {rc}, {out}, {s}, lucchetto {l.exists()}"
    # Una versione rifiutata: lo stato segue ogni giro.
    v = b.versione()
    v["installato"] = time.time() - 7 * 3600
    (b.mod() / "VERSIONE").write_text(json.dumps(v), encoding="utf-8")
    nuova_versione(b, "rotto", ROTTO="x")
    b.lancia("controlla")
    s = b.stato()
    s["controllato"] = 1.0
    (b.cache / "mod-stato.json").write_text(json.dumps(s), encoding="utf-8")
    rc, out = b.lancia("controlla")
    s = b.stato()
    if "RIFIUTATA" not in out or s.get("esito") != "rifiutato" or s.get("controllato", 0) < time.time() - 60 or not s.get("motivo"):
        return f"il giro su una versione rifiutata non scrive lo stato: {out}, {s}"


def vm16(b: Banco):
    b.lancia("controlla")
    prima = b.versione()
    nuova_versione(b, "due", alfa_js="// alfa\n", nuovo_js="// nuovo\n")
    rc, out = b.lancia("controlla", VOLTA_RINOMINA_NEGATA="1", VOLTA_COPIA_ROTTA="nuovo.js")
    m = b.mod()
    s = b.stato()
    if rc != 1 or s.get("esito") != "errore":
        return f"copia rotta a metà: rc {rc}, {out}, {s}"
    if b.versione() != prima or (m / "main.js").read_text(encoding="utf-8") != "// uno\n":
        return f"dopo la copia rotta il mod non è quello di prima: {b.versione()}"
    if (m / "alfa.js").exists() or not (m / "vecchio.js").exists():
        return f"dopo la copia rotta restano file della versione nuova: {sorted(p.name for p in m.iterdir())}"
    if (b.app / "volta-mod/nuovo").exists():
        return "la copia di lavoro è rimasta in volta-mod/nuovo"
    rc, out = b.lancia("controlla", VOLTA_RINOMINA_NEGATA="1")
    if rc != 0 or "AGGIORNATO" not in out or (m / "main.js").read_text(encoding="utf-8") != "// due\n":
        return f"il giro dopo non installa: rc {rc}, {out}"
    if (m / "VERSIONE").stat().st_mtime_ns < (m / "main.js").stat().st_mtime_ns:
        return "VERSIONE è scritta prima di main.js: una copia rotta a metà si dichiarerebbe nuova"


def vm17(b: Banco):
    b.lancia("controlla")
    (b.cache / "mod-git/.git/index.lock").write_text("", encoding="utf-8")
    nuova_versione(b, "due")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// due\n":
        return f"con index.lock rimasto nel clone: rc {rc}, {out}"
    if (b.cache / "mod-git/.git/index.lock").exists():
        return "il clone col lucchetto rimasto non è stato rifatto"


def vm18(b: Banco):
    niente_windows("un file aperto non si sostituisce con una rinomina: sostituisci() lì copia sul posto")
    b.lancia("controlla")
    lanciatore = b.app / "volta-claude"
    with open(lanciatore, encoding="utf-8") as aperto:
        inode = os.fstat(aperto.fileno()).st_ino
        (b.repo / "arturo/volta-claude.sh").write_text("#!/bin/sh\necho nuovo\n", encoding="utf-8")
        nuova_versione(b, "due")
        rc, out = b.lancia("controlla")
        if rc != 0 or "nuovo" not in lanciatore.read_text(encoding="utf-8"):
            return f"il lanciatore nuovo non è arrivato: rc {rc}, {out}"
        if aperto.read() != "#!/bin/sh\n":
            return "chi teneva aperto il lanciatore di prima ne legge uno cambiato sotto i piedi"
        if lanciatore.stat().st_ino == inode:
            return "il lanciatore è stato sovrascritto sul posto: una shell che lo esegue leggerebbe pezzi del nuovo"
    if [p.name for p in b.app.iterdir() if p.name.endswith(".nuovo")]:
        return "restano file .nuovo accanto ai lanciatori"


def vm19(b: Banco):
    dove = b.t / "agenti"
    rc, out = b.lancia("attiva", b.url(), VOLTA_AGENTE_PROVA=str(dove))
    plist = dove / "org.stellakamikaze.volta.mod.plist"
    testo = plist.read_text(encoding="utf-8") if plist.exists() else ""
    if rc != 0 or "<string>/usr/bin/env</string><string>python3</string>" not in testo:
        return f"il LaunchAgent non parte con /usr/bin/env python3: rc {rc}, {out}, {testo[:200]!r}"
    if "python@" in testo or "<string>%s</string>" % sys.executable in testo:
        return "il LaunchAgent punta al Python di chi l'ha acceso"
    if str(b.app / "volta_mod.py") not in testo or "<string>controlla</string>" not in testo:
        return f"il LaunchAgent non lancia volta_mod.py controlla: {testo[:300]!r}"
    # la sandbox del 19/11/2026: Documenti negato, così da launchd nessun dialogo dei permessi
    if "<string>/usr/bin/sandbox-exec</string>" not in testo or '%s/Documents"' % os.path.realpath(str(Path.home())) not in testo:
        return f"il LaunchAgent non gira in sandbox con Documenti negato: {testo[:400]!r}"
    if "<key>VOLTA_SANDBOX</key><string>1</string>" not in testo:
        return "il LaunchAgent non dice allo script che gira in sandbox"
    import plistlib  # noqa: PLC0415
    try:
        plistlib.loads(testo.encode())
    except Exception as e:  # noqa: BLE001
        return f"il plist del LaunchAgent non è valido: {e}"


def vm20(b: Banco):
    a = b.repo / "arturo"
    mac = {"cmd-o": "arturo.apri", "cmd-t": "arturo.volta-nuova", "cmd-shift-n": "arturo.nota", "cmd-shift-e": "arturo.note",
           "cmd-shift-down": "agent.next"}
    altri = {"ctrl-shift-a": "arturo.apri", "ctrl-shift-t": "arturo.volta-nuova", "ctrl-shift-m": "arturo.nota",
             "ctrl-shift-i": "arturo.note", "ctrl-shift-down": "agent.next"}
    (a / "keys.json").write_text(json.dumps({"global": mac}), encoding="utf-8")
    (a / "keys-ctrl.json").write_text(json.dumps({"global": altri}), encoding="utf-8")
    b.salva("tasti")
    miei, non_miei = (mac, altri) if sys.platform == "darwin" else (altri, mac)
    apri, nuova, nota, note, giu = list(miei)
    straniero = list(non_miei)[0]
    prima = {"global": {apri: "mod.open:arturo-progetti", nuova: "pane.split:right", nota: "mod.open:arturo-chrome",
                        note: "mod.open:arturo-stato", giu: "mod.open:arturo-stato-mio", "f5": "mod.open:arturo-progetti",
                        straniero: "mod.open:arturo-chrome"},
             "terminal": {apri: "mod.open:arturo-stato"}}
    (b.app / "keys.json").write_text(json.dumps(prima), encoding="utf-8")
    rc, out = b.lancia("controlla")
    if rc != 0:
        return f"controlla: rc {rc}, {out}"
    attesi = json.loads(json.dumps(prima))
    attesi["global"].update({apri: miei[apri], nota: miei[nota], note: miei[note]})
    avuti = json.loads((b.app / "keys.json").read_text(encoding="utf-8"))
    for k in sorted(set(attesi["global"]) | set(avuti.get("global", {}))):
        if avuti.get("global", {}).get(k) != attesi["global"].get(k):
            return f"tasto {k}: {avuti.get('global', {}).get(k)}, atteso {attesi['global'].get(k)}"
    if avuti != attesi:
        return f"keys.json fuori dai tasti di Arturo è cambiato: {avuti}"
    # senza tasti da riallineare il file della persona resta byte per byte, anche a un'installazione nuova
    strano = '{"global":   {"%s": "arturo.apri", "f5": "mio"}}' % apri
    (b.app / "keys.json").write_text(strano, encoding="utf-8")
    (a / "mods/arturo/main.js").write_text("// due\n", encoding="utf-8")
    b.salva("due")
    rc, out = b.lancia("controlla")
    if rc != 0 or b.stato().get("esito") != "aggiornato":
        return f"seconda installazione: rc {rc}, {b.stato().get('esito')}, {out}"
    if (b.app / "keys.json").read_text(encoding="utf-8") != strano:
        return "keys.json riscritto senza un tasto da riallineare"
    # installa --da fa lo stesso
    (b.app / "keys.json").write_text(json.dumps({"global": {apri: "mod.open:arturo-stato"}}), encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0:
        return f"installa --da: rc {rc}, {out}"
    if json.loads((b.app / "keys.json").read_text(encoding="utf-8")) != {"global": {apri: miei[apri]}}:
        return "installa --da non riallinea il tasto rimasto su un mod tolto"
    # un tasto nuovo del giro fra le sessioni entra se è libero, mai sopra un tasto che la persona usa
    giro = {"cmd-down": "arturo.volta-giro-avanti", "cmd-up": "arturo.volta-giro-indietro"}
    (a / "keys.json").write_text(json.dumps({"global": {**mac, **giro}}), encoding="utf-8")
    (a / "keys-ctrl.json").write_text(json.dumps({"global": {**altri, **giro}}), encoding="utf-8")
    b.salva("giro")
    (b.app / "keys.json").write_text(json.dumps({"global": {apri: miei[apri], "cmd-up": "mio"}}), encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))  # dopo un'installazione a mano controlla aspetta sei ore
    if rc != 0:
        return f"installa --da col giro: rc {rc}, {out}"
    avuti = json.loads((b.app / "keys.json").read_text(encoding="utf-8"))
    if avuti != {"global": {apri: miei[apri], "cmd-up": "mio", "cmd-down": giro["cmd-down"]}}:
        return f"i tasti del giro non entrano solo dove il tasto è libero: {avuti}"
    # su Windows gli stessi gesti del Mac: Ctrl+↓ e Ctrl+↑ girano, Ctrl+W chiude col congedo (12/11 sera);
    # ⌘W e Ctrl+W fanno arturo.volta-chiudi: la sessione davanti esce subito da elenco e giro (12/11 notte)
    win = json.loads((SCRIPT.parent / "keys-ctrl.json").read_text(encoding="utf-8")).get("global", {})
    voluti = {"ctrl-down": "arturo.volta-giro-avanti", "ctrl-up": "arturo.volta-giro-indietro", "ctrl-w": "arturo.volta-chiudi"}
    if {k: win.get(k) for k in voluti} != voluti:
        return f"keys-ctrl.json non ha i tasti di Windows del giro e della chiusura: {win}"
    mac_vero = json.loads((SCRIPT.parent / "keys.json").read_text(encoding="utf-8")).get("global", {})
    if mac_vero.get("cmd-w") != "arturo.volta-chiudi":
        return f"keys.json non dà ⌘W ad arturo.volta-chiudi: {mac_vero.get('cmd-w')}"
    # il tasto di chiusura prende il tab.close di Herdr anche dove il registro segna già quel tasto (Windows,
    # dove Ctrl+W era tab.close di TASTI_NUOVI), e una volta sola: rimesso a tab.close dalla persona resta suo
    w = "cmd-w" if sys.platform == "darwin" else "ctrl-w"
    (a / "keys.json").write_text(json.dumps({"global": {**mac, **giro, "cmd-w": "arturo.volta-chiudi"}}), encoding="utf-8")
    (a / "keys-ctrl.json").write_text(json.dumps({"global": {**altri, **giro, "ctrl-w": "arturo.volta-chiudi"}}), encoding="utf-8")
    b.salva("chiudi")
    registro = b.app / "volta-mod" / "tasti-offerti.json"
    registro.write_text(json.dumps({"tasti": sorted(set(json.loads(registro.read_text(encoding="utf-8")).get("tasti", [])) | {f"global {w}"})}), encoding="utf-8")
    (b.app / "keys.json").write_text(json.dumps({"global": {apri: miei[apri], w: "tab.close"}}), encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0:
        return f"installa --da con la chiusura: rc {rc}, {out}"
    if json.loads((b.app / "keys.json").read_text(encoding="utf-8")).get("global", {}).get(w) != "arturo.volta-chiudi":
        return f"{w} non passa da tab.close ad arturo.volta-chiudi: {(b.app / 'keys.json').read_text(encoding='utf-8')}"
    (b.app / "keys.json").write_text(json.dumps({"global": {apri: miei[apri], w: "tab.close"}}), encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if json.loads((b.app / "keys.json").read_text(encoding="utf-8")).get("global", {}).get(w) != "tab.close":
        return f"{w} rimesso a tab.close dalla persona torna ad arturo.volta-chiudi"
    # la sessione che ti aspetta prende l'agent.next di Herdr, anche dove il registro segna già quel tasto
    # come tasto di serie; un tasto che la persona ha dato ad altro resta suo
    (a / "keys.json").write_text(json.dumps({"global": {**mac, giu: "arturo.volta-aspetta", "cmd-]": "arturo.volta-aspetta"}}), encoding="utf-8")
    (a / "keys-ctrl.json").write_text(json.dumps({"global": {**altri, giu: "arturo.volta-aspetta", "cmd-]": "arturo.volta-aspetta"}}), encoding="utf-8")
    registro.write_text(json.dumps({"tasti": sorted(set(json.loads(registro.read_text(encoding="utf-8")).get("tasti", [])) | {f"global {giu}"})}), encoding="utf-8")
    (b.app / "keys.json").write_text(json.dumps({"global": {giu: "agent.next", "cmd-]": "mio"}}), encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    avuti = json.loads((b.app / "keys.json").read_text(encoding="utf-8")).get("global", {})
    if (avuti.get(giu), avuti.get("cmd-]")) != ("arturo.volta-aspetta", "mio"):
        return f"{giu} non passa da agent.next ad arturo.volta-aspetta: rc {rc}, {avuti}"


# Un git finto che non risponde: lancia un figlio che eredita l'uscita (come l'ssh di un fetch) e resta lì.
GIT_MUTO = r"""import os, subprocess, sys, time
if sys.argv[1:2] == ["config"]:
    sys.exit(1)
if sys.argv[1:2] == ["version"]:
    print("git finto 1")
    sys.stderr.write("avviso\n")
    sys.exit(0 if len(sys.argv) == 2 else 3)
p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(40)"])
with open(os.environ["VM_NIPOTE"], "w") as fh:
    fh.write(str(p.pid))
time.sleep(40)
"""
PROVA_GIT = """import json, sys, time
sys.path.insert(0, sys.argv[1])
import volta_mod
t0 = time.time()
rc, out = volta_mod.git(["fetch"], timeout=2)
print(json.dumps({"rc": rc, "out": out, "secondi": time.time() - t0, "buono": volta_mod.git(["version"]), "storto": volta_mod.git(["version", "x"])}))
"""


def vivo(pid: int) -> bool:
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True, text=True)
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def vm21(b: Banco):
    finto = b.t / "git_muto.py"
    finto.write_text(GIT_MUTO, encoding="utf-8")
    nipote = b.t / "nipote.pid"
    env = {**b.env, "VOLTA_GIT": json.dumps([sys.executable, str(finto)]), "VM_NIPOTE": str(nipote)}
    pid = 0
    try:
        try:
            r = subprocess.run([sys.executable, "-c", PROVA_GIT, str(b.script.parent)], capture_output=True, text=True, env=env, timeout=25)
        except subprocess.TimeoutExpired:
            return "git() non torna quando git non risponde: resta appeso oltre il suo tempo"
        finally:
            if nipote.exists():
                pid = int(nipote.read_text() or 0)
        if r.returncode != 0:
            return f"git() non gira: {(r.stderr or r.stdout).strip()[-200:]}"
        d = json.loads(r.stdout.strip().splitlines()[-1])
        if d["rc"] != 124 or "non ha risposto in 2 s" not in d["out"]:
            return f"git scaduto: rc {d['rc']}, {d['out']}"
        if d["secondi"] > 12:
            return f"git() ha aspettato {d['secondi']:.0f} secondi dopo un tempo di 2"
        if d["buono"] != [0, "git finto 1"] or d["storto"] != [3, "avviso"]:
            return f"un git che risponde non passa com'è: {d['buono']}, {d['storto']}"
        if not pid:
            return "il git finto non ha lanciato il figlio"
        fine = time.time() + 5
        while vivo(pid) and time.time() < fine:
            time.sleep(0.2)
        if vivo(pid):
            return "il figlio di git è rimasto vivo dopo la scadenza"
    finally:
        if pid and vivo(pid):
            try:
                os.kill(pid, 9)
            except OSError:
                pass


def vm22(b: Banco):
    b.lancia("controlla")
    git_dir = b.cache / "mod-git/.git"
    (git_dir / "index.lock").write_text("", encoding="utf-8")
    chiusa = git_dir / "sola-lettura"
    chiusa.mkdir()
    (chiusa / "oggetto").write_text("x", encoding="utf-8")
    os.chmod(chiusa / "oggetto", 0o444)
    os.chmod(chiusa, 0o555)
    try:
        nuova_versione(b, "due")
        rc, out = b.lancia("controlla")
        if rc != 0 or "AGGIORNATO" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// due\n":
            return f"un clone con file di sola lettura non si rifà: rc {rc}, {out[-200:]}"
        if chiusa.exists() or (git_dir / "index.lock").exists():
            return "il clone di prima non è stato tolto per intero"
    finally:
        if chiusa.exists():
            os.chmod(chiusa, 0o755)


def fonte_immagini(b: Banco, **file: bytes) -> Path:
    """La cartella dei WebP della config, con dentro i file dati, più un prompt e una prova da non copiare."""
    f = b.t / "immagini-fonte"
    (f / "prove").mkdir(parents=True, exist_ok=True)
    for nome, dati in file.items():
        (f / (nome + ".webp")).write_bytes(dati)
        os.utime(f / (nome + ".webp"), (1767225600, 1767225600))  # 1/1/2026: una data diversa da quella della copia
    (f / "arturo.prompt.txt").write_text("prompt\n", encoding="utf-8")
    (f / "prove/prova.webp").write_bytes(b"prova")
    return f


def stato_immagini(b: Banco) -> dict:
    try:
        return json.loads((b.cache / "immagini-stato.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def vm23(b: Banco):
    f = fonte_immagini(b, arturo=b"uno", celestina=b"due-due", **{"sei-ore": b"tre"})
    rc, out = b.lancia("controlla")
    arrivo = b.app / "immagini"
    if rc != 0 or "AGGIORNATO" not in out or "IMMAGINI: 3 copiate" not in out:
        return f"prima copia: rc {rc}, {out[-200:]}"
    if sorted(p.name for p in arrivo.iterdir()) != ["arturo.webp", "celestina.webp", "elenco.json", "sei-ore.webp"]:
        return f"in immagini/ c'è {sorted(p.name for p in arrivo.iterdir())}, attesi solo i tre WebP e l'elenco (VM40)"
    if (arrivo / "celestina.webp").read_bytes() != b"due-due":
        return "il WebP copiato non è uguale alla fonte"
    s = stato_immagini(b)
    if s.get("esito") != "ok" or s.get("copiate") != 3 or s.get("totale") != 3:
        return f"immagini-stato.json dice {s}"
    prima = (arrivo / "arturo.webp").stat().st_mtime_ns
    time.sleep(1.1)
    rc, out = b.lancia("controlla")
    if rc != 0 or "IMMAGINI" in out or stato_immagini(b).get("copiate") != 0:
        return f"seconda corsa senza novità: rc {rc}, {out[-200:]}, stato {stato_immagini(b)}"
    if (arrivo / "arturo.webp").stat().st_mtime_ns != prima:
        return "un WebP uguale è stato riscritto"
    if (f / "arturo.webp").read_bytes() != b"uno":
        return "la fonte è cambiata"


def vm24(b: Banco):
    f = fonte_immagini(b, arturo=b"uno", celestina=b"due", vecchio=b"via")
    b.lancia("controlla")
    arrivo = b.app / "immagini"
    (arrivo / "LEGGIMI.txt").write_text("della persona\n", encoding="utf-8")
    time.sleep(1.1)
    (f / "arturo.webp").write_bytes(b"uno, rifatta")
    (f / "celestina.webp").write_bytes(b"tre")  # stessa dimensione, data nuova
    (f / "vecchio.webp").unlink()
    (f / "nuovo.webp").write_bytes(b"nuovo")
    rc, out = b.lancia("immagini")
    if rc != 0 or "IMMAGINI: 3 copiate, 1 tolte, 3 in tutto" not in out:
        return f"immagini cambiate: rc {rc}, {out[-200:]}"
    if (arrivo / "arturo.webp").read_bytes() != b"uno, rifatta" or (arrivo / "celestina.webp").read_bytes() != b"tre":
        return "un WebP cambiato nella fonte non è arrivato"
    if (arrivo / "vecchio.webp").exists() or not (arrivo / "nuovo.webp").is_file():
        return "un WebP tolto è rimasto o uno nuovo non è arrivato"
    if not (arrivo / "LEGGIMI.txt").is_file():
        return "la copia ha tolto un file che non è un WebP"


def vm25(b: Banco):
    arrivo = b.app / "immagini"
    arrivo.mkdir(parents=True)
    (arrivo / "arturo.webp").write_bytes(b"di prima")
    rc, out = b.lancia("immagini")
    if rc != 0 or not (arrivo / "arturo.webp").is_file() or stato_immagini(b).get("esito") != "nessuna fonte":
        return f"senza fonte: rc {rc}, {out}, stato {stato_immagini(b)}"
    (b.t / "immagini-fonte").mkdir()
    rc, out = b.lancia("controlla")
    if rc != 0 or not (arrivo / "arturo.webp").is_file() or stato_immagini(b).get("esito") != "fonte vuota":
        return f"con la fonte vuota le immagini di prima sono sparite: rc {rc}, {out[-200:]}"
    # Una copia che non riesce (immagini/ è un file) non ferma l'aggiornamento del mod.
    shutil.rmtree(arrivo)
    arrivo.write_text("non una cartella", encoding="utf-8")
    fonte_immagini(b, arturo=b"uno")
    nuova_versione(b, "due")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// due\n":
        return f"una copia delle immagini rotta ha fermato il mod: rc {rc}, {out[-200:]}"
    if stato_immagini(b).get("esito") != "errore" or "IMMAGINI: errore" not in out:
        return f"la copia rotta non è nello stato: {stato_immagini(b)}"
    rc, out = b.lancia("immagini")
    if rc != 1:
        return f"volta_mod.py immagini con la copia rotta esce {rc}, atteso 1"


def vm26(b: Banco):
    fonte_immagini(b, arturo=b"uno")
    rc, out = b.lancia("installa", "--da", str(b.repo / "arturo"))
    if rc != 0 or not (b.app / "immagini/arturo.webp").is_file():
        return f"installa --da non ha portato le immagini: rc {rc}, {out[-200:]}"
    rc, out = b.lancia("stato")
    try:
        d = json.loads(out)
    except ValueError:
        return f"stato non è JSON: {out[-200:]}"
    if (d.get("immagini") or {}).get("copiate") != 1:
        return f"stato non dice le immagini: {d.get('immagini')}"



# --- VM27-VM31: core, plugin e app (passo 5, #5370) ---

HC_FINTO = r"""import json, os, sys
with open(os.environ["VM_HC_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\n")
if sys.argv[1:2] == ["update"] and os.environ.get("VM_HC_UPDATE") == "rifiuta":
    print("Error: herdr-core was installed by herdr; update herdr-core the way it was installed"); sys.exit(1)
if sys.argv[1:2] == ["update"] and os.environ.get("VM_HC_UPDATE") == "rompe":
    print("Error: connessione interrotta"); sys.exit(1)
if sys.argv[1:3] == ["server", "status"]:
    print(json.dumps({"version": os.environ.get("VM_HC_GIRA", "0.1.18"), "installed_by": os.environ.get("VM_HC_DA") or None,
                      "pid": int(os.environ.get("VM_HC_PID", "4242"))}))
"""

AGG_FINTO = r"""import os, sys
with open(os.environ["VM_PL_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + " attesa=" + os.environ.get("ARTURO_ATTESA_MAX", "-") + "\n")
esito = os.environ.get("VM_PL_ESITO", "")
if esito == "compromesso":
    print("POSSIBILE COMPROMISSIONE: il tag non è firmato (prova). Non applico.")
    sys.exit(1)
if esito == "applicato":
    print("APPLICATO: v0.2.12. Riavvia Claude Code per usarlo.")
sys.exit(0)
"""

APP_FINTA = r"""import os, sys
with open(os.environ["VM_APP_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\n")
if sys.argv[1:2] == ["status"]:
    sys.exit(0 if os.environ.get("VM_APERTA") else 1)
sys.exit(0)
"""


def programmi_banco(b: Banco) -> dict:
    """hc, plugin e herdr-app finti accanto al banco, e le variabili che li indicano."""
    t = b.t
    (t / "hc.py").write_text(HC_FINTO, encoding="utf-8")
    (t / "app.py").write_text(APP_FINTA, encoding="utf-8")
    plugin = t / "plugin" / "0.2.11" / "bin"
    plugin.mkdir(parents=True)
    (plugin / "aggiornamenti.py").write_text(AGG_FINTO, encoding="utf-8")
    (t / "installed_plugins.json").write_text(json.dumps({"plugins": {"arturo@arturo": [
        {"installPath": str(plugin.parent), "version": "0.2.11"}]}}), encoding="utf-8")
    (t / "rel" / "core").mkdir(parents=True)
    (t / "rel" / "core" / "latest.json").write_text('{"version": "0.1.20", "generation": 1}', encoding="utf-8")
    (t / "home").mkdir()
    # Il core acceso: un socket in ascolto dove core_acceso() lo cerca (HC_SOCKET). Dalla sandbox, senza
    # risposta sul socket, il mod non chiama hc (#6740).
    if hasattr(socket, "AF_UNIX"):
        b.ascolto = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        b.ascolto.bind(str(t / "c.sock"))
        b.ascolto.listen(64)
    return {"VOLTA_HC": json.dumps([sys.executable, str(t / "hc.py")]), "VM_HC_LOG": str(t / "hc.log"),
            "HC_SOCKET": str(t / "c.sock"),
            "VOLTA_PLUGINS": str(t / "installed_plugins.json"), "VM_PL_LOG": str(t / "pl.log"),
            "HERDR_RELEASES_URL": (t / "rel").as_uri(), "VM_APP_LOG": str(t / "app.log"),
            "VOLTA_APP_PACCHETTO": str(t / "nessuna" / "Volta.app"), "VOLTA_ORA": "14", "HOME": str(t / "home"),
            "VOLTA_SANDBOX": "0", "VOLTA_PID_SANDBOX": ""}


def notte(env: dict) -> dict:
    """Le 3 di notte col computer fermo da due ore: l'unico momento in cui il core si aggiorna (#6466)."""
    return dict(env, VOLTA_ORA="3", VOLTA_FERMO="7200")


def righe(f: Path) -> list:
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def vm27(b: Banco):
    env = notte(programmi_banco(b))
    rc, out = b.lancia("controlla", **env)
    if rc != 0 or righe(b.t / "hc.log") or righe(b.t / "pl.log") or (b.cache / "programmi-stato.json").exists():
        return f"dal mod sono partiti i programmi: rc {rc}, hc {righe(b.t / 'hc.log')}, plugin {righe(b.t / 'pl.log')}"
    rc, out = b.lancia("controlla", "--sistema", **env)
    if rc != 0 or not righe(b.t / "hc.log") or not righe(b.t / "pl.log") or "CORE: aggiornato" not in out:
        return f"dal sistema i programmi non sono partiti: rc {rc}, {out}"
    rc, out = b.lancia("controlla", **dict(env, XPC_SERVICE_NAME="org.stellakamikaze.volta.mod"))
    if "CORE:" not in out:
        return f"dal LaunchAgent (XPC_SERVICE_NAME) il giro non c'è: {out}"


def vm28(b: Banco):
    env = notte(programmi_banco(b))
    rc, out = b.lancia("programmi", "--subito", **env)
    log = righe(b.t / "hc.log")
    if "update --version 0.1.20 --json" not in log or any("--force" in x or "stop" in x for x in log):
        return f"core 0.1.18 con 0.1.20 sul canale: hc chiamato con {log}"
    st = json.loads(out)
    if st["core"].get("esito") != "aggiornato":
        return f"esito del core {st['core']}"
    (b.t / "hc.log").unlink()
    b.lancia("programmi", **env)
    if righe(b.t / "hc.log"):
        return f"un secondo giro entro l'ora ha chiamato hc: {righe(b.t / 'hc.log')}"
    for gira, da, atteso in (("0.1.20", "", "allineato"), ("0.1.21", "", "allineato"), ("0.1.18", "homebrew", "gestito")):
        (b.t / "hc.log").unlink(missing_ok=True)
        rc, out = b.lancia("programmi", "--subito", **dict(env, VM_HC_GIRA=gira, VM_HC_DA=da))
        if any(x.startswith("update") for x in righe(b.t / "hc.log")) or json.loads(out)["core"].get("esito") != atteso:
            return f"core {gira} {da or ''}: {righe(b.t / 'hc.log')}, {json.loads(out)['core']}"


def vm29(b: Banco):
    env = programmi_banco(b)
    rc, out = b.lancia("programmi", "--subito", **dict(env, VM_PL_ESITO="applicato"))
    if righe(b.t / "pl.log") != ["applica attesa=0"] or json.loads(out)["plugin"].get("esito") != "aggiornato":
        return f"plugin: chiamato con {righe(b.t / 'pl.log')}, esito {json.loads(out)['plugin']}"
    rc, out = b.lancia("programmi", "--subito", **dict(env, VM_PL_ESITO="compromesso"))
    if json.loads(out)["plugin"].get("esito") != "compromesso":
        return f"compromissione non vista: {json.loads(out)['plugin']}"
    (b.t / "pl.log").unlink()
    rc, out = b.lancia("programmi", "--subito", **env)
    if righe(b.t / "pl.log") or json.loads(out)["plugin"].get("esito") != "compromesso":
        return f"dopo una compromissione il plugin si è riprovato subito: {righe(b.t / 'pl.log')}"
    stato = json.loads(b.lancia("stato", **env)[1])
    if stato.get("programmi", {}).get("plugin", {}).get("esito") != "compromesso":
        return f"stato senza il plugin compromesso: {stato.get('programmi')}"
    (b.t / "installed_plugins.json").write_text("{}", encoding="utf-8")
    (b.cache / "programmi-stato.json").unlink()
    rc, out = b.lancia("programmi", "--subito", **env)
    if righe(b.t / "pl.log") or json.loads(out)["plugin"].get("esito") != "assente":
        return f"senza plugin: {righe(b.t / 'pl.log')}, {json.loads(out)['plugin']}"


def vm30(b: Banco):
    env = programmi_banco(b)
    pacchetto = b.t / "Applications" / "Volta.app"
    (pacchetto / "Contents" / "MacOS").mkdir(parents=True)
    exe = pacchetto / "Contents" / "MacOS" / "Volta"
    exe.write_text("#!/bin/sh\necho herdr-app 0.1.16\n", encoding="utf-8")
    exe.chmod(0o755)
    (b.t / "Applications" / "Volta.app.new.json.noindex").write_text('{"version": "0.1.17"}', encoding="utf-8")
    env.update(VOLTA_APP_PACCHETTO=str(pacchetto), VOLTA_HERDR_APP=json.dumps([sys.executable, str(b.t / "app.py")]),
               VM_APERTA="1")
    def update() -> bool:
        return "do app.update" in righe(b.t / "app.log")
    for ora, fermo in (("14", "7200"), ("3", "60"), ("6", "7200"), ("1", "7200")):
        rc, out = b.lancia("programmi", **dict(env, VOLTA_ORA=ora, VOLTA_FERMO=fermo))
        if update():
            return f"app.update alle {ora} con {fermo} s di riposo"
    if not json.loads(out)["app"].get("attesa"):
        return f"fuori fascia l'esito non dice l'attesa: {json.loads(out)['app']}"
    rc, out = b.lancia("programmi", **dict(env, VOLTA_ORA="3", VOLTA_FERMO="7200"))
    if not update() or json.loads(out)["app"].get("esito") != "riavviata":
        return f"alle 3 a computer fermo e con 0.1.17 pronta: {righe(b.t / 'app.log')}, {json.loads(out)['app']}"
    (b.t / "app.log").unlink()
    (b.t / "Applications" / "Volta.app.new.json.noindex").unlink()
    rc, out = b.lancia("programmi", **dict(env, VOLTA_ORA="3", VOLTA_FERMO="7200"))
    if update() or json.loads(out)["app"].get("esito") != "allineato":
        return f"senza versione scaricata: {righe(b.t / 'app.log')}, {json.loads(out)['app']}"


def canale_app(b: Banco, versione: str, sha_rotto: bool = False, esca: Path = None) -> str:
    """esca: un pacchetto contraffatto (VM85) con un collegamento Volta.app/esca -> esca e poi un file
    scritto attraverso il collegamento."""
    import hashlib
    import io
    import tarfile
    lavoro = b.t / "pacco"
    exe = lavoro / "Volta.app" / "Contents" / "MacOS" / "Volta"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_text("#!/bin/sh\necho herdr-app %s\n" % versione, encoding="utf-8")
    exe.chmod(0o755)
    cartella = b.t / "canale" / "app" / versione
    cartella.mkdir(parents=True, exist_ok=True)
    tgz = cartella / "herdr-app-macos-aarch64.tar.gz"
    with tarfile.open(tgz, "w:gz") as t:
        t.add(str(lavoro / "Volta.app"), arcname="Volta.app")
        if esca is not None:
            link = tarfile.TarInfo("Volta.app/esca")
            link.type, link.linkname = tarfile.SYMTYPE, str(esca)
            t.addfile(link)
            dentro = tarfile.TarInfo("Volta.app/esca/preso.plist")
            dentro.size = 5
            t.addfile(dentro, io.BytesIO(b"preso"))
    sha = hashlib.sha256(tgz.read_bytes()).hexdigest()
    (b.t / "canale" / "app" / "latest.json").write_text(json.dumps({"version": versione, "targets": {"macos-aarch64": {
        "url": tgz.as_uri(), "sha256": ("0" * 64) if sha_rotto else sha}}}), encoding="utf-8")
    return (b.t / "canale").as_uri()


FIRME = QUI.parent / "arturo" / "firme"
REQUISITO = (FIRME / "volta-app.requisito").read_text(encoding="utf-8").strip()
# codesign finto: VM_FIRMA dice com'è firmato il pacchetto. "buona" = il certificato di Volta; "altra" = un
# certificato col nome giusto (Authority=Arturo firma locale) e un'altra impronta; "adhoc"; "nessuna".
# Senza -R la firma regge per tutte tranne "nessuna"; con -R passa solo "buona" col requisito del file.
CODESIGN_FINTO = r"""import os, sys
a, firma = sys.argv[1:], os.environ.get("VM_FIRMA", "buona")
if os.environ.get("VM_CS_LOG"):
    open(os.environ["VM_CS_LOG"], "a").write(" ".join(a) + "\n")
if "-dvv" in a:
    sys.stderr.write("Signature=adhoc\n" if firma in ("adhoc", "nessuna") else "Authority=Arturo firma locale\n")
    sys.exit(0)
if firma == "nessuna":
    sys.stderr.write(a[-1] + ": code object is not signed at all\n"); sys.exit(1)
req = [x[3:] for x in a if x.startswith("-R=")]
if not req or (firma == "buona" and req == [os.environ["VM_REQUISITO"]]):
    sys.exit(0)
sys.stderr.write(a[-1] + ": test-requirement: code failed to satisfy specified code requirement(s)\n"); sys.exit(3)
"""


def vecchia_volta(b: Banco) -> tuple:
    """Una Volta Celeste.app 0.1.15 da spostare, col codesign finto: (env, Applications, pacchetto, eseguibile, ~/.local/bin)."""
    env = programmi_banco(b)
    (b.t / "codesign.py").write_text(CODESIGN_FINTO, encoding="utf-8")
    env.update(VOLTA_CODESIGN=json.dumps([sys.executable, str(b.t / "codesign.py")]), VM_REQUISITO=REQUISITO,
               VOLTA_FIRME=str(FIRME), VM_CS_LOG=str(b.t / "codesign.log"))
    app = b.t / "Applications"
    vecchio = app / "Volta Celeste.app"
    (vecchio / "Contents" / "MacOS").mkdir(parents=True)
    exe = vecchio / "Contents" / "MacOS" / "Volta Celeste"
    exe.write_text("#!/bin/sh\necho herdr-app 0.1.15\n", encoding="utf-8")
    exe.chmod(0o755)
    bin_ = b.t / "home" / ".local" / "bin"
    bin_.mkdir(parents=True)
    os.symlink(str(exe), str(bin_ / "herdr-app"))
    env.update(VOLTA_APP_PACCHETTO=str(vecchio), VOLTA_HERDR_APP=json.dumps([sys.executable, str(b.t / "app.py")]),
               VOLTA_ORA="3", VOLTA_FERMO="7200", VOLTA_NO_APRI="1")
    return env, app, vecchio, exe, bin_


def vm31(b: Banco):
    niente_windows("l'app non è un pacchetto .app: sposta_app() gira solo sul Mac")
    env, app, vecchio, exe, bin_ = vecchia_volta(b)
    rc, out = b.lancia("programmi", **env)
    if json.loads(out)["app"].get("esito") != "attesa" or not vecchio.is_dir():
        return f"senza app_canale in arturo.json lo spostamento è partito: {json.loads(out)['app']}"
    for rotto, firma, prima in ((True, "buona", False), (False, "altra", False), (False, "buona", True)):
        if prima:
            (app / "Volta.app").mkdir()
        rc, out = b.lancia("programmi", **dict(env, VOLTA_RELEASES_URL=canale_app(b, "0.1.16", rotto), VM_FIRMA=firma))
        if not vecchio.is_dir() or (app / "Volta.app" / "Contents").exists() or json.loads(out)["app"].get("esito") != "errore":
            return f"sha rotto {rotto}, firma {firma}, Volta.app già lì {prima}: {json.loads(out)['app']}"
        if os.path.realpath(str(bin_ / "herdr-app")) != str(exe.resolve()):
            return "il collegamento herdr-app si è spostato su un pacchetto rifiutato"
        if prima:
            (app / "Volta.app").rmdir()
    rc, out = b.lancia("programmi", **dict(env, VOLTA_RELEASES_URL=canale_app(b, "0.1.16"), VM_FIRMA="buona"))
    nuovo = app / "Volta.app" / "Contents" / "MacOS" / "Volta"
    if json.loads(out)["app"].get("esito") != "spostato" or not nuovo.is_file() or vecchio.exists():
        return f"primo spostamento: {json.loads(out)['app']}, {sorted(x.name for x in app.iterdir())}"
    if os.path.realpath(str(bin_ / "herdr-app")) != str(nuovo.resolve()):
        return f"herdr-app porta a {os.path.realpath(str(bin_ / 'herdr-app'))}"
    if not (app / "volta-prima-0.1.15" / "Volta Celeste.app").is_dir():
        return f"il pacchetto vecchio non sta in volta-prima-0.1.15: {sorted(x.name for x in app.iterdir())}"
    if any(x.name.endswith(".scarico.noindex") for x in app.iterdir()):
        return "la cartella di lavoro dello scarico è rimasta"


def vm85(b: Banco):
    env, app, vecchio, exe, bin_ = vecchia_volta(b)
    fuori = b.t / "fuori"
    fuori.mkdir()
    rc, out = b.lancia("programmi", **dict(env, VOLTA_RELEASES_URL=canale_app(b, "0.1.16", esca=fuori), VM_FIRMA="buona"))
    d = json.loads(out)["app"]
    if (fuori / "preso.plist").exists():
        return "il file del pacchetto è arrivato fuori dalla cartella di lavoro attraverso il collegamento"
    if d.get("esito") != "errore" or "collegamento" not in d.get("motivo", "") or (app / "Volta.app").exists():
        return f"il pacchetto col collegamento non è rifiutato: {d}"
    if not vecchio.is_dir():
        return "il pacchetto vecchio non c'è più dopo un pacchetto rifiutato"


def vm61(b: Banco):
    niente_windows("l'app non è un pacchetto .app: sposta_app() gira solo sul Mac")
    env, app, vecchio, exe, bin_ = vecchia_volta(b)
    canale = canale_app(b, "0.1.16")
    for firma in ("altra", "adhoc", "nessuna"):
        rc, out = b.lancia("programmi", **dict(env, VOLTA_RELEASES_URL=canale, VM_FIRMA=firma))
        d = json.loads(out)["app"]
        if d.get("esito") != "errore" or "certificato di Volta" not in d.get("motivo", "") or (app / "Volta.app").exists():
            return f"firma {firma}: {d}, {sorted(x.name for x in app.iterdir())}"
    controlli = righe(b.t / "codesign.log")
    if not controlli or not all(r.startswith("--verify --deep --strict -R=" + REQUISITO + " ") for r in controlli):
        return f"codesign non ha avuto il requisito di {FIRME.name}/volta-app.requisito: {controlli}"
    vuota = b.t / "firme-vuote"
    vuota.mkdir()
    rc, out = b.lancia("programmi", **dict(env, VOLTA_RELEASES_URL=canale, VM_FIRMA="buona", VOLTA_FIRME=str(vuota)))
    d = json.loads(out)["app"]
    if d.get("esito") != "errore" or "manca il requisito" not in d.get("motivo", "") or (app / "Volta.app").exists():
        return f"senza il file del requisito: {d}"
    # La copia installata legge le firme accanto a sé: contorno() le porta nella cartella dell'app.
    shutil.copytree(str(FIRME), str(b.repo / "arturo" / "firme"))
    b.salva("firme")
    rc, out = b.lancia("controlla")
    portato = b.app / "firme" / "volta-app.requisito"
    if rc != 0 or not portato.is_file() or portato.read_text(encoding="utf-8").strip() != REQUISITO:
        return f"il controllo non ha portato le firme accanto al mod: rc {rc}, {out[-200:]}"
    if not (b.app / "firme" / "volta.allowed_signers").is_file():
        return "il controllo non ha portato volta.allowed_signers"
    senza = {**b.env, **env, "VOLTA_RELEASES_URL": canale, "VM_FIRMA": "buona"}
    senza.pop("VOLTA_FIRME")
    r = subprocess.run([sys.executable, str(b.app / "volta_mod.py"), "programmi"], capture_output=True, text=True, env=senza, timeout=120)
    d = json.loads(r.stdout)["app"] if r.stdout.strip().startswith("{") else {"uscita": (r.stdout + r.stderr)[-300:]}
    if d.get("esito") != "spostato":
        return f"la copia installata, con le firme accanto, non sposta un pacchetto buono: {d}"


LEGGI_CANALE = """import importlib.util, json, sys
s = importlib.util.spec_from_file_location("m", sys.argv[1])
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
base = sys.argv[2]
print(json.dumps([m.file_canale(base, "latest.json"), m.file_canale(base + "/", "changelog.md", "0.2.0.5"),
                  m.file_canale("https://rete.invalid/volta", "latest.json"),
                  m.file_canale("file:///tmp/canale", "changelog.md", "0.2.0.5"), m.versione_canale_app()]))
"""


def vm79(b: Banco):
    niente_windows("l'app non è un pacchetto .app: sposta_app() gira solo sul Mac")
    env, app, vecchio, exe, bin_ = vecchia_volta(b)
    canale_app(b, "0.1.16")
    # file:// che imita GitHub: latest.json in <repo>/releases/latest/download, niente cartella app/ accanto
    repo = b.t / "gh" / "o" / "r"
    ultima = repo / "releases" / "latest" / "download"
    ultima.mkdir(parents=True)
    shutil.copyfile(b.t / "canale" / "app" / "latest.json", ultima / "latest.json")
    base = ultima.as_uri()
    r = subprocess.run([sys.executable, "-c", LEGGI_CANALE, str(b.script), base], capture_output=True, text=True,
                       env={**b.env, "VOLTA_RELEASES_URL": base}, timeout=30)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        return f"file_canale non si legge: {(r.stderr or r.stdout).strip()[-200:]}"
    attese = [base + "/latest.json", repo.as_uri() + "/releases/download/v0.2.0.5/changelog.md",
              "https://rete.invalid/volta/app/latest.json", "file:///tmp/canale/app/0.2.0.5/changelog.md", "0.1.16"]
    if d != attese:
        return f"file_canale o versione_canale_app: {d}, attesi {attese}"
    rc, out = b.lancia("programmi", **dict(env, VOLTA_RELEASES_URL=base, VM_FIRMA="buona"))
    nuovo = app / "Volta.app" / "Contents" / "MacOS" / "Volta"
    if json.loads(out)["app"].get("esito") != "spostato" or not nuovo.is_file():
        return f"dal canale GitHub lo spostamento non parte: {json.loads(out)['app']}"


# --- VM32-VM34: il generatore delle immagini dei progetti nuovi (#5371) ---

# Generatore finto: aspetta un po', poi scrive argv e sessione nel file indicato dal primo argomento.
GEN_FINTO = r"""import json, os, sys, time
time.sleep(float(os.environ.get("VM_GEN_ATTESA", "2.5")))
with open(sys.argv[1], "w", encoding="utf-8") as fh:
    json.dump({"argv": sys.argv[1:], "sessione": os.getsid(0) if hasattr(os, "getsid") else None, "pid": os.getpid()}, fh)
"""


def genera_banco(b: Banco, voce) -> Path:
    """Il generatore finto e la voce immagini_genera in arturo.json; torna il file che il generatore scrive."""
    (b.t / "gen.py").write_text(GEN_FINTO, encoding="utf-8")
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    c["immagini_genera"] = voce
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    return b.t / "gen.json"


def aspetta_file(f: Path, secondi: float) -> bool:
    fine = time.time() + secondi
    while time.time() < fine:
        if f.is_file() and f.stat().st_size:
            return True
        time.sleep(0.2)
    return False


def stato_genera(b: Banco) -> dict:
    try:
        return json.loads((b.cache / "immagini-genera.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def vm32(b: Banco):
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or "GENERA" in out:
        return f"senza immagini_genera: rc {rc}, {out[-200:]}"
    if (b.cache / "immagini-genera.json").exists() or (b.cache / "immagini-genera.log").exists():
        return "senza immagini_genera il controllo ha scritto lo stato o il log del generatore"
    rc, out = b.lancia("stato")
    if rc != 0 or json.loads(out).get("genera") != {}:
        return f"stato senza generatore: {out[-200:]}"


def vm33(b: Banco):
    (b.t / "casa").mkdir()
    genera_banco(b, [sys.executable, str(b.t / "gen.py"), "~/segno.json", "nuovi", "--max", "3"])
    inizio = time.time()
    rc, out = b.lancia("controlla", HOME=str(b.t / "casa"), USERPROFILE=str(b.t / "casa"))
    durata = time.time() - inizio
    if rc != 0 or "AGGIORNATO" not in out:
        return f"controlla col generatore: rc {rc}, {out[-200:]}"
    if (b.t / "casa" / "segno.json").exists() or durata > 2.4:
        return f"il controllo ha aspettato il generatore ({durata:.1f} s)"
    s = stato_genera(b)
    if s.get("esito") != "lanciato" or not s.get("pid"):
        return f"immagini-genera.json dice {s}"
    if not aspetta_file(b.t / "casa" / "segno.json", 10):
        return "il generatore non è partito, o ~ non è diventata la casa"
    d = json.loads((b.t / "casa" / "segno.json").read_text(encoding="utf-8"))
    if d["argv"][1:] != ["nuovi", "--max", "3"]:
        return f"il generatore ha ricevuto {d['argv']}"
    if os.name != "nt" and d["sessione"] != d["pid"]:
        return "il generatore non ha una sessione sua: chiudere Volta lo fermerebbe"
    rc, out = b.lancia("stato")
    if json.loads(out).get("genera", {}).get("esito") != "lanciato":
        return f"stato non dice il generatore: {out[-200:]}"


def vm34(b: Banco):
    genera_banco(b, "volta-immagini.py nuovi")  # una stringa, non un elenco
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or "GENERA: errore" not in out or "elenco" not in str(stato_genera(b).get("motivo")):
        return f"voce sbagliata: rc {rc}, {out[-200:]}, stato {stato_genera(b)}"
    genera_banco(b, [str(b.t / "non-esiste")])
    nuova_versione(b, "due")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or (b.mod() / "main.js").read_text(encoding="utf-8") != "// due\n":
        return f"un generatore che non parte ha fermato il mod: rc {rc}, {out[-200:]}"
    if stato_genera(b).get("esito") != "errore" or "FileNotFoundError" not in str(stato_genera(b).get("motivo")):
        return f"il generatore che non parte non è nello stato: {stato_genera(b)}"


# --- VM37-VM39: la copia di Arturo che Volta legge va avanti da sola (#5442) ---
# VM35 e VM36 li usa la ricerca con ⌘K (#5369), su un altro ramo.

def copia_banco(b: Banco, radice: Path | None = None) -> tuple[dict, Path, Path]:
    """Un Arturo finto (ramo herdr) e la sua copia, indietro di un commit che tocca b.txt. arturo.json
    nomina la copia come `radice`."""
    env = programmi_banco(b)
    origine = b.t / "arturo-origine"
    origine.mkdir()
    g(origine, "init", "-q", "-b", "herdr")
    (origine / "a.txt").write_text("a\n", encoding="utf-8")
    (origine / "b.txt").write_text("b\n", encoding="utf-8")
    g(origine, "add", "-A")
    g(origine, "commit", "-q", "-m", "uno")
    copia = radice or b.t / "copia"
    copia.parent.mkdir(parents=True, exist_ok=True)
    g(b.t, "clone", "-q", "-b", "herdr", origine.as_uri(), str(copia))
    nuovo_commit(origine, "due")
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    c["radice"] = str(copia)
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    return env, origine, copia


def nuovo_commit(repo: Path, testo: str) -> str:
    (repo / "b.txt").write_text(testo + "\n", encoding="utf-8")
    g(repo, "add", "-A")
    g(repo, "commit", "-q", "-m", testo)
    return g(repo, "rev-parse", "HEAD")


def testa(repo: Path) -> str:
    return g(repo, "rev-parse", "HEAD")


def esito_copia(out: str) -> dict:
    try:
        return json.loads(out).get("copia") or {}
    except ValueError:
        return {"errore": out[-200:]}


def vm37(b: Banco):
    env, origine, copia = copia_banco(b)
    rc, out = b.lancia("controlla", **env)
    if testa(copia) == testa(origine):
        return "dal mod (senza --sistema) la copia di Arturo si è mossa"
    rc, out = b.lancia("controlla", "--sistema", **env)
    if rc != 0 or testa(copia) != testa(origine) or "COPIA: aggiornato" not in out:
        return f"copia pulita e indietro, dal sistema: rc {rc}, {out[-300:]}"
    if (copia / "b.txt").read_text(encoding="utf-8") != "due\n":
        return "la copia ha la testa nuova ma non i file"
    rc, out = b.lancia("programmi", "--subito", **env)
    if esito_copia(out).get("esito") != "allineato":
        return f"seconda corsa senza novità: {esito_copia(out)}"
    stato = json.loads(b.lancia("stato", **env)[1])
    if stato.get("programmi", {}).get("copia", {}).get("esito") != "allineato":
        return f"stato senza la copia: {stato.get('programmi')}"
    # Un file non tracciato non è lavoro di nessuno da proteggere: la copia va avanti lo stesso.
    (copia / "appunti.txt").write_text("x\n", encoding="utf-8")
    nuovo_commit(origine, "tre")
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != testa(origine) or esito_copia(out).get("esito") != "aggiornato":
        return f"con un solo file non tracciato la copia non è andata avanti: {esito_copia(out)}"


def vm38(b: Banco):
    env, origine, copia = copia_banco(b)
    ferma = testa(copia)
    # Un file tracciato modificato: niente fast-forward, anche se il commit nuovo tocca un altro file.
    (copia / "a.txt").write_text("a mano\n", encoding="utf-8")
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != ferma or (copia / "a.txt").read_text(encoding="utf-8") != "a mano\n":
        return "una copia con un file modificato è andata avanti"
    if esito_copia(out).get("esito") != "ferma" or "modificat" not in str(esito_copia(out).get("motivo")):
        return f"file modificato: {esito_copia(out)}"
    g(copia, "checkout", "-q", "--", "a.txt")
    # Un commit suo, non sul remoto: niente fast-forward, niente rebase.
    (copia / "a.txt").write_text("suo\n", encoding="utf-8")
    g(copia, "commit", "-q", "-am", "suo")
    suo = testa(copia)
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != suo or esito_copia(out).get("esito") != "ferma" or "commit suoi" not in str(esito_copia(out).get("motivo")):
        return f"copia con un commit suo: testa {testa(copia) == suo}, {esito_copia(out)}"
    # HEAD staccato e ramo senza remoto: restano dove sono.
    g(copia, "checkout", "-q", "--detach", "HEAD~1")
    staccata = testa(copia)
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != staccata or esito_copia(out).get("esito") != "ferma" or "staccato" not in str(esito_copia(out).get("motivo")):
        return f"HEAD staccato: {esito_copia(out)}"
    g(copia, "checkout", "-q", "-b", "locale")
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != staccata or esito_copia(out).get("esito") != "ferma" or "remoto" not in str(esito_copia(out).get("motivo")):
        return f"ramo senza remoto: {esito_copia(out)}"


def vm39(b: Banco):
    # ~/.claude non si tocca, anche se è una copia git pulita e indietro.
    env, origine, copia = copia_banco(b, radice=b.t / "home" / ".claude")
    ferma = testa(copia)
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != ferma or esito_copia(out).get("esito") != "assente":
        return f"~/.claude è andata avanti: {esito_copia(out)}"
    # Una cartella dentro un altro repository: quel repository non si tocca.
    (copia / "dentro").mkdir()
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    c["radice"] = str(copia / "dentro")
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != ferma or esito_copia(out).get("esito") != "assente":
        return f"una cartella dentro un repository ha mosso il repository: {esito_copia(out)}"
    # Senza radice la copia viene dal bin di `arturo`, come in config.js.
    altra = b.t / "altra"
    g(b.t, "clone", "-q", "-b", "herdr", origine.as_uri(), str(altra))
    g(altra, "reset", "-q", "--hard", "HEAD~1")
    c.pop("radice")
    c["arturo"] = ["python3", str(altra / "bin" / "arturo")]
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(altra) != testa(origine) or esito_copia(out).get("esito") != "aggiornato":
        return f"la copia dal bin di arturo non è andata avanti: {esito_copia(out)}"
    # Senza voci la copia è assente e git non parte.
    c.pop("arturo")
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    rc, out = b.lancia("programmi", "--subito", **env)
    if esito_copia(out).get("esito") != "assente":
        return f"senza radice né arturo: {esito_copia(out)}"
    # Ogni ora: un giro di un'ora fa riparte, uno di dieci minuti fa no.
    for fa, parte in ((3600, True), (600, False)):
        f = b.cache / "programmi-stato.json"
        s = json.loads(f.read_text(encoding="utf-8"))
        s["giro"] = time.time() - fa
        f.write_text(json.dumps(s), encoding="utf-8")
        (b.t / "hc.log").unlink(missing_ok=True)
        b.lancia("programmi", **env)
        if bool(righe(b.t / "hc.log")) != parte:
            return f"giro di {fa} s fa: hc {'non ' if parte else ''}chiamato"


def vm40(b: Banco):
    # le tessere: l'elenco degli slug arrivati, riscritto solo se cambia
    f = fonte_immagini(b, arturo=b"uno", **{"sei-ore": b"tre"})
    rc, out = b.lancia("controlla")
    elenco = b.app / "immagini" / "elenco.json"
    if rc != 0 or not elenco.is_file():
        return f"prima copia senza elenco.json: rc {rc}, {out[-200:]}"
    if json.loads(elenco.read_text(encoding="utf-8")) != ["arturo", "sei-ore"]:
        return f"elenco.json dice {elenco.read_text(encoding='utf-8')}, attesi arturo e sei-ore"
    prima = elenco.stat().st_mtime_ns
    time.sleep(1.1)
    b.lancia("immagini")
    if elenco.stat().st_mtime_ns != prima:
        return "elenco.json riscritto senza novità"
    (f / "arturo.webp").unlink()
    (f / "celestina.webp").write_bytes(b"due")
    rc, out = b.lancia("immagini")
    if rc != 0 or json.loads(elenco.read_text(encoding="utf-8")) != ["celestina", "sei-ore"]:
        return f"elenco.json dopo un'immagine tolta e una nuova: {elenco.read_text(encoding='utf-8')}"
    if list((b.app / "immagini").glob("*.nuovo")):
        return "resta un file a metà accanto a elenco.json"
    # ⌘T passa alle tessere: il tasto che porta ancora volta-nuova prende il comando della fonte, un tasto
    # della persona con volta-nuova che la fonte non nomina resta suo
    a = b.repo / "arturo"
    mac = {"cmd-t": "arturo.casa", "cmd-o": "arturo.apri"}
    altri = {"ctrl-shift-t": "arturo.casa", "ctrl-shift-a": "arturo.apri"}
    (a / "keys.json").write_text(json.dumps({"global": mac}), encoding="utf-8")
    (a / "keys-ctrl.json").write_text(json.dumps({"global": altri}), encoding="utf-8")
    b.salva("tasti casa")
    t = "cmd-t" if sys.platform == "darwin" else "ctrl-shift-t"
    (b.app / "keys.json").write_text(json.dumps({"global": {t: "arturo.volta-nuova", "f9": "arturo.volta-nuova"}}), encoding="utf-8")
    rc, out = b.lancia("controlla")
    avuti = json.loads((b.app / "keys.json").read_text(encoding="utf-8"))
    if rc != 0 or avuti != {"global": {t: "arturo.casa", "f9": "arturo.volta-nuova"}}:
        return f"tasti dopo il controllo: rc {rc}, {avuti}"


# cacheVolta() di config.js con un herdr finto: casa e cartella di Herdr dall'ambiente (VM41).
HERDR_CACHE = """export const appHome = () => process.env.VM_APP;
export const home = () => process.env.VM_CASA;
const niente = () => null;
export const exec = niente, readTextFile = niente, writeTextFile = niente, hc = niente, spaces = niente, agents = niente, run = niente,
  notify = niente, shared = niente, setShared = niente, terminals = niente, panes = niente, focused = niente;
"""
PROVA_CACHE = """const d = await import(process.argv[1]);
console.log(JSON.stringify([d.cacheVolta(), d.cacheVolta("volta-note")]));
"""
LEGGI_CACHE = """import importlib.util, sys
for i, f in enumerate(sys.argv[1:]):
    s = importlib.util.spec_from_file_location("m%d" % i, f)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    print(m.cache())
"""


def vm41(b: Banco):
    casa = b.t / "casa"
    serie = casa / ".config" / "herdr-app"
    prova = b.t / "hzp" / "app"
    mic = QUI.parent / "arturo" / "mods" / "arturo" / "volta_microfono.py"
    attese = [
        ("senza HERDR_APP_HOME", None, None, casa / ".cache" / "volta"),
        ("HERDR_APP_HOME di serie", str(serie), None, casa / ".cache" / "volta"),
        ("HERDR_APP_HOME di serie con la barra", str(serie) + os.sep, None, casa / ".cache" / "volta"),
        ("HERDR_APP_HOME di serie con un passo indietro", str(serie / ".." / "herdr-app"), None,
         casa / ".cache" / "volta"),
        ("finestra di prova", str(prova), None, prova / "cache" / "volta"),
        ("VOLTA_CACHE", str(prova), str(b.t / "banco"), b.t / "banco"),
    ]
    for nome, app, vc, attesa in attese:
        env = {k: v for k, v in b.env.items() if k not in ("HERDR_APP_HOME", "VOLTA_CACHE")}
        env.update(HOME=str(casa), USERPROFILE=str(casa))
        if app:
            env["HERDR_APP_HOME"] = app
        if vc:
            env["VOLTA_CACHE"] = vc
        r = subprocess.run([sys.executable, "-c", LEGGI_CACHE, str(b.script), str(mic)], env=env,
                           capture_output=True, text=True, timeout=30)
        righe = r.stdout.split()
        if r.returncode != 0 or len(righe) != 2:
            return f"{nome}: cache() non si legge: {(r.stderr or r.stdout).strip()[-200:]}"
        for chi, riga in zip(("volta_mod.py", "volta_microfono.py"), righe):
            if Path(riga) != attesa:
                return f"{nome}: cache() di {chi} dice {riga}, attesa {attesa}"
    node = shutil.which("node")
    if not node:
        return None
    js = b.t / "js"
    (js / "node_modules" / "herdr").mkdir(parents=True)
    (js / "node_modules" / "herdr" / "package.json").write_text('{"name":"herdr","type":"module","main":"index.js"}', encoding="utf-8")
    (js / "node_modules" / "herdr" / "index.js").write_text(HERDR_CACHE, encoding="utf-8")
    (js / "package.json").write_text('{"type":"module"}', encoding="utf-8")
    mod = QUI.parent / "arturo" / "mods" / "arturo"
    for f in ("config.js", "registro.js", "aggancio.js", "sessioni.js", "tetti.js"):  # config.js e ciò che importa
        shutil.copy2(str(mod / f), str(js / f))
    windows = str(casa).replace("/", "\\") + "\\.config\\herdr-app"
    for nome, app, attesa in (("di serie", f"{casa}/.config/herdr-app", f"{casa}/.cache"),
                              ("di serie con la barra", f"{casa}/.config/herdr-app/", f"{casa}/.cache"),
                              ("di serie alla Windows", windows, f"{casa}/.cache"),
                              ("di prova", str(prova), f"{prova}/cache")):
        env = dict(b.env, VM_APP=app, VM_CASA=str(casa))
        r = subprocess.run([node, "--input-type=module", "-e", PROVA_CACHE, (js / "config.js").as_uri()], env=env,
                           capture_output=True, text=True, timeout=30, cwd=str(js))
        if r.returncode != 0:
            errore = [x for x in (r.stderr or r.stdout).splitlines() if "Error" in x]
            return f"config.js non gira: {(errore or [(r.stderr or r.stdout).strip()])[0][:200]}"
        avuto = json.loads(r.stdout.strip().splitlines()[-1])
        if avuto != [f"{attesa}/volta", f"{attesa}/volta-note"]:
            return f"cacheVolta() {nome} dice {avuto}, attesa {attesa}/volta"
    return None


def vm35(b: Banco):
    repo = QUI.parent
    for copia, originale in (("keys-herdr-macos.json", "keys.macos.json"), ("keys-herdr.json", "keys.json")):
        a, d = repo / "arturo" / copia, repo / "defaults" / originale
        # git su Windows mette CRLF in defaults/ e non in arturo/, che ha il suo .gitattributes
        if not a.is_file() or a.read_bytes().replace(b"\r\n", b"\n") != d.read_bytes().replace(b"\r\n", b"\n"):
            return f"arturo/{copia} non è uguale a defaults/{originale}: ricopialo"


def vm36(b: Banco):
    a = b.repo / "arturo"
    arturo = {"global": {"cmd-o": "arturo.apri", "cmd-k": "arturo.apri", "cmd-t": "arturo.casa"}}
    serie = {"global": {"cmd-w": "tab.close", "cmd-t": "tab.new", "cmd-c": "copy", "cmd-o": "app.open", "f5": "app.reload"},
             "terminal": {"cmd-c": "terminal.copy"}}
    for nome, dati in (("keys.json", arturo), ("keys-ctrl.json", arturo), ("keys-herdr-macos.json", serie), ("keys-herdr.json", serie)):
        (a / nome).write_text(json.dumps(dati), encoding="utf-8")
    b.salva("tasti di serie")
    chiavi = b.app / "keys.json"
    # senza keys.json non si scrive niente: al primo avvio Herdr scrive i suoi
    chiavi.unlink(missing_ok=True)
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0:
        return f"installa --da senza keys.json: rc {rc}, {out}"
    if chiavi.exists():
        return f"senza keys.json il controllo ne ha scritto uno: {chiavi.read_text(encoding='utf-8')}"
    # il file rotto: i soli tasti di Arturo, ⌘T sulla scheda di Herdr, un tasto della persona
    chiavi.write_text(json.dumps({"global": {"cmd-o": "arturo.apri", "cmd-t": "tab.new", "f5": "mio"}}), encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0:
        return f"installa --da col file rotto: rc {rc}, {out}"
    attesi = {"global": {"cmd-o": "arturo.apri", "cmd-t": "arturo.casa", "f5": "mio", "cmd-k": "arturo.apri",
                         "cmd-w": "tab.close", "cmd-c": "copy"},
              "terminal": {"cmd-c": "terminal.copy"}}
    avuti = json.loads(chiavi.read_text(encoding="utf-8"))
    if avuti != attesi:
        return f"tasti dopo il file rotto: {avuti}, attesi {attesi}"
    # la persona toglie ⌘W e ⌘K e rimette ⌘T sulla scheda di Herdr: un secondo giro non li tocca
    scelta = '{"global": {"cmd-o": "arturo.apri", "cmd-t": "tab.new", "f5": "mio", "cmd-c": "copy"}, "terminal": {"cmd-c": "terminal.copy"}}'
    chiavi.write_text(scelta, encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0:
        return f"secondo installa --da: rc {rc}, {out}"
    if chiavi.read_text(encoding="utf-8") != scelta:
        return f"un tasto già offerto è tornato: {chiavi.read_text(encoding='utf-8')}"
    registro = json.loads((b.app / "volta-mod" / "tasti-offerti.json").read_text(encoding="utf-8"))
    if not {"global cmd-w", "global cmd-k", "global cmd-t", "terminal cmd-c"} <= set(registro.get("tasti", [])):
        return f"il registro dei tasti offerti non li segna: {registro}"
    # un keys.json senza ⌘T: ⌘T arriva sulle tessere dei progetti, non sulla scheda di Herdr
    (b.app / "volta-mod" / "tasti-offerti.json").unlink()
    chiavi.write_text(json.dumps({"global": {"f5": "mio"}}), encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0:
        return f"installa --da senza ⌘T: rc {rc}, {out}"
    if json.loads(chiavi.read_text(encoding="utf-8"))["global"].get("cmd-t") != "arturo.casa":
        return f"senza ⌘T ⌘T non porta alle tessere: {chiavi.read_text(encoding='utf-8')}"
    # Ctrl+T come ⌘T (22/11/2026): arriva a chi ha già Volta con Ctrl+Shift+T, e non torna se la persona lo toglie
    win = {"global": {"ctrl-shift-t": "arturo.casa", "ctrl-t": "arturo.casa"}}
    for nome in ("keys.json", "keys-ctrl.json"):
        (a / nome).write_text(json.dumps(win), encoding="utf-8")
    b.salva("ctrl-t")
    gia = '{"global": {"ctrl-shift-t": "arturo.casa", "f5": "mio"}}'
    chiavi.write_text(gia, encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0:
        return f"installa --da con Ctrl+T: rc {rc}, {out}"
    if json.loads(chiavi.read_text(encoding="utf-8"))["global"].get("ctrl-t") != "arturo.casa":
        return f"Ctrl+T non arriva alle tessere a chi ha già Volta: {chiavi.read_text(encoding='utf-8')}"
    chiavi.write_text(gia, encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0 or "ctrl-t" in json.loads(chiavi.read_text(encoding="utf-8"))["global"]:
        return f"Ctrl+T tolto dalla persona è tornato: rc {rc}, {chiavi.read_text(encoding='utf-8')}"


def vm42(b: Banco):
    a = b.repo / "arturo"
    # i tasti del mod stanno in keys.json sul Mac e in keys-ctrl.json altrove, come tasti() di volta_mod.py
    fonte = "keys.json" if sys.platform == "darwin" else "keys-ctrl.json"
    (a / fonte).write_text(json.dumps({"global": {"cmd-o": "arturo.apri", "cmd-k": "arturo.apri"}}), encoding="utf-8")
    b.salva("con cmd-k")
    rc, out = b.lancia("controlla")
    if rc != 0:
        return f"primo controllo: rc {rc}, {out}"
    # un mod installato a mano tiene fermo il controllo normale, non quello forzato (volta/dirama.py)
    rc, out = b.lancia("installa", "--da", str(a))
    if rc != 0 or not str(b.versione().get("versione", "")).startswith("locale"):
        return f"installa --da: rc {rc}, versione {b.versione()}, {out}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "LOCALE" not in out or not str(b.versione().get("versione", "")).startswith("locale"):
        return f"il controllo normale non rispetta il mod installato a mano: rc {rc}, {b.versione()}, {out}"
    rc, out = b.lancia("controlla", "--forza")
    if rc != 0 or "AGGIORNATO" not in out or str(b.versione().get("versione", "")).startswith("locale"):
        return f"controlla --forza non riporta il mod del ramo: rc {rc}, {b.versione()}, {out}"
    # già allineato: i tasti si riallineano lo stesso (prima solo all'installazione, #5470)
    (b.app / "keys.json").write_text(json.dumps({"global": {"cmd-o": "arturo.apri", "f5": "mio"}}), encoding="utf-8")
    (b.app / "volta-mod" / "tasti-offerti.json").unlink(missing_ok=True)
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out:
        return f"controllo allineato: rc {rc}, {out}"
    avuti = json.loads((b.app / "keys.json").read_text(encoding="utf-8"))["global"]
    if avuti != {"cmd-o": "arturo.apri", "f5": "mio", "cmd-k": "arturo.apri"}:
        return f"un controllo allineato non riallinea i tasti: {avuti}"


PROVA_APRIBILE = r"""
const m = await import(process.argv[1]);
const esiti = [];
esiti.push(m.progettoApribile("arturo"));
m.impostaProgetti({ arturo: { chiave: "arturo" }, volta: { chiave: "volta" }, "herdr-arturo": { chiave: "volta" } });
for (const p of ["arturo", "Volta", "herdr-arturo", "arturo-inizio-5465", "", null]) esiti.push(m.progettoApribile(p));
console.log(JSON.stringify(esiti));
"""


def vm43(b: Banco):
    mod = QUI.parent / "arturo" / "mods" / "arturo"
    volta = classe_volta(mod)
    # dal 14/11/2026 il gruppo piegato di una macchina giù (g.raccolta) non apre un progetto (HZ128)
    if 'const progetto = modo === "progetto" && !g.raccolta && progettoApribile(g.chiave);' not in volta:
        return "l'intestazione del gruppo in volta.js non chiede progettoApribile"
    node = shutil.which("node")
    if not node:
        return None
    # Una copia con il suo package.json: il caso non dipende da dove sta il repo.
    js = b.t / "js"
    js.mkdir(parents=True)
    (js / "package.json").write_text('{"type":"module"}', encoding="utf-8")
    shutil.copy2(str(mod / "sessioni.js"), str(js / "sessioni.js"))
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_APRIBILE, (js / "sessioni.js").as_uri()],
                       capture_output=True, text=True, timeout=30, cwd=str(js))
    if r.returncode != 0:
        return f"sessioni.js non gira: {(r.stderr or r.stdout).strip()[-200:]}"
    avuto = json.loads(r.stdout.strip().splitlines()[-1])
    atteso = [True, True, True, True, False, False, False]
    if avuto != atteso:
        return (f"progettoApribile dice {avuto}, atteso {atteso} (senza elenco, arturo, Volta, herdr-arturo, "
                "arturo-inizio-5465, vuoto, null)")
    return None


PROVA_MACCHINA = """
const t = await import(process.argv[1]);
const M = [{ host: "qui", macchina: "Portatile di casa", questa: true },
           { host: "studio", macchina: "iMac dello studio" }, { host: "torre", macchina: "torre", giu: true }];
console.log(JSON.stringify([t.macchinaDelProgetto(["imac"], M), t.macchinaDelProgetto(["portatile", "imac"], M),
  t.macchinaDelProgetto(["torre"], M), t.macchinaDelProgetto([], M), t.macchinaDelProgetto(["imac"], [])]));
"""


def vm44(b: Banco):
    mod = QUI.parent / "arturo" / "mods" / "arturo"
    if "macchinaDelProgetto(shared(\"arturo.progetti\")?.[nome]?.macchine" not in (mod / "aperture.js").read_text(encoding="utf-8"):
        return "apri di aperture.js non chiede macchinaDelProgetto"
    node = shutil.which("node")
    if not node:
        return None
    js = b.t / "js44"
    js.mkdir(parents=True)
    (js / "package.json").write_text('{"type":"module"}', encoding="utf-8")
    shutil.copy2(str(mod / "sessioni.js"), str(js / "sessioni.js"))
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_MACCHINA, (js / "sessioni.js").as_uri()],
                       capture_output=True, text=True, timeout=30, cwd=str(js))
    if r.returncode != 0:
        return f"sessioni.js non gira: {(r.stderr or r.stdout).strip()[-200:]}"
    avuto = json.loads(r.stdout.strip().splitlines()[-1])
    atteso = ["studio", None, None, None, None]
    if avuto != atteso:
        return f"macchinaDelProgetto dice {avuto}, atteso {atteso} (imac, portatile+imac da qui, torre giù, vuoto, senza macchine)"
    return None


PROVA_GIRO = r"""
const [aggiorna, leggiSenzaFermarsi] = JSON.parse(process.argv[1]);
let chiamate = 0;
const exec = async () => { chiamate++; return { code: 0, stdout: "", stderr: "" }; };
const registrati = [];
const registra = (evento, campi = {}) => registrati.push({ evento, ...campi });
const svuotaRegistro = () => {};
// i tetti di TETTI (tetti.js, #5581): qui bastano due funzioni che danno un numero e un --entro
const tettoDi = () => 60000;
const entroDi = () => ["--entro", "55"];
// il giro a 10 s (step 5 del piano, 17/11/2026): il registro si scrive al più ogni REGISTRO_MS, l'ora del giro buono con oraQui
const REGISTRO_MS = 30000;
const oraQui = () => "2026-11-17T10:00:00";
const C = new Function("exec", "registra", "svuotaRegistro", "tettoDi", "entroDi", "REGISTRO_MS", "oraQui", "dormitiDa", `return class {\n${leggiSenzaFermarsi}\n${aggiorna}\n}`)(exec, registra, svuotaRegistro, tettoDi, entroDi, REGISTRO_MS, oraQui, () => 0);
const o = new C();
o.script = "sonda"; o.py = "python3"; o.file = "sessioni.json";
o.riprendiFerme = () => {};  // la ripresa da sola (#5882) gira dopo la lettura: qui non c'entra
o.leggi = async () => { throw new Error("veleno di prova"); };
o.passiCongedo = o.giraCoda = o.sincronizzaNote = o.giraDavanti = o.sciogliAppese = o.battito = o.rianimaGuardia = () => {};
const corse = [];
const cx = { spawn: (fn) => { corse.push(Promise.resolve().then(() => fn(cx)).then(() => null, (e) => String(e?.message ?? e))); }, notify() {} };
o.aggiorna(cx); await Promise.all(corse);
o.aggiorna(cx);
const scoppi = (await Promise.all(corse)).filter(Boolean);
console.log(JSON.stringify({ chiamate, inCorso: o.inCorso, erroreLettura: o.erroreLettura ?? null, scoppi, registrati: registrati.map((x) => x.evento) }));
"""


# Il mod in JS che i casi leggono: --avvelena lo punta a una copia rotta (VELENI_JS).
MOD_JS = QUI.parent / "arturo" / "mods" / "arturo"


def classe_volta(mod: Path) -> str:
    """Il testo della classe Volta dopo il taglio a mixin (#5585): volta.js più i moduli che volta.js mette sulla
    classe con Object.assign(Volta.prototype, ...), come congedo.js. Nel mixin un metodo chiude con "  },": qui
    chiude con "  }", come nella classe. Gemella di classe_volta in test_herdr.py."""
    import re  # noqa: PLC0415
    vj = (mod / "volta.js").read_text(encoding="utf-8")
    pezzi = [vj]
    for gruppo in re.findall(r"Object\.assign\(Volta\.prototype,([^)]*)\);", vj):
        for nome in (x.strip() for x in gruppo.split(",") if x.strip()):
            pezzi.append((mod / f"{nome}.js").read_text(encoding="utf-8").replace("\n  },\n", "\n  }\n"))
    return "\n".join(pezzi)


def metodo(testo: str, testa: str) -> str:
    """Il corpo di un metodo di classe di volta.js, dalla sua riga fino alla graffa a due spazi."""
    i = testo.find("\n  " + testa)
    if i < 0:
        return ""
    j = testo.find("\n  }\n", i)
    return testo[i + 1:j + 4] if j > 0 else ""


def vm45(b: Banco):
    volta = (QUI.parent / "arturo" / "mods" / "arturo" / "volta.js").read_text(encoding="utf-8")
    if volta.count("this.leggi(cx)") != 1:
        return f"volta.js chiama leggi {volta.count('this.leggi(cx)')} volte: fuori da leggiSenzaFermarsi un errore ferma chi la chiama"
    aggiorna = metodo(volta, "aggiorna(cx, gesto = true) {")
    lsf = metodo(volta, "async leggiSenzaFermarsi(cx) {")
    if not aggiorna or not lsf:
        return "in volta.js mancano aggiorna o leggiSenzaFermarsi"
    node = shutil.which("node")
    if not node:
        return None
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_GIRO, json.dumps([aggiorna, lsf])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"il giro di volta.js non gira: {(r.stderr or r.stdout).strip()[-200:]}"
    avuto = json.loads(r.stdout.strip().splitlines()[-1])
    if avuto["inCorso"] or avuto["chiamate"] != 2:
        return f"dopo una lettura che scoppia il giro resta fermo: {avuto}"
    if "veleno di prova" not in (avuto["erroreLettura"] or "") or avuto["scoppi"]:
        return f"l'errore della lettura non resta in erroreLettura: {avuto}"
    # il registro eventi (#5549): ogni giro e ogni lettura che scoppia lasciano una riga
    if avuto["registrati"].count("giro") != 2 or avuto["registrati"].count("lettura elenco") != 2:
        return f"il giro non scrive nel registro il giro e la lettura che scoppia: {avuto['registrati']}"
    return None



PROVA_APPESO = r"""
const [url, battito, aggiorna, leggiSenzaFermarsi] = JSON.parse(process.argv[1]);
const { dormito, dormitiDa } = await import(url);
let chiamate = 0;
// il primo giro non torna mai (18/11/2026, 23:00), il secondo sì
const exec = () => { chiamate++; return chiamate === 1 ? new Promise(() => {}) : Promise.resolve({ code: 0, stdout: "", stderr: "" }); };
const registrati = [];
const registra = (evento, campi = {}) => registrati.push({ evento, ...campi });
const tettoDi = () => 60000;
const entroDi = () => ["--entro", "55"];
const C = new Function("exec", "registra", "svuotaRegistro", "tettoDi", "entroDi", "REGISTRO_MS", "oraQui", "dormito", "dormitiDa", "OGNI", `return class {\n${battito}\n${leggiSenzaFermarsi}\n${aggiorna}\n}`)(exec, registra, () => {}, tettoDi, entroDi, 30000, () => "2026-11-19T08:00:00", dormito, dormitiDa, 10000);
const o = new C();
o.script = "sonda"; o.py = "python3"; o.file = "sessioni.json";
o.leggi = async () => {};
o.riprendiFerme = o.passiCongedo = o.giraCoda = o.sincronizzaNote = o.giraDavanti = o.sciogliAppese = o.rianimaGuardia = () => {};
const corse = [];
const cx = { spawn: (fn) => { corse.push(Promise.resolve().then(() => fn(cx))); }, notify() {} };
let ora = 1_000_000;
Date.now = () => ora;
o.aggiorna(cx, false);
await new Promise((r) => setTimeout(r, 20));
// il tempo passa da svegli: un battito ogni 10 s, come il timer (un salto solo sarebbe un sonno, VM60)
const fiato = () => new Promise((r) => setTimeout(r, 0));  // exec parte in un microtask: senza, il conto delle chiamate è vecchio
const battiti = async (n) => { for (let i = 0; i < n; i++) { ora += 10_000; o.aggiorna(cx, false); await fiato(); } };
await battiti(3);  // 30 s dopo: il giro è ancora in corso, si aspetta
const dopo30 = chiamate;
await battiti(9);  // 120 s: due tetti giusti, ancora si aspetta
const dopo120 = chiamate;
await battiti(1);  // 130 s: oltre due tetti, il giro appeso si lascia andare
await corse[1];
console.log(JSON.stringify({ dopo30, dopo120, chiamate, inCorso: o.inCorso, registrati: registrati.map((x) => x.evento) }));
"""


def vm48(b: Banco):
    volta = (MOD_JS / "volta.js").read_text(encoding="utf-8")
    battito = metodo(volta, "battito() {")
    aggiorna = metodo(volta, "aggiorna(cx, gesto = true) {")
    lsf = metodo(volta, "async leggiSenzaFermarsi(cx) {")
    if not battito or not aggiorna or not lsf:
        return "in volta.js mancano battito, aggiorna o leggiSenzaFermarsi"
    node = shutil.which("node")
    if not node:
        return None
    sess = b.t / "tetti.mjs"
    shutil.copyfile(MOD_JS / "tetti.js", sess)
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_APPESO, json.dumps([sess.as_uri(), battito, aggiorna, lsf])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"il giro di volta.js non gira: {(r.stderr or r.stdout).strip()[-200:]}"
    avuto = json.loads(r.stdout.strip().splitlines()[-1])
    if avuto["dopo30"] != 1 or avuto["dopo120"] != 1:
        return f"un giro in corso da meno di due tetti viene già scavalcato: {avuto}"
    if avuto["chiamate"] != 2 or avuto["inCorso"] or "giro appeso" not in avuto["registrati"]:
        return f"un giro appeso da oltre due tetti ferma la barra per sempre: {avuto}"
    return None


PROVA_SONNO = r"""
const [url, battito, aggiorna, leggiSenzaFermarsi, sciogli] = JSON.parse(process.argv[1]);
const { dormito, dormitiDa, liberaAppese, lascia, SONNO_MS } = await import(url);
const esiti = {};
// le due funzioni da sole: il primo battito, il passo normale, la soglia, un sonno; i sonni dopo la partenza
esiti.dormito = [dormito(undefined, 5000, 10000), dormito(1000, 11000, 10000), dormito(1000, 11000 + SONNO_MS, 10000),
  dormito(1000, 11001 + SONNO_MS, 10000), dormito(1000, 901000, 10000)];
esiti.dormitiDa = [dormitiDa(100), dormitiDa(100, [{ fine: 50, ms: 7 }, { fine: 100, ms: 9 }, { fine: 101, ms: 20 }, { fine: 500, ms: 300 }])];
let chiamate = 0;
const torna = [];
const exec = () => { chiamate++; return new Promise((r) => torna.push(r)); };
const registrati = [];
const registra = (evento, campi = {}) => registrati.push({ evento, ...campi });
const C = new Function("exec", "registra", "svuotaRegistro", "tettoDi", "entroDi", "REGISTRO_MS", "oraQui", "dormito", "dormitiDa", "OGNI", "liberaAppese", "TETTI_ATTESE",
  `return class {\n${battito}\n${leggiSenzaFermarsi}\n${aggiorna}\n${sciogli}\n}`)(exec, registra, () => {}, () => 60000, () => ["--entro", "55"], 30000,
  () => "2026-11-21T08:00:00", dormito, dormitiDa, 10000, liberaAppese, () => ({ noteInCorso: 60000 }));
const o = new C();
o.script = "sonda"; o.py = "python3"; o.file = "sessioni.json";
o.leggi = async () => {};
o.riprendiFerme = o.passiCongedo = o.giraCoda = o.sincronizzaNote = o.giraDavanti = o.pubblicaSposto = o.rianimaGuardia = () => {};
const corse = [];
const cx = { spawn: (fn) => { corse.push(Promise.resolve().then(() => fn(cx))); }, notify() {} };
let ora = 1_000_000;
Date.now = () => ora;
const fiato = () => new Promise((r) => setTimeout(r, 0));  // exec parte in un microtask: senza, il conto delle chiamate è vecchio
const battiti = async (n) => { for (let i = 0; i < n; i++) { ora += 10_000; o.aggiorna(cx, false); await fiato(); } };
const eventi = (nome) => registrati.filter((x) => x.evento === nome);
// A. il coperchio chiuso: un giro e un'attesa partiti, poi un sonno di 15 minuti (20/11/2026, 23:00-23:16)
o.aggiorna(cx, false);
await new Promise((r) => setTimeout(r, 20));
const mia = (o.noteInCorso = ora);
await battiti(1);
ora += 900_000; o.aggiorna(cx, false); await fiato();
esiti.sonno = [chiamate, o.inCorso, o.noteInCorso === mia, eventi("sonno").map((x) => x.ms), eventi("giro appeso").length, eventi("attesa appesa").length];
// cinque sonni corti di fila, 27 s di sonno e 6 da svegli (20/11/2026, 23:16-23:19): 165 s di orologio
for (let i = 0; i < 5; i++) { ora += 33_000; o.aggiorna(cx, false); await fiato(); }
esiti.corti = [chiamate, o.inCorso, o.noteInCorso === mia, eventi("sonno").length, eventi("giro appeso").length, eventi("attesa appesa").length];
// il giro di prima torna da sé, e l'attesa si spegne con la sua ora
torna[0]({ code: 0, stdout: "", stderr: "" });
await corse[0];
lascia(o, "noteInCorso", mia);
esiti.tornato = [o.inCorso, o.noteInCorso, eventi("giro").length];
// B. appeso davvero, dopo un sonno: da svegli i due tetti valgono come prima
await battiti(1);
await new Promise((r) => setTimeout(r, 20));
esiti.secondo = chiamate;
o.noteInCorso = ora;
ora += 900_000; o.aggiorna(cx, false); await fiato();
await battiti(10);  // 110 s da svegli: il sonno conta fino a un passo in meno, mai in più
esiti.prima = [chiamate, o.inCorso, typeof o.noteInCorso, eventi("giro appeso").length, eventi("attesa appesa").length];
await battiti(3);
await new Promise((r) => setTimeout(r, 20));
esiti.appeso = [chiamate, o.noteInCorso, eventi("giro appeso").map((x) => [x.ms, x.livello]), eventi("attesa appesa").map((x) => [x.attesa, x.ms, x.livello, x.errore])];
console.log(JSON.stringify(esiti));
"""


def vm60(b: Banco):
    volta = (MOD_JS / "volta.js").read_text(encoding="utf-8")
    pezzi = [metodo(volta, "battito() {"), metodo(volta, "aggiorna(cx, gesto = true) {"), metodo(volta, "async leggiSenzaFermarsi(cx) {"),
             metodo(volta, "sciogliAppese() {")]
    if not all(pezzi):
        return "in volta.js mancano battito, aggiorna, leggiSenzaFermarsi o sciogliAppese"
    if "    this.battito();\n    this.sciogliAppese();\n    if (!this.script) return;" not in volta:
        return "il giro dell'elenco non conta il battito prima di sciogliere le attese"
    node = shutil.which("node")
    if not node:
        return None
    sess = b.t / "tetti.mjs"
    shutil.copyfile(MOD_JS / "tetti.js", sess)
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_SONNO, json.dumps([sess.as_uri(), *pezzi])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"la prova del sonno non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["dormito"] != [0, 0, 0, 10001, 890000]:
        return f"dormito conta male il salto fra due battiti: {d['dormito']}"
    if d["dormitiDa"] != [0, 320]:
        return f"dormitiDa non somma i soli sonni finiti dopo la partenza: {d['dormitiDa']}"
    if d["sonno"] != [1, True, True, [890000], 0, 0]:
        return f"un sonno di 15 minuti scavalca il giro o spegne l'attesa: {d['sonno']}"
    if d["corti"] != [1, True, True, 6, 0, 0]:
        return f"cinque sonni corti di fila scavalcano il giro o spengono l'attesa: {d['corti']}"
    if d["tornato"] != [False, False, 1]:
        return f"dopo il sonno il giro non torna da sé o l'attesa non si spegne con la sua ora: {d['tornato']}"
    if d["secondo"] != 2 or d["prima"] != [2, True, "number", 0, 0]:
        return f"dopo un sonno i due tetti da svegli scattano prima del tempo: {d['secondo']}, {d['prima']}"
    chiamate, note, giri, attese = d["appeso"]
    if chiamate != 3 or len(giri) != 1 or not 120000 < giri[0][0] <= 140000 or giri[0][1] != "avviso":
        return f"un giro appeso da sveglio dopo un sonno non si lascia andare, o non col tempo da sveglio e il livello avviso: {d['appeso']}"
    if note is not False or len(attese) != 1 or attese[0][0] != "noteInCorso" or not 120000 <= attese[0][1] <= 140000 or attese[0][2:] != ["avviso", "noteInCorso"]:
        return f"un'attesa appesa da sveglia dopo un sonno non si spegne, o il registro non dice quale: {d['appeso']}"
    return None


PROVA_ATTESE = r"""
const [url, note, sciogli, finito] = JSON.parse(process.argv[1]);
const { liberaAppese, lascia, appesa } = await import(url);
const esiti = {};
// l'aiuto da solo: due tetti, campi e mappe, valori che non sono numeri
const ora = 1_000_000;
const o = { a: ora - 130000, b: ora - 30000, c: true, m: { x: ora - 200000, y: ora - 1000, z: "indirizzo" }, n: false };
const via = liberaAppese(o, { a: 60000, b: 60000, c: 60000, m: 60000, n: 60000, manca: 60000 }, ora);
esiti.via = via.map((v) => [v.attesa, v.chiave ?? null, v.ms]);
esiti.dopo = [o.a, o.b, o.c, Object.keys(o.m).sort(), o.n];
esiti.limite = [appesa(ora - 120000, 60000, ora), appesa(ora - 119999, 60000, ora)];
const l = { f: 5, m: { k: 7 } };
lascia(l, "f", 4); lascia(l, "m", 6, "k");
const prima = [l.f, l.m.k];
lascia(l, "f", 5); lascia(l, "m", 7, "k");
esiti.lascia = [prima, [l.f, "k" in l.m]];
// le note: il primo exec non torna finché la prova non lo fa tornare, dopo che il secondo è partito
let adesso = 5_000_000;
Date.now = () => adesso;
const registrati = [];
let chiamate = 0, sciogliPrimo;
const exec = () => { chiamate++; return chiamate === 1 ? new Promise((r) => { sciogliPrimo = r; }) : new Promise(() => {}); };
const C = new Function("exec", "registra", "liberaAppese", "lascia", "TETTI_ATTESE", "entroDi", "tettoDi", "cacheVolta", "NOTE_MS", "chiave",
  `return class {\n${note}\n${sciogli}\n${finito}\n}`)(exec, (e, c = {}) => registrati.push({ evento: e, ...c }), liberaAppese, lascia,
  () => ({ noteInCorso: 60000, spostando: 1500000 }), () => [], () => 60000, () => "/tmp", 120000, (s) => s.k);
const v = new C();
v.noteScript = "note.py"; v.py = "python3"; v.faccio = {}; v.codaSposta = {}; v.pubblicato = 0;
v.pubblicaSposto = () => { v.pubblicato++; };
const cx = { spawn: (fn) => { fn(cx); }, notify() {} };
v.sincronizzaNote(cx);
adesso += 130000;
v.sincronizzaNote(cx);
esiti.ferme = chiamate;          // 1: l'attesa appesa non è ancora stata sciolta
v.sciogliAppese();
v.sincronizzaNote(cx);
esiti.ripartite = chiamate;      // 2
const nuova = v.noteInCorso;
sciogliPrimo({ code: 0 });
await new Promise((r) => setTimeout(r, 20));
esiti.nuovaTiene = v.noteInCorso === nuova && nuova !== false;
esiti.registro = registrati.map((x) => [x.evento, x.attesa]);
// Sposta: appeso oltre due volte SPOSTA_MAX_MS libera la sessione e la coda; il vecchio tornato tardi non tocca il nuovo
v.spostando = adesso - 3_100_000; v.faccio = { "m:s1": "sposta", "m:s2": "apri" }; v.codaSposta = { "m:s1": { macchina: "b" }, "m:s3": { macchina: "b" } };
v.sciogliAppese();
esiti.sposta = [v.spostando, Object.keys(v.faccio), Object.keys(v.codaSposta), v.pubblicato];
v.spostando = 42; v.faccio = { "m:s4": "sposta" };
v.finitoSposta({ k: "m:s4" }, { macchina: "b" }, {}, cx, 41);
esiti.tardi = [v.spostando, Object.keys(v.faccio)];
console.log(JSON.stringify(esiti));
"""


def vm50(b: Banco):
    import re
    mod = QUI.parent / "arturo" / "mods" / "arturo"
    volta = classe_volta(mod)
    m = re.search(r"const TETTI_ATTESE = \(\) => \(\{(.*?)\}\);", volta, re.S)
    if not m:
        return "volta.js non ha TETTI_ATTESE, i tetti delle attese"
    campi = re.findall(r"(\w+): ", m.group(1))
    for c in campi:
        accesi = len(re.findall(r"\(this\.%s(\[[^\]]+\])? = (Date\.now\(\)|adesso)\)" % c, volta))
        if not accesi or f'lascia(this, "{c}", ' not in volta and not (c == "spostando" and "if (this.spostando !== mio) return;" in volta):
            return f"l'attesa {c} non parte con l'ora o non si spegne con lascia: un'attesa che non torna la tiene accesa"
    if "this.sciogliAppese();\n    if (!this.script) return;" not in volta:
        return "il giro dell'elenco non scioglie le attese appese"
    for nome, testo in (("barra.js", "if (this.inCorso && !appesa(this.inCorso, LETTURA_MS)) return;"),
                        ("testata.js", "if (this.leggo && !appesa(this.leggo, LETTURA_NOTE_MS)) { this.ancora = true; return; }")):
        if testo not in (mod / nome).read_text(encoding="utf-8"):
            return f"{nome}: la lettura non ha il tetto del giro appeso"
    pezzi = [metodo(volta, "sincronizzaNote(cx) {"), metodo(volta, "sciogliAppese() {"), metodo(volta, "finitoSposta(s, v, r, cx, mio) {")]
    if not all(pezzi):
        return "in volta.js mancano sincronizzaNote, sciogliAppese o finitoSposta"
    node = shutil.which("node")
    if not node:
        return None
    sess = b.t / "tetti.mjs"
    shutil.copyfile(mod / "tetti.js", sess)
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_ATTESE, json.dumps([sess.as_uri(), *pezzi])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"la prova delle attese non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["via"] != [["a", None, 130000], ["m", "x", 200000]] or d["dopo"] != [False, 970000, True, ["y", "z"], False]:
        return f"liberaAppese spegne le attese sbagliate: {d['via']}, {d['dopo']}"
    if d["limite"] != [True, False]:
        return f"il limite dei due tetti è sbagliato: {d['limite']}"
    if d["lascia"] != [[5, 7], [False, False]]:
        return f"lascia spegne un'attesa non sua o non spegne la sua: {d['lascia']}"
    if d["ferme"] != 1 or d["ripartite"] != 2:
        return f"le note non ripartono dopo un exec che non torna: {d['ferme']}, {d['ripartite']}"
    if not d["nuovaTiene"]:
        return "un exec vecchio tornato tardi spegne l'attesa delle note partita dopo"
    if ["attesa appesa", "noteInCorso"] not in d["registro"]:
        return f"il registro non dice dell'attesa appesa: {d['registro']}"
    if d["sposta"] != [False, ["m:s2"], ["m:s3"], 1]:
        return f"uno Sposta appeso non libera la sessione e la coda: {d['sposta']}"
    if d["tardi"] != [42, ["m:s4"]]:
        return f"uno Sposta vecchio tornato tardi tocca quello partito dopo: {d['tardi']}"
    return None


PROVA_PROTETTA = r"""
import importlib.util, json, os, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("vm", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
casa = Path.home()
fuori = casa / "src" / "arturo-herdr"
esiti = {}
for nome, r in (("documenti", casa / "Documents" / "ClaudeCode" / "arturo-herdr"), ("fuori", fuori)):
    m.radice_arturo = lambda r=r: r
    esiti[nome] = m.copia_arturo()
esiti["protetta"] = [m.in_protetta(casa / "Documents"), m.in_protetta(casa / "Desktop" / "x"), m.in_protetta(fuori), m.in_protetta(casa / "Documentsbis")]
print(json.dumps(esiti))
"""


def vm49(b: Banco):
    casa = b.t / "casa49"
    (casa / "src" / "arturo-herdr").mkdir(parents=True)
    r = subprocess.run([sys.executable, "-c", PROVA_PROTETTA, str(b.script)], capture_output=True, text=True, timeout=60,
                       env=dict(os.environ, HOME=str(casa), VOLTA_SANDBOX="1"))
    if r.returncode != 0:
        return f"la prova non gira: {(r.stderr or r.stdout)[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["documenti"].get("esito") != "ferma" or "protetta" not in d["documenti"].get("motivo", ""):
        return f"in sandbox una copia in Documenti non si ferma col motivo: {d['documenti']}"
    if d["fuori"].get("esito") == "ferma" and "protetta" in d["fuori"].get("motivo", ""):
        return f"una copia fuori da Documenti viene fermata: {d['fuori']}"
    if d["protetta"] != [True, True, False, False]:
        return f"in_protetta sbaglia: {d['protetta']}, atteso Documents sì, Desktop/x sì, src no, Documentsbis no"
    return None


def vm46(b: Banco):
    niente_windows("prove() non gira: i core di prova si cercano con ps e lsof")
    if 'stato["prove"] = dict(prove(chiudi=True), il=time.time())' not in b.script.read_text(encoding="utf-8"):
        return "il giro del sistema in programmi() non chiude i core di prova"
    nomi = ["a1", "a2", "b1", "b2", "c1", "c2", "d1", "e1", "f1", "l1", "l2"]
    vivi = {n: subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"]) for n in nomi}
    try:
        pid = {n: str(pr.pid) for n, pr in vivi.items()}
        core = "/Users/x/.local/share/herdr-core/active/Herdr Core.app/Contents/MacOS/herdr-core --hc-launchd /tmp/r"
        hold = "/Users/x/.local/bin/herdr-core hold --socket /tmp/s.holder.1.sock"
        righe = [
            (pid["a1"], "1", "07:00:00", core), (pid["a2"], pid["a1"], "06:59:00", hold),
            ("990001", pid["a2"], "06:59:00", "/bin/zsh -li"),
            (pid["b1"], "1", "2-02:00:00", "/Users/x/.local/bin/hc --hc-launchd /tmp/r"), (pid["b2"], pid["b1"], "1-00:00:00", hold),
            (pid["c1"], "1", "07:00:00", core), (pid["c2"], pid["c1"], "07:00:00", hold),
            ("990002", pid["c2"], "01:00:00", "/bin/zsh -lic claude"), ("990003", "990002", "01:00:00", "/Users/x/.local/bin/claude attach 1"),
            (pid["d1"], "1", "01:00:00", core),
            (pid["e1"], "1", "09:00:00", core),
            (pid["f1"], "1", "09:00:00", "/bin/zsh -c echo herdr-core --hc-launchd"),
            (pid["l1"], "1", "3-02:00:00", core), (pid["l2"], pid["l1"], "3-02:00:00", hold),
            ("990004", pid["l2"], "3-01:00:00", "node server.js"),
        ]
        ps = b.t / "ps.txt"
        ps.write_text("\n".join("%7s %7s %12s %s" % r for r in righe) + "\n", encoding="utf-8")
        prova = "/Users/x/.local/state/herdr-core/hzp/hzp.sock"
        socket = {pid["a1"]: [prova, "/x/hzp.holder.1.sock"], pid["b1"]: ["/x/default/default.sock"], pid["c1"]: [prova],
                  pid["d1"]: [prova], pid["f1"]: [prova], pid["l1"]: ["/x/lavoro/lavoro.sock", "/x/lavoro.holder.1.sock"]}
        env = {"VOLTA_PS": str(ps), "VOLTA_SOCKET": json.dumps(socket)}
        rc, out = b.lancia("prove", **env)
        d = json.loads(out.splitlines()[-1]) if rc == 0 and out else {}
        if [t.get("pid") for t in d.get("prove", [])] != [int(pid["a1"])] or d.get("chiusi"):
            return f"prove senza --chiudi dice {out[-300:]}, atteso il solo core a1 trovato e niente chiuso"
        if [t.get("hold") for t in d["prove"]] != [[int(pid["a2"])]]:
            return f"il hold del core di prova è {d['prove'][0].get('hold')}, atteso [a2]"
        time.sleep(0.3)
        if any(pr.poll() is not None for pr in vivi.values()):
            return "prove senza --chiudi ha chiuso un processo"
        rc, out = b.lancia("prove", "--chiudi", **env)
        fine = time.time() + 10
        while time.time() < fine and (vivi["a1"].poll() is None or vivi["a2"].poll() is None):
            time.sleep(0.1)
        morti = sorted(n for n, pr in vivi.items() if pr.poll() is not None)
        if morti != ["a1", "a2"]:
            return f"prove --chiudi ha chiuso {morti}, attesi solo a1 e a2 ({out[-200:]})"
        return None
    finally:
        for pr in vivi.values():
            if pr.poll() is None:
                pr.kill()
            pr.wait()


def vm47(b: Banco):
    impostazioni = b.app / "settings.json"
    # 1. senza settings.json: il controllo lo scrive con la telemetria spenta
    rc, out = b.lancia("controlla")
    if rc != 0 or "TELEMETRIA" not in out:
        return f"senza settings.json il controllo non spegne la telemetria: rc {rc}, {out[-200:]}"
    if not impostazioni.exists() or json.loads(impostazioni.read_text(encoding="utf-8")) != {"telemetry": False, "terminal_line_height": 1.2, "minimum_contrast": 4.5}:
        return f"settings.json dopo il controllo: {impostazioni.read_text(encoding='utf-8') if impostazioni.exists() else 'assente'}"
    # 2. un settings.json senza la voce la riceve, le altre voci restano
    impostazioni.write_text('{\n  "zoom": 1.2,\n  "sounds": {"enabled": true}\n}\n', encoding="utf-8")
    rc, out = b.lancia("controlla")
    if json.loads(impostazioni.read_text(encoding="utf-8")) != {"zoom": 1.2, "sounds": {"enabled": True}, "telemetry": False}:
        return f"settings.json con altre voci: {impostazioni.read_text(encoding='utf-8')}"
    # 3. una seconda corsa non riscrive niente
    prima = impostazioni.read_bytes()
    rc, out = b.lancia("controlla")
    if impostazioni.read_bytes() != prima or "TELEMETRIA" in out:
        return f"la seconda corsa riscrive settings.json: {out[-200:]}"
    # 4. un valore scritto dalla persona e un file che non è JSON restano com'erano
    for testo in ('{"telemetry": true, "zoom": 1}', '{"telemetry": false}', '{rotto', '[1, 2]'):
        impostazioni.write_text(testo, encoding="utf-8")
        rc, out = b.lancia("controlla")
        if impostazioni.read_text(encoding="utf-8") != testo or "TELEMETRIA" in out:
            return f"settings.json {testo!r} della persona è diventato {impostazioni.read_text(encoding='utf-8')!r}"
    # 5. anche installa --da la spegne
    impostazioni.unlink()
    rc, out = b.lancia("installa", "--da", str(b.repo / "arturo"))
    if rc != 0 or not impostazioni.exists() or json.loads(impostazioni.read_text(encoding="utf-8")).get("telemetry") is not False:
        return f"installa --da non spegne la telemetria: rc {rc}, {out[-200:]}"
    # 6. le build di Volta non parlano con herdr.dev: né telemetria né feedback, e la voce manca = spenta
    src = QUI.parent / "src"
    dominio = "https://telemetry." + "herdr.dev"  # l'indirizzo, non i commenti che lo nominano
    for nome in ("telemetry.rs", "feedback.rs"):
        if dominio in (src / nome).read_text(encoding="utf-8"):
            return f"src/{nome} nomina ancora {dominio}: una build di Volta ci manderebbe i dati"
    impo = (src / "settings.rs").read_text(encoding="utf-8")
    # Da Herdr v0.1.21 un settings.json illeggibile passa da raw_setting: anche lì la voce che manca è spenta.
    if "            telemetry: false,\n" not in impo or 'raw_setting("telemetry").unwrap_or(false)' not in impo:
        return "src/settings.rs tiene la telemetria accesa quando settings.json non dice niente"
    pagina = (QUI.parent / "defaults/frame/settings/main.js").read_text(encoding="utf-8")
    if "this.person.telemetry === true" not in pagina or "else p.telemetry = true;" not in pagina:
        return "le Impostazioni non seguono la telemetria spenta di serie: accenderla non scriverebbe niente"
    # 7. i documenti dicono lo stesso (#7503): docs/security.md la dava accesa, con l'indirizzo
    for f in sorted((QUI.parent / "docs").rglob("*.md")) + [QUI.parent / "defaults/AGENTS.md"]:
        testo = f.read_text(encoding="utf-8")
        if dominio + "/v1" in testo or ("telemetry is **on by default" in testo):
            return f"{f.relative_to(QUI.parent)} dice che la telemetria è accesa o dove va"
    if "**Volta:** Herdr's usage telemetry is off" not in (QUI.parent / "docs/security.md").read_text(encoding="utf-8"):
        return "docs/security.md non dice che in Volta la telemetria di Herdr è spenta"
    return None

# --- VM51-VM52: lo specchio delle release per i tester (#6217) ---

# gh finto: `release download --repo R --dir D --pattern P…` copia in D i file della release finta che
# corrispondono a un motivo, e segna la chiamata. Con VM_GH_ROTTO risponde come un repo che non si vede.
GH_FINTO = r"""import fnmatch, os, shutil, sys
a = sys.argv[1:]
with open(os.environ["VM_GH_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(a) + "\n")
if os.environ.get("VM_GH_ROTTO"):
    sys.stderr.write("HTTP 404: Not Found (https://api.github.com/repos/tester/volta-beta/releases/latest)\n")
    sys.exit(1)
if a[:2] != ["release", "download"]:
    sys.exit(2)
arrivo = a[a.index("--dir") + 1]
motivi = [a[i + 1] for i, x in enumerate(a) if x == "--pattern"]
presi = 0
for nome in os.listdir(os.environ["VM_GH_RELEASE"]):
    if any(fnmatch.fnmatch(nome, m) for m in motivi):
        shutil.copy2(os.path.join(os.environ["VM_GH_RELEASE"], nome), os.path.join(arrivo, nome))
        presi += 1
if not presi:
    sys.stderr.write("no assets match the file pattern\n")
    sys.exit(1)
"""
PACCO_BETA = "herdr-app-macos-aarch64.tar.gz"


def specchio_banco(b: Banco, repo="tester/volta-beta") -> dict:
    """gh finto e, se `repo` non è None, la voce app_specchio in arturo.json."""
    (b.t / "gh.py").write_text(GH_FINTO, encoding="utf-8")
    (b.t / "release").mkdir(exist_ok=True)
    if repo is not None:
        c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
        c["app_specchio"] = repo
        (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    return {"VOLTA_GH": json.dumps([sys.executable, str(b.t / "gh.py")]), "VM_GH_LOG": str(b.t / "gh.log"),
            "VM_GH_RELEASE": str(b.t / "release")}


def release_beta(b: Banco, versione: str, dentro: str = "buono", sha_rotto: bool = False) -> str:
    """La release finta sul repo dei tester: pacchetto, latest.json con versione e sha (senza indirizzo) e
    changelog.md. `dentro`: buono, fuori (un percorso che esce), senza (niente Volta.app). Torna lo sha vero."""
    import hashlib
    import tarfile
    lavoro = b.t / "pacco-beta"
    shutil.rmtree(lavoro, ignore_errors=True)
    exe = lavoro / "Volta.app" / "Contents" / "MacOS" / "Volta"
    exe.parent.mkdir(parents=True)
    exe.write_text("#!/bin/sh\necho herdr-app %s\n" % versione, encoding="utf-8")
    exe.chmod(0o755)
    rel = b.t / "release"
    shutil.rmtree(rel, ignore_errors=True)
    rel.mkdir()
    with tarfile.open(rel / PACCO_BETA, "w:gz") as t:
        if dentro == "senza":
            t.add(str(exe), arcname="Altro.app/Contents/MacOS/Volta")
        else:
            t.add(str(lavoro / "Volta.app"), arcname="Volta.app")
        if dentro == "fuori":
            t.add(str(exe), arcname="../fuori")
    sha = hashlib.sha256((rel / PACCO_BETA).read_bytes()).hexdigest()
    (rel / "latest.json").write_text(json.dumps({"version": versione, "targets": {"macos-aarch64": {
        "sha256": ("0" * 64) if sha_rotto else sha}}}), encoding="utf-8")
    (rel / "changelog.md").write_text("## [%s]\n\n- prova\n" % versione, encoding="utf-8")
    return sha


def specchio_locale(b: Banco) -> dict:
    try:
        return json.loads((b.cache / "canale" / "app" / "latest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ultimo_json(out: str) -> dict:
    try:
        return json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {}


def vm51(b: Banco):
    import hashlib
    import urllib.request
    env = specchio_banco(b)
    app = b.cache / "canale" / "app"
    sha = release_beta(b, "0.1.30")
    rc, out = b.lancia("specchio", **env)
    d = ultimo_json(out)
    if rc != 0 or d.get("esito") != "aggiornato" or d.get("versione") != "0.1.30":
        return f"primo giro dello specchio: rc {rc}, {out[-300:]}"
    if not all("--repo tester/volta-beta" in x and x.startswith("release download") for x in righe(b.t / "gh.log")):
        return f"gh chiamato senza il repo di app_specchio: {righe(b.t / 'gh.log')}"
    voce = specchio_locale(b).get("targets", {}).get("macos-aarch64", {})
    if specchio_locale(b).get("version") != "0.1.30" or voce.get("sha256") != sha or not str(voce.get("url", "")).startswith("file://"):
        return f"latest.json dello specchio: {specchio_locale(b)}"
    with urllib.request.urlopen(voce["url"]) as r:  # noqa: S310 l'app lo apre così, con curl file://
        if hashlib.sha256(r.read()).hexdigest() != sha:
            return "l'indirizzo file:// di latest.json non porta al pacchetto con quello sha"
    if not (app / "0.1.30" / "changelog.md").is_file():
        return "il changelog della release non è nello specchio (l'app lo legge da <canale>/app/<v>/changelog.md)"
    if (b.cache / "canale" / "scarico.noindex").exists():
        return "la cartella di lavoro dello scarico è rimasta"
    # secondo giro: allineato, e il pacchetto non si riscarica
    (b.t / "gh.log").unlink()
    rc, out = b.lancia("specchio", **env)
    if rc != 0 or ultimo_json(out).get("esito") != "allineato" or any(PACCO_BETA in x for x in righe(b.t / "gh.log")):
        return f"secondo giro: rc {rc}, {out[-200:]}, gh {righe(b.t / 'gh.log')}"
    # due release nuove: entra l'ultima, resta quella di prima, la più vecchia si toglie
    for v in ("0.1.31", "0.1.32"):
        release_beta(b, v)
        rc, out = b.lancia("specchio", **env)
        if ultimo_json(out).get("esito") != "aggiornato" or specchio_locale(b).get("version") != v:
            return f"la release {v} non è entrata: {out[-200:]}"
    if sorted(x.name for x in app.iterdir() if x.is_dir()) != ["0.1.31", "0.1.32"]:
        return f"nello specchio restano {sorted(x.name for x in app.iterdir())}, attese 0.1.31 e 0.1.32"
    # un pacchetto sparito dallo specchio torna (stessa release, stesso sha: lo dice solo il file che manca)
    (app / "0.1.32" / PACCO_BETA).unlink()
    rc, out = b.lancia("specchio", **env)
    if ultimo_json(out).get("esito") != "aggiornato" or not (app / "0.1.32" / PACCO_BETA).is_file():
        return f"il pacchetto sparito non è tornato: {out[-200:]}"
    # una release più vecchia non entra
    release_beta(b, "0.1.29")
    rc, out = b.lancia("specchio", **env)
    if rc != 0 or ultimo_json(out).get("esito") != "allineato" or specchio_locale(b).get("version") != "0.1.32":
        return f"una release più vecchia è entrata: {out[-200:]}, {specchio_locale(b).get('version')}"
    # il giro dei programmi fa lo specchio, e stato lo mostra
    release_beta(b, "0.1.33")
    env.update(programmi_banco(b))
    rc, out = b.lancia("programmi", **env)
    if ultimo_json(out).get("specchio", {}).get("esito") != "aggiornato" or specchio_locale(b).get("version") != "0.1.33":
        return f"il giro dei programmi non fa lo specchio: {ultimo_json(out).get('specchio')}"
    stato = ultimo_json(b.lancia("stato", **env)[1])
    if stato.get("programmi", {}).get("specchio", {}).get("versione") != "0.1.33":
        return f"stato senza lo specchio: {stato.get('programmi')}"
    return None


def vm52(b: Banco):
    env = specchio_banco(b, repo=None)
    canale = b.cache / "canale"
    # spento: senza la voce, o con una voce che non è un nome
    for voce in (None, "", "  ", True, 7):
        c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
        c.pop("app_specchio", None)
        if voce is not None:
            c["app_specchio"] = voce
        (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
        release_beta(b, "0.1.30")
        rc, out = b.lancia("specchio", **env)
        if rc != 0 or ultimo_json(out).get("esito") != "spento" or righe(b.t / "gh.log") or canale.exists():
            return f"app_specchio {voce!r}: rc {rc}, {out[-200:]}, gh {righe(b.t / 'gh.log')}"
    rc, out = b.lancia("programmi", **dict(env, **programmi_banco(b)))
    if "specchio" in ultimo_json(out) or righe(b.t / "gh.log"):
        return f"spento, il giro dei programmi lascia traccia dello specchio: {ultimo_json(out).get('specchio')}"
    env = specchio_banco(b)
    # senza gh: lo dice, col rimedio
    vuota = b.t / "vuota"
    vuota.mkdir()
    (b.t / "casa52").mkdir()
    senza = {k: v for k, v in env.items() if k != "VOLTA_GH"}
    rc, out = b.lancia("specchio", **dict(senza, VOLTA_GH="", PATH=str(vuota), HOME=str(b.t / "casa52")))
    if rc != 1 or "gh non c'è" not in ultimo_json(out).get("motivo", ""):
        return f"senza gh: rc {rc}, {out[-200:]}"
    # gh che fallisce: errore col suo motivo
    rc, out = b.lancia("specchio", **dict(env, VM_GH_ROTTO="1"))
    if rc != 1 or "404" not in ultimo_json(out).get("motivo", ""):
        return f"gh che risponde 404: rc {rc}, {out[-200:]}"
    # uno specchio buono, poi le release guaste: resta quello di prima
    release_beta(b, "0.1.30")
    rc, out = b.lancia("specchio", **env)
    if ultimo_json(out).get("esito") != "aggiornato":
        return f"lo specchio buono di partenza non c'è: {out[-200:]}"
    prima = specchio_locale(b)
    guaste = (("sha256 diverso", dict(versione="0.1.31", sha_rotto=True)),
              ("percorso fuori posto", dict(versione="0.1.31", dentro="fuori")),
              ("non c'è Volta.app", dict(versione="0.1.31", dentro="senza")))
    for atteso, come in guaste:
        release_beta(b, **come)
        rc, out = b.lancia("specchio", **env)
        d = ultimo_json(out)
        if rc != 1 or d.get("esito") != "errore" or atteso not in d.get("motivo", ""):
            return f"release guasta ({atteso}): rc {rc}, {out[-250:]}"
        if specchio_locale(b) != prima or (canale / "app" / "0.1.31").exists() or (canale / "scarico.noindex").exists():
            return f"release guasta ({atteso}): lo specchio è cambiato, {sorted(x.name for x in (canale / 'app').iterdir())}"
        if (b.cache / "fuori").exists() or (canale / "fuori").exists():
            return "un percorso fuori posto del pacchetto è stato scritto"
    # una versione che esce dalla cartella dello specchio
    release_beta(b, "0.1.31")
    m = json.loads((b.t / "release" / "latest.json").read_text(encoding="utf-8"))
    m["version"] = "../../fuori"
    (b.t / "release" / "latest.json").write_text(json.dumps(m), encoding="utf-8")
    rc, out = b.lancia("specchio", **env)
    if rc != 1 or ultimo_json(out).get("esito") != "errore" or (b.cache / "fuori").exists() or specchio_locale(b) != prima:
        return f"versione ../../fuori: rc {rc}, {out[-200:]}, fuori {(b.cache / 'fuori').exists()}"
    stato = ultimo_json(b.lancia("stato", **env)[1])
    if stato.get("programmi", {}).get("specchio", {}).get("esito") != "errore":
        return f"l'errore dello specchio non sta nello stato: {stato.get('programmi')}"
    return None


# --- VM53-VM55: git https con gh, disattiva, Arturo dal plugin (#6217, step 3) ---

SORGENTE_HTTPS = "https://github.com/tester/volta-beta.git"

# git spia: segna gli argomenti (una riga JSON per chiamata), poi passa a git vero con l'indirizzo https del
# repository dei tester cambiato in quello del banco. Un indirizzo https senza l'aiutante delle credenziali
# fallisce come un repository privato senza accesso.
GIT_SPIA = r"""import json, os, subprocess, sys
a = sys.argv[1:]
if os.environ.get("VM_GIT_ERRORE"):
    sys.stderr.write(os.environ["VM_GIT_ERRORE"] + "\n")
    sys.exit(128)
with open(os.environ["VM_GIT_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps(a) + "\n")
https = os.environ["VM_HTTPS"]
if https in a and ("clone" in a or "ls-remote" in a) and not any(x.startswith("credential.https://github.com.helper=!") for x in a):
    sys.stderr.write("fatal: could not read Username for 'https://github.com': terminal prompts disabled\n")
    sys.exit(128)
sys.exit(subprocess.run([os.environ["VM_GIT_VERO"]] + [os.environ["VM_VERO"] if x == https else x for x in a]).returncode)
"""

# gh finto per l'aiutante delle credenziali: segna la chiamata e risponde a `auth git-credential get`.
GH_CREDENZIALI = r"""import os, sys
with open(os.environ["VM_GH_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\n")
if sys.argv[1:] == ["auth", "git-credential", "get"]:
    print("username=banco")
    print("password=da-gh")
"""

# Il clone via con togli() dello script: su Windows git scrive i pacchetti di sola lettura, e rmtree non li toglie.
TOGLI_CLONE = r"""
import importlib.util, pathlib, sys
spec = importlib.util.spec_from_file_location("vm", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.togli(pathlib.Path(sys.argv[2]))
"""
PROVA_ACCESSO = r"""
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("vm", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print(json.dumps({u: m.accesso_gh(u) for u in sys.argv[2:]}))
"""


def chiamate_git(f: Path, comando: str) -> list:
    """Le chiamate a git segnate dalla spia che portano quel comando."""
    return [a for a in (json.loads(x) for x in righe(f)) if comando in a]


def vm53(b: Banco):
    (b.t / "git_spia.py").write_text(GIT_SPIA, encoding="utf-8")
    (b.t / "gh53.py").write_text(GH_CREDENZIALI, encoding="utf-8")
    gh = [sys.executable, str(b.t / "gh53.py")]
    log = b.t / "git.log"
    env = {"VOLTA_GIT": json.dumps([sys.executable, str(b.t / "git_spia.py")]), "VM_GIT_LOG": str(log),
           "VM_GIT_VERO": shutil.which("git") or "git", "VM_HTTPS": SORGENTE_HTTPS, "VM_VERO": b.url(),
           "VOLTA_GH": json.dumps(gh), "VM_GH_LOG": str(b.t / "gh.log")}
    # 1. gli argomenti: solo per un https di GitHub, e solo con gh
    altri = ["git@github.com:tester/volta-beta.git", b.url(), "https://example.invalid/tester/volta-beta.git",
             "ssh://git@github.com/tester/volta-beta.git"]
    r = subprocess.run([sys.executable, "-c", PROVA_ACCESSO, str(b.script), SORGENTE_HTTPS, *altri],
                       capture_output=True, text=True, env={**b.env, **env}, timeout=60)
    if r.returncode != 0:
        return f"accesso_gh non gira: {(r.stderr or r.stdout)[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    accesso = d[SORGENTE_HTTPS]
    if len(accesso) != 4 or accesso[0] != "-c" or accesso[2] != "-c" or accesso[1] != "credential.https://github.com.helper=":
        return f"per un https di GitHub git non riceve l'aiutante di gh, col vuoto prima: {accesso}"
    if not accesso[3].startswith("credential.https://github.com.helper=!") or not accesso[3].endswith(" auth git-credential"):
        return f"l'aiutante non è `gh auth git-credential`: {accesso[3]}"
    if any(d[u] for u in altri):
        return f"un indirizzo che non è https di GitHub riceve l'aiutante: { {u: d[u] for u in altri if d[u]} }"
    # 2. git vero, con un aiutante della macchina che risponde sbagliato: vince quello di gh
    if os.name != "nt":
        globale = b.t / "gitconfig53"
        globale.write_text('[credential]\n\thelper = "!f() { echo username=vecchio; echo password=della-macchina; }; f"\n', encoding="utf-8")
        r = subprocess.run(["git", *accesso, "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                           capture_output=True, text=True, timeout=60,
                           env=dict(os.environ, GIT_CONFIG_GLOBAL=str(globale), GIT_CONFIG_NOSYSTEM="1",
                                    GIT_TERMINAL_PROMPT="0", VM_GH_LOG=str(b.t / "gh.log")))
        if "password=da-gh" not in r.stdout:
            return f"git non prende la credenziale da gh: rc {r.returncode}, {(r.stdout + r.stderr)[-300:]}"
        if "auth git-credential get" not in righe(b.t / "gh.log"):
            return f"git non ha chiamato `gh auth git-credential get`: {righe(b.t / 'gh.log')}"
    # 3. il controllo con la sorgente https: clone e fetch portano l'aiutante, davanti al comando
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    c["mod_sorgente"] = SORGENTE_HTTPS
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    rc, out = b.lancia("controlla", **env)
    if rc != 0 or "AGGIORNATO" not in out:
        return f"sorgente https con gh: rc {rc}, {out[-300:]}"
    # Dal 21/11/2026 (#6244) il mod arriva da un tag: ls-remote legge i tag, fetch porta quello firmato.
    for comando in ("ls-remote", "fetch"):
        chiamate = chiamate_git(log, comando)
        if len(chiamate) != 1 or chiamate[0][:4] != accesso or chiamate[0][4] != comando:
            return f"{comando} https non porta l'aiutante di gh davanti al comando: {chiamate}"
    nuova_versione(b, "due")
    log.unlink()
    rc, out = b.lancia("controlla", **env)
    prese = chiamate_git(log, "fetch")
    if rc != 0 or "AGGIORNATO" not in out or len(prese) != 1 or prese[0][:4] != accesso or prese[0][4] != "fetch":
        return f"il fetch https non porta l'aiutante di gh: rc {rc}, {out[-200:]}, {prese}"
    if chiamate_git(log, "init"):
        return "al secondo giro il clone https è stato rifatto"
    # col fetch parziale (--filter=blob:none) il checkout del tag scarica i file dal remoto: senza l'aiutante
    # un repository privato lo rifiuta, se gh non ha configurato git (#6352)
    allineo = chiamate_git(log, "checkout")
    if len(allineo) != 1 or allineo[0][:4] != accesso or allineo[0][4] != "checkout":
        return f"checkout del tag dopo il fetch https non porta l'aiutante di gh: {allineo}"
    # 4. senza gh: il motivo di git, più il rimedio
    vuota = b.t / "vuota"
    vuota.mkdir()
    (b.t / "casa53").mkdir()
    subprocess.run([sys.executable, "-c", TOGLI_CLONE, str(b.script), str(b.cache / "mod-git")], check=True, env=b.env, timeout=60)
    nuova_versione(b, "tre")
    rc, out = b.lancia("controlla", **dict(env, VOLTA_GH="", PATH=str(vuota), HOME=str(b.t / "casa53"), USERPROFILE=str(b.t / "casa53")))
    motivo = b.stato().get("motivo", "")
    if rc != 1 or "could not read Username" not in motivo or "gh non c'è" not in motivo:
        return f"https senza gh: rc {rc}, {out[-200:]}, motivo {motivo!r}"
    # 5. una sorgente che non è https di GitHub gira com'era: nessun argomento in più
    c["mod_sorgente"] = b.url()
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    log.unlink()
    rc, out = b.lancia("controlla", **env)
    if rc != 0 or "AGGIORNATO" not in out:
        return f"sorgente file dopo quella https: rc {rc}, {out[-200:]}"
    if any("credential" in x for a in (json.loads(x) for x in righe(log)) for x in a):
        return "una sorgente file riceve l'aiutante delle credenziali"
    if not chiamate_git(log, "ls-remote") or chiamate_git(log, "ls-remote")[0][0] != "ls-remote":
        return f"ls-remote di una sorgente file non parte col comando: {chiamate_git(log, 'ls-remote')}"
    return None


def vm54(b: Banco):
    dove = b.t / "agenti"
    plist = dove / "org.stellakamikaze.volta.mod.plist"
    ag = {"VOLTA_AGENTE_PROVA": str(dove)}
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    c.update(app_specchio="tester/volta-beta", mod_ramo="volta")
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    rc, out = b.lancia("attiva", b.url(), **ag)
    if rc != 0 or not plist.is_file():
        return f"attiva non mette il controllo orario: rc {rc}, {out}"
    b.lancia("controlla", **ag)
    if not b.mod().is_dir():
        return "il mod di partenza non è installato"
    rc, out = b.lancia("disattiva", **ag)
    dopo = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    if rc != 0 or "DISATTIVO" not in out or plist.exists():
        return f"disattiva non toglie il controllo orario: rc {rc}, {out}, plist {plist.exists()}"
    if dopo != dict(c, mod_sorgente=b.url(), mod_modo="manuale"):
        return f"disattiva: arturo.json {dopo}, attese le voci di prima più mod_modo manuale"
    if "attiva " + b.url() not in out:
        return f"disattiva non dice come riaccendere: {out}"
    if not (b.mod() / "main.js").is_file():
        return "disattiva ha tolto il mod installato"
    # spento davvero: una versione nuova non entra, e il giro del sistema non tocca core, plugin e specchio
    prima = b.versione()
    nuova_versione(b, "due")
    env = dict(programmi_banco(b), **specchio_banco(b), **ag)
    rc, out = b.lancia("controlla", "--sistema", **env)
    if rc != 0 or "MANUALE" not in out or b.versione() != prima:
        return f"dopo disattiva il controllo gira ancora: rc {rc}, {out[-200:]}"
    if righe(b.t / "hc.log") or righe(b.t / "pl.log") or righe(b.t / "gh.log") or (b.cache / "programmi-stato.json").exists():
        return f"dopo disattiva il giro del sistema gira: hc {righe(b.t / 'hc.log')}, gh {righe(b.t / 'gh.log')}"
    if plist.exists():
        return "un controllo dopo disattiva ha rimesso il controllo orario"
    # due volte di fila non rompe, e attiva riaccende tutto
    rc, out = b.lancia("disattiva", **ag)
    if rc != 0:
        return f"disattiva due volte: rc {rc}, {out}"
    rc, out = b.lancia("attiva", b.url(), **ag)
    dopo = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    if rc != 0 or not plist.is_file() or "mod_modo" in dopo:
        return f"attiva dopo disattiva non riaccende: rc {rc}, {out}, {dopo}"
    rc, out = b.lancia("controlla", **ag)
    if rc != 0 or "AGGIORNATO" not in out:
        return f"dopo attiva la versione nuova non entra: rc {rc}, {out[-200:]}"
    # senza arturo.json: lo scrive e non scoppia
    (b.app / "arturo.json").unlink()
    rc, out = b.lancia("disattiva", **ag)
    if rc != 0 or json.loads((b.app / "arturo.json").read_text(encoding="utf-8")) != {"mod_modo": "manuale"}:
        return f"disattiva senza arturo.json: rc {rc}, {out}"
    return None


def arturo_di(b: Banco, env: dict) -> dict:
    return ultimo_json(b.lancia("stato", **env)[1]).get("arturo") or {}


def vm55(b: Banco):
    env, origine, copia = copia_banco(b)
    casa = Path(env["HOME"])
    env["USERPROFILE"] = str(casa)
    plugin = b.t / "plugin" / "0.2.11"
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))

    def config(**voci) -> None:
        (b.app / "arturo.json").write_text(json.dumps({k: v for k, v in dict(c, **voci).items() if v is not None}), encoding="utf-8")

    def file_radice(testo: str | None) -> None:
        f = casa / ".claude" / "arturo" / "radice"
        f.parent.mkdir(parents=True, exist_ok=True)
        if testo is None:
            f.unlink(missing_ok=True)
        else:
            f.write_text(testo, encoding="utf-8")

    # 1. l'ordine: radice di arturo.json, la voce arturo, il file del plugin, installPath
    file_radice(str(b.t / "dal-file") + "\n")
    if arturo_di(b, env) != {"radice": str(copia), "fonte": "config"}:
        return f"con radice in arturo.json: {arturo_di(b, env)}"
    config(radice=None, arturo=["python3", str(b.t / "dalla-voce" / "bin" / "arturo")])
    if arturo_di(b, env) != {"radice": str(b.t / "dalla-voce"), "fonte": "config"}:
        return f"con la voce arturo: {arturo_di(b, env)}"
    config(radice=None, arturo=["python3", "-c", "un lanciatore che non è bin/arturo"])
    if arturo_di(b, env) != {"radice": str(b.t / "dal-file"), "fonte": "file"}:
        return f"senza radice in arturo.json non legge ~/.claude/arturo/radice: {arturo_di(b, env)}"
    file_radice("~/arturo-in-casa\n")
    if arturo_di(b, env).get("radice") != str(casa / "arturo-in-casa"):
        return f"la tilde del file non diventa la casa: {arturo_di(b, env)}"
    for vuoto in ("", "  \n", None):
        file_radice(vuoto)
        if arturo_di(b, env) != {"radice": str(plugin), "fonte": "plugin"}:
            return f"col file {vuoto!r} non ripiega su installPath del plugin: {arturo_di(b, env)}"
    (b.t / "installed_plugins.json").write_text('{"plugins": {}}', encoding="utf-8")
    if arturo_di(b, env) != {"radice": None, "fonte": ""}:
        return f"senza nessuna fonte: {arturo_di(b, env)}"
    clone = casa / ".claude" / "bin" / "arturo"
    clone.parent.mkdir(parents=True, exist_ok=True)
    clone.write_text("", encoding="utf-8")
    if arturo_di(b, env) != {"radice": str(casa / ".claude"), "fonte": "clone"}:
        return f"col solo clone in ~/.claude: {arturo_di(b, env)}"
    clone.unlink()
    # 2. una copia git che arturo.json non nomina non si porta avanti: è l'Arturo installato
    ferma = testa(copia)
    file_radice(str(copia) + "\n")
    rc, out = b.lancia("programmi", "--subito", **env)
    d = esito_copia(out)
    if testa(copia) != ferma or d.get("esito") != "assente" or "Arturo installato" not in d.get("motivo", ""):
        return f"la copia detta dal file del plugin si è mossa o non lo dice: {d}"
    config()
    rc, out = b.lancia("programmi", "--subito", **env)
    if testa(copia) != testa(origine) or esito_copia(out).get("esito") != "aggiornato":
        return f"la copia nominata da arturo.json non va più avanti: {esito_copia(out)}"
    # 3. trova-progetti.md arriva accanto al mod, e si aggiorna
    for testo in ("# Trova i progetti\n", "# Trova i progetti, due\n"):
        (b.repo / "arturo" / "trova-progetti.md").write_text(testo, encoding="utf-8")
        nuova_versione(b, testo.strip())
        rc, out = b.lancia("controlla", **env)
        arrivato = b.app / "trova-progetti.md"
        if rc != 0 or not arrivato.is_file() or arrivato.read_text(encoding="utf-8") != testo:
            return f"trova-progetti.md non arriva accanto al mod: rc {rc}, {out[-200:]}"
    return None


# --- VM56: il programma di Volta prima di herdr-app nel PATH (#6233) ---
# Herdr ufficiale finto: boccia il mod di Volta come lo 0.1.14 sulla macchina Windows il 20/11/2026.
UFFICIALE_FINTO = """#!/bin/sh
echo "$@" >> "$VM_UFFICIALE_LOG"
echo "herdr-app: Could not find export 'ScrollHandle' in module 'gpui-base'"
exit 1
"""
VOLTA_FINTA = """#!/bin/sh
echo "$@" >> "$VM_VOLTA_LOG"
[ "$1" = check ] && [ -e "$2/ROTTO" ] && exit 1
exit 0
"""


def vm56(b: Banco):
    env = programmi_banco(b)
    casa = Path(env["HOME"])
    windows = os.name == "nt"
    nome = "herdr-app.exe" if windows else "herdr-app"
    # Il PATH del banco senza le cartelle che hanno già un herdr-app: decide solo quello finto.
    puliti = [d for d in os.environ.get("PATH", "").split(os.pathsep)
              if d and not any((Path(d) / n).exists() for n in ("herdr-app", "herdr-app.exe", "herdr-app.cmd"))]
    nel_path = b.t / "herdr-ufficiale"
    nel_path.mkdir()
    locale = casa / "AppData" / "Local"
    ufficiale_log, volta_log = b.t / "ufficiale.log", b.t / "volta.log"
    env.update(VOLTA_HERDR_APP="", USERPROFILE=str(casa), LOCALAPPDATA=str(locale),
               PATH=os.pathsep.join([str(nel_path)] + puliti), VM_UFFICIALE_LOG=str(ufficiale_log),
               VM_VOLTA_LOG=str(volta_log))
    volta = (locale / "Programs" / "volta-celeste" / "herdr-app.exe" if windows
             else casa / "Applications" / "Volta.app" / "Contents" / "MacOS" / "Volta")

    def finto(dove: Path, testo: str) -> Path:
        dove.parent.mkdir(parents=True, exist_ok=True)
        dove.write_text(testo, encoding="utf-8")
        dove.chmod(0o755)
        return dove

    def scelto(**altro: str):
        return ultimo_json(b.lancia("stato", **dict(env, **altro))[1]).get("herdr_app", "manca")

    def e(scelta, atteso: Path) -> bool:
        return (isinstance(scelta, list) and len(scelta) == 1
                and os.path.normcase(str(scelta[0])) == os.path.normcase(str(atteso)))

    # 1. l'ordine: niente, ~/.local/bin, il PATH, la Volta installata
    if scelto() is not None:
        return f"senza Volta e senza herdr-app sceglie {scelto()}"
    in_casa = finto(casa / ".local" / "bin" / nome, UFFICIALE_FINTO)
    if not e(scelto(), in_casa):
        return f"con herdr-app solo in ~/.local/bin sceglie {scelto()}"
    ufficiale = finto(nel_path / nome, UFFICIALE_FINTO)
    if not e(scelto(), ufficiale):
        return f"con herdr-app nel PATH e senza Volta sceglie {scelto()}"
    volta.parent.mkdir(parents=True)
    if not e(scelto(), ufficiale):
        return f"con la cartella di Volta vuota sceglie {scelto()}"
    finto(volta, VOLTA_FINTA)
    if not e(scelto(), volta):
        return f"con Volta installata e un herdr-app nel PATH sceglie {scelto()}"
    if windows:
        if not e(scelto(LOCALAPPDATA=""), volta):
            return f"senza LOCALAPPDATA non cerca in AppData\\Local della casa: {scelto(LOCALAPPDATA='')}"
        return None
    # 2. il controllo del mod passa dalla Volta installata: l'Herdr del PATH lo boccerebbe
    rc, out = b.lancia("controlla", **env)
    if rc != 0 or "AGGIORNATO" not in out or b.stato().get("rifiutata"):
        return f"il mod non entra con un Herdr nel PATH che lo boccia: rc {rc}, {out[-200:]}, {b.stato()}"
    if [r.split()[0] for r in righe(volta_log)] != ["check"] or righe(ufficiale_log):
        return f"il controllo non è passato dalla sola Volta: Volta {righe(volta_log)}, Herdr {righe(ufficiale_log)}"
    # 3. anche il riavvio dell'app parla con la Volta installata
    volta_log.unlink()
    (casa / "Applications" / "Volta.app.new.json.noindex").write_text('{"version": "0.1.17"}', encoding="utf-8")
    rc, out = b.lancia("programmi", **dict(env, VOLTA_APP_PACCHETTO=str(casa / "Applications" / "Volta.app"),
                                           VOLTA_ORA="3", VOLTA_FERMO="7200"))
    app = ultimo_json(out).get("app") or {}
    if app.get("esito") != "riavviata" or "do app.update" not in righe(volta_log) or righe(ufficiale_log):
        return f"il riavvio non è passato dalla sola Volta: {app}, Volta {righe(volta_log)}, Herdr {righe(ufficiale_log)}"
    return None


def vm57(b: Banco):
    logs = b.t / "logs"
    logs.mkdir()
    mod, sync = logs / "volta-mod.log", logs / "volta-sync.log"
    env = {"VOLTA_LOGS": str(logs), "VOLTA_LOG_MAX": "1000"}
    mod.write_text("a" * 2000, encoding="utf-8")
    sync.write_text("b" * 100, encoding="utf-8")
    # launchd tiene il log aperto in coda: dopo la rotazione deve scrivere nel file vuoto, non nel .1
    tenuto = open(mod, "a", encoding="utf-8")  # noqa: SIM115
    try:
        rc, out = b.lancia("log", **env)
        if rc != 0 or json.loads(out.splitlines()[-1]).get("ruotati") != ["volta-mod.log"]:
            return f"log: rc {rc}, {out[-200:]}"
        tenuto.write("dopo\n")
        tenuto.flush()
    finally:
        tenuto.close()
    if mod.read_text(encoding="utf-8") != "dopo\n":
        return f"dopo la rotazione chi tiene il file aperto non scrive in testa al file vuoto: {mod.read_bytes()[:40]!r}"
    if (logs / "volta-mod.1.log").read_text(encoding="utf-8") != "a" * 2000:
        return "volta-mod.1.log non ha il log di prima"
    if sync.read_text(encoding="utf-8") != "b" * 100 or (logs / "volta-sync.1.log").exists():
        return "un log sotto LOG_MAX è stato ruotato"
    # altre quattro rotazioni: restano al più LOG_TENUTI vecchi, il più nuovo in .1
    for i in range(4):
        mod.write_text(str(i) * 1500, encoding="utf-8")
        rc, out = b.lancia("controlla", **env)
        if "LOG: volta-mod.log ruotato" not in out:
            return f"il controllo non ruota i log: {out[-200:]}"
    if (logs / "volta-mod.4.log").exists() or not (logs / "volta-mod.3.log").exists():
        return f"vecchi tenuti: {sorted(x.name for x in logs.iterdir())}"
    if (logs / "volta-mod.1.log").read_text(encoding="utf-8")[:1] != "3":
        return "volta-mod.1.log non è il log più recente"
    return None


def vm58(b: Banco):
    """Un guasto provocato si ritrova nell'archivio, senza segreti né la casa della persona."""
    import zipfile  # noqa: PLC0415
    reg, applog, logs, uscita = b.t / "reg", b.t / "applog", b.t / "logs", b.t / "uscita"
    for d in (reg, applog, logs):
        d.mkdir()
    casa = str(Path.home())
    ora = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    (reg / ("eventi-%s.jsonl" % time.strftime("%Y-%m-%d"))).write_text(
        json.dumps({"ora": ora, "fonte": "sonda", "evento": "giro", "esito": "ok", "ms": 300}) + "\n"
        + json.dumps({"ora": ora, "fonte": "sonda", "evento": "exec", "macchina": "m1", "esito": "tetto",
                      "errore": "hc exec scaduto token=abc123456789", "livello": "errore"}) + "\n", encoding="utf-8")
    (applog / "volta.log").write_text(
        "INFO Volta parte\nERROR panic: guasto-provocato at %s/.cache/volta/x.rs\n" % casa
        + "WARN Authorization: Bearer abcdefghijk12345 per ada@example.com da /Users/ada\n", encoding="utf-8")
    (logs / "volta-mod.log").write_text("ERRORE: clone https://utente:pw-segreta@github.com/r ghp_ABCDEFGHIJKLMNOP1234\n", encoding="utf-8")
    b.cache.mkdir(exist_ok=True)
    (b.cache / "mod-stato.json").write_text('{"esito": "errore", "motivo": "guasto-dello-stato"}', encoding="utf-8")
    (b.cache / "sessioni.json").write_text('{"titolo": "conversazione-privata"}', encoding="utf-8")
    (b.app / "settings.json").write_text('{"telemetry": false, "secret_x": "valore-privato"}', encoding="utf-8")
    env = {"VOLTA_REGISTRO": str(reg), "VOLTA_LOG_DIR": str(applog), "VOLTA_LOGS": str(logs),
           "VOLTA_HC": json.dumps(["false"]), "VOLTA_CLAUDE": json.dumps(["false"])}
    rc, out = b.lancia("diagnosi", "--uscita", str(uscita), **env)
    archivi = list(uscita.glob("volta-diagnosi-*.zip"))
    if rc != 0 or len(archivi) != 1 or "DIAGNOSI:" not in out:
        return f"diagnosi: rc {rc}, archivi {archivi}, {out[-200:]}"
    with zipfile.ZipFile(str(archivi[0])) as z:
        dentro = {n: z.read(n).decode("utf-8") for n in z.namelist()}
    tutto = "\n".join(dentro.values())
    for nome in ("versioni.json", "impostazioni.json", "indice.json", "stati/mod-stato.json", "registro/errori.jsonl",
                 "log/volta.log", "log/volta-mod.log"):
        if nome not in dentro:
            return f"manca {nome} nell'archivio: {sorted(dentro)}"
    if "tetto" not in dentro["registro/errori.jsonl"] or '"esito":"ok"' in dentro["registro/errori.jsonl"].replace(" ", ""):
        return f"errori.jsonl deve tenere solo avvisi ed errori: {dentro['registro/errori.jsonl'][:200]}"
    if "panic: guasto-provocato" not in dentro["log/volta.log"] or "guasto-dello-stato" not in dentro["stati/mod-stato.json"]:
        return "il guasto provocato non si ritrova nei log o negli stati dell'archivio"
    for segreto in ("abc123456789", "abcdefghijk12345", "ada@example.com", "pw-segreta", "ghp_ABCDEFGHIJKLMNOP",
                    "valore-privato", "conversazione-privata", casa, "/Users/ada"):
        if segreto in tutto:
            return f"nell'archivio c'è {segreto!r}"
    if "~/.cache/volta/x.rs" not in dentro["log/volta.log"] or "/Users/<utente>" not in dentro["log/volta.log"]:
        return f"la casa non diventa ~ o il nome utente non diventa <utente>: {dentro['log/volta.log'][:300]}"
    return None


def archivio_di(b: Banco, righe: list, sessioni: dict, log: str) -> dict:
    """I file dell'archivio di `diagnosi`, con un registro, un sessioni.json e un volta.log finti."""
    import zipfile  # noqa: PLC0415
    reg, applog, logs, uscita = b.t / "reg", b.t / "applog", b.t / "logs", b.t / "uscita"
    for d in (reg, applog, logs):
        d.mkdir()
    (reg / ("eventi-%s.jsonl" % time.strftime("%Y-%m-%d"))).write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in righe), encoding="utf-8")
    (applog / "volta.log").write_text(log, encoding="utf-8")
    b.cache.mkdir(exist_ok=True)
    (b.cache / "sessioni.json").write_text(json.dumps(sessioni), encoding="utf-8")
    rc, out = b.lancia("diagnosi", "--uscita", str(uscita), VOLTA_REGISTRO=str(reg), VOLTA_LOG_DIR=str(applog),
                       VOLTA_LOGS=str(logs), VOLTA_HC=json.dumps(["false"]), VOLTA_CLAUDE=json.dumps(["false"]))
    archivi = list(uscita.glob("volta-diagnosi-*.zip"))
    if rc != 0 or len(archivi) != 1:
        raise RuntimeError(f"diagnosi: rc {rc}, {out[-200:]}")
    with zipfile.ZipFile(str(archivi[0])) as z:
        return {n: z.read(n).decode("utf-8") for n in z.namelist()}


def vm100(b: Banco):
    """Nomi di progetti, cartelle e macchine: nell'archivio solo etichette, le stesse in ogni file."""
    casa, ora = str(Path.home()), time.strftime("%Y-%m-%dT%H:%M:%S%z")
    r = {"ora": ora, "fonte": "sonda"}
    righe = [
        {**r, "evento": "lancio", "progetto": "cliente-rossi", "macchina": "mac-di-rossi", "casa": casa, "config": "",
         "cartella": casa + "/Progetti/Studio Bianchi", "esito": "errore", "livello": "errore",
         "errore": "non parte in %s/Progetti/Studio Bianchi (cartella non fidata)" % casa},
        {**r, "evento": "giro", "esito": "errore", "livello": "errore",
         "errore": "OSError: No space left: '/Volumes/Disco Neri/gara-verdi/x.json'"},
        {**r, "evento": "giro", "esito": "errore", "livello": "errore",
         "errore": "manca -Users-ada-Progetti-gara-gialli e C:\\Lavori\\gara-viola\\a.txt"},
        {**r, "evento": "hc exec", "macchina": "Torre-Blu", "esito": "rc 4", "livello": "errore",
         "errore": '{"error":{"hint":"machines: mac-di-rossi, la-grigia","message":"unknown machine"}}'},
        {**r, "evento": "giro", "esito": "parziale", "spente": "torre-blu, mac-di-rossi", "livello": "errore",
         "errore": "non rispondono: torre-blu, mac-di-rossi"},
        # Un nome corto si riconosce solo dal campo, un percorso con lo spazio in fondo solo dalle virgolette.
        {**r, "evento": "allinea", "progetto": "gas", "esito": "errore", "livello": "errore",
         "errore": "No such file: '/Volumes/Archivio/Cliente Fucsia'"},
    ]
    sessioni = {"macchine": [{"macchina": "nodo-ocra", "host": "nodo-ocra.local", "alias": ["ocra-vecchio"]}],
                "sessioni": [{"progetto": "gara-rosa", "cartella": casa + "/Progetti/gara-rosa", "titolo": "x"}]}
    log = ("ERROR layout on \"torre-blu\" could not save: ssh: connect to host casa-indaco.local port 22\n"
           "WARN apro gara-rosa su ocra-vecchio da https://nodo-ocra.tail12ab.ts.net/volta/app/latest.json\n"
           "WARN cwd:%s/Progetti/gara-rosa/sotto/b.txt e /private/tmp/gara-lilla/c.txt\n"
           "INFO legge %s/.config/herdr-app/view.json, scrive /fine\n" % (casa, casa))
    dentro = archivio_di(b, righe, sessioni, log)
    tutto = "\n".join(dentro.values()).lower()
    for nome in ("rossi", "bianchi", "neri", "verdi", "gialli", "viola", "torre-blu", "grigia", "ocra", "rosa", "indaco",
                 "lilla", "tail12ab", "progetti/", "fucsia", '"gas"'):
        if nome in tutto:
            dove = [n for n, t in dentro.items() if nome in t.lower()]
            return f"nell'archivio c'è {nome!r}, in {dove}"
    e = [json.loads(x) for x in dentro["registro/errori.jsonl"].splitlines()]
    lancio, macchine, giro = e[0], e[3], e[4]
    if lancio["progetto"] != "progetto-1" or lancio["cartella"] not in lancio["errore"] or not lancio["cartella"].startswith("cartella-"):
        return f"la cartella e il suo errore non hanno la stessa etichetta: {lancio}"
    if giro["spente"] != "%s, %s" % (macchine["macchina"], lancio["macchina"]) or giro["spente"] not in giro["errore"]:
        return f"le macchine cambiano etichetta da una riga all'altra: {giro} {macchine['macchina']} {lancio['macchina']}"
    if macchine["macchina"] not in dentro["log/volta.log"]:
        return f"nel log la macchina non ha l'etichetta del registro: {dentro['log/volta.log']}"
    for resta in ("~/.config/herdr-app/view.json", "scrive /fine", "/volta/app/latest.json"):
        if resta not in dentro["log/volta.log"]:
            return f"non si legge più {resta!r}: {dentro['log/volta.log']}"
    if lancio["casa"] != "~":
        return f"la casa non è ~: {lancio['casa']}"
    return None


def vm101(b: Banco):
    """Un guasto del mattino resta in errori.jsonl anche dietro 1 MB di battiti e migliaia di giri parziali."""
    r = {"ora": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "fonte": "sonda"}
    righe = [{**r, "evento": "congedo", "esito": "rifiutato", "errore": "guasto-del-mattino", "livello": "errore"}]
    righe += [{**r, "evento": "giro", "esito": "parziale", "errore": "non rispondono: torre", "livello": "errore"}] * 2000
    righe += [{**r, "evento": "giro", "esito": "ok", "livello": "info", "errore": "x" * 150}] * 5000
    righe += [{**r, "evento": "note", "esito": "errore", "errore": "n. %d" % i, "livello": "errore"} for i in range(130)]
    e = [json.loads(x) for x in archivio_di(b, righe, {}, "")["registro/errori.jsonl"].splitlines()]
    if not any(x.get("errore") == "guasto-del-mattino" for x in e):
        return f"il guasto del mattino manca: {len(e)} righe"
    note = [x["errore"] for x in e if x["evento"] == "note" and "altre" not in x]
    if note != ["n. %d" % i for i in range(30, 130)]:
        return f"delle note restano {len(note)} righe, da {note[:1]}"
    altre = {x["evento"]: x["altre"] for x in e if "altre" in x}
    if altre != {"giro": 1995, "note": 30}:
        return f"le righe tolte non sono contate: {altre}"
    return None


def vm59(b: Banco):
    niente_windows("il comando volta non si scrive: comando_volta() è per Mac e Linux")
    bin_ = b.t / "bin"
    rc, out = b.lancia("controlla", VOLTA_BIN=str(bin_))
    f = bin_ / "volta"
    if not f.is_file() or not os.access(str(f), os.X_OK):
        return f"il controllo non scrive il comando volta eseguibile: rc {rc}, {out[-200:]}"
    testo = f.read_text(encoding="utf-8")
    if str(b.app / "volta_mod.py") not in testo or "# volta:" not in testo:
        return f"il comando volta non passa a volta_mod.py della casa: {testo}"
    # volta stato va a volta_mod.py, volta status a herdr-app (finto accanto, nella stessa cartella)
    shutil.copy2(str(b.script), str(b.app / "volta_mod.py"))
    (bin_ / "herdr-app").write_text("#!/bin/sh\necho herdr-app \"$@\"\n", encoding="utf-8")
    (bin_ / "herdr-app").chmod(0o755)
    r = subprocess.run([str(f), "stato"], capture_output=True, text=True, env=b.env, timeout=60)
    if r.returncode != 0 or '"modo"' not in r.stdout:
        return f"volta stato non arriva a volta_mod.py: rc {r.returncode}, {(r.stdout + r.stderr)[-200:]}"
    r = subprocess.run([str(f), "status", "--json"], capture_output=True, text=True, env=b.env, timeout=60)
    if r.stdout.strip() != "herdr-app status --json":
        return f"volta status non arriva a herdr-app: {(r.stdout + r.stderr)[-200:]}"
    altro = "#!/bin/sh\necho un altro volta\n"
    f.write_text(altro, encoding="utf-8")
    b.lancia("controlla", VOLTA_BIN=str(bin_))
    if f.read_text(encoding="utf-8") != altro:
        return "il controllo ha scritto sopra un volta che non è suo"
    return None


def vm62(b: Banco):
    def giro(atteso: str) -> str:
        rc, out = b.lancia("controlla")
        if atteso not in out or (rc == 0) != (atteso in ("AGGIORNATO", "ALLINEATO")):
            return f"atteso {atteso}: rc {rc}, {out[-240:]}"
        return ""

    def main_js() -> str:
        return (b.mod() / "main.js").read_text(encoding="utf-8")

    if giro("AGGIORNATO") or b.versione().get("tag") != "volta-mod-1":
        return f"prima installazione da volta-mod-1: {b.versione()}"
    noto = json.loads((b.cache / "mod-tag.json").read_text(encoding="utf-8"))
    if noto.get("n") != 1 or noto.get("tag") != "volta-mod-1" or not noto.get("tag_oggetto"):
        return f"mod-tag.json dopo la prima installazione: {noto}"
    # 1. un commit sul ramo senza tag non arriva
    (b.repo / "arturo/mods/arturo/main.js").write_text("// senza tag\n", encoding="utf-8")
    g(b.repo, "commit", "-qam", "senza tag")
    if giro("ALLINEATO") or main_js() != "// uno\n":
        return f"un push senza tag è arrivato: {giro('ALLINEATO')}, main.js {main_js()!r}"
    # 2. tag leggero, chiave estranea, tag firmato ripubblicato con un altro nome: compromesso, mod fermo
    estranea = b.t / "estranea"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "estranea", "-f", str(estranea)], check=True)
    uno = g(b.repo, "rev-parse", "refs/tags/volta-mod-1")
    gnupg = b.t / "gnupg"

    def con_gpg() -> None:
        """Un tag con firma GPG di una chiave nel portachiavi: verify-tag lo passerebbe senza i firmatari (9/12/2026)."""
        gnupg.mkdir(mode=0o700, exist_ok=True)
        e = dict(os.environ, GNUPGHOME=str(gnupg))
        subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Banco <banco@example.invalid>", "ed25519", "sign", "1d"],
                       check=True, capture_output=True, env=e)
        subprocess.run(["git", "-c", "gpg.format=openpgp", "-c", "user.signingkey=banco@example.invalid", "tag", "-s", "-m",
                        "volta-mod-2", "volta-mod-2"], cwd=b.repo, check=True, capture_output=True, env=e)
        b.env.update(GNUPGHOME=str(gnupg), PATH="%s%s%s" % (b.env.get("PATH", os.environ.get("PATH", "")), os.pathsep,
                                                           os.path.dirname(shutil.which("gpg"))))

    if not c_e_gpg():
        A_META.add("VM62")
        dichiara("VM62, una parte", NIENTE_GPG)
    for come, crea, parola in (("leggero", lambda: g(b.repo, "tag", "volta-mod-2"), "tag senza firma"),
                               ("estranea", lambda: b.tagga(estranea, "volta-mod-2"), "No principal matched"),
                               ("rinominato", lambda: g(b.repo, "update-ref", "refs/tags/volta-mod-2", uno), "ripubblicato"),
                               *((("gpg", con_gpg, "firma non SSH"),) if c_e_gpg() else ())):
        crea()
        for volta in (1, 2):
            if giro("COMPROMESSO"):
                return f"{come}, giro {volta}: {giro('COMPROMESSO')}"
            s = b.stato()
            if s.get("esito") != "compromesso" or parola not in s.get("motivo", "") or main_js() != "// uno\n":
                return f"{come}, giro {volta}: stato {s}, main.js {main_js()!r}"
            if volta == 1:
                dal = s.get("dal")
            elif s.get("dal") != dal:
                return f"{come}: il primo rifiuto non resta in dal ({dal} poi {s.get('dal')})"
        if b.versione().get("tag") != "volta-mod-1":
            return f"{come}: VERSIONE cambiata {b.versione()}"
        g(b.repo, "tag", "-d", "volta-mod-2")
        (b.cache / "mod-stato.json").unlink()
    # 3. il tag firmato buono arriva e chiude il rifiuto
    b.tagga(nome="volta-mod-2")
    if giro("AGGIORNATO") or main_js() != "// senza tag\n" or b.stato().get("esito") != "aggiornato":
        return f"volta-mod-2 firmato: main.js {main_js()!r}, stato {b.stato()}"
    # 4. niente ritorno indietro: il tag più alto tolto, o lo stesso N con un altro oggetto
    secondo = g(b.repo, "rev-parse", "refs/tags/volta-mod-2")
    g(b.repo, "tag", "-d", "volta-mod-2")
    if giro("COMPROMESSO") or "più vecchio" not in b.stato().get("motivo", "") or main_js() != "// senza tag\n":
        return f"tag più alto tolto: {b.stato()}"
    (b.repo / "arturo/mods/arturo/main.js").write_text("// altro\n", encoding="utf-8")
    g(b.repo, "commit", "-qam", "altro")
    b.tagga(nome="volta-mod-2")
    if g(b.repo, "rev-parse", "refs/tags/volta-mod-2") == secondo:
        return "il banco non ha fatto un volta-mod-2 diverso"
    if giro("COMPROMESSO") or "cambiato" not in b.stato().get("motivo", "") or main_js() != "// senza tag\n":
        return f"stesso N con un altro oggetto: {b.stato()}"
    # 5. senza tag nel repository: errore, non compromissione
    for t in g(b.repo, "tag", "-l").split():
        g(b.repo, "tag", "-d", t)
    rc, out = b.lancia("controlla")
    if rc != 1 or b.stato().get("esito") != "errore" or "dirama.py" not in b.stato().get("motivo", ""):
        return f"senza tag: rc {rc}, {out[-200:]}, {b.stato()}"
    # 6. senza il file delle firme: compromesso (non si installa un mod che non si sa verificare)
    b.tagga(nome="volta-mod-9")
    (b.firme / "volta.allowed_signers").unlink()
    if giro("COMPROMESSO") or main_js() != "// senza tag\n":
        return f"senza allowed_signers: {b.stato()}"
    return None


FIGLIO_VM63 = r"""
import importlib.util, json, os, subprocess, sys
spec = importlib.util.spec_from_file_location("vm", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
if os.name != "nt":
    print(json.dumps({"popen": subprocess.Popen.__name__})); raise SystemExit
visti = []
vero = subprocess._winapi.CreateProcess
def spia(*a):
    visti.append(a[5])
    return vero(*a)
subprocess._winapi.CreateProcess = spia
subprocess.run([sys.executable, "-c", "pass"], capture_output=True)
subprocess.Popen([sys.executable, "-c", "pass"], creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP).wait()
print(json.dumps({"popen": subprocess.Popen.__name__, "flag": visti}))
"""


def vm63(b: Banco):
    r = subprocess.run([sys.executable, "-c", FIGLIO_VM63, str(b.script)], capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return "il figlio non risponde: rc %d, %s" % (r.returncode, (r.stdout + r.stderr)[-240:])
    # Il controllo sul testo vale su ogni sistema: così il suo veleno morde anche sul Mac (#6846).
    if 'staccato = ({"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)' not in b.script.read_text(encoding="utf-8"):
        return "il generatore delle immagini non nasce con CREATE_NO_WINDOW"
    # I lanci staccati del mod: 0x00000008 è DETACHED_PROCESS, scritto in cifre perché il nome manca fuori da Windows.
    staccati = ["%s:%d" % (f.name, n) for f in sorted(MOD_JS.glob("*.py"))
                for n, riga in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
                if re.search(r"\b0x0*8\b|DETACHED_PROCESS", riga.split("#")[0])]
    if staccati:
        return "un lancio del mod usa DETACHED_PROCESS e apre finestre su Windows: %s" % ", ".join(staccati)
    if os.name != "nt":
        return "" if d["popen"] == "Popen" else "fuori da Windows subprocess.Popen è cambiato: %s" % d["popen"]
    nascosto, staccato, gruppo = 0x08000000, 0x00000008, 0x00000200
    flag = d.get("flag") or []
    if len(flag) != 2:
        return "attesi due figli, visti %d: %s" % (len(flag), flag)
    if not all(f & nascosto for f in flag):
        return "un figlio parte senza CREATE_NO_WINDOW: %s" % [hex(f) for f in flag]
    if any(f & staccato for f in flag):
        return "un figlio parte con DETACHED_PROCESS, che annulla CREATE_NO_WINDOW: %s" % [hex(f) for f in flag]
    if not flag[1] & gruppo:
        return "CREATE_NEW_PROCESS_GROUP chiesto dal chiamante è sparito: %s" % hex(flag[1])
    return ""


PROVA_TEMPI = r"""
const [aggiorna, leggiSenzaFermarsi] = JSON.parse(process.argv[1]);
// un orologio finto: exec dura 7 s, la lettura del file 3 s
let ora = 1_000_000;
Date.now = () => ora;
let scoppia = false;
const exec = async () => { ora += 7000; if (scoppia) throw new Error("oltre il tetto"); return { code: 0, stdout: "", stderr: "" }; };
const registrati = [];
const registra = (evento, campi = {}) => registrati.push({ evento, ms: campi.ms, livello: campi.livello ?? null });
const C = new Function("exec", "registra", "svuotaRegistro", "tettoDi", "entroDi", "REGISTRO_MS", "oraQui", "dormitiDa",
  `return class {\n${leggiSenzaFermarsi}\n${aggiorna}\n}`)(exec, registra, () => {}, () => 60000, () => ["--entro", "55"], 30000,
  () => "2026-11-24T10:00:00", () => 0);
const esiti = {};
for (const caso of ["ok", "scoppia"]) {
  scoppia = caso === "scoppia";
  registrati.length = 0;
  const o = new C();
  o.script = "sonda"; o.py = "python3"; o.file = "sessioni.json";
  o.leggi = async () => { ora += 3000; };
  o.battito = o.sciogliAppese = o.passiCongedo = o.giraCoda = o.riprendiFerme = o.sincronizzaNote = o.giraDavanti = o.rianimaGuardia = () => {};
  const corse = [];
  const cx = { spawn: (fn) => { corse.push(fn(cx)); }, notify() {} };
  o.aggiorna(cx, false);
  await Promise.all(corse);
  esiti[caso] = registrati.filter((x) => x.evento.startsWith("giro"));
}
console.log(JSON.stringify(esiti));
"""


def vm64(b: Banco):
    """D3 (24/11/2026): il giro registra quanto ha aspettato exec e quanto la lettura, a livello debug."""
    volta = (MOD_JS / "volta.js").read_text(encoding="utf-8")
    aggiorna = metodo(volta, "aggiorna(cx, gesto = true) {")
    lsf = metodo(volta, "async leggiSenzaFermarsi(cx) {")
    if not aggiorna or not lsf:
        return "in volta.js mancano aggiorna o leggiSenzaFermarsi"
    node = shutil.which("node")
    if not node:
        return None
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_TEMPI, json.dumps([aggiorna, lsf])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"il giro di volta.js non gira: {(r.stderr or r.stdout).strip()[-200:]}"
    avuto = json.loads(r.stdout.strip().splitlines()[-1])
    atteso = [{"evento": "giro exec", "ms": 7000, "livello": "debug"}, {"evento": "giro lettura", "ms": 3000, "livello": "debug"},
              {"evento": "giro", "ms": 10000, "livello": None}]
    if avuto["ok"] != atteso:
        return f"il giro non dice quanto ha aspettato exec e quanto la lettura (7 s e 3 s, a livello debug): {avuto['ok']}"
    if avuto["scoppia"] != atteso:
        return f"con exec che scoppia il giro non registra lo stesso exec e lettura: {avuto['scoppia']}"
    return None


def vm65(b: Banco):
    niente_windows("non c'è la sandbox del controllo orario, né il socket Unix del core")
    env = notte(programmi_banco(b))
    rc, out = b.lancia("programmi", "--subito", **dict(env, VOLTA_SANDBOX="1"))
    log = righe(b.t / "hc.log")
    richiesta = b.cache / "core-richiesta.json"
    if any(x.startswith("update") for x in log):
        return f"dalla sandbox il core si è aggiornato: {log}"
    st = json.loads(out)["core"]
    if st.get("esito") != "rimandato" or st.get("verso") != "0.1.20":
        return f"dalla sandbox l'esito non è rimandato verso 0.1.20: {st}"
    if not richiesta.exists() or json.loads(richiesta.read_text(encoding="utf-8")).get("verso") != "0.1.20":
        return f"dalla sandbox manca la richiesta per l'agente del core: {richiesta.exists()}"
    prima = richiesta.read_text(encoding="utf-8")
    time.sleep(0.05)
    b.lancia("programmi", "--subito", **dict(env, VOLTA_SANDBOX="1"))
    if richiesta.read_text(encoding="utf-8") != prima:
        return "la richiesta si riscrive a ogni giro: WatchPaths sveglierebbe l'agente ogni ora per niente"
    b.lancia("programmi", "--subito", **dict(env, VOLTA_SANDBOX="1", VM_HC_GIRA="0.1.20"))
    if richiesta.exists():
        return "col core allineato la richiesta resta"


def vm77(b: Banco):
    if not hasattr(socket, "AF_UNIX"):
        return None
    env = notte(programmi_banco(b))
    log = b.t / "hc.log"
    caduto = b.t / "caduto.sock"
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(str(caduto))
    s.close()  # il file resta, nessuno ascolta: come un core caduto
    for nome, via in (("assente", b.t / "nessuno.sock"), ("caduto", caduto)):
        log.unlink(missing_ok=True)
        rc, out = b.lancia("programmi", "--subito", **dict(env, VOLTA_SANDBOX="1", HC_SOCKET=str(via)))
        if righe(log):
            return f"dalla sandbox, socket {nome}, il giro ha chiamato hc (avvierebbe il core): {righe(log)}"
        st = json.loads(out)["core"]
        if st.get("esito") != "spento":
            return f"dalla sandbox, socket {nome}, l'esito del core non è spento: {st}"
        if (b.cache / "core-richiesta.json").exists():
            return f"dalla sandbox, socket {nome}, è nata la richiesta per l'agente del core"
    uscita = b.t / "diag"
    uscita.mkdir()
    rc, out = b.lancia("diagnosi", "--uscita", str(uscita), **dict(env, VOLTA_SANDBOX="1", HC_SOCKET=str(caduto)))
    if rc != 0 or any(x.startswith("server") for x in righe(log)):
        return f"dalla sandbox, a core spento, la diagnosi ha chiamato hc o è caduta: rc {rc}, {righe(log)}"
    for sandbox, via in (("1", env["HC_SOCKET"]), ("0", str(caduto))):
        log.unlink(missing_ok=True)
        b.lancia("programmi", "--subito", **dict(env, VOLTA_SANDBOX=sandbox, HC_SOCKET=via))
        if "server status" not in righe(log):
            return f"con sandbox={sandbox} e socket {via} hc server status non è partito: {righe(log)}"


def vm66(b: Banco):
    env = programmi_banco(b)
    richiesta = b.cache / "core-richiesta.json"
    richiesta.parent.mkdir(parents=True, exist_ok=True)
    richiesta.write_text('{"verso": "0.1.20", "il": 1}', encoding="utf-8")
    rc, out = b.lancia("core-aggiorna", **env)
    st = json.loads((b.cache / "programmi-stato.json").read_text(encoding="utf-8"))["core"]
    if any(x.startswith("update") for x in righe(b.t / "hc.log")) or st.get("attesa") != "fuori fascia":
        return f"alle 14 il core si aggiorna: {righe(b.t / 'hc.log')}, {st}"
    if not richiesta.exists() or st.get("libero") is not True or st.get("da") != "agente del core":
        return f"fuori fascia: richiesta {richiesta.exists()}, stato {st}"
    if sys.platform == "darwin":
        rc, out = b.lancia("core-aggiorna", **dict(env, VOLTA_ORA="3", VOLTA_FERMO="60"))
        st = json.loads((b.cache / "programmi-stato.json").read_text(encoding="utf-8"))["core"]
        if any(x.startswith("update") for x in righe(b.t / "hc.log")) or st.get("attesa") != "computer in uso":
            return f"col computer in uso il core si aggiorna: {righe(b.t / 'hc.log')}, {st}"


def vm67(b: Banco):
    env = notte(programmi_banco(b))
    richiesta = b.cache / "core-richiesta.json"
    richiesta.parent.mkdir(parents=True, exist_ok=True)
    richiesta.write_text('{"verso": "0.1.20", "il": 1}', encoding="utf-8")
    rc, out = b.lancia("core-aggiorna", **env)
    st = json.loads((b.cache / "programmi-stato.json").read_text(encoding="utf-8"))["core"]
    if rc != 0 or "update --version 0.1.20 --json" not in righe(b.t / "hc.log") or st.get("esito") != "aggiornato":
        return f"di notte l'agente del core non aggiorna: rc {rc}, {out}, {righe(b.t / 'hc.log')}, {st}"
    if richiesta.exists():
        return "dopo l'aggiornamento la richiesta resta"
    rc, out = b.lancia("core-aggiorna", **dict(env, VOLTA_PID_SANDBOX="4242"))
    st = json.loads((b.cache / "programmi-stato.json").read_text(encoding="utf-8"))["core"]
    if rc == 0 or st.get("esito") != "errore" or "sandbox" not in str(st.get("motivo")):
        return f"un core nuovo in sandbox non dà errore: rc {rc}, {st}"


def vm68(b: Banco):
    dove = b.t / "agenti"
    rc, out = b.lancia("attiva", b.url(), VOLTA_AGENTE_PROVA=str(dove))
    plist = dove / "org.stellakamikaze.volta.core.plist"
    testo = plist.read_text(encoding="utf-8") if plist.exists() else ""
    if rc != 0 or "<string>core-aggiorna</string>" not in testo or str(b.app / "volta_mod.py") not in testo:
        return f"manca l'agente del core: rc {rc}, {out}, {testo[:200]!r}"
    if "sandbox-exec" in testo or "VOLTA_SANDBOX" in testo:
        return "l'agente del core gira in sandbox: il core nuovo non leggerebbe Documenti"
    if "<key>WatchPaths</key>" not in testo or "core-richiesta.json" not in testo:
        return "l'agente del core non guarda la richiesta"
    import plistlib  # noqa: PLC0415
    try:
        plistlib.loads(testo.encode())
    except Exception as e:  # noqa: BLE001
        return f"il plist dell'agente del core non è valido: {e}"
    b.lancia("disattiva", VOLTA_AGENTE_PROVA=str(dove))
    if plist.exists():
        return "disattiva lascia l'agente del core"


def vm69(b: Banco):
    env = notte(programmi_banco(b))
    l = b.cache / "programmi.lucchetto"
    l.mkdir(parents=True)
    rc, out = b.lancia("core-aggiorna", **dict(env, VOLTA_CORE_ATTESA="0"))
    if "OCCUPATO" not in out or any(x.startswith("update") for x in righe(b.t / "hc.log")) or not l.exists():
        return f"col lucchetto preso l'agente del core ha lavorato: {out}, {righe(b.t / 'hc.log')}"


# --- VM70-VM74, VM127, VM128: l'aiutante firmato Volta Core.app del core (#6466, 25/11/2026; #7847, 25/12/2026) ---

REQUISITO_CORE = (FIRME / "volta-core.requisito").read_text(encoding="utf-8").strip()
AIUTANTE_VERO = QUI.parent / "arturo" / "volta-core" / "Volta Core.app"
MAIN_C = QUI.parent / "arturo" / "volta-core" / "main.c"


def aiutante_banco(b: Banco, env: dict | None = None, firma: str = "buona", assente: bool = False) -> tuple[dict, Path]:
    """Un Volta Core.app finto e il codesign finto: VM_FIRMA dice com'è firmato. (env, eseguibile)."""
    env = dict(env or {})
    (b.t / "codesign.py").write_text(CODESIGN_FINTO, encoding="utf-8")
    shutil.copy2(str(FIRME / "volta-core.requisito"), str(b.firme / "volta-core.requisito"))
    bundle = b.t / "aiutante" / "Volta Core.app"
    shutil.rmtree(bundle, ignore_errors=True)
    exe = bundle / "Contents" / "MacOS" / "volta-core"
    if not assente:
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_text("finto\n", encoding="utf-8")
    env.update(VOLTA_CODESIGN=json.dumps([sys.executable, str(b.t / "codesign.py")]), VM_REQUISITO=REQUISITO_CORE,
               VM_FIRMA=firma, VOLTA_AIUTANTE=str(bundle), VM_CS_LOG=str(b.t / "codesign.log"))
    return env, exe


def plist_di(b: Banco, env: dict) -> dict:
    import plistlib  # noqa: PLC0415
    dove = b.t / "agenti"
    shutil.rmtree(dove, ignore_errors=True)
    b.lancia("attiva", b.url(), VOLTA_AGENTE_PROVA=str(dove), **env)
    f = dove / "org.stellakamikaze.volta.core.plist"
    return plistlib.loads(f.read_bytes()) if f.exists() else {}


def vm70(b: Banco):
    env, exe = aiutante_banco(b)
    d = plist_di(b, env)
    if d.get("ProgramArguments") != ["/usr/bin/env", "python3", str(b.app / "volta_mod.py"), "core-aggiorna"]:
        return f"con l'aiutante firmato l'agente del core non lancia python3: {d.get('ProgramArguments')}"
    if "AssociatedBundleIdentifiers" in d:
        return f"l'agente del core si dice ancora dell'aiutante: {d.get('AssociatedBundleIdentifiers')}"
    if "core-richiesta.json" not in str(d.get("WatchPaths")):
        return f"l'agente non guarda più la richiesta: {d.get('WatchPaths')}"
    nati = sorted(p.name for p in (b.t / "agenti").iterdir())
    if nati != ["org.stellakamikaze.volta.core.plist", "org.stellakamikaze.volta.mod.plist"]:
        return f"attiva lascia un agente in più: {nati}"


def vm71(b: Banco):
    base = notte(programmi_banco(b))
    for firma, assente, perche in (("altra", False, "certificato di Volta"), ("nessuna", False, "certificato di Volta"),
                                   ("buona", True, "manca")):
        env, exe = aiutante_banco(b, base, firma=firma, assente=assente)
        quale = firma + (" assente" if assente else "")
        (b.t / "hc.log").unlink(missing_ok=True)
        b.lancia("core-aggiorna", **env)
        st = json.loads((b.cache / "programmi-stato.json").read_text(encoding="utf-8"))["core"]
        if not str(st.get("aiutante", "")).startswith("python3: ") or perche not in str(st.get("aiutante")):
            return f"aiutante {quale}: l'esito non dice perché torna a python3: {st}"
        if "update --version 0.1.20 --json" not in righe(b.t / "hc.log"):
            return f"aiutante {quale}: hc update non parte da python3: {righe(b.t / 'hc.log')}"
        controlli = righe(b.t / "codesign.log")
        if not assente and not any(r.startswith("--verify --deep --strict -R=" + REQUISITO_CORE + " ") for r in controlli):
            return f"codesign non ha avuto il requisito di volta-core.requisito: {controlli}"


def vm72(b: Banco):
    env, exe = aiutante_banco(b, notte(programmi_banco(b)), firma="altra")
    richiesta = b.cache / "core-richiesta.json"
    richiesta.parent.mkdir(parents=True, exist_ok=True)
    richiesta.write_text('{"verso": "0.1.20", "il": 1}', encoding="utf-8")
    stato = b.cache / "programmi-stato.json"
    rc, out = b.lancia("core-aggiorna", **dict(env, VM_HC_UPDATE="rifiuta"))
    st = json.loads(stato.read_text(encoding="utf-8"))["core"]
    if rc != 1 or st.get("esito") != "serve Gestione app" or st.get("verso") != "0.1.20":
        return f"il rifiuto di Gestione app non dà serve Gestione app con rc 1: rc {rc}, {st}"
    if "reinstalla" not in str(st.get("motivo")) or "Gestione app" not in str(st.get("motivo")):
        return f"senza aiutante buono il gesto non è reinstallare: {st}"
    if not richiesta.exists():
        return "dopo il rifiuto la richiesta sparisce: l'agente non riproverebbe"
    rc, out = b.lancia("core-aggiorna", **dict(env, VM_HC_UPDATE="rompe"))
    st = json.loads(stato.read_text(encoding="utf-8"))["core"]
    if rc != 1 or st.get("esito") != "errore" or "connessione" not in str(st.get("motivo")):
        return f"un altro rifiuto di hc update non resta errore: rc {rc}, {st}"


# launchctl finto: al bootstrap tiene il plist e la richiesta, e risponde al posto dell'aiutante.
LAUNCHCTL_FINTO = r"""#!/bin/sh
echo "$@" >> "$VM_LC_LOG"
[ "$1" = bootstrap ] || exit 0
if [ "$VM_LC" = rotto ]; then echo "Bootstrap failed: 5: Input/output error" >&2; exit 5; fi
cp "$3" "$VM_LC_VISTO/job.plist"
cp "$VOLTA_CACHE/core-ora.txt" "$VM_LC_VISTO/ora.txt"
[ "$VM_LC" = muto ] && exit 0
v=$(cat "$VOLTA_CACHE/core-ora.txt")
[ "$VM_LC" = altra ] && v=0.1.19
printf '%s\n\nvolta-core %s %s\n' "$VM_LC_USCITA" "${VM_LC_RC:-0}" "$v" > "$VOLTA_CACHE/core-esito.txt"
"""


def vm128(b: Banco):
    niente_windows("l'aiutante del core non c'è: è un programma del Mac")
    import plistlib  # noqa: PLC0415
    env, exe = aiutante_banco(b, notte(programmi_banco(b)))
    finti, visto = b.t / "finti-128", b.t / "visto"
    finti.mkdir()
    visto.mkdir()
    (finti / "launchctl").write_text(LAUNCHCTL_FINTO, encoding="utf-8")
    (finti / "launchctl").chmod(0o755)
    lc = b.t / "launchctl.log"
    env.update(PATH=str(finti) + ":" + os.environ.get("PATH", ""), VM_LC_LOG=str(lc), VM_LC_VISTO=str(visto), VOLTA_AIUTANTE_TETTO="0.6")
    stato = b.cache / "programmi-stato.json"
    richiesta = b.cache / "core-richiesta.json"

    def giro(**extra) -> tuple[int, dict]:
        richiesta.parent.mkdir(parents=True, exist_ok=True)
        richiesta.write_text('{"verso": "0.1.20", "il": 1}', encoding="utf-8")
        for f in (lc, b.t / "hc.log", visto / "job.plist", visto / "ora.txt"):
            f.unlink(missing_ok=True)
        (b.cache / "core-esito.txt").write_text("di ieri\n\nvolta-core 0 0.1.20\n", encoding="utf-8")
        rc, _ = b.lancia("core-aggiorna", **dict(env, **extra))
        return rc, json.loads(stato.read_text(encoding="utf-8"))["core"]

    def resti() -> list:
        return sorted(p.name for p in b.cache.iterdir() if p.name.startswith(("core-ora", "core-esito", "org.")))

    rc, st = giro(VM_LC_USCITA='{"now":"hc 0.1.20"}')
    if rc != 0 or st.get("esito") != "aggiornato" or st.get("aiutante") != "Volta Core":
        return f"con l'aiutante il core non risulta aggiornato: rc {rc}, {st}"
    if any(x.startswith("update") for x in righe(b.t / "hc.log")):
        return f"con l'aiutante hc update parte anche da python3: {righe(b.t / 'hc.log')}"
    if (visto / "ora.txt").read_text(encoding="utf-8") != "0.1.20\n":
        return f"la richiesta all'aiutante non è la sola versione: {(visto / 'ora.txt').read_text(encoding='utf-8')!r}"
    d = plistlib.loads((visto / "job.plist").read_bytes())
    if d.get("ProgramArguments") != [str(exe)] or d.get("RunAtLoad") is not True or "EnvironmentVariables" in d:
        return f"il job di launchd non lancia solo l'aiutante: {d}"
    if resti() or not righe(lc)[-1].startswith("bootout") or not righe(lc)[-1].endswith(d["Label"]):
        return f"a giro finito restano file o il job: {resti()}, {righe(lc)}"
    if richiesta.exists():
        return "dopo l'aggiornamento la richiesta resta"
    rifiuto = '{"error":{"hint":"update herdr-core the way it was installed","kind":"refused"}}'
    rc, st = giro(VM_LC_USCITA=rifiuto, VM_LC_RC="1")
    if rc != 1 or st.get("esito") != "serve Gestione app" or "accendi Volta Core" not in str(st.get("motivo")):
        return f"il rifiuto dell'aiutante non dice di accendere Volta Core: rc {rc}, {st}"
    if not richiesta.exists():
        return "dopo il rifiuto dell'aiutante la richiesta sparisce"
    for come, parola in (("muto", "non ha risposto"), ("altra", "non ha risposto"), ("rotto", "launchd non carica")):
        rc, st = giro(VM_LC=come)
        if rc != 1 or st.get("esito") != "errore" or parola not in str(st.get("motivo")) or resti():
            return f"aiutante {come}: rc {rc}, {st}, restano {resti()}"
    # Una versione storta dal canale non arriva all'aiutante.
    (b.t / "rel" / "core" / "latest.json").write_text('{"version": "0.1.20 --force"}', encoding="utf-8")
    rc, st = giro()
    if st.get("esito") != "errore" or "soli numeri" not in str(st.get("motivo")) or righe(lc):
        return f"una versione storta arriva all'aiutante: {st}, {righe(lc)}"
    # Un giro partito a mano ha i permessi di chi lo lancia: l'aiutante serve solo all'agente.
    (b.t / "rel" / "core" / "latest.json").write_text('{"version": "0.1.20"}', encoding="utf-8")
    lc.unlink(missing_ok=True)
    b.lancia("programmi", "--subito", **env)
    if any("core-ora" in r for r in righe(lc)) or "update --version 0.1.20 --json" not in righe(b.t / "hc.log"):
        return f"un giro a mano passa dall'aiutante: {righe(lc)}, {righe(b.t / 'hc.log')}"


# hc finto per l'aiutante, compilato e firmato: scrive accanto alla casa come l'hanno lanciato.
HC_C = r"""#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
extern char **environ;
int main(int c, char **v) {
  char f[2048];
  snprintf(f, sizeof f, "%s/hc.log", getenv("HOME"));
  FILE *o = fopen(f, "a");
  for (int i = 1; i < c; i++) fprintf(o, "%s ", v[i]);
  fprintf(o, "\n");
  for (char **e = environ; *e; e++) fprintf(o, "env %s\n", *e);
  fclose(o);
  snprintf(f, sizeof f, "%s/dormi", getenv("HOME"));
  if (access(f, F_OK) == 0) sleep(60);
  puts("{\"now\":\"hc finto\"}");
  return 3;
}
"""


def vm127(b: Banco):
    if sys.platform != "darwin":
        return None
    casa = Path(os.path.realpath(str(b.t))) / "casa"
    cache, hc, log = casa / ".cache" / "volta", casa / ".local" / "bin" / "hc", casa / "hc.log"
    cache.mkdir(parents=True)
    hc.parent.mkdir(parents=True)
    (b.t / "hc.c").write_text(HC_C, encoding="utf-8")
    exe = b.t / "volta-core"

    def compila(sorgente: Path, arrivo: Path, *extra: str) -> None:
        r = subprocess.run(["clang", "-Wall", "-Wextra", "-Werror", "-o", str(arrivo), str(sorgente), *extra], capture_output=True, text=True, timeout=90)
        if r.returncode != 0:
            raise RuntimeError("clang: " + r.stderr[-300:])

    def firma(f: Path, *come: str) -> None:
        subprocess.run(["codesign", "--force", *come, str(f)], check=True, capture_output=True, timeout=30)

    quadri = ["-framework", "Security", "-framework", "CoreFoundation", '-DVOLTA_CASA="%s"' % casa]
    compila(MAIN_C, exe, *quadri, "-DVOLTA_TETTO_S=2", r'-DVOLTA_REQUISITO_HC="identifier \"volta.banco.hc\""')
    compila(b.t / "hc.c", hc)
    firma(hc, "-s", "-", "-i", "volta.banco.hc")
    buono = hc.read_bytes()
    ora, esito = cache / "core-ora.txt", cache / "core-esito.txt"

    def lancia(testo: bytes | None, programma: Path = exe) -> int:
        for f in (log, esito):
            f.unlink(missing_ok=True)
        if testo is not None:
            ora.write_bytes(testo)
        return subprocess.run([str(programma), "--altro", "rm"], capture_output=True, timeout=30,
                              env=dict(os.environ, HOME=str(b.t / "altra"), VM_SPIA="1", HERDR_RELEASES_URL="file:///x")).returncode

    rc = lancia(b"0.1.24\n")
    visto = righe(log)
    if rc != 3 or not visto or visto[0].strip() != "update --version 0.1.24 --json":
        return f"l'aiutante non lancia hc update con la versione: rc {rc}, {visto[:1]}, {righe(esito)}"
    nomi = sorted(x[4:].split("=")[0] for x in visto[1:] if not x.startswith("env __CF"))
    if nomi != ["HC_RECONNECT_MS", "HOME", "LOGNAME", "PATH", "SHELL", "TMPDIR", "USER"] or f"env HOME={casa}" not in visto:
        return f"l'ambiente di hc non è quello scritto in main.c: {nomi}"
    if righe(esito)[:1] != ['{"now":"hc finto"}'] or righe(esito)[-1] != "volta-core 3 0.1.24" or ora.exists():
        return f"l'esito non porta l'uscita di hc, il codice e la versione, o la richiesta resta: {righe(esito)}, {ora.exists()}"
    if lancia(None) != 0 or log.exists() or esito.exists():
        return "senza richiesta l'aiutante non esce 0 in silenzio"
    for storta in (b"--force", b"0.1.24 --force", b"0.1.24\n--force\n", b"", b"\n", b"a", b"v0.1.24", b"0.1.24;id", b".1", b"1.", b"1..2",
                   b"0.1.24-rc.1", b"0.1.24\0x", b"1" * 33, b"1." * 40):
        rc = lancia(storta)
        if rc != 65 or log.exists() or esito.exists() or ora.exists():
            return f"la versione storta {storta!r} passa, o la richiesta resta: rc {rc}, {righe(log)[:1]}, {ora.exists()}"
    ora.write_bytes(b"0.1.24\n")
    os.utime(str(ora), (time.time() - 3600,) * 2)
    rc = lancia(None)
    if rc != 65 or log.exists():
        return f"una richiesta di un'ora fa vale ancora: rc {rc}, {righe(log)[:1]}"
    (b.t / "vera.txt").write_text("0.1.24\n", encoding="utf-8")
    ora.symlink_to(b.t / "vera.txt")
    rc = lancia(None)
    if rc != 65 or log.exists() or not (b.t / "vera.txt").exists():
        return f"una richiesta che è un collegamento vale: rc {rc}, {righe(log)[:1]}"
    # hc che non è di Herdr: un'altra firma, nessuna firma, uno script. Nessuno deve eseguire niente.
    firma(hc, "-s", "-", "-i", "un.altro")
    rc = lancia(b"0.1.24")
    if rc != 77 or log.exists() or "non è firmato da Herdr" not in " ".join(righe(esito)):
        return f"un hc firmato da un altro parte: rc {rc}, {righe(log)[:1]}, {righe(esito)}"
    subprocess.run(["codesign", "--remove-signature", str(hc)], check=True, capture_output=True, timeout=30)
    rc = lancia(b"0.1.24")
    if rc not in (71, 77) or log.exists() or not righe(esito)[-1].startswith("volta-core 7"):
        return f"un hc non firmato parte: rc {rc}, {righe(log)[:1]}, {righe(esito)}"
    hc.unlink()
    hc.write_text('#!/bin/sh\necho parte > "$HOME/hc.log"\n', encoding="utf-8")
    hc.chmod(0o755)
    rc = lancia(b"0.1.24")
    if rc != 77 or log.exists():
        return f"uno script al posto di hc parte: rc {rc}, {righe(log)[:1]}, {righe(esito)}"
    hc.unlink()
    hc.write_bytes(buono)
    hc.chmod(0o755)
    # Col requisito vero, quello del binario che parte sui Mac, l'hc del banco non è di Herdr.
    vero = b.t / "volta-core-vero"
    compila(MAIN_C, vero, *quadri)
    rc = lancia(b"0.1.24", vero)
    if rc != 77 or log.exists():
        return f"il requisito vero di Herdr accetta un hc qualunque: rc {rc}, {righe(log)[:1]}"
    (casa / "dormi").write_text("", encoding="utf-8")
    rc = lancia(b"0.1.24")
    if rc != 124 or righe(esito)[-1] != "volta-core 124 0.1.24":
        return f"un hc che non finisce tiene l'aiutante: rc {rc}, {righe(esito)}"
    (casa / "dormi").unlink()
    # La cartella dei file è un collegamento verso un'altra: col permesso in mano l'esito finirebbe là.
    altrove = b.t / "altrove"
    os.replace(str(cache), str(altrove))
    cache.symlink_to(altrove)
    rc = lancia(b"0.1.24")
    if rc != 70 or log.exists() or (altrove / "core-esito.txt").exists():
        return f"l'aiutante segue una cartella che è un collegamento: rc {rc}, {righe(log)[:1]}"


def vm73(b: Banco):
    niente_windows("non c'è la sandbox del controllo orario, né il socket Unix del core")
    env = notte(programmi_banco(b))
    stato = b.cache / "programmi-stato.json"
    stato.parent.mkdir(parents=True, exist_ok=True)
    rifiuto = {"esito": "serve Gestione app", "da": "agente del core", "verso": "0.1.20", "motivo": "gesto", "il": 1}
    for prima, coperto in ((rifiuto, False), (dict(rifiuto, esito="errore"), False), (dict(rifiuto, verso="0.1.19"), True),
                           ({"esito": "aggiornato", "da": "agente del core", "verso": "0.1.20", "il": 1}, True)):
        stato.write_text(json.dumps({"core": prima}), encoding="utf-8")
        rc, out = b.lancia("programmi", "--subito", **dict(env, VOLTA_SANDBOX="1"))
        st = json.loads(out)["core"]
        if (st.get("esito") == "rimandato") != coperto:
            return f"dopo {prima['esito']} verso {prima['verso']} il giro in sandbox dà {st.get('esito')}: atteso {'rimandato' if coperto else prima['esito']}"


def vm74(b: Banco):
    if sys.platform != "darwin":
        return None
    shutil.copytree(str(AIUTANTE_VERO), str(b.repo / "arturo" / "volta-core" / "Volta Core.app"), symlinks=True)
    b.salva("aiutante")
    rc, out = b.lancia("controlla")
    exe = b.app / "Volta Core.app" / "Contents" / "MacOS" / "volta-core"
    if rc != 0 or not exe.is_file() or exe.read_bytes() != (AIUTANTE_VERO / "Contents" / "MacOS" / "volta-core").read_bytes():
        return f"il controllo non ha portato Volta Core.app accanto al mod: rc {rc}, {out[-200:]}"
    # Il bundle che non arriva una volta arriva al giro dopo, anche ALLINEATO; un bit di esecuzione perso si ripara.
    shutil.rmtree(b.app / "Volta Core.app")
    rc, out = b.lancia("controlla")
    if "ALLINEATO" not in out or not exe.is_file():
        return f"al giro ALLINEATO il bundle mancante non torna: rc {rc}, {out[-200:]}"
    exe.chmod(0o644)
    rc, out = b.lancia("controlla")
    if not os.access(exe, os.X_OK):
        return f"il bit di esecuzione perso dell'aiutante non si ripara: {oct(exe.stat().st_mode)}"
    r = subprocess.run(["codesign", "--verify", "--deep", "--strict", "-R=" + REQUISITO_CORE, str(exe.parents[2])], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return f"il bundle nel repository non ha la firma di Volta Core: {r.stderr.strip()[-200:]}"
    import hashlib  # noqa: PLC0415
    import plistlib  # noqa: PLC0415
    info = plistlib.loads((exe.parents[1] / "Info.plist").read_bytes())
    if info.get("VoltaSorgente") != hashlib.sha256(MAIN_C.read_bytes()).hexdigest():
        return "main.c è cambiato e il bundle no: serve arturo/volta-core/costruisci.sh sul Mac col certificato"
    dentro = exe.read_bytes()
    if b"python" in dentro or b"core-ora.txt" not in dentro:
        return "l'eseguibile firmato parla ancora di python3, o non legge core-ora.txt"
    # Il binario vero guarda la casa vera: qui si lancia solo se lì nessuno sta chiedendo un aggiornamento.
    if (Path.home() / ".cache" / "volta" / "core-ora.txt").exists():
        return None
    finta = b.t / "casa-finta"
    (finta / ".cache" / "volta").mkdir(parents=True)
    (finta / ".cache" / "volta" / "core-ora.txt").write_text("0.1.24\n", encoding="utf-8")
    r = subprocess.run([str(exe), "--altro"], capture_output=True, text=True, timeout=30, env=dict(os.environ, HOME=str(finta)))
    if r.returncode != 0 or r.stdout or r.stderr or not (finta / ".cache" / "volta" / "core-ora.txt").exists():
        return f"senza richiesta l'aiutante non esce 0 in silenzio, o segue HOME: rc {r.returncode}, {(r.stdout + r.stderr).strip()[:160]}"


def vm75(b: Banco):
    if sys.platform != "darwin":
        return None
    shutil.copytree(str(AIUTANTE_VERO), str(b.repo / "arturo" / "volta-core" / "Volta Core.app"), symlinks=True)
    b.salva("aiutante")
    vecchio = b.app / "Volta Core.app"
    (vecchio / "Contents").mkdir(parents=True)
    (vecchio / "Contents" / "vecchio").write_text("prima\n", encoding="utf-8")
    # Una .prima che non si toglie: os.replace(arrivo, prima) rifiuta con ENOTEMPTY.
    bloccata = b.app / ".Volta Core.app.prima" / "chiusa"
    bloccata.mkdir(parents=True)
    (bloccata / "f").write_text("x", encoding="utf-8")
    bloccata.chmod(0o555)
    try:
        rc, out = b.lancia("controlla")
        avanzi = [p.name for p in b.app.glob(".Volta Core.app.*.nuovo")]
    finally:
        bloccata.chmod(0o755)
    if rc != 0 or "AGGIORNATO" not in out or "AIUTANTE" not in out:
        return f"un rifiuto sull'aiutante fa fallire l'installazione del mod o non si dice: rc {rc}, {out[-240:]}"
    if avanzi:
        return f"il rifiuto lascia la copia a metà: {avanzi}"
    if not (vecchio / "Contents" / "vecchio").is_file():
        return "il rifiuto non lascia il bundle di prima al suo posto"


def vm76(b: Banco):
    """Fuori dalla sandbox, col lucchetto dei programmi tenuto, l'agente del core non si riscrive né si ricarica."""
    niente_windows("l'agente del core non c'è: è un LaunchAgent")
    casa = b.t / "casa"
    finti = b.t / "finti-lc"
    finti.mkdir(parents=True)
    (finti / "launchctl").write_text('#!/bin/sh\necho "$@" >> "$VM_LC_LOG"\nexit 1\n', encoding="utf-8")
    (finti / "launchctl").chmod(0o755)
    lc = b.t / "launchctl.log"
    codice = ("import importlib.util, sys\ns = importlib.util.spec_from_file_location('vm', sys.argv[1])\n"
              "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\nm.agente_core_aggiorna('/x/volta_mod.py')\n")
    env = dict(b.env, HOME=str(casa), PATH=str(finti) + ":" + os.environ.get("PATH", ""), VM_LC_LOG=str(lc),
               VOLTA_SANDBOX="0", VOLTA_AIUTANTE=str(b.t / "nessuno.app"))
    plist = casa / "Library" / "LaunchAgents" / "org.stellakamikaze.volta.core.plist"
    plist.parent.mkdir(parents=True)
    (b.cache / "programmi.lucchetto").mkdir(parents=True)
    r = subprocess.run([sys.executable, "-c", codice, str(b.script)], env=env, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return f"agente_core_aggiorna scoppia: {r.stderr.strip()[-200:]}"
    if plist.exists() or righe(lc):
        return f"col lucchetto tenuto l'agente del core si riscrive o si ricarica: {righe(lc)}"
    (b.cache / "programmi.lucchetto").rmdir()
    r = subprocess.run([sys.executable, "-c", codice, str(b.script)], env=env, capture_output=True, text=True, timeout=60)
    if not plist.exists() or not any(x.startswith("bootstrap") for x in righe(lc)):
        return f"senza lucchetto l'agente del core non si scrive: {righe(lc)}, {r.stderr.strip()[-160:]}"
    # File già giusto: il job di prima (l'aiutante, scritto dal giro in sandbox) si ricarica, quello nuovo resta.
    for stampa, ricarica in (("program = /x/Volta Core.app/Contents/MacOS/volta-core", True), ("arguments = { python3 core-aggiorna }", False)):
        lc.unlink()
        (finti / "launchctl").write_text('#!/bin/sh\necho "$@" >> "$VM_LC_LOG"\necho "%s"\n' % stampa, encoding="utf-8")
        subprocess.run([sys.executable, "-c", codice, str(b.script)], env=env, capture_output=True, text=True, timeout=60)
        if any(x.startswith("bootstrap") for x in righe(lc)) != ricarica:
            return f"col job '{stampa}' l'agente del core {'non ' if ricarica else ''}si ricarica: {righe(lc)}"


PROVA_OCCUPATO = r"""
const [url] = JSON.parse(process.argv[1]);
const { lavoriInCorso, occupatoDa } = await import(url);
const o = { apro: {}, sposto: { "m:a": 1 }, spostando: false, congedo: { "m:b": true }, autoLavora: 123, noteInCorso: 5, inCorso: true, micLavora: 9 };
const vuoto = occupatoDa([], null, 1000);
const p1 = occupatoDa(["apro"], vuoto, 2000);
console.log(JSON.stringify({ lavori: lavoriInCorso(o), vuoto, fermo: occupatoDa([], vuoto, 50000), p1,
  presto: occupatoDa(["apro"], p1, 5000), battito: occupatoDa(["apro"], p1, 13000),
  due: occupatoDa(["apro", "sposto"], p1, 6000), fine: occupatoDa([], p1, 7000) }));
"""


def occupa(b: Banco, lavori: list, eta: float = 0, da_min: float = 0) -> None:
    f = b.cache / "occupato.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    ora = time.time()
    f.write_text(json.dumps({"lavori": lavori, "scritto": ora * 1000, "da": (ora - da_min * 60) * 1000 if lavori else None}), encoding="utf-8")
    os.utime(f, (ora - eta, ora - eta))


def vm78(b: Banco):
    """Con un lavoro di Volta in corso (occupato.json fresco) il controllo non installa e rimanda (#5582);
    un file vecchio, vuoto o appeso non lo ferma, e un lavoro che finisce durante l'attesa lascia installare."""
    b.lancia("controlla")
    nuova_versione(b, "due")
    occupa(b, ["sposto", "congedo"])
    n = b.controlli()
    rc, out = b.lancia("controlla", "--forza", VOLTA_ATTESA_OCCUPATO="0.5")
    s = b.stato()
    if rc != 0 or "RIMANDATO" not in out or s.get("esito") != "rimandato" or s.get("lavori") != ["sposto", "congedo"]:
        return f"con Volta occupata il controllo non rimanda: rc {rc}, {out}, {s}"
    if "due" in (b.mod() / "main.js").read_text(encoding="utf-8") or b.controlli() != n:
        return "con Volta occupata il mod nuovo è stato controllato o installato"
    occupa(b, ["sposto"], eta=60)
    rc, out = b.lancia("controlla", VOLTA_ATTESA_OCCUPATO="0.5")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"un occupato.json vecchio di 60 s (Volta chiusa) ferma l'aggiornamento: rc {rc}, {out}"
    nuova_versione(b, "tre")
    occupa(b, [])
    rc, out = b.lancia("controlla", VOLTA_ATTESA_OCCUPATO="0.5")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"una lista vuota ferma l'aggiornamento: rc {rc}, {out}"
    nuova_versione(b, "quattro")
    occupa(b, ["apro"], da_min=40)
    rc, out = b.lancia("controlla", VOLTA_ATTESA_OCCUPATO="0.5")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"un lavoro appeso da 40 minuti ferma l'aggiornamento: rc {rc}, {out}"
    nuova_versione(b, "cinque")
    occupa(b, ["faccio"])
    libera = threading.Timer(1.5, lambda: occupa(b, []))
    libera.start()
    inizio = time.time()
    rc, out = b.lancia("controlla", VOLTA_ATTESA_OCCUPATO="20")
    libera.join()
    durata = time.time() - inizio
    if rc != 0 or "AGGIORNATO" not in out or durata < 1.4 or durata > 15:
        return f"un lavoro che finisce durante l'attesa: rc {rc}, {out}, {durata:.1f} s"
    volta = (MOD_JS / "volta.js").read_text(encoding="utf-8")
    corpo = metodo(volta, "async segnaOccupato() {")
    if "cx.timer.every(OGNI_OCCUPATO, () => this.segnaOccupato());" not in volta or "lavoriInCorso(this)" not in corpo:
        return "volta.js non scrive occupato.json col battito dai lavori in corso"
    if '/occupato.json`' not in corpo or 's?.esito === "rimandato"' not in corpo or "controllaMod(this.py)" not in corpo:
        return "volta.js non rilancia il controllo rimandato quando i lavori finiscono"
    node = shutil.which("node")
    if not node:
        return None
    sess = b.t / "tetti.mjs"
    shutil.copyfile(MOD_JS / "tetti.js", sess)
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_OCCUPATO, json.dumps([sess.as_uri()])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"la prova di occupato non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["lavori"] != ["sposto", "congedo", "autoLavora"]:
        return f"lavoriInCorso conta male (mappe vuote, letture): {d['lavori']}"
    if d["vuoto"] != {"lavori": [], "scritto": 1000, "da": None} or d["fermo"] is not None:
        return f"a riposo occupato.json non si scrive una volta sola: {d['vuoto']}, {d['fermo']}"
    if d["p1"] != {"lavori": ["apro"], "scritto": 2000, "da": 2000} or d["presto"] is not None:
        return f"il primo lavoro non si scrive subito, o si riscrive prima del battito: {d['p1']}, {d['presto']}"
    if d["battito"] != {"lavori": ["apro"], "scritto": 13000, "da": 2000} or d["due"] != {"lavori": ["apro", "sposto"], "scritto": 6000, "da": 2000}:
        return f"mentre lavora il file non si rinfresca o perde l'inizio: {d['battito']}, {d['due']}"
    if d["fine"] != {"lavori": [], "scritto": 7000, "da": None}:
        return f"a lavori finiti occupato.json non si svuota subito: {d['fine']}"



# writeTextFile di Herdr (src/mod_files.rs write): il terzo argomento è il testo che il file ha adesso, null per
# un file nuovo; se non coincide rifiuta. Il finto fa lo stesso su un file vero (VM80, #7019).
PROVA_SCRIVE_OCCUPATO = r"""
const [url, corpo, cartella] = JSON.parse(process.argv[1]);
const fs = await import("node:fs");
const { occupatoDa, lavoriInCorso } = await import(url);
const readTextFile = async (f) => (fs.existsSync(f) ? fs.readFileSync(f, "utf8") : null);
const writeTextFile = async (f, testo, atteso) => {
  if (atteso === undefined) throw new Error("writeTextFile senza il testo atteso");
  const ora = fs.existsSync(f) ? fs.readFileSync(f, "utf8") : null;
  if (ora !== atteso) throw new Error("The file changed outside Herdr. Reload before saving; your draft is still here.");
  fs.writeFileSync(f, testo);
};
const registrati = [];
const registra = (evento, campi = {}) => registrati.push({ evento, ...campi });
const controllaMod = () => {};
const C = new Function("readTextFile", "writeTextFile", "registra", "controllaMod", "occupatoDa", "lavoriInCorso",
  `return class {\n${corpo}\n}`)(readTextFile, writeTextFile, registra, controllaMod, occupatoDa, lavoriInCorso);
const file = `${cartella}/occupato.json`;
const leggi = () => JSON.parse(fs.readFileSync(file, "utf8"));
let ora = 1_000_000;
Date.now = () => ora;
// Volta ripartita: il file del giro prima c'è già, fermo (il 30/11 alle 14:37)
fs.writeFileSync(file, JSON.stringify({ lavori: ["sposto"], scritto: 1, da: 1 }));
const o = new C();
o.cartella = cartella; o.py = "python3";
o.apro = 1;
await o.segnaOccupato();
const primo = leggi();
ora += 1000; o.sposto = { a: 1 };
await o.segnaOccupato();
const due = leggi();
ora += 1000; delete o.apro; delete o.sposto;
await o.segnaOccupato();
const vuoto = leggi();
ora += 1000; o.faccio = 1;
await o.segnaOccupato();
// un errore di scrittura (al posto del file una cartella) si riprova al battito dopo, anche a lista vuota
fs.rmSync(file); fs.mkdirSync(file);
ora += 1000; delete o.faccio;
await o.segnaOccupato();
await o.segnaOccupato();
fs.rmdirSync(file);
await o.segnaOccupato();
const dopoErrore = leggi();
console.log(JSON.stringify({ primo, due, vuoto, dopoErrore, registrati }));
"""


def vm80(b: Banco):
    """occupato.json si riscrive dal mod anche se esiste già (#7019): segnaOccupato passa a writeTextFile il testo
    letto, un errore lascia una riga nel registro e si riprova al battito dopo, anche a lista vuota."""
    volta = (MOD_JS / "volta.js").read_text(encoding="utf-8")
    corpo = metodo(volta, "async segnaOccupato() {")
    if not corpo:
        return "in volta.js manca segnaOccupato"
    node = shutil.which("node")
    if not node:
        return None
    sess = b.t / "tetti.mjs"
    shutil.copyfile(MOD_JS / "tetti.js", sess)
    cartella = b.t / "cache"
    cartella.mkdir()
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_SCRIVE_OCCUPATO,
                        json.dumps([sess.as_uri(), corpo, str(cartella)])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"la prova di scrittura di occupato non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["primo"] != {"lavori": ["apro"], "scritto": 1000000, "da": 1000000}:
        return f"occupato.json già presente non si riscrive: {d['primo']}"
    if d["due"]["lavori"] != ["apro", "sposto"] or d["vuoto"] != {"lavori": [], "scritto": 1002000, "da": None}:
        return f"occupato.json non segue i lavori: {d['due']}, {d['vuoto']}"
    if d["dopoErrore"] != {"lavori": [], "scritto": 1004000, "da": None}:
        return f"dopo un errore di scrittura occupato.json non si riprova: {d['dopoErrore']}"
    errori = [x for x in d["registrati"] if x["evento"] == "occupato"]
    if len(errori) != 1:
        return f"un errore fisso di scrittura deve dare una riga sola nel registro: {d['registrati']}"
    return None



# herdr finto che conta le letture (VM81, #7020): panes, terminals e shared sono chiamate all'host, e shared
# copia la chiave intera.
HERDR_CONTA = """export const conti = { panes: 0, terminals: 0, shared: 0 };
export const stato = { panes: [], terminals: [], shared: {} };
export const panes = () => { conti.panes++; return stato.panes.map((p) => ({ ...p })); };
export const terminals = () => { conti.terminals++; return stato.terminals.map((t) => ({ ...t })); };
export const shared = (k) => { conti.shared++; return stato.shared[k] === undefined ? undefined : JSON.parse(JSON.stringify(stato.shared[k])); };
export const setShared = (k, v) => { stato.shared[k] = v; };
export const appHome = () => "/tmp", home = () => "/tmp";
const niente = () => null;
export const exec = niente, readTextFile = niente, writeTextFile = niente, hc = niente, spaces = niente, agents = niente, run = niente,
  notify = niente;
"""
PROVA_SCHEDE = """const h = await import("herdr");
const d = await import(process.argv[1]);
const N = 300, T = 80;
const sessioni = Array.from({ length: N }, (_, i) => ({ id: `s${i}`, tipo: "background", attach: ["claude", "attach", `s${i}`] }));
h.stato.terminals = Array.from({ length: T }, (_, i) => ({ address: `t${i}`, argv: ["zsh"], labels: { "arturo.sessione": `qui:s${i}` } }));
h.stato.panes = h.stato.terminals.map((t) => ({ terminal: t.address }));
h.stato.shared["arturo.volta.stati"] = Object.fromEntries(sessioni.map((s) => [s.id, { stato: "fermo" }]));
h.stato.shared["arturo.volta.dove"] = { occupate: { t5: "altra" } };
h.stato.shared["arturo.volta.tolti"] = { t6: Date.now() };
const indirizzi = (s) => d.schedeDi(s).map((t) => t.address);
// un giro: schedeDi per ogni sessione dentro una fotografia sola, come ordinaAgenti e dalVivo
const primo = d.conFoto(() => sessioni.map(indirizzi));
const conti = { ...h.conti };
// dentro il giro, una scheda chiusa da Volta (segnaTolto) sparisce subito
const tolta = d.conFoto(() => { indirizzi(sessioni[7]); d.segnaTolto("t7"); return indirizzi(sessioni[7]); });
// fuori dal giro schedeDi legge dal vivo: un pannello aperto adesso si vede subito
d.conFoto(() => indirizzi(sessioni[0]));
h.stato.terminals.push({ address: "t999", argv: ["zsh"], labels: { "arturo.sessione": "qui:s100" } });
h.stato.panes.push({ terminal: "t999" });
const dopo = indirizzi(sessioni[100]);
console.log(JSON.stringify({ conti, s0: primo[0], s5: primo[5], s6: primo[6], s200: primo[200], tolta, dopo }));
"""


def vm81(b: Banco):
    """Dentro conFoto schedeDi legge pannelli, terminali e chiavi condivise una volta per giro, non per ogni
    coppia sessione e terminale (#7020: la lettura dell'elenco superava i 500 ms e Herdr la interrompeva); una
    scheda tolta nel giro sparisce subito, e fuori da conFoto schedeDi legge dal vivo."""
    volta = (MOD_JS / "volta.js").read_text(encoding="utf-8")
    for pezzo in ("conFoto(() => this.ordinaAgentiOra())", "return conFoto(() => conAgenti(d, agents(), (s) => {",
                  "conFoto(() => nuoveInAttesa(prima, this.dati, giaAvvisa))", "conFoto(() => this.idsGiro())"):
        if pezzo not in volta:
            return f"volta.js chiama schedeDi per ogni sessione fuori da conFoto: manca {pezzo}"
    node = shutil.which("node")
    if not node:
        return None
    js = b.t / "js"
    (js / "node_modules" / "herdr").mkdir(parents=True)
    (js / "node_modules" / "herdr" / "package.json").write_text('{"name":"herdr","type":"module","main":"index.js"}', encoding="utf-8")
    (js / "node_modules" / "herdr" / "index.js").write_text(HERDR_CONTA, encoding="utf-8")
    (js / "package.json").write_text('{"type":"module"}', encoding="utf-8")
    for f in ("terminali.js", "aggancio.js", "config.js", "registro.js", "sessioni.js", "tetti.js"):  # terminali.js e ciò che importa
        shutil.copy2(str(MOD_JS / f), str(js / f))
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_SCHEDE, (js / "terminali.js").as_uri()],
                       capture_output=True, text=True, timeout=60, cwd=str(js))
    if r.returncode != 0:
        return f"la prova di schedeDi non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    c = d["conti"]
    if c["panes"] > 1 or c["terminals"] > 1 or c["shared"] > 3:
        return f"300 sessioni e 80 schede in un tratto leggono troppo dall'host: {c}"
    if d["s0"] != ["t0"] or d["s200"] != []:
        return f"schedeDi non trova la scheda per etichetta: s0 {d['s0']}, s200 {d['s200']}"
    if d["s5"] != [] or d["s6"] != []:
        return f"una scheda occupata da un'altra sessione o appena tolta conta ancora: s5 {d['s5']}, s6 {d['s6']}"
    if d["tolta"] != []:
        return f"una scheda tolta nello stesso tratto resta nella fotografia: {d['tolta']}"
    if d["dopo"] != ["t999"]:
        return f"fuori da conFoto schedeDi non legge dal vivo: {d['dopo']}"
    return None



PROVA_CONGEDA_FERME = r"""
const [corpo] = JSON.parse(process.argv[1]);
let scelte = 0;
const config = async () => ({ congedo: { modo: "prova", dopoMin: 60 } });
const readTextFile = async () => null;
const writeTextFile = async () => {};
const daCongedare = () => { scelte++; return []; };
const chiave = (s) => `${s?.host ?? "qui"}:${s?.id ?? ""}`;
const C = new Function("config", "readTextFile", "writeTextFile", "daCongedare", "chiave", "lascia", "registra",
  "mute", "terminals", "segnoCanonico", "daDi", "etichettaVista", "DATI_VECCHI_MS", `return class {\n${corpo}\n}`)(config, readTextFile, writeTextFile, daCongedare, chiave, (o, campo) => { o[campo] = false; }, () => {},
  () => ({}), () => [], () => null, () => null, () => null, 300000);
const o = new C();
o.cartella = "/nessuna"; o.dati = { sessioni: [] }; o.congedi = () => ({}); o.chiuse = () => ({});
o.schede = null;
await o.congedaFerme({});
const senza = scelte;
o.schede = {};
await o.congedaFerme({});
console.log(JSON.stringify({ senza, con: scelte - senza }));
"""


def vm82(b: Banco):
    """Il congedo automatico non sceglie niente finché le schede non sono lette (#7021): con this.schede null
    (core muto dall'apertura) una sessione con la scheda aperta sembrerebbe senza scheda."""
    corpo = metodo((MOD_JS / "congedo.js").read_text(encoding="utf-8").replace("\n  },\n", "\n  }\n"), "async congedaFerme(cx) {")
    if not corpo:
        return "manca congedaFerme"
    node = shutil.which("node")
    if not node:
        return None
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_CONGEDA_FERME, json.dumps([corpo])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"la prova di congedaFerme non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["senza"] != 0:
        return "con le schede non ancora lette il congedo sceglie lo stesso le sessioni da chiudere"
    if d["con"] != 1:
        return f"con le schede lette il congedo non sceglie più: {d}"
    return None


PROVA_VEGLIA = r"""
const [corpo] = JSON.parse(process.argv[1]);
const segni = [];
const righe = [];
const segnaAggancio = (indirizzo, segno) => segni.push(segno);
const registra = (evento, d) => righe.push([evento, d.errore]);
const guardaAggancio = async () => { throw new Error("hc non risponde"); };
const veglia = new Function("segnaAggancio", "registra", "guardaAggancio", `${corpo}\nreturn veglia;`)(segnaAggancio, registra, guardaAggancio);
let v, scappata = false;
try { v = await veglia({ host: "qui", id: "s1" }, [], "t1", false); } catch { scappata = true; }
console.log(JSON.stringify({ scappata, errore: v?.errore ?? null, segni, righe }));
"""


def vm83(b: Banco):
    """La veglia di un aggancio non lascia il segno "veglia" se guardaAggancio lancia (#7023 S5): l'indirizzo
    diventa "aggancio fallito", il registro lo scrive, e chi aspetta riceve un errore invece di un'eccezione."""
    testo = (MOD_JS / "aperture.js").read_text(encoding="utf-8")
    i = testo.find("async function veglia(")
    j = testo.find("\n}\n", i)
    if i < 0 or j < 0:
        return "manca veglia in aperture.js"
    node = shutil.which("node")
    if not node:
        return None
    r = subprocess.run([node, "--input-type=module", "-e", PROVA_VEGLIA, json.dumps([testo[i:j + 2]])],
                       capture_output=True, text=True, timeout=30, cwd=str(b.t))
    if r.returncode != 0:
        return f"la prova di veglia non gira: {(r.stderr or r.stdout).strip()[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["scappata"] or not d["errore"]:
        return f"un'eccezione di guardaAggancio esce dalla veglia: {d}"
    if d["segni"][-1:] != ["fallito"]:
        return f"dopo un'eccezione il segno dell'aggancio resta {d['segni'][-1:]}, non fallito"
    if not any(e == "aggancio fallito" for e, _ in d["righe"]):
        return "il registro non scrive l'aggancio fallito"
    return None


def vm84(b: Banco):
    """La linea fra i core regge i buchi di rete: machine_timeout nel config.toml, HC_RECONNECT_MS negli agenti."""
    # herdr-core legge XDG_CONFIG_HOME o ~/.config, su Windows %APPDATA% (rev-5/12 n.27; il ramo Windows lo
    # prova anche VM89 su ogni sistema)
    giusta, altra = ("appdata", "xdg") if os.name == "nt" else ("xdg", "appdata")
    cfg = b.t / giusta / "herdr-core" / "config.toml"
    rc, out = b.lancia("controlla")
    testo = cfg.read_text(encoding="utf-8") if cfg.exists() else ""
    if rc != 0 or "\nmachine_timeout = 60\n" not in "\n" + testo:
        return f"l'installazione non scrive machine_timeout: rc {rc}, {out[-300:]}, {testo!r}"
    if (b.t / altra / "herdr-core").exists():
        return f"machine_timeout scritto anche in {altra}, che herdr-core qui non legge"
    cfg.write_text('socket = "x"\n[tabella]\nchiave = 1\n', encoding="utf-8")
    b.lancia("controlla")
    testo = cfg.read_text(encoding="utf-8")
    i = testo.find("machine_timeout")
    if i < 0 or i > testo.find("[tabella]") or 'socket = "x"' not in testo:
        return f"machine_timeout non sta prima della prima tabella: {testo!r}"
    cfg.write_text("machine_timeout = 90\n", encoding="utf-8")
    b.lancia("controlla")
    if cfg.read_text(encoding="utf-8") != "machine_timeout = 90\n":
        return f"un valore scelto dalla persona è cambiato: {cfg.read_text(encoding='utf-8')!r}"
    # #7243: al login senza rete lo scarico fallisce, e la linea deve arrivare lo stesso
    cfg.unlink()
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    (b.app / "arturo.json").write_text(json.dumps({**c, "mod_sorgente": "git@example.invalid:nessuno/niente.git"}), encoding="utf-8")
    rc, out = b.lancia("controlla")
    (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
    if "ERRORE" not in out or not cfg.exists() or "machine_timeout = 60" not in cfg.read_text(encoding="utf-8"):
        return f"con lo scarico fallito la linea fra i core non arriva: rc {rc}, {out[-200:]}"
    # rev-5/12 n.24: la linea è di Volta, e arriva anche senza aggiornamento automatico del mod
    for come, altra_c, segno in (("senza mod_sorgente", {k: v for k, v in c.items() if k != "mod_sorgente"}, "SPENTO"),
                                 ("in modo manuale", {**c, "mod_modo": "manuale"}, "MANUALE")):
        cfg.unlink()
        (b.app / "arturo.json").write_text(json.dumps(altra_c), encoding="utf-8")
        rc, out = b.lancia("controlla")
        (b.app / "arturo.json").write_text(json.dumps(c), encoding="utf-8")
        if segno not in out or not cfg.exists():
            return f"{come} la linea fra i core non arriva: rc {rc}, {out[-200:]}"
    # l'installazione a mano (installa --da) non passa dal controllo: la linea la porta contorno()
    cfg.unlink()
    mano = b.t / "mano84/arturo"
    (mano / "mods/arturo").mkdir(parents=True)
    (mano / "mods/arturo/main.js").write_text("// a mano\n", encoding="utf-8")
    rc, out = b.lancia("installa", "--da", str(mano))
    if rc != 0 or not cfg.exists():
        return f"l'installazione a mano non porta la linea fra i core: rc {rc}, {out[-200:]}"
    # il LaunchAgent herdr-core di servizi-gui.sh parte al login prima del controllo: porta la variabile lui
    servizi = (SCRIPT.parent / "servizi-gui.sh").read_text(encoding="utf-8")
    if "<key>HC_RECONNECT_MS</key><string>2000</string>" not in servizi:
        return "il plist herdr-core di servizi-gui.sh non porta HC_RECONNECT_MS: al login il core parte col ritardo di serie"
    dove = b.t / "agenti"
    b.lancia("attiva", b.url(), VOLTA_AGENTE_PROVA=str(dove))
    import plistlib  # noqa: PLC0415
    import re  # noqa: PLC0415
    atteso = re.search(r'^LINEA_RIPROVA_MS = "(\d+)"', SCRIPT.read_text(encoding="utf-8"), re.M)
    atteso = atteso.group(1) if atteso else None
    # rev-5/12 n.24: senza il LaunchAgent herdr-core (i tester) il core lo avvia `hc connect` dell'app, prima
    # del controllo: l'app gli porta la variabile, con lo stesso valore dello script
    hc_rs = SCRIPT.parent.parent / "src" / "hc.rs"
    if hc_rs.is_file():
        rs = hc_rs.read_text(encoding="utf-8")
        valore = re.search(r'^pub const RECONNECT_MS: &str = "(\d+)";', rs, re.M)
        if not valore or valore.group(1) != atteso:
            return f"RECONNECT_MS di src/hc.rs non è LINEA_RIPROVA_MS ({atteso}): {valore.group(1) if valore else None}"
        if 'reconnect_env(std::env::var_os("HC_RECONNECT_MS"))' not in rs or "command.env(name, value)" not in rs:
            return "Core::connect di src/hc.rs non porta HC_RECONNECT_MS a `hc connect`: al login il core parte senza"
    for nome in ("org.stellakamikaze.volta.mod.plist", "org.stellakamikaze.volta.core.plist"):
        f = dove / nome
        env = plistlib.loads(f.read_bytes()).get("EnvironmentVariables", {}) if f.exists() else {}
        if not atteso or env.get("HC_RECONNECT_MS") != atteso:
            return f"{nome} non porta HC_RECONNECT_MS={atteso}: {env}"
    return None


def vm86(b: Banco):
    """L'agente del core non riaccende un core spento (6/12/2026): fuori dalla sandbox hc server status lo avvierebbe."""
    if not hasattr(socket, "AF_UNIX"):
        return None
    env = notte(programmi_banco(b))
    log = b.t / "hc.log"
    rc, out = b.lancia("core-aggiorna", **dict(env, HC_SOCKET=str(b.t / "nessuno.sock")))
    if righe(log):
        return f"a core spento l'agente ha chiamato hc, che lo riaccende: {righe(log)}"
    st = json.loads((b.cache / "programmi-stato.json").read_text(encoding="utf-8"))["core"]
    if rc != 0 or st.get("esito") != "spento" or st.get("libero") is not True:
        return f"a core spento l'esito dell'agente non è spento: rc {rc}, {st}"
    rc, out = b.lancia("core-aggiorna", **env)
    if "server status" not in righe(log):
        return f"a core acceso l'agente non guarda il core: {righe(log)}"
    return None


def vm87(b: Banco):
    """Il contorno() interrotto dopo scambia() si rifà al giro ALLINEATO, una volta (6/12/2026)."""
    rc, out = b.lancia("controlla")
    fatto = b.app / "volta-mod" / "contorno.json"
    v = b.versione().get("versione")
    if rc != 0 or "AGGIORNATO" not in out or not fatto.is_file() or \
            json.loads(fatto.read_text(encoding="utf-8")).get("versione") != v:
        return f"l'installazione non segna il contorno finito: rc {rc}, {out[-200:]}, {fatto.exists()}"
    layout = b.app / "layouts" / "arturo.json"
    prima = layout.stat().st_mtime_ns
    time.sleep(0.05)
    rc, out = b.lancia("controlla")
    if "ALLINEATO" not in out or layout.stat().st_mtime_ns != prima:
        return f"a contorno finito il giro ALLINEATO riscrive il layout: {out[-200:]}"
    # il colpo di volta.js dopo scambia(): VERSIONE nuova, contorno a metà e niente contorno.json
    fatto.unlink()
    layout.unlink()
    (b.app / "volta_mod.py").unlink()
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out:
        return f"il giro dopo un contorno interrotto non è ALLINEATO: rc {rc}, {out[-200:]}"
    if not layout.is_file() or not (b.app / "volta_mod.py").is_file():
        return "il giro ALLINEATO non rifà il contorno interrotto: layout o volta_mod.py restano assenti"
    if not fatto.is_file() or json.loads(fatto.read_text(encoding="utf-8")).get("versione") != v:
        return "dopo il contorno rifatto contorno.json non segna la versione"
    # rev-5/12 n.25: un guasto che si ripete in contorno() (qui layouts è un file, e la cartella non si fa)
    # non fa errore: il giro resta ALLINEATO, lo dice, e non segna il contorno finito
    fatto.unlink()
    shutil.rmtree(layout.parent)
    layout.parent.write_text("bloccato\n", encoding="utf-8")
    for giro in (1, 2):
        rc, out = b.lancia("controlla")
        if rc != 0 or "ALLINEATO" not in out or "CONTORNO" not in out or b.stato().get("esito") != "allineato":
            return f"un contorno che fallisce sempre ferma il giro ALLINEATO ({giro}): rc {rc}, {out[-200:]}"
        if fatto.exists():
            return "un contorno fallito segna contorno.json"
    layout.parent.unlink()
    rc, out = b.lancia("controlla")
    if "ALLINEATO" not in out or not layout.is_file() or not fatto.is_file():
        return f"tolto il guasto il contorno non si rifà: {out[-200:]}"
    return None


def vm88(b: Banco):
    """Lo stesso N firmato di nuovo in un'altra sorgente non è una compromissione (rev-5/12 n.29)."""
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"prima installazione: rc {rc}, {out[-200:]}"
    # il repository dei tester: stesso contenuto, volta-mod-1 firmato di nuovo (un altro oggetto)
    tester = b.t / "tester"
    g(b.t, "clone", "-q", str(b.repo), str(tester))
    g(tester, "tag", "-d", "volta-mod-1")
    g(tester, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(b.chiave), "tag", "-s", "-m", "volta-mod-1 tester", "volta-mod-1")
    if g(tester, "rev-parse", "refs/tags/volta-mod-1") == g(b.repo, "rev-parse", "refs/tags/volta-mod-1"):
        return "il banco non ha fatto un volta-mod-1 diverso"
    rc, out = b.lancia("attiva", tester.as_uri())
    if rc != 0:
        return f"attiva: rc {rc}, {out[-200:]}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out:
        return f"il cambio di sorgente dà un falso allarme: rc {rc}, {out[-200:]}, {b.stato().get('motivo')}"
    noto = json.loads((b.cache / "mod-tag.json").read_text(encoding="utf-8"))
    if noto.get("sorgente") != tester.as_uri() or noto.get("tag_oggetto") != g(tester, "rev-parse", "refs/tags/volta-mod-1"):
        return f"mod-tag.json non segna la sorgente nuova: {noto}"
    # sulla stessa sorgente lo stesso N con un altro oggetto resta una compromissione
    g(tester, "tag", "-d", "volta-mod-1")
    g(tester, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(b.chiave), "tag", "-s", "-m", "volta-mod-1 rifatto", "volta-mod-1")
    rc, out = b.lancia("controlla")
    if rc != 1 or "COMPROMESSO" not in out or "cambiato" not in b.stato().get("motivo", ""):
        return f"stesso N con un altro oggetto sulla stessa sorgente: rc {rc}, {out[-200:]}"
    # il ritorno all'installatore pubblico, più indietro dei tester: un N più basso su un'altra sorgente non
    # si installa ma non è una compromissione (rev-5/12 n.29, secondo giro)
    (tester / "arturo/mods/arturo/main.js").write_text("// tester 2\n", encoding="utf-8")
    g(tester, "commit", "-qam", "tester 2")
    g(tester, "-c", "gpg.format=ssh", "-c", "user.signingkey=" + str(b.chiave), "tag", "-s", "-m", "volta-mod-2", "volta-mod-2")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"volta-mod-2 dei tester: rc {rc}, {out[-200:]}"
    b.lancia("attiva", b.url())
    rc, out = b.lancia("controlla")
    if "COMPROMESSO" in out or b.stato().get("esito") == "compromesso" or "più vecchio" not in b.stato().get("motivo", ""):
        return f"un N più basso su un'altra sorgente dà una compromissione: rc {rc}, {out[-200:]}, {b.stato()}"
    if (b.mod() / "main.js").read_text(encoding="utf-8") != "// tester 2\n":
        return "un N più basso su un'altra sorgente ha riportato indietro il mod"
    return None


# linea_core() sul ramo Windows, con winreg e ctypes finti e os.name "nt" visto solo dallo script.
FIGLIO_VM88 = r"""
import importlib.util, json, os, sys, types
os.environ.pop("VOLTA_LINEA_PROVA", None)
os.environ["XDG_CONFIG_HOME"] = sys.argv[2]
os.environ["APPDATA"], os.environ["VOLTA_CACHE"] = sys.argv[3], sys.argv[4]
reg, avvisi = {}, []
class Chiave:
    def __enter__(self): return self
    def __exit__(self, *a): return False
def query(k, nome):
    if nome not in reg: raise OSError("manca")
    return reg[nome], 1
wr = types.SimpleNamespace(HKEY_CURRENT_USER=1, KEY_READ=1, KEY_WRITE=2, REG_SZ=1, OpenKey=lambda *a: Chiave(),
                           QueryValueEx=query, SetValueEx=lambda k, nome, z, tipo, v: reg.__setitem__(nome, v))
ct = types.SimpleNamespace(windll=types.SimpleNamespace(user32=types.SimpleNamespace(
    SendMessageTimeoutW=lambda *a: avvisi.append([x if isinstance(x, (int, str)) else None for x in a]) or 1)))
sys.modules["winreg"], sys.modules["ctypes"] = wr, ct
spec = importlib.util.spec_from_file_location("vm", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class Finto:
    def __init__(self, vero, **su): self.vero, self.su = vero, su
    def __getattr__(self, k): return self.su[k] if k in self.su else getattr(self.vero, k)
m.os, m.sys = Finto(os, name="nt"), Finto(sys, platform="win32")
primo = m.linea_core(); n = len(avvisi); secondo = m.linea_core(); n2 = len(avvisi)
# il registro ha già 2000, scritto senza avviso dallo script di prima: niente segno nella cache
os.remove(os.path.join(sys.argv[4], m.LINEA_AVVISATA)); terzo = m.linea_core()
print(json.dumps({"reg": reg, "avvisi": avvisi, "dopo_primo": n, "dopo_secondo": n2, "primo": primo,
                  "secondo": secondo, "terzo": terzo, "config": str(m.config_core())}))
"""


def vm89(b: Banco):
    """HC_RECONNECT_MS nel registro avvisa Explorer con WM_SETTINGCHANGE (rev-5/12 n.40)."""
    xdg, appdata, cache88 = b.t / "xdg88", b.t / "appdata88", b.t / "cache88"
    r = subprocess.run([sys.executable, "-c", FIGLIO_VM88, str(b.script), str(xdg), str(appdata), str(cache88)],
                       capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return "il figlio non risponde: rc %d, %s" % (r.returncode, (r.stdout + r.stderr)[-240:])
    if d["reg"].get("HC_RECONNECT_MS") != "2000":
        return f"HC_RECONNECT_MS non scritta nel registro: {d}"
    if d["dopo_primo"] != 1 or d["avvisi"][0][1:4] != [0x1A, 0, "Environment"]:
        return f"la scrittura nel registro non manda WM_SETTINGCHANGE \"Environment\": {d['avvisi']}"
    if d["dopo_secondo"] != 1 or "HC_RECONNECT_MS" in d["secondo"]:
        return f"col valore già giusto riscrive o riavvisa: {d}"
    # rev-5/12 n.40: il valore scritto senza avviso dallo script di prima riceve l'avviso una volta
    if len(d["avvisi"]) != 2 or "HC_RECONNECT_MS" in d["terzo"]:
        return f"col valore già nel registro ma mai avvisato non manda WM_SETTINGCHANGE: {d}"
    # rev-5/12 n.27: su Windows herdr-core legge %APPDATA%\herdr-core\config.toml (aiuto di hc 0.1.22)
    cfg = appdata / "herdr-core" / "config.toml"
    if Path(d["config"]) != cfg or "machine_timeout = 60" not in (cfg.read_text(encoding="utf-8") if cfg.exists() else ""):
        return f"su Windows machine_timeout non va in %APPDATA%, dove il core lo legge: {d['config']}"
    if (xdg / "herdr-core").exists():
        return "su Windows machine_timeout scritto in ~/.config, che herdr-core lì non legge"
    return None


def senza_node(path: str | None = None) -> str | None:
    """Il motivo per fermare il banco se node manca nel PATH (rev-5/12 n.47), o None: i casi dei moduli JS
    escono verdi senza node (`if not node: return None`), e il riassunto li conterebbe come provati."""
    if shutil.which("node", path=path):
        return None
    return "node non c'è nel PATH: i casi dei moduli JS uscirebbero verdi senza provare niente"


def vm90(b: Banco):
    """Senza node il banco è rosso prima dei casi, con node gira."""
    import re  # noqa: PLC0415
    vuota = b.t / "senza-node"
    vuota.mkdir()
    if not senza_node(str(vuota)):
        return "senza node nel PATH senza_node() non ferma il banco"
    if shutil.which("node") and senza_node():
        return "con node nel PATH senza_node() ferma il banco"
    m = re.search(r"\ndef main\(\) -> int:\n(.*?)\n\n\n", Path(__file__).read_text(encoding="utf-8"), re.S)
    corpo = m.group(1) if m else ""
    i, j = corpo.find("senza_node()"), corpo.find("esiti = gira(SCRIPT, casi)")
    if i < 0 or j < 0 or i > j or "return 1" not in corpo[i:j] or "casi verdi" not in corpo[i:j]:
        return "main() non si ferma senza node prima dei casi: il riassunto li conterebbe verdi senza provarli"
    return None


# linea_core() con launchctl (subprocess.run) e winreg finti, in un Python a parte: sys.platform e os.name
# cambiano solo lì. Argomenti: script, config.toml, piattaforma (darwin o nt), valore già presente ("" = niente).
LINEA_FINTA = r"""import importlib.util, json, os, subprocess, sys, types
from pathlib import Path
script, cfg, piattaforma, presente = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4]
os.environ.pop("VOLTA_LINEA_PROVA", None)
# il segno dell'avviso a Explorer (rev-5/12 n.40) va nella cartella del banco, mai nella cache vera
os.environ["VOLTA_CACHE"] = str(cfg.parent / "cache")
spec = importlib.util.spec_from_file_location("volta_mod_linea", script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.config_core = lambda: cfg
# niente WM_SETTINGCHANGE vero alle finestre della macchina del banco: VM89 prova l'avviso
m.avvisa_ambiente = lambda: None
chiamate, reg = [], ({"HC_RECONNECT_MS": presente} if presente else {})
def run(cmd, **kw):
    chiamate.append(list(cmd))
    return subprocess.CompletedProcess(cmd, 0, stdout=presente + "\n" if "getenv" in cmd else "", stderr="")
subprocess.run = run
class Chiave:
    def __enter__(self): return self
    def __exit__(self, *a): return False
def leggi(k, nome):
    if nome not in reg:
        raise OSError(2, "assente")
    return reg[nome], 1
def scrivi(k, nome, _r, _t, valore):
    chiamate.append(["SetValueEx", nome, valore])
    reg[nome] = valore
w = types.ModuleType("winreg")
w.HKEY_CURRENT_USER, w.KEY_READ, w.KEY_WRITE, w.REG_SZ = 1, 1, 2, 1
w.OpenKey, w.QueryValueEx, w.SetValueEx = (lambda *a: Chiave()), leggi, scrivi
sys.modules["winreg"] = w
# Da Python 3.13 Path() sceglie WindowsPath o PosixPath da os.name a ogni chiamata: col finto "nt" sul Mac
# ogni Path() di volta_mod.py diventava WindowsPath e falliva. Il modulo tiene la classe di questa macchina.
m.Path = type(Path())
sys.platform = "darwin" if piattaforma == "darwin" else "win32"
os.name = "posix" if piattaforma == "darwin" else "nt"
esito = m.linea_core()
print(json.dumps({"esito": esito, "chiamate": chiamate, "valore": m.LINEA_RIPROVA_MS}))
"""


def vm92(b: Banco):
    """Un controllo fermato fra le due rinomine di scambia() lascia Volta senza mods/arturo: il giro dopo
    rimette il mod di prima (revisione Fable, 9/12/2026)."""
    rc, out = b.lancia("controlla")
    if "AGGIORNATO" not in out:
        return f"prima installazione: rc {rc}, {out[-240:]}"
    prima = b.app / "volta-mod" / "prima" / "arturo"
    if prima.exists():
        shutil.rmtree(prima)
    prima.parent.mkdir(parents=True, exist_ok=True)
    os.replace(str(b.mod()), str(prima))  # lo stato dopo la prima rinomina di scambia(), senza la seconda
    rc, out = b.lancia("controlla")
    if "RIPARATO" not in out or not (b.mod() / "main.js").exists() or prima.exists():
        return f"mods/arturo mancante non torna dal mod di prima: rc {rc}, {out[-240:]}, mod {b.mod().exists()}"
    # con mods/arturo al suo posto e il mod di prima accanto (dopo uno scambio riuscito) non tocca niente
    shutil.copytree(b.mod(), prima)
    rc, out = b.lancia("controlla")
    if rc != 0 or "RIPARATO" in out or not prima.exists() or "guasti" in b.stato():
        return f"la riparazione scatta anche col mod al suo posto: rc {rc}, {out[-240:]}"
    return None


def vm91(b: Banco):
    """I rami launchctl e winreg di linea_core: la variabile si scrive solo se manca o è diversa."""
    finto = b.t / "linea_finta.py"
    finto.write_text(LINEA_FINTA, encoding="utf-8")
    cfg = b.t / "core" / "config.toml"
    env = {k: v for k, v in os.environ.items() if k != "VOLTA_LINEA_PROVA"}

    def giro(piattaforma, presente):
        r = subprocess.run([sys.executable, str(finto), str(b.script), str(cfg), piattaforma, presente],
                           capture_output=True, text=True, env=env, timeout=60)
        if r.returncode != 0:
            raise RuntimeError("linea_core finta: %s" % r.stderr.strip()[-300:])
        return json.loads(r.stdout.strip().splitlines()[-1])

    v = giro("darwin", "30000")
    giusto = v["valore"]
    attese = [["launchctl", "getenv", "HC_RECONNECT_MS"], ["launchctl", "setenv", "HC_RECONNECT_MS", giusto]]
    if v["chiamate"] != attese or "HC_RECONNECT_MS in launchd" not in v["esito"]:
        return f"Mac, launchd senza il valore giusto: setenv non parte come deve: {v}"
    v = giro("darwin", giusto)
    if v["chiamate"] != [attese[0]] or v["esito"] != "allineata":
        return f"Mac, launchd già col valore giusto: setenv parte lo stesso: {v}"
    v = giro("nt", "")
    if v["chiamate"] != [["SetValueEx", "HC_RECONNECT_MS", giusto]] or "nell'utente" not in v["esito"]:
        return f"Windows, variabile assente: SetValueEx non parte come deve: {v}"
    v = giro("nt", giusto)
    if v["chiamate"] or v["esito"] != "allineata":
        return f"Windows, variabile già giusta: SetValueEx parte lo stesso: {v}"
    cfg.parent.mkdir(exist_ok=True)
    cfg.write_bytes(b'nome = "\xff"\n')   # non in UTF-8: il giro lo dice, lo lascia com'è e va avanti (#7028)
    v = giro("darwin", giusto)
    if "config del core non scritta" not in v["esito"] or cfg.read_bytes() != b'nome = "\xff"\n':
        return f"config.toml non in UTF-8: {v}"
    return None


def vm93(b: Banco):
    """Una firma GPG col marcatore SSH scritto nel messaggio del tag: git verifica l'ultimo marcatore, quello
    GPG, e i firmatari non contano. Il controllo guarda l'ultimo marcatore (12/12/2026)."""
    if not c_e_gpg():
        raise Salto(NIENTE_GPG)
    rc, out = b.lancia("controlla")
    if "AGGIORNATO" not in out:
        return f"prima installazione: rc {rc}, {out[-240:]}"
    gnupg = b.t / "gnupg"
    gnupg.mkdir(mode=0o700)
    e = dict(os.environ, GNUPGHOME=str(gnupg))
    subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Banco <banco@example.invalid>", "ed25519", "sign", "1d"],
                   check=True, capture_output=True, env=e)
    messaggio = "volta-mod-2\n\n-----BEGIN SSH SIGNATURE-----\nfinta\n-----END SSH SIGNATURE-----\n"
    subprocess.run(["git", "-c", "gpg.format=openpgp", "-c", "user.signingkey=banco@example.invalid", "tag", "-s", "-m",
                    messaggio, "volta-mod-2"], cwd=b.repo, check=True, capture_output=True, env=e)
    b.env.update(GNUPGHOME=str(gnupg), PATH="%s%s%s" % (b.env.get("PATH", os.environ.get("PATH", "")), os.pathsep,
                                                       os.path.dirname(shutil.which("gpg"))))
    rc, out = b.lancia("controlla")
    s = b.stato()
    if "COMPROMESSO" not in out or s.get("esito") != "compromesso" or "firma non SSH" not in s.get("motivo", ""):
        return f"tag GPG col marcatore SSH nel messaggio accettato: rc {rc}, {out[-240:]}, stato {s}"
    if b.versione().get("tag") != "volta-mod-1":
        return f"il mod è cambiato: {b.versione()}"
    return None



# VM95: il gpg.program che mette nell'armatura della firma una riga Comment col marcatore SSH dopo un \x1c.
GPG_COMMENTO = r"""#!%s
import subprocess, sys
r = subprocess.run(["gpg"] + sys.argv[1:], stdin=sys.stdin.buffer, stdout=subprocess.PIPE)
inizio = b"-----BEGIN PGP SIGNATURE-----\n"
sys.stdout.buffer.write(r.stdout.replace(inizio, inizio + b"Comment: x\x1c-----BEGIN SSH SIGNATURE-----\n", 1))
sys.exit(r.returncode)
"""


def vm95(b: Banco):
    """Una firma GPG con una riga Comment "x\\x1c-----BEGIN SSH SIGNATURE-----" nell'armatura: git divide le righe
    solo su \\n, e l'ultimo marcatore resta quello GPG. splitlines() di Python divide anche su \\x1c e vedeva
    per ultimo il marcatore SSH (revisione 12/12/2026)."""
    if not c_e_gpg():
        raise Salto(NIENTE_GPG)
    rc, out = b.lancia("controlla")
    if "AGGIORNATO" not in out:
        return f"prima installazione: rc {rc}, {out[-240:]}"
    gnupg = b.t / "gnupg"
    gnupg.mkdir(mode=0o700)
    e = dict(os.environ, GNUPGHOME=str(gnupg))
    subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Banco <banco@example.invalid>", "ed25519", "sign", "1d"],
                   check=True, capture_output=True, env=e)
    finto = b.t / "gpg-commento"
    finto.write_text(GPG_COMMENTO % sys.executable, encoding="utf-8")
    finto.chmod(0o755)
    subprocess.run(["git", "-c", "gpg.format=openpgp", "-c", "gpg.program=" + str(finto), "-c", "user.signingkey=banco@example.invalid",
                    "tag", "-s", "-m", "volta-mod-2", "volta-mod-2"], cwd=b.repo, check=True, capture_output=True, env=e)
    testo = subprocess.run(["git", "cat-file", "tag", "volta-mod-2"], cwd=b.repo, capture_output=True, env=e).stdout
    if b"\x1c-----BEGIN SSH SIGNATURE-----" not in testo:
        return "il gpg finto non ha messo la riga Comment nella firma"
    b.env.update(GNUPGHOME=str(gnupg), PATH="%s%s%s" % (b.env.get("PATH", os.environ.get("PATH", "")), os.pathsep,
                                                       os.path.dirname(shutil.which("gpg"))))
    rc, out = b.lancia("controlla")
    s = b.stato()
    if "COMPROMESSO" not in out or s.get("esito") != "compromesso" or "firma non SSH" not in s.get("motivo", ""):
        return f"tag GPG col marcatore SSH dopo un \\x1c accettato: rc {rc}, {out[-240:]}, stato {s}"
    if b.versione().get("tag") != "volta-mod-1":
        return f"il mod è cambiato: {b.versione()}"
    return None

# core() con sys.platform e os.name di Windows e ctypes.windll finto: GetLastInputInfo dice da quanto nessuno tocca
# tastiera e mouse. `misura`: "buona", "sessione0" (ssh, servizi: senza desktop) o "assente" (niente windll).
CORE_WIN_FINTO = r"""import ctypes, importlib.util, json, os, sys, types
from pathlib import Path
script, fermo, misura = sys.argv[1], float(sys.argv[2]), sys.argv[3]
os.environ.pop("VOLTA_FERMO", None)
spec = importlib.util.spec_from_file_location("volta_mod_win", script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.Path = type(Path())
# urllib e ssl col finto "nt" cercano i certificati e i percorsi di Windows: core/latest.json arriva già letto
m.scarica_testo = lambda *a, **k: '{"version": "0.1.20", "generation": 1}'
ADESSO = 50_000_000
class Nucleo:
    def GetCurrentProcessId(self): return 7
    def ProcessIdToSessionId(self, pid, rif):
        rif._obj.value = 0 if misura == "sessione0" else 1
        return 1
    def GetTickCount(self): return ADESSO
class Utente:
    def GetLastInputInfo(self, rif):
        rif._obj.dwTime = ADESSO - int(fermo * 1000)
        return 1
# "assente" su un Windows vero: senza toglierla qui resta la windll vera, e l'esito segue il computer (25/12/2026)
ctypes.windll = types.SimpleNamespace(**({} if misura == "assente" else {"kernel32": Nucleo(), "user32": Utente()}))
sys.platform = "win32"
os.name = "nt"
print(json.dumps(m.core()))
"""


def vm94(b: Banco):
    """Su Windows il core si aggiorna solo a computer fermo da 30 minuti: prima l'attività oraria lanciava
    hc update con la persona al computer e chiudeva le schede (12/12/2026). Senza misura aspetta."""
    finto = b.t / "core_win_finto.py"
    finto.write_text(CORE_WIN_FINTO, encoding="utf-8")
    env = {**b.env, **notte(programmi_banco(b))}
    log = b.t / "hc.log"
    for fermo, misura, aggiorna in (("60", "buona", False), ("7200", "sessione0", False), ("7200", "assente", False),
                                    ("7200", "buona", True)):
        log.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, str(finto), str(b.script), fermo, misura], capture_output=True, text=True,
                           env=env, timeout=120)
        try:
            esito = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return f"core() finto su Windows non risponde: {r.stdout[-200:]} {r.stderr[-300:]}"
        partito = any(x.startswith("update") for x in righe(log))
        if partito != aggiorna or (not aggiorna and esito.get("attesa") != "computer in uso"):
            return f"Windows, fermo {fermo} s, misura {misura}: update {partito}, esito {esito}"
    return None


def vm96(b: Banco):
    f = b.app / "arturo.json"
    rotto = '{\n  "base": "/lavori",\n  "chi": "ada",\n}\n'
    f.write_text(rotto, encoding="utf-8")
    for args in (("attiva", b.url()), ("disattiva",), ("manuale",), ("automatico",)):
        rc, out = b.lancia(*args)
        if rc != 1 or "arturo.json" not in out or "riga " not in out or "Traceback" in out:
            return f"{args[0]} con arturo.json rotto non si ferma con la riga: rc {rc}, {out[-300:]}"
        if f.read_text(encoding="utf-8") != rotto:
            return f"{args[0]} ha riscritto un arturo.json che non sa leggere"
        for c in b.app.glob("arturo.json.rotto-2*"):  # come se fosse di un altro giorno: non se ne aggiunge una
            c.rename(c.with_name("arturo.json.rotto-prima"))
    copie = sorted(b.app.glob("arturo.json.rotto-*"))
    if len(copie) != 1 or copie[0].read_text(encoding="utf-8") != rotto or copie[0].name not in out:
        return f"la copia del file rotto non è una, uguale e nominata: {[c.name for c in copie]}, {out[-200:]}"
    rc, out = b.lancia("controlla", "--forza")
    s = b.stato()
    if rc != 1 or "SPENTO" in out or s.get("esito") != "errore" or "arturo.json" not in s.get("motivo", "") or "riga " not in s["motivo"]:
        return f"controlla con arturo.json rotto: rc {rc}, {out[-200:]}, stato {s}"
    if len(list(b.app.glob("arturo.json.rotto-*"))) != 1:
        return "il controllo orario lascia una copia a ogni giro"
    rc, out = b.lancia("stato")
    if not json.loads(out).get("config_rotta"):
        return "stato non dice che arturo.json non si legge"
    if "if (d.sorgente || d.config_rotta) setShared(" not in (MOD_JS / "volta.js").read_text(encoding="utf-8"):
        return "volta.js non mostra l'errore di un arturo.json che non si legge"
    f.write_text("[]", encoding="utf-8")
    rc, out = b.lancia("manuale")
    if rc != 1 or "Traceback" in out or f.read_text(encoding="utf-8") != "[]":
        return f"un arturo.json che non è un oggetto si riscrive: rc {rc}, {out}"
    f.write_text("\n", encoding="utf-8")
    rc, out = b.lancia("attiva", b.url())
    if rc != 0 or json.loads(f.read_text(encoding="utf-8")).get("mod_sorgente") != b.url():
        return f"un arturo.json vuoto ferma attiva: rc {rc}, {out}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"con arturo.json di nuovo buono il mod non si aggiorna: rc {rc}, {out}"


# La persona salva una voce sua proprio fra la lettura e la scrittura di chi cambia arturo.json: il salvataggio
# avviene alla prima scrittura del file di lavoro accanto, quando il testo nuovo è già deciso.
SALVA_IN_MEZZO = r"""import importlib.util, json, os, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("vm_config", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
f = m.app_home() / "arturo.json"
vera, fatto = os.replace, []
scrivi_vera = Path.write_text
def scrive(p, *a, **k):
    r = scrivi_vera(p, *a, **k)
    if p.name.startswith("arturo.json.") and not fatto:
        fatto.append(1)
        d = json.loads(f.read_text(encoding="utf-8"))
        d["note_progetto"] = "mio"
        scrivi_vera(f, json.dumps(d), encoding="utf-8")
    return r
Path.write_text = scrive
sys.exit(m.main(sys.argv[2:]))
"""


def vm120(b: Banco):
    f = b.app / "arturo.json"
    for args in (("manuale",), ("attiva", b.url()), ("disattiva",)):
        f.write_text(json.dumps({"base": "/x"}), encoding="utf-8")
        r = subprocess.run([sys.executable, "-c", SALVA_IN_MEZZO, str(b.script), *args], capture_output=True, text=True, env=b.env, timeout=60)
        d = json.loads(f.read_text(encoding="utf-8"))
        if r.returncode != 0 or d.get("note_progetto") != "mio" or d.get("base") != "/x":
            return f"{args[0]} perde la voce salvata mentre scriveva: rc {r.returncode}, {d}, {r.stderr[-300:]}"
        if (d.get("mod_sorgente") != b.url()) if args[0] == "attiva" else (d.get("mod_modo") != "manuale"):
            return f"{args[0]} non ha scritto la sua voce: {d}"
    if list(b.app.glob("arturo.json.*")):
        return f"resta un file di lavoro: {[x.name for x in b.app.glob('arturo.json.*')]}"
    prima = '{"mod_modo":   "manuale"}'   # scritto a mano, con la forma della persona
    f.write_text(prima, encoding="utf-8")
    b.lancia("manuale")
    if f.read_text(encoding="utf-8") != prima:
        return "senza niente da cambiare arturo.json si riscrive"

    def config(voci: dict) -> tuple:
        r = subprocess.run([sys.executable, str(b.script), "config"], input=json.dumps(voci).encode(), capture_output=True, env=b.env, timeout=60)
        return r.returncode, r.stdout.decode("utf-8").strip(), r.stderr.decode("utf-8")
    f.write_text(json.dumps({"base": "/lavori", "chi": "ada", "radice": "/vecchia"}), encoding="utf-8")
    rc, out, err = config({"metti": {"arturo": ["python3", "è"]}, "se_manca": {"chi": "altro", "ripresa": "spenta", "vuota": ""}, "togli": ["radice"]})
    d = json.loads(f.read_text(encoding="utf-8"))
    if rc != 0 or out != "/lavori" or d != {"base": "/lavori", "chi": "ada", "arturo": ["python3", "è"], "ripresa": "spenta"}:
        return f"config: rc {rc}, base {out!r}, {d}, {err[-300:]}"
    f.unlink()
    rc, out, err = config({"se_manca": {"ripresa": "spenta"}})
    if rc != 0 or out or json.loads(f.read_text(encoding="utf-8")) != {"ripresa": "spenta"}:
        return f"config senza arturo.json: rc {rc}, {out}, {err[-300:]}"
    rotto = '{\n  "base": "/lavori",\n  "chi": "ada",\n}\n'
    f.write_text(rotto, encoding="utf-8")
    rc, out, err = config({"metti": {"base": "/altra"}})
    riga, _, copia = out.partition(" ")
    if rc != 3 or not riga.isdigit() or not (b.app / copia).is_file() or f.read_text(encoding="utf-8") != rotto:
        return f"config con un file rotto: rc {rc}, {out!r}, {err[-300:]}"


def vm97(b: Banco):
    uno, due = {"VM_HERDR_VERSIONE": "0.9.1"}, {"VM_HERDR_VERSIONE": "0.9.9"}
    b.lancia("controlla", **uno)
    b.lancia("controlla", **uno)
    if b.chiamate("--version"):
        return "senza un rifiuto il controllo chiede lo stesso la versione dell'app"
    nuova_versione(b, "rotto", ROTTO="x")
    rc, out = b.lancia("controlla", **uno)
    s = b.stato()
    if rc != 1 or "RIFIUTATO" not in out or s.get("rifiutata_app") != "0.9.1" or not s.get("rifiutata_da"):
        return f"il rifiuto non dice quale app l'ha dato e da quando: rc {rc}, {out}, {s}"
    da, n = s["rifiutata_da"], b.controlli()
    rc, out = b.lancia("controlla", **uno)
    s = b.stato()
    if "RIFIUTATA" not in out or b.controlli() != n or s.get("rifiutata_app") != "0.9.1" or s.get("rifiutata_da") != da:
        return f"con la stessa app il mod bocciato si riprova, o lo stato perde qualcosa: {out}, {s}"
    # un errore di rete in mezzo: chi ha bocciato e da quando restano
    shutil.move(str(b.repo), str(b.t / "repo-via"))
    b.lancia("controlla", **uno)
    shutil.move(str(b.t / "repo-via"), str(b.repo))
    s = b.stato()
    if s.get("esito") != "errore" or s.get("rifiutata_app") != "0.9.1" or s.get("rifiutata_da") != da:
        return f"un errore di rete perde il rifiuto: {s}"
    b.lancia("controlla", **uno)
    if b.controlli() != n:
        return "dopo un errore di rete il mod bocciato si riprova con la stessa app"
    # un'altra app: si riprova subito. Boccia ancora: la serie è la stessa, l'app è quella nuova
    rc, out = b.lancia("controlla", **due)
    s = b.stato()
    if b.controlli() != n + 1 or s.get("rifiutata_app") != "0.9.9" or s.get("rifiutata_da") != da:
        return f"con un'app nuova il mod bocciato non si riprova: {out}, {s}"
    # --forza riprova anche con la stessa app
    rc, out = b.lancia("controlla", "--forza", **due)
    if b.controlli() != n + 2 or "RIFIUTATO" not in out:
        return f"--forza non riprova il mod bocciato: {out}"
    # uno stato scritto prima di questa voce: vale come un'altra app, una volta
    s = b.stato()
    s.pop("rifiutata_app")
    (b.cache / "mod-stato.json").write_text(json.dumps(s), encoding="utf-8")
    b.lancia("controlla", **due)
    b.lancia("controlla", **due)
    if b.controlli() != n + 3:
        return f"uno stato senza rifiutata_app non si riprova una volta sola: {b.controlli() - n - 2} volte"
    (b.repo / "arturo/mods/arturo/ROTTO").unlink()
    b.salva("riparato")
    b.lancia("controlla", **due)
    if set(b.stato()) & {"rifiutata", "rifiutata_app", "rifiutata_da"}:
        return f"un'installazione riuscita non chiude la serie dei rifiuti: {b.stato()}"


def vm98(b: Banco):
    """Senza rete Volta diceva "installa GitHub CLI": il consiglio vale solo se GitHub ha chiesto un accesso."""
    (b.t / "git_spia.py").write_text(GIT_SPIA, encoding="utf-8")
    for d in ("vuota", "casa98"):
        (b.t / d).mkdir()
    c = json.loads((b.app / "arturo.json").read_text(encoding="utf-8"))
    (b.app / "arturo.json").write_text(json.dumps(dict(c, mod_sorgente=SORGENTE_HTTPS)), encoding="utf-8")
    env = {"VOLTA_GIT": json.dumps([sys.executable, str(b.t / "git_spia.py")]), "VOLTA_GH": "", "PATH": str(b.t / "vuota"),
           "HOME": str(b.t / "casa98"), "USERPROFILE": str(b.t / "casa98")}
    non_si_legge = "fatal: unable to access '%s/': " % SORGENTE_HTTPS
    for errore, consiglio in ((non_si_legge + "Could not resolve host: github.com", False),
                              (non_si_legge + "Failed to connect to github.com port 443", False),
                              (non_si_legge + "The requested URL returned error: 403", True),
                              ("remote: Repository not found.\nfatal: repository '%s/' not found" % SORGENTE_HTTPS, True)):
        rc, out = b.lancia("controlla", **dict(env, VM_GIT_ERRORE=errore))
        motivo = b.stato().get("motivo", "")
        if rc != 1 or errore.splitlines()[-1][-30:] not in motivo or ("gh non c'è" in motivo) != consiglio:
            return f"con {errore[-50:]!r} il consiglio su gh {'manca' if consiglio else 'esce lo stesso'}: rc {rc}, {motivo!r}, {out[-200:]}"
    return None


SCAMBIO_E_FERMO = r"""import importlib.util, json, os, sys
from pathlib import Path
os.environ.pop("VOLTA_FERMO", None)
os.environ.pop("VOLTA_RINOMINA_NEGATA", None)
spec = importlib.util.spec_from_file_location("volta_mod_99", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
t = Path(sys.argv[2])
nuovo, mod, prima = t / "nuovo", t / "mods" / "arturo", t / "prima"
for d, testo in ((nuovo, "nuovo"), (mod, "buono")):
    d.mkdir(parents=True)
    (d / "main.js").write_text(testo, encoding="utf-8")
vero, chiamate = os.replace, []
def cade(da, a):
    chiamate.append(a)
    if len(chiamate) == 2:
        raise OSError("disco pieno")
    vero(da, a)
os.replace = cade
try:
    errore = m.scambia(nuovo, mod, prima)
except OSError as e:
    errore = str(e)
os.replace = vero
f = mod / "main.js"
fermo = []
for riga in ('    | |   "HIDIdleTime" = 1800000000000', "niente"):
    m.corri = lambda argv, *a, **k: (0, "+-o IOHIDSystem\n" + riga + "\n")
    fermo.append(m.fermo_da())
print(json.dumps({"errore": errore, "chiamate": len(chiamate), "mod": f.read_text(encoding="utf-8") if f.is_file() else None, "fermo": fermo}))
"""


def vm99(b: Banco):
    """Due rotture che nessun caso vedeva (revisione, 12/12/2026): la finestra senza mod dopo uno scambio fallito, e
    "computer fermo" mille volte troppo presto, cioè Volta riavviata mentre la persona lavora."""
    if os.name == "nt":
        return None  # ioreg è del Mac; la misura di Windows sta in VM94
    finto = b.t / "scambio.py"
    finto.write_text(SCAMBIO_E_FERMO, encoding="utf-8")
    (b.t / "scambio").mkdir()
    r = subprocess.run([sys.executable, str(finto), str(b.script), str(b.t / "scambio")], capture_output=True, text=True, env=b.env, timeout=60)
    if r.returncode != 0:
        return f"lo scambio di prova non gira: {(r.stderr or r.stdout)[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    if d["errore"] != "disco pieno" or d["mod"] != "buono":
        return f"la seconda rinomina fallita non rimette il mod di prima: {d}"
    if d["fermo"] != [1800.0, 0.0]:
        return f"i secondi di computer fermo non tornano da ioreg: {d['fermo']}"
    return None


def vm102(b: Banco):
    impostazioni = b.app / "settings.json"
    segno = b.app / "volta-mod" / "leggibilita.json"
    base = {"terminal_line_height": 1.2, "minimum_contrast": 4.5}

    def dopo(testo, *comando):
        """settings.json dopo un giro del comando, da un computer che non l'ha mai ricevuto."""
        segno.unlink(missing_ok=True)
        impostazioni.write_text(testo, encoding="utf-8")
        _, out = b.lancia(*(comando or ("controlla",)))
        return impostazioni.read_text(encoding="utf-8"), out

    # 1. le voci che mancano arrivano, quella scelta dalla persona resta, anche se vale 1
    for prima, atteso in (('{"telemetry": false}', base), ('{"telemetry": false, "minimum_contrast": 1}', dict(base, minimum_contrast=1)),
                          ('{"telemetry": false, "terminal_line_height": 1.4}', dict(base, terminal_line_height=1.4))):
        testo, _ = dopo(prima)
        if json.loads(testo) != dict(atteso, telemetry=False):
            return f"settings.json {prima} è diventato {testo}"
    # 2. con tutte e due le scelte il file non si riscrive, e un file che non è JSON non si tocca
    for prima in ('{"telemetry": false, "minimum_contrast": 1, "terminal_line_height": 1}', '{rotto', '[1, 2]'):
        testo, out = dopo(prima)
        if testo != prima or "LEGGIBILITÀ" in out:
            return f"settings.json {prima} è stato riscritto: {testo}"
    # 3. un file rotto non consuma la volta: riparato, le riceve
    impostazioni.write_text('{"telemetry": false}', encoding="utf-8")
    b.lancia("controlla")
    if json.loads(impostazioni.read_text(encoding="utf-8")) != dict(base, telemetry=False):
        return "dopo un settings.json rotto e riparato i valori non arrivano più"
    # 4. la persona le toglie: il giro dopo non le rimette
    impostazioni.write_text('{"telemetry": false}', encoding="utf-8")
    b.lancia("controlla")
    if impostazioni.read_text(encoding="utf-8") != '{"telemetry": false}':
        return "i valori tolti dalla persona sono tornati"
    # 5. anche installa --da
    testo, out = dopo('{"telemetry": false}', "installa", "--da", str(b.repo / "arturo"))
    if json.loads(testo) != dict(base, telemetry=False):
        return f"installa --da non li scrive: {testo}, {out[-200:]}"
    return None


FILE_IN_USO = r"""import importlib.util, json, os, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("volta_mod_110", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.time.sleep = lambda s: None
vero = os.replace
def giro(t, occupato):
    # `occupato(nome, volte)`: vero se quella sostituzione è rifiutata; `volte` conta quelle già chieste per il file
    nuovo, mod, prima = t / "nuovo", t / "mods" / "arturo", t / "prima" / "arturo"
    for d, nomi in ((mod, ("a.js", "c.js", "main.js", "VERSIONE")), (nuovo, ("a.js", "b.js", "c.js", "main.js", "VERSIONE"))):
        d.mkdir(parents=True)
        for n in nomi:
            (d / n).write_text("nuovo" if d == nuovo else "prima", encoding="utf-8")
    volte = {}
    def cade(da, a):
        n = Path(a).name
        if Path(da) == mod:
            raise PermissionError("cartella aperta")
        volte[n] = volte.get(n, 0) + 1
        if occupato(n, volte[n]):
            raise PermissionError("in uso: " + n)
        vero(da, a)
    os.replace = cade
    try:
        errore = m.scambia(nuovo, mod, prima)
    except OSError as e:
        errore = str(e)
    os.replace = vero
    return {"errore": errore, "mod": {p.name: p.read_text(encoding="utf-8") for p in mod.iterdir()}}
t = Path(sys.argv[2])
print(json.dumps({"fisso": giro(t / "1", lambda n, v: n == "c.js"),
                  "ritorno": giro(t / "2", lambda n, v: n == "c.js" or (n == "a.js" and v > 1)),
                  "breve": giro(t / "3", lambda n, v: n == "c.js" or (n == "a.js" and v in (2, 3)))}))
"""


def vm110(b: Banco):
    """Un file in uso durante la copia file per file non lascia il mod in parte vecchio e in parte nuovo (#6896)."""
    finto = b.t / "in_uso.py"
    finto.write_text(FILE_IN_USO, encoding="utf-8")
    r = subprocess.run([sys.executable, str(finto), str(b.script), str(b.t / "in-uso")], capture_output=True, text=True, env=b.env, timeout=60)
    if r.returncode != 0:
        return f"lo scambio di prova non gira: {(r.stderr or r.stdout)[-300:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    prima = {n: "prima" for n in ("a.js", "c.js", "main.js", "VERSIONE")}
    for caso in ("fisso", "breve"):
        if d[caso]["mod"] != prima or d[caso]["errore"] != "in uso: c.js":
            return f"con c.js in uso ({caso}) il mod non torna quello di prima: {d[caso]}"
    if d["ritorno"]["mod"] != dict(prima, **{"a.js": "nuovo"}):
        return f"un file che non torna ferma anche gli altri: {d['ritorno']}"
    if "in parte nuovo (a.js)" not in d["ritorno"]["errore"] or "in uso: c.js" not in d["ritorno"]["errore"]:
        return f"l'errore non dice quale file è rimasto nuovo: {d['ritorno']['errore']}"
    return None


def vm111(b: Banco):
    """Il mod non si scambia sotto un lavoro cominciato durante il suo controllo, che dura fino a due minuti (#7080)."""
    b.lancia("controlla")
    nuova_versione(b, "due")
    prima = b.versione()
    rc, out = b.lancia("controlla", VM_LAVORO="1", VOLTA_ATTESA_OCCUPATO="0.5")
    s = b.stato()
    if rc != 0 or "RIMANDATO" not in out or s.get("esito") != "rimandato" or s.get("lavori") != ["congedo"] or b.versione() != prima:
        return f"un congedo cominciato durante il controllo del mod non ferma lo scambio: rc {rc}, {out}, {s}"
    if (b.app / "volta-mod/nuovo").exists() or (b.cache / "mod.lucchetto").exists():
        return "il giro rimandato lascia la copia di lavoro o il lucchetto"
    # installa --da: lo stesso, prima di cominciare e subito prima dello scambio
    n = b.controlli()
    occupa(b, ["sposto"])
    rc, out = b.lancia("installa", "--da", str(b.repo / "arturo"), VOLTA_ATTESA_OCCUPATO="0.5")
    if rc != 1 or "sta lavorando (sposto)" not in out or b.versione() != prima or b.controlli() != n:
        return f"installa --da non aspetta uno Sposta in corso: rc {rc}, {out}"
    occupa(b, [])
    rc, out = b.lancia("installa", "--da", str(b.repo / "arturo"), VM_LAVORO="1", VOLTA_ATTESA_OCCUPATO="0.5")
    if rc != 1 or "sta lavorando (congedo)" not in out or b.versione() != prima or (b.cache / "mod.lucchetto").exists():
        return f"installa --da scambia il mod sotto un congedo appena cominciato: rc {rc}, {out}"
    occupa(b, [])
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"a lavoro finito il mod non si installa: rc {rc}, {out}"
    return None


TIENE_LUCCHETTO = r"""import importlib.util, os, sys, time
spec = importlib.util.spec_from_file_location("volta_mod_112", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
l = m.lucchetto()
os.utime(str(l), (time.time() - 3600,) * 2)  # il Mac si è svegliato dopo un'ora: il giro sospeso non ha ancora rinnovato
print("preso", flush=True)
sys.stdin.readline()
l.rmdir()
time.sleep(1)
print("resta" if l.exists() else "via", flush=True)
"""


def vm112(b: Banco):
    """Il lucchetto di un giro sospeso dal sonno non passa a un secondo giro (#6899)."""
    finto = b.t / "tiene.py"
    finto.write_text(TIENE_LUCCHETTO, encoding="utf-8")
    p = subprocess.Popen([sys.executable, str(finto), str(b.script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=b.env)
    try:
        if p.stdout.readline().strip() != "preso":
            return "il primo giro non prende il lucchetto"
        rc, out = b.lancia("controlla")
        if rc != 0 or "OCCUPATO" not in out or b.mod().exists():
            return f"un secondo giro parte accanto a uno vivo appena svegliato: rc {rc}, {out}"
        fine, _ = p.communicate("\n", timeout=30)
    finally:
        p.kill()
        p.wait()
    if fine.strip() != "via":
        return f"a giro finito il lucchetto resta: {fine}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out:
        return f"dopo il primo giro il secondo non parte: rc {rc}, {out}"
    return None


def vm113(b: Banco):
    """La cartella della cache è della sola persona, anche dove era nata aperta (#6899)."""
    if os.name == "nt":
        return None  # i permessi POSIX su Windows non ci sono
    cartelle = (b.cache, b.cache.with_name("volta-handoff"))  # la seconda tiene gli handoff (#7830)
    if any(d.exists() for d in cartelle):
        return "il banco crea già la cartella della cache: il caso non prova la nascita"
    for quando in ("nata adesso", "nata aperta"):
        b.lancia("controlla")
        for d in cartelle:
            if not d.is_dir() or d.stat().st_mode & 0o777 != 0o700:
                return f"la cartella {d.name}, {quando}, è {d.stat().st_mode & 0o777 if d.is_dir() else 0:o}"
            d.chmod(0o755)
    return None


def vm114(b: Banco):
    """Il lucchetto dei programmi si rinnova come quello del mod (#7830): un giro sospeso dal sonno del Mac non passa a
    un secondo giro, né all'agente del core, né a chi vuole ricaricarlo."""
    env = notte(programmi_banco(b))
    finto = b.t / "tiene.py"
    # senza il rinnovo di chi lo tiene, un lucchetto di due ore è scaduto davvero
    finto.write_text(TIENE_LUCCHETTO.replace("m.lucchetto()", 'm.lucchetto("programmi", 3600)').replace("- 3600", "- 7200"), encoding="utf-8")
    corto = dict(env, VOLTA_CORE_ATTESA="0")
    chiede = ("import importlib.util, sys\ns = importlib.util.spec_from_file_location('vm', sys.argv[1])\n"
              "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n%s\n")
    # ogni volta il lucchetto torna vecchio subito prima: come al risveglio, prima del rinnovo
    prove = {"il giro": "print(m.programmi(True))", "l'agente del core": "print(m.cmd_core_aggiorna())",
             "il ricarico dell'agente": "m.subprocess = None\nm.agente_core_aggiorna('/x/volta_mod.py')"}
    casa = b.t / "casa-114"
    (casa / "Library" / "LaunchAgents").mkdir(parents=True)
    for chi, codice in prove.items():
        p = subprocess.Popen([sys.executable, str(finto), str(b.script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=b.env)
        try:
            if p.stdout.readline().strip() != "preso":
                return "il primo giro non prende il lucchetto"
            extra = dict(b.env, **dict(corto, HOME=str(casa), VOLTA_SANDBOX="0", VOLTA_AIUTANTE=str(b.t / "nessuno.app"))) if "ricarico" in chi else dict(b.env, **corto)
            r = subprocess.run([sys.executable, "-c", chiede % codice, str(b.script)], env=extra, capture_output=True, text=True, timeout=60)
            fermo = r.returncode == 0 and ("ricarico" in chi or "occupato" in r.stdout.lower())
            if not fermo or any(x.startswith("update") for x in righe(b.t / "hc.log")):
                return f"{chi} parte accanto a un giro dei programmi vivo: {(r.stdout + r.stderr).strip()[-200:]}"
            fine, _ = p.communicate("\n", timeout=30)
        finally:
            p.kill()
            p.wait()
        if fine.strip() != "via":
            return f"a giro finito il lucchetto dei programmi resta: {fine}"
    l = b.cache / "programmi.lucchetto"
    l.mkdir()
    os.utime(str(l), (time.time() - 7200,) * 2)  # rimasto da un giro morto: si toglie, e il giro parte
    r = subprocess.run([sys.executable, "-c", chiede % prove["il giro"], str(b.script)], env=dict(b.env, **corto), capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or "occupato" in r.stdout or l.exists():
        return f"il lucchetto di un giro morto ferma i programmi: {(r.stdout + r.stderr).strip()[-200:]}"
    return None


# Ogni passo secondario di volta_mod.py solleva; il resto dello script è quello vero.
PASSI_ROTTI = r"""import importlib.util, sys
spec = importlib.util.spec_from_file_location("volta_mod_125", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
def rompi(nome):
    def rotto(*a):
        raise KeyError(nome)
    setattr(m, nome, rotto)
for nome in sys.argv[2].split(","):
    rompi(nome)
sys.exit(m.main(sys.argv[3:]))
"""
PASSI_DEL_GIRO = {"ruota_log": "log", "passo_linea": "linea", "agente_aggiorna": "agente", "ripara_mod": "riparazione",
                  "passo_immagini": "immagini", "passo_genera": "generatore", "telemetria": "telemetria",
                  "leggibilita": "leggibilità", "comando_volta": "comando", "tasti": "tasti", "passo_aiutante": "aiutante"}


def vm125(b: Banco):
    """Un passo secondario che si rompe non ferma il giro (#7028): lo dicono l'uscita e lo stato, e il mod si aggiorna.
    Firma e versione fermano il giro come prima."""
    # un file inatteso vero: il registro dei tasti offerti con un elenco dentro l'elenco
    registro = b.app / "volta-mod" / "tasti-offerti.json"
    registro.parent.mkdir(parents=True)
    registro.write_text('{"tasti": [["cmd-k"]]}', encoding="utf-8")
    rc, out = b.lancia("controlla")
    if rc != 0 or "AGGIORNATO" not in out or "TASTI: non riuscito (TypeError" not in out or not (b.app / "volta_mod.py").is_file():
        return f"un passo rotto ferma l'installazione: rc {rc}, {out[-300:]}"
    if list(b.stato().get("guasti") or {}) != ["tasti"]:
        return f"lo stato non dice il passo rotto: {b.stato()}"
    rc, out = b.lancia("controlla")
    if rc != 0 or "ALLINEATO" not in out or b.stato().get("esito") != "allineato" or "tasti" not in (b.stato().get("guasti") or {}):
        return f"un passo rotto ferma il giro ALLINEATO: rc {rc}, {out[-300:]}, {b.stato()}"
    registro.unlink()
    b.lancia("controlla")
    if "guasti" in b.stato():
        return f"tolto il guasto lo stato lo dice ancora: {b.stato()}"

    def rotti(*args: str) -> tuple:
        r = subprocess.run([sys.executable, "-c", PASSI_ROTTI, str(b.script), ",".join(PASSI_DEL_GIRO), *args],
                           capture_output=True, text=True, encoding="utf-8", env=dict(b.env, PYTHONIOENCODING="utf-8"), timeout=120)
        return r.returncode, (r.stdout + r.stderr).strip()
    # tutti i passi rotti insieme: la versione nuova entra lo stesso, e ognuno sta nello stato
    nuova_versione(b, "due")
    rc, out = rotti("controlla")
    if rc != 0 or "AGGIORNATO" not in out or b.stato().get("esito") != "aggiornato":
        return f"coi passi secondari rotti la versione nuova non entra: rc {rc}, {out[-400:]}"
    if set(b.stato().get("guasti") or {}) != set(PASSI_DEL_GIRO.values()):
        return f"mancano dallo stato: {set(PASSI_DEL_GIRO.values()) ^ set(b.stato().get('guasti') or {})}"
    rc, out = rotti("installa", "--da", str(b.repo / "arturo"))
    if rc != 0 or "INSTALLATO a mano" not in out or not {"immagini", "telemetria", "leggibilità", "comando"} <= set(b.stato().get("guasti") or {}):
        return f"installa --da si ferma su un passo secondario: rc {rc}, {out[-300:]}, {b.stato()}"
    # la firma ferma il giro anche coi passi rotti
    rc, out = rotti("controlla", "--forza")
    prima = b.versione()
    estranea = b.t / "estranea"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "estranea", "-f", str(estranea)], check=True)
    (b.repo / "arturo/mods/arturo/main.js").write_text("// non firmato da noi\n", encoding="utf-8")
    g(b.repo, "add", "-A")
    g(b.repo, "commit", "-q", "-m", "estraneo")
    b.tagga(chiave=estranea)
    rc, out = rotti("controlla")
    if rc != 1 or "COMPROMESSO" not in out or b.stato().get("esito") != "compromesso" or b.versione() != prima:
        return f"una firma estranea non ferma il giro: rc {rc}, {out[-300:]}, {b.versione()}"
    # un carattere che la console non sa scrivere (su Windows è cp1252) non fa cadere print
    strana = b.t / "casa→app"
    strana.mkdir()
    (strana / "arturo.json").write_text("{", encoding="utf-8")
    r = subprocess.run([sys.executable, str(b.script), "controlla"], capture_output=True, timeout=120,
                       env=dict(b.env, HERDR_APP_HOME=str(strana), PYTHONIOENCODING="cp1252"))
    if r.returncode != 1 or b"Traceback" in r.stderr or b"casa\\u2192app" not in r.stdout:
        return f"un carattere fuori da cp1252 fa cadere il giro: rc {r.returncode}, {r.stdout!r}, {r.stderr[-300:]!r}"
    if sys.platform != "darwin":
        return None
    # sul Mac: un LaunchAgent salvato in forma binaria fermava ogni giro prima dello stato
    casa = b.t / "casa-125"
    plist = casa / "Library" / "LaunchAgents" / "org.stellakamikaze.volta.mod.plist"
    plist.parent.mkdir(parents=True)
    plist.write_bytes(b"bplist00\xd1\x01\x02\xff")
    (b.app / "arturo.json").write_text(json.dumps({"base": "/x", "mod_sorgente": b.url()}), encoding="utf-8")
    rc, out = b.lancia("controlla", HOME=str(casa), VOLTA_NO_AGENTE="")
    if "AGENTE: non riuscito (UnicodeDecodeError" not in out or "Traceback" in out or "agente" not in (b.stato().get("guasti") or {}):
        return f"un LaunchAgent in forma binaria ferma il giro: rc {rc}, {out[-300:]}"


def vm126(b: Banco):
    """`specchio` da solo prende il lucchetto di programmi() (#7822): accanto a un giro vivo non scarica e non tocca
    programmi-stato.json, poi funziona e lascia le voci degli altri."""
    env = specchio_banco(b)
    release_beta(b, "0.1.30")
    stato = b.cache / "programmi-stato.json"
    stato.parent.mkdir(parents=True, exist_ok=True)
    stato.write_text('{"core": {"esito": "allineato"}}', encoding="utf-8")
    finto = b.t / "tiene.py"
    finto.write_text(TIENE_LUCCHETTO.replace("m.lucchetto()", 'm.lucchetto("programmi", 3600)').replace("- 3600", "- 0"), encoding="utf-8")
    p = subprocess.Popen([sys.executable, str(finto), str(b.script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=b.env)
    try:
        if p.stdout.readline().strip() != "preso":
            return "il primo giro non prende il lucchetto"
        rc, out = b.lancia("specchio", **dict(env, VOLTA_CORE_ATTESA="0"))
        if rc != 1 or "in corso" not in str(ultimo_json(out).get("motivo")) or righe(b.t / "gh.log") or "specchio" in stato.read_text(encoding="utf-8"):
            return f"specchio lavora accanto a un giro vivo: rc {rc}, {out[-300:]}, {righe(b.t / 'gh.log')}"
        p.communicate("\n", timeout=30)
    finally:
        p.kill()
        p.wait()
    rc, out = b.lancia("specchio", **env)
    d = json.loads(stato.read_text(encoding="utf-8"))
    if rc != 0 or d.get("specchio", {}).get("esito") != "aggiornato" or d.get("core") != {"esito": "allineato"}:
        return f"a giro finito lo specchio non lavora: rc {rc}, {out[-300:]}, {d}"
    if (b.cache / "programmi.lucchetto").exists():
        return "specchio lascia il lucchetto dei programmi"


PROVE = {"VM128": vm128, "VM127": vm127, "VM126": vm126, "VM125": vm125, "VM120": vm120, "VM114": vm114, "VM113": vm113, "VM112": vm112, "VM111": vm111, "VM110": vm110, "VM102": vm102, "VM101": vm101, "VM100": vm100, "VM99": vm99, "VM98": vm98, "VM97": vm97, "VM96": vm96, "VM95": vm95, "VM94": vm94, "VM93": vm93, "VM92": vm92, "VM91": vm91, "VM90": vm90, "VM89": vm89, "VM88": vm88, "VM87": vm87, "VM86": vm86, "VM85": vm85, "VM84": vm84, "VM83": vm83, "VM82": vm82, "VM81": vm81, "VM80": vm80, "VM79": vm79, "VM78": vm78,"VM77": vm77, "VM76": vm76, "VM75": vm75, "VM74": vm74, "VM73": vm73, "VM72": vm72, "VM71": vm71, "VM70": vm70, "VM69": vm69, "VM68": vm68, "VM67": vm67, "VM66": vm66, "VM65": vm65, "VM64": vm64, "VM63": vm63, "VM62": vm62, "VM61": vm61,"VM60": vm60, "VM59": vm59, "VM58": vm58, "VM57": vm57, "VM56": vm56, "VM55": vm55,"VM54": vm54, "VM53": vm53, "VM52": vm52, "VM51": vm51, "VM50": vm50,"VM49": vm49, "VM48": vm48, "VM47": vm47, "VM46": vm46, "VM45": vm45, "VM44": vm44, "VM43": vm43, "VM42": vm42, "VM41": vm41, "VM36": vm36, "VM35": vm35, "VM40": vm40, "VM39": vm39, "VM38": vm38, "VM37": vm37, "VM34": vm34, "VM33": vm33, "VM32": vm32, "VM31": vm31, "VM30": vm30, "VM29": vm29, "VM28": vm28, "VM27": vm27, "VM26": vm26, "VM25": vm25, "VM24": vm24, "VM23": vm23, "VM22": vm22, "VM21": vm21, "VM20": vm20, "VM14": vm14, "VM15": vm15, "VM16": vm16, "VM17": vm17, "VM18": vm18, "VM19": vm19, "VM01": vm01, "VM02": vm02, "VM03": vm03, "VM04": vm04, "VM05": vm05, "VM06": vm06,
         "VM07": vm07, "VM08": vm08, "VM09": vm09, "VM10": vm10, "VM11": vm11, "VM12": vm12, "VM13": vm13}

# (caso che deve uscire rosso, testo dello script, testo rotto)
VELENI = [
    ("VM97", 'if prima.get("rifiutata") == versione["versione"] and not forza:', 'if prima.get("rifiutata") == versione["versione"]:'),
    ("VM97", 'if prima.get("rifiutata_app") == app_ora and time', 'if time'),
    ("VM97", 'if prima.get("rifiutata_app") == app_ora and time', 'if prima.get("rifiutata_app", app_ora) == app_ora and time'),
    ("VM97", '("rifiutata", "rifiutata_il", "rifiutata_app")', '("rifiutata", "rifiutata_il")'),
    ("VM97", '        d["rifiutata_da"] = prima.get("rifiutata_da") or d["controllato"]\n', '        d["rifiutata_da"] = d["controllato"]\n'),
    ("VM97", '    elif prima.get("rifiutata_da") and esito not in ("aggiornato", "allineato", "locale"):\n', '    elif False:\n'),
    ("VM97", '    elif prima.get("rifiutata_da") and esito not in ("aggiornato", "allineato", "locale"):\n', '    elif prima.get("rifiutata_da"):\n'),
    ("VM96", '        segna("errore", motivo=rotta)\n', '        segna("spento")\n'),
    ("VM96", '    if not testo.strip():\n        return ""\n', ''),
    ("VM96", '    if not isinstance(d, dict):\n        return "%s', '    if False:\n        return "%s'),
    ("VM125", '    except Exception as e:  # noqa: BLE001 un passo secondario', '    except OSError as e:  # noqa: BLE001 un passo secondario'),
    ("VM125", '    if GUASTI:\n        d["guasti"] = dict(GUASTI)\n', ''),
    ("VM125", '        for nome in passo("log", ruota_log) or []:', '        for nome in ruota_log():'),
    ("VM125", '    passo("agente", agente_aggiorna)\n', '    agente_aggiorna()\n'),
    ("VM125", '        passo("generatore", passo_genera)\n', '        passo_genera()\n'),
    ("VM125", '            flusso.reconfigure(errors="backslashreplace")', '            pass'),
    ("VM126", '    l = aspetta_programmi()\n    if l is None:\n        print(json', '    l = cache()\n    if l is None:\n        print(json'),
    ("VM120", '        if testo() == prima:\n', '        if True:\n'),
    ("VM120", '        if prima is not None and json.dumps(c) == voci:\n            return c\n', ''),
    ("VM120", '.items() if v and k not in c})', '.items() if v})'),
    ("VM120", '.items() if v and k not in c})', '.items() if k not in c})'),
    ("VM120", '        return 3\n', '        return 1\n'),
    ("VM120", '            c.pop(k, None)\n', '            pass\n'),
    ("VM96", '        if vecchia.read_bytes() == f.read_bytes():\n', '        if False:\n'),
    ("VM96", '        d["config_rotta"] = config_rotta() or None\n', ''),
    ("VM95", 'testo.split("\\n") if r.startswith(INIZI_FIRMA)', 'testo.splitlines() if r.startswith(INIZI_FIRMA)'),
    ("VM93", '    if rc == 0 and (not inizi or inizi[-1] != FIRMA_SSH):\n', '    if rc == 0 and FIRMA_SSH not in testo:\n'),
    ("VM94", 'if (sys.platform == "darwin" or os.name == "nt") and fermo_da() < FERMO_APP:',
     'if sys.platform == "darwin" and fermo_da() < FERMO_APP:'),
    ("VM94", '    if os.name == "nt":\n        # Come volta_davanti.py', '    if False:\n        # Come volta_davanti.py'),
    ("VM94", 'or sessione.value == 0:\n                return 0.0', 'or sessione.value == 0:\n                pass'),
    ("VM94", '        except Exception:  # noqa: BLE001 senza misura', '        except ZeroDivisionError:  # noqa: BLE001 senza misura'),
    ("VM89", '                avvisa_ambiente()\n', ''),
    ("VM89", ' or leggi(segno).get("avvisato") != LINEA_RIPROVA_MS:', ':'),
    ("VM89", '    if os.name == "nt":\n        base = Path(os.environ.get("APPDATA")', '    if False:\n        base = Path(os.environ.get("APPDATA")'),
    ("VM88", '    stessa = noto.get("sorgente", url) == url\n', '    stessa = True\n'),
    ("VM88", '    if n < noto["n"] and noto.get("sorgente", url) != url:', '    if False:'),
    ("VM88", '    noti = [leggi(cache() / TAG_NOTO), leggi(app_home() / "mods" / "arturo" / "VERSIONE")]',
     '    noti = [leggi(app_home() / "mods" / "arturo" / "VERSIONE"), leggi(cache() / TAG_NOTO)]'),
    ("VM88", '("n", "tag", "tag_oggetto", "sorgente", "versione", "commit")', '("n", "tag", "tag_oggetto", "versione", "commit")'),
    ("VM87", '            if leggi(fatto).get("versione") == v or not passo', '            if True or not passo'),
    ("VM87", 'or not passo("contorno", rifai):', 'or not rifai():'),
    ("VM87", '    scrivi(app / "volta-mod" / CONTORNO_FATTO, {"versione": versione.get("versione")})\n', ''),
    ("VM86", '    if agente and os.name != "nt" and not core_acceso():', '    if False:'),
    ("VM84", '    passo("aiutante", passo_aiutante, fonte)\n    passo("linea", passo_linea)\n', '    passo("aiutante", passo_aiutante, fonte)\n'),
    ("VM84", "    # del mod (SPENTO, MANUALE): la linea è di Volta, non del mod (rev-5/12 n.24).\n    passo(\"linea\", passo_linea)\n", "\n"),
    ("VM84", '    if re.search(r"(?m)^\\s*machine_timeout\\s*=", testo):\n        return None', '    if False:\n        return None'),
    ("VM84", "    if m:\n        return testo[:m.start()] + riga", "    if False:\n        return testo[:m.start()] + riga"),
    ("VM84", "<key>HC_RECONNECT_MS</key><string>2000</string></dict>", "</dict>"),
    ("VM92", '        if passo("riparazione", ripara_mod):\n', "        if False:\n"),
    ("VM92", '    if mod.exists() or not (prima / "VERSIONE").exists():\n', '    if not (prima / "VERSIONE").exists():\n'),
    ("VM91", "            if r.stdout.strip() != LINEA_RIPROVA_MS:\n", "            if True:\n"),
    ("VM91", "    except (OSError, ValueError) as e:  # ValueError: un config.toml", "    except OSError as e:  # un config.toml"),
    ("VM91", 'subprocess.run(["launchctl", "setenv", "HC_RECONNECT_MS", LINEA_RIPROVA_MS], capture_output=True, timeout=10)', "None"),
    ("VM91", "                if str(attuale) != LINEA_RIPROVA_MS:\n", "                if True:\n"),
    ("VM91", 'winreg.SetValueEx(k, "HC_RECONNECT_MS", 0, winreg.REG_SZ, LINEA_RIPROVA_MS)', "None"),
    ("VM84", 'base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")\n    return base / "herdr-core"', 'base = Path(os.environ.get("APPDATA") or Path.home() / ".config")\n    return base / "herdr-core"'),
    ("VM79", '            return "%s/%s" % (canale, nome)', '            return "%s/app/%s" % (canale, nome)'),
    ("VM79", '        return "%s/releases/download/v%s/%s" % (canale[:-len(GITHUB_ULTIMA)], versione, nome)',
     '        return "%s/app/%s/%s" % (canale, versione, nome)'),
    ("VM79", 'm = json.loads(scarica_testo(file_canale(canale, "latest.json")))', 'm = json.loads(scarica_testo(canale + "/app/latest.json"))'),
    ("VM79", 'return str(json.loads(scarica_testo(file_canale(canale, "latest.json"))).get("version") or "")',
     'return str(json.loads(scarica_testo(canale + "/app/latest.json")).get("version") or "")'),
    ("VM78", "        if lavori:\n            segna(\"rimandato\"", "        if False:\n            segna(\"rimandato\""),
    ("VM78", " or eta > OCCUPATO_FRESCO:", ":"),
    ("VM78", "    if isinstance(da, (int, float)) and time.time() - da / 1000 > OCCUPATO_MAX:", "    if False:"),
    ("VM78", "        if not lavori or time.time() >= fine:\n            return lavori", "        if True:\n            return lavori"),
    ("VM70", '<string>python3</string><string>%s</string><string>core-aggiorna</string></array>\n', '<string>python3</string><string>%s</string><string>core-aggiorna</string></array>\n<key>AssociatedBundleIdentifiers</key><array><string>org.stellakamikaze.volta-core</string></array>\n'),
    ("VM71", 'perche = firma_buona(bundle, REQUISITO_CORE)', 'perche = firma_buona(bundle)'),
    ("VM71", 'aiutante="Volta Core" if aiutante[0] else "python3: " + aiutante[1])', 'aiutante="Volta Core")'),
    ("VM72", '"l\'aiutante Volta Core non si usa (%s): reinstalla il mod, poi accendilo in Gestione app" % senza_aiutante)', '"accendi Volta Core in Gestione app" + "%.0s" % senza_aiutante)'),
    ("VM76", 'caricato = r.returncode == 0 and "core-aggiorna" in (r.stdout or "")', 'caricato = r.returncode == 0'),
    ("VM128", 'rc, out = lancia_aiutante(exe, ultima) if exe else corri(', 'rc, out = corri('),
    ("VM128", '            d = core(aiutante, agente=True)', '            d = core(agente=True)'),
    ("VM128", '    exe, senza_aiutante = aiutante or (None, "")', '    exe, senza_aiutante = aiutante or aiutante_core()'),
    ("VM128", 'if m and m.group(2) == versione:', 'if m:'),
    ("VM128", '        esito.unlink(missing_ok=True)\n        plist.write_text', '        plist.write_text'),
    ("VM128", '    if not re.fullmatch(r"[0-9]+(\\.[0-9]+)*", versione) or len(versione) > 32:', '    if False:'),
    ("VM128", '        for f in (richiesta, esito, plist):\n            f.unlink(missing_ok=True)\n', '        pass\n'),
    ("VM128", '    finally:\n        corri(fuori, 30)\n', '    finally:\n'),
    ("VM128", '        if rc != 0:\n            return 71, "launchd non carica', '        if False:\n            return 71, "launchd non carica'),
    ("VM128", '"accendi Volta Core in Impostazioni > Privacy e sicurezza > Gestione app" if exe else', '"reinstalla" if exe else'),
    ("VM71", '    if not exe.is_file():\n        return None, "manca %s" % bundle', '    if False:\n        return None, "manca %s" % bundle'),
    ("VM71", 'return (None, perche) if perche else (exe, "")', 'return (exe, "")'),
    ("VM72", 'if rc != 0 and RIFIUTO_GESTIONE in out.lower():', 'if False:'),
    ("VM72", 'return 1 if d.get("esito") in ("errore", "serve Gestione app") else 0', 'return 1 if d.get("esito") == "errore" else 0'),
    ("VM73", '                    if nome == "core" and copre_agente(stato.get("core") or {}, nuovo):\n                        continue\n', ''),
    ("VM73", 'and prima.get("verso") == nuovo.get("verso"))', ')'),
    ("VM73", 'and prima.get("esito") in ("errore", "serve Gestione app")', 'and prima.get("esito") in ("errore", "serve Gestione app", "aggiornato")'),
    ("VM74", '        porta_aiutante(fonte / "volta-core" / AIUTANTE, app_home() / AIUTANTE)', '        pass'),
    ("VM74", '                passo("tasti", tasti, fonte)\n                passo("aiutante", passo_aiutante, fonte)\n', '                passo("tasti", tasti, fonte)\n'),
    ("VM74", '(radice / r).stat().st_mode & 0o111) for r in file_di(radice)}', '0) for r in file_di(radice)}'),
    ("VM75", '    passo("aiutante", passo_aiutante, fonte)\n    passo("linea"', '    passo_aiutante(fonte)\n    passo("linea"'),
    ("VM75", '        shutil.rmtree(tmp, ignore_errors=True)\n        raise\n', '        raise\n'),
    ("VM76", '        if l.is_dir() and not scaduto(l, PROGRAMMI_VECCHIO):\n            return', '        if False:\n            return'),
    ("VM77", '    if in_sandbox() and not core_acceso():\n        return {"esito": "spento"', '    if False:\n        return {"esito": "spento"'),
    ("VM77", '    if hc and in_sandbox() and not core_acceso():', '    if False:'),
    ("VM77", '        s.connect(socket_core())\n        return True', '        return True'),
    ("VM77", '    if os.environ.get("HC_SOCKET"):\n        return os.environ["HC_SOCKET"]', '    if False:\n        return os.environ["HC_SOCKET"]'),
    ("VM65", '    if in_sandbox():\n        if leggi(richiesta_core())', '    if False:\n        if leggi(richiesta_core())'),
    ("VM65", 'if leggi(richiesta_core()).get("verso") != ultima:', 'if True:'),
    ("VM65", '        richiesta_core().unlink(missing_ok=True)\n        return {"esito": "allineato", "versione": gira}', '        return {"esito": "allineato", "versione": gira}'),
    ("VM66", 'if not FASCIA_APP[0] <= ora_locale() < FASCIA_APP[1]:\n        return {"esito": "attesa", "versione": gira', 'if False:\n        return {"esito": "attesa", "versione": gira'),
    ("VM66", 'if (sys.platform == "darwin" or os.name == "nt") and fermo_da() < FERMO_APP:', 'if False:'),
    ("VM66", 'd.update(il=time.time(), libero=not in_sandbox(), da="agente del core",', 'd.update(il=time.time(),'),
    ("VM67", '    richiesta_core().unlink(missing_ok=True)\n    rc, out = corri(hc + ["server", "status"], 30)', '    rc, out = corri(hc + ["server", "status"], 30)'),
    ("VM67", 'if pid and pid_in_sandbox(pid):', 'if False:'),
    ("VM68", '        (Path(prova) / (ETICHETTA_CORE + ".plist")).write_text(plist_core(script), encoding="utf-8")', '        pass'),
    ("VM68", '            (Path(prova) / (ETICHETTA_CORE + ".plist")).unlink(missing_ok=True)', '            pass'),
    ("VM68", '<key>WatchPaths</key><array><string>%s</string></array>', '<key>KeepAlive</key><array><string>%s</string></array>'),
    ("VM69", '        l = lucchetto("programmi", PROGRAMMI_VECCHIO)\n        if l is not None or', '        l = lucchetto("programmi", PROGRAMMI_VECCHIO) or cache() / "programmi.lucchetto"\n        if l is not None:'),
    ("VM62", '    if rc == 0 and tipo.strip() != "tag":\n', '    if False:\n'),
    ("VM62", '    if rc == 0 and (not inizi or inizi[-1] != FIRMA_SSH):\n', '    if False:\n'),
    ("VM62", '        if not dentro or dentro.group(1) != tag:\n', '        if False:\n'),
    ("VM62", '    if n < noto["n"]:\n', '    if False:\n'),
    ("VM62", '    if n == noto["n"] and noto.get("tag_oggetto") and oggetto != noto["tag_oggetto"] and stessa:\n', '    if False:\n'),
    ("VM62", '    if FIRMA_SBAGLIATA.search(out or ""):\n', '    if False:\n'),
    ("VM62", '        return "manca %s: la firma del mod non si può verificare" % FIRMATARI, True\n',
     '        return "", False\n'),
    ("VM61", '"--strict", "-R=" + requisito, str(pacchetto)]', '"--strict", str(pacchetto)]'),
    ("VM61", '    if \'certificate leaf = H"\' not in requisito:\n', '    if False:\n'),
    ("VM61", 'for nome in ("layouts", "themes", "firme"):', 'for nome in ("layouts", "themes"):'),
    ("VM61", 'or Path(__file__).resolve().parent / "firme")', 'or Path.home() / "firme")'),
    ("VM61", '    return "" if rc == 0 else "il pacchetto non è firmato', '    return "" if rc in (0, 3) else "il pacchetto non è firmato'),
    ("VM56", '    for exe in volta_installata():\n        if exe.is_file():\n            return [str(exe)]\n', ''),
    ("VM56", '        if exe.is_file():\n            return [str(exe)]', '        if True:\n            return [str(exe)]'),
    ("VM56", 'return [Path.home() / "Applications" / APP_NUOVA / "Contents" / "MacOS" / "Volta"]', 'return [Path("/Applications") / APP_NUOVA / "Contents" / "MacOS" / "Volta"]'),
    ("VM56", '"Contents" / "MacOS" / "Volta"]', '"Contents" / "MacOS" / "herdr-app"]'),
    ("VM56", '    app = herdr_app()\n    if pacchetto is None or not app:', '    app = argv_di("VOLTA_HERDR_APP", "herdr-app")\n    if pacchetto is None or not app:'),
    ("VM56", '        d["herdr_app"] = herdr_app()\n', ''),
    ("VM53", '    if not url.lower().startswith(GITHUB_HTTPS):\n        return []', '    if False:\n        return []'),
    ("VM53", '    return ["-c", "credential.%s.helper=" % GITHUB_HTTPS.rstrip("/"),\n', '    return ["-c", "credential.%s.username=banco" % GITHUB_HTTPS.rstrip("/"),\n'),
    ("VM53", 'rc, out = git(["ls-remote", "--tags", url, PREFISSO_TAG + "*"], prima=accesso)', 'rc, out = git(["ls-remote", "--tags", url, PREFISSO_TAG + "*"])'),
    ("VM53", '"+refs/tags/%s:refs/tags/%s" % (nome, nome)], cwd=clone, prima=accesso)', '"+refs/tags/%s:refs/tags/%s" % (nome, nome)], cwd=clone)'),
    ("VM53", 'GIT + (prima or []) + args', 'GIT + args + (prima or [])'),
    ("VM53", 'return motivo + " · " + SENZA_GH if manca', 'return motivo if manca'),
    ("VM99", '        os.replace(str(prima), str(mod))  # torna il mod di prima\n', ''),
    ("VM99", '/ 1e9', '/ 1e6'),
    ("VM98", 'and not accesso and SENZA_ACCESSO.search(motivo)', 'and not accesso'),
    ("VM98", r'error: 40[134]\b|', ''),
    ("VM98", r'|repository .*not found"', '"'),
    ("VM53", '    gh = argv_di("VOLTA_GH", "gh")\n    if not gh:\n        return []', '    gh = argv_di("VOLTA_GH", "gh") or ["gh"]\n    if not gh:\n        return []'),
    ("VM53", '% nome], cwd=clone, prima=accesso)', '% nome], cwd=clone)'),
    ("VM54", '    c = scrivi_config(lambda c: c.update(mod_modo="manuale"))', '    c = scrivi_config(lambda c: None)'),
    ("VM54", '(agente(False), c.get(', '(agente(True), c.get('),
    ("VM54", '    if argv[:1] == ["disattiva"]:\n        return cmd_disattiva()\n', ''),
    ("VM54", '        if not accendi:\n            (Path(prova) / (ETICHETTA + ".plist")).unlink(missing_ok=True)\n            (Path(prova) / (ETICHETTA_CORE + ".plist")).unlink(missing_ok=True)\n            return "prova tolta"\n', ''),
    ("VM55", '              ("trova-progetti.md", "trova-progetti.md"))', '              )'),
    ("VM55", '    if radice_di()[1] in ("file", "plugin"):', '    if False:'),
    ("VM55", '        fonte = "clone"\n        r = str(Path.home() / ".claude")\n', '        pass\n'),
    ("VM55", 'r = (casa_claude() / "arturo" / "radice").read_text(encoding="utf-8").strip()', 'r = ""'),
    ("VM55", '"radice").read_text(encoding="utf-8").strip()', '"radice").read_text(encoding="utf-8")'),
    ("VM55", '        r = str(voce_plugin().get("installPath") or "")', '        r = ""'),
    ("VM55", 'return (Path(os.path.expanduser(r)), fonte) if r else (None, "")', 'return (Path(r), fonte) if r else (None, "")'),
    ("VM55", '    fonte = "config"\n    if not r:\n        fonte = "file"', '    fonte = "config"\n    if False:\n        fonte = "file"'),
    ("VM55", "        d[\"arturo\"] = {\"radice\": str(radice) if radice else None, \"fonte\": fonte}", "        pass"),
    ('VM46', 'if not sessioni or not all(s.startswith(PROVA_NOME) for s in sessioni):', 'if not sessioni:'),
    ('VM46', 'if not sessioni or not all(s.startswith(PROVA_NOME) for s in sessioni):', 'if not sessioni or "default.sock" in sessioni:'),
    ('VM46', 'if not sessioni or not all(s.startswith(PROVA_NOME) for s in sessioni):', 'if not all(s.startswith(PROVA_NOME) for s in sessioni):'),
    ('VM46', 'if eta < PROVA_VECCHIA * 3600 or con_claude:', 'if con_claude:'),
    ('VM46', 'if eta < PROVA_VECCHIA * 3600 or con_claude:', 'if eta < PROVA_VECCHIA * 3600:'),
    ('VM46', 'if not opzione or Path(eseguibile).name not in ("herdr-core", "hc"):', 'if not opzione:'),
    ('VM46', 'for p in t["hold"] + [t["pid"]]:', 'for p in [t["pid"]]:'),
    ('VM46', 'stato["prove"] = dict(prove(chiudi=True), il=time.time())', 'stato["prove"] = dict(prove(), il=time.time())'),
    ('VM42', ' < TENUTA_LOCALE * 3600 and not forza:', ' < TENUTA_LOCALE * 3600:'),
    ('VM42', 'rc = cmd_controlla(forza="--forza" in argv)', 'rc = cmd_controlla()'),
    ('VM42', '                passo("tasti", tasti, fonte)\n                passo("aiutante", passo_aiutante, fonte)\n', '                passo("aiutante", passo_aiutante, fonte)\n'),
    ('VM20', 'REGISTRO_PER_COMANDO = ("arturo.volta-chiudi", "arturo.compito", "arturo.volta-aspetta")', 'REGISTRO_PER_COMANDO = ("arturo.compito", "arturo.volta-aspetta")'),
    ('VM20', '"arturo.compito", "arturo.volta-aspetta")', '"arturo.compito")'),
    ('VM20', 'PRENDE = {"arturo.casa": ("tab.new",), "arturo.volta-chiudi": ("tab.close",), ', 'PRENDE = {"arturo.casa": ("tab.new",), '),
    ('VM20', '          "arturo.volta-aspetta": ("agent.next",)}', '          }'),
    ('VM40', '    if prima != testo:\n', '    if True:\n'),
    ('VM40', 'json.dumps(sorted(Path(n).stem for n in nuove)', 'json.dumps(sorted(n for n in nuove)'),
    ('VM40', 'TASTI_SPOSTATI = ("arturo.volta-nuova",)', 'TASTI_SPOSTATI = ()'),
    ('VM41', '        return app / "cache" / "volta"\n', '        return Path.home() / ".cache" / "volta"\n'),
    ('VM41', 'os.path.normcase(os.path.abspath(app)) != os.path.normcase(os.path.abspath(serie))', 'str(app) != str(serie)'),
    ('VM36', '                if chiave not in visti:\n                    mia[tasto] = comando', '                if True:\n                    mia[tasto] = comando'),
    ('VM36', '            elif comando in PRENDE and mia.get(tasto, PRENDE[comando][0]) in PRENDE[comando] and chiave not in visti:', '            elif False:'),
    ('VM36', 'mia.get(tasto, PRENDE[comando][0]) in PRENDE[comando]', 'mia.get(tasto) in PRENDE[comando]'),
    ('VM36', '            if chiave in visti:\n                continue\n            visti.add(chiave)', '            visti.add(chiave)'),
    ('VM36', "    for sezione, voci in serie.items() if miei else ():", "    for sezione, voci in serie.items():"),
    ('VM36', '            if tasto not in miei.get(sezione, {}):', '            if True:'),
    ('VM36', '    if visti != prima:\n        scrivi(registro, {"tasti": sorted(visti)})', '    pass'),
    ('VM36', 'TASTI_AGGIUNTI = (("cmd-k", "arturo.apri"),)', 'TASTI_AGGIUNTI = ()'),
    ('VM23', 'nuove = {f.name: f for f in fonte.glob("*.webp") if f.is_file()}', 'nuove = {f.name: f for f in fonte.rglob("*") if f.is_file()}'),
    ('VM23', 'if d.st_size == s.st_size and int(d.st_mtime) == int(s.st_mtime):\n                continue', 'if False:\n                continue'),
    ('VM23', '        passo("immagini", passo_immagini)\n        passo("generatore"', '        passo("generatore"'),
    ('VM23', '    shutil.copy2(str(origine), str(tmp))', '    shutil.copyfile(str(origine), str(tmp))'),
    ('VM24', 'if d.st_size == s.st_size and int(d.st_mtime) == int(s.st_mtime):', 'if d.st_size == s.st_size:'),
    ('VM24', 'for vecchia in sorted(arrivo.glob("*.webp")):', 'for vecchia in []:'),
    ('VM24', 'for vecchia in sorted(arrivo.glob("*.webp")):', 'for vecchia in sorted(arrivo.glob("*")):'),
    ('VM25', '    if not nuove:\n        return', '    if False:\n        return'),
    ('VM25', '    try:\n        d = immagini()\n    except Exception as e:', '    if True:\n        d = immagini()\n    else:'),
    ('VM25', 'return 1 if passo_immagini()["esito"] == "errore" else 0', 'return 0 if passo_immagini() else 0'),
    ('VM26', '        if riuscito:\n            passo("immagini", passo_immagini)\n', '        if riuscito:\n'),
    ('VM26', '        d["immagini"] = leggi(cache() / "immagini-stato.json")\n', ''),
    ('VM22', '        if clone.exists():\n            togli(clone)\n', '        if clone.exists():\n            shutil.rmtree(clone, ignore_errors=True)\n'),
    ('VM22', '            os.chmod(os.path.dirname(percorso), stat.S_IRWXU)\n', ''),
    ('VM22', '            funzione(percorso)\n        except OSError:\n            pass\n    if sys.version_info', '            pass\n        except OSError:\n            pass\n    if sys.version_info'),
    ('VM21', '            os.killpg(p.pid, signal.SIGKILL)\n', '            p.kill()\n'),
    ('VM21', 'if os.name == "nt" else {"start_new_session": True}\n', 'if os.name == "nt" else {}\n'),
    ('VM21', '        ferma(p)\n        return 124,', '        p.kill()\n        return 124,'),
    ('VM21', '        out, err = p.communicate(timeout=timeout)\n', '        out, err = p.communicate()\n'),
    ('VM21', '        return 124, "git %s non ha risposto in %d s" % (args[0], timeout)\n    return p.returncode', '        return 1, "git %s non ha risposto in %d s" % (args[0], timeout)\n    return p.returncode'),
    ('VM21', '    return p.returncode, (out or "").strip() if p.returncode == 0', '    return p.returncode, (err or "").strip() if p.returncode == 0'),
    ('VM21', 'GIT = [str(x) for x in json.loads(os.environ.get("VOLTA_GIT") or \'["git"]\')] or ["git"]', 'GIT = ["git"]'),
    ('VM20', 'if mia.get(tasto) in TASTI_VECCHI or (mia.get(tasto) in TASTI_SPOSTATI and comando != mia.get(tasto)):','if False:'),
    ('VM20', 'elif tasto not in mia and (comando in TASTI_NUOVI or (tasto, comando) in TASTI_AGGIUNTI):', 'elif (comando in TASTI_NUOVI or (tasto, comando) in TASTI_AGGIUNTI):'),
    ('VM20', 'elif tasto not in mia and (comando in TASTI_NUOVI or (tasto, comando) in TASTI_AGGIUNTI):', 'elif False:'),
    ('VM20', 'if mia.get(tasto) in TASTI_VECCHI or (mia.get(tasto) in TASTI_SPOSTATI and comando != mia.get(tasto)):','if tasto in mia:'),
    ('VM20', 'if mia.get(tasto) in TASTI_VECCHI or (mia.get(tasto) in TASTI_SPOSTATI and comando != mia.get(tasto)):','if str(mia.get(tasto)).startswith("mod.open:arturo-"):'),
    ('VM20', '\n    passo("tasti", tasti, fonte)\n', '\n'),
    ('VM20', '    if quanti:\n        scrivi(f, miei)', '    if True:\n        scrivi(f, miei)'),
    ('VM20', 'TASTI_VECCHI = ("mod.open:arturo-progetti", "mod.open:arturo-chrome", "mod.open:arturo-stato")', 'TASTI_VECCHI = ("mod.open:arturo-chrome", "mod.open:arturo-stato")'),
    ('VM20', 'TASTI_VECCHI = ("mod.open:arturo-progetti", "mod.open:arturo-chrome", "mod.open:arturo-stato")', 'TASTI_VECCHI = ("mod.open:arturo-progetti", "mod.open:arturo-stato")'),
    ('VM20', 'TASTI_VECCHI = ("mod.open:arturo-progetti", "mod.open:arturo-chrome", "mod.open:arturo-stato")', 'TASTI_VECCHI = ("mod.open:arturo-progetti", "mod.open:arturo-chrome")'),
    ('VM20', '"keys.json" if sys.platform == "darwin" else "keys-ctrl.json"', '"keys-ctrl.json" if sys.platform == "darwin" else "keys.json"'),
    ("VM13", 'ssh_di_git() + " -o BatchMode=yes -o ConnectTimeout=15"', '"ssh -o BatchMode=yes -o ConnectTimeout=15"'),
    ("VM01", 'if not isinstance(url, str) or not url:', 'if False:'),
    ("VM02", '_, albero = git(["rev-parse", "HEAD:" + CARTELLA], cwd=clone)', '_, albero = git(["rev-parse", "HEAD"], cwd=clone)'),
    ("VM02", '                     ["-C", str(clone), "sparse-checkout", "set", "--no-cone", "/" + CARTELLA + "/"]):', '                     ):'),
    ("VM03", '        if versione["versione"] == v:', '        if False:'),
    ("VM04", '        os.replace(str(mod), str(prima))\n    except OSError:', '        shutil.rmtree(str(mod))\n    except OSError:'),
    ("VM05", '        if motivo:\n            return False, motivo, rosso', '        if False:\n            return False, motivo, rosso'),
    ("VM05", 'if prima.get("rifiutata") == versione["versione"] and not forza:', 'if False:'),
    ("VM06", '        d["giu_da"] = prima.get("giu_da") or d["controllato"]', '        d["giu_da"] = d["controllato"]'),
    ("VM07", '    if c.get("mod_modo") == "manuale":', '    if False:'),
    ("VM08", '        l.mkdir()\n    except OSError:\n        return None\n    threading', '        l.mkdir(exist_ok=True)\n    except OSError:\n        return None\n    threading'),
    ("VM08", '        if scaduto(l, tetto):\n', '        if False:\n'),
    ("VM112", '    time.sleep(batte() * 1.5)\n', ''),
    ("VM114", '    l = lucchetto("programmi", PROGRAMMI_VECCHIO)\n    if l is None:\n        return {"occupato": True}\n', '    l = cache() / "programmi.lucchetto"\n    try:\n        if l.exists() and time.time() - l.stat().st_mtime > 3600:\n            l.rmdir()\n        l.mkdir()\n    except OSError:\n        return {"occupato": True}\n'),
    ("VM114", '        l = lucchetto("programmi", PROGRAMMI_VECCHIO)\n        if l is not None or', '        l = lucchetto("programmi", 0)\n        if l is not None or'),
    ("VM114", 'if l.is_dir() and not scaduto(l, PROGRAMMI_VECCHIO):', 'if l.is_dir() and time.time() - l.stat().st_mtime <= 3600:'),
    ("VM112", '    threading.Thread(target=rinnova, daemon=True).start()\n', ''),
    ("VM113", 'd.mkdir(mode=0o700, parents=True, exist_ok=True)\n        try:\n            if os.name != "nt" and', 'd.mkdir(parents=True, exist_ok=True)\n        try:\n            if False and'),
    ("VM113", 'if os.name != "nt" and d.stat()', 'if False and d.stat()'),
    ("VM113", 'for d in (l.parent, l.parent.with_name("volta-handoff")):', 'for d in (l.parent,):'),
    ("VM09", '        if rel not in nuovi and "__pycache__" not in rel:', '        if False:'),
    ("VM09", 'for rel in sorted(nuovi, key=lambda r: (r == "VERSIONE", r == "main.js", r)):', 'for rel in sorted(nuovi, key=lambda r: (r == "VERSIONE", r != "main.js", r)):'),
    ("VM10", 'if v.startswith("locale") and time.time() - messo < TENUTA_LOCALE * 3600 and not forza:', 'if False:'),
    ("VM11", '        c["mod_sorgente"] = argv[0]\n', '        c.clear()\n        c["mod_sorgente"] = argv[0]\n'),
    ("VM12", '        if parte:\n            sostituisci(io_nuovo', '        if True:\n            sostituisci(io_nuovo'),
    ("VM14", 'return motivo, not any(x in motivo.lower() for x in NON_GIRATO)', 'return motivo, True'),
    ("VM14", 'return "herdr-app check non parte: %s" % str(e)[:160], False', 'return "herdr-app check non parte: %s" % str(e)[:160], True'),
    ("VM14", ' and time.time() - il < RIPROVA_RIFIUTATA * 3600:', ':'),
    ("VM14", 'if esito != "aggiornato":  # un\'installazione riuscita', 'if True:  # un\'installazione riuscita'),
    ("VM15", '            segna("locale", versione="locale", fino=messo + TENUTA_LOCALE * 3600)\n', ''),
    ("VM15", '            segna("locale", versione="locale", fino=adesso + TENUTA_LOCALE * 3600)\n', '            pass\n'),
    ("VM15", '    if l is None:\n        print("OCCUPATO: un controllo è in corso, riprova fra poco")\n        return 1\n', ''),
    ("VM15", '        segna("errore", motivo="installa --da: %s: %s" % (type(e).__name__, str(e)[:160]))\n', ''),
    ("VM15", '                segna("rifiutato", versione=versione["corta"], motivo=prima.get("motivo") or "", rifiutata_il=il, rifiutata_app=app_ora)\n', ''),
    ("VM16", 'for rel in sorted(nuovi, key=lambda r: (r == "VERSIONE", r == "main.js", r)):', 'for rel in sorted(nuovi, key=lambda r: (r == "main.js", r)):'),
    ("VM16", '            restano = rimetti(prima, mod)\n', '            restano = []\n'),
    ("VM111", '        lavori = occupato()\n        if lavori:\n            raise Occupata(lavori)\n        come', '        come'),
    ("VM111", '        lavori = aspetta_libero()\n        if lavori:\n            raise Occupata(lavori)\n        adesso', '        adesso'),
    ("VM110", '            restano = rimetti(prima, mod)\n', '            un_file_alla_volta(prima, mod)\n            restano = []\n'),
    ("VM110", '                    arrivo.unlink(missing_ok=True)\n                elif', '                    pass\n                elif'),
    ("VM110", 'for ultimo in (False, False, False, False, True):', 'for ultimo in (True,):'),
    ("VM110", '            if restano:\n                raise OSError(', '            if False:\n                raise OSError('),
    ("VM16", '    except Exception as e:  # noqa: BLE001 lo stato deve dire anche il guasto che nessuno aveva previsto\n        segna("errore", motivo="%s: %s" % (type(e).__name__, str(e)[:160]))\n', '    except Exception as e:  # noqa: BLE001\n'),
    ("VM17", '    for rifatto in (False, True):\n', '    for rifatto in (False,):\n'),
    ("VM18", '    try:\n        os.replace(str(tmp), str(arrivo))\n    except OSError:\n        # Windows', '    try:\n        raise OSError("veleno")\n    except OSError:\n        # Windows'),
    ("VM19", '<string>/usr/bin/env</string><string>python3</string><string>%s</string><string>controlla</string>', '<string>/opt/homebrew/opt/python@3.14/bin/python3.14</string><string>%s</string><string>controlla</string>'),
    ("VM12", '_, albero = git(["rev-parse", "HEAD:" + CARTELLA], cwd=clone)', '_, albero = git(["rev-parse", "HEAD"], cwd=clone)'),
    ("VM27", '    return os.environ.get("XPC_SERVICE_NAME") == ETICHETTA or "--sistema" in argv', '    return True'),
    ("VM28", '    if not ultima or not piu_nuova(ultima, gira):', '    if not ultima:'),
    ("VM28", '        if forza or adesso - float(stato.get("giro") or 0) >= OGNI_PROGRAMMI:', '        if True:'),
    ("VM28", '    if s.get("installed_by"):', '    if False:'),
    ("VM29", 'env=dict(os.environ, ARTURO_ATTESA_MAX="0")', 'env=None'),
    ("VM29", '    if prima.get("esito") == "compromesso" and time.time() - float(prima.get("il") or 0) < RIPROVA_RIFIUTATA * 3600:', '    if False:'),
    ("VM30", '    if not FASCIA_APP[0] <= ora < FASCIA_APP[1]:', '    if False:'),
    ("VM30", '    if fermo_da() < FERMO_APP:', '    if False:'),
    ("VM30", '    if not pronta:\n', '    if False:\n'),
    ("VM31", '    if hashlib.sha256(pacco.read_bytes()).hexdigest() != sha.lower():', '    if False:'),
    ("VM85", "        if not (membro.isfile() or membro.isdir()):", "        if False:"),
    ("VM31", '        guasto = pacco_buono(pacco, sha)\n        if guasto:\n            return {"esito": "errore", "motivo": guasto}', '        guasto = ""'),
    ("VM52", '    if hashlib.sha256(pacco.read_bytes()).hexdigest() != sha.lower():', '    if False:'),
    ("VM52", '        if guasto:\n            return {"esito": "errore", "verso": versione, "motivo": guasto}', '        if False:\n            pass'),
    ("VM52", '        if nome.startswith(("/", "..")) or "/../" in nome or nome.endswith("/.."):', '        if False:'),
    ("VM52", '    if not any(nome in (APP_NUOVA + "/Contents/MacOS/Volta", "./" + APP_NUOVA + "/Contents/MacOS/Volta") for nome in nomi):', '    if False:'),
    ("VM52", '    if not isinstance(repo, str) or not repo.strip():', '    if not repo:'),
    ("VM52", '    if d.get("esito") == "spento":\n        stato.pop("specchio", None)\n    else:', '    if False:\n        pass\n    else:'),
    ("VM52", '    if not gh:\n        return {"esito": "errore", "motivo": SENZA_GH}', '    if False:\n        return {"esito": "errore", "motivo": SENZA_GH}'),
    ("VM52", 'if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+-]*", versione) or', 'if not versione or'),
    ("VM52", '        if d.get("esito") != "spento":\n            scrivi(programmi_file(), stato)', '        if False:\n            pass'),
    ("VM51", 'if qui_versione == versione and str(qui_voce.get("sha256") or "") == sha and (arrivo / SPECCHIO_PACCO).is_file():', 'if False:'),
    ("VM51", 'if qui_versione == versione and str(qui_voce.get("sha256") or "") == sha and (arrivo / SPECCHIO_PACCO).is_file():', 'if qui_versione == versione and str(qui_voce.get("sha256") or "") == sha:'),
    ("VM51", '        if qui_versione and piu_nuova(qui_versione, versione):', '        if False:'),
    ("VM51", '            if vecchia.is_dir() and vecchia.name not in (versione, qui_versione):', '            if False:'),
    ("VM51", '            if vecchia.is_dir() and vecchia.name not in (versione, qui_versione):', '            if vecchia.is_dir() and vecchia.name != versione:'),
    ("VM51", "        passo_specchio(stato)  # prima dell'app", "        pass  # prima dell'app"),
    ("VM51", 'if k in ("core", "plugin", "copia", "specchio", "app", "prove")}', 'if k in ("core", "plugin", "copia", "app", "prove")}'),
    ("VM51", '            os.replace(str(lavoro / "changelog.md"), str(arrivo / "changelog.md"))', '            pass'),
    ("VM51", '"url": (arrivo / SPECCHIO_PACCO).resolve().as_uri(), "sha256": sha}}})', '"url": str(arrivo / SPECCHIO_PACCO), "sha256": sha}}})'),
    ("VM31", '        if motivo:\n            return {"esito": "errore", "motivo": motivo}', '        if False:\n            return {"esito": "errore", "motivo": motivo}'),
    ("VM31", '    if nuovo.exists():\n', '    if False:\n'),
    ("VM31", '    if not canale:\n        return {"esito": "attesa", "motivo": "arturo.json non ha app_canale', '    if False:\n        return {"esito": "attesa", "motivo": "arturo.json non ha app_canale'),
    ("VM31", '            os.replace(str(tmp), str(collegamento))', '            pass'),
    ("VM32", '    if not argv:\n        return {"esito": "spento"}', '    if False:\n        return {"esito": "spento"}'),
    ("VM33", '        passo("generatore", passo_genera)\n        passo("telemetria"', '        passo("telemetria"'),
    ("VM33", '            d = {"esito": "lanciato", "pid": p.pid, "argv": argv}', '            p.wait()\n            d = {"esito": "lanciato", "pid": p.pid, "argv": argv}'),
    ("VM33", 'argv = [os.path.expanduser(x) for x in argv]', 'argv = list(argv)'),
    ("VM33", 'if os.name == "nt" else {"start_new_session": True})', 'if os.name == "nt" else {})'),
    ("VM34", '        except OSError as e:\n            d = {"esito": "errore", "motivo"', '        except ValueError as e:\n            d = {"esito": "errore", "motivo"'),
    ("VM34", '    if not isinstance(argv, list) or not all(isinstance(x, str) and x for x in argv):', '    if not argv:'),
    ("VM37", '    rc, out = git(["merge", "--ff-only", "--quiet", "@{upstream}"], cwd=radice, timeout=60)', '    rc, out = 0, ""'),
    ("VM37", '("copia", copia_arturo)):', '):'),
    ("VM37", '"status", "--porcelain", "--untracked-files=no"]', '"status", "--porcelain"]'),
    ("VM37", 'if k in ("core", "plugin", "copia", "specchio", "app", "prove")}', 'if k in ("core", "plugin", "specchio", "app", "prove")}'),
    ("VM38", '        return "%d file modificati" % len(righe_) if righe_ else ""', '        return ""'),
    ("VM38", '    if suoi:\n', '    if False:\n'),
    ("VM38", '    if rc_r != 0 or rc_u != 0 or not remoto or not unione or remoto == ".":', '    if False:'),
    ("VM38", '    if rc != 0 or not ramo:\n        return {"esito": "ferma", "motivo": "HEAD staccato"}', '    if False:\n        return {"esito": "ferma", "motivo": "HEAD staccato"}'),
    ("VM39", '    if radice.resolve() == (Path.home() / ".claude").resolve():', '    if False:'),
    ("VM39", '    if rc != 0 or Path(cima).resolve() != radice.resolve():', '    if rc != 0:'),
    ("VM39", 'r = str(bin_.parent.parent) if bin_ and bin_.name == "arturo" and bin_.parent.name == "bin" else ""', 'r = ""'),
    ("VM39", 'OGNI_PROGRAMMI = 50 * 60', 'OGNI_PROGRAMMI = 6 * 3600'),
    ("VM39", 'OGNI_PROGRAMMI = 50 * 60', 'OGNI_PROGRAMMI = 0'),
    ("VM49", '    if os.environ.get("VOLTA_SANDBOX") and in_protetta(radice):', '    if False:'),
    ("VM19", '<key>ProgramArguments</key><array><string>/usr/bin/sandbox-exec</string><string>-p</string><string>%s</string><string>/usr/bin/env</string>', '<key>ProgramArguments</key><array><string>/usr/bin/nice</string><string>-p</string><string>%s</string><string>/usr/bin/env</string>'),
    ("VM102", '        passo("leggibilità", leggibilita)\n        passo("comando", comando_volta)\n        installato', '        passo("comando", comando_volta)\n        installato'),
    ("VM102", '            passo("leggibilità", leggibilita)\n            passo(', '            passo('),
    ("VM102", '    if segno.exists():\n        return False\n', ''),
    ("VM102", 'for k, v in LEGGIBILI.items() if k not in dati}', 'for k, v in LEGGIBILI.items()}'),
    ("VM102", '    if dati is None:\n        return False\n    nuove', '    dati = dati or {}\n    nuove'),
    ("VM47", '        passo("generatore", passo_genera)\n        passo("telemetria", telemetria)\n', '        passo("generatore", passo_genera)\n'),
    ("VM47", '            passo("immagini", passo_immagini)\n            passo("telemetria", telemetria)\n', '            passo("immagini", passo_immagini)\n'),
    ("VM47", '    if dati is None or "telemetry" in dati:', '    if dati is None:'),
    ("VM47", 'testo = f.read_text(encoding="utf-8") if f.exists() else "{}"', 'testo = f.read_text(encoding="utf-8")'),
    ("VM47", '    except (OSError, ValueError):\n        return None\n    return dati if', '    except OSError:\n        return None\n    except ValueError:\n        dati = {}\n    return dati if'),
    ("VM57", '            shutil.copyfile(str(f), str(vecchio_log(f, 1)))', '            os.replace(str(f), str(vecchio_log(f, 1)))'),
    ("VM57", '            vecchio_log(f, LOG_TENUTI).unlink(missing_ok=True)\n            for n in range(LOG_TENUTI - 1, 0, -1):',
     '            for n in range(LOG_TENUTI, 0, -1):'),
    ("VM57", '            if not f.is_file() or f.stat().st_size <= massimo:', '            if not f.is_file():'),
    ("VM57", '        for nome in passo("log", ruota_log) or []:\n            print', '        for nome in []:\n            print'),
    ("VM58", '    for schema, al_posto in SEGRETI:\n        testo = re.sub(schema, al_posto, testo)', '    pass'),
    ("VM58", '            testo = re.sub(re.escape(c) + r"(?![\\w-])", "~", testo)', '            pass'),
    ("VM100", 'pulisci_testo(nomi.file(nome, testo))', 'pulisci_testo(testo)'),
    ("VM100", '    nomi.impara(leggi(cache() / "sessioni.json"))\n', ''),
    ("VM100", '            nomi.impara(d)\n', ''),
    ("VM100", '        if campo == "progetto":\n            return self.una("progetto", d)\n', ''),
    ("VM100", '            if " " in c and c in t:', '            if False:'),
    ("VM100", '(?:[A-Za-z]-)?-(?:Users|home|private|Volumes)-', 'MAI-'),
    ("VM100", 'lambda m: m[1] + self.via(m[2]), t)', 'lambda m: m[0], t)'),
    ("VM100", '        for tipo, schema in self.schemi.items():', '        for tipo, schema in ():'),
    ("VM100", r'\b(non rispondono|machines): ', r'\b(MAI): '),
    ("VM100", '"<rete>.ts.net", t)', 'lambda m: m[0], t)'),
    ("VM100", 'm[1] + self.macchina(m[2]), t)', 'm[0], t)'),
    ("VM100", 'if ".." not in p.split("/") and (p in VIE_ESATTE', 'if False and (p in VIE_ESATTE'),
    ("VM101", 'coda_di(f, f.stat().st_size).splitlines()', 'coda_di(f, 4 * DIAGNOSI_CODA).splitlines()'),
    ("VM101", 'DIAGNOSI_PARZIALI if esito == "parziale" else DIAGNOSI_UGUALI', 'DIAGNOSI_UGUALI'),
    ("VM101", '        tenute.update(dove[-tetto:])', '        tenute.update(dove[:tetto])'),
    ("VM58", ', r"\\1<utente>", testo)', ', r"\\1<utente>", "") or testo'),
    ("VM58", '            if liv in ("avviso", "errore"):', '            if True:'),
    ("VM58", '        metti("log/" + nome, coda_di(f))', '        pass'),
    ("VM59", '            if SEGNO_COMANDO not in prima:', '            if False:'),
    ("VM59", '        tmp.chmod(0o755)', '        pass'),
    ("VM59", 'exec "$(dirname "$0")/herdr-app" "$@"', 'exit 0'),
    ("VM59", '        passo("comando", comando_volta)\n        installato', '        installato'),
    ("VM63", "    subprocess.Popen = _SenzaFinestra\n", "\n"),
    ("VM63", '            kw["creationflags"] = flag | subprocess.CREATE_NO_WINDOW', '            kw["creationflags"] = flag'),
    ("VM63", '(kw.get("creationflags") or 0) & ~subprocess.DETACHED_PROCESS', '(kw.get("creationflags") or 0)'),
    ("VM63", 'staccato = ({"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)', 'staccato = ({"creationflags": getattr(subprocess, "DETACHED_PROCESS", 0)'),
]

# Veleni che rompono solo il comportamento su Windows: fuori da Windows il caso non lo può vedere, e
# --avvelena li salta con una riga SALTATO invece di contarli come buchi (#6846).
SOLO_WINDOWS = {
    "    subprocess.Popen = _SenzaFinestra\n",
    '            kw["creationflags"] = flag | subprocess.CREATE_NO_WINDOW',
    '(kw.get("creationflags") or 0) & ~subprocess.DETACHED_PROCESS',
}

# Il contrario: veleni sul ramo dei soli Mac e Linux (os.name != "nt"), che su Windows non gira mai. Lì
# --avvelena li salta con una riga SALTATO (rev-5/12 n.27).
FUORI_WINDOWS = {
    'base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")\n    return base / "herdr-core"',
    '    if agente and os.name != "nt" and not core_acceso():',
}

# I veleni sui file JS del mod (21/11/2026): (caso, file, testo da rompere, testo rotto). Il caso legge il mod
# da MOD_JS, che --avvelena punta a una copia rotta.
VELENI_JS = [
    ("VM63", "volta_sposta.py", "0x01000000 | 0x08000000 | 0x00000200", "0x01000000 | 0x00000008 | 0x00000200"),
    ("VM63", "volta_sonda.py", "creationflags=0x08000000 | 0x00000200, **nulla", "creationflags=0x00000008 | 0x00000200, **nulla"),
    ("VM83", "aperture.js", '  try {\n    v = await guardaAggancio(s, argv, indirizzo, riavviata);\n  } catch (e) {\n    v = { errore: `La sessione non si riapre: ${String(e?.message ?? e).slice(0, 160)}.` };\n  }',
     '  v = await guardaAggancio(s, argv, indirizzo, riavviata);'),
    ("VM82", "congedo.js", 'if (this.autoLavora || !this.dati || !this.schede) return;', 'if (this.autoLavora || !this.dati) return;'),
    ("VM81", "terminali.js", '  const { visti, terminali, tolti, occupate, stati } = f ?? leggiFoto();', '  const { visti, terminali, tolti, occupate, stati } = leggiFoto();'),
    ("VM81", "terminali.js", '!occupataDaAltra(x, s, occupate) &&\n    !(tolti', '!occupataDaAltra(x, s) &&\n    !(tolti'),
    ("VM81", "terminali.js", '  setShared("arturo.volta.tolti", { ...tieni, [indirizzo]: ora });\n  scordaFoto();', '  setShared("arturo.volta.tolti", { ...tieni, [indirizzo]: ora });'),
    ("VM81", "terminali.js", '  try { return fn(); } finally { foto = null; }', '  return fn();'),
    ("VM81", "volta.js", 'conFoto(() => this.ordinaAgentiOra())', 'this.ordinaAgentiOra()'),
    ("VM80", "volta.js", 'await writeTextFile(file, JSON.stringify(d), prima ?? null);', 'await writeTextFile(file, JSON.stringify(d));'),
    ("VM80", "volta.js", '    const file = `${this.cartella}/occupato.json`;', '    this.occupato = d;\n    const file = `${this.cartella}/occupato.json`;'),
    ("VM80", "volta.js", 'if (errore !== this.occupatoErrore) registra(', 'registra('),
    ("VM78", "tetti.js", 'return v && typeof v === "object" ? Object.keys(v).length > 0 : Boolean(v);', 'return Boolean(v);'),
    ("VM78", "tetti.js", '(prima?.lavori.length ? prima.da : ora)', 'ora'),
    ("VM78", "tetti.js", '(!lavori.length || ora - prima.scritto < OCCUPATO_RISCRIVI_MS)', '(ora - prima.scritto < OCCUPATO_RISCRIVI_MS)'),
    ("VM64", "volta.js", '        registra("giro exec", { ms: t1 - t0, livello: "debug" });\n', ''),
    ("VM64", "volta.js", '        registra("giro lettura", { ms: Date.now() - t1, livello: "debug" });', '        registra("giro lettura", { ms: Date.now() - t0, livello: "debug" });'),
    ("VM48", "volta.js", '      registra("giro appeso", { ms: sveglio, livello: "avviso" });\n      this.inCorso = false;', '      registra("giro appeso", { ms: sveglio, livello: "avviso" });'),
    ("VM48", "volta.js", 'if (this.inCorso && sveglio > 2 * tettoDi("volta")) {', 'if (this.inCorso && sveglio > 1 * tettoDi("volta")) {'),
    ("VM60", "tetti.js", 'ora - prima > passo + SONNO_MS ? ora - prima - passo : 0);', 'ora - prima > passo + SONNO_MS ? 0 : 0);'),
    ("VM60", "tetti.js", 'export const SONNO_MS = 10000;', 'export const SONNO_MS = 30000;'),
    ("VM60", "tetti.js", '(s.fine > da ? n + s.ms : n), 0);', '(s.fine > da ? n : n), 0);'),
    ("VM60", "tetti.js", '(s.fine > da ? n + s.ms : n), 0);', '(s.fine >= 0 ? n + s.ms : n), 0);'),
    ("VM60", "tetti.js", 'const sveglia = (da) => (typeof da === "number" ? ora - dormitiDa(da, sonni) : ora);', 'const sveglia = (da) => ora;'),
    ("VM60", "volta.js", '- dormitiDa(this.inCorsoDa ?? 0, this.sonni);', ';'),
    ("VM60", "volta.js", '    this.battitoUltimo = ora;\n', ''),
    ("VM60", "volta.js", '    this.sonni = [...(this.sonni ?? []).slice(-49), { fine: ora, ms }];\n', ''),
    ("VM60", "volta.js", '    registra("sonno", { ms });\n', ''),
    ("VM60", "volta.js", '    this.battito();\n    this.sciogliAppese();', '    this.sciogliAppese();'),
    ("VM60", "volta.js", 'liberaAppese(this, TETTI_ATTESE(), Date.now(), this.sonni);', 'liberaAppese(this, TETTI_ATTESE(), Date.now());'),
    ("VM60", "volta.js", 'registra("giro appeso", { ms: sveglio, livello: "avviso" });', 'registra("giro appeso", { ms: sveglio });'),
    ("VM60", "volta.js", 'errore: [a.attesa, a.chiave].filter(Boolean).join(" "), livello: "avviso" });', 'errore: [a.attesa, a.chiave].filter(Boolean).join(" ") });'),
    ("VM60", "volta.js", '{ ...a, errore: [a.attesa, a.chiave].filter(Boolean).join(" "), ', '{ ...a, '),
]

# I veleni su main.c dell'aiutante (#7847): il caso compila il file che MAIN_C indica.
VELENI_C = [
    ("VM127", '  if (firma != errSecSuccess) {', '  if (0) {'),
    ("VM127", 'SecCodeCheckValidity(codice, kSecCSDefaultFlags, requisito)', 'SecCodeCheckValidity(codice, kSecCSDefaultFlags, NULL)'),
    ("VM127", '  if (!versione_buona(testo)) {', '  if (0 && !versione_buona(testo)) {'),
    ("VM127", '  if (n == 0 || n > VERSIONE_MAX) return 0;', '  if (n == 0) return 0;'),
    ("VM127", '    else if (*v == \'.\' && cifra) cifra = 0;', '    else if (*v == \'.\') cifra = 0;'),
    ("VM127", '  if (memchr(testo, \'\\0\', (size_t)n)) {', '  if (0) {'),
    ("VM127", '  if (eta > RICHIESTA_VECCHIA_S || eta < -RICHIESTA_VECCHIA_S) {', '  if (0 && eta) {'),
    ("VM127", 'O_RDONLY | O_NOFOLLOW | O_NONBLOCK', 'O_RDONLY | O_NONBLOCK'),
    ("VM127", '  unlinkat(cache, RICHIESTA, 0);\n', ''),
    ("VM127", 'O_DIRECTORY | O_NOFOLLOW_ANY', 'O_DIRECTORY'),
    ("VM127", '"--json", NULL};', 'NULL};'),
    ("VM127", '&come, argv, ambiente);', '&come, argv, (ambiente[0] ? *_NSGetEnviron() : ambiente));'),
    ("VM127", '    if (giri >= VOLTA_TETTO_S * 10L) {', '    if (giri >= 30 * 10L) {'),
    ("VM127", 'identifier \\"dev.herdr.core\\" and anchor apple generic', '!identifier \\"dev.herdr.core\\" or anchor apple generic'),
]


def gira(script: Path, casi: list) -> dict:
    """{caso: motivo del rosso, o None}. Un caso che qui non può girare finisce in SALTATI col motivo."""
    esiti = {}
    for nome in casi:
        t = Path(tempfile.mkdtemp(prefix="vm-"))
        inizio = time.time()
        try:
            esiti[nome] = PROVE[nome](Banco(t, script))
        except Salto as e:
            esiti[nome], SALTATI[nome] = None, str(e)
        except Exception as e:  # noqa: BLE001 un caso che scoppia è rosso, col motivo
            esiti[nome] = "eccezione: %s" % e
        finally:
            shutil.rmtree(t, ignore_errors=True)
        if esiti[nome]:
            # La durata dice se il rosso viene da una macchina lenta (VM21 e VM33 hanno limiti di secondi).
            esiti[nome] += " (caso durato %.1f s)" % (time.time() - inizio)
    return esiti


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la console è cp1252, e un "→" in un motivo fermava il banco
        flusso.reconfigure(encoding="utf-8", errors="replace")
    motivo = senza_node()
    if motivo:
        print("ROSSO: " + motivo)
        print(f"volta-mod: 0/{len(CASI)} casi verdi · rossi: node")
        return 1
    solo = None
    if "--solo" in sys.argv:
        solo = (sys.argv + [""])[sys.argv.index("--solo") + 1].split(",")
        ignoti = [n for n in solo if n not in CASI]
        if ignoti or "--parte" in sys.argv:
            print("ROSSO: --solo vuole i nomi dei casi, per esempio VM41,VM110, e non va con --parte" + (f": non conosco {', '.join(ignoti)}" if ignoti else ""))
            return 2
    if "--avvelena" in sys.argv:
        veleni, veleni_js, veleni_c = ([v for v in elenco if not solo or v[0] in solo] for elenco in (VELENI, VELENI_JS, VELENI_C))
        if not veleni and not veleni_js and not veleni_c:
            print(f"ROSSO: nessun veleno per {', '.join(solo)}")
            return 1
        testo = SCRIPT.read_text(encoding="utf-8")
        buchi = saltati = 0
        for caso, vecchio, nuovo in veleni:
            if testo.count(vecchio) != 1:
                print(f"VELENO {caso} NON ATTACCA: il testo da rompere c'è {testo.count(vecchio)} volte: {vecchio[:60]}")
                buchi += 1
                continue
            if vecchio in SOLO_WINDOWS and os.name != "nt":
                print(f"VELENO {caso} SALTATO fuori da Windows: {vecchio.strip()[:60]}")
                saltati += 1
                continue
            if vecchio in FUORI_WINDOWS and os.name == "nt":
                print(f"VELENO {caso} SALTATO su Windows: {vecchio.strip()[:60]}")
                saltati += 1
                continue
            t = Path(tempfile.mkdtemp(prefix="vm-veleno-"))
            rotto = t / "volta_mod.py"
            rotto.write_text(testo.replace(vecchio, nuovo), encoding="utf-8")
            motivo = gira(rotto, [caso])[caso]
            shutil.rmtree(t, ignore_errors=True)
            if motivo:
                print(f"VELENO {caso} ROSSO: {motivo[:120]}")
            elif caso in SALTATI or caso in A_META:
                print(f"VELENO {caso} SALTATO: {SALTATI.get(caso, NIENTE_GPG)}: {vecchio.strip()[:60]}")
                saltati += 1
            else:
                print(f"VELENO {caso} VERDE: il caso non vede la rottura: {vecchio[:60]}")
                buchi += 1
        global MOD_JS
        vero = MOD_JS
        for caso, nome, vecchio, nuovo in veleni_js:
            js = (vero / nome).read_text(encoding="utf-8")
            if js.count(vecchio) != 1:
                print(f"VELENO {caso} NON ATTACCA: in {nome} il testo da rompere c'è {js.count(vecchio)} volte: {vecchio[:60]}")
                buchi += 1
                continue
            t = Path(tempfile.mkdtemp(prefix="vm-veleno-js-"))
            for altro in vero.glob("*.js"):
                shutil.copyfile(altro, t / altro.name)
            (t / nome).write_text(js.replace(vecchio, nuovo), encoding="utf-8")
            MOD_JS = t
            try:
                motivo = gira(SCRIPT, [caso])[caso]
            finally:
                MOD_JS = vero
                shutil.rmtree(t, ignore_errors=True)
            if motivo:
                print(f"VELENO {caso} ROSSO: {motivo[:120]}")
            else:
                print(f"VELENO {caso} VERDE: il caso non vede la rottura in {nome}: {vecchio[:60]}")
                buchi += 1
        global MAIN_C
        vero_c = MAIN_C
        for caso, vecchio, nuovo in veleni_c:
            c = vero_c.read_text(encoding="utf-8")
            if c.count(vecchio) != 1:
                print(f"VELENO {caso} NON ATTACCA: in main.c il testo da rompere c'è {c.count(vecchio)} volte: {vecchio[:60]}")
                buchi += 1
                continue
            if sys.platform != "darwin":
                print(f"VELENO {caso} SALTATO fuori dal Mac: {vecchio.strip()[:60]}")
                saltati += 1
                continue
            t = Path(tempfile.mkdtemp(prefix="vm-veleno-c-"))
            MAIN_C = t / "main.c"
            MAIN_C.write_text("#include <crt_externs.h>\n" + c.replace(vecchio, nuovo), encoding="utf-8")
            try:
                motivo = gira(SCRIPT, [caso])[caso]
            finally:
                MAIN_C = vero_c
                shutil.rmtree(t, ignore_errors=True)
            if motivo and "clang: " not in motivo:
                print(f"VELENO {caso} ROSSO: {motivo[:120]}")
            else:
                print(f"VELENO {caso} VERDE: il caso non vede la rottura in main.c: {vecchio[:60]} {motivo or ''}")
                buchi += 1
        tutti = len(veleni) + len(veleni_js) + len(veleni_c) - saltati
        print(f"veleni: {tutti - buchi}/{tutti} rossi" + (f" · {saltati} saltati qui" if saltati else ""))
        return 1 if buchi else 0
    casi, parte = [n for n in CASI if not solo or n in solo], ""
    if "--parte" in sys.argv:
        m = re.fullmatch(r"([1-9]\d*)/([1-9]\d*)", (sys.argv + [""])[sys.argv.index("--parte") + 1])
        if not m or int(m[1]) > int(m[2]):
            print("ROSSO: --parte vuole I/N, per esempio 1/3")
            return 2
        casi, parte = CASI[int(m[1]) - 1::int(m[2])], f" · parte {m[0]}"
    esiti = gira(SCRIPT, casi)
    for nome in casi:
        print(f"{nome} ROSSO: {esiti[nome]}" if esiti[nome] else f"{nome} SALTATO: {SALTATI[nome]}" if nome in SALTATI else f"{nome} VERDE")
    rossi = [n for n in casi if esiti[n]]
    # Un veleno che cita il codice di prima usciva rosso solo con --avvelena, che la CI non lancia (#7492).
    testo = SCRIPT.read_text(encoding="utf-8")
    for caso, vecchio, _ in VELENI:
        if caso in casi and testo.count(vecchio) != 1:
            print(f"ROSSO {caso} veleno senza testo: {vecchio[:70]!r} c'è {testo.count(vecchio)} volte in volta_mod.py")
            rossi += [caso] if caso not in rossi else []
    # I rossi stanno anche nell'ultima riga: un `| tail` non li perde (#5483, il 12/11 un 41/42 senza nome).
    girati = len(casi) - len(SALTATI)
    print(f"volta-mod: {girati - len(rossi)}/{girati} casi verdi" + (f" · {len(SALTATI)} saltati: {', '.join(SALTATI)}" if SALTATI else "")
          + parte + (f" · rossi: {', '.join(rossi)}" if rossi else ""))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
