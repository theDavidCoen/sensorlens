package it.sensorlens.app.smoke

import android.app.Activity
import android.app.Instrumentation
import android.content.Intent
import android.os.Build
import android.os.SystemClock
import android.webkit.CookieManager
import android.webkit.WebSettings
import androidx.test.espresso.intent.Intents
import androidx.test.espresso.intent.matcher.IntentMatchers.hasAction
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import it.sensorlens.app.BuildConfig
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class SmokeShellTest {
    @Test(timeout = 120000)
    fun coldStartCalculates() {
        val activity = launch()
        try {
            awaitReady(activity)
            val calc = until(activity, """
                (function(){
                  if (typeof setMode === "function") setMode("mm");
                  var foc = document.getElementById("foc");
                  var ap = document.getElementById("ap");
                  if (!foc || !ap || typeof choose !== "function" || typeof flush !== "function") return {ok:false};
                  foc.value = "23";
                  ap.value = "1.8";
                  choose("apsc-fuji");
                  flush();
                  var f = (document.getElementById("rFoc") || {}).innerText || "";
                  var a = (document.getElementById("rAp") || {}).innerText || "";
                  return {ok: f.indexOf("35") >= 0 && (a.indexOf("2,8") >= 0 || a.indexOf("2.8") >= 0), f:f, a:a};
                })()
            """.trimIndent(), 10000)
            assertTrue(calc.toString(), calc.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun saveReachesCreateDocument() {
        val activity = launch()
        try {
            awaitReady(activity)
            openBackup(activity)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_CREATE_DOCUMENT)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_CANCELED, null),
                )
                tap(activity, "[data-act='save-backup']")
                SystemClock.sleep(800)
                val create = Intents.getIntents().lastOrNull { it.action == Intent.ACTION_CREATE_DOCUMENT }
                assertTrue(create != null)
                assertEquals("application/json", create!!.type)
                assertTrue(create.getStringExtra(Intent.EXTRA_TITLE).orEmpty().matches(Regex("sensorlens-corredo-\\d{4}-\\d{2}-\\d{2}\\.json")))
            }
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun importReachesOpenDocument() {
        val activity = launch()
        try {
            awaitReady(activity)
            openBackup(activity)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_CANCELED, null),
                )
                tap(activity, "label:has(#sl2-kit-file)")
                SystemClock.sleep(800)
                val open = Intents.getIntents().lastOrNull { it.action == Intent.ACTION_OPEN_DOCUMENT }
                assertTrue(open != null)
                val types = open!!.getStringArrayExtra(Intent.EXTRA_MIME_TYPES)?.toList().orEmpty()
                assertTrue(types.contains("application/json"))
                assertTrue(types.contains("text/plain"))
                assertTrue(types.contains("application/octet-stream"))
            }
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun shareReachesTheChooser() {
        val activity = launch()
        try {
            awaitReady(activity)
            eval(webView(activity), """
                (function(){
                  var b = document.createElement("button");
                  b.id = "sl-share";
                  b.type = "button";
                  b.textContent = "condividi";
                  b.style.cssText = "position:fixed;left:8px;top:96px;z-index:99999;width:160px;height:48px";
                  b.addEventListener("click", function(){ navigator.share({text:"SensorLens"}); });
                  document.documentElement.appendChild(b);
                  return {ok:true};
                })()
            """.trimIndent())
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_CHOOSER)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_CANCELED, null),
                )
                tap(activity, "#sl-share")
                val deadline = SystemClock.uptimeMillis() + 8000
                var found = false
                while (SystemClock.uptimeMillis() < deadline) {
                    if (Intents.getIntents().any { it.action == Intent.ACTION_CHOOSER }) {
                        found = true
                        break
                    }
                    SystemClock.sleep(100)
                }
                assertTrue(found)
            }
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun fileChooserCallbackFires() {
        val activity = launch()
        try {
            awaitReady(activity)
            openBackup(activity)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_CANCELED, null),
                )
                tap(activity, "label:has(#sl2-kit-file)")
                SystemClock.sleep(800)
                assertTrue(Intents.getIntents().any { it.action == Intent.ACTION_OPEN_DOCUMENT })
            }
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun backFromHomeFinishes() {
        val activity = launch()
        try {
            awaitReady(activity)
            pressBack()
            assertTrue(activity.isFinishing || activity.isDestroyed)
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun webViewSettingsStayStrictAndDebuggingIsOff() {
        assertFalse(BuildConfig.WEBVIEW_DEBUGGING)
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
                check("windows-auto", !settings.javaScriptCanOpenWindowsAutomatically)
                check("multiple", settings.supportMultipleWindows())
                check("zoom", !settings.supportZoom())
                check("gesture-media", settings.mediaPlaybackRequiresUserGesture)
                if (Build.VERSION.SDK_INT >= 26) check("safe-browsing", !settings.safeBrowsingEnabled)
                check("cookies", !CookieManager.getInstance().acceptCookie())
            }
            assertTrue(problems.toString(), problems.isEmpty())
        } finally {
            finish(activity)
        }
    }
}
