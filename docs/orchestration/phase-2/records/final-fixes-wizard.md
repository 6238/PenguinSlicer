# Batch final-fixes-wizard: the record

This batch fixes the final review's findings on the wizard
(`/var/tmp/penguin-final-review/findings-wizard.md`, outside the repository), on the merged
phase 2. It was built on Sat 2026-11-28 (Pacific) by one builder, with nobody to ask. Each finding
was checked against the code before anything changed; every fix of behaviour began with a test
that failed for the finding's reason.

The changes are described in the
[wizard's guide](../../../../wizard/README.md) and its
[details file](../../../../wizard/README-details.md): the Preview step's fingerprint and
`laidOut` ([The Preview step](../../../../wizard/README-details.md#the-preview-step)), the Layout
step's `catchUp` ([The Layout step](../../../../wizard/README-details.md#the-layout-step)), the
result's readout, canvas and warnings
([The result](../../../../wizard/README-details.md#the-result)), Download's sizes
([The Send step](../../../../wizard/README-details.md#the-send-step)) and the tests named under
[Accessibility](../../../../wizard/README-details.md#accessibility), "Units" and "Retrying".

## The findings, one by one

The findings are numbered in the order of the file.

| # | Finding | Outcome |
|---|---|---|
| 1 | [blocking] A quantity changed after slicing left the plate sliced; the Send tab offered the old file | Fixed: a plate whose instances do not make up its quantities is a changed plate (`laidOut`); the Preview step makes the instances follow the quantities before it reads the plate (`layout.catchUp`); the Layout step tells its listeners again once the joined instances are stored. Tests: two in `tests/slicing.test.js`, one in `tests/layout.test.js`, one in `tests_browser/test_preview_step.py`, each seen to fail first |
| 2 | [blocking] The layer row overflowed a 320 px panel while the sliced file was read | Fixed: below 480 px the two small buttons are hidden while the readout is busy, and the readout is cut rather than overflow. The readout test now sets the reading words as well as the figures and checks that nothing is cut; it failed first with the "?" past the edge |
| 3 | [minor] The view solid black while the sliced file is read | Fixed: the opaque canvas stays hidden until its first frame, so the view's own light background shows. Test in `tests_browser/test_result_send.py`, seen to fail first |
| 4 | [minor] Orca's warnings, one line for each instance, pushed the layer preview below the fold | Fixed: three show, the rest are folded under "8 more warnings" (decision 5). Test seen to fail first |
| 5 | [minor] The slicing card: "Slicing the plate" ticked done at 1%; the supports stage not struck out with supports off | Declined, both halves (decisions 7 and 8) |
| 6 | [minor] A slice service that dies mid-slice leaves the card's figure frozen for about 30 s | Left: the cause is the front server's (Targets missed 2) |
| 7 | [minor] Small differences between the guide, the details file and the code | Fixed: the slow row's "comes with the Parts step", the phase table's "no sign-in", the stored work tied to its user listed for phase 3 in both files, the four constants that are not names in the code, the rounding of Arrange's and the placement check's figures. One part declined: the guide's section "What is to be built, by phase" keeps its heading (decision 10) |
| 8 | [blocking] The guide and the details file listed built things as still to be built by other components | Fixed in the third round (T1 below). The second round's text was wrong: it cut the row of signing out, a phase 3 row, and named signing out and the groups read again among what is built; neither is |
| 9 | [blocking] The required test of a plate taken from Parts to Send by keyboard alone was never written | Fixed: `tests_browser/test_keyboard.py`. It found nothing to change. A broken focus ring (an inline `outline: none` on Next) made it fail, so it checks what it says |
| 10 | [blocking] The browser suite was not repeatable on a busy machine | Fixed at its cause, which is finding 2's: both tests measured the row right after the slice ended, inside the reading window, and with the reading words the "?" reached 7 px past the panel. Without the CSS fix the reworked check fails with `{'reading': ['btn-preview-help']}`. Both tests now measure on purpose in both states. The other flake, the file chooser on Enter, is fixed at its cause in the second round (R1 below) |
| 11 | [minor] The retrying test left for the Layout step was never written | Fixed: one fake-clock test in `tests/layout.test.js`: an upload never answered for 330 s, the Layout step dragged and checked throughout, the board unreachable at the end, the layout and settings kept, Arrange working |
| 12 | [minor] The first layer within 5 s is reported met on a figure timed from the fetch | Left: unmeasured; both files now say so (Targets missed 3) |
| 13 | [minor] One unit name, two sizes: a megabyte of 1,000,000 and of 1,048,576 bytes | Fixed: Download's notification counts a million bytes (decision 6) |
| 14a | [minor] The upload area's drag look had no test | Fixed: a test in `tests_browser/test_parts_step.py` |
| 14b | [minor] No drawing summary when a tab closes | Left: the guide now says the log counts fewer uses than there were (Not done 1) |
| 14c | [minor] The units tests step by step with an inch part | Fixed: the 6.35 mm Gusset Plate read in inches through the Parts row and the Layout step's selection line, and the readout in millimetres, in `tests_browser/test_result_send.py` |

### The second round: the reviewer's findings on this pull request

| # | Finding | Outcome |
|---|---|---|
| R1 | [blocking] The file-chooser flake is still in the browser suite, and the keyboard walk has it too | Fixed at the reviewer's cause, which the code confirms: Playwright for Python's `ChannelOwner.on` and `.remove_listener` turn file-chooser interception on at the first `filechooser` listener and off at the last one's removal, by a `fire_and_forget(updateSubscription)` nobody waits for; `expect_file_chooser` removes its listener on leaving, so a key pressed soon after can reach Chromium before interception is on again, and the chooser opens unseen. The `page` fixture in `tests_browser/conftest.py` now holds a listener for the page's whole life. Test first: `test_parts_step.py::test_file_chooser_interception_stays_on_between_two_choosers` failed with `assert 0 >= 1` (no listener left after the first chooser), then passed. Reproduced and cured on the two flaking tests under four processor burners: before the fix 3 of 24 failed (each waiting 10 s for the chooser, load 5.0 to 6.2), after it 30 of 30 passed (load 5.8 to 6.6). The comment at `set_files([])`, which guessed a wrong cause, now says only that the chooser is answered as a user closes it. The suite's six runs are under Targets missed 1 |
| R2 | [minor] No test that a list drawn again keeps the warnings fold open | Fixed: the folded-warnings test in `tests_browser/test_result_send.py` opens the fold, leaves the step and comes back, and checks it is still open; with `more.open = false` it failed (`assert None is not None`), then passed with the code restored |
| R3 | [minor] Without the `:has(#layer-readout[aria-busy=true]) .btn.icon` rule both Slice again tests still pass | Fixed in part: `no_sideways_scroll_reading_and_drawn` now also reports the readout cut (`layer-readout cut`). With the rule removed, the expired test's Slice again now fails (`{'reading': ['layer-readout cut']}`) as well as the readout test; the busy message's Slice again in `test_preview_step.py` still passes, since its reading words fit there. Two tests catch the missing rule |
| R4 | [minor] Decision 6: a file just under the 50 MB cap reads "52.4 MB" while the slice service speaks of 50 MB | Left for the owner's look (For the owner to look at); the decision stands as written, with its way to overrule it |
| R5 | [minor] `layout.catchUp` runs before every Preview entry and adds to the unmeasured first-layer time | Left: unmeasured, added to Targets missed 3 |
| R6 | (found while running the suite for R1) `test_layer_preview.py::test_drawing_code_that_fails_after_the_first_layer_is_told_to_the_caller_and_reported_once` failed once under load, waiting 10 s for the failure report | Fixed at its cause: the show answers on the first frame with a layer drawn while the drawing goes on over the next frames (state after the answer: `complete: False, more: True, scheduled: True`), and the test armed the fault before it listened for the report, so the drawing's next frame could fail and send the report unseen. Shown on purpose: two animation frames let pass between arming and listening made it fail every time (`failures after two frames 1`, then the 10 s wait). The fault is now armed inside `expect_request`. The other two armed faults of the file fire only on a build, which nothing starts before they listen |

### The third round: the reviewer's findings on this pull request

| # | Finding | Outcome |
|---|---|---|
| T1 | [blocking] The guide and the details file say signing out and the groups read again are built, and the sign-out row was cut | Fixed. Checked against the code and the documents: `POST /api/signout` and `GET /signed-out` are phase 3 in [the contract](../../../../contracts/wizard-front-server.md) and in the front server's [Signing out](../../../../front/README-details.md#signing-out), and no route of them is in `front/src`; the groups are read again only at a sign-in with Onshape (phase 3) and inside the panel (phase 4), per the front server's "When the groups are read again". Both are out of the built lists, and each is a row again in both tables: signing out (the front server, phase 3), and the groups read again (the front server, phases 3 and 4). Every other item of the two built lists was checked against the front server's "By phase" list (items 8, 11, 12, 15, 18, and the development identity's `/signin`, which sets the cookie at once) and the slice service's "Where it stands" (items 1 to 18, built): each is built. Row 8 above is corrected |
| T2 | [blocking] `test_a_second_use_of_the_layout_view_measures_its_figures_afresh` failed under load: a one-second hold read 896 ms | Fixed at its cause, which is not load: the wall clock steps. The heartbeat read the time through `realClock` (`Date.now()`), and this machine's time keeping steps the wall clock back about 104 ms every 30 s, loaded or not: a sampler of `Date.now() - performance.now()` every 10 ms for 90 s, on an idle machine, saw three steps of −103.7, −104.4 and −103.1 ms, 30 s apart, and nothing else over 5 ms. A hold that spans a step reads short by it (1,000 − 104 = 896, the figure of the failure). The test now sets the wall clock back 200 ms during its hold, which made it fail every time (`assert 802 >= 1000`); the heartbeats of `main.js`, the Layout view and the layer preview now run on the new `steadyClock` of `wizard/src/seams/clock.js` (`performance.now()`), and it passes. A test in `tests/clock.test.js` holds the steady clock still when the wall clock is set back (decision 12). The suite's six runs are under Targets missed 1 |
| T3 | [minor] Removing the `MAX_INSTANCES` clamp from `laidOut` breaks no test | Fixed: a test in `tests/plate-configuration.test.js` (a stored quantity of 200 laid out at 150 instances); without the clamp it fails. The clamp is kept (decision 13) |
| T4 | [minor] `test_file_chooser_interception_stays_on_between_two_choosers` reads a private Playwright attribute | Declined (decision 14) |

## Decisions made

1. **What makes a plate "changed" after a quantity change.** The documents say a changed plate
   reaches the Send step only through a new slice, and are silent on how the page tells. Chosen: a
   plate whose stored instances do not make up each part's quantity (held at 150, as the Layout
   step holds it) is changed, besides a changed fingerprint (`laidOut` in
   `wizard/src/plate-configuration.js`). Reason: the quantity lives only in the parts, and the
   plate configuration (and so the fingerprint) holds only instances; putting quantities into the
   fingerprint would change the fingerprint of every stored slice, and coming back would then
   miss every slice already kept. To overrule: put the quantities into the fingerprint and accept
   that slices stored before the change are not found again.
2. **A tab click from the Parts step straight to the Preview step after a quantity change.** The
   documents say instances follow the quantities when the Layout step is shown; they are silent on
   a tab click that skips it, which sliced the old instances. Chosen: the Preview step asks the
   Layout step to join the instances to the quantities (`layout.catchUp()`) before it reads the
   plate, from whatever step the user is on, so the plate sliced is the quantities as they stand;
   new instances are placed as on the Layout step (the first arranged, later ones settled among
   the others). Reason: Orca's own behaviour when a copy is added is to place it at once; holding
   the tab at the Layout step would add a step the user did not ask for. To overrule: make the
   Layout step hold a move past it while the instances do not make up the quantities (in
   `whyNotLeave`), and drop the call in `main.js`.
3. **The reading words at 320 px.** The guide fixes the words "Reading the sliced file" with a
   percentage and a readout on one line; at 320 px they do not fit beside the four buttons.
   Chosen: below 480 px, while the readout is busy, the two small buttons (disabled until the first
   layer) are hidden and give the words their room; as a guard the readout has `min-width: 0` and
   an ellipsis. Reason: keeps the guide's words whole; the buttons can do nothing in that state.
   To overrule: shorten the reading words below 480 px instead.
4. **How the view avoids black while the file is read.** Silent. Chosen: the canvas is
   `visibility: hidden` until its first drawn frame, and the view's own `--canvas-bg` shows
   through. Reason: clearing an opaque WebGL canvas without a kept drawing buffer is lost at every
   resize, and a hidden canvas cannot be wrong. To overrule: draw the empty plate before the file
   is read, which the mockup draws in its static picture.
5. **Too many warnings.** The guide says the warnings show in amber; it is silent on many of them.
   Chosen: the first three (`WARNINGS_SHOWN`, *proposed*) show, the rest fold under a closed
   "8 more warnings". Not chosen: grouping the same warning across instances into one line, which
   rewrites Orca's sentences, and the plan lets Orca's words reach a user only as Orca wrote them.
   To overrule: change `WARNINGS_SHOWN`, or group the lines in `result.js` if the owner accepts
   edited warnings.
6. **One megabyte.** The details' units test counts a million bytes; the record wizard-8
   (decision 16) chose 1,048,576 for Download "as the contracts count the 50 MB cap". Chosen: every
   file size a user reads counts a million bytes and a kilobyte a thousand; a size that would read
   1000 KB reads 1.0 MB. Reason: the part's row and the refusal "up to 7.5 MB" (7,500,084 bytes)
   are the sizes a user meets first, and the contracts' cap is never shown as a byte count. The
   effect: a file just under the 50 MB cap reads "52.4 MB". To overrule: count 1,048,576 in
   `units.js` as well, and change the refusal's 7.5 MB to its binary figure (7.2).
7. **"Slicing the plate" ticked at 1%.** The label and the order are the progress report's
   contract (stage 3 of 13, Orca started, no fraction), which a component may not rename;
   the card ticks each stage the slice job has passed, which is true. Declined in the wizard.
   To overrule: rename the stage in the contract and the slice service (for example "Starting the
   slicer"); the card follows the label it is sent.
8. **The supports stage not struck out with supports off.** The slice service reports
   "Checking and generating supports" whether supports are on or not (record wizard-6, Targets
   missed 1): Orca checks for unsupported regions in that stage, and its floating-cantilever
   warnings come from it. Striking it out would tell the user a stage was skipped that then runs.
   Declined. To overrule: strike it while supports are off and it is still to come, accepting that
   it is then ticked.
9. **The keyboard walk.** The details ask for Tab, Enter and Space. Chosen: also Shift+Tab (to
   come back to the step circles), typing the quantity, and Playwright's file chooser for the
   chooser the upload area opens on Enter; the focus leaving the page after the last element
   (and coming back on the next Tab) is the browser's own and is not counted as an element without
   visible focus. Visible focus is `:focus-visible` with an outline, a `::before` outline (the step
   circles below 480 px) or the layer bar's ring. To overrule: tighten the list in
   `tests_browser/test_keyboard.py`.
10. **The guide's "What is to be built, by phase" heading.** The finding says the section is some
    200 lines of what is built. Kept as it is: the plan links to its anchor, and the plan's
    documents are being changed by another builder at this moment. To overrule: rename it to say
    what is built, and change the plan's link in the same pull request.
11. **File-chooser interception for every page of the browser suite** (finding R1). The documents
    are silent. Chosen: the `page` fixture adds a listener that does nothing before any test runs,
    so interception is on from the page's creation to its close and a chooser no test asks for is
    left unanswered. Reason: it removes the race at its cause for every test, present and future,
    instead of a guard in each test that opens two choosers; the reviewer's proof and this batch's
    runs show it holds under load. To overrule: remove the listener and, in each test that opens a
    chooser after another, add a lasting listener of its own.
12. **Which clock measures a hold** (finding T2). The documents say the heartbeat reads the time
    through the clock seam and are silent on which clock. Chosen: a second clock of the seam,
    `steadyClock` (`performance.now()`, never stepping, from an origin of its own), for the three
    heartbeats only; every other reading of the time stays on `realClock` (`Date.now()`). Reason: a
    hold is a duration of under a few seconds, which a 104 ms step falsifies; the page's other
    times are moments compared with the front server's or kept across a reload (expiry, the stored
    plate's last use, retrying's 300 s), which need the wall clock, and which a 104 ms step does
    not change in any way a user sees. `realClock.now` was not moved to `performance.timeOrigin +
    performance.now()`, since that clock can stop while the computer sleeps, and the page's
    moments must count a closed lid. The seams test (`tests/seams.test.js`) still finds
    `performance.now` only inside `wizard/src/seams/`. To overrule: give the clock seam one
    `elapsed()` reading and pass one clock everywhere, or put every duration on the steady clock.
13. **`laidOut`'s clamp** (finding T3). Kept and tested rather than removed: `laidOut` reads the
    stored plate, not the Parts step's rows, and the Layout step joins instances to
    `Math.min(quantity, MAX_INSTANCES)` (`layout.js`); the two must agree whatever the stored
    quantity, and the clamps of `parts.js` are a different module's. To overrule: remove the clamp
    and the test, and rely on every writer of a stored plate holding the quantity.
14. **The private Playwright attribute** (finding T4). Declined. The test reads
    `page._impl_obj.listener_count("filechooser")`, the very count Playwright for Python's
    `ChannelOwner.on` and `.remove_listener` read to turn interception on and off; no public
    interface gives it, and a behavioural check would need to wait for a chooser no listener asks
    for, which only a wait of some seconds could show. Playwright is pinned (1.65.2 in
    `wizard/uv.lock`), and an upgrade that removes the attribute fails the test loudly with an
    `AttributeError`, never passes it silently, which is the moment to look at the race again. To
    overrule: delete the test and rely on the Enter test under load.

## Targets missed

1. **The browser suite, any number of times** (finding 10's requirement). The second round said it
   was met; it was not: the hold test failed in one of the reviewer's three runs (finding T2), from
   a cause no run of the second round met. On the third round's code (Sat 2026-11-28, 16:04 to
   16:17 Pacific), `make -C wizard test-browser` (199 tests) ran six times, each whole: runs 1 to 3
   on the machine as other builders left it (load average 0.9, 2.6 and 2.8 at their start;
   seeds 3378064810, 2858339370, 3372181444; 92, 92 and 92 s), runs 4 to 6 with four
   `sha256sum /dev/zero` processes each burning a processor throughout (run 6 with eight for its
   first minute; load 2.6 rising to 6.0, 5.7 to 7.1, 6.7 to 6.9; seeds 4272924829, 1158935671,
   266728648; 128, 127 and 179 s): six of six passed, 199 of 199 each. No test was retried or given
   a longer wait. Since the wall clock's step comes every 30 s whatever the load, the earlier runs'
   passes were luck of timing (a step had to fall inside the one-second hold); the test now sets
   the wall clock back during every hold, so a step can no longer fail it by chance. The second round's figures follow. The first
   round's flake, the file chooser on Enter, had the cause the reviewer found (R1), not the guess
   the first round acted on. On the second round's code, after merging `origin/main` on
   Sat 2026-11-28, `make -C wizard test-browser` (199 tests) ran six times: runs 1 to 3 on the
   machine as other builders left it (load average 2.4, 2.0 and 3.1 at their start), runs 4 to 6
   with four more processes each burning a processor (load 3.1, 7.5 and 9.7): five passed whole
   and run 6 (seed 4109909268) failed one test, the drawing fault of R6. After R6's fix, six more
   runs: 1 to 3 at load 2.8, 2.7 and 2.3, 4 to 6 under the four burners at load 4.2, 7.0 and 7.5
   (seeds 145068917, 3500347592, 4052698612, 3723661597, 1746187102, 1117943623): all six passed
   whole, 199 of 199 each. No test was retried or given a longer wait.
2. **A slice service that dies mid-slice** (finding 6): the card keeps its last figure for about
   30 s (22 s down and 10 s after it was back, in the reviewer's walk), with no line. The cause is
   the front server's: it reopens the slice service's stream with waits of 1, 2, 4, 8 and 16 s,
   keeps the page's stream alive with comment lines meanwhile, and tells the page only when the new
   process answers 404, so the page cannot tell. Left for the front server, whose builders are
   fixing it in another worktree.
3. **The first layer within 5 s of opening the Preview step** (finding 12): unmeasured from the
   opening of the step with the result around the view; the built figure, 0.8 to 1.7 s, is timed
   from the fetch by `make -C wizard measure-preview`, which shows the view alone. The frame rates
   and the memory in the step are unmeasured as well; memory had 8 to 32 MiB of margin before the
   result was added. Measuring them needs `measure_preview.py` to open the step, a change to the
   tool this batch did not make. Since finding 1's fix, `layout.catchUp` runs before every entry to
   the Preview step and on coming back: it waits for each part's orientation and, after a reload,
   for a placement check before the plate is read. That time adds to the unmeasured figure and is
   itself unmeasured (finding R5).

## Not done

1. **A drawing summary when the tab closes** (finding 14b): not built; the finding asks that the
   documents carry it, and the guide and the details file now say that the log counts fewer uses
   than there were. Building it needs a `pagehide` handler and a request that outlives the page
   (`fetch` with `keepalive`, which carries the page's headers, unlike `sendBeacon`) through the
   transport seam, which retries nothing; it is a new behaviour with its own tests, beyond this
   batch's fixes.
2. **The plan's phase 3 list** still names "the stored work tied to its user" for the wizard;
   built in phase 2. The plan is another builder's file in this round; the wizard's two files are
   true.

## For the owner to look at

- `make -C wizard look-result-send` writes the result beside the mockup's at four widths; look at
  320 px while the file is read (the row without its two small buttons, the light view) and at a
  plate with many warnings (three lines and "8 more warnings").
- `make -C wizard test-browser` runs the keyboard walk (`tests_browser/test_keyboard.py`) among the
  rest.
- In the running page: slice a plate, go back to Parts, raise a quantity and click the Send circle;
  the panel line says "Preview first: the plate is not sliced yet." Click the Preview circle: the
  new instance is placed and the plate is sliced again.
- Decision 6's effect (finding R4): with a million bytes to the megabyte, a sliced file just under
  the slice service's 50 MB cap (52,428,800 bytes) reads "52.4 MB" on Download's notification,
  while the slice service's refusal speaks of a file larger than 50 MB. Either keep it, or count
  1,048,576 bytes everywhere as decision 6 says how.
