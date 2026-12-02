"""Genera sito/privacy/ e sito/en/privacy/ dal modello del repo consenso.
Fonte di gestore e contatto: la privacy pubblicata di arturo.stellakamikaze.org (sezione "Chi risponde")."""
import pathlib, re
R = pathlib.Path(__file__).resolve().parent.parent / 'sito'
import sys
M = pathlib.Path(sys.argv[1]).read_text()  # modelli/privacy.html del repo consenso
GH = 'https://github.com/stellakamikaze/volta'
GESTORE = 'Federico Nejrotti'
CONTATTO = '<a href="mailto:federico@stellakamikaze.org">federico@stellakamikaze.org</a>'

ita = M.split('<!-- ========== ITALIANO ========== -->')[1].split('<!-- ========== ENGLISH ========== -->')[0]
eng = M.split('<!-- ========== ENGLISH ========== -->')[1]

def riempi(t):
    t = t.replace('{GESTORE}', GESTORE).replace('{CONTATTO}', CONTATTO)
    assert '{' not in t
    return t.strip()

testa_it = open(R / 'index.html').read()
STELLA = '<svg class="marchio__stella" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.5 14.2 9.8 22.5 12 14.2 14.2 12 22.5 9.8 14.2 1.5 12 9.8 9.8Z"/></svg>'
script_it = re.search(r'<script defer data-domain.*?</script>\n<script type="module".*?</script>', testa_it, re.S).group(0)

L = {
    'it': dict(lang='it', base='../', home='/', title='Privacy · cosa raccoglie il sito di Volta',
               desc="Cosa raccoglie il sito di Volta e cosa no: statistiche senza cookie, registrazioni solo col tuo sì, un solo cookie.",
               canon='https://volta.stellakamikaze.org/privacy/', salta='Vai al contenuto', home_label='Volta, pagina iniziale',
               altra='<a href="/en/privacy/" hreflang="en" lang="en">English</a>', torna='Torna a Volta',
               h1='Cosa raccoglie il sito di Volta',
               app_h='L\'app Volta',
               app_p=f'Questa pagina parla del sito. L\'app Volta tiene spenta la telemetria di Herdr e scarica gli aggiornamenti dalle <a href="{GH}/releases">Releases</a> di GitHub, che vede l\'indirizzo IP di chi scarica come per ogni download.',
               corpo=riempi(ita), privacy='/privacy/', lingua='it', pref='Preferenze cookie', codice='Codice'),
    'en': dict(lang='en', base='../../', home='/en/', title='Privacy · what the Volta website collects',
               desc="What the Volta website collects and what it doesn't: cookie-free statistics, recordings only with your consent, a single cookie.",
               canon='https://volta.stellakamikaze.org/en/privacy/', salta='Skip to content', home_label='Volta, home page',
               altra='<a href="/privacy/" hreflang="it" lang="it">Italiano</a>', torna='Back to Volta',
               h1='What the Volta website collects',
               app_h='The Volta app',
               app_p=f"This page is about the website. The Volta app keeps Herdr's telemetry off and downloads updates from the GitHub <a href=\"{GH}/releases\">Releases</a>; GitHub sees the IP address of whoever downloads, as with any download.",
               corpo=riempi(eng), privacy='/en/privacy/', lingua='en', pref='Cookie preferences', codice='Code'),
}

for k, v in L.items():
    script = script_it.replace('data-privacy="/privacy/" data-lingua="it"', f'data-privacy="{v["privacy"]}" data-lingua="{v["lingua"]}"')
    pagina = f'''<!doctype html>
<html lang="{v['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{v['title']}</title>
<meta name="description" content="{v['desc']}">
<link rel="canonical" href="{v['canon']}">
<link rel="alternate" hreflang="it" href="https://volta.stellakamikaze.org/privacy/">
<link rel="alternate" hreflang="en" href="https://volta.stellakamikaze.org/en/privacy/">
<link rel="alternate" hreflang="x-default" href="https://volta.stellakamikaze.org/en/privacy/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Volta">
<meta property="og:title" content="{v['title']}">
<meta property="og:description" content="{v['desc']}">
<meta property="og:url" content="{v['canon']}">
<meta property="og:image" content="https://volta.stellakamikaze.org/img/anteprima.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0a111c">
<link rel="icon" href="{v['base']}img/stella.svg" type="image/svg+xml">
<link rel="stylesheet" href="{v['base']}stile/pagina.css">
<!-- testa: punto unico per gli script del sito (consenso e statistiche) -->
{script}
</head>
<body class="pagina-legale">
<a class="salta" href="#contenuto">{v['salta']}</a>

<header class="testa container">
  <a class="marchio" href="{v['home']}" aria-label="{v['home_label']}">
    {STELLA}
    Volta
  </a>
  <nav class="testa__menu" aria-label="{'Sezioni' if k == 'it' else 'Sections'}">
    <a href="{v['home']}">{v['torna']}</a>
    {v['altra']}
  </nav>
</header>

<main id="contenuto" class="legale container">
<h1>{v['h1']}</h1>
{v['corpo']}

<h2 id="app">{v['app_h']}</h2>
<p>{v['app_p']}</p>
</main>

<footer class="piede container">
  <ul class="piede__link" role="list">
    <li><a href="{GH}">{v['codice']}</a></li>
    <li><a href="#" data-cc="show-preferencesModal">{v['pref']}</a></li>
  </ul>
</footer>
</body>
</html>
'''
    out = R / ('privacy' if k == 'it' else 'en/privacy') / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(pagina)
    print('scritto', out)
