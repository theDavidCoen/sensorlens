#!/usr/bin/env python3
"""v9o (0.17.0) = v9n (0.16.0, a2b64058...) + quick-result judgement and mount logos.

The judgement block in the quick result card is a copy of the lens-card block, made
when a catalogue lens is chosen. The logo data URI stays in the v9n script only.
Brand logos in the quick result follow the chosen lens mount. At runtime the
map uses the #mountdb and #camdb copies embedded in the page, not the JSON
files on disk. With no catalogue lens, that row is unchanged.

Input:  $SENSORLENS_BUILD_DIR/index.v9n.html (sha256 a2b64058..., output of src/v9n/build_v9n.py).
Output: $SENSORLENS_BUILD_DIR/index.v9o.html (frozen 0.17.0, sha256 2dcbf483...).
site/index.html is that page plus the 2.0.0 mobile layer from src/v2/build_v2.py."""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9n.html")
DST = os.path.join(ROOT, "index.v9o.html")
V9N_SHA = "a2b640586f05fdb356435396d9bbab19c4fdd370a33969637b784fcef9f69026"

src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == V9N_SHA, "unexpected v9n input"


def engine(h):
    i = h.index("\nconst FF=Math.hypot(36,24);")
    a = h.rindex("<script>", 0, i)
    b = h.index("\n},{timeout:1500});", i)
    return h[a:b]


E0 = engine(src)
out = src

css = open(os.path.join(HERE, "v9o.css"), encoding="utf-8").read()
js = open(os.path.join(HERE, "v9o.js"), encoding="utf-8").read()
assert "opticallimits" not in css.lower() and "opticallimits" not in js.lower()
assert "</style>" not in css and js.lower().count("</script") == 1
assert js.rstrip().endswith("</script>")
assert "ANTEPRIMA" not in css and "ANTEPRIMA" not in js
assert "data:image/" not in js and "data:image/" not in css

marker = "/* v9n (0.16.0): OpticalLimits judgement on the selected-lens card. */"
i = out.index(marker)
j = out.index("</style>", i)
assert out.find("</style>", i) == j
out = out[:j] + css + "\n" + out[j:]

marker_js = "/* v9n (0.16.0): giudizio OpticalLimits nella scheda dell'obiettivo."
i = out.index(marker_js)
j = out.index("</script>", i)
out = out[: j + len("</script>")] + "\n" + js + out[j + len("</script>") :]

old_sync = """    b.hidden=hide});
}
"""
new_sync = """    b.hidden=hide});
  const afterLogos=window.v9oAfterLogos;if(afterLogos)afterLogos();
}
window.logoSync=logoSync;
"""
c = out.count(old_sync)
assert c == 1, c
out = out.replace(old_sync, new_sync, 1)

assert engine(out) == E0, "engine changed"
assert out.count("data:image/png;base64,") == src.count("data:image/png;base64,")
assert out.count('id="ol-verdicts"') == 1
assert out.count("window.v9oAfterLogos") == 2
assert "opticallimits-logo.png" not in out
open(DST, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))
