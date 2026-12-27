from .core import *

SOURCE = '''
def prefix_table(P):
    fail, k = [0] * len(P), 0                   #@table
    for i in range(1, len(P)):
        while k > 0 and P[i] != P[k]:
            k = fail[k - 1]
        if P[i] == P[k]:
            k += 1
        fail[i] = k                             #@entry
    return fail

def kmp(T, P):
    fail, found, k = prefix_table(P), [], 0     #@start
    for i in range(len(T)):
        while k > 0 and T[i] != P[k]:
            k = fail[k - 1]                     #@jump
        if T[i] == P[k]:                        #@miss
            k += 1                              #@match
        if k == len(P):
            found.append(i - k + 1)             #@found
            k = fail[k - 1]
    return found                                #@end
'''
PARAMS = [slider("n", "Text length", 6, 20, 16),
          slider("m", "Pattern length", 2, 6, 4),
          text("T", "Text (optional)", "e.g. ABABCABABD"),
          text("P", "Pattern (optional)", "e.g. ABABD")]


def trace(p, rng):
    T = parse_word(p["T"], 20) if p["T"] else "".join(rng.choice("AAB") for _ in range(p["n"]))
    if p["P"]:
        P = parse_word(p["P"], 8)
    elif p["T"]:
        at = rng.randrange(max(1, len(T) - p["m"] + 1))
        P = T[at:at + p["m"]]
    else:
        P = "".join(rng.choice("AAB") for _ in range(p["m"]))
    t, fail, found = Tracer(SOURCE), [0] * len(P), []
    cell = WIDTH / 20

    def draw(k=0, i=None, bad=None, known=len(P), entry=None, hit=None):
        """The pattern is drawn under the text so that its first k letters line up with the text before i."""
        out = []
        top = {j: "done" for s in found for j in range(s, s + len(P))}
        if i is not None:
            top[i] = "active"
        out.append(row_of_cells(T, 24, top, cell, 0, 32, 16)[0])
        out += [label((j + .5) * cell, 16, j, "t note", 13) for j in range(len(T))]
        if i is not None:
            shift = i - k
            low = {j: "group" for j in range(k)}
            if bad is not None:
                low[bad] = "active"
            if hit:
                low = {j: "done" for j in range(len(P))}
            out.append(row_of_cells(P[:20 - shift], 62, low, cell, shift * cell, 32, 16)[0])
        out.append(label(0, 141, "pattern", "t strong", 14, "start"))
        out.append(row_of_cells(P, 120, {}, 40, 80, 32)[0])
        out.append(label(0, 176, "fail", "t strong", 14, "start"))
        shown = [fail[j] if j < known else "" for j in range(len(P))]
        out.append(row_of_cells(shown, 155, {entry: "active"} if entry is not None else {}, 40, 80, 32)[0])
        return svg(196, *out)

    t.add("table", draw(known=1), f"First study the pattern {P} by itself. For each position, count the letters at its end that also form its beginning. "
          f"The first entry is always 0.", P=P)
    k = 0
    for i in range(1, len(P)):
        while k > 0 and P[i] != P[k]:
            k = fail[k - 1]
        if P[i] == P[k]:
            k += 1
        fail[i] = k
        part = P[:i + 1]
        t.add("entry", draw(known=i + 1, entry=i), f"{part} ends with {part[-k:]} and also starts with {part[:k]}. So the entry is {k}." if k
              else f"No ending of {part} is also its beginning, apart from the whole word. So the entry is 0.", i=i, k=k)
    k = 0
    t.add("start", draw(0, 0), f"Now read the text, letter by letter. We never go back in the text.", k=0)
    for i, x in enumerate(T):
        while k > 0 and x != P[k]:
            old, new = k, fail[k - 1]
            t.add("jump", draw(k, i, bad=k), f"The text has {x} but the pattern needs {P[k]}. We matched {old} letters, and fail says that "
                  f"{f'the last {new} of them can start' if new > 1 else 'the last one can start' if new else 'none of them can start'} a new match.", i=i, k=old)
            k = new
        if x == P[k]:
            k += 1
            t.add("match", draw(k - 1, i, bad=k - 1), f"Both letters are {x}. Letters matched so far: {k} of {len(P)}.", i=i, k=k)
        else:
            t.add("miss", draw(0, i, bad=0), f"{x} is not {P[0]}, so no match can start here. Read the next letter.", i=i, k=0)
        if k == len(P):
            found.append(i - k + 1)
            t.add("found", draw(k - 1, i, hit=True), f"The whole pattern matches, starting at position {i - k + 1}. Go on with k = {fail[k - 1]}, so that overlapping matches are not missed.",
                  i=i, found=found)
            k = fail[k - 1]
    t.add("end", draw(), f"Done. {P} appears at position{'s' if len(found) > 1 else ''} {', '.join(map(str, found))}." if found
          else f"Done. {P} does not appear in the text.", found=found)
    return (T, P), (found, fail), t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
