from .core import *

SOURCE = '''
def n_queens(n):
    cols = []                               #@init

    def safe(c):
        r = len(cols)
        return all(c != d and abs(c - d) != r - i
                   for i, d in enumerate(cols))

    def solve():
        if len(cols) == n:
            return True                     #@done
        for c in range(n):
            if safe(c):
                cols.append(c)              #@place
                if solve():
                    return True
                cols.pop()                  #@back
        return False                        #@stuck

    return cols if solve() else None        #@none
'''
RANDOM = False       # the same board size always gives the same run
PARAMS = [slider("n", "Board size", 3, 8, 6)]
CROWN = "M-11 9L-13 -7L-6 0L0 -11L6 0L13 -7L11 9Z"


def trace(p, rng):
    n, cols, t = p["n"], [], Tracer(SOURCE)
    size = 320 / n
    left = (WIDTH - 320) / 2

    def attacked(r, c):
        return any(c == d or abs(c - d) == r - i for i, d in enumerate(cols))

    def draw(bad=None, all_done=False):
        out = []
        for r in range(n):
            for c in range(n):
                queen = r < len(cols) and cols[r] == c
                look = ("active" if (r, c) == bad else "done" if queen else "off" if r == len(cols) and attacked(r, c)
                        else "group" if r == len(cols) else "")
                x, y = left + c * size, 6 + r * size
                out.append(box(x + 1, y + 1, size - 2, size - 2, "×" if look == "off" else "", look, 18))
                if queen or (r, c) == bad:
                    out.append(f'<path transform="translate({x + size / 2:g} {y + size / 2:g}) scale({size / 46:.2f})" d="{CROWN}" class="queen"/>')
        out.append(label(left - 12, 26, "row 0", "t note", 14, "end"))
        return svg(334, *out)

    def add(mark, words, bad=None):
        t.add(mark, draw(bad), words, cols=list(cols))

    add("init", f"Place {n} queens so that no two share a row, a column or a diagonal. We fill the board row by row.")

    def solve():
        r = len(cols)
        if r == n:
            return True
        for c in range(n):
            if not attacked(r, c):
                cols.append(c)
                add("place", f"Row {r}: column {c} is the first place that is safe and not yet tried. Put a queen there.")
                if solve():
                    return True
                cols.pop()
                add("back", f"Row {r + 1} has no safe place left to try. So take back the queen in row {r}, column {c}, and look further right.", (r, c))
        return False

    if solve():
        add("done", f"Done. All {n} queens are on the board, and none attacks another.")
        return n, list(cols), t
    add("none", f"Every option was tried, so there is no solution for a board of size {n}.")
    return n, None, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
