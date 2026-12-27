import heapq
from .core import *

SOURCE = '''
import heapq

def dijkstra(graph, s):
    dist = {v: float("inf") for v in graph}
    parent = {s: None}
    dist[s] = 0
    done = set()
    heap = [(0, s)]                         #@init
    while heap:
        d, u = heapq.heappop(heap)
        if u in done:
            continue                        #@stale
        done.add(u)                         #@pop
        for v, w in graph[u]:
            if dist[u] + w < dist[v]:       #@keep
                dist[v] = dist[u] + w       #@relax
                parent[v] = u
                heapq.heappush(heap, (dist[v], v))
    return dist, parent                     #@end
'''
PARAMS = [slider("n", "Vertices", 4, 12, 7),
          slider("extra", "Extra edges", 0, 8, 5)]


def trace(p, rng):
    n = p["n"]
    points, edges = random_graph(n, p["extra"], rng)
    weights = {e: rng.randint(1, 9) for e in edges}
    graph = {v: [] for v in range(n)}
    for (a, b), w in weights.items():
        graph[a].append((b, w))
        graph[b].append((a, w))
    t, inf = Tracer(SOURCE), float("inf")
    dist, parent, done, heap = {v: inf for v in range(n)}, {0: None}, set(), [(0, 0)]
    dist[0] = 0

    def show(d):
        return "∞" if d == inf else d

    def draw(u=None, v=None):
        cls = {x: "done" if x in done else "wait" for x in range(n) if dist[x] < inf}
        if u is not None:
            cls[u] = "active"
        ec = {edge(x, y): "tree" for x, y in parent.items() if y is not None}
        if v is not None:
            ec[edge(u, v)] = "hot"
        g = draw_graph(points, edges, cls, [show(dist[x]) for x in range(n)], ec, weights)
        items = [f"{name(x)}:{d}" for d, x in sorted(heap)]
        q = row_of_cells(items, 318, {i: "wait" for i in range(len(items))},
                         min(52, 478 / max(1, len(items))), 72, 32, 14)[0]
        return svg(362, g, label(12, 340, "heap", "t strong", 15, "start"), q)

    def add(mark, words, u=None, v=None):
        t.add(mark, draw(u, v), words, u=name(u) if u is not None else "–",
              done="{" + ", ".join(name(x) for x in sorted(done)) + "}")

    add("init", "Start at A with distance 0. We know no route to the other vertices yet, so their distance is ∞.")
    while heap:
        d, u = heapq.heappop(heap)
        if u in done:
            add("stale", f"An old entry for {name(u)} came out, with distance {d}. That vertex is already closed at {dist[u]}, so skip it.")
            continue
        done.add(u)
        add("pop", f"Of all the open vertices, {name(u)} is the closest, at distance {d}. Close it. This distance is final.", u)
        for v, w in graph[u]:
            new = dist[u] + w
            if new < dist[v]:
                before, dist[v], parent[v] = show(dist[v]), new, u
                heapq.heappush(heap, (new, v))
                add("relax", f"Going through {name(u)}, we reach {name(v)} in {dist[u]} + {w} = {new}. That beats {before}, so update it.", u, v)
            else:
                add("keep", f"Going through {name(u)}, we reach {name(v)} in {dist[u]} + {w} = {new}. That does not beat {dist[v]}, so nothing changes.", u, v)
    add("end", "Every vertex is closed. The bold edges are the shortest paths from A.")
    return graph, dist, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
