#!/usr/bin/env python3
"""Add <ele> to every point of a public GPX from a terrain model.

Elevations come from the Copernicus DEM GLO-90 (~90 m grid), read from local copies of its
1-degree tiles (downloaded once from the AWS open-data bucket into ~/.cache/israel-trails/dem),
so every trail's profile is built the same way regardless of how its track was recorded.
Nothing about the track is sent anywhere.
When the original recording already has elevations, take them from it instead
(the public GPX keeps a subset of its points, so each one is matched to the
nearest original point; nothing is sent anywhere).
Usage:
    tools/add_elevation.py <trail-id> [<trail-id> ...]
    tools/add_elevation.py <trail-id> --from <original.gpx>
"""
import math, re, sys, urllib.request
from pathlib import Path
import rasterio

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path.home() / ".cache" / "israel-trails" / "dem"
TILE = "Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM"
URL = "https://copernicus-dem-90m.s3.amazonaws.com/{t}/{t}.tif"
_open = {}

def tile(la, lo):
    """The GLO-90 tile containing (la, lo), downloaded on first use."""
    key = (math.floor(la), math.floor(lo))
    if key not in _open:
        t = TILE.format(ns="N" if key[0] >= 0 else "S", lat=abs(key[0]), ew="E" if key[1] >= 0 else "W", lon=abs(key[1]))
        f = CACHE / f"{t}.tif"
        if not f.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(URL.format(t=t), headers={"User-Agent": "israel-trails/1.0"})
            f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        ds = rasterio.open(f)
        _open[key] = (ds.transform, ds.read(1))
    return _open[key]

def elevations(pts):
    """Bilinear interpolation between the four nearest grid points."""
    out = []
    for la, lo in pts:
        tr, a = tile(la, lo)
        c, r = ~tr * (lo, la)          # fractional column/row, pixel corners at integers
        c, r = c - 0.5, r - 0.5         # to pixel centres
        c0, r0 = int(math.floor(c)), int(math.floor(r))
        c0 = min(max(c0, 0), a.shape[1] - 2); r0 = min(max(r0, 0), a.shape[0] - 2)
        fc, fr = min(max(c - c0, 0.0), 1.0), min(max(r - r0, 0.0), 1.0)  # no extrapolation at tile edges
        z = (a[r0, c0] * (1 - fc) * (1 - fr) + a[r0, c0 + 1] * fc * (1 - fr)
             + a[r0 + 1, c0] * (1 - fc) * fr + a[r0 + 1, c0 + 1] * fc * fr)
        out.append(float(z))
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
