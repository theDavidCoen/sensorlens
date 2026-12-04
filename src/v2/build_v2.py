#!/usr/bin/env python3
"""SensorLens 2.1.0 mobile shell on the frozen 0.17.0 page.

Input:  $SENSORLENS_BUILD_DIR/index.v9o.html (sha256 2dcbf483..., output of src/v9o/build_v9o.py).
Output: $SENSORLENS_BUILD_DIR/index.v2.html (== site/index.html).

The desktop page, the calculation engine and the OpticalLimits logo data URI are unchanged.
The mobile UI is a separate layer, enabled by html.sl2.
"""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.environ.get("SENSORLENS_BUILD_DIR") or os.path.join(REPO, ".build"))
SRC = os.path.join(ROOT, "index.v9o.html")
DST = os.path.join(ROOT, "index.v2.html")
V9O_SHA = "2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a"

BOOT = """(function(){
  try{
    var q=new URLSearchParams(location.search).get("mobile");
    if(q==="0")return;
    var on=q==="1";
    if(!on){
      var narrow=false, coarse=false, dm=false;
      try{narrow=matchMedia("(max-width: 820px)").matches;}catch(e){}
      try{coarse=matchMedia("(pointer: coarse)").matches;}catch(e){}
      try{
        dm=matchMedia("(display-mode: standalone)").matches
          ||matchMedia("(display-mode: fullscreen)").matches
          ||matchMedia("(display-mode: minimal-ui)").matches
          ||navigator.standalone===true;
      }catch(e){}
      on=narrow||(dm&&coarse);
    }
    if(!on)return;
    document.documentElement.classList.add("sl2");
    var theme="light";
    try{
      var raw=localStorage.getItem("sensorlens.v2");
      if(raw&&raw.length<262144){
        var d=JSON.parse(raw);
        if(d&&d.theme==="dark")theme="dark";
      }
    }catch(e){}
    document.documentElement.setAttribute("data-theme",theme);
    var color=theme==="dark"?"#12142C":"#F4F1FA";
    var nodes=document.querySelectorAll('meta[name="theme-color"]');
    if(nodes.length){
      nodes[0].setAttribute("content",color);
      nodes[0].removeAttribute("media");
      for(var ti=nodes.length-1;ti>=1;ti--)nodes[ti].parentNode.removeChild(nodes[ti]);
    }
    var vp=document.querySelector('meta[name="viewport"]');
    if(vp)vp.setAttribute("content","width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover,interactive-widget=resizes-visual");
  }catch(e){}
})();"""

THEME = '<script>(function(){try{var t=localStorage.getItem("equivFF.theme");if(t==="system"){localStorage.removeItem("equivFF.theme");t=null}if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(e){}})();</script>\n'


def engine(h):
    i = h.index("\nconst FF=Math.hypot(36,24);")
    a = h.rindex("<script>", 0, i)
    b = h.index("\n},{timeout:1500});", i)
    return h[a:b]


def main():
    src = open(SRC, encoding="utf-8").read()
    assert hashlib.sha256(src.encode()).hexdigest() == V9O_SHA, "unexpected v9o input"
    before = engine(src)
    css = open(os.path.join(HERE, "v2.css"), encoding="utf-8").read().strip("\n")
    logic = open(os.path.join(HERE, "logic.js"), encoding="utf-8").read().strip("\n")
    quiz = open(os.path.join(HERE, "quiz.js"), encoding="utf-8").read().strip("\n")
    app = open(os.path.join(HERE, "app.js"), encoding="utf-8").read().strip("\n")
    for name, text in (("css", css), ("logic", logic), ("quiz", quiz), ("app", app), ("boot", BOOT)):
        assert "</script>" not in text and "</style>" not in text, name
        assert "<!--sl2-" not in text, name
    assert src.count(THEME) == 1
    boot = "<!--sl2-boot-->\n<script>\n" + BOOT + "\n</script>\n<!--/sl2-boot-->\n"
    style = "<!--sl2-css-->\n<style>\n" + css + "\n</style>\n<!--/sl2-css-->\n"
    mount = (
        "<!--sl2-mount-->\n<div id=\"sl2\"></div>\n<script>\n" + logic +
        "\n</script>\n<script>\n" + quiz + "\n</script>\n<script>\n" + app + "\n</script>\n<!--/sl2-mount-->\n"
    )
    out = src.replace(THEME, THEME + boot, 1)
    assert out.count("</head>") == 1
    out = out.replace("</head>", style + "</head>", 1)
    assert out.count("</body>") == 1
    out = out.replace("</body>", mount + "</body>", 1)
    assert engine(out) == before
    logos = out.count('src="data:image/png;base64,')
    assert logos == src.count('src="data:image/png;base64,'), logos
    open(DST, "w", encoding="utf-8", newline="\n").write(out)
    print(hashlib.sha256(out.encode()).hexdigest())


if __name__ == "__main__":
    main()
