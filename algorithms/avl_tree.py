from .core import *

SOURCE = '''
class Node:
    def __init__(self, key):
        self.key, self.height = key, 1
        self.left = self.right = None

def height(t):
    return t.height if t else 0

def update(t):
    t.height = 1 + max(height(t.left), height(t.right))

def rotate_right(t):
    s = t.left
    t.left, s.right = s.right, t
    update(t)
    update(s)
    return s

def rotate_left(t):
    s = t.right
    t.right, s.left = s.left, t
    update(t)
    update(s)
    return s

def insert(t, key):
    if t is None:
        return Node(key)                                #@new
    if key < t.key:
        t.left = insert(t.left, key)
    elif key > t.key:
        t.right = insert(t.right, key)
    else:
        return t                                        #@same
    update(t)
    if height(t.left) - height(t.right) > 1:
        if key > t.left.key:
            t.left = rotate_left(t.left)                #@innerleft
        return rotate_right(t)                          #@right
    if height(t.right) - height(t.left) > 1:
        if key < t.right.key:
            t.right = rotate_right(t.right)             #@innerright
        return rotate_left(t)                           #@left
    return t                                            #@balanced
'''
PARAMS = [slider("n", "Keys to add", 4, 12, 8),
          text("values", "Your own keys (optional)", "e.g. 10, 20, 30, 40, 50")]


def height(t):
    return t.height if t else 0


def update(t):
    t.height = 1 + max(height(t.left), height(t.right))


def rotate(t, up):
    """Move the child on side `up` above t."""
    down = "left" if up == "right" else "right"
    s = getattr(t, up)
    setattr(t, up, getattr(s, down))
    setattr(s, down, t)
    update(t)
    update(s)
    return s


def trace(p, rng):
    keys = parse_numbers(p["values"], 1, 12) if p["values"] else rng.sample(range(1, 100), p["n"])
    t, root = Tracer(SOURCE), None

    many = len(set(keys))
    deepest = 4 if many >= 8 else 3 if many >= 5 else 2      # including a new key just before a rotation

    def draw(now=None, look="active", path=()):
        cls = {k: "wait" for k in path}
        if now is not None:
            cls[now] = look
        notes = {x.key: f"h{x.height}" for x, _ in tree_nodes(root)}
        return draw_search_tree(root, set(keys), deepest, cls, notes)

    def attach(parent, old, new):
        nonlocal root
        if parent is None:
            root = new
        elif parent.left is old:
            parent.left = new
        else:
            parent.right = new

    for key in keys:
        node, path = root, []
        while node is not None and node.key != key:
            path.append(node)
            node = node.left if key < node.key else node.right
        if node is not None:
            t.add("same", draw(key, "done"), f"{key} is already in the tree, so nothing changes.", key=key)
            continue
        new = Node(key)
        if path:
            setattr(path[-1], "left" if key < path[-1].key else "right", new)
        else:
            root = new
        t.add("new", draw(key, "done", [x.key for x in path]), f"Add {key} as in any search tree: smaller keys on the left, larger on the right. "
              f"The label h is the height of each subtree.", key=key)
        for k in range(len(path) - 1, -1, -1):
            x, parent = path[k], path[k - 1] if k else None
            update(x)
            lh, rh = height(x.left), height(x.right)
            state = dict(key=key, at=x.key, left=lh, right=rh)
            if abs(lh - rh) <= 1:
                t.add("balanced", draw(x.key), f"Back at {x.key}: left height {lh}, right height {rh}. "
                      f"The difference is at most 1, so it is balanced.", **state)
                continue
            heavy, other = ("left", "right") if lh > rh else ("right", "left")
            child = getattr(x, heavy)
            if (key > child.key) if heavy == "left" else (key < child.key):
                t.add("inner" + heavy, draw(x.key, path=[child.key]), f"{x.key} is out of balance ({lh} and {rh}), and the new key went to the inner side. "
                      f"First rotate {child.key} to the {heavy}.", **state)
                setattr(x, heavy, rotate(child, other))
                child = getattr(x, heavy)
            t.add(other, draw(x.key, path=[child.key]), f"The {heavy} side of {x.key} is too tall ({height(x.left)} and {height(x.right)}). "
                  f"Rotate {x.key} to the {other}, so {child.key} moves up.", **state)
            attach(parent, x, rotate(x, heavy))
            t.add(other, draw(child.key, "done"), f"{child.key} is on top now, and this part is balanced again.", key=key)
    t.add("balanced", draw(), f"All keys are in. The height is {height(root)}, for {len(set(keys))} keys.", height=height(root))
    return keys, root, t


def run(params, seed):
    return trace(params, new_rng(seed))[-1]
