from .core import *

SOURCE = '''
def merge_sort(a):
    if len(a) <= 1:
        return a                                #@base
    mid = len(a) // 2                           #@split
    left = merge_sort(a[:mid])
    right = merge_sort(a[mid:])
    return merge(left, right)

def merge(left, right):
    out, i, j = [], 0, 0                        #@start
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i]); i += 1         #@left
        else:
            out.append(right[j]); j += 1        #@right
    return out + left[i:] + right[j:]           #@rest
'''
PARAMS = [slider("n", "Array size", 4, 16, 8),
          text("values", "Your own array (optional)", "e.g. 7, 3, 9, 1, 4")]


def draw(a, lo, hi, left=None, right=None, i=0, j=0, out=None, whole="", last=None):
    n = len(a)
    cls = {k: (whole or "group" if lo <= k < hi else "off") for k in range(n)}
    top, x, cell = row_of_cells(a, 30, cls, size=15)
    parts = [top]
    if left is not None:
        edge_left = (WIDTH - cell * n) / 2
        mid = lo + len(left)
        gap = min(10, cell / 3)
        L = {k: "off" if k < i else "active" if k == i and out is not None else "group" for k in range(len(left))}
        R = {k: "off" if k < j else "active" if k == j and out is not None else "group" for k in range(len(right))}
        parts.append(row_of_cells(left, 112, L, cell, edge_left + lo * cell - gap, size=15)[0])
        parts.append(row_of_cells(right, 112, R, cell, edge_left + mid * cell + gap, size=15)[0])
        parts.append(label(x(lo) - gap + cell * (len(left) - 1) / 2, 104, "left", "t strong", 14))
        parts.append(label(x(mid) + gap + cell * (len(right) - 1) / 2, 104, "right", "t strong", 14))
        if out is not None:
            total = len(left) + len(right)
            shown = list(out) + [""] * (total - len(out))
            C = {k: "done" for k in range(len(out))}
            parts.append(row_of_cells(shown, 194, C, cell, edge_left + lo * cell, size=15)[0])
            parts.append(label(x(lo) + cell * (total - 1) / 2, 186, "out", "t strong", 14))
    return svg(244, *parts)


def trace(p, rng):
    a = parse_numbers(p["values"], 4, 16) if p["values"] else [rng.randint(1, 99) for _ in range(p["n"])]
    original, a, t = list(a), list(a), Tracer(SOURCE)

    def sort(lo, hi):
        part = a[lo:hi]
        if hi - lo <= 1:
            t.add("base", draw(a, lo, hi, whole="done"), f"Only one item is left, {part[0]}. A single item is always sorted, so there is nothing to do.",
                  a=part)
            return
        mid = lo + (hi - lo) // 2
        t.add("split", draw(a, lo, hi, a[lo:mid], a[mid:hi]), f"Split these {hi - lo} items into two parts "
              f"and sort each part on its own, left part first.", a=part, mid=mid - lo)
        sort(lo, mid)
        sort(mid, hi)
        left, right, out, i, j = a[lo:mid], a[mid:hi], [], 0, 0

        def picture():
            return draw(a, lo, hi, left, right, i, j, out)
        t.add("start", picture(), "Both parts are sorted now, so merge them. Each time, compare only the first item left on each side.",
              i=i, j=j, out=out)
        while i < len(left) and j < len(right):
            x, y = left[i], right[j]
            if x <= y:
                out.append(x)
                i += 1
                why = "They are equal, so take the left one to keep the original order" if x == y else f"{x} is smaller, so it goes next"
                t.add("left", picture(), f"Compare {x} and {y}. {why}.", i=i, j=j, out=out)
            else:
                out.append(y)
                j += 1
                t.add("right", picture(), f"Compare {x} and {y}. {y} is smaller, so it goes next.", i=i, j=j, out=out)
        out = out + left[i:] + right[j:]
        a[lo:hi] = out
        t.add("rest", draw(a, lo, hi, whole="done"), "One side is empty. What remains on the other side is sorted and no smaller than anything taken, "
              "so copy it as it is.", out=out)

    sort(0, len(a))
    return original, a, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
