#!/usr/bin/env python3
"""Build the language pages for the Ahmed Medhat site.

index.html is the English master. This script writes the Arabic, Spanish and
French copies of it, the privacy and cookie page in all four languages, and
sitemap.xml. Run it from the repository root:  python3 tools/build-pages.py

Text is translated with the same rule the site used at runtime: a text node or
attribute whose English value is a key in assets/i18n.js is replaced by that
language's value. Anything without a key stays as it is.
"""
import json, os, posixpath, re, html as htmllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://7medhat7.github.io/Ahmed-Medhat/"
LANGS = ["en", "ar", "es", "fr"]
TODAY = "2027-01-01"

def site_path(lang, page="index.html"):
    if page == "index.html":
        return "/index.html" if lang == "en" else "/%s/index.html" % lang
    return "/privacy/index.html" if lang == "en" else "/%s/privacy/index.html" % lang

def pub(lang, kind="index.html"):
    """The public URL a page is served at: directory form, no index.html."""
    if kind == "index.html":
        return SITE if lang == "en" else SITE + lang + "/"
    return SITE + "privacy/" if lang == "en" else SITE + lang + "/privacy/"

def rel_dir(from_page, to_dir):
    start = posixpath.dirname(from_page) or "/"
    r = posixpath.relpath(to_dir.rstrip("/") or "/", start)
    return "./" if r == "." else r + "/"

def rel_file(from_page, to_file):
    start = posixpath.dirname(from_page) or "/"
    return posixpath.relpath(to_file, start)

def norm(s):
    return re.sub(r"\s+", " ", s).strip()

def load_i18n():
    raw = open(os.path.join(ROOT, "assets/i18n.js"), encoding="utf-8").read()
    return json.loads(raw[raw.index("{"):raw.rindex("}") + 1])

I18N = load_i18n()

def tr_text(text, lang):
    if lang == "en":
        return text
    pack = I18N["strings"][lang]
    key = norm(htmllib.unescape(text))
    if not key or key not in pack:
        return text
    lead = text[:len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()):]
    return lead + htmllib.escape(pack[key], quote=False) + trail

def tr_attr(value, lang):
    if lang == "en":
        return value
    key = norm(htmllib.unescape(value))
    out = I18N["attrs"][lang].get(key) or I18N["strings"][lang].get(key)
    return htmllib.escape(out, quote=True) if out else value

SCRIPT_RE = re.compile(r"<script\b[^>]*>.*?</script>", re.S)
TEXT_RE = re.compile(r">([^<>]+)<")
ATTR_RE = re.compile(r'\b(aria-label|alt|title|placeholder|data-msg-saved|data-msg-open|data-msg-close|data-theme-dark|data-theme-light)="([^"]*)"')

def translate_body(body, lang):
    if lang == "en":
        return body
    scripts = []
    def stash(m):
        scripts.append(m.group(0))
        return "\x00SCRIPT%d\x00" % (len(scripts) - 1)
    body = SCRIPT_RE.sub(stash, body)
    body = TEXT_RE.sub(lambda m: ">" + tr_text(m.group(1), lang) + "<", body)
    body = ATTR_RE.sub(lambda m: '%s="%s"' % (m.group(1), tr_attr(m.group(2), lang)), body)
    for i, s in enumerate(scripts):
        body = body.replace("\x00SCRIPT%d\x00" % i, s)
    return body

def lang_nav(current, page_kind):
    out = []
    for lang in LANGS:
        target = site_path(lang, "index.html" if page_kind == "home" else "privacy/index.html")
        href = rel_dir(site_path(current, "index.html" if page_kind == "home" else "privacy/index.html"), posixpath.dirname(target) + "/")
        label = {"en": "EN", "ar": "AR", "es": "ES", "fr": "FR"}[lang]
        active = ' is-active" aria-current="page' if lang == current else ''
        out.append('        <a class="seg-btn%s" href="%s" hreflang="%s" lang="%s">%s</a>' % (active, href, lang, lang, label))
    return "\n".join(out)

def head_block(lang, page_kind, title, desc, alternates=True):
    canonical = pub(lang, "index.html" if page_kind == "home" else "privacy/index.html")
    lines = [
        '<link rel="canonical" href="%s">' % canonical,
    ]
    if not alternates:
        return lines[0]
    for alt in LANGS:
        lines.append('<link rel="alternate" hreflang="%s" href="%s">' % (alt, pub(alt, "index.html" if page_kind == "home" else "privacy/index.html")))
    lines.append('<link rel="alternate" hreflang="x-default" href="%s">' % SITE)
    return "\n".join(lines)

def rewrite_paths(doc, page):
    prefix = rel_dir(page, "/assets/")
    def one(m):
        rest = re.sub(r"^(?:assets/)+", "", m.group(2))
        return '%s="%s%s"' % (m.group(1), prefix, rest)
    return re.sub(r'(href|src)="((?:assets/)+[^"]*)"', one, doc)

def set_meta(doc, lang, page_kind, page):
    meta = I18N["meta"][lang] if lang != "en" else None
    if page_kind == "home":
        title = meta["title"] if meta else "AHMED MEDHAT | Official Website"
        desc = meta["description"] if meta else "Technical office engineer in El Mahalla El Kubra, Egypt: shop drawings, quantity take-offs, contracts and Primavera P6 planning. CV and freelance work."
    else:
        legal = LEGAL[lang]
        title, desc = legal["title"], legal["desc"]
    doc = re.sub(r"<title>.*?</title>", "<title>%s</title>" % title, doc, flags=re.S)
    doc = re.sub(r'(<meta name="description" content=")[^"]*(">)', lambda m: m.group(1) + desc + m.group(2), doc)
    doc = re.sub(r'(<meta property="og:title" content=")[^"]*(">)', lambda m: m.group(1) + title + m.group(2), doc)
    doc = re.sub(r'(<meta property="og:description" content=")[^"]*(">)', lambda m: m.group(1) + desc + m.group(2), doc)
    doc = re.sub(r'(<meta name="twitter:title" content=")[^"]*(">)', lambda m: m.group(1) + title + m.group(2), doc)
    doc = re.sub(r'(<meta name="twitter:description" content=")[^"]*(">)', lambda m: m.group(1) + desc + m.group(2), doc)
    locale = {"en": "en_US", "ar": "ar_AR", "es": "es_ES", "fr": "fr_FR"}[lang]
    doc = re.sub(r'(<meta property="og:locale" content=")[^"]*(">)', lambda m: m.group(1) + locale + m.group(2), doc)
    # the home template already contains the five hreflang alternates, so only
    # the canonical line is injected here to avoid emitting them twice
    doc = re.sub(r'<link rel="canonical"[^>]*>',
                 head_block(lang, page_kind, title, desc, alternates=(page_kind != "home")), doc)
    doc = re.sub(r'(<meta property="og:url" content=")[^"]*(">)',
                 lambda m: m.group(1) + pub(lang, "index.html" if page_kind == "home" else "privacy/index.html") + m.group(2), doc)
    return doc

def set_html_attrs(doc, lang):
    ui = I18N["ui"].get(lang) or I18N["ui"]["en"]
    def sub(attr, value):
        return re.sub(r'%s="[^"]*"' % attr, '%s="%s"' % (attr, htmllib.escape(value, quote=True)), doc, count=1)
    doc = re.sub(r'<html lang="[a-z]{2}"', '<html lang="%s"' % lang, doc, count=1)
    if lang == "ar":
        doc = doc.replace('<html lang="ar"', '<html lang="ar" dir="rtl"', 1)
    doc = sub("data-theme-dark", ui["themeDark"])
    doc = sub("data-theme-light", ui["themeLight"])
    doc = sub("data-msg-theme-dark", ui["themeOn"])
    doc = sub("data-msg-theme-light", ui["themeOff"])
    doc = sub("data-msg-open", ui["open"])
    doc = sub("data-msg-close", ui["close"])
    return doc

def set_switcher(doc, lang, page_kind):
    return re.sub(r'<nav class="lang-switch"[^>]*>.*?</nav>',
                  '<nav class="lang-switch" aria-label="%s">\n%s\n      </nav>' % (I18N["ui"][lang]["langGroup"], lang_nav(lang, page_kind)),
                  doc, flags=re.S)

def fix_privacy_links(doc, lang, page):
    target = site_path(lang, "privacy/index.html")
    href = rel_dir(page, posixpath.dirname(target) + "/")
    return doc.replace('href="privacy/"', 'href="%s"' % href)

def fix_wa_links(doc, lang):
    pack = I18N["wa"].get(lang) or I18N["wa"]["en"]
    def repl(m):
        tag = m.group(0)
        key = re.search(r'data-wa="([^"]+)"', tag).group(1)
        msg = pack.get(key)
        if not msg:
            return tag
        from urllib.parse import quote
        return re.sub(r'href="[^"]*"', 'href="https://wa.me/201095184355?text=%s"' % quote(msg, safe=""), tag)
    return re.sub(r'<a\b[^>]*data-wa="[^"]+"[^>]*>', repl, doc)

def fix_jsonld(doc, lang, page):
    def repl(m):
        data = json.loads(m.group(1))
        url = pub(lang, "index.html")
        for node in data.get("@graph", []):
            if node.get("@type") == "ProfilePage":
                node["url"] = url
                node["@id"] = url + "#profilepage"
                node["inLanguage"] = [lang]
                node["dateModified"] = TODAY
        return '<script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False, indent=2) + "\n</script>"
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', repl, doc, flags=re.S)

HERO_CTA = {
    "en": "See what each service includes",
    "ar": "شوف كل خدمة بالتفصيل",
}

def add_hero_cta(doc, lang, page):
    """The ghost button under the freelance list. Only the English and Arabic
    home pages carry it: there are no es/fr service pages to link to."""
    text = HERO_CTA.get(lang)
    if not text:
        return doc
    block = ('      <div class="hero-actions">\n'
             '        <a class="btn btn-ghost" href="services/">%s</a>\n'
             '      </div>\n') % text
    marker = '        </ul>\n      </div>\n    </div>\n  </section>\n'
    if marker not in doc:
        raise SystemExit("hero marker missing for %s" % page)
    return doc.replace(marker, '        </ul>\n      </div>\n' + block + '    </div>\n  </section>\n', 1)

def build_home(lang, master):
    page = site_path(lang, "index.html")
    doc = master
    doc = set_html_attrs(doc, lang)
    doc = set_meta(doc, lang, "home", page)
    doc = set_switcher(doc, lang, "home")
    doc = translate_body(doc, lang)
    doc = fix_wa_links(doc, lang)
    doc = fix_jsonld(doc, lang, page)
    doc = fix_privacy_links(doc, lang, page)
    doc = add_hero_cta(doc, lang, page)
    doc = rewrite_paths(doc, page)
    return doc

def build_privacy(lang, master_head):
    page = site_path(lang, "privacy/index.html")
    legal = LEGAL[lang]
    ui = I18N["ui"].get(lang) or I18N["ui"]["en"]
    strings = I18N["strings"].get(lang, {})
    def S(key, default):
        return strings.get(key, default)
    body = legal["body"]
    doc = """<!DOCTYPE html>
<html lang="%(lang)s"%(dir)s data-theme="light"
      data-theme-dark="%(theme_dark)s" data-theme-light="%(theme_light)s"
      data-msg-theme-dark="%(theme_on)s" data-msg-theme-light="%(theme_off)s"
      data-msg-open="%(open)s" data-msg-close="%(close)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
%(hreflang)s
<meta property="og:type" content="website">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(canonical)s">
<meta property="og:image" content="%(site)sassets/og-image.png">
<meta property="og:locale" content="%(locale)s">
<meta property="og:site_name" content="AHMED MEDHAT">
<meta name="theme-color" content="#0A1024">
<meta name="application-name" content="AHMED MEDHAT">
<meta name="apple-mobile-web-app-title" content="AHMED MEDHAT">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="%(assets)sassets/favicon.ico" sizes="any">
<link rel="icon" href="%(assets)sassets/favicon.svg" type="image/svg+xml">
<link rel="icon" type="image/png" sizes="32x32" href="%(assets)sassets/icon-32.png">
<link rel="icon" type="image/png" sizes="48x48" href="%(assets)sassets/icon-48.png">
<link rel="icon" type="image/png" sizes="192x192" href="%(assets)sassets/icon-192.png">
<link rel="icon" type="image/png" sizes="512x512" href="%(assets)sassets/icon-512.png">
<link rel="apple-touch-icon" sizes="180x180" href="%(assets)sassets/apple-touch-icon.png">
<link rel="manifest" href="%(assets)sassets/site.webmanifest">
<link rel="preload" href="%(assets)sassets/fonts/inter-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="%(assets)sassets/styles.css?v=2">
<script>
  /* theme before first paint, so nothing flashes */
  (function () {
    try {
      var t = localStorage.getItem("am-theme");
      if (t === "dark" || t === "light") document.documentElement.setAttribute("data-theme", t);
    } catch (e) {}
  })();
</script>
<script>
  /* Google Consent Mode v2, denied before anything else can run */
  window.dataLayer = window.dataLayer || [];
  function gtag() { dataLayer.push(arguments); }
  gtag("consent", "default", {
    ad_storage: "denied",
    ad_user_data: "denied",
    ad_personalization: "denied",
    analytics_storage: "denied",
    functionality_storage: "granted",
    security_storage: "granted",
    wait_for_update: 500
  });
</script>
</head>
<body>
<a class="skip-link" href="#main">%(skip)s</a>

<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="%(home)s" aria-label="%(brand_alt)s">
      <span class="brand-mark" aria-hidden="true">AM</span>
      <span class="brand-text">
        <span class="brand-name">%(name)s</span>
        <span class="brand-role">%(role)s</span>
      </span>
    </a>
    <div class="header-actions">
      <nav class="lang-switch" aria-label="%(lang_group)s">
%(nav)s
      </nav>
      <button type="button" class="theme-toggle" id="theme-toggle" aria-pressed="false" aria-label="%(theme_dark)s">
        <svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z"/></svg>
      </button>
    </div>
  </div>
</header>

<main id="main" class="legal">
  <div class="wrap">
    <h1>%(h1)s</h1>
    <p class="legal-meta">%(version)s</p>
%(body)s
    <a class="legal-back" href="%(home)s">%(back)s</a>
  </div>
</main>

<footer class="site-footer">
  <div class="wrap footer-inner">
    <p class="footer-name">%(name)s <span aria-hidden="true">&middot;</span> %(role)s</p>
    <p class="footer-note">&copy; <span id="year">2027</span> %(name)s. %(rights)s</p>
    <p class="footer-legal"><a href="%(home)s">%(home_label)s</a> <span aria-hidden="true">&middot;</span> <button type="button" class="link-btn" data-consent-open>%(cookie_settings)s</button></p>
  </div>
</footer>

<script src="%(assets)sassets/analytics.js" defer></script>
<script src="%(assets)sassets/consent.js" defer></script>
<script src="%(assets)sassets/prefs.js" defer></script>
</body>
</html>
"""
    values = dict(
        lang=lang, dir=' dir="rtl"' if lang == "ar" else "",
        theme_dark=htmllib.escape(ui["themeDark"], quote=True), theme_light=htmllib.escape(ui["themeLight"], quote=True),
        theme_on=htmllib.escape(ui["themeOn"], quote=True), theme_off=htmllib.escape(ui["themeOff"], quote=True),
        open=htmllib.escape(ui["open"], quote=True), close=htmllib.escape(ui["close"], quote=True),
        title=htmllib.escape(legal["title"], quote=True), desc=htmllib.escape(legal["desc"], quote=True),
        canonical=pub(lang, "privacy/index.html"),
        hreflang=head_block(lang, "privacy", legal["title"], legal["desc"]),
        site=SITE, locale={"en": "en_US", "ar": "ar_AR", "es": "es_ES", "fr": "fr_FR"}[lang],
        assets=rel_dir(page, "/"),
        home=rel_dir(page, "/" if lang == "en" else "/%s/" % lang),
        nav=lang_nav(lang, "privacy"),
        skip=S("Skip to content", "Skip to content"),
        brand_alt=S("Ahmed Medhat, back to top", "Ahmed Medhat, back to top"),
        name=S("Ahmed Medhat", "Ahmed Medhat"), role=S("Technical Office Engineer", "Technical Office Engineer"),
        lang_group=ui["langGroup"], h1=legal["h1"], version=legal["meta"],
        body=body, back=legal["back"],
        rights=S("All rights reserved.", "All rights reserved."),
        home_label=S("Home", "Home"), cookie_settings=S("Cookie settings", "Cookie settings"),
    )
    return doc % values

# The ten service pages are written by hand, not by this script, so they are
# listed here: the sitemap must keep them, and rerunning this script must not
# drop them. Order matches the live sitemap.
SERVICE_PATHS = [
    "/services/", "/ar/services/",
    "/services/quantity-takeoff/", "/services/shop-drawings/",
    "/services/project-planning/", "/services/contracts-certification/",
    "/ar/services/quantity-takeoff/", "/ar/services/shop-drawings/",
    "/ar/services/project-planning/", "/ar/services/contracts-certification/",
]

def build_sitemap():
    rows = []
    for lang in LANGS:
        for kind in ("index.html", "privacy/index.html"):
            page = site_path(lang, kind)
            loc = pub(lang, kind)
            alts = "".join(
                '\n    <xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (alt, pub(alt, kind))
                for alt in LANGS)
            alts += '\n    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % pub("en", kind)
            rows.append("""  <url>
    <loc>%s</loc>%s
    <lastmod>%s</lastmod>
    <changefreq>monthly</changefreq>
    <priority>%s</priority>
  </url>""" % (loc, alts, TODAY, "1.0" if kind == "index.html" else "0.4"))
    for path in SERVICE_PATHS:
        rows.append("""  <url>
    <loc>%s</loc>
    <lastmod>%s</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>""" % (SITE + path.lstrip("/"), TODAY))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
            '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(rows) + "\n</urlset>\n")

def main():
    global LEGAL
    LEGAL = json.load(open(os.path.join(ROOT, "tools/legal-content.json"), encoding="utf-8"))
    master = open(os.path.join(ROOT, "tools/home.template.html"), encoding="utf-8").read()

    written = []
    def write(path, text):
        full = os.path.join(ROOT, path.lstrip("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)
        written.append((path, len(text)))

    # English master is rewritten in place so every page shares one pipeline
    write("/index.html", build_home("en", master))
    for lang in ("ar", "es", "fr"):
        write(site_path(lang), build_home(lang, master))
    for lang in LANGS:
        write(site_path(lang, "privacy/index.html"), build_privacy(lang, master))
    write("/sitemap.xml", build_sitemap())

    for path, size in written:
        print("%-28s %7d bytes" % (path, size))

if __name__ == "__main__":
    main()
