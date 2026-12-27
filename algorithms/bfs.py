from .core import *

SOURCE = '''
from collections import deque

def bfs(graph, s):
    dist = {s: 0}
    parent = {s: None}
    queue = deque([s])                  #@init
    while queue:
        u = queue.popleft()             #@pop
        for v in graph[u]:
            if v not in dist:           #@skip
                dist[v] = dist[u] + 1   #@visit
                parent[v] = u
                queue.append(v)
    return dist, parent                 #@end
'''
PARAMS = [slider("n", "Vertices", 4, 14, 9),
          slider("extra", "Extra edges", 0, 8, 4)]


def trace(p, rng):
    n = p["n"]
    points, edges = random_graph(n, p["extra"], rng)
    graph = {v: sorted([b for a, b in edges if a == v] + [a for a, b in edges if b == v]) for v in range(n)}
    t = Tracer(SOURCE)
    dist, parent, queue, done = {0: 0}, {0: None}, [0], set()

    def draw(u=None, v=None):
        cls = {x: "done" if x in done else "wait" for x in dist}
        if u is not None:
            cls[u] = "active"
        ec = {edge(x, y): "tree" for x, y in parent.items() if y is not None}
        if v is not None:
            ec[edge(u, v)] = "hot"
        notes = [dist.get(x, "∞") for x in range(n)]
        g = draw_graph(points, edges, cls, notes, ec)
        q = row_of_cells([name(x) for x in queue], 318, {i: "wait" for i in range(len(queue))}, 36, 78, 32)[0]
        return svg(362, g, label(12, 340, "queue", "t strong", 15, "start"), q)

    def add(mark, words, u=None, v=None):
        t.add(mark, draw(u, v), words, queue=[name(x) for x in queue], u=name(u) if u is not None else "–")

    add("init", "Start at A. The distance from A to itself is 0, and A goes into the queue. The number under each vertex is the distance found so far.")
    while queue:
        u = queue.pop(0)
        add("pop", f"Take {name(u)} from the front of the queue and look at each of its neighbors.", u)
        for v in graph[u]:
            if v not in dist:
                dist[v], parent[v] = dist[u] + 1, u
                queue.append(v)
                add("visit", f"{name(v)} is new. We reached it through {name(u)}, so its distance is {dist[u]} + 1 = {dist[v]}. "
                    f"It joins the back of the queue.", u, v)
            else:
                add("skip", f"{name(v)} was already found, at distance {dist[v]}. Leave it alone.", u, v)
        done.add(u)
    add("end", "The queue is empty, so we are done. The bold edges form shortest paths from A to every vertex.")
    return graph, dist, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
