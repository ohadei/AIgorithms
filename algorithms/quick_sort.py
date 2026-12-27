from .core import *

SOURCE = '''
def quick_sort(a, lo=0, hi=None):
    if hi is None:
        hi = len(a) - 1
    if lo >= hi:
        return a                            #@base
    p = partition(a, lo, hi)
    quick_sort(a, lo, p - 1)
    quick_sort(a, p + 1, hi)
    return a                                #@end

def partition(a, lo, hi):
    pivot, i = a[hi], lo                    #@pivot
    for j in range(lo, hi):
        if a[j] < pivot:                    #@keep
            a[i], a[j] = a[j], a[i]         #@swap
            i += 1
    a[i], a[hi] = a[hi], a[i]               #@place
    return i
'''
PARAMS = [slider("n", "Array size", 4, 14, 8),
          text("values", "Your own array (optional)", "e.g. 7, 3, 9, 1, 4")]


def trace(p, rng):
    a = parse_numbers(p["values"], 4, 14) if p["values"] else [rng.randint(1, 99) for _ in range(p["n"])]
    original, t, fixed = list(a), Tracer(SOURCE), set()

    def draw(lo, hi, i=None, j=None):
        """Cells lo..i-1 are below the pivot, i..j-1 are not, and hi holds the pivot."""
        cls = {k: "off" for k in range(len(a)) if not lo <= k <= hi}
        if i is not None:
            cls.update({k: "group" for k in range(lo, i)})
            cls[hi] = "active"
        cls.update({k: "done" for k in fixed})
        cells, x, cell = row_of_cells(a, 78, cls, h=46)
        out = [cells] + [label(x(k), 144, k, "t note", 13) for k in range(len(a))]
        if i is not None:
            if i > lo:
                out.append(label((x(lo) + x(i - 1)) / 2, 172, "< pivot", "t strong", 14))
            if j > i:
                out.append(label((x(i) + x(j - 1)) / 2, 172 if i == lo or cell * (j - lo) > 150 else 192, "≥ pivot", "t", 14))
            out.append(label(x(hi), 38, "pivot", "t hot", 15))
            same = i == j
            if i < hi:
                out.append(label(x(i) - (7 if same else 0), 64, "i", "t strong", 16))
            if j < hi:
                out.append(label(x(j) + (7 if same else 0), 64, "j", "t strong", 16))
        return svg(204, *out)

    def sort(lo, hi):
        if lo >= hi:
            if lo == hi:
                fixed.add(lo)
                t.add("base", draw(lo, hi), f"This part has only one item, {a[lo]}, so it is already in place.", lo=lo, hi=hi)
            return
        pivot, i = a[hi], lo
        t.add("pivot", draw(lo, hi, i, lo), f"Work on cells {lo} to {hi}. The last item, {pivot}, is the pivot: "
              f"smaller items go to its left, all others to its right.", lo=lo, hi=hi, pivot=pivot)
        for j in range(lo, hi):
            x = a[j]
            if x < pivot:
                a[i], a[j] = a[j], a[i]
                i += 1
                how = "It already sits right after the other small items" if i - 1 == j else f"Swap it with {a[j]}"
                t.add("swap", draw(lo, hi, i, j + 1), f"{x} is smaller than the pivot {pivot}. {how}, so the group of small items grows by one.",
                      i=i, j=j, pivot=pivot)
            else:
                t.add("keep", draw(lo, hi, i, j + 1), f"{x} is not smaller than the pivot {pivot}. Leave it where it is.",
                      i=i, j=j, pivot=pivot)
        a[i], a[hi] = a[hi], a[i]
        fixed.add(i)
        t.add("place", draw(lo, hi), f"Put the pivot {pivot} right after the small items, in cell {i}. This is its final place. "
              f"Now sort each side on its own.", p=i)
        sort(lo, i - 1)
        sort(i + 1, hi)

    sort(0, len(a) - 1)
    t.add("end", draw(0, len(a) - 1), "Every item has reached its final place. The array is sorted.")
    return original, a, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
