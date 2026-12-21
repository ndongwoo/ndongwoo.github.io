"""Build the blog from content/blog/*.md into committed static files.

    python tools/build_blog.py           # (re)write blog/**/index.html and data/blog.json
    python tools/build_blog.py --check   # fail if those files differ from what the sources give

Sources are Markdown files with a small front matter block:

    ---
    title: 의사 면허를 받기까지
    date: 2013-03-20
    slug: 2013-03-20-medical-license
    wp_id: 21753                      # id on the old WordPress blog (provenance only)
    wp_status: private                # its status there (provenance only)
    cv: [lic-medical]                 # data/cv.json entry ids this post belongs to
    lang: ko
    ---

The Markdown dialect is deliberately small (standard library only, like the other tools):
blank-line separated blocks; a single newline inside a paragraph is a line break (as on the old
WordPress blog); `#`-`######` headings; `- ` and `1. ` lists; a block that is only
`![alt](src "caption")` becomes a figure; inline **bold**, *italic*, [text](url); a backslash
escapes `*[]()\\_#`; `<!-- ... -->` blocks are dropped. All other text is HTML-escaped.

The page chrome (head script, sidebar, footer) is taken from index.html so the blog always
matches the main page.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "content" / "blog"
OUT = ROOT / "blog"
DATA_OUT = ROOT / "data" / "blog.json"
SITE = "https://nam.md"

# Shared assets take their ?v= cache-busting query from index.html (see chrome()), so bumping it
# there is enough; blog.css is used only here, so its version lives here.
CSS = [
    "assets/vendor/bootstrap/css/bootstrap.subset.min.css",
    "assets/vendor/bootstrap-icons/bootstrap-icons.subset.css",
    "assets/css/style.css",
    "assets/css/site.css",
    "/assets/css/blog.css?v=4",
]
JS = "assets/js/main.js"
FORBIDDEN = [r"mycafe24\.com", r"nam\.or\.kr/wp", r"wp-content/uploads"]
ESCAPABLE = "*[]()\\_#!"

esc = lambda s: html.escape(s, quote=True)


class BuildError(Exception):
    pass


# ---------------------------------------------------------------- front matter + markdown


def parse_source(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise BuildError(f"{path.name}: missing front matter")
    meta = {}
    for line in m.group(1).splitlines():
        line = re.sub(r"\s{2,}#\s.*$", "", line)  # trailing "  # comment"; a title may hold "#"
        if not line.strip():
            continue
        k, _, v = line.partition(":")
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        meta[k.strip()] = v
    for k in ("title", "date", "slug", "cv", "lang"):
        if not meta.get(k):
            raise BuildError(f"{path.name}: front matter needs '{k}'")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["date"]):
        raise BuildError(f"{path.name}: date must be YYYY-MM-DD")
    if meta["slug"] != path.stem:
        raise BuildError(f"{path.name}: slug '{meta['slug']}' must equal the file name")
    meta["body"] = text[m.end():]
    return meta


def _protect(s: str) -> tuple[str, list[str]]:
    keep: list[str] = []

    def sub(m):
        keep.append(m.group(1))
        return f"\x00{len(keep) - 1}\x00"

    return re.sub(r"\\([" + re.escape(ESCAPABLE) + r"])", sub, s), keep


def inline(s: str) -> str:
    s, keep = _protect(s)
    s = esc(s)
    s = re.sub(r"\[([^\]\n]+)\]\(([^)\s]+)\)", lambda m: link(m.group(1), m.group(2)), s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: esc(keep[int(m.group(1))]), s)


def link(text: str, url: str) -> str:
    url = html.unescape(url)
    if not re.match(r"(https?://|/|#|mailto:)", url):
        raise BuildError(f"link to {url!r}: only http(s)://, /, # and mailto: links are allowed")
    ext = re.match(r"https?://", url) is not None
    attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""
    return f'<a href="{esc(url)}"{attrs}>{text}</a>'


def image_size(path: Path) -> tuple[int, int] | None:
    """(width, height) of a PNG or baseline/progressive JPEG, read from its header; None if unknown."""
    b = path.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            marker = b[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = int.from_bytes(b[i + 2:i + 4], "big")
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
            i += 2 + seg
    return None


IMG = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)')
LIST_UL = re.compile(r"^- (.*)$")
LIST_OL = re.compile(r"^\d+\. (.*)$")


def render(md: str, images: list[str]) -> str:
    out = []
    # A heading line or an image-only line is a block of its own even without blank lines around it.
    md = re.sub(r"(?m)^(#{1,6} .*|!\[[^\]]*\]\([^)]*\))[ \t]*$", r"\n\1\n", md)
    for block in re.split(r"\n\s*\n", md.strip()):
        block = block.strip("\n")
        if not block.strip() or re.fullmatch(r"<!--.*?-->", block.strip(), re.S):
            continue
        lines = block.split("\n")
        h = re.match(r"^(#{1,6}) (.+)$", block)
        if h and len(lines) == 1:
            level = min(len(h.group(1)) + 1, 6)  # the page title is the only <h1>
            out.append(f"<h{level}>{inline(h.group(2))}</h{level}>")
        elif all(LIST_UL.match(l) for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(LIST_UL.match(l).group(1))}</li>" for l in lines) + "</ul>")
        elif all(LIST_OL.match(l) for l in lines):
            out.append("<ol>" + "".join(f"<li>{inline(LIST_OL.match(l).group(1))}</li>" for l in lines) + "</ol>")
        elif (m := IMG.fullmatch(block.strip())):
            alt, src, cap = m.group(1), m.group(2), m.group(3)
            images.append(src)
            local = ROOT / src.lstrip("/")
            size = image_size(local) if src.startswith("/") and local.is_file() else None
            # width/height reserve the space (no layout shift); --ar lets blog.css cap the height at
            # 70vh by narrowing the image instead of squashing it.
            dims = f' width="{size[0]}" height="{size[1]}" style="--ar: {size[0] / size[1]:.4f}"' if size else ""
            fig = f'<figure class="blog-figure"><img src="{esc(src)}" alt="{esc(alt or cap or "")}"{dims} loading="lazy">'
            out.append(fig + (f"<figcaption>{inline(cap)}</figcaption>" if cap else "") + "</figure>")
        else:
            if any(IMG.search(l) for l in lines):
                raise BuildError(f"an image must be a block of its own: {block[:60]!r}")
            out.append("<p>" + "<br>\n".join(inline(l) for l in lines) + "</p>")
    return "\n".join(out)


# ---------------------------------------------------------------- page chrome from index.html


def chrome() -> dict:
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    head_script = re.search(r"  <script>\n.*?</script>\n", src, re.S).group(0)
    start = src.index('  <button type="button" class="mobile-nav-toggle')
    sidebar = src[start:src.index("</header>", start) + len("</header>")]
    footer = re.search(r"<footer id=\"footer\">.*?</footer>", src, re.S).group(0)
    # Make the sidebar work from /blog/…: absolute paths, no in-page scrolling, 블로그 is active.
    sidebar = sidebar.replace('href="#', 'href="/#').replace('src="assets/', 'src="/assets/')
    sidebar = re.sub(r'(class="[^"]*?)\s*\bscrollto\b', r"\1", sidebar).replace(' class=""', "")
    sidebar = sidebar.replace("nav-link active", "nav-link")
    sidebar = sidebar.replace('href="/blog/" class="nav-link"', 'href="/blog/" class="nav-link active" aria-current="page"')
    def versioned(asset: str) -> str:
        if asset.startswith("/"):
            return asset
        m = re.search(re.escape(asset) + r"\?v=\d+", src)
        if not m:
            raise BuildError(f"index.html does not load {asset}?v=N")
        return "/" + m.group(0)

    return {"head_script": head_script, "sidebar": sidebar, "footer": footer,
            "css": [versioned(a) for a in CSS], "js": versioned(JS)}


def page(c: dict, *, lang: str, title: str, description: str, path: str, body: str, og_type: str = "article") -> str:
    css = "\n".join(f'  <link href="{h}" rel="stylesheet">' for h in c["css"])
    locale = {"ko": "ko_KR", "en": "en_US"}.get(lang, lang)
    return f"""<!DOCTYPE html>
<html lang="{lang}" class="no-js">

<head>
  <meta charset="utf-8">
  <meta content="width=device-width, initial-scale=1.0" name="viewport">
{c["head_script"]}
  <title>{esc(title)}</title>
  <meta content="{esc(description)}" name="description">
  <meta content="Dongwoo Nam" name="author">
  <meta name="theme-color" content="#050d18">
  <link rel="canonical" href="{SITE}{path}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:locale" content="{locale}">
  <meta property="og:site_name" content="Dongwoo Nam">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{SITE}{path}">
  <meta property="og:image" content="{SITE}/assets/img/og-card.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <link href="/assets/img/favicon.png" rel="icon">
  <link href="/assets/img/apple-touch-icon.png" rel="apple-touch-icon">
{css}
  <script src="{c["js"]}" defer></script>
</head>

<body>

{c["sidebar"]}

  <main id="main" class="blog-main">
{body}
  </main>{c["footer"]}

</body>

</html>
"""


# ---------------------------------------------------------------- build


def ko_date(d: str) -> str:
    y, m, dd = d.split("-")
    return f"{int(y)}년 {int(m)}월 {int(dd)}일"


def excerpt(md: str, n: int = 140) -> str:
    # DOTALL only for comments: with it on globally, "^#+ .*$" ate everything from the first heading on.
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|(?s:<!--.*?-->)|^#+ [^\n]*$", "", md, flags=re.M)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*\\]", "", " ".join(text.split()))
    return text[:n] + ("…" if len(text) > n else "")


def cv_label(e: dict) -> str:
    when = e.get("date") or e.get("start") or ""
    return f"{e['title']} ({when[:7]})" if when else e["title"]


def build() -> dict[Path, str]:
    cv = json.loads((ROOT / "data" / "cv.json").read_text(encoding="utf-8"))
    entries = {e["id"]: e for e in cv["entries"]}
    c = chrome()
    if 'href="/blog/"' not in c["sidebar"]:
        raise BuildError("index.html nav has no Blog link (href=\"/blog/\")")

    posts = [parse_source(p) for p in sorted(SRC.glob("*.md"))]
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    files: dict[Path, str] = {}
    problems = []

    for i, p in enumerate(posts):
        for cid in p["cv"]:
            if cid not in entries:
                problems.append(f"{p['slug']}: cv id '{cid}' is not in data/cv.json")
        for pat in FORBIDDEN:
            if re.search(pat, p["body"]):
                problems.append(f"{p['slug']}: source still points at the old blog ({pat})")
        images: list[str] = []
        body_html = render(p["body"], images)
        for src in images:
            if not src.startswith("/") or not (ROOT / src.lstrip("/")).is_file():
                problems.append(f"{p['slug']}: missing image {src}")
        newer, older = (posts[i - 1] if i else None), (posts[i + 1] if i + 1 < len(posts) else None)
        cv_links = "".join(
            f'<li><a href="/?entry={esc(cid)}#timeline">{esc(cv_label(entries[cid]))}</a></li>'
            for cid in p["cv"] if cid in entries)
        pager = "".join([
            f'<a class="blog-pager-older" href="/blog/{older["slug"]}/"><span>이전 글</span>{esc(older["title"])}</a>' if older else "<span></span>",
            f'<a class="blog-pager-newer" href="/blog/{newer["slug"]}/"><span>다음 글</span>{esc(newer["title"])}</a>' if newer else "<span></span>",
        ])
        body = f"""    <article class="blog-post">
      <nav class="blog-crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/blog/">블로그</a></nav>
      <header class="blog-head">
        <h1>{esc(p["title"])}</h1>
        <p class="blog-meta"><time datetime="{p["date"]}">{ko_date(p["date"])}</time></p>
      </header>
      <div class="blog-body">
{body_html}
      </div>
      <aside class="blog-cv" lang="en">
        <h2><i class="bi bi-clock-history" aria-hidden="true"></i> In my CV</h2>
        <ul>{cv_links}</ul>
      </aside>
      <div class="blog-comments">
        <h2><i class="bi bi-chat-left-text" aria-hidden="true"></i> 댓글</h2>
        <aside id="comment-sidecar" data-page-id="{esc(p["slug"])}" data-lang="{esc(p["lang"])}"></aside>
      </div>
      <nav class="blog-pager" aria-label="Posts">{pager}</nav>
    </article>
    <script src="/assets/js/comments.js?v=1" defer></script>"""
        files[OUT / p["slug"] / "index.html"] = page(
            c, lang=p["lang"], title=f'{p["title"]} · Dongwoo Nam', description=excerpt(p["body"]),
            path=f'/blog/{p["slug"]}/', body=body)

    # index
    years: dict[str, list] = {}
    for p in posts:
        years.setdefault(p["date"][:4], []).append(p)
    groups = []
    for y, ps in years.items():
        items = "".join(
            f'''<li><a href="/blog/{p["slug"]}/"><time datetime="{p["date"]}">{p["date"][5:].replace("-", ".")}</time><span class="blog-list-title">{esc(p["title"])}</span></a>'''
            f'''<span class="blog-list-cv">{"".join(f'<a href="/?entry={esc(cid)}#timeline" lang="en">{esc(entries[cid]["title"])}</a>' for cid in p["cv"] if cid in entries)}</span></li>'''
            for p in ps)
        groups.append(f'      <section class="blog-year"><h2>{y} <span>{len(ps)}</span></h2><ul class="blog-list">{items}</ul></section>')
    index_body = f"""    <div class="blog-index">
      <nav class="blog-crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / 블로그</nav>
      <header class="blog-head">
        <h1>블로그</h1>
        <p class="blog-intro">각 글에서 관련된 <a href="/#timeline">CV</a> 항목으로 이동할 수 있다.</p>
      </header>
{chr(10).join(groups)}
    </div>"""
    files[OUT / "index.html"] = page(
        c, lang="ko", title="블로그 · Dongwoo Nam",
        description="Dongwoo Nam's Korean-language blog posts on medical school, the national licensing exam, internship, residency and board certification.",
        path="/blog/", body=index_body, og_type="website")

    data = {"posts": [{"slug": p["slug"], "title": p["title"], "date": p["date"], "lang": p["lang"],
                       "url": f'/blog/{p["slug"]}/', "cv": p["cv"]} for p in posts]}
    files[DATA_OUT] = json.dumps(data, ensure_ascii=False, indent=1) + "\n"

    if problems:
        raise BuildError("\n".join(problems))
    return files


def main() -> int:
    check = "--check" in sys.argv[1:]
    try:
        files = build()
    except BuildError as e:
        print(f"FAIL: {e}")
        return 1
    existing = {p for p in OUT.rglob("index.html")} if OUT.exists() else set()
    stale = sorted(existing - set(files))
    if check:
        diff = [p for p, s in files.items() if not p.is_file() or p.read_text(encoding="utf-8") != s]
        if diff or stale:
            for p in diff:
                print(f"out of date: {p.relative_to(ROOT).as_posix()}")
            for p in stale:
                print(f"no source for: {p.relative_to(ROOT).as_posix()}")
            print("FAIL: run python tools/build_blog.py")
            return 1
        print(f"OK: blog/ and data/blog.json match {len(files) - 2} posts in content/blog")
        return 0
    for p in stale:
        p.unlink()
        if not any(p.parent.iterdir()):
            p.parent.rmdir()
    for p, s in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.is_file() or p.read_text(encoding="utf-8") != s:
            p.write_text(s, encoding="utf-8", newline="\n")
    print(f"Wrote {len(files) - 2} posts, blog/index.html and data/blog.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
