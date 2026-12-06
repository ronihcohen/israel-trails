"""Static pages for search engines and sharing: one page per trail, the about page,
404, robots.txt and sitemap.xml. Called from build.py with the built trail data.

The pages reuse the home page's stylesheet (copied from template.html) and its class
names, so a trail page looks like the trail's card. The interactive parts (elevation
hover, 3D, the overview map) stay on the home page, which each trail page links to.
"""
import json, re
from html import escape

SITE = "https://israel-trails.com"
SITE_NAME = "שבילי הארץ"
OG_IMAGE = f"{SITE}/og.png"
MARKING = {"red": ("#d32f2f", "אדום"), "blue": ("#1f63c6", "כחול"), "green": ("#2e8b3d", "ירוק"),
           "black": ("#1d1d1d", "שחור"), "orange": ("#ef7d00", "כתום")}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Suez+One&family=Assistant:wght@400;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">')
EXTRA_CSS = """
.top { border-bottom: 1px solid var(--line); }
.top .wrap { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding-block: .9rem; }
.top a { color: var(--ink); text-decoration: none; font-family: var(--font-display); font-size: 1.35rem; }
.top a.home-link { font-family: var(--font-body); font-size: .95rem; color: var(--pine); font-weight: 600; }
.crumbs { font-size: .88rem; color: var(--muted); margin: 1.5rem 0 1rem; }
.crumbs ol { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: .4rem; }
.crumbs li + li::before { content: "‹"; margin-inline-end: .4rem; }
.crumbs a { color: var(--pine); }
.sub { padding-bottom: 3rem; }
.sub .facts h1 { font-size: var(--step-3); margin-top: -.35rem; }
.interactive { font-weight: 600; color: var(--pine); }
.sub section { margin-top: 2rem; }
.sub h2 { font-size: var(--step-2); margin-bottom: .6rem; }
.linklist { margin: 0; padding-inline-start: 1.2rem; columns: 2 16rem; column-gap: 2rem; }
.linklist li { margin-bottom: .3rem; break-inside: avoid; }
.linklist a { color: var(--pine); }
.linklist .num { font-size: .85rem; color: var(--muted); margin-inline-start: .4rem; }
.prose { max-width: 42em; }
.prose p, .prose ul { margin: 0 0 1rem; }
.prose li { margin-bottom: .35rem; }
.prose a { color: var(--pine); }
.prose h2 { margin: 2.25rem 0 .7rem; }
.prose .notice { margin: 2rem 0; }
.prose .notice h2 { margin-top: 0; }
.notice { background: var(--sheet); border: 1px solid var(--line); border-inline-start: 4px solid var(--blaze); border-radius: 10px; padding: 1rem 1.2rem; }
/* the trail page's map is its only map: keep it on phones too (the home page hides it there) */
@media (max-width: 860px) { .sub .trail > .map { display: block; } }
"""


def styles(template):
    return re.search(r"<style>(.*?)</style>", template, re.S).group(1) + EXTRA_CSS


def regions(template):
    return [dict(zip(("id", "name", "note"), m)) for m in
            re.findall(r'\{ id: "(\w+)",\s*name: "([^"]+)",\s*note: "([^"]+)" \}', template)]


REPORT_EMAIL = "descent_adroit.5z@icloud.com"


def report_href(t):
    from urllib.parse import quote
    subject = f"דיווח על בעיה במסלול: {t['name']}"
    body = f"מסלול: {t['name']}\n{SITE}/trails/{t['id']}/\n\nמה הבעיה? (שביל סגור, סימון חסר, תוואי שלא תואם לשטח...)\n\n"
    return f"mailto:{REPORT_EMAIL}?subject={quote(subject)}&body={quote(body)}"


def footer(template):
    # the home page's links are relative to the site root; these pages live in subfolders
    f = re.search(r"<footer>.*?</footer>", template, re.S).group(0)
    return re.sub(r'href="(?![a-z]+:|/|#)', 'href="/', f)


def page_url(t):
    return f"{SITE}/trails/{t['id']}/"


def ld(obj):
    return ('<script type="application/ld+json">'
            + json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c") + "</script>")


def head(title, desc, url, css, extra="", og_type="website"):
    e = escape
    return f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="he_IL">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{OG_IMAGE}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
{FONTS}
<style>{css}</style>
{extra}
</head>
"""


def shell(body, template):
    return f"""<body>
<div class="page" lang="he">
  <header class="top"><div class="wrap"><a href="/">{SITE_NAME}</a><a class="home-link" href="/">כל המסלולים</a></div></header>
  <main class="wrap sub">
{body}
  </main>
  {footer(template)}
</div>
</body>
</html>
"""


def crumbs(items):
    lis = "".join(f'<li><a href="{u}">{escape(n)}</a></li>' if u else f'<li aria-current="page">{escape(n)}</li>'
                  for n, u in items)
    return f'<nav class="crumbs" aria-label="מיקום באתר"><ol>{lis}</ol></nav>'


def breadcrumb_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, **({"item": u} if u else {})}
        for i, (n, u) in enumerate(items)]}


def is_loop(t):
    return t["loop"] if "loop" in t else t["loop_gap_m"] < 300


def route_svg(t):
    """The card's route map, drawn at build time (same look as routeMap() in template.html)."""
    sv = t["svg"]; size = sv["size"]; sx, sy = sv["start"]; ex, ey = sv["end"]
    step = 100 if size < 2500 else 500 if size < 6000 else 1000
    gw = f"{size / 400:.1f}"
    grid = "".join(f'<line x1="{v}" y1="0" x2="{v}" y2="{size}"/><line x1="0" y1="{v}" x2="{size}" y2="{v}"/>'
                   for v in range(step, int(size), step))
    w = size / 115; u = size / 40
    fmt = lambda m: f"{m // 1000 if m % 1000 == 0 else m / 1000} ק״מ" if m >= 1000 else f"{m} מ׳"
    f = lambda v: f"{v:.1f}"
    return f"""<figure class="map" style="margin:0"><svg viewBox="0 0 {size} {size}" role="img" aria-label="מפת המסלול {escape(t['name'])}">
<g stroke="var(--grid)" stroke-width="{gw}">{grid}</g>
<path d="{sv['path']}" fill="none" stroke="var(--halo)" stroke-width="{f(w * 2.6)}" stroke-linejoin="round" stroke-linecap="round"/>
<path d="{sv['path']}" fill="none" stroke="var(--blaze)" stroke-width="{f(w)}" stroke-linejoin="round" stroke-linecap="round"/>
<circle cx="{ex}" cy="{ey}" r="{f(w * 1.6)}" fill="var(--sheet)" stroke="var(--ink)" stroke-width="{f(w * .6)}"/>
<circle cx="{sx}" cy="{sy}" r="{f(w * 2)}" fill="var(--pine)" stroke="var(--halo)" stroke-width="{f(w * .6)}"/>
<text x="{sv['label'][0]}" y="{sv['label'][1]}" text-anchor="middle" fill="var(--ink)" stroke="var(--sheet)" stroke-width="{f(size / 160)}" paint-order="stroke" stroke-linejoin="round" font-size="{f(size / 26)}" font-family="Assistant, sans-serif" font-weight="700">התחלה</text>
<g transform="translate({f(size * .08)} {f(size * .1)})"><path d="M0 {f(-u * 1.6)} L{f(u * .8)} {f(u)} L0 {f(u * .45)} L{f(-u * .8)} {f(u)} Z" fill="var(--ink)"/><text x="0" y="{f(-u * 2)}" text-anchor="middle" fill="var(--ink)" font-size="{f(u * 1.3)}" font-family="IBM Plex Mono, monospace">N</text></g>
</svg><figcaption>רשת {fmt(step)}</figcaption></figure>"""


def is_bike(t):
    return t.get("type") == "bike"


def stats(t):
    oneway = bool(t.get("osm_relation")) and not is_loop(t)
    climb = t.get("ascent_m", t.get("climb_m"))
    rows = [("מרחק", f"{t['distance_km']:.1f}", "ק״מ")]
    if is_bike(t):  # same as the card: climbing, total and per kilometre
        if climb is not None:
            rows += [("עלייה מצטברת", f"{climb:,}", "מ׳"), ("עלייה לכל ק״מ", str(round(climb / t["distance_km"])), "מ׳")]
    else:
        rows.append(("הליכה, כיוון אחד" if oneway else "זמן הליכה", t["walk_time"], ""))
        if climb is not None:
            rows.append(("עלייה מצטברת", f"{climb:,}", "מ׳"))
    return '<dl class="stats">' + "".join(
        f'<div><dd>{escape(v)}{f"<small>{u}</small>" if u else ""}</dd><dt>{l}</dt></div>' for l, v, u in rows) + "</dl>"


def chips(t):
    out = []
    if is_bike(t):
        out.append('<span class="chip bike">אופני שטח</span>'
                   f'<span class="chip">{"סינגל מעגלי" if is_loop(t) else "סינגל קווי"}</span>')
        return '<div class="eyebrow">' + "".join(out) + "</div>"
    if t.get("marking") in MARKING:
        c, n = MARKING[t["marking"]]
        out.append(f'<span class="chip"><svg viewBox="0 0 18 12" width="21" height="14" aria-hidden="true" class="blaze">'
                   f'<rect x=".5" y=".5" width="17" height="11" rx="1.5" fill="#fff" stroke="var(--line)"/>'
                   f'<rect x=".5" y="4" width="17" height="4" fill="{c}"/></svg>סימון {n}</span>')
    out.append(f'<span class="chip">{"מסלול מעגלי" if is_loop(t) else "מסלול קווי"}</span>')
    return '<div class="eyebrow">' + "".join(out) + "</div>"


def credit(t):
    if t.get("credit"):
        c = t["credit"]; pre = "תודה ל" if re.match(r"[֐-׿]", c["name"]) else "תודה ל-"
        return f'<p class="credit">{pre}<a href="{escape(c["url"])}" rel="noopener">{escape(c["name"])}</a></p>'
    if t.get("osm_relation"):
        return f'<p class="credit">תוואי: <a href="https://www.openstreetmap.org/relation/{t["osm_relation"]}" rel="noopener">OpenStreetMap</a></p>'
    return ""


def description(t, region):
    if is_bike(t):
        climb = t.get("ascent_m", t.get("climb_m"))
        lead = (f"סינגל {'מעגלי' if is_loop(t) else 'קווי'} לאופני שטח, {t['distance_km']:.1f} ק״מ ב{region['name']}"
                + (f", {climb:,} מ׳ עלייה מצטברת" if climb is not None else "") + ". ")
    else:
        kind = "מסלול מעגלי" if is_loop(t) else "מסלול קווי"
        lead = f"{kind} של {t['distance_km']:.1f} ק״מ ב{region['name']}, {t['walk_time']} הליכה. "
    text = lead + t["blurb"]
    return text if len(text) <= 160 else text[:157].rsplit(" ", 1)[0] + "…"


def trail_page(t, region, siblings, css, template):
    url = page_url(t)
    lat, lon = t["start"]
    trail_items = [(SITE_NAME, f"{SITE}/"), (region["name"], f"{SITE}/#region-{region['id']}"), (t["name"], None)]
    graph = [
        {"@type": "TouristAttraction", "@id": url + "#trail", "name": t["name"], "description": t["blurb"], "url": url,
         "touristType": "רוכבי אופני שטח" if is_bike(t) else "מטיילים רגליים",
         "geo": {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon},
         "containedInPlace": {"@type": "Place", "name": f"{region['name']}, ישראל"},
         "isPartOf": {"@type": "WebSite", "@id": f"{SITE}/#site"}},
        breadcrumb_ld([(n, u or url) for n, u in trail_items]),
    ]
    kind = "סינגל לאופני שטח" if is_bike(t) else "מסלול הליכה"
    title = f"{t['name']} – {kind} ב{region['name']} | {SITE_NAME}"
    desc = description(t, region)

    parts = [chips(t), f"<h1>{escape(t['name'])}</h1>", f'<p class="blurb">{escape(t["blurb"])}</p>', stats(t),
             '<p class="bike-note">רכבו בכיוון השילוט בשטח. הסינגל מיועד לאופניים, לא להליכה.</p>' if is_bike(t) else "",
             f'<div class="actions"><a class="btn primary" href="/{t["gpx_url"]}" download="{escape(t["gpx_name"])}" type="application/gpx+xml">הורדת GPX</a>'
             f'<a class="btn ghost" href="https://waze.com/ul?ll={lat},{lon}&amp;navigate=yes" rel="noopener" aria-label="ניווט לנקודת ההתחלה ב-Waze">ניווט ב-Waze</a></div>',
             f'<p><a class="interactive" href="/#{t["id"]}">פרופיל גובה, הדמיה בתלת מימד ומפת כל המסלולים ←</a></p>',
             f'<div class="facts-foot"><div class="more"><a class="btn ghost" href="https://amudanan.co.il/?url={SITE}/{t["gpx_url"]}" rel="noopener">פתיחה בעמוד ענן</a>'
             f'<a class="btn ghost report" href="{escape(report_href(t))}">מצאתי בעיה</a></div>{credit(t)}</div>']
    body = [crumbs([(n, u.replace(SITE, "") if u else None) for n, u in trail_items]),
            f'<article class="trail" id="{t["id"]}">{route_svg(t)}<div class="facts">{"".join(parts)}</div></article>']

    if t.get("segments"):
        lis = "".join(f'<li><a href="/#{s["id"]}">{escape(s["name"])}</a><span class="num">{s["distance_km"]:.1f} ק״מ</span></li>'
                      for s in t["segments"])
        body.append(f'<section><h2>מקטעים ({len(t["segments"])})</h2><ol class="linklist">{lis}</ol></section>')
    if t.get("transit"):
        rows = "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in t["transit"]["items"])
        body.append(f'<section><h2>איך מגיעים בתחבורה ציבורית</h2><dl class="notes">{rows}</dl>'
                    f'<p class="credit">{escape(t["transit"]["checked"])}</p></section>')
    body.append('<section class="notice"><p style="margin:0">לפני היציאה: בדקו שהשביל פתוח ושאין אזהרות באזור, '
                'הצטיידו במים, ובשטח לכו לפי סימון השבילים. <a href="/about/">איך בדקנו את המסלולים</a></p></section>')
    if siblings:
        lis = "".join(f'<li><a href="/trails/{s["id"]}/">{escape(s["name"])}</a><span class="num">{s["distance_km"]:.1f} ק״מ</span></li>'
                      for s in siblings)
        body.append(f'<section><h2>עוד מסלולים ב{escape(region["name"])}</h2><ul class="linklist">{lis}</ul></section>')

    return (head(title, desc, url, css, ld({"@context": "https://schema.org", "@graph": graph}), "article")
            + shell("\n".join(body), template))


ABOUT = """
<div class="prose">
<h1 style="font-size:var(--step-3);margin-bottom:1rem">על האתר ואיך בדקנו את המסלולים</h1>
<p>שבילי הארץ מרכז מסלולי הליכה מסומנים בישראל, מסודרים לפי אזור מהצפון לדרום. לכל מסלול יש מפה, נתוני מרחק, זמן הליכה ועלייה, פרופיל גובה וקובץ GPX להורדה לאפליקציית ניווט.</p>

<h2>מאיפה מגיעים התוואים</h2>
<ul>
<li>רוב המסלולים הם שבילים מסומנים שמופו ב-<a href="https://www.openstreetmap.org/" rel="noopener">OpenStreetMap</a> כמסלולי הליכה עם סימון שבילים.</li>
<li>מסלולים בודדים מבוססים על קובצי GPX שהוקלטו בשטח בזמן הליכה במסלול.</li>
<li>הסינגלים לאופני שטח הם מסלולי אופניים שמופו ב-OpenStreetMap, רובם של קק״ל. נבחרו רק סינגלים מעגליים.</li>
<li>הגובה מחושב ממודל הקרקע Copernicus DEM ברזולוציה של כ-90 מטר. לכן העלייה המצטברת היא הערכה.</li>
<li>תיאורי המסלולים נכתבו על ידינו, ומתארים רק מה שאפשר לראות במפה.</li>
</ul>

<h2>איך בדקנו</h2>
<p>מסלול נכנס לאתר רק אם עבר את כל הבדיקות:</p>
<ul>
<li><strong>בדיקה אוטומטית</strong> (למסלולים מ-OpenStreetMap): למסלול הליכה יש סימון שבילים, וסינגל מסומן כמסלול אופני שטח; כל קטעי הדרך שלו מחוברים לקו אחד, בלי פערים ובלי הסתעפויות; אף קטע לא מסומן כנטוש, פרטי או סגור להולכי רגל (או לאופניים, בסינגלים); ואין עליו הערות תיקון.</li>
<li><strong>בדיקת מיקום:</strong> נקודת ההתחלה באזור הנכון, והאורך סביר. מסלולים בשטחי אש, באזורי כרייה או בשטח סגור הוסרו.</li>
<li><strong>בדיקה חזותית:</strong> בדקנו את התוואי על מפה טופוגרפית ועל תצלום אוויר: שהוא צמוד לשביל מסומן לכל אורכו, לא חוצה מצוקים, שדות או גדרות, מתחיל בכביש, חניה או יישוב, ושחציות כביש תקינות.</li>
</ul>
<p>מסלול שלא עבר בדיקה, או שהבדיקה שלו לא הייתה חד-משמעית, לא עלה לאתר. אנחנו מעדיפים פחות מסלולים על פני מסלול אחד שגוי.</p>

<div class="notice">
<h2 style="margin-top:0">חשוב לדעת לפני היציאה</h2>
<ul style="margin-bottom:0">
<li>לא הלכנו בכל המסלולים בעצמנו. הבדיקה נעשתה מול מפות ונתונים, ותנאי השטח משתנים.</li>
<li>בדקו לפני היציאה שהשביל והשמורה פתוחים, ושאין אזהרות באזור: שיטפונות, שריפות, אזורי אש וסגירות.</li>
<li>בשטח, לכו לפי סימון השבילים. אם הסימון לא תואם למפה, הסימון קובע.</li>
<li>בסינגלים: רכבו בכיוון השילוט, בקסדה. הסינגלים מיועדים לאופניים, ולא כדאי ללכת בהם ברגל.</li>
<li>צאו עם מספיק מים, יידעו מישהו על המסלול, וחזרו לפני החשכה.</li>
</ul>
</div>

<h2>מצאתם טעות?</h2>
<p>אם שביל נסגר, השתנה או לא תואם למפה, נשמח לשמוע: <a href="mailto:descent_adroit.5z@icloud.com">כתבו לנו במייל</a>, או לחצו על "מצאתי בעיה" בדף המסלול.</p>

<p><a href="/">חזרה לכל המסלולים</a></p>
</div>
"""


def write_all(root, trails, template):
    css = styles(template)
    regs = regions(template)
    by_region = {r["id"]: r for r in regs}

    for t in trails:
        region = by_region[t["region"]]
        siblings = sorted((s for s in trails if s["region"] == t["region"] and s["id"] != t["id"]), key=is_bike)
        d = root / "trails" / t["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(trail_page(t, region, siblings, css, template), encoding="utf-8")
    # drop pages of trails that were removed
    for d in (root / "trails").iterdir():
        if d.is_dir() and d.name not in {t["id"] for t in trails}:
            for f in d.iterdir(): f.unlink()
            d.rmdir()

    about_url = f"{SITE}/about/"
    items = [(SITE_NAME, "/"), ("על האתר", None)]
    (root / "about").mkdir(exist_ok=True)
    (root / "about" / "index.html").write_text(
        head(f"איך בדקנו את המסלולים | {SITE_NAME}",
             "מאיפה מגיעים תוואי השבילים באתר, איך בדקנו כל מסלול לפני שעלה לאתר, ומה חשוב לבדוק לפני היציאה לשטח.",
             about_url, css, ld({"@context": "https://schema.org", "@graph": [
                 {"@type": "AboutPage", "name": "איך בדקנו את המסלולים", "url": about_url,
                  "isPartOf": {"@type": "WebSite", "@id": f"{SITE}/#site"}},
                 breadcrumb_ld([(SITE_NAME, f"{SITE}/"), ("על האתר", about_url)])]}))
        + shell(crumbs(items) + ABOUT, template), encoding="utf-8")

    (root / "404.html").write_text(
        head(f"הדף לא נמצא | {SITE_NAME}", "הדף לא נמצא.", f"{SITE}/", css, '<meta name="robots" content="noindex">')
        + shell('<div class="prose" style="padding-top:2rem"><h1 style="font-size:var(--step-3)">הדף לא נמצא</h1>'
                '<p>אולי המסלול הוסר או שהכתובת השתנתה. <a href="/">לכל המסלולים</a></p></div>', template),
        encoding="utf-8")

    urls = [f"{SITE}/", about_url] + [page_url(t) for t in trails]
    (root / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (root / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    return len(trails)


def home_extras(trails, template):
    """JSON-LD and the static trail directory for the home page."""
    regs = regions(template)
    graph = [
        {"@type": "WebSite", "@id": f"{SITE}/#site", "name": SITE_NAME, "url": f"{SITE}/", "inLanguage": "he"},
        {"@type": "ItemList", "name": "מסלולי הליכה מסומנים בישראל", "numberOfItems": len(trails),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": page_url(t), "name": t["name"]}
                             for i, t in enumerate(trails)]},
    ]
    groups = []
    for r in regs:
        ts = sorted((t for t in trails if t["region"] == r["id"]), key=is_bike)
        if ts:
            groups.append(f'<div><h3>{escape(r["name"])}</h3><ul>'
                          + "".join(f'<li><a href="trails/{t["id"]}/">{escape(t["name"])}</a>{" <small>(אופניים)</small>" if is_bike(t) else ""}</li>' for t in ts)
                          + "</ul></div>")
    directory = (f'<nav class="directory" aria-labelledby="dir-h"><div class="wrap"><h2 id="dir-h">כל המסלולים</h2>'
                 f'<div class="dir-cols">{"".join(groups)}</div></div></nav>')
    return ld({"@context": "https://schema.org", "@graph": graph}), directory
