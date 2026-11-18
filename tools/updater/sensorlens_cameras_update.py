#!/usr/bin/env python3
"""
sensorlens_cameras_update.py - catalogo FOTOCAMERE usate RCE Foto per SensorLens (v9j.3).

Gemello dell'aggiornamento obiettivi (sensorlens_web_server.py --once): stessa fonte
(rcefoto.com, pagine di categoria pulite ?pag=N, consentite da robots.txt), stesso
User-Agent, stessa pausa tra richieste, stesso lock (<CACHE_DIR>/lenses.lock:
i due giri non interrogano MAI RCE in parallelo), scrittura atomica e miniature WebP
locali (la pagina non carica nulla da altre origini).

COSA PRODUCE (nella cartella del sito: --site, oppure $SENSORLENS_SITE = <DOCROOT>/<SITE_DIR>):
  fotocamere.json   elenco corpi macchina (mirrorless, reflex, medio formato) con
                    nome, link RCE, prezzo, miniatura locale e, SOLO se presenti nella
                    tabella verificata camera-specs.json, formato del sensore, crop,
                    megapixel effettivi e dimensioni in pixel con fonte ufficiale e data.
                    Modelli senza dati verificati: "st":"nd" (mai indovinati).
  cam-img/*.webp    miniature (lato lungo 400 px), nomi = hash dell'URL della foto.
  update-status.json  aggiunge/aggiorna le sezioni "cameras", "cameras_photos" e
                    "camera_specs" senza toccare le altre (catalog, photos, ...).
In cache (--cache, oppure $SENSORLENS_CACHE, altrimenti ~/.cache/sensorlens; file in <cache>/sensorlens/):
  cameras-pending.json  modelli senza dati verificati, da controllare a mano
                        (fonte ufficiale del produttore), poi da aggiungere a camera-specs.json.
  cameras-state.json    stato dell'ultimo giro (ok/errore, richieste, durata).
  cameras-html/         pagine RCE scaricate (ripresa dopo un'interruzione).

SICUREZZE
  - se RCE non risponde, robots.txt vieta, o l'elenco è implausibile (meno di 60 corpi
    o meno del 60% del precedente) fotocamere.json NON viene toccato (resta l'ultimo buono)
    e lo script esce con codice 1 (il timer chiama OnFailure -> ALERT);
  - al massimo 150 richieste per giro, 1 ogni 1,5 s; ~55 richieste per un giro completo;
  - nessun segreto, nessuna porta, nessun'altra origine oltre a www.rcefoto.com e
    media.rcefoto.com (foto).

USO
  python3 sensorlens_cameras_update.py                 # aggiorna se più vecchio di 20 h
  python3 sensorlens_cameras_update.py --force         # aggiorna comunque
  python3 sensorlens_cameras_update.py --status        # stato in JSON
  python3 sensorlens_cameras_update.py --rebuild       # niente rete: rigenera fotocamere.json
                                                       # dall'ultimo elenco + camera-specs.json
  Opzioni: --site DIR  --cache DIR  --specs FILE  --no-photos  --min-age ORE
REQUISITI: Python >= 3.8, solo libreria standard (Pillow facoltativo per le miniature: se
  manca, l'elenco si aggiorna lo stesso e la pagina mostra un segnaposto).
Variabili solo per i test: RCE_BASE, SENSORLENS_RCE_DELAY.
"""
import argparse, datetime, fcntl, hashlib, html, io, json, os, re, sys, time
import urllib.error, urllib.parse, urllib.request, urllib.robotparser

VERSION = "1.3"
BASE = "https://www.rcefoto.com"
FETCH_BASE = os.environ.get("RCE_BASE", BASE).rstrip("/")
# Stesso User-Agent dell'aggiornamento obiettivi (non deve sembrare un crawler nuovo).
UA = ("Mozilla/5.0 (X11; Linux x86_64) SensorLens-catalog/1.0"
      " (catalogo obiettivi per uso personale; 1 richiesta ogni 1,5 s; al massimo un aggiornamento all'ora)")
DELAY = float(os.environ.get("SENSORLENS_RCE_DELAY", "1.5"))
MAX_REQ = 150
MIN_COUNT, MIN_RATIO = 60, 0.6
MIN_AGE_H = 20
LOCK_WAIT = 45 * 60          # attende fino a 45 minuti che finisca il giro obiettivi
# Sottocategorie con corpi macchina a ottica intercambiabile (le compatte hanno l'ottica fissa).
SUBS = {
    "sony": ["mirrorless-d", "reflex-d"],
    "fujifilm": ["mirrorless-d", "reflex-d", "medio-formato-d"],
    "canon-compatible": ["mirrorless-d", "reflex-d"],
    "nikon-compatible": ["mirrorless-d", "reflex-d"],
    "olympus": ["mirrorless-d", "reflex-d"],
    "panasonic": ["mirrorless-d", "reflex-d"],
    "leica": ["mirrorless-d", "reflex-d"],
    "hasselblad": ["mirrorless-d", "medio-formato-d"],
    "sigma-fotocamere-obiettivi-sa": ["mirrorless-d"],
    "pentax": ["mirrorless-d", "reflex-d"],
    "varie": ["mirrorless-d", "reflex-d"],
}
KIND = {"mirrorless-d": "mirrorless", "reflex-d": "reflex", "medio-formato-d": "medio formato"}
CATBRAND = {"sony": "Sony", "fujifilm": "Fujifilm", "canon-compatible": "Canon", "nikon-compatible": "Nikon",
            "olympus": "Olympus", "panasonic": "Panasonic", "leica": "Leica", "hasselblad": "Hasselblad",
            "sigma-fotocamere-obiettivi-sa": "Sigma", "pentax": "Pentax", "varie": ""}
# Formati del calcolatore (mm). Devono restare uguali all'array F della pagina (id, misure, etichetta).
# v9j.3: aggiunti Super 35, due APS-H e due medi formati Hasselblad H (misure dalle schede ufficiali);
# etichette senza nomi di marca (l'id interno resta quello di prima per compatibilita').
# v9j.4 (0.11.0): no separate 48x36 format. The official H3DII-39 datasheet gives 36.8x49.1 mm, so the
# H3DII-39 joins the H4D-50 in mf49 (49.1 x 36.7); the page migrates a stored "mf48" to "mf49".
FORMATS = {"1in": (13.2, 8.8), "m43": (17.3, 13.0), "apsc-canon": (22.3, 14.9), "apsc-fuji": (23.5, 15.6),
           "s35": (26.2, 13.8), "apsh-129": (27.9, 18.6), "apsh-126": (28.7, 19.1),
           "ff": (36.0, 24.0), "gfx": (43.8, 32.9), "mf49": (49.1, 36.7),
           "h6d": (53.4, 40.0), "6x6": (56.0, 56.0)}
FORMAT_LABELS = {"1in": "1 pollice", "m43": "Micro 4/3", "apsc-canon": "APS-C 1.6x", "apsc-fuji": "APS-C 1.5x",
                 "s35": "Super 35 1.46x", "apsh-129": "APS-H 1.29x", "apsh-126": "APS-H 1.26x",
                 "ff": "Full frame 35 mm", "gfx": "Medio formato 44×33", "mf49": "Medio formato 49×37", "h6d": "Medio formato 53×40", "6x6": "Pellicola 6×6"}
DECL_OK = ("ff", "m43", "apsc-fuji")   # formati che il produttore puo' dichiarare a parole (35 mm, 4/3, APS-C 1,5x)
# FMT_TOL: max difference per side in mm ("a few tenths"); beyond it the sensor gets no format (never rounded
# to a different one). 0.5 admits e.g. the Fujifilm S2 Pro (23.0 x 15.5 mm) into APS-C 1.5x (23.5 x 15.6); the
# 1e-9 in fmt_for() absorbs float error at exactly 0.5. Ties: the closest format (sum of both sides) wins, and
# at equal distance the first one in FORMATS order.
FMT_TOL = 0.5
PUBLIC_ERROR = "aggiornamento non riuscito: resta il catalogo precedente"
IMG_MAX_SIDE = 400
IMG_CACHE_CAP = 100 * 1024 * 1024
LOG = lambda *a: print("[fotocamere]", *a, file=sys.stderr, flush=True)

class ScrapeError(Exception):
    pass

def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")

def atomic_write(path, data):
    d = os.path.dirname(path) or "."
    tmp = os.path.join(d, "." + os.path.basename(path) + ".tmp-%d" % os.getpid())
    with open(tmp, "wb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp, 0o644); os.replace(tmp, path)

def write_json(path, obj, compact=False):
    b = json.dumps(obj, ensure_ascii=False, separators=(",", ":") if compact else None,
                   indent=None if compact else 1).encode("utf-8")
    atomic_write(path, b)

def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

# ------------------------------------------------------------------ RCE
CARD = re.compile(r"<div class=\"sn_items_product\s[^\"]*\"[^>]*data-items='([^']+)'(.*?)vedi tutti", re.S)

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
    for m in re.finditer(r'(?:data-)?srcset="([^"]+)"', body, re.I):
        for part in html.unescape(m.group(1)).split(","):
            u = part.strip().split()[0] if part.strip() else ""
            if is_photo_url(u):
                return u
    m = re.search(r'(?:data-)?src="(https://media\.rcefoto\.com/[^"]+)"', body, re.I)
    u = html.unescape(m.group(1)) if m else ""
    return u if is_photo_url(u) else ""

def parse_page(s):
    out = []
    for m in CARD.finditer(s or ""):
        try:
            d = json.loads(html.unescape(m.group(1)))
        except Exception:
            continue
        body = m.group(2)
        u = re.search(r'href="(https://www\.rcefoto\.com/scheda-prodotto/[^"]+)"', body)
        if not u:
            continue
        pr = re.search(r'fw-bold text-gray-700">\s*([^<]+?)\s*<', body)
        out.append({"raw": html.unescape(d.get("item_name", "")).replace("\\/", "/").strip(),
                    "type": d.get("item_type_iso"), "available": d.get("available"),
                    "price": pr.group(1).strip() if pr else "", "url": u.group(1), "img_url": first_img(body)})
    return out

def img_key(url):
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]

class Scraper:
    def __init__(self, cache, delay=DELAY, max_age=20 * 3600, offline=False):
        self.cache, self.delay, self.max_age, self.offline = cache, delay, max_age, offline
        self.nreq = self.pages = 0
        os.makedirs(cache, exist_ok=True)

    def robots_ok(self):
        if self.offline:
            return True
        req = urllib.request.Request(FETCH_BASE + "/robots.txt", headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                lines = r.read().decode("utf-8", "ignore").splitlines()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                return False
            if e.code >= 500:
                raise ScrapeError(f"RCE non disponibile (HTTP {e.code} su robots.txt)")
            return True
        except Exception as e:
            raise ScrapeError(f"RCE non raggiungibile ({e.__class__.__name__}: {e})")
        self.nreq += 1
        return robots_allows(lines, "/catalogo/digitale/sony-d/mirrorless-d/?pag=1")

    def fetch(self, url):
        key = re.sub(r"[^a-z0-9]+", "_", url.replace(FETCH_BASE, BASE).lower())[-120:] + ".html"
        fn = os.path.join(self.cache, key)
        if os.path.exists(fn) and (self.offline or time.time() - os.path.getmtime(fn) < self.max_age):
            with open(fn, encoding="utf-8", errors="ignore") as f:
                return f.read()
        if self.offline:
            return ""
        if self.nreq >= MAX_REQ:
            raise ScrapeError("limite di richieste raggiunto")
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "it-IT,it"})
        last = None
        for t in range(3):
            time.sleep(self.delay); self.nreq += 1
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    s = r.read().decode("utf-8", "ignore")
                tmp = fn + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(s)
                os.replace(tmp, fn)
                return s
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return ""                      # sottocategoria assente: elenco vuoto
                last = e
            except Exception as e:
                last = e
            LOG("errore", url, last); time.sleep(5 * (t + 1) if self.delay >= 1 else 0.05)
        raise ScrapeError(f"pagina non scaricata: {url} ({last})")

    def scrape(self):
        items, seen = [], set()
        for cat, subs in SUBS.items():
            for sub in subs:
                for p in range(1, 40):
                    s = self.fetch(f"{FETCH_BASE}/catalogo/digitale/{cat}-d/{sub}/?pag={p}")
                    self.pages += 1
                    got = [x for x in parse_page(s) if x["url"] not in seen]
                    if not got:
                        break
                    for x in got:
                        seen.add(x["url"]); x["cat"] = cat; x["sub"] = sub; items.append(x)
        return items

def robots_allows(lines, path):
    """robots.txt con i caratteri jolly (* e $) come li interpreta Google: vince la regola
    più lunga; a parità vince Allow. urllib.robotparser non gestisce i '*' interni."""
    groups, cur, ua_mode = [], None, False
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not ua_mode:
                cur = {"ua": [], "rules": []}; groups.append(cur); ua_mode = True
            cur["ua"].append(v.lower())
        elif k in ("allow", "disallow") and cur is not None:
            ua_mode = False
            if v:
                cur["rules"].append((k == "allow", v))
    mine = [g for g in groups if any(u != "*" and u in UA.lower() for u in g["ua"])] or \
           [g for g in groups if "*" in g["ua"]]
    best = None
    for g in mine:
        for allow, pat in g["rules"]:
            rx = "^" + re.escape(pat).replace(r"\*", ".*").replace(r"\$", "$")
            if re.match(rx, path):
                cand = (len(pat), allow)
                if best is None or cand > best:
                    best = cand
    return True if best is None else best[1]

# ------------------------------------------------------------------ interpretazione
NOT_BODY = re.compile(r"(?i)\b\d+(?:[.,]\d+)?\s?mm\b|\bf/?\s?\d|obiettiv|\blens\b|adattator|adapter|"
                      r"battery|batteria|grip\b|impugnatura|flash|scatola|\bbox\b")
BRANDS = [("OM System", r"\bom[- ]system\b"), ("Olympus", r"olympus"), ("Panasonic", r"panasonic|lumix"),
          ("Fujifilm", r"fuji"), ("Sony", r"\bsony\b"), ("Canon", r"canon"), ("Nikon", r"nikon"),
          ("Leica", r"leica"), ("Hasselblad", r"hasselblad"), ("Sigma", r"sigma"), ("Pentax", r"pentax"),
          ("Pixii", r"pixii"), ("Ricoh", r"ricoh")]

def brand_of(raw, cat):
    for b, rx in BRANDS:
        if re.search(rx, raw, re.I):
            return b
    return CATBRAND.get(cat, "") or "Altro"

def clean_name(raw):
    s = re.sub(r"\s+", " ", raw).strip()
    s = re.sub(r"^(SONY|CANON|NIKON|PENTAX|fujifilm)\b", lambda m: m.group(1).capitalize(), s)
    return s

def rce_slug(url):
    return url.rstrip("/").split("/")[-1]

def fmt_for(sw, sh):
    """Formato del calcolatore che corrisponde alle dimensioni ufficiali del sensore,
    oppure None (nessun formato abbastanza vicino: mai arrotondare a un formato diverso)."""
    if not (sw and sh):
        return None
    w, h = max(sw, sh), min(sw, sh)
    best = None
    for fid, (fw, fh) in FORMATS.items():
        a, b = max(fw, fh), min(fw, fh)
        if abs(w - a) <= FMT_TOL + 1e-9 and abs(h - b) <= FMT_TOL + 1e-9:
            d = abs(w - a) + abs(h - b)
            if best is None or d < best[0]:
                best = (d, fid)
    return best[1] if best else None

TERTIARY_ONLY = ("wikipedia.org",)       # Wikipedia: solo come terza conferma, mai tra le due fonti richieste
def _host(u):
    h = urllib.parse.urlsplit(u).hostname or ""
    return h[4:] if h.startswith("www.") else h
def _mp_agree(a, b):
    """MP concordi «entro l'arrotondamento»: differenza fino a 0,15 MP, oppure uno dei due e' il valore
    intero arrotondato dell'altro (es. 24 e 24,2)."""
    a, b = float(a), float(b)
    if abs(a - b) <= 0.15:
        return True
    for x, y in ((a, b), (b, a)):
        if float(x).is_integer() and round(y) == x:
            return True
    return False
def _src_fmt(x):
    if x.get("sw") and x.get("sh"):
        return fmt_for(x["sw"], x["sh"]) or "fx:%.1fx%.1f" % (max(x["sw"], x["sh"]), min(x["sw"], x["sh"]))
    return x.get("fmt_decl")
def corroborated(sp):
    """Dati NON ufficiali accettati solo se almeno 2 fonti indipendenti e credibili (host diversi, Wikipedia
    esclusa dal conteggio) riportano gli stessi MP (entro l'arrotondamento) e lo stesso formato del sensore.
    Ogni fonte deve avere URL https, riga citata e data di controllo. Altrimenti None (= dati non disponibili)."""
    srcs = sp.get("sources") or []
    if any(not (str(x.get("url", "")).startswith("https://") and x.get("quote") and x.get("checked") and x.get("mp")) for x in srcs):
        return None
    main = [x for x in srcs if not any(t in _host(x["url"]) for t in TERTIARY_ONLY)]
    if len({_host(x["url"]) for x in main}) < 2:
        return None
    fmts = {_src_fmt(x) for x in srcs}
    if len(fmts) != 1 or None in fmts:
        return None
    if not all(_mp_agree(x["mp"], y["mp"]) for x in srcs for y in srcs):
        return None
    if not _mp_agree(sp.get("mp", 0), main[0]["mp"]):
        return None
    out = dict(sp)
    out["src"] = main[0]["url"]
    out["checked"] = max(x["checked"] for x in srcs)
    return out

def norm_name(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def build(items, specs):
    models = (specs or {}).get("models", {})
    by_name = {}
    for k, v in models.items():
        for n in [v.get("name", "")] + v.get("aliases", []):
            if n:
                by_name[norm_name(n)] = k
    cams, skipped, pending, seen = [], [], [], set()
    for it in items:
        raw = clean_name(it["raw"])
        if NOT_BODY.search(raw):
            skipped.append(raw); continue
        slug = rce_slug(it["url"])
        if slug in seen:
            continue
        seen.add(slug)
        c = {"id": slug, "b": brand_of(raw, it["cat"]), "n": raw, "u": it["url"].replace(BASE, ""),
             "k": KIND.get(it.get("sub"), ""), "p": it.get("price", "")}
        if is_photo_url(it.get("img_url")):
            c["img"] = "cam-img/" + img_key(it["img_url"]) + ".webp"
        sp = models.get(slug) or models.get(by_name.get(norm_name(raw), ""), None)
        stype = (sp or {}).get("sourceType", "official")
        if sp and stype == "unofficial-corroborated":
            sp = corroborated(sp)               # regola delle 2 fonti: se non regge, il modello resta senza dati
        elif sp and stype != "official":
            sp = None
        decl = sp.get("fmt_decl") if sp else None      # formato dichiarato a parole (es. «35 mm full frame») senza misure
        if sp and decl not in (None, "other") and decl not in DECL_OK:
            decl = None
        if sp and sp.get("mp") and ((sp.get("sw") and sp.get("sh")) or decl) and sp.get("src") and sp.get("checked"):
            if sp.get("sw") and sp.get("sh"):
                fid = fmt_for(sp["sw"], sp["sh"])
                c.update({"sw": sp["sw"], "sh": sp["sh"]})
            else:
                fid = None if decl == "other" else decl     # «other»: formato dichiarato ma non previsto dal calcolatore
                c["fd"] = sp.get("fmt_text", "")
            c.update({"mp": sp["mp"], "src": sp["src"], "chk": sp["checked"], "sourceType": stype})
            if stype == "unofficial-corroborated":
                c["sources"] = [{"url": x["url"], "quote": x["quote"], "checked": x["checked"]} for x in sp["sources"]]
            if sp.get("px"):
                c["px"] = sp["px"]
            if sp.get("note"):
                c["note"] = sp["note"]
            if fid:
                c["fmt"] = fid; c["st"] = "ok"
            else:
                c["st"] = "fx"                  # dati ufficiali, ma formato non previsto dal calcolatore
                if sp.get("label"):
                    c["sl"] = sp["label"]
        else:
            c["st"] = "nd"                      # nessun dato verificato: niente formato, niente MP
            pending.append({"id": slug, "name": raw, "rce": BASE + c["u"]})
        cams.append(c)
    cams.sort(key=lambda x: (x["b"], x["n"].lower()))
    return cams, skipped, pending

# ------------------------------------------------------------------ miniature
def fetch_photos(items, dest, delay=DELAY):
    try:
        from PIL import Image
    except ImportError:
        LOG("Pillow non disponibile: miniature non generate"); return 0, "no-pillow"
    os.makedirs(dest, exist_ok=True)
    done, err = 0, 0
    seen = set()
    for it in items:
        src = (it.get("img_url") or "").strip()
        if not is_photo_url(src) or src in seen:
            continue
        seen.add(src)
        out = os.path.join(dest, img_key(src) + ".webp")
        if os.path.isfile(out) and os.path.getsize(out) > 0:
            done += 1; continue
        try:
            req = urllib.request.Request(src, headers={"User-Agent": UA})
            raw = None
            for t in range(2):                     # un secondo tentativo per gli errori di rete transitori
                try:
                    with urllib.request.urlopen(req, timeout=30) as r:
                        raw = r.read()
                    break
                except urllib.error.HTTPError:
                    raise
                except Exception:
                    if t:
                        raise
                    time.sleep(max(delay, 0.05) * 3)
            im = Image.open(io.BytesIO(raw))
            im = im.convert("RGB") if im.mode != "RGB" else im
            w, h = im.size
            if max(w, h) > IMG_MAX_SIDE:
                if w >= h:
                    im = im.resize((IMG_MAX_SIDE, max(1, int(h * IMG_MAX_SIDE / w))), Image.LANCZOS)
                else:
                    im = im.resize((max(1, int(w * IMG_MAX_SIDE / h)), IMG_MAX_SIDE), Image.LANCZOS)
            tmp = out + ".tmp"
            im.save(tmp, "WEBP", quality=80, method=4)
            os.replace(tmp, out); done += 1
        except Exception as e:
            err += 1; LOG("miniatura non scaricata:", src, e)
        time.sleep(delay)
    return done, ("ok" if not err else "partial")

def prune_photos(dest, keep):
    removed = 0
    try:
        files = [n for n in os.listdir(dest) if n.endswith(".webp")]
    except OSError:
        return 0
    for n in files:
        if n not in keep:
            try:
                os.remove(os.path.join(dest, n)); removed += 1
            except OSError:
                pass
    return removed

# ------------------------------------------------------------------ stato
def update_status(site, **sections):
    p = os.path.join(site, "update-status.json")
    st = read_json(p, {}) or {}
    for k, v in sections.items():
        if v is None:
            continue
        old = st.get(k) if isinstance(st.get(k), dict) else {}
        old.update(v); st[k] = old
    write_json(p, st)

class Lock:
    def __init__(self, path, wait=LOCK_WAIT):
        self.path, self.wait, self.fd = path, wait, None
    def __enter__(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        t0 = time.time()
        while True:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB); return self
            except OSError:
                if time.time() - t0 > self.wait:
                    os.close(self.fd); self.fd = None
                    raise ScrapeError("lock occupato (giro obiettivi ancora in corso): riprovo al prossimo giro")
                time.sleep(10)
    def __exit__(self, *a):
        if self.fd is not None:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_UN)
            finally:
                os.close(self.fd)

def default_cache():
    """$SENSORLENS_CACHE, altrimenti ~/.cache/sensorlens (come sensorlens_web_server.py)."""
    v = os.environ.get("SENSORLENS_CACHE")
    if v:
        return v
    return os.path.join(os.path.expanduser("~"), ".cache", "sensorlens")

def default_site():
    """Cartella del sito (<DOCROOT>/<SITE_DIR>): $SENSORLENS_SITE, altrimenti --site obbligatorio."""
    return os.environ.get("SENSORLENS_SITE") or None

def run(a):
    site, cache = os.path.abspath(a.site), os.path.abspath(a.cache)
    sub = os.path.join(cache, "sensorlens")
    os.makedirs(sub, exist_ok=True)
    out = os.path.join(site, "fotocamere.json")
    statef = os.path.join(sub, "cameras-state.json")
    itemsf = os.path.join(sub, "cameras-items.json")
    specs = read_json(a.specs)
    if not specs or not isinstance(specs.get("models"), dict):
        raise ScrapeError(f"tabella dati sensore non leggibile: {a.specs}")
    old = read_json(out, {}) or {}
    if a.status:
        print(json.dumps({"file": out, "updated_at": old.get("updated_at"), "count": old.get("count"),
                          "with_data": old.get("with_data"), "state": read_json(statef, {})}, ensure_ascii=False, indent=1))
        return 0
    if not (a.force or a.rebuild) and old.get("updated_at"):
        try:
            age = time.time() - datetime.datetime.fromisoformat(old["updated_at"]).timestamp()
            if age < a.min_age * 3600:
                LOG(f"fotocamere.json ha {age/3600:.1f} h: niente da fare (--force per aggiornare)")
                return 0
        except Exception:
            pass
    t0 = time.time()
    sc = Scraper(os.path.join(sub, "cameras-html"), offline=a.rebuild)
    with Lock(os.path.join(cache, "lenses.lock"), wait=0 if a.rebuild else LOCK_WAIT):
        if a.rebuild:
            items = read_json(itemsf)
            if not items:
                raise ScrapeError("--rebuild: nessun elenco salvato (serve almeno un giro riuscito)")
        else:
            if not sc.robots_ok():
                raise ScrapeError("robots.txt non permette il catalogo")
            items = sc.scrape()
        cams, skipped, pending = build(items, specs)
        oldn = old.get("count") or 0
        if len(cams) < max(MIN_COUNT, int(oldn * MIN_RATIO)):
            raise ScrapeError(f"solo {len(cams)} fotocamere (prima {oldn}): risposta incompleta, tengo il vecchio elenco")
        nok = sum(1 for c in cams if c["st"] == "ok")
        nfx = sum(1 for c in cams if c["st"] == "fx")
        by_type = {"official": sum(1 for c in cams if c.get("sourceType") == "official"),
                   "unofficial-corroborated": sum(1 for c in cams if c.get("sourceType") == "unofficial-corroborated"),
                   "none": sum(1 for c in cams if not c.get("sourceType"))}
        data = {"updated_at": now_iso(), "source": BASE + "/catalogo/digitale/", "base": BASE,
                "count": len(cams), "with_data": nok, "other_format": nfx, "without_data": len(cams) - nok - nfx,
                "by_source_type": by_type, "specs_version": specs.get("version"), "specs_updated_at": specs.get("updated_at"),
                "generator": "sensorlens_cameras_update/" + VERSION, "cameras": cams}
        write_json(out, data, compact=True)
        if not a.rebuild:
            write_json(itemsf, items)
        write_json(os.path.join(sub, "cameras-pending.json"),
                   {"generated_at": data["updated_at"], "count": len(pending),
                    "note": "Modelli senza dati sensore verificati. Aggiungerli a camera-specs.json con una pagina "
                            "ufficiale del produttore (URL + data di controllo) oppure, se non esiste, come "
                            "sourceType unofficial-corroborated con almeno 2 fonti indipendenti concordi.", "models": pending})
        LOG(f"fotocamere.json: {len(cams)} corpi, {nok} con dati verificati, {nfx} formato non previsto, "
            f"{len(cams)-nok-nfx} senza dati; per fonte {by_type}; {sc.nreq} richieste, {time.time()-t0:.0f} s")
        update_status(site,
                      cameras={"updated_at": data["updated_at"], "count": len(cams), "with_data": nok,
                               "other_format": nfx, "without_data": len(cams) - nok - nfx, "state": "ok"},
                      camera_specs={"updated_at": specs.get("updated_at"), "version": specs.get("version"),
                                    "models": len(specs["models"])})
        photo_state = None
        if not a.no_photos and not a.rebuild:
            dest = os.path.join(site, "cam-img")
            n, st = fetch_photos(items, dest)
            keep = {os.path.basename(c["img"]) for c in cams if c.get("img")}
            prune_photos(dest, keep)
            photo_state = {"updated_at": now_iso(), "count": n, "state": st}
            update_status(site, cameras_photos=photo_state)
        write_json(statef, {"state": "ok", "last_success_at": data["updated_at"], "requests": sc.nreq,
                            "pages": sc.pages, "seconds": round(time.time() - t0, 1), "last_error": None,
                            "skipped": skipped[:50]})
    return 0

def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="catalogo fotocamere RCE per SensorLens (vedi intestazione)")
    ap.add_argument("--site", default=default_site(), help="cartella del sito (default: $SENSORLENS_SITE)")
    ap.add_argument("--cache", default=default_cache())
    ap.add_argument("--specs", default=os.path.join(here, "camera-specs.json"))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--rebuild", action="store_true", help="niente rete: rigenera dall'ultimo elenco salvato")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--no-photos", action="store_true")
    ap.add_argument("--min-age", type=float, default=MIN_AGE_H, help="ore (default 20)")
    a = ap.parse_args(argv)
    if not a.site:
        ap.error("cartella del sito non indicata: usare --site o SENSORLENS_SITE")
    try:
        return run(a)
    except ScrapeError as e:
        LOG("aggiornamento NON riuscito, resta il vecchio fotocamere.json:", e)
        try:
            sub = os.path.join(os.path.abspath(a.cache), "sensorlens")
            os.makedirs(sub, exist_ok=True)
            st = read_json(os.path.join(sub, "cameras-state.json"), {}) or {}
            st.update({"state": "error", "last_error": str(e), "last_fail_at": now_iso()})
            write_json(os.path.join(sub, "cameras-state.json"), st)
            # update-status.json is public: generic message only (no server paths); details stay in the cache state.
            update_status(os.path.abspath(a.site), cameras={"state": "error", "last_error": PUBLIC_ERROR, "last_fail_at": now_iso()})
        except Exception as e2:
            LOG("stato non scritto:", e2)
        return 1

if __name__ == "__main__":
    sys.exit(main())
