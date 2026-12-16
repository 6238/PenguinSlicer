# Adversarial review of the Sentry plan, before the build

Reviewed Wed 2026-12-16 01:18 PT: [the plan](2026-12-16-sentry-plan.md) against
[the design](../specs/2026-12-15-sentry-design.md),
[its details](../specs/2026-12-15-sentry-design-details.md), [CLAUDE.md](../../CLAUDE.md) and
the code in this worktree (`feature/sentry`, one commit ahead of `origin/main`). "Plan N"
is a line of the plan. Nothing was run against Sentry, Railway, Cloudflare or Onshape. The
Sentry library is not installed in this worktree, so no claim about its inner behaviour was
checked.

Counts: 4 must-fix, 14 should-fix, 9 notes.

**Against what the owner approved.** No decision of the plan contradicts the approval: two
services send (the front server for itself, the relay, the page and the printer connector;
the slice service for itself), one project, the short never list, free text sent, the last
four characters of a serial number, the slice job's start, progress and finish lines, the
shares that hold the shared 5,000. The four must-fix findings are a secret reaching the
public repository, a command shipping needs that no unit builds, an "off" state that does
not turn sending off, and a state the setup command can leave that blocks every deploy.

## Must-fix

**1. The calibration run commits real answers of Sentry to a public repository, with
nothing that removes the DSN, the owner's mail address or the mirror's projects.**
Plan 384-385, 505-507, 516-518: `sentry-calibration` "writes their answers under
`deploy/tests/data/sentry/`", and "the first `sentry-setup` records the after-setup
answers". Those answers include the project's client keys (`key["dsn"]["public"]`, plan
494: the DSN itself), the organisation's member (the workflow mails "the one member", plan
373: a name and a mail address), and, for `sentry-usage`, "every project" of the
organisation (plan 376: the mirror's). The repository is public
(`deploy/settings.toml` line 9), the DSN is on the never list and "never committed"
(details 30), and the plan's only guard is on printed lines (`[removed]`, plan 373) and on
`settings.toml` (plan 445).
*Smallest fix:* unit D's recorder replaces by place before it writes (every key's `dsn`,
`secret` and `public`; each member's name, mail address and id; every project slug that
does not begin `penguinslicer`); one test in `tests/test_sentry_setup.py` plants each on
FakeSentry and fails when any is in a written file; and, as for scenarios, an agent who
did not record them reads the files before they are committed.

**2. `python -m penguin_front sentry-test` is built by no unit and held by no test, and
shipping cannot be called done without it.** Plan 528-529 and decision 7 (plan 572-576)
run it in the front container. Unit B1's deliverables (plan 72), its files (plan 85: no
`__main__.py`) and its tests (plan 252-276) do not name it; the slice service's twin has
all three (plan 74, 87, 331). `front/src/penguin_front/__main__.py` 28-50 has no such
command today.
*Smallest fix:* add it to B1 (deliverable, `__main__.py` in "Works in", a row
`tests/test_sentry_test_command.py` as C1's: one error with fingerprint `[front, test]`
and one line, each ending in the mark, no record written to the state bucket, exit 1 on a
drop).

**3. The "safe off state" does not stop the sending.** Plan 666-672 and 707: set
`PENGUIN_SENTRY_REQUIRED = "0"`, run `setup`, "with the DSN then emptied at Railway".
Two things undo it. (a) `setup` writes the DSN to every service marked `sentry_dsn = true`
(plan 372), so the next `setup` puts the emptied DSN back. (b) Every variable is written
with `skipDeploys: true` (`deploy/penguin_deploy/railway.py` 185-202), so a running
container keeps its DSN until a deploy; the plan names no deploy. As written, sending goes
on.
*Smallest fix:* the off state is `sentry_dsn = false` and `PENGUIN_SENTRY_REQUIRED = "0"`
in the settings file, by pull request; `setup` then removes `PENGUIN_SENTRY_DSN` from a
service not marked (one more test in `tests/test_setup.py`); then a deploy with
`--every-service`. For stopping at once, say that the client key is disabled at Sentry
(the senders then count drops and nothing else changes, plan 272), and give it a command
or name the interface call.

**4. `setup` can leave the requirement on with no DSN and report nothing wrong, and the
merge comes before the step that could fail.** `setup.py` 164-167 writes each service's
`variables` (the plan adds `PENGUIN_SENTRY_REQUIRED = "1"`, plan 371) before the DSN is
read; plan 372 has `setup` print `sentry: DSN not read, left as it was` "and go on" when
Sentry refuses. On the first run there is no stored DSN, so Railway then holds the
requirement without the address, and `setup` exits 0. No user is interrupted: the next
deploy fails closed and Railway keeps the previous release (`deploy.py` 84-88, both
services have `health_path`). But every deploy of `main` then fails, for this change and
any other, and plan risk 1 (plan 711-714) places the discovery "at step 4", after the pull
request is merged (plan 685-690).
*Smallest fix:* (a) `setup` writes `PENGUIN_SENTRY_REQUIRED` only once the service holds
a DSN (read now, or stored before), else exits 1 naming the service; a test for the first
run against a refusing FakeSentry. (b) Shipping step 3 states its condition: the pull
request is opened only after the calibration run's step 1 passed (project created, DSN
read, an issue resolved with the token).

## Should-fix

**5. Nothing keeps unit D's suite from reaching real Sentry.** `deploy/tests/` has no
`conftest.py`; `__main__.main` takes `os.environ` by default (`__main__.py` 106) and
`web.send` opens with `urllib.request.urlopen` by default (`web.py` 21). The agent's shell
holds `SENTRY_AUTH_TOKEN`. Details 33 has `deploy` read the DSN and send run
lines at every deploy, so each existing test in `tests/test_deploy.py` that injects only
Railway and Cloudflare would call Sentry once D lands. The front and slice suites get a
guard (plan 269, 325); D gets none.
*Smallest fix:* a `deploy/tests/conftest.py` that removes `SENTRY_AUTH_TOKEN` and makes
the default opener raise, with one test that it does.

**6. The deploy check's reading of `failing` belongs to no unit.** Plan 693-696 has the
deploy check show "`failing` empty"; details 684-686 have it "read `failing` into its
report". `front/src/penguin_front/deploy_check.py` (229-320 reads the joints report) is in
no unit's files, and `deploy/tests/front_standin.py` is not named in D.
*Smallest fix:* add `deploy_check.py` and its test to B2, and `failing` to
`front_standin.py` in D.

**7. The DSN's fixed form refuses the tests' own DSN.** Plan 181: the DSN "must match
`https://<32 hex>@<host>/<digits>`". The real-process and subprocess tests give a loopback
fake ingest (plan 276, 329), which is a plain HTTP server on port 0; `conftest.py` accepts
only a loopback DSN (plan 269). The two rules exclude each other. Plan 181-182 also does
not say what a malformed DSN does while the requirement is off.
*Smallest fix:* the form allows `http` and a port when the host is loopback; a malformed
DSN with the requirement off sends nothing and prints once (a row in
`test_sentry_settings.py`).

**8. The accepted line "written once by the following's thread" has three starts and no
plate configuration.** Plan 296 and decision 3 (plan 560-564). A following is started by
the submission (`slices.py` 102), by collecting at start (`collecting.py` 141) and by a
page's asking (`asking.py` 125); `Follower.follow` (`following.py` 156) receives the user
key, job, group and a description, not the plate configuration, and `repeat` is known only
in `slices.py` 107. So after a restart, or on the second front server at a deploy, the
thread either writes a second accepted line or cannot find the profile.
*Smallest fix:* fix the seam in the plan: only a following started by `slices.py` carries
what the line needs; add the two cases to `test_slice_accepted.py` (a following started by
the collector and one started by an ask write none).

**9. Files two units both edit that the plan does not name.** Plan 98-101 names
`settings.py`, `server.py`, `jobs.py` and `limits.py`. Also shared:
- `front/.../following.py`: B1 (exception fields of `following_failed`, line 335) and B2.
- `slice/.../web.py`: C1 (exception fields) and C2 (the start line's figures), plan 87-88.
- `front/.../app.py`: B1 owns it; B2's request timing needs a hook there (`before_request`
  168, `after_request` 212) or a wrapper of `app.wsgi_app` (line 166), and B2's list has
  neither `app.py` nor `connector_routes.py` (the connector's requests are timed too).
- `front/tests/conftest.py`: B1's, and B2's new loops need fixtures there.
- `slice/.../errors.py`: the kinds are there already (`SERVICE_CODES`, line 34). Unit A's
  check must parse that form while C1 is told to add "the kind of each code" (plan 87).
  Say that C1 leaves `SERVICE_CODES` as it is.
*Smallest fix:* add these to plan 98-101 with who merges second.

**10. Two units need what another produces, with no seam fixed.** (a) B2's sweep finish
line carries "what `sentry.counts_since_last()` gives" (plan 220, 301), but B2 may not
touch or import `sentry.py` (plan 86) and it does not exist in B2's worktree. Fix: the
sweeper takes a `counts` callable that gives `{}` by default; J3 holds the wiring. (b) B2's
failure check reads the relay's `last_tick_at` (plan 89, details 682), which R builds;
no join test holds it. Fix: a row in J3 or a J5 (B2, R): the real relay's `last_tick_at`
late gives `background_work_late`.

**11. Unit R's test paths are wrong, and its files are incomplete.** The relay's tests
live in `delivery/relay/tests/` (`test_relay_telemetry.py`, `test_relay_log.py`, ...);
`delivery/tests/` holds the tests of the halves together. `delivery/tests/test_telemetry.py`
(plan 361) does not exist. R's "Works in" (plan 89) lacks `delivery/relay/tests/` and
`deliveries.py`, where a delivery job's state is kept.
*Smallest fix:* correct the six paths and the file list.

**12. Guarantees with no named test.**
- The slice service's source limit, "one slice job, its failure" (design 180-182): C1's
  order test is "the same list as B1, without the connector and sweep cases" (plan 320),
  which leaves the slice job's case out.
- The incident id on the slice service's lines (details 121-124): only the front server's
  `test_log.py` is named (plan 259, 468).
- `front.sign_in_unavailable` as an error with no identity (details 147, 241): absent from
  B1's row list (plan 258), where "a code without an identity gives nothing" would swallow
  it.
- Titles under 100 characters for the slice service's and the deploy command's titles:
  plan 468 names the front server's `test_sentry_titles.py` only.
- The contract test in the front server and the slice service: plan 136-139 and J4 (plan
  429) promise that each suite reads `sentry-events.json`; only D names a file (plan 379).
- The wizard's kinds: details 221-222 have `check_user_words.py` check the slice
  service's and the wizard's tables; unit A checks the slice service's only (plan 71, 246).
- The delivery job's finish figures: details 534 name `fetch_s`, `upload_s`, `print_s`;
  the relay writes `to_printer_s` and `printed_s` (`service.py` 1364-1365). No unit builds
  or tests either set, and it is not in the plan's list of disagreements.
- The deploy command's replacement of `SENTRY_AUTH_TOKEN`, the DSN and the owner's values
  in its own lines (details 719-720): `test_sentry_send.py` plants values only in a failing
  step's output (plan 374).
- The setup refusing an organisation with more than one member (details 898): plan 477
  says "members read, never changed".
*Smallest fix:* one row each in the unit tables; for the delivery figures, a tenth
disagreement naming the fields used.

**13. Tests that could not fail.**
- Unit A, row 3 (plan 248): the example is only parsed. J4 fails when code writes a name
  the example lacks, never when the example names what no code writes or differs from the
  details. Fix: the three contract tests compare both ways (the example's names for a
  sender equal the names its `ROUTES` and builders give).
- "The page and the connector import no Sentry library" (plan 444): `make -C wizard test`
  and `make -C onshape test` "unchanged" look for nothing. Fix: the same `ast` or text
  check over `wizard/src/`, `onshape/src/` and `delivery/connector/`, in one named test.
- "No shape between components changes" (plan 478): the previous-release examples cannot
  fail on the two shapes that do change for an older front server, the newest record's
  `stopped_at` and the joints report's `failing`. Fix: one row in `test_newest.py`: a
  record with `stopped_at` is read by the code path of today.
- "The owner has nothing to do" (plan 479): no check; drop the row or call it a statement.

**14. Tests whose length a real interval may set.**
- The real-process test waits for "a line sent from the background round" (plan 276). The
  round's candidates are the summary (`PENGUIN_SENTRY_SUMMARY_S`, whole seconds from 1,
  plan 185), the record's write (a constant 60 s) and the load line (60 s). Only the
  flush has a fractional setting. Fix: name the line and let its interval be set to a
  fraction of a second.
- "A timeout of 1 s on the stand-in waiting on the test's event" (plan 348): say that the
  limit is met on the fake clock, or it is one real second set by the production timer.

**15. The traps cite a review that is not in the repository.** Plan 9-11, 278-284,
305-307, 333-336 cite findings 1, 2, 6, 10, 14 and 15 of
`docs/orchestration/before-other-teams/reviews/sentry-before-build-review.md`. The folder
`reviews/` is absent from this worktree and from this checkout's `origin/main` (its newest
merge is PR 165, with no PR 164 among them); the
conventions brief the details cite is absent too (plan 655-656).
*Smallest fix:* merge PR 164 and bring it into `feature/sentry` before unit A starts, or
write each cited finding's sentence into the trap.

**16. The calibration run's planted values do not fit two of the three senders.** Plan
536-539: "the test sends carry the planted serial number, address and token in their
text, and the read-back fails if any arrived". The slice service's gate replaces only the
DSN, its key and address shapes (plan 323; design 312: "the slice service holds none"),
and a serial number is replaced only when it is in hand (details 731-733); the front
server's command runs in a process with no relay. So the slice service's test send fails
the read-back by design. Also the second `sentry-test` after the resolve "reads back all
three errors" (plan 530-540), which needs all three sent again: more than the six errors
plan 512 counts.
*Smallest fix:* say what each command plants (slice service: the DSN's key and an
address; front server: those, and a serial number and an access code passed as values in
hand), and that the second run sends and reads only the resolved issue's sender.

**17. Checks with no make target.** The calibration run's steps 3 and 4 (the two
`railway ssh` commands, the marker and the kill, plan 524-545); the DSN's rotation
(`sentry-setup --new-key` has no `ARGS=` in plan 381-385, and revoking the old key has no
command at all, details 657-660); unit E's check ("every link resolves", "a reviewer
finds no document", plan 419-420); the parse of `sentry-events.json` (plan 248 names no
script).
*Smallest fix:* `sentry-setup ARGS=`, a `sentry-revoke-key` target, and a script under
`deploy/` for steps 3 and 4 so that the service, environment and project are named by
code, as [CLAUDE.md](../../CLAUDE.md) asks of every Railway command.

**18. The "record of a previous release" is not what the previous release writes.** Plan
292 and details 253: "a record of a previous release (no `round`) sends nothing". Today's
record already carries `round` (`newest.py` 124-127) and never `stopped_at`. A front
server of today's release that stopped cleanly and was replaced later than the stale bound
(a rollback, then a deploy forward after a crash) is reported "restarted without a stop".
*Smallest fix:* the test's record is shaped as today's; the new release is recognised by
a field only it writes (for example `stops_marked`), and a stale record without it sends
nothing.

## Notes

19. **Decisions and disagreements, checked against the code.** True as stated: the sweep
    takes only two-segment names (`sweep.py` 109-112), and nothing else lists `sliced/`;
    `claim` writes without reading (`newest.py` 159-177); the two lines that bypass
    `write_as` (`log.py` 222-250); `_write_lost` writes `sliced_file_lost`
    (`following.py` 558-579); `load.py` reads `VmRSS` only; `tick_failed` carries text
    (`service.py` 573-577); `walk_identity.py` line 10; `setup` writes no empty value
    (`setup.py` 166); the joined suite's servers lose every `PENGUIN_*` variable
    (`together/joined/servers.py` 40). One claim is loose: `asking.py` and `printer.py`
    write the event `refused` with the reason `slice_unknown`, not the event
    `slice_unknown`, which only `following.py` 393 writes. Decision 4 is sound all the same.
20. **The kill step is not free for users.** Plan 735-737 says it "costs a user nothing"
    while no slice job is listed. A submission during the restart is refused. The design
    approved the step; say the cost.
21. **"Slicer errors in full" and the cut at 8,192 characters** (plan 260, details 366):
    the cut is the details' and the log bucket keeps the whole text; name it to the owner
    as the one limit on "in full".
22. **The secret watch.** Plan 280-282 lets the planted test keep its values from
    `tests/secret_watch.py`. Keep the exemption to the planted values of that one file and
    say so there; the watch for every other test is unchanged.
23. **`printer_messages_near_ceiling` "when a printer passes 80 percent"** (plan 160, 361):
    the day's bytes are counted for each connector (`telemetry.py` 638) and no printer id
    exists until several printers; the field `printer` has no source yet.
24. **The thresholds' review after two weeks** (design 241-242) has no home; it needs a
    backlog entry in unit E.
25. **The gathering's planted test** goes through `Log.gather` (plan 259); the details ask
    for the real `gathering` with the fake slice service (details 827-828).
26. **Other files name the retired reports:** `front/Makefile` and
    `front/tests/test_log_reading_walk.py`; neither is in B2's list.
27. **Seven worktrees at once.** Each front worktree installs an environment (plan
    102-103); a slice worktree needs only `sync`, not `install`, which also fetches the
    pinned Orca. Say so, for the disk.

## The six checks, in one line each

1. **Verification:** the section exists and walks the design; gaps are findings 12, 13,
   14 and 17.
2. **Decisions (21) and disagreements (9):** code claims true but one loose (note 19);
   none contradicts the approval; decision 3 needs finding 8, decision 9 finding 7,
   disagreement 9 finding 3; one disagreement is missing (the delivery figures, finding 12).
3. **Units:** unit A's names are enough for the events and fields; they are not enough for
   the files (finding 9) and two seams (finding 10); nothing else is used twice at once.
4. **The gate:** one gate in each service with the `ast` test; the deploy command's own
   lines lack a planted test (finding 12); no repository security rule is weakened, but
   finding 1 would put a secret in the repository.
5. **Shipping:** a deploy at any moment interrupts no user (a refused start keeps the
   previous release); the requirement before the address is possible and only blocks
   deploys (finding 4); off does not work as written (finding 3).
6. **The calibration run:** outside every suite, a handful of events, before the deploy is
   called done; findings 1, 16 and 17.

## The standing lenses

- **1 Identity and entities:** finding. The lost slice job's mark changes name
  (`sliced/sentry/lost/<job>.json`), which differs from the design's table "New entities
  and identifiers"; the plan says so (disagreement 2), and the hand-off should point the
  owner at it. The mark of `sentry-test` has no stated form. No ephemeral id becomes a key.
- **2 Single source of knowledge:** finding. `sentry-events.json`, each sender's `ROUTES`
  and the details' tables hold the same names, guarded one way only (finding 13); the
  wizard's kinds are left unguarded (finding 12). The relay's kind reaching the front
  server as `error_kind` on the line, with no table typed again, is the right shape.
- **3 State layer and caching:** pass, with finding 18. Checked: both records of faults
  sent are rebuildable and written conditionally with a merge; the mark is written
  `if_absent`; `stopped_at` is written under the marker; the counts kept in memory are said
  to be lost at a restart. One remembered step remains, resolving an issue after its fix,
  which the design approved and `sentry-recent` backs.
- **4 Config, secrets and environment:** findings 1, 3, 4, 7. Each new setting has a
  home, a typed read and a refusal; the rotation lacks its revoke command (finding 17).
- **5 Layering and placement:** pass, with finding 6. Checked: one module imports the
  library in each service; the relay, the page and the printer connector stay free of it;
  the deploy command's sender is standard library; the two new open routes are stated.
- **6 Succession:** pass. Checked: the two reports go with their functions and tests, the
  backlog entry is removed, and unit E lists the documents, [CLAUDE.md](../../CLAUDE.md)
  and the look's command; note 26 names two files more.
- **7 Vocabulary and naming:** pass. Checked: the plan's five terms are defined once and
  used so; "DSN" (plan) and "address" (design) name one thing, and the plan should say so
  once.
- **8 Security invariants:** findings 1 and 5. Checked: the new outbound channel passes
  the gate, with planted tests on each path of the two services; free text sent is the
  owner's decision; no guardrail moves out of code.
- **9 Proportionality:** pass. The plan adds, beyond the design, one required setting's
  `0` form and one path change, both cheap. Costs to name to the owner: the required
  setting blocks every deploy while the address is absent; turning off takes a pull
  request, `setup` and a deploy; the resolve after each fix. Real but not worth more than
  the line given: finding 18 and note 23.
