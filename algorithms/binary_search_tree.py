from .core import *

SOURCE = '''
class Node:
    def __init__(self, key):
        self.key = key
        self.left = self.right = None

def insert(t, key):
    if t is None:
        return Node(key)                    #@new
    if key < t.key:
        t.left = insert(t.left, key)        #@goleft
    elif key > t.key:
        t.right = insert(t.right, key)      #@goright
    return t                                #@same

def search(t, key):                         #@search
    while t is not None and t.key != key:
        if key < t.key:
            t = t.left                      #@left
        else:
            t = t.right                     #@right
    return t is not None                    #@result
'''
PARAMS = [slider("n", "Keys to add", 4, 12, 7),
          text("target", "Key to find (optional)", "e.g. 42"),
          text("values", "Your own keys (optional)", "e.g. 50, 20, 70, 60")]


def trace(p, rng):
    keys = parse_numbers(p["values"], 1, 12) if p["values"] else rng.sample(range(1, 100), p["n"])
    target = (parse_numbers(p["target"], 1, 1)[0] if p["target"]
              else rng.choice(keys) if rng.random() < .7 else rng.randint(1, 99))
    depth = {}
    for k in keys:                          # depth of each key, to size the drawing
        if k not in depth:
            low = max((x for x in depth if x < k), key=lambda x: x, default=None)
            high = min((x for x in depth if x > k), key=lambda x: x, default=None)
            depth[k] = max((depth[x] + 1 for x in (low, high) if x is not None), default=0)
    deepest, t, root = max(depth.values()), Tracer(SOURCE), None

    def draw(path=(), now=None, look="active"):
        cls = {k: "wait" for k in path}
        if now is not None:
            cls[now] = look
        return draw_search_tree(root, set(keys), deepest, cls, hot=set(path[1:]) | {now})

    for key in keys:
        node, path = root, []
        while node is not None and node.key != key:
            path.append(node.key)
            side = "left" if key < node.key else "right"
            t.add("go" + side, draw(path[:-1], node.key), f"Adding {key}. It is {'smaller' if side == 'left' else 'larger'} than {node.key}, so go {side}.",
                  key=key, at=node.key)
            parent, node = node, getattr(node, side)
        if node is not None:
            t.add("same", draw(path, key, "done"), f"{key} is already in the tree, so nothing changes.", key=key)
            continue
        new = Node(key)
        if root is None:
            root = new
            words = f"The tree is empty, so {key} becomes the root."
        else:
            setattr(parent, side, new)
            words = f"This spot is free. {key} goes here, on the {side} of {parent.key}."
        t.add("new", draw(path, key, "done"), words, key=key)
    t.add("search", draw(), f"Now search for {target}, starting at the root.", key=target)
    node, path = root, []
    while node is not None and node.key != target:
        side = "left" if target < node.key else "right"
        t.add(side, draw(path, node.key), f"{target} is {'smaller' if side == 'left' else 'larger'} than {node.key}, so it can only be on the {side}.",
              key=target, at=node.key)
        path.append(node.key)
        node = getattr(node, side)
    found = node is not None
    t.add("result", draw(path, target if found else None, "done"), f"Found {target}." if found
          else f"There is nothing further on this side, so {target} is not in the tree.", key=target, result=found)
    return (keys, target), (root, found), t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
