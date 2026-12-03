# Record of batch invalidation-review: item 22, no old sliced file on offer

Batch of the build of [the owner's phase 2 review feedback](../../../phase-2-review-feedback.md),
item 22, on branch `feedback/phase-2-review` in the worktree `fb-integrate`. Begun Wed 12-02
20:42 PT; this record written Wed 12-02 PT and completed with the suites' results below.

The reviewer did not write the wizard. The rule reviewed: **no way for the wizard to offer,
preview, download or send a sliced file made from inputs other than the ones the user now has;
any change on the Parts step, the Settings step or the Layout step makes the sliced file out of
date, neither shown as current nor served until the plate is sliced again; and the front server
never answers a request for a plate's sliced file with one made from an earlier plate
configuration.**

## How the wizard decided, before this review

- `slicing.js` held one slice in hand (`current`: its id, the fingerprint of the plate
  configuration it submitted, the body) and a view (`card`, `done`, `failed`…). Its `model()`
  gave `done`, with the slice id and the sliced body, whenever the view was `done`, whatever the
  plate had since become.
- Every use of the sliced file reads `model()`: the result's figures and the layer preview
  (`result.js`, `panel/preview-step.js`), the Send step's card and its button (`panel/send-step.js`),
  Download (`result.download`), Send to a printer (`sending.js`) and the print card's failed print
  (`printing.js`).
- The store's `sliced` (which holds a tab click past the Preview step, `panel.js` `whyNotLeave`)
  was set `true` by any `done` report, and recomputed by `plateChanged` (fingerprint and
  `laidOut`) after a change of the plate, only while the view was `done`.
- So the protection was the panel's hold on the way to the Send step plus the Preview step
  slicing again on entry: not a property of the sliced file's uses.

The front server keys every sliced file and its record by the slice job's id
(`sliced/<user_key>/<slice>.gcode.3mf` and `.json`); no request names a plate.

## The inputs of a slice

The plate configuration the page submits (`plate-configuration.js`): the parts an instance names
(each part's `name`, `sha256`, `units`); each instance's part, lay (`orientation` or `rotation`),
`angle`, `x`, `y`; the chosen profile's `printer`, `filament`, `process`; `overrides` (the
profile's own, with the user's changes on top); and `plate_id`. Besides it, the parts' quantities
(an instance count the Layout step has not yet followed) and the parts still arriving. Not an
input: `local_time` and `submission_id` (decision 6).

## The cases

"Before" is what the code did before this batch; "Held (panel)" means the panel's hold kept a
user from the old file while the model still offered it to any caller. Every test in
`tests/invalidation.test.js` tries, at once after the change, every use: the step's model, the
result's figures, the Send step's card, the slice id, the layer preview's ghost and file,
Download (and that nothing was asked of the front server or saved), the store's `sliced`, and
the way to the Send step from each earlier step. Tests marked † failed before the fix and pass
after it.

Test files: F = `wizard/tests/invalidation.test.js`; FP = `wizard/tests/parts.test.js`;
FS = `wizard/tests/slicing.test.js`; FC = `wizard/tests/coming-back.test.js`;
FST = `wizard/tests/storage.test.js`; B = `wizard/tests_browser/test_invalidation.py`;
FR = `front/tests/test_no_old_sliced_file.py`; FRS = `front/tests/test_printer_send.py`;
J = `together/tests/test_browser_scenarios.py`; JS = `together/tests/test_browser_sign_in.py`.

| # | Input | Change | Use of the sliced file | Before | Test | Fix |
|---|---|---|---|---|---|---|
| 1 | Parts | A part added (still arriving or not placed) | Every use | Held (panel) | F "Parts: a part added" † | By construction (decision 1) |
| 2 | Parts | A part added and placed | Every use | Held (panel) | F "Parts: a part added and placed" † | By construction |
| 3 | Parts | A part removed | Every use | Held (panel) | F "Parts: a part removed" † | By construction |
| 4 | Parts | A part removed and its instances taken away | Every use | Held (panel) | F "Parts: a part removed and its instances taken away" † | By construction |
| 5 | Parts | A part removed, then added again in the same place | Every use while removed; the same file again once the plate is the same | Held (panel) | F "a part removed and added again in the same place is the sliced plate again" † | By construction; decision 3 |
| 6 | Parts | A quantity raised | Every use | Held (panel) | F "Parts: a quantity raised" †; FS "a quantity changed after slicing…" | By construction |
| 7 | Parts | A quantity lowered (instance not yet taken away, and taken away) | Every use | Held (panel) | F "Parts: a quantity lowered" †, "…and its instance taken away" † | By construction |
| 8 | Parts | The units changed (the part read again in the other units) | Every use | Held (panel) | F "Parts: the units changed…" † | By construction |
| 9 | Parts | Remove all parts, then the same parts added and placed the same | Every use; entering Preview slices the new plate | **Broken**: the old plate's slice was offered as the new plate's | F "New plate, then the same parts added and placed the same…" † | `plate_id` in the comparison (decision 2) |
| 10 | Parts | A part still arriving when the Preview step is entered | Every use: the plate was sliced without it and that file offered | **Broken** | F "a part still arriving when the Preview step is entered…" †; B "test_a_part_still_arriving…" † | The Preview step waits for it (decision 4) |
| 11 | Parts | A part arriving after slicing, refused while the Preview step waits | The sliced plate as it was comes back, nothing submitted | New behaviour | F "a part still arriving after slicing, refused…" | Decision 4 |
| 12 | Settings | The filament | Every use | Held (panel) | F "Settings: the filament" † | By construction |
| 13 | Settings | The profile | Every use | Held (panel) | F "Settings: the profile" † | By construction |
| 14 | Settings | A quick change: Infill, Walls, Supports | Every use | Held (panel) | F "Settings: a quick change (Infill)", "(Walls)", "(Supports)" † | By construction |
| 15 | Settings | A setting in advanced settings | Every use | Held (panel) | F "Settings: a setting in advanced settings" † | By construction |
| 16 | Settings | Reset all | Every use | Held (panel) | F "the Settings step's Reset all…" † | By construction |
| 17 | Settings | The profile's own override edited by an administrator, read again | Every use | Held (panel) on an earlier step; **broken** on the Preview and Send steps (rows 31, 32) | F "Settings: the profile's own override edited…" † | By construction |
| 18 | Settings | The profile's process changed in the configuration, read again | Every use | As row 17 | F "Settings: the profile's printer profile changed…" † | By construction |
| 19 | Settings | The filament dropped from the configuration, read again | Every use | As row 17 | F "Settings: the filament dropped…" † | By construction |
| 20 | Settings | The profile dropped from the configuration, read again | Every use | As row 17 | F "Settings: the profile dropped…" † | By construction |
| 21 | Layout | An instance moved across, moved up | Every use | Held (panel) | F "Layout: an instance moved across", "moved up" † | By construction |
| 22 | Layout | An instance turned | Every use | Held (panel) | F "Layout: an instance turned" † | By construction |
| 23 | Layout | An instance laid on another face | Every use | Held (panel) | F "Layout: an instance laid on another face" † | By construction |
| 24 | Layout | Auto-orient | Every use | Held (panel) | F "Layout: auto-orient…" † | By construction |
| 25 | Layout | Arrange | Every use | Held (panel) | F "Layout: Arrange…" † | By construction |
| 26 | Layout | Turn it to fit | Every use | Held (panel) | F "Layout: Turn it to fit…" † | By construction |
| 27 | Any | A change put back before slicing again | The same sliced file offered again, nothing submitted | Held | F "a change put back makes the plate the sliced plate again…" † | Decision 3 |
| 28 | While slicing | A change made while the slice runs; the slice ends after it | The ended slice marked the plate sliced: the Send tab went past the Preview step to the old file's card, Download and Send | **Broken** | F "a change made while the slice runs…" †; B "test_a_slice_that_ends_after_an_instance_moved…" †; J "test_a_slice_that_ends_after_the_plate_changed_is_never_offered…" † | `stands()` when a slice ends, and by construction |
| 29 | While slicing | A change made and put back before the slice ends | The slice that ends is the plate's | Held | F "a change made while the slice runs and put back…" | — |
| 30 | While slicing | The configuration read again on the Preview step while the slice runs | The card went on with a slice of the plate as it was | **Broken** (its result would be shown as current) | F "a configuration read again on the Preview step while the slice runs…" † | Read again and sliced (decision 5) |
| 31 | After slicing | The configuration read again on the Preview step, changing the plate | The result and the layer preview stayed, shown as current | **Broken** | F "a configuration read again on the Preview step after slicing…" † | By construction; decision 5 |
| 32 | After slicing | The configuration read again on the Send step, changing the plate | The card, Download and Send stayed on | **Broken** | F "a configuration read again on the Send step…" †; B "test_the_configuration_read_again_on_the_send_step…" † | By construction; decision 5 |
| 33 | After slicing | The same configuration read again | Nothing changes | Held | F "the same configuration read again changes nothing…" | — |
| 34 | Use: Download | The plate changes while Download asks the details | The old file was saved | **Broken** | F "a Download whose details arrive after the plate changed saves nothing" † | By construction (`result.download` re-reads the model) |
| 35 | Use: Send to a printer | The plate changes on the Send step | Send stayed on and sent the old slice | **Broken** | F "Send to a printer after the plate changed sends nothing" † | By construction |
| 36 | Ways round | The step tabs, from each step before the Send step | Held until sliced again | Held (panel) | F every row's last check (`heldBy` from Parts, Settings, Layout, Preview) | By construction |
| 37 | Ways round | Back | Back changes no input; the step moved to shows the model, which is worked out at each use | Held | F (every use read on any step) | By construction |
| 38 | Ways round | A reload; the page's own reload for a new version | A stored slice of another fingerprint is never followed or offered | Held | FS "a page opened on a plate changed since its stored slice…"; FC "a plate changed since its stored slice counts as one with no slice job", "a plate changed while the asking is answered…", "the page's own reload on the Send step with no slice of the plate as it stands…" | — |
| 39 | Ways round | The page coming back to a stored plate | As row 38 | Held | FC "a page stored on the Send step with no slice of the plate as it stands opens the Preview step…" | — |
| 40 | Ways round | A sign-in trip in the middle | The trip is a reload: as row 38 | Held | JS "test_a_page_following_its_slice_signs_in_again_and_comes_back_to_it_saying_nothing"; FC as row 38 | — |
| 41 | Ways round | A second tab on the same plate | With the browser's locks a second tab, a duplicated one included, never holds the same plate; each tab offers only the slice of its own plate in memory | Held | FST "a duplicated tab, whose sessionStorage names a plate the first tab holds, begins a plate of its own", "two tabs open at once each work with their own plate…" | — |
| 42 | Front server | Any request for a sliced file | No request names a plate; each names its slice job | Held | FR "test_no_request_names_a_plate…" | — |
| 43 | Front server | Two slice jobs of one plate, both stored | Each answers its own file and details | Held | FR "test_two_slice_jobs_of_one_plate_each_answer_their_own_file_and_details"; J "test_a_plate_changed_while_slicing_and_after…" (details by slice id) | — |
| 44 | Front server | A slice job replaced by a later one of the same plate | `409`, never the later one's file | Held | FR "test_a_slice_job_replaced_by_a_later_one_of_the_same_plate_has_no_sliced_file"; J as row 43 (`409`) | — |
| 45 | Front server | A send of one of two slice jobs of a plate | The relay is handed the file of the slice job named | Held | FRS "test_a_send_hands_the_relay_the_sliced_file_of_the_slice_job_it_names_never_a_later_ones" | — |

**45 cases; 8 were broken** (rows 9, 10, 28, 30, 31, 32, 34 and 35; rows 17 to 20 were broken
only when the configuration is read again on the Preview or Send step, which rows 31 and 32
are), every other one held by the panel's hold or by the front server's keys. The broken ones a user could meet in
ordinary use were row 28 (change the layout while the slice runs, then take the Send tab: the old
file downloads) and row 10 (move on while a part uploads: the plate is sliced without it).

## What was made true by construction

`slicing.model()` gives `done` only when `stands()` holds at that call: the same `plate_id`, the
stored instances making up the parts' quantities (`laidOut`), and the fingerprint of the plate
configuration made now from the stored plate and the store's configuration equal to the one
submitted. Otherwise it gives `changed`, which every use reads as no sliced plate. Since every use
of a sliced file in the wizard reads `model()` (checked by reading `result.js`, `send-step.js`,
`preview-step.js`, `sending.js`, `printing.js`: none keeps a slice id of its own past a call), no
path round the steps can reach a sliced file beside any plate but its own. The store's `sliced`
follows the same function. Judged sound and not a rewrite: one function of about ten lines, read
where the model was already read; the cost is one plate configuration and hash per call of
`model()`, small beside the drawing that calls it.

## Decisions made

1. **The rule is made true by construction in `model()`** (above), not by adding holds to each
   use: a new use of the sliced file is covered without thought.
2. **The same plate means the same `plate_id`.** Remove all parts begins a new plate; even with
   the same parts placed the same, the old plate's slice is not offered for it. The feedback
   lists "New plate" among the changes that make the sliced file out of date.
3. **A change put back offers the same sliced file again** without slicing: its inputs are again
   the user's, which is what the rule asks; slicing again would only make the user wait.
4. **A part still arriving is one of the user's inputs.** The Preview step waits for the Parts
   step's work (`parts.idle()` in `ready()`, `main.js`) before it reads the plate, its card
   saying "Waiting for your parts to arrive" (`WAITING_PARTS`, a new sentence) over what the step
   showed, which comes back if the wait ends with nothing newer (a part refused). A part arriving
   on the Preview step therefore joins at once, and the "arrived after you left the Parts step"
   notification is given on the Settings and Send steps only. This departs from the guide's
   earlier reading of decision 23 (a part arriving late joins only on the Layout step), which
   let the Preview step slice without it.
5. **A plate changed under the Preview step** (only the configuration read again can do it) is
   read again as entering reads it, and sliced by itself; under the Send step the page goes to
   the Preview step, which does the same, as coming back already does for a Send step with no
   sliced plate. No new message: the slicing card says what is happening. Each plate state is
   read again by itself once (`readAgain`), so a plate that cannot be made to stand never loops.
6. **`local_time` is not an input**: it names the file and moves each minute.
7. **The fingerprint is over the JSON of the overrides in insertion order**, so the same
   changes made in another order read as a changed plate: safe (a needless slice, never an old
   file), left as is.
8. **A send already pressed is not recalled** by a change made while its request travels: it
   names the slice job the user pressed Send beside.
9. **The joined suite tells slice jobs apart by their details' `slice`**, not by bytes: the
   stand-in Orca writes the same bytes for every plate (found while writing row 43's joined
   check; the old `body == made[-1]` check of that test could not tell an old file from a new one
   either). The front server's fast suite tells files apart by their bytes.
10. **The `preview-page.js` fake's storage hands out `plate-1`, `plate-2`…** rather than one fixed
    id, so that Remove all parts makes a new `plate_id` as in a browser.

## Targets missed

None.

## Not done

- A second tab without the browser's locks (a page served over plain HTTP from another
  machine) can open the same stored plate as a duplicated tab. Each tab still offers only the
  slice of the plate in its own memory, and a reload checks the stored slice against the stored
  plate, so the rule holds by the same comparison; no test opens two pages over one storage
  without locks. Hosted, the page is served over HTTPS, where the locks exist.
- Slice job ids are 64 random bits; two jobs with one id would share a record under
  `if_absent`. Not tested; the chance is negligible.

## Needed from another lane

- **Slice service (stand-in Orca, `slice/tests/fake_orca.py`):** write something of the plate
  configuration into the sliced file it makes (for example the instances' count and places), so
  that a joined test can tell sliced files apart by their bytes.
- **Slice service, optional hardening:** a repeat of a `submission_id` with a different body is
  answered as a repeat of the first (`pool.remembered`); the wizard never does this (FS "a
  submission whose answer was lost is repeated with the same value…"), so nothing is broken.

## For the owner to look at

- The waiting card's list of stages marks "Waiting for the slicer" as the current stage under
  the line "Waiting for your parts to arrive" ([the pictures](../look/invalidation-review/README.md)).
- The page moving by itself from the Send step to the Preview step when the configuration read
  again changes the plate (decision 5).

## Suites

Run Wed 12-02 between 20:55 and 21:20 PT, after the last change of code, each passing:

- `make -C wizard test`: 1,373 page tests on Node (random order, seed 1609342212) and 320
  tools' tests, all passed. `tests/invalidation.test.js` with `slicing`, `result` and
  `coming-back` run five times more in random order: 218 passed each time.
- `make -C wizard test-browser`: 340 passed.
- `make -C front test`: 2,032 passed.
- `make -C together test` (the joined suite): 92 passed in 1,082 s.

Seen failing before the fix (the wizard's sources of the commit before the fix checked out and
built): the three tests of `tests_browser/test_invalidation.py` and the joined test of row 28;
35 of the 37 tests of `tests/invalidation.test.js` as first written. Mutations by hand: the
`stands()` check taken out of `model()` fails 35 of 39; the `plate_id` comparison taken out fails
row 9's test.
