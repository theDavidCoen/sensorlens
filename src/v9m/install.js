/* v9m (0.14.0): install invitation. Chromium uses beforeinstallprompt (the mini-infobar is cancelled).
   iOS/iPadOS Safari gets instructions only. Firefox and other browsers get nothing.
   "Non ora" is remembered in localStorage for 30 days. No cookies, no network. */
(function () {
  var KEY = "equivFF.installa";
  var DISMISS_MS = 30 * 24 * 60 * 60 * 1000;
  var DENY = /CriOS|FxiOS|EdgiOS|OPiOS|OPT\/|DuckDuckGo|GSA\/|FBAN|FBAV|FB_IAB|Instagram|Line\/|Twitter|Snapchat|MicroMessenger|TikTok|musical_ly|Bytedance|LinkedInApp|Pinterest|Reddit|KAKAOTALK|NAVER|YaBrowser|UCBrowser|SamsungBrowser|Chrome\//;

  function iosSafari(ua, navPlatform, maxTouchPoints) {
    ua = ua || "";
    var iOS = /iPad|iPhone|iPod/.test(ua) || (navPlatform === "MacIntel" && maxTouchPoints > 1);
    if (!iOS) return false;
    if (DENY.test(ua)) return false;
    return /Version\/\d/.test(ua) && /Safari\//.test(ua);
  }

  function firefoxDesktop(ua) {
    ua = ua || "";
    return /Firefox\//.test(ua) && !/FxiOS/.test(ua);
  }

  function dismissed(stored, now) {
    var n = Number(stored);
    return isFinite(n) && n > now;
  }

  function decide(e) {
    var kind = null;
    var engaged = !!(e.priorVisit || e.calcDone);
    var standalone = !!e.displayModeStandalone || e.navStandalone === true;
    var blocked = !e.painted || !engaged || standalone || !!e.installed || dismissed(e.dismissStored, e.now);
    if (!blocked && e.chromiumPrompt && !firefoxDesktop(e.ua)) kind = "chromium";
    else if (!blocked && !e.chromiumPrompt && iosSafari(e.ua, e.navPlatform, e.maxTouchPoints)) kind = "ios";
    return { show: kind !== null, kind: kind };
  }

  function dismissUntil(now) { return now + DISMISS_MS; }

  var state = { prompt: null, calcDone: false, installed: false, painted: false, priorVisit: false };

  function readKey() {
    try { return localStorage.getItem(KEY); } catch (err) { return null; }
  }

  function env() {
    var standalone = false;
    try { standalone = window.matchMedia("(display-mode: standalone)").matches; } catch (err) {}
    return {
      ua: navigator.userAgent,
      navPlatform: navigator.platform,
      maxTouchPoints: navigator.maxTouchPoints || 0,
      displayModeStandalone: standalone,
      navStandalone: navigator.standalone === true,
      chromiumPrompt: !!state.prompt,
      priorVisit: state.priorVisit,
      calcDone: state.calcDone,
      painted: state.painted,
      installed: state.installed,
      dismissStored: readKey(),
      now: Date.now()
    };
  }

  function render(d) {
    var el = document.getElementById("slInstall");
    if (!el) return;
    var go = document.getElementById("slInstallGo");
    var txt = document.getElementById("slInstallTxt");
    if (!d.show) { el.hidden = true; return; }
    if (d.kind === "ios") {
      txt.textContent = "Su iPhone e iPad: tocca Condividi, poi «Aggiungi alla schermata Home».";
      if (go) go.hidden = true;
    } else {
      txt.textContent = "Puoi installare SensorLens sul dispositivo e aprirlo come un'app.";
      if (go) go.hidden = false;
    }
    el.hidden = false;
  }

  function recompute() { render(decide(env())); }

  function markCalcDone() { state.calcDone = true; recompute(); }

  function rememberPrompt(ev) { state.prompt = ev; recompute(); }

  function noteSteps() {
    /* `ready` is set on body when all three calculator steps are done. `FL` is not a global. */
    if (document.body && document.body.classList.contains("ready")) state.calcDone = true;
  }

  function boot() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf("equivFF.") === 0 && k !== KEY) { state.priorVisit = true; break; }
      }
    } catch (err) {}
    noteSteps();
    var go = document.getElementById("slInstallGo");
    var later = document.getElementById("slInstallLater");
    if (go) go.addEventListener("click", function () {
      if (state.prompt && typeof state.prompt.prompt === "function") state.prompt.prompt();
    });
    if (later) later.addEventListener("click", function () {
      try { localStorage.setItem(KEY, String(dismissUntil(Date.now()))); } catch (err) {}
      recompute();
    });
    window.addEventListener("beforeinstallprompt", function (ev) {
      if (ev && ev.preventDefault) ev.preventDefault();
      rememberPrompt(ev);
    });
    window.addEventListener("appinstalled", function () {
      state.installed = true;
      state.prompt = null;
      recompute();
    });
    ["complete", "advance", "flush"].forEach(function (name) {
      var orig = window[name];
      if (typeof orig !== "function") return;
      window[name] = function () {
        var r = orig.apply(this, arguments);
        noteSteps();
        recompute();
        return r;
      };
    });
    function paint() {
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          state.painted = true;
          recompute();
        });
      });
    }
    if (document.readyState === "complete") paint();
    else window.addEventListener("load", paint);
  }

  window.slInstall = {
    KEY: KEY,
    DISMISS_MS: DISMISS_MS,
    decide: decide,
    dismissUntil: dismissUntil,
    iosSafari: iosSafari,
    markCalcDone: markCalcDone,
    rememberPrompt: rememberPrompt,
    render: render,
    recompute: recompute
  };

  if (document.getElementById("slInstall")) boot();
})();
