#!/usr/bin/env python3
"""Build index.html from trails.json + gpx/<id>.gpx (public files only)."""
import json, math, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "tools"))
from geo import hav, project, rdp_mask
import pages

ROOT = Path(__file__).resolve().parent

def trail_data(t, parent=None):
    gpx = (ROOT / "gpx" / f"{t['id']}.gpx").read_text(encoding="utf-8")
    pts = [(float(a), float(b)) for a, b in re.findall(r'lat="([^"]+)" lon="([^"]+)"', gpx)]
    xy = project(pts)
    xs = [p[0] for p in xy]; ys = [p[1] for p in xy]
    # Simplify to about a thousandth of the map's width (at least 1.5 m): finer detail than that is
    # under a pixel on any screen, and it made up most of the home page's weight.
    tol = max(1.5, max(max(xs) - min(xs), max(ys) - min(ys)) / 1000)
    simp = [p for p, k in zip(xy, rdp_mask(xy, tol)) if k]
    # Padding scales with the route so the start label, marker halos and corner
    # furniture (which template.html sizes as a fraction of the map) never clip.
    pad = max(70, 0.12 * max(max(xs) - min(xs), max(ys) - min(ys)))
    minx, maxx, miny, maxy = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    w, h = maxx - minx, maxy - miny
    # Keep bands clear of the route: the top for the 3D button and the north arrow,
    # the bottom for the scale bar and the grid note. The route never runs under them.
    TOP, BOT = 0.15, 0.13
    size = max(w, h / (1 - TOP - BOT)); free = size * (1 - TOP - BOT)
    minx -= (size - w) / 2; miny -= TOP * size + (free - h) / 2
    # relative moves ("l dx dy") from rounded points: about half the bytes of absolute ones, no drift
    r = [(round(x - minx), round(y - miny)) for x, y in simp]
    path = f"M{r[0][0]} {r[0][1]}l" + " ".join(f"{x - px} {y - py}" for (px, py), (x, y) in zip(r, r[1:]))
    label = place_label([(x - minx, y - miny) for x, y in simp], size)
    eles = [float(e) for e in re.findall(r"<ele>([^<]+)</ele>", gpx)]
    prof = profile(pts, eles) if len(eles) == len(pts) else None
    # Total climb from the terrain model, for trails without a recorded figure (5 m hysteresis: DEM jitter isn't climbing)
    climb = None
    if prof and t.get("ascent_m") is None:
        climb, ref = 0, prof["e"][0]
        for e in prof["e"]:
            if e - ref >= 5: climb += e - ref; ref = e
            elif e < ref: ref = e
    if "segments" in t:
        t = {**t, "segments": [trail_data(seg, t) for seg in t["segments"]]}
    return {**t,
            "loop_gap_m": round(hav(pts[0], pts[-1])),
            "start": [round(pts[0][0], 5), round(pts[0][1], 5)],
            "gpx_url": f"gpx/{t['id']}.gpx",
            "gpx_name": (f"{parent['name']} - " if parent else "") + t["name"].replace(":", " -") + ".gpx",
            "svg": {"size": round(size), "path": path,
                    "start": [round(xy[0][0] - minx), round(xy[0][1] - miny)],
                    "end": [round(xy[-1][0] - minx), round(xy[-1][1] - miny)],
                    "label": label},
            "profile": prof,
            **({"climb_m": round(climb / 10) * 10} if climb is not None else {})}

def place_label(pts, size):
    """Where the "התחלה" label goes: [x, y] of its baseline centre (text-anchor middle).

    The label must not cover the route (with its halo), the end marker, or the furniture the
    template draws over the map (north arrow, 3D button, scale bar, grid note). Try spots around
    the start, nearest first, and take the first clear one; if none is clear, the least covered.
    Sizes match routeMap() in template.html: line width w = size/115, font size = size/26."""
    w = size / 115; fs = size / 26
    # measured in the browser: the bold label is 2.87 em wide and spans 1.0 em above the baseline to
    # 0.31 em below it; the text halo adds a little on each side
    tw, up, down = fs * 3.1, fs * 1.1, fs * .4
    H = up + down
    # route sampled every half line width, so a box can't slip between two far-apart vertices
    samp = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / (w / 2)))
        samp += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n)]
    samp.append(pts[-1])
    sx, sy = pts[0]; ex, ey = pts[-1]
    halo = w * 1.6                      # the route's white halo is 2.6 w wide, plus a hair
    furniture = [  # (x0, y0, x1, y1) as fractions of the map
        (0, 0, .2, .15),        # north arrow, top-left
        (.6, 0, 1, .13),        # 3D button, top-right (HTML overlay)
        (0, .86, .62, 1),       # scale bar, bottom-left
        (.68, .88, 1, 1),       # grid note, bottom-right (HTML overlay)
    ]
    def cost(bx, by):  # box centre
        x0, x1, y0, y1 = bx - tw / 2, bx + tw / 2, by - H / 2, by + H / 2
        if x0 < size * .02 or x1 > size * .98 or y0 < size * .02 or y1 > size * .98: return 10**6
        c = sum(1 for px, py in samp if x0 - halo < px < x1 + halo and y0 - halo < py < y1 + halo)
        c += 50 * sum(1 for fx0, fy0, fx1, fy1 in furniture
                      if x0 < fx1 * size and x1 > fx0 * size and y0 < fy1 * size and y1 > fy0 * size)
        r = w * 2.6  # start and end markers with their outlines
        for mx, my in ((sx, sy), (ex, ey)):
            if x0 - r < mx < x1 + r and y0 - r < my < y1 + r: c += 50
        return c
    best = None
    for gap in (w * 3, w * 4.5, w * 6.5, w * 9, w * 12):
        for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1)):
            bx, by = sx + dx * (gap + tw / 2), sy + dy * (gap + H / 2)
            c = cost(bx, by)
            if best is None or c < best[0]: best = (c, bx, by)
            if c == 0: break
        if best[0] == 0: break
    _, bx, by = best
    return [round(bx), round(by - H / 2 + up)]   # baseline


def profile(pts, eles, n=150):
    """Elevation samples evenly spaced along the track (km = total length). The page puts the hover
    marker on the map by walking the same fraction of the drawn route, so no map positions are stored."""
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + hav(a, b))
    # light smoothing: the DEM is ~90 m, so neighbouring points jitter by a few metres
    sm = [sum(eles[max(0, i - 2):i + 3]) / len(eles[max(0, i - 2):i + 3]) for i in range(len(eles))]
    total, out, j = cum[-1], {"km": round(cum[-1] / 1000, 3), "e": []}, 0
    for k in range(n):
        d = total * k / (n - 1)
        while j < len(cum) - 2 and cum[j + 1] < d:
            j += 1
        seg = cum[j + 1] - cum[j] or 1
        f = min(max((d - cum[j]) / seg, 0), 1)
        lerp = lambda a, b: a + (b - a) * f
        out["e"].append(round(lerp(sm[j], sm[j + 1])))
    return out

def main():
    trails = [trail_data(t) for t in json.loads((ROOT / "trails.json").read_text(encoding="utf-8"))]
    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    blob = json.dumps(trails, ensure_ascii=False).replace("<", "\\u003c")
    jsonld, directory = pages.home_extras(trails, tpl)
    html = tpl.replace("/*__TRAILS__*/[]", blob).replace("<!--__JSONLD__-->", jsonld).replace("<!--__DIRECTORY__-->", directory)
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print(f"index.html: {len(trails)} trail(s)")
    pages.write_all(ROOT, trails, tpl)
    print(f"trails/*/index.html, about/, 404.html, sitemap.xml, robots.txt")

if __name__ == "__main__":
    main()
