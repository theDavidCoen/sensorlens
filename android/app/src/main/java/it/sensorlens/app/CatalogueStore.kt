package it.sensorlens.app

import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.net.URLEncoder
import java.security.MessageDigest
import java.util.concurrent.CompletableFuture
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.ExecutionException
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException

data class StoredResponse(
    val status: Int,
    val mime: String,
    val body: ByteArray,
    val headers: Map<String, String>,
    val source: String,
)

/**
 * Network first for JSON, fresh-cache first for images, then the bundled snapshot.
 * A 304 is never returned to the page: the stored body is served as 200 with the 304 headers.
 * A 429 or 5xx is never returned either: the fallback chain answers and the path is paused for 10 minutes.
 */
class CatalogueStore(
    private val origin: String,
    private val fetcher: Fetcher,
    cacheDir: File,
    private val bundled: (String) -> ByteArray?,
    private val now: () -> Long = { System.currentTimeMillis() },
    private val waitMs: Long = 30_000L,
) {
    private val cacheDir = File(cacheDir, "catalogue")
    private val pool = Executors.newFixedThreadPool(SiteConfig.PARALLEL)
    private val inflight = ConcurrentHashMap<String, CompletableFuture<StoredResponse>>()
    private val negativeUntil = HashMap<String, Long>()

    fun serve(path: String): StoredResponse {
        var pending: CompletableFuture<StoredResponse>? = null
        return try {
            val ready = inflight[path]
            if (ready != null) {
                pending = ready
                return await(ready)
            }
            val created = CompletableFuture<StoredResponse>()
            val raced = inflight.putIfAbsent(path, created)
            if (raced != null) {
                pending = raced
                return await(raced)
            }
            pending = created
            pool.execute {
                val result = try {
                    load(path)
                } catch (_: Exception) {
                    safeFallback(path)
                }
                // Drop the slot before completing so the next caller cannot observe a finished
                // future and replay the previous response.
                inflight.remove(path, created)
                created.complete(result)
            }
            await(created)
        } catch (error: InterruptedException) {
            Thread.currentThread().interrupt()
            pending?.cancel(true)
            if (pending != null) inflight.remove(path, pending)
            safeFallback(path)
        } catch (_: TimeoutException) {
            pending?.cancel(true)
            if (pending != null) inflight.remove(path, pending)
            safeFallback(path)
        } catch (_: ExecutionException) {
            safeFallback(path)
        } catch (_: Exception) {
            safeFallback(path)
        }
    }

    fun shutdown() {
        pool.shutdownNow()
    }

    private fun await(fut: CompletableFuture<StoredResponse>): StoredResponse {
        return fut.get(waitMs, TimeUnit.MILLISECONDS)
    }

    private fun safeFallback(path: String): StoredResponse {
        val cached = try {
            readEntry(path)
        } catch (_: Exception) {
            null
        }
        return try {
            fallback(path, cached)
        } catch (_: Exception) {
            StoredResponse(404, "text/plain", "not found".toByteArray(), emptyMap(), "none")
        }
    }

    private fun load(path: String): StoredResponse {
        val image = SitePolicy.classify(path) == SitePolicy.Kind.IMAGE
        val cap = if (image) SiteConfig.IMAGE_CAP else SiteConfig.JSON_CAP
        val cached = readEntry(path)
        if (image && cached != null && now() - cached.fetchedAt < SiteConfig.IMAGE_FRESH_MS) {
            return fromEntry(path, cached, "cache")
        }
        if (!negative(path)) {
            val net = fetch(path, cached, cap, image)
            if (net != null) return net
        }
        if (cached != null) return fromEntry(path, cached, "cache")
        val snap = bundled(path.trimStart('/'))
        if (snap != null && snap.isNotEmpty() && acceptBundled(path, snap)) {
            val etag = "\"" + sha256(snap) + "\""
            return StoredResponse(
                200,
                SitePolicy.mime(path),
                snap,
                mapOf("ETag" to etag, "X-SensorLens-Source" to "bundled"),
                "bundled",
            )
        }
        return StoredResponse(404, "text/plain", "not found".toByteArray(), emptyMap(), "none")
    }

    private fun fallback(path: String, cached: Entry?): StoredResponse {
        if (cached != null) return fromEntry(path, cached, "cache")
        val snap = bundled(path.trimStart('/'))
        if (snap != null && acceptBundled(path, snap)) {
            return StoredResponse(
                200,
                SitePolicy.mime(path),
                snap,
                mapOf("ETag" to ("\"" + sha256(snap) + "\""), "X-SensorLens-Source" to "bundled"),
                "bundled",
            )
        }
        return StoredResponse(404, "text/plain", "not found".toByteArray(), emptyMap(), "none")
    }

    private fun fetch(path: String, cached: Entry?, cap: Int, image: Boolean): StoredResponse? {
        val headers = linkedMapOf("Accept" to if (image) "image/webp,image/avif,image/*,*/*" else "application/json")
        if (cached != null && cached.etag.isNotEmpty()) headers["If-None-Match"] = cached.etag
        val result = fetcher.get(origin.trimEnd('/') + path, headers, cap)
        if (result.tooBig) return null
        val declared = contentLength(result.headers)
        if (declared != null && declared > cap) return null
        if (result.status == 429 || result.status in 500..599) {
            markNegative(path)
            return null
        }
        if (result.failed && result.status != 304) return null
        if (result.status == 304 || (result.status == 200 && cached != null && sameEtag(result, cached.etag))) {
            if (cached == null) {
                if (result.status != 200) return null
            } else {
                val updated = cached.copy(
                    etag = header(result.headers, "ETag") ?: cached.etag,
                    contentType = SitePolicy.mime(path),
                    fetchedAt = now(),
                    xState = header(result.headers, "X-Lenses-State") ?: cached.xState,
                    xUpdated = header(result.headers, "X-Lenses-Updated-At") ?: cached.xUpdated,
                    xTtl = header(result.headers, "X-Lenses-TTL") ?: cached.xTtl,
                )
                writeMeta(path, updated)
                return fromEntry(path, updated.copy(body = cached.body), "network")
            }
        }
        if (result.status != 200) return null
        if (image) {
            val enc = header(result.headers, "Content-Encoding")
            if (!imageOk(result.body, declared, enc)) return null
        } else {
            if (!jsonOk(path, result.body, cached?.body)) return null
        }
        val entry = Entry(
            body = result.body,
            etag = header(result.headers, "ETag") ?: ("\"" + sha256(result.body) + "\""),
            contentType = SitePolicy.mime(path),
            fetchedAt = now(),
            xState = header(result.headers, "X-Lenses-State").orEmpty(),
            xUpdated = header(result.headers, "X-Lenses-Updated-At").orEmpty(),
            xTtl = header(result.headers, "X-Lenses-TTL").orEmpty(),
        )
        writeEntry(path, entry)
        if (image) evict(path)
        return fromEntry(path, entry, "network")
    }

    private fun sameEtag(result: FetchResult, etag: String): Boolean {
        val got = header(result.headers, "ETag") ?: return false
        return got == etag && etag.isNotEmpty()
    }

    private fun fromEntry(path: String, entry: Entry, source: String): StoredResponse {
        val headers = linkedMapOf(
            "ETag" to entry.etag,
            "X-SensorLens-Source" to source,
        )
        if (entry.xState.isNotEmpty()) headers["X-Lenses-State"] = entry.xState
        if (entry.xUpdated.isNotEmpty()) headers["X-Lenses-Updated-At"] = entry.xUpdated
        if (entry.xTtl.isNotEmpty()) headers["X-Lenses-TTL"] = entry.xTtl
        return StoredResponse(200, SitePolicy.mime(path), entry.body, headers, source)
    }

    private fun negative(path: String): Boolean {
        synchronized(negativeUntil) {
            val until = negativeUntil[path] ?: return false
            if (now() < until) return true
            negativeUntil.remove(path)
            return false
        }
    }

    private fun markNegative(path: String) {
        synchronized(negativeUntil) {
            negativeUntil[path] = now() + SiteConfig.NEGATIVE_MS
        }
    }

    private fun acceptBundled(path: String, bytes: ByteArray): Boolean {
        return when (SitePolicy.classify(path)) {
            SitePolicy.Kind.JSON -> jsonOk(path, bytes, null)
            SitePolicy.Kind.IMAGE -> imageOk(bytes, null, null)
            else -> false
        }
    }

    private data class Entry(
        val body: ByteArray,
        val etag: String,
        val contentType: String,
        val fetchedAt: Long,
        val xState: String,
        val xUpdated: String,
        val xTtl: String,
    )

    private fun readEntry(path: String): Entry? {
        val bodyFile = fileFor(path) ?: return null
        val metaFile = File(bodyFile.path + ".meta")
        if (!bodyFile.isFile || !metaFile.isFile) return null
        val body = bodyFile.readBytes()
        val meta = metaFile.readText()
        fun field(key: String): String {
            val line = meta.lineSequence().firstOrNull { it.startsWith(key + "=") } ?: return ""
            return java.net.URLDecoder.decode(line.substring(key.length + 1), "UTF-8")
        }
        return Entry(
            body,
            field("etag"),
            field("ctype"),
            field("fetched").toLongOrNull() ?: 0L,
            field("xstate"),
            field("xupdated"),
            field("xttl"),
        )
    }

    private fun writeEntry(path: String, entry: Entry) {
        val dest = fileFor(path) ?: return
        writeAtomic(dest, entry.body)
        writeMeta(path, entry)
    }

    private fun writeMeta(path: String, entry: Entry) {
        val dest = fileFor(path) ?: return
        fun enc(s: String) = URLEncoder.encode(s, "UTF-8")
        val text = buildString {
            append("etag=").append(enc(entry.etag)).append('\n')
            append("ctype=").append(enc(entry.contentType)).append('\n')
            append("fetched=").append(entry.fetchedAt).append('\n')
            append("xstate=").append(enc(entry.xState)).append('\n')
            append("xupdated=").append(enc(entry.xUpdated)).append('\n')
            append("xttl=").append(enc(entry.xTtl)).append('\n')
        }
        writeAtomic(File(dest.path + ".meta"), text.toByteArray())
    }

    private fun fileFor(path: String): File? {
        val rel = path.trimStart('/')
        if (rel.isEmpty() || rel.contains("..") || rel.contains('\\')) return null
        cacheDir.mkdirs()
        val dest = File(cacheDir, rel)
        val base = cacheDir.canonicalPath
        val parent = dest.parentFile ?: return null
        parent.mkdirs()
        val can = dest.canonicalPath
        if (can != base && !can.startsWith(base + File.separator)) return null
        return dest
    }

    private fun writeAtomic(dest: File, bytes: ByteArray) {
        dest.parentFile?.mkdirs()
        val tmp = File(dest.parentFile, dest.name + "." + System.nanoTime() + ".tmp")
        FileOutputStream(tmp).use { stream ->
            stream.write(bytes)
            stream.fd.sync()
        }
        if (!tmp.renameTo(dest)) {
            if (dest.exists() && !dest.delete()) {
                tmp.delete()
                throw java.io.IOException("replace")
            }
            if (!tmp.renameTo(dest)) {
                tmp.delete()
                throw java.io.IOException("rename")
            }
        }
    }

    private fun evict(keepPath: String) {
        val keep = fileFor(keepPath)?.canonicalPath
        val images = ArrayList<File>()
        for (dirName in listOf("lens-img", "cam-img")) {
            val dir = File(cacheDir, dirName)
            val list = dir.listFiles() ?: continue
            for (f in list) {
                if (f.isFile && !f.name.endsWith(".meta") && !f.name.endsWith(".tmp")) images.add(f)
            }
        }
        var total = images.sumOf { it.length() }
        val ranked = images.sortedBy { entry ->
            val meta = File(entry.path + ".meta")
            if (!meta.isFile) 0L
            else meta.readText().lineSequence().firstOrNull { it.startsWith("fetched=") }
                ?.substringAfter("=")?.toLongOrNull() ?: 0L
        }
        for (f in ranked) {
            if (total <= SiteConfig.IMAGE_CACHE_BYTES) break
            if (f.canonicalPath == keep) continue
            val len = f.length()
            if (f.delete()) {
                File(f.path + ".meta").delete()
                total -= len
            }
        }
    }
}

fun jsonOk(path: String, bytes: ByteArray, previous: ByteArray?): Boolean {
    val obj = try {
        JSONObject(String(bytes, Charsets.UTF_8))
    } catch (_: Exception) {
        return false
    }
    when (path) {
        "/lenses.json" -> {
            val arr = obj.optJSONArray("lenses") ?: return false
            if (arr.length() < 100) return false
            if (!stampOk(obj.optString("updated_at", ""), previous)) return false
        }
        "/fotocamere.json" -> {
            val arr = obj.optJSONArray("cameras") ?: return false
            if (arr.length() < 20) return false
            if (!stampOk(obj.optString("updated_at", ""), previous)) return false
        }
        "/update-status.json" -> return true
        else -> return false
    }
    return true
}

fun stampOk(newStamp: String, previous: ByteArray?): Boolean {
    if (previous == null) return true
    val oldObj = try {
        JSONObject(String(previous, Charsets.UTF_8))
    } catch (_: Exception) {
        return true
    }
    val oldStamp = oldObj.optString("updated_at", "")
    val a = parseStamp(oldStamp)
    val b = parseStamp(newStamp)
    if (a == null || b == null) return true
    return b >= a
}

/** ISO date-only means UTC midnight, matching Date.parse. Returns epoch millis, or null. */
fun parseStamp(s: String): Long? {
    if (s.isEmpty()) return null
    val date = Regex("^(\\d{4})-(\\d{2})-(\\d{2})$").matchEntire(s)
    if (date != null) {
        return civilMillis(
            date.groupValues[1].toInt(),
            date.groupValues[2].toInt(),
            date.groupValues[3].toInt(),
            0, 0, 0, 0,
        )
    }
    val full = Regex(
        "^(\\d{4})-(\\d{2})-(\\d{2})T(\\d{2}):(\\d{2}):(\\d{2})(?:\\.\\d+)?(Z|[+-]\\d{2}:?\\d{2})$"
    ).matchEntire(s) ?: return null
    val zone = full.groupValues[7]
    val offset = when {
        zone == "Z" -> 0
        else -> {
            val sign = if (zone.startsWith("-")) -1 else 1
            val digits = zone.substring(1).replace(":", "")
            if (digits.length < 4) return null
            sign * (digits.substring(0, 2).toInt() * 60 + digits.substring(2, 4).toInt())
        }
    }
    return civilMillis(
        full.groupValues[1].toInt(),
        full.groupValues[2].toInt(),
        full.groupValues[3].toInt(),
        full.groupValues[4].toInt(),
        full.groupValues[5].toInt(),
        full.groupValues[6].toInt(),
        offset,
    )
}

fun civilMillis(y: Int, m: Int, d: Int, hh: Int, mm: Int, ss: Int, offsetMin: Int): Long? {
    if (m !in 1..12 || d !in 1..31 || hh !in 0..23 || mm !in 0..59 || ss !in 0..60) return null
    var year = y
    if (m <= 2) year -= 1
    val era = if (year >= 0) year / 400 else (year - 399) / 400
    val yoe = year - era * 400
    val doy = (153 * (if (m > 2) m - 3 else m + 9) + 2) / 5 + d - 1
    val doe = yoe * 365 + yoe / 4 - yoe / 100 + doy
    val days = era * 146097L + doe - 719468L
    val secs = days * 86400L + hh * 3600L + mm * 60L + ss - offsetMin * 60L
    return secs * 1000L
}

fun imageOk(bytes: ByteArray, contentLength: Long?, contentEncoding: String?): Boolean {
    if (bytes.size > SiteConfig.IMAGE_CAP) return false
    if (contentLength != null && contentLength > SiteConfig.IMAGE_CAP) return false
    val enc = contentEncoding?.lowercase()?.trim().orEmpty()
    if ((enc.isEmpty() || enc == "identity") && contentLength != null && contentLength >= 0) {
        if (bytes.size.toLong() < contentLength) return false
    }
    if (bytes.size < 12) return false
    return webpOk(bytes) || pngOk(bytes) || jpegOk(bytes) || avifOk(bytes)
}

fun webpOk(b: ByteArray): Boolean {
    if (b.size < 12) return false
    if (!ascii(b, 0, "RIFF") || !ascii(b, 8, "WEBP")) return false
    val size = (b[4].toLong() and 0xff) or ((b[5].toLong() and 0xff) shl 8) or
        ((b[6].toLong() and 0xff) shl 16) or ((b[7].toLong() and 0xff) shl 24)
    return size + 8L == b.size.toLong()
}

fun pngOk(b: ByteArray): Boolean {
    if (b.size < 24) return false
    val sig = byteArrayOf(0x89.toByte(), 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a)
    for (i in sig.indices) if (b[i] != sig[i]) return false
    if (b.size < 12) return false
    return ascii(b, b.size - 8, "IEND")
}

fun jpegOk(b: ByteArray): Boolean {
    if (b.size < 4) return false
    if (b[0] != 0xff.toByte() || b[1] != 0xd8.toByte()) return false
    return b[b.size - 2] == 0xff.toByte() && b[b.size - 1] == 0xd9.toByte()
}

fun avifOk(b: ByteArray): Boolean {
    if (b.size < 12) return false
    if (!ascii(b, 4, "ftyp")) return false
    val size = ((b[0].toLong() and 0xff) shl 24) or ((b[1].toLong() and 0xff) shl 16) or
        ((b[2].toLong() and 0xff) shl 8) or (b[3].toLong() and 0xff)
    if (size == 1L) {
        if (b.size < 16) return false
        var large = 0L
        for (i in 8 until 16) large = (large shl 8) or (b[i].toLong() and 0xff)
        return large in 16..b.size.toLong()
    }
    if (size == 0L) return true
    return size in 8..b.size.toLong()
}

private fun ascii(b: ByteArray, at: Int, s: String): Boolean {
    if (at < 0 || at + s.length > b.size) return false
    for (i in s.indices) if (b[at + i].toInt().toChar() != s[i]) return false
    return true
}

fun sha256(bytes: ByteArray): String {
    val dig = MessageDigest.getInstance("SHA-256").digest(bytes)
    val sb = StringBuilder(dig.size * 2)
    for (x in dig) sb.append("%02x".format(x))
    return sb.toString()
}
