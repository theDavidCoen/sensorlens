#!/usr/bin/env python3
"""SensorLens 2.4.0 mobile shell on the frozen 0.17.0 page.

Input:  $SENSORLENS_BUILD_DIR/index.v9o.html (sha256 2dcbf483..., output of src/v9o/build_v9o.py).
Output: $SENSORLENS_BUILD_DIR/index.v2.html (== site/index.html).

The desktop page, the calculation engine and the OpticalLimits logo data URI are unchanged.
The mobile UI is a separate layer, enabled by html.sl2.
"""
import hashlib
import os
import re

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
    window.__sl2cat={q:[],on:null,etag:{}};
    var sl2note=function(url,res){
      try{
        if(!res||!res.ok||typeof res.clone!=="function")return;
        var u=new URL(url,location.href);
        if(u.origin!==location.origin)return;
        var path=u.pathname;
        var file=null;
        if(path.slice(-12)==="/lenses.json")file="lenses";
        else if(path.slice(-16)==="/fotocamere.json")file="cameras";
        if(!file)return;
        var tag="";
        try{tag=res.headers&&res.headers.get?(res.headers.get("ETag")||""):"";}catch(e){tag="";}
        var box=window.__sl2cat;
        if(tag&&box.etag[file]===tag)return;
        box.etag[file]=tag;
        res.clone().json().then(function(body){
          var item={file:file,body:body};
          box.q.push(item);
          if(typeof box.on!=="function")window.__sl2queued=(window.__sl2queued||0)+1;
          if(typeof box.on==="function")box.on(item);
        },function(){});
      }catch(e){}
    };
    if(typeof window.fetch==="function"){
      var sl2fetch=window.fetch;
      window.fetch=function(){
        var args=arguments;
        var url="";
        try{url=(args[0]&&args[0].url)?String(args[0].url):String(args[0]||"");}catch(e){url="";}
        var pending;
        try{pending=sl2fetch.apply(this,args);}catch(e){return Promise.reject(e);}
        try{
          if(pending&&typeof pending.then==="function"){
            pending.then(function(res){try{sl2note(url,res);}catch(e2){}},function(){});
          }
        }catch(e3){}
        return pending;
      };
    }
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

TESTER_BOOT_JS = """(function(){
  try{
    var inAndroidApp=location.hostname==="appassets.androidplatform.net"||!!window.SensorLensNative;
    if(inAndroidApp)document.documentElement.classList.add("sl-android-app");
  }catch(e){}
})();"""

TESTER_CSS = """.sl-tester{box-sizing:border-box;background:#FFFFFF;color:#12142C;max-width:560px;width:100%;border-radius:20px;display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding:12px 14px;margin-top:16px;box-shadow:0 10px 28px rgba(7,11,28,.28)}
.sl-tester-ic{width:42px;height:42px;border-radius:13px;background:#EEEAFF;color:#4F3AD6;display:grid;place-items:center;flex:none}
.sl-tester-ic svg{width:22px;height:22px;display:block}
.sl-tester-tx{flex:1 1 180px;min-width:0}
.sl-tester-tx b{display:block;font-size:.95rem;color:#12142C}
.sl-tester-tx small{display:block;font-size:.82rem;color:#4A4C68}
.sl-tester-btn{display:inline-flex;align-items:center;background:#4F3AD6;color:#FFFFFF;min-height:44px;padding:0 16px;border-radius:999px;text-decoration:none;font-weight:650}
.sl-tester-btn:focus-visible{outline:2px solid #4F3AD6;outline-offset:2px}
html[data-theme="dark"] .sl-tester{background:#FFFFFF;color:#12142C}
@media (prefers-color-scheme: dark){.sl-tester{background:#FFFFFF;color:#12142C}}
@media (min-width:900px){body:has(.sl-tester) .mast{min-height:460px}}
@media (min-width:640px) and (max-width:899px){body:has(.sl-tester) .mast{min-height:500px;max-height:none}}
@media (max-width:639px){body:has(.sl-tester) .mast{min-height:500px}}
html.sl-android-app .sl-tester{display:none!important}"""

GOCALC = '<a class="cta" href="#calcolatore" id="goCalc">Vai al Calcolatore <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></a>'


def engine(h):
    i = h.index("\nconst FF=Math.hypot(36,24);")
    a = h.rindex("<script>", 0, i)
    b = h.index("\n},{timeout:1500});", i)
    return h[a:b]


def tester_card_html(url):
    return (
        '<aside class="sl-tester" data-tester-card="1">\n'
        '  <span class="sl-tester-ic" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M11 18h2"/></svg></span>\n'
        '  <span class="sl-tester-tx">\n'
        "    <b>Diventa tester dell'app Android</b>\n"
        "    <small>Ci servono 12 persone per 14 giorni. È gratis.</small>\n"
        "  </span>\n"
        '  <a class="sl-tester-btn" href="' + url + '" target="_blank" rel="noopener noreferrer">\n'
        '    Voglio provarla <span aria-hidden="true">→</span>\n'
        '    <span class="sr"> (si apre in una nuova scheda)</span>\n'
        "  </a>\n"
        "</aside>"
    )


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
    flag_m = re.search(r"var TESTER_CARD = (true|false);", logic)
    url_m = re.search(r'var TESTER_GROUP_URL = "([^"]*)";', logic)
    assert flag_m and url_m, "tester constants missing from logic.js"
    tester_on = flag_m.group(1) == "true" and url_m.group(1) != ""
    tester_url = url_m.group(1)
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
    if tester_on:
        for name, text in (("tester-css", TESTER_CSS), ("tester-boot", TESTER_BOOT_JS)):
            assert "</script>" not in text and "</style>" not in text, name
            assert "<!--sl2-" not in text, name
            assert "<!--sl-tester-" not in text, name
        card = tester_card_html(tester_url)
        assert "<!--sl2-" not in card and "<!--sl-tester-" not in card
        tester_boot = "<!--sl-tester-boot-->\n<script>\n" + TESTER_BOOT_JS + "\n</script>\n<!--/sl-tester-boot-->\n"
        tester_style = "<!--sl-tester-css-->\n<style>\n" + TESTER_CSS + "\n</style>\n<!--/sl-tester-css-->\n"
        tester_html = "<!--sl-tester-card-->\n" + card + "\n<!--/sl-tester-card-->\n"
        assert out.count(THEME) == 1
        out = out.replace(THEME, THEME + tester_boot, 1)
        assert out.count("</head>") == 1
        out = out.replace("</head>", tester_style + "</head>", 1)
        needle = GOCALC + "\n"
        assert out.count(needle) == 1
        out = out.replace(needle, GOCALC + "\n" + tester_html, 1)
        assert out.count("<!--sl-tester-boot-->") == 1
        assert out.count("<!--sl-tester-css-->") == 1
        assert out.count("<!--sl-tester-card-->") == 1
    assert engine(out) == before
    logos = out.count('src="data:image/png;base64,')
    assert logos == src.count('src="data:image/png;base64,'), logos
    open(DST, "w", encoding="utf-8", newline="\n").write(out)
    print(hashlib.sha256(out.encode()).hexdigest())


if __name__ == "__main__":
    main()
