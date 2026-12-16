Reviewed plan v7 and brief v4 against `theDavidCoen/sensorlens` at `ddb62d300a813d3ba0efb0d1ed64202baca5787a`. `docs/DEPLOY.md` there is sha256 `ace7175219a6562e132cb69a63c73da536c81b93015a2eaf66dfc84e37b35a36` (280 lines). `resultStep` is 1446-1482, `save` returns at 418-420 while `holdStores` is set, `applyImport` is 375-387, `resetKit` is 389-402, `loadExample` is 4160-4201, the example button is 1695, the example-banner `Azzera` is 1688, `hold-yes` is 3710-3713, the reset handler is 3715-3718, and the file import is 3901-3926. After a failed parse, boot calls `keepUnreadable` (4231-4233); `copyIsSafe` (304-311) is then true, so a chosen file calls `applyImport` immediately and does not wait for `hold-yes`. Appendix C’s `FILE_OP`, `TARGET`, `space_run_in_quotes`, and `order_ok` were run as stdlib Python, and the quoted-continuation case was run under bash. Round R7 fix bar: critical and high, plus every security-sensitive finding.

## R6 re-check

- **R6-1. Fixed for the example wipe.** `loadExample` no longer clears the lists in any state, and it still does not clear the hold, so `save` writes nothing and a reload restores the unreadable kit. With only ids `knownBody` rejects, the empty card at 1695 is shown, which is the button S14(a) taps. S14(d) is the confirmed `restart-hold` then `hold-yes` path and removes the key. The example-banner `Azzera` is the same `reset` handler: during a safe hold it is the S14(c) keep, and on a readable kit it is the S9 wipe. S14 does not click the banner after the example. Leaving the lists in place is consistent with I1 and S12 (the example body is active and in no list; unknown ids stay on disk and are not drawn). The confirmed-flag wording is not fixed. That is R7-1.
- **R6-2. Fixed for the forms it named.** `sudo cp -p` from `<BACKUP_DIR>`, `cp -p -L` before the path, and a restore whose extension changed all hit `FILE_OP` and `TARGET` and are not in `FILE_OPS`. `order_ok` counts a leading-space fence and an indented `sudo cp`, and it rejects an extra `sudo cp` inside section 3. A fence that sits before `## 3. Rollback` does not: `order_ok` returned true for a `cat > <DOCROOT>` fence placed there. `FILE_OPS` is 16 lines and matches Appendix A’s document order (install, chown, the sed|tee line, `install -d` of the backup dir, the two `cp -a` backups, the three `<prev>` backups, the section 3 restores, the assetlinks backup, the three 4.4 restores). That size is reviewable. The regex does not implement the “any entry that runs cp” sentence for the attacks below. That is R7-2.
- **R6-3. Fixed on one physical line.** Two spaces inside single quotes, double quotes, an unclosed quote, and a quote in a comment are refused. An apostrophe in prose fails closed. A backslash inside double quotes skips the next character, and the quote state is not carried across a continuation. That is R7-5.
- **R6-4. Fixed for isolation.** `load_allow` keeps only `[doc]` and `[doc#block]`. A missing section fails `check` because the allowlist is empty. A header typo is not that document’s section, and `lint_headers` rejects a name that is not in `DOCS`, a missing file, an unknown block, a repeat, and a line that is not a header, comment, blank, or `+ entry`. Section 8’s instruction to append another document’s line to `FILE_OPS` does not match `lint_allowlist`. That is R7-3.
- **R6-5. Fixed for the two holes it named.** S14 taps the example during the hold. The 18 R6 forms are in Appendix D and are rejected by the pin and, after regeneration, by the lint. The attacks in R7-2 are not in that set. That is R7-4.
- **R6-6. Fixed.** `#sl2 .sl2-cta .cta.on-card svg.i` is one id, three classes, and two elements, so it beats `#sl2 svg.i` at `v2.css` 28 (24px). Rules 113 and 117 set the button box, not the icon. The sticky buy link at 906 is already 18px on a different selector. At a 390px viewport the half-row button is about 147px; dropping the icon from 24px to 18px leaves more than the 4px R6 measured. U4 asserts the used size. Line 390 is a select rule and does not size this icon.

## 1. Blocking issues

**R7-1. high. security-sensitive (storage key, backup and import).** Plan I18, against `app.js` 3710-3713, 3715-3718, and 3917-3926, and against S14(e).

I18 says a confirmed replace is `hold-yes` or any user-chosen backup file, and that `hold-yes` calls `resetKit(true)`. The same paragraph then says that during the hold, with no confirmation, a file that has no bodies section leaves the lists alone. On the hold produced by boot, `copyIsSafe()` is true, and the file handler calls `applyImport` immediately. That call is a user-chosen file, so the first sentence clears the key, and it is also the import S14(e) says must keep the key. Both cannot be implemented. The plan never says whether that immediate call passes `confirmed` true or false.

`hold-yes` is two actions today. When `S.holdAsk === "import"` it calls `applyImport(pendingImport)` and returns. Only the other branch calls `resetKit()`. A reading that makes `hold-yes` only `resetKit(true)` drops the confirmed import.

The safe-copy parenthetical cites 3716-3717. Line 3716 is `if (holdStores && !copyIsSafe())`, which does not call `resetKit`; it asks first, because the unreadable kit has no safe copy. The call is the next line, and that line also runs when there is no hold. The keep-lists rule has to be “`holdStores` was true on entry and `confirmed` was not passed”, inside `resetKit`, and the unsafe branch has to stay a prompt.

## 2. Missing definitions and edge cases

**R7-2. medium. security-sensitive (deploy guard).** Plan 3.8 and Appendix C `FILE_OP`, `TARGET`, and `order_ok`. These lines are not in `FILE_OPS`. After the allowlist is regenerated from them, the pin matches and `lint_entries` reports nothing:

- `cat x > <DOCROOT>/obiettivi/lenses.json`
- `printf '%s\n' x > <DOCROOT>/obiettivi/lenses.json`
- `awk 'BEGIN{print 1}' > <DOCROOT>/obiettivi/lenses.json`
- `sudo /bin/cp -a /tmp/x <DOCROOT>/obiettivi/lenses.json`
- `sudo /usr/bin/install -m 644 /tmp/x <DOCROOT>/obiettivi/lenses.json`
- `sudo c\p -a /tmp/x <DOCROOT>/obiettivi/lenses.json`
- `TARGET=<DOCROOT>/obiettivi` and then `sudo cp -a /tmp/x "$TARGET/"`
- `cd <DOCROOT>/obiettivi` and then `cp -a ../b/. .`
- `sudo cp -a /tmp/x /srv/sensorlens/obiettivi/lenses.json`
- `sudo install -m 644 /tmp/x <docroot>/obiettivi/lenses.json`

`/bin/cp` and `/usr/bin/install` miss `FILE_OP` because `/` is in the lookbehind. `c\p` is not the substring `cp`. A spaced `>` is not the glued-redirect shape (`>>` is, because the two brackets touch). `TARGET` matches only the literal `<DOCROOT>` or `<BACKUP_DIR>` on that same entry. 3.8 says an entry that runs `cp` or `install` and names those placeholders is refused unless it is one of the 16 strings. These run those commands, or they write the same files, and the lint accepts them. `order_ok` is limited to sections 3 and 4.4 and to lines that already contain `<DOCROOT>`, so the fence before section 3 is invisible to it. The pin still rejects the line until somebody regenerates the allowlist. That regeneration is the case R6-2 was written to close.

**R7-3. medium. security-sensitive (deploy guard).** Plan section 8, against Appendix C `lint_allowlist` and `load_exceptions`. Section 8 tells WMSE-25 to add its `<DOCROOT>` file-operation line to `FILE_OPS`. `found == FILE_OPS` is computed only from `docs/DEPLOY.md`’s document scope. Appending a line that is not in that scope makes `found != FILE_OPS`, so the DEPLOY.md lint fails. `load_exceptions` unions every document, and `lint_allowlist` then requires each exception to be an entry of DEPLOY.md. An exception that exists only under `[docs/play-android-app.md]` fails the DEPLOY.md lint. WMSE-25 cannot follow section 8 as written. Adding the document to `DOCS`, adding its `[path]` section, and adding its `check()` call do match the code.

**R7-5. low. security-sensitive (deploy guard).** Appendix C `space_run_in_quotes` and `norm`. The check runs on each physical line and does not keep quote state across a backslash join. For this document:

```bash
echo "foo\
  bar"
```

neither physical line has two spaces inside quotes, so the new check does not fire. The guard joins and normalises to `echo "foo bar"`. Bash prints `foo  bar` (two spaces). A backslash inside double quotes also skips one character, so `echo "a\  b"` is not flagged and normalises to `echo "a\ b"`. No fenced line in Appendix A has a space inside double quotes, so this does not retarget a current command. The pin can still match a reviewed line while the shell sees a different quoted argument. The `sh -c` line is single-quoted; extra spaces there are collapsed by the inner shell.

## 3. Gaps in testing

The brief has a full stack (local `site/` and `tests/v9i/sim_nginx.py`), Playwright at 390×844 and 320×568 in light and dark plus desktop `?mobile=0`, a pre-change baseline, device proof `cloud`, and proving artifacts. Lint and typecheck are `absent`. No class is `skipped`.

**R7-4. medium. security-sensitive (storage key, deploy guard).** S14(e) says “in the hold, importing” and does not say that the copy is safe, so the immediate `applyImport` is what runs, or that `hold-yes` was clicked, which is the unsafe-copy path. S14(a) and S14(b) stop before the example banner’s `Azzera`. Appendix D’s regenerated-allowlist cases do not include a spaced `>`, `/bin/cp`, `c\p`, or `cd <DOCROOT>` followed by a relative `cp`. Those 183 mutations can pass with R7-2 in place.

## 4. Non-blocking suggestions

**R7-6. low.** Appendix B’s header still says `deploy_guard.py v6`. The module in Appendix C is v7.

**R7-7. low.** I3 says the first owned body is still the active body after a reload. Section 2.3 says that during the hold `save()` does not write that activation, and U14 locks the kit string. One cross-reference keeps an executor from writing `sensorlens.v2` in order to satisfy I3. The dock uses the same `addOwnedBody` path; U14 covers `body-add` and `bought-body`, not `dock-own`.

CHANGES REQUESTED