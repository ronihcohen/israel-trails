# שבילי הארץ

Nature hiking trails in Israel, by region (north → south), each with a route map and a GPX download.
Static site at https://israel-trails.com, served by GitHub Pages (domain in `CNAME`, DNS at Spaceship).

## Add a trail

1. Add an entry to `trails.json` (`id`, `name`, `region`, `distance_km`, `walk_time`, `walk_hours`, `blurb`).
   `walk_hours` is a number (e.g. `2.5`) used by the walking-time filter; multi-day trails leave it out.
   Optional: `ascent_m`/`descent_m`, `notes` (list of `[label, text]`), `credit` (`{name, url}`),
   `loop` (override the loop/linear guess from the GPX),
   `segments` (multi-day trails: a list of entries without `region`, each with its own `gpx/<id>.gpx`),
   `transit` (`{items: [[label, text], …], checked}`: a collapsible public-transport section).
   Regions: `golan`, `galilee`, `carmel`, `center`, `jerusalem`, `shfela`, `judean`, `negev`, `eilat`.
2. `tools/import_gpx.py <recorded.gpx> <id>` writes `gpx/<id>.gpx` with geometry only
   (no timestamps or device metadata; GPS jitter removed).
   Or, for a marked trail that exists as an OpenStreetMap hiking route:
   `tools/import_osm.py <relation-id> <id>`, and set `osm_relation` in `trails.json`
   (it refuses routes that are unmarked, closed to walkers, tagged fixme, broken or branching;
   then review it with `tools/review_track.py <id>`, which draws it over topo and satellite maps).
   (the card then links to it, and the walk time reads as one way for linear routes).
3. `tools/add_elevation.py <id>` adds `<ele>` to each point from the Copernicus 90 m terrain model
   (GLO-90), read locally: the 1° tiles are downloaded once from the AWS open-data bucket into
   `~/.cache/israel-trails/dem`, nothing is sent anywhere. Needs `rasterio` (`pip install rasterio`). The page draws the
   elevation profile from it.
4. `./build.py` regenerates `index.html`, the per-trail pages under `trails/`, `about/`, `404.html`, `sitemap.xml` and `robots.txt`.

The full add-and-verify checklist is in `AGENTS.md`.

Write names and blurbs yourself; don't copy text, photos or GPX files from other trail sites.
Trail geometry from OpenStreetMap is © OpenStreetMap contributors, under the ODbL;
the site footer, the trail card and the GPX file carry that attribution.
