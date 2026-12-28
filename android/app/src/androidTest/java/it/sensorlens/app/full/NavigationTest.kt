package it.sensorlens.app.full

import android.app.Activity
import android.app.Instrumentation
import android.content.ActivityNotFoundException
import android.content.Intent
import android.os.SystemClock
import androidx.test.espresso.intent.Intents
import androidx.test.espresso.intent.matcher.IntentMatchers.hasAction
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import it.sensorlens.app.InterceptProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class NavigationTest {
    @Test(timeout = 180000)
    fun realAnchorsStayInsideOrLeaveForTheSystem() {
        val activity = launch()
        try {
            awaitReady(activity)
            openAbout(activity)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_VIEW)).respondWith(cancelled())
                tap(activity, "a.about-row[href='privacy-cookie.html']")
                val inside = until(activity, """
                    (function(){ return {ok: location.pathname.indexOf("privacy-cookie.html") >= 0, path: location.pathname}; })()
                """.trimIndent(), 10000)
                assertTrue(inside.toString(), inside.optBoolean("ok"))
                assertTrue(Intents.getIntents().none { it.action == Intent.ACTION_VIEW })
                pressBack()
                until(activity, """
                    (function(){ return {ok: location.pathname.indexOf("privacy-cookie.html") < 0}; })()
                """.trimIndent(), 10000)
                openAbout(activity)
                tap(activity, "a.about-row[href^='https://github.com']")
                SystemClock.sleep(500)
                val repo = Intents.getIntents().lastOrNull { it.action == Intent.ACTION_VIEW }
                assertTrue(repo?.dataString?.contains("github.com") == true)
                assertTrue(pageUrl(activity).startsWith("https://appassets.androidplatform.net/"))
                openLens(activity)
                tap(activity, "a[data-rce='1']")
                SystemClock.sleep(500)
                val rce = Intents.getIntents().lastOrNull { it.action == Intent.ACTION_VIEW && it !== repo }
                assertTrue(rce?.dataString?.startsWith("https://") == true)
                assertTrue(pageUrl(activity).startsWith("https://appassets.androidplatform.net/"))
            }
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun mailtoReachesSendToAndAMissingAppShowsTheToast() {
        val activity = launch()
        try {
            awaitReady(activity)
            openAbout(activity)
            tap(activity, "a.about-row[href='privacy-cookie.html']")
            until(activity, """
                (function(){ return {ok: location.pathname.indexOf("privacy-cookie.html") >= 0}; })()
            """.trimIndent(), 10000)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_SENDTO)).respondWith(cancelled())
                tap(activity, "a[href^='mailto:']")
                SystemClock.sleep(400)
                assertTrue(Intents.getIntents().any { it.action == Intent.ACTION_SENDTO })
            }
            val toasted = awaitToast("Nessuna app può aprire questo collegamento") {
                withIntents {
                    Intents.intending(hasAction(Intent.ACTION_SENDTO)).respondWithFunction {
                        throw ActivityNotFoundException("no mail app")
                    }
                    tap(activity, "a[href^='mailto:']")
                }
            }
            assertTrue(toasted)
            assertTrue(pageUrl(activity).contains("privacy-cookie.html"))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun externalImageIsForbiddenAndLeavesTheCatalogueLogUnchanged() {
        control("""{"op":"listen"}""")
        control("""{"op":"reset"}""")
        InterceptProbe.clear()
        val activity = launch()
        try {
            awaitReady(activity)
            val before = requestPaths()
            eval(webView(activity), """
                (function(){
                  var img = document.createElement("img");
                  img.src = "https://evil.example/pixel.webp";
                  document.documentElement.appendChild(img);
                  fetch("https://evil.example/pixel.webp").then(function(){}, function(){});
                  return {ok:true};
                })()
            """.trimIndent())
            // The shipped CSP can refuse the request before intercept. Ask again
            // from a document on this WebView that does not carry that policy,
            // so the shell answer is the one under test.
            if (!awaitForbidden("evil.example", 2500)) {
                val view = webView(activity)
                InstrumentationRegistry.getInstrumentation().runOnMainSync {
                    view.loadDataWithBaseURL(
                        "https://appassets.androidplatform.net/",
                        "<!doctype html><title>probe</title>",
                        "text/html",
                        "utf-8",
                        null,
                    )
                }
                until(activity, """
                    (function(){ return {ok: document.title === "probe"}; })()
                """.trimIndent(), 8000)
                eval(view, """
                    (function(){
                      var img = document.createElement("img");
                      img.src = "https://evil.example/pixel.webp";
                      document.documentElement.appendChild(img);
                      fetch("https://evil.example/pixel.webp").then(function(){}, function(){});
                      return {ok:true};
                    })()
                """.trimIndent())
                assertTrue(awaitForbidden("evil.example", 8000))
            }
            assertEquals("evil.example", InterceptProbe.host)
            assertEquals(403, InterceptProbe.status)
            assertEquals(before, requestPaths())
            assertTrue(requestPaths().none { it.contains("evil.example") })
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 120000)
    fun windowOpenFollowsTheGestureAndThePolicy() {
        val activity = launch()
        try {
            awaitReady(activity)
            withIntents {
                Intents.intending(hasAction(Intent.ACTION_VIEW)).respondWith(
                    Instrumentation.ActivityResult(Activity.RESULT_CANCELED, null),
                )
                inject(activity, "sl-privacy", "window.open('privacy-cookie.html');")
                tap(activity, "#sl-privacy")
                val opened = until(activity, """
                    (function(){ return {ok: location.pathname.indexOf("privacy-cookie.html") >= 0, path: location.pathname}; })()
                """.trimIndent(), 8000)
                assertTrue(opened.toString(), opened.optBoolean("ok"))
                pressBack()
                until(activity, "(function(){ return {ok: location.pathname.indexOf('privacy-cookie.html') < 0}; })()", 8000)

                inject(activity, "sl-evil", "window.open('https://evil.example/');")
                tap(activity, "#sl-evil")
                SystemClock.sleep(800)
                assertTrue(Intents.getIntents().any { it.action == Intent.ACTION_VIEW && (it.dataString ?: "").contains("evil.example") })
                assertFalse(pageUrl(activity).contains("evil.example"))

                val before = Intents.getIntents().size
                inject(activity, "sl-js", "window.open('javascript:alert(1)');")
                tap(activity, "#sl-js")
                SystemClock.sleep(800)
                assertTrue(Intents.getIntents().size == before)
                assertTrue(pageUrl(activity).startsWith("https://appassets.androidplatform.net/"))

                val scripted = Intents.getIntents().size
                eval(webView(activity), "(function(){ window.open('https://evil.example/no-gesture'); return {ok:true}; })()")
                SystemClock.sleep(500)
                assertEqualsCount(scripted, Intents.getIntents().size)
                inject(activity, "sl-intent", "window.open('intent://scan/#Intent;scheme=example;end');")
                tap(activity, "#sl-intent")
                SystemClock.sleep(800)
                assertTrue(Intents.getIntents().none { (it.dataString ?: "").startsWith("intent:") })
            }
        } finally {
            finish(activity)
        }
    }
}

private fun awaitForbidden(host: String, timeoutMs: Long): Boolean {
    val deadline = SystemClock.uptimeMillis() + timeoutMs
    while (SystemClock.uptimeMillis() < deadline) {
        if (InterceptProbe.host == host && InterceptProbe.status == 403) return true
        SystemClock.sleep(100)
    }
    return InterceptProbe.host == host && InterceptProbe.status == 403
}

private fun openAbout(activity: Activity) {
    until(activity, """
        (function(){
          if (document.querySelector("a.about-row[href='privacy-cookie.html']")) return {ok:true};
          var tab = document.querySelector("#sl2 .sl2-nav [data-tab='guida']");
          if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
          var info = document.querySelector("[data-act='sheet'][data-sheet='about']");
          if (info) info.click();
          return {ok:!!document.querySelector("a.about-row[href='privacy-cookie.html']")};
        })()
    """.trimIndent(), 10000)
}

private fun openLens(activity: Activity) {
    until(activity, """
        (function(){
          if (document.querySelector("a[data-rce='1']")) return {ok:true};
          var tab = document.querySelector("#sl2 .sl2-nav [data-tab='esplora']");
          if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
          var cat = document.querySelector("[data-act='catalog'][data-cat='bodies']");
          if (cat && !document.querySelector(".sl2-main[data-catalog='bodies']")) cat.click();
          var card = document.querySelector("[data-body-card]");
          if (card && !document.querySelector("a[data-rce='1']")) card.click();
          return {ok:!!document.querySelector("a[data-rce='1']")};
        })()
    """.trimIndent(), 15000)
}

private fun inject(activity: Activity, id: String, body: String) {
    eval(webView(activity), """
        (function(){
          var old = document.getElementById("$id");
          if (old) old.remove();
          var b = document.createElement("button");
          b.id = "$id";
          b.type = "button";
          b.textContent = "apri";
          b.style.cssText = "position:fixed;left:8px;top:96px;z-index:99999;width:160px;height:48px";
          b.addEventListener("click", function(){ $body });
          // render() replaces #sl2.innerHTML, and a body child is hidden by
          // html.sl2 body>*:not(#sl2). The gesture button has to live outside both.
          document.documentElement.appendChild(b);
          return {ok:true};
        })()
    """.trimIndent())
    until(activity, """
        (function(){
          var el = document.getElementById("$id");
          if (!el) return {ok:false};
          var r = el.getBoundingClientRect();
          return {ok: r.width > 0 && r.height > 0};
        })()
    """.trimIndent(), 5000)
}

private fun assertEqualsCount(expected: Int, actual: Int) {
    org.junit.Assert.assertEquals(expected, actual)
}
