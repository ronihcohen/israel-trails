#!/usr/bin/env python3
"""Draw a trail's public GPX over a topo map and over satellite imagery, for review.

Writes two PNGs per trail into the output folder (default /tmp/trail-review):
    <id>_topo.png  the track over Israel Hiking Map tiles (OSM data; marked trails drawn in their colour)
    <id>_sat.png   the track over Esri World Imagery (independent of OSM)
These images are for checking only. Never commit or publish them: the satellite tiles are not ours to share.
Usage:
    tools/review_track.py <trail-id> [<trail-id> ...] [--out DIR]
"""
import math, os, re, sys, time, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SOURCES = {
    "topo": ("https://israelhiking.osm.org.il/Hebrew/Tiles/{z}/{x}/{y}.png", 16),
    "sat": ("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", 17),
}
MAX_PX = 1800  # fit the whole track in about this many pixels

def px(la, lo, z):
    n = 2 ** z
    return (lo + 180) / 360 * n * 256, (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n * 256

def tile(url, z, x, y, cache):
    p = cache / f"{abs(hash(url)) % 10**8}_{z}_{x}_{y}"
    if not p.exists():
        req = urllib.request.Request(url.format(z=z, x=x, y=y), headers={"User-Agent": "israel-trails-review/1.0"})
        for attempt in range(4):
            try:
                p.write_bytes(urllib.request.urlopen(req, timeout=30).read()); break
            except Exception:
                if attempt == 3: raise
                time.sleep(2 ** attempt)
        time.sleep(0.1)
    return Image.open(p).convert("RGB")

def render(trail_id, kind, out, cache):
    url, zmax = SOURCES[kind]
    gpx = (ROOT / "gpx" / f"{trail_id}.gpx").read_text(encoding="utf-8")
    pts = [(float(a), float(b)) for a, b in re.findall(r'lat="([^"]+)" lon="([^"]+)"', gpx)]
    for z in range(zmax, 10, -1):
        xy = [px(a, b, z) for a, b in pts]
        xs, ys = [p[0] for p in xy], [p[1] for p in xy]
        if max(xs) - min(xs) + 160 <= MAX_PX and max(ys) - min(ys) + 160 <= MAX_PX:
            break
    x0, y0 = int(min(xs)) - 80, int(min(ys)) - 80
    w, h = int(max(xs)) + 80 - x0, int(max(ys)) + 80 - y0
    im = Image.new("RGB", (w, h))
    for tx in range(x0 // 256, (x0 + w) // 256 + 1):
        for ty in range(y0 // 256, (y0 + h) // 256 + 1):
            im.paste(tile(url, z, tx, ty, cache), (tx * 256 - x0, ty * 256 - y0))
    d = ImageDraw.Draw(im, "RGBA")
    loc = [(x - x0, y - y0) for x, y in xy]
    # dashed magenta, so the path underneath stays visible between dashes
    acc = 0.0
    for (a, b), (c, e) in zip(loc, loc[1:]):
        L = math.hypot(c - a, e - b); n = max(1, int(L / 3))
        for s in range(n):
            if int(acc) // 10 % 2 == 0:
                d.line([(a + (c - a) * s / n, b + (e - b) * s / n), (a + (c - a) * (s + 1) / n, b + (e - b) * (s + 1) / n)],
                       fill=(255, 0, 255, 230), width=2)
            acc += L / n
    sx, sy = loc[0]
    d.ellipse((sx - 9, sy - 9, sx + 9, sy + 9), outline=(255, 220, 0), width=3)  # start
    mpp = 156543 * math.cos(math.radians(pts[0][0])) / 2 ** z
    d.rectangle((0, 0, 380, 22), fill=(0, 0, 0))
    d.text((5, 5), f"{trail_id}  {kind}  z{z}  {mpp:.1f} m/px  (yellow ring = start)", fill="white")
    path = out / f"{trail_id}_{kind}.png"
    im.save(path)
    print(path, f"z{z}", f"{mpp:.1f} m/px")

def main(argv):
    out = Path("/tmp/trail-review")
    if "--out" in argv:
        i = argv.index("--out"); out = Path(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    if not argv:
        sys.exit(__doc__)
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "tiles"; cache.mkdir(exist_ok=True)
    for trail_id in argv:
        for kind in SOURCES:
            render(trail_id, kind, out, cache)

if __name__ == "__main__":
    main(sys.argv[1:])
