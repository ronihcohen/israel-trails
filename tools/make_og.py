#!/usr/bin/env python3
"""Render og.png (1200x630 share image) from the home page's hero. Run after ./build.py; needs Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
CSS = """
body > .page > :not(.hero) { display: none !important; }
.hero { height: 630px; border: 0; display: grid; align-items: center; }
.hero .wrap { max-width: none; padding: 0 96px; gap: 1.6rem; }
.hero h1 { font-size: 150px; }
.hero p { font-size: 40px; max-width: none; color: var(--ink); }
.mark { font-size: 30px; }
.blaze { width: 22px; height: 38px; }
"""
with sync_playwright() as p:
    exe = next((x for x in ("/usr/bin/chromium", "/opt/pw-browsers/chromium") if Path(x).exists()), None)
    b = p.chromium.launch(executable_path=exe)
    pg = b.new_page(viewport={"width": 1200, "height": 630}, color_scheme="light")
    pg.goto((ROOT / "index.html").as_uri(), wait_until="networkidle")
    pg.add_style_tag(content=CSS)
    pg.evaluate("""() => {
      document.querySelector('.hero p').textContent = 'מסלולי הליכה וסינגלים לאופניים מהגולן ועד אילת: מפה, פרופיל גובה וקובץ GPX לכל מסלול';
      dispatchEvent(new Event('resize'));
    }""")
    pg.wait_for_timeout(600)
    pg.screenshot(path=str(ROOT / "og.png"))
    b.close()
print("og.png")
