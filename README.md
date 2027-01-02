# AIgorithmsHub

A website that teaches algorithms with step-by-step visualizations, simple explanations and formal proofs.

**https://aigorithmshub.com**

- **Searching and sorting:** Binary Search, Merge Sort, Quick Sort
- **Data structures:** Binary Heap, Binary Search Tree, AVL Tree, Hash Table, Union-Find
- **Graphs:** BFS, Topological Sort, Dijkstra, A*, Bellman-Ford, Kruskal
- **Dynamic programming:** 0/1 Knapsack, LCS
- **Strings and more:** KMP, Huffman Coding, Euclid's Algorithm, N-Queens

## How it is built

| Folder | What is in it |
|---|---|
| `algorithms/` | Python: the algorithms, their steps, the text for each step and the SVG drawing |
| `content/` | The explanation and proof on each page |
| `web/` | The page frame: styles, buttons and timer |
| `previews/` | The picture shown when a page is shared, made by `tools/make_previews.py` |
| `runtime/` | Python for the browser ([Pyodide](https://pyodide.org) 0.27.7, MPL-2.0), packed by `tools/make_runtime.py` |
| `tests/` | Checks against brute force, and checks of what each proof claims while the code runs |
| `site/` | The built site, made by `build.py`. It is not stored in git |

The browser runs `algorithms/` as it is, using Pyodide (Python for the browser). No server code is needed.
Python is downloaded only when a visitor changes the input, so pages open quickly on a phone.

## Run it

    python build.py
    python -m http.server --directory site

Then open http://localhost:8000. You need Python 3.10 or later and an internet connection.

## Test it

    pip install pytest
    python -m pytest

## Publish it

Every push to `main` runs the tests, builds the site and publishes it to GitHub Pages (`.github/workflows/publish.yml`).

## Add an algorithm

1. Create `algorithms/<name>.py` with `SOURCE`, `PARAMS`, `trace` and `run`. `binary_search.py` is a good starting point.
2. Add it to `REGISTRY` in `algorithms/__init__.py` and to `TOPICS` in `build.py`, in the same order.
3. Write its explanation and proof in `content/<id>.html`.
4. Run `tools/make_previews.py` for its sharing picture.
5. Add a test, then run `build.py` again.

The code and content were written with the help of AI.
