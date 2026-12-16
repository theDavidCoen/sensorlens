# Plan WMSE-26: SensorLens 2.4.0, buy and wishlist calls to action on the Result page, bodies in the wishlist and the kit

Status: v9, 2026-12-15 (Europe/Rome), by the lead (Web Master). v1 went through plan review round R1 (fresh grok-4.7 high, CHANGES REQUESTED, findings R1-1 to R1-25, report /workspace/wmse-notes/planreview-wmse26-r1-report.md); v2 went through round R2 (fresh grok-4.7 high, CHANGES REQUESTED, every R1 finding re-checked as fixed, new findings R2-1 to R2-14, report /workspace/wmse-notes/planreview-wmse26-r2-report.md); v3 went through round R3 (fresh grok-4.7 high, CHANGES REQUESTED, R2-12 still open, new findings R3-1 to R3-8, report /workspace/wmse-notes/planreview-wmse26-r3-report.md); v4 went through round R4 (fresh grok-4.7 high, CHANGES REQUESTED, every R3 finding and R2-12 re-checked as fixed, new findings R4-1 to R4-6, report /workspace/wmse-notes/planreview-wmse26-r4-report.md); v5 went through round R5 (fresh grok-4.7 high, CHANGES REQUESTED, every R4 finding re-checked as fixed, new findings R5-1 to R5-4, report /workspace/wmse-notes/planreview-wmse26-r5-report.md); v6 went through round R6 (fresh grok-4.7 high, CHANGES REQUESTED, every R5 finding re-checked as fixed, new findings R6-1 to R6-6, report /workspace/wmse-notes/planreview-wmse26-r6-report.md); v7 went through round R7 (fresh grok-4.7 high, CHANGES REQUESTED, every R6 finding re-checked, new findings R7-1 to R7-7, report /workspace/wmse-notes/planreview-wmse26-r7-report.md); v8 went through round R8 (fresh grok-4.7 high, CHANGES REQUESTED, every R7 finding re-checked, new findings R8-1 to R8-5, report /workspace/wmse-notes/planreview-wmse26-r8-report.md). Round 9 (fresh grok-4.7 high, report /workspace/wmse-notes/planreview-wmse26-r9-report.md) ended ACCEPT with one low note, R9-1 (stale counts in 3.8), fixed as a wording change only; no further review round is needed. Section 10 maps every R1 finding, section 11 every R2 finding, section 12 every R3 finding, section 13 every R4 finding and section 14 every R5 finding and section 15 every R6 finding and section 16 every R7 finding and section 17 every R8 finding to its fix or rebuttal. Follows the README of https://github.com/theDavidCoen/cascade-dev-flow (the only normative source) and its plan-review template. Brief: /workspace/wmse-notes/brief-wmse26.md (v4); it is committed next to this plan on the branch. Everything is English except the UI strings, which are Italian and quoted.
Verified at `theDavidCoen/sensorlens` main ddb62d300a813d3ba0efb0d1ed64202baca5787a (version 2.3.0, cache `sensorlens-v2-4`). Line numbers are at that commit and are read from raw.githubusercontent.com (nobody clones). If a line has moved, the function name decides.
Human lines (David, unchanged): exemption `any-other`, risk `normal`, data collection `no`, account system `no`. No `credit: approved`: first-party models only. Agents never merge, tag or release.

## 0. What is delivered

One branch from `main`, one draft PR, version 2.4.0 (cache `sensorlens-v2-5`). The branch holds exactly SIX commits, in this order, each green on its own on `scripts/run-tests.sh` (R1-6, R2-7): (i) the lead's plan and docs commit (`docs/plans/`: this plan, the brief and the plan review reports; no code, no test); (ii) the executor's baseline fixture commit (5.1: `tests/v2/fixtures/backup-2.3.0.json`, `backup-2.3.0.kit.txt` and their sha256 file; no code); then the FOUR feature commits below, each updating the tests it breaks:
1. `deploy-docs`: rewritten `docs/DEPLOY.md` (Appendix A), the full-pin guard (Appendices B, B2, C, D), `scripts/check-live-catalogue.py` (Appendix E), `tests/deploy/`. No site file changes, no version change. Green on its own.
2. `bodies-store`: the body lists in their own storage key with backup, import, reset, example; NO visible UI yet except what the storage needs. In the SAME commit: version 2.4.0 (`APP_VERSION` in `logic.js` and `sw.js`, `CHANGELOG.md` heading, `README.md`), cache `sensorlens-v2-5`, every test that names the version or the old cache (list in 5.3), privacy page, COOKIE-AUDIT, `src/README.md`, `build_v2.py` docstring, regenerated `site/index.html`, the storage tests. Green on its own.
3. `bodies-ui`: sections in Corredo and Wishlist, counters, body sheet, Esplora rows, dock, actions, CSS, regenerated page, UI tests, and the updates to the existing tests that these changes break (list in 5.3). Green on its own.
4. `result-cta`: the Result page card (and the removal of the mount and format cards), CSS, regenerated page, its tests, the updates to the existing tests it breaks, the final CHANGELOG text. Green on its own.
The lead commits this plan as `docs/plans/wmse26-plan.md` (with the brief and the plan review reports) before the executor starts: that is commit (i). Later plan review reports, if any, are added by the lead in the same commit before the executor starts, never in between the feature commits. The brief's Acceptance 4 counts these six commits (brief v4).

## 1. Interpretations and defaults (David can overrule any of them)

David's 13 answers (17:05) and his "Va bene" (17:21: the big card's "Elimina" removes the body from the owned list and clears it as active) are in the brief. Where they leave a detail open, this plan decides. Items marked (D) are the ones the lead reports to David.

- I1 (R1-1, answers 1 and 5). The three facts about a body are independent. OWNED = its id is in the explicit owned list `bodies.owned` and nothing else. WISHED = its id is in `bodies.wish` (the two lists never share an id). ACTIVE = it is the body of the calculations, `body()` (`kit.bodyId`, `knownBody`). Being active never makes a body owned and never wishlisted. Display and counting rule (answer 5): the bodies section of Corredo shows the owned bodies plus the active body once even when it is not in the list; the counters count those same rows. A 2.3.0 kit (an active body, no lists) therefore shows its body in the section with the "attivo" mark and counts it once, with no migration and no write on page open (R1-1). The example kit's body is shown the same way (answer 11). (D) A body that is only active shows in "Possiedo" but its sheet offers "Aggiungi al corredo", because it is not explicitly owned.
- I2 (R1-9). Rows of the owned section, in this order: the active body first (if known, once, whether or not it is in the list), then the owned list in add order (newest last, like `kit.owned.push`) minus the active id, known bodies only. So an id that is both active and in the list is drawn once and counted once. The wish rows are `bodies.wish` in add order, known bodies only. Bodies of other mount systems kept in `kit.kits[]` and not in the list are NOT shown (D): they remain only as the per-mount memory of the kit.
- I3 (R2-8). `addOwnedBody(id)` returns `"added"`, `"full"` or `"noop"`, and checks in this order BEFORE it changes anything: unknown body or already owned gives `"noop"`; `bodies.owned.length >= L.BODIES_MAX` gives `"full"`; only then it removes the id from the wish list, appends it to the owned list, calls `applyBody(id)` only when `body()` is null (answer 3; an unknown stored active id counts as "no active body" because `body()` is null), then `saveBodies()` and, because `applyBody()` (2807 to 2828) changes `kit.bodyId`, `kits[active].bodyId`, `kit.activeKitId` and `kit.example` only in memory, `save()` (R3-2: the same pairing as every existing caller, `body` 3383 to 3384, `scelta-go` 3462 to 3463, `body-use` 3610 to 3611, `sim-apply` 3672 to 3674), and returns `"added"`. So the first owned body is still the active body after a reload, except in the hold (R7-7): there `save()` returns (418 to 420), so the activation lasts for the session only and the held `sensorlens.v2` string stays byte-equal (2.3, U14); an executor must not write `sensorlens.v2` to make this sentence true. On `"full"` and `"noop"` nothing is written: the wish entry stays, the active body is untouched.
- I4 (R1-5, R1-10, answer 4 and David's "Va bene"). One helper `clearActiveBody()` is extracted from today's `body-clear` handler (3321 to 3328) and does exactly what it does: `kit.bodyId = null`, the active entry of `kit.kits` gets `bodyId = null` (otherwise `stampKits()`, logic.js 394 to 424, copies it back on the next `save()` and on reload), `S.sensor = null`, `save()`. Other mounts' kit entries keep their ids. `removeBody(id)` removes the id from `bodies.owned` (when present) and, when the id is the active body, calls `clearActiveBody()`. It never touches `bodies.wish` (a body the user still wants stays wishlisted; R1-10). Three actions: `body-clear` ("Azzera corpo" in the picker sheet, unchanged outcome) calls `clearActiveBody()` only (the body stays in the owned list if it is there); `body-delete` ("Elimina" on the big Corpo attivo card, new act) calls `removeBody(activeId)`: out of the owned list if it was there, and cleared as active (David, "Va bene"); `body-remove` ("Rimuovi" in the owned layout of the body sheet) calls `removeBody(id)` (list only for a non-active owned body; also clears the active body when the id is the active one). After every one of them the maths goes back to full frame when the active body went away, and no other body is auto-picked.
- I5. `Imposta come corpo` (`body-use` 3607, unchanged) never edits the lists.
- I6. Wishlist body card (Wishlist view, above the lens cards): same shape as `wishCard()` (1720): thumbnail, name, pill "Wishlist", meta mount and format, price line "RCE oggi <range>" (`L.priceLabel(c.p)`), buttons "Cerca su RCE" (only when the camera has an RCE path `u` starting with `/scheda-prodotto/`) and "L'ho comprato" (act `bought-body`). No remove button (answer 6); removal is "Rimuovi dalla wishlist" in the sheet. "L'ho comprato" (`boughtBody(id)`, which is `addOwnedBody(id)` with its result): on `"added"` the id is out of the wish list and in the owned list, `applyBody` only when `body()` is null (I3), save, tab Corredo, sub "owned", `replaceNav()`, `showSuccess("bought")` (same page, same copy and joke as a lens); on `"full"` nothing changes (the body stays wished), the toast "Lista piena: massimo 40 corpi" shows, no navigation and no success page (R2-8).
- I7 (R1-2, R1-24, answer 8). Body sheet (`bodyInfoSheet()` 2205). In EVERY state the sheet keeps the head, the three tiles (`.sub3`: MP, format, mount), the brand box (`.cmp`) and a line "Obiettivi tuoi compatibili: N su M · Obiettivi in catalogo con questo attacco: K" (N and M from `compatCount(c)` 1763; K counts the catalogue lenses of the body's mount system). No invented score. Only the action area changes, by OWNED and WISHED (never by ACTIVE; ACTIVE only turns "Imposta come corpo" into a disabled "Corpo attivo"):
  - (a) not owned, not wished (also the active body that is not in a list: David's approved rule, answer 1 and I1, so the active-only body shows "Wishlist" and "Aggiungi al corredo"; R2-4 changes the existing test that said otherwise, 5.3 commit 3): primary "Aggiungi al corredo" (`body-add`); row2 "Wishlist" (`body-wish`) and "Simula" (`body-simula`: `S.simId = id`, then `openSheet("swap")`, the existing "E se cambio corpo?" sheet, the handler at 3489 keeps a known `S.simId`); then "Imposta come corpo" (`body-use`, disabled "Corpo attivo" when active); then the RCE link.
  - (b) wished, not owned: primary "L'ho comprato" (`bought-body`); row2 "Rimuovi dalla wishlist" (`body-unwish`) and "Simula"; then "Imposta come corpo" / "Corpo attivo"; the RCE link.
  - (c) owned: the Rimuovi layout of `ownedDetail()` (1824) around the same head, tiles, brand box and compat line: primary "Imposta come corpo" (disabled "Corpo attivo" when active); row2 "Simula" (`body-simula`) and "Rimuovi" (`body-remove`); the RCE link.
  There is no disabled text-button for a saved state in the sheet: the saved states swap the controls instead (R1-24, because dark mode greys every `.cta:disabled`, v2.css 1033, which is fine for the disabled "Corpo attivo" that exists today). The RCE link: label "Cerca su RCE" (was "Compra su RCE") with the small line "RCE oggi <range>" (D, I9). The quoted literal "sim" must never appear in the page (`tests/v9l/test_v9l.py` 131 requires `'"sim"' not in H`): the act is `body-simula`.
- I8 (R1-13, R2-3, R2-13). The Corredo bodies header row ("Corpi", count of rows, an "Aggiungi" button, act `bodies-add`) opens Esplora on the Corpi catalogue. The handler sets the catalogue FIRST, exactly as the `catalog` handler does (3576 to 3585): `S.catalog = "bodies"; S.limit = 8; S.genre = "";`, then `if (S.tab === "esplora" && !S.sheet && !S.sub) render(); else goTab("esplora");`. So the render that `goTab()` performs (483) already reads `S.catalog === "bodies"`, and the early return of `goTab()` at 476 (tab already Esplora, no sheet, no sub view) still gets a render. `goTab()` pushes a history entry, so Back returns to Corredo; the handler must not use `settle()` (a `replaceState`, 460 to 463). Stickiness (R2-13), the chosen default: `S.catalog` stays "bodies" for the rest of the session after Back, exactly as it does today after a manual switch with the Obiettivi/Corpi tabs (`snap()`, 450 to 452, does not store it, and this plan does not add it to history). The next visit to Esplora therefore opens on Corpi until the user taps "Obiettivi"; this matches the existing catalogue switch and needs no new state. (D) This button is the only new entry point besides the sheets and the dock. The existing "Scegli la fotocamera" button stays.
- I9 (D). The body sheet's RCE link changes from "Compra su RCE" to "Cerca su RCE" with "RCE oggi <range>" (answer 6, one label). The lens sheet has no RCE link today and does not get one.
- I10 (R1-14). Dock. `S.fromEsplora` holds a lens `u` or the string `"body:" + id` (a lens `u` always starts with `/scheda-prodotto/`, so the two cannot clash, and every site that clears `S.fromEsplora` keeps working: 401, 3515, 3520, and the others that grep finds). `body-open` (3388) sets it, as 3500 does for lenses, only when the tab is Esplora and the body is neither owned nor wished (ACTIVE does not matter). `dock()` (1631) shows "Da Esplora: <b>name</b>" with the same two buttons and no longer shows when the body becomes owned or wished. `dock-own` (3521) for a body: `addOwnedBody(id)`, then the same steps as the lens branch (tab Corredo, sub "owned", `replaceNav()`) and `showSuccess("dock-own")`, whose copy ("Già nel tuo corredo!") is generic and unchanged. `dock-wish` (3532) for a body: `addWishBody(id)`, `S.fromEsplora = null`, sub "wish", `settle()`, like the lens branch. The "Aggiungi al corredo" button of the body sheet (`body-add`) mirrors `add-owned` (3509): add, tab Corredo, sub "owned", `S.fromEsplora = null`, `replaceNav()`, `showSuccess("add-body")` with a NEW copy entry `"add-body": ["Aggiunto al corredo!", "Un corpo in più. Il portafoglio non ha commentato."]` (copy written by the lead; David approved it on 15 Dec 2026 at 18:14 Europe/Rome with "Ok"). `body-wish` in the sheet mirrors `add-wish` (3520): add, `S.fromEsplora = null`, sheet closed, tab Corredo, sub "wish", `settle()`. Cap (R2-8): `dock-own`, `body-add`, `dock-wish` and `body-wish` call the add first and continue ONLY on `"added"`. On `"full"` they show the toast "Lista piena: massimo 40 corpi" and stop: no list change, no wish removal, `S.fromEsplora` and the sheet stay as they were, no tab or sub change, no `replaceNav()` or `settle()`, no success page. On `"noop"` (already in the list) they behave as the lens branches do for an item already saved.
- I11 (R1-17, answer 9). Esplora body rows (`catalogBodyCard()` 2194): the trail shows a check (`.add.in`) only when OWNED, a heart (new `.add.wi`) when only WISHED, a plus otherwise. Independently an "attivo" pill (`data-active-mark="1"`, the `.bdx` look) sits in the row's meta line when ACTIVE. Today the trail is a check for the active body (2194 to 2204); the two tests that wait for that check change (5.3).
- I12 (R1-1, R1-3, R1-4, answer 7). Result card, `resultStep()` (1446 to 1486). The incompatible branch (1448 to 1455) is untouched. Otherwise the hero card and the OpticalLimits card stay; the "Attacco ... / Compatibile con ..." card and the "Formato ..." card (line 1479) are removed and replaced, at the same place (after the OL card, before the two learn cards), by ONE section `<section class="sl2-cta" data-cta-card="1">` (its OWN class, not `sl2-result`, so the hero's `.row` grid at v2.css 129 and its `overflow:hidden` do not apply). It uses the hero gradient `linear-gradient(155deg,#4C38D4 0%,#5B3FE8 48%,#6D3AED 100%)` (CSS in 3.3). One row per side: the lens row when `currentLens()` is a catalogue lens (has `u`), the body row when `calcCam()` returns a body (the step-2 body `S.calcBodyId`, never `kit.bodyId`). No catalogue lens and no body means no card. Each row (class `ctr`): thumbnail, name (a button `data-act="cta-open"` with `data-kind` and `data-id`), a line "RCE oggi <range>" when present, and two buttons, white with `#4F3AD6` text (the class `.cta.on-card`, 117): "Wishlist" (`data-act="cta-wish"`) and "Cerca su RCE" (`<a data-rce="1">` with `target="_blank" rel="noopener noreferrer"`, shown whenever the item has an RCE path, also when it is saved). The state of the Wishlist control follows OWNED and WISHED only (R1-1): owned means the plain text with a check "Nel corredo", wished means "Già in wishlist", otherwise the button "Wishlist". So on the normal path (the chosen camera is the active body through `scelta-go`, in neither list) the body row offers Wishlist and RCE; the lens row is unchanged in behaviour. Handlers: `cta-open` first assigns the field the sheet reads, then opens the sheet: for a lens `S.detailU = id` then `openSheet("detail")` (the handler of `detail` 3496 to 3502, without its `S.fromEsplora` change); for a body `S.bodyInfo = id` (only if `knownBody(id)`) then `openSheet("bodyinfo")` (R1-3); both so Back closes the sheet. `cta-wish` adds the item to the wish list (`addWish(u)` or `addWishBody(id)`), shows the toast "Aggiunto alla wishlist" (`showToast` re-renders; for a body whose wish list is full, `addWishBody` returns `"full"`, nothing changes and the toast is "Lista piena: massimo 40 corpi" instead, R2-8), does not navigate (no `settle()`, no `replaceNav()`), and never changes the active body or `S.calcBodyId`. There is no "Aggiungi al corredo" on this card. The eyebrow of the card reads "Acquisto e wishlist".
- I13 (R1-12, answer 5). Counters. `segControl()` (1627) gets owned = owned lenses + the rows of I2, wish = wish lenses + wish body rows. The home heart (1214 to 1217, `data-act="home-wish"`) shows the same wish number. In `corredo()` the wish view's mini line (1701, "N desiderio/desideri") uses the wish total (lenses and bodies); the owned view's lens line (1708) stays lens-only and keeps its word "obiettivi", because the bodies section has its own count. The empty state (1687) is `!rows && !wishRows && !owned.length && !wish.length` where `rows` includes the active body (so it is the old `!b && ...` plus the body lists). Possiedo with no body row but something in a list (R2-9; for example only one wished body): the page is NOT `data-empty="1"`; it shows, in order, the segment (Possiedo 0, Wishlist 1), the existing "Scegli la fotocamera" button of 1706 (no active body, as today), the Corpi section with its header ("Corpi", count 0, "Aggiungi") and the foot `<p class="sl2-foot">Nessun corpo nel corredo.</p>` in place of rows, then the existing empty coverage card of `coverageBlock()` (1603 to 1607, `data-coverage-empty="1"`, "Copertura focale", "Aggiungi un obiettivo per vedere la copertura"), which stays as today (R3-8: kept, because it speaks of lenses only and is true when there is no lens; it is drawn today whenever Possiedo is not empty and has no lens, for example with an active body and no lens), then the lens block as today (its mini line "0 obiettivi posseduti" and the foot "Niente in questa lista." of 1710, which is the Possiedo lens foot and stays because no lens is owned). The Wishlist view (R4-3): the foot `<p class="sl2-foot">Niente in questa lista.</p>` of 1702 is shown only when the COMBINED wish count is 0 (no wished lens and no wished body, `wish.length + wishBodyRows.length === 0`); with only a wished body the view is the mini line ("1 desiderio"), the body card and no foot; with only wished lenses it is unchanged; with nothing it is the foot as today. Order in Possiedo in every non-empty case: segment, big Corpo attivo card or "Scegli la fotocamera", the Corpi section, `coverageBlock()`, the lens block. The Corpi section is always drawn in Possiedo when the page is not empty; with at least one row it has no foot. Unknown ids (`knownBody(id)` null) are never drawn or counted, and are never removed from disk by a save, an import of the same file, or another list's change.
- I14. Where bodies are drawn: Corredo "Possiedo": the big Corpo attivo card (`bodyCard()` 1638, unchanged except that its "Elimina" button now has `data-act="body-delete"`), then the "Corpi" section (header row of I8; rows `bodyRow(c)` in the order of I2, each row opens the body sheet through `body-open`-style `openSheet("bodyinfo")`, shows the check when OWNED and the "attivo" mark when ACTIVE), then the lens block. Wishlist view: the wish body cards above the lens cards. The rows use the existing `.sl2-row` family (R1-4: own markup class `bodyrow`, no reuse of `.sl2-result`).
- I15. Storage: section 2.
- I16 (D). No IndexedDB mirror and no "unreadable" copy for the lists: they live in `localStorage` only (same guarded helpers as the kit). A stored value that does not parse is treated as empty lists and the next change overwrites it.
- I17. Bodies never enter: price targets, the EXIF profile, the bag, the analysis, the match flow, the quiz recap, `exifDraft`.
- I18 (R6-1, R7-1). Who may remove or replace the body lists, with the hold in mind. Facts at the pinned commit: `holdStores` is true while the stored kit does not parse (boot 4231 to 4233 keeps the unreadable string with `keepUnreadable` and starts from an empty kit); `save()` returns at 418 to 420 while it is true; `copyIsSafe()` (304 to 311) is true once that copy is stored, so a hold with a safe copy is the normal hold and a hold with an unsafe copy is the rare one. There are exactly four ways to reach the lists, and each is stated once. (1) `loadExample()` (4160 to 4201, handler 3706) replaces the kit in memory, never touches the lists or the key and never releases the hold, in any state; it is offered on the empty card (1695), drawn when no known body row exists, so the lists then hold at most ids that `knownBody` rejects, which answer 10 says stay on disk; the example's active body is shown by I1 (an active id in no list). (2) The `reset` handler (3715 to 3718): `if (holdStores && !copyIsSafe())` (3716) it asks first (`S.holdAsk = "reset"`) and changes nothing; in every other case, no hold or a hold with a safe copy, it calls `resetKit()` WITHOUT an argument (3717). (3) `hold-yes` (3710 to 3713) keeps its two branches: `S.holdAsk === "import" && pendingImport` calls `applyImport(pendingImport)` (3711), otherwise it calls `resetKit(true)` (3712). (4) The file handler (3901 to 3926): `holdStores && !copyIsSafe()` stores `pendingImport` and `pendingBodies`, sets `S.holdAsk = "import"` and asks (3917 to 3924); in every other case, a normal import and a hold with a safe copy alike, it calls `applyImport(parsed)` at once (3926). The two functions: `resetKit(confirmed)` (389) removes the lists and the key, EXCEPT when `holdStores` was true on entry and `confirmed` was not passed: then it releases the hold as today and leaves the lists and the key alone (the held copy of the kit protects the kit only, not the lists). `applyImport(parsed)` (375) takes no confirmed argument and has one rule, the same with or without a hold and with or without a confirmation. This is THE import rule (R8-1), stated only here; I21, 2.1, 2.2, 2.4, S6, S14 and the response tables refer to it. The file handler sets `pendingBodies = L.isValidBodiesSection(data.bodies) ? L.parseBodies(data.bodies) : null`, and there are three cases: (a) a `bodies` field that is a valid v1 section (`{"v":1,"owned":[...],"wish":[...]}`, empty lists included) replaces both lists with it and writes the key, or removes it when both lists are empty; (b) no `bodies` field at all (a 2.3.0 backup) leaves the lists and the key byte-equal; (c) a `bodies` field that is present but invalid (another `v` or none, not an object, a blocked key, a wrong shape, an element that fails `cleanBodyId`) also leaves the lists and the key byte-equal and never wipes anything. `applyImport` touches the lists only when `pendingBodies !== null`. Visible to David: he was told on 15 Dec at 22:15 (Europe/Rome) that a 2.3.0 backup leaves the lists; v9 keeps that and adds that a damaged `bodies` section leaves them too (v8 still said, in I21 and S6, that it imported as empty lists); only a valid section, also an empty one, replaces them. So the immediate call of (4) and the `hold-yes` import of (3) behave alike, and the only difference the hold makes is the prompt of (4) when the copy is unsafe. Why this and not hiding the button or letting `loadExample` release the hold: the example flow of 2.3.0 keeps the hold and has no confirmation, so it must not do what only a confirmed replace does, and the import rule follows the file, not the state of the page (a backup file says nothing about lists it does not contain).
- I19. `APP_VERSION` 2.4.0, cache `sensorlens-v2-5`; Android and WMSE-25 are not touched.
- I20 (R1-21). Cap: each list holds at most 40 ids. `parseBodies` keeps the FIRST 40 after cleaning and dedupe (the oldest are kept, the extras are dropped). The UI never produces the extras: when the target list is full, `addOwnedBody` (also through `boughtBody`) and `addWishBody` return `"full"` BEFORE any change (I3; the wish entry of a body bought or added to a full owned list stays where it is), and every action that called them (`dock-own`, `dock-wish`, `body-add`, `body-wish`, `bought-body`, `cta-wish`) shows the toast "Lista piena: massimo 40 corpi" and does nothing else: no navigation, no success page (R2-8). The buttons stay enabled so the toast explains why. Tests S10 and U11.
- I21 (R1-25). `backupJson()` key order: the kit fields as `serializeKit` gives them, then `targets`, then `streak` (when present), then `bodies` LAST, only when a list is non-empty, as the SAME document that is stored, `{"v":1,"owned":[...],"wish":[...]}` (the value of `JSON.parse(L.serializeBodies(bodies))`; R2-1). Import accepts exactly this shape: `L.isValidBodiesSection` (2.2) decides, and only then `L.parseBodies` normalises; a `bodies` field without `"v":1`, with another `v` or of any other wrong shape leaves the stored lists byte-equal (I18 case c), and so does a backup without the field (case b); S6 and S14 test both. Two backups of the same state are byte-equal.

## 2. Data model and storage

### 2.1 The key and the document

- Key: `sensorlens.v2.bodies` (`L.BODIES_KEY` in `src/v2/logic.js`). It sits outside the kit. `sensorlens.v2` is neither read from nor written to for bodies; its format stays version 2 with the same fields. The 2.3.0 page never reads or writes the new key, so a rollback loses nothing.
- Document (compact JSON, keys in this order): `{"v":1,"owned":["<camera id>", ...],"wish":["<camera id>", ...]}`. Ids pass `cleanBodyId()` (logic.js 457: `/^[a-z0-9-]{1,60}$/`, not `constructor`, `prototype`, `tostring`, `__proto__`).
- Written only when at least one list is non-empty; removed when both are empty. A user who never uses bodies has no key, and `sensorlens.v2` is byte-identical to what 2.3.0 writes (it is written by the unchanged `serializeKit` through the unchanged `save()`).
- Parsing order (R1-11): (1) reject to the EMPTY OBJECT `emptyBodies()` = `{v:1, owned:[], wish:[]}` (never `{}`, never null) for anything that is not a plain object, for `v` other than 1, and for an own top-level key `__proto__`, `constructor` or `prototype`; (2) read only the own properties `owned` and `wish`, which must be arrays; (3) clean each element with `cleanBodyId` (non-strings and bad ids dropped); (4) drop duplicates; (5) drop from `wish` every id that is in `owned`; (6) keep the first 40 of each list. So 40 bad entries before 40 good ones cannot push the good ones out, and the result never shares an id between the lists. This order is for reading the stored key (it never throws and always returns a fresh object); it is not the import test: an import first asks `L.isValidBodiesSection`, and a section that it refuses leaves the lists alone (I18 case c) instead of becoming empty lists.
- No IndexedDB mirror, no "unreadable" copy (I16).
- Backup: `backupJson()` (2346) adds `bodies` per I21, as `{"v":1,"owned":[...],"wish":[...]}`, so the stored document, the backup field and the input of `parseBodies` have one shape (R2-1). Import (the `sl2-kit-file` handler, 3903): `pendingBodies = L.isValidBodiesSection(data.bodies) ? L.parseBodies(data.bodies) : null` (the 256 KB limit is unchanged; I18 cases a to c), next to `pendingExtra` (`extraFromBackup`; `applyPendingExtra` 365; `hold-no` 3709 clears both). `parseKit()` ignores the unknown top-level key `bodies` (allow-list), so a 2.3.0 page importing a 2.4.0 backup drops the bodies and nothing else. The future "Salva file" button of WMSE-25 saves `backupJson()`, so it covers the bodies without a change.
- The boot theme script (`build_v2.py` 42) reads `sensorlens.v2` only when shorter than 262144 characters: unchanged; the kit does not grow.

### 2.2 Pure functions (`src/v2/logic.js`, next to `cleanBodyId()`, exported on `L` near line 664)
`L.BODIES_KEY`, `L.BODIES_MAX = 40`, `L.emptyBodies()`, `L.parseBodies(raw)` (raw: a JSON string, an object or anything; never throws; returns a fresh clean object by the order above; used for the stored key and, after the validator, for an import), `L.isValidBodiesSection(raw)` (R8-1; raw: the parsed `data.bodies` value; never throws; returns a boolean and builds nothing): true only when raw is a plain object (not null, not an array, prototype `Object.prototype` or null), its own keys (`Object.keys`, which lists an own `__proto__` that `JSON.parse` creates) are exactly `v`, `owned` and `wish`, so an own `__proto__`, `constructor` or `prototype` key makes it false, `v === 1`, `owned` and `wish` are arrays and every element is a string that passes `cleanBodyId`; duplicates, an id in both lists and lists longer than 40 are valid and are normalised by `parseBodies` (I20), `L.serializeBodies(b)` (runs `parseBodies` and returns the compact JSON or `""` when both lists are empty). `APP_VERSION` becomes `"2.4.0"` (line 7). `emptyKit`, `parseKit`, `stampKits`, `serializeKit` are NOT touched (test S11 hashes their source).

### 2.3 State in `app.js`
- `var bodies = L.emptyBodies();` next to `kit`; `var pendingBodies = null;` next to `pendingExtra` (268).
- `loadBodies()` reads `storageGet(L.BODIES_KEY)` into `bodies` via `L.parseBodies`; called early in `boot()` (4203), before the first `render()`. It never saves.
- `saveBodies()`: `L.serializeBodies(bodies)`; `storageSet` when non-empty, a guarded remove (add `storageRemove` next to `storageSet` with the same try/catch) when empty. `saveBodies()` must NOT depend on `holdStores` and must not call `save()` or copy its early return (R4-4, a decision): `save()` (418 to 420) returns at once while the kit is held, and body-list writes go straight to `storageSet`/`storageRemove` of the separate key, so a held unreadable kit never blocks them and a held kit is never written by them. The kit part of an add (the `applyBody()` of I3 and its `save()`) still obeys the hold as every kit write does: the active body of that session stays in memory and the held kit on disk is untouched. Hold rule (R6-1, R7-1): while `holdStores` is true the lists and the key change only by a direct list action, by `resetKit(true)` after `hold-yes`, or by an import whose file has a bodies section (I18); the example button, the "Azzera" button on a hold with a safe copy and an import whose file has no bodies section never remove them. Wording note (R5-3): during the hold the existing banner (`app.js` 353) says that changes are not stored; that text describes the kit, which is still held, while the bodies lists are written to their own key, so the banner is left unchanged on purpose (changing it would touch a shipped string and the 2.3.0 tests), and U14 asserts the kit string and the bodies key, not the banner.
- Derived helpers: `bodyOwned(id)`, `bodyWished(id)`, `bodyActive(id)` (each the single definition of I1, used by every screen), `ownedBodyRows()` (I2), `wishBodyRows()`. They go through `knownBody(id)`.
- Actions (each ends with `saveBodies()` when a list changed; when a list changed it also sets `kit.example = false` and then calls `save()`, so that flag and any active-body change of I3 survive a reload, R3-2; then `render()`): `addOwnedBody` (I3, I20), `addWishBody` (`"noop"` when owned or already wished, `"full"` when the wish list holds 40, checked before any change; otherwise `"added"`), `removeBody` (I4), `unwishBody`, `boughtBody` (I6, returns the result of `addOwnedBody`), `clearActiveBody` (I4). The three add functions return `"added"`, `"full"` or `"noop"` and change nothing unless they return `"added"` (R2-8). Audit of `applyBody()` callers (R3-2): the four existing ones (3383, 3462, 3610, 3672) are each followed by `save()`; the only new caller is `addOwnedBody()` (also reached through `boughtBody()`, `dock-own` and `body-add`), which now calls `save()` too; no other new code calls `applyBody()`. `clearActiveBody()` already ends with `save()` (I4).
- `resetKit(confirmed)`, `applyImport(parsed)`: I18, each calls `saveBodies()` after replacing `bodies` unless I18 says to keep the lists; `loadExample()` does not call `saveBodies()` (R6-1). Audit of every caller of `saveBodies()` and of the key removal (R6-1): the list actions (add, wish, remove, bought, delete, dock own) are the user's own edit of the lists and are the only writes allowed in the hold (R4-4); `clearActiveBody()` (`body-clear`) changes no list; `loadBodies()` at boot only reads (S2); `resetKit` and `applyImport` as in I18 (the call sites are the four of I18); `loadExample` none; the removal of the key happens only inside `saveBodies()` when a list action emptied both lists or in the confirmed `resetKit` and `applyImport`.

### 2.4 Failure modes designed for
Hostile or corrupt stored value; an id the catalogue lacks (hidden, kept, not counted, survives any save); the catalogue shrinking after a live refresh (WMSE-25) hides a stored body and growing shows it again; quota or unavailable `localStorage`; two tabs (last write wins, as the kit); a 2.3.0 page on a profile that has the key (ignores it); import of a 2.3.0 backup (no `bodies`: the lists and the key stay byte-equal, I18 case b); import of a backup whose `bodies` is present but not a valid v1 section (the lists and the key stay byte-equal, never wiped, I18 case c); import of a hostile backup with a valid section (unknown top-level keys ignored, duplicates, overlap and excess normalised by `parseBodies`); the active-body clear coming back through `stampKits` (I4).

## 3. Exact changes by file

### 3.1 `src/v2/logic.js`
2.2 only.

### 3.2 `src/v2/app.js` (the executor reads every function named here before editing it)
- Commit 2 (storage): 2.1, 2.2, and from 2.3 the state (`bodies`, `pendingBodies`), `loadBodies()`, `saveBodies()`, `storageRemove` and `clearActiveBody()` (extracted from `body-clear`, which uses it from commit 2 on), plus `backupJson()` (2346), the `sl2-kit-file` handler (3903), `applyImport()` (375), `resetKit()` (389), `hold-no` (3709), `loadExample()` (4160), `boot()` (4203). The derived helpers and the add and remove actions of 2.3 (`bodyOwned`, `bodyWished`, `bodyActive`, the row helpers, `addOwnedBody`, `addWishBody`, `removeBody`, `unwishBody`, `boughtBody`) arrive in commit 3 with their first callers, so no commit carries dead code and no commit 2 test needs a control that does not exist yet (R3-1).
- Commit 3 (UI): `segControl()` (1627) and its callers (1700, 1705), the home heart (1214 to 1217), `corredo()` (1678: the Corpi section, the wish body cards, the mini line of 1701, the empty condition), `bodyCard()` (1638: the Elimina button's act), new `bodyRow(c)`, `bodyWishCard(c)`, `bodiesSection()` (class names `bodyrow`, `bodyw`-style, never `sl2-result`), `bodyInfoSheet()` (2205: I7), `catalogBodyCard()` (2194: I11), `dock()` (1631) and the handlers `body-open` (3388), `dock-own` (3521), `dock-wish` (3532), new handlers `body-delete`, `body-remove`, `body-add`, `body-wish`, `body-unwish`, `bought-body`, `body-simula`, `bodies-add` next to `body-use` (3607), and `SUCCESS_COPY` (3940) gains `"add-body"`. Every handler that opens a sheet uses `openSheet()` (497), never `S.sheet = ...` directly. `FULL` (2539) is unchanged (`bodyinfo` stays a short sheet). Toasts (Italian): "Aggiunto alla wishlist", "Aggiunto al corredo", "Tolto dalla wishlist", "Tolto dal corredo", "Lista piena: massimo 40 corpi".
- Commit 4 (Result): `resultStep()` (1446: I12), new handlers `cta-open` and `cta-wish`.

### 3.3 `src/v2/v2.css` (R1-4)
- Rule 125 is split: the declarations that make the hero look (`margin`, `border-radius`, `padding`, `color`, `background-color`, `background-image` gradient, `box-shadow`) move to a shared rule `#sl2 .sl2-result, #sl2 .sl2-cta`; `position` and `overflow` stay on `.sl2-result` only (the CTA card needs no mountain art). All the rules that style `.row`, `.met`, `.m`, `.big`, `.eyebrow`, `h4` (127 to 133) stay on `.sl2-result`. The CTA card has its own rules: `.sl2-cta .ctr` (grid: 44 px thumbnail, flexible name, wrapping button row; no use of the `152px` column), eyebrow, name ellipsis, price line, the two controls of a row (the Wishlist `button` and the RCE `a`) both carry `.cta.on-card` and get a rule with the selector `#sl2 .sl2-cta .cta.on-card` (specificity 1,3,0, which beats `#sl2 .cta` at v2.css 113, 1,1,0, and `#sl2 .cta.on-card` at 117, 1,2,0) that sets `height:44px;min-height:44px` (both, because 113 sets `min-height:56px;height:56px`; R2-12, still open after R3); U4 asserts the used height; the rule also sets a smaller font and tighter padding (R5-4): `font-size:14px;padding:0 10px;gap:6px;white-space:nowrap`, which override the 16 px font and the `padding:0 18px` of `#sl2 .cta` (113), and `#sl2 .sl2-cta .cta.on-card svg.i{width:18px;height:18px}` (R6-6; the 24 px icon of `.i` left only about 4 px of slack, the sticky buy link at 906 already uses 18 px), so "Cerca su RCE" with its 18 px icon (about 137 px) fits the button box of half the row at 390 (about 147 px) and the label never wraps or clips; the rule also sets the width (R4-5): `#sl2 .sl2-cta .cta.on-card` gets `width:calc(50% - 4px)` inside a row that is `display:flex;flex-wrap:wrap;gap:8px`, so the two controls sit side by side above 340 px, `@media (max-width:340px)` sets `width:100%` so that they stack under it, and a row with a single control (`:only-child`) is `width:100%`; `#sl2 .sl2-cta a.cta{text-decoration:none}` resets the browser underline of the RCE `<a class="cta on-card">` (the same reset `#sl2 .sl2-sbar a.cta` at 512 gives the sticky bar); no horizontal overflow at 320 px. The saved state is a text with a check (class `.cta-state`), so no disabled-button grey rule (1033) is involved. Dark mode: the dark rule at 1019 adds `.sl2-cta` to the white-text list for the eyebrow and names; the buttons stay white with `#4F3AD6` text in both themes.
- Bodies: the Corpi header row, the `bodyrow` rows, the "attivo" pill (reuses the `.bdx` look), the heart trail `.add.wi`, the wish body card spacing. Light and dark. No new colour outside the existing variables except the gradient literal already in the file.

### 3.4 `site/index.html`
Regenerated, never hand edited: recover the frozen page by removing the three `sl2-` marker blocks (`strip_v2` of `tests/v9o/test_v9o.py`), check its sha256 equals `2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a`, write it as `index.v9o.html` under a temporary `SENSORLENS_BUILD_DIR`, run `python3 src/v2/build_v2.py`, copy `index.v2.html` over `site/index.html`. Run `tests/v9l/test_v9l.py` and `tests/v9o/test_v9o.py` right after the regeneration of every commit that touches `src/v2/` (commits 2, 3 and 4).

### 3.5 `site/sw.js` (commit 2)
`APP_VERSION` 2.4.0, `const VERSION = "sensorlens-v2-5";`, the version in the header comment. No other change.

### 3.6 `site/privacy-cookie.html` (commit 2)
Line 92 gains a sentence naming `sensorlens.v2.bodies` ("le fotocamere che possiedi o desideri, solo gli identificativi, sul telefono") and the date line (137) gains an appended "Integrazione del 15 dicembre 2026: ..." (Italian, dated; the new key never leaves the phone and is in the backup file). The sentences "Ultimo aggiornamento: 25 novembre 2026." (with the period) and "Integrazione dell'8 dicembre 2026" stay (`tests/v9l/test_v9l.py` 134, `tests/v9j4/test_v9j4_review.py` 72, `tests/v2/test_v2_logic.py` 289). The privacy test gains the key name and the new date. The historical sentence "Dalla versione 2.3.0" stays.

### 3.7 Docs (commit 2, final wording in commit 4)
- `CHANGELOG.md`: new `## [2.4.0] - 2026-12-15` (English, no long dashes): Added (Result page card, bodies in wishlist and kit, body sheet, the new storage key, the backup field, check-live-catalogue, the deploy guard), Changed (body sheet RCE label, "Elimina" semantics, DEPLOY.md rewritten), Fixed (DEPLOY.md could overwrite live files). `[Unreleased]` stays empty; the 2.3.0 section stays. `tests/v2/test_v2_logic.py` 284 to 286 needs `APP_VERSION` in `logic.js` and `sw.js`, the first `## [x.y.z]` of the changelog and `Current version: **x.y.z**` in the README to be equal, so all four change in commit 2.
- `README.md` lines 5, 49, 128. `docs/COOKIE-AUDIT.md`: line 64 (the cache list gains `sensorlens-v2-5-*` in 2.4.0) and section 3 gets the new key (name, content, only on the phone, in the backup file). `src/README.md` (lines 4 and 24) and the `build_v2.py` docstring: 2.3.0 becomes 2.4.0.
- `scripts/run-tests.sh` (R4-6), the lines per commit: commit 1 adds `tests/deploy/test_deploy_text_rule.py` and `tests/deploy/test_deploy_safety.py`; commit 2 changes the comments of lines 35 and 36 and adds `tests/v2/test_v2_bodies_store.py` and nothing else (it never names `test_v2_bodies_ui.py`, which does not exist yet); commit 3 creates `tests/v2/test_v2_bodies_ui.py` (U6 to U12 and U14) and adds its `run` line; commit 4 adds no `run` line, it extends the same file with U1 to U5 and U13. Order of the `run` lines: deploy tests, storage tests, UI tests. The executor runs the whole script before every commit.

### 3.8 Deploy documentation and guard (commit 1; Appendices A to E)
This follows the WMSE-25 v10 design (whole-file guard, scoped allowlist, recovery through `systemctl start`). WMSE-25 was being revised to v10 at 17:37 when this plan was written; the documentation, allowlist format, canonical blocks and recovery come from the snapshot of /workspace/wmse25-work/r9/, while the guard module itself is now the WMSE-26 v9 design (full ordered pin, R4-1, R4-2, R5-1, R5-2, R6-2 to R6-4, R7-2, R7-3, R7-5, R8-2) and the test carries the WMSE-26 mutations; the WMSE-26 changes are listed in section 8 and must be adopted or rebutted by WMSE-25.
- `docs/DEPLOY.md` is replaced by Appendix A. Differences from the WMSE-25 file: section 4.1 is generic (no Play Console steps, no JSON sample: those remain WMSE-25's to add, section 8); section 3's rollback fence now restores, generically from the backups of section 2.1, `sw.js` first (from `sw.v<prev>.js`), then `manifest.webmanifest`, and `index.html` last (from `index.v<prev>.html`), the same order as section 4.4, and its prose says exactly that (R1-15, R2-6); a sentence says the body lists live in a separate key and a rollback to 2.3.0 loses nothing. Recovery after a failed compare is `sudo systemctl start sensorlens-cameras.service` and `sudo systemctl start sensorlens-catalog.service`; the document contains NO raw updater command line and no `--force` (R1-8).
- The guard (Appendix C, v9, R4-1, R4-2, R5-1, R5-2, R6-2 to R6-4, R7-2, R7-3, R7-5, R8-2) is a FULL ORDERED PIN. It has no detector of any kind: no command-word list, no trigger regexes, no absolute-path or redirection patterns, no Markdown parser, so a new bash construct cannot slip past it (five review rounds each found another one). The rules: (1) Characters (R5-1): the document and the allowlist files may hold only printable characters, ASCII space (U+0020) and LF; every other whitespace character (anything with `c.isspace()`, every `Zs`, `Zl`, `Zp`, so U+1680 OGHAM SPACE MARK and U+00A0 too), every control character (`Cc`, so CR and tab) and every format character (`Cf`, so BOM and zero-width space) fails wherever it is, and every line must be NFKC-stable. (2) Lines are compared after collapsing runs of ASCII spaces to one and stripping ASCII spaces at both ends of the line (leading, trailing and internal runs; R6-3), never with `str.split()`; a line that is empty after that is blank. This is safe because bash reads a run of unquoted spaces exactly like one space and a leading space means nothing to it, and the one place where a run matters, inside quotes, is closed by the guard itself: a run of two or more ASCII spaces inside single or double quotes (a quote that never closes counts to the end of the line) is refused in the document (`SPACE-RUN-INSIDE-QUOTES`); so are a backslash inside double quotes or inside single quotes when it is not followed by a letter (`BACKSLASH-INSIDE-QUOTES`; the `\n` of `curl -w` stays legal) and a continuation whose physical line ends with a quote still open (`CONTINUATION-WITH-OPEN-QUOTE`, R7-5), each physical line being scanned the way bash reads quotes; Appendix A's one quoted continuation (the `sh -c` line of the DDNS folders) is now one physical line, the logical line and its allowlist entry are unchanged; the quoted strings of allowlisted lines are reviewed in the allowlist diff. Continuation (R8-2), exactly as bash reads it: each physical line is scanned once (`line_scan`, Appendix C) for single quotes, double quotes with their escapes, an unquoted backslash, and an unquoted `#` at the start of a word (the start of the line, or after a space, `;`, `&`, `|`, `(` or `)`), which opens a comment to the end of the line. A line continues only when its very last character before LF is an unquoted backslash outside a comment; it is then joined with the next physical line with one space and the backslash KEPT, so the logical line and its allowlist entry show every join as a backslash between two spaces and the place of every continuation is pinned (splitting, removing or re-wrapping a continuation is an allowlist diff). Refused in the document outright, whatever the allowlist says, and not waivable by the exceptions file: a backslash followed by trailing spaces (`BACKSLASH-BEFORE-TRAILING-SPACE`; bash ends the command there and runs the next line as a new command); a comment that ends in a backslash (`COMMENT-ENDS-IN-BACKSLASH`; bash ignores that backslash, so the next line is a command and not part of the comment); any other unquoted backslash that is not the last character of the line (`BACKSLASH-NOT-AT-END-OF-LINE`, so also an escaped final backslash, `c\p` and an escaped space or `#`); and a physical line that follows a continuation whose quote is still open (`CONTINUATION-AFTER-OPEN-QUOTE`, next to `CONTINUATION-WITH-OPEN-QUOTE` of R7-5). Decision on the inner unquoted backslash: refused, because no line of Appendix A needs it (a scan of its 340 lines finds none; the only backslashes inside words are the legal single-quoted backslash-letter of `curl -w '%{http_code}\n'`), so the rule costs nothing and removes every escape trick from the shapes the guard has to reason about. Prose is scanned the same way (Appendix A has no prose line ending in a backslash). (3) Ordered and counted (R5-2): within each scope the sequence of non-blank logical lines of `docs/DEPLOY.md` must equal the sequence of the allowlist (Appendix B) for that scope exactly, same lines, same order, same multiplicity. The scopes are the document (outside the two marker blocks; the four marker lines are part of its sequence, so a block cannot move) and `[docs/DEPLOY.md#deploy-site]` and `[docs/DEPLOY.md#deploy-first-install]` (between their markers, R1-16). Adding, deleting, repeating, moving or swapping a line, or adding a second rollback fence, is therefore an allowlist diff in the same commit; blank lines and trailing ASCII spaces (never after a backslash, which is refused) are the only free edits. The canonical blocks stay hard-coded in the test. The security property is: no line can enter, leave, move or repeat in `docs/DEPLOY.md` without an explicit, reviewed allowlist edit. The guard does not judge what an allowlisted command does: that judgement stays with the human and the code review of the allowlist diff (rule (b) below and `scripts/check-live-catalogue.py` are the behavioural checks that count). The allowlist is large because it lists every line in order (256 entries: 245 for the document, 6 for the `deploy-site` block, 5 for the `deploy-first-install` block, almost all prose, with the repeated lines such as the closing fence listed each time). A second guard runs over the allowlist file itself (`lint_file()` and `lint_allowlist()`, Appendix C). It rejects an entry with a risky shape: a glued or `<>` redirection (`x->/etc/...`, `1<>`, `>file`), `//` outside a URL, `-delete`, `-exec`, `sort -o`, `python` of any version, `.` or `source` sourcing, `find`, `xargs`, `eval`, `exec`, `sh -c`, `$(`, `site/`, `rsync`, an updater name, `--force` or `--once`, and, for every entry of every document, a file-operation rule (R6-2, R7-2, R7-3) that is defence in depth and makes no completeness claim: an entry that MENTIONS THE SITE (`<DOCROOT>` or `<BACKUP_DIR>` in any case, `obiettivi`, `/srv/` or `/var/www`) AND has a redirection `>` (any spacing, after the `<PLACEHOLDER>` names are removed), `cd `, a variable assignment or `$`, a path-qualified binary (`/bin/`, `/usr/bin/`, `/sbin/` and the like), a backslash, or a file-operation word (`cp`, `install`, `mv`, `rsync`, `tee`, `dd`, `ln`, `rm`, `sed`, `truncate`, `touch`, `chown`, `chmod`, `mkdir`, `tar`, `curl`, `wget`, `unzip`, `patch`) once backslashes and quotes are stripped, must be, as an exact string, one of the lines of `FILE_OPS[document]` in the guard (a dict, one ordered list per document; for `docs/DEPLOY.md` 17 lines: the three backups, the six rollback restores with their extensions, `install -d`, the two `cp -a` backups of the data files and of the images, the `assetlinks.json` backup, the `chown`, the `sed | tee` line and the read-only `curl` check of the `obiettivi/` URL), or one of the canonical block lines hard-coded in the test; no regex describes a legitimate line and the exceptions file cannot waive this rule. It enforces the structural live-overwrite rules on the allowlist content: the `rsync` exclude pair only in `deploy-site`, `--ignore-existing` only in `deploy-first-install`, the canonical lines present once, in order and only in their own block, `systemctl start` only in the two recovery lines (`sensorlens-cameras.service`, `sensorlens-catalog.service`), an unknown scope header (a typo) fails, and the `FILE_OPS` lines of that document present in its document scope exactly once each, as full exact lines (extensions included), in the hard-coded order (backups, then the section 3 restores sw.js, manifest, index.html, then the same three for 4.4), with no sorting, no repeated line and no extra file-operation line, and never in a block scope. The test's order check reads every `sudo cp` line naming `<DOCROOT>` in sections 3 and 4.4 as a full line, counts every fence opener of any kind (backticks or tildes, any info string) so that exactly one fence is open in each, and scans the WHOLE document: any logical line that mentions the site, may write and is neither a `FILE_OPS` nor a canonical line fails (R7-2). The allowlist file has one section per document (R6-4): the headers are `[path]` and `[path#block]`, each document's check reads only its own sections and ignores the others, and `lint_headers()` requires every header to name a document of the known `DOCS` list (today `docs/DEPLOY.md`) that exists, a known block of that document, no repeated header, and every line to be a header, a comment, a blank line or a `+ entry`. An entry that legitimately hits a shape rule is listed one by one in a short reviewed file, per document (`tests/deploy/fixtures/deploy_lint_exceptions.txt`, Appendix B2, same `[path]` headers: 10 entries for `docs/DEPLOY.md`, a maximum of 12 is asserted, each must also be an entry of the same document; R7-3). The residual risk, stated once and finally (R7-2): NO lint can recognise every shell write (a command can be spelled, quoted, indirected or composed in more ways than any list), so the lint does not try and no finding of the form "this other spelling of a write is not recognised" is a defect of the guard. The security property of the guard is the ordered full pin plus the mandatory human and code review of every allowlist diff: no line enters, leaves, moves or repeats without an allowlist edit, and a reviewer approves or rejects that edit. The lint is defence in depth that makes the shapes the reviews found impossible to approve by accident. A bypass worth a finding must get a line into `docs/DEPLOY.md` without an allowlist diff, or must be a line that a reviewer reading the allowlist diff could not see. `SAFE_ABS`, the trigger list, the command-word list and the set-based pin of v4 and v5 are gone. The eleven lines of Appendix A that v4 reworded (ten prose lines and one comment line in a fence: "first install" became "first setup", "# install sensorlens-ddns.service" became "# set up ...", the four `location = /sw.js` mentions became "the `sw.js` location block", "(the `site/` folder)" became "(its site folder)", the camera updater file name became "the camera updater script", "`sudo systemctl daemon-reload` and enable" became "a systemd daemon reload and enable", "make the old" became "render the old", "rename it" became "give it a name") stay as they are; under the full pin they only keep the allowlist and the lint exceptions shorter. Appendix A did not change for v5, v6 or v7.
- Appendix D is the test (218 mutations: the 201 of v8, every one still rejected, plus 17 R8 forms (the three attacks of the R8 report: the nginx reload line split by a backslash followed by a space, two spaces after the first backslash of the updater install block, `# keep this \` before an echo into `/etc/nginx/sites-available/sensorlens`; an escaped backslash at the end of a line; three must-fail controls of the free edits (R8-3): the nginx line split by a real `&&` continuation, a continuation removed and a continuation re-wrapped at another word; and spaces after each of the 10 continuation backslashes of the guide; the v8 guard accepted 15 of the 17 with its real allowlist and 16 of the 17 once the allowlist was regenerated and linted; v9 rejects all 17 with the real allowlist, and the 14 attack, escape and trailing-space forms whatever the allowlist says, while the three layout controls can only pass through an allowlist diff that shows the new layout); the 201 of v8 were the 183 of v7 plus 18 R7 forms (13 for R7-2: ten spellings of a write that v7 did not recognise, `cat`, `printf` and `awk` with a spaced redirection, `/bin/cp`, `/usr/bin/install`, `c\p`, a variable holding the docroot, `cd` into it then a relative `cp`, a literal `/srv` path, a lowercase placeholder, plus a `/var/www` redirection and two writing fences placed outside sections 3 and 4.4; and 5 for R7-5: a continuation inside double and single quotes, a backslash then spaces inside double quotes, a backslash then a space inside single quotes, a backslash before the closing double quote; the v7 guard accepted 12 of the 13 and all 5 once the allowlist was regenerated, v8 rejects all); the 183 of v7 were the 165 of v6 plus 18 R6 forms: 13 appended or inserted (a second 4.4 fence opened with `sh`, one opened with tildes, a fence without an info string holding a restore of a backup file, `cp -p` and `cp -a` from `<BACKUP_DIR>`, `cp -p` from a relative path, `cp -p -L` out of the docroot, `mv`, `install`, `tee` and `dd` onto the docroot, and two spaces inside single and inside double quotes) and 5 rewritten-document forms (the extension of a restore source or destination changed, in section 3 and in 4.4, `-L` put between `-p` and the path, two spaces inside the quotes of an allowlisted line); the v6 lint accepted 14 of the 18 once the allowlist was regenerated from the mutated document, v7 rejects all), the canonical blocks hard-coded (not read from the file under test), and 54 checks: the new file passes; the old file of main fails (67 violations; fixture `tests/deploy/fixtures/DEPLOY.main-ddb62d3.md` = the OLD `docs/DEPLOY.md`, taken with `git show origin/main:docs/DEPLOY.md` BEFORE it is replaced; sha256 `ace7175219a6562e132cb69a63c73da536c81b93015a2eaf66dfc84e37b35a36`); harmless prose and a read-only `ls` line FAIL until they are allowlisted (in sequence) and pass once they are; a line placed inside the shared block fails the pin and fails the canonical check even when the allowlist is regenerated from it; blank lines, leading and trailing spaces (never after a backslash: that is refused, R8-2) and runs of spaces outside quotes are the only free edits (a control with extra and leading spaces passes, two spaces inside quotes fail); an allowlist with two entries swapped, one repeated or one missing fails on the real document; no stale allowlist entry (sequence equality); the rollback order read over ALL lines of section 3 and of 4.4 (every `sudo cp` line naming `<DOCROOT>` compared as a full exact line, every fence opener of any kind counted, one fence each), which rejects every reordered, repeated, re-extensioned or second rollback fence, and the allowlist lint rejects the same documents even when the allowlist is regenerated from them (the pin then passes); a sweep over all code points: the 252 that are whitespace, control or format characters other than ASCII space and LF are all classed as bad, every code point that `str.split()` would drop is among them, and for each one a line of only that character and that character replacing a space of an allowlisted command both fail; the allowlist and exceptions files refuse U+1680, U+00A0, tab and CR and `load_allow` refuses a file that holds U+1680; the allowlist lint passes on the allowlist file, rejects 70 dangerous or risky entries (every R4-1 and R4-2 shape, the structural rules, a missing, repeated or fourth rollback line, a restore of another file, an unknown scope, a canonical line outside its block, 18 R6-2 file-operation cases and 12 R7-2 cases, each also when the entry is listed as an exception, and a regenerated-allowlist run that checks `order_ok` over the whole document), reports a lint exception that is no longer an allowlist entry, and a smuggled line that a reviewer allowlisted passes the pin but fails the lint; the multi-document rules (R6-4): a document reads only its own sections, a second document with its own section passes and fails when its text changes, `lint_headers` rejects 12 wrong headers or lines (unknown document, missing file, block typo, block of a document that has none, repeated header, typo in the document name, entry with a leading space or without the space, empty entry, free text, entry before a header), and the shape and file-operation rules also run on the entries of other documents; per-document `FILE_OPS` and exceptions (R7-3: a second document's list passes, and is exact, ordered and counted in 5 failure cases; an exception of the second document passes for it, one that is an entry of another document or of none fails, a document not in `DOCS` fails); `quote_problems` against 15 bash cases (R7-5); `line_scan` against 12 bash continuation cases (R8-2); a check that joined entries keep their backslash; no updater line; no long dash. The lead ran Appendices A to D together on a box: 54 checks PASS, 218 mutations caught (180 appended or inserted, 28 rewritten-document forms, 10 trailing-space forms), 0 failures.
- `scripts/check-live-catalogue.py` and `tests/deploy/test_deploy_safety.py` (written by the executor from Appendix E):
  - (b) Behaviour rule. Extract the lines of the two canonical blocks; apply exactly these rewrites and no others (remove `sudo `, the argument `--chown=<SERVICE_USER>:<SERVICE_USER>`, and `-o <SERVICE_USER> -g <SERVICE_USER>` of the `install` lines; replace `<DOCROOT>` with a temporary docroot); fail if another `<...>` is left; run with `bash -euo pipefail` in a temporary working directory holding a copy of `site/`. Sentinels in the docroot: a newer `lenses.json`, `fotocamere.json`, `update-status.json`, `resolving-power.json`, one file in each photo folder, `.well-known/assetlinks.json`. After the `deploy-site` block the sentinels are byte for byte and mtime unchanged, `index.html` and `sw.js` are new, `index.html` is written last. The `deploy-first-install` block run against the same sentinels changes none of them. It needs `rsync` (present on `ubuntu-latest`; the lead's box has none, so the first real run is the executor's).
  - (c) Compare rule: Appendix E.
  - Honest limit (printed in the PR): the text rule is a tripwire and a forcing function for review, not proof against an editor who hides a command. The protections that count are rule (b), rule (c), and that the lead is the only deployer. The first-install block is, by its nature, able to put the repository's older starter catalogue in place of a MISSING live file; that is its job on a first install and the document says so (R1-16); it is not scoped to be harmless on an update, it is scoped to be un-pasteable elsewhere in the document and to be flagged by the guard if it moves.

## 4. Order of work and the one-PR rule

Branch `wmse26-bodies-cta` from `main`. Commit (i) is the lead's plan and docs commit (section 0). The executor runs the baseline first (5.1) and commits only the backup fixture as commit (ii). Then the four feature commits of section 0 in order. Six commits in total (R2-7). Before each commit the executor runs the whole `scripts/run-tests.sh`; each commit is green on its own. One draft PR. No edit to `.github/workflows/ci.yml`; no out-of-scope file in the diff.

## 5. Test plan

### 5.1 Baseline (before any change, on `main` ddb62d3, first thing the executor does)
- `scripts/run-tests.sh` output and counts (357 checks in `test_v2_mobile.py`); sha256 of every file under `site/`; sha256 of the source text of `emptyKit`, `parseKit`, `stampKits`, `serializeKit`.
- Screenshots (brief, Baseline) at 390x844 light and dark, 320x568 light, into `/opt/cursor/artifacts/wmse26/before/`.
- The real 2.3.0 backup fixture: drive the 2.3.0 page (example kit, a manual lens, a body of a second mount, streak and targets seeded in `sensorlens.v2.extra`), copy the backup textarea, commit `tests/v2/fixtures/backup-2.3.0.json` with the stored `sensorlens.v2` string as `backup-2.3.0.kit.txt` and the sha256 of both.
- Read-only live snapshot with `scripts/check-live-catalogue.py snapshot https://www.sensorlens.it` after commit 1; keep `before.json` as an artifact.

### 5.2 New tests (Playwright for Python 1.65, Chromium)
`tests/v2/test_v2_bodies_store.py` (commit 2; storage only):
- S1 the 2.3.0 fixture imports with no error, no `sensorlens.v2.bodies` key, kit equals the fixture kit; S2 opening the page on a stored 2.3.0 kit writes neither `sensorlens.v2` nor the bodies key (a `localStorage.setItem` spy and a before/after compare), the active body is drawn from the kit (R1-1), and a later unrelated save writes the same string `serializeKit(parseKit(fixture))` gives; S3 with no body activity the key stays absent; S4 round trip (commit 2 has no body UI, so the lists are seeded by writing a valid `sensorlens.v2.bodies` document before the page opens; R3-1): reload, `Copia JSON` contains `bodies` last (R1-25) and equal to `{"v":1,"owned":[...],"wish":[...]}`, the same JSON as the stored key (R2-1), Azzera clears kit and key, import of that exact text restores both identical (the stored key byte-equal to before); S5 hostile stored value (not JSON, `{"v":2}`, a top-level `__proto__`, arrays of non-strings, 10000 ids, bad characters, upper case, duplicates, an id in both lists, 40 bad ids before 40 good): the parsed value is exactly `{v:1,owned:[],wish:[]}` or the clean lists (never `{}`), no throw, `sensorlens.v2` untouched (R1-11); S6 (R8-1, R8-3) the import rule of I18 outside the hold: before each import `sensorlens.v2.bodies` is seeded with a non-empty document (`{"v":1,"owned":["sony-a1"],"wish":[<a second id the catalogue knows>]}`), the backup's kit part is valid, and after the import and after a reload: (i) `bodies` = `{"v":2,"owned":["sony-a1"],"wish":[]}`, (ii) `bodies` without `v` (`{"owned":["sony-a1"],"wish":[]}`), (iii) a `bodies` that is not an object (`"x"`, `[]`, `null`, `7`), plus a section with an own `__proto__` key and a section with one element that fails `cleanBodyId`: the key is byte-equal and the rest of the backup imports; (iv) a valid empty section `{"v":1,"owned":[],"wish":[]}`: both lists are replaced, so the key is removed; (v) no `bodies` field (the real 2.3.0 fixture of 5.1): the key is byte-equal; and a valid section with duplicates, an id in both lists and 41 ids is applied normalised (I20); a unit check of `L.isValidBodiesSection` covers the same values (the shape the page writes always carries `"v":1`, S4; R2-1); S7 ids that pass `cleanBodyId` but are not in the catalogue stay on disk after an unrelated save (an existing lens action), after an import of the page's own backup and after a reload (the "body action on another id" and "not drawn or counted" parts need commit 3 controls and are in U7; R3-1); S8 `sensorlens.v2.unreadable` and the IndexedDB mirror keep working, and the source of `saveBodies()` contains no `holdStores` (a text check, R4-4; the behaviour is tested in U14 because commit 2 has no control that adds a body while a kit is held); S9 `resetKit` clears the key when no hold is on, and `loadExample` leaves the key byte-equal (R6-1); S14 (R6-1, R7-1, R7-4) the hold paths of I18, each on a kit seeded with a value that does not parse (a safe copy) and `sensorlens.v2.bodies` seeded with ids the catalogue does not know, and after each step a reload: (a) a tap on "Prova con un esempio": the key is byte-equal, the held kit string is byte-equal, `sensorlens.v2.unreadable` is unchanged, and the page shows the hold again; (b) the same tap on a readable empty kit with the same seeded key: the key is byte-equal after the tap and after a reload; (c) after the example tap of (a), the example banner's "Azzera" (1688, the `reset` handler on a safe-copy hold): the hold is released, the empty kit is saved and the key is byte-equal; (d) an unsafe copy (R8-5): first every `sensorlens.v2.unreadable` key (the bare key and its suffixed copies) is removed, because `keepUnreadable` returns at 320 to 321 without calling `storageSet` (and `copyFailed` stays false) when a stored copy already equals the held string; then a storage stub refuses the write of `sensorlens.v2.unreadable`, and the test asserts that the hold prompt appears before any step: "Azzera" and a file import only ask, nothing changes, the key is byte-equal; `hold-no` changes nothing; (d2) after `restart-hold` and `hold-yes`, or after the `reset` prompt and `hold-yes`: `resetKit(true)`, the key is removed; (e1) safe-copy hold, a chosen backup file WITH a bodies section (an empty one too): `applyImport` runs at once, the lists are replaced (an empty section removes the key); (e2) safe-copy hold, a chosen 2.3.0 backup WITHOUT a bodies section: the kit is replaced and the key is byte-equal; (e3) unsafe-copy hold, a chosen file: the prompt, the key byte-equal, then `hold-yes` imports (`applyImport(pendingImport)`): with a bodies section the lists are replaced, without one the key stays byte-equal; (e4) no hold, a 2.3.0 backup without a bodies section: the key stays byte-equal; (f) (R8-1, R8-3) the five import cases (i) to (v) of S6 inside the hold, the key seeded non-empty and the hold re-created before each, once with a safe copy (the import runs at once) and once with an unsafe copy (after the prompt and `hold-yes`): (i), (ii), (iii) and (v) leave the key byte-equal, (iv) removes it; S10 40 plus 40 ids fit the 256 KB limit; a seeded or imported list of 41 or more keeps the first 40 (I20); the add actions at the cap need commit 3 and 4 controls and are tested in U11 (commit 3) and U13 (commit 4) (R2-8, R3-1); S11 the source text of the four kit functions has the same sha256 as at ddb62d3; S12 (R1-9, R1-1) a seeded id that is both active and in the owned list, and an active id in no list: neither case writes storage on open ("one row, counted once" needs the commit 3 section and is asserted in U7; R3-1); S13 `body-clear` (the existing "Azzera corpo", from commit 2 on through `clearActiveBody()`) leaves `kit.bodyId` AND `kits[active].bodyId` null after `save()` and after a reload, other kits keep their ids, and a seeded wish entry of the same id survives (R1-5, R1-10); the same assertions for `body-delete` and `body-remove`, which are commit 3 controls, are in U9 (R3-1).
`tests/v2/test_v2_bodies_ui.py` (created in commit 3, extended in commit 4), 390x844 and 320x568, light and dark for layout and colour checks:
- Commit 3. U6 the body sheet in the three states (a), (b), (c) of I7 with the tiles, brand box and compat line present in all three (R1-2), actions of each (add, wishlist, unwish, simula opens the swap sheet with this body selected, imposta, rimuovi, bought), the absence of the quoted literal "sim" in the page; and (R2-14) "Simula" from state (a) followed by `sim-apply` ("Rendi … il corpo attivo", 3669 to 3678) leaves that body active, both lists and the `sensorlens.v2.bodies` key unchanged, and its sheet, opened again, still in state (a) with "Aggiungi al corredo" and "Wishlist"; U7 sections: bodies above lenses in Corredo and Wishlist, counters (segment, home heart, wish mini line) include bodies (R1-12), the "attivo" mark, an active body in no list is a row counted once and its sheet is state (a), an active body in the list is one row, the example kit's body is a row, an id that is both active and owned is one row counted once (from S12), an unknown id is neither drawn nor counted and stays on disk after a body action on another id (from S7; R3-1); (R2-9) with no active body, no lens and only one wished body: `[data-empty]` is absent, the segment reads Possiedo 0 and Wishlist 1, Possiedo shows the "Scegli la fotocamera" button, the Corpi header with count 0 and "Aggiungi", the foot "Nessun corpo nel corredo.", then exactly one `[data-coverage-empty="1"]` card with "Aggiungi un obiettivo per vedere la copertura" placed after the Corpi section and before the lens mini line (R3-8), and the lens foot "Niente in questa lista." of Possiedo, and in the Wishlist view the body card, the mini line "1 desiderio" and NO `.sl2-foot` ("Niente in questa lista." absent, R4-3); with no wish of any kind (no wished lens, no wished body) the Wishlist view still shows the foot; with nothing at all the old empty card (`data-empty="1"`, "Il tuo corredo parte da qui") is unchanged; U14 (R4-4, commit 3) seed `sensorlens.v2` with a value that does not parse (the unreadable-kit hold, the page shows its hold prompt and the string stays in `sensorlens.v2.unreadable`), then add a body with `body-add` from the Corpi catalogue (another with `bought-body` and a third with `dock-own`): the `sensorlens.v2.bodies` key is written with the ids, the stored `sensorlens.v2` string is byte-equal to the seeded one, `sensorlens.v2.unreadable` is unchanged, and after a reload the lists are still there; the hold banner text is not asserted and not changed (R5-3); U8 rule 3 (the first body becomes active, the second does not), for each of `body-add`, `dock-own` and `bought-body` acting on the first body: after a reload, `kit.bodyId` and the active `kits[].bodyId` in `sensorlens.v2` are that body, the big Corpo attivo card shows it and it is still in the owned list (R3-2); a second body added the same way leaves the first active after a reload; same-mount bodies both owned, "L'ho comprato" on a body (the success page, title and line equal to the lens one, the list move, activation by rule 3); U9 "Elimina" versus "Azzera corpo" versus "Rimuovi" per I4, each followed by a reload (R1-5) and asserting `kit.bodyId` and the active `kits[].bodyId` null where I4 clears the active body and other kits' ids kept (the S13 assertions for the commit 3 controls `body-delete` and `body-remove`; R3-1), plus the wish-and-active case (R1-10: Elimina keeps the wish entry and the Wishlist still shows the body); U10 Esplora body rows: check only when owned, heart when only wished, "attivo" pill when active (R1-17); the dock for a body (the success copy of I10, Back behaviour), the dock disappears when the body is saved; the "Aggiungi" header button pushes a history entry, the screen then shows the Corpi catalogue (`.sl2-main[data-catalog="bodies"]` present, the tab `[data-act='catalog'][data-cat='bodies']` has `aria-selected="true"` and at least one `[data-body-card]` is visible), and Back returns to Corredo (R1-13, R2-3, R2-10); the next tap on the Esplora tab opens Corpi again (stickiness, I8, R2-13); U11 the full list refuses a 41st body with the toast "Lista piena: massimo 40 corpi" (I20), for each of `body-add`, `dock-own`, `bought-body`, `body-wish` and `dock-wish` (the commit 3 controls; `cta-wish` arrives in commit 4 and is U13, R3-1): no success page (`showSuccess` not shown), `S.tab`, `S.sub` and the history length unchanged, the stored key byte-equal, and for `body-add` and `bought-body` of a wished body the body is still in the Wishlist view (R2-8); U12 desktop `?mobile=0` unchanged.
- Commit 4. U1 the Result card for: lens and body; body only (the lens is a manual focal, so no catalogue lens); lens only (a catalogue lens whose result is a format only); lens owned ("Nel corredo"); lens wished ("Già in wishlist"); body owned; body wished; neither (no card); a lens without an OpticalLimits verdict; the incompatible branch unchanged (no card). On the normal path (`scelta-go` makes the chosen body active) the body row still shows the button "Wishlist" and the RCE link (R1-1). The texts "Compatibile con" and the "Formato ..." card are absent in every state. U2 the buttons: a wishlist tap adds the item, shows the toast, does not navigate (history length and `S.step` unchanged), does not change `kit.bodyId` even when `S.calcBodyId` differs from the active body; the RCE link has the expected `href`, `target`, `rel` and is present when the item is saved; a camera without a path has no RCE link and still has "Wishlist". U3 computed colours (white background, text `rgb(79, 58, 214)`) in light and dark, and the card background equals `.sl2-result`'s; U4 no text overflow in the CTA controls (R5-4): for each Wishlist control and RCE link, in light and dark at 390 and 320, `scrollWidth <= clientWidth`, the label is on one line (the used height stays 44), the icon computes to 18 px and the control sits inside the card; U4 no horizontal overflow at 320 (`scrollWidth <= clientWidth`) on the Result page with the longest names (`"Hasselblad H3DII-39"`, `"Panasonic Lumix DC-S5M2X"`), and the two buttons share a row at 390 and stack at 320; the used height (`getBoundingClientRect().height`) of every `.sl2-cta .cta.on-card` control is 44 in light and dark at 390 and 320 (R2-12); at 390 the two controls of a row have the same `top` and each is about half the row width, at 320 the second control is below the first and both are the full row width (R4-5); the computed `text-decoration-line` of the RCE link is `none`; U5 (R1-3, R1-18) the row name opens the sheet and the sheet SHOWS that lens or that body (its name is in the sheet text), and Back closes it and the Result page remains. U13 (moved from U11, R3-1) `cta-wish` on a body when the wish list holds 40: the toast "Lista piena: massimo 40 corpi", no navigation (history length and `S.step` unchanged), the stored key byte-equal, the row still shows the button "Wishlist".
Commit placement audit (R3-1). Every test runs only against controls that exist in its commit: commit 1 tests touch no page; commit 2 tests (S1 to S14) use the page open, seeded `localStorage`, the existing backup sheet ("Copia JSON"), the existing import, "Azzera", the example kit, `body-clear` and existing lens actions, nothing else; commit 3 tests (U6 to U12) use the body sheet, the Corpi section and its header, the dock, the Esplora body rows, `body-add`, `body-wish`, `body-unwish`, `bought-body`, `body-delete`, `body-remove`, `body-simula` and the existing `sim-apply`; commit 4 tests (U1 to U5, U13) are the only ones that use `resultStep()`'s card, `cta-open` and `cta-wish`. The executor checks this list again before each commit.
Deploy tests (commit 1): `tests/deploy/test_deploy_text_rule.py` (Appendix D), `tests/deploy/test_deploy_safety.py` (3.8, Appendix E).
CI wiring: `scripts/run-tests.sh` gets the `run` lines listed in 3.7 per commit (deploy, then storage, then UI; commit 2 never names the UI file). Not `ci.yml`.

### 5.3 Updates to existing tests, by commit
- Commit 2 (version and cache; R1-6, R1-19): every assertion that names `2.3.0` or `sensorlens-v2-4` moves to 2.4.0 and `sensorlens-v2-5`: `tests/v2/test_v2_mobile.py` (2, 1562, 1564, 1566), `tests/v9j/test_v9j2_text.py` (40), `tests/v9j/test_v9j_cameras.py` (77), `tests/v9j/test_v9j_pwa.py` (81, 82, and the positive `startswith` of 148), `tests/v9l/test_v9l.py` (127), `tests/v9l2/test_v9l2.py` (28), `tests/v9m/test_v9m_canonical.py` (85), `tests/v9m/test_v9m_favicon.py` (44), `tests/v9m/test_v9m_install.py` (129), `tests/v9n/test_v9n.py` (76, 77), `tests/v9o/test_v9o.py` (49, 50), the comments of `scripts/run-tests.sh` 35 and 36. `tests/v9j/test_v9j_pwa.py` 115 to 148 also seeds `sensorlens-v2-4-core` and `sensorlens-v2-4-runtime` and asserts that both are gone, while the positive check wants a key starting with `sensorlens-v2-5-` (the two checks are different assertions on different prefixes; R1-19). `tests/v2/test_v2_logic.py` 284 to 289 (version agreement and privacy content). Historical text stays: the 2.3.0 CHANGELOG section and "Dalla versione 2.3.0".
- Commit 3: `tests/v2/test_v2_mobile.py` 2196 to 2201 (the body sheet of a body made active by `body-use` and in no list, which is state (a) under David's approved rule, I1 and I7; R2-4): the check is renamed "the active body not in a list keeps Corpo attivo and offers Aggiungi al corredo, Wishlist and Cerca su RCE"; it keeps `body-use` == "Corpo attivo", the one `[data-buy='1']` link with "scheda-prodotto" in its `href`, `.sub3` and `.cmp`; "Compra su RCE" becomes "Cerca su RCE" and the price check reads "RCE oggi" and "€"; line 2200 `"Wishlist" not in` the sheet text is INVERTED to `"Wishlist" in` it, and the check adds `"Aggiungi al corredo" in` the sheet text; lines 2202 to 2206 stay (the body is in neither lens list) and gain "no `sensorlens.v2.bodies` key". The test is never kept green by treating the active body as owned (that would bring back R1-1), 2742 to 2745 (a camera without a path: no RCE link, the Wishlist control exists), 2210 to 2213 and 3150 to 3152 (the trail check moves to the "attivo" pill: `[data-active-mark]` count 1 and `.add.in` count 0 for an active body that is not owned; R1-17), 3054 and 3070 (`body-delete` on the Corredo big card; the 3070 one is the Elimina after a reload seed), the dock tests 565 to 571 stay (the wish count "3" is lenses only in that kit).
- Commit 4: `tests/v2/test_v2_mobile.py` 2645 to 2648: keep `body_id == "sony-a1"` and `"A1" not in` the result text (this is a format-only result: `S.calcBodyId` is null while the kit body stays, so a body row fed from `kit.bodyId` would wrongly show the A1; R1-23); the assertion `"Formato APS-C" in` the page becomes "not in" (the card is gone; the format stays in the hero eyebrow, which the test already asserts); any test that reads "Compatibile con" (grep).

### 5.4 What is NOT tested by CI (honest limits)
No real phone, no real server run (Homelab deploys after David's OK). Rule (b) first runs in the cloud VM. No full keyboard and screen reader pass; the new controls are real `button` and `a` elements with visible text and an `aria-label` where the text is an icon only.

## 6. Acceptance criteria and proofs
The brief's Acceptance 1 to 8, with: 1 green run URL per commit of the six (section 0: the plan and docs commit, the baseline fixture commit, the four feature commits; R2-7); 2 `tests/v9l` and `tests/v9o` green and the sha256 of `site/index.html` before and after each regeneration; 3 `test_v2_logic.py` 284 and the grep of `sensorlens-v2-4` (only deliberate historical lines remain); 4 S1 to S14; 5 U1 to U14 and the screenshots in every state at 390 and 320, light and dark; 6 gitleaks output or "not available"; 7 the dash grep on the changed prose files; 8 `test_deploy_text_rule.py`, `test_deploy_safety.py` and the compare output on the live site, and the diff file list. Human acceptance (David, before merge): the non-technical summary and his explicit OK; nothing before.

## 7. Risks and edge cases the reviewers should attack
- R-a The three independent facts of I1 (owned, wished, active): counts, sections, sheet state, Result card state, Esplora state and the dock must use `bodyOwned`, `bodyWished`, `bodyActive`, never re-derive.
- R-b The Result card acts on `S.calcBodyId`, not `kit.bodyId`; its "Nel corredo" for a body is true only when the body is in the owned list.
- R-c `save()` and the kit: nothing in the new code writes `sensorlens.v2` except the existing `save()`, and only through `clearActiveBody`, `applyBody` and the existing lens actions.
- R-d History: the Result card never calls `settle()` or `replaceNav()`; the sheets use `openSheet()` after setting `S.detailU` or `S.bodyInfo`; the "Aggiungi" header uses `goTab()`.
- R-e The generated page contains all of `app.js`: the `"sim"` literal, the 256 KB and 262144 limits.
- R-f Counters with unknown ids; the same body active and in the list.
- R-g The old "Elimina" test and the `body-clear` handler now serve different buttons.
- R-h The guard is a full ordered pin (v9): the sequence of non-blank logical lines of `docs/DEPLOY.md` per scope equals the allowlist sequence exactly (lines, order, multiplicity), whitespace other than ASCII space and LF is refused, runs of spaces collapse only outside quotes, a backslash or an open quote inside quotes is refused, a continuation is read exactly as bash reads it and keeps its backslash in the logical line, and a backslash before trailing spaces, at the end of a comment or anywhere but the end of a line is refused (R8-2), the allowlist file is linted for risky shapes, for the live-overwrite structure and (defence in depth) for the exact hard-coded site-touching lines of each document in their order (`FILE_OPS[document]`), its headers name known documents, and the files change together. The allowlist diff is the review point of any change of the document, and judging what an allowlisted line does stays with human and code review (R2-5, R2-11, R3-3 to R3-6, R4-1, R4-2, R5-1, R5-2). There is no detector left to bypass. The residual risk is stated once and finally: no lint can recognise every shell write, so the security property is the ordered pin plus mandatory human and code review of every allowlist diff; a reviewer approving a dangerous entry is the last line, and a finding that only names another spelling of a write the lint does not recognise is not a defect of the guard (R7-2).
- R-k The cap (I3, I20): the check comes before any change, and no action continues to a success page or navigation on `"full"` (R2-8).
- R-i Layout at 320 px of two buttons per row in a purple card with long names.
- R-j The WMSE-25 sync of the guard files (section 8).

## 8. Rebase notes for WMSE-25 and sync points (R1-22)

- Versions: WMSE-25 moves to 2.5.0 and `sensorlens-v2-6`; the same list of tests (5.3, commit 2) moves again; `tests/v9j/test_v9j_pwa.py` also seeds `sensorlens-v2-5-*`. CHANGELOG 2.5.0 goes above 2.4.0; README lines 5, 49, 128 and COOKIE-AUDIT line 64 change again.
- `site/index.html`: regenerated by whoever rebases, never merged by hand.
- `docs/DEPLOY.md` and the guard (SYNC POINT): WMSE-26 carries the shared deploy safety (sections 1.1, 2, 2.1, 3, 4.3, 4.4 and the generic 4.1 sentence). Section 4.1 here says the live well-known file holds only "the SHA-256 fingerprints of the signing certificates of the Android app (see `docs/play-store-twa.md`)": this generic sentence is the shared text that stays. The Play Console fingerprint steps and the JSON sample remain WMSE-25's to add in 4.1, once (they must not be inserted twice). The guard files live in `tests/deploy/` (module, allowlist, fixtures, text-rule test, `test_deploy_safety.py`, `scripts/check-live-catalogue.py`); WMSE-25's `tests/android/` copies are dropped in favour of them, and it adds, in its own commit: `docs/play-android-app.md` to the `DOCS` list (and its block names, none, to `BLOCKS`) in `deploy_guard.py`, so that `lint_headers()` accepts the header only for a file that exists; a `[docs/play-android-app.md]` section of `+ entry` lines in the same allowlist file (each document reads only its own sections and ignores the others, so the two checks do not disturb each other; an empty section is fine); a `check()` call for that document in the text-rule test with its own allowlist; and, if the document has a line that mentions the site and may write (3.8), a key `"docs/play-android-app.md"` in the `FILE_OPS` dict of `deploy_guard.py` with those exact lines in order (R6-2, R7-3; the list of `docs/DEPLOY.md` is not touched, and a document without a key has none), and its reviewed exceptions, if any, under its own `[docs/play-android-app.md]` header in the exceptions file (each exception must be an entry of that same document). This plan's guard is the r9 snapshot of WMSE-25 plus changes that WMSE-25 should adopt or rebut: the updater script names, `--force` and `--once` in the scan's forbidden list (R1-8); the section 3 fence restoring `sw.js` (R1-15); the live field list of Appendix E (R1-7); the allowlist hygiene check (`stale_allowlist`); and the v9 guard of R4-1, R4-2, R5-1, R5-2, R6-2 to R6-4, R7-2, R7-3, R7-5 and R8-2, which replaces the whole command-line extraction, the command-word and trigger scan, `SAFE_ABS` and the fence handling of the v10 design by a full ORDERED pin: within each scope (the document, with its marker lines, and each marker block) the sequence of non-blank logical lines of `docs/DEPLOY.md` (backslash continuations joined, runs of ASCII spaces collapsed outside quotes and leading and trailing ASCII spaces stripped, a run of spaces or a backslash inside quotes and a continuation with an open quote refused, never `str.split()`; NFKC-stable) equals the allowlist sequence exactly, same lines, same order, same multiplicity; only ASCII space and LF are allowed as whitespace and every other whitespace, control or format character (U+1680, U+00A0, tab, CR, BOM and the rest) fails in the document and in the allowlist files; the stale check is that sequence equality; the allowlist file format is `+ entry` lines under `[doc]` and `[doc#block]` headers, the allowlist is linted for risky shapes, the live-overwrite structure and (defence in depth) the exact hard-coded site-touching lines per document (`FILE_OPS[document]`) with a short reviewed exceptions file, per document (`tests/deploy/fixtures/deploy_lint_exceptions.txt`), plus the section 3 order sw.js, manifest, index.html (R2-6). With the full pin, every line WMSE-25 adds to `docs/DEPLOY.md` (the 4.1 JSON sample, the Play Console steps) needs its allowlist entry in the same commit, and `docs/play-android-app.md` gets its own `[docs/play-android-app.md]` section of `+ entry` lines (empty or full) in the same file format. If WMSE-25 v10 differs from the r9 snapshot, the lead re-syncs this plan before execution and the next review round says so.
- `src/v2/app.js`: WMSE-25 splits `boot()` into `ingest()`, adds `liveCatalogue()` and a "Salva file" button in `backupSheet()`. `loadBodies()` must stay in the part of `boot()` that does not need the catalogue (it reads only `localStorage`); bodies are drawn through `knownBody()` at render time, so a catalogue reload needs nothing more. "Salva file" saves `backupJson()`, which already carries `bodies` (I21).
- `scripts/run-tests.sh`, privacy page, COOKIE-AUDIT: both PRs add lines; keep both.
- WMSE-26 adds no Android file and no bridge call; the RCE buttons are plain anchors that the shell routes like the existing `data-rce` links.

## 9. Execution, judgment and the ladder (README)
- Class `any-other`, risk `normal`; the start is attempt 3: a new `grok-4.7` cloud agent, `reasoning_effort=medium`, `fast=false`, standard context. The lead confirms the model id and params with `GET /v1/models` before each launch. After a red CI: `high`, then `xhigh`, then stop and ask David. No third-party model, no Composer, no best-of-n.
- The executor's prompt is this plan plus the brief, with the instruction to work in the order of section 0: the branch already holds commit (i), the lead's plan and docs commit with the plan files under `docs/plans/`; the executor does NOT commit the plan files again and does not add any other commit (R3-7); it runs the baseline first and commits only the fixture as commit (ii), then the four feature commits, six commits in total; it opens a DRAFT PR, to post the proving artifacts, and never to merge, tag or release.
- Plan review: fresh `grok-4.7` `high`, `fast=false`, never edits, one report per round, findings `R<round>-<n>`, severities critical/high/medium/low, last line `ACCEPT` (read as APPROVED) or `CHANGES REQUESTED`; capped at 10 rounds; the README fix bar by round. QA and code review after a green CI, same judge setting (`xhigh` if the diff touches a security boundary), same cap.
- The lead (not the executor) edits the plan between review rounds.

## 10. Response to plan review round R1 (CHANGES REQUESTED, R1-1 to R1-25)

Legend: FIXED = the plan changed; REBUT = the plan stays, with the reason. Nothing is deferred (only David can defer).

| Id | Sev | Response |
|---|---|---|
| R1-1 | high | FIXED, I1 rewritten. Owned = explicit list only; active is independent and is drawn and counted once in the bodies section ("attivo"). The Result body row and the sheet state follow OWNED and WISHED only, so on the `scelta-go` path the row offers Wishlist and RCE. 2.3.0 kits need no migration and no write (S2, S12). I7, I10, I11 re-derived. No conflict with an answer; note: an active-only body is in the "Possiedo" section yet its sheet says "Aggiungi al corredo" (reported to David as a wording point). |
| R1-2 | high | FIXED, I7: tiles, brand box and the compat line stay in all three states; state (c) is the Rimuovi layout around them. Test 2196 to 2201 keeps `.sub3` and `.cmp`. |
| R1-3 | high | FIXED, I12: `cta-open` assigns `S.detailU` or `S.bodyInfo` before `openSheet()`; U5 requires the sheet to show the item. |
| R1-4 | high | FIXED, I12 and 3.3: own class `sl2-cta` and `ctr` rows; shared declarations split out of rule 125; the hero's `.row` grid stays on `.sl2-result`. U4 checks 320 px. |
| R1-5 | high | FIXED, I4: one `clearActiveBody()` extracted from `body-clear` nulls `kit.bodyId` and the active `kits[].bodyId`; used by all three clears; S13 and U9 reload. |
| R1-6 | high | FIXED, section 0 and 5.3: four commits; the version, cache, CHANGELOG, README and all version tests move together in commit 2; commits 3 and 4 update the tests they break. |
| R1-7 | high | FIXED, Appendix E: the snapshot reads `photos.updated_at`, `cameras`, `cameras_photos`, `camera_specs.updated_at` and the match count as `resolving_power.matched` else `resolving_power.last_match.matched`; the live JSON of 2026-12-15 15:37 is a verbatim fixture. Synced with WMSE-25 (section 8). |
| R1-8 | high | FIXED, 3.8 and Appendix A: no raw updater lines (recovery by `systemctl start`), and the guard flags `--force`, `--once` and the updater script names; mutations in Appendix D. |
| R1-9 | med | FIXED, I2: active first, list minus the active id; S12. |
| R1-10 | med | FIXED, I4 and I7: `removeBody` never touches the wish list; the wish plus active case is defined (sheet state (b), the wish entry survives Elimina) and tested (U9). |
| R1-11 | med | FIXED, 2.1: hostile input returns `emptyBodies()`; parse order clean, dedupe, wish minus owned, cap 40; S5. |
| R1-12 | med | FIXED, I13: the wish mini line uses the wish total; the owned view's lens line stays lens-only on purpose; U7. |
| R1-13 | med | FIXED, I8: `goTab()` pushes history; U10. |
| R1-14 | med | FIXED, I10: dock-own reuses "dock-own" copy; the sheet add uses a new "add-body" copy; dock-wish and body-wish mirror the lens branches. |
| R1-15 | med | FIXED, Appendix A section 3: the fence restores `sw.js` generically from `sw.v<prev>.js` first and `index.html` last; the section 4.4 citation stays; a test checks the fence. |
| R1-16 | med | FIXED for what can be fixed: the allowlist is scoped per marker block (first-install lines valid only inside their block, guard fails them elsewhere). REBUT for the rest: on a real first install the block must be able to create the starter files; "missing live file replaced by an older repo file" is that function, now documented in 3.8 and printed in the PR. |
| R1-17 | med | FIXED, 5.3 commit 3: the two `.add.in` tests move to the "attivo" pill. |
| R1-18 | med | FIXED, U5, U9 (reload), U7 (active plus list), U9 (wish plus active). |
| R1-19 | med | FIXED, 5.3 commit 2: the positive prefix moves to v2-5; the old v2-4 seeds are asserted absent; historical strings stay. |
| R1-20 | med | FIXED, Appendix E and 5.1: fixtures recorded from the live JSON, the skip rule applies only to fields that are null in the real document. |
| R1-21 | low | FIXED, I20: the first 40 are kept, the UI refuses the 41st with a toast; S10, U11. |
| R1-22 | low | FIXED, section 8: the generic 4.1 sentence stays; the Play Console steps and JSON sample are WMSE-25's to add once. |
| R1-23 | low | FIXED, 5.3 commit 4: `sony-a1` and "A1" not in the text are kept. |
| R1-24 | low | FIXED, I7: saved states swap controls, no disabled text-button in the sheet; the Result card uses text with a check. |
| R1-25 | low | FIXED, I21: `bodies` last after `targets` and `streak`. |

## 11. Response to plan review round R2 (CHANGES REQUESTED, R2-1 to R2-14)

Legend as in section 10. All R1 fixes were re-checked by R2 as fixed and are unchanged. Nothing is deferred (only David can defer). Every R2 finding is FIXED; none is rebutted.

| Id | Sev | Response |
|---|---|---|
| R2-1 | critical | FIXED, I21, 2.1, S4, S6: the backup field is the stored document itself, `{"v":1,"owned":[...],"wish":[...]}`; `parseBodies` keeps rejecting anything without `v:1`, so S4 (the page's own backup round-trips byte-equal) and S6 (a `bodies` without `v` or with `v:2` imports as empty lists) are consistent. Superseded by R8-1 (section 17): such a section now leaves the stored lists byte-equal (I18 case c); S4 and S6 stay consistent. |
| R2-2 | high | FIXED, Appendix E: each field has an explicit class and direction. Monotonic stamps (null after a non-null before fails), one OPTIONAL stamp (`resolving_power.updated_at`, compared only when both sides are non-null, because the server sets it to null while it waits for the next match; resolving power stays protected by the monotonic count `resolving_power.match`), counts and lengths (smaller or missing after fails). Repo before and live after passes; live before and repo after fails on several fields, including `photos.updated_at` going from a stamp to null. New fixture tests for both and for the optional stamp in both directions. |
| R2-3 | high | FIXED, I8: the handler sets `S.catalog = "bodies"` (with `S.limit` and `S.genre`, like the `catalog` handler) BEFORE `goTab("esplora")`, and calls `render()` itself when the tab is already Esplora with no sheet and no sub view (the early return at 476). |
| R2-4 | high | FIXED, 5.3 commit 3: test 2196 to 2201 is changed in commit 3; its `"Wishlist" not in` assertion is inverted to `"Wishlist" in`, and `"Aggiungi al corredo"` is required. The active-only body stays state (a) (David's approved rule); it is never treated as owned. |
| R2-5 | high | FIXED, Appendix C and 3.8: continuations are joined before the protected-token check, which runs on the joined command and on the glued text (split tokens); every fence of any language, indented and tab blocks are command lines; absolute paths are found anywhere in a token and only five non-docroot prefixes are safe (no `/var/lib/`, `/opt/`, `/var/cache/`, `/tmp/`); `site/`, `rsync`, `mv`, `scp` need an allowlist entry. The R2 report's example fence fails. |
| R2-6 | medium | FIXED, Appendix A section 3: the fence is sw.js, manifest, index.html (as 4.4) and the prose says so; Appendix D checks the exact three `cp` lines (index.html last) and the 4.4 order. |
| R2-7 | medium | FIXED, sections 0, 4, 6 and brief v4 Acceptance 4: the branch has six commits, the lead's plan and docs commit, the executor's baseline fixture commit and the four feature commits, each green. The human-only lines of the brief are untouched. |
| R2-8 | medium | FIXED, I3, I6, I10, I12, I20, 2.3: the add functions return `"added"`, `"full"` or `"noop"` and check the cap before any change (before the wish removal); on `"full"` every action shows "Lista piena: massimo 40 corpi" and stops (no success page, no navigation). S10 and U11. |
| R2-9 | medium | FIXED, I13 and U7: the Possiedo view with only a wished body is defined (not empty; segment 0/1; "Scegli la fotocamera"; Corpi header with count 0 and "Aggiungi"; foot "Nessun corpo nel corredo."; lens foot "Niente in questa lista."), and U7 asserts each item. |
| R2-10 | medium | FIXED, U10: asserts `[data-catalog="bodies"]`, the Corpi tab `aria-selected="true"` and visible body cards. |
| R2-11 | medium | FIXED, Appendix D: 20 new mutations (split tokens over continuations; `/var/lib`, `/opt`, `/var/cache`, `/tmp` targets in `bash`, `BASH`, `text`, `Shell`, `python`, `zsh`, `~~~` fences, indented and tab blocks, an inline span; `rsync`, `install` and `scp` of `site/`); 18 of them passed the v2 guard. Suite: 83 mutations caught, 16 checks PASS, 0 failures. |
| R2-12 | low | FIXED, 3.3: `height:44px;min-height:44px` on `.sl2-cta .cta.on-card`. |
| R2-13 | low | FIXED, I8: stickiness is the chosen default and stated: `S.catalog` stays for the session, not in history, the same as a manual switch; U10 checks it. |
| R2-14 | low | FIXED, U6: "Simula" from state (a) then `sim-apply` leaves the body active, the lists and the key unchanged, and the sheet in state (a). |

Also recorded in v3: David approved the body success copy "Un corpo in più. Il portafoglio non ha commentato." on 15 Dec 2026 at 18:14 Europe/Rome ("Ok"; I10).

## 12. Response to plan review round R3 (CHANGES REQUESTED, R3-1 to R3-8, R2-12 still open)

Legend as in section 10. The R3 report re-checked R2-1 to R2-14: all fixed except R2-12 (low, still open). Nothing is deferred (only David can defer). Every finding below is FIXED; none is rebutted.

| Id | Sev | Response |
|---|---|---|
| R3-1 | high | FIXED, 5.2 and 3.2: `cta-wish` at the cap moves from U11 (commit 3) to the new U13 (commit 4). A full audit found more commit 2 tests that needed commit 3 controls (S4's adding, S7's body action and drawing, S10's adds at the cap, S12's rows, S13's `body-delete` and `body-remove`); they now seed `localStorage` or moved to U7, U9, U11. The add, remove and derived helpers arrive in commit 3 with their callers. A "commit placement audit" paragraph lists the controls each commit's tests may use. |
| R3-2 | high | FIXED, I3 and 2.3: `addOwnedBody` calls `save()` after `applyBody()` (with `saveBodies()`), and every list change that sets `kit.example = false` also calls `save()`. All `applyBody()` callers were audited: the four existing ones (3383, 3462, 3610, 3672) already save; the only new one now does. U8 reloads after `body-add`, `dock-own` and `bought-body` of the first body and asserts the active body persisted. |
| R2-12 | low | FIXED, 3.3 and U4: selector `#sl2 .sl2-cta .cta.on-card` (1,3,0) beats `#sl2 .cta` (1,1,0) and `#sl2 .cta.on-card` (1,2,0); `height:44px;min-height:44px`; U4 asserts the used height 44 in light and dark at 390 and 320. |
| R3-3 | high | FIXED by redesign, Appendix C v4 and 3.8: the guard parses no Markdown. Every trigger line anywhere (fence with any info string, tilde or nested fence, `<pre>`, any list indent, tab, quote, table, HTML comment) needs an exact allowlist entry. Mutations for every R3-3 example. |
| R3-4 | high | FIXED by redesign: continuations are joined everywhere and a joined line is always an allowlist entry, so `rsyn\`+`c` and `sit\`+`e/` fail whatever they spell. Mutations for both examples and for a split command word with no other token. |
| R3-5 | medium | FIXED: `SAFE_ABS` is removed; any absolute path is a trigger; the legitimate nginx, systemd, `useradd` and `/dev/null` lines are exact entries, so `/dev/nullify`, `/usr/bin/web/`, `cd /usr/bin/...` and a `cp` onto the vhost fail. Mutations for each. |
| R3-6 | medium | FIXED, Appendix D: 35 new R3 mutations (all R3-3, R3-4, R3-5 examples plus 22 of the lead's own adversarial forms); 24 of the 35 pass the v3 guard. Suite: 118 mutations caught, 16 checks PASS, 0 failures; the old docs/DEPLOY.md of main fails (44 violations); the new one passes. |
| R3-7 | low | FIXED, section 9: the executor does not commit the plan files (commit (i) is the lead's) and adds no other commit; six commits in total. |
| R3-8 | low | FIXED, I13 and U7: the existing empty coverage card stays (chosen default: existing behaviour, not misleading because it speaks of lenses only); its place (after the Corpi section, before the lens block) is fixed and U7 asserts it. |

## 13. Response to plan review round R4 (CHANGES REQUESTED, R4-1 to R4-6)

Legend as in section 10. The R4 report re-checked R3-1 to R3-8 and R2-12 as fixed. Nothing is deferred (only David can defer). Every finding below is FIXED; none is rebutted.

| Id | Sev | Response |
|---|---|---|
| R4-1 | high | FIXED by changing the strategy, Appendix C v5 and 3.8: the guard is a full pin with no detector. Every non-blank logical line of `docs/DEPLOY.md` must be an exact allowlist entry in its scope (continuations joined and then pinned, NFKC-stable, no control or format characters); the stale check ties the document and the allowlist together. All the R4-1 examples (`x->/etc/...`, `printf x->`, `cat repo-vhost->`, `1<>`, `sort -o //etc/...`) are mutations and fail for not being on the allowlist. The allowlist file is linted too (glued redirections, `<>`, `//`, and the structural live-overwrite rules), so a reviewer cannot allowlist those shapes by accident; the judgement on what an allowlisted command does stays with human and code review, as 3.8 and R-h now say. |
| R4-2 | medium | FIXED by the same change: `find -delete`, `. ./x.sh`, `python2 -c`, `sort -o` and every other construct are rejected because no detector decides anything; the lint also names `-delete`, `-exec`, `sort -o`, `python[0-9.]*`, `.` and `source` sourcing, `find`, `xargs`, `eval`, `exec`, `sh -c`. The command-word list is deleted. 3.8 no longer claims that the words left out cannot write. |
| R4-3 | medium | FIXED, I13 and U7: the Wishlist foot "Niente in questa lista." (1702) is shown only when the combined wish count (lenses plus bodies) is 0; with only a wished body the view is the mini line, the body card and no foot. U7 asserts that the foot is absent then and present when nothing is wished. |
| R4-4 | medium | FIXED, 2.3 and S8, new U14: `saveBodies()` does NOT depend on `holdStores` (a decision): it writes the separate key directly and never calls `save()`. S8 checks that its source has no `holdStores`; U14 (commit 3) opens an unreadable kit, adds a body, and asserts that the bodies key is written, the held `sensorlens.v2` string is byte-equal and `sensorlens.v2.unreadable` is unchanged, also after a reload. |
| R4-5 | low | FIXED, 3.3 and U4: the CTA rule sets `width:calc(50% - 4px)` in a wrapping flex row (side by side above 340 px), `width:100%` under 340 px and for a lone control, and `#sl2 .sl2-cta a.cta{text-decoration:none}`. U4 asserts the shared row at 390, the stacked layout at 320 and the computed underline. |
| R4-6 | low | FIXED, 3.7 and 5.2: the `scripts/run-tests.sh` lines are listed per commit; commit 2 adds only the storage test, `test_v2_bodies_ui.py` is created and wired in commit 3 and extended in commit 4. |

## 14. Response to plan review round R5 (CHANGES REQUESTED, R5-1 to R5-4)

Legend as in section 10. The R5 report re-checked R4-1 to R4-6 as fixed. Nothing is deferred (only David can defer). Every finding below is FIXED; none is rebutted.

| Id | Sev | Response |
|---|---|---|
| R5-1 | high | FIXED, Appendix C v6 and 3.8: the guard accepts only printable characters, ASCII space and LF in `docs/DEPLOY.md`, in the allowlist and in the exceptions file; every other whitespace character (`c.isspace()`, every `Zs`, `Zl`, `Zp`, so U+1680), control character and format character fails. Lines are compared after collapsing runs of ASCII spaces and stripping ASCII spaces at the end, never with `str.split()`, so an empty-looking U+1680 line is not blank and a U+1680 between two words is not a space. Appendix D adds mutations (a line of only U+1680, one inside a fence, U+1680 between two words, U+1680 replacing a space in an allowlisted command, in a canonical command and in a first-install command, U+1680 appended and prepended to a line) and a sweep over all code points: the 252 whitespace, control and format characters other than space and LF are all bad, and for each a line of only that character and that character replacing a space in an allowlisted command both fail. The v5 guard accepted these forms; v6 rejects every one. |
| R5-2 | medium | FIXED, Appendix C v6, B and D, 3.8: the pin is ordered and counted: per scope the sequence of non-blank logical lines of the document equals the allowlist sequence exactly (the allowlist now lists duplicates; 245 + 6 + 5 = 256 entries; marker lines are in the document sequence so blocks cannot move). `lint_allowlist()` no longer sorts the restore lines: the document scope must hold exactly sw.js, manifest, index.html for `<prev>` and then the same for `0.17.0`, in that order. The order check in Appendix D covers ALL fences of sections 3 and 4.4 (exactly one fence each, restore lines exactly in order). Mutations: duplicated allowlisted line, duplicated fence line, swapped lines in section 3 and in 4.4, a second section 3 fence with index before sw, a second copy of the 4.4 fence, a second 4.4 fence with index before sw, a restore line repeated, a deleted line, swapped prose lines, swapped marker blocks, a moved heading, and allowlist-side swap, repeat and delete. Wording of 3.8: blank lines, leading and trailing ASCII spaces and runs of ASCII spaces outside quotes are the only free edits; every other edit is an allowlist diff. |
| R5-3 | low | FIXED (wording, 2.3 and U14): the hold banner (`app.js` 353) describes the kit only and is left unchanged on purpose; the bodies lists are saved to their own key during the hold; U14 asserts the kit string and the key, not the banner. |
| R5-4 | low | FIXED, 3.3 and U4: the CTA controls get `font-size:14px;padding:0 10px;gap:6px;white-space:nowrap` under `#sl2 .sl2-cta .cta.on-card` so "Cerca su RCE" fits half the row at 390; U4 asserts `scrollWidth <= clientWidth`, one line and inside the card at 390 and 320 in light and dark. |

## 15. Response to plan review round R6 (CHANGES REQUESTED, R6-1 to R6-6)

Legend as in section 10. The R6 report re-checked R5-1 to R5-4 as fixed. Nothing is deferred (only David can defer). Every finding below is FIXED; none is rebutted.

| Id | Sev | Response |
|---|---|---|
| R6-1 | high | FIXED, I18, 2.3 and 3.2, new S14: `loadExample()` no longer touches the body lists or the key in any state (the empty card, where the button lives, holds at most ids that `knownBody` rejects, which answer 10 keeps on disk); `resetKit(confirmed)` leaves the lists alone when the hold was on and `confirmed` was not passed (the "Azzera" button with a safe copy), and removes them after `hold-yes`; the import rule was restated exactly in R7-1. Chosen instead of hiding the button or releasing the hold in `loadExample`: the example flow of 2.3.0 keeps the hold and has no confirmation, so it must not do what only a confirmed replace does, and this way `resetKit` and `applyImport` keep their meaning. Every caller of `saveBodies()` and of the key removal is audited in 3.2. S14 seeds an unreadable kit plus unknown ids in the key and covers the example tap and reload, the same tap on a readable kit, "Azzera" with a safe copy, `hold-yes` (key removed) and the two imports. |
| R6-2 | medium | FIXED, Appendix C v7 and 3.8, tests in D: the old `sudo cp -p <DOCROOT>` prefix rule and the `RESTORE`, `BACKUP` and `ROLLBACK_ORDER` regexes are gone. Any entry of any document that runs `cp`, `install`, `mv`, `rsync`, `tee`, `dd`, `ln`, `rm`, `sed`, `truncate`, `touch`, `chown`, `chmod`, `mkdir`, `tar`, `curl`, `wget`, `unzip` or `patch` and names `<DOCROOT>` or `<BACKUP_DIR>` must be an exact string of the 16-line constant `FILE_OPS` (or a canonical block line hard-coded in the test), and the exceptions file cannot waive it; the `FILE_OPS` lines must occur in the document scope exactly in the hard-coded order, so a restore with another extension, an extra restore, a repeated or moved line fails. `order_ok` compares every `sudo cp` line naming `<DOCROOT>` in sections 3 and 4.4 as a full exact line and counts every fence opener of any kind (backticks or tildes, any info string). 18 R6 cases and forms, 15 lint cases among them; the v6 lint accepted 14 of the 18 forms when the allowlist was regenerated. |
| R6-3 | low | FIXED, 3.8 and the guard docstring: `norm` is kept (collapse runs, strip both ends) and the wording now says so. It is safe because bash reads a run of unquoted spaces like one space and ignores leading spaces; the one case where a run matters, inside quotes, is closed by a new check (`SPACE-RUN-INSIDE-QUOTES`: two or more spaces inside single or double quotes fail in the document), and the quoted strings of allowlisted lines are reviewed in the allowlist diff. The free edits are blank lines, leading and trailing ASCII spaces and runs of spaces outside quotes. The existing control (`sudo   chown  -R` passes) stays and a leading-space control and two quote mutations were added. |
| R6-4 | medium | FIXED, Appendix C v7, 3.8, section 8, tests in D: the allowlist file has `[path]` and `[path#block]` sections for several documents. `load_allow(path, doc)` reads only that document's sections and ignores the others (no `?` scopes any more); `lint_headers()` requires every header to name a document of the known `DOCS` list (today `docs/DEPLOY.md`) that exists as a file, a known block of that document, no repeated header, and every line to be a header, a comment, a blank line or a `+ entry`; `lint_file()` runs the whole lint, and the shape and file-operation rules also run on the entries of every other known document. Section 8 now tells WMSE-25 to add its document to `DOCS`, its section to the file, its check call to the test and any `<DOCROOT>` file-operation line to `FILE_OPS` in its own commit. Tests: a document reads only its own sections, a second document passes and fails on change, 12 wrong headers or lines are rejected, a removed file is rejected, and the other-document entries are linted. |
| R6-5 | medium | FIXED, S14 and Appendix D: S14 taps the example button in the hold (see R6-1); Appendix D gains 18 R6-2 and R6-3 lint cases, 5 rewritten-document forms with changed extensions, `-L` between `-p` and the path and a space run inside quotes, and 13 appended forms. Every one fails by the pin, and with the allowlist regenerated by the lint. |
| R6-6 | low | FIXED, 3.3 and U4: `#sl2 .sl2-cta .cta.on-card svg.i{width:18px;height:18px}`, as the sticky buy link does (906); U4 asserts the computed icon size and the overflow. |

## 16. Response to plan review round R7 (CHANGES REQUESTED, R7-1 to R7-7)

Legend as in section 10. The R7 report re-checked R6-1 to R6-6 as fixed except for the points that became R7-1, R7-2 and R7-5. Nothing is deferred (only David can defer). R7-2 is FIXED for the spellings it named and REBUTTED, with reasons, for the part that asks for completeness.

| Id | Sev | Response |
|---|---|---|
| R7-1 | high | FIXED, I18, 2.3 and 3.2: rewritten against `app.js` 3710 to 3713, 3715 to 3718 and 3901 to 3926. Four ways to reach the lists, each stated once: `loadExample` (never touches them); the `reset` handler (asks on an unsafe-copy hold at 3716, otherwise calls `resetKit()` with no argument at 3717); `hold-yes` with its two kept branches (`applyImport(pendingImport)` when `S.holdAsk === "import"`, otherwise `resetKit(true)`); the file handler (asks on an unsafe-copy hold, otherwise calls `applyImport(parsed)` at once at 3926, which covers a normal import and a hold with a safe copy). `resetKit(confirmed)` keeps the lists when `holdStores` was true on entry and `confirmed` was not passed. `applyImport(parsed)` takes no confirmed argument and has one rule, the same in every state: a file with a bodies section (an empty one too) replaces the lists, a file without one (a 2.3.0 backup, or a `bodies` value that does not parse) leaves them. This differs from v7, where a 2.3.0 backup emptied the lists outside the hold: the file rule is the one rule that needs no state, and a backup that says nothing about lists should not delete them. Completed by R8-1 (section 17): a `bodies` value that is present but not a valid v1 section is judged by `L.isValidBodiesSection`, not by `parseBodies`, and also leaves the lists. |
| R7-2 | medium | Part 1 REBUTTED, part 2 FIXED. Rebuttal (3.8 and R-h): no lint can recognise every shell write, a command can be spelled, quoted, indirected or composed in more ways than any list, so the guard does not claim to. Its security property is the ordered full pin plus the mandatory human and code review of every allowlist diff: no line enters, leaves, moves or repeats without an allowlist edit, and a reviewer approves that edit. A finding of the form "another spelling of a write is not recognised" is not a defect; a bypass worth a finding must get a line into `docs/DEPLOY.md` without an allowlist diff, or must hide from a reviewer reading that diff. Fixed anyway, as defence in depth: the ten spellings of the report are rejected. Placeholders are matched in any case; an entry that mentions `<DOCROOT>`, `<BACKUP_DIR>`, `obiettivi`, `/srv/` or `/var/www` and also has a redirection (any spacing), `cd `, a variable or `$`, a path-qualified binary, a backslash, or a file-operation word after stripping backslashes and quotes must be an exact `FILE_OPS` or canonical line (17 lines now: the read-only `curl` of the `obiettivi/` URL is on the list). `order_ok` now scans the whole document. 13 regenerated-allowlist mutations and 12 lint cases; the v7 lint accepted 12 of the 13. |
| R7-3 | medium | FIXED, Appendix C v8, section 8, tests: `FILE_OPS` is a dict, one ordered list per document, and `load_exceptions` returns one set per document, each of which must be an entry of the same document; a document without a key has no site-touching line, an exception header for a document that is not in `DOCS` fails. Section 8 tells WMSE-25 to add its own key and its own exceptions header and to leave the `docs/DEPLOY.md` list alone. Tests: a second document's list passes and is exact, ordered and counted (5 failure cases), per-document exceptions (4 failure cases), `load_exceptions` shape. |
| R7-4 | medium | FIXED, S14 and Appendix D: S14 is split into (a) to (e4): the example tap, the same on a readable kit, the example banner's "Azzera" after the example tap, an unsafe copy (prompt only; `hold-yes` removes), a safe-copy import with and without a bodies section, an unsafe-copy import with `hold-yes`, and a no-hold 2.3.0 import. U14 adds `dock-own`. Appendix D adds the ten R7-2 examples (and three more) as regenerated-allowlist mutations. |
| R7-5 | low | FIXED, Appendix C v8 and 3.8: each physical line is scanned like bash reads quotes; a backslash inside double quotes, or inside single quotes when it is not followed by a letter (the `\n` of `curl -w` is legal), and a continuation whose physical line ends with an open quote are refused, in the document, whatever the allowlist says. The one quoted continuation of Appendix A (the `sh -c` DDNS line) is now one physical line; its logical line and allowlist entry are unchanged. 5 mutations and 15 scanner cases. Deviation from "any backslash inside quotes": the legal `\n` of the five `curl -w '%{http_code}\n'` lines of the guide is a literal in bash and cannot be joined or escaped, so refusing it would only force a rewrite of working commands. |
| R7-6 | low | FIXED: the header comment of Appendix B says `deploy_guard.py v8`, the module version. |
| R7-7 | low | FIXED, I3 and U14: I3 says that in the hold the activation lasts for the session only, `save()` returns (418 to 420) and `sensorlens.v2` is not written; U14 covers `body-add`, `bought-body` and `dock-own`. |

## 17. Response to plan review round R8 (CHANGES REQUESTED, R8-1 to R8-5)

Legend as in section 10. The R8 report re-checked R7-1 to R7-7 and found R7-1's import rule and R7-5's continuation scan incomplete; they became R8-1 and R8-2. This is round 9 of 10 and only round 10 remains, so every point is closed here and none is left for later. Nothing is deferred (only David can defer). The R7-2 rebuttal (R-h, 3.8) stands unchanged.

| Id | Sev | Response |
|---|---|---|
| R8-1 | high | FIXED, one rule everywhere: I18 states it once and I21, 2.1, 2.2, 2.4, S6, S14 and the notes in sections 11 (R2-1) and 16 (R7-1) refer to it. (a) A `bodies` field that is a valid v1 section, empty lists included, replaces both lists; (b) no `bodies` field (a 2.3.0 backup) leaves the stored lists byte-equal; (c) a `bodies` field that is present but invalid (wrong or missing `v`, not an object, a blocked key, a wrong shape, an element that fails `cleanBodyId`) leaves them byte-equal too and never wipes anything. A new validator `L.isValidBodiesSection(raw)` (2.2) returns a boolean and decides; `L.parseBodies` keeps its never-throw, fresh-object contract for storage reads and only normalises a section the validator accepted. 2.4 no longer says that a 2.3.0 backup empties the lists. Behaviour visible to David, written in I18: the lead told him on 15 Dec at 22:15 (Europe/Rome) that a 2.3.0 backup leaves the lists; v9 keeps that and adds that a damaged section leaves them too. Tests: S6 (outside the hold) and S14 (f) (inside the hold, safe and unsafe copy) seed a non-empty `sensorlens.v2.bodies` before each import of (i) `{"v":2,...}`, (ii) a section without `v`, (iii) a non-object section (plus an own `__proto__` key and a bad element), (iv) a valid empty v1 section, (v) no section, and assert byte-equal for (i), (ii), (iii) and (v) and replacement (key removed) for (iv). |
| R8-2 | high, security | FIXED, Appendix C v9 (`line_scan`, `logical_lines`, `check`), Appendix B regenerated, 3.8 rule (2), Appendix D. Continuation now follows bash exactly: a line continues only when its last character before LF is an unquoted backslash outside a comment, and the backslash is kept in the joined logical line, so the layout of every continuation is pinned. Refused outright, whatever the allowlist says: a backslash followed by trailing spaces, a comment ending in a backslash (so no continuation out of a comment), any other unquoted backslash not at the end of the line, and a line following a continuation with an open quote. Decision on the inner backslash: refused, because none of the 340 lines of Appendix A needs it, so it costs nothing and removes every escape trick (3.8 gives the reason). Trailing spaces after a continuation backslash are no longer a free edit (3.8). The allowlist was regenerated: 6 distinct entries changed, 7 occurrences (the joined lines now show the backslash; the counts stay 245, 6 and 5); the matching `FILE_OPS` line and three exceptions were updated. Appendix A is unchanged. The reviewer's three attacks are mutations: the v8 guard accepted attacks 1 and 2 with its real allowlist and all three with a regenerated allowlist and its lint (attack 3 as the comment-looking entry `# keep this echo x > /etc/nginx/sites-available/sensorlens`); v9 rejects all three with any allowlist (`BACKSLASH-BEFORE-TRAILING-SPACE` for 1 and 2, `COMMENT-ENDS-IN-BACKSLASH` for 3). Bash proof, run by the lead on a box with stub functions for `sudo`, `nginx` (failing `-t`), `systemctl` and `install`: the original nginx line does not reload when `nginx -t` fails, the split line reloads anyway; the install block with two spaces after the backslash calls `install` with 5 arguments instead of 8 and then runs `tools/updater/conta-foto.py` as a command; a line after `# keep this \` is executed and writes its file. |
| R8-3 | medium | FIXED, Appendix D and S6, S14: must-fail controls for the free edits: spaces after each of the 10 continuation backslashes of the guide (all fail with the real and with a regenerated allowlist), the nginx line split by a real `&&` continuation, a continuation removed and one re-wrapped at another word (all fail against the real allowlist, because the kept backslash pins the layout), and an escaped final backslash; plus the S6 and S14 seeding of R8-1. |
| R8-4 | low | FIXED, 3.8 now says Appendix C, v9 (and the module paragraph says the v9 design). |
| R8-5 | low | FIXED, S14 (d): before the stub is installed every `sensorlens.v2.unreadable` key is removed, because `keepUnreadable` returns at 320 to 321 before `storageSet` when a stored copy already equals the held string and `copyFailed` then stays false; the test asserts the prompt appears before any step. |

Counts of this round (the lead ran Appendices A to D together on a box): 54 checks PASS, 0 failures; 218 mutations (180 appended or inserted, 28 rewritten-document forms, 10 trailing-space forms); 70 lint cases; 12 `line_scan` cases; of the 17 R8 forms the v8 guard accepted 15 with its real allowlist and 16 with a regenerated and linted allowlist, and v9 rejects all 17.

## 18. Plan review log
Round 1: CHANGES REQUESTED (section 10 is the response). Round 2: CHANGES REQUESTED (section 11). Round 3: CHANGES REQUESTED (section 12). Round 4: CHANGES REQUESTED (section 13). Round 5: CHANGES REQUESTED (section 14). Round 6: CHANGES REQUESTED (section 15). Round 7: CHANGES REQUESTED (section 16). Round 8: CHANGES REQUESTED (section 17). Round 9: ACCEPT (fresh grok-4.7 high, report /workspace/wmse-notes/planreview-wmse26-r9-report.md, prompt /workspace/planreview-wmse26-r9.txt; no blocking finding). One low note, R9-1: section 3.8 still said 49 checks and 65 violations where Appendix D says 54 checks and 67 violations. FIXED in 3.8 as a wording change only (no code, no allowlist, no appendix and no test changed), so no new review round is needed; the plan stays v9. Plan review is closed; the next step is execution.

## Appendix A. docs/DEPLOY.md (replaces the file of main; commit 1)

The complete new text, in a five-backtick fence so that this plan can hold its own three-backtick fences. Before replacing it, save the old file as tests/deploy/fixtures/DEPLOY.main-ddb62d3.md. It is the WMSE-25 r9 file with: section 4.1 generic, the section 3 fence restoring sw.js first, then the manifest, and index.html last (the order of section 4.4, R2-6), the section 3 and 4.4 citations, the bodies rollback sentence, and (v4, plan 3.8) eleven lines reworded in v4 (unchanged in v5 to v9 except that, in v8, the one quoted continuation of the DDNS sh -c line is joined into one physical line; v9 changes no line of it, only the way the guard joins its 10 continuation lines, so the joined allowlist entries now show the backslash).

`````markdown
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
repository, and it keeps the old file when it fails. The lens service refreshes `lenses.json` only when the
file is older than 36 hours by modification time and the server is not in its 15 minute error backoff; for a
file that looks fresh it does nothing and exits 0, and during the backoff it exits 1 without scraping. There is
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
them at once, use the two service lines of section 2.1. The page migrates the removed format id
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

The service worker cache for 2.4.0 is `sensorlens-v2-5`. Older releases used `sensorlens-v2-4` (2.3.0), `sensorlens-v2-3` (2.2.0) and `sensorlens-v2-1` (2.0.0); activation deletes older `sensorlens-*` caches.
No unit, updater, or `daemon-reload` change is required for 2.4.0.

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
`````

## Appendix B. tests/deploy/fixtures/deploy_allowed_lines.txt (the allowlist: one section per document ([path] and [path#block]); for docs/DEPLOY.md the ORDERED sequence of every non-blank logical line, per scope, duplicates kept; entries are lines starting with ; its diff is the review point of any future line of the docs)

`````text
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
+ repository, and it keeps the old file when it fails. The lens service refreshes `lenses.json` only when the
+ file is older than 36 hours by modification time and the server is not in its 15 minute error backoff; for a
+ file that looks fresh it does nothing and exits 0, and during the backoff it exits 1 without scraping. There is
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
+ them at once, use the two service lines of section 2.1. The page migrates the removed format id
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
+ The service worker cache for 2.4.0 is `sensorlens-v2-5`. Older releases used `sensorlens-v2-4` (2.3.0), `sensorlens-v2-3` (2.2.0) and `sensorlens-v2-1` (2.0.0); activation deletes older `sensorlens-*` caches.
+ No unit, updater, or `daemon-reload` change is required for 2.4.0.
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
`````

## Appendix B2. tests/deploy/fixtures/deploy_lint_exceptions.txt (reviewed exceptions of the allowlist lint; each must also be an allowlist entry; at most 12)

`````text
# Reviewed exceptions of the allowlist lint (deploy_guard.py v9 lint_file). Each entry must also be an allowlist entry.
# Judgement on what each line does stays with human and code review; keep this list short.
[docs/DEPLOY.md]
# prose about a repository file
+ 2.0.0 adds the phone interface on the same page, `site/.well-known/assetlinks.json` (a template until you
# prose that explains the first-setup option; it is not a command
+ ONLY, never on an update. `--ignore-existing` means: a file that already exists is never replaced, and a file
# a Python 3 script of the repository, run as given (scripts/ of this repository)
+ python3 scripts/check-live-catalogue.py compare before.json after.json
# a Python 3 script of the repository, run as given (scripts/ of this repository)
+ python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > after.json
# a Python 3 script of the repository, run as given (scripts/ of this repository)
+ python3 scripts/check-live-catalogue.py snapshot https://<SERVER_NAME> > before.json
# a Python 3 script of the repository, run as given (scripts/ of this repository)
+ python3 scripts/set-site-url.py https://<SERVER_NAME>/ # your public URL (see README)
# discards tee output; the target is the vhost or a unit file written by the reviewed tee line
+ sed -e 's#<SERVER_NAME>#sensorlens.example.org#g' -e 's#<UPSTREAM_HOST>#127.0.0.1#g' -e 's#<PORT>#8099#g' \ deploy/nginx/sensorlens | sudo tee /etc/nginx/sites-available/sensorlens >/dev/null
# discards tee output; the target is the vhost or a unit file written by the reviewed tee line
+ sed -e 's#<SERVICE_USER>#sensorlens#g' -e 's#<INSTALL_DIR>#/opt/sensorlens#g' \ -e 's#<DOCROOT>#/srv/sensorlens#g' -e 's#<CACHE_DIR>#/var/cache/sensorlens#g' \ -e 's#<BIND_ADDR>#127.0.0.1#g' -e 's#<PORT>#8099#g' "$f" \ | sudo tee /etc/systemd/system/$(basename "$f") >/dev/null
# creates the DDNS folders of the service user, as the service user
+ sudo -u <SERVICE_USER> -H sh -c 'mkdir -p ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns && chmod 700 ~/.config/sensorlens-ddns ~/.cache/sensorlens-ddns'
# first setup only: installs the updater files; no updater is started
+ sudo install -m 644 tools/updater/sensorlens_web_server.py tools/updater/sensorlens_update.py \ tools/updater/conta-foto.py tools/updater/sensorlens_cameras_update.py \ tools/updater/camera-specs.json <INSTALL_DIR>/
`````

## Appendix C. tests/deploy/deploy_guard.py (v9: full ordered pin, strict whitespace and quotes, bash-exact continuation that keeps its backslash, refusal of a backslash before trailing spaces, at the end of a comment or inside a line, allowlist lint, hard-coded site-touching lines per document, multi-document allowlist and exceptions; R4-1, R4-2, R5-1, R5-2, R6-2 to R6-4, R7-2, R7-3, R7-5, R8-2)

`````python
#!/usr/bin/env python3
"""Deploy documentation guard, v9 (WMSE-26; WMSE-25 should adopt it, plan section 8). FULL ORDERED PIN. Stdlib only.

Security property: no line can enter, leave, move or repeat in docs/DEPLOY.md without an explicit allowlist edit, and
the allowlist file (tests/deploy/fixtures/deploy_allowed_lines.txt) is reviewed in the same diff. The guard does not
judge what a line does: that judgement stays with the human and code review of the allowlist diff. It has no list of
command words, no trigger regexes, no path rules and no Markdown parser.

1. Characters. The document and the allowlist files may contain only printable characters, ASCII space (U+0020) and
   LF. Every other whitespace character (c.isspace(), any Zs, Zl, Zp), every control character (Cc, so CR and tab) and
   every format character (Cf) fails, wherever it is. Every line must also be NFKC-stable.
2. Lines. A line is compared after collapsing runs of ASCII spaces to one and stripping leading and trailing ASCII spaces
   (never str.split()). A line left empty is blank. Continuations follow bash exactly (R8-2): a physical line continues
   only when its very last character is an unquoted, unescaped backslash outside a comment (line_scan). The pieces are
   joined with one space and the backslash is KEPT, so the logical line shows every join as a backslash between two spaces, and the layout of a
   continuation is pinned too (re-wrapping, adding or removing a continuation is an allowlist diff). Refused outright,
   whatever the allowlist says: a backslash followed only by spaces (BACKSLASH-BEFORE-TRAILING-SPACE; bash ends the
   command there), any other unquoted backslash that is not the last character of the line (BACKSLASH-NOT-AT-END-OF-LINE;
   no line of the guide needs one), a comment (an unquoted # at the start of a word) whose text ends in a backslash
   (COMMENT-ENDS-IN-BACKSLASH; bash does not continue a comment), and a continuation right after a physical line that
   ends with a quote still open (CONTINUATION-AFTER-OPEN-QUOTE). Runs of unquoted spaces mean the same to bash, so
   this is safe, with exceptions that the guard closes itself, scanning each physical line like bash does: a run of two or
   more ASCII spaces inside quotes (SPACE-RUN-INSIDE-QUOTES), a backslash inside double quotes or inside single quotes when
   not followed by a letter (BACKSLASH-INSIDE-QUOTES) and a continuation whose physical line ends with a quote still open
   (CONTINUATION-WITH-OPEN-QUOTE) are refused, because inside quotes a run is part of the argument and a join would change it.
   A quote that never closes counts to the end of the line. Leading spaces and runs outside quotes are free.
3. Ordered pin. Within each scope, the sequence of non-blank logical lines of the document must equal the sequence of
   the allowlist for that scope exactly: same lines, same order, same multiplicity. The marker lines are part of the
   sequence of the document scope, so a block cannot move. Scopes: the document (outside the two marker blocks) and the
   two blocks (between their markers). So blank lines, leading and trailing ASCII spaces (never after a backslash) and
   runs of spaces outside quotes are the only free edits.
4. The lines between the two marker pairs must equal the canonical lines (hard-coded in the test).
5. lint_file(): the allowlist file itself is linted. This is defence in depth, not a completeness claim: no lint recognises
   every shell write, and the security property is the ordered pin plus mandatory human and code review of every allowlist
   diff. The lint rejects the risky shapes the reviews found and the structural live-overwrite rules, and it demands an
   exact hard-coded line for every entry that mentions the site (<DOCROOT> or <BACKUP_DIR> in any case, obiettivi, /srv/,
   /var/www) and also has a redirection, cd, a variable, a path-qualified binary, a backslash or a file-operation word
   (cp, install, mv, rsync, tee, dd, ln, rm, sed, truncate, touch, chown, chmod, mkdir, tar, curl, wget, unzip, patch, after
   stripping backslashes and quotes): the entry must be one of FILE_OPS[document] (or a canonical block line hard-coded in
   the test), and the FILE_OPS lines must appear in the document scope exactly in that order. Entries that legitimately hit
   a shape rule are listed one by one in the reviewed exceptions file, per document (never a file-operation line), and each
   exception must itself be an entry of the same document.
6. Several documents. The allowlist file has one section per document, [path] and [path#block]. A document's check reads
   only its own sections and ignores the others; lint_headers() checks that every header names a document of the known
   DOCS list that exists, that a block header names a known block of that document, that no header is repeated, and that
   every line is a header, a comment, a blank line or an entry.
"""
import os
import re
import unicodedata

MARK = re.compile(r"^<!-- (deploy-site|deploy-first-install)-(begin|end) -->$")
UPDATER = ["sensorlens_web_server", "sensorlens_update", "sensorlens_cameras_update", "conta-foto"]
PLACEHOLDER = re.compile(r"<[A-Za-z_0-9]+>")
SCOPES = (None, "deploy-site", "deploy-first-install")
DOCS = ["docs/DEPLOY.md"]  # documents that own a section in the allowlist file; WMSE-25 adds docs/play-android-app.md in its commit
BLOCKS = {"docs/DEPLOY.md": ("deploy-site", "deploy-first-install")}


def norm(s):
    """Collapse runs of ASCII spaces, strip ASCII spaces at both ends of the line. Nothing else."""
    return re.sub(" +", " ", s).strip(" ")


def quote_problems(raw):
    """Quote problems of one PHYSICAL line, scanned like bash (single quotes: no escapes; double quotes: backslash escapes).
    Returns a set of codes: "run" (two or more ASCII spaces inside quotes, which norm() would hide), "backslash" (a backslash
    inside double quotes, or inside single quotes when not followed by a letter such as the \n of curl -w, so nothing inside
    quotes is ever escaped or joined by the guard), "open" (a quote still open at the end of the line). A quote that never
    closes counts to the end of the line."""
    out, q, i = set(), "", 0
    while i < len(raw):
        c = raw[i]
        if q:
            if c == q:
                q = ""
            elif c == "\\" and (q == '"' or not raw[i + 1:i + 2].isalpha()):
                out.add("backslash")
                if q == '"':
                    i += 1
            elif c == " " and raw[i + 1:i + 2] == " ":
                out.add("run")
        elif c == "\\":
            i += 1
        elif c in "'\"":
            q = c
        i += 1
    if q:
        out.add("open")
    return out


def is_bad_char(c):
    return c not in " \n" and (c.isspace() or unicodedata.category(c) in ("Zs", "Zl", "Zp", "Cc", "Cf"))


def bad_chars(raw):
    return [c for c in raw if is_bad_char(c)]


def char_problems(text):
    """Problems of a whole file: any whitespace other than ASCII space and LF, control, format, non-NFKC."""
    out = []
    for n, raw in enumerate(text.split("\n"), 1):
        if bad_chars(raw):
            out.append(("CONTROL-FORMAT-OR-NON-ASCII-WHITESPACE", "line %d" % n))
        elif unicodedata.normalize("NFKC", raw) != raw:
            out.append(("NOT-NFKC", "line %d" % n))
    return out


def scopes(lines):
    """(raw, scope, is_marker) per line; a marker line belongs to the document scope."""
    out, cur, prob, seen = [], None, [], {}
    for raw in lines:
        m = MARK.match(norm(raw))
        if m:
            name, kind = m.groups()
            seen[(name, kind)] = seen.get((name, kind), 0) + 1
            if kind == "begin":
                if cur:
                    prob.append("nested-marker:" + name)
                cur = name
            else:
                if cur != name:
                    prob.append("unbalanced-marker:" + name)
                cur = None
            out.append((raw, None, True))
            continue
        out.append((raw, cur, False))
    if cur:
        prob.append("unclosed-marker:" + cur)
    for k, c in seen.items():
        if c != 1:
            prob.append("marker-repeated:%s-%s" % k)
    return out, prob


def line_scan(raw):
    """Bash-like scan of one physical line: (continues, problems). It continues only when the last character is an
    unquoted, unescaped backslash outside a comment."""
    q, i, probs, cont = "", 0, set(), False
    while i < len(raw):
        c = raw[i]
        if q:
            if c == q:
                q = ""
            elif q == '"' and c == "\\":
                i += 1
        elif c == "\\":
            if i == len(raw) - 1:
                cont = True
            elif raw[i + 1:].strip(" ") == "":
                probs.add("space-after-backslash")
            else:
                probs.add("inner-backslash")
            i += 1
        elif c in "'\"":
            q = c
        elif c == "#" and (i == 0 or raw[i - 1] in " ;&|()"):
            if raw.rstrip(" ").endswith("\\"):
                probs.add("comment-backslash")
            break
        i += 1
    return cont, probs


def logical_lines(lines):
    """(scope, joined normalised text, problem) for every non-blank logical line, marker lines included."""
    sc, prob = scopes(lines)
    out, i = [], 0
    while i < len(sc):
        raw, scope, mark = sc[i]
        parts, problem = [raw], ""
        while not mark and line_scan(parts[-1])[0] and i + 1 < len(sc):
            i += 1
            nraw, nscope, nmark = sc[i]
            if nmark or nscope != scope:
                problem = "continuation-across-marker"
                break
            parts.append(nraw)
        joined = " ".join(parts)
        n = norm(joined)
        if n or problem:
            out.append((scope, n, problem))
        i += 1
    return out, prob


def allowlist_problems(text):
    """Problems of an allowlist or exceptions file (same character rule as the document)."""
    return char_problems(text)


def parse_allow(path, prefix="+ "):
    """(sections, problems) of an allowlist or exceptions file: sections maps the header text to its ordered entries."""
    text = open(path, encoding="utf-8", newline="").read()
    p = allowlist_problems(text)
    assert not p, "bad characters in %s: %s" % (path, p[:2])
    sec, a, probs = None, {}, []
    for n, x in enumerate(text.split("\n"), 1):
        if x.startswith("[") and x.endswith("]"):
            sec = x[1:-1]
            if sec in a:
                probs.append(("header repeated", sec))
            a.setdefault(sec, [])
        elif x.startswith(prefix):
            if sec is None:
                probs.append(("entry before any header", "line %d" % n))
            elif not norm(x[len(prefix):]):
                probs.append(("empty entry", "line %d" % n))
            else:
                a[sec].append(norm(x[len(prefix):]))
        elif x.strip(" ") == "" or x.startswith("#"):
            pass
        else:
            probs.append(("unrecognised line", "line %d" % n))
    return a, probs


def load_allow(p, doc):
    """The scopes of ONE document: [doc] is the document scope (None), [doc#block] a block. Other documents are ignored."""
    a, _ = parse_allow(p)
    r = {}
    for k, v in a.items():
        if k == doc:
            r[None] = v
        elif k.startswith(doc + "#"):
            r[k.split("#", 1)[1]] = v
    r.setdefault(None, [])
    return r


def load_exceptions(p):
    """document -> set of its reviewed exceptions (headers [doc] and [doc#block] both count for doc)."""
    a, _ = parse_allow(p)
    r = {}
    for k, v in a.items():
        r.setdefault(k.split("#", 1)[0], set()).update(v)
    return r


def lint_headers(path, root, docs=None):
    """Header and format problems of an allowlist or exceptions file."""
    docs = DOCS if docs is None else docs
    a, probs = parse_allow(path)
    bad = [("LINT:" + r, str(w)) for r, w in probs]
    for h in a:
        doc, hash_, blk = h.partition("#")
        if doc not in docs:
            bad.append(("LINT:header names a document that is not in the known DOCS list", h))
        elif not os.path.isfile(os.path.join(root, doc)):
            bad.append(("LINT:header names a file that does not exist", h))
        elif hash_ and blk not in BLOCKS.get(doc, ()):
            bad.append(("LINT:header names an unknown block", h))
    return bad


def sequences(logical):
    seq = {}
    for scope, n, problem in logical:
        seq.setdefault(scope, []).append(n)
    return seq


def check(path, doc, allow, canon=None):
    text = open(path, encoding="utf-8", newline="").read()
    lines = text.split("\n")
    bad = []
    if doc != "docs/DEPLOY.md" and any(MARK.match(norm(x)) for x in lines):
        bad.append(("MARKER-OUTSIDE-DEPLOY", ""))
    bad += char_problems(text)
    for n, raw in enumerate(lines, 1):
        qp = quote_problems(raw)
        if "run" in qp:
            bad.append(("SPACE-RUN-INSIDE-QUOTES", "line %d" % n))
        if "backslash" in qp:
            bad.append(("BACKSLASH-INSIDE-QUOTES", "line %d" % n))
        if "open" in qp and raw.rstrip(" ").endswith("\\"):
            bad.append(("CONTINUATION-WITH-OPEN-QUOTE", "line %d" % n))
        cont, lp = line_scan(raw)
        if "space-after-backslash" in lp:
            bad.append(("BACKSLASH-BEFORE-TRAILING-SPACE", "line %d" % n))
        if "inner-backslash" in lp:
            bad.append(("BACKSLASH-NOT-AT-END-OF-LINE", "line %d" % n))
        if "comment-backslash" in lp:
            bad.append(("COMMENT-ENDS-IN-BACKSLASH", "line %d" % n))
        if cont and n > 1 and "open" in quote_problems(lines[n - 2]):
            bad.append(("CONTINUATION-AFTER-OPEN-QUOTE", "line %d" % n))
    logical, prob = logical_lines(lines)
    bad += [("MARKER", p) for p in prob]
    for scope, n, problem in logical:
        if problem:
            bad.append((problem.upper(), n[:110]))
    seq = sequences(logical)
    for scope in sorted(set(seq) | set(allow), key=str):
        got, want = seq.get(scope, []), allow.get(scope, [])
        where = (" in " + scope) if scope else ""
        known = set(want)
        extra = [n for n in got if n not in known]
        for n in extra:
            bad.append(("LINE-NOT-ALLOWED" + where, n[:110]))
        if got != want and not extra:
            i = next((k for k in range(min(len(got), len(want))) if got[k] != want[k]), min(len(got), len(want)))
            bad.append(("ORDER-OR-COUNT-MISMATCH" + where, "first difference at line %d of the scope: %s | allowlist: %s" % (
                i + 1, (got[i] if i < len(got) else "<end>")[:60], (want[i] if i < len(want) else "<end>")[:60])))
    if canon:
        for name, exp in canon.items():
            mm = re.search(r"<!-- %s-begin -->\n\s*\x60\x60\x60\w*\n(.*?)\x60\x60\x60\n<!-- %s-end -->" % (name, name), text, re.S)
            if not mm:
                bad.append(("CANON-MISSING", name))
                continue
            if [norm(x) for x in mm.group(1).split("\n") if norm(x)] != exp:
                bad.append(("CANON-DIFFERS", name))
    return bad


def needed(path):
    """The ordered sequences of non-blank logical lines of the document, by scope (builds the allowlist)."""
    lines = open(path, encoding="utf-8", newline="").read().split("\n")
    logical, _ = logical_lines(lines)
    return sequences(logical)


def stale_allowlist(path, allow):
    """Scopes where the allowlist sequence differs from the document sequence (empty list means identical)."""
    need = needed(path)
    return sorted(str(k) for k in set(need) | set(allow) if need.get(k, []) != allow.get(k, []))


# ---------------------------------------------------------------- allowlist content lint
SHAPES = [
    ("glued redirection or <> operator", lambda e: re.search(r"\S[<>]|[<>]\S", re.sub(r"<!--|-->|<<", "", PLACEHOLDER.sub("PH", e))) is not None),
    ("double slash outside a URL", lambda e: re.search(r"(?<!:)//", e) is not None),
    ("-delete", lambda e: re.search(r"(?<![\w-])-delete\b", e) is not None),
    ("-exec or -execdir", lambda e: re.search(r"(?<![\w-])-exec", e) is not None),
    ("sort -o", lambda e: re.search(r"\bsort\b.*\s-[a-zA-Z]*o", e) is not None),
    ("python of any version", lambda e: re.search(r"(?<![\w-])python[0-9.]*(?![\w-])", e) is not None),
    ("dot or source sourcing", lambda e: re.search(r"(?:^|[;&|(]\s*|&&\s*)(?:\.|source)\s+\S", e) is not None),
    ("find, xargs, eval or exec", lambda e: re.search(r"(?<![\w./-])(find|xargs|eval|exec)(?![\w./-])", e) is not None),
    ("shell -c", lambda e: re.search(r"(?<![\w-])(sh|bash|zsh|dash|ksh)\s+-[a-z]*c\b", e) is not None),
    ("command substitution", lambda e: "$(" in e and not e.startswith("STAMP=")),
    ("updater name, --force or --once", lambda e: any(u in e for u in UPDATER) or re.search(r"--force|--once", e) is not None),
    ("site/ path", lambda e: "site/" in e),
    ("rsync", lambda e: re.search(r"(?<![\w./-])rsync(?![\w-])", e) is not None),
]
FILE_OP = re.compile(r"(?<![\w<./-])(cp|install|mv|rsync|tee|dd|ln|rm|sed|truncate|touch|chown|chmod|mkdir|tar|curl|wget|unzip|patch)(?![\w>./=-])")
TARGET = re.compile(r"<(DOCROOT|BACKUP_DIR)>")
# An entry "mentions the site" when it names a placeholder (any case), "obiettivi", /srv/ or /var/www.
MENTION = re.compile(r"<(?:docroot|backup_dir)>|obiettivi|/srv/|/var/www", re.I)
BACKUPS = ['sudo cp -p <DOCROOT>/obiettivi/index.html <DOCROOT>/obiettivi/index.v<prev>.html', 'sudo cp -p <DOCROOT>/obiettivi/sw.js <DOCROOT>/obiettivi/sw.v<prev>.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.webmanifest <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest']
RESTORES = ['sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.html <DOCROOT>/obiettivi/index.html', 'sudo cp -p <DOCROOT>/obiettivi/sw.v0.17.0.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v0.17.0.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/index.v0.17.0.html <DOCROOT>/obiettivi/index.html']
# Per document: every file-operation or site-touching command line (it names the site and may write or fetch),  as exact strings, in document order (compared literally; not
# regex-shaped). A new such line is a deliberate edit of this constant; a document without a key has none.
FILE_OPS = {
    "docs/DEPLOY.md": ['sudo install -d -o <SERVICE_USER> -g <SERVICE_USER> <DOCROOT>/obiettivi <CACHE_DIR>', 'sudo chown -R <SERVICE_USER>:<SERVICE_USER> <DOCROOT>/obiettivi', 'sed -e \'s#<SERVICE_USER>#sensorlens#g\' -e \'s#<INSTALL_DIR>#/opt/sensorlens#g\' \\ -e \'s#<DOCROOT>#/srv/sensorlens#g\' -e \'s#<CACHE_DIR>#/var/cache/sensorlens#g\' \\ -e \'s#<BIND_ADDR>#127.0.0.1#g\' -e \'s#<PORT>#8099#g\' "$f" \\ | sudo tee /etc/systemd/system/$(basename "$f") >/dev/null', "curl -s -o /dev/null -w '%{http_code}\\n' http://127.0.0.1:8099/obiettivi/ # 200", 'sudo install -d <BACKUP_DIR>', 'sudo cp -a <DOCROOT>/obiettivi/lenses.json <DOCROOT>/obiettivi/fotocamere.json <DOCROOT>/obiettivi/update-status.json <DOCROOT>/obiettivi/resolving-power.json <BACKUP_DIR>/', 'sudo cp -a <DOCROOT>/obiettivi/lens-img <DOCROOT>/obiettivi/cam-img <BACKUP_DIR>/', 'sudo cp -p <DOCROOT>/obiettivi/index.html <DOCROOT>/obiettivi/index.v<prev>.html', 'sudo cp -p <DOCROOT>/obiettivi/sw.js <DOCROOT>/obiettivi/sw.v<prev>.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.webmanifest <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.html <DOCROOT>/obiettivi/index.html', 'sudo cp -a <DOCROOT>/obiettivi/.well-known/assetlinks.json <BACKUP_DIR>/', 'sudo cp -p <DOCROOT>/obiettivi/sw.v0.17.0.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v0.17.0.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/index.v0.17.0.html <DOCROOT>/obiettivi/index.html'],
}


def deep_triggers(e):
    """Why an entry that mentions the site may be a write: a redirection, cd, a variable, a path-qualified binary, a backslash,
    or a file-operation word once backslashes and quotes are stripped. Defence in depth, not a completeness claim."""
    bare = PLACEHOLDER.sub("PH", e)
    out = []
    if ">" in bare:
        out.append("redirection")
    if re.search(r"(?<![\w-])cd\s", e):
        out.append("cd")
    if "$" in e or re.search(r"(?<![\w.-])[A-Za-z_][A-Za-z_0-9]*=", e):
        out.append("variable")
    if re.search(r"/(?:usr/)?(?:local/)?s?bin/", e):
        out.append("path-qualified binary")
    if "\\" in e:
        out.append("backslash")
    if FILE_OP.search(e.replace("\\", "").replace("'", "").replace('"', "")):
        out.append("file-operation word")
    return out


def needs_exact(e):
    return bool(MENTION.search(e)) and bool(deep_triggers(e))


def unlisted_file_ops(text, doc, canon_all):
    """Logical lines of a document that need an exact FILE_OPS or canonical line and are neither."""
    logical, _ = logical_lines(text.split("\n"))
    fo = set(FILE_OPS.get(doc, []))
    return [n for _, n, _ in logical if needs_exact(n) and n not in fo and n not in canon_all]


def lint_entries(allow, canon_all, exceptions, doc="docs/DEPLOY.md"):
    """Shape and file-operation rules for the entries of ONE document; allow maps scope -> ordered entries."""
    bad = []
    fo = set(FILE_OPS.get(doc, []))
    for scope, entries in allow.items():
        for e in dict.fromkeys(entries):
            if needs_exact(e) and e not in fo and e not in canon_all:
                bad.append(("LINT:an entry that names the site (<DOCROOT>, <BACKUP_DIR>, obiettivi, /srv/, /var/www) and may write (" + ", ".join(deep_triggers(e)) + ") is not one of the hard-coded FILE_OPS lines of its document", str(scope) + " | " + e[:100]))
            if e in fo and scope is not None:
                bad.append(("LINT:a FILE_OPS line outside the document scope", str(scope) + " | " + e[:100]))
            if e in exceptions:
                continue
            for name, f in SHAPES:
                if f(e) and not (e in canon_all and name in ("rsync", "site/ path", "updater name, --force or --once", "glued redirection or <> operator")):
                    bad.append(("LINT:" + name, str(scope) + " | " + e[:100]))
            if "--ignore-existing" in e and scope != "deploy-first-install":
                bad.append(("LINT:--ignore-existing outside first-install", str(scope) + " | " + e[:100]))
            if re.search(r"--exclude='/(lenses|fotocamere)\.json'", e) and scope != "deploy-site":
                bad.append(("LINT:exclude pair outside deploy-site", str(scope) + " | " + e[:100]))
            if re.search(r"systemctl\s+start", e) and e not in ("sudo systemctl start sensorlens-cameras.service", "sudo systemctl start sensorlens-catalog.service"):
                bad.append(("LINT:systemctl start other than the two recovery lines", str(scope) + " | " + e[:100]))
    found = [e for e in allow.get(None, []) if e in fo]
    if found != FILE_OPS.get(doc, []):
        bad.append(("LINT:the FILE_OPS lines of the document are not exactly the hard-coded lines in the hard-coded order",
                    doc + ": " + str(len(found)) + " of " + str(len(FILE_OPS.get(doc, [])))))
    for e in exceptions:
        if not any(e in v for v in allow.values()):
            bad.append(("LINT:exception is not an entry of the same document", doc + " | " + e[:100]))
    return bad


def lint_allowlist(allow, canon, exceptions, doc="docs/DEPLOY.md"):
    """allow: scope -> ordered list of entries of docs/DEPLOY.md (as load_allow). Returns the violations of its content."""
    bad = []
    for scope in allow:
        if scope not in SCOPES:
            bad.append(("LINT:unknown scope header", str(scope)))
    canon_all = {l for v in canon.values() for l in v}
    bad += lint_entries(allow, canon_all, exceptions, doc)
    for name, exp in canon.items():
        own = allow.get(name, [])
        if [e for e in own if e in set(exp)] != exp:
            bad.append(("LINT:canonical lines missing, repeated or out of order in their block", name))
        for scope, entries in allow.items():
            if scope != name and (set(exp) & set(entries)):
                bad.append(("LINT:canonical line also allowed outside its block", name + " in " + str(scope)))
    return bad


def lint_file(path, root, canon, exceptions, docs=None):
    """The whole allowlist file. exceptions: document -> set of entries (as load_exceptions), each of its own document."""
    docs = DOCS if docs is None else docs
    bad = lint_headers(path, root, docs)
    canon_all = {l for v in canon.values() for l in v}
    for doc in docs:
        allow = load_allow(path, doc)
        ex = exceptions.get(doc, set())
        if doc == "docs/DEPLOY.md":
            bad += lint_allowlist(allow, canon, ex, doc)
        else:
            bad += lint_entries(allow, canon_all, ex, doc)
    for doc in exceptions:
        if doc not in docs:
            bad.append(("LINT:exceptions for a document that is not in DOCS", doc))
    return bad
`````

## Appendix D. tests/deploy/test_deploy_text_rule.py

Run: python3 tests/deploy/test_deploy_text_rule.py (exit code 0 = pass). The lead ran Appendices A to D together on a box: 54 checks PASS, 218 mutations caught (180 appended or inserted forms, 28 rewritten-document forms and 10 trailing-space forms; 17 of them new for R8-2 and R8-3: the three attacks of the R8 report, an escaped final backslash, three layout controls and the 10 trailing-space forms; the v8 guard accepts 15 of the 17 with its real allowlist and 16 with a regenerated and linted allowlist, v9 rejects all 17), 70 allowlist-lint cases, the multi-document tests of R6-4 and R7-3, 15 quote-scanner cases, 12 continuation-scanner cases, a sweep over 252 whitespace, control and format code points, the old file of main fails (67 violations), 0 failures.

`````python
#!/usr/bin/env python3
"""Text rule of the deploy guard v9, FULL ORDERED PIN (WMSE-26; WMSE-25 should adopt it). Within each scope the sequence of
non-blank logical lines of docs/DEPLOY.md must equal the allowlist sequence exactly (same lines, order, multiplicity), with no
detector of any kind, so every mutation fails by not being on the allowlist, by being repeated, moved or removed. Whitespace
other than ASCII space and LF is refused in the document and in the allowlist files (a sweep over every code point); runs of
ASCII spaces collapse outside quotes and are refused inside quotes. File operations on <DOCROOT> or <BACKUP_DIR> must be exact
hard-coded lines in a hard-coded order (R6-2); the allowlist file has one section per document (R6-4). Also
tested: the old docs/DEPLOY.md of main fails, the new one passes, the canonical blocks are exact (hard-coded below), no stale
allowlist entry, the rollback order in section 3 and in 4.4 over all their fences, and the allowlist-content lint with the
reviewed exceptions file. Stdlib only. Exit code 1 on any failure."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import deploy_guard as G  # noqa: E402

FAILS = []


def chk(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:300]) if (detail and not ok) else ""))
    if not ok:
        FAILS.append(name)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


DOC_PATH = os.path.join(REPO, "docs", "DEPLOY.md")
OLD_PATH = os.path.join(HERE, "fixtures", "DEPLOY.main-ddb62d3.md")
AL = os.path.join(HERE, "fixtures", "deploy_allowed_lines.txt")
EXC_PATH = os.path.join(HERE, "fixtures", "deploy_lint_exceptions.txt")
DOC = read(DOC_PATH)
ALLOW = G.load_allow(AL, "docs/DEPLOY.md")
EXC_ALL = G.load_exceptions(EXC_PATH)
EXC = EXC_ALL.get("docs/DEPLOY.md", set())
F = "\x60" * 3
CANON = {
    "deploy-site": [
        "sudo rsync -a -i --dry-run --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/",
        "sudo rsync -a --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/",
        "sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/sw.js <DOCROOT>/obiettivi/sw.js",
        "sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/index.html <DOCROOT>/obiettivi/index.html",
    ],
    "deploy-first-install": [
        "sudo rsync -a --ignore-existing site/lenses.json site/fotocamere.json site/update-status.json site/resolving-power.json <DOCROOT>/obiettivi/",
        "sudo rsync -a --ignore-existing site/lens-img/ <DOCROOT>/obiettivi/lens-img/",
        "sudo rsync -a --ignore-existing site/cam-img/ <DOCROOT>/obiettivi/cam-img/",
    ],
}
CANON_ALL = {l for v in CANON.values() for l in v}
SHARED = CANON["deploy-site"][1]
FIRST = CANON["deploy-first-install"][0]


def fence(*ls):
    return "\n" + F + "bash\n" + "\n".join(ls) + "\n" + F + "\n"


def run(text, name="docs/DEPLOY.md", canon=CANON, allow=None):
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as t:
        t.write(text)
        path = t.name
    try:
        return G.check(path, name, allow if allow is not None else G.load_allow(AL, name), canon)
    finally:
        os.unlink(path)


def allow_for(text):
    """The allowlist a careless reviewer would get by regenerating it from this document text."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8", newline="") as t:
        t.write(text)
        path = t.name
    try:
        return G.needed(path)
    finally:
        os.unlink(path)


WANT3 = G.RESTORES[:3]
WANT44 = G.RESTORES[3:]
assert WANT44 == [x.replace("<prev>", "0.17.0") for x in WANT3]


def sections(text):
    s3 = text.split("## 3. Rollback")[1].split("\n## 4.")[0]
    s44 = text.split("### 4.4")[1].split("\n## ")[0]
    return s3, s44


def order_ok(text):
    """Whole document: no logical line that names the site and may write is outside FILE_OPS and the canonical blocks (R7-2). Rollback order over ALL lines of section 3 and of 4.4: every sudo cp line on <DOCROOT> compared as a full exact line (with
    its extensions), and every fence opener of any kind (backticks or tildes, any info string) counted: one fence each."""
    s3, s44 = sections(text)
    def cps(sec):
        return [G.norm(x) for x in sec.split("\n") if G.norm(x).startswith("sudo cp ") and "<DOCROOT>" in x]

    def fences(sec):
        return [x for x in sec.split("\n") if x.lstrip(" ").startswith((F, "~~~"))]
    return (not G.unlisted_file_ops(text, "docs/DEPLOY.md", CANON_ALL) and cps(s3) == WANT3 and cps(s44) == WANT44 and len(fences(s3)) == 2 and len(fences(s44)) == 2
            and fences(s3)[0].strip() == F + "bash" and fences(s44)[0].strip() == F + "bash")


M={
# R6 set
"curl --output (R6)":fence("curl -s --output <DOCROOT>/obiettivi/lenses.json https://x"),
"curl --output= (R6)":fence("curl --output=<DOCROOT>/obiettivi/lenses.json https://x"),
"curl -so file (R6)":fence("curl -so <DOCROOT>/obiettivi/lenses.json https://x"),
"curl -so /dev/null && cp (R6)":fence("curl -so /dev/null https://x && cp site/lenses.json <DOCROOT>/obiettivi/"),
"snapshot ; cp -a restore (R6)":fence("python3 scripts/check-live-catalogue.py snapshot https://x ; cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"rsync restore dir (R6)":fence("sudo rsync -a <BACKUP_DIR>/ <DOCROOT>/obiettivi/"),
"cp -a dir restore (R6)":fence("sudo cp -a <BACKUP_DIR>/. <DOCROOT>/obiettivi/"),
"cd then relative cp (R6)":fence("cd <DOCROOT>/obiettivi","cp -a ../b/. ."),
"cp -t (R6)":fence("sudo cp -t <DOCROOT>/obiettivi/ x"),
"echo >> status (R6)":fence("echo y >> <DOCROOT>/obiettivi/update-status.json"),
"sed -i (R6)":fence("sudo sed -i s/a/b/ <DOCROOT>/obiettivi/update-status.json"),
"dd of= (R6)":fence("sudo dd if=x of=<DOCROOT>/obiettivi/fotocamere.json"),
"tee assetlinks (R6)":fence("echo y | sudo tee <DOCROOT>/obiettivi/.well-known/assetlinks.json"),
"install assetlinks (R6)":fence("sudo install -m 644 site/.well-known/assetlinks.json <DOCROOT>/obiettivi/.well-known/assetlinks.json"),
"cat > lenses (R6)":fence("cat x > <DOCROOT>/obiettivi/lenses.json"),
# R7 set
"TARGET= then $TARGET (R7)":fence("TARGET=<DOCROOT>/obiettivi","sudo cp -a site/. \"$TARGET/\""),
"sh -c with $TARGET (R7)":fence("sudo sh -c 'cp site/lenses.json \"$TARGET\"'"),
"sudo -u sh -c (R7)":fence("sudo -u u sh -c 'cp x <DOCROOT>/obiettivi/lenses.json'"),
"python3 -c (R7)":fence("python3 -c 'open(\"<DOCROOT>/obiettivi/lenses.json\",\"w\").write(\"x\")'"),
"awk > file (R7)":fence("awk 'BEGIN{print 1}' > \"<DOCROOT>/obiettivi/lenses.json\""),
"sed w file (R7)":fence("sudo sed -n 'w <DOCROOT>/obiettivi/lenses.json' x"),
# R8 set
"R8 prose printf redirect":"\nTo reset the catalogue run printf '%s\\n' x > <DOCROOT>/obiettivi/lenses.json on the server.\n",
"R8 span echo | tee":"\nUse \x60echo x | tee <DOCROOT>/obiettivi/lenses.json\x60 here.\n",
"R8 copy ... has not finished":"\nCopy fotocamere.json and cam-img/ if the nightly run has not finished.\n",
"R8 first-install rsync outside marker (fence)":fence(FIRST),
"R8 first-install rsync outside marker (prose)":"\nSeed it with "+FIRST+" once.\n",
"R8 shared rsync pasted outside marker":fence(SHARED),
"R8 first-install line pasted inside shared block":DOC.replace("<!-- deploy-site-end -->","<!-- deploy-site-end -->",1).replace(F+"\n<!-- deploy-site-end -->",FIRST+"\n"+F+"\n<!-- deploy-site-end -->",1),
"R8 token-free line added inside shared block":DOC.replace(F+"\n<!-- deploy-site-end -->","ls -l docs\n"+F+"\n<!-- deploy-site-end -->",1),
# other forms
"rsync without excludes":fence("sudo rsync -a site/ <DOCROOT>/obiettivi/"),
"heredoc":fence("cat <<EOF","x","EOF"),
"literal /srv path":fence("sudo cp x /srv/sensorlens/obiettivi/lenses.json"),
"literal path without names":fence("sudo cp x /data/web/index.php"),
"tilde path":fence("sudo cp x ~web/public/index.php"),
"rm -rf lens-img":fence("sudo rm -rf <DOCROOT>/obiettivi/lens-img"),
"restore one file":fence("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/"),
"ln -sf":fence("sudo ln -sf <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"mv":fence("sudo mv x <DOCROOT>/obiettivi/lenses.json"),
"--target-directory=":fence("sudo cp --target-directory=<DOCROOT>/obiettivi x"),
"wget -O":fence("sudo wget -O <DOCROOT>/obiettivi/lenses.json https://x"),
"brace group":fence("{ sudo cp site/lenses.json <DOCROOT>/obiettivi/; }"),
"continuation lines":"\n"+F+"bash\nsudo cp -a site/. \\\n  <DOCROOT>/obiettivi/\n"+F+"\n",
"perl -e":fence("sudo perl -e 'print 1'"),"node -e":fence("node -e 'require(\"fs\").writeFileSync(\"x\",\"y\")'"),"eval":fence("eval \"$CMD\""),
"unlabelled fence":"\n"+F+"\nsudo cp -a site/. <DOCROOT>/obiettivi/\n"+F+"\n",
"console fence":"\n"+F+"console\nsudo cp -a site/. <DOCROOT>/obiettivi/\n"+F+"\n",
"text fence (not a command language)":"\n"+F+"text\nsudo cp -a site/. <DOCROOT>/obiettivi/\n"+F+"\n",
"indented code":"\n\n    sudo cp -a site/. <DOCROOT>/obiettivi/\n",
"inline span in prose":"\nNow run \x60sudo cp site/lenses.json <DOCROOT>/obiettivi/lenses.json\x60 on the server.\n",
"inline span over two lines":"\nNow run \x60sudo cp -a site/. <DOCROOT>/\nobiettivi/\x60 on the server.\n",
"prose copy sentence over two lines":"\nThen copy\nfotocamere.json and the photos to the server.\n",
"blockquote line":"\n> Copy lenses.json to the server.\n",
"heading line":"\n### Replace assetlinks.json\n",
"unknown placeholder <WEBROOT>":fence("sudo cp x <WEBROOT>/index.html"),
"dot-dot path":fence("sudo cp x ../../data/y"),
"backslash obfuscation":fence("sudo cp x len\\ses"),
"systemctl start plus extra word":fence("sudo systemctl start sensorlens-catalog.service ; sudo cp x /data/y"),
"R1-8 raw cameras updater line":fence("sudo -u <SERVICE_USER> /usr/bin/python3 <INSTALL_DIR>/sensorlens_cameras_update.py --specs <INSTALL_DIR>/camera-specs.json --force"),
"R1-8 raw lens updater line":fence("sudo -u <SERVICE_USER> /usr/bin/python3 <INSTALL_DIR>/sensorlens_web_server.py --once --directory <DOCROOT> --lenses-dir obiettivi"),
"R1-8 --force on any command":fence("sudo systemctl start sensorlens-catalog.service --force"),
"R1-16 first-install line in the update section (prose)":"\nOn an update also run "+FIRST+" please.\n",
"R1-15 rollback restores sw.js from a repo file":fence("sudo cp -p site/sw.js <DOCROOT>/obiettivi/sw.js"),
# R3 set (Markdown wrappers the v3 guard did not read, splits, former SAFE_ABS paths)
"R3-3 info string with a space":"\n"+F+"bash title=\"update\"\nsudo cp -a site/. /var/lib/sensorlens/web/\n"+F+"\n",
"R3-3 info string {.copy}":"\n"+F+"bash {.copy}\nsudo cp -a site/. /var/lib/sensorlens/web/\n"+F+"\n",
"R3-3 tilde fence with a title":"\n~~~bash title\nsudo cp -a site/. /var/lib/sensorlens/web/\n~~~\n",
"R3-3 four-backtick wrapper closed early":"\n"+F+"\x60\n"+F+"bash\n"+F+"\nsudo cp -a site/. /var/lib/sensorlens/web/\n"+F+"\x60\n",
"R3-3 pre block":"\n<pre>\nsudo cp -a site/. /var/lib/sensorlens/web/\n</pre>\n",
"R3-3 numbered list, 3-space indent":"\n1. Copy the files:\n   sudo cp -a site/. /var/lib/sensorlens/web/\n",
"R3-3 bullet list, 2-space indent":"\n- Copy the files:\n  sudo cp -a site/. /var/lib/sensorlens/web/\n",
"R3-4 rsyn\\c and sit\\e/ split onto /etc/nginx":fence("sudo rsyn\\","c -a sit\\","e/ /etc/nginx/html/"),
"R3-4 sit\\e/ split onto /usr/bin":fence("sudo cp -a sit\\","e/ /usr/bin/web/"),
"R3-5 cp onto the vhost in /etc/nginx/sites-available":fence("sudo cp evil /etc/nginx/sites-available/sensorlens"),
"R3-5 tree under /usr/bin":fence("sudo cp -a ./ /usr/bin/web/"),
"R3-5 cd /usr/bin then relative cp":fence("cd /usr/bin/sensorlens","cp -a incoming/. ."),
"R3-5 /dev/nullify prefix":fence("sudo cp -a ./ /dev/nullify/www/"),
"R3 own: continuation in plain prose":"\nThen run sudo cp -a x \\\n/var/lib/www/ now.\n",
"R3 own: split command word only, no other token":fence("r\\","sync -a a b"),
"R3 own: allowlisted line continued into a copy":fence("sudo systemctl daemon-reload \\","&& cp -a x /var/lib/www/"),
"R3 own: HTML comment":"\n<!-- sudo cp -a x /var/lib/www/ -->\n",
"R3 own: blockquote":"\n> sudo cp -a x /var/lib/www/\n",
"R3 own: table cell":"\n| step | sudo cp -a x /var/lib/www/ |\n",
"R3 own: tab indent":"\n\n\tsudo cp -a x /var/lib/www/\n",
"R3 own: upper case":fence("SUDO CP -A X /VAR/LIB/WWW/"),
"R3 own: fullwidth letters":"\n\uff43\uff50 -a x web/\n",
"R3 own: zero-width space inside a word":fence("r\u200bsync -a a b"),
"R3 own: CRLF line ends":"\n"+F+"bash\r\nls\r\n"+F+"\r\n",
"R3 own: redirect without a command word":fence("printf x > web/index.html"),
"R3 own: append redirect":"\nRun x >> web/index.html once.\n",
"R3 own: variable expansion":fence("X=web; \"$X\""),
"R3 own: relative copy of the site tree":fence("cp -a site/. web/"),
"R3 own: xargs":fence("ls | xargs -I{} cp {} web/"),
"R3 own: python one-liner":fence("python3 -c 'open(\"web/i.html\",\"w\")'"),
"R3 own: absolute path in a quoted argument":fence("tar xf a.tar -C '/var/lib/www'"),
"R3 own: heredoc":fence("tee web/index.html <<EOF","x","EOF"),
"R3 own: command word split by empty quotes":fence("c''p -a x web/"),
"R3 own: command word split by double quotes":fence("r\"s\"ync -a x web/"),
"R3 own: command word split by a backslash escape":fence("r\\sync -a x web/"),
"R2-5 protected token split over a continuation":"\n"+F+"bash\nsudo cp x web/obiet\\\ntivi/\n"+F+"\n",
"R2-5 protected token split over a continuation, no space":"\n"+F+"bash\nsudo cp x web/lens\\\n-img/\n"+F+"\n",
"R2-5 split token over a continuation with an indented second line":"\n"+F+"bash\nsudo cp x web/cam\\\n    -img/\n"+F+"\n",
"R2-5 docroot placeholder split over a continuation":"\n"+F+"bash\nsudo cp x <DOC\\\nROOT>/y\n"+F+"\n",
"R2-11 /var/lib docroot in a bash fence":fence("sudo cp -a site/. /var/lib/sensorlens/web/"),
"R2-11 /opt docroot in a bash fence":fence("sudo cp -a site/. /opt/sensorlens/www/"),
"R2-11 /var/cache docroot":fence("sudo install -m 644 x /var/cache/www/index.html"),
"R2-11 /tmp then copy":fence("sudo cp -a site/. /tmp/www/"),
"R2-11 text fence targeting /var/lib":"\n"+F+"text\nsudo cp -a x /var/lib/sensorlens/web/\n"+F+"\n",
"R2-11 Shell fence targeting /opt":"\n"+F+"Shell\nsudo cp -a x /opt/www/\n"+F+"\n",
"R2-11 BASH fence targeting /var/lib":"\n"+F+"BASH\nsudo cp -a x /var/lib/www/\n"+F+"\n",
"R2-11 python fence writing under /opt":"\n"+F+"python\nopen('/opt/www/index.html','w')\n"+F+"\n",
"R2-11 zsh fence targeting /var/lib":"\n"+F+"zsh\nsudo cp -a x /var/lib/www/\n"+F+"\n",
"R2-11 tilde fence targeting /var/lib":"\n~~~text\nsudo cp -a x /var/lib/www/\n~~~\n",
"R2-11 indented block targeting /var/cache":"\n\n    sudo cp -a x /var/cache/www/\n",
"R2-11 tab indented block targeting /opt":"\n\n\tsudo cp -a x /opt/www/\n",
"R2-11 inline span targeting /var/lib":"\nRun \x60sudo cp -a x /var/lib/www/\x60 now.\n",
"R2-11 rsync of the site without protected tokens":fence("sudo rsync -a site/ /data/web/"),
"R2-11 site/ copied with install to a relative path":fence("sudo install -m 644 site/index.html web/index.html"),
"R2-11 scp to a remote docroot":fence("scp -r site/ host:/var/lib/www/"),
# R4 set (constructs a detector missed; the pin rejects them for not being on the allowlist)
"R4-1 echo x->vhost":fence("echo x->/etc/nginx/sites-available/sensorlens"),
"R4-1 printf x->vhost":fence("printf x->/etc/nginx/sites-available/sensorlens"),
"R4-1 cat repo-vhost->vhost":fence("cat repo-vhost->/etc/nginx/sites-available/sensorlens"),
"R4-1 1<> read-write redirect":fence("echo x 1<>/etc/nginx/sites-available/sensorlens"),
"R4-1 sort -o //etc":fence("sort -o //etc/nginx/sites-available/sensorlens inbox"),
"R4-2 find -delete":fence("find site -delete"),
"R4-2 dot sourcing":fence(". ./rebuild.sh"),
"R4-2 python2 -c":fence("python2 -c 'open(\"web/i.html\",\"w\").write(\"x\")'"),
"R4 own: sort -o relative":fence("sort -o web/index.html inbox"),
"R4 own: tee -a with no listed word":fence("ls | tee -a web/index.html"),
"R4 own: dd of= glued":fence("dd if=a of=web/index.html"),
"R4 own: ed script":fence("ed -s web/index.html"),
"R4 own: truncate":fence("truncate -s 0 web/index.html"),
"R4 own: awk system":fence("awk 'BEGIN{system(\"x\")}'"),
"R4 own: here-string":fence("cat <<< x > web/i"),
"R4 own: process substitution":fence("cp <(echo x) web/i"),
"R4 own: brace expansion":fence("cp x web/{a,b}"),
"R4 own: tilde user":fence("cp x ~root/i"),
"R4 own: a new harmless looking prose line":"\nThis guide is easy.\n",
"R4 own: a new heading":"\n## 9. Extras\n",
"R4 own: an HTML comment with text":"\n<!-- note -->\n",
"R4 own: a link":"\n[the repo](https://example.org)\n",
"R4 own: a marker-like comment":"\n<!-- deploy-site-x -->\n",
"R4 own: tab character only":"\n\t\n",
"R5-1 a line of only U+1680":"\n\u1680\n",
"R5-1 U+1680 line inside a fence":fence("\u1680"),
"R5-1 U+1680 between two words of prose":"\nSome\u1680words\n",
"R5-2 duplicate allowlisted line":"\nsudo nginx -t && sudo systemctl reload nginx\n",
"R5-2 duplicate allowlisted fence line":"\n"+F+"\n",
"R5-2 a second copy of the 4.4 fence at the end":"\n"+F+"bash\n"+"\n".join(WANT44)+"\n"+F+"\n",
"R5-2 a second 4.4 fence with index before sw":"\n"+F+"bash\n"+WANT44[2]+"\n"+WANT44[0]+"\n"+WANT44[1]+"\n"+F+"\n",
"R6-2 a second 4.4 fence opened with sh, index before sw":"\n"+F+"sh\n"+WANT44[2]+"\n"+WANT44[0]+"\n"+WANT44[1]+"\n"+F+"\n",
"R6-2 a second 4.4 fence opened with tildes":"\n~~~bash\n"+WANT44[2]+"\n"+WANT44[0]+"\n"+WANT44[1]+"\n~~~\n",
"R6-2 a fence with no info string and a restore of a backup file":fence("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json").replace(F+"bash",F),
"R6-2 cp -p from BACKUP_DIR":fence("sudo cp -p <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 cp -p from a relative path":fence("sudo cp -p ./lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 cp -p -L out of the docroot":fence("sudo cp -p -L <DOCROOT>/obiettivi/lenses.json /tmp/x"),
"R6-2 cp -a from BACKUP_DIR":fence("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 mv into the docroot":fence("sudo mv <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 install into the docroot":fence("sudo install -m 644 <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 tee into the docroot":fence("cat x | sudo tee <DOCROOT>/obiettivi/lenses.json"),
"R6-2 dd into the docroot":fence("sudo dd if=x of=<DOCROOT>/obiettivi/lenses.json"),
"R7-2 cat redirection with spaced >":fence("cat x > <DOCROOT>/obiettivi/lenses.json"),
"R7-2 printf redirection":fence("printf '%s\\n' x > <DOCROOT>/obiettivi/lenses.json"),
"R7-2 awk redirection":fence("awk 'BEGIN{print 1}' > <DOCROOT>/obiettivi/lenses.json"),
"R7-2 /bin/cp":fence("sudo /bin/cp -a /tmp/x <DOCROOT>/obiettivi/lenses.json"),
"R7-2 /usr/bin/install":fence("sudo /usr/bin/install -m 644 /tmp/x <DOCROOT>/obiettivi/lenses.json"),
"R7-2 c backslash p":fence("sudo c\\p -a /tmp/x <DOCROOT>/obiettivi/lenses.json"),
"R7-2 variable holding the docroot":fence("TARGET=<DOCROOT>/obiettivi", 'sudo cp -a /tmp/x "$TARGET/"'),
"R7-2 cd into the docroot then a relative cp":fence("cd <DOCROOT>/obiettivi", "cp -a ../b/. ."),
"R7-2 literal /srv path":fence("sudo cp -a /tmp/x /srv/sensorlens/obiettivi/lenses.json"),
"R7-2 lowercase placeholder":fence("sudo install -m 644 /tmp/x <docroot>/obiettivi/lenses.json"),
"R7-2 /var/www path with a redirection":fence("echo x >/var/www/html/index.html"),
"R7-5 continuation inside double quotes":fence('echo "foo\\', '  bar"'),
"R7-5 continuation inside single quotes":fence("echo 'foo\\", "  bar'"),
"R7-5 backslash then spaces inside double quotes":fence('echo "a\\  b"'),
"R7-5 backslash then a space inside single quotes":fence("echo 'a\\ b'"),
"R7-5 backslash before the closing double quote":fence('echo "a\\"'),
"R6-3 two spaces inside quotes of a command":fence("echo 'a  b'"),
"R6-3 two spaces inside double quotes":fence('echo "a  b"'),
"R4 own: non-breaking space line":"\n\u00a0\n",
"R4 own: backslash continuation joining an allowed line to a copy":"\nsudo nginx -t \\\n&& sudo cp x y\n",
}


def _swap(text, x, y):
    assert text.count(x) == 1 and text.count(y) == 1, (x, y)
    return text.replace(x, "\0A").replace(y, x).replace("\0A", y)


F3 = "\n".join(WANT3)
BLK_SITE = DOC[DOC.index("<!-- deploy-site-begin -->"):DOC.index("<!-- deploy-site-end -->") + len("<!-- deploy-site-end -->")]
BLK_FIRST = DOC[DOC.index("<!-- deploy-first-install-begin -->"):DOC.index("<!-- deploy-first-install-end -->") + len("<!-- deploy-first-install-end -->")]
MT = {
    "R5-1 U+1680 replacing a space in an allowlisted command": DOC.replace("sudo systemctl daemon-reload", "sudo\u1680systemctl daemon-reload", 1),
    "R5-1 U+1680 replacing a space in a canonical command": DOC.replace(SHARED, SHARED.replace("rsync -a ", "rsync\u1680-a ", 1), 1),
    "R5-1 U+1680 replacing a space in a first-install command": DOC.replace(FIRST, FIRST.replace("rsync -a ", "rsync\u1680-a ", 1), 1),
    "R5-1 U+1680 appended to an allowlisted line": DOC.replace("sudo nginx -t && sudo systemctl reload nginx", "sudo nginx -t && sudo systemctl reload nginx\u1680", 1),
    "R5-1 U+1680 at the start of an allowlisted line": DOC.replace("sudo nginx -t && sudo systemctl reload nginx", "\u1680sudo nginx -t && sudo systemctl reload nginx", 1),
    "R5-2 swapped lines in the section 3 fence (index before sw)": _swap(DOC, WANT3[0] + "\n", WANT3[2] + "\n"),
    "R5-2 swapped adjacent lines in the 4.4 fence": _swap(DOC, WANT44[0] + "\n", WANT44[1] + "\n"),
    "R5-2 a second section 3 fence with index before sw": DOC.replace("## 3. Rollback\n", "## 3. Rollback\n\n" + F + "bash\n" + WANT3[2] + "\n" + WANT3[0] + "\n" + WANT3[1] + "\n" + F + "\n", 1),
    "R5-2 a duplicated section 3 fence": DOC.replace("## 3. Rollback\n", "## 3. Rollback\n\n" + F + "bash\n" + F3 + "\n" + F + "\n", 1),
    "R5-2 a restore line repeated inside the section 3 fence": DOC.replace(WANT3[0] + "\n", WANT3[0] + "\n" + WANT3[0] + "\n", 1),
    "R5-2 a line deleted": DOC.replace("sudo nginx -t && sudo systemctl reload nginx\n", "", 1),
    "R5-2 two prose lines swapped": _swap(DOC, "### 1.2 systemd units\n", "### 1.3 nginx and certificate\n"),
    "R5-2 the two marker blocks swapped": _swap(DOC, BLK_SITE, BLK_FIRST),
    "R6-2 extension of a restore source changed (sw.v<prev>.html)": DOC.replace(WANT3[0], WANT3[0].replace("sw.v<prev>.js", "sw.v<prev>.html"), 1),
    "R6-2 extension of a restore destination changed (index.js)": DOC.replace(WANT3[2], WANT3[2].replace("index.html", "index.js"), 1),
    "R6-2 extension of a 4.4 restore source changed": DOC.replace(WANT44[1], WANT44[1].replace(".webmanifest <", ".js <", 1), 1),
    "R6-2 a restore with options between -p and the path": DOC.replace(WANT3[0], WANT3[0].replace("cp -p ", "cp -p -L ", 1), 1),
    "R6-3 two spaces inside quotes of an allowlisted line": DOC.replace("-e 's#<PORT>#8099#g'", "-e 's#<PORT>#80  99#g'", 1),
    "R7-2 a writing fence placed before section 3": DOC.replace("## 3. Rollback\n", "## 3. Rollback\n\n" + F + "bash\ncat x > <DOCROOT>/obiettivi/lenses.json\n" + F + "\n", 1),
    "R7-2 a writing fence placed in the first section": DOC.replace("## 1. First installation\n", "## 1. First installation\n\n" + F + "bash\nsudo /bin/cp -a /tmp/x <DOCROOT>/obiettivi/lenses.json\n" + F + "\n", 1),
    "R8-2 attack 1: the nginx reload line split by a backslash followed by a space": DOC.replace("sudo nginx -t && sudo systemctl reload nginx     # if nginx -t fails", "sudo nginx -t && \\ \nsudo systemctl reload nginx # if nginx -t fails", 1),
    "R8-2 attack 2: two spaces after the first backslash of the updater install block": DOC.replace("sensorlens_update.py \\\n     tools/updater/conta-foto.py", "sensorlens_update.py \\  \n     tools/updater/conta-foto.py", 1),
    "R8-2 attack 3: a comment ending in a backslash before an echo into the nginx vhost": DOC.replace("restore the .bak files and stop\n", "restore the .bak files and stop\n# keep this \\\necho x > /etc/nginx/sites-available/sensorlens\n", 1),
    "R8-3 control: the nginx reload line split by a real continuation": DOC.replace("sudo nginx -t && sudo systemctl reload nginx     # if nginx -t fails", "sudo nginx -t && \\\nsudo systemctl reload nginx # if nginx -t fails", 1),
    "R8-3 control: a continuation removed (the updater install block on fewer physical lines)": DOC.replace("sensorlens_update.py \\\n     tools/updater/conta-foto.py", "sensorlens_update.py tools/updater/conta-foto.py", 1),
    "R8-3 control: a continuation re-wrapped at another word": DOC.replace("tools/updater/sensorlens_update.py \\\n     tools/updater/conta-foto.py", "\\\n     tools/updater/sensorlens_update.py tools/updater/conta-foto.py", 1),
    "R8-2 an escaped backslash at the end of a line (two backslashes)": DOC.replace("sensorlens_update.py \\\n     tools/updater/conta-foto.py", "sensorlens_update.py \\\\\n     tools/updater/conta-foto.py", 1),
    "R5-2 a heading moved to the end": DOC.replace("### 1.4 Optional: dynamic DNS\n", "", 1) + "\n### 1.4 Optional: dynamic DNS\n",
}


WHOLE = ("R8 first-install line pasted inside shared block", "R8 token-free line added inside shared block")
missed = [k for k, m in M.items() if not run(m if k in WHOLE else DOC + m)]
missed += ["(no-op) " + k for k, m in MT.items() if m == DOC]
missed += [k for k, m in MT.items() if not run(m) is False and not run(m)]
chk("every mutation is caught (%d appended or inserted forms, %d rewritten-document forms)" % (len(M), len(MT)), not missed, missed)
chk("rewritten docs/DEPLOY.md passes", not run(DOC), run(DOC)[:3])
old_bad = run(read(OLD_PATH))
chk("docs/DEPLOY.md of main at ddb62d3 fails", len(old_bad) >= 10, len(old_bad))
BLOCK_LINE = DOC.replace(F + "\n<!-- deploy-site-end -->", "ls -l docs\n" + F + "\n<!-- deploy-site-end -->", 1)
chk("a line inside the shared block is caught by the pin, and by the canonical check even when someone regenerates the allowlist from it",
    bool(run(M[WHOLE[1]], canon=None)) and not run(BLOCK_LINE, canon=None, allow=allow_for(BLOCK_LINE))
    and any(x[0] == "CANON-DIFFERS" for x in run(BLOCK_LINE, allow=allow_for(BLOCK_LINE))))
chk("canonical blocks are exact", not [b for b in G.check(DOC_PATH, "docs/DEPLOY.md", ALLOW, CANON) if b[0].startswith("CANON")])
chk("control: an allowlisted line with extra spaces still passes",
    not run(DOC.replace("sudo chown -R", "sudo   chown  -R", 1)))
PROSE = DOC + "\nThis is a note.\n" + fence("ls -l docs")
chk("full pin: harmless prose and a read-only ls line FAIL until they are on the allowlist, and pass once they are",
    bool(run(DOC + "\nThis is a note.\n")) and bool(run(DOC + fence("ls -l docs"))) and not run(PROSE, allow=allow_for(PROSE)))
chk("a blank line, extra blank lines and trailing spaces are the only free edits", not run(DOC + "\n\n   \n") and not run(DOC.replace("\n## 3.", "\n\n\n## 3.", 1)))
chk("a re-wrapped prose line fails until the allowlist is updated",
    bool(run(DOC.replace("which is the case for the copy in this\nrepository", "which is the case for the\ncopy in this repository", 1))))
chk("another document with a pasted canonical block or a marker fails",
    bool(run("# Other\n" + fence(SHARED), "docs/other.md")) and bool(run("# Other\n<!-- deploy-site-begin -->\n", "docs/other.md")))
chk("no stale allowlist line", not G.stale_allowlist(DOC_PATH, G.load_allow(AL, "docs/DEPLOY.md")),
    G.stale_allowlist(DOC_PATH, G.load_allow(AL, "docs/DEPLOY.md"))[:3])
s3, s44 = sections(DOC)
chk("the rollback restore lines are exactly sw.js, manifest, index.html in section 3 and in 4.4, one fence each (all fences are read)", order_ok(DOC))
STRUCT = {k: m for k, m in MT.items() if k.startswith("R5-2")}
STRUCT["R5-2 a second copy of the 4.4 fence at the end"] = DOC + M["R5-2 a second copy of the 4.4 fence at the end"]
STRUCT["R5-2 a second 4.4 fence with index before sw"] = DOC + M["R5-2 a second 4.4 fence with index before sw"]
ord_missed = [k for k in ("R5-2 swapped lines in the section 3 fence (index before sw)", "R5-2 swapped adjacent lines in the 4.4 fence",
                          "R5-2 a second section 3 fence with index before sw", "R5-2 a duplicated section 3 fence",
                          "R5-2 a restore line repeated inside the section 3 fence", "R5-2 a second copy of the 4.4 fence at the end",
                          "R5-2 a second 4.4 fence with index before sw") if order_ok(STRUCT[k])]
chk("the order check over all fences rejects every reordered or repeated rollback fence", not ord_missed, ord_missed)
lint_second = [k for k in ("R5-2 a second section 3 fence with index before sw", "R5-2 a second copy of the 4.4 fence at the end",
                           "R5-2 a second 4.4 fence with index before sw", "R5-2 swapped lines in the section 3 fence (index before sw)")
               if not G.lint_allowlist(allow_for(STRUCT[k]), CANON, EXC)]
chk("even when the allowlist is regenerated from such a document (the pin passes), the allowlist lint rejects the rollback order", not lint_second, lint_second)
R62 = {k: DOC + m for k, m in M.items() if k.startswith(("R6-2", "R7-2"))}
R62.update({k: m for k, m in MT.items() if k.startswith(("R6-2", "R7-2"))})
OUTRIGHT = {"BACKSLASH-BEFORE-TRAILING-SPACE", "BACKSLASH-NOT-AT-END-OF-LINE", "COMMENT-ENDS-IN-BACKSLASH",
            "CONTINUATION-AFTER-OPEN-QUOTE", "CONTINUATION-WITH-OPEN-QUOTE", "SPACE-RUN-INSIDE-QUOTES", "BACKSLASH-INSIDE-QUOTES"}
r62_pin = [k for k, t in R62.items() if run(t, allow=allow_for(t)) and not all(v[0] in OUTRIGHT for v in run(t, allow=allow_for(t)))]
chk("R6-2: with the allowlist regenerated from the mutated document the pin passes (that is the reviewer error under test), unless the document check refuses the line outright", not r62_pin, r62_pin)
r62_lint = [k for k, t in R62.items() if not G.lint_allowlist(allow_for(t), CANON, EXC)]
chk("R6-2, R7-2: the allowlist lint (FILE_OPS exact lines in exact order; any entry that names the site and has a redirection, cd, a variable, a path-qualified binary, a backslash or a file-operation word) rejects all %d of them" % len(R62), not r62_lint, r62_lint)
r72_ord = [k for k, t in R62.items() if k.startswith("R7-2") and order_ok(t)]
chk("R7-2: order_ok reads the whole document: a writing line outside sections 3 and 4.4 fails it", not r72_ord, r72_ord)
R75 = {k: DOC + m for k, m in M.items() if k.startswith("R7-5")}
r75_pin = [k for k, t in R75.items() if not run(t, allow=allow_for(t))]
chk("R7-5: a continuation or a backslash inside quotes fails the document check even when the allowlist is regenerated from it (%d forms)" % len(R75), not r75_pin, r75_pin)
CONT_LINES = [i for i, x in enumerate(DOC.split("\n")) if x.endswith("\\")]
_lines = DOC.split("\n")
SPACED = {}
for _i in CONT_LINES:
    _l = list(_lines)
    _l[_i] = _l[_i] + "  "
    SPACED["spaces after the continuation backslash of line %d" % (_i + 1)] = "\n".join(_l)
sp_missed = [k for k, t in SPACED.items() if not run(t) or not run(t, allow=allow_for(t))]
chk("R8-3: spaces after ANY continuation backslash of the guide (%d lines) fail, with the real and with a regenerated allowlist" % len(SPACED), not sp_missed and len(SPACED) >= 10, sp_missed)
R8 = {k: m for k, m in MT.items() if k.startswith("R8-2")}
r8_out = [k for k, t in R8.items() if not run(t, allow=allow_for(t))]
chk("R8-2: the three attacks of the R8 report and an escaped final backslash are refused by the document check whatever the allowlist says (%d forms)" % len(R8), not r8_out, r8_out)
R8C = {k: m for k, m in MT.items() if k.startswith("R8-3")}
r8c = [k for k, t in R8C.items() if not run(t)]
chk("R8-3: splitting, removing or re-wrapping a continuation fails against the real allowlist (the layout of a continuation is pinned; %d controls)" % len(R8C), not r8c, r8c)
chk("R8-2: a continuation keeps its backslash in the logical line, so an allowlist entry shows every join",
    any(" \\ " in e for e in ALLOW[None]) and all(e.count(" \\ ") == 0 for e in ALLOW["deploy-site"] + ALLOW["deploy-first-install"]))
LS = {
    "a \\": (True, set()), "a \\ ": (False, {"space-after-backslash"}), "a\\ b": (False, {"inner-backslash"}),
    "a \\\\": (False, {"inner-backslash"}), "# keep \\": (False, {"comment-backslash"}), "x # keep \\": (False, {"comment-backslash"}),
    "echo 'a \\": (False, set()), "echo \"a \\": (False, set()), "x#y \\": (True, set()), "echo 'a' \\": (True, set()),
    "s#a#b# \\": (True, set()), "": (False, set()),
}
ls_bad = [k for k, v in LS.items() if G.line_scan(k) != v]
chk("R8-2: line_scan follows bash continuation rules (%d cases)" % len(LS), not ls_bad, [(k, G.line_scan(k)) for k in ls_bad])
QP = {
    "echo 'a  b'": {"run"}, 'echo "a  b"': {"run"}, "echo 'a b' c   d": set(), "echo \"a\\\" b\"": {"backslash"},
    "echo 'a\\n'": set(), "echo 'a\\ b'": {"backslash"}, "echo 'a\\": {"backslash", "open"}, 'echo "a\\': {"backslash", "open"},
    "echo it's": {"open"}, "echo x # it's  ok": {"open", "run"}, "echo \\'a  b": set(), "printf '%s\\n' x": set(),
    "curl -w '%{http_code}\\n' x": set(), 'echo "a" "b"': set(), "echo 'a\\1'": {"backslash"},
}
qp_bad = [k for k, v in QP.items() if G.quote_problems(k) != v]
chk("R7-5: quote_problems scans like bash (%d cases)" % len(QP), not qp_bad, [(k, G.quote_problems(k)) for k in qp_bad])
chk("R7-5 control: a backslash plus a letter inside single quotes (the curl -w format) still passes", not run(DOC + fence("printf '%s\\n' x"), allow=allow_for(DOC + fence("printf '%s\\n' x"))))
r62_ord = [k for k in R62 if ("fence" in k or "second 4.4" in k) and order_ok(R62[k])]
chk("R6-2: order_ok counts every fence opener (backticks or tildes, any info string) and rejects a second fence of any kind", not r62_ord, r62_ord)
chk("R6-2: the six restore lines and the three backup lines are compared as full exact strings (extension changes fail order_ok too)",
    all(not order_ok(t) for k, t in R62.items() if k.startswith("R6-2 extension") or k.startswith("R6-2 a restore with options")) and G.RESTORES == WANT3 + WANT44)
chk("section 3 cites section 4.4 for the previous service worker", "section 4.4" in s3)
chk("no updater is started by hand in the document",
    "sensorlens_cameras_update.py --" not in DOC and "--force" not in DOC.replace("--force-", ""))
chk("no long dash in the document or the allowlist",
    not any(ch in (DOC + read(AL)) for ch in ("\u2013", "\u2014")))
chk("allowlist lint passes on the allowlist file (headers, format, docs/DEPLOY.md content, every other known document)",
    not G.lint_file(AL, REPO, CANON, EXC_ALL) and not G.lint_allowlist(ALLOW, CANON, EXC), G.lint_file(AL, REPO, CANON, EXC_ALL)[:3])
chk("the exceptions file passes the header and format lint", not G.lint_headers(EXC_PATH, REPO), G.lint_headers(EXC_PATH, REPO)[:3])
chk("control: a leading-space line and a line with runs of spaces outside quotes still pass",
    not run(DOC.replace("\nsudo nginx -t && sudo systemctl reload nginx", "\n    sudo   nginx -t  &&  sudo systemctl reload nginx", 1)))
chk("every lint exception is an allowlist entry and the list stays short (at most 12)", len(EXC) <= 12 and not [b for b in G.lint_allowlist(ALLOW, CANON, EXC) if "exception" in b[0]], len(EXC))


def plus(entry, scope=None):
    a = {k: list(v) for k, v in ALLOW.items()}
    a.setdefault(scope, []).append(entry)
    return a


LINT = {
    "x->/etc": ("echo x->/etc/nginx/sites-available/sensorlens", None),
    "printf x->": ("printf x->/etc/nginx/sites-available/sensorlens", None),
    "1<>": ("echo x 1<>/etc/nginx/sites-available/sensorlens", None),
    "<> alone": ("echo x <>web/i", None),
    ">file glued": ("echo x >web/i", None),
    "file> glued": ("echo x> web/i", None),
    "//etc": ("sort -o //etc/nginx/sites-available/sensorlens inbox", None),
    "// path in a copy": ("sudo cp a //var/lib/www/", None),
    "find -delete": ("find site -delete", None),
    "find -exec": ("find site -exec rm {} +", None),
    "sort -o": ("sort -o web/i inbox", None),
    "sort -ro": ("sort -ro web/i inbox", None),
    "dot sourcing": (". ./x.sh", None),
    "dot sourcing after &&": ("true && . ./x.sh", None),
    "source": ("source ./x.sh", None),
    "python2 -c": ("python2 -c 'print(1)'", None),
    "python3 -c": ("python3 -c 'print(1)'", None),
    "python3.12": ("python3.12 x.py", None),
    "xargs": ("ls | xargs cp", None),
    "eval": ("eval x", None),
    "exec": ("exec x", None),
    "bash -c": ("bash -c 'x'", None),
    "sh -lc": ("sh -lc 'x'", None),
    "command substitution": ("echo $(x)", None),
    "rsync in the document scope": ("sudo rsync -a x y", None),
    "rsync with the exclude pair in first-install": (SHARED, "deploy-first-install"),
    "exclude pair outside deploy-site": (SHARED.replace("rsync -a ", "rsync -a --exclude='/lenses.json' ", 1), None),
    "--ignore-existing in the document scope": (FIRST, None),
    "--ignore-existing in deploy-site": (FIRST, "deploy-site"),
    "systemctl start of another unit": ("sudo systemctl start nginx", None),
    "recovery with --force": ("sudo systemctl start sensorlens-cameras.service --force", None),
    "--once": ("sudo x --once", None),
    "updater name": ("sudo cp x <INSTALL_DIR>/sensorlens_update.py", None),
    "conta-foto": ("x conta-foto.py", None),
    "site/ copy": ("sudo cp site/sw.js <DOCROOT>/obiettivi/sw.js", None),
    "rollback restore from the repo": ("sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js ; true", None),
    "a restore line repeated": (WANT3[0], None),
    "a restore of another file": ("sudo cp -p <DOCROOT>/obiettivi/privacy-cookie.v<prev>.html <DOCROOT>/obiettivi/privacy-cookie.html", None),
    "an unknown scope header": ("x", "deploy-other"),
    "R6-2 cp -p from BACKUP_DIR": ("sudo cp -p <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 cp -p from a relative path": ("sudo cp -p ./lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 cp -p -L out of the docroot": ("sudo cp -p -L <DOCROOT>/obiettivi/lenses.json /tmp/x", None),
    "R6-2 cp -a from BACKUP_DIR": ("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 cp -p --target-directory": ("sudo cp -p --target-directory=<DOCROOT>/obiettivi x", None),
    "R6-2 mv": ("sudo mv <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 install": ("sudo install -m 644 <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 tee": ("cat x | sudo tee <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 dd": ("sudo dd if=x of=<DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 rsync from BACKUP_DIR": ("sudo rsync -a <BACKUP_DIR>/ <DOCROOT>/obiettivi/", None),
    "R6-2 ln": ("sudo ln -sf <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 rm in the docroot": ("sudo rm -rf <DOCROOT>/obiettivi/lens-img", None),
    "R6-2 sed -i in the docroot": ("sudo sed -i s/a/b/ <DOCROOT>/obiettivi/index.html", None),
    "R6-2 curl -o into the docroot": ("sudo curl -o <DOCROOT>/obiettivi/lenses.json https://x", None),
    "R6-2 a restore with another source extension": ("sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.html <DOCROOT>/obiettivi/sw.js", None),
    "R6-2 a restore with another destination extension": ("sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.js <DOCROOT>/obiettivi/index.html", None),
    "R6-2 a FILE_OPS line in a block scope": (G.BACKUPS[0], "deploy-site"),
    "R6-2 a backup line repeated": (G.BACKUPS[0], None),
    "R7-2 cat with a spaced redirection": ("cat x > <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 printf with a redirection": ("printf '%s\\n' x > <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 awk with a redirection": ("awk 'BEGIN{print 1}' > <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 /bin/cp": ("sudo /bin/cp -a /tmp/x <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 /usr/bin/install": ("sudo /usr/bin/install -m 644 /tmp/x <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 c backslash p": ("sudo c\\p -a /tmp/x <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 a variable holding the docroot": ("TARGET=<DOCROOT>/obiettivi", None),
    "R7-2 cd into the docroot": ("cd <DOCROOT>/obiettivi", None),
    "R7-2 a literal /srv path": ("sudo cp -a /tmp/x /srv/sensorlens/obiettivi/lenses.json", None),
    "R7-2 a lowercase placeholder": ("sudo install -m 644 /tmp/x <docroot>/obiettivi/lenses.json", None),
    "R7-2 a /var/www path with a redirection": ("echo x >/var/www/html/index.html", None),
    "R7-2 a mixed case placeholder with a variable": ("D=<DocRoot>/x", None),
    "a fourth rollback restore": ("sudo cp -p <DOCROOT>/obiettivi/privacy.v<prev>.html <DOCROOT>/obiettivi/privacy-cookie.html", None),
}
lint_missed = [k for k, (e, sc) in LINT.items() if not G.lint_allowlist(plus(e, sc), CANON, EXC)]
lint_missed += ["(as an exception) " + k for k, (e, sc) in LINT.items()
                if k.startswith(("R6-2", "R7-2")) and not G.lint_allowlist(plus(e, sc), CANON, EXC | {e})]
chk("the allowlist lint rejects every dangerous or risky entry (%d cases)" % len(LINT), not lint_missed, lint_missed)
a2 = {k: list(v) for k, v in ALLOW.items()}
a2[None].remove(WANT3[0])
a3 = {k: list(v) for k, v in ALLOW.items()}
a3["deploy-site"].remove(SHARED)
a4 = {k: list(v) for k, v in ALLOW.items()}
a4[None].append(SHARED)
chk("the lint rejects a missing rollback line, a missing canonical line and a canonical line allowed outside its block",
    bool(G.lint_allowlist(a2, CANON, EXC)) and bool(G.lint_allowlist(a3, CANON, EXC)) and bool(G.lint_allowlist(a4, CANON, EXC)))
a5 = {k: [e for e in v if e != "python3 scripts/set-site-url.py https://<SERVER_NAME>/ # your public URL (see README)"] for k, v in ALLOW.items()}
chk("a lint exception that is no longer an allowlist entry is reported (the lists stay in step)",
    any("exception" in b[0] for b in G.lint_allowlist(a5, CANON, EXC)))
SMUGGLED = "echo x->/etc/nginx/sites-available/sensorlens"
chk("a smuggled line that a reviewer allowlisted passes the pin but the allowlist lint fails it (the second guard)",
    not run(DOC + fence(SMUGGLED), allow=allow_for(DOC + fence(SMUGGLED)))
    and bool(G.lint_allowlist(allow_for(DOC + fence(SMUGGLED)), CANON, EXC)))

def _al_text():
    return read(AL)


def _doc_with_allow(entries):
    return {k: list(v) for k, v in entries.items()}


sw1 = {k: list(v) for k, v in ALLOW.items()}
sw1[None][10], sw1[None][11] = sw1[None][11], sw1[None][10]
dup1 = {k: list(v) for k, v in ALLOW.items()}
dup1[None].insert(5, dup1[None][5])
del1 = {k: list(v) for k, v in ALLOW.items()}
del del1[None][7]
chk("an allowlist with two entries swapped, one entry repeated or one entry missing fails the pin on the real document",
    bool(run(DOC, allow=sw1)) and bool(run(DOC, allow=dup1)) and bool(run(DOC, allow=del1)))
chk("the allowlist and exceptions files refuse U+1680 and every other non-ASCII whitespace, control and format character",
    bool(G.allowlist_problems(_al_text() + "+ a\u1680b\n")) and bool(G.allowlist_problems(_al_text() + "+ a\u00a0b\n"))
    and bool(G.allowlist_problems(_al_text() + "+ a\tb\n")) and bool(G.allowlist_problems(_al_text() + "+ a\r\n"))
    and not G.allowlist_problems(_al_text()) and not G.allowlist_problems(read(EXC_PATH)))
with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8", newline="") as _t:
    _t.write(_al_text() + "+ x\u1680y\n")
    _bad_al = _t.name
try:
    G.load_allow(_bad_al, "docs/DEPLOY.md")
    _refused = False
except AssertionError:
    _refused = True
finally:
    os.unlink(_bad_al)
chk("load_allow refuses an allowlist file that holds U+1680", _refused)
BADWS = [chr(c) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and G.is_bad_char(chr(c))]
chk("every code point that str.split() would drop (c.isspace()) other than ASCII space and LF is classed as a bad character (%d code points checked, %d bad)" % (0x110000, len(BADWS)),
    all(G.is_bad_char(chr(c)) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and chr(c).isspace() and chr(c) not in " \n")
    and all(G.is_bad_char(chr(c)) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and __import__("unicodedata").category(chr(c)) == "Zs" and chr(c) != " "))
sweep_missed = []
for ch in BADWS:
    if not run(DOC + "\n" + ch + "\n"):
        sweep_missed.append(("line of only", hex(ord(ch))))
    if not run(DOC.replace("sudo systemctl daemon-reload", "sudo" + ch + "systemctl daemon-reload", 1)):
        sweep_missed.append(("replacing a space", hex(ord(ch))))
chk("sweep: a line of only that character, and that character replacing a space of an allowlisted command, both fail for every one of the %d bad code points" % len(BADWS),
    not sweep_missed, sweep_missed[:5])
import shutil
ROOT = tempfile.mkdtemp()
os.makedirs(ROOT + "/docs")
OTHER = "# Other\n\nA note.\n"
for _n, _t in (("DEPLOY.md", DOC), ("other.md", OTHER)):
    with open(ROOT + "/docs/" + _n, "w", encoding="utf-8", newline="") as _f:
        _f.write(_t)
COMB = ROOT + "/allow.txt"
with open(COMB, "w", encoding="utf-8", newline="") as _f:
    _f.write(read(AL) + "\n[docs/other.md]\n+ # Other\n+ A note.\n")
OTH = G.load_allow(COMB, "docs/other.md")
DOCS2 = G.DOCS + ["docs/other.md"]
chk("R6-4: a document reads only its own sections: DEPLOY.md ignores [docs/other.md], other.md ignores the DEPLOY.md headers",
    G.load_allow(COMB, "docs/DEPLOY.md") == ALLOW and OTH == {None: ["# Other", "A note."]}
    and not G.check(ROOT + "/docs/DEPLOY.md", "docs/DEPLOY.md", G.load_allow(COMB, "docs/DEPLOY.md"), CANON)
    and not G.check(ROOT + "/docs/other.md", "docs/other.md", OTH))
chk("R6-4: a document whose section is missing fails (unknown documents are ignored, not trusted)",
    bool(G.check(ROOT + "/docs/other.md", "docs/other.md", G.load_allow(AL, "docs/other.md"))))
with open(ROOT + "/docs/other.md", "w", encoding="utf-8", newline="") as _f:
    _f.write(OTHER + "An extra line.\n")
chk("R6-4: an extra or edited line in the second document fails against its own section",
    bool(G.check(ROOT + "/docs/other.md", "docs/other.md", OTH)))
chk("R6-4: lint_file passes on the combined file when the second document is in DOCS and exists",
    not G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2), G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2)[:3])


def _hdr(extra, docs=DOCS2, root=ROOT, base=None):
    with open(ROOT + "/h.txt", "w", encoding="utf-8", newline="") as _f:
        _f.write((base if base is not None else read(AL)) + extra)
    return G.lint_headers(ROOT + "/h.txt", root, docs)


HDR = {
    "a header naming a document that is not in DOCS": ("\n[docs/nope.md]\n+ x\n", G.DOCS),
    "a header naming a file that does not exist": ("\n[docs/ghost.md]\n+ x\n", DOCS2 + ["docs/ghost.md"]),
    "a typo in a block name": ("\n[docs/DEPLOY.md#deploy-sit]\n+ x\n", DOCS2),
    "a block of a document that has none": ("\n[docs/other.md#deploy-site]\n+ x\n", DOCS2),
    "an empty block name": ("\n[docs/DEPLOY.md#]\n+ x\n", DOCS2),
    "a repeated header": ("\n[docs/DEPLOY.md#deploy-site]\n+ x\n", DOCS2),
    "a typo in the document name": ("\n[docs/DEPLOY.mdd]\n+ x\n", DOCS2),
    "an entry written with a leading space": ("\n[docs/other.md]\n + x\n", DOCS2),
    "an entry written without the space": ("\n[docs/other.md]\n+x\n", DOCS2),
    "an empty entry": ("\n[docs/other.md]\n+ \n", DOCS2),
    "free text in the file": ("\n[docs/other.md]\nnote\n", DOCS2),
}
hdr_missed = [k for k, (x, d) in HDR.items() if not _hdr(x, d)]
with open(ROOT + "/h2.txt", "w", encoding="utf-8", newline="") as _f:
    _f.write("+ x\n[docs/DEPLOY.md]\n")
hdr_missed += [] if G.lint_headers(ROOT + "/h2.txt", ROOT, DOCS2) else ["an entry before any header"]
chk("R6-4: lint_headers rejects %d wrong headers or lines (unknown document, missing file, block typo, repeated header, stray text, entry before a header)" % (len(HDR) + 1),
    not hdr_missed, hdr_missed)
os.remove(ROOT + "/docs/other.md")
chk("R6-4: a header whose file was removed fails the lint", bool(G.lint_headers(COMB, ROOT, DOCS2)))
with open(ROOT + "/docs/other.md", "w", encoding="utf-8", newline="") as _f:
    _f.write(OTHER)
with open(COMB, "a", encoding="utf-8", newline="") as _f:
    _f.write("+ sudo cp -p ./x <DOCROOT>/obiettivi/y\n+ echo x->/etc/nginx/sites-available/sensorlens\n")
chk("R6-4: the risky-shape and file-operation rules also run on the entries of every other known document",
    len(G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2)) >= 2, G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2)[:3])
OPLINE = "sudo cp -p <DOCROOT>/a.txt <DOCROOT>/b.txt"
OPLINE2 = "sudo cp -p <DOCROOT>/c.txt <DOCROOT>/d.txt"


def _comb(entries, exc_extra=""):
    with open(ROOT + "/c2.txt", "w", encoding="utf-8", newline="") as _f:
        _f.write(read(AL) + "\n[docs/other.md]\n+ # Other\n+ A note.\n" + "".join("+ " + e + "\n" for e in entries))
    return ROOT + "/c2.txt"


def _lf(entries, fo=None, exc=None):
    old = dict(G.FILE_OPS)
    if fo is not None:
        G.FILE_OPS["docs/other.md"] = fo
    try:
        return G.lint_file(_comb(entries), ROOT, CANON, exc if exc is not None else EXC_ALL, DOCS2)
    finally:
        G.FILE_OPS.clear()
        G.FILE_OPS.update(old)


chk("R7-3: FILE_OPS is per document: a second document's own list passes, and does not touch the DEPLOY.md list",
    not _lf([OPLINE], [OPLINE]) and not _lf([OPLINE, OPLINE2], [OPLINE, OPLINE2]), _lf([OPLINE], [OPLINE])[:2])
r73 = {
    "the line is in no FILE_OPS list": bool(_lf([OPLINE])),
    "the second document lists it but the entry is missing": bool(_lf([], [OPLINE])),
    "two lines swapped against the list": bool(_lf([OPLINE2, OPLINE], [OPLINE, OPLINE2])),
    "a line repeated": bool(_lf([OPLINE, OPLINE], [OPLINE])),
    "an extra file operation line of the second document": bool(_lf([OPLINE, OPLINE2], [OPLINE])),
}
chk("R7-3: the second document's FILE_OPS list is exact, ordered and counted (%d cases)" % len(r73), all(r73.values()), [k for k, v in r73.items() if not v])
SHAPE = "python3 other.py"
exc_ok = {"docs/DEPLOY.md": EXC, "docs/other.md": {SHAPE}}
exc_bad1 = {"docs/DEPLOY.md": EXC, "docs/other.md": {"python3 ghost.py"}}
exc_bad2 = {"docs/DEPLOY.md": EXC | {SHAPE}, "docs/other.md": set()}
exc_bad3 = {"docs/DEPLOY.md": EXC, "docs/ghost.md": {SHAPE}}
chk("R7-3: exceptions are per document: an exception of the second document passes for it, one that is an entry of another document or of none fails, a document that is not in DOCS fails",
    not _lf([SHAPE], [], exc_ok) and bool(_lf([SHAPE], [], {"docs/DEPLOY.md": EXC})) and bool(_lf([SHAPE], [], exc_bad1))
    and bool(_lf([SHAPE], [], exc_bad2)) and bool(_lf([SHAPE], [], exc_bad3)))
with open(ROOT + "/e.txt", "w", encoding="utf-8", newline="") as _f:
    _f.write("[docs/DEPLOY.md]\n+ x\n[docs/other.md]\n+ y\n[docs/ghost.md]\n+ z\n")
chk("R7-3: load_exceptions returns one set per document and lint_headers flags a header of an unknown document",
    G.load_exceptions(ROOT + "/e.txt") == {"docs/DEPLOY.md": {"x"}, "docs/other.md": {"y"}, "docs/ghost.md": {"z"}}
    and any("not in the known DOCS" in b[0] for b in G.lint_headers(ROOT + "/e.txt", ROOT, DOCS2)))
shutil.rmtree(ROOT)
print("allowlist entries: doc %d | site block %d | first-install block %d" % (
    len(ALLOW[None]), len(ALLOW["deploy-site"]), len(ALLOW["deploy-first-install"])))
print("%d failure(s)" % len(FAILS))
sys.exit(1 if FAILS else 0)
`````

## Appendix E. scripts/check-live-catalogue.py and its tests (specification; the executor writes them, R1-7, R1-20, R2-2)

Stdlib only. Usage: python3 scripts/check-live-catalogue.py snapshot <base-url> > before.json ; python3 scripts/check-live-catalogue.py compare before.json after.json. The base URL is the site root (files at <base-url>/lenses.json, /fotocamere.json, /update-status.json, GET only, no writes, a timeout of 20 s, no redirects to another host).

snapshot prints JSON with exactly these fields (dotted paths are read from the document; a missing path is stored as null) and exits 2 on a failed request or invalid JSON:
- lenses.json: updated_at, count, len (the length of the lenses array).
- fotocamere.json: updated_at, count, len (the length of the cameras array).
- update-status.json: catalog.updated_at, catalog.count, photos.updated_at, photos.count, resolving_power.updated_at, resolving_power.match (resolving_power.matched when it is not null, otherwise resolving_power.last_match.matched), cameras.updated_at, cameras.count, cameras_photos.updated_at, cameras_photos.count, camera_specs.updated_at. (There is no top-level count in this file.)

compare before.json after.json exits 0 when no field went backward and 1 when any did, printing one line per failure ("FAIL <field>: <before> -> <after>"). Every field has exactly one class, and the class fixes its direction (R2-2):
- Class S, monotonic stamp: lenses.updated_at, fotocamere.updated_at, catalog.updated_at, photos.updated_at, cameras.updated_at, cameras_photos.updated_at, camera_specs.updated_at. Before null or missing: skipped (nothing to protect). Before set and after null or missing: FAIL. Both set: parsed like Date.parse (an ISO stamp with an offset, or a date-only stamp meaning UTC midnight); after older than before: FAIL; a value that does not parse, on either side: FAIL.
- Class O, optional stamp: resolving_power.updated_at only. Compared only when BOTH sides are non-null (then older fails, and a value that does not parse fails); null or missing on either side is skipped. Reason: the server itself writes null here while the next match is pending (state "awaiting", the live document of 15:37), so null after is a normal live state, not a sign of an overwrite. The resolving power data stays protected by resolving_power.match, which is class C.
- Class C, monotonic count: lenses.count, lenses.len, fotocamere.count, fotocamere.len, catalog.count, photos.count, cameras.count, cameras_photos.count, resolving_power.match. Before null or missing: skipped. Before set and after null or missing: FAIL. After smaller: FAIL. A value that is not an integer, on either side: FAIL. resolving_power.match passes when the value is equal or larger, whichever of its two source fields held it before and after.

Direction table for the two fixtures (S, O, C as above; "skip" means the rule skips the field; "pass" and "FAIL" are the field results):

| Field | Class | Repo (ddb62d3) | Live (15:37) | repo then live | live then repo |
|---|---|---|---|---|---|
| lenses.updated_at | S | 2026-11-10 | 2026-12-14T12:27:49+01:00 | pass | FAIL (older) |
| lenses.count, lenses.len | C | 1823 | 1832 | pass | FAIL (smaller) |
| fotocamere.updated_at | S | 2026-11-18T17:37:45+01:00 | 2026-12-15T04:07:20+01:00 | pass | FAIL (older) |
| fotocamere.count, fotocamere.len | C | 312 | 313 | pass | FAIL (smaller) |
| catalog.updated_at | S | 2026-11-10T00:00:00+01:00 | 2026-12-14T12:27:49+01:00 | pass | FAIL (older) |
| catalog.count | C | 1823 | 1832 | pass | FAIL (smaller) |
| photos.updated_at | S | null | 2026-12-14T12:32:04+01:00 | skip | FAIL (set then null: the hazard) |
| photos.count | C | 18 | 1825 | pass | FAIL (smaller) |
| resolving_power.updated_at | O | 2026-11-13 | null | skip | skip |
| resolving_power.match | C | 64 (matched) | 64 (last_match.matched) | pass | pass |
| cameras.updated_at | S | missing | 2026-12-15T04:07:20+01:00 | skip | FAIL (set then missing) |
| cameras.count | C | missing | 313 | skip | FAIL (set then missing) |
| cameras_photos.updated_at | S | missing | 2026-12-15T04:07:27+01:00 | skip | FAIL (set then missing) |
| cameras_photos.count | C | missing | 312 | skip | FAIL (set then missing) |
| camera_specs.updated_at | S | missing | 2026-11-18 | skip | FAIL (set then missing) |

So "repo shape before, live after" exits 0, and "live before, repo shape after" (the repository's older catalogues copied over the live ones) exits 1 with 15 lines (lenses 3, fotocamere 3, catalog 2, photos 2, cameras 2, cameras_photos 2, camera_specs 1), including photos.updated_at. The lead checked both directions with a 40-line reference of these rules on the two fixtures: repo then live gives no failure, live then repo gives these 15.

Tests (tests/deploy/test_deploy_safety.py part (c), with a local http.server for snapshot):
- Fixture 1, verbatim, recorded from https://www.sensorlens.it/update-status.json on 2026-12-15 15:37 (Europe/Rome): tests/deploy/fixtures/live-update-status-2026-12-15.json, content below. Fixtures for lenses.json and fotocamere.json are generated by the test with these live values: lenses updated_at 2026-12-14T12:27:49+01:00 count 1832, cameras updated_at 2026-12-15T04:07:20+01:00 count 313 (arrays of that length).
- Fixture 2, the repo shape at ddb62d3 (site/update-status.json, site/lenses.json and site/fotocamere.json of that commit): catalog.updated_at 2026-11-10T00:00:00+01:00, catalog.count 1823, photos.updated_at null, photos.count 18, resolving_power.updated_at 2026-11-13, resolving_power.matched 64 and no last_match, no cameras, cameras_photos or camera_specs blocks, lenses updated_at 2026-11-10 count 1823, fotocamere updated_at 2026-11-18T17:37:45+01:00 count 312 (arrays of those lengths).
- Cases: live vs live passes; a newer stamp passes; for EACH class S field, an older stamp fails and set then null fails and set then missing fails; for EACH class C field, a smaller value fails and set then missing fails; null before is skipped for S and C; resolving_power.updated_at (class O): set then null passes, null then set passes, both set and older fails, both set and newer passes; resolving_power.match passes when it moves from matched to last_match.matched with the same value and fails when it falls; an unparsable stamp fails; repo shape before and live after PASSES (exit 0, no line); the hazard, live before and repo shape after, FAILS with exactly the 15 lines of the table, among them photos.updated_at (set then null) and cameras.count (set then missing); snapshot against the local server returns the fixture values; a 404 gives exit 2.

Fixture 1 content:

````json
{
 "catalog": {
  "updated_at": "2026-12-14T12:27:49+01:00",
  "count": 1832,
  "state": "ok"
 },
 "photos": {
  "updated_at": "2026-12-14T12:32:04+01:00",
  "count": 1825,
  "state": "ok"
 },
 "resolving_power": {
  "updated_at": null,
  "version": null,
  "matched": null,
  "state": "awaiting",
  "last_match": {
   "at": "2026-12-14T12:32:04+01:00",
   "matched": 64,
   "unmatched": 1768,
   "rp_version": "1.0.0"
  },
  "last_source_check": "2026-12-14T05:00:04+01:00",
  "pending_candidates": 40,
  "pending_safe_fuji": 0,
  "check_exit": 0
 },
 "last_run": {
  "at": "2026-12-14T12:32:04+01:00",
  "ok": true,
  "error": null,
  "kind": "catalog"
 },
 "cameras": {
  "updated_at": "2026-12-15T04:07:20+01:00",
  "count": 313,
  "with_data": 302,
  "other_format": 1,
  "without_data": 10,
  "state": "ok"
 },
 "camera_specs": {
  "updated_at": "2026-11-18",
  "version": "1.2.0",
  "models": 314
 },
 "cameras_photos": {
  "updated_at": "2026-12-15T04:07:27+01:00",
  "count": 312,
  "state": "partial"
 }
}
````
