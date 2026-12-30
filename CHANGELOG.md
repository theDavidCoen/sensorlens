# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Internal names (v9e, v9g, v9i, ...) are kept in parentheses for reference.

## [Unreleased]

## [2.7.0] - 2026-12-30

### Added

- Home tester card for the Android app closed test, with a click-only link to the Google Group. The card stays hidden inside the installed Android app.

### Changed

- Page version 2.7.0. Service worker cache `sensorlens-v2-9`. Android app versionName 2.7.0 (versionCode unchanged). User agent `SensorLensApp/2.7.0`.

## [2.6.1] - 2026-12-30

### Changed

- The Guida alle Pose tile and the privacy page link open the Nextcloud share page instead of a direct PDF download URL, so mobile browsers show the file instead of a blank download screen.
- Page version 2.6.1. Service worker cache `sensorlens-v2-8`. Android app versionName 2.6.1 (versionCode unchanged). User agent `SensorLensApp/2.6.1`.

## [2.6.0] - 2026-12-28

### Added

- The phone Guida tab shows two tiles under the 5 schede: Mini-quiz on the left and Guida alle Pose on the right. Scarica is a click-only link to the colour PDF on Nextcloud.

### Changed

- Page version 2.6.0. Service worker cache `sensorlens-v2-7`. Android app versionName 2.6.0, versionCode 5, user agent `SensorLensApp/2.6.0`.
- Privacy page: the Nextcloud download link is listed with the other click-only outbound links.

## [2.5.0] - 2026-12-16

### Added

- Standalone Android app, package `it.sensorlens.app`, versionCode 4. It shows the bundled site in the system WebView and works offline. A kit stored by the previous Chrome packaging is not migrated. Backup import reads the chosen file in the app, because the WebView keeps content access off.

### Changed

- Page version 2.5.0. Service worker cache `sensorlens-v2-6`.
- Privacy page: one paragraph on what the Android app requests and what the server log keeps.
- Play packaging notes move from the Trusted Web Activity checklist to the Android app runbook.

## [2.4.0] - 2026-12-15

### Added

- The Result page has one card, Acquisto e wishlist, with a Wishlist control and a Cerca su RCE link for the chosen lens and the chosen body.
- Camera bodies appear in their own sections of the kit and the wishlist, above the lenses. The body sheet has the same actions as a lens sheet.
- Camera bodies are stored in their own localStorage key `sensorlens.v2.bodies` (owned and wishlist ids only). The key is written only when a list is not empty. A backup file includes that document last, and only then.
- `scripts/check-live-catalogue.py` reads catalogue stamps and counts, and fails when a stamp or a count goes backward.
- A deploy guard pins every line of `docs/DEPLOY.md` so a command cannot be added without an allowlist change.

### Changed

- `docs/DEPLOY.md` no longer tells an operator to copy the whole site tree, the catalogues, the photo folders or `.well-known` over the live server. A rollback to 2.3.0 restores `sw.js` first (section 4.4).
- The body sheet says Cerca su RCE, and the price reads RCE oggi. Elimina on the active body card removes that body from the owned list and clears it as the active body.
- The Result page no longer shows the mount card or the format card.

### Fixed

- The deploy notes could overwrite the live catalogue, the status file, the photo folders and `.well-known`.

## [2.3.0] - 2026-12-08

Phone QA. `site/index.html` sha256 `efba6347271ee77e1b2a3a383d82fc1f51af7496eddfb36a1afe7ea5e7db2d65`, `site/sw.js` sha256 `fb3d4c7eb628f70218b1b8177f0e34b1e551b23c56fff285d591dabc6698d37b` (cache `sensorlens-v2-4`). The desktop page and the calculation engine are unchanged.

### Added

- A share sheet for Si parte and the end of the mini quiz. It can copy text, copy the recap image, or hand the image to other apps. The image has no link.

### Changed

- The calculator asks for the camera or the format at step 2, then commits that subject only when you open the result. The remembered camera and a format-only replay stay independent.
- Back moves one visible step at a time. Opening Calcola from another tab starts at step 1. A guide card opens step 2, and back returns to that card.
- The tab bar uses `--sl2-nav-row: 72px` plus the safe-area inset. The inset candidate for a real device is not chosen yet. Step 2, the result, the quiz and the success screen hide the bar.
- Cosa porto oggi shows the equivalent focal length and blur on a different mount, with one Attacco diverso badge, and it will not start while a mismatched lens is selected.
- A camera in Esplora opens a sheet with Imposta come corpo and, when the catalogue has a link, Cerca su RCE.
- L'ho comprato, adding a lens to the kit, and Ce l'ho già open a full-screen note, then return to Corredo.
- Share text uses Scarica SensorLens and https://www.sensorlens.it/. No Play Store placeholder remains.

### Removed

- Saved calculations, saved guide cards, and the Provalo nel calcolatore button. Values already stored on the device are left in place and are not shown. New backups omit them.
- The temporary screen readout. `?debug=insets` and a long-press on the About version line no longer open it.

### Fixed

- The About sheet rows for the GitHub repository and the privacy page are one line again: an icon, the title above the subtitle, and a chevron on the right, in the app colors, with no underline. Light and dark both use those colors.
- The share sheet preview is a data URL image. The page policy allows `data:` images and blocks `blob:` images, so the card was a broken image on a phone even though copy and share still worked. Si parte and the mini quiz both use it.
- Esplora Corpi uses the same card, chip row, format tiles and bottom sheet as Obiettivi. The sheet keeps Imposta come corpo and adds Compra su RCE with the price range. A body is not added to the kit lists.
- The success page is a full-screen purple page with a short entrance animation, the site purple, and Torna al corredo. It still closes on its own after a few seconds.
- Calcola step 1 suggestions stay inside the step card. Long names ellipsize, and the rows use the same inset as the search field.
- Calcola search looks through the whole lens catalogue. It ignores the remembered body and the Esplora chips. A number on its own still matches focal length.
- Step 2 opens with nothing selected, so Vedi il risultato stays off until a camera or a format is chosen. A quick-recall card offers the remembered camera, or the camera or format from Ripeti l'ultimo calcolo. An incompatible mount keeps that card and shows it disabled, with Attacco diverso. The camera is saved only when the result opens.
- Corredo can remove the active body with Elimina, the same kind of action as Rimuovi on a lens. That clears the saved body and the screens that name it.
- Copertura focale with no owned lenses shows Aggiungi un obiettivo per vedere la copertura instead of a filled middle and a gap count. The bar reads the owned lenses and the current body's crop, not the wishlist or EXIF matches.
- Esplora Corpi chips are one per brand in the body catalogue, in alphabetical order, with none selected from the active body. The format tiles list every sensor format in that catalogue, largest diagonal first, including medium format. Their counts follow the whole catalogue, or the selected brand, and the heading no longer says su plus the body name.
- The result share says what the lens equals on full frame, with the same rounding as the result, then Scarica SensorLens and the site link. A lens result starts with L'obiettivo. A result with no lens starts with La focale. A format-only result names the format.
- Step 2 lists the cameras that can take the chosen lens, including the same lens on another mount. Search and the mount chips filter that list. A search that only hits other mounts says which mount the lens is, once. Attacco diverso stays on the recall card.
- Tutti i preset opens the full list in a sheet. The four home cards stay, and a tap there selects the preset the same way.
- Dark mode keeps text and control borders at WCAG AA. Filter chips, focal bands, and the EXIF steps no longer put light text on a white tile.
- Calcola step 1 can set millimetres and an aperture with no lens. Imposta mm e diaframma opens the focal ring and the aperture barrel in the step card. A number in the search offers the same panel, and a preset fills both rings. A zoom preset keeps its range and leaves the focal ring on the long end. The result, the share sentence and Ripeti keep that aperture.
- Moving either ring updates the value in place. The page no longer jumps when the ring snaps, because that snap does not rebuild the screen or focus an element in a way that scrolls.
- A zoom with no catalogue lens keeps its range on the result heading and on Ripeti l'ultimo calcolo. Viaggio reads 24-70 mm f/2,8 and Sport reads 70-200 mm f/2,8, the same as step 2, the equivalent focal and the share sentence. A prime still shows one focal length.
- Step 2 drops a camera once a mount chip or a search hides it. The format tile turns off and Vedi il risultato stays disabled. A camera that is still in the list stays selected.
- A bare focal or a range in the search opens the millimetre panel instead of reusing an earlier f-number. After Ritratto, 35 and 24-70 stay on the panel, and 24-70 keeps its range. The panel uses f/1,8 when the typed text has no aperture. 85 f/1.4, 85 f/1.8 and 85 f/1,8 still open step 2, and 85 1.8 still opens the panel with both values.
- Usa A1 after a mount chip or a camera search clears that filter and selects the remembered body. The row, the format tile, and Vedi il risultato come on. Changing the chip or the search still drops a body that the new filter hides.
- The suggestion row uses the same fresh aperture as the search arrow. After Ritratto, the row for 35 and for 24-70 opens at f/1,8, and Avanti keeps the 24-70 range.
- Changing only the aperture on a typed range keeps both focal ends. 24-70 stays 24-70 mm when the aperture field or the aperture ring moves. A focal edit still collapses the range.

## [2.2.0] - 2026-12-04

Minor release. `site/index.html` sha256 `cba6ca11518991fd8cf04da28a8dfb3e1b3465478bb816b54fbb6dde411684ae`, `site/sw.js` sha256 `204c090a561e50bc791a24eee722c2f1cce6f6703578fcb7b888e4b0174b12be` (cache `sensorlens-v2-3`). The desktop page and the calculation engine are unchanged.

### Added

- Esplora can search camera bodies. An Obiettivi / Corpi switch, filters for mount, brand, and sensor format, and a body card that sets that camera as the current one.

### Changed

- The phone shell is a fixed `100dvh` column with one scroller. The tab bar is a sibling at the bottom, with safe-area padding in the bar, so it stays at the viewport bottom when the browser chrome changes height.
- Filtri Azzera, for lenses and for bodies, clears the open sheet in place. Chips turn off, the count updates, a toast says "Filtri azzerati", and the button is disabled when there is nothing to clear. Clearing lenses also drops the mount that follows the body.
- "Provalo nel calcolatore" opens Calcola prefilled for that card, and back returns to the card. On a full-frame body the crop and blur cards compare full frame with APS-C 1,5×, and the crop step keeps a space before the factor.
- Guide steps have about 16 px above Approfondisci, a chevron that rotates, a pressed state, and `aria-expanded`.
- "Cosa porto oggi?" and the other icon-and-label buttons center the icon with the label.
- README describes the current app: the classic page and `html.sl2`, the calculator, Corredo and kits by mount, Borsa, Esplora, Guida with Approfondisci, the quiz, the EXIF summary, the wishlist, saved calculations, sharing, backup, the light and dark theme, and the About sheet. It also covers privacy, PWA install, the build, the tests, and versioning. The older build chain stays in `src/README.md`.
- `site/privacy-cookie.html` describes the nginx combined access log (IP address, time, request line, status, bytes, referer, and user agent). A request through Cloudflare may be logged with the edge address. The origin behind nginx logs the proxy address, path, time, status, and size, not the user agent. Cloudflare is named as the DNS and CDN in front of the site.
- The used-price target row ("Target usato", the euro field, and target badges or lists) is hidden. `FEATURES.priceTargets` is false. Stored targets stay in `sensorlens.v2.extra`. A backup includes those targets, saved calculations, and the day streak, and import restores them. A file that omits one of those keys leaves the value already on the device. The RCE price line stays on the wishlist card.
- Guida cards can be saved from the bookmark in the header. The choice is stored in `sensorlens.v2.extra`, listed under Salvate, and included in the backup as `savedGuides`.
- Share buttons work without a secure context. They use the system share sheet when it exists, then the clipboard, then a hidden text field. A cancelled share stays quiet. A successful copy shows "Copiato negli appunti". If nothing can copy, a sheet shows the text so it can be selected.

### Fixed

- The tab bar no longer moves or leaves a white strip when the browser chrome changes height while scrolling.
- The crop step no longer glues "per" to the factor (`per1,00×`).
- In format-only mode, Avanti stays disabled when the lens mount does not fit that sensor, and the step shows "Obiettivo con attacco diverso".
- A second boot of the same unreadable document does not write another copy. IndexedDB recovery still does not overwrite `sensorlens.v2` when that copy failed.
- A backup imported into empty storage restores price targets, saved calculations, and the day streak. Values that fail the same checks as the on-device store are left out. Duplicate saved guide ids are stored once.
- Sheets are dialogs. Focus moves into the panel, Escape closes the sheet, and focus returns to the control that opened it.
- The hidden copy field returns focus to the control that was active.

## [2.1.0] - 2026-12-04

Phone QA on the same page. `site/index.html` sha256 `cd9dcb4ff392580b83e73577fe9eecb3e5c544881659a66e5e55839d4f8785f3`, `site/sw.js` sha256 `4dd3fa66c7785e69c35aceeec9bd4e5323837c3be3fbeea51114bacced39eca8` (cache `sensorlens-v2-2`). The desktop page, the calculation engine, and the frozen 0.17.0 input are unchanged.

### Added

- Home header wishlist control (heart, optional count) that opens Corredo on the wishlist. The streak chip is gone.
- Preset cards stay on step 1 until Avanti. Avanti is the only control that moves on.
- Home search lists exact focal matches first and can expand with "Vedi tutti".
- "Cosa porto oggi?" on Corredo. The bag accepts one or more lenses, compares the first two, and "Pronto, si parte" opens a recap with coverage, use, back, and share.
- Guide cards: Approfondisci, numbered accordions, and "Provalo nel calcolatore" prefilled with 50 mm f/1,8.
- Quiz bank of 62 Italian questions. Each session draws 3 not yet seen, then reshuffles. The end screen has a score ring, a recap, and actions to retry, return to the guide, or share.
- Profile rows say how many EXIF lenses are in the kit. A coverage gap names the range in equivalent millimetres and lists catalogue lenses that fill it.
- Profile share sends an image card plus a download line. The Play Store URL is the placeholder `PLAY_STORE_URL` in `src/v2/app.js` and must be replaced before launch.
- Several example kits (Fuji X, Canon RF, Nikon Z, Sony E, Micro 4/3, full frame). The next draw skips the previous one.
- Saved calculations on the device, opened and deleted from Corredo.
- Kits grouped by mount. A body on another mount keeps its own lenses. An incompatible lens is marked "Attacco diverso" and is not given a fake equivalent.
- Light and Dark theme in Impostazioni (Tema: Chiaro / Scuro). Light is the default. The choice is stored in `sensorlens.v2`, applied with `data-theme` on `html` before first paint, and included in backup JSON. Only `light` and `dark` are stored. An invalid theme is dropped and the rest of the kit is kept. The phone UI does not follow `prefers-color-scheme`.
- Guida has an information button that opens an About sheet: the existing logo, the name, a short description, the version, the GitHub repository, and the privacy page. The version is `APP_VERSION` in `src/v2/logic.js`, also written in `site/sw.js`. The cache name stays `sensorlens-v2-2`.
- The project is licensed under the PolyForm Noncommercial License 1.0.0 (`LICENSE`). Required Notice: Copyright (c) 2026 David Coen. Third-party photos and marks keep their own licences (see README).

### Changed

- Phone pinch-zoom is off (`maximum-scale=1`, `user-scalable=no`, `touch-action: manipulation`). The classic viewport meta is unchanged.
- The tab bar has one label, Corredo, a fixed height, and `bottom: 0`. The phone viewport uses `interactive-widget=resizes-visual` so the bar stays at the layout bottom when the keyboard opens.
- Every bottom sheet follows a downward drag from the handle or the header and springs back when the gesture is short. The handle does not shrink inside the sheet column, so it stays a 5 px grab target.
- Esplora text search is independent of the genre tiles.
- Backup has its own icon. Share is only for sharing.
- The wide-gap label is "sotto 28 mm eq." EXIF lenses that match the catalogue count with their full range.
- Service worker cache `sensorlens-v2-2`. The worker precaches `privacy-cookie.html`.
- `site/privacy-cookie.html` states that there is no account, lists what `sensorlens.v2.extra` stores (including the day streak), describes the EXIF summary (camera and lens names, focal lengths, f-numbers, counts), says sharing happens only when the user chooses, and notes the nginx access log (IP and user agent) and the origin request log. The classic footer already linked that page. The About sheet links to `privacy-cookie.html` on the same host.
- Kit documents are version 2. A version 1 backup still imports, gains one kit, and defaults the theme to light.

### Fixed

- "Rendi il corpo attivo" applies the body shown in the simulation.
- Back from a result follows the calculator steps, and tapping the active Calcola tab returns to step 1. The system back button uses the same path.
- The guide regression opens the mounts card (`mounts`, not `mount`).
- A stored kit that cannot be parsed is kept. While it is held, a banner offers Esporta copia (the raw file) and Ricomincia (after a confirmation). The raw text is copied to `sensorlens.v2.unreadable` only when that key is empty. Later documents use a timestamped key, and at most three copies are kept. Pruning never deletes the copy of the document that is held. A document over 2 MB is not copied into phone storage. Clicking Esporta copia is not treated as proof that the file was saved. When that copy failed, Ricomincia, Azzera, and Importa backup ask "Hai salvato il file esportato?" before replacing the original. The words "resta sul telefono" appear only when a stored copy really exists. IndexedDB is tried before an empty kit, and it does not overwrite `sensorlens.v2` when the copy failed. A later save does not replace either store while the hold is on. An invalid theme is dropped instead of rejecting the whole kit. An unknown top-level key is dropped. `__proto__`, `constructor`, and `prototype` still reject the document.
- Format-only Avanti stays on step 2 when the lens mount is not used on that sensor. The result still shows Attacco diverso if that step is reached another way.
- Rolling the page back to 2.0.0 does not have that guard. Export a backup first: the 2.0.0 page treats a version 2 kit as unreadable, and the next save on that page replaces `localStorage` and IndexedDB with an empty kit.
- A lens on another mount shows Attacco diverso in the result, on calculator step 2, in format-only mode, and in the two-body sheet, with no equivalent numbers and no compatible card.
- A saved calculation whose second focal length is not a finite number between the first focal length and 2000 mm keeps the first focal length. That value no longer makes the result page offer Azzera corredo.

## [2.0.0] - 2026-12-03

Phone interface on the same page. `site/index.html` sha256 `3102f0117bd58418f67ea744a9f3a866a5238efa2b19583ecb48e31abd5ce86d`, `site/sw.js` sha256 `7e862f6f1ff93860ff84e45ffde53ff648c5f0362e4b5191809455856b155f42` (cache `sensorlens-v2-1`). The 0.17.0 page stays the frozen input of `src/v2/build_v2.py` (sha256 `2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a`). The calculation engine is unchanged.

### Added

- Mobile UI for viewports up to 820px, for an installed app (standalone, fullscreen, or minimal-ui, including a Play Store TWA) that also has a coarse pointer, and for `?mobile=1`. `?mobile=0` keeps the classic page. A wide desktop window, including an installed desktop PWA with a fine pointer, stays on the classic page.
- Four Italian tabs: Calcola (3 steps, presets, compact result, OpticalLimits card and sheet only when a verdict exists), Esplora (real catalogue, mount filter, genre, filters with a live count), Il mio corredo (empty start, coverage gaps, wishlist, body simulation, A/B kit, manual mm and f/), Guida (five short cards and a 3-question quiz).
- Wishlist with real RCE Foto prices and product links, and "L'ho comprata!" to move a lens into the owned kit.
- "Che fotografo sei?": a local EXIF count summary. The import rejects unexpected fields and file names, paths, GPS, and dates. LensModel matching has a manual or ignore fallback. Rare lenses (under 10% of shots) link to the RCE trade-in page.
- On-device kit in `localStorage` (`sensorlens.v2`) and IndexedDB (`sensorlens-v2`), with JSON backup. No sample gear is presented as the user's own.
- PWA manifest orientation `natural`, shortcuts, and service worker `sensorlens-v2-1` (previous `sensorlens-*` caches are deleted on activate). The worker does not precache `/.well-known/assetlinks.json`.
- `site/.well-known/assetlinks.json` template and `docs/play-store-twa.md`. No keystore and no real signing fingerprint.

### Changed

- The phone screens follow the reference prototypes: the aperture logo, the horizontal preset cards, the crop-frame result, the four genre tiles, the two-track focal coverage, the wishlist cards, and the guide hub.
- All 21 phone screens now match the prototypes 1:1 with live data: Scelta corpo, the OpticalLimits sheet, Aggiungi rapido (the manual `f/` field stays inside the viewport), Simula corpo, Cosa porto oggi, the new Analisi e suggerimenti screen, the lens detail with a working Rimuovi, Filtri, the Esplora lens sheet, the guide card, the mini-quiz (feedback, no auto-skip, Prossima domanda), the three-step EXIF import and the profile. Home gets a streak chip, Esplora sorts OpticalLimits verdicts first, and Corredo gets the "Da Esplora" dock.
- Guide cards escape every interpolated catalogue name (a poisoned camera name stays inert in all five cards), and the Filtri mount keys are escaped as well. A regression test covers it.
- The profile share is now an image card (`Card immagine: nessun dato sensibile`) instead of a text summary.
- `scripts/run-tests.sh` opens the classic page with `?mobile=0`, so the existing suite does not enter the phone UI.
- `deploy/nginx/sensorlens` serves `/.well-known/assetlinks.json`.

### Fixed

- "Aggiorna JSON" on the purple photographer card is a translucent outline with white text, so the label stays readable.
- The OpticalLimits recommendation pill centers its label on the same row as "Approfondisci".
- The equivalent focal length on the result card stays on one line.
- A count of one uses the Italian singular ("1 obiettivo", "1 desiderio", "1 obiettivo posseduto", "1 buco").
- The bottom tab bar is solid white, so rows scrolling underneath do not show through.
- A crafted backup cannot use `bodyId` `__proto__`, `constructor`, or `toString` to break the phone UI. Catalogue lookups use null-prototype maps, and a render error still offers "Azzera corredo".
- `localStorage` failures are ignored. If the phone UI cannot boot, the classic page is shown again.
- A backup with a broken `exif.lenses` value shows an error in the backup sheet instead of failing silently.
- EXIF import rejects files over 256 KB, more than 200 lenses, lens names over 120 characters, counts over 10 million, and JSON deeper than 16 levels.
- An installed desktop PWA (standalone, fine pointer, wide window) stays on the classic page. Standalone plus a coarse pointer, or a viewport up to 820px, still opens the phone UI.
- "Copia JSON" changes to "Copiato!" after a tap. The profile share line says the share is text, not an image.

## [0.17.0] - 2026-11-28

Internal name v9o. `site/index.html` sha256 `2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a`, `site/sw.js` sha256 `1dd76083f527c6eaf41ad6c121447aec5d15bbd84fec47d5294c6a1578d9e213`
(cache `sensorlens-v9m-8`).

### Added

- The OpticalLimits judgement is also inside the quick result ("Calcolatore rapido"), as well as on the lens card, only when that lens has a verdict. The block shows the logo, overall grade, partial judgements, quote and review link. Partial scores stay inline and wrap (`flex-wrap`), so in the narrow quick-result box "Price / Performance" can wrap onto the next line, including on a wide window. On a phone the existing card rule stacks them. A lens with no verdict shows no OpticalLimits block: the 0.16.0 "Dato non disponibile" state is not shown, in the result or on the card. The result block is a copy of the lens-card block, so the page still inlines the logo once and the two blocks do not share element ids. The copy's accessible name is "Giudizio OpticalLimits (risultato)". It fills the width of the result card, including on a phone. It updates when the catalogue lens changes and it is removed when no catalogue lens is chosen.
- With a catalogue lens, the brand logos under the quick result keep only the brands whose cameras accept that lens mount. At runtime the map is built from the copies embedded in the page (`#mountdb` and `#camdb`), not from the JSON files on disk (see `docs/MOUNTS.md`). On "Fotocamere con sensore APS-C" (APS-C 1.5x): Sony FE, Sony E and Sony A show Sony; Fujifilm X and Fujifilm G (GFX) show Fujifilm; Nikon Z and Nikon F show Nikon; Pentax K shows Pentax. A third-party lens follows the mount. A single body of another maker on someone else's system is ignored (Fujifilm S2 Pro on Nikon F, Pixii on Leica M). If the mount matches none of the brands in the current row (Canon, Micro 4/3, L-Mount, Leica M, Hasselblad, Sigma SA, Leica R, Leica S on the APS-C 1.5x row), every logo in that row is hidden and the label stays. With no catalogue lens the row is unchanged.

### Changed

- Service worker cache `sensorlens-v9m-8`; activation deletes the previous `sensorlens-*` caches, including `sensorlens-v9m-7`.
- `src/v9o/build_v9o.py` reproduces `site/index.html` from the 0.16.0 page. The calculation engine is unchanged.

## [0.16.0] - 2026-11-28

Internal name v9n. `site/index.html` sha256 `a2b640586f05fdb356435396d9bbab19c4fdd370a33969637b784fcef9f69026`, `site/sw.js` sha256 `9a8613e8669c742ddf0acdf1d621bd8d371bd7d4dbf2acc4d915b21a10465e91`
(cache `sensorlens-v9m-7`).

### Added

- OpticalLimits judgement on the selected-lens card, for the 216 safe matches in `data/opticallimits_verdicts.json`. The card shows the overall score (`/100` or `/10` from `overall_max`), the label when present, Optical Quality, Build Quality and Price / Performance when present, the English quote in guillemets when present, and a link to the review. Other lenses show "Dato non disponibile" and a short explanation. No resolution numbers, MTF or charts.
- OpticalLimits header logo kept at `site/img/opticallimits-logo.png` and inlined in the page at build time as a `data:image/png;base64` URI. The card does not request that file. The page does not hotlink opticallimits.com images. The white logo sits on a small dark rounded backing so it stays readable on the light theme.
- `CREDITS.md` records the OpticalLimits source, the 2026-11-18 permission to David Coen (Verdict ratings, a short quoted conclusion, a direct review link), what is not allowed (lp/mm, LW/PH and similar numbers, test data, charts), and that logo use is pending confirmation from Klaus Schroiff.

### Changed

- Verdict quotes are the conclusion about each lens. Labels are normalized for spelling and casing (Title Case). The source file records that in `labels_note`. Two lenses have no quote: `nikon-z-14-24mm-f2-8-s` and `tokina-firin-20mm-f2-fe-mf`. The Canon EF 11-24mm f/4 L USM quote is the verdict conclusion from that review. `tokina-firin-20mm-f2-fe-mf` shares the AF review, so Build and Price/Performance are null (`mf_note`) and the card omits those rows. Overall, optical, label and the review link stay.
- The review link is rendered only when the URL is `https` and the host is `opticallimits.com` or `www.opticallimits.com`.
- Card text sizes use `font-size`. The previous `font` shorthand did not set a size.
- Service worker cache `sensorlens-v9m-7`; activation deletes the previous `sensorlens-*` caches, including `sensorlens-v9m-6`.
- `src/v9n/build_v9n.py` reproduces `site/index.html` from the 0.15.0 page. The build fails unless all 216 verdict keys join exactly one lens. The calculation engine is unchanged.

## [0.15.0] - 2026-11-27

Internal name v9m. `site/index.html` sha256 `3e79e7c947d35992396415f06f7d43a76e002b62a6278105a2bc4cef9c5cd7e9`, `site/sw.js` sha256 `b9b75fa8352cb3c775ff014e75e4c64be16f6c9aeb214980f3d6707606b4ca0e`
(cache `sensorlens-v9m-6`).

### Changed

- Canonical public URL for search engines and social previews: `https://www.sensorlens.it/` in `site/index.html` (canonical, hreflang, Open Graph, Twitter, JSON-LD), `site/privacy-cookie.html`, `site/manifest.webmanifest`, `site/robots.txt` and `site/sitemap.xml`.
- Service worker cache `sensorlens-v9m-6`; activation deletes the previous `sensorlens-*` caches, including `sensorlens-v9m-5` (the home page in the precache list changed).
- `src/v9m/build_v9m3.py` and `src/v9m/build_seo.py` reproduce the served SEO files; `scripts/set-site-url.py` still updates the same paths for other hosts.
- `tests/v9m/test_v9m_canonical.py`: canonical URL checks and build reproducibility.

## [0.14.2] - 2026-11-27

Internal name v9m. `site/index.html` sha256 `efe4d0b9f8b4b4c23335ec5ba74dc58d5a3b232d984e0e1bf0aeffaae00925ac`, `site/sw.js` sha256 `bd4e4c3e7fa85a00fc8195795502e7c50ffaca68d68bca0b558873d2174e31b2`
(cache `sensorlens-v9m-5`).

### Added

- `site/favicon.ico` (16, 32 and 48 px), same icon as the existing PWA assets; served at `/favicon.ico` (nginx allowlist was already in place).
- `<link rel="icon" href="favicon.ico" sizes="any">` in `site/index.html`; inline favicon links and the manifest are unchanged.

### Changed

- Service worker cache `sensorlens-v9m-5`; `favicon.ico` is in the core precache list; activation deletes the previous `sensorlens-*` caches, including `sensorlens-v9m-4`.
- `tests/v9m/test_v9m_favicon.py`: ICO structure, HTML and SW wiring, and `src/v9m/build_v9m2.py` reproduces `site/index.html`.

## [0.14.1] - 2026-11-25

Internal name v9m. `site/index.html` sha256 `409e22218cd8801793af2ee466c77064478dbe52575958de95a8ce48ddec7c82`, `site/sw.js` sha256 `701f405124d926d8b982d8c20ccb36d6e9575f39fcfc96a1703cc1e6377cf9c2`
(cache `sensorlens-v9m-4`).

### Changed

- The install invitation is a fixed strip directly below the sticky site header while that header occupies the top of the viewport, full width on narrow screens and a centered card on desktop. The page scrolls underneath. Existing `scroll-margin-top: 96px` is unchanged; only the banner height is added, once, as `scroll-padding-top`.
- The banner shell follows the skip link in the DOM (tab order); logic, dismissal, and accessibility are unchanged.
- Service worker cache `sensorlens-v9m-4`; activation deletes the previous `sensorlens-*` caches, including `sensorlens-v9m-3`.
- `tests/v9m/test_v9m_install.py`: placement at 320, 390 and 1280 px (no overlap with header controls or calculator chrome), anchor offset with an upper bound, focus-not-obscured, banner follows the header.

## [0.14.0] - 2026-11-25

Internal name v9m. `site/index.html` sha256 `76272adef90e99f9204d3374f8f21289c3d2f0f41fd40df35f7f678da041bae9`, `site/sw.js` sha256 `1b1bfc904ea592b81874261e9c99ce1a1bfac8f3e64f3769b33b5d77d223e3cd`
(cache `sensorlens-v9m-1`).

### Added

- Install invitation, after a completed calculation or on a return visit, never on the first paint, and never when the app is already running installed (`display-mode: standalone` or `navigator.standalone`):
  - Chromium (Chrome, Edge, Samsung Internet, including Android): the `beforeinstallprompt` mini-infobar is cancelled and a small banner offers "Installa" (opens the native prompt) and "Non ora". The banner hides on `appinstalled`.
  - iOS/iPadOS Safari only: the banner explains to tap Condividi, then "Aggiungi alla schermata Home". Other iOS browsers and in-app browsers are unchanged.
  - Firefox and browsers without an install path: no banner.
- "Non ora", and cancelling the browser's own install dialog, are stored only in `localStorage` (`equivFF.installa`) for about 30 days. No cookies, no network call, no third-party script.
- `tests/v9m/test_v9m_install.py`: when to show or hide, dismissal expiry, standalone detection, iOS Safari detection, and the banner on a narrow screen.

### Changed

- Privacy page lists `equivFF.installa` and the date is 25 November 2026. `docs/COOKIE-AUDIT.md` lists the same key.
- Service worker cache `sensorlens-v9m-1`; activation deletes the previous `sensorlens-*` caches, including `sensorlens-v9l-3`.
- `tests/v9l/test_v9l.py` checks the 0.13.0 build by its sha and the 0.14.0 step against `site/index.html`.
- The install banner sits inside the quick result card, under the equivalent numbers. That is the card the page scrolls to when a calculation finishes. While the banner is hidden it takes no space, so it does not push content that is already on screen.
- "Installa" uses the install event once. If the native dialog is cancelled, the same 30-day expiry is stored. A value further than 30 days ahead is ignored. If storage throws, the choice is remembered only in memory for that page view.
- Privacy text says the stored value is the expiry time, and that other listed keys mark a return visit. No visit counter is stored.

## [0.13.0] - 2026-11-24

Internal name v9l.2. `site/index.html` sha256 `edf059a4d6fc88cd1b6cdac6552470a5d364700e9e53e8021ca57347a664b0a8`, `site/sw.js` sha256 `9f8a1034564ae6834a21fe66b714275ee6b6ee833c3f6246cbe1a05ced161080`
(cache `sensorlens-v9l-3`). `site/privacy-cookie.html`, `site/fotocamere.json`, `site/lenses.json`, the updaters
and the engine are unchanged. 18 new photo files in `site/hero/` (larger versions of photos already on the page,
about 2.7 MB, loaded only when the zoom dialog opens).

### Added

- Zoom dialog (one component, `<dialog>` near full screen, about 94% x 90% of the window, dark backdrop, close
  button, Esc, focus kept inside and given back to the button that opened it, page scroll locked):
  - "Quanto campo vedi": the expand button on the example photo now opens the photo large, with the full-frame
    and sensor frames drawn with the same frame to photo ratio as the card and the same zoom ring magnification;
    the frames stay centred and the photo moves under them (drag, arrow keys), clamped to the photo edges,
    "Centra" resets; previous and next photo also move the card carousel. It opens between 1x and 2x so the
    photo can be moved at once.
  - "Apertura equivalente": the real photo pair and the three blocks photos open side by side (stacked on a
    phone), with captions and credits; zoom and position are shared by the photos so the blur can be compared.
  - "Zona nitida a parità di inquadratura": the two scenes open with the same blur as the card (scaled with the
    shown size), the bar chart and the subject distance slider, which moves the card too.
  - Zoom 1x to 6x with the buttons, the wheel, a two-finger pinch or a double click; keyboard: arrows, + and -,
    0 or Home for "Centra". No transition with `prefers-reduced-motion`.
- Larger versions of the same Commons photos, same authors and licences, new file names (files in `hero/` are
  immutable): `hf-<genre>-2400.webp` (CC0), `dof-m-f*-1920.webp` (CC BY 2.0), `dof-b-f*-1920.webp` (CC BY-SA 4.0),
  `dof-scene-bg-1920.webp` (CC0) and `dof-scene-person-1120.webp` (the same CC BY-SA 4.0 cut-out at twice the
  size). Scripts in `src/v9l2/photos/`, evidence in `docs/credits/commons-large/large.json`, list in `CREDITS.md`.
- `CREDITS.md` and `large.json` record that the portrait photo (`hf-ritratto-*`) carries the Commons
  {{Personality rights}} and {{Consent|full}} templates.
- `tests/v9l2/test_v9l2.py`: lens card, the three dialogs at 1280 and 390 px (size, focus trap, Esc and focus
  return, pan and clamp, shared zoom, frame ratio, blur ratio, large photos), reduced motion, engine and parity.

### Changed

- Selected-lens card: no "Focale dello zoom" slider. With a zoom lens the card shows the range and its full-frame
  equivalent ("Obiettivo 10–24 mm f/4 su APS-C 1.5x ≈ 15–37 mm f/6,1 equivalente full frame") and the focal
  length used in the calculation, which is changed with the zoom ring (the result card slider stays and follows
  the ring). Prime lenses: same text as before.
- The expand button of "Quanto campo vedi" is a `<button>` (it was a link to the result card).
- Service worker cache `sensorlens-v9l-3`; activation deletes the previous `sensorlens-*` caches.
- `tests/v9l/test_v9l.py` checks the 0.12.0 build by its sha and the 0.13.0 step against `site/index.html`;
  the PWA and text tests expect the new cache name.

## [0.12.0] - 2026-11-24

Internal name v9l.1 (the first cut, v9l, was deployed on 24/11/2026 with `site/index.html` sha256 `a6f967a8...` and
`site/sw.js` `8247d3cc...`; it is described at the end of this section). `site/index.html` sha256
`af8cb18633336a51198d868e58f45c2dc95304e15ed0fd4cf0c90ffab477384f`, `site/sw.js` sha256
`6ca3ab0df9cf300258e0421d3043734b0e25cbaed7983d34a28be3343ccc4f71` (cache `sensorlens-v9l-2`), `site/privacy-cookie.html` sha256
`e210d48b90f928e92ddb27e1425f947b412f2cbe018af4af70420cdfcad07fe1`, `src/v9l/mountdb.json` sha256
`00deeb3c8f330c14ec7eb10479c0ee8e1bb9468c8dd820521d17176cca47d05c`. 13 new photos in `site/hero/dof-*.webp`
(about 333 KB). `site/fotocamere.json`, `site/lenses.json`, the updaters and `camera-specs.json` are unchanged.

### Added

- Mount filter: once a camera is chosen, the lens list shows only lenses with the camera's native mount
  ("N obiettivi compatibili con attacco X ...: solo attacco nativo, senza adattatori"). The table of the 312
  catalogue bodies is embedded in the page (`<script id="mountdb">`). A camera that is not in the table (added
  later by the nightly updater) gets no filter and a note; the "format only" path has no filter.
- `docs/MOUNTS.md` and `docs/mounts.json`: mount of every catalogue body with its source (286 from the official
  product page, 26 from the mount that defines the product line), the rules and the systems table.
  `src/v9l/mounts/` keeps the scripts that build them (`build_mounts.py`, `mounts_rules.py`, `mount_evidence.py`).
- "Modifica" next to the chosen camera: changes the camera without "Ricomincia". Lens and aperture stay when the
  lens fits the new mount, otherwise the lens is removed with a notice. The sensor format stays locked while a
  camera is chosen.
- Zoom ring under the lens photo of the carousel, shown only when a zoom lens is chosen: it changes the focal
  length within the lens range (also in the calculation). Label "X mm · ≈ Y mm equivalenti" (Y = focal length x
  crop factor from the engine). Mouse, touch and keyboard. With a prime, or without a lens, there is no ring.
- Real photos in the "Apertura equivalente" section (Wikimedia Commons, CC BY 2.0 and CC BY-SA 4.0) and a
  sharp-zone scene on real photos (tree-lined avenue, CC0, and a person seen from behind with no face visible,
  CC BY-SA 4.0, `site/hero/dof-scene-person.webp`): the subject distance slider (up to 12 m, always in front of
  the background at about 15 m) changes a CSS blur of the background from the thin-lens blur circle (amplified x3
  for both sensors, as stated on the page; when the stronger blur exceeds 40 px both scenes are reduced by the same
  factor, so the ratio stays as computed); the subject stays sharp; sharp zone with CoC = diagonal / 1500.
- `CREDITS.md` (authors, licences, links, changes made) and `docs/credits/commons/` (Commons API answers used
  as evidence). `src/v9l/photos/` keeps the scripts that fetch and prepare the photos.
- `src/v9l/build_v9l.py` (with `v9l.js`, `v9l.css`, `mountdb.json`): verifiable patch from the 0.11.0 page
  (942cc2d9...) to the first cut (a6f967a8...), then `src/v9l1/build_v9l1.py` to `site/index.html`, byte for byte.
- `tests/v9l/test_v9l.py` (131 checks): mount filter, "Modifica", result card scroll, zoom ring (zoom lens only),
  photos and credits, scene (12 m limit, common blur factor, subject not identifiable),
  service worker, engine parity, mount table equal to `docs/mounts.json`, build reproducibility, updaters
  unchanged since 0.11.0. Run by `scripts/run-tests.sh` and CI.

### Changed

- Service worker `sensorlens-v9l-2`: precaches the two scene photos and deletes the previous `sensorlens-*`
  caches (including `sensorlens-v9j-5` and the first cut's `sensorlens-v9l-1`) on activation.
- `site/privacy-cookie.html`: links to Flickr and Creative Commons among the external sites (photo credits),
  updated date (24 November 2026).
- Tests of earlier versions adapted to 0.12.0: service worker name, hero precache and old cache cleanup
  (`v9l-1` included) in
  `test_v9j_pwa.py` (41 checks), step 1 "Modifica" now visible with a chosen camera and the result card
  scroll threshold at 35% (as in the page) in `test_v9j1_fixes.py`,
  build chain check in `test_v9j4_formats.py` now compares with the 0.11.0 page from git, privacy page date
  in `test_v9g_ui.py` and `test_v9j4_review.py`.
- CI installs Pillow (used by `test_v9l.py` to check the photos); Playwright and Pillow are pinned (1.65.*, 13.*).

### First cut (v9l, deployed on 24/11/2026), changed in v9l.1

- The depth-of-field scene used a recognisable portrait ("Man in denim jacket posing (Unsplash)", CC0). CC0 covers
  copyright only, not the portrayed person's image rights, and no model release was available, so v9l.1 replaces it
  with a person seen from behind (new file name, because `hero/` files are served as immutable;
  `site/hero/dof-scene-subject.webp` removed). The credit field `personality` is now `personality_template`.
- With a prime the zoom ring simulated a 1x to 3x crop; v9l.1 shows the ring only with a zoom lens.
- The scene blur was capped at 40 px per scene, and the background was scaled up by up to 25% depending on the
  blur, which could change the full frame / your sensor ratio; v9l.1 uses a common factor and a background 44 px
  wider than the frame on every side.
- The subject distance went up to 20 m, behind the background plane (about 15 m); v9l.1 stops at 12 m.

## [0.11.0] - 2026-11-18

Internal name v9j.4 (the first cut, v9j.3, was deployed for a few hours on 18/11/2026; it is described at the
end of this section). `site/index.html` sha256
`942cc2d9205d4f10963046433ff875ff0d9f44f30141f70b98cf96186f5e4b46`, `site/sw.js` sha256
`5f8eaa037915c595cdfa373cd9f510c8b6f528a2e76d48498c0b3d9380fb2e95`, `site/fotocamere.json` sha256
`e5b079488bce0c8bf77ebcc3f8fd55fec2e7db442c7abe4b61d858ad7e4614a2`, `site/privacy-cookie.html` sha256
`de36373ae2c803ecb1b6402b0d25d6221c02aa6b0bd39f6b2ba32db25d9e8832`, `tools/updater/camera-specs.json` sha256
`0717b80010316b9c6ddf8612f01821e5fd1c9223ed7709860f968ecab1d7ec28`.

### Added

- Four sensor formats, with sizes from official manufacturer sources (quoted in `docs/FORMATS.md`); the crop
  factor comes from the diagonal, like every other format:
  - Super 35 1.46x (26.2 x 13.8 mm, Canon EOS C70 in 4K DCI);
  - APS-H 1.29x (27.9 x 18.6 mm, Canon EOS-1D Mark IV);
  - APS-H 1.26x (28.7 x 19.1 mm, Canon EOS-1D Mark II and II N);
  - Medio formato 49×37 (49.1 x 36.7 mm, Hasselblad H4D-50; the Hasselblad H3DII-39, 36.8 x 49.1 mm on the
    official H3DII datasheet, is grouped here).
- `camera-specs.json`: Hasselblad H6D-100c and H6D-50c (official Hasselblad H6D user guide), plus notes on the
  Canon EOS C70 (sensor area used in 4K/2K DCI) and the Fujifilm S2 Pro (grouped into APS-C 1.5x).
- `docs/FORMATS.md`: official source and quoted line for each added format, grouping rule (tolerance and ties),
  short labels, unmapped cameras.
- `src/v9j3/build_v9j3.py` (0.10.0 page c2f7afbe... to the first cut 5b3eabc4...) and `src/v9j4/build_v9j4.py`
  (5b3eabc4... to `site/index.html`, 942cc2d9...): verifiable patches; the chain from the 0.9.0 page reproduces
  `site/index.html` byte for byte.
- `tests/v9j4/test_v9j4_formats.py` (119 checks): neutral labels, new formats, crop from the diagonal, engine
  unchanged outside the format table and aliases, the 2280 combinations of the original 8 formats identical to
  0.10.0, every catalogue camera with known sizes mapped, camera updater aligned with the page, strict summary
  strip check, and the full build chain.
- `tests/v9j4/test_v9j4_review.py` (44 checks): H3DII-39 data and mapping, migration of the `mf48` id, summary
  strip label fully visible (scrollWidth <= clientWidth + 1) with DejaVu Sans forced and with the default font
  at 1280 and 390 px, photo host check of the camera updater, privacy page content.
- `tests/updater/test_web_server.py`: photo host rejection test for the lens updater in the origin server.

### Changed

- Neutral format names, no brand names: "APS-C Canon" is now "APS-C 1.6x", "Fuji GFX" is now
  "Medio formato 44×33" (Fujifilm GFX, Hasselblad X1D, X2D and 907X), "Hasselblad 53×40" is now
  "Medio formato 53×40". Internal ids stay the same (`apsc-canon`, `gfx`, `h6d`), so saved preferences keep
  working. Same names in the guide's pixel pitch table and in the resolving-power format data.
- Short labels (summary strip, chips, diagrams) for the medium formats: "MF 44×33", "MF 49×37", "MF 53×40";
  the long names stay in the camera card, the format table and the guide. Every short label fits the summary
  strip at 1280 and 390 px also with DejaVu Sans; as a last resort the strip shows an ellipsis instead of
  cutting a digit.
- Format table data added inside the inlined engine copy in `site/index.html` (array `F`, now 12 formats, and
  the search aliases). The `script_v8.js` formula is unchanged and the 2280 original combinations
  (19 focal lengths x 15 apertures x 8 formats) give identical results; the full grid is now 3420
  (12 formats), updated in `tests/v9g/test_v9g.py`.
- Camera updater `sensorlens_cameras_update.py` 1.3: same 12-format table and labels as the page, tolerance of
  0.5 mm per side ("a few tenths") to group a sensor into an existing format (commented: it admits the
  Fujifilm S2 Pro, 23.0 x 15.5 mm, into APS-C 1.5x; ties go to the closest format, then to table order).
  Catalogue regenerated offline: 312 cameras, 311 with a calculator format, 1 without sizes in mm,
  0 without data.
- Photo URLs in both RCE updaters (cameras, and lenses in `sensorlens_web_server.py`) are accepted only when
  the parsed URL has scheme `https` and host `media.rcefoto.com` (was a substring match).
- `site/privacy-cookie.html`: neutral example format ("APS-C 1.5x"), the four storage keys added in 0.10.0
  (`equivFF.camera`, `equivFF.origine`, `equivFF.mpAuto`, `equivFF.passo1`), the service worker cache and the
  camera catalogue; dated 18 November 2026.
- Cameras whose manufacturer gives only the sensor type (no size in mm) show
  "Misure del sensore: dato non disponibile" instead of "Formato non previsto dal calcolatore"; nothing is
  estimated. A format unknown to the page in a future catalogue is treated as "not handled", never as an error.
- The "Formato del sensore" comparison keeps one of the original 8 reference formats as its third frame.
- The step summary shows the bare format when "camera · format" does not fit, with the camera name in the title.
- Service worker cache renamed to `sensorlens-v9j-5`; older caches (including `sensorlens-v9j-4` of the first
  cut) are deleted on activation.
- nginx vhost template: `location = /fotocamere.json` now sends `Cache-Control: no-cache`, so a nightly refresh
  is revalidated at once.
- Camera updater: the public `update-status.json` gets a generic `last_error` with no server paths; the detailed
  error stays in the private cache state (`cameras-state.json`) and in the log.
- CI checks out the full history (`fetch-depth: 0`) for the build-chain check.
- `src/v9j/build_v9j.py` and `src/v9j3/build_v9j3.py` read their historical camera catalogues from `.build/`
  when present (`fotocamere.v9j.json`, `fotocamere.v9j3.json`), so the chain stays byte-identical now that
  `site/fotocamere.json` is newer.

### Fixed

- The Hasselblad X1D, X1D II 50C and X2D bodies showed the brand label "Fuji GFX" as their format.
- Hasselblad H3DII-39 and H4D-50, the Canon APS-H bodies (EOS-1D Mark II, II N, Mark IV) and the Canon EOS C70
  showed "Formato non previsto dal calcolatore"; they now have a format.
- Summary strip: "Medio formato 44×33" could be clipped (reading "44×3") with wide fonts such as DejaVu Sans.

### First cut (v9j.3, deployed 18/11/2026, superseded)

`site/index.html` sha256 `5b3eabc4...`, `sw.js` cache `sensorlens-v9j-4`, camera updater 1.2. It had a fifth
format, "Medio formato 48×36" (`mf48`), for the Hasselblad H3DII-39, based on a marketing line ("measuring
36×48mm"). The official H3DII datasheet gives 36.8 x 49.1 mm, so 0.11.0 drops `mf48`: a stored format id
`mf48` (browser storage or an old camera catalogue) becomes `mf49` on load, with no error.

### Known limits

- Pentax Q7 is still unmapped: Ricoh gives only "1/1.7-inch" and non-official sources disagree, so its sizes
  are "dato non disponibile" and the resolution stays manual.
- The repository copy of `sensorlens_cameras_update.py` keeps the generic defaults (`--site`/`SENSORLENS_SITE`,
  `SENSORLENS_CACHE`) and the generic `last_error`, so its sha256 differs from a deployed copy configured for a
  specific server; the format table and the matching logic are the same.

### Unchanged

- Calculation engine `script_v8.js` (sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`);
  parity 23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8.
- CSP unchanged: no new origins.

## [0.10.0] - 2026-11-18

Internal names v9j, v9j.1 and v9j.2. `site/index.html` sha256
`c2f7afbe75c4b0630379fb7039852a89cd28e25a54d3d7ea8fa251f9b56bf7cb`, `site/sw.js` sha256
`73660845b63288d631ebd2bc7af1b01e421d87259baf7135e68e7bb14763a8e1`.

### Added

- New first step "Fotocamera o formato": choose either a camera ("Seleziona macchina fotografica") or a sensor
  format ("Formato sensore"), then the lens and the aperture as before.
- When a camera is chosen, the sensor format and the resolution are filled in automatically from that model.
  With a sensor format the resolution stays manual and optional.
- Camera catalogue from the RCE Foto used-camera listings (312 bodies: mirrorless, DSLR, medium format) with
  local WebP photos (`site/fotocamere.json`, `site/cam-img/`), embedded in the page and refreshed from
  `fotocamere.json` of the same origin.
- Nightly camera updater `tools/updater/sensorlens_cameras_update.py` with the verified sensor table
  `tools/updater/camera-specs.json` and the units `deploy/systemd/sensorlens-cameras.service` and `.timer`
  (03:57, after the lens refresh). It shares the lens refresh lock, honours robots.txt, writes atomically,
  keeps the last good `fotocamere.json` on any failure and exits 1 so `OnFailure` raises the ALERT.
- Sensor data (format, crop, effective megapixels, pixel dimensions) only from official manufacturer pages,
  cited and dated. Without an official source, a value is used only when at least two independent credible
  sources agree; such entries are tagged "Dato non ufficiale" (unofficial data). Otherwise the camera shows
  "Dati sensore non disponibili" and the resolution stays manual. Nothing is estimated.
- nginx vhost template: `location = /fotocamere.json` and `location ~* ^/cam-img/[^/]+\.webp$` (long cache).
- Tests: `tests/v9j/test_v9j_cameras.py` (camera step, data rules, engine lines, CSP, accessibility),
  `tests/v9j/test_v9j1_fixes.py` (regressions of the fixes below), `tests/v9j/test_v9j2_text.py` (wording of
  the "Consigliato dal produttore" explanation), `tests/v9j/test_v9j_updater.py` (camera updater against a
  local fake RCE, no network), all run by `scripts/run-tests.sh`.

### Changed

- Format label "APS-C Fuji" renamed to "APS-C 1.5x" in all visible text. The internal format id stays
  `apsc-fuji`, so saved preferences and `lenses.json` keep working.
- The positive resolving-power verdict now reads "Consigliato dal produttore" (recommended by the manufacturer)
  instead of "Adatto", and only an official manufacturer source can give it. A DxOMark ratio above 85% no
  longer produces a positive verdict.
- Wording of the "Consigliato dal produttore" explanation in the "Potere risolvente" card when the chosen
  resolution is below the source threshold: the sentence "il consiglio del produttore vale a fortiori (regola di
  lettura dichiarata: il caso più esigente è già coperto dalla fonte)" is replaced by the plain
  "Se è consigliato per N MP, va bene anche per risoluzioni più basse.", where N is the threshold of the source
  (40 for the official Fujifilm 40 MP list). Text only; the verdict logic is unchanged.
- With a camera chosen, sensor format and resolution are locked everywhere in the page. To change them, use
  "Ricomincia" (also available in the camera card) and pick "Formato sensore".
- "Ricomincia" also clears the chosen camera and the resolution it filled in.
- Service worker cache renamed to `sensorlens-v9j-3`; `fotocamere.json` is precached and network-first,
  `cam-img/` is cache-first. Caches of older versions are deleted on activation.
- `tests/v9i/test_v9i_pwa.py` moved to `tests/v9j/test_v9j_pwa.py` and extended to `fotocamere.json`,
  `cam-img/` and the removal of the older `sensorlens-v9j-1` and `sensorlens-v9j-2` caches. `tests/v9g/test_v9g.py`: the obsolete "Adatto" check is replaced by the
  "Consigliato dal produttore" check, and both v9g tests use the "APS-C 1.5x" label.
- Page sources: `src/v9j/` (camera step module, CSS, build patch), `src/v9j1/` (fixes) and `src/v9j2/`
  (wording). All three builds are verifiable patches; from the 0.9.0 page they reproduce `site/index.html`
  byte for byte.

### Fixed

- Camera card showed "Dati sensore non disponibili" even when the sensor data was present.
- The lens step offered "Avanti: formato del sensore" although the format was already set by the camera, and
  the button scrolled to "Perché cambia" instead of the result.
- Cameras with a format the calculator does not handle no longer show an unrelated default format in the
  step summary.

### Unchanged

- Calculation engine `script_v8.js` (sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`);
  parity 23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8.
- No Lenstip data anywhere (page, data files, tests). A "suitable" criterion based on independent measurements
  stays on hold.
- CSP unchanged from 0.9.0: no new origins.

## [0.9.0] - 2026-11-16

First versioned release (internal name v9i). `site/index.html` sha256
`be710ff9e7b53226f4b20a28f8fc1add07fe036351063668148cf289836b3fba`.

### Added

- Full-frame equivalence calculator: equivalent focal length and aperture, crop factor, depth-of-field
  equivalence, formats from 1" to 6x6. Calculation engine `script_v8.js`
  (sha256 `f1ec30d29b0526805ef62b31c67d47b493b329f222ddbe287d5938a9e0ef66ee`); parity
  23 mm f/1.8 on APS-C 1.5x = 35 mm f/2.8.
- RCE Foto used-lens catalogue (about 1800 lenses) with shop links, brand filter and thumbnails, plus the origin
  server and nightly updater (catalogue, photos, plausibility checks, atomic writes, ALERT on failure).
- Lens resolving power only from official, dated manufacturer sources (table v1.0.0), otherwise
  "Dato non disponibile"; weekly source check that records candidates for review only.
- Installable web app (PWA): manifest with `display: standalone`, maskable icons, install screenshots, service
  worker with a versioned cache, network-first page and data, offline start.
- Guides (equivalent focal length and aperture, crop factor, resolving power) in a modal dialog, privacy page,
  SEO metadata, light/dark theme, AA contrast, keyboard access, reduced-motion support.
- Deployment templates: nginx vhost with a strict allowlist and security headers, systemd units and timers,
  optional DDNS updater.

### Fixed

- Frames in "Quanto campo vedi" and "Formato del sensore": formats larger than full frame (GFX, H6D, 6x6) share
  one scale, so 6x6 is no longer drawn smaller than H6D; frames are redrawn when the photo is resized.
- PWA manifest blocked by the page CSP: added `manifest-src 'self'` and `worker-src 'self'`.
