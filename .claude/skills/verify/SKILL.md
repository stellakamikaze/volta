---
name: verify
description: Controlla una modifica di Volta prima del commit o della PR - sceglie i banchi e gli scenari dal diff, li lancia, apre una finestra di prova con tasti e clic veri, guarda gli scatti e scrive l'esito in una forma sola. Usa dopo ogni modifica al mod (arturo/), agli script di volta/ o all'app Rust (src/, crates/, vendor/), e quando si chiede "funziona davvero?", "provalo nella finestra", "verifica". NON per rilasciare (volta/dirama.py) né per la revisione del codice (/code-review).
---

# Verify: una modifica di Volta è fatta quando si vede nella finestra

Serve a chi ha appena cambiato Volta, da solo o come subagente. Alla fine c'è un esito che un'altra persona può
rifare: comandi, uscite, uno scatto guardato. Le ragioni e i dettagli stanno in `VOLTA.md`, "Prova dal vero".

Prima regola: la Volta della persona non si tocca. La prova apre una finestra sua, con casa, core e bundle suoi. Mai
`herdr-app` o `hc` a mano sulla finestra vera, mai `dirama.py`, mai `cargo` dentro `~/Documents`.

## 1. Cosa è cambiato

`git diff --name-only origin/volta...HEAD` più `git status --short`. Poi la tabella:

| File cambiato | Banco | Finestra |
| --- | --- | --- |
| `arturo/mods/arturo/*.js` | `volta/test_herdr.py --solo <casi>` | sì |
| `arturo/mods/arturo/volta_sonda.py` | lo stesso, più `volta/test-volta-sonda.py` | se cambia ciò che la finestra mostra |
| `volta_registro.py`, `volta_note.py`, `volta_davanti.py`, `volta_microfono.py`, `volta_telemetria.py` | `volta/test-volta-<nome>.py` | no |
| gli altri `arturo/mods/arturo/*.py` | `volta/test_herdr.py --solo <casi>` | se cambia ciò che la finestra mostra |
| `arturo/volta_mod.py` | `volta/test-volta-mod.py`, in tre parti insieme (`--parte 1/3`, `2/3`, `3/3`); per un caso `--solo VM110`, anche con `--avvelena` | no |
| `arturo/volta-core/main.c` | prima `sh arturo/volta-core/costruisci.sh` sul Mac col certificato, poi `test-volta-mod.py --solo VM74,VM127` | no |
| `arturo/installa-herdr.sh`, `volta/install.sh`, `volta/beta/` | `test-volta-install.py`, `test-volta-beta.py` | no |
| `volta/pubblica-*.py`, `dirama.py`, `igiene.py`, `volta-sync.sh` | il `test-volta-*` con lo stesso nome (`pubblica`, `dirama`, `igiene`, `sync`) | no |
| `volta/prova-dal-vero.py`, `arturo-finto.py`, `sonda-finta.py`, `claude-finto.py` | `volta/test-volta-prova.py`, che la CI non prova con la finestra | sì |
| `src/`, `crates/`, `vendor/`, `defaults/` | `volta/prova-build.sh`, vedi "App Rust" | sì, con `--app build` |
| solo testi (`*.md`) | nessuno | no |

I casi HZ di un modulo si trovano così: `grep -n "nome-del-modulo.js" volta/test_herdr.py`, poi il `def hzNNN` che
sta sopra. Lancia quelli che toccano la funzione cambiata e quelli nuovi. Il giro intero lo fa la CI: non rifarlo qui.
Dopo un cambio a un `.js` del mod aggiungi sempre HZ217, HZ443 e HZ552: leggono tutti i moduli e quella ricerca non li
trova.

## 2. I banchi

- Python: `/opt/homebrew/bin/python3.13`, perché quello di sistema fa cadere HZ23, HZ35 e HZ36.
- Più banchi vanno insieme, un comando per riga: `python3 volta/insieme.py < elenco.txt`.
- Dopo un cambio a `casa_di_prova` lancia `test-volta-prova.py`: PV04 confronta `arturo.json` voce per voce.
- `test-volta-prova.py` prende il turno della finestra, fino a 5 minuti: lancialo da solo, non dentro `insieme.py`.
- Prima di lanciare cerca con grep, nei `VELENI` dei banchi e di `prova-dal-vero.py`, le righe che hai cambiato: un
  veleno che cita il testo di prima esce rosso con "senza testo".
  Una riga di `volta_mod.py` la citano anche `test_herdr.py` e `test-volta-beta.py`.
- Prima del push `python3 volta/igiene.py --repo . --commit HEAD --intervallo origin/volta..HEAD`: il repository è pubblico, e
  nei casi vanno solo progetti inventati (vasi, melo, orto), mai slug veri presi dalla memoria.
- Windows: `gh workflow run volta.yml -R stellakamikaze/volta --ref <ramo> -f sistema=windows` lancia i banchi Python su
  sei computer di GitHub. Serve se cambi un ramo di Windows o un caso che lì si salta; i dettagli stanno in `VOLTA.md`.
- Una correzione porta un caso nuovo che esce rosso sul codice di prima, e il suo veleno
  (`--solo HZnnn --avvelena`). Un veleno che dice "NON ATTACCA" vuol dire che il caso non prova niente.

## 3. La finestra vera

Scegli gli scenari che passano dalla cosa cambiata. L'elenco è in cima a `volta/prova-dal-vero.py`:
s1 ⌘N · s2 Cerca doppioni · s3 e s4 Unisci (s3 vuole prima s1) · s5 progetto non ancora letto · s6 errore riparabile ·
s7 Direttore · s8 selezione dei progetti · s9 clic sul gruppo · s10 ⌘⇧↓ · s11 avvisi e Anteprima · s12 stato della
scheda (vuole prima s10, che crea le sue sessioni) · s13 schede · s14 più todo e un piano · s15 Lavoraci appena nata ·
s16 cartella dei progetti al primo avvio · s17 ramo e cartella di una sessione · s18 righe spezzate da un'altra finestra ·
s19 stato uguale in colonna e testata · s20 dialogo chiuso e riaperto mentre Arturo risponde ·
s21 Nuovo progetto chiede dove tenere le cose da fare (vuole un Arturo con `bin/dove_task.py`: finché quello installato non
ce l'ha, `PROVA_ARTURO=<clone di Arturo, ramo dev>`) · s22 reparti della colonna: progetti trascinati, un reparto creato e uno
rinominato, vista Reparti o Sessioni (vuole `prova drag`:
`--app build` finché l'app installata non ce l'ha) · s23 un todo aggiunto dal pannello, poi una scheda e ritorno, e l'avviso di Esc in Aggiungi e nel nome di una sessione ·
s24 Fai ora su una riga della checklist (una sessione che riceve, una che non può), ed Esc che avvisa con scelte fatte ·
s25 le linguette: due liste in una sessione, riga aperta sul posto, righe della persona, la × che chiede conferma ·
s26 la lista della sessione in Da fare: nota, Fai ora, Manda, tempo d'arrivo e righe ferme, la sola nota generale e un
invio a lista piegata · s27 le Linee dei progetti: sottoprogetti, Rami con clic e Invio, Esc che torna,
i comandi sui todo (Fatto, Riapri, nome, scadenza, priorità, Sposta), l'avviso di Esc nel menu Altro e il menu del progetto (reparto, nome).
Anche s11 vuole prima s10.

```
python3 volta/prova-dal-vero.py tutto --solo s1,s14 --app installata --attendi 3000
```

- `--app installata` usa l'app che la persona ha adesso, col mod di questo worktree. `--app build` serve solo se hai
  cambiato il Rust.
- `--attendi 3000` mette in fila la prova se un'altra sessione sta usando la finestra, in ordine di arrivo. Lancialo in
  background: può aspettare minuti. Se scade e la corsa aperta è di qualcuno che non lavora più, `prova-dal-vero.py chiudi`.
- Se nessuno scenario passa dalla tua modifica, ne scrivi uno nuovo, o allunghi quello più vicino: entra in `SCENARI`
  con almeno un veleno in `VELENI`. Poi `python3 volta/prova-dal-vero.py avvelena --solo sNN --app installata --attendi 3000`.
- Uno scenario che usa un pty lo chiude prima di aspettare il processo, o la prova resta appesa.
- `avvelena` apre una finestra per ogni veleno dello scenario, tutte nello stesso turno: lancialo una volta sola, alla
  fine, perché gli altri aspettano.
- La finestra di prova elenca solo sessioni finte. Una nascita finta è istantanea: se la tua modifica vive mentre la
  sessione nasce, o prima che entri nell'elenco, lo scenario chiama `rallenta(b.c, nascita_dura=…, elenco_dopo=…)`.
- Se la modifica apre una scheda, un avviso o un pannello, provala anche col Direttore aperto: copre tutto il resto.
- Per guardare soltanto, un passo alla volta: `prepara --app installata --attendi 3000`, `lancia`,
  `passo prova key cmd-n`, `passo prova click --id X`, `passo shot /percorso/f.png`, e alla fine sempre `chiudi`: finché
  la corsa è aperta le altre sessioni aspettano.

**Guarda gli scatti.** Stanno in `~/.cache/prova-dal-vero/esiti/<data_ora>/`: apri con Read almeno quello del passo
cambiato. Controlla testo intero e non tagliato, niente di sovrapposto, l'elemento nuovo dove deve stare. Uno
scenario verde con uno scatto sbagliato è rosso. Alla fine `prova-dal-vero.py resti`
deve dare due elenchi vuoti, salvo la corsa che un'altra sessione ha aperto adesso.

## App Rust

Il clone di build `~/src/volta-celeste` è uno solo per tutte le sessioni, e lo usa anche la build della notte. Prima
`bash volta/prova-build.sh stato`: se è già sul ramo `prova-dalvero`, un'altra sessione ci lavora e si aspetta. Poi la
ricetta di `VOLTA.md`, "La ricetta", punto 1, fino a `esci`, che è obbligatorio anche se la build fallisce.

## Cosa la finestra non prova

Il primo piano di macOS, il trackpad, la dettatura, una sessione Claude vera, Windows, una macchina remota. Se la
modifica vive lì, l'esito lo dice sotto "Non provato" e nomina la prova che manca. Mai scrivere "fatto" al suo posto.

## 4. L'esito

Chiudi con questo blocco, nel report e nel corpo della PR. Ogni riga riporta un'uscita letta adesso.

```
VERIFY <verde|rosso|parziale> · <commit>
Banchi: <comando> → <conto dei verdi, exit>
Rosso prima: <caso nuovo> sul codice di prima → <motivo del rosso> · veleno → <attacca|no>
Finestra: <scenari, app> → <esito> · <cartella degli esiti>
Visto: <file dello scatto>: <cosa si vede, in una frase>
Non provato: <cosa, e perché> | niente
Resti: <vuoto|…>
```

`verde` solo se tutte le righe reggono. Con un rosso correggi e rifai il giro. Dopo tre giri con lo stesso rosso
fermati e riporta `rosso`, con l'uscita vera.
