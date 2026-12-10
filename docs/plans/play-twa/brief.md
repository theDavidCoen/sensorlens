# Brief

Play Store Trusted Web Activity for SensorLens. Confirmed by David Coen on 2026-12-10 (13:00 Europe/Rome), "ok" to all defaults. Items 15 and 16 are done by the lead outside the repo.

The cascade-dev-flow README names no directory for plan artifacts. These files live in `docs/plans/play-twa/`.

**Goal:** Android Trusted Web Activity for SensorLens via Bubblewrap, ready for the Play internal track and then a closed test (12 testers, 14 days, recruited by David). Production is a later separate OK, not part of this task.

**In scope:** `android/twa-manifest.json`, `.gitignore`, `docs/play-store-twa.md`, `docs/DEPLOY.md` (the assetlinks deploy steps), `docs/play-builds.md` (template only on this commit), `scripts/run-tests.sh`, a Python test, `CHANGELOG.md`, and these plan artifacts. `site/.well-known/assetlinks.json` stays the single placeholder on this commit.

**Out of scope:** merge, tag, release, deploy, and marking the pull request ready for review. Edits to `site/index.html`, `site/sw.js`, `site/privacy-cookie.html`, `src/v2/logic.js`, `src/v2/app.js`, `APP_VERSION`, any nginx file, the web manifest, or the icons. Commit 2 (the two public SHA-256 values and the real build row). Key generation. `bubblewrap build`, `init`, `play publish`, and `fingerprint add`. Any claim of a device or emulator run. `SHARE_CTA` and `shareCard()` stay unchanged. `2.3.1` is reserved for the separate Firefox navigation fix.

**Exemption (human):** `exemption: any-other`

**Risk (human):** `risk: security-sensitive` (app signing, upload key custody, Digital Asset Links)

**Product signals (human):**

- `data collection: yes`. The nginx combined access log on the server records IP, time, path, status, bytes, referer, and user agent. Play Data safety: collected, not shared, not for tracking, encrypted in transit, purpose App functionality only. The on-device kit is not collected.

David amendment, 2026-12-10 13:38 Europe/Rome: the Play Data safety purpose for that log is only "App functionality". The 13:00 confirmation had named security, fraud prevention, and compliance. Those three are not selected. Fields, collected, not shared, not for tracking, encrypted in transit, on-device kit not collected, and no account stay as they were.

- `account system: no`

**Execution:** new `grok-4.7`, `reasoning_effort=xhigh`, `fast=false`. One same-params follow-up, then stop for David. This is the security-sensitive start.

**Judgment:** `grok-4.7`, `reasoning_effort=xhigh`, `fast=false`. Co-review by David before merge.

**Credit:** not approved. First-party models only. This brief does not contain `credit: approved`.

**Best-of-N (human):** `best-of-n: no`

**Acceptance:**

- CI: `.github/workflows/ci.yml`, `actions/checkout@v4` with `fetch-depth: 0`, Python 3.12, `scripts/run-tests.sh`.
- Lint: `absent`.
- Typecheck: `absent`.
- No Android build in CI.
- `scripts/run-tests.sh` green locally and in CI, including `tests/v9n` and the new TWA checks.
- `git diff --exit-code v2.3.0 -- site/index.html site/sw.js site/privacy-cookie.html src/v2/logic.js src/v2/app.js`
- This commit's assetlinks file has exactly one statement and only the placeholder `REPLACE_WITH_SHA256_FINGERPRINT_FROM_BUBBLEWRAP`.
- `git ls-files` shows no `*.jks`, `*.keystore`, `*.aab`, `*.apk`, nothing under `twa-build/`, and nothing under `android/` except `twa-manifest.json`.

**Full stack:** the live site `https://www.sensorlens.it/`. This pull request does not change the page, the service worker, or the privacy page, and it does not relaunch the stack.

**Devices:** a phone with Chrome, on the internal track and then the closed track. The executor does not run a device or an emulator.

**Device proof:** `human`. David attaches `keytool -list -v` (upload SHA-256), the Play app-signing SHA-256, `curl -fsSI` of `https://www.sensorlens.it/.well-known/assetlinks.json` (200, `application/json`, no `Location` header), the statement-list response showing both fingerprints, and a screen recording of an internal or closed-track install with no URL bar, then airplane mode with the four tabs working. QA fails the pull request when those artifacts are missing. They are not expected on this scaffolding commit, because the fingerprints do not exist yet.

**Baseline:** web baseline is tag `v2.3.0` (same commit as `main` at the start of this task). There is no previous TWA. The device baseline is the first human recording.

**Proving artifacts:** green CI run for this commit. The human artifacts in Device proof are attached after the fingerprint commit, the operator deploy, and the install. This scaffolding commit does not claim them.

**Open questions:** settled by David on 2026-12-10. No deferral.

1. Risk: security-sensitive.
2. Exemption: any-other. Account: no.
3. Data collection: yes, as above.
4. `applicationId` `it.sensorlens.app`. Launcher name and store title SensorLens. Category Photography.
5. Commit only `android/twa-manifest.json`. Gitignore the generated Gradle tree, `*.jks`, `*.keystore`, `android.keystore`, `*.aab`, `*.apk`. Keystore path outside the checkout.
6. David builds and uploads the AAB on his machine. CI never signs or uploads. Pin `@bubblewrap/cli@1.28.1`. Record CLI version, JDK, and AAB sha256 in a build note.
7. David generates the upload key with `keytool` on his machine (RSA 2048, alias `sensorlens`, validity at least 25 years). Keystore and password in his password manager plus one encrypted backup. Never in git, Actions, agents, or the docroot.
8. `appVersion` `2.3.0`, `appVersionCode` 1, plus 1 per upload. Web-only releases need no new AAB. About keeps showing the site `APP_VERSION`.
9. `minSdk` 24, `targetSdk` 36, `compileSdk` 36, orientation `natural`, `fallbackType` `customtabs`, `enableNotifications` false.
10. Store icon `site/icon-512.png`. `iconUrl` that file. `maskableIconUrl` `site/icon-maskable-512.png`. Splash `#0B1226`. Theme `#4F3AD6`. No icon or web manifest edits.
11. Launch URL `/` on `www.sensorlens.it`. Scope `/`. Keep the web shortcuts. No service worker change.
12. Claim only `https://www.sensorlens.it/`. The apex stays a Cloudflare 301. `sensorlens.davidcoen.it` stays unverified. After the first internal upload David provides the Play app-signing SHA-256 and the upload SHA-256. The executor commits both public strings to `site/.well-known/assetlinks.json` in a later commit (CI and QA again). The server operator then deploys the existing location from `deploy/nginx/sensorlens` with David's OK. Acceptance: `curl -fsSI` returns 200, `application/json`, no redirect.
13. `handle_all_urls` for www only. No extra trusted origins. `SHARE_CTA` and `shareCard()` unchanged.
14. Privacy URL `https://www.sensorlens.it/privacy-cookie.html` unchanged. Contact `info@davidcoen.it`.
15. Store creative and Italian listing text are produced by the lead outside this pull request and approved by David. The repo may hold the approved listing text.
16. The IARC questionnaire is filled by the lead in Play Console (PEGI 3 expected, target ages 16-17 and 18+, no ads, no IAP).
17. The task is done when the internal install is verified, the listing is ready, and the closed track is open.
18. This pull request must not change `APP_VERSION`, `site/index.html`, `site/sw.js`, or `site/privacy-cookie.html`. `2.3.1` is reserved for the separate Firefox navigation fix.
19. Device proof is human (see Device proof).

**Context:** repository `theDavidCoen/sensorlens`, base `main` at tag `v2.3.0`. Plan review rounds 1 and 2 returned `REVISE`. Round 3 returned `ACCEPT`. Reports: `plan-review-r1.md`, `plan-review-r2.md`, `plan-review-r3.md`.

**Accepted plan:** `docs/plans/play-twa/plan.md` (plan v3).

**Deliverable:** one draft pull request to `main`, branch `feat/play-twa`. This commit is scaffolding only.
