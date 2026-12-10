# Plan v3

Accepted plan for the SensorLens Play TWA. Plan v2 is the base. The v3 amendments override v2 where they conflict. Plan review round 3 returned `ACCEPT` (`plan-review-r3.md`). Round 3 suggestion R3-1 is applied.

Branch `feat/play-twa`. One draft pull request to `main`. The pull request stays open across two commits (scaffolding, then fingerprints). Merge only after the fingerprint commit, the operator deploy, human proof, QA `PASS`, review `APPROVE`, and David's written `co-review ok`.

This executor commit is commit 1 (scaffolding). Commit 2 waits for David's real SHA-256 values and the real build row.

## 1. Manifest

`android/twa-manifest.json`, Bubblewrap 1.28.1 schema.

- `packageId` `it.sensorlens.app`
- `host` `www.sensorlens.it`
- `name` SensorLens
- `launcherName` SensorLens
- `startUrl` `/`
- `fullScopeUrl` unset
- `display` `standalone`
- `orientation` `natural`
- `themeColor` `#4F3AD6`
- `themeColorDark` `#4F3AD6`
- `navigationColor` `#0B1226`
- `navigationColorDark` `#0B1226`
- `navigationDividerColor` and `navigationDividerColorDark` unset. The 1.28.1 loader defaults are `#00000000` and `#000000`.
- `backgroundColor` `#0B1226`
- `iconUrl` `https://www.sensorlens.it/icon-512.png`
- `maskableIconUrl` `https://www.sensorlens.it/icon-maskable-512.png`
- `webManifestUrl` `https://www.sensorlens.it/manifest.webmanifest`
- `appVersion` `"2.3.0"` (the JSON field the loader reads)
- `appVersionCode` 1
- `minSdkVersion` 24
- `fallbackType` `customtabs`
- `enableNotifications` false
- `splashScreenFadeOutDuration` 300
- Shortcuts, each with `name`, `shortName`, `url`, and `chosenIconUrl` `https://www.sensorlens.it/icon-192.png`:
  - Calcola, Calcola, `https://www.sensorlens.it/?mobile=1&tab=calcola`
  - Esplora, Esplora, `https://www.sensorlens.it/?mobile=1&tab=esplora`
  - Il mio corredo, Corredo, `https://www.sensorlens.it/?mobile=1&tab=corredo`
  - Guida, Guida, `https://www.sensorlens.it/?mobile=1&tab=guida`
- `signingKey` path `/nonexistent/sensorlens-upload.keystore`, alias `sensorlens`
- `additionalTrustedOrigins`, `features`, `serviceAccountJsonFile`, and `fingerprints` unset
- No `targetSdk` or `compileSdk` fields

Any other field the 1.28.1 loader requires without a default is added by the executor, and named in the pull request body.

## 2. Gitignore

```
/android/*
!/android/twa-manifest.json
*.jks
*.keystore
*.aab
*.apk
/twa-build/
```

`/twa-build/` is the directory used in the recipe. The ignored manifest copy lives inside it. `*.keystore` covers `android.keystore`. `*.key` does not.

## 3. Recipe

`docs/play-store-twa.md` is the recipe. Node.js 18 or newer. JDK 17, not 21.

Create the upload key. No `-storepass` and no `-keypass` on the command line. Passwords are at least 6 characters, stored in the password manager and one encrypted backup. The keystore is outside the checkout. The same absolute path is the only `--signingKeyPath`:

```bash
keytool -genkeypair -alias sensorlens -keyalg RSA -keysize 2048 -validity 10000 \
  -keystore /absolute/path/outside/the/checkout/sensorlens-upload.keystore
```

From the repository root, create the directory, copy the manifest, and set `signingKey.path` only in that copy:

```bash
mkdir -p twa-build
cp android/twa-manifest.json twa-build/twa-manifest.json
# set signingKey.path only in twa-build/twa-manifest.json
cd twa-build
npx --yes @bubblewrap/cli@1.28.1 update --skipVersionUpgrade
npx --yes @bubblewrap/cli@1.28.1 build --signingKeyPath /absolute/path/outside/the/checkout/sensorlens-upload.keystore
sha256sum app-release-bundle.aab
```

No `--directory` or `--manifest` flags. Passwords are typed at the prompt, or taken from `BUBBLEWRAP_KEYSTORE_PASSWORD` and `BUBBLEWRAP_KEY_PASSWORD` when both are set. Never commit them.

`app-release-bundle.aab` is the signed bundle. The file under `app/build/outputs/bundle/release/` is unsigned.

Check generated `app/build.gradle` for `compileSdkVersion 36`, `targetSdkVersion 36`, `versionCode 1`, and `versionName "2.3.0"`. Stop if the resolved `@bubblewrap/core` is not `1.28.1`.

Never run `bubblewrap play publish`. Never run `bubblewrap fingerprint add` against the tracked file. David uploads the AAB to the internal track by hand.

Upload SHA-256: `keytool -list -v -alias sensorlens` against that same keystore path. App-signing SHA-256: Play Console, App integrity. Send both public strings to the lead.

Operator deploy, with David's OK: copy the fingerprint commit's file to `<DOCROOT>/obiettivi/.well-known/assetlinks.json`, and use the already committed vhost location. This pull request does not edit nginx.

Verification: `curl -fsSI` returns 200, content type `application/json`, no `Location` header. Statement list:

`https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://www.sensorlens.it&relation=delegate_permission/common.handle_all_urls`

Digital Asset Links cache (R1-14): Google and Chrome cache the statements. A URL bar on the first launch after a correct deploy can be that cache. Compare curl and the statement list with the committed file before changing the fingerprints again.

If the live content type differs, stop and ask David.

Version policy: `appVersion` stays `2.3.0`, `appVersionCode` starts at 1 and increases by 1 per upload, a web-only release does not get a new AAB, and `2.3.1` stays reserved for the Firefox navigation fix.

Closed test: 12 testers, 14 days, recruited by David. Production needs a separate OK.

Privacy URL `https://www.sensorlens.it/privacy-cookie.html`. Contact `info@davidcoen.it`. Category Photography.

Remove the old contradictions: the claim that no data is collected on a server, the instruction to keep the real fingerprint out of git, the instruction to raise `targetSdkVersion` by hand, and the instruction to add a store URL to `SHARE_CTA` and `shareCard()`.

Data safety: nginx combined-log fields (IP, time, path, status, bytes, referer, user agent). Collected, not shared, not for tracking. Purpose: App functionality only. Encrypted in transit is the Play HTTPS yes. "Device or other identifiers" is only the Play checkbox for IP and user agent. No extra Play data types. The on-device kit is not collected. There is no account.

David amendment, 2026-12-10 13:38 Europe/Rome: that purpose replaces security, fraud prevention, and compliance. No other change to this plan.

Content rating: PEGI 3 expected, target ages 16-17 and 18+, no ads, no IAP, sharing only when the user starts it.

Italian listing prose stays a placeholder until David approves the text the lead writes outside the repo.

## 4. Deploy doc

`docs/DEPLOY.md` around the assetlinks copy (previously lines 195-212) points at this recipe and the deploy steps: copy to `<DOCROOT>/obiettivi/.well-known/assetlinks.json`, and the already committed vhost location. David's OK. Do not deploy the placeholder for verification.

## 5. Build note

`docs/play-builds.md` is a template: date, CLI version, core version, JDK version, `appVersion`, `appVersionCode`, AAB sha256. Never the keystore path or the passwords.

After the build, David sends the actual row (date, CLI `1.28.1`, core `1.28.1`, JDK version string, `appVersion` `2.3.0`, `appVersionCode` `1`, sha256 of `twa-build/app-release-bundle.aab`). The executor commits that row in `docs/play-builds.md` on `feat/play-twa` together with the fingerprint commit, before merge. This scaffolding commit leaves the table empty.

## 6. Asset links on commit 1

`site/.well-known/assetlinks.json` stays the single placeholder `REPLACE_WITH_SHA256_FINGERPRINT_FROM_BUBBLEWRAP`.

## 7. Tests

In `scripts/run-tests.sh`, Python, no Android tooling in CI.

Parse `twa-manifest.json` and require `appVersion == "2.3.0"`, `appVersionCode == 1` (number), `minSdkVersion == 24`, `enableNotifications` is false, `fallbackType` `customtabs`, `orientation` `natural`, `host` `www.sensorlens.it`, `packageId` `it.sensorlens.app`, `signingKey.path` equal to the placeholder, `splashScreenFadeOutDuration` present, four shortcuts with `chosenIconUrl`, `additionalTrustedOrigins` absent or empty.

Asset links: exactly one statement, relation `delegate_permission/common.handle_all_urls`, namespace `android_app`, `package_name` equal to `packageId`. Commit 1 allows only the single placeholder. Commit 2 tightens the same test to exactly two uppercase colon-separated SHA-256 values and no placeholder, so a forgotten commit 2 fails QA by test review.

`git ls-files` shows no `*.jks`, `*.keystore`, `*.aab`, `*.apk`, nothing under `android/` except `twa-manifest.json`, and nothing under `twa-build/`. Both commits.

`git diff --exit-code v2.3.0 -- site/index.html site/sw.js site/privacy-cookie.html src/v2/logic.js src/v2/app.js`

Existing tests, including `tests/v9n`, stay green.

## 8. Changelog and frozen files

`CHANGELOG.md` gets an Unreleased entry in English, with no long dashes. No nginx edits. No change to `APP_VERSION`, the site page, the service worker, the privacy page, `SHARE_CTA`, or `shareCard()`.

## 9. Commit 2

Later, on the same branch: replace the placeholder with David's two public SHA-256 values, tighten the test, and commit the build row. That commit goes through CI and QA again.

## Acceptance

CI green (`actions/checkout@v4` `fetch-depth: 0`, Python 3.12, `scripts/run-tests.sh`). Lint absent. Typecheck absent. No Android build in CI. The runnable stack is the live site, unchanged. Web baseline is tag `v2.3.0`. Device baseline is the first human recording. Device proof is human: `keytool -list -v` output (upload SHA-256), Play app-signing SHA-256, curl result, statement-list response showing both fingerprints, and a screen recording of an internal or closed-track install on a phone with Chrome and no URL bar, then airplane mode with the four tabs working. The executor never claims a device or emulator run.

## v3 amendments (override v2)

- Recipe commands run from `twa-build` after `mkdir -p twa-build` and `cp`. No `--directory` or `--manifest`.
- `keytool -genkeypair` includes `-keystore` with the absolute path outside the checkout. That path is the only `--signingKeyPath`.
- Data safety lists the nginx combined-log fields and uses "Device or other identifiers" only as the Play checkbox for IP and user agent.
- The real build row is committed with the fingerprint commit, not in the scaffolding commit.
- `git ls-files` shows nothing under `twa-build/` on both commits.
- R3-1: the recipe starts with `mkdir -p twa-build`.
