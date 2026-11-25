/* v9m (0.14.1): install invitation. Chromium uses beforeinstallprompt (the mini-infobar is cancelled).
   iOS/iPadOS Safari gets instructions only. Firefox and other browsers get nothing.
   "Non ora", and cancelling the browser install dialog, are remembered in localStorage for 30 days. No cookies, no network. */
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

  function dismissed(e) {
    if (e.sessionDismiss) return true;
    var n = Number(e.dismissStored);
    if (!isFinite(n)) return false;
    var left = n - e.now;
    /* A value further ahead than one dismissal window is ignored, so a bad clock cannot hide the banner forever. */
    return left > 0 && left <= DISMISS_MS;
  }

  function decide(e) {
    var kind = null;
    var engaged = !!(e.priorVisit || e.calcDone);
    var standalone = !!e.displayModeStandalone || e.navStandalone === true;
    var blocked = !e.painted || !engaged || standalone || !!e.installed || dismissed(e);
    if (!blocked && e.chromiumPrompt && !firefoxDesktop(e.ua)) kind = "chromium";
    else if (!blocked && !e.chromiumPrompt && iosSafari(e.ua, e.navPlatform, e.maxTouchPoints)) kind = "ios";
    return { show: kind !== null, kind: kind };
  }

  function dismissUntil(now) { return now + DISMISS_MS; }

  var state = { prompt: null, calcDone: false, installed: false, painted: false, priorVisit: false, sessionDismiss: false };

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
      sessionDismiss: state.sessionDismiss,
      now: Date.now()
    };
  }

  function storeDismiss() {
    try { localStorage.setItem(KEY, String(dismissUntil(Date.now()))); }
    catch (err) { state.sessionDismiss = true; }
  }

  function isShown(el) {
    if (!el || el.hidden) return false;
    var node = el;
    while (node && node !== document.body) {
      if (node.hidden) return false;
      node = node.parentElement;
    }
    var box = el.getBoundingClientRect();
    return box.width > 0 && box.height > 0;
  }

  function focusAfterClose() {
    var zoom = document.getElementById("hzr");
    var again = document.getElementById("again");
    var el = (isShown(zoom) && zoom) || (isShown(again) && again) || document.getElementById("themeBtn") || document.querySelector(".sitehead a");
    if (!el || typeof el.focus !== "function") return;
    try { el.focus(); }
    catch (err) {}
  }

  function syncInstallLayout() {
    var root = document.documentElement;
    var head = document.querySelector(".sitehead");
    /* .mast-wrap uses overflow:hidden, so the sticky header leaves with the mast.
       Occupied height is how much of the header is still at the top of the viewport (0 once it has gone).
       That height already includes the header's safe-area padding. */
    var occupied = 0;
    if (head) occupied = Math.max(0, Math.round(head.getBoundingClientRect().bottom));
    root.style.setProperty("--sitehead-h", occupied + "px");
    var el = document.getElementById("slInstall");
    var h = "0px";
    if (el && !el.hidden) {
      var box = el.getBoundingClientRect();
      if (box.height > 0) h = Math.ceil(box.height) + "px";
    }
    root.style.setProperty("--sl-install-h", h);
  }

  function scheduleLayoutSync() {
    requestAnimationFrame(function () {
      requestAnimationFrame(syncInstallLayout);
    });
  }

  function onPromptChoice(res) {
    if (res && res.outcome === "dismissed") storeDismiss();
    recompute();
  }

  function runPrompt() {
    var ev = state.prompt;
    if (!ev || typeof ev.prompt !== "function") return;
    state.prompt = null;
    var pending;
    try { pending = ev.prompt(); }
    catch (err) { recompute(); return; }
    /* prompt() may resolve without the outcome. The outcome is userChoice. */
    if (pending && typeof pending.then === "function") pending.then(function () {}, function () { recompute(); });
    Promise.resolve(ev.userChoice).then(onPromptChoice, function () { recompute(); });
  }

  function render(d) {
    var el = document.getElementById("slInstall");
    if (!el) return;
    var go = document.getElementById("slInstallGo");
    var txt = document.getElementById("slInstallTxt");
    if (!d.show) {
      el.hidden = true;
      scheduleLayoutSync();
      return;
    }
    if (d.kind === "ios") {
      txt.textContent = "Su iPhone e iPad: tocca Condividi, poi «Aggiungi alla schermata Home».";
      if (go) go.hidden = true;
    } else {
      txt.textContent = "Puoi installare SensorLens sul dispositivo e aprirlo come un'app.";
      if (go) go.hidden = false;
    }
    el.hidden = false;
    scheduleLayoutSync();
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
    if (go) go.addEventListener("click", runPrompt);
    if (later) later.addEventListener("click", function () {
      storeDismiss();
      recompute();
      focusAfterClose();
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
    /* iOS has no appinstalled event. Leaving the tab (share sheet, or the installed app) hides the instructions for this page view. */
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState !== "hidden") return;
      var el = document.getElementById("slInstall");
      var installBtn = document.getElementById("slInstallGo");
      if (!el || el.hidden || !installBtn || !installBtn.hidden) return;
      state.sessionDismiss = true;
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
    window.addEventListener("resize", scheduleLayoutSync, { passive: true });
    window.addEventListener("scroll", syncInstallLayout, { passive: true });
    var head = document.querySelector(".sitehead");
    if (head && typeof ResizeObserver === "function") {
      try {
        var ro = new ResizeObserver(scheduleLayoutSync);
        ro.observe(head);
        var el = document.getElementById("slInstall");
        if (el) ro.observe(el);
      } catch (err) {}
    }
    scheduleLayoutSync();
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
