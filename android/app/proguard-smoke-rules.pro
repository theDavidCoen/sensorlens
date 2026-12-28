# The smoke test APK calls libraries that release-style R8 drops from the
# app, including kotlin.LazyKt and ListenableFuture. The minified test APK
# treats those app dependencies as provided, so the smoke process cannot
# load them unless this build keeps them. This file is applied only to
# releaseSmoke. App classes stay minified, and the release rules are unchanged.
-keep class kotlin.** { *; }
-keep class kotlinx.coroutines.** { *; }
-keep class com.google.common.util.concurrent.ListenableFuture { *; }
-keep class androidx.concurrent.futures.** { *; }
