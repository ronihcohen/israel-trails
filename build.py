#!/usr/bin/env python3
"""Build index.html from trails.json + gpx/<id>.gpx (public files only)."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "tools"))
from geo import hav, project, rdp_mask
import pages

ROOT = Path(__file__).resolve().parent

def trail_data(t, parent=None):
    gpx = (ROOT / "gpx" / f"{t['id']}.gpx").read_text(encoding="utf-8")
    pts = [(float(a), float(b)) for a, b in re.findall(r'lat="([^"]+)" lon="([^"]+)"', gpx)]
    xy = project(pts)
    simp = [p for p, k in zip(xy, rdp_mask(xy, 1.5)) if k]
    xs = [p[0] for p in xy]; ys = [p[1] for p in xy]
    # Padding scales with the route so the start label, marker halos and corner
    # furniture (which template.html sizes as a fraction of the map) never clip.
    pad = max(70, 0.12 * max(max(xs) - min(xs), max(ys) - min(ys)))
    minx, maxx, miny, maxy = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    w, h = maxx - minx, maxy - miny
    # Keep a band along the top clear: the 3D button and the north arrow sit there.
    BAND = 0.15
    size = max(w, h / (1 - BAND)); band = BAND * size
    minx -= (size - w) / 2; miny -= band + (size - h - band) / 2
    path = "M" + " L".join(f"{x - minx:.0f} {y - miny:.0f}" for x, y in simp)
    eles = [float(e) for e in re.findall(r"<ele>([^<]+)</ele>", gpx)]
    prof = profile(pts, [(x - minx, y - miny) for x, y in xy], eles) if len(eles) == len(pts) else None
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
                    "end": [round(xy[-1][0] - minx), round(xy[-1][1] - miny)]},
            "profile": prof,
            **({"climb_m": round(climb / 10) * 10} if climb is not None else {})}

def profile(pts, xy, eles, n=150):
    """Elevation samples evenly spaced along the track (km = total length), with each sample's map position."""
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + hav(a, b))
    # light smoothing: the DEM is ~90 m, so neighbouring points jitter by a few metres
    sm = [sum(eles[max(0, i - 2):i + 3]) / len(eles[max(0, i - 2):i + 3]) for i in range(len(eles))]
    total, out, j = cum[-1], {"km": round(cum[-1] / 1000, 3), "e": [], "x": [], "y": []}, 0
    for k in range(n):
        d = total * k / (n - 1)
        while j < len(cum) - 2 and cum[j + 1] < d:
            j += 1
        seg = cum[j + 1] - cum[j] or 1
        f = min(max((d - cum[j]) / seg, 0), 1)
        lerp = lambda a, b: a + (b - a) * f
        out["e"].append(round(lerp(sm[j], sm[j + 1])))
        out["x"].append(round(lerp(xy[j][0], xy[j + 1][0])))
        out["y"].append(round(lerp(xy[j][1], xy[j + 1][1])))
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
