#!/usr/bin/env python3
"""Copy the allowlisted site files into the Android asset bundle and write a hash manifest.

The bundle is a build output. It is never committed. --check rebuilds it and fails when the
result differs from site/, holds a file outside the allowlist, or misses a file the page loads.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(REPO, "site")
DEFAULT_OUT = os.path.join(REPO, "android", "app", "build", "generated", "site-assets")

EXACT = {
    "index.html",
    "privacy-cookie.html",
    "favicon.ico",
    "icon-192.png",
    "icon-512.png",
    "icon-maskable-192.png",
    "icon-maskable-512.png",
    "img/opticallimits-logo.png",
    "lenses.json",
    "fotocamere.json",
    "update-status.json",
}
HERO_EXT = {".webp", ".avif"}
FORBIDDEN = {
    "sw.js",
    "manifest.webmanifest",
    "sitemap.xml",
    "robots.txt",
    "resolving-power.json",
    "hero/credits.json",
    "hero/og-1200x630.jpg",
}
# Size budget is enforced by the test. The builder records the total.
BUNDLE_LIMIT = 15 * 1024 * 1024


def allowed(rel):
    rel = rel.replace("\\", "/")
    if rel in EXACT:
        return True
    if rel.startswith("lens-img/") and rel.count("/") == 1 and not rel.endswith("/"):
        return True
    if rel.startswith("cam-img/") and rel.count("/") == 1 and not rel.endswith("/"):
        return True
    if rel.startswith("hero/") and rel.count("/") == 1:
        ext = os.path.splitext(rel)[1].lower()
        return ext in HERO_EXT and rel not in FORBIDDEN
    return False


def iter_site(site):
    found = []
    for root, dirs, files in os.walk(site):
        dirs[:] = [d for d in dirs if d != ".well-known" and d != "screenshots"]
        for name in files:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, site).replace("\\", "/")
            if allowed(rel):
                found.append(rel)
    return sorted(found)


def git_commit():
    sha = os.environ.get("GITHUB_SHA", "").strip()
    if sha:
        return sha
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(site, dest_root):
    """Write dest_root/site/<files> and dest_root/site-manifest.json. Returns the manifest."""
    site_out = os.path.join(dest_root, "site")
    if os.path.isdir(site_out):
        shutil.rmtree(site_out)
    os.makedirs(site_out, exist_ok=True)
    files = []
    for rel in iter_site(site):
        src = os.path.join(site, rel)
        dst = os.path.join(site_out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        st = os.stat(dst)
        files.append({"path": rel, "size": st.st_size, "sha256": sha256_file(dst)})
    manifest = {
        "commit": git_commit(),
        "files": files,
        "bytes": sum(item["size"] for item in files),
    }
    with open(os.path.join(dest_root, "site-manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    return manifest


CATALOGUE_JSON = {"lenses.json", "fotocamere.json", "update-status.json"}
IMAGE_ROUTE = re.compile(
    r"^(?:lens-img/[A-Za-z0-9_-]{1,64}\.(?:webp|avif|png|jpe?g)|cam-img/[A-Za-z0-9_-]{1,64}\.webp)$"
)
PATH_LITERAL = re.compile(
    r"""(['"])((?:hero|lens-img|cam-img|img)/[A-Za-z0-9_.-]+\.(?:webp|avif|png|jpe?g|svg|ico))\1"""
)
TAG = re.compile(r"<(img|source|script|link)\b([^>]*)>", re.I)
ATTR = re.compile(r"""(?:src|srcset|href)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
REL_ATTR = re.compile(r"""rel\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
# Named exceptions. The page carries these and the shell does not load them.
IGNORED_LINK_RELS = {"canonical", "alternate", "manifest"}


def routed(path):
    path = path.split("?", 1)[0].split("#", 1)[0].lstrip("./")
    if path in CATALOGUE_JSON:
        return True
    return IMAGE_ROUTE.match(path) is not None


def covered(path, bundled):
    path = path.split("?", 1)[0].split("#", 1)[0]
    if path.startswith("data:") or path.startswith("https://") or path.startswith("http://"):
        return True
    if path.startswith("#") or path.startswith("javascript:") or not path:
        return True
    rel = path.lstrip("./")
    return rel in bundled or routed(rel)


def page_reference_problems(html, bundled):
    """Loadable references that are neither bundled nor a catalogue route."""
    problems = []
    parts = re.split(r"(<script\b[^>]*>.*?</script>)", html, flags=re.I | re.S)
    for part in parts:
        if part.lower().startswith("<script"):
            for match in PATH_LITERAL.finditer(part):
                rel = match.group(2)
                if not covered(rel, bundled):
                    problems.append("page reference is not bundled: " + rel)
            continue
        for tag in TAG.finditer(part):
            name = tag.group(1).lower()
            attrs = tag.group(2)
            rel_m = REL_ATTR.search(attrs)
            rels = set((rel_m.group(1) or rel_m.group(2) or "").lower().split()) if rel_m else set()
            if name == "link" and rels & IGNORED_LINK_RELS:
                continue
            for attr in ATTR.finditer(attrs):
                raw = attr.group(1) if attr.group(1) is not None else attr.group(2)
                values = [raw]
                if name == "source":
                    values = [piece.strip().split()[0] for piece in raw.split(",") if piece.strip()]
                for value in values:
                    if not covered(value, bundled):
                        problems.append("page reference is not bundled: " + value[:160])
        for match in PATH_LITERAL.finditer(part):
            rel = match.group(2)
            if not covered(rel, bundled):
                problems.append("page reference is not bundled: " + rel)
        for match in re.finditer(r"""url\(\s*(['"]?)([^'")]+)\1\s*\)""", part):
            value = match.group(2).strip()
            if not covered(value, bundled):
                problems.append("page reference is not bundled: " + value[:160])
    # de-duplicate, keep order
    seen = set()
    out = []
    for item in problems:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def check_tree(site, dest_root):
    """Return a list of problem strings. Empty means the bundle matches the allowlist."""
    problems = []
    site_out = os.path.join(dest_root, "site")
    expected = iter_site(site)
    if not os.path.isdir(site_out):
        return ["bundle directory is missing"]
    actual = []
    for root, dirs, files in os.walk(site_out):
        for name in files:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, site_out).replace("\\", "/")
            actual.append(rel)
    actual.sort()
    if actual != expected:
        extra = sorted(set(actual) - set(expected))
        missing = sorted(set(expected) - set(actual))
        if extra:
            problems.append("extra files: " + ", ".join(extra[:12]))
        if missing:
            problems.append("missing files: " + ", ".join(missing[:12]))
    for rel in actual:
        if rel in FORBIDDEN or not allowed(rel):
            problems.append("forbidden file in bundle: " + rel)
        if rel.startswith(".well-known/") or rel == "assetlinks.json" or rel.endswith("/assetlinks.json"):
            problems.append("assetlinks must not be bundled: " + rel)
    for rel in expected:
        src = os.path.join(site, rel)
        dst = os.path.join(site_out, rel)
        if os.path.isfile(dst) and sha256_file(src) != sha256_file(dst):
            problems.append("hash differs from site/: " + rel)
    manifest_path = os.path.join(dest_root, "site-manifest.json")
    if os.path.isfile(manifest_path):
        try:
            man = json.load(open(manifest_path, encoding="utf-8"))
        except json.JSONDecodeError:
            problems.append("site-manifest.json is not json")
            man = None
        if man is not None:
            listed = [item.get("path") for item in man.get("files", [])]
            if listed != expected:
                problems.append("manifest file list does not match the bundle")
            for item in man.get("files", []):
                rel = item.get("path")
                dst = os.path.join(site_out, rel) if rel else ""
                if rel and os.path.isfile(dst) and item.get("sha256") != sha256_file(dst):
                    problems.append("manifest hash mismatch: " + rel)
    else:
        problems.append("site-manifest.json is missing")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the SensorLens Android site bundle")
    ap.add_argument("--check", action="store_true", help="build to a temp dir and verify")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output directory (ignored with --check)")
    ap.add_argument("--site", default=SITE)
    args = ap.parse_args(argv)
    if args.check:
        tmp = tempfile.mkdtemp(prefix="sl-assets-")
        try:
            man = build(args.site, tmp)
            problems = check_tree(args.site, tmp)
            html_path = os.path.join(args.site, "index.html")
            if os.path.isfile(html_path):
                bundled = {item["path"] for item in man["files"]}
                html = open(html_path, encoding="utf-8").read()
                problems.extend(page_reference_problems(html, bundled))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if problems:
            for line in problems:
                print("FAIL " + line, file=sys.stderr)
            return 1
        print("OK android asset bundle matches site/ allowlist")
        return 0
    man = build(args.site, args.out)
    problems = check_tree(args.site, args.out)
    html_path = os.path.join(args.site, "index.html")
    if os.path.isfile(html_path):
        bundled = {item["path"] for item in man["files"]}
        html = open(html_path, encoding="utf-8").read()
        problems.extend(page_reference_problems(html, bundled))
    if problems:
        for line in problems:
            print("FAIL " + line, file=sys.stderr)
        return 1
    print("wrote %d files, %d bytes, commit %s" % (len(man["files"]), man["bytes"], man["commit"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
