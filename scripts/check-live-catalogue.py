#!/usr/bin/env python3
"""Read-only catalogue snapshot and compare. GET only. Stdlib only.

Usage:
  python3 scripts/check-live-catalogue.py snapshot <base-url>
  python3 scripts/check-live-catalogue.py compare before.json after.json
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

TIMEOUT = 20

# Field order is the compare order. Class S stamp, O optional stamp, C count.
FIELDS = [
    ("lenses.updated_at", "S"),
    ("lenses.count", "C"),
    ("lenses.len", "C"),
    ("fotocamere.updated_at", "S"),
    ("fotocamere.count", "C"),
    ("fotocamere.len", "C"),
    ("catalog.updated_at", "S"),
    ("catalog.count", "C"),
    ("photos.updated_at", "S"),
    ("photos.count", "C"),
    ("resolving_power.updated_at", "O"),
    ("resolving_power.match", "C"),
    ("cameras.updated_at", "S"),
    ("cameras.count", "C"),
    ("cameras_photos.updated_at", "S"),
    ("cameras_photos.count", "C"),
    ("camera_specs.updated_at", "S"),
]


def die(msg):
    sys.stderr.write(msg.rstrip() + "\n")
    sys.exit(2)


class SameHostRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect to another host is a failure. Same-host redirects stay."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old = urllib.parse.urlparse(req.full_url).hostname
        new = urllib.parse.urlparse(newurl).hostname
        if new != old:
            raise urllib.error.URLError("redirect to another host: %s" % new)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    opener = urllib.request.build_opener(SameHostRedirect)
    req = urllib.request.Request(url, method="GET")
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            raw = resp.read()
    except Exception as exc:
        die("GET failed %s: %s" % (url, exc))
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:
        die("invalid JSON from %s: %s" % (url, exc))


def dig(obj, path):
    cur = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def snapshot(base):
    base = base.rstrip("/")
    lenses = fetch(base + "/lenses.json")
    cams = fetch(base + "/fotocamere.json")
    status = fetch(base + "/update-status.json")
    if not isinstance(lenses, dict) or not isinstance(cams, dict) or not isinstance(status, dict):
        die("catalogue document is not an object")
    matched = dig(status, "resolving_power.matched")
    if matched is None:
        match = dig(status, "resolving_power.last_match.matched")
    else:
        match = matched
    lens_arr = lenses.get("lenses")
    cam_arr = cams.get("cameras")
    doc = {
        "lenses": {
            "updated_at": lenses.get("updated_at") if "updated_at" in lenses else None,
            "count": lenses.get("count") if "count" in lenses else None,
            "len": len(lens_arr) if isinstance(lens_arr, list) else None,
        },
        "fotocamere": {
            "updated_at": cams.get("updated_at") if "updated_at" in cams else None,
            "count": cams.get("count") if "count" in cams else None,
            "len": len(cam_arr) if isinstance(cam_arr, list) else None,
        },
        "catalog": {
            "updated_at": dig(status, "catalog.updated_at"),
            "count": dig(status, "catalog.count"),
        },
        "photos": {
            "updated_at": dig(status, "photos.updated_at"),
            "count": dig(status, "photos.count"),
        },
        "resolving_power": {
            "updated_at": dig(status, "resolving_power.updated_at"),
            "match": match,
        },
        "cameras": {
            "updated_at": dig(status, "cameras.updated_at"),
            "count": dig(status, "cameras.count"),
        },
        "cameras_photos": {
            "updated_at": dig(status, "cameras_photos.updated_at"),
            "count": dig(status, "cameras_photos.count"),
        },
        "camera_specs": {
            "updated_at": dig(status, "camera_specs.updated_at"),
        },
    }
    sys.stdout.write(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")


def load_snap(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:
        die("cannot read %s: %s" % (path, exc))
    if not isinstance(data, dict):
        die("%s is not an object" % path)
    return data


def present(data, field):
    """(value, missing). A missing key is not the same as null."""
    cur = data
    for part in field.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None, True
        cur = cur[part]
    return cur, False


def show(value, missing):
    if missing:
        return "missing"
    if value is None:
        return "null"
    return json.dumps(value, ensure_ascii=False)


def parse_stamp(value):
    if not isinstance(value, str) or not value:
        return None
    if len(value) == 10 and value[4] == "-" and value[7] == "-":
        try:
            return datetime(int(value[0:4]), int(value[5:7]), int(value[8:10]), tzinfo=timezone.utc)
        except ValueError:
            return None
    text = value
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def compare(before_path, after_path):
    before = load_snap(before_path)
    after = load_snap(after_path)
    fails = []
    for field, kind in FIELDS:
        b, bmiss = present(before, field)
        a, amiss = present(after, field)
        bad = False
        if kind in ("S", "C"):
            if bmiss or b is None:
                continue
            if amiss or a is None:
                bad = True
            elif kind == "S":
                pb, pa = parse_stamp(b), parse_stamp(a)
                if pb is None or pa is None or pa < pb:
                    bad = True
            else:
                if not is_int(b) or not is_int(a) or a < b:
                    bad = True
        else:
            # Optional stamp: only when both sides are non-null.
            if bmiss or amiss or b is None or a is None:
                continue
            pb, pa = parse_stamp(b), parse_stamp(a)
            if pb is None or pa is None or pa < pb:
                bad = True
        if bad:
            fails.append("FAIL %s: %s -> %s" % (field, show(b, bmiss), show(a, amiss)))
    if fails:
        sys.stdout.write("\n".join(fails) + "\n")
        sys.exit(1)


def main(argv):
    if len(argv) == 3 and argv[1] == "snapshot":
        snapshot(argv[2])
        return
    if len(argv) == 4 and argv[1] == "compare":
        compare(argv[2], argv[3])
        return
    die("usage: check-live-catalogue.py snapshot <base-url> | compare before.json after.json")


if __name__ == "__main__":
    main(sys.argv)
