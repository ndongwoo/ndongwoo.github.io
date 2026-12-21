#!/usr/bin/env python3
"""Check that the static HTML in index.html agrees with data/cv.json.

  python tools/check_site.py        exit code 0 = consistent, 1 = problems listed

Checks
  * every #research card (data-cv-ref) names an existing cv.json entry whose "portfolio" equals
    the card's group (data-portfolio), and every cv.json entry with "portfolio" has a card;
  * card titles equal cv.json titles (trailing period ignored) for publications and projects;
  * DOIs and GitHub/Zenodo links on cards equal those recorded in cv.json;
  * the static About summary equals profile.summary, and the static "Last updated" date equals
    profile.updated;
  * each research row's aria-label states its real number of cards;
  * the hero art still holds the 17-node / 16-edge ClinKBE BPPV topology.
Standard library only; no build step.
"""
import html
import json
import pathlib
import re
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Cards(HTMLParser):
    """Collect #research groups and cards with their h4 text and hrefs."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.group = None
        self.cards = []          # dicts: id, group, title, hrefs
        self.card = None
        self.in_h4 = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "data-portfolio" in a:
            self.group = a["data-portfolio"]
        if tag == "article" and "data-cv-ref" in a:
            self.card = {"id": a["data-cv-ref"], "group": self.group, "title": "", "hrefs": []}
        if self.card is not None:
            if tag == "h4":
                self.in_h4 = True
            if tag == "a" and a.get("href"):
                self.card["hrefs"].append(a["href"])

    def handle_endtag(self, tag):
        if tag == "h4":
            self.in_h4 = False
        if tag == "article" and self.card is not None:
            self.cards.append(self.card)
            self.card = None

    def handle_data(self, data):
        if self.card is not None and self.in_h4:
            self.card["title"] += data


def norm(s):
    return re.sub(r"\s+", " ", html.unescape(s)).strip().rstrip(".")


def main():
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    cv = json.loads((ROOT / "data/cv.json").read_text(encoding="utf-8"))
    entries = {e["id"]: e for e in cv["entries"]}
    problems = []

    p = Cards()
    p.feed(page)
    seen = set()
    for c in p.cards:
        e = entries.get(c["id"])
        seen.add(c["id"])
        if not e:
            problems.append(f'card "{c["id"]}": no such entry in cv.json')
            continue
        if e.get("portfolio") != c["group"]:
            problems.append(f'card "{c["id"]}": in group "{c["group"]}" but cv.json portfolio is "{e.get("portfolio")}"')
        if e["type"] in ("publication", "project") and norm(c["title"]) != norm(e["title"]):
            problems.append(f'card "{c["id"]}": title differs from cv.json\n    html: {norm(c["title"])}\n    json: {norm(e["title"])}')
        if e.get("doi") and f'https://doi.org/{e["doi"]}' not in c["hrefs"]:
            problems.append(f'card "{c["id"]}": DOI link {e["doi"]} missing')
        for link in e.get("links", []):
            url = link["url"]
            if ("github.com" in url or "zenodo" in url) and url not in c["hrefs"]:
                problems.append(f'card "{c["id"]}": link {url} from cv.json missing')
        # Every doi.org link on a card must be the entry's doi or one of its links (projects keep
        # their Zenodo DOIs in links[] and have no doi field, so they are checked too).
        known = {l["url"] for l in e.get("links", [])}
        if e.get("doi"):
            known.add(f'https://doi.org/{e["doi"]}')
        for h in c["hrefs"]:
            if "doi.org/" in h and h not in known:
                problems.append(f'card "{c["id"]}": link {h} not recorded in cv.json')
    for e in cv["entries"]:
        if e.get("portfolio") and e["id"] not in seen:
            problems.append(f'cv.json "{e["id"]}": portfolio "{e["portfolio"]}" but no card in #research')

    groups = re.findall(r'data-portfolio="([^"]+)"(.*?)(?=data-portfolio="|</section>)', page, re.S)
    for name, body in groups:
        label = re.search(r'<div class="rs-grid"[^>]*aria-label="[^"]*: (\d+) items"', body)
        n = body.count('<article class="rs-item"')
        if not label or int(label.group(1)) != n:
            problems.append(f'group "{name}": rs-grid aria-label must say "{n} items"')

    m = re.search(r"<p data-cv-summary>(.*?)</p>", page, re.S)
    if not m or norm(m.group(1)) != norm(cv["profile"]["summary"]):
        problems.append("About summary in index.html differs from profile.summary in cv.json")
    m = re.search(r'<span data-count="updated">([^<]*)</span>', page)
    if not m or m.group(1) != cv["profile"]["updated"]:
        problems.append(f'"Last updated" in index.html ({m and m.group(1)}) differs from profile.updated ({cv["profile"]["updated"]})')

    svg = re.search(r'<svg class="hero-art".*?</svg>', page, re.S)
    art = svg.group(0) if svg else ""
    if art.count('class="dag-edge"') != 16 or len(re.findall(r'<circle class="dag-node', art)) != 17:
        problems.append("hero DAG is not the 17-node / 16-edge ClinKBE BPPV topology (re-run tools/hero_art.py)")

    if problems:
        print(f"{len(problems)} problem(s):")
        for x in problems:
            print(" -", x)
        return 1
    print(f"OK: {len(p.cards)} research cards, summary, updated date and hero DAG match data/cv.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
