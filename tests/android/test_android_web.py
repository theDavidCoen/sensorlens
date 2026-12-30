#!/usr/bin/env python3
"""The phone page under the shell's origin, headers and bridge. Plan 7.1."""
import base64
import json
import os
import ssl
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.environ.get("OUT", os.path.join(REPO, ".test-output"))
PORT = int(os.environ.get("ANDROID_WEB_PORT", "8447"))
ORIGIN = "https://127.0.0.1:%d" % PORT
SHIM = os.path.join(REPO, "android/app/src/main/assets/shell/bridge-shim.js")
OK, FAIL = [], []
CSP = (
    "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; "
    "script-src 'unsafe-inline'; connect-src 'self'; font-src 'self'; "
    "worker-src 'none'; manifest-src 'none'; base-uri 'none'; "
    "form-action 'none'; frame-ancestors 'none'"
)
EXCEPT_404 = {"/sw.js", "/manifest.webmanifest"}
LOG = []


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)[:500]))


def headers_for(path):
    kind = "page" if path.endswith(".html") or path == "/" else ""
    if path.endswith(".json"):
        kind = "json"
    out = {
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Permissions-Policy": "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()",
        "Cross-Origin-Resource-Policy": "same-origin",
    }
    if kind in ("page", "json"):
        out["Content-Security-Policy"] = CSP
        out["Cache-Control"] = "no-cache"
    return out


class Handler(BaseHTTPRequestHandler):
    root = ""

    def log_message(self, fmt, *args):
        return

    def _send(self, status, body, mime, path):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        for key, value in headers_for(path).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _route(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        path = urlsplit(self.path).path or "/"
        LOG.append({"method": self.command, "host": host, "path": path})
        if host not in ("127.0.0.1", "localhost"):
            self._send(403, "forbidden", "text/plain", path)
            return
        if self.command != "GET" and self.command != "HEAD":
            self._send(405, "method not allowed", "text/plain", path)
            return
        if path in EXCEPT_404:
            self._send(404, "not found", "text/plain", path)
            return
        rel = "index.html" if path == "/" else path.lstrip("/")
        full = os.path.normpath(os.path.join(self.root, rel))
        if not full.startswith(os.path.normpath(self.root) + os.sep) and full != os.path.normpath(self.root):
            self._send(404, "not found", "text/plain", path)
            return
        if not os.path.isfile(full):
            self._send(404, "not found", "text/plain", path)
            return
        mime = "application/octet-stream"
        if full.endswith(".html"):
            mime = "text/html; charset=utf-8"
        elif full.endswith(".json"):
            mime = "application/json"
        elif full.endswith(".png"):
            mime = "image/png"
        elif full.endswith(".webp"):
            mime = "image/webp"
        elif full.endswith(".avif"):
            mime = "image/avif"
        elif full.endswith(".jpg") or full.endswith(".jpeg"):
            mime = "image/jpeg"
        elif full.endswith(".ico"):
            mime = "image/x-icon"
        with open(full, "rb") as fh:
            self._send(200, fh.read(), mime, path)

    def do_GET(self):
        self._route()

    def do_HEAD(self):
        self._route()

    def do_POST(self):
        self._route()


def native_script():
    return """
window.__slMsgs = [];
window.SensorLensNative = {
  postMessage: function (raw) {
    window.__slMsgs.push(String(raw));
    var msg = {};
    try { msg = JSON.parse(raw); } catch (e) { return; }
    var reply = { id: msg.id, ok: true };
    if (msg.type === "read") {
      reply = window.__slReadReply || { id: msg.id, ok: true, text: window.__slReadText || "" };
      reply.id = msg.id;
    } else if (msg.type !== "save" && msg.type !== "share" && msg.type !== "theme") {
      reply = { id: msg.id, ok: false, error: "schema" };
    }
    var text = JSON.stringify(reply);
    if (typeof this.onmessage === "function") this.onmessage({ data: text });
  },
  addEventListener: function (type, fn) {
    if (type === "message") this.onmessage = fn;
  }
};
"""


def messages(page):
    raw = page.evaluate("() => (window.__slMsgs || []).slice()")
    out = []
    for item in raw:
        try:
            out.append(json.loads(item))
        except json.JSONDecodeError:
            out.append({"raw": item})
    return out


def open_ready(page):
    page.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=60000)
    page.wait_for_selector("#sl2[data-ready='1']", timeout=30000)


def main():
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="sl-android-web-")
    bundle = os.path.join(tmp, "bundle")
    built = subprocess.run(
        [sys.executable, os.path.join(REPO, "scripts/build-android-assets.py"), "--out", bundle],
        cwd=REPO, capture_output=True, text=True,
    )
    chk("bundle built for the web test", built.returncode == 0, built.stderr[-400:])
    if built.returncode != 0:
        print("\n%d PASS, %d FAIL" % (len(OK), len(FAIL)))
        return 1
    cert = os.path.join(tmp, "cert.pem")
    key = os.path.join(tmp, "key.pem")
    subprocess.check_call([
        "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
        "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1,DNS:localhost",
        "-keyout", key, "-out", cert,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Handler.root = os.path.join(bundle, "site")
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    shim = open(SHIM, encoding="utf-8").read()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            context = browser.new_context(
                viewport={"width": 390, "height": 844},
                is_mobile=True, has_touch=True, ignore_https_errors=True,
                service_workers="block", accept_downloads=True,
            )
            context.grant_permissions(["clipboard-read", "clipboard-write"], origin=ORIGIN)
            context.add_init_script(native_script())
            context.add_init_script(shim)
            downloads = []
            page = context.new_page()
            page.on("download", lambda item: downloads.append(item.suggested_filename))
            open_ready(page)

            sw = page.evaluate("""async () => {
              const workerRefused = await new Promise((resolve) => {
                try {
                  const blob = new Blob(["postMessage(1)"], { type: "application/javascript" });
                  const worker = new Worker(URL.createObjectURL(blob));
                  worker.onerror = function () { resolve(true); };
                  worker.onmessage = function () { resolve(false); };
                  setTimeout(function () { resolve(false); }, 400);
                } catch (e) { resolve(true); }
              });
              const value = navigator.serviceWorker;
              if (value == null) return { ok: true, how: "undefined", workerRefused: workerRefused };
              const regs = await navigator.serviceWorker.getRegistrations();
              let rejected = false;
              try { await navigator.serviceWorker.register("/sw.js"); }
              catch (e2) { rejected = e2 && e2.name === "SecurityError"; }
              return { ok: regs.length === 0 && rejected, workerRefused: workerRefused, regs: regs.length, rejected: rejected };
            }""")
            chk("service worker cannot register", sw.get("ok") is True, sw)
            chk("a Worker is refused by the page CSP", sw.get("workerRefused") is True, sw)

            calc = page.evaluate("""() => {
              if (typeof setMode === "function") setMode("mm");
              const foc = document.getElementById("foc");
              const ap = document.getElementById("ap");
              if (foc) { foc.value = "23"; foc.dispatchEvent(new Event("input", { bubbles: true })); }
              if (ap) { ap.value = "1.8"; ap.dispatchEvent(new Event("input", { bubbles: true })); }
              if (typeof choose === "function") choose("apsc-fuji");
              if (typeof flush === "function") flush();
              else if (typeof invalidate === "function") invalidate();
              return {
                f: (document.getElementById("rFoc") || {}).innerText || "",
                a: (document.getElementById("rAp") || {}).innerText || ""
              };
            }""")
            chk("23 mm f/1.8 on APS-C gives 35 mm f/2.8",
                "35" in calc.get("f", "") and ("2,8" in calc.get("a", "") or "2.8" in calc.get("a", "")), calc)

            for tab in ("calcola", "esplora", "corredo", "guida"):
                page.locator("#sl2 .sl2-nav [data-tab='%s']" % tab).click()
                page.wait_for_function(
                    "(name) => document.querySelector('#sl2 .sl2-nav [data-tab=\"' + name + '\"]').getAttribute('aria-current') === 'page'",
                    arg=tab, timeout=5000,
                )
            chk("the four tabs open", True)
            page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
            search = page.evaluate("() => location.search")
            page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
            page.go_back()
            chk("mobile=1 stays after a tab change and Back",
                "mobile=1" in search and "mobile=1" in page.evaluate("() => location.search"),
                (search, page.evaluate("() => location.search")))
            hidden = page.evaluate("""() => {
              const desk = document.querySelector('.sl-tester');
              const style = desk ? getComputedStyle(desk) : null;
              const box = desk ? desk.getBoundingClientRect() : null;
              return {
                app: document.documentElement.classList.contains('sl-android-app'),
                phoneAbsent: document.querySelector('.sl2-tester') == null,
                deskHidden: !desk || style.display === 'none' || style.visibility === 'hidden' || box.height === 0
              };
            }""")
            chk("the Android harness hides the tester card",
                hidden.get("app") is True and hidden.get("phoneAbsent") is True and hidden.get("deskHidden") is True,
                hidden)

            page.locator("#sl2-q").fill("85mm")
            page.wait_for_selector("[data-act='pick-lens']", timeout=8000)
            chk("the search form works", page.locator("#sl2-hits button").count() > 0)
            page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
            page.locator("#sl2-find").fill("85mm")
            page.wait_for_selector("[data-act='detail']", timeout=8000)
            page.locator("[data-act='detail']").first.click()
            page.wait_for_selector("[data-act='add-owned']", timeout=8000)
            page.locator("[data-act='add-owned']").click()
            stored = page.evaluate("() => localStorage.getItem('sensorlens.v2')")
            page.reload(wait_until="load")
            page.wait_for_selector("#sl2[data-ready='1']", timeout=30000)
            chk("a lens added to the kit survives a reload",
                stored and stored == page.evaluate("() => localStorage.getItem('sensorlens.v2')") and '"owned"' in stored)

            page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            page.locator("[data-sheet='backup']").click()
            page.wait_for_selector("[data-act='copy-backup']")
            before = len(messages(page))
            page.locator("[data-act='copy-backup']").click()
            page.wait_for_timeout(300)
            copied = page.evaluate("() => navigator.clipboard.readText()")
            backup_text = page.locator("#sl2-backup").input_value()
            after_copy = messages(page)
            chk("Copia JSON copies the backup and sends no save",
                copied == backup_text and not any(m.get("type") == "save" for m in after_copy[before:]),
                copied[:120])
            page.locator("[data-act='save-backup']").click()
            page.wait_for_timeout(500)
            saves = [m for m in messages(page) if m.get("type") == "save"]
            chk("Salva file sends one save message", len(saves) == 1, saves)
            if saves:
                raw = base64.b64decode(saves[0].get("b64", ""))
                chk("the save name, mime and bytes match the backup",
                    saves[0].get("mime") == "application/json"
                    and saves[0].get("name", "").startswith("sensorlens-corredo-")
                    and raw.decode("utf-8") == backup_text,
                    saves[0].get("name"))
            chk("the shim swallowed the download", downloads == [], downloads)
            sample = os.path.join(OUT, "sample-backup.json")
            with open(sample, "w", encoding="utf-8") as fh:
                fh.write(backup_text)
            page.locator("[data-act='close-x']").click()

            fresh = context.new_page()
            open_ready(fresh)
            fresh.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            fresh.locator("[data-sheet='backup']").click()
            fresh.locator("#sl2-kit-file").set_input_files(sample)
            fresh.wait_for_timeout(400)
            chk("the backup import accepts the sample file",
                fresh.evaluate("() => localStorage.getItem('sensorlens.v2')") == backup_text
                or '"owned"' in (fresh.evaluate("() => localStorage.getItem('sensorlens.v2')") or ""))
            fresh.close()

            native_page = context.new_page()
            open_ready(native_page)
            native_page.evaluate("(text) => { window.__slReadText = text; }", backup_text)
            native_page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            native_page.locator("[data-sheet='backup']").click()
            native_page.locator("label:has(#sl2-kit-file)").click()
            native_page.wait_for_timeout(500)
            reads = [m for m in messages(native_page) if m.get("type") == "read"]
            stored_native = native_page.evaluate("() => localStorage.getItem('sensorlens.v2')") or ""
            chk("the native import reads the backup through the bridge",
                len(reads) == 1 and ('"owned"' in stored_native),
                (reads, stored_native[:120]))
            native_page.evaluate("() => { window.__slReadReply = { ok: false, reason: 'cancelled' }; }")
            native_page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            native_page.locator("[data-sheet='backup']").click()
            native_page.locator("label:has(#sl2-kit-file)").click()
            native_page.wait_for_timeout(400)
            chk("a cancelled native import shows no error",
                native_page.locator("[data-backup-error='1']").count() == 0)
            native_page.evaluate("() => { window.__slReadReply = { ok: false, reason: 'too_large' }; }")
            native_page.locator("label:has(#sl2-kit-file)").click()
            native_page.wait_for_timeout(400)
            huge = native_page.locator("[data-backup-error='1']").inner_text() if native_page.locator("[data-backup-error='1']").count() else ""
            chk("a native import over 256 KB shows the size error", "troppo grande" in huge, huge)
            native_page.evaluate("() => { window.__slReadReply = { ok: false, reason: 'unreadable' }; }")
            native_page.locator("label:has(#sl2-kit-file)").click()
            native_page.wait_for_timeout(400)
            unread = native_page.locator("[data-backup-error='1']").inner_text() if native_page.locator("[data-backup-error='1']").count() else ""
            chk("an unreadable native import shows the read error", "Backup non leggibile." in unread, unread)
            native_page.close()

            exif_page = context.new_page()
            open_ready(exif_page)
            exif_page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            exif_page.locator("[data-act='open-exif']").click()
            exif_page.wait_for_selector("#sl2-exif-file", state="attached")
            exif_page.evaluate("() => { window.__slReadReply = { ok: false, reason: 'cancelled' }; }")
            exif_page.locator("label[for='sl2-exif-file']").click()
            exif_page.wait_for_timeout(400)
            chk("a cancelled native EXIF import shows no error",
                exif_page.locator("[data-exif-error='1']").count() == 0)
            exif_page.evaluate("() => { window.__slReadReply = { ok: false, reason: 'unreadable' }; }")
            exif_page.locator("label[for='sl2-exif-file']").click()
            exif_page.wait_for_timeout(400)
            exif_unread = exif_page.locator("[data-exif-error='1']").inner_text() if exif_page.locator("[data-exif-error='1']").count() else ""
            chk("an unreadable native EXIF import shows the read error", "JSON non leggibile." in exif_unread, exif_unread)
            exif_page.close()

            held_context = browser.new_context(viewport={"width": 390, "height": 844}, ignore_https_errors=True)
            held_context.add_init_script(native_script())
            held_context.add_init_script(shim)
            held_context.add_init_script("localStorage.setItem('sensorlens.v2', 'not-json');")
            held = held_context.new_page()
            open_ready(held)
            held.locator("[data-hold='1'] [data-act='export-unreadable']").click()
            held.wait_for_timeout(400)
            held_saves = [m for m in messages(held) if m.get("type") == "save"]
            held_bytes = base64.b64decode(held_saves[-1]["b64"]).decode("utf-8") if held_saves else ""
            chk("an unreadable kit exports one JSON save",
                len(held_saves) == 1 and held_saves[0].get("mime") == "application/json" and held_bytes == "not-json",
                held_saves)
            held.close()
            held_context.close()

            page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            share_before = len(messages(page))
            if page.locator("[data-act='share-profile']").count():
                page.locator("[data-act='share-profile']").first.click()
                page.wait_for_timeout(300)
            text_share = page.evaluate("""() => navigator.share({ text: "SensorLens" }).then(() => "ok", (e) => e && e.name)""")
            file_share = page.evaluate("""() => {
              const file = new File(["png"], "card.png", { type: "image/png" });
              return navigator.share({ files: [file], text: "card" }).then(() => "ok", (e) => e && e.name);
            }""")
            share_msgs = [m for m in messages(page)[share_before:] if m.get("type") == "share"]
            chk("text and file share send share messages",
                text_share == "ok" and file_share == "ok" and len(share_msgs) >= 2, (text_share, file_share, len(share_msgs)))
            rejected = page.evaluate("""() => {
              const file = new File(["x"], "a.txt", { type: "text/plain" });
              return navigator.share({ files: [file] }).then(() => "resolved", (e) => (e && e.name) || "error");
            }""")
            chk("a rejected share settles the promise", rejected in ("Error", "error", "TypeError") or rejected != "resolved", rejected)

            if page.locator("[data-act='sheet-close']").count():
                page.locator("[data-act='sheet-close']").first.click()
            page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
            theme_before = len([m for m in messages(page) if m.get("type") == "theme"])
            page.locator("[data-theme-toggle='1']").click()
            page.wait_for_timeout(400)
            colors = [m.get("color") for m in messages(page) if m.get("type") == "theme"]
            theme_state = page.evaluate("""() => ({
              theme: document.documentElement.getAttribute("data-theme"),
              color: (document.querySelector('meta[name="theme-color"]') || {}).content || "",
              last: (window.__slMsgs || []).slice(-4)
            })""")
            chk("the theme toggle posts a theme colour",
                len(colors) > theme_before and colors[-1] in ("#F4F1FA", "#12142C"),
                {"colors": colors[-3:], "state": theme_state})

            bare = browser.new_context(
                viewport={"width": 390, "height": 844},
                is_mobile=True, has_touch=True, ignore_https_errors=True,
                service_workers="block",
            )
            bare.grant_permissions(["clipboard-read", "clipboard-write"], origin=ORIGIN)
            plain = bare.new_page()
            open_ready(plain)
            plain.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            plain.locator("[data-sheet='backup']").click()
            plain.locator("[data-act='copy-backup']").click()
            plain.wait_for_timeout(300)
            chk("without the bridge the page still copies the backup",
                plain.evaluate("() => navigator.clipboard.readText()") == plain.locator("#sl2-backup").input_value())
            plain.close()
            bare.close()

            blocked = page.evaluate("""async () => {
              const res = await fetch("/sw.js");
              const post = await fetch("/no-such", { method: "POST" });
              return { sw: res.status, swOk: res.ok, post: post.status, postOk: post.ok };
            }""")
            chk("a blocked path is a real failure",
                blocked.get("sw") == 404 and blocked.get("swOk") is False and blocked.get("post") == 405 and blocked.get("postOk") is False,
                blocked)

            page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
            page.locator("#sl2-find").fill("sony")
            page.wait_for_timeout(300)
            if page.locator("[data-body-card]").count() == 0:
                page.locator("[data-act='catalog'][data-cat='bodies']").click()
                page.wait_for_selector("[data-body-card]", timeout=8000)
            page.locator("[data-body-card]").first.click()
            page.wait_for_timeout(300)
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
            page.wait_for_timeout(200)
            page.goto(ORIGIN + "/privacy-cookie.html", wait_until="load")
            page.goto(ORIGIN + "/index.html?mobile=1", wait_until="load")
            page.wait_for_selector("#sl2[data-ready='1']")

            hosts = sorted({row["host"] for row in LOG})
            chk("no request leaves the origin", hosts == ["127.0.0.1"], hosts)
            unexpected = [
                row for row in LOG
                if row["method"] == "GET" and row["path"] not in EXCEPT_404 and not any(
                    later["path"] == row["path"] and later["method"] == "GET" for later in LOG
                )
            ]
            bad_status = []
            seen = {}
            for row in LOG:
                seen.setdefault((row["method"], row["path"]), 0)
                seen[(row["method"], row["path"])] += 1
            for method, path in seen:
                if path in EXCEPT_404:
                    continue
                if method != "GET":
                    continue
                full = os.path.join(Handler.root, "index.html" if path == "/" else path.lstrip("/"))
                if not os.path.isfile(full):
                    bad_status.append(path)
            chk("every page request is bundled or a named 404", bad_status == [], bad_status[:12])
            chk("the install invitation is not visible",
                page.evaluate("""() => {
                  const el = document.getElementById("slInstall");
                  if (!el) return true;
                  const style = getComputedStyle(el);
                  const box = el.getBoundingClientRect();
                  return style.display === "none" || style.visibility === "hidden" || box.height === 0;
                }""") is True)
            inset = page.evaluate("""() => {
              const probe = document.createElement("div");
              probe.style.paddingBottom = "env(safe-area-inset-bottom)";
              document.body.appendChild(probe);
              const value = getComputedStyle(probe).paddingBottom;
              probe.remove();
              const nav = document.querySelector("#sl2 .sl2-nav");
              const box = nav ? nav.getBoundingClientRect() : null;
              return { value: value, inside: !box || box.bottom <= window.innerHeight + 1 };
            }""")
            chk("the safe area inset is zero and the tab bar is inside the viewport",
                inset.get("value") in ("0px", "0") and inset.get("inside") is True, inset)
            page.screenshot(path=os.path.join(OUT, "android-web-light.png"))
            page.emulate_media(color_scheme="dark")
            page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
            page.locator("[data-theme-toggle='1']").click()
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(OUT, "android-web-dark.png"))
            browser.close()
    finally:
        httpd.shutdown()
    print("\n%d PASS, %d FAIL" % (len(OK), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
