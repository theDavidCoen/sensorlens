package it.sensorlens.app.full

import android.os.SystemClock
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/**
 * The classic page calls visUpdDates() on https loads, so the poll window also
 * records /update-status.json. Phone UI code does not request the catalogue.
 * Lenses and cameras stay at the counts in plan 3.4a.
 */
@RunWith(AndroidJUnit4::class)
class CatalogueTest {
    @Before
    fun freshCatalogue() {
        control("""{"op":"mode","mode":"fresh"}""")
        control("""{"op":"reset"}""")
        clearCatalogue()
    }

    @Test(timeout = 120000)
    fun offlineBundledSnapshotStillCalculates() {
        control("""{"op":"refuse"}""")
        val activity = launch()
        try {
            awaitReady(activity)
            assertTrue(calculation(activity).optBoolean("ok"))
            assertFalse(seeLens(activity, "ZZ Test 50mm", 4000))
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 180000)
    fun markerLensAndCameraShowAndStayWhenTheServerStops() {
        control("""{"op":"listen"}""")
        control("""{"op":"mode","mode":"fresh"}""")
        val activity = launch()
        try {
            awaitReady(activity)
            assertTrue(seeLens(activity, "ZZ Test 50mm", 20000))
            assertTrue(seeCamera(activity, 20000))
            assertCleanLog()
        } finally {
            finish(activity)
        }
        control("""{"op":"refuse"}""")
        val again = launch()
        try {
            awaitReady(again)
            assertTrue(seeLens(again, "ZZ Test 50mm", 15000))
            assertTrue(seeCamera(again, 15000))
        } finally {
            finish(again)
        }
    }

    @Test(timeout = 180000)
    fun pollShowsTheMarkerOnceAndDoesNotAskAgain() {
        control("""{"op":"listen"}""")
        control("""{"op":"mode","mode":"poll"}""")
        control("""{"op":"reset"}""")
        val started = SystemClock.uptimeMillis()
        val activity = launch()
        try {
            awaitReady(activity)
            val remain = 20000 - (SystemClock.uptimeMillis() - started)
            assertTrue(seeLens(activity, "ZZ Test 50mm", remain.coerceAtLeast(1000)))
            assertTrue("marker was late", SystemClock.uptimeMillis() - started <= 20000)
            val age = status().optDouble("firstLensesAge", -1.0)
            assertTrue(age >= 0)
            val waitMs = ((40.0 - age) * 1000).toLong()
            if (waitMs > 0) SystemClock.sleep(waitMs)
            val paths = requestPaths()
            assertEquals(paths.toString(), 2, paths.count { it == "/lenses.json" })
            assertEquals(paths.toString(), 1, paths.count { it == "/fotocamere.json" })
            val other = paths.filter { it != "/lenses.json" && it != "/fotocamere.json" && it != "/update-status.json" }
            assertTrue(other.toString(), other.isEmpty())
            assertCleanLog()
        } finally {
            finish(activity)
        }
    }

    @Test(timeout = 180000)
    fun notModifiedAndALaterCatalogueBothShowInTheUi() {
        val first = launch()
        try {
            awaitReady(first)
            assertTrue(seeLens(first, "ZZ Test 50mm", 20000))
        } finally {
            finish(first)
        }
        control("""{"op":"reset"}""")
        val second = launch()
        try {
            awaitReady(second)
            assertTrue(seeLens(second, "ZZ Test 50mm", 15000))
            val codes = lensStatuses()
            assertTrue(codes.toString(), codes.contains(304))
        } finally {
            finish(second)
        }
        control("""{"op":"mode","mode":"changed"}""")
        val third = launch()
        try {
            awaitReady(third)
            assertTrue(seeLens(third, "ZZ Test 85mm", 20000))
        } finally {
            finish(third)
        }
    }

    @Test(timeout = 360000)
    fun earlierStampAndFaultsLeaveTheCachedMarker() {
        val primed = launch()
        try {
            awaitReady(primed)
            assertTrue(seeLens(primed, "ZZ Test 50mm", 20000))
        } finally {
            finish(primed)
        }
        control("""{"op":"mode","mode":"earlier"}""")
        val earlier = launch()
        try {
            awaitReady(earlier)
            assertTrue(seeLens(earlier, "ZZ Test 50mm", 15000))
            assertFalse(seeLens(earlier, "ZZ Earlier", 4000))
        } finally {
            finish(earlier)
        }
        for (fault in listOf("redirect", "shape", "short", "truncated", "oversized", "slow", "429")) {
            control("""{"op":"fault","fault":"$fault"}""")
            val activity = launch()
            try {
                awaitReady(activity)
                if (fault == "truncated") assertTrue(seeCamera(activity, 15000))
                assertTrue("$fault dropped the marker", seeLens(activity, "ZZ Test 50mm", 20000))
            } finally {
                finish(activity)
            }
        }
    }

    @Test(timeout = 180000)
    fun anUncachedImageIsRequestedThenServedFromTheBundle() {
        val online = launch()
        try {
            awaitReady(online)
            assertTrue(seeCamera(online, 20000))
            val images = requestPaths().filter { it.startsWith("/cam-img/") }
            assertTrue(images.toString(), images.isNotEmpty())
        } finally {
            finish(online)
        }
        clearCatalogue()
        control("""{"op":"refuse"}""")
        val offline = launch()
        try {
            awaitReady(offline)
            val loaded = until(offline, """
                (function(){
                  var tab = document.querySelector("#sl2 .sl2-nav [data-tab='esplora']");
                  if (tab && tab.getAttribute("aria-current") !== "page") tab.click();
                  var cat = document.querySelector("[data-act='catalog'][data-cat='bodies']");
                  if (cat && !document.querySelector(".sl2-main[data-catalog='bodies']")) cat.click();
                  var imgs = document.querySelectorAll("img");
                  for (var i = 0; i < imgs.length; i += 1) {
                    var src = imgs[i].getAttribute("src") || "";
                    if (src.indexOf("cam-img/") >= 0 && imgs[i].complete && imgs[i].naturalWidth > 0) return {ok:true, src:src};
                  }
                  return {ok:false, n:imgs.length};
                })()
            """.trimIndent(), 20000)
            assertTrue(loaded.toString(), loaded.optBoolean("ok"))
        } finally {
            finish(offline)
        }
    }
}

private fun lensStatuses(): List<Int> {
    val arr = status().getJSONArray("requests")
    val out = mutableListOf<Int>()
    for (i in 0 until arr.length()) {
        val row = arr.getJSONObject(i)
        if (row.getString("path") == "/lenses.json") out.add(row.getInt("status"))
    }
    return out
}

private fun assertCleanLog() {
    val arr = status().getJSONArray("requests")
    assertTrue(arr.length() > 0)
    for (i in 0 until arr.length()) {
        val headers = arr.getJSONObject(i).getJSONObject("headers")
        val names = headers.keys().asSequence().map { it.lowercase() }.toSet()
        assertFalse(names.contains("cookie"))
        assertFalse(names.contains("referer"))
        assertEquals("SensorLensApp/2.5.0", header(headers, "user-agent"))
    }
}

private fun header(headers: JSONObject, name: String): String {
    val keys = headers.keys()
    while (keys.hasNext()) {
        val key = keys.next()
        if (key.equals(name, ignoreCase = true)) return headers.getString(key)
    }
    return ""
}
