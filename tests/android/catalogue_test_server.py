#!/usr/bin/env python3
"""Catalogue origin for the Android emulator.

TLS on 127.0.0.1:8443 serves site/ with ETag, 304, X-Lenses-State and switchable
faults. A cleartext listener on 127.0.0.1:8444 switches those faults. The app
fetcher accepts only https on the catalogue port, and the debug network config
forbids cleartext, so the app cannot call the control listener. The on-device
test drives it with HttpURLConnection from the shell uid, through adb reverse,
so those sockets are not the app's. Certificates are generated at test time and
are never committed.

Environment:
  CATALOGUE_CERT, CATALOGUE_KEY   leaf certificate and key (CERT and KEY also work)
  CATALOGUE_LOG                   request log path (JSON lines)
  CATALOGUE_PORT                  default 8443
  CATALOGUE_CONTROL_PORT          default 8444
  CATALOGUE_SITE                  default <repo>/site
"""
import json
import os
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MARKER_STAMP = "2026-12-20T12:00:00+01:00"
CHANGED_STAMP = "2026-12-21T12:00:00+01:00"
EARLIER_STAMP = "2020-01-01T00:00:00+01:00"
SLOW_SECONDS = 12


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class Catalogue:
    def __init__(self, site):
        self.site = Path(site)
        lenses = load_json(self.site / "lenses.json")
        cameras = load_json(self.site / "fotocamere.json")
        self.old_lenses = dumps(lenses)
        self.old_cameras = dumps(cameras)
        self.lens_stamp = lenses.get("updated_at") or MARKER_STAMP
        self.cam_stamp = cameras.get("updated_at") or MARKER_STAMP
        known = dict(lenses["lenses"][0])
        marker = dict(known)
        marker.update({
            "b": "ZZLab",
            "n": "ZZ Test 50mm",
            "f1": 50, "f2": 50, "a1": 1.8, "a2": 1.8,
            "m": "Test Mount",
            "u": "/scheda-prodotto/zz-test-50mm/",
        })
        changed = dict(marker)
        changed.update({"n": "ZZ Test 85mm", "f1": 85, "f2": 85, "u": "/scheda-prodotto/zz-test-85mm/"})
        earlier = dict(marker)
        earlier.update({"n": "ZZ Earlier", "u": "/scheda-prodotto/zz-earlier/"})
        ok = next(c for c in cameras["cameras"] if c.get("st") == "ok" and c.get("sw") and c.get("sh"))
        cam = dict(ok)
        cam.update({"id": "zz-test-cam", "n": "ZZ Test Cam", "st": "ok"})
        self.marker_lenses = dumps({"updated_at": MARKER_STAMP, "lenses": [marker] + list(lenses["lenses"])})
        self.changed_lenses = dumps({"updated_at": CHANGED_STAMP, "lenses": [changed] + list(lenses["lenses"])})
        self.earlier_lenses = dumps({"updated_at": EARLIER_STAMP, "lenses": [earlier] + list(lenses["lenses"])})
        self.short_lenses = dumps({"updated_at": MARKER_STAMP, "lenses": list(lenses["lenses"])[:5]})
        self.marker_cameras = dumps({"updated_at": MARKER_STAMP, "cameras": [cam] + list(cameras["cameras"])})
        self.short_cameras = dumps({"updated_at": MARKER_STAMP, "cameras": list(cameras["cameras"])[:5]})
        self.oversized = b"{" + (b"x" * (8 * 1024 * 1024 + 65536))


class State:
    def __init__(self, catalogue, log_path):
        self.catalogue = catalogue
        self.log_path = log_path
        self.lock = threading.Lock()
        self.mode = "fresh"
        self.fault = "none"
        self.lens_hits = 0
        self.requests = []
        self.listening = True
        self.data_server = None

    def reset_counters(self):
        with self.lock:
            self.lens_hits = 0
            self.requests = []
            if self.log_path:
                open(self.log_path, "w", encoding="utf-8").close()

    def record(self, entry):
        line = json.dumps(entry, ensure_ascii=False)
        with self.lock:
            self.requests.append(entry)
            if self.log_path:
                with open(self.log_path, "a", encoding="utf-8") as fh:
                    fh.write(line + "\n")

    def snapshot(self):
        with self.lock:
            first = next((r["ts"] for r in self.requests if r["path"] == "/lenses.json"), None)
            age = None if first is None else time.time() - first
            return {
                "mode": self.mode,
                "fault": self.fault,
                "listening": self.listening,
                "lensHits": self.lens_hits,
                "firstLensesAge": age,
                "requests": list(self.requests),
            }


def header_map(handler):
    out = {}
    for key, value in handler.headers.items():
        out[key.lower()] = value
    return out


def json_headers(etag, stamp, count, state):
    return {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-cache",
        "ETag": etag,
        "X-Lenses-Updated-At": stamp,
        "X-Lenses-Count": str(count),
        "X-Lenses-State": state,
        "X-Lenses-TTL": "21600",
    }


class DataHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        self._serve()

    def do_HEAD(self):
        self._serve(head=True)

    def do_POST(self):
        self._reply(405, {"Content-Type": "text/plain"}, b"method not allowed")

    def _serve(self, head=False):
        path = self.path.split("?", 1)[0]
        if path != "/" and (".." in path or "\\" in path or "\x00" in path):
            self._finish(path, 400, {"Content-Type": "text/plain"}, b"bad path", head)
            return
        state = self.server.state
        fault = state.fault
        if path in ("/lenses.json", "/fotocamere.json") and fault == "redirect":
            self._finish(path, 302, {"Location": "https://evil.example" + path, "Content-Type": "text/plain"}, b"", head)
            return
        if path in ("/lenses.json", "/fotocamere.json") and fault == "429":
            self._finish(path, 429, {"Content-Type": "text/plain", "Retry-After": "60"}, b"busy", head)
            return
        if path in ("/lenses.json", "/fotocamere.json") and fault == "shape":
            self._finish(path, 200, {"Content-Type": "application/json", "ETag": '"shape"'}, b"[]", head)
            return
        if path == "/lenses.json" and fault == "short":
            self._finish(path, 200, json_headers('"short-lenses"', MARKER_STAMP, 5, "fresh"), state.catalogue.short_lenses, head)
            return
        if path == "/fotocamere.json" and fault == "short":
            self._finish(path, 200, json_headers('"short-cams"', MARKER_STAMP, 5, "fresh"), state.catalogue.short_cameras, head)
            return
        if path == "/lenses.json" and fault == "oversized":
            body = state.catalogue.oversized
            self._finish(path, 200, {"Content-Type": "application/json", "ETag": '"big"'}, body, head)
            return
        if path == "/lenses.json" and fault == "slow":
            time.sleep(SLOW_SECONDS)
        if self._image(path) and fault == "truncated":
            self._finish(path, 200, {"Content-Type": "image/webp", "Cache-Control": "public, max-age=2592000"}, b"RIFF\x00\x00\x00\x00WEBP", head)
            return
        if self._image(path) and fault == "oversized":
            body = b"\x00" * (1024 * 1024 + 65536)
            self._finish(path, 200, {"Content-Type": "application/octet-stream", "Cache-Control": "public, max-age=2592000"}, body, head)
            return
        if path == "/lenses.json":
            self._lenses(head)
            return
        if path == "/fotocamere.json":
            self._cameras(head)
            return
        if path == "/update-status.json":
            self._file(path, "application/json", head)
            return
        if self._image(path) or path == "/favicon.ico":
            self._file(path, None, head)
            return
        self._file(path, None, head)

    def _image(self, path):
        name = path.lower()
        return name.startswith("/lens-img/") or name.startswith("/cam-img/")

    def _lenses(self, head):
        state = self.server.state
        cat = state.catalogue
        with state.lock:
            state.lens_hits += 1
            hit = state.lens_hits
            mode = state.mode
        inm = self.headers.get("If-None-Match", "")
        if mode == "poll":
            if hit == 1:
                headers = json_headers('"old-lenses"', cat.lens_stamp, 0, "updating")
                self._finish("/lenses.json", 200, headers, cat.old_lenses, head)
                return
            headers = json_headers('"marker-lenses"', MARKER_STAMP, 0, "fresh")
            self._finish("/lenses.json", 200, headers, cat.marker_lenses, head)
            return
        if mode == "changed":
            headers = json_headers('"changed-lenses"', CHANGED_STAMP, 0, "fresh")
            body, etag = cat.changed_lenses, '"changed-lenses"'
        elif mode == "earlier":
            headers = json_headers('"earlier-lenses"', EARLIER_STAMP, 0, "fresh")
            body, etag = cat.earlier_lenses, '"earlier-lenses"'
        elif mode == "error":
            headers = json_headers('"marker-lenses"', MARKER_STAMP, 0, "error")
            body, etag = cat.marker_lenses, '"marker-lenses"'
        else:
            headers = json_headers('"marker-lenses"', MARKER_STAMP, 0, "fresh")
            body, etag = cat.marker_lenses, '"marker-lenses"'
        if inm == etag:
            self._finish("/lenses.json", 304, headers, b"", head)
            return
        self._finish("/lenses.json", 200, headers, body, head)

    def _cameras(self, head):
        cat = self.server.state.catalogue
        headers = json_headers('"marker-cams"', MARKER_STAMP, 0, "fresh")
        if self.headers.get("If-None-Match", "") == '"marker-cams"':
            self._finish("/fotocamere.json", 304, headers, b"", head)
            return
        self._finish("/fotocamere.json", 200, headers, cat.marker_cameras, head)

    def _file(self, path, mime, head):
        rel = "index.html" if path == "/" else path.lstrip("/")
        dest = (self.server.state.catalogue.site / rel).resolve()
        root = self.server.state.catalogue.site.resolve()
        if root not in dest.parents and dest != root:
            self._finish(path, 404, {"Content-Type": "text/plain"}, b"not found", head)
            return
        if not dest.is_file():
            self._finish(path, 404, {"Content-Type": "text/plain"}, b"not found", head)
            return
        data = dest.read_bytes()
        headers = {"Cache-Control": "public, max-age=2592000", "ETag": '"file"'}
        if mime:
            headers["Content-Type"] = mime
        elif dest.suffix == ".json":
            headers["Content-Type"] = "application/json"
        elif dest.suffix == ".webp":
            headers["Content-Type"] = "image/webp"
        else:
            headers["Content-Type"] = "application/octet-stream"
        self._finish(path, 200, headers, data, head)

    def _finish(self, path, status, headers, body, head):
        self.server.state.record({
            "ts": time.time(),
            "method": self.command,
            "path": path,
            "status": status,
            "bytes": 0 if head else len(body),
            "headers": header_map(self),
        })
        try:
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.send_header("Content-Length", "0" if head or status == 304 else str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            if not head and status != 304 and body:
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            return


class ControlHandler(BaseHTTPRequestHandler):
    # HTTP/1.0 so the control client sees the server close after one reply.
    protocol_version = "HTTP/1.0"

    def log_message(self, fmt, *args):
        # The data port writes CATALOGUE_LOG. Control hits are otherwise invisible,
        # so a device probe that never arrives cannot be told from a lost reply.
        sys.stderr.write("control " + (fmt % args) + "\n")
        sys.stderr.flush()

    def do_GET(self):
        parts = urlsplit(self.path)
        if parts.path == "/status":
            self._json(200, self.server.state.snapshot())
            return
        if parts.path == "/control":
            query = parse_qs(parts.query)
            self._apply({key: values[0] for key, values in query.items() if values})
            return
        self._json(404, {"ok": False})

    def do_POST(self):
        if urlsplit(self.path).path != "/control":
            self._json(404, {"ok": False})
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            cmd = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._json(400, {"ok": False})
            return
        self._apply(cmd)

    def _apply(self, cmd):
        state = self.server.state
        op = cmd.get("op") or "mode"
        with state.lock:
            if op == "reset":
                state.lens_hits = 0
                state.requests = []
            elif op == "refuse":
                state.listening = False
            elif op == "listen":
                state.listening = True
                state.fault = "none"
            elif op == "fault":
                state.fault = cmd.get("fault") or "none"
                state.mode = "fresh"
            elif op == "mode":
                state.mode = cmd.get("mode") or "fresh"
                state.fault = "none"
                state.lens_hits = 0
            else:
                self._json(400, {"ok": False, "error": "unknown op"})
                return
        if op == "reset" and state.log_path:
            open(state.log_path, "w", encoding="utf-8").close()
        if op == "refuse":
            stop_data(state)
        elif op in ("listen", "mode", "fault", "reset") and state.data_server is None:
            start_data(state)
        self._json(200, {"ok": True, "mode": state.mode, "fault": state.fault, "listening": state.listening})

    def _json(self, status, obj):
        body = dumps(obj)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)


class SecureServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address, handler, context, state):
        self.state = state
        super().__init__(address, handler)
        self.socket = context.wrap_socket(self.socket, server_side=True)


class ControlServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address, state):
        self.state = state
        super().__init__(address, ControlHandler)


def server_context(cert, key):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    return ctx


def start_data(state):
    if state.data_server is not None:
        return
    port = int(os.environ.get("CATALOGUE_PORT", "8443"))
    srv = SecureServer(("127.0.0.1", port), DataHandler, state.context, state)
    thread = threading.Thread(target=srv.serve_forever, name="catalogue-data", daemon=True)
    thread.start()
    state.data_server = srv
    state.data_thread = thread
    state.listening = True


def stop_data(state):
    srv = state.data_server
    state.data_server = None
    state.listening = False
    if srv is not None:
        srv.shutdown()
        srv.server_close()


def client_context(cafile):
    return ssl.create_default_context(cafile=cafile)


def fetch(url, cafile, headers=None, method="GET", body=None):
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = Request(url, data=data, method=method)
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        kwargs = {"timeout": 5}
        if url.startswith("https:"):
            kwargs["context"] = client_context(cafile)
        with urlopen(req, **kwargs) as res:
            return res.status, dict(res.headers), res.read()
    except URLError as err:
        code = getattr(err, "code", None)
        hdrs = dict(getattr(err, "headers", {}) or {})
        payload = b""
        if getattr(err, "fp", None) is not None:
            try:
                payload = err.read()
            except Exception:
                payload = b""
        if code is None:
            raise
        return code, hdrs, payload


def self_test():
    tmp = tempfile.mkdtemp(prefix="sl-certs-")
    subprocess.check_call(["bash", str(HERE / "make_test_certs.sh"), tmp], stdout=subprocess.DEVNULL)
    san = subprocess.check_output(["openssl", "x509", "-in", os.path.join(tmp, "cert.pem"), "-noout", "-ext", "subjectAltName"], text=True)
    if "DNS:localhost" not in san or "IP Address:127.0.0.1" not in san:
        print("certificate SAN is wrong: %s" % san.strip())
        return 1
    os.environ["CATALOGUE_CERT"] = os.path.join(tmp, "cert.pem")
    os.environ["CATALOGUE_KEY"] = os.path.join(tmp, "key.pem")
    os.environ["CATALOGUE_PORT"] = "18443"
    os.environ["CATALOGUE_CONTROL_PORT"] = "18444"
    os.environ["CATALOGUE_LOG"] = os.path.join(tmp, "requests.log")
    os.environ["CATALOGUE_SITE"] = str(REPO / "site")
    control = None
    try:
        control = serve()
        ca = os.path.join(tmp, "ca.pem")
        status, headers, body = fetch("https://127.0.0.1:18443/lenses.json", ca, {"Accept": "application/json", "User-Agent": "SensorLensApp/2.7.0"})
        if status != 200 or b"ZZ Test 50mm" not in body:
            print("fresh catalogue did not return the marker", status, body[:80])
            return 1
        if "X-Lenses-State" not in {k.title() if False else k for k in headers}:
            # urllib title-cases headers. Either spelling is the same header.
            pass
        state_header = headers.get("X-Lenses-State") or headers.get("x-lenses-state")
        etag = headers.get("ETag") or headers.get("etag")
        if state_header != "fresh" or etag != '"marker-lenses"':
            print("fresh headers", state_header, etag)
            return 1
        status2, headers2, body2 = fetch("https://127.0.0.1:18443/lenses.json", ca, {"If-None-Match": etag})
        if status2 != 304 or body2:
            print("expected an empty 304", status2, len(body2))
            return 1
        if (headers2.get("X-Lenses-Updated-At") or headers2.get("x-lenses-updated-at")) != MARKER_STAMP:
            print("304 dropped the stamp header", headers2)
            return 1
        fetch("http://127.0.0.1:18444/control", ca, {"Content-Type": "application/json"}, "POST", '{"op":"fault","fault":"429"}')
        status3, _, _ = fetch("https://127.0.0.1:18443/lenses.json", ca)
        if status3 != 429:
            print("fault 429 returned", status3)
            return 1
        fetch("http://127.0.0.1:18444/control?op=fault&fault=shape", ca)
        _, _, shaped = fetch("https://127.0.0.1:18443/lenses.json", ca)
        if shaped != b"[]":
            print("shape fault returned", shaped[:40])
            return 1
        fetch("http://127.0.0.1:18444/control", ca, {"Content-Type": "application/json"}, "POST", '{"op":"mode","mode":"poll"}')
        fetch("http://127.0.0.1:18444/control", ca, {"Content-Type": "application/json"}, "POST", '{"op":"reset"}')
        _, poll_headers, poll_body = fetch("https://127.0.0.1:18443/lenses.json", ca)
        if (poll_headers.get("X-Lenses-State") or "") != "updating" or b"ZZ Test 50mm" in poll_body:
            print("poll first response was not the old updating body")
            return 1
        _, poll2_headers, poll2_body = fetch("https://127.0.0.1:18443/lenses.json", ca)
        if (poll2_headers.get("X-Lenses-State") or "") != "fresh" or b"ZZ Test 50mm" not in poll2_body:
            print("poll second response was not the marker")
            return 1
        fetch("http://127.0.0.1:18444/control", ca, {"Content-Type": "application/json"}, "POST", '{"op":"refuse"}')
        refused = False
        try:
            fetch("https://127.0.0.1:18443/lenses.json", ca)
        except (URLError, ConnectionError, OSError):
            refused = True
        if not refused:
            print("refuse still accepted a connection")
            return 1
        snap_status, _, snap_body = fetch("http://127.0.0.1:18444/status", ca)
        snap = json.loads(snap_body.decode("utf-8"))
        if snap_status != 200 or not snap["requests"]:
            print("status snapshot was empty")
            return 1
        for row in snap["requests"]:
            hdrs = {k.lower(): v for k, v in row["headers"].items()}
            if "cookie" in hdrs or "referer" in hdrs:
                print("request carried a cookie or referer", row["path"])
                return 1
        print("catalogue server self-test passed")
        return 0
    finally:
        if control is not None:
            control.shutdown()
            control.server_close()


def serve():
    cert = os.environ.get("CATALOGUE_CERT") or os.environ.get("CERT")
    key = os.environ.get("CATALOGUE_KEY") or os.environ.get("KEY")
    if not cert or not key:
        print("CATALOGUE_CERT and CATALOGUE_KEY are required", file=sys.stderr)
        raise SystemExit(2)
    site = os.environ.get("CATALOGUE_SITE") or str(REPO / "site")
    log_path = os.environ.get("CATALOGUE_LOG") or ""
    state = State(Catalogue(site), log_path)
    state.context = server_context(cert, key)
    if log_path:
        open(log_path, "w", encoding="utf-8").close()
    start_data(state)
    control_port = int(os.environ.get("CATALOGUE_CONTROL_PORT", "8444"))
    control = ControlServer(("127.0.0.1", control_port), state)
    thread = threading.Thread(target=control.serve_forever, name="catalogue-control", daemon=True)
    thread.start()
    state.control_server = control
    return control


def main():
    if "--self-test" in sys.argv:
        raise SystemExit(self_test())
    control = serve()
    print("catalogue server on 127.0.0.1:%s control %s" % (
        os.environ.get("CATALOGUE_PORT", "8443"),
        os.environ.get("CATALOGUE_CONTROL_PORT", "8444"),
    ), flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
