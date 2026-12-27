from .core import *

SOURCE = '''
def knapsack(weights, values, W):
    n = len(weights)
    K = [[0] * (W + 1) for _ in range(n + 1)]                   #@init
    for i in range(1, n + 1):
        wt, val = weights[i - 1], values[i - 1]
        for w in range(W + 1):
            K[i][w] = K[i - 1][w]                               #@skip
            if wt <= w:
                take = K[i - 1][w - wt] + val
                K[i][w] = max(K[i][w], take)                    #@max
    chosen, w = [], W                                           #@back
    for i in range(n, 0, -1):
        if K[i][w] != K[i - 1][w]:                              #@out
            chosen.append(i - 1)                                #@take
            w -= weights[i - 1]
    return K[n][W], chosen[::-1]                                #@end
'''
PARAMS = [slider("n", "Items", 2, 6, 4),
          slider("W", "Bag capacity", 4, 12, 7)]


def trace(p, rng):
    n, W = p["n"], p["W"]
    weights = [rng.randint(1, min(6, W)) for _ in range(n)]
    values = [rng.randint(2, 9) for _ in range(n)]
    K = [[0] * (W + 1)] + [[None] * (W + 1) for _ in range(n)]
    t, chosen = Tracer(SOURCE), []

    def draw(now=None, sources=(), path=()):
        left, cell, h, top = 128, (WIDTH - 136) / (W + 1), 32, 34
        out = [label(118, 24, "w =", "t strong", 14, "end")]
        out += [label(left + (w + .5) * cell, 24, w, "t strong", 14) for w in range(W + 1)]
        for i in range(n + 1):
            y = top + i * (h + 3)
            if i:
                cls = "t hot" if i - 1 in chosen else "t"
                out.append(label(6, y + 21, f"{i}: wt {weights[i - 1]}, val {values[i - 1]}", cls, 14, "start"))
            else:
                out.append(label(6, y + 21, "0 items", "t", 14, "start"))
            for w in range(W + 1):
                cls = ("active" if (i, w) == now else "wait" if (i, w) in sources
                       else "done" if (i, w) in path else "" if K[i][w] is not None else "empty")
                out.append(box(left + w * cell + 1, y, cell - 2, h, "" if K[i][w] is None else K[i][w], cls, 15))
        return svg(top + (n + 1) * (h + 3) + 6, *out)

    t.add("init", draw(), "Each row allows one more item, and each column is a bag of a different size. With no items the value is 0, which fills the first row.",
          n=n, W=W)
    for i in range(1, n + 1):
        wt, val = weights[i - 1], values[i - 1]
        for w in range(W + 1):
            skip = K[i - 1][w]
            if wt > w:
                K[i][w] = skip
                t.add("skip", draw((i, w), [(i - 1, w)]), f"Item {i} weighs {wt} and does not fit in a bag of size {w}. "
                      f"Copy the value from above: {skip}.", i=i, w=w)
            else:
                take = K[i - 1][w - wt] + val
                K[i][w] = max(skip, take)
                t.add("max", draw((i, w), [(i - 1, w), (i - 1, w - wt)]),
                      f"Bag of size {w}. Without item {i}: {skip}. With item {i}: {K[i - 1][w - wt]} + {val} = {take}. "
                      f"Keep the larger one: {K[i][w]}.", i=i, w=w)
    w, path = W, [(n, W)]
    t.add("back", draw(path=path), f"The table is full, and the best value is {K[n][W]}. Now walk back up to find out which items were used.", w=w)
    for i in range(n, 0, -1):
        if K[i][w] != K[i - 1][w]:
            chosen.append(i - 1)
            w -= weights[i - 1]
            path.append((i - 1, w))
            t.add("take", draw(path=path), f"The value changed between row {i - 1} and row {i}, so item {i} was taken. Remaining capacity: {w}.", i=i, w=w)
        else:
            path.append((i - 1, w))
            t.add("out", draw(path=path), f"The row above has the same value, so we can do without item {i}.", i=i, w=w)
    chosen.reverse()
    items = ", ".join(str(i + 1) for i in chosen) or "none"
    t.add("end", draw(path=path), f"Done. Items taken: {items}. Total value: {K[n][W]}.", value=K[n][W])
    return (weights, values, W), (K[n][W], chosen), t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
