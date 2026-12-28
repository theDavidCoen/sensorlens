package it.sensorlens.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class CatalogueStoreTest {
    private class Fake : Fetcher {
        val calls = ArrayList<String>()
        val headers = ArrayList<Map<String, String>>()
        val queue = ArrayDeque<FetchResult>()
        override fun get(url: String, headers: Map<String, String>, cap: Int): FetchResult {
            calls.add(url)
            this.headers.add(headers)
            if (queue.isEmpty()) return FetchResult(0, emptyMap(), ByteArray(0), true, false)
            return queue.removeFirst()
        }
    }

    private fun lenses(n: Int, stamp: String) = jsonList("lenses", n, stamp)
    private fun cameras(n: Int, stamp: String) = jsonList("cameras", n, stamp)

    private fun jsonList(key: String, n: Int, stamp: String): ByteArray {
        val sb = StringBuilder()
        sb.append("{\"updated_at\":\"").append(stamp).append("\",\"").append(key).append("\":[")
        for (i in 0 until n) {
            if (i > 0) sb.append(',')
            sb.append("{\"u\":\"id").append(i).append("\"}")
        }
        sb.append("]}")
        return sb.toString().toByteArray()
    }

    private fun ok(body: ByteArray, headers: Map<String, String> = emptyMap(), status: Int = 200) =
        FetchResult(status, headers.mapValues { listOf(it.value) }, body, status !in 200..299 && status != 304, false)

    private fun store(fake: Fake, bundled: Map<String, ByteArray> = emptyMap(), dir: File, clock: () -> Long = { 1_000L }): CatalogueStore {
        return CatalogueStore(
            "https://www.sensorlens.it",
            fake,
            dir,
            { bundled[it] },
            clock,
        )
    }

    @Test
    fun networkFirstThen304KeepsBodyAndCopiesHeaders() {
        val dir = temp()
        val fake = Fake()
        val body = lenses(120, "2026-12-14T10:00:00Z")
        fake.queue.add(ok(body, mapOf("ETag" to "\"a\"", "X-Lenses-State" to "fresh", "X-Lenses-Updated-At" to "2026-12-14T10:00:00Z")))
        val s = store(fake, dir = dir)
        val first = s.serve("/lenses.json")
        assertEquals(200, first.status)
        assertEquals("network", first.source)
        assertEquals("fresh", first.headers["X-Lenses-State"])
        fake.queue.add(
            ok(
                ByteArray(0),
                mapOf(
                    "ETag" to "\"b\"",
                    "X-Lenses-State" to "updating",
                    "X-Lenses-Updated-At" to "2026-12-15T00:00:00Z",
                    "X-Lenses-TTL" to "60",
                ),
                304,
            ),
        )
        val second = s.serve("/lenses.json")
        assertEquals(200, second.status)
        assertTrue(second.body.contentEquals(body))
        assertEquals("updating", second.headers["X-Lenses-State"])
        assertEquals("\"b\"", second.headers["ETag"])
        assertEquals("60", second.headers["X-Lenses-TTL"])
        assertEquals("\"a\"", fake.headers[1]["If-None-Match"])
        s.shutdown()
    }

    @Test
    fun shortAndOlderBodiesDoNotReplaceTheCache() {
        val dir = temp()
        val fake = Fake()
        val good = lenses(120, "2026-12-14T12:00:00Z")
        fake.queue.add(ok(good, mapOf("ETag" to "\"1\"")))
        val s = store(fake, dir = dir)
        assertEquals(200, s.serve("/lenses.json").status)
        fake.queue.add(ok(lenses(99, "2026-12-15T00:00:00Z"), mapOf("ETag" to "\"2\"")))
        val short = s.serve("/lenses.json")
        assertTrue(short.body.contentEquals(good))
        assertEquals("cache", short.source)
        fake.queue.add(ok(lenses(120, "2026-12-14T01:00:00Z"), mapOf("ETag" to "\"3\"")))
        val older = s.serve("/lenses.json")
        assertTrue(older.body.contentEquals(good))
        fake.queue.add(ok(lenses(130, "2026-12-14T12:00:00Z"), mapOf("ETag" to "\"4\"")))
        val equal = s.serve("/lenses.json")
        assertEquals(130, org.json.JSONObject(String(equal.body)).getJSONArray("lenses").length())
        fake.queue.add(ok(lenses(140, "2026-12-16T00:00:00Z"), mapOf("ETag" to "\"5\"")))
        val later = s.serve("/lenses.json")
        assertEquals(140, org.json.JSONObject(String(later.body)).getJSONArray("lenses").length())
        s.shutdown()
    }

    @Test
    fun dateOnlyVersusOffsetAndUnparsable() {
        val dir = temp()
        val fake = Fake()
        val embedded = lenses(120, "2026-11-10")
        fake.queue.add(ok(embedded, mapOf("ETag" to "\"e\"")))
        val s = store(fake, dir = dir)
        s.serve("/lenses.json")
        fake.queue.add(ok(lenses(120, "2026-11-10T00:30:00+01:00"), mapOf("ETag" to "\"early\"")))
        val early = s.serve("/lenses.json")
        assertTrue(early.body.contentEquals(embedded))
        fake.queue.add(ok(lenses(121, "2026-11-10T01:00:00Z"), mapOf("ETag" to "\"later\"")))
        val later = s.serve("/lenses.json")
        assertEquals(121, org.json.JSONObject(String(later.body)).getJSONArray("lenses").length())
        fake.queue.add(ok(lenses(122, "not-a-date"), mapOf("ETag" to "\"bad\"")))
        val odd = s.serve("/lenses.json")
        assertEquals(122, org.json.JSONObject(String(odd.body)).getJSONArray("lenses").length())
        s.shutdown()
    }

    @Test
    fun camerasNeedTwenty() {
        val dir = temp()
        val fake = Fake()
        val good = cameras(25, "2026-12-15T00:00:00+01:00")
        fake.queue.add(ok(good, mapOf("ETag" to "\"c\"")))
        val s = store(fake, dir = dir)
        assertEquals("network", s.serve("/fotocamere.json").source)
        fake.queue.add(ok(cameras(19, "2026-12-16T00:00:00Z"), mapOf("ETag" to "\"d\"")))
        assertTrue(s.serve("/fotocamere.json").body.contentEquals(good))
        s.shutdown()
    }

    @Test
    fun negativeCacheSkipsTheNetworkAndServesTheBundle() {
        val dir = temp()
        val fake = Fake()
        val snap = lenses(110, "2026-11-10")
        fake.queue.add(FetchResult(429, emptyMap(), ByteArray(0), true, false))
        var now = 10_000L
        val s = store(fake, mapOf("lenses.json" to snap), dir) { now }
        val first = s.serve("/lenses.json")
        assertEquals("bundled", first.source)
        assertTrue(first.body.contentEquals(snap))
        val calls = fake.calls.size
        now += 1_000
        val second = s.serve("/lenses.json")
        assertEquals(calls, fake.calls.size)
        assertEquals("bundled", second.source)
        now += SiteConfig.NEGATIVE_MS + 5
        fake.queue.add(ok(lenses(150, "2026-12-20T00:00:00Z"), mapOf("ETag" to "\"n\"")))
        assertEquals("network", s.serve("/lenses.json").source)
        s.shutdown()
    }

    @Test
    fun redirectIsAFailure() {
        val dir = temp()
        val fake = Fake()
        val snap = lenses(110, "2026-11-10")
        fake.queue.add(FetchResult(302, mapOf("Location" to listOf("https://evil.example/")), ByteArray(0), true, false))
        val s = store(fake, mapOf("lenses.json" to snap), dir)
        assertEquals("bundled", s.serve("/lenses.json").source)
        assertEquals(1, fake.calls.size)
        assertTrue(fake.calls[0].startsWith("https://www.sensorlens.it/"))
        s.shutdown()
    }

    @Test
    fun imageOrderAndTruncation() {
        val dir = temp()
        val fake = Fake()
        val webp = webp(32)
        val bundled = webp(16)
        var now = 1_000L
        val s = store(fake, mapOf("cam-img/abc.webp" to bundled), dir) { now }
        fake.queue.add(ok(webp, mapOf("ETag" to "\"img\"", "Content-Type" to "image/webp")))
        val net = s.serve("/cam-img/abc.webp")
        assertEquals("network", net.source)
        assertTrue(net.body.contentEquals(webp))
        val cached = s.serve("/cam-img/abc.webp")
        assertEquals("cache", cached.source)
        assertEquals(1, fake.calls.size)
        now += SiteConfig.IMAGE_FRESH_MS + 10
        fake.queue.add(FetchResult(0, emptyMap(), ByteArray(0), true, false))
        val stale = s.serve("/cam-img/abc.webp")
        assertEquals("cache", stale.source)
        assertTrue(stale.body.contentEquals(webp))
        val broken = webp(20).copyOf(10)
        fake.queue.add(ok(broken, mapOf("ETag" to "\"bad\"", "Content-Length" to "20")))
        val kept = s.serve("/cam-img/abc.webp")
        assertTrue(kept.body.contentEquals(webp))
        s.shutdown()
    }

    @Test
    fun imageSignatures() {
        assertTrue(webpOk(webp(24)))
        assertFalse(webpOk(webp(24).copyOf(10)))
        val png = ByteArray(24)
        byteArrayOf(0x89.toByte(), 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a).copyInto(png)
        "IEND".toByteArray().copyInto(png, 16)
        assertTrue(pngOk(png))
        assertFalse(pngOk(png.copyOf(20)))
        val jpg = byteArrayOf(0xff.toByte(), 0xd8.toByte(), 0x00, 0xff.toByte(), 0xd9.toByte())
        assertTrue(jpegOk(jpg))
        assertFalse(jpegOk(jpg.copyOf(4)))
        val avif = ByteArray(16)
        avif[3] = 16
        "ftyp".toByteArray().copyInto(avif, 4)
        assertTrue(avifOk(avif))
        avif[3] = 40
        assertFalse(avifOk(avif))
        assertFalse(imageOk(ByteArray(100), 100, null))
    }

    @Test
    fun decodedCapAndFiveHundred() {
        val dir = temp()
        val fake = Fake()
        val snap = """{"ok":true}""".toByteArray()
        fake.queue.add(FetchResult(200, mapOf("Content-Length" to listOf((SiteConfig.JSON_CAP + 1).toString())), ByteArray(4), false, false))
        val s = store(fake, mapOf("update-status.json" to snap), dir)
        assertEquals("bundled", s.serve("/update-status.json").source)
        fake.queue.add(FetchResult(503, emptyMap(), ByteArray(0), true, false))
        assertEquals("bundled", s.serve("/update-status.json").source)
        val before = fake.calls.size
        assertEquals("bundled", s.serve("/update-status.json").source)
        assertEquals(before, fake.calls.size)
        s.shutdown()
    }

    @Test
    fun lruDropsTheOldestImage() {
        val dir = temp()
        val fake = Fake()
        var now = 1_000L
        val s = store(fake, dir = dir) { now }
        val big = webp(200_000)
        fake.queue.add(ok(big, mapOf("ETag" to "\"1\"")))
        s.serve("/lens-img/old.webp")
        now += 5_000
        repeat(220) { i ->
            fake.queue.add(ok(big, mapOf("ETag" to "\"$i\"")))
            now += 10
            s.serve("/lens-img/n$i.webp")
        }
        val folder = File(dir, "catalogue/lens-img")
        val left = folder.listFiles { f -> f.isFile && !f.name.endsWith(".meta") && !f.name.contains(".tmp") }?.size ?: 0
        assertTrue("left=$left", left < 220)
        assertTrue(File(folder, "n219.webp").isFile)
        s.shutdown()
    }

    @Test
    fun waitTimeoutFallsBackWithoutThrowing() {
        val dir = temp()
        val snap = lenses(110, "2026-11-10")
        val blocked = BlockingFetcher()
        val missing = CatalogueStore(
            "https://www.sensorlens.it",
            blocked,
            dir,
            { null },
            { 1_000L },
            250L,
        )
        val absent = serveWithin(missing, "/lenses.json", 2000)
        assertEquals(404, absent.status)
        missing.shutdown()

        val bundledDir = temp()
        val bundled = CatalogueStore(
            "https://www.sensorlens.it",
            blocked,
            bundledDir,
            { if (it == "lenses.json") snap else null },
            { 1_000L },
            250L,
        )
        val fromBundle = serveWithin(bundled, "/lenses.json", 2000)
        assertEquals(200, fromBundle.status)
        assertEquals("bundled", fromBundle.source)
        assertTrue(fromBundle.body.contentEquals(snap))
        bundled.shutdown()

        val cacheDir = temp()
        val fake = Fake()
        val cachedBody = lenses(120, "2026-12-14T10:00:00Z")
        fake.queue.add(ok(cachedBody, mapOf("ETag" to "\"keep\"")))
        val primed = store(fake, dir = cacheDir)
        assertEquals("network", primed.serve("/lenses.json").source)
        primed.shutdown()
        val stalled = CatalogueStore(
            "https://www.sensorlens.it",
            blocked,
            cacheDir,
            { if (it == "lenses.json") snap else null },
            { 1_000L },
            250L,
        )
        val fromCache = serveWithin(stalled, "/lenses.json", 2000)
        assertEquals(200, fromCache.status)
        assertEquals("cache", fromCache.source)
        assertTrue(fromCache.body.contentEquals(cachedBody))
        stalled.shutdown()
        blocked.release()
    }

    @Test
    fun writeFailureKeepsTheExistingDiskCache() {
        val dir = temp()
        val fake = Fake()
        val cachedBody = lenses(120, "2026-12-14T10:00:00Z")
        val snap = lenses(110, "2026-11-10")
        fake.queue.add(ok(cachedBody, mapOf("ETag" to "\"disk\"")))
        val s = store(fake, mapOf("lenses.json" to snap), dir)
        assertEquals("network", s.serve("/lenses.json").source)
        val catalogue = File(dir, "catalogue")
        assertTrue(catalogue.setWritable(false, false))
        try {
            fake.queue.add(ok(lenses(130, "2026-12-16T00:00:00Z"), mapOf("ETag" to "\"next\"")))
            val kept = s.serve("/lenses.json")
            assertEquals(200, kept.status)
            assertEquals("cache", kept.source)
            assertTrue(kept.body.contentEquals(cachedBody))
        } finally {
            catalogue.setWritable(true, false)
            s.shutdown()
        }
    }

    @Test
    fun corruptMetaFallsBackWithoutThrowing() {
        val dir = temp()
        val fake = Fake()
        val cachedBody = lenses(120, "2026-12-14T10:00:00Z")
        val snap = lenses(110, "2026-11-10")
        fake.queue.add(ok(cachedBody, mapOf("ETag" to "\"disk\"")))
        val s = store(fake, mapOf("lenses.json" to snap), dir)
        assertEquals("network", s.serve("/lenses.json").source)
        File(dir, "catalogue/lenses.json.meta").writeText("etag=%ZZ\nctype=application/json\nfetched=1\n")
        fake.queue.add(ok(lenses(140, "2026-12-18T00:00:00Z"), mapOf("ETag" to "\"later\"")))
        val served = s.serve("/lenses.json")
        assertEquals(200, served.status)
        assertEquals("bundled", served.source)
        assertTrue(served.body.contentEquals(snap))
        s.shutdown()
    }

    @Test
    fun notModifiedKeepsTheFixedMime() {
        val dir = temp()
        val fake = Fake()
        val body = lenses(120, "2026-12-14T10:00:00Z")
        fake.queue.add(ok(body, mapOf("ETag" to "\"a\"", "Content-Type" to "application/json")))
        val s = store(fake, dir = dir)
        val first = s.serve("/lenses.json")
        assertEquals("application/json", first.mime)
        fake.queue.add(
            ok(
                ByteArray(0),
                mapOf("ETag" to "\"a\"", "Content-Type" to "text/html"),
                304,
            ),
        )
        val notModified = s.serve("/lenses.json")
        assertEquals(200, notModified.status)
        assertEquals("application/json", notModified.mime)
        assertTrue(notModified.body.contentEquals(body))
        fake.queue.add(
            ok(
                body,
                mapOf("ETag" to "\"a\"", "Content-Type" to "text/html"),
                200,
            ),
        )
        val sameTag = s.serve("/lenses.json")
        assertEquals(200, sameTag.status)
        assertEquals("application/json", sameTag.mime)
        assertTrue(sameTag.body.contentEquals(body))
        s.shutdown()
    }

    private fun serveWithin(store: CatalogueStore, path: String, budgetMs: Long): StoredResponse {
        val box = arrayOfNulls<Any>(1)
        val thread = Thread {
            box[0] = try {
                store.serve(path)
            } catch (error: Exception) {
                error
            }
        }
        thread.start()
        thread.join(budgetMs)
        assertFalse("serve still waiting", thread.isAlive)
        val value = box[0]
        if (value is StoredResponse) return value
        throw AssertionError("serve threw $value")
    }

    private class BlockingFetcher : Fetcher {
        private val gate = java.util.concurrent.CountDownLatch(1)
        override fun get(url: String, headers: Map<String, String>, cap: Int): FetchResult {
            gate.await(30, java.util.concurrent.TimeUnit.SECONDS)
            return FetchResult(0, emptyMap(), ByteArray(0), true, false)
        }
        fun release() {
            gate.countDown()
        }
    }

    @Test
    fun httpFetcherRefusesOtherHosts() {
        val f = HttpFetcher("www.sensorlens.it", 443)
        assertTrue(f.get("http://www.sensorlens.it/lenses.json", emptyMap(), 100).failed)
        assertTrue(f.get("https://evil.example/lenses.json", emptyMap(), 100).failed)
        assertTrue(f.get("https://www.sensorlens.it:444/lenses.json", emptyMap(), 100).failed)
    }

    @Test
    fun readCapStops() {
        val input = java.io.ByteArrayInputStream(ByteArray(100))
        val (bytes, tooBig) = readCapped(input, 40)
        assertTrue(tooBig)
        assertEquals(40, bytes.size)
    }

    @Test
    fun stampsMatchDateParse() {
        val day = parseStamp("2026-11-10")
        val early = parseStamp("2026-11-10T00:30:00+01:00")
        val later = parseStamp("2026-11-10T00:00:01Z")
        assertTrue(early != null && day != null && early < day)
        assertTrue(later != null && day != null && later > day)
        assertEquals(null, parseStamp("nope"))
    }

    private fun webp(size: Int): ByteArray {
        val b = ByteArray(size)
        "RIFF".toByteArray().copyInto(b)
        val payload = size - 8
        b[4] = (payload and 0xff).toByte()
        b[5] = ((payload shr 8) and 0xff).toByte()
        b[6] = ((payload shr 16) and 0xff).toByte()
        b[7] = ((payload shr 24) and 0xff).toByte()
        "WEBP".toByteArray().copyInto(b, 8)
        return b
    }

    private fun temp(): File {
        val dir = File(System.getProperty("java.io.tmpdir"), "sl-cat-" + System.nanoTime())
        dir.mkdirs()
        return dir
    }
}
