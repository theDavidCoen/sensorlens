/* SensorLens v2 mobile shell. Runs only when html.sl2 is set. */
(function () {
  if (!document.documentElement.classList.contains("sl2")) return;
  var L = globalThis.SL2;
  if (!L) return;
  var root = document.getElementById("sl2");
  if (!root) return;

  var PRESETS = [
    { id: "ritratto", name: "Ritratto", sub: "85 mm f/1,4", f1: 85, f2: 85, a1: 1.4 },
    { id: "street", name: "Street", sub: "35 mm f/1,8", f1: 35, f2: 35, a1: 1.8 },
    { id: "viaggio", name: "Viaggio", sub: "24-70 f/2,8", f1: 24, f2: 70, a1: 2.8 },
    { id: "tele", name: "Tele", sub: "200 mm f/2,8", f1: 200, f2: 200, a1: 2.8 }
  ];
  var GUIDES = [
    { id: "crop", t: "Cos'è il crop factor", d: "30 sec", p: "ritratto" },
    { id: "blur", t: "Sfocato e apertura equivalente", d: "1 min", p: "ritratto" },
    { id: "formats", t: "Full frame vs APS-C vs Micro 4/3", d: "1 min", p: "viaggio" },
    { id: "ol", t: "Come leggere OpticalLimits", d: "30 sec", p: "street" },
    { id: "mounts", t: "Attacchi e adattatori", d: "1 min", p: "tele" }
  ];
  var QUIZ = [
    { q: "Stessa lente. Quale sensore stringe di più l'inquadratura?", opts: ["Full frame", "APS-C"], a: 1 },
    { q: "Stessa inquadratura. Dove lo sfondo è più sfocato?", opts: ["f/1,4 su full frame", "f/1,4 su APS-C"], a: 0 },
    { q: "50 mm f/2 su APS-C 1,5× equivale a circa", opts: ["50 mm f/2", "75 mm f/2", "75 mm f/3"], a: 2 }
  ];
  var SENSORS = [
    { id: "ff", name: "Full frame", sw: 36, sh: 24 },
    { id: "apsc", name: "APS-C", sw: 23.5, sh: 15.6 },
    { id: "m43", name: "Micro 4/3", sw: 17.3, sh: 13 }
  ];

  var lenses = [];
  var cameras = [];
  var mountdb = null;
  var verdicts = Object.create(null);
  var lensByU = Object.create(null);
  var camById = Object.create(null);
  var kit = L.emptyKit();
  var depth = 0;
  var S = {
    tab: "calcola", step: 1, sheet: null, sub: null, guide: null,
    q: "", camQ: "", genre: "", prime: "", olOnly: false, mountOn: true, limit: 8,
    calc: { f1: null, f2: null, a1: null, lensU: null },
    sensor: null, quiz: false, quizStep: 0, quizScore: 0, quizPick: -1,
    exifDraft: null, exifErrors: [], backupError: "", copied: "", simId: null, gapId: null,
    pickU: null, bagA: {}, bagB: {}, detailU: null
  };

  function countIt(n, one, many) {
    return n + " " + (n === 1 ? one : many);
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[c];
    });
  }
  function icon(d) {
    return '<svg class="i" viewBox="0 0 24 24" aria-hidden="true">' + d + "</svg>";
  }
  var I = {
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    user: '<circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20.5c1.2-4 4.1-6 7.5-6s6.3 2 7.5 6"/>',
    city: '<path d="M3 21h18M5 21V9l5-3v15M10 21V4l9 4v13M13 10h3M13 13h3M13 16h3"/>',
    mount: '<path d="M3 18 9.5 8l4 6 2.5-3.5L21 18z"/><circle cx="17" cy="6" r="2"/>',
    tele: '<path d="M3 15.5 15.5 9l2 4L5 19.5z"/><path d="M15.5 9 20 7l1.5 3-4 3"/><path d="M8 18l-1 3M11 16.5l2 4.5"/>',
    calc: '<rect x="4" y="3" width="16" height="18" rx="2.5"/><path d="M8 7h8M8 11h2M12 11h2M16 11h0M8 15h2M12 15h2M8 18h2M12 18h2"/>',
    compass: '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>',
    cam: '<rect x="3" y="7" width="18" height="13" rx="2.5"/><path d="M8 7l1.5-2.5h5L16 7"/><circle cx="12" cy="13.5" r="3.5"/>',
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5"/>',
    back: '<path d="M15 5 8 12l7 7"/>',
    fwd: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    chev: '<path d="m9 6 6 6-6 6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    heart: '<path d="M12 20s-7-4.4-9-9a4.8 4.8 0 0 1 9-3 4.8 4.8 0 0 1 9 3c-2 4.6-9 9-9 9z"/>',
    check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    share: '<circle cx="18" cy="5.5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><path d="m8.2 10.8 7.6-4.1M8.2 13.2l7.6 4.1"/>',
    bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    bookmark: '<path d="M6 3h12v18l-6-4-6 4z"/>',
    spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    lens: '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
    sliders: '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    star: '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    ext: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
    lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    up: '<path d="M12 16V4M7 9l5-5 5 5M4 20h16"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    blur: '<circle cx="8" cy="9" r="4"/><circle cx="16.5" cy="8" r="2.5"/><circle cx="15" cy="16" r="5"/>',
    frames: '<path d="M6 2v14a2 2 0 0 0 2 2h14"/><path d="M18 22V8a2 2 0 0 0-2-2H2"/>',
    swap: '<path d="M7 4 3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7"/>'
  };
  function logo() {
    return '<svg class="sl2-logo" viewBox="0 0 32 32" aria-hidden="true">' +
      '<defs><linearGradient id="sl2ga" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6D5CFF"/><stop offset="1" stop-color="#3B2FE0"/></linearGradient></defs>' +
      '<circle cx="16" cy="16" r="16" fill="url(#sl2ga)"/>' +
      '<circle cx="16" cy="16" r="11.6" fill="#1a1460" fill-opacity=".15"/>' +
      '<circle cx="16" cy="16" r="11.6" fill="none" stroke="#fff" stroke-width="1.55"/>' +
      '<path d="M16.000,4.600L17.488,4.698L18.951,4.988L20.363,5.468L21.700,6.127L22.940,6.956L24.061,7.939L25.044,9.060L25.873,10.300L19.660,15.460L17.362,12.560Z" fill="#fff" stroke="#5B4AE0" stroke-width=".35" stroke-linejoin="round"/>' +
      '<path d="M25.873,10.300L26.532,11.637L27.012,13.049L27.302,14.512L27.400,16.000L27.302,17.488L27.012,18.951L26.532,20.363L25.873,21.700L18.298,18.900L19.660,15.460Z" fill="#fff" stroke="#5B4AE0" stroke-width=".35" stroke-linejoin="round"/>' +
      '<path d="M25.873,21.700L25.044,22.940L24.061,24.061L22.940,25.044L21.700,25.873L20.363,26.532L18.951,27.012L17.488,27.302L16.000,27.400L14.638,19.440L18.298,18.900Z" fill="#fff" stroke="#5B4AE0" stroke-width=".35" stroke-linejoin="round"/>' +
      '<path d="M16.000,27.400L14.512,27.302L13.049,27.012L11.637,26.532L10.300,25.873L9.060,25.044L7.939,24.061L6.956,22.940L6.127,21.700L12.340,16.540L14.638,19.440Z" fill="#fff" stroke="#5B4AE0" stroke-width=".35" stroke-linejoin="round"/>' +
      '<path d="M6.127,21.700L5.468,20.363L4.988,18.951L4.698,17.488L4.600,16.000L4.698,14.512L4.988,13.049L5.468,11.637L6.127,10.300L13.702,13.100L12.340,16.540Z" fill="#fff" stroke="#5B4AE0" stroke-width=".35" stroke-linejoin="round"/>' +
      '<path d="M6.127,10.300L6.956,9.060L7.939,7.939L9.060,6.956L10.300,6.127L11.637,5.468L13.049,4.988L14.512,4.698L16.000,4.600L17.362,12.560L13.702,13.100Z" fill="#fff" stroke="#5B4AE0" stroke-width=".35" stroke-linejoin="round"/>' +
      '<polygon points="17.850,12.796 19.700,16.000 17.850,19.204 14.150,19.204 12.300,16.000 14.150,12.796" fill="#2A1F9A"/>' +
      '<circle cx="16" cy="16" r="2.1" fill="#1A1460"/></svg>';
  }
  function mtn() {
    return '<svg class="mtn" viewBox="0 0 360 70" preserveAspectRatio="none" aria-hidden="true"><path d="M0 70V44l40-18 34 14 46-30 52 28 38-16 44 22 40-26 66 30v22z" fill="#2E1F9E"/></svg>';
  }
  function readJson(id) {
    var el = document.getElementById(id);
    if (!el) return null;
    var t = el.textContent || "";
    var i = t.indexOf("{");
    var j = t.lastIndexOf("}");
    if (i < 0 || j < i) return null;
    try { return JSON.parse(t.slice(i, j + 1)); } catch (e) { return null; }
  }
  function storageGet(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }
  function storageSet(key, value) {
    try { window.localStorage.setItem(key, value); return true; } catch (e) { return false; }
  }
  function ownGet(map, key) {
    if (typeof key !== "string" || !Object.prototype.hasOwnProperty.call(map, key)) return null;
    return map[key];
  }
  function knownBody(id) {
    if (typeof id !== "string" || !/^[a-z0-9-]{1,60}$/.test(id)) return null;
    var b = ownGet(camById, id);
    if (!b || typeof b !== "object" || typeof b.n !== "string") return null;
    return b;
  }
  function body() { return knownBody(kit && kit.bodyId); }
  function adoptKit(raw) {
    var parsed = null;
    try { parsed = L.parseKit(raw); } catch (e) { parsed = null; }
    if (!parsed) return null;
    if (!knownBody(parsed.bodyId)) parsed.bodyId = null;
    if (parsed.lastCalc && !knownBody(parsed.lastCalc.bodyId)) parsed.lastCalc.bodyId = null;
    return parsed;
  }
  function giveUp() {
    try { document.documentElement.classList.remove("sl2"); } catch (e) {}
    if (root) {
      root.innerHTML = "";
      root.removeAttribute("data-ready");
    }
  }
  function crop() {
    var b = body();
    if (b && b.sw && b.sh) return L.cropFactor(b.sw, b.sh);
    if (S.sensor) return L.cropFactor(S.sensor.sw, S.sensor.sh);
    return 1;
  }
  function mounts() {
    var b = body();
    if (!b) return null;
    return L.mountsFor(b.id, mountdb);
  }
  function verdict(lens) {
    if (!lens || typeof lens.u !== "string") return null;
    return ownGet(verdicts, L.slugOf(lens.u));
  }
  function resolve(ref) {
    if (!ref) return null;
    if (ref.u) return ownGet(lensByU, ref.u);
    if (ref.id) {
      var m = (kit.manual || []).filter(function (x) { return x.id === ref.id; })[0];
      if (!m) return null;
      return { n: m.name, b: "Manuale", m: m.mount || "", f1: m.f1, f2: m.f2 || m.f1, a1: m.a1, u: "", manual: true, id: m.id };
    }
    return null;
  }
  function ownedLenses() { return kit.owned.map(resolve).filter(Boolean); }
  function wishLenses() { return kit.wish.map(resolve).filter(Boolean); }
  function hasRef(list, lens) {
    if (!lens) return false;
    return list.some(function (r) { return (lens.u && r.u === lens.u) || (lens.id && r.id === lens.id); });
  }
  function ranges(list) {
    var c = crop();
    return list.map(function (lens) {
      return [Number(lens.f1) * c, Number(lens.f2 || lens.f1) * c];
    });
  }
  function profile() {
    if (!kit.exif) return null;
    return L.photographerProfile(kit.exif, crop());
  }
  function pctFor(lens) {
    var p = profile();
    if (!p || !lens || !lens.u) return null;
    var row = p.rows.filter(function (r) { return r.matchU === lens.u; })[0];
    return row ? row.pct : null;
  }
  function save() {
    var raw = L.serializeKit(kit);
    try { kit = adoptKit(JSON.parse(raw)) || L.emptyKit(); } catch (e) { kit = L.emptyKit(); }
    storageSet(L.STORAGE_KEY, raw);
    try {
      var req = indexedDB.open(L.IDB_NAME, 1);
      req.onupgradeneeded = function () {
        if (!req.result.objectStoreNames.contains("kit")) req.result.createObjectStore("kit");
      };
      req.onsuccess = function () {
        try {
          var tx = req.result.transaction("kit", "readwrite");
          tx.objectStore("kit").put(JSON.parse(raw), "state");
        } catch (e) {}
      };
    } catch (e) {}
  }
  function loadIdb() {
    return new Promise(function (resolve) {
      try {
        var req = indexedDB.open(L.IDB_NAME, 1);
        req.onupgradeneeded = function () {
          if (!req.result.objectStoreNames.contains("kit")) req.result.createObjectStore("kit");
        };
        req.onerror = function () { resolve(null); };
        req.onsuccess = function () {
          try {
            var tx = req.result.transaction("kit", "readonly");
            var g = tx.objectStore("kit").get("state");
            g.onsuccess = function () {
              try { resolve(adoptKit(g.result)); } catch (e) { resolve(null); }
            };
            g.onerror = function () { resolve(null); };
          } catch (e) { resolve(null); }
        };
      } catch (e) { resolve(null); }
    });
  }
  function snap() {
    return { sl2boot: 1, tab: S.tab, step: S.step, sheet: S.sheet, sub: S.sub, guide: S.guide, quiz: S.quiz, depth: depth };
  }
  function push() {
    depth += 1;
    try { history.pushState(snap(), ""); } catch (e) {}
  }
  function replaceNav() {
    try { history.replaceState(snap(), ""); } catch (e) {}
  }
  function settle() {
    try { history.replaceState(snap(), ""); } catch (e) {}
    render();
  }
  function goTab(tab) {
    if (S.tab === tab && !S.sheet && !S.sub) return;
    S.tab = tab;
    S.sheet = null;
    S.sub = null;
    S.guide = null;
    push();
    render();
  }
  function openSheet(name) {
    S.sheet = name;
    push();
    render();
  }
  function setStep(n) {
    S.step = n;
    S.sheet = null;
    push();
    render();
  }
  function rememberCalc() {
    if (!(S.calc.f1 > 0) || !(S.calc.a1 > 0)) return;
    kit.lastCalc = {
      f1: S.calc.f1, f2: S.calc.f2 || S.calc.f1, a1: S.calc.a1,
      lensU: S.calc.lensU || null, bodyId: kit.bodyId || null
    };
    save();
  }
  function usePreset(p) {
    S.calc = { f1: p.f1, f2: p.f2, a1: p.a1, lensU: null };
    S.step = (body() || S.sensor) ? 3 : 2;
    if (S.step === 3) rememberCalc();
    push();
    render();
  }
  function parseTyped(q) {
    var t = String(q || "").trim().replace(",", ".");
    var m = t.match(/^(\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?))?(?:\s*(?:f\s*\/?\s*)(\d+(?:\.\d+)?))?$/i);
    if (!m) return false;
    S.calc.f1 = Number(m[1]);
    S.calc.f2 = m[2] ? Number(m[2]) : Number(m[1]);
    if (m[3]) S.calc.a1 = Number(m[3]);
    S.calc.lensU = null;
    return true;
  }
  function pickLens(u) {
    var lens = lensByU[u];
    if (!lens) return;
    S.calc.lensU = u;
    S.calc.f1 = lens.f1;
    S.calc.f2 = lens.f2 || lens.f1;
    S.calc.a1 = lens.a1;
    S.q = "";
  }
  function currentLens() {
    return S.calc.lensU ? lensByU[S.calc.lensU] : null;
  }
  function resultNumbers() {
    var c = crop();
    var f1 = L.equivFocal(S.calc.f1, c);
    var f2 = L.equivFocal(S.calc.f2 || S.calc.f1, c);
    var a = L.equivAperture(S.calc.a1, c);
    return { crop: c, f1: f1, f2: f2, a: a };
  }
  function filtered() {
    var c = crop();
    var allow = S.mountOn ? mounts() : null;
    var q = L.normalizeName(S.q);
    return lenses.filter(function (lens) {
      if (allow && allow.indexOf(lens.m) < 0) return false;
      if (q && L.normalizeName(lens.n + " " + lens.b + " " + lens.m).indexOf(q) < 0) return false;
      var zoom = Math.abs(Number(lens.f2) - Number(lens.f1)) >= 1;
      if (S.prime === "fissi" && zoom) return false;
      if (S.prime === "zoom" && !zoom) return false;
      if (S.olOnly && !verdict(lens)) return false;
      if (S.genre && L.genreOf(lens, c) !== S.genre) return false;
      return true;
    });
  }
  function genreCounts() {
    var c = crop();
    var allow = S.mountOn ? mounts() : null;
    var counts = { ritratto: 0, street: 0, viaggio: 0, tele: 0 };
    lenses.forEach(function (lens) {
      if (allow && allow.indexOf(lens.m) < 0) return;
      var g = L.genreOf(lens, c);
      if (counts[g] != null) counts[g] += 1;
    });
    return counts;
  }
  function olLogo() {
    var img = document.querySelector('img[alt="OpticalLimits"]');
    if (img) {
      var s = img.getAttribute("src") || "";
      if (s.indexOf("data:image/png") === 0) return s;
    }
    return "";
  }
  function hostOk(url) {
    try {
      var u = new URL(url);
      return u.protocol === "https:" && (u.hostname === "opticallimits.com" || u.hostname === "www.opticallimits.com");
    } catch (e) { return false; }
  }
  function olPill(v) {
    if (!v) return "";
    var top = Number(v.overall) / Number(v.overall_max || 100) >= 0.9;
    return '<span class="olp' + (top ? " hr" : "") + '">OL <i>' + esc(v.overall) + "/" + esc(v.overall_max) + "</i></span>";
  }
  function eqParts(lens) {
    var c = crop();
    var eq1 = L.equivFocal(lens.f1, c);
    var eq2 = L.equivFocal(lens.f2 || lens.f1, c);
    var ap = L.equivAperture(lens.a1, c);
    var eq = Math.round(eq1) === Math.round(eq2) ? L.formatMm(eq1) : Math.round(eq1) + "-" + Math.round(eq2) + " mm";
    return { eq: eq, ap: L.formatF(ap), range: [eq1, eq2] };
  }
  function nativeSpec(lens) {
    var hi = lens.f2 || lens.f1;
    var focal = Math.round(lens.f1) === Math.round(hi) ? Math.round(lens.f1) + " mm" : Math.round(lens.f1) + "-" + Math.round(hi) + " mm";
    return focal + " " + L.formatF(lens.a1);
  }
  function rowHtml(lens, mode) {
    var parts = eqParts(lens);
    var v = verdict(lens);
    var pct = pctFor(lens);
    var badges = olPill(v);
    if (pct != null) badges += '<span class="sl2-badge ' + (pct < 10 ? "rare" : "soft") + '" data-pct="' + pct + '">' + pct + "% scatti</span>";
    var owned = hasRef(kit.owned, lens);
    var trail = mode === "owned"
      ? '<span class="go">' + icon(I.chev) + "</span>"
      : (owned ? '<span class="add in">' + icon(I.check) + "</span>" : '<span class="add">' + icon(I.plus) + "</span>");
    var aside = mode === "owned" ? nativeSpec(lens) : (lens.m || lens.b || "");
    return '<button type="button" class="sl2-row" data-act="detail" data-u="' + esc(lens.u || "") + '" data-id="' + esc(lens.id || "") + '">' +
      '<span class="lth ic">' + icon(I.lens) + '</span><span class="tx"><b>' + esc(lens.n) + '</b><span class="meta"><span class="mount">' + esc(aside) + "</span>" + badges + "</span></span>" +
      '<span class="sl2-eq"><b>' + esc(parts.eq) + "</b><span>" + esc(parts.ap) + "</span></span>" + trail + "</button>";
  }
  function nav() {
    var items = [
      ["calcola", "Calcola", I.calc],
      ["esplora", "Esplora", I.compass],
      ["corredo", "Corredo", I.cam],
      ["guida", "Guida", I.book]
    ];
    return '<nav class="sl2-nav" aria-label="Sezioni">' + items.map(function (it) {
      return '<button type="button" data-act="tab" data-tab="' + it[0] + '" class="' + (S.tab === it[0] ? "on" : "") + '" aria-current="' + (S.tab === it[0] ? "page" : "false") + '"><span class="pill">' + icon(it[2]) + "</span>" + it[1] + "</button>";
    }).join("") + "</nav>";
  }
  function bar(title, back) {
    return '<div class="sl2-bar">' +
      (back ? '<button type="button" class="sl2-icon" data-act="back" aria-label="Indietro">' + icon(I.back) + "</button>" : "") +
      "<h2>" + esc(title) + "</h2></div>";
  }
  function home() {
    var hits = [];
    if (S.q) {
      var q = L.normalizeName(S.q);
      hits = lenses.filter(function (lens) {
        var allow = mounts();
        if (allow && allow.indexOf(lens.m) < 0) return false;
        return L.normalizeName(lens.n).indexOf(q) >= 0;
      }).slice(0, 6);
    }
    var resume = kit.lastCalc;
    var resumeBody = resume && resume.bodyId && ownGet(camById, resume.bodyId);
    return '<header class="sl2-hero"><img class="bg" alt="" src="hero/hero-768.webp"><div class="shade"></div>' +
      '<div class="sl2-top">' + logo() + '<div class="sl2-brand">SensorLens</div>' +
      '<button type="button" class="sl2-icon" data-act="focus-q" aria-label="Cerca">' + icon(I.search) + "</button></div>" +
      '<div class="tx"><h1>Trova il tuo<br>equivalente <em>perfetto</em></h1>' +
      "<p>Focale e sfocato sul tuo sensore, in 3 tocchi.</p></div></header>" +
      '<div class="sl2-main sl2-overlap"><section class="card start" data-step="1">' +
      '<div class="sl2-stepper"><i class="half"></i><i></i><i></i></div>' +
      '<div class="sl2-steplab"><span><b>Passo 1 di 3</b> · Obiettivo o focale</span><span>Sensore · Risultato</span></div>' +
      '<form class="sl2-search"><span aria-hidden="true">' + icon(I.search) + '</span>' +
      '<input id="sl2-q" inputmode="search" autocomplete="off" placeholder="Cerca obiettivo o scrivi «85»" value="' + esc(S.q) + '" aria-label="Cerca obiettivo o scrivi una focale">' +
      '<button class="sl2-go" type="button" data-act="search-go" aria-label="Avanti">' + icon(I.fwd) + "</button></form>" +
      (hits.length ? '<div id="sl2-hits">' + hits.map(function (lens) {
        return '<button type="button" class="sl2-row" data-act="pick-lens" data-u="' + esc(lens.u) + '"><span class="lth ic">' + icon(I.lens) + '</span><span class="tx"><b>' + esc(lens.n) + '</b><span class="meta"><span class="mount">' + esc(lens.m) + "</span></span></span></button>";
      }).join("") + "</div>" : "") +
      "</section>" +
      '<div class="sl2-hrow"><h2 class="sl2-h">Che foto vuoi fare oggi?</h2><span class="sl2-linkish">Tutti i preset</span></div>' +
      '<div class="sl2-presets">' + PRESETS.map(function (p, i) {
        var ic = [I.user, I.city, I.mount, I.tele][i];
        return '<button type="button" class="sl2-preset' + (i === 0 ? " hot" : "") + '" data-act="preset" data-preset="' + p.id + '"><span class="sl2-ico">' + icon(ic) + "</span><span><b>" + p.name + "</b><small>" + p.sub + "</small></span></button>";
      }).join("") + "</div>" +
      (resume ? '<div class="sl2-resume"><span class="bolt">' + icon(I.bolt) + '</span><p><b>Ripeti l\'ultimo calcolo</b><small>' +
        esc((resumeBody ? shortName(resumeBody) + " · " : "") + Math.round(resume.f1) + " mm " + L.formatF(resume.a1)) +
        '</small></p><button type="button" class="tap" data-act="resume">1 tap ' + icon(I.fwd) + "</button></div>" : "") +
      "</div>";
  }
  function sensorStep() {
    var q = L.normalizeName(S.camQ);
    var list = cameras.filter(function (c) {
      return !q || L.normalizeName(c.n + " " + c.b).indexOf(q) >= 0;
    }).slice(0, 8);
    return bar("Sensore", true) + '<div class="sl2-main"><section class="card" data-step="2">' +
      '<div class="sl2-stepper"><i class="on"></i><i class="on"></i><i></i></div>' +
      '<div class="sl2-steplab"><span><b>Passo 2 di 3</b> · Sensore</span><span>Risultato</span></div>' +
      '<div class="sl2-search"><span>' + icon(I.search) + '</span><input id="sl2-cam" autocomplete="off" placeholder="Cerca fotocamera" value="' + esc(S.camQ) + '" aria-label="Cerca fotocamera"></div>' +
      list.map(function (c) {
        return '<button type="button" class="sl2-row" data-act="body" data-id="' + esc(c.id) + '"><span class="lth">' +
          (c.img ? '<img alt="" src="' + esc(c.img) + '">' : icon(I.cam)) + '</span><span class="tx"><b>' + esc(c.n) + '</b><span class="meta"><span class="mount">' + esc(c.b) + "</span></span></span></button>";
      }).join("") +
      '<p class="sl2-mini">Oppure un formato, in attesa del corpo</p><div class="sl2-chips">' +
      SENSORS.map(function (s) {
        return '<button type="button" class="chip' + (S.sensor && S.sensor.id === s.id ? " on" : "") + '" data-act="sensor" data-id="' + s.id + '">' + esc(s.name) + "</button>";
      }).join("") + "</div></section></div>";
  }
  function cropFrame(n) {
    var inner = 100;
    if (n && n.crop && n.crop > 1) inner = Math.max(42, Math.min(96, 100 / n.crop));
    var img = 10000 / inner;
    var off = -((img - 100) / 2);
    var box = "left:" + ((100 - inner) / 2).toFixed(2) + "%;top:" + ((100 - inner) / 2).toFixed(2) + "%;width:" + inner.toFixed(2) + "%;height:" + inner.toFixed(2) + "%";
    var pic = "width:" + img.toFixed(2) + "%;height:" + img.toFixed(2) + "%;left:" + off.toFixed(2) + "%;top:" + off.toFixed(2) + "%";
    var tag = n && n.crop > 1.05 ? sensorKind(n.crop) : "FF";
    return '<div class="pv"><img alt="" src="hero/hero-768.webp"><span class="apsc" style="' + box + '"><img alt="" src="hero/hero-768.webp" style="' + pic + '"></span>' +
      '<span class="tag t1">FF</span>' + (n && n.crop > 1.05 ? '<span class="tag t2">' + esc(tag) + "</span>" : "") + "</div>";
  }
  function resultHead() {
    return '<div class="sl2-bar"><button type="button" class="sl2-icon" data-act="back" aria-label="Indietro">' + icon(I.back) + '</button><h2>Risultato</h2>' +
      '<button type="button" class="sl2-icon" aria-label="Salva">' + icon(I.bookmark) + "</button>" +
      '<button type="button" class="sl2-icon" aria-label="Condividi">' + icon(I.share) + "</button></div>" +
      '<div class="prog3"><div class="sl2-stepper"><i class="on"></i><i class="on"></i><i class="on"></i></div><span class="ok">' + icon(I.check) + "3 / 3</span></div>";
  }
  function resultStep() {
    var n = resultNumbers();
    var lens = currentLens();
    var b = body();
    var focal = Math.round(n.f1) === Math.round(n.f2) ? L.formatMm(n.f1) : Math.round(n.f1) + "-" + Math.round(n.f2) + " mm";
    var v = verdict(lens);
    var logoSrc = v ? olLogo() : "";
    var bars = "";
    if (v) {
      [["Ottica", v.optical], ["Costruzione", v.build], ["Prezzo/qualità", v.price_performance]].forEach(function (row) {
        if (row[1] == null) return;
        bars += '<div class="bar">' + row[0] + '<span class="tr"><i style="width:' + Math.max(4, Math.min(100, (Number(row[1]) / 10) * 100)) + '%"></i></span><b>' + esc(String(row[1]).replace(".", ",")) + "</b></div>";
      });
    }
    var who = b ? b.n : (S.sensor ? S.sensor.name : "Full frame");
    var kind = b ? sensorKind(n.crop) : (S.sensor ? S.sensor.name : "Full frame");
    var eye = who + " · " + kind + " crop " + L.formatIt(n.crop, 3) + "×";
    var title = lens ? lens.n : (Math.round(S.calc.f1) + " mm " + L.formatF(S.calc.a1));
    if (b && b.b && title.toLowerCase().indexOf(String(b.b).split(/\s+/)[0].toLowerCase() + " ") === 0) {
      title = title.slice(String(b.b).split(/\s+/)[0].length).trim();
    }
    return resultHead() + '<section class="sl2-result" data-step="3" id="sl2-result">' + mtn() +
      '<p class="eyebrow">' + esc(eye) + "</p><h4>" + esc(title) + "</h4>" +
      '<div class="row"><div class="met"><div class="m"><b class="big">' + esc(focal) + '</b><span>focale equivalente</span></div>' +
      '<div class="m"><b>' + esc(L.formatF(n.a)) + '</b><span>sfocato equivalente</span></div></div>' + cropFrame(n) + "</div></section>" +
      (v ? '<section class="card sl2-ol" data-ol-card="1"><div class="ring" style="--p:' + Math.round(100 * Number(v.overall) / Number(v.overall_max || 100)) + '"><i>' + esc(v.overall) + "<small>/" + esc(v.overall_max) + "</small></i></div><div>" +
        '<div class="hd"><span class="ollogo">' + (logoSrc ? '<img alt="OpticalLimits" src="' + esc(logoSrc) + '">' : "OL") + '</span><span class="olt">Giudizio</span></div><div class="bars">' + bars + "</div></div>" +
        '<div class="more">' + (v.label ? '<span class="chip">☆ ' + esc(v.label) + "</span>" : "<span></span>") +
        '<button type="button" class="tapmore" data-act="sheet" data-sheet="ol">Approfondisci ' + icon(I.chev) + "</button></div></section>" : "") +
      (b ? '<section class="card comp"><span class="t"><small>Attacco ' + esc(mountName()) + '</small><b>' + icon(I.check) + "Compatibile con " + esc(shortName(b)) + '</b></span><span class="brandpill">' + esc(brandWord(b)) + "</span></section>" : "") +
      '<div class="learn"><button type="button" class="lc" data-act="guide" data-guide="blur"><span class="h">' + icon(I.blur) + icon(I.chev) + "</span><b>Perché cambia lo sfocato?</b></button>" +
      '<button type="button" class="lc" data-act="guide" data-guide="crop"><span class="h">' + icon(I.frames) + icon(I.chev) + "</span><b>Cos'è il crop factor?</b></button></div>";
  }
  function esplora() {
    var counts = genreCounts();
    var rows = filtered();
    var shown = rows.slice(0, S.limit);
    var b = body();
    var nFilt = (S.olOnly ? 1 : 0) + (S.prime ? 1 : 0) + (S.genre ? 1 : 0);
    var total = esc(L.formatInt(lenses.length));
    var genres = [
      ["ritratto", "Ritratto", counts.ritratto, "fissi", I.user],
      ["street", "Street", counts.street, "fissi", I.city],
      ["viaggio", "Viaggio", counts.viaggio, "zoom", I.mount],
      ["tele", "Tele", counts.tele, "", I.tele]
    ];
    var who = b ? shortName(b) : "";
    return '<div class="sl2-hd"><h1>Esplora</h1>' +
      (b ? '<button type="button" class="bodytag" data-act="tab" data-tab="corredo">' + icon(I.cam) + esc(who) + "</button>" : '<button type="button" class="bodytag" data-act="sheet" data-sheet="body">Scegli il corpo</button>') +
      '<button type="button" class="sl2-icon badge" data-n="' + nFilt + '" data-act="sheet" data-sheet="filters" aria-label="Filtri">' + icon(I.sliders) + "</button></div>" +
      '<div class="sl2-main">' +
      '<div class="sl2-search flat"><span>' + icon(I.search) + '</span><input id="sl2-find" autocomplete="off" placeholder="Cerca tra ' + total + ' obiettivi" value="' + esc(S.q) + '" aria-label="Cerca nel catalogo"><span class="ph">Cerca tra <b>' + total + "</b> obiettivi</span></div>" +
      '<div class="sl2-chips"><button type="button" class="chip' + (S.mountOn ? " on" : "") + '" data-act="mount-toggle">' + (S.mountOn ? icon(I.check) : "") + esc(mountName()) + '</button>' +
      '<button type="button" class="chip' + (S.olOnly ? " on" : "") + '" data-act="ol-toggle"><span class="ol">OL</span> Con giudizio</button>' +
      '<button type="button" class="chip' + (S.prime === "fissi" ? " on" : "") + '" data-act="prime" data-prime="fissi">Fissi</button>' +
      '<button type="button" class="chip' + (S.prime === "zoom" ? " on" : "") + '" data-act="prime" data-prime="zoom">Zoom</button></div>' +
      '<p class="sl2-mini">Esplora per genere' + (who ? " · su " + esc(who) : "") + "</p>" +
      '<div class="sl2-genres">' + genres.map(function (g) {
        var sub = g[3] ? g[2] + " " + g[3] : String(g[2]);
        return '<button type="button" class="g4' + (S.genre === g[0] ? " on" : "") + '" data-act="genre" data-genre="' + g[0] + '"><span class="ic">' + icon(g[4]) + "</span><b>" + g[1] + "</b><small>" + sub + "</small></button>";
      }).join("") + "</div>" +
      (S.genre ? '<p class="sl2-mini">' + esc(S.genre) + (who ? " · resa su " + esc(who) : "") + "</p>" : '<div style="height:12px"></div>') +
      '<div id="sl2-list">' + shown.map(function (lens) { return rowHtml(lens, "esplora"); }).join("") + "</div>" +
      (rows.length > shown.length ? '<button type="button" class="cta ghost" style="margin-top:12px" data-act="more">Vedi tutti i ' + rows.length + "</button>" : "") +
      '<p class="sl2-foot" data-count="' + rows.length + '">' + countIt(rows.length, "obiettivo", "obiettivi") + "</p></div>";
  }
  function mountName() {
    var b = body();
    if (!b || !mountdb) return "Attacco";
    var sys = mountdb.cameras[b.id];
    var label = (sys && mountdb.systems[sys] && mountdb.systems[sys].l) || "Attacco";
    return String(label).replace(/^Attacco\s+/i, "");
  }
  function shortName(b) {
    if (!b || !b.n) return "";
    return b.n.replace(/^(Sony|Canon|Nikon|Fujifilm|Panasonic|Leica|Pentax|OM System|Hasselblad|Sigma)\s+/i, "");
  }
  function brandWord(b) {
    var raw = (b && (b.b || b.n)) || "";
    return String(raw).split(/\s+/)[0].toUpperCase() || "CORPO";
  }
  function sensorKind(crop) {
    var n = Number(crop) || 1;
    if (n < 1.15) return "Full frame";
    if (n < 1.7) return "APS-C";
    if (n < 2.2) return "Micro 4/3";
    return "Crop";
  }
  function covMark(r, cls) {
    var a = L.logPos(r[0]);
    var b = L.logPos(r[1]);
    var same = Math.round(r[0]) === Math.round(r[1]);
    var label = same ? String(Math.round(r[0])) : Math.round(r[0]) + "-" + Math.round(r[1]);
    if (same || b - a < 12) return '<span class="' + cls + '" style="left:calc(' + a.toFixed(2) + '% - 15px)"><b>' + label + "</b></span>";
    return '<span class="' + cls + ' z" style="left:' + a.toFixed(2) + "%;width:" + Math.max(18, b - a).toFixed(2) + '%"><b>' + label + "</b></span>";
  }
  function covGaps(gaps) {
    return gaps.map(function (g) {
      var left = L.logPos(g.from);
      var right = L.logPos(g.to);
      return '<span class="cv-gap" style="left:' + left.toFixed(2) + "%;width:" + Math.max(4, right - left).toFixed(2) + '%"></span>';
    }).join("");
  }
  function covTicks() {
    return [[16, "16"], [24, "24"], [35, "35"], [50, "50"], [85, "85"], [135, "135"], [200, "200+"]].map(function (t) {
      return '<span class="cv-t" style="left:' + L.logPos(t[0]).toFixed(2) + '%">' + t[1] + "</span>";
    }).join("");
  }
  function coverageBlock() {
    var owned = ranges(ownedLenses());
    var wish = ranges(wishLenses());
    var fill = L.wishFillsGaps(owned, wish);
    var note = "";
    if (fill.gaps.length && fill.open.length === 0) note = '<div class="ok2">' + icon(I.check) + (fill.gaps.length === 1 ? "La wishlist colma il buco" : "La wishlist colma i " + fill.gaps.length + " buchi") + "</div>";
    else if (fill.gaps.length) note = '<p class="sl2-warn">' + countIt(fill.open.length || fill.gaps.length, "buco", "buchi") + " nella copertura</p>";
    return '<section class="card covw" data-coverage="1"><div class="h"><b>Copertura focale</b><small>Mostra wishlist</small>' +
      '<button type="button" class="sw3' + (kit.showWish ? "" : " off") + '" data-act="wishbar" aria-pressed="' + (kit.showWish ? "true" : "false") + '" aria-label="Mostra wishlist"></button></div>' +
      '<div class="cv2"><div class="ln"><i>Ho</i><div class="cv-tr">' + covGaps(fill.gaps) + owned.map(function (r) { return covMark(r, "cv-m"); }).join("") + "</div></div>" +
      (kit.showWish ? '<div class="ln"><i>Wish</i><div class="cv-tr wl">' + wish.map(function (r) { return covMark(r, "wm"); }).join("") + "</div></div>" : "") +
      '<div class="ln"><i></i><div class="cv-ts">' + covTicks() + "</div></div></div>" + note +
      (fill.open.length ? '<button type="button" class="cta ghost" data-act="sheet" data-sheet="gap">Colma il buco</button>' : "") +
      "</section>";
  }
  function corredoHead() {
    return '<div class="sl2-hd"><h1>Il mio corredo</h1>' +
      '<button type="button" class="sl2-icon" data-act="open-exif" aria-label="EXIF">' + icon(I.spark) + "</button>" +
      '<button type="button" class="sl2-icon" data-act="sheet" data-sheet="backup" aria-label="Backup">' + icon(I.share) + "</button></div>";
  }
  function segControl(view, owned, wish) {
    return '<div class="segw"><button type="button" data-act="view" data-view="owned" class="' + (view === "owned" ? "on" : "") + '">' + icon(I.check) + "Possiedo <i>" + owned + '</i></button>' +
      '<button type="button" data-act="view" data-view="wish" class="' + (view === "wish" ? "on" : "") + '">' + icon(I.heart) + "Wishlist <i>" + wish + "</i></button></div>";
  }
  function corredo() {
    var owned = ownedLenses();
    var wish = wishLenses();
    var view = S.sub === "wish" ? "wish" : "owned";
    var b = body();
    var prof = profile();
    var empty = !b && !owned.length && !wish.length;
    var banner = kit.example ? '<div class="sl2-banner" data-example="1"><span>Esempio, non è il tuo corredo</span><button type="button" class="cta ghost slim" data-act="reset">Azzera</button></div>' : "";
    if (empty) {
      return corredoHead() + '<div class="sl2-main" data-empty="1">' + banner +
        '<section class="card sl2-empty"><div class="sl2-ico">' + icon(I.cam) + "</div>" +
        "<h2>Il tuo corredo parte da qui</h2><p>Due tocchi: scegli il corpo, poi aggiungi un obiettivo.</p>" +
        '<button type="button" class="cta" data-act="sheet" data-sheet="body">Scegli la fotocamera</button>' +
        '<button type="button" class="cta ghost" style="margin-top:8px" data-act="example">Prova con un esempio</button></section></div>';
    }
    var impulse = L.impulseNotice(prof, ranges(wish));
    var tools = '<div class="tools"><button type="button" class="cta" data-act="sheet" data-sheet="add">Aggiungi</button>' +
      '<button type="button" class="cta ghost" data-act="sheet" data-sheet="swap">E se cambio corpo?</button>' +
      '<button type="button" class="cta ghost" data-act="sheet" data-sheet="bag">Cosa porto oggi?</button></div>';
    if (view === "wish") {
      var who = b ? shortName(b) : "";
      return corredoHead() + '<div class="sl2-main">' + banner + segControl(view, owned.length, wish.length) +
        '<p class="sl2-mini">' + countIt(wish.length, "desiderio", "desideri") + (who ? " · resa su " + esc(who) : "") + "</p>" +
        (wish.length ? wish.map(wishCard).join("") : '<p class="sl2-foot">Niente in questa lista.</p>') +
        '<p class="priv"><span>' + icon(I.lock) + "Wishlist salvata solo sul telefono</span></p>" +
        (impulse ? '<div class="sl2-warn" data-impulse="1">' + esc(impulse) + "</div>" : "") + "</div>";
    }
    return corredoHead() + '<div class="sl2-main">' + banner + segControl(view, owned.length, wish.length) +
      (b ? '<div class="bodyw"><span class="av">' + icon(I.cam) + '</span><span><b>' + esc(b.n) + "</b><small>Corpo attivo · " + esc(sensorKind(crop())) + " " + L.formatIt(crop(), 3) + '×</small></span><button type="button" class="chg" data-act="sheet" data-sheet="body">Cambia</button></div>' :
        '<button type="button" class="cta" style="margin-top:12px" data-act="sheet" data-sheet="body">Scegli la fotocamera</button>') +
      coverageBlock() +
      (owned.length ? '<p class="sl2-mini">' + (prof ? countIt(owned.length, "obiettivo", "obiettivi") + " · % degli scatti dal tuo EXIF" : countIt(owned.length, "obiettivo posseduto", "obiettivi posseduti") + (b ? " · equivalente su " + esc(shortName(b)) : "")) + "</p>" +
        '<div class="ownl">' + owned.map(function (lens) { return rowHtml(lens, "owned"); }).join("") + "</div>" : '<p class="sl2-foot">Niente in questa lista.</p>') +
      (impulse ? '<div class="sl2-warn" data-impulse="1">' + esc(impulse) + ' <button type="button" class="sl2-linkish" data-act="view" data-view="wish">Wishlist</button></div>' : "") +
      exifCard(prof) + tools + "</div>";
  }
  function gapBadge(lens) {
    var parts = eqParts(lens);
    var gaps = L.coverageGaps(ranges(ownedLenses()));
    var hit = gaps.filter(function (g) { return L.rangeCoversGap(parts.range, g); })[0];
    return hit ? '<span class="bdx ok">' + icon(I.check) + "Colma il buco " + esc(hit.label) + "</span>" : "";
  }
  function wishCard(lens) {
    var parts = eqParts(lens);
    var v = verdict(lens);
    var price = L.priceLabel(lens.p);
    return '<article class="wc" data-wish="1"><div class="r1"><span class="lth ic">' + icon(I.lens) + '</span><span class="t"><b>' + esc(lens.n) + '</b><span class="meta"><span class="bdx acc">' + icon(I.heart) + 'Wishlist</span>' + olPill(v) + '</span></span><span class="eq"><b>' + esc(parts.eq) + "</b><span>" + esc(parts.ap) + "</span></span></div>" +
      '<div class="r2">' + gapBadge(lens) + (lens.m ? '<span class="bdx acc">' + esc(lens.m) + "</span>" : "") + "</div>" +
      '<div class="tg"><small>Target usato</small><span><b>Imposta target</b></span>' + (price ? "<i>" + esc(price) + "</i>" : "") + "</div>" +
      '<div class="bb"><a class="s" data-rce="1" href="' + esc(L.rceUrl(lens.u)) + '" target="_blank" rel="noopener noreferrer">' + icon(I.ext) + 'Cerca su RCE</a>' +
      '<button type="button" class="p" data-act="bought" data-u="' + esc(lens.u) + '">' + icon(I.check) + "L'ho comprata!</button></div></article>";
  }
  function exifCard(prof) {
    if (!prof) {
      return '<section class="inv" data-exif="entry"><div class="r1"><span class="av">' + icon(I.spark) + '</span><span><b>Che fotografo sei?</b><span class="mp">' + icon(I.check) + "Solo sul telefono</span></span></div>" +
        "<p>0 foto caricate. 0 permessi sulla galleria. 0 server. Solo un JSON di conteggi, letto sul telefono.</p>" +
        '<button type="button" class="cta" data-act="sheet" data-sheet="exif">Inizia</button></section>';
    }
    return '<section class="prof" data-exif="ready">' + mtn() +
      '<div class="r1"><span class="av">' + icon(I.user) + '</span><span><small>Che fotografo sei</small><b>' + esc(prof.title) + "</b></span></div>" +
      '<div class="k"><span>' + esc(L.formatInt(prof.shots)) + " scatti</span>" +
      (prof.preferred ? "<span>" + esc(prof.preferred) + "</span>" : "") +
      (prof.aperture ? "<span>" + esc(prof.aperture) + "</span>" : "") + "</div>" +
      '<div class="acts2"><button type="button" class="open" data-act="sheet" data-sheet="profile">Apri dettagli ' + icon(I.chev) + '</button>' +
      '<button type="button" class="upd" data-act="sheet" data-sheet="exif">' + icon(I.up) + "Aggiorna JSON</button></div></section>";
  }
  function detailSheet() {
    var lens = lensByU[S.detailU] || null;
    if (!lens && S.detailU && S.detailU.indexOf("m-") === 0) lens = resolve({ id: S.detailU });
    if (!lens) return "<p>Obiettivo non trovato.</p>";
    var c = crop();
    var v = verdict(lens);
    var dup = hasRef(kit.owned, lens);
    return "<h2>" + esc(lens.n) + "</h2><p>" + esc(lens.m) + " · " + esc(L.formatMm(L.equivFocal(lens.f1, c))) + " · " + esc(L.formatF(L.equivAperture(lens.a1, c))) + "</p>" +
      (body() ? "<p>Equivalente sul corpo attivo (" + esc(body().n) + ").</p>" : "<p>Scegli un corpo per l'equivalente esatto.</p>") +
      (v ? '<p data-ol-card="1">OpticalLimits ' + esc(v.overall) + "/" + esc(v.overall_max) + (v.label ? " · " + esc(v.label) : "") + "</p>" : "") +
      (dup ? '<p class="sl2-note" data-dup="1">Ce l\'hai già nel corredo.</p>' : "") +
      '<div class="sl2-actions"><button type="button" class="cta" data-act="add-owned" data-u="' + esc(lens.u || "") + '" data-id="' + esc(lens.id || "") + '"' + (dup ? " disabled" : "") + '>Possiedo</button>' +
      '<button type="button" class="cta ghost" data-act="add-wish" data-u="' + esc(lens.u || "") + '">Wishlist</button></div>';
  }
  function olSheet() {
    var v = verdict(currentLens());
    if (!v) return "<p>Nessun giudizio per questo obiettivo.</p>";
    var link = hostOk(v.review_url) ? '<p><a href="' + esc(v.review_url) + '" target="_blank" rel="noopener noreferrer">Leggi la recensione</a></p>' : "";
    return "<h2>Giudizio OpticalLimits</h2><p><b>" + esc(v.overall) + "/" + esc(v.overall_max) + "</b>" + (v.label ? " · " + esc(v.label) : "") + "</p>" +
      (v.quote ? "<p>" + esc(v.quote) + "</p>" : "") + link;
  }
  function bodySheet() {
    var q = L.normalizeName(S.camQ);
    var list = cameras.filter(function (c) {
      return !q || L.normalizeName(c.n + " " + c.b).indexOf(q) >= 0;
    }).slice(0, 12);
    return "<h2>Scegli la fotocamera</h2>" +
      '<div class="sl2-search"><span>' + icon(I.search) + '</span><input id="sl2-bodyq" autocomplete="off" placeholder="Cerca tra 312 corpi" value="' + esc(S.camQ) + '" aria-label="Cerca fotocamera"></div>' +
      list.map(function (c) {
        return '<button type="button" class="sl2-row" data-act="body" data-id="' + esc(c.id) + '"><span class="tx"><b>' + esc(c.n) + "</b><small>" + esc(c.b) + "</small></span></button>";
      }).join("");
  }
  function addSheet() {
    var q = L.normalizeName(S.q);
    var allow = mounts();
    var list = lenses.filter(function (lens) {
      if (allow && allow.indexOf(lens.m) < 0) return false;
      if (!q) return false;
      return L.normalizeName(lens.n).indexOf(q) >= 0;
    }).slice(0, 8);
    return "<h2>Aggiungi in due tocchi</h2><p>Cerca nel catalogo, poi conferma. Oppure scrivi mm e f/.</p>" +
      '<div class="sl2-search"><span>' + icon(I.search) + '</span><input id="sl2-add" autocomplete="off" placeholder="Nome obiettivo" value="' + esc(S.q) + '" aria-label="Cerca obiettivo da aggiungere"></div>' +
      list.map(function (lens) {
        var on = S.pickU === lens.u ? " on" : "";
        return '<button type="button" class="sl2-row' + on + '" data-act="pick-add" data-u="' + esc(lens.u) + '"><span class="tx"><b>' + esc(lens.n) + "</b><small>" + esc(lens.m) + "</small></span></button>";
      }).join("") +
      '<button type="button" class="cta" style="margin-top:8px" data-act="confirm-add"' + (S.pickU ? "" : " disabled") + ">Nel corredo</button>" +
      '<p class="sl2-mini">Manuale</p><div class="sl2-grid"><input id="sl2-mm" inputmode="decimal" placeholder="mm" aria-label="Millimetri" style="min-height:56px;border-radius:14px;border:1px solid #E4DFF0;padding:0 12px">' +
      '<input id="sl2-f" inputmode="decimal" placeholder="f/" aria-label="Diaframma" style="min-height:56px;border-radius:14px;border:1px solid #E4DFF0;padding:0 12px"></div>' +
      '<button type="button" class="cta ghost" style="margin-top:8px" data-act="add-manual">Aggiungi mm e f/</button>';
  }
  function simSheet() {
    var q = L.normalizeName(S.camQ);
    var list = cameras.filter(function (c) { return !q || L.normalizeName(c.n).indexOf(q) >= 0; }).slice(0, 8);
    var sim = S.simId && camById[S.simId];
    var preview = "";
    if (sim) {
      var c = L.cropFactor(sim.sw, sim.sh);
      preview = "<h3>Sul " + esc(sim.n) + " (crop " + L.formatIt(c, 3) + "×)</h3>" + ownedLenses().map(function (lens) {
        return "<p>" + esc(lens.n) + " → <b>" + esc(L.formatMm(L.equivFocal(lens.f1, c))) + "</b> " + esc(L.formatF(L.equivAperture(lens.a1, c))) + "</p>";
      }).join("") + '<button type="button" class="cta" data-act="sim-apply">Usa questo corpo</button>';
    }
    return '<h2>E se cambio corpo?</h2><p>1 tap e vedi tutto il corredo sul sensore nuovo.</p>' +
      '<div class="sl2-search"><input id="sl2-simq" autocomplete="off" placeholder="Cerca corpo" value="' + esc(S.camQ) + '" aria-label="Cerca corpo da simulare" style="flex:1;height:48px;border:0;background:transparent"></div>' +
      list.map(function (c) {
        return '<button type="button" class="sl2-row" data-act="sim-pick" data-id="' + esc(c.id) + '"><span class="tx"><b>' + esc(c.n) + "</b></span></button>";
      }).join("") + preview;
  }
  function bagSheet() {
    var owned = ownedLenses();
    function side(map, id) {
      return owned.filter(function (lens) { return map[lens.u || lens.id]; });
    }
    var a = side(S.bagA);
    var b = side(S.bagB);
    return '<h2>Cosa porto oggi?</h2><p>Tocca A o B. Confronti la copertura, non il peso in grammi.</p>' +
      owned.map(function (lens) {
        var key = lens.u || lens.id;
        return '<div class="sl2-row" style="display:flex"><span class="tx"><b>' + esc(lens.n) + '</b></span>' +
          '<button type="button" class="chip' + (S.bagA[key] ? " on" : "") + '" data-act="bag" data-side="a" data-key="' + esc(key) + '">A</button>' +
          '<button type="button" class="chip' + (S.bagB[key] ? " on" : "") + '" data-act="bag" data-side="b" data-key="' + esc(key) + '">B</button></div>';
      }).join("") +
      "<p><b>A</b> " + countIt(a.length, "obiettivo", "obiettivi") + " · <b>B</b> " + countIt(b.length, "obiettivo", "obiettivi") + "</p>" +
      "<p>Buchi di A: " + L.coverageGaps(ranges(a)).map(function (g) { return g.label; }).join(", ") + ".</p>" +
      "<p>Buchi di B: " + L.coverageGaps(ranges(b)).map(function (g) { return g.label; }).join(", ") + ".</p>";
  }
  function gapSheet() {
    var gaps = L.coverageGaps(ranges(ownedLenses()));
    var gap = gaps[0];
    if (!gap) return "<p>Nessun buco da colmare.</p>";
    var fillers = L.gapFillers(gap, lenses, crop(), mounts(), kit.owned.map(function (r) { return r.u; }).concat(kit.wish.map(function (r) { return r.u; })));
    return "<h2>Colma il buco " + esc(gap.label) + "</h2><p>Obiettivi del catalogo, sull'attacco del corpo.</p>" +
      fillers.slice(0, 6).map(function (lens) {
        return '<div class="sl2-row" style="display:flex"><span class="tx"><b>' + esc(lens.n) + "</b><small>" + esc(L.priceLabel(lens.p)) + '</small></span>' +
          '<button type="button" class="chip" data-act="add-wish" data-u="' + esc(lens.u) + '">Wishlist</button></div>';
      }).join("");
  }
  function filterSheet() {
    var n = filtered().length;
    return "<h2>Filtri</h2><p data-live-count=\"" + n + "\">" + countIt(n, "obiettivo", "obiettivi") + " con questi filtri.</p>" +
      '<button type="button" class="chip' + (S.mountOn ? " on" : "") + '" data-act="mount-toggle">Solo attacco attivo</button> ' +
      '<button type="button" class="chip' + (S.olOnly ? " on" : "") + '" data-act="ol-toggle">Solo con giudizio OpticalLimits</button>' +
      '<div class="sl2-chips" style="margin-top:8px"><button type="button" class="chip' + (S.prime === "" ? " on" : "") + '" data-act="prime" data-prime="">Tutti</button>' +
      '<button type="button" class="chip' + (S.prime === "fissi" ? " on" : "") + '" data-act="prime" data-prime="fissi">Fissi</button>' +
      '<button type="button" class="chip' + (S.prime === "zoom" ? " on" : "") + '" data-act="prime" data-prime="zoom">Zoom</button></div>' +
      '<button type="button" class="cta" data-act="sheet-close">Mostra ' + n + "</button>";
  }
  function exifSheet() {
    if (S.sub === "match" && S.exifDraft) return matchSheet();
    return '<h2>Che fotografo sei?</h2><p class="sl2-note">Nessuna foto caricata. Solo conteggi EXIF, letti sul telefono.</p>' +
      "<p>1. Copia il prompt. 2. Lascialo lavorare sulle foto, in locale. 3. Importa il JSON.</p>" +
      '<textarea class="sl2-box" id="sl2-prompt" readonly>' + esc(L.EXIF_PROMPT) + "</textarea>" +
      '<button type="button" class="cta" data-act="copy-prompt">Copia il prompt</button>' +
      (S.copied ? '<p data-copied="1">Prompt copiato.</p>' : "") +
      '<label class="cta ghost" style="margin-top:8px">Importa file JSON<input id="sl2-exif-file" type="file" accept="application/json,.json" hidden></label>' +
      (S.exifErrors.length ? '<div class="sl2-warn" data-exif-error="1">' + S.exifErrors.map(esc).join("<br>") + "</div>" : "");
  }
  function matchSheet() {
    var pending = S.exifDraft.lenses.map(function (lens, i) {
      if (lens.matchU || lens.ignored) {
        var name = lens.matchU && lensByU[lens.matchU] ? lensByU[lens.matchU].n : "Ignorato";
        return "<p><b>" + esc(lens.lensModel) + "</b> → " + esc(name) + " (passo " + esc(lens.step || 0) + ")</p>";
      }
      var opts = (lens.candidates || []).map(function (u) {
        var lens2 = lensByU[u];
        return lens2 ? '<option value="' + esc(u) + '">' + esc(lens2.n) + "</option>" : "";
      }).join("");
      return '<div class="card" style="margin-top:8px" data-unmatched="1"><b>' + esc(lens.lensModel) + "</b>" +
        '<select data-i="' + i + '" data-act="manual-match" aria-label="Abbina a mano"><option value="">Scegli a mano</option>' + opts + "</select>" +
        '<button type="button" class="cta ghost" data-act="ignore" data-i="' + i + '">Ignora</button></div>';
    }).join("");
    var ready = S.exifDraft.lenses.every(function (l) { return l.matchU || l.ignored; });
    return "<h2>Abbina gli obiettivi</h2><p>Quattro passi: nome, focale e diaframma, intervallo, somiglianza. Se non basta, scegli tu o ignora.</p>" +
      pending + (ready ? '<button type="button" class="cta" data-act="exif-save">Vedi il profilo</button>' : "");
  }
  function profileSheet() {
    var prof = profile();
    if (!prof) return "<p>Nessun profilo.</p>";
    var impulse = L.impulseNotice(prof, ranges(wishLenses()));
    return '<p class="sl2-mini">Che fotografo sei</p><h2>' + esc(prof.title) + "</h2>" +
      '<div class="kpis"><span>' + esc(L.formatInt(prof.shots)) + " scatti</span>" +
      (prof.preferred ? "<span>" + esc(prof.preferred) + "</span>" : "") +
      (prof.aperture ? "<span>" + esc(prof.aperture) + "</span>" : "") + "</div>" +
      '<div class="card" style="padding:12px 14px 6px"><div style="display:flex;justify-content:space-between;margin-bottom:4px"><b>Quanto usi davvero il corredo</b></div>' +
      prof.rows.map(function (r) {
        return '<div class="ub' + (r.rare ? " low" : "") + '"><div class="r"><span>' + esc(r.lensModel) +
          (r.rare ? '<span class="nt">Quasi mai usata</span>' : "") + "</span><i>" + r.pct + '%</i></div><div class="bar"><span style="width:' + Math.max(4, r.pct) + '%"></span></div>' +
          (r.rare ? '<a class="rce" data-sell="1" href="' + esc(L.SELL_URL) + '" target="_blank" rel="noopener noreferrer">' + icon(I.swap) + "Vendi o permuta su RCE</a>" : "") +
          "</div>";
      }).join("") + "</div>" +
      (impulse ? '<div class="sl2-warn" data-impulse="1">' + esc(impulse) + "</div>" : "") +
      '<button type="button" class="cta" style="margin-top:12px" data-act="share-profile">' + icon(I.share) + "Condividi profilo</button>" +
      '<p class="sl2-foot">Riepilogo testuale: nessun dato sensibile</p>' +
      (S.copied ? '<p data-share="1">' + esc(S.copied) + "</p>" : "");
  }
  function backupSheet() {
    return "<h2>Backup sul telefono</h2>" +
      (S.backupError ? '<div class="sl2-warn" data-backup-error="1">' + esc(S.backupError) + "</div>" : "") +
      "<textarea class=\"sl2-box\" id=\"sl2-backup\" readonly>" + esc(L.serializeKit(kit)) + "</textarea>" +
      '<button type="button" class="cta" data-act="copy-backup">' + (S.copied === "json" ? "Copiato!" : "Copia JSON") + "</button>" +
      '<label class="cta ghost" style="margin-top:8px">Importa backup<input id="sl2-kit-file" type="file" accept="application/json,.json" hidden></label>' +
      '<button type="button" class="cta ghost" style="margin-top:8px" data-act="reset">Azzera corredo</button>';
  }
  function guideThumb(id) {
    var art = {
      crop: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><rect x="4" y="10" width="40" height="28" rx="3" fill="none" stroke="#4F3AD6" stroke-width="2" stroke-dasharray="4 3"/><rect x="13" y="16" width="22" height="16" rx="2" fill="#4F3AD6"/></svg>',
      blur: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><circle cx="16" cy="24" r="11" fill="#6D5CFF" opacity=".35"/><circle cx="33" cy="24" r="7" fill="#4F3AD6"/></svg>',
      formats: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><rect x="3" y="9" width="42" height="30" rx="3" fill="#EEEAFF" stroke="#4F3AD6" stroke-width="1.6"/><rect x="10" y="14" width="28" height="20" rx="2" fill="#A99EFF"/><rect x="16" y="18" width="16" height="12" rx="1.5" fill="#4F3AD6"/></svg>',
      ol: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><rect x="6" y="30" width="8" height="10" rx="2" fill="#A99EFF"/><rect x="20" y="20" width="8" height="20" rx="2" fill="#6D5CFF"/><rect x="34" y="10" width="8" height="30" rx="2" fill="#4F3AD6"/></svg>',
      mounts: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><circle cx="24" cy="24" r="17" fill="none" stroke="#4F3AD6" stroke-width="2.4"/><circle cx="24" cy="24" r="9" fill="#EEEAFF" stroke="#6D5CFF" stroke-width="2"/></svg>'
    };
    return art[id] || icon(I.book);
  }
  function guidePage() {
    if (S.guide) return guideOpen(S.guide);
    var n = kit.guideRead.length;
    var next = GUIDES.filter(function (g) { return kit.guideRead.indexOf(g.id) < 0; })[0];
    var segs = GUIDES.map(function (g) {
      return '<i class="' + (kit.guideRead.indexOf(g.id) >= 0 ? "on" : "") + '"></i>';
    }).join("");
    return '<div class="sl2-hd"><h1>Guida</h1></div><div class="sl2-main">' +
      '<section class="prog2">' + mtn() + '<div class="r"><span><small>Il tuo percorso</small><b>' + n + ' di 5 schede lette</b></span><span class="tm">' + icon(I.clock) + "3 min in tutto</span></div><div class=\"seg5\">" + segs + "</div></section>" +
      '<p class="sl2-mini">5 schede · zero muri di testo</p><div class="gl">' +
      GUIDES.map(function (g) {
        var done = kit.guideRead.indexOf(g.id) >= 0;
        var isNext = next && next.id === g.id;
        return '<button type="button" class="gcard' + (isNext ? " next" : "") + '" data-act="guide" data-guide="' + g.id + '"><span class="th">' + guideThumb(g.id) + '</span><span class="t"><b>' + esc(g.t) + '</b><span class="row">' + icon(I.clock) + esc(g.d) + (isNext ? '<span class="nx">Prossima</span>' : "") + "</span></span>" +
          '<span class="st' + (done ? " ok" : "") + '">' + (done ? icon(I.check) : "") + "</span></button>";
      }).join("") +
      '</div><section class="sl2-quiz"><span class="ic">' + icon(I.eye) + '</span><span class="t"><b>Metti alla prova l\'occhio</b><small>Mini-quiz · 3 domande</small></span>' +
      '<button type="button" class="go" data-act="quiz-start">Inizia</button></section></div>';
  }
  function guideOpen(id) {
    var g = GUIDES.filter(function (x) { return x.id === id; })[0];
    if (!g) return guidePage();
    var diagram = {
      crop: '<svg viewBox="0 0 280 90" width="100%" height="90"><rect x="20" y="10" width="160" height="70" fill="none" stroke="#4F3AD6" stroke-width="3"/><rect x="50" y="24" width="100" height="42" fill="#4F3AD633" stroke="#4F3AD6"/><text x="190" y="40" font-size="13" fill="#12142C">FF</text><text x="190" y="62" font-size="13" fill="#4F3AD6">APS-C</text></svg>',
      blur: '<svg viewBox="0 0 280 90" width="100%" height="90"><circle cx="70" cy="45" r="26" fill="#4F3AD6"/><circle cx="190" cy="45" r="16" fill="#A99EFF"/><text x="48" y="82" font-size="12" fill="#12142C">f/1,4 FF</text><text x="160" y="82" font-size="12" fill="#12142C">stesso f su APS-C</text></svg>',
      formats: '<svg viewBox="0 0 280 90" width="100%" height="90"><rect x="10" y="18" width="78" height="52" fill="#4F3AD6"/><rect x="100" y="26" width="62" height="40" fill="#6D5CFF"/><rect x="176" y="32" width="48" height="32" fill="#A99EFF"/></svg>',
      ol: '<svg viewBox="0 0 280 90" width="100%" height="90"><circle cx="46" cy="45" r="28" fill="none" stroke="#4F3AD6" stroke-width="8"/><text x="32" y="50" font-size="16" fill="#12142C">95</text><rect x="100" y="24" width="150" height="10" rx="5" fill="#4F3AD6"/><rect x="100" y="42" width="120" height="10" rx="5" fill="#6D5CFF"/><rect x="100" y="60" width="90" height="10" rx="5" fill="#E4DFF0"/></svg>',
      mounts: '<svg viewBox="0 0 280 90" width="100%" height="90"><circle cx="60" cy="45" r="24" fill="none" stroke="#4F3AD6" stroke-width="4"/><rect x="120" y="28" width="120" height="34" rx="8" fill="#EEEAFF" stroke="#4F3AD6"/><text x="140" y="50" font-size="13" fill="#12142C">attacco nativo</text></svg>'
    }[id];
    var text = {
      crop: "Il crop è il rapporto fra la diagonale del full frame e quella del tuo sensore. Moltiplica la focale: l'inquadratura si stringe.",
      blur: "Lo stesso diaframma, su un sensore più piccolo, sfoca di meno. Per lo sfondo conta il diaframma moltiplicato per il crop.",
      formats: "Full frame, APS-C e Micro 4/3 non sono marche: sono rettangoli diversi. Il corpo che scegli usa le misure vere del catalogo.",
      ol: "Il giudizio compare solo se esiste una recensione per quel modello e quell'attacco. Niente stima al posto del dato.",
      mounts: "Il filtro mostra gli obiettivi dell'attacco nativo. Un adattatore non entra nel conto: se non è in tabella, non filtriamo."
    }[id];
    return bar(g.t, true) + '<div class="sl2-main"><section class="card"><div class="sl2-diagram">' + diagram + "</div><p>" + text + "</p>" +
      '<button type="button" class="cta" data-act="guide-try" data-preset="' + g.p + '">Provalo nel calcolatore</button></section></div>';
  }
  function quizBlock() {
    if (S.quizStep >= QUIZ.length) {
      return '<div class="sl2-main"><section class="card"><h2>Risultato</h2><p data-quiz-score="' + S.quizScore + '">' + S.quizScore + " su 3</p>" +
        '<button type="button" class="cta" data-act="quiz-start">Rifai</button></section></div>';
    }
    var item = QUIZ[S.quizStep];
    return '<div class="sl2-main"><section class="card" data-quiz="1"><p class="sl2-mini">Domanda ' + (S.quizStep + 1) + " di 3</p><h2>" + esc(item.q) + "</h2>" +
      item.opts.map(function (op, i) {
        return '<button type="button" class="sl2-qopt" data-act="quiz-pick" data-i="' + i + '">' + esc(op) + "</button>";
      }).join("") + "</section></div>";
  }
  function sheet() {
    if (S.quiz) return "";
    var html = "";
    if (S.sheet === "ol") html = olSheet();
    else if (S.sheet === "body") html = bodySheet();
    else if (S.sheet === "add") html = addSheet();
    else if (S.sheet === "swap") html = simSheet();
    else if (S.sheet === "bag") html = bagSheet();
    else if (S.sheet === "gap") html = gapSheet();
    else if (S.sheet === "filters") html = filterSheet();
    else if (S.sheet === "exif") html = exifSheet();
    else if (S.sheet === "profile") html = profileSheet();
    else if (S.sheet === "backup") html = backupSheet();
    else if (S.sheet === "detail") html = detailSheet();
    if (!html) return "";
    return '<div class="sl2-sheet" data-act="sheet-close"><div class="sl2-panel" data-stop="1"><div class="sl2-grip"></div>' + html + "</div></div>";
  }
  function page() {
    if (S.quiz) return quizBlock();
    if (S.tab === "esplora") return esplora();
    if (S.tab === "corredo") return corredo();
    if (S.tab === "guida") return guidePage();
    if (S.step === 2) return sensorStep();
    if (S.step === 3) return resultStep();
    return home();
  }
  var paint = 0;
  function schedule() {
    if (paint) return;
    paint = requestAnimationFrame(function () {
      paint = 0;
      render();
    });
  }
  function render() {
    if (paint) { cancelAnimationFrame(paint); paint = 0; }
    var focusId = document.activeElement && document.activeElement.id;
    var caret = document.activeElement && document.activeElement.selectionStart;
    var html;
    try { html = page() + sheet() + nav(); }
    catch (e) {
      root.setAttribute("data-ready", "1");
      root.setAttribute("data-render-error", "1");
      var fallbackNav = "";
      try { fallbackNav = nav(); } catch (e2) { fallbackNav = ""; }
      root.innerHTML = '<div class="sl2-main"><section class="card"><h2>Qualcosa non torna</h2><p>Il corredo salvato non si può mostrare. Puoi azzerarlo e ricominciare.</p><button type="button" class="cta" data-act="reset">Azzera corredo</button></section></div>' + fallbackNav;
      return;
    }
    root.removeAttribute("data-render-error");
    root.innerHTML = html;
    root.setAttribute("data-ready", "1");
    root.setAttribute("data-tab", S.tab);
    if (focusId) {
      var el = document.getElementById(focusId);
      if (el) {
        el.focus();
        try { if (caret != null) el.setSelectionRange(caret, caret); } catch (e) {}
      }
    }
  }
  function refFrom(el) {
    var u = el.getAttribute("data-u");
    var id = el.getAttribute("data-id");
    if (u) return { u: u };
    if (id) return { id: id };
    return null;
  }
  function addOwned(ref) {
    if (!ref) return;
    var lens = resolve(ref);
    if (!lens || hasRef(kit.owned, lens)) return;
    kit.wish = kit.wish.filter(function (r) { return !((ref.u && r.u === ref.u) || (ref.id && r.id === ref.id)); });
    kit.owned.push(ref.u ? { u: ref.u } : { id: ref.id });
    kit.example = false;
    save();
  }
  function addWish(u) {
    if (!u || !lensByU[u]) return;
    if (hasRef(kit.wish, lensByU[u]) || hasRef(kit.owned, lensByU[u])) return;
    kit.wish.push({ u: u });
    kit.example = false;
    save();
  }
  function finishExif() {
    kit.exif = {
      version: 1,
      shots: S.exifDraft.shots,
      camera: S.exifDraft.camera,
      lenses: S.exifDraft.lenses.map(function (l) {
        return {
          lensModel: l.lensModel,
          focalLength: l.focalLength,
          focalLength35mm: l.focalLength35mm,
          fNumber: l.fNumber,
          count: l.count,
          matchU: l.matchU || null,
          ignored: l.ignored === true
        };
      })
    };
    save();
    S.sheet = "profile";
    S.sub = null;
    render();
  }
  function readFile(file, cb) {
    if (!file) return;
    var reader = new FileReader();
    reader.onload = function () { cb(String(reader.result || "")); };
    reader.onerror = function () { cb(""); };
    reader.readAsText(file);
  }
  function goSearch() {
    if (parseTyped(S.q) && S.calc.a1) {
      S.step = (body() || S.sensor) ? 3 : 2;
      if (S.step === 3) rememberCalc();
      push();
    }
    render();
  }
  function onClick(e) {
    var btn = e.target.closest("[data-act]");
    if (!btn || !root.contains(btn)) return;
    if (btn.classList.contains("sl2-sheet") && e.target.closest("[data-stop]")) return;
    var act = btn.getAttribute("data-act");
    if (act === "tab") return goTab(btn.getAttribute("data-tab"));
    if (act === "open-exif") { openSheet("exif"); return; }
    if (act === "focus-q") {
      var query = document.getElementById("sl2-q");
      if (query) query.focus();
      return;
    }
    if (act === "back") {
      if (depth > 0) history.back();
      else { S.step = 1; S.sheet = null; S.sub = null; S.guide = null; render(); }
      return;
    }
    if (act === "preset") {
      var p = PRESETS.filter(function (x) { return x.id === btn.getAttribute("data-preset"); })[0];
      if (p) usePreset(p);
      return;
    }
    if (act === "search-go") {
      e.preventDefault();
      goSearch();
      return;
    }
    if (act === "pick-lens") {
      pickLens(btn.getAttribute("data-u"));
      S.step = (body() || S.sensor) ? 3 : 2;
      if (S.step === 3) rememberCalc();
      push();
      render();
      return;
    }
    if (act === "resume" && kit.lastCalc) {
      S.calc = { f1: kit.lastCalc.f1, f2: kit.lastCalc.f2, a1: kit.lastCalc.a1, lensU: kit.lastCalc.lensU };
      if (knownBody(kit.lastCalc.bodyId)) kit.bodyId = kit.lastCalc.bodyId;
      S.step = 3;
      push();
      render();
      return;
    }
    if (act === "body") {
      var picked = btn.getAttribute("data-id");
      if (!knownBody(picked)) return;
      kit.bodyId = picked;
      S.sensor = null;
      kit.example = false;
      save();
      S.sheet = null;
      if (S.tab === "calcola" && S.calc.f1 && S.calc.a1) { S.step = 3; rememberCalc(); }
      settle();
      return;
    }
    if (act === "sensor") {
      S.sensor = SENSORS.filter(function (s) { return s.id === btn.getAttribute("data-id"); })[0] || null;
      if (S.calc.f1 && S.calc.a1) { S.step = 3; rememberCalc(); push(); }
      render();
      return;
    }
    if (act === "sheet") {
      S.q = "";
      S.camQ = "";
      S.exifErrors = [];
      if (btn.getAttribute("data-sheet") === "detail") S.detailU = btn.getAttribute("data-u");
      openSheet(btn.getAttribute("data-sheet"));
      return;
    }
    if (act === "sheet-close") {
      if (depth > 0) history.back();
      else { S.sheet = null; render(); }
      return;
    }
    if (act === "detail") {
      S.detailU = btn.getAttribute("data-u") || btn.getAttribute("data-id");
      openSheet("detail");
      return;
    }
    if (act === "add-owned") { addOwned(refFrom(btn)); S.sheet = null; S.tab = "corredo"; S.sub = "owned"; settle(); return; }
    if (act === "add-wish") { addWish(btn.getAttribute("data-u")); S.sheet = null; S.tab = "corredo"; S.sub = "wish"; settle(); return; }
    if (act === "bought") {
      var u = btn.getAttribute("data-u");
      kit.wish = kit.wish.filter(function (r) { return r.u !== u; });
      if (!hasRef(kit.owned, { u: u })) kit.owned.push({ u: u });
      kit.example = false;
      save();
      S.sub = "owned";
      render();
      return;
    }
    if (act === "view") { S.sub = btn.getAttribute("data-view") === "wish" ? "wish" : null; render(); return; }
    if (act === "genre") {
      var g = btn.getAttribute("data-genre");
      S.genre = S.genre === g ? "" : g;
      S.limit = 8;
      render();
      return;
    }
    if (act === "prime") { S.prime = btn.getAttribute("data-prime") || ""; S.limit = 8; render(); return; }
    if (act === "mount-toggle") { S.mountOn = !S.mountOn; render(); return; }
    if (act === "ol-toggle") { S.olOnly = !S.olOnly; render(); return; }
    if (act === "more") { S.limit = 80; render(); return; }
    if (act === "wishbar") { kit.showWish = !kit.showWish; save(); render(); return; }
    if (act === "pick-add") { S.pickU = btn.getAttribute("data-u"); render(); return; }
    if (act === "confirm-add") { addOwned({ u: S.pickU }); S.pickU = null; S.sheet = null; settle(); return; }
    if (act === "add-manual") {
      var mm = parseFloat(String((document.getElementById("sl2-mm") || {}).value || "").replace(",", "."));
      var ap = parseFloat(String((document.getElementById("sl2-f") || {}).value || "").replace(",", ".").replace(/^f\/?/i, ""));
      if (!(mm > 0) || !(ap > 0)) return;
      var id = "m-" + Math.random().toString(36).slice(2, 8);
      kit.manual.push({ id: id, name: Math.round(mm) + " mm " + L.formatF(ap), f1: mm, f2: mm, a1: ap, mount: (mounts() || [""])[0] || "" });
      kit.owned.push({ id: id });
      kit.example = false;
      save();
      S.sheet = null;
      settle();
      return;
    }
    if (act === "sim-pick") { S.simId = btn.getAttribute("data-id"); render(); return; }
    if (act === "sim-apply" && knownBody(S.simId)) {
      kit.bodyId = S.simId;
      kit.example = false;
      save();
      S.sheet = null;
      settle();
      return;
    }
    if (act === "bag") {
      var key = btn.getAttribute("data-key");
      var side = btn.getAttribute("data-side") === "b" ? S.bagB : S.bagA;
      if (side[key]) delete side[key];
      else side[key] = 1;
      render();
      return;
    }
    if (act === "example") { loadExample(); return; }
    if (act === "reset") { kit = L.emptyKit(); save(); S.sheet = null; S.sub = null; settle(); return; }
    if (act === "guide") {
      var id = btn.getAttribute("data-guide");
      if (kit.guideRead.indexOf(id) < 0) { kit.guideRead.push(id); save(); }
      S.guide = id;
      S.tab = "guida";
      S.quiz = false;
      push();
      render();
      return;
    }
    if (act === "guide-try") {
      var preset = PRESETS.filter(function (x) { return x.id === btn.getAttribute("data-preset"); })[0] || PRESETS[0];
      S.quiz = false;
      S.guide = null;
      S.tab = "calcola";
      usePreset(preset);
      return;
    }
    if (act === "quiz-start") { S.quiz = true; S.quizStep = 0; S.quizScore = 0; S.tab = "guida"; push(); render(); return; }
    if (act === "quiz-pick") {
      var item = QUIZ[S.quizStep];
      if (Number(btn.getAttribute("data-i")) === item.a) S.quizScore += 1;
      S.quizStep += 1;
      render();
      return;
    }
    if (act === "copy-prompt") {
      var text = L.EXIF_PROMPT;
      S.copied = "1";
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).catch(function () {});
      render();
      return;
    }
    if (act === "copy-backup") {
      var raw = L.serializeKit(kit);
      S.copied = "json";
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(raw).catch(function () {});
      } catch (e) {}
      render();
      setTimeout(function () {
        if (S.copied === "json") { S.copied = ""; render(); }
      }, 1600);
      return;
    }
    if (act === "ignore") {
      var idx = Number(btn.getAttribute("data-i"));
      if (S.exifDraft && S.exifDraft.lenses[idx]) S.exifDraft.lenses[idx].ignored = true;
      render();
      return;
    }
    if (act === "exif-save") { finishExif(); return; }
    if (act === "share-profile") {
      var prof = profile();
      if (!prof) return;
      var text = ["SensorLens", prof.title, prof.preferred, prof.aperture, L.formatInt(prof.shots) + " scatti", "Nessun dato sensibile"].join("\n");
      S.copied = text;
      if (navigator.share) navigator.share({ title: "SensorLens", text: text }).catch(function () {});
      else if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).catch(function () {});
      render();
    }
  }
  function onInput(e) {
    var el = e.target;
    if (!el || !root.contains(el)) return;
    if (el.id === "sl2-q" || el.id === "sl2-find" || el.id === "sl2-add") S.q = el.value;
    if (el.id === "sl2-cam" || el.id === "sl2-bodyq" || el.id === "sl2-simq") S.camQ = el.value;
    if (el.id === "sl2-q" || el.id === "sl2-find" || el.id === "sl2-add" || el.id === "sl2-cam" || el.id === "sl2-bodyq" || el.id === "sl2-simq") schedule();
  }
  function onChange(e) {
    var el = e.target;
    if (!el || !root.contains(el)) return;
    if (el.id === "sl2-exif-file") {
      readFile(el.files && el.files[0], function (text) {
        if (!text || text.length > 256 * 1024) {
          S.exifErrors = [text ? "Il file è troppo grande (massimo 256 KB)." : "JSON non leggibile."];
          S.exifDraft = null;
          render();
          return;
        }
        var data = null;
        try { data = JSON.parse(text); } catch (err) { data = null; }
        var checked = data ? L.validateExif(data) : { ok: false, errors: ["JSON non leggibile."] };
        if (!checked.ok) { S.exifErrors = checked.errors; S.exifDraft = null; render(); return; }
        var allow = mounts();
        S.exifErrors = [];
        S.exifDraft = checked.data;
        S.exifDraft.lenses = checked.data.lenses.map(function (lens) {
          var hit = L.matchLens(lens.lensModel, lenses, allow);
          lens.matchU = hit.lens ? hit.lens.u : null;
          lens.step = hit.step;
          lens.candidates = hit.candidates.map(function (c) { return c.u; });
          lens.ignored = false;
          return lens;
        });
        S.sub = "match";
        if (S.exifDraft.lenses.every(function (l) { return l.matchU; })) finishExif();
        else render();
      });
      return;
    }
    if (el.id === "sl2-kit-file") {
      readFile(el.files && el.files[0], function (text) {
        if (!text || text.length > 256 * 1024) {
          S.backupError = text ? "Il backup è troppo grande (massimo 256 KB)." : "Backup non leggibile.";
          render();
          return;
        }
        var data = null;
        try { data = JSON.parse(text); } catch (err) { data = null; }
        var parsed = null;
        try { parsed = data ? adoptKit(data) : null; } catch (err) { parsed = null; }
        if (!parsed) {
          S.backupError = "Backup non riconosciuto. Controlla il file e riprova.";
          render();
          return;
        }
        S.backupError = "";
        kit = parsed;
        save();
        S.sheet = null;
        render();
      });
      return;
    }
    if (el.getAttribute("data-act") === "manual-match") {
      var idx = Number(el.getAttribute("data-i"));
      if (S.exifDraft && S.exifDraft.lenses[idx] && el.value) {
        S.exifDraft.lenses[idx].matchU = el.value;
        S.exifDraft.lenses[idx].ignored = false;
        S.exifDraft.lenses[idx].step = 0;
      }
      render();
    }
  }
  function loadExample() {
    function u(slug) {
      var lens = lenses.filter(function (l) { return L.slugOf(l.u) === slug && l.m === "Sony FE"; })[0];
      return lens ? lens.u : "";
    }
    kit = L.emptyKit();
    kit.example = true;
    kit.bodyId = knownBody("sony-a6700") ? "sony-a6700" : null;
    ["sony-fe-24mm-f1-4-gm", "sony-fe-35mm-f1-4-gm", "sony-fe-85mm-f1-4-gm-ii"].forEach(function (slug) {
      var id = u(slug);
      if (id) kit.owned.push({ u: id });
    });
    ["viltrox-af-16mm-f1-8", "sony-fe-70-200mm-f4-g-oss"].forEach(function (slug) {
      var id = u(slug);
      if (id) kit.wish.push({ u: id });
    });
    save();
    S.tab = "corredo";
    S.sheet = null;
    render();
  }
  function boot() {
    var dbL = readJson("lensdb");
    var dbC = readJson("camdb");
    mountdb = readJson("mountdb");
    var rawVerdicts = readJson("ol-verdicts") || {};
    Object.keys(rawVerdicts).forEach(function (k) {
      if (k && k !== "__proto__" && k !== "constructor" && k !== "prototype") verdicts[k] = rawVerdicts[k];
    });
    lenses = (dbL && dbL.lenses) || [];
    cameras = ((dbC && dbC.cameras) || []).filter(function (c) { return c && c.st === "ok" && c.sw && c.sh && typeof c.id === "string" && typeof c.n === "string"; });
    lenses.forEach(function (lens) {
      if (lens && typeof lens.u === "string" && lens.u !== "__proto__") lensByU[lens.u] = lens;
    });
    cameras.forEach(function (c) {
      if (/^[a-z0-9-]{1,60}$/.test(c.id)) camById[c.id] = c;
    });
    var params = new URLSearchParams(location.search);
    var tab = params.get("tab");
    if (tab === "calcola" || tab === "esplora" || tab === "corredo" || tab === "guida") S.tab = tab;
    var stored = storageGet(L.STORAGE_KEY);
    if (stored) {
      try { kit = adoptKit(JSON.parse(stored)) || L.emptyKit(); }
      catch (e) { kit = L.emptyKit(); }
    } else kit = L.emptyKit();
    replaceNav();
    root.addEventListener("click", onClick);
    root.addEventListener("input", onInput);
    root.addEventListener("change", onChange);
    root.addEventListener("submit", function (e) {
      e.preventDefault();
      if (e.target && e.target.classList && e.target.classList.contains("sl2-search")) goSearch();
    });
    window.addEventListener("popstate", function () {
      if (!document.documentElement.classList.contains("sl2")) return;
      var st = history.state && history.state.sl2boot ? history.state : null;
      depth = st && st.depth ? st.depth : 0;
      if (!st) {
        S.tab = "calcola"; S.step = 1; S.sheet = null; S.sub = null; S.guide = null; S.quiz = false;
      } else {
        S.tab = st.tab || "calcola";
        S.step = st.step || 1;
        S.sheet = st.sheet || null;
        S.sub = st.sub || null;
        S.guide = st.guide || null;
        S.quiz = st.quiz === true;
      }
      render();
    });
    render();
    if (!storageGet(L.STORAGE_KEY)) {
      loadIdb().then(function (fromDb) {
        if (fromDb && !storageGet(L.STORAGE_KEY)) {
          kit = fromDb;
          save();
          render();
        }
      }).catch(function () {});
    }
  }

  try { boot(); }
  catch (e) { giveUp(); }
})();
