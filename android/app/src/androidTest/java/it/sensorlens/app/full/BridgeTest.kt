package it.sensorlens.app.full

import android.app.Activity
import android.app.Instrumentation
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.SystemClock
import java.io.File
import androidx.test.espresso.intent.Intents
import androidx.test.espresso.intent.matcher.IntentMatchers.hasAction
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import it.sensorlens.app.ShareResultReceiver
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class BridgeTest {
    @Test(timeout = 180000)
    fun saveFileWritesTheBackupAndTheImportRestoresIt() {
        val activity = launch()
        try {
            awaitReady(activity)
            seedKit(activity)
            openBackup(activity)
            val before = until(activity, """
                (function(){
                  var el = document.querySelector("#sl2-backup");
                  return {ok: !!(el && el.value && el.value.indexOf("{") === 0), text: el ? el.value : ""};
                })()
            """.trimIndent(), 8000)
            val text = before.getString("text")
            val (file, uri) = sharedFile("sample-backup.json")
            if (file.exists()) file.delete()
            val toasted = awaitToast("File salvato") {
                withIntents {
                    Intents.intending(hasAction(Intent.ACTION_CREATE_DOCUMENT)).respondWith(
                        Instrumentation.ActivityResult(Activity.RESULT_OK, Intent().setData(uri)),
                    )
                    tap(activity, "[data-act='save-backup']")
                    SystemClock.sleep(500)
                    val create = Intents.getIntents().last { it.action == Intent.ACTION_CREATE_DOCUMENT }
                    assertEquals("application/json", create.type)
                    assertTrue(create.getStringExtra(Intent.EXTRA_TITLE).orEmpty().matches(TITLE))
                }
            }
            assertTrue(toasted)
            assertEquals(text, file.readText())
            persistSampleBackup(text)
            eval(webView(activity), "(function(){ var el=document.querySelector(\"[data-act='reset']\"); if(el) el.click(); return {ok:true}; })()")
            SystemClock.sleep(400)
            openBackup(activity)
            val cleared = until(activity, """
                (function(){
                  var el = document.querySelector("#sl2-backup");
                  return {ok: !!(el && el.value !== ${org.json.JSONObject.quote(text)})};
                })()
            """.trimIndent(), 8000)
            assertTrue(cleared.optBoolean("ok"))
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_OK, Intent().setData(uri)),
                )
                tap(activity, "label:has(#sl2-kit-file)")
                waitForIntent(Intent.ACTION_OPEN_DOCUMENT)
            }
            val restored = until(activity, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='corredo']");
                  if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
                  if (!document.querySelector("#sl2-backup")) {
                    var btn = document.querySelector("[data-act='sheet'][data-sheet='backup']");
                    if (btn) btn.click();
                  }
                  var el = document.querySelector("#sl2-backup");
                  return {ok: !!(el && el.value === ${org.json.JSONObject.quote(text)})};
                })()
            """.trimIndent(), 15000)
            assertTrue(restored.toString(), restored.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun saveCancelShowsNothingAndAWriteErrorShowsTheFailureToast() {
        val activity = launch()
        try {
            awaitReady(activity)
            openBackup(activity)
            val saved = awaitToast("File salvato") {
                withIntents {
                    Intents.intending(hasAction(Intent.ACTION_CREATE_DOCUMENT)).respondWith(cancelled())
                    tap(activity, "[data-act='save-backup']")
                    waitForIntent(Intent.ACTION_CREATE_DOCUMENT)
                }
            }
            assertFalse(saved)
            val still = until(activity, "(function(){ return {ok:!!document.querySelector(\"[data-act='save-backup']\")}; })()", 5000)
            assertTrue(still.optBoolean("ok"))
            val failed = awaitToast("Salvataggio non riuscito") {
                withIntents {
                    Intents.intending(hasAction(Intent.ACTION_CREATE_DOCUMENT)).respondWith(
                        Instrumentation.ActivityResult(Activity.RESULT_OK, Intent().setData(Uri.parse("content://it.sensorlens.app.missing/item"))),
                    )
                    tap(activity, "[data-act='save-backup']")
                    waitForIntent(Intent.ACTION_CREATE_DOCUMENT)
                }
            }
            assertTrue(failed)
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun cancelledImportShowsNoError() {
        val activity = launch()
        try {
            awaitReady(activity)
            openBackup(activity)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(cancelled())
                tap(activity, "label:has(#sl2-kit-file)")
                waitForIntent(Intent.ACTION_OPEN_DOCUMENT)
            }
            SystemClock.sleep(600)
            val state = until(activity, """
                (function(){
                  var err = document.querySelector("[data-backup-error='1']");
                  return {ok: !err, text: err ? err.textContent : ""};
                })()
            """.trimIndent(), 5000)
            assertTrue(state.toString(), state.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun unreadableAndOversizedImportsShowItalianErrors() {
        val activity = launch()
        try {
            awaitReady(activity)
            openBackup(activity)
            val (bad, badUri) = sharedFile("bad.json")
            bad.writeText("not-json")
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_OK, Intent().setData(badUri)),
                )
                tap(activity, "label:has(#sl2-kit-file)")
                waitForIntent(Intent.ACTION_OPEN_DOCUMENT)
            }
            val unread = until(activity, """
                (function(){
                  var el = document.querySelector("[data-backup-error='1']");
                  return {ok: !!(el && (el.textContent || "").indexOf("Backup non riconosciuto") >= 0), text: el ? el.textContent : ""};
                })()
            """.trimIndent(), 10000)
            assertTrue(unread.toString(), unread.optBoolean("ok"))
            val (big, bigUri) = sharedFile("big.json")
            big.writeText("x".repeat(300 * 1024))
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_OK, Intent().setData(bigUri)),
                )
                tap(activity, "label:has(#sl2-kit-file)")
                waitForIntent(Intent.ACTION_OPEN_DOCUMENT)
            }
            val huge = until(activity, """
                (function(){
                  var el = document.querySelector("[data-backup-error='1']");
                  return {ok: !!(el && (el.textContent || "").indexOf("troppo grande") >= 0), text: el ? el.textContent : ""};
                })()
            """.trimIndent(), 10000)
            assertTrue(huge.toString(), huge.optBoolean("ok"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 180000)
    fun shareDismissalKeepsTheRecapAndAPickClosesIt() {
        val activity = launch()
        try {
            awaitReady(activity)
            seedKit(activity)
            openRecap(activity)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_CHOOSER)).respondWith(cancelled())
                tap(activity, "[data-act='recap-more']")
                val shown = waitForChooser()
                assertTrue(shown)
                val chooser = Intents.getIntents().last { it.action == Intent.ACTION_CHOOSER }
                @Suppress("DEPRECATION")
                val inner = chooser.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)
                assertNotNull(inner)
                assertEquals(Intent.ACTION_SEND, inner!!.action)
                assertNotNull(inner.clipData)
                assertTrue(inner.flags and Intent.FLAG_GRANT_READ_URI_PERMISSION != 0)
                @Suppress("DEPRECATION")
                val stream = inner.getParcelableExtra<Uri>(Intent.EXTRA_STREAM)
                assertNotNull(stream)
                assertNotNull(chooser.clipData)
                val inst = InstrumentationRegistry.getInstrumentation()
                inst.runOnMainSync {
                    inst.callActivityOnPause(activity)
                    inst.callActivityOnResume(activity)
                }
                SystemClock.sleep(800)
                val open = until(activity, "(function(){ return {ok:!!document.querySelector('.sl2-recap')}; })()", 5000)
                assertTrue(open.optBoolean("ok"))
            }
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_CHOOSER)).respondWith(cancelled())
                tap(activity, "[data-act='recap-more']")
                assertTrue(waitForChooser())
                val ctx = InstrumentationRegistry.getInstrumentation().targetContext
                ctx.sendBroadcast(Intent(ctx, ShareResultReceiver::class.java))
                val closed = until(activity, "(function(){ return {ok:!document.querySelector('.sl2-recap')}; })()", 8000)
                assertTrue(closed.toString(), closed.optBoolean("ok"))
            }
            openRecap(activity)
            val failed = withChooserFailure(activity)
            assertTrue(failed)
        } finally {
            finish(activity)
        }
    }
}

private val TITLE = Regex("sensorlens-corredo-\\d{4}-\\d{2}-\\d{2}\\.json")

private fun openRecap(activity: Activity) {
    until(activity, """
        (function(){
          var close = document.querySelector("[data-act='success-close']");
          if (close) { close.click(); return {ok:false, step:"success"}; }
          var recap = document.querySelector("[data-act='bag-recap']");
          if (recap && !document.querySelector("[data-act='recap-more']")) { recap.click(); }
          var more = document.querySelector("[data-act='recap-more']");
          if (more && !more.disabled) return {ok:true};
          var tab = document.querySelector("#sl2 .sl2-nav [data-tab='corredo']");
          if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
          if (!document.querySelector("[data-act='bag-go']") && !document.querySelector("[data-act='bag-recap']")) {
            var open = document.querySelector("[data-act='sheet'][data-sheet='bag']");
            if (open) open.click();
          }
          var go = document.querySelector("[data-act='bag-go']");
          if (go && !go.disabled) go.click();
          return {ok:false, step:"recap", bag:!!document.querySelector("[data-act='bag-go']"), disabled: !!(go && go.disabled)};
        })()
    """.trimIndent(), 20000)
}

private fun waitForChooser(): Boolean {
    val deadline = SystemClock.uptimeMillis() + 8000
    while (SystemClock.uptimeMillis() < deadline) {
        if (Intents.getIntents().any { it.action == Intent.ACTION_CHOOSER }) return true
        SystemClock.sleep(100)
    }
    return false
}

private fun withChooserFailure(activity: Activity): Boolean {
    var closed = false
    withIntents {
        Intents.intending(hasAction(Intent.ACTION_CHOOSER)).respondWithFunction {
            throw ActivityNotFoundException("no handler")
        }
        tap(activity, "[data-act='recap-more']")
        SystemClock.sleep(800)
        val state = eval(webView(activity), "(function(){ return {ok:true, open:!!document.querySelector('.sl2-recap')}; })()")
        closed = state.contains("\"open\":false")
    }
    return closed
}
