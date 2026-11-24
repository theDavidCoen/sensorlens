#!/usr/bin/env python3
"""0.13.0: larger versions of the photos already on the page, for the zoom dialogs. Same Commons files, same authors
and licences as before (checked again here with the imageinfo/extmetadata API, never NC or ND):
- genre photos of "Quanto campo vedi" (CC0): thumbnails asked at 2400 px (Commons may answer with a larger standard size);
- "Depth of field - Mitakon Zhong Yi 50mm" series (CC BY 2.0) and "Dof blocks" (CC BY-SA 4.0): 1920 px wide thumbnails.
The depth-of-field scene uses the raw files of src/v9l/photos/fetch_scene.py (background 2400 px, subject PNG).
Evidence (title, licence, thumbnail URL, sha256 of the download) goes to docs/credits/commons-large/large.json.
Raw downloads go to $SENSORLENS_PHOTO_DIR (default .build/photos/). make_large.py turns them into site/hero/*.webp."""
import hashlib, json, os, re, urllib.parse, urllib.request
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.abspath(os.environ.get("SENSORLENS_PHOTO_DIR") or os.path.join(REPO, ".build", "photos")); os.makedirs(WORK, exist_ok=True)
EV = os.path.join(REPO, "docs", "credits", "commons-large"); os.makedirs(EV, exist_ok=True)
UA = {"User-Agent": "SensorLensBuild/1.0 (one-off licence check and download)"}
GENRES = [("street", "File:2023 Amsterdam poto - Woman are walking the pedestrian crossing over the city road Stadhouderskade in early Spring sunlight; free download photo in high resolutions by Fons Heijnbroek , street photography in The Netherlands, CCO.jpg"),
          ("ritratto", "File:Woman in a headwrap in Quebec City.jpg"), ("paesaggio", "File:Marmolada, Italy.jpg"),
          ("animali", "File:Ol Kinyei Lion.jpg"), ("architettura", "File:Price Building illuminated at night in Quebec City.jpg")]
SERIES = [("0.95", "24814728575"), ("1.4", "24447070339"), ("2.0", "24519184650"), ("2.8", "24696841782"),
          ("4.0", "24788420546"), ("5.6", "24814675335"), ("8.0", "24814918445"), ("16", "24447003579")]
BLOCKS = [("1.4", "File:Dof blocks f1 4.jpg"), ("4.0", "File:Dof blocks f4 0.jpg"), ("22", "File:Dof blocks f22.jpg")]
# Templates on the Commons page that the licence field does not show (checked by hand on the file page).
RIGHTS = {"g-ritratto": {"personality_template": True, "consent": "full",
                         "consent_note": "Commons page carries {{Personality rights}} and {{Consent|full}}: the identifiable person consented to the photo and its publication; publishing does not waive personality rights."}}
JOBS = ([("g-" + k, t, 2400, "CC0") for k, t in GENRES]
        + [("m-f" + ap, f"File:Depth of field - Mitakon Zhong Yi 50mm @{ap} ({fid}).jpg", 1920, "CC BY 2.0") for ap, fid in SERIES]
        + [("b-f" + ap, t, 1920, "CC BY-SA 4.0") for ap, t in BLOCKS])
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
out = []
for key, title, width, lic in JOBS:
    q = urllib.parse.urlencode({"action": "query", "prop": "imageinfo", "iiprop": "url|size|sha1|extmetadata",
                                "iiurlwidth": str(width), "format": "json", "titles": title})
    p = next(iter(json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))["query"]["pages"].values()))
    ii = p["imageinfo"][0]; m = ii["extmetadata"]
    L = m["LicenseShortName"]["value"]
    assert L == lic or (lic == "CC0" and L in ("CC0", "CC0 1.0")), (title, L)
    assert "NC" not in L and "ND" not in L
    raw = os.path.join(WORK, f"large-{key}.jpg")
    if not os.path.exists(raw):
        open(raw, "wb").write(get(ii["thumburl"]))
    out.append({"key": key, "title": p["title"], "page": ii["descriptionurl"], "license": L,
                "license_url": m.get("LicenseUrl", {}).get("value", ""), "author": re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip(),
                "orig_size": [ii["width"], ii["height"]], "orig_sha1": ii["sha1"], "thumb_width": ii["thumbwidth"], "thumb_height": ii["thumbheight"],
                "thumb_url": ii["thumburl"].split("?")[0], "download_size": list(Image.open(raw).size), "download_sha256": hashlib.sha256(open(raw, "rb").read()).hexdigest(), **RIGHTS.get(key, {})})
    print(key, L, ii["thumbwidth"], ii["thumbheight"])
json.dump(out, open(os.path.join(EV, "large.json"), "w"), ensure_ascii=False, indent=1)
print(len(out))
