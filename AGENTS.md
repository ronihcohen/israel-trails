# Agent guide: israel-trails

Static site of marked hiking trails and mountain-bike singletracks in Israel, served by GitHub Pages from `main`
(https://israel-trails.com/; the domain is set by the `CNAME` file, DNS at Spaceship). `./build.py` turns `trails.json`, `template.html`
and `gpx/*.gpx` into `index.html`, and (via `tools/pages.py`) a static page per trail at
`trails/<id>/index.html`, `about/index.html`, `404.html`, `sitemap.xml`, `robots.txt` and `llms.txt`.
Commit all generated files with your change. `og.png` (the share image) comes from
`tools/make_og.py`; rerun it only when the hero design changes. Each trail's own share image,
`og/<id>.png`, comes from `tools/make_trail_og.py` (map + name + numbers); after adding or changing a
trail run `./build.py`, then `tools/make_trail_og.py` (redraws only what changed), then `./build.py` again
so the page points at the image. Icons: `favicon.svg` is the source; `favicon.ico`, `favicon-192.png` and `apple-touch-icon.png` are drawn from it (same shapes); redraw them if it changes.

**First rule: publish only trails we can stand behind.** A track on this site sends real people
into the field. If a route can't be verified as a marked, open, walkable path, leave it out.
Fewer trails is fine. A wrong trail is not.

## Content rules

- Track geometry comes from one of two places only:
  - OpenStreetMap hiking-route relations (ODbL);
  - a GPX the owner recorded themselves.
- Never take text, photos, ratings or GPX files from other trail websites or apps.
  Don't paraphrase their descriptions either.
- Names and blurbs are written in our own words and state only facts checked on the map:
  - where it is;
  - loop or one-way;
  - the marking colour;
  - notable features visible on the map, such as a spring, a ruin or a canyon.
- Don't invent difficulty, water availability, seasons or closures you haven't confirmed.
- Don't stitch a route together between place names with a router. Use a route that is mapped as one route.
- Keep OSM attribution, which `import_osm.py` and the template already handle:
  - the site footer;
  - the trail card (links to the relation);
  - the GPX metadata.

## Adding a trail from OSM

1. **Find a candidate relation**: `type=route`, `route=hiking`, in Israel, with `osmc:symbol`.
   - Use the OSM API: `https://api.openstreetmap.org/api/0.6/relation/<id>/full`.
   - Or use the relation page on openstreetmap.org.
   - Overpass is often overloaded; when it works, query by `route=hiking` within an area.
   - Prefer routes with `operator=itc` (Israel Trails Committee marking).
   - Day hikes only, roughly 1–20 km.
2. **Add an entry to `trails.json`**, a list ordered by region (north → south):
   ```json
   {"id": "nahal-example", "name": "נחל לדוגמה", "region": "galilee",
    "distance_km": 4.2, "walk_time": "כשעתיים", "walk_hours": 2,
    "blurb": "…", "osm_relation": 1234567, "marking": "green"}
   ```
   - `region` is one of `golan`, `galilee`, `carmel`, `center`, `jerusalem`, `shfela`,
     `judean`, `negev`, `eilat`.
   - `marking` is the colour in `osmc:symbol`: the third field, e.g. `green:white:green_stripe` → `green`.
     Values: `red`, `blue`, `green`, `black`, `orange`, `purple`.
   - `distance_km` is the length of the imported GPX (the import prints it).
   - `walk_hours` is distance / speed + 0.25 h, with speed 3 km/h, or 2.5 km/h in
     `judean`, `negev` and `eilat`. Round to the nearest half hour.
   - `walk_time` is the Hebrew phrase for `walk_hours`, e.g. `כשעה`, `כשעה וחצי`, `כשעתיים`, `כ־3 שעות`.
   - Linear OSM routes are shown as one-way times, and the card says so.
3. `tools/import_osm.py <relation-id> <id>` writes `gpx/<id>.gpx`.
   It runs the automatic gate (below) and exits with `refusing relation …` if the route fails.
   Don't work around a refusal. Drop the trail.
4. `tools/add_elevation.py <id>` adds elevations from the Copernicus GLO-90 terrain model, read from
   local tiles (downloaded once into `~/.cache/israel-trails/dem`; needs `rasterio`). No API, no rate limit.
   The profile and the climb figure are built from them.
5. **Verify** (next section). Only then build and commit.

For a GPX the owner recorded, use `tools/import_gpx.py <file.gpx> <id>` instead of step 3.
It strips timestamps and device data. The visual review below still applies.

## Bike singletracks

- Entries with `"type": "bike"` are mountain-bike singletracks:
  ```json
  {"id": "single-example", "type": "bike", "name": "סינגל לדוגמה", "region": "galilee",
   "distance_km": 9.7, "blurb": "…", "osm_relation": 1234567}
  ```
  No `walk_time`, `walk_hours` or `marking`. Cards show distance, climb and climb per km, and a type filter
  (הליכה / אופניים) sits in the filter bar.
- Source: OSM `route=mtb` relations (mostly KKL, `network=lcn`). Loops only.
- `import_osm.py` reads `"type": "bike"` from `trails.json` and runs the gate in bike mode: it requires
  `route=mtb` instead of `osmc:symbol`, and checks `bicycle` (not `foot`) for `no`/`private`.
- For a loop, the importer rotates the start to the nearest parking (within 400 m) or car road (within 300 m)
  and prints which. If it finds neither, review the start by eye.
- Also check the route against OSM military, training, quarry and construction areas
  (`landuse=military`, `military=*`); drop any loop with points inside one.
- Read the relation's `description` tag: drop loops it says are closed, rerouted or mapped wrong.
- Leave out loops in the Gaza border area and along the Egyptian border; their access changes without notice.
- Blurbs don't give a riding direction; the card tells riders to follow the signs.

## Verifying a track

### 1. Automatic gate (`import_osm.py` → `verify()`)

It refuses a relation if any of these is true:

- It has no `osmc:symbol` (unmarked).
- The relation or a member way has `fixme`.
- A member way is tagged `abandoned`, `disused` or `razed`.
- A member way is not walkable, i.e. its `highway` is outside `FOOT_HIGHWAYS`.
- A member way is closed to walkers (`access`/`foot` = `no`/`private`).
- A member way is missing from the download.
- The ways don't form one connected line:
  - they must all join;
  - at most two loose ends (no branches or spurs);
  - no gap over 5 m between chained ways, because a gap would be drawn as a straight line across open ground.

### 2. Location sanity

- The start point is in the region you put in `region`.
- The distance is plausible for the name. A 40 km "short loop" means you picked the wrong relation.
- The route isn't in a military firing zone, a closed nature-reserve section or private land.

### 3. Visual review: `tools/review_track.py <id> [...]`

It writes two images to `/tmp/trail-review/`:

- **`<id>_topo.png`**: the track over a topographic map built from OSM data, where marked trails show in their colour.
  The dashed magenta track should sit exactly on a marked trail of the same colour along its whole length.
- **`<id>_sat.png`**: the track over satellite imagery, which is independent of OSM.
  The track should follow a visible path, dirt road or wadi bed.

Look at both images and check:

- [ ] No straight jumps across open ground, and no shortcuts across a bend.
- [ ] No crossing of cliffs, fields, orchards, fences, quarries, water or private compounds.
- [ ] Road and rail crossings: zoom in (edit `MAX_PX` or crop) and confirm a bridge,
      underpass or proper crossing. Note them in the blurb if walkers must cross a road.
- [ ] The start (yellow ring) is somewhere reachable: a road end, a parking area or a village.
- [ ] A loop actually closes, and a one-way route ends somewhere sensible.

Where the path can't be seen from above (tree canopy, narrow desert paths, deep canyons), the
check is **inconclusive**, not passed. Rely on the topo map plus the gate. Say in your report which
trails were inconclusive. Never claim a check you didn't do.

The review images are for checking only. **Never commit or publish them.** The satellite tiles
are not ours to share. Don't put satellite imagery on the site; the site's own satellite and
3D views use MapTiler under its terms.

### 4. When a trail fails

Don't fix it by hand-editing the GPX or by stitching other ways. Do one of these:

- Leave the trail out.
- Remove it from `trails.json` and delete `gpx/<id>.gpx`.

Then rebuild. Report what failed and why.

## Build and test

```sh
./build.py                                   # regenerates index.html
python3 - <<'EOF' > /tmp/page.js && node --check /tmp/page.js
import re; print("\n".join(re.findall(r"<script>(.*?)</script>", open("index.html").read(), re.S)))
EOF
```

- **Screenshot check**: open `index.html` in headless Chromium (Playwright), open the new trail's
  card, and check these:
  - the map, profile and stats render;
  - no console errors;
  - both desktop and phone (390 px) widths.
- **3D view**: the MapTiler key in `template.html` only works from the site's allowed origins (`israel-trails.com`, `www.israel-trails.com`, `ronihcohen.github.io`).
  To test it locally:
  1. Serve the folder over HTTPS with a self-signed certificate on port 8443.
  2. Launch Chromium with `--host-resolver-rules="MAP israel-trails.com 127.0.0.1:8443"`
     and `--ignore-certificate-errors`.
  3. Open `https://israel-trails.com/`.
- **After pushing to `main`**, wait for Pages to deploy, then load the live site and open the new trail.

## Search engines

- Each trail page carries its own title, description, canonical URL and JSON-LD
  (`TouristAttraction` + `BreadcrumbList`); the home page has `WebSite` + `ItemList`.
- Trail pages also get an "על המסלול" section (`about_route()` in `tools/pages.py`) written from the
  data only: length, loop or one-way and the gap between the ends, marking, elevation range, climb and
  descent from the terrain model. Keep it to facts the data shows; no difficulty, water or season claims.
  A "מסלולים קרובים" list links the six nearest trail starts, across regions.
- `sitemap.xml` has `<lastmod>`: `sitemap-dates.json` keeps a hash of each page and the date it last
  changed. Commit it with the build.
- Home page weight: the route paths are relative and simplified to ~1/1000 of the map width, profiles
  carry elevations only (the hover dot is found along the drawn route), the card maps and profiles are
  drawn when they come near the screen (`later()`/`drawObserver` in `template.html`), and Leaflet loads
  when the overview map is first opened. Keep new per-trail data small; the whole list is inline.
- The about page (`ABOUT` in `tools/pages.py`) explains the verification and the safety notice.
  Keep it true: if the verification process changes, update it.
- Don't show start coordinates as text; they live only in the Waze link and the JSON-LD.

## Misc

- Error reports go by email, to descent_adroit.5z@icloud.com: the "מצאתי בעיה" button on every card and trail page
  (a `mailto:` with the trail name and link), the footer, and the about page. No GitHub issues links.

- "קרוב אליי" (driving time per trail) runs only after the visitor presses it. The position is rounded to
  ~1 km and sent in one table request to the FOSSGIS OSRM server (routing.openstreetmap.de: light use,
  max 1 request/s, attribution in the footer). Don't add other services that receive the location, and don't store it.

- `GEOFORMATION_LINKS` in `template.html` stays `false` until yoavnegev/geoformation PR #7
  (the `?ll=` URL parameter) is merged.
- Commit messages: imperative and short. Push to `main`, since GitHub Pages serves it.
