#!/usr/bin/env python3
"""
sensorlens_web_server.py - server statico dell'origine di SensorLens (sostituisce `python3 -m http.server`)
con aggiornamento automatico del catalogo obiettivi RCE Foto per /<SITE_DIR>/ (default /obiettivi/).

DROP-IN DI http.server
  Stessa riga di comando di `python3 -m http.server`:
      python3 sensorlens_web_server.py <PORT> --bind <BIND_ADDR> --directory <DOCROOT>
  Serve TUTTI i file statici della cartella esattamente come http.server (SimpleHTTPRequestHandler,
  un thread per richiesta). In più gestisce solo due percorsi:

  GET|HEAD /obiettivi/lenses.json
      Risponde SUBITO con il file lenses.json presente su disco (mai dopo uno scrape).
      Se il file è più vecchio del TTL (default 3600 s = 1 ora) avvia in background lo scrape di
      rcefoto.com (thread separato, file lock, 1 richiesta ogni 1,5 s, robots.txt rispettato).
      Intestazioni: Cache-Control: no-cache, ETag (304 con If-None-Match), Last-Modified,
      X-Lenses-State: fresh | updating | error, X-Lenses-Updated-At, X-Lenses-TTL.
  GET|POST /obiettivi/update-lenses        (aggiornamento manuale, facoltativo)
      Risponde SUBITO in JSON: 202 {"status":"updating",...} se lo scrape è partito o è già in corso,
      200 {"status":"fresh"|"error",...} altrimenti. Forza un aggiornamento solo se l'ultimo ha più di
      5 minuti (protezione per RCE). Con ?status=1 mostra solo lo stato, senza avviare nulla.

  Cache / TTL: 1 ora (--ttl). Età = mtime di lenses.json, che viene riscritto a ogni scrape riuscito.
  Se lo scrape fallisce (RCE giù, robots.txt, risposte incomplete, meno del 60% degli obiettivi
  precedenti) il vecchio lenses.json resta com'è e non si riprova prima di 15 minuti.
  Scrittura atomica: file temporaneo .lenses.json.tmp-PID nella stessa cartella + os.replace.
  Lock: fcntl.flock su <CACHE_DIR>/lenses.lock (default ~/.cache/sensorlens) -> mai due scrape insieme,
  nemmeno tra processi diversi (server + eventuale `--once` da riga di comando).
  Se lenses.json manca all'avvio, lo crea dal catalogo incorporato in <SITE_DIR>/index.html.

ALTRI USI
  python3 sensorlens_web_server.py --directory <DOCROOT> --once     # aggiorna ora se scaduto
  python3 sensorlens_web_server.py --directory <DOCROOT> --once --force
  python3 sensorlens_web_server.py --directory <DOCROOT> --status   # stato in JSON
  Opzioni: --lenses-dir obiettivi  --ttl 3600  --cache-dir ~/.cache/sensorlens  --no-refresh
           -p/--protocol HTTP/1.0 (come http.server)

REQUISITI: solo libreria standard, Python >= 3.8 (provato con 3.13 e 3.14), Linux (fcntl).
  L'utente del servizio deve poter scrivere in <DOCROOT>/<SITE_DIR>/ (lenses.json) e in --cache-dir.
  Nessun segreto, nessuna porta aggiuntiva; nessuna richiesta verso l'esterno tranne rcefoto.com.
  Variabili d'ambiente: SENSORLENS_CACHE (cache, come --cache-dir).
  Solo per i test: RCE_BASE (URL di un finto RCE), SENSORLENS_RCE_DELAY (secondi tra richieste).
"""
import argparse, datetime, email.utils, errno, fcntl, glob, hashlib, html, json, os, re, sys, threading, time
import urllib.parse, urllib.request, urllib.robotparser
from functools import partial
from http import HTTPStatus
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

VERSION = "1.0"
BASE = "https://www.rcefoto.com"                       # usato nei dati (link alle schede)
FETCH_BASE = os.environ.get("RCE_BASE", BASE).rstrip("/")
CATS = ["sony", "fujifilm", "canon-compatible", "nikon-compatible", "olympus", "panasonic",
        "leica", "hasselblad", "sigma-fotocamere-obiettivi-sa", "pentax", "varie"]
UA = ("Mozilla/5.0 (X11; Linux x86_64) SensorLens-catalog/" + VERSION +
      " (catalogo obiettivi per uso personale; 1 richiesta ogni 1,5 s; al massimo un aggiornamento all'ora)")
DELAY = float(os.environ.get("SENSORLENS_RCE_DELAY", "1.5"))
MAX_REQ = 300
TTL = 3600
ONVISIT_AGE = 36 * 3600  # ripiego on-visit: avvia lo scrape solo se il catalogo ha più di 36 ore
FAIL_BACKOFF = 900          # dopo un errore non si riprova per 15 minuti
MANUAL_MIN = 300            # /update-lenses forza al massimo ogni 5 minuti
MIN_COUNT, MIN_RATIO = 200, 0.6
LOG = lambda *a: print("[lenses]", *a, file=sys.stderr, flush=True)

def default_cache_dir():
    """Cache predefinita: $SENSORLENS_CACHE, altrimenti ~/.cache/sensorlens (o --cache-dir)."""
    v = os.environ.get("SENSORLENS_CACHE")
    if v:
        return v
    return os.path.join(os.path.expanduser("~"), ".cache", "sensorlens")

class ScrapeError(Exception): pass

class RCEScraper:
    """Scarica le pagine di categoria obiettivi-d con calma. Cache HTML su disco (max_age) = ripresa dopo un crash."""
    def __init__(self, cache_dir, max_age=86400, offline=False, delay=DELAY, progress=None, fresh_after=0):
        self.cache, self.max_age, self.offline, self.delay, self.fresh_after = cache_dir, max_age, offline, delay, fresh_after
        self.nreq, self.pages, self.failed, self.progress = 0, 0, 0, progress or (lambda **k: None)
    def robots_ok(self):
        if self.offline: return True
        rp = urllib.robotparser.RobotFileParser(FETCH_BASE + "/robots.txt")
        req = urllib.request.Request(FETCH_BASE + "/robots.txt", headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r: rp.parse(r.read().decode("utf-8", "ignore").splitlines())
        except urllib.error.HTTPError as e:
            if e.code in (401, 403): return False
            if e.code >= 500: raise ScrapeError(f"RCE non disponibile (HTTP {e.code} su robots.txt)")
            return True                                # robots.txt assente (4xx) = tutto permesso
        except Exception as e:
            raise ScrapeError(f"RCE non raggiungibile ({e.__class__.__name__}: {e})")
        self.nreq += 1
        return rp.can_fetch(UA, FETCH_BASE + "/catalogo/digitale/sony-d/obiettivi-d/?pag=1")
    def fetch(self, url):
        fn = os.path.join(self.cache, re.sub(r"[^a-z0-9]+", "_", url.replace(FETCH_BASE, BASE).lower())[-120:] + ".html")
        if os.path.exists(fn) and (self.offline or (time.time() - os.path.getmtime(fn) < self.max_age and os.path.getmtime(fn) > self.fresh_after)):
            return open(fn, encoding="utf-8", errors="ignore").read()
        if self.offline: return ""
        if self.nreq >= MAX_REQ: raise ScrapeError("limite di richieste raggiunto")
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "it-IT,it"})
        for t in range(3):
            time.sleep(self.delay); self.nreq += 1
            try:
                with urllib.request.urlopen(req, timeout=40) as r: s = r.read().decode("utf-8", "ignore")
                os.makedirs(self.cache, exist_ok=True)
                tmp = fn + ".tmp"; open(tmp, "w", encoding="utf-8").write(s); os.replace(tmp, fn)
                return s
            except Exception as e:
                LOG("errore", url, e); time.sleep(5 * (t + 1) if self.delay >= 1 else 0.05)
        self.failed += 1
        raise ScrapeError(f"pagina non scaricata: {url}")
    def scrape(self):
        items, seen = [], set()
        for c in CATS:
            for p in range(1, 60):
                s = self.fetch(f"{FETCH_BASE}/catalogo/digitale/{c}-d/obiettivi-d/?pag={p}")
                self.pages += 1
                got = [x for x in parse_page(s) if x["url"] not in seen]
                self.progress(pages=self.pages, items=len(items) + len(got), requests=self.nreq)
                if not got: break
                for x in got: seen.add(x["url"]); x["cat"] = c; items.append(x)
        return items

CARD = re.compile(r"<div class=\"sn_items_product\s[^\"]*\"[^>]*data-items='([^']+)'(.*?)vedi tutti", re.S)
def parse_page(s):
    out = []
    for m in CARD.finditer(s):
        try: d = json.loads(html.unescape(m.group(1)))
        except Exception: continue
        body = m.group(2)
        u = re.search(r'href="(https://www\.rcefoto\.com/scheda-prodotto/[^"]+)"', body)
        sub = re.search(r'sn_paragraph__40 fw-semibold[^>]*>\s*([^<]+?)\s*<', body)
        pr = re.search(r'fw-bold text-gray-700">\s*([^<]+?)\s*<', body)
        if not u: continue
        img_url = first_img(body)
        out.append({"raw": html.unescape(d.get("item_name", "")).replace("\\/", "/").strip(),
                    "cat_mount": (sub.group(1).strip() if sub else ""), "brand_iso": d.get("brand_iso"),
                    "available": d.get("available"), "price": pr.group(1).strip() if pr else "",
                    "url": u.group(1), "img_url": img_url})
    return out

PHOTO_HOST = "media.rcefoto.com"

def is_photo_url(u):
    """True only for https://media.rcefoto.com/... (parsed URL: scheme https, exact hostname, default port,
    no user info). A substring check would also accept e.g. https://media.rcefoto.com.example.net/."""
    try:
        p = urllib.parse.urlsplit((u or "").strip())
        port = p.port
    except ValueError:
        return False
    return (p.scheme == "https" and p.hostname == PHOTO_HOST and port in (None, 443)
            and p.username is None and p.password is None)

def first_img(body):
    """Prima URL media.rcefoto.com dal data-srcset (o src) della card di elenco: nessuna scheda prodotto extra."""
    for m in re.finditer(r'(?:data-)?srcset="([^"]+)"', body, re.I):
        raw = html.unescape(m.group(1))
        for part in raw.split(","):
            url = part.strip().split()[0] if part.strip() else ""
            if is_photo_url(url):
                return url
    m = re.search(r'(?:data-)?src="(https://media\.rcefoto\.com/[^"]+)"', body, re.I)
    url = html.unescape(m.group(1)) if m else ""
    return url if is_photo_url(url) else ""

def img_key(url):
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]

# ---------------------------------------------------------------- parsing nomi
# accessori che non sono obiettivi (sempre scartati)
HARD_SKIP = re.compile(r"adapter|adattator|speed ?booster|lens turbo|converter|convertitore|conversion|teleconv|"
    r"moltiplicat|extender|\bTC-?\d|\bTC\b|\bFTZ\b|\bLA-EA|\bMC-11\b|\bEF-EOS|\bWCL-|\bTCL-|\bWCON|\bWU-\d|usb dock|"
    r"lens station|extension tube|tubo|tubi|\bMCEX|\bfiltr|filter|tappo|\bcap\b|paraluce|\bhood\b|soffiett|bellows|"
    r"duplicat|close.?up|custodia|borsa|\bcase\b|polarizz|\bVCL-", re.I)
CONV = re.compile(r"\b\d(?:[.,]\d)?\s?x\b", re.I)   # 1.4x, 2x ... senza focale = moltiplicatore
BRANDS = [("Voigtländer", r"voigtl"), ("Zeiss", r"zeiss|carl zeiss|distagon|planar|sonnar|batis|loxia|otus|milvus|touit|biogon"),
          ("Sony", r"sony"), ("Fujifilm", r"fuji"), ("Canon", r"canon"), ("Nikon", r"nikon|nikkor"),
          ("OM System", r"om system|om-system"), ("Olympus", r"olympus|zuiko"), ("Panasonic", r"panasonic|lumix"),
          ("Leica", r"leica|leitz|summilux|summicron|summarit|elmarit|noctilux|elmar|telyt"),
          ("Hasselblad", r"hasselblad"), ("Sigma", r"sigma"), ("Tamron", r"tamron"),
          ("Samyang", r"samyang|rokinon|xeen"), ("Walimex", r"walimex"), ("Viltrox", r"viltrox"), ("Tokina", r"tokina"), ("Laowa", r"laowa|venus"),
          ("7Artisans", r"7 ?artisan"), ("TTArtisan", r"tt ?artisan"), ("Sirui", r"sirui"), ("Meike", r"meike"),
          ("Pentax", r"pentax|smc"), ("Yongnuo", r"yongnuo"), ("Irix", r"irix"), ("Mamiya", r"mamiya"),
          ("Ricoh", r"ricoh"), ("Kipon", r"kipon"), ("Mitakon", r"mitakon|zhongyi"), ("Lensbaby", r"lensbaby"),
          ("Schneider", r"schneider"), ("Rodenstock", r"rodenstock"), ("Minolta", r"minolta"), ("Contax", r"contax"),
          ("Meyer-Optik", r"meyer"), ("Helios", r"helios"), ("DJI", r"\bdji\b"), ("KamLan", r"kamlan"),
          ("Kenko", r"kenko"), ("Lomography", r"lomo"), ("Cosina", r"cosina"), ("Handevision", r"handevision"),
          ("Thypoch", r"thypoch"), ("Brightin Star", r"brightin"), ("AstrHori", r"astrhori"), ("Pergear", r"pergear"),
          ("Neewer", r"neewer"), ("Zenit", r"zenit"), ("Light Lens Lab", r"light lens lab|\blll\b"), ("Funleader", r"funleader"),
          ("Mandler", r"mandler"), ("Rollei", r"rollei"), ("Angénieux", r"angenieux|angénieux"), ("Tokyo Kogaku", r"topcon|tokyo kogaku")]
CATBRAND = {"sony": "Sony", "fujifilm": "Fujifilm", "canon-compatible": "Canon", "nikon-compatible": "Nikon",
            "olympus": "Olympus", "panasonic": "Panasonic", "leica": "Leica", "hasselblad": "Hasselblad",
            "sigma-fotocamere-obiettivi-sa": "Sigma", "pentax": "Pentax"}
def brand_of(raw, cat):
    low = raw.lower()
    for b, rx in BRANDS:
        if re.match(r"\s*(?:" + rx + ")", low): return b
    for b, rx in BRANDS:
        if re.search(rx, low): return b
    if re.match(r"\s*(?:xf|xc|gf)\s?\d", low): return "Fujifilm"
    if re.match(r"\s*(?:fe|e)\s?\d", low): return "Sony"
    if re.match(r"\s*(?:ef|rf|ef-s|rf-s)\s?\d", low): return "Canon"
    if re.match(r"\s*(?:af-s|af|ai|z)\s", low) and cat == "nikon-compatible": return "Nikon"
    if re.match(r"\s*(?:m\.|ed )", low) and cat == "olympus": return "Olympus"
    return CATBRAND.get(cat, "Altro")

NUM = r"(\d+(?:\.\d+)?)"
def focal_ap(raw):
    s = raw.replace(",", ".")
    s = re.sub(r"(\d)\s*-\s*(\d)", r"\1-\2", s)
    s = re.sub(r"\b[fF]\.\s*(?=\d)", "f/", s)
    m = re.search(NUM + r"(?:-" + NUM + r")?\s*mm", s, re.I) or \
        re.search(r"\b" + NUM + r"(?:-" + NUM + r")?\s*(?=f\s*/|f\d|[tT]\s*/?\s*\d)", s, re.I)
    if not m: return None
    f1 = float(m.group(1)); f2 = float(m.group(2)) if m.group(2) else f1
    after = s[m.end():]
    t = False
    a = re.search(r"(?:\bf\s*/\s*|\bf(?=\d)|1:\s*|(?<=\s)f\s+)" + NUM + r"(?:\s*-\s*" + NUM + r")?", after, re.I) or \
        re.search(r"(?:\bf\s*/\s*|1:\s*)" + NUM + r"(?:\s*-\s*" + NUM + r")?", s, re.I)
    if not a:
        a = re.search(r"\b[tT]\s*/?\s*" + NUM + r"(?:\s*-\s*" + NUM + r")?", after); t = bool(a)
    if not a and re.search(r"mm", s[m.start():m.end()]):
        a = re.match(r"\s+(\d(?:\.\d+)?)(?:-(\d(?:\.\d+)?))?\b(?!\s*x)", after)
    if not a: return None
    a1 = float(a.group(1)); a2 = float(a.group(2)) if a.group(2) else a1
    if not (0.7 <= a1 <= 45 and a1 <= a2 <= 64 and 1 <= f1 <= 2000 and f1 <= f2 <= 2400): return None
    return f1, f2, a1, a2, t

# Obiettivi progettati per APS-C anche se il nome non lo dice esplicitamente (heuristica, attacchi E / Z / RF / L / X)
APSC_HINT = re.compile(r"\bDC\b|\bDi ?II\b|\bDi ?III-A\b|\bDT\b|\bDX\b|APS-?C|\bEF-S\b|\bRF-S\b|\bEF-M\b|touit|sniper|"
    r"\bS35\b|(?:9|15|25|35|56)mm f/(?:1\.7|2\.8) air|zero-d 9mm|9mm f/2\.8 zero-d|cookie|atx-m (?:23|33|56)mm|"
    r"viltrox (?:af )?(?:13|23|27|33|56|75)mm f/1\.[24]|nokton (?:z d )?(?:17\.5|23|33)mm|nokton 35mm f/1\.2 x|ultron 27mm|"
    r"samyang (?:af )?12mm f/2\b|\bCS\b|"
    r"7 ?artisans? (?:\w+ )?(?:4|7\.5|10|12|18|25|55|60)mm|7 ?artisans? 35mm f/(?:1\.2|0\.95)|"
    r"tt ?artisan (?:af |aps-c )?(?:7\.5|10|17|23|25|27)mm|tt ?artisan (?:af )?(?:35|56)mm f/1\.8|tt ?artisan (?:aps-c )?50mm f/1\.2|"
    r"meike (?:mk[- ]?|af )?(?:6-11|6\.5|10|12|23|25|28|33|55)\s?mm|meike (?:35|50)mm f/1\.7|meike 35mm f/(?:0\.95|1\.4)|"
    r"viltrox (?:af )?56mm f/1\.7", re.I)
MIRRORLESS_ONLY = {"Viltrox", "TTArtisan", "7Artisans", "Sirui", "Meike", "AstrHori", "Thypoch", "Brightin Star", "Pergear"}

def mount_of(raw, brand, cat, catm):
    s = " " + raw + " "; has = lambda rx: re.search(rx, s, re.I) is not None
    apsc = APSC_HINT.search(s) is not None
    if cat == "fujifilm":
        if has(r"\bGF\s?\d|\bGF\b|\bGFX\b|\bG[- ]mount\b"): return "Fujifilm G (GFX)", "gfx"
        return "Fujifilm X", "apsc-fuji"
    if cat == "hasselblad":
        if has(r"\bXCD"): return "Hasselblad XCD", "gfx"
        if has(r"\bHCD?\b|\bHCD?\s?\d|\bHTS\b"): return "Hasselblad H", "h6d"
        return "Hasselblad V (6×6)", "6x6"
    if cat == "olympus":
        if has(r"m\.\s?zuiko|micro|\bm4/3|\bmft\b") or not has(r"zuiko digital|four thirds|4/3"): return "Micro 4/3", "m43"
        return "Quattro Terzi", "m43"
    if cat == "panasonic":
        if has(r"lumix s\b|\bS[- ]?PRO\b|\bS[- ]R\d|\bS[- ]E\d|\bS[- ]X\d|\bS[- ]S\d|lumix s \d|\bL[- ]?mount\b|\bDG DN\b(?!.*\bC\b.*m4/3)") and not has(r"\bDC\b"):
            return "L-Mount", "ff"
        return "Micro 4/3", "m43"
    if cat == "sony":
        if has(r"\bA[- ]?mount\b|\bDT\b|\bSAL\b|minolta|\bHSM\b|\bUSD\b|\bSSM\b"):
            return ("Sony A (APS-C)", "apsc-fuji") if apsc else ("Sony A", "ff")
        if has(r"\bFE\b|\bFE\s?\d|\bGM\b|G Master"): return "Sony FE", "ff"
        if apsc or (brand == "Sony" and has(r"\bE\s?\d|\bE\b|PZ")): return "Sony E (APS-C)", "apsc-fuji"
        return "Sony FE", "ff"
    if cat == "canon-compatible":
        if has(r"\bEF-M\b|\bEF-M\d"): return "Canon EF-M", "apsc-canon"
        if has(r"\bRF-S\b|\bRF-S\d"): return "Canon RF-S", "apsc-canon"
        if has(r"\bEF-S\b|\bEF-S\d"): return "Canon EF-S", "apsc-canon"
        rf = has(r"\bRF\b|\bRF\s?\d|\bRF[- ]mount|\bDi ?III\b|\bDG DN\b|\bDC DN\b|\bVXD\b|\bRXD\b")
        if apsc: return ("Canon RF-S", "apsc-canon") if rf else ("Canon EF-S", "apsc-canon")
        return ("Canon RF", "ff") if rf else ("Canon EF", "ff")
    if cat == "nikon-compatible":
        z = has(r"\bZ\b|\bZ\s?\d|nikkor z|\bZ[- ]mount|\bDi ?III\b|\bDG DN\b|\bDC DN\b|\bVXD\b|\bRXD\b|nokton (?:z d )?(?:23|35mm f/1\.2)|zero-d 9mm|9mm f/2\.8 zero-d") \
            or (brand in MIRRORLESS_ONLY and not has(r"\bF[- ]?mount|nikon f\b"))
        if z: return ("Nikon Z (DX)", "apsc-fuji") if apsc else ("Nikon Z", "ff")
        return ("Nikon F (DX)", "apsc-fuji") if apsc else ("Nikon F", "ff")
    if cat == "leica":
        if has(r"\bTL\d?\b|\bT\b(?!\*)|\bCL\b") or (apsc and has(r"\bDC\b")): return "L-Mount (APS-C)", "apsc-fuji"
        if has(r"\bSL\d?\b|-SL\b|\bL[- ]?mount\b|\bDG DN\b|lumix s\b"): return "L-Mount", "ff"
        if has(r"\bR\b|\bR\d|\bR-mount|-R\b"): return "Leica R", "ff"
        if has(r"\bS\b|-S\b|\bS\d\b"): return "Leica S", "gfx"
        return "Leica M", "ff"
    if cat == "pentax":
        if has(r"\b645\b"): return "Pentax 645", "gfx"
        if has(r"\bQ\b|\b0\d\b"): return None, None
        if has(r"\bDA\b|\bDA\*|\bDA\d") or apsc: return "Pentax K (APS-C)", "apsc-fuji"
        return "Pentax K", "ff"
    if "sigma" in cat or "sigma" in (catm or "").lower():
        return ("Sigma SA (APS-C)", "apsc-fuji") if apsc else ("Sigma SA", "ff")
    return None, None

def parse(items):
    out, skipped, unparsed = [], [], []
    for it in items:
        raw = re.sub(r"\s+", " ", it["raw"]).strip()
        if HARD_SKIP.search(raw): skipped.append(raw); continue
        fa = focal_ap(raw)
        if not fa:
            (skipped if CONV.search(raw) else unparsed).append(raw); continue
        brand = brand_of(raw, it["cat"])
        mount, fmt = mount_of(raw, brand, it["cat"], it.get("cat_mount", ""))
        if not mount: unparsed.append(raw); continue
        f1, f2, a1, a2, t = fa
        d = {"b": brand, "n": raw, "f1": f1, "f2": f2, "a1": a1, "a2": a2, "m": mount, "fmt": fmt,
             "u": it["url"].replace(BASE, ""), "c": "usato", "p": it.get("price", "")}
        if t: d["t"] = 1
        src = (it.get("img_url") or "").strip()
        if src:
            d["img"] = "lens-img/" + img_key(src) + ".webp"
        out.append(d)
    return out, skipped, unparsed



# Miniature: scarico ritardato e ridimensionato (~400 px WebP) dopo lo scrape, senza bloccare lenses.json.
# Stessa origine /obiettivi/lens-img/ (http.server le serve già come file statici). CSP: img-src 'self' data:.
IMG_MAX_SIDE = 400
IMG_CACHE_CAP = 400 * 1024 * 1024  # 400 MB di miniature sul disco del sito
class ImgBank:
    def __init__(self, dest_dir, src_dir, delay=DELAY, ua=UA):
        self.dest, self.src_dir, self.delay, self.ua = dest_dir, src_dir, delay, ua
        os.makedirs(dest_dir, exist_ok=True)
        os.makedirs(src_dir, exist_ok=True)
        self._th = None
    def start(self, items, lenses=None):
        jobs = []
        for it in items or []:
            src = (it.get("img_url") or "").strip()
            if not is_photo_url(src): continue
            jobs.append((src, os.path.join(self.dest, img_key(src) + ".webp")))
        # dedup
        seen, uniq = set(), []
        for src, dest in jobs:
            if src in seen: continue
            seen.add(src); uniq.append((src, dest))
        if not uniq: return
        if self._th and self._th.is_alive(): return
        self._th = threading.Thread(target=self._run, args=(uniq,), name="lens-img", daemon=True)
        self._th.start()
        LOG("cache miniature avviata:", len(uniq), "immagini")
    def wait(self, timeout=None):
        """Attende la fine del giro foto (necessario per --once, altrimenti il thread daemon muore all'uscita)."""
        if self._th is not None:
            self._th.join(timeout)
    def _run(self, jobs):
        try:
            from PIL import Image
        except ImportError:
            LOG("Pillow non disponibile: non genero le miniature WebP")
            return
        import io, urllib.request
        done = 0
        for src, dest in jobs:
            try:
                if os.path.isfile(dest) and os.path.getsize(dest) > 0:
                    done += 1; continue
                req = urllib.request.Request(src, headers={"User-Agent": self.ua})
                with urllib.request.urlopen(req, timeout=30) as r:
                    raw = r.read()
                    ctype = (r.headers.get_content_type() or "")
                if len(raw) < 32: time.sleep(self.delay); continue
                im = Image.open(io.BytesIO(raw))
                im = im.convert("RGB") if im.mode not in ("RGB",) else im
                w, h = im.size
                if max(w, h) > IMG_MAX_SIDE:
                    if w >= h: im = im.resize((IMG_MAX_SIDE, max(1, int(h * IMG_MAX_SIDE / w))), Image.LANCZOS)
                    else: im = im.resize((max(1, int(w * IMG_MAX_SIDE / h)), IMG_MAX_SIDE), Image.LANCZOS)
                tmp = dest + ".tmp"
                im.save(tmp, "WEBP", quality=80, method=4)
                os.replace(tmp, dest)
                done += 1
                self._trim()
            except Exception as e:
                LOG("miniatura non scaricata:", src, e)
            time.sleep(self.delay)
        LOG("cache miniature: %d/%d pronte in %s" % (done, len(jobs), self.dest))
    def prune(self, keep_names):
        """Rimuove miniature di obiettivi spariti dal catalogo. keep_names = set di file .webp da tenere."""
        if keep_names is None: return 0
        removed = 0
        try:
            for n in os.listdir(self.dest):
                if not n.endswith(".webp"): continue
                if n not in keep_names:
                    try:
                        os.remove(os.path.join(self.dest, n)); removed += 1
                    except OSError: pass
        except OSError: pass
        if removed: LOG("miniature rimosse (obiettivi spariti):", removed)
        return removed
    def _trim(self):
        try:
            files = []
            for n in os.listdir(self.dest):
                if not n.endswith(".webp"): continue
                fp = os.path.join(self.dest, n)
                try: files.append((os.path.getmtime(fp), os.path.getsize(fp), fp))
                except OSError: pass
            total = sum(s for _, s, _ in files)
            if total <= IMG_CACHE_CAP: return
            files.sort()  # oldest first
            for _, s, fp in files:
                if total <= IMG_CACHE_CAP: break
                try: os.remove(fp); total -= s
                except OSError: pass
        except Exception:
            pass


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")

def build_catalogue(scraper):
    """scrape + interpretazione + deduplica -> dict pronto per lenses.json"""
    items = scraper.scrape()
    lenses, skipped, unparsed = parse(items)
    seen, ded = set(), []
    for l in lenses:  # stesso nome + stesso attacco = un solo obiettivo
        k = (re.sub(r"[^a-z0-9.]", "", l["n"].lower()), l["m"])
        if k not in seen: seen.add(k); ded.append(l)
    ded.sort(key=lambda x: (x["b"], x["f1"], x["f2"], x["n"]))
    data = {"updated_at": now_iso(), "source": BASE + "/catalogo/digitale/", "base": BASE, "count": len(ded),
            "skipped": len(skipped), "unparsed": len(unparsed), "generator": "sensorlens_web_server/" + VERSION, "lenses": ded}
    return data, skipped, unparsed, items

def atomic_write(path, data_bytes):
    d = os.path.dirname(path) or "."
    tmp = os.path.join(d, ".lenses.json.tmp-%d" % os.getpid())
    with open(tmp, "wb") as f:
        f.write(data_bytes); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp, 0o644); os.replace(tmp, path)

def extract_embedded(index_path):
    s = open(index_path, encoding="utf-8").read()
    m = re.search(r"/\*LENSES_START\*/(.*?)/\*LENSES_END\*/", s, re.S)
    if not m: return None
    d = json.loads(m.group(1).replace("<\\/", "</").replace("<\\u0021--", "<!--"))
    return d if d and d.get("lenses") else None

class LensUpdater:
    def __init__(self, lenses_path, cache_dir, ttl=TTL, refresh=True):
        self.path, self.cache_dir, self.ttl, self.refresh_on = lenses_path, cache_dir, ttl, refresh
        os.makedirs(cache_dir, exist_ok=True)
        self.lockfile, self.statusfile = os.path.join(cache_dir, "lenses.lock"), os.path.join(cache_dir, "lenses-status.json")
        self.html_cache = os.path.join(cache_dir, "rce-html")
        self.mx = threading.Lock(); self.worker = None; self.prog = {}; self._mem = (None, None, None)
        for t in glob.glob(os.path.join(os.path.dirname(lenses_path), ".lenses.json.tmp-*")):
            try: os.remove(t)
            except OSError: pass
        if not os.path.exists(lenses_path):
            idx = os.path.join(os.path.dirname(lenses_path), "index.html")
            d = extract_embedded(idx) if os.path.exists(idx) else None
            if d:
                atomic_write(lenses_path, json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode())
                self.status_write(seeded=True)    # dati incorporati: considerati scaduti -> il primo GET aggiorna
                LOG("lenses.json creato dal catalogo di index.html:", d.get("count"), "obiettivi del", d.get("updated_at"))
    # ---- stato
    def status_read(self):
        try: return json.load(open(self.statusfile))
        except Exception: return {}
    def status_write(self, **kw):
        st = self.status_read(); st.update(kw)
        tmp = self.statusfile + ".tmp"; json.dump(st, open(tmp, "w"), ensure_ascii=False, indent=1); os.replace(tmp, self.statusfile)
    def age(self):
        if self.status_read().get("seeded"): return float("inf")
        try: return time.time() - os.path.getmtime(self.path)
        except OSError: return float("inf")
    def file(self):
        """(bytes, etag, mtime, meta) del lenses.json attuale, letto di nuovo solo se cambia"""
        try: st = os.stat(self.path)
        except OSError: return None
        key = (st.st_mtime_ns, st.st_size, st.st_ino)
        if self._mem[0] != key:
            b = open(self.path, "rb").read()
            head = b[:600].decode("utf-8", "ignore")
            m = re.search(r'"updated_at"\s*:\s*"([^"]+)"', head); c = re.search(r'"count"\s*:\s*(\d+)', head)
            self._mem = (key, b, {"etag": '"' + hashlib.sha256(b).hexdigest()[:24] + '"', "mtime": st.st_mtime,
                                  "updated_at": m.group(1) if m else None, "count": int(c.group(1)) if c else None})
        return self._mem[1], self._mem[2]
    def busy(self):
        if self.worker and self.worker.is_alive(): return True
        try:
            fd = os.open(self.lockfile, os.O_RDWR | os.O_CREAT, 0o644)
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(fd, fcntl.LOCK_UN); return False
            except OSError: return True
            finally: os.close(fd)
        except OSError: return False
    def state(self):
        if self.busy(): return "updating"
        st = self.status_read()
        if st.get("state") == "error" and time.time() - st.get("last_fail_ts", 0) < FAIL_BACKOFF: return "error"
        # on-visit: "stale" (e quindi avvio automatico) solo oltre 36 h; il timer giornaliero è la via principale
        return "fresh" if self.age() < ONVISIT_AGE else "stale"
    def info(self):
        f = self.file(); st = self.status_read(); s = self.state()
        m = f[1] if f else {}
        d = {"status": s, "updated_at": m.get("updated_at"), "count": m.get("count"), "ttl": self.ttl,
             "age_s": None if not f or self.age() == float("inf") else int(self.age()), "last_success_at": st.get("last_success_at"),
             "last_error": st.get("last_error"), "last_fail_at": st.get("last_fail_at")}
        if s == "updating": d.update(started_at=st.get("started_at"), progress=self.prog or st.get("progress"))
        if s == "error": d["retry_after_s"] = max(0, int(FAIL_BACKOFF - (time.time() - st.get("last_fail_ts", 0))))
        return d
    # ---- avvio aggiornamento (non blocca mai)
    def maybe_refresh(self, force=False, background=True, min_age=MANUAL_MIN):
        if not self.refresh_on: return "fresh" if self.age() < self.ttl else "stale"
        with self.mx:
            s = self.state()
            if s in ("updating", "error"): return s
            if s == "fresh" and not (force and self.age() >= min_age): return "fresh"
            fd = os.open(self.lockfile, os.O_RDWR | os.O_CREAT, 0o644)
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError: os.close(fd); return "updating"
            self.prog = {"pages": 0, "items": 0, "requests": 0}
            self.status_write(state="updating", started_at=now_iso(), progress=self.prog)
            if not background: self._run(fd); return self.state()
            self.worker = threading.Thread(target=self._run, args=(fd,), name="rce-scrape", daemon=True); self.worker.start()
            return "updating"
    def _run(self, fd):
        t0 = time.time()
        try:
            def progress(**k):
                self.prog = k
                if k["pages"] % 10 == 0: self.status_write(progress=k)
            # pagine HTML riusate solo se scaricate dopo l'ultimo aggiornamento riuscito (= ripresa di un tentativo interrotto)
            sc = RCEScraper(self.html_cache, max_age=max(60, self.ttl - 60), progress=progress,
                            fresh_after=self.status_read().get("last_success_ts", 0))
            LOG("aggiornamento catalogo RCE avviato")
            if not sc.robots_ok(): raise ScrapeError("robots.txt non permette il catalogo")
            data, skipped, unparsed, items = build_catalogue(sc)
            old = (self.file() or (None, {}))[1].get("count") or 0
            if data["count"] < max(MIN_COUNT, int(old * MIN_RATIO)):
                raise ScrapeError(f"solo {data['count']} obiettivi (prima {old}): risposta incompleta, tengo il vecchio elenco")
            atomic_write(self.path, json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode())
            self.status_write(state="ok", seeded=False, last_success_at=data["updated_at"], last_success_ts=time.time(), last_error=None,
                              count=data["count"], requests=sc.nreq, pages=sc.pages, seconds=round(time.time() - t0, 1), progress=None)
            LOG(f"catalogo aggiornato: {data['count']} obiettivi, {sc.nreq} richieste, {time.time()-t0:.0f} s")
            try:
                dest = os.path.join(os.path.dirname(self.path), "lens-img")
                srcd = os.path.join(self.cache_dir, "lens-img-src")
                bank = ImgBank(dest, srcd, delay=DELAY)
                bank.start(items, data.get("lenses"))
                keep = set()
                for L in (data.get("lenses") or []):
                    im = L.get("img") or ""
                    if im.endswith(".webp"): keep.add(os.path.basename(im))
                bank.prune(keep)
                # --once e il timer devono aspettare, altrimenti il processo esce e le foto restano incomplete.
                bank.wait()
                n_img = sum(1 for L in (data.get("lenses") or []) if isinstance(L, dict) and L.get("img"))
                n_files = 0
                try: n_files = len([n for n in os.listdir(dest) if n.endswith(".webp")])
                except OSError: pass
                msg = f"foto: {n_img} obiettivi con campo img su {data.get('count')} totali; {n_files} file in lens-img/"
                LOG(msg)
                print(msg, flush=True)
                try:
                    from sensorlens_update import after_catalog  # optional sidecar
                    after_catalog(self, data)
                except ImportError:
                    # stato foto + match: scritti dal wrapper CLI se presente
                    st_path = os.path.join(os.path.dirname(self.path), "update-status.json")
                    try:
                        photos_at = __import__("datetime").datetime.now().astimezone().isoformat(timespec="seconds")
                        st = {}
                        if os.path.isfile(st_path):
                            try: st = json.load(open(st_path))
                            except Exception: st = {}
                        st["catalog"] = {"updated_at": data.get("updated_at"), "count": data.get("count"), "state": "ok"}
                        st["photos"] = {"updated_at": photos_at, "count": len(keep), "state": "ok"}
                        st["last_run"] = {"at": photos_at, "ok": True, "error": None}
                        tmp = st_path + ".tmp"
                        json.dump(st, open(tmp, "w"), ensure_ascii=False, indent=1); os.replace(tmp, st_path)
                    except Exception as se:
                        LOG("stato aggiornamento:", se)
            except Exception as ie:
                LOG("avvio cache miniature:", ie)
        except Exception as e:
            msg = str(e) if isinstance(e, ScrapeError) else f"{e.__class__.__name__}: {e}"
            self.status_write(state="error", last_error=msg, last_fail_at=now_iso(), last_fail_ts=time.time(), progress=None)
            LOG("aggiornamento NON riuscito, resta il vecchio lenses.json:", msg)
        finally:
            try: fcntl.flock(fd, fcntl.LOCK_UN)
            finally: os.close(fd)

class Handler(SimpleHTTPRequestHandler):
    updater = None; prefix = "/obiettivi/"
    def _route(self):
        p = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(p.path)
        if path == self.prefix + "lenses.json": return "lenses", p.query
        if path in (self.prefix + "update-lenses", self.prefix + "update-lenses/"): return "update", p.query
        if os.path.basename(path).startswith(".lenses.json.tmp"): return "hidden", p.query
        return None, p.query
    def do_GET(self):
        r, q = self._route()
        if r == "lenses": return self.lenses(True)
        if r == "update": return self.update(force="status" not in urllib.parse.parse_qs(q))
        if r == "hidden": return self.send_error(HTTPStatus.NOT_FOUND, "File not found")
        return super().do_GET()
    def do_HEAD(self):
        r, q = self._route()
        if r == "lenses": return self.lenses(False)
        if r == "hidden": return self.send_error(HTTPStatus.NOT_FOUND, "File not found")
        return super().do_HEAD()
    def do_POST(self):
        r, q = self._route()
        if r == "update":
            n = int(self.headers.get("Content-Length") or 0)
            if 0 < n <= 65536: self.rfile.read(n)
            return self.update(force=True)
        self.send_error(HTTPStatus.NOT_IMPLEMENTED, "Unsupported method (%r)" % self.command)
    def lenses(self, body):
        U = self.updater
        try: state = U.maybe_refresh()
        except Exception as e: LOG("errore avvio aggiornamento:", e); state = "error"
        f = U.file()
        if not f: return self.send_error(HTTPStatus.NOT_FOUND, "File not found")
        b, m = f
        if state == "stale": state = "fresh" if not U.refresh_on else state
        hdr = {"Cache-Control": "no-cache", "ETag": m["etag"], "Last-Modified": email.utils.formatdate(m["mtime"], usegmt=True),
               "X-Lenses-State": state, "X-Lenses-Updated-At": m["updated_at"] or "", "X-Lenses-TTL": str(ONVISIT_AGE)}
        inm = self.headers.get("If-None-Match")
        if inm and m["etag"] in [x.strip() for x in inm.split(",")]:
            self.send_response(HTTPStatus.NOT_MODIFIED)
            for k, v in hdr.items(): self.send_header(k, v)
            return self.end_headers()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b)))
        for k, v in hdr.items(): self.send_header(k, v)
        self.end_headers()
        if body: self.wfile.write(b)
    def update(self, force):
        U = self.updater
        try: U.maybe_refresh(force=force) if force else None
        except Exception as e: LOG("errore avvio aggiornamento:", e)
        d = U.info(); b = json.dumps(d, ensure_ascii=False).encode()
        self.send_response(HTTPStatus.ACCEPTED if d["status"] == "updating" else HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

def main(argv=None):
    ap = argparse.ArgumentParser(description="http.server + aggiornamento catalogo obiettivi RCE (vedi intestazione del file)")
    ap.add_argument("port", nargs="?", type=int, default=8000)
    ap.add_argument("-b", "--bind", default="127.0.0.1", metavar="ADDRESS", help="indirizzo (default 127.0.0.1)")
    ap.add_argument("-d", "--directory", default=os.getcwd())
    ap.add_argument("-p", "--protocol", default="HTTP/1.0")
    ap.add_argument("--lenses-dir", default="obiettivi", help="sottocartella con index.html e lenses.json (default obiettivi)")
    ap.add_argument("--ttl", type=int, default=TTL, help="secondi di validità del catalogo (default 3600 = 1 ora)")
    ap.add_argument("--cache-dir", default=None, help="cache locale (default: $SENSORLENS_CACHE o ~/.cache/sensorlens)")
    ap.add_argument("--no-refresh", action="store_true", help="serve lenses.json senza mai aggiornarlo")
    ap.add_argument("--once", action="store_true", help="aggiorna ora (se scaduto) ed esce")
    ap.add_argument("--force", action="store_true", help="con --once: aggiorna anche se non scaduto")
    ap.add_argument("--status", action="store_true", help="stampa lo stato in JSON ed esce")
    ap.add_argument("--sources", action="store_true",
                    help="giro settimanale fonti potere risolvente (pending; niente valori nuovi non verificati)")
    a = ap.parse_args(argv)
    if not a.cache_dir:
        a.cache_dir = default_cache_dir()
    root = os.path.abspath(a.directory); sub = a.lenses_dir.strip("/")
    U = LensUpdater(os.path.join(root, sub, "lenses.json"), a.cache_dir, a.ttl, refresh=not a.no_refresh)
    if a.status: print(json.dumps(U.info(), ensure_ascii=False, indent=1)); return 0
    if a.sources:
        from pathlib import Path as _P
        import runpy as _runpy
        up = _P(__file__).resolve().parent / "sensorlens_update.py"
        cands = [up, _P(__file__).resolve().parent / "updater" / "sensorlens_update.py"]
        for c in cands:
            if c.is_file():
                ns = _runpy.run_path(str(c))
                rc = ns["run_sources"](os.path.dirname(U.path), U.cache_dir)
                return 0 if rc==0 else 1
        LOG("sensorlens_update.py non trovato, --sources non eseguito")
        return 1
    if a.once:
        s = U.maybe_refresh(force=a.force, background=False, min_age=0)
        print(json.dumps(U.info(), ensure_ascii=False, indent=1)); return 0 if s != "error" else 1
    Handler.updater, Handler.prefix, Handler.protocol_version = U, "/" + sub + "/", a.protocol
    ThreadingHTTPServer.daemon_threads = True
    with ThreadingHTTPServer((a.bind, a.port), partial(Handler, directory=root)) as httpd:
        host, port = httpd.socket.getsockname()[:2]
        url_host = f"[{host}]" if ":" in host else host
        print(f"Serving HTTP on {host} port {port} (http://{url_host}:{port}/) ...", flush=True)
        LOG(f"catalogo: {U.path} · TTL {a.ttl} s · cache {a.cache_dir}")
        try: httpd.serve_forever()
        except KeyboardInterrupt: print("\nKeyboard interrupt received, exiting."); return 0

if __name__ == "__main__":
    sys.exit(main())
