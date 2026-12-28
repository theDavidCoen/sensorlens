package it.sensorlens.app

import android.content.res.AssetManager
import android.webkit.WebResourceResponse
import androidx.webkit.WebViewAssetLoader
import java.io.ByteArrayInputStream

/**
 * Serves the permanent origin. Catalogue paths go to CatalogueStore.
 * Everything else is a bundled file or a real HTTP error. Never null, so the
 * WebView does not open its own network request.
 */
class SitePathHandler(
    private val assets: AssetManager,
    private val store: CatalogueStore,
) : WebViewAssetLoader.PathHandler {

    override fun handle(path: String): WebResourceResponse {
        val full = if (path.startsWith("/")) path else "/$path"
        val route = SitePolicy.route("GET", SiteConfig.PAGE_HOST, full)
        if (route.status != 200) {
            return errorResponse(route.status, route.reason, route.body ?: "not found")
        }
        return when (route.kind) {
            SitePolicy.Kind.JSON, SitePolicy.Kind.IMAGE -> fromStore(route.path, route.kind)
            SitePolicy.Kind.PAGE, SitePolicy.Kind.STATIC -> fromAsset(route.path, route.kind)
            else -> errorResponse(404, "Not Found", "not found")
        }
    }

    private fun fromStore(path: String, kind: SitePolicy.Kind): WebResourceResponse {
        val stored = try {
            store.serve(path)
        } catch (_: Exception) {
            return errorResponse(404, "Not Found", "not found")
        }
        if (stored.status != 200) return errorResponse(404, "Not Found", "not found")
        val headers = responseHeaders(kind)
        for ((key, value) in stored.headers) headers[key] = value
        val text = kind == SitePolicy.Kind.JSON
        return WebResourceResponse(
            SitePolicy.mime(path),
            if (text) "utf-8" else null,
            200,
            "OK",
            headers,
            ByteArrayInputStream(stored.body),
        )
    }

    private fun fromAsset(path: String, kind: SitePolicy.Kind): WebResourceResponse {
        val rel = if (path == "/") "index.html" else path.trimStart('/')
        val bytes = try {
            assets.open("site/$rel").use { it.readBytes() }
        } catch (_: Exception) {
            return errorResponse(404, "Not Found", "not found")
        }
        val text = kind == SitePolicy.Kind.PAGE
        return WebResourceResponse(
            SitePolicy.mime(if (path == "/") "/index.html" else path),
            if (text) "utf-8" else null,
            200,
            "OK",
            responseHeaders(kind),
            ByteArrayInputStream(bytes),
        )
    }
}

fun errorResponse(status: Int, reason: String, body: String): WebResourceResponse {
    val phrase = reason.ifBlank { "Error" }
    return WebResourceResponse(
        "text/plain",
        "utf-8",
        status,
        phrase,
        responseHeaders(SitePolicy.Kind.PAGE),
        ByteArrayInputStream(body.toByteArray(Charsets.UTF_8)),
    )
}

fun responseHeaders(kind: SitePolicy.Kind): HashMap<String, String> {
    val htmlOrJson = kind == SitePolicy.Kind.PAGE || kind == SitePolicy.Kind.JSON
    val headers = HashMap(SitePolicy.securityHeaders(htmlOrJson))
    if (kind == SitePolicy.Kind.IMAGE || kind == SitePolicy.Kind.STATIC) {
        headers.remove("Cache-Control")
    }
    return headers
}
