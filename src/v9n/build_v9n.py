#!/usr/bin/env python3
"""v9n (0.16.0) = v9m (0.15.0, 3e79e7c9...) + OpticalLimits judgement on the lens card.

The 216 safe matches live in data/opticallimits_verdicts.json. Keys are RCE slugs
(the last path segment of each lens product URL). The build embeds only the fields
shown on the card and fails unless every key joins exactly one lens.

Input:  $SENSORLENS_BUILD_DIR/index.v9m3.html (sha256 3e79e7c9..., output of src/v9m/build_v9m3.py).
Output: $SENSORLENS_BUILD_DIR/index.v9n.html (== site/index.html)."""
import base64
import hashlib
import json
import os
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9m3.html")
DST = os.path.join(ROOT, "index.v9n.html")
V9M3_SHA = "3e79e7c947d35992396415f06f7d43a76e002b62a6278105a2bc4cef9c5cd7e9"
SHOW = (
    "overall",
    "overall_max",
    "label",
    "optical",
    "build",
    "price_performance",
    "quote",
    "review_url",
)

src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == V9M3_SHA, "unexpected v9m3 input"


def engine(h):
    i = h.index("\nconst FF=Math.hypot(36,24);")
    a = h.rindex("<script>", 0, i)
    b = h.index("\n},{timeout:1500});", i)
    return h[a:b]


E0 = engine(src)
out = src


def rep(a, b, n=1):
    global out
    c = out.count(a)
    assert c == n, (c, a[:140])
    out = out.replace(a, b)


def slug(url):
    parts = [p for p in str(url or "").split("/") if p]
    return parts[-1] if parts else ""


raw = json.load(open(os.path.join(REPO, "data", "opticallimits_verdicts.json"), encoding="utf-8"))
lenses = raw["lenses"]
assert raw.get("count") == 216 and len(lenses) == 216, (raw.get("count"), len(lenses))
assert isinstance(raw.get("labels_note"), str) and raw["labels_note"].strip()
db = json.load(open(os.path.join(REPO, "site", "lenses.json"), encoding="utf-8"))
by = {}
for lens in db["lenses"]:
    key = slug(lens.get("u"))
    by.setdefault(key, []).append(lens)
missing, extra, bad = [], [], []
for key, row in lenses.items():
    hits = by.get(key, [])
    if len(hits) != 1:
        missing.append((key, len(hits)))
    if row.get("rce_id") != key or slug(row.get("rce_path")) != key:
        bad.append(key)
    if row.get("overall_max") not in (10, 100):
        bad.append(key)
    parsed = urlparse(str(row.get("review_url") or ""))
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in (
        "opticallimits.com",
        "www.opticallimits.com",
    ):
        bad.append(key)
if missing or bad:
    raise SystemExit(f"OpticalLimits join failed: unmatched={missing[:8]} bad={bad[:8]}")
joined = set(lenses)
# every embedded key is a real lens; the catalogue may contain lenses with no verdict
assert len(joined) == 216

slim = {}
for key in sorted(lenses):
    row = lenses[key]
    slim[key] = {field: row[field] for field in SHOW}
payload = json.dumps(slim, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
assert "</" not in payload and "ANTEPRIMA" not in payload
for forbidden in ("rce_path", "rce_id", '"brand"', '"mount"', '"model"'):
    assert forbidden not in payload, forbidden

LOGO_SHA = "e62d92cb3764d7db89ec5170cf5ed00cca3bba1f6fd2b7c3b8a66b209f8ec271"
logo = open(os.path.join(REPO, "site", "img", "opticallimits-logo.png"), "rb").read()
assert len(logo) == 7772 and hashlib.sha256(logo).hexdigest() == LOGO_SHA, "unexpected OpticalLimits logo"
logo_uri = "data:image/png;base64," + base64.b64encode(logo).decode("ascii")

css = open(os.path.join(HERE, "v9n.css"), encoding="utf-8").read()
assert "</" not in css and "ANTEPRIMA" not in css
js = open(os.path.join(HERE, "v9n.js"), encoding="utf-8").read()
assert js.count("__OL_LOGO_DATA_URI__") == 1
js = js.replace("__OL_LOGO_DATA_URI__", logo_uri)
assert js.lower().count("</script") == 1 and js.rstrip().endswith("</script>")
assert "ANTEPRIMA" not in js and "opticallimits-logo.png" not in js and logo_uri in js

rep(
    """.sl-install-btns button{flex:1 1 auto}
}
</style>""",
    """.sl-install-btns button{flex:1 1 auto}
}
"""
    + css
    + """
</style>""",
)
data_script = '<script type="application/json" id="ol-verdicts">' + payload + "</script>\n"
rep(
    """<script>
/* v9i: web app installabile.""",
    data_script + js + """<script>
/* v9i: web app installabile.""",
)

assert engine(out) == E0, "engine changed"
assert out.count('id="ol-verdicts"') == 1
assert out.count("Giudizio OpticalLimits") >= 1
assert out.count(logo_uri) == 1
assert "opticallimits-logo.png" not in out
open(DST, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))
