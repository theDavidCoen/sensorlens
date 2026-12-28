package it.sensorlens.app

import android.content.Intent
import android.net.Uri
import android.webkit.CookieManager
import androidx.webkit.WebViewFeature

/** True when the system WebView can host the shell. A missing feature shows the update screen. */
object WebViewGate {
    fun ready(): Boolean {
        return try {
            CookieManager.getInstance()
            WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT) &&
                WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)
        } catch (_: Throwable) {
            false
        }
    }

    fun playIntent(): Intent {
        return Intent(
            Intent.ACTION_VIEW,
            Uri.parse("https://play.google.com/store/apps/details?id=com.google.android.webview"),
        ).addCategory(Intent.CATEGORY_BROWSABLE)
    }
}
