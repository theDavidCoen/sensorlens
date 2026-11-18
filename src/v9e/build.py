#!/usr/bin/env python3
"""Costruisce SOLO index.v9e.html. Non tocca index.html, v9, v8, v9c, né la v9d live."""
import os, runpy, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent
R = TOOLS.parent
OUT = os.environ.get("OUT", str(R / "index.v9e.html"))
forbidden = {str((R / n).resolve()) for n in (
    "index.html", "index.v9.html", "index.v8.html", "index.v9c.html", "index.v9d.html"
)}
if pathlib.Path(OUT).resolve().as_posix() in forbidden or os.path.basename(OUT) in {
    "index.html", "index.v9.html", "index.v8.html", "index.v9c.html", "index.v9d.html"
}:
    raise SystemExit("refusing to overwrite " + OUT)
os.environ["OUT"] = OUT
sys.argv = [str(TOOLS / "build_v9e.py")]
runpy.run_path(str(TOOLS / "build_v9e.py"), run_name="__main__")
