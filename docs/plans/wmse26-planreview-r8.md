Reviewed plan v8 and brief v4 against `theDavidCoen/sensorlens` at `ddb62d300a813d3ba0efb0d1ed64202baca5787a`. `docs/DEPLOY.md` there is sha256 `ace7175219a6562e132cb69a63c73da536c81b93015a2eaf66dfc84e37b35a36` (280 lines). `copyIsSafe` is 304-311, `keepUnreadable` 313-327, `storageSet` 181-182, `applyImport` 375-387, `resetKit` 389-402, `save` returns at 418-420, the example button is 1695, the example-banner `Azzera` is 1688, `example` / `hold-yes` / `reset` are 3706-3718, the file handler is 3901-3926, `loadExample` is 4160-4201, and boot calls `keepUnreadable` at 4231-4233. The join, `norm`, and `quote_problems` from Appendix C were run as stdlib Python. Bash ran the continuation cases. Round R8 fix bar: critical and high, plus every security-sensitive finding.

## R7 re-check

- **R7-1. Fixed for the four call sites.** They match the code. `loadExample` (3706, 4160-4201) never reads a bodies key. The `reset` handler asks only when `holdStores && !copyIsSafe()` (3716) and otherwise calls `resetKit()` with no argument (3717), including when there is no hold. `hold-yes` keeps both branches (3711 import, 3712 reset). The file handler asks only on an unsafe copy (3918-3924) and otherwise calls `applyImport(parsed)` at once (3926). `restart-hold` (3708) is the non-import `hold-yes` branch. The new rule text is not one rule. That is R8-1.
- **R7-2. The completeness rebuttal holds.** A spelling the lint misses, accepted only after the allowlist is regenerated, is not a defect under the stated property. The ten forms named in R7-2 all hit `needs_exact` (`redirection`, `cd`, `variable`, `path-qualified binary`, `backslash`, or a file-operation word after quotes and backslashes are stripped). `order_ok` calls `unlisted_file_ops` on the whole document. A different hole bypasses the pin with no allowlist diff. That is R8-2.
- **R7-3. Fixed.** `FILE_OPS` is a dict, `load_exceptions` is one set per document, and `lint_file` lints each document against its own list. A second document gets its own key and its own exceptions header. The `docs/DEPLOY.md` list stays put. Section 8 matches that.
- **R7-4. Fixed for the branches it names.** S14 (a) through (e4) maps onto the four ways: example during the hold and on a readable kit, banner `Azzera` on a safe hold, unsafe prompt plus `hold-no`, `restart-hold` / reset prompt then `hold-yes`, safe-copy import with and without a bodies section, unsafe import then `hold-yes`, and a no-hold 2.3.0 import. The unsafe stub is feasible: `storageSet` returns false when `setItem` throws (181-182), and `keepUnreadable` sets `copyFailed` (326), which makes `copyIsSafe` false (306). U14 names `dock-own`.
- **R7-5. Fixed for quotes.** The 15 `quote_problems` cases in Appendix D match the function. A backslash plus a letter inside single quotes stays legal. A continuation that ends inside quotes is refused. The DDNS `sh -c` line is one physical line, and the allowlist entry is that same line. Backslash-space outside quotes is R8-2.
- **R7-6. Fixed.** Appendix B’s header says `deploy_guard.py v8`.
- **R7-7. Fixed.** I3 says the hold activation lasts for the session only, because `save` returns at 418-420, and it tells the executor not to write `sensorlens.v2`. U14 covers `body-add`, `bought-body`, and `dock-own` and locks the stored kit string.

## 1. Blocking issues

**R8-1. high. security-sensitive (storage key, backup and import).** Plan I18, against 2.1, 2.2, 2.4, I21, and S6, and against S14 (e2) and (e4).

I18’s `applyImport` rule is two rules in one sentence. A file whose `pendingBodies` is not null after `parseBodies` replaces the lists, and an empty section counts. A 2.3.0 backup, or a `bodies` value that does not parse, leaves the lists. `parseBodies` never returns null. Section 2.2 says it never throws and returns a fresh object, and step (1) of 2.1 turns a bad `v`, a non-object, and a blocked key into `emptyBodies()`. A hostile `{"v":2,"owned":["sony-a1"],"wish":[]}` and a valid empty `{"v":1,"owned":[],"wish":[]}` are the same object after `parseBodies`. The parenthetical replaces on both. The “does not parse” clause leaves the hostile one alone. Those cannot be implemented together.

The rest of the plan splits the same way. I21 and 2.1 say a `bodies` field without `"v":1` imports as empty lists. S6 says that field gives empty lists. Section 2.4 says a 2.3.0 backup with no `bodies` empties the lists. Section 16, I18, and S14 (e2) and (e4) say that same backup leaves the key byte-equal. S14 can pass only on the leave reading, so an executor who follows 2.4 fails S14. S6 never seeds an existing key, so it passes whether hostile input replaces with empty or leaves a key that was already empty. Nothing locks a phone that already has body lists and then imports a hostile `bodies` field. One reading wipes ids the user did not clear. Answer 10 and I20 do not choose between them.

The four call sites themselves are consistent: every import goes through that one function, in the hold and outside it.

**R8-2. high. security-sensitive (deploy guard, deploy documentation).** Plan 3.8 rule 2 and Appendix C `logical_lines` and `quote_problems`. This is not a lint spelling. The ordered pin stays green, and the allowlist does not change.

`logical_lines` treats a physical line as a continuation when `rstrip(" ")` ends in `\`. Bash continues only when the backslash is the last character. A backslash, then spaces, then a newline ends the command. `quote_problems` does not flag a backslash outside quotes. `norm` then deletes the break, so the pinned line is unchanged.

On the allowlisted line `sudo nginx -t && sudo systemctl reload nginx # if nginx -t fails: restore the .bak files and stop`, this document normalises to that same line and has no quote problem:

```bash
sudo nginx -t && \ 
sudo systemctl reload nginx # if nginx -t fails: restore the .bak files and stop
```

Bash, with `nginx -t` returning 1:

```text
NGINX-FAIL
RELOAD-RAN
done:0
```

A real continuation does not run the reload. The split runs it anyway. The pin’s sequence, order, and multiplicity match, so there is no allowlist diff for a reviewer to accept or reject. The same split is a trailing-space edit on a real Appendix A continuation (the updater `install` lines and the `sed | tee` lines). The plan calls trailing spaces a free edit. Adding two spaces after the first `\` of that `install` block keeps the normalised line identical. Bash stops the continuation, `install` reports `target ' '`, and the next physical line runs on its own (`INSTALL_DIR: No such file or directory`).

The same join presents a following command as a comment. `# keep this \` plus a newline plus `echo x > /etc/nginx/sites-available/sensorlens` becomes one logical line, `# keep this echo x > /etc/nginx/sites-available/sensorlens`. Bash runs `echo` and writes the vhost (`# comment \` does not swallow the next line: `PWNED` prints). `needs_exact` is false on that line because `/etc/nginx` is not a site mention and the `>` is spaced, so the lint accepts it once the allowlist is regenerated. The reviewer of that diff is shown a comment.

## 2. Missing definitions and edge cases

None beyond R8-1. The four hold paths, the cap, and the per-document `FILE_OPS` entry for WMSE-25 are specified.

## 3. Gaps in testing

The brief has a full stack (local `site/` and `tests/v9i/sim_nginx.py`), Playwright at 390×844 and 320×568 in light and dark plus desktop `?mobile=0`, a pre-change baseline, device proof `cloud`, and proving artifacts. Lint and typecheck are `absent`. No class is `skipped`. The old `docs/DEPLOY.md` hash matches the fixture named in Appendix D. The 201-mutation script was not re-executed as a whole. The functions above were.

**R8-3. medium. security-sensitive (deploy guard, storage key).** Appendix D’s free-edit controls are a blank line and spaces inside `sudo chown`. They do not put spaces after a continuation backslash, and they do not split an `&&` line. That suite can report 0 failures with R8-2 in place. S6 does not seed `sensorlens.v2.bodies` before a `bodies` value with no `v` or with `"v":2`, so it does not choose a side of R8-1. S14 (e2) and (e4) lock only the missing-section case.

## 4. Non-blocking suggestions

**R8-4. low.** Section 3.8’s guard paragraph still opens with “Appendix C, v7”. The module, Appendix B, and Appendix D are v8.

**R8-5. low.** S14 (d)’s stub creates an unsafe hold only when no unreadable key already equals `heldRaw`. `keepUnreadable` returns at 320-321 before `storageSet` when a copy is already there, and `copyFailed` stays false.

CHANGES REQUESTED