#!/usr/bin/env python3
"""Make a public GPX from a recorded track: geometry only.

Drops timestamps, elevation-less extras, device/creator metadata, and GPS
jitter (1 m Douglas-Peucker). Usage:
    tools/import_gpx.py <recorded.gpx> <trail-id>
The trail's display name is taken from trails.json.
"""
import json, re, sys
from pathlib import Path
from xml.sax.saxutils import escape
sys.path.insert(0, str(Path(__file__).parent))
from geo import project, rdp_mask

ROOT = Path(__file__).resolve().parent.parent

def main(src, trail_id):
    trail = next(t for t in json.loads((ROOT / "trails.json").read_text(encoding="utf-8")) if t["id"] == trail_id)
    raw = Path(src).read_text(encoding="utf-8")
    pts = [(float(a), float(b)) for a, b in re.findall(r'<trkpt[^>]*\blat="([^"]+)"[^>]*\blon="([^"]+)"', raw)]
    if len(pts) < 2:
        sys.exit("no track points found")
    keep = rdp_mask(project(pts), 1.0)
    pub = [p for p, k in zip(pts, keep) if k]
    n = escape(trail["name"])
    body = "\n".join(f'      <trkpt lat="{la:.6f}" lon="{lo:.6f}"/>' for la, lo in pub)
    out = ROOT / "gpx" / f"{trail_id}.gpx"
    out.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gpx version="1.1" creator="israel-trails" xmlns="http://www.topografix.com/GPX/1/1">\n'
        f'  <metadata><name>{n}</name></metadata>\n'
        f'  <trk>\n    <name>{n}</name>\n    <type>hiking</type>\n    <trkseg>\n{body}\n    </trkseg>\n  </trk>\n</gpx>\n',
        encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(pts)} -> {len(pub)} points")

if __name__ == "__main__":
    main(*sys.argv[1:3])
