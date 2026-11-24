#!/usr/bin/env python3
"""Depth-of-field scene: fetches the licence data of the two Wikimedia Commons photos with the imageinfo/extmetadata
API (CC0, CC BY or CC BY-SA, never NC or ND), plus wikitext and categories (no "review needed" category), and saves
the answers in docs/credits/commons/ (scene-bg.json, scene-subject.json, scene.json). Raw downloads go to
$SENSORLENS_PHOTO_DIR. The subject (since v9l.1) is a person seen from behind, face not visible: "Blond woman from
behind" (PNG already cut out by its author), checked against the sha1 published by Commons."""
import json, os, re, urllib.request, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.abspath(os.environ.get("SENSORLENS_PHOTO_DIR") or os.path.join(REPO, ".build", "photos")); os.makedirs(WORK, exist_ok=True)
EV = os.path.join(REPO, "docs", "credits", "commons")
RAW = WORK
UA = {"User-Agent": "SensorLensBuild/1.0 (one-off licence check and download)"}
F = {"scene-bg": "File:Promenade des Premiers Ministres, Tree-lined promenade, Quebec City 01.jpg",
     "scene-subject": "File:Blond woman from behind.png"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
out = {}
for k, t in F.items():
    q = dict(action="query", titles=t, prop="imageinfo|revisions|categories", iiprop="url|size|sha1|extmetadata", rvprop="content", rvslots="main", cllimit=500, format="json")
    if k == "scene-bg": q["iiurlwidth"] = 2400
    j = json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)))
    p = next(iter(j["query"]["pages"].values())); ii = p["imageinfo"][0]; em = ii["extmetadata"]
    wt = p["revisions"][0]["slots"]["main"]["*"]; cats = [c["title"] for c in p.get("categories", [])]
    assert not any(re.search(r"review|unsplash|flickr review needed", c, re.I) for c in cats), cats
    L = em["LicenseShortName"]["value"]; assert L in ("CC0", "CC BY 2.0", "CC BY 4.0", "CC BY-SA 4.0"), L
    rec = {"title": p["title"], "imageinfo": ii, "categories": cats, "wikitext": wt}
    json.dump(rec, open(os.path.join(EV, k + ".json"), "w"), ensure_ascii=False, indent=1)
    raw = os.path.join(RAW, f"raw-{k}." + ("png" if k == "scene-subject" else "jpg"))
    if k == "scene-subject":
        import hashlib
        if not (os.path.exists(raw) and hashlib.sha1(open(raw, "rb").read()).hexdigest() == ii["sha1"]):
            b = get(ii["url"]); assert hashlib.sha1(b).hexdigest() == ii["sha1"], "sha1 differs from Commons"
            open(raw, "wb").write(b)
    elif not os.path.exists(raw):
        open(raw, "wb").write(get(ii["thumburl"]))
    art = re.sub("<[^>]+>", "", em.get("Artist", {}).get("value", "")).strip()
    out[k] = {"title": p["title"], "page": ii["descriptionurl"], "license": L, "license_url": em.get("LicenseUrl", {}).get("value", ""),
              "author": art, "credit": re.sub("<[^>]+>", "", em.get("Credit", {}).get("value", "")).strip(), "size": [ii["width"], ii["height"]],
              "categories": cats,
              # true when the Commons page carries the {{Personality rights}} template; it is not a model release
              "personality_template": bool(re.search(r"\{\{\s*personality", wt, re.I))}
    print(k, json.dumps(out[k], ensure_ascii=False))
out["scene-subject"]["identifiable"] = False
out["scene-subject"]["identifiable_note"] = "persona ripresa di spalle: viso non visibile, nessun tratto che la identifichi"
json.dump(out, open(os.path.join(EV, "scene.json"), "w"), ensure_ascii=False, indent=1)
