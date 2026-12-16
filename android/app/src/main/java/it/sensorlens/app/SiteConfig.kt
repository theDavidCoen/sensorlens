package it.sensorlens.app

/**
 * Origins and limits. PAGE_ORIGIN is the WebView storage origin. Never change it:
 * a different origin empties every kit already saved on the phone.
 */
object SiteConfig {
    const val PAGE_ORIGIN = "https://appassets.androidplatform.net"
    const val PAGE_HOST = "appassets.androidplatform.net"
    const val START_PATH = "/index.html?mobile=1"
    const val USER_AGENT = "SensorLensApp/2.5.0"
    const val JSON_CAP = 8 * 1024 * 1024
    const val IMAGE_CAP = 1 * 1024 * 1024
    const val MESSAGE_CAP = 8 * 1024 * 1024
    const val CONNECT_MS = 4_000
    const val READ_MS = 10_000
    const val NEGATIVE_MS = 10L * 60L * 1000L
    const val IMAGE_FRESH_MS = 30L * 24L * 60L * 60L * 1000L
    const val IMAGE_CACHE_BYTES = 40L * 1024L * 1024L
    const val TOUCH_WINDOW_MS = 10_000L
    const val SHARE_DISMISS_MS = 500L
    const val PATH_MAX = 120
    const val PARALLEL = 6
    val TABS = setOf("calcola", "esplora", "corredo", "guida")
}
