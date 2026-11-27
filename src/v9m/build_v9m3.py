#!/usr/bin/env python3
"""v9m (0.15.0) = v9m (0.14.2, efe4d0b9...) + canonical public URL https://www.sensorlens.it/.

Input:  $SENSORLENS_BUILD_DIR/index.v9m2.html (sha256 efe4d0b9f8b4b4c23335ec5ba74dc58d5a3b232d984e0e1bf0aeffaae00925ac).
Output: $SENSORLENS_BUILD_DIR/index.v9m3.html (== site/index.html)."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9m2.html")
DST = os.path.join(ROOT, "index.v9m3.html")

sys.path.insert(0, HERE)
from site_url import NEW_BASE, OLD_BASE

V9M2_SHA = "efe4d0b9f8b4b4c23335ec5ba74dc58d5a3b232d984e0e1bf0aeffaae00925ac"

src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == V9M2_SHA, "unexpected v9m2 input"
n = src.count(OLD_BASE)
assert n >= 8, f"expected at least 8 {OLD_BASE!r}, got {n}"
out = src.replace(OLD_BASE, NEW_BASE)
assert OLD_BASE not in out
assert out.count(NEW_BASE) == n
open(DST, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))