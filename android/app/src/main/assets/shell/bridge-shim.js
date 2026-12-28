(function () {
  var ALLOWED = {
    "application/json": 1,
    "image/png": 1,
    "image/jpeg": 1,
    "image/webp": 1
  };
  var blobs = {};
  var seq = 1;
  var pending = {};

  function noWorker() {
    try {
      var proto = Navigator.prototype;
      var desc = Object.getOwnPropertyDescriptor(proto, "serviceWorker");
      if (desc && desc.configurable) {
        Object.defineProperty(proto, "serviceWorker", {
          get: function () { return undefined; },
          configurable: true
        });
      }
    } catch (e) {}
    try {
      if (typeof ServiceWorkerContainer !== "undefined" && ServiceWorkerContainer.prototype) {
        ServiceWorkerContainer.prototype.register = function () {
          return Promise.reject(new DOMException("service worker blocked", "SecurityError"));
        };
      }
    } catch (e2) {}
  }
  noWorker();

  var realCreate = URL.createObjectURL;
  URL.createObjectURL = function (obj) {
    var url = realCreate.call(URL, obj);
    if (obj && typeof Blob !== "undefined" && obj instanceof Blob) blobs[url] = obj;
    return url;
  };
  var realRevoke = URL.revokeObjectURL;
  URL.revokeObjectURL = function (url) {
    delete blobs[url];
    return realRevoke.call(URL, url);
  };

  function take(id, msg) {
    var fn = pending[id];
    if (!fn) return;
    delete pending[id];
    fn(msg);
  }

  function wait(id, ms) {
    return new Promise(function (resolve, reject) {
      var timer = setTimeout(function () {
        delete pending[id];
        reject(new Error("timeout"));
      }, ms || 30000);
      pending[id] = function (msg) {
        clearTimeout(timer);
        if (msg && msg.ok) resolve(msg);
        else if (msg && (msg.error === "cancel" || msg.error === "abort")) {
          reject(new DOMException("aborted", "AbortError"));
        } else reject(new Error((msg && msg.error) || "error"));
      };
    });
  }

  function waitRead(id) {
    return new Promise(function (resolve) {
      var timer = setTimeout(function () {
        delete pending[id];
        resolve({ id: id, ok: false, reason: "unreadable" });
      }, 120000);
      pending[id] = function (msg) {
        clearTimeout(timer);
        if (msg && msg.ok) resolve({ id: id, ok: true, text: String(msg.text || "") });
        else resolve({
          id: id,
          ok: false,
          reason: (msg && msg.reason) || "unreadable"
        });
      };
    });
  }

  function send(obj) {
    var id = String(seq++);
    obj.id = id;
    var promise = wait(id);
    var native = window.SensorLensNative;
    if (native && native.postMessage) native.postMessage(JSON.stringify(obj));
    else take(id, { id: id, ok: false, error: "schema" });
    return promise;
  }

  window.SensorLensReadFile = function () {
    var id = String(seq++);
    var promise = waitRead(id);
    var native = window.SensorLensNative;
    if (native && native.postMessage) native.postMessage(JSON.stringify({ id: id, type: "read" }));
    else take(id, { id: id, ok: false, reason: "unreadable" });
    return promise;
  };

  function onNative(event) {
    var text = "";
    if (!event) return;
    if (typeof event === "string") text = event;
    else if (typeof event.data === "string") text = event.data;
    else return;
    var msg;
    try { msg = JSON.parse(text); } catch (e) { return; }
    if (msg && msg.id) take(msg.id, msg);
  }

  function bind() {
    var native = window.SensorLensNative;
    if (!native) return false;
    native.onmessage = onNative;
    if (native.addEventListener) native.addEventListener("message", onNative);
    return true;
  }
  if (!bind()) {
    var tries = 0;
    var timer = setInterval(function () {
      tries += 1;
      if (bind() || tries > 20) clearInterval(timer);
    }, 20);
  }

  function readBlob(blob, cb) {
    try {
      var reader = new FileReader();
      reader.onload = function () {
        var data = String(reader.result || "");
        var comma = data.indexOf(",");
        cb(comma >= 0 ? data.substring(comma + 1) : "");
      };
      reader.onerror = function () { cb(null); };
      reader.readAsDataURL(blob);
    } catch (e) {
      cb(null);
    }
  }

  function onAnchor(a) {
    if (!a || !a.getAttribute) return false;
    var href = a.getAttribute("href") || "";
    var name = a.getAttribute("download");
    if (name === null || href.indexOf("blob:") !== 0) return false;
    var blob = blobs[href];
    if (!blob) return false;
    var mime = blob.type || "application/octet-stream";
    readBlob(blob, function (b64) {
      if (!b64) return;
      send({ type: "save", name: name, mime: mime, b64: b64 });
    });
    return true;
  }

  document.addEventListener("click", function (ev) {
    var node = ev.target;
    while (node && node.tagName !== "A") node = node.parentNode;
    if (!onAnchor(node)) return;
    ev.preventDefault();
    ev.stopPropagation();
  }, true);

  var protoClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (onAnchor(this)) return;
    return protoClick.call(this);
  };

  function filesOk(data) {
    if (!data || !data.files || !data.files.length) return true;
    var i;
    for (i = 0; i < data.files.length; i += 1) {
      var mime = data.files[i] && data.files[i].type;
      if (!ALLOWED[mime]) return false;
    }
    return true;
  }

  navigator.canShare = function (data) { return filesOk(data); };
  navigator.share = function (data) {
    data = data || {};
    if (!filesOk(data)) return Promise.reject(new Error("mime"));
    if (data.files && data.files.length) {
      var file = data.files[0];
      return new Promise(function (resolve, reject) {
        readBlob(file, function (b64) {
          if (!b64) { reject(new Error("io")); return; }
          send({
            type: "share",
            text: data.text || data.title || "",
            name: file.name || "sensorlens",
            mime: file.type,
            b64: b64
          }).then(resolve, reject);
        });
      });
    }
    return send({ type: "share", text: data.text || data.title || "" });
  };

  function postTheme() {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (!meta) return;
    var color = meta.getAttribute("content") || "";
    if (!/^#[0-9A-Fa-f]{6}$/.test(color)) return;
    var native = window.SensorLensNative;
    send({ type: "theme", color: color });
  }
  function watchTheme() {
    postTheme();
    var head = document.head || document.documentElement;
    if (!head || typeof MutationObserver === "undefined") return;
    try {
      var obs = new MutationObserver(function () { postTheme(); });
      obs.observe(head, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ["content"]
      });
    } catch (e3) {}
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", watchTheme);
  watchTheme();
})();
