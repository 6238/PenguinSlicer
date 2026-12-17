# Review of stage 1, "before other Onshape groups"

The check before integration that the quality bar asks for, of the merged result at
`f8d8ead5` (the change `git diff main...HEAD`), by a reviewer who wrote none of it. Every
finding below was verified by reading the code and by running it; the scripts used are in
the scratch folder beside this file (`front_hostile.py`, `front_hostile_2.py`,
`slice_hostile.py`, `overlap.test.mjs`, `mutate.sh`) with their outputs (`*.out`, `run-*.log`).
The runs were made on Thu 2026-12-17 between 04:18 and 04:57 PT. The machine was busy with
other sessions for most of that time (load average 12 to 14 on 8 CPUs), which the durations
below reflect.

Terms used here: **the conversion** is format 1 turned into differences at the first
`shape=new` read; **a page of now** is this stage's wizard and **a front server of before** is
main's; **the overlap** is the time during a deploy when both front servers answer.

## Findings

No finding leaks a secret or breaks a deploy. One is must-fix unless a look at production
rules it out; the rest are should-fix.

### 1. Must-fix unless production's `config/` rules it out: the conversion can write differences that break format 2's own rules, and the Onshape group's configuration then reads as unusable for ever

`front/src/penguin_front/configuration.py:232-248` (`current_in`) writes what
`configuration_formats.differences_of` returns with `if_absent` and answers it at once, without
holding it to `parse_differences`. Every later read does hold the stored bytes to the rules
(`_stored`, line 185), so a conversion whose result breaks a rule is shown merged on the first
read and, from the second read on, the Onshape group gets the built-in default alone with
`unusable` set, while a page of before still reads the document as the group's own. The write
is never repeated, so the state stays until someone deletes `config-2/<group>.json` by hand.

Format 1 documents that are valid by format 1's rules and convert to invalid differences
(each run through the real routes, `front_hostile.py`, `test_conversion_of_hostile_format_1`):

| Format 1 document | First `shape=new` read | Second read | Rule the stored differences break |
|---|---|---|---|
| A filament "A" whose profiles name two catalog filaments, beside a filament named "A 2" (`_split`, `configuration_formats.py:620-638`, names the second half "A 2" without looking) | 200, filaments A, A 2, A 2 and the default's | `unusable`: "two filaments are named "A 2" (rule 4)", the default's three filaments only | 4 |
| A profile whose `filament` is `""`, or begins `" @"` | 200 with the filament | `unusable`: "catalog_filament is not 1 to 80 characters of text (rule 11)" | 11 |
| A profile whose `filament` holds more than 80 characters before `" @"` | 200 with the filament | the same | 11 |

Format 1 only asks that `filament` be text, so these pass `configuration.parse`. Also
possible by the same path, not tried to the end: differences over 256 kB, since each converted
profile gains the carried values and the result is not measured before it is written.

Why it matters: the plan calls the conversion the riskiest data change, written once. After
this stage no document of format 1 can be written any more, so the only documents exposed are
those in production's `config/` at the deploy. The plan already has the orchestrator list that
folder before the hand-off: if it holds a document, read it for these shapes before deploying.
If it holds none, nothing in production meets this and the fix can follow in stage 2's branch.

What would fix it: hold the conversion's result to `parse_differences` (and the size limit)
before the write; on a broken rule write nothing and answer as for an invalid format 1
document (`unusable`, with the line), or make `_split` pick a free name and treat a
`catalog_filament` that breaks rule 11 as the spec's "a filament the catalog lacks". A fast test
over generated format 1 documents asserting `parse_differences(result) == (result, None)`
would hold it; today only `test_a_top_level_note_and_the_colours_are_dropped_and_the_result_is_valid`
checks validity, for one document.

### 2. Should-fix: a save can leave the merged configuration with no filament, or a filament with no profile, and the page then refuses the read for the whole Onshape group

`front/src/penguin_front/configuration.py:529-542` (`within_limits`) holds only the upper
limits on the merged configuration. Rule 4 of the contract also names "no filament, a filament
with no profile", and the built-in default has no `dropped` entries to bring back
(`configuration_merge.py:78-84`, `127-132`). Tried (`front_hostile.py`, `front_hostile_2.py`):

- `PUT` with `filaments.removed` naming the default's three filaments: `200`; the next
  `shape=new` read answers `filaments: []`, `unusable: null`.
- `PUT` removing every profile of PLA: `200`; the next read answers PLA with 0 profiles.

A page of now refuses such an answer (`wizard/src/configuration.js:234`,
`configurationNewProblem`: "configuration.filaments is not a list of at least one filament"),
shows the service's words and holds no configuration, for every user of the group, until
someone sends another `PUT` by hand. No screen of stage 1 can send this; any signed-in user of
the group can, by hand, and stage 3's Put back from a file will carry a hostile file here
(`file_preview` uses the same `within_limits`). Fix: refuse, by rule 4 with the path, a save or
preview whose merged configuration holds no filament or a filament with no profile; a test of
each in `front/tests/test_configuration_rules.py`.

### 3. Should-fix: the save's conditional write has no test (mutations 4b and 4e passed)

`front/src/penguin_front/configuration.py:384-386`. With `if_marker` removed, and separately
with `if_absent` removed, every test of `front/tests/test_configuration*.py`,
`test_restarts.py`, `test_buckets.py` and the history's passed (467 and 88 tests). The check
above it (`based_on != stored.revision`, line 372) catches a stale `based_on` only when the
other save finished before this one read; two saves that cross, or two front servers in the
overlap, are held by the conditional write alone, and by the `except ConditionFailed` branch
(lines 387-393), which no test enters. The plan's table "Conditional writes when another user
saved first" and its stage 3 boundary row name `test_configuration_save.py` as holding "a lost
race": it has no such row. The code is right today; nothing would notice it going wrong. Fix:
a test that puts another save between `_stored_for_write` and the `put` (the bucket's `put`
wrapped to write a winner first), asserting `409`, the winner's bytes kept, and the repeat
branch answered when the winner is this save.

### 4. Should-fix: in the overlap, a page of now meets a front server of before with two failures a user sees

The read of the configuration is guarded by the version header; the two requests that follow
it are not.

- **`POST /api/catalog/entries` answered by a front server of before (`404
  front.no_such_request`).** `wizard/src/opening.js:169-170` shows the report as a
  notification and returns without a retry. Tried with the page's own fakes
  (`overlap.test.mjs`): the page opens with one error notification, holds no configuration,
  and asks nothing again in three minutes of the fake clock; only a move between steps or a
  reload reads again. The fake front server already models this (`before` mode answers the
  catalog's routes `404`), but no test of `wizard/tests/config-read.test.js` puts the two
  answers in that order.
- **The submit through a front server of before.** A page of now adds `config_filament_id`
  and `config_profile_id` (`wizard/src/plate-configuration.js:89`); main's
  `front/src/penguin_front/slices.py` passes the body unchanged; the slice service of now,
  deployed first, refuses them (`slice_hostile.py`: `400 slice.bad_plate_configuration`, "it
  has fields this plate configuration format does not have: config_filament_id,
  config_profile_id"), which the user reads as "Something went wrong inside PenguinSlicer."

Both last only as long as both front servers answer, and a second try succeeds, which is why
this is not must-fix. Fix: retry the entries read quietly when its `404` comes from a front
server older than the page (as the configuration's read does), and either let the slice
service accept and ignore the two ids or have the page leave them out until it has heard no
older front server; a page test and a slice test for each.

### 5. Should-fix: nobody refuses a plain string for a per-flow filament setting in a profile

The contract (`contracts/configuration.md`, the row `filament_overrides`, and rule 10) says a
plain string for a `per_variant` setting is refused, and the profiles design's details ask for
a front server test of it. `front/src/penguin_front/configuration_formats.py:16-19` leaves it
to the slice service's check; `slice/src/penguin_slice/profile_check.py:247-261`
(`_filament_problem`) accepts it. Tried (`slice_hostile.py`): `POST /profiles/check` with a
profile's `filament_overrides` `{"nozzle_temperature": "240"}` answers no problem. No user is
harmed (the value is then used for every nozzle); a rule of the contract is unheld and
untested. Fix: refuse it in `_filament_problem` when `per_flow` is true and the entry is
`per_variant`, with a test in `slice/tests/test_profile_check.py` and the front server's test
the spec names.

### 6. Should-fix: the conversion's rule for a set two words name has no test (mutation 1c passed)

`front/src/penguin_front/configuration_formats.py:566-568`: a `process` that the row names
under two words (Thin as Medium, as on the H2S and P2S 0.2 mm rows of the real table of
layers) must become Medium. With `words[0]` changed to `words[-1]` (Thin) every test of
`front/tests/test_configuration_formats.py` passed. Fix: one row in that file with
`thin == medium`.

### 7. Should-fix: two tests of `test_serve_stop.py` failed on the busy machine and passed on a quieter one

`slice/tests/test_serve_stop.py::test_a_second_stop_while_waiting_for_the_lines_to_be_gathered_flushes_once_more`
and `::test_never_gathered_it_exits_at_the_bound_and_says_so` met the suite's hang guard of
20 s (`conftest.Hung`, the main thread in `wait_until_gathered` at `events.get()`,
`slice/src/penguin_slice/__main__.py:254`) in the whole-suite run (seed 806038086, load
average about 12 on 8 CPUs). The first failed again in one run of the file alone with that
seed; the file then passed in six further runs (two with that seed), and the whole suite
passed with the same seed once the load had fallen to about 2 (`2904 passed in 42.97s`). So
the order is not the cause and the load is part of it. Neither the file nor `__main__.py` is
changed by this stage, and main was not run for comparison, so the stage is not shown to have
caused it. What was not found: whether the second stop (a process signal sent from the test's
thread while the main thread blocks on a queue) is delivered late under load or lost. By the
quality bar a test that fails once is fixed at its cause, and a hang guard is generous enough
that only a hang meets it; it is not a reason to hold the stage.

### 8. Should-fix: a passing run of `make -C slice test` prints about 120 lines

The target runs pytest without `-q`, one line or two a test file; the stage took the test
files from 58 to 77, which takes a passing run past the hundred lines the quality bar allows
(pytest's own 117 lines in the passing rerun, and make's three). Fix: `-q` with the seed
printed by the Makefile, as `delivery/Makefile` and `front/Makefile` do.

### 9. Should-fix: a save sent before the first `shape=new` read skips the conversion for good

`front/src/penguin_front/configuration.py:472-479` (`_stored_for_write`) reads a usable
format 1 document as nothing stored. Tried (`front_hostile_2.py`): with a format 1 document
under `config/` and no differences yet, `PUT` with `based_on: null` answers `200`, writes
`config-2/`, and the format 1 document's filaments are never converted. A page always reads
first, so only a request made by hand meets it; the format 1 document is kept. Fix: convert
(or answer `409`) in `_stored_for_write` when a usable format 1 document is found.

## What was checked and found sound

- **Rollback.** Nothing in the change writes `config/<group>.json`: the only `put` calls of
  `configuration.py` name `config-2/` (lines 239, 384), and the history writes under
  `config-history/`. `front/tests/test_configuration_storage.py` holds it
  (`test_after_every_kind_of_save_todays_document_is_unchanged_and_nothing_else_is_under_config`
  compares bytes and modification time after the conversion, a save, a repeat, a Put back and
  a save from a file).
- **A page of before against this front server.** `GET /api/configuration` without
  `shape=new` byte for byte (`test_configuration_storage.py`), the table's format 1 the kept
  copy byte for byte (`slice/tests/test_settings_table_formats.py`), a G-Flex plate of before
  on its own filament profile and the previous front server's requests
  (`slice/tests/test_previous_release.py`), a submit without the configuration's ids
  (`front/tests/test_slices.py`). Checked besides: every filament profile and set of Orca
  print settings the kept format 1 table offers (137 and 16) still fits the printer it listed
  in the new catalog; none is lost.
- **Restarts.** The conversion writes `if_absent` and a read after a restart converts no more
  (`test_a_read_after_a_restart_reads_the_written_differences_and_converts_no_more`, which
  mutation 8 broke); nothing is written while the slice service cannot be reached, and a slice
  service of before reads as unreachable (`test_configuration_formats.py`); a saved
  configuration is read after a restart (`test_restarts.py`); a history entry missing after
  its save is written by the repeat (`test_configuration_save.py`, mutation 4c).
- **The deploy order.** `deploy/` is not in the diff at all; `deploy/tests/test_settings.py`
  holds the slice service first.
- **The images.** Both install their project from `src/`, where every new data file lives
  (`layers-table.json`, `offered.json`, `default_profile_values.json`, `table-format-1.json`,
  `default_configuration_2.json`); no catalog file is over 256 kB (394 files, 7.0 MB).
- **Secrets and identifying values.** The added lines outside the catalog hold no token, key,
  mail address or real address: the IPv4 addresses are loopback, the documentation range
  (192.0.2.x) and, in the mockup and two review documents, made-up private ones
  (192.168.1.20, .40, .52); the two serial-like values and access codes in
  `docs/mockups/before-other-groups/js/core.js` are made up for the mockup. One line added
  under `docs/orchestration/before-other-teams/` names the owner's GitHub repository
  `chondl/statbotics`, as main's documents already do. No new test reaches beyond loopback
  (the front server's guards fail a test that does). The catalog was sampled for addresses,
  paths and mail addresses: only Orca's version numbers matched.
- **The log and Sentry.** The new events are routed (`configuration_history_failed` an error,
  `kept_route_request`, `profiles_check`, `filament_values` nothing). The save's line leaves a
  file's name out; a refused save's detail and the slice service's lines cut what a caller
  sent (longest line 512 characters under the hostile inputs).
- **The quality bar, otherwise.** No new test sleeps or uses a fixed port. The two new
  durations (`slice/tests/test_catalog_memory.py`) are recorded as properties and never
  asserted; its `timeout=120` and `test_print_config_flows.py`'s `timeout=60` on a child
  process are hang guards, though neither says so where it is set. The tests the units
  changed were compared with main's: the rewordings follow the contract ("Onshape" allowed
  only in "Onshape group"; "the PenguinSlicer team" now a refused phrase), the format 1 write
  tests went with the format 1 write, and `test_independence.py` now allows Flask in the two
  route modules; none is a weakened assertion.
- **What a user sees.** `check_user_words.py` passes with its self-test. The reworded
  sentences are the specs' ("Tell PenguinSlicer developers what you were doing when it
  happened.", "You are not in that Onshape group.", "your Onshape group", "The parts now use
  …"). Five sentences of the slice service's check ("… needs a value of its own here.", "…
  takes one value for every nozzle, not one for each kind of nozzle.", "… must be given for
  the standard nozzle, the High Flow nozzle or both.", "A profile cannot change …, which
  follows the nozzle.", "PenguinSlicer no longer has the filament ….") are the builder's (1C's
  record, item 8): the specs give none, and no page reaches them in stage 1. Two visible
  changes that follow the specs and are worth knowing before the hand-off: the Filament
  menu's colour swatch is hidden (format 2 holds no colour), and the menu is sorted by name,
  so G-Flex PETG is listed first while a new plate still starts on PETG · Structural
  (`wizard/tests/configuration.test.js:272`, `opening.test.js:121`, mutation W4).
- **The built-in default slices as on main.** The front server's
  `test_todays_default_converts_to_no_differences` and the slice service's real-Orca
  `test_converted_default_profiles_slice_as_before.py` hold it. The comparison is not
  vacuous: it runs over the six profiles of the format 1 default file, asserts the row's set
  is the one format 1 named, and compares the whole G-code, whose closing block lists every
  setting's value, after removing only the lines that name a profile or a date. Two limits:
  the test builds the converted plate itself (the catalog filament's first fitting profile by
  name) and not through the page's rule (a profile with a form of its own for the flow
  first); for the built-in default each catalog filament has exactly one profile that fits
  the H2S 0.6 mm High Flow nozzle, so both pick the same one (checked against the catalog).
  And the line `; filament_ids` is among those removed, so a wrong `filament_id` for G-Flex
  would pass this test; `slice/tests/test_filament_overrides_slice.py` holds the summary's
  `PMPE20` with a fake Orca.

## The runs, each once

The slice service's environment by `make -C slice sync` with `slice/tools` linked to the main
checkout's; the others by their Makefiles (`uv sync` only for the wizard and the joined suite:
the pinned Chromium was already in `~/.cache/ms-playwright`, and the connector's wheels were
linked from the main checkout, so nothing was fetched from a package index for them).

| Run | Order | Last line | Lines printed |
|---|---|---|---|
| `make -C slice test` | random, seed 806038086 | `2 failed, 2902 passed in 226.73s (0:03:46)` (finding 7). Again with the same seed on a quieter machine: `2904 passed in 42.97s` | 212 failing; about 120 passing (finding 8) |
| `make -C delivery test` | random, seed 3757898217 | `3431 passed, 153 deselected, 3333 subtests passed in 75.13s (0:01:15)` | 54 |
| `make -C front test` | random, seed 1783341511 | `4397 passed in 66.04s (0:01:06)` | 68 |
| `make -C wizard test` (`NODE_TEST_FLAGS=--test-concurrency=2`) | random, seeds 1905606486 (Node) and 1783548237 (the tools) | `tests 1791, suites 0, pass 1791, fail 0, cancelled 0, skipped 0, todo 0`; `387 passed in 20.36s` | 38 |
| `make -C onshape test` | Node's own | `contracts/examples/settings-at-bounds.json: in step with the table of settings` (its last check; every one `ok`) | 9 |
| `make -C deploy test` | random, seed 3976609125 | `483 passed in 4.86s` | 11 |
| `check_user_words.py`, `check_to_be_built.py`, `check_no_old_name.py`, `make_nesting_plates.py --check` | | `ok` each | 1 each |
| `make_settings_bounds.py --check` | | `contracts/examples/settings-at-bounds.json: in step with the table of settings` | 1 |
| `check_user_words.py --self-test`, `check_to_be_built.py --self-test` | | `ok` each | 1 each |
| `make -C slice test-orca-locked TESTS="tests_orca/test_converted_default_profiles_slice_as_before.py tests_orca/test_filament_changes.py"` (the real Orca, under the lock) | fixed | `25 passed in 10.56s` | 8 |
| `flock /var/tmp/penguin-locks/browser.lock make -C wizard test-browser` | random, seed 453934997 | `415 passed in 1139.94s (0:18:59)` (the build units measured 227 s and 605 s; the machine was busy) | 43 |
| `flock /var/tmp/penguin-locks/browser.lock make -C together test` | random, seed 1513901068 | `15 passed in 50.89s`; it named one test over its target of 10 s, `test_a_user_pairs_slices_sends_and_follows_the_print_to_the_last_print_note` at 10.5 s, on the busy machine (1J measured the slowest at 4.81 s), a finding to confirm on a quiet machine by the suite's own rule | 48 |

The real-Orca suite as a whole and `make -C together test-orca` were not run here, as the
brief asked; 1J's record has them (`188 passed`, `4 passed`).

## The mutations

Each was one changed line (or one small block) in the worktree, the named tests run, and the
file restored with `git checkout` (`mutate.sh`). Forty-one in all: thirty-five caught, two
equivalent, four not caught (findings 3 and 6, and W2).

| # | The line broken | Tests run | Result |
|---|---|---|---|
| 1 | The conversion's order of words prefers Thin (`_WORD_ORDER`, `configuration_formats.py:487`) | `front/tests/test_configuration_formats.py` | Caught: `test_a_set_the_row_does_not_hold_takes_the_nearest_word_and_its_differing_values` |
| 1b | A tie in layer height goes to the later word | the same | Caught, the same test |
| 1c | A set two words name becomes Thin, not Medium (`words[-1]`) | the same | **Not caught** (39 passed): finding 6 |
| 2 | The values a converted set carries are dropped (`return word, {}`) | the same | Caught, the same test at its second assertion |
| 2b | Settings that follow the nozzle are carried too | the same | Caught |
| 3a | The merge: a name mapped to null no longer removes the default's change | `front/tests/test_configuration_merge.py` | Caught: the contract's differences merged to the contract's answer |
| 3b | The merge: `removed` ids kept | the same | Caught, the same test |
| 3c | The merge: a changed profile's `layers` not applied | the same | Caught, the same test |
| 3d | The merge: a per-flow value replaces the other flow's | the same | Caught: `test_a_name_mapped_to_null_removes_the_defaults_change_and_a_flow_merges_flow_by_flow` |
| 4a | The save's comparison of `based_on` with the stored revision removed | `front/tests/test_configuration_save.py` | Not caught, equivalent: the conditional write below it still answers `409` |
| 4b | The save's `if_marker` removed (the write no longer conditional) | every `test_configuration*.py`, `test_restarts.py`, `test_buckets.py`, `test_profile_to_default.py`, `test_slices_configuration_ids.py` | **Not caught** (467 passed): finding 3 |
| 4e | The first save's `if_absent` removed | `test_configuration_save.py`, `_storage.py`, `_formats.py` | **Not caught** (88 passed): finding 3 |
| 4c | A repeat no longer recognised by the stored document's save id | `test_configuration_save.py` | Caught: `test_a_repeat_of_the_stored_save_answers_its_revision_and_writes_its_entry_if_missing` |
| 4d | A repeat after another user's save no longer recognised by its entry | the same | Caught: `test_a_repeat_after_another_users_save_is_answered_repeated` |
| 5 | The history keeps 101 entries | `front/tests/test_configuration_history.py` | Caught: `test_the_101st_entry_deletes_the_oldest_head_and_its_files` |
| 6 | `process_names` of a page's request passed on | `front/tests/test_catalog_routes.py` | Caught: `test_process_names_sent_by_a_page_is_removed_before_the_slice_service_is_asked` |
| 7 | A file breaking a rule answered as a save's refusal, not the file's | `front/tests/test_configuration_file.py` | Caught: `test_a_file_breaking_rule_11_is_refused_as_the_contract_shows` |
| 8 | The conversion written without `if_absent` | `test_configuration_formats.py`, `_storage.py` | Caught: `test_a_read_after_a_restart_reads_the_written_differences_and_converts_no_more` |
| 16 | The limit of 20 filaments not held | `test_configuration_rules.py`, `_save.py` | Caught: `test_a_save_adding_a_twenty_first_filament_is_refused_by_rule_4` |
| 17 | The page's `saved` left in the differences the rules read | the same | Not caught, equivalent in what is stored: the front server's `saved` is still written over it |
| 18 | The slice service's check not asked at a save | `test_configuration_save.py`, `_file.py` | Caught: `test_a_change_of_a_setting_is_checked_with_no_printer` |
| 19 | An entry's file takes a later save's differences | `test_configuration_history.py` | Caught: `test_a_saves_file_holds_its_differences_as_saved` |
| 9 | A profile may hold a setting that follows the nozzle (`profile_check.py:332`) | `slice/tests/test_profile_check.py` and the filament tests | Caught: `test_a_setting_that_follows_the_nozzle_is_refused_in_a_profile` |
| 10 | No greatest value for a filament setting | the same | Caught: `test_a_value_past_the_tables_bound_names_the_setting_by_its_full_label` |
| 10b | The greatest value itself refused | the same | Caught: `test_the_built_in_defaults_changes_pass` |
| 11 | An exclusive least value accepted | the same | Caught: `test_at_an_exclusive_bound` |
| 12 | A name the page does not offer accepted with any text | the same | Caught: `test_a_name_the_built_in_default_holds_only_with_its_value` |
| 13 | A filament need not fit the nozzle's flow (`print_config.py`) | `test_print_config_flows.py`, `test_print_config.py`, `test_service.py` | Caught: `test_a_filament_or_process_not_fitting_is_refused_naming_which_and_the_flow` |
| 14 | The own G-Flex filament profile offered for adding | `test_catalog_routes.py`, `test_offered_list.py` | Caught: `test_every_offered_catalog_filament_sorted_in_the_examples_shape` |
| 15 | A per-flow value written once, not for every variant (`filament_build.py`) | `test_filament_build.py`, `test_filament_overrides_slice.py` | Caught: `test_the_written_file_is_the_profile_with_the_changes_over_it` |
| L1 | The table of layers: a word with no set takes another set, not Medium's (`flatten_orca_profiles.py`) | `test_layers_table_rule.py`, `test_layers_table.py` | Caught: `test_two_candidates_leave_a_word_as_medium` |
| L2 | The table of layers: the thinnest set, not the next thinner | the same | Caught: `test_more_than_three_take_the_default_as_medium_and_the_next_thinner_and_thicker_of_any_family` |
| L3 | The entries answer gives every printer the first row | `test_catalog_routes.py` | Caught: `test_the_rows_of_the_table_of_layers_their_sets_and_their_values` |
| O1 | One override of Structural changed in the format 2 built-in default (`top_shell_layers` 5 to 4) | the real Orca, `tests_orca/test_converted_default_profiles_slice_as_before.py` under the lock | Caught: "1492 lines differ, the first: ('; top_shell_layers = 5', '; top_shell_layers = 4')" |
| W1 | The page slices every profile with the row's Medium (`configuration.js:154`) | the page's Node tests | Caught (`configuration.test.js`) |
| W2 | The page: a row lacking a word falls back to Medium instead of no Orca print settings | the whole Node suite | **Not caught** (1,791 passed). Every row of the real table holds three sets (L1 and `test_layers_table.py` hold that), so the branch is unreached today; a row in `configuration.test.js` would hold it |
| W2b | A profile with no Orca print settings is submitted all the same | the whole Node suite | Caught |
| W3 | An answer older than one the page has heard is taken | the whole Node suite | Caught, two tests of `config-read.test.js` |
| W4 | A new plate starts on PETG · Draft | the whole Node suite | Caught, six tests |
| W5 | The configuration's ids left in the fingerprint | the whole Node suite | Caught |
| W6 | A format 1 answer from an older front server shown as a failure | the whole Node suite | Caught, two tests |

## The hostile inputs

Through the components' own test fixtures (the front server's application with its stand-in
slice service; the slice service's application with its fake Orca), from scripts in the
scratch folder; nothing was written into the worktree. Every line of what each returned is in
`front_hostile.out` and `slice_hostile.out`. No input produced an answer of 500, a traceback,
a read outside the Onshape group's own folder, or a file written under a caller's name.

**The front server, `PUT /api/configuration`.**

| Input | Returned |
|---|---|
| A body that is a list; nested 200,000 deep; nested 50,000 deep inside `differences`; `NaN`; `1e999` | `400 front.bad_request` each ("nested too deeply", "NaN is not JSON", "too large for the server to read") |
| Differences of 300 kB | `422 front.configuration_invalid`, rule 1, "larger than 256 kB" |
| An unknown key; `save` holding `../`, upper case, or a list; `based_on` a number; `put_back` holding `../`; `put_back` with `from_file` | `400 front.bad_request` each, before any read |
| `format` 1, 3, `"2"`, `2.0`, `true`, `null`, a list, an object; a format 1 body as a page of before would send | `422`, rule 2 |
| An added filament with: an id of the default's form, holding `/`, of 17 characters, upper case; a name of 41 characters or empty; `catalog_filament` holding `" @"` or 81 characters; an unknown field; no profile, 21 profiles; `layers` another word or missing; an override null, a number, or named with 101 characters; a per-flow value for a flow that is neither word, or a list | `422` each with the rule (7, 4, 11, 11, 4, 9, 6, 10) and the path |
| Two added filaments of one id; of one name; 11 printer types for download; a flow that is neither word | `422`, rules 7, 4, 8, 8 |
| A filament's name holding a NUL, a direction mark and a line break; a name `../../etc/passwd`; a `catalog_filament` `../../index` | Accepted by the rules (a name is 1 to 40 characters of any kind; none is used as a path). The slice service lists an unknown catalog filament as lost |
| Duplicate keys in the body | The last of each is read; `200` |
| `filaments.removed` naming every filament of the built-in default; every profile of one filament removed | `200`, and the merged configuration holds no filament, or a filament with none: **finding 2** |
| `based_on: null` before any `shape=new` read, with a format 1 document stored | `200`, the format 1 document never converted: **finding 9** |

**The front server, Put back from a file (`from_file` and `POST /api/configuration/file-preview`).**

| Input | Returned |
|---|---|
| A file of another Onshape group | Accepted, as the design says (`replaced_from_file`) |
| `from_file.group` holding `../`, a `/`, or 201 characters; `entry` holding `../`; `at` not a time; `by` with a second field; a field more | `400 front.bad_request` each |
| `file_name` with a control character, a direction mark, or 121 characters | `400` each; a `file_name` of `../../etc/passwd` is accepted as a name and used in no path |
| Differences that are a list, of format 1 or 3, with a field format 2 does not name, of 257 kB | `422 front.configuration_file_invalid` with the rule (1, 2, 2, 11, 1) |
| A preview nested 100,000 deep; with a third key; a group holding `../` | `400` each |

**The front server, another Onshape group, the history and the pass-throughs.**

| Input | Returned |
|---|---|
| `X-PenguinSlicer-Group` naming a group the cookie does not list, on the read (both shapes), the save, the history's three routes, the file's preview, the check and the filament values, with that group's files present in the bucket | `403 front.group_not_allowed` each |
| The group header `../config/dev-group`; no group header | `403` |
| Signed out, each new route | `401 front.not_signed_in` |
| A history entry `..%2F..%2Fconfig-2%2F…` or `../../config-2/x` | `404 front.no_such_request`, before any read |
| An entry of 19 or 21 characters, upper case, ending in `%00` or a line break | `400 front.bad_request` |
| An entry of the right form that does not exist; PenguinSlicer's entry ids made up | `404 front.configuration_save_unknown` |
| `POST /api/catalog/entries` of 70 kB; nested 60,000 deep; a list; not UTF-8 | `400 front.bad_request` each, the slice service not asked |
| The same with `process_names`, once and as a duplicate key | `200`; the slice service was sent the body without it |
| `GET /api/settings-table?format=3`, and a `format` of 5,000 characters | `400 slice.bad_request`, passed on |
| `POST /api/profiles/check` with a key more, a printer of 121 characters or a number, a flow that is neither word, an id holding `../`, ids of no profile, overrides that are a list or hold an object, a per-flow value in a plate's filament changes, nested 100,000 deep | `400 front.bad_request` each |

**The conversion of hostile format 1 documents** (each valid by format 1's rules).

| Document | Result |
|---|---|
| A split filament whose second name is taken; a profile's `filament` empty, beginning `" @"`, or over 80 characters before it | Differences written that break rule 4 or 11: **finding 1** |
| Two filaments on the own G-Flex filament profile | Valid differences: the first matched to the default's G-Flex PETG, the second added |
| An override named with 100 characters holding 100 kB; names holding control characters; 20 filaments of 20 profiles | Valid differences (100 kB, 254 bytes, 47 kB), read the same twice |

**The slice service.**

| Input | Returned |
|---|---|
| `POST /catalog/entries`: not UTF-8, nested 200,000 deep, a list, a key of 5,000 characters, a field missing, `printers` a number, a flow that is neither word, a third key in a printer, a name of 121 characters, 101 filaments, 101 or non-text `process_names`, one printer more than the catalog holds | `400 slice.bad_request` each; no log line holds the long key |
| Names holding `../`, `..\`, a NUL, `Generic PETG/../Generic PLA`, as printer, filament and `process_names` | `200`, each listed under `lost`; every lookup is by name in memory, and no path is built from a name |
| Every printer type and nozzle with 100 filaments and 100 `process_names` | `200`, 1.66 MB |
| The H2S 0.2 mm nozzle with High Flow; the own G-Flex alias | The pair under `lost`; the alias answered `offered: false`, and absent from `GET /catalog/offered` (233 filaments) |
| `GET /settings-table` with `format` 3, empty, a NUL, 10,000 characters | `400 slice.bad_request`; `format=2&format=1` answers format 2; `format=1` the kept copy |
| `POST /profiles/check` of 600 kB | `413 slice.bad_request` |
| The same nested 200,000 deep, or 50,000 deep inside `overrides`; not JSON; a key more; `printers` an object; a flow that is neither word; a field more in a profile; `alias` a list; `overrides` a list | `400 slice.bad_request` each |
| A profile holding `layer_height`, or `line_width` | A problem each: "A profile cannot change Layer height (Quality, Layer height), which follows the nozzle." |
| Nozzle temperature at the table's greatest value (350), one past it, `1e3`, `-1`, `nil`, a number, a nested object | None; "must be at most 350, not 351"; "must be a whole number"; "at least 0"; "needs a value of its own here"; "must be given as text" twice |
| A per-flow value on a setting with one value; a flow `turbo`; no flow | A problem each |
| A plain string for a per-flow setting in a profile | No problem: **finding 5** |
| `filament_start_gcode`; `inherits`, `name`, `compatible_printers`, `from`, `filament_settings_id`; `filament_vendor` and `filament_id` with values the built-in default does not hold | A problem each: "The filament setting … cannot be changed here." |
| A name of 300,000 characters; overrides holding a quote and a key, a line break and G-code, a G-code setting | A problem each, the value cut in the sentence; 600 unknown overrides answer 50 problems in 21 kB |
| `GET /filament-values` with nothing, one field, an unknown printer, an alias holding `../`, a NUL or 5,000 characters, a flow that is neither word, a pair the catalog lacks | `400 slice.bad_request` or `404 slice.unknown_filament`; the longest log line 512 characters |
| `POST /slices` with `nozzle_flow` another word, a list, null; `filament_overrides` a list, a per-flow object, a number | `400 slice.bad_plate_configuration` each |
| `filament_overrides` past the ceiling, a G-code setting, a name holding `../`, `inherits` and `name`, a vendor holding a quote and a bracket | `422 slice.bad_filament_overrides` each |
| The H2S 0.2 mm nozzle with High Flow; a filament, process or printer holding `../` | `422 slice.unknown_printer` or `slice.profiles_not_offered` |
| `config_filament_id` and `config_profile_id`, as a front server of before would pass them on | `400 slice.bad_plate_configuration`: **finding 4** |
| A plate of before on the own G-Flex filament profile, no `nozzle_flow` | `202`, sliced |
| What a checked value becomes in the file Orca reads (`nozzle_temperature` 240, the built-in default's vendor and id) | Only those three keys change; the file is `filament.json`, its `name` the catalog's; no key is added. A value reaches the file only as a JSON string that the table's number form or list of choices, or the built-in default's own held values, has accepted, so no typed text can add a key or leave its field |

## Safe to ship?

Safe to ship once one thing is looked at: list `config/` in `penguinslicer-state`, which the
plan already asks for before the hand-off, and do it before the deploy. If an Onshape group
has a format 1 document there, read it for finding 1's shapes (a filament whose profiles name
two catalog filaments beside a filament of that name with " 2"; a profile whose `filament` is
empty, begins `" @"`, or runs past 80 characters before it); with none of them, or with no
document at all, finding 1 cannot be met in production, because after this stage nothing can
write a format 1 document. Then the stage ships as it is: every suite passes (the two slice
failures did not repeat on a quieter machine and are in code the stage did not touch), the
built-in default slices as on main by the real Orca, a redeploy of main finds
`config/<group>.json` untouched, no secret or identifying value is added, the deploy tooling
is unchanged, and every hostile input was refused or contained. What a user could meet after
the deploy is finding 4, a failed read or slice during the seconds both front servers answer,
which a second try clears. Findings 1, 2, 3 and 5 should be fixed in the next branch, before
stage 2 gives the save a screen and well before stage 3's Put back from a file, which makes
findings 2 and 3 reachable by a user and by a hostile file.
