# Plan WMSE-25: standalone SensorLens Android app

Draft v12 by the lead, 2026-12-16 (Europe/Rome), after plan review R10 (section 25; R10 was the last round, and David decided at 14:35 on 16 Dec 2026: "Correggi il progetto e avvia lo sviluppo", so no further plan review), rebased on main f85e88c (WMSE-26 merged 16 Dec 12:56) and updated for the R9 wording fixes (section 24), after plan review R8 (section 23), after plan review R7 (section 22), after plan review R6 (section 21), after plan review R5 (section 20), after plan review R4 (section 19), after plan review R3 (section 18), after plan review R2 (section 16), after David's two decisions of 13:51 and 13:52 (section 17: the "Salva file" button and variant A, the page loads its own catalogue) and, before that, after R1 (fresh grok-4.7 xhigh judge, CHANGES REQUESTED, findings R1-1 to R1-28; the answer to each is in section 15). Plan review is closed: R10 was the last round and David decided to correct the plan and start execution (section 25). QA and code review verify the fixes during execution. Brief: /workspace/wmse-notes/brief-wmse25.md. Branch: feat/android-app (proposed), one draft PR to main.
All repo paths below were checked against the main branch of theDavidCoen/sensorlens on 2026-12-15 (at ddb62d3) and, for v11, on 2026-12-16 against main f85e88c (the WMSE-26 squash merge) through raw.githubusercontent.com and the GitHub API. "New" means the path does not exist today.

## 0. Decisions this plan implements

| # | Decision (David, 2026-12-15) | Effect in this plan |
|---|---|---|
| D1 | Test = Chrome app disabled, Android System WebView enabled | Acceptance A3. The shell shows a native "update WebView" screen when WebView or its features are missing. |
| D2 | Small Kotlin shell, no Capacitor | Section 3. Dependencies limited to AndroidX core, activity, webkit and the Kotlin stdlib. |
| D3 | Same upload keystore, versionName 2.5.0, versionCode 2, minSdk 24, target and compile SDK 36 | Sections 2.3 and 10. |
| D4 | Proof = internal-track update, no uninstall | Sections 9 and 10. |
| D5 | Start from main, PR #17 unmerged, carry only the ubuntu-24.04 pin, assetlinks untouched | Sections 2.1, 2.2, 10. |
| D6 | Catalogue and lens photos stay on the server, fetched when online, cached, offline from cache. Bundled snapshot only as first-run fallback | Section 3.4 (the store) and section 3.4a (the page loads its own catalogue, David's decision of 2026-12-15 13:52, R2-1). Needs INTERNET. Data safety in section 8. |
| D7 | No kit migration | Nothing to build. Note in CHANGELOG. |
| D8 | Long-press shortcuts in v1. External and sensorlens.it links open in the browser | Sections 3.5 and 3.8. |
| D9 | Back button, backup import and export, save image, share through a narrow bridge. No Google backup, always phone UI, theme-following status bar, tab bar above gesture bar, no WebView debugging in release | Sections 3.5 to 3.9. |
| D10 | Chrome build was never sent to review. Lead updates Data safety | Sections 8 and 10. |
| D11 | CI builds unsigned. David signs and uploads. Phones: Xiaomi 13T Pro, Samsung S26 | Sections 6 and 10. |
| D12 | Proof is David's recording plus an online catalogue-change check | Section 9. |

## 1. Architecture in one picture

~~~
Android app (it.sensorlens.app, versionCode 2, 2.5.0)
  MainActivity (the only exported component)
    WebView loads https://appassets.androidplatform.net/index.html?mobile=1   (permanent origin)
      shouldInterceptRequest -> SitePathHandler
          1. catalogue routes (lenses, fotocamere, update-status, lens-img, cam-img): CatalogueStore
             (network first from https://www.sensorlens.it, disk cache, bundled copy last; order per route in 3.3 and 3.4)
          2. other bundled assets (page, privacy page, hero images, icons, logo): generated copy of an allowlist of site/
          3. everything else: a real HTTP 403, 404 or 405 response, never a network request
      shouldOverrideUrlLoading -> stays in the app only for the permanent origin and two pages, else ACTION_VIEW in the browser
      WebMessageListener "SensorLensNative" (allowed origin = the permanent origin only)
          save file | share (text or file) | theme colour      <- the whole bridge
      DocumentStartScript bridge-shim.js (no service worker, share, download, theme observer)
  HTTP client: java.net.HttpsURLConnection (no OkHttp), one pinned host, no redirects
~~~

Nothing from the website is loaded at run time except catalogue data and photos. The page, scripts and styles come from the package (never refreshed from the server). The page itself asks for the catalogue (3.4a, decided by David). The website keeps its service worker. The Play build never registers it.

## 2. Repository changes (grounded in main)

### 2.1 CI and ignore files (existing)

- `.github/workflows/ci.yml` (existing, one job `tests` on `ubuntu-latest`): change `runs-on` to `ubuntu-24.04` with the same comment PR #17 used (ubuntu-latest is 26.04 and Playwright 1.65 install-deps asks for font packages that image lacks). Keep the rest. Add the jobs of section 6.
- `.gitignore` (existing): add `*.jks`, `*.keystore`, `*.aab`, `*.apk`, `/android/.gradle/`, `/android/**/build/`, `/android/local.properties`. Do NOT copy PR #17's `/android/*` plus `!/android/twa-manifest.json` pattern: it would ignore the whole Gradle project. `test_android_static` runs `git check-ignore -q` on `android/app/build.gradle.kts`, `android/gradle/wrapper/gradle-wrapper.jar` and `android/gradle/verification-metadata.xml` and fails if any is ignored. The existing `/build/` and `/dist/` lines stay.
- `scripts/run-tests.sh` (existing): add three `run` lines after `test_v2_mobile`: `test_android_static`, `test_android_assets`, `test_android_web` (same pattern as the others; `test_android_web` goes in block 1 next to the other Playwright tests).

### 2.2 Site patches (existing files, minimal; each a verifiable patch: input sha, exact replacement count, output sha)

- `src/v2/logic.js` line 7: `var APP_VERSION = "2.4.0";` becomes `"2.5.0"` (v11: main f85e88c is 2.4.0 since the WMSE-26 merge; the app release is 2.5.0 and the page version follows it, see section 24) (version source of truth per `src/README.md`).
- `site/index.html`: regenerated, not patched by hand. `tests/v9l/test_v9l.py` and `tests/v9o/test_v9o.py` require `src/v2/build_v2.py` to reproduce it byte for byte from the frozen 0.17.0 page and the `src/v2/` sources, so the version edit, the data loading (3.4a) and the button (3.10) all go through `src/v2/` and the regeneration procedure of 3.4a. The single-patch description of the old plan no longer applies; the old and new sha256 are recorded in the PR. R5-10: the regenerated page contains ALL of `app.js`, so the negative checks that the existing tests run on `site/index.html` (verified by grep on main, 2026-12-15) now apply to the new code, and none of these literals may appear in `src/v2/*.js`, `v2.css` or in any string the new code builds: `"sim"` (`tests/v9l/test_v9l.py` line 131), `Ingrandimento ×`, `fino a 3 volte`, `lenstip` and `v9k` in any case (v9l, v9l2, v9j cameras), `labels_note` and `mf_note` (v9n), `install.js` and `src/v9m/install.js` (v9m install), `dof-scene-subject`, `opticallimits-logo.png`, `opticallimits.com/wp-content`, `APS-C Fuji`, `ANTEPRIMA`, `**Adatto**`, `unsplash` and `Brooke Cagle` in any case, and the words `fiori`, `lampione`, `alberi a 40`. The executor re-greps `tests/` for `not in H` and for `re.search` on `H` or `noB64` before writing code (names such as a test marker lens `ZZ Test 50mm` are fine), and runs v9l and v9o right after the first regeneration, so a collision shows at once and not at CI.
- `site/sw.js`: `APP_VERSION` from 2.4.0 to 2.5.0 and `VERSION` from `sensorlens-v2-5` to `sensorlens-v2-6` (README: the cache name changes when a precached file changes; `index.html` and `privacy-cookie.html` are precached). Update the comment on line 1, and keep it free of the literal `(2.2.0)`, which `tests/v2/test_v2_mobile.py` line 1565 forbids in `sw.js` (R3-15; the new comment says `(2.5.0)`).
- `site/privacy-cookie.html`: add one Italian paragraph "App Android" (section 8.3). The historical sentence "Dalla versione 2.3.0" stays as it is, and so does the sentence "Ultimo aggiornamento: 25 novembre 2026.", which now continues with the WMSE-26 integration note "Integrazione del 15 dicembre 2026: la chiave sensorlens.v2.bodies non lascia il telefono ed è nel file di backup." (checked on f85e88c; R2-10). The new paragraph carries its own date inside the paragraph ("App Android, dalla versione 2.5.0"). If David wants the page's last-update sentence changed, `tests/v9l/test_v9l.py` line 134 changes in the same commit; the plan does not do that by default.
- `CHANGELOG.md`: add the heading `## [2.5.0] - <date of the commit>` directly under an empty `## [Unreleased]` and put the entries (Added: Android app; Changed: version, privacy page, Play packaging) under it. Reason: `tests/v2/test_v2_logic.py` lines 273 to 289 require the FIRST `## [x.y.z]` heading of `CHANGELOG.md` to equal `APP_VERSION` in `logic.js`, `sw.js` and the README line "Current version: **x.y.z**". `CONTRIBUTING.md` normally creates that heading at release time; this PR creates it now so the suite is green, and the release step later is tag only, with no further edit of the file. `README.md`: "Current version: **2.5.0**", a new section "Android app", and the service worker paragraphs at lines 49 and 128 name the new cache.
- Page code (3.4a and 3.10): `src/v2/app.js` also changes (the data loading and the "Salva file" button) and `site/index.html` is regenerated by `src/v2/build_v2.py`, never hand edited.

- Every test that hardcodes the cache name or the version changes with it (v12, R10-1: the COMPLETE list, checked by grep on main f85e88c over every text file of the repository on 2026-12-16). WMSE-26 moved all of these to 2.4.0 and `sensorlens-v2-5`, and its plan listed the same set (`docs/plans/wmse26-plan.md` lines 133 and 158). Places that pin the live cache `sensorlens-v2-5` and move to `sensorlens-v2-6`:
  - `tests/v9j/test_v9j_pwa.py` line 81 (the live cache check: name and `startswith("sensorlens-v2-5-")`) and line 82 (`caches.open('sensorlens-v2-5-core')`);
  - `tests/v9j/test_v9j_pwa.py` line 150: the deletion check ends with the POSITIVE `any(k.startswith("sensorlens-v2-5-") for k in keys)`, which becomes `any(k.startswith("sensorlens-v2-6-") for k in keys)`, AND the same line gets `"sensorlens-v2-5-core" not in keys` and `"sensorlens-v2-5-runtime" not in keys` next to the existing `"sensorlens-v2-4-core" not in keys` and its runtime twin. Leaving the positive check on `sensorlens-v2-5-` would make the line unsatisfiable (R10-1);
  - `tests/v9j/test_v9j_pwa.py` lines 142 and 143 seed the older `sensorlens-v2-4-core` and `-runtime`; they stay, and the seeds gain `sensorlens-v2-5-core` and `sensorlens-v2-5-runtime`;
  - `tests/v9l/test_v9l.py` line 127, `tests/v9l2/test_v9l2.py` line 28, `tests/v9m/test_v9m_canonical.py` line 85, `tests/v9m/test_v9m_favicon.py` line 44, `tests/v9m/test_v9m_install.py` line 129, `tests/v9n/test_v9n.py` lines 76 and 77, `tests/v9o/test_v9o.py` lines 49 and 50, `tests/v9j/test_v9j2_text.py` line 40, `tests/v9j/test_v9j_cameras.py` line 77: each checks `'const VERSION = "sensorlens-v2-5";' in sw` (the check name also says `sensorlens-v2-5`);
  - `tests/v2/test_v2_mobile.py` line 1562 (check name) and line 1564 (`'const VERSION = "sensorlens-v2-5";' in sw_src`);
  - `site/sw.js` line 13, the source itself (`const VERSION = "sensorlens-v2-5";`).
  Places that pin the literal version `2.4.0` and move to `2.5.0`: `src/v2/logic.js` line 7 and `site/index.html` line 6054 (regenerated), `site/sw.js` lines 1 and 12, `tests/v2/test_v2_mobile.py` line 1566 (`ver == "2.4.0"`) and its docstring line 2 (comment), `scripts/run-tests.sh` lines 37 and 40 (comments only, may say 2.5.0), `README.md` line 5 ("Current version: **2.4.0**") and lines 49 and 128 (cache sentences), `docs/DEPLOY.md` lines 321 and 322 and the matching entries 238 and 239 of `tests/deploy/fixtures/deploy_allowed_lines.txt` (2.2 below). Places that name `2.4.0` or `sensorlens-v2-5` and STAY as history: `CHANGELOG.md` line 11 (`## [2.4.0] - 2026-12-15`, the new `## [2.5.0]` goes above it), `docs/DEPLOY.md` lines 249 and 251 (rollback note "Rolling the page back from 2.4.0 to 2.3.0") and allowlist entries 186 and 188, `src/README.md` lines 4 and 24 and the `src/v2/build_v2.py` docstring line 2 (not touched, see below), `docs/COOKIE-AUDIT.md` line 64 (the list of older caches ends with `sensorlens-v2-5-*` in 2.4.0 and gets `sensorlens-v2-6-*` in 2.5.0 appended), and everything under `docs/plans/` (WMSE-26 brief, plan and plan review reports: `docs/plans/wmse26-brief.md`, `wmse26-plan.md`, `wmse26-planreview-r1.md`, `wmse26-planreview-r2.md` and the other review reports). The version agreement itself is dynamic: `tests/v2/test_v2_logic.py` lines 274 to 289 require `APP_VERSION` in `logic.js`, `sw.js`, the first numeric CHANGELOG heading and the README line to be equal, and `tests/v2/test_v2_mobile.py` line 1551 reads `ver` from `logic.js`.
  The grep gate (R2-4, R9-4, R10-1): `grep -rn 'sensorlens-v2-5' tests scripts site docs README.md`. After the edits it may match ONLY: (1) in `tests/v9j/test_v9j_pwa.py` the seed lines (`caches.open('sensorlens-v2-5-core')` and its runtime twin) and the deletion assertions (`"sensorlens-v2-5-core" not in keys` and its runtime twin); (2) `docs/DEPLOY.md` the section 4.3 line that starts "The service worker cache for 2.5.0 is `sensorlens-v2-6`." and only then names `sensorlens-v2-5` after the words "Older releases used"; (3) `tests/deploy/fixtures/deploy_allowed_lines.txt` the one entry that pins that same 4.3 line (Appendix B); (4) `docs/COOKIE-AUDIT.md` line 64, the line that starts "`sw.js` keeps a versioned cache" and lists `sensorlens-v2-5-*` in 2.4.0 before the appended `sensorlens-v2-6-*` in 2.5.0; (5) every file under `docs/plans/`, which is history and is not edited (`docs/plans/wmse26-*.md`, and the WMSE-25 files that the first commit adds there); (6) comments marked historical. `README.md` lines 49 and 128 are edited to "In 2.5.0 the cache name is `sensorlens-v2-6`", so nothing of `sensorlens-v2-5` stays there. The gate is implemented in `test_android_static` as an allowlist of `(file, regular expression)` pairs (R4-14), with `docs/plans/` allowed by path prefix. Any other line in `tests`, `scripts`, `site`, `docs` or `README.md` that contains the literal fails the gate. A second grep, `grep -rn '"2\.4\.0"' tests scripts site src`, may match nothing after the edits except history outside those quoted forms; `tests/v2/test_v2_mobile.py` line 1566 must read `ver == "2.5.0"`. `docs/COOKIE-AUDIT.md` line 56 also describes `sensorlens.v2.bodies` (see 3.1) and is not changed.
- `docs/play-store-twa.md` (existing): replace the Bubblewrap checklist with a short historical note and a pointer to `docs/play-android-app.md` (new).
- `docs/DEPLOY.md` (existing; ALREADY REWRITTEN by WMSE-26, on main f85e88c, v11): the rewrite that v1 to v10 of this plan described (shared rsync block with the nine excludes between `<!-- deploy-site-begin -->` and `<!-- deploy-site-end -->`, first-setup seed block, absolute docroot paths, manual well-known file, recovery by the two `systemctl start` lines, historical 0.10 and 0.11 note) is IN MAIN NOW and is not redone. The facts behind it are unchanged: the live docroot's `lenses.json` is refreshed by `sensorlens_web_server.py` (freshness is the file mtime, 36 hours, `ONVISIT_AGE`), `fotocamere.json` and `cam-img/` by the camera updater, and the repo copies are old. WMSE-25 makes only these edits to the file, each with the matching allowlist edit in the same commit (the guard pins every line, so any text change is an allowlist change): (1) section 4.3, the cache sentence: "The service worker cache for 2.4.0 is `sensorlens-v2-5`. Older releases used `sensorlens-v2-4` (2.3.0), ..." becomes "The service worker cache for 2.5.0 is `sensorlens-v2-6`. Older releases used `sensorlens-v2-5` (2.4.0), `sensorlens-v2-4` (2.3.0), ...", and the next line "No unit, updater, or `daemon-reload` change is required for 2.4.0." becomes "... for 2.5.0."; (2) R9-2: in the historical note, "to get them at once, use the two service lines of section 2.1" becomes "to get them, subject to the age rules in section 2.1, use the two service lines of section 2.1"; (3) R9-3: in section 2.1 the recovery paragraph gains "If the shared lock is held by the lens refresh, the camera service waits for it up to 45 minutes and then gives up." after "it keeps the old file when it fails.", and "if the shared lock is held it exits 0 at once without scraping" after "for a file that looks fresh it does nothing and exits 0" (the camera updater waits up to `LOCK_WAIT` = 45 minutes, `sensorlens_cameras_update.py` line 58; the lens `--once` returns `updating` at once when the lock is busy, `sensorlens_web_server.py` lines 507 to 511, and exits 0 unless the state is `error`). Nothing else in the file changes: the rollback blocks of sections 3 and 4.4 restore `sw.js`, then the manifest, then `index.html` (WMSE-26 order, checked by the guard's order check), section 4.1 stays as WMSE-26 wrote it (manual edit, no command that writes the live file, no JSON block), and the section 3 note about the body lists key `sensorlens.v2.bodies` stays. The section 4.1 text of main does not show the JSON content; WMSE-25 adds nothing there and `docs/play-android-app.md` describes the two Play fingerprints in prose. Appendix A is the resulting file, and Appendix B the resulting allowlist. `scripts/check-live-catalogue.py` and the deploy guard already exist in main (see 7.1).
- NOT touched: `site/.well-known/assetlinks.json` (main holds the placeholder, the live file holds the real fingerprints), `site/manifest.webmanifest`, `deploy/nginx/*`, `src/v9e/script_v8.js`, `src/README.md` and the `src/v2/build_v2.py` docstring (they say 2.4.0 on f85e88c and no test reads them; left as history). PR #17 (the Bubblewrap packaging) is not carried; the baseline is main f85e88c.

Why the classic engine is not touched: the page already paints an embedded lens list first and then, in the classic engine only, fetches `lenses.json` (`site/index.html` line about 3385, relative URL, cache no-cache, reads `ETag` and `X-Lenses-State`, applies the body only when `r.ok`), `update-status.json` (line about 4481) and `fotocamere.json` (line about 4892, also only when `r.ok`), and falls back silently when those fail. The shell serves the same relative URLs, so the same-origin CSP stays as it is;

### 2.3 New Android project (all new)

~~~
android/settings.gradle.kts
android/build.gradle.kts
android/gradle.properties
android/gradle/libs.versions.toml        versions pinned by the executor to the latest stable supporting compileSdk 36, listed in the PR
android/gradle/wrapper/gradle-wrapper.properties   distributionUrl and distributionSha256Sum
android/gradle/wrapper/gradle-wrapper.jar          validated in CI
android/gradle/verification-metadata.xml  SHA-256 of every dependency and plugin
android/gradlew, android/gradlew.bat
android/app/build.gradle.kts     applicationId it.sensorlens.app, versionCode 2, versionName "2.5.0", minSdk 24, targetSdk 36, compileSdk 36;
                                 release: minify and shrinkResources on, NO signingConfig
android/app/proguard-rules.pro
android/app/lint.xml             security checks are errors
android/app/src/main/AndroidManifest.xml
android/app/src/main/java/it/sensorlens/app/
    MainActivity.kt        activity, WebView setup, back, insets, file chooser, shortcut intents, theme
    SiteConfig.kt          the two origins, allowed tabs, size limits, user agent
    SitePolicy.kt          PURE logic: path allowlist, mime table, navigation decision, tab validation
    SitePathHandler.kt     WebViewAssetLoader PathHandler: bundled assets, catalogue routes, security headers
    CatalogueStore.kt      network first, disk cache, validation, LRU, snapshot fallback
    HttpFetcher.kt         HttpsURLConnection wrapper, no redirects, timeouts, size cap
    ShellBridge.kt         WebMessageListener, request handling, save, share
    ShareResultReceiver.kt non-exported BroadcastReceiver that reports which share target the user picked (3.7)
    BridgeValidator.kt     PURE logic: message schema, mime and name allowlist, size caps
    WebViewGate.kt         WebView and feature check, "update WebView" screen
    (build types: debug, release, releaseSmoke: section 6)
android/app/src/main/assets/shell/bridge-shim.js     the only script the shell injects
android/app/src/main/res/xml/network_security_config.xml   cleartext off, system trust anchors only
android/app/src/main/res/xml/data_extraction_rules.xml     exclude everything (Android 12 and up)
android/app/src/main/res/xml/backup_rules.xml              exclude everything (Android 11 and lower)
android/app/src/main/res/xml/shortcuts.xml                 four shortcuts, short label Calcola, Esplora, Corredo, Guida (the page's own tab labels)
android/app/src/main/res/xml/file_paths.xml                cache/shared/ only
android/app/src/main/res/values/{strings,colors,themes}.xml   Italian strings, colours from site/manifest.webmanifest (#4F3AD6, #0B1226)
android/app/src/main/res/mipmap-*/ic_launcher*.png, mipmap-anydpi-v26/ic_launcher.xml   generated from site/icon-maskable-512.png
android/tools/make_launcher_icons.py     Pillow; outputs are committed so Gradle never needs Pillow
android/app/src/test/java/it/sensorlens/app/*Test.kt        JVM unit tests
android/app/src/androidTest/java/it/sensorlens/app/smoke/*Test.kt  black-box smoke tests (package `it.sensorlens.app.smoke`, no import of app classes, no catalogue server; R5-6)
android/app/src/androidTest/java/it/sensorlens/app/full/*Test.kt   full emulator tests (catalogue server, test CA, share, shortcuts)
android/app/src/debug/res/xml/network_security_config.xml   debug only: debug-overrides trust anchor = the generated test CA (res/raw, copied in at build time when TEST_CA_PEM is set)
scripts/build-android-assets.py          bundle builder and checker (section 3.2)
tests/android/test_android_static.py     manifest and resource rules, version equality, no signing config
tests/android/test_android_assets.py     bundle content and size budget
tests/deploy/test_deploy_safety.py       EXISTING (WMSE-26, tests/deploy/): the two deploy blocks against sentinel files, live catalogue compare; WMSE-25 only ADDS the R8-6 assertions (7.1 (b))
scripts/check-live-catalogue.py          EXISTING (WMSE-26): snapshot and compare of the live stamps and counts, fields listed in 7.1 (R4-6, R3-10)
tests/android/test_android_web.py        Playwright: the page under the shell's conditions
tests/android/catalogue_test_server.py   test origin for the emulator: ETag, 304, X-Lenses-State, redirect, 429, wrong shape, truncated; serves site/
tests/android/make_test_certs.sh         test CA and leaf certificate (SAN DNS:localhost and IP:127.0.0.1), generated at test time, never committed
docs/play-android-app.md                 build, sign, upload, proof (David's runbook)
docs/plans/android-app/{brief.md,plan.md,plan-review-r<n>.md}   committed with the executor's first commit, same convention as PR #17
~~~

Library policy: androidx.core, androidx.activity, androidx.webkit (WebViewAssetLoader, WebMessageListener, document start script) and the Kotlin stdlib. No OkHttp, Retrofit, Glide, Firebase, Play Services, analytics or ads SDK. A test fails if the merged manifest or the dependency graph contains one.

## 3. Shell design

### 3.1 The permanent origin

Page origin: `https://appassets.androidplatform.net` (the WebViewAssetLoader default domain). It is a secure context, so localStorage keys `sensorlens.v2` (the kit), `sensorlens.v2.extra` and `sensorlens.v2.bodies` (the body lists of 2.4.0: owned and wishlist body ids only, written only when a list is not empty), IndexedDB `sensorlens-v2` and `navigator.clipboard` behave as on the website. WMSE-25 adds no storage key and does not change the format of these. It is a constant in `SiteConfig.kt` and a unit test pins its literal value. Changing it later empties every user's kit, so a comment and the test say never to change it. No `file://` anywhere. Start URL: `https://appassets.androidplatform.net/index.html?mobile=1`. `?mobile=1` makes the page switch to the phone UI at every screen size, tablets included (boot script at the top of `site/index.html`). The page keeps that query string because its `history.pushState(snap(), "")` and `history.replaceState(snap(), "")` calls (`push()` at `src/v2/app.js` line 455, `replaceNav()` at line 458) have TWO arguments: the second is the unused title, no URL is passed, so the address is not changed and `?mobile=1` stays (R4-11). A third argument, even `""`, would drop it, so the executor keeps those calls as they are and a page test asserts `location.search` after a tab change and after Back.

### 3.2 Bundled files (single source: site/)

`scripts/build-android-assets.py` copies an allowlist from `site/` into `android/app/build/generated/site-assets/site/` (never committed) and writes `site-manifest.json` (path, size, sha256, source git commit from `GITHUB_SHA` or `git rev-parse`). A Gradle task runs it before `mergeReleaseAssets`. `--check` fails when the bundle differs from `site/`, contains a file outside the allowlist, or misses a file the page references.
- Allowlist (mirrors the nginx locations in `deploy/nginx/sensorlens`, limited to what the page really requests): `index.html`, `privacy-cookie.html`, `favicon.ico`, `icon-192.png`, `icon-512.png`, `icon-maskable-192.png`, `icon-maskable-512.png`, `img/opticallimits-logo.png`, `hero/*.webp` and `hero/*.avif` (not `og-1200x630.jpg`), `lens-img/*`, `cam-img/*`, and `lenses.json`, `fotocamere.json`, `update-status.json` (these three as first-run snapshots, see 3.4).
- Excluded on purpose: `sw.js`, `manifest.webmanifest`, `sitemap.xml`, `robots.txt`, `screenshots/`, `.well-known/`, and `resolving-power.json` and `hero/credits.json`. Verified on main: `site/index.html` has no reference to either (the resolving power table is baked into the page as `window.visRPData`), so serving them would only add a fetch nothing issues. The reference test below adds a file to the allowlist if the page ever references it.
- Size budget: about 8.4 MB of site files today (hero 3.7 MB, cam-img 2.0 MB, index.html 1.9 MB, JSON about 0.5 MB). The test fails above 15 MB bundled or an AAB above 20 MB.
- Reference test (R2-5), two parts. (a) Static, over `site/index.html`: it inspects only references the page can LOAD: `<img src>`, `<source srcset>`, `<script src>`, `<link rel="stylesheet|preload|icon" href>`, CSS `url(...)`, and string literals of the form `(hero|lens-img|cam-img|img)/<file>` that are not preceded by `https://<host>/`. Each must be bundled, or match a catalogue route (3.4), or be a `data:` URI. Ignored by rule, listed in the test so the exception is visible: `<link rel="canonical">` (line 57), `rel="alternate"`, the `og:*` and `twitter:*` meta tags (lines 64 and 74 point to `hero/og-1200x630.jpg` at the public host, metadata, never fetched by the page), `<link rel="manifest">` (line 76, excluded on purpose, the shell answers 404 and the CSP `manifest-src` is not used by the app), the `data:` icon links (lines 79 and 80) and anchors (`<a href>` to https hosts, which open in the browser). The `<link rel="icon" href="favicon.ico">` (line 77) is bundled. (b) Dynamic, in `test_android_web`: Playwright walks the four tabs, a search, a camera sheet, the guide and the privacy page and records every request the page makes; each must be answered 200 by the shell handler, with one named exception (`manifest.webmanifest` 404, and `sw.js` 404). A request nobody expected fails the test.
- The bundled JSON snapshots come from the repo copy, older than the live catalogue (repo 2026-11-10, live 2026-12-14). They matter only on a first launch with no cache and no network. Note that the page's own embedded list is the same age, so the snapshot adds nothing the page does not already show; it exists so that route handling never fails. An optional CI input that refreshes the snapshots from the live server before bundling is not part of this PR.

### 3.3 Request routing in SitePathHandler

Only GET on the permanent origin is served, only paths in the table, query strings ignored for routing. Handler order (single, authoritative, matches the picture in section 1): first the catalogue routes through `CatalogueStore`, then the bundled-only routes, then the default deny. Every other request is answered locally and never reaches the network.

| Path pattern | Source order | `Cache-Control` given to WebView |
|---|---|---|
| `/` and `/index.html` | bundled | no-cache |
| `/privacy-cookie.html` | bundled | no-cache |
| `/lenses.json`, `/fotocamere.json`, `/update-status.json` | CatalogueStore: network (pinned origin), then disk cache, then bundled snapshot | no-cache |
| `/lens-img/<id>.(webp|avif|png|jpg|jpeg)` and `/cam-img/<id>.webp`, id = [A-Za-z0-9_-]{1,64} | CatalogueStore images: fresh disk cache, then network (pinned origin), then stale disk cache, then bundled copy, else 404 (3.4) | none (the store is the cache) |
| `/hero/*.webp`, `/hero/*.avif`, `/img/opticallimits-logo.png`, icons, `/favicon.ico` | bundled only | none |
| `/sw.js`, `/manifest.webmanifest`, `/resolving-power.json`, `/hero/credits.json`, `/.well-known/*`, everything else | 404 | none |

HTTP status codes are real. The three-argument `WebResourceResponse` constructor means 200, so every response is built with the six-argument constructor (`mimeType, encoding, statusCode, reasonPhrase, responseHeaders, data`, API 21) or `setStatusCodeAndReasonPhrase` (API 21, below minSdk 24). Denied and missing paths return 404, other-host sub-requests 403, non-GET 405, each with a short `text/plain` body ("not found", "forbidden", "method not allowed") that no page parser would take for a catalogue. `test_android_web` and the emulator test fetch a blocked path and assert `status` and `ok === false` (the page treats only `ok` as success).

Path hygiene: reject (404) any path with `..`, a backslash, a percent-encoded dot or slash, a double slash, a NUL, or a length above 120. Mime types come from a fixed table, never from file contents or from the server.

Response headers (authoritative; the literal below is what ships, it is NOT the nginx set): every HTML, JSON and error response carries `Content-Security-Policy: default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; font-src 'self'; worker-src 'none'; manifest-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy` as in `deploy/nginx/snippets/sensorlens-security-headers.conf`, `Cross-Origin-Resource-Policy: same-origin`. It differs from the nginx snippet on purpose in four places: `form-action 'none'` (nginx: `'self'`), `worker-src 'none'` and `manifest-src 'none'` (nginx: `'self'`), `Referrer-Policy: no-referrer` (nginx: `strict-origin-when-cross-origin`); `upgrade-insecure-requests` is omitted. The page's own meta CSP (`site/index.html` line 9) has `worker-src 'self'` and `manifest-src 'self'`; both policies apply and the browser enforces the intersection, so the header must be on the HTML response: a test asserts the `index.html` response has the header and that `new Worker()` and `navigator.serviceWorker.register` are refused by it. The page's search form is submitted by script (`src/v2/app.js` submit handler calls `preventDefault`), so `form-action 'none'` does not affect it; the web test searches through it.

### 3.4 Catalogue store (D6)

- Fetch only from `https://www.sensorlens.it` (`SiteConfig.CATALOGUE_ORIGIN`, one constant, https only; a unit test pins it; David confirmed the origin on 2026-12-15 at 13:55, answer 2 "sì", and changing it later needs a new app version; R6-8). Request headers: `Accept`, `If-None-Match` (from the stored ETag), fixed `User-Agent: SensorLensApp/2.5.0`. No cookies, no Referer, no device model, no identifier.
- `HttpsURLConnection` with `instanceFollowRedirects = false`: any 3xx is a failure (an open redirect cannot move the app to another host). Connect timeout 4 s, read timeout 10 s. A 429 or 5xx sets a negative cache of 10 minutes for that path (R2-8): during the negative cache the store makes no network request for that path, and every request for it is answered by the fallback chain (fresh or stale disk entry, then the bundled copy, then 404), never with the 429 or 5xx itself, so a rate-limited launch still shows every bundled camera photo. The nginx limit is 15 requests per second with burst 50 and 20 connections per IP (`deploy/nginx/conf.d/sensorlens-limits.conf`), so the store runs at most 6 requests in parallel and coalesces concurrent requests for the same path.
- **JSON routes, who reads them.** Verified on main (R2-1): the phone UI (`src/v2/app.js`, shown whenever `sl2` is on) reads ONLY the lists embedded in the page (`#lensdb` and `#camdb`, `boot()` at line 4521 on main f85e88c) and has no `fetch` at all. The hidden classic engine in `site/index.html` does fetch `lenses.json` (`liveFetch`, lines 3385 to 3388), `fotocamere.json` (`camLive`, line 4893) and `update-status.json`, but its results do not reach the phone UI. So this store serving the JSON is not enough, on its own, to make the phone UI show the server catalogue: section 3.4a closes that gap (the phone UI now observes the responses of the classic engine's own requests, 3.4a). The classic engine and the phone UI both get the same rules below. The classic engine applies a body only when `r.ok` (lines above), and the origin answers `304` with an empty body when the ETag matches (`tools/updater/sensorlens_web_server.py` `lenses()`, lines 619 to 625). The store therefore NEVER hands a `304` to the page. When the origin answers `304` it serves the stored body with status 200 and the stored content type, takes `ETag`, `X-Lenses-State`, `X-Lenses-Updated-At` and `X-Lenses-TTL` from the `304` response (they are the fresher state) and rewrites the stored metadata. A `200` with the same ETag is handled the same way. The page's `liveTag` starts null on every launch, so the first poll always applies the body. `X-Lenses-State: updating` is passed through so the classic page's own polling (6 s, 12 s, up to 20 times) keeps working. Tests: JVM test with a fake fetcher returning 304 asserts status 200, body equal to the stored body, headers copied from the 304; emulator test (section 7.3) asserts the same through the real WebView.
- **Validation before anything is stored or returned from the network**, using the page's own acceptance rules so a response the shell accepts is one the page accepts: `lenses.json` an object with a `lenses` array of at least 100 entries (page rule, line 3394); `fotocamere.json` an object with a `cameras` array of at least 20 entries (page rule, line 4895); `update-status.json` an object. A response that fails is treated like a network failure (the older cache or the snapshot is served), so a bad or short response never replaces a good cache. The page's stamp rule is part of the page's rules (R4-4): for `lenses.json` and `fotocamere.json`, when a cached body exists whose top-level `updated_at` parses and the new body's `updated_at` also parses and is EARLIER (java.time: an ISO date with offset, or a date-only stamp meaning UTC midnight, the same reading as `Date.parse`), the new body is rejected like a failed response, does not replace the cache and the cached body is served; an equal or later stamp is accepted, and a stamp that does not parse on either side is accepted (the page's rule rejects only when both parse). Otherwise a valid but older file would overwrite the newer cache and the page would apply it at the next launch against the embedded November list.
- **Images.** The file names are NOT content hashes: `img_key` in `tools/updater/sensorlens_web_server.py` (lines 167 to 168) is the first 16 hex digits of the sha256 of the SOURCE URL, so a replaced photo at the same URL keeps its path, and the camera updater uses the same function. Order: (1) disk cache entry younger than 30 days; (2) network request to the pinned origin (conditional with `If-None-Match` when an older entry exists; a `304` refreshes the entry and serves it with status 200); (3) stale disk entry; (4) the bundled copy; (5) 404. So on an online launch every image path that is not yet in the disk cache is requested from `https://www.sensorlens.it`, including the 312 camera and 18 lens paths that also exist in the package (about 2 MB the first time, at most 6 in parallel); the bundled copies serve only when the cache is empty and the network fails. The photos stay server-sourced, as D6 requires.
- **Integrity checks and byte counts.** All caps count DECODED bytes: `HttpsURLConnection` transparently gunzips, so the store counts the bytes it reads from the decoded stream and aborts at the cap (JSON 8 MB, image 1 MB), and also rejects early when a `Content-Length` header already exceeds the cap. A truncated image is: a body shorter than the `Content-Length` the server sent (when there is no `Content-Encoding`), a WebP whose RIFF size field plus 8 differs from the byte count, a PNG without a trailing IEND chunk, a JPEG not ending in FFD9, or an AVIF whose first box (ftyp) size exceeds the body. The start of the file must also be a known signature (RIFF/WEBP, ftyp, PNG, JPEG). A truncated or oversized body is a network failure and never overwrites a cached file.
- Cache: `noBackupFilesDir/catalogue/` (never in backup). Atomic writes (temp file then rename). ETag, content type and fetched-at time stored next to each file. The image cache is an LRU capped at 40 MB, evicted on write. The cache key is the validated path only.
- Response to the page carries `X-SensorLens-Source: network|cache|bundled` for tests. The bundled snapshot response carries an ETag made from its sha256.
- Images for the phone UI: lens rows in the phone UI draw SVG silhouettes (`lensThumb`, `src/v2/app.js` line 619), so no lens photo is requested by the phone UI; the only server images it requests are camera photos (`cam.img`, relative `cam-img/<hash>.webp`). The `lens-img` route stays for the hidden classic engine and for a catalogue that adds lens photos later.
- Offline: a network failure is quick (airplane mode fails in milliseconds; otherwise at most 4 s connect time, and the page has already painted its embedded list, so the screen never waits). Missing images return 404 (the page already copes with a missing photo; asserted in the emulator test).
- Not done on purpose: certificate pinning (Let's Encrypt rotation would brick the app until an update) and any background sync worker (fetches happen only while the page is open).

### 3.4a Catalogue delivery to the phone UI (R2-1, DECIDED by David on 2026-12-15 at 13:52: variant A)

**The gap that this closes.** D6 says the catalogue lives on the server so the app never shows stale data. On main the phone UI shows only the list baked into the page (lenses 2026-11-10, 1823 entries; cameras 2026-11-18, 312 entries), while the server has newer data (lenses 2026-12-14 with 1832 entries; cameras 2026-12-15 with 313). Today the website's phone UI is equally stale: only the hidden classic engine refreshes. Verified: the embedded blocks and the live JSON files have the same structure (same top-level keys apart from an extra `generator` key in `lenses.json`, same camera item keys; live lens items may carry an extra `img` field). The phone UI draws SVG silhouettes for lenses (no lens photo), and shows camera photos.

**Decision.** David chose that the page itself gets (v9: through the classic engine's own requests, observed by the phone UI, section 3.4a) `lenses.json` and `fotocamere.json` from its own origin at startup, with the embedded copy as the first paint and the fallback, and re-renders. This makes the website's phone UI live too. Website deploy happens only after David's merge OK (section 10, step 11). Rejected alternatives (shell injecting data blocks into the page text; shell refreshing the whole page from the server) are not part of this plan.

- What changes: `src/v2/app.js` only in the data-loading code. (1) Two functions, `ingestLenses(db)` and `ingestCameras(db)` (R4-3; one per file so each file is judged alone, R3-6), are PURE rebuilds (R3-3): `ingestLenses` builds NEW `lenses` and `lensByU`, `ingestCameras` builds NEW `cameras` and `camById`, from the parsed data using the same filters as today's `boot()` (lines 4529 to 4535: a camera is kept only when `st === "ok"`, `sw` and `sh` are set and `id` and `n` are strings; `camById` only for ids matching `^[a-z0-9-]{1,60}$`; `lensByU` only for string `u` other than `__proto__`) and then REPLACES its own module variables in one step. `lensByU` and `camById` stay `Object.create(null)` as today (lines 65 and 66; R4-12): the new objects are created the same way, never as `{}`, so a key such as `constructor` is a plain key and `ownGet` and the bracket read in `currentLens()` (line 659) keep working, and `__proto__` is still rejected. Each function also records what it applied in a module variable `catMeta` (R4-3): `catMeta.lens = { upd, n }` with `upd` the file's top-level `updated_at` string (empty when missing) and `n` the length of its `lenses` array BEFORE filtering, and `catMeta.cam = { upd, n }` the same for `cameras`. `boot()` calls both functions with the embedded `#lensdb` and `#camdb`, so `catMeta` starts with the wrapper stamps (`site/index.html` lines 2876 and 4609: `2026-11-10` and `2026-11-18T17:37:45+01:00`), and every later successful apply replaces the matching entry, so the stamp and the count that the next fetch is compared with move forward with the list. The skip and `Date.parse` rules below compare against `catMeta` and never against a literal in the page; an empty stamp gives `NaN` and, as in the classic rule, an older-stamp rejection needs both stamps to parse. The existing `lensByU` and `camById` (declared at lines 65 and 66 and never cleared today) are never written into by a second call, so an id missing from the new list is really gone from the maps, from search (`homeHits` walks `lenses`, line 870), from `resolve` (line 322), `detailSheet` (line 1972) and `currentLens` (line 659). `boot()` calls `ingestLenses()` and `ingestCameras()` with the embedded data first. (2) The phone UI makes NO request of its own and has no polling loop (R7-4, R7-5, R7-8; this replaces the `liveCatalogue()` fetcher of v7 and the phone UI polling of v8, which both contradicted the classic engine that runs in the same page). ONE engine fetches and polls: the classic engine. It stays untouched, because `src/v2/build_v2.py` asserts `engine(out) == before` (a classic hook or a classic skip would fail that assertion and the v9l and v9o chain tests). Facts at `ddb62d3`: `liveStart()` (`site/index.html` line 3401) is called at line 3802 with no `sl2` check; `liveFetch()` (lines 3408 to 3417) sends the FIRST `lenses.json` request at once, without waiting for visibility, and polls while `X-Lenses-State` is `updating` (`livePolls++ < 20`, `Math.min(60000, 6000 * livePolls)` ms) through `liveLater` (line 3407), which waits for `visibilitychange` when `document.hidden`; `camLive()` (line 4915) sends one `fotocamere.json` request, started at line 4946 through `requestIdleCallback`, with no polling. The classic page exposes no lens hook and no event (only `window.visCam`, line 4947, and `visRPData`, `visGENRES`). So the phone UI OBSERVES those responses. The `BOOT` script of `build_v2.py` (editable, the only code that runs before the classic engine, in the branch that adds class `sl2`, `site/index.html` line 31) wraps `window.fetch` once. For a same-origin response whose URL path ends in `/lenses.json` or `/fotocamere.json`, that is `ok`, and whose `ETag` differs from the last one seen for that file, the wrapper reads a CLONE of the response, parses the JSON and hands `{ file, body }` to the phone UI through a queue, `window.__sl2cat = { q: [], on: null }`: the wrapper pushes to `q` and calls `on` when it is set; `app.js` sets `on` and drains `q` once, right after `boot()` has ingested the embedded lists and the first render. The wrapper returns the original response to the classic engine unchanged, wraps everything in `try/catch`, never throws, never calls `fetch` itself, and is not installed outside the `sl2` branch; a test asserts the classic engine still gets byte-identical bodies and headers. The wrapper text must not contain `</script>`, `</style>` or `<!--sl2-` (`build_v2.py` refuses them) nor the literals the existing tests forbid (R5-10). A static test asserts that `src/v2/app.js` contains no `fetch(` and no `XMLHttpRequest`. Each file has its own accept rule (R3-6), so a good camera file is applied even when the lens file is bad and the reverse. Lens file: `r.ok`, valid JSON, `Array.isArray(d.lenses)` and at least 100 entries; skipped when `updated_at` string AND entry count both equal `catMeta.lens` (`upd` and `n`); rejected as older when `Date.parse` of both stamps is a number and the new one is smaller (the classic `liveApply` rule, `site/index.html` lines 3419 to 3423). Camera file: `r.ok`, valid JSON, `Array.isArray(d.cameras)` and at least 20 entries; skipped when the `updated_at` string equals `catMeta.cam.upd` (classic `camLive` skips on the stamp alone, lines 4918 to 4924); rejected as older by the same `Date.parse` test. Stamps are compared with `Date.parse`, never as strings: the embedded lens stamp is the date `2026-11-10` while the updater writes `isoformat(timespec="seconds")` (`tools/updater/sensorlens_web_server.py` lines 409 to 410) and the embedded camera stamp is `2026-11-18T17:37:45+01:00`, so a string compare would call an early same-day stamp newer than a date-only embed and `Date.parse` would not. The embedded copy stays as the first paint and the fallback. Applying after the fetch (R5-2, R5-4): each valid file goes into its OWN pending slot, `pendingLens` or `pendingCam`, and the observer callback then calls `applyPending()` at once. If `catalogueIdle()` is true it applies every filled slot with its own ingest function, sets `S.holdScroll = true` and calls `render()` ONCE; if it is false the slots stay filled and `render()`'s tail applies them at the first render that finds the UI idle. So the startup path (first paint, then the classic engine's response) shows the new lists with no user action, a response that arrives after the user typed in the search box or changed tab (both are idle) is applied at once, and a response that arrives while a sheet or the manual ring is open waits for the close. Two good files waiting together are both applied by that one idle render. A slot is overwritten by a newer valid response of the same file and cleared only when applied, so neither file is dropped until the next cold start. Polling (R6-4, R7-4, R7-5, R7-8): the classic `liveFetch` reads `X-Lenses-State`; the server returns the PREVIOUS body with `updating` while the file is older than 36 hours (`ONVISIT_AGE`) and a refresh runs, and the classic engine then polls, so every newer body reaches the observer through the same wrapper, the same accept rules, the same pending slot and the same idle apply as the first one; polling stops where the classic engine stops it (`fresh`, `error`, a missing state, or the 20th poll); an older or equal body changes nothing. EXACT COUNTS for a server that answers `updating` forever, over the whole session: `lenses.json` 21 requests (the first plus 20 polls, all from the classic engine), `fotocamere.json` 1 request, requests from phone UI code 0. These are the classic engine's own requests with NO service worker active (R8-3): on the website the page registers `sw.js` on load (`site/index.html` lines 6041) and the worker's install precaches `lenses.json`, `fotocamere.json` and `update-status.json` with `cache: "reload"` (`site/sw.js` lines 16 to 40), so with the worker active the origin also sees one extra `lenses.json` and one extra `fotocamere.json` request that are neither `liveFetch` nor `camLive` requests (22 and 2 in total); the app has no worker (`/sw.js` is 404), so in the app the counts are exactly 21 and 1. Timing (R8-5): the 20 poll gaps are 6, 12, ..., 54 s (nine gaps, 270 s) and then eleven gaps of 60 s (660 s), about 930 s from the first response to the 21st request. Hidden page: the rule covers only the polls scheduled through `liveLater` (requests 2 to 21), which wait for one `visibilitychange`; the FIRST `lenses.json` request and the `fotocamere.json` request are sent regardless of visibility (R7-8). In the app the page sends the same 22 requests as relative URLs to its own origin, `https://appassets.androidplatform.net`; the shell intercepts them there and hands the catalogue paths to `CatalogueStore`, which is the only part that calls `https://www.sensorlens.it` and is the single source and serves the body and the `X-Lenses-*` headers (a `304` as 200 with the 304's headers); with one request per file at a time there is nothing to coalesce and the plan relies on no coalescing for this path. Why this and not the alternatives: a phone UI fetcher would double the requests (R7-5) and still need its own polling; a classic hook or a classic skip cannot be built under `engine(out) == before`; rewriting A6 to require a relaunch would regress the COMMON stale case (the first visit after more than 36 hours is exactly when the server is `updating`). A server change that never reports `updating` is picked up at the next launch, like on the website, and A6 says so.
- Applying a refresh (R3-2, R3-11: ONE behaviour, no alternative): a valid new list is applied at once when the phone UI is idle and otherwise held in its pending slot until the first idle render (R5-2, R5-4). `catalogueIdle()` reads what is ON SCREEN now (R4-1, checked against `src/v2/app.js`). `S.detailU` (set at lines 3690, 3701 and 3899), `S.olU` (line 3708) and `S.exifDraft` (line 4202) are never cleared when their sheet closes, because `closeSheet()` (line 3441) goes through `history.back()` and the `popstate` handler (lines 4604 to 4633) resets only `S.tab`, `S.step`, `S.sheet`, `S.sub`, `S.guide` and `S.quiz`. Those three fields are read only while the sheet that owns them is shown (`detailSheet` line 1972, the OpticalLimits sheet `olSheet()` from line 2053, `matchSheet` line 2503), so they are NOT part of the predicate; a predicate on them would stay false for the rest of the session after the first lens sheet. `catalogueIdle()` is true exactly when all of these hold: `!S.sheet`, `!S.quiz`, `!S.success`, `!S.recap`, `!S.shareText`, `!S.holdAsk`, `!S.handOpen`, `handDrag === null`, `S.sub !== "match"` (the EXIF match screen, which reads `S.exifDraft`), neither `#sl2-hand-f` nor `#sl2-hand-a` focused (`document.activeElement`) and `!(S.tab === "calcola" && S.step >= 2)`. The three hand ring terms are R5-3: the manual ring panel ("Imposta a mano", `S.handOpen` in the `S` object, line 80, set at lines 1076 and 1090, `handPanel()` from line 1108) is on screen on Calcola step 1, `handDrag` (line 906, set at line 1234) is a module variable outside `S`, and the two inputs reach `S` only when `parseHandField` accepts the value (`onInput`, from line 4152), while a `render()` rebuilds the rings from `S.handF` and `S.handA` and would drop a gesture or a half typed value; so the apply waits while any of them is true. The executor also greps every `<input`, `<textarea` and `<select` the page renders and the test lists each one as covered by the predicate or restored by `render()` (the search box is the restored one). The Corredo screens `owned`, `wish`, `analisi` and `bagok` and an open guide article are NOT flows: they keep only ids and re-resolve at every render (a removed `S.simLens` is already guarded at line 2300). The executor reads the `S` object at lines 71 to 83 again and adds any other field that marks an open overlay or an input in progress; the test drives each screen to enumerate them. "Flow" therefore means: a sheet of any kind including the backup sheet, a lens detail, the OpticalLimits view, the Calcola steps 2 and 3, the quiz, the success overlay, the recap, the EXIF match, the hold prompt and the share sheet. Typing in the Calcola or Esplora search box is NOT a flow: the apply re-renders with the existing focus and caret restore. An open detail sheet is NEVER closed or re-resolved by a refresh; it keeps showing the lens it shows now, and the pending list is applied after the sheet closes (the close runs `history.back()`, then `popstate`, then `render()`), i.e. from `render()`'s tail, which checks `(pendingLens || pendingCam) && catalogueIdle()` (guarded against recursion). The apply sets `S.holdScroll = true` before its `render()` so `render()` restores `.sl2-scroll` (lines 2789 to 2843; without the flag a plain render resets the scroll). The apply never calls `adoptKit` and never writes the kit: kit entries, the active body and a stored calculation whose id is missing from the new list stay in storage untouched and are simply not shown (`ownedLenses()` drops what `resolve()` cannot find; if the active body or `S.calc.lensU` is gone the in-memory value falls back to "none" exactly as `adoptKit` does at boot, without saving). Line numbers of this paragraph are those of main f85e88c (v11). The refresh also never reads or writes the body lists key `sensorlens.v2.bodies` (2.4.0): body lists hold ids, and a body list is shown again by id at the next render exactly like the kit; the body sheet (`sheet="body"`) and the Corpi catalogue tab are covered by `!S.sheet` and by the rule that a view that keeps only ids is not a flow. The inputs added by 2.4.0 (`#sl2-cam`, `#sl2-find`, `#sl2-bodyq`, `#sl2-add`, `#sl2-simq`) have ids and `render()` restores focus and caret by element id (lines 2787 and 2816 to 2820); the price target input `.tgin` (line 1911) has no id, as before. The website test of 3.4a adds one case: a kit with body lists (owned and wishlist bodies) and a body wishlist entry, the marker refresh applied while idle, and `localStorage` `sensorlens.v2.bodies` byte for byte unchanged after the refresh. 
- Failure is silent and leaves today's behaviour: network error, non-200, invalid JSON, short list, a stamp older than the current one, offline. The phone UI sends no request, so it has nothing to retry (R7-4): the classic engine fetches and polls, and the phone UI applies whatever valid body the observer hands it through the accept rules, so every one of these cases leaves the embedded list in place and a later good response is still applied.
- No duplicate requests (R7-5, R7-8): the phone UI issues none, so each file is requested by the classic engine only (worst case 21 plus 1 requests, section 3.4a). The wrapper parses a clone once per new ETag, which costs one extra JSON parse of a file of about 1 MB and nothing on the network. In the app the CatalogueStore still coalesces concurrent requests for the same path (3.4) but this path does not depend on it.
- Build (verified on main): `tests/v9l/test_v9l.py` (lines 77 and 78) and `tests/v9o/test_v9o.py` (lines 124 to 131) require `src/v2/build_v2.py` to reproduce `site/index.html` byte for byte from the frozen 0.17.0 page (sha256 `2dcbf483...`, constant `V9O_SHA`), `v2.css`, `logic.js`, `quiz.js` and `app.js`. So `site/index.html` is never hand edited: the executor recovers the frozen page by removing the three `sl2-` marker blocks (the `strip_v2` function of `tests/v9o/test_v9o.py`), checks its sha256 against `V9O_SHA`, writes it as `index.v9o.html` in a temporary `SENSORLENS_BUILD_DIR`, runs `python3 src/v2/build_v2.py`, and copies `index.v2.html` over `site/index.html`. The same procedure carries the version edit in `logic.js` and the new button (3.10). The two chain tests then prove the result; the PR description records the old and new sha256 of `site/index.html`.
- Service worker (checked against `site/sw.js` on main): `NETWORK_FIRST` already matches `/(lenses|fotocamere|update-status|resolving-power).json` and uses `networkFirst(req, CORE)`: network first, a copy kept in the core cache, the cached copy (`lenses.json` and `fotocamere.json` are in `PRECACHE`) served only when the network fails, never a stale copy while the network works. That is exactly what the new fetches need, including `cache: "no-cache"` (the worker's own `fetch(req)` keeps the request cache mode, so the browser revalidates with the ETag and the origin's `304` is turned into a 200 for the worker). So `NETWORK_FIRST` and the fetch handler do NOT change; `sw.js` changes only `APP_VERSION` and the cache name `sensorlens-v2-5` to `sensorlens-v2-6` (the page changed, so the precached `./` changes, README rule). Offline on the website: the page starts from the embedded list, the new fetches get the cached JSON from the worker (installed at an earlier visit), and the `updated_at` rule means an older cached file never replaces a newer embedded list. A test seeds exactly that case. In the app there is no service worker (3.6); the shell's CatalogueStore serves the same URLs: network first, disk cache, bundled snapshot last (3.4).
- Scope: the brief's out-of-scope line becomes "no change to page behaviour except the data loading in `boot()` and the small fetch observer in the `BOOT` script and its consumer in `app.js` (and the backup button of 3.10)".
- Security: no new trust. The page reads same-origin JSON the classic engine already reads, through the same CSP; the shell's CatalogueStore still validates what it serves. No server-supplied code runs. The data is rendered through the page's existing `esc()` helpers, and the test feeds a lens name containing `<img onerror>` and `</script>` and asserts it is shown as text.
- Tests, website (new `tests/v2/test_v2_live_catalogue.py`, Playwright at 390 px against the simulated origin with a controllable `lenses.json` and `fotocamere.json`, added to `scripts/run-tests.sh`). Fixtures (R3-7): the marker lens is a complete real-shaped entry (`b`, `n` "ZZ Test 50mm", `f1`, `f2`, `a1`, `a2`, `m`, `fmt`, `u` a unique string, `c`, `p`); the marker camera passes the phone UI's own filter (`id` kebab case such as `zz-test-cam`, `n` string, `st: "ok"`, `sw` and `sh` numbers, `k`, `fmt`, `sourceType`, `chk`, and a relative `img` of the form `cam-img/<16 hex>.webp` when the photo assertion runs). Cases: (a) the marker lens is found through the VISIBLE Calcola search and the marker camera through the camera list, on the plain startup path with no user action after load, and again when the response is delayed until after typing in the search box and until after a tab change (R5-2); (b) each file is judged alone: a bad `lenses.json` (404, invalid JSON, 99 lenses, older stamp, identical stamp and count) does not stop a good `fotocamere.json` from being applied, and the reverse (19 cameras, older stamp, identical stamp), and two good files whose responses both arrive while the lens detail sheet is open are BOTH applied after it closes, in one render (R5-4); (c) the stamp rule uses `Date.parse`: a served stamp earlier the same calendar day than the date-only embedded one is rejected, a later one accepted, and after a refresh was applied a following file older than the APPLIED one is rejected too (R4-3); (d) with the lens detail sheet of lens X open, a refresh that removes X does not touch the sheet (it still shows X); after the sheet is closed the pending list is applied, X is gone from the Calcola search and from the kit list (the removed id is no longer in `lensByU`: opening it by its old link says "Obiettivo non trovato"), the marker lens is found, and `localStorage` `sensorlens.v2` still contains X in the kit byte for byte; a refresh that arrives AFTER a lens sheet was opened and closed earlier (so `S.detailU` still holds X), or after an OpticalLimits or EXIF flow was closed with Back, is applied immediately because nothing is on screen (R4-1); (e) the same for each flow of the idle definition (backup sheet, Calcola step 2, quiz, recap): the apply waits and happens after it closes; (f) the Esplora list scrolled down keeps its scroll position across an apply; (g) typing in the search box during an apply keeps focus and caret; (h) the active body removed by the new camera list falls back to no body without an error and without writing storage; (i) hostile strings (`<img onerror>`, `</script>`) render as text; they live only in the fixtures the test server returns and in the test files, never in `src/v2/*.js` or `v2.css`, because `build_v2.py` lines 79 and 80 refuse `</script>` and `</style>` in any source (and `<!--sl2-`), and putting one in `app.js` would break the v9l and v9o rebuild (R5-9); (m) one engine, exact counts (R7-4, R7-5, R7-8, R8-3, R8-5): the test runs in a Playwright context created with `service_workers="block"` and with the Playwright clock installed (`page.clock.install()`). WHY BLOCKING THE WORKER IS VALID (R8-3): (m) tests the page's own requests, and the worker only changes who answers them; its install precaches `lenses.json`, `fotocamere.json` and `update-status.json` with its own requests, which are not `liveFetch` or `camLive` requests, would be counted by the test server and would even take the stub's "second answer", so with the worker active the count is 22 plus 2 and the marker could come from the precache; the case with the worker active stays covered by test (j) (offline start, cached JSON), which counts nothing, so every count in (m) is a count of the classic engine's requests and of nothing else. The test server answers the first `lenses.json` request with the old body and `X-Lenses-State: updating` and the second (6 s of clock time later, the classic timer) with a newer body carrying the marker lens and state `fresh`: the marker is found through the visible search with no reload and no user action, exactly 2 `lenses.json` requests and 1 `fotocamere.json` request exist after 120 s of further clock time, so polling stopped. A server that answers `updating` forever: the clock is advanced by `clock.run_for` in steps of 1 s up to 940 s (the whole schedule is about 930 s, section 3.4a), letting each step's requests finish, and the test asserts exactly 21 `lenses.json` requests whose spacing is 6, 12, ..., 54 s and then eleven times 60 s (each within 1 s), exactly 1 `fotocamere.json` request and none from phone UI code (a static check proves `app.js` has no `fetch(` or `XMLHttpRequest`), and no further request in 120 s more; with `document.hidden` true the polls 2 to 21 wait for `visibilitychange` while the first `lenses.json` request and the `fotocamere.json` request are still sent; state `error` or `fresh` stops the polling (the classic behaviour); an older or equal body during polling changes nothing; the classic engine receives byte-identical bodies and headers (the observer reads a clone); a response that arrives before `app.js` has set the callback is queued and applied after the first render; (l) with the manual ring open and a half typed value in `#sl2-hand-f`, and during a ring drag, a refresh is not applied and the typed value and the drag survive; once the panel is closed the refresh is applied (R5-3); (j) no console error and no CSP violation; offline start with the service worker active serves the cached JSON and an older cached file never replaces a newer embedded list; (k) the existing v2 mobile, v9j PWA, v9l and v9o tests stay green.
- Tests, app (emulator, 7.3): the same marker lens and marker camera (fixture of the website test, R3-7) found through the visible search after launch 1 and again after launch 2 with the server stopped (served from the CatalogueStore cache), the marker camera photo path requested through the store (`X-SensorLens-Source`), and the test server log shows the classic engine's requests and none from phone UI code; the emulator also covers the first poll of the in-session path within a SHORT WALL-CLOCK BUDGET (R8-5; the emulator has no controllable clock, so the 930 s sequence is NOT run there): the first `lenses.json` response is the old body with `X-Lenses-State: updating`, the second (due about 6 s later) carries the marker body and state `fresh`; the marker must be visible within 20 s of the page start with no relaunch, and when 40 s have passed since the first response the request log must hold exactly 2 `lenses.json` requests, 1 `fotocamere.json` request, nothing from phone UI code and no other path (a third request would have been due 12 s after the second, inside the window). The full count of 21 `lenses.json` requests is a WEBSITE-ONLY assertion (test (m)); the emulator test's total time budget is 60 s; an open detail sheet is not changed by the refresh (same rule as the website test).
- Acceptance A6: the marker lens and camera appear in the visible phone UI in the app and in the website test, online and from the cache, and the embedded list is the fallback in every failure case above.
- Effort and risk: about 80 to 120 lines in `src/v2/app.js` (no fetching code), about 25 lines in the `BOOT` script of `build_v2.py`, one new test file, one regenerated page. Risk: a regression in the live phone UI that also hits website visitors; mitigated by the tests above, by every failure path leaving today's behaviour, and by the website deploy waiting for David's merge OK.

### 3.5 Navigation and external links

Verified on main (R2-2): the page opens links with `target="_blank"` in `src/v2/app.js` at lines 1731, 1813, 1872, 2223, 2339 (the RCE sell link), 2535, 2536 and 2795 (About rows such as the privacy page, the repository and the guide credits). With `setSupportMultipleWindows(false)` the behaviour of such a click is WebView and version dependent, so the plan does not rely on it: the shell sets `setSupportMultipleWindows(true)` (and `javaScriptCanOpenWindowsAutomatically` stays false) and implements `WebChromeClient.onCreateWindow` as the one path for `target="_blank"` and `window.open`:
- Accept the request only when `isUserGesture` is true, otherwise drop it. Find the target URL in two ways (R4-2). (1) From `view.hitTestResult` when its type is SRC_ANCHOR_TYPE or SRC_IMAGE_ANCHOR_TYPE and `extra` is not blank. (2) Otherwise (a null or blank `extra`, as for `window.open` and for `target="_blank"` links that the hit test does not describe) from a URL transport: the shell creates ONE transient `WebView` from the application context, never attached to a window or a view, with JavaScript off, `blockNetworkLoads` true, file and content access off, no bridge, no `addWebMessageListener` and no document start script, and a `WebViewClient` whose `shouldInterceptRequest` answers every request with an empty 403 response and whose `shouldOverrideUrlLoading` and `onPageStarted` only record the first URL and cancel. The shell passes it through `WebView.WebViewTransport.setWebView` and `resultMsg.sendToTarget()`, returns `true`, destroys the transport WebView on the main thread as soon as a URL was recorded or after 2 seconds, and allows at most one at a time (a second request while one is pending is dropped). Whatever way the URL came, the shell first resolves it against `https://appassets.androidplatform.net/` with `java.net.URI.resolve` (so the scheme-less `privacy-cookie.html` becomes `https://appassets.androidplatform.net/privacy-cookie.html`; an empty, unparsable or NUL-containing value is DROP), then runs `SitePolicy.navigation(resolved)` and acts: ALLOW loads the URL in the SAME main WebView (this is how the About privacy row, `<a href="privacy-cookie.html" target="_blank">` at `src/v2/app.js` lines 37 and 2536, opens, as a normal history entry that Back leaves), EXTERNAL launches the browser or mail app, DROP does nothing. The transport WebView is the only second WebView that ever exists: it never renders, never loads, never runs script, never reaches the network and no navigation of it is honoured; the user only ever sees the main WebView. A request with no gesture or no usable URL is dropped. Tests: a `SitePolicyTest` table for the resolve step (`privacy-cookie.html`, `/privacy-cookie.html`, `./x`, `//evil.example/x`, `javascript:alert(1)`, empty, a `file:` URL, a `data:` URL, `intent:`, a string with a NUL); an emulator test that taps the About privacy row (the hit test supplies the URL), a test page whose click calls `window.open("privacy-cookie.html")` (the transport supplies it), ones that call `window.open("https://evil.example/")` and `window.open("javascript:alert(1)")`, and one without a gesture: the privacy page opens inside the app, Back returns to About, no other window exists afterwards, and the test server log shows no request from the transport.
- `shouldOverrideUrlLoading` applies the same `SitePolicy.navigation` to ordinary navigations.
The policy keeps a URL in the WebView only for the permanent origin and the paths `/`, `/index.html`, `/privacy-cookie.html` (query keys `mobile` and `tab` only). R6-6: the decision is taken on the PARSED, RESOLVED URI (never on a string prefix or `startsWith`): scheme exactly `https`, `getRawUserInfo()` null, host EQUAL to `appassets.androidplatform.net` (case-insensitive, no other suffix or prefix, no trailing dot) and port `-1` or `443`. Any URL with user info is DROP, even with the real host (`https://user@appassets.androidplatform.net/`); the permanent host on another port is DROP (`https://appassets.androidplatform.net:444/`); a different host, including a look-alike such as `https://appassets.androidplatform.net.evil.example/`, is not the origin and follows the ordinary rule below (EXTERNAL when the scheme is `https` or `http` and there is no user info). The `SitePolicyTest` table gets these rows: `https://appassets.androidplatform.net/index.html?mobile=1` ALLOW, `https://APPASSETS.androidplatform.net:443/privacy-cookie.html` ALLOW, `https://appassets.androidplatform.net.evil.example/` EXTERNAL, `https://appassets.androidplatform.net@evil.example/` DROP, `https://user:pw@appassets.androidplatform.net/` DROP, `https://appassets.androidplatform.net:444/` DROP, `https://appassets.androidplatform.net:80/` DROP, `http://appassets.androidplatform.net/` EXTERNAL, `https://appassets.androidplatform.net./` EXTERNAL, `//appassets.androidplatform.net@evil.example/` (scheme-relative, after resolve) DROP. `https:` and `http:` anywhere else (RCE, GitHub, OpticalLimits, Wikimedia, and www.sensorlens.it or sensorlens.davidcoen.it too, per D8) open in the default browser; `mailto:` opens a mail app. Every other scheme (`intent:`, `javascript:`, `file:`, `content:`, top-level `data:`, `blob:`, `market:`, `tel:`) is dropped, and `intent:` URLs are never parsed.
Launching rule (decided, R1-8): the shell calls `startActivity` with `ACTION_VIEW` plus `CATEGORY_BROWSABLE` (or `ACTION_SENDTO` for `mailto:`) and catches `ActivityNotFoundException` and `SecurityException`, then shows a short Italian toast. It does NOT use `resolveActivity` or `queryIntentActivities`: from API 30 those see no browser or mail app without a `<queries>` element, which would turn every working link into a toast. Because `startActivity` does not need package visibility, the manifest has no `<queries>` element and no `QUERY_ALL_PACKAGES`; `test_android_static` asserts both are absent. The decision is the pure function `SitePolicy.navigation(url)` returning ALLOW, EXTERNAL or DROP, covered by JVM tests. Sub-resource requests to any other host get a real 403 in `shouldInterceptRequest` (belt and braces next to the page CSP).
Tests (R2-2): JVM tests for `SitePolicy`; emulator test clicks the REAL anchors in the page, not synthetic URLs: the About privacy row (relative, `target="_blank"`, must open inside the app and Back must return to About), the RCE sell link and the repository link (must start a browser VIEW intent, asserted with Espresso Intents `intending/intended` stubs, and the app WebView must not navigate away or spawn a window), plus a scripted `window.open` without gesture (dropped).

### 3.6 WebView settings (all asserted by an emulator test)

javaScriptEnabled true; domStorageEnabled true; `allowFileAccess`, `allowContentAccess`, `allowFileAccessFromFileURLs`, `allowUniversalAccessFromFileURLs` all false; `MIXED_CONTENT_NEVER_ALLOW`; geolocation off; `javaScriptCanOpenWindowsAutomatically` false; `setSupportMultipleWindows` true, handled only by `onCreateWindow` (3.5), which never creates a window; `setSupportZoom` false (system text size still applies); `saveFormData` false; `mediaPlaybackRequiresUserGesture` true; cookies off for the app (`CookieManager.setAcceptCookie(false)` and third party false; the site sets none, see `docs/COOKIE-AUDIT.md`). `WebView.setWebContentsDebuggingEnabled` is true only when `BuildConfig.WEBVIEW_DEBUGGING` is true, a dedicated `buildConfigField` that is true for `debug` only and false for `release` and `releaseSmoke` (R2-17); `releaseSmoke` is debuggable at the APK level (6) but must not open the debugging socket, and `test_android_static` plus an emulator check on the smoke build assert it. No `addJavascriptInterface` at all. `WebChromeClient.onPermissionRequest` and the geolocation prompt deny. `onRenderProcessGone` recreates the WebView instead of crashing. If WebView or a required feature is missing, `WebViewGate` shows a native Italian screen with a button that opens the Play page of Android System WebView in the browser.
- **Safe Browsing is OFF** (decided, R1-11): `WebSettings.setSafeBrowsingEnabled(false)` and the manifest entry `<meta-data android:name="android.webkit.WebView.EnableSafeBrowsing" android:value="false"/>`. Reason: Safe Browsing sends URLs to Google, section 5 allows network access only to the pinned catalogue origin, and the WebView only ever loads its own origin (every external link leaves for the browser, which has its own protection). `test_android_static` asserts the meta-data, the emulator test asserts the setting, and section 8.1 says the app itself contacts no third party. Not in the app's control and not claimed: Android System WebView updates and Play Services doing their own work.
- **Service worker, defence in depth** (R1-20): (1) `/sw.js` returns 404, so no worker can ever be registered; (2) the shim deletes `Navigator.prototype.serviceWorker` (an accessor defined as configurable in WebIDL, and Chromium's Playwright build behaves the same, which `test_android_web` proves); (3) if after that `"serviceWorker" in navigator` is still true (the property turned out non-configurable on some WebView), the shim replaces `ServiceWorkerContainer.prototype.register` with a function that returns a rejected promise (`SecurityError`); the page's own call (`site/index.html` lines 6013 to 6015) has a `.catch` that only warns, so the page keeps working; (4) the shell sets a `ServiceWorkerClient` that answers every request with 403 when `WebViewFeature.SERVICE_WORKER_BASIC_USAGE` exists. The pass condition is therefore NOT "`navigator.serviceWorker` is undefined" but: `navigator.serviceWorker` is undefined, or `getRegistrations()` resolves to an empty list and `register()` rejects. Both tests assert that condition and that no registration exists after a reload.

### 3.7 Narrow bridge (D9)

**What the page really calls (verified against `src/v2/app.js` on main, R1-3).** The page has no "save backup to a file" button.
- Backup export is the button `Copia JSON` (`data-act="copy-backup"`, lines 2368 and 3773 to 3776). It calls `deliverText` (lines 3073 to 3089), which uses `navigator.clipboard.writeText` and a hidden-textarea `execCommand("copy")` fallback. It creates no download anchor, so it needs no bridge. It works in a WebView on a secure origin after a user tap; both phones prove it (section 9). Next to it, David asked on 2026-12-15 at 13:51 for a "Salva file" button (section 3.10), which does use a blob anchor and therefore the `save` message.
- Backup import and EXIF import are `input type=file` (lines 2291, 2362, 2369).
- On main the `a[download]` with a `blob:` URL appears only in `exportUnreadable` (lines 330 to 345, button `data-act="export-unreadable"`, shown only when the stored kit cannot be parsed), the `shareImage` download fallback (lines 3130 to 3139, reached only when `navigator.canShare({files})` is false) and the recap image fallback (line 4129); the new "Salva file" handler (3.10) adds a fourth, written in the same way.
- Text and image sharing use `navigator.share` (lines 3095 to 3128, 4036 to 4119).
So David's answer 9 ("import/export backup, save image, share") means, for this version of the page: export = `Copia JSON` to the clipboard AND the new `Salva file` button (David, 2026-12-15 13:51, section 3.10), import = the file picker, save image and share = the share sheet, and the `save` message exists for the blob-download paths above plus the new button. The shell only hooks the anchor click; the page change for the button is described in 3.10.

Mechanism: `WebViewCompat.addWebMessageListener(webView, "SensorLensNative", setOf("https://appassets.androidplatform.net"), listener)` and `WebViewCompat.addDocumentStartJavaScript` with the same origin rule for `bridge-shim.js`. The page CSP allows only inline scripts, so injection by the shell (which CSP does not block) is the only route. Not used: `addJavascriptInterface`, which exposes methods to every frame.

Messages the shell accepts (JSON string, strict schema):
1. `{id, type:"save", name, mime, b64}`: opens the system "create document" picker (Storage Access Framework, `ACTION_CREATE_DOCUMENT`, no storage permission) with the sanitised name and writes the bytes only after the user confirms. After the write the shell shows a short Italian toast: "File salvato" on success, "Salvataggio non riuscito" on a write error, nothing on cancel (the page cannot know the outcome of an anchor download, so the shell tells the user). Mime allowlist: `application/json`, `image/png`, `image/jpeg`, `image/webp`. Name: `[A-Za-z0-9._ -]{1,80}` after sanitising, extension forced to match the mime; a name that is empty, made only of dots and spaces, or equal to `.` or `..` is replaced by a fixed default (`sensorlens`) before the extension is added (R2-13).
2. `{id, type:"share", text, name?, mime?, b64?}`: Android share sheet (`ACTION_SEND` chooser). A file is written to `cache/shared/` and exposed through the FileProvider. The grant goes on the INNER `ACTION_SEND` intent (R2-7): `setClipData(ClipData.newRawUri(...))`, `FLAG_GRANT_READ_URI_PERMISSION` and `EXTRA_STREAM` are set on it, and set again on the `Intent.createChooser` wrapper (the wrapper's own flags and ClipData are not what the target app is granted from). The emulator test therefore inspects `Intent.EXTRA_INTENT` of the stubbed chooser, not just the wrapper.
   Result semantics (R2-6, verified against the page): `shareRecapOut` (`src/v2/app.js` lines 4106 to 4121) treats a resolved `navigator.share` as success and calls `closeShare` (line 4046), while an `AbortError` is silent. The Android chooser does not report dismissal, so the shim does not resolve when the sheet opens. The shell creates the chooser with `Intent.createChooser(send, null, pendingIntent.intentSender)` where the PendingIntent targets a private non-exported `ShareResultReceiver` (explicit component, `FLAG_MUTABLE` as the chooser needs to add `EXTRA_CHOSEN_COMPONENT`): when the user picks a target the receiver answers the message with ok and the shim resolves; when the activity resumes and no pick arrived within 500 ms the shell answers `{error:"abort"}` and the shim rejects with a `DOMException` named `AbortError`, so the recap stays open after a dismissal and closes only after a real share. A launch failure (no handler) answers a plain error. What the page does with it depends on the caller (R4-15, checked at `src/v2/app.js` lines 3102, 3118 and 4113 to 4121): `shareText` and `shareImage` fall back to their own text delivery, while `shareRecapOut` calls `closeShare()` on any error other than `AbortError`, so the recap closes and the user is back on the screen below. The shell adds nothing for that case, and the emulator test with a stubbed failing chooser asserts both results. The manifest therefore has one extra component, `ShareResultReceiver` with `android:exported="false"`, which `test_android_static` allows by name; no other receiver is allowed. Tests: JVM test for the pending state machine (pick, dismiss, double resume); emulator test for both outcomes with a stubbed chooser, asserting that the recap is still open after a dismissal. The provider is declared `android:exported="false"` AND `android:grantUriPermissions="true"` (without the second attribute the grant throws `SecurityException`; R1-19). The folder is emptied at start and after 1 hour.
3. `{type:"theme", color}`: `#RRGGBB` only; sets the container background, the system bar icon contrast and the stored theme (3.9).

Limits (BridgeValidator, JVM-tested): message at most 8 MB; `b64` must decode; one pending dialog at a time; a request is ignored unless the WebView received a touch in the last 10 s (a script cannot open dialogs on its own); the touch is recorded by an `OnTouchListener` that records the time and returns `false` so the WebView still handles every touch, tap, scroll and long press normally (R2-14), covered by an emulator test that scrolls and taps after the listener is installed; the listener ignores any frame whose origin is not exactly the permanent one and requires `isMainFrame`.
**Every request gets a reply** (R1-16). Each rejection path (schema error, unknown type, oversize, bad base64, bad mime or name, no recent touch, a dialog already pending, a failed write) answers through the `JavaScriptReplyProxy` with `{id, ok:false, error:"<code>"}` (codes `schema`, `size`, `mime`, `name`, `gesture`, `busy`, `io`), so a page promise never hangs. A message with no usable `id` cannot be answered; the shim always sets an `id`, and it also rejects any pending promise after 30 s with an `Error` (not an `AbortError`, so the page falls back to its own text delivery). A cancelled save dialog replies `{id, ok:false, error:"cancel"}`, which the shim turns into an `AbortError`.

The shim (`bridge-shim.js`, plain ES5, no network access):
- removes the service worker as described in 3.6;
- wraps `URL.createObjectURL` to remember each Blob in a Map and handles clicks on `a[download]` with a `blob:` href (capture phase, plus `HTMLAnchorElement.prototype.click` for detached anchors) by reading that Blob with `FileReader` and sending a `save` message. Reading the blob URL with fetch or XHR is not possible because the page CSP has `connect-src 'self'`;
- defines `navigator.share` and `navigator.canShare` (text, and files with allowed mimes) on top of the `share` message, so `shareText` and `shareImage` and the quiz recap use the real share sheet. The promise follows the result semantics above (R3-4): it resolves only after a real pick (the shell's reply with `ok`), rejects with an `AbortError` when the sheet was dismissed, and rejects with a plain error on a launch failure; it never resolves just because the sheet opened (that would close the recap while the sheet is opening, the R2-6 bug);
- watches `meta[name=theme-color]` with a MutationObserver and posts the colour.
The page keeps its own fallbacks (`deliverText`, clipboard), and a test exercises them with the bridge missing.

File import: `WebChromeClient.onShowFileChooser` launches `ActivityResultContracts.OpenDocument` (SAF) for `application/json`, `text/plain`, `application/octet-stream`, one file, always returning to the callback (null on cancel). No storage permission. The page already validates content (around lines 6279 to 6292 and the kit adopt logic). A test imports garbage and an oversized file and expects an Italian error, not a crash.

### 3.8 Shortcuts, intents, exported surface

`MainActivity` is the only component with `exported="true"` and has only a MAIN/LAUNCHER filter. No VIEW, BROWSABLE or SEND filters, no `autoVerify`, no deep links, no share targets, no services, no receivers other than the single non-exported `ShareResultReceiver` of 3.7 (R3-5), no `<queries>`, and no content provider other than the non-exported FileProvider. `res/xml/shortcuts.xml` has four static shortcuts. The labels are the page's own: `shortLabel` Calcola, Esplora, Corredo, Guida (`src/v2/app.js` line 731 nav items), and `longLabel` "Il mio corredo" for the third (the web manifest's shortcut name). The intent carries the extra `tab` = calcola, esplora, corredo, guida. `MainActivity` (`launchMode=singleTask`, `onNewIntent`) accepts only those four values and loads `/index.html?mobile=1&tab=<value>` (the page reads `tab` at `src/v2/app.js` line 4219). Anything else loads the plain start URL.

### 3.9 Back, insets, theme, lifecycle

- **Back** (R1-15): one `OnBackPressedCallback`, always enabled. Body: `if (webView.canGoBack()) webView.goBack() else finish()`. It is never disabled inside its own handler (a disabled callback would swallow that press and the app would need a second back). The page keeps steps in `history.pushState` and listens to `popstate` (`src/v2/app.js` lines 4521 and 11077). History is never cleared (R2-9): the start URL is the first and only entry on a cold start, and the page's `replaceState` at boot keeps it that way, so no `clearHistory()` call can race with the page's own `pushState`. A shortcut that arrives while the activity is alive (`onNewIntent`) rebuilds the WebView (the same code as the render-process-gone path) and loads the tab URL, so the history of that WebView again starts at one entry; no shortcut tap ever leaves an old page to go back to. Test: cold start then Back finishes; shortcut while running then Back finishes; a nested screen opened right after launch still returns one step. `android:enableOnBackInvokedCallback="true"` in the manifest; the AndroidX callback bridges it. Emulator test: one back from home finishes the activity; back from a nested screen returns exactly one step.
- **One colour source** (R1-13): the window and container background is the page's own theme colour, taken from the page boot script (`site/index.html` lines 41 to 44): light `#F4F1FA`, dark `#12142C`, default light before any theme message. The web manifest colours `#4F3AD6` and `#0B1226` are used ONLY for the launcher icon (adaptive icon background) and nothing else. `Window.setStatusBarColor` is not used (at targetSdk 36 it no longer paints the bar). Instead: `WindowCompat.setDecorFitsSystemWindows(window, false)` explicitly; the container is padded with the status bar and display cutout insets and painted with the theme colour, so the status bar area shows that colour; `WindowInsetsControllerCompat(window, decorView)` sets `isAppearanceLightStatusBars` and `isAppearanceLightNavigationBars` to true for the light theme and false for the dark theme (icon contrast); `window.isNavigationBarContrastEnforced = false` so the three-button bar is not scrimmed against the theme colour. The theme comes from the last `theme` bridge message, stored in preferences for the next cold start.
- **Insets and keyboard** (R1-14): the container applies system bar and cutout insets as padding (so the tab bar, `--sl2-nav-row` 72 px, sits above the gesture bar and the page sees `env(safe-area-inset-bottom)` = 0). `windowSoftInputMode` is `adjustResize` and the keyboard (IME) inset is applied ONCE, as bottom padding of the same container (the listener consumes it, so it is never added twice). The WebView is therefore resized by the keyboard. Known consequence, stated rather than hidden: the page's `syncKeyboard` (`src/v2/app.js` lines 4267 to 4273) toggles `.kb` (which hides `#sl2 .sl2-nav`) only when `window.innerHeight - visualViewport.height` exceeds 140 px; with a resized view that gap is probably 0, so the tab bar rides above the keyboard instead of hiding. The rule the shell must meet is behavioral: with the keyboard open in Calcola step 1, the search field and its first suggestion are fully visible above the keyboard and nothing covers the field. The emulator test asserts this with the IME inset; the recording shows it on both phones (A16). If a phone fails the rule, the documented alternative is `adjustNothing` without IME padding, relying on the page's `interactive-widget=resizes-visual`, decided only after seeing the phone and recorded in the PR.
- Configuration changes (rotation, dark mode, font scale) are handled in place with `android:configChanges`, so the page keeps its state. Orientation is not locked.
- Backup: `android:allowBackup="false"`, `dataExtractionRules` and `fullBackupContent` exclude everything, so the kit never goes to a Google account (the privacy page says it stays on the phone).

### 3.10 Backup file button "Salva file" (David, 2026-12-15 13:51)

David's words: "aggiungi Salva file." (answering the question whether to add a save-to-file backup button next to `Copia JSON`). Added to the scope; it is a page change in `src/v2/app.js` (regenerated into `site/index.html` as in 3.4a), so it is live on the website after David's merge OK as well.
- Where (verified on main): `backupSheet()` at `src/v2/app.js` line 2562 onward (main f85e88c; v10 cited line 2346 of ddb62d3), normal branch (lines 2572 to 2576: textarea `#sl2-backup`, `Copia JSON` `data-act="copy-backup"`, `Importa backup` `#sl2-kit-file`, `Azzera corredo` `data-act="reset"`). The held-store branch (unreadable kit, lines 2563 to 2570) keeps its own `Esporta copia` and gets no new button.
- UI: a new full-width `<button type="button" class="cta ghost" data-act="save-backup">` with the existing `icon(I.down)` and the Italian text `Salva file`, directly under `Copia JSON` (the `cta ghost` style and its dark theme rule already exist in `src/v2/v2.css`, so no CSS change is needed). The page shows no success text, because it cannot know whether the user finished the save dialog; on the website the browser's download UI is the feedback, in the app the shell's toast (3.7). Layout requirement (tested): at 390x844 and at 360x640 the four controls `Copia JSON`, `Salva file`, `Importa backup`, `Azzera corredo` are all visible and not overlapped by the sticky bar, and the textarea keeps a usable height.
- Behaviour: handler `save-backup` in the click dispatcher (next to `copy-backup`, line 4089, which passes the backup text to `deliverText`): `var raw = holdStores && heldRaw ? heldRaw : backupJson();` then a small helper `downloadText(text, filename)` with the same blob and anchor code as `exportUnreadable` (line 422 onward: `Blob` of type `application/json`, `URL.createObjectURL`, hidden anchor with `download`, click, `revokeObjectURL` after 4 s). `exportUnreadable` is left untouched. File name: `sensorlens-corredo-YYYY-MM-DD.json` with the device's local date (`getFullYear`, `getMonth() + 1` because `getMonth()` is 0 based, `getDate`, zero padded; the test builds the expected name the same way from `new Date()` in the page, R3-12), which matches the bridge name rule `[A-Za-z0-9._ -]{1,80}`.
- Website: Chromium and other browsers save the file in the downloads folder with that name. The exported text is exactly the string `backupJson()` shows in the textarea, body lists included when they are not empty.
- App: the shim (3.7) sees an `a[download]` click with a `blob:` URL, reads the blob and sends one `save` message (name from the `download` attribute, mime `application/json`); the shell opens `ACTION_CREATE_DOCUMENT` with `EXTRA_TITLE` set to that name, writes the bytes after the user confirms, and shows the toast of 3.7. The touch gate (a touch within 10 s) is satisfied by the tap on the button.
- Import path verified against the code: `#sl2-kit-file` change handler (`src/v2/app.js` lines 4217 to 4240) reads the file as text (`readFile`, `FileReader.readAsText`), refuses an empty file or one over 256 KB, `JSON.parse`s it, `adoptKit(data)` (line 287, `L.parseKit`), then `extraFromBackup(data)`, `pendingBodies = L.isValidBodiesSection(data.bodies) ? L.parseBodies(data.bodies) : null` (line 4234) and `applyImport` (line 468). Import rule I18 (WMSE-26, told to David on 15 Dec 22:15 and 16 Dec 11:21), unchanged by WMSE-25: a valid v1 `bodies` section (exactly the keys `v`, `owned`, `wish`, `v` 1, two arrays of clean ids, `isValidBodiesSection`, `src/v2/logic.js` lines 500 to 514) REPLACES both body lists, owned and wishlist; a valid section with both lists empty removes the key `sensorlens.v2.bodies`; a missing section, or an invalid one (including one with a single bad id), leaves both body lists untouched. `backupJson()` (line 2550) adds `bodies` only when `serializeBodies` is not empty, and `Azzera corredo` clears the body lists too. `Salva file` saves exactly the text of `backupJson()`, so the saved file carries the body lists when they are not empty and the same rule applies when it is imported; WMSE-25 changes nothing in the backup format or in the import code. The saved file is the same UTF-8 text that the existing tests already export from `#sl2-backup` and re-import with `set_input_files` (`tests/v2/test_v2_mobile.py` lines 1692 to 1700 and 2273 to 2321, which keep the price targets and theme), so the file imports. Known and unchanged limit: a backup over 256 KB is refused on import; the new test measures the size of the seeded kit and asserts it is far below the limit, and the page limit is not changed here.
- Tests, website (new `tests/v2/test_v2_backup_file.py`, in `scripts/run-tests.sh`): with a seeded kit (kit bodies, kits, targets, theme dark) that also has non-empty owned and wishlist body lists in `sensorlens.v2.bodies` open Backup, click `Salva file` inside `page.expect_download()`; the suggested name matches `sensorlens-corredo-\d{4}-\d{2}-\d{2}\.json` and equals today's date computed in the page; the file content equals `#sl2-backup`'s value byte for byte; then clear the kit with `Azzera corredo` (or a fresh context) and import the downloaded file through `#sl2-kit-file` with `set_input_files`: kit, targets, theme and both body lists are restored as in the round-trip tests above; three more imports of the same saved file with its `bodies` section edited: an empty valid section (`{"v":1,"owned":[],"wish":[]}`) removes `sensorlens.v2.bodies`; a file without `bodies` and a file whose `bodies` has one bad id leave both body lists exactly as they were (I18); and a file whose valid section holds other ids replaces both lists; the held-store sheet has no `save-backup` button; the layout rule at 390x844 and 360x640; light and dark screenshots to `.test-output/`. The existing `Copia JSON` test keeps passing.
- Tests, app: `test_android_web` (fake bridge) and the emulator suite (stubbed create-document returning a temporary Uri, stubbed open-document returning that same file) as in 7.1, 7.3 and A8: one `save` message, the intent carries `EXTRA_TITLE`, the written bytes equal the backup text, the toast is shown, cancel shows nothing and leaves the page usable, a write error shows the error toast, and the end to end round trip (save, reset, pick the saved file, kit and body lists restored) passes.
- Not done: no iOS Safari behaviour claim (the download of a blob anchor works there from iOS 13 but is not tested); no share-sheet export; no automatic backups; no change to the held-store sheet; no change to the body lists, the Result card "Acquisto e wishlist", the Corpi section or the import rule I18 of 2.4.0.

## 4. Security controls and the test that proves each

| ID | Control | Proven by |
|---|---|---|
| S1 | Only permission is INTERNET; no storage, camera, location, notifications; no `<queries>`, no QUERY_ALL_PACKAGES | test_android_static (merged manifest), emulator PackageManager check |
| S2 | Cleartext off (manifest and network security config), no user CAs in release, no debug-overrides in release | test_android_static, lintRelease |
| S3 | allowBackup false, extraction rules exclude all | test_android_static |
| S4 | Only MainActivity exported, only LAUNCHER filter, no deep links | test_android_static |
| S5 | One page origin, constant pinned | SitePolicyTest |
| S6 | One data origin, https only, no redirects, fixed headers, no cookies, no Referer | CatalogueStoreTest (fake fetcher), emulator test with a redirecting test server and the test server's request log |
| S7 | Path allowlist and traversal rejection | SitePolicyTest (table plus fuzz list: `..%2f`, `%2e%2e`, `//`, backslash, NUL, 500 characters) |
| S8 | Navigation decision ALLOW, EXTERNAL, DROP; `target="_blank"` and `window.open` only through `onCreateWindow` (3.5, no visible second WebView, only the detached URL transport); launch by `startActivity` with exception handling | SitePolicyTest, emulator test that clicks the real page anchors (privacy row stays in app, RCE and repository links reach the browser, scripted `window.open` without gesture dropped) and (Espresso-Intents stub for a web link, a `mailto:` link, an `intent:` link and an `ActivityNotFoundException` stub expecting the toast) |
| S9 | Sub-requests to other hosts blocked with a real 403 | emulator test (page requests an external image: 403, nothing on the test server log) |
| S10 | WebView settings as in 3.6, Safe Browsing off | emulator test reads each setting, test_android_static checks the meta-data |
| S11 | No `addJavascriptInterface`; bridge only for the exact origin and main frame | emulator test (a frame from another origin cannot reach `SensorLensNative`); static grep for `addJavascriptInterface` in sources fails the build |
| S12 | Bridge schema, limits, touch gate, a reply for every rejection | BridgeValidatorTest (each error code), emulator test |
| S13 | FileProvider not exported, `grantUriPermissions="true"`, path `cache/shared/` only; the only other component besides MainActivity and the provider is `ShareResultReceiver`, `exported="false"` | test_android_static (attributes, path, component list), emulator test (the inner intent in `EXTRA_INTENT` of the chooser has `ClipData`, `EXTRA_STREAM` and `FLAG_GRANT_READ_URI_PERMISSION`) |
| S14 | No service worker in the app (3.6 pass condition) | test_android_web, emulator test |
| S15 | No debugging and no debuggable flag in `release`; `WEBVIEW_DEBUGGING` false in `release` and `releaseSmoke` (the latter is debuggable at APK level only for instrumentation, 6) | test_android_static (both build type blocks), lintRelease, emulator check on the smoke build |
| S16 | No signing material in the repo or the build. Gradle files may contain a `signingConfig` reference only as `signingConfigs.getByName("debug")` on the `releaseSmoke` build type; no `storeFile`, `storePassword`, `keyAlias`, `keyPassword`, no `signingConfig` on `release` | test_android_static (regex on every `*.gradle.kts` and `*.properties` under `android/`), tracked-file check for `*.keystore` and `*.jks`, gitleaks |
| S17 | Dependency integrity | verification-metadata.xml, wrapper checksum, wrapper-validation action, dependency graph test (no analytics or ads artefacts) |
| S18 | Cache poisoning resistance (validate with the page's rules including the older-stamp rule, truncation checks, decoded-byte caps, atomic writes) | CatalogueStoreTest with truncated, wrong-shape, short-array, oversized and older-stamp responses (R4-4) |
| S19 | Release build is minified, has no test hooks, and points at the real origin; `releaseSmoke` differs from `release` only in `isDebuggable = true`, application id suffix, debug signing and the origin constant | lintRelease, test_android_static diff of the two build type blocks |
| S20 | Only an unsigned release AAB comes out of CI, and nothing signed is uploaded | the upload step lists the AAB, `mapping.txt`, hash file and manifests explicitly; `jarsigner -verify` on the AAB must report it unsigned |
| S21 | Real HTTP status for every shell-generated response | test_android_web and emulator tests (3.3) |
| S22 | (v11: ADOPTED from main f85e88c, WMSE-26: `tests/deploy/deploy_guard.py` v9, full ordered pin of every line, per document FILE_OPS, its own reviewed exceptions header, bash continuations joined, every fence language scanned, rollback order sw.js, manifest, index.html; v10 wording follows as history: R5-1, R5-5, R7-1, R7-2, R7-3, R7-6, R7-7, R8-1, R8-2, R8-4, R8-6) The deploy docs cannot overwrite the live well-known file, the live catalogue, status, resolving-power file or image directories (R3-1); a deploy cannot move the live catalogue backward (R3-10) | `tests/deploy/test_deploy_text_rule.py` and `tests/deploy/test_deploy_safety.py` (existing, extended in 7.1) on `docs/DEPLOY.md` and, added by WMSE-25, `docs/play-android-app.md`, and the before and after compare of step 11 |
| S23 | No contact with any host but the pinned origin from app code | emulator test with Safe Browsing off, the test server log and a socket sample (R2-11): the runner, not the app, runs `adb shell cat /proc/net/tcp /proc/net/tcp6` every 200 ms during the test run (an app cannot read other uids' sockets on API 34, and the shell user can), filters the rows whose uid is the app's (R6-5: the uid comes from the package that the invocation installs, passed to the runner script as an argument: `it.sensorlens.app` for `connectedDebugAndroidTest`, because `debug` has no `applicationIdSuffix`, and `it.sensorlens.app.smoke` for `connectedReleaseSmokeAndroidTest`; the uid is read with `adb shell pm list packages -U <package>` and a missing package or an empty uid FAILS the step), and fails on any remote address other than the loopback forms of the adb reverse endpoint on port 8443 (R4-9, tightened by R5-7): in `/proc/net/tcp` `0100007F:20FB` and, in `/proc/net/tcp6`, `0000000000000000FFFF00000100007F:20FB` (`::ffff:127.0.0.1`, how a dual-stack Java socket that connects to `127.0.0.1` appears); plain `::1` is NOT allowed any more, because the origin is the IPv4 literal; LISTEN rows (remote address all zero) and rows of other uids are ignored; the filter script has its own unit test with fixture rows for the two allowed forms and for forbidden addresses (`0200A8C0:01BB`, 192.168.0.2:443, and the `::1` row `00000000000000000000000001000000:20FB`), so a false alarm and a missed address are both caught. The sample is taken for the DEBUG (full) run, where the test server log proves that the app does connect: the run FAILS when the sample holds no row at all for the app's uid with an allowed remote form (an empty sample is a failure, not a pass, so a wrong uid or a dead sampler cannot go green), and the filter script has a unit test for the empty case. The `releaseSmoke` run is in airplane mode, has no server and takes no sample; its protection is that no catalogue case runs in it (R5-6). The primary proof is the test server log plus the `SitePolicy` and `CatalogueStore` unit tests, and the report says the sample is supporting evidence |

## 5. What the executor must NOT do

No push to main, no merge, no tag, no release. No keystore, password or signing config, ever. No change to `site/.well-known/assetlinks.json`, `deploy/nginx/*` or the engine. No Capacitor or other framework. No service worker in the app. No `file://`. No network access except the pinned origin. No new permission. No long dashes in docs, comments or commit messages. UI strings stay Italian. Do not split the task to reach a cheaper attempt (README).

## 6. Build pipeline and CI

Existing job `tests` (ubuntu-24.04): unchanged steps; it now also runs the three new Python tests through `scripts/run-tests.sh`.

**Build types** (`android/app/build.gradle.kts`): `debug` (debuggable, catalogue origin the literal `https://127.0.0.1:8443` (R5-7), test CA trusted through `debug-overrides`); `release` (minified, shrunk, real origin, NO signing config, this is what `bundleRelease` builds); `releaseSmoke` (`initWith(release)`, `isDebuggable = true` (R2-3: without it AGP does not instrument it and `connectedReleaseSmokeAndroidTest` cannot attach), `isMinifyEnabled = true` with the same R8 rules as `release`, `applicationIdSuffix ".smoke"`, signed with AGP's own auto-generated debug key through `signingConfigs.getByName("debug")`, origin constant `https://127.0.0.1:8443` with no test CA and no listener, `WEBVIEW_DEBUGGING=false` (3.6), never bundled, never uploaded). Because it is the one debuggable build that is minified, its tests are black box (UI and intents only, no reference to app classes), so R8 renaming cannot break them, while a removed bridge, file chooser override or back callback still fails them.
**Which build the tests use (R2-3):** the Android test APK targets ONE build type per Gradle invocation, set with `testBuildType = (findProperty("sl.testBuildType") ?: "debug") as String` in `android {}`. The debug suite runs as `./gradlew connectedDebugAndroidTest` (default). The smoke suite runs as a separate invocation `./gradlew -Psl.testBuildType=releaseSmoke connectedReleaseSmokeAndroidTest`. They are two steps, never one command line, and the job stops at the first failure. R5-6: the two steps also run DIFFERENT tests, because `src/androidTest/` is on every variant. The split is by PACKAGE and is written in `build.gradle.kts`, not on the command line: `defaultConfig.testInstrumentationRunnerArguments` gets `package = it.sensorlens.app.smoke` when `sl.testBuildType` is `releaseSmoke` and `notPackage = it.sensorlens.app.smoke` otherwise (AndroidJUnitRunner's own filters). So `connectedReleaseSmokeAndroidTest` runs only the black-box `smoke` package (no test CA, no server, airplane mode on) and `connectedDebugAndroidTest` runs only the `full` package, where the catalogue cases that need `https://127.0.0.1:8443` live. `test_android_static` asserts: both package directories exist; no file in `smoke/` imports `it.sensorlens.app.` (except the generated `R` and `BuildConfig` if ever needed, which the test lists by name); nothing in `full/` declares the smoke package; both runner argument forms are in `build.gradle.kts`; the literal `https://127.0.0.1:8443` occurs nowhere under `android/app/src/androidTest/` except in `full/` (R6-3: the scan is limited to `src/androidTest`; `android/app/build.gradle.kts` sets that literal as the debug and `releaseSmoke` origin constant and is not scanned by this rule). In CI each connected step then reads its JUnit XML (`app/build/outputs/androidTest-results/connected/**/*.xml`): the smoke report must hold at least as many test cases as `@Test` methods counted in `smoke/` by the static test and no case outside `it.sensorlens.app.smoke`, and the debug report no case inside it, so a filter that selects nothing (Gradle reports success on zero tests) fails the job. S16 and S19 are written for exactly this arrangement, which resolves the old contradiction: nothing in the repo holds or names a private key (the debug key is created by AGP on the runner), the release AAB stays unsigned, and the R8-minified code is still tested.

**Job `android-build`** (ubuntu-24.04, timeout 30): `actions/checkout`; Android SDK (R2-15): the job installs `platforms;android-36` and the exact `build-tools;<AGP default>` with `sdkmanager` (licenses accepted with `yes | sdkmanager --licenses`; the GitHub runner image is not relied on to carry API 36), pinned in a comment next to the version; `actions/setup-java` (temurin 17); `gradle/actions/wrapper-validation`; `gradle/actions/setup-gradle` (cache read-only off main); `cd android && ./gradlew --no-daemon --warning-mode=fail testReleaseUnitTest lintRelease bundleRelease` (dependency verification on); `sha256sum app/build/outputs/bundle/release/app-release.aab`; check that the bundle is unsigned (`jarsigner -verify` must report no signature); upload artifact `sensorlens-2.5.0-unsigned-aab` with an explicit file list: the AAB, `mapping.txt`, the hash file and `site-manifest.json`. Record JDK, Gradle, AGP, Kotlin and bundletool versions in the job summary.

**Job `android-emulator`** (ubuntu-24.04 with KVM, timeout 45, needs `android-build`), using `reactivecircus/android-emulator-runner` pinned by commit SHA, API 34 x86_64 google_apis:
1. `tests/android/make_test_certs.sh` creates a test CA and a leaf certificate with SAN `DNS:localhost` and `IP:127.0.0.1` in `$RUNNER_TEMP` (R1-9). Android checks the host name after trusting the CA, so the debug origin is the IP literal `https://127.0.0.1:8443` (R5-7) and the certificate carries exactly that name as `IP:127.0.0.1` (`DNS:localhost` stays for host side checks). It is not `localhost` because that resolves to both `127.0.0.1` and `::1`, while the test server and `adb reverse` serve IPv4 only, so a connect that tried `::1` first would be refused with no retry anywhere in the plan; an IP literal makes the app use the one endpoint that exists, and the platform host name check accepts an IP SAN. (The earlier 10.0.2.2 host name, which was neither in the SAN nor a valid network-security domain, is dropped.)
2. `tests/android/catalogue_test_server.py` (new, NOT `tests/v9i/sim_nginx.py`, which sends no `ETag`, no `X-Lenses-State` and no `304`) listens on 127.0.0.1:8443 with that certificate and serves `site/` under the same paths as nginx, with: `ETag` and `If-None-Match` then `304` with the `X-Lenses-*` headers, `X-Lenses-State` values (fresh, updating, error), a mutable catalogue (a marker lens that is not in the page's embedded list), and switchable faults (redirect, 429, wrong shape, short array, truncated image, oversized body, slow response). It writes a request log (path, method, headers) that tests read. Faults are switched through a second listener on a different port that the app cannot reach.
3. `adb reverse tcp:8443 tcp:8443` makes `127.0.0.1:8443` on the emulator reach that server (`adb reverse` works on emulators).
4. The debug build trusts the test CA only through `src/debug/res/xml/network_security_config.xml`: a `<debug-overrides><trust-anchors><certificates src="@raw/test_ca"/></trust-anchors></debug-overrides>` block (debug-overrides attaches the anchor to every connection of a debuggable app, so no domain-config for an IP is needed). The debug file REPLACES the main file for the debug build, so it repeats the main file's hardening (R4-13): `<base-config cleartextTrafficPermitted="false"><trust-anchors><certificates src="system"/></trust-anchors></base-config>` in front of the `debug-overrides` block, and `test_android_static` asserts both files have the same `base-config`. A Gradle task copies `$TEST_CA_PEM` to `app/build/generated/test-ca/res/raw/test_ca.pem` only for `debug`; `release` never sees it (S2).
5. `./gradlew connectedDebugAndroidTest` runs the full emulator suite (7.3).
6. Artifacts (R4-10): a final step with `if: always()` and `actions/upload-artifact` (pinned by SHA) uploads `emulator-evidence`: the catalogue test server request log (`$RUNNER_TEMP/catalogue-requests.log`, path set by the `CATALOGUE_LOG` environment variable of the server), the socket sample file of S23 with the filtered rows, the `connected*AndroidTest` reports and `adb logcat -d`; the same job also uploads `sample-backup.json` with the existing `test-output` artifact. The lead attaches the log to the PR (A6 and the brief's proving artifacts).
7. `./gradlew -Psl.testBuildType=releaseSmoke connectedReleaseSmokeAndroidTest` runs only the `smoke` package, the SMOKE subset (7.3, R5-6), against the R8-minified, debuggable-for-instrumentation `releaseSmoke` build (R1-22, R2-3). The smoke tests do not need the network (the bundled snapshot answers) and airplane mode is switched on for them.
All third party actions are pinned by commit SHA (the existing ones keep their tags). Permissions stay `contents: read`. No secret is used anywhere. If a runner problem (not a test failure) stops the emulator job, the lead re-runs it and never waives it. If it cannot run at all, the lead stops and asks David, because these instrumented checks are what a cloud agent can prove in place of a phone. The signed bundle is never built in CI.

## 7. Tests

### 7.1 Python (in scripts/run-tests.sh, ubuntu-24.04)

- `tests/android/test_android_static.py`: parse `AndroidManifest.xml` and the XML resources with `xml.etree` (no SDK needed). Permissions exactly INTERNET; no `<queries>`; `allowBackup=false`; no `debuggable`; cleartext denied; Safe Browsing meta-data `false`; one exported activity; no intent filter except MAIN/LAUNCHER; FileProvider `exported=false`, `grantUriPermissions=true` and path `cache/shared/`; the four shortcut tabs and labels; `applicationId`, `versionName` equal to `APP_VERSION` in `src/v2/logic.js`, `versionCode` an integer of at least 2 equal to the value written in `docs/play-android-app.md`, `minSdk 24`, `targetSdk 36`, `compileSdk 36` in `app/build.gradle.kts`; S16 and S19 rules; no forbidden dependency names; `.gitignore` lines and the `git check-ignore` checks of 2.1; the debug-only network config is not under `src/main`; `docs/DEPLOY.md` has no unguarded `cp -a site/.` (S22); the `sensorlens-v2-5` allowlist gate of 2.2 (R2-4, R9-4); the component list is MainActivity, the FileProvider and `ShareResultReceiver` (`exported="false"`) and nothing else; both build type blocks for S15 and S19.
- Deploy guard and deploy safety (R3-1, R3-10; v11: ADOPTED from main f85e88c, where WMSE-26 already committed it; WMSE-25 does not add a second guard). Main has `tests/deploy/deploy_guard.py` (docstring "Deploy documentation guard, v9 (WMSE-26; WMSE-25 should adopt it)"), `tests/deploy/test_deploy_text_rule.py`, `tests/deploy/test_deploy_safety.py`, the fixtures `tests/deploy/fixtures/deploy_allowed_lines.txt` and `tests/deploy/fixtures/deploy_lint_exceptions.txt`, and `scripts/check-live-catalogue.py`; both tests already run in `scripts/run-tests.sh`. WMSE-25 creates neither `tests/android/test_deploy_safety.py` nor `tests/android/fixtures/deploy_allowed_lines.txt` (the v10 paths); every mention of those paths in sections 1 to 23 means the `tests/deploy` files. What the guard on main does, and what WMSE-25 keeps unchanged for `docs/DEPLOY.md`: (1) characters: only printable characters, ASCII space and LF; other whitespace, control and format characters fail, and every line must be NFKC-stable. (2) continuations follow bash: a physical line continues only when its last character is an unquoted, unescaped backslash outside a comment; the pieces are joined with one space and the backslash is kept; refused outright are a backslash followed only by spaces, any other unquoted backslash that is not the last character of the line, a comment that ends in a backslash, and the quote cases named in the guard. (3) FULL ORDERED PIN: in each scope (the document outside the marker blocks, the `deploy-site` block, the `deploy-first-install` block) the sequence of non-blank logical lines must equal the allowlist sequence exactly, same lines, same order, same multiplicity; there is no command-word list, no protected-token scan and no Markdown parser, so fences of every language, indented code, inline spans and prose are all pinned alike. (4) the marker blocks must equal the canonical lines. (5) `lint_file()` lints the allowlist itself: per document, `FILE_OPS["docs/DEPLOY.md"]` is the exact ordered list of file-operation lines that may name the site (17 lines in document order, backups and restores included), and the reviewed exceptions of the lint live in `deploy_lint_exceptions.txt` under that document's own header (`[docs/DEPLOY.md]`). (6) a document's check reads only its own sections. The rollback order check in `test_deploy_text_rule.py` reads ALL fences of sections 3 and 4.4 and requires `sw.js`, then the manifest, then `index.html`. `test_deploy_safety.py` part (b) runs the two marker blocks against sentinel files (sentinels unchanged byte for byte and mtime, repository `index.html` and `sw.js` written, `index.html` last, first-install block changes no sentinel) and part (c) tests the compare rule of `scripts/check-live-catalogue.py`. All of this stays as it is.
  WMSE-25 changes, all in the same commit as the `docs/DEPLOY.md` edits of 2.2 and the new `docs/play-android-app.md`: (a) `docs/DEPLOY.md` and its allowlist change only by the five lines of Appendix B (the cache sentence and the next line of 4.3, and the R9-2 and R9-3 sentences); the allowlist is regenerated from Appendix A and differs from main's only in those five entries. (b) `docs/play-android-app.md` (new) is added to `DOCS` in `deploy_guard.py`, as the guard's own comment anticipates ("WMSE-25 adds docs/play-android-app.md in its commit"). It gets its own section `[docs/play-android-app.md]` in the allowlist that lists EVERY non-blank logical line of that document in order (the same full ordered pin), so no line can enter, leave, move or repeat there without an allowlist edit reviewed in the same diff. It gets `FILE_OPS["docs/play-android-app.md"] = []` unless the document names the site and may write, which it must not: the runbook describes build, signing and upload and says "the Digital Asset Links file", pointing to section 4.1 of `docs/DEPLOY.md`; if one of its lines does hit the lint, the executor rewrites that line instead of adding a file-operation line. It gets a `[docs/play-android-app.md]` header in the exceptions file only if the lint needs an exception, each one justified by a comment. The document has no marker blocks, so it has no block sections. (c) `test_deploy_text_rule.py` gains: the new document passes with its allowlist; a line added, removed, moved or repeated in it fails; a header for an unknown document fails; the five changed `docs/DEPLOY.md` lines fail against main's old allowlist entries. (d) `test_deploy_safety.py` part (b) gains the R8-6 assertions that main does not make yet: after the `deploy-site` block a new non-generated file of `site/` is created (`icons/new.png`), a changed one is replaced (`manifest.webmanifest`), an excluded generated file that is absent live stays absent (`resolving-power.json` removed from the temporary docroot before the run) and no new repository photo appears in the live image folders (`lens-img/new.webp` and `cam-img/new.webp` added to the copy of `site/` are not copied); for the first-install block, files that do not exist yet ARE created (`resolving-power.json`, `lens-img/new.webp`, `cam-img/new.webp`) and existing ones are not overwritten. (e) recovery facts (R8-1), new `tests/deploy/test_deploy_recovery_facts.py`, added to `scripts/run-tests.sh`: offline, stdlib, run against the real unit files and updaters of the repository, no network, a proxy set to a dead port: the two unit files `deploy/systemd/sensorlens-catalog.service` and `sensorlens-cameras.service` are `Type=oneshot`, their `ExecStart` has no `--force`, both set `SENSORLENS_CACHE` and the camera unit sets `SENSORLENS_SITE`; the lens updater run with the catalog unit's arguments on a fresh `lenses.json` exits 0, reports `fresh` and leaves the file byte for byte unchanged, and on an old `lenses.json` with an error state younger than 900 s exits 1, reports `error` and leaves the file unchanged; the camera updater run with the camera unit's arguments and `SENSORLENS_SITE` on a `fotocamere.json` younger than 20 hours exits 0 with its "niente da fare" line and leaves the file unchanged, and without `SENSORLENS_SITE` it exits non-zero; and, for R9-3, the camera updater's `LOCK_WAIT` is 45 minutes and the lens `--once` returns at once with state `updating` and exit 0 when the shared lock is held by another process (the test holds the lock itself). A real `systemctl start` cannot run in CI, so that check is HUMAN, done by the lead on the live server: `sudo systemctl start sensorlens-cameras.service` and `sudo systemctl start sensorlens-catalog.service`, then `systemctl status`, `journalctl -n 40` and the before and after compare; the proof kept is that output and the compare exit code. Honest limit, unchanged: the guard is a tripwire on the documentation text and a forcing function for review, not proof against an editor who wants to hide a command; the real protections are part (b), the compare of part (c) and the step 11 compare, and the fact that the lead is the only deployer. Checked on the box for v11: Appendix A with Appendix B passes both main tests with 0 failures (the WMSE-25 extensions above are not written yet; they are executor work).
- `tests/android/test_android_assets.py`: runs `build-android-assets.py --check` and its negative cases (extra file, missing file, modified hash, `sw.js`, `resolving-power.json`, `hero/credits.json`), the size budget, every page reference bundled or routed (3.2), `assetlinks.json` absent from the bundle.
- `tests/android/test_android_web.py`: Playwright Chromium at 390x844 with `?mobile=1`, a local HTTPS origin on its own port, `ANDROID_WEB_PORT` default 8447 (R2-16: `scripts/run-tests.sh` already uses 8765 for `PORT` and 8443 for `TLS_PORT`, and the emulator job's 8443 is on another runner), that serves the bundle files with the shell's exact headers (3.3) and the catalogue routes from `site/`, `bridge-shim.js` added with `add_init_script` and a fake `SensorLensNative` object. Asserts: the 3.6 service worker pass condition (including `new Worker()` refused by the CSP header); 23 mm f/1.8 on APS-C gives 35 mm f/2.8; the four tabs open; a lens added to the kit survives a reload; `Copia JSON` (`data-act="copy-backup"`) puts the backup JSON on the clipboard (Chromium clipboard permission granted in the test) and no `save` message is sent for it; `Salva file` (`data-act="save-backup"`, 3.10) sends exactly one `save` message with `mime` `application/json`, a name matching `sensorlens-corredo-\d{4}-\d{2}-\d{2}\.json` and `b64` that decodes to the text of `#sl2-backup`, and Chromium starts no download of its own (the shim swallowed the click); the backup import accepts a file chosen with `set_input_files` on `#sl2-kit-file` and the sample backup written to `.test-output/sample-backup.json` (the page's own `backupJson()` output from a seeded kit; the lead gives David this file for the recording); an unreadable-kit state triggers `exportUnreadable` and exactly one `save` message with `application/json` and the right bytes; file share and text share send `share` messages; the theme toggle posts a `theme` message with the page's colours; every rejected bridge request resolves or rejects the page promise (no hang); with the bridge absent the page's own fallbacks work; the search form works under `form-action 'none'`; a blocked path returns the right status and `ok === false`; no request leaves the origin (request log); the install invitation does not appear; `env(safe-area-inset-bottom)` is 0 and the tab bar is inside the viewport; light and dark screenshots go to `.test-output/`.
- The dynamic half of the reference test of 3.2 runs here (every request recorded, one named exception list).
- `tests/v2/test_v2_live_catalogue.py` (3.4a) and the website test of the "Salva file" button (3.10) are added to `scripts/run-tests.sh`.
- All existing suites stay green, with only the version edits of 2.2, the data-loading change of 3.4a and the button of 3.10.

### 7.2 JVM unit tests (testReleaseUnitTest)

SitePolicyTest (paths, mime, navigation, tabs, literal origins, status codes), ShareStateTest (pick, dismissal after 500 ms, double resume, R2-6), BridgeValidatorTest (schema, sizes, names including `.`, `..` and dot-only names, mimes, touch gate, theme colour, every error code), CatalogueStoreTest (fake fetcher: network first; 304 served as 200 with the 304's X-Lenses headers; ETag rewrite; validation failures never overwrite, including a `fotocamere.json` with 19 cameras and a `lenses.json` with 99 lenses, and (R4-4) a valid body with an EARLIER `updated_at` than the cached one (rejected, cache kept and served), an equal stamp (accepted, ETag refreshed), a later stamp, a date-only against an offset stamp, and an unparsable stamp (accepted); the `SitePolicyTest` resolve table of 3.5 (R4-2) and the socket filter fixture test of S23 (R4-9); truncated WebP, PNG, JPEG, AVIF; decoded-byte caps with a gzip bomb stand-in; negative cache on 429 and 5xx with the fallback chain answering in its place (cached or bundled copy, never the 429 itself, R2-8); LRU eviction; image order fresh cache, network, stale cache, bundled; snapshot fallback; redirect refusal). `org.json:json` as a test-only dependency, also in the verification metadata.

### 7.3 Emulator tests

**Full suite (`connectedDebugAndroidTest`, API 34; only the `full` package, R5-6).** Cold start shows the calculator with no address bar from the permanent origin. First run offline (test server stopped) shows the bundled snapshot and still calculates. Catalogue path (R1-4, R1-21, R2-1): the test server serves a catalogue with a marker lens ("ZZ Test 50mm", not in the embedded list) and a marker camera. The marker must be found through the VISIBLE phone UI (the Calcola search and the camera list), not through the hidden classic engine, because only the phone UI is what David sees. The marker appears in the same launch after the classic engine's own response (observed by the phone UI), and again after launch 2 with the server stopped (3.4a). A `304` is served as 200 and a changed server catalogue shows after a relaunch (the check David does against the real server); the classic engine's polling of `X-Lenses-State: updating` keeps working. Image route: an uncached image path that also exists in the bundle is requested from the test server on an online launch (request log), and the bundled copy is served when the server is stopped. Redirect, 429, wrong-shape, short-array, truncated and oversized responses leave the cache untouched. `/sw.js` is 404 and the 3.6 condition holds. An external link, a `mailto:` link, an `intent:` link and an `ActivityNotFoundException` stub behave as in S8. Shortcut intents map to tabs and an invalid tab is ignored. One back from home finishes the activity; back from a nested screen returns exactly one step. The file chooser returns a picked JSON through a stubbed SAF result. Save and share requests reach the stubbed activities with the right payload; the "Salva file" button (3.10) sends a create-document intent with `EXTRA_TITLE` matching `sensorlens-corredo-YYYY-MM-DD.json` and type `application/json`, the bytes written to the returned Uri equal the backup text, the toast shows, and the saved file picked through the stubbed open-document restores the kit after `Azzera corredo`; the share intent carries `ClipData` and the read grant. Rejected bridge requests get a reply. The keyboard rule of 3.9: type in the Calcola step 1 search field with the IME shown and assert that the field and the first suggestion are on screen above the IME inset. WebView settings (3.6). Merged permissions through `PackageManager`. A frame from another origin cannot see the bridge. The real anchors of `target="_blank"` in the page behave as in 3.5; Share dismissal keeps the recap open and a real pick closes it (3.7, stubbed chooser, inner `EXTRA_INTENT` checked); a scroll and a tap after the touch listener is installed behave normally (R2-14); the runner's socket sample of S23. The test server log shows only the expected paths, no cookie and no Referer.

**Smoke subset (`connectedReleaseSmokeAndroidTest`, minified; only the `smoke` package, selected by the runner argument in `build.gradle.kts`, R5-6; no catalogue case runs here).** Cold start and one calculation; one `save` request reaching the stubbed create-document activity; one `share` request reaching the stubbed chooser; the file chooser callback; the back callback; the WebView settings. This is what catches R8 removing `ShellBridge`, the file-chooser override or the back callback (R1-22). It is a separate Gradle invocation with `-Psl.testBuildType=releaseSmoke` (6) and its tests are black box.

Known limit: the emulator uses Google's WebView, not the Xiaomi or Samsung build, and cannot prove the Play update path, "Chrome disabled" or the real keyboard on real hardware. That is what the human proof (section 9) is for.

## 8. Play Data safety, privacy page, content declarations

### 8.1 What the app does with data (the facts the answers rest on)

- Stored on the phone only: kit, wishlist, theme, streak, quiz progress, backups (WebView localStorage and IndexedDB). Never sent anywhere by the app. Not in Google backup.
- Network: HTTPS GET of public catalogue files and photos from one host. Safe Browsing is off (3.6), so the app code contacts no third party. No query parameters, no cookies, no account, no identifier, no advertising ID, no device model (fixed user agent `SensorLensApp/2.5.0`), no location, no analytics, no crash reporting, no third party SDK.
- Server side (facts from Homelab, read only, 2026-12-15 14:05, R3-9): the HTTPS vhost's nginx access log `/var/log/nginx/sensorlens.access.log` (error log `sensorlens.error.log`) uses the nginx `combined` format: full client IP (no anonymisation), time, request line with the path, status, bytes, referer and user agent, for every request, as for website visitors; the app's fixed user agent `SensorLensApp/2.5.0` is therefore in it. Retention: `/etc/logrotate.d/nginx` rotates daily with `rotate 14`, `compress` and `delaycompress` and no `maxage`, so the logs cover about 15 days. The port 80 redirects log to the shared `/var/log/nginx/access.log` with the same format and rotation. The origin backend `homelab-web.service` (port 8099) logs each request in the user journal with the proxy address only (not the visitor IP, no user agent); journald has no time limit (`MaxRetentionSec 0`), size bound only. The GoAccess statistics (timer every 15 minutes, GeoIP) read the SensorLens access logs and keep their database in `~/sensorlens-goaccess/db`. STATUS (R6-9; Homelab's report of 2026-12-15, afternoon): the anonymisation David approved on 14:23 is DONE. A filter (`~/sensorlens-goaccess/anon-filter.py`, `run.sh` v3) now passes the logs to GoAccess already anonymised (IPv4 last octet 0, IPv6 last 64 bits 0, home and LAN addresses removed before anonymising so the exclusions still work), so GoAccess no longer sees a full IP; the history was rewritten in place in the active database and in the two backups of 26 November (full IPs before: 3,425, 1,317 and 1,357 fields; after: 0 in all three; the period 13 November to 15 December with 20,267 valid hits and 1,373 unique visitors is unchanged and the report numbers are identical). The pre-anonymisation safety folder `~/sensorlens-goaccess/.pre-anon-20261215/` was deleted with David's explicit OK (14:48) and the old test folder `~/stage-sensorlens-goaccess-20261126/` with his explicit OK (14:53); Homelab found no other copy of visitor IPs. `home-ips.txt` and `exclude-ips.txt` stay and hold only David's own and manually excluded addresses, not visitors'. The nginx logs were not touched: 14 rotations, about 15 days. The journal of `homelab-web.service` (proxy address only) is not part of the decision. The plan does none of this; it only states it as a fact for the privacy page.

### 8.2 Proposed Data safety answers (the lead applies them in Play Console after David approves the wording)

The lead first opens the form submitted on 10 December and reuses its choices for the server log, because the Chrome packaging already declared that case (critic item 6). Proposal:
1. Account creation: not supported. Data deletion request: not applicable (no account, no user-linked data).
2. Collect or share required user data types: keep the server-log declaration of the 10 December form (collected by the developer through the service's access log, not shared with third parties, purpose "App functionality", not used for ads or analytics). The retention is now known (8.1): full IP in the nginx log for about 15 days, in the GoAccess statistics database anonymised (8.1, done), so the lead does NOT tick "no data collected" and keeps the 10 December server-log declaration; David's brief line "data collection: no" describes the app's own behaviour (it stores and sends nothing about the user), and the Data safety form says the rest through the server-log declaration. The Play Console help text on IP addresses in logs is re-read on the day the form is edited. The GoAccess anonymisation changes only the privacy sentence of 8.3 (the server-log declaration stays, because the nginx log still holds full IPs for about 15 days), and the form does not wait on anything (R4-7, R6-9).
3. Shared with third parties: none.
4. Encrypted in transit: yes (HTTPS only, cleartext disabled).
5. Contains ads: no. In-app purchases: no. Independent security review: no. Financial, health and government features: none.
6. App access: all functionality available without login.
7. Content rating and target audience: unchanged from the 10 December answers.
The form is checked against the privacy page before the release is sent for review. If they differ, the page is the one that gets fixed.

### 8.3 Privacy page paragraph (site/privacy-cookie.html, Italian; wording proposed by the executor and reviewed by David at the PR)

Plain Italian, one paragraph headed "App Android" and dated inside the paragraph (the sentence "Ultimo aggiornamento: 25 novembre 2026." stays, R2-10). It says: the Android app keeps kit and preferences only on the phone and excludes them from Google backup; it asks the SensorLens server for the public lens and camera lists and photos with plain HTTPS requests that carry no cookie, account, advertising identifier or personal data; as for every visit, the web server (nginx) logs those requests in the `combined` format with IP address, time, path, status, bytes, referer and user agent (for the app the user agent is `SensorLensApp/2.5.0`), and the origin server behind nginx does not log the user agent (the existing split of `site/privacy-cookie.html` line 94, which `tests/v2/test_v2_logic.py` lines 297 and 298 require: the phrases `nginx`, `user agent`, `server di origine`, `formato combined`, `Cloudflare` and `non lo user agent` must still be in the page, and the new paragraph does not contradict them: Cloudflare may hide the visitor's address behind its node); the nginx logs are rotated daily and kept for about 15 days (the page states no retention today, so this is new and comes from Homelab's read, 8.1); no cookies, no ads, no analytics; the app works offline from the last downloaded copy. One more sentence follows David's decision of 15 December 14:23 to anonymise the IPs in the GoAccess statistics, history included. The condition is SATISFIED (R6-9): Homelab confirmed that the anonymisation, history included, is done (8.1), so there is no publish gate any more; the executor uses exactly this sentence and does not reword it: "Le statistiche del sito, ricavate dagli stessi registri, usano indirizzi IP resi anonimi (l'ultima parte è azzerata), anche per i dati passati." (R4-7) A test in `test_android_static` asserts that the page still contains the six phrases above, the paragraph "App Android", the words "circa 15 giorni" and the user agent `SensorLensApp/2.5.0`. The Play privacy policy URL stays `https://www.sensorlens.it/privacy-cookie.html`, so the website must serve the new paragraph before the release goes to Google review (section 10 order).

## 9. Acceptance criteria and proof

| ID | Criterion | Proof |
|---|---|---|
| A1 | Play accepts the AAB as an update of it.sensorlens.app: same package, same upload certificate, versionCode above 1 | The SHA-256 of the signed AAB's certificate (`keytool -printcert -jarfile`) equals the upload key certificate SHA-256 recorded on 10 December (Play Console, App integrity, App signing, "Upload key certificate"); Play Console shows the release on Internal testing; the phone installs the update from Play (human) |
| A2 | Same app after the update (icon, name), no uninstall | Recording: Play Update button, then open; `adb shell dumpsys package it.sensorlens.app` AFTER the update shows versionCode 2, versionName 2.5.0, and `firstInstallTime` equal to the value in the `before-package-<phone>.txt` file captured BEFORE the update on the same phone (R2-12; without the before file this item cannot be judged); the signer line equals the one before (human) |
| A3 | Works with the Chrome app disabled and System WebView enabled | Recording with Settings showing Chrome disabled; `adb shell dumpsys webviewupdate` shows the provider is Android System WebView, not Chrome (human). If a phone refuses to disable Chrome (HyperOS, One UI), try `adb shell pm disable-user --user 0 com.android.chrome`; if that is refused too, A3 is proven on the other phone, and the refusal is recorded in the PR; the emulator job (API 34 image) is the third witness, it never claims to replace the phone |
| A4 | Works offline | Airplane mode ON before the first launch of 2.5.0: calculator opens, 23 mm f/1.8 on APS-C gives 35 mm f/2.8, four tabs open, a lens added to the kit survives force-close and reopen (human), plus the emulator offline tests |
| A5 | Standalone window | No address bar, Recent Apps shows SensorLens (human recording) |
| A6 | Catalogue comes from the server and updates, as seen in the VISIBLE phone UI (R2-1) | The tests of 3.4a (website and emulator): marker lens and marker camera found through the visible search in the emulator, online and from the cache, with the `304` path served as 200 and `X-SensorLens-Source` `network` then `cache` in the log; embedded list is the fallback in every failure case. The emulator test also covers the in-session path: `X-Lenses-State: updating` with the old body, then a newer body with the marker, shows the marker in the RUNNING app within 20 s with no relaunch (the first poll, 3.4a; the 21 request count is asserted on the website only, test (m)). Human check, with the lead's help on the server side: a catalogue change made on the server appears after the app is closed and opened again (and on the website's phone UI at the next visit); a change shows without a relaunch only when the server reports `updating`, as on the classic page |
| A7 | Back button | One screen back inside the page, leaves from home with ONE press (recording, emulator test) |
| A8 | Backup (copy, save to file, import) and share, as the page really works (3.7, 3.10) | Recording: (1) `Copia JSON` then paste into a notes app shows the backup JSON; (2) `Salva file` opens the Android save dialog with the name `sensorlens-corredo-<today>.json`, save it to Downloads, the toast "File salvato" appears; (3) `Azzera corredo`, then `Importa backup`, pick THAT saved file, the kit is back; (4) import of `sample-backup.json` (the lead gives David the file, from the CI artefact; David puts it in Downloads) through the system file picker; (5) share a result and the share sheet opens (human). CI: website test of the button and the round trip, bridge test (one `save` message with the right name, mime and bytes), emulator test with a stubbed create-document and open-document pair |
| A9 | External link opens the browser | Recording: tap an RCE link with network on and the browser opens; a `mailto:` link opens a mail app (human); emulator intent tests |
| A10 | Theme and bars | Light and dark: status bar area follows the theme, icons readable, tab bar fully above the gesture bar, on both phones (human); web test screenshots |
| A11 | Long-press shortcuts | Recording: long-press the icon, four entries labelled Calcola, Esplora, Corredo, Guida, one opens the right tab (human); emulator intent test |
| A12 | Security controls S1 to S23 | CI jobs green; QA and review reports |
| A13 | Data safety and privacy page consistent | Screenshot of the published Data safety form; privacy page deployed (step 4 of section 10); lead checklist |
| A14 | Only the permitted files changed | Baseline hash diff of `site/` and `git diff --stat` in QA (the diff also shows `src/v2/app.js`, `src/v2/logic.js` and the regenerated `site/index.html`, nothing else in the page); the `sensorlens-v2-5` allowlist gate of 2.2, README.md included (R9-4) |
| A15 | AAB built in CI, unsigned, hash recorded | The CI artefact hash equals the hash David signs from (he downloads the artefact and does not rebuild) |
| A16 | Keyboard | Both phones: in Calcola step 1 the search field and the first suggestion stay visible above the keyboard (recording) |
| A17 | Empty kit on first open is expected, not a failure | The recording starts with the line "the kit is empty on purpose"; v1's kit lives in Chrome's storage for https://www.sensorlens.it and is untouched there; 2.5.0's WebView origin is new (D7). QA does not fail an empty first-run kit |
| A18 | A website deploy never rolls back the live catalogue (R3-10) | `before.json`, `after.json` and the exit code of `check-live-catalogue.py compare` attached to the PR; the dry-run output; `test_deploy_safety` green in CI |

Recording checklist (Xiaomi 13T Pro full; Samsung S26 short repeat of A1 to A4, A7, A10, A11, A16). Say aloud at the start: "il corredo parte vuoto di proposito" (A17).
1. Play Internal testing shows the update; tap Update; About shows 2.5.0.
2. Settings, Apps: Chrome disabled (or the A3 fallback); Android System WebView enabled.
3. Airplane mode ON.
4. Open SensorLens: no address bar; Recent Apps shows SensorLens.
5. 23 mm f/1.8 on APS-C shows 35 mm f/2.8.
6. Open the four tabs.
7. Calcola step 1: tap the search field, keyboard up, field and first suggestion visible (A16).
8. Add a lens to the kit, force-close from Recent Apps, reopen: the lens is still there.
9. Back button inside a screen, then ONE back from home leaves the app.
10. `Copia JSON` and paste in a notes app; `Salva file`, save in Downloads (the name carries today's date, toast "File salvato"); `Azzera corredo`; `Importa backup` with the file just saved, the kit is back; import `sample-backup.json`; share a result.
11. Light and dark theme: bars and tab bar.
12. Long-press the icon shortcuts.
13. Airplane mode OFF, relaunch, tap an RCE link: the browser opens.
14. The online catalogue-change check (A6: change made on the server by the lead, then close the app from the recents list and open it again; the marker lens shows in the search), and one tap on the About privacy row (opens inside the app, Back returns) and on an RCE link (opens the browser).
Keep the clip under 5 minutes and show the cold start of the large page.

## 10. Release steps (who does what)

Order (R1-7): QA and code review read the CI results AND the phone artefacts of an internal-track candidate, so the candidate is built, signed, installed and recorded BEFORE QA and merge. Every step has its inputs from an earlier step. Each uploaded candidate burns a Play versionCode, so the first candidate is versionCode 2 and a later one (after a fix) is 3, 4, and so on, always versionName 2.5.0; the fix commit changes `versionCode` in `android/app/build.gradle.kts` and in `docs/play-android-app.md` (the static test of 7.1 keeps them equal).
1. Executor: branch, commits (section 11), draft PR. CI green on PR head H1: `tests`, `android-build`, `android-emulator`. Lead: baseline and after artefacts (brief), sample backup file, request logs. Nothing is signed or published.
2. Candidate: David downloads the CI artefact `sensorlens-2.5.0-unsigned-aab` for H1 and checks its sha256 against the PR.
3. Privacy page (the GoAccess anonymisation, history included, is done, 8.1; nothing blocks this step except the rest of the order here), separate small step with its own approval by David: the lead copies ONLY `privacy-cookie.html` from H1 to the live docroot (backup of the old file first, `install -m 644`, no other file, no tree copy), and checks `https://www.sensorlens.it/privacy-cookie.html` shows the new paragraph. This must be live before the candidate goes to Play (the Play privacy URL points at it). Rollback: put the backup file back.
4. David signs on his machine (password typed at the prompt, never on the command line, never in chat; Vaultwarden entry "SensorLens upload keystore"): `jarsigner -keystore /home/david/keys/sensorlens-upload.keystore -sigalg SHA256withRSA -digestalg SHA-256 app-release.aab sensorlens`, `jarsigner -verify -verbose -certs app-release.aab`, `keytool -printcert -jarfile app-release.aab` and `sha256sum`. Pass condition: the certificate SHA-256 printed equals the upload key certificate SHA-256 recorded on 10 December (A1). Tool versions go next to the hash in the PR.
5. Lead updates Data safety in Play Console to the answers of 8.2 (David approves the wording first; the form does not wait on Homelab: the nginx retention is already known, 8.1, and the GoAccess anonymisation only affects the privacy sentence of step 3, R4-7) and checks the store listing text: it says the calculator works offline and the catalogue updates when online, and does not claim a from-scratch native app. The Samsung S26 gets v1 from the opt-in link `https://play.google.com/apps/internaltest/4700829915562562559` before step 6, so both phones prove an update. Baseline on each phone BEFORE the update (R2-12), run by David from his workstation with USB debugging on, saved next to the recordings: `adb shell dumpsys package it.sensorlens.app > before-package-<phone>.txt` (versionCode 1, versionName 2.3.0, `firstInstallTime`, signer, granted permissions) and `adb shell dumpsys webviewupdate > before-webview-<phone>.txt`. Step 7 captures the same two commands as the after files, and QA compares them (A2, A3).
6. David uploads the signed AAB as the candidate release on the Internal testing track, with Italian release notes.
7. David and the lead run the recording checklist (section 9) on both phones and collect the artefacts (`proof-package.txt`, `proof-webview.txt`, the recordings, Play Console screenshots), attached to the PR with the candidate's sha256 and H1.
8. QA (fresh judge, xhigh) reads CI, the baseline comparison and the human artefacts, and posts PASS or FAIL. Then the code review round(s). Any commit after QA PASS (a review fix included) returns to CI and QA; if it changes the app, a new candidate (new versionCode) is built, signed and uploaded, and the lead states which checklist items are repeated (default: items 1 to 4, 9, 13 and whatever the commit touches).
9. Lead writes the short non-technical summary to David with the links (green CI, QA PASS, review APPROVE, artefacts). David reads the diff, re-runs the acceptance commands (including the checklist already done) and writes `co-review ok` on the PR.
10. Merge, with David's explicit OK. The lead confirms the merged tree equals the tree of the candidate's head (GitHub compare API: tree sha of the merge commit equals the tree sha of H1), so the shipped bytes are the proved bytes. A tag `v2.5.0` needs a separate OK. No CHANGELOG edit is needed at tag time (2.2).
11. Website, separate approval (this deploy also changes the live phone UI for every visitor, because the page now loads its own catalogue and has the new button, so it happens only after David's merge OK and gets its own before and after check; the 10 December pre-approval "dopo i controlli pubblica senza chiedere a me" covers deploys after checks; the lead still states what it deploys): deploy the merged commit's `site/` with the shared command of `docs/DEPLOY.md` (2.2, R3-1), which EXCLUDES the assetlinks file, `lenses.json`, `fotocamere.json`, `update-status.json`, `resolving-power.json`, `lens-img/` and `cam-img/` and copies `sw.js` then `index.html` last. Procedure: (1) before: `python3 scripts/check-live-catalogue.py snapshot https://www.sensorlens.it > before.json` and copy the five generated files to a backup directory outside the allowlist, and run the `rsync -a -i --dry-run` whose output must list none of the excluded paths; (2) deploy; (3) after: `snapshot` again to `after.json` and `check-live-catalogue.py compare before.json after.json` must exit 0, i.e. every stamp and count named in 7.1 for `lenses.json`, `fotocamere.json` and `update-status.json` must not be smaller (R3-10, R4-6: the fields named in 7.1, not a top-level `count` of `update-status.json`, which does not exist; the nightly updaters may legitimately make them larger); a non-zero result means stop, restore the backed up files and run the recovery of 2.2; (4) check `/sw.js`, the privacy page and `/.well-known/assetlinks.json` (200, unchanged hash). This step does not affect the app. The assetlinks file stays untouched.
Production, closed and open testing tracks are not part of this task.

## 11. Commit order for the executor (one branch)

1. CI pin to ubuntu-24.04, `.gitignore` lines (without the PR #17 pattern), baseline capture notes (run on main plus this one change).
2. Version edit (`logic.js`, regenerated `index.html`, `sw.js`, privacy page, CHANGELOG heading, README) and every version and cache-name assertion in 2.2. Existing suite green.
2a. Page: data loading of 3.4a (`src/v2/app.js`, regeneration, `tests/v2/test_v2_live_catalogue.py`) in its own commit.
2b. Page: the "Salva file" button of 3.10 (`src/v2/app.js`, regeneration, `tests/v2/test_v2_backup_file.py`) in its own commit. Each of 2a and 2b leaves the whole suite green.
3. `scripts/build-android-assets.py` and `tests/android/test_android_assets.py`.
4. Gradle project, manifest, resources, `SitePolicy`, `SitePathHandler`, `CatalogueStore`, `HttpFetcher`, unit tests.
5. `MainActivity`, `WebViewGate`, `ShellBridge` (including the toast after a save), `BridgeValidator`, `bridge-shim.js`, `test_android_static.py`, `test_android_web.py`.
6. `catalogue_test_server.py`, `make_test_certs.sh`, CI jobs and emulator tests.
7. Docs: `docs/play-android-app.md`, `docs/play-store-twa.md`, `docs/DEPLOY.md` (2.2), README, CHANGELOG, plan files.
Commit messages are English with no long dashes. Any commit after QA PASS goes back through CI, QA and review.

## 12. Rollback

- Before release: close the draft PR. Nothing else changed. The website at www.sensorlens.it is unaffected until David's merge OK and the separate website deploy (step 11 of section 10).
- After release 2 on Internal testing: Play cannot go back to a lower versionCode. Fix forward: build the corrected commit as versionCode 3, or stop the internal release in Play Console. Restoring the Chrome TWA would also be a new versionCode 3 build from the PR #17 recipe (still open), and it needs the live assetlinks file to stay as it is today, which is why that file is never touched here.
- Website side: the privacy paragraph is reverted by putting back the backup of `privacy-cookie.html` taken in step 3 of section 10; the page (version, catalogue loading, "Salva file" button) and the cache name by redeploying the previous `site/` files (index.html, sw.js), always excluding assetlinks. The lead takes a backup of the live `index.html` and `sw.js` before the step 11 deploy. The service worker cache rename is safe both ways (README: activation deletes older caches).

## 13. Risks the plan reviewer should attack

1. Whether `addDocumentStartJavaScript` and `addWebMessageListener` exist on every WebView the two phones and Android 7 devices with a modern WebView ship. The gate screen covers absence; the emulator and the phones prove presence.
2. `webView.canGoBack()` against the page's `history.pushState` depth bookkeeping (`src/v2/app.js` lines 451, 4521, 7247, 11077): no double step and no exit from a nested screen.
3. Keyboard behavior with a resized WebView (3.9): the `.kb` class probably never toggles; the rule is that the field stays visible. Phones decide (A16).
4. Cold start time of the 1.9 MB single-file page in WebView (visible in the recording).
5. Server rate limit (15 requests per second, burst 50) against a first online launch that now requests the 330 bundled image paths too (3.4) plus the photos the user scrolls to: concurrency 6 and negative caching are the mitigation; watch for 429 in the emulator log.
6. Data safety versus the confirmed `data collection: no` line (brief note): the app collects nothing itself, the server log is the open point; the plan keeps the Play declaration conservative.
7. HyperOS (Xiaomi) and One UI (Samsung) may restrict disabling Chrome or changing the WebView implementation: A3 has an adb path and a two-phone fallback.
8. R8 minification breaking WebView callbacks: covered by the `releaseSmoke` job (section 6).
9. The Gradle wrapper jar is a binary in git: mitigated by wrapper-validation and the pinned distribution checksum.
10. `site/index.html` is a 1.9 MB single file. Any page edit beyond the version string, the cache bump and the privacy paragraph is outside this plan unless it is the data loading of 3.4a or the backup button of 3.10 in `src/v2/app.js` (David's decisions of 13:51 and 13:52).
11. Each candidate upload burns a versionCode (section 10); a review that finds a problem after the first recording costs a second recording of part of the checklist.
12. (R2-1) Variant A (3.4a): the live phone UI changes for website visitors too. Attack the state re-resolution on refresh (open sheets, kit entries missing from the new list), the offline service worker case, and the byte-for-byte regeneration procedure.
13. (R2-6) The share result state machine (pick receiver, 500 ms dismissal grace) against OEM choosers that may not call the IntentSender at all; the fallback is that a real share leaves the recap open, which is harmless, and the emulator test covers the stub only.
14. (R2-2) `onCreateWindow` with `hitTestResult` on a link inside a shadow-free page: a click handled by script (`window.open` after an await) has no gesture or no usable hit result and is dropped by design; the page does not do this today.
15. (R3-1) The deploy procedure: whether the shared rsync block, its dry run, the backup of the generated files and the before and after compare really make it impossible for a deploy of `site/` to move the live catalogue backward, and whether `test_deploy_safety` would catch a future edit of `docs/DEPLOY.md` that re-introduces `cp -a site/.`.
16. (R3-2, R3-11) The idle definition of 3.4a: a list of `S` fields that must stay in step with the page as it evolves; a missed overlay field would let a refresh run under an open overlay.
17. `debug-overrides` and `adb reverse` are the test-origin mechanism; if `adb reverse` misbehaves on the CI emulator the fallback is the emulator alias `10.0.2.2` with the certificate SAN extended by `IP:10.0.2.2` and the host in the debug config changed accordingly, decided by the executor and noted in the PR.
18. (R4-1) The idle predicate of 3.4a now reads only what is on screen and leaves out `S.detailU`, `S.olU` and `S.exifDraft` on purpose; attack whether any screen outside `S.sheet`, `S.quiz`, `S.success`, `S.recap`, `S.shareText`, `S.holdAsk`, the EXIF match sub screen and Calcola steps 2 and 3 can still lose state when a refresh re-renders.
19. (R4-2) The detached URL transport WebView of 3.5: whether a JavaScript-off, network-blocked, never attached WebView that only records a URL is acceptable next to S8, and whether the resolve step plus `SitePolicy.navigation` leaves any scheme or host reachable that should be DROP.
20. (R4-8, R4-9) The deploy guard allowlist (`INSTALL_ALLOW` plus the `.well-known` destination rule and the known-bad fixture) and the loopback socket filter of S23: whether a command or an address form can pass that should fail.
21. (R5-1, R5-5) The deny-by-default guard of 7.1 (a): whether any command form that writes a protected path (a redirect, an editor, `python3`, `rsync` with a different argument order, a here-doc, a `-t` option on `cp`) can still pass as read-only, backup or marker block, and whether the known-good fixture is too narrow for the real `docs/DEPLOY.md`.
22. (R5-6) The package split of the instrumented tests: whether the runner arguments in `build.gradle.kts` really select the smoke package for `releaseSmoke` and exclude it for `debug`, and whether the JUnit XML count check catches a filter that selects nothing.
23. (R5-2, R5-3, R5-4) The apply path of 3.4a: the immediate apply after the fetch, the two pending slots and the hand ring terms of the idle predicate; attack any screen where an immediate re-render loses input.
24. (R7-1, R7-2, R7-6, R8-2, R8-4, R8-6) The whole-file exact-line allowlist guard of 7.1 (a): whether a protected token can be written in a form the case-insensitive substring match misses, whether any line outside the allowlist can still write under the docroot, whether the scoping of marker block entries holds, and whether every entry of Appendix B is something an operator should run or read.
25. (R7-4, R7-5, R7-8) The one-engine design of 3.4a: the `window.fetch` observer in `BOOT` against the classic `liveFetch`, `camLive` and the service worker (ordering before `app.js`, the clone, the ETag skip, the exact request counts, the hidden-page rule), and whether anything still makes the phone UI request the files itself.
26. (R6-6) The SitePolicy host equality rules and the table rows of 3.5, against `URI.resolve` edge cases (userinfo, ports, trailing dot, scheme-relative, backslashes, encoded characters).
27. (R7-7, R8-1) The recovery text of Appendix A (two `systemctl start` lines of the existing units, no raw updater command) against the unit files, the lens updater `maybe_refresh` and the camera updater skip rule at `ddb62d3`, and whether any sentence of the rewritten `docs/DEPLOY.md` still tells an operator to copy a generated file.

## 14. Items only David can decide (none blocks plan review)

Decided (see section 17): catalogue delivery is variant A, and the "Salva file" button is in scope.
Answered by David on 2026-12-15 (relayed by the lead):
- The catalogue origin is `https://www.sensorlens.it` (his answer 2 was "sì"). Changing it later needs a new app version.
- The four human-only brief lines are written by David verbatim (14:01) and sit in the brief; they stay there.
- The Samsung S26 gets v1 from the internal test link first ("ok lo farò"), his action; it is still to be done before the candidate goes out.
- nginx log retention: not known by David; Homelab read it (8.1): full IP, about 15 days.
Open, decided by David only:
- Nothing is open about the GoAccess database any more: David approved anonymising its IPs, history included (15 December 14:23), Homelab did it and deleted the two folders with full IPs with David's OK (14:48 and 14:53), so 8.3 carries the sentence as a fact and step 3 of section 10 has no gate (R6-9). The journal of `homelab-web.service` (proxy address only, no expiry) is not part of that decision and the plan does not change it.
New, product level, not blocking:
- Optional: make main's `assetlinks.json` equal to the live file so a deploy from main can never break v1. Not done here (decision D5: leave it untouched); the plan instead changes the deploy documentation and adds a test.
Later, as usual: his `co-review ok` on the PR, and the separate merge, tag and release approvals. Wording of the privacy paragraph and the Data safety answers at PR time.


## 15. Response to plan review R1

Report: `/workspace/wmse-notes/planreview-wmse25-r1-report.md`. Every finding was checked against main by raw reads before the edit. Rejected: none.

- R1-1 (high): confirmed. Added the CHANGELOG `## [2.4.0]` heading now (`tests/v2/test_v2_logic.py` lines 273 to 289 read the first numeric heading) and listed all 11 test files with the `sensorlens-v2-4` literal plus lines, plus a grep gate in QA and in `test_android_static` (2.2, 7.1).
- R1-2 (high): confirmed. One handler order: catalogue routes first, then bundled-only, then deny (section 1 picture, 3.3 table).
- R1-3 (high): confirmed (`copy-backup` is clipboard only; blob anchors only in `exportUnreadable` and two share fallbacks). 3.7 names the real hooks, redefines A8 and the web test, and asks David the product question in 14. Superseded on 2026-12-15 at 13:51: David asked for the "Salva file" button (3.10, section 17).
- R1-4 (high): confirmed (page requires `r.ok`, origin returns 304 with an empty body). 3.4: the store never hands a 304 to the page, serves the stored body as 200 with the 304's X-Lenses headers; JVM and emulator tests.
- R1-5 (high): confirmed (`img_key` is sha256 of the source URL). 3.4 images: fresh cache, network, stale cache, bundled, 404; first online launch requests uncached paths from the server; 30 day revalidation.
- R1-6 (high): resolved with one mechanism: release has no signing config and stays unsigned; a `releaseSmoke` build type uses AGP's auto debug key; S16, S19, S20 and section 6 rewritten to agree; no throwaway key and no signed file is uploaded.
- R1-7 (high): section 10 reordered: CI, candidate sign and upload, privacy-only deploy (separate approval), recording, QA on artefacts, review, co-review, merge with tree check, website deploy last.
- R1-8 (high): decided `startActivity` plus exception handling, no `resolveActivity`, so no `<queries>`; static test asserts none (3.5, S8).
- R1-9 (high): origin `https://localhost:8443` through `adb reverse`, certificate SAN `DNS:localhost` and `IP:127.0.0.1`, trust attached by `debug-overrides` (section 6); fallback in risk 12.
- R1-10 (medium): camera rule is 20 or more (verified line 4895), lens rule 100 or more; truncation defined per format; caps count decoded bytes (3.4).
- R1-11 (medium): Safe Browsing off, meta-data and setting, `8.1` states no third party contact (3.6).
- R1-12 (medium): the literal header is authoritative, differs from nginx in four named places, must be on HTML responses, test refuses Worker and register under it (3.3).
- R1-13 (medium): one colour source (the page's #F4F1FA and #12142C); manifest colours only for the icon; no `setStatusBarColor`; inset controller and contrast flags named (3.9).
- R1-14 (medium): `adjustResize` plus IME inset applied once; consequence for `.kb` stated; behavioral rule, test and A16; fallback named (3.9).
- R1-15 (medium): callback stays enabled; `goBack()` else `finish()` (3.9).
- R1-16 (medium): every rejection replies `{id, ok:false, error}` with codes; shim timeout 30 s (3.7).
- R1-17 (medium): `docs/DEPLOY.md` sections 1.1, 4.1 and 4.3 changed to an rsync with exclusion, static test S22, lead deploy rule in step 11 (2.2, section 10).
- R1-18 (medium): six-argument `WebResourceResponse` with real status codes and a plain body; tests assert status and `ok` (3.3, S21).
- R1-19 (medium): `grantUriPermissions="true"` stated, static test and emulator intent check (3.7, S13).
- R1-20 (medium): fallback chain (404, delete, register override, ServiceWorkerClient) and the pass condition rewritten (3.6).
- R1-21 (medium): new `catalogue_test_server.py` with ETag, 304, X-Lenses-State and faults; marker lens test proves cached catalogue rather than embedded (section 6, 7.3).
- R1-22 (medium): `releaseSmoke` build and `connectedReleaseSmokeAndroidTest` cover save, share, file chooser, back and settings on the minified code (section 6, 7.3).
- R1-23 (medium): checklist gained the keyboard step, the Chrome fallback path (A3) and the explicit "kit empty on purpose" statement (A17), with QA told not to fail it (section 9).
- R1-24 (low): applied, PR #17's `/android/*` pattern is not copied; `git check-ignore` test (2.1).
- R1-25 (low): applied, "Dalla versione 2.3.0" and the `src/README.md` and `build_v2.py` docstring stay (2.2).
- R1-26 (low): applied, labels are the page's: Calcola, Esplora, Corredo, Guida, long label "Il mio corredo" (3.8).
- R1-27 (low): applied, the pass condition is the upload certificate SHA-256 recorded on 10 December (A1, step 4); the "probably 4E:B6" remark is removed.
- R1-28 (low): confirmed (no reference in `site/index.html`); `resolving-power.json` and `hero/credits.json` are no longer bundled or routed (3.2, 3.3).

## 16. Response to plan review R2

Report: `/workspace/wmse-notes/planreview-wmse25-r2-report.md`. Every finding was checked against main by raw reads before the edit. Rejected: none.

- R2-1 (high, product decision): confirmed. Verified on main: `src/v2/app.js` has no `fetch` and reads only the embedded `#lensdb` and `#camdb` (lines 4203 to 4211); only the hidden classic engine fetches the JSON, and its result never reaches the phone UI. So a shell that serves the server JSON does not make D6 true. v3 wrote three alternatives; David decided variant A on 2026-12-15 at 13:52, so v4 keeps only A in section 3.4a (the page loads its own catalogue, embedded copy as fallback) and drops the other two. Sections 1, 2.2, 3.4, 7, 9, 10, 13 and 14 were aligned. See section 17.
- R2-2 (high): confirmed (`target="_blank"` at lines 1731, 1813, 1872, 2223, 2339, 2535, 2536, 2795). 3.5 now uses `setSupportMultipleWindows(true)` plus `onCreateWindow` (user gesture, URL from `hitTestResult`, `SitePolicy.navigation`, no second WebView), 3.6 updated, S8 and the emulator test click the real anchors.
- R2-3 (high): confirmed. `releaseSmoke` is now `isDebuggable = true`; the test build type is chosen per Gradle invocation (`-Psl.testBuildType=releaseSmoke`), two separate steps; tests are black box. Section 6, 7.3, S19.
- R2-4 (medium): confirmed (`tests/v9j/test_v9j_pwa.py` seeds and deletes the old cache name). The grep gate is now an allowlist of those exact lines (2.2, 7.1, A14).
- R2-5 (medium): confirmed (lines 57, 64, 74, 76 to 80). 3.2 reference test now has a static half limited to loadable references with named ignores and a dynamic half that records every request.
- R2-6 (medium): confirmed (`shareRecapOut` lines 4106 to 4121, `closeShare` 4046). 3.7: the share promise resolves on a real pick (IntentSender to a non-exported receiver), rejects with `AbortError` after a dismissal; new component allowed by name in S13; JVM and emulator tests.
- R2-7 (medium): confirmed. Grant, `ClipData` and `EXTRA_STREAM` are on the inner `ACTION_SEND` and the wrapper; the test reads `EXTRA_INTENT` (3.7, S13).
- R2-8 (medium): confirmed. 3.4: a 429 or 5xx is never passed to the page, the fallback chain answers; 7.2 test.
- R2-9 (medium): confirmed. History is never cleared; shortcuts while running rebuild the WebView (3.9).
- R2-10 (medium): confirmed (`tests/v9l/test_v9l.py` line 134). The sentence "Ultimo aggiornamento: 25 novembre 2026." stays; the new paragraph carries its own date (2.2).
- R2-11 (medium): confirmed. S23 sampling is done by the runner with `adb shell`, filtered by the app uid, allowed endpoint 127.0.0.1:8443, empty sample defined as pass for that instant, supporting evidence only.
- R2-12 (medium): confirmed. Step 5 of section 10 and A2 add the pre-update `dumpsys package` and `dumpsys webviewupdate` files on both phones.
- R2-13 (low): applied, names `.`, `..` and dot-only names replaced by a default (3.7, 7.2).
- R2-14 (low): applied, the touch listener returns false, with an emulator test (3.7, 7.3).
- R2-15 (low): applied, the job installs `platforms;android-36` and the matching build-tools (6).
- R2-16 (low): applied, `test_android_web` uses its own port `ANDROID_WEB_PORT` default 8447 (7.1).
- R2-17 (low): applied, a dedicated `WEBVIEW_DEBUGGING` build config field, true for `debug` only (3.6, S15).

## 17. Decisions after R2

Both decisions are David's, given in chat on 2026-12-15 (Europe/Rome) and relayed by the lead. The wording of the plan follows them, nothing else is assumed.
- 13:51, "aggiungi Salva file." David asked for a `Salva file` button next to `Copia JSON` in the backup sheet. Effect: new section 3.10, the `save` message wording in 3.7, A8, recording checklist item 10, the website and emulator tests, and page scope in 2.2. The earlier open question "Salva file yes or no" is closed.
- 13:52, "A": the page loads the catalogue from the server, on the website too (answer to "Catalogo: A o B?", option A: "la pagina carica il catalogo dal server, anche sul sito"). Effect: section 3.4a keeps only variant A; the page now fetches `lenses.json` and `fotocamere.json` itself; the website's phone UI becomes live; `site/index.html` is regenerated through `src/v2/build_v2.py`; `site/sw.js` needs no new rule (checked against main) and only gets the version and cache name; the website deploy happens only after David's merge OK. Variants B and C are removed from the plan and the brief.
- Review: the added scope (3.4a, 3.10) has not been seen by a plan reviewer yet; it goes to plan review R3 before any executor is launched.

## 18. Response to plan review R3

Report: `/workspace/wmse-notes/planreview-wmse25-r3-report.md`. Every finding was checked against main by raw reads before the edit. Rejected: none.

- R3-1 (critical): confirmed. Repo `site/lenses.json` is 2026-11-10 with 1823 lenses, `site/fotocamere.json` 2026-11-18 with 312 cameras, `site/update-status.json` has photos count 18 and a test note; `LensUpdater.age()` is the file mtime and the state is fresh for 36 hours (`sensorlens_web_server.py` lines 60, 463 to 465, 487 to 508), so a copied November file would hide the December catalogue; nginx serves `lens-img/` and `cam-img/` as immutable for a year. Step 11 and `docs/DEPLOY.md` now use one shared rsync block that excludes `/lenses.json`, `/fotocamere.json`, `/update-status.json`, `/resolving-power.json`, `/lens-img/`, `/cam-img/` and `/.well-known/` (2.2, 10); `tests/android/test_deploy_safety.py` checks the text of the docs and RUNS the block against sentinel files (S22, 7.1). Recovery steps written (2.2). Also see the answer about the current `docs/DEPLOY.md` in the report to the lead.
- R3-2 (high): confirmed (`detailSheet` keys off `S.detailU`, lines 1787 to 1790; `render()` restores scroll only with `S.holdScroll`, lines 2583 to 2631). One behaviour only: apply is deferred until `catalogueIdle()`, defined field by field; an open sheet is never touched; `S.holdScroll = true` before the apply render (3.4a).
- R3-3 (high): confirmed (`lensByU` and `camById` are declared at lines 61 to 66 and filled without clearing at lines 4211 to 4218). `ingest()` now builds new objects and replaces all four variables (3.4a).
- R3-4 (high): confirmed (the shim bullet said the promise resolves when the sheet opens). Rewritten to the pick or `AbortError` semantics of 3.7.
- R3-5 (high): confirmed. `3.8` now allows the single non-exported `ShareResultReceiver`; `2.3` lists `ShareResultReceiver.kt` and the new test and script; `7.1` already named the component.
- R3-6 (medium): confirmed (`liveApply` lines 3393 to 3397, `camLive` lines 4892 to 4898). Per-file accept rules, `Date.parse` comparison, the classic skip rules (lens: stamp string and count; camera: stamp string) written into 3.4a with the reason.
- R3-7 (medium): confirmed (line 4212 filter, `camById` id pattern). Fixtures define complete lens and camera entries including `st: "ok"`, `sw`, `sh`, kebab `id` and a relative `img` (3.4a, app test).
- R3-8 (medium): confirmed (`tests/v9j/test_v9j_pwa.py` line 148 ends with `any(k.startswith("sensorlens-v2-4-") ...)`). The edit and the allowlist patterns are named in 2.2.
- R3-9 (medium): confirmed (`site/privacy-cookie.html` line 94 states no retention; `tests/v2/test_v2_logic.py` lines 297 and 298 require the six phrases). 8.1, 8.2 and 8.3 use Homelab's facts (full IP, `combined` format with user agent, logrotate daily `rotate 14` about 15 days, GoAccess database with no expiry), keep the nginx versus origin split, and leave the GoAccess cap to David with two ready sentences; the page is not published until he chooses.
- R3-10 (medium): confirmed. `scripts/check-live-catalogue.py` snapshot and compare, step 11, A18, S22 and `test_deploy_safety`: the compare fails when `updated_at` or a count goes backward.
- R3-11 (medium): confirmed. The website test asserts the one behaviour of R3-2 and that a removed id is gone from the maps (observable: search, kit list, "Obiettivo non trovato") while storage keeps it byte for byte.
- R3-12 (low): applied, `getMonth() + 1` (3.10).
- R3-13 (low): confirmed (`docs/COOKIE-AUDIT.md` line 64). The line is updated and `docs/` joins the grep gate for non-historical mentions (2.2).
- R3-14 (low): applied, `requestIdleCallback` with a `setTimeout` 200 ms fallback (3.4a).
- R3-15 (low): confirmed (`tests/v2/test_v2_mobile.py` line 1565). The new `sw.js` line 1 comment says `(2.4.0)` and avoids `(2.2.0)` (2.2).

## 19. Response to plan review R4

Fresh grok-4.7 xhigh judge, CHANGES REQUESTED on v5, findings R4-1 to R4-15. All claims were checked against raw downloads of theDavidCoen/sensorlens main on 2026-12-15 (no clone). The full report is in `/workspace/wmse-notes/planreview-wmse25-r4-report.md`. R4-2, R4-8 and R4-9 are security-sensitive and stay in the fix bar every round.

- R4-1 (high): confirmed (`S.detailU` is set at lines 3487 and 3498 and never cleared, `S.olU` at 3505, `S.exifDraft` at 3886; `closeSheet()` line 3235 goes through `history.back()` and the `popstate` handler at lines 4285 to 4314 resets only tab, step, sheet, sub, guide and quiz). Chosen remedy (of the two the report offers): the predicate reads real on-screen state and no longer tests the stale fields, which are read only while their own sheet is shown (3.4a). New definition: `!S.sheet`, `!S.quiz`, `!S.success`, `!S.recap`, `!S.shareText`, `!S.holdAsk`, `S.sub !== "match"` and not Calcola step 2 or 3. Test (d) gets a second pass (sheet opened and closed before the refresh, OpticalLimits and EXIF closed with Back) and attack item 18 added.
- R4-2 (medium, security): confirmed (the About privacy row is `<a href="privacy-cookie.html" target="_blank">`, `src/v2/app.js` lines 37 and 2536). 3.5 now reads the hit test first and, for a null or blank `extra`, uses a detached, JavaScript-off, network-blocked, bridge-less transport WebView that only records the first URL (destroyed within 2 seconds, one at a time), resolves any URL against `https://appassets.androidplatform.net/` with `URI.resolve` and then applies `SitePolicy.navigation`. Table test, emulator tests for the relative row, `window.open` with relative, absolute, `javascript:` and no gesture. S8 wording adjusted. Attack item 19 added.
- R4-3 (medium): confirmed (`boot()` keeps only the lens and camera arrays; the wrapper stamps are at `site/index.html` lines 2850 and 4583). `ingest()` is split into `ingestLenses` and `ingestCameras`, each recording `catMeta.lens/cam = { upd, n }` (stamp and the unfiltered array length); `boot()` fills them from the embedded wrappers and every apply moves them forward; the skip and older-stamp rules compare against `catMeta`. Test (c) extended.
- R4-4 (medium): confirmed (classic `liveApply` lines 3393 to 3397 has the older-stamp rule that the shell lacked). `CatalogueStore` rejects a body whose parsable `updated_at` is earlier than the cached body's, equal or later accepted, unparsable accepted, as a failed response (3.4, S18); JVM test cases added in 7.2 and S18.
- R4-5 (medium): confirmed (the block contains `sudo` and `--chown=<SERVICE_USER>:<SERVICE_USER>`). 7.1 (b) names the only two rewrites (remove `sudo ` and that one argument, substitute `<DOCROOT>`), fails on any leftover `<...>` and runs with `bash -euo pipefail` in a temporary directory.
- R4-6 (medium): confirmed (`update-status.json` has `catalog.count`, `photos.count`, `resolving_power.matched` and no top-level `count`). 7.1 (c), step 11 and the script description list the exact fields per file, the null and missing rules, and fixtures from the repo files.
- R4-7 (medium): confirmed. Step 5 no longer waits on the nginx question (known, 8.1); the GoAccess decision is now David's (15 December 14:23, history included, confirmed again), Homelab's confirmation is pending and gates only the privacy page (step 3, 8.3 sentence rewritten, 8.1, 8.2 and 14 updated). I replaced the two option sentences by the single anonymisation sentence and kept the rule that the executor stops if Homelab cannot do the history.
- R4-8 (medium, security): confirmed (`docs/DEPLOY.md` lines 206 to 208 are a single-file `install` of `site/.well-known/assetlinks.json`, outside the forbidden patterns). Both commands are deleted from 4.1 (live file written by hand from the Play Console fingerprints, never from `site/`); the guard now has an explicit `INSTALL_ALLOW` (four files), a rule that any destination containing `.well-known` or any source under `site/.well-known/` fails, continuation and `sudo` normalisation, and the current lines as a known-bad fixture the guard must reject. Attack item 20 added.
- R4-9 (medium, security): confirmed (`localhost` can connect over `::1`, shown in `/proc/net/tcp6`). S23 allows exactly the three loopback forms (`0100007F:20FB`, `::1` and `::ffff:127.0.0.1` with port 8443), ignores LISTEN rows and other uids, and the filter script has a fixture unit test including a forbidden address.
- R4-10 (medium): confirmed. Section 6 emulator job item 6 uploads `emulator-evidence` with `if: always()`: catalogue server request log, S23 socket sample, instrumentation reports and logcat; the lead attaches the log to the PR.
- R4-11 (low): confirmed (`push()` line 455 and `replaceNav()` line 458 use two arguments, the second is the title). 3.1 corrected, a page test asserts `location.search` after a tab change and Back.
- R4-12 (low): confirmed (`lensByU` and `camById` are `Object.create(null)`, lines 65 and 66; `currentLens()` line 548 reads by bracket). The new objects are created the same way, `__proto__` still rejected (3.4a).
- R4-13 (low): confirmed. The debug `network_security_config.xml` repeats the main `base-config` (cleartext off, system anchors), and `test_android_static` asserts both files have the same `base-config` (section 6).
- R4-14 (low): confirmed. The `sensorlens-v2-4` gate in `docs/` uses an exact allowlist of `(file, regular expression)` pairs: the 4.3 line of `docs/DEPLOY.md` (new text "The service worker cache for 2.4.0 is ..." then "Older releases used ...") and `docs/COOKIE-AUDIT.md` line 64; any other `docs/` line with the literal fails (2.2).
- R4-15 (low): confirmed (`shareText` and `shareImage` fall back to text, `shareRecapOut` closes the recap on a plain error). 3.7 says so and the emulator test asserts both.

Findings disputed: none. For R4-1 the report offers two remedies; I chose the predicate on real state because it changes only `catalogueIdle()` and needs no new code in the sheet close path.

## 20. Response to plan review R5

Fresh grok-4.7 xhigh judge (main at `ddb62d3`), CHANGES REQUESTED on v6, findings R5-1 to R5-10. All code claims were checked against raw downloads of theDavidCoen/sensorlens main on 2026-12-15 (no clone). The full report is in `/workspace/wmse-notes/planreview-wmse25-r5-report.md`. R5-1 and R5-5 are security-sensitive and stay in the fix bar every round.

- R5-1 (high, security): confirmed (the hand edit example `sudo tee` would fail the R4-8 rule that any `tee` naming `.well-known` fails). Chosen: `docs/DEPLOY.md` 4.1 gives NO writing command for the live file; it explains the manual edit in prose, shows the JSON (package name, relation, the two Play fingerprints) as a `json` block that the guard does not treat as shell, keeps the backup command and the read-only `curl` check. The guard now is deny by default (7.1 (a)), with known-bad fixtures including today's `install` lines 206 to 208 and a known-good fixture of the rewritten text, so the test passes the rewritten docs and fails the current line (2.2 (3)).
- R5-2 (high): confirmed (`boot()` ends with `render()` at line 4316 and nothing re-rendered after the fetch). After a valid fetch `applyPending()` applies at once when `catalogueIdle()` is true (one `render()` with `holdScroll`) and otherwise leaves the slots for `render()`'s tail. A response after typing in search or a tab change is applied at once. Test (a) now covers the plain startup path and both delayed cases (3.4a).
- R5-3 (medium): confirmed (`S.handOpen` line 79 and 964, `handDrag` line 794 and 1122, inputs at 3849 to 3855, panel at 996 to 1008). The predicate adds `!S.handOpen`, `handDrag === null` and no focused hand input, and the executor lists every input the page renders; new test (l).
- R5-4 (medium): confirmed. Two pending slots, `pendingLens` and `pendingCam`, applied together by the next idle render; test (b) gets the two good files case.
- R5-5 (medium, security): confirmed. The deny-by-default rule fails any shell command line naming a protected path (`.well-known`, `assetlinks.json`, the three catalogue files, `resolving-power.json`, both image directories) outside the two marker blocks unless it is read-only or a backup from the docroot; this covers `cat`, `dd`, `>`, `>>`, `sed -i`, `python3` and the rest; the first-install seed gets its own marker block that rule (b) runs against the sentinels. Fixtures for each form.
- R5-6 (high): confirmed (one `androidTest` tree on every variant). Tests split into packages `it.sensorlens.app.smoke` (black box) and `it.sensorlens.app.full`; `build.gradle.kts` sets the AndroidJUnitRunner `package` filter for `releaseSmoke` and `notPackage` for debug; static checks on the split and a CI check of the JUnit XML (count at least the number of `@Test` methods, no case outside the package) so a filter that selects nothing fails. Sections 2.3, 6 (steps and 7), 7.3 and the brief updated.
- R5-7 (medium): confirmed (nothing served `::1`). Of the two options I took the explicit IP: the debug origin is `https://127.0.0.1:8443` (certificate `IP:127.0.0.1`, `adb reverse tcp:8443` unchanged). S23 now allows only the IPv4 row and the IPv4-mapped row in tcp6, `::1` is no longer allowed (this tightens R4-9), and the fixture test has `::1` as a forbidden address. Same network boundary, smaller.
- R5-8 (low): confirmed. Header now says v7 and waits on R6.
- R5-9 (low): confirmed (`build_v2.py` lines 79 and 80). Test (i) now says the hostile strings stay in fixtures and test files, never in `src/v2`.
- R5-10 (low): confirmed (`tests/v9l/test_v9l.py` line 131 and the other checks). 2.2 now lists the literals that the regenerated page may not contain (the full list from a grep of `tests/`) and tells the executor to re-grep and run v9l and v9o right after the first regeneration.

Findings disputed: none. For R5-1 the guidance offered two options (prose only, or an exempt marked block); I took the prose-only one because it needs no exemption in the guard. Risk of the `deploy_good.md` fixture being narrower than the real docs is named as attack item 21.

## 21. Response to plan review R6

Fresh grok-4.7 xhigh judge, CHANGES REQUESTED on v7, findings R6-1 to R6-9. Round 6 of 10, all severities fixed. Claims were checked against raw downloads of theDavidCoen/sensorlens at `ddb62d3` (`docs/DEPLOY.md` 280 lines, `site/index.html` `liveFetch` at lines 3382 to 3391, `camLive` at 4889); `android/app/build.gradle.kts` does not exist on main or on any branch yet (404), so that file is described only by the plan. The report is in `/workspace/wmse-notes/planreview-wmse25-r6-report.md`. R6-1, R6-2, R6-5 and R6-6 are security-sensitive.

- R6-1 (high, security): confirmed (a substring `-o` test would reject the kept `curl -so /dev/null`, `--output` was not covered, a read-only first command let a `&&` chain through, and directory restores never spell a protected name). The guard of 7.1 (a) is now a parser: `shlex` tokens, split on `;`, `&&`, `||`, `|`, `&`, parentheses and newlines, `sudo` stripped, `cd` tracked, real option parsing for `curl` (`-o`, `--output`, `--output=`, clusters such as `-so`, `-O`), `cp`, `mv`, `install`, `rsync`, `tee`, `dd`, `sed -i` and redirections, and the destination, not the file name, decides: any write under `<DOCROOT>` (directory destinations included) outside the two marker blocks fails unless it is a named non-generated page file or a directory metadata op on the docroot itself. Reads (backups, checks) are never flagged. Mutation fixtures now include `--output`, chains, `rsync -a <BACKUP_DIR>/ <DOCROOT>/obiettivi/` and `cp -a <BACKUP_DIR>/. <DOCROOT>/obiettivi/`. A throwaway prototype of the parser (`/workspace/wmse25-work/r6/guard_proto.py` and `guard_proto_test.py`, not part of the repo) was run against the real `docs/DEPLOY.md` at `ddb62d3`: it flags exactly section 1.1's `cp -a site/.` and the 4.1 `install` lines and nothing else, rejects all 15 bad snippets and accepts the 5 good ones.
- R6-2 (high, security): confirmed (the real file has `for` loops at lines 94 to 99, spans at 133, 134, 145 and 216, and the line 248 tree-copy comment). Chosen: the guard scans fenced blocks (empty, bash, sh, shell, console), indented code, and inline spans only when their first word is a command word; `location ...` spans, prose and the `json` fence are out of scope, documented in 7.1 (a). The known-good fixture is now the REAL rewritten `docs/DEPLOY.md` (and `docs/play-android-app.md`), so it cannot drift, and the file as on main (`deploy_main_ddb62d3.md`) must fail. The boxed generated-files list is prose. Marker blocks exist only in `docs/DEPLOY.md` and are compared with canonical text, so a shared command pasted in `docs/play-android-app.md` fails and a line added to a block fails. The two server updaters are the only non-read commands allowed to name the docroot (recovery paragraph).
- R6-3 (high): confirmed. The literal scan is limited to `android/app/src/androidTest/` (only `full/` may hold it); `android/app/build.gradle.kts` sets the constant and is not scanned (6).
- R6-4 (high): confirmed (`liveFetch` polls when `X-Lenses-State` is `updating`, `liveCatalogue()` fetched once, and the server returns the previous body while updating). I chose to make the phone UI poll like the classic page (6 s steps, 60 s cap, 20 polls, pause while hidden, stop on any other state, same accept, pending and idle path) because the stale case is the common one and the change is small; A6 and checklist item 14 are reworded to be true (relaunch for a change that is not reported as `updating`). New website test (m) and an emulator in-session case (3.4a, 7.3 through A6).
- R6-5 (medium, security): confirmed (`or` is not a package, debug installs `it.sensorlens.app`). S23 takes the package per invocation (debug: `it.sensorlens.app`, smoke: `it.sensorlens.app.smoke`), reads the uid with `pm list packages -U`, fails on a missing uid and on an EMPTY sample in the debug run; the smoke run (airplane mode, no server) takes no sample.
- R6-6 (medium, security): confirmed. 3.5 decides on the parsed, resolved URI: host equality, `https` only for the origin, no user info (DROP even with the real host), port `-1` or `443` only; ten new table rows, including the look-alike host (EXTERNAL) and `appassets.androidplatform.net@evil.example` (DROP).
- R6-7 (low): confirmed. The two image seeds now have their destination directories (`<DOCROOT>/obiettivi/lens-img/` and `cam-img/`) and sit in the first-install block, whose canonical text is compared by the test.
- R6-8 (low): confirmed. 3.4 now says David confirmed the origin on 15 December 13:55.
- R6-9 (low): confirmed. 8.1 states the GoAccess anonymisation as DONE with Homelab's facts and the two deleted folders (David's OK 14:48 and 14:53); 8.2 and 14 follow; 8.3's sentence has no publish gate (the condition is satisfied) and step 3 of section 10 no longer waits.

Findings disputed: none. For R6-2 the guidance offered two ways (recognise nginx spans and loops, or scan only fences); I did both in effect: fenced blocks and command-word spans are scanned, and for them the destination rule makes loops and curl checks pass.


## 22. Response to plan review R7

SUPERSEDED IN PART by section 23: the guard design (extraction plus allowlist), the two recovery lines and the prose rule described here are replaced in v10; the appendices at the end of this file are the v10 versions.

Fresh grok-4.7 xhigh judge, CHANGES REQUESTED on v8, findings R7-1 to R7-8 (R6-3, R6-5, R6-6, R6-7, R6-8 and R6-9 verified fixed; R6-1, R6-2 and R6-4 did not hold). Round 7 of 10, so the two failing families were rebuilt, not patched again. The section 21 text for R6-1, R6-2 and R6-4 (the shlex parser guard and the phone UI polling) is SUPERSEDED by this section and by 7.1 (a) and 3.4a of v9. Claims were checked against raw downloads of theDavidCoen/sensorlens at `ddb62d3` (nothing cloned) and against a prototype that was RUN (see "Prototype results" below; files in `/workspace/wmse25-work/r8/`: `deploy_guard.py`, `test_deploy_guard.py`, `DEPLOY.v9.md`, `deploy_allowed_lines.txt`).

- R7-1 (high, security): confirmed. The v8 spec (`shlex` with `punctuation_chars=True`) splits `<DOCROOT>` into `<`, `DOCROOT`, `>`, so no token starts with `<DOCROOT>`, and `shlex.split` does not take that argument. My v8 prototype passed only because it had replaced `<NAME>` with `@@NAME@@` before lexing, a step the plan never said; the real lines 21 and 206 to 208 were never actually scanned. Fix by design, not by patch: the guard no longer parses shell. 7.1 (a) is now: extract command lines (fences, indented code, inline command spans), then a line passes only if it is an EXACT line of a checked-in allowlist, or contains none of a list of tokens (the docroot, every protected file name, `$`, `=`, `>`, `~`, shell and interpreter words, option clusters with `c e o O P`, absolute paths outside safe prefixes). The placeholder rewrite is now stated (`<NAME>` other than `<DOCROOT>` becomes `PH`). The `cd` tracking problem disappears because the rewritten docs use absolute docroot paths only and a `cd <DOCROOT>...` line fails the scan (Appendix A).
- R7-2 (high, security): confirmed. `TARGET=<DOCROOT>/obiettivi` then `"$TARGET/"` and `sh -c 'cp site/lenses.json "$TARGET"'` passed because a variable and an inner string were not followed. With the token scan, `$`, `=` and the words `sh` and `bash` are not allowed on any line that is not an exact allowlist line, and the allowlist holds no line with a docroot variable. Both forms are in the mutation set and fail.
- R7-3 (high, security): confirmed. I took the "allowlisted line" option. The docs contain exactly two recovery lines in the form of the unit `ExecStart` lines at `ddb62d3`: `sudo -u <SERVICE_USER> /usr/bin/python3 <INSTALL_DIR>/sensorlens_web_server.py --once --force --directory <DOCROOT> --lenses-dir obiettivi` and `sudo -u <SERVICE_USER> /usr/bin/python3 <INSTALL_DIR>/sensorlens_cameras_update.py --specs <INSTALL_DIR>/camera-specs.json --force` (both CLIs accept `--force`, checked in the units and the updater sources). 2.2 and 7.1 now say the same: these two lines are allowlisted and no restore-from-backup command is documented, a restore is by hand in prose. The known-good fixture (the rewritten file) passes.
- R7-4 (high): confirmed. The v8 text had the phone UI poll while `updating` and, two bullets below, say the phone UI does not retry. Structural fix: the phone UI makes no request and has no loop at all (3.4a (2)); the failure bullet now says so.
- R7-5 (high): confirmed (`liveStart()` at `site/index.html` 3375, called at 3776 with no `sl2` check; `liveFetch` 3382 to 3391 gives 21 requests for an always-updating server; `camLive` 4889, started at 4920). A phone UI fetcher would double the requests, and the classic engine cannot be changed because `build_v2.py` asserts `engine(out) == before`. So v9 uses ONE engine, the classic one, and the phone UI observes its responses through a `window.fetch` wrapper in the `BOOT` script (editable, runs first, `sl2` branch only), a clone of each `lenses.json` and `fotocamere.json` response and a small queue. Exact counts for an always-updating server over the session: `lenses.json` 21, `fotocamere.json` 1, phone UI code 0; the app sends the same 22 requests to the shell. Test (m) is rewritten with these counts, a static no-`fetch(` check on `app.js`, and a byte-identical check of what the classic engine receives. I considered a classic hook (impossible under the assertion) and kept the wrapper small and silent on failure; its cost is one extra JSON parse per new ETag.
- R7-6 (medium, security): confirmed. `python3 -c`, `awk` with a redirect and `sed 'w file'` are all in the mutation set and all fail, not as special cases but because the generic scan rejects `-c`, `>`, the words `awk`, `sed`, `python3` options and the docroot token itself, and no allowlisted line uses them.
- R7-7 (low): confirmed. The 0.9 to 0.10 and 0.10 to 0.11 paragraphs (lines 133 to 148 at `ddb62d3`) told the operator to copy `fotocamere.json` and `cam-img/`. They are rewritten as one historical note that keeps the hazards and says the catalogues and photos are generated and NEVER copied (Appendix A), and 7.1 (a) step 4 adds a prose rule: a sentence with a copy verb and a protected name must contain "never" or "not". The real file at `ddb62d3` fails that rule on three sentences.
- R7-8 (low): confirmed. The hidden-page rule now names the requests: it covers the polls scheduled through `liveLater` (requests 2 to 21); the first `lenses.json` request and the `fotocamere.json` request are sent regardless of visibility (3.4a and test (m)).

Prototype results (run for real, `python3 /workspace/wmse25-work/r8/test_deploy_guard.py`): the real `docs/DEPLOY.md` at `ddb62d3` FAILS with 14 violations (11 command lines: `cp -a site/. <DOCROOT>/obiettivi/` twice, `cd <DOCROOT>/obiettivi` four times, the `install` of `assetlinks.json`, the `install -d` of `.well-known`, two comment lines, and the bare `sed` span; and the 3 prose sentences of R7-7). The rewritten file (Appendix A, 51 allowlist entries for `docs/DEPLOY.md`, Appendix B) PASSES. 43 mutations appended to the rewritten file all FAIL (43 of 43 caught, none missed): the R6 set (`curl --output`, `curl --output=`, `curl -so file`, `curl -so /dev/null && cp`, `snapshot ; cp -a`, rsync and `cp -a` directory restores, `cd` then relative `cp`, `cp -t`, `>>`, `sed -i`, `dd of=`, `tee`, `install` of the well-known file, `cat >`) and the R7 set (`TARGET=` then `"$TARGET/"`, `sh -c` with and without `sudo -u`, `python3 -c`, `awk >`, `sed w`), plus rsync without excludes, a heredoc, literal `/srv`, `/data/web` and `~` paths, `rm -rf`, a restore of one file, `ln -sf`, `mv`, `--target-directory=`, `wget -O`, a brace group, a backslash continuation, `perl -e`, `node -e`, `eval`, unlabelled, `console` and indented code, an inline span in prose (also split across two lines) and a prose "copy the catalogue" sentence. Also checked: the shared block pasted into a document with an empty allowlist section fails; the shared block with one added line fails the canonical block check and the line check; a removed end marker fails. What the prototype does NOT claim: a relative `cp -a ../b/. .` alone, with no `cd` into the docroot anywhere in the docs, names no protected token and is not flagged; it cannot write into the docroot unless a docroot `cd` exists, and that is rejected. The guard is a tripwire, not a sandbox (7.1 (a), honest limit).

Findings disputed: none. One design note for the judge: the allowlist makes the guard a review forcing function (every risky doc line is a reviewed line of a checked-in file), which is what "deny by default" means here; it does not claim to detect intent.


## 23. Response to plan review R8

Fresh grok-4.7 xhigh judge, CHANGES REQUESTED on v9, findings R8-1 to R8-6 (R6-3, R6-5 to R6-9, R7-4, R7-5 and R7-8 verified fixed; rsync 3.2.8 with the shared excludes preserves every generated file byte for byte). Round 8 of 10: the three remaining families (recovery, guard scope, website test) are closed by removing the weak part, not by adding machinery. Claims were checked against raw files of theDavidCoen/sensorlens at `ddb62d3` (nothing cloned) and against prototypes that were RUN (results below; single source for the final guard, allowlist and `docs/DEPLOY.md`: `/workspace/wmse25-work/r9/`).

- R8-1 (high, security): confirmed, and reproduced (the camera updater without `SENSORLENS_SITE` exits non-zero before `--force` acts; the lens line ran with no `SENSORLENS_CACHE`, so its cache folder and its `lenses.lock` differed from the running server's, with no mutual exclusion; `maybe_refresh` returns for the `updating` and `error` states before the `force` test, and the error backoff is 900 s). Fix: no raw updater command is documented any more. Recovery is `sudo systemctl start sensorlens-cameras.service` and `sudo systemctl start sensorlens-catalog.service`: both units exist at `ddb62d3`, are `Type=oneshot`, run as the service user with `SENSORLENS_CACHE` (and `SENSORLENS_SITE` for the camera unit) and share the lock with the running server. A unit start forces nothing, and the docs say exactly what happens: the camera service refreshes because the repository copy has an old `updated_at` (the skip is under 20 hours); the lens service does nothing for a file under 36 hours old by modification time and exits 1 without scraping during the 900 s backoff. I found no existing unit, drop-in or timer that adds `--force` and added no code, so for the lens catalogue the docs state in prose that there is no documented way to force a refresh: wait for the next `sensorlens-catalog.timer` run (or the backoff), or put the backed up files back by hand with a time-preserving copy (prose only). 7.1 (d) exercises everything that can run offline (unit facts, the fresh and backoff behaviour of the real lens updater, the camera skip and the missing-environment failure; 11 checks, all pass) and marks the real `systemctl start` as a HUMAN check with the exact commands and the proof to keep, because CI has no systemd, no network and no service user.
- R8-2 (high, security) and R8-4 (medium, security): confirmed. The v9 token scan only looked at extracted command lines and the prose rule accepted any "not". Fix by design: the guard is whole file. EVERY line of both documents that contains a protected token (case-insensitive: `<DOCROOT>`, `obiettivi`, `assetlinks`, `.well-known`, `lenses.json`, `fotocamere.json`, `update-status`, `resolving-power`, `lens-img`, `cam-img`) must equal an allowlist line after whitespace collapse only; the command-line token scan stays for the other lines; the never/not heuristic is DROPPED. `docs/play-android-app.md` is written without those tokens, so its section is empty. The R8 examples (a prose `printf ... > <DOCROOT>/...`, a span `echo x | tee ...`, "Copy fotocamere.json and cam-img/ if the nightly run has not finished.") all fail now, for the plain reason that the line is not in the allowlist. Cost, stated in 7.1 (a): re-wrapping an allowlisted prose line needs an allowlist update.
- R8-3 (high): confirmed (`site/index.html` lines 6010 to 6016 register `sw.js`; its install precaches `lenses.json`, `fotocamere.json` and `update-status.json` with `cache: "reload"`, `site/sw.js` lines 16 to 40; the origin sees 22 and 2 requests with the worker active, and a stub that gives the marker on the "2nd request" would feed the precache). Picked: block the worker in test (m) (`service_workers="block"`), and 7.1 and 3.4a say why that is valid (the worker only changes who answers; test (j) keeps the worker-active offline case). Exact counts with the worker blocked: 21 `lenses.json`, 1 `fotocamere.json`, 0 from phone UI code; with it active the origin would see 22 and 2; in the app, which has no worker (`/sw.js` is 404), 21 and 1.
- R8-5 (medium): confirmed (the gaps are 6 to 54 s in nine steps, 270 s, then eleven of 60 s, 660 s: about 930 s). The website test installs the Playwright clock and advances it by `run_for` in 1 s steps to 940 s, asserting the 21 requests, their spacing and no further request in 120 s more. The emulator has no clock, so it asserts only the first poll: the marker visible within 20 s of the page start, exactly 2 `lenses.json` and 1 `fotocamere.json` request at 40 s after the first response, nothing from phone UI code; the 21 count is website only; the emulator test's budget is 60 s.
- R8-6 (low): confirmed, and the allowlist is now scoped: entries of a marker block are valid only inside that block and the document entries only outside the blocks, so the seed lines pasted anywhere else fail (one of the new mutations). The behaviour test now also asserts that new files are created and existing ones are not overwritten, for both blocks (below), and the doc text says exactly that: `--ignore-existing` never replaces an existing file and DOES create a file that does not exist yet.

Findings disputed: none.

Prototype results (all run for real; files in `/workspace/wmse25-work/r9/`: `docs/DEPLOY.md`, `deploy_allowed_lines.txt`, `deploy_guard.py`, `test_deploy_guard.py`, `test_deploy_blocks.py`, `unitcheck/test_unit_facts.py`):
- Guard: the real `docs/DEPLOY.md` at `ddb62d3` FAILS with 21 violations (18 protected-token lines, 3 command lines). The rewritten file of Appendix A with Appendix B PASSES (allowlist: 55 document lines, 4 lines of the `deploy-site` block, 3 lines of the first-install block, none for `docs/play-android-app.md`), including the canonical block check. 58 mutations all FAIL, none missed: the R6 set (`curl --output`, `--output=`, `-so file`, `-so /dev/null && cp`, `snapshot ; cp`, `rsync` and `cp -a` directory restores, `cd` then relative `cp`, `cp -t`, `>>`, `sed -i`, `dd of=`, `tee`, `install` of the well-known file, `cat >`), the R7 set (`TARGET=` with `"$TARGET/"`, `sh -c` with and without `sudo -u`, `python3 -c`, `awk >`, `sed w`), the R8 set (prose `printf` redirect, span `echo x | tee`, "Copy fotocamere.json and cam-img/ if the nightly run has not finished.", the first-install rsync line outside its marker as a fence line and as prose, the shared rsync pasted outside its marker, a first-install line pasted inside the shared block, a token-free line added inside the shared block (caught by the canonical block check, not by the line rules; both are reported), and further forms: heredoc, literal `/srv`, `/data/web` and `~` paths, `rm -rf`, `ln`, `mv`, `wget -O`, brace group, backslash continuation, `perl`, `node`, `eval`, unlabelled, `console`, `text` and indented code, a span in prose also split over two lines, a prose sentence split over two lines, a blockquote line, a heading line, an unknown placeholder, a `..` path and a backslash. In `docs/play-android-app.md`: a document without protected tokens passes; naming a protected file, pasting the shared block and a marker each fail. Controls: an allowlisted line with extra spaces passes, harmless prose and a `systemctl status` line pass, and re-wrapping an allowlisted prose line fails (expected).
- Behaviour (real `rsync` 3.5.0 from a Debian package unpacked under `/workspace/wmse25-work/r9/.tools`, the box has none; the ubuntu runner has 3.2.8): 15 of 15 checks pass: the dry run lists no generated file and changes nothing; the shared block leaves the sentinels unchanged byte for byte and mtime, creates a new non-generated file, replaces a changed one, installs `sw.js` then `index.html`, does not create an absent excluded generated file and creates no repository photo; the first-install block never overwrites an existing file or its mtime, creates the files that do not exist yet and leaves the live well-known file untouched.
- Recovery facts: 11 of 11 offline checks pass against the real units and updaters at `ddb62d3` (7.1 (d)); a real `systemctl start` was not run (the box has no such unit and I touch no live server): it is the human check of 7.1 (d).


## 24. v11: rebase on main f85e88c (WMSE-26 merged) and the R9 wording fixes

Base: plan v10, accepted by plan review R9 (ACCEPT, blocking none, wording fixes R9-1 to R9-4). Main moved from `ddb62d3` to `f85e88c`, the WMSE-26 squash merge of PR #18 (16 Dec 2026, 12:56 Europe/Rome); the website is 2.4.0 live since 13:01, cache `sensorlens-v2-5`. Sections 15 to 23 stay as history; where they describe the v10 guard (`tests/android/test_deploy_safety.py`, the protected-token allowlist) or the v10 rewrite of `docs/DEPLOY.md`, sections 2.2, 7.1 and the appendices of v11 supersede them.

Changes:
1. Header: draft v11, rebased on f85e88c; line 4 says the paths were rechecked on 2026-12-16 against f85e88c.
2. R9-1: 3.4a emulator sentence no longer says "21 plus 1 for an always-updating server"; the 2 `lenses.json` plus 1 `fotocamere.json` procedure in 60 s stays, and 21 stays a website-only assertion (test m).
3. R9-2: historical note of `docs/DEPLOY.md` (Appendix A) says "subject to the age rules in section 2.1".
4. R9-3: section 2.1 of Appendix A says the camera service waits up to 45 minutes for the shared lock and that the lens oneshot exits 0 at once when the lock is held.
5. R9-4: the cache-name gate of 2.2 covers `README.md` lines 49 and 128, which are edited to 2.5.0 and `sensorlens-v2-6`.
6. Versions: the app is 2.5.0 (`versionName` 2.5.0, `versionCode` 2 unchanged): D3, architecture, `build.gradle.kts`, user agent `SensorLensApp/2.5.0`, privacy paragraph "dalla versione 2.5.0", CHANGELOG `## [2.5.0]`, README, CI artefact `sensorlens-2.5.0-unsigned-aab`, acceptance A2 and A4, phone steps, release steps and tag `v2.5.0`. The page follows the app: `APP_VERSION` 2.4.0 to 2.5.0 in `logic.js` and `sw.js` (decided: David accepted the website going to 2.5.0 with the app).
7. Cache: `sensorlens-v2-5` to `sensorlens-v2-6` (2.2, 3.4a). The cache-name test list of 2.2 is rewritten for f85e88c: only `tests/v9j/test_v9j_pwa.py` still hard-codes the live cache; the old `sensorlens-v2-4` literal is replaced by `sensorlens-v2-5` in the gate, and the gate allowlist names `docs/DEPLOY.md` 4.3, `docs/COOKIE-AUDIT.md` line 64 and `README.md` lines 49 and 128. Static test and A14 updated to the new gate.
8. `docs/DEPLOY.md` (2.2): the rewrite planned in v1 to v10 is already in main and is not redone. Only three edits remain (4.3 cache sentence, R9-2, R9-3). The rollback order of sections 3 and 4.4 (sw.js, manifest, index.html), section 4.1 as WMSE-26 wrote it and the body lists note of section 3 stay.
9. Deploy guard (7.1, S22, file list 2.3, commit order 11): WMSE-25 adopts `tests/deploy` of main (ordered pin of every line, per-document `FILE_OPS`, its own reviewed exceptions header, bash continuation joining, all fence languages, rollback order over all fences) and `scripts/check-live-catalogue.py`. It adds `docs/play-android-app.md` to `DOCS` with its own full ordered pin section, an empty `FILE_OPS` entry and an exceptions header only if needed; it adds the R8-6 creation assertions to part (b) and the recovery facts (d), including the R9-3 lock facts, as `tests/deploy/test_deploy_recovery_facts.py`. The v10 paths `tests/android/test_deploy_safety.py` and `tests/android/fixtures/` are dropped.
10. Storage and origin (3.1, 8.1): `sensorlens.v2.bodies` (body lists of 2.4.0) listed next to `sensorlens.v2` and `sensorlens.v2.extra`; WMSE-25 adds no key.
11. Phone UI refresh (3.4a): line numbers updated to f85e88c; the refresh never reads or writes `sensorlens.v2.bodies`; the body sheet and the Corpi tab are covered by the idle rule; the inputs added by 2.4.0 have ids and focus is restored by id; one new website test case checks the body lists unchanged after a refresh.
12. Backup and import (3.10): line numbers updated to f85e88c; "Salva file" saves `backupJson()`, which includes `bodies` when not empty; import rule I18 stated and kept unchanged (valid v1 bodies section replaces both lists, empty removes the key, missing or invalid including one bad id leaves the lists untouched); the website and app round trips check the body lists, and the website test adds the three I18 cases; A8 and the human phone step 10 check the body lists. The Result card "Acquisto e wishlist" and the Corpi section are not changed. "Salva file" and variant A stay.
13. Appendix A replaced by main's `docs/DEPLOY.md` plus the three edits; Appendix B replaced by the regenerated allowlist in main's format.
14. 2.2 NOT touched list: `src/README.md` and the `build_v2.py` docstring say 2.4.0 on f85e88c; PR #17 stays out.

Classification: MATERIAL. Reasons: the deploy guard is a security control, and replacing the v10 guard design with main's ordered pin changes that control and the files that prove it (S22); the version, cache name and cache gate change acceptance criteria (A2, A4, A14, the static gate); the backup, import and refresh acceptance criteria gain the body lists and I18; the release order is unchanged (WMSE-26 is merged). Under the task's definition, any change to a control or to acceptance criteria is material, so round 10 of plan review is needed before execution.


## 25. Response to plan review R10

Plan review R10 (bc-611c6056-33d0-5c83-afb4-028c8602563f), the last round, returned CHANGES REQUESTED. David's decision, 16 Dec 2026 at 14:35 (Europe/Rome): "Correggi il progetto e avvia lo sviluppo". So there is no further plan review; QA and code review verify these fixes during execution. Every R10 claim was checked against main f85e88c by raw download of every text file of the repository (193 files) on 2026-12-16.

- R10-1 (high): confirmed. At f85e88c the live cache `sensorlens-v2-5` is pinned not only in `tests/v9j/test_v9j_pwa.py` (lines 81, 82, and the positive `startswith("sensorlens-v2-5-")` of line 150) but also in `tests/v9l/test_v9l.py` 127, `tests/v9l2/test_v9l2.py` 28, `tests/v9m/test_v9m_canonical.py` 85, `tests/v9m/test_v9m_favicon.py` 44, `tests/v9m/test_v9m_install.py` 129, `tests/v9n/test_v9n.py` 76 and 77, `tests/v9o/test_v9o.py` 49 and 50, `tests/v9j/test_v9j2_text.py` 40, `tests/v9j/test_v9j_cameras.py` 77 and `tests/v2/test_v2_mobile.py` 1562 and 1564; line 1566 pins `ver == "2.4.0"`. Line 150 of `tests/v9j/test_v9j_pwa.py` keeps the positive `any(k.startswith("sensorlens-v2-5-") for k in keys)`, so the v11 edit (only adding the absent checks) was unsatisfiable. The grep gate would also match `tests/deploy/fixtures/deploy_allowed_lines.txt` line 238 and four files under `docs/plans/` (`wmse26-brief.md`, `wmse26-plan.md`, `wmse26-planreview-r1.md`, `wmse26-planreview-r2.md`). Fix: the 2.2 paragraph is rewritten with the complete list of pins of `sensorlens-v2-5` and of `2.4.0`, the line 150 edit now moves the positive check to `sensorlens-v2-6-` and adds the two absent checks, and the gate allowlist gains the allowlist fixture entry and the `docs/plans/` prefix. The brief's cache paragraph and acceptance item 2 say the same. Additional pins found by the full grep, beyond R10's list: `site/sw.js` line 13 (the source constant, already edited by 2.2); the literal `2.4.0` in `tests/v2/test_v2_mobile.py` line 2 (docstring), `README.md` line 5, `src/v2/logic.js` line 7, `site/index.html` line 6054, `site/sw.js` lines 1 and 12; and, as history that stays, `docs/DEPLOY.md` lines 249 and 251 with allowlist entries 186 and 188, allowlist entry 239, `CHANGELOG.md` line 11, `src/README.md` lines 4 and 24 and the `build_v2.py` docstring line 2. No other file pins either literal.
- R10-2 (medium, wording): confirmed. The clause "the phone UI now makes the same requests (3.4a)" at the end of the 2.2 paragraph "Why the classic engine is not touched" is deleted; under variant A the phone UI makes no request of its own (3.4a).
- R10-3 (low): confirmed. `boot()` is at `src/v2/app.js` line 4521 on f85e88c; 3.4 now says so.
- R10-4 (low): confirmed. In the app the page's relative `fetch("lenses.json")` goes to its own origin `https://appassets.androidplatform.net`, the shell intercepts it, and only `CatalogueStore` calls `https://www.sensorlens.it`. The 3.4a sentence is reworded that way.
- R10-5 (low): done. Section 24 item 6 no longer says "assumption, see the question"; it says David accepted the website going to 2.5.0 with the app.

Appendix A and Appendix B are unchanged from v11.

## Appendix A. docs/DEPLOY.md (v12, unchanged from v11, exactly what the executor writes; single source /workspace/wmse25-work/r11/out/docs/DEPLOY.md)

Derived from `docs/DEPLOY.md` on main f85e88c, which already holds the WMSE-26 rewrite; this is the COMPLETE file. It differs from main only by the edits of 2.2: the cache sentence and the next line of section 4.3 (2.5.0, `sensorlens-v2-6`), the R9-2 wording of the historical note, and the two R9-3 sentences of section 2.1. The v10 Appendix A, derived from ddb62d3, is superseded. The guard of main (`tests/deploy`) ran on this exact file with Appendix B: both tests pass with 0 failures.

~~~~markdown
# Deploying SensorLens

This guide installs SensorLens on a Linux server with nginx and systemd. Replace every `<PLACEHOLDER>`
as described in the README, section "Configuration". Commands that need root are prefixed with `sudo`.

## 1. First installation

### 1.1 User, directories, files

```bash
sudo useradd --system --home-dir /var/lib/sensorlens --create-home --shell /usr/sbin/nologin <SERVICE_USER>
sudo install -d -o <SERVICE_USER> -g <SERVICE_USER> <DOCROOT>/obiettivi <CACHE_DIR>
sudo install -d <INSTALL_DIR> <INSTALL_DIR>/resolving-power

# from a checkout of this repository
python3 scripts/set-site-url.py https://<SERVER_NAME>/      # your public URL (see README)
sudo install -m 644 tools/updater/sensorlens_web_server.py tools/updater/sensorlens_update.py \
     tools/updater/conta-foto.py tools/updater/sensorlens_cameras_update.py \
     tools/updater/camera-specs.json <INSTALL_DIR>/
sudo install -m 644 tools/resolving-power/*.py <INSTALL_DIR>/resolving-power/
```

Now copy the site with the shared block of section 2.1 (its backup and snapshot lines can be skipped on a first
setup, because nothing exists yet), then run the seed block below. The seed block is for a FIRST SETUP
ONLY, never on an update. `--ignore-existing` means: a file that already exists is never replaced, and a file
that does not exist yet IS created. So on a first setup it creates the starter catalogue and the starter
photos, and it would also add every new photo of the repository to the live photo folders if it were run on an
update, which is one more reason not to run it then.

<!-- deploy-first-install-begin -->
```bash
sudo rsync -a --ignore-existing site/lenses.json site/fotocamere.json site/update-status.json site/resolving-power.json <DOCROOT>/obiettivi/
sudo rsync -a --ignore-existing site/lens-img/ <DOCROOT>/obiettivi/lens-img/
sudo rsync -a --ignore-existing site/cam-img/ <DOCROOT>/obiettivi/cam-img/
```
<!-- deploy-first-install-end -->

Then give the service user the folder:

```bash
sudo chown -R <SERVICE_USER>:<SERVICE_USER> <DOCROOT>/obiettivi
```

The service user must be able to write `<DOCROOT>/obiettivi/` (`lenses.json`, `lens-img/`,
`fotocamere.json`, `cam-img/`, `update-status.json`) and `<CACHE_DIR>`. It needs no other write access.

### 1.2 systemd units

```bash
for f in deploy/systemd/sensorlens-{web,catalog,sources,cameras,update-alert}.service \
         deploy/systemd/sensorlens-{catalog,sources,cameras}.timer; do
  sed -e 's#<SERVICE_USER>#sensorlens#g' -e 's#<INSTALL_DIR>#/opt/sensorlens#g' \
      -e 's#<DOCROOT>#/srv/sensorlens#g' -e 's#<CACHE_DIR>#/var/cache/sensorlens#g' \
      -e 's#<BIND_ADDR>#127.0.0.1#g' -e 's#<PORT>#8099#g' "$f" \
    | sudo tee /etc/systemd/system/$(basename "$f") >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --now sensorlens-web.service sensorlens-catalog.timer sensorlens-sources.timer \
     sensorlens-cameras.timer
systemctl status sensorlens-web.service --no-pager
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8099/obiettivi/        # 200
```

(The substitution values are examples; use your own.) `sensorlens-web.service` uses `ProtectHome=true`, so keep
`<DOCROOT>`, `<CACHE_DIR>` and `<INSTALL_DIR>` outside `/home`, or drop that line.

If the origin runs on a different machine from nginx, bind it to an address reachable only from the proxy
and firewall the port.

### 1.3 nginx and certificate

```bash
sudo install -m 644 deploy/nginx/conf.d/sensorlens-limits.conf /etc/nginx/conf.d/
sudo install -m 644 deploy/nginx/snippets/sensorlens-*.conf /etc/nginx/snippets/
sed -e 's#<SERVER_NAME>#sensorlens.example.org#g' -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' \
    deploy/nginx/sensorlens | sudo tee /etc/nginx/sites-available/sensorlens >/dev/null
sudo sed -i -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' /etc/nginx/snippets/sensorlens-proxy-params.conf
```

The HTTPS server block needs a certificate before nginx accepts it. Issue it first with only the HTTP
block active (comment out the `listen 443` server, or use a temporary HTTP-only vhost), then:

```bash
sudo ln -s ../sites-available/sensorlens /etc/nginx/sites-enabled/sensorlens
sudo certbot certonly --webroot -w /var/www/html -d <SERVER_NAME> --non-interactive --agree-tos -m <ADMIN_EMAIL>
sudo nginx -t && sudo systemctl reload nginx
```

Do not run `certbot --nginx` on this vhost: it rewrites the file. Renewal works through the
`/.well-known/acme-challenge/` location on port 80.

### 1.4 Optional: dynamic DNS

Only needed when the server is behind a changing public IPv4 and your DNS or hosting provider offers an
update URL ("webcall").

```bash
sudo install -m 755 deploy/ddns/sensorlens-ddns.sh <INSTALL_DIR>/
sudo -u <SERVICE_USER> -H sh -c 'mkdir -p ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns && chmod 700 ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns'
sudo -u <SERVICE_USER> -H cp deploy/ddns/env.example ~<SERVICE_USER>/.config/sensorlens-ddns/env
sudo -u <SERVICE_USER> -H chmod 600 ~<SERVICE_USER>/.config/sensorlens-ddns/env
# edit the env file and put the real webcall URL in SENSORLENS_DDNS_URL (never commit it)
# set up sensorlens-ddns.service and .timer like the other units, then:
sudo systemctl enable --now sensorlens-ddns.timer
journalctl -u sensorlens-ddns.service -n 20 --no-pager   # never shows the URL
```

### 1.5 Checks from outside (HTTPS)

```bash
B=https://<SERVER_NAME>
for p in / /sw.js /manifest.webmanifest /lenses.json /fotocamere.json /icon-maskable-192.png /screenshots/mobile-1.png; do
  printf '%s ' "$p"; curl -so /dev/null -w '%{http_code} %{content_type}\n' $B$p; done   # all 200
curl -sI $B/sw.js | grep -i -E '^cache-control|^content-type'        # no-cache, javascript
curl -sI $B/ | grep -i '^content-security-policy'                    # contains worker-src 'self'
for p in /obiettivi/ /index.v0.html /lenses.json.bak-1 /cam-img/x.txt; do
  printf '%s ' "$p"; curl -so /dev/null -w '%{http_code}\n' $B$p; done                  # all 404
curl -so /dev/null -w '%{http_code}\n' -X POST $B/                   # 405
```

If `sw.js` does not arrive as JavaScript, add `proxy_hide_header Content-Type;` and
`add_header Content-Type "text/javascript; charset=utf-8" always;` to the `sw.js` location block. A service worker
served as `text/html` does not register (the page still works).

## 2. Updating to a new version

Prepare a package with the changed files and a `SHA256SUMS` file. Order: **nginx first, then new files,
`index.html` last.** If any checksum does not match, stop without overwriting anything.

> **Server-generated files.** The live docroot holds files that the server itself writes and refreshes:
> the lens catalogue, the camera catalogue, the status file, the resolving-power file, the two photo folders
> and the Digital Asset Links file in the well-known folder. An update never copies, replaces or restores any of
> them from a package or from this repository. They are not part of an update package.

```bash
cd <package> && sha256sum -c SHA256SUMS

# nginx, only if the package changes it
STAMP=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-<prev>-$STAMP
sudo cp -a /etc/nginx/snippets/sensorlens-security-headers.conf \
           /etc/nginx/snippets/.sensorlens-security-headers.conf.bak-<prev>-$STAMP
sudo patch --dry-run /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff   # must be clean
sudo patch /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
sudo nginx -t && sudo systemctl reload nginx     # if nginx -t fails: restore the .bak files and stop
```

### 2.1 Copying the site files (shared block, first and every update)

Run this from a checkout of the release (its site folder). Order: back up, snapshot, the shared block
(`sw.js` before `index.html`, which goes last), snapshot again, compare.

```bash
sudo install -d <BACKUP_DIR>
sudo cp -a <DOCROOT>/obiettivi/lenses.json <DOCROOT>/obiettivi/fotocamere.json <DOCROOT>/obiettivi/update-status.json <DOCROOT>/obiettivi/resolving-power.json <BACKUP_DIR>/
sudo cp -a <DOCROOT>/obiettivi/lens-img <DOCROOT>/obiettivi/cam-img <BACKUP_DIR>/
sudo cp -p <DOCROOT>/obiettivi/index.html <DOCROOT>/obiettivi/index.v<prev>.html
sudo cp -p <DOCROOT>/obiettivi/sw.js <DOCROOT>/obiettivi/sw.v<prev>.js
sudo cp -p <DOCROOT>/obiettivi/manifest.webmanifest <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest
python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > before.json
```

<!-- deploy-site-begin -->
```bash
sudo rsync -a -i --dry-run --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/
sudo rsync -a --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/
sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/sw.js <DOCROOT>/obiettivi/sw.js
sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/index.html <DOCROOT>/obiettivi/index.html
```
<!-- deploy-site-end -->

The first line is a dry run: its output must not list any of the server-generated files. Then:

```bash
python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > after.json
python3 scripts/check-live-catalogue.py compare before.json after.json
```

The compare must exit 0. If it does not, stop. Put the backed up generated files back by hand from the backup
folder of the first block of this section, with a copy that keeps the modification time (the freshness of the
lens catalogue is its file modification time). Then let the server refresh itself with its own one-shot
services. They carry the right user, the cache folder, the site folder and the shared lock, so no updater is
ever started by hand:

```bash
sudo systemctl start sensorlens-cameras.service
sudo systemctl start sensorlens-catalog.service
```

These start exactly what the nightly timers start, and nothing is forced. The camera service refreshes
`fotocamere.json` when its `updated_at` is older than 20 hours, which is the case for the copy in this
repository, and it keeps the old file when it fails. If the shared lock is held by the lens refresh, the camera service waits for it up to 45 minutes and then gives up. The lens service refreshes `lenses.json` only when the
file is older than 36 hours by modification time and the server is not in its 15 minute error backoff; for a
file that looks fresh it does nothing and exits 0, if the shared lock is held it exits 0 at once without scraping, and during the backoff it exits 1 without scraping. There is
no documented way to force a lens refresh: wait for the next scheduled run (`sensorlens-catalog.timer` runs at
03:17 plus up to 30 minutes, `sensorlens-cameras.timer` at 03:57 plus up to 15 minutes) or for the backoff to
end. Then compare the snapshots again with the two snapshot lines above.

Historical notes for installs that still run 0.9.x to 0.11.x. The 0.10.0 release added two vhost locations for
the camera catalogue and its photos (see `deploy/nginx/sensorlens`), the camera updater
(the camera updater script with `camera-specs.json`) and the `sensorlens-cameras` units; run
a systemd daemon reload and enable `sensorlens-cameras.timer`. The 0.11.0 release needs camera updater
1.3 and the new `camera-specs.json` installed BEFORE the next nightly run, otherwise the old updater rewrites
the camera catalogue with the old format table. The camera catalogue, the camera photos and the lens catalogue
are generated by the updaters on the server and are NEVER copied from a package or from this repository; to get
them, subject to the age rules in section 2.1, use the two service lines of section 2.1. The page migrates the removed format id
`mf48` to `mf49` by itself. The public status file carries a generic `last_error` for the camera updater; the
detail stays in `<CACHE_DIR>/sensorlens/cameras-state.json` and in the journal. For these versions the page
files to copy are `privacy-cookie.html`, `sw.js` and `index.html` (last).

Upgrading from 0.11.0 to 0.12.0: copy the 13 `hero/dof-*.webp` files first (already covered by the
`^/hero/` vhost location), then `sw.js` and `privacy-cookie.html`, then `index.html` (last). Back up
`index.html`, `sw.js` and `privacy-cookie.html` first (for example `index.v<prev>.html`, `sw.v<prev>.js`,
`privacy-cookie.v<prev>.html`, all outside the allowlist). No vhost, unit, updater or data file changes, no
`daemon-reload`. The new service worker (`sensorlens-v9l-2`) deletes the old caches on activation. Rollback:
restore the backups; the 0.11.0 service worker clears the 0.12.0 caches in turn.

If the first 0.12.0 cut (v9l) is installed: copy `hero/dof-scene-person.webp`, `sw.js`, `privacy-cookie.html`
and `index.html` (last), then render the old `hero/dof-scene-subject.webp` unreachable (delete it, or give it a name
without the `.webp` extension so the vhost no longer serves it). Files in `hero/` are served as immutable, which
is why the new subject has a new name.

Backups start with a dot and live outside `sites-enabled/`, so nginx never loads them. Backups of the page
(`index.v*.html`) are not in the vhost allowlist, so they are never public. No restart of
`sensorlens-web.service`, no `daemon-reload`, no timer, updater or DDNS changes unless the package needs them.
Then repeat the checks of section 1.5.

## 3. Rollback

```bash
sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js
sudo cp -p <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest
sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.html <DOCROOT>/obiettivi/index.html
# nginx, with the STAMP of the update:
sudo cp -a /etc/nginx/sites-available/.sensorlens.bak-<prev>-$STAMP /etc/nginx/sites-available/sensorlens
sudo nginx -t && sudo systemctl reload nginx
```

The fence puts the previous service worker back first, then the manifest, and the page last, in the same order
as section 4.4 does for 0.17.0 (the backups `sw.v<prev>.js` and `index.v<prev>.html` are made in section 2.1). Keep the `sw.js`
location block in the restored vhost so browsers can fetch it.

To remove the service worker from browsers that installed it, put `rollback/sw.js` in place as the live
`sw.js`: it unregisters itself and clears its caches. Keep it for a few weeks, then delete `sw.js`.

If you roll nginx back to a version without the `sw.js` location block, the rollback service worker is no longer
served. Keep that location until the rollback service worker has taken effect.

Rolling the page back from 2.4.0 to 2.3.0 loses nothing: the body lists of 2.4.0 live in the separate
`localStorage` key `sensorlens.v2.bodies`, which the 2.3.0 page never reads or writes, so they are there again
when 2.4.0 is back.

Rolling the page back from 2.1.0 to 2.0.0 can wipe the phone kit. Export a backup first. A 2.1.0 kit is
version 2 and includes `kits`, `activeKitId`, and `theme`. The 2.0.0 page cannot read that document. On
that page the next save replaces the `localStorage` key `sensorlens.v2` and the IndexedDB database
`sensorlens-v2` with an empty kit.

2.1.0 keeps a document it cannot read. The raw text stays in `sensorlens.v2` and is copied to
`sensorlens.v2.unreadable`. IndexedDB is tried before an empty kit, and a save does not replace either
store until a readable kit is loaded. An invalid `theme` is ignored and the rest of the kit is kept.
The 2.0.0 page has none of this.

## 4. Deploying 2.0.0

2.0.0 adds the phone interface on the same page, `site/.well-known/assetlinks.json` (a template until you
fill the signing fingerprint), and one nginx location for that file. The calculation engine is unchanged.
Do this on a checkout of the release, after `sha256sum -c SHA256SUMS`.

### 4.1 The well-known file (manual, never copied)

The Digital Asset Links file must be reachable at `https://<SERVER_NAME>/.well-known/assetlinks.json`. The
file in the repository is a template. It is NEVER copied to the server, by a tree copy or by a single command:
the live file is created or edited by hand on the server, with an editor, as the service user, and holds only
the SHA-256 fingerprints of the signing certificates of the Android app (see `docs/play-store-twa.md`).

Before editing, back the live file up:

```bash
sudo cp -a <DOCROOT>/obiettivi/.well-known/assetlinks.json <BACKUP_DIR>/
```

Do not commit a real keystore. See `docs/play-store-twa.md`.

### 4.2 nginx vhost

The 2.0.0 vhost adds `location = /.well-known/assetlinks.json`. Back up the live file, apply the package
diff, test, then reload. If `nginx -t` fails, restore the backup and stop.

```bash
STAMP=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP
sudo patch --dry-run /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
sudo patch /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
sudo nginx -t && sudo systemctl reload nginx
```

If the package has no diff and you are installing the vhost from the repo instead:

```bash
STAMP=$(date +%Y%m%d-%H%M%S)
sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP
sed -e 's#<SERVER_NAME>#sensorlens.example.org#g' -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' \
  deploy/nginx/sensorlens | sudo tee /etc/nginx/sites-available/sensorlens >/dev/null
sudo nginx -t && sudo systemctl reload nginx
```

### 4.3 Site files, service worker first

Copy the site files with the shared block of section 2.1: it backs up the page and the service worker, copies
everything except the server-generated files and `index.html`, then installs `sw.js` before `index.html`, so a
reload never pairs a new page with the previous service worker. Nothing else is copied by hand.

Check from outside:

```bash
curl -sI https://<SERVER_NAME>/sw.js | grep -i -E '^cache-control|^content-type'
curl -so /dev/null -w '%{http_code}\n' https://<SERVER_NAME>/.well-known/assetlinks.json   # 200
curl -so /dev/null -w '%{http_code}\n' https://<SERVER_NAME>/                              # 200
```

The service worker cache for 2.5.0 is `sensorlens-v2-6`. Older releases used `sensorlens-v2-5` (2.4.0), `sensorlens-v2-4` (2.3.0), `sensorlens-v2-3` (2.2.0) and `sensorlens-v2-1` (2.0.0); activation deletes older `sensorlens-*` caches.
No unit, updater, or `daemon-reload` change is required for 2.5.0.

### 4.4 Rollback to 0.17.0

Restore the three backups, then the nginx backup from the same `STAMP`. `nginx -t` before the reload.
Keep the `sw.js` location block in the restored vhost so browsers can fetch the old worker.

```bash
sudo cp -p <DOCROOT>/obiettivi/sw.v0.17.0.js <DOCROOT>/obiettivi/sw.js
sudo cp -p <DOCROOT>/obiettivi/manifest.v0.17.0.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest
sudo cp -p <DOCROOT>/obiettivi/index.v0.17.0.html <DOCROOT>/obiettivi/index.html
sudo cp -a /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP /etc/nginx/sites-available/sensorlens
sudo nginx -t && sudo systemctl reload nginx
```

The 0.17.0 worker (`sensorlens-v9m-8`) deletes `sensorlens-v2-1-*` on activation. To drop the installed
worker entirely, use `rollback/sw.js` as in section 3.
~~~~

## Appendix B. tests/deploy/fixtures/deploy_allowed_lines.txt (v12, unchanged from v11; single source /workspace/wmse25-work/r11/out/tests/deploy/fixtures/deploy_allowed_lines.txt)

The FULL ORDERED PIN allowlist of main, in main's format (entries start with `+ `; sections `[docs/DEPLOY.md]`, `[docs/DEPLOY.md#deploy-site]` and `[docs/DEPLOY.md#deploy-first-install]`). It differs from main's file only in the five entries changed by the Appendix A edits. The executor adds the section `[docs/play-android-app.md]` with every non-blank logical line of the new document, in order, when it writes that document (7.1). `tests/deploy/fixtures/deploy_lint_exceptions.txt` stays as on main unless the new document needs an exception (7.1). The v10 Appendix B (`tests/android/fixtures/deploy_allowed_lines.txt`) is superseded.

~~~~text
# docs/DEPLOY.md allowlist, FULL ORDERED PIN (deploy_guard.py v9): the sequence of non-blank logical lines of the document, per scope,
# must equal the entries below exactly (same lines, same order, same multiplicity). An entry is a line starting with '+ '.
# Lines starting with '#' are comments. [doc] is the document outside the marker blocks (marker lines included), [doc#block] one marker block.
# Whitespace other than ASCII space and LF is refused everywhere. A document edit is an allowlist edit in the same diff.
# A backslash between two spaces inside an entry marks a continuation of the document (bash semantics; the layout is pinned).
[docs/DEPLOY.md]
+ # Deploying SensorLens
+ This guide installs SensorLens on a Linux server with nginx and systemd. Replace every `<PLACEHOLDER>`
+ as described in the README, section "Configuration". Commands that need root are prefixed with `sudo`.
+ ## 1. First installation
+ ### 1.1 User, directories, files
+ ```bash
+ sudo useradd --system --home-dir /var/lib/sensorlens --create-home --shell /usr/sbin/nologin <SERVICE_USER>
+ sudo install -d -o <SERVICE_USER> -g <SERVICE_USER> <DOCROOT>/obiettivi <CACHE_DIR>
+ sudo install -d <INSTALL_DIR> <INSTALL_DIR>/resolving-power
+ # from a checkout of this repository
+ python3 scripts/set-site-url.py https://<SERVER_NAME>/ # your public URL (see README)
+ sudo install -m 644 tools/updater/sensorlens_web_server.py tools/updater/sensorlens_update.py \ tools/updater/conta-foto.py tools/updater/sensorlens_cameras_update.py \ tools/updater/camera-specs.json <INSTALL_DIR>/
+ sudo install -m 644 tools/resolving-power/*.py <INSTALL_DIR>/resolving-power/
+ ```
+ Now copy the site with the shared block of section 2.1 (its backup and snapshot lines can be skipped on a first
+ setup, because nothing exists yet), then run the seed block below. The seed block is for a FIRST SETUP
+ ONLY, never on an update. `--ignore-existing` means: a file that already exists is never replaced, and a file
+ that does not exist yet IS created. So on a first setup it creates the starter catalogue and the starter
+ photos, and it would also add every new photo of the repository to the live photo folders if it were run on an
+ update, which is one more reason not to run it then.
+ <!-- deploy-first-install-begin -->
+ <!-- deploy-first-install-end -->
+ Then give the service user the folder:
+ ```bash
+ sudo chown -R <SERVICE_USER>:<SERVICE_USER> <DOCROOT>/obiettivi
+ ```
+ The service user must be able to write `<DOCROOT>/obiettivi/` (`lenses.json`, `lens-img/`,
+ `fotocamere.json`, `cam-img/`, `update-status.json`) and `<CACHE_DIR>`. It needs no other write access.
+ ### 1.2 systemd units
+ ```bash
+ for f in deploy/systemd/sensorlens-{web,catalog,sources,cameras,update-alert}.service \ deploy/systemd/sensorlens-{catalog,sources,cameras}.timer; do
+ sed -e 's#<SERVICE_USER>#sensorlens#g' -e 's#<INSTALL_DIR>#/opt/sensorlens#g' \ -e 's#<DOCROOT>#/srv/sensorlens#g' -e 's#<CACHE_DIR>#/var/cache/sensorlens#g' \ -e 's#<BIND_ADDR>#127.0.0.1#g' -e 's#<PORT>#8099#g' "$f" \ | sudo tee /etc/systemd/system/$(basename "$f") >/dev/null
+ done
+ sudo systemctl daemon-reload
+ sudo systemctl enable --now sensorlens-web.service sensorlens-catalog.timer sensorlens-sources.timer \ sensorlens-cameras.timer
+ systemctl status sensorlens-web.service --no-pager
+ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8099/obiettivi/ # 200
+ ```
+ (The substitution values are examples; use your own.) `sensorlens-web.service` uses `ProtectHome=true`, so keep
+ `<DOCROOT>`, `<CACHE_DIR>` and `<INSTALL_DIR>` outside `/home`, or drop that line.
+ If the origin runs on a different machine from nginx, bind it to an address reachable only from the proxy
+ and firewall the port.
+ ### 1.3 nginx and certificate
+ ```bash
+ sudo install -m 644 deploy/nginx/conf.d/sensorlens-limits.conf /etc/nginx/conf.d/
+ sudo install -m 644 deploy/nginx/snippets/sensorlens-*.conf /etc/nginx/snippets/
+ sed -e 's#<SERVER_NAME>#sensorlens.example.org#g' -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' \ deploy/nginx/sensorlens | sudo tee /etc/nginx/sites-available/sensorlens >/dev/null
+ sudo sed -i -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' /etc/nginx/snippets/sensorlens-proxy-params.conf
+ ```
+ The HTTPS server block needs a certificate before nginx accepts it. Issue it first with only the HTTP
+ block active (comment out the `listen 443` server, or use a temporary HTTP-only vhost), then:
+ ```bash
+ sudo ln -s ../sites-available/sensorlens /etc/nginx/sites-enabled/sensorlens
+ sudo certbot certonly --webroot -w /var/www/html -d <SERVER_NAME> --non-interactive --agree-tos -m <ADMIN_EMAIL>
+ sudo nginx -t && sudo systemctl reload nginx
+ ```
+ Do not run `certbot --nginx` on this vhost: it rewrites the file. Renewal works through the
+ `/.well-known/acme-challenge/` location on port 80.
+ ### 1.4 Optional: dynamic DNS
+ Only needed when the server is behind a changing public IPv4 and your DNS or hosting provider offers an
+ update URL ("webcall").
+ ```bash
+ sudo install -m 755 deploy/ddns/sensorlens-ddns.sh <INSTALL_DIR>/
+ sudo -u <SERVICE_USER> -H sh -c 'mkdir -p ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns && chmod 700 ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns'
+ sudo -u <SERVICE_USER> -H cp deploy/ddns/env.example ~<SERVICE_USER>/.config/sensorlens-ddns/env
+ sudo -u <SERVICE_USER> -H chmod 600 ~<SERVICE_USER>/.config/sensorlens-ddns/env
+ # edit the env file and put the real webcall URL in SENSORLENS_DDNS_URL (never commit it)
+ # set up sensorlens-ddns.service and .timer like the other units, then:
+ sudo systemctl enable --now sensorlens-ddns.timer
+ journalctl -u sensorlens-ddns.service -n 20 --no-pager # never shows the URL
+ ```
+ ### 1.5 Checks from outside (HTTPS)
+ ```bash
+ B=https://<SERVER_NAME>
+ for p in / /sw.js /manifest.webmanifest /lenses.json /fotocamere.json /icon-maskable-192.png /screenshots/mobile-1.png; do
+ printf '%s ' "$p"; curl -so /dev/null -w '%{http_code} %{content_type}\n' $B$p; done # all 200
+ curl -sI $B/sw.js | grep -i -E '^cache-control|^content-type' # no-cache, javascript
+ curl -sI $B/ | grep -i '^content-security-policy' # contains worker-src 'self'
+ for p in /obiettivi/ /index.v0.html /lenses.json.bak-1 /cam-img/x.txt; do
+ printf '%s ' "$p"; curl -so /dev/null -w '%{http_code}\n' $B$p; done # all 404
+ curl -so /dev/null -w '%{http_code}\n' -X POST $B/ # 405
+ ```
+ If `sw.js` does not arrive as JavaScript, add `proxy_hide_header Content-Type;` and
+ `add_header Content-Type "text/javascript; charset=utf-8" always;` to the `sw.js` location block. A service worker
+ served as `text/html` does not register (the page still works).
+ ## 2. Updating to a new version
+ Prepare a package with the changed files and a `SHA256SUMS` file. Order: **nginx first, then new files,
+ `index.html` last.** If any checksum does not match, stop without overwriting anything.
+ > **Server-generated files.** The live docroot holds files that the server itself writes and refreshes:
+ > the lens catalogue, the camera catalogue, the status file, the resolving-power file, the two photo folders
+ > and the Digital Asset Links file in the well-known folder. An update never copies, replaces or restores any of
+ > them from a package or from this repository. They are not part of an update package.
+ ```bash
+ cd <package> && sha256sum -c SHA256SUMS
+ # nginx, only if the package changes it
+ STAMP=$(date +%Y%m%d-%H%M%S)
+ sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-<prev>-$STAMP
+ sudo cp -a /etc/nginx/snippets/sensorlens-security-headers.conf \ /etc/nginx/snippets/.sensorlens-security-headers.conf.bak-<prev>-$STAMP
+ sudo patch --dry-run /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff # must be clean
+ sudo patch /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
+ sudo nginx -t && sudo systemctl reload nginx # if nginx -t fails: restore the .bak files and stop
+ ```
+ ### 2.1 Copying the site files (shared block, first and every update)
+ Run this from a checkout of the release (its site folder). Order: back up, snapshot, the shared block
+ (`sw.js` before `index.html`, which goes last), snapshot again, compare.
+ ```bash
+ sudo install -d <BACKUP_DIR>
+ sudo cp -a <DOCROOT>/obiettivi/lenses.json <DOCROOT>/obiettivi/fotocamere.json <DOCROOT>/obiettivi/update-status.json <DOCROOT>/obiettivi/resolving-power.json <BACKUP_DIR>/
+ sudo cp -a <DOCROOT>/obiettivi/lens-img <DOCROOT>/obiettivi/cam-img <BACKUP_DIR>/
+ sudo cp -p <DOCROOT>/obiettivi/index.html <DOCROOT>/obiettivi/index.v<prev>.html
+ sudo cp -p <DOCROOT>/obiettivi/sw.js <DOCROOT>/obiettivi/sw.v<prev>.js
+ sudo cp -p <DOCROOT>/obiettivi/manifest.webmanifest <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest
+ python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > before.json
+ ```
+ <!-- deploy-site-begin -->
+ <!-- deploy-site-end -->
+ The first line is a dry run: its output must not list any of the server-generated files. Then:
+ ```bash
+ python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > after.json
+ python3 scripts/check-live-catalogue.py compare before.json after.json
+ ```
+ The compare must exit 0. If it does not, stop. Put the backed up generated files back by hand from the backup
+ folder of the first block of this section, with a copy that keeps the modification time (the freshness of the
+ lens catalogue is its file modification time). Then let the server refresh itself with its own one-shot
+ services. They carry the right user, the cache folder, the site folder and the shared lock, so no updater is
+ ever started by hand:
+ ```bash
+ sudo systemctl start sensorlens-cameras.service
+ sudo systemctl start sensorlens-catalog.service
+ ```
+ These start exactly what the nightly timers start, and nothing is forced. The camera service refreshes
+ `fotocamere.json` when its `updated_at` is older than 20 hours, which is the case for the copy in this
+ repository, and it keeps the old file when it fails. If the shared lock is held by the lens refresh, the camera service waits for it up to 45 minutes and then gives up. The lens service refreshes `lenses.json` only when the
+ file is older than 36 hours by modification time and the server is not in its 15 minute error backoff; for a
+ file that looks fresh it does nothing and exits 0, if the shared lock is held it exits 0 at once without scraping, and during the backoff it exits 1 without scraping. There is
+ no documented way to force a lens refresh: wait for the next scheduled run (`sensorlens-catalog.timer` runs at
+ 03:17 plus up to 30 minutes, `sensorlens-cameras.timer` at 03:57 plus up to 15 minutes) or for the backoff to
+ end. Then compare the snapshots again with the two snapshot lines above.
+ Historical notes for installs that still run 0.9.x to 0.11.x. The 0.10.0 release added two vhost locations for
+ the camera catalogue and its photos (see `deploy/nginx/sensorlens`), the camera updater
+ (the camera updater script with `camera-specs.json`) and the `sensorlens-cameras` units; run
+ a systemd daemon reload and enable `sensorlens-cameras.timer`. The 0.11.0 release needs camera updater
+ 1.3 and the new `camera-specs.json` installed BEFORE the next nightly run, otherwise the old updater rewrites
+ the camera catalogue with the old format table. The camera catalogue, the camera photos and the lens catalogue
+ are generated by the updaters on the server and are NEVER copied from a package or from this repository; to get
+ them, subject to the age rules in section 2.1, use the two service lines of section 2.1. The page migrates the removed format id
+ `mf48` to `mf49` by itself. The public status file carries a generic `last_error` for the camera updater; the
+ detail stays in `<CACHE_DIR>/sensorlens/cameras-state.json` and in the journal. For these versions the page
+ files to copy are `privacy-cookie.html`, `sw.js` and `index.html` (last).
+ Upgrading from 0.11.0 to 0.12.0: copy the 13 `hero/dof-*.webp` files first (already covered by the
+ `^/hero/` vhost location), then `sw.js` and `privacy-cookie.html`, then `index.html` (last). Back up
+ `index.html`, `sw.js` and `privacy-cookie.html` first (for example `index.v<prev>.html`, `sw.v<prev>.js`,
+ `privacy-cookie.v<prev>.html`, all outside the allowlist). No vhost, unit, updater or data file changes, no
+ `daemon-reload`. The new service worker (`sensorlens-v9l-2`) deletes the old caches on activation. Rollback:
+ restore the backups; the 0.11.0 service worker clears the 0.12.0 caches in turn.
+ If the first 0.12.0 cut (v9l) is installed: copy `hero/dof-scene-person.webp`, `sw.js`, `privacy-cookie.html`
+ and `index.html` (last), then render the old `hero/dof-scene-subject.webp` unreachable (delete it, or give it a name
+ without the `.webp` extension so the vhost no longer serves it). Files in `hero/` are served as immutable, which
+ is why the new subject has a new name.
+ Backups start with a dot and live outside `sites-enabled/`, so nginx never loads them. Backups of the page
+ (`index.v*.html`) are not in the vhost allowlist, so they are never public. No restart of
+ `sensorlens-web.service`, no `daemon-reload`, no timer, updater or DDNS changes unless the package needs them.
+ Then repeat the checks of section 1.5.
+ ## 3. Rollback
+ ```bash
+ sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js
+ sudo cp -p <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest
+ sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.html <DOCROOT>/obiettivi/index.html
+ # nginx, with the STAMP of the update:
+ sudo cp -a /etc/nginx/sites-available/.sensorlens.bak-<prev>-$STAMP /etc/nginx/sites-available/sensorlens
+ sudo nginx -t && sudo systemctl reload nginx
+ ```
+ The fence puts the previous service worker back first, then the manifest, and the page last, in the same order
+ as section 4.4 does for 0.17.0 (the backups `sw.v<prev>.js` and `index.v<prev>.html` are made in section 2.1). Keep the `sw.js`
+ location block in the restored vhost so browsers can fetch it.
+ To remove the service worker from browsers that installed it, put `rollback/sw.js` in place as the live
+ `sw.js`: it unregisters itself and clears its caches. Keep it for a few weeks, then delete `sw.js`.
+ If you roll nginx back to a version without the `sw.js` location block, the rollback service worker is no longer
+ served. Keep that location until the rollback service worker has taken effect.
+ Rolling the page back from 2.4.0 to 2.3.0 loses nothing: the body lists of 2.4.0 live in the separate
+ `localStorage` key `sensorlens.v2.bodies`, which the 2.3.0 page never reads or writes, so they are there again
+ when 2.4.0 is back.
+ Rolling the page back from 2.1.0 to 2.0.0 can wipe the phone kit. Export a backup first. A 2.1.0 kit is
+ version 2 and includes `kits`, `activeKitId`, and `theme`. The 2.0.0 page cannot read that document. On
+ that page the next save replaces the `localStorage` key `sensorlens.v2` and the IndexedDB database
+ `sensorlens-v2` with an empty kit.
+ 2.1.0 keeps a document it cannot read. The raw text stays in `sensorlens.v2` and is copied to
+ `sensorlens.v2.unreadable`. IndexedDB is tried before an empty kit, and a save does not replace either
+ store until a readable kit is loaded. An invalid `theme` is ignored and the rest of the kit is kept.
+ The 2.0.0 page has none of this.
+ ## 4. Deploying 2.0.0
+ 2.0.0 adds the phone interface on the same page, `site/.well-known/assetlinks.json` (a template until you
+ fill the signing fingerprint), and one nginx location for that file. The calculation engine is unchanged.
+ Do this on a checkout of the release, after `sha256sum -c SHA256SUMS`.
+ ### 4.1 The well-known file (manual, never copied)
+ The Digital Asset Links file must be reachable at `https://<SERVER_NAME>/.well-known/assetlinks.json`. The
+ file in the repository is a template. It is NEVER copied to the server, by a tree copy or by a single command:
+ the live file is created or edited by hand on the server, with an editor, as the service user, and holds only
+ the SHA-256 fingerprints of the signing certificates of the Android app (see `docs/play-store-twa.md`).
+ Before editing, back the live file up:
+ ```bash
+ sudo cp -a <DOCROOT>/obiettivi/.well-known/assetlinks.json <BACKUP_DIR>/
+ ```
+ Do not commit a real keystore. See `docs/play-store-twa.md`.
+ ### 4.2 nginx vhost
+ The 2.0.0 vhost adds `location = /.well-known/assetlinks.json`. Back up the live file, apply the package
+ diff, test, then reload. If `nginx -t` fails, restore the backup and stop.
+ ```bash
+ STAMP=$(date +%Y%m%d-%H%M%S)
+ sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP
+ sudo patch --dry-run /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
+ sudo patch /etc/nginx/sites-available/sensorlens < nginx/sensorlens-vhost.diff
+ sudo nginx -t && sudo systemctl reload nginx
+ ```
+ If the package has no diff and you are installing the vhost from the repo instead:
+ ```bash
+ STAMP=$(date +%Y%m%d-%H%M%S)
+ sudo cp -a /etc/nginx/sites-available/sensorlens /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP
+ sed -e 's#<SERVER_NAME>#sensorlens.example.org#g' -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' \ deploy/nginx/sensorlens | sudo tee /etc/nginx/sites-available/sensorlens >/dev/null
+ sudo nginx -t && sudo systemctl reload nginx
+ ```
+ ### 4.3 Site files, service worker first
+ Copy the site files with the shared block of section 2.1: it backs up the page and the service worker, copies
+ everything except the server-generated files and `index.html`, then installs `sw.js` before `index.html`, so a
+ reload never pairs a new page with the previous service worker. Nothing else is copied by hand.
+ Check from outside:
+ ```bash
+ curl -sI https://<SERVER_NAME>/sw.js | grep -i -E '^cache-control|^content-type'
+ curl -so /dev/null -w '%{http_code}\n' https://<SERVER_NAME>/.well-known/assetlinks.json # 200
+ curl -so /dev/null -w '%{http_code}\n' https://<SERVER_NAME>/ # 200
+ ```
+ The service worker cache for 2.5.0 is `sensorlens-v2-6`. Older releases used `sensorlens-v2-5` (2.4.0), `sensorlens-v2-4` (2.3.0), `sensorlens-v2-3` (2.2.0) and `sensorlens-v2-1` (2.0.0); activation deletes older `sensorlens-*` caches.
+ No unit, updater, or `daemon-reload` change is required for 2.5.0.
+ ### 4.4 Rollback to 0.17.0
+ Restore the three backups, then the nginx backup from the same `STAMP`. `nginx -t` before the reload.
+ Keep the `sw.js` location block in the restored vhost so browsers can fetch the old worker.
+ ```bash
+ sudo cp -p <DOCROOT>/obiettivi/sw.v0.17.0.js <DOCROOT>/obiettivi/sw.js
+ sudo cp -p <DOCROOT>/obiettivi/manifest.v0.17.0.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest
+ sudo cp -p <DOCROOT>/obiettivi/index.v0.17.0.html <DOCROOT>/obiettivi/index.html
+ sudo cp -a /etc/nginx/sites-available/.sensorlens.bak-0.17.0-$STAMP /etc/nginx/sites-available/sensorlens
+ sudo nginx -t && sudo systemctl reload nginx
+ ```
+ The 0.17.0 worker (`sensorlens-v9m-8`) deletes `sensorlens-v2-1-*` on activation. To drop the installed
+ worker entirely, use `rollback/sw.js` as in section 3.
[docs/DEPLOY.md#deploy-site]
+ ```bash
+ sudo rsync -a -i --dry-run --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/
+ sudo rsync -a --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/
+ sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/sw.js <DOCROOT>/obiettivi/sw.js
+ sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/index.html <DOCROOT>/obiettivi/index.html
+ ```
[docs/DEPLOY.md#deploy-first-install]
+ ```bash
+ sudo rsync -a --ignore-existing site/lenses.json site/fotocamere.json site/update-status.json site/resolving-power.json <DOCROOT>/obiettivi/
+ sudo rsync -a --ignore-existing site/lens-img/ <DOCROOT>/obiettivi/lens-img/
+ sudo rsync -a --ignore-existing site/cam-img/ <DOCROOT>/obiettivi/cam-img/
+ ```
~~~~
