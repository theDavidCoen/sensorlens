package it.sensorlens.app.full

import android.content.pm.PackageManager
import android.os.Build
import android.webkit.CookieManager
import android.webkit.WebSettings
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class ShellUiTest {
    @Test(timeout = 120000)
    fun coldStartShowsTheCalculatorFromThePermanentOrigin() {
        val activity = launch()
        try {
            awaitReady(activity)
            assertTrue(pageUrl(activity).startsWith("https://appassets.androidplatform.net/"))
            assertTrue(noAddressBar(activity))
            val visible = until(activity, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='calcola']");
                  var field = document.querySelector("#sl2-q");
                  return {ok: !!(tab && tab.getAttribute("aria-current") === "page" && field)};
                })()
            """.trimIndent(), 10000)
            assertTrue(visible.optBoolean("ok"))
            val calc = calculation(activity)
            assertTrue(calc.toString(), calc.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun webViewSettingsMatchTheShell() {
        val activity = launch()
        try {
            awaitReady(activity)
            val web = webView(activity)
            val problems = mutableListOf<String>()
            InstrumentationRegistry.getInstrumentation().runOnMainSync {
                val settings = web.settings
                fun check(name: String, cond: Boolean) { if (!cond) problems.add(name) }
                check("javascript", settings.javaScriptEnabled)
                check("dom", settings.domStorageEnabled)
                check("file", !settings.allowFileAccess)
                check("content", !settings.allowContentAccess)
                @Suppress("DEPRECATION")
                check("file-urls", !settings.allowFileAccessFromFileURLs)
                @Suppress("DEPRECATION")
                check("universal", !settings.allowUniversalAccessFromFileURLs)
                check("mixed", settings.mixedContentMode == WebSettings.MIXED_CONTENT_NEVER_ALLOW)
                check("windows-auto", !settings.javaScriptCanOpenWindowsAutomatically)
                check("multiple", settings.supportMultipleWindows())
                check("zoom", !settings.supportZoom())
                check("gesture-media", settings.mediaPlaybackRequiresUserGesture)
                @Suppress("DEPRECATION")
                check("save-form", !settings.saveFormData)
                if (Build.VERSION.SDK_INT >= 26) check("safe-browsing", !settings.safeBrowsingEnabled)
                val cookies = CookieManager.getInstance()
                check("cookies", !cookies.acceptCookie())
                check("third-party", !cookies.acceptThirdPartyCookies(web))
            }
            assertTrue(problems.toString(), problems.isEmpty())
            val geo = until(activity, """
                (function(){
                  if (window.__slGeo) return window.__slGeo;
                  window.__slGeo = {ok:false};
                  if (!navigator.geolocation) { window.__slGeo = {ok:true, how:"absent"}; return window.__slGeo; }
                  navigator.geolocation.getCurrentPosition(function(){ window.__slGeo = {ok:false, how:"granted"}; }, function(){ window.__slGeo = {ok:true, how:"denied"}; }, {timeout:2000, maximumAge:0});
                  return {ok:false};
                })()
            """.trimIndent(), 8000)
            assertTrue(geo.toString(), geo.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 60000)
    fun mergedPermissionsAreInternetOnly() {
        val ctx = InstrumentationRegistry.getInstrumentation().targetContext
        val info = ctx.packageManager.getPackageInfo(ctx.packageName, PackageManager.GET_PERMISSIONS)
        val names = info.requestedPermissions?.toList().orEmpty()
        assertEquals(listOf("android.permission.INTERNET"), names)
    }

    @Test(timeout = 180000)
    fun shortcutsTabsAndBack() {
        val guida = launch("guida")
        try {
            awaitReady(guida)
            val opened = until(guida, """
                (function(){
                  return {ok: location.search.indexOf("tab=guida") >= 0 && location.search.indexOf("mobile=1") >= 0};
                })()
            """.trimIndent(), 15000)
            assertTrue(opened.toString(), opened.optBoolean("ok"))
            pressBack()
            assertTrue(guida.isFinishing || guida.isDestroyed)
        } finally {
            finish(guida)
        }

        val invalid = launch("nope")
        try {
            awaitReady(invalid)
            val plain = until(invalid, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='calcola']");
                  return {ok: location.search.indexOf("tab=") < 0 && !!(tab && tab.getAttribute("aria-current") === "page"), search: location.search};
                })()
            """.trimIndent(), 10000)
            assertTrue(plain.toString(), plain.optBoolean("ok"))
        } finally {
            finish(invalid)
        }

        val nested = launch()
        try {
            awaitReady(nested)
            until(nested, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='esplora']");
                  if (!tab) return {ok:false};
                  var r = tab.getBoundingClientRect();
                  return {ok: r.width > 0 && r.height > 0};
                })()
            """.trimIndent(), 10000)
            // A real tap is a user gesture. WebView records that pushState in
            // canGoBack(); a script click is not always recorded.
            tap(nested, "#sl2 .sl2-nav [data-tab='esplora']")
            until(nested, """
                (function(){
                  var current = document.querySelector("#sl2 .sl2-nav [data-tab='esplora']");
                  return {ok: !!(current && current.getAttribute("aria-current") === "page")};
                })()
            """.trimIndent(), 10000)
            pressBack()
            assertFalse(nested.isFinishing)
            val home = until(nested, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='calcola']");
                  return {ok: !!(tab && tab.getAttribute("aria-current") === "page")};
                })()
            """.trimIndent(), 8000)
            assertTrue(home.optBoolean("ok"))
            val again = launch("esplora")
            awaitReady(again)
            pressBack()
            assertTrue(again.isFinishing || again.isDestroyed)
            finish(again)
        } finally {
            finish(nested)
        }
    }

    @Test(timeout = 120000)
    fun keyboardKeepsTheSearchFieldAndFirstSuggestionVisible() {
        shell("settings put secure show_ime_with_hard_keyboard 1")
        val activity = launch()
        try {
            awaitReady(activity)
            tap(activity, "#sl2-q")
            InstrumentationRegistry.getInstrumentation().sendStringSync("50")
            val deadline = android.os.SystemClock.uptimeMillis() + 8000
            var ime = 0
            while (android.os.SystemClock.uptimeMillis() < deadline) {
                ime = imeBottom(activity)
                if (ime > 0) break
                android.os.SystemClock.sleep(200)
            }
            assertTrue("IME inset was $ime", ime > 0)
            val placed = until(activity, """
                (function(){
                  var field = document.querySelector("#sl2-q");
                  var hit = document.querySelector("#sl2-hits button");
                  if (!field || !hit) return {ok:false};
                  var fr = field.getBoundingClientRect();
                  var hr = hit.getBoundingClientRect();
                  var vh = window.visualViewport ? window.visualViewport.height : window.innerHeight;
                  return {ok: fr.top >= 0 && fr.bottom <= vh + 1 && hr.top >= 0 && hr.bottom <= vh + 1 && hr.height > 0, field: fr.bottom, hit: hr.bottom, vh: vh};
                })()
            """.trimIndent(), 8000)
            assertTrue(placed.toString(), placed.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun scrollAndTapStillReachThePage() {
        val lensesBefore = requestPaths().count { it == "/lenses.json" }
        val activity = launch()
        try {
            awaitReady(activity)
            until(activity, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='guida']");
                  if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
                  var current = document.querySelector("#sl2 .sl2-nav [data-tab='guida']");
                  var scroller = document.querySelector(".sl2-scroll");
                  var open = !!(current && current.getAttribute("aria-current") === "page" && scroller && scroller.scrollHeight > scroller.clientHeight + 8);
                  return {ok: open, top: scroller ? scroller.scrollTop : 0, height: scroller ? scroller.scrollHeight : 0};
                })()
            """.trimIndent(), 10000)
            // A catalogue apply replaces .sl2-scroll. Swipe only after that
            // render has landed, otherwise the gesture is cancelled and the
            // restored offset is still the pre-swipe top.
            awaitCatalogueRender(activity, lensesBefore)
            swipe(activity)
            val scrolled = until(activity, """
                (function(){
                  var scroller = document.querySelector(".sl2-scroll");
                  return {ok: !!(scroller && scroller.scrollTop > 0), top: scroller ? scroller.scrollTop : 0};
                })()
            """.trimIndent(), 5000)
            assertTrue(scrolled.toString(), scrolled.optBoolean("ok"))
            tap(activity, "#sl2 .sl2-nav [data-tab='calcola']")
            val landed = until(activity, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='calcola']");
                  return {ok: !!(tab && tab.getAttribute("aria-current") === "page")};
                })()
            """.trimIndent(), 8000)
            assertTrue(landed.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun serviceWorkerCrossOriginFrameAndRejectedShare() {
        val activity = launch()
        try {
            awaitReady(activity)
            val rejected = until(activity, """
                (function(){
                  if (window.__slShare) return window.__slShare;
                  window.__slShare = {ok:false};
                  try {
                    var pending = navigator.share({text:"SensorLens"});
                    if (pending && pending.then) pending.then(function(){ window.__slShare = {ok:false, how:"resolved"}; }, function(){ window.__slShare = {ok:true, how:"rejected"}; });
                    else window.__slShare = {ok:false, how:"no-promise"};
                  } catch (e) { window.__slShare = {ok:true, how:String(e)}; }
                  return window.__slShare;
                })()
            """.trimIndent(), 10000)
            assertTrue(rejected.toString(), rejected.optBoolean("ok"))
            val sw = until(activity, """
                (function(){
                  if (window.__slSw) return window.__slSw;
                  window.__slSw = {ok:false};
                  var workerRefused = new Promise(function(resolve){
                    try {
                      var blob = new Blob(["postMessage(1)"], {type:"application/javascript"});
                      var worker = new Worker(URL.createObjectURL(blob));
                      worker.onerror = function(){ resolve(true); };
                      worker.onmessage = function(){ resolve(false); };
                      setTimeout(function(){ resolve(false); }, 400);
                    } catch (e) { resolve(true); }
                  });
                  workerRefused.then(function(refused){
                    var done = function(extra){
                      extra.workerRefused = refused;
                      window.__slSw = extra;
                    };
                    fetch("/sw.js").then(function(res){
                      if (navigator.serviceWorker == null) { done({ok:true, status:res.status, how:"undefined"}); return; }
                      navigator.serviceWorker.getRegistrations().then(function(regs){
                        navigator.serviceWorker.register("/sw.js").then(function(){ done({ok:false, status:res.status, regs:regs.length}); }, function(err){
                          done({ok: regs.length === 0 && err && err.name === "SecurityError", status:res.status, regs:regs.length});
                        });
                      });
                    }, function(err){ done({ok:false, error:String(err)}); });
                  });
                  return {ok:false};
                })()
            """.trimIndent(), 15000)
            assertTrue(sw.toString(), sw.optBoolean("ok") && sw.optBoolean("workerRefused") && sw.optInt("status") == 404)
            val frame = until(activity, """
                (function(){
                  if (window.__slFrame) return window.__slFrame;
                  window.__slFrame = {ok:false};
                  window.addEventListener("message", function(e){ window.__slFrame = {ok: String(e.data) === "undefined", data:String(e.data)}; });
                  var f = document.createElement("iframe");
                  f.setAttribute("sandbox", "allow-scripts");
                  f.srcdoc = "<script>parent.postMessage(String(typeof SensorLensNative), '*')</script>";
                  document.body.appendChild(f);
                  return {ok:false};
                })()
            """.trimIndent(), 8000)
            assertTrue(frame.toString(), frame.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }
}

private fun awaitCatalogueRender(activity: android.app.Activity, lensesBefore: Int) {
    val deadline = android.os.SystemClock.uptimeMillis() + 8000
    while (android.os.SystemClock.uptimeMillis() < deadline) {
        if (requestPaths().count { it == "/lenses.json" } > lensesBefore) break
        android.os.SystemClock.sleep(100)
    }
    android.os.SystemClock.sleep(500)
    until(activity, """
        (function(){
          var current = document.querySelector("#sl2 .sl2-nav [data-tab='guida']");
          var scroller = document.querySelector(".sl2-scroll");
          var open = !!(current && current.getAttribute("aria-current") === "page" && scroller && scroller.scrollHeight > scroller.clientHeight + 8);
          return {ok: open, height: scroller ? scroller.scrollHeight : 0};
        })()
    """.trimIndent(), 10000)
}

private fun swipe(activity: android.app.Activity) {
    val web = webView(activity)
    val loc = IntArray(2)
    InstrumentationRegistry.getInstrumentation().runOnMainSync { web.getLocationOnScreen(loc) }
    val x = loc[0] + web.width / 2f
    val y1 = loc[1] + web.height * 0.75f
    val y2 = loc[1] + web.height * 0.30f
    val t0 = android.os.SystemClock.uptimeMillis()
    val down = android.view.MotionEvent.obtain(t0, t0, android.view.MotionEvent.ACTION_DOWN, x, y1, 0)
    val inst = InstrumentationRegistry.getInstrumentation()
    inst.sendPointerSync(down)
    down.recycle()
    var y = y1
    var step = 0
    while (y > y2) {
        step += 1
        y -= (y1 - y2) / 6f
        val move = android.view.MotionEvent.obtain(t0, t0 + step * 16, android.view.MotionEvent.ACTION_MOVE, x, y, 0)
        inst.sendPointerSync(move)
        move.recycle()
    }
    val up = android.view.MotionEvent.obtain(t0, t0 + 200, android.view.MotionEvent.ACTION_UP, x, y2, 0)
    inst.sendPointerSync(up)
    up.recycle()
    android.os.SystemClock.sleep(400)
}
