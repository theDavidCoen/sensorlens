#!/usr/bin/env python3
"""v9m (0.14.1) = v9l.2 (0.13.0, edf059a4...) + an install invitation.
Chromium: our banner instead of the mini-infobar, after a calculation or a return visit.
iOS/iPadOS Safari: instructions to use Share, then Add to Home Screen. Firefox and other browsers: nothing.
"Non ora" is stored only in localStorage (equivFF.installa) for 30 days. Engine unchanged.

Input:  $SENSORLENS_BUILD_DIR/index.v9l2.html (sha256 edf059a4..., output of src/v9l2/build_v9l2.py).
Output: $SENSORLENS_BUILD_DIR/index.v9m.html (== site/index.html)."""
import hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9l2.html"); DST = os.path.join(ROOT, "index.v9m.html")
src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == "edf059a4d6fc88cd1b6cdac6552470a5d364700e9e53e8021ca57347a664b0a8", "unexpected v9l.2 input"
def engine(h):
    i = h.index('\nconst FF=Math.hypot(36,24);'); a = h.rindex("<script>", 0, i); b = h.index("\n},{timeout:1500});", i)
    return h[a:b]
E0 = engine(src); out = src
def rep(a, b, n=1):
    global out
    c = out.count(a); assert c == n, (c, a[:140]); out = out.replace(a, b)

css = open(os.path.join(HERE, "install.css"), encoding="utf-8").read()
assert "</" not in css
rep('''.eqline .zfoc b{color:var(--ink)}

</style>''', '''.eqline .zfoc b{color:var(--ink)}
''' + css + '''
</style>''')

BANNER = '''<div id="slInstall" class="sl-install" role="region" aria-label="Invito a installare l'app" hidden>
  <div class="sl-install-in">
    <p id="slInstallTxt"></p>
    <div class="sl-install-btns">
      <button type="button" class="go" id="slInstallGo" aria-label="Installa l'app">Installa</button>
      <button type="button" class="later" id="slInstallLater" aria-label="Non ora, nascondi l'invito per 30 giorni">Non ora</button>
    </div>
  </div>
</div>
'''
js = open(os.path.join(HERE, "install.js"), encoding="utf-8").read()
assert "</script" not in js.lower()
rep('''<a class="skip" href="#calcolatore">Vai al calcolatore</a>
<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs><symbol id="lg-fujifilm"''', '''<a class="skip" href="#calcolatore">Vai al calcolatore</a>
''' + BANNER + '''<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs><symbol id="lg-fujifilm"''')
rep('''<script>
/* v9i: web app installabile.''', '''<script>
''' + js + '''</script>
<script>
/* v9i: web app installabile.''')

assert engine(out) == E0, "engine changed"
open(DST, "w", encoding="utf-8").write(out)
print(hashlib.sha256(out.encode()).hexdigest(), len(out.encode()))
