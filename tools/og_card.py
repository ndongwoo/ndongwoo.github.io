#!/usr/bin/env python3
"""Render assets/img/og-card.jpg (1200x630), the Open Graph / social preview image.

Uses the same hero art as the page (tools/hero_art.py) and the same facts as the hero.
Needs a local Chrome or Edge for the headless screenshot and Pillow for the JPEG.  python tools/og_card.py
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hero_art  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets/img/og-card.jpg"
CSS = (ROOT / "assets/css/site.css").read_text(encoding="utf-8")

CARD = """<!doctype html><meta charset="utf-8"><style>
{css}
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
.card{{position:relative;width:1200px;height:630px;box-sizing:border-box;padding:84px 0 0 84px;
  font-family:var(--font-sans);color:#fff;
  background:radial-gradient(ellipse 70% 95% at 80% 45%,#12304f 0%,#0b1d33 48%,#050d18 100%)}}
.card .hero-art{{position:absolute;right:40px;top:28px;height:574px;width:auto;aspect-ratio:640/820}}
h1{{margin:0 0 8px;font-size:72px;font-weight:700;line-height:1.05}}
.deg{{margin:0 0 34px;font-size:26px;font-weight:600;letter-spacing:.16em;color:#8fd3ee}}
.role{{display:inline-block;margin:0 0 22px;padding-bottom:8px;border-bottom:4px solid #149ddd;font-size:34px;font-weight:600}}
.fields{{margin:0 0 12px;font-size:22px;color:#c9d7e6}} .fields span{{color:#8fd3ee;margin:0 .4em}}
.affil{{margin:0;font-size:20px;color:#aebfd1}}
.url{{position:absolute;left:84px;bottom:56px;font-size:20px;color:#8fd3ee;letter-spacing:.04em}}
</style><div class="card">{svg}
<h1>Dongwoo NAM</h1><p class="deg">MD, MS, PhD</p>
<p class="role">Otologic Surgeon &amp; Physician-Scientist</p>
<p class="fields">Otology &amp; Neurotology<span>·</span>Biostatistics<span>·</span>Medical AI</p>
<p class="affil">Clinical Professor, SMG-SNU Boramae Medical Center, Seoul</p>
<p class="url">nam.md</p></div>"""


def browser():
    for c in [os.environ.get("CHROME"), shutil.which("chrome"), shutil.which("google-chrome"), shutil.which("msedge"),
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]:
        if c and pathlib.Path(c).exists():
            return c
    raise SystemExit("Chrome/Edge not found; set CHROME=/path/to/browser")


def main():
    from PIL import Image  # pip install pillow
    # Everything temporary, the screenshot included, lives in this directory and is removed with it.
    with tempfile.TemporaryDirectory() as tmp:
        page = pathlib.Path(tmp) / "og.html"
        png = pathlib.Path(tmp) / "og-card.png"
        page.write_text(CARD.format(css=CSS, svg=hero_art.svg()), encoding="utf-8")
        subprocess.run([browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/p",
                        "--window-size=1200,630", "--force-device-scale-factor=1", f"--screenshot={png}", page.as_uri()],
                       check=True, capture_output=True)
        with Image.open(png) as im:
            im.convert("RGB").save(OUT, quality=86, optimize=True, progressive=True)
    print(f"{OUT} ({OUT.stat().st_size} B)")


if __name__ == "__main__":
    main()
