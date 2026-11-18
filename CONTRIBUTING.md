# Contributing

Thanks for helping with SensorLens. Keep changes small, tested and documented.

## Workflow

1. Create a branch from `main` (for example `feat/camera-step` or `fix/frame-scale`).
2. Open a **draft pull request** early and describe what changes and why.
3. CI (`.github/workflows/ci.yml`, which runs `scripts/run-tests.sh`) must be green.
4. At least one review is required before merging. Mark the pull request ready for review only when CI passes.
5. Update `CHANGELOG.md` under `[Unreleased]` in the same pull request.

## Releases

- Versions follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
- On release, move the `[Unreleased]` entries to a new version section in `CHANGELOG.md`, update the version in
  `README.md` and tag the merge commit as `vX.Y.Z` (for example `v0.10.0`).

## Data rules

- Never invent data. If a value is missing or unreliable, show that it is missing; do not guess.
- "Consigliato dal produttore" (recommended by the manufacturer) only where an official manufacturer source exists,
  cited and dated.
- No data from sources whose licence does not allow reuse with attribution.
- The calculation engine (`src/v9e/script_v8.js`) stays untouched unless a change is explicitly decided and
  documented; the parity test (23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8) must always pass.

## Style and safety

- Repository content (docs, code comments, commit messages) is in English; the site's user interface is Italian.
- Page changes are verifiable patches on `site/index.html` (input sha, exact replacement counts, output sha).
- No secrets, host names, private addresses or personal paths in the repository. Run `gitleaks dir .` before
  committing.
