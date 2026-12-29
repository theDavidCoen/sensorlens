# Plan WMSE-27: SensorLens 2.6.0, Guida alle Pose download card

Status: APPROVED, 2026-12-28. Plan Review Round 3 ended APPROVE by `bc-63b848e4-17a7-5000-8dc7-a9438ca5a377`. Brief: `docs/plans/wmse27-brief.md`. Review: `docs/plans/wmse27-plan-review.md`. Human lines (David, unchanged): exemption `any-other`, risk `normal`, data collection `no`, account system `no`, flow `classic`. Agents never merge, tag or release.

Verified against `theDavidCoen/sensorlens` main at the 2.5.0 Android app merge. Line numbers below are at that commit. If a line has moved, the function name decides.

## 0. What is delivered

One branch `feat/guida-alle-pose-cta` from `main`, one draft PR, version 2.6.0, cache `sensorlens-v2-7`. The phone Guida tab gains a download card for the colour PDF. The classic desktop page is untouched.

## 1. UI markup (`src/v2/app.js`)

In `guidePage()`, immediately after `.sl2-quiz` inside `.sl2-main`, add:

```html
<section class="sl2-pose-cta">
  <span class="ic" aria-hidden="true">${I.down}</span>
  <span class="t"><b>Guida alle Pose</b><small>PDF a colori · 1.000 pose · circa 86 MB · gratuito</small></span>
  <a class="sl2-pose-cta-btn" href="https://nextcloud.davidcoen.it/s/mBb2WHCQ5WxWP5A/download" target="_blank" rel="noopener noreferrer">Scarica</a>
</section>
```

The card remains visible when `S.gsearch` filters cards or yields `Nessuna scheda trovata.` It is hidden on guide detail `S.guide` and quiz `S.quiz`, because those views replace `guidePage()`. Classic desktop `#home` is untouched.

Class names stay distinct. Do not reuse `.sl2-cta`, `.sl2-quiz` or `.go`.

## 2. CSS (`src/v2/v2.css`)

Prefix selectors with `#sl2` to match the rest of the phone stylesheet.

Layout and geometry:
- `.sl2-pose-cta`: `display:flex; align-items:center; gap:12px; min-height:72px; margin-top:12px; margin-bottom:20px; padding:12px 14px; border-radius:16px; box-sizing:border-box;`
- `.sl2-pose-cta .ic`: `width:48px; height:48px; border-radius:14px; display:grid; place-items:center; flex:none;`
- `.sl2-pose-cta .t`: `flex:1; min-width:0;`
- `.sl2-pose-cta .t b`: `display:block; font-size:15px; line-height:1.25;`
- `.sl2-pose-cta .t small`: `display:block; font-size:12px; line-height:1.35; margin-top:2px;`
- `.sl2-pose-cta-btn`: `display:inline-flex; align-items:center; justify-content:center; min-height:44px; padding:0 16px; border-radius:999px; text-decoration:none; font-family:inherit; font-size:14px; font-weight:700; white-space:nowrap; flex-shrink:0;`

Light theme (all at least 4.5:1, distinct from `#12142C` and `--bg` `#F4F1FA`):
- `.sl2-pose-cta`: `background:#FFF7E8; border:1px solid #E5D3B3;`
- `.sl2-pose-cta .ic`: `background:#B45309; color:#FFFFFF;`
- `.sl2-pose-cta .t b`: `color:#1E1B2E;`
- `.sl2-pose-cta .t small`: `color:#5B4636;`
- `.sl2-pose-cta-btn`, `.sl2-pose-cta-btn:visited`: `background:#9A3412; color:#FFFFFF;`
- `.sl2-pose-cta-btn:focus-visible`: `outline:2px solid #9A3412; outline-offset:2px;`

Dark theme (`html.sl2[data-theme="dark"]`, never `var(--bg)` or `#12142C`, all at least 4.5:1):
- `.sl2-pose-cta`: `background:#2B2118; border:1px solid #6B4F35;`
- `.sl2-pose-cta .ic`: `background:#D97706; color:#1A120B;`
- `.sl2-pose-cta .t b`: `color:#FFF7E8;`
- `.sl2-pose-cta .t small`: `color:#E7D3BC;`
- `.sl2-pose-cta-btn`, `.sl2-pose-cta-btn:visited`: `background:#F59E0B; color:#1A120B;`
- `.sl2-pose-cta-btn:focus-visible`: `outline:2px solid #FDE68A; outline-offset:2px;`

SVG inside `.sl2-pose-cta .ic` inherits `stroke: currentColor` and renders cleanly in both themes. `#sl2 svg.i` already sets `stroke:currentColor`.

## 3. Versioning, SW, Android, privacy and docs

- `src/v2/logic.js` line 7: `APP_VERSION = "2.6.0"`
- Rebuild `site/index.html` with `python3 src/v2/build_v2.py` and verify byte-for-byte reproducibility.
- `site/sw.js` lines 1, 12, 13: `2.6.0`, `sensorlens-v2-7`.
- `site/privacy-cookie.html`:
  - Add `nextcloud.davidcoen.it` to the click-only outbound links list (lines 120-128), stating that clicking the PDF download link leaves SensorLens and Nextcloud's own cookies and policy then apply. Keep "Cliccando quei collegamenti lasci SensorLens" and the visit-time sentence "Durante la visita il browser non chiama altri domini".
  - Keep historical `dalla versione 2.5.0` on line 138. Update only the UA token to `SensorLensApp/2.6.0`.
  - Keep `Ultimo aggiornamento: 25 novembre 2026.` and the existing 4/8/15 December notes. Append a `28 dicembre 2026` integration note for the click-only Nextcloud link and `SensorLensApp/2.6.0`. Zero U+2014 em-dashes.
- `docs/COOKIE-AUDIT.md`:
  - Line 64, preserving prefix `` `sw.js` keeps a versioned cache ``: append `sensorlens-v2-7-*` in `2.6.0`.
  - Section 6: add `nextcloud.davidcoen.it` as a plain click-only outbound `<a href>`.
- `docs/DEPLOY.md` lines 320-321 and `docs/play-android-app.md`, plus matching `[docs/DEPLOY.md]` and `[docs/play-android-app.md]` blocks in `tests/deploy/fixtures/deploy_allowed_lines.txt` (lines 237-238, 264-270): `2.6.0`, `sensorlens-v2-7` (older `sensorlens-v2-6`), `versionCode 5`, `sensorlens-2.6.0-unsigned-aab`.
- `CHANGELOG.md`: insert `## [2.6.0] - 2026-12-28` under `## [Unreleased]`.
- `README.md`: lines 5, 49, 55 (`versionCode 5`), 134 (`sensorlens-v2-7`).
- `android/app/build.gradle.kts`: `versionName = "2.6.0"`, `versionCode = 5`.
- `android/app/src/main/java/it/sensorlens/app/SiteConfig.kt` line 11: `SensorLensApp/2.6.0`.
- `.github/workflows/ci.yml` line 117: `sensorlens-2.6.0-unsigned-aab`.
- Leave historical comments in `scripts/run-tests.sh`, `src/README.md` and `src/v2/build_v2.py` untouched.

## 4. Tests

Update pins:
- `tests/android/test_android_static.py`: move `OLD_CACHE` from `sensorlens-v2-5` to `sensorlens-v2-6` (lines 15-37, 193-220) with updated allow patterns for `docs/DEPLOY.md`, `deploy_allowed_lines.txt`, `test_v9j_pwa.py`, `docs/COOKIE-AUDIT.md`; update lines 133, 232, 291 to `2.6.0` / `SensorLensApp/2.6.0`.
- `tests/v9j/test_v9j_pwa.py`: lines 81-82 `sensorlens-v2-7-core`; lines 144-145 seed `sensorlens-v2-6-core` and `sensorlens-v2-6-runtime`; line 152 require `any(k.startswith("sensorlens-v2-7-"))` AND assert `"sensorlens-v2-6-core" not in keys` and `"sensorlens-v2-6-runtime" not in keys`.
- Cache pins in `tests/v9l/test_v9l.py` (127), `tests/v9l2/test_v9l2.py` (28), `tests/v9m/test_v9m_canonical.py` (85), `tests/v9m/test_v9m_favicon.py` (44), `tests/v9m/test_v9m_install.py` (129), `tests/v9n/test_v9n.py` (76-77), `tests/v9o/test_v9o.py` (49-50), `tests/v9j/test_v9j2_text.py` (40), `tests/v9j/test_v9j_cameras.py` (77).
- `tests/v2/test_v2_mobile.py` line 2 docstring and lines 1562-1566 (`sensorlens-v2-7` / `ver == "2.6.0"`).
- `android/app/src/test/java/it/sensorlens/app/SitePolicyTest.kt` line 13: `SensorLensApp/2.6.0`.
- `android/app/src/androidTest/java/it/sensorlens/app/full/CatalogueTest.kt` line 206: `SensorLensApp/2.6.0`.
- `tests/android/catalogue_test_server.py` line 463: `SensorLensApp/2.6.0`.

New tests:
- `tests/v2/test_v2_mobile.py`:
  - Mobile Guida tab renders `.sl2-pose-cta` immediately below `.sl2-quiz` with exact `href="https://nextcloud.davidcoen.it/s/mBb2WHCQ5WxWP5A/download"`, `target="_blank"`, `rel="noopener noreferrer"`.
  - Computed background of `.sl2-pose-cta` differs from `.sl2-quiz` in both light and dark themes, and in dark theme differs from `#12142C` / `--bg`.
  - `.sl2-pose-cta-btn` height `>= 44px`, computed `text-decoration-line == "none"`.
  - Guide search (`#sl2-gq`): type a partial matching query AND a non-matching query (`Nessuna scheda trovata.`), verifying `.sl2-pose-cta` stays visible in both; open a guide detail card and start the quiz, verifying `.sl2-pose-cta` is hidden in both.
  - Zero case-insensitive occurrences of the two banned profile words inside `.sl2-pose-cta` outerHTML/text. Assemble those words at runtime so the new test source does not contain them.
  - Classic desktop (`?mobile=0`): `.sl2-pose-cta` is not visible and `#home` has no `.sl2-pose-cta` descendant.
- Keep `tests/android/test_android_web.py` Guida origin-isolation test green without clicking Scarica.
- `SitePolicyTest.kt`: unit test confirming `https://nextcloud.davidcoen.it/s/mBb2WHCQ5WxWP5A/download` returns `EXTERNAL`.
- `NavigationTest.kt`: instrumented test navigating to Guida, tapping `.sl2-pose-cta-btn`, asserting an `ACTION_VIEW` intent for the Nextcloud download URL and that the WebView stays on `appassets.androidplatform.net`.

## 5. Verification

1. Capture baseline Guida screenshots at 390x844, light and dark, before any code edit.
2. Run `bash scripts/run-tests.sh` until green.
3. Run `./gradlew testDebugUnitTest` inside `android/` when Java and Gradle are available.
4. Capture post-change Guida screenshots at the same viewport and themes.
5. Push the branch and open a draft PR against `main`. Do not merge.

## 6. Text rules

README, CHANGELOG, docs and commit messages: English, no long dashes. UI copy: Italian. New UI copy, attributes, comments, docs, CHANGELOG and tests contain none of the two banned profile words. Existing unrelated profile strings stay as they are.
