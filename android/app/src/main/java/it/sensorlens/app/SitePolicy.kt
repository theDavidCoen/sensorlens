package it.sensorlens.app

import java.net.URI

/**
 * Pure decisions for paths, mime types and navigation. No Android types.
 * Navigation is decided on the parsed URI after resolving against the permanent origin.
 */
object SitePolicy {
    enum class Nav { ALLOW, EXTERNAL, DROP }
    enum class Kind { PAGE, JSON, IMAGE, STATIC, DENY }

    const val CSP =
        "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; " +
            "script-src 'unsafe-inline'; connect-src 'self'; font-src 'self'; " +
            "worker-src 'none'; manifest-src 'none'; base-uri 'none'; " +
            "form-action 'none'; frame-ancestors 'none'"
    const val PERMISSIONS_POLICY =
        "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()"

    private val LENS_IMG = Regex("^/lens-img/([A-Za-z0-9_-]{1,64})\\.(webp|avif|png|jpg|jpeg)$")
    private val CAM_IMG = Regex("^/cam-img/([A-Za-z0-9_-]{1,64})\\.webp$")

    data class Route(
        val status: Int,
        val reason: String,
        val body: String?,
        val kind: Kind = Kind.DENY,
        val path: String = "",
    )

    fun resolve(raw: String?): URI? {
        if (raw.isNullOrEmpty()) return null
        if (raw.indexOf('\u0000') >= 0) return null
        return try {
            URI(SiteConfig.PAGE_ORIGIN + "/").resolve(raw)
        } catch (_: Exception) {
            null
        }
    }

    fun navigation(resolved: URI?): Nav {
        if (resolved == null) return Nav.DROP
        val scheme = resolved.scheme?.lowercase() ?: return Nav.DROP
        if (!resolved.rawUserInfo.isNullOrEmpty()) return Nav.DROP
        if (scheme == "mailto") return Nav.EXTERNAL
        if (scheme != "https" && scheme != "http") return Nav.DROP
        val host = resolved.host ?: return Nav.DROP
        val ours = host.equals(SiteConfig.PAGE_HOST, ignoreCase = true)
        if (!ours) return Nav.EXTERNAL
        if (scheme != "https") return Nav.EXTERNAL
        val port = resolved.port
        if (port != -1 && port != 443) return Nav.DROP
        val path = resolved.path ?: ""
        if (path != "/" && path != "/index.html" && path != "/privacy-cookie.html") return Nav.DROP
        if (!queryAllowed(resolved.rawQuery)) return Nav.DROP
        return Nav.ALLOW
    }

    fun queryAllowed(raw: String?): Boolean {
        if (raw.isNullOrEmpty()) return true
        for (part in raw.split("&")) {
            if (part.isEmpty()) continue
            val key = part.substringBefore("=")
            if (key != "mobile" && key != "tab") return false
        }
        return true
    }

    /** method and host come from the request. rawPath may include a query, which is ignored. */
    fun route(method: String, host: String?, rawPath: String): Route {
        if (host.isNullOrEmpty() || !host.equals(SiteConfig.PAGE_HOST, ignoreCase = true)) {
            return Route(403, "Forbidden", "forbidden")
        }
        if (!method.equals("GET", ignoreCase = true)) {
            return Route(405, "Method Not Allowed", "method not allowed")
        }
        val path = rawPath.substringBefore("?").substringBefore("#")
        if (!pathOk(path)) return Route(404, "Not Found", "not found")
        val kind = classify(path)
        if (kind == Kind.DENY) return Route(404, "Not Found", "not found")
        return Route(200, "OK", null, kind, path)
    }

    fun pathOk(path: String): Boolean {
        if (path.length > SiteConfig.PATH_MAX) return false
        if (path.indexOf('\u0000') >= 0) return false
        if (path.indexOf('\\') >= 0) return false
        if (path.contains("..")) return false
        if (path.contains("//")) return false
        val lower = path.lowercase()
        if (lower.contains("%2e") || lower.contains("%2f") || lower.contains("%5c") || lower.contains("%00")) {
            return false
        }
        return path.startsWith("/")
    }

    fun classify(path: String): Kind {
        if (path == "/" || path == "/index.html" || path == "/privacy-cookie.html") return Kind.PAGE
        if (path == "/lenses.json" || path == "/fotocamere.json" || path == "/update-status.json") return Kind.JSON
        if (LENS_IMG.matches(path) || CAM_IMG.matches(path)) return Kind.IMAGE
        if (staticPath(path)) return Kind.STATIC
        return Kind.DENY
    }

    fun staticPath(path: String): Boolean {
        if (path == "/favicon.ico" || path == "/img/opticallimits-logo.png") return true
        if (path == "/icon-192.png" || path == "/icon-512.png") return true
        if (path == "/icon-maskable-192.png" || path == "/icon-maskable-512.png") return true
        if (!path.startsWith("/hero/")) return false
        if (path == "/hero/credits.json" || path == "/hero/og-1200x630.jpg") return false
        val name = path.removePrefix("/hero/")
        if (name.isEmpty() || name.contains("/")) return false
        return name.endsWith(".webp") || name.endsWith(".avif")
    }

    fun mime(path: String): String {
        val p = if (path == "/") "/index.html" else path.lowercase()
        return when {
            p.endsWith(".html") -> "text/html"
            p.endsWith(".json") -> "application/json"
            p.endsWith(".png") -> "image/png"
            p.endsWith(".jpg") || p.endsWith(".jpeg") -> "image/jpeg"
            p.endsWith(".webp") -> "image/webp"
            p.endsWith(".avif") -> "image/avif"
            p.endsWith(".ico") -> "image/x-icon"
            else -> "application/octet-stream"
        }
    }

    fun tab(value: String?): String? = if (value != null && value in SiteConfig.TABS) value else null

    fun securityHeaders(htmlOrJson: Boolean): Map<String, String> {
        val h = linkedMapOf(
            "X-Content-Type-Options" to "nosniff",
            "Referrer-Policy" to "no-referrer",
            "Permissions-Policy" to PERMISSIONS_POLICY,
            "Cross-Origin-Resource-Policy" to "same-origin",
            "Cache-Control" to "no-cache",
        )
        if (htmlOrJson) h["Content-Security-Policy"] = CSP
        return h
    }
}
