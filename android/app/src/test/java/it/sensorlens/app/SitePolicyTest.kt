package it.sensorlens.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SitePolicyTest {
    @Test
    fun originsArePinned() {
        assertEquals("https://appassets.androidplatform.net", SiteConfig.PAGE_ORIGIN)
        assertEquals("https://www.sensorlens.it", BuildConfig.CATALOGUE_ORIGIN)
        assertEquals(false, BuildConfig.WEBVIEW_DEBUGGING)
        assertEquals("SensorLensApp/2.6.0", SiteConfig.USER_AGENT)
    }

    @Test
    fun nextcloudPosePdfIsExternal() {
        val raw = "https://nextcloud.davidcoen.it/s/mBb2WHCQ5WxWP5A/download"
        val resolved = SitePolicy.resolve(raw)
        assertEquals(SitePolicy.Nav.EXTERNAL, SitePolicy.navigation(resolved))
    }

    @Test
    fun navigationTable() {
        val cases = listOf(
            "privacy-cookie.html" to SitePolicy.Nav.ALLOW,
            "/privacy-cookie.html" to SitePolicy.Nav.ALLOW,
            "./x" to SitePolicy.Nav.DROP,
            "//evil.example/x" to SitePolicy.Nav.EXTERNAL,
            "javascript:alert(1)" to SitePolicy.Nav.DROP,
            "" to SitePolicy.Nav.DROP,
            "file:///etc/passwd" to SitePolicy.Nav.DROP,
            "data:text/html,hi" to SitePolicy.Nav.DROP,
            "intent://scan/#Intent;scheme=https;end" to SitePolicy.Nav.DROP,
            "https://appassets.androidplatform.net/index.html?mobile=1" to SitePolicy.Nav.ALLOW,
            "https://APPASSETS.androidplatform.net:443/privacy-cookie.html" to SitePolicy.Nav.ALLOW,
            "https://appassets.androidplatform.net.evil.example/" to SitePolicy.Nav.EXTERNAL,
            "https://appassets.androidplatform.net@evil.example/" to SitePolicy.Nav.DROP,
            "https://user:pw@appassets.androidplatform.net/" to SitePolicy.Nav.DROP,
            "https://appassets.androidplatform.net:444/" to SitePolicy.Nav.DROP,
            "https://appassets.androidplatform.net:80/" to SitePolicy.Nav.DROP,
            "http://appassets.androidplatform.net/" to SitePolicy.Nav.EXTERNAL,
            "https://appassets.androidplatform.net./" to SitePolicy.Nav.EXTERNAL,
            "//appassets.androidplatform.net@evil.example/" to SitePolicy.Nav.DROP,
            "mailto:info@davidcoen.it" to SitePolicy.Nav.EXTERNAL,
            "https://www.sensorlens.it/" to SitePolicy.Nav.EXTERNAL,
            "blob:https://appassets.androidplatform.net/uuid" to SitePolicy.Nav.DROP,
            "https://appassets.androidplatform.net/index.html?mobile=1&tab=calcola" to SitePolicy.Nav.ALLOW,
            "https://appassets.androidplatform.net/index.html?x=1" to SitePolicy.Nav.DROP,
            "\u0000" to SitePolicy.Nav.DROP,
        )
        for ((raw, want) in cases) {
            val resolved = SitePolicy.resolve(raw)
            val got = SitePolicy.navigation(resolved)
            assertEquals(raw, want, got)
        }
    }

    @Test
    fun pathFuzzAndStatus() {
        val host = SiteConfig.PAGE_HOST
        assertEquals(404, SitePolicy.route("GET", host, "/..%2fsecret").status)
        assertEquals(404, SitePolicy.route("GET", host, "/%2e%2e/secret").status)
        assertEquals(404, SitePolicy.route("GET", host, "//etc/passwd").status)
        assertEquals(404, SitePolicy.route("GET", host, "/foo\\bar").status)
        assertEquals(404, SitePolicy.route("GET", host, "/a\u0000b").status)
        assertEquals(404, SitePolicy.route("GET", host, "/" + "a".repeat(500)).status)
        assertEquals(403, SitePolicy.route("GET", "evil.example", "/index.html").status)
        assertEquals("forbidden", SitePolicy.route("GET", "evil.example", "/index.html").body)
        assertEquals(405, SitePolicy.route("POST", host, "/index.html").status)
        assertEquals("method not allowed", SitePolicy.route("POST", host, "/index.html").body)
        assertEquals(404, SitePolicy.route("GET", host, "/sw.js").status)
        assertEquals(404, SitePolicy.route("GET", host, "/manifest.webmanifest").status)
        assertEquals(404, SitePolicy.route("GET", host, "/resolving-power.json").status)
        assertEquals(404, SitePolicy.route("GET", host, "/hero/credits.json").status)
        assertEquals(404, SitePolicy.route("GET", host, "/.well-known/assetlinks.json").status)
        assertEquals(200, SitePolicy.route("GET", host, "/index.html?mobile=1").status)
        assertEquals(SitePolicy.Kind.JSON, SitePolicy.route("GET", host, "/lenses.json").kind)
        assertEquals(SitePolicy.Kind.IMAGE, SitePolicy.route("GET", host, "/cam-img/abcd.webp").kind)
        assertEquals(SitePolicy.Kind.DENY, SitePolicy.classify("/cam-img/../x.webp"))
        assertEquals("text/html", SitePolicy.mime("/index.html"))
        assertEquals("application/json", SitePolicy.mime("/lenses.json"))
        assertEquals("image/webp", SitePolicy.mime("/cam-img/ab.webp"))
    }

    @Test
    fun tabs() {
        assertEquals("calcola", SitePolicy.tab("calcola"))
        assertEquals("esplora", SitePolicy.tab("esplora"))
        assertEquals("corredo", SitePolicy.tab("corredo"))
        assertEquals("guida", SitePolicy.tab("guida"))
        assertNull(SitePolicy.tab("home"))
        assertNull(SitePolicy.tab(null))
    }

    @Test
    fun cspIsTheAppHeader() {
        assertEquals(true, SitePolicy.CSP.contains("worker-src 'none'"))
        assertEquals(true, SitePolicy.CSP.contains("manifest-src 'none'"))
        assertEquals(true, SitePolicy.CSP.contains("form-action 'none'"))
        val headers = SitePolicy.securityHeaders(true)
        assertEquals("no-referrer", headers["Referrer-Policy"])
        assertEquals("nosniff", headers["X-Content-Type-Options"])
        assertEquals(SitePolicy.CSP, headers["Content-Security-Policy"])
    }
}
