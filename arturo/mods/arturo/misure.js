// Le misure comuni del mod (fase 4 del piano di design, #5371): una scala sola per spazi, raggi, testo,
// pulsanti e icone, così la colonna di sinistra, la testata e i pannelli non inventano ognuno la sua.
// Base 4. Un numero fuori da qui, in una parte, è un'eccezione da spiegare accanto.

// Spazi: padding, margini e distanze fra elementi.
export const SPAZIO = { xs: 2, s: 4, m: 8, l: 12, xl: 16, xxl: 24 };

// Il bordo della colonna di sinistra: pulsanti, campo, interruttore, gruppi e righe partono tutti da qui.
export const MARGINE = SPAZIO.l;

// Raggi: controlli (pulsanti piccoli, pastiglie), righe e carte, riquadri.
export const RAGGIO = { controllo: 6, riga: 8, riquadro: 10 };

// Corpi del testo.
export const TESTO = { nota: 11.5, etichetta: 12.5, corpo: 13.5, riga: 14, testata: 16, titolo: 20 };

// Pulsanti in tre altezze: grande per le azioni della colonna, piccolo per quelli dentro una riga o un
// pannello e per la riga scelta del Direttore, fitto per le file di opzioni dentro una riga della checklist.
export const PULSANTE = { grande: 36, piccolo: 28, fitto: 24 };

// Icone e pallino di stato.
export const ICONA_MISURA = { piccola: 14, grande: 16 };
export const PALLINO = 7;

// Il piede della colonna: una fila di icone. Il layout gli dà questa altezza (layouts/arturo.json).
export const PIEDE = 44;

// La colonna del numero in un elenco di voci: larga quanto il numero più lungo, uguale per tutte le righe, così i testi
// restano allineati. Con /inizio il numero è l'ID del todo, anche a quattro cifre. Una cifra di Inter è 0,63 del corpo.
export function colonnaNumero(filoni, corpo, minimo, aria) {
  const cifre = Math.max(1, ...filoni.flatMap((f) => f.voci).map((v) => String(v.n).length));
  return Math.max(minimo, Math.ceil(cifre * corpo * 0.63) + aria);
}
