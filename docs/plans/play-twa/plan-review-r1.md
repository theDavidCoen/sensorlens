# Plan review, round 1

Verdict: REVISE

Plan review, round 1, against SensorLens `main` at `ddb62d3` (tag `v2.3.0`) and the confirmed brief. `@bubblewrap/cli@1.28.1` and `@bubblewrap/core@1.28.1` are the published packages (both are the current latest). The repository is untouched.

No critical finding. Five high findings block acceptance. The human confirmations match the flow: `exemption: any-other`, `risk: security-sensitive`, `data collection: yes`, `account system: no`, credit not approved, best-of-n no, execution and judges `grok-4.7` at `reasoning_effort=xhigh` and `fast=false`, one same-params follow-up, then stop, with David's co-review before merge.

Checked and holding: `host`, `minSdkVersion`, `orientation` (`natural` is in the 1.28.1 enum), `fallbackType`, `enableNotifications`, and `signingKey` (`path` and `alias` only) are real manifest fields. `targetSdk` and `compileSdk` are not. The 1.28.1 Gradle template hardcodes `compileSdkVersion 36` and `targetSdkVersion 36`; `minSdkVersion` is the only SDK value read from the manifest. JDK 17 is required (`JdkHelper` accepts a `17.0` string and rejects other majors). Node is `>=18`. Live `icon-512.png` and `icon-maskable-512.png` are 512x512 and match the repo byte sizes (70914 and 55822). The web manifest URL is `https://www.sensorlens.it/manifest.webmanifest`. `site/privacy-cookie.html` already describes the nginx combined log, so leaving that page frozen is consistent with the Data safety declaration.

## 1. Blocking issues

**R1-1 high.** Plan item 1. The version string in a 1.28.1 `twa-manifest.json` is the JSON field `appVersion`. `TwaManifestJson` defines `appVersion: string`, and the loader assigns `this.appVersionName = data.appVersion`. A file that contains only `appVersionName` loads an empty version name, and the generated `versionName` follows that empty value. `splashScreenFadeOutDuration` is required on load and has no default in the file constructor; the Gradle template prints it straight into `app/build.gradle`, so a missing value produces a broken Gradle file. Set it to `300`. Shortcuts are a different object from `site/manifest.webmanifest`: each entry needs `name`, `shortName`, `url`, and `chosenIconUrl`. `chosenIconUrl` is mandatory, and a copied web shortcut (`short_name`, `icons`) throws while the manifest is loading. Use these four, with absolute URLs:

- Calcola, Calcola, `https://www.sensorlens.it/?mobile=1&tab=calcola`, `https://www.sensorlens.it/icon-192.png`
- Esplora, Esplora, `https://www.sensorlens.it/?mobile=1&tab=esplora`, same icon
- Il mio corredo, Corredo, `https://www.sensorlens.it/?mobile=1&tab=corredo`, same icon
- Guida, Guida, `https://www.sensorlens.it/?mobile=1&tab=guida`, same icon

`webManifestUrl` is `https://www.sensorlens.it/manifest.webmanifest`. `startUrl` is `/`. Leave `fullScopeUrl` unset so the intent filter covers the whole www host (`AndroidManifest.xml` adds `pathPrefix` only when that pathname is something other than `/`). Leave `additionalTrustedOrigins`, `features`, `serviceAccountJsonFile`, and `fingerprints` unset. `targetSdkVersion` and `compileSdkVersion` stay out of the manifest; after generation, the recipe checks that the ignored `app/build.gradle` still has both hardcoded at 36.

**R1-2 high.** Plan items 1 and 3. `bubblewrap build` has no output-folder mode that reads `android/twa-manifest.json` and leaves it alone. `--directory` is the generated project directory. `--manifest` is passed to `TwaManifest.fromFile` as a file path (the help text calls it a directory; the loader opens it as a file). The first `bubblewrap build` sees no `manifest-checksum.txt` and calls `updateProject(false, ...)`, which adds 1 to `appVersionCode`, prompts for a new version name when the current name is `2.3.0`, and writes the manifest back. A first build of the committed file would upload `versionCode` 2 and dirty the tracked JSON. The recipe on David's machine is:

1. Copy `android/twa-manifest.json` into a gitignored directory and set the real absolute keystore path only on that copy.
2. `npx --yes @bubblewrap/cli@1.28.1 update --skipVersionUpgrade --directory <ignored-dir> --manifest <copy>`.
3. `npx --yes @bubblewrap/cli@1.28.1 build --directory <ignored-dir> --manifest <copy> --signingKeyPath <absolute path outside the checkout>`.

Step 2 is what keeps `appVersion` `2.3.0` and `appVersionCode` 1. The build needs network, because update fetches `iconUrl`. JDK is 17, not 21. Node is 18 or newer. Record CLI `1.28.1`, the resolved `@bubblewrap/core` version, the JDK version, and the AAB sha256. CI does not run this.

**R1-3 high.** Plan items 1, 2, and 3. Security-sensitive (keystore custody). `signingKey` holds `path` and `alias` and does not hold a password. Passwords are typed at the prompt, or taken from `BUBBLEWRAP_KEYSTORE_PASSWORD` and `BUBBLEWRAP_KEY_PASSWORD` when both are set. The prompt rejects a password shorter than 6 characters. The default path in the library is `./android.keystore`, and jarsigner resolves a relative path from the process cwd, which can be inside the checkout. `CONTRIBUTING.md` forbids personal paths in the repo. The committed path is a non-personal absolute placeholder that does not exist, for example `/nonexistent/sensorlens-upload.keystore`, with alias `sensorlens`. David's real path is applied only on the ignored copy and via `--signingKeyPath`. The tracked file stays on the placeholder. `keytool -genkeypair` uses `-alias sensorlens -keyalg RSA -keysize 2048 -validity 10000` and does not put `-storepass` or `-keypass` on the command line. Both passwords go to the password manager and the encrypted backup. The build note omits the path and both passwords. `bubblewrap play publish` stays out of the recipe; it wants a service-account JSON, and David uploads the AAB himself. `bubblewrap fingerprint add` writes into the manifest it was pointed at, so it is not run against the tracked file.

**R1-4 high.** Plan items 3, 5, and Acceptance, against brief items 12 and 17. The app-signing SHA-256 exists only after the first Play upload. The upload-key SHA-256 can be printed earlier with `keytool -list -v -alias sensorlens`, and it is still not the app-signing certificate. `bubblewrap fingerprint` reads the local keystore, so it cannot produce the Play app-signing fingerprint. This draft PR stays open through one later commit on the same branch. Merge happens after that commit, the operator deploy, and the human proof.

1. Land the scaffolding commit with the placeholder `site/.well-known/assetlinks.json`. CI goes green. A URL bar is expected, because verification is impossible with the placeholder.
2. David builds `versionCode` 1 and uploads it to the internal track.
3. David supplies both public SHA-256 strings. The executor replaces the placeholder in the existing statement (`delegate_permission/common.handle_all_urls`, package `it.sensorlens.app`, both values in `sha256_cert_fingerprints`) and pushes that commit on this branch. CI runs again.
4. With David's OK, the operator deploys that file and the already committed vhost location. On 2026-12-10, `https://www.sensorlens.it/.well-known/assetlinks.json` returned nginx `404` `text/html` (146 bytes, no HSTS and no CSP). That is the default `location / { return 404; }` in `deploy/nginx/sensorlens` (lines 81-83), so the exact location at lines 237-243 is not what the live vhost is running. Apex `https://sensorlens.it/.well-known/assetlinks.json` is a Cloudflare `301` to the www URL. `https://sensorlens.davidcoen.it/.well-known/assetlinks.json` is `404`. The file and the location are both required: either one alone still 404s. This PR does not edit nginx. `tests/v9n/test_v9n.py` lines 79-96 lock those location bytes.
5. David attaches the upload SHA-256, the Play app-signing SHA-256, `curl -fsSI https://www.sensorlens.it/.well-known/assetlinks.json` showing `200`, `content-type: application/json`, and no `location` header, the statement list at `https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://www.sensorlens.it&relation=delegate_permission/common.handle_all_urls` showing both fingerprints, and the phone recording (Chrome, no URL bar; then airplane mode and the four tabs). The origin serves `.json` as `application/json` through `SimpleHTTPRequestHandler`. If the live type differs, stop and ask David. A Content-Type fix would be an nginx change, which this plan leaves out.
6. QA can PASS only with those artifacts. Review, then David writes `co-review ok`, then merge. Production is a later OK.

Merging the placeholder commit first leaves this PR without the proof the flow requires QA to see, and it leaves the fingerprint change unnamed.

**R1-5 high.** Plan item 4, against brief items 3, 13, and 15, and `docs/play-store-twa.md`. The current doc contradicts the confirmed brief, and item 4 postpones the correction until a second approval. Line 73 says no data is collected on a server. The brief, and `site/privacy-cookie.html` line 94, say the nginx combined log is collected and is not shared and not used for tracking, for security, fraud prevention, and compliance. The on-device kit is not collected. Line 30 says to keep the real fingerprint out of git; the brief commits both public SHA-256 strings. Lines 83-84 tell a later editor to add a store URL to `SHARE_CTA` and `shareCard()` in `src/v2/app.js`; the brief leaves both unchanged. Line 74 tells David to raise `targetSdkVersion` in the generated project; 1.28.1 already emits 36, and that generated tree stays uncommitted. The rewrite in this PR records the confirmed Data safety declaration and the IARC answers David already gave (PEGI 3 expected, ages 16-17 and 18+, no ads, no IAP). The Italian listing prose can stay a placeholder until David approves the text the lead writes outside the repo. The Data safety section does not wait.

## 2. Missing definitions

**R1-6 medium.** Plan item 3. The recipe also has to state the version policy and the closed test: `appVersion` stays `2.3.0`, `appVersionCode` starts at 1 and increases by 1 on each later upload, a web-only release does not get a new AAB, and `2.3.1` stays reserved for the Firefox nav fix. Closed testing is 12 testers for 14 days, recruited by David. The privacy URL stays `https://www.sensorlens.it/privacy-cookie.html`. The contact is `info@davidcoen.it`. Category is Photography. Production needs a separate OK. `docs/DEPLOY.md` lines 195-212 still call the fingerprint file a template and point at the old Play doc; the new recipe is the operator's instruction for this task, including the file copy to `<DOCROOT>/obiettivi/.well-known/assetlinks.json` and the vhost location.

**R1-7 medium.** Plan item 2. Git will not re-include a file when its parent directory is ignored. The ignore that keeps `android/twa-manifest.json` tracked is:

```
/android/*
!/android/twa-manifest.json
*.jks
*.keystore
*.aab
*.apk
```

Name the ignored Gradle directory in the recipe (the `--directory` from R1-2) and ignore that directory too. `*.key` in the current `.gitignore` does not match `android.keystore`.

**R1-8 medium.** Brief, against the brief template and the README CI gate. Acceptance commands are not listed. CI is `.github/workflows/ci.yml`: `actions/checkout@v4` with `fetch-depth: 0`, Python 3.12, then `scripts/run-tests.sh`. Lint is `absent`. Typecheck is `absent`. There is no Android build in CI. The runnable stack is the existing site at `https://www.sensorlens.it/`; this PR does not change the page, the service worker, or the privacy page. The web baseline is tag `v2.3.0`, which is the same commit as `main`. There is no previous TWA, so the device baseline is the first human recording. Device proof is `human`: the curl, the `keytool -list -v` output, the statement-list response, and the screen recording from R1-4. The executor does not claim a device or a simulator run.

## 3. Gaps in testing

**R1-9 medium.** Plan item 6. The static checks fit the current CI. `fetch-depth: 0` fetches tags, `HEAD` is `v2.3.0`, and `git diff --exit-code v2.3.0 -- site/index.html site/sw.js site/privacy-cookie.html` is empty today. `tests/v9n/test_v9n.py` does not hash `assetlinks.json`, so the later fingerprint edit keeps that test green as long as nginx is untouched. Bubblewrap, JDK, and an emulator are not in CI, and the plan should not add them.

The checks as written miss the 1.28.1 contract. Read `appVersion`, and require it to be `2.3.0` and `appVersionCode` to be the number `1`. A SemVer match would accept `2.3.1`. Read `minSdkVersion` (number 24), `enableNotifications` (boolean false), `fallbackType` `customtabs`, `orientation` `natural`, `host` `www.sensorlens.it`, and `signingKey.path` equal to the placeholder only. Require `additionalTrustedOrigins` absent or empty. Compare `packageId` with assetlinks `package_name` (`it.sensorlens.app`); assetlinks has no `packageId` field. Require one statement, relation `delegate_permission/common.handle_all_urls`. Allow the single placeholder `REPLACE_WITH_SHA256_FINGERPRINT_FROM_BUBBLEWRAP` on the scaffolding commit. The fingerprint commit tightens the same test so the placeholder is gone and the array is exactly two uppercase colon-separated SHA-256 values. A test that still allows the placeholder on the final head will stay green if that commit is forgotten. `git ls-files` covers tracked `*.jks`, `*.keystore`, `*.aab`, and `*.apk`.

## 4. Non-blocking suggestions

**R1-10 low.** Set `themeColorDark` to `#4F3AD6` and `navigationColorDark` to `#0B1226`. When those keys are absent, the loader uses `#000000`.

**R1-11 low.** Include `src/v2/logic.js` and `src/v2/app.js` in the `v2.3.0` diff. `APP_VERSION` in `src/v2/logic.js` is the version source of truth, and `SHARE_CTA` and `shareCard()` live in `src/v2/app.js`. The existing build-reproducibility test already fails if those sources change while `site/index.html` is frozen; the direct diff makes the guard obvious.

**R1-12 low.** `@bubblewrap/cli@1.28.1` depends on `@bubblewrap/core` at `^1.28.1`. Today both resolve to `1.28.1`, which is the template that hardcodes SDK 36. The build note records the core version, and David stops if it is anything else.

**R1-13 low.** Use one build note, `docs/play-builds.md`: date, CLI version, core version, JDK version, `appVersion`, `appVersionCode`, AAB sha256. The keystore path and both passwords stay out of it.

**R1-14 low.** Google and Chrome cache Digital Asset Links. A URL bar on the first launch after a correct deploy can be that cache. Compare curl and the statement-list API with the committed file before changing the fingerprints again.

All findings accepted. Plan v2 addresses them.

CHANGES REQUESTED
