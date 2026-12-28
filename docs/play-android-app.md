# SensorLens Android app

versionName 2.5.0
versionCode 3

This runbook is for David. Continuous integration builds an unsigned release bundle. Nothing in this file signs a bundle, uploads a bundle, or writes the live site. A later candidate uses the next versionCode and keeps versionName 2.5.0. The static test requires this versionCode to match `android/app/build.gradle.kts`.

## 1. Download the unsigned bundle

Download the artifact `sensorlens-2.5.0-unsigned-aab` from the green `android-build` job of the candidate commit. Check the SHA-256 of `app-release.aab` against the hash recorded on the pull request. Do not rebuild the bundle for signing.

```bash
sha256sum app-release.aab
```

## 2. Privacy page

The privacy page update is a separate step with its own approval. It must be live before the candidate goes to Play, because the Play privacy URL points at that page. This runbook does not perform that step and does not write the live site.

## 3. Sign on David's machine

The password is typed at the prompt. It is never placed on the command line and never written in chat. The keystore stays outside this repository.

```bash
jarsigner -keystore /home/david/keys/sensorlens-upload.keystore -sigalg SHA256withRSA -digestalg SHA-256 app-release.aab sensorlens
jarsigner -verify -verbose -certs app-release.aab
keytool -printcert -jarfile app-release.aab
sha256sum app-release.aab
```

The certificate SHA-256 must equal the upload key certificate SHA-256 recorded on 10 December. Record the tool versions next to the hash on the pull request.

## 4. Digital Asset Links

The Digital Asset Links file stays as it is. Section 4.1 of `docs/DEPLOY.md` describes the manual check. This runbook does not edit that file. The two Play fingerprints are the upload certificate and the app signing certificate. They are described here in prose and are not written into the repository copy.

## 5. Data safety and upload

The lead updates Data safety after David approves the wording. The store listing says the calculator works offline and the catalogue updates when online. It does not claim a from-scratch native app. David uploads the signed bundle to Internal testing with Italian release notes. Production, closed testing, and open testing are outside this runbook.

## 6. Phone proof

David and the lead run the recording checklist on the Xiaomi 13T Pro and the Samsung S26. The kit is empty on purpose. Before the update, each phone records the package dump and the WebView dump. After the update, the same two dumps are recorded again. The recording shows the Play update, Chrome disabled or the documented fallback, airplane mode, a cold start with no address bar, the calculation 23 mm f/1.8 on APS-C giving 35 mm f/2.8, the four tabs, the keyboard, the kit surviving a force close, the back button, backup save and import, share, theme bars, shortcuts, an external link, and the online catalogue check.

## 7. What this runbook does not do

It does not place a keystore or a password in git. It does not sign in continuous integration. It does not upload to Play by itself. It does not change the live Digital Asset Links file.
