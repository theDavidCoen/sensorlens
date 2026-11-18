#!/usr/bin/env python3
"""Assembla index.html v8 (v7.1 + catalogo aggiornato dal server: connect-src self, lenses.json) da template_v9.html + foto (da index.v3.html) + banner (hero_v9.webp) + ghiera (SVG generato qui, una volta)
+ loghi (logos/logos.json) + lenses.json.   Uso: python3 tools/build_v7.py   (solo obiettivi: tools/update_rce_lenses.py --embed)"""
import json, os, re, math, base64
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..")
t = open(os.path.join(H, "template_v9e.html"), encoding="utf-8").read()
v3 = open(os.path.join(R, "index.v3.html"), encoding="utf-8").read()
photo = re.search(r"data:image/[a-z]+;base64,[A-Za-z0-9+/=]+", v3).group(0)
hero = "data:image/webp;base64," + base64.b64encode(open(os.path.join(H, "hero_v9.webp"), "rb").read()).decode()
logos = json.load(open(os.path.join(H, "logos", "logos.json"), encoding="utf-8"))
sprite, meta = [], {}
for i, (b, v) in enumerate(logos.items()):
    s = v["svg"].replace('fill="var(--logo-knock)"', 'style="fill:var(--logo-knock)"')
    m = re.search(r"<svg\b([^>]*)>", s); attrs = m.group(1)
    vb = re.search(r'viewBox="([^"]+)"', attrs).group(1); fill = re.search(r'\sfill="([^"]+)"', attrs)
    lid = re.sub(r"[^a-z0-9]", "", b.lower()) or "l%d" % i
    body = s[m.end():s.rindex("</svg>")]
    sprite.append(f'<symbol id="lg-{lid}" viewBox="{vb}"{(" fill=%s" % chr(34)+fill.group(1)+chr(34)) if fill else ""}>{body}</symbol>')
    x, y, w, h = [float(n) for n in re.split(r"[\s,]+", vb.strip())]
    meta[b] = {"id": lid, "vb": vb, "ar": round(w / h, 3)}

# ---- ghiera orizzontale: striscia del barilotto (godronatura + scala incisa), disegnata una sola volta ----
STOPS = [0.7,0.8,0.9,1,1.1,1.2,1.4,1.6,1.8,2,2.2,2.5,2.8,3.2,3.5,4,4.5,5,5.6,6.3,7.1,8,9,10,11,13,14,16,18,20,22,25,29,32]
FULL = {0.7,1,1.4,2,2.8,4,5.6,8,11,16,22,32}
f = lambda v: ("%.2f" % v).rstrip("0").rstrip(".")
BS, BPAD, SH = 40, 520, 82
W = (len(STOPS) - 1) * BS + 2 * BPAD
st = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{SH}" viewBox="0 0 {W} {SH}" aria-hidden="true" focusable="false"><defs>',
      '<pattern id="kn" width="6" height="34" patternUnits="userSpaceOnUse"><rect width="6" height="34" fill="#1c1d23"/><rect x="1" width="2.8" height="34" fill="#4c4e5a"/><rect x="1.3" width="1" height="34" fill="#8a8c9a" opacity=".55"/></pattern>',
      '<linearGradient id="kg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".45"/></linearGradient>',
      '<linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22232a"/><stop offset=".35" stop-color="#17181d"/><stop offset="1" stop-color="#0d0d11"/></linearGradient></defs>',
      f'<rect width="{W}" height="34" fill="url(#kn)"/><rect width="{W}" height="34" fill="url(#kg)"/>',
      f'<rect y="34" width="{W}" height="2.5" fill="#050507"/><rect y="36.5" width="{W}" height="{SH-36.5}" fill="url(#sg)"/>',
      f'<rect y="36.5" width="{W}" height=".8" fill="#fff" opacity=".12"/>']
for i, v in enumerate(STOPS):
    x = BPAD + i * BS
    if v in FULL:
        st.append(f'<rect x="{x-1}" y="38" width="2" height="12" rx="1" fill="#ececf2"/>')
        col = "#ff9d5c" if v == 0.7 else "#f3f3f7"
        st.append(f'<text x="{x}" y="70" text-anchor="middle" font-family="ui-sans-serif,system-ui,Arial,sans-serif" font-size="17" font-weight="650" fill="{col}">{f(v)}</text>')
    else:
        st.append(f'<rect x="{x-.7}" y="38" width="1.4" height="7" fill="#8d8e9a"/><circle cx="{x}" cy="64" r="1.3" fill="#6d6e7a"/>')
st.append('</svg>')
STRIP = "".join(st)
# ---- favicon (generati da tools/make_favicons.py): inline come data URI, così basta il singolo file ----
FV = os.path.join(H, "favicon_v9")
b64 = lambda p: base64.b64encode(open(os.path.join(FV, p), "rb").read()).decode()
from urllib.parse import quote
FAV = ('<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,' + quote(open(os.path.join(FV, "favicon.svg")).read(), safe=" /:=,.-'#") + '">\n'
       f'<link rel="icon" type="image/png" sizes="32x32" href="data:image/png;base64,{b64("favicon-32.png")}">\n'
       f'<link rel="icon" type="image/png" sizes="16x16" href="data:image/png;base64,{b64("favicon-16.png")}">\n'
       f'<link rel="icon" type="image/png" sizes="192x192" href="data:image/png;base64,{b64("icon-192.png")}">\n'
       f'<link rel="apple-touch-icon" sizes="180x180" href="data:image/png;base64,{b64("apple-touch-icon.png")}">')
t = (t.replace("@@HERO@@", hero).replace("@@STRIP@@", STRIP).replace("@@BS@@", str(BS)).replace("@@BPAD@@", str(BPAD)).replace("@@FAVICONS@@", FAV)
       .replace("@@SPRITE@@", "".join(sprite)).replace("@@LOGOMETA@@", json.dumps(meta, ensure_ascii=False, separators=(",", ":"))))
if "@@PHOTO@@" in t:
    t = t.replace("@@PHOTO@@", photo)

# genre photos (CC0, data URI): visGENRES
GDIR = os.path.join(H, "v9d", "genres")
gcredits = json.load(open(os.path.join(GDIR, "credits.json"), encoding="utf-8"))
genres = []
for g in gcredits:
    raw = open(os.path.join(GDIR, g["file"]), "rb").read()
    genres.append({
        "id": g["id"], "label": g["label"],
        "src": "data:image/webp;base64," + base64.b64encode(raw).decode(),
        "author": g.get("author",""), "license": g.get("license",""),
        "source": g.get("source",""), "credit": g.get("credit",""),
        "page": g.get("page",""),
    })
assert len(genres)==5
t = t.replace("@@GENRES@@", json.dumps(genres, ensure_ascii=False, separators=(",", ":")))
# Potere risolvente: incorpora i file della ricerca se presenti, altrimenti tabella vuota (niente dati inventati).
import pathlib as _pl
RP_DIR = _pl.Path(os.environ.get("SENSORLENS_RP_DIR", str(_pl.Path(__file__).resolve().parents[2] / "tools" / "resolving-power")))
rp_path = RP_DIR/"resolving-power.json"
if rp_path.is_file():
    RP = json.load(open(rp_path, encoding="utf-8"))
    print("resolving-power.json", RP.get("version"), "voci", len(RP.get("entries") or RP.get("lenses") or []))
else:
    RP = {"version":"0","updated_at":None,"entries":[],"awaiting":True,
          "logic":{"adatto":"Giudizio riservato a una fonte citata che indica l'obiettivo come adeguato a quella densità di pixel.",
                   "al_limite":"Giudizio riservato a una fonte citata che indica l'obiettivo al limite su quella densità.",
                   "non_adatto":"Giudizio riservato a una fonte citata che indica l'obiettivo come non adeguato a quella densità.",
                   "nd":"Senza una fonte citata non assegniamo un giudizio e non stimiamo valori."}}
    print("resolving-power.json assente: tabella vuota, UI pronta")

# Abbinamenti RCE già calcolati da match.py (niente fuzzy in pagina)
_cov = RP_DIR/"coverage.json"
if _cov.is_file():
    _C = json.load(open(_cov, encoding="utf-8"))
    from collections import defaultdict as _dd
    _urls = _dd(list)
    for _m in _C.get("matches") or []:
        _u = (_m.get("rce") or {}).get("url")
        if _u: _urls[_m["entry_id"]].append(_u)
    for _e in RP.get("entries") or []:
        _e["rce_urls"] = _urls.get(_e.get("id"), [])
    RP["coverage"] = _C.get("summary")
    print("coverage", RP["coverage"])
# In pagina: solo i campi del giudizio, niente testi interni (levels, policy, note per sviluppatori).
_CLIENT_DROP = ("levels","mtf_policy","dxomark_policy","rule","changelog","catalog_source","pixel_pitch_formula")
_RP = {k:v for k,v in RP.items() if k not in _CLIENT_DROP}
_RP["sources"] = [{k:s[k] for k in ("id","title","publisher","url","source_date","consulted") if k in s}
                  for s in (RP.get("sources") or [])]
_RP["entries"] = [{k:e[k] for k in ("id","canonical_name","aliases","brand","mount","claims","rce_urls") if k in e}
                  for e in (RP.get("entries") or [])]
RP = _RP
_rpjs = json.dumps(RP, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
t = t.replace("@@RPJSON@@", _rpjs)

guide_md = RP_DIR/"guida-potere-risolvente.md"
if guide_md.is_file():
    # markdown minimale: paragrafi e titoli, niente HTML grezzo non fidato oltre a escape
    import html as _html, re as _re
    raw = guide_md.read_text(encoding="utf-8")
    def it_accents(s):
        """Apostrofo ASCII su vocale finale (perche', e') → accento italiano. Tiene «po'»."""
        keep={"po","mo","va","to","do"}
        acc={"a":"à","e":"è","i":"ì","o":"ò","u":"ù","A":"À","E":"È","I":"Ì","O":"Ò","U":"Ù"}
        def repl(m):
            w=m.group(0); base=w[:-1]
            if base.lower() in keep: return w
            if base and base[-1] in acc: return base[:-1]+acc[base[-1]]
            return w
        return _re.sub(r"[A-Za-zÀ-ÿ]+'", repl, s)
    raw = it_accents(raw)
    def md_lite(s):
        s=s.replace("\r\n","\n")
        parts=[]
        for block in s.split("\n\n"):
            block=block.strip()
            if not block: continue
            if block.startswith("### "): parts.append("<h4>"+_html.escape(block[4:])+"</h4>")
            elif block.startswith("## "): parts.append("<h4>"+_html.escape(block[3:])+"</h4>")
            elif block.startswith("# "): parts.append("<h4>"+_html.escape(block[2:])+"</h4>")
            else:
                # italic/bold simple and links [t](u)
                e=_html.escape(block)
                e=_re.sub(r"\[([^\]]+)\]\((https://[^)]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', e)
                e=e.replace("\n","<br>")
                parts.append("<p>"+e+"</p>")
        return "".join(parts)
    GUIDE = md_lite(raw)
    print("guida-potere-risolvente.md", len(raw), "caratteri")
else:
    GUIDE = ""
    print("guida assente: testo d'attesa nella card Guide")
t = t.replace("@@RPGUIDE@@", json.dumps(GUIDE, ensure_ascii=False))

gbytes = sum(len(base64.b64decode(g["src"].split(",",1)[1])) for g in genres)

# prefer tools/v9d/lenses.json (campi img) senza toccare tools/lenses.json
Lp = os.path.join(H, "v9e", "lenses.json")
if not os.path.isfile(Lp):
    Lp = os.path.join(H, "v9d", "lenses.json")
if not os.path.isfile(Lp):
    Lp = os.path.join(H, "lenses.json")
L = json.load(open(Lp, encoding="utf-8"))
js = json.dumps(L, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\u0021--")
assert t.count("/*LENSES_START*/null/*LENSES_END*/") == 1
t = t.replace("/*LENSES_START*/null/*LENSES_END*/", "/*LENSES_START*/" + js + "/*LENSES_END*/")
assert "@@" not in t, re.findall(r"@@\w+@@", t)
OUT = os.environ.get("OUT", os.path.join(R, "index.v9e.html"))
if os.path.abspath(OUT) in {os.path.abspath(os.path.join(R, n)) for n in ("index.html", "index.v9.html", "index.v8.html", "index.v9c.html", "index.v9d.html")}:
    raise SystemExit("refusing to overwrite " + OUT)
open(OUT, "w", encoding="utf-8").write(t)
nimg=sum(1 for x in L.get("lenses") or L.get("L") or (L if isinstance(L,list) else []) if isinstance(x,dict) and x.get("img"))
print("index.v9e.html", len(t.encode()), "byte;", len(meta), "loghi;", L.get("count"), "obiettivi;", nimg, "con foto;", "generi", gbytes, "byte; striscia", len(STRIP), "byte")
