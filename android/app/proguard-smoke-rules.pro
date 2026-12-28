# The smoke test APK calls Kotlin stdlib and coroutines facades that
# release-style R8 drops, including kotlin.LazyKt. The test APK does not
# bundle those libraries, so the smoke process cannot start without them.
# This file is applied only to releaseSmoke. App classes stay minified,
# and the release rules are unchanged.
-keep class kotlin.** { *; }
-keep class kotlinx.coroutines.** { *; }
