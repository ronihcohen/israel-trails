#!/usr/bin/env python3
"""Render og/<id>.png, each trail's 1200x630 share image: its route map beside its name and numbers.

Run after ./build.py, then run ./build.py again so the pages point at new images. Needs Playwright.
Only images whose content changed are redrawn (og/hashes.json); pass --all to redraw every one.
"""
import hashlib, json, sys
from html import escape
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
import pages

CSS = """
html, body { margin: 0; background: var(--ground); }
.og { width: 1200px; height: 630px; display: grid; grid-template-columns: 630px 1fr; direction: rtl; overflow: hidden; }
.og .map { border: 0; border-inline-start: 1px solid var(--line); order: 2; }
.og .map svg { width: 630px; height: 630px; aspect-ratio: auto; }
.og .map figcaption { font-size: 18px; }
.og .side { order: 1; padding: 56px 56px 48px; display: flex; flex-direction: column; gap: 22px; }
.og .eyebrow .chip { font-size: 22px; padding: .3em .8em; }
.og h1 { font-size: 76px; line-height: 1.05; margin: 0; }
.og .region { font-size: 30px; color: var(--muted); margin: 0; }
.og .stats { font-size: 26px; margin: 0; }
.og .stats dd { font-size: 46px; }
.og .brand { margin-top: auto; font-family: var(--font-display); font-size: 34px; color: var(--pine); display: flex; align-items: center; gap: 14px; }
.og .brand small { font-family: var(--font-body); font-size: 22px; color: var(--muted); }
"""


def html(t, region, css):
    n = len(t["name"])
    size = 76 if n <= 14 else 62 if n <= 20 else 52   # long names wrap onto two lines at most
    side = (f'{pages.chips(t)}<h1 style="font-size:{size}px">{escape(t["name"])}</h1><p class="region">{escape(region["name"])}</p>'
            f'{pages.stats(t)}<div class="brand">{pages.SITE_NAME}<small>israel-trails.com</small></div>')
    return (f'<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">{pages.FONTS}'
            f'<style>{css}{CSS}</style></head><body class="page"><div class="og">'
            f'{pages.route_svg(t)}<div class="side">{side}</div></div></body></html>')


def main():
    import build
    trails = [build.trail_data(t) for t in json.loads((ROOT / "trails.json").read_text(encoding="utf-8"))]
    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    css = pages.styles(tpl)
    regions = {r["id"]: r for r in pages.regions(tpl)}
    out = ROOT / "og"; out.mkdir(exist_ok=True)
    hashes_file = out / "hashes.json"
    hashes = {} if "--all" in sys.argv or not hashes_file.exists() else json.loads(hashes_file.read_text())
    todo = []
    for t in trails:
        doc = html(t, regions[t["region"]], css)
        h = hashlib.sha256(doc.encode()).hexdigest()[:16]
        if hashes.get(t["id"]) != h or not (out / f"{t['id']}.png").exists():
            todo.append((t, doc, h))
    if todo:
        with sync_playwright() as p:
            exe = next((x for x in ("/usr/bin/chromium", "/opt/pw-browsers/chromium") if Path(x).exists()), None)
            b = p.chromium.launch(executable_path=exe)
            pg = b.new_page(viewport={"width": 1200, "height": 630}, color_scheme="light")
            for t, doc, h in todo:
                pg.set_content(doc, wait_until="networkidle")
                pg.evaluate("document.fonts.ready")
                png = out / f"{t['id']}.png"
                pg.screenshot(path=str(png))
                # flat colours: a 128-colour palette looks the same at a third of the size
                Image.open(png).convert("RGB").quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(png, optimize=True)
                hashes[t["id"]] = h
            b.close()
    ids = {t["id"] for t in trails}
    for f in out.glob("*.png"):  # trails that were removed
        if f.stem not in ids: f.unlink(); hashes.pop(f.stem, None)
    hashes_file.write_text(json.dumps({k: hashes[k] for k in sorted(hashes) if k in ids}, indent=0) + "\n")
    print(f"og/: {len(todo)} drawn, {len(trails) - len(todo)} unchanged")


if __name__ == "__main__":
    main()
