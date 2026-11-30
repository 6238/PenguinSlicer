# Record of batch printer-owner-review-guide

The guide for the owner's review of the printer work,
[docs/printer-review-guide.md](../../../printer-review-guide.md), in the form of
[the phase 2 guide](../../../phase-2-review-guide.md), and its links from
[the plan's phase 5](../../../plans/penguin-slicer-plan.md#phase-5-the-real-printer),
[the root README](../../../../README.md), [the printer work's index](../README.md) and the top
of the phase 2 guide. Built on the branch `printer/printer-owner-review-guide` from `main` at
244b576, Sun 2026-11-29 (Pacific). Documents only, but for one variable the review's fixes
added to the joined suite's Makefile ([The first review's findings](#the-first-reviews-findings)).

What the batch did:

1. Read every record under [records/](./), the first batch's
   [printer-0](../../phase-2/records/printer-0-contracts-and-telemetry-design.md) (decisions in
   full or by their headings, the fix batches' and the closing batch's whole), the two seams,
   [the contracts' gaps](../contract-gaps.md), [the changes to the reviewed guides](../changes-to-reviewed-guides.md),
   the final review's files in `/var/tmp/penguin-printer-review/`, and the parts of the guides,
   the walk and the code on `main` that the guide states.
2. Checked each line of the completeness reviewer's lists, written before the final fixes,
   against the fix records and `main` before writing it (for example the command that lists
   daemons on the previous key, now built; the print card after a restart, now keeping its
   figures; the Send label, now "Send" alone; the wrong-code limit, read in the relay's code).
3. Took the owner's running copy's commands as batch printer-closing-leftovers gives them, and
   tried the pairing part of them on ports of this batch's own (front server 24871, simulated
   printer 24883 and 24990, folders in the session's scratch space), Sun 11-29 20:30 to 20:32
   PT: `pair` answered on its standard input with `127.0.0.1`, `SIM00H2S0001` and `12345678`
   printed code `BA99-6HGK`; the code posted with the development identity's cookie was
   answered `not_heard_from`, `awaiting_daemon`; the daemon's `run` then said `paired with
   PenguinSlicer` and the printer's status read `free`. Every process was stopped by its
   process id. No slicing or printing was tried in this check.
4. Took the telemetry excerpt from the closing walk's log folder,
   `/var/tmp/penguin-closing-walk-5/log/2026/11/30/`, read line by line.
5. Checked every inline link and anchor of the guide and of the phase 2 guide with a
   throwaway script (GitHub's slugs, a repeated heading numbered): none broken. Found and fixed
   one link that pointed at the first of two headings of the same name.

## Decisions made

1. **The changes file holds 24 places, not 21.** The task named "the 21 places this work
   changed the two guides". [changes-to-reviewed-guides.md](../changes-to-reviewed-guides.md)
   holds 14 entries for the wizard's guide and 10 for the front server's; three were added after
   its batch's second review (its record, finding 11), which is likely where 21 came from. The
   guide gives 14 and 10. To overrule: none; the file is the source.
2. **The phase 2 guide's statements the printer work changed.** The task asked which. The phase
   2 guide's own top paragraph names three (the icon and "No printer", the header's height, the
   Send button's caret), and already marks the relay beside its 1.1's "there is no Onshape and
   no printer". This batch adds what it does not mark: that a printer can now be paired on one
   machine against that sentence, every suite's count and time in its 1.6 and Part 5, among them
   the front server's fast suite on which its Part 4 choice rests (7.4 to 9.7 s then, 13.7 to
   17.3 s now), and (after the review) the two hours a sliced file is kept, which now also run
   from its last print's end.
   The phase 2 guide itself gains only a paragraph at its top pointing to the new guide; its
   body is not changed. To overrule: mark the suites' figures in place in the phase 2 guide.
3. **The running copy's commands as the closing record gives them, with one line said beside
   them.** The record's commands `tee` into `/var/tmp/penguin-running/`, which must exist; the
   guide says so in the sentence before the commands rather than adding a line to them, so the
   commands stay exactly the record's. Two optional settings of the simulated printer the
   closing walk used are named after the commands, not put in them. To overrule: add
   `mkdir -p /var/tmp/penguin-running` as the commands' first line.
4. **Part 4's sections.** The completeness reviewer's third list had fourteen choices new from
   this build. Checked against `main`: four are settled by the fix batches and are in Part 3 as
   decisions to overrule, not open choices (the print card after a restart, built to keep its
   figures; the daemon's default address, none; the daemon's old names, replaced; the
   previous-key command, built, with its own short section since printer delivery's guide left
   it to the owner); the share sent between the upload's end and the start is now one row of
   Part 2, since the card shows 100% there and only the icon lacks a figure. The rest each have
   a section: time left and finish while sending, a failed print's Details, the icon and the card
   at the start, the icon behind the card, where the pairing page lives, the printer's name when
   its address is typed, the tenth wrong code, no notification after unpairing, the development
   identity on an open address, telemetry's allowance; plus the session's setups, which the walk's
   record names as needing the owner's word. To overrule: none; each section can be moved.
5. **The recommendations in Part 4 are this batch's where no document gives one.** For the
   icon and the card at the start, the icon behind the card, the printer's name when typed, the
   tenth wrong code, no notification after unpairing and the pairing page's home, and for time
   left and expected finish while a plate is on its way (recommended: (a), then (b) if the
   session at the H2S shows the wait long) and what a failed print's Details say (recommended:
   (a) until the session has recorded the real codes, then (b)), whose deciding records,
   [printer-join-2, decisions 4 and 6](printer-join-2-wizard-browser.md#decisions-made),
   give only what would overrule them, no record recommends; the guide's design rule asks for a recommendation in each. Each is the cheapest
   option a user would not notice, or the one that waits for the session at the H2S. To
   overrule: the owner's choice in each section.
6. **The orchestrator's decision on the review cap is stated from the task.** No record holds
   that the cap was raised from three rounds to four and that the owner told the orchestrator to
   keep it; the guide says it has it from the orchestrating session. Pull request 73's merge by
   the orchestrating session is stated from that pull request's own comment, checked. To
   overrule: a record of the orchestration's decisions, linked instead.
7. **Twenty-four batches.** The task said "about twenty-five": pull requests 58 to 79 are
   twenty-two batches, then 80 and this guide's; the walk's trial transcript is part of batch
   printer-h2s-session-walk's pull request. The guide gives twenty-four.
8. **Times converted from UTC.** Merge times are GitHub's, converted to Pacific time; the
   telemetry excerpt's times are converted in its table and left in UTC in the two raw lines,
   which the guide says. "The machine was asleep from about Sun 11-29 05:23 to 12:39 PT" is the
   task's, consistent with the merge times (none between 04:46 and 13:21 PT).
9. **Words.** The guide defines the printer work's terms once at its top (printer delivery,
   relay, daemon, the daemon's computer, sync, held sync, daemon id, start gate, send, delivery
   job, group, administrator, pairing, pairing code, token, printer details, printer-status icon,
   print card, busy card, gone quiet, Stop following, daemon telemetry, the simulated printer, the
   stand-in relay, the stand-in caller, the session at the H2S, lane) and uses "gone quiet" where
   records say "stale", as the wizard's guide does. Code-level names stay out of the prose but
   for the commands the owner types, the paths the owner opens and the log's event names in the
   telemetry excerpt, which are what a reader of the log greps for.
10. **The document review was done in this session.** The skill reviewing-a-document asks for a
    fresh reviewer sub-agent; this batch's agent has no tool to start one. Its four lenses were
    applied by this agent to the guide (terms defined before use, figures agreeing with the
    records, one name per thing, mechanisms linked to their owning document rather than
    restated), and the batch's own reviewer, who did not write it, reads it as the task says.
    To overrule: a fresh review by the lenses before the owner reads it.

## Targets missed

- **The reviewing-a-document skill's fresh reviewer was not run** (decision 10).
- **Not every figure was rerun**: the suites' counts and times are the closing record's, not
  measured again; the running copy was checked as far as a pairing, not through a slice and a
  print (item 3 above).
- **The guide is long**: about 1,140 lines, against the phase 2 guide's 1,117. Its Part 3 tables
  restate decisions whose full text is in the records; each row links its record.

## Not done

- **The joined suite as a whole and the wizard's browser suite were not run**: the batch
  changes documents, one Makefile variable and that variable's guard. The joined suite's browser printer tests were
  run alone after the review ([The first review's findings](#the-first-reviews-findings)), and
  the wizard's fast suite, whose tool tests read documents, was run (below). The guard's own
  test file was run alone with the joined suite's pytest ([the third review's findings](#the-third-reviews-findings)).

## The suites

The clock times below are bounded by the commits and reviews around them (the commit times by
`git log`, the reviews' by their GitHub comments); the times this record first gave were not
taken from a clock and could not be true ([the third review's findings](#the-third-reviews-findings),
item 1).

`make -C wizard test` in random order on the branch, before Sun 11-29 20:43 PT (commit e1e2665): 1,271 of
1,271 page tests and 320 of 320 tool tests each time, three times (the tool tests 16.47 s,
16.99 s and 17.13 s; page-test seeds 2204384709 and 2650275618 for the first two). The third
run followed the fetch of `origin/main`, which had not moved from 244b576, so the merge changed
nothing.

After the first review's fixes, between Sun 11-29 20:56 PT (the review) and 21:05 PT (commit
1be9ed3): `make -C wizard test` in random
order twice, then once more after merging `origin/main` (still 244b576, so nothing came in):
1,271 of 1,271 page tests and 320 of 320 tool tests each time (the tool tests 16.10 s,
15.79 s, 15.74 s). The guide's, this record's and the together README's links and anchors,
checked again with the throwaway script: none broken.

## The first review's findings

Each was checked against `main` and the records before a change; all four blocking findings
were real.

1. **The browser printer tests' command failed as written** (blocking). Checked: the together
   Makefile exports `PLAYWRIGHT_BROWSERS_PATH` to where the wizard's install puts Chromium; the
   bare pytest command does not, so in this container it looks in the read-only
   `/opt/ms-playwright`. Decision: give the joined suite's `test` target a `TESTS` variable
   (default `tests`, paths relative to `together/`) rather than putting the variable in the
   guide's command, so the command also gets the run's time and memory limits and the wizard's
   build, and works wherever the install put Chromium. Seen to fail first: `make -n -C together
   test TESTS=tests/test_browser_printer.py` ran the whole `tests/` before the change and that
   file alone after. Run for real between Sun 11-29 20:56 PT (the review) and 21:04 PT (commit
68c1e16), nothing else of this batch
   running: **10 passed in 317.14 s** (317.85 s with the wizard's build). The guide gives that
   figure with this record in place of "about four minutes", which came from printer-join-2's
   record, before the closing batch's added test. The together README gains the command. To
   overrule: drop the variable and put `PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/ms-playwright`
   in front of the bare command, which is wrong on a machine whose variable names a writable
   folder.
2. **Three entries of the changes file have no deciding record, not two** (blocking). Checked:
   entries 10, 11 and 13 of the wizard's list. The guide now says three and names them.
3. **Two open items are not built on a recommendation** (blocking). Checked: printer delivery's
   guide builds "leave them" for printed files against its recommendation to remove them, and
   the front server's guide gives no recommendation for the fifth progress stream. Section 1.4
   says "but one" (of printer delivery's twelve; the fifth stream is the front server's), Part
   4's heading is now "Open items of the living guides" with a paragraph naming the two, and
   the two rows say so.
4. **The closing walk ran once, not twice** (blocking). Checked: `together/look_closing_walk.py`
   walks once and pictures each step at both widths. Section 1.2 says so.

The minor findings:

1. Fixed: pairing step 3 says the token comes within thirty seconds and Free up to ten seconds
   after, about forty in all, with the H2S walk's 40 s and its record.
2. Fixed: pairing step 1 says to start `run` before typing the code, and why.
3. Fixed: step 1 of the walk quotes the details' real sentence for a pairing not finished.
4. Fixed: the coverage row is labelled statements and branches together, as the closing
   record measures them.
5. Fixed: the joined suite's row names each item with its own record; the restart row is now
   "a restart of the front server just after a daemon went silent", from printer-join-1's
   Targets missed.
6. Fixed: decision 2 above no longer claims the batch found what the phase 2 guide marks in
   place; the guide's opening says the phase 2 guide marks the relay beside its 1.1 sentence
   but not that a printer can be paired.
7. Fixed: the guide's opening adds the two hours a sliced file is kept, now also counted from
   its last print's end, linked to the front server's guide.
8. Declined: no suite reads the guide's links. No suite in the repository checks Markdown links
   in any document; adding one is a new tool across every document, beyond a documents batch,
   and would fail on documents this batch does not own. This batch's own throwaway check of
   the guide's links and anchors was run again after the fixes (below).

## The second review's findings

Each was checked against `main`, the code and the records before a change; all four blocking
findings were real.

1. **Section 1.2 said every unusual case is held by a joined test** (blocking). Checked by
   searching `together/tests/` for each case's sentence and scenario: the wrong code's sentence
   and the ten wrong codes, Unpair during a print, the second tab's "printing your other plate"
   (the joined busy card is another user's plate), `filament_runout` and `cover_open`,
   `no_main_state`'s grey dot and "?", the switched-off printer's icon and sentence, and the
   daemon's status command are not joined. Their sentences are held by the wizard's tests
   against its fake front servers (`tests/pairing.test.js`, `printer-status.test.js`,
   `printing.test.js`, `sending.test.js` and the browser tests), the status command by
   `delivery/daemon/tests/test_daemon_cli.py`, `cover_open` only by the simulated printer's
   check that every scenario loads. Decision: the opening sentence now says what "not joined"
   means, and each such case says "not joined", naming the part that is joined where there is
   one. To overrule: joined browser tests for each case.
2. **Section 1.3 said look/final-fixes/ was made against the real servers** (blocking). True:
   `wizard/tests_browser/look_final_fixes.py` serves the page from the fake front server. The
   section now says only look/closing/ and look/final/ ran against the real ones.
3. **The 40 s figure linked the H2S walk's Targets missed** (blocking). True: it is decision
   12(g) of [printer-h2s-session-walk](printer-h2s-session-walk.md#decisions-made). The link
   now says decision 12 and points at Decisions made.
4. **Decision 5 omitted two of this batch's recommendations** (blocking). True: printer-join-2's
   decisions 4 and 6 give only what would overrule them. Decision 5 now lists both.

The minor findings:

1. Fixed: section 1.6 and the final review's row 15 say "the owner's first set and the five
   events added", the two that cannot be produced being two of the five added.
2. Fixed: Part 2's row says three of the six runs were beside four busy processes and three
   alone.
3. Fixed: Part 5's clock times carry their weekday and date.
4. Fixed: Part 5 says "each with what stood in for the others" in place of the bare
   "stand-ins", naming the stand-in relay and the fake front servers after it.
5. Fixed: the joined suite's `test` target refuses, before the build, an empty `TESTS` (which
   would let pytest collect `tests_orca/` and run the real Orca without its lock) and any word
   that is not `tests` or under `tests/` (an absolute path, `tests_orca`). Seen first:
   `make -n -C together test TESTS=` ran pytest with no path, and `TESTS=/tmp/x.py` gave
   `together//tmp/x.py`; after, each stops with "TESTS must name tests or paths under tests/",
   and `TESTS=tests/test_printer.py` and the default still run as before. These dry runs were
   not committed then; the third review's fixes commit them and close a way round the check
   ([the third review's findings](#the-third-reviews-findings)).
6. Declined, as the reviewer accepts: no committed suite checks the guide's links, for the
   reason of the first review's minor finding 8.

The suites after these fixes, between Sun 11-29 21:18 PT (the review) and 21:22 PT (commit
40d906a; the third reviewer read the tool tests' temporary folders at 21:21:28, 21:21:55 and
21:22:22 PT): `make -C wizard test` twice in random
order, 1,271 of 1,271 page tests and 320 of 320 tool tests each time (tool-test seeds 257144673
and 3467658443, 15.28 s and 15.68 s). `origin/main` was still 244b576, already in the branch,
so the merge brought nothing and the second run is also the run after it.

## The third review's findings

Each was checked against `main`, the commits and the pull request's comments before a change;
both blocking findings were real.

1. **The run times in this record and the guide's 1.8 could not be true** (blocking). Checked:
   `git log` gives commit e1e2665 at Sun 11-29 20:43:30 PT, 68c1e16 at 21:04:44 PT, 1be9ed3
   at 21:05:16 PT and 40d906a at 21:22:46 PT; the first review was posted at 20:56:41 PT and
   the second at 21:18:21 PT. The runs the record dated 20:50 to 20:55, 21:02 to 21:10 and
   20:55 to 21:01 PT fall after the commits that record them or before the review that
   prompted them. Pytest keeps only its last three temporary folders, so the runs' own times
   cannot be recovered. Decision: each run is now dated by the review before it and the
   commit after it, which are known, and the guide's 1.8 says the exact start was not written
   down. The figures (317.1 s, the counts) are unchanged. To overrule: rerun each and give its
   time from the run's own output.
2. **Part 5 gave printer delivery's fast suite as 1,934 on the final code** (blocking). Checked:
   `make -C delivery test` on the branch at 244b576's code ran 1,933 passed, 49 deselected,
   348 subtests in 15.11 s, Sun 11-29 at 21:34 PT (its temporary folder's time); the closing record's item
   14 says a test was removed after its runs. Decision: the table keeps the closing record's
   1,934 for its runs, names 1,933 as the count on the final `main`, and a paragraph below it
   says which test went and that the coverage figure is after the removal. To overrule:
   rerun every row on the final `main`.

The minor findings:

1. Fixed: the joined suite's `TESTS` guard also refuses any word holding `..`
   (`tests/../tests_orca`, `tests/..`). Seen to fail first: three cases of the new test.
2. Fixed: the guard is checked by a committed test,
   `together/tests/test_makefile_tests_guard.py`, ten dry runs (`make -n`) that run neither
   pytest's servers nor the wizard's build, in the joined suite since no fast suite owns the
   together Makefile. The reviewer's two mutations were made by hand and each fails it:
   dropping `check-tests` from `test`'s prerequisites fails seven cases, adding `/%` to the
   filter fails the absolute path's. The joined suite counts 81 tests with them where the
   closing record's runs count 71; the guide says so in 1.8 and Part 5.
3. Fixed: Targets missed gives the guide's and the phase 2 guide's lengths as now counted.

## For the owner to look at

- [The guide](../../../printer-review-guide.md): `open docs/printer-review-guide.md` from the
  repository.
- The closing walk's pictures it points to first: `open docs/orchestration/printer/look/closing/index.html`.
