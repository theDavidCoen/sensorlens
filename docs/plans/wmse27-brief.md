# Brief WMSE-27: Guida alle Pose download card on the phone Guida tab

Status: APPROVED for execution, 2026-12-28. Plan Review Round 3 ended APPROVE by `bc-63b848e4-17a7-5000-8dc7-a9438ca5a377`. Brief, plan and plan review are committed on branch `feat/guida-alle-pose-cta` before the feature work. Template follows the cascade-dev-flow brief shape used by WMSE-26.

**Goal:** On the phone UI of SensorLens, add a download card on the Guida tab for the colour PDF "Guida alle Pose". The card sits immediately after the quiz card. The Scarica control is a click-only outbound link to Nextcloud. The classic desktop page stays unchanged.

**Human-only lines, written by David verbatim:**

`exemption: any-other`
`risk: normal`
`data collection: no`
`account system: no`
`flow: classic`

**Exemption (human):** `any-other`. Plan critic, plan review, QA, code review and the full stack with a baseline are required.

**Risk (human):** `normal`.

**Product signals (human):** `data collection: no` and `account system: no`. The PDF is fetched only when the user taps Scarica. The visit itself still talks only to the SensorLens origin.

**Flow (human):** `classic`.

## Scope

**In scope**
- `src/v2/app.js` `guidePage()`: insert `<section class="sl2-pose-cta">` immediately after `.sl2-quiz` inside `.sl2-main`.
- `src/v2/v2.css`: styles for `.sl2-pose-cta` and `.sl2-pose-cta-btn` in light and dark themes, with WCAG AA contrast of at least 4.5:1.
- `site/index.html`: regenerated with `python3 src/v2/build_v2.py`, never hand edited.
- Version 2.6.0, cache `sensorlens-v2-7`, Android `versionName` 2.6.0 and `versionCode` 5, user agent `SensorLensApp/2.6.0`.
- Privacy page, COOKIE-AUDIT, DEPLOY, Android runbook, README, CHANGELOG, and the matching deploy allowlist lines.
- Tests that pin the version or the cache name, plus new phone UI tests, an Android unit test that the Nextcloud URL is EXTERNAL, and an instrumented navigation test.

**Out of scope**
- Classic desktop `#home`.
- Hand edits of `site/index.html`.
- Catalogue JSON, photo folders, `.well-known/`.
- Merge, tag, release, deploy or Play Console actions.

## UI copy (Italian)

- Title: `Guida alle Pose`
- Subtitle: `PDF a colori · 1.000 pose · circa 86 MB · gratuito`
- Button: `Scarica`
- Link: `https://nextcloud.davidcoen.it/s/mBb2WHCQ5WxWP5A/download` with `target="_blank"` and `rel="noopener noreferrer"`

The card stays visible when guide search filters cards or shows `Nessuna scheda trovata.` It is hidden on a guide detail (`S.guide`) and on the quiz (`S.quiz`).

## Acceptance

1. `scripts/run-tests.sh` is green.
2. `site/index.html` is the byte-for-byte output of `src/v2/build_v2.py`.
3. Version, cache, Android versionName, versionCode and user agent all say 2.6.0 / `sensorlens-v2-7` / versionCode 5.
4. Phone Guida at 390x844 shows the card under the quiz card in light and dark themes. Desktop `?mobile=0` does not show it.
5. README, CHANGELOG, docs and commit messages are English with no long dashes. UI strings are Italian.
6. Draft PR against `main`. Agents never merge.

## Full stack

Serve `site/` locally and drive the phone UI with Playwright Chromium at 390x844, light and dark, plus desktop `?mobile=0`. Capture baseline screenshots of the Guida tab before any code change, then the same views after the change.

## Open questions

None. Plan Review Round 3 approved the plan.
