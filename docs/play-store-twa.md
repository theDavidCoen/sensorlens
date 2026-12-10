# Play Store TWA

SensorLens on Android is a Trusted Web Activity built with Bubblewrap 1.28.1. When Digital Asset Links verify, Chrome renders `https://www.sensorlens.it/` full screen. This file is the recipe David runs on his machine. It contains no keystore, no password, no real fingerprint, and no personal path.

CI does not sign and does not upload. David builds the AAB and uploads it to the Play internal track. Production is a later, separate OK.

This pull request stays a draft across two commits. This commit is the scaffolding. The next commit, on `feat/play-twa`, replaces the assetlinks placeholder with the two public SHA-256 strings and records the build row in `docs/play-builds.md`. Merge waits for that commit, the operator deploy, the human proof, QA `PASS`, review `APPROVE`, and David's written `co-review ok`.

## What this repository holds

- `android/twa-manifest.json` is the only tracked Bubblewrap manifest. `signingKey.path` is the placeholder `/nonexistent/sensorlens-upload.keystore`. The alias is `sensorlens`.
- `twa-build/` is gitignored. The copy whose `signingKey.path` is the real absolute path lives only there.
- On this commit, `site/.well-known/assetlinks.json` has one statement and the placeholder `REPLACE_WITH_SHA256_FINGERPRINT_FROM_BUBBLEWRAP`.
- `deploy/nginx/sensorlens` already has `location = /.well-known/assetlinks.json`. This task does not edit nginx.
- `SHARE_CTA` and `shareCard()` in `src/v2/app.js` stay as they are. Do not add a store URL.
- `APP_VERSION`, `site/index.html`, `site/sw.js`, `site/privacy-cookie.html`, the web manifest, and the icons stay as they are. About keeps showing the site `APP_VERSION`. `2.3.1` is reserved for the Firefox navigation fix.

## Tools and version policy

- Node.js 18 or newer.
- JDK 17. Bubblewrap 1.28.1 reads a `17.0` release string and rejects other majors, including 21.
- Pin `@bubblewrap/cli@1.28.1`. It depends on `@bubblewrap/core` at `^1.28.1`. Stop if the resolved core version is not `1.28.1`. The 1.28.1 Gradle template hardcodes `compileSdkVersion 36` and `targetSdkVersion 36`. Those two fields are not in `twa-manifest.json`. `minSdkVersion` 24 is the SDK value the manifest carries.
- `appVersion` stays `2.3.0`. `appVersionCode` starts at 1 and increases by 1 on each later upload. A web-only release does not get a new AAB.

## 1. Create the upload key

Run this on David's machine. The keystore file is outside the checkout:

```bash
keytool -genkeypair -alias sensorlens -keyalg RSA -keysize 2048 -validity 10000 \
  -keystore /absolute/path/outside/the/checkout/sensorlens-upload.keystore
```

Do not pass `-storepass` or `-keypass`. On JDK 17, `keytool` asks for the store password and then asks for it again. The store password is at least 6 characters. Use a password made only of letters and digits. It then asks for a distinguished name, in this order: first and last name, organizational unit, organization, city or locality, state or province, and a two-letter country code. Each prompt shows `[Unknown]`. Press Enter to keep Unknown, or type the value you want. A single dot is stored as a dot. Do not type a dot to leave a field empty. The next prompt is `Is CN=..., OU=..., O=..., L=..., ST=..., C=... correct?` and the default is `no`. Pressing Enter answers no, starts again at `What is your first and last name?`, and writes no keystore. Type `yes` to create the key. JDK 17 does not ask for a key password. The store is PKCS12. A different key password is ignored, and `jarsigner` then fails with `key associated with sensorlens not a private key`. There is one password. At Bubblewrap's two prompts (the keystore password and the key password), and in `BUBBLEWRAP_KEYSTORE_PASSWORD` and `BUBBLEWRAP_KEY_PASSWORD`, enter the same store password. Put that password in the password manager and keep one encrypted backup. The keystore and the password stay out of git, GitHub Actions, agent transcripts, and the docroot.

`validity` 10000 is 10000 days, which is more than 25 years. The alias is `sensorlens`. The algorithm is RSA 2048.

That same absolute path is the only `--signingKeyPath`, and it is the only `signingKey.path` written into the `twa-build` copy. A `keytool` command without `-keystore` uses `~/.keystore` and can modify that file. Do not omit `-keystore`.

The absolute path passed to `--signingKeyPath` may contain only letters, digits, `/`, `.`, `_`, and `-`. The example path above is safe. Quoting the path in the shell does not fix the later `jarsigner` command. `@bubblewrap/cli@1.28.1` replaces the quoted manifest path with the raw `--signingKeyPath` value, then runs `jarsigner` through `child_process.execFile` with `shell: true`. Bubblewrap does not put quotes back around that flag.

## 2. Build the AAB

From the repository root:

```bash
mkdir -p twa-build
cp android/twa-manifest.json twa-build/twa-manifest.json
```

Edit only `twa-build/twa-manifest.json`. Set `signingKey.path` to the absolute keystore path from step 1. Leave `android/twa-manifest.json` on `/nonexistent/sensorlens-upload.keystore`.

Confirm the resolved `@bubblewrap/core` version, and stop if the printed line is not `1.28.1`. This finds the CLI package npm just installed and reads the core package next to it. It does not run `bubblewrap`:

```bash
npm exec --yes --package=@bubblewrap/cli@1.28.1 -- bash -c 'BIN=$(command -v bubblewrap); ROOT=$(dirname "$(dirname "$BIN")"); node -p "require(\"$ROOT/@bubblewrap/core/package.json\").version"'
```

Then build from inside `twa-build`. Do not pass `--directory` or `--manifest`. Gradle, `zipalign`, and `jarsigner` run in the current directory. From the repository root, `./gradlew` is not the generated project.

The first Bubblewrap command below is `update`. Before that command runs, `@bubblewrap/cli@1.28.1` loads `~/.bubblewrap/config.json`. When that file has no `jdkPath` or no `androidSdkPath`, the CLI asks three questions and saves the answers. Later commands reuse them.

- Install the JDK? The default is Yes, and that download is JDK 17. Yes matches this recipe. No asks for a path to a JDK 17 you already have.
- Install the Android SDK? The default is Yes. No asks for a path to an SDK you already have.
- Agree to the Android SDK terms at https://developer.android.com/studio/terms.html ? The default is No. Pressing Enter rejects the terms. The CLI then exits 1 with `Downloading Android SDK failed because Terms and Conditions was not signed.` and `update` does not run. Answer Yes to the terms.

```bash
cd twa-build
npx --yes @bubblewrap/cli@1.28.1 update --skipVersionUpgrade
npx --yes @bubblewrap/cli@1.28.1 build --signingKeyPath /absolute/path/outside/the/checkout/sensorlens-upload.keystore
sha256sum app-release-bundle.aab
```

`update --skipVersionUpgrade` has to run first. It writes `manifest-checksum.txt` and generates `./gradlew`. The first update ignores a missing generated directory. Without the checksum, `build` calls update, adds 1 to `appVersionCode`, and can prompt for a new version name. That would upload `versionCode` 2.

`update` needs network because it fetches `iconUrl`.

There is one password. At Bubblewrap's two prompts (the keystore password and the key password), and in `BUBBLEWRAP_KEYSTORE_PASSWORD` and `BUBBLEWRAP_KEY_PASSWORD`, enter the same store password. If only one of the variables is set, the CLI asks at the prompt. Use a password made only of letters and digits. At least 16 characters is the length to use. Generate it in Vaultwarden with symbols turned off. Bubblewrap passes each password to `jarsigner` inside double quotes and runs that command with `shell: true`, without escaping the password, so `$`, a backtick, a double quote, and a backslash are altered by the shell. The prompt rejects a password shorter than 6 characters. Do not commit either variable.

The signed bundle is `twa-build/app-release-bundle.aab`. Hash that file. `twa-build/app/build/outputs/bundle/release/app-release.aab` is unsigned. Do not upload the unsigned file.

After `update`, and again after `build`, check `twa-build/app/build.gradle`. These values must be present:

```
compileSdkVersion 36
targetSdkVersion 36
versionCode 1
versionName "2.3.0"
```

Stop if any of them differ.

Do not run `bubblewrap init`. Do not run `bubblewrap build` against `android/twa-manifest.json`. Do not run `bubblewrap play publish`. Do not run `bubblewrap fingerprint add`. `fingerprint add` writes into the manifest it was pointed at. `bubblewrap fingerprint` reads the local keystore and cannot produce the Play app-signing certificate.

## 3. Upload to the internal track

David uploads `twa-build/app-release-bundle.aab` in Play Console, on the internal testing track, by hand.

- Application id: `it.sensorlens.app`
- Store title and launcher name: SensorLens
- Category: Photography
- Privacy policy URL: `https://www.sensorlens.it/privacy-cookie.html`
- Contact: `info@davidcoen.it`

After the upload, send the lead the build row for `docs/play-builds.md`: date, CLI `1.28.1`, core `1.28.1`, the JDK version string, `appVersion` `2.3.0`, `appVersionCode` `1`, and the sha256 of `twa-build/app-release-bundle.aab`. The executor commits that row with the fingerprint commit. Leave out the keystore path and both passwords.

## 4. Fingerprints

The app-signing SHA-256 exists only after the first Play upload. The upload-key SHA-256 can be printed earlier. It is not the app-signing certificate.

Upload key, using the same keystore path as step 1:

```bash
keytool -list -v -alias sensorlens \
  -keystore /absolute/path/outside/the/checkout/sensorlens-upload.keystore
```

Read the SHA-256 line. `keytool -list -v` prints a label and then the fingerprint, in the form `SHA256:` followed by colon-separated hex groups. Copy the hex groups only. Do not copy the `SHA256:` label. Use uppercase letters. Do the same for the app-signing value from Play Console. Commit 2 stores those two strings and nothing else.

App-signing key: Play Console, App integrity. Copy that SHA-256.

Send both public strings to the lead. The executor puts them in the existing statement in `site/.well-known/assetlinks.json`: relation `delegate_permission/common.handle_all_urls`, namespace `android_app`, package name `it.sensorlens.app`, both values in `sha256_cert_fingerprints`. That commit goes through CI and QA again. This scaffolding commit does not write real fingerprints.

Claim only `https://www.sensorlens.it/`. `handle_all_urls` is for that host. There are no extra trusted origins. `https://sensorlens.it/` stays a Cloudflare 301 to www. `https://sensorlens.davidcoen.it/` stays unverified.

## 5. Operator deploy

Do this only with David's OK, and only from the fingerprint commit. Copy the committed file to `<DOCROOT>/obiettivi/.well-known/assetlinks.json`. The commands are in `docs/DEPLOY.md`.

The vhost location is already in `deploy/nginx/sensorlens`. On 2026-12-10, `https://www.sensorlens.it/.well-known/assetlinks.json` returned nginx `404` `text/html`, because the live vhost was still serving `location / { return 404; }`. The file on disk and the committed location are both required. Either one alone still returns 404. Installing that already committed location also waits for David's OK. This pull request does not edit nginx.

Verification:

```bash
curl -fsSI https://www.sensorlens.it/.well-known/assetlinks.json
```

Acceptance: HTTP 200, `Content-Type` is `application/json` (a charset parameter is still that type), and there is no `Location` header.

Statement list. Both fingerprints must appear:

`https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://www.sensorlens.it&relation=delegate_permission/common.handle_all_urls`

The origin serves `.json` as `application/json` through Python's `SimpleHTTPRequestHandler`. If the live `Content-Type` is anything else, including `text/html`, stop and ask David. A Content-Type fix would be an nginx change, which this recipe leaves out.

Google and Chrome cache Digital Asset Links. A URL bar on the first launch after a correct deploy can be that cache. Compare the curl result and the statement-list response with the committed file before changing the fingerprints again.

## 6. Data safety

Declare the nginx combined access log. The fields are IP, time, path, status, bytes, referer, and user agent. `site/privacy-cookie.html` already describes that log. This task does not edit that page.

- Collected: yes.
- Shared: no.
- Tracking: no.
- Purpose: App functionality only. David amendment, 2026-12-10 13:38 Europe/Rome. Do not select security, fraud prevention, or compliance.
- Encrypted in transit: yes. That is the Play answer for HTTPS. It is not an extra data type.
- Device or other identifiers: select this Play checkbox only because the log contains the IP and the user agent. Do not add any other Play data type. The referer can be another site's URL. Do not add a web browsing history type for it.
- On-device kit (`localStorage` key `sensorlens.v2` and IndexedDB `sensorlens-v2`): not collected.
- Account: no.

## 7. Content rating

The lead fills the IARC questionnaire in Play Console.

- Expected rating: PEGI 3.
- Target ages: 16-17 and 18+.
- No ads.
- No in-app purchases.
- Sharing only when the user starts it.

## 8. Store listing

Category: Photography. Launcher name and store title: SensorLens. Contact: `info@davidcoen.it`. Privacy policy URL: `https://www.sensorlens.it/privacy-cookie.html`.

Italian listing prose is a placeholder until David approves the text the lead writes outside this repository. The repository may hold the approved listing after that approval. Store creative is produced outside this pull request.

## 9. Closed testing

Internal track first. Closed testing is 12 testers for 14 days, recruited by David. A URL bar is expected while assetlinks still has the placeholder. Full screen, with no URL bar, is expected only after the fingerprint deploy and Digital Asset Links verification.

Production needs a separate OK.

## 10. Manifest fields

Bubblewrap 1.28.1 loads `twa-manifest.json` with these fields:

- `packageId` `it.sensorlens.app`
- `host` `www.sensorlens.it`
- `name` and `launcherName` `SensorLens`
- `startUrl` `/`
- `fullScopeUrl` unset, so the intent filter covers the whole www host. The generated manifest adds `pathPrefix` only when that pathname is something other than `/`.
- `display` `standalone`
- `orientation` `natural`
- `themeColor` and `themeColorDark` `#4F3AD6`
- `navigationColor` and `navigationColorDark` `#0B1226`
- `navigationDividerColor` and `navigationDividerColorDark` unset. The loader defaults are `#00000000` and `#000000`.
- `backgroundColor` `#0B1226` (splash)
- `iconUrl` `https://www.sensorlens.it/icon-512.png` (file `site/icon-512.png`)
- `maskableIconUrl` `https://www.sensorlens.it/icon-maskable-512.png` (file `site/icon-maskable-512.png`)
- `webManifestUrl` `https://www.sensorlens.it/manifest.webmanifest`
- `appVersion` `2.3.0`. The loader assigns `appVersionName` from this field. A file that has only `appVersionName` loads an empty version name.
- `appVersionCode` 1
- `minSdkVersion` 24
- `fallbackType` `customtabs`
- `enableNotifications` false
- `splashScreenFadeOutDuration` 300. The file constructor has no default. The Gradle template prints the value straight into `app/build.gradle`.
- Shortcuts, each with `name`, `shortName`, `url`, and `chosenIconUrl` `https://www.sensorlens.it/icon-192.png`:
  - Calcola, Calcola, `https://www.sensorlens.it/?mobile=1&tab=calcola`
  - Esplora, Esplora, `https://www.sensorlens.it/?mobile=1&tab=esplora`
  - Il mio corredo, Corredo, `https://www.sensorlens.it/?mobile=1&tab=corredo`
  - Guida, Guida, `https://www.sensorlens.it/?mobile=1&tab=guida`
- `signingKey.path` `/nonexistent/sensorlens-upload.keystore` and `signingKey.alias` `sensorlens`. The object has no password field.
- `additionalTrustedOrigins`, `features`, `serviceAccountJsonFile`, and `fingerprints` unset.

The 1.28.1 constructor assigns `packageId`, `host`, `name`, `themeColor`, `navigationColor`, `backgroundColor`, `enableNotifications`, `startUrl`, `splashScreenFadeOutDuration`, `signingKey`, and `appVersion` with no default. This manifest sets every one of those. No further required field was missing.

## 11. CI and proof

CI is `.github/workflows/ci.yml`: `actions/checkout@v4` with `fetch-depth: 0`, Python 3.12, then `scripts/run-tests.sh`. Lint is absent. Typecheck is absent. There is no Android build in CI.

The runnable stack is the live site at `https://www.sensorlens.it/`. This pull request does not change that site. The web baseline is tag `v2.3.0`. There is no previous TWA, so the device baseline is the first human recording.

Device proof is human. David attaches the `keytool -list -v` output (upload SHA-256), the Play app-signing SHA-256, the curl result, the statement-list response showing both fingerprints, and a screen recording of an internal or closed-track install on a phone with Chrome and no URL bar, then airplane mode with the four tabs working. This recipe does not claim a device run or an emulator run.

## 12. What stays out of git

- `*.jks`, `*.keystore`, `android.keystore`, `*.aab`, `*.apk`
- `/twa-build/` and everything under `/android/` except `android/twa-manifest.json`
- The keystore passwords and the real keystore path
- A Play service-account JSON
