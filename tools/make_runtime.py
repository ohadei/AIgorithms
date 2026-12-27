"""Pack Pyodide (Python for the browser) into runtime/, so that the site serves it itself.

Run only to change the Pyodide version:  npm install pyodide@0.27.7  then
python tools/make_runtime.py node_modules/pyodide
"""
import base64
import gzip
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

# The parts of the standard library that the algorithms and Pyodide itself need.
KEEP = """__future__ _collections_abc _compat_pickle _pyodide _pyodide_core _weakrefset _sitebuiltins abc ast asyncio
base64 bisect codecs collections concurrent contextlib contextvars copy copyreg dataclasses dis encodings enum fnmatch
functools genericpath hashlib heapq html importlib inspect io ipaddress json keyword linecache locale logging ntpath
numbers opcode _opcode_metadata operator os pathlib pickle posixpath pyodide pyodide_js platform random re reprlib
selectors shlex shutil signal site socket ssl stat statistics string struct subprocess sysconfig _sysconfigdata__emscripten_wasm32-emscripten
tarfile tempfile textwrap threading token tokenize traceback types typing urllib uuid warnings weakref webbrowser zipfile zipimport
fractions decimal _pydecimal hmac queue glob _strptime datetime _pydatetime calendar gettext""".split()

source, target = Path(sys.argv[1]), Path(__file__).parent.parent / "runtime"
target.mkdir(exist_ok=True)
small = io.BytesIO()
with zipfile.ZipFile(source / "python_stdlib.zip") as old, zipfile.ZipFile(small, "w", zipfile.ZIP_STORED) as new:
    for item in old.infolist():
        if item.filename.split("/")[0].split(".")[0] in KEEP and not item.is_dir():
            new.writestr(item.filename, old.read(item))


def pack(name, data):
    """gzip + base64 inside JSON: every host serves it, and it is far smaller than the original."""
    text = base64.b64encode(gzip.compress(data, 9, mtime=0)).decode()
    (target / name).write_text(json.dumps(text))
    print(name, len(data) // 1024, "KB ->", len(text) // 1024, "KB")


pack("python-core.json", (source / "pyodide.asm.wasm").read_bytes())
pack("python-library.json", small.getvalue())
lock = json.loads((source / "pyodide-lock.json").read_text())
(target / "pyodide-lock.json").write_text(json.dumps({"info": lock["info"], "packages": {}}))
for name in ("pyodide.js", "pyodide.asm.js"):
    text = (source / name).read_text().split("\n//# sourceMappingURL")[0]
    (target / name).write_text(text)
