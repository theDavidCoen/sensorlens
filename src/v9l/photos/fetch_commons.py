#!/usr/bin/env python3
"""Downloads from Wikimedia Commons the series "Depth of field - Mitakon Zhong Yi 50mm @N" (CC BY 2.0, waiam cia,
Flickr review passed) and "Dof blocks f1 4 / f4 0 / f22" (CC BY-SA 4.0, Alex1ruff, own work), checks the licence
with the imageinfo/extmetadata API and saves the API answer and the wikitext as evidence in docs/credits/commons/.
Raw downloads go to $SENSORLENS_PHOTO_DIR (default .build/photos/). The 768 x 512 WebP files in site/hero/ were
resized from these downloads in a one-off step."""
import json, os, re, subprocess, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.abspath(os.environ.get("SENSORLENS_PHOTO_DIR") or os.path.join(REPO, ".build", "photos")); os.makedirs(WORK, exist_ok=True)
EV = os.path.join(REPO, "docs", "credits", "commons")
UA = {"User-Agent": "SensorLensBuild/1.0 (one-off licence check and download)"}
BLOCKS = [("1.4", "File:Dof blocks f1 4.jpg"), ("4.0", "File:Dof blocks f4 0.jpg"), ("22", "File:Dof blocks f22.jpg")]
SERIES = [("0.95", "24814728575"), ("1.4", "24447070339"), ("2.0", "24519184650"), ("2.8", "24696841782"),
          ("4.0", "24788420546"), ("5.6", "24814675335"), ("8.0", "24814918445"), ("16", "24447003579")]
OK_LIC = {"cc-by-2.0", "cc-by-4.0", "cc-by-sa-4.0", "cc-by-sa-3.0", "cc0", "pd"}
out = []
JOBS = [("m", ap, f"File:Depth of field - Mitakon Zhong Yi 50mm @{ap} ({fid}).jpg") for ap, fid in SERIES] + [("b", ap, t) for ap, t in BLOCKS]
for ser, ap, title in JOBS:
    q = urllib.parse.urlencode({"action": "query", "prop": "imageinfo|revisions", "rvprop": "content", "rvslots": "main",
                                "iiprop": "url|size|sha1|extmetadata", "iiurlwidth": "1280", "format": "json", "titles": title})
    d = json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers=UA)))
    p = list(d["query"]["pages"].values())[0]
    ii = p["imageinfo"][0]; m = ii["extmetadata"]; wt = p["revisions"][0]["slots"]["main"]["*"]
    json.dump({"title": title, "imageinfo": ii, "wikitext": wt}, open(os.path.join(EV, f"{ser}-f{ap}.json"), "w"), ensure_ascii=False, indent=1)
    lic = m["License"]["value"]
    assert lic in OK_LIC, (title, lic)
    if ser == "m":
        assert lic == "cc-by-2.0" and "FlickreviewR|status=passed" in wt and "reviewlicense=cc-by-2.0" in wt, title
    else:
        assert lic == "cc-by-sa-4.0" and "{{self|cc-by-sa-4.0}}" in wt and "{{own}}" in wt, title
    artist = re.sub("<[^>]+>", "", m["Artist"]["value"]).strip()
    raw = os.path.join(WORK, f"raw-{ser}-f{ap}.jpg")
    if not os.path.exists(raw):
        urllib.request.urlretrieve(ii["thumburl"], raw) if False else open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(ii["thumburl"], headers=UA)).read())
    au = re.search(r'href="([^"]+)"', m["Artist"]["value"]).group(1)
    out.append({"series": ser, "f": ap, "title": title, "page": ii["descriptionurl"], "author": artist,
                "author_url": ("https:" + au if au.startswith("//") else au).replace("/w/index.php?title=User:Alex1ruff&action=edit&redlink=1", "/wiki/User:Alex1ruff").replace("&amp;action=edit&amp;redlink=1", ""),
                "license": m["LicenseShortName"]["value"], "license_url": m["LicenseUrl"]["value"],
                "flickr": (re.search(r"sourceurl=(\S+?)\|", wt) or [None, ""])[1], "review": (re.search(r"reviewdate=([^|]+)\|", wt) or [None, ""])[1],
                "date_taken": m.get("DateTimeOriginal", {}).get("value", ""), "description": re.sub("<[^>]+>", "", m["ImageDescription"]["value"]),
                "orig_size": [ii["width"], ii["height"]], "orig_sha1": ii["sha1"]})
json.dump(out, open(os.path.join(EV, "series.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(out[0], ensure_ascii=False, indent=1)); print(len(out))
