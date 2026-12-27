from .core import *

SOURCE = '''
def lcs(X, Y):
    m, n = len(X), len(Y)
    C = [[0] * (n + 1) for _ in range(m + 1)]           #@init
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if X[i - 1] == Y[j - 1]:
                C[i][j] = C[i - 1][j - 1] + 1           #@match
            else:
                C[i][j] = max(C[i - 1][j],              #@max
                              C[i][j - 1])
    out, i, j = [], m, n                                #@back
    while i > 0 and j > 0:
        if X[i - 1] == Y[j - 1]:
            out.append(X[i - 1])                        #@take
            i, j = i - 1, j - 1
        elif C[i - 1][j] >= C[i][j - 1]:
            i -= 1                                      #@up
        else:
            j -= 1                                      #@left
    return "".join(reversed(out))                       #@end
'''
PARAMS = [slider("m", "Length of X", 2, 8, 5),
          slider("n", "Length of Y", 2, 8, 6),
          text("X", "Your own X (optional)", "e.g. STONE"),
          text("Y", "Your own Y (optional)", "e.g. LONGEST")]


def trace(p, rng):
    X = parse_word(p["X"], 8) if p["X"] else "".join(rng.choice("ABCD") for _ in range(p["m"]))
    Y = parse_word(p["Y"], 8) if p["Y"] else "".join(rng.choice("ABCD") for _ in range(p["n"]))
    m, n = len(X), len(Y)
    C = [[0] * (n + 1)] + [[0] + [None] * n for _ in range(m)]
    t, out = Tracer(SOURCE), []

    def draw(now=None, sources=(), path=(), taken=()):
        cell, h = 48, 32
        left = (WIDTH - cell * (n + 1)) / 2 + 16
        parts = []
        for j in range(1, n + 1):
            hot = "t hot" if now and now[1] == j or any(q[1] == j for q in taken) else "t strong"
            parts.append(label(left + (j + .5) * cell, 24, Y[j - 1], hot, 18))
        for i in range(m + 1):
            y = 34 + i * (h + 3)
            if i:
                hot = "t hot" if now and now[0] == i or any(q[0] == i for q in taken) else "t strong"
                parts.append(label(left - 16, y + 23, X[i - 1], hot, 18))
            for j in range(n + 1):
                q = (i, j)
                cls = ("active" if q == now or q in taken else "wait" if q in sources else "done" if q in path
                       else "" if C[i][j] is not None else "empty")
                parts.append(box(left + j * cell + 1, y, cell - 2, h, "" if C[i][j] is None else C[i][j], cls))
        return svg(34 + (m + 1) * (h + 3) + 6, *parts)

    t.add("init", draw(), f"X = {X} labels the rows and Y = {Y} the columns. Each cell will hold the LCS length of the two beginnings. "
          f"An empty beginning shares nothing, so the edges are 0.", X=X, Y=Y)
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            x, y = X[i - 1], Y[j - 1]
            if x == y:
                C[i][j] = C[i - 1][j - 1] + 1
                t.add("match", draw((i, j), [(i - 1, j - 1)]), f"Both letters are {x}. Add one to the diagonal cell: "
                      f"{C[i - 1][j - 1]} + 1 = {C[i][j]}.", i=i, j=j)
            else:
                C[i][j] = max(C[i - 1][j], C[i][j - 1])
                t.add("max", draw((i, j), [(i - 1, j), (i, j - 1)]), f"{x} and {y} differ, so one of them goes unused. "
                      f"Keep the larger of above ({C[i - 1][j]}) and left ({C[i][j - 1]}): {C[i][j]}.", i=i, j=j)
    i, j, path, taken = m, n, [(m, n)], []
    t.add("back", draw(path=path), f"The table is full, and the LCS length is {C[m][n]}. Walk back from the last cell to read the letters.", i=i, j=j)
    while i > 0 and j > 0:
        if X[i - 1] == Y[j - 1]:
            out.append(X[i - 1])
            taken.append((i, j))
            i, j = i - 1, j - 1
            path.append((i, j))
            t.add("take", draw(path=path, taken=taken), f"The letters match, so {out[-1]} is part of the answer. Move diagonally.", i=i, j=j)
        elif C[i - 1][j] >= C[i][j - 1]:
            i -= 1
            path.append((i, j))
            t.add("up", draw(path=path, taken=taken), "The letters differ, and the cell above is at least as good. Move up.", i=i, j=j)
        else:
            j -= 1
            path.append((i, j))
            t.add("left", draw(path=path, taken=taken), "The letters differ, and the cell on the left is better. Move left.", i=i, j=j)
    answer = "".join(reversed(out))
    t.add("end", draw(path=path, taken=taken), f"Done. The longest common subsequence is {answer}, with length {len(answer)}."
          if answer else "Done. The two words have no letter in common.", answer=answer or "–")
    return (X, Y), answer, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
