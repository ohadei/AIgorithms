import heapq
from .core import *

SOURCE = '''
import heapq

def neighbors(grid, p):
    for r, c in ((p[0], p[1] + 1), (p[0] + 1, p[1]), (p[0], p[1] - 1), (p[0] - 1, p[1])):
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]) and grid[r][c] != "#":
            yield r, c

def a_star(grid, start, goal):
    def h(p):
        return abs(p[0] - goal[0]) + abs(p[1] - goal[1])

    g, parent, done = {start: 0}, {start: None}, set()
    heap = [(h(start), h(start), start)]                #@init
    while heap:
        f, _, p = heapq.heappop(heap)
        if p in done:
            continue
        if p == goal:
            return g[p], parent                         #@goal
        done.add(p)                                     #@close
        for q in neighbors(grid, p):
            if g[p] + 1 < g.get(q, float("inf")):
                g[q] = g[p] + 1
                parent[q] = p
                heapq.heappush(heap, (g[q] + h(q), h(q), q))
    return None                                         #@fail
'''
PARAMS = [slider("cols", "Grid width", 5, 12, 10),
          slider("rows", "Grid height", 3, 7, 6),
          slider("walls", "Walls (%)", 0, 40, 25)]


def neighbors(grid, p):
    for r, c in ((p[0], p[1] + 1), (p[0] + 1, p[1]), (p[0], p[1] - 1), (p[0] - 1, p[1])):
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]) and grid[r][c] != "#":
            yield r, c


def trace(p, rng):
    rows, cols = p["rows"], p["cols"]
    start, goal = (rows // 2, 0), (rng.randrange(rows), cols - 1)
    cells = [(r, c) for r in range(rows) for c in range(cols) if (r, c) not in (start, goal)]
    walls = set(rng.sample(cells, len(cells) * p["walls"] // 100))
    grid = ["".join("#" if (r, c) in walls else "." for c in range(cols)) for r in range(rows)]
    t, g, parent, done = Tracer(SOURCE), {start: 0}, {start: None}, set()

    def h(q):
        return abs(q[0] - goal[0]) + abs(q[1] - goal[1])

    heap = [(h(start), h(start), start)]
    size = min(46, (WIDTH - 8) / cols)
    left = (WIDTH - size * cols) / 2

    def draw(now=None, path=()):
        out = []
        for r in range(rows):
            for c in range(cols):
                q = (r, c)
                look = ("wall" if q in walls else "active" if q == now or q in path else "done" if q in done
                        else "wait" if q in g else "empty")
                words = "S" if q == start else "G" if q == goal else g.get(q, "")
                out.append(box(left + c * size + 1, 4 + r * size, size - 2, size - 2, words, look, 16))
        return svg(8 + rows * size, *out)

    def add(mark, words, now=None, path=(), **state):
        t.add(mark, draw(now, path), words, **state, closed=len(done))

    add("init", f"Walk from S to G, one cell at a time, around the walls. Even with no walls, S is {h(start)} steps from G. A* uses this kind of estimate to choose where to look.")
    while heap:
        f, _, q = heapq.heappop(heap)
        if q in done:
            continue
        if q == goal:
            path = [q]
            while parent[path[-1]]:
                path.append(parent[path[-1]])
            add("goal", f"We reached G in {g[q]} steps, and no route is shorter. A* closed {len(done)} of the {rows * cols - len(walls)} open cells.", path=path, steps=g[q])
            return (grid, start, goal), g[q], t
        done.add(q)
        for x in neighbors(grid, q):
            if g[q] + 1 < g.get(x, float("inf")):
                g[x], parent[x] = g[q] + 1, q
                heapq.heappush(heap, (g[x] + h(x), h(x), x))
        add("close", f"Close this cell: {g[q]} steps from S, and at least {h(q)} more to G. The total estimate is {g[q]} + {h(q)} = {f}, the lowest of all waiting cells.",
            q, g=g[q], h=h(q), f=f)
    add("fail", "Nothing is left to try. The walls block every route from S to G.")
    return (grid, start, goal), None, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
