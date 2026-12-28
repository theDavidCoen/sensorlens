#!/usr/bin/env python3
"""Deploy safety: the shared rsync blocks leave generated files alone, and the catalogue compare refuses a step backward.

Part (b) runs the two canonical blocks of docs/DEPLOY.md in a temporary directory.
Part (c) is the compare rule of Appendix E, including a local snapshot server.
Stdlib only. Exit code 1 on any failure.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from copy import deepcopy
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SCRIPT = os.path.join(REPO, "scripts", "check-live-catalogue.py")
DOC = os.path.join(REPO, "docs", "DEPLOY.md")
LIVE_STATUS = os.path.join(HERE, "fixtures", "live-update-status-2026-12-15.json")
FAILS = []


def chk(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:400]) if (detail and not ok) else ""))
    if not ok:
        FAILS.append(name)


def run_tool(args):
    return subprocess.run([os.environ.get("PYTHON", "python3"), SCRIPT] + args, capture_output=True, text=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def block_lines(text, name):
    begin = "<!-- %s-begin -->" % name
    end = "<!-- %s-end -->" % name
    inner = text.split(begin, 1)[1].split(end, 1)[0]
    out = []
    for line in inner.split("\n"):
        s = line.strip()
        if not s or s.startswith("```") or s.startswith("<!--"):
            continue
        out.append(s)
    return out


def rewrite(lines, docroot):
    out = []
    for line in lines:
        s = line.replace("sudo ", "")
        s = s.replace("--chown=<SERVICE_USER>:<SERVICE_USER>", "")
        s = s.replace("-o <SERVICE_USER> -g <SERVICE_USER>", "")
        s = s.replace("<DOCROOT>", docroot)
        out.append(s)
    script = "\n".join(out) + "\n"
    left = re.findall(r"<[A-Za-z0-9_]+>", script)
    return script, left


def sentinel_state(root):
    names = [
        "lenses.json", "fotocamere.json", "update-status.json", "resolving-power.json",
        "lens-img/keep-me.bin", "cam-img/keep-me.bin", ".well-known/assetlinks.json",
    ]
    state = {}
    for name in names:
        path = os.path.join(root, name)
        st = os.stat(path)
        state[name] = (sha(path), st.st_mtime_ns, st.st_size)
    return state


def plant_sentinels(root):
    os.makedirs(os.path.join(root, "lens-img"), exist_ok=True)
    os.makedirs(os.path.join(root, "cam-img"), exist_ok=True)
    os.makedirs(os.path.join(root, ".well-known"), exist_ok=True)
    files = {
        "lenses.json": b'{"updated_at":"2099-01-01T00:00:00+00:00","count":9999,"lenses":[]}\n',
        "fotocamere.json": b'{"updated_at":"2099-01-01T00:00:00+00:00","count":9999,"cameras":[]}\n',
        "update-status.json": b'{"catalog":{"updated_at":"2099-01-01T00:00:00+00:00","count":9999}}\n',
        "resolving-power.json": b'{"sentinel":true}\n',
        "lens-img/keep-me.bin": b"lens-sentinel\n",
        "cam-img/keep-me.bin": b"cam-sentinel\n",
        ".well-known/assetlinks.json": b'[{"sentinel":true}]\n',
        "index.html": b"OLD-INDEX\n",
        "sw.js": b"OLD-SW\n",
    }
    for name, data in files.items():
        path = os.path.join(root, name)
        with open(path, "wb") as fh:
            fh.write(data)
        os.utime(path, (1600000000, 1600000000))


def run_block(name, work, docroot):
    text = open(DOC, encoding="utf-8").read()
    lines = block_lines(text, name)
    script, left = rewrite(lines, docroot)
    if left:
        return 99, "placeholder left: %s" % left, script
    proc = subprocess.run(["bash", "-euo", "pipefail", "-c", script], cwd=work, capture_output=True, text=True)
    return proc.returncode, proc.stderr[-500:], script


def part_b():
    work = tempfile.mkdtemp(prefix="sl-deploy-")
    try:
        site = os.path.join(work, "site")
        shutil.copytree(os.path.join(REPO, "site"), site, symlinks=True)
        doc = os.path.join(work, "doc")
        root = os.path.join(doc, "obiettivi")
        plant_sentinels(root)
        before = sentinel_state(root)
        code, err, _ = run_block("deploy-site", work, doc)
        chk("deploy-site block exits 0", code == 0, err)
        after = sentinel_state(root)
        chk("deploy-site leaves every sentinel byte and mtime unchanged", before == after, [k for k in before if before[k] != after.get(k)])
        idx = os.path.join(root, "index.html")
        sw = os.path.join(root, "sw.js")
        chk("deploy-site writes the repository index.html and sw.js",
            open(idx, "rb").read() == open(os.path.join(site, "index.html"), "rb").read()
            and open(sw, "rb").read() == open(os.path.join(site, "sw.js"), "rb").read())
        chk("index.html is written last", os.stat(idx).st_mtime_ns >= os.stat(sw).st_mtime_ns)
        code2, err2, _ = run_block("deploy-first-install", work, doc)
        chk("deploy-first-install block exits 0 against the same sentinels", code2 == 0, err2)
        chk("deploy-first-install changes none of the sentinels", sentinel_state(root) == after)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    # R8-6: a new site file is created, a changed one is replaced, an absent generated
    # file stays absent, and new repository photos are not copied by deploy-site.
    work = tempfile.mkdtemp(prefix="sl-deploy-r86-")
    try:
        site = os.path.join(work, "site")
        shutil.copytree(os.path.join(REPO, "site"), site, symlinks=True)
        os.makedirs(os.path.join(site, "icons"), exist_ok=True)
        with open(os.path.join(site, "icons", "new.png"), "wb") as fh:
            fh.write(b"new-icon\n")
        with open(os.path.join(site, "manifest.webmanifest"), "wb") as fh:
            fh.write(b'{"changed":true}\n')
        os.makedirs(os.path.join(site, "lens-img"), exist_ok=True)
        os.makedirs(os.path.join(site, "cam-img"), exist_ok=True)
        with open(os.path.join(site, "lens-img", "new.webp"), "wb") as fh:
            fh.write(b"new-lens-photo\n")
        with open(os.path.join(site, "cam-img", "new.webp"), "wb") as fh:
            fh.write(b"new-cam-photo\n")
        with open(os.path.join(site, "resolving-power.json"), "wb") as fh:
            fh.write(b'{"repo":true}\n')
        doc = os.path.join(work, "doc")
        root = os.path.join(doc, "obiettivi")
        plant_sentinels(root)
        os.remove(os.path.join(root, "resolving-power.json"))
        code, err, _ = run_block("deploy-site", work, doc)
        chk("R8-6 deploy-site block exits 0", code == 0, err)
        chk("R8-6 deploy-site creates a new non-generated site file",
            os.path.isfile(os.path.join(root, "icons", "new.png"))
            and open(os.path.join(root, "icons", "new.png"), "rb").read() == b"new-icon\n")
        chk("R8-6 deploy-site replaces a changed site file",
            open(os.path.join(root, "manifest.webmanifest"), "rb").read() == b'{"changed":true}\n')
        chk("R8-6 deploy-site leaves an absent generated file absent",
            not os.path.exists(os.path.join(root, "resolving-power.json")))
        chk("R8-6 deploy-site does not copy a new repository photo",
            not os.path.exists(os.path.join(root, "lens-img", "new.webp"))
            and not os.path.exists(os.path.join(root, "cam-img", "new.webp")))
    finally:
        shutil.rmtree(work, ignore_errors=True)

    # R8-6: first-install creates missing generated files and does not overwrite existing ones.
    work = tempfile.mkdtemp(prefix="sl-deploy-r86-first-")
    try:
        site = os.path.join(work, "site")
        shutil.copytree(os.path.join(REPO, "site"), site, symlinks=True)
        with open(os.path.join(site, "resolving-power.json"), "wb") as fh:
            fh.write(b'{"repo":true}\n')
        os.makedirs(os.path.join(site, "lens-img"), exist_ok=True)
        os.makedirs(os.path.join(site, "cam-img"), exist_ok=True)
        with open(os.path.join(site, "lens-img", "new.webp"), "wb") as fh:
            fh.write(b"new-lens-photo\n")
        with open(os.path.join(site, "cam-img", "new.webp"), "wb") as fh:
            fh.write(b"new-cam-photo\n")
        doc = os.path.join(work, "doc")
        root = os.path.join(doc, "obiettivi")
        os.makedirs(os.path.join(root, "lens-img"), exist_ok=True)
        os.makedirs(os.path.join(root, "cam-img"), exist_ok=True)
        code, err, _ = run_block("deploy-first-install", work, doc)
        chk("R8-6 first-install block exits 0", code == 0, err)
        chk("R8-6 first-install creates missing generated files",
            open(os.path.join(root, "resolving-power.json"), "rb").read() == b'{"repo":true}\n'
            and open(os.path.join(root, "lens-img", "new.webp"), "rb").read() == b"new-lens-photo\n"
            and open(os.path.join(root, "cam-img", "new.webp"), "rb").read() == b"new-cam-photo\n")
        with open(os.path.join(root, "resolving-power.json"), "wb") as fh:
            fh.write(b'{"live":true}\n')
        with open(os.path.join(root, "lens-img", "new.webp"), "wb") as fh:
            fh.write(b"live-lens-photo\n")
        with open(os.path.join(root, "cam-img", "new.webp"), "wb") as fh:
            fh.write(b"live-cam-photo\n")
        code2, err2, _ = run_block("deploy-first-install", work, doc)
        chk("R8-6 first-install block exits 0 on the second run", code2 == 0, err2)
        chk("R8-6 first-install does not overwrite existing generated files",
            open(os.path.join(root, "resolving-power.json"), "rb").read() == b'{"live":true}\n'
            and open(os.path.join(root, "lens-img", "new.webp"), "rb").read() == b"live-lens-photo\n"
            and open(os.path.join(root, "cam-img", "new.webp"), "rb").read() == b"live-cam-photo\n")
    finally:
        shutil.rmtree(work, ignore_errors=True)


S_FIELDS = [
    "lenses.updated_at", "fotocamere.updated_at", "catalog.updated_at", "photos.updated_at",
    "cameras.updated_at", "cameras_photos.updated_at", "camera_specs.updated_at",
]
C_FIELDS = [
    "lenses.count", "lenses.len", "fotocamere.count", "fotocamere.len", "catalog.count",
    "photos.count", "cameras.count", "cameras_photos.count", "resolving_power.match",
]


def put(doc, field, value):
    parts = field.split(".")
    cur = doc
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    if value is None and parts[-1] not in cur:
        cur[parts[-1]] = None
        return
    cur[parts[-1]] = value


def drop(doc, field):
    parts = field.split(".")
    cur = doc
    for part in parts[:-1]:
        if not isinstance(cur, dict) or part not in cur:
            return
        cur = cur[part]
    if isinstance(cur, dict):
        cur.pop(parts[-1], None)


def get(doc, field):
    cur = doc
    for part in field.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def write_pair(before, after):
    td = tempfile.mkdtemp(prefix="sl-cmp-")
    bp = os.path.join(td, "before.json")
    ap = os.path.join(td, "after.json")
    with open(bp, "w", encoding="utf-8") as fh:
        json.dump(before, fh)
    with open(ap, "w", encoding="utf-8") as fh:
        json.dump(after, fh)
    return td, bp, ap


def compare(before, after):
    td, bp, ap = write_pair(before, after)
    try:
        proc = run_tool(["compare", bp, ap])
        lines = [ln for ln in proc.stdout.splitlines() if ln]
        return proc.returncode, lines
    finally:
        shutil.rmtree(td, ignore_errors=True)


def live_files(dest):
    os.makedirs(dest, exist_ok=True)
    status = json.load(open(LIVE_STATUS, encoding="utf-8"))
    with open(os.path.join(dest, "update-status.json"), "w", encoding="utf-8") as fh:
        json.dump(status, fh)
    lenses = {"updated_at": "2026-12-14T12:27:49+01:00", "count": 1832, "lenses": [{}] * 1832}
    cams = {"updated_at": "2026-12-15T04:07:20+01:00", "count": 313, "cameras": [{}] * 313}
    with open(os.path.join(dest, "lenses.json"), "w", encoding="utf-8") as fh:
        json.dump(lenses, fh)
    with open(os.path.join(dest, "fotocamere.json"), "w", encoding="utf-8") as fh:
        json.dump(cams, fh)


def repo_files(dest):
    os.makedirs(dest, exist_ok=True)
    for name in ("lenses.json", "fotocamere.json", "update-status.json"):
        shutil.copy(os.path.join(REPO, "site", name), os.path.join(dest, name))


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return


def serve(directory):
    os.chdir(directory)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, "http://127.0.0.1:%d" % httpd.server_address[1]


def snapshot_dir(directory):
    saved = os.getcwd()
    httpd, base = serve(directory)
    try:
        proc = run_tool(["snapshot", base])
        data = None
        if proc.returncode == 0:
            data = json.loads(proc.stdout)
        return proc.returncode, data, proc.stderr
    finally:
        httpd.shutdown()
        os.chdir(saved)


def part_c():
    live_dir = tempfile.mkdtemp(prefix="sl-live-")
    repo_dir = tempfile.mkdtemp(prefix="sl-repo-")
    try:
        live_files(live_dir)
        repo_files(repo_dir)
        lc, live, lerr = snapshot_dir(live_dir)
        rc, repo, rerr = snapshot_dir(repo_dir)
        chk("snapshot of the live fixture exits 0", lc == 0, lerr)
        chk("snapshot of the repo shape exits 0", rc == 0, rerr)
        chk("live snapshot lenses are 1832 at the recorded stamp",
            live and live["lenses"]["count"] == 1832 and live["lenses"]["len"] == 1832
            and live["lenses"]["updated_at"] == "2026-12-14T12:27:49+01:00")
        chk("live snapshot cameras are 313 and the match count is last_match.matched",
            live and live["fotocamere"]["count"] == 313 and live["fotocamere"]["len"] == 313
            and live["resolving_power"]["match"] == 64 and live["resolving_power"]["updated_at"] is None
            and live["photos"]["count"] == 1825 and live["cameras"]["count"] == 313
            and live["cameras_photos"]["count"] == 312 and live["camera_specs"]["updated_at"] == "2026-11-18")
        chk("repo snapshot has the ddb62d3 stamps and no camera status block",
            repo and repo["lenses"]["count"] == 1823 and repo["lenses"]["updated_at"] == "2026-11-10"
            and repo["fotocamere"]["count"] == 312 and repo["catalog"]["count"] == 1823
            and repo["photos"]["updated_at"] is None and repo["photos"]["count"] == 18
            and repo["resolving_power"]["match"] == 64 and repo["resolving_power"]["updated_at"] == "2026-11-13"
            and repo["cameras"]["updated_at"] is None and repo["cameras"]["count"] is None
            and repo["camera_specs"]["updated_at"] is None)
        code, lines = compare(live, live)
        chk("live versus live passes", code == 0 and lines == [], lines)
        newer = deepcopy(live)
        put(newer, "lenses.updated_at", "2026-12-15T00:00:00+00:00")
        code, lines = compare(live, newer)
        chk("a newer stamp passes", code == 0 and lines == [], lines)
        for field in S_FIELDS:
            older = deepcopy(live)
            put(older, field, "2001-01-01")
            code, lines = compare(live, older)
            chk("older stamp fails (%s)" % field, code == 1 and any(ln.startswith("FAIL " + field + ":") for ln in lines), lines)
            nulled = deepcopy(live)
            put(nulled, field, None)
            code, lines = compare(live, nulled)
            chk("set then null fails (%s)" % field, code == 1 and any(ln.startswith("FAIL " + field + ":") and ln.endswith("-> null") for ln in lines), lines)
            missing = deepcopy(live)
            drop(missing, field)
            code, lines = compare(live, missing)
            chk("set then missing fails (%s)" % field, code == 1 and any(ln.startswith("FAIL " + field + ":") and ln.endswith("-> missing") for ln in lines), lines)
            skipped = deepcopy(live)
            put(skipped, field, None)
            code, lines = compare(skipped, live)
            chk("null before is skipped (%s)" % field, code == 0 and not any(field in ln for ln in lines), lines)
        for field in C_FIELDS:
            smaller = deepcopy(live)
            put(smaller, field, get(live, field) - 1)
            code, lines = compare(live, smaller)
            chk("a smaller count fails (%s)" % field, code == 1 and any(ln.startswith("FAIL " + field + ":") for ln in lines), lines)
            missing = deepcopy(live)
            drop(missing, field)
            code, lines = compare(live, missing)
            chk("set then missing fails (%s)" % field, code == 1 and any(ln.startswith("FAIL " + field + ":") and ln.endswith("-> missing") for ln in lines), lines)
            skipped = deepcopy(live)
            put(skipped, field, None)
            code, lines = compare(skipped, live)
            chk("null before is skipped (%s)" % field, code == 0 and not any(field in ln for ln in lines), lines)
        opt_null = deepcopy(live)
        put(opt_null, "resolving_power.updated_at", None)
        code, lines = compare(live_with_stamp(live, "2026-11-13"), opt_null)
        chk("optional stamp: set then null passes", code == 0 and not any("resolving_power.updated_at" in ln for ln in lines), lines)
        code, lines = compare(opt_null, live_with_stamp(live, "2026-11-13"))
        chk("optional stamp: null then set passes", code == 0 and not any("resolving_power.updated_at" in ln for ln in lines), lines)
        both_old = live_with_stamp(live, "2020-01-01")
        both_new = live_with_stamp(live, "2026-11-13")
        code, lines = compare(both_new, both_old)
        chk("optional stamp: both set and older fails", code == 1 and any(ln.startswith("FAIL resolving_power.updated_at:") for ln in lines), lines)
        code, lines = compare(both_old, both_new)
        chk("optional stamp: both set and newer passes", code == 0, lines)
        bad = deepcopy(live)
        put(bad, "lenses.updated_at", "not-a-stamp")
        code, lines = compare(live, bad)
        chk("an unparsable stamp fails", code == 1 and any(ln.startswith("FAIL lenses.updated_at:") for ln in lines), lines)
        code, lines = compare(repo, live)
        chk("repo shape before and live after passes", code == 0 and lines == [], lines)
        code, lines = compare(live, repo)
        want = [
            "lenses.updated_at", "lenses.count", "lenses.len",
            "fotocamere.updated_at", "fotocamere.count", "fotocamere.len",
            "catalog.updated_at", "catalog.count",
            "photos.updated_at", "photos.count",
            "cameras.updated_at", "cameras.count",
            "cameras_photos.updated_at", "cameras_photos.count",
            "camera_specs.updated_at",
        ]
        got = [ln.split(":")[0].replace("FAIL ", "", 1) for ln in lines]
        chk("live before and repo shape after fails with exactly the 15 lines",
            code == 1 and got == want and len(lines) == 15
            and any(ln.startswith("FAIL photos.updated_at:") and "-> null" in ln for ln in lines)
            and any(ln.startswith("FAIL cameras.count:") and ln.startswith("FAIL cameras.count: 313 ->") for ln in lines),
            lines)
        empty = tempfile.mkdtemp(prefix="sl-404-")
        try:
            saved = os.getcwd()
            httpd, base = serve(empty)
            try:
                proc = run_tool(["snapshot", base])
            finally:
                httpd.shutdown()
                os.chdir(saved)
            chk("a 404 gives exit 2", proc.returncode == 2, proc.returncode)
        finally:
            shutil.rmtree(empty, ignore_errors=True)
    finally:
        shutil.rmtree(live_dir, ignore_errors=True)
        shutil.rmtree(repo_dir, ignore_errors=True)


def live_with_stamp(doc, stamp):
    out = deepcopy(doc)
    put(out, "resolving_power.updated_at", stamp)
    return out


def main():
    part_b()
    part_c()
    print("%d failure(s)" % len(FAILS))
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
