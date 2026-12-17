#!/usr/bin/env python3
"""Static generator for sebastianortegon.com (blog + resources).

Usage:  python3 tools/build.py          # HTML pages, sitemap and home data
        python3 tools/build.py --pdf    # also rebuild the resource PDFs (needs reportlab)

Content lives in content/posts/<id>.<lang>.md and content/resources/<id>.<lang>.md.
"""
import html
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.sebastianortegon.com"
LANGS = ("en", "es")
RESOURCE_ORDER = [
    "ecommerce-migration-seo", "ad-budget-roas-template", "shopify-launch-30-days",
    "marketing-team-audit", "peak-season-calendar", "geo-ai-answers-guide",
]
CATEGORIES = {
    "ai": {"en": "AI & search", "es": "IA y búsqueda"},
    "ecommerce": {"en": "Ecommerce", "es": "Ecommerce"},
    "ads": {"en": "Paid media", "es": "Pauta digital"},
    "marketplaces": {"en": "Marketplaces", "es": "Marketplaces"},
    "retro": {"en": "Retrospectives", "es": "Retrospectivas"},
}
MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
}
T = {
    "en": {
        "role": "Growth Consultant", "home": "Home", "blog": "Blog", "resources": "Free resources",
        "blog_title": "Blog", "all": "All", "latest": "Latest", "all_posts": "All articles",
        "blog_sub": "Notes on ecommerce, marketplaces, paid media and AI search, from 10 years of growth work.",
        "read": "Read the article", "by": "By", "back": "Back to the blog",
        "cta_title": "Free resource", "cta_btn": "Get it free",
        "contact_title": "Looking to grow your online sales?", "contact_btn": "Contact me",
        "other": "Leer en español",
    },
    "es": {
        "role": "Consultor de Crecimiento", "home": "Inicio", "blog": "Blog", "resources": "Recursos gratuitos",
        "blog_title": "Blog", "all": "Todos", "latest": "Lo más nuevo", "all_posts": "Todos los artículos",
        "blog_sub": "Notas sobre ecommerce, marketplaces, pauta digital y búsqueda con IA, desde 10 años de trabajo en crecimiento.",
        "read": "Leer el artículo", "by": "Por", "back": "Volver al blog",
        "cta_title": "Recurso gratuito", "cta_btn": "Descárgalo gratis",
        "contact_title": "¿Buscas aumentar tus ventas online?", "contact_btn": "Escríbeme",
        "other": "Read in English",
    },
}


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def esc(text):
    return html.escape(text, quote=True)


def inline(text):
    text = esc(text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
                  r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def md_to_html(body):
    out, items = [], []

    def flush():
        if items:
            out.append("<ul>" + "".join("<li>%s</li>" % i for i in items) + "</ul>")
            del items[:]

    for line in body.splitlines():
        line = line.rstrip()
        if line.startswith("- "):
            items.append(inline(line[2:]))
            continue
        flush()
        if not line:
            continue
        if line.startswith("## "):
            out.append("<h2>%s</h2>" % inline(line[3:]))
        else:
            out.append("<p>%s</p>" % inline(line))
    flush()
    return "\n".join(out)


def front_matter(text):
    meta = {}
    if text.startswith("---"):
        _, head, text = text.split("---", 2)
        for line in head.strip().splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, text.strip()


def fmt_date(iso, lang):
    y, m, d = [int(x) for x in iso.split("-")]
    mon = MONTHS[lang][m - 1]
    return "%s %d, %d" % (mon, d, y) if lang == "en" else "%d %s %d" % (d, mon, y)


def load_posts():
    posts = {}
    folder = os.path.join(ROOT, "content", "posts")
    for name in sorted(os.listdir(folder)):
        m = re.match(r"(.+)\.(en|es)\.md$", name)
        if not m:
            continue
        meta, body = front_matter(read(os.path.join(folder, name)))
        meta["html"] = md_to_html(body)
        meta["url"] = "/%s/blog/%s/" % (m.group(2), meta["slug"])
        posts.setdefault(m.group(1), {})[m.group(2)] = meta
    ordered = sorted(posts.items(), key=lambda kv: (kv[1]["en"]["date"], kv[0]), reverse=True)
    return ordered


def load_resources():
    res = []
    folder = os.path.join(ROOT, "content", "resources")
    for rid in RESOURCE_ORDER:
        entry = {"id": rid}
        for lang in LANGS:
            lines = [l for l in read(os.path.join(folder, "%s.%s.md" % (rid, lang))).splitlines() if l.strip()]
            entry[lang] = {
                "title": lines[0][2:].strip(),
                "desc": lines[1].strip("* "),
                "file": "/assets/resources/%s-%s.pdf" % (rid, lang),
            }
        res.append(entry)
    return res


def page(lang, title, desc, path, alt_path, main, extra_head=""):
    t = T[lang]
    other = "es" if lang == "en" else "en"
    return """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title}</title>
<meta name="description" content="{desc}" />
<link rel="canonical" href="{site}{path}" />
<link rel="alternate" hreflang="{lang}" href="{site}{path}" />
<link rel="alternate" hreflang="{other}" href="{site}{alt}" />
<link rel="icon" href="/assets/favicon/favicon.ico" sizes="any" />
<link rel="apple-touch-icon" href="/assets/favicon/apple-touch-icon.png" />
<meta property="og:type" content="article" />
<meta property="og:title" content="{title}" />
<meta property="og:description" content="{desc}" />
<meta property="og:url" content="{site}{path}" />
<meta property="og:image" content="{site}/assets/og/og-image.jpg" />
<link rel="stylesheet" href="/assets/blog.css" />{extra_head}
</head>
<body>
<header class="topbar">
  <a class="brand" href="/#{lang}"><img src="/assets/img/profile.jpeg" alt="" /><span><strong>Sebastian Ortegon</strong><small>{role}</small></span></a>
  <nav>
    <a href="/#{lang}">{home}</a>
    <a href="/{lang}/blog/">{blog}</a>
    <a href="/?r=1#{lang}">{resources}</a>
    <a class="lang" href="{alt}" hreflang="{other}">{other_up}</a>
  </nav>
</header>
<main>
{main}
</main>
<footer class="foot">
  <div class="contact-cta"><p>{contact_title}</p><a class="btn primary" href="mailto:sebastianortegon@gmail.com">{contact_btn}</a></div>
  <p class="copy">Sebastian Ortegon · {role}</p>
</footer>
</body>
</html>
""".format(lang=lang, other=other, other_up=other.upper(), title=esc(title), desc=esc(desc),
           site=SITE, path=path, alt=alt_path, main=main, extra_head=extra_head, role=t["role"],
           home=t["home"], blog=t["blog"], resources=t["resources"],
           contact_title=t["contact_title"], contact_btn=t["contact_btn"])


def card(post, lang, featured=False):
    t = T[lang]
    cat = CATEGORIES[post["category"]][lang]
    return """<article class="card{feat}" data-cat="{catid}">
  <span class="tag">{cat}</span>
  <h3><a href="{url}">{title}</a></h3>
  <p>{excerpt}</p>
  <div class="meta">{by} Sebastian Ortegon · <time datetime="{iso}">{date}</time></div>
  {more}
</article>""".format(feat=" featured" if featured else "", catid=post["category"], cat=esc(cat),
                     url=post["url"], title=esc(post["title"]), excerpt=esc(post["excerpt"]),
                     by=t["by"], iso=post["date"], date=fmt_date(post["date"], lang),
                     more='<a class="more" href="%s">%s →</a>' % (post["url"], t["read"]) if featured else "")


def build_blog(posts, resources):
    res_by_id = {r["id"]: r for r in resources}
    urls = []
    for lang in LANGS:
        t = T[lang]
        other = "es" if lang == "en" else "en"
        localized = [p[lang] for _, p in posts]
        cats = []
        for p in localized:
            if p["category"] not in cats:
                cats.append(p["category"])
        chips = '<button class="chip active" data-cat="all">%s</button>' % t["all"] + "".join(
            '<button class="chip" data-cat="%s">%s</button>' % (c, esc(CATEGORIES[c][lang])) for c in cats)
        main = """<section class="blog-head">
  <h1>{title}</h1>
  <p class="sub">{sub}</p>
</section>
<section class="blog-latest">
  <h2 class="label">{latest}</h2>
  {featured}
</section>
<section class="blog-all">
  <h2 class="label">{all_posts}</h2>
  <div class="chips" id="chips">{chips}</div>
  <div class="grid" id="grid">
{cards}
  </div>
</section>
<script>
(function(){{
  var chips = document.getElementById('chips'), grid = document.getElementById('grid');
  chips.addEventListener('click', function(e){{
    var b = e.target.closest('button[data-cat]'); if (!b) return;
    var cat = b.getAttribute('data-cat');
    chips.querySelectorAll('button').forEach(function(x){{ x.classList.toggle('active', x === b); }});
    grid.querySelectorAll('.card').forEach(function(c){{
      c.style.display = (cat === 'all' || c.getAttribute('data-cat') === cat) ? '' : 'none';
    }});
  }});
  try {{ localStorage.setItem('site_lang', '{lang}'); }} catch(e){{}}
}})();
</script>""".format(title=t["blog_title"], sub=esc(t["blog_sub"]), latest=t["latest"],
                    featured=card(localized[0], lang, True), all_posts=t["all_posts"], chips=chips,
                    cards="\n".join(card(p, lang) for p in localized), lang=lang)
        path = "/%s/blog/" % lang
        write(os.path.join(ROOT, lang, "blog", "index.html"),
              page(lang, "%s — Sebastian Ortegon" % t["blog_title"], t["blog_sub"], path,
                   "/%s/blog/" % other, main))
        urls.append(path)

        for _, pair in posts:
            post, alt = pair[lang], pair[other]
            res = res_by_id.get(post.get("resource", ""))
            cta = ""
            if res:
                cta = """<aside class="res-cta">
  <span class="tag">{cta_title}</span>
  <h3>{title}</h3>
  <p>{desc}</p>
  <a class="btn primary" href="/?r={rid}#{lang}">{btn}</a>
</aside>""".format(cta_title=t["cta_title"], title=esc(res[lang]["title"]), desc=esc(res[lang]["desc"]),
                   rid=res["id"], lang=lang, btn=t["cta_btn"])
            main = """<article class="post">
  <a class="crumb" href="/{lang}/blog/">← {back}</a>
  <span class="tag">{cat}</span>
  <h1>{title}</h1>
  <div class="meta">{by} Sebastian Ortegon · <time datetime="{iso}">{date}</time></div>
  <div class="body">
{html}
  </div>
  {cta}
</article>
<script>try {{ localStorage.setItem('site_lang', '{lang}'); }} catch(e){{}}</script>""".format(
                lang=lang, back=t["back"], cat=esc(CATEGORIES[post["category"]][lang]),
                title=esc(post["title"]), by=t["by"], iso=post["date"],
                date=fmt_date(post["date"], lang), html=post["html"], cta=cta)
            ld = json.dumps({
                "@context": "https://schema.org", "@type": "BlogPosting", "headline": post["title"],
                "datePublished": post["date"], "inLanguage": lang,
                "author": {"@type": "Person", "name": "Sebastian Ortegon", "url": SITE + "/"},
                "mainEntityOfPage": SITE + post["url"], "description": post["excerpt"],
            }, ensure_ascii=False)
            write(os.path.join(ROOT, lang, "blog", post["slug"], "index.html"),
                  page(lang, "%s — Sebastian Ortegon" % post["title"], post["excerpt"], post["url"],
                       alt["url"], main, '\n<script type="application/ld+json">%s</script>' % ld))
            urls.append(post["url"])
    return urls


def build_home_data(posts, resources):
    data = {
        "resources": resources,
        "posts": [{"en": {k: p["en"][k] for k in ("title", "excerpt", "url", "date", "category")},
                   "es": {k: p["es"][k] for k in ("title", "excerpt", "url", "date", "category")}}
                  for _, p in posts[:3]],
        "categories": CATEGORIES,
    }
    block = "<!-- SITE_DATA:START -->\n<script>window.SITE_DATA = %s;</script>\n<!-- SITE_DATA:END -->" % (
        json.dumps(data, ensure_ascii=False))
    path = os.path.join(ROOT, "index.html")
    src = read(path)
    new, n = re.subn(r"<!-- SITE_DATA:START -->.*?<!-- SITE_DATA:END -->", lambda _: block, src, flags=re.S)
    if n != 1:
        sys.exit("index.html: SITE_DATA markers not found")
    write(path, new)


def build_sitemap(urls):
    items = "".join("  <url><loc>%s%s</loc></url>\n" % (SITE, u) for u in ["/"] + urls)
    write(os.path.join(ROOT, "sitemap.xml"),
          '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % items)


def build_pdfs():
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

    ink, muted, accent = HexColor("#17171a"), HexColor("#6b6b6f"), HexColor("#d98f13")
    base = dict(fontName="Helvetica", fontSize=10, leading=14, textColor=ink)
    st = {
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=21, leading=25, textColor=ink),
        "sub": ParagraphStyle("sub", fontName="Helvetica-Bold", fontSize=11.5, leading=15,
                              textColor=accent, spaceBefore=6),
        "by": ParagraphStyle("by", fontName="Helvetica", fontSize=9, leading=12, textColor=muted,
                             spaceBefore=4, spaceAfter=4),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=ink,
                             spaceBefore=12, spaceAfter=3),
        "p": ParagraphStyle("p", spaceBefore=3, **base),
        "li": ParagraphStyle("li", leftIndent=16, bulletIndent=3, spaceBefore=2.5, **base),
    }

    def rl(text):
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(muted)
        canvas.drawString(0.8 * inch, 0.5 * inch, "sebastianortegon.com")
        canvas.drawRightString(letter[0] - 0.8 * inch, 0.5 * inch, str(doc.page))
        canvas.restoreState()

    folder = os.path.join(ROOT, "content", "resources")
    for rid in RESOURCE_ORDER:
        for lang in LANGS:
            lines = [l.rstrip() for l in read(os.path.join(folder, "%s.%s.md" % (rid, lang))).splitlines() if l.strip()]
            story = [Paragraph(rl(lines[0][2:]), st["h1"]), Paragraph(rl(lines[1].strip("*")), st["sub"]),
                     Paragraph(rl(lines[2]), st["by"]),
                     HRFlowable(width="100%", thickness=1.2, color=accent, spaceBefore=4, spaceAfter=6)]
            pending = None
            for line in lines[3:]:
                if line.startswith("## "):
                    pending = Paragraph(rl(line[3:]), st["h2"])
                    continue
                if line.startswith("- [ ] "):
                    flow = Paragraph('<bullet><font name="ZapfDingbats" size="9">o</font></bullet>' + rl(line[6:]), st["li"])
                elif line.startswith("- "):
                    flow = Paragraph(rl(line[2:]), st["li"], bulletText="\u2022")
                else:
                    flow = Paragraph(rl(line), st["p"])
                if pending is not None:
                    story.append(KeepTogether([pending, flow]))
                    pending = None
                else:
                    story.append(flow)
            out = os.path.join(ROOT, "assets", "resources", "%s-%s.pdf" % (rid, lang))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            SimpleDocTemplate(out, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch,
                              topMargin=0.75 * inch, bottomMargin=0.8 * inch, title=lines[0][2:],
                              author="Sebastián Ortegón").build(story, onFirstPage=footer, onLaterPages=footer)


def main():
    posts, resources = load_posts(), load_resources()
    urls = build_blog(posts, resources)
    build_home_data(posts, resources)
    build_sitemap(urls)
    if "--pdf" in sys.argv:
        build_pdfs()
    print("built %d posts x %d languages, %d resources" % (len(posts), len(LANGS), len(resources)))


if __name__ == "__main__":
    main()
