/* SensorLens v2 mobile shell. Runs only when html.sl2 is set. */
(function () {
  if (!document.documentElement.classList.contains("sl2")) return;
  var L = globalThis.SL2;
  if (!L) return;
  var root = document.getElementById("sl2");
  if (!root) return;

  var PRESETS = [
    { id: "ritratto", name: "Ritratto", sub: "85 mm f/1,4", f1: 85, f2: 85, a1: 1.4, icon: "user", home: true },
    { id: "street", name: "Street", sub: "35 mm f/1,8", f1: 35, f2: 35, a1: 1.8, icon: "city", home: true },
    { id: "viaggio", name: "Viaggio", sub: "24-70 f/2,8", f1: 24, f2: 70, a1: 2.8, icon: "mount", home: true },
    { id: "tele", name: "Tele", sub: "200 mm f/2,8", f1: 200, f2: 200, a1: 2.8, icon: "tele", home: true },
    { id: "paesaggio", name: "Paesaggio", sub: "24 mm f/8", f1: 24, f2: 24, a1: 8, icon: "wide" },
    { id: "macro", name: "Macro", sub: "100 mm f/2,8", f1: 100, f2: 100, a1: 2.8, icon: "flower" },
    { id: "astro", name: "Astrofotografia", sub: "20 mm f/1,4", f1: 20, f2: 20, a1: 1.4, icon: "spark" },
    { id: "sport", name: "Sport", sub: "70-200 f/2,8", f1: 70, f2: 200, a1: 2.8, icon: "run" },
    { id: "animali", name: "Animali", sub: "400 mm f/5,6", f1: 400, f2: 400, a1: 5.6, icon: "bird" },
    { id: "architettura", name: "Architettura", sub: "17 mm f/4", f1: 17, f2: 17, a1: 4, icon: "arch" },
    { id: "vlog", name: "Vlog", sub: "20 mm f/1,8", f1: 20, f2: 20, a1: 1.8, icon: "video" },
    { id: "matrimonio", name: "Matrimonio", sub: "35 mm f/1,4", f1: 35, f2: 35, a1: 1.4, icon: "heart" },
    { id: "food", name: "Food", sub: "60 mm f/2,8", f1: 60, f2: 60, a1: 2.8, icon: "plate" },
    { id: "ambientato", name: "Ritratto ambientato", sub: "50 mm f/1,4", f1: 50, f2: 50, a1: 1.4, icon: "env" }
  ];
  var GUIDES = [
    { id: "crop", t: "Cos'è il crop factor", d: "30 sec", exF: 50, exA: 1.8 },
    { id: "blur", t: "Sfocato e apertura equivalente", d: "1 min", exF: 50, exA: 1.8 },
    { id: "formats", t: "Full frame vs APS-C vs Micro 4/3", d: "1 min", exF: 50, exA: 1.8 },
    { id: "ol", t: "Come leggere OpticalLimits", d: "30 sec", exF: 50, exA: 1.8 },
    { id: "mounts", t: "Attacchi e adattatori", d: "1 min", exF: 50, exA: 1.8 }
  ];
  var QUIZ = globalThis.SL2_QUIZ || [];
  var QUIZ_ROUND = 3;
  // Used-price targets stay in storage. The editor stays hidden until price monitoring exists.
  var FEATURES = { priceTargets: false };
  var REPO_URL = "https://github.com/theDavidCoen/sensorlens";
  var PRIVACY_URL = "privacy-cookie.html";
  var SHARE_CTA = "Scarica SensorLens";
  var APP_URL = "https://www.sensorlens.it/";
  var SENSORS = [
    { id: "ff", name: "Full frame", sw: 36, sh: 24 },
    { id: "apsc", name: "APS-C", sw: 23.5, sh: 15.6 },
    { id: "m43", name: "Micro 4/3", sw: 17.3, sh: 13 }
  ];
  // Catalogue format ids. Names are the Italian labels already used by the classic page.
  // Full frame keeps the short phone label. Order at render time is largest diagonal first.
  var BODY_FORMATS = [
    { id: "h6d", name: "Medio formato 53×40", short: "MF 53×40", sw: 53.4, sh: 40 },
    { id: "mf49", name: "Medio formato 49×37", short: "MF 49×37", sw: 49.1, sh: 36.7 },
    { id: "gfx", name: "Medio formato 44×33", short: "MF 44×33", sw: 43.8, sh: 32.9 },
    { id: "ff", name: "Full frame", short: "Full frame", sw: 36, sh: 24 },
    { id: "apsh-126", name: "APS-H 1.26x", short: "APS-H 1.26x", sw: 28.7, sh: 19.1 },
    { id: "apsh-129", name: "APS-H 1.29x", short: "APS-H 1.29x", sw: 27.9, sh: 18.6 },
    { id: "s35", name: "Super 35 1.46x", short: "Super 35", sw: 26.2, sh: 13.8 },
    { id: "apsc-fuji", name: "APS-C 1.5x", short: "APS-C 1.5x", sw: 23.5, sh: 15.6 },
    { id: "apsc-canon", name: "APS-C 1.6x", short: "APS-C 1.6x", sw: 22.3, sh: 14.9 },
    { id: "m43", name: "Micro 4/3", short: "Micro 4/3", sw: 17.3, sh: 13 },
    { id: "1in", name: "1 pollice", short: "1 pollice", sw: 13.2, sh: 8.8 }
  ];

  var lenses = [];
  var cameras = [];
  var mountdb = null;
  var verdicts = Object.create(null);
  var lensByU = Object.create(null);
  var camById = Object.create(null);
  var kit = L.emptyKit();
  var bodies = L.emptyBodies();
  var holdStores = false;
  var depth = 0;
  var S = {
    tab: "calcola", step: 1, sheet: null, sub: null, guide: null,
    q: "", camQ: "", genre: "", prime: "", band: "", mountSys: "", olOnly: false, mountOn: true, limit: 8,
    catalog: "lenses", bodyMount: "", bodyBrand: "", bodyFormat: "",
    scMount: "", pickBody: null, addMount: "", lastAdded: null, simLens: null, bagSel: [], bagScn: "ritstreet",
    calcBodyId: null, calcSensorId: null, pinBody: null, recallBody: null, recallSensor: null, step2From: "", success: null, recap: null, bodyInfo: "",
    fromEsplora: null, olU: null, copiedFor: "", exifInfo: false, gq: "", gsearch: false,
    calc: { f1: null, f2: null, a1: null, lensU: null },
    sensor: null, quiz: false, quizStep: 0, quizScore: 0, quizPick: -1, quizIds: [], quizLog: [],
    presetId: "", handOpen: false, handF: 0, handA: 0, handReturn: false,
    homeLimit: 8, guideAcc: -1, guideMore: false, notice: "", toast: "", shareText: "", holdScroll: false,
    exifDraft: null, exifErrors: [], backupError: "", copied: "", simId: null, gapId: null,
    pickU: null, detailU: null, holdAsk: ""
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
    backup: '<path d="M7 18h10a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6-1.5A3.5 3.5 0 0 0 7 18z"/><path d="M12 10v7M9.2 14.2 12 17l2.8-2.8"/>',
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
    swap: '<path d="M7 4 3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7"/>',
    flame: '<path d="M12 3c1 3.5 5 5.5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 .3 1.3 1 2 2 2 0-3-.5-5 1-8z"/>',
    x: '<path d="M6 6l12 12M18 6 6 18"/>',
    wide: '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="m3 15 5-4 4 3 3-2 6 4"/>',
    trophy: '<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4v1a3 3 0 0 0 4 3M16 6h4v1a3 3 0 0 1-4 3M12 13v4M8 21h8M10 17h4"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h0"/>',
    down: '<path d="M12 4v12M7 11l5 5 5-5M4 20h16"/>',
    edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13 7 4 4"/>',
    backpack: '<path d="M8 8a4 4 0 0 1 8 0v1H8zM6 9h12v11H6zM9 14h6"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 17h0"/>',
    shield: '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="m9 12 2 2 4-4"/>',
    phone: '<rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M11 18h2"/>',
    flower: '<circle cx="12" cy="12" r="2"/><circle cx="12" cy="6.6" r="2.1"/><circle cx="16.7" cy="9.3" r="2.1"/><circle cx="15" cy="14.8" r="2.1"/><circle cx="9" cy="14.8" r="2.1"/><circle cx="7.3" cy="9.3" r="2.1"/>',
    run: '<circle cx="16" cy="5" r="2"/><path d="M5 20l3.5-5.5 2.5 1.5 2.2-4.2 2.4 1.6M13.2 12.2 16 14l3 .6"/>',
    bird: '<path d="M3 14c4-1 6-5 9-5 2.2 0 3.2 1.2 4.2 1.2C19 10.2 21 8 21 8c-1 3.2-3.4 5-6.4 5H8.5"/><path d="M9 16c1.2 2.6 4 3.6 7 2.6"/>',
    arch: '<path d="M4 20V10l8-6 8 6v10"/><path d="M4 10h16M9 20v-6h6v6"/>',
    video: '<rect x="3" y="7" width="12" height="10" rx="2"/><path d="m15 11 6-3v8l-6-3z"/>',
    plate: '<path d="M4 12h16"/><path d="M6 12c.2 4 2.6 6 6 6s5.8-2 6-6"/><path d="M9 8.5c.4-1.4 1.6-2 3-2s2.6.6 3 2"/>',
    env: '<circle cx="8.5" cy="8.5" r="2.3"/><path d="M4.2 18c.7-2.6 2.4-4 4.3-4s3.6 1.4 4.3 4"/><path d="M15 5.5h5.2v8H15z"/>',
    moon: '<path d="M16.2 3.4A7.6 7.6 0 1 0 20.6 16 6.2 6.2 0 0 1 16.2 3.4z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.6v2.2M12 19.2v2.2M2.6 12h2.2M19.2 12h2.2M5.2 5.2l1.6 1.6M17.2 17.2l1.6 1.6M18.8 5.2l-1.6 1.6M6.8 17.2 5.2 18.8"/>',
    copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>'
  };
var BRANDS = {"fujifilm":["0 0 1029 171.2","<g transform=\"matrix(2.066 0 0 2.066 0 -4.132)\"><g><g transform=\"matrix(4.392 0 0 -4.392 379.3 2.01)\"><path d=\"m0 0v-14.77c0-0.96 0.474-1.453 1.44-1.502 0.012-1e-3 4.867-1e-3 4.867-1e-3v-1.657c0-0.185-0.1-0.315-0.306-0.315h-7.879c-2.434 0-2.794 1.34-2.794 2.557v14.68c0 0.693 0.264 1.021 1.083 1.003l3.589 1e-3\"/></g><g transform=\"matrix(4.392 0 0 -4.392 339.5 2.01)\"><path d=\"m0 0 1e-3 -17.28c0-0.769-0.326-0.962-0.98-0.962h-3.697v17.29c0 0.57 0.218 0.953 1.047 0.953l3.629 1e-3\"/></g><g transform=\"matrix(4.392 0 0 -4.392 0 13.05)\"><path d=\"m0 0c0 1.391 3e-3 2.517 2.288 2.517h10.04v-1.756c0-0.125-0.059-0.238-0.234-0.238l-6.019 2e-3c-0.809 0-1.216-0.388-1.216-1.204v-4.633h7.082l1e-3 -1.84c0-0.163-0.102-0.249-0.262-0.249h-6.821v-7.351c-0.015-0.709-0.369-0.991-1.147-0.977h-3.716v15.73\"/></g><g transform=\"matrix(4.392 0 0 -4.392 86.01 2.002)\"><path d=\"m0 0v-13.91c0-1.194 0.169-2.031 1.007-2.515 1.123-0.65 3.025-0.66 4.17-0.018 0.783 0.437 1.082 1.139 1.082 2.529v12.98c0 0.584 0.223 0.927 1.039 0.927h3.635l1e-3 -13.5c0-3.135-1.974-4.421-3.719-4.898-2.322-0.633-5.849-0.643-8.04 0.015-2.618 0.788-3.841 2.338-3.844 4.882l-2e-3 12.56c0 0.606 0.218 0.937 0.915 0.937h3.756\"/></g><g transform=\"matrix(4.392 0 0 -4.392 474.3 2.015)\"><path d=\"m0 0c-0.922 0-1.448-0.43-1.656-1.253l-2.977-12.58-0.081 2e-3 -3.075 13.83h-4.204c-0.811 0-1.066-0.417-1.066-1.061v-17.18h1.776c0.286 0 0.404 0.142 0.404 0.433v14.41h0.281l3.801-14.84h2.489c0.938 0 1.287 0.385 1.518 1.312l3.412 13.53h0.276l-1e-3 -14.84 3.321 5e-3c0.815 0 1.187 0.313 1.187 1.114v17.13l-5.405-1e-3\"/></g><g transform=\"matrix(4.392 0 0 -4.392 231.6 45.55)\"><path d=\"m0 0h-4.674v-8.33h3.696c0.651 0 0.979 0.191 0.979 0.962 0 0-1e-3 3.563-1e-3 7.368\"/></g></g><g transform=\"matrix(4.392 0 0 -4.392 230.4 29.92)\"><path d=\"m0 0c0.164 0.133 0.26 0.233 0.272 0.519v5.835h-3.629c-0.817 0-1.044-0.399-1.044-0.967v-8.834l4.401 3.447\" fill=\"#ed1a3a\"/></g><g transform=\"matrix(4.392 0 0 -4.392 160 75.8)\"><path d=\"m0 0c2.03 0.287 2.705 1.493 2.705 3.271v12.54c0 0.75 0.406 0.993 0.93 0.993h3.744v-11.86c0-2.916-0.614-4.389-2.341-5.632-0.899-0.645-2.471-1.381-5.877-1.381-1.95 0-2.817 0.11-2.934 0.137-0.165 0.038-0.232 0.139-0.232 0.282v1.531c0.801-0.023 2.635-0.079 4.005 0.116\"/></g><g transform=\"matrix(4.392 0 0 -4.392 262.7 2.002)\"><path d=\"m0 0c-2.283 0-2.284-1.126-2.284-2.517v-4.701c0-0.097-0.042-0.136-0.086-0.179l-3.197-2.519h3.283v-8.329h3.714c0.778-0.015 1.132 0.268 1.145 0.976v7.351h6.821c0.16 0 0.263 0.087 0.263 0.249v1.841h-7.084v4.633c0 0.815 0.408 1.204 1.216 1.204l6.021-2e-3c0.173 0 0.234 0.112 0.234 0.237v1.756h-10.05\"/></g></g>"],"lumix":["0 0 500 114","<path d=\"m285.4 103.6 28.8-43.6-0.1 8.6v34.9h17.2v-70.6h-17.1l-37.8 56.8-37-56.8h-17.1v70.6h17.2v-34.9l-0.1-8.6 28.8 43.6zm-275.4-93.2v88.7c0 3.1 2.1 4.6 4.8 4.6h80.9v-12.5h-63.3c-1.7 0-2.4-1.1-2.4-3.2v-77.6zm179.4 93.3c4.7 0 5.9-1.8 8.3-4.8s5.9-11.3 5.9-20.8v-45h-17.2v41.9c0 5.8 0 11.6-2.2 13.8s-5.4 2.7-10.7 2.7h-35.6c-5.4 0-8.5-0.4-10.7-2.7-2.2-2.2-2.2-8-2.2-13.8v-41.9h-17.2v45c0 9.5 3.6 17.8 5.9 20.8 2.4 3 3.5 4.8 8.3 4.8zm182.3 0h-17.2v-70.6h17.2zm118.3-0.2-42.3-36.5 39.4-33.9h-21.8l-28.6 24.5-28.4-24.6h-21.9l39.6 34.1-42.4 36.7h21.8l31.5-27.3 31.4 27.2z\"/>"],"sony":["0 0 1280 225.3","<path d=\"m456 225.3c-46.41 0-89.42-13.82-118.1-39.6a96.9 96.9 0 0 1-32.13-73.19 98.33 98.33 0 0 1 32.13-72.93c26.62-24.19 73.73-39.55 118.1-39.55 49.08 0 88.37 12.36 118.4 39.6a97.41 97.41 0 0 1 31.69 72.88 101.5 101.5 0 0 1-31.69 73.19c-27.98 25.93-71.91 39.6-118.4 39.6v-29.64c24.6 0 47.44-8.499 63.39-24.37s23.19-35.12 23.19-58.88c0-22.68-7.962-43.88-23.19-58.88-15.74-15.49-39.12-24.22-63.39-24.22s-47.74 8.653-63.49 24.22c-15.18 15.03-23.04 36.3-23.04 58.88a82.36 82.36 0 0 0 23.04 58.88c15.74 15.69 39.07 24.37 63.49 24.37zm-338.9-225.3c-24.81 0-52.99 4.659-76.8 15.36-22.22 9.933-40.32 25.88-40.32 52.33a54.22 54.22 0 0 0 14.72 37.27c6.426 5.939 16.79 16.03 43.88 21.96 12.11 2.56 37.99 6.682 63.77 9.395 25.78 2.714 50.76 5.12 61 7.859 8.141 2.074 21.84 4.89 21.84 20.25s-14.41 19.97-16.92 20.97-19.81 8.934-50.89 8.934a216.4 216.4 0 0 1-60.6-10.42c-11.6-4.147-23.76-9.6-35.1-23.45a40.27 40.27 0 0 1-7.296-22.22h-28.16v78.85h31.28v-10.68a4.454 4.454 0 0 1 6.758-3.84 246.4 246.4 0 0 0 45.77 14.8c16.44 3.43 27.06 5.914 47.49 5.914a202.6 202.6 0 0 0 63.64-8.986 111.1 111.1 0 0 0 37.81-18.66 51.81 51.81 0 0 0 20.25-41.5 58.06 58.06 0 0 0-16.36-40.81 72.01 72.01 0 0 0-20.17-13.8 148.6 148.6 0 0 0-24.88-8.678c-16.23-3.968-52.68-8.934-70.12-10.68-18.28-1.894-50-4.531-62.67-8.448-3.84-1.203-11.67-4.915-11.67-14 0-6.477 3.584-11.96 10.65-16.38 11.24-7.04 33.92-11.42 57.57-11.42a167 167 0 0 1 66.71 13.03 72.86 72.86 0 0 1 15.87 9.472 47.72 47.72 0 0 1 15.64 26.16h25.27v-68.63h-28.16v7.962c0 2.56-2.56 5.939-7.68 3.149-12.7-6.605-48.38-20.89-92.13-21.07zm618.2 12.6 137.6 124.2-1.408-83.61c-0.1536-10.98-2.15-15.56-14.03-15.56h-25.86v-25.01h117.8v25.01h-25.27c-12.08 0-12.8 3.891-13 15.56l2.125 159.8h-40.32l-158.5-141.5v100.4c0.128 10.93 0.64 16.08 11.88 16.08h28.16v25.01h-115.4v-25.01h27.03c10.09 0 9.677-9.626 9.677-16.64v-117.2c0-7.68-1.075-16.49-16.9-16.49h-21.91v-25.04zm348.4 175.3a55.86 55.86 0 0 0 6.963-0.4352 8.627 8.627 0 0 0 5.427-4.813 28.01 28.01 0 0 0 0.5376-5.402v-39.55c0-1.331 0-1.357-1.69-3.456s-72.09-81.92-75.29-85.5c-3.994-4.352-11.01-11.08-21.68-11.08h-24.45v-25.04h138v24.99h-16.64c-3.84 0-6.4 3.661-3.123 7.68 0 0 46.44 55.55 46.87 56.14s0.8192 0.7168 1.408 0.1792 47.59-55.81 47.95-56.32a4.787 4.787 0 0 0-4.096-7.68h-17.08v-24.99h113.1v25.04h-25.27c-9.165 0-12.8 1.69-19.79 9.472l-76.16 86.89a5.376 5.376 0 0 0-0.9216 3.686v39.53a28.16 28.16 0 0 0 0.5632 5.402 8.525 8.525 0 0 0 5.402 4.813 50.61 50.61 0 0 0 6.912 0.4352h25.83v25.04h-137.3v-25.04z\" stroke-width=\"2.56\"/>"],"canon":["0 0 1000 209.2","<g transform=\"matrix(1.25 0 0 1.25 0 -.002468)\" fill=\"#bf1920\"><g fill=\"#bf1920\"><g fill=\"#bf1920\"><g fill=\"#bf1920\"><path d=\"m130.6 151c-37.2 0-67.34-30.16-67.34-67.36 0-37.2 30.14-67.34 67.34-67.34 13.11 0 25.35 3.739 35.69 10.22l-35.69 57.12 67.19-38.8c-7.3-11.63-17.77-21.65-30.43-29.26-16.11-9.645-38.52-15.61-63.3-15.61-35.35 0-66.36 12.84-83.65 32.08-12.8 14.22-20.43 32.12-20.43 51.59 0 19.48 7.623 37.39 20.43 51.62 17.34 19.26 47.89 32.03 82.65 32.03 34.76 0 65.3-12.78 82.65-32.03 0.95-1.06 1.87-2.13 2.74-3.24l-2.62-9.82c-12.19 17.4-32.38 28.8-55.23 28.8\"/><path d=\"m353.4 163.3-28.2-105.2c-4.53-17-20.01-29.5-38.44-29.5-4.78 0-9.36 0.854-13.61 2.4l-60.71 22.08h62.44l10.67 39.85c-10.35-8.908-23.83-14.33-38.59-14.33-29.31 0-53.04 19.64-53.04 43.87 0 24.23 23.73 43.9 53.04 43.9 21.1 0 39.76-10.33 51.27-26.2l6.19 23.13h48.98m-86.02-16.34c-13.52 0-24.48-10.95-24.48-24.49 0-13.52 10.96-24.48 24.48-24.48s24.49 10.96 24.49 24.48c0 13.54-10.97 24.49-24.49 24.49z\"/><path d=\"m468.4 28.59c-3.7 0-7.2 0.818-10.32 2.283l-38.98 18.17c-1.93-11.6-12.01-20.45-24.17-20.45-3.68 0-7.19 0.818-10.35 2.283l-47.59 22.18h33.46v110.2h48.98v-97.96c0-6.759 5.47-12.26 12.25-12.26 6.74 0 12.25 5.502 12.25 12.26v97.96h48.96v-110.2c0-13.52-10.97-24.46-24.49-24.46\"/><path d=\"m775.5 28.59c-3.71 0-7.23 0.818-10.4 2.283l-38.94 18.17c-1.92-11.6-12-20.45-24.16-20.45-3.68 0-7.19 0.818-10.36 2.283l-47.57 22.18h33.45v110.2h48.97v-97.96c0-6.759 5.48-12.26 12.26-12.26 6.76 0 12.23 5.502 12.23 12.26v97.96h49v-110.2c0-13.52-10.98-24.46-24.48-24.46\"/><path d=\"m652 97.96c0 38.31-31.05 69.36-69.35 69.36-38.33 0-69.4-31.05-69.4-69.36 0-38.3 31.07-69.37 69.4-69.37 38.3 0 69.35 31.07 69.35 69.37m-66.48-48.31c-2.18-8.162-10.57-13.01-18.73-10.81-8.15 2.185-13.02 10.58-10.83 18.74l23.79 88.7c2.2 8.17 10.57 13.01 18.73 10.85 8.16-2.21 13.01-10.6 10.82-18.76l-23.78-88.72z\"/></g></g></g></g>"],"nikon":["0 0 6079.36 1872.85","<path d=\"M129.16 1723.31V233.31H548.42L927.52 853.64Q971.41 925.89 1010.83 1000.16Q1050.26 1074.44 1087.95 1164.16Q1125.64 1253.88 1164.55 1372.14H1130.31Q1124.93 1290.66 1117.77 1186.85Q1110.60 1083.04 1105.08 983.14Q1099.56 883.24 1099.56 814.64V233.31H1493.86V1723.31H1074.41L723.34 1150.12Q669.17 1060.38 627.15 981.61Q585.13 902.84 544.81 813.27Q504.50 723.70 451.58 604.94H492.90Q500.62 710.51 507.78 813.55Q514.94 916.59 519.25 1003.77Q523.56 1090.94 523.56 1149.93V1723.31Z M1715.47 1723.31V605.31H2096.16V1723.31ZM1905.01 484.68Q1825.99 484.68 1770.00 432.46Q1714.02 380.23 1714.02 307.12Q1714.02 232.51 1770.00 180.84Q1825.99 129.16 1905.01 129.16Q1983.87 129.16 2039.98 180.74Q2096.10 232.32 2096.10 307.07Q2096.10 380.33 2039.98 432.51Q1983.87 484.68 1905.01 484.68Z M2662.14 1446.06V992.54H2715.93L3005.90 605.31H3435.91L2975.86 1186.03H2870.89ZM2320.47 1723.31V233.31H2701.16V1723.31ZM3012.11 1723.31 2739.59 1271.22 2988.73 1000.49 3448.31 1723.31Z M4092.41 1743.69Q3913.29 1743.69 3784.78 1671.24Q3656.27 1598.79 3588.20 1469.24Q3520.13 1339.69 3520.13 1167.69Q3520.13 995.40 3588.20 865.81Q3656.27 736.21 3784.78 663.76Q3913.29 591.31 4092.41 591.31Q4271.63 591.31 4399.28 663.76Q4526.94 736.21 4595.00 865.81Q4663.07 995.40 4663.07 1167.69Q4663.07 1339.69 4595.00 1469.24Q4526.94 1598.79 4399.28 1671.24Q4271.63 1743.69 4092.41 1743.69ZM4092.41 1457.03Q4150.27 1457.03 4191.17 1421.63Q4232.08 1386.23 4253.52 1320.66Q4274.96 1255.09 4274.96 1165.88Q4274.96 1075.67 4253.52 1011.36Q4232.08 947.05 4191.17 912.50Q4150.27 877.96 4092.41 877.96Q4033.74 877.96 3992.48 912.50Q3951.22 947.05 3929.78 1011.31Q3908.34 1075.58 3908.34 1165.88Q3908.34 1255.09 3929.78 1320.66Q3951.22 1386.23 3992.48 1421.63Q4033.74 1457.03 4092.41 1457.03Z M5227.16 1091.27V1723.31H4846.47V605.31H5203.89L5211.22 889.87H5197.97Q5237.22 760.18 5323.58 675.74Q5409.94 591.31 5561.35 591.31Q5679.78 591.31 5767.04 644.59Q5854.30 697.87 5902.25 792.72Q5950.20 887.58 5950.20 1011.50V1723.31H5569.51V1088.87Q5569.51 1001.46 5525.07 951.51Q5480.62 901.56 5400.68 901.56Q5348.70 901.56 5309.56 924.36Q5270.42 947.15 5248.79 989.29Q5227.16 1031.43 5227.16 1091.27Z\"/>"],"sigma":["0 0 240 53.07","<g fill=\"currentColor\"><polygon points=\"53.98 2.57 64.01 2.57 64.01 50.29 53.98 50.29\" fill-rule=\"nonzero\"/><path d=\"m221.1 2.57h-14.34l-19.25 47.72h10.44l3.688-9.216h23.55l3.481 9.216h10.86l-18.43-47.72zm-7.375 29.9h-8.804l8.804-21.5 8.194 21.5h-8.194z\"/><polygon points=\"164.6 2.777 156.8 30.02 149 2.777 135.7 2.777 127.9 50.29 137.9 50.29 143.1 15.47 152.5 50.29 161.1 50.29 170.5 15.47 175.2 50.29 185.7 50.29 178.1 2.777\"/><path d=\"m35.75 22.23c-4.048-0.7063-10.25-1.072-10.85-1.226-0.6625-0.0404-7.234-0.3256-9.627-1.024-4.036-1.096-3.686-4.233-3.685-4.712-0.001688-0.988-0.3209-5.363 11.67-5.732 12.01-0.2726 20.06 3.624 20.07 3.685l2.251-8.805c-0.07622 0.05065-7.864-4.003-21.71-4.098-9.087 0.09443-14.8 2.548-17 4.098-1.941 1.352-6.043 4.795-6.346 10.85-0.5162 6.638 2.978 10.55 4.504 11.68 1.701 1.416 3.833 2.108 6.555 2.662 1.865 0.6204 8.164 1.345 9.42 1.431 3.217 0.3613 7.27 0.3096 11.26 1.231 3.419 0.9977 3.632 3.777 3.686 4.915-0.05403 2.108-1.227 6.056-12.7 6.144-11.36-0.08828-20-4.088-20.07-4.098l-1.844 9.218c-0.001688 0.07224 7.998 3.698 21.91 4.3 2.616 0.03413 9.268-0.8691 10.85-1.434 1.685-0.6625 13.1-3.435 13.11-14.54-0.01025-11.29-7.477-13.64-11.47-14.54z\"/><path d=\"m95.96 22.85v8.397h16.59c0.07224-0.07465 0.8475 6.7-3.889 10.24-2.786 1.773-7.033 1.882-8.808 1.843-7.262 0.03811-9.176-0.8412-11.88-2.662-4.973-2.986-6.38-9.599-6.349-13.72-0.03184-8.304 3.016-11.67 5.12-13.31 2.251-1.839 5.102-3.788 13.1-3.889 2.705-0.04607 5.076 0.08249 8.194 0.8173 5.015 0.9857 10.13 2.974 10.03 3.072l2.458-8.396c-0.07465-0.08418-9.22-4.674-20.89-4.708-13.03 0.03413-20.07 4.3-23.76 9.215-3.694 5.214-5.214 9.423-5.12 17.61-0.09383 7.82 3.213 13.95 4.711 15.77 1.363 1.522 7.463 9.651 23.35 9.423 7.521-0.09443 15.32-1.994 19.66-6.349 3.566-3.759 4.666-7.396 5.12-14.95 0.2612-2.678 0.02629-8.457 0-8.397h-27.65z\"/></g>"]};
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
  function gtileMtn() {
    return '<svg class="sl2-gtile-mtn" viewBox="0 0 360 70" preserveAspectRatio="none" aria-hidden="true"><path d="M0 70V44l40-18 34 14 46-30 52 28 38-16 44 22 40-26 66 30v22z"/></svg>';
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
  function storageRemove(key) {
    try { window.localStorage.removeItem(key); return true; } catch (e) { return false; }
  }
  function loadBodies() {
    bodies = L.parseBodies(storageGet(L.BODIES_KEY));
  }
  function saveBodies() {
    var text = L.serializeBodies(bodies);
    if (text) storageSet(L.BODIES_KEY, text);
    else storageRemove(L.BODIES_KEY);
  }
  function bodyOwned(id) {
    return !!(id && bodies.owned.indexOf(id) >= 0);
  }
  function bodyWished(id) {
    return !!(id && bodies.wish.indexOf(id) >= 0);
  }
  function bodyActive(id) {
    var active = body();
    return !!(id && active && active.id === id);
  }
  function ownedBodyRows() {
    var rows = [];
    var seen = {};
    var active = body();
    if (active) { rows.push(active); seen[active.id] = 1; }
    bodies.owned.forEach(function (id) {
      if (seen[id]) return;
      var cam = knownBody(id);
      if (!cam) return;
      rows.push(cam);
      seen[id] = 1;
    });
    return rows;
  }
  function wishBodyRows() {
    var rows = [];
    bodies.wish.forEach(function (id) {
      var cam = knownBody(id);
      if (cam) rows.push(cam);
    });
    return rows;
  }
  function noteListChange() {
    kit.example = false;
    save();
  }
  function addOwnedBody(id) {
    if (!knownBody(id) || bodyOwned(id)) return "noop";
    if (bodies.owned.length >= L.BODIES_MAX) return "full";
    bodies.wish = bodies.wish.filter(function (x) { return x !== id; });
    bodies.owned.push(id);
    if (!body()) applyBody(id);
    saveBodies();
    noteListChange();
    return "added";
  }
  function addWishBody(id) {
    if (!knownBody(id) || bodyOwned(id) || bodyWished(id)) return "noop";
    if (bodies.wish.length >= L.BODIES_MAX) return "full";
    bodies.wish.push(id);
    saveBodies();
    noteListChange();
    return "added";
  }
  function removeBody(id) {
    var had = bodyOwned(id);
    if (had) bodies.owned = bodies.owned.filter(function (x) { return x !== id; });
    var active = bodyActive(id);
    if (active) clearActiveBody();
    if (had) {
      saveBodies();
      noteListChange();
    }
    return had || active;
  }
  function unwishBody(id) {
    if (!bodyWished(id)) return false;
    bodies.wish = bodies.wish.filter(function (x) { return x !== id; });
    saveBodies();
    noteListChange();
    return true;
  }
  function boughtBody(id) {
    return addOwnedBody(id);
  }
  function catalogOnMount(c) {
    var allow = L.mountsFor(c.id, mountdb);
    if (!allow) return lenses.length;
    return lenses.filter(function (lens) { return allow.indexOf(lens.m) >= 0; }).length;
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
    (parsed.kits || []).forEach(function (k) {
      var cam = knownBody(k.bodyId);
      if (cam && !k.sys) k.sys = camSys(cam) || "";
    });
    if (document.documentElement.classList.contains("sl2")) applyThemeColor(parsed.theme === "dark" ? "dark" : "light");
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
  var UNREADABLE_KEY = "sensorlens.v2.unreadable";
  var UNREADABLE_MAX = 3;
  var UNREADABLE_COPY_MAX = 2000000;
  var heldRaw = "";
  var copyFailed = false;
  var pendingImport = null;
  var pendingExtra = null;
  var pendingBodies = null;
  var sheetTrigger = "";
  var focusSheetNext = false;
  var toastTimer = 0;
  var successTimer = 0;
  var recapUrl = "";
  var recapData = "";
  var focusAfter = "";
  var unreadSeq = 0;
  function unreadableKeyOk(key) {
    return key === UNREADABLE_KEY || (typeof key === "string" && key.indexOf(UNREADABLE_KEY + ".") === 0);
  }
  function listUnreadable() {
    var out = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (unreadableKeyOk(k)) out.push(k);
      }
    } catch (e) {}
    return out;
  }
  function readUnreadable(key) {
    var v = storageGet(key);
    return typeof v === "string" ? v : "";
  }
  function pruneUnreadable() {
    var extra = listUnreadable().filter(function (k) { return k !== UNREADABLE_KEY; });
    extra.sort();
    var i = 0;
    while (listUnreadable().length > UNREADABLE_MAX && i < extra.length) {
      var k = extra[i++];
      if (readUnreadable(k) === heldRaw) continue;
      try { localStorage.removeItem(k); } catch (e) {}
    }
  }
  function copyIsSafe() {
    if (!holdStores) return true;
    if (!heldRaw || copyFailed) return false;
    var keys = listUnreadable();
    for (var i = 0; i < keys.length; i++) {
      if (readUnreadable(keys[i]) === heldRaw) return true;
    }
    return false;
  }
  function keepUnreadable(raw) {
    holdStores = true;
    heldRaw = typeof raw === "string" ? raw : "";
    pendingImport = null;
    copyFailed = false;
    if (!heldRaw || heldRaw.length > UNREADABLE_COPY_MAX) { copyFailed = true; return; }
    var keys = listUnreadable();
    for (var i = 0; i < keys.length; i++) {
      if (readUnreadable(keys[i]) === heldRaw) return;
    }
    var bare = readUnreadable(UNREADABLE_KEY);
    unreadSeq += 1;
    var target = bare ? (UNREADABLE_KEY + "." + Date.now() + "-" + unreadSeq) : UNREADABLE_KEY;
    if (!storageSet(target, heldRaw)) { copyFailed = true; return; }
    pruneUnreadable();
  }
  function exportUnreadable() {
    if (!heldRaw) return;
    try {
      var blob = new Blob([heldRaw], { type: "application/json" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = "sensorlens-corredo-illeggibile.json";
      a.rel = "noopener";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { try { URL.revokeObjectURL(url); } catch (e) {} }, 4000);
    } catch (e) {}
    render();
  }
  function downloadText(text, filename) {
    try {
      var blob = new Blob([text], { type: "application/json" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.rel = "noopener";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { try { URL.revokeObjectURL(url); } catch (e) {} }, 4000);
    } catch (e) {}
  }
  function backupFileName() {
    var now = new Date();
    function pad2(n) { return (n < 10 ? "0" : "") + n; }
    return "sensorlens-corredo-" + now.getFullYear() + "-" + pad2(now.getMonth() + 1) + "-" + pad2(now.getDate()) + ".json";
  }
  function holdPrompt() {
    if (copyIsSafe()) return "Ricominciare con un corredo vuoto? La copia illeggibile resta sul telefono.";
    return "Hai salvato il file esportato? L'originale verrà cancellato.";
  }
  function holdBanner() {
    if (!holdStores) return "";
    var safe = copyIsSafe();
    var msg = safe
      ? "Il corredo salvato non si legge. Le modifiche non vengono memorizzate."
      : "Il corredo salvato non si legge e la copia non è entrata nella memoria del telefono. Esportala prima di azzerare: altrimenti l'originale si perde.";
    var ask = "";
    if (S.holdAsk) {
      ask = '<div class="ask" data-hold-ask="1"><p>' + esc(holdPrompt()) + "</p>" +
        '<button type="button" data-act="hold-yes">Sì, continua</button>' +
        '<button type="button" data-act="hold-no">Annulla</button></div>';
    }
    return '<div class="sl2-banner hold" data-hold="1" role="status"><p>' + esc(msg) + '</p><div class="row">' +
      '<button type="button" data-act="export-unreadable">Esporta copia</button>' +
      '<button type="button" data-act="restart-hold">Ricomincia</button></div>' + ask + "</div>";
  }
  function applyPendingExtra(extra) {
    if (!extra) return;
    var ex = loadExtra();
    if (extra.targets !== undefined) ex.targets = cleanTargets(extra.targets);
    if (extra.streak !== undefined) {
      var streak = cleanStreak(extra.streak);
      if (streak) ex.streak = streak;
    }
    saveExtra();
  }
  function applyImport(parsed) {
    var extra = pendingExtra;
    var nextBodies = pendingBodies;
    pendingImport = null;
    pendingExtra = null;
    pendingBodies = null;
    holdStores = false;
    S.holdAsk = "";
    S.backupError = "";
    kit = parsed;
    save();
    applyPendingExtra(extra);
    if (nextBodies !== null) {
      bodies = nextBodies;
      saveBodies();
    }
    applyThemeColor(kit.theme === "dark" ? "dark" : "light");
    S.sheet = null;
    render();
  }
  function clearActiveBody() {
    kit.bodyId = null;
    var ak = (kit.kits || []).filter(function (k) { return k.id === kit.activeKitId; })[0];
    if (ak) ak.bodyId = null;
    S.sensor = null;
    save();
  }
  function resetKit(confirmed) {
    var held = holdStores;
    pendingImport = null;
    pendingExtra = null;
    pendingBodies = null;
    holdStores = false;
    S.holdAsk = "";
    var keepTheme = kit.theme === "dark" ? "dark" : "light";
    kit = L.emptyKit();
    kit.theme = keepTheme;
    save();
    if (!(held && !confirmed)) {
      bodies = L.emptyBodies();
      saveBodies();
    }
    applyThemeColor(keepTheme);
    S.sheet = null;
    S.sub = null;
    S.fromEsplora = null;
    settle();
  }
  function writeIdb(raw) {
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
  function save() {
    // A document that failed to parse stays where it is. Do not replace it with an empty kit.
    if (holdStores) return;
    var raw = L.serializeKit(kit);
    var next = null;
    try { next = adoptKit(JSON.parse(raw)); } catch (e) { next = null; }
    if (!next) return;
    kit = next;
    storageSet(L.STORAGE_KEY, raw);
    writeIdb(raw);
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
    return { sl2boot: 1, tab: S.tab, step: S.step, sheet: S.sheet, sub: S.sub, guide: S.guide, quiz: S.quiz, depth: depth, step2From: S.step2From || "" };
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
    if (tab === "calcola" && S.tab === "calcola") {
      if (S.step === 1 && !S.sheet && !S.sub && !S.guide && !S.quiz) return;
      S.sheet = null;
      S.sub = null;
      S.guide = null;
      S.quiz = false;
      S.step = 1;
      push();
      render();
      return;
    }
    if (S.tab === tab && !S.sheet && !S.sub) return;
    S.tab = tab;
    S.sheet = null;
    S.sub = null;
    S.guide = null;
    if (tab === "calcola") S.step = 1;
    push();
    render();
  }
  function sheetTriggerSelector(el) {
    if (!el || !el.getAttribute || !root.contains(el) || el.closest(".sl2-sheet")) return "";
    if (el.id) return "#" + (window.CSS && CSS.escape ? CSS.escape(el.id) : el.id);
    var act = el.getAttribute("data-act");
    if (!act) return "";
    var sel = "[data-act='" + act + "']";
    ["data-sheet", "data-tab", "data-u", "data-id", "data-guide"].forEach(function (name) {
      var v = el.getAttribute(name);
      if (v) sel += "[" + name + "='" + String(v).replace(/'/g, "") + "']";
    });
    return sel;
  }
  function openSheet(name) {
    if (!S.sheet) {
      var sel = sheetTriggerSelector(document.activeElement);
      if (sel) sheetTrigger = sel;
    }
    S.sheet = name;
    focusSheetNext = true;
    push();
    render();
  }
  function rememberCalc() {
    if (!(S.calc.f1 > 0) || !(S.calc.a1 > 0)) return;
    var bodyId = S.calcBodyId || null;
    kit.lastCalc = {
      f1: S.calc.f1, f2: S.calc.f2 || S.calc.f1, a1: S.calc.a1,
      lensU: S.calc.lensU || null, bodyId: bodyId,
      sensorId: bodyId ? null : (S.calcSensorId || null)
    };
    save();
  }
  function usePreset(p) {
    S.calc = { f1: p.f1, f2: p.f2, a1: p.a1, lensU: null };
    S.handF = p.f2;
    S.handA = p.a1;
    openStep2(kit.bodyId, null);
  }
  function parseTyped(q) {
    var t = String(q || "").trim().replace(",", ".");
    var m = t.match(/^(\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?))?(?:\s*(?:f\s*\/?\s*)(\d+(?:\.\d+)?))?$/i);
    if (!m) return null;
    var f1 = Number(m[1]);
    var f2 = m[2] ? Number(m[2]) : f1;
    var a1 = m[3] ? Number(m[3]) : null;
    if (!(f1 > 0) || !(f2 > 0) || (a1 != null && !(a1 > 0))) return null;
    return { f1: f1, f2: f2, a1: a1 };
  }
  function pickLens(u) {
    var lens = lensByU[u];
    if (!lens) return;
    S.calc.lensU = u;
    S.calc.f1 = lens.f1;
    S.calc.f2 = lens.f2 || lens.f1;
    S.calc.a1 = lens.a1;
    S.q = "";
    S.presetId = "";
    S.handOpen = false;
    S.handReturn = false;
    S.handF = lens.f2 || lens.f1;
    S.handA = lens.a1;
  }
  function currentLens() {
    return S.calc.lensU ? lensByU[S.calc.lensU] : null;
  }
  function safeF2(f1, f2) {
    var a = Number(f1);
    if (typeof f2 === "number" && isFinite(f2) && f2 >= a && f2 < 2000) return f2;
    return a;
  }
  function resultNumbers() {
    var c = calcCrop();
    var f1 = Number(S.calc.f1);
    var f2 = safeF2(f1, S.calc.f2);
    var a = L.equivAperture(S.calc.a1, c);
    return { crop: c, f1: L.equivFocal(f1, c), f2: L.equivFocal(f2, c), a: a };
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
  function eqWith(lens, c) {
    var eq1 = L.equivFocal(lens.f1, c);
    var eq2 = L.equivFocal(lens.f2 || lens.f1, c);
    var ap = L.equivAperture(lens.a1, c);
    var eq = Math.round(eq1) === Math.round(eq2) ? L.formatMm(eq1) : Math.round(eq1) + "-" + Math.round(eq2) + " mm";
    return { eq: eq, ap: L.formatF(ap), range: [eq1, eq2], mid: (eq1 + eq2) / 2 };
  }
  function eqParts(lens) { return eqWith(lens, crop()); }
  function eqPartsCalc(lens) { return eqWith(lens, calcCrop()); }
  function nativeSpec(lens) {
    var hi = lens.f2 || lens.f1;
    var focal = Math.round(lens.f1) === Math.round(hi) ? Math.round(lens.f1) + " mm" : Math.round(lens.f1) + "-" + Math.round(hi) + " mm";
    return focal + " " + L.formatF(lens.a1);
  }
  function focalRangeLabel(f1, f2, a1) {
    var lo = Number(f1);
    var hi = safeF2(lo, f2);
    return Math.round(lo) + (hi !== lo ? "-" + Math.round(hi) : "") + " mm " + L.formatF(a1);
  }
  function shortLens(lens) {
    var n = String((lens && lens.n) || "");
    var first = n.split(/\s+/)[0];
    var m = String((lens && lens.m) || "").toLowerCase();
    if (first && m.indexOf(first.toLowerCase()) === 0 && n.length > first.length + 3) return n.slice(first.length).trim();
    return n;
  }
  function bagLabel(lens) {
    var n = shortLens(lens);
    var mm = n.match(/(\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?)\s*mm/i);
    if (!mm) return n;
    var tail = (n.split(/f\/?\s*\d+(?:[.,]\d+)?(?:-\d+(?:[.,]\d+)?)?/i)[1] || "").trim();
    return mm[1] + (tail ? " " + tail : "");
  }
  function lensSil(lens) {
    var zoom = lens && Math.abs(Number(lens.f2) - Number(lens.f1)) >= 1;
    var top = zoom ? 6 : 12;
    var h = 42 - top - 4;
    return '<svg viewBox="0 0 48 48" width="40" height="40" aria-hidden="true">' +
      '<rect x="15" y="' + top + '" width="18" height="' + h + '" rx="3" fill="#2B2E48"/>' +
      '<rect x="12.5" y="' + (top - 2) + '" width="23" height="6" rx="2.5" fill="#3E4266"/>' +
      '<rect x="15" y="' + (top + 10) + '" width="18" height="2" fill="#555A84"/>' +
      '<rect x="15" y="' + (top + 14) + '" width="18" height="2" fill="#555A84"/>' +
      (zoom ? '<rect x="15" y="' + (top + 18) + '" width="18" height="2" fill="#555A84"/>' : "") +
      '<rect x="16.5" y="38" width="15" height="4" rx="1.4" fill="#8E92B3"/>' +
      '<ellipse cx="24" cy="' + (top - 2) + '" rx="8" ry="2" fill="#6D5CFF"/></svg>';
  }
  function lensThumb(lens) {
    return '<span class="lth sil">' + lensSil(lens) + "</span>";
  }
  function brandMark(name, h) {
    var key = String(name || "").split(/\s+/)[0].toLowerCase();
    if (key === "panasonic") key = "lumix";
    var b = ownGet(BRANDS, key);
    if (!b) return '<span class="bwm">' + esc(String(name || "").toUpperCase()) + "</span>";
    var p = b[0].split(" ").map(Number);
    return '<svg class="lg" viewBox="' + b[0] + '" fill="currentColor" role="img" aria-label="' + esc(name) + '" style="height:' + h + "px;width:" + (h * p[2] / p[3]).toFixed(1) + 'px">' + b[1] + "</svg>";
  }
  function formatAcceptsMount(sensor, mount) {
    if (!sensor || !mount) return true;
    var kind = sensorKind(L.cropFactor(sensor.sw, sensor.sh));
    var seen = false;
    for (var i = 0; i < cameras.length; i++) {
      var allow = L.mountsFor(cameras[i].id, mountdb);
      if (!allow || allow.indexOf(mount) < 0) continue;
      seen = true;
      if (sensorKind(camCrop(cameras[i])) === kind) return true;
    }
    return !seen;
  }
  function lensFits(lens, cam) {
    if (!lens) return true;
    var b = cam || body();
    var m = lens.m || "";
    if (b) {
      var allow = L.mountsFor(b.id, mountdb);
      if (!allow || !m) return true;
      return allow.indexOf(m) >= 0;
    }
    if (S.sensor) return formatAcceptsMount(S.sensor, m);
    return true;
  }
  function sensorById(id) {
    if (id !== "ff" && id !== "apsc" && id !== "m43") return null;
    for (var i = 0; i < SENSORS.length; i++) if (SENSORS[i].id === id) return SENSORS[i];
    return null;
  }
  function calcCam() { return S.calcBodyId ? knownBody(S.calcBodyId) : null; }
  function calcFormat() { return S.calcSensorId ? sensorById(S.calcSensorId) : null; }
  function calcCrop() {
    var b = calcCam();
    if (b && b.sw && b.sh) return L.cropFactor(b.sw, b.sh);
    var f = calcFormat();
    if (f) return L.cropFactor(f.sw, f.sh);
    return 1;
  }
  function calcFits(lens) {
    var cam = calcCam();
    if (cam) return lensFits(lens, cam);
    var fmt = calcFormat();
    if (fmt) return formatAcceptsMount(fmt, lens && lens.m);
    return true;
  }
  function openStep2(recallBodyId, recallSensorId, from) {
    S.calcBodyId = null;
    S.calcSensorId = null;
    S.camQ = "";
    S.pinBody = null;
    S.pickBody = null;
    S.sensor = null;
    S.scMount = "";
    S.recallBody = null;
    S.recallSensor = null;
    S.sheet = null;
    S.sub = null;
    S.guide = null;
    S.quiz = false;
    S.tab = "calcola";
    S.step = 2;
    S.step2From = from || "";
    var cam = recallBodyId ? knownBody(recallBodyId) : null;
    if (cam) S.recallBody = cam.id;
    else if (recallSensorId && sensorById(recallSensorId)) S.recallSensor = recallSensorId;
    push();
    render();
  }
  function restoreStep2Selection() {
    if (S.calcBodyId && knownBody(S.calcBodyId)) {
      S.pickBody = S.calcBodyId;
      S.sensor = null;
      S.pinBody = null;
    } else if (S.calcSensorId && sensorById(S.calcSensorId)) {
      S.sensor = sensorById(S.calcSensorId);
      S.pickBody = null;
    }
  }
  function rowHtml(lens, mode) {
    var fit = lensFits(lens);
    var parts = fit ? eqParts(lens) : null;
    var v = verdict(lens);
    var pct = pctFor(lens);
    var badges = olPill(v);
    if (!fit) badges = '<span class="sl2-badge rare" data-fit="0">Attacco diverso</span>' + badges;
    if (pct != null) badges += '<span class="sl2-badge ' + (pct < 10 ? "rare" : "soft") + '" data-pct="' + pct + '">' + pct + "% scatti</span>";
    var owned = hasRef(kit.owned, lens);
    var trail = mode === "owned"
      ? '<span class="go">' + icon(I.chev) + "</span>"
      : (owned ? '<span class="add in">' + icon(I.check) + "</span>" : '<span class="add">' + icon(I.plus) + "</span>");
    var aside = pct != null ? "" : (mode === "owned" ? nativeSpec(lens) : (lens.m || lens.b || ""));
    var eq = fit
      ? '<span class="sl2-eq"><b>' + esc(parts.eq) + "</b><span>" + esc(parts.ap) + "</span></span>"
      : '<span class="sl2-eq bad"><b>Attacco diverso</b><span>n.d.</span></span>';
    return '<button type="button" class="sl2-row' + (pct != null ? " nw" : "") + '" data-act="detail" data-u="' + esc(lens.u || "") + '" data-id="' + esc(lens.id || "") + '" data-fit="' + (fit ? "1" : "0") + '">' +
      lensThumb(lens) + '<span class="tx"><b>' + esc(shortLens(lens)) + '</b><span class="meta">' + (aside ? '<span class="mount">' + esc(aside) + "</span>" : "") + badges + "</span></span>" +
      eq + trail + "</button>";
  }
  function nav() {
    var items = [
      ["calcola", "Calcola", I.calc],
      ["esplora", "Esplora", I.compass],
      ["corredo", "Corredo", I.cam],
      ["guida", "Guida", I.book]
    ];
    return '<nav class="sl2-nav" aria-label="Sezioni">' + items.map(function (it) {
      var dot = it[0] === "esplora" && S.tab === "calcola" ? " dot" : "";
      return '<button type="button" data-act="tab" data-tab="' + it[0] + '" class="' + (S.tab === it[0] ? "on" : "") + dot + '" aria-current="' + (S.tab === it[0] ? "page" : "false") + '"><span class="pill">' + icon(it[2]) + "</span>" + it[1] + "</button>";
    }).join("") + "</nav>";
  }
  function bar(title, back, right) {
    return '<div class="sl2-bar">' +
      (back ? '<button type="button" class="sl2-icon" data-act="' + (back === "close" ? "sheet-close" : "back") + '" aria-label="Indietro">' + icon(I.back) + "</button>" : "") +
      "<h2" + (back === "close" ? ' id="sl2-sheet-title"' : "") + ">" + esc(title) + "</h2>" + (right || "") + "</div>";
  }
  function stepBar(n, total, half) {
    var out = "";
    for (var i = 0; i < total; i++) {
      var cls = i < n - 1 ? "on" : (i === n - 1 ? (half ? "half" : "on") : "");
      out += '<i class="' + cls + '"></i>';
    }
    return '<div class="sl2-stepper big">' + out + "</div>";
  }
  function focalQuery(q) {
    var t = String(q || "").trim().replace(",", ".");
    var m = t.match(/^(\d+(?:\.\d+)?)$/);
    return m ? Number(m[1]) : null;
  }
  function homeHits() {
    // The whole catalogue. The remembered body and the Esplora chips do not filter this list.
    var raw = String(S.q || "").trim();
    if (!raw) return [];
    var q = L.normalizeName(raw);
    if (!q) return [];
    var tokens = q.split(" ").filter(Boolean);
    var lone = tokens.length === 1 && /^\d+(?:\.\d+)?$/.test(tokens[0]);
    var focal = lone ? Number(tokens[0]) : null;
    var ranked = [];
    lenses.forEach(function (lens, i) {
      var hay = L.normalizeName((lens.n || "") + " " + (lens.b || "") + " " + (lens.m || ""));
      var brand = String(lens.b || "").toLowerCase();
      if (brand.indexOf("fuji") === 0) hay += " fuji";
      var f1 = Number(lens.f1);
      var f2 = Number(lens.f2 || lens.f1);
      var words = hay.split(" ");
      var phrase = hay.indexOf(q) >= 0;
      var wordHit = tokens.every(function (t) {
        return words.some(function (w) { return w === t || (t.length >= 2 && w.indexOf(t) === 0); });
      });
      var nameHit = !lone && (phrase || wordHit);
      var exact = focal && Math.abs(f1 - focal) < 0.2 && Math.abs(f2 - focal) < 0.2;
      var covers = focal && f1 - 0.2 <= focal && f2 + 0.2 >= focal;
      if (!nameHit && !exact && !covers) return;
      ranked.push([exact ? 0 : (covers ? 1 : 2), i, lens]);
    });
    ranked.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
    return ranked.map(function (x) { return x[2]; });
  }
  var HAND_F_MIN = 14, HAND_F_MAX = 600, HAND_A_MIN = 0.7, HAND_A_MAX = 32;
  var FOCAL_STOPS = [14, 18, 24, 28, 35, 50, 85, 105, 135, 200, 300, 400, 600];
  var FOCAL_ZK = 230;
  var AP_STOPS = [0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.4, 1.6, 1.8, 2, 2.2, 2.5, 2.8, 3.2, 3.5, 4, 4.5, 5, 5.6, 6.3, 7.1, 8, 9, 10, 11, 13, 14, 16, 18, 20, 22, 25, 29, 32];
  var AP_FULL = { 0.7: 1, 1: 1, 1.4: 1, 2: 1, 2.8: 1, 4: 1, 5.6: 1, 8: 1, 11: 1, 16: 1, 22: 1, 32: 1 };
  var AP_BS = 40, AP_PAD = 520, AP_H = 82;
  var handObs = null, handDrag = null, scrollHand = false;
  function motionOk() {
    try { return !window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return true; }
  }
  function clampF(v) {
    var n = Number(v);
    if (!isFinite(n)) return HAND_F_MIN;
    if (n < HAND_F_MIN) return HAND_F_MIN;
    if (n > HAND_F_MAX) return HAND_F_MAX;
    return Math.round(n * 10) / 10;
  }
  function clampA(v) {
    var n = Number(v);
    if (!isFinite(n)) return HAND_A_MIN;
    if (n < HAND_A_MIN) return HAND_A_MIN;
    if (n > HAND_A_MAX) return HAND_A_MAX;
    return Math.round(n * 1000) / 1000;
  }
  function nearAp(v) {
    var b = 0, bd = 1e9, n = Number(v);
    if (!(n > 0)) n = 1.8;
    for (var i = 0; i < AP_STOPS.length; i++) {
      var d = Math.abs(Math.log(n / AP_STOPS[i]));
      if (d < bd) { bd = d; b = i; }
    }
    return b;
  }
  function nearestFocal(v) {
    var best = FOCAL_STOPS[0], bd = 1e9, n = Number(v);
    if (!(n > 0)) n = 50;
    for (var i = 0; i < FOCAL_STOPS.length; i++) {
      var d = Math.abs(Math.log(n / FOCAL_STOPS[i]));
      if (d < bd) { bd = d; best = FOCAL_STOPS[i]; }
    }
    return best;
  }
  function focalStep(dir) {
    var v = Number(S.handF) || 50;
    if (dir > 0) {
      for (var i = 0; i < FOCAL_STOPS.length; i++) if (FOCAL_STOPS[i] > v + 0.05) return FOCAL_STOPS[i];
      return FOCAL_STOPS[FOCAL_STOPS.length - 1];
    }
    for (var j = FOCAL_STOPS.length - 1; j >= 0; j--) if (FOCAL_STOPS[j] < v - 0.05) return FOCAL_STOPS[j];
    return FOCAL_STOPS[0];
  }
  function handShownF(v) {
    var n = Number(v);
    if (!isFinite(n)) return "";
    if (Math.abs(n - Math.round(n)) < 0.001) return String(Math.round(n));
    return L.formatIt(n, 1);
  }
  function handShownA(v) {
    var n = Math.round(Number(v) * 10) / 10;
    if (!isFinite(n)) return "";
    return L.formatIt(n, 1);
  }
  function handSummary() {
    var f1, f2, a;
    var ranged = S.calc && !S.calc.lensU && S.calc.f1 > 0 && safeF2(S.calc.f1, S.calc.f2) !== Number(S.calc.f1);
    if (S.presetId && S.calc && S.calc.f1 > 0) {
      f1 = Number(S.calc.f1);
      f2 = safeF2(f1, S.calc.f2);
      a = S.calc.a1;
    } else if (ranged && Math.abs(Number(S.handF) - safeF2(S.calc.f1, S.calc.f2)) < 0.05) {
      f1 = Number(S.calc.f1);
      f2 = safeF2(f1, S.calc.f2);
      a = S.handA || S.calc.a1 || 1.8;
    } else {
      f1 = Number(S.handF) || 50;
      f2 = f1;
      a = S.handA || 1.8;
    }
    var focal = Math.round(f1) === Math.round(f2) ? Math.round(f1) + " mm" : Math.round(f1) + "-" + Math.round(f2) + " mm";
    return focal + " · " + L.formatF(a);
  }
  function apEngrave(v) { return String(v).replace(".", ","); }
  function apertureStrip() {
    if (apertureStrip.svg) return apertureStrip.svg;
    var n = AP_STOPS.length;
    var W = (n - 1) * AP_BS + 2 * AP_PAD;
    var st = ['<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + AP_H + '" viewBox="0 0 ' + W + " " + AP_H + '" aria-hidden="true" focusable="false"><defs>',
      '<pattern id="sl2kn" width="6" height="34" patternUnits="userSpaceOnUse"><rect width="6" height="34" fill="#1c1d23"/><rect x="1" width="2.8" height="34" fill="#4c4e5a"/><rect x="1.3" width="1" height="34" fill="#8a8c9a" opacity=".55"/></pattern>',
      '<linearGradient id="sl2kg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".45"/></linearGradient>',
      '<linearGradient id="sl2sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22232a"/><stop offset=".35" stop-color="#17181d"/><stop offset="1" stop-color="#0d0d11"/></linearGradient></defs>',
      '<rect width="' + W + '" height="34" fill="url(#sl2kn)"/><rect width="' + W + '" height="34" fill="url(#sl2kg)"/>',
      '<rect y="34" width="' + W + '" height="2.5" fill="#050507"/><rect y="36.5" width="' + W + '" height="' + (AP_H - 36.5) + '" fill="url(#sl2sg)"/>',
      '<rect y="36.5" width="' + W + '" height=".8" fill="#fff" opacity=".12"/>'];
    for (var i = 0; i < n; i++) {
      var v = AP_STOPS[i];
      var x = AP_PAD + i * AP_BS;
      if (AP_FULL[v]) {
        st.push('<rect x="' + (x - 1) + '" y="38" width="2" height="12" rx="1" fill="#ececf2"/>');
        st.push('<text x="' + x + '" y="70" text-anchor="middle" font-family="ui-sans-serif,system-ui,Arial,sans-serif" font-size="17" font-weight="650" fill="' + (v === 0.7 ? "#ff9d5c" : "#f3f3f7") + '">' + apEngrave(v) + "</text>");
      } else {
        st.push('<rect x="' + (x - 0.7) + '" y="38" width="1.4" height="7" fill="#8d8e9a"/><circle cx="' + x + '" cy="64" r="1.3" fill="#6d6e7a"/>');
      }
    }
    st.push("</svg>");
    apertureStrip.svg = st.join("");
    return apertureStrip.svg;
  }
  function freeQuery(q) {
    var t = String(q || "").trim().toLowerCase().replace(/,/g, ".");
    t = t.replace(/mm\b/g, " ").replace(/\s+/g, " ").trim();
    var m = t.match(/^(\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?))?(?:\s*(?:f\s*\/?\s*)?(\d+(?:\.\d+)?))?$/);
    if (!m) return null;
    var f = Number(m[1]);
    if (!(f > 0)) return null;
    var f2 = m[2] != null && m[2] !== "" ? Number(m[2]) : null;
    if (f2 != null && !(f2 > f)) f2 = null;
    var a = m[3] != null && m[3] !== "" ? Number(m[3]) : null;
    if (a != null && !(a > 0)) return null;
    return { f: f, f2: f2, a: a };
  }
  function focalHeading(n) {
    var rounded = Math.round(Number(n) * 10) / 10;
    var label = Math.abs(rounded - Math.round(rounded)) < 0.05 ? String(Math.round(rounded)) : L.formatIt(rounded, 1);
    return "Obiettivi da " + label + " mm";
  }
  function parseHandField(raw) {
    var t = String(raw || "").trim().replace(",", ".");
    t = t.replace(/mm/ig, "").replace(/f\s*\/?/ig, "").trim();
    if (!t || t === "." || t === "-") return null;
    var n = parseFloat(t);
    return isFinite(n) ? n : null;
  }
  function commitHandFields() {
    var fIn = document.getElementById("sl2-hand-f");
    var aIn = document.getElementById("sl2-hand-a");
    var nf = fIn ? parseHandField(fIn.value) : null;
    var na = aIn ? parseHandField(aIn.value) : null;
    if (nf == null && na == null) return;
    adoptHand(nf == null ? S.handF : nf, na == null ? S.handA : na, true);
  }
  function ensureHand() {
    if (!(S.handF > 0)) S.handF = (S.calc && S.calc.f1 > 0) ? safeF2(S.calc.f1, S.calc.f2) : 50;
    if (!(S.handA > 0)) S.handA = (S.calc && S.calc.a1 > 0) ? S.calc.a1 : 1.8;
    S.handF = clampF(S.handF);
    S.handA = clampA(S.handA);
  }
  function handRange() {
    if (!S.calc || S.calc.lensU || !(Number(S.calc.f1) > 0)) return null;
    var lo = Number(S.calc.f1);
    var hi = safeF2(lo, S.calc.f2);
    if (!(hi > lo)) return null;
    if (Math.abs((Number(S.handF) || 0) - hi) > 0.05) return null;
    return { f1: lo, f2: hi };
  }
  function adoptHand(f, a, user) {
    var nextF = clampF(f);
    var nextA = clampA(a);
    var focalChanged = Math.abs(nextF - (Number(S.handF) || 0)) > 1e-6;
    var changed = focalChanged || Math.abs(nextA - (Number(S.handA) || 0)) > 1e-6;
    var keep = user && changed && !focalChanged ? handRange() : null;
    S.handF = nextF;
    S.handA = nextA;
    if (user && changed) {
      S.presetId = "";
      S.handReturn = true;
      if (keep) S.calc = { f1: keep.f1, f2: keep.f2, a1: nextA, lensU: null };
      else S.calc = { f1: nextF, f2: nextF, a1: nextA, lensU: null };
    }
    return changed;
  }
  function openHandFresh() {
    ensureHand();
    if (!(S.calc && S.calc.f1 > 0) || S.calc.lensU) {
      if (!(S.calc && S.calc.f1 > 0)) { S.handF = 50; S.handA = 1.8; }
      if (!S.presetId) S.calc = { f1: S.handF, f2: S.handF, a1: S.handA, lensU: null };
    }
    S.handOpen = true;
    scrollHand = true;
  }
  function openHandFromFree(free, freshAperture) {
    var f = clampF(free.f);
    var hi = free.f2 != null ? clampF(free.f2) : f;
    if (!(hi >= f)) hi = f;
    var a = free.a != null ? clampA(free.a) : (freshAperture ? 1.8 : (S.handA > 0 ? S.handA : (S.calc && S.calc.a1 > 0 ? S.calc.a1 : 1.8)));
    S.presetId = "";
    S.handF = hi;
    S.handA = a;
    S.calc = { f1: f, f2: hi, a1: a, lensU: null };
    S.q = "";
    S.homeLimit = 8;
    S.handOpen = true;
    S.handReturn = true;
    scrollHand = true;
    render();
  }
  function handPill() {
    return '<button type="button" class="hand-pill" data-act="hand-toggle" aria-expanded="false"><span class="ic">' + icon(I.sliders) + '</span><span>Imposta mm e diaframma</span><span class="chev">' + icon(I.chev) + "</span></button>";
  }
  function handFreeRow(free) {
    var n = Number(free.f);
    var hi = free.f2 != null ? Number(free.f2) : n;
    if (!(hi > n)) hi = n;
    function num(v) {
      return Math.abs(v - Math.round(v)) < 0.05 ? String(Math.round(v)) : L.formatIt(v, 1);
    }
    var label = (hi !== n ? num(n) + "-" + num(hi) : num(n)) + " mm · scegli il diaframma";
    return '<button type="button" class="hand-hit" data-act="hand-prefill" data-hand-hit="1"><span class="ic">' + icon(I.sliders) + '</span><span class="tx"><b>' + esc(label) + '</b><small>Focale libera, senza obiettivo</small></span><span class="go">' + icon(I.chev) + "</span></button>";
  }
  function handPanel() {
    ensureHand();
    var fNow = String(S.handF);
    var aNow = String(Math.round(S.handA * 1000) / 1000);
    return '<div class="hand-wrap" data-manual="1"><div class="hand-inn"><div class="hand-card">' +
      '<div class="hand-hd"><span class="ic">' + icon(I.sliders) + '</span><span class="t"><b>Imposta a mano</b><small>Senza obiettivo</small></span>' +
      '<b class="hand-sum" data-hand-sum="1">' + esc(handSummary()) + '</b>' +
      '<button type="button" class="hand-x" data-act="hand-toggle" aria-expanded="true" aria-label="Chiudi">' + icon(I.chev) + "</button></div>" +
      '<div class="hand-lab"><label for="sl2-hand-f">Focale</label><span class="hand-field"><input id="sl2-hand-f" inputmode="decimal" autocomplete="off" aria-label="Focale in millimetri" value="' + esc(handShownF(S.handF)) + '"><span class="suf">mm</span><span class="pn" aria-hidden="true">' + icon(I.edit) + "</span></span></div>" +
      '<div class="zring" id="sl2-focal" tabindex="0" role="slider" aria-label="Ghiera della focale" aria-valuemin="' + HAND_F_MIN + '" aria-valuemax="' + HAND_F_MAX + '" aria-valuenow="' + esc(fNow) + '" aria-valuetext="' + esc(handShownF(S.handF) + " millimetri") + '"><div class="zr-knurl"></div><div class="zr-strip" id="sl2-focal-strip"></div><div class="zr-shade"></div><div class="bar-idx"></div></div>' +
      '<div class="hand-lab"><label for="sl2-hand-a">Diaframma</label><span class="hand-field"><span class="pre">f/</span><input id="sl2-hand-a" inputmode="decimal" autocomplete="off" aria-label="Diaframma" value="' + esc(handShownA(S.handA)) + '"><span class="pn" aria-hidden="true">' + icon(I.edit) + "</span></span></div>" +
      '<div class="barrel" id="sl2-aperture" tabindex="0" role="slider" aria-label="Ghiera dei diaframmi" aria-valuemin="' + HAND_A_MIN + '" aria-valuemax="' + HAND_A_MAX + '" aria-valuenow="' + esc(aNow) + '" aria-valuetext="' + esc("f/" + handShownA(S.handA)) + '"><div class="bar-body">SensorLens · 1:0,7–32</div><div class="bar-strip" id="sl2-ap-strip">' + apertureStrip() + '</div><div class="bar-shade"></div><div class="bar-idx"></div></div>' +
      '<button type="button" class="cta" data-act="hand-go"><span>Avanti</span> ' + icon(I.fwd) + "</button></div></div></div>";
  }
  function scrollManualCard(lastH, tries) {
    var scroller = root.querySelector(".sl2-scroll");
    var card = root.querySelector(".card.start");
    var btn = root.querySelector("[data-act='hand-go']");
    if (!scroller || !card || !card.isConnected) return;
    var h = card.getBoundingClientRect().height;
    if ((tries || 0) < 40 && (lastH == null || Math.abs(h - lastH) > 0.5)) {
      requestAnimationFrame(function () { scrollManualCard(h, (tries || 0) + 1); });
      return;
    }
    var sBox = scroller.getBoundingClientRect();
    var top = card.getBoundingClientRect().top - sBox.top + scroller.scrollTop - 8;
    if (btn) {
      var btnBottom = btn.getBoundingClientRect().bottom - sBox.top + scroller.scrollTop;
      if (btnBottom - top > scroller.clientHeight - 8) top = btnBottom - scroller.clientHeight + 12;
    }
    scroller.scrollTop = Math.max(0, top);
  }
  function focusStill(el) {
    if (!el || !el.focus) return;
    var scroller = root.querySelector(".sl2-scroll");
    var top = scroller ? scroller.scrollTop : 0;
    var y = window.scrollY || 0;
    try { el.focus({ preventScroll: true }); }
    catch (err) { try { el.focus(); } catch (err2) {} }
    if (scroller && Math.abs(scroller.scrollTop - top) > 0.5) scroller.scrollTop = top;
    if ((window.scrollY || 0) !== y) window.scrollTo(0, y);
  }
  function syncPresetChrome() {
    var nodes = root.querySelectorAll(".sl2-preset");
    for (var i = 0; i < nodes.length; i++) {
      var on = !!S.presetId && nodes[i].getAttribute("data-preset") === S.presetId;
      nodes[i].classList.toggle("on", on);
      nodes[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
    if (!S.presetId) {
      var go = root.querySelector(".preset-go");
      if (go) go.remove();
    }
  }
  function paintHand() {
    var sum = root.querySelector("[data-hand-sum]");
    if (sum) sum.textContent = handSummary();
    var fEl = document.getElementById("sl2-focal");
    var aEl = document.getElementById("sl2-aperture");
    var fIn = document.getElementById("sl2-hand-f");
    var aIn = document.getElementById("sl2-hand-a");
    if (fIn && document.activeElement !== fIn) fIn.value = handShownF(S.handF);
    if (aIn && document.activeElement !== aIn) aIn.value = handShownA(S.handA);
    if (fEl) {
      fEl.setAttribute("aria-valuenow", String(S.handF));
      fEl.setAttribute("aria-valuetext", handShownF(S.handF) + " millimetri");
      layoutFocal(false);
    }
    if (aEl) {
      aEl.setAttribute("aria-valuenow", String(S.handA));
      aEl.setAttribute("aria-valuetext", "f/" + handShownA(S.handA));
      layoutAp(false);
    }
  }
  function layoutFocal(snap) {
    var ring = document.getElementById("sl2-focal");
    var strip = document.getElementById("sl2-focal-strip");
    if (!ring || !strip) return;
    var zw = ring.clientWidth || 280;
    var min = FOCAL_STOPS[0];
    var max = FOCAL_STOPS[FOCAL_STOPS.length - 1];
    var zx = function (v) { return FOCAL_ZK * Math.log(v / min); };
    var pad = zw / 2 + 30;
    if (strip._builtW !== zw) {
      var W = Math.ceil(zx(max) + 2 * pad);
      var h = "";
      for (var i = 0; i < FOCAL_STOPS.length; i++) {
        var x = pad + zx(FOCAL_STOPS[i]);
        h += '<span class="t" style="left:' + x.toFixed(1) + 'px"></span>';
        h += '<span class="n" style="left:' + x.toFixed(1) + 'px">' + FOCAL_STOPS[i] + "</span>";
      }
      for (var j = 0; j < FOCAL_STOPS.length - 1; j++) {
        var mid = pad + (zx(FOCAL_STOPS[j]) + zx(FOCAL_STOPS[j + 1])) / 2;
        h += '<span class="t m" style="left:' + mid.toFixed(1) + 'px"></span>';
      }
      strip.style.width = W + "px";
      strip.innerHTML = h;
      strip._builtW = zw;
      strip._pad = pad;
    }
    var v = clampF(S.handF || 50);
    var xAt = (strip._pad || pad) + FOCAL_ZK * Math.log(v / min);
    strip.classList.toggle("snap", !!snap && motionOk());
    strip.style.transform = "translate3d(" + ((zw / 2) - xAt).toFixed(1) + "px,0,0)";
  }
  function layoutAp(mode) {
    var ring = document.getElementById("sl2-aperture");
    var strip = document.getElementById("sl2-ap-strip");
    if (!ring || !strip) return;
    var cw = ring.clientWidth || 280;
    var pos = nearAp(S.handA || 1.8);
    strip.classList.toggle("snap", mode === "snap" && motionOk());
    strip.classList.toggle("slide", mode === "slide" && motionOk());
    strip.style.transform = "translate3d(" + (cw / 2 - AP_PAD - pos * AP_BS).toFixed(1) + "px,0,0)";
  }
  function bindHands() {
    if (handObs) { handObs.disconnect(); handObs = null; }
    var focal = document.getElementById("sl2-focal");
    var ap = document.getElementById("sl2-aperture");
    if (!focal && !ap) return;
    layoutFocal(false);
    layoutAp(motionOk() ? "slide" : null);
    function watch(ring, kind) {
      if (!ring) return;
      ring.addEventListener("pointerdown", function (e) {
        if (e.button != null && e.button !== 0) return;
        handDrag = { kind: kind, id: e.pointerId, x: e.clientX, f: S.handF, a: S.handA, moved: false };
        ring.classList.add("drag");
        try { ring.setPointerCapture(e.pointerId); } catch (err) {}
        focusStill(ring);
      });
      ring.addEventListener("pointermove", function (e) {
        if (!handDrag || handDrag.kind !== kind || e.pointerId !== handDrag.id) return;
        var dx = e.clientX - handDrag.x;
        if (Math.abs(dx) > 3) handDrag.moved = true;
        if (kind === "f") {
          var v = handDrag.f * Math.exp(-dx / FOCAL_ZK);
          adoptHand(v, S.handA, false);
          paintHand();
        } else {
          var np = nearAp(handDrag.a) - dx / AP_BS;
          var i = Math.round(Math.max(0, Math.min(AP_STOPS.length - 1, np)));
          adoptHand(S.handF, AP_STOPS[i], false);
          paintHand();
        }
      });
      function end(e) {
        if (!handDrag || handDrag.kind !== kind || (e && e.pointerId != null && e.pointerId !== handDrag.id)) return;
        var moved = handDrag.moved;
        handDrag = null;
        ring.classList.remove("drag");
        if (!moved) { paintHand(); return; }
        var range = kind === "a" ? handRange() : null;
        if (kind === "f") adoptHand(nearestFocal(S.handF), S.handA, true);
        else adoptHand(S.handF, AP_STOPS[nearAp(S.handA)], true);
        S.presetId = "";
        S.handReturn = true;
        if (range) S.calc = { f1: range.f1, f2: range.f2, a1: S.handA, lensU: null };
        else S.calc = { f1: S.handF, f2: S.handF, a1: S.handA, lensU: null };
        paintHand();
        syncPresetChrome();
      }
      ring.addEventListener("pointerup", end);
      ring.addEventListener("pointercancel", end);
      ring.addEventListener("lostpointercapture", function (e) {
        if (e && e.buttons) return;
        end(e);
      });
      ring.addEventListener("keydown", function (e) {
        var k = e.key;
        var nextF = S.handF, nextA = S.handA, hit = false;
        if (kind === "f") {
          if (k === "ArrowRight" || k === "ArrowUp") { nextF = focalStep(1); hit = true; }
          else if (k === "ArrowLeft" || k === "ArrowDown") { nextF = focalStep(-1); hit = true; }
          else if (k === "Home") { nextF = HAND_F_MIN; hit = true; }
          else if (k === "End") { nextF = HAND_F_MAX; hit = true; }
        } else {
          var i = nearAp(S.handA);
          if (k === "ArrowRight" || k === "ArrowUp") { i = Math.min(AP_STOPS.length - 1, i + 1); hit = true; }
          else if (k === "ArrowLeft" || k === "ArrowDown") { i = Math.max(0, i - 1); hit = true; }
          else if (k === "Home") { i = 0; hit = true; }
          else if (k === "End") { i = AP_STOPS.length - 1; hit = true; }
          if (hit) nextA = AP_STOPS[i];
        }
        if (!hit) return;
        e.preventDefault();
        adoptHand(nextF, nextA, true);
        paintHand();
        syncPresetChrome();
      });
    }
    watch(focal, "f");
    watch(ap, "a");
    if (window.ResizeObserver) {
      handObs = new ResizeObserver(function () { layoutFocal(false); layoutAp(false); });
      if (focal) handObs.observe(focal);
      if (ap) handObs.observe(ap);
    }
    [document.getElementById("sl2-hand-f"), document.getElementById("sl2-hand-a")].forEach(function (field) {
      if (!field) return;
      field.addEventListener("blur", function () {
        var num = parseHandField(field.value);
        if (num == null) { paintHand(); return; }
        var focalField = field.id === "sl2-hand-f";
        var hadPreset = !!S.presetId;
        adoptHand(focalField ? num : S.handF, focalField ? S.handA : num, true);
        paintHand();
        if (hadPreset && !S.presetId) syncPresetChrome();
      });
    });
  }
  function inAndroidApp() {
    try {
      return location.hostname === "appassets.androidplatform.net"
        || !!window.SensorLensNative
        || document.documentElement.classList.contains("sl-android-app");
    } catch (e) {
      return false;
    }
  }
  function home() {
    var hits = homeHits();
    var shown = hits.slice(0, S.homeLimit || 8);
    var resume = kit.lastCalc;
    var resumeBody = resume && resume.bodyId && ownGet(camById, resume.bodyId);
    var resumeFmt = resume && !resume.bodyId && resume.sensorId ? sensorById(resume.sensorId) : null;
    var b = body();
    var wn = wishLenses().length + wishBodyRows().length;
    return '<header class="sl2-hero"><img class="bg" alt="" src="hero/hero-768.webp"><div class="shade"></div>' +
      '<div class="sl2-top">' + logo() + '<div class="sl2-brand">SensorLens</div>' +
      '<button type="button" class="xp wish" data-act="home-wish" aria-label="Wishlist">' + icon(I.heart) + (wn ? "<b>" + wn + "</b>" : "") + "</button>" +
      '<button type="button" class="sl2-icon" data-act="focus-q" aria-label="Cerca">' + icon(I.search) + "</button>" +
      '<button type="button" class="sl2-icon" data-act="theme" data-theme-toggle="1" aria-label="' + (kit.theme === "dark" ? "Tema chiaro" : "Tema scuro") + '">' + icon(kit.theme === "dark" ? I.sun : I.moon) + "</button></div>" +
      '<div class="tx"><h1>Trova il tuo<br>equivalente <em>perfetto</em></h1>' +
      "<p>Focale e sfocato sul tuo sensore, in 3 tocchi.</p></div></header>" +
      '<div class="sl2-main sl2-overlap"><section class="card start" data-step="1">' +
      '<div class="sl2-stepper"><i class="half"></i><i></i><i></i></div>' +
      '<div class="sl2-steplab"><span><b>Passo 1 di 3</b> · Obiettivo o focale</span>' +
      '<button type="button" class="sl2-linkish" data-act="sheet" data-sheet="body">' + (b ? esc(shortName(b)) : "Scegli il corpo") + "</button></div>" +
      '<form class="sl2-search"><span aria-hidden="true">' + icon(I.search) + '</span>' +
      '<input id="sl2-q" inputmode="search" autocomplete="off" placeholder="Cerca obiettivo o scrivi «85»" value="' + esc(S.q) + '" aria-label="Cerca obiettivo o scrivi una focale">' +
      '<button class="sl2-go" type="button" data-act="search-go" aria-label="Avanti">' + icon(I.fwd) + "</button></form>" +
      (function () {
        var free = freeQuery(S.q);
        if (!shown.length && !free) return S.handOpen ? handPanel() : handPill();
        return '<div id="sl2-hits">' +
          (free ? handFreeRow(free) + '<p class="hit-kicker">' + esc(focalHeading(free.f)) + "</p>" : "") +
          shown.map(function (lens) {
            return '<button type="button" class="sl2-row" data-act="pick-lens" data-u="' + esc(lens.u) + '">' + lensThumb(lens) + '<span class="tx"><b>' + esc(shortLens(lens)) + '</b><span class="meta"><span class="mount">' + esc(lens.m) + "</span></span></span></button>";
          }).join("") +
          (hits.length > shown.length ? '<button type="button" class="tapmore" data-act="home-more">Vedi tutti i ' + hits.length + " " + icon(I.chev) + "</button>" : "") +
          "</div>";
      })() +
      "</section>" +
      ((L.TESTER_CARD && L.TESTER_GROUP_URL && !inAndroidApp())
        ? '<section class="card sl2-tester" data-tester-card="1">' +
          '<div class="sl2-tester-top">' +
          '<span class="sl2-tester-ic" aria-hidden="true">' + icon(I.phone) + "</span>" +
          "<span>" +
          "<b>Diventa tester dell'app Android</b>" +
          "<small>Ci servono 12 persone per 14 giorni. È gratis.</small>" +
          "</span>" +
          "</div>" +
          '<a class="sl2-tester-btn" href="' + esc(L.TESTER_GROUP_URL) + '" target="_blank" rel="noopener noreferrer" aria-label="Voglio provarla (si apre in una nuova scheda)">Voglio provarla →</a>' +
          "</section>"
        : "") +
      '<div class="sl2-hrow"><h2 class="sl2-h">Che foto vuoi fare oggi?</h2><button type="button" class="sl2-linkish" data-act="sheet" data-sheet="presets">Tutti i preset</button></div>' +
      '<div class="sl2-presets" data-home-presets="1">' + homePresetCards() + "</div>" +
      (S.presetId ? '<div class="preset-go"><button type="button" class="cta" data-act="preset-go"><span>Avanti</span> ' + icon(I.fwd) + "</button></div>" : "") +
      (resume ? '<div class="sl2-resume"><span class="bolt">' + icon(I.bolt) + '</span><p><b>Ripeti l\'ultimo calcolo</b><small>' +
        esc((resumeBody ? shortName(resumeBody) + " · " : (resumeFmt ? resumeFmt.name + " · " : "")) + focalRangeLabel(resume.f1, resume.f2, resume.a1)) +
        '</small></p><button type="button" class="tap" data-act="resume">1 tap ' + icon(I.fwd) + "</button></div>" : "") +
      "</div>";
  }
  function cropShort(c) {
    return L.formatIt(c, 1).replace(/,0$/, "") + "×";
  }
  function presetById(id) {
    for (var i = 0; i < PRESETS.length; i++) if (PRESETS[i].id === id) return PRESETS[i];
    return null;
  }
  function presetCard(p) {
    var on = S.presetId === p.id;
    return '<button type="button" class="sl2-preset' + (on ? " on" : "") + '" data-act="preset" data-preset="' + esc(p.id) + '" aria-pressed="' + (on ? "true" : "false") + '"><span class="sl2-ico">' + icon(I[p.icon] || I.lens) + "</span><span><b>" + esc(p.name) + "</b><small>" + esc(p.sub) + "</small></span></button>";
  }
  function homePresetCards() {
    var rows = PRESETS.filter(function (p) { return p.home; });
    var picked = presetById(S.presetId);
    if (picked && !picked.home) rows = rows.concat([picked]);
    return rows.map(presetCard).join("");
  }
  function presetSheet() {
    return '<div class="shh fh"><span class="tt"><b id="sl2-sheet-title">Tutti i preset</b><small>Focale e diaframma tipici, su full frame</small></span><button type="button" class="close" data-act="close-x" aria-label="Chiudi">' + icon(I.x) + "</button></div>" +
      '<div class="sl2-presets" data-preset-sheet="1">' + PRESETS.map(presetCard).join("") + "</div>";
  }
  function sysOfLens(lens) {
    if (!lens || !mountdb || !mountdb.systems) return "";
    var keys = Object.keys(mountdb.systems);
    for (var i = 0; i < keys.length; i++) {
      var s = mountdb.systems[keys[i]];
      if (s && s.m && s.m.indexOf(lens.m) >= 0) return keys[i];
    }
    return "";
  }
  function camSys(c) {
    var k = mountdb && mountdb.cameras ? ownGet(mountdb.cameras, c.id) : null;
    return typeof k === "string" ? k : "";
  }
  function camCrop(c) { return L.cropFactor(c.sw, c.sh); }
  function mountChips(active, act) {
    return '<div class="sl2-chips mch">' + MOUNT_CHIPS.map(function (k) {
      var on = active === k;
      return '<button type="button" class="chip' + (on ? " on" : "") + '" data-act="' + act + '" data-sys="' + esc(k) + '">' + (on ? icon(I.check) : "") + esc(sysLabel(k) || k) + "</button>";
    }).join("") + "</div>";
  }
  function step2Recall(lens) {
    var cam = S.recallBody ? knownBody(S.recallBody) : null;
    if (cam) {
      var fits = !lens || lensFits(lens, cam);
      var kind = sensorKind(camCrop(cam));
      var sub = fits ? (cam.n + " · " + kind) : "Attacco diverso";
      return '<button type="button" class="recall' + (fits ? "" : " blocked") + '" data-act="recall" data-id="' + esc(cam.id) + '"' + (fits ? "" : ' disabled data-recall="blocked"') + '><span class="ico">' +
        (cam.img ? '<img alt="" src="' + esc(cam.img) + '">' : icon(I.cam)) + '</span><span class="t"><b>Usa ' + esc(shortName(cam)) + "</b><small>" + esc(sub) + "</small></span></button>";
    }
    var fmt = S.recallSensor ? sensorById(S.recallSensor) : null;
    if (!fmt) return "";
    var c = L.cropFactor(fmt.sw, fmt.sh);
    return '<button type="button" class="recall" data-act="recall" data-sensor="' + esc(fmt.id) + '"><span class="ico">' + icon(I.frames) + '</span><span class="t"><b>Usa ' + esc(fmt.name) + "</b><small>" + esc(fmt.name) + " · crop " + cropShort(c) + "</small></span></button>";
  }
  function lensFamilyKey(lens) {
    var brand = L.normalizeName((lens && lens.b) || "").replace(/\s/g, "");
    var fish = /fish/.test(L.normalizeName((lens && lens.n) || "")) ? "1" : "0";
    return brand + "|" + Number(lens.f1) + "|" + Number(lens.f2 || lens.f1) + "|" + Number(lens.a1) + "|" + fish;
  }
  function lensFamily(lens) {
    if (!lens) return [];
    var key = lensFamilyKey(lens);
    var rows = lenses.filter(function (l) { return lensFamilyKey(l) === key; });
    return rows.length ? rows : [lens];
  }
  function lensForCamera(lens, cam) {
    if (!lens || !cam) return null;
    if (lensFits(lens, cam)) return lens;
    var family = lensFamily(lens);
    for (var i = 0; i < family.length; i++) if (lensFits(family[i], cam)) return family[i];
    return null;
  }
  function familyMountLabel(lens) {
    var names = [];
    var chosen = lens && lens.m;
    if (chosen) names.push(chosen);
    lensFamily(lens).forEach(function (l) {
      if (l.m && names.indexOf(l.m) < 0) names.push(l.m);
    });
    return names.join(", ") || "sconosciuto";
  }
  function camQueryMatch(c, q) {
    return L.normalizeName(c.n + " " + c.b).indexOf(q) >= 0;
  }
  function step2Rows() {
    var q = L.normalizeName(S.camQ);
    var lens = currentLens();
    var chip = S.scMount || "";
    var pool = lens ? cameras.filter(function (c) { return !!lensForCamera(lens, c); }) : cameras;
    var narrowed = cameras.filter(function (c) {
      if (q && !camQueryMatch(c, q)) return false;
      if (!lens && !q && camSys(c) !== (chip || "sony-e")) return false;
      if (lens && chip && camSys(c) !== chip) return false;
      return true;
    });
    var list = narrowed.filter(function (c) { return pool.indexOf(c) >= 0; });
    var rejected = !!lens && narrowed.length > 0 && list.length === 0;
    var pickedCam = S.pickBody ? ownGet(camById, S.pickBody) : null;
    if (pickedCam && lens && !lensForCamera(lens, pickedCam)) pickedCam = null;
    if (pickedCam && list.every(function (c) { return c.id !== pickedCam.id; })) {
      var matchesQ = !q || camQueryMatch(pickedCam, q);
      var matchesChip = !chip || camSys(pickedCam) === chip;
      if (matchesQ && matchesChip) list.unshift(pickedCam);
    }
    list.sort(function (a, b) {
      var pick = (b.id === S.pickBody ? 1 : 0) - (a.id === S.pickBody ? 1 : 0);
      if (pick) return pick;
      if (!lens) return 0;
      return (lensFits(lens, b) ? 1 : 0) - (lensFits(lens, a) ? 1 : 0);
    });
    list = list.slice(0, q ? 8 : 5);
    var shown = false;
    for (var i = 0; i < list.length; i++) if (pickedCam && list[i].id === pickedCam.id) shown = true;
    if (!shown) pickedCam = null;
    return { q: q, lens: lens, chip: chip, list: list, rejected: rejected, pickedCam: pickedCam };
  }
  function dropHiddenPick() {
    if (S.pickBody && !step2Rows().pickedCam) S.pickBody = null;
  }
  function sensorStep() {
    dropHiddenPick();
    var rows = step2Rows();
    var q = rows.q;
    var lens = rows.lens;
    var chip = rows.chip;
    var list = rows.list;
    var rejected = rows.rejected;
    var pickedCam = rows.pickedCam;
    var kindId = pickedCam ? { "Full frame": "ff", "APS-C": "apsc", "Micro 4/3": "m43" }[sensorKind(camCrop(pickedCam))] : (S.sensor && S.sensor.id);
    var focalHi = safeF2(S.calc.f1, S.calc.f2);
    var title = lens ? lens.n : (Math.round(Number(S.calc.f1)) + (focalHi !== Number(S.calc.f1) ? "-" + Math.round(focalHi) : "") + " mm " + L.formatF(S.calc.a1));
    var formatBlocked = !pickedCam && !!S.sensor && !!lens && !formatAcceptsMount(S.sensor, lens.m);
    var ready = !!(pickedCam || S.sensor) && !formatBlocked;
    var rects = { ff: [54, 36], apsc: [36, 24], m43: [28, 21] };
    var chipShown = lens ? chip : (q ? "" : (chip || "sony-e"));
    var listHead = q ? "Risultati" : (lens ? (chip ? (sysLabel(chip) || chip) + " · compatibili" : "Fotocamere compatibili") : (sysLabel(chip || "sony-e") + " · consigliate"));
    var empty = list.length ? "" : (rejected
      ? '<p class="sl2-foot" data-empty="mount" data-fit="0">Nessuna fotocamera compatibile: attacco ' + esc(familyMountLabel(lens)) + ".</p>"
      : '<p class="sl2-foot" data-empty="none">Nessuna fotocamera trovata.</p>');
    return '<div class="sl2-bar"><button type="button" class="sl2-icon" data-act="back" aria-label="Indietro">' + icon(I.back) + "</button><h2>Fotocamera o sensore</h2>" +
      '<span class="sl2-cnt">2 / 3</span></div>' +
      '<div class="sl2-main" data-step="2"><div class="sl2-prog">' + stepBar(2, 3, true) + "</div>" +
      '<section class="donecard card">' + (lens ? lensThumb(lens) : '<span class="lth sil">' + icon(I.calc) + "</span>") +
      '<span class="t"><small>' + icon(I.check) + " Obiettivo</small><b>" + esc(title) + '</b></span><button type="button" class="ed" data-act="step2-cambia">Cambia</button></section>' +
      step2Recall(lens) +
      '<h3 class="sl2-q">Su quale macchina lo monti?</h3>' +
      '<div class="sl2-search wh"><span>' + icon(I.search) + '</span><input id="sl2-cam" autocomplete="off" placeholder="Cerca fotocamera (es. A6700)" value="' + esc(S.camQ) + '" aria-label="Cerca fotocamera"></div>' +
      mountChips(chipShown, "sc-mount") +
      '<p class="sl2-mini">Oppure solo il formato</p><div class="fmts">' +
      SENSORS.map(function (s) {
        var c = L.cropFactor(s.sw, s.sh);
        var r = rects[s.id];
        var on = kindId === s.id;
        return '<button type="button" class="fmt' + (on ? " on" : "") + '" data-act="sensor" data-id="' + s.id + '">' + (on ? '<span class="ok">' + icon(I.check) + "</span>" : "") +
          '<span class="rect" style="width:' + r[0] + "px;height:" + r[1] + 'px"></span><b>' + esc(s.name) + "</b><small>crop " + cropShort(c) + "</small></button>";
      }).join("") + "</div>" +
      '<p class="sl2-mini">' + esc(listHead) + '</p><div class="cams" data-cam-list="1">' +
      (formatBlocked ? '<p class="mount-hint" data-mount-hint="1">Obiettivo con attacco diverso</p>' : "") +
      (list.length ? list.map(function (c) {
        var on = S.pickBody === c.id;
        return '<button type="button" class="cam' + (on ? " on" : "") + '" data-act="scelta-pick" data-id="' + esc(c.id) + '"><span class="ico">' +
          (c.img ? '<img alt="" src="' + esc(c.img) + '">' : icon(I.cam)) + '</span><span class="t"><b>' + esc(c.n) + "</b><small>" + esc(sensorKind(camCrop(c))) + " · " + Math.round(c.mp || 0) + ' MP</small></span><span class="rad">' + (on ? icon(I.check) : "") + "</span></button>";
      }).join("") : empty) + "</div>" +
      '<div class="sl2-fab"><button type="button" class="cta" data-act="scelta-go"' + (ready ? "" : " disabled") + ">Vedi il risultato " + icon(I.fwd) + "</button></div></div>";
  }
  function scene() {
    var svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160" preserveAspectRatio="xMidYMid slice">' +
      '<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8EC9FF"/><stop offset="1" stop-color="#FFE9C9"/></linearGradient></defs>' +
      '<rect width="160" height="160" fill="url(#sk)"/><circle cx="124" cy="30" r="14" fill="#FFE27A"/>' +
      '<rect x="0" y="62" width="48" height="78" fill="#F2B8A2"/><rect x="48" y="40" width="40" height="100" fill="#F7D774"/><rect x="88" y="70" width="36" height="70" fill="#9ED8B8"/><rect x="124" y="52" width="36" height="88" fill="#C9B6F2"/>' +
      '<g fill="#FFFFFF" opacity=".85"><rect x="8" y="72" width="10" height="12"/><rect x="28" y="72" width="10" height="12"/><rect x="8" y="94" width="10" height="12"/><rect x="28" y="94" width="10" height="12"/><rect x="56" y="52" width="10" height="12"/><rect x="72" y="52" width="10" height="12"/><rect x="56" y="76" width="10" height="12"/><rect x="72" y="76" width="10" height="12"/><rect x="96" y="82" width="10" height="12"/><rect x="132" y="64" width="10" height="12"/><rect x="146" y="64" width="10" height="12"/><rect x="132" y="88" width="10" height="12"/></g>' +
      '<rect x="0" y="136" width="160" height="24" fill="#6C6F86"/><rect x="0" y="138" width="160" height="3" fill="#B9BCCF"/>' +
      '<g fill="#12142C"><circle cx="76" cy="116" r="5"/><rect x="71" y="121" width="10" height="20" rx="3"/><rect x="72" y="140" width="3" height="10"/><rect x="77" y="140" width="3" height="10"/></g>' +
      '<rect x="100" y="104" width="3" height="38" fill="#3E4266"/><circle cx="101.5" cy="102" r="5" fill="#FFD36B"/></svg>';
    return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }
  function cropFrame(n) {
    var inner = 100;
    if (n && n.crop && n.crop > 1) inner = Math.max(42, Math.min(96, 100 / n.crop));
    var img = 10000 / inner;
    var off = -((img - 100) / 2);
    var box = "left:" + ((100 - inner) / 2).toFixed(2) + "%;top:" + ((100 - inner) / 2).toFixed(2) + "%;width:" + inner.toFixed(2) + "%;height:" + inner.toFixed(2) + "%";
    var pic = "width:" + img.toFixed(2) + "%;height:" + img.toFixed(2) + "%;left:" + off.toFixed(2) + "%;top:" + off.toFixed(2) + "%";
    var tag = n && n.crop > 1.05 ? sensorKind(n.crop) : "FF";
    var src = scene();
    return '<div class="pv"><img alt="" src="' + src + '"><span class="apsc" style="' + box + '"><img alt="" src="' + src + '" style="' + pic + '"></span>' +
      '<span class="tag t1">FF</span>' + (n && n.crop > 1.05 ? '<span class="tag t2">' + esc(tag) + "</span>" : "") + "</div>";
  }
  function resultHead() {
    return '<div class="sl2-bar"><button type="button" class="sl2-icon" data-act="back" aria-label="Indietro">' + icon(I.back) + '</button><h2>Risultato</h2>' +
      '<button type="button" class="sl2-icon" data-act="share-result" aria-label="Condividi">' + icon(I.share) + "</button></div>" +
      '<div class="prog3"><div class="sl2-stepper"><i class="on"></i><i class="on"></i><i class="on"></i></div><span class="ok">' + icon(I.check) + "3 / 3</span></div>";
  }
  function olBadge(logoSrc) {
    return '<span class="ollogo">' + (logoSrc ? '<img alt="OpticalLimits" src="' + esc(logoSrc) + '">' : '<span class="olw">Optical<i>Limits</i></span>') + "</span>";
  }
  function ctaWishControl(kind, id, owned, wished) {
    if (owned) return '<span class="cta-state" data-cta-state="owned">' + icon(I.check) + "Nel corredo</span>";
    if (wished) return '<span class="cta-state" data-cta-state="wish">' + icon(I.heart) + "Già in wishlist</span>";
    return '<button type="button" class="cta on-card" data-act="cta-wish" data-kind="' + kind + '" data-id="' + esc(id) + '">' + icon(I.heart) + "Wishlist</button>";
  }
  function ctaRow(kind, item) {
    var id = kind === "lens" ? item.u : item.id;
    var owned = kind === "lens" ? hasRef(kit.owned, item) : bodyOwned(id);
    var wished = kind === "lens" ? hasRef(kit.wish, item) : bodyWished(id);
    var price = L.priceLabel(item.p);
    var name = kind === "lens" ? shortLens(item) : item.n;
    var thumb = kind === "lens" ? lensThumb(item) : (item.img ? '<span class="lth"><img alt="" src="' + esc(item.img) + '"></span>' : '<span class="lth ic">' + icon(I.cam) + "</span>");
    var rce = item.u && String(item.u).indexOf("/scheda-prodotto/") === 0
      ? '<a class="cta on-card" data-rce="1" href="' + esc(L.rceUrl(item.u)) + '" target="_blank" rel="noopener noreferrer">' + icon(I.ext) + "Cerca su RCE</a>"
      : "";
    return '<div class="ctr" data-cta-kind="' + kind + '" data-id="' + esc(id) + '">' + thumb +
      '<div class="nm"><button type="button" data-act="cta-open" data-kind="' + kind + '" data-id="' + esc(id) + '">' + esc(name) + "</button>" +
      (price ? '<p class="price">' + esc(price) + "</p>" : "") + "</div>" +
      '<div class="acts">' + ctaWishControl(kind, id, owned, wished) + rce + "</div></div>";
  }
  function ctaCard(lens, cam) {
    var rows = "";
    if (lens && lens.u) rows += ctaRow("lens", lens);
    if (cam) rows += ctaRow("body", cam);
    if (!rows) return "";
    return '<section class="sl2-cta" data-cta-card="1"><p class="eyebrow">Acquisto e wishlist</p>' + rows + "</section>";
  }
  function resultStep() {
    var lens = currentLens();
    var b = calcCam();
    var fmt = calcFormat();
    if (lens && (b || fmt) && !calcFits(lens)) {
      var whoBad = b ? b.n : fmt.name;
      return resultHead() + '<section class="sl2-result" data-step="3" data-fit="0" id="sl2-result">' + mtn() +
        '<p class="eyebrow">' + esc(whoBad) + "</p><h4>" + esc(shortLens(lens)) + "</h4>" +
        '<section class="card comp" data-fit="0"><span class="t"><small>' + esc(lens.m || "Attacco") + '</small><b>' + icon(I.x) + "Attacco diverso</b></span></section></section>";
    }
    var n = resultNumbers();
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
    var who = b ? b.n : (fmt ? fmt.name : "Full frame");
    var kind = b ? sensorKind(n.crop) : (fmt ? fmt.name : "Full frame");
    var eye = who + " · " + kind + " crop " + L.formatIt(n.crop, 3) + "×";
    var title = lens ? shortLens(lens) : focalRangeLabel(S.calc.f1, S.calc.f2, S.calc.a1);
    return resultHead() + '<section class="sl2-result" data-step="3" id="sl2-result">' + mtn() +
      '<p class="eyebrow">' + esc(eye) + "</p><h4>" + esc(title) + "</h4>" +
      '<div class="row"><div class="met"><div class="m"><b class="big">' + esc(focal) + '</b><span>focale equivalente</span></div>' +
      '<div class="m"><b>' + esc(L.formatF(n.a)) + '</b><span>sfocato equivalente</span></div></div>' + cropFrame(n) + "</div></section>" +
      (v ? '<section class="card sl2-ol" data-ol-card="1"><div class="ring" style="--p:' + Math.round(100 * Number(v.overall) / Number(v.overall_max || 100)) + '"><i>' + esc(v.overall) + "<small>/" + esc(v.overall_max) + "</small></i></div><div>" +
        '<div class="hd">' + olBadge(logoSrc) + '<span class="olt">Giudizio</span></div><div class="bars">' + bars + "</div></div>" +
        '<div class="more">' + (v.label ? '<span class="chip">' + icon(I.star) + esc(v.label) + "</span>" : "<span></span>") +
        '<button type="button" class="tapmore" data-act="sheet" data-sheet="ol">Approfondisci ' + icon(I.chev) + "</button></div></section>" : "") +
      ctaCard(lens, b) +
      '<div class="learn"><button type="button" class="lc" data-act="guide" data-guide="blur"><span class="h">' + icon(I.blur) + icon(I.chev) + "</span><b>Perché cambia lo sfocato?</b></button>" +
      '<button type="button" class="lc" data-act="guide" data-guide="crop"><span class="h">' + icon(I.frames) + icon(I.chev) + "</span><b>Cos'è il crop factor?</b></button></div>";
  }
  function activeFilterCount() {
    if (S.catalog === "bodies") return (S.bodyMount ? 1 : 0) + (S.bodyBrand ? 1 : 0) + (S.bodyFormat ? 1 : 0);
    return (S.olOnly ? 1 : 0) + (S.prime ? 1 : 0) + (S.genre ? 1 : 0) + (S.band ? 1 : 0) + (S.mountSys && S.mountSys !== sysKeyOfBody() ? 1 : 0);
  }
  function catalogSwitch() {
    var bodies = S.catalog === "bodies";
    return '<div class="catseg" role="tablist" data-catalog-switch="1">' +
      '<button type="button" role="tab" data-act="catalog" data-cat="lenses" aria-selected="' + (bodies ? "false" : "true") + '" class="' + (bodies ? "" : "on") + '">Obiettivi</button>' +
      '<button type="button" role="tab" data-act="catalog" data-cat="bodies" aria-selected="' + (bodies ? "true" : "false") + '" class="' + (bodies ? "on" : "") + '">Corpi</button></div>';
  }
  function esplora() {
    var b = body();
    var nFilt = activeFilterCount();
    var bodies = S.catalog === "bodies";
    var totalN = bodies ? cameras.length : lenses.length;
    var total = esc(L.formatInt(totalN));
    var noun = bodies ? "corpi" : "obiettivi";
    var who = b ? shortName(b) : "";
    var head = '<div class="sl2-hd"><h1>Esplora</h1>' +
      (b ? '<button type="button" class="bodytag" data-act="tab" data-tab="corredo">' + icon(I.cam) + esc(who) + "</button>" : '<button type="button" class="bodytag" data-act="sheet" data-sheet="body">Scegli il corpo</button>') +
      '<button type="button" class="sl2-icon badge" data-n="' + nFilt + '" data-act="sheet" data-sheet="filters" aria-label="Filtri">' + icon(I.sliders) + "</button></div>";
    var search = '<div class="sl2-search flat"><span>' + icon(I.search) + '</span><input id="sl2-find" autocomplete="off" placeholder="Cerca tra ' + total + " " + noun + '" value="' + esc(S.q) + '" aria-label="Cerca nel catalogo"><span class="ph">Cerca tra <b>' + total + "</b> " + noun + "</span></div>" + catalogSwitch();
    if (bodies) {
      var brows = filteredBodies();
      var activeId = b ? b.id : "";
      brows.sort(function (a, c) {
        var diff = bodyFormatDiag(bodyFormatId(c)) - bodyFormatDiag(bodyFormatId(a));
        if (diff) return diff;
        return (c.id === activeId ? 1 : 0) - (a.id === activeId ? 1 : 0);
      });
      var bshown = brows.slice(0, S.limit);
      var brands = bodyBrands();
      var formats = bodyFormatsShown();
      var chips = '<div class="sl2-chips" data-body-chips="1">' + brands.map(function (name) {
        var on = S.bodyBrand === name;
        return '<button type="button" class="chip' + (on ? " on" : "") + '" data-act="b-brand" data-brand="' + esc(name) + '">' + (on ? icon(I.check) : "") + esc(name) + "</button>";
      }).join("") + "</div>";
      var tiles = '<p class="sl2-mini" data-body-format-title="1">Esplora per formato</p><div class="sl2-genres" data-body-formats="1">' +
        formats.map(function (f) {
          return '<button type="button" class="g4' + (S.bodyFormat === f.id ? " on" : "") + '" data-act="b-format" data-fmt="' + f.id + '" data-fmt-count="' + f.n + '"><span class="ic">' + icon(I.cam) + "</span><b>" + esc(f.name) + "</b><small>" + f.n + "</small></button>";
        }).join("") + "</div>";
      var groups = { other: [] };
      bshown.forEach(function (c) {
        var id = bodyFormatId(c);
        if (!groups[id]) groups[id] = [];
        groups[id].push(c);
      });
      var list = formats.map(function (f) { return [f.id, f.name]; }).concat([["other", "Altri formati"]]).map(function (g) {
        if (!groups[g[0]] || !groups[g[0]].length) return "";
        return '<p class="sl2-mini" data-body-section="' + g[0] + '">' + esc(g[1]) + "</p>" + groups[g[0]].map(catalogBodyCard).join("");
      }).join("");
      return head + '<div class="sl2-main" data-catalog="bodies">' + search + chips + tiles +
        '<div id="sl2-list">' + list + "</div>" +
        (brows.length > bshown.length ? '<div class="more"><button type="button" class="tapmore" data-act="more">Vedi tutti i ' + brows.length + " " + icon(I.chev) + "</button></div>" : "") +
        '<p class="sl2-foot" data-count="' + brows.length + '">' + countIt(brows.length, "corpo", "corpi") + "</p></div>";
    }
    var counts = genreCounts();
    var rows = filtered();
    var shown = rows.slice(0, S.limit);
    var genres = [
      ["ritratto", "Ritratto", counts.ritratto, "fissi", I.user],
      ["street", "Street", counts.street, "fissi", I.city],
      ["viaggio", "Viaggio", counts.viaggio, "zoom", I.mount],
      ["tele", "Tele", counts.tele, "", I.tele]
    ];
    return head + '<div class="sl2-main" data-catalog="lenses">' + search +
      '<div class="sl2-chips"><button type="button" class="chip' + (effMountKey() ? " on" : "") + '" data-act="mount-toggle">' + (effMountKey() ? icon(I.check) : "") + esc(mountName()) + '</button>' +
      '<button type="button" class="chip' + (S.olOnly ? " on" : "") + '" data-act="ol-toggle"><span class="ol">OL</span> Con giudizio</button>' +
      '<button type="button" class="chip' + (S.prime === "fissi" ? " on" : "") + '" data-act="prime" data-prime="fissi">Fissi</button>' +
      '<button type="button" class="chip' + (S.prime === "zoom" ? " on" : "") + '" data-act="prime" data-prime="zoom">Zoom</button></div>' +
      '<p class="sl2-mini">Esplora per genere' + (who ? " · su " + esc(who) : "") + "</p>" +
      '<div class="sl2-genres">' + genres.map(function (g) {
        var sub = g[3] ? g[2] + " " + g[3] : String(g[2]);
        return '<button type="button" class="g4' + (S.genre === g[0] ? " on" : "") + '" data-act="genre" data-genre="' + g[0] + '"><span class="ic">' + icon(g[4]) + "</span><b>" + g[1] + "</b><small>" + sub + "</small></button>";
      }).join("") + "</div>" +
      (S.genre ? '<p class="sl2-mini">' + esc(S.genre) + (who ? " · resa su " + esc(who) : "") + "</p>" : '<p class="sl2-mini">' + (S.olOnly ? "Con giudizio" : "I migliori per OpticalLimits") + (who ? " · resa su " + esc(who) : "") + "</p>") +
      '<div id="sl2-list">' + shown.map(function (lens) { return rowHtml(lens, "esplora"); }).join("") + "</div>" +
      (rows.length > shown.length ? '<div class="more"><button type="button" class="tapmore" data-act="more">Vedi tutti i ' + rows.length + " " + icon(I.chev) + "</button></div>" : "") +
      '<p class="sl2-foot" data-count="' + rows.length + '">' + countIt(rows.length, "obiettivo", "obiettivi") + "</p></div>";
  }
  function mountName() {
    var label = sysLabel(effMountKey());
    if (!label) return "Attacco";
    return String(label).replace(/^Attacco\s+/i, "");
  }
  function shortName(b) {
    if (!b || !b.n) return "";
    return b.n.replace(/^(Sony|Canon|Nikon|Fujifilm|Panasonic|Leica|Pentax|OM System|Hasselblad|Sigma)\s+/i, "");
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
  function miniCov(rangesList, gaps, newIdx, dark) {
    return '<div class="cv ' + (dark ? "dk" : "") + '"><div class="cv-tr">' + covGaps(gaps) +
      rangesList.map(function (r, i) { return covMark(r, "cv-m" + (i === newIdx ? " new" : "")); }).join("") + '</div><div class="cv-ts">' + covTicks() + "</div></div>";
  }
  function coverageBlock() {
    var source = ownedLenses();
    if (!source.length) {
      return '<section class="card covw" data-coverage="1" data-coverage-empty="1"><div class="h"><b>Copertura focale</b></div>' +
        '<p class="sl2-note">Aggiungi un obiettivo per vedere la copertura</p></section>';
    }
    var owned = ranges(source);
    var wish = ranges(wishLenses());
    var fill = L.wishFillsGaps(owned, wish);
    var note = "";
    if (fill.gaps.length && fill.open.length === 0) note = '<div class="ok2">' + icon(I.check) + (fill.gaps.length === 1 ? "La wishlist colma il buco" : "La wishlist colma i " + fill.gaps.length + " buchi") + "</div>";
    var hasWish = wish.length > 0;
    var chip = fill.open.length ? '<span class="bdx warn">' + countIt(fill.open.length, "buco", "buchi") + "</span>" : "";
    return '<section class="card covw" data-coverage="1"><div class="h"><b>Copertura focale</b>' + chip +
      (hasWish ? '<small>Mostra wishlist</small><button type="button" class="sw3' + (kit.showWish ? "" : " off") + '" data-act="wishbar" aria-pressed="' + (kit.showWish ? "true" : "false") + '" aria-label="Mostra wishlist"></button>' : "") + "</div>" +
      '<div class="cv2"><div class="ln"><i>Ho</i><div class="cv-tr">' + covGaps(fill.gaps) + owned.map(function (r) { return covMark(r, "cv-m"); }).join("") + "</div></div>" +
      (hasWish && kit.showWish ? '<div class="ln"><i>Wish</i><div class="cv-tr wl">' + wish.map(function (r) { return covMark(r, "wm"); }).join("") + "</div></div>" : "") +
      '<div class="ln"><i></i><div class="cv-ts">' + covTicks() + "</div></div></div>" + note + "</section>";
  }
  function corredoHead() {
    return '<div class="sl2-hd"><h1>Il mio corredo</h1>' +
      '<button type="button" class="sl2-icon" data-act="open-exif" aria-label="EXIF">' + icon(I.spark) + "</button>" +
      '<button type="button" class="sl2-icon" data-act="sheet" data-sheet="backup" aria-label="Backup">' + icon(I.backup) + "</button></div>";
  }
  function segControl(view, owned, wish) {
    return '<div class="segw"><button type="button" data-act="view" data-view="owned" class="' + (view === "owned" ? "on" : "") + '">' + icon(I.check) + "Possiedo <i>" + owned + '</i></button>' +
      '<button type="button" data-act="view" data-view="wish" class="' + (view === "wish" ? "on" : "") + '">' + icon(I.heart) + "Wishlist <i>" + wish + "</i></button></div>";
  }
  function dock() {
    var raw = S.fromEsplora;
    if (!raw) return "";
    var name = "";
    if (String(raw).indexOf("body:") === 0) {
      var id = String(raw).slice(5);
      if (bodyOwned(id) || bodyWished(id)) return "";
      var cam = knownBody(id);
      if (!cam) return "";
      name = cam.n;
    } else {
      var lens = ownGet(lensByU, raw);
      if (!lens || hasRef(kit.owned, lens) || hasRef(kit.wish, lens)) return "";
      name = shortLens(lens);
    }
    return '<div class="pick2" data-dock="1"><div class="h">' + icon(I.compass) + "Da Esplora: <b>" + esc(name) + '</b></div>' +
      '<div class="bb"><button type="button" data-act="dock-own">' + icon(I.check) + "Ce l'ho già</button>" +
      '<button type="button" class="on" data-act="dock-wish">' + icon(I.heart) + "Metti in Wishlist</button></div></div>";
  }
  function bodyCard(b) {
    return '<div class="bodyw" data-active-body="1"><div class="r1"><span class="av">' + icon(I.cam) + '</span><span class="t"><b>' + esc(b.n) + "</b><small>Corpo attivo · " + esc(sensorKind(crop())) + " " + L.formatIt(crop(), 3) + '×</small></span><button type="button" class="chg" data-act="sheet" data-sheet="body">Cambia</button></div>' +
      '<div class="bp3"><span class="bp on">' + icon(I.check) + "<span>" + esc(shortName(b)) + '</span></span><button type="button" class="bp" data-act="sheet" data-sheet="swap">' + icon(I.swap) + "<span>Simula</span></button>" +
      '<button type="button" class="bp" data-act="sheet" data-sheet="bag">' + icon(I.backpack) + "<span>Borsa</span></button></div>" +
      '<button type="button" class="today" data-act="sheet" data-sheet="bag">' + icon(I.backpack) + "<span>Cosa porto oggi?</span></button>" +
      '<button type="button" class="drop" data-act="body-delete">' + icon(I.x) + "Elimina</button></div>";
  }
  function gapSourceLenses() {
    var list = ownedLenses().slice();
    var seen = {};
    list.forEach(function (lens) { if (lens.u) seen[lens.u] = 1; });
    var prof = profile();
    if (!prof) return list;
    prof.rows.forEach(function (r) {
      if (!r.matchU || seen[r.matchU]) return;
      var lens = ownGet(lensByU, r.matchU);
      if (!lens) return;
      seen[lens.u] = 1;
      list.push(lens);
    });
    return list;
  }
  function ownedGroups() {
    var owned = ownedLenses();
    var kits = kit.kits && kit.kits.length > 1 ? kit.kits : null;
    if (!kits) return owned.map(function (lens) { return rowHtml(lens, "owned"); }).join("");
    return kits.map(function (k) {
      var rows = owned.filter(function (lens) {
        var ref = kit.owned.filter(function (r) {
          return (lens.u && r.u === lens.u) || (lens.id && r.id === lens.id);
        })[0];
        return ref && (ref.kitId === k.id || (!ref.kitId && k.id === kit.activeKitId));
      });
      if (!rows.length) return "";
      var cam = knownBody(k.bodyId);
      var active = k.id === kit.activeKitId;
      return '<p class="sl2-mini" data-kit="' + esc(k.id) + '">' + (active ? "Corpo attivo · " : "Altro kit · ") + esc(cam ? cam.n : (sysLabel(k.sys) || "Attacco")) + "</p>" +
        rows.map(function (lens) { return rowHtml(lens, "owned"); }).join("");
    }).join("");
  }
  function corredo() {
    if (S.sub === "analisi") return analisiPage();
    if (S.sub === "bagok") return bagReadyPage();
    if (S.sub === "saved") S.sub = null;
    var owned = ownedLenses();
    var wish = wishLenses();
    var rows = ownedBodyRows();
    var wishRows = wishBodyRows();
    var view = S.sub === "wish" ? "wish" : "owned";
    var b = body();
    var prof = profile();
    var ownN = owned.length + rows.length;
    var wishN = wish.length + wishRows.length;
    var empty = !rows.length && !wishRows.length && !owned.length && !wish.length;
    var banner = kit.example ? '<div class="sl2-banner" data-example="1"><span>Esempio, non è il tuo corredo</span><button type="button" class="cta ghost slim" data-act="reset">Azzera</button></div>' : "";
    if (S.notice) banner += '<div class="sl2-banner ok" data-confirm="1"><span>' + esc(S.notice) + "</span></div>";
    if (empty) {
      return corredoHead() + '<div class="sl2-main" data-empty="1">' + banner +
        '<section class="card sl2-empty"><div class="sl2-ico">' + icon(I.cam) + "</div>" +
        "<h2>Il tuo corredo parte da qui</h2><p>Due tocchi: scegli il corpo, poi aggiungi un obiettivo.</p>" +
        '<button type="button" class="cta" data-act="sheet" data-sheet="body">Scegli la fotocamera</button>' +
        '<button type="button" class="cta ghost" style="margin-top:8px" data-act="example">Prova con un esempio</button></section></div>';
    }
    var d = dock();
    if (view === "wish") {
      var who = b ? shortName(b) : "";
      var wishFoot = wishN === 0 ? '<p class="sl2-foot">Niente in questa lista.</p>' : "";
      return corredoHead() + '<div class="sl2-main' + (d ? " hasdock" : "") + '">' + banner + segControl(view, ownN, wishN) +
        '<p class="sl2-mini">' + countIt(wishN, "desiderio", "desideri") + (who ? " · resa su " + esc(who) : "") + "</p>" +
        wishRows.map(bodyWishCard).join("") +
        (wish.length ? wish.map(wishCard).join("") : "") + wishFoot +
        '<p class="priv"><span>' + icon(I.lock) + "Wishlist salvata solo sul telefono</span></p>" + d + "</div>";
    }
    return corredoHead() + '<div class="sl2-main' + (d ? " hasdock" : "") + '">' + banner + segControl(view, ownN, wishN) +
      (b ? bodyCard(b) : '<button type="button" class="cta" style="margin-top:12px" data-act="sheet" data-sheet="body">Scegli la fotocamera</button>') +
      bodiesSection(rows) +
      coverageBlock() +
      '<div class="lrow"><p class="sl2-mini">' + (prof ? countIt(owned.length, "obiettivo", "obiettivi") + " · % degli scatti dal tuo EXIF" : countIt(owned.length, "obiettivo posseduto", "obiettivi posseduti") + (b ? " · equivalente su " + esc(shortName(b)) : "")) + "</p>" +
      '<button type="button" class="tapmore" data-act="sheet" data-sheet="add">' + icon(I.plus) + "Aggiungi</button></div>" +
      (owned.length ? '<div class="ownl">' + ownedGroups() + "</div>" : '<p class="sl2-foot">Niente in questa lista.</p>') +
      (owned.length ? '<button type="button" class="tip" data-act="analisi"><span class="ic">' + icon(I.spark) + '</span><span class="t"><b>Analisi e suggerimenti</b><small>Genere per genere, con i buchi da colmare</small></span><span class="tapmore">Vedi ' + icon(I.chev) + "</span></button>" : "") +
      exifCard(prof) + d + "</div>";
  }
  function bodyRow(c) {
    var mark = bodyActive(c.id) ? '<span class="bdx" data-active-mark="1">attivo</span>' : "";
    var trail = bodyOwned(c.id)
      ? '<span class="add in">' + icon(I.check) + "</span>"
      : '<span class="add">' + icon(I.plus) + "</span>";
    var thumb = c.img ? '<span class="lth"><img alt="" src="' + esc(c.img) + '"></span>' : '<span class="lth ic">' + icon(I.cam) + "</span>";
    return '<button type="button" class="sl2-row bodyrow" data-body-row="' + esc(c.id) + '" data-act="body-open" data-id="' + esc(c.id) + '">' +
      thumb + '<span class="tx"><b>' + esc(c.n) + '</b><span class="meta"><span class="mount">' + esc(c.b || "") + "</span>" + mark + "</span></span>" + trail + "</button>";
  }
  function bodiesSection(rows) {
    return '<section class="bodies" data-bodies="1"><div class="bhd" data-bodies-head="1"><b>Corpi</b><i data-bodies-count="' + rows.length + '">' + rows.length + '</i>' +
      '<button type="button" data-act="bodies-add">Aggiungi</button></div>' +
      (rows.length ? rows.map(bodyRow).join("") : '<p class="sl2-foot">Nessun corpo nel corredo.</p>') + "</section>";
  }
  function bodyWishCard(c) {
    var price = L.priceLabel(c.p);
    var kind = bodyFormatLabel(c, "short");
    var mount = String(sysLabel(camSys(c)) || "").replace(/^Attacco\s+/i, "");
    var thumb = c.img ? '<span class="lth"><img alt="" src="' + esc(c.img) + '"></span>' : '<span class="lth ic">' + icon(I.cam) + "</span>";
    var rce = (c.u && String(c.u).indexOf("/scheda-prodotto/") === 0)
      ? '<a class="s" data-rce="1" href="' + esc(L.rceUrl(c.u)) + '" target="_blank" rel="noopener noreferrer">' + icon(I.ext) + "Cerca su RCE</a>"
      : "";
    return '<article class="wc bodywcard" data-body-wish="' + esc(c.id) + '"><div class="r1">' + thumb +
      '<span class="t"><b>' + esc(c.n) + '</b><span class="meta"><span class="wp">' + icon(I.heart) + "Wishlist</span><span>" + esc([mount, kind].filter(Boolean).join(" · ")) + "</span></span></span></div>" +
      (price ? '<p class="rceprice" data-rce-price="1">' + esc(price) + "</p>" : "") +
      '<div class="bb">' + rce + '<button type="button" class="p" data-act="bought-body" data-id="' + esc(c.id) + '">' + icon(I.check) + "L'ho comprato</button></div></article>";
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
    var tgt = loadExtra().targets[lens.u];
    var targetRow = FEATURES.priceTargets
      ? '<div class="tg" data-price-target="1"><small>Target usato</small><span class="tv"><input class="tgin" inputmode="numeric" data-target="' + esc(lens.u) + '" placeholder="Imposta" aria-label="Target usato in euro" value="' + (tgt ? esc(String(tgt)) : "") + '"><b>€</b></span>' + (price ? "<small>" + esc(price) + "</small>" : "<small></small>") + "</div>"
      : (price ? '<p class="rceprice" data-rce-price="1">' + esc(price) + "</p>" : "");
    return '<article class="wc" data-wish="1"><div class="r1">' + lensThumb(lens) + '<span class="t"><b>' + esc(shortLens(lens)) + '</b><span class="meta"><span class="wp">' + icon(I.heart) + 'Wishlist</span>' + olPill(v) + '</span></span><span class="eq"><b>' + esc(parts.eq) + "</b><span>" + esc(parts.ap) + "</span></span></div>" +
      '<div class="r2">' + gapBadge(lens) + (lens.m ? '<span class="bdx acc">' + esc(lens.m) + "</span>" : "") + "</div>" +
      targetRow +
      '<div class="bb"><a class="s" data-rce="1" href="' + esc(L.rceUrl(lens.u)) + '" target="_blank" rel="noopener noreferrer">' + icon(I.ext) + 'Cerca su RCE</a>' +
      '<button type="button" class="p" data-act="bought" data-u="' + esc(lens.u) + '">' + icon(I.check) + "L'ho comprato</button></div></article>";
  }
  function exifCard(prof) {
    if (!prof) {
      return '<p class="sl2-mini">Gamification · il tuo profilo</p><section class="inv" data-exif="entry"><div class="r1"><span class="av">' + icon(I.user) + '</span><span><b>Che fotografo sei?</b><span class="mp">' + icon(I.lock) + "100% locale · solo EXIF</span></span></div>" +
        "<p>Scopri quali lenti usi davvero copiando un prompt al tuo agente AI.</p>" +
        '<button type="button" class="cta" data-act="sheet" data-sheet="exif">Inizia · 3 passi ' + icon(I.chev) + "</button></section>";
    }
    return '<p class="sl2-mini">Gamification · il tuo profilo</p><section class="prof" data-exif="ready">' + mtn() +
      '<div class="r1"><span class="av">' + icon(I.user) + '</span><span><small>Che fotografo sei</small><b>' + esc(prof.title) + "</b></span></div>" +
      '<div class="k"><span>' + esc(L.formatInt(prof.shots)) + " scatti</span>" +
      (prof.preferred ? "<span>" + esc(prof.preferred) + "</span>" : "") +
      (prof.aperture ? "<span>" + esc(prof.aperture) + "</span>" : "") + "</div>" +
      '<div class="acts2"><button type="button" class="open" data-act="sheet" data-sheet="profile">Apri dettagli ' + icon(I.chev) + '</button>' +
      '<button type="button" class="upd" data-act="sheet" data-sheet="exif">' + icon(I.up) + "Aggiorna JSON</button></div></section>";
  }

  function altBodies() {
    var b = body();
    if (!b) return [];
    var sys = camSys(b);
    var cur = sensorKind(camCrop(b));
    var same = cameras.filter(function (c) { return c.id !== b.id && camSys(c) === sys && c.img; });
    var diff = same.filter(function (c) { return sensorKind(camCrop(c)) !== cur; });
    var alike = same.filter(function (c) { return sensorKind(camCrop(c)) === cur; });
    var other = cameras.filter(function (c) { return c.id !== b.id && camSys(c) && camSys(c) !== sys && c.img && (c.b === b.b || sensorKind(camCrop(c)) !== cur); });
    return diff.slice(0, 2).concat(alike.slice(0, 1)).concat(other.slice(0, 1));
  }
  function simBody() {
    return knownBody(S.simId) || altBodies()[0] || null;
  }
  function compatCount(c) {
    var allow = L.mountsFor(c.id, mountdb);
    var list = ownedLenses();
    if (!allow) return { n: list.length, of: list.length };
    return { n: list.filter(function (l) { return allow.indexOf(l.m) >= 0; }).length, of: list.length };
  }
  function nativeLabel(lens) {
    return String(lens.m || "").replace(/^(Sony|Canon|Nikon|Fujifilm|Panasonic)\s+/i, "") || "attacco";
  }
  function stopsLabel(from, to) {
    var s = 2 * Math.log(from / to) / Math.LN2;
    if (Math.abs(s) < 0.05) return "";
    return (s > 0 ? "+" : "−") + L.formatIt(Math.abs(s), 1) + " stop";
  }
  function useOf(mid) {
    var t = [[20, "Paesaggio ampio", "paesaggi ampi"], [30, "Paesaggio e interni", "paesaggi e interni"], [45, "Street", "street e reportage"], [70, "Reportage", "reportage"], [100, "Ritratto", "ritratti"], [160, "Ritratto stretto", "ritratti stretti"], [1e9, "Tele e sport", "tele e sport"]];
    for (var i = 0; i < t.length; i++) if (mid <= t[i][0]) return { tab: t[i][1], txt: t[i][2] };
    return t[t.length - 1] && { tab: "Tele", txt: "tele" };
  }
  function olLine(v) {
    if (!v) return "";
    return "OL " + v.overall + "/" + v.overall_max;
  }

  function detailSheet() {
    var lens = ownGet(lensByU, S.detailU) || null;
    if (!lens && S.detailU && S.detailU.indexOf("m-") === 0) lens = resolve({ id: S.detailU });
    if (!lens) return '<div class="sl2-pbody"><p>Obiettivo non trovato.</p></div>';
    var own = hasRef(kit.owned, lens);
    return own ? ownedDetail(lens) : schedaLens(lens);
  }
  function twoBodies(lens) {
    var b = body();
    var alt = simBody();
    var c1 = crop();
    var l1 = b ? "Su " + shortName(b) : (S.sensor ? "Su " + S.sensor.name : "Su full frame");
    var c2, l2, cam2;
    if (alt) { c2 = camCrop(alt); l2 = "Su " + shortName(alt); cam2 = alt; }
    else { c2 = c1 > 1.2 ? 1 : 1.5; l2 = c2 === 1 ? "Su full frame" : "Su APS-C 1,5×"; cam2 = null; }
    function col(cls, label, cam, c) {
      if (cam && !lensFits(lens, cam)) {
        return '<div class="' + cls + '" data-fit="0"><small>' + esc(label) + "</small><b>Attacco diverso</b><span>n.d.</span></div>";
      }
      var p = eqWith(lens, c);
      return '<div class="' + cls + '"><small>' + esc(label) + "</small><b>" + esc(p.eq) + "</b><span>sfocato " + esc(p.ap) + "</span></div>";
    }
    return '<div class="two">' + col("a", l1, b, c1) + col("b", l2, cam2, c2) + "</div>";
  }
  function quoteBlock(v, link) {
    if (!v || !v.quote) return "";
    var a = hostOk(v.review_url) ? '<a href="' + esc(v.review_url) + '" target="_blank" rel="noopener noreferrer">Apri la recensione</a>' : "";
    return '<div class="qt"><p>« ' + esc(v.quote) + ' »</p>' + (link ? "<small>Fonte: OpticalLimits" + (a ? " · " + a : "") + "</small>" : "") + "</div>";
  }
  function olRow(v, u) {
    if (!v) return "";
    return '<button type="button" class="olr" data-act="ol-open" data-u="' + esc(u || "") + '">' + olBadge(olLogo()) + '<span class="s">' + esc(v.overall) + "<small>/" + esc(v.overall_max) + "</small></span>" +
      (v.label ? '<span class="badge">' + esc(v.label) + "</span>" : "") + '<span class="go">' + icon(I.chev) + "</span></button>";
  }
  function sheetHead(thumb, title, sub, subAttr) {
    return '<div class="shh">' + thumb + '<span class="tt"><b id="sl2-sheet-title">' + esc(title) + "</b><small" + (subAttr || "") + ">" + esc(sub) + '</small></span><button type="button" class="close" data-act="close-x" aria-label="Chiudi">' + icon(I.x) + "</button></div>";
  }
  function ownedDetail(lens) {
    var v = verdict(lens);
    var key = lens.u || lens.id;
    return sheetHead(lensThumb(lens), shortLens(lens), (lens.m || lens.b || "") + " · nel corredo") + twoBodies(lens) +
      olRow(v, lens.u) + quoteBlock(v, true) +
      '<div class="sl2-sbar"><button type="button" class="cta" data-act="sheet" data-sheet="swap">' + icon(I.swap) + 'Simula su un altro corpo</button>' +
      '<div class="row2"><button type="button" data-act="bag-add" data-key="' + esc(key) + '">' + icon(I.backpack) + 'In borsa oggi</button>' +
      '<button type="button" data-act="remove-owned" data-u="' + esc(lens.u || "") + '" data-id="' + esc(lens.id || "") + '">' + icon(I.x) + "Rimuovi</button></div></div>";
  }
  function bodiesCount(lens) {
    var key = sysOfLens(lens);
    if (!key) return 0;
    return cameras.filter(function (c) { return camSys(c) === key; }).length;
  }
  function schedaLens(lens) {
    var v = verdict(lens);
    var dup = null;
    var parts = eqParts(lens);
    ownedLenses().forEach(function (o) {
      if (dup) return;
      var po = eqParts(o);
      var near = Math.abs(Math.log((po.mid || 1) / (parts.mid || 1))) < 0.2;
      if (near) dup = o;
    });
    var sub = (Math.abs(Number(lens.f2) - Number(lens.f1)) >= 1 ? "Zoom" : "Fisso") + (lens.p ? " · " + String(lens.p).replace(/\s+/g, " ") : "");
    var b = body();
    var alt = simBody();
    var chips = [b, alt].filter(Boolean).map(function (c) {
      var allow = L.mountsFor(c.id, mountdb);
      var ok = !allow || allow.indexOf(lens.m) >= 0;
      return '<span class="' + (ok ? "ok" : "no") + '">' + icon(ok ? I.check : I.x) + esc(shortName(c)) + "</span>";
    }).join("");
    var subs = v ? [["Ottica", v.optical], ["Costruzione", v.build], ["Qualità/prezzo", v.price_performance]].filter(function (r) { return r[1] != null; }) : [];
    var cmpTitle = lens.m ? "Attacco " + lens.m.replace(/^(Sony|Canon|Nikon|Fujifilm|Panasonic)\s+/i, "") : "";
    var n = bodiesCount(lens);
    return sheetHead('<span class="lth ic">' + icon(I.lens) + "</span>", lens.n, sub) + twoBodies(lens) +
      olRow(v, lens.u) +
      (subs.length ? '<div class="sub3">' + subs.map(function (r) { return "<span><b>" + esc(String(r[1]).replace(".", ",")) + "</b>" + r[0] + "</span>"; }).join("") + "</div>" : "") +
      (lens.m ? '<div class="cmp"><div class="h"><span class="bp">' + brandMark(lens.b, 13) + "</span><b>" + esc(cmpTitle) + "</b>" + (n ? "<small>" + countIt(n, "corpo", "corpi") + " nel catalogo</small>" : "") + "</div>" + (chips ? '<div class="bodies">' + chips + "</div>" : "") + "</div>" : "") +
      (dup ? '<div class="dup" data-dup="1"><span class="ic">' + icon(I.info) + "</span><span>Nel corredo hai già un " + esc(eqParts(dup).eq.replace(/ mm$/, "") ) + " mm:<br><b>" + esc(shortLens(dup)) + "</b>, " + (Number(dup.a1) < Number(lens.a1) - 0.05 ? "più luminoso" : (Number(dup.a1) > Number(lens.a1) + 0.05 ? "meno luminoso" : "con la stessa luminosità")) + "</span></div>" : "") +
      '<div class="sl2-sbar"><button type="button" class="cta" data-act="add-owned" data-u="' + esc(lens.u || "") + '" data-id="' + esc(lens.id || "") + '">' + icon(I.plus) + "Aggiungi al corredo</button>" +
      '<div class="row2"><button type="button" data-act="add-wish" data-u="' + esc(lens.u || "") + '">' + icon(I.heart) + "Wishlist</button>" +
      '<button type="button" data-act="sheet" data-sheet="swap">' + icon(I.swap) + "Simula</button></div></div>";
  }
  function olSheet() {
    var lens = S.olU ? ownGet(lensByU, S.olU) : currentLens();
    var v = verdict(lens);
    if (!v) return sheetHead(olBadge(olLogo()), "Giudizio", "Nessun giudizio per questo obiettivo") + '<div class="sl2-pbody"><p>Niente stima al posto del dato: se non c\'è una recensione, non c\'è un voto.</p></div>';
    var link = hostOk(v.review_url) ? '<a class="cta ghost" href="' + esc(v.review_url) + '" target="_blank" rel="noopener noreferrer">Leggi la recensione completa ' + icon(I.ext) + "</a>" : "";
    var rows = [["Qualità ottica", v.optical], ["Costruzione", v.build], ["Prezzo / prestazioni", v.price_performance]].filter(function (r) { return r[1] != null; });
    var onCalc = S.tab === "calcola" && S.step === 3 && !S.olU;
    var camNow = onCalc ? calcCam() : body();
    var fmtNow = onCalc ? calcFormat() : S.sensor;
    var who = camNow ? "Sulla tua " + shortName(camNow) : (fmtNow ? "Su " + fmtNow.name : "Su full frame");
    var p = onCalc ? eqPartsCalc(lens) : eqParts(lens);
    var use = useOf(p.mid);
    return sheetHead(olBadge(olLogo()), "Giudizio", lens.n) +
      '<div class="score"><span class="n">' + esc(v.overall) + "<small>/" + esc(v.overall_max) + '</small></span><span class="r">' + (v.label ? '<span class="badge">' + icon(I.star) + esc(v.label) + "</span>" : "") + "<p>Punteggio complessivo OpticalLimits</p></span></div>" +
      '<div class="bd">' + rows.map(function (r) {
        return '<div class="row">' + r[0] + "<b>" + esc(String(r[1]).replace(".", ",")) + " <small>/10</small></b>" + '<span class="tr"><i style="width:' + Math.max(4, Math.min(100, Number(r[1]) * 10)) + '%"></i></span></div>';
      }).join("") + "</div>" +
      (v.quote ? '<div class="quote"><p>« ' + esc(v.quote) + ' »</p><p class="it">Citazione dalla recensione di OpticalLimits, in inglese.</p></div>' : "") +
      '<div class="foryou"><span class="ico">' + icon(I.target) + "</span><span><b>" + esc(who) + "</b><small>Si comporta come un " + esc(p.eq) + " " + esc(p.ap) + ": ideale per " + esc(use.txt) + ".</small></span></div>" +
      '<div class="sl2-sbar">' + link + '<div class="hint">Scorri verso il basso per chiudere</div></div>';
  }
  function bodySheet() {
    var q = L.normalizeName(S.camQ);
    var list = cameras.filter(function (c) {
      return !q || L.normalizeName(c.n + " " + c.b).indexOf(q) >= 0;
    }).slice(0, 12);
    return sheetHead('<span class="lth ic">' + icon(I.cam) + "</span>", "Scegli la fotocamera", "Tra " + cameras.length + " corpi del catalogo") +
      '<div class="sl2-search"><span>' + icon(I.search) + '</span><input id="sl2-bodyq" autocomplete="off" placeholder="Cerca tra ' + cameras.length + ' corpi" value="' + esc(S.camQ) + '" aria-label="Cerca fotocamera"></div>' +
      '<div class="bodylist">' + list.map(function (c) {
        return '<button type="button" class="sl2-row" data-act="body" data-id="' + esc(c.id) + '"><span class="lth">' + (c.img ? '<img alt="" src="' + esc(c.img) + '">' : icon(I.cam)) + '</span><span class="tx"><b>' + esc(c.n) + "</b><span class=\"meta\"><span class=\"mount\">" + esc(sensorKind(camCrop(c))) + " · " + Math.round(c.mp || 0) + " MP</span></span></span></button>";
      }).join("") + '</div><button type="button" class="cta ghost" data-act="body-clear">Azzera corpo</button>';
  }
  function addCandidates() {
    var q = L.normalizeName(S.q);
    var key = S.addMount || sysKeyOfBody() || "sony-e";
    var s = sysOf(key);
    var allow = s && s.m && s.m.length ? s.m : null;
    var list = lenses.filter(function (lens) {
      if (allow && allow.indexOf(lens.m) < 0) return false;
      if (q) return L.normalizeName(lens.n).indexOf(q) >= 0;
      return true;
    });
    var scored = list.map(function (l, i) {
      var v = verdict(l);
      return [l, v ? Number(v.overall) / Number(v.overall_max || 100) : -1, i];
    });
    scored.sort(function (a, b) { return b[1] - a[1] || a[2] - b[2]; });
    return { key: key, list: scored.map(function (x) { return x[0]; }).slice(0, q ? 8 : 4) };
  }
  function addSheet() {
    var b = body();
    var cand = addCandidates();
    var owned = ownedLenses();
    var last = S.lastAdded;
    var lastLens = last ? resolve(last) : null;
    var rng = ranges(owned);
    var lastIdx = -1;
    if (lastLens) lastIdx = owned.indexOf(owned.filter(function (o) { return (lastLens.u && o.u === lastLens.u) || (lastLens.id && o.id === lastLens.id); })[0]);
    var gaps = L.coverageGaps(rng);
    var cards = cand.list.map(function (lens) {
      var parts = eqParts(lens);
      var v = verdict(lens);
      var on = hasRef(kit.owned, lens);
      return '<button type="button" class="sc' + (on ? " on" : "") + '" data-act="quick-add" data-u="' + esc(lens.u) + '">' + lensThumb(lens) + '<span class="t"><b>' + esc(shortLens(lens)) + '</b><span class="meta">' + esc(nativeSpec(lens)) + " · eq. " + esc(parts.eq) + olPill(v) + '</span></span><span class="add">' + icon(on ? I.check : I.plus) + "</span></button>";
    }).join("");
    return bar("Aggiungi obiettivi", "close", '<span class="sl2-cnt">2 / 2</span>') +
      '<div class="sl2-main"><div class="sl2-prog">' + stepBar(2, 2, true) + "</div>" +
      '<section class="bdone card"><span class="ck">' + icon(I.check) + '</span><span class="t"><small>Corpo</small>' + (b ? esc(b.n) + " · " + esc(sensorKind(crop())) + " " + L.formatIt(crop(), 2) + "×" : "Nessun corpo scelto") + '</span><button type="button" class="ed" data-act="sheet" data-sheet="body">' + (b ? "Cambia" : "Scegli") + "</button></section>" +
      '<div class="sl2-search wh"><span>' + icon(I.search) + '</span><input id="sl2-add" autocomplete="off" placeholder="Cerca obiettivo (es. 16-55)" value="' + esc(S.q) + '" aria-label="Cerca obiettivo da aggiungere"></div>' +
      mountChips(cand.key, "add-mount") +
      '<p class="sl2-mini">Dal catalogo · ' + esc(sysLabel(cand.key)) + '</p><div class="sug">' + (cards || '<p class="sl2-foot">Nessun obiettivo trovato.</p>') + "</div>" +
      '<div class="man"><span class="ic">' + icon(I.edit) + '</span><span class="t"><b>Inserisci a mano</b><small>Fuori catalogo</small></span>' +
      '<span class="fx"><input id="sl2-mm" inputmode="decimal" placeholder="mm" aria-label="Millimetri"><input id="sl2-f" inputmode="decimal" placeholder="f/" aria-label="Diaframma"></span>' +
      '<button type="button" class="okb" data-act="add-manual" aria-label="Aggiungi mm e f/">' + icon(I.plus) + "</button></div>" +
      (lastLens ? '<div class="snack" data-snack="1"><div class="h"><span class="ok">' + icon(I.check) + "</span>Aggiunta al corredo" + '<button type="button" class="u" data-act="undo-add">Annulla</button></div>' + miniCov(rng, gaps, lastIdx, true) + "</div>" : "") +
      '<div class="sl2-fab"><button type="button" class="cta" data-act="sheet-close">Fatto · ' + countIt(owned.length, "obiettivo", "obiettivi") + " " + icon(I.fwd) + "</button></div></div>";
  }
  function simSheet() {
    var q = L.normalizeName(S.camQ);
    var b = body();
    var sim = simBody();
    var chips = q ? cameras.filter(function (c) { return L.normalizeName(c.n + " " + c.b).indexOf(q) >= 0; }).slice(0, 6) : altBodies();
    if (sim && !q && chips.indexOf(sim) < 0) chips = [sim].concat(chips);
    var list = ownedLenses();
    var cNow = crop();
    var cSim = sim ? camCrop(sim) : cNow;
    var allow = sim ? L.mountsFor(sim.id, mountdb) : null;
    var bad = 0;
    var rows = list.map(function (lens) {
      var ok = !allow || allow.indexOf(lens.m) >= 0;
      if (!ok) bad += 1;
      var old = lensFits(lens) ? eqWith(lens, cNow) : null;
      var nw = ok ? eqWith(lens, cSim) : null;
      var st = ok ? stopsLabel(cNow, cSim) : "";
      var oldHtml = old ? esc(old.eq) + " " + esc(old.ap) : "n.d.";
      var newHtml = nw ? esc(nw.eq) + " " + esc(nw.ap) : "n.d.";
      return '<div class="dc' + (ok ? "" : " bad") + '"><div><div class="h"><b>' + esc(shortLens(lens)) + "</b>" +
        (ok ? '<span class="bdx ok">' + icon(I.check) + "Nativo " + esc(nativeLabel(lens)) + "</span>" : '<span class="bdx no">' + icon(I.x) + "Attacco diverso</span>") +
        '</div><div class="v"><span class="old">' + oldHtml + "</span>" + icon(I.fwd) + '<span class="new">' + newHtml + "</span>" + (st ? '<span class="bdx acc">' + icon(I.blur) + st + "</span>" : "") + "</div></div></div>";
    }).join("");
    var wider = cSim < cNow - 0.02;
    var narrower = cSim > cNow + 0.02;
    var sum = !sim ? "Scegli un corpo" : (wider ? "Più sfocato e campo più largo" : (narrower ? "Meno sfocato e campo più stretto" : "Stessa resa dello sfocato e dell'inquadratura"));
    var sumSub = bad ? countIt(bad, "tua lente non si monta", "tue lenti non si montano") + " senza adattatore" : "Stesse lenti, nessun adattatore";
    return bar("E se cambio corpo?", "close") +
      '<div class="sl2-main"><div class="swc"><div class="bt from"><small>Ora</small><b>' + esc(b ? b.n : "Nessun corpo") + "</b><span>" + esc(sensorKind(cNow)) + " · " + L.formatIt(cNow, 2) + '×</span></div><span class="ar">' + icon(I.fwd) + "</span>" +
      '<div class="bt to"><small>Simulazione</small><b>' + esc(sim ? sim.n : "Scegli un corpo") + "</b><span>" + (sim ? esc(sensorKind(cSim)) + " · " + L.formatIt(cSim, 2) + "×" : "") + "</span></div></div>" +
      '<div class="sl2-search wh slim"><span>' + icon(I.search) + '</span><input id="sl2-simq" autocomplete="off" placeholder="Cerca un altro corpo" value="' + esc(S.camQ) + '" aria-label="Cerca corpo da simulare"></div>' +
      '<div class="alts">' + chips.map(function (c) {
        var cc = compatCount(c);
        var okAll = cc.n === cc.of;
        return '<button type="button" class="chip' + (sim && sim.id === c.id ? " on" : "") + '" data-act="sim-pick" data-id="' + esc(c.id) + '">' + esc(shortName(c)) + ' <i class="' + (okAll ? "" : "no") + '">' + cc.n + "/" + cc.of + "</i></button>";
      }).join("") + "</div>" +
      '<div class="sum"><span class="ic">' + icon(I.blur) + "</span><span><b>" + esc(sum) + "</b><span>" + esc(sumSub) + "</span></span></div>" +
      '<p class="sl2-mini">Il tuo corredo ricalcolato</p><div class="dl">' + (rows || '<p class="sl2-foot">Aggiungi un obiettivo per simulare il cambio.</p>') + "</div>" +
      (bad && sim ? '<div class="xe"><span class="bdx no">' + icon(I.x) + "Attacco diverso</span><span>Su " + esc(shortName(sim)) + " (attacco " + esc(mountName2(sim)) + ") " + (bad === 1 ? "una tua lente non si monta" : "le tue lenti non si montano") + "</span></div>" : "") +
      '<div class="sl2-fab"><button type="button" class="cta" data-act="sim-apply"' + (sim ? "" : " disabled") + ">Rendi " + esc(sim ? shortName(sim) : "il corpo") + " il corpo attivo</button></div></div>";
  }
  function mountName2(c) {
    var s = sysOf(camSys(c));
    return s ? String(s.l).replace(/^(Sony|Canon|Nikon|Fujifilm|Panasonic)\s+/i, "") : "diverso";
  }
  var BAG_SCN = [
    { id: "ritstreet", t: "Ritratto e Street", f: [40, 120] },
    { id: "paesaggio", t: "Paesaggio", f: [20, 35] },
    { id: "viaggio", t: "Viaggio", f: [28, 85] }
  ];
  function bagAuto(id) {
    var scn = BAG_SCN.filter(function (s) { return s.id === id; })[0] || BAG_SCN[0];
    var owned = ownedLenses();
    var picked = [];
    scn.f.forEach(function (target) {
      var best = null;
      var score = 1e9;
      owned.forEach(function (lens) {
        if (!lensFits(lens)) return;
        var key = lens.u || lens.id;
        if (picked.indexOf(key) >= 0) return;
        var mid = eqParts(lens).mid;
        var d = Math.abs(Math.log(mid / target));
        if (d < score) { score = d; best = key; }
      });
      if (best) picked.push(best);
    });
    return picked;
  }
  function bagSheet() {
    var owned = ownedLenses();
    var b = body();
    var sel = S.bagSel.filter(function (k) { return owned.some(function (l) { return (l.u || l.id) === k; }); });
    var A = owned.filter(function (l) { return (l.u || l.id) === sel[0]; })[0];
    var B = owned.filter(function (l) { return (l.u || l.id) === sel[1]; })[0];
    var chosen = sel.map(function (k) { return owned.filter(function (l) { return (l.u || l.id) === k; })[0]; }).filter(Boolean);
    var fitting = chosen.filter(lensFits);
    var blocked = chosen.length > fitting.length;
    var rng = ranges(fitting);
    var gaps = L.coverageGaps(rng);
    function cell(lens, fn, empty) { return lens ? fn(lens) : '<span class="na">' + (empty || "-") + "</span>"; }
    var table = '<div class="vs card"><div class="hh"><small>' + esc(b ? "Su " + shortName(b) : "Su full frame") + '</small><span class="col"><i>A</i>' + (A ? esc(bagLabel(A)) : "-") + '</span><span class="col b"><i>B</i>' + (B ? esc(bagLabel(B)) : "-") + "</span></div>" +
      '<div class="r">Focale eq.' + cell(A, function (l) { return "<b>" + esc(eqParts(l).eq) + "</b>"; }) + cell(B, function (l) { return "<b>" + esc(eqParts(l).eq) + "</b>"; }) + "</div>" +
      '<div class="r">Sfocato eq.' + cell(A, function (l) { return "<b>" + esc(eqParts(l).ap) + "</b>"; }) + cell(B, function (l) { return "<b>" + esc(eqParts(l).ap) + "</b>"; }) + "</div>" +
      '<div class="r">OpticalLimits' + cell(A, function (l) { return verdict(l) ? "<span>" + olPill(verdict(l)) + "</span>" : '<span class="na">-</span>'; }) + cell(B, function (l) { return verdict(l) ? "<span>" + olPill(verdict(l)) + "</span>" : '<span class="na">-</span>'; }) + "</div>" +
      '<div class="r">Uso ideale' + cell(A, function (l) { return '<b class="sm">' + esc(useOf(eqParts(l).mid).tab) + "</b>"; }) + cell(B, function (l) { return '<b class="sm">' + esc(useOf(eqParts(l).mid).tab) + "</b>"; }) + "</div></div>";
    return bar("Cosa porto oggi?", "close", '<button type="button" class="sl2-icon" data-act="bag-share" aria-label="Condividi la borsa">' + icon(I.share) + "</button>") +
      '<div class="sl2-main"><div class="sl2-chips outs">' + BAG_SCN.map(function (s) {
        var on = S.bagScn === s.id;
        return '<button type="button" class="chip' + (on ? " on" : "") + '" data-act="bag-scn" data-scn="' + s.id + '">' + (on ? icon(I.check) : "") + esc(s.t) + "</button>";
      }).join("") + "</div>" +
      '<p class="sl2-mini">Scegli 1 o più obiettivi · confronta fino a 2</p><div class="pick">' + (owned.length ? owned.map(function (lens) {
        var key = lens.u || lens.id;
        var i = sel.indexOf(key);
        var parts = eqParts(lens);
        return '<button type="button" class="pk' + (i >= 0 ? " on" : "") + '" data-act="bag" data-key="' + esc(key) + '"><span class="bx">' + (i >= 0 ? icon(I.check) : "") + "</span><b>" + esc(shortLens(lens)) + "</b>" +
          (i === 0 || i === 1 ? '<span class="ab' + (i === 1 ? " b" : "") + '">' + (i === 0 ? "A" : "B") + "</span>" : (i >= 0 ? '<span class="eq">in borsa</span>' : '<span class="eq">' + esc(parts.eq) + "</span>")) + "</button>";
      }).join("") : '<p class="sl2-foot">Aggiungi obiettivi al corredo per preparare la borsa.</p>') + "</div>" +
      table +
      '<section class="card bag"><div class="h">' + icon(I.backpack) + "Borsa del giorno<span>" + countIt(fitting.length, "lente", "lenti") + "</span></div>" + miniCov(rng, [], -1, false) +
      '<p class="bgn">' + (fitting.length ? (gaps.length ? "Buchi: " + gaps.map(function (g) { return esc(g.label); }).join(", ") : "Nessun buco nella copertura") : "Scegli almeno un obiettivo") + "</p>" +
      (blocked ? '<p class="bgn" data-bag-note="1">La copertura conta solo gli obiettivi che montano su questo corpo.</p>' : "") + "</section>" +
      '<div class="sl2-fab"><button type="button" class="cta" data-act="bag-go"' + (chosen.length && !blocked ? "" : " disabled") + ">" + (blocked ? "Togli gli obiettivi con attacco diverso" : "Pronto, si parte " + icon(I.fwd)) + "</button></div></div>";
  }
  function bagReadyPage() {
    var owned = ownedLenses();
    var sel = S.bagSel.filter(function (k) { return owned.some(function (l) { return (l.u || l.id) === k; }); });
    var chosen = sel.map(function (k) { return owned.filter(function (l) { return (l.u || l.id) === k; })[0]; }).filter(Boolean);
    var b = body();
    var fitting = chosen.filter(lensFits);
    var blocked = chosen.length > fitting.length;
    var rng = ranges(fitting);
    var gaps = L.coverageGaps(rng.length ? rng : [[40, 40]]);
    if (!fitting.length) gaps = [];
    var lines = chosen.map(function (lens) {
      var fit = lensFits(lens);
      var parts = eqParts(lens);
      var use = useOf(parts.mid).tab;
      return '<article class="card bagline" data-bag-line="1"><b>' + esc(shortLens(lens)) + "</b><span>" +
        esc(parts.eq) + " · " + esc(parts.ap) + "</span><small>" +
        (fit ? esc(use) : '<span class="badge" data-bag-badge="1">Attacco diverso</span>') + "</small></article>";
    }).join("");
    return bar("Si parte", "back") +
      '<div class="sl2-main" data-bag-ready="1"><section class="lvl">' + mtn() +
      '<div class="top"><span class="av">' + icon(I.backpack) + '</span><span class="t"><small>' + esc(b ? "Su " + b.n : "Sul formato scelto") + '</small><b>Borsa pronta</b></span></div></section>' +
      lines +
      '<section class="card bag"><div class="h">' + icon(I.backpack) + "Copertura<span>" + countIt(fitting.length, "lente", "lenti") + "</span></div>" +
      miniCov(rng, gaps, -1, false) +
      '<p class="bgn">' + (fitting.length ? (gaps.length ? "Buchi: " + gaps.map(function (g) { return esc(g.label); }).join(", ") : "Nessun buco nella copertura") : "Nessuna lente in borsa") + "</p>" +
      (blocked ? '<p class="bgn" data-bag-note="1">La copertura conta solo gli obiettivi che montano su questo corpo.</p>' : "") + "</section>" +
      '<div class="sl2-actions"><button type="button" class="cta ghost" data-act="bag-home">Torna al corredo</button>' +
      '<button type="button" class="cta" data-act="bag-recap">Condividi ' + icon(I.share) + "</button></div></div>";
  }
  function genreCover() {
    var rng = ranges(ownedLenses());
    var items = [
      { id: "wide", t: "Grandangolo", ic: I.wide, has: function (r) { return r[0] <= 36 && r[1] > 16; } },
      { id: "street", t: "Street", ic: I.city, has: function (r) { return r[0] < 50 && r[1] >= 28; } },
      { id: "ritratto", t: "Ritratto", ic: I.user, has: function (r) { return r[0] < 150 && r[1] >= 70; } },
      { id: "tele", t: "Tele", ic: I.tele, has: function (r) { return r[1] >= 135 && r[0] < 320; } }
    ];
    var p = profile();
    items.forEach(function (g) {
      g.n = rng.filter(g.has).length;
      g.use = 0;
      if (p) p.rows.forEach(function (r) {
        var mid = r.eq1;
        var hit = g.has([mid, mid]);
        if (hit) g.use += r.count;
      });
      g.score = g.use || g.n;
    });
    var best = items.filter(function (g) { return g.n > 0; }).sort(function (a, b) { return b.score - a.score; })[0] || null;
    items.forEach(function (g) { g.state = g.n === 0 ? "off" : (best && best.id === g.id ? "star" : "ok"); });
    return { items: items, covered: items.filter(function (g) { return g.n > 0; }).length, best: best };
  }
  function analisiPage() {
    var gc = genreCover();
    var owned = ownedLenses();
    var rng = ranges(gapSourceLenses());
    var gaps = L.coverageGaps(rng);
    var gap = gaps[0] || null;
    var skip = kit.owned.map(function (r) { return r.u; }).concat(kit.wish.map(function (r) { return r.u; }));
    var fillers = gap ? L.gapFillers(gap, lenses, crop(), mounts(), skip) : [];
    fillers.sort(function (a, b) {
      var va = verdict(a);
      var vb = verdict(b);
      return (vb ? Number(vb.overall) / Number(vb.overall_max || 100) : -1) - (va ? Number(va.overall) / Number(va.overall_max || 100) : -1);
    });
    fillers = fillers.slice(0, 3);
    var simU = S.simLens && fillers.some(function (f) { return f.u === S.simLens; }) ? S.simLens : null;
    var simLens = simU ? ownGet(lensByU, simU) : null;
    var simRng = simLens ? rng.concat(ranges([simLens])) : rng;
    var title = gc.best ? { wide: "Grandangolista", street: "Fotografo di strada", ritratto: "Ritrattista", tele: "Fotografo del tele" }[gc.best.id] : "Corredo da costruire";
    var pct = Math.round(100 * gc.covered / 4);
    return bar("Analisi del corredo", "back") +
      '<div class="sl2-main" data-analisi="1"><section class="lvl">' + mtn() + '<div class="top"><span class="av">' + icon(I.trophy) + '</span><span class="t"><small>Profilo corredo</small><b>' + esc(title) + '</b></span><span class="cnt">' + gc.covered + "/4 generi</span></div><div class=\"pb\"><i style=\"width:" + pct + '%"></i></div></section>' +
      '<p class="sl2-mini">Copertura per genere</p><div class="gen">' + gc.items.map(function (g) {
        var bd = g.state === "off" ? '<span class="bdx no">Scoperto</span>' : (g.state === "star" ? '<span class="bdx acc">' + icon(I.star) + "Punto forte</span>" : '<span class="bdx ok">' + icon(I.check) + "Coperto</span>");
        return '<div class="gc ' + g.state + '" data-genre-card="' + g.id + '"><span class="ic">' + icon(g.ic) + '</span><span><b>' + g.t + "</b>" + bd + "</span></div>";
      }).join("") + "</div>" +
      (gap ? '<p class="sl2-mini">Colma il buco · ' + esc(gap.label.toLowerCase()) + '</p><section class="card fill"><div class="pv2"><small><span>' + (simLens ? "Anteprima con " + esc(shortLens(simLens)) : "Anteprima sulla tua copertura") + "</span>" + (simLens ? "<b>1 buco in meno</b>" : "") + "</small>" + miniCov(simRng, simLens ? gaps.filter(function (g) { return !L.rangeCoversGap(eqParts(simLens).range, g); }) : gaps, simLens ? simRng.length - 1 : -1, false) + "</div>" +
        (fillers.length ? fillers.map(function (f) {
          var on = simU === f.u;
          return '<div class="sg">' + lensThumb(f) + '<span class="t"><b>' + esc(f.n) + '</b><span class="meta">eq. ' + esc(eqParts(f).eq) + " " + esc(eqParts(f).ap) + olPill(verdict(f)) + '</span></span><button type="button" class="sim' + (on ? " on" : "") + '" data-act="sim-lens" data-u="' + esc(f.u) + '">' + (on ? icon(I.check) + "Simulato" : "Simula") + "</button></div>";
        }).join("") : '<p class="sl2-foot">Nessun obiettivo del catalogo per questo attacco.</p>') + "</section>" :
        '<section class="card fill"><div class="ok2">' + icon(I.check) + "Nessun buco nella copertura: grandangolo e tele sono presenti.</div></section>") +
      '<div class="sec2"><button type="button" data-act="analisi-share">' + icon(I.share) + 'Condividi card</button><button type="button" data-act="sheet" data-sheet="backup">' + icon(I.down) + "Esporta backup</button></div>" +
      (S.copied && S.copiedFor === "analisi" ? '<p class="sl2-foot" data-share="1">' + esc(S.copied) + "</p>" : "") +
      '<div class="off2">' + icon(I.lock) + "Tutto sul telefono · nessun account</div></div>";
  }
  function bandCards() {
    return BANDS.map(function (bd) {
      return '<button type="button" class="' + (S.band === bd.id ? "on" : "") + '" data-act="band" data-band="' + bd.id + '"><b>' + bd.t + "</b><i>" + bd.s + "</i></button>";
    }).join("");
  }
  function lensFiltersDirty() {
    if (S.prime || S.band || S.olOnly || S.genre || S.mountSys) return true;
    return !!(S.mountOn && sysKeyOfBody());
  }
  function bodyFiltersDirty() {
    return !!(S.bodyMount || S.bodyBrand || S.bodyFormat);
  }
  function bodyFormatById(id) {
    for (var i = 0; i < BODY_FORMATS.length; i++) if (BODY_FORMATS[i].id === id) return BODY_FORMATS[i];
    return null;
  }
  function bodyFormatId(c) {
    return c && bodyFormatById(c.fmt) ? c.fmt : "other";
  }
  function bodyFormatDiag(id) {
    var f = bodyFormatById(id);
    return f ? Math.hypot(f.sw, f.sh) : 0;
  }
  function bodyBrands() {
    var seen = Object.create(null);
    cameras.forEach(function (c) { if (c.b) seen[c.b] = 1; });
    return Object.keys(seen).sort(function (a, b) { return a < b ? -1 : (a > b ? 1 : 0); });
  }
  function bodyFormatCounts() {
    var counts = Object.create(null);
    cameras.forEach(function (c) {
      if (S.bodyBrand && c.b !== S.bodyBrand) return;
      var id = bodyFormatId(c);
      counts[id] = (counts[id] || 0) + 1;
    });
    return counts;
  }
  function bodyFormatsShown() {
    var counts = bodyFormatCounts();
    return BODY_FORMATS.filter(function (f) { return counts[f.id]; }).sort(function (a, b) {
      return Math.hypot(b.sw, b.sh) - Math.hypot(a.sw, a.sh);
    }).map(function (f) { return { id: f.id, name: f.name, n: counts[f.id] }; });
  }
  function filteredBodies() {
    var q = L.normalizeName(S.q);
    return cameras.filter(function (c) {
      if (S.bodyMount && camSys(c) !== S.bodyMount) return false;
      if (S.bodyBrand && c.b !== S.bodyBrand) return false;
      if (S.bodyFormat && bodyFormatId(c) !== S.bodyFormat) return false;
      if (q && L.normalizeName((c.n || "") + " " + (c.b || "")).indexOf(q) < 0) return false;
      return true;
    });
  }
  function bodyFormatLabel(c, field) {
    var fmt = c && bodyFormatById(c.fmt);
    if (fmt) return fmt[field] || fmt.name;
    return sensorKind(camCrop(c));
  }
  function catalogBodyCard(c) {
    var kind = bodyFormatLabel(c, "short");
    var mp = c.mp ? String(c.mp).replace(".", ",") + " MP" : "";
    var owned = bodyOwned(c.id);
    var wished = bodyWished(c.id);
    var active = bodyActive(c.id);
    var thumb = c.img ? '<span class="lth"><img alt="" src="' + esc(c.img) + '"></span>' : '<span class="lth ic">' + icon(I.cam) + "</span>";
    var eq = '<span class="sl2-eq"><b>' + esc(mp || kind) + "</b><span>" + esc(mp ? kind : (c.b || "")) + "</span></span>";
    var trail = owned
      ? '<span class="add in" data-body-action="owned">' + icon(I.check) + "</span>"
      : (wished ? '<span class="add wi" data-body-action="wish">' + icon(I.heart) + "</span>" : '<span class="add" data-body-action="open">' + icon(I.plus) + "</span>");
    var mark = active ? '<span class="bdx" data-active-mark="1">attivo</span>' : "";
    return '<button type="button" class="sl2-row bodycard" data-body-card="' + esc(c.id) + '" data-act="body-open" data-id="' + esc(c.id) + '">' +
      thumb + '<span class="tx"><b>' + esc(c.n) + '</b><span class="meta"><span class="mount">' + esc(c.b || "") + '</span><span class="sl2-badge soft">' + esc(kind) + "</span>" + mark + "</span></span>" +
      eq + trail + "</button>";
  }
  function bodyInfoSheet() {
    var c = knownBody(S.bodyInfo);
    if (!c) return "";
    var active = bodyActive(c.id);
    var owned = bodyOwned(c.id);
    var wished = bodyWished(c.id);
    var kind = bodyFormatLabel(c, "name");
    var mount = String(sysLabel(camSys(c)) || "").replace(/^Attacco\s+/i, "");
    var mp = c.mp ? String(c.mp).replace(".", ",") : "";
    var sub = [c.b, kind, mount].filter(Boolean).join(" · ");
    var thumb = c.img ? '<span class="lth"><img alt="" src="' + esc(c.img) + '"></span>' : '<span class="lth ic">' + icon(I.cam) + "</span>";
    var specs = '<div class="sub3">' +
      (mp ? "<span><b>" + esc(mp) + "</b>MP</span>" : "") +
      "<span><b>" + esc(kind) + "</b>formato</span>" +
      (mount ? "<span><b>" + esc(mount) + "</b>attacco</span>" : "") + "</div>";
    var cmp = '<div class="cmp"><div class="h"><span class="bp">' + brandMark(c.b, 13) + "</span><b>" + esc(c.b || "Corpo") + "</b>" +
      (mount ? "<small>" + esc(mount) + "</small>" : "") + "</div></div>";
    var fit = compatCount(c);
    var compat = '<p class="sl2-note" data-body-compat="1">Obiettivi tuoi compatibili: ' + fit.n + " su " + fit.of + " · Obiettivi in catalogo con questo attacco: " + catalogOnMount(c) + "</p>";
    var buy = "";
    if (c.u && String(c.u).indexOf("/scheda-prodotto/") === 0) {
      var label = L.priceLabel(c.p);
      buy = '<a class="buy" data-rce="1" data-buy="1" href="' + esc(L.rceUrl(c.u)) + '" target="_blank" rel="noopener noreferrer">' + icon(I.ext) +
        "<span><b>Cerca su RCE</b>" + (label ? "<small>" + esc(label) + "</small>" : "") + "</span></a>";
    }
    var useBtn = '<button type="button" class="cta" data-act="body-use" data-id="' + esc(c.id) + '"' + (active ? " disabled" : "") + ">" + (active ? "Corpo attivo" : "Imposta come corpo") + "</button>";
    var simBtn = '<button type="button" data-act="body-simula" data-id="' + esc(c.id) + '">' + icon(I.swap) + "Simula</button>";
    var actions;
    if (owned) {
      actions = useBtn + '<div class="row2">' + simBtn + '<button type="button" data-act="body-remove" data-id="' + esc(c.id) + '">' + icon(I.x) + "Rimuovi</button></div>";
    } else if (wished) {
      actions = '<button type="button" class="cta" data-act="bought-body" data-id="' + esc(c.id) + '">' + icon(I.check) + "L'ho comprato</button>" +
        '<div class="row2"><button type="button" data-act="body-unwish" data-id="' + esc(c.id) + '">Rimuovi dalla wishlist</button>' + simBtn + "</div>" + useBtn;
    } else {
      actions = '<button type="button" class="cta" data-act="body-add" data-id="' + esc(c.id) + '">' + icon(I.check) + "Aggiungi al corredo</button>" +
        '<div class="row2"><button type="button" data-act="body-wish" data-id="' + esc(c.id) + '">' + icon(I.heart) + "Wishlist</button>" + simBtn + "</div>" + useBtn;
    }
    return sheetHead(thumb, c.n, sub) + specs + cmp + compat + '<div class="sl2-sbar">' + actions + buy + "</div>";
  }
  function filterBar(n, one, many, dirty) {
    var noun = n === 1 ? one : many;
    return '<div class="sl2-sbar sbar2"><button type="button" class="cta ghost" data-act="filters-reset"' + (dirty ? "" : " disabled") + '>Azzera</button><button type="button" class="cta" data-act="sheet-close" data-live-count="' + n + '">Mostra ' + L.formatInt(n) + " " + noun + "</button></div>";
  }
  function bodyFilterSheet() {
    var n = filteredBodies().length;
    var brands = Object.create(null);
    cameras.forEach(function (c) { if (c.b) brands[c.b] = (brands[c.b] || 0) + 1; });
    var brandKeys = Object.keys(brands).sort(function (a, b) { return brands[b] - brands[a] || (a < b ? -1 : 1); }).slice(0, 8);
    if (S.bodyBrand && brandKeys.indexOf(S.bodyBrand) < 0) brandKeys.unshift(S.bodyBrand);
    var mg = MOUNT_CHIPS.map(function (k) {
      var on = S.bodyMount === k;
      var cnt = cameras.filter(function (c) { return camSys(c) === k; }).length;
      return '<button type="button" class="' + (on ? "on" : "") + '" data-act="b-mount" data-sys="' + esc(k) + '">' + (on ? icon(I.check) : "") + esc(sysLabel(k) || k) + " <i>" + cnt + "</i></button>";
    }).join("");
    var bg = brandKeys.map(function (name) {
      var on = S.bodyBrand === name;
      return '<button type="button" class="' + (on ? "on" : "") + '" data-act="b-brand" data-brand="' + esc(name) + '">' + (on ? icon(I.check) : "") + esc(name) + " <i>" + brands[name] + "</i></button>";
    }).join("");
    var fg = bodyFormatsShown().map(function (f) {
      var on = S.bodyFormat === f.id;
      return '<button type="button" class="' + (on ? "on" : "") + '" data-act="b-format" data-fmt="' + f.id + '">' + (on ? icon(I.check) : "") + esc(f.name) + "</button>";
    }).join("");
    return '<div class="shh fh" data-body-filters="1"><span class="tt"><b>Filtri corpi</b><small>Attacco, marca e formato</small></span><button type="button" class="close" data-act="close-x" aria-label="Chiudi">' + icon(I.x) + "</button></div>" +
      '<span class="slab">Attacco</span><div class="mg">' + mg + "</div>" +
      '<span class="slab">Marca</span><div class="mg">' + bg + "</div>" +
      '<span class="slab">Formato sensore</span><div class="segt fmts">' + fg + "</div>" +
      filterBar(n, "corpo", "corpi", bodyFiltersDirty());
  }
  function filterSheet() {
    if (S.catalog === "bodies") return bodyFilterSheet();
    var n = filtered().length;
    var b = body();
    var eff = effMountKey();
    var allow = allowList();
    var inMount = lenses.filter(function (l) { return !allow || allow.indexOf(l.m) >= 0; });
    var olIn = inMount.filter(function (l) { return verdict(l); }).length;
    var olAll = Object.keys(verdicts).length;
    var mg = MOUNT_CHIPS.map(function (k) {
      var s = sysOf(k);
      var cnt = s ? lenses.filter(function (l) { return s.m.indexOf(l.m) >= 0; }).length : 0;
      var on = eff === k;
      return '<button type="button" class="' + (on ? "on" : "") + '" data-act="fsys" data-sys="' + esc(k) + '">' + (on ? icon(I.check) : "") + esc(sysLabel(k) || k) + " <i>" + cnt + "</i></button>";
    }).join("");
    return '<div class="shh fh"><span class="tt"><b>Filtri</b><small>' + esc(b ? "Resa calcolata su " + b.n : "Resa calcolata su full frame") + '</small></span><button type="button" class="close" data-act="close-x" aria-label="Chiudi">' + icon(I.x) + "</button></div>" +
      '<span class="slab">Attacco</span><div class="mg">' + mg + "</div>" +
      '<span class="slab">Tipo</span><div class="segt"><button type="button" class="' + (S.prime === "fissi" ? "on" : "") + '" data-act="prime" data-prime="fissi">' + (S.prime === "fissi" ? icon(I.check) : "") + 'Fisso</button><button type="button" class="' + (S.prime === "zoom" ? "on" : "") + '" data-act="prime" data-prime="zoom">' + (S.prime === "zoom" ? icon(I.check) : "") + "Zoom</button></div>" +
      '<span class="slab">Fascia focale · equivalente</span><div class="fb">' + bandCards() + "</div>" +
      '<button type="button" class="tg2" data-act="ol-toggle" aria-pressed="' + (S.olOnly ? "true" : "false") + '">' + olBadge(olLogo()) + '<span class="t"><b>Solo con giudizio OpticalLimits</b><small>' + olIn + " su " + inMount.length + " " + esc(eff ? sysLabel(eff) : "in catalogo") + " · " + olAll + ' in tutto</small></span><span class="sw2' + (S.olOnly ? "" : " off") + '"></span></button>' +
      filterBar(n, "obiettivo", "obiettivi", lensFiltersDirty());
  }
  function exifSheet() {
    if (S.sub === "match" && S.exifDraft) return matchSheet();
    var prof = profile();
    var helpBtn = '<button type="button" class="sl2-icon" data-act="exif-info" aria-label="Cosa legge il file?" aria-expanded="' + (S.exifInfo ? "true" : "false") + '">' + icon(I.help) + "</button>";
    return bar("Che fotografo sei?", "close", helpBtn) +
      '<div class="sl2-main" data-exif-flow="1"><div class="ebn"><span class="sh">' + icon(I.shield) + '</span><span><b>Nessuna foto caricata</b><small>Solo conteggi EXIF, letti sul telefono</small></span></div>' +
      '<div class="stp"><div class="h"><span class="n">1</span><b>Copia il prompt</b><small>per il tuo agente AI</small></div>' +
      '<pre id="sl2-prompt" tabindex="0">' + esc(L.EXIF_PROMPT) + '</pre><button type="button" class="cta" data-act="copy-prompt">' + icon(I.copy) + (S.copied === "1" ? "Prompt copiato" : "Copia prompt") + "</button>" +
      (S.copied === "1" ? '<span class="sr" data-copied="1">Prompt copiato.</span>' : "") + "</div>" +
      '<div class="stp"><div class="h"><span class="n">2</span><b>Importa il file</b><small>resta sul telefono</small></div>' +
      '<div class="drop"><label class="cta" for="sl2-exif-file">' + icon(I.up) + 'Importa file JSON EXIF</label><input id="sl2-exif-file" class="vh" type="file" accept="application/json,.json"><small>sensorlens-exif.json · nessun invio a server</small></div></div>' +
      (S.exifErrors.length ? '<div class="sl2-warn" data-exif-error="1">' + S.exifErrors.map(esc).join("<br>") + "</div>" : "") +
      (prof ? '<button type="button" class="stp stbtn" data-act="sheet" data-sheet="profile"><div class="h"><span class="n">3</span><b>Scopri il tuo profilo</b><small>' + icon(I.chev) + "</small></div></button>"
        : '<div class="stp off"><div class="h"><span class="n">3</span><b>Scopri il tuo profilo</b><small>dopo l\'import</small></div></div>') +
      '<div class="what"><button type="button" class="tapmore" data-act="exif-info" aria-expanded="' + (S.exifInfo ? "true" : "false") + '">' + icon(I.info) + "Cosa legge il file? " + icon(I.chev) + "</button></div>" +
      (S.exifInfo ? '<div class="infon" data-exif-info="1"><b>Legge</b><p>Modello dell\'obiettivo, focale, diaframma e quante foto per ogni obiettivo.</p><b>Non legge</b><p>Immagini, posizione GPS, date, nomi dei file o altre persone.</p></div>' : "") +
      "</div>";
  }
  function matchSheet() {
    var done = 0;
    var pending = S.exifDraft.lenses.map(function (lens, i) {
      if (lens.matchU || lens.ignored) {
        done += 1;
        var name = lens.matchU && lensByU[lens.matchU] ? lensByU[lens.matchU].n : "Ignorato";
        return '<div class="card mrow"><b>' + esc(lens.lensModel) + "</b><small>" + icon(I.check) + esc(name) + " · passo " + esc(lens.step || 0) + "</small></div>";
      }
      var opts = (lens.candidates || []).map(function (u) {
        var lens2 = lensByU[u];
        return lens2 ? '<option value="' + esc(u) + '">' + esc(lens2.n) + "</option>" : "";
      }).join("");
      return '<div class="card mrow" data-unmatched="1"><b>' + esc(lens.lensModel) + "</b>" +
        '<select data-i="' + i + '" data-act="manual-match" aria-label="Abbina a mano"><option value="">Scegli a mano</option>' + opts + "</select>" +
        '<button type="button" class="cta ghost slim" data-act="ignore" data-i="' + i + '">Ignora</button></div>';
    }).join("");
    var ready = S.exifDraft.lenses.every(function (l) { return l.matchU || l.ignored; });
    return bar("Abbina gli obiettivi", "close") + '<div class="sl2-main"><p class="sl2-note">Quattro passi: nome, focale e diaframma, intervallo, somiglianza. Se non basta, scegli tu o ignora.</p>' + pending +
      '<div class="sl2-fab">' + (ready ? '<button type="button" class="cta" data-act="exif-save">Vedi il profilo ' + icon(I.fwd) + "</button>" : '<button type="button" class="cta" disabled>' + done + " di " + S.exifDraft.lenses.length + " abbinati</button>") + "</div></div>";
  }
  function profileSheet() {
    var prof = profile();
    var shareBtn = '<button type="button" class="sl2-icon" data-act="share-profile" aria-label="Condividi card">' + icon(I.share) + "</button>";
    if (!prof) return bar("Il tuo profilo", "close") + '<div class="sl2-main"><p>Nessun profilo.</p></div>';
    var impulse = L.impulseNotice(prof, ranges(wishLenses()));
    var gaps = L.coverageGaps(ranges(gapSourceLenses()));
    var gapText = impulse || (gaps.length ? "Nel corredo c'è un buco: " + gaps[0].label : "");
    var gt = gapText.split(/:\s+/);
    var shown = prof.rows.slice().sort(function (a, b) { return b.pct - a.pct; });
    var inKit = shown.filter(function (r) { return r.matchU && hasRef(kit.owned, { u: r.matchU }); }).length;
    return bar("Il tuo profilo", "close", shareBtn) +
      '<div class="sl2-main"><section class="pf" data-profile="1">' + mtn() + (kit.example ? '<span class="ex">Esempio</span>' : "") + '<div class="r1"><span class="av">' + icon(I.user) + '</span><span><small>Che fotografo sei</small><b>' + esc(prof.title) + '</b></span></div><div class="k3">' +
      (prof.preferred ? "<span><b>" + esc(prof.preferred) + "</b>focale eq. preferita</span>" : "") + (prof.aperture ? "<span><b>" + esc(prof.aperture) + "</b>apertura più usata</span>" : "") +
      "<span><b>" + esc(L.formatInt(prof.shots)) + "</b>scatti analizzati</span></div></section>" +
      '<div class="card ubw"><div class="uh"><b>Quanto usi davvero il corredo</b><small>' + inKit + " di " + shown.length + " nel tuo corredo</small></div>" +
      shown.map(function (r) {
        var inRow = r.matchU && hasRef(kit.owned, { u: r.matchU });
        return '<div class="ub' + (r.rare ? " low" : "") + '" data-in-kit="' + (inRow ? "1" : "0") + '"><div class="r"><span>' + esc(r.lensModel) +
          (inRow ? '<span class="nt kit">Nel corredo</span>' : '<span class="nt">Fuori dal corredo</span>') +
          (r.rare ? '<span class="nt">Quasi mai usata</span>' : "") + "</span><i>" + r.pct + '%</i></div><div class="bar"><span style="width:' + Math.max(4, r.pct) + '%"></span></div>' +
          (r.rare ? '<a class="rce" data-sell="1" href="' + esc(L.SELL_URL) + '" target="_blank" rel="noopener noreferrer">' + icon(I.swap) + "Vendi o permuta su RCE" + icon(I.ext) + "</a>" : "") + "</div>";
      }).join("") + "</div>" +
      (gapText ? '<div class="ins" data-impulse="1"><span class="ic">' + icon(I.info) + "</span><span class=\"it\"><b>" + esc(gt[0]) + "</b>" + (gt[1] ? "<small>" + esc(gt[1]) + "</small>" : "") + '</span>' +
        (gaps.length ? '<button type="button" class="wl" data-act="gap-open">Obiettivi per il buco ' + icon(I.chev) + "</button>" : "") + "</div>" : "") +
      '<button type="button" class="cta" data-act="share-profile">' + icon(I.share) + "Condividi profilo</button><p class=\"cap\">Scarica SensorLens</p>" +
      (S.copied && S.copiedFor === "profile" ? '<p class="cap" data-share="1">' + esc(S.copied) + "</p>" : "") + "</div>";
  }
  function backupJson() {
    var doc = {};
    try { doc = JSON.parse(L.serializeKit(kit)); } catch (e) { doc = {}; }
    var ex = loadExtra();
    var targets = {};
    Object.keys(ex.targets).forEach(function (k) { targets[k] = ex.targets[k]; });
    doc.targets = targets;
    if (ex.streak && ex.streak.last) doc.streak = { last: ex.streak.last, n: ex.streak.n };
    var bodyText = L.serializeBodies(bodies);
    if (bodyText) doc.bodies = JSON.parse(bodyText);
    return JSON.stringify(doc);
  }
  function backupSheet() {
    if (holdStores) {
      return sheetHead('<span class="lth ic">' + icon(I.down) + "</span>", "Backup sul telefono", "Il corredo resta sul dispositivo") +
        (copyIsSafe() ? "" : '<div class="sl2-warn" data-backup-error="1">La copia non è sul telefono. Esporta copia prima di azzerare.</div>') +
        '<p class="sl2-note">Il file salvato non si legge. Esporta copia scarica l\'originale, non un corredo vuoto.</p>' +
        '<div class="sl2-sbar"><button type="button" class="cta" data-act="export-unreadable">Esporta copia</button>' +
        '<div class="row2"><label>' + icon(I.up) + 'Importa backup<input id="sl2-kit-file" type="file" accept="application/json,.json" hidden></label>' +
        '<button type="button" data-act="reset">' + icon(I.x) + "Azzera corredo</button></div></div>";
    }
    return sheetHead('<span class="lth ic">' + icon(I.down) + "</span>", "Backup sul telefono", "Il corredo resta sul dispositivo") +
      (S.backupError ? '<div class="sl2-warn" data-backup-error="1">' + esc(S.backupError) + "</div>" : "") +
      "<textarea class=\"sl2-box\" id=\"sl2-backup\" readonly>" + esc(backupJson()) + "</textarea>" +
      '<div class="sl2-sbar"><button type="button" class="cta" data-act="copy-backup">' + (S.copied === "json" ? "Copiato!" : "Copia JSON") + "</button>" +
      '<button type="button" class="cta ghost" data-act="save-backup">' + icon(I.down) + "Salva file</button>" +
      '<div class="row2"><label>' + icon(I.up) + 'Importa backup<input id="sl2-kit-file" type="file" accept="application/json,.json" hidden></label>' +
      '<button type="button" data-act="reset">' + icon(I.x) + "Azzera corredo</button></div></div>";
  }
  function guideThumb(id) {
    var art = {
      crop: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><rect x="4" y="10" width="40" height="28" rx="3" fill="none" stroke="#4F3AD6" stroke-width="2" stroke-dasharray="4 3"/><rect x="13" y="16" width="22" height="16" rx="2" fill="#4F3AD6"/></svg>',
      blur: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><circle cx="16" cy="24" r="11" fill="#6D5CFF" opacity=".35"/><circle cx="33" cy="24" r="7" fill="#4F3AD6"/></svg>',
      formats: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><rect x="3" y="9" width="42" height="30" rx="3" fill="#EEEAFF" stroke="#4F3AD6" stroke-width="1.6"/><rect x="10" y="14" width="28" height="20" rx="2" fill="#A99EFF"/><rect x="16" y="18" width="16" height="12" rx="1.5" fill="#4F3AD6"/></svg>',
      ol: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><rect x="6" y="30" width="8" height="10" rx="2" fill="#A99EFF"/><rect x="20" y="20" width="8" height="20" rx="2" fill="#6D5CFF"/><rect x="34" y="10" width="8" height="30" rx="2" fill="#4F3AD6"/></svg>',
      mounts: '<svg viewBox="0 0 48 48" width="48" height="48" aria-hidden="true"><circle cx="24" cy="24" r="17" fill="none" stroke="#4F3AD6" stroke-width="2.4"/><circle cx="24" cy="24" r="9" fill="#EEEAFF" stroke="#6D5CFF" stroke-width="2"/></svg>'
    };
    return ownGet(art, id) || icon(I.book);
  }
  function guidePage() {
    if (S.guide) return guideOpen(S.guide);
    var n = kit.guideRead.length;
    var next = GUIDES.filter(function (g) { return kit.guideRead.indexOf(g.id) < 0; })[0];
    var segs = GUIDES.map(function (g) {
      return '<i class="' + (kit.guideRead.indexOf(g.id) >= 0 ? "on" : "") + '"></i>';
    }).join("");
    var gq = L.normalizeName(S.gq);
    var list = GUIDES.filter(function (g) { return !gq || L.normalizeName(g.t).indexOf(gq) >= 0; });
    return '<div class="sl2-hd"><h1>Guida</h1><button type="button" class="sl2-icon" data-act="guide-search" aria-label="Cerca nella guida" aria-expanded="' + (S.gsearch ? "true" : "false") + '">' + icon(I.search) + '</button><button type="button" class="sl2-icon" data-act="sheet" data-sheet="about" aria-label="Informazioni">' + icon(I.info) + "</button></div><div class=\"sl2-main\">" +
      (S.gsearch ? '<div class="sl2-search wh slim"><span>' + icon(I.search) + '</span><input id="sl2-gq" autocomplete="off" placeholder="Cerca nelle 5 schede" value="' + esc(S.gq) + '" aria-label="Cerca nella guida"></div>' : "") +
      '<section class="prog2">' + mtn() + '<div class="r"><span><small>Il tuo percorso</small><b>' + n + ' di 5 schede lette</b></span><span class="tm">' + icon(I.clock) + "3 min in tutto</span></div><div class=\"seg5\">" + segs + "</div></section>" +
      '<p class="sl2-mini">5 schede · zero muri di testo</p><div class="gl">' +
      list.map(function (g) {
        var done = kit.guideRead.indexOf(g.id) >= 0;
        var isNext = next && next.id === g.id;
        return '<button type="button" class="gcard' + (isNext ? " next" : "") + '" data-act="guide" data-guide="' + g.id + '"><span class="th">' + guideThumb(g.id) + '</span><span class="t"><b>' + esc(g.t) + '</b><span class="row">' + icon(I.clock) + esc(g.d) + (isNext ? '<span class="nx">Prossima</span>' : "") + "</span></span>" +
          '<span class="st' + (done ? " ok" : "") + '">' + (done ? icon(I.check) : "") + "</span></button>";
      }).join("") + (list.length ? "" : '<p class="sl2-foot">Nessuna scheda trovata.</p>') +
      '</div><div class="sl2-gtiles">' +
      '<button type="button" class="sl2-gtile sl2-gtile-quiz" data-act="quiz-start">' + gtileMtn() +
      '<span class="sl2-gtile-ic" aria-hidden="true">' + icon(I.eye) + '</span>' +
      '<b>Mini-quiz</b><small>3 domande</small><span class="sl2-gtile-pill">Inizia</span></button>' +
      '<a class="sl2-gtile sl2-gtile-pose" href="https://nextcloud.davidcoen.it/s/mBb2WHCQ5WxWP5A" target="_blank" rel="noopener noreferrer">' + gtileMtn() +
      '<span class="sl2-gtile-ic" aria-hidden="true">' + icon(I.down) + '</span>' +
      '<b>Guida alle Pose</b><small>PDF · 86 MB</small><span class="sl2-gtile-pill">Scarica</span></a>' +
      '</div></div>';
  }
  function fnum(n) { return L.formatF(n); }
  function guideOpen(id) {
    var g = GUIDES.filter(function (x) { return x.id === id; })[0];
    if (!g) return guidePage();
    var idx = GUIDES.indexOf(g);
    var b = body();
    var ownCrop = b ? crop() : 0;
    var fullFrame = !!(b && ownCrop < 1.15);
    var shown = fullFrame || !b ? 1.5 : ownCrop;
    var cl = (fullFrame ? L.formatIt(1.5, 1) : L.formatIt(shown, 2)) + "×";
    var kind = fullFrame || !b ? "APS-C" : sensorKind(ownCrop);
    var who = b ? shortName(b) : "il tuo corpo";
    var ex = { f: 50, a: 1.8 };
    var eqF = Math.round(ex.f * shown);
    var eqA = L.equivAperture(ex.a, shown);
    var cols;
    var steps;
    var foot = ["Stesso obiettivo", "sensore più piccolo"];
    function rect(w, h, tag) { return '<span class="fr"><i style="width:' + w + "px;height:" + h + 'px"></i><em>' + tag + "</em></span>"; }
    if (id === "crop") {
      cols = [["Full frame", rect(88, 58, "36 × 24"), "50 mm", "campo pieno", ""], [kind + " " + cl, rect(Math.round(88 / shown), Math.round(58 / shown), "centro"), eqF + " mm", "campo stretto", " ap"]];
      steps = fullFrame
        ? [["Il crop è il rapporto fra le diagonali", ""], ["1,5× su APS-C; sulla tua " + who + " resta ", L.formatIt(ownCrop, 2) + "×"], ["Più crop: inquadratura più stretta", ""]]
        : [["Il crop è il rapporto fra le diagonali", ""], ["Moltiplica la focale per ", cl + " su " + who], ["Più crop: inquadratura più stretta", ""]];
    } else if (id === "blur") {
      cols = [["Full frame", rect(88, 58, "36 × 24"), "50 mm", "f/1,8", ""], [kind + " " + cl, rect(Math.round(88 / shown), Math.round(58 / shown), "centro"), eqF + " mm", fnum(eqA) + " eq.", " ap"]];
      steps = fullFrame
        ? [["1,5× su APS-C; sulla tua " + who + " resta ", L.formatIt(ownCrop, 2) + "×"], [fnum(eqA) + " eq. descrive lo ", "sfocato, non la luce"], ["L'esposizione resta quella di ", "f/1,8"]]
        : [["Focale e f-number × ", cl + " su " + who], [fnum(eqA) + " eq. descrive lo ", "sfocato, non la luce"], ["L'esposizione resta quella di ", "f/1,8"]];
    } else if (id === "formats") {
      var sizes = SENSORS.map(function (s) { return [s.name, L.cropFactor(s.sw, s.sh)]; });
      cols = [[sizes[0][0], rect(88, 58, "36 × 24"), "crop 1×", "il riferimento", ""], [sizes[1][0] + " / " + sizes[2][0], rect(60, 40, "23,5 × 15,6"), "crop " + L.formatIt(sizes[1][1], 2) + "× / " + L.formatIt(sizes[2][1], 1) + "×", "più piccoli", " ap"]];
      foot = ["Non sono marche", "sono rettangoli diversi"];
      steps = [["Full frame, APS-C, Micro 4/3: ", "tre misure di sensore"], ["Il corpo usa le ", "misure vere del catalogo"], ["Lo sfocato cambia con ", "il formato"]];
    } else if (id === "ol") {
      var sample = currentLens() || ownedLenses().filter(verdict)[0] || lenses.filter(verdict)[0];
      var sv = verdict(sample);
      cols = [["Esempio reale", '<span class="fr big">' + (sv ? esc(sv.overall) + "<small>/" + esc(sv.overall_max) + "</small>" : "-") + "</span>", sample ? shortLens(sample) : "", sv && sv.label ? sv.label : "", ""], ["Cosa conta", '<span class="fr big">' + icon(I.star) + "</span>", "ottica, costruzione", "prezzo/qualità", " ap"]];
      foot = ["Voto complessivo", "più 3 sotto-punteggi"];
      steps = [["Il giudizio c'è solo se ", "esiste una recensione"], ["Il voto viene da ", "OpticalLimits"], ["Niente stima ", "al posto del dato"]];
    } else {
      var sys = sysKeyOfBody();
      var s = sysOf(sys);
      var nat = s ? lenses.filter(function (l) { return s.m.indexOf(l.m) >= 0; }).length : 0;
      cols = [["Attacco nativo", '<span class="fr big">' + L.formatInt(nat) + "</span>", s ? sysLabel(sys) : "scegli un corpo", "obiettivi nativi", ""], ["Altri attacchi", '<span class="fr big">' + L.formatInt(Math.max(0, lenses.length - nat)) + "</span>", "con adattatore", "non filtrati", " ap"]];
      foot = ["Filtro attacco", "solo nativo"];
      steps = [["Il filtro mostra gli ", "obiettivi dell'attacco nativo"], ["Un adattatore ", "non entra nel conto"], ["Se non è in tabella, ", "non filtriamo"]];
    }
    var first = ownedLenses()[0];
    var mine = "";
    if (first) {
      mine = '<div class="yours"><button type="button" class="tapmore" data-act="guide-lens" data-u="' + esc(first.u || "") + '" data-id="' + esc(first.id || "") + '">Nel tuo corredo: ' + esc(shortLens(first)) + " = " + esc(eqParts(first).eq) + " " + esc(eqParts(first).ap) + " " + icon(I.chev) + "</button></div>";
    }
    var segs = GUIDES.map(function (x, i) { return '<i class="' + (i <= idx ? "on" : "") + '"></i>'; }).join("");
    return '<div class="sl2-bar"><button type="button" class="sl2-icon" data-act="back" aria-label="Indietro">' + icon(I.back) + "</button><h2>Scheda " + (idx + 1) + " di 5</h2></div>" +
      '<div class="sl2-main" data-guide-open="' + id + '"><div class="gtop"><div class="seg5">' + segs + "</div><h3>" + esc(g.t) + "</h3></div>" +
      '<div class="dia sl2-diagram"><div class="cols">' + cols.map(function (cc) {
        return '<div class="c' + cc[4] + '"><small>' + esc(cc[0]) + "</small>" + cc[1] + "<b>" + esc(cc[2]) + '</b><span class="f">' + esc(cc[3]) + "</span></div>";
      }).join("") + '</div><div class="ft"><i>' + foot[0] + "</i>" + icon(I.fwd) + "<i>" + foot[1] + "</i></div></div>" +
      '<div class="pts">' + steps.map(function (st, i) {
        var open = S.guideAcc === i;
        var more = (GUIDE_POINT[id] || [])[i] || "";
        return '<button type="button" class="pt' + (open ? " open" : "") + '" data-act="guide-acc" data-i="' + i + '" aria-expanded="' + (open ? "true" : "false") + '" aria-controls="guide-acc-' + i + '"><span class="n">' + (i + 1) + '</span><span class="tx">' + esc(st[0]) + (st[1] ? "<em>" + esc(st[1]) + "</em>" : "") + '</span><span class="chev" aria-hidden="true">' + icon(I.chev) + "</span></button>" +
          '<div class="pt-more' + (open ? " open" : "") + '" id="guide-acc-' + i + '" data-acc="' + i + '" aria-hidden="' + (open ? "false" : "true") + '">' + esc(more) + "</div>";
      }).join("") + "</div>" +
      '<button type="button" class="tapmore" data-act="guide-more" aria-expanded="' + (S.guideMore ? "true" : "false") + '">Approfondisci ' + icon(I.chev) + "</button>" +
      (S.guideMore ? '<div class="guide-long" data-approfondisci="1"><p>' + esc(GUIDE_DEEP[id] || "") + "</p><p class=\"src\">" + esc(GUIDE_SRC[id] || "") + "</p></div>" : "") +
      mine +
      "</div>";
  }
  function quizRound() {
    if (S.quizIds && S.quizIds.length) {
      return S.quizIds.map(function (id) {
        for (var i = 0; i < QUIZ.length; i++) if (QUIZ[i].id === id) return QUIZ[i];
        return null;
      }).filter(Boolean);
    }
    return QUIZ.slice(0, QUIZ_ROUND);
  }
  function quizBlock() {
    var round = quizRound();
    var head = '<div class="sl2-bar"><button type="button" class="sl2-icon" data-act="back" aria-label="Chiudi il quiz">' + icon(I.x) + "</button><h2>Mini-quiz</h2></div>";
    if (!round.length || S.quizStep >= round.length) {
      var seenN = (loadExtra().quizSeen || []).length;
      var msg = quizVerdict(S.quizScore, round.length);
      var pct = round.length ? Math.round(100 * S.quizScore / round.length) : 0;
      var recap = (S.quizLog || []).map(function (row) {
        var q = null;
        for (var i = 0; i < QUIZ.length; i++) if (QUIZ[i].id === row.id) q = QUIZ[i];
        if (!q) return "";
        var right = q.opts[q.a] || "";
        return '<article class="card qrec" data-quiz-row="' + (row.ok ? "ok" : "no") + '"><b>' + (row.ok ? "Giusta" : "Sbagliata") + "</b><p>" + esc(q.q) + "</p><small>Risposta: " + esc(right) + "</small>" +
          (row.ok ? "" : '<button type="button" class="tapmore" data-act="guide" data-guide="' + esc(q.guide || "crop") + '">Apri la scheda ' + icon(I.chev) + "</button>") + "</article>";
      }).join("");
      return head + '<div class="sl2-main" data-quiz-end="1"><section class="qq end"><div class="ring" style="--p:' + pct + '"><i data-quiz-score="' + S.quizScore + '">' + S.quizScore + " su " + round.length + "</i></div><b>" + esc(msg) + '</b><p class="bank">' + seenN + "/" + QUIZ.length + " domande viste</p></section>" +
        recap +
        '<div class="sl2-actions"><button type="button" class="cta" data-act="quiz-start">Rifai il quiz</button>' +
        '<button type="button" class="cta ghost" data-act="quiz-guide">Torna alla Guida</button>' +
        '<button type="button" class="cta ghost" data-act="quiz-share">Condividi</button></div></div>';
    }
    var item = round[S.quizStep];
    var picked = S.quizPick;
    var answered = picked >= 0;
    var right = answered && picked === item.a;
    var segs = round.map(function (x, i) { return '<div class="s' + (i < S.quizStep || (i === S.quizStep && answered) ? " done" : "") + '"></div>'; }).join("");
    var letters = ["A", "B", "C"];
    var answers = item.opts.map(function (op, i) {
      var cls = "an";
      var lab = letters[i];
      var tag = "";
      if (answered) {
        if (i === item.a) { cls += " ok"; lab = icon(I.check); if (i === picked) tag = '<span class="tag2">La tua risposta</span>'; else tag = '<span class="tag2">Giusta</span>'; }
        else if (i === picked) { cls += " bad"; lab = icon(I.x); tag = '<span class="tag2">La tua risposta</span>'; }
        else cls += " dim";
        if (i === item.trap && i !== picked && i !== item.a) tag = '<span class="tag2">trappola comune</span>';
      }
      return '<button type="button" class="' + cls + '" data-act="quiz-pick" data-i="' + i + '"' + (answered ? " disabled" : "") + '><span class="l">' + lab + "</span><b>" + esc(op) + "</b>" + tag + "</button>";
    }).join("");
    var asked = S.quizStep + (answered ? 1 : 0);
    return head + '<div class="sl2-main" data-quiz="1"><div class="qtop"><div class="stepper">' + segs + "</div><b>Domanda " + (S.quizStep + 1) + " di " + round.length + "</b></div>" +
      '<section class="qq">' + icon(I.eye) + "<small>" + esc(item.topic) + "</small><p>" + esc(item.q) + '</p><div class="chips">' + item.chips.map(function (ch) { return "<span>" + esc(ch) + "</span>"; }).join("") + "</div></section>" +
      '<div class="ans">' + answers + "</div>" +
      (answered ? '<div class="exp' + (right ? "" : " no") + '" data-quiz-feedback="' + (right ? "ok" : "no") + '"><b>' + (right ? "Esatto!" : "Non proprio.") + "</b><span>" + esc(item.exp) + "</span></div>" +
        '<div class="qscore" data-quiz-score="' + S.quizScore + '"><span>' + icon(I.check) + S.quizScore + " su " + asked + " giuste</span></div>" : "") +
      '<div class="sl2-fab">' + (answered ? '<button type="button" class="cta" data-act="quiz-next">' + (S.quizStep + 1 >= round.length ? "Vedi il risultato" : "Prossima domanda") + " " + icon(I.fwd) + "</button>" : '<button type="button" class="cta" disabled>Scegli una risposta</button>') + "</div></div>";
  }
  function aboutSheet() {
    var ver = L.VERSION || "";
    return sheetHead(logo(), "SensorLens", "Versione " + ver) +
      '<div class="sl2-pbody" data-about="1">' +
      '<p>Focale e sfocato sul tuo sensore, in 3 tocchi. Nessun account: il corredo resta sul telefono.</p>' +
      '<a class="about-row" href="' + esc(REPO_URL) + '" target="_blank" rel="noopener noreferrer"><span class="ic">' + icon(I.ext) + '</span><span class="t"><b>Codice su GitHub</b><small>Repository</small></span><span class="go">' + icon(I.chev) + "</span></a>" +
      '<a class="about-row" href="' + esc(PRIVACY_URL) + '" target="_blank" rel="noopener noreferrer"><span class="ic">' + icon(I.lock) + '</span><span class="t"><b>Privacy e cookie</b><small>Informativa</small></span><span class="go">' + icon(I.chev) + "</span></a>" +
      "</div>";
  }
  var FULL = { add: 1, swap: 1, bag: 1, exif: 1, profile: 1 };
  function sheet() {
    if (S.quiz) return "";
    var html = "";
    var n = S.sheet;
    if (n === "ol") html = olSheet();
    else if (n === "body") html = bodySheet();
    else if (n === "add") html = addSheet();
    else if (n === "swap") html = simSheet();
    else if (n === "bag") html = bagSheet();
    else if (n === "filters") html = filterSheet();
    else if (n === "exif") html = exifSheet();
    else if (n === "profile") html = profileSheet();
    else if (n === "backup") html = backupSheet();
    else if (n === "detail") html = detailSheet();
    else if (n === "gap") html = gapSheet();
    else if (n === "about") html = aboutSheet();
    else if (n === "bodyinfo") html = bodyInfoSheet();
    else if (n === "presets") html = presetSheet();
    if (!html) return "";
    var full = FULL[n] === 1;
    return '<div class="sl2-sheet' + (full ? " full" : "") + '" role="dialog" aria-modal="true" aria-labelledby="sl2-sheet-title" data-act="sheet-close" data-sheet-name="' + esc(n) + '"><div class="sl2-panel" tabindex="-1" data-stop="1"><div class="sl2-grip" data-drag="1"></div>' + html + "</div></div>";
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
    var prevScroll = root.querySelector(".sl2-scroll");
    var handWasOpen = !!root.querySelector(".hand-wrap.open");
    var savedTop = prevScroll ? prevScroll.scrollTop : 0;
    var keepY = S.holdScroll && prevScroll ? prevScroll.scrollTop : null;
    S.holdScroll = false;
    var html;
    var offNav = !!(S.quiz || S.success || (S.tab === "calcola" && S.step >= 2));
    try { html = '<div class="sl2-scroll">' + holdBanner() + page() + "</div>" + sheet() + shareSheet() + (offNav ? "" : nav()) + successOverlay() + recapOverlay() + (S.toast ? '<div class="toast" data-toast="1">' + esc(S.toast) + "</div>" : ""); }
    catch (e) {
      root.setAttribute("data-ready", "1");
      root.setAttribute("data-render-error", "1");
      var fallbackNav = "";
      var hold = "";
      try { fallbackNav = nav(); } catch (e2) { fallbackNav = ""; }
      try { hold = holdBanner(); } catch (e3) { hold = ""; }
      root.innerHTML = '<div class="sl2-scroll">' + hold + '<div class="sl2-main"><section class="card"><h2>Qualcosa non torna</h2><p>Il corredo salvato non si può mostrare. Puoi azzerarlo e ricominciare.</p><button type="button" class="cta" data-act="reset">Azzera corredo</button></section></div></div>' + fallbackNav;
      return;
    }
    root.removeAttribute("data-render-error");
    root.innerHTML = html;
    if (handWasOpen && !scrollHand) {
      var openNow = root.querySelector(".hand-wrap");
      if (openNow) openNow.classList.add("open");
    }
    root.setAttribute("data-ready", "1");
    root.setAttribute("data-tab", S.tab);
    root.classList.toggle("nonav", !!offNav);
    if (focusId) {
      var el = document.getElementById(focusId);
      if (el) {
        focusStill(el);
        try { if (caret != null) el.setSelectionRange(caret, caret); } catch (e) {}
      }
    }
    if (focusSheetNext && S.sheet) {
      focusSheetNext = false;
      var panel = root.querySelector(".sl2-sheet[role='dialog'] .sl2-panel");
      var nextFocus = panel && panel.querySelector("button, a[href], input, select, textarea");
      if (nextFocus) nextFocus.focus();
      else if (panel) panel.focus();
    } else if (!S.sheet && !S.shareText && sheetTrigger) {
      var backTo = null;
      try { backTo = root.querySelector(sheetTrigger); } catch (err) { backTo = null; }
      sheetTrigger = "";
      if (backTo) backTo.focus();
    }
    if (keepY != null) {
      var nextScroll = root.querySelector(".sl2-scroll");
      if (nextScroll) nextScroll.scrollTop = keepY;
    }
    bindHands();
    var handWrap = root.querySelector(".hand-wrap");
    if (handWrap && handWasOpen && !scrollHand) {
      handWrap.classList.add("open");
      var keptScroll = root.querySelector(".sl2-scroll");
      if (keptScroll) keptScroll.scrollTop = savedTop;
      scrollHand = false;
    } else if (handWrap) {
      var revealHand = function () {
        if (handWrap.isConnected) handWrap.classList.add("open");
        if (!scrollHand) return;
        scrollHand = false;
        requestAnimationFrame(function () { scrollManualCard(); });
      };
      if (motionOk()) requestAnimationFrame(revealHand);
      else revealHand();
    } else scrollHand = false;
    if (S.success) {
      var okBtn = root.querySelector("[data-act='success-close']");
      if (okBtn) okBtn.focus();
    } else if (focusAfter === "corredo") {
      focusAfter = "";
      var backHead = root.querySelector(".sl2-hd h1, .sl2-bar h2, h1");
      if (backHead) {
        if (!backHead.hasAttribute("tabindex")) backHead.setAttribute("tabindex", "-1");
        backHead.focus();
      }
    } else if (S.recap && S.recap.ready) {
      var recapBtn = root.querySelector(".sl2-recap [data-act='recap-copy-text']");
      if (recapBtn) recapBtn.focus();
    }
    if (!applyingCat && (pendingLens || pendingCam) && catalogueIdle()) applyPending();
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
    var row = ref.u ? { u: ref.u } : { id: ref.id };
    if (activeKitId()) row.kitId = activeKitId();
    kit.owned.push(row);
    kit.example = false;
    save();
  }
  function addWish(u) {
    if (!u || !lensByU[u]) return;
    if (hasRef(kit.wish, lensByU[u]) || hasRef(kit.owned, lensByU[u])) return;
    var wishRow = { u: u };
    if (activeKitId()) wishRow.kitId = activeKitId();
    kit.wish.push(wishRow);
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
  function nativeReadReady() {
    return typeof window.SensorLensReadFile === "function";
  }
  function importTarget(node) {
    if (!node) return "";
    if (node.id === "sl2-kit-file" || node.id === "sl2-exif-file") return node.id;
    var label = node.closest ? node.closest("label") : null;
    if (!label) return "";
    var linked = label.getAttribute("for") || "";
    if (linked === "sl2-kit-file" || linked === "sl2-exif-file") return linked;
    if (label.querySelector("#sl2-kit-file")) return "sl2-kit-file";
    if (label.querySelector("#sl2-exif-file")) return "sl2-exif-file";
    return "";
  }
  function applyExifText(text, reason) {
    if (reason === "cancelled") return;
    if (reason === "too_large" || (text && text.length > 256 * 1024)) {
      S.exifErrors = ["Il file è troppo grande (massimo 256 KB)."];
      S.exifDraft = null;
      render();
      return;
    }
    if (!text || reason === "unreadable") {
      S.exifErrors = ["JSON non leggibile."];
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
  }
  function applyKitText(text, reason) {
    if (reason === "cancelled") return;
    if (reason === "too_large" || (text && text.length > 256 * 1024)) {
      S.backupError = "Il backup è troppo grande (massimo 256 KB).";
      render();
      return;
    }
    if (!text || reason === "unreadable") {
      S.backupError = "Backup non leggibile.";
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
    pendingExtra = extraFromBackup(data);
    pendingBodies = L.isValidBodiesSection(data.bodies) ? L.parseBodies(data.bodies) : null;
    if (holdStores && !copyIsSafe()) {
      pendingImport = parsed;
      S.backupError = "";
      S.holdAsk = "import";
      S.sheet = null;
      render();
      return;
    }
    applyImport(parsed);
  }
  function startNativeRead(kind) {
    if (!nativeReadReady()) return false;
    window.SensorLensReadFile().then(function (msg) {
      var reason = msg && !msg.ok ? (msg.reason || "unreadable") : "";
      var text = msg && msg.ok ? String(msg.text || "") : "";
      if (kind === "exif") applyExifText(text, reason);
      else applyKitText(text, reason);
    });
    return true;
  }
  function goSearch() {
    var typed = parseTyped(S.q);
    if (typed && typed.a1) {
      S.calc = { f1: typed.f1, f2: typed.f2, a1: typed.a1, lensU: null };
      S.handOpen = false;
      S.handF = safeF2(typed.f1, typed.f2);
      S.handA = typed.a1;
      S.presetId = "";
      openStep2(kit.bodyId, null);
      return;
    }
    var free = freeQuery(S.q);
    if (free) { openHandFromFree(free, true); return; }
    render();
  }
  var GUIDE_POINT = {
    crop: [
      "Il crop è il rapporto fra la diagonale del 36×24 mm e quella del tuo sensore. Non dipende dai megapixel.",
      "La focale equivalente è la focale reale moltiplicata per quel fattore. Un 50 mm con crop 1,5× inquadra come un 75 mm.",
      "Più il fattore è alto, più vedi solo il centro dell'immagine: il campo si stringe."
    ],
    blur: [
      "Si moltiplicano sia la focale sia l'f-number. Il risultato descrive campo e sfocato, non la luce.",
      "L'f-number equivalente dice quanto è staccato il fondo rispetto al full frame, a parità di inquadratura.",
      "L'esposizione resta quella dell'f-number scritto sull'obiettivo: stessi tempi e stessi ISO con la stessa luce."
    ],
    formats: [
      "Full frame, APS-C e Micro 4/3 sono tre misure di sensore, non tre marche e non tre attacchi.",
      "Quando scegli un corpo, SensorLens usa i millimetri veri del catalogo, non un fattore unico per tutti gli APS-C.",
      "Lo sfocato cambia con il formato: a parità di inquadratura un sensore più piccolo equivale a un diaframma più chiuso."
    ],
    ol: [
      "Il voto c'è solo se OpticalLimits ha pubblicato una recensione con Verdict per quel modello e quell'attacco.",
      "Il numero è il giudizio della recensione, su 100 o su 10. Non è un calcolo di SensorLens.",
      "Se il dato manca non viene stimato: niente media e niente voto di un obiettivo simile."
    ],
    mounts: [
      "Il filtro attacco elenca solo le ottiche native di quella baionetta, come nella tabella del sito.",
      "Un adattatore fa arrivare un'altra ottica al corpo, ma non la conta come nativa e non cambia il crop.",
      "Se l'attacco non è in tabella, SensorLens non filtra e non inventa una compatibilità."
    ]
  };
  var GUIDE_DEEP = {
    crop: "Il fattore di crop è il rapporto tra la diagonale del 36×24 mm e quella del sensore. La focale equivalente è la focale reale per quel fattore: l'angolo di campo sul tuo sensore corrisponde a una focale diversa sul full frame. Su Fujifilm APS-C è circa 1,53×; su Micro 4/3 è 2×. Un XF 23 mm su Fujifilm APS-C sta vicino ai 35 mm equivalenti, ed è già un grandangolo moderato.",
    blur: "L'apertura equivalente riguarda lo sfocato e la profondità di campo, non l'esposizione: sul sensore la luce per unità di superficie resta quella dell'f-number reale. Equivalente full frame = focale reale × crop e f-number × crop. Esempio della pagina: 23 mm f/1,8 su Fujifilm APS-C è circa 35 mm f/2,8. Chiudere il diaframma, allontanarsi o passare a un sensore più piccolo aumenta la zona nitida. Gli ISO e il tempo non cambiano lo sfocato.",
    formats: "Full frame (circa 36×24), APS-C (circa 23,5×15,6, con piccole differenze fra Fuji, Sony, Nikon e Canon) e Micro 4/3 (circa 17,3×13) sono rettangoli diversi. Il crop si calcola sulla diagonale. Due APS-C con millimetri diversi non hanno lo stesso fattore, per questo il corpo del catalogo conta più dell'etichetta.",
    ol: "OpticalLimits pubblica un voto complessivo e, quando ci sono, i sotto-punteggi di qualità ottica, costruzione e prezzo/qualità, più una citazione in inglese e il link alla recensione. SensorLens mostra il voto solo per le corrispondenze sicure e solo se l'indirizzo è https su opticallimits.com. Il prezzo RCE, quando c'è, è un altro dato e non entra nel voto.",
    mounts: "Ogni corpo ha un attacco nativo: Fujifilm X non è Fujifilm G, Nikon Z non è Nikon F, Canon RF non è Canon EF, Sony E non è L-Mount. Il filtro mostra le ottiche di quell'attacco. Un adattatore non entra nel conto. Nel calcolatore una lente di un altro attacco non viene ricalcolata: l'app segna Attacco diverso. In Cosa porto oggi mostra l'equivalente sul corpo attivo, con l'etichetta Attacco diverso."
  };
  var GUIDE_SRC = {
    crop: "Fonte: guida «Fattore di crop» della pagina e piè di pagina (diagonale del 36×24; 23 mm f/1,8 su Fujifilm APS-C ≈ 35 mm f/2,8).",
    blur: "Fonte: guida «Apertura equivalente» della pagina. L'equivalente non cambia l'esposizione.",
    formats: "Fonte: guida «Fattore di crop» e le misure dei corpi nel catalogo SensorLens.",
    ol: "Fonte: recensioni OpticalLimits (Verdict). Citazione in inglese, link solo su opticallimits.com.",
    mounts: "Fonte: tabella attacchi di SensorLens. Nessun adattatore nel filtro nativo."
  };
  function applyThemeColor(theme) {
    var color = theme === "dark" ? "#12142C" : "#F4F1FA";
    document.documentElement.setAttribute("data-theme", theme === "dark" ? "dark" : "light");
    var nodes = document.querySelectorAll('meta[name="theme-color"]');
    if (!nodes.length) return;
    nodes[0].setAttribute("content", color);
    nodes[0].removeAttribute("media");
  }
  function gapSheet() {
    var gaps = L.coverageGaps(ranges(gapSourceLenses()));
    var gap = gaps[0];
    if (!gap) return sheetHead('<span class="lth ic">' + icon(I.check) + "</span>", "Nessun buco", "La copertura è continua") + '<div class="sl2-pbody"><p>Nessuna lente manca sotto 28 mm eq. o oltre 135 mm eq.</p></div>';
    var skip = kit.owned.map(function (r) { return r.u; }).concat(kit.wish.map(function (r) { return r.u; }));
    var list = L.gapFillers(gap, lenses, crop(), mounts(), skip).slice(0, 8);
    var rows = list.map(function (lens) {
      var parts = eqParts(lens);
      var href = L.rceUrl(lens.u);
      return '<article class="wc" data-gap-lens="1"><div class="r1">' + lensThumb(lens) + '<span class="t"><b>' + esc(shortLens(lens)) + '</b><span class="meta">' + esc(parts.eq) + " " + esc(parts.ap) + "</span></span></div>" +
        '<div class="bb"><a class="s" data-rce="1" href="' + esc(href) + '" target="_blank" rel="noopener noreferrer">' + icon(I.ext) + "RCE Foto</a>" +
        '<button type="button" class="p" data-act="add-wish" data-u="' + esc(lens.u) + '">' + icon(I.heart) + "Wishlist</button></div></article>";
    }).join("");
    return sheetHead('<span class="lth ic">' + icon(I.wide) + "</span>", "Per il buco", esc(gap.label)) +
      '<p class="sl2-note">Obiettivi del catalogo compatibili con l\'attacco del corpo attivo. Il buco è ' + esc(gap.label) + " Contano le lenti del corredo e, se importate, quelle viste negli EXIF.</p>" +
      (rows || '<p class="sl2-foot">Nessun obiettivo del catalogo per questo attacco.</p>');
  }
  function syncKitSys() {
    (kit.kits || []).forEach(function (k) {
      if (!k.sys && k.bodyId && knownBody(k.bodyId)) k.sys = camSys(knownBody(k.bodyId)) || "";
    });
  }
  function applyBody(id) {
    var b = knownBody(id);
    if (!b) return;
    syncKitSys();
    var sys = camSys(b) || "";
    kit.kits = kit.kits || [];
    var found = kit.kits.filter(function (k) { return k.sys && k.sys === sys; })[0];
    if (!found) {
      var base = "k-" + String(sys || "body").replace(/[^a-z0-9]/g, "").slice(0, 18);
      if (!/^k-[a-z0-9-]{1,40}$/.test(base)) base = "k-body";
      var kid = base;
      var n = 2;
      while (kit.kits.some(function (k) { return k.id === kid; })) { kid = (base + "-" + n).slice(0, 42); n += 1; }
      found = { id: kid, bodyId: id, sys: sys };
      kit.kits.push(found);
    } else found.bodyId = id;
    kit.activeKitId = found.id;
    kit.bodyId = id;
    S.sensor = null;
    S.mountSys = "";
    kit.example = false;
  }
  function activeKitId() {
    syncKitSys();
    if (kit.activeKitId) return kit.activeKitId;
    return kit.kits && kit.kits[0] ? kit.kits[0].id : "";
  }
  function drawQuiz() {
    var ex = loadExtra();
    var seen = ex.quizSeen || [];
    var unseen = QUIZ.filter(function (q) { return seen.indexOf(q.id) < 0; });
    if (!unseen.length) {
      unseen = QUIZ.slice();
      for (var i = unseen.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = unseen[i];
        unseen[i] = unseen[j];
        unseen[j] = tmp;
      }
      seen = [];
    }
    var pick = unseen.slice(0, QUIZ_ROUND);
    pick.forEach(function (q) { if (seen.indexOf(q.id) < 0) seen.push(q.id); });
    ex.quizSeen = seen.slice(0, QUIZ.length);
    saveExtra();
    return pick.map(function (q) { return q.id; });
  }
  var EXTRA_KEY = "sensorlens.v2.extra";
  var extraCache = null;
  function cleanTargets(raw) {
    var out = Object.create(null);
    if (raw && typeof raw === "object") {
      Object.keys(raw).slice(0, 400).forEach(function (k) {
        var v = raw[k];
        if (k.length < 200 && k !== "__proto__" && Number.isInteger(v) && v > 0 && v < 1000000) out[k] = v;
      });
    }
    return out;
  }
  function cleanStreak(raw) {
    if (raw && /^\d{4}-\d{2}-\d{2}$/.test(String(raw.last)) && Number.isInteger(raw.n) && raw.n > 0 && raw.n < 100000) return { last: raw.last, n: raw.n };
    return null;
  }
  function cleanMarks(list) {
    var seen = Object.create(null);
    var out = [];
    if (!Array.isArray(list)) return out;
    list.forEach(function (m) {
      if (typeof m !== "string" || seen[m]) return;
      if (!GUIDES.some(function (g) { return g.id === m; })) return;
      seen[m] = 1;
      out.push(m);
    });
    return out.slice(0, 5);
  }
  function cleanCalcs(list) {
    if (!Array.isArray(list)) return [];
    return list.filter(function (c) {
      return c && typeof c === "object" && typeof c.id === "string" && /^c-[a-z0-9]{4,12}$/.test(c.id) &&
        typeof c.f1 === "number" && isFinite(c.f1) && c.f1 > 0 && c.f1 < 2000 && typeof c.a1 === "number" && isFinite(c.a1) && c.a1 > 0 && c.a1 < 64 &&
        (c.lensU == null || (typeof c.lensU === "string" && c.lensU.length < 200)) &&
        (c.bodyId == null || (typeof c.bodyId === "string" && /^[a-z0-9-]{1,60}$/.test(c.bodyId)));
    }).slice(0, 40).map(function (c) {
      return { id: c.id, f1: c.f1, f2: safeF2(c.f1, c.f2), a1: c.a1, lensU: c.lensU || null, bodyId: c.bodyId || null };
    });
  }
  function extraFromBackup(data) {
    if (!data || typeof data !== "object") return null;
    var out = {};
    var any = false;
    if (Object.prototype.hasOwnProperty.call(data, "targets")) { out.targets = data.targets; any = true; }
    if (Object.prototype.hasOwnProperty.call(data, "streak")) { out.streak = data.streak; any = true; }
    return any ? out : null;
  }
  function todayKey(d) {
    var x = d || new Date();
    var m = x.getMonth() + 1;
    var day = x.getDate();
    return x.getFullYear() + "-" + (m < 10 ? "0" : "") + m + "-" + (day < 10 ? "0" : "") + day;
  }
  function loadExtra() {
    if (extraCache) return extraCache;
    var out = { streak: { last: "", n: 0 }, targets: Object.create(null), marks: [], quizSeen: [], calcs: [], lastExample: "", exampleOrder: [] };
    try {
      var raw = storageGet(EXTRA_KEY);
      var d = raw && raw.length < 20000 ? JSON.parse(raw) : null;
      if (d && typeof d === "object") {
        var streak = cleanStreak(d.streak);
        if (streak) out.streak = streak;
        out.targets = cleanTargets(d.targets);
        if (Array.isArray(d.marks)) out.marks = cleanMarks(d.marks);
        if (Array.isArray(d.quizSeen)) out.quizSeen = d.quizSeen.filter(function (id) { return QUIZ.some(function (q) { return q.id === id; }); }).slice(0, QUIZ.length);
        if (typeof d.lastExample === "string" && /^[a-z0-9-]{1,60}$/.test(d.lastExample)) out.lastExample = d.lastExample;
        if (Array.isArray(d.exampleOrder)) out.exampleOrder = d.exampleOrder.filter(function (id) { return typeof id === "string" && /^[a-z0-9-]{1,60}$/.test(id); }).slice(0, 12);
        if (Array.isArray(d.calcs)) out.calcs = cleanCalcs(d.calcs);
      }
    } catch (e) {}
    extraCache = out;
    return out;
  }
  function saveExtra() {
    var x = loadExtra();
    var t = {};
    Object.keys(x.targets).forEach(function (k) { t[k] = x.targets[k]; });
    storageSet(EXTRA_KEY, JSON.stringify({ streak: x.streak, targets: t, marks: x.marks, quizSeen: x.quizSeen, calcs: x.calcs, lastExample: x.lastExample, exampleOrder: x.exampleOrder }));
  }
  function touchStreak() {
    var x = loadExtra();
    var now = new Date();
    var today = todayKey(now);
    if (x.streak.last === today) return;
    var y = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
    x.streak = { last: today, n: x.streak.last === todayKey(y) ? x.streak.n + 1 : 1 };
    saveExtra();
  }

  var MOUNT_CHIPS = ["sony-e", "fuji-x", "nikon-z", "canon-rf", "m43", "l-mount"];
  var BANDS = [
    { id: "wide", t: "Grandangolo", s: "sotto 28 mm", lo: 0, hi: 28 },
    { id: "std", t: "Standard", s: "28-70 mm", lo: 28, hi: 70 },
    { id: "ritr", t: "Ritratto", s: "70-135 mm", lo: 70, hi: 135 },
    { id: "tele", t: "Tele", s: "oltre 135 mm", lo: 135, hi: 1e9 }
  ];
  function sysOf(key) {
    if (!mountdb || !mountdb.systems || typeof key !== "string" || !key) return null;
    var s = ownGet(mountdb.systems, key);
    return s && Array.isArray(s.m) ? s : null;
  }
  function sysLabel(key) {
    var s = sysOf(key);
    return s && s.l ? String(s.l) : "";
  }
  function sysKeyOfBody() {
    var b = body();
    return b ? camSys(b) : "";
  }
  function effMountKey() {
    if (!S.mountOn) return "";
    return S.mountSys || sysKeyOfBody() || "";
  }
  function allowList() {
    var s = sysOf(effMountKey());
    return s && s.m.length ? s.m : null;
  }
  function score(lens) {
    var v = verdict(lens);
    return v ? Number(v.overall) / Number(v.overall_max || 100) : -1;
  }
  function filtered() {
    var c = crop();
    var allow = allowList();
    var q = L.normalizeName(S.q);
    var band = S.band ? BANDS.filter(function (x) { return x.id === S.band; })[0] : null;
    var out = [];
    lenses.forEach(function (lens, i) {
      if (allow && allow.indexOf(lens.m) < 0) return;
      if (q && L.normalizeName(lens.n + " " + lens.b + " " + lens.m).indexOf(q) < 0) return;
      var zoom = Math.abs(Number(lens.f2) - Number(lens.f1)) >= 1;
      if (S.prime === "fissi" && zoom) return;
      if (S.prime === "zoom" && !zoom) return;
      if (S.olOnly && !verdict(lens)) return;
      if (!q && S.genre && L.genreOf(lens, c) !== S.genre) return;
      if (band) {
        var e1 = L.equivFocal(lens.f1, c);
        var e2 = L.equivFocal(lens.f2 || lens.f1, c);
        if (e2 < band.lo || e1 >= band.hi) return;
      }
      out.push([lens, score(lens), i]);
    });
    out.sort(function (a, b) { return b[1] - a[1] || a[2] - b[2]; });
    return out.map(function (x) { return x[0]; });
  }
  function genreCounts() {
    var c = crop();
    var allow = allowList();
    var counts = { ritratto: 0, street: 0, viaggio: 0, tele: 0 };
    lenses.forEach(function (lens) {
      if (allow && allow.indexOf(lens.m) < 0) return;
      var g = L.genreOf(lens, c);
      if (counts[g] != null) counts[g] += 1;
    });
    return counts;
  }
  var logoCache = null;
  function olLogo() {
    if (logoCache !== null) return logoCache;
    logoCache = "";
    try {
      var sc = document.scripts;
      for (var i = 0; i < sc.length && !logoCache; i++) {
        var t = sc[i].textContent || "";
        var head = 'class="ol-logo"><img src=' + '"data:image/png;base64,';
        var at = t.indexOf(head);
        if (at < 0) continue;
        var m = new RegExp("^class=\"ol-logo\"><img src=\"(data:image\\/png;base64,[A-Za-z0-9+\\/=]+)\"").exec(t.slice(at, at + 400000));
        if (m) logoCache = m[1];
      }
    } catch (e) { logoCache = ""; }
    return logoCache;
  }
  function quizVerdict(score, total) {
    if (total && score >= total) return "Occhio fino.";
    if (score >= Math.ceil((total || 1) / 2)) return "Ci sei quasi.";
    return "Da ripassare con calma.";
  }
  function quizShareText() {
    var total = quizRound().length || QUIZ_ROUND;
    return "SensorLens mini-quiz: " + S.quizScore + " su " + total + ". " + quizVerdict(S.quizScore, total) + "\n" + APP_URL;
  }
  function showToast(msg) {
    S.toast = msg;
    render();
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      if (S.toast === msg) { S.toast = ""; render(); }
    }, 2200);
  }
  function shareSheet() {
    if (!S.shareText) return "";
    return '<div class="sl2-sheet" data-act="share-close" data-sheet-name="share"><div class="sl2-panel" data-stop="1"><div class="sl2-grip"></div>' +
      "<h3>Testo da copiare</h3><p class=\"sl2-note\">La condivisione non è disponibile su questa pagina. Seleziona il testo e copialo.</p>" +
      '<textarea class="sl2-box" readonly data-share-fallback="1">' + esc(S.shareText) + "</textarea>" +
      '<button type="button" class="cta" data-act="share-close">Chiudi</button></div></div>';
  }
  function copyViaTextarea(text) {
    var prev = document.activeElement;
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.setAttribute("aria-hidden", "true");
    area.style.position = "fixed";
    area.style.top = "0";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    var ok = false;
    try {
      area.focus();
      area.select();
      ok = document.execCommand("copy");
    } catch (e) { ok = false; }
    area.remove();
    if (prev && prev !== area && typeof prev.focus === "function") {
      try { prev.focus(); } catch (e2) {}
    }
    return !!ok;
  }
  function deliverText(text, onSuccess) {
    function success() {
      S.shareText = "";
      if (onSuccess) onSuccess();
      else showToast("Copiato negli appunti");
    }
    function giveUp() {
      S.shareText = text;
      render();
    }
    function viaClipboard() {
      if (!(navigator.clipboard && navigator.clipboard.writeText)) return false;
      var pending = null;
      try { pending = navigator.clipboard.writeText(text); } catch (e) { return false; }
      if (pending && typeof pending.then === "function") {
        pending.then(success, function () {
          if (copyViaTextarea(text)) success();
          else giveUp();
        });
        return true;
      }
      success();
      return true;
    }
    if (viaClipboard()) return;
    if (copyViaTextarea(text)) success();
    else giveUp();
  }
  function shareText(text) {
    function failed(err) {
      if (err && err.name === "AbortError") return;
      deliverText(text);
    }
    if (navigator.share) {
      var pending = null;
      try { pending = navigator.share({ title: "SensorLens", text: text }); }
      catch (err) { failed(err); return; }
      if (pending && typeof pending.then === "function") pending.then(function () {}, failed);
      return;
    }
    deliverText(text);
  }
  function shareImage(blob, filename, text) {
    var file = null;
    try { file = new File([blob], filename, { type: blob.type || "image/png" }); } catch (e) { file = null; }
    function fallback() { deliverText(text); }
    var canFile = false;
    try { canFile = !!(file && navigator.canShare && navigator.canShare({ files: [file] }) && navigator.share); } catch (e) { canFile = false; }
    if (canFile) {
      var pending = null;
      try { pending = navigator.share({ files: [file], title: "SensorLens", text: text }); }
      catch (err) { if (!(err && err.name === "AbortError")) fallback(); return; }
      if (pending && typeof pending.then === "function") {
        pending.then(function () {}, function (err) { if (!(err && err.name === "AbortError")) fallback(); });
      }
      return;
    }
    try {
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
    } catch (e) {}
    fallback();
  }
  function shareCard(prof) {
    var cv = document.createElement("canvas");
    cv.width = 1080;
    cv.height = 1350;
    var g = cv.getContext("2d");
    if (!g) return null;
    var grad = g.createLinearGradient(0, 0, 1080, 1350);
    if (kit.theme === "dark") {
      grad.addColorStop(0, "#12142C");
      grad.addColorStop(1, "#241B4E");
    } else {
      grad.addColorStop(0, "#4C38D4");
      grad.addColorStop(1, "#6D3AED");
    }
    g.fillStyle = grad;
    g.fillRect(0, 0, 1080, 1350);
    g.fillStyle = "#ffffff";
    g.font = "700 44px sans-serif";
    g.fillText("SensorLens", 80, 130);
    g.font = "600 36px sans-serif";
    g.fillStyle = "#D9D0FF";
    g.fillText("Che fotografo sei?", 80, 560);
    g.fillStyle = "#ffffff";
    g.font = "800 84px sans-serif";
    var words = String(prof.title).split(" ");
    var line = "";
    var y = 670;
    words.forEach(function (w) {
      var test = line ? line + " " + w : w;
      if (g.measureText(test).width > 900 && line) { g.fillText(line, 80, y); line = w; y += 100; }
      else line = test;
    });
    g.fillText(line, 80, y);
    g.font = "600 44px sans-serif";
    g.fillStyle = "#EDE7FF";
    var facts = [L.formatInt(prof.shots) + " scatti"];
    if (prof.preferred) facts.push("Focale preferita " + prof.preferred);
    if (prof.aperture) facts.push("Diaframma " + prof.aperture);
    facts.forEach(function (f, i) { g.fillText(f, 80, y + 110 + i * 64); });
    g.font = "500 32px sans-serif";
    g.fillStyle = kit.theme === "dark" ? "#D9D4FF" : "#C7BBFF";
    g.fillText("Scarica SensorLens", 80, 1200);
    return cv;
  }
  function shareProfile() {
    var prof = profile();
    if (!prof) return;
    var cv = shareCard(prof);
    var text = "SensorLens: " + prof.title + "\n" + APP_URL;
    if (!cv || !cv.toBlob) { deliverText(text); return; }
    cv.toBlob(function (blob) {
      if (!blob) { deliverText(text); return; }
      shareImage(blob, "sensorlens-profilo.png", text);
    }, "image/png");
  }
  function analisiCard() {
    var gc = genreCover();
    var cv = document.createElement("canvas");
    cv.width = 1080;
    cv.height = 1350;
    var g = cv.getContext("2d");
    if (!g) return null;
    g.fillStyle = "#4C38D4";
    g.fillRect(0, 0, 1080, 1350);
    g.fillStyle = "#fff";
    g.font = "700 44px sans-serif";
    g.fillText("SensorLens", 80, 130);
    g.font = "800 72px sans-serif";
    g.fillText("Analisi del corredo", 80, 520);
    g.font = "600 48px sans-serif";
    g.fillText(gc.covered + " generi su 4 coperti", 80, 620);
    gc.items.forEach(function (it, i) {
      g.fillStyle = it.state === "off" ? "#C7BBFF" : "#ffffff";
      g.fillText((it.state === "off" ? "Scoperto: " : "Coperto: ") + it.t, 80, 740 + i * 70);
    });
    return cv;
  }
  function shareAnalisi() {
    var cv = analisiCard();
    var gc = genreCover();
    var text = "SensorLens, analisi del corredo: " + gc.covered + " generi su 4.\n" + APP_URL;
    if (!cv || !cv.toBlob) { deliverText(text); return; }
    cv.toBlob(function (blob) {
      if (!blob) { deliverText(text); return; }
      shareImage(blob, "sensorlens-analisi.png", text);
    }, "image/png");
  }
  function removeOwned(ref) {
    kit.owned = kit.owned.filter(function (r) { return !((ref.u && r.u === ref.u) || (ref.id && r.id === ref.id)); });
    if (ref.id) kit.manual = kit.manual.filter(function (m) { return m.id !== ref.id; });
    kit.example = false;
    save();
  }
  function closeSheet() {
    if (depth > 0) history.back();
    else { S.sheet = null; render(); }
  }
  function onClick(e) {
    var picked = importTarget(e.target);
    if (picked && nativeReadReady()) {
      e.preventDefault();
      startNativeRead(picked === "sl2-exif-file" ? "exif" : "kit");
      return;
    }
    var btn = e.target.closest("[data-act]");
    if (!btn || !root.contains(btn)) return;
    if ((btn.classList.contains("sl2-sheet") || btn.classList.contains("sl2-recap")) && e.target.closest("[data-stop]")) return;
    var act = btn.getAttribute("data-act");
    if (act === "tab") return goTab(btn.getAttribute("data-tab"));
    if (act === "open-exif") { S.exifErrors = []; openSheet("exif"); return; }
    if (act === "focus-q") {
      var query = document.getElementById("sl2-q");
      if (query) query.focus();
      return;
    }
    if (act === "back") {
      if (S.success) { closeSuccess(); return; }
      if (S.recap) { closeShare(); return; }
      if (depth > 0) history.back();
      else if (S.tab === "calcola" && S.step > 1) { S.step -= 1; replaceNav(); }
      else { S.step = 1; S.sheet = null; S.sub = null; S.guide = null; S.quiz = false; render(); }
      return;
    }
    if (act === "preset") {
      var picked = presetById(btn.getAttribute("data-preset") || "");
      S.presetId = picked ? picked.id : "";
      if (picked) {
        S.calc = { f1: picked.f1, f2: picked.f2, a1: picked.a1, lensU: null };
        S.handF = picked.f2;
        S.handA = picked.a1;
      }
      S.holdScroll = true;
      if (S.sheet === "presets") { closeSheet(); return; }
      render();
      return;
    }
    if (act === "hand-toggle") {
      if (S.handOpen) { S.handOpen = false; render(); return; }
      openHandFresh();
      render();
      return;
    }
    if (act === "hand-prefill") {
      var typed = freeQuery(S.q);
      if (typed) openHandFromFree(typed, typed.a == null);
      else { openHandFresh(); render(); }
      return;
    }
    if (act === "hand-go") {
      commitHandFields();
      ensureHand();
      if (S.presetId) {
        var going = presetById(S.presetId);
        if (going) S.calc = { f1: going.f1, f2: going.f2, a1: going.a1, lensU: null };
      } else {
        var lo = Number(S.calc && S.calc.f1);
        var hi = S.calc ? safeF2(lo, S.calc.f2) : Number(S.handF);
        var keepRange = S.calc && !S.calc.lensU && hi !== lo && Math.abs(Number(S.handF) - hi) < 0.05;
        S.calc = keepRange
          ? { f1: lo, f2: hi, a1: S.handA, lensU: null }
          : { f1: S.handF, f2: S.handF, a1: S.handA, lensU: null };
      }
      S.handOpen = true;
      S.handReturn = true;
      openStep2(kit.bodyId, null);
      return;
    }
    if (act === "preset-go") {
      var go = PRESETS.filter(function (x) { return x.id === S.presetId; })[0];
      if (go) usePreset(go);
      return;
    }
    if (act === "home-more") { S.homeLimit = 80; S.holdScroll = true; render(); return; }
    if (act === "home-wish") { S.tab = "corredo"; S.sub = "wish"; S.sheet = null; push(); render(); return; }
    if (act === "theme") {
      var th = btn.getAttribute("data-theme");
      if (th && th !== "light" && th !== "dark") return;
      if (!th) th = kit.theme === "dark" ? "light" : "dark";
      kit.theme = th;
      applyThemeColor(th);
      save();
      render();
      return;
    }
    if (act === "share-result") { shareResult(); return; }
    if (act === "body-clear") {
      clearActiveBody();
      S.sheet = null;
      render();
      return;
    }
    if (act === "gap-open") { openSheet("gap"); return; }
    if (act === "guide-acc") {
      var ai = Number(btn.getAttribute("data-i"));
      S.guideAcc = S.guideAcc === ai ? -1 : ai;
      S.holdScroll = true;
      render();
      return;
    }
    if (act === "guide-more") { S.guideMore = !S.guideMore; S.holdScroll = true; render(); return; }
    if (act === "bag-go") {
      var bagChosen = ownedLenses().filter(function (l) { return S.bagSel.indexOf(l.u || l.id) >= 0; });
      if (!bagChosen.length || bagChosen.some(function (l) { return !lensFits(l); })) return;
      S.sheet = null;
      S.tab = "corredo";
      S.sub = "bagok";
      push();
      render();
      return;
    }
    if (act === "bag-home") { S.sub = null; S.sheet = null; render(); return; }
    if (act === "quiz-guide") { S.quiz = false; S.tab = "guida"; S.guide = null; render(); return; }
    if (act === "quiz-share" || act === "quiz-recap") { openRecap("quiz"); return; }
    if (act === "bag-recap") { openRecap("bag"); return; }
    if (act === "recap-close" || act === "success-close") {
      if (act === "success-close") closeSuccess();
      else closeShare();
      return;
    }
    if (act === "recap-copy-text") { copyRecapText(); return; }
    if (act === "recap-copy-image") { copyRecapImage(); return; }
    if (act === "recap-more") { shareRecapOut(); return; }
    if (act === "share-close") { S.shareText = ""; render(); return; }
    if (act === "search-go") {
      e.preventDefault();
      goSearch();
      return;
    }
    if (act === "pick-lens") {
      pickLens(btn.getAttribute("data-u"));
      openStep2(kit.bodyId, null);
      return;
    }
    if (act === "resume" && kit.lastCalc) {
      S.calc = { f1: kit.lastCalc.f1, f2: kit.lastCalc.f2, a1: kit.lastCalc.a1, lensU: kit.lastCalc.lensU };
      var resumeBody = knownBody(kit.lastCalc.bodyId) ? kit.lastCalc.bodyId : (kit.lastCalc.sensorId ? null : (knownBody(kit.bodyId) ? kit.bodyId : null));
      var resumeSensor = resumeBody ? null : (kit.lastCalc.sensorId || null);
      openStep2(resumeBody, resumeSensor);
      return;
    }
    if (act === "body") {
      var picked = btn.getAttribute("data-id");
      if (!knownBody(picked)) return;
      applyBody(picked);
      save();
      closeSheet();
      return;
    }
    if (act === "body-open") {
      var infoId = btn.getAttribute("data-id");
      if (!knownBody(infoId)) return;
      S.bodyInfo = infoId;
      if (S.tab === "esplora" && !bodyOwned(infoId) && !bodyWished(infoId)) S.fromEsplora = "body:" + infoId;
      openSheet("bodyinfo");
      return;
    }
    if (act === "step2-cambia") {
      S.calcBodyId = null;
      S.calcSensorId = null;
      S.pickBody = null;
      S.pinBody = null;
      S.recallBody = null;
      S.recallSensor = null;
      S.sensor = null;
      S.step = 1;
      S.tab = "calcola";
      S.step2From = "";
      replaceNav();
      render();
      return;
    }
    if (act === "sc-mount") {
      S.scMount = btn.getAttribute("data-sys") || "";
      S.camQ = "";
      dropHiddenPick();
      render();
      return;
    }
    if (act === "recall") {
      if (btn.hasAttribute("disabled") || btn.getAttribute("data-recall") === "blocked") return;
      var recallSensor = btn.getAttribute("data-sensor");
      if (recallSensor && sensorById(recallSensor)) {
        S.sensor = sensorById(recallSensor);
        S.pickBody = null;
        render();
        return;
      }
      var recallId = btn.getAttribute("data-id");
      var recallCam = knownBody(recallId);
      if (!recallCam) return;
      var recallLens = currentLens();
      if (recallLens && !lensFits(recallLens, recallCam)) return;
      S.camQ = "";
      S.scMount = camSys(recallCam) || "";
      S.pickBody = recallId;
      S.sensor = null;
      render();
      return;
    }
    if (act === "scelta-pick") {
      var cid = btn.getAttribute("data-id");
      if (!knownBody(cid)) return;
      S.pickBody = cid;
      S.sensor = null;
      render();
      return;
    }
    if (act === "scelta-go") {
      var goLens = currentLens();
      dropHiddenPick();
      if (S.pickBody && knownBody(S.pickBody)) {
        var goCam = knownBody(S.pickBody);
        if (goLens && !lensFits(goLens, goCam)) {
          var alt = lensForCamera(goLens, goCam);
          if (!alt) return;
          S.calc.lensU = alt.u;
          S.calc.f1 = alt.f1;
          S.calc.f2 = alt.f2 || alt.f1;
          S.calc.a1 = alt.a1;
          goLens = alt;
        }
        S.calcBodyId = S.pickBody;
        S.calcSensorId = null;
        applyBody(S.pickBody);
        save();
      } else if (S.sensor && sensorById(S.sensor.id)) {
        if (goLens && !formatAcceptsMount(S.sensor, goLens.m)) return;
        S.calcBodyId = null;
        S.calcSensorId = S.sensor.id;
      } else return;
      S.pinBody = null;
      S.step = 3;
      rememberCalc();
      push();
      render();
      return;
    }
    if (act === "sensor") {
      S.sensor = SENSORS.filter(function (s) { return s.id === btn.getAttribute("data-id"); })[0] || null;
      S.pickBody = null;
      render();
      return;
    }
    if (act === "sheet") {
      S.q = "";
      S.camQ = "";
      S.exifErrors = [];
      var sname = btn.getAttribute("data-sheet");
      if (sname === "detail") S.detailU = btn.getAttribute("data-u");
      if (sname === "bag") { S.bagScn = S.bagScn || "ritstreet"; if (!S.bagSel.length) S.bagSel = bagAuto(S.bagScn); }
      if (sname === "swap") { S.simId = S.simId && knownBody(S.simId) ? S.simId : null; }
      if (sname === "add") { S.lastAdded = null; S.addMount = ""; }
      if (sname === "ol") S.olU = null;
      openSheet(sname);
      return;
    }
    if (act === "sheet-close" || act === "close-x") { closeSheet(); return; }
    if (act === "detail") {
      var du = btn.getAttribute("data-u") || btn.getAttribute("data-id");
      S.detailU = du;
      var dl = ownGet(lensByU, du);
      S.fromEsplora = S.tab === "esplora" && dl && !hasRef(kit.owned, dl) && !hasRef(kit.wish, dl) ? du : S.fromEsplora;
      openSheet("detail");
      return;
    }
    if (act === "ol-open") {
      S.olU = btn.getAttribute("data-u") || null;
      openSheet("ol");
      return;
    }
    if (act === "add-owned") {
      if (S.success) return;
      addOwned(refFrom(btn));
      S.tab = "corredo";
      S.sub = "owned";
      S.sheet = null;
      S.fromEsplora = null;
      replaceNav();
      showSuccess("add-owned");
      return;
    }
    if (act === "add-wish") { addWish(btn.getAttribute("data-u")); S.fromEsplora = null; S.sheet = null; S.tab = "corredo"; S.sub = "wish"; settle(); return; }
    if (act === "dock-own") {
      if (S.success) return;
      var dockFrom = S.fromEsplora || "";
      if (String(dockFrom).indexOf("body:") === 0) {
        var dockOwn = addOwnedBody(dockFrom.slice(5));
        if (dockOwn === "full") { showToast("Lista piena: massimo 40 corpi"); return; }
        if (dockOwn === "noop") { /* already saved: same path as a lens */ }
        else if (dockOwn !== "added") return;
      } else if (dockFrom) addOwned({ u: dockFrom });
      S.tab = "corredo";
      S.sub = "owned";
      S.sheet = null;
      S.fromEsplora = null;
      replaceNav();
      showSuccess("dock-own");
      return;
    }
    if (act === "dock-wish") {
      var dockWishFrom = S.fromEsplora || "";
      if (String(dockWishFrom).indexOf("body:") === 0) {
        var dockWish = addWishBody(dockWishFrom.slice(5));
        if (dockWish === "full") { showToast("Lista piena: massimo 40 corpi"); return; }
        if (dockWish !== "added" && dockWish !== "noop") return;
      } else if (dockWishFrom) addWish(dockWishFrom);
      S.fromEsplora = null;
      S.sub = "wish";
      settle();
      return;
    }
    if (act === "remove-owned") {
      removeOwned(refFrom(btn) || {});
      S.sheet = null;
      settle();
      return;
    }
    if (act === "bought") {
      if (S.success) return;
      var u = btn.getAttribute("data-u");
      kit.wish = kit.wish.filter(function (r) { return r.u !== u; });
      if (!hasRef(kit.owned, { u: u })) kit.owned.push({ u: u });
      kit.example = false;
      save();
      S.tab = "corredo";
      S.sub = "owned";
      S.sheet = null;
      S.fromEsplora = null;
      replaceNav();
      showSuccess("bought");
      return;
    }
    if (act === "view") { S.sub = btn.getAttribute("data-view") === "wish" ? "wish" : null; render(); return; }
    if (act === "to-wish") { S.sheet = null; S.tab = "corredo"; S.sub = "wish"; settle(); return; }
    if (act === "analisi") { S.sub = "analisi"; S.simLens = null; S.copied = ""; push(); render(); return; }
    if (act === "sim-lens") { var sl = btn.getAttribute("data-u"); S.simLens = S.simLens === sl ? null : sl; render(); return; }
    if (act === "analisi-share") { shareAnalisi(); return; }
    if (act === "genre") {
      if (S.q) return;
      var g = btn.getAttribute("data-genre");
      S.genre = S.genre === g ? "" : g;
      S.limit = 8;
      render();
      return;
    }
    if (act === "prime") {
      var pv = btn.getAttribute("data-prime") || "";
      S.prime = S.prime === pv ? "" : pv;
      S.limit = 8;
      render();
      return;
    }
    if (act === "band") { var bv = btn.getAttribute("data-band"); S.band = S.band === bv ? "" : bv; S.limit = 8; render(); return; }
    if (act === "fsys") { S.mountSys = btn.getAttribute("data-sys"); S.mountOn = true; S.limit = 8; render(); return; }
    if (act === "catalog") {
      var cat = btn.getAttribute("data-cat");
      if (cat !== "lenses" && cat !== "bodies") return;
      if (S.catalog === cat) return;
      S.catalog = cat;
      S.limit = 8;
      S.genre = "";
      render();
      return;
    }
    if (act === "b-mount") {
      var bsys = btn.getAttribute("data-sys") || "";
      S.bodyMount = S.bodyMount === bsys ? "" : bsys;
      S.limit = 8;
      render();
      return;
    }
    if (act === "b-brand") {
      var brand = btn.getAttribute("data-brand") || "";
      S.bodyBrand = S.bodyBrand === brand ? "" : brand;
      S.limit = 8;
      render();
      return;
    }
    if (act === "b-format") {
      var fmt = btn.getAttribute("data-fmt") || "";
      S.bodyFormat = S.bodyFormat === fmt ? "" : fmt;
      S.limit = 8;
      render();
      return;
    }
    if (act === "body-add") {
      if (S.success) return;
      var addBodyId = btn.getAttribute("data-id") || S.bodyInfo;
      var addBodyRes = addOwnedBody(addBodyId);
      if (addBodyRes === "full") { showToast("Lista piena: massimo 40 corpi"); return; }
      if (addBodyRes !== "added" && addBodyRes !== "noop") return;
      S.tab = "corredo";
      S.sub = "owned";
      S.sheet = null;
      S.fromEsplora = null;
      replaceNav();
      showSuccess("add-body");
      return;
    }
    if (act === "body-wish") {
      var wishBodyId = btn.getAttribute("data-id") || S.bodyInfo;
      var wishBodyRes = addWishBody(wishBodyId);
      if (wishBodyRes === "full") { showToast("Lista piena: massimo 40 corpi"); return; }
      if (wishBodyRes !== "added" && wishBodyRes !== "noop") return;
      S.fromEsplora = null;
      S.sheet = null;
      S.tab = "corredo";
      S.sub = "wish";
      settle();
      return;
    }
    if (act === "body-unwish") {
      unwishBody(btn.getAttribute("data-id") || S.bodyInfo);
      S.sheet = null;
      showToast("Tolto dalla wishlist");
      return;
    }
    if (act === "body-remove" || act === "body-delete") {
      var dropId = act === "body-delete" ? (body() && body().id) : (btn.getAttribute("data-id") || S.bodyInfo);
      if (dropId) removeBody(dropId);
      S.sheet = null;
      showToast("Tolto dal corredo");
      return;
    }
    if (act === "bought-body") {
      if (S.success) return;
      var boughtId = btn.getAttribute("data-id") || S.bodyInfo;
      var boughtRes = boughtBody(boughtId);
      if (boughtRes === "full") { showToast("Lista piena: massimo 40 corpi"); return; }
      if (boughtRes !== "added") return;
      S.tab = "corredo";
      S.sub = "owned";
      S.sheet = null;
      S.fromEsplora = null;
      replaceNav();
      showSuccess("bought");
      return;
    }
    if (act === "body-simula") {
      var simBodyId = btn.getAttribute("data-id") || S.bodyInfo;
      if (!knownBody(simBodyId)) return;
      S.simId = simBodyId;
      openSheet("swap");
      return;
    }
    if (act === "bodies-add") {
      S.catalog = "bodies";
      S.limit = 8;
      S.genre = "";
      if (S.tab === "esplora" && !S.sheet && !S.sub) render();
      else goTab("esplora");
      return;
    }
    if (act === "cta-open") {
      var ctaKind = btn.getAttribute("data-kind");
      var ctaId = btn.getAttribute("data-id");
      if (ctaKind === "lens") {
        S.detailU = ctaId;
        openSheet("detail");
      } else if (ctaKind === "body" && knownBody(ctaId)) {
        S.bodyInfo = ctaId;
        openSheet("bodyinfo");
      }
      return;
    }
    if (act === "cta-wish") {
      var wishKind = btn.getAttribute("data-kind");
      var wishId = btn.getAttribute("data-id");
      if (wishKind === "body") {
        var wishRes = addWishBody(wishId);
        if (wishRes === "full") { showToast("Lista piena: massimo 40 corpi"); return; }
        if (wishRes === "added") showToast("Aggiunto alla wishlist");
        else render();
        return;
      }
      var wishLens = ownGet(lensByU, wishId);
      if (!wishLens || hasRef(kit.owned, wishLens) || hasRef(kit.wish, wishLens)) { render(); return; }
      addWish(wishId);
      showToast("Aggiunto alla wishlist");
      return;
    }
    if (act === "body-use") {
      var useId = btn.getAttribute("data-id");
      if (!knownBody(useId)) return;
      applyBody(useId);
      save();
      showToast(shortName(knownBody(useId)) + " è il corpo attivo");
      return;
    }
    if (act === "filters-reset") {
      if (S.catalog === "bodies") {
        if (!bodyFiltersDirty()) return;
        S.bodyMount = "";
        S.bodyBrand = "";
        S.bodyFormat = "";
      } else {
        if (!lensFiltersDirty()) return;
        S.prime = "";
        S.band = "";
        S.olOnly = false;
        S.genre = "";
        S.mountSys = "";
        S.mountOn = false;
      }
      S.limit = 8;
      showToast("Filtri azzerati");
      return;
    }
    if (act === "mount-toggle") { S.mountOn = !S.mountOn; render(); return; }
    if (act === "ol-toggle") { S.olOnly = !S.olOnly; render(); return; }
    if (act === "more") { S.limit = 80; render(); return; }
    if (act === "wishbar") { kit.showWish = !kit.showWish; save(); render(); return; }
    if (act === "add-mount") { S.addMount = btn.getAttribute("data-sys"); S.q = ""; render(); return; }
    if (act === "quick-add") {
      var qu = btn.getAttribute("data-u");
      var ql = ownGet(lensByU, qu);
      if (!ql) return;
      if (hasRef(kit.owned, ql)) { removeOwned({ u: qu }); S.lastAdded = null; }
      else { addOwned({ u: qu }); S.lastAdded = { u: qu }; }
      render();
      return;
    }
    if (act === "undo-add") {
      if (S.lastAdded) removeOwned(S.lastAdded);
      S.lastAdded = null;
      render();
      return;
    }
    if (act === "add-manual") {
      var mm = parseFloat(String((document.getElementById("sl2-mm") || {}).value || "").replace(",", "."));
      var ap = parseFloat(String((document.getElementById("sl2-f") || {}).value || "").replace(",", ".").replace(/^f\/?/i, ""));
      if (!(mm > 0) || !(ap > 0)) return;
      var id = "m-" + Math.random().toString(36).slice(2, 8);
      var mn = (mounts() || [""])[0] || "";
      kit.manual.push({ id: id, name: Math.round(mm) + " mm " + L.formatF(ap), f1: mm, f2: mm, a1: ap, mount: mn });
      kit.owned.push({ id: id });
      kit.example = false;
      save();
      S.lastAdded = { id: id };
      render();
      return;
    }
    if (act === "sim-pick") { S.simId = btn.getAttribute("data-id"); render(); return; }
    if (act === "sim-apply") {
      var simNow = knownBody(S.simId) || simBody();
      if (!simNow) return;
      applyBody(simNow.id);
      S.notice = simNow.n + " è il corpo attivo";
      save();
      S.sheet = null;
      S.tab = "corredo";
      S.sub = null;
      settle();
      return;
    }
    if (act === "bag") {
      var key = btn.getAttribute("data-key");
      var at = S.bagSel.indexOf(key);
      if (at >= 0) S.bagSel.splice(at, 1);
      else S.bagSel.push(key);
      render();
      return;
    }
    if (act === "bag-share") {
      var pickd = ownedLenses().filter(function (l) { return S.bagSel.indexOf(l.u || l.id) >= 0; });
      if (!pickd.length) return;
      var bt = "Borsa del giorno (SensorLens)\n" + pickd.map(function (l) { return shortLens(l) + ": " + eqParts(l).eq + " " + eqParts(l).ap; }).join("\n") + "\n" + APP_URL;
      shareText(bt);
      return;
    }
    if (act === "bag-scn") { S.bagScn = btn.getAttribute("data-scn"); S.bagSel = bagAuto(S.bagScn); render(); return; }
    if (act === "bag-add") {
      var bk = btn.getAttribute("data-key");
      S.bagSel = [bk];
      S.bagScn = "";
      S.q = "";
      S.camQ = "";
      openSheet("bag");
      return;
    }
    if (act === "example") { loadExample(); return; }
    if (act === "export-unreadable") { exportUnreadable(); return; }
    if (act === "restart-hold") { pendingImport = null; S.holdAsk = "restart"; render(); return; }
    if (act === "hold-no") { pendingImport = null; pendingExtra = null; pendingBodies = null; S.holdAsk = ""; render(); return; }
    if (act === "hold-yes") {
      if (S.holdAsk === "import" && pendingImport) { applyImport(pendingImport); return; }
      resetKit(true);
      return;
    }
    if (act === "reset") {
      if (holdStores && !copyIsSafe()) { pendingImport = null; S.holdAsk = "reset"; S.sheet = null; render(); return; }
      resetKit();
      return;
    }
    if (act === "guide") {
      var gid = btn.getAttribute("data-guide");
      if (kit.guideRead.indexOf(gid) < 0) { kit.guideRead.push(gid); save(); }
      S.guide = gid;
      S.tab = "guida";
      S.quiz = false;
      push();
      render();
      return;
    }
    if (act === "guide-lens") {
      var glens = resolve(refFrom(btn));
      if (!glens) return;
      S.calc = { f1: glens.f1, f2: glens.f2 || glens.f1, a1: glens.a1, lensU: glens.u || null };
      openStep2(kit.bodyId, null, "guida");
      return;
    }
    if (act === "guide-search") { S.gsearch = !S.gsearch; if (!S.gsearch) S.gq = ""; render(); var gi = document.getElementById("sl2-gq"); if (gi) gi.focus(); return; }
    if (act === "quiz-start") {
      S.quizIds = drawQuiz();
      S.quizLog = [];
      S.quiz = true;
      S.quizStep = 0;
      S.quizScore = 0;
      S.quizPick = -1;
      S.tab = "guida";
      push();
      render();
      return;
    }
    if (act === "quiz-pick") {
      if (S.quizPick >= 0) return;
      var item = quizRound()[S.quizStep];
      if (!item) return;
      var pick = Number(btn.getAttribute("data-i"));
      S.quizPick = pick;
      var ok = pick === item.a;
      if (ok) S.quizScore += 1;
      S.quizLog.push({ id: item.id, pick: pick, ok: ok });
      render();
      return;
    }
    if (act === "quiz-next") { S.quizStep += 1; S.quizPick = -1; render(); return; }
    if (act === "copy-prompt") {
      deliverText(L.EXIF_PROMPT, function () { S.copied = "1"; render(); });
      return;
    }
    if (act === "exif-info") { S.exifInfo = !S.exifInfo; render(); return; }
    if (act === "exif-pick") {
      if (startNativeRead("exif")) return;
      var fi = document.getElementById("sl2-exif-file");
      if (fi) fi.click();
      return;
    }
    if (act === "copy-backup") {
      var raw = holdStores && heldRaw ? heldRaw : backupJson();
      deliverText(raw, function () {
        S.copied = "json";
        render();
        setTimeout(function () {
          if (S.copied === "json") { S.copied = ""; render(); }
        }, 1600);
      });
      return;
    }
    if (act === "save-backup") {
      var saved = holdStores && heldRaw ? heldRaw : backupJson();
      downloadText(saved, backupFileName());
      return;
    }
    if (act === "ignore") {
      var idx = Number(btn.getAttribute("data-i"));
      if (S.exifDraft && S.exifDraft.lenses[idx]) S.exifDraft.lenses[idx].ignored = true;
      render();
      return;
    }
    if (act === "exif-save") { finishExif(); return; }
    if (act === "share-profile") { shareProfile(); }
  }
  var drag = null;
  function pointY(e) {
    if (e.clientY != null && e.pointerType !== undefined) return e.clientY;
    if (e.touches && e.touches[0]) return e.touches[0].clientY;
    if (e.clientY != null) return e.clientY;
    return null;
  }
  function onPointerDown(e) {
    if (e.button != null && e.button !== 0) return;
    var t = e.target.closest && e.target.closest(".sl2-grip, .sl2-bar, .shh, .fh");
    if (!t || !t.closest(".sl2-sheet")) { return; }
    var y = pointY(e);
    if (y == null) return;
    drag = { y: y, dy: 0, on: false, panel: t.closest(".sl2-panel"), lastY: y, lastT: Date.now(), vy: 0, id: e.pointerId };
  }
  function onPointerMove(e) {
    if (!drag || (e.pointerId != null && drag.id != null && e.pointerId !== drag.id)) return;
    var y = pointY(e);
    if (y == null) return;
    var now = Date.now();
    drag.vy = (y - drag.lastY) / Math.max(1, now - drag.lastT);
    drag.lastY = y;
    drag.lastT = now;
    drag.dy = Math.max(0, y - drag.y);
    if (!drag.on && drag.dy < 8) return;
    drag.on = true;
    if (e.cancelable) e.preventDefault();
    if (drag.panel) {
      drag.panel.style.transition = "none";
      drag.panel.style.transform = "translateY(" + drag.dy + "px)";
    }
  }
  function onPointerUp(e) {
    if (!drag || (e && e.pointerId != null && drag.id != null && e.pointerId !== drag.id)) return;
    var d = drag;
    drag = null;
    if (!d.on || !d.panel) return;
    if (d.dy > 120 || (d.vy > 0.6 && d.dy > 40)) closeSheet();
    else {
      d.panel.style.transition = "transform .22s ease";
      d.panel.style.transform = "";
    }
  }
  function onInput(e) {
    var el = e.target;
    if (!el || !root.contains(el)) return;
    if (el.getAttribute && el.getAttribute("data-target")) {
      if (!FEATURES.priceTargets) return;
      var tu = el.getAttribute("data-target");
      var tv = parseInt(String(el.value || "").replace(/[^0-9]/g, "").slice(0, 6), 10);
      var ex = loadExtra();
      if (tv > 0 && ownGet(lensByU, tu)) ex.targets[tu] = tv;
      else delete ex.targets[tu];
      saveExtra();
      return;
    }
    if (el.id === "sl2-hand-f" || el.id === "sl2-hand-a") {
      var num = parseHandField(el.value);
      if (num == null) return;
      var focalField = el.id === "sl2-hand-f";
      var over = focalField ? num > HAND_F_MAX : num > HAND_A_MAX;
      var under = focalField ? num < HAND_F_MIN : num < HAND_A_MIN;
      if (under && !over) return;
      var hadPreset = !!S.presetId;
      adoptHand(focalField ? num : S.handF, focalField ? S.handA : num, true);
      if (over && document.activeElement === el) el.value = focalField ? handShownF(S.handF) : handShownA(S.handA);
      paintHand();
      if (hadPreset && !S.presetId) syncPresetChrome();
      return;
    }
    if (el.id === "sl2-q" || el.id === "sl2-find" || el.id === "sl2-add") S.q = el.value;
    if (el.id === "sl2-cam" || el.id === "sl2-bodyq" || el.id === "sl2-simq") S.camQ = el.value;
    if (el.id === "sl2-cam") dropHiddenPick();
    if (el.id === "sl2-gq") S.gq = el.value;
    if (el.id === "sl2-q" || el.id === "sl2-find" || el.id === "sl2-add" || el.id === "sl2-cam" || el.id === "sl2-bodyq" || el.id === "sl2-simq" || el.id === "sl2-gq") schedule();
  }
  function onChange(e) {
    var el = e.target;
    if (!el || !root.contains(el)) return;
    if (el.id === "sl2-exif-file") {
      readFile(el.files && el.files[0], function (text) {
        applyExifText(text, "");
      });
      return;
    }
    if (el.id === "sl2-kit-file") {
      readFile(el.files && el.files[0], function (text) {
        applyKitText(text, "");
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
  var SUCCESS_COPY = {
    bought: ["Complimenti per il nuovo acquisto!", "Non dirlo a tua moglie o a tuo marito 😉"],
    "add-owned": ["Aggiunto al corredo!", "Un obiettivo in più. La borsa non è mai abbastanza grande, vero?"],
    "dock-own": ["Già nel tuo corredo!", "Lo sapevo che l'avevi già. Segnato, e un acquisto risparmiato."],
    "add-body": ["Aggiunto al corredo!", "Un corpo in più. Il portafoglio non ha commentato."]
  };
  function showSuccess(kind) {
    var copy = SUCCESS_COPY[kind];
    if (!copy || S.success) return;
    S.success = { kind: kind, title: copy[0], line: copy[1] };
    clearTimeout(successTimer);
    successTimer = setTimeout(function () { closeSuccess(); }, 4000);
    push();
    render();
  }
  function closeSuccess() {
    clearTimeout(successTimer);
    successTimer = 0;
    if (!S.success) return;
    focusAfter = "corredo";
    if (depth > 0) history.back();
    else { S.success = null; render(); }
  }
  function successOverlay() {
    if (!S.success) return "";
    return '<div class="sl2-success" role="dialog" aria-modal="true" aria-labelledby="sl2-success-title" data-success="' + esc(S.success.kind) + '"><div class="card"><h2 id="sl2-success-title">' + esc(S.success.title) + '</h2><p role="status">' + esc(S.success.line) + '</p><button type="button" class="cta" data-act="success-close">Torna al corredo</button></div></div>';
  }
  function bagShareText() {
    var pickd = ownedLenses().filter(function (l) { return S.bagSel.indexOf(l.u || l.id) >= 0; });
    var b = body();
    return "Borsa del giorno (SensorLens)" + (b ? " su " + b.n : "") + "\n" + pickd.map(function (l) {
      var p = eqParts(l);
      return shortLens(l) + ": " + p.eq + " " + p.ap;
    }).join("\n") + "\n" + SHARE_CTA + "\n" + APP_URL;
  }
  function recapCard(kind) {
    var cv = document.createElement("canvas");
    cv.width = 1080;
    cv.height = 1350;
    var g = cv.getContext("2d");
    if (!g) return null;
    var grad = g.createLinearGradient(0, 0, 1080, 1350);
    grad.addColorStop(0, "#4C38D4");
    grad.addColorStop(1, "#6D3AED");
    g.fillStyle = grad;
    g.fillRect(0, 0, 1080, 1350);
    g.fillStyle = "#ffffff";
    g.font = "700 54px sans-serif";
    g.fillText("SensorLens", 80, 140);
    g.font = "600 36px sans-serif";
    if (kind === "quiz") {
      var round = quizRound();
      g.fillText(S.quizScore + " su " + round.length, 80, 480);
      g.font = "700 48px sans-serif";
      wrapFill(g, quizVerdict(S.quizScore, round.length), 80, 560, 920, 64);
    } else {
      var cam = body();
      g.fillText(cam ? cam.n : "Borsa del giorno", 80, 280);
      var y = 380;
      ownedLenses().filter(function (l) { return S.bagSel.indexOf(l.u || l.id) >= 0; }).forEach(function (l) {
        var p = eqParts(l);
        g.font = "600 32px sans-serif";
        g.fillText(shortLens(l) + "   " + p.eq + "   " + p.ap, 80, y);
        y += 52;
      });
    }
    g.font = "600 32px sans-serif";
    g.fillStyle = "#EDE7FF";
    g.fillText("Scarica SensorLens", 80, 1240);
    return cv;
  }
  function wrapFill(g, text, x, y, max, lh) {
    var line = "";
    String(text || "").split(" ").forEach(function (w) {
      var test = line ? line + " " + w : w;
      if (g.measureText(test).width > max && line) { g.fillText(line, x, y); line = w; y += lh; }
      else line = test;
    });
    if (line) g.fillText(line, x, y);
  }
  function openRecap(kind) {
    S.recap = { kind: kind, ready: false, mode: "download" };
    push();
    render();
    var cv = recapCard(kind);
    if (!cv || !cv.toBlob) return;
    var dataUrl = "";
    try { dataUrl = cv.toDataURL("image/png"); } catch (e1) { dataUrl = ""; }
    cv.toBlob(function (blob) {
      if (!S.recap || S.recap.kind !== kind || !blob) return;
      if (recapUrl) URL.revokeObjectURL(recapUrl);
      recapUrl = URL.createObjectURL(blob);
      recapData = dataUrl.indexOf("data:image/") === 0 ? dataUrl : "";
      var file = null;
      try { file = new File([blob], "sensorlens.png", { type: "image/png" }); } catch (e) { file = null; }
      var mode = "download";
      try {
        if (window.isSecureContext && file && navigator.canShare && navigator.canShare({ files: [file] }) && navigator.share) mode = "file";
        else if (window.isSecureContext && navigator.share) mode = "text";
      } catch (e2) { mode = "download"; }
      S.recap.blob = blob;
      S.recap.file = file;
      S.recap.mode = mode;
      S.recap.ready = true;
      render();
    }, "image/png");
  }
  function closeShare() {
    if (!S.recap) return;
    if (depth > 0) history.back();
    else { S.recap = null; render(); }
  }
  function recapOverlay() {
    if (!S.recap) return "";
    var ready = !!S.recap.ready;
    var img = recapData && ready ? '<img alt="Anteprima della card" src="' + recapData + '" data-recap-img="1">' : "";
    var hold = window.isSecureContext ? "" : '<p data-recap-hold="1">Tieni premuto sull\'immagine per salvarla</p>';
    var third = S.recap.mode === "download" ? "Scarica immagine" : "Altre app...";
    return '<div class="sl2-recap" role="dialog" aria-modal="true" aria-labelledby="sl2-recap-title" data-act="recap-close"><div class="panel" data-stop="1"><h2 id="sl2-recap-title">Condividi</h2>' +
      img + hold +
      '<button type="button" class="cta" data-act="recap-copy-text"' + (ready ? "" : " disabled") + ">Copia testo</button>" +
      '<button type="button" class="cta ghost" data-act="recap-copy-image"' + (ready ? "" : " disabled") + ">" + (ready ? "Copia immagine" : "Preparo l'immagine") + "</button>" +
      '<button type="button" class="cta ghost" data-act="recap-more"' + (ready ? "" : " disabled") + ">" + third + "</button>" +
      '<button type="button" class="cta ghost" data-act="recap-close">Chiudi</button></div></div>';
  }
  function copyPlain(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    var ok = false;
    try { area.focus(); area.select(); ok = document.execCommand("copy"); } catch (e) { ok = false; }
    area.remove();
    return !!ok;
  }
  function copyRecapText() {
    if (!S.recap || !S.recap.ready) return;
    var text = S.recap.kind === "quiz" ? quizShareText() : bagShareText();
    var copied = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        var pending = navigator.clipboard.writeText(text);
        copied = true;
        if (pending && pending.catch) pending.catch(function () { copyPlain(text); });
      } catch (e) { copied = false; }
    }
    if (!copied && !copyPlain(text)) S.shareText = text;
    var back = document.querySelector("[data-act='recap-copy-text']");
    if (back) back.focus();
    showToast("Copiato negli appunti");
  }
  function copyRecapImage() {
    if (!S.recap || !S.recap.blob) return;
    var blob = S.recap.blob;
    if (navigator.clipboard && window.ClipboardItem && navigator.clipboard.write) {
      try {
        var item = new ClipboardItem({ "image/png": Promise.resolve(blob) });
        var pending = navigator.clipboard.write([item]);
        if (pending && pending.then) pending.then(function () { showToast("Immagine copiata"); }, function () { showToast("Immagine pronta"); });
        else showToast("Immagine copiata");
        return;
      } catch (e) {}
    }
    showToast("Immagine pronta");
  }
  function shareRecapOut() {
    if (!S.recap || !S.recap.ready) return;
    var mode = S.recap.mode;
    var text = S.recap.kind === "quiz" ? quizShareText() : bagShareText();
    if (mode === "file" && S.recap.file && navigator.share) {
      var pending = null;
      try { pending = navigator.share({ files: [S.recap.file], title: "SensorLens", text: text }); }
      catch (err) { if (!(err && err.name === "AbortError")) closeShare(); return; }
      if (pending && pending.then) pending.then(function () { closeShare(); }, function (err) { if (!(err && err.name === "AbortError")) closeShare(); });
      return;
    }
    if (mode === "text" && navigator.share) {
      var pendingText = null;
      try { pendingText = navigator.share({ title: "SensorLens", text: text }); }
      catch (err2) { if (!(err2 && err2.name === "AbortError")) closeShare(); return; }
      if (pendingText && pendingText.then) pendingText.then(function () { closeShare(); }, function (err) { if (!(err && err.name === "AbortError")) closeShare(); });
      return;
    }
    try {
      var a = document.createElement("a");
      a.href = recapUrl;
      a.download = "sensorlens.png";
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (e) {}
    closeShare();
  }
  function shareLensLabel() {
    var lens = currentLens();
    if (!lens) {
      var hi = safeF2(S.calc.f1, S.calc.f2);
      var focal = Math.round(Number(S.calc.f1)) === Math.round(hi) ? Math.round(Number(S.calc.f1)) + " mm" : Math.round(Number(S.calc.f1)) + "-" + Math.round(hi) + " mm";
      return focal + " " + L.formatF(S.calc.a1);
    }
    var name = shortLens(lens);
    var cut = name.match(/^(.*?\bf\/?\s*\d+(?:[.,]\d+)?(?:\s*-\s*\d+(?:[.,]\d+)?)?)/i);
    if (cut && cut[1].trim().length >= 3) return cut[1].trim();
    return name;
  }
  function resultShareSentence() {
    var cam = calcCam();
    var fmt = calcFormat();
    var n = resultNumbers();
    var who = cam ? cam.n : (fmt ? fmt.name : "full frame");
    var focal = Math.round(n.f1) === Math.round(n.f2) ? L.formatMm(n.f1) : Math.round(n.f1) + "-" + Math.round(n.f2) + " mm";
    var tail = " su " + who + " corrisponde a un " + focal + " " + L.formatF(n.a) + " su full frame.";
    if (!currentLens()) return "La focale " + shareLensLabel() + tail;
    return "L'obiettivo " + shareLensLabel() + tail;
  }
  function shareResult() {
    var text = resultShareSentence() + "\n" + SHARE_CTA + "\n" + APP_URL;
    shareText(text);
  }
  function loadExample() {
    var examples = [
      { id: "sony-a6700", mount: "Sony FE", owned: ["sony-fe-24mm-f1-4-gm", "sony-fe-35mm-f1-4-gm", "sony-fe-85mm-f1-4-gm-ii"], wish: ["viltrox-af-16mm-f1-8", "sony-fe-70-200mm-f4-g-oss"] },
      { id: "fujifilm-x-e5", mount: "Fujifilm X", owned: ["fujifilm-xf-23mm-f2-r-wr", "fujifilm-xf-35mm-f1-4-r", "fujifilm-xf-56mm-f1-2-r"], wish: ["fujifilm-xf-16mm-f1-4-r-wr", "fujifilm-xf-50-140mm-f2-8-r-lm-ois-wr"] },
      { id: "canon-eos-r6", mount: "Canon RF", owned: ["canon-rf-35mm-f1-8-macro-is-stm", "canon-rf-50mm-f1-8-stm", "canon-rf-85mm-f2-macro-is-stm"], wish: ["canon-rf-16mm-f2-8-stm", "canon-rf-70-200mm-f4-l-is-usm"] },
      { id: "nikon-z6", mount: "Nikon Z", owned: ["nikon-z-40mm-f2", "nikon-z-50mm-f1-8-s", "nikon-z-85mm-f1-8-s"], wish: ["nikon-z-20mm-f1-8-s", "nikon-z-70-200mm-f2-8-vr-s"] },
      { id: "olympus-om-5", mount: "Micro 4/3", owned: ["olympus-m-zuiko-digital-17mm-f1-8", "olympus-m-zuiko-digital-25mm-f1-8"], wish: ["olympus-m-zuiko-digital-ed-12mm-f2", "om-system-m-zuiko-ed-40-150mm-f2-8-pro"] },
      { id: "sony-a7-iv", mount: "Sony FE", owned: ["sony-fe-35mm-f1-4-gm", "sony-fe-85mm-f1-4-gm-ii"], wish: ["sony-fe-20mm-f1-8-g", "sony-fe-70-200mm-f4-g-oss"] }
    ];
    var known = examples.filter(function (ex) { return knownBody(ex.id); });
    var extra = loadExtra();
    var ids = known.map(function (ex) { return ex.id; });
    var order = (extra.exampleOrder || []).filter(function (id) { return ids.indexOf(id) >= 0; });
    if (order.length !== ids.length) {
      order = ids.slice();
      for (var i = order.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = order[i];
        order[i] = order[j];
        order[j] = tmp;
      }
    }
    var at = order.indexOf(extra.lastExample);
    var pick = known.filter(function (ex) { return ex.id === order[(at + 1) % order.length]; })[0] || known[0];
    extra.exampleOrder = order;
    extra.lastExample = pick.id;
    function u(slug, mount) {
      var lens = lenses.filter(function (l) { return L.slugOf(l.u) === slug && l.m === mount; })[0];
      return lens ? lens.u : "";
    }
    var theme = kit.theme === "dark" ? "dark" : "light";
    kit = L.emptyKit();
    kit.theme = theme;
    kit.example = true;
    kit.bodyId = knownBody(pick.id) ? pick.id : null;
    pick.owned.forEach(function (slug) { var id = u(slug, pick.mount); if (id) kit.owned.push({ u: id }); });
    pick.wish.forEach(function (slug) { var id = u(slug, pick.mount); if (id) kit.wish.push({ u: id }); });
    saveExtra();
    save();
    S.tab = "corredo";
    S.sheet = null;
    render();
  }

  var catMeta = { lens: { upd: "", n: 0 }, cam: { upd: "", n: 0 } };
  var pendingLens = null;
  var pendingCam = null;
  var applyingCat = false;
  function ingestLenses(db) {
    var next = (db && db.lenses) || [];
    var map = Object.create(null);
    next.forEach(function (lens) {
      if (lens && typeof lens.u === "string" && lens.u !== "__proto__") map[lens.u] = lens;
    });
    lenses = next;
    lensByU = map;
    catMeta.lens = { upd: db && typeof db.updated_at === "string" ? db.updated_at : "", n: next.length };
  }
  function ingestCameras(db) {
    var raw = (db && db.cameras) || [];
    var next = raw.filter(function (c) {
      return c && c.st === "ok" && c.sw && c.sh && typeof c.id === "string" && typeof c.n === "string";
    });
    var map = Object.create(null);
    next.forEach(function (c) {
      if (/^[a-z0-9-]{1,60}$/.test(c.id)) map[c.id] = c;
    });
    cameras = next;
    camById = map;
    catMeta.cam = { upd: db && typeof db.updated_at === "string" ? db.updated_at : "", n: raw.length };
  }
  function stampMs(s) {
    if (typeof s !== "string" || !s) return NaN;
    return Date.parse(s);
  }
  function acceptLenses(d) {
    if (!d || !Array.isArray(d.lenses) || d.lenses.length < 100) return false;
    var upd = typeof d.updated_at === "string" ? d.updated_at : "";
    if (upd === catMeta.lens.upd && d.lenses.length === catMeta.lens.n) return false;
    var a = stampMs(catMeta.lens.upd);
    var b = stampMs(upd);
    if (a === a && b === b && b < a) return false;
    return true;
  }
  function acceptCameras(d) {
    if (!d || !Array.isArray(d.cameras) || d.cameras.length < 20) return false;
    var upd = typeof d.updated_at === "string" ? d.updated_at : "";
    if (upd === catMeta.cam.upd) return false;
    var a = stampMs(catMeta.cam.upd);
    var b = stampMs(upd);
    if (a === a && b === b && b < a) return false;
    return true;
  }
  function catalogueIdle() {
    var ae = document.activeElement;
    var handFocus = !!(ae && (ae.id === "sl2-hand-f" || ae.id === "sl2-hand-a"));
    return !S.sheet && !S.quiz && !S.success && !S.recap && !S.shareText && !S.holdAsk &&
      !S.handOpen && handDrag === null && S.sub !== "match" && !handFocus &&
      !(S.tab === "calcola" && S.step >= 2);
  }
  function applyPending() {
    if (applyingCat) return;
    if (!pendingLens && !pendingCam) return;
    if (!catalogueIdle()) return;
    applyingCat = true;
    var lensDoc = pendingLens;
    var camDoc = pendingCam;
    pendingLens = null;
    pendingCam = null;
    if (lensDoc) ingestLenses(lensDoc);
    if (camDoc) ingestCameras(camDoc);
    if (kit && kit.bodyId && !knownBody(kit.bodyId)) kit.bodyId = null;
    if (S.calc && S.calc.lensU && !lensByU[S.calc.lensU]) S.calc.lensU = null;
    S.holdScroll = true;
    render();
    applyingCat = false;
  }
  function takeCatalogue(item) {
    if (!item || !item.body) return;
    if (item.file === "lenses") {
      if (acceptLenses(item.body)) pendingLens = item.body;
    } else if (item.file === "cameras") {
      if (acceptCameras(item.body)) pendingCam = item.body;
    }
  }
  function bindCatalogue() {
    var box = window.__sl2cat;
    if (!box) return;
    var draining = true;
    box.on = function (item) {
      takeCatalogue(item);
      if (!draining) applyPending();
    };
    var queued = box.q.splice(0, box.q.length);
    for (var qi = 0; qi < queued.length; qi++) takeCatalogue(queued[qi]);
    draining = false;
    applyPending();
  }

  function boot() {
    var dbL = readJson("lensdb");
    var dbC = readJson("camdb");
    mountdb = readJson("mountdb");
    var rawVerdicts = readJson("ol-verdicts") || {};
    Object.keys(rawVerdicts).forEach(function (k) {
      if (k && k !== "__proto__" && k !== "constructor" && k !== "prototype") verdicts[k] = rawVerdicts[k];
    });
    ingestLenses(dbL);
    ingestCameras(dbC);
    var params = new URLSearchParams(location.search);
    var tab = params.get("tab");
    if (tab === "calcola" || tab === "esplora" || tab === "corredo" || tab === "guida") S.tab = tab;
    var stored = storageGet(L.STORAGE_KEY);
    var parsedOk = false;
    if (stored) {
      var adopted = null;
      try { adopted = adoptKit(JSON.parse(stored)); } catch (e) { adopted = null; }
      if (adopted) {
        kit = adopted;
        parsedOk = true;
        holdStores = false;
      } else {
        keepUnreadable(stored);
        kit = L.emptyKit();
      }
    } else {
      kit = L.emptyKit();
      holdStores = false;
    }
    loadBodies();
    replaceNav();
    root.addEventListener("click", onClick);
    document.addEventListener("keydown", function (ev) {
      if (!document.documentElement.classList.contains("sl2")) return;
      if (ev.key !== "Escape") return;
      if (S.success) { ev.preventDefault(); closeSuccess(); return; }
      if (S.recap) { ev.preventDefault(); closeShare(); return; }
      if (S.shareText) {
        ev.preventDefault();
        S.shareText = "";
        render();
        return;
      }
      if (!S.sheet) return;
      ev.preventDefault();
      closeSheet();
    });
    root.addEventListener("input", onInput);
    root.addEventListener("change", onChange);
    root.addEventListener("pointerdown", onPointerDown);
    root.addEventListener("pointermove", onPointerMove);
    root.addEventListener("pointerup", onPointerUp);
    root.addEventListener("pointercancel", onPointerUp);
    document.addEventListener("touchmove", function (ev) {
      if (!document.documentElement.classList.contains("sl2")) return;
      if (ev.touches && ev.touches.length > 1 && ev.cancelable) ev.preventDefault();
    }, { passive: false });
    document.addEventListener("gesturestart", function (ev) { if (ev.cancelable) ev.preventDefault(); });
    function syncKeyboard() {
      var vv = window.visualViewport;
      var el = document.activeElement;
      var typing = el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA");
      var gap = vv ? window.innerHeight - vv.height : 0;
      root.classList.toggle("kb", !!(typing && gap > 140));
    }
    root.addEventListener("focusin", syncKeyboard);
    root.addEventListener("focusout", function () { root.classList.remove("kb"); });
    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", syncKeyboard);
      window.visualViewport.addEventListener("scroll", syncKeyboard);
    }
    applyThemeColor(kit.theme === "dark" ? "dark" : "light");
    root.addEventListener("submit", function (e) {
      e.preventDefault();
      if (e.target && e.target.classList && e.target.classList.contains("sl2-search")) goSearch();
    });
    window.addEventListener("popstate", function () {
      if (!document.documentElement.classList.contains("sl2")) return;
      var leaving = { tab: S.tab, step: S.step, sheet: S.sheet, quiz: S.quiz };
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
      clearTimeout(successTimer);
      successTimer = 0;
      S.success = null;
      S.recap = null;
      S.step2From = st && st.step2From ? st.step2From : "";
      if (S.sub !== "wish" && S.sub !== "analisi" && S.sub !== "bagok" && S.sub !== "match" && S.sub !== "owned") S.sub = null;
      if (S.tab === "calcola" && !S.sheet && !S.quiz) {
        var calcOk = !!(S.calc && S.calc.f1 > 0 && S.calc.a1 > 0);
        var subjectOk = !!(S.calcBodyId || S.calcSensorId);
        if ((S.step === 3 && !(calcOk && subjectOk)) || (S.step === 2 && !calcOk)) {
          S.step = 1;
          replaceNav();
        } else if (S.step === 2 && subjectOk) restoreStep2Selection();
      }
      render();
    });
    render();
    if (window.__sl2holdBind) window.__sl2releaseBind = bindCatalogue;
    else bindCatalogue();
    if (!parsedOk) {
      loadIdb().then(function (fromDb) {
        if (!fromDb) return;
        if (!stored && storageGet(L.STORAGE_KEY)) return;
        // copyFailed means the original in sensorlens.v2 was not stored anywhere else.
        // Applying the IndexedDB kit would call save() and replace that original, so recovery stops here.
        if (copyFailed) return;
        kit = fromDb;
        holdStores = false;
        save();
        render();
      }).catch(function () {});
    }
  }

  try { boot(); }
  catch (e) { giveUp(); }
})();
