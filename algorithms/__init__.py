"""AIgorithms engine. Runs unchanged in CPython and, through Pyodide, in the browser."""
import json

from . import (a_star, avl_tree, bellman_ford, bfs, binary_heap, binary_search, binary_search_tree,
               dijkstra, euclid, hash_table, huffman, kmp, knapsack, kruskal, lcs, merge_sort,
               n_queens, quick_sort, topological_sort, union_find)
from .core import InputError, plain_source, read_params

REGISTRY = {"binary-search": binary_search, "merge-sort": merge_sort, "quick-sort": quick_sort,
            "binary-heap": binary_heap, "binary-search-tree": binary_search_tree, "avl-tree": avl_tree,
            "hash-table": hash_table, "union-find": union_find,
            "bfs": bfs, "topological-sort": topological_sort, "dijkstra": dijkstra,
            "a-star": a_star, "bellman-ford": bellman_ford, "kruskal": kruskal,
            "knapsack": knapsack, "lcs": lcs,
            "kmp": kmp, "huffman": huffman, "euclid": euclid, "n-queens": n_queens}


def run_json(name, raw_params, seed):
    """The single entry point used by the web page. JSON in, JSON out."""
    module = REGISTRY[name]
    try:
        tracer = module.run(read_params(module.PARAMS, json.loads(raw_params)), seed)
        return json.dumps({"steps": tracer.steps}, ensure_ascii=False)
    except InputError as error:
        return json.dumps({"error": str(error)}, ensure_ascii=False)
