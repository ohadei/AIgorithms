"""Draw previews/<page>.png, the picture that chat apps show for a shared link.

pip install playwright && playwright install chromium, then: python -m tools.make_previews
The pictures are stored in git, so publishing the site does not need a browser.
"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from algorithms import run_json
from build import NAME, PAGES, ROOT

FONTS = "https://fonts.googleapis.com/css2?family=Rubik:wght@500;700&display=swap"
LOOK = """body{margin:0;width:1200px;height:630px;background:#0b1f4b;color:#fff;display:grid;grid-template-columns:470px 1fr;gap:40px;align-items:center;padding:48px;box-sizing:border-box}
.name{font-size:38px}h1{font:700 68px/1.05 Rubik,Arial,sans-serif;margin:0 0 20px}p{font:500 27px/1.4 Rubik,Arial,sans-serif;color:#d5def5;margin:0}
.words{height:100%;display:flex;flex-direction:column;justify-content:space-between}
.card{background:#fff;border-radius:12px;padding:24px;height:100%;box-sizing:border-box;display:grid;place-items:center}
.card svg{width:100%;max-height:486px}"""


def draw(show, fonts=f'<link rel="stylesheet" href="{FONTS}">'):
    """`show(html, path)` turns a page into a picture."""
    (ROOT / "previews").mkdir(exist_ok=True)
    style = (ROOT / "web" / "style.css").read_text("utf-8")
    for page in ("home", *PAGES):
        source = "dijkstra" if page == "home" else page
        steps = json.loads(run_json(source, "{}", PAGES[source][3]))["steps"]
        picture = max((x["svg"] for x in steps[len(steps) // 3:]), key=len)     # the step with the most to see
        title = "See how algorithms work" if page == "home" else PAGES[page][0]
        line = f"{len(PAGES)} algorithms, step by step" if page == "home" else PAGES[page][2]
        show(f"""<!DOCTYPE html><html data-theme="light"><head><meta charset="utf-8">{fonts}<style>{style}{LOOK}</style></head><body>
<div class="words"><div>{NAME}</div><div><h1>{title}</h1><p>{line}</p></div><p>Visualization, explanation, proof</p></div>
<div class="card">{picture}</div></body></html>""", ROOT / "previews" / f"{page}.png")


if __name__ == "__main__":
    with sync_playwright() as p:
        tab = p.chromium.launch().new_page(viewport={"width": 1200, "height": 630})

        def show(html, path):
            tab.set_content(html, wait_until="networkidle")
            tab.screenshot(path=path)
        draw(show)
