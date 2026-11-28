#!/usr/bin/env python3
"""0.14.2 (v9m): favicon.ico at site root, valid multi-size ICO, HTML and SW references."""
import hashlib, os, struct, sys
from PIL import Image

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SITE = os.path.join(REPO, "site")
OK, FAIL = [], []


def chk(name, cond, info=""):
    (OK if cond else FAIL).append(name if cond else f"{name}: {info}")
    print(("ok  " if cond else "FAIL"), name, "" if cond else info)


ICO = os.path.join(SITE, "favicon.ico")
chk("site/favicon.ico exists", os.path.isfile(ICO))
with open(ICO, "rb") as f:
    raw = f.read()
chk("favicon.ico is non-empty", len(raw) > 0, len(raw))
chk("favicon.ico magic ICO", raw[:4] == b"\x00\x00\x01\x00")
n = struct.unpack("<H", raw[4:6])[0]
chk("favicon.ico embeds 3 images", n == 3, n)
sizes = set()
off = 6
for _ in range(n):
    w, h = raw[off], raw[off + 1]
    off += 16
    sizes.add((256 if w == 0 else w, 256 if h == 0 else h))
chk("favicon.ico sizes 16, 32, 48", sizes == {(16, 16), (32, 32), (48, 48)}, sizes)
try:
    im = Image.open(ICO)
    chk("Pillow opens favicon.ico", im.format == "ICO")
except Exception as e:
    chk("Pillow opens favicon.ico", False, str(e))

H = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
chk('index.html links favicon.ico', 'rel="icon" href="favicon.ico"' in H)
chk("inline favicon links unchanged", 'rel="icon" type="image/svg+xml"' in H and 'rel="apple-touch-icon"' in H)

sw = open(os.path.join(SITE, "sw.js"), encoding="utf-8").read()
chk('SW cache sensorlens-v9m-7', 'const VERSION = "sensorlens-v9m-7";' in sw)
prec = sw[sw.index("PRECACHE"):sw.index("];", sw.index("PRECACHE"))]
chk("SW precaches favicon.ico", '"favicon.ico"' in prec)

# build chain: v9m2 reproduces site/index.html
import subprocess, shutil, tempfile

LINK = '<link rel="icon" href="favicon.ico" sizes="any">\n'
OLD_BASE = "https://sensorlens.davidcoen.it/"
NEW_BASE = "https://www.sensorlens.it/"
page15 = subprocess.run(
    ["git", "-C", REPO, "show", "34e8aa17:site/index.html"],
    capture_output=True,
    check=True,
).stdout.decode("utf-8")
chk("index.html has favicon.ico link", LINK in open(os.path.join(SITE, "index.html"), encoding="utf-8").read())
chk("0.15.0 page has favicon.ico link", LINK in page15)
v9m_txt = page15.replace(NEW_BASE, OLD_BASE).replace(LINK, "", 1)
chk(
    "0.14.1 index.html sha256 (without favicon link)",
    hashlib.sha256(v9m_txt.encode()).hexdigest()
    == "409e22218cd8801793af2ee466c77064478dbe52575958de95a8ce48ddec7c82",
    hashlib.sha256(v9m_txt.encode()).hexdigest()[:16],
)

B = tempfile.mkdtemp(prefix="sl-fav-")
try:
    open(os.path.join(B, "index.v9m.html"), "w", encoding="utf-8").write(v9m_txt)
    _r = subprocess.run(
        [sys.executable, os.path.join(REPO, "src", "v9m", "build_v9m2.py")],
        env=dict(os.environ, SENSORLENS_BUILD_DIR=B),
        capture_output=True,
        text=True,
    )
    chk(
        "build: src/v9m/build_v9m2.py gives 0.14.2 (efe4d0b9...)",
        _r.returncode == 0
        and hashlib.sha256(open(os.path.join(B, "index.v9m2.html"), "rb").read()).hexdigest()
        == "efe4d0b9f8b4b4c23335ec5ba74dc58d5a3b232d984e0e1bf0aeffaae00925ac",
        _r.stderr[-300:] if _r.returncode else "",
    )
    _r3 = subprocess.run(
        [sys.executable, os.path.join(REPO, "src", "v9m", "build_v9m3.py")],
        env=dict(os.environ, SENSORLENS_BUILD_DIR=B),
        capture_output=True,
        text=True,
    )
    built = open(os.path.join(B, "index.v9m3.html"), "rb").read() if _r3.returncode == 0 else b""
    chk(
        "build: src/v9m/build_v9m3.py reproduces the 0.15.0 page byte for byte",
        _r3.returncode == 0 and built == page15.encode("utf-8"),
        _r3.stderr[-300:] if _r3.returncode else (len(built), len(page15.encode("utf-8"))),
    )
finally:
    shutil.rmtree(B, True)

# ICO should match the generator output in src/v9e/favicon_v9 (same asset pipeline)
src_ico = os.path.join(REPO, "src", "v9e", "favicon_v9", "favicon.ico")
if os.path.isfile(src_ico):
    chk(
        "site/favicon.ico matches src/v9e/favicon_v9/favicon.ico",
        hashlib.sha256(raw).hexdigest() == hashlib.sha256(open(src_ico, "rb").read()).hexdigest(),
    )

print("\n", len(OK), "ok,", len(FAIL), "fail")
for f in FAIL:
    print(" ", f)
sys.exit(1 if FAIL else 0)