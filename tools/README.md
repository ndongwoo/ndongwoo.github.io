# Maintenance scripts

Not published (excluded in `_config.yml`). The site itself is plain static HTML with no build
step; these scripts only regenerate or check committed files. Python 3.13.

```
pip install -r tools/requirements.txt     # fonttools, brotli, tinycss2, pillow (pinned)
```

## Checks (also run by `.github/workflows/site-checks.yml` on every push and pull request)

| Command | Fails when |
|---|---|
| `python tools/check_site.py` | the static HTML disagrees with `data/cv.json`: research cards ↔ `portfolio` fields, titles, DOIs, GitHub/Zenodo links, row card counts in `aria-label`, About summary, "Last updated", hero DAG topology |
| `python tools/trim_bootstrap.py --check` | `bootstrap.subset.min.css` no longer matches the Bootstrap classes used in `index.html`, `assets/js/*.js`, `data/cv.json` |
| `python tools/build_blog.py --check` | `blog/**/index.html` or `data/blog.json` differ from `content/blog/*.md`; a post's `cv:` id is not in `data/cv.json`; an image is missing; a source still points at the old WordPress blog |
| `python tools/subset_icons.py --check` | the icon subset lacks, or carries extra, `bi-*` icons compared with those files |

The workflow also builds the site with `actions/jekyll-build-pages` (the builder GitHub Pages
uses for branch deploys) and verifies that the published file set is complete and excludes
`tools/` and the unused upstream vendor files.

## Regenerating

| After you… | Run |
|---|---|
| add or edit a post in `content/blog/` (or change the sidebar/footer in `index.html`) | `python tools/build_blog.py` |
| edit `data/cv.json` | `python tools/check_site.py` (update the static About summary / date or research cards in `index.html` if it complains) |
| use a new Bootstrap class | `python tools/trim_bootstrap.py` |
| add or change an icon (`bi-*`) | `python tools/subset_icons.py` |
| change the hero artwork | `python tools/hero_art.py`, then `python tools/og_card.py` |
| change the hero text | edit `index.html` and the card text in `tools/og_card.py`, then `python tools/og_card.py` |

| Script | Output | Needs |
|---|---|---|
| `hero_art.py` | hero SVG between the `hero-art` markers in `index.html` (inner-ear schematic + ClinKBE v0.3.4 BPPV DAG topology; sources documented in the file) | standard library |
| `og_card.py` | `assets/img/og-card.jpg`, 1200×630 social preview | Pillow, local Chrome/Edge |
| `trim_bootstrap.py` | `assets/vendor/bootstrap/css/bootstrap.subset.min.css` from upstream `bootstrap.min.css` | tinycss2 |
| `subset_icons.py` | `assets/vendor/bootstrap-icons/bootstrap-icons.subset.css` + `fonts/bootstrap-icons.subset.woff2` from upstream files | fontTools, brotli (or Node.js) |
| `check_site.py` | — (check only) | standard library |
| `build_blog.py` | `blog/index.html`, `blog/<slug>/index.html`, `data/blog.json` from `content/blog/*.md` (front matter + a small Markdown dialect documented in the file); page chrome is copied from `index.html`; each post page gets a comment box (`assets/js/comments.js` loads comment-sidecar from comments.mycafe24.com, thread key = post slug, site = `https://nam.md`, or the page origin on localhost) | standard library |

## Licences

The upstream sources stay in the repository unmodified, and both generated subsets carry the
upstream copyright and licence header:

- Bootstrap 5.3.2 — MIT, © The Bootstrap Authors (`assets/vendor/bootstrap/css/bootstrap.min.css`)
- Bootstrap Icons 1.11.3 — MIT, © The Bootstrap Authors (`assets/vendor/bootstrap-icons/`)
- Site template: iPortfolio by BootstrapMade (header of `assets/css/style.css`, footer credit kept)
