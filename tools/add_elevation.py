#!/usr/bin/env python3
"""Add <ele> to every point of a public GPX from a terrain model.

Elevations come from the Open-Meteo elevation API (Copernicus DEM GLO-90,
~90 m grid), so every trail's profile is built the same way regardless of
how its track was recorded. Only the track coordinates are sent.
When the original recording already has elevations, take them from it instead
(the public GPX keeps a subset of its points, so each one is matched to the
nearest original point; nothing is sent anywhere).
Usage:
    tools/add_elevation.py <trail-id> [<trail-id> ...]
    tools/add_elevation.py <trail-id> --from <original.gpx>
"""
import json, math, re, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.open-meteo.com/v1/elevation"
BATCH = 100  # the API's per-request limit

def elevations(pts):
    out = []
    for i in range(0, len(pts), BATCH):
        chunk = pts[i:i + BATCH]
        q = "latitude=" + ",".join(f"{la:.6f}" for la, _ in chunk) + "&longitude=" + ",".join(f"{lo:.6f}" for _, lo in chunk)
        for attempt in range(10):
            try:
                with urllib.request.urlopen(f"{API}?{q}", timeout=30) as r:
                    out += json.load(r)["elevation"]
                break
            except urllib.error.HTTPError as e:
                if attempt == 9: raise
                # free tier: per-minute limit; wait it out
                time.sleep(65 if e.code == 429 else 2 ** attempt)
        time.sleep(1)
    return out

def from_original(pts, src):
    raw = Path(src).read_text(encoding="utf-8")
    orig = [(float(a), float(b), float(e)) for a, b, e in
            re.findall(r'<trkpt[^>]*\blat="([^"]+)"[^>]*\blon="([^"]+)"[^>]*>\s*<ele>([^<]+)</ele>', raw)]
    if not orig:
        sys.exit(f"{src}: no elevations in the original")
    cell = lambda la, lo: (round(la * 2000), round(lo * 2000))  # ~50 m buckets
    grid = {}
    for o in orig:
        grid.setdefault(cell(o[0], o[1]), []).append(o)
    out, worst = [], 0.0
    for la, lo in pts:
        ci, cj = cell(la, lo)
        cand = [o for di in (-1, 0, 1) for dj in (-1, 0, 1) for o in grid.get((ci + di, cj + dj), [])] or orig
        o = min(cand, key=lambda o: (o[0] - la) ** 2 + ((o[1] - lo) * math.cos(math.radians(la))) ** 2)
        worst = max(worst, math.hypot((o[0] - la) * 111320, (o[1] - lo) * 111320 * math.cos(math.radians(la))))
        out.append(o[2])
    print(f"  matched to original points, farthest match {worst:.1f} m")
    return out

def main(trail_id, src=None):
    path = ROOT / "gpx" / f"{trail_id}.gpx"
    gpx = path.read_text(encoding="utf-8")
    gpx = re.sub(r"<trkpt([^>]*)>\s*<ele>[^<]*</ele>\s*</trkpt>", r"<trkpt\1/>", gpx)  # re-run safe
    pts = [(float(a), float(b)) for a, b in re.findall(r'<trkpt lat="([^"]+)" lon="([^"]+)"/>', gpx)]
    eles = iter(from_original(pts, src) if src else elevations(pts))
    gpx = re.sub(r'(<trkpt lat="[^"]+" lon="[^"]+")/>', lambda m: f"{m.group(1)}><ele>{next(eles):.0f}</ele></trkpt>", gpx)
    path.write_text(gpx, encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {len(pts)} points")

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--from" in args:
        i = args.index("--from")
        main(args[0], args[i + 1])
    else:
        for tid in args:
            main(tid)
