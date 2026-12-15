Reviewed the plan and brief against `theDavidCoen/sensorlens` at `ddb62d300a813d3ba0efb0d1ed64202baca5787a`. Named functions and the line ranges the plan uses match that tree. Round R2 fix bar: every finding below has to be fixed, rebutted, or deferred by David in the brief. Findings on the new storage key, the backup and import path, the deploy guard, and the deploy documentation are security-sensitive.

## R1 re-check

- **R1-1. Fixed.** I1 keeps owned as membership of `bodies.owned` only. `scelta-go` (`src/v2/app.js` 3460-3462) sets `S.calcBodyId` and calls `applyBody`, so on that path the body is active and still in neither list. I12 feeds the Result body row from `calcCam()` (659), which reads `S.calcBodyId`, and the Wishlist control follows owned and wished only. The active body is drawn once in the Corpi section with the "attivo" mark (answer 5). The 17:21 "Va bene" is I4's `body-delete`. The (D) note (an active-only body sits under Possiedo while its sheet still says "Aggiungi al corredo") matches I7 state (a) and does not conflict with an answer.
- **R1-2. Fixed.** I7 keeps the three tiles, the brand box, and the compat line in states (a), (b), and (c). `compatCount` (1763-1768) is N compatible owned lenses out of M owned lenses. K is the catalogue count.
- **R1-3. Fixed.** I12 assigns `S.detailU` or `S.bodyInfo` before `openSheet`. `openSheet` (497-505) only sets `S.sheet`. `detailSheet` reads `S.detailU` (1787). `bodyInfoSheet` reads `S.bodyInfo` (2206). U5 requires the sheet text to contain that item.
- **R1-4. Fixed.** The card is `sl2-cta` with `ctr` rows. `v2.css` 129 styles `.sl2-result .row` as `minmax(0,1fr) 152px`, and `overflow` stays on `.sl2-result` (125). `.cta.on-card` (117) is not nested under `.sl2-result`. `#sl2 button { color: inherit }` (26) keeps the name button on the gradient's white. Rule 1019 sets `color` on the container. Rule 1033 greys `.cta:disabled` only.
- **R1-5. Fixed.** `stampKits` (416-417) copies `kits[active].bodyId` back onto `kit.bodyId` when the kit entry still has an id. I4's `clearActiveBody` nulls both, and `body-clear`, `body-delete`, and `body-remove` use it. S13 and U9 reload. Other mount entries keep their ids.
- **R1-6. Fixed for the version move.** Commit 2 carries `APP_VERSION`, `site/sw.js` `VERSION`, the changelog heading, the README line, the privacy page, COOKIE-AUDIT, `src/README.md`, the `build_v2.py` docstring, the regenerated page, and every `2.3.0` / `sensorlens-v2-4` assertion a repo grep finds. The list in 5.3 matches that grep. `sw.js` 48 deletes every `sensorlens-*` cache that does not start with the current `VERSION`, so `sensorlens-v2-5` deletes `sensorlens-v2-4` with no new caching rule. Commit 2 leaves `bodyInfoSheet` and `resultStep` alone, so the UI assertions that commits 3 and 4 update still hold on commit 2. Commit 3 is still not green on its own (R2-4).
- **R1-7. Fixed for the field list.** Appendix E reads `photos.updated_at`, `cameras`, `cameras_photos`, `camera_specs.updated_at`, and the match count as `resolving_power.matched` when that is not null, otherwise `resolving_power.last_match.matched`. The live fixture has `matched: null` and `last_match.matched: 64`. Before = live and after = the repo shape fails on the counts and on stamps that become null. The opposite case is R2-2.
- **R1-8. Fixed for the lines in Appendix A.** Recovery is `systemctl start` of the two services. `deploy/systemd/sensorlens-cameras.service` has no `--force`. The scan flags `--force`, `--once`, and the updater script names. The `docs/DEPLOY.md` of this commit still has `sudo cp -a site/. <DOCROOT>/obiettivi/` (lines 21 and 202) and `cd <DOCROOT>/obiettivi` (170 and 244). Those are protected lines and they are absent from Appendix B, so the old file fails the guard. A bypass of that guard is R2-5.
- **R1-9. Fixed.** I2 draws the active body once, then the owned list minus that id. S12 covers both an id in the list and an id in no list.
- **R1-10. Fixed.** `removeBody` leaves `bodies.wish` alone. Wish plus active is sheet state (b). Elimina clears the active body and the wish entry stays. U9 covers it.
- **R1-11. Fixed for the hostile object.** Bad input returns `emptyBodies()` (`{v:1, owned:[], wish:[]}`), and the order is clean, dedupe, drop wish ids that are owned, then keep the first 40. The backup shape is a separate hole (R2-1).
- **R1-12. Fixed.** I13's wish mini line uses the wish total. The owned view's lens line stays lens-only, and the plan says so.
- **R1-13. Fixed as a history fix.** `goTab` pushes an entry, so Back can return to Corredo. The catalogue that gets painted is R2-3.
- **R1-14. Fixed.** `dock-own` keeps the existing "dock-own" copy. The sheet add uses the new "add-body" copy. `dock-wish` and `body-wish` follow the lens branches.
- **R1-15. Fixed for restoring `sw.js`.** The section 3 fence copies `sw.v<prev>.js` onto `sw.js` before `index.html`. "index.html last" is R2-6.
- **R1-16. Scoping holds, and the rebuttal holds.** An allowlist entry under `[docs/DEPLOY.md#deploy-first-install]` is consulted only when the line's scope is that block. The same line outside the markers is a protected line with no matching entry. Creating a missing starter file with `--ignore-existing` is what that block is for, and section 3.8 says so.
- **R1-17. Fixed.** 5.3 commit 3 moves 2210-2213 and 3150-3152, including the `wait_for_selector` on 3150, from `.add.in` to the "attivo" pill for an active body that is not owned.
- **R1-18. Fixed.** U5 requires the sheet to show the item. U9 reloads. U7 covers active plus list. U9 covers wish plus active.
- **R1-19. Fixed.** Line 148's positive check is `any(k.startswith("sensorlens-v2-4-"))`. The plan moves that prefix to `sensorlens-v2-5-` and asserts new `sensorlens-v2-4-*` seeds absent. Lines 81-82 are the separate "every key starts with the current prefix" check, and they are in the same list.
- **R1-20. Fixed for the fixture.** The live JSON is recorded verbatim, and the skip rule is limited to fields that are null in the document being read. The repo-before case is R2-2.
- **R1-21. Fixed for the cap itself.** The first 40 are kept, and the 41st add toasts. The success-page interaction is R2-8.
- **R1-22. Fixed.** Section 8 keeps the generic 4.1 sentence. The Play Console steps and the JSON sample stay WMSE-25's to add once.
- **R1-23. Fixed.** 5.3 keeps `body_id == "sony-a1"` and `"A1" not in` the `#sl2` text. That test leaves `S.calcBodyId` null (2640, sensor `apsc`), and I12 reads `calcCam()`.
- **R1-24. Fixed.** Saved states replace the controls. The Result card uses text with a check. The disabled "Corpo attivo" button is the one `bodyInfoSheet` already renders (2227-2228), and rule 1033 already greys it.
- **R1-25. Fixed for order.** `bodies` is last, after `targets` and `streak`. The missing `v` is R2-1.

## 1. Blocking issues

**R2-1. critical. security-sensitive (storage key, backup and import).** Plan I21 and section 2.1. I21 stores backup `bodies` as `{"owned":[...],"wish":[...]}`, with no `v`. Section 2.1 rejects a document whose `v` is other than 1, and import runs `data.bodies` through `parseBodies`. `parseKit` (logic.js 465) treats a missing `v` as a rejected version (`undefined !== 1`). The same check on `parseBodies` turns a backup this page just wrote into `emptyBodies()`, so the import clears both lists. S4 ("import restores both identical") and S6 (good ids kept from a backup) cannot pass if both sentences are followed.

**R2-2. high. security-sensitive (deploy compare).** Appendix E, the compare rule and the case list. "A field present before and null or missing after fails." The case "repo shape before and live after passes" uses fixture 2, and the repo file at this commit has `resolving_power.updated_at` `"2026-11-13"` (`site/update-status.json` 13-16). The live fixture has `resolving_power.updated_at: null`. That one field fails the compare, so the case does not pass. Dropping the "null after fails" rule to make the case pass would also let the hazard case through on `photos.updated_at` (a live stamp, then null in the repo shape).

**R2-3. high.** Plan I8, against `goTab` (`src/v2/app.js` 464-483). `goTab("esplora")` sets the tab, pushes history, and calls `render()` before it returns. I8 assigns `S.catalog = "bodies"` after that return, and it names no second render. `esplora()` (1496) reads `S.catalog` during the render that already happened, so the screen shows Obiettivi. If the tab is already Esplora with no sheet and no sub view, `goTab` returns at line 476 and still does not render. U10 checks the history entry and Back, and it does not require the Corpi catalogue to be the one on screen. The only new entry point in I8 opens the wrong catalogue.

**R2-4. high.** Plan I7 state (a) and section 5.3, against `tests/v2/test_v2_mobile.py` 2196-2201. The test clicks `body-use`, which makes the body active. The next assertion (2203-2206) requires it to stay out of the lens lists, and I5 says "Imposta come corpo" does not edit the body lists. State (a) then includes a Wishlist control. Line 2200 requires `"Wishlist" not in` the sheet text. Section 5.3's note for 2196-2201 changes the RCE label to "Cerca su RCE", adds "RCE oggi", and keeps `.sub3` and `.cmp`. It leaves the Wishlist assertion in place. The note for 2742-2745 does say the Wishlist control exists. Commit 3 cannot be green under I7. Keeping line 2200 green means treating the active body as the Rimuovi layout, which is the R1-1 bug again.

**R2-5. high. security-sensitive (deploy guard).** Appendix C, `check`, `command_lines`, and `scan`. Protected tokens are judged on each physical line. Backslash continuations are joined only for the command scan, and `scan` does not look for protected tokens. `SAFE_ABS` allows `/var/lib/`, `/opt/`, `/var/cache/`, `/usr/`, `/tmp/`, and `/etc/`. This fence passes the guard and copies `site/` onto a docroot the guide permits (Appendix A creates the service user with home `/var/lib/sensorlens` and tells the operator to keep `<DOCROOT>` outside `/home`):

```bash
sudo rsync -a site/ /var/lib/sensorlens/obiet\
tivi/
```

Neither physical line contains `obiettivi` or another protected token. The joined command contains `/var/lib/`, which the scan treats as safe. A fence whose language is `text`, `Shell`, or anything outside empty/`bash`/`sh`/`shell`/`console` is not extracted at all, so the same command passes on one line when it avoids protected tokens. Appendix D's text-fence mutation includes `<DOCROOT>`, so this hole is outside the 63 mutations.

## 2. Missing definitions and edge cases

**R2-6. medium. security-sensitive (deploy documentation).** Plan 3.8 and Appendix A, section 3. The prose says the fence puts the previous service worker back first and the page last, as section 4.4 does. The section 3 fence copies `sw.js`, then `index.html`, then `manifest.webmanifest`. Section 4.4 copies `sw.js`, then the manifest, then `index.html`. Appendix D only checks that the `sw.v<prev>.js` copy occurs before the `index.v<prev>.html` copy. The sentence in the file an operator pastes does not match the fence under it.

**R2-7. medium.** Brief acceptance 4 and plan section 0 say the PR has four commits and each one is green. Section 4 commits the baseline fixture before those four. Section 0 also commits the plan, the brief, and the review reports before the executor starts. A branch that follows section 4 does not have four commits, so the acceptance count in the brief fails.

**R2-8. medium. security-sensitive (the new storage key).** Plan I3, I6, I10, and I20. `addOwnedBody` removes the id from the wish list and appends it to the owned list. I20 says a full list makes the add do nothing and the action toast "Lista piena". I10's `dock-own` and `body-add` then always continue into `showSuccess("dock-own")` or `showSuccess("add-body")`. The plan never says the cap is tested before the wish removal and before the success page. The 41st owned add of a wished body can drop the wish entry, leave the owned list unchanged, and show "Già nel tuo corredo!".

**R2-9. medium.** Plan U7 and I13, against `corredo()` (1687-1695). U7 asks for the empty state with only a wishlisted body. I13's empty condition is `!rows && !wishRows && !owned.length && !wish.length`, so one wished body is not `data-empty="1"`. What the Possiedo segment shows in that case (the Corpi header at count 0, "Scegli la fotocamera", the lens foot "Niente in questa lista") is unspecified, and U7 can be written either way.

## 3. Gaps in testing

The brief has a full stack (local `site/` and `tests/v9i/sim_nginx.py`), a device matrix (Playwright 390x844 and 320x568, light and dark, plus desktop `?mobile=0`), a pre-change baseline, device proof `cloud`, and proving artifacts. Lint and typecheck are `absent`. These are the holes inside that plan.

**R2-10. medium.** U10 checks that "Aggiungi" pushes a history entry and that Back returns to Corredo. It does not require the Esplora catalogue on screen to be Corpi (`S.catalog === "bodies"`, or the Corpi tab selected). R2-3 stays green.

**R2-11. medium. security-sensitive (deploy guard).** Appendix D's 63 mutations do not include a protected token split across a backslash continuation, or a command in a non-scanned fence (`text`, `Shell`) whose destination is under `/var/lib/` or `/opt/` and names no protected token. The lead's 14 passing checks can all pass while R2-5's overwrite is accepted.

## 4. Non-blocking suggestions

**R2-12. low.** Section 3.3 sets a 44 px min-height on the card's `.cta.on-card` buttons. `v2.css` 113 also sets `height: 56px` on `#sl2 .cta`. Overriding min-height leaves the used height at 56 px. The CTA rule should set `height` as well.

**R2-13. low.** `snap()` (450-452) stores the tab, the step, and the sheet, and it does not store `S.catalog`. After R2-3 is fixed, Back returns to Corredo and the next visit to Esplora is still on Corpi. One sentence in I8 should say whether that stickiness is wanted.

**R2-14. low.** `sim-apply` (3669-3678) calls `applyBody`, closes the sheet, and `settle()`s onto Corredo. It does not add the body to `bodies.owned`. U6 should say that "Simula" from state (a), followed by "Rendi … il corpo attivo", leaves the body active and still in state (a).

CHANGES REQUESTED