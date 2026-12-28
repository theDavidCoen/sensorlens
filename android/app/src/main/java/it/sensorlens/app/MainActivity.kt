package it.sensorlens.app

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.Message
import android.os.SystemClock
import android.view.View
import android.webkit.CookieManager
import android.webkit.GeolocationPermissions
import android.webkit.PermissionRequest
import android.webkit.RenderProcessGoneDetail
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.FileProvider
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.webkit.ServiceWorkerClientCompat
import androidx.webkit.ServiceWorkerControllerCompat
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import java.io.File
import java.util.concurrent.Executors
import kotlin.math.max

/**
 * The only screen. The page is the bundled site on the permanent origin.
 * Back goes one history step and finishes only from the first entry.
 */
/** Last intercept answer for a host other than the app origin. */
object InterceptProbe {
    @Volatile var host: String? = null
    @Volatile var status: Int = -1

    fun clear() {
        host = null
        status = -1
    }

    fun note(answeredHost: String?, answeredStatus: Int) {
        host = answeredHost
        status = answeredStatus
    }
}

class MainActivity : ComponentActivity() {
    private val mainHandler = Handler(Looper.getMainLooper())
    private var container: LinearLayout? = null
    private var webView: WebView? = null
    private var store: CatalogueStore? = null
    private var bridge: ShellBridge? = null
    private var lastTouch = -1L
    private var fileCallback: ValueCallback<Array<Uri>>? = null
    private var pendingSave: BridgeValidator.Decision? = null
    private var saveReply: ShellBridge.Reply? = null
    private var readReply: ShellBridge.ReadReply? = null
    private val readExecutor = Executors.newSingleThreadExecutor()
    private var shareSession = ShareSession()
    private var shareReply: ShellBridge.Reply? = null
    private val shareAbort = Runnable {
        if (shareSession.resumed(SystemClock.elapsedRealtime()) == "abort") {
            finishShare(false, "abort")
        }
    }
    private var transport: WebView? = null
    private var transportUrl: String? = null
    private val dropTransport = Runnable { destroyTransport() }

    private val openDoc = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        val callback = fileCallback
        fileCallback = null
        callback?.onReceiveValue(if (uri == null) null else arrayOf(uri))
    }

    private val openRead = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        onBackupChosen(uri)
    }

    private val createDoc = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val uri = if (result.resultCode == Activity.RESULT_OK) result.data?.data else null
        onDocumentCreated(uri)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        if (Build.VERSION.SDK_INT >= 29) {
            window.isNavigationBarContrastEnforced = false
        }
        if (!WebViewGate.ready()) {
            showUpdateScreen()
            return
        }
        WebView.setWebContentsDebuggingEnabled(BuildConfig.WEBVIEW_DEBUGGING)
        installServiceWorkerBlock()
        resetShared(deleteAll = true)
        val catalogue = buildStore()
        store = catalogue
        val shell = buildBridge()
        bridge = shell
        val root = LinearLayout(this).apply {
            id = R.id.shell
            orientation = LinearLayout.VERTICAL
        }
        container = root
        setContentView(root)
        applyInsets(root)
        paint(savedColor())
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                val web = webView
                if (web != null && web.canGoBack()) web.goBack() else finish()
            }
        })
        mountWebView(startUrl())
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (webView == null) return
        mountWebView(startUrl())
    }

    override fun onResume() {
        super.onResume()
        if (!shareSession.isOpen()) return
        val now = SystemClock.elapsedRealtime()
        val immediate = shareSession.resumed(now)
        if (immediate == "abort") {
            finishShare(false, "abort")
        } else if (shareSession.isOpen()) {
            mainHandler.removeCallbacks(shareAbort)
            mainHandler.postDelayed(shareAbort, SiteConfig.SHARE_DISMISS_MS)
        }
    }

    override fun onDestroy() {
        mainHandler.removeCallbacksAndMessages(null)
        destroyTransport()
        fileCallback?.onReceiveValue(null)
        fileCallback = null
        readReply?.send(false, null, "cancelled")
        readReply = null
        readExecutor.shutdownNow()
        webView?.destroy()
        webView = null
        store?.shutdown()
        store = null
        ShareEvents.onChosen = {}
        super.onDestroy()
    }

    private fun startUrl(): String {
        val tab = SitePolicy.tab(intent?.getStringExtra("tab"))
        val base = SiteConfig.PAGE_ORIGIN + "/index.html?mobile=1"
        return if (tab == null) base else "$base&tab=$tab"
    }

    private fun buildStore(): CatalogueStore {
        val origin = BuildConfig.CATALOGUE_ORIGIN
        val parsed = java.net.URI(origin)
        val port = if (parsed.port == -1) 443 else parsed.port
        val fetcher = HttpFetcher(parsed.host, port)
        return CatalogueStore(origin, fetcher, noBackupFilesDir, { rel ->
            try {
                assets.open("site/$rel").use { it.readBytes() }
            } catch (_: Exception) {
                null
            }
        })
    }

    private fun buildBridge(): ShellBridge {
        return ShellBridge(
            touchAt = { lastTouch },
            now = { SystemClock.elapsedRealtime() },
            onSave = { decision, reply -> beginSave(decision, reply) },
            onShare = { decision, reply -> beginShare(decision, reply) },
            onTheme = { color ->
                prefs().edit().putString(PREF_THEME, color).apply()
                paint(parseColor(color))
            },
            onRead = { _, reply -> beginRead(reply) },
        )
    }

    private fun mountWebView(url: String) {
        val root = container ?: return
        val previous = webView
        if (previous != null) {
            root.removeView(previous)
            previous.destroy()
        }
        val web = WebView(this)
        web.id = R.id.web
        web.setOnTouchListener { _, _ ->
            lastTouch = SystemClock.elapsedRealtime()
            false
        }
        applySettings(web)
        val cookies = CookieManager.getInstance()
        cookies.setAcceptCookie(false)
        cookies.setAcceptThirdPartyCookies(web, false)
        val handler = SitePathHandler(assets, store ?: buildStore())
        val loader = WebViewAssetLoader.Builder()
            .setDomain(SiteConfig.PAGE_HOST)
            .addPathHandler("/", handler)
            .build()
        web.webViewClient = ShellClient(loader)
        web.webChromeClient = ShellChrome()
        val shell = bridge
        val shim = assets.open("shell/bridge-shim.js").bufferedReader().use { it.readText() }
        if (shell != null && WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) {
            WebViewCompat.addWebMessageListener(web, "SensorLensNative", setOf(SiteConfig.PAGE_ORIGIN), shell)
        }
        if (WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT)) {
            WebViewCompat.addDocumentStartJavaScript(web, shim, setOf(SiteConfig.PAGE_ORIGIN))
        }
        web.layoutParams = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.MATCH_PARENT,
        )
        root.addView(web)
        webView = web
        web.loadUrl(url)
    }

    private fun applySettings(web: WebView) {
        val settings = web.settings
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.allowFileAccess = false
        settings.allowContentAccess = false
        @Suppress("DEPRECATION")
        settings.allowFileAccessFromFileURLs = false
        @Suppress("DEPRECATION")
        settings.allowUniversalAccessFromFileURLs = false
        settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
        settings.setGeolocationEnabled(false)
        settings.javaScriptCanOpenWindowsAutomatically = false
        settings.setSupportMultipleWindows(true)
        settings.setSupportZoom(false)
        settings.builtInZoomControls = false
        settings.displayZoomControls = false
        settings.mediaPlaybackRequiresUserGesture = true
        @Suppress("DEPRECATION")
        settings.saveFormData = false
        if (Build.VERSION.SDK_INT >= 26) {
            settings.safeBrowsingEnabled = false
        }
        settings.cacheMode = WebSettings.LOAD_NO_CACHE
    }

    private fun installServiceWorkerBlock() {
        if (!WebViewFeature.isFeatureSupported(WebViewFeature.SERVICE_WORKER_BASIC_USAGE)) return
        ServiceWorkerControllerCompat.getInstance().setServiceWorkerClient(object : ServiceWorkerClientCompat() {
            override fun shouldInterceptRequest(request: WebResourceRequest): WebResourceResponse {
                return errorResponse(403, "Forbidden", "forbidden")
            }
        })
    }

    private fun applyInsets(root: View) {
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
            val bars = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout(),
            )
            val ime = insets.getInsets(WindowInsetsCompat.Type.ime())
            view.setPadding(bars.left, bars.top, bars.right, max(bars.bottom, ime.bottom))
            WindowInsetsCompat.CONSUMED
        }
    }

    private fun paint(color: Int) {
        window.decorView.setBackgroundColor(color)
        container?.setBackgroundColor(color)
        val light = isLight(color)
        val controller = WindowInsetsControllerCompat(window, window.decorView)
        controller.isAppearanceLightStatusBars = light
        controller.isAppearanceLightNavigationBars = light
    }

    private fun savedColor(): Int {
        val raw = prefs().getString(PREF_THEME, "#F4F1FA") ?: "#F4F1FA"
        return parseColor(raw)
    }

    private fun parseColor(raw: String): Int {
        return try {
            Color.parseColor(raw)
        } catch (_: Exception) {
            Color.parseColor("#F4F1FA")
        }
    }

    private fun isLight(color: Int): Boolean {
        val r = Color.red(color)
        val g = Color.green(color)
        val b = Color.blue(color)
        return (0.299 * r + 0.587 * g + 0.114 * b) > 160.0
    }

    private fun prefs() = getSharedPreferences(PREFS, MODE_PRIVATE)

    private fun beginSave(decision: BridgeValidator.Decision, reply: ShellBridge.Reply) {
        pendingSave = decision
        saveReply = reply
        val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = decision.mime ?: "application/json"
            putExtra(Intent.EXTRA_TITLE, decision.name ?: "sensorlens.json")
        }
        try {
            createDoc.launch(intent)
        } catch (_: Exception) {
            pendingSave = null
            saveReply = null
            reply.send(false, "io")
            toast(R.string.toast_save_failed)
        }
    }

    private fun onDocumentCreated(uri: Uri?) {
        val decision = pendingSave
        val reply = saveReply
        pendingSave = null
        saveReply = null
        if (reply == null) return
        if (uri == null || decision?.bytes == null) {
            reply.send(false, "cancel")
            return
        }
        try {
            contentResolver.openOutputStream(uri)?.use { stream ->
                stream.write(decision.bytes)
            } ?: error("no stream")
            toast(R.string.toast_saved)
            reply.send(true, null)
        } catch (_: Exception) {
            toast(R.string.toast_save_failed)
            reply.send(false, "io")
        }
    }

    private fun beginRead(reply: ShellBridge.ReadReply) {
        readReply = reply
        try {
            openRead.launch(arrayOf("application/json", "text/plain", "application/octet-stream"))
        } catch (_: Exception) {
            readReply = null
            reply.send(false, null, "unreadable")
        }
    }

    private fun onBackupChosen(uri: Uri?) {
        val reply = readReply ?: return
        if (uri == null) {
            readReply = null
            val cancelled = BackupReader.fromPicker(true, null)
            reply.send(false, null, cancelled.reason)
            return
        }
        readExecutor.execute {
            val result = try {
                contentResolver.openInputStream(uri).use { stream ->
                    BackupReader.fromPicker(false, stream)
                }
            } catch (_: Exception) {
                BackupReader.Result(false, reason = "unreadable")
            }
            mainHandler.post {
                if (readReply !== reply) return@post
                readReply = null
                reply.send(result.ok, result.text, result.reason)
            }
        }
    }

    private fun beginShare(decision: BridgeValidator.Decision, reply: ShellBridge.Reply) {
        shareReply = reply
        shareSession.launched()
        ShareEvents.onChosen = {
            mainHandler.post {
                mainHandler.removeCallbacks(shareAbort)
                if (shareSession.picked() == "ok") finishShare(true, null)
            }
        }
        val send = Intent(Intent.ACTION_SEND)
        val bytes = decision.bytes
        if (bytes != null) {
            val uri = try {
                writeShared(decision.name ?: "sensorlens", bytes)
            } catch (_: Exception) {
                finishShare(false, "io")
                return
            }
            send.type = decision.mime ?: "application/octet-stream"
            send.putExtra(Intent.EXTRA_STREAM, uri)
            send.clipData = android.content.ClipData.newRawUri("shared", uri)
            send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            if (!decision.text.isNullOrEmpty()) send.putExtra(Intent.EXTRA_TEXT, decision.text)
        } else {
            send.type = "text/plain"
            send.putExtra(Intent.EXTRA_TEXT, decision.text ?: "")
        }
        val flags = if (Build.VERSION.SDK_INT >= 31) {
            android.app.PendingIntent.FLAG_UPDATE_CURRENT or android.app.PendingIntent.FLAG_MUTABLE
        } else {
            android.app.PendingIntent.FLAG_UPDATE_CURRENT
        }
        val pending = android.app.PendingIntent.getBroadcast(
            this,
            0,
            Intent(this, ShareResultReceiver::class.java),
            flags,
        )
        val chooser = Intent.createChooser(send, null, pending.intentSender)
        if (bytes != null) {
            chooser.clipData = send.clipData
            chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(chooser)
        } catch (_: ActivityNotFoundException) {
            finishShare(false, "io")
        } catch (_: SecurityException) {
            finishShare(false, "io")
        }
    }

    private fun finishShare(ok: Boolean, error: String?) {
        val reply = shareReply ?: return
        shareReply = null
        mainHandler.removeCallbacks(shareAbort)
        reply.send(ok, error)
    }

    private fun writeShared(name: String, bytes: ByteArray): Uri {
        resetShared(deleteAll = false)
        val dir = File(cacheDir, "shared")
        dir.mkdirs()
        val file = File(dir, name)
        file.writeBytes(bytes)
        return FileProvider.getUriForFile(this, "$packageName.fileprovider", file)
    }

    private fun resetShared(deleteAll: Boolean) {
        val dir = File(cacheDir, "shared")
        if (!dir.exists()) return
        val cutoff = System.currentTimeMillis() - 60L * 60L * 1000L
        dir.listFiles()?.forEach { file ->
            if (deleteAll || file.lastModified() < cutoff) file.delete()
        }
    }

    private fun openResolved(raw: String) {
        val resolved = SitePolicy.resolve(raw) ?: return
        when (SitePolicy.navigation(resolved)) {
            SitePolicy.Nav.ALLOW -> webView?.loadUrl(resolved.toString())
            SitePolicy.Nav.EXTERNAL -> launchExternal(resolved.toString())
            SitePolicy.Nav.DROP -> Unit
        }
    }

    private fun launchExternal(url: String) {
        val uri = Uri.parse(url)
        val intent = if (uri.scheme.equals("mailto", ignoreCase = true)) {
            Intent(Intent.ACTION_SENDTO, uri)
        } else {
            Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE)
        }
        try {
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            toast(R.string.toast_no_app)
        } catch (_: SecurityException) {
            toast(R.string.toast_no_app)
        }
    }

    private fun toast(res: Int) {
        Toast.makeText(this, res, Toast.LENGTH_SHORT).show()
    }

    private fun showUpdateScreen() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 96, 48, 48)
            setBackgroundColor(Color.parseColor("#F4F1FA"))
        }
        root.addView(TextView(this).apply {
            text = getString(R.string.webview_title)
            textSize = 22f
        })
        root.addView(TextView(this).apply {
            text = getString(R.string.webview_body)
            textSize = 16f
            setPadding(0, 24, 0, 24)
        })
        root.addView(Button(this).apply {
            text = getString(R.string.webview_button)
            setOnClickListener {
                try {
                    startActivity(WebViewGate.playIntent())
                } catch (_: ActivityNotFoundException) {
                    toast(R.string.toast_no_app)
                }
            }
        })
        setContentView(root)
    }

    private fun destroyTransport() {
        mainHandler.removeCallbacks(dropTransport)
        val view = transport ?: return
        transport = null
        transportUrl = null
        view.stopLoading()
        view.destroy()
    }

    private inner class ShellClient(
        private val loader: WebViewAssetLoader,
    ) : WebViewClient() {
        override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse {
            val url = request.url
            val response = try {
                if (!pageOrigin(url)) {
                    errorResponse(403, "Forbidden", "forbidden")
                } else {
                    val rawPath = url.encodedPath ?: "/"
                    val route = SitePolicy.route(request.method, url.host, rawPath)
                    if (route.status != 200) {
                        errorResponse(route.status, route.reason, route.body ?: "not found")
                    } else {
                        loader.shouldInterceptRequest(url)
                            ?: errorResponse(404, "Not Found", "not found")
                    }
                }
            } catch (_: Exception) {
                errorResponse(404, "Not Found", "not found")
            }
            val host = url.host
            if (host.isNullOrEmpty() || !host.equals(SiteConfig.PAGE_HOST, ignoreCase = true)) {
                InterceptProbe.note(host, response.statusCode)
            }
            return response
        }

        private fun pageOrigin(url: Uri): Boolean {
            val scheme = url.scheme ?: return false
            if (!scheme.equals("https", ignoreCase = true)) return false
            if (!url.userInfo.isNullOrEmpty()) return false
            val port = url.port
            return port == -1 || port == 443
        }

        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            val resolved = SitePolicy.resolve(request.url.toString()) ?: return true
            return when (SitePolicy.navigation(resolved)) {
                SitePolicy.Nav.ALLOW -> false
                SitePolicy.Nav.EXTERNAL -> {
                    launchExternal(resolved.toString())
                    true
                }
                SitePolicy.Nav.DROP -> true
            }
        }

        override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
            mainHandler.post { mountWebView(startUrl()) }
            return true
        }
    }

    private inner class ShellChrome : WebChromeClient() {
        override fun onCreateWindow(
            view: WebView,
            isDialog: Boolean,
            isUserGesture: Boolean,
            resultMsg: Message,
        ): Boolean {
            if (!isUserGesture) return false
            val hit = view.hitTestResult
            val extra = hit.extra
            val anchor = (hit.type == WebView.HitTestResult.SRC_ANCHOR_TYPE ||
                hit.type == WebView.HitTestResult.SRC_IMAGE_ANCHOR_TYPE) &&
                !extra.isNullOrBlank()
            if (anchor) {
                openResolved(extra)
                return false
            }
            if (transport != null) return false
            val probe = WebView(applicationContext)
            val settings = probe.settings
            settings.javaScriptEnabled = false
            settings.blockNetworkLoads = true
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            probe.webViewClient = object : WebViewClient() {
                override fun shouldInterceptRequest(v: WebView, request: WebResourceRequest): WebResourceResponse {
                    return errorResponse(403, "Forbidden", "forbidden")
                }

                override fun shouldOverrideUrlLoading(v: WebView, request: WebResourceRequest): Boolean {
                    noteTransport(request.url.toString())
                    return true
                }

                override fun onPageStarted(v: WebView, url: String, favicon: Bitmap?) {
                    noteTransport(url)
                }
            }
            val carrier = resultMsg.obj as? WebView.WebViewTransport ?: return false
            carrier.webView = probe
            resultMsg.sendToTarget()
            transport = probe
            transportUrl = null
            mainHandler.postDelayed(dropTransport, 2000)
            return true
        }

        override fun onShowFileChooser(
            webView: WebView,
            filePathCallback: ValueCallback<Array<Uri>>,
            fileChooserParams: FileChooserParams,
        ): Boolean {
            fileCallback?.onReceiveValue(null)
            fileCallback = filePathCallback
            return try {
                openDoc.launch(arrayOf("application/json", "text/plain", "application/octet-stream"))
                true
            } catch (_: Exception) {
                fileCallback?.onReceiveValue(null)
                fileCallback = null
                true
            }
        }

        override fun onPermissionRequest(request: PermissionRequest) {
            request.deny()
        }

        override fun onGeolocationPermissionsShowPrompt(origin: String, callback: GeolocationPermissions.Callback) {
            callback.invoke(origin, false, false)
        }
    }

    private fun noteTransport(url: String) {
        if (transportUrl != null) return
        transportUrl = url
        mainHandler.post {
            destroyTransport()
            openResolved(url)
        }
    }

    companion object {
        private const val PREFS = "sensorlens"
        private const val PREF_THEME = "theme"
    }
}
