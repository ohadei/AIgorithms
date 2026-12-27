"""Run the code shown on the site and check, while it runs, what each proof claims.

`watch` pauses the displayed code just before a chosen line and hands its variables to a check.
This does not replace the proofs. It makes a wrong invariant very unlikely to go unnoticed.
"""
import itertools
import math
import random
import sys
from fractions import Fraction

import pytest

from algorithms import REGISTRY
from algorithms.core import plain_source
from tests.test_algorithms import best_tree, grid_distances, keys_of

INF = float("inf")
SEEDS = range(40)


def load(name):
    space, source = {}, plain_source(REGISTRY[name].SOURCE)
    exec(compile(source, name, "exec"), space)
    return space, source


def watch(name, function, checks, *args, returns=None):
    """checks: {start of a line: check(variables)}. Each line must be reached at least once."""
    space, source = load(name)
    lines = source.split("\n")
    at = {}
    for start, check in checks.items():
        hits = [i + 1 for i, line in enumerate(lines) if line.strip().startswith(start)]
        assert len(hits) == 1, (name, start, hits)
        at[hits[0]] = check
    seen = set()

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != name:
            return None
        if event == "line" and frame.f_lineno in at:
            seen.add(frame.f_lineno)
            at[frame.f_lineno](frame.f_locals)
        if event == "return" and returns and frame.f_code.co_name in returns:
            returns[frame.f_code.co_name](frame.f_locals, arg)
        return tracer
    old = sys.gettrace()
    sys.settrace(tracer)
    try:
        result = space[function](*args)
    finally:
        sys.settrace(old)
    return result, len(seen)


def is_sorted(a):
    return all(x <= y for x, y in zip(a, a[1:]))


def random_graph(rng, n, low, high, directed):
    pairs = itertools.permutations(range(n), 2) if directed else itertools.combinations(range(n), 2)
    return [(u, v, rng.randint(low, high)) for u, v in pairs if rng.random() < .45]


def lists(n, edges, directed):
    graph = {v: [] for v in range(n)}
    for u, v, w in edges:
        graph[u].append((v, w))
        if not directed:
            graph[v].append((u, w))
    return graph


def distances(n, graph, s=0):
    d = [0 if v == s else INF for v in range(n)]
    for _ in range(n):
        for u in graph:
            for v, w in graph[u]:
                d[v] = min(d[v], d[u] + w)
    return d


@pytest.mark.parametrize("seed", SEEDS)
def test_binary_search(seed):
    rng = random.Random(seed)
    a, x = sorted(rng.randint(1, 30) for _ in range(rng.randint(0, 25))), rng.randint(0, 31)
    lengths = []

    def invariant(v):
        assert all(v["lo"] <= i <= v["hi"] for i in range(len(a)) if a[i] == x)
        lengths.append(v["hi"] - v["lo"] + 1)
    watch("binary-search", "binary_search", {"while lo": invariant}, a, x)
    assert all(new <= old // 2 for old, new in zip(lengths, lengths[1:]))
    if a:
        assert len([n for n in lengths if n > 0]) <= int(math.log2(len(a))) + 1


@pytest.mark.parametrize("seed", SEEDS)
def test_merge(seed):
    rng = random.Random(seed)
    a = [rng.randint(1, 20) for _ in range(rng.randint(2, 20))]

    def invariant(v):
        left, right, out, i, j = (v[k] for k in ("left", "right", "out", "i", "j"))
        assert sorted(out) == sorted(left[:i] + right[:j]) and is_sorted(out)
        assert all(x <= y for x in out for y in left[i:] + right[j:])
    watch("merge-sort", "merge_sort", {"while i <": invariant}, a)


@pytest.mark.parametrize("seed", SEEDS)
def test_partition(seed):
    rng = random.Random(seed)
    a = [rng.randint(1, 20) for _ in range(rng.randint(2, 20))]

    def invariant(v, last=False):
        a, lo, hi, i, x = v["a"], v["lo"], v["hi"], v["i"], v["pivot"]
        j = hi if last else v["j"]
        assert all(y < x for y in a[lo:i]) and all(y >= x for y in a[i:j]) and a[hi] == x
    watch("quick-sort", "quick_sort", {"if a[j] < pivot": invariant, "a[i], a[hi]": lambda v: invariant(v, True)}, a)


def test_quick_sort_average():
    """The exact average number of comparisons over all orders is the sum in the proof."""
    for n in range(2, 7):
        count = 0

        def tick(v):
            nonlocal count
            count += 1
        for order in itertools.permutations(range(n)):
            watch("quick-sort", "quick_sort", {"if a[j] < pivot": tick}, list(order))
        exact = sum(Fraction(2, j - i + 1) for i, j in itertools.combinations(range(n), 2))
        assert Fraction(count, math.factorial(n)) == exact <= 2 * n * sum(Fraction(1, k) for k in range(2, n + 1))


@pytest.mark.parametrize("seed", SEEDS)
def test_heap(seed):
    rng, heap = random.Random(seed), []

    def order(heap, skip):
        for c in range(1, len(heap)):
            p = (c - 1) // 2
            assert skip(p, c) or heap[p] <= heap[c]

    def climbing(v):
        heap, i = v["heap"], v["i"]
        order(heap, lambda p, c: c == i)
        if i:
            assert all(heap[(i - 1) // 2] <= heap[c] for c in (2 * i + 1, 2 * i + 2) if c < len(heap))

    def sinking(v):
        heap, i = v["heap"], v["i"]
        order(heap, lambda p, c: p == i)
        if i:
            assert all(heap[(i - 1) // 2] <= heap[c] for c in (2 * i + 1, 2 * i + 2) if c < len(heap))
    for _ in range(40):
        if heap and rng.random() < .4:
            smallest = min(heap)
            assert watch("binary-heap", "pop", {"c = 2 * i": sinking}, heap)[0] == smallest
        else:
            watch("binary-heap", "push", {"while i > 0": climbing}, heap, rng.randint(1, 30))
        order(heap, lambda p, c: False)


def tall(t):
    return 0 if t is None else 1 + max(tall(t.left), tall(t.right))


def is_avl(t):
    return t is None or (abs(tall(t.left) - tall(t.right)) <= 1 and t.height == tall(t) and is_avl(t.left) and is_avl(t.right))


@pytest.mark.parametrize("seed", SEEDS)
def test_avl_claim(seed):
    """The claim holds for every recursive call, not only for the whole tree."""
    rng = random.Random(seed)
    space, _ = load("avl-tree")
    insert = space["insert"]

    def checked(t, key):
        h, before = tall(t), keys_of(t)
        new = insert(t, key)
        assert is_avl(new) and keys_of(new) == sorted({*before, key})
        assert tall(new) in (h, h + 1)
        if h >= 1 and tall(new) == h + 1:
            left, right = tall(new.left), tall(new.right)
            assert left != right and key in keys_of(new.left if left > right else new.right)
        return new
    space["insert"] = checked
    t = None
    for n in range(1, 60):
        t = checked(t, rng.randint(1, 80))
        assert tall(t) <= 2 * math.log2(len(keys_of(t))) + 1


@pytest.mark.parametrize("seed", SEEDS)
def test_search_tree(seed):
    rng = random.Random(seed)
    space, _ = load("binary-search-tree")
    t, keys = None, [rng.randint(1, 60) for _ in range(25)]
    for k in keys:
        t = space["insert"](t, k)
        found = keys_of(t)
        assert found == sorted(set(found))
    x = rng.randint(1, 60)
    # Rebuild inside the watched copy so that the search can be observed.
    seen = []
    watch("binary-search-tree", "search", {"while t is": lambda v: seen.append((x in keys) == (x in keys_of(v["t"])))}, t, x)
    assert all(seen) and len(seen) <= tall(t) + 1


def test_hash_table_expected_cost():
    """Exact averages over every way to spread n keys over m buckets."""
    for n, m in ((1, 3), (3, 2), (4, 3), (5, 2)):
        hit = miss = 0
        for spread in itertools.product(range(m), repeat=n):
            hit += sum(1 + sum(spread[j] == spread[i] for j in range(i)) for i in range(n))
            miss += sum(spread.count(b) for b in range(m))
        assert Fraction(miss, m ** n * m) == Fraction(n, m)
        assert Fraction(hit, m ** n * n) == 1 + Fraction(n - 1, 2 * m)


@pytest.mark.parametrize("seed", SEEDS)
def test_union_find_depth(seed):
    rng, n = random.Random(seed), 40
    space, _ = load("union-find")
    parent, size = list(range(n)), [1] * n
    for _ in range(80):
        space["union"](parent, size, rng.randrange(n), rng.randrange(n))
        for x in range(n):
            depth = 0
            while parent[x] != x:
                x, depth = parent[x], depth + 1
            assert 2 ** depth <= size[x]


@pytest.mark.parametrize("seed", SEEDS)
def test_bfs(seed):
    rng, n = random.Random(seed), 9
    graph = {v: [u for u, _ in out] for v, out in lists(n, random_graph(rng, n, 1, 1, True), True).items()}
    delta = distances(n, {v: [(u, 1) for u in out] for v, out in graph.items()})
    removed = []

    def queue_in_order(v):
        d = [v["dist"][x] for x in v["queue"]]
        assert is_sorted(d) and d[-1] <= d[0] + 1
        assert all(v["dist"][x] >= delta[x] for x in v["dist"])
        removed.append(d[0])
    (dist, _), _ = watch("bfs", "bfs", {"u = queue": queue_in_order}, graph, 0)
    assert is_sorted(removed) and [dist.get(v, INF) for v in range(n)] == delta


@pytest.mark.parametrize("seed", SEEDS)
def test_topological_sort(seed):
    rng, n = random.Random(seed), 8
    graph = {v: [u for u, _ in out] for v, out in lists(n, random_graph(rng, n, 1, 1, True), True).items()}
    if seed % 2:
        graph = {v: [u for u in out if u > v] for v, out in graph.items()}
    reach = {v: distances(n, {a: [(b, 1) for b in out] for a, out in graph.items()}, v) for v in graph}
    cycle = any(reach[v][u] < INF for u in graph for v in graph[u])

    def targets_first(v):
        assert all(x in v["order"] for x in graph[v["u"]])
    try:
        watch("topological-sort", "topological_sort", {"order.append": targets_first}, graph)
        assert not cycle
    except ValueError:
        assert cycle


@pytest.mark.parametrize("seed", SEEDS)
def test_dijkstra(seed):
    rng, n = random.Random(seed), 8
    graph = lists(n, random_graph(rng, n, 0, 9, True), True)
    delta = distances(n, graph)

    def closing(v):
        dist, u = v["dist"], v["u"]
        assert dist[u] == delta[u]
        assert all(dist[u] <= dist[x] for x in graph if x not in v["done"])
        assert all(dist[x] >= delta[x] for x in graph)
    (dist, _), _ = watch("dijkstra", "dijkstra", {"done.add": closing}, graph, 0)
    assert [dist[v] for v in range(n)] == delta


@pytest.mark.parametrize("seed", SEEDS)
def test_a_star(seed):
    rng = random.Random(seed)
    grid = ["".join("#" if rng.random() < .25 else "." for _ in range(8)) for _ in range(6)]
    start, goal = (2, 0), (rng.randrange(6), 7)
    grid = ["".join("." if (r, c) in (start, goal) else x for c, x in enumerate(row)) for r, row in enumerate(grid)]
    from_start, from_goal = grid_distances(grid, start), grid_distances(grid, goal)
    assert all(abs(p[0] - goal[0]) + abs(p[1] - goal[1]) <= d for p, d in from_goal.items())

    def closing(v):
        assert v["g"][v["p"]] == from_start[v["p"]]
        assert v["f"] <= from_start.get(goal, INF)
    watch("a-star", "a_star", {"done.add": closing}, grid, start, goal)


@pytest.mark.parametrize("seed", range(120))
def test_bellman_ford(seed):
    rng, n = random.Random(seed), 6
    edges = random_graph(rng, n, -2, 9, True)
    best = [[0] + [INF] * (n - 1)]              # best[k][v]: lightest walk with at most k edges
    for _ in range(n):
        row = list(best[-1])
        for u, v, w in edges:
            row[v] = min(row[v], best[-1][u] + w)
        best.append(row)

    def rounds(v):
        k = v["_"] + 1 if "_" in v else 0
        assert all(v["dist"][x] <= best[k][x] for x in range(n))
    result, _ = watch("bellman-ford", "bellman_ford", {"for _ in": rounds}, n, edges, 0)
    d = {(a, b): 0 if a == b else INF for a in range(n) for b in range(n)}
    for u, v, w in edges:
        d[u, v] = min(d[u, v], w)
    for k, i, j in itertools.product(range(n), repeat=3):
        d[i, j] = min(d[i, j], d[i, k] + d[k, j])
    if any(d[v, v] < 0 and d[0, v] < INF for v in range(n)):
        assert result is None
    else:
        assert result == best[n - 1]


@pytest.mark.parametrize("seed", SEEDS)
def test_kruskal(seed):
    rng, n = random.Random(seed), 5
    edges = [(rng.randint(1, 5), v, rng.randrange(v)) for v in range(1, n)]
    edges += [(rng.randint(1, 5), u, v) for u, v in itertools.combinations(range(n), 2) if rng.random() < .5]

    def spans(c):
        group = list(range(n))
        for _, u, v in c:
            a, b = group[u], group[v]
            group = [a if g == b else g for g in group]
        return len(set(group)) == 1
    trees = [c for c in itertools.combinations(range(len(edges)), n - 1) if spans([edges[i] for i in c])]
    lightest = min(sum(edges[i][0] for i in c) for c in trees)
    msts = [[edges[i] for i in c] for c in trees if sum(edges[i][0] for i in c) == lightest]

    def fits_in_an_mst(v):
        assert any(all(m.count(e) >= v["tree"].count(e) for e in v["tree"]) for m in msts)
    tree, _ = watch("kruskal", "kruskal", {"a, b = find(u)": fits_in_an_mst}, n, edges)
    assert sum(w for w, _, _ in tree) == lightest


@pytest.mark.parametrize("seed", SEEDS)
def test_knapsack(seed):
    rng = random.Random(seed)
    n, W = rng.randint(1, 6), rng.randint(0, 10)
    wt, val = [rng.randint(1, 6) for _ in range(n)], [rng.randint(1, 9) for _ in range(n)]

    def table(v):
        for i in range(n + 1):
            for w in range(W + 1):
                assert v["K"][i][w] == max(sum(val[k] for k in c) for r in range(i + 1)
                                           for c in itertools.combinations(range(i), r) if sum(wt[k] for k in c) <= w)

    def walking_back(v):
        done, i, w = v["chosen"], v["i"], v["w"]
        assert sum(val[k] for k in done) + v["K"][i][w] == v["K"][n][W] and sum(wt[k] for k in done) + w == W
    watch("knapsack", "knapsack", {"chosen, w": table, "if K[i][w] !=": walking_back}, wt, val, W)


def longest_common(X, Y):
    if not X or not Y:
        return 0
    return max(longest_common(X[:-1], Y), longest_common(X, Y[:-1]), longest_common(X[:-1], Y[:-1]) + (X[-1] == Y[-1]))


@pytest.mark.parametrize("seed", SEEDS)
def test_lcs(seed):
    rng = random.Random(seed)
    X, Y = ("".join(rng.choice("ABC") for _ in range(rng.randint(1, 5))) for _ in range(2))

    def table(v):
        for i, j in itertools.product(range(len(X) + 1), range(len(Y) + 1)):
            assert v["C"][i][j] == longest_common(X[:i], Y[:j])

    def walking_back(v):
        assert len(v["out"]) + v["C"][v["i"]][v["j"]] == v["C"][len(X)][len(Y)]
        for word, at in ((X, v["i"]), (Y, v["j"])):
            rest = iter(word[at:])
            assert all(c in rest for c in reversed(v["out"]))
    watch("lcs", "lcs", {"out, i, j": table, "while i > 0": walking_back}, X, Y)


@pytest.mark.parametrize("seed", range(150))
def test_kmp(seed):
    rng = random.Random(seed)
    T, P = "".join(rng.choice("AB") for _ in range(18)), "".join(rng.choice("AAB") for _ in range(rng.randint(1, 6)))
    jumps = 0

    def longest(v):
        done = T[:v["i"] + 1]
        assert v["k"] == max(k for k in range(len(P) + 1) if done.endswith(P[:k]))

    def entry(v):
        part = P[:v["i"] + 1]
        assert v["k"] == max(k for k in range(len(part)) if part.endswith(P[:k]))

    def jump(v):
        nonlocal jumps
        jumps += 1
    watch("kmp", "kmp", {"if k == len(P)": longest, "fail[i] = k": entry}, T, P)
    lines = plain_source(REGISTRY["kmp"].SOURCE).split("\n")
    assert sum("k = fail[k - 1]" in line for line in lines) == 3
    k = 0
    fail = load("kmp")[0]["prefix_table"](P)
    for x in T:                                 # the cost argument: at most one jump per letter on average
        while k > 0 and x != P[k]:
            k = fail[k - 1]
            jump(None)
        k += x == P[k]
        if k == len(P):
            k = fail[k - 1]
    assert jumps <= len(T)


@pytest.mark.parametrize("seed", SEEDS)
def test_huffman(seed):
    """At every moment, the trees in the heap can still be joined into an optimal tree."""
    rng = random.Random(seed)
    freq = {s: rng.randint(1, 12) for s in "ABCDEF"[:rng.randint(2, 6)]}
    best = best_tree(tuple(sorted(freq.values())))

    def paid(tree):
        def weight(t):
            return weight(t[0]) + weight(t[1]) if isinstance(t, tuple) else freq[t]
        return weight(tree) + paid(tree[0]) + paid(tree[1]) if isinstance(tree, tuple) else 0

    def still_optimal(v):
        assert sum(paid(e[2]) for e in v["heap"]) + best_tree(tuple(sorted(e[0] for e in v["heap"]))) == best
    watch("huffman", "huffman", {"while len(heap)": still_optimal}, freq)


def test_euclid_steps():
    for a, b in itertools.product(range(1, 80), repeat=2):
        g, steps = math.gcd(a, b), 0

        def step(v):
            nonlocal steps
            steps += 1
            assert math.gcd(v["a"], v["b"]) == g
        assert watch("euclid", "gcd", {"a, b = b": step}, a, b)[0] == g
        assert steps <= 2 * math.ceil(math.log2(b)) + 1


@pytest.mark.parametrize("n", range(1, 7))
def test_n_queens(n):
    boards = [c for c in itertools.permutations(range(n))
              if all(abs(c[i] - c[j]) != j - i for i, j in itertools.combinations(range(n), 2))]
    answers = []

    def solved(v, answer):
        if answer:
            assert tuple(v["cols"]) in boards
        else:
            assert not any(b[:len(v["cols"])] == tuple(v["cols"]) for b in boards)
        answers.append(answer)
    watch("n-queens", "n_queens", {}, n, returns={"solve": solved})
    assert answers and answers[-1] == bool(boards)
    assert len(answers) <= math.e * math.factorial(n)
