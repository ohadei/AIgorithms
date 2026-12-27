from .core import *

SOURCE = '''
def kruskal(n, edges):
    leader = list(range(n))
    size = [1] * n

    def find(x):
        while leader[x] != x:
            x = leader[x]
        return x

    tree = []
    for w, u, v in sorted(edges):           #@init
        a, b = find(u), find(v)             #@look
        if a != b:                          #@skip
            if size[a] > size[b]:
                a, b = b, a
            leader[a] = b
            size[b] += size[a]
            tree.append((w, u, v))          #@take
    return tree                             #@end
'''
PARAMS = [slider("n", "Vertices", 4, 10, 7),
          slider("extra", "Extra edges", 0, 6, 5)]


def trace(p, rng):
    n = p["n"]
    points, pairs = random_graph(n, p["extra"], rng)
    weights = {e: rng.randint(1, 9) for e in pairs}
    edges = [(w, u, v) for (u, v), w in weights.items()]
    ordered = sorted(edges)
    t, leader, size, tree, dropped = Tracer(SOURCE), list(range(n)), [1] * n, [], set()

    def find(x):
        while leader[x] != x:
            x = leader[x]
        return x

    def draw(now=None):
        ec = {(u, v): "tree" for _, u, v in tree}
        ec.update({e: "gone" for e in dropped})
        cls = {v: "done" if size[find(v)] > 1 else "" for v in range(n)}
        if now is not None:
            _, u, v = ordered[now]
            ec[u, v] = "hot"
            cls[u] = cls[v] = "active"
        g = draw_graph(points, pairs, cls, [f"group {name(find(v))}" for v in range(n)], ec, weights)
        out = [g, label(12, 340, "edges", "t strong", 15, "start")]
        for k, (w, u, v) in enumerate(ordered):
            look = "active" if k == now else "done" if (w, u, v) in tree else "off" if (u, v) in dropped else "wait"
            out.append(box(66 + k % 8 * 61, 320 + k // 8 * 34, 58, 30, f"{name(u)}{name(v)}:{w}", look, 14))
        return svg(356 + (len(ordered) - 1) // 8 * 34, *out)

    def add(mark, words, now=None):
        t.add(mark, draw(now), words, total=sum(w for w, _, _ in tree), edges=f"{len(tree)}/{n - 1}")

    add("init", "Sort the edges from cheapest to most expensive. At first, every vertex is a group of its own.")
    for k, (w, u, v) in enumerate(ordered):
        a, b = find(u), find(v)
        add("look", f"The next cheapest edge is {name(u)}{name(v)}, with weight {w}. Are its two ends already connected?", k)
        if a != b:
            if size[a] > size[b]:
                a, b = b, a
            leader[a] = b
            size[b] += size[a]
            tree.append((w, u, v))
            add("take", f"No, they are in different groups. Take the edge, and the two groups become one.")
        else:
            dropped.add((u, v))
            add("skip", f"Yes, both are in group {name(a)}. This edge would close a cycle, so skip it.")
    total = sum(w for w, _, _ in tree)
    add("end", f"Done. {n - 1} edges connect all {n} vertices, for a total weight of {total}. No other choice is cheaper.")
    return (n, edges), tree, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
