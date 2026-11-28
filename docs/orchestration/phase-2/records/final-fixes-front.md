# Batch final-fixes-front: the final review's findings on the front server and the joined suite

Built Sat 2026-11-28 on the branch `phase-2/final-fixes-front`, from `origin/main` at
7c91112, with `origin/main` merged in again before the pull request. The batch fixes the
findings of the final review on the front server (the reviewers' file on the front server,
thirteen findings) and the first finding of their file on the contracts (the limit on a
sliced file being two byte counts). It kept to `front/`, `together/` and the front server's
two documents, [its guide](../../../../front/README.md) and
[its details](../../../../front/README-details.md); the contract's words on the limit
needed no change.

## The findings, one by one

Numbered in the order of the reviewers' file on the front server; the contracts' finding
is number 14.

1. **Six tests of the fast suite call the fixed default slice address** (blocking): fixed.
   Checked first: `tests/test_server.py`'s own `environ()` named no `PENGUIN_SLICE_URL`.
   Every test of the fast suite is now held by a guard in `tests/conftest.py`: a connection
   to the front server's default port (8600) or the slice service's (8640) fails the test,
   and is also noted, so that a connection made on a following's thread, which catches
   every failure and tries again, still fails the test at its end. Run with the guard and
   the old `environ()`, exactly the six tests the reviewer named failed and no other; with
   `environ()` naming an address where nobody listens, none.
2. **A raw waitress traceback when stopped with a stream open** (minor): fixed. Once
   stopping, a failure of waitress's wake-up pipe writes the line `answer_after_stop` once,
   not the traceback; before the stop it is raised as before. Not reproduced: three runs of
   the joined suite's two restart tests with a page's stream open, on the old code, showed
   no traceback; the reviewer's log shows a race. The wrapper is tested directly, and the
   joined suite now fails any stop of the front server whose output holds a raw traceback.
3. **The first load line reports threads in use with nothing connected** (minor): fixed.
   Reproduced in a test (53 of 60 threads "in use" at start). The front server now counts
   the requests in flight itself, from waitress's call to the close of the answer.
4. **The guide contradicts itself** (minor): fixed in the front server's documents. "Built
   so far, the first part of phase 2" is now "Built, the whole of phase 2 but the
   previous-release tests"; "the builder settles three figures" is gone, and the three
   figures (120 uploads and 30 submissions a minute, the ten-minute sweep) are rows of the
   guide's table of limits; the rule on the test of users at once says what it holds (forty
   streams, ten followings; the fifty idle daemons from phase 5); the details file's Limits
   no longer marks those three *proposed*. Left: the same sentence in
   [the slice service's guide](../../../../slice/README.md) (line 1082, "at a figure its
   builder settles"), which is another batch's folder; it should name 30 a minute.
5. **The front server refuses sliced files the contract allows** (blocking): fixed with
   number 14.
6. **A done slice job whose sliced file is gone, with no stored record, shows as running
   for up to two hours while the page reopens its stream in a tight loop** (blocking):
   fixed in the front server. Checked against the code: `_refused` ended the following on
   `slice.file_gone` with no record, and every later ask fell through to `held_back`. The
   following now writes a record `lost` before it ends; every ask, stream, summary and file
   request answers it `404` `front.slice_unknown` without asking the slice service, so the
   page slices again within its two hours, as the wizard's contract has it do for an
   unknown slice job; the sweep deletes the record two hours after the loss. The `failed`
   record of a file over the limit is now written before the delete, so a stop between the
   two can no longer make such a slice job. **For the wizard's fixer:** the page's
   `streamLoop` (`wizard/src/following.js`, `if (said) { emptyCloses = 0; continue; }`)
   reopens at once, with no wait, a stream that carried events and closed without a final
   report. With this fix the front server no longer gives it such a stream on a lost file,
   but it can still meet one (a following ending between the ask and the subscription,
   whose stream closes `following_ended` after its first report), and a reopening that
   repeats the same `sequence` should wait as an empty close does. Not edited here.
7. **A front server stopped while storing a sliced file leaves a temporary file nothing
   removes** (blocking): fixed. The bucket interface gains `remove_abandoned(before)`; each
   sweep, the one at start included, removes from the state bucket and the log bucket the
   writes abandoned ten minutes ago or more, with the line `abandoned_writes_removed`. The
   stop now lets a storing under way finish, for at most ten seconds (or the stop's own
   bound when shorter), with the line `stop_storing_cut` when it does not.
8. **Any client can make the front server spool up to 1 GiB per request, and 100 idle
   connections stop it** (minor): fixed as far as waitress allows. Reproduced: a request
   stating 1,000,000,000 bytes got no answer while waitress awaited the body. Waitress now
   refuses a body of 7,500,085 bytes or more by its stated size, before reading any of it,
   with the error report that request's own check gives (`413` `slice.part_too_detailed`,
   `413` `slice.bad_plate_configuration`, else `400` `front.bad_request`), the front
   server's headers and its `error` line; it holds up to 400 connections. What is left is
   under "Targets missed".
9. **The page's reports are limited for a page id the browser chooses** (minor): fixed.
   Each user is now held to thirty reports a minute whatever page they name, beside the six
   for each page.
10. **The follower keeps every following's thread object** (minor): fixed. Each following's
    thread removes itself as it ends.
11. **A page that asks about a collected slice job before the collector loses the real end
    time** (minor): fixed. The collector's `follow` with the slice service's `ended_at`, for
    a slice job a page's asking began following first, replaces the following's moment so
    long as its record is not yet written; the record is written with the moment then held.
12. **The required test never written: no part's bytes in the state bucket or the log
    bucket after the whole fast suite** (blocking): fixed. Checked: no test searched the
    buckets for parts. A watch on every test (`tests/conftest.py`, `_no_part_stored`) notes
    each part body the front server passes to the slice service and, at the test's end,
    searches every file under every bucket folder the test made, temporary files included;
    `tests/test_project.py` shows it finding a part stored whole and one cut short, and a
    hand mutation storing each uploaded part in the state bucket failed the parts tests.
13. **The routes test cannot notice a missing phase 2 request** (minor): fixed. It now
    holds the requests offered, `BUILT` and the contract's phase 2 rows equal.
14. **The limit on a sliced file is two byte counts** (blocking, from the contracts' file;
    the front server's number 5): fixed. `MAX_SLICED_FILE_BYTES` is 52,428,800, the
    contract's; the fast suite reads the figure from the contract; the details file and the
    guide state the bytes. The joined suite now pads the stand-in Orca's sliced file to an
    exact size (`together/joined/pad_sliced.py`): one of exactly 52,428,800 bytes is done,
    stored and downloaded whole, one of 52,428,801 is the slice service's own
    `slice.output_too_large`. Run against the old figure, the first failed with
    `front.sliced_file_too_large`, which is the check that would have caught the two sides
    differing.

## The second review's findings

A reviewer who did not write the batch looked at the pull request; each finding was checked
against the code first.

1. **A report the user's limit refuses is still counted against its page** (blocking):
   fixed. Reproduced by a test (a user at thirty, six refused reports on a new page, then
   the thirty leave the window: the page's six were spent). The report's handler now gives
   back the page's use when the user's limit refuses (`RateLimit.give_back`), so the
   sentences "a refused report is not counted" in `reports.py` and the details file are
   true; the details file now says so of both limits.
2. **The body bound does not give `PUT /api/configuration` its own refusal** (blocking):
   fixed in the code, not in the words. A configuration body of 7,500,085 bytes or more is
   now answered `422` `front.configuration_invalid`, with rule 1's "larger than 256 KB",
   the same report as one read and refused but for its detail; the test compares the two.
   The comment on `MAX_BODY_BYTES` and the details file's row name every request's answer.
3. **The bucket test cannot see the hidden-folder rule** (minor): fixed. The planted file
   is as old as the one removed; with the folder filter deleted by hand the test now fails.
4. **The contract's row Unknown** (minor): left to the contracts' fixer, outside this
   batch's folders. [The wizard's contract](../../../../contracts/wizard-front-server.md),
   table of asking, row `Unknown`, says unknown means neither the slice service nor the
   state bucket knows the slice job; it should add "or the front server holds a `lost`
   record of it (a done slice job whose sliced file was gone before it was stored), while
   the slice service may still know it".
5. **The storing time is not measured** (minor): fixed. Timed in
   `together/tests/test_limits.py`: the 52,428,800-byte file's stand-in slice, storing and
   download back took 0.89 s together on this machine; the guide, the details file and the
   comment on `FINISH_STORING_S` now give that figure, not "about a second".
6. **A chunked body's framing counts toward the bound** (minor): fixed in the details
   file's row of limits. No page sends a body chunked, so the code is unchanged.

Beyond the second review: merging `origin/main` brought the slice service's fix that drops
werkzeug's access lines, after which the joined suite's
`test_the_gathered_log_holds_the_slice_services_lines_in_their_group` waited for a
`GET /log?after=` access line that no longer comes, and failed every run. The front server
now writes `slice_log_resumed` (`process`, `after`, `lines`) once for each start, at its
first gathering the slice service answers, and the test waits on that line. The joined
suite then passed whole (37).

Beyond the findings: the range "8.8 to 14.1 MB" of a sliced file in the front server's two
documents, which [the documents batch](final-fixes-documents.md) left to this one, now
reads 0.08 to 14.1 MB with a link to the architecture.

## Decisions made

- **What the page is told of a lost sliced file.** The wizard's contract has no answer for
  a done slice job whose sliced file can never be had; it is silent. I chose `404`
  `front.slice_unknown`, kept by a record `lost`, because the contract's page then slices
  again by itself within its two hours, and the front server's guide already says "if the
  slice container restarts before the file is stored, that slice runs again". A `failed`
  report would need a new error code in the contract and would show a failure for a plate
  that can slice. To overrule it: a new code in the wizard's contract, its row in the
  table of asking, and `reckon`'s `lost` branch answering that report.
- **How long a `lost` record is kept.** Silent. Two hours after the loss
  (`LOST_RECORD_KEPT_S`, 7,200), the time the slice service remembers a slice job after it
  ends, past which it answers unknown by itself. To overrule: the constant.
- **How old an abandoned write must be to be removed.** Silent. Ten minutes
  (`ABANDONED_WRITE_S`, 600), far beyond writing a 50 MB file, short beside two hours, and
  equal to the sweep's interval, so a leftover is gone within twenty minutes of its write.
  Every temporary file older than that is removed at start too, not every temporary file:
  the folder is not proven to have one writer. To overrule: the constant.
- **How long a stop waits for storings.** The details say only that the stop has whatever
  time Railway allows. Ten seconds (`FINISH_STORING_S`), or `PENGUIN_FRONT_STOP_S` when
  shorter; the sweep removes what the wait does not save. To overrule: the constant.
- **The bound on a request's body.** The finding suggested a little over 7,500,084 bytes.
  I chose exactly the largest part plus one (`MAX_BODY_BYTES + 1`, since waitress refuses
  at or above its figure), and answered the refusal with the refusal of that request's own
  check (a part's, a plate configuration's, a configuration's, `front.bad_request` for the
  rest), so a caller sees the same code at any size above a limit, instead of waitress's
  plain text 413, which is no error report. A configuration's body that large is refused
  as a configuration over 256 KB though its document might, padded with spaces, be under
  it: no honest page sends such a body. To overrule: `server.MAX_BODY_BYTES` and
  `large_body_refusal`.
- **How a report refused by the user's limit is left uncounted.** Silent on the means. The
  page's use is counted first and given back on the user's refusal (`RateLimit.give_back`),
  rather than a look at both limits before counting, which two separate locks could not make
  exact either. Two reports of one page at once may give back each other's use; the count
  is the same. To overrule: `reports._report`.
- **The connection limit.** Silent. 400 (`CONNECTION_LIMIT`), four times the default
  threads, under a usual limit of 1,024 open files. To overrule: the constant.
- **The per-user limit on the page's reports.** The contract says "each page"; the
  architecture counts limits for the signed-in user. Thirty a minute
  (`REPORTS_PER_USER_PER_MINUTE`, five pages at their six), beside the per-page six, with
  the same refusal `front.too_many_reports`. To overrule: the constant.
- **How the joined suite checks the limit.** The finding allowed the joined suite or the
  stand-in. I chose a behavioural test across the seam (a sliced file padded to the exact
  limit and one byte more) rather than reading both components' constants, since the joined
  suite reaches the components only through their commands and interfaces. To overrule:
  `together/tests/test_limits.py`.
- **What the joined suite waits on for a gathering.** Silent. A line of the front server's
  own, once for each start (`slice_log_resumed`), rather than one each minute, which would
  add a line a minute to the log for nothing, or a poll of the cursor record, which is a
  wait on a file rather than on an event. To overrule: `gathering.Gatherer._gather` and
  `together/tests/test_log.py`.
- **How the fixed-port guard knows the ports.** It takes them from the front server's code
  (`DEFAULT_PORT`, `DEFAULT_SLICE_URL`), so a changed default moves the guard with it.
- **How the part watch looks for a part.** Its first and last 64 bytes, in every file under
  every bucket folder the test made, temporary files included, so a part stored only in
  part is found; a part shorter than 64 bytes is not looked for (none of the suite's real
  parts is). To overrule: `PART_NEEDLE_BYTES` in `tests/conftest.py`.

## Targets missed

- **A body of up to 7,500,084 bytes is still received whole before the front server's own
  checks see it.** A plate configuration of 2 MB (its limit is 1,048,576 bytes), a report of
  7 MB (16,384) or a configuration of 7 MB (262,144) is spooled to a temporary file by
  waitress, then refused; the bound per request is now 7.5 MB, not 1 GiB, signed in or not.
  A bound for each route before the body is read needs a hook waitress does not offer; it
  is phase 3's, with the host's own limit in front of the service.
- **Idle connections can still keep others out.** Past 400 connections the front server
  accepts no more until one closes (waitress drops an idle one after 120 seconds). A limit
  for one client belongs at the host, phase 3.
- **One unexplained failure of the fast suite.** After the second review's fixes, one run
  of `make -C front test` of about thirty (seed 1027581571, 26.7 s, while the machine was
  loaded by other builders) had 1 failed and 1,118 passed; its output was not kept, so the
  test is not known. That seed rerun alone passed, and 29 more runs (random orders, some
  beside a second suite or `test-parallel` to load the machine) all passed. It points at a
  test that depends on timing under load; it is not fixed at its cause because it was not
  caught again.
- **The traceback at a stop was not reproduced** on this machine (three runs of the two
  joined restart tests with a stream open, old code): the fix is tested directly, not by
  the scenario that showed it.

## Not done

- The wizard's tight reopening of a stream that closed after carrying events (finding 6):
  a fault of the wizard, left to the wizard's fixer, as said above; `wizard/` was not
  edited.
- The slice service's guide line 1082 (finding 4): another batch's folder.
- The contract's row `Unknown` (the second review's finding 4): the contracts' folder, left
  to their fixer with the words above.
- The R2 form of `remove_abandoned` (finding 7): phase 3, when the R2 form is built; check
  then whether a bucket lifecycle rule on unfinished multipart uploads does it instead.

## For the owner to look at

- The joined suite, the two new tests of the limit among them:
  `make -C together test` (about two and a half minutes; 37 passed here).
- The fast suite with its new guards: `make -C front test` and `make -C front coverage`
  (1,120 passed after the second review, coverage 100 %).
