#!/usr/bin/env python3
"""Depth-of-field scene: downloads the two Wikimedia Commons photos (background and portrait), checks the licence
with the imageinfo/extmetadata API (CC0, public domain or CC BY, never NC or ND) and saves the API answers in
docs/credits/commons/ (scene-bg.json, scene-subject.json, scene.json). Raw downloads go to $SENSORLENS_PHOTO_DIR."""
import json, os, re, urllib.request, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.abspath(os.environ.get("SENSORLENS_PHOTO_DIR") or os.path.join(REPO, ".build", "photos")); os.makedirs(WORK, exist_ok=True)
EV = os.path.join(REPO, "docs", "credits", "commons")
RAW = WORK
UA = {"User-Agent": "SensorLensBuild/1.0 (one-off licence check and download)"}
F = {"scene-bg": "File:Promenade des Premiers Ministres, Tree-lined promenade, Quebec City 01.jpg",
     "scene-subject": "File:Man in denim jacket posing (Unsplash).jpg"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
out = {}
for k, t in F.items():
    q = dict(action="query", titles=t, prop="imageinfo|revisions", iiprop="url|size|sha1|extmetadata", iiurlwidth=(3840 if k == "scene-subject" else 2400), rvprop="content", rvslots="main", format="json")
    j = json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)))
    p = next(iter(j["query"]["pages"].values())); ii = p["imageinfo"][0]; em = ii["extmetadata"]
    wt = p["revisions"][0]["slots"]["main"]["*"]
    rec = {"title": p["title"], "imageinfo": ii, "wikitext": wt}
    json.dump(rec, open(os.path.join(EV, k + ".json"), "w"), ensure_ascii=False, indent=1)
    L = em["LicenseShortName"]["value"]; assert L in ("CC0", "Public domain", "CC BY 2.0", "CC BY 4.0"), L
    assert not re.search(r"\b(NC|ND)\b", L)
    open(os.path.join(RAW, f"raw-{k}.jpg"), "wb").write(get(ii["thumburl"]))
    art = re.sub("<[^>]+>", "", em.get("Artist", {}).get("value", "")).strip()
    out[k] = {"title": p["title"], "page": ii["descriptionurl"], "license": L, "license_url": em.get("LicenseUrl", {}).get("value", ""),
              "author": art, "credit": re.sub("<[^>]+>", "", em.get("Credit", {}).get("value", "")).strip(), "size": [ii["width"], ii["height"]],
              "personality": bool(re.search(r"personality", wt, re.I))}
    print(k, json.dumps(out[k], ensure_ascii=False))
json.dump(out, open(os.path.join(EV, "scene.json"), "w"), ensure_ascii=False, indent=1)
