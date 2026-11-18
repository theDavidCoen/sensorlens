#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline tests for the origin server (sensorlens_web_server.py), the updater
(sensorlens_update.py) and conta-foto.py.

Everything runs against temporary directories and a fake HOME: no network,
no real cache, no real site directory.
"""
from __future__ import annotations

import http.client
import importlib.util
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PKG = REPO / "tools" / "updater"
SERVER_PY = PKG / "sensorlens_web_server.py"
UPDATER_PY = PKG / "sensorlens_update.py"
CONTA = PKG / "conta-foto.py"

FAIL: list[str] = []
OK: list[str] = []


def chk(name: str, cond, info=None) -> None:
    if cond:
        OK.append(name)
        print("ok", name)
    else:
        FAIL.append(f"{name}: {info}")
        print("FAIL", name, info)


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_get(port: int, path: str, timeout=3):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        c.request("GET", path)
        r = c.getresponse()
        return r.status, dict(r.getheaders()), r.read()
    finally:
        c.close()


class FakeHome:
    """Temporary HOME without SENSORLENS_* overrides."""
    KEYS = ("SENSORLENS_CACHE", "SENSORLENS_SITE", "SENSORLENS_RP_DIR")

    def __enter__(self):
        self.home = Path(tempfile.mkdtemp(prefix="sl-home-"))
        self.saved = {k: os.environ.get(k) for k in ("HOME",) + self.KEYS}
        for k in self.KEYS:
            os.environ.pop(k, None)
        os.environ["HOME"] = str(self.home)
        return self.home

    def __exit__(self, *exc):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.home, ignore_errors=True)


def test_default_cache_dir(mod, label):
    with FakeHome() as home:
        got = mod.default_cache_dir()
        chk(f"{label}: default cache is ~/.cache/sensorlens",
            Path(got) == home / ".cache" / "sensorlens", got)
        os.environ["SENSORLENS_CACHE"] = str(home / "custom")
        got = mod.default_cache_dir()
        chk(f"{label}: SENSORLENS_CACHE wins", got == str(home / "custom"), got)


def test_default_site_dir(U):
    with FakeHome() as home:
        try:
            U.default_site_dir()
            chk("updater: site dir required without --site/SENSORLENS_SITE", False, "no error")
        except SystemExit:
            chk("updater: site dir required without --site/SENSORLENS_SITE", True)
        os.environ["SENSORLENS_SITE"] = str(home / "site")
        chk("updater: SENSORLENS_SITE used", U.default_site_dir() == str(home / "site"))


def test_migrate_alert(U):
    tmp = Path(tempfile.mkdtemp(prefix="sl-mig-"))
    try:
        cache = tmp / "cache"
        cache.mkdir()
        (cache / "ALERT").write_text('{"message":"first"}')
        dest = U.migrate_alert(str(cache))
        chk("migrate_alert: legacy <cache>/ALERT moved to <cache>/sensorlens/ALERT",
            dest == cache / "sensorlens" / "ALERT" and dest.is_file()
            and "first" in dest.read_text(), dest)
        chk("migrate_alert: legacy file removed", not (cache / "ALERT").exists())
        (cache / "ALERT").write_text('{"message":"second"}')
        U.migrate_alert(str(cache))
        prev = cache / "sensorlens" / "ALERT.prev"
        chk("migrate_alert: existing ALERT kept", "first" in dest.read_text())
        chk("migrate_alert: second goes to ALERT.prev",
            prev.is_file() and "second" in prev.read_text(), prev)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_ua_and_version(S):
    chk("VERSION 1.0", getattr(S, "VERSION", None) == "1.0", getattr(S, "VERSION", None))
    ua = getattr(S, "UA", "")
    chk("User-Agent declares SensorLens-catalog/1.0", "SensorLens-catalog/1.0" in ua, ua)


def test_delay_env(S):
    src = SERVER_PY.read_text()
    chk("DELAY reads SENSORLENS_RCE_DELAY",
        'os.environ.get("SENSORLENS_RCE_DELAY", "1.5")' in src)


def test_server_cache_arg():
    src = SERVER_PY.read_text()
    chk("main resolves --cache-dir=None with default_cache_dir()",
        "if not a.cache_dir:" in src and "a.cache_dir = default_cache_dir()" in src)
    chk("--cache-dir default is None", 'add_argument("--cache-dir", default=None' in src)


def test_server_http():
    """The server serves static files and /<SITE_DIR>/lenses.json from a temp DOCROOT."""
    root = Path(tempfile.mkdtemp(prefix="sl-site-"))
    cache = Path(tempfile.mkdtemp(prefix="sl-cache-")) / "c"
    proc = None
    try:
        (root / "other.html").write_text("<!doctype html><title>Other</title><h1>Other</h1>\n")
        ob = root / "obiettivi"
        ob.mkdir()
        (ob / "index.html").write_text("<!doctype html><title>SensorLens</title><h1>SL</h1>\n")
        (ob / "lenses.json").write_text('{"updated_at":"2026-11-13T12:17:06+01:00","count":0,"lenses":[]}\n')
        port = free_port()
        proc = subprocess.Popen(
            [sys.executable, str(SERVER_PY), str(port), "--bind", "127.0.0.1",
             "--directory", str(root), "--cache-dir", str(cache), "--no-refresh"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        deadline = time.time() + 8
        while time.time() < deadline:
            if proc.poll() is not None:
                out, err = proc.communicate()
                raise RuntimeError(f"server exited {proc.returncode}: {out}\n{err}")
            try:
                st, _, _ = http_get(port, "/")
                if st:
                    break
            except (ConnectionRefusedError, OSError, http.client.HTTPException):
                time.sleep(0.05)
        else:
            raise RuntimeError("server did not answer in time")
        for path, needle in (("/other.html", b"Other"), ("/obiettivi/", b"SensorLens"),
                             ("/obiettivi/index.html", b"SensorLens")):
            st, _, body = http_get(port, path)
            chk(f"HTTP {path} 200", st == 200 and needle in body, (st, body[:80]))
        st, hdr, body = http_get(port, "/obiettivi/lenses.json")
        chk("HTTP /obiettivi/lenses.json 200", st == 200, (st, body[:80]))
        chk("lenses.json: Cache-Control no-cache and ETag",
            hdr.get("Cache-Control") == "no-cache" and bool(hdr.get("ETag")), hdr)
        chk("lenses.json: X-Lenses-State header", "X-Lenses-State" in hdr, hdr)
        chk("--cache-dir was used", cache.exists(), cache)
    except Exception as e:
        chk("server HTTP (exception)", False, repr(e))
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(cache.parent, ignore_errors=True)


def test_conta_foto():
    site = Path(tempfile.mkdtemp(prefix="sl-conta-"))
    try:
        (site / "lenses.json").write_text(
            '{"lenses":[{"n":"A","img":"lens-img/a.webp"},{"n":"B"},{"n":"C","img":"x"}]}'
        )
        (site / "lens-img").mkdir()
        (site / "lens-img" / "a.webp").write_bytes(b"WEBP")
        (site / "lens-img" / "orphan.webp").write_bytes(b"WEBP")
        r = subprocess.run([sys.executable, str(CONTA), str(site)], capture_output=True, text=True)
        chk("conta-foto exits 0", r.returncode == 0, r.stderr)
        chk("conta-foto: 2 with photo / 3 total", "2 con foto / 3 totali" in r.stdout, r.stdout)
        chk("conta-foto: 2 WebP files", "2 file WebP in lens-img/" in r.stdout, r.stdout)
        env = {k: v for k, v in os.environ.items() if k != "SENSORLENS_SITE"}
        r = subprocess.run([sys.executable, str(CONTA)], capture_output=True, text=True, env=env)
        chk("conta-foto without a site exits non-zero", r.returncode != 0, r.returncode)
    finally:
        shutil.rmtree(site, ignore_errors=True)


def test_photo_host(S):
    """Thumbnails only from https://media.rcefoto.com (parsed URL, not a substring match)."""
    good = ["https://media.rcefoto.com/a/b.jpg", "https://MEDIA.rcefoto.com/x.webp", "https://media.rcefoto.com:443/x.jpg"]
    bad = ["http://media.rcefoto.com/a.jpg", "https://media.rcefoto.com.evil.example/a.jpg",
           "https://evil.example/media.rcefoto.com/a.jpg", "https://media.rcefoto.com@evil.example/a.jpg",
           "https://user:pw@media.rcefoto.com/a.jpg", "https://media.rcefoto.com:8443/a.jpg",
           "//media.rcefoto.com/a.jpg", "https://xmedia.rcefoto.com/a.jpg", "", None, "https://[::1/a"]
    chk("server: is_photo_url accepts only https://media.rcefoto.com",
        all(S.is_photo_url(u) for u in good) and not [u for u in bad if S.is_photo_url(u)],
        [u for u in bad if S.is_photo_url(u)])
    chk("server: first_img rejects a host that only contains media.rcefoto.com",
        S.first_img('<img data-srcset="https://media.rcefoto.com.evil.example/a.jpg 400w">') == ""
        and S.first_img('<img data-srcset="https://media.rcefoto.com/ok.jpg 400w">') == "https://media.rcefoto.com/ok.jpg")
    with tempfile.TemporaryDirectory() as td:
        bank = S.ImgBank(os.path.join(td, "lens-img"), os.path.join(td, "src"), delay=0)
        bank.start([{"img_url": "https://media.rcefoto.com.evil.example/a.jpg"}, {"img_url": "http://media.rcefoto.com/b.jpg"}])
        chk("server: no thumbnail job for photos from other hosts", bank._th is None, bank._th)


def test_updater_suite():
    r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "test_updater.py")],
                       capture_output=True, text=True)
    chk("test_updater.py exits 0",
        r.returncode == 0 and "UPDATER FAIL 0" in (r.stdout + r.stderr),
        r.stdout + "\n" + r.stderr)


def test_no_host_specific_paths():
    import ipaddress
    import re
    for path in (SERVER_PY, UPDATER_PY, CONTA):
        t = path.read_text()
        homes = re.findall(r"/(?:home|Users)/\w+", t)
        lan = [ip for ip in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", t)
               if ipaddress.ip_address(ip).is_private and ip != "127.0.0.1"]
        chk(f"{path.name}: no hard-coded home directories or private addresses",
            not homes and not lan, (homes, lan))


def main() -> int:
    chk("sensorlens_web_server.py exists", SERVER_PY.is_file())
    chk("sensorlens_update.py exists", UPDATER_PY.is_file())
    S = load(SERVER_PY, "sensorlens_web_server_under_test")
    U = load(UPDATER_PY, "sensorlens_update_under_test")
    test_default_cache_dir(S, "server")
    test_default_cache_dir(U, "updater")
    test_default_site_dir(U)
    test_migrate_alert(U)
    test_ua_and_version(S)
    test_delay_env(S)
    test_server_cache_arg()
    test_server_http()
    test_conta_foto()
    test_photo_host(S)
    test_updater_suite()
    test_no_host_specific_paths()
    print(f"\nPASS {len(OK)}  FAIL {len(FAIL)}")
    for f in FAIL:
        print(" -", f)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
