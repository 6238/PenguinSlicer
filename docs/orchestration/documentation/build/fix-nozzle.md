# The plate's nozzle chosen before the printer reports: build record

Branch `fix/plate-nozzle-before-printer-reports`, Mon 2026-12-21.

## The cause

On `main`, `settleTarget` in `wizard/src/plate-target.js` (line 95) kept a stored plate's nozzle
whenever the target printer type offered it:

```js
const keep = stored.nozzle && !('reason' in sliceForOf(target, stored.nozzle, ctx));
```

It had no way to tell a nozzle the user picked from one `defaultNozzle`
(`wizard/src/printer-choice.js`, line 119) had filled in. A printer that is listed but has not
reported its nozzle yet (`nozzle` null, `nozzles` empty, as a printer just added from the
Printers section) gets the catalog's first nozzle for its printer type. For an H2S that is
0.2 mm standard. The plate stored that nozzle. When the printer then reported its 0.6 mm High
Flow nozzle, the stored 0.2 mm was still offered, so it was kept. The parts were sliced for
0.2 mm, and Send stayed off because the nozzles differed.

The joined tests met it because `pair_and_add` (`together/joined/wizard_printer.py`) closes the
Printers section once the printer is listed. Whether the first printers list that held the
printer already carried its nozzle decided the outcome. That is the failure of
`tests/test_browser_printer.py`'s printer tests in about two runs of three, and the third test's
"failed once, cause not found". The joined tests' order of events was honest: a real user who
moves fast meets the same order. So the joined tests were not changed.

## The rule built

The several printers design's details ("Which printer a plate starts on (the wizard)") say that
the nozzle chosen is set by `defaultNozzle` whenever the target is set, and that "the user's
choice on the Nozzle menu then stands until the target changes". They say nothing about a
report that arrives after the plate is set up, so the rule from the brief was built:

- A nozzle chosen by default, and not picked by the user since, is a **preselection**:
  `plate.nozzlePreselected` in the store, `nozzle_preselected` in the stored plate.
- At every settle, `settleTarget` makes a preselection the target's `defaultNozzle` as the
  printers list stands then. So the preselection follows the target printer's report when the
  report first arrives and when it changes after a swap, giving the nozzle the plate would have
  had if the report had come first.
- A nozzle the user picked is never changed by a report. `chooseNozzle` (the Nozzle menu) and
  Slice for … instead (`sliceInstead`) write `nozzlePreselected: false`. `chooseTarget` for a
  printer writes `true`, because a new target preselects again.
- A change of printer on the Send step keeps the nozzle chosen, as the design's table of changes
  requires, and writes `false`, so the kept nozzle stops following a report. Go back, and the
  Layout step's Go back after Lay out for, restore the mark as it was.
- A stored plate written before this fix has no `nozzle_preselected` and reads `false`. Its
  nozzle is kept exactly as before. Nothing in the stored plate's shape check changed, so such
  plates still open.

## Parts already sliced

This uses the wizard's existing behaviour for a change of the nozzle chosen. Nothing new was
added. The moved preselection changes `plate.sliceFor`. `opening.js` then works the
configuration out again for the new printer type and nozzle (tested in
`tests/plate-target-reads.test.js`), and the sliced plate no longer stands. The rule for that
is "A sliced plate is the plate as it stands": a configuration that differs makes `model()` give
`changed`, which is tested in `tests/invalidation.test.js`. The parts are then sliced again for
the new nozzle, the same as after a user picks another nozzle on the Settings step.

## Tests

Test-first. `a plate set up before its printer reports a nozzle takes the nozzle the printer
then reports` (`wizard/tests/plate-target.test.js`) puts the events in the failing order: a plate
set up on an unreported H2S, then the printers list with its 0.6 mm High Flow nozzle. On
`main` it failed for the right reason: the nozzle was `{0.2, standard}` where `{0.6, high_flow}`
was expected.

The cases around it, each once at the lowest level that shows it:

- `settleTarget`, as a table (`plate-target.test.js`): a report arriving, a swap, still nothing
  reported, the user's pick, a plate stored before the mark, another printer's report, and a
  fitted nozzle the printer type lacks (an A1 reporting High Flow keeps 0.4 mm standard).
- The controller (`plate-target.test.js`): the user picks before the report, and the pick is
  kept. A reloaded plate: with the mark it takes the nozzle reported since, and without the mark
  it keeps its own and writes nothing.
- `settings-choice.test.js`: `chooseTarget` writes `nozzlePreselected: true`, and `chooseNozzle`
  writes `false`.
- `sending-several.test.js`: a change of printer on the Send step keeps the nozzle and clears the
  mark, Go back restores it, and Slice for … instead writes `false`.
- `storage-printers.test.js` and `stage-boundary-3.test.js`: the mark is written and kept
  through a refresh, and the stage 2 storage reads `nozzle_preselected: false`.

## Runs

- `make -C wizard test`: page suite 2325 passed, tools 413 passed.
- The browser tests of the Settings and Send steps (`test_settings_printer.py`,
  `test_settings_step.py`, `test_send_choice.py`, `test_send_printer.py`,
  `test_result_send.py`): 105 passed. The whole `make -C wizard test-browser`: 525 passed in
  826 s.
- `make -C together install` ran offline. The uv cache served the sync, and the connector's
  wheels came from the main checkout's `together/.connector-wheels` through `PIP_NO_INDEX` and
  `PIP_FIND_LINKS`.
- `make -C together test`, five runs in a row, all 17 passed: 90.97 s, 93.54 s, 89.04 s,
  90.75 s and 95.89 s.

Every run named the same two tests as over the 10 s target:
`test_a_user_pairs_slices_sends_and_follows_the_print_to_the_last_print_note`, 11.0 to
12.3 s, and `test_a_second_printer_added_from_the_page_takes_a_send_while_the_first_prints`,
11.0 to 13.8 s. The machine was busy, with a load average near 6 on an 8-CPU limit, and the
whole suite took about 90 s against its usual 38 s. This is a finding, not yet confirmed on a
quiet machine.
