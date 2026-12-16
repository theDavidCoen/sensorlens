Reviewed plan v9 and brief v4 against `theDavidCoen/sensorlens` at `ddb62d300a813d3ba0efb0d1ed64202baca5787a`. `docs/DEPLOY.md` there is sha256 `ace7175219a6562e132cb69a63c73da536c81b93015a2eaf66dfc84e37b35a36` (280 lines). `copyIsSafe` is 304-311, `keepUnreadable` returns at 320-321 before `storageSet`, `applyImport` is 375-387, `resetKit` is 389-402, `save` returns at 418-420, `hold-yes` is 3710-3713, `reset` is 3715-3718, and the file handler is 3901-3926. `plainObject` is 451-455 and `cleanBodyId` is 457-460. `line_scan` was run as Python against the ten continuation lines of Appendix A and against bash 5.2.21. Round R9 fix bar: critical and high, plus every security-sensitive finding.

Goal, scope, and out of scope are unambiguous. The plan matches the named functions on this commit. David’s exemption, risk, data collection, and account lines are in the brief. Full stack, Playwright devices, baseline, and proving artifacts are specified. Device proof is `cloud`. Lint and typecheck are `absent`. No implementation has started.

The R7-2 completeness rebuttal stands. A spelling the lint misses, visible in a regenerated allowlist, is not a defect. No layout below puts a line into `docs/DEPLOY.md` with no allowlist diff, and none hides a command from a reviewer of that diff.

## R8 re-check

- **R8-1. Fixed.** I18 is the only import rule. I21, 2.1, 2.2, 2.4, S6, and S14 (f) use it. Sections 11 and 16 still quote the old “empty lists” wording and mark it superseded by R8-1. `L.isValidBodiesSection` is implementable: plain object as in `plainObject`, own keys exactly `v`, `owned`, and `wish` (`Object.keys` lists an own `__proto__` from `JSON.parse`), `v === 1`, both arrays, every element a string `cleanBodyId` accepts. Duplicates, an id in both lists, and length over 40 stay valid; `parseBodies` then keeps the first 40. A section it accepts cannot fall through the storage reject-to-empty path. S4 still round-trips, because the page writes `serializeBodies`. Answer 10 is kept: an invalid section does not drop ids.
- **Walk (i) to (v).** The handler sets `pendingBodies` only after `adoptKit` succeeds, before the hold branch. Invalid or missing `bodies` yields `null`. `applyImport` touches the lists only when `pendingBodies !== null`. (i) `v: 2`, (ii) no `v`, (iii) a non-object, an own `__proto__`, or a bad element, and (v) no field leave the stored key byte-equal, on the immediate call and on `hold-yes` (3711). (iv) a valid empty section is not null, replaces both lists, and removes the key. A parse failure returns at 3912-3915 and does not assign `pendingBodies`. S6 and S14 (f) are implementable: seed the key, then import; the unsafe copy removes every `sensorlens.v2.unreadable` key, stubs `setItem` so `copyFailed` becomes true, and asserts the prompt before `hold-yes`. Section 2.3’s “only by … a bodies section” is an upper bound and cites I18.
- **R8-2. Fixed.** On each of the ten Appendix A continuations, `line_scan` continues only when the last character is an unquoted backslash, and the join keeps ` \ `. The `#` inside the `sed` single quotes is not a comment. The `curl -w '%{http_code}\n'` backslash is a quoted letter and is not an inner unquoted backslash. No line of Appendix A needs an inner unquoted backslash. Attack 1 and attack 2 are `BACKSLASH-BEFORE-TRAILING-SPACE` (no continuation). Attack 3 is `COMMENT-ENDS-IN-BACKSLASH` (the next line stays its own logical line and the document is refused). An escaped final `\\` is `BACKSLASH-NOT-AT-END-OF-LINE`. A real `&&` split, a removed continuation, and a re-wrap change the kept ` \ ` and fail the real allowlist. Bash on those ten lines is the joined command with ` \ ` removed.
- **Layouts where the logical line and bash differ, and why none is a bypass.** A backslash then spaces: both refuse to continue; the guard also refuses the document. A `#` after space, `;`, `&`, `|`, `(`, `)`, or at the start of the line: bash runs the next line, and the guard refuses the comment. A `#` after `<` or `>`: the guard would join, bash reports a syntax error and does not run the next line. An unclosed quote that also ends in `\`: refused. An unquoted heredoc eats a following `\` and may swallow the delimiter; the following lines remain separate logical lines, so a command there is visible and, if it is only heredoc text, bash prints it instead of running it. `echo <\` is a real mismatch: the guard joins, bash does not, and the next line runs alone. The `<` remains in the normalised line, so the real allowlist does not match, and a regenerated entry shows the next line’s words. A site-touching second command also fails `needs_exact`. That is an allowlist diff a reviewer can see, which is the boundary the rebuttal already states.
- **R8-3. Fixed.** Appendix D has the three attacks, the escaped backslash, the three layout controls, and spaces after each of the ten continuation backslashes, and S6 and S14 (f) seed the key for (i) to (v). The full 218-mutation script was not re-executed here. The scanner and the bash cases above were.
- **R8-4. Fixed.** Section 3.8 says Appendix C, v9.
- **R8-5. Fixed.** S14 (d) removes every `sensorlens.v2.unreadable` key before the stub. That matches the return at 320-321, which leaves `copyFailed` false when a stored copy already equals `heldRaw`.

## 1. Blocking issues

None.

## 2. Missing definitions, open issues, and edge cases

None.

## 3. Gaps in testing

None. The brief has a full stack (local `site/` and `tests/v9i/sim_nginx.py`), Playwright at 390×844 and 320×568 in light and dark plus desktop `?mobile=0`, a pre-change baseline, device proof `cloud`, and proving artifacts. Lint and typecheck are `absent`. No class is `skipped`.

## 4. Non-blocking suggestions

**R9-1. low.** Section 3.8 still says 49 checks and 65 violations for the old file. Appendix D’s header says 54 checks and 67 violations. The test only requires at least 10 violations, and the executor copies Appendix D, so the two sentences do not change the guard.

ACCEPT