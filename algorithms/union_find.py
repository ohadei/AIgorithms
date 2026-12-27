from .core import *

SOURCE = '''
def find(parent, x):
    root = x
    while parent[root] != root:
        root = parent[root]                 #@climb
    while parent[x] != root:
        parent[x], x = root, parent[x]      #@compress
    return root

def union(parent, size, a, b):
    a, b = find(parent, a), find(parent, b) #@ask
    if a == b:
        return False                        #@same
    if size[a] < size[b]:
        a, b = b, a
    parent[b] = a                           #@join
    size[a] += size[b]
    return True
'''
PARAMS = [slider("n", "Items", 4, 12, 8),
          slider("ops", "Unions", 2, 14, 8)]


def find(parent, x):
    root = x
    while parent[root] != root:
        root = parent[root]
    while parent[x] != root:
        parent[x], x = root, parent[x]
    return root


def trace(p, rng):
    n = p["n"]
    pairs = [tuple(rng.sample(range(n), 2)) for _ in range(p["ops"])]
    t, parent, size = Tracer(SOURCE), list(range(n)), [1] * n

    def draw(cls=None, hot=()):
        children = {v: [c for c in range(n) if parent[c] == v and c != v] for v in range(n)}
        points, next_x = [None] * n, 0

        def place(v, depth):
            nonlocal next_x
            xs = [place(c, depth + 1) for c in children[v]]
            if not xs:
                xs = [next_x]
                next_x += 1
            x = sum(xs) / len(xs)
            points[v] = (x, depth)
            return x

        for v in range(n):
            if parent[v] == v:
                place(v, 0)
        step = WIDTH / max(next_x, 5)
        points = [((x + .5) * step, 26 + 74 * d) for x, d in points]
        links = {(c, parent[c]): "hot" if c in hot else "" for c in range(n) if parent[c] != c}
        notes = [f"size {size[v]}" if parent[v] == v else "" for v in range(n)]
        return svg(68 + 74 * (n.bit_length() - 1), draw_graph(points, list(links), cls or {}, notes, links, directed=True))

    def add(mark, words, cls=None, hot=()):
        t.add(mark, draw(cls, hot), words, parent="[" + ", ".join(name(x) for x in parent) + "]")

    add("ask", "At first every item is a group of its own. In each group, arrows lead to one item, the root, which stands for the whole group.")
    for a, b in pairs:
        add("ask", f"Join the groups of {name(a)} and {name(b)}. First follow the arrows from each one to its root.", {a: "active", b: "active"})
        roots = []
        for x in (a, b):
            path = [x]
            while parent[path[-1]] != path[-1]:
                path.append(parent[path[-1]])
            root = path[-1]
            if len(path) > 2:
                add("climb", f"{name(x)} is {len(path) - 1} arrows away from its root {name(root)}. Make the way shorter for next time.",
                    {**{v: "wait" for v in path}, root: "done"}, path[:-1])
            find(parent, x)
            if len(path) > 2:
                add("compress", f"Now every item on that path points straight to {name(root)}.",
                    {**{v: "wait" for v in path}, root: "done"}, path[:-1])
            roots.append(root)
        ra, rb = roots
        if ra == rb:
            add("same", f"Both lead to {name(ra)}, so {name(a)} and {name(b)} are already in one group. Nothing changes.", {ra: "done", **{v: "active" for v in (a, b) if v != ra}})
            continue
        if size[ra] < size[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        size[ra] += size[rb]
        add("join", f"The roots are {name(roots[0])} and {name(roots[1])}. The smaller group joins the larger one, so {name(rb)} now points to {name(ra)}.",
            {ra: "done", rb: "active"}, [rb])
    return (n, pairs), (parent, size), t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
