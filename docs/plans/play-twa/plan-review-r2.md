# Plan review, round 2

Verdict: REVISE

Plan review, round 2. The v2 plan replaces v1, and it takes up R1-1 through R1-14. The repository is untouched. No critical finding.

These v2 choices match the 1.28.1 loader. `appVersion` is the JSON field the loader reads. `navigationDividerColor` and `navigationDividerColorDark` have defaults (`#00000000` and `#000000`); leaving them unset is valid. `themeColor`, `navigationColor`, and `backgroundColor` have no default and are set in the plan. `targetSdkVersion` and `compileSdkVersion` stay out of the manifest; the template hardcodes both at 36. The merge order (one draft PR, fingerprint commit, deploy, human proof, QA, review, `co-review ok`) matches the brief. Commit 1's test allows only the placeholder, and commit 2 tightens it.

## 1. Blocking issues

**R2-1 high.** Plan item 3. The two `npx` commands, run from the repo root, do not build the app. `@bubblewrap/cli@1.28.1` `build.js` constructs `GradleWrapper` with no project location, so `bundleRelease` and `assembleRelease` run `./gradlew` in `process.cwd()`. `zipalign`, `jarsigner`, and the output paths are also relative to that cwd: the unsigned bundle is `./app/build/outputs/bundle/release/app-release.aab`, and the signed file is `./app-release-bundle.aab`. `--directory` is applied to project generation and to `manifest-checksum.txt` only. The build help text does not document `--directory`. From the repo root, Gradle looks for `./gradlew` and does not find the project under `twa-build/`.

Run both commands with the shell already in `twa-build` (repo root, so `/twa-build/` still matches `.gitignore`):

```bash
cp android/twa-manifest.json twa-build/twa-manifest.json
# set signingKey.path only in twa-build/twa-manifest.json
cd twa-build
npx --yes @bubblewrap/cli@1.28.1 update --skipVersionUpgrade
npx --yes @bubblewrap/cli@1.28.1 build --signingKeyPath /absolute/path/outside/the/checkout/sensorlens-upload.keystore
sha256sum app-release-bundle.aab
```

`update --skipVersionUpgrade` has to run in that directory first, so the checksum exists and `build` does not increment `appVersionCode`. The build note hashes `app-release-bundle.aab` in `twa-build`. That is the signed bundle. The file under `app/build/outputs/bundle/release/` is unsigned.

**R2-2 high.** Plan item 3. Security-sensitive (upload-key custody). The `keytool` line, copied as written, has no `-keystore`. The JDK then uses the default store, the user's `~/.keystore`, and will modify that file when it already exists. The recipe's command includes an explicit new file outside the checkout, and that same absolute path is the only `--signingKeyPath`:

```bash
keytool -genkeypair -alias sensorlens -keyalg RSA -keysize 2048 -validity 10000 \
  -keystore /absolute/path/outside/the/checkout/sensorlens-upload.keystore
```

No `-storepass` and no `-keypass` on the command line. Passwords are at least 6 characters, stored in the password manager and one encrypted backup. The path stays out of git and out of `docs/play-builds.md`.

## 2. Missing definitions

**R2-3 medium.** Plan item 3, against the unchanged brief and `site/privacy-cookie.html` line 94. The Data safety paragraph should keep the nginx combined-log fields from the brief: IP, time, path, status, bytes, referer, and user agent. Collected, not shared, not for tracking, for security, fraud prevention, and compliance. The on-device kit is not collected. There is no account. "Encrypted in transit" can stay as the Play yes/no for HTTPS. "Device or other identifiers" can name the Play checkbox for IP and user agent. That checkbox does not replace the field list. Referer can be another site's URL; the doc does not add a Play type the brief did not confirm, such as web browsing history. Content rating stays as written: PEGI 3 expected, ages 16-17 and 18+, no ads, no IAP, sharing only when the user starts it.

**R2-4 medium.** Plan item 5. `docs/play-builds.md` is a template with the right columns and with the keystore path and passwords excluded. The brief still requires the actual row to be recorded. After the build, David sends the date, CLI `1.28.1`, core `1.28.1`, the JDK version string, `appVersion` `2.3.0`, `appVersionCode` `1`, and the sha256 of `twa-build/app-release-bundle.aab`. The executor commits that row on `feat/play-twa` before merge. An empty template does not record the build.

## 3. Gaps in testing

**R2-5 medium.** Plan item 7. Security-sensitive (the real keystore path). `git ls-files` is specified for `android/` and for `*.jks`, `*.keystore`, `*.aab`, and `*.apk`. It also has to show nothing under `twa-build/`. That directory is where the recipe writes `signingKey.path` to David's real absolute path. A tracked copy would put a personal path in git. `/twa-build/` is already the gitignore entry; the test is what keeps it true on both commits.

The rest of item 7 matches the loader and the two-commit sequence. `git diff --exit-code v2.3.0` against the named web files is valid on this CI: `fetch-depth: 0`, and `main` is tag `v2.3.0`. Lint and typecheck stay `absent`. No Android tooling in CI.

## 4. Non-blocking suggestions

None.

All findings accepted. Plan v3 addresses them.

CHANGES REQUESTED
