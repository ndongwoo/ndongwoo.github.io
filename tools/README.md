# Maintenance scripts

Not published (excluded in `_config.yml`). Python 3; no build step for the site itself.

| Script | What it does | Run when |
|---|---|---|
| `check_site.py` | Fails if the static HTML disagrees with `data/cv.json` (research cards ↔ `portfolio` fields, titles, DOIs, GitHub/Zenodo links, About summary, "Last updated", hero DAG topology). | Before every commit that touches `index.html` or `cv.json`. |
| `hero_art.py` | Regenerates the hero SVG (inner-ear schematic + ClinKBE v0.3.0 BPPV DAG topology) between the `hero-art` markers in `index.html`. Sources are documented in the file. | After changing the artwork. |
| `og_card.py` | Renders `assets/img/og-card.jpg` (1200×630 social preview). Needs Chrome/Edge and Pillow. | After changing hero text or artwork. |
| `subset_icons.py` | Subsets Bootstrap Icons (MIT) to the `bi-*` classes used in `index.html`, `assets/js/*.js` and `data/cv.json`. Needs fontTools; uses Node's Brotli if the `brotli` module is absent. | After adding or changing an icon. |
| `trim_bootstrap.py` | Writes `bootstrap.subset.min.css` with only the Bootstrap 5.3 (MIT) rules for classes the site uses. Needs tinycss2. | After using a new Bootstrap class. |

```
python tools/check_site.py
```
