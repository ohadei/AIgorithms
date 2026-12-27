from .core import *

SOURCE = '''
def topological_sort(graph):
    state = {v: "new" for v in graph}
    order = []                              #@init

    def visit(u):
        state[u] = "open"                   #@open
        for v in graph[u]:
            if state[v] == "open":
                raise ValueError("cycle")   #@cycle
            if state[v] == "new":           #@check
                visit(v)                    #@go
        state[u] = "done"
        order.append(u)                     #@close

    for u in graph:
        if state[u] == "new":
            visit(u)                        #@root
    return order[::-1]                      #@end
'''
PARAMS = [slider("n", "Vertices", 4, 12, 7),
          slider("extra", "Extra edges", 0, 8, 4)]


def trace(p, rng):
    n = p["n"]
    points, plain = random_graph(n, p["extra"], rng)
    rank = list(range(n))
    rng.shuffle(rank)
    edges = [(a, b) if rank[a] < rank[b] else (b, a) for a, b in plain]
    graph = {v: sorted(b for a, b in edges if a == v) for v in range(n)}
    t, state, order, used = Tracer(SOURCE), {v: "new" for v in range(n)}, [], {}

    def draw(u=None, hot=None):
        look = {"new": "", "open": "wait", "done": "done"}
        cls = {v: look[s] for v, s in state.items()}
        if u is not None:
            cls[u] = "active"
        ec = dict(used)
        if hot:
            ec[hot] = "hot"
        g = draw_graph(points, edges, cls, [state[v] for v in range(n)], ec, directed=True)
        shown = [name(v) for v in reversed(order)]
        row = row_of_cells([""] * (n - len(shown)) + shown, 318,
                           {i: "done" if i >= n - len(shown) else "empty" for i in range(n)}, 36, 78, 32)[0]
        return svg(362, g, label(12, 340, "result", "t strong", 15, "start"), row)

    def add(mark, words, u=None, hot=None):
        t.add(mark, draw(u, hot), words, order=[name(v) for v in order])

    add("init", "An arrow from X to Y means X must come before Y. We need one line that respects every arrow.")

    def visit(u):
        state[u] = "open"
        add("open", f"Open {name(u)}. It can only be finished after everything it points to.", u)
        for v in graph[u]:
            if state[v] == "new":
                add("go", f"{name(u)} points to {name(v)}, which is new. Go there first.", u, (u, v))
                used[u, v] = "tree"
                visit(v)
            else:
                add("check", f"{name(u)} points to {name(v)}, which is already in the result. That is fine: {name(u)} will be placed before it.", u, (u, v))
        state[u] = "done"
        order.append(u)
        add("close", f"Everything {name(u)} points to is already placed, so put {name(u)} at the front of the result.")

    for u in range(n):
        if state[u] == "new":
            if u:
                add("root", f"{name(u)} has not been reached yet, so start again from it.")
            visit(u)
    add("end", "Done. Read the result from left to right: every arrow points forward.")
    return graph, order[::-1], t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
