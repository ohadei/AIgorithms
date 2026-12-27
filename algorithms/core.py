"""Shared building blocks: parameters, steps, SVG drawing and random graphs."""
import random
from html import escape

WIDTH = 560


class InputError(ValueError):
    """The visitor typed something the visualization cannot use."""


def slider(id, label, low, high, default):
    return dict(type="range", id=id, label=label, min=low, max=high, default=default)


def text(id, label, placeholder=""):
    return dict(type="text", id=id, label=label, placeholder=placeholder, default="")


def read_params(schema, raw):
    """Clamp every value to the limits in the schema. Never trust the browser."""
    clean = {}
    for p in schema:
        value = raw.get(p["id"], p["default"])
        if p["type"] == "range":
            clean[p["id"]] = max(p["min"], min(p["max"], int(value)))
        else:
            clean[p["id"]] = str(value).strip()
    return clean


def parse_numbers(raw, low_count, high_count, low=1, high=99):
    try:
        numbers = [int(x) for x in raw.replace(",", " ").split()]
    except ValueError:
        raise InputError("Please enter whole numbers only, separated by commas.")
    if not low_count <= len(numbers) <= high_count:
        raise InputError(f"Please enter between {low_count} and {high_count} numbers. You entered {len(numbers)}.")
    if any(not low <= x <= high for x in numbers):
        raise InputError(f"Each number must be between {low} and {high}.")
    return numbers


def parse_word(raw, longest):
    word = raw.upper()
    if len(word) > longest or not (word.isascii() and word.isalnum()):
        raise InputError(f"Each word can have up to {longest} letters or digits, with no spaces.")
    return word


class Tracer:
    """Collects the steps of one run. `source` marks code lines with `#@name`."""

    def __init__(self, source):
        self.lines, self.marks = [], {}
        for number, line in enumerate(source.strip("\n").split("\n")):
            code, _, mark = line.partition("#@")
            self.lines.append(code.rstrip())
            for m in mark.split():
                self.marks[m] = number
        self.steps = []

    def add(self, mark, svg, text, **state):
        # Keep a sum such as 3 + 4 = 7 on one line.
        text = text.replace(" + ", "\u00a0+\u00a0").replace(" = ", "\u00a0=\u00a0")
        self.steps.append(dict(line=self.marks[mark], svg=svg, text=text,
                               state=[[k, str(v)] for k, v in state.items()]))


def plain_source(source):
    return "\n".join(Tracer(source).lines)


# ---------- drawing ----------

def svg(height, *parts):
    return (f'<svg viewBox="0 0 {WIDTH} {height}" role="img" aria-label="Visualization" '
            f'direction="ltr">{"".join(parts)}</svg>')


def label(x, y, content, cls="t", size=15, anchor="middle"):
    return (f'<text x="{x:g}" y="{y:g}" class="{cls}" font-size="{size}" '
            f'text-anchor="{anchor}">{escape(str(content))}</text>')


def box(x, y, w, h, content="", cls="", size=16):
    out = f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="4" class="cell {cls}"/>'
    if content != "":
        out += label(x + w / 2, y + h / 2 + size * .35, content, f"t on-{cls or 'plain'}", size)
    return out


def row_of_cells(values, y, classes, cell=None, left=None, h=38, size=16):
    """Draw a list as adjacent boxes. Returns (svg, x-of-index function, cell width)."""
    n = max(1, len(values))
    cell = cell or min(48, (WIDTH - 20) / n)
    left = (WIDTH - cell * len(values)) / 2 if left is None else left
    out = "".join(box(left + i * cell + 1, y, cell - 2, h, v, classes.get(i, ""), size)
                  for i, v in enumerate(values))
    return out, (lambda i: left + (i + .5) * cell), cell


# ---------- random planar-looking graphs ----------

def _cross(p, q, r, s):
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return side(p, q, r) * side(p, q, s) < 0 and side(r, s, p) * side(r, s, q) < 0


def _near(p, a, b, gap=30):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return (a[0] + t * dx - p[0]) ** 2 + (a[1] + t * dy - p[1]) ** 2 < gap ** 2


def _spanning(n, edges):
    group = list(range(n))

    def find(x):
        while group[x] != x:
            x = group[x]
        return x
    tree = []
    for a, b in edges:
        if find(a) != find(b):
            group[find(a)] = find(b)
            tree.append((a, b))
    return tree


def random_graph(n, extra, rng):
    """A connected graph with n vertices whose edges do not cross when drawn."""
    cols = 3 if n <= 6 else 4 if n <= 9 else 5
    rows = -(-n // cols)
    for _ in range(200):
        points = []
        for i in range(n):
            r, c = divmod(i, cols)
            in_row = min(cols, n - r * cols)
            points.append((WIDTH * (c + .5) / in_row + rng.uniform(-14, 14),
                           44 + (212 * r / max(1, rows - 1)) + rng.uniform(-14, 14)))
        pairs = sorted(((a, b) for a in range(n) for b in range(a + 1, n)),
                       key=lambda e: (points[e[0]][0] - points[e[1]][0]) ** 2
                       + (points[e[0]][1] - points[e[1]][1]) ** 2)
        kept = []
        for a, b in pairs:
            if any(_near(points[k], points[a], points[b]) for k in range(n) if k not in (a, b)):
                continue
            if any(_cross(points[a], points[b], points[c], points[d]) for c, d in kept):
                continue
            kept.append((a, b))
        rng.shuffle(kept)
        tree = _spanning(n, kept)
        if len(tree) == n - 1:
            rest = [e for e in kept if e not in tree]
            return points, sorted(tree + rest[:extra])
    raise RuntimeError("could not draw a graph")


def draw_graph(points, edges, node_class, notes, edge_class, weights=None, directed=False,
               names=None, radius=19):
    out = []
    for a, b in edges:
        (x1, y1), (x2, y2) = points[a], points[b]
        out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
                   f'class="edge {edge_class.get((a, b), "")}"/>')
        if directed:
            length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
            ux, uy = (x2 - x1) / length, (y2 - y1) / length
            tip, back = (x2 - 21 * ux, y2 - 21 * uy), (x2 - 36 * ux, y2 - 36 * uy)
            out.append(f'<path d="M{tip[0]:.0f} {tip[1]:.0f}L{back[0] - 7 * uy:.0f} {back[1] + 7 * ux:.0f}'
                       f'L{back[0] + 7 * uy:.0f} {back[1] - 7 * ux:.0f}Z" class="head {edge_class.get((a, b), "")}"/>')
    if weights:
        for a, b in edges:
            x, y = (points[a][0] + points[b][0]) / 2, (points[a][1] + points[b][1]) / 2
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="11" class="halo"/>')
            out.append(label(round(x), round(y) + 5, weights[a, b], "t weight", 15))
    for v, (x, y) in enumerate(points):
        cls = node_class.get(v, "")
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{radius}" class="node {cls}"/>')
        out.append(label(round(x), round(y) + 6, names[v] if names else name(v), f"t on-{cls or 'plain'}", 17))
        out.append(label(round(x), round(y) + radius + 17, notes[v], "t note", 14))
    return "".join(out)


def name(v):
    return "ABCDEFGHIJKLMNOP"[v]


class Node:
    """A node of a binary search tree."""

    def __init__(self, key):
        self.key, self.left, self.right, self.height = key, None, None, 1


def tree_nodes(t, depth=0):
    """All (node, depth) pairs of a binary tree, from left to right."""
    return [] if t is None else tree_nodes(t.left, depth + 1) + [(t, depth)] + tree_nodes(t.right, depth + 1)


def draw_search_tree(root, keys, deepest, cls, notes=None, hot=()):
    """Each key keeps the same column in every step. `deepest` is the largest depth in the whole run."""
    column = {k: (i + .5) * WIDTH / len(keys) for i, k in enumerate(sorted(keys))}
    gap = min(62, 250 / max(1, deepest))
    nodes = tree_nodes(root)
    index = {id(t): i for i, (t, _) in enumerate(nodes)}
    links = {(index[id(t)], index[id(c)]): "hot" if c.key in hot else ""
             for t, _ in nodes for c in (t.left, t.right) if c}
    points = [(column[t.key], 26 + d * gap) for t, d in nodes]
    return svg(80 + deepest * gap, draw_graph(
        points, list(links), {i: cls.get(t.key, "") for i, (t, _) in enumerate(nodes)},
        [(notes or {}).get(t.key, "") for t, _ in nodes], links, names=[t.key for t, _ in nodes], radius=17))


def edge(a, b):
    return (min(a, b), max(a, b))


def new_rng(seed):
    return random.Random(int(seed))
