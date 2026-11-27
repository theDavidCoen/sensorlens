#!/usr/bin/env python3
"""v9m (0.14.2) = v9m (0.14.1, 409e2221...) + <link rel="icon" href="favicon.ico"> for /favicon.ico requests.

Input:  $SENSORLENS_BUILD_DIR/index.v9m.html (sha256 409e22218cd8801793af2ee466c77064478dbe52575958de95a8ce48ddec7c82).
Output: $SENSORLENS_BUILD_DIR/index.v9m2.html (== site/index.html)."""
import hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9m.html")
DST = os.path.join(ROOT, "index.v9m2.html")
src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == "409e22218cd8801793af2ee466c77064478dbe52575958de95a8ce48ddec7c82", "unexpected v9m input"
needle = '<link rel="manifest" href="manifest.webmanifest">\n\n'
link = '<link rel="icon" href="favicon.ico" sizes="any">\n'
assert needle in src and link not in src
out = src.replace(needle, needle + link, 1)
open(DST, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))