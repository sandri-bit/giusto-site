# Site da Giusto (giusto.ag)

Site estático, publicado na Vercel a partir da branch `main`.

- Origem do layout: artifact do Dan no Claude ("Giusto Proposta 2"). As imagens ficam também em
  `G:\Drives compartilhados\Giusto Clientes\Giusto\Site\Novo site 2026\giusto-site`.
- Contato só por WhatsApp (sem formulário).

## Ajustes feitos para publicar (refazer ao trazer uma nova versão do artifact)
1. Cabeçalho completo no topo do `index.html`: título, descrição, favicon, prévia de compartilhamento (`img/og-capa.jpg`).
2. Linha `<meta name="claude:...">` e o `<title>` "Giusto Proposta 2" removidos.
3. Bloco `<style>` "Ajustes do site publicado": cards com página própria levam a `cases/<slug>`; card com classe `off` (hoje, Vida de Sorte) fica sem clique. O aviso "Nesta proposta..." foi retirado do script.

## Páginas de case
- Cada case é `cases/<slug>.html`, gerado por `python _fonte/gerar_cases.py` a partir de `_fonte/cases.json` (texto, números e blocos de imagem/vídeo). Não editar os HTML de `cases/` à mão: mudar o JSON e gerar de novo.
- Estilo e efeitos compartilhados: `cases/case.css` e `cases/case.js` (mesma identidade da home).
- Imagens em `img/cases/<slug>/` (.webp, lado maior até 2400 px); vídeos em `video/cases/<slug>/` (.mp4 H.264, até 30 s, com pôster .webp de mesmo nome).
- Tipos de bloco: `title`, `full`, `duo`, `trio`, `mosaic`, `track` (faixa horizontal, fora de uso), `reels` (celular plano), `video`, `feed` (carrossel que passa para o lado num celular plano), `screen` (apresentação passando num monitor de traço fino), `stats`, `quote`. Imagens aparecem sempre inteiras, sem corte.
- Para publicar um case novo: incluir no JSON, rodar o gerador e ligar o card da home ao `cases/<slug>`.
- `_fonte/` não vai para o site (`.vercelignore`).

## Blog
- Endereços: `giusto.ag/blog` (lista) e `giusto.ag/blog/<slug>` (artigo). Feed RSS em `/blog/feed.xml`.
- Cada artigo é um arquivo Markdown em `_fonte/blog/` com cabeçalho (title, slug, date, autores, categoria, descricao, resumo, tags, faq, newsletter opcional, capa opcional, `publicado: false` para esconder).
- Gerar: `python _fonte/gerar_blog.py`. Ele monta `blog/*.html`, o feed, as capas tipográficas (`img/blog/<slug>.webp`), as imagens de compartilhamento (`img/og/blog-<slug>.jpg`) e atualiza o `sitemap.xml`. Não editar os HTML de `blog/` à mão.
- Autores (os três sócios) e categorias (Negócios, Marca, Digital, IA) ficam no topo do `gerar_blog.py`.
- SEO de cada artigo: título "Título | Blog da Giusto", descrição até ~155 caracteres, canonical, Open Graph de artigo, JSON-LD BlogPosting + BreadcrumbList + FAQPage, um H1, resumo no início e perguntas frequentes no fim.
- Estilo: `/cases/case.css` (base) + `/blog/blog.css`; script em `/blog/blog.js`.
- Newsletter: o formulário só grava quando o `<form data-news>` tiver `data-endpoint`; sem ele, avisa "Inscrições abrem em breve".

## SEO
- `robots.txt` e `sitemap.xml` ficam na raiz e são gerados pelo mesmo `python _fonte/gerar_cases.py` (home, cases publicados e privacidade). Rodar de novo sempre que entrar ou sair um case.
- Título da aba dos cases: "Título · Tipo para Cliente | Giusto", montado pelo gerador a partir de `cat` e `client` do JSON.
- Cada case leva dados estruturados (CreativeWork + BreadcrumbList); a home leva os da agência (ProfessionalService: endereço, telefone, sócios, redes). Ao mudar endereço, telefone ou sócios, atualizar o bloco `application/ld+json` do `index.html`.
- A frase de abertura da home (`#stmt`) é o H1 da página; não deve haver outro H1 na home.
- Endereços antigos do site no Wix que ainda aparecem no Google (lista do Search Console em 12/12/2026) redirecionam de forma permanente (301/308) no `vercel.json`, para as páginas novas equivalentes. Não remover.

## IndexNow
- A cada publicação em produção, o GitHub Action `.github/workflows/indexnow.yml` envia as URLs do `sitemap.xml` ao IndexNow (Bing e outros). O Google não usa o IndexNow; para ele vale o sitemap no Search Console.
- A chave fica no arquivo `8576ae5fd1c2e56b2c2d5afc54a109cd.txt` na raiz. **Não remover nem trocar**, e levar junto em qualquer site novo neste domínio.
