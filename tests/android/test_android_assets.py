#!/usr/bin/env python3
"""The Android asset bundle matches the site allowlist. Plan 3.2 and 7.1."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SCRIPT = os.path.join(REPO, "scripts", "build-android-assets.py")
OK, FAIL = [], []
LIMIT = 15 * 1024 * 1024
ABSENT = (
    "sw.js",
    "manifest.webmanifest",
    "sitemap.xml",
    "robots.txt",
    "resolving-power.json",
    "hero/credits.json",
    "hero/og-1200x630.jpg",
    ".well-known/assetlinks.json",
)


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)[:500]))


def load_builder():
    spec = importlib.util.spec_from_file_location("build_android_assets", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    proc = subprocess.run([sys.executable, SCRIPT, "--check"], cwd=REPO, capture_output=True, text=True)
    chk("build-android-assets.py --check passes", proc.returncode == 0, proc.stderr.strip() or proc.stdout.strip())

    mod = load_builder()
    dest = tempfile.mkdtemp(prefix="sl-assets-test-")
    try:
        man = mod.build(mod.SITE, dest)
        problems = mod.check_tree(mod.SITE, dest)
        chk("a fresh bundle matches site/", problems == [], problems)
        paths = [item["path"] for item in man["files"]]
        chk("the bundle stays under 15 MB", man["bytes"] < LIMIT, man["bytes"])
        for rel in ABSENT:
            chk(rel + " is not bundled", rel not in paths and not any(p.endswith("assetlinks.json") for p in paths))
        chk("the manifest records a commit", isinstance(man.get("commit"), str) and len(man["commit"]) >= 7, man.get("commit"))

        html = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
        refs = mod.page_reference_problems(html, set(paths))
        chk("every loadable page reference is bundled or routed", refs == [], refs[:8])

        extra = os.path.join(dest, "site", "sw.js")
        open(extra, "w", encoding="utf-8").write("nope")
        extra_problems = mod.check_tree(mod.SITE, dest)
        chk("an extra file fails the check", any("extra" in p or "forbidden" in p for p in extra_problems), extra_problems)
        os.remove(extra)

        target = os.path.join(dest, "site", "index.html")
        os.remove(target)
        missing = mod.check_tree(mod.SITE, dest)
        chk("a missing file fails the check", any("missing" in p for p in missing), missing)
        shutil.copy2(os.path.join(REPO, "site", "index.html"), target)

        with open(target, "ab") as f:
            f.write(b"\n")
        changed = mod.check_tree(mod.SITE, dest)
        chk("a modified file fails the hash check", any("hash differs" in p for p in changed), changed)
    finally:
        shutil.rmtree(dest, ignore_errors=True)

    bundled = set()
    chk("a catalogue image route is not a missing bundle file",
        mod.page_reference_problems('<img src="cam-img/abcd.webp">', bundled) == [])
    chk("a data uri is not a missing bundle file",
        mod.page_reference_problems('<img src="data:image/png;base64,aaaa">', bundled) == [])
    bare = mod.page_reference_problems('<img src="hero/not-in-the-bundle.webp">', bundled)
    chk("a hero file the page loads must be in the bundle", bare == ["page reference is not bundled: hero/not-in-the-bundle.webp"], bare)
    ignored = mod.page_reference_problems(
        '<link rel="manifest" href="manifest.webmanifest"><link rel="canonical" href="https://www.sensorlens.it/">',
        bundled,
    )
    chk("manifest and canonical links are ignored", ignored == [], ignored)

    print("%d PASS, %d FAIL" % (len(OK), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
