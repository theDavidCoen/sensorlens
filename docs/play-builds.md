# Play TWA build notes

One row per AAB David builds and uploads. The executor commits the row on `feat/play-twa` together with the fingerprint commit, before merge. The first row is the internal-track upload from 2026-12-10.

Do not write the keystore path, the keystore password, or the key password in this file.

| Date | CLI version | Core version | JDK version | appVersion | appVersionCode | AAB sha256 | Track |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-10 | 1.28.1 | 1.28.1 | OpenJDK Runtime Environment Temurin-17.0.11+9 (build 17.0.11+9) | 2.3.0 | 1 | f815cf23d4ab6d822c483ebca5942d4cec631649a454b8d71ff3fd4615f80b8d | internal |

The AAB sha256 is the sha256 of `twa-build/app-release-bundle.aab`, the signed bundle. For this task the CLI version is `1.28.1`, the core version is `1.28.1`, `appVersion` is `2.3.0`, and the first `appVersionCode` is `1`.
