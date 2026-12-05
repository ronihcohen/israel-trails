#!/usr/bin/env python3
"""Add <ele> to every point of a public GPX from a terrain model.

Elevations come from the Open-Meteo elevation API (Copernicus DEM GLO-90,
~90 m grid), so every trail's profile is built the same way regardless of
how its track was recorded. Only the track coordinates are sent.
Usage:
    tools/add_elevation.py <trail-id> [<trail-id> ...]
"""
import json, re, sys, time, urllib.error, urllib.request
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

def main(trail_id):
    path = ROOT / "gpx" / f"{trail_id}.gpx"
    gpx = path.read_text(encoding="utf-8")
    gpx = re.sub(r"<trkpt([^>]*)>\s*<ele>[^<]*</ele>\s*</trkpt>", r"<trkpt\1/>", gpx)  # re-run safe
    pts = [(float(a), float(b)) for a, b in re.findall(r'<trkpt lat="([^"]+)" lon="([^"]+)"/>', gpx)]
    eles = iter(elevations(pts))
    gpx = re.sub(r'(<trkpt lat="[^"]+" lon="[^"]+")/>', lambda m: f"{m.group(1)}><ele>{next(eles):.0f}</ele></trkpt>", gpx)
    path.write_text(gpx, encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {len(pts)} points")

if __name__ == "__main__":
    for tid in sys.argv[1:]:
        main(tid)
