package it.sensorlens.app

import android.net.Uri
import android.webkit.WebView
import androidx.webkit.JavaScriptReplyProxy
import androidx.webkit.WebMessageCompat
import androidx.webkit.WebViewCompat
import org.json.JSONObject

/**
 * WebMessageListener for the permanent origin only. Rejections are answered at once.
 * Save and share stay pending until the activity finishes the system dialog.
 */
class ShellBridge(
    private val touchAt: () -> Long,
    private val now: () -> Long,
    private val onSave: (BridgeValidator.Decision, Reply) -> Unit,
    private val onShare: (BridgeValidator.Decision, Reply) -> Unit,
    private val onTheme: (String) -> Unit,
    private val onRead: (BridgeValidator.Decision, ReadReply) -> Unit,
) : WebViewCompat.WebMessageListener {
    fun interface Reply {
        fun send(ok: Boolean, error: String?)
    }

    fun interface ReadReply {
        fun send(ok: Boolean, text: String?, reason: String?)
    }

    @Volatile
    var dialogPending: Boolean = false

    override fun onPostMessage(
        view: WebView,
        message: WebMessageCompat,
        sourceOrigin: Uri,
        isMainFrame: Boolean,
        replyProxy: JavaScriptReplyProxy,
    ) {
        if (!isMainFrame || !originOk(sourceOrigin)) return
        val raw = message.data ?: return
        val touchedAt = touchAt()
        val touched = touchedAt >= 0L && now() - touchedAt in 0..SiteConfig.TOUCH_WINDOW_MS
        val decision = BridgeValidator.check(raw, touched, dialogPending)
        if (!decision.ok) {
            post(replyProxy, decision.id, false, decision.error)
            return
        }
        when (decision.type) {
            "theme" -> {
                val color = decision.color
                if (color != null) onTheme(color)
                post(replyProxy, decision.id, true, null)
            }
            "save" -> {
                dialogPending = true
                onSave(decision, object : Reply {
                    override fun send(ok: Boolean, error: String?) {
                        dialogPending = false
                        post(replyProxy, decision.id, ok, error)
                    }
                })
            }
            "share" -> {
                dialogPending = true
                onShare(decision, object : Reply {
                    override fun send(ok: Boolean, error: String?) {
                        dialogPending = false
                        post(replyProxy, decision.id, ok, error)
                    }
                })
            }
            "read" -> {
                dialogPending = true
                onRead(decision, object : ReadReply {
                    override fun send(ok: Boolean, text: String?, reason: String?) {
                        dialogPending = false
                        postRead(replyProxy, decision.id, ok, text, reason)
                    }
                })
            }
            else -> post(replyProxy, decision.id, false, "schema")
        }
    }

    private fun originOk(origin: Uri): Boolean {
        val scheme = origin.scheme ?: return false
        val host = origin.host ?: return false
        if (!scheme.equals("https", ignoreCase = true)) return false
        if (!origin.userInfo.isNullOrEmpty()) return false
        if (!host.equals(SiteConfig.PAGE_HOST, ignoreCase = true)) return false
        val port = origin.port
        return port == -1 || port == 443
    }

    private fun post(proxy: JavaScriptReplyProxy, id: String?, ok: Boolean, error: String?) {
        if (id.isNullOrEmpty()) return
        val obj = JSONObject()
        obj.put("id", id)
        obj.put("ok", ok)
        if (!ok && !error.isNullOrEmpty()) obj.put("error", error)
        try {
            proxy.postMessage(obj.toString())
        } catch (_: Exception) {
        }
    }

    private fun postRead(
        proxy: JavaScriptReplyProxy,
        id: String?,
        ok: Boolean,
        text: String?,
        reason: String?,
    ) {
        if (id.isNullOrEmpty()) return
        try {
            proxy.postMessage(readReply(id, ok, text, reason))
        } catch (_: Exception) {
        }
    }

    companion object {
        fun readReply(id: String, ok: Boolean, text: String?, reason: String?): String {
            val obj = JSONObject()
            obj.put("id", id)
            obj.put("ok", ok)
            if (ok) obj.put("text", text ?: "")
            else obj.put("reason", reason ?: "unreadable")
            return obj.toString()
        }
    }
}
