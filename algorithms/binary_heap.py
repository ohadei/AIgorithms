from .core import *

SOURCE = '''
def push(heap, x):
    heap.append(x)                                  #@append
    i = len(heap) - 1
    while i > 0 and heap[i] < heap[(i - 1) // 2]:   #@settled
        p = (i - 1) // 2
        heap[i], heap[p] = heap[p], heap[i]         #@up
        i = p

def pop(heap):
    smallest = heap[0]                              #@pop
    last = heap.pop()
    if heap:
        heap[0] = last                              #@move
        i = 0
        while True:
            c = 2 * i + 1
            if c + 1 < len(heap) and heap[c + 1] < heap[c]:
                c += 1
            if c >= len(heap) or heap[i] <= heap[c]:
                break                               #@stop
            heap[i], heap[c] = heap[c], heap[i]     #@down
            i = c
    return smallest                                 #@out
'''
PARAMS = [slider("n", "Items to add", 4, 12, 7),
          slider("pops", "Items to remove", 0, 12, 2),
          text("values", "Your own items (optional)", "e.g. 7, 3, 9, 1, 4")]


def trace(p, rng):
    items = parse_numbers(p["values"], 1, 12) if p["values"] else [rng.randint(1, 99) for _ in range(p["n"])]
    t, heap, removed = Tracer(SOURCE), [], []
    low = 74 + 62 * (len(items).bit_length() - 1)      # where the list starts, under the tree

    def draw(active=None, other=None):
        points = []
        for i in range(len(heap)):
            depth = (i + 1).bit_length() - 1
            points.append(((i + 2 - 2 ** depth - .5) * WIDTH / 2 ** depth, 24 + 62 * depth))
        cls = {i: "active" if i == active else "wait" for i in (active, other) if i is not None}
        links = {((i - 1) // 2, i): "hot" if {i, (i - 1) // 2} == {active, other} else "" for i in range(1, len(heap))}
        out = [draw_graph(points, list(links), cls, [""] * len(heap), links, names=heap, radius=18)]
        out.append(label(4, low + 21, "heap", "t strong", 14, "start"))
        out.append(row_of_cells(heap, low, cls, 40, 74, 32)[0])
        out += [label(94 + 40 * i, low + 48, i, "t note", 13) for i in range(len(heap))]
        out.append(label(4, low + 81, "removed", "t strong", 14, "start"))
        out.append(row_of_cells(removed, low + 60, {i: "done" for i in range(len(removed))}, 40, 74, 32)[0])
        return svg(low + 98, *out)

    def add(mark, words, active=None, other=None, **state):
        t.add(mark, draw(active, other), words, **state)

    for x in items:
        heap.append(x)
        i = len(heap) - 1
        add("append", f"Add {x} in the next free place, cell {i}. It may be too small for its spot, so let it climb.", i, x=x, i=i)
        while i > 0 and heap[i] < heap[(i - 1) // 2]:
            q = (i - 1) // 2
            heap[i], heap[q] = heap[q], heap[i]
            add("up", f"{x} is smaller than its parent {heap[i]}, so they trade places.", q, i, x=x, i=q)
            i = q
        add("settled", f"{x} is at the top, so it is the smallest item so far." if i == 0
            else f"{x} is not smaller than its parent {heap[(i - 1) // 2]}, so it stays here.", i, x=x, i=i)
    for _ in range(min(p["pops"], len(items))):
        smallest = heap[0]
        add("pop", f"The smallest item is always at the top. Take out {smallest}.", 0, smallest=smallest)
        last = heap.pop()
        if heap:
            heap[0], i = last, 0
            add("move", f"Fill the gap with the last item, {last}. It is probably too large for the top, so let it sink.", 0, last=last, i=0)
            while True:
                c = 2 * i + 1
                if c + 1 < len(heap) and heap[c + 1] < heap[c]:
                    c += 1
                if c >= len(heap):
                    add("stop", f"{last} has no children, so it stays here.", i, last=last, i=i)
                    break
                if heap[i] <= heap[c]:
                    add("stop", f"{last} is not larger than its smaller child {heap[c]}, so it stays here.", i, c, last=last, i=i)
                    break
                heap[i], heap[c] = heap[c], heap[i]
                add("down", f"{last} is larger than its smaller child {heap[i]}, so they trade places.", c, i, last=last, i=c)
                i = c
        removed.append(smallest)
        add("out", f"{smallest} is out, and the rest is a heap again.", smallest=smallest)
    return items, (heap, removed), t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
