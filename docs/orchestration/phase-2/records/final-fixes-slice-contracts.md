# Batch final-fixes-slice-contracts: the final review's findings on the slice service and the contracts

Built Sat 2026-11-28 on the branch `phase-2/final-fixes-slice-contracts`, from `origin/main`,
with `origin/main` merged in again before the pull request. The batch fixes the final
review's findings on [the slice service](../../../../slice/README.md) and
[the contracts](../../../../contracts/README.md), and changes the words of the slice
service's sentences, which two reviewers raised. Other batches were fixing the wizard, the
front server and the plan's documents at the same time; this batch kept to `slice/`,
`contracts/`, the slice service's two documents and the one row of
[the plan](../../../plans/penguin-slicer-plan.md)'s known future work (with the sentence of
its standing requirement "Words" that names the same work).

Checked at the end: the slice service's fast suite, 1,744 tests, three times in random order,
twice of them on two workers; branch coverage 100%; the real-Orca suite once, under the
shared real-Orca lock, 122 tests passed in 6 minutes 26 seconds. After the review's fixes:
the fast suite, 1,757 tests, twice in random order on two workers and once for coverage
(branch coverage 100%); `origin/main` had nothing new to merge; the real-Orca suite once
more under the lock, 122 tests passed in 6 minutes 31 seconds.

## The findings, one by one

From the reviewers' file on the slice service:

1. **A setting Orca refuses ends as "The slicer could not slice this plate", with Orca's
   reason dropped** (minor): fixed. Orca's return code -51 (settings it refuses before it
   slices, such as a 9 mm first layer on a 0.6 mm nozzle) is now `slice.bad_overrides`, whose
   action is `choose_profiles`, so the wizard already offers Back to Settings without a change
   of its own. Its sentence names the settings the plate changes from its process profile
   ("The slicer cannot use these print settings together on this printer. This plate changes
   First layer height from the profile."), and its remedy puts one back. Orca's own reason
   ("Layer height cannot exceed nozzle diameter."), read from its debug log, is now in the
   detail and in the log's `orca_reason`. It does not reach the user: see decision 2.
   Tests: `tests/test_errors.py` `TestSettingsOrcaRefuses` (the fake Orca's new mode
   `refuse_settings`), `tests/test_slicer.py` (the table of Orca's codes), and the upstream
   check `test_a_setting_orca_refuses_before_slicing_names_the_changed_settings`, which runs
   the real Orca through the HTTP interface.
2. **The slice service's output mixes werkzeug's access lines and terminal colour codes
   with its JSON lines** (minor): fixed. While `serve` runs, werkzeug's logger writes only
   through the slice service's log. Its access lines are dropped. Any louder message becomes
   a JSON line, `http_server_message`. Test: `tests/test_serve_stop.py`
   `test_the_output_is_json_lines_only_with_no_access_lines` (seen failing first), with
   `tests/test_cli.py` `TestTheWebServersOwnMessages`.
3. **"Ask a mentor" and "the print server" reach the wizard's users on many slice
   failures** (minor, raised by two reviewers): fixed. Every sentence and remedy the slice
   service writes now uses plain words; decision 9 lists each old and new sentence. Test:
   `test_no_report_names_a_role_or_the_server_by_an_old_or_internal_name`, over every code.
   The plan's row of known future work now holds printer delivery's words alone.

From the reviewers' file on the contracts:

4. **The 50 MB limit is two different byte counts on the two sides** (blocking): left, as
   the batch was told. It belongs to the front server's fixer (see Targets missed).
5. **The plate configuration contract opens with a false statement of what is built, and
   its main example is refused** (blocking): fixed. The opening now says that the slice
   service reads the phase 2 form, and which sections describe the form before phase 2. The
   section "To be built" is now "The form built in phase 2" and says that all of it is
   built. The old example is renamed
   [plate-configuration-before-phase-2.json](../../../../contracts/examples/plate-configuration-before-phase-2.json),
   and the contract says the slice service refuses it as it is. A new fast test,
   `tests/test_contracts.py`
   `test_every_current_plate_configuration_example_is_read_by_the_real_reader`, reads every
   plate configuration under `contracts/examples/` that is presented as current (14 files)
   through the real reader. It was seen failing on the old file's name first.
   - The table of settings' note, "the front server's passing it on and the wizard's
     advanced mode are their builders'": fixed. It says all three are built.
   - The wizard's built files, "the front server's half ... comes with the front server in
     phase 2": fixed. It says both halves are built.
   - The error report's examples, `error-report.json` "as built": fixed. It is called the
     same failure as reported before phase 2, kept as the earlier form, and the example with
     `orca_sentence` comes first as the slice service's report.
6. **The examples' README and some examples no longer match what is sent** (minor): fixed.
   - The README called the fractional `elapsed_s` and `print_time_s` a broken rule. The
     contract already excepts the progress reports. It now excepts the summary's
     `print_time_s` too, which the slice service writes as a decimal, and the README says
     the contract allows both.
   - The done reports carried `stage`, `stage_label` and `fraction`: fixed in
     [slices-list.json](../../../../contracts/examples/slice-http/slices-list.json),
     [slice-done.json](../../../../contracts/examples/wizard-front/slice-done.json) and
     [slice-events.txt](../../../../contracts/examples/wizard-front/slice-events.txt).
     `tests/test_web.py` now holds the example's done report to the real one's fields. The
     front server's fast suite (1,084 tests) and the wizard's fast suite (934 Node tests and
     184 Python tests) pass on the changed files.
   - [log.json](../../../../contracts/examples/slice-http/log.json) showed no line of the
     process's own: it now ends with a `slice_service_stopping` line. The contract lists the
     process's own events and says they carry no `job` or `user_key`.

## The review of the pull request, finding by finding

A reviewer who did not write the batch reviewed pull request #52. Each finding was checked
against the code before anything changed.

1. **Dropping werkzeug's access lines removed the only trace of some error reports**
   (blocking): fixed. The finding was right: `GET /nothing` and a slice job that does not
   exist wrote no line. Every answer of 400 or more that wrote no line now writes
   `slice_http_refused` (decision 11). The docstring of `__main__._ToTheLog`, the serve
   paragraph and the log paragraph of `slice/README-details.md`, decision 5 above and the
   contract are now true. Tests, seen failing first: `tests/test_web.py`
   `TestEveryAnswerIsAnErrorReport` (four new tests) and the new assertion in
   `tests/test_serve_stop.py` `test_the_output_is_json_lines_only_with_no_access_lines`,
   which runs `serve` and sends `GET /nothing`. Two older tests held the old behaviour, a
   405 on `/parts` with no line and an unknown slice job with no line; they now expect the
   new line.
2. **No test had exactly 5 changed settings** (minor): fixed.
   `test_exactly_five_changed_settings_are_all_named`. The mutation of `>` to `>=` now fails
   it (tried by hand).
3. **The new contracts test was not named in the details file** (minor): fixed, under
   "The plate configuration in its phase 2 form", Tests.
4. **Some remedies offer a retry on a report whose `retryable` is false** (minor): declined.
   `retryable` says whether the same request may succeed if sent again unchanged; the
   remedy speaks to the user, for whom slicing again later after the disk or the profiles
   are mended can help. Changing either needs the owner's word on decision 9 and touches the
   wizard's buttons, another batch's. Left under Targets missed.
5. **The HTTP contract claimed standard error holds the JSON lines and nothing else**
   (minor): fixed. It now says no access line appears, and that text Python writes itself
   (a traceback of a thread outside any request, a warning) would still be plain text.
6. **The opening of the plate configuration contract named its sections by their heading's
   ending** (minor): fixed. It names every subsection of "The form built in phase 2", from
   the first to the last.
7. **A -51 report carries the stage `checking`** (minor): declined, as decision 4 records:
   one code keeps one stage, and changing it reshapes `SliceError`. Left under Targets
   missed.
8. **The changed-setting comparison was a string comparison with the profile file**
   (minor): fixed (decision 12). Test:
   `test_a_value_the_profile_has_in_other_words_is_no_change`, seen failing first.
9. **A missing space in the parametrize row of `tests/test_slicer.py`** (minor): fixed.

## Decisions made

1. **Orca's -51 is answered as `slice.bad_overrides`, not with a new code.** The documents
   do not say. The reviewer left it to the owner: either the slice service recognises the
   error, or the wizard checks layer heights first. I chose to reuse the existing code for a
   refused setting. Its action `choose_profiles` and the wizard's existing row for the code
   send the user to Settings, which is where the fix is, and no other component has to
   change. A new code would have shown Slice again and Back to Layout until the wizard
   learned it. Cost: one code now covers a refusal at the checks and a refusal by Orca; the
   detail tells them apart ("orca code -51"). To overrule: add a code such as
   `slice.settings_refused` to the slice service, the error report contract's table and the
   wizard's rows.
2. **Orca's own reason for -51 stays out of the user's sentence.** The task asked for Orca's
   sentence wherever the contract's `orca_sentence` allows it. The contract
   ([error-report.md](../../../../contracts/error-report.md), Rules) and the plan's standing
   requirement "Errors" allow Orca's words on the two failures about a gap only. So the
   reason goes to the detail and the log only. The user's sentence instead names the
   settings the plate changes. To overrule: add `slice.bad_overrides` (or a new code) to
   the contract's list of codes that carry `orca_sentence`, and to the wizard's Details,
   and set `orca_sentence` from `slicer.orca_log_validate_error`.
3. **The sentence names the changed settings by Orca's label, at most 5 of them**
   (`plate_configuration.CHANGED_SETTINGS_NAMED`, *proposed*). A setting counts as changed
   when its value in `overrides` differs from the process profile's. This includes the
   profile's own overrides from the configuration, because the slice service cannot tell
   those from the user's changes. The slice service cannot tell which setting Orca refused
   without mapping Orca's sentences one by one, and only one sentence was measured. To
   overrule: map Orca's validation sentences to settings, and name only the refused one.
4. **The -51 report keeps the stage `checking`**, the stage of its code in `errors.CODES`
   and the details file's table. One code keeps one stage. To overrule: let a `SliceError`
   carry its own stage.
5. **werkzeug's access lines are dropped, not reformatted.** The details file was silent.
   Every refusal writes a line of its own, and so does every slice job transition. An
   access line for each poll of a progress stream would only add to the log. (The first
   version of this batch claimed this without making it true: a path not offered and a
   slice job that does not exist wrote no line. The pull request's review found it; see
   decision 11.) A message of WARNING or above becomes a JSON line of its own,
   `http_server_message`, cut to `HTTP_SERVER_MESSAGE_CHARS` (2,000, *proposed*). The two
   lines `serve` writes when it refuses to start stay plain text, before any JSON. To
   overrule: write each access line as a JSON line in `__main__._ToTheLog`.
6. **The old example is renamed rather than corrected.** The task allowed either, whichever
   the contract's own text supports. The contract keeps the old form because the sliced
   file's example was made from it, and the slice service's tests derive the phase 2 form
   from it. Correcting it would duplicate
   [plate-configuration-phase-2.json](../../../../contracts/examples/plate-configuration-phase-2.json).
   The new name says what it is. To overrule: delete it, move its three instances into the
   tests, and point [sliced-file.md](../../../../contracts/sliced-file.md) at the phase 2
   example alone.
7. **The contract's heading "To be built" becomes "The form built in phase 2", with an
   anchor kept.** `wizard/README-details.md` links `plate-configuration.md#to-be-built`,
   and the wizard's documents are another batch's. An `<a id="to-be-built">` before the new
   heading keeps that link working. The contract was not restructured further: the
   sections of the form before phase 2 stay where they are, marked. To overrule: move the
   phase 2 sections into the body, drop the old ones, and mend the links that name them.
8. **The examples' done reports were corrected rather than admitted.** The README admitted
   the mismatch for two of the three files. Correcting all three makes the examples what is
   sent, and the front server's and the wizard's fast suites pass on them. The wizard's
   browser suites and the joined suite were not rerun (see Not done). To overrule: put the
   three fields back and list `slices-list.json` in the README's admission.
9. **The words of every sentence of the slice service, changed in this batch; the owner
   may overrule any of them.** The plan listed the change as known future work. Its
   standing requirement "Words" forbids the old words, and phase 2 is the first time a user
   reads them. The rule I followed: the slice service is "the slicer" and the machine is
   "the server". No sentence names a person to ask. Where nothing on the plate can help,
   the remedy says what the user can still do and then that "the server needs fixing", the
   words the upload's remedies already used. To overrule: change `errors.CODES` and the
   constants named below, with `tests/test_errors.py`.

   | Code (constant) | Old sentence | New sentence |
   |---|---|---|
   | remedy of `slice.orca_killed`, `slice.no_output`, `slice.unreadable_output`, `slice.no_gcode`, `slice.unexpected` (`errors.SERVER_REMEDY`) | Slice again; if it fails again, ask a mentor to check the print server. | Slice again; if it fails again, the server needs fixing. |
   | remedy of `slice.unknown_printer` | Choose a printer from the list, or ask a mentor to add this one. | Choose a printer from the list, and slice again. |
   | remedy of `slice.profile_unreadable` | Ask a mentor to check the print server's profiles; \`make upgrade-orca\` with the pinned version writes them again. | Slice again later; if it fails again, the server needs fixing. |
   | message of `slice.profile_unreadable` (`service.PROFILE_UNREADABLE_MESSAGE`) | The print server's settings for this printer could not be read. | The slicer could not read its settings for this printer. |
   | remedy of `slice.scratch_unwritable` | Ask a mentor to check the print server's free disk space and its work folder, then slice again. | Slice again in a few minutes; if it fails again, the server needs more free disk space. |
   | message of `slice.scratch_unwritable` (`slicer.SCRATCH_UNWRITABLE_MESSAGE`) | The print server could not write the slicer's working files. | The slicer could not write its working files. |
   | remedy of `slice.orca_missing` | Ask a mentor to check the print server; slicing is not set up on it. | Nothing on the plate can fix this: the server needs fixing before anything can be sliced. (`errors.SERVER_BROKEN_REMEDY`) |
   | remedy of `slice.orca_unstartable` | Ask a mentor to check the print server; the slicer will not start on it. | The same as `slice.orca_missing` |
   | remedy of `slice.orca_crashed` | Try another orientation or other print settings; if it crashes again, ask a mentor to check the part. | Try another orientation or other print settings; if it crashes again, check the part in CAD. |
   | message of `slice.orca_killed` (`slicer.KILLED_MESSAGE`) | Something on the print server stopped the slicer before it finished. | Something on the server stopped the slicer before it finished. |
   | message of `slice.out_of_memory` at the ceiling (`slicer.MEMORY_CEILING_MESSAGE`) | This plate is too large to slice: the slicer needed more than the 2,000 MB of memory the print server allows. | This plate is too large to slice: the slicer needed more than the 2,000 MB of memory it may use. |
   | remedy of `slice.output_unwritable` | Ask a mentor to check that the print server can write to its output folder, then slice again. | Slice again in a few minutes; if it fails again, the server needs fixing. |
   | message of `slice.output_unwritable` (`service.OUTPUT_UNWRITABLE_MESSAGE`) | The print server could not save the sliced file. | The slicer could not save the sliced file. |
   | remedy of `slice.bad_request` | Ask a mentor to check the program that sent this request; the print server does not offer it. | Try again; if it happens again, the server needs fixing. |
   | message of `slice.bad_request` (`web.NOT_OFFERED_MESSAGE`) | The print server does not offer GET /nothing. | The slicer does not offer GET /nothing. |
   | message of `slice.unknown_job` (`web.UNKNOWN_JOB_MESSAGE`) | The print server does not know this slice; it may have expired. | The slicer does not know this slice; it may have expired. |
   | message of `slice.file_gone` (`web.FILE_GONE_MESSAGE`) | The sliced file is no longer on the print server. | The slicer no longer has the sliced file. |

   No example under `contracts/examples/` quoted any of these sentences, so no example
   changed. Code comments that said "student" or "the team's real parts" now say "user" and
   "the Popcorn Penguins' real parts". "The mechanical mentor's target" stays: it names a
   real person's role at FRC Team 6238, and no user reads it.
10. **The summary's `print_time_s` is excepted from the rule of whole seconds** in
    [the contract between the wizard and the front server](../../../../contracts/wizard-front-server.md).
    The slice service writes it as a decimal, and the front server passes it on unchanged.
    The contract now says what is built, and the README needs no admission. To overrule:
    make the slice service round `print_time_s` to a whole number, with its test and the
    examples.
11. **Every answer of 400 or more that wrote no line gets one, `slice_http_refused`, written
    in one place.** The review of the pull request found that dropping the access lines left
    no trace of a `slice.bad_request` 404 or 405 for a route not offered, or of a
    `slice.unknown_job` for a slice job that does not exist. The reviewer offered two fixes:
    log those answers, or keep the drop and record the lost trace. I chose to log them, and
    not only those two: the same was true of a sliced file not ready, cancelled, failed or
    gone, and of `GET /log` with a bad `after`. The HTTP interface's `after_request` writes
    the line for any such answer when no line about the request was written; the routes
    write through a log that notes each line, so no answer gets two. The line has the
    fields of the other `slice_http_refused` lines (`method`, `path`, `job`, `user_key`,
    `http_status`, `error_code`, `error_detail`). Cost: a client that polls a missing file
    writes one line per poll; no client of phase 2 does. To overrule: write the line only
    in `not_offered` and `unknown`, or drop the `after_request` and record the lost traces.
12. **A changed setting is one whose value differs from what the profile slices with, as a
    number when both are numbers.** The review's minor finding 7: the plain string
    comparison named "0.240" against "0.24", and a setting the profile file leaves to Orca's
    default (`brim_type`), as changed. The table of settings' `process_values` already holds
    what each process profile slices with, Orca's default included, so the comparison reads
    it first and the profile file after. To overrule: go back to the plain comparison in
    `plate_configuration._name_the_changed_settings`.

## Targets missed

- **Finding 4, the 50 MB limit (52,428,800 bytes in the slice service, 50,000,000 in the
  front server)**: left to the front server's fixer, as the batch was told. This batch did
  not change either constant.
- **The wizard's documents still quote the old sentences.** They are another batch's.
  `wizard/README.md` lines 352, 1115 and 1963 and `wizard/README-details.md` lines 513, 1986
  and 3166 say that the slice service still says "the print server". Line 1115 quotes the
  old out-of-memory sentence. `wizard/tests/python/test_make_sliced_files.py` uses the old
  `slice.file_gone` sentence in a fixture of its own; it does not read the slice service, so
  it still passes. The wizard's guide (line 1963) asks for sentences that say "your CAD
  program". The slice service's sentences say "in CAD", as before this batch.
- **Tests written after the code.** `tests/test_cli.py` `TestTheWebServersOwnMessages` (four
  unit tests of the handler) and the changed row of `tests/test_slicer.py`'s table of
  Orca's codes were written after the code, to keep branch coverage at 100%. The end-to-end
  test of the output, and every test of the refused settings and of the words, was written
  first and seen to fail.
- **Only one of Orca's validation failures was measured** (the first layer higher than the
  nozzle is wide). Every -51 gets the same treatment, but which other settings Orca refuses
  this way, and whether each is a settings problem, is not known.
- **A remedy offers a retry on a report whose `retryable` is false**: `slice.bad_request`
  ("Try again; ..."), `slice.output_unwritable` and `slice.profile_unreadable` ("Slice
  again ..."). The error report contract's rule is that a remedy never proposes an action
  that cannot help; the remedies of decision 9 await the owner's word.
- **A -51 report carries the stage `checking`**, though Orca refused the plate while
  slicing (decision 4).

## Not done

- **The wizard's browser suites and the joined suite (`together/`) were not rerun** after
  `slice-done.json` and `slice-events.txt` changed. Both read those files, and the wizard's
  code reads `stage`, `stage_label` and `fraction` only when they are present. The fast
  suites of both pass. The reason: each browser suite runs Chromium for a long time, on a
  machine shared by four builders.
- **The plate configuration contract was not fully restructured** (the reviewer's "better"
  option: the phase 2 sections moved into the body, the old ones dropped). See decision 7.

## For the owner to look at

- The output of a slice service process, now JSON lines only:
  `uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice --port 0`
  and send it any request: no access line appears, and `GET /nothing` leaves one JSON line,
  `slice_http_refused`.
- The refused setting in the wizard: in advanced mode, set First layer height to 9 mm and
  slice. The failure should say "The slicer cannot use these print settings together on this
  printer. This plate changes First layer height from the profile.", with Back to Settings.
- The sentences of decision 9, in the table above. Each can be changed alone.
