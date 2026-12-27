"""Check the code shown on the site, and the trace behind each animation, against brute force."""
import itertools
import json
import random

import pytest

from algorithms import REGISTRY, run_json
from algorithms.core import new_rng, plain_source, read_params

SEEDS = range(60)


def shown(name, function):
    space = {}
    exec(plain_source(REGISTRY[name].SOURCE), space)
    return space[function]


def random_params(module, seed):
    rng = random.Random(seed)
    return read_params(module.PARAMS, {p["id"]: rng.randint(p["min"], p["max"])
                                       for p in module.PARAMS if p["type"] == "range"})


def floyd(graph, weighted):
    d = {(u, v): 0 if u == v else float("inf") for u in graph for v in graph}
    for u in graph:
        for e in graph[u]:
            v, w = e if weighted else (e, 1)
            d[u, v] = min(d[u, v], w)
    for k, i, j in itertools.product(graph, repeat=3):
        d[i, j] = min(d[i, j], d[i, k] + d[k, j])
    return {v: d[0, v] for v in graph}


@pytest.mark.parametrize("seed", SEEDS)
def test_binary_search(seed):
    m = REGISTRY["binary-search"]
    a, target, index, _ = m.trace(random_params(m, seed), new_rng(seed))
    assert (a[index] == target) if index >= 0 else target not in a
    for x in range(101):
        got = shown("binary-search", "binary_search")(a, x)
        assert a[got] == x if got >= 0 else x not in a


@pytest.mark.parametrize("seed", SEEDS)
def test_merge_sort(seed):
    m = REGISTRY["merge-sort"]
    before, after, _ = m.trace(random_params(m, seed), new_rng(seed))
    assert after == sorted(before) == shown("merge-sort", "merge_sort")(before)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", ["bfs", "dijkstra"])
def test_graphs(name, seed):
    m = REGISTRY[name]
    graph, dist, _ = m.trace(random_params(m, seed), new_rng(seed))
    assert dist == floyd(graph, name == "dijkstra") == shown(name, name)(graph, 0)[0]


@pytest.mark.parametrize("seed", SEEDS)
def test_knapsack(seed):
    m = REGISTRY["knapsack"]
    (weights, values, W), (best, chosen), _ = m.trace(random_params(m, seed), new_rng(seed))
    items = range(len(weights))
    brute = max(sum(values[i] for i in c) for r in range(len(weights) + 1)
                for c in itertools.combinations(items, r) if sum(weights[i] for i in c) <= W)
    assert best == brute == sum(values[i] for i in chosen)
    assert sum(weights[i] for i in chosen) <= W
    assert shown("knapsack", "knapsack")(weights, values, W) == (best, chosen)


@pytest.mark.parametrize("seed", SEEDS)
def test_quick_sort(seed):
    m = REGISTRY["quick-sort"]
    before, after, _ = m.trace(random_params(m, seed), new_rng(seed))
    assert after == sorted(before) == shown("quick-sort", "quick_sort")(list(before))


@pytest.mark.parametrize("seed", SEEDS)
def test_topological_sort(seed):
    m = REGISTRY["topological-sort"]
    graph, order, _ = m.trace(random_params(m, seed), new_rng(seed))
    sort = shown("topological-sort", "topological_sort")
    assert sorted(order) == sorted(graph) and order == sort(graph)
    assert all(order.index(u) < order.index(v) for u in graph for v in graph[u])
    u = next(u for u in graph if graph[u])
    graph[graph[u][0]].append(u)
    with pytest.raises(ValueError):
        sort(graph)


@pytest.mark.parametrize("seed", range(300))
def test_bellman_ford(seed):
    m = REGISTRY["bellman-ford"]
    (n, edges), dist, _ = m.trace(random_params(m, seed), new_rng(seed))
    graph = {v: [(b, w) for a, b, w in edges if a == v] for v in range(n)}
    d = {(u, v): 0 if u == v else float("inf") for u in graph for v in graph}
    for u, v, w in edges:
        d[u, v] = min(d[u, v], w)
    for k, i, j in itertools.product(range(n), repeat=3):
        d[i, j] = min(d[i, j], d[i, k] + d[k, j])
    cycle = any(d[v, v] < 0 and d[0, v] < float("inf") for v in graph)
    assert dist == shown("bellman-ford", "bellman_ford")(n, edges, 0)
    assert dist is None if cycle else dist == [d[0, v] for v in range(n)]


def connects(n, edges):
    seen, grew = {0}, True
    while grew:
        grew = False
        for _, u, v in edges:
            if (u in seen) != (v in seen):
                seen |= {u, v}
                grew = True
    return len(seen) == n


@pytest.mark.parametrize("seed", SEEDS)
def test_kruskal(seed):
    m = REGISTRY["kruskal"]
    params = random_params(m, seed)
    params["n"] = min(params["n"], 7)
    (n, edges), tree, _ = m.trace(params, new_rng(seed))
    brute = min(sum(w for w, _, _ in c) for c in itertools.combinations(edges, n - 1) if connects(n, c))
    assert connects(n, tree) and len(tree) == n - 1
    assert sum(w for w, _, _ in tree) == brute
    assert tree == shown("kruskal", "kruskal")(n, edges)


def is_subsequence(z, x):
    letters = iter(x)
    return all(c in letters for c in z)


@pytest.mark.parametrize("seed", SEEDS)
def test_lcs(seed):
    m = REGISTRY["lcs"]
    (X, Y), z, _ = m.trace(random_params(m, seed), new_rng(seed))
    brute = max(r for r in range(len(X) + 1) for c in itertools.combinations(X, r) if is_subsequence(c, Y))
    assert len(z) == brute and is_subsequence(z, X) and is_subsequence(z, Y)
    assert z == shown("lcs", "lcs")(X, Y)


@pytest.mark.parametrize("name", REGISTRY)
def test_limits(name):
    """Values outside the limits are clamped, so the page cannot be asked for a huge run."""
    m = REGISTRY[name]
    huge = {p["id"]: 10 ** 6 for p in m.PARAMS if p["type"] == "range"}
    top = {p["id"]: p["max"] for p in m.PARAMS if p["type"] == "range"}
    a, b = (run_json(name, json.dumps(x), 1) for x in (huge, top))
    assert a == b and 1 < len(json.loads(a)["steps"]) <= 250


def test_bad_input():
    for values in ("1, x, 3, 4", "1 2", "1 2 3 400", " ".join("1" * 50)):
        assert "error" in json.loads(run_json("merge-sort", json.dumps({"values": values}), 1))
    assert "error" in json.loads(run_json("lcs", json.dumps({"X": "<b>"}), 1))


@pytest.mark.parametrize("name", REGISTRY)
def test_every_step_is_complete(name):
    for seed in range(20):
        for step in json.loads(run_json(name, "{}", seed))["steps"]:
            assert step["text"] and step["svg"].endswith("</svg>")


# ---------- data structures ----------

def keys_of(t):
    return [] if t is None else keys_of(t.left) + [t.key] + keys_of(t.right)


def shape(t):
    return t and (t.key, shape(t.left), shape(t.right))


@pytest.mark.parametrize("seed", SEEDS)
def test_binary_heap(seed):
    m = REGISTRY["binary-heap"]
    params = random_params(m, seed)
    items, (heap, removed), _ = m.trace(params, new_rng(seed))
    push, pop, mine = shown("binary-heap", "push"), shown("binary-heap", "pop"), []
    for x in items:
        push(mine, x)
    out = [pop(mine) for _ in removed]
    assert mine == heap and out == removed == sorted(items)[:len(removed)]
    assert out + [pop(mine) for _ in list(mine)] == sorted(items)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", ["binary-search-tree", "avl-tree"])
def test_trees(name, seed):
    m = REGISTRY[name]
    data, result, _ = m.trace(random_params(m, seed), new_rng(seed))
    space, t = {}, None
    exec(plain_source(m.SOURCE), space)
    keys = data[0] if name == "binary-search-tree" else data
    for k in keys:
        t = space["insert"](t, k)
    assert keys_of(t) == sorted(set(keys))
    if name == "binary-search-tree":
        root, found = result
        assert found == (data[1] in keys)
        assert all(space["search"](t, x) == (x in keys) for x in range(101))
    else:
        root = result
    assert shape(root) == shape(t)


@pytest.mark.parametrize("seed", SEEDS)
def test_hash_table(seed):
    m = REGISTRY["hash-table"]
    (keys, size, target), (table, found), _ = m.trace(random_params(m, seed), new_rng(seed))
    mine = [[] for _ in range(size)]
    for k in keys + keys:
        shown("hash-table", "insert")(mine, k)
    assert mine == table and found == (target in keys)
    assert all(shown("hash-table", "contains")(mine, x) == (x in keys) for x in range(101))


@pytest.mark.parametrize("seed", SEEDS)
def test_union_find(seed):
    m = REGISTRY["union-find"]
    (n, pairs), (parent, size), _ = m.trace(random_params(m, seed), new_rng(seed))
    space, p, s, groups = {}, list(range(n)), [1] * n, [{v} for v in range(n)]
    exec(plain_source(m.SOURCE), space)
    for a, b in pairs:
        joined = space["union"](p, s, a, b)
        ga, gb = (next(g for g in groups if x in g) for x in (a, b))
        assert joined == (ga is not gb)
        if joined:
            groups.remove(gb)
            ga |= gb
    assert (p, s) == (parent, size)
    for a, b in itertools.combinations(range(n), 2):
        assert (space["find"](p, a) == space["find"](p, b)) == any({a, b} <= g for g in groups)


# ---------- the rest ----------

def grid_distances(grid, goal):
    dist, todo = {goal: 0}, [goal]
    for r, c in todo:
        for q in ((r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c)):
            if 0 <= q[0] < len(grid) and 0 <= q[1] < len(grid[0]) and grid[q[0]][q[1]] != "#" and q not in dist:
                dist[q] = dist[r, c] + 1
                todo.append(q)
    return dist


@pytest.mark.parametrize("seed", SEEDS)
def test_a_star(seed):
    m = REGISTRY["a-star"]
    (grid, start, goal), steps, _ = m.trace(random_params(m, seed), new_rng(seed))
    answer = shown("a-star", "a_star")(grid, start, goal)
    assert steps == grid_distances(grid, goal).get(start) == (answer and answer[0])


@pytest.mark.parametrize("seed", SEEDS)
def test_kmp(seed):
    m = REGISTRY["kmp"]
    (T, P), (found, fail), _ = m.trace(random_params(m, seed), new_rng(seed))
    assert found == [i for i in range(len(T)) if T.startswith(P, i)] == shown("kmp", "kmp")(T, P)
    assert fail == shown("kmp", "prefix_table")(P)


def best_tree(weights):
    """Smallest possible total of all inner node weights, trying every way to join."""
    if len(weights) == 1:
        return 0
    return min(weights[i] + weights[j] + best_tree(tuple(sorted(
        [w for k, w in enumerate(weights) if k not in (i, j)] + [weights[i] + weights[j]])))
        for i, j in itertools.combinations(range(len(weights)), 2))


@pytest.mark.parametrize("seed", SEEDS)
def test_huffman(seed):
    m = REGISTRY["huffman"]
    params = random_params(m, seed)
    params["n"] = min(params["n"], 6)
    freq, codes, _ = m.trace(params, new_rng(seed))
    assert codes == shown("huffman", "huffman")(freq)
    assert sum(freq[s] * len(codes[s]) for s in freq) == best_tree(tuple(sorted(freq.values())))
    assert not any(codes[b].startswith(codes[a]) for a, b in itertools.permutations(codes, 2))


def test_euclid():
    m = REGISTRY["euclid"]
    for a, b in itertools.product(range(1, 61), repeat=2):
        g = max(d for d in range(1, a + 1) if a % d == 0 and b % d == 0)
        assert g == shown("euclid", "gcd")(a, b)
        if b % 7 == 0:
            assert g == m.trace(dict(a=a, b=b), None)[1]


@pytest.mark.parametrize("n", range(3, 9))
def test_n_queens(n):
    _, cols, _ = REGISTRY["n-queens"].trace(dict(n=n), None)
    assert cols == shown("n-queens", "n_queens")(n)
    first = next((list(c) for c in itertools.permutations(range(n))
                  if all(abs(c[i] - c[j]) != j - i for i, j in itertools.combinations(range(n), 2))), None)
    assert cols == first


@pytest.mark.parametrize("name", REGISTRY)
def test_drawings_stay_inside(name):
    import re
    for seed in range(60):
        for step in json.loads(run_json(name, json.dumps(random_params(REGISTRY[name], seed)), seed))["steps"]:
            height = float(re.search(r'viewBox="0 0 560 ([\d.]+)"', step["svg"])[1])
            for x, y in re.findall(r'<(?:text|circle)[^>]*?c?x="([-\d.]+)" c?y="([-\d.]+)"', step["svg"]):
                assert -1 <= float(x) <= 561 and 0 <= float(y) <= height
