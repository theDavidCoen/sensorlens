package it.sensorlens.app.full

import android.app.Activity
import android.app.Instrumentation
import android.content.Intent
import android.net.Uri
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.webkit.WebView
import androidx.core.content.FileProvider
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.test.espresso.Espresso
import androidx.test.espresso.intent.Intents
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.runner.lifecycle.ActivityLifecycleMonitorRegistry
import androidx.test.runner.lifecycle.Stage
import it.sensorlens.app.MainActivity
import org.json.JSONObject
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

internal fun launch(tab: String? = null): Activity {
    val inst = InstrumentationRegistry.getInstrumentation()
    val pkg = inst.targetContext.packageName
    val intent = Intent(Intent.ACTION_MAIN).apply {
        setClassName(pkg, "it.sensorlens.app.MainActivity")
        addCategory(Intent.CATEGORY_LAUNCHER)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        if (tab != null) putExtra("tab", tab)
    }
    // MainActivity is singleTask. startActivitySync waits for a new instance,
    // and a relaunch of the live activity only delivers onNewIntent.
    val live = liveMainActivity()
    if (live != null) {
        inst.runOnMainSync { live.startActivity(intent) }
        awaitLaunchUrl(live, tab)
        return live
    }
    return inst.startActivitySync(intent)
}

private fun liveMainActivity(): Activity? {
    val found = arrayOfNulls<Activity>(1)
    InstrumentationRegistry.getInstrumentation().runOnMainSync {
        val monitor = ActivityLifecycleMonitorRegistry.getInstance()
        val stages = arrayOf(Stage.RESUMED, Stage.STARTED, Stage.PAUSED, Stage.CREATED)
        for (stage in stages) {
            val match = monitor.getActivitiesInStage(stage).firstOrNull {
                it is MainActivity && !it.isDestroyed && !it.isFinishing
            }
            if (match != null) {
                found[0] = match
                break
            }
        }
    }
    return found[0]
}

private fun awaitLaunchUrl(activity: Activity, tab: String?) {
    val deadline = SystemClock.uptimeMillis() + 15000
    var last = ""
    while (SystemClock.uptimeMillis() < deadline) {
        last = try {
            pageUrl(activity)
        } catch (_: AssertionError) {
            ""
        }
        val tabOk = if (tab == null) !last.contains("tab=") else last.contains("tab=$tab")
        if (last.contains("index.html?mobile=1") && tabOk) return
        SystemClock.sleep(50)
    }
    throw AssertionError("relaunch did not open tab $tab: $last")
}

internal fun finish(activity: Activity) {
    if (activity.isDestroyed) return
    InstrumentationRegistry.getInstrumentation().runOnMainSync {
        if (!activity.isFinishing) activity.finish()
    }
    val deadline = SystemClock.uptimeMillis() + 5000
    while (!activity.isDestroyed && SystemClock.uptimeMillis() < deadline) SystemClock.sleep(50)
}

internal fun webView(activity: Activity): WebView {
    val deadline = SystemClock.uptimeMillis() + 15000
    while (SystemClock.uptimeMillis() < deadline) {
        val found = findWebView(activity)
        if (found != null) return found
        SystemClock.sleep(100)
    }
    throw AssertionError("the activity has no WebView")
}

private fun findWebView(activity: Activity): WebView? {
    val found = arrayOfNulls<WebView>(1)
    InstrumentationRegistry.getInstrumentation().runOnMainSync {
        fun walk(view: View) {
            if (found[0] != null) return
            if (view is WebView) {
                found[0] = view
                return
            }
            if (view is ViewGroup) {
                for (i in 0 until view.childCount) walk(view.getChildAt(i))
            }
        }
        walk(activity.window.decorView)
    }
    return found[0]
}

internal fun eval(web: WebView, script: String): String {
    val wrapped = "(function(){try{return ($script);}catch(e){return {ok:false,error:String(e)};}})()"
    val latch = CountDownLatch(1)
    val holder = arrayOfNulls<String>(1)
    web.post {
        web.evaluateJavascript(wrapped) { value ->
            holder[0] = value
            latch.countDown()
        }
    }
    check(latch.await(20, TimeUnit.SECONDS)) { "javascript timed out" }
    return holder[0] ?: "null"
}

internal fun until(activity: Activity, script: String, timeoutMs: Long): JSONObject {
    val deadline = SystemClock.uptimeMillis() + timeoutMs
    var last = ""
    while (SystemClock.uptimeMillis() < deadline) {
        last = eval(webView(activity), script)
        if (last.startsWith("{")) {
            val obj = JSONObject(last)
            if (obj.optBoolean("ok")) return obj
        }
        SystemClock.sleep(250)
    }
    throw AssertionError(last.take(900))
}

internal fun awaitReady(activity: Activity) {
    until(activity, "(function(){return {ok:!!document.querySelector(\"#sl2[data-ready='1']\")};})()", 45000)
}

internal fun pageUrl(activity: Activity): String {
    val web = webView(activity)
    val holder = arrayOf("")
    InstrumentationRegistry.getInstrumentation().runOnMainSync { holder[0] = web.url ?: "" }
    return holder[0]
}

internal fun noAddressBar(activity: Activity): Boolean {
    val edits = intArrayOf(0)
    InstrumentationRegistry.getInstrumentation().runOnMainSync {
        fun walk(view: View) {
            if (view is android.widget.EditText) edits[0] += 1
            if (view is ViewGroup) {
                for (i in 0 until view.childCount) walk(view.getChildAt(i))
            }
        }
        walk(activity.window.decorView)
    }
    return edits[0] == 0
}

internal fun tap(activity: Activity, selector: String) {
    val web = webView(activity)
    val raw = eval(web, """
        (function(){
          var el = document.querySelector(${JSONObject.quote(selector)});
          if (!el) return {ok:false, why:"missing"};
          el.scrollIntoView({block:"center", inline:"center"});
          var r = el.getBoundingClientRect();
          if (r.width < 1 || r.height < 1) return {ok:false, why:"empty", w:r.width, h:r.height};
          return {ok:true, x:r.left + r.width / 2, y:r.top + r.height / 2, css:window.innerWidth};
        })()
    """.trimIndent())
    val obj = JSONObject(raw)
    if (!obj.optBoolean("ok")) {
        throw AssertionError("no tap target $selector $raw finishing=${activity.isFinishing} destroyed=${activity.isDestroyed}")
    }
    val loc = IntArray(2)
    InstrumentationRegistry.getInstrumentation().runOnMainSync { web.getLocationOnScreen(loc) }
    val css = obj.getDouble("css").toFloat().coerceAtLeast(1f)
    val scale = web.width / css
    val x = loc[0] + obj.getDouble("x").toFloat() * scale
    val y = loc[1] + obj.getDouble("y").toFloat() * scale
    val downTime = SystemClock.uptimeMillis()
    val down = MotionEvent.obtain(downTime, downTime, MotionEvent.ACTION_DOWN, x, y, 0)
    val up = MotionEvent.obtain(downTime, downTime + 60, MotionEvent.ACTION_UP, x, y, 0)
    val inst = InstrumentationRegistry.getInstrumentation()
    inst.sendPointerSync(down)
    inst.sendPointerSync(up)
    down.recycle()
    up.recycle()
    SystemClock.sleep(300)
}

internal fun pressBack() {
    Espresso.pressBackUnconditionally()
    SystemClock.sleep(400)
}

internal fun calculation(activity: Activity): JSONObject {
    return until(activity, """
        (function(){
          if (typeof setMode === "function") setMode("mm");
          var foc = document.getElementById("foc");
          var ap = document.getElementById("ap");
          if (!foc || !ap || typeof choose !== "function" || typeof flush !== "function") return {ok:false};
          foc.value = "23";
          foc.dispatchEvent(new Event("input", {bubbles:true}));
          ap.value = "1.8";
          ap.dispatchEvent(new Event("input", {bubbles:true}));
          choose("apsc-fuji");
          flush();
          var f = (document.getElementById("rFoc") || {}).innerText || "";
          var a = (document.getElementById("rAp") || {}).innerText || "";
          return {ok: f.indexOf("35") >= 0 && (a.indexOf("2,8") >= 0 || a.indexOf("2.8") >= 0), f:f, a:a};
        })()
    """.trimIndent(), 10000)
}

internal fun clearCatalogue() {
    val ctx = InstrumentationRegistry.getInstrumentation().targetContext
    File(ctx.noBackupFilesDir, "catalogue").deleteRecursively()
}

internal fun control(json: String) {
    val obj = JSONObject(json)
    val path = buildString {
        append("/control?op=")
        append(obj.getString("op"))
        if (obj.has("mode")) append("&mode=").append(obj.getString("mode"))
        if (obj.has("fault")) append("&fault=").append(obj.getString("fault"))
    }
    val body = httpGet(path)
    if (!body.contains("\"ok\":true")) throw AssertionError(body.take(400))
}

internal fun status(): JSONObject = JSONObject(httpGet("/status"))

private fun httpGet(path: String): String {
    // The test runs in the app process. Cleartext is denied there, and the
    // socket sample keeps only the app uid on port 8443. The helper runs
    // HttpURLConnection as the shell uid. executeShellCommand does not start
    // a shell, so the call lives in that script.
    val raw = shell("/system/bin/sh /data/local/tmp/sensorlens-catalogue-control.sh $path")
    val start = raw.indexOf('{')
    val end = raw.lastIndexOf('}')
    if (start < 0 || end < start) throw AssertionError(raw.take(500))
    return raw.substring(start, end + 1)
}

internal fun requestPaths(): List<String> {
    val arr = status().getJSONArray("requests")
    return (0 until arr.length()).map { arr.getJSONObject(it).getString("path") }
}

internal fun sharedFile(name: String): Pair<File, Uri> {
    val ctx = InstrumentationRegistry.getInstrumentation().targetContext
    val dir = File(ctx.cacheDir, "shared")
    dir.mkdirs()
    val file = File(dir, name)
    val uri = FileProvider.getUriForFile(ctx, ctx.packageName + ".fileprovider", file)
    return file to uri
}

internal fun persistSampleBackup(text: String) {
    val ctx = InstrumentationRegistry.getInstrumentation().targetContext
    File(ctx.filesDir, "sample-backup.json").writeText(text)
    // Gradle copies additionalTestOutputDir before it uninstalls the package.
    val extraDir = InstrumentationRegistry.getArguments().getString("additionalTestOutputDir")
    if (!extraDir.isNullOrBlank()) {
        try {
            val dir = File(extraDir)
            if (dir.exists() || dir.mkdirs()) {
                File(dir, "sample-backup.json").writeText(text)
            }
        } catch (_: Exception) {
            // The host still pulls /data/local/tmp/sample-backup.json.
        }
    }
    // /data/local/tmp survives the uninstall. The host pulls that copy.
    val exported = shell("/system/bin/sh /data/local/tmp/sensorlens-export-sample-backup.sh")
    if (!exported.contains("ok")) {
        throw AssertionError("sample backup export failed: ${exported.take(400)}")
    }
}

internal fun imeBottom(activity: Activity): Int {
    val holder = intArrayOf(0)
    InstrumentationRegistry.getInstrumentation().runOnMainSync {
        val insets = ViewCompat.getRootWindowInsets(activity.window.decorView)
        holder[0] = insets?.getInsets(WindowInsetsCompat.Type.ime())?.bottom ?: 0
    }
    return holder[0]
}

internal fun shell(command: String): String {
    val stream = InstrumentationRegistry.getInstrumentation().uiAutomation.executeShellCommand(command)
    val input = ParcelFileDescriptor.AutoCloseInputStream(stream)
    val holder = arrayOfNulls<String>(1)
    val error = arrayOfNulls<Exception>(1)
    val reader = Thread {
        try {
            holder[0] = input.bufferedReader().readText()
        } catch (err: Exception) {
            error[0] = err
        }
    }
    reader.start()
    reader.join(20000)
    if (reader.isAlive) {
        input.close()
        reader.join(1000)
        throw AssertionError("shell timed out: $command")
    }
    error[0]?.let { throw it }
    return holder[0] ?: ""
}

internal fun withIntents(block: () -> Unit) {
    Intents.init()
    try {
        block()
    } finally {
        Intents.release()
    }
}

internal fun waitForIntent(action: String, timeoutMs: Long = 8000) {
    val deadline = SystemClock.uptimeMillis() + timeoutMs
    while (SystemClock.uptimeMillis() < deadline) {
        if (Intents.getIntents().any { it.action == action }) return
        SystemClock.sleep(50)
    }
    throw AssertionError("intent $action was not delivered while the stub was registered")
}

internal fun cancelled(): Instrumentation.ActivityResult {
    return Instrumentation.ActivityResult(Activity.RESULT_CANCELED, null)
}

internal fun awaitToast(text: String, block: () -> Unit): Boolean {
    val inst = InstrumentationRegistry.getInstrumentation()
    val found = AtomicBoolean(false)
    inst.uiAutomation.setOnAccessibilityEventListener { event ->
        if (event.eventType == android.view.accessibility.AccessibilityEvent.TYPE_NOTIFICATION_STATE_CHANGED) {
            val blob = event.text.joinToString(" ") + " " + (event.contentDescription ?: "")
            if (blob.contains(text)) found.set(true)
        }
    }
    return try {
        block()
        val deadline = SystemClock.uptimeMillis() + 8000
        while (!found.get() && SystemClock.uptimeMillis() < deadline) SystemClock.sleep(50)
        found.get()
    } finally {
        inst.uiAutomation.setOnAccessibilityEventListener(null)
    }
}

internal fun openBackup(activity: Activity) {
    until(activity, """
        (function(){
          var tab = document.querySelector("#sl2 .sl2-nav [data-tab='corredo']");
          if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
          if (document.querySelector("[data-act='save-backup']")) return {ok:true};
          var btn = document.querySelector("[data-act='sheet'][data-sheet='backup']");
          if (btn) btn.click();
          return {ok:!!document.querySelector("[data-act='save-backup']")};
        })()
    """.trimIndent(), 15000)
}

internal fun seedKit(activity: Activity) {
    // Click in the same turn that finds the row. A later click can miss a node
    // that the search render has already replaced. An owned lens opens a sheet
    // with no add-owned button, so the next unowned row is the one to open.
    // The bag control is drawn only after a body is selected.
    until(activity, """
        (function(){
          if (document.querySelector("[data-act='add-owned']")) return {ok:true};
          var sheet = document.querySelector(".sl2-sheet");
          if (sheet) {
            var close = sheet.querySelector("[data-act='close-x']");
            if (close) close.click();
            return {ok:false, step:"sheet"};
          }
          var tab = document.querySelector("#sl2 .sl2-nav [data-tab='esplora']");
          if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
          var find = document.querySelector("#sl2-find");
          if (!find) return {ok:false, step:"find"};
          if (find.value !== "85mm") {
            find.focus();
            find.value = "85mm";
            find.dispatchEvent(new Event("input", {bubbles:true}));
            return {ok:false, step:"search"};
          }
          var rows = document.querySelectorAll("[data-act='detail']");
          var detail = null;
          for (var i = 0; i < rows.length; i += 1) {
            if (!rows[i].querySelector(".add.in")) { detail = rows[i]; break; }
          }
          if (!detail) return {ok:false, step:"detail"};
          detail.click();
          return {ok:!!document.querySelector("[data-act='add-owned']"), step:"open"};
        })()
    """.trimIndent(), 20000)
    eval(webView(activity), "(function(){var el=document.querySelector(\"[data-act='add-owned']\"); if(el) el.click(); return {ok:!!el};})()")
    until(activity, """
        (function(){
          var close = document.querySelector("[data-act='success-close']");
          if (close) { close.click(); return {ok:false, step:"success"}; }
          return {ok:!document.querySelector("[data-act='add-owned']") && !document.querySelector(".sl2-success")};
        })()
    """.trimIndent(), 10000)
    until(activity, """
        (function(){
          if (document.querySelector("[data-act='sheet'][data-sheet='bag']")) return {ok:true};
          var tab = document.querySelector("#sl2 .sl2-nav [data-tab='corredo']");
          if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
          if (document.querySelector("[data-act='sheet'][data-sheet='bag']")) return {ok:true};
          var sheet = document.querySelector(".sl2-sheet");
          if (sheet && !sheet.querySelector("[data-act='body']")) {
            var close = sheet.querySelector("[data-act='close-x']");
            if (close) close.click();
            return {ok:false, step:"sheet"};
          }
          var pick = document.querySelector("[data-act='body']");
          if (pick) { pick.click(); return {ok:false, step:"picked"}; }
          var open = document.querySelector("[data-act='sheet'][data-sheet='body']");
          if (open) { open.click(); return {ok:false, step:"body-sheet"}; }
          return {ok:false, step:"body"};
        })()
    """.trimIndent(), 15000)
}

internal fun seeLens(activity: Activity, name: String, timeoutMs: Long): Boolean {
    return try {
        until(activity, """
            (function(){
              var tab = document.querySelector("#sl2 .sl2-nav [data-tab='calcola']");
              if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
              var q = document.querySelector("#sl2-q");
              if (!q) return {ok:false};
              if (q.value !== ${JSONObject.quote(name)}) {
                q.focus();
                q.value = ${JSONObject.quote(name)};
                q.dispatchEvent(new Event("input", {bubbles:true}));
              }
              var hit = null;
              var buttons = document.querySelectorAll("#sl2-hits button");
              for (var i = 0; i < buttons.length; i += 1) {
                if ((buttons[i].textContent || "").indexOf(${JSONObject.quote(name)}) >= 0) hit = buttons[i];
              }
              if (!hit) return {ok:false};
              var r = hit.getBoundingClientRect();
              return {ok:r.height > 0 && r.width > 0};
            })()
        """.trimIndent(), timeoutMs)
        true
    } catch (_: AssertionError) {
        false
    }
}

internal fun seeCamera(activity: Activity, timeoutMs: Long): Boolean {
    return try {
        until(activity, """
            (function(){
              var tab = document.querySelector("#sl2 .sl2-nav [data-tab='esplora']");
              if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
              var cat = document.querySelector("[data-act='catalog'][data-cat='bodies']");
              if (cat && !document.querySelector(".sl2-main[data-catalog='bodies']")) cat.click();
              var find = document.querySelector("#sl2-find");
              if (!find) return {ok:false, step:"find"};
              if (find.value !== "ZZ Test Cam") {
                find.focus();
                find.value = "ZZ Test Cam";
                find.dispatchEvent(new Event("input", {bubbles:true}));
              }
              var card = document.querySelector("[data-body-card='zz-test-cam']");
              if (!card) return {ok:false, step:"card"};
              var r = card.getBoundingClientRect();
              return {ok:r.height > 0};
            })()
        """.trimIndent(), timeoutMs)
        true
    } catch (_: AssertionError) {
        false
    }
}
