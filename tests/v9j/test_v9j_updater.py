#!/usr/bin/env python3
"""Test dell'aggiornamento notturno fotocamere (sensorlens_cameras_update.py) contro un finto RCE locale.
Nessuna richiesta a rcefoto.com o ai produttori."""
import importlib.util, io, json, os, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
UPD = os.path.join(HERE, "..", "..", "tools", "updater", "sensorlens_cameras_update.py")
SPECS = os.path.join(HERE, "..", "..", "tools", "updater", "camera-specs.json")
WS = os.path.join(HERE, "..", "..", "tools", "updater", "sensorlens_web_server.py")
spec = importlib.util.spec_from_file_location("upd", UPD); U = importlib.util.module_from_spec(spec); spec.loader.exec_module(U)
R = []
def chk(name, ok, info=""):
    R.append(bool(ok)); print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(info)[:300]}"))

def card(name, slug, price="1.000€"):
    d = json.dumps({"item_name": name, "item_type_iso": "usato", "available": 1}).replace("'", "&#39;")
    return (f"<div class=\"sn_items_product col\" data-items='{d}'><a href=\"https://www.rcefoto.com/scheda-prodotto/{slug}/\">"
            f"<img srcset=\"https://media.rcefoto.com/test/{slug}.jpg 400w\"></a><span class=\"fw-bold text-gray-700\"> {price} </span>vedi tutti</div>")
MODE = {"robots": "User-agent: *\nDisallow: /catalogo/*?\nAllow: /catalogo/*?pag=\n", "status": 200, "n": 80}
def pages():
    # 80 corpi «sony mirrorless», 20 per pagina; il primo è un obiettivo (da scartare)
    names = [("Zhongyi speedmaster 50mm f/0,95", "zhongyi-50")] + [("Sony A7 IV", "sony-a7-iv"), ("Sony A6400", "sony-a6400"),
             ("Canon EOS 1D Mark IV", "canon-1d-mark-iv"), ("Pentax Q7", "pentax-q7")] + \
            [(f"Sony Prova {i}", f"sony-prova-{i}") for i in range(MODE["n"])]
    return [names[i:i + 20] for i in range(0, len(names), 20)]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/robots.txt":
            b = MODE["robots"].encode(); self.send_response(200); self.end_headers(); self.wfile.write(b); return
        if MODE["status"] != 200:
            self.send_response(MODE["status"]); self.end_headers(); return
        if self.path.startswith("/catalogo/digitale/sony-d/mirrorless-d/?pag="):
            p = int(self.path.split("=")[-1]); P = pages()
            body = "".join(card(n, s) for n, s in P[p - 1]) if p <= len(P) else ""
            b = ("<html>" + body + "</html>").encode(); self.send_response(200); self.end_headers(); self.wfile.write(b); return
        self.send_response(404); self.end_headers()
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"
tmp = tempfile.mkdtemp(prefix="v9j-upd-")
site, cache = os.path.join(tmp, "site"), os.path.join(tmp, "cache"); os.makedirs(site)
specf = os.path.join(tmp, "specs.json")
json.dump({"version": "t", "updated_at": "2026-11-18", "models": {
    "sony-a7-iv": {"name": "Sony A7 IV", "mp": 33.0, "sw": 35.9, "sh": 23.9, "src": "https://www.sony.com/x", "checked": "2026-11-18"},
    "sony-a6400": {"name": "Sony A6400", "mp": 24.2, "sw": 23.5, "sh": 15.6, "src": "https://www.sony.com/y", "checked": "2026-11-18"},
    "canon-1d-mark-iv": {"name": "Canon EOS-1D Mark IV", "mp": 16.1, "sw": 27.9, "sh": 18.6, "src": "https://canon.example/z", "checked": "2026-11-18", "label": "APS-H"},
    "sony-prova-1": {"name": "Sony Prova 1", "mp": 20, "src": "https://www.sony.com/p", "checked": "2026-11-18", "fmt_decl": "apsc-canon"},
    "sony-prova-2": {"name": "Sony Prova 2", "mp": 12.2, "src": "https://www.sony.com/q", "checked": "2026-11-18", "fmt_decl": "ff", "fmt_text": "35 mm full frame"},
    "sony-prova-3": {"name": "Sony Prova 3", "mp": 24, "sw": 23.5, "sh": 15.6, "src": "https://www.sony.com/r"},
    # regola delle 2 fonti (dati non ufficiali)
    "sony-prova-4": {"name": "Sony Prova 4", "mp": 24.2, "sw": 23.5, "sh": 15.6, "sourceType": "unofficial-corroborated", "sources": [
        {"url": "https://www.dpreview.com/a", "quote": "24.2 MP APS-C 23.5 x 15.6 mm", "checked": "2026-11-17", "mp": 24.2, "sw": 23.5, "sh": 15.6},
        {"url": "https://www.imaging-resource.com/b", "quote": "Effective Megapixels 24 | Sensor size 23.5mm x 15.6mm", "checked": "2026-11-18", "mp": 24, "sw": 23.5, "sh": 15.6}]},
    "sony-prova-5": {"name": "Sony Prova 5", "mp": 24.2, "sw": 23.5, "sh": 15.6, "sourceType": "unofficial-corroborated", "sources": [
        {"url": "https://www.dpreview.com/a", "quote": "24.2 MP", "checked": "2026-11-18", "mp": 24.2, "sw": 23.5, "sh": 15.6}]},
    "sony-prova-6": {"name": "Sony Prova 6", "mp": 24.2, "sw": 23.5, "sh": 15.6, "sourceType": "unofficial-corroborated", "sources": [
        {"url": "https://www.dpreview.com/a", "quote": "24.2 MP", "checked": "2026-11-18", "mp": 24.2, "sw": 23.5, "sh": 15.6},
        {"url": "https://en.wikipedia.org/wiki/X", "quote": "24.2 MP", "checked": "2026-11-18", "mp": 24.2, "sw": 23.5, "sh": 15.6}]},
    "sony-prova-7": {"name": "Sony Prova 7", "mp": 24.2, "sw": 23.5, "sh": 15.6, "sourceType": "unofficial-corroborated", "sources": [
        {"url": "https://www.dpreview.com/a", "quote": "24.2 MP", "checked": "2026-11-18", "mp": 24.2, "sw": 23.5, "sh": 15.6},
        {"url": "https://www.imaging-resource.com/b", "quote": "20.1 MP", "checked": "2026-11-18", "mp": 20.1, "sw": 23.5, "sh": 15.6}]},
    "sony-prova-8": {"name": "Sony Prova 8", "mp": 24.2, "sw": 23.5, "sh": 15.6, "sourceType": "unofficial-corroborated", "sources": [
        {"url": "https://www.dpreview.com/a", "quote": "24.2 MP", "checked": "2026-11-18", "mp": 24.2, "sw": 23.5, "sh": 15.6},
        {"url": "https://www.imaging-resource.com/b", "quote": "24.2 MP", "checked": "2026-11-18", "mp": 24.2, "sw": 22.3, "sh": 14.9}]},
    "sony-prova-9": {"name": "Sony Prova 9", "mp": 24.2, "sw": 23.5, "sh": 15.6, "sourceType": "voci-di-forum", "src": "https://forum.example/x", "checked": "2026-11-18"}}}, open(specf, "w"))
def run(*extra):
    env = dict(os.environ, RCE_BASE=BASE, SENSORLENS_RCE_DELAY="0")
    return subprocess.run([sys.executable, UPD, "--site", site, "--cache", cache, "--specs", specf, "--no-photos", *extra],
                          env=env, capture_output=True, text=True, timeout=120)
# 1) giro riuscito
r = run("--force"); out = os.path.join(site, "fotocamere.json")
chk("giro riuscito: exit 0", r.returncode == 0, r.stderr[-400:])
d = json.load(open(out)); C = {c["id"]: c for c in d["cameras"]}
chk("obiettivo scartato (non è un corpo macchina)", "zhongyi-50" not in C)
chk("conteggio corpi", d["count"] == len(d["cameras"]) == MODE["n"] + 4, d["count"])
p4 = C["sony-prova-4"]
chk("2 fonti indipendenti concordi → ok, sourceType unofficial-corroborated", p4["st"] == "ok" and p4["fmt"] == "apsc-fuji" and p4["mp"] == 24.2 and p4.get("sourceType") == "unofficial-corroborated", p4)
chk("non ufficiale: tutte le fonti con URL, riga citata e data nel file", [x["url"] for x in p4.get("sources", [])] == ["https://www.dpreview.com/a", "https://www.imaging-resource.com/b"]
    and all(x["quote"] and x["checked"] for x in p4["sources"]) and p4["chk"] == "2026-11-18", p4.get("sources"))
chk("dato ufficiale: sourceType official e nessun elenco sources", C["sony-a7-iv"].get("sourceType") == "official" and "sources" not in C["sony-a7-iv"], C["sony-a7-iv"])
chk("una sola fonte non ufficiale → nd", C["sony-prova-5"]["st"] == "nd" and "mp" not in C["sony-prova-5"], C["sony-prova-5"])
chk("seconda fonte solo Wikipedia → nd", C["sony-prova-6"]["st"] == "nd", C["sony-prova-6"])
chk("MP discordi tra le fonti → nd", C["sony-prova-7"]["st"] == "nd", C["sony-prova-7"])
chk("formato discorde tra le fonti → nd", C["sony-prova-8"]["st"] == "nd", C["sony-prova-8"])
chk("sourceType sconosciuto → nd", C["sony-prova-9"]["st"] == "nd", C["sony-prova-9"])
bst = d.get("by_source_type", {})
chk("by_source_type nel file", bst.get("unofficial-corroborated") == 1 and bst.get("official") == sum(c.get("sourceType") == "official" for c in d["cameras"])
    and bst.get("none") == sum(c["st"] == "nd" for c in d["cameras"]), bst)
a7 = C["sony-a7-iv"]
chk("A7 IV: formato ff dalle misure ufficiali", a7.get("fmt") == "ff" and a7["st"] == "ok", a7)
chk("A7 IV: MP ufficiali, fonte e data", a7["mp"] == 33.0 and a7["src"].startswith("https://www.sony.com") and a7["chk"] == "2026-11-18", a7)
chk("A6400: APS-C 1.5x (id interno apsc-fuji)", C["sony-a6400"].get("fmt") == "apsc-fuji", C["sony-a6400"])
c1d = C["canon-1d-mark-iv"]
chk("v9j.3 APS-H 27,9×18,6: dati ufficiali → formato apsh-129, niente etichetta «fx»", c1d["st"] == "ok" and c1d.get("fmt") == "apsh-129" and "sl" not in c1d, c1d)
q7 = C["pentax-q7"]
chk("senza dati: st=nd, niente formato né MP (nessuna stima)", q7["st"] == "nd" and not any(k in q7 for k in ("fmt", "mp", "sw", "sh", "src")), q7)
chk("fmt_decl diverso da ff ignorato → nd", C["sony-prova-1"]["st"] == "nd" and "mp" not in C["sony-prova-1"], C["sony-prova-1"])
p2 = C["sony-prova-2"]
chk("fmt_decl ff con testo ufficiale → ok senza misure inventate", p2["st"] == "ok" and p2["fmt"] == "ff" and "sw" not in p2 and p2.get("fd") == "35 mm full frame", p2)
chk("specifica senza data di controllo → nd", C["sony-prova-3"]["st"] == "nd", C["sony-prova-3"])
chk("contatori coerenti", d["with_data"] == sum(c["st"] == "ok" for c in d["cameras"]) and d["other_format"] == 0 and
    d["without_data"] == d["count"] - d["with_data"], (d["with_data"], d["other_format"], d["without_data"]))
chk("foto con percorso locale cam-img/ (nessuna origine esterna)", all(c["img"].startswith("cam-img/") and c["img"].endswith(".webp") for c in d["cameras"] if "img" in c))
chk("link RCE relativo alla base", a7["u"] == "/scheda-prodotto/sony-a7-iv/" and d["base"] == "https://www.rcefoto.com", a7["u"])
st = json.load(open(os.path.join(site, "update-status.json")))
chk("update-status: sezione cameras ok", st["cameras"]["state"] == "ok" and st["cameras"]["count"] == d["count"], st)
pend = json.load(open(os.path.join(cache, "sensorlens", "cameras-pending.json")))
chk("elenco dei modelli senza dati per la revisione", any(m["id"] == "pentax-q7" for m in pend["models"]), pend["count"])
good = open(out, "rb").read()
# 2) troppo recente: niente da fare
r = run(); chk("min-age: nessun giro se il file ha meno di 20 h", r.returncode == 0 and "niente da fare" in r.stderr and open(out, "rb").read() == good, r.stderr[-200:])
# 3) RCE in errore → resta l'ultimo file buono
MODE["status"] = 500
shutil.rmtree(os.path.join(cache, "sensorlens", "cameras-html"))
r = run("--force")
chk("RCE 500: exit 1", r.returncode == 1, r.returncode)
chk("RCE 500: fotocamere.json invariato", open(out, "rb").read() == good)
s2 = json.load(open(os.path.join(cache, "sensorlens", "cameras-state.json")))
chk("RCE 500: stato errore registrato", s2["state"] == "error" and s2["last_error"], s2)
chk("RCE 500: update-status cameras.state=error", json.load(open(os.path.join(site, "update-status.json")))["cameras"]["state"] == "error")
_pub = json.load(open(os.path.join(site, "update-status.json")))["cameras"]
chk("RCE 500: public last_error is generic (no server paths)", _pub["last_error"] and "/" not in _pub["last_error"] and _pub["last_error"] != s2["last_error"], _pub)
# 4) risposta incompleta (poche fotocamere) → resta il vecchio
MODE["status"] = 200; MODE["n"] = 10
shutil.rmtree(os.path.join(cache, "sensorlens", "cameras-html"))
r = run("--force")
chk("elenco troppo corto: exit 1 e file invariato", r.returncode == 1 and open(out, "rb").read() == good, r.stderr[-200:])
# 5) robots.txt che vieta → nessuna pagina scaricata
MODE["n"] = 80; MODE["robots"] = "User-agent: *\nDisallow: /catalogo/\n"
shutil.rmtree(os.path.join(cache, "sensorlens", "cameras-html"))
r = run("--force")
chk("robots.txt che vieta: exit 1, file invariato", r.returncode == 1 and "robots" in r.stderr and open(out, "rb").read() == good, r.stderr[-200:])
MODE["robots"] = "User-agent: *\nDisallow: /catalogo/*?\nAllow: /catalogo/*?pag=\n"
# 6) --rebuild offline
r = subprocess.run([sys.executable, UPD, "--site", site, "--cache", cache, "--specs", specf, "--rebuild"],
                   env=dict(os.environ, RCE_BASE="http://127.0.0.1:9"), capture_output=True, text=True, timeout=60)
chk("--rebuild senza rete: exit 0", r.returncode == 0, r.stderr[-300:])
# 7) unità
rb = ["User-agent: *", "Disallow: /catalogo/*?", "Allow: /catalogo/*?pag="]
chk("robots: ?pag= consentito", U.robots_allows(rb, "/catalogo/digitale/sony-d/mirrorless-d/?pag=2"))
chk("robots: altri parametri vietati", not U.robots_allows(rb, "/catalogo/digitale/sony-d/mirrorless-d/?ord=1"))
chk("fmt_for 35.9×23.9 → ff", U.fmt_for(35.9, 23.9) == "ff")
chk("fmt_for 23.5×15.6 → apsc-fuji", U.fmt_for(23.5, 15.6) == "apsc-fuji")
chk("fmt_for 22.3×14.9 → apsc-canon", U.fmt_for(22.3, 14.9) == "apsc-canon")
chk("fmt_for 17.4×13.0 → m43", U.fmt_for(17.4, 13.0) == "m43")
chk("fmt_for 43.8×32.9 → gfx", U.fmt_for(43.8, 32.9) == "gfx")
chk("fmt_for 13.2×8.8 → 1in", U.fmt_for(13.2, 8.8) == "1in")
chk("v9j.3 fmt_for 27.9×18.6 (APS-H) → apsh-129", U.fmt_for(27.9, 18.6) == "apsh-129")
chk("fmt_for 24.9×18.7 (Super35/4:3) → None", U.fmt_for(24.9, 18.7) is None)
# regola delle 2 fonti, unità
S2 = lambda u, mp=24.2, sw=23.5, sh=15.6, q="riga", d="2026-11-18": {"url": u, "quote": q, "checked": d, "mp": mp, "sw": sw, "sh": sh}
base = {"mp": 24.2, "sw": 23.5, "sh": 15.6, "sourceType": "unofficial-corroborated"}
cor = lambda *x: U.corroborated(dict(base, sources=list(x)))
chk("2 host diversi concordi → accettato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b")) is not None)
chk("MP 24 e 24,2 (arrotondamento) → accettato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b", mp=24)) is not None)
chk("MP 24,2 e 24,6 → rifiutato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b", mp=24.6)) is None)
chk("stesso sito due volte → rifiutato", cor(S2("https://www.dpreview.com/a"), S2("https://dpreview.com/b")) is None)
chk("Wikipedia come terza conferma → accettato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b"), S2("https://it.wikipedia.org/w")) is not None)
chk("Wikipedia come terza ma discorde → rifiutato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b"), S2("https://it.wikipedia.org/w", mp=20)) is None)
chk("fonte senza riga citata → rifiutato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b", q="")) is None)
chk("fonte senza data → rifiutato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b", d="")) is None)
chk("fonte http (non https) → rifiutato", cor(S2("https://www.dpreview.com/a"), S2("http://www.imaging-resource.com/b")) is None)
chk("formati diversi (APS-C 1.5x vs Canon) → rifiutato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b", sw=22.3, sh=14.9)) is None)
chk("misure leggermente diverse ma stesso formato → accettato", cor(S2("https://www.dpreview.com/a"), S2("https://www.imaging-resource.com/b", sw=23.6, sh=15.7)) is not None)
chk("nessuna fonte → rifiutato", cor() is None)
chk("DECL_OK: ff, m43, apsc-fuji", set(U.DECL_OK) == {"ff", "m43", "apsc-fuji"})
_ws = importlib.util.spec_from_file_location("ws", WS); W = importlib.util.module_from_spec(_ws); _ws.loader.exec_module(W)
chk("UA identico all'aggiornamento obiettivi", U.UA == W.UA and "SensorLens-catalog/" in U.UA, (U.UA, W.UA))
src = open(UPD).read()
chk("updater: nessun riferimento a Lenstip", "lenstip" not in src.lower())
chk("updater: nessun URL webcall/cPanel o ddns", not any(x in src.lower() for x in ("cpanel", "webcall", "sensorlens-ddns")))
# 8) tabella dati reale: ogni voce ha fonte ufficiale https e data
SA = json.load(open(SPECS))["models"]
S = {k: v for k, v in SA.items() if v.get("sourceType", "official") == "official"}
SU = {k: v for k, v in SA.items() if v.get("sourceType") == "unofficial-corroborated"}
chk("camera-specs: solo sourceType official o unofficial-corroborated", len(S) + len(SU) == len(SA), [k for k in SA if k not in S and k not in SU])
OFF = ("sony.com", "sony.jp", "fujifilm-x.com", "fujifilm.com", "fujifilm.co.jp", "fujifilm-dsc.com", "nikon.com", "nikon-image.com", "nikonimglib.com",
       "canon-europe.com", "global.canon", "ricoh-imaging.co.jp", "sigma-global.com", "hasselblad.com", "panasonic.com", "panasonic.jp",
       "omsystem.com", "olympus.co.jp", "leica-camera.com", "pixii.fr")
import re as _re
def _off(u):
    m = _re.match(r"https://web\.archive\.org/web/\d+(?:id_)?/(https?://[^/]+)", u)
    h = (m.group(1) if m else (u if u.startswith("https://") else "")).split("://", 1)[-1].split("/")[0].split(":")[0]
    return any(h == o or h.endswith("." + o) for o in OFF)
bad = [k for k, v in S.items() if not (v.get("src", "").startswith("https://") and _off(v["src"]) and v.get("checked"))]
chk("camera-specs: voci ufficiali con fonte del produttore https (anche archiviata) e data", not bad, bad[:5])
bad = [k for k in SU if U.corroborated(SU[k]) is None]
chk("camera-specs: voci non ufficiali superano la regola delle 2 fonti", not bad, bad)
bad = [k for k, v in SA.items() if not (4 <= v["mp"] <= 410)]
chk("camera-specs: megapixel plausibili", not bad, bad)
bad = [k for k, v in S.items() if not (v.get("evidence") and v["evidence"].get("mp"))] + [k for k, v in SU.items() if not all(x.get("quote") for x in v["sources"])]
chk("camera-specs: ogni voce cita la riga della pagina ufficiale", not bad, bad[:5])
chk("camera-specs: nessuna fonte Lenstip", "lenstip" not in open(SPECS).read().lower())
shutil.rmtree(tmp); srv.shutdown()
print(f"\n{sum(R)}/{len(R)} PASS")
sys.exit(0 if all(R) else 1)
