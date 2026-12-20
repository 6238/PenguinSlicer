# The fixes of stage 2's review

The fixer's record for [the review of stage 2](../reviews/stage-2-whole-build-review.md), on the
stage branch `build/bog-stage-2`, from `83c8eccf`. Each finding at its cause, test-first; each
mutation the review named applied by hand, seen failing, and restored with `git checkout`.

## The findings

| Id | What was done | The test that holds it | Mutation seen failing |
|---|---|---|---|
| F1 | The real-Orca printer walk pairs and adds through the Printers section with the joined suite's `pair_and_add`, its printer playing `nozzle_new_form`. Run once, it showed a second fault the collection error hid: the slice service's start-up slice (PR 172) writes a sliced file of its own, so both browser walks found two kept files. `SliceService.start` now waits for `slice_service_start_slice` when the start-up slice is on and keeps that file's name apart; `sliced_files` leaves it out | `make -C together test-orca`: 4 passed | — |
| F2, F14 | The tenth case `connector_needs_restart` read from the outage before the state `offline` (`outageOf`), with the design's sentence, "It keeps its pairing and its printers. Until it restarts, PenguinSlicer cannot send to <printer> or show its state.", one step "At the computer running the printer connector <name>, restart it." linking the guide's "After the update" section, the computer line, and on the Send step "Send is off until the printer connector is restarted on its computer."; `printer_case_shown` accepts it. The pairing guide's and the printer connector guide's sentences match the page; the guide page rendered again | `wizard/tests/printer-case-several.test.js` | `outageOf` without the case: 1 test fails |
| F3 | For a printer of the list (one carrying `printer_connector`) every step and sentence that pointed "below" (the access code's field, the IP address's field, Unpair this printer) is read with the place in the configuration's Printers section (`listedText`, `LISTED_PLACES`), the works line says what the printer's screen shows, and no field opens. The IP address and Unpair steps had the same fault (2D's doubt) and are fixed with it. The relay's error reports hold no such step | the same file | `listed()` not called: 2 tests fail |
| F4 | Test only | `delivery/relay/tests/test_relay_protections.py::test_an_addition_made_twice_at_once_through_two_relays_keeps_the_first_record_written` (a store that runs the other relay's addition at the moment of the first relay's write) | M1 (`if_absent` removed): fails |
| F5 | Test only | `test_two_removals_of_one_printer_through_two_relays_keep_the_first_remover_and_one_history_line`, `test_a_removal_crossing_an_additions_expiry_leaves_the_addition_not_added` | M2 (the state check removed): both fail |
| F6 | Test only | `test_a_second_printer_connector_listing_the_firsts_printer_is_handed_no_job` | M5b: fails (the second connector handed the job) |
| F7 | Test only, the two windows across a deploy's two relays | `test_the_gate_of_the_other_relay_refuses_once_the_printer_record_says_removing`, `test_a_grant_racing_the_jobs_ending_by_a_removal_is_refused_at_its_conditional_write` | M14: the first fails; M14c: the second fails |
| N2 | A send while the case stands, in `test_a_connector_without_several_printers_needs_a_restart` | `delivery/relay/tests/test_relay_upgrade.py` | M6b: fails |
| F8, N6 | `certificate.reduced_issuer` replaces every place the issuer's name holds the configured serial number or the certificate's common name (5 characters or more, any case) by `<serial ending XXXX>`; `Looking.certificate` tells that, its own log line adding "(reduced: it held the serial number)"; an issuer naming no serial is kept. The simulated printer keeps its self-signed certificate (the review's other suggestion, a throwaway authority, is not needed once the connector reduces); its comment corrected. The two joined tests' set-asides removed; `test_printer.py` also asserts the issuer reduced | `delivery/connector/tests/test_connector_certificate_line.py` (the simulated printer's own certificate); `together/tests/test_printer.py`, `test_browser_printer.py` | the reduction skipped: 2 tests fail |
| The owner's rule | Decided by the owner on Sat 2026-12-19 (not written as an open choice): the log bucket keeps the printer's own messages whole for calibration runs. Stated in the architecture's security, the several printers design and the front server's details, "The log"; [the owner's feedback, section 13](../owner-feedback.md) | — | — |
| F9 | The child's environment gives `PENGUIN_SLICE_START_SLICE=0`, as `conftest.py` does | `slice/tests/test_sentry_process.py`: 1 failed with no Orca linked before, 2 passed after; the whole slice suite passed with `slice/tools` absent | — |
| F10 | `verify=False` on the fifty held clients, the short client and `open_stream`'s; the 300 s guard is now the per-test limit's 30 s, said to be a hang guard | the test, alone: 0.33 s | — |
| F11 | `delivery.connector_needs_restart`'s remedy is "Restart the printer connector on its computer, then send again."; the fetch of the three values from a connector without `printer_values` is answered at once `409 delivery.connector_needs_restart`, variant `values`: "The printer connector <name> needs a restart to take PenguinSlicer's update." / "Restart it on its computer, then try again.", outcome `needs_restart`; the printer's screen shows it with Try again. New example `printer-values-needs-restart.json` | `test_printer_values.py::test_a_connector_without_printer_values_is_never_asked_and_answered_at_once_to_restart`, `test_relay_errors_stage_2.py`, `printer-screen-values.test.js`, `printers-section.test.js` | — |
| F12 | The design's `upload_refused` and `start_not_shown` are `delivery.upload_failed` and `delivery.start_timeout`; each remedy now says to check that LAN Only Mode and Developer Mode are on. The link "How to check" beside it on the print card is not built (the ended card knows no model): backlog entry "How to check, on the print card" | `test_relay_errors_stage_2.py::test_an_upload_refused_or_a_start_not_shown_says_to_check_lan_only_and_developer_mode` | — |
| F13 | The design says an access code is 4 to 32 characters, so the accepted length stays and the log's withholding and Sentry's gate look for a held value from 4 characters (`SHORTEST_WITHHELD`, `SHORTEST_IN_HAND`) | `test_printer_routes_withholding.py::test_an_access_code_of_the_shortest_length_the_relay_takes_is_withheld_in_any_text`, `test_sentry_gate.py::test_an_access_code_of_four_characters_in_hand_is_replaced` | — |
| N1 | `config.PrintersNotAList`: a `printers` that is not a list refuses the file as one that cannot be parsed, with a sentence naming no value; `run` waits | `test_connector_settings_file.py::test_printers_written_as_one_table_are_refused_and_the_file_never_rewritten` | — |
| N3 | `area.js` names the mockup's sixth rule; the browser test opens Change and Add a nozzle on the printer's screen and finds them inside the one form, above its foot | `wizard/tests_browser/test_config_area_navigation.py::test_every_stage_2_screen_holds_the_six_rules` | — |
| N4 | "This printer connector is already adding 5 printers."; the session guide's "a plate sliced for" made "parts sliced for"; the four sentences joined by "so" or "since" made two sentences or one without it, in the page, the specs and the guides | the words tests and `check_user_words.py` | — |
| N5 | `shared_start` times the shared servers' and Chromium's start, prints it on its own line and leaves it out of the first test's time against the target | the joined run: "The shared servers and Chromium took 0.5 s to start, …" | — |

Documents changed with them: the components' `README.md` and `README-details.md`, `CLAUDE.md`'s
gotcha on the log's withholding, the contracts and their examples, the specs' differences, the
plan's "For the owner when he is back", and the backlog (a save while the slice service cannot
be reached; `printer_model_disagrees`; How to check on the print card; the row of the page's
words for several printers removed, now built).

## Not done, and why

- The before-other-groups mockup (`docs/mockups/before-other-groups/`) still shows "is not
  connected, so these cannot be shown." and the removal question with "since": mockups are
  references, not edited; the page and the specs carry the new words.
- `wizard/tests_browser/look_send_step.py` keeps the old remedy of a failed upload in its own
  answer: a look target's picture, not run by any suite.
- The link "How to check" on the print card (F12), in the backlog.

## The runs, each once, one at a time

On Sun 2026-12-20, at the last commit before this record, `DISPLAY` `:99` with `Xvfb` running,
the slice service's fast suite run with `slice/tools` absent and the real-Orca walk with it
linked.

| Run | Last line |
|---|---|
| `make -C slice test` | `2950 passed, 29 subtests passed in 35.73s` |
| `make -C delivery test` | `4071 passed, 160 deselected, 3757 subtests passed in 35.41s` |
| `make -C front test` | `4986 passed in 49.37s` |
| `make -C wizard test` | `tests 2107, … pass 2107, fail 0`; `406 passed in 18.24s` |
| `make -C onshape test` | `contracts/examples/settings-at-bounds.json: in step with the table of settings` |
| `make -C deploy test` | `483 passed in 1.90s` |
| `make -C delivery test-sim` | `142 passed, 4089 deselected in 28.97s` |
| `make -C together test` | `16 passed in 35.95s`, no test over its target; the shared start 0.5 s on its own line |
| `flock … browser.lock make -C wizard test-browser` | `492 passed in 204.93s (0:03:24)` |
| `make -C together test-orca` | `4 passed in 14.11s` |
| The five contract scripts | `ok` (four); `…in step with the table of settings` |
| The three `--self-test`s | `ok` each |
