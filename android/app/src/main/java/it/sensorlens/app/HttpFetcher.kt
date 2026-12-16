package it.sensorlens.app

import java.io.InputStream
import java.net.URL
import javax.net.ssl.HttpsURLConnection

data class FetchResult(
    val status: Int,
    val headers: Map<String, List<String>>,
    val body: ByteArray,
    val failed: Boolean,
    val tooBig: Boolean,
)

interface Fetcher {
    fun get(url: String, headers: Map<String, String>, cap: Int): FetchResult
}

/**
 * One pinned https host, no redirects. A 3xx is a failure so an open redirect cannot move the app.
 */
class HttpFetcher(private val allowedHost: String, private val allowedPort: Int) : Fetcher {
    override fun get(url: String, headers: Map<String, String>, cap: Int): FetchResult {
        val parsed = try {
            URL(url)
        } catch (_: Exception) {
            return fail()
        }
        if (!parsed.protocol.equals("https", ignoreCase = true)) return fail()
        if (!parsed.host.equals(allowedHost, ignoreCase = true)) return fail()
        val port = if (parsed.port == -1) 443 else parsed.port
        if (port != allowedPort) return fail()
        val conn = parsed.openConnection() as HttpsURLConnection
        conn.instanceFollowRedirects = false
        conn.connectTimeout = SiteConfig.CONNECT_MS
        conn.readTimeout = SiteConfig.READ_MS
        conn.requestMethod = "GET"
        conn.setRequestProperty("User-Agent", SiteConfig.USER_AGENT)
        conn.setRequestProperty("Accept", headers["Accept"] ?: "*/*")
        val inm = headers["If-None-Match"]
        if (!inm.isNullOrEmpty()) conn.setRequestProperty("If-None-Match", inm)
        return try {
            conn.connect()
            val status = conn.responseCode
            val hdrs = HashMap<String, List<String>>()
            for ((k, v) in conn.headerFields) {
                if (k != null && v != null) hdrs[k] = v
            }
            if (status in 300..399) {
                FetchResult(status, hdrs, ByteArray(0), failed = true, tooBig = false)
            } else {
                val stream: InputStream? = if (status in 200..299) conn.inputStream else conn.errorStream
                val read = readCapped(stream, cap)
                FetchResult(status, hdrs, read.first, failed = status !in 200..299 && status != 304, tooBig = read.second)
            }
        } catch (_: Exception) {
            fail()
        } finally {
            conn.disconnect()
        }
    }

    private fun fail() = FetchResult(0, emptyMap(), ByteArray(0), failed = true, tooBig = false)
}

fun readCapped(stream: InputStream?, cap: Int): Pair<ByteArray, Boolean> {
    if (stream == null) return ByteArray(0) to false
    val buf = ByteArray(8192)
    val out = java.io.ByteArrayOutputStream()
    var total = 0
    stream.use { input ->
        while (true) {
            val n = input.read(buf)
            if (n < 0) break
            if (total + n > cap) {
                val room = cap - total
                if (room > 0) out.write(buf, 0, room)
                return out.toByteArray() to true
            }
            out.write(buf, 0, n)
            total += n
        }
    }
    return out.toByteArray() to false
}

fun header(headers: Map<String, List<String>>, name: String): String? {
    for ((k, v) in headers) {
        if (k.equals(name, ignoreCase = true) && v.isNotEmpty()) return v[0]
    }
    return null
}

fun contentLength(headers: Map<String, List<String>>): Long? {
    val raw = header(headers, "Content-Length") ?: return null
    return raw.toLongOrNull()
}
