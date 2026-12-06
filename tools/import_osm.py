#!/usr/bin/env python3
"""Make a public GPX from an OpenStreetMap hiking-route (or mountain-bike route) relation.

Fetches the relation from the OSM API, refuses it unless it passes verify()
(marked, open to walkers or riders, no fixme, one connected unbranched line), joins its ways into one line
(greedy nearest-end chaining), thins it with 1 m Douglas-Peucker and writes
gpx/<trail-id>.gpx with ODbL attribution. Usage:
    tools/import_osm.py <relation-id> <trail-id>
The trail's display name is taken from trails.json; put `osm_relation` there too.
A trail with "type": "bike" is checked as a bike route (route=mtb, open to bicycles; KKL singletracks carry
no osmc:symbol, their signage is their own). A loop is turned so it starts at the nearest parking area,
or failing that the nearest road, found on OSM (the direction is left as mapped).
Map data (c) OpenStreetMap contributors, ODbL: https://www.openstreetmap.org/copyright
"""
import json, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape
sys.path.insert(0, str(Path(__file__).parent))
from geo import hav, project, rdp_mask

ROOT = Path(__file__).resolve().parent.parent
MAX_GAP_M = 5  # ways must share a node (or nearly): a gap is drawn as a straight line across open ground
FOOT_HIGHWAYS = {"path", "footway", "track", "steps", "pedestrian", "bridleway", "cycleway",
                 "service", "unclassified", "residential", "living_street", "tertiary"}

def verify(root, rel_id, bike=False):
    """Refuse anything we can't stand behind: unmarked, closed, approximate, broken or branching routes."""
    ways = {w.get("id"): w for w in root.iter("way")}
    rel = next(r for r in root.iter("relation") if r.get("id") == str(rel_id))
    rtags = {t.get("k"): t.get("v") for t in rel.iter("tag")}
    problems = []
    if bike:
        if rtags.get("route") != "mtb":
            problems.append(f"route={rtags.get('route')} is not a mountain-bike route")
    elif not rtags.get("osmc:symbol"):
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
        if t.get("access") in ("no", "private") or t.get("bicycle" if bike else "foot") in ("no", "private"):
            problems.append(f"way {wid}: closed to {'bicycles' if bike else 'walkers'}")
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

def fetch(rel_id, bike=False):
    req = urllib.request.Request(f"https://api.openstreetmap.org/api/0.6/relation/{rel_id}/full",
                                 headers={"User-Agent": "israel-trails/1.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=60).read())
    verify(root, rel_id, bike)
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

# Overpass servers are often overloaded: try each, twice
OVERPASS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass-api.de/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]

def overpass(q):
    err = None
    for attempt in range(2):
        for url in OVERPASS:
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                             headers={"User-Agent": "israel-trails/1.0"})
                return json.loads(urllib.request.urlopen(req, timeout=90).read())["elements"]
            except Exception as e:
                err = e
        time.sleep(5)
    raise err

def trailhead(pts):
    """Index of the loop point nearest a parking area within 400 m, else nearest a car road; None if neither."""
    lats = [p[0] for p in pts]; lons = [p[1] for p in pts]
    bbox = f"{min(lats) - .004},{min(lons) - .005},{max(lats) + .004},{max(lons) + .005}"
    q = (f'[out:json][timeout:60];(nwr["amenity"="parking"]({bbox});)->.p;.p out center;'
         f'way["highway"~"^(primary|secondary|tertiary|unclassified|residential)$"]({bbox});out geom;')
    els = overpass(q)
    parking = [(e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"])
               for e in els if e.get("tags", {}).get("amenity") == "parking"]
    roads = [(g["lat"], g["lon"]) for e in els if e["type"] == "way" and "highway" in e.get("tags", {}) for g in e.get("geometry", [])]
    step = max(1, len(pts) // 400)
    for targets, limit, what in ((parking, 400, "parking"), (roads, 300, "road")):
        best = min(((hav(pts[i], t), i) for i in range(0, len(pts), step) for t in targets), default=None)
        if best and best[0] <= limit:
            print(f"  start moved to the nearest {what} ({best[0]:.0f} m away)")
            return best[1]
    print("  no parking or road within reach: start left where the route begins")
    return None

def main(rel_id, trail_id):
    trail = next(t for t in json.loads((ROOT / "trails.json").read_text(encoding="utf-8")) if t["id"] == trail_id)
    bike = trail.get("type") == "bike"
    segs = fetch(rel_id, bike)
    if not segs:
        sys.exit("relation has no ways")
    pts, gap = chain(segs)
    if gap > MAX_GAP_M:
        sys.exit(f"route is broken: {gap:.0f} m gap between ways")
    if bike and hav(pts[0], pts[-1]) < 30:
        i = trailhead(pts)
        if i:
            ring = pts[:-1] if pts[0] == pts[-1] else pts
            pts = ring[i:] + ring[:i] + [ring[i]]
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
        f'  <trk>\n    <name>{n}</name>\n    <type>{"mountain biking" if bike else "hiking"}</type>\n    <trkseg>\n{body}\n    </trkseg>\n  </trk>\n</gpx>\n',
        encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(pts)} -> {len(pub)} points, {km:.2f} km, max gap {gap:.0f} m, "
          f"ends {hav(pts[0], pts[-1]):.0f} m apart")

if __name__ == "__main__":
    main(*sys.argv[1:3])
