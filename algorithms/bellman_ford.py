from .core import *

SOURCE = '''
def bellman_ford(n, edges, s):
    dist = [float("inf")] * n
    dist[s] = 0                             #@init
    for _ in range(n - 1):                  #@round
        for u, v, w in edges:
            if dist[u] + w < dist[v]:       #@keep
                dist[v] = dist[u] + w       #@relax
    for u, v, w in edges:                   #@check
        if dist[u] + w < dist[v]:
            return None  # negative cycle   #@cycle
    return dist                             #@end
'''
PARAMS = [slider("n", "Vertices", 4, 7, 5),
          slider("extra", "Extra edges", 0, 5, 3),
          slider("negative", "Negative edges", 0, 4, 2)]


def trace(p, rng):
    n = p["n"]
    points, plain = random_graph(n, p["extra"], rng)
    # Point spanning-tree edges away from A so that every vertex can be reached.
    pairs, reached, left = [], {0}, list(plain)
    while left:
        for a, b in left:
            if (a in reached) != (b in reached):
                pairs.append((a, b) if a in reached else (b, a))
                reached |= {a, b}
                left.remove((a, b))
                break
        else:
            pairs += [e if rng.random() < .5 else e[::-1] for e in left]
            left = []
    rng.shuffle(pairs)
    minus = set(rng.sample(pairs, min(p["negative"], len(pairs))))
    weights = {e: -rng.randint(1, 4) if e in minus else rng.randint(1, 9) for e in pairs}
    edges = [(u, v, w) for (u, v), w in weights.items()]
    t, inf = Tracer(SOURCE), float("inf")
    dist, parent = [0] + [inf] * (n - 1), {}

    def show(d):
        return "∞" if d == inf else d

    def draw(e=None):
        cls = {v: "wait" for v in range(n) if dist[v] < inf}
        ec = {(u, v): "tree" for v, u in parent.items()}
        if e:
            ec[e] = "hot"
            cls[e[1]] = "active"
        return svg(306, draw_graph(points, pairs, cls, [show(d) for d in dist], ec, weights, True))

    def add(mark, words, e=None, **state):
        t.add(mark, draw(e), words, dist="[" + ", ".join(str(show(d)) for d in dist) + "]", **state)

    add("init", "Start at A with distance 0, and ∞ everywhere else. This algorithm also handles negative weights.")
    for k in range(1, n):
        add("round", f"Round {k} of {n - 1}: go over every edge once, always in the same order.", round=k)
        for u, v, w in edges:
            if dist[u] == inf:
                add("keep", f"Edge {name(u)}→{name(v)}: we have not reached {name(u)} yet, so this edge does not help now.", (u, v), round=k)
                continue
            new = dist[u] + w
            total = f"{dist[u]} + ({w}) = {new}" if w < 0 else f"{dist[u]} + {w} = {new}"
            if new < dist[v]:
                before, dist[v], parent[v] = show(dist[v]), new, u
                add("relax", f"Edge {name(u)}→{name(v)}: {total}. That beats {before}, so update {name(v)}.", (u, v), round=k)
            else:
                add("keep", f"Edge {name(u)}→{name(v)}: {total}. That does not beat {dist[v]}, so nothing changes.", (u, v), round=k)
    add("check", "One last pass over the edges. If any distance could still drop, there must be a negative cycle.")
    for u, v, w in edges:
        if dist[u] + w < dist[v]:
            add("cycle", f"Edge {name(u)}→{name(v)} could still improve {name(v)}. So there is a negative cycle, and shortest paths do not exist: "
                f"each extra lap makes the path cheaper.", (u, v))
            return (n, edges), None, t
    add("end", "Nothing can improve, so every distance is final. The bold edges are shortest paths from A.")
    return (n, edges), dist, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
