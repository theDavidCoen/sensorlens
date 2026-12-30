/* SensorLens v2 pure logic. No DOM. Browser global SL2 and CommonJS. */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  root.SL2 = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  var APP_VERSION = "2.7.0";
  var TESTER_CARD = true;
  var TESTER_GROUP_URL = "https://groups.google.com/g/sensorlens-tester";
  var STORAGE_KEY = "sensorlens.v2";
  var IDB_NAME = "sensorlens-v2";
  var RCE_ORIGIN = "https://www.rcefoto.com";
  var SELL_URL = "https://www.rcefoto.com/vendi-o-scambia-il-tuo-usato-fotografico";
  var FF_DIAG = Math.hypot(36, 24);

  function cropFactor(sw, sh) {
    var s = Math.hypot(Number(sw), Number(sh));
    if (!isFinite(s) || s <= 0) return null;
    return FF_DIAG / s;
  }

  function equivFocal(mm, crop) {
    var n = Number(mm) * Number(crop);
    return isFinite(n) ? n : null;
  }

  function equivAperture(f, crop) {
    var n = Number(f) * Number(crop);
    return isFinite(n) ? n : null;
  }

  function formatIt(n, digits) {
    if (n == null || !isFinite(Number(n))) return "";
    return Number(n).toFixed(digits == null ? 1 : digits).replace(".", ",");
  }

  function formatMm(mm) {
    if (mm == null || !isFinite(Number(mm))) return "";
    return String(Math.round(Number(mm))) + " mm";
  }

  function formatF(f) {
    if (f == null || !isFinite(Number(f))) return "";
    return "f/" + formatIt(Math.round(Number(f) * 10) / 10, 1);
  }

  function formatInt(n) {
    var s = String(Math.round(Number(n) || 0));
    return s.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  }

  function logPos(mm) {
    var a = Math.log(16);
    var b = Math.log(220);
    var x = (Math.log(Math.min(220, Math.max(16, Number(mm)))) - a) / (b - a);
    if (!isFinite(x)) return 0;
    return Math.round(x * 1000) / 10;
  }

  function coverageGaps(ranges) {
    var list = ranges || [];
    // Wide hole is below 28 mm eq. A 35 mm eq lens (for example XF 23 mm on APS-C) is already wide.
    var wide = !list.some(function (r) { return r[0] < 28 && r[1] > 16; });
    var tele = !list.some(function (r) { return r[1] >= 135 && r[0] < 320; });
    var out = [];
    if (wide) out.push({ id: "wide", label: "sotto 28 mm eq.", from: 16, to: 28 });
    if (tele) out.push({ id: "tele", label: "oltre 135 mm eq.", from: 135, to: 220 });
    return out;
  }

  function rangeCoversGap(range, gap) {
    if (!range || !gap) return false;
    if (gap.id === "wide") return range[0] < 28 && range[1] > 16;
    if (gap.id === "tele") return range[1] >= 135 && range[0] < 320;
    return range[0] < gap.to && range[1] > gap.from;
  }

  function wishFillsGaps(ownedRanges, wishRanges) {
    var gaps = coverageGaps(ownedRanges);
    var filled = [];
    var open = [];
    gaps.forEach(function (g) {
      var ok = (wishRanges || []).some(function (r) { return rangeCoversGap(r, g); });
      (ok ? filled : open).push(g);
    });
    return { gaps: gaps, filled: filled, open: open };
  }

  function normalizeName(s) {
    return String(s || "")
      .toLowerCase()
      .replace(/f\s*\//g, "f")
      .replace(/,/g, ".")
      .replace(/mm/g, " ")
      .replace(/[^a-z0-9.]+/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function parseLensModel(s) {
    var t = String(s || "").toLowerCase().replace(/,/g, ".");
    var focal = t.match(/(\d+(?:\.\d+)?)\s*(?:-\s*(\d+(?:\.\d+)?))?\s*mm/);
    var ap = t.match(/f\s*\/?\s*(\d+(?:\.\d+)?)(?:\s*(?:-|–)\s*(\d+(?:\.\d+)?))?/);
    var f1 = focal ? Number(focal[1]) : null;
    var f2 = focal && focal[2] ? Number(focal[2]) : f1;
    var a1 = ap ? Number(ap[1]) : null;
    var a2 = ap && ap[2] ? Number(ap[2]) : a1;
    return { f1: f1, f2: f2, a1: a1, a2: a2 };
  }

  function tokensOf(s) {
    return normalizeName(s).split(" ").filter(Boolean);
  }

  function tokenScore(a, b) {
    var A = {};
    var B = {};
    var keys = {};
    tokensOf(a).forEach(function (t) { A[t] = 1; keys[t] = 1; });
    tokensOf(b).forEach(function (t) { B[t] = 1; keys[t] = 1; });
    var inter = 0;
    var uni = 0;
    Object.keys(keys).forEach(function (k) {
      uni++;
      if (A[k] && B[k]) inter++;
    });
    return uni ? inter / uni : 0;
  }

  function mountOk(lens, mounts) {
    if (!mounts || !mounts.length) return true;
    return mounts.indexOf(lens.m) >= 0;
  }

  function near(a, b, tol) {
    if (a == null || b == null) return false;
    return Math.abs(Number(a) - Number(b)) <= (tol == null ? 0.15 : tol);
  }

  function lensSpan(lens) {
    return [Number(lens.f1), Number(lens.f2 || lens.f1)];
  }

  function overlap(a1, a2, b1, b2) {
    return Math.min(a2, b2) + 0.2 >= Math.max(a1, b1);
  }

  function byScore(list, model) {
    return list.slice().sort(function (a, b) {
      return tokenScore(b.n, model) - tokenScore(a.n, model);
    });
  }

  function uniqueOrNull(sorted, model, lead) {
    if (!sorted.length) return null;
    if (sorted.length === 1) return sorted[0];
    var s0 = tokenScore(sorted[0].n, model);
    var s1 = tokenScore(sorted[1].n, model);
    if (s0 >= s1 + (lead == null ? 0.12 : lead) && s0 >= 0.34) return sorted[0];
    return null;
  }

  function matchLens(model, lenses, mounts) {
    var list = (lenses || []).filter(function (l) { return mountOk(l, mounts); });
    var n = normalizeName(model);
    var exact = list.filter(function (l) { return normalizeName(l.n) === n; });
    if (exact.length === 1) return { step: 1, lens: exact[0], candidates: exact };
    if (exact.length > 1) return { step: 1, lens: null, candidates: exact.slice(0, 8) };

    var spec = parseLensModel(model);
    if (spec.f1 && spec.a1) {
      var step2 = list.filter(function (l) {
        var span = lensSpan(l);
        return near(span[0], spec.f1, 0.6) && near(span[1], spec.f2 || spec.f1, 0.6) && near(l.a1, spec.a1, 0.15);
      });
      var ranked = byScore(step2, model);
      var pick = uniqueOrNull(ranked, model, 0.05);
      if (pick) return { step: 2, lens: pick, candidates: ranked.slice(0, 8) };
      if (ranked.length) return { step: 2, lens: null, candidates: ranked.slice(0, 8) };
    }

    if (spec.f1) {
      var step3 = list.filter(function (l) {
        var span = lensSpan(l);
        return overlap(span[0], span[1], spec.f1, spec.f2 || spec.f1);
      });
      var ranked3 = byScore(step3, model);
      var pick3 = uniqueOrNull(ranked3, model, 0.15);
      if (pick3) return { step: 3, lens: pick3, candidates: ranked3.slice(0, 8) };
      if (ranked3.length && ranked3.length <= 8) return { step: 3, lens: null, candidates: ranked3 };
    }

    var fuzzy = byScore(list, model).filter(function (l) {
      var score = tokenScore(l.n, model);
      if (score < 0.55) return false;
      if (!spec.f1) return true;
      var span = lensSpan(l);
      return overlap(span[0], span[1], spec.f1, spec.f2 || spec.f1);
    });
    var pick4 = uniqueOrNull(fuzzy, model, 0.08);
    if (pick4) return { step: 4, lens: pick4, candidates: fuzzy.slice(0, 8) };
    return { step: 0, lens: null, candidates: (fuzzy.length ? fuzzy : byScore(list, model)).slice(0, 5) };
  }

  var FORBIDDEN_KEYS = {
    path: 1, filepath: 1, file: 1, filename: 1, filenames: 1, folder: 1, directory: 1,
    gps: 1, latitude: 1, longitude: 1, lat: 1, lon: 1, altitude: 1,
    date: 1, datetime: 1, datetimeoriginal: 1, createdate: 1, modifydate: 1,
    preview: 1, thumbnail: 1, makernote: 1, serial: 1, serialnumber: 1,
    artist: 1, copyright: 1, usercomment: 1, imageuniqueid: 1, gpslatitude: 1, gpslongitude: 1
  };

  function looksLikePii(value) {
    if (typeof value !== "string") return false;
    if (/[\\]/.test(value)) return true;
    if (/:\/\//.test(value)) return true;
    if (/^\s*\//.test(value)) return true;
    if (/\.(jpe?g|nef|cr2|cr3|arw|dng|raf|rw2|orf|png|heic|webp|tiff?)\s*$/i.test(value)) return true;
    if (/[+-]?\d{1,3}\.\d+\s*,\s*[+-]?\d{1,3}\.\d+/.test(value)) return true;
    return false;
  }

  var EXIF_MAX_LENSES = 200;
  var EXIF_MAX_MODEL = 120;
  var EXIF_MAX_COUNT = 1e7;
  var EXIF_MAX_DEPTH = 16;

  function walkForbidden(root, errors) {
    var seen = new Set();
    var stack = [{ node: root, depth: 0 }];
    while (stack.length) {
      var cur = stack.pop();
      var node = cur.node;
      if (!node || typeof node !== "object") continue;
      if (seen.has(node)) continue;
      seen.add(node);
      if (cur.depth > EXIF_MAX_DEPTH) {
        errors.push("JSON troppo profondo.");
        return;
      }
      var keys;
      try { keys = Object.keys(node); } catch (e) { errors.push("JSON non valido."); return; }
      for (var i = 0; i < keys.length; i++) {
        var k = keys[i];
        if (FORBIDDEN_KEYS[String(k).toLowerCase()]) errors.push("Campo non ammesso: " + k);
        var v;
        try { v = node[k]; } catch (e) { errors.push("JSON non valido."); return; }
        if (typeof v === "string") {
          if (v.length > 4000 || looksLikePii(v)) errors.push("Valore non ammesso nel campo " + k);
        } else if (v && typeof v === "object") stack.push({ node: v, depth: cur.depth + 1 });
      }
    }
  }

  function validateExif(obj) {
    var errors = [];
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
      return { ok: false, errors: ["Il file non è un oggetto JSON."], data: null };
    }
    if (Array.isArray(obj.lenses) && obj.lenses.length > EXIF_MAX_LENSES) {
      return { ok: false, errors: ["Troppi obiettivi (massimo 200)."], data: null };
    }
    walkForbidden(obj, errors);
    var allowed = { version: 1, shots: 1, camera: 1, lenses: 1 };
    Object.keys(obj).forEach(function (k) {
      if (!allowed[k]) errors.push("Campo non previsto: " + k);
    });
    if (obj.version !== 1) errors.push("version deve essere 1.");
    if (!Number.isInteger(obj.shots) || obj.shots < 0 || obj.shots > EXIF_MAX_COUNT) errors.push("shots deve essere un intero fra 0 e 10000000.");
    if (typeof obj.camera !== "string" || !obj.camera.trim() || obj.camera.length > 80) errors.push("camera deve essere solo il nome del corpo.");
    if (!Array.isArray(obj.lenses) || !obj.lenses.length) errors.push("lenses deve essere un elenco non vuoto.");
    var lensKeys = { lensmodel: 1, focallength: 1, focallength35mm: 1, fnumber: 1, count: 1 };
    (Array.isArray(obj.lenses) ? obj.lenses : []).forEach(function (lens, i) {
      if (!lens || typeof lens !== "object" || Array.isArray(lens)) {
        errors.push("Obiettivo " + (i + 1) + " non valido.");
        return;
      }
      Object.keys(lens).forEach(function (k) {
        if (!lensKeys[k.toLowerCase()]) errors.push("Campo non previsto in lenses[" + i + "]: " + k);
      });
      if (typeof lens.lensModel !== "string" || !lens.lensModel.trim() || lens.lensModel.length > EXIF_MAX_MODEL) errors.push("lensModel mancante o troppo lungo (" + (i + 1) + ").");
      if (typeof lens.focalLength !== "number" || !(lens.focalLength > 0)) errors.push("focalLength non valido (" + (i + 1) + ").");
      if (lens.focalLength35mm != null && (typeof lens.focalLength35mm !== "number" || !(lens.focalLength35mm > 0))) {
        errors.push("focalLength35mm non valido (" + (i + 1) + ").");
      }
      if (typeof lens.fNumber !== "number" || !(lens.fNumber > 0)) errors.push("fNumber non valido (" + (i + 1) + ").");
      if (!Number.isInteger(lens.count) || lens.count < 1 || lens.count > EXIF_MAX_COUNT) errors.push("count non valido (" + (i + 1) + ").");
    });
    if (errors.length) return { ok: false, errors: errors, data: null };
    return {
      ok: true,
      errors: [],
      data: {
        version: 1,
        shots: obj.shots,
        camera: obj.camera.trim(),
        lenses: obj.lenses.map(function (lens) {
          return {
            lensModel: lens.lensModel.trim(),
            focalLength: lens.focalLength,
            focalLength35mm: lens.focalLength35mm == null ? null : lens.focalLength35mm,
            fNumber: lens.fNumber,
            count: lens.count
          };
        })
      }
    };
  }

  function pctOf(count, sum) {
    if (!sum) return 0;
    return Math.round(100 * count / sum);
  }

  function photographerProfile(exif, crop) {
    var c = Number(crop) || 1;
    var lenses = (exif && exif.lenses) || [];
    var sum = lenses.reduce(function (a, l) { return a + (l.ignored ? 0 : (l.count || 0)); }, 0);
    var rows = lenses.filter(function (l) { return !l.ignored; }).map(function (l) {
      var f1 = Number(l.focalLength);
      var f2 = f1;
      var eq1 = equivFocal(f1, c);
      var eq2 = eq1;
      return {
        lensModel: l.lensModel,
        matchU: l.matchU || null,
        count: l.count,
        pct: pctOf(l.count, sum),
        focalLength: f1,
        fNumber: l.fNumber,
        eq1: eq1,
        eq2: eq2,
        rare: pctOf(l.count, sum) < 10
      };
    });
    var totalShots = exif && Number.isInteger(exif.shots) ? exif.shots : sum;
    var portrait = 0;
    var street = 0;
    var tele = 0;
    var wide = 0;
    var long = 0;
    rows.forEach(function (r) {
      var mid = r.eq1;
      if (mid >= 70 && mid <= 160) portrait += r.count;
      if (mid >= 24 && mid <= 48) street += r.count;
      if (mid >= 135) tele += r.count;
      if (mid < 35) wide += r.count;
      if (mid >= 70) long += r.count;
    });
    var dominant = rows.slice().sort(function (a, b) { return b.count - a.count; })[0] || null;
    var title = "Fotografo versatile";
    if (sum && portrait / sum >= 0.5 && dominant && dominant.fNumber <= 2.2 && dominant.eq1 >= 70) title = "Ritrattista a grande apertura";
    else if (sum && street / sum >= 0.45) title = "Fotografo di strada";
    else if (sum && tele / sum >= 0.45) title = "Fotografo con il tele";
    else if (sum && wide > 0 && long > 0) title = "Fotografo da viaggio";
    var preferred = "";
    if (dominant) preferred = Math.round(dominant.focalLength) + "-" + Math.round(dominant.eq1) + " mm";
    var aperture = dominant ? formatF(dominant.fNumber) : "";
    return {
      title: title,
      shots: totalShots,
      preferred: preferred,
      aperture: aperture,
      rows: rows,
      rare: rows.filter(function (r) { return r.rare; })
    };
  }

  function impulseNotice(profile, wishRanges) {
    if (!profile) return null;
    var rareWide = (profile.rows || []).filter(function (r) { return r.rare && r.eq1 < 40; })[0];
    if (!rareWide) return null;
    var wishWide = (wishRanges || []).some(function (r) { return r[0] < 40; });
    if (!wishWide) return null;
    return "Prima di un altro grandangolo: il " + Math.round(rareWide.focalLength) + " mm fa il " + rareWide.pct + "% dei tuoi scatti";
  }

  function emptyKit() {
    return {
      v: 2,
      bodyId: null,
      owned: [],
      wish: [],
      manual: [],
      lastCalc: null,
      guideRead: [],
      exif: null,
      example: false,
      showWish: true,
      kits: [],
      activeKitId: null,
      theme: "light"
    };
  }

  function stampKits(kit) {
    if (!Array.isArray(kit.kits)) kit.kits = [];
    var seen = {};
    kit.kits = kit.kits.filter(function (k) {
      if (!k || !cleanKitId(k.id) || seen[k.id]) return false;
      seen[k.id] = 1;
      k.sys = cleanSys(k.sys);
      k.bodyId = cleanBodyId(k.bodyId);
      return true;
    }).slice(0, 12);
    if (!kit.kits.length) {
      var id = "k-migrated";
      kit.kits = [{ id: id, bodyId: kit.bodyId || null, sys: "" }];
      kit.activeKitId = id;
      kit.owned.forEach(function (r) { if (!r.kitId) r.kitId = id; });
      kit.wish.forEach(function (r) { if (!r.kitId) r.kitId = id; });
    }
    if (!cleanKitId(kit.activeKitId) || !kit.kits.some(function (k) { return k.id === kit.activeKitId; })) {
      kit.activeKitId = kit.kits[0].id;
    }
    var active = null;
    kit.kits.forEach(function (k) { if (k.id === kit.activeKitId) active = k; });
    if (active && active.bodyId) kit.bodyId = active.bodyId;
    else if (active && kit.bodyId) active.bodyId = kit.bodyId;
    var allow = {};
    kit.kits.forEach(function (k) { allow[k.id] = 1; });
    kit.owned.forEach(function (r) { if (r.kitId && !allow[r.kitId]) delete r.kitId; if (!r.kitId) r.kitId = kit.activeKitId; });
    kit.wish.forEach(function (r) { if (r.kitId && !allow[r.kitId]) delete r.kitId; if (!r.kitId) r.kitId = kit.activeKitId; });
    kit.v = 2;
    return kit;
  }

  function numOrNull(v) {
    return typeof v === "number" && isFinite(v) ? v : null;
  }

  function cleanKitId(id) {
    if (typeof id !== "string" || !/^k-[a-z0-9-]{1,40}$/.test(id)) return null;
    return id;
  }

  function cleanSys(sys) {
    if (typeof sys !== "string" || !/^[a-z0-9-]{0,24}$/.test(sys)) return "";
    return sys;
  }

  function cleanRef(item) {
    if (!item || typeof item !== "object" || Array.isArray(item)) return null;
    var ref = null;
    if (typeof item.u === "string" && item.u.indexOf("/scheda-prodotto/") === 0 && item.u.length < 180 && item.u.indexOf("__proto__") < 0) ref = { u: item.u };
    else if (typeof item.id === "string" && /^m-[a-z0-9-]{1,40}$/.test(item.id)) ref = { id: item.id };
    if (!ref) return null;
    var kid = cleanKitId(item.kitId);
    if (kid) ref.kitId = kid;
    return ref;
  }

  function plainObject(v) {
    if (!v || typeof v !== "object" || Array.isArray(v)) return false;
    var proto = Object.getPrototypeOf(v);
    return proto === Object.prototype || proto === null;
  }

  function cleanBodyId(id) {
    if (typeof id !== "string" || !/^[a-z0-9-]{1,60}$/.test(id)) return null;
    if (id === "constructor" || id === "prototype" || id === "tostring" || id === "__proto__") return null;
    return id;
  }


  var BODIES_KEY = "sensorlens.v2.bodies";
  var BODIES_MAX = 40;

  function emptyBodies() {
    return { v: 1, owned: [], wish: [] };
  }

  function cleanBodyList(arr) {
    var out = [], seen = Object.create(null);
    for (var i = 0; i < arr.length; i++) {
      var id = cleanBodyId(arr[i]);
      if (!id || seen[id]) continue;
      seen[id] = 1;
      out.push(id);
    }
    return out;
  }

  function parseBodies(raw) {
    var obj = raw;
    if (typeof raw === "string") {
      try { obj = JSON.parse(raw); } catch (e) { return emptyBodies(); }
    }
    if (!plainObject(obj) || obj.v !== 1) return emptyBodies();
    var keys = Object.keys(obj);
    for (var k = 0; k < keys.length; k++) {
      if (keys[k] === "__proto__" || keys[k] === "constructor" || keys[k] === "prototype") return emptyBodies();
    }
    if (!Array.isArray(obj.owned) || !Array.isArray(obj.wish)) return emptyBodies();
    var ownedAll = cleanBodyList(obj.owned);
    var have = Object.create(null);
    for (var i = 0; i < ownedAll.length; i++) have[ownedAll[i]] = 1;
    var wishAll = cleanBodyList(obj.wish).filter(function (id) { return !have[id]; });
    return { v: 1, owned: ownedAll.slice(0, BODIES_MAX), wish: wishAll.slice(0, BODIES_MAX) };
  }

  function isValidBodiesSection(raw) {
    try {
      if (!plainObject(raw)) return false;
      var keys = Object.keys(raw);
      if (keys.length !== 3 || keys.indexOf("v") < 0 || keys.indexOf("owned") < 0 || keys.indexOf("wish") < 0) return false;
      if (raw.v !== 1 || !Array.isArray(raw.owned) || !Array.isArray(raw.wish)) return false;
      var lists = [raw.owned, raw.wish];
      for (var a = 0; a < lists.length; a++) {
        for (var i = 0; i < lists[a].length; i++) {
          if (cleanBodyId(lists[a][i]) !== lists[a][i]) return false;
        }
      }
      return true;
    } catch (e) {
      return false;
    }
  }

  function serializeBodies(b) {
    var clean = parseBodies(b);
    if (!clean.owned.length && !clean.wish.length) return "";
    return JSON.stringify({ v: 1, owned: clean.owned, wish: clean.wish });
  }

  function parseKit(raw) {
    if (!plainObject(raw)) return null;
    if (raw.v !== 1 && raw.v !== 2) return null;
    // A null prototype so __proto__ and constructor are not treated as allowed keys.
    var allowed = Object.create(null);
    allowed.v = 1;
    allowed.bodyId = 1;
    allowed.owned = 1;
    allowed.wish = 1;
    allowed.manual = 1;
    allowed.lastCalc = 1;
    allowed.guideRead = 1;
    allowed.exif = 1;
    allowed.example = 1;
    allowed.showWish = 1;
    allowed.theme = 1;
    if (raw.v === 2) {
      allowed.kits = 1;
      allowed.activeKitId = 1;
    }
    var blocked = Object.create(null);
    blocked["__proto__"] = 1;
    blocked.constructor = 1;
    blocked.prototype = 1;
    var keys = Object.keys(raw);
    for (var i = 0; i < keys.length; i++) {
      if (Object.prototype.hasOwnProperty.call(blocked, keys[i])) return null;
      if (!Object.prototype.hasOwnProperty.call(allowed, keys[i])) continue;
    }
    var kit = emptyKit();
    kit.bodyId = cleanBodyId(raw.bodyId);
    kit.example = raw.example === true;
    kit.showWish = raw.showWish !== false;
    // An invalid theme is dropped. The rest of the kit is kept.
    kit.theme = raw.theme === "dark" ? "dark" : "light";
    kit.owned = Array.isArray(raw.owned) ? raw.owned.map(cleanRef).filter(Boolean).slice(0, 80) : [];
    kit.wish = Array.isArray(raw.wish) ? raw.wish.map(cleanRef).filter(Boolean).slice(0, 80) : [];
    kit.manual = [];
    if (Array.isArray(raw.manual)) {
      raw.manual.slice(0, 40).forEach(function (m) {
        if (!m || typeof m !== "object") return;
        if (typeof m.id !== "string" || !/^m-[a-z0-9-]{1,40}$/.test(m.id)) return;
        if (typeof m.name !== "string" || !m.name.trim() || m.name.length > 80 || looksLikePii(m.name)) return;
        var f1 = numOrNull(m.f1);
        var a1 = numOrNull(m.a1);
        if (!(f1 > 0) || !(a1 > 0)) return;
        kit.manual.push({
          id: m.id,
          name: m.name.trim(),
          f1: f1,
          f2: numOrNull(m.f2) || f1,
          a1: a1,
          mount: typeof m.mount === "string" && m.mount.length < 40 ? m.mount : ""
        });
      });
    }
    if (raw.lastCalc && typeof raw.lastCalc === "object") {
      var f1 = numOrNull(raw.lastCalc.f1);
      var a1 = numOrNull(raw.lastCalc.a1);
      if (f1 > 0 && a1 > 0) {
        var lastBody = cleanBodyId(raw.lastCalc.bodyId);
        var lastSensor = raw.lastCalc.sensorId === "ff" || raw.lastCalc.sensorId === "apsc" || raw.lastCalc.sensorId === "m43" ? raw.lastCalc.sensorId : null;
        kit.lastCalc = {
          f1: f1,
          f2: numOrNull(raw.lastCalc.f2) || f1,
          a1: a1,
          lensU: typeof raw.lastCalc.lensU === "string" ? raw.lastCalc.lensU.slice(0, 180) : null,
          bodyId: lastBody,
          sensorId: lastBody ? null : lastSensor
        };
      }
    }
    if (Array.isArray(raw.guideRead)) {
      kit.guideRead = raw.guideRead.filter(function (id) {
        return typeof id === "string" && id.length < 24;
      }).slice(0, 8);
    }
    kit.kits = [];
    kit.activeKitId = null;
    if (raw.v === 2 && Array.isArray(raw.kits)) {
      raw.kits.slice(0, 12).forEach(function (k) {
        if (!plainObject(k)) return;
        var id = cleanKitId(k.id);
        if (!id) return;
        kit.kits.push({ id: id, bodyId: cleanBodyId(k.bodyId), sys: cleanSys(k.sys) });
      });
      kit.activeKitId = cleanKitId(raw.activeKitId);
    }
    if (raw.exif != null) {
      try {
        if (!plainObject(raw.exif) || !Array.isArray(raw.exif.lenses) || raw.exif.lenses.length > EXIF_MAX_LENSES) return null;
        var cleanLenses = [];
        for (var ei = 0; ei < raw.exif.lenses.length; ei++) {
          var item = raw.exif.lenses[ei];
          if (!plainObject(item)) return null;
          cleanLenses.push({
            lensModel: item.lensModel,
            focalLength: item.focalLength,
            focalLength35mm: item.focalLength35mm,
            fNumber: item.fNumber,
            count: item.count
          });
        }
        var ex = validateExif({
          version: raw.exif.version,
          shots: raw.exif.shots,
          camera: raw.exif.camera,
          lenses: cleanLenses
        });
        if (ex.ok) {
          kit.exif = ex.data;
          kit.exif.lenses = kit.exif.lenses.map(function (l, idx) {
            var src = raw.exif.lenses[idx] || {};
            l.matchU = typeof src.matchU === "string" && src.matchU.length < 180 ? src.matchU : null;
            l.ignored = src.ignored === true;
            return l;
          });
        }
      } catch (e) {
        return null;
      }
    }
    return stampKits(kit);
  }

  function serializeKit(kit) {
    return JSON.stringify(parseKit(kit) || emptyKit());
  }

  function genreOf(lens, crop) {
    var c = Number(crop) || 1;
    var f1 = Number(lens.f1) * c;
    var f2 = Number(lens.f2 || lens.f1) * c;
    var prime = Math.abs(f2 - f1) < 1;
    var mid = (f1 + f2) / 2;
    if (prime && mid >= 70 && mid <= 150) return "ritratto";
    if (prime && mid >= 28 && mid <= 45) return "street";
    if (!prime && f1 < 35 && f2 >= 70) return "viaggio";
    if (f1 >= 100 || f2 >= 180) return "tele";
    return "";
  }

  function mountsFor(camId, db) {
    if (!db || typeof camId !== "string" || !db.cameras || !Object.prototype.hasOwnProperty.call(db.cameras, camId)) return null;
    var sys = db.cameras[camId];
    if (typeof sys !== "string" || !db.systems || !Object.prototype.hasOwnProperty.call(db.systems, sys)) return null;
    var m = db.systems[sys].m;
    return m && m.length ? m.slice() : null;
  }

  function slugOf(u) {
    var parts = String(u || "").split("/").filter(Boolean);
    return parts.length ? parts[parts.length - 1] : "";
  }

  function priceLabel(p) {
    var s = String(p || "").replace(/\s+/g, " ").trim();
    if (!s) return "";
    return "RCE oggi " + s;
  }

  function rceUrl(u) {
    if (!u || String(u).indexOf("/scheda-prodotto/") !== 0) return RCE_ORIGIN + "/";
    return RCE_ORIGIN + u;
  }

  function gapFillers(gap, lenses, crop, mounts, skip) {
    var c = Number(crop) || 1;
    var skipSet = {};
    (skip || []).forEach(function (u) { skipSet[u] = 1; });
    return (lenses || []).filter(function (l) {
      if (skipSet[l.u]) return false;
      if (!mountOk(l, mounts)) return false;
      var range = [Number(l.f1) * c, Number(l.f2 || l.f1) * c];
      return rangeCoversGap(range, gap);
    }).slice(0, 12);
  }

  var EXIF_PROMPT = [
    "Leggi solo questi campi EXIF dalle foto della cartella, sul dispositivo, senza caricare le foto da nessuna parte:",
    "Model, LensModel, FocalLength, FocalLengthIn35mmFormat, FNumber.",
    "Non leggere e non scrivere nomi file, percorsi, GPS, date, anteprime, numeri di serie o dati personali.",
    "Crea un file sensorlens-exif.json con questa forma e nient'altro:",
    "{",
    "  \"version\": 1,",
    "  \"shots\": <numero totale di foto>,",
    "  \"camera\": \"<Model, solo il nome del corpo>\",",
    "  \"lenses\": [",
    "    {",
    "      \"lensModel\": \"<LensModel>\",",
    "      \"focalLength\": <numero, mm>,",
    "      \"focalLength35mm\": <numero oppure ometti>,",
    "      \"fNumber\": <numero>,",
    "      \"count\": <quante foto>",
    "    }",
    "  ]",
    "}",
    "Aggrega per LensModel. Nessun altro campo."
  ].join("\n");

  return {
    VERSION: APP_VERSION,
    TESTER_CARD: TESTER_CARD,
    TESTER_GROUP_URL: TESTER_GROUP_URL,
    STORAGE_KEY: STORAGE_KEY,
    IDB_NAME: IDB_NAME,
    RCE_ORIGIN: RCE_ORIGIN,
    SELL_URL: SELL_URL,
    EXIF_PROMPT: EXIF_PROMPT,
    cropFactor: cropFactor,
    equivFocal: equivFocal,
    equivAperture: equivAperture,
    formatIt: formatIt,
    formatMm: formatMm,
    formatF: formatF,
    formatInt: formatInt,
    logPos: logPos,
    coverageGaps: coverageGaps,
    rangeCoversGap: rangeCoversGap,
    wishFillsGaps: wishFillsGaps,
    normalizeName: normalizeName,
    parseLensModel: parseLensModel,
    tokenScore: tokenScore,
    matchLens: matchLens,
    validateExif: validateExif,
    looksLikePii: looksLikePii,
    photographerProfile: photographerProfile,
    impulseNotice: impulseNotice,
    emptyKit: emptyKit,
    parseKit: parseKit,
    serializeKit: serializeKit,
    genreOf: genreOf,
    mountsFor: mountsFor,
    slugOf: slugOf,
    priceLabel: priceLabel,
    rceUrl: rceUrl,
    gapFillers: gapFillers,
    BODIES_KEY: BODIES_KEY,
    BODIES_MAX: BODIES_MAX,
    emptyBodies: emptyBodies,
    parseBodies: parseBodies,
    isValidBodiesSection: isValidBodiesSection,
    serializeBodies: serializeBodies
  };
});
