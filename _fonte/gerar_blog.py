"""Gera o blog da Giusto (blog/index.html, blog/<slug>.html e blog/feed.xml) a partir de _fonte/blog/*.md.

Uso: python _fonte/gerar_blog.py   (rodar na raiz do repositório)

Cada artigo é um arquivo Markdown com um cabeçalho (front matter) entre linhas '---':
  title, slug, date (AAAA-MM-DD), autores (douglas, marasca, dan), categoria, descricao,
  resumo (3 itens), tags, faq (lista de q/a), newsletter (Faro ou Giusta Novità, opcional),
  capa (opcional: caminho de imagem; sem capa, o script gera uma capa tipográfica),
  publicado (opcional: false deixa o artigo fora do site).
O script também gera a capa (img/blog/<slug>.webp), a imagem de compartilhamento (img/og/blog-<slug>.jpg)
e atualiza o sitemap.xml (via gerar_cases.sitemap).
"""
import datetime, glob, html, json, math, os, re, sys

import markdown
import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://giusto.ag'
WA = 'https://api.whatsapp.com/send/?phone=555133768925'
e = lambda s: html.escape(str(s), quote=True)

AUTORES = {
    'douglas': {'nome': 'Douglas Sandri', 'cargo': 'Sócio · Diretor de Negócios / Atendimento', 'foto': '/img/socio-c.webp'},
    'marasca': {'nome': 'Giovani Marasca', 'cargo': 'Sócio · Diretor de Estratégia e Planejamento', 'foto': '/img/socio-a.webp'},
    'dan': {'nome': 'Dan Cristian', 'cargo': 'Sócio · Diretor de Criação', 'foto': '/img/socio-b.webp'},
}
# Ordem das categorias no filtro e cor da capa tipográfica (fundo, texto, destaque, logo)
CATEGORIAS = {
# (sem fundo verde: o ponto verde do logotipo oficial sumiria)
    'Negócios': ('#070807', '#ffffff', '#2df97f', 'img/logo-neg-xl.png'),
    'Marca': ('#f3f3f1', '#0b0b0b', '#0b0b0b', 'img/logo-xl.png'),
    'Digital': ('#070807', '#2df97f', '#2df97f', 'img/logo-neg-xl.png'),
    'IA': ('#ffffff', '#0b0b0b', '#2df97f', 'img/logo-xl.png'),
}
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
FONTES = '/usr/share/fonts/truetype/google-fonts/ofl/firasans/'


def data_br(d):
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


# ---------- leitura dos artigos ----------

def ler_posts():
    posts = []
    for f in sorted(glob.glob(os.path.join(ROOT, '_fonte', 'blog', '*.md'))):
        txt = open(f, encoding='utf-8').read()
        m = re.match(r'^---\n(.*?)\n---\n(.*)$', txt, re.S)
        if not m:
            sys.exit(f'Sem cabeçalho: {f}')
        p = yaml.safe_load(m.group(1))
        if p.get('publicado') is False:
            continue
        for k in ('title', 'slug', 'date', 'autores', 'categoria', 'descricao'):
            if not p.get(k):
                sys.exit(f'{os.path.basename(f)}: falta "{k}"')
        if p['categoria'] not in CATEGORIAS:
            sys.exit(f'{os.path.basename(f)}: categoria "{p["categoria"]}" não existe ({", ".join(CATEGORIAS)})')
        if len(p['descricao']) > 160:
            print(f'aviso: descrição de {p["slug"]} com {len(p["descricao"])} caracteres (ideal até ~155)')
        if isinstance(p['date'], str):
            p['date'] = datetime.date.fromisoformat(p['date'])
        md = markdown.Markdown(extensions=['toc', 'tables', 'attr_list', 'sane_lists'],
                               extension_configs={'toc': {'toc_depth': '2', 'slugify': slug_pt}})
        corpo = md.convert(m.group(2))
        # links externos abrem em nova aba
        corpo = re.sub(r'<a href="(https?://(?!giusto\.ag)[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', corpo)
        p['html'] = corpo
        p['toc'] = [(t['id'], t['name']) for t in md.toc_tokens]
        palavras = len(re.sub(r'<[^>]+>', ' ', corpo).split())
        p['palavras'] = palavras
        p['leitura'] = max(1, math.ceil(palavras / 200))
        p['capa_propria'] = bool(p.get('capa'))
        p['capa'] = p.get('capa') or f'img/blog/{p["slug"]}.webp'
        posts.append(p)
    posts.sort(key=lambda p: p['date'], reverse=True)
    slugs = [p['slug'] for p in posts]
    if len(slugs) != len(set(slugs)):
        sys.exit('Há slugs repetidos')
    return posts


def slug_pt(valor, sep):
    import unicodedata
    v = unicodedata.normalize('NFKD', valor).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', sep, v.lower()).strip(sep)


# ---------- capas tipográficas ----------

def fonte(peso, tam):
    return ImageFont.truetype(FONTES + f'FiraSans-{peso}.ttf', tam)


def quebrar(draw, texto, f, largura):
    linhas, atual = [], ''
    for w in texto.split():
        t = (atual + ' ' + w).strip()
        if draw.textlength(t, font=f) <= largura:
            atual = t
        else:
            linhas.append(atual)
            atual = w
    linhas.append(atual)
    return linhas


def capa(p, W, H, destino, fmt):
    fundo, tinta, destaque, logo = CATEGORIAS[p['categoria']]
    im = Image.new('RGB', (W, H), fundo)
    d = ImageDraw.Draw(im)
    m = int(W * 0.06)
    # rótulo da categoria com o ponto verde
    fl = fonte('Medium', int(W * 0.017))
    r = int(W * 0.006)
    d.ellipse([m, m + r, m + 2 * r, m + 3 * r], fill=destaque)
    d.text((m + 3.4 * r, m - r * 0.2), f'BLOG  ·  {p["categoria"].upper()}', font=fl, fill=tinta)
    # título grande, peso leve (como os H1 do site), reduzido até caber
    titulo = p['title']
    for tam in range(int(W * 0.068), 10, -2):
        ft = fonte('Light', tam)
        linhas = quebrar(d, titulo, ft, W - 2 * m)
        alt = len(linhas) * tam * 1.04
        if alt <= H * 0.56 and len(linhas) <= 5:
            break
    y = H - m - int(H * 0.11) - alt
    for i, ln in enumerate(linhas):
        d.text((m, y + i * tam * 1.04), ln, font=ft, fill=tinta)
    # logotipo oficial, sem alteração, no canto inferior
    if fundo == '#ffffff':
        d.rectangle([0, 0, W - 1, H - 1], outline='#e3e3df', width=max(2, W // 600))
    lg = Image.open(os.path.join(ROOT, logo)).convert('RGBA')
    lh = int(H * 0.06)
    lg = lg.resize((int(lg.width * lh / lg.height), lh), Image.LANCZOS)
    im.paste(lg, (m, H - m - lh + int(lh * 0.1)), lg)
    fa = fonte('Regular', int(W * 0.015))
    txt = 'giusto.ag/blog'
    d.text((W - m - d.textlength(txt, font=fa), H - m - int(W * 0.018)), txt, font=fa, fill=tinta)
    os.makedirs(os.path.dirname(os.path.join(ROOT, destino)), exist_ok=True)
    if fmt == 'webp':
        im.save(os.path.join(ROOT, destino), 'WEBP', quality=86)
    else:
        im.save(os.path.join(ROOT, destino), 'JPEG', quality=88)


# ---------- partes comuns das páginas ----------

HEAD = '''<!doctype html>
<html lang="pt-BR">
<head>
<!-- Google Tag Manager (GTM-5JBCLDPQ) -->
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-5JBCLDPQ"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{titulo}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="Blog da Giusto" href="{site}/blog/feed.xml">
<link rel="icon" type="image/png" href="/favicon.png?v=2">
<link rel="icon" href="/favicon.ico?v=2" sizes="48x48">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2">
<meta name="theme-color" content="#ffffff">
<meta property="og:type" content="{ogtype}">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="Giusto">
<meta property="og:title" content="{ogtitle}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{ogimg}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{extra}
{jsonld}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500&family=Fira+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300;1,400&display=swap">
<link rel="stylesheet" href="/cases/case.css">
<link rel="stylesheet" href="/blog/blog.css">
<script>window.va=window.va||function(){{(window.vaq=window.vaq||[]).push(arguments)}};</script>
<script defer src="/_vercel/insights/script.js"></script>
<script defer src="/eventos.js"></script>
</head>
<body class="{corpo}">
<div class="progress" aria-hidden="true"></div>
<header class="top"><div class="wrap">
  <a class="logo" href="/" aria-label="Giusto, início"><img src="/img/logo-xl.png" alt="giusto."></a>
  <a class="back" href="{voltar_href}">{voltar}</a>
</div></header>

<div class="pill" role="navigation" aria-label="Principal">
  <a class="sym" href="/" aria-label="Início"><img src="/img/simbolo-neg.png" alt=""></a>
  <nav>
    <a href="/#trabalhos">Trabalhos</a>
    <a href="/#ia">IA</a>
    <a href="/#servicos">Serviços</a>
    <a href="/#socios">Sócios</a>
    <a href="/blog" aria-current="page">Blog</a>
  </nav>
  <a class="cc" href="https://central.giusto.ag" target="_blank" rel="noopener"><span class="lock" aria-hidden="true"></span><span class="full">Central do Cliente</span><span class="short">Central</span></a>
  <a class="go" href="/#contato">Contato</a>
</div>
'''

FOOT = '''
<footer><div class="wrap">
  <img src="/img/logo-xl.png" alt="giusto.">
  <span class="motto">O mundo é dos justos<i>.</i></span>
  <span>© {ano} Giusto Estratégia e Comunicação</span>
  <div class="links"><a href="/blog">Blog</a><a href="/privacidade">Privacidade</a><a href="https://www.instagram.com/giusto.ag/" target="_blank" rel="noopener">Instagram</a><a href="https://www.linkedin.com/company/giusto-ag/" target="_blank" rel="noopener">LinkedIn</a></div>
</div></footer>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script src="https://cdn.jsdelivr.net/npm/lenis@1.1.13/dist/lenis.min.js"></script>
<script src="/blog/blog.js"></script>
</body>
</html>
'''

NEWS = '''
<section class="news" id="newsletter" aria-labelledby="news-h"><div class="wrap"><div class="news-box rv">
  <div>
    <div class="lbl dotted">Newsletter</div>
    <h2 id="news-h">Faro<span class="dot">.</span></h2>
    <p>Visão de mercado, cenários e decisões de negócio, assinada pelos sócios da Giusto. Chega no seu e-mail, sem excesso.</p>
  </div>
  <form class="news-form" data-news novalidate>
    <label for="news-email" class="lbl">Seu melhor e-mail</label>
    <div class="row"><input id="news-email" name="email" type="email" autocomplete="email" placeholder="nome@empresa.com.br" required><button type="submit">Quero receber</button></div>
    <small>Ao se inscrever, você concorda com a nossa <a href="/privacidade">política de privacidade</a>. Dá para sair a qualquer momento.</small>
  </form>
</div></div></section>
'''


def ld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=1).replace('</', '<\\/') + '\n</script>'


def autores_html(p, fotos=True):
    aa = [AUTORES[a] for a in p['autores']]
    imgs = ''.join(f'<img src="{e(a["foto"])}" alt="" width="40" height="40" loading="lazy">' for a in aa) if fotos else ''
    nomes = ', '.join(a['nome'] for a in aa[:-1]) + (' e ' if len(aa) > 1 else '') + aa[-1]['nome']
    return f'<span class="by"><span class="faces">{imgs}</span><span>{e(nomes)}</span></span>'


def card(p, grande=False):
    cls = 'card big rv' if grande else 'card rv'
    news = f'<span class="badge">Saiu na {e(p["newsletter"])}</span>' if p.get('newsletter') else ''
    return (f'<a class="{cls}" href="/blog/{e(p["slug"])}" data-cat="{e(p["categoria"])}">'
            f'<div class="img"><img src="/{e(p["capa"])}" alt="" width="1600" height="900" loading="{"eager" if grande else "lazy"}" decoding="async"></div>'
            f'<div class="txt"><div class="lbl"><span>{e(p["categoria"])}</span><span>{e(data_br(p["date"]))}</span>{news}</div>'
            f'<h{"2" if grande else "3"}>{e(p["title"])}</h{"2" if grande else "3"}>'
            f'<p>{e(p["descricao"])}</p>'
            f'<div class="foot">{autores_html(p)}<span class="lbl">{p["leitura"]} min de leitura</span></div></div></a>')


# ---------- página do artigo ----------

def artigo(p, posts):
    url = f'{SITE}/blog/{p["slug"]}'
    aa = [AUTORES[a] for a in p['autores']]
    graph = [
        {
            '@type': 'BlogPosting',
            '@id': url + '#artigo',
            'mainEntityOfPage': url,
            'headline': p['title'],
            'description': p['descricao'],
            'image': f'{SITE}/img/og/blog-{p["slug"]}.jpg',
            'datePublished': p['date'].isoformat(),
            'dateModified': str(p.get('atualizado') or p['date'].isoformat()),
            'inLanguage': 'pt-BR',
            'articleSection': p['categoria'],
            'keywords': ', '.join(p.get('tags', [])),
            'wordCount': p['palavras'],
            'author': [{'@type': 'Person', 'name': a['nome'], 'jobTitle': a['cargo'], 'url': SITE + '/#socios', 'worksFor': {'@id': SITE + '/#giusto'}} for a in aa],
            'publisher': {'@type': 'ProfessionalService', '@id': SITE + '/#giusto', 'name': 'Giusto Estratégia e Comunicação', 'url': SITE + '/', 'logo': SITE + '/img/logo-xl.png'},
            'isPartOf': {'@type': 'Blog', '@id': SITE + '/blog#blog', 'name': 'Blog da Giusto', 'url': SITE + '/blog'},
        },
        {
            '@type': 'BreadcrumbList',
            'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'Giusto', 'item': SITE + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': SITE + '/blog'},
                {'@type': 'ListItem', 'position': 3, 'name': p['title'], 'item': url},
            ],
        },
    ]
    if p.get('faq'):
        graph.append({'@type': 'FAQPage', '@id': url + '#faq', 'mainEntity': [
            {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in p['faq']]})
    extra = '\n'.join([
        f'<meta property="article:published_time" content="{p["date"].isoformat()}">',
        f'<meta property="article:section" content="{e(p["categoria"])}">',
        *[f'<meta property="article:author" content="{e(a["nome"])}">' for a in aa],
        *[f'<meta property="article:tag" content="{e(t)}">' for t in p.get('tags', [])],
    ])
    head = HEAD.format(titulo=e(f'{p["title"]} | Blog da Giusto'), desc=e(p['descricao']), url=url, site=SITE, ogtype='article',
                       ogtitle=e(p['title']), ogimg=f'{SITE}/img/og/blog-{p["slug"]}.jpg', extra=extra, jsonld=ld({'@context': 'https://schema.org', '@graph': graph}),
                       corpo='post', voltar_href='/blog', voltar='← Todos os artigos')

    resumo = ''
    if p.get('resumo'):
        resumo = '<aside class="tldr" aria-label="Em resumo"><div class="lbl dotted">Em resumo</div><ul>' + ''.join(f'<li>{e(r)}</li>' for r in p['resumo']) + '</ul></aside>'
    faq = ''
    if p.get('faq'):
        faq = ('<section class="faq" id="perguntas-frequentes" aria-labelledby="faq-h"><h2 id="faq-h">Perguntas frequentes</h2>'
               + ''.join(f'<details><summary>{e(f["q"])}</summary><p>{e(f["a"])}</p></details>' for f in p['faq']) + '</section>')
    toc_items = list(p['toc']) + ([('perguntas-frequentes', 'Perguntas frequentes')] if p.get('faq') else [])
    toc = '<nav class="toc" aria-label="Neste artigo"><div class="lbl">Neste artigo</div><ol>' + ''.join(f'<li><a href="#{e(i)}">{e(n)}</a></li>' for i, n in toc_items) + '</ol></nav>'
    share = (f'<div class="share"><div class="lbl">Compartilhar</div>'
             f'<a href="https://api.whatsapp.com/send/?text={e(p["title"] + " " + url)}" target="_blank" rel="noopener" data-share="whatsapp">WhatsApp</a>'
             f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={e(url)}" target="_blank" rel="noopener" data-share="linkedin">LinkedIn</a>'
             f'<button type="button" data-copy="{e(url)}">Copiar link</button></div>')
    autores_bloco = ''.join(
        f'<div class="author"><img src="{e(a["foto"])}" alt="{e(a["nome"])}, sócio da Giusto" width="72" height="72" loading="lazy"><div><b>{e(a["nome"])}</b><span>{e(a["cargo"])}</span></div></div>'
        for a in aa)
    news = f'<span class="badge">Saiu na {e(p["newsletter"])}</span>' if p.get('newsletter') else ''
    tags = '<div class="tags">' + ''.join(f'<span>{e(t)}</span>' for t in p.get('tags', [])) + '</div>' if p.get('tags') else ''

    # a capa tipográfica gerada só aparece nos cards e no compartilhamento; no artigo, só capa de verdade (foto/ilustração)
    capa_html = (f'<figure class="p-cover"><div class="wrap"><img src="/{e(p["capa"])}" alt="{e(p.get("capa_alt", ""))}" fetchpriority="high"></div></figure>'
                 if p['capa_propria'] else '')
    rel = [q for q in posts if q['slug'] != p['slug'] and q['categoria'] == p['categoria']]
    rel += [q for q in posts if q['slug'] != p['slug'] and q not in rel]
    rel = rel[:3]
    relacionados = ''
    if rel:
        relacionados = ('<section class="more"><div class="wrap"><div class="more-head"><div class="lbl dotted">Continue lendo</div><a class="lbl" href="/blog">Ver todos →</a></div>'
                        f'<div class="grid">{"".join(card(q) for q in rel)}</div></div></section>')

    body = f'''
<main>
  <article>
    <header class="p-head"><div class="wrap">
      <nav class="crumbs lbl" aria-label="Você está em"><a href="/">Giusto</a><span>/</span><a href="/blog">Blog</a><span>/</span><a href="/blog?categoria={e(p["categoria"])}">{e(p["categoria"])}</a></nav>
      <h1>{e(p["title"])}</h1>
      <p class="dek">{e(p["descricao"])}</p>
      <div class="meta">{autores_html(p)}<span class="lbl"><time datetime="{p["date"].isoformat()}">{e(data_br(p["date"]))}</time></span><span class="lbl">{p["leitura"]} min de leitura</span>{news}</div>
    </div></header>

    {capa_html}

    <div class="wrap"><div class="p-grid">
      <aside class="p-side">{toc}{share}</aside>
      <div class="p-body">
        {resumo}
        <div class="prose">
{p["html"]}
        </div>
        {faq}
        {tags}
        <div class="authors"><div class="lbl">Quem escreve</div>{autores_bloco}</div>
        <a class="cta" href="{WA}" target="_blank" rel="noopener"><span><small class="lbl">Fale com a Giusto</small>Quer levar essa conversa para o seu negócio?</span><i>→</i></a>
      </div>
    </div></div>
  </article>
{NEWS}
{relacionados}
</main>
'''
    return head + body + FOOT.format(ano=datetime.date.today().year)


# ---------- página inicial do blog ----------

def indice(posts):
    url = f'{SITE}/blog'
    graph = [
        {'@type': 'Blog', '@id': url + '#blog', 'name': 'Blog da Giusto', 'url': url, 'inLanguage': 'pt-BR',
         'description': 'Artigos dos sócios da Giusto sobre marca, negócios, digital e inteligência artificial.',
         'publisher': {'@id': SITE + '/#giusto'},
         'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': f'{SITE}/blog/{p["slug"]}', 'datePublished': p['date'].isoformat()} for p in posts]},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Giusto', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': url}]},
    ]
    desc = 'Artigos dos sócios da Giusto sobre marca, negócios, marketing digital, SEO e inteligência artificial, para quem decide.'
    head = HEAD.format(titulo='Blog · Marca, negócios, digital e IA | Giusto', desc=e(desc), url=url, site=SITE, ogtype='website',
                       ogtitle='Blog da Giusto', ogimg=f'{SITE}/img/og/blog.jpg', extra='', jsonld=ld({'@context': 'https://schema.org', '@graph': graph}),
                       corpo='blog', voltar_href='/#contato', voltar='Fale com a gente →')
    usadas = [c for c in CATEGORIAS if any(p['categoria'] == c for p in posts)]
    chips = '<button type="button" class="on" data-f="">Todos</button>' + ''.join(f'<button type="button" data-f="{e(c)}">{e(c)}</button>' for c in usadas)
    destaque, resto = posts[0], posts[1:]
    body = f'''
<main>
  <section class="b-head"><div class="wrap">
    <div class="lbl dotted">Blog da Giusto</div>
    <h1>Ideias para quem decide<span class="dot">.</span></h1>
    <p>Marca, negócios, digital e IA, escritos pelos sócios da agência. O que a gente vê no dia a dia dos clientes, sem enrolação.</p>
  </div></section>

  <section class="b-feat"><div class="wrap">{card(destaque, grande=True)}</div></section>

  <section class="b-list"><div class="wrap">
    <div class="filters" role="group" aria-label="Filtrar por assunto">{chips}</div>
    <div class="grid" id="lista">{"".join(card(p) for p in resto)}</div>
    <p class="empty lbl" hidden>Nenhum artigo neste assunto ainda.</p>
  </div></section>
{NEWS}
</main>
'''
    return head + body + FOOT.format(ano=datetime.date.today().year)


def feed(posts):
    agora = datetime.datetime.now(datetime.timezone.utc).strftime('%a, %d %b %Y %H:%M:%S +0000')
    itens = ''
    for p in posts:
        dt = datetime.datetime.combine(p['date'], datetime.time(9, 0), datetime.timezone(datetime.timedelta(hours=-3)))
        autores = ', '.join(AUTORES[a]['nome'] for a in p['autores'])
        itens += (f'  <item>\n    <title>{e(p["title"])}</title>\n    <link>{SITE}/blog/{p["slug"]}</link>\n    <guid isPermaLink="true">{SITE}/blog/{p["slug"]}</guid>\n'
                  f'    <pubDate>{dt.strftime("%a, %d %b %Y %H:%M:%S %z")}</pubDate>\n    <category>{e(p["categoria"])}</category>\n'
                  f'    <dc:creator>{e(autores)}</dc:creator>\n    <description>{e(p["descricao"])}</description>\n  </item>\n')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">\n<channel>\n'
            f'  <title>Blog da Giusto</title>\n  <link>{SITE}/blog</link>\n  <description>Marca, negócios, digital e IA, pelos sócios da Giusto.</description>\n'
            f'  <language>pt-BR</language>\n  <lastBuildDate>{agora}</lastBuildDate>\n  <atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml"/>\n'
            + itens + '</channel>\n</rss>\n')


def main():
    posts = ler_posts()
    if not posts:
        sys.exit('Nenhum artigo publicado em _fonte/blog/')
    os.makedirs(os.path.join(ROOT, 'blog'), exist_ok=True)
    for p in posts:
        if not p['capa_propria']:
            capa(p, 1600, 900, p['capa'], 'webp')
        capa(p, 1200, 630, f'img/og/blog-{p["slug"]}.jpg', 'jpg')
        open(os.path.join(ROOT, 'blog', p['slug'] + '.html'), 'w', encoding='utf-8').write(artigo(p, posts))
        print('ok blog/' + p['slug'])
    # imagem de compartilhamento da página inicial do blog
    capa({'title': 'Ideias para quem decide.', 'categoria': 'Negócios', 'slug': 'blog'}, 1200, 630, 'img/og/blog.jpg', 'jpg')
    open(os.path.join(ROOT, 'blog', 'index.html'), 'w', encoding='utf-8').write(indice(posts))
    open(os.path.join(ROOT, 'blog', 'feed.xml'), 'w', encoding='utf-8').write(feed(posts))
    print('ok blog/index e feed.xml')
    sys.path.insert(0, os.path.join(ROOT, '_fonte'))
    import gerar_cases
    gerar_cases.sitemap([c for c in gerar_cases.DATA['cases'] if c.get('publicado', True)])


if __name__ == '__main__':
    main()
