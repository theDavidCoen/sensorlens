# Play Store TWA

SensorLens 2.0.0 is a mobile-first PWA. The Android app is a Trusted Web Activity (TWA): Chrome renders `https://www.sensorlens.it/` full screen, with no browser chrome. This document is the fill-in checklist. It does not contain a keystore, a password, or a real signing fingerprint.

The phone UI is what a TWA opens. Desktop browsers keep the classic page. See the README section "Mobile".

## 1. Host requirements

- Serve the site on HTTPS at the origin in `site/manifest.webmanifest` (`id`, `start_url`, and `scope` are `/`).
- `GET /manifest.webmanifest` returns the manifest (`display: standalone`, `orientation: natural`, maskable icons at 192 and 512).
- `GET /sw.js` returns 200 with `Cache-Control: no-cache`.
- `GET /.well-known/assetlinks.json` returns 200 and `Content-Type: application/json`.
- The nginx vhost has an exact location for that file. The file in this repo is a template.

## 2. Digital Asset Links

1. Build the TWA once with Bubblewrap (step 3) so Android gives you the SHA-256 of the upload certificate.
2. Edit `site/.well-known/assetlinks.json`.
3. Replace `REPLACE_WITH_SHA256_FINGERPRINT_FROM_BUBBLEWRAP` with that fingerprint. Keep the colon-separated form (`AA:BB:...`).
4. Set `package_name` to the application id you pass to Bubblewrap. The template uses `it.sensorlens.app`.
5. Deploy the file to `https://www.sensorlens.it/.well-known/assetlinks.json`.
6. Confirm it:

```bash
curl -fsS https://www.sensorlens.it/.well-known/assetlinks.json
```

Google's statement list tester should report a match for the package and the fingerprint. A mismatch (wrong host, redirect, or fingerprint) makes the TWA open with a URL bar.

Do not commit the real fingerprint if the keystore is private to one machine and you would rather keep the published file only on the server. The repository copy stays a template until you choose to publish the fingerprint. Never commit the keystore or its password.

## 3. Bubblewrap

Install Node.js 18 or newer and the Bubblewrap CLI. You also need a JDK and Android SDK, which Bubblewrap can download on first run.

```bash
npm install -g @bubblewrap/cli
bubblewrap init --manifest=https://www.sensorlens.it/manifest.webmanifest
```

When init asks:

- Package id: `it.sensorlens.app` (same as assetlinks).
- Name: SensorLens.
- Launcher name: SensorLens.
- Theme color `#4F3AD6`, background `#0B1226`.
- Start URL: `https://www.sensorlens.it/?mobile=1` is optional. A phone or tablet TWA sets `display-mode: standalone` and a coarse pointer, so the phone UI turns on at the default start URL `/`. A wide desktop window with a fine pointer stays on the classic page.
- Signing key: create a new keystore when asked, or pass an existing one. Store it outside the git repo.

Then:

```bash
bubblewrap build
bubblewrap install   # local device check
```

`bubblewrap fingerprint` prints the SHA-256 to put in assetlinks. Generate the assetlinks file from the same key:

```bash
bubblewrap fingerprint add
bubblewrap fingerprint generateAssetLinks
```

Copy the fingerprint into `site/.well-known/assetlinks.json` and deploy before the Play review. The TWA and the statement list must use the same certificate. Play App Signing adds a second certificate (the app signing key). Put both fingerprints in `sha256_cert_fingerprints` if Play re-signs the app: the upload key and the app signing key.

## 4. Play Console checklist

- Create the app. Application id matches assetlinks.
- Store listing: Italian short description, screenshots of the phone UI (390 wide is the layout width), a 512 icon. The maskable icons in `site/` are the launcher source.
- Category: photography or tools.
- Privacy policy URL: `https://www.sensorlens.it/privacy-cookie.html`.
- Data safety: no account, no data collected on a server. The kit, the wishlist, and the optional EXIF counts stay on the device (`localStorage` key `sensorlens.v2` and IndexedDB `sensorlens-v2`). Say so.
- Content rating questionnaire.
- Target API level: whatever Play requires on the day you ship. Bubblewrap's Android project picks this up from the SDK you installed. Raise `targetSdkVersion` in the generated project if Play rejects it. That project is generated locally. It is not in this repo.
- Release: internal testing first. Confirm the TWA opens without a URL bar and that airplane mode still opens all four tabs (the service worker precaches the shell, the catalogues, and the guide, which lives in the page).
- Roll out to production only after that check. Tagging and deploying the site are separate from this repository's pull request.

## 5. What the TWA must not ship

- No keystore (`.jks`, `.keystore`), no `android.keystore`, no password in git.
- No fake fingerprint left in the published assetlinks file. The placeholder string will fail verification on purpose.
- No change to the desktop page. The TWA is a phone display mode. The classic UI stays available with `?mobile=0`.
- Replace `PLAY_STORE_URL` in `src/v2/app.js` before launch. The current value is `https://play.google.com/store/apps/details?id=PLACEHOLDER` and is only a download line on the profile share card.
