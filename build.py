#!/usr/bin/env python3
"""Build index.html from trails.json + gpx/<id>.gpx (public files only)."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "tools"))
from geo import hav, project, rdp_mask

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
    w, h = maxx - minx, maxy - miny; size = max(w, h)
    minx -= (size - w) / 2; miny -= (size - h) / 2
    path = "M" + " L".join(f"{x - minx:.1f} {y - miny:.1f}" for x, y in simp)
    if "segments" in t:
        t = {**t, "segments": [trail_data(seg, t) for seg in t["segments"]]}
    return {**t,
            "loop_gap_m": round(hav(pts[0], pts[-1])),
            "start": [round(pts[0][0], 5), round(pts[0][1], 5)],
            "gpx_url": f"gpx/{t['id']}.gpx",
            "gpx_name": (f"{parent['name']} - " if parent else "") + t["name"].replace(":", " -") + ".gpx",
            "svg": {"size": round(size, 1), "path": path,
                    "start": [round(xy[0][0] - minx, 1), round(xy[0][1] - miny, 1)],
                    "end": [round(xy[-1][0] - minx, 1), round(xy[-1][1] - miny, 1)]}}

def main():
    trails = [trail_data(t) for t in json.loads((ROOT / "trails.json").read_text(encoding="utf-8"))]
    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    blob = json.dumps(trails, ensure_ascii=False).replace("<", "\\u003c")
    (ROOT / "index.html").write_text(tpl.replace("/*__TRAILS__*/[]", blob), encoding="utf-8")
    print(f"index.html: {len(trails)} trail(s)")

if __name__ == "__main__":
    main()
