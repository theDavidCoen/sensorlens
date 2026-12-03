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
    search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
    user: '<circle cx="12" cy="8" r="3"/><path d="M5 19c1.5-3 3.5-4.5 7-4.5S17.5 16 19 19"/>',
    city: '<path d="M4 20V10l5-3v13M9 20V7l6-3v16M15 20v-8l5 2v6"/>',
    mount: '<path d="M3 18l5-8 4 5 3-4 6 7"/>',
    tele: '<circle cx="12" cy="12" r="3"/><path d="M4 12h5M15 12h5M12 4v5M12 15v5"/>',
    calc: '<path d="M6 4h12v16H6z"/><path d="M9 8h6M9 12h2M13 12h2M9 16h2M13 16h2"/>',
    compass: '<circle cx="12" cy="12" r="8"/><path d="M14.5 9.5l-1 4-4 1 1-4z"/>',
    bag: '<path d="M6 8h12l-1 12H7L6 8z"/><path d="M9 8V7a3 3 0 0 1 6 0v1"/>',
    book: '<path d="M5 5h9a4 4 0 0 1 4 4v11H8a3 3 0 0 0-3 3z"/><path d="M5 5v14"/>',
    back: '<path d="M15 5l-7 7 7 7"/>',
    fwd: '<path d="M9 5l7 7-7 7"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    heart: '<path d="M12 19s-7-4.4-7-9a4 4 0 0 1 7-2 4 4 0 0 1 7 2c0 4.6-7 9-7 9z"/>',
    check: '<path d="M5 12l5 5L20 7"/>',
    share: '<circle cx="6" cy="12" r="2"/><circle cx="17" cy="7" r="2"/><circle cx="17" cy="17" r="2"/><path d="M8 12l7-4M8 12l7 4"/>',
    bolt: '<path d="M13 3L6 13h6l-1 8 7-10h-6z"/>'
  };
  function logo() {
    return '<svg class="sl2-logo" viewBox="0 0 32 32" aria-hidden="true"><defs><linearGradient id="sl2g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6D5CFF"/><stop offset="1" stop-color="#3B2FE0"/></linearGradient></defs><rect width="32" height="32" rx="8" fill="url(#sl2g)"/><circle cx="16" cy="16" r="8.2" fill="none" stroke="#fff" stroke-width="1.6"/><circle cx="16" cy="16" r="2.2" fill="#1A1460"/></svg>';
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
  function rowHtml(lens, extra) {
    var c = crop();
    var eq1 = L.equivFocal(lens.f1, c);
    var eq2 = L.equivFocal(lens.f2 || lens.f1, c);
    var ap = L.equivAperture(lens.a1, c);
    var eq = Math.round(eq1) === Math.round(eq2) ? L.formatMm(eq1) : Math.round(eq1) + "-" + Math.round(eq2) + " mm";
    var v = verdict(lens);
    var pct = pctFor(lens);
    var badge = "";
    if (v) badge += '<span class="sl2-badge">OL ' + esc(v.overall) + "/" + esc(v.overall_max) + "</span>";
    if (pct != null) badge += '<span class="sl2-badge ' + (pct < 10 ? "rare" : "soft") + '" data-pct="' + pct + '">' + pct + "% scatti</span>";
    var owned = hasRef(kit.owned, lens);
    return '<button type="button" class="sl2-row" data-act="detail" data-u="' + esc(lens.u || "") + '" data-id="' + esc(lens.id || "") + '">' +
      '<span class="ph">' + icon(I.tele) + "</span><span class=\"tx\"><b>" + esc(lens.n) + "</b><small>" + esc(lens.m || lens.b) + badge +
      (pct != null && pct < 10 ? " · Quasi mai usata" : "") + "</small></span>" +
      '<span class="sl2-eq">' + esc(eq) + "<span>" + esc(L.formatF(ap)) + "</span></span>" +
      (owned ? '<span class="done-dot" aria-hidden="true">✓</span>' : (extra || "")) + "</button>";
  }
  function nav() {
    var items = [
      ["calcola", "Calcola", I.calc],
      ["esplora", "Esplora", I.compass],
      ["corredo", "Corredo", I.bag],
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
    return '<header class="sl2-hero">' +
      '<div class="sl2-top">' + logo() + '<div class="sl2-brand">SensorLens</div>' +
      '<button type="button" class="sl2-icon soft" data-act="tab" data-tab="guida" aria-label="Guida">' + icon(I.search) + "</button></div>" +
      "<h1>Trova il tuo equivalente <span>perfetto</span></h1>" +
      "<p>Focale e sfocato sul tuo sensore, in 3 tocchi.</p></header>" +
      '<div class="sl2-main sl2-overlap"><section class="card" data-step="1">' +
      '<div class="sl2-stepper"><i class="on"></i><i></i><i></i></div>' +
      '<div class="sl2-steplab"><span><b>Passo 1 di 3</b> · Obiettivo o focale</span><span>Sensore · Risultato</span></div>' +
      '<form class="sl2-search"><span aria-hidden="true">' + icon(I.search) + '</span>' +
      '<input id="sl2-q" inputmode="search" autocomplete="off" placeholder="Cerca obiettivo o scrivi «85»" value="' + esc(S.q) + '" aria-label="Cerca obiettivo o scrivi una focale">' +
      '<button class="sl2-go" type="button" data-act="search-go" aria-label="Avanti">' + icon(I.fwd) + "</button></form>" +
      (hits.length ? '<div id="sl2-hits">' + hits.map(function (lens) {
        return '<button type="button" class="sl2-row" data-act="pick-lens" data-u="' + esc(lens.u) + '"><span class="tx"><b>' + esc(lens.n) + "</b><small>" + esc(lens.m) + "</small></span></button>";
      }).join("") + "</div>" : "") +
      "</section>" +
      '<div class="sl2-hrow"><h2 class="sl2-h">Che foto vuoi fare oggi?</h2></div>' +
      '<div class="sl2-grid">' + PRESETS.map(function (p, i) {
        var ic = [I.user, I.city, I.mount, I.tele][i];
        return '<button type="button" class="sl2-preset" data-act="preset" data-preset="' + p.id + '"><span class="sl2-ico">' + icon(ic) + "</span><b>" + p.name + "</b><span>" + p.sub + "</span></button>";
      }).join("") + "</div>" +
      (resume ? '<div class="sl2-resume"><span class="sl2-ico">' + icon(I.bolt) + '</span><p><b>Ripeti l\'ultimo calcolo</b><small>' +
        esc((resume.bodyId && camById[resume.bodyId] ? camById[resume.bodyId].n + " · " : "") + Math.round(resume.f1) + " mm " + L.formatF(resume.a1)) +
        '</small></p><button type="button" class="cta slim" data-act="resume">1 tap</button></div>' : "") +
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
        return '<button type="button" class="sl2-row" data-act="body" data-id="' + esc(c.id) + '"><span class="ph">' +
          (c.img ? '<img alt="" src="' + esc(c.img) + '">' : icon(I.bag)) + '</span><span class="tx"><b>' + esc(c.n) + "</b><small>" + esc(c.b) + "</small></span></button>";
      }).join("") +
      '<p class="sl2-mini">Oppure un formato, in attesa del corpo</p><div class="sl2-chips">' +
      SENSORS.map(function (s) {
        return '<button type="button" class="chip' + (S.sensor && S.sensor.id === s.id ? " on" : "") + '" data-act="sensor" data-id="' + s.id + '">' + esc(s.name) + "</button>";
      }).join("") + "</div></section></div>";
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
        var max = v.overall_max === 10 ? 10 : 10;
        bars += '<div class="lab" style="display:flex;justify-content:space-between"><span>' + row[0] + "</span><b>" + esc(String(row[1]).replace(".", ",")) + '</b></div><div class="sl2-meter"><i style="width:' + Math.max(4, Math.min(100, (Number(row[1]) / max) * 100)) + '%"></i></div>';
      });
    }
    return bar("Risultato", true) + '<div class="sl2-main" data-step="3" id="sl2-result">' +
      '<p class="sl2-mini">' + esc(b ? b.n : (S.sensor ? S.sensor.name : "Full frame")) +
      (b ? " · crop " + L.formatIt(n.crop, 3) + "×" : "") + "</p>" +
      (lens ? "<p style=\"margin:0 0 8px;font-weight:700\">" + esc(lens.n) + "</p>" : "<p style=\"margin:0 0 8px\">" + esc(Math.round(S.calc.f1) + " mm " + L.formatF(S.calc.a1)) + "</p>") +
      '<section class="sl2-result"><div><p class="big">' + esc(focal) + '</p><p class="sub">focale equivalente</p>' +
      '<div class="sl2-fbox"><p class="big" style="font-size:32px">' + esc(L.formatF(n.a)) + '</p><p class="sub" style="margin:0">sfocato equivalente</p></div></div>' +
      '<div class="sl2-shot"><img alt="" src="hero/hero-768.webp"></div></section>' +
      (v ? '<section class="card sl2-ol" data-ol-card="1"><div class="sl2-olhead"><div class="sl2-ring" style="--p:' + Math.round(100 * Number(v.overall) / Number(v.overall_max || 100)) + '"><span>' + esc(v.overall) + '</span></div><div style="flex:1"><div style="display:flex;align-items:center;gap:8px">' +
        (logoSrc ? '<img alt="OpticalLimits" src="' + esc(logoSrc) + '" style="height:18px;width:auto">' : "<b>OpticalLimits</b>") +
        "<b>Giudizio</b></div>" + bars + "</div></div>" +
        '<div class="sl2-actions">' + (v.label ? '<span class="chip" style="pointer-events:none">' + esc(v.label) + "</span>" : "<span></span>") +
        '<button type="button" class="cta ghost slim" data-act="sheet" data-sheet="ol">Approfondisci</button></div></section>' : "") +
      '<div class="sl2-grid" style="margin-top:12px">' +
      '<button type="button" class="card sl2-guide" data-act="guide" data-guide="blur"><span class="mark">' + icon(I.tele) + "</span><span><b>Perché cambia lo sfocato?</b></span></button>" +
      '<button type="button" class="card sl2-guide" data-act="guide" data-guide="crop"><span class="mark">' + icon(I.compass) + "</span><span><b>Cos'è il crop factor?</b></span></button>" +
      "</div></div>";
  }
  function esplora() {
    var counts = genreCounts();
    var rows = filtered();
    var shown = rows.slice(0, S.limit);
    var b = body();
    var genres = [
      ["ritratto", "Ritratto", counts.ritratto, "fissi"],
      ["street", "Street", counts.street, "fissi"],
      ["viaggio", "Viaggio", counts.viaggio, "zoom"],
      ["tele", "Tele", counts.tele, ""]
    ];
    return '<div class="sl2-bar"><h2>Esplora</h2>' +
      (b ? '<button type="button" class="chip" data-act="tab" data-tab="corredo">' + esc(b.n.replace(/^Sony\s+/, "")) + "</button>" : '<button type="button" class="chip" data-act="sheet" data-sheet="body">Scegli il corpo</button>') +
      "</div><div class=\"sl2-main\">" +
      '<div class="sl2-search"><span>' + icon(I.search) + '</span><input id="sl2-find" autocomplete="off" placeholder="Cerca tra ' + esc(L.formatInt(lenses.length)) + ' obiettivi" value="' + esc(S.q) + '" aria-label="Cerca nel catalogo"></div>' +
      '<div class="sl2-chips"><button type="button" class="chip' + (S.mountOn ? " on" : "") + '" data-act="mount-toggle">' + esc(mountName()) + '</button>' +
      '<button type="button" class="chip' + (S.olOnly ? " on" : "") + '" data-act="ol-toggle">Con giudizio</button>' +
      '<button type="button" class="chip' + (S.prime === "fissi" ? " on" : "") + '" data-act="prime" data-prime="fissi">Fissi</button>' +
      '<button type="button" class="chip' + (S.prime === "zoom" ? " on" : "") + '" data-act="prime" data-prime="zoom">Zoom</button>' +
      '<button type="button" class="chip" data-act="sheet" data-sheet="filters">Filtri</button></div>' +
      '<p class="sl2-mini">Esplora per genere' + (b ? " · su " + esc(b.n.replace(/^Sony\s+/, "")) : "") + "</p>" +
      '<div class="sl2-chips">' + genres.map(function (g) {
        return '<button type="button" class="chip' + (S.genre === g[0] ? " on" : "") + '" data-act="genre" data-genre="' + g[0] + '"><b>' + g[1] + "</b><small> " + g[2] + "</small></button>";
      }).join("") + "</div>" +
      (S.genre ? '<p class="sl2-mini">' + esc(S.genre) + " · " + rows.length + "</p>" : "") +
      '<div id="sl2-list">' + shown.map(function (lens) { return rowHtml(lens, '<span class="sl2-ico" style="width:36px;height:36px">' + icon(I.plus) + "</span>"); }).join("") + "</div>" +
      (rows.length > shown.length ? '<button type="button" class="cta ghost" style="margin-top:12px" data-act="more">Vedi tutti i ' + rows.length + "</button>" : "") +
      '<p class="sl2-foot" data-count="' + rows.length + '">' + countIt(rows.length, "obiettivo", "obiettivi") + "</p></div>";
  }
  function mountName() {
    var b = body();
    if (!b || !mountdb) return "Attacco";
    var sys = mountdb.cameras[b.id];
    return (sys && mountdb.systems[sys] && mountdb.systems[sys].l) || "Attacco";
  }
  function coverageBlock() {
    var owned = ranges(ownedLenses());
    var wish = ranges(wishLenses());
    var fill = L.wishFillsGaps(owned, wish);
    var holes = fill.gaps.map(function (g) {
      var left = L.logPos(g.from);
      var right = L.logPos(g.to);
      return '<i class="sl2-hole" style="left:' + left + "%;width:" + Math.max(4, right - left) + '%"></i>';
    }).join("");
    function bars(list, cls) {
      return list.map(function (r) {
        var a = L.logPos(r[0]);
        var b = L.logPos(r[1]);
        var w = Math.max(8, b - a);
        return '<i class="' + cls + '" style="left:' + a + "%;width:" + w + '%"></i>';
      }).join("");
    }
    var note = "";
    if (fill.gaps.length && fill.open.length === 0) note = '<p class="sl2-note">' + (fill.gaps.length === 1 ? "La wishlist colma il buco" : "La wishlist colma i " + fill.gaps.length + " buchi") + "</p>";
    else if (fill.gaps.length) note = '<p class="sl2-warn">' + countIt(fill.gaps.length, "buco", "buchi") + " nella copertura</p>";
    return '<section class="card" style="margin-top:12px" data-coverage="1"><div class="sl2-hrow"><b>Copertura focale</b>' +
      '<button type="button" class="sl2-linkish" data-act="wishbar">' + (kit.showWish ? "Wishlist on" : "Mostra wishlist") + "</button></div>" +
      '<div class="sl2-track">' + holes + bars(owned, "sl2-own") + (kit.showWish ? bars(wish, "sl2-wishbar") : "") + "</div>" +
      '<div class="sl2-ticks"><span>16</span><span>24</span><span>35</span><span>50</span><span>85</span><span>135</span><span>200+</span></div>' +
      note +
      (fill.open.length ? '<button type="button" class="cta ghost" data-act="sheet" data-sheet="gap">Colma il buco</button>' : "") +
      "</section>";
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
      return bar("Il mio corredo", false) + '<div class="sl2-main" data-empty="1">' + banner +
        '<section class="card sl2-empty"><div class="sl2-ico" style="margin:0 auto">' + icon(I.bag) + "</div>" +
        "<h2>Il tuo corredo parte da qui</h2><p>Due tocchi: scegli il corpo, poi aggiungi un obiettivo.</p>" +
        '<button type="button" class="cta" data-act="sheet" data-sheet="body">Scegli la fotocamera</button>' +
        '<button type="button" class="cta ghost" style="margin-top:8px" data-act="example">Prova con un esempio</button></section></div>';
    }
    var list = view === "wish" ? wish : owned;
    var impulse = L.impulseNotice(prof, ranges(wish));
    return '<div class="sl2-bar"><h2>Il mio corredo</h2>' +
      '<button type="button" class="sl2-icon" data-act="sheet" data-sheet="backup" aria-label="Backup">' + icon(I.share) + "</button></div>" +
      '<div class="sl2-main">' + banner +
      '<div class="sl2-pills"><button type="button" data-act="view" data-view="owned" class="' + (view === "owned" ? "on" : "") + '">Possiedo ' + owned.length + '</button>' +
      '<button type="button" data-act="view" data-view="wish" class="' + (view === "wish" ? "on" : "") + '">Wishlist ' + wish.length + "</button></div>" +
      (b ? '<div class="sl2-body"><span class="ph" style="background:rgba(255,255,255,.16);color:#fff;display:grid;place-items:center;width:48px;height:48px;border-radius:12px;overflow:hidden">' +
        (b.img ? '<img alt="" src="' + esc(b.img) + '" style="width:48px;height:48px;object-fit:cover">' : icon(I.bag)) +
        '</span><p><b>' + esc(b.n) + "</b><small>Corpo attivo · crop " + L.formatIt(crop(), 3) + '×</small></p><button type="button" data-act="sheet" data-sheet="body">Cambia</button></div>' :
        '<button type="button" class="cta" data-act="sheet" data-sheet="body">Scegli la fotocamera</button>') +
      coverageBlock() +
      '<p class="sl2-mini">' + (view === "wish" ? countIt(wish.length, "desiderio", "desideri") : countIt(owned.length, "obiettivo posseduto", "obiettivi posseduti")) + (b ? " · equivalente su " + esc(b.n.replace(/^Sony\s+/, "")) : "") + "</p>" +
      (list.length ? list.map(function (lens) {
        if (view === "wish") return wishCard(lens);
        return rowHtml(lens, "");
      }).join("") : '<p class="sl2-foot">Niente in questa lista.</p>') +
      '<div class="sl2-actions"><button type="button" class="cta" data-act="sheet" data-sheet="add">Aggiungi</button>' +
      '<button type="button" class="cta ghost" data-act="sheet" data-sheet="swap">E se cambio corpo?</button></div>' +
      '<button type="button" class="cta ghost" style="margin-top:8px" data-act="sheet" data-sheet="bag">Cosa porto oggi?</button>' +
      (impulse ? '<div class="sl2-warn" data-impulse="1">' + esc(impulse) + ' <button type="button" class="sl2-linkish" data-act="view" data-view="wish">Wishlist</button></div>' : "") +
      exifCard(prof) + "</div>";
  }
  function wishCard(lens) {
    var c = crop();
    var eq = L.formatMm(L.equivFocal(lens.f1, c));
    var v = verdict(lens);
    return '<article class="card sl2-wish" data-wish="1" style="margin-top:10px;border:1.5px dashed #C9C2E4">' +
      "<b>" + esc(lens.n) + "</b><p style=\"margin:4px 0;color:#4A4C68\">" + esc(eq) + " · " + esc(L.formatF(L.equivAperture(lens.a1, c))) +
      (v ? " · OL " + esc(v.overall) + "/" + esc(v.overall_max) : "") + "</p>" +
      '<p style="margin:0 0 8px"><b>' + esc(L.priceLabel(lens.p)) + "</b></p>" +
      '<div class="sl2-actions"><a class="cta ghost" data-rce="1" href="' + esc(L.rceUrl(lens.u)) + '" target="_blank" rel="noopener noreferrer">Cerca su RCE</a>' +
      '<button type="button" class="cta green" data-act="bought" data-u="' + esc(lens.u) + '">L\'ho comprata!</button></div></article>';
  }
  function exifCard(prof) {
    if (!prof) {
      return '<section class="card" data-exif="entry" style="margin-top:14px"><p class="sl2-mini">Che fotografo sei?</p><h2 style="margin:0 0 8px">Scopri come usi davvero il corredo</h2>' +
        "<p>0 foto caricate. 0 permessi sulla galleria. 0 server. Solo un JSON di conteggi, letto sul telefono.</p>" +
        '<button type="button" class="cta" data-act="sheet" data-sheet="exif">Inizia</button></section>';
    }
    return '<section class="sl2-body" data-exif="ready" style="display:block"><p class="k" style="letter-spacing:.08em;font-size:12px">CHE FOTOGRAFO SEI</p><h2 style="margin:4px 0 10px">' + esc(prof.title) + "</h2>" +
      '<div class="sl2-grid"><div class="card" style="color:#12142C"><b>' + esc(prof.preferred) + '</b><small>focale eq. preferita</small></div>' +
      '<div class="card" style="color:#12142C"><b>' + esc(prof.aperture) + "</b><small>apertura più usata</small></div></div>" +
      '<p style="margin:10px 0">' + esc(L.formatInt(prof.shots)) + " scatti</p>" +
      '<div class="sl2-actions"><button type="button" class="cta on-card" data-act="sheet" data-sheet="profile">Apri dettagli</button>' +
      '<button type="button" class="cta glass" data-act="sheet" data-sheet="exif">Aggiorna JSON</button></div></section>';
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
    var rare = prof.rare || [];
    var impulse = L.impulseNotice(prof, ranges(wishLenses()));
    return '<p class="sl2-mini">Che fotografo sei</p><h2>' + esc(prof.title) + "</h2>" +
      "<p>" + esc(L.formatInt(prof.shots)) + " scatti · " + esc(prof.preferred) + " · " + esc(prof.aperture) + "</p>" +
      prof.rows.map(function (r) {
        return '<div class="sl2-usage"><div class="lab"><span>' + esc(r.lensModel) + (r.rare ? " · Quasi mai usata" : "") + "</span><b>" + r.pct + '%</b></div><div class="sl2-meter"><i style="width:' + r.pct + "%;background:" + (r.rare ? "#C2410C" : "#4F3AD6") + '"></i></div></div>';
      }).join("") +
      (impulse ? '<div class="sl2-warn" data-impulse="1">' + esc(impulse) + "</div>" : "") +
      (rare.length ? '<a class="cta" data-sell="1" style="margin-top:12px" href="' + esc(L.SELL_URL) + '" target="_blank" rel="noopener noreferrer">Vendi o permuta su RCE</a>' : "") +
      '<button type="button" class="cta ghost" style="margin-top:8px" data-act="share-profile">Condividi profilo</button>' +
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
  function guidePage() {
    if (S.guide) return guideOpen(S.guide);
    var n = kit.guideRead.length;
    var next = GUIDES.filter(function (g) { return kit.guideRead.indexOf(g.id) < 0; })[0];
    return '<div class="sl2-bar"><h2>Guida</h2></div><div class="sl2-main">' +
      '<section class="sl2-body" style="display:block"><p class="k" style="letter-spacing:.08em;font-size:12px">IL TUO PERCORSO</p><h2 style="margin:4px 0">' + n + " di 5 schede lette</h2>" +
      '<div class="sl2-progress"><i style="width:' + (n / 5 * 100) + '%"></i></div></section>' +
      '<p class="sl2-mini">5 schede · zero muri di testo</p>' +
      GUIDES.map(function (g) {
        var done = kit.guideRead.indexOf(g.id) >= 0;
        return '<button type="button" class="card sl2-guide" style="margin-top:10px" data-act="guide" data-guide="' + g.id + '"><span class="mark">' + icon(I.book) + "</span><span style=\"flex:1\"><b>" + esc(g.t) + "</b><small style=\"display:block;color:#4A4C68\">" + g.d + (next && next.id === g.id ? " · Prossima" : "") + "</small></span>" +
          (done ? '<span class="done-dot">✓</span>' : '<span class="todo-dot"></span>') + "</button>";
      }).join("") +
      '<section class="sl2-quiz"><h2 style="margin:0 0 6px">Metti alla prova l\'occhio</h2><p>Mini-quiz · 3 domande</p>' +
      '<button type="button" class="cta" data-act="quiz-start" style="background:#fff;color:#12142C">Inizia</button></section></div>';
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
