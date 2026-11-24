#!/usr/bin/env python3
"""Extracts the lens mount line from the official spec pages (the same "src" URLs of site/fotocamere.json),
saved beforehand as <camera id>.* files in $SENSORLENS_MOUNT_PAGES (default .build/mount-pages/).
The list of cameras (id and spec page URL) is read from $SENSORLENS_CAMERAS (default site/fotocamere.json).
Output: $SENSORLENS_MOUNT_HITS (default .build/mount-hits.json), read by build_mounts.py."""
import html, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
P = os.environ.get("SENSORLENS_MOUNT_PAGES") or os.path.join(REPO, ".build", "mount-pages")
KW = re.compile(r"(lens[\s|]*mount|mount[\s|]*type|レンズ[\s|]*マウント|compatible[\s|]*lenses|monture[\s|]*de[\s|]*l.objectif|attacco[\s|]*obiettiv|objektivanschluss|objektivbajonett|available[\s|]*mounts|lens[\s|]*compatibility)", re.I)
def text(fp):
    b = open(fp, "rb").read()
    if b[:4] == b"%PDF":
        try: return subprocess.run(["pdftotext", "-layout", fp, "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
        except Exception: return ""
    s = b.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"<[^>]+>", " | ", s); s = html.unescape(s)
    return re.sub(r"[ \t\r\n|]+(\|[ \t\r\n|]*)*", " | ", s)
CJ = os.environ.get("SENSORLENS_CAMERAS") or os.path.join(REPO, "site", "fotocamere.json")
SRCS = [(c["id"], c["src"]) for c in json.load(open(CJ, encoding="utf-8"))["cameras"] if c.get("src")]
out = {}
for cid, src in SRCS:
    fp = os.path.join(P, cid + ".html")
    t = text(fp) if os.path.exists(fp) and os.path.getsize(fp) > 500 else ""
    ft = os.path.join(P, cid + ".txt")          # page read with a headless browser (sites that refuse curl)
    if os.path.exists(ft):
        t = t + " | " + open(ft, encoding="utf-8", errors="replace").read()
    hits = []
    for m in KW.finditer(t):
        hits.append(t[m.start():m.end() + 110].strip())
        if len(hits) >= 8: break
    out[cid] = {"src": src, "bytes": os.path.getsize(fp) if os.path.exists(fp) else 0, "hits": hits}
json.dump(out, open(os.environ.get("SENSORLENS_MOUNT_HITS") or os.path.join(REPO, ".build", "mount-hits.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(sum(1 for v in out.values() if v["hits"]), "with mount lines out of", len(out))
