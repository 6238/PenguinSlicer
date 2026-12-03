# Record of batch "slice-1": the owner's phase 2 feedback in the slice service

Built Wed 12-02 14:30 PT to Wed 12-02 15:30 PT, on the branch `feedback/slice` in the
worktree `.worktrees/fb-slice`, from [the owner's feedback](../../../phase-2-review-feedback.md)
and the contracts as [the batch "contracts"](contracts.md) left them. Items 18, 19 (the slice
service's half), 20, 21, 23, 27, and 15 as far as the slice service goes. Every change is in
`slice/`, but this record.

## What was built, item by item

- **Item 18, four waiting.** `jobs.MAX_QUEUED` is 4: one slice job runs, four wait, and the
  fifth to arrive while four wait is told `slice.busy`. Tests fill the default queue in the
  pool (`test_the_default_pool_takes_one_running_and_four_waiting_and_refuses_the_fifth_waiting`,
  `ahead` 0 to 4) and through the HTTP interface
  (`test_with_the_default_places_four_wait_behind_the_running_one_and_the_fifth_is_told_busy`);
  the tests that filled the queue for two (the replacement with every place taken, the stop
  that ends every waiting slice job, the constants) now fill it for four. The figure is four,
  and the places five, wherever the guide and the details file state them, with the wait
  behind four of the slowest plates (about two and a quarter minutes, 137 seconds) written
  into the guide.
- **Item 19, gathered before it exits.** A drained, stopping slice service writes
  `slice_service_stopped` only after the answers being written have ended, then goes on
  answering until a `GET /log` whose `after` reaches its last line (the receipt), at most
  `GATHER_BOUND_S` (10 s) on `__main__.TIMER`; a line written while it waits must be
  received too; past the bound it writes `slice_service_lines_not_gathered` (`last_line`,
  `received`) and exits; a second stop ends the wait with `slice_service_stopped`, `how`
  `second_stop`. `GET /log` answers `stopping`. The buffer keeps the receipt
  (`LogBuffer.received`, `gathered`, `last_line`, `when_gathered`). Tests with the test's
  timer (`helpers.BoundTimer`, which passes only when the test fires it): gathered, a line
  written during the wait, a stale wake-up, never gathered (the bound, with and without a
  gathering), a second stop, nothing to gather (no timer made), and two runs of the real
  `serve` (gathered with a refusal's line last, and the bound).
- **Item 20, sizes.** `MAX_PART_BYTES` 7,864,320 and `MAX_PART_TRIANGLES` 157,284;
  `limits.size_words`, the contracts' one rule for sizes, writes "7.5 MB" and "50 MB" in the
  two sentences that state a size (the part over size, the sliced file over size). Tests at
  every boundary the contract names, at each limit and one past it (a dense STL of exactly
  157,284 triangles read and one of 157,285 refused; an upload of exactly 7,864,320 bytes
  read and one byte more refused before it is read). The measurements made at 150,000
  triangles were not run again and keep naming that figure.
- **Item 21, failure sentences.** `errors.SERVICE_CODES`, the contract's failures of the
  service, and `slice.part_missing` without `missing_parts`: `errors._report` gives them the
  service's words and no action, and moves the slice service's own sentence to the head of
  the detail. The sentences a user can act on lost the inside: "This plate is too large to
  slice." (no memory figure), "2 of this plate's parts must be sent again.", "The setting
  <name> cannot be changed here." for every setting outside the table (the reason in the
  detail), and Orca's debug log warnings in the detail only on `slice.orca_failed`. The
  upload's remedies keep only the codes the user can act on. Tests for every code: its kind
  is the contract's (read by the contract's own `check_user_words.py`); a failure of the
  service carries exactly the service's words and no action, every other holds no word of
  "What a user never reads"; its log line holds its code and its whole detail; and
  [error-report-service.json](../../../../contracts/examples/error-report-service.json) is
  what `slice.orca_killed` gives but for the evidence after the detail's first line.
- **Item 23, the five proposals.** In the guide, proposals 1 to 4 are stated as ruled on by
  the owner as built, and the 6,000 MB ceiling as the accepted starting figure, still
  measured in phase 3; the section "Proposals nobody has ruled on" is gone.
- **Item 27, the four text settings.** `notes`, `extra_solid_infills`,
  `sparse_infill_rotate_template` and `solid_infill_rotate_template` are classified not
  offered, with their reasons, and refused; the table of settings was made again with
  `make -C slice settings-table`: 334 settings, none of the kind `text`, 374,608 bytes and
  34,007 compressed. The checks of the kind `text` stay, tested on a table given one such
  setting. The guide's and the details' counts say 334 and 18 not offered.
- **Item 15, the seconds expected.** Already true of the code; confirmed by two tests that
  every progress report and every `slice_job` log line of a slice job carry `expected_s`.
  The guide says no screen shows them.
- **Item 9's term, in passing.** The slice service's guide says "advanced settings".

## Decisions made

1. **The order at a stop follows the contract:** the answers being written end, then
   `slice_service_stopped`, then the wait for the receipt, then the answers once more, so
   the receipt's own answer is written before the process exits. The serve test of the
   drain's answer no longer waits for the stopped line inside the held answer.
2. **A receipt counts no further than the last line written when it is asked.** A front
   server that still holds the previous process's number asks with it once; uncapped, that
   number would count as the receipt of lines it never read. `received` in
   `slice_service_lines_not_gathered` is that capped figure, not the raw highest `after`.
3. **"Nothing to gather"** is tested on the wait itself (every line already received: no
   wait, no timer). Under `serve` it cannot happen, since `slice_service_stopped` is always a
   new line; the guide says so.
4. **The bound starts when the wait starts,** just after `slice_service_stopped` is
   written, on `TIMER` (`threading.Timer`), replaced by the fast suite as `slicer.TIMER` is.
5. **The tests that run `serve` and gather nothing meet a bound that has passed at once**
   (`helpers.PassedBoundTimer`), so no test waits 10 seconds; those that gather use the front
   server's own loop (`gather`).
6. **The part's limit is written as 7,864,320 and the triangle limit derived from it**
   (`(MAX_PART_BYTES - 84) // 50`), so the two cannot part again.
7. **The contract test's reader of the Limits table takes the figure that leads a cell,**
   so the contract's "(as built, ...; to be built, ...)" notes no longer break it.
8. **A failure of the service carries no action,** `slice.part_missing` without
   `missing_parts` included (it had `refresh_parts`): the service's words with a button
   would contradict them. `retryable` is kept, so Slice again stays where trying again may
   help.
9. **The service's two sentences live in `jobs.py`** (`SERVICE_MESSAGE`, `SERVICE_REMEDY`),
   since `jobs._default_error` needs them and `errors.py` imports `jobs.py`.
10. **The own sentence of a failure of the service leads its detail, then a line break,
    then the evidence;** an empty detail becomes the own sentence alone. Log lines carry the
    same detail (`slice_http_refused` for a missing user key now logs the full detail, not
    the bare evidence).
11. **A setting outside the table is named by its name,** since the slice service has no
    label for it at hand; the contract allows "its name when it has none".
12. **`slice.out_of_memory` adds no memory words to its detail:** the detail already holds
    the watchdog's reading and the ceiling, the kernel's count, or Orca's `bad_alloc`.
13. **A part file lost after the checks** (`slice.part_missing` without `missing_parts`,
    "The file for Peg is missing.") is a failure of the service, as the contract's rule for
    `slice.part_missing` gives.
14. **The guide's term "advanced settings"** replaces "advanced mode" in the slice service's
    guide; its link keeps the wizard's anchor `#advanced-mode` until the wizard renames its
    heading.
15. **Item 14's slice half is not this batch's** (the assignment lists 18, 19, 20, 21, 23,
    27 and 15); its two failing tests are left as they were.

## Suites run

- Fast suite (`slice/.venv/bin/pytest tests`, what `make -C slice test` runs, bounded by
  `timeout` and `prlimit` as the gotchas ask), Wed 12-02 15:15 PT, twice in random order
  (seeds 2837000510 and 3484602347): 1,904 passed, 2 failed each time, both item 14's
  (below). An earlier run found an order-dependent race in the new serve test of gathering
  (it gathered before the started line was written); fixed at its cause and run eight more
  times on two workers.
- Coverage (`coverage run` and `report --fail-under=100`, what `make -C slice coverage`
  runs): 100 percent of statements and branches.
- Real-Orca suite: not run in the first round; the reviewer's run passed 122 of 122. The
  run of review round 1 is under [Review round 1](#review-round-1).

## Targets missed

- `tests/test_placement_plates.py::TestTheSet::test_the_set_holds_exactly_the_plates_of_the_contract`
  and `tests/test_contracts.py::TestPlateConfigurationExample::test_every_current_plate_configuration_example_is_read_by_the_real_reader`
  fail: item 14's shadows (21 shared plates, `nested-pass.json` refused on hulls), not in
  this batch.

## Not done

- **Pictures.** No screen is built in `slice/`. The sentences that changed (item 21, the
  sizes of item 20) reach a user through the wizard, whose lane takes its pictures; none are
  in `look/slice-1/`.

## Needed from another lane

- **Contracts (the integrator):** remove the *to be built* marks this batch built:
  [slice-http-interface.md](../../../../contracts/slice-http-interface.md) (`POST /slices`
  503 row, `GET /log` field `stopping`, "Gathered before it exits", the example table's
  `log.json` row; the 5-second gathering stays marked until the front server builds it),
  [plate-configuration.md](../../../../contracts/plate-configuration.md) Limits
  (`MAX_PART_TRIANGLES`, `MAX_PART_BYTES`), [error-report.md](../../../../contracts/error-report.md)
  (the slice service's half), [settings-table.md](../../../../contracts/settings-table.md)
  (334 settings), and [contracts/README.md](../../../../contracts/README.md) "Sizes a user
  reads" for the slice service.
- **The plan** (`docs/plans/penguin-slicer-plan.md`, line 502) links the slice service's
  guide's "Proposals nobody has ruled on", which is gone: the plan should say the owner
  ruled on them.
- **The front server's guide** (`front/README.md`, the item "The slice service's last lines
  at a deploy") links `slice/README.md#the-slice-services-last-lines-at-a-deploy`, which is
  gone: the slice service's account is now the paragraph "No line is lost at a deploy" under
  [The log](../../../../slice/README.md#the-log).
- **The front server:** gather every 5 seconds and ask again at once on `stopping` with
  lines, as the contract says; until it does, a stopping slice service meets the 10-second
  bound at each stop, in the joined suite too. (Built on `feedback/front`, commit 3406d70.)
- **Contracts:** `received` in "Gathered before it exits" counted no further than the last
  line written when the ask arrived (Review round 1, finding 7).
- **The wizard:** the heading "Advanced mode" renamed, after which the slice guide's link
  `../wizard/README.md#advanced-mode` must follow it.
- **Item 14's slice half** (shadows in `plate.check_placement`, the 21 shared plates).

## For the owner to look at

- What a user now reads for a failure of the service, on a slice and on an upload alike:
  "Something went wrong inside PenguinSlicer." and "Tell the PenguinSlicer team what you
  were doing when it happened.", with no button but Slice again where trying again may help.
- A setting the slice service does not take reads "The setting post_process cannot be
  changed here.", by its name, not a label.
- A stop of the slice service now takes up to 10 seconds longer when nothing gathers its
  lines.

## Review round 1

Fixed Wed 12-02 15:20 PT to Wed 12-02 15:40 PT. Each finding was checked against the code
and the documents first.

**Blocking findings.**

1. *The guide's stop sequence left out the wait for the lines.* True. Step 1 of "What a
   user sees while the slice service stops" now says that after the answers are written it
   goes on answering until the front server has fetched every line, at most ten seconds
   more, writes the answer that told it so, and exits, with a link to The log.
2. *No test caught the second wait for the answers, after the gathering.* True: removing
   the call left the suite green. New test
   `test_the_answer_that_is_the_receipt_of_the_last_line_is_written_before_serve_returns`
   in `slice/tests/test_serve_stop.py` holds the receipt's answer (the `GET /log` answered
   with `stopping` and no lines) until `serve` starts its second wait or returns, whichever
   comes first, released under the wait's lock with the wait's bound at 3,600 s, as the
   test of the drain's DELETE does. Seen to fail with the call removed ("serve returned
   before the receipt's answer was written"), and to pass with it. The details file lists it
   under Asked to stop, step 5.
3. *The record gave no real-Orca result.* True. Run under the lock: see below.

**Minor findings.**

4. *Item 14's two failing tests.* Not this batch's (decision 15); unchanged, still listed
   under Needed from another lane.
5. *"Two and a half minutes".* True: 4 x 34.3 s is 137 s. The guide and this record now
   say about two and a quarter minutes.
6. *Item 18's time limits of the wizard and the front server.* Checked; no limit is sized
   for two waiting. A waiting slice job's stream gets its latest report repeated every 15
   seconds, inside the wizard's 45 seconds of silence before it reopens a stream and the
   front server's following; the worst wait, four full time limits (16 minutes), is far
   inside the front server's four hours that it keeps a submitted record and the wizard's
   five minutes of retrying, which counts only failing requests. Nothing needed from
   another lane.
7. *`received` capped at the last line written.* Kept, as decision 2 says. Ruling: the
   contract's "the highest `after` it was asked with" describes a front server that asks
   with numbers it has received; a stale number from a previous process is the one case
   the two differ, and there counting it as received would end the wait with lines never
   read. Needed from another lane (contracts): the contract's `received` might say "the
   highest `after` it was asked with, counted no further than the last line written when
   it was asked". The reviewer's note that a stale `after` at or past the last line still
   counts as a full receipt is true and left as is: it needs a previous process's number
   at least as high as this process's last line, and it ends the wait early, never later.
8. *"Built today" on the front server's side of the gathering.* Not wrong once merged: the
   front server's lane built the gathering every 5 seconds and the asking again on
   `stopping` (`origin/feedback/front`, commit 3406d70). The guide describes the integrated
   whole; unchanged. The entry under Needed from another lane is satisfied by that commit.
9. *The limit's history in the guide and the details.* True. Both now state the limits and
   that the owner ruled the measurements with parts of 150,000 triangles stand, with no
   "raised from" or "up from".
10. *`mesh.py`'s docstring at 150,000.* Fixed to 157,284.
11. *A setting outside the table named by its Orca name.* Already decision 11; no change.
12. *No pictures.* As Not done says: no screen is in `slice/`; no change.
13. *Where it stands said nothing of the feedback items.* Added a paragraph listing items
    18, 19, 20, 21, 27 and 15 with links to their sections.

**Suites, round 1.**

- Fast suite (`slice/.venv/bin/pytest tests` under `timeout` and `prlimit`), Wed 12-02
  15:30 PT, twice in random order (the plug-in's own seed, then seed 777001): 1,905 passed,
  2 failed each time, the same two of item 14.
- Coverage (`coverage run`, `report --fail-under=100`): 100 percent, 3,110 statements and
  798 branches; the run exits 1 on the same two failures.
- Real-Orca suite (`make -C slice test-upstream` under `flock
  /var/tmp/penguin-locks/real-orca.lock`), Wed 12-02 15:28 PT to 15:33 PT: 122 passed in
  324 s.
