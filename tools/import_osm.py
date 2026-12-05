#!/usr/bin/env python3
"""Make a public GPX from an OpenStreetMap hiking-route relation.

Fetches the relation from the OSM API, joins its ways into one line
(greedy nearest-end chaining), thins it with 1 m Douglas-Peucker and writes
gpx/<trail-id>.gpx with ODbL attribution. Usage:
    tools/import_osm.py <relation-id> <trail-id>
The trail's display name is taken from trails.json; put `osm_relation` there too.
Map data (c) OpenStreetMap contributors, ODbL: https://www.openstreetmap.org/copyright
"""
import json, sys, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape
sys.path.insert(0, str(Path(__file__).parent))
from geo import hav, project, rdp_mask

ROOT = Path(__file__).resolve().parent.parent
MAX_GAP_M = 100

def fetch(rel_id):
    req = urllib.request.Request(f"https://api.openstreetmap.org/api/0.6/relation/{rel_id}/full",
                                 headers={"User-Agent": "israel-trails/1.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=60).read())
    nodes = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in root.iter("node")}
    ways = {w.get("id"): [nodes[nd.get("ref")] for nd in w.iter("nd")] for w in root.iter("way")}
    rel = next(r for r in root.iter("relation") if r.get("id") == str(rel_id))
    return [ways[m.get("ref")] for m in rel.iter("member")
            if m.get("type") == "way" and m.get("ref") in ways and m.get("role") in ("", "forward", "backward", "main")]

def chain(segs):
    """Grow a line from both ends, always attaching the nearest unused way. Returns (points, max gap m)."""
    rest = [list(w) for w in segs]; line = rest.pop(0); worst = 0.0
    while rest:
        best = None
        for i, w in enumerate(rest):
            for ww in (w, w[::-1]):
                for at_end in (True, False):
                    d = hav(line[-1], ww[0]) if at_end else hav(line[0], ww[-1])
                    if best is None or d < best[0]: best = (d, i, at_end, ww)
        d, i, at_end, ww = best; rest.pop(i); worst = max(worst, d)
        line = line + ww[1:] if at_end else ww[:-1] + line
    return line, worst

def main(rel_id, trail_id):
    trail = next(t for t in json.loads((ROOT / "trails.json").read_text(encoding="utf-8")) if t["id"] == trail_id)
    segs = fetch(rel_id)
    if not segs:
        sys.exit("relation has no ways")
    pts, gap = chain(segs)
    if gap > MAX_GAP_M:
        sys.exit(f"route is broken: {gap:.0f} m gap between ways")
    keep = rdp_mask(project(pts), 1.0)
    pub = [p for p, k in zip(pts, keep) if k]
    km = sum(hav(a, b) for a, b in zip(pts, pts[1:])) / 1000
    n = escape(trail["name"])
    body = "\n".join(f'      <trkpt lat="{la:.6f}" lon="{lo:.6f}"/>' for la, lo in pub)
    out = ROOT / "gpx" / f"{trail_id}.gpx"
    out.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gpx version="1.1" creator="israel-trails" xmlns="http://www.topografix.com/GPX/1/1">\n'
        f'  <metadata><name>{n}</name>\n'
        '    <copyright author="OpenStreetMap contributors"><license>https://opendatacommons.org/licenses/odbl/</license></copyright>\n'
        f'    <link href="https://www.openstreetmap.org/relation/{rel_id}"><text>OpenStreetMap relation {rel_id}</text></link>\n'
        '  </metadata>\n'
        f'  <trk>\n    <name>{n}</name>\n    <type>hiking</type>\n    <trkseg>\n{body}\n    </trkseg>\n  </trk>\n</gpx>\n',
        encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(pts)} -> {len(pub)} points, {km:.2f} km, max gap {gap:.0f} m, "
          f"ends {hav(pts[0], pts[-1]):.0f} m apart")

if __name__ == "__main__":
    main(*sys.argv[1:3])
