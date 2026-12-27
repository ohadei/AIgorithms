from .core import *

SOURCE = '''
def binary_search(a, target):
    lo, hi = 0, len(a) - 1          #@init
    while lo <= hi:                 #@loop
        mid = (lo + hi) // 2        #@mid
        if a[mid] == target:
            return mid              #@found
        if a[mid] < target:
            lo = mid + 1            #@right
        else:
            hi = mid - 1            #@left
    return -1                       #@missing
'''
PARAMS = [slider("n", "Array size", 4, 20, 14),
          text("target", "Value to find (optional)", "e.g. 42"),
          text("values", "Your own array (optional)", "e.g. 3, 8, 15, 42")]


def draw(a, lo, hi, mid=None, found=None):
    cls = {i: "off" for i in range(len(a)) if not lo <= i <= hi}
    if mid is not None:
        cls[mid] = "active"
    if found is not None:
        cls[found] = "done"
    cells, x, cell = row_of_cells(a, 80, cls, h=46, size=15)
    out = [cells]
    out += [label(x(i), 146, i, "t note", 13) for i in range(len(a))]
    if lo <= hi:
        same = lo == hi
        out.append(label(x(lo) - (11 if same else 0), 66, "lo", "t strong", 15))
        out.append(label(x(hi) + (11 if same else 0), 66, "hi", "t strong", 15))
    if mid is not None:
        out.append(label(x(mid), 44, "mid", "t hot", 15))
        out.append(f'<path d="M{x(mid):g} 180V152" class="arrow"/>')
        out.append(label(x(mid), 198, a[mid], "t hot", 18))
    return svg(212, *out)


def trace(p, rng):
    if p["values"]:
        a = sorted(parse_numbers(p["values"], 4, 20))
    else:
        a = sorted(rng.sample(range(1, 100), p["n"]))
    if p["target"]:
        target = parse_numbers(p["target"], 1, 1)[0]
    else:
        target = rng.choice(a) if rng.random() < .8 else rng.randint(1, 99)
    t = Tracer(SOURCE)
    lo, hi = 0, len(a) - 1
    t.add("init", draw(a, lo, hi), f"We are looking for {target}. It could be anywhere in this sorted array, "
          f"so the search range starts as the whole array.", target=target, lo=lo, hi=hi)
    while lo <= hi:
        mid = (lo + hi) // 2
        state = dict(target=target, lo=lo, hi=hi, mid=mid)
        t.add("mid", draw(a, lo, hi, mid), f"Check the middle, cell {mid}. It holds {a[mid]}.", **state)
        if a[mid] == target:
            t.add("found", draw(a, lo, hi, found=mid), f"Found it! {target} is in cell {mid}.", **state)
            return a, target, mid, t
        if a[mid] < target:
            lo = mid + 1
            t.add("right", draw(a, lo, hi), f"{a[mid]} is smaller than {target}. The array is sorted, so everything to its left "
                  f"is too small as well. Cross out the left half, middle included.", target=target, lo=lo, hi=hi)
        else:
            hi = mid - 1
            t.add("left", draw(a, lo, hi), f"{a[mid]} is larger than {target}. Everything to its right is too large as well, "
                  f"so cross out the right half, middle included.", target=target, lo=lo, hi=hi)
    t.add("missing", draw(a, lo, hi), f"There is nowhere left to look, so {target} is not in the array. Return -1.",
          target=target, lo=lo, hi=hi)
    return a, target, -1, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
