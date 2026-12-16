package it.sensorlens.app.smoke

import android.app.Activity
import android.content.Intent
import android.os.SystemClock
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.webkit.WebView
import androidx.test.espresso.Espresso
import androidx.test.espresso.intent.Intents
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

internal fun launch(): Activity {
    val inst = InstrumentationRegistry.getInstrumentation()
    val intent = Intent(Intent.ACTION_MAIN).apply {
        setClassName(inst.targetContext.packageName, "it.sensorlens.app.MainActivity")
        addCategory(Intent.CATEGORY_LAUNCHER)
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    }
    return inst.startActivitySync(intent)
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
        if (found[0] != null) return found[0]!!
        SystemClock.sleep(100)
    }
    throw AssertionError("the activity has no WebView")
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

internal fun tap(activity: Activity, selector: String) {
    val web = webView(activity)
    val raw = eval(web, """
        (function(){
          var el = document.querySelector(${JSONObject.quote(selector)});
          if (!el) return {ok:false};
          el.scrollIntoView({block:"center", inline:"center"});
          var r = el.getBoundingClientRect();
          if (r.width < 1 || r.height < 1) return {ok:false};
          return {ok:true, x:r.left + r.width / 2, y:r.top + r.height / 2, css:window.innerWidth};
        })()
    """.trimIndent())
    val obj = JSONObject(raw)
    if (!obj.optBoolean("ok")) throw AssertionError("no tap target $selector $raw")
    val loc = IntArray(2)
    InstrumentationRegistry.getInstrumentation().runOnMainSync { web.getLocationOnScreen(loc) }
    val scale = web.width / obj.getDouble("css").toFloat().coerceAtLeast(1f)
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

internal fun withIntents(block: () -> Unit) {
    Intents.init()
    try {
        block()
    } finally {
        Intents.release()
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
