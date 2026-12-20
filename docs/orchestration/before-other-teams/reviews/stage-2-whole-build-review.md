# Review of stage 2, "before other Onshape groups"

The check before integration that [the quality bar](../../../../CLAUDE.md#the-quality-bar)
asks for, of the merged result at `83c8eccf` (the tip of `build/bog-stage-2`, the change
`git diff origin/main...HEAD`, 575 files), by a reviewer who wrote none of it. Its form
follows [the review of stage 1](stage-1-whole-build-review.md).

## Verdict

Ship after the one must-fix: the joined suite's real-Orca walk, which the plan's shipping
list requires on the merged branch, cannot be collected, so that gate has not been met.
Everything else that was run passes (every fast suite, the simulator suite, the joined suite,
the browser suite, the slice service's real-Orca suite), no hostile input got past a check, no
typed or fetched serial number, IP address or access code reached a state bucket record, a log
line or the printed output, and the printer connector as released keeps its token and its
printer against this relay. Thirteen should-fix findings and six notes follow; the two that
the owner meets first after the deploy are F2 (the page says "is offline" of a printer
connector that only needs a restart) and F3 (a step that points at a field the page no longer
draws).

Terms used here: **REVIEW** is the review's worktree,
`/repos/popcornpenguins/penguin-slicer/.worktrees/bog-stage-2-review`; **the three values**
are a printer's serial number, IP address and access code; **the released connector** is the
printer connector's code on `main` (the copy in `delivery/tests/previous_connector/`);
**the overlap** is the time during a deploy when two front servers answer; **a page of
before** is `main`'s wizard and **a front server of before** is `main`'s.

The runs were made on Thu 2026-12-17 between 12:49 and 13:15 PT on a quiet machine (load
average 1 to 4 on 8 CPUs), one at a time. The machine then crashed; the review was finished on
Sat 2026-12-19 from the recorded results, with the worktree checked clean at the same commit.
The scripts and outputs are in the scratch folder
`/tmp/claude-1000/s/286152741832/scratchpad/` (`run_suites.sh`, `mut.sh`,
`connector_hostile.py`, `sampler/review_sampler.py`, and under `runs/` the file `summary.txt`,
each suite's log, `front_hostile.out`, `relay_hostile.out`, `connector_hostile.out`,
`fifty-sampler.out` and each mutation's `mut-<id>.log`). The two trial test files written into
REVIEW were removed after their runs; REVIEW's `git status --short` shows only `slice/tools`,
the link to the main checkout's Orca that was there at the start.

## Findings

| Id | Severity | What is wrong | Evidence | Smallest correct fix |
|---|---|---|---|---|
| F1 | Must-fix before ship | `make -C together test-orca` fails at collection, so none of its four walks runs. [The plan](../../../plans/2026-12-17-before-other-groups-plan.md)'s shipping step 2 names it for the merged branch | Run once under the lock: `ImportError: cannot import name 'pair_in_the_details' from 'joined.wizard_printer'`, `1 error in 0.14s`, exit 2 (`together/tests_orca/test_real_orca_printer.py:12` and `:38`). `together/README.md:247` says so itself | Pair and add the printer in that walk through the Printers section, with the helper `together/tests/test_browser_printer.py` already uses; then run the target once. If the owner prefers to ship without it, that is a waiver of the plan's gate and belongs in the hand-off |
| F2 | Should-fix | The page has no words for the case `connector_needs_restart`. A printer whose printer connector synced without `several_printers` reads "<name> is offline." with the steps to switch the computer on and start the printer connector, on the icon's details and the Send step, while the Printers section shows that printer connector as Online. This is what the owner's own H2S shows from the deploy until the restart | `wizard/src/outage-model.js:83`: `printer.state === 'offline' ? 'connector_offline' : o.case`; no file under `wizard/src/` holds `connector_needs_restart`; the relay's example `contracts/examples/wizard-front/printers-needs-restart.json` has the printer `offline` with that case and its connector `online`. The design's sentence is in [the several printers details](../../../specs/2026-12-15-several-printers-design-details.md) ("The outage case `connector_needs_restart`") and listed there as not built | Read `o.case` for an offline printer when it is `connector_needs_restart`, and give it the design's sentence and one step with the link to [the guide's section](../../../guides/printer-connector.md#after-the-update-getting-your-printer-back); a Node test of the example |
| F3 | Should-fix | With a printers list, the printer details no longer draw the fields to change the access code or the IP address, but the steps of a rejected access code still say "Type it under "Change the access code" below and press Save." and "When it works, a line under the field says …". A user whose printer rejects its access code is sent to a field that is not there | `wizard/src/panel/printer-icon.js:142` (`connectionChange && !listOf(store.get())`, the box hidden with a list); `wizard/src/outage-sentences.js:71`, `:73` and `:138`; `wizard/src/outage-model.js:155` still asks for the field to open | With a printers list, point the step at the printer's screen in the configuration's Printers section (Change beside Access code, as [the pairing guide](../../../guides/how-to-pair-a-printer.md) says), and drop `open: 'access_code'` there |
| F4 | Should-fix | The first write of a printer connector record or printer record (`if_absent`) has no test | Mutation M1 (`service.py:1401`, `if_absent=True` removed): `relay/tests` and `tests` of `delivery/` whole, `2592 passed` | A test that writes a winner between the read and the `put` (an addition repeated through a second relay, a pairing by two users) and asserts the loser answers from the winner's record |
| F5 | Should-fix | A removal's conditional write does not need its state check to pass every test: two removals that cross, or a removal crossing an addition's expiry, are untested | Mutation M2 (`service.py:4043-4044` removed): `2592 passed` | A test of two removals of one printer through two relays, asserting one history line and the first remover kept |
| F6 | Should-fix | No test holds that a sync's snapshot, and so a delivery job, of a printer is taken only from the printer's own printer connector. The code is right (the trial below); nothing would notice it going wrong | Mutation M5b (`service.py:4405-4408`, the connector comparison removed): `2592 passed` | The relay trial's first rows as a test in `delivery/relay/tests/test_relay_printers.py`: a second printer connector of the Onshape group lists the first's printer and is handed no job |
| F7 | Should-fix | The start gate holds a removed printer by two checks (the printer record read from the store, and the delivery job's record at the conditional write). Either alone removed passes every test; only both removed fails one. The window each exists for (the other relay of a deploy) is untested | Mutations M14 (`service.py:5580-5581`) `2592 passed`; M14c (`:5588-5589`) 60 passed; M14d (both) caught by `test_the_gate_refuses_a_job_on_a_removed_printer` | Two tests with two relays: the gate asked of relay B after relay A wrote the printer record `removing` and before the job's record; and a grant racing the job's ending at its conditional write |
| F8 | Should-fix | The connector's `printer_certificate` line carries the certificate issuer's whole common name, and the simulated printer's certificate is self-signed, so its whole serial number is written to the front server's log files. What a real printer's certificate holds there is believed, never seen. Detail under [The owner's rules](#the-owners-rules) | `openssl req -x509 … -subj /CN=0930SIM00000002` as `delivery/simulator/printer.py:76-78` runs it gives `issuer=CN = 0930SIM00000002`; `looking.py:194-200` sends `issuer`; `together/tests/test_browser_printer.py:227-232` sets the field aside to pass | In `Looking.certificate`, send the issuer as the word `self-signed` when it equals the subject's common name (and write the same in the connector's own log line); give the simulated printer a certificate issued by a throwaway authority; remove the two set-asides in the joined tests. Best shipped with stage 2, since the owner restarts his printer connector once for it and a later fix needs a second restart |
| F9 | Should-fix | A fast test runs the real Orca, outside the real-Orca lock, when Orca is installed, and fails when it is not. On `main` already (the start-up slice, PR 172); it is the failure unit 2D reported | `slice/tests/test_sentry_process.py:14-18` drops every `PENGUIN_` variable, `PENGUIN_SLICE_START_SLICE` among them, so `serve` in its child process runs the start-up slice. With `slice/tools` moved aside: `1 failed, 1 passed` (`(error,) = errors`: too many values); with it linked: `2 passed` | Give the child `PENGUIN_SLICE_START_SLICE=0` in `environment()` |
| F10 | Should-fix | The fifty-held-syncs front test spends nearly all its working time building TLS contexts it never uses: each of its fifty sync threads (and forty stream clients) makes an `httpx.Client`, which loads the system's certificate store, for a plain `http://127.0.0.1` address. That is the 14 s under load that can meet the 30 s limit | Alone on a quiet machine: 1.90 s. Sampled every 5 ms (`runs/fifty-sampler.out`): 2,940 of the samples of threads not waiting were in `ssl.create_default_context` called from `test_real_relay.py:sync`, the next largest 229. With `verify=False` on the fifty clients: none there, 1.52 s | `verify=False` on the clients of `front/tests/test_real_relay.py:967` and `test_users_at_once.open_stream`, or one shared client. No limit raised |
| F11 | Should-fix | The delivery job's final report for a printer connector that needs a restart names no one who restarts it: "Send it again once it has restarted." And the fetch of the three values from a printer connector that cannot be asked waits the whole 15 s and then says "<name> did not answer." with "Try again in a moment.", which cannot help | `delivery/relay/penguin_delivery_relay/errors.py:229-232`; `printer_values.py:172-194` (`asked` false still sleeps `values_wait_s`) | "Restart the printer connector on its computer, then send again."; answer at once, with the restart sentence, when the connector does not list `printer_values` |
| F12 | Should-fix | The step the other-models design gives `upload_refused` and `start_not_shown`, "Check that LAN Only Mode and Developer Mode are on." with "How to check", is in neither | [The other models details](../../../specs/2026-12-15-other-bambu-models-design-details.md), lines 123-125; `errors.py` holds the words only at `:252` (`start_refused_unverified`) | Add the step to the two codes, or move the design's sentence to its list of differences. It matters from the first printer of another model, not for the H2S |
| F13 | Should-fix | An access code of 4 or 5 characters is accepted by the relay and is not looked for in a line's text by the log's withholding (6 characters at least). A field named `access_code` is still withheld by name | Trial: `access_code_refusal('Ab3$9')` is `None`; `log._replaced({'trace': 'failed with Ab3$9 and PLANT123'}, held)` keeps `Ab3$9` and withholds `PLANT123` (`log.py` `SHORTEST_WITHHELD = 6`, `connection_change.py:56`) | Hold the access code to the printers' form (8 characters) in the relay, or look for values from 4 characters |
| F14 | Should-fix | [The pairing guide](../../../guides/how-to-pair-a-printer.md) line 206 says "When PenguinSlicer says that the printer connector … needs a restart", which the page never says (F2) | The guide, and F2's evidence | Fixed by F2 |
| N1 | Note | `[printers]` typed for `[[printers]]` in the connector's settings file reads as no printer, and the next write removes every printer's values from the file. Two printers under one id are both read | `connector_hostile.out`: "0 printer(s) read … after the next write the file holds the serial: False, the access code: False" (`config.py` `load_config`, a `printers` that is not a list falls to the flat fields of before) | Refuse to start on a `printers` that is a table, as on a file that cannot be parsed |
| N2 | Note | The send to a printer whose printer connector needs a restart is refused at once by a line no test reaches; without it the job is accepted and ends with the same code at the connector's next sync | Mutation M6b (`service.py:4974`): 80 passed; no test sends while the case stands | One line in `test_a_connector_without_several_printers_needs_a_restart` |
| N3 | Note | The browser test "every stage 2 screen holds the six rules" holds a sixth rule of the build's own ("a confirmation in place of the foot", `wizard/src/config/area.js:11`), not the mockup's "Nothing opens below an item" (`navigation-concept-a.html:92`). The mockup's rule is followed by the code and held only by Node tests of the printer's screen | The two files | Name the mockup's rule in `area.js` and add its check to the browser test |
| N4 | Note | Sentences with small faults: "Too many printers being added to this printer connector." is no sentence (`service.py:3860`); the new lines of [the session guide](../../../guides/session-at-the-h2s.md) say "a plate sliced for"; four new sentences join two clauses with "so" or "since" (`printers-sentences.js:71`, `:107`, `send-sentences.js:36`, `settings-sentences.js:52`), three of them the specs' own words | Read in the files | Reword when next touched |
| N5 | Note | The joined suite took 63 s here against the 41 s its table row gives, and named `test_browser_sign_in.py::test_a_page_following_its_slice_…` at 16.0 s over its target: 9.78 s of that was the shared servers' start, which falls on whichever test runs first | `runs/together.log`, the slowest ten | Report the shared start apart from the first test's time |
| N6 | Note | `delivery/simulator/printer.py:72-74` says the certificate it makes has "its issuer the H2S's "BBL CA""; the command makes it self-signed | F8's evidence | Fixed with F8 |

## The suites, each once

Environments by `make -C <component> sync` or `install` (nothing fetched from GitHub;
`slice/tools` linked). `PLAYWRIGHT_BROWSERS_PATH` set to `~/.cache/ms-playwright`.

| Run | Order | Last line | Time | Lines printed |
|---|---|---|---|---|
| `make -C slice test` | seed 89060096 | `2950 passed, 29 subtests passed in 51.71s` | 52 s | 47 |
| `make -C delivery test` | seed 1592848108 | `4053 passed, 160 deselected, 3752 subtests passed in 48.37s` | 50 s | 62 |
| `make -C front test` | seed 3574558398 | `4982 passed in 69.84s (0:01:09)` | 72 s | 76 |
| `make -C wizard test` | seeds 2634264194 (Node), 848603583 (tools) | `tests 2102, … pass 2102, fail 0`; `406 passed in 25.64s` | 36 s | 39 |
| `make -C onshape test` | Node's own | `contracts/examples/settings-at-bounds.json: in step with the table of settings` | 3 s | 9 |
| `make -C deploy test` | seed 1733680941 | `483 passed in 3.06s` | 3 s | 11 |
| `make -C delivery test-sim` | fixed | `142 passed, 4071 deselected in 46.06s` | 48 s | 6 |
| The five contract scripts | | `ok` (four); `…in step with the table of settings` | 5 s in all | 1 each |
| The three `--self-test`s | | `ok` each | 3 s in all | 1 each |
| `make -C together test` | seed 2630099287 | `16 passed in 63.09s (0:01:03)`, one test named over its target (N5) | 64 s | 48 |
| `flock … browser.lock make -C wizard test-browser` | seed 4163921437 | `492 passed in 297.37s (0:04:57)` | 298 s | 49 |
| `make -C slice test-orca-locked` | fixed | `190 passed in 211.71s (0:03:31)` | 212 s | 12 |
| `make -C together test-orca` | fixed | `1 error in 0.14s`, exit 2 (F1) | 2 s | 40 |

No passing run printed a hundred lines.

**Unit 2D's two reports, established.** `test_sentry_process` passes in a worktree with Orca
linked and fails without it, for the cause 2D believed (F9); it is not a stage 2 fault, and
it means the fast suite runs the real Orca. `make -C together test-orca` fails at collection
exactly as 2D read it (F1).

## The mutations

One changed line or small block each, the named tests run with `mut.sh`, the file restored
with `git checkout`. Twenty-three tried: seventeen caught, six not caught (F4, F5, F6, F7
twice, N2).

| # | The line broken | Tests run | Result |
|---|---|---|---|
| M1 | The first write of a record not conditional (`service.py:1401`) | `delivery/relay/tests` and `delivery/tests` whole | **Not caught** (2592 passed): F4 |
| M2 | A removal's write no longer checks the record's state (`:4043`) | the same, whole | **Not caught** (2592 passed): F5 |
| M3 | `forget` also names ended records (`:4526`) | `test_relay_removals.py`, `test_orderings_removals.py` | Caught: `test_its_connector_is_told_to_forget_it_until_a_sync_lists_it_no_more` |
| M4 | The upgrade writes the whole serial number as `serial_end` (`:4741`) | `test_relay_upgrade.py` | Caught: `test_the_record_of_before_becomes_two_records_with_the_id_of_the_rule_as_built` |
| M4b | The paired-printer record removed without waiting for the overlap's end (`:4777`) | `test_relay_upgrade.py`, `test_previous_connector.py` | Caught: `test_the_record_of_before_is_removed_at_the_end_of_the_overlap_with_late_changes_copied` |
| M5 | A send to a printer whose record is not `added` let through (`:4906`) | four relay and orderings files | Caught: `test_a_send_after_the_removal_is_refused_naming_the_printer` |
| M5b | A sync's snapshot of a printer on another printer connector kept (`:4405`) | the relay's and joined tests whole | **Not caught** (2592 passed): F6 |
| M6 | A connector without `several_printers` treated as one with it (`:4321`) | `test_relay_upgrade.py`, `test_previous_connector.py` | Caught: `test_a_connector_without_several_printers_needs_a_restart` |
| M6b | A send while the connector needs a restart not refused (`:4974`) | the same and `test_relay_errors_stage_2.py` | **Not caught** (80 passed), nearly equivalent: N2 |
| M7 | The three values' answer taken for any printer of the group (`printer_values.py:238`) | `test_printer_values.py` and two more | Caught: `test_an_answer_for_another_printer_takes_nothing` |
| M7b | The fetched values not held from the log and Sentry (`front/…/printer.py:695`) | `test_printer_routes_withholding.py`, `test_sentry_gate.py` | Caught: `test_a_line_written_after_the_answer_inside_the_fetch_holds_none_of_them` |
| M7c | A field named `serial` not withheld in the relay's lines (`relaying.py:58`) | `test_printer_routes_withholding.py`, `test_relay_log.py` | Caught: `test_a_field_named_serial_or_access_code_is_withheld_at_any_depth` |
| M7d | `printer_certificate` printed to the service's output (`relaying.py:91`) | the same and `test_real_relay.py` | Caught: `test_a_telemetry_line_that_may_name_an_address_or_serial_is_kept_never_printed[printer_certificate…]` |
| M8 | A plate sliced for another model not refused (`model_families.py:292`) | `test_model_families.py` | Caught: `test_a_plate_sliced_for_another_model_is_refused` |
| M9 | Any certificate passes the serial check (`certificate.py:128`) | `test_connector_additions.py`, `test_connector_serial_check.py` | Caught: `test_the_real_check_gives_each_failure_its_word` |
| M10 | The settings writer adds a printer forgotten in this run (`config.py:420`) | `test_connector_settings_file.py`, `test_forgetting.py` | Caught: `test_an_addition_under_another_token_or_a_forgotten_id_is_never_written` |
| M11 | A slice no longer waits for the configuration worked out for the plate's printer type (`wizard/src/slicing.js:187`) | `slicing.test.js`, the two `plate-target` files | Caught, one test |
| M12 | The plate keeps a stored printer that left the list (`plate-target.js:93`) | the two `plate-target` files | Caught, three tests |
| M13 | A printer of a model only sliced for offered at Send (`printer-choice.js:19`) | `send-choice.test.js`, `printer-choice.test.js` | Caught, three tests |
| M14 | The start gate no longer reads the printer's record (`service.py:5580`) | the relay's and joined tests whole | **Not caught** (2592 passed): F7 |
| M14c | The gate's conditional write no longer refuses a job ended by a removal (`:5588`) | three relay and orderings files | **Not caught** (60 passed): F7 |
| M14d | Both of M14 and M14c | the same | Caught: `test_the_gate_refuses_a_job_on_a_removed_printer` |
| M15 | Sentry's never list without `serial` (`sentry.py:173`) | four Sentry files | Caught: `test_the_never_fields_are_dropped_by_name_at_any_depth_and_every_other_field_goes` |

## The hostile inputs

No input produced an answer of 500, a trace, another Onshape group's record, or a value in a
line.

**The front server's new routes**, through the real relay and the real log writer
(`runs/front_hostile.out`, 97 rows):

| Input | Returned |
|---|---|
| A printer connector's name empty, of spaces, of 41 or 10,000 characters, with a direction mark, a NUL or a line break | `422 delivery.name_invalid` each, with its sentence |
| A name that is a number, null or a list; a body field not listed; a nozzle that is `true`, of flow `turbo`, nine nozzles | `400 front.bad_request`, the relay not called |
| A name `<img src=x onerror=alert(1)>`, `"Shop"`, `' OR 1=1 --` | Accepted as a name (1 to 40 characters with no control character); used in no path |
| A serial number of 7 or 33 characters, with a space, a slash, or full-width digits | `422 delivery.serial_invalid`, the detail naming the rule only |
| A serial number or access code of 300 characters, or a number; a fourth value; `values` a list | `400 front.bad_request` |
| An address `999.1.1.1`, a URL, an IPv6 address with a zone, empty | `422 delivery.address_invalid` |
| An address that is a public IP address, a host name, or `host:port,port` | Accepted and handed to the connector, as the contract allows; the connector takes the ports only from a front server that is not hosted (`connector_hostile.out`) |
| An access code of 7 characters | Accepted (F13); one with a line break `422 delivery.access_code_invalid` |
| An addition id in upper case or holding a path; a connector id holding a path | `400 front.bad_request` |
| The same addition id sent again with the same values, another serial number, another name; after `applied` | `202` with the first record's printer each time, then `"result": "applied"`; one record |
| A second printer under a name in use; under the same serial number | `409 delivery.printer_name_taken`; `202` (the relay holds four characters; the connector answers `already_added`) |
| Another Onshape group's user naming this group's printer or printer connector: the values, a rename, a removal, a send, a connection change, an addition, the list | `404 delivery.printer_unknown` or `delivery.connector_unknown`; the removals `200 {"removed": false}`; the list empty; this group's records unchanged |
| This group's user under another group's header | `403 front.group_not_allowed` |
| A printer id in upper case, of another alphabet, ending in a NUL, of 5,000 characters; `..%2F..%2Fconfig` | `400 front.bad_request`; `404 front.no_such_request` |
| The three values fetched while the connector answers first for another printer, then rightly, then again | The answer for another printer `404`, the right one `204`, the repeat `404`; the page's answer `200` with the values and `Cache-Control: no-store` |
| A removal, then the removal again, a rename, the values, the addition's id, each after it | `200 {"removed": true}`, `{"removed": false}`, `404 delivery.printer_was_removed`, `404 delivery.printer_unknown`, `404 delivery.printer_was_removed`; the connector's next sync is told to forget it |
| Everything written afterwards | The planted serial number, IP address, access code, the second serial number and the long values: 0 times in the log folder, 0 in the printed output, 0 in the state bucket; the serial number's last four characters twice in the state bucket |

**The relay reading a connector's reports for a printer that is not its own**
(`runs/relay_hostile.out`): a second printer connector of the same Onshape group that lists
the first's printer as printing is handed no job and changes nothing the page shows, and the
line `printer_listed_by_other_connector` is written; its results for that printer leave the
record as it was; its start gate and acknowledgement of the first's job answer `404 unknown
job`, its three values `404 unknown ask`; the first connector's next sync is still handed the
job. A connector of another Onshape group under the same connector id is handed nothing and
its group's list is empty. Printers of no record are one line each
(`printer_unknown_to_relay`), ids of other forms are ignored, a sync of 600 kB is `413`.

**The connector** (`runs/connector_hostile.out`): a settings file cut inside a table header,
or not UTF-8, raises a parse error that names no value, and `run` waits; a printer id of
another form is read as none; twelve printers are read as ten; a number where text belongs is
no value; the file is written mode `0600`. `[printers]` for `[[printers]]` loses the printers
(N1). A sync answer that is a list or null, or whose `jobs` is of another shape, is refused
whole; `forget` keeps only printer ids, fifty at most; an `assign` or an ask of another form
is dropped; an addition with a path in its address, a line break in its access code, or a
serial number or printer id of another form is not taken.

## The owner's rules

**What was verified.** The three values typed for an addition and fetched for a printer's
screen are in no state bucket record, no line of the log folder and no printed line (the
front trial's counts above, with the real relay and the real log; mutations M7b, M7c and M4
show the tests hold it). The fetch writes one line, `printer_values_asked`, with the group,
the printer, the connector, who asked and the outcome. Sentry drops fields named `serial`,
`address`, `printer_address`, `from`, `to`, `address_now` and `address_then` by name and
replaces addresses in text (M15); a connector's line reaches Sentry only as its `error` or a
warning, never `printer_certificate` or `printer_probe`, which are `info`
(`front/src/penguin_front/sentry.py:646-671`). The page shows whole values only on the
printer's own screen and the last four characters elsewhere; `GET /api/printers` carries no
address. The printer connector's code names no Sentry and no ingest address. The added lines
hold no mail address, home folder, hardware address or token; every IPv4 address added is
loopback, the documentation ranges or a made-up private one; the serial-like values are
patterned (`0938PLANTSERIAL7`, `01S00C00000002`, `0930SIM00000001`); the one token-like text
is a contract example's payload naming the made-up group id `main` already uses.

**The certificate line (F8), exactly.** At each working connection the connector's
`Looking.certificate` (`looking.py:194-200`) tells `printer_certificate` with `port`,
`serial_end`, `issuer` (the issuer's common name, up to 120 characters,
`certificate.py:33`, `:122`) and `key_digest`. The simulated printer's certificate is
self-signed, so its issuer is its subject, the whole serial number (shown with `openssl`
above). The line lands in: the connector's own log file on its computer (the text names the
issuer); the front server's log files, through telemetry and the relay's `log_connector`, and
so the log bucket when hosted; anything that reads those files (`make -C front log`). It does
not land in the service's printed output (`relaying.PRINTED_CONNECTOR_EVENTS`, held by M7d),
in Sentry, in the state bucket or on the page. The log's withholding does not catch it: it
withholds fields named `serial`, and the typed values of a request's own thread, not a
connector's line. For a real printer the issuer is believed to be Bambu Lab's own name ("BBL
CA", `docs/guides/session-at-the-h2s.md:184-186`, an unchecked item); no recorded message or
log line in the repository shows one, and the tests' certificates named "BBL CA" are made for
the tests. The line is on `main` since Tue 2026-12-08; stage 2 did not add it.

**A choice that is the owner's: what the log bucket may hold.** The review's brief states the
rule as "no log line in the log folder" for a whole serial number or an IP address. The
approved design states it differently: [the several printers design](../../../specs/2026-12-15-several-printers-design.md),
"What is kept where", says the log bucket holds "the printer's own messages whole, and the
printer connector's lines about reaching a printer, which name the IP address tried: whole
serial numbers and IP addresses", and "the log bucket is the one place on the server where a
whole serial number or IP address rests (the owner's decision, for calibration runs)", from
[the owner's feedback](../owner-feedback.md), section 4 ("Everything may still go to R2 for
calibration runs, where deletion is under control"). The code follows the design: the
connector's events `printer_connecting` (`printer_address`), `printer_probe` (`address_now`,
`address_then`, `search_addresses`), `printer_followed` (`from`, `to`) and
`printer_follow_refused` (`address`) carry private IP addresses as written
(`observe.travelling`), and the printer's messages are kept whole, into the log files only.
All of it is on `main` already.

- Under the design's reading nothing but F8 is open, and F8 touches the simulated printer
  only, as far as is known.
- Under the brief's reading the log bucket breaks the rule by design, and the fix is larger:
  the connector would send addresses and the printer's own serial number as digests or last
  characters, which removes what a calibration run reads today
  (`make -C delivery scenario-from-log` finds the serial number where the printer gives it).
- Recommendation: keep the design's reading, fix F8, and say in the hand-off that the log
  bucket holds these. Not known: what a real printer's issuer is, until the session at the
  H2S reads one `printer_certificate` line.

## The stage boundary

- **A restart of the front server mid-addition.** The record `adding` is in the store; the
  typed values were in memory and are gone; the tab sends the addition again by the retry
  policy for 600 s and the relay holds the values again for the same record
  (`service.py:3809-3819`, the trial's repeats); with the tab closed the addition ends
  `not_added` after 600 s. **Mid-removal:** the record `removing` is completed by whichever
  relay reads it next (`_printers_round`). **Mid-fetch:** `504`, "did not answer", Try again.
  **Mid-print:** the joined suite's restart test passed in the run above.
- **The released connector against this relay.** Unit 2J1's test
  (`delivery/tests/test_previous_connector.py`, 8 tests, in the passing delivery suite; M4b
  and M6 break it or its relay twin) drives the released connector's own run loop for a fake
  day and asserts every answer `200`, the token and printer kept in its settings file,
  nothing sent to the printer, the waiting job ended `delivery.connector_needs_restart`, the
  going print's job kept, no loop; then the current code on the same home takes the printer
  up by `assign`, lists it `free`, ends the going print's job `done` and prints a new send.
  The test's token is issued by the new relay; that stands in rightly for a token of before,
  since `issue_token`, `read_token_and_key` and the salt are the same on `main` (compared).
  The copy differs from `main`'s connector by one sentence in `config.py`. So "the owner only
  restarts the connector, no pairing again" is shown at the level of the run loop and the
  relay. Not shown: the owner's own long-running process (its memory of a start, of a going
  print), a connector that fetched its code before `main`'s last connector change, and the
  restart through `connector.py` and `uv` on the owner's computer; the first two are believed
  harmless because the relay answers such a connector no job.
- **A page of before against this front server.** `GET /api/printer` is kept and gives the
  first supported printer; a send names no printer and goes to the only one; a connection
  change and a print stop keep their bodies (compared with `main`); the pairing routes answer
  `404` and the page reloads for the new version (`front/tests/test_printer_routes_before.py`).
- **This page against a front server of before.** `GET /api/printers` answered `404` twice is
  read as a front server of before and the Printers section says it is being updated;
  `main`'s send ignores the `printer` field (read in `main`'s `printer.py`).
- **Rollback to `main`.** Not designed for, by the owner's ruling ("fixed forward"). What the
  code does: 120 s after its start the new relay deletes `printer/paired/<group>.json`
  (`_end_of_overlap`); `main`'s relay reads only that record and the delivery jobs, so after a
  redeploy of `main` the H2S reads as not paired and the connector's token is refused. No
  record of stage 2 breaks `main`'s code: the new records are under `printer/connectors/` and
  `printer/printers/`, which `main` never lists, the format number is unchanged, and a
  delivery job's record with `printer` is read by `main` (`decode` and
  `_check_delivery_record` ignore fields they do not name).

## What a user sees

Read in the code and the guides by a helper and checked here at each place cited; the
navigation rules and the summary line also by the browser suite's passing run
(`test_config_area_navigation.py`, `test_panel.py`, `test_settings_printer.py`), not by the
look targets' pictures, which were not made.

- No "student", "mentor" or "team", no contraction, no "ask an administrator", no word of
  the inside of the service in the new sentence files or the changed guides; the printer
  connector's computer is placed only by the same network; no printer connector's name stands
  in quotation marks, and `test_config_printers.py:46` refuses the mark on the Printers
  screen; "plate" in the new page sentences is the printer's own plate.
- An unsupported printer is never on the Send step: `send-choice.js:41` filters through
  `supported()` (M13).
- The six navigation rules are followed; rule 6 as the mockup words it has no browser test
  (N3). The summary line is drawn on every step from Settings on (`panel/summary.js`,
  `panel.test.js`, `test_panel.py`); no test looks at it while a slice is running.
- [The guide's section "After the update"](../../../guides/printer-connector.md#after-the-update-getting-your-printer-back)
  matches what the relay does and what the icon and the row show (Not connected); what the
  printer details say beside it is F2.
- The faults found are F2, F3, F11, F12, F14 and N4.

## The open items the units left

| Item | Judgement | Reason |
|---|---|---|
| Another plate size chosen at Send moves the parts and slices again at once | May wait | The result is the slice the user asked for by choosing that printer, and the owner's rule is that a plate is sliced again when the printer changes; what differs from the design is that Lay out for is not pressed first. The design lists it as a difference |
| An unreachable slice service during a save shows "Saving…" then the panel line | May wait | The one retry policy at work; the user is told, late. A form message is a design question the record already raises |
| No words for `connector_needs_restart` | Should-fix, F2; not a reason to hold the stage | Only a printer connector started before this deploy meets it, which is the owner's, and the hand-off tells him to restart. It should not wait for stage 3 |
| `printer_model_disagrees` can never be written | May wait | No printer is harmed: the model the printer answers is used. It is dead code until the connector reports no model on a disagreement |
| Kept sliced files are never reused | May wait | A second slice costs seconds; the backlog holds the entry |
| Troubleshooting steps cite fields the page lacks | Should-fix, F3 | A user with a rejected access code is sent to a field that is not there |
| 2M's "Check that LAN Only Mode…" step missing | May wait until a printer of another model is added, F12 | The H2S is in Developer Mode already |
| The fifty-held-syncs test, 14 s alone under load | Should-fix, F10, cause found | A test fault with a one-word fix |
| The second-printer joined test failed once when run first | Not reproduced | Passed in the whole run above (5.35 s, random order) and again on Sat 2026-12-19 22:35 PT with `make -C together test TESTS=tests/test_browser_printer.py` as the first run of a session (`3 passed in 15.17s`, seed 806223047). One thing that does fail all three of that file's tests: no virtual display. After the machine's restart `DISPLAY` was `:99` with no `Xvfb` running, and each test failed on the page's console line "A WebGL context could not be created" (`3 failed in 19.11s`); with `Xvfb :99` started they passed. Whether the one recorded failure was that is not known |
| One delivery run failed once after 2M's fixture change | Not reproduced | The delivery suite passed here once whole and five more times in part under mutation, restored |

## Not verified

- What a real printer's certificate gives as its issuer (F8).
- Whether a front server of before can still answer the released connector more than 120 s
  after the new relay starts; if it can, its relay would answer from memory, which was not
  tried.
- The owner's long-running connector process and the restart through `connector.py` on his
  computer.
- Whether a connector's `error` or warning text can carry a whole serial number into Sentry
  (text is sent by the owner's rule; no such text was found in the connector's messages read).
- The look targets, real Onshape, Railway, Cloudflare and Sentry: none was run or called.
