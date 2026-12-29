#!/usr/bin/env python3
"""Builds the static aios.orqoyin.uz site into ../public in three languages:
Khorezmian at /, Uzbek at /uz/, Turkmen at /tk/. No JavaScript, cookies, analytics or
outside requests: fonts and images are served from the site itself.
  python3 build.py            (release.json holds the current ISO's name, size and SHA-256)"""
import html, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strings import S

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "public")
SITE = "https://aios.orqoyin.uz"
LANGS = [("xo", "", "uz-x-xorazm"), ("uz", "uz/", "uz-Latn"), ("tk", "tk/", "tk")]
IDX = {"xo": 0, "uz": 1, "tk": 2}
REL = json.load(open(os.path.join(HERE, "release.json"), encoding="utf-8"))
PAGES = [("index", "nav_home"), ("download", "nav_download"), ("updates", "nav_updates"), ("help", "nav_help")]


def t(key, lang, esc=True):
    s = S[key][IDX[lang]]
    return html.escape(s) if esc else s


def url(lang_prefix, page):
    return "/" + lang_prefix + ("" if page == "index" else page + "/")


def layout(lang, prefix, page, title, desc, body):
    code = dict((l, c) for l, _, c in LANGS)[lang]
    nav = "".join(f'<a href="{url(prefix, p)}"{" aria-current=page" if p == page else ""}>{t(k, lang)}</a>' for p, k in PAGES)
    langs = "".join(f'<a href="{url(pf, page)}" hreflang="{c}" lang="{c}"{" aria-current=true" if l == lang else ""}>{t("lang_name", l)}</a>'
                    for l, pf, c in LANGS)
    alt = "".join(f'<link rel="alternate" hreflang="{c}" href="{SITE}{url(pf, page)}">' for l, pf, c in LANGS)
    return f"""<!DOCTYPE html>
<html lang="{code}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#08112a">
<link rel="icon" href="/img/favicon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="/img/aios-180.png">
<link rel="preload" href="/fonts/plex-sans-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css">
{alt}
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:image" content="{SITE}/img/og.png">
</head>
<body>
<a class="skip" href="#main">{t("skip", lang)}</a>
<header class="top"><div class="wrap">
<a class="brand" href="{url(prefix, 'index')}"><img src="/img/aios-64.png" alt="" width="32" height="32">AIOS</a>
<nav class="main" aria-label="AIOS">{nav}</nav>
<div class="langs">{langs}</div>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
<span><img src="/img/aios-64.png" alt="">{t("footer_made", lang)}</span>
<span>{t("footer_free", lang)}</span>
</div></footer>
</body>
</html>
"""


def card(title, text, dot=True):
    return f'<div class="card"><h3>{"<span class=dot></span>" if dot else ""}{title}</h3><p>{text}</p></div>'


def home(lang, prefix):
    feats = "".join(card(t(f"f{i}_t", lang), t(f"f{i}_d", lang)) for i in range(1, 7))
    body = f"""<section class="hero"><div class="wrap">
<div class="kicker">{t("hero_kicker", lang)} · {html.escape(REL["debian"])}</div>
<h1>{t("hero_title", lang)}</h1>
<p>{t("hero_text", lang)}</p>
<div class="buttons"><a class="btn primary" href="{url(prefix, 'download')}">{t("cta_download", lang)}</a>
<a class="btn ghost" href="#why">{t("cta_learn", lang)}</a></div>
</div></section>
<section id="why"><div class="wrap"><h2>{t("f_title", lang)}</h2><div class="grid">{feats}</div></div></section>
<section class="band"><div class="wrap"><div class="grid">
{card(t("try_t", lang), t("try_d", lang), False)}
{card(t("req_t", lang), t("req_d", lang), False)}
</div></div></section>"""
    return layout(lang, prefix, "index", t("title_home", lang, False), t("desc_home", lang, False), body)


def download(lang, prefix):
    iso = REL.get("iso")
    if iso:
        top = f"""<dl class="facts">
<dt>{t("dl_version", lang)}</dt><dd>AIOS {html.escape(REL["version"])}</dd>
<dt>{t("dl_base", lang)}</dt><dd>{html.escape(REL["debian"])}</dd>
<dt>{t("dl_size", lang)}</dt><dd>{html.escape(REL["size"])}</dd>
<dt>{t("dl_date", lang)}</dt><dd>{html.escape(REL["date"])}</dd>
<dt>SHA-256</dt><dd>{html.escape(REL["sha256"])}</dd>
</dl>
<div class="buttons"><a class="btn primary" href="/download/{html.escape(iso)}">{t("dl_button", lang)}</a>
<a class="btn ghost" style="color:var(--ink)" href="/download/SHA256SUMS">SHA256SUMS</a>
<a class="btn ghost" style="color:var(--ink)" href="/download/SHA256SUMS.sig">SHA256SUMS.sig</a></div>"""
    else:
        top = f'<p class="notice">{t("dl_soon", lang)}</p><div class="buttons"><a class="btn primary" aria-disabled="true">{t("dl_button", lang)}</a></div>'
    fpr = html.escape(REL.get("key_fingerprint") or t("key_pending", lang, False))
    isoname = html.escape(iso or "aios-1-amd64.iso")
    body = f"""<div class="page-head"><div class="wrap"><h1>{t("title_download", lang)}</h1><p>{t("dl_intro", lang)}</p></div></div>
<section><div class="wrap">{top}</div></section>
<section style="padding-top:0"><div class="wrap grid">
<div class="card"><h3>1. {t("verify_t", lang)}</h3><p>{t("verify_d", lang)}</p>
<pre>gpg --keyserver hkps://keys.openpgp.org --recv-keys {fpr if REL.get("key_fingerprint") else "FINGERPRINT"}
gpg --verify SHA256SUMS.sig SHA256SUMS
sha256sum -c --ignore-missing SHA256SUMS</pre><p>{t("verify_ok", lang)}</p></div>
<div class="card"><h3>2. {t("usb_t", lang)}</h3><p>{t("usb_d", lang)}</p>
<pre>sudo dd if={isoname} of=/dev/sdX bs=4M status=progress oflag=sync</pre></div>
<div class="card"><h3>3. {t("boot_t", lang)}</h3><p>{t("boot_d", lang)}</p></div>
<div class="card"><h3>{t("req_t", lang)}</h3><p>{t("req_d", lang)}</p></div>
<div class="card"><h3>{t("key_t", lang)}</h3><p>{t("key_d", lang)}</p><pre>{fpr}</pre></div>
</div></section>"""
    return layout(lang, prefix, "download", t("title_download", lang, False) + " · AIOS", t("dl_intro", lang, False), body)


def updates(lang, prefix):
    cards = "".join(card(t(f"up{i}_t", lang), t(f"up{i}_d", lang)) for i in range(1, 5))
    body = f"""<div class="page-head"><div class="wrap"><h1>{t("title_updates", lang)}</h1><p>{t("up_intro", lang)}</p></div></div>
<section><div class="wrap"><div class="grid">{cards}</div></div></section>
<section style="padding-top:0"><div class="wrap grid">
<div class="card"><h3>{t("up5_t", lang)}</h3><p>{t("up5_d", lang)}</p><pre>sudo aios-release-upgrade forky</pre></div>
<div class="card"><h3>{t("repo_t", lang)}</h3><p>{t("repo_d", lang)}</p><pre>/etc/apt/sources.list.d/aios.sources
URIs: {SITE}/debian</pre></div>
</div></section>"""
    return layout(lang, prefix, "updates", t("title_updates", lang, False) + " · AIOS", t("up_intro", lang, False), body)


def helppage(lang, prefix):
    qa = "".join(f"<details><summary>{t(f'q{i}', lang)}</summary><p>{t(f'a{i}', lang)}</p></details>" for i in range(1, 6))
    body = f"""<div class="page-head"><div class="wrap"><h1>{t("title_help", lang)}</h1></div></div>
<section><div class="wrap" style="max-width:820px">{qa}</div></section>"""
    return layout(lang, prefix, "help", t("title_help", lang, False) + " · AIOS", t("q1", lang, False), body)


def notfound(lang, prefix):
    body = f"""<div class="page-head"><div class="wrap"><h1>{t("title_404", lang)}</h1><p>{t("text_404", lang)}</p>
<div class="buttons"><a class="btn primary" href="{url(prefix, 'index')}">{t("nav_home", lang)}</a></div></div></div>"""
    return layout(lang, prefix, "index", t("title_404", lang, False) + " · AIOS", t("text_404", lang, False), body)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    if os.path.isdir(OUT):
        for name in os.listdir(OUT):               # keep download/ and debian/ if they sit here
            if name in ("download", "debian"):
                continue
            p = os.path.join(OUT, name)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for lang, prefix, _ in LANGS:
        base = os.path.join(OUT, prefix)
        write(os.path.join(base, "index.html"), home(lang, prefix))
        write(os.path.join(base, "download", "index.html"), download(lang, prefix))
        write(os.path.join(base, "updates", "index.html"), updates(lang, prefix))
        write(os.path.join(base, "help", "index.html"), helppage(lang, prefix))
        write(os.path.join(base, "404.html"), notfound(lang, prefix))
    shutil.copy(os.path.join(HERE, "site.css"), os.path.join(OUT, "site.css"))
    shutil.copytree(os.path.join(HERE, "assets", "fonts"), os.path.join(OUT, "fonts"))
    shutil.copytree(os.path.join(HERE, "assets", "img"), os.path.join(OUT, "img"))
    write(os.path.join(OUT, "robots.txt"), "User-agent: *\nAllow: /\nSitemap: " + SITE + "/sitemap.xml\n")
    urls = [SITE + url(pf, p) for _, pf, _ in LANGS for p, _ in PAGES]
    write(os.path.join(OUT, "sitemap.xml"), '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    print("built", OUT)


if __name__ == "__main__":
    main()
