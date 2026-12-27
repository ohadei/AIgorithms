from .core import *

SOURCE = '''
def gcd(a, b):
    while b != 0:                   #@look
        a, b = b, a % b             #@step
    return a                        #@end
'''
RANDOM = False       # the same two numbers always give the same run
PARAMS = [slider("a", "Number a", 1, 120, 78),
          slider("b", "Number b", 1, 120, 30)]


def trace(p, rng):
    a, b = p["a"], p["b"]
    start, t = (a, b), Tracer(SOURCE)
    scale = min(540 / max(a, b), 270 / min(a, b))
    wide = a >= b
    W, H = (a, b) if wide else (b, a)
    squares, free = [], [0, 0, W, H]      # free: x, y, width, height still uncovered

    def draw(new=()):
        out = []
        for x, y, s in squares:
            look = "active" if (x, y, s) in new else "wait"
            out.append(box(10 + x * scale + .5, 6 + y * scale + .5, max(1, s * scale - 1), max(1, s * scale - 1),
                           s if s * scale > 24 else "", look, 15))
        if free[2] and free[3]:
            out.append(f'<rect x="{10 + free[0] * scale:g}" y="{6 + free[1] * scale:g}" width="{free[2] * scale:g}" '
                       f'height="{free[3] * scale:g}" class="cell empty"/>')
        return svg(16 + H * scale, *out)

    t.add("look", draw(), f"Draw a rectangle of {W} by {H}. The largest square tile that covers it exactly has side gcd({a}, {b}).", a=a, b=b)
    if a < b:
        t.add("step", draw(), f"{a} is smaller than {b}, so {a} mod {b} is just {a}. The first step only swaps the two numbers.", a=b, b=a)
        a, b = b, a
    while b:
        q, r = divmod(a, b)
        new = []
        for _ in range(q):
            new.append((free[0], free[1], b))
            if free[2] >= free[3]:
                free[0] += b
                free[2] -= b
            else:
                free[1] += b
                free[3] -= b
        squares += new
        t.add("step", draw(new), f"{q} square{'s' if q > 1 else ''} of side {b} fit{'' if q > 1 else 's'}: {a} = {q} · {b} + {r}. "
              + (f"A strip of width {r} is left, so go on with {b} and {r}." if r else "Nothing is left over."), a=b, b=r)
        a, b = b, r
    t.add("end", draw(), f"The last square had side {a}, and it fits everywhere. So gcd({start[0]}, {start[1]}) = {a}.", a=a, b=0)
    return start, a, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
