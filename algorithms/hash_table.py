from .core import *

SOURCE = '''
def insert(table, key):
    chain = table[key % len(table)]             #@hash
    if key not in chain:
        chain.append(key)                       #@add

def contains(table, key):
    for other in table[key % len(table)]:       #@bucket
        if other == key:                        #@differ
            return True                         #@found
    return False                                #@missing
'''
PARAMS = [slider("n", "Keys to add", 3, 14, 8),
          slider("m", "Buckets", 2, 9, 5),
          text("target", "Key to find (optional)", "e.g. 42"),
          text("values", "Your own keys (optional)", "e.g. 12, 22, 7, 35")]


def trace(p, rng):
    m = p["m"]
    keys = parse_numbers(p["values"], 1, 14) if p["values"] else rng.sample(range(1, 100), p["n"])
    target = (parse_numbers(p["target"], 1, 1)[0] if p["target"]
              else rng.choice(keys) if rng.random() < .7 else rng.randint(1, 99))
    t, table = Tracer(SOURCE), [[] for _ in range(m)]

    def draw(row=None, cells=None):
        out = []
        for b in range(m):
            y = 6 + 36 * b
            out.append(box(8, y, 54, 32, b, "wait" if b == row else "off", 15))
            out.append(f'<path d="M66 {y + 16}H80" class="link"/>')
            chain = row_of_cells(table[b], y, cells if b == row and cells else {}, 33, 84, 32, 15)[0]
            out.append(chain or label(90, y + 22, "empty", "t note", 14, "start"))
        return svg(8 + 36 * m, *out)

    for key in keys:
        b = key % m
        t.add("hash", draw(b), f"Add {key}. Divide by {m} and keep the remainder: {key} mod {m} = {b}. So {key} belongs in bucket {b}.", key=key, bucket=b)
        if key in table[b]:
            t.add("hash", draw(b, {table[b].index(key): "done"}), f"{key} is already there, so nothing changes.", key=key, bucket=b)
            continue
        crowd = len(table[b])
        table[b].append(key)
        t.add("add", draw(b, {crowd: "done"}), f"Put {key} at the end of the chain in bucket {b}." if crowd else f"Bucket {b} is empty, so {key} is first there.",
              key=key, bucket=b)
    b = target % m
    t.add("bucket", draw(b), f"Now search for {target}: {target} mod {m} = {b}. If it is in the table, it must be in bucket {b}.", key=target, bucket=b)
    found = False
    for i, other in enumerate(table[b]):
        if other == target:
            found = True
            t.add("found", draw(b, {**{k: "group" for k in range(i)}, i: "done"}), f"Found {target} after looking at {i + 1} of {len(set(keys))} keys.",
                  key=target, looked_at=i + 1)
            break
        t.add("differ", draw(b, {**{k: "group" for k in range(i)}, i: "active"}), f"{other} is not {target}. Move on.", key=target, looked_at=i + 1)
    if not found:
        t.add("missing", draw(b, {k: "group" for k in range(len(table[b]))}), f"The chain has ended, so {target} is not in the table. "
              f"We looked at {len(table[b])} of {len(set(keys))} keys.", key=target, looked_at=len(table[b]))
    return (keys, m, target), (table, found), t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
