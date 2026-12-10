# Play TWA build notes

One row per AAB David builds and uploads. The executor commits the row on `feat/play-twa` together with the fingerprint commit, before merge. David sends the values after the build. This scaffolding commit records no build.

Do not write the keystore path, the keystore password, or the key password in this file.

| Date | CLI version | Core version | JDK version | appVersion | appVersionCode | AAB sha256 |
| --- | --- | --- | --- | --- | --- | --- |

The AAB sha256 is the sha256 of `twa-build/app-release-bundle.aab`, the signed bundle. For this task the CLI version is `1.28.1`, the core version is `1.28.1`, `appVersion` is `2.3.0`, and the first `appVersionCode` is `1`.
