# R8 keeps the WebView callbacks and the bridge types the framework calls by reflection.
-keep class it.sensorlens.app.MainActivity { *; }
-keep class it.sensorlens.app.ShellBridge { *; }
-keep class it.sensorlens.app.ShareResultReceiver { *; }
-keep class it.sensorlens.app.SitePathHandler { *; }
-keep class it.sensorlens.app.WebViewGate { *; }
-keepclassmembers class * extends android.webkit.WebViewClient { *; }
-keepclassmembers class * extends android.webkit.WebChromeClient { *; }
-dontwarn org.json.**
