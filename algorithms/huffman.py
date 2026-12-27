import heapq
from collections import Counter
from .core import *

SOURCE = '''
import heapq

def huffman(freq):
    # Each entry: (weight, smallest symbol inside, tree)
    heap = [(f, s, s) for s, f in freq.items()]
    heapq.heapify(heap)                             #@init
    while len(heap) > 1:
        f1, s1, a = heapq.heappop(heap)
        f2, s2, b = heapq.heappop(heap)             #@pick
        heapq.heappush(heap, (f1 + f2, min(s1, s2), (a, b)))    #@join
    codes = {}

    def walk(tree, code):
        if isinstance(tree, tuple):
            walk(tree[0], code + "0")
            walk(tree[1], code + "1")
        else:
            codes[tree] = code

    walk(heap[0][2], "")                            #@codes
    return codes                                    #@end
'''
PARAMS = [slider("n", "Different symbols", 2, 8, 6),
          text("text", "Your own text (optional)", "e.g. MISSISSIPPI")]


def trace(p, rng):
    if p["text"]:
        freq = dict(sorted(Counter(parse_word(p["text"], 24)).items()))
        if not 2 <= len(freq) <= 8:
            raise InputError("The text needs between 2 and 8 different letters or digits.")
    else:
        freq = {"ABCDEFGH"[i]: rng.randint(1, 20) for i in range(p["n"])}

    def build(watch=None):
        heap = [(f, s, s) for s, f in freq.items()]
        heapq.heapify(heap)
        while len(heap) > 1:
            x, y = heapq.heappop(heap), heapq.heappop(heap)
            new = (x[0] + y[0], min(x[1], y[1]), (x[2], y[2]))
            if watch:
                watch("pick", heap, x, y, new)
            heapq.heappush(heap, new)
            if watch:
                watch("join", heap, x, y, new)
        return heap[0][2]

    # Place every node where it will be in the finished tree, so that nothing jumps.
    place, codes, leaves = {}, {}, []

    def visit(tree, code):
        if isinstance(tree, tuple):
            x = (visit(tree[0], code + "0") + visit(tree[1], code + "1")) / 2
        else:
            x = len(leaves)
            leaves.append(tree)
            codes[tree] = code
        place[tree] = (x, len(code))
        return x

    final = build()
    visit(final, "")
    deepest = max(len(c) for c in codes.values())
    gap, step = min(64, 250 / deepest), WIDTH / len(leaves)
    t = Tracer(SOURCE)

    def weight(tree):
        return weight(tree[0]) + weight(tree[1]) if isinstance(tree, tuple) else freq[tree]

    def draw(trees, active=(), notes=None, bits=False):
        nodes, links = [], []

        def walk(tree):
            nodes.append(tree)
            if isinstance(tree, tuple):
                for bit, child in enumerate(tree):
                    links.append((tree, child, bit))
                    walk(child)
        for tree in trees:
            walk(tree)
        at = {x: i for i, x in enumerate(nodes)}
        points = [((place[x][0] + .5) * step, 24 + place[x][1] * gap) for x in nodes]
        cls = {at[x]: "active" if x in active else "done" if not isinstance(x, tuple) else "wait" for x in nodes}
        under = [(notes or {}).get(x, "") if isinstance(x, tuple) else f"{x}:{(notes or freq)[x]}" for x in nodes]
        pairs = [(at[a], at[b]) for a, b, _ in links]
        return svg(76 + deepest * gap, draw_graph(points, pairs, cls, under, {},
                   {(at[a], at[b]): bit for a, b, bit in links} if bits else None,
                   names=[weight(x) for x in nodes], radius=17))

    total = sum(freq.values())
    t.add("init", draw(list(freq)), "Each symbol starts as its own little tree. The number inside is its weight: how often the symbol appears.", total=total)

    def watch(mark, heap, x, y, new):
        trees = [e[2] for e in heap]
        if mark == "pick":
            t.add("pick", draw(trees + [x[2], y[2]], (x[2], y[2])), f"The two lightest trees weigh {x[0]} and {y[0]}. Rare symbols can afford longer codes, so join these two.", trees=len(trees) + 2)
        else:
            t.add("join", draw(trees, (new[2],)), f"Together they form one tree of weight {x[0]} + {y[0]} = {new[0]}.", trees=len(trees))

    build(watch)
    t.add("codes", draw([final], notes=codes, bits=True), "One tree is left. Going left adds a 0 and going right adds a 1. The path from the top to a symbol is its code.")
    bits = sum(freq[s] * len(codes[s]) for s in freq)
    fixed = max(1, (len(freq) - 1).bit_length())
    t.add("end", draw([final], notes=codes, bits=True), f"Done. The message takes {bits} bits. With codes of equal length, {fixed} bits each, it would take {fixed * total}.", bits=bits)
    return freq, codes, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
