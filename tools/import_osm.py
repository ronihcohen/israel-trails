#!/usr/bin/env python3
"""Make a public GPX from an OpenStreetMap hiking-route relation.

Fetches the relation from the OSM API, refuses it unless it passes verify()
(marked, open to walkers, no fixme, one connected unbranched line), joins its ways into one line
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
MAX_GAP_M = 5  # ways must share a node (or nearly): a gap is drawn as a straight line across open ground
FOOT_HIGHWAYS = {"path", "footway", "track", "steps", "pedestrian", "bridleway", "cycleway",
                 "service", "unclassified", "residential", "living_street", "tertiary"}

def verify(root, rel_id):
    """Refuse anything we can't stand behind: unmarked, closed, approximate, broken or branching routes."""
    ways = {w.get("id"): w for w in root.iter("way")}
    rel = next(r for r in root.iter("relation") if r.get("id") == str(rel_id))
    rtags = {t.get("k"): t.get("v") for t in rel.iter("tag")}
    problems = []
    if not rtags.get("osmc:symbol"):
        problems.append("route has no trail marking (osmc:symbol)")
    if any(k.lower() == "fixme" for k in rtags):
        problems.append("route has a fixme")
    members = [m.get("ref") for m in rel.iter("member") if m.get("type") == "way"]
    missing = [w for w in members if w not in ways]
    if missing:
        problems.append(f"{len(missing)} member way(s) missing from the download")
    owner, parent = {}, {w: w for w in members}
    def find(x):
        while parent[x] != x: x = parent[x]
        return x
    for wid in members:
        w = ways.get(wid)
        if w is None: continue
        t = {x.get("k"): x.get("v") for x in w.iter("tag")}
        if t.get("highway") not in FOOT_HIGHWAYS:
            problems.append(f"way {wid}: highway={t.get('highway')}")
        if t.get("access") in ("no", "private") or t.get("foot") in ("no", "private"):
            problems.append(f"way {wid}: closed to walkers")
        if any(k.lower() == "fixme" or k.startswith(("abandoned", "disused", "razed")) for k in t):
            problems.append(f"way {wid}: fixme/abandoned")
        for nd in w.iter("nd"):
            n = nd.get("ref")
            if n in owner: parent[find(wid)] = find(owner[n])
            else: owner[n] = wid
    pieces = len({find(w) for w in members})
    if pieces > 1:
        problems.append(f"route is {pieces} disconnected pieces")
    ends = {}
    for wid in set(members):
        if wid in ways:
            nds = [nd.get("ref") for nd in ways[wid].iter("nd")]
            for n in (nds[0], nds[-1]): ends[n] = ends.get(n, 0) + 1
    odd = sum(1 for c in ends.values() if c % 2)
    if odd > 2:
        problems.append(f"route branches ({odd} loose ends)")
    if problems:
        sys.exit("refusing relation %s:\n  " % rel_id + "\n  ".join(problems))

def fetch(rel_id):
    req = urllib.request.Request(f"https://api.openstreetmap.org/api/0.6/relation/{rel_id}/full",
                                 headers={"User-Agent": "israel-trails/1.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=60).read())
    verify(root, rel_id)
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
