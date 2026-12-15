Reviewed plan v6 and brief v4 against `theDavidCoen/sensorlens` at `ddb62d300a813d3ba0efb0d1ed64202baca5787a`. `docs/DEPLOY.md` there is sha256 `ace7175219a6562e132cb69a63c73da536c81b93015a2eaf66dfc84e37b35a36` (280 lines). Named ranges match that tree (`resultStep` 1446-1482, `save` 418-420, `applyImport` 375-379, `resetKit` 389-392, `loadExample` 4160-4201, `example` handler 3706, empty-card button 1695, hold banner 353, `#sl2 .cta` at `v2.css` 113, `#sl2 .cta.on-card` at 117, `#sl2 .sl2-result` at 125). Appendix C’s `is_bad_char`, `norm`, the continuation join, and the `cp -p` regexes were run as stdlib Python. Round R6 fix bar: critical and high, plus every security-sensitive finding.

## R5 re-check

- **R5-1. Fixed.** `is_bad_char` now rejects every `c.isspace()`, `Zs`, `Zl`, `Zp`, `Cc`, and `Cf` except ASCII space and LF. U+1680, U+00A0, U+180E, U+2063, bidi controls, tag characters, BOM, and zero-width space all fail that test. A sweep of every other code point found none that `norm` deletes or that can replace an ASCII space and still compare equal. U+3164 fails NFKC. U+2800, U+034F, U+115F, U+1160, U+FFA0, and the variation selectors are not bad characters; a line that contains one is not blank and is not an allowlist entry, so the ordered pin rejects it. `char_problems` is what both the document check and the allowlist loader use. The allowlist loader does not join backslash lines; a wrapped entry fails the pin.
- **R5-2. Fixed for order and count.** A repeated or reordered allowlisted line is not an “extra” (`known` is a set), and `got != want` still reports `ORDER-OR-COUNT-MISMATCH`. Marker lines sit in the document sequence. `lint_allowlist` no longer sorts: the six `(version, stem)` pairs must equal section 3 then section 4.4. `order_ok` reads every restore line in those sections and requires one ` ```bash ` fence in each. The free-edit sentence is still wrong; that remainder is R6-3.
- **R5-3. Fixed as a decision.** `app.js` 353 is `Il corredo salvato non si legge. Le modifiche non vengono memorizzate.` The banner is not a modal (`v2.css` 300-305). U14 asserts the kit string and the bodies key. The hold path still has a body-list wipe that this decision does not cover (R6-1).
- **R5-4. Fixed.** `#sl2 .sl2-cta .cta.on-card` (1,3,0) beats `#sl2 .cta` (113: 16px, `padding: 0 18px`, `gap: 8px`, `width: 100%`) and `#sl2 .cta.on-card` (117). With the shared card margin and padding from rule 125, a 390px viewport gives a button box of 147px. “Cerca su RCE” plus a 24px `.i` icon, `gap: 6px`, and `padding: 0 10px` at 14px bold measures about 143px, so U4’s `scrollWidth <= clientWidth` holds, with about 4px of slack. At 320 the `max-width: 340px` rule stacks the controls to full width.

## 1. Blocking issues

**R6-1. high. security-sensitive (storage key).** Plan I18, section 2.3, and section 3.2 commit 2, against `loadExample` (`app.js` 4160-4201), `save` (418-420), the `example` handler (3706), and the empty card (1690-1695). `save()` returns immediately while `holdStores` is true. `resetKit` (392) and `applyImport` (379) set `holdStores = false` before they save. `loadExample` does not. Boot on a kit that does not parse sets `holdStores` and replaces the in-memory kit with `emptyKit()` (4231-4233), and the page under the banner is still live. Section 2.3 says `saveBodies()` must not look at `holdStores`. I18 says `loadExample` clears the lists and then calls `saveBodies()`.

The button `Prova con un esempio` (1695) is on that empty card. It shows whenever no known body row is drawn. Stored ids that fail `knownBody` are exactly the ids answer 10 says stay on disk, and they do not form a row, so the card is empty and the button is there. The tap deletes `sensorlens.v2.bodies`. `save()` does not write the example kit. After a reload the unreadable kit is back and the body lists are gone. S9 clears the key on a normal example load. U14 adds a body during the hold. Neither runs this tap.

## 2. Missing definitions and edge cases

**R6-2. medium. security-sensitive (deploy guard).** Appendix C `lint_allowlist`, `RESTORE`, and `BACKUP`. The new rule flags a line only when it starts with `sudo cp -p <DOCROOT>`. These are not flagged, and the violation text says “into or out of the docroot”:

- `sudo cp -p <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json`
- `sudo cp -p ./lenses.json <DOCROOT>/obiettivi/lenses.json`
- `sudo cp -p -L <DOCROOT>/obiettivi/lenses.json /tmp/x` (an option between `-p` and the path)
- `sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json`

`RESTORE` allows any of `js`, `webmanifest`, and `html` on each side. `sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.html <DOCROOT>/obiettivi/sw.js` and `sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.js <DOCROOT>/obiettivi/index.html` match it, so they are treated as legitimate restores. The order check stores only `(version, stem)`, so changing the extension on one of the six lines leaves `found == ROLLBACK_ORDER`. `order_ok` counts ` ```bash ` only, so a second fence opened with ` ```sh ` is invisible to that check.

**R6-3. low. security-sensitive (deploy guard).** Plan 3.8, Appendix C `norm` and rule 2. Rule 2 says trailing ASCII spaces are stripped. `norm` is `re.sub(" +", " ", s).strip(" ")`, so leading spaces and internal runs are stripped too. A line of only spaces is blank, which 3.8 allows. A line with leading spaces, or `sudo   chown  -R`, still matches the allowlist. Appendix D’s own control expects that `chown` line to pass. 3.8’s “only free edits” sentence does not.

**R6-4. medium. security-sensitive (deploy guard).** Plan section 8 against Appendix C `SCOPES` and `_entries`. Section 8 tells WMSE-25 to add `[docs/play-android-app.md]` to the same allowlist file. `load_allow(..., "docs/DEPLOY.md")` stores any other header as `?` plus the header, and `lint_allowlist` rejects every scope outside `None`, `deploy-site`, and `deploy-first-install`. An empty section still fails. Loading the file for the second document does the same to the `docs/DEPLOY.md` headers. The ordered pin itself is described correctly: a line WMSE-25 inserts needs an allowlist entry in that position.

## 3. Gaps in testing

The brief has a full stack (local `site/` and `tests/v9i/sim_nginx.py`), Playwright at 390x844 and 320x568 in light and dark plus desktop `?mobile=0`, a pre-change baseline, device proof `cloud`, and proving artifacts. Lint and typecheck are `absent`. No class is `skipped`.

**R6-5. medium. security-sensitive (storage key, deploy guard).** S9 and U14 do not open `Prova con un esempio` while `holdStores` is true, so R6-1 stays green. The 40 lint cases do not include a `cp -p` whose destination is the docroot, a `-L` between `-p` and `<DOCROOT>`, or a restore whose extensions differ. Appendix D’s 165 mutations and 28 checks can pass with R6-1, R6-2, and R6-3 in place. The old `docs/DEPLOY.md` hash and the character sweep were checked here; the 165-mutation run was not re-executed as a whole.

## 4. Non-blocking suggestions

**R6-6. low.** The CTA rule does not resize `svg.i` (24px). At 390 the label plus that icon fits in the 147px button with about 4px left. U4 passes on that measurement. An 18px icon, which the sticky buy link already uses (`v2.css` 906), would leave more room.

CHANGES REQUESTED