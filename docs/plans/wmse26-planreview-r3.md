Reviewed the plan and brief against `theDavidCoen/sensorlens` at `ddb62d300a813d3ba0efb0d1ed64202baca5787a`. Named functions and the line ranges the plan uses match that tree. Appendix C was run as stdlib Python. Round R3 fix bar: critical, high, and medium, plus every security-sensitive finding. Findings on the new storage key, the backup and import path, the deploy guard, the deploy documentation, and the live-catalogue compare are security-sensitive.

## R2 re-check

- **R2-1. Fixed.** I21, section 2.1, S4, and S6 all use `{"v":1,"owned":[...],"wish":[...]}`. `parseBodies` still rejects a missing or other `v`. `backupJson()` (app.js 2346-2354) already emits kit fields, then `targets`, then `streak`; bodies last does not change a backup with empty lists. The `sl2-kit-file` handler (3901-3927) parses with `adoptKit`, stores `pendingExtra`, and calls `applyImport` (375). `hold-no` (3709) clears `pendingImport` and `pendingExtra`; the plan clears `pendingBodies` on that same path. `parseKit` (463-491) drops an unknown top-level `bodies` and keeps the kit, so a 2.3.0 page importing a 2.4.0 backup drops the lists and leaves the kit.
- **R2-2. Fixed.** Repo `site/update-status.json`, `site/lenses.json`, and `site/fotocamere.json` match the direction table: lenses `2026-11-10` / 1823 (array length 1823), cameras `2026-11-18T17:37:45+01:00` / 312 (array length 312), `photos.updated_at` null and `photos.count` 18, `resolving_power.updated_at` `2026-11-13` and `matched` 64, no `cameras` block. A reference of the class rules on those two fixtures gives 0 failures for repo then live, and 15 for live then repo, including `photos.updated_at` set then null. Class O does not open that whole-file path. `resolving_power.match` stays 64 in both directions, so a same-count edit of only `resolving_power.updated_at` is invisible, which is the awaiting case the class exists for. A copy of the repo status file is still rejected by the other 15 fields. `resolving-power.json` itself stays on the rule (b) sentinel.
- **R2-3, R2-10, R2-13. Fixed.** The `catalog` handler (3576-3585) sets `S.catalog`, `S.limit`, and `S.genre`, then `render()`. I8 does those three assignments before `goTab("esplora")`, and calls `render()` when `goTab` would return at 476. `esplora()` (1496, 1534) paints `.sl2-main[data-catalog="bodies"]` and the Corpi tab’s `aria-selected`. `snap()` (450-452) does not store `S.catalog`. U10 asserts the catalogue on screen and the next Esplora visit.
- **R2-4. Fixed.** Section 5.3 inverts line 2200 to `"Wishlist" in` and requires `"Aggiungi al corredo"`, and keeps 2202-2206 (the body stays out of the lens lists) plus no `sensorlens.v2.bodies` key. The other active-body sheet checks do not assert the old layout: 2484 checks toast position, and 2753-2756 check a disabled "Corpo attivo" and the toast. 2742-2745 is the not-yet-active sheet; the plan says the Wishlist control exists there. The active body is not treated as owned.
- **R2-5 and R2-11. Fixed for the cases they named.** The R2-5 fence (`site/` to `/var/lib/sensorlens/obiet\` + `tivi/`) is `PROTECTED-COMMAND` because the glued text contains `obiettivi`. The same module catches the plan’s `text`, `Shell`, tab, and 4-space forms when the destination is `/var/lib`, `/opt`, or `/var/cache`. `docs/DEPLOY.md` at this commit fails that module; the live-overwrite lines are 21, 170, 202, and 244, and none of them are on Appendix B. The useradd allowlist entry is one exact command. New passes are R3-3, R3-4, and R3-5.
- **R2-6. Fixed.** Appendix A section 3 copies `sw.v<prev>.js`, then `manifest.v<prev>.webmanifest`, then `index.v<prev>.html`. The prose names that order and cites section 4.4. Section 4.4 uses the same three targets. Appendix D compares those three `sudo cp -p` lines.
- **R2-7. Fixed.** Sections 0, 4, and 6 and brief v4 Acceptance 4 all count six commits: plan and docs, baseline fixture, then deploy-docs, bodies-store, bodies-ui, result-cta. The human lines in the brief are unchanged.
- **R2-8. Fixed.** I3 checks unknown or already owned, then `owned.length >= 40`, and only then removes the wish id. I6, I10, I12, and I20 stop `dock-own`, `dock-wish`, `body-add`, `body-wish`, `bought-body`, and `cta-wish` on `"full"` with "Lista piena: massimo 40 corpi", with no success page and no navigation. S10 and U11 say that. Where U11 sits is R3-1.
- **R2-9. Fixed.** I13’s empty test is `!rows && !wishRows && !owned.length && !wish.length`, so one known wished body is not `data-empty="1"`. The Possiedo contents match U7, and `countIt` (app.js 85-86) renders `0` with the plural, so the lens line is "0 obiettivi posseduti".
- **R2-12. Still open.** Section 3.3 sets `height:44px;min-height:44px` on `.sl2-cta .cta.on-card`. `#sl2 .cta` (v2.css 113) is one id and one class and sets `height:56px` and `min-height:56px`. The new selector is three classes and loses. The buttons stay 56px tall.
- **R2-14. Fixed.** U6 runs "Simula" from state (a) through `sim-apply` (3669-3678). That handler calls `applyBody` and does not write either body list.

## 1. Blocking issues

**R3-1. high.** Plan section 5.2 Commit 3, against section 3.2 and section 0. U11 is in the commit 3 test list and asserts `cta-wish` (no success page, `S.tab`, `S.sub`, history length, stored key). Section 3.2 adds the `cta-wish` handler in commit 4, with `resultStep()`. Section 0 requires commit 3 to be green on `scripts/run-tests.sh` by itself. A commit 3 test that clicks `cta-wish` fails because that control is still absent.

**R3-2. high.** Plan I3 and section 2.3, against `applyBody` (app.js 2807-2828) and `body-use` (3607-3612). I3 calls `applyBody(id)` when `body()` is null and then "saves". Section 2.3 ends every action with `saveBodies()` when a list changed. `applyBody` updates `kit.bodyId` and `kits[active].bodyId` in memory and does not write `sensorlens.v2`. `body-use` is `applyBody` then `save()`. I4’s `clearActiveBody` names `save()`. I3 does not. After "Aggiungi al corredo", `bought-body`, or `dock-own` of the first body, a reload restores the previous kit: the body is on the owned list and is not the active body. Answer 3 required that activation. U8 does not reload, so the commit stays green.

**R3-3. high. security-sensitive (deploy guard).** Appendix C `FENCE` and `command_lines`, against section 3.8. The opener must be backticks or tildes, optional space, one token, then the end of the line. A fence whose info string contains a space is not a fence, so its body is ordinary prose. These documents pass the guard, and each body is the copy onto `/var/lib/sensorlens/web/`:

```bash
```bash title="update"
sudo cp -a site/. /var/lib/sensorlens/web/
```
```

The same pass happens for `` ```bash {.copy} ``, `~~~bash title`, and a four-backtick fence whose first inner `` ``` `` closes the outer one before the command. `<pre>` around that command also passes. A numbered-list continuation indented three spaces, and a `-` item indented two spaces, also pass. Section 3.8 says every fence of any language is a command line. Appendix D does not contain these forms.

**R3-4. high. security-sensitive (deploy guard).** Appendix C `command_lines` and `check`. Protected tokens are tested on the glued continuation. `scan` runs only on the joined text, which inserts a space at every break. `site/` and `rsync` are scan tokens, not protected tokens, so a split hides them. This fence passes, and bash runs it as `sudo rsync -a site/ /etc/nginx/html/`:

```bash
sudo rsyn\
c -a sit\
e/ /etc/nginx/html/
```

`sudo cp -a sit\` followed by `e/ /usr/bin/web/` also passes. The R2-5 `obiettivi` split stays caught because that word is a protected token on the glue.

## 2. Missing definitions and edge cases

**R3-5. medium. security-sensitive (deploy guard).** Appendix C `SAFE_ABS`, against the claim that those five prefixes can never be a docroot. A command with no protected token and a destination under one of them skips the allowlist. These pass:

- `sudo cp evil /etc/nginx/sites-available/sensorlens` replaces the vhost the guide’s own `tee` and `patch` lines are allowlisted to edit.
- `sudo cp -a ./ /usr/bin/web/` writes a tree under `/usr/bin/`.
- `cd /usr/bin/sensorlens` and then `cp -a incoming/. .` passes both lines.
- `/dev/null` matches any path that begins with those characters, so `sudo cp -a ./ /dev/nullify/www/` passes.

The legitimate nginx and unit lines are already exact allowlist entries. The prefix exemption is what lets a new command through.

## 3. Gaps in testing

The brief has a full stack (local `site/` and `tests/v9i/sim_nginx.py`), Playwright at 390x844 and 320x568 in light and dark plus desktop `?mobile=0`, a pre-change baseline, device proof `cloud`, and proving artifacts. Lint and typecheck are `absent`. U8’s missing reload is part of R3-2.

**R3-6. medium. security-sensitive (deploy guard).** Appendix D’s 83 mutations and the 16 checks do not include a fence info string with a space, a four-backtick wrapper, a `<pre>` body, a list line indented fewer than four spaces, or `site/` / `rsync` split across a continuation onto a `SAFE_ABS` path. The reported run can pass while R3-3 and R3-4 are accepted.

## 4. Non-blocking suggestions

**R2-12. low. Still open.** The 44px rule needs a selector that beats `#sl2 .cta`, such as `#sl2 .sl2-cta .cta.on-card`. U4 checks overflow and does not check the used height.

**R3-7. low.** Section 9 tells the executor to commit the plan files under `docs/plans/`. Sections 0 and 4 say the lead already made that commit (i), and the executor’s first commit is the baseline fixture. An executor who follows section 9 adds a seventh commit and misses Acceptance 4.

**R3-8. low.** I13 names the Possiedo pieces for a wish-only kit. `corredo()` (1706-1708) also draws `coverageBlock()` between the "Scegli la fotocamera" button and the lens block. U7 does not say whether that empty coverage card stays.

CHANGES REQUESTED