"""Domande frequenti e dati strutturati (JSON-LD) della landing, in italiano e in inglese.
Una sola fonte per la sezione visibile e per il FAQPage, così le due non divergono.
Lanciato da solo riscrive i due blocchi di sito/index.html fra i segni <!-- dati --> e <!-- domande -->;
fai-en.py importa blocchi('en') per la pagina inglese.
Fonti dei fatti: README.md e README.en.md del ramo volta, PRODUCT.md, testi della pagina."""
import html, json, pathlib, re

R = pathlib.Path(__file__).resolve().parent.parent / 'sito'
SITO = 'https://volta.stellakamikaze.org'
GH = 'https://github.com/stellakamikaze/volta'

DOMANDE = {
    'it': [
        ('Volta vede le sessioni di più Mac?',
         'Sì: le sessioni di Claude Code di tutti i tuoi Mac finiscono in un solo elenco, che puoi dividere per progetto o per macchina. Ogni sessione continua a girare sul Mac dove l\'hai aperta: Volta si collega alla sessione senza spostarla.'),
        ('Come capisco quali sessioni aspettano una mia risposta?',
         "Nell'elenco una sessione che aspetta te diventa arancio e dice da quanto tempo aspetta. Con il Direttore (⌘J) tutte quelle in attesa salgono in cima."),
        ('Quanto costa Volta?',
         'Niente. Volta è gratuita e open source, con licenza Apache 2.0: è un fork di Herdr, l\'app di Ogulcan Celik e contributori, e ne mantiene la licenza.'),
        ('Volta funziona su Windows?',
         "No. Volta gira sui Mac con processore Apple, dall'M1 in poi. Per Windows e per i Mac Intel non c'è ancora una versione pubblica."),
        ('Cosa serve per installare Volta?',
         'Un Mac con processore Apple, gli strumenti da riga di comando di Apple (xcode-select --install), Python 3.8 o successivo e Claude Code. Non servono un account GitHub né gh, lo strumento di GitHub da riga di comando.'),
        ('Serve Arturo?',
         'No. Da sola Volta mostra le tue sessioni di Claude Code. Arturo è una configurazione di Claude Code in italiano: se lo installi, accanto alle sessioni compaiono anche i progetti, le cose da fare e le note che lasci a Claude sulla finestra.'),
    ],
    'en': [
        ('Does Volta show sessions from more than one Mac?',
         'Yes: the Claude Code sessions of all your Macs end up in one list, grouped by project or by machine. Each session keeps running on the Mac where you started it: Volta connects to it without moving it.'),
        ('How can I tell which sessions are waiting for my answer?',
         'In the list, a session waiting for you turns orange and shows how long it has been waiting. The Director (⌘J) brings every waiting session to the top.'),
        ('How much does Volta cost?',
         'Nothing. Volta is free and open source under the Apache 2.0 license, which it keeps from Herdr, the app by Ogulcan Celik and contributors that Volta was forked from.'),
        ('Does Volta run on Windows?',
         "No. Volta runs on Apple silicon Macs, M1 or later. Windows and Intel Macs don't have a public build yet."),
        ('What do I need to install Volta?',
         "A Mac with Apple silicon, Apple's command line tools (xcode-select --install), Python 3.8 or later and Claude Code. You don't need a GitHub account or gh, GitHub's command line tool. Note that the interface is in Italian."),
        ('Do I need Arturo?',
         'No. On its own, Volta shows your Claude Code sessions. Arturo is a Claude Code setup in Italian: if you install it, projects, to-dos and the notes you leave Claude on the window show up next to your sessions.'),
    ],
}

TESTI = {
    'it': dict(url=f'{SITO}/', titolo='Domande frequenti',
               descrizione='Volta raccoglie le sessioni di Claude Code dei tuoi Mac in un solo elenco, diviso per progetto, e mostra quali aspettano una tua risposta.',
               sistema='macOS (Mac con processore Apple, M1 o successivo)',
               funzioni=['Un solo elenco per le sessioni di Claude Code di più Mac',
                         'Sessioni raggruppate per progetto o per macchina',
                         'Mostra quali sessioni aspettano una tua risposta e da quanto',
                         'Il Direttore (⌘J) mette in cima le sessioni in attesa',
                         'Ricerca delle sessioni (⌘K)',
                         'Aggiornamenti firmati, telemetria di Herdr spenta']),
    'en': dict(url=f'{SITO}/en/', titolo='Frequently asked questions',
               descrizione='Volta gathers the Claude Code sessions of your Macs in one list, grouped by project, and shows which ones are waiting for your answer.',
               sistema='macOS (Apple silicon, M1 or later)',
               funzioni=['One list for the Claude Code sessions of several Macs',
                         'Sessions grouped by project or by machine',
                         'Shows which sessions are waiting for your answer, and for how long',
                         'The Director (⌘J) puts waiting sessions on top',
                         'Session search (⌘K)',
                         "Signed updates, Herdr's telemetry off"]),
}


def dati(lingua):
    t = TESTI[lingua]
    grafo = {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'SoftwareApplication',
                '@id': f'{SITO}/#app',
                'name': 'Volta',
                'description': t['descrizione'],
                'url': t['url'],
                'applicationCategory': 'DeveloperApplication',
                'operatingSystem': t['sistema'],
                'processorRequirements': 'Apple silicon (M1+)',
                'downloadUrl': f'{GH}/releases/latest',
                'installUrl': f"{t['url']}#installa",
                'releaseNotes': f'{GH}/releases',
                'screenshot': f'{SITO}/img/anteprima.png',
                'license': 'https://www.apache.org/licenses/LICENSE-2.0',
                'isAccessibleForFree': True,
                'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'EUR'},
                'inLanguage': lingua,
                'featureList': t['funzioni'],
                'isBasedOn': 'https://github.com/herdrdev/herdr-app',
                'sameAs': [GH],
                'author': {'@id': 'https://stellakamikaze.org/#federico'},
            },
            {
                '@type': 'Person',
                '@id': 'https://stellakamikaze.org/#federico',
                'name': 'Federico Nejrotti',
                'url': 'https://stellakamikaze.org/',
                'sameAs': ['https://www.wikidata.org/wiki/Q140188422'],
            },
            {
                '@type': 'FAQPage',
                '@id': f"{t['url']}#domande",
                'inLanguage': lingua,
                'mainEntity': [
                    {'@type': 'Question', 'name': d,
                     'acceptedAnswer': {'@type': 'Answer', 'text': r}}
                    for d, r in DOMANDE[lingua]
                ],
            },
        ],
    }
    corpo = json.dumps(grafo, ensure_ascii=False, indent=2).replace('</', '<\\/')
    return f'<!-- dati -->\n<script type="application/ld+json">\n{corpo}\n</script>\n<!-- /dati -->'


def codice(t):
    """Nella pagina il comando va in <code>, come nella sezione Installa; nel JSON-LD resta testo."""
    return t.replace('xcode-select --install', '<code>xcode-select --install</code>')


def domande(lingua):
    righe = '\n'.join(
        f'    <div><dt>{html.escape(d, quote=False)}</dt><dd>{codice(html.escape(r, quote=False))}</dd></div>'
        for d, r in DOMANDE[lingua])
    return (f'<!-- domande -->\n'
            f'<section id="domande" class="sezione container" aria-labelledby="domande-titolo">\n'
            f'  <h2 id="domande-titolo">{TESTI[lingua]["titolo"]}</h2>\n'
            f'  <dl class="righe">\n{righe}\n  </dl>\n'
            f'</section>\n<!-- /domande -->')


def blocchi(lingua):
    return dati(lingua), domande(lingua)


def metti(s, lingua):
    """Sostituisce i due blocchi fra i segni; ciascuno deve esserci una volta sola."""
    for nome, nuovo in (('dati', dati(lingua)), ('domande', domande(lingua))):
        modello = re.compile(rf'<!-- {nome} -->.*?<!-- /{nome} -->', re.S)
        assert len(modello.findall(s)) == 1, ('segno mancante o doppio', nome)
        s = modello.sub(lambda _: nuovo, s)
    return s


if __name__ == '__main__':
    p = R / 'index.html'
    p.write_text(metti(p.read_text(), 'it'))
    print('scritto', p)
    # Le stesse domande, in inglese, nella sezione FAQ di llms-full.txt.
    l = R / 'llms-full.txt'
    testa, resto = l.read_text().split('## FAQ\n\n', 1)
    coda = resto[resto.index('\n\n## Install'):]
    faq = '\n\n'.join(f'### {d}\n{r}' for d, r in DOMANDE['en'])
    l.write_text(f'{testa}## FAQ\n\n{faq}{coda}')
    print('scritto', l)
