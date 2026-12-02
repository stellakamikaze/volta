"""Genera sito/en/index.html dalla pagina italiana: stessa struttura, testi inglesi.
Ogni sostituzione deve trovare il suo testo, così una modifica alla pagina italiana non passa in silenzio."""
import importlib.util, pathlib, re, sys
sys.dont_write_bytecode = True  # fai-domande.py si importa senza lasciare __pycache__
R = pathlib.Path(__file__).resolve().parent.parent / 'sito'
GH = 'https://github.com/stellakamikaze/volta'
s = (R / 'index.html').read_text()

T = [
    ('<html lang="it">', '<html lang="en">'),
    ('data-privacy="/privacy/" data-lingua="it"', 'data-privacy="/en/privacy/" data-lingua="en"'),
    ('<title>Volta, la finestra delle sessioni di Claude Code</title>', '<title>Volta, the window for your Claude Code sessions</title>'),
    ('content="Volta raccoglie le sessioni di Claude Code dei tuoi Mac in un solo elenco, diviso per progetto, e ti mostra quali aspettano una tua risposta. Gratuita, open source, si installa con una riga."',
     'content="Volta gathers the Claude Code sessions of your Macs in one list, grouped by project, and shows which ones are waiting for your answer. Free, open source, installed with one line."'),
    ('<link rel="canonical" href="https://volta.stellakamikaze.org/">', '<link rel="canonical" href="https://volta.stellakamikaze.org/en/">'),
    ('<meta property="og:title" content="Volta, la finestra delle sessioni di Claude Code">', '<meta property="og:title" content="Volta, the window for your Claude Code sessions">'),
    ('content="Tutte le sessioni di Claude Code in un elenco per progetto. Vedi subito quali ti aspettano."',
     'content="Every Claude Code session in one list, by project. See at a glance which ones are waiting for you."'),
    ('<meta property="og:url" content="https://volta.stellakamikaze.org/">', '<meta property="og:url" content="https://volta.stellakamikaze.org/en/">'),
    ('href="img/stella.svg"', 'href="../img/stella.svg"'),
    ('href="font/Archivo-SemiBold.ttf"', 'href="../font/Archivo-SemiBold.ttf"'),
    ('href="stile/pagina.css"', 'href="../stile/pagina.css"'),
    ('src="js/finestra.js"', 'src="../js/finestra.js"'),
    ('>Vai al contenuto<', '>Skip to content<'),
    ('<a class="marchio" href="/" aria-label="Volta, pagina iniziale">', '<a class="marchio" href="/en/" aria-label="Volta, home page">'),
    ('aria-label="Sezioni"', 'aria-label="Sections"'),
    ('<a href="#prova">Prova</a>', '<a href="#prova">Try it</a>'),
    ('<a href="#installa">Installa</a>', '<a href="#installa">Install</a>'),
    ('<a href="#aggiornamenti">Aggiornamenti</a>', '<a href="#aggiornamenti">Updates</a>'),
    ('<a href="#domande">Domande</a>', '<a href="#domande">Questions</a>'),
    ('<meta property="og:locale" content="it_IT">\n<meta property="og:locale:alternate" content="en_US">',
     '<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="it_IT">'),
    ('<a href="/en/" hreflang="en" lang="en">English</a>', '<a href="/" hreflang="it" lang="it">Italiano</a>'),
    ('Tutte le sessioni di Claude Code in una finestra', 'Every Claude Code session in one window'),
    ('Divide per progetto le sessioni dei tuoi Mac e mostra quali aspettano te.', 'Groups the sessions of your Macs by project and shows which ones are waiting for you.'),
    ('>Copia il comando<', '>Copy the command<'),
    ('Gratuita e open source, gira sui Mac con processore Apple.', 'Free, open source, for Apple silicon Macs. Interface in Italian.'),
    ('La sessione arancio ti aspetta', 'The orange session needs you'),
    ('Rispondi a chi aspetta', 'Answer the session'),
    ('<span class="gesto__nome">Cerca <kbd>⌘K</kbd></span>', '<span class="gesto__nome">Search <kbd>⌘K</kbd></span>'),
    ('<span class="gesto__nome">Il Direttore <kbd>⌘J</kbd></span><span class="gesto__sotto">Mette in cima chi ti aspetta.</span>',
     '<span class="gesto__nome">The Director <kbd>⌘J</kbd></span><span class="gesto__sotto">Waiting sessions go on top.</span>'),
    ('Per macchina o progetto</span>', 'By machine or project</span>'),
    ('aria-label="Volta di prova, con progetti inventati"', 'aria-label="Demo of Volta, with made-up projects"'),
    ('data-azione="cerca">Cerca <kbd>', 'data-azione="cerca">Search <kbd>'),
    ('aria-label="Raggruppa le sessioni"', 'aria-label="Group the sessions"'),
    ('aria-pressed="false">Per macchina<', 'aria-pressed="false">By machine<'),
    ('aria-pressed="true">Per progetto<', 'aria-pressed="true">By project<'),
    ('<span class="sessione__nome">Bando della residenza</span><span class="sessione__stato">ti aspetta da 3 min</span>', '<span class="sessione__nome">Residency call</span><span class="sessione__stato">waiting for 3 min</span>'),
    ('<span class="sessione__nome">Fornitori</span><span class="sessione__stato">lavora</span>', '<span class="sessione__nome">Suppliers</span><span class="sessione__stato">working</span>'),
    ('<h3 class="gruppo">Il forno</h3>', '<h3 class="gruppo">The bakery</h3>'),
    ('<span class="sessione__nome">Menu della settimana</span><span class="sessione__stato">lavora</span>', '<span class="sessione__nome">This week\'s menu</span><span class="sessione__stato">working</span>'),
    ('<span class="sessione__nome">Galleria</span><span class="sessione__stato">ha finito</span>', '<span class="sessione__nome">Gallery</span><span class="sessione__stato">done</span>'),
    ('<h3 class="gruppo">La tesi</h3>', '<h3 class="gruppo">The thesis</h3>'),
    ('<span class="sessione__nome">Capitolo 2</span><span class="sessione__stato">ti aspetta da 12 min</span>', '<span class="sessione__nome">Chapter 2</span><span class="sessione__stato">waiting for 12 min</span>'),
    ('<p class="area__titolo">Bando della residenza</p>', '<p class="area__titolo">Residency call</p>'),
    ('<p>● Bozza del bando pronta in <span class="t-blu">bando-residenza.md</span>.</p>', '<p>● Draft call ready in <span class="t-blu">residency-call.md</span>.</p>'),
    ('<p class="t-domanda">Scadenza al 31 gennaio o al 15 febbraio?</p>', '<p class="t-domanda">Deadline 31 January or 15 February?</p>'),
    ('>Rispondi alla sessione<', '>Answer the session<'),
    ('placeholder="Rispondi e premi Invio"', 'placeholder="Reply and press Enter"'),
    ('>2 ti aspettano<', '>2 waiting<'),
    ('>2 al lavoro<', '>2 working<'),
    ('>1 ha finito<', '>1 done<'),
    ('aria-label="Cerca">', 'aria-label="Search">'),
    ('>Cerca una sessione o un progetto<', '>Search a session or a project<'),
    ('placeholder="Cerca una sessione o un progetto"', 'placeholder="Search a session or a project"'),
    ('aria-label="Esiti"', 'aria-label="Results"'),
    ('<h2 id="installa-titolo">Installa Volta</h2>', '<h2 id="installa-titolo">Install Volta</h2>'),
    ('<h3>Cosa serve</h3>', '<h3>Requirements</h3>'),
    ('<li>Un Mac con processore M1 o successivo.</li>', '<li>A Mac with M1 or later.</li>'),
    ('<li>Strumenti di Apple: ', "<li>Apple's command line tools: "),
    ('<li>Python 3.8 o successivo.</li>', '<li>Python 3.8 or later.</li>'),
    ("<h3>Cosa fa l'installatore</h3>", '<h3>What the installer does</h3>'),
    ("<p>Controlla i requisiti, verifica la firma e apre l'app.</p>", '<p>Checks the requirements, verifies the signature, opens the app.</p>'),
    ('<h3>La prima sessione</h3>', '<h3>The first session</h3>'),
    ('<p>Volta apre le sessioni in <code>~/Progetti</code>: la prima volta lancia lì Claude Code e rispondi "Yes, I trust this folder".</p>',
     '<p>Sessions start in <code>~/Progetti</code>: run Claude Code there once and answer "Yes, I trust this folder".</p>'),
    ('>Copia<', '>Copy<'),
    (f'<p class="nota">Se macOS non la apre, leggi il <a href="{GH}#la-prima-apertura">README</a>.</p>',
     f'<p class="nota">If macOS won\'t open it, see the <a href="{GH}/blob/volta/README.en.md#first-launch">README</a>.</p>'),
    ('<h2 id="aggiorna-titolo">Si aggiorna da sola</h2>', '<h2 id="aggiorna-titolo">It updates itself</h2>'),
    ("<dt>L'app</dt>", '<dt>The app</dt>'),
    ('>versioni</a> firmate da Volta.</dd>', '>versions</a> signed by Volta.</dd>'),
    ('<dd>Installa solo le <a', '<dd>Installs only <a'),
    ('<dt>Colonna e pannelli</dt>', '<dt>Column and panels</dt>'),
    ("<dd>Si aggiornano ogni ora dai tag firmati <code>volta-mod</code>, senza reinstallare l'app.</dd>",
     '<dd>Updated hourly from the signed <code>volta-mod</code> tags, no reinstall needed.</dd>'),
    ('<dt>Niente telemetria</dt>', '<dt>No telemetry</dt>'),
    ('<dd>Volta è un fork di Herdr e ne tiene spenta la telemetria.</dd>', "<dd>Volta is a fork of Herdr, with Herdr's telemetry off.</dd>"),
    ('Come aggiungere Arturo e togliere Volta', 'How to add Arturo and remove Volta'),
    ('<h3>Disinstallazione</h3>', '<h3>Uninstall</h3>'),
    (', Volta mostra accanto alle sessioni i progetti, le cose da fare e le note.</p>', ', Volta shows projects, to-dos and notes next to your sessions.</p>'),
    ('<p>Con <a href="https://arturo.stellakamikaze.org">Arturo</a>', '<p>With <a href="https://arturo.stellakamikaze.org">Arturo</a>'),
    ('Apri il Terminale e incolla', 'Open Terminal and paste'),
    ('<p>Volta è un fork di <a', '<p>Volta is a fork of <a'),
    (', di Ogulcan Celik e contributori. Le modifiche di Volta sono in <a', ', by Ogulcan Celik and contributors. Volta\'s changes are listed in <a'),
    ('<p>Di <a href="https://stellakamikaze.org">Federico Nejrotti</a>. Licenza <a', '<p>By <a href="https://stellakamikaze.org">Federico Nejrotti</a>. License <a'),
    ('>Codice</a>', '>Code</a>'),
    ('>Versioni</a>', '>Releases</a>'),
    ('>Sicurezza</a>', '>Security</a>'),
    ('>Segnala un problema</a>', '>Report a problem</a>'),
    ('<a href="/privacy/">Privacy</a>', '<a href="/en/privacy/">Privacy</a>'),
    ('>Preferenze cookie</a>', '>Cookie preferences</a>'),
]
for a, b in T:
    n = s.count(a)
    assert n >= 1, ('manca', a[:70])
    s = s.replace(a, b)

# Domande frequenti e JSON-LD: stessa fonte della pagina italiana (fai-domande.py).
_spec = importlib.util.spec_from_file_location('fai_domande', pathlib.Path(__file__).with_name('fai-domande.py'))
fd = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fd)
s = fd.metti(s, 'en')

# Controllo: niente testo italiano rimasto fuori dai nomi propri.
resti = [w for w in ['sessioni', ' della ', 'Copia', 'Cerca', 'Rispondi', ' aspetta', 'Installa', 'Gratuita'] if w in s]
assert not resti, resti
out = R / 'en' / 'index.html'
out.parent.mkdir(exist_ok=True)
out.write_text(s)
print('scritto', out, len(s))
