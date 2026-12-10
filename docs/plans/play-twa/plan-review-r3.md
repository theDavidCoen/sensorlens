# Plan review, round 3

Verdict: ACCEPT

Plan review, round 3. R2-1 through R2-5 are taken up in the amendments, and the rest of v2 still stands. The repository is untouched.

The amended commands match `@bubblewrap/cli@1.28.1`. From inside `twa-build`, `update --skipVersionUpgrade` reads `./twa-manifest.json`, writes `manifest-checksum.txt` there, and generates `./gradlew`. `build` then finds that checksum, leaves `appVersion` `2.3.0` and `appVersionCode` `1` in place, and runs Gradle, `zipalign`, and `jarsigner` in that same directory. The signed bundle is `app-release-bundle.aab`. A missing Gradle file on the first update is ignored by the CLI's `rmdir`. `keytool -keystore` and `--signingKeyPath` share one absolute path outside the checkout. The Data safety text keeps the nginx combined-log fields from the brief. The build row is committed with the fingerprint commit, and both commits reject a tracked `twa-build/`.

## 1. Blocking issues

None.

## 2. Missing definitions

None.

## 3. Gaps in testing

None.

## 4. Non-blocking suggestions

**R3-1 low.** Item 3. `cp android/twa-manifest.json twa-build/twa-manifest.json` needs the directory to exist. The recipe should start with `mkdir -p twa-build` from the repo root. This is below the round-3 bar.

ACCEPT
