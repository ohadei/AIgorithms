"""Build the static site into site/. Run: python build.py

Every algorithm gets its own address, such as /dijkstra/. The option --preview writes links
as dijkstra/index.html, for places that do not open a folder's index.html by themselves.
"""
import json
import os
import re
import shutil
import sys
from html import escape
from pathlib import Path

from algorithms import REGISTRY, run_json
from algorithms.core import plain_source

ROOT = Path(__file__).parent
# The public address, used in shared links and in the sitemap. GitHub Pages passes the real one when it publishes,
# at times with http, so it is always turned into https.
SITE_URL = (os.environ.get("SITE_URL") or "https://aigorithmshub.com").rstrip("/").replace("http://", "https://") + "/"
INSTAGRAM_URL = "https://www.instagram.com/aigorithms_hub/"
# Opens a message to the account.
MESSAGE_URL = "https://ig.me/m/aigorithms_hub"
# The site name, with a serif on the I so that it cannot be read as an l.
NAME = '<span class="name"><span class="ai">A<span class="serif-i">I</span></span>gorithmsHub</span>'
LEVELS = {1: "Beginner", 2: "Intermediate", 3: "Advanced"}
# topic id: (title, {page id: (name, running time, one-line description, example seed, level, extra search words)})
TOPICS = {
    "sorting": ("Searching and sorting", {
        "binary-search": ("Binary Search", "O(log n)", "Find a value in a sorted array by crossing out half of it at each step.", 13, 1, "array divide and conquer"),
        "merge-sort": ("Merge Sort", "O(n log n)", "Sort by splitting in half and merging parts that are already sorted.", 22, 1, "sorting stable divide and conquer recursion"),
        "quick-sort": ("Quick Sort", "O(n log n) on average", "Sort by putting one item in its final place, then doing the same on each side.", 21, 2, "sorting pivot partition divide and conquer recursion"),
    }),
    "structures": ("Data structures", {
        "binary-heap": ("Binary Heap", "O(log n)", "Keep the smallest item on top, ready to be taken at any time.", 5, 2, "priority queue heap sort tree min"),
        "binary-search-tree": ("Binary Search Tree", "O(height)", "Store keys in a tree that tells you to go left or right.", 29, 1, "BST insert search"),
        "avl-tree": ("AVL Tree", "O(log n)", "A search tree that turns its branches to stay low.", 30, 3, "balanced BST rotation self-balancing"),
        "hash-table": ("Hash Table", "O(1) on average", "Compute where a key belongs instead of searching for it.", 21, 1, "hash map dictionary set chaining buckets"),
        "union-find": ("Union-Find", "O(log n)", "Join groups and check whether two items are in the same one.", 6, 2, "disjoint sets DSU path compression"),
    }),
    "graphs": ("Graphs", {
        "bfs": ("BFS", "O(V + E)", "Spread through a network ring by ring to find the paths with the fewest edges.", 35, 1, "breadth-first search queue shortest path"),
        "topological-sort": ("Topological Sort", "O(V + E)", "Put tasks in order when some of them must come before others.", 10, 2, "DFS depth-first search DAG dependencies cycle"),
        "dijkstra": ("Dijkstra", "O((V + E) log V)", "Find the shortest route when every road has its own length.", 11, 2, "shortest path weighted greedy"),
        "a-star": ("A* Search", "O(V log V) on a grid", "Find the shortest route faster by aiming at the goal.", 12, 3, "A star pathfinding heuristic grid maze games shortest path"),
        "bellman-ford": ("Bellman-Ford", "O(V · E)", "Find shortest routes even when some weights are negative.", 9, 3, "shortest path negative cycle"),
        "kruskal": ("Kruskal", "O(E log V)", "Connect everything as cheaply as possible, taking the cheapest edges first.", 28, 2, "minimum spanning tree MST greedy"),
    }),
    "dynamic": ("Dynamic programming", {
        "knapsack": ("0/1 Knapsack", "O(nW)", "Fill a limited bag with the most valuable items.", 35, 2, "DP table optimization"),
        "lcs": ("LCS", "O(mn)", "Find the longest sequence of letters that two words share, in order.", 13, 2, "longest common subsequence DP strings diff"),
    }),
    "more": ("Strings and more", {
        "kmp": ("KMP", "O(n + m)", "Find a word in a text without ever going back.", 20, 3, "Knuth-Morris-Pratt string matching pattern search"),
        "huffman": ("Huffman Coding", "O(n log n)", "Compress a message by giving common symbols short codes.", 20, 2, "greedy compression prefix code tree ZIP"),
        "euclid": ("Euclid's Algorithm", "O(log b)", "Find the greatest common divisor by tiling a rectangle with squares.", 1, 1, "GCD number theory greatest common divisor math"),
        "n-queens": ("N-Queens", "O(n² · n!)", "Place queens on a chessboard by trying, failing and going back.", 1, 2, "backtracking chess recursion puzzle"),
    }),
}
PAGES = {page: info for _, items in TOPICS.values() for page, info in items.items()}
TOPIC_OF = {page: topic for topic, (_, items) in TOPICS.items() for page in items}
assert list(PAGES) == list(REGISTRY)


def control(page, p):
    ident = f"{page}-{p['id']}"
    if p["type"] == "range":
        return (f'<label for="{ident}"><span>{p["label"]} ({p["min"]}–{p["max"]}) <output>{p["default"]}</output></span>'
                f'<input type="range" id="{ident}" data-param="{p["id"]}" min="{p["min"]}" max="{p["max"]}" value="{p["default"]}"></label>')
    return (f'<label for="{ident}"><span>{p["label"]}</span><input type="text" id="{ident}" data-param="{p["id"]}" '
            f'maxlength="80" autocomplete="off" placeholder="{escape(p["placeholder"])}"></label>')


def algorithm_page(page, first, link):
    title, cost, tagline, _, level, _ = PAGES[page]
    module, topic, order = REGISTRY[page], TOPIC_OF[page], list(PAGES)
    controls = "".join(control(page, p) for p in module.PARAMS)
    if getattr(module, "RANDOM", True):
        controls += '<button class="new" type="button">New input</button>'
    code = "".join(f"<span>{escape(line) or ' '}</span>" for line in plain_source(module.SOURCE).split("\n"))
    here = order.index(page)
    before, after = order[here - 1] if here else None, order[here + 1] if here + 1 < len(order) else None
    links = (f'<a href="{link(before)}"><span>Previous</span><b>{PAGES[before][0]}</b></a>' if before else "<span></span>") + \
            (f'<a class="after" href="{link(after)}"><span>Next</span><b>{PAGES[after][0]}</b></a>' if after else "")
    article = (ROOT / "content" / f"{page}.html").read_text("utf-8")
    article = re.sub(r'href="#([a-z-]+)"', lambda m: f'href="{link(m[1])}"', article)
    return f'''<main class="algo" id="p-{page}">
<div class="wrap top"><h1>{title}</h1><p>{tagline}</p>
<p class="facts"><a href="{link("", topic)}">{TOPICS[topic][0]}</a><span>{LEVELS[level]}</span><span>{cost}</span></p></div>
<div class="lab"><div class="wrap">
<div class="controls">{controls}</div>
<p class="note" role="status"></p>
<div class="board"><div class="stage"><div class="pic">{first["svg"]}</div><p class="say">{escape(first["text"])}</p>
<input type="range" class="time" id="{page}-time" min="0" max="1" value="0" aria-label="Position in the visualization">
<div class="bar"><button class="play main" type="button">Play</button><button class="prev" type="button">Back</button><button class="next" type="button">Next</button><span class="count"></span></div>
<label class="speed" for="{page}-speed">Speed: slow <input type="range" class="pace" id="{page}-speed" min="1" max="10" value="4"> fast</label></div>
<div class="code"><h2>The Python code</h2><pre>{code}</pre><div class="state"></div></div></div>
</div></div>
<article class="wrap read">{article}</article>
<aside class="wrap feedback"><p><b>Found a bug or have an idea?</b> Tell us what to fix or improve in {title}.</p><a href="{MESSAGE_URL}">Message us on Instagram</a></aside>
<nav class="wrap around" aria-label="More algorithms">{links}</nav>
</main>'''


def thumbnail(steps):
    """A small picture for the list on the home page: the busiest step with a highlight, without its text, cut to its shapes."""
    def shapes(step):
        return re.sub(r'<text.*?</text>|<circle[^>]*class="halo"[^>]*>|<rect[^>]*class="cell (?:off|empty)"[^>]*>', "", step["svg"])
    drawing = max((shapes(step) for step in steps[len(steps) // 3:]),
                  key=lambda d: ("active" in d or "hot" in d, len(d)))
    left, top, right, bottom = [], [], [], []
    for kind, tag in re.findall(r"<(rect|circle|line) ([^>]*)>", drawing):
        a = {k: float(v) for k, v in re.findall(r'\b(x1|x2|y1|y2|x|y|cx|cy|r|width|height)="(-?[\d.]+)"', tag)}
        if kind == "rect":
            x1, y1, x2, y2 = a["x"], a["y"], a["x"] + a["width"], a["y"] + a["height"]
        elif kind == "circle":
            x1, y1, x2, y2 = a["cx"] - a["r"], a["cy"] - a["r"], a["cx"] + a["r"], a["cy"] + a["r"]
        else:
            x1, x2, y1, y2 = *sorted((a["x1"], a["x2"])), *sorted((a["y1"], a["y2"]))
        left.append(x1), top.append(y1), right.append(x2), bottom.append(y2)
    x, y = min(left) - 4, min(top) - 4
    inside = drawing[drawing.index(">") + 1:]
    return f'<svg class="thumb" viewBox="{x:g} {y:g} {max(right) + 4 - x:g} {max(bottom) + 4 - y:g}" aria-hidden="true">{inside}'


def home_page(steps, at, link):
    demo = steps["dijkstra"][at]
    fill = {
        "COUNT": str(len(PAGES)), "START": link("binary-search"),
        "CHIPS": '<button type="button" data-topic="" aria-pressed="true">All</button>' + "".join(
            f'<button type="button" data-topic="{t}" aria-pressed="false">{title}</button>' for t, (title, _) in TOPICS.items()),
        "LIST": "".join(f'<section data-topic="{t}"><h2>{title}</h2>' + "".join(
            f'<a href="{link(p)}" data-level="{v[4]}" data-words="{escape(" ".join((v[0], v[2], v[5], title)).lower())}">'
            f'{thumbnail(steps[p])}<b>{v[0]}</b><span>{v[2]}</span><span class="o">{v[1]}</span><span class="l">{LEVELS[v[4]]}</span></a>'
            for p, v in items.items()) + "</section>" for t, (title, items) in TOPICS.items()),
        "DEMO_AT": str(at), "DEMO_SVG": demo["svg"], "DEMO_TEXT": escape(demo["text"]),
    }
    return replace((ROOT / "web" / "home.html").read_text("utf-8"), fill)


def replace(html, fill):
    for key, value in fill.items():
        html = html.replace("{{" + key + "}}", value)
    return html


def frame(body, page, title, description, root, link):
    """The parts that all pages share. `root` leads from this page back to the top of the site."""
    return replace((ROOT / "web" / "frame.html").read_text("utf-8"), {
        "BODY": body, "TITLE": escape(title), "DESCRIPTION": escape(description), "NAME": NAME, "ROOT": root, "HOME": link(""),
        "NAV": "".join(f'<a href="{link("", t)}"{" aria-current=page" if page and TOPIC_OF[page] == t else ""}>{name}</a>'
                       for t, (name, _) in TOPICS.items()),
        "ADDRESS": SITE_URL + (page + "/" if page else ""), "PICTURE": f"{SITE_URL}previews/{page or 'home'}.png",
        "INSTAGRAM": INSTAGRAM_URL,
        "MESSAGE": MESSAGE_URL,
    })


def main(out=ROOT / "site", preview=False):
    if out.exists():
        shutil.rmtree(out)
    index = "index.html" if preview else ""

    def write(name, data):
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False), "utf-8")

    def linker(root):
        def link(page, anchor=""):
            return (root + (page + "/" if page else "") + index or "./") + ("#" + anchor if anchor else "")
        return link

    steps = {}
    for page, info in PAGES.items():
        steps[page] = json.loads(run_json(page, "{}", info[3]))["steps"]
        write(f"data/{page}.json", {"seed": info[3], "steps": steps[page]})
        body = algorithm_page(page, steps[page][0], linker("../"))
        write(f"{page}/index.html", frame(
            body, page, f"{info[0]}: visualization, explanation and proof | AIgorithmsHub",
            f"{info[2]} Step-by-step {info[0]} visualization with Python code, a simple explanation and a formal proof.",
            "../", linker("../")))
    about = "See how algorithms work: step-by-step visualizations you control, simple explanations and full formal proofs."
    at = 12
    write("index.html", frame(home_page(steps, at, linker("")), "", "AIgorithmsHub: see how algorithms work",
                              about, "", linker("")))
    lost = '<main class="wrap lost"><h1>This page does not exist</h1><p>The address may have changed. All the algorithms are on the home page.</p></main>'
    # A missing page can be at any depth, so everything on it uses the full address.
    write("404.html", frame(lost, "", "Page not found | AIgorithmsHub", about, SITE_URL, linker(SITE_URL)))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{SITE_URL}{p + '/' if p else ''}</loc></url>\n" for p in ("", *PAGES)) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    write("data/engine.json", {"code": {f.name: f.read_text("utf-8") for f in sorted((ROOT / "algorithms").glob("*.py"))},
                               "sizes": {f.name: f.stat().st_size for f in (ROOT / "runtime").glob("python-*.json")}})
    for name in ("style.css", "app.js"):
        shutil.copy(ROOT / "web" / name, out / name)
    for name in ("runtime", "previews"):
        shutil.copytree(ROOT / name, out / name)
    print("built", out)


if __name__ == "__main__":
    main(preview="--preview" in sys.argv)
