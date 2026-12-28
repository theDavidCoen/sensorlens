#!/usr/bin/env python3
"""Recovery facts of the two one-shot catalogue services. Plan 7.1 (e). Offline, stdlib only."""
import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
LENS = os.path.join(REPO, "tools", "updater", "sensorlens_web_server.py")
CAM = os.path.join(REPO, "tools", "updater", "sensorlens_cameras_update.py")
SPECS = os.path.join(REPO, "tools", "updater", "camera-specs.json")
CATALOG_UNIT = os.path.join(REPO, "deploy", "systemd", "sensorlens-catalog.service")
CAMERA_UNIT = os.path.join(REPO, "deploy", "systemd", "sensorlens-cameras.service")
FAILS = []


def chk(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:400]) if (detail and not ok) else ""))
    if not ok:
        FAILS.append(name)


def unit_fields(path):
    fields = {}
    for raw in open(path, encoding="utf-8"):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("["):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        fields.setdefault(key, []).append(value)
    return fields


def sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def dead_proxy_env(extra):
    env = os.environ.copy()
    for key in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy"):
        env[key] = "http://127.0.0.1:9"
    env["no_proxy"] = ""
    env["NO_PROXY"] = ""
    env.update(extra)
    return env


def run(args, env, timeout=20):
    return subprocess.run(
        [sys.executable] + args,
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def main():
    catalog = unit_fields(CATALOG_UNIT)
    cameras = unit_fields(CAMERA_UNIT)
    chk("catalog unit is Type=oneshot", catalog.get("Type") == ["oneshot"], catalog.get("Type"))
    chk("camera unit is Type=oneshot", cameras.get("Type") == ["oneshot"], cameras.get("Type"))
    chk("catalog ExecStart has no --force", catalog.get("ExecStart") and "--force" not in catalog["ExecStart"][0], catalog.get("ExecStart"))
    chk("camera ExecStart has no --force", cameras.get("ExecStart") and "--force" not in cameras["ExecStart"][0], cameras.get("ExecStart"))
    chk("both units set SENSORLENS_CACHE",
        any(v.startswith("SENSORLENS_CACHE=") for v in catalog.get("Environment", []))
        and any(v.startswith("SENSORLENS_CACHE=") for v in cameras.get("Environment", [])),
        (catalog.get("Environment"), cameras.get("Environment")))
    chk("camera unit sets SENSORLENS_SITE",
        any(v.startswith("SENSORLENS_SITE=") for v in cameras.get("Environment", [])),
        cameras.get("Environment"))

    lock_src = open(CAM, encoding="utf-8").read()
    chk("camera updater LOCK_WAIT is 45 minutes", "LOCK_WAIT = 45 * 60" in lock_src)

    work = tempfile.mkdtemp(prefix="sl-recovery-")
    try:
        site = os.path.join(work, "site")
        lenses_dir = os.path.join(site, "obiettivi")
        cache = os.path.join(work, "cache")
        os.makedirs(lenses_dir)
        os.makedirs(cache)
        lenses = os.path.join(lenses_dir, "lenses.json")
        shutil.copyfile(os.path.join(REPO, "site", "lenses.json"), lenses)
        os.utime(lenses, None)
        before = sha(lenses)
        env = dead_proxy_env({"SENSORLENS_CACHE": cache})
        fresh = run([LENS, "--once", "--directory", site, "--lenses-dir", "obiettivi"], env)
        info = {}
        try:
            info = json.loads(fresh.stdout)
        except json.JSONDecodeError:
            info = {}
        chk("fresh lenses.json exits 0", fresh.returncode == 0, (fresh.returncode, fresh.stderr[-200:], fresh.stdout[-200:]))
        chk("fresh lenses.json reports fresh", info.get("status") == "fresh", info)
        chk("fresh lenses.json is unchanged", sha(lenses) == before)

        old = time.time() - 40 * 3600
        os.utime(lenses, (old, old))
        status = os.path.join(cache, "lenses-status.json")
        with open(status, "w", encoding="utf-8") as fh:
            json.dump({"state": "error", "last_fail_ts": time.time(), "last_error": "test"}, fh)
        before_err = sha(lenses)
        err = run([LENS, "--once", "--directory", site, "--lenses-dir", "obiettivi"], env)
        err_info = {}
        try:
            err_info = json.loads(err.stdout)
        except json.JSONDecodeError:
            err_info = {}
        chk("old lenses.json in error backoff exits 1", err.returncode == 1, (err.returncode, err.stderr[-200:], err.stdout[-200:]))
        chk("old lenses.json in error backoff reports error", err_info.get("status") == "error", err_info)
        chk("old lenses.json in error backoff is unchanged", sha(lenses) == before_err)

        os.remove(status)
        lock_path = os.path.join(cache, "lenses.lock")
        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            t0 = time.time()
            held = run([LENS, "--once", "--directory", site, "--lenses-dir", "obiettivi"], env, timeout=10)
            elapsed = time.time() - t0
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
        held_info = {}
        try:
            held_info = json.loads(held.stdout)
        except json.JSONDecodeError:
            held_info = {}
        chk("lens --once returns at once when the shared lock is held", elapsed < 5, elapsed)
        chk("lens --once exits 0 when the shared lock is held", held.returncode == 0, (held.returncode, held.stderr[-200:], held.stdout[-200:]))
        chk("lens --once reports updating when the shared lock is held", held_info.get("status") == "updating", held_info)

        cameras_json = os.path.join(lenses_dir, "fotocamere.json")
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
        with open(cameras_json, "w", encoding="utf-8") as fh:
            json.dump({"updated_at": stamp, "count": 1, "cameras": []}, fh)
        before_cam = sha(cameras_json)
        cam_env = dead_proxy_env({"SENSORLENS_CACHE": cache, "SENSORLENS_SITE": lenses_dir})
        cam = run([CAM, "--specs", SPECS], cam_env)
        chk("fresh fotocamere.json exits 0", cam.returncode == 0, (cam.returncode, cam.stderr[-300:], cam.stdout[-200:]))
        chk("fresh fotocamere.json prints niente da fare", "niente da fare" in (cam.stderr + cam.stdout), cam.stderr[-300:])
        chk("fresh fotocamere.json is unchanged", sha(cameras_json) == before_cam)

        no_site = dead_proxy_env({"SENSORLENS_CACHE": cache})
        no_site.pop("SENSORLENS_SITE", None)
        missing = run([CAM, "--specs", SPECS], no_site)
        chk("camera updater without SENSORLENS_SITE exits non-zero", missing.returncode != 0, (missing.returncode, missing.stderr[-200:]))
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print("%d failure(s)" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
