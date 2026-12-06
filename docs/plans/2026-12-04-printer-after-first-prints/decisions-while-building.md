# Decisions taken while building

**T0 (PR-2): the old records are written into the test, and the paired-printer record is
checked where every record is read.** The test of a record from before the rename holds
the two example records as they stood at `039fdf4` as literals in the test file, not read
from `git show` when the test runs, so that the fast suite needs no git history (a shallow
clone has none); the paired-printer record is made to wait for its token by a code hash
and no token collected. PR-1 had already merged when this was built, so the test lands in
PR-2. The fix makes the relay's one read of a record refuse a paired-printer record whose
`connector` is not a string, which covers the index of code hashes, the loading of a group
and the first round alike. The other way was a check at the index alone, which would have
left the group's loading to fail with a `KeyError` on the same record.

**T0 (PR-2), for T2.12: the standing check of the old name must pass over
`delivery/relay/tests/records_before_the_rename.py`.** That one small module holds the two
records written before the rename, with the connector id under its old key, as data on
purpose; the test that reads them imports them from it, and nothing else in the relay's
code, tests or documents uses the old name. T2.12's list of paths passed over was amended
to name this file, and the check is not to rename its key, which would turn the test into a test of
new records. The other way was to pass over `test_relay_service.py` itself, which would
hide any later slip anywhere in that large file.

**T2.1 (PR-2): what `check_to_be_built.py` counts as an error report.** An object is an
error report when its `code` is a component's code (`slice.`, `front.`, `delivery.` or
`wizard.` and a name) and it holds a `message` or a `remedy`; it must then carry every field
that [the error report](../../../contracts/error-report.md)'s table "Fields" marks required. A `message` alone is
enough to make it one, so a report missing its `remedy` is caught. The printer's fault
(`{code: "0500-8061", message, kind}`) and the connector's acknowledgement (`{ok, error,
code, detail}`) are not reports by this rule, as they must not be. The other way was
check_user_words.py's rule (`code`, `message` and `remedy` all present), which cannot see a
report missing its `message` or `remedy`.

**T2.1 (PR-2): the words of before the rename are listed in `check_to_be_built.py`
for now.** The script holds its own `NOT_THE_CONNECTORS_WORDS` (the six patterns of T2.1
item 3) because T2.1 may not touch `check_user_words.py`. When T2.2 adds the list of the same
name to `check_user_words.py`, `check_to_be_built.py` should take it from there (it already
loads that module for `NEVER_READ_RE`) and drop its own, so the list lives once. Both
scripts spell the old name in their patterns and self-tests, so T2.12's standing check must
pass over `contracts/scripts/check_to_be_built.py` among the words tests' own patterns.
The other way was to spell the word in pieces to dodge the standing check, which would hide
what the pattern matches.

**T2.1 (PR-2): two fast suites run the script, not three.** The places that run
`check_user_words.py` today are the slice service's `tests/test_errors.py` and the front
server's `tests/test_words.py`; the wizard's suite copies that script's list into its own
test and runs no script. Each of the two runs the check on the tree (with missing files
allowed) and the self-test. The other way was to add a Python test to the wizard's tools
suite for the sake of a third, which would run the same check a third time.

**T2.1 (PR-2): a row of a "To be built" table finds its example anywhere under
`contracts/examples/`.** A bare file name is looked for at any depth there, and a path is
looked for under `to-be-built/` and then as-built. That a file named in the README is under
`to-be-built/` is item 1's check, not item 4's. The other way was to require the example
under `to-be-built/` alone, which would fail a "To be built" row that also names, for
comparison, an as-built example it does not change. A path that itself begins
`to-be-built/` (alone or after `contracts/examples/`) is looked for there alone, since such
a row names no as-built example.

**T2.2 (PR-2): the connector's one string with the old words waits in a named set until
T2.4.** Printer delivery's words test reads every string of the connector's code, and the
connector's screen still says "PenguinSlicer's printer program" (`__main__.py`, the `run`
and `status` lines), which T2.4 rewords and T2.2 may not touch. So `tests/test_words.py`
holds `CONNECTOR_STRINGS_NOT_YET_REWORDED`, one (file, string) pair: that string is passed
over, and the test fails if it is no longer found saying an old word, so the set can only
shrink; T2.4 empties it, and that is its test seen to fail. The other way was to leave the
connector's folder out of the new words until T2.4, which would let a new string with the
old words slip in anywhere in the connector meanwhile.

**T2.2 (PR-2): the words list lives once, in `check_user_words.py`.**
`check_to_be_built.py` now takes `NOT_THE_CONNECTORS_WORDS_RE` from it, and printer
delivery's tests load it from there too (`tests/secret_guard.py`, whose screen guard and
`tests/test_words.py` both use it). The relay's own `test_relay_service.py` keeps plain
lowercase phrases, as it already did for the three words. The other way was a copy of the
list in each place, which drifts.

**T2.2 (PR-2): "shop network" is held out by its own test in printer delivery only.** "Any
other kind of network goes" is a rule for printer delivery's sentences, which now say "on
its network". `test_no_code_sentence_or_remedy_names_a_kind_of_network` refuses any word
before "network" but "its", "the" and "a" in a code's sentence or remedy. It is not added to
the contracts' list, which is the spec's list of the old names and which the wizard and the
front server also apply. The other way was to add "shop network" to that list, which would
make the list mean two things.

**T2.2 (PR-2): two sentences read better than the word-for-word swap.**
`delivery.start_without_instance`'s remedy says "update the printer connector to the current
version" (not "the connector on the computer the printer connector runs on"), and
`delivery.start_not_recorded`'s remedy names "the printer connector's folder", since a user
reads "the printer connector", never "the connector". Every other sentence replaces "the
computer beside the printer" by "the computer the printer connector runs on" word for word.

**T2.2 (PR-2): the wizard's fast suite is red between T2.2 and T2.3.** Four of the wizard's
tests quote the old pairing sentence and the old stage label through its fakes, which T2.3
changes (`printer-cases.json`, `pairing.test.js`); the plan orders T2.3 straight after T2.2
for this. The other way was to change the wizard's fakes here, which is T2.3's.

**T2.2 (PR-2): the error report's contract states the rule against the old words.** The
spec's list of the words a sentence never says (error-report.md "Printer delivery's", the
kinds of codes) named only printer delivery's codes; `check_user_words.py` applies the list
to every example's message and remedy, of either kind and any component. So "What a user
never reads" gains a bullet naming the old words, and "The contract checks itself" says the
script refuses them; printer delivery's `tests/test_words.py` runs the script's `check()`
over the repository and over a copy with a front server's example planted with "computer
beside", so a fast suite holds it. The other way was to narrow the script to printer
delivery's codes, which would let the wizard's and the front server's sentences keep the
old words.

**T2.2 (PR-2): printer delivery's guides lose "beside the printer" here.**
[Its guide](../../../delivery/README.md)'s
opening, its pairing case of a second code, its untaken-token case (which quoted the
wizard's old words), and the lines "the connector beside its printer", with
[its details](../../../delivery/README-details.md)' no-port line and its pairing line, now say the printer connector and
the computer it runs on, since the connector may run on any computer that reaches the
printer. No later task owned them. The other way was to leave them for T2.12, whose
bullets name only "The words" and "To be built".

**T2.3 (PR-2): the wizard's words test refuses "beside the printer" and "beside a printer",
not "beside it".** T2.3 named `/\bbeside (?:the printer|a printer|it)\b/i`, but the Layout
step's own sentences say an instance "waits beside it" and "10 beside it", beside the plate,
which are right. A computer said to be beside anything is caught by `/\bcomputer beside\b/i`,
so "does not answer the computer beside it" is still refused. The other way was to reword
the Layout step's sentences, which the spec does not ask for.

**T2.3 (PR-2): the page "How to pair a printer" is read without its code, fenced and
inline.** The words test runs the whole list of what a user never reads over the page, and
inline code there is a command or an address (`http://`, `--force-reinstall`) that the list
would refuse as "HTTP". The page says "the printer connector" wherever it said "the program",
so one name holds on the page, and its section "When the program is out of date" is now
"When the printer connector is out of date"; the wizard's link to it (`UPDATE_GUIDE` in
`wizard/src/printer-model.js`) follows the new anchor. One phrase beyond the words changed:
"in its own folder on that computer" became "on that computer", since "folder" is on the
list. The other ways were to read the page for the old names only, or to keep the old
heading and anchor; either leaves the page saying two names for one thing.

**T2.4 (PR-2): the connector's screen names itself "The printer connector, version X",
and the set of strings waiting for their words is gone.** `status` heads its lines "The
printer connector, version X" and `run` starts with "The printer connector, version X, is
running for PenguinSlicer at ...", one form for both. With T2.4's strings reworded,
`CONNECTOR_STRINGS_NOT_YET_REWORDED` in `delivery/tests/test_words.py` was empty, so it and
its bookkeeping were removed rather than kept as an empty set. A new test there,
`test_no_string_of_the_connector_says_program_or_a_kind_of_network`, holds the connector's
strings (docstrings apart) to no "program" and no "school" or "shop" network, which the
contracts' list does not cover. The other way was to keep the empty set for a later task,
which no task needs.

**T2.4 (PR-2): only the lines the plan names lose "this connector".** The run loop's other
log lines that say "this connector" mid-sentence (an earlier run of this connector, the new
token it gave this connector, another connector holds the start, and the like) are left as
they are: the spec forbids the old names, not "connector", and the plan reworded only the
lines that address the administrator about pairing, version and the token. The `--help` is
held to no bare "connector" by a test. The other way was to reword every log line, which
would touch tests far from the words for no rule the spec states.

**T2.4 (PR-2), for T2.12: `front/tests/test_words.py` spells the old name.** Its planted
cases ("Start the" and the old name) are the front server's words test refusing the list on
purpose, so T2.12's standing check must pass over this file, as over printer delivery's
`tests/test_words.py`. The front server's `NOT_THE_USERS` takes the patterns from
`check_user_words.py`'s `NOT_THE_CONNECTORS_WORDS`, not a copy, so the list lives once.

**T2.5 (PR-2): the examples are held to what crosses the wire, not to the fakes.**
`delivery/tests/test_connector_relay_contract.py` runs a `link_faults.Shop` with `linked=True`:
the connector's real `RunLoop`, `RelayClient` and `PrinterLink` pair with the contract's
`Relay` and print one delivery job, and the test records each body and answer as it crosses
the link. So the sync body's keys are those of the snapshot a connector at a real printer
sends, not those of `connector_fakes.FakePrinter`. The other way was a `RunLoop` on
`FakeRelay`, as the task's wording suggests, which would have held the example to a fake's
snapshot.

**T2.5 (PR-2): `sync-body.json` carries the `starting` stage.** The only `job_progress` a
shop's connector syncs is `{"id", "stage": "starting", "start_sent": true}`: the in-process
download and upload end between two syncs. The test requires the example's `job_progress` to
have been seen in a real sync, so the example carries that one, and the contract lists every
stage with its fields in prose. The other way was to slow the stand-in printer's upload so that
an `uploading` stage is synced, which adds machinery for no rule.

**T2.5 (PR-2): the fetch of the sliced file is a route of the contract.**
`GET /printer/download/<delivery>/<download>` is not under `/printer/connector/`, but the
relay serves it to the connector, so the contract heads it like the others and the route test
compares every route of `connector_app`'s url map (but Flask's `static`), with each variable
part written alike. The other way was to compare only `/printer/connector/` and leave the
fetch out of the test.

**T2.5 (PR-2): telemetry's events stay printer delivery's list.** The contract fixes the
request, its fields, its answers and its limits, and names the relay's rule that an event or
a field it does not know is dropped and counted; the events table and its fixture file
`events.json` stay in printer delivery's details, which the contract links. A new event is
then a change of one half that the other already tolerates. The other way was to move the
events table into the contract, which makes every new event a contract change.

**T2.5 (PR-2): the contract follows the code where the details did not.** The details' route
table said the sliced file is served "while the delivery job has not ended and its start
command has not gone"; the code checks only that the job has not ended, so the contract says
that, and the table is replaced by a link to the contract.

**T2.5 (PR-2): [the relay and its caller](../../../contracts/relay-caller.md) touched before
T2.8.** Its opening paragraph said
the connector's requests are "in no contract", and its routing bullet linked to printer
delivery's details for the routes; both now point to
[the connector and the relay](../../../contracts/connector-relay.md). T2.8 owns the file
later; these two sentences would otherwise be false from this commit on.

**T2.6 (PR-2): the examples' key sets live in a table of the contract.** Under
[the connector and the relay](../../../contracts/connector-relay.md)'s "To be built" section, a table headed `| Example | Keys |` lists, for
each example, its keys as paths (`printer.model`; `printer_messages[].seq` for the keys of a
list's items taken together). `check_to_be_built.py` holds each example to exactly those
keys at its top and at each path whose keys are listed, and fails any `.json` under
`to-be-built/connector-relay/` that has no row. An object whose keys are not listed (the
printer's report, a printer message, a telemetry report's `fields`) is not checked inside:
those are the printer's or another table's. The other way was a key list inside the script,
which would be a second place for the contract's shapes.

**T2.6 (PR-2): each example shows the moment of the pull request that builds it.**
`sync-body-report.json` is PR-9's body: the as-built snapshot without the six fields
T9.1b removes (`waiting_for`, `waiting_label`, `at_the_printer`, `stage`, `stage_label`,
`error`), with `printer_report` and `printer_report_cut`; the contract says a relay without
`fault_codes` reads each missing field as `null`, which the relay's `.get` reads do today.
`printer_report_cut` is always sent with the report, `false` when whole, so its key set is
fixed. The sync answers of PR-11 and PR-12 carry `printer_messages: true`, since every relay
from PR-3 on lists it. `watching`, `print_stops_sent` and `removed` have no example of their
own: the task names none, and the table fixes them. `job-print-from.json` is the job object
alone. `telemetry-connection-checked.json` is one telemetry report, as the folder's README
says, not a whole request. The other way was to show every field of every pull request in
one body, which would not be what any connector sends.

**T2.6 (PR-2): `filament-source-places.json` lists every place, each with `use_ams` and
`ams_mapping`.** Twenty-five entries: the external spool (`[0]`, no AMS), units 0 to 3 with
slots 0 to 3 (`unit * 4 + slot`), and units 128 to 135 with slot 0 (the unit's number). A
list of data both sides compare against leaves no formula to read; the other way was a
range and a formula written as text, which each side would have to interpret.

**T2.6 (PR-2): the as-built part of
[the connector and the relay](../../../contracts/connector-relay.md) was touched in two lines.** Its
opening sentence now says the file describes the code as built "but for its last section",
and its contents list names that section; otherwise the opening would be false. And
[the contracts' README](../../../contracts/README.md)'s paragraph on the script names the new check.

**T2.7 (PR-2): the sliced file's "To be built" holds the profiles sentence as it is to read,
and no table of keys.** The sentence under Contents stays as built and the section quotes
its new wording ("Printer delivery never opens the sliced file: what the plate needs ... it
reads from the summary"), taken from the spec's table of what changes elsewhere, so the body
stays true of the code until PR-13 moves it. The opening "Everything in this file is true
of the code as built" gained "but its last section", as T2.6 did for [the connector and the relay](../../../contracts/connector-relay.md).
The four examples are the as-built ones with the three fields added at the end of each
summary; no `| Example | Keys |` table was written, since the check requires one only under
`connector-relay/`, and the other way, a keys table for four copies of one summary, would
repeat the three-row field table.

**T2.8 (PR-2): the relay-caller examples have a table of keys, and each holds only what is
built by its pull request and those before it.** The check requires a `| Example | Keys |`
table only under `connector-relay/`, but records are what a deploy must read both ways, so
[the relay and its caller](../../../contracts/relay-caller.md) lists the keys of its five examples too and the script holds them (the
other way, no table, would leave a misspelt record field unseen until a pull request moves
the example). `delivery-record-printing.json` (PR-9) has the marks alone;
`delivery-record-stopped.json` (PR-10) adds `stopped_by` of the kind PR-10 builds,
`{"kind": "printer"}`, the user's kind being in the table only; `delivery-record-print-from.json`
(PR-14) has every new field. So a pull request moving its example over needs no field a later
one builds. The final report inside a record is not listed: its keys are the page's contract's
(T2.10). Also: `ConnectorFiles` carries `code_of` as T4.1's interface gives it (the PR-2 task
listed three fields); `stop_print`'s `429` "counted with the changes" is the user's limit of
sends that are not repeats, cancels, stop-followings and unpairings, as the page's contract
names it; and the `printer_message` line carries T3's fields and `group` as well, since the contract's log names a printer by
its connector id and group, the relay keys everything of a printer by both, and it takes
printer messages only from a paired connector, whose group is always known.

**T2.8 (PR-2): a stop asked with a watch id that is not the current watch is "nothing is
printing".** `stop_print` takes a delivery job's id or a watch id, and `UnknownDelivery`
covers delivery jobs only. A watch id other than the watch the relay holds for the
asker's printer (a page showing a print that has ended, or a watch the connector broke
and began again under a new id) is answered `409` `delivery.nothing_printing`, never
`UnknownDelivery`. A watch is not a record a user owns, so there is nothing "not known"
to say about it; what the user needs to hear is that no print of that id is going. The
other way, `UnknownDelivery` for any id not current, shows a user whose print just ended
"not known" in place of "nothing is printing".

**T2.11: the front server's tests read the page's contract as built.** The count of printer
requests in `front/tests/test_printer_examples.py` is no longer a number: the requests of
the as-built headings under "The printer, from phase 5" must equal the phase 5 rows of the
contract's table "The requests at a glance". A section headed "To be built" (at any level)
is cut from the text, up to the next heading of its level or above, before the requests or
the codes' rows are read, since T2.9 puts its section inside the printer's. The stand-in
relay's `example_answers` passes over a README row whose link leaves the as-built folder or
that names no request a call answers today, without opening its file. The other way, reading
the count from the headings alone, would be the same reading twice and would prove nothing.
`contract_requests` in `front/tests/test_rules.py`, which every front test that reads the
table "The requests at a glance" calls, reads that table as built too (the cut, `as_built`,
lives beside it), so rows that PR-2 adds under "To be built", such as T2.9's connector
requests and T2.10's print stop, leave the counts of `test_rules.py` (27) and
`test_printer_requests.py` (`len(phase_5) == 9`) unchanged; the PR that builds a request
moves its row into the table and updates the count. The other way, cutting only in the one
test that asked for it, left the other two to fail on the first row PR-2 adds.

**T2.9 (PR-2): the page's contract names its to-be-built examples in code spans, and holds
the printer object's examples to their keys.** `check_to_be_built.py` finds the example a
"To be built" row names only in a code span, and the page's contract names examples as
links; so each row of a code in the new sections writes its example as a link around a code
span (`` [`printer-send-nozzle-mismatch.json`](…) ``), and the check then fails when the file
is missing (seen failing before the examples were written). The three examples that carry
the printer object have a `| Example | Keys |` table, as T2.8 did for the records, so a
field misspelt or left out of `nozzle`, `filament_sources[]` or `for_plate` fails the check;
the error-report examples are held by the script's error-report rule and need none. The
other way was to widen the script's pattern to bare links, which is T2.1's file and would
have changed what it reads in every contract.

**T2.9 (PR-2): what the plan left open in the page's new shapes.** `for_plate` is present in
every printer object, `null` but with `GET /api/printer?slice=<id>`, because the contract's
rule is that every field of the printer object is always present. The relay gives a warning
for every choosable source and the page shows the one of the source chosen; a source whose
material differs and that is not identified gets the material sentence. `retryable`:
`nozzle_mismatch`, `filament_source_gone` and `filament_source_unnamable` false (the same
request cannot succeed without a change of nozzle or of choice), `filament_source_empty`,
`filament_source_empty_at_start` and `upload_failed` true (a spool loaded or room made, the
same request succeeds). The sentences are the plan's where it gives them (the nozzle's,
the reasons, the warnings) and otherwise new: the nozzle's remedy says to fit the nozzle the
plate was sliced for, since the spec offers no other profile yet. `GET /connector/<name>`
for any name but the one wheel, and either route without a relay, is `404`
`front.no_such_request`, as any path not offered; `HEAD` is answered for both, as T4.5
tests. The other way for each was to leave it to the pull request that builds it, which
would let the wizard's and the front server's builders choose apart.

**T2.9 (PR-2): `GET /connector.py`'s refusal is a plain sentence, not an error report.** The
plan (decision 37, T4.5) fixes a `409` with a plain-text sentence that names the setting,
read by a person in a browser's download or in the file `uv` was told to run, where a JSON
error report would be unreadable. The contract says so and why. The other way, an error report as every other refusal, would put JSON into a file
named `connector.py`.

**T2.9 (PR-2): a send's `print_from` is one of two exact shapes, and `null` is refused.**
The front server passes `print_from` on and the relay stores it in the delivery job's record
as the page sent it, so the page's contract fixes it exactly: `{"kind": "external"}`, or the
keys `kind` (`"ams"`), `unit` and `slot` and no other, `unit` and `slot` JSON integers that
are not booleans (Python's `isinstance(True, int)` holds, so the check must say so). Any
other key, type or `kind`, and an explicit `null`, is `400` `front.bad_request` before the
relay. `null` is refused rather than read as left out because no page sends it, and one rule
("absent, or one of two shapes") leaves the wizard's and the front server's builders nothing
to choose. The other way, `null` the same as left out, is as safe but adds a second spelling
of the external spool with no sender.

**T2.9 (PR-2): `connector.outdated` is decided by abilities alone, `"unknown"` included.**
The as-built printer object says `outdated` is always `true` with `"unknown"`; from PR-3 the
rule is plan T3.1's, an ability the relay lists that the connector did not, and `version`
decides nothing. The "To be built" text says so and names the case of a connector that lists
no ability, which is outdated whatever its version. The other way, keeping `"unknown"` as
outdated, would mark a connector that lists every ability but sends no User-Agent outdated,
against T3.1's test that it is not.

**T2.9 (PR-2): with a connector that cannot start from a chosen source, only the external
spool is choosable.** A connector that passes on the printer's report (`fault_codes`) but
lacks `filament_sources`, such as one left running across PR-14's deploy, has its sources
reported, yet is never given `print_from` and prints from the external spool. So the relay
marks every source but the external spool not choosable, with the reason "The printer
connector cannot start a print from this unit." (an empty slot included, one rule for all),
preselects among choosable sources only, and refuses a send naming another source
`delivery.filament_source_unnamable`. The Send step then never names one source while the
printer draws from another, as the spec's row on a printer that ignores the slot asks. The
contract's `choosable` row says so, and T14.1's rules and tests carry the case. The other
way, accepting the choice and dropping it, prints from a spool the page did not name and
says nothing.

**T2.9 (PR-2): the three printer-object examples are moved twice, by PR-13 and PR-14.**
They show the printer object as PR-14 gives it (a slot preselected, warnings, AMS slots
choosable). PR-13 builds the fields but neither the preselection, the warnings nor the
ability, so it moves copies holding its own values (`print_from` null, `warnings` `[]`, every
source but the external spool not choosable by the rule above) and leaves the examples
under `to-be-built/`; PR-14 moves them as they stand and deletes them, as PR-9 and PR-10 do
with `printer-printing-anothers.json`. The to-be-built README's rows say "PR-13, PR-14" and
its opening says what a row of two pull requests means; the contract's paragraph after
`connector.outdated`, T13.3 and T13.7 and T14.7 say the same. The other way, giving the
examples to PR-14 alone, leaves PR-13's nozzle verdict and its sources with no example to
hold the front server's and the wizard's stand-ins to.

**T2.9 (PR-2): the external spool is never `empty`.** No sensor reports whether the
external holder has a spool, so a missing `tray_type` there means only that the material is
not reported (`material` null); an AMS slot is empty when it has no `tray_type` or its
presence bit is reported unset, as T13.2 says, and T13.2 now says the external spool is
never empty and tests it. The other way, empty when untyped, would make the external spool
not choosable and refuse every send from an external spool nobody typed in at the printer's
screen.

**T2.10 (PR-2): a print stop for a delivery job whose start is not yet allowed is
`409 delivery.not_started`, with `action` `cancel`.** The plan names three `409`s for the
print stop and none for this case, which a second tab or a stale page can meet; the spec says
Cancel sending is the way until the start is allowed. The existing code already makes the
page offer Cancel sending, so its message is reworded to fit both requests ("This print has
not been started on the printer yet, so it can still be cancelled."), as
`delivery.already_finished`'s is to name the print stop. The other way, folding the case into
`delivery.print_stop_unavailable`, would give one code two remedies (start the connector
again; cancel sending). [relay-caller.md](../../../contracts/relay-caller.md)'s
`stop_print` row was changed to match, listing the same four `409`s in the page contract's
order.

**T2.10 (PR-2): figures not yet this print's are left out of the progress report, `null` in
`current`.** The plan says "each null"; the progress report's contract leaves out a field it
does not carry and never sends `null`, and `current` always carries every field. So each
keeps its own rule. `printer_fault` is the one field present on every final report (`null`
when none), as T2.8's record examples already show it, so a page can tell "no fault" from a
report of the previous version.

**T2.10 (PR-2): `current` gains `printer_stages_seen`.** The plan names the field for the
progress report only, but PR-10 draws another user's card from `current` alone with the same
track, so the ticks need it there too. `waiting_for` goes from the progress report with
`waiting_label`: the connector stops sending it in T9.1b and the relay's reading has no such
field. The other way, a second request for another user's card, is a request the plan does
not have.

**T2.10 (PR-2): the print stop's answers, in order, and its repeats.** After the front
server's `400`: `429`, `404 front.delivery_unknown` (neither a watch's id nor a delivery job
of the group), `delivery.already_finished`, `delivery.nothing_printing`,
`delivery.not_started`, `delivery.print_stop_unavailable`, then `202`. A press while a print
stop of the same print is `asked`, `given` or `sent` answers `202` with that one and is still
counted in the limit of changes. A store that fails is `503 front.state_bucket_unreachable`,
as every relay call's. `print_stop.error` is non-null only with `lapsed` and `not_stopped`,
both `retryable` true, since a second press is a new print stop. When the print ends,
`print_stop` is gone; it is on no final report.

**T2.10 (PR-2): each example holds its own pull request's fields and no later one's,** as
T2.8 did for the records. So `printer-waiting-for-person.json` (PR-9) has no `print`,
`stop_offered` or `print_stop`, and its `at_the_printer` lacks "press Stop print", since no
connector can stop a print before PR-11; its print is the viewer's own (`you` true) so that
its `delivery` is the same before and after PR-10 gives the id to every user.
`printer-printing-anothers.json` is moved twice: PR-9's copy has `delivery` null and
`last_print` without `stopped_by` and `printer_fault`. A `| Example | Keys |` row holds each
example that carries the printer object or a progress report, so the check fails when
`printer-print-stop-lapsed.json` loses its `error`.

**T2.10 (PR-2): the fault's code is shown in groups of four joined by hyphens**
(`0500-8061`, `0300-1200-0002-0001`), the form the spec quotes. The waiting example takes the
one fault seen at the H2S, at the start of a print, so its figures are not yet this print's
and show the "not known yet" case; the failed example's code has no message, the code-alone
case.

**T2.10 review (PR-2): a cancelling code is the sign of a stop, not a fault,** so a stopped
print's `printer_fault` is `null`, on its final report and in `last_print`. The examples of
T2.8 and T2.10 already said so, and the card of a stopped print says who stopped it, never
the printer's sentence "The task was canceled." The other way, the code carried in
`printer_fault`, would have the card quote the printer for a stop a person chose. The same
review gave the examples of PR-10, PR-13 and PR-14 that T2.9 wrote the PR-10 fields
(`printer_fault` `null` on the two final reports that ended before the print; `stopped_by`,
`printer_fault` and a delivery job's id in `last_print`) and a Keys row each, rather than
narrowing the rule that every final report carries `printer_fault`: one rule with no
exception is the simpler thing for the builders of PR-10 and PR-14.

**T2.12 (PR-2): the standing check passes over the mockup's folder,** `docs/mockups/print-wizard/`,
as it does the dated records. The check found the old name once outside the words tests, in
the mockup's [DECISIONS.md](../../mockups/print-wizard/DECISIONS.md) (an old error code), and
[CLAUDE.md](../../../CLAUDE.md) says the mockup is never
edited. The other way, renaming the code there, would edit the reference the wizard is held
to. The one other finding, a docstring in `slice/src/penguin_slice/jobs.py` that called the
sweeper's thread by the old name, now says "a background thread (Python's thread flag set)".

**T2.12 (PR-2): the passed-over files are the scripts and words tests that spell the old name,**
each named in the script: `check_no_old_name.py` itself, `check_user_words.py`,
`check_to_be_built.py`, `delivery/tests/test_words.py`, `front/tests/test_words.py`,
`wizard/tests/user-words.test.js` and `delivery/relay/tests/records_before_the_rename.py`. A
whole file is passed over rather than a marked line: the list stays short, and the files are
the ones whose purpose is to look for the word. The other way, a marker comment on each
allowed line, would be finer but spreads the rule over seven files. Two test files that
spelled the old name once each, not being words tests, no longer spell it and are searched:
`delivery/tests/test_secret_guard.py` plants a sentence built from `OLD_CONNECTOR_KEY` of
`records_before_the_rename.py`, and `delivery/relay/tests/test_relay_service.py` matches the
relay's sentences against `NOT_THE_CONNECTORS_WORDS` (through `tests/secret_guard.py`) and
"beside a printer" and "shop network", as whole words, in place of the plain lowercase phrases
the T2.2 entry above describes. Python's thread flag is found in the parsed code of a `.py`
file, in two forms only: the keyword argument `daemon=True` or `False` of a call to `Thread`
or `Timer`, and the attribute `.daemon` of a receiver named `thread`, `self` or `deadline`
(the slice service's timer and a fake timer in its tests). Every legitimate use in the tree is
one of these, so a parameter (`def run(daemon=False)`), a field of another receiver
(`if job.daemon:`), a keyword of another call, a string, a comment, a module path and a field
read in JavaScript are all refused; the self-test plants each. A file that does not parse has
no exemption. The other way, taking the flag's form out of any line by a pattern, passed every
one of those leftovers in a `.py` file.

**T2.12 (PR-2): every fast suite runs the standing check, the wizard's included.** The slice
service's, printer delivery's and the front server's suites run it beside
`check_user_words.py`. The wizard's suite runs no contract script in pytest, so a new file,
`wizard/tests/python/test_no_old_name.py`, runs the check and its self-test in its tools'
tests, as the task's "so every fast suite runs it" asks. The other way, only where
`check_user_words.py` runs, would leave the wizard's suite blind to it. A binary file (a NUL in
its first 8,000 bytes, git's own rule) has its path checked and its bytes not.

**PR-2's whole-diff sweep: where the connector's computer is still said to be beside the
printer, and what is left.** [The plan](../penguin-slicer-plan.md)'s Terms defined the
connector's computer as "the computer next to the printer, on the printer's network"; it now
gives the design's definition (the computer the connector runs on, anywhere that reaches the
printer over the network). [The guide for the owner's review of the printer work](../../printer-review-guide.md)
quoted two sentences the wizard no longer shows and defined the same term the old way; its
definitions and those two quotations now follow the wizard, and its table of past decisions
(the rows on the nine stage labels and on the connector's new name) is left as the record it
is. Three comments in tests and the joined suite's helper that said "a computer beside a
printer" are reworded. Left as they are, on purpose:
[the walk for the session at the H2S](../../guides/session-at-the-h2s.md), which quotes the old
sentences and which PR-3 marks superseded and PR-15 rewrites (T15.1); and
[the owner's phase 2 review feedback](../../phase-2-review-feedback.md) and
[the guide to it](../../phase-2-feedback-review-guide.md), records of a review that quote what
the page said then. The other way, rewording the walk here, would edit a document two later
pull requests already own.

**T3.1 (PR-3): a name "the relay does not know" is a name not in `abilities.RELAYS`, and the
connector's list is kept where the relay already keeps what it heard.** `abilities.parse` keeps
only the names the relay itself lists, so a connector that lists `fault_codes` before the relay
builds it is read as not listing it, and `connector_can` can only say yes to a name both sides
have. The list lives in `_Heard`, in memory for each (group, connector), and each request heard
replaces it, so a connector put back to an older one is out of date at its next request. It is
read on every route that names a connector: the gate's four, telemetry with a token that
verifies, and the offer that collects the token; an offer that collects nothing and the fetch of
a sliced file name no paired connector, so nothing is kept from them. `connector_can` takes a
connector id alone, as the interface fixes it; should this process have heard one id under two
groups (an unpairing and a pairing elsewhere), its latest request counts. The other way, every
one of the contract's five names parsed from the start, would let a relay act on an ability it
has no code for.

**T3.1 (PR-3): two test files outside the task's list were changed so that the fast suite stays
green.** `delivery/relay/tests/service_fakes.py`'s `AGENT`, which every bench request carries,
now lists the relay's abilities, since the bench stands for a connector of the current version
and the contract examples it is held to show `outdated: false`; a test of a connector lacking an
ability sends its own headers. And `delivery/tests/test_versions_together.py`, in the fast suite,
read `RelaySettings().current_connector_version` at import and tested the oldest-version
refusal: its two refusal tests are removed here (T3.3 would remove them) and its remaining test
sends the abilities header for the current connector until T3.2 makes the connector send it.
T3.3 still renames the file and writes its tests. The other way, leaving them for T3.3, would
commit a fast suite that cannot collect. Printer delivery's details that describe the refusal
("Stopping" and its settings) are left for T3.15, which owns them; the contracts are corrected
in T3.1 itself (the next entry).

**T3.1 (PR-3) review: the contracts are corrected with the code, and `Relay.heard` takes the
abilities with no default.** No later task names
[the wizard and the front server](../../../contracts/wizard-front-server.md), and T3.15 only
moves rows out of "To be built", so leaving the contracts to later tasks would have left this
pull request describing a `403 outdated` answer and an `outdated` rule the code no longer has.
T3.1 therefore removes the `403 outdated` row, the refusal order's mention of it and the
sentence that telemetry is not refused for an outdated connector from
[the connector and the relay](../../../contracts/connector-relay.md), and rewrites the printer
object's `connector` row. `heard`'s `listed` lost its default because a caller that left it
out (telemetry, as the review showed) would wipe a connector's abilities silently until its
next sync; the other way, keeping the default and relying on the test alone, leaves the next
caller the same trap.

**T3.1 (PR-3) second review: printer delivery's details that describe the relay as built are
corrected in T3.1, and the connector's `VERSION` comment is T3.2's.** The settings list under
"The contract's Relay" loses the two version settings, the printer object's paragraph under
"The front server's requests" gives `_Heard` its `abilities` and the abilities rule for
`outdated`, and the files table under "Keys, limits, stopping and the log in phase 5" loses the
`RelaySettings.oldest_connector_version` row and, in `connector_app.py`'s row, the version step
of the gate and `outdated_refused`; T3.15 named none of these three places, so they would have
outlived the pull request. "Stopping" and its sentence on telemetry stay T3.15's, as the T3.1
entry above says; `Outdated` stays in the files table until T3.2. T3.1 does not touch the
connector, so the comment on `VERSION` in `delivery/connector/penguin_delivery_connector/__init__.py`,
which still names `RelaySettings.current_connector_version`, is for T3.2 to rewrite as "the
connector's version, sent in its User-Agent and kept for display; it decides nothing (abilities
do)"; T3.2's Files list in [the PR-3 tasks](03-printer-messages.md) now names that file. The other way, leaving all of it to
T3.15, would rely on a task whose list does not name these places.

**T3.2 (PR-3): the connector reads the relay's list from every answer, whatever its status, and
keeps only names of its own.** `RelayClient._request`, the one place every request passes,
writes the header and reads the answer's, so the seven routes cannot differ; a `404`, a `429`
or a proxy's `502` with no header replaces the list with none until the next answer, which only
holds back a new thing for one exchange. `abilities.parse` on the connector drops a name not in
`abilities.OURS`, as the relay's drops a name not in `abilities.RELAYS`, so `relay_can` says yes
only to a name both sides have code for. The other ways were to read only the relay's own JSON
answers, which needs a rule for telling them from a proxy's that the header itself already
gives, and to keep every name the relay lists, which lets a later name be asked about before
the connector has code for it.

**T3.2 (PR-3): three files outside the task's list were changed so that the fast suite
collects.** `connector/tests/test_connector_closing_branches.py` imported `Outdated` and tested
an offer answered `outdated`; that test is removed with the class. `delivery/tests/previous_connector.py`
(T3.3's) caught `Outdated` in an override of `_check`; the override is gone and the client
drops the abilities header, since the previous version sent none, so the deploy tests keep
standing for a connector that lists no abilities. T3.3 still renames it `NoAbilitiesClient`.
`delivery/README-details.md`'s "Running the connector" gains the connector's side of
abilities and its files table loses `Outdated`; the "Stopping" text, which still describes the
connector naming an `outdated` refusal and `PreviousVersionClient` reading it, stays T3.15's,
as the T3.1 entries say.

**T3.3 (PR-3): the client that lists no abilities is the client as built without the header,
and its module is renamed with it.** `NoAbilitiesClient` (in `delivery/tests/no_abilities_connector.py`,
renamed from `previous_connector.py` so the module and the class say one thing) sends every
request without `X-PenguinSlicer-Abilities` and answers no to `relay_can`; it reads every field
of every answer, `token` and `holds` included, and names this version in its `User-Agent`. It
stands for the connector a deploy of PR-3 leaves running, which reads those fields and has
this version's number; the 1.0.0 client that kept only `job` stood for a connector the rename
already retired. So the keys test of that client now shows that a connector listing no
abilities is given the new token like any other, rather than that it keeps its old one. The
other way, keeping the 1.0.0 reading under the new name, would test a connector that cannot
exist against this relay. With the files renamed, printer delivery's details under "Stopping"
were rewritten here ("An installed connector keeps working", "Connector versions and
abilities" and their tests), since they named the two files and described the removed
refusal; T3.15's "Stopping (versions)" item is therefore done, and its guide's "Connector
versions" is still T3.15's. The contract's Abilities row moved into "Every request", and
"To be built" keeps one row for the four names still to come, each with its pull request.

**T3.4 (PR-3): an entry's size is its compact JSON in UTF-8, and an entry over 262,144 bytes
is a `400`.** The relay measures each printer message (and the `reports` part, and the
bytes toward the day's ceiling) as `json.dumps(entry, separators=(',', ':'),
ensure_ascii=False)` in UTF-8, the smallest of the usual ways to serialise it, so an entry
the connector measured within the limit by any of them is never refused here and no
request is refused for ever. The other way was to drop an oversize entry and move the
mark, which would hide a broken connector.

**T3.4 (PR-3): the day's ceiling says itself as the reports' does.** Printer messages past
`telemetry_printer_message_day_bytes` are counted under the scope `printer_messages` and
written in the one `telemetry_day_full` line (`connector`, `scope`, `count`, `day`) when the
UTC day is out, like the reports' day; the other way was a line at the first drop, the same
day, with a count not yet known. `printer_messages_through` is in the answer only when the
request carried the list, so a connector without the ability is answered as today.
`RelaySettings.printer_messages` (T3.5's) was added here, because T3.4's test of the setting
off needs it; T3.5 adds the sync answer and the front server's setting. The fixture's new
row `printer_messages_dropped` stands right after `reports_dropped` (level `warning`, sent
before pairing too, since a connector not yet paired holds and may drop): T3.7's table must
put it there.

**T3.5 (PR-3): the sync answer reads this request's abilities, and the as-built sync
examples gain `printer_messages`.** The relay writes `printer_messages` into the sync answer
in `connector_app.py` (where the answer is built, not `service.py` as the plan says) when the
sync's own `X-PenguinSlicer-Abilities` header lists it, rather than asking
`Relay.connector_can`, which reads the same list a moment earlier and could, in one process
that heard a connector id under two groups, answer from the other. The examples
`sync-answer-idle.json` and `sync-answer-job.json` now carry `"printer_messages": true`, since
the contract test's connector lists every ability the relay does; the other way, stripping
the key in the test, would leave the example behind the answer. `PENGUIN_PRINTER_MESSAGES`
empty is read as unset (on), as the front server's other settings read an empty value.

**T3.6 (PR-3): `PrinterLink` takes a `wall_clock` beside `on_printer_message`.** The hook is
called with the wall clock's time, and `PrinterLink` had only a monotonic `clock`; `cmd_run`
passes it the same `wall` telemetry stamps reports with, and a test a fake. The other way,
reading `time.time()` inside the wrapper, is the wall-clock read the suite's guard forbids.
`FakeMqtt` (not `FakeBambuPrinter`, which has no MQTT client of its own) gains `delivers`,
going through paho's `on_message` as the library sets it, with the library's parse-then-merge.

**T3.7 (PR-3): the mark comes back on the relay client, not in `telemetry()`'s return.**
`RelayClient.telemetry` still returns `('accepted', accepted_through)`, and keeps the answer's
`printer_messages_through` in `RelayClient.printer_messages_through` (None for any other
outcome or a mark that is not an integer), the way `relays_abilities` keeps the last answer's
abilities; every existing caller and fake of the two-item return stays. The other way, a
third item, changes every fake and test of telemetry's answer for one number. The store
lives on `Telemetry.printer_messages` (the run loop reaches it there to hand it the sync's
word), so `RunLoop` gains no argument. `PrinterMessages.dropped()` gives one reason per call
and telemetry asks until it gives None, so `memory` and `too_large` are two reports, each
noted as soon as `due()` is asked. **The fixture is T3.4's:** the connector's table gains
`printer_messages_dropped` (`warning`, sent before pairing, `count`, `bytes`, `reason`; the
level and the before-pairing flag are this track's, the contract fixing neither), and until
the relay track's fixture is joined, `test_the_connectors_table_is_the_fixture_files_table`
reads the file with that row after `reports_dropped`; at the join the file's row decides,
and the two must agree on level, flag and place. `delivery/tests/test_telemetry_together.py`'s
interleaved test is not written here: it runs the real relay, which takes printer messages
only from T3.4, so it belongs to the join of the two tracks.

**T3.8 (PR-3): the documents that named the removed code were corrected with it.** Besides
the files the task names, `delivery/README-details.md` named `cmd_record`, the deleted
`test_session_walk_commands.py`, the home's `recordings/` and "Recording a real print" as
built; those four hunks were changed in this commit so the details file stays true of the
code. The session's own text ("What the session needs beyond `record`", "To be built") and
the guide are left to T3.15. The scenarios' README now says a real sequence comes from the
printer messages in the front server's log folder. The other way, leaving every document
to T3.15, keeps the details file false of the code between the two commits.

**T3.9 (PR-3): the log file is in `logs/` in the connector's home, and a write that fails
closes the handle.** `ConnectorHome.log_dir` is `<home>/logs`, beside the settings and the
downloads, so the five files stay together and apart from the settings. A write that fails
is counted and the handle closed, so the next line opens the file afresh rather than
trusting a broken handle; the other way, keeping the handle, could fail every line after a
disk that filled once. A line holding line breaks is written as one line. `_run` builds the
`LogFile` and wraps its `log` so every line `RunLoop`, `PrinterLink` and `PrinterWatch` say
goes to the screen as before and to the file; the file is closed when `run` ends. A test
that runs `cmd_run` without a `wall` now reads the wall clock (the log stamps its first
line), so `test_run_with_settings_that_hold_no_address_says_so_in_plain_words` is given
its fake clock as `wall`. A short paragraph "The log file" is added to
`delivery/README-details.md` beside the home's contents; the guide's text is T3.15's.

**T3.12 (PR-3): the simulated printer's `whole` sends the whole merged status, and `publish` stays beside `publish_message`.** The plan says `whole` is "as today, every message is the whole status", but today a step went out as only that step's keys. I made `whole` send the whole merged status, as the plan names it, since the library merges either way and no test reads otherwise; the other way, keeping today's step keys as a third mode, would test nothing the two named modes do not. `publish(document)` stays as the scenario's path (it applies `reports`) and `publish(raw=...)` goes through `publish_message`; the answer to a `pushall` is always the whole status, whatever `reports` says. `published` keeps dicts as their JSON read back, and bytes as sent; `python -m simulator` prints a dict as `json.dumps` and bytes decoded. An unknown `reports` value raises `ValueError` at construction. The simulator's own docstring still named `record`, removed in T3.8; it now points at the printer messages in the front server's log folder.

**T3.10 (PR-3): inside a printer message `access_code` is withheld in any case, the relay's
keys are not searched for, and `printed` is a positional flag.** The guard's other names
match in any case, so `ACCESS_CODE` is withheld too; a printer field of that name in
another case can only be the same secret. The relay's key forms are not searched for inside
`message`, since the contract says every other key and value is written as sent and a
search could rename a key; the relay's key cannot reach a printer. `write_as(component,
event, printed=True, /, **fields)` takes the flag before the fields, so a relay field named
`printed` stays a field. `printer_messages_kept` (`count`, `bytes`, the kept lines' own
bytes) is made by the log's minute file itself, as its first line, beside
`log_lines_dropped`, and is not written in a minute that kept none. The other ways: an
exact-case match (a printer's `Access_Code` would reach the file), a keyword `printed`
(a field of that name would be taken as the flag and its line lost), or the count kept by
`relay_log` with a timer of its own.

**T3.11 (PR-3): the log folder's age is read from each file's name, the size counts only
the log's own files, and the newest is never removed.** `trim` takes a file's moment from
its name (the minute it was written, UTC), removing it at 90 days old or more, and accepts
only a name of the log's exact form that names a real moment (lowercase hex; no month 13 or
30 February). A file of another name is neither removed nor counted toward the 5 GB, so a
large foreign file cannot make the log remove its own lines. The newest log file is kept
even when it alone passes the size. A file whose removal failed still counts toward the
size. The application turns the trim on when the log bucket is a `FolderBucket`. The other
ways: the file's modification time (changed by any copy of the folder), counting every
file toward the size (a stranger's file would empty the log), or a setting naming the
bucket's form (one more thing to set wrong).

**T3.13, the tool that reads the printer messages in a log folder.** An hour is marked idle when the printer's last known `print.gcode_state`, carried forward from earlier messages of the same connector, was `IDLE` or `FINISH` at every message in that hour; an hour whose state is not yet known is not idle. Most printer messages are changes that carry no `gcode_state`, so reading only the states an hour itself carries would mark almost no hour at all. The fields whose values are listed are a table in the script (`WATCHED`), to be corrected as the printer is seen. Times are the connector's `connector_time`, when the message was heard, not the line's `time`, when it was written. The secret search also looks in every key and value as parsed, so a code escaped in JSON is found. The other ways: only the states an hour carries (almost every hour unmarked), or the front server's `time` (hours shifted by any delay in the telemetry).

**PR-3, the join of the three tracks: the two halves met without a change to either's
code.** The connector's table test reads the fixture file as it stands (the row the two
tracks each wrote agreed in level, flag and place). The interleaved test of
`delivery/tests/test_telemetry_together.py`, left to the join, is written against the real
relay with `telemetry_requests_per_minute` set to 2 so that a `429` falls in the middle
(at the real 12 an honest connector never meets one), and its payload that is not an
object is JSON text in quotes, since the fake of the printer library, like the library,
raises on bytes that are not JSON and the test's link has to set paho's
`suppress_exceptions` itself as `PrinterLink` does on the real client. The front server
gained a test through the real relay of a request near 1,048,576 bytes
(`test_real_relay.py`), the track's own having run against the stand-in. The other way,
trusting each track's fake, would have left the seam tested only by the joined suite.

**T3.14: the joined tests read the log folder after the stop, and compare with the last
messages the simulated printer printed.** The front server prints no printer message, so
no test can wait on one; each test waits on what is printed (the telemetry request's
`printer_messages_through`, the print's last message on the simulated printer's screen),
stops the connector, whose last request carries what waits, then the front server, and
reads the folder. `pair` connects to the printer before `run` does and is sent messages of
its own, which the simulated printer prints in rounds, so where `run`'s first message
stands in the printed list cannot be told from the list alone: the comparison is of the
kept messages, `seq` from 1 with no gap, with the last as many the simulated printer
printed, and the first kept must hold the whole report. The other way, a mark in the
printed list before `run` starts, races the round that prints `pair`'s last message. The
restart test first waits until the first process has taken some, since at telemetry's ten
seconds a print can reach "printing" before any were sent. A new scenario,
`changes_only` (the whole print with `reports` `changes`), serves the test of the whole
report; the front server's fixture takes `@pytest.mark.front_env`. In `test_printer.py`
`connectors_lines` now gives the telemetry reports only and `printer_messages_of` the
printer messages.

**T3.15: what the documents say, and what is left.** The contract's rows of PR-3 are in
the body of the two contracts and their three examples under `examples/`; the sync
answer's `printer_messages` is shown by the as-built `sync-answer-idle.json`, and
`sync-answer-remove.json` stays under `to-be-built/` for PR-12. The relay's two lines
`printer_messages_refused` and the day's `telemetry_day_full` with scope
`printer_messages` are written into the relay and its caller's contract, which named
neither. The spec is not edited: its rows "The record command", "Telemetry's limits", "The
log on one machine" and "What tells the relay what a connector can do" are made true in
the guides. Left for later batches: the measured bytes of an idle and a printing hour
beside the 5 GB (they need the owner's first log folder; the front server's details say
where they go); `docs/guides/session-at-the-h2s.md`, marked superseded at its top and
replaced by PR-15; `docs/printer-review-guide.md`, a dated guide that still names the
record command, left as the record it is; the text of
`delivery/README-details.md` under "Before trusting it at the H2S", reworded only where it
named the removed command, its checklist to be read against the plan's list by PR-15; and
the pull request's description, which tells the owner what to do after the deploy and
names the one choice that is the owner's here (what the log withholds inside a printer
message), written when the pull request is opened.

**PR-3 review fixes: printer messages that cannot travel as objects go as bytes; drops said
per request; the log file mode 600; the web server's bound left as it is.** A message the
relay cannot read back or the log cannot write whole (a number past a double's range such as
`1e999`, which `requests` refuses to serialise and would have stopped every later request;
or nesting deeper than 63 levels, which the log cut to a note and which, deeper still, the
access-code walk lost uncounted) now travels as `raw_base64`, whole, the contract's row
widened to say so: the connector measures depth without recursion, so no depth loses a
message. The other way, cutting at the front server and saying so in the contract, breaks
"written as sent". The store's drops are said only when a request is about to go, `due`
asking `has_dropped` without taking them, so a full store over a long silence makes one report
per reason per request, not one a second that pushed the silence's own reports out; the other
way, a rate limit on the report, adds a clock for no gain. The access code as a number is
replaced as a float too (`12345678.0`, `1.2345678e7`). The connector's log file holds the
pairing code's screen lines, so its files are made mode 600 and its folder 700, as the code's
own file is, rather than keeping the code off the file, which would make the file disagree
with the screen it records. Deferred: a bound of the relay's own paths at the web server
(refusing a stated length over 1,048,576 under `/printer/` before the body is read). It
needs a change to waitress's parser by path, the bound was so before this batch, and no
connector meets it; the front server's details now say plainly that the web server takes in
up to 7,864,320 bytes of any request before the relay's limits apply, and the stale comment
in `server.large_body_refusal` is corrected.

**T4.1 (PR-4): a redirect is a `RelayError` of its own, backed off from like any other
failure; the address's scheme is read in any case.** `RelayRedirected` is a plain failure:
the loop waits and asks again, since a redirect may be a proxy's passing state as readily as
a wrong address, and its line says to check PenguinSlicer's address. The other way, a final
refusal that stops the connector, would end a connector for good on one misconfigured
answer. `HTTPS://` is the same scheme as `https://` (URL schemes have no case), so the strict
form takes either; the other way refuses an address a person may paste.

**T4.3 (PR-4): any name of other characters than letters, digits, dots, hyphens and
underscores is quoted, not only one with a space or a parenthesis.** Quoting is harmless where
it is not needed and covers `&`, `;` or a letter outside ASCII, which a shell would otherwise
read; the five characters no quoting carries, and anything not printable, still give
`connector.py` and "(rename this file to connector.py first)". The other way, quoting only
the two the plan names, leaves `connector&1.py` broken in `cmd.exe`. The entry passes the
address, the home, the commands and the fetch to `__main__.main` as keyword arguments, and
the tests pass the clock, the sleep and the screen the same way (`**given`), since the
fast suite may read no real clock. `pair --fresh` offers its former token only when the
settings' address is the one it is given, so that a token is never pointed at another
server, which the plan's rule 41 asks of `run` but `--fresh` would have broken.
`connector_started`'s three new fields are added on the relay's side of telemetry's table
too (`relay/penguin_delivery_relay/telemetry.py`, and the shared fixture `events.json`), since
a field the relay's table lacks is counted unknown and dropped, and the fields are there to
reach the log; the other way leaves them to a later pull request with nothing kept meanwhile.
Under `python -m` none of the three is sent (no fetch happened; no wheel was packed). Moving
`printer.py`'s `import bambulabs_api` to the top, as the plan asks, replaced the test that held
it inside a function (it now holds it at the top); every machine that runs the connector has
the library, since it is a pin.

**T4.4 (PR-4): `code_of` hashes each name and its bytes with their lengths, and the wheel's
`dist-info` comes last.** Lengths keep two different sets of files from hashing alike by a
name running into the bytes. The `dist-info` after the package, `RECORD` last, is the order
the wheel format recommends, and plain sorting would put it first (`-` sorts before `/`).
A `pyproject.toml` naming another version than 1.1.0 is `ConnectorUnusable` rather than a
wheel whose file name would lie; the other way hands out a wheel `uv` refuses.

**T4.7 (PR-4): `RunLoop` keeps its `exchange_interval` argument for the loop's own tests;
only `run`'s option went.** The joined test of a code typed across a restart holds the
connector up (`hold_up`, `let_go`) instead of relying on thirty seconds between offers. The
story of one connector in telemetry (`tests/test_telemetry_together.py`) lets telemetry's
second request go before the code is typed, since at six seconds the token now comes before
it and the story's point, two refused connections reported before pairing, would otherwise
no longer be what it shows; the other way, asserting them verified, changes what the test is
about.

**T4.6 (PR-4): the address placeholder stands inside double quotes, twice, and is replaced
by the address as it is.** `connector.py` needs the address in its metadata block (a TOML
string, the wheel's URL) and in Python (`ADDRESS = "…"`, handed to the entry). Both places
are inside double quotes, so the front server writes the address's own characters there;
T4.5's "written with `json.dumps`" holds because an address of the strict form has no quote
and no backslash, so `json.dumps(address)` is the address in quotes, and the front server
must write it without the quotes (a test in `test_connector_file.py` holds the placeholder
inside quotes). The other way, one placeholder read by Python from its own metadata block,
puts a TOML parser into the frozen file for no gain.

**T4.6 (PR-4): Ctrl-C during the fetch stops the file; it does not run the old copy.** The
plan's step 3 lists Ctrl-C with the failures that write the fallback line and go on, then
says Ctrl-C ends with status 130 and no traceback. A person who presses Ctrl-C while the
code is fetched means to stop, so the file returns 130, writes nothing (the fallback line
would say a copy is running when none is) and imports nothing; Ctrl-C while the code is
loaded is the same. The other way, writing the line and running the old copy, starts a
connector the person tried to stop. Also beyond the plan: when the fetch failed and no copy
is on the computer (the import fails), a second dated line says so, naming the address and
the package index, then `uv`'s lines, status 1, never a traceback.

**T4.9 (PR-4): the folder standing for the package index is made in the test's own folder,
not kept under `tests/uv/index/`.** The test fills and removes it, so a folder in the
checkout would be written by the suite; the toy's second dependency, `toyextra`, is in it
too, for the wheel that adds a dependency. The toy's wheel is packed by the relay's own
`pack_connector` with the real template, so the test also proves a hand-written wheel installs
with the real `uv`. First run, Fri 2026-12-04 with `uv` 0.8.14 on an aarch64 Linux machine:
8 passed in 8.2 s; without `--reinstall-package` the changed code and the added dependency are
not picked up (seen by mutation). The other way, a shared folder under the checkout, breaks
two suites run at once.

**T5.2 (PR-5): macOS's setting is named, and the rule on kinds of network is applied around
it.** The macOS sentence must name the setting a person opens, "Privacy & Security, Local
Network", which the words rule (no word before "network" but "its", "the", "a") would refuse;
the connector's tests take out that one proper name before applying the rule. The step's
own sentence for the ports says "on a network other than the printer's" where the design's
table says "on another network", which the same rule refuses. `/usr/bin/nc` is the one Unix
path allowed in the connector's source, run only in the `darwin` row. The other way, a
sentence that avoids the setting's name, leaves the person searching System Settings.

**T5.4 (PR-5): a step carries its detail and the system's finding, the check reads no clock
when it talks to the printer, and FTPS is written with the standard library.** `Step` has
two fields beyond the plan's four: `detail`, the failure in one line for the screen (never
sent; the access code is taken out), and `finding`, the system's `Finding` when `system`
failed. When the ports fail and the system finds nothing, `system` is `ok` (it was asked);
`the_failure` names `system` when it failed, else the first failed step. The real MQTT
pieces wait in turns of paho's loop (`POLL_S`), never on a clock, so that the suites'
guard on the wall clock holds when a suite runs the real check against the simulated
printer. The implicit FTPS of the file port is a small `ftplib` class in
`connection_check.py`, because only `printer.py` may import the printer library; paho,
pinned beside the library, is imported directly. The other way, the library's own
`ImplicitFTP_TLS`, breaks the rule that a change in the library is absorbed in `printer.py`.

**T5.5 (PR-5): the first two steps run when an address is typed; `status` checks instead of
connecting.** The design says `pair` says what is in the way "before asking for an address";
the system's evidence needs an address and a port, so `pair` asks for the address and runs
the first two steps on it before any other question, as the plan says, and stops there with
that step's sentence when they fail. A first two steps that pass send no report: the whole
check reports, when it runs. `status` no longer connects through the printer link at all:
the whole check is the printer's test there, so its line names no printer state. When every
step passes and the printer link still heard nothing in `pair`, the screen says so in a
sentence of its own. The reports go through a wrapper of the relay client that has no token,
so no report of `pair` or `status` is ever proven. The connector's `connection_checked` row
needs the shared fixture to list it (the table test), and so the relay's table too; this
track wrote the row as the contract gives it (level `warning`, as its example; after
`printer_messages_dropped`), the same row T5.3 builds, to agree at the join. The other way,
leaving the connector's table without the row until the join, drops every report the check
makes.

**T6.1 (PR-6): a note's own fields are at most eight, each a text, a number or a yes or no,
and both tables say so.** The contract gives the event `note` as "`kind` (a word) and that
line's cleaned fields". Both tables now hold a row `note` with `kind` alone and a mark that
the event carries fields of its own: the connector keeps the first eight whose name is a
word and whose value is a text, a number or a yes or no, cleaned as every field is; the
relay keeps the same, with `delivery` held to a delivery job's id, and counts the rest
unknown. A kind that is not a word travels as `other` (the relay drops it). The line's text
never travels. The other way, a free object of fields, lets a note carry anything into the
log folder and past the report's 2,048 bytes.

**T6.1, T6.2 (PR-6): `Telling.note` takes its kind and text positionally, the watches take
the Telling, and the run loop's `log` is the test's log file.** The `error` event has a field
named `kind`, so `note(kind, text, /, **fields)`. `RelayWatch` and `PrinterWatch` take the
Telling in place of telemetry (it holds the telemetry), since each says one line when its
condition begins and one when it ends; `telemetry.py` does not import `telling.py`.
`RunLoop` takes `telling=`; without one (only a test) it makes one with no screen whose log
file hands each line's text to `log`, so that a test reading `log` still sees every line,
the screen's and the notes'. Every `telemetry.note` the run loop made before is now a note
with a line of the log file (the event and its short fields). The other way, a second path
for the old `log`, would leave lines the guard and the server never see.

**T6.2 (PR-6): which lines stay on the screen, and how the server's silence is measured.**
On the screen: started (the address and the printer's name, else its model, else its
address), the pairing code, paired, unpaired (once; the ten-minute reminder that the
connector is not paired is a note), the token refused after a key replacement (the person
must act), PenguinSlicer and the printer not answering (one line at the first failure, one at
the answer, with how long it lasted, measured on the wall clock the screen dates its lines
with), a print arrived, a delivery job that ended unacknowledged as started ("The print could
not be sent to the printer:" and the step, by its code; `FAILED_STEP_WORDS` has a word for
every code the connector sends, `delivery.filament_source_empty_at_start` among them though
PR-14 builds it), a print of its own started and how it ended, errors of `run`'s settings,
and stopping. Telemetry's own requests count toward the silence, as they counted toward
`relay_unreachable`, so a server that answers telemetry ends the silence. Each try now makes
a note, so tests that held the server unreachable for the syncs alone also hold it so for
telemetry. The other way, a silence of the syncs alone, would say the server is away while
it answers.

**T6.4 (PR-6): "a file's name" on the screen is a print's file.** The guard's scan of the
screen's lines refuses a route (`/printer/`, `/connector/`, `/download/`, the served
`/connector.py`), a delivery job's id, and a name ending `.gcode`, `.3mf` or `.part`. The
settings' paths that `run`'s own errors name stay: they tell the person where to look, and
they are no delivery's. The other way, refusing every path, would leave those errors unable
to say which settings they mean.

**T6.3 (PR-6): a print is "ours" by its name, and an idle printer after going is lost
sight.** `PrintSighting` counts a print as this connector's when its name carries a delivery
job's id as the connector writes it, so a restarted connector says how a print it sent
before the restart ended. A watch ends as "finished" on `finished` and as "ended at the
printer" on `error` under the same name; `idle`, another name, a picture not whole or not
fresh, or a reconnection (which makes such pictures) breaks it as "lost sight". Every watch,
ours or not, is a note. It is fed the picture the main loop's sync takes at each tick of a
paired connector, before the sync decides whether to post. The other way, a set of names this process sent, says
nothing after a restart.

**T5.1 (PR-5): how the simulated printer fails each step.** A port that does not listen is
held bound and never listened on, so a connection is refused at once and no other program
takes the port meanwhile; the other way, closing it, lets another program answer there.
`tls: fail` offers only ciphers no client offers, so the handshake ends in the printer's own
`handshake_failure` alert on both ports; the other way, answering with bytes that are not
TLS, can turn into a reset (the client's hello left unread at the close), which reads as a
dropped connection rather than a failed handshake. A subscription under another serial is
answered (SUBACK) and then hears nothing, and a command under another serial, `pushall`
included, is not answered; what the H2S does with such a subscription is not known, and
silence is what the check's step "the first printer message" is for. Unknown values of
`listen`, `tls` and `file_login` are a `ValueError` at construction, as `reports` is.

**T7.1 (PR-7): `after_s` is the seconds since the message before it, and `{subtask}` before a
start names the last file received.** The plan gives `after_s` no origin. I took it relative
to the message before in the same list (the first of `messages_before_start` from the
simulated printer's start, the first of `messages_after_start` from the start command), since
that is what playing at the printer's pace needs; the other way, seconds from the list's
start, is as easy for the command that cuts the log (T7.2), which must write the same. The
first of `messages_after_start` is sent at once on the start, as a `print` list's first is,
and is the printer's answer; `--as-recorded` waits only for the ones after. Before a start,
`{subtask}` and `{file}` name the last file the printer received, or are empty, since no file
has been started; the other way, refusing them there, would refuse a log that shows the
upload's name before the start. `source` is required in each scenario's own file rather than
through its `base`, so that a fault made up on top of a sequence from the log says it is
invented; `print` and `messages_after_start` together are refused. The default serial became
`0930SIM00000001`, and the front server's details' hand-run walk says so.

**T4.2 (PR-4): the relay's HTTPS refusal goes whole, with the front server's half of
`RelaySettings.dev`, and the keys test follows the design.** The plan lists the relay's and
the front server's files; the field cannot leave the relay while the front server passes it,
so the relay track removed `dev=` from `front/src/penguin_front/relaying.py`, its stand-in
(`front/tests/relay_fake.py`) and the front tests, each a small hunk. The development
identity's warning loses its plain-HTTP clause rather than being reworded, since plain HTTP
no longer depends on it. A fifth test asserted the refusal and the plan's list missed it:
`test_relay_keys.py::test_the_hosted_relay_hands_the_new_token_only_over_https`. It is a
security test, but what it held (no token over plain HTTP) is exactly what the approved
design gives up ("A plain connection"), so it became
`test_the_relay_hands_the_new_token_over_the_connection_the_connector_chose`, over HTTPS and
plain HTTP, still asserting that a token under the previous key is answered with a new one.
The other way, keeping the refusal for a token renewal alone, would break "any address" at
the first key replacement. The connector's `ConnectorConfig.dev` and `--dev` are T4.1's and
were left alone; `link_faults.py`, `together/caller.py` and `test_telemetry_together.py` lost
only `dev=True` on `RelaySettings`.

**T5.3 (PR-5): `connection_checked` is a warning in both tables, its words checked by the
relay.** One level per event, as for every other; the contract's example carries `warning`,
so a step that passed is written at that level too. The relay checks `step`, `outcome`,
`system` and `command` against the contract's words (a word out of `system`'s set is written
`other`, the only set that has it; a word out of the others drops the field) and takes
`reason` as a plain text, since the contract fixes it only as "a word" and T5.4 has not named
its reasons. The other way, a fixed set of reasons now, would drop the field for every reason
T5.4 adds. The event sits after `printer_messages_dropped`, among the events a connector with
no token may send.

**T4.5: the address goes in as the inside of a JSON string; the front server holds its own
placeholder; the real package borrows the stand-in's packing until the join.** The template's
placeholder stands inside string literals (the PEP 723 block's TOML string and, per T4.6, a
Python string), so the front server writes `json.dumps(address)[1:-1]`; the strict form
admits no character that needs escaping, so this is the address itself. The front server
names `__PENGUINSLICER_ADDRESS__` itself and refuses a packing whose template lacks it,
since the contract fixes `pack_connector`, `ConnectorFiles` and `ConnectorUnusable` but not
the placeholder as an export. Every application of the fast suite gets a stand-in connector
folder, and while `penguin_delivery_relay` has no `pack_connector` (T4.4 is built in another
tree) a fixture in `front/tests/conftest.py` lends it the stand-in's for the test; after the
join it does nothing and the real packing packs the stand-in folder. The two rows and the
section of the contract move into its body, the page's printer-request tests now count only
`/api/printer` paths, `PENGUIN_BASE_URL` with an unclosed bracket is now a `SettingError`
instead of an uncaught `ValueError`, and a refusal of `/connector.py` writes
`connector_py_refused` (its reason, never the `Host`). The other ways: `json.dumps` with its
quotes, which breaks a template whose placeholder is already quoted; reading the placeholder
from the relay package, a name the contract does not fix; or routing the two paths outside
the web framework, as the relay's are, which would keep them out of the contract's table.

**T7.2 (PR-7): where the cut takes what the log does not hold.** The printer's serial
number is in no log line, so `scenario-from-log` takes it from `SERIAL=` or else from
`printer_serial` in the connector's settings file, and stops naming both when neither is
given. `after_s` is the seconds since the message before it in the same list (the first
after the start: since `start_sent`), which is what a player that waits before each
message needs. The uploaded file is the first `subtask_name` after the start; every other
print's name, and every name in a stretch with no start, is `{other}`. Two `start_sent`
reports in the stretch stop it. A message that is not JSON cannot be a scenario's message,
so it is left out and said so (its bytes are still searched for the access code). The H2S
is believed to give its address as a number under `ip`, low byte first, so that key is
replaced by 192.0.2.1 written the same way; dotted text with a leading zero, such as a
firmware version, is not an address. Each of these is a table at the top of the script.
The written scenario carries `"idle": {}`, since today's simulator requires the key. The
test that it loads and plays builds the simulated printer without starting it and plays
each message through its own `_fill` and `publish_message`, as T7.1's form says, since
T7.1's player is built in another tree. The other ways: an invented variable for the
serial; `after_s` counted from the list's start; failing on a message that is not JSON.

**T4.8 (PR-4): the page's asking every second ends only on a printer it can read.** The
thirty seconds count from the pairing's success in the tab (`quickly()` in
`wizard/src/printer.js`), and the asking every second ends at the first answer whose
`state` is other than `not_heard_from`, at a change of group, or at the thirty seconds; an
answer that holds no printer the page can show (a refusal, or a body it cannot read) shows
the grey dot as before and does not end it, since the connector has not been seen to report.
The other way was to end it at any answer that is not `not_heard_from`, which would let one
failed ask send the tab back to every ten seconds while the connector is about to report.

**The join of PR-4 to PR-7: the bridge goes, the example follows the code.** The front
track's fixture that lent the stand-in's packing to the real relay package is removed, and a
front test packs the checkout's real `delivery/connector/` with the real relay and serves it
(`test_the_real_relay_packs_the_checkouts_connector_and_both_files_agree`); the stand-in
folder of `make_connector` already met the real packing. The two tracks wrote the shared
fixture's `connection_checked` row with different `reason`s; the connector's (`access_code`,
what a refused login sends) is kept, and the contract's example, moved to the as-built
examples, is changed from `refused` to match, since an as-built example is taken from what
the code sends; a new contract test holds it to both halves. The other way was the
example's word, which no refused login produces.

**T4.10, T5.6, T6.5: the joined suite waits on the connector's log file by inotify, and
`test-connector-file` stands outside `test`.** A line of the log file is an event another
process writes; `joined/file_changes.py` wakes the waiter at each change of the file (or of
its folder being made) through Linux's inotify, read with `select` behind the backstop, so no
test polls or sleeps. The joined suite is Linux-only already (`/proc`, `prlimit`); the other
way, a short poll of the file, is a wait on a duration. The three tests that run
`connector.py` with the real `uv` are marked `connector_file` and run by `make -C together
test-connector-file` only, since they need the package index (or `uv`'s cache); `make -C
together test` deselects the marker, and the one test that needs neither, the refusal by a
front server not told its address, stays in `test`. A fetched connector is stopped by
`SIGINT` to its process group, so `uv` and the connector both hear it, as at a terminal. The
changed-code test changes the `--help` description in a scratch copy of the connector's
folder, the cheapest screen line that every start shows; the other way, a line of `run`,
needs a pairing for each start. First run Fri 2026-12-04, `uv` 0.8.14, the index reached
and the cache warm: 3 passed in 17 s. T5.6's simulated check runs the real six steps through
`status` against the simulated printer, each failed on purpose, with the wait for the first
message given as one second (the simulated printer answers at once or never); a printer that
takes the login and sends nothing is the whole print's scenario with `pushall` `ignore`.

**The join: small fixes found by the hand run, and what the documents keep.** By hand, with
`uv` 0.8.14 on an aarch64 Linux machine and a front server on a port the system picked,
`connector.py` downloaded with `curl`, ran its `--help` and its `pair` to the simulated
printer's pairing code. Its screen said "Connected to the printer  (0930SIM00000001)." with
two spaces when the printer named nothing; that is fixed with a test. The simulated printer's
hint still named `python -m … --backend`; it now names `uv run connector.py pair
--printer-ports …`. The backquoted run command at the end of `pair` is the connector track's
tested choice and is kept. The guide page uses "directory" where it means a folder, since the
wizard's words test (which reads the page) refuses "folder"; the other way, loosening that
test for the page, weakens a words test. The spec's "What this changes" rows of PR-4 to PR-7
are carried out in the living documents and the spec is not edited, as PR-3 did.
`docs/guides/session-at-the-h2s.md` (superseded) and `docs/printer-review-guide.md` (a dated
review guide) still show `pair --backend … --dev` and `pip install`; they are records and
are left as they are. Left for a later batch: the relay track's rewrite of
`test_the_hosted_relay_hands_the_new_token_only_over_https` into
`test_the_relay_hands_the_new_token_over_the_connection_the_connector_chose` (the design
gives up the refusal over plain HTTP; the owner is asked to confirm it in the pull request);
the one failure of `make -C delivery test-upstream` in four runs seen by the connector track
(`test_paired_sent_through_every_stage_to_a_finished_print`, cause not found); and the one
failure of `front/tests/test_server.py::test_a_body_larger_than_any_request_may_hold_is_refused_before_it_is_read`
seen by the front track, not reproduced in 120 runs.

**The independent review of PR-4 to PR-7: the connection check's holes, the login's blame,
and the waiting lines.** All three findings were real and are fixed with tests first. A
typed address the system's name lookup refuses (`192.168.1..5`, a `UnicodeError`) is the
`ports` failure with the reason `name`, and the system is not asked, since nothing on the
computer is in the way of a mistyped name; the other way, asking the system with a
`ValueError` it has no row for, would only ever find nothing. A `ValueError` from the first
message (a serial with `#` or `+`) is `first_message` failed, reason `other`, whose sentence
already says to check the serial. The login blames the access code only when the printer
answered with a code of `printer.ACCESS_REFUSED`, made public so that the connection check
and the printer link read one correctable table; any other failed answer is a
`ConnectionError` (`login_failure`), and a login that failed for any reason but the access
code has a sentence of its own under the login's same code
(`delivery.check_access_code`), so the six codes of the contract are unchanged; the other
way, a seventh code, changes the contract for a sentence. `run` waiting for its settings or
for a pairing says so once on the screen (again only when the reason changes) and sends its
reminders, with how long it has waited, to the log file as the note `waiting_for_settings`;
before the settings are read there is no telemetry, so the note reaches the log file only.
The existing test of the ten-minute rhythm now reads that rhythm in the log file; the other
way, `Telling.lasting`, needs an end line that a wait which ends by starting the connector
does not have.

**The batch joined with the tests' new design (pull requests 106 and 107): the offer's
interval is a setting the help does not show.** The design says an unpaired connector
offers its pairing code every six seconds with no option; the rule that no test waits on
real time needs that interval to be a setting. Decided by the owner: it is a setting,
`run --pairing-offer-seconds`, whose default is the six seconds (`EXCHANGE_INTERVAL`) and
which the help a person reads does not show, so every person's connector offers every six
seconds and the suites give a figure near zero. The same now holds for the connector's
other six intervals (`--tick-seconds`, `--sync-taking-seconds`, `--sync-printing-seconds`,
`--start-poll-seconds`, `--restart-jitter-seconds`, `--retry-seconds`): each keeps its
production default, and none is in the help, held by
`test_the_help_a_person_reads_shows_no_option_for_any_rhythm`; the other way, showing them
with the words "shorter only for tests", puts seven options a person must never use into
the one text a person reads. The page's asking every second after a pairing takes the
page's own interval when the front server's setting gives a shorter one
(`Math.min(PAIRED_POLL_S, pollS)` in the wizard's `printer.js`), so a joined run that asks
every 50 ms is not slowed to a second by a pairing; no new setting was needed. The relay's
settings keep no `dev` field (plain HTTP is always taken), with the fields the front server
may give (`held_wait_s`, `stale_after_s`, the counts a minute) as on `main`.

**The batch's joined tests under the rule "each behaviour once, at the lowest level".** Of
the tests the batch added to the joined suite, one is kept and the others are held by fast
tests that already existed. Kept:
`test_connector_py_downloaded_from_the_front_server_runs_with_the_real_uv_and_pairs`,
because only the real parts show that the wheel packed from the checkout holds everything
the connector needs and that the real `uv` takes the real front server's file and wheel
route; it stops at a paired connector, the print after it being the same code as the
connector's story test. Dropped, with the fast test that holds each: a `pair` failing at
the login read from the log folder (`test_a_wrong_access_code_fails_the_login` against the
simulated printer, the six reports in `test_connector_cli.py`, and the relay's
`test_a_connection_checked_report_without_a_token_is_kept`); the screen's one line for the
server's silence and one for its end
(`test_a_silence_of_the_server_is_one_line_at_its_start_and_one_at_its_end_however_many_tries`);
every screen line dated with no route, id or file name
(`test_every_screen_line_begins_with_a_date_and_a_time`,
`test_no_screen_line_holds_a_route_a_delivery_jobs_id_or_a_files_name`); `connector.py`
refused by a front server not told its address
(`test_connector_py_is_not_served_when_the_address_was_not_set`); the changed code picked
up after a restart and the copy run with the server stopped (the `uv` tests
`test_started_again_with_the_code_changed_it_prints_the_new_mark` and
`test_started_with_the_server_stopped_it_says_the_fallback_line_and_prints_the_last_mark`,
with the front server's `test_after_a_start_with_the_folder_changed_the_wheel_has_changed`).
The batch's edits to joined tests that `main` had already moved down went with them, and
with them the wait on the log file through inotify and the holding up of the connector with
`SIGSTOP`, which no test uses any more.

**The joined test of `connector.py` reaches nothing but loopback.** `uv` needs the
connector's five pinned dependencies. The other ways were the public package index (a test
that reaches outside the container, which the rule forbids) and `uv`'s own cache with the
network forbidden (it passes or fails by what the machine happens to have cached, and
`UV_OFFLINE` would also forbid the front server on loopback). Chosen: `make -C together
install` writes the wheels of the pins and of their dependencies into
`together/.connector-wheels/` (the target `connector-dependencies`, with `pip wheel` run by
the suite's own interpreter), and the test gives `uv` that folder in place of the index, as
printer delivery's own `uv` tests give it a folder for their toy package. The cost: the
folder must be written again when a pin changes, which `install` does.

**The tests of `connector.py` with the real `uv` stay a target of their own, and wait on
nothing.** `make -C delivery test-uv` is eight tests in about four seconds, over loopback
only, beside the fast suite as `test-sim` is, since each starts real processes. Their test
server's shutdown no longer waits half a second (its poll interval is a hundredth), and
their limit is the suite's 30 s for one test in place of 300. One of them takes about a
second: with the server stopped, the installed `uv` itself waits before its one more try,
which no setting of ours shortens; it is the one test that shows the real `uv` falling back
to the copy, so it is kept. Two tests of the connection check against the simulated
printer waited one to two seconds for a first message that the test had arranged never to
come; they now give that wait no time and wait on the simulated printer's own record of
the subscription and the request instead.

**T8.1 (PR-8): the command takes Orca's tables from `OrcaSlicer/OrcaSlicer`, checks every
entry, and writes nothing unless all of it is good.** Orca's repository moved from
`SoftFever/OrcaSlicer` (GitHub redirects the old name); the command names the new one and
builds each file's address itself from the tag and a name matching `hms_en_<3
characters>.json`, rather than following the listing's `download_url`. A code that is not 8
(`device_error`) or 16 (`device_hms`) hexadecimal digits, a message that is not text, or a
file not in Orca's shape stops the command naming the file, and since every file is fetched
and checked before any is written the tables of the run before stand; a table no longer
listed is removed. The other way, passing over a bad entry, would let a change of Orca's
shape go unseen into the relay. At `v2.5.3` it writes seven tables (`093`, `094`, `20P`,
`22E`, `239`, `26A`, `31B`; 4.4 MB): `093` holds 5,222 entries (630 errors of the print,
4,592 health codes), 61 of them with an empty message, as the spec expected.

**T8.3 (PR-8): the lookup reads a printer's error of the print as 32 bits, signed or not,
and takes a health report as the printer's object `{"attr", "code"}`.** `print_error_key`
reads a negative value from −2³¹ as its unsigned form and gives `None` beyond 32 bits;
`health_key` and `most_serious` take only integers from 0 to 2³²−1 (never `bool`), and an
entry of `hms` that is not an object with both is passed over. A serial's first three
characters are taken in capitals and must be letters or digits before any file is opened.
The other way, reading an `hms` entry also as a pair `[attr, code]`, was left out: no message
seen or believed has that form, and the table-driven reader of PR-9 is where a second form
would be added.

**T9.2 (PR-9): every reading of the printer's report is believed, since the log held none.**
The running copy's log folder (`/var/tmp/penguin-copy-2026-12-04/log`) held no
`printer_message` line, so T9.0's cases could not be read and the reader is built from the
spec's table "What is not yet seen from the H2S": `printer_reading.py` holds the stages, the
waiting stages, the main states, `FAULT_FIELDS`, `SERIOUS_LEVELS` and the figures' fields as
tables, reads one form of each (no second form is believed for any of them: figures and
`stg_cur` as integers, `hms` as a list of `{attr, code}`), and logs every value or form it
does not know as `printer_report_unread`, once an hour for each printer and path. The
other way, also reading numbers written as text, would guess at a form nothing shows.

**T9.3 (PR-9): the relay reads a sync's report when the sync carries the key
`printer_report`, not when the connector lists `fault_codes`.** The contract has a connector
that lists `fault_codes` always send the key (`null` before the printer's first message), and
has the connector change what it sends without the relay listing the ability, so the key is
the evidence of what the body is; a body without it is a connector of the previous version,
shown as it reports. Because of this the relay's own `fault_codes` in `abilities.RELAYS` is not
added in this step: `delivery/tests/test_abilities_together.py` holds the relay's list equal
to the connector's, so the name lands with the connector's T9.1a, in the same change. The
other way, keying the reading on the ability, would read the bench's and every older test
connector's plain snapshots as a report of nothing.

**T9.3 (PR-9): the first figures are those of the first reading after the start was allowed
that holds a percent or a layer.** The connector's merge starts again at each connection, so a
first message after a reconnection may carry no figure; taking its `null`s as the first figures
would make the previous print's left-over percent "changed" at the next message and show it.
The other way, the plan's words alone (the first reading, whatever it holds), was left for that
reason. A stage is marked seen only once the printer shows this print (the relay follows it),
and waiting stages and idle are never marked, so the ticks are steps of the print.

**T9.3 (PR-9): `failure_details` goes now, and a failed print's final report carries
`printer_fault` when the printer set one.** The plan removes `failure_details` and the
meanings in T9.3; the contract dates the end of `failure_details` and the final report's
`printer_fault` to PR-10, which this same batch builds. Carrying the fault on the failed
report now keeps the printer's code before a user between the two. The relay's shape tests
read the as-built examples through `service_fakes.as_of_pr9`, which applies the contract's
"To be built" changes, until T9.5 moves the examples; the two as-built examples whose
message named a meaning (`printer-delivery-failed.json`, `printer-failed.json`) now say "The
print failed partway through." The other way, keeping `failure_details` until PR-10, would
keep the meanings table the plan removes.

**T9.4 (PR-9): a print is named in a sentence only when the printer's file name carries the
id of a delivery job of this printer.** A refused send names our own print (its name with the
id taken out) and names no other; `delivery.printer_busy_at_start` and
`delivery.start_other_file` name no print at all, since the connector's `name` field cannot be
told apart. The connector's `detail` is evidence for support and may still hold the printer's
name; the sentences a user reads never do. The other way, naming no print in any refusal, would
lose the name of a print a user of the group sent.

**T10.0 and T10.1 (PR-10): nothing seen, and the relay's half of "a delivery job is its
group's" only.** The running copy's log folder held no `printer_message` line on Fri 2026-12-04,
so the stop at the printer's screen is built as believed (a cancelling code in
`faults.STOP_KEYS`, `FAILED` after it) and `STOP_KEYS` is unchanged. The relay answers any
user of the group for `delivery`, `cancel`, `stop_following` and `subscribe`, and gives the id
in `current.delivery` and `last_print.delivery` to every user of the group; `mine` stays the
user's own. The front server's detail words for `front.delivery_unknown` ("no delivery job
`<id>` in group `<group>`") were left to the front server's step, since its test reads the
as-built example that T10.3 moves. The other way, changing the front server here, would edit
another track's files and its example ahead of T10.3.

**T10.2 (PR-10): `ending(finished, fault, was_waiting, print_stop)` takes the printer's
fault, not the whole reading.** A connector of the previous version passes on no report, only
an error text, so the rule takes the one thing both give, the fault (from the reading, or
`fault_from_text`), and whether the printer reported the print finished. A cancelling code
counts only as an error of the print, not as a health report's key. Every final report now
carries `printer_fault` (null when none), as the contract says, and a cancel of a print
stopped at the printer is `delivery.already_finished`, not a `200` cancel, since the user did
not cancel it. With no print going, a printer whose main state is `error` or `idle` with a
cancelling code standing reads `free`, whoever started the print. The as-built examples'
sentences that changed (`printer-failed.json`, `printer-delivery-failed.json`,
`printer-cancel-too-late.json`, `printer-cancel-start-being-sent.json`) were rewritten in
place, since `delivery/tests/test_words.py` holds them to the codes; their shapes are left for
T10.3. The relay's shape tests read the as-built examples through `service_fakes.as_of_pr10`
(was `as_of_pr9`), which adds the final report's `printer_fault` and `last_print`'s
`stopped_by` and `printer_fault`. The other way, the reading whole as the plan writes it,
would make the rule build a reading for a connector that sends none.

**T11.4 (PR-11): the relay hears `print_stop` without listing it, reads a sync's sent ids
before its snapshot, and ends a stopped print at once.** `abilities.parse` now keeps the names
in `abilities.HEARD` (`RELAYS` and `print_stop`), so the relay gives a print stop only to a
connector that lists it while `RELAYS` stays equal to this tree's connector's list, which
`tests/test_abilities_together.py` holds; `print_stop` joins `RELAYS` with the connector's
half (T11.3). A sync's `print_stops_sent` and `watching` are read before its snapshot, so a
print that ended in the same report, or after a restart of the relay, ends stopped by the user
who asked; and once the stop was sent, a print the printer shows no more ends stopped at
once, not after the two minutes of `delivery.print_vanished`, since whether the H2S ends a
stopped print `FAILED` or `IDLE` is not seen. A print stop is not given while the connector
watches a print other than the watch it names, the relay's own half of "never a second
print". The minute and the thirty seconds are settings (`print_stop_lapse_s`,
`printer_not_stopped_s`). The page's `stopped_by` and `print_stop` carry `you`, decided at
each answer from the record's user key, a stream's included. The other ways: listing
`print_stop` in `RELAYS` now would break the joined abilities test until T11.3; reading the
sent ids after the snapshot would end such a print `delivery.print_failed`; waiting for the
vanish rule would leave a stopped print looking "no news" for two minutes.

**T9.1a (PR-9): a cut that still does not fit leaves out the kept key that will not fit,
and the cut is said once until a report fits again.** The contract says only that a report
past 49,152 bytes keeps the keep list. A kept key whose value alone takes the cut past the
bound (a very long `hms`, say), or that cannot be written as JSON (nested too deep), is
left out, taking the keep list in its order, so the sync body stays under the relay's
65,536 and the sync always goes. The size is measured as the relay client sends the body
(JSON with its default spaces, every character outside ASCII escaped), and NaN and the
infinities, which a JSON parser takes and the relay cannot, are kept as `null`. The
telemetry event `printer_report_cut` (`warning`, sendable before pairing, field `bytes`)
is sent when a snapshot first has to cut, and again only after one has fitted, since the
snapshot is taken every second. The connector's merge feeds the snapshot's
`printer_report` only; the main state the connector classifies still comes from the
library's report, which carries the same `gcode_state` (a top-level key both merges
replace), so that this task moves no class. The other ways: cutting the keep list's
values themselves (a change to what the printer reported, against "as reported"), or
refusing the sync (a printer that grows its report would go offline).

**T9.1a (PR-9): two shared tests follow the connector's change rather than the relay's
list.** `test_connector_relay_contract.py` allows the sync body's two new keys (and, from
T9.1b, the six fields it no longer sends) until T9.5 moves `sync-body-report.json` over
the as-built example; and `test_abilities_together.py` compares the connector's header with
the connector's own list, since each side adds `fault_codes` in the task that builds it and
the two lists differ in between. The other way, moving the example here, is T9.5's.

**T9.7 (PR-9): the simulated printer's suite asserts what the printer sends, not what it
means, and was built beside T9.1 to T9.5, not after them.** The log of the running copy
(`/var/tmp/penguin-copy-2026-12-04/log`) held no printer message, so every new scenario is
built as believed and says so in its description. Its codes are taken from Orca 2.4.2's
table for the H2S (`hms_en_093.json`), which showed 0x0500400E to be "Printing was
cancelled." (a stop, not an open door): `cover_open` now carries 0x03008042, "Task paused
because the door or top cover is open.". The suite's tests that read the connector's
`stage`, `error` and `waiting_for`, and the relay's `printer_error`, `at_the_printer` and
fault words, now read the connector's merged report (`raw_report()`, each field as the
printer sent it), the connector's class from the main state, and the end the relay
follows (`waiting_for_person` at a `PAUSE`, then `done` or `failed`): these hold both on the
code this track was cut from and once T9.1b and T9.3 land, since the meaning of a stage or
a code is the relay's reading, tested once in the relay's suite (T9.2, T9.3) on these
scenarios' values. `error_clears` (an error code while `RUNNING`) no longer asserts a wait,
which T9.2's rule makes the relay's to decide. The other way was to call the relay's
`printer_reading.read` from this suite, which does not exist in this track's tree and would
have tested the reading twice. `delivery/tests/test_together.py`, `test_link_faults.py` and
`link_faults.py` (`h2s_document` gaining `hms`), named in T9.7, are outside this track's
files and are left to the step that has the connector's and the relay's halves together
(T9.8).

**T11.7 (PR-11): the simulated printer records every `print` command and keeps its stops
apart.** `commands` now holds every `print` command in order (a start that is ignored or
names a file the printer lacks included, as before); `stops` holds each stop as
`(command, qos, ended_a_print)`, so a test reads which form came and at which QoS without
parsing commands. A stop is obeyed only while the main state is `PREPARE`, `SLICING`,
`RUNNING` or `PAUSE`; with nothing going it is recorded and ends nothing. A scenario that
says nothing of `stopped` ends a stopped print with the believed `FAILED` and 0x0300400C,
so every scenario can take a stop; `stop_obeyed` writes that ending out. QoS 1 is
acknowledged before the command is acted on, so a client's wait for its publish ends first;
QoS 2 is not answered, since neither form uses it. `start_at_screen(name)` appends to
`started` (a print of that file) and records no command. The other way, a separate list of
all commands beside `commands` kept for starts, would have left two lists that differ only
by a stop.

**T9.5, T10.3 and T11.5 (front track): the contracts moved in three steps, each whole, and
every as-built example brought to the shape its pull request builds.** Each step moved its
pull request's examples, its contract text and its rows of the examples' keys, and added
its new fields to every as-built example that carries the same object (`current`,
`last_print`, a progress report, a delivery job's record), since the contract says a pull
request whose tests hold the as-built examples adds its own fields to them; so
`printer-sending.json`, `printer-printing-yours.json`, `printer-gone-quiet.json`, the events
stream, `printer-mine.json` and the rest changed too, and the events stream's first
`printing` report, at 0 percent, now carries no figures, no `fraction` and no `expected_s`.
`delivery-record-printing.json` (a PR-9 row that T9.5 did not list) moved with the PR-9 set,
and `delivery-record-ended.json` gained the marks. A new example,
`printer-print-stop-bad-request.json`, is the print stop's `400`, which the contract lists and
the examples' check requires. Left in "To be built" for the tasks that build them: the
connector-relay shapes of PR-11 (`watching`, the sync answer's `print_stop`,
`print_stops_sent`, the ability `print_stop`), the paired-printer record's `print_stop` and
`stopped_by` of a user in a delivery job's record. The other way was to move each example
only when its own component's code was built at the join, which leaves the stand-ins on the
old shapes while the other tracks build the new. The wizard's fakes, `delivery/together/caller.py`
and `together/joined/page.py` that T9.5 and T11.5 name are other tracks' files and were not
touched; the real-relay test `test_a_print_stop_survives_the_application_built_again_on_the_same_state`
waits for the relay track's `stop_print` and belongs to the join.

**T10.4 (PR-10): every print the page does not follow is the print card, drawn by the page's
printing module.** Another user's print, the user's own other plate and a print started at the
printer all show the print card from `current` (`currentCard`), drawn into the same place as the
sender's card by the same code, with "…, sent by Alex Chen", "…, sent by you" or "Started at the
printer, not from PenguinSlicer." in place of the plate's words; the Send step keeps only the line
that nothing queues. One card for every print means one set of figures, ticks and waiting words,
which is what "the same figures as the sender's" needs, and its figures change in place so that
Cancel sending is never replaced under the pointer at each status answer. The other way, a card
built in the Send step's own drawing, would have redrawn its buttons at every answer and kept a
second copy of the card's rules. Stop following on that card, and in the printer details, is
offered to any user the delivery job is named to, as the contract's "A delivery job is its
group's" says; the details no longer check `sender.you`.

**T10.5 (PR-10): no ending keeps a card.** A failed print's red card went with the rest: every
ending the sender sees is the one line where the last-print note stands, a send that failed
before the print included (its error report's own sentences there), with Slice again in the line
when the error's `action` is `slice_again`, and the expired message's Slice again when the sliced
file is gone. A finish stays the note as it was, its tick and no Details, since its layer reached
is the layer count and tells nothing; every other ending is the ink colour with no tick. The
stages under Details are the relay's stable names with their underscores read as spaces
("heating bed"): the page has no words of its own for the printer's stages and the contract
gives none, so this is *proposed* until the relay's stage words reach the report. The other way,
keeping the failed card until the plate changed, contradicts the plan's "no red box, no visible
track".

**T9.6 (PR-9): "not known yet" from Starting on.** A figure the report leaves out reads "not
known yet" once the plate has reached the printer (Starting, Heating, Printing, waiting), and a
negative `remaining_min` too; while the plate is on its way the card says nothing of the print's
figures, as before, since nothing could be known then. The joined test of T9.8 asks for "not known
yet" at Starting under `left_over_figures`. The other way, from the first report, would put three
"not known yet" cells under "Sending to Shop H2S" for every send.

**T9.6: `make -C wizard look-print-card` reaches its last picture again.** It stopped at the
returning page because the script gave `GET /api/printer/mine`'s live delivery job a new id while
leaving its progress report naming the example's job; since the page takes a report only when its
`job` is the delivery job's id, coming back found no live print of the plate and opened on the
Preview step. The script now gives the report the same id, and the status the same delivery job.
`look-preview-step` and `look-final-fixes` were not looked at here.

**T11.6 (PR-11): Stop print stands off between the report and the status.** On the sender's
card, the start allowed is seen first in the delivery job's report, while `stop_offered` comes only
with the next `GET /api/printer`, asked every ten seconds; the card would offer neither button in
between. So the page asks the status at once when the report leaves the stages before the start,
and until that answer shows the print past `sending` it draws Stop print off when the status's
`connector.outdated` is false (the connector lists every ability the relay lists, the print stop
among them); with a connector that is out of date it draws nothing. The other way, Cancel sending
kept until the status catches up, would offer a cancel the relay can only answer "too late".

**T11.6: the card's new fields are `printStop` and `stopNote`, not `stop`.** The plan names the
card's new field `stop`, which already holds Stop following; renaming that one would have touched
the printer details and every test of Stop following for no gain. Stop print's sentences (a
lapsed or not-stopped print stop, and its own refusals) are `stopNote`, apart from `refusal`,
which stays Cancel sending's and Stop following's, so that one press never hides the other's
sentence. The question's words beyond the contract's own ("Stop your print of …", "Stop this
print?" for a sender the status does not name, and Keep printing) are *proposed*.

**T11.6: the fakes answer the print stop without its example files.** Its examples sit under
`contracts/examples/to-be-built/` until T11.5 moves them, so both fake front servers answer
`POST /api/printer/print-stop` from a small model (the contract's order of answers; a print stop
asked becomes `current.print_stop` and rides on the delivery job's next report) with their own
error reports, and `printer-cases.json` holds the shapes inline. When T11.5 lands, the
`print_stop` kind can be added to the example rows of `printer-codes.json`.

**T9.1b (PR-9): a print that ends badly at its start is acknowledged with the printer's
fault fields as numbers, and an idle printer with a fault is no longer an end of a start.**
The plan says `_settled` and `_snapshot_detail` "name the numbers": the acknowledgement's
reason is `printer error: print_error <n>; hms [<the entries as JSON>]` (each part only
when set, `unknown` when neither is), and the same text is its field `error`, read from
the printer's report the snapshot carries; the relay's present pattern
`printer error: (?P<error>.*)` still takes it. The hold now ends `ended` only on the
printer's own `FINISH` or `FAILED`: an idle printer naming our print with a fault set
counts towards the settle time like any picture without our print going, and ends
`delivery.start_timeout` where it ended `delivery.printer_error_at_start` at once. Three
start tests and one job-flow test changed for that reason only: their pictures carried the
`error` text the connector no longer sends, and they now carry the printer's report and
assert its numbers. The other way, the connector naming the code in the `HMS_` form, is a
reading of the report, which is the relay's.

**T9.0, T10.0, T11.0 (the join of PR-8 to PR-11): built as believed, not stopped.** Rule 1
of this batch's tasks says a `.0` task whose cases are missing from the log stops and tells
the owner. The log of the running copy (`/var/tmp/penguin-copy-2026-12-04/log`, Fri
2026-12-04 11:34 to Sat 2026-12-05 01:01 Pacific) held no `printer_message` line at all, but
the owner asked for the whole design to be built without questions, so every reading was
built as believed and marked so, and
[what the H2S sends](../../orchestration/printer/h2s-messages.md) lists the cases still to be
made and every printer behaviour the batch rests on. The other way, stopping PR-8 to PR-11
until the owner made the cases at the printer, would have left the batch unbuilt for data
that, by the batch's design, corrects tables and not code.

**T9.8, T10.6, T11.8 (the join): no new joined test.** The plan's joined changes are each
shown lower: "not known yet" under left-over figures by the relay's `TestOnlyThisPrintsFigures`
and the wizard's Node tests of the card; the printer's quoted message by the relay's fault
tests and the wizard's browser test of a message holding a tag; the other user's card,
Stop following by another user and a cancel by another user by the relay's service tests and
the front server's real-relay tests; the print stop across a restart of either half, a second
print of the same file, and the stop obeyed or ignored by
`delivery/tests/test_print_stop_together.py` on the real run loop and relay over the fault
link; and the one thing a fake cannot show, the connector's stop message leaving the paho
client and arriving as the printer's command, by the simulated printer's suite over loopback
sockets. The joined suite stays at eleven tests. The other way, the plan's six joined
additions, would each have repeated a fast test at the cost of seconds of real processes.

**T10.6: `stopped_at_printer.json` keeps one cancelling code.** The plan asks the scenario
for both codes Orca's table words as a cancelling; a scenario plays one sequence, and both
codes are held at the level that reads them, the relay's ending rule
(`TestTheEndingRule`, parametrised over `0300400C` and `0500400E`) and the service's
record and final report. The other way, a second scenario differing by one integer, would
test the simulated printer's playback twice and the reading not at all.

**The join: the connector's half of the print stop is documented in the details.** T11.1 to
T11.3 were built at the join (commit 8e546e0) without their text; "The print stop" in
printer delivery's details now holds the connector's part, the two telemetry events are in
its table, and the guide's "Cancelling" says the window that remains (a print begun at the
printer's screen between the connector's last look and the printer reading the stop). The
`To be built` section of the progress report's contract went whole, since both its rules are
built; the error report's keeps only PR-13's and PR-14's codes.

**Left for a later batch.** The cases of [what the H2S sends](../../orchestration/printer/h2s-messages.md)
are to be made at the printer with the connector running against a copy whose log is read
(the plan's list "After PR-3 is deployed"); each reading then moves from believed to seen,
or its table is corrected, and a scenario is cut from the log with `scenario-from-log` for
each case, the owner reading its output first. The README-details "Before trusting it at the
H2S" rows for the stop codes and the stop message carry the same list.

**PR-8 to PR-11 review: a print stop the printer did not obey is withdrawn from the engine,
not kept until the end.** The review found a `not_stopped` print stop still deciding, hours
later, that any end but a finish was "stopped by" its user, and only until a restart (which
restores only a `sent` one). The engine now forgets it (`print_stop_withdrawn`) wherever the
paired-printer record is read as `not_stopped` (each step, each sync's word, so every front
server process agrees) and when another print's stop replaces it; the ordinary rule then
decides. The other way, keeping the user's stop as the cause of any later stop, would credit a
stop at the screen to the user and drop a real fault. In the same review: a print stop asked
by watch id keeps the watch's `job` only while that delivery job of the current pairing has
not ended, so a reprint at the screen of a file sent earlier is stopped like any print begun
there (the other way, refusing Stop print for such a print, would hide a stop the connector
can make safely by watch); `figures_first` takes each figure the first time it is read and
compares only a figure whose first value is known (the other way, waiting for a reading that
holds both before marking either, would leave a printer that never reports one figure with no
figures at all); a `gcode_state` of any type but text is logged as unread, never looked up;
and the connector claims a print stop in one step under `Acted`'s lock before it publishes,
since the loop's sync and the held sync may be answered with the same print stop at once.

**T13.1: what the plate needs is read strictly, and the page's examples moved with the
sliced file's.** `plate_needs` takes only a non-empty list's first item, a material that is
a non-empty text, and a diameter that is a positive finite number or a text wholly one
(`"0.6mm"`, `0`, `nan` and a bare `"0.6"` that is not in a list are null), since a profile
written by hand is the one place a stray form can come from and a null need only offers
nothing. The other way, reading any number found, could tell the relay a nozzle the profile
never meant. Moving `examples/sliced-file.json` out of To be built made the front server's
test of the sliced file's details (which compares the summary of the as-built
`sliced-file.json` with the as-built `wizard-front/slice-summary.json`) fail, so the three
page examples that carry the summary (`slice-done.json`, `slice-summary.json`,
`slice-events.txt`) moved too, with the contract's sentence saying so: the front server
already passes the summary unchanged, so they are true of the code as built. Keeping them
in To be built until T13.4 would have left the front server's fast suite red in between.
**T12.1 (PR-12): the relay hears `remove_files` before it lists it; `remove` is left out when
empty.** The relay's half is built and gives `remove` to a connector that lists
`remove_files`, but the name stays out of `RELAYS` (it is in `abilities.BUILT_NOT_LISTED`,
and so in `HEARD`) until T12.3 joins the halves: a relay that lists it calls every connector
out of date that does not, and the connector's track adds it in its own tree, so listing it
here alone would break the two tests across the halves in `delivery/tests/test_abilities_together.py`
until the merge. T12.3 moves it into `RELAYS`. The other way, listing it now, commits a tree
whose fast suite fails. The sync answer leaves `remove` out when there is nothing to name,
as it does `print_stop`, so the as-built idle example holds (the other way, `"remove": []`
on every sync, changes the as-built sync answer for nothing). A name reported in `removed`
is matched against every file the relay names to that connector, not only the 20 of the last
answer, since a connector reports only names it was given. The acknowledgement's
`printer_file` is written with the acknowledgement's moment, so an acknowledgement answered
`503` and repeated keeps it; one refused (not a text, empty, over 255 characters, a `/`, a
`\` or a control character) writes `printer_file_refused` with why, never the text; each
removal written is `printer_file_removed`, and one the store does not take is
`record_write_failed` (`what` `file removed`), taken again at the next sync's `removed`.

**T13.2 (PR-13): the nozzle and the filament sources are read as believed, since the log held
no printer message.** `/var/tmp/penguin-copy-2026-12-04/log` held no `printer_message` line on
Sat 2026-12-05, so every row of `printer_reading.py`'s new tables (`FLOW_LETTERS`,
`FLAG3_HIGH_FLOW`, the nested form's places, `UNIT_KINDS`, the `tray_now` and `snow`
values, `IDENTIFIED_FIELDS`, the spool's name in `tray_sub_brands`) is from Orca's source and
marked believed there. Where the plan left a choice open: the nested nozzle is the current
extruder's (`device.extruder.state` bits 4 to 7, else the first extruder), and with no
extruder and one nozzle listed, that one; a nested form that cannot be read leaves the plain
fields to say, with a line; a nozzle that gives neither diameter nor flow (`hardened_steel`
alone) is no nozzle; the loaded source is `tray_now` when the report holds it and `snow` only
without it; a unit with no `info` takes its kind from its number (0 to 3 an AMS, 128 to 135
an AMS HT); a slot the bits cannot say (a kind with no bit, bits unreadable) is read from
`tray_type` alone; `sources` is None when the report lists no source at all; a four-character
type whose letter is not listed, or a value of another type, writes a line, a plain name
none. The reading is two new fields of `Reading` (`nozzle`, `sources`), read at each sync
with the rest, so the status and the send read the same values. The other way, reading them
at each status answer from the kept report, would read the report many times for one sync.

**T13.3 (PR-13): the three fields join every as-built printer object now, as `null`.** Every
printer object the relay answers carries `nozzle`, `filament_sources` and `for_plate`, and
the seventeen as-built examples that hold the printer object gained the three as `null`
(the contract's rule that a pull request whose tests hold the as-built examples adds its own
fields to them); moving the three PR-13 copies of the printer-object examples stays T13.7's.
The nozzle and the sources are given only while the connector is online with a snapshot (an
offline printer's last report is not shown as now). `for_plate` is given whenever the caller
passes a plate, whatever the printer's state, and allows the send when the printer reports
no nozzle. `nozzle_refusal` is checked last, after `delivery.job_in_flight`, from the
reading of the connector's last sync. The sentence names what each side says: with a side
saying only a diameter or only a flow, only that part ("a 0.6 mm nozzle"); the remedy is
"Fit a 0.6 mm high-flow nozzle to the printer, then send the print again." A diameter in the
plate's needs that is not a positive finite number, or a flow that is neither word, is not
checked. `choosable` reads the connector's `filament_sources` ability, which `abilities.HEARD`
does not hold until PR-14, so every AMS slot reads "The printer connector cannot start a
print from this unit." now and the code needs no change when PR-14 lists it. The other way,
leaving the as-built examples and the printer object unchanged until T13.7, commits a tree
whose fast suite fails or a printer object without fields the contract says are always present.

**T14.1 (PR-14): the relay's half of choosing the filament source; `filament_sources` heard,
not yet listed.** `plate_fit.choices` preselects and warns, `plate_fit.source_refusal` refuses
in the contract's order after the nozzle (gone, empty, unnamable), and the one table of kinds a
start can name stays `printer_reading.UNIT_KINDS` (`start_can_name`), not a second
`NAMEABLE_KINDS`. Where the plan left a case open: naming the external spool is never refused,
since it is what no choice has always meant (a printer reporting no external spool, or a
connector without the ability, still prints from it); a place of neither form (a boolean
`unit`, an extra key) is `delivery.filament_source_unnamable`, though the front server is to
stop it first; a plate with no material preselects nothing and warns of nothing; a choosable
source whose material is not reported is warned of with the sentence that the printer has not
identified it; the plate's material in a sentence is trimmed. The job carries `print_from` in
the engine (and after a restart, from the record), and `wire_job` gives it only to a connector
that lists `filament_sources`; the record carries `print_from` and `needs`, each left out when
unset. `filament_source_not_used` is compared at each sync once the start was said sent and the
printer's own stage is `printing` or a layer is printed (before that it may still be loading
the filament), and written at most once for a delivery job in a process. `filament_sources` is
in `abilities.BUILT_NOT_LISTED`, as `remove_files` was, because listing it before the
connector's half is joined calls this tree's connector out of date. The other way, a table of
its own for nameable kinds, would be two tables to keep in step with
`filament-source-places.json`.
**T12.2: `printer_file` from the first byte of the upload, and an unconfirmed removal tried
after the next sync answer.** The connector names the file in every acknowledgement once its
upload has begun (and for a job it finds printing or with its start granted), not only after
a whole upload, since a broken or cancelled upload whose removal the printer did not confirm
still leaves a file the relay can then name back; the cost is one delete the printer answers
"no such file" for most failed uploads. The other way, naming it only after a whole upload,
would leave those files on the printer for good. An unconfirmed removal is tried again only
after the next sync answer still names the file, not at every tick, so a printer that refuses
a delete is asked once a sync, not once a second. The own-form check compares the name with
`suffixed_name(safe_file_name(base), job)`, not with `safe_file_name(name)`, which cuts at 120
characters and would refuse a long name the connector itself wrote. `file_removed` became an
event of both telemetry tables and the fixture (the relay's table and the fixture are outside
the connector's folder; the plan's T12.2 names them), and `filament_source_not_seen` stays a
`note`, since T14.2 asks for a report and names no table.

**T14.2: the `print_from` check is where the job is acted on, not where it is read.**
`relay_client` passes the job through unchanged and `_run_job` refuses a place
`printer.start_fields` cannot name, before the fetch, with `delivery.filament_source_unnamable`:
a refusal in the client would fail every sync instead of ending one job with its code. A job
that names no source calls the printer's `start(remote_name)` exactly as built, so every
stand-in printer of the other suites works unchanged; `print_from: null` is refused, being
neither of the contract's two forms.
**T12.3, T13.6, T14.5 (the simulated printer): believed forms as whole scenarios, a start's
source said in a message of its own.** The log held no printer message on Sat 2026-12-05,
so every nozzle and source form is a scenario of its own based on `whole_print` (eight, each
listing what it believes under a new key `believed`, which a test requires of every invented
scenario that reports them), rather than variants of `whole_print`'s idle, which every other
test and the joined suite play unchanged. A start loads the named source by moving
`ams.tray_now` (and the new form's `snow`, numbered unit * 256 + slot with 254 for the
external spool, believed) in a separate message carrying only that part of `ams`, the form
believed of the H2S, before the print's first document; it does so only for a printer whose
status has `ams` and never in a scenario from the log, whose own messages are the printer's
answer. The printer's status now merges a message's `print` part at every depth, so that
part keeps the units. `refuse_while_printing` answers 450, which the connector reads as
unconfirmed, not 550, which it may read as a file not on the printer. The other way,
folding the forms into `whole_print`, would have changed what the joined suite's printer
reports in the same pull request that teaches the relay to refuse a send for it.
**T13.4 (PR-13): a summary without the three fields gives `needs` None for a send, and a
`PlateNeeds` of three Nones for the status.** The plan's test says a summary without them
gives `needs` of three Nones; the contract (relay-caller, `PlateNeeds`) says `None` for a
sliced file whose summary carries none of the three, and the page's contract says such a plate
asked about with `slice` still gets a verdict that allows the send. So the send follows the
relay's contract and the status passes three Nones, which the relay must answer with a
verdict where `None` would give `for_plate` null. A `slice` that cannot be used calls
`printer(asker)` with no `plate`, the same answer as without `slice`. The other way, three
Nones everywhere, would make the relay unable to tell a plate of before the deploy from one
whose every field was unreadable, which the contract keeps apart.

**T13.4 and T14.3: the contract's three rows move into the relay's body, and a bridge lends
the real relay of this tree the new names until the join.** The stand-in's shape is held to
the body of the relay's contract (`test_every_call_of_the_contract_is_offered_with_its_arguments`),
so `PlateNeeds`, `printer(asker, plate)` and `send(asker, sliced_file, print_from)` moved out
of "To be built" here; the delivery job's record fields stay there for the relay's half. The
real relay in this tree does not offer them yet, so an autouse fixture in
`front/tests/conftest.py` lends it the stand-in's `PlateNeeds`, a `SlicedFile` with `needs`
and the two arguments, failing a test that gives either a value; it does nothing once the
real package offers `PlateNeeds`, and goes at the join, where the real-relay tests of a status
for a plate and a send naming a source are written. The four new refusals of a send are
scripted on the stand-in with bodies the test writes (`Relay.refuse`), their codes and status
read from the page's contract, since their examples are still under `to-be-built/`, as T11.6
did. The other way, waiting for the relay's half before building the front server's, would
have left this track idle and the seam tested only at the join.
**T13.5, T14.4 (PR-13, PR-14): the wizard reads a verdict only for the plate it was asked for,
and its fakes hold the contract's shapes inline.** The status asked with `slice` keeps that id
in the store, and the Send step reads `for_plate` only from an answer for its own sliced plate;
a change that puts a new sliced plate on the step asks at once, so the verdict is never a
regular interval late. The other way, reading `for_plate` from whichever answer came last, would
show one plate's nozzle refusal or preselection over another for up to ten seconds. The three
printer-object examples are still under `contracts/examples/to-be-built/` in this tree (T13.7 and
T14.7 move them), so the wizard's tests read the same values from
`wizard/tests/fakes/printer-for-plate.json`, as T11.6 did for the print stop; when the move
lands, the fakes can read the moved files and that file go.

**T14.4: an empty slot says "empty" alone, the nozzle's message offers no Download, and a pick
whose source goes is forgotten.** An empty slot's line is "AMS 1, slot 4 empty", without the
relay's reason "This slot is empty." beside it, which would say it twice; any other source that
cannot be chosen shows the relay's reason. The nozzle's amber message has no Download action,
unlike the amber messages of a printer that cannot take a plate now, since the plate is the wrong
one for this printer rather than one waiting for it; Download stays in the caret's menu. A pick
whose source an answer no longer lists as choosable is dropped, and the preselection stands even
if the spool comes back, so the choice never moves by itself under a user who has moved on. The
words for where a source is ("External spool", "AMS 1, slot 3", "AMS HT 1") are *proposed*, the
contract giving places only. The other ways were the reason on every line, Download in the
nozzle's message as in the others, and a pick that returns with its spool.

**T12.0, T13.0, T14.0 (the join of PR-12 to PR-15): built as believed; one real sliced file
read.** `/var/tmp/penguin-copy-2026-12-04/log` held no `printer_message` line on Sat
2026-12-05 (476 files, none), so nothing of a print's end, the nozzle, the sources or a start
from a slot was seen; every reading stays a table marked believed, in the relay, and the
simulated printer's scenarios and the details say so. A sliced file the pinned Orca wrote for
the H2S 0.6 mm printer, kept by the running front server, was opened instead: its
`Metadata/project_settings.config` lists exactly one filament (so the start's mapping of one
entry holds) and its `Metadata/slice_info.config` names the nozzle `0.6` with
`volume_type="High Flow"`, agreeing with the summary's `high_flow`. No serial, access code or
file name from it was copied. The other way, stopping each pull request at its first task for
want of the log's cases, would have left the batch unbuilt for a calibration run that changes
only data.

**The join: both halves list all five abilities.** `remove_files` and `filament_sources` moved
from `abilities.BUILT_NOT_LISTED` into `RELAYS`, and `BUILT_NOT_LISTED` went; the tests that
had assumed the bench's connector lacked `filament_sources` now take the joined connector as
the default and name the one that lacks it. Two tests of the delivery suite that read what the
stand-in printer held once a print ended (`received`) now read every upload it was sent
(`uploads`), since an ended print's file is now removed; the connector's story in the
telemetry fixture ends with the `file_removed` of the file a broken upload may have left. The
other way, keeping either name unlisted, leaves a connector that can do the thing never asked
to.

**PR-15: `contracts/examples/to-be-built/` and `check_to_be_built.py` stay, empty of examples.**
T14.7 says to remove the folder, the script and their rule once nothing is left under "To be
built". Every example moved, every contract's "To be built" section went, and the folder holds
only its README with an empty table, which the script passes. The script and the rule stay
because the next design (the hosting work of phase 3) will fix shapes before it builds them,
and the script is run by four suites; removing it means editing those suites now and writing it
again then. The other way is the plan's: remove the folder, the script, its `--self-test` and
the rule in `contracts/README.md`, and the suites' calls of it.

**PR-15: the joined parts of T12.3, T13.6 and T14.6 are fast tests across the halves, and one
existing joined test sees a file removed.** The plan names four new tests in
`together/tests/test_printer.py` and a browser walk that chooses a source. Under the rule "each
behaviour once, at the lowest level", what they would show is shown in
`delivery/tests/test_plate_and_files_together.py` on the shop's fake clock with the real
connector's run loop, the real `PrinterLink` and the real relay: a finished print's file
removed and never while it prints; the nozzle the connector passes on refusing a plate; a print
started from the slot named, and from the external spool when none is; a slot emptied before
the start ending the job with nothing started; a printer that ignores the slot written once to
the log. The wizard's choice reaching the front server, and the front server's reaching the
real relay, are each held against the contract's examples on both sides
(`wizard/tests`, `front/tests/test_real_relay.py`). What only real processes show, the name
the connector wrote travelling back through the relay to the real printer library's delete
over the simulated printer's file port, is one more wait and three assertions in the existing
`test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret`, so the joined
suite stays eleven tests. The other way, the plan's five joined tests, adds seconds of real
processes for what the fast tests show.

**PR-15: the contracts' to-be-built text read as built, and the page's four refusals for the
plate in the send's own table.** The front server's tests read the send's answers from the
table under `POST /api/printer/deliveries` and every heading of the form `` `GET /api/...` ``
as a route, so the four refusals joined that table (checked last, in the contract's order) and
the section for the status asked with `slice` is headed "The printer's status for a plate:
`GET /api/printer` with `slice`", not as a route of its own. The other way, teaching the tests
a second table and a query string as a route, changes two parsers for a heading.

**PR-15: the design's own table "What this changes" is not edited.** The design is the record
the owner approved; T12.4, T13.7 and T14.7 name its rows among the documents. Each row was
read against the code and the living documents instead, and the result is written in
[the guide for the owner's review](../../guides/printer-after-first-prints-review-guide.md),
row by row. The other way, rewriting the rows' "As built" column, would make the design say
what was built rather than what was asked.

**The review of the batch: a removal holds the hand-on lock, and the status and the send keep
their two orders for a slot.** The connector's removal of a printed file now holds the lock
under which a job is handed on, from the check that the moment is free through the delete, so
a held sync's answer on its own thread cannot start a job's upload over the printer library's
one file connection while the delete is on it; the held thread waits at most one delete. The
other way, a lock around every use of the file connection in `PrinterLink`, would also cover
the job thread's own uses but adds a lock to the code every upload runs through. A slot that is
both empty and of a unit the start cannot name is still given "cannot start" by the printer's
status (`_why_not`, the unit first) and refused as empty by a send (`source_refusal`, in the
contract's order gone, empty, unnamable); it is written in the guide for the owner's review
rather than changed, since either order is right and the send's is the contract's. The other
way is to check the unit first in both. A connector that loses `filament_sources` between a
send and its hand-on still prints from the external spool with no error report, as T2.9 built
it; the review guide now names this among the choices. Not changed: the connector's other
`isdigit()` tests (the access code, a typed pairing code, a typed port), which read only what
the person at the connector typed, not what the relay or the printer sends.

**Left for a later batch.** The calibration run at the H2S (every believed row,
[the session at the H2S](../../guides/session-at-the-h2s.md)); the nozzle's material, which
the design lists among what the printer reports of its nozzle and which the relay does not yet
read or show (nothing decides on it); profiles for a printer with a standard nozzle (the
design's "Not in this design"); and, if the log shows the H2S ignores the slot, the Send step
saying which source will be used (decision 96 of the plan, the owner's to ask for).

**Sat 2026-12-05, the owner: `connector.py` is handed out at any address on one machine, and
names only its own HTTPS address when hosted.** This replaces decision 37 of the plan. The
owner: "The home networking topology with IP addresses is pretty fluid. I don't want to
hardcode where this can be downloaded from. Anything that's connecting to the laptop is safe
so don't have this limit where the connector.py can be downloaded." And of the two ways a
front server runs: any address is "the default way of running when we're in dev mode… the
Mac is always on a trusted network", while hosted has "a different security profile… we'll
be serving everything over HTTPS. We won't want to support HTTP." So there are two cases,
told apart by the code's existing notion of hosted (`PENGUIN_BASE_URL` begins `https://`, as
`identity.py` and `pages.py` read it):

- Not hosted: the address written is the one the request came to, its scheme and its
  `Host`, whatever `PENGUIN_BASE_URL` is, with no setting needed. The header is written only
  in the strict form, now the one thing between a request header and code a person runs; a
  `Host` missing or of any other form is `400` with a plain sentence
  (`HOST_NOT_USABLE`) and `connector_py_refused` `host_not_usable`, whose line never holds
  the header.
- Hosted: the address written is always `PENGUIN_BASE_URL`, never anything of the request,
  whatever `Host` says, so a hosted front server never writes an `http` address.

Gone with the limit: `Settings.base_url_was_set`, `NOT_TOLD`, `connector_address_not_set`,
the reasons `address_not_set` and `another_address`, `same_address` in the front server, and
the joined suite's double start `FrontServer(with_its_address=True)`. The strict form now
also refuses a port above 65535. The hosted profile's further settings (what else a hosted
front server refuses or requires once it serves only HTTPS) are left to the hosting phase.

**Sat 2026-12-05, the owner: the connector leaves out the printer's messages that only
repeat, by a filter the relay sends.** The owner: "take a look at what the idle state
messages are and find appropriate filtering to apply at the connector (to only keep the
messages that might be potentially interesting to further development)". The first log of
the H2S, paired that day, showed why
([what the H2S sends](../../orchestration/printer/h2s-messages.md#the-idle-report-read-on-sat-2026-12-05)):
idle, it sends its whole status report (`print.command` `push_status`, 14,084 bytes as sent,
a 6,951-byte line of the log) 0.86 times a second; of 1,882 such reports in 36.5 minutes,
1,507 were identical to the one before and the other 374 differed only in seven
temperatures moving a degree. So the connector passes a message on only when it differs from
the last one of its kind it passed on (its top-level keys with their `command`), the
relay's ignored paths set aside, and passes one of each kind on at least every 60 s by its
own clock; the next entry passed on carries `unchanged_left_out`, which the front server
writes on the `printer_message` line and `make printer-messages` totals. The paths (the
seven temperatures, seen, and `print.wifi_signal`, believed) and the interval are data from
the relay's table beside its other readings, `printer_reading.UNCHANGED_IGNORED`, sent with
the sync answer's yes as `printer_messages_filter`; the connector holds no list of its own,
by the owner's rule that the connector does as little as possible and the server sends it
data, never behaviour. No ability is added: the filter rides on `printer_messages`, a
connector of before ignores it and a relay of before sends none, which is no filter. A
filter the connector cannot read is no filter, said once in a `note`. A left-out message
takes no `seq`, so a gap in `seq` still means a message dropped. Replayed through the filter,
the 1,891 messages of that idle stretch would have been 46 lines. In the same change the
idle H2S's `print.stg_cur` `-1`, which wrote a `printer_report_unread` line, is read as no
stage (`printer_reading.NO_STAGE`, seen).

**Sat 2026-12-05, the second real print: the stop in Orca's form, the printer's answer read,
an end held for its cancelling code, and words of ours beside a fault.** The second print
sent to the H2S (job sent 12:54 Pacific, a part left on the plate) paused while homing on
`0500-8086`, was resumed at the screen, paused again on `0500-808C`, refused a stop from the
page sent in the printer library's plain form (`result` `FAIL`, `reason` `ERROR COMMAND`),
which the relay learned of only at its thirty seconds, and was stopped at the screen, which
the relay called `delivery.print_ended_while_waiting` because the cancelling code came 4.6 s
after `FAILED` ([what the H2S sends](../../orchestration/printer/h2s-messages.md#the-second-print-read-on-sat-2026-12-05)).
Decided, by the owner's brief for this calibration run:

- *The stop goes in Orca's form* (`param`, a `sequence_id`, QoS 1): every command the H2S
  took carried a `sequence_id`. Believed until a stop from the page is seen to work. The
  `sequence_id` counts from a random start far above the screen's small counts, so that the
  printer's echo of a stop at its screen is never taken for the answer to ours. The
  connector sends no other command of its own (the start and the request for a whole report
  are the library's, and the start was accepted).
- *The printer's answer reaches the relay by the sync, the means the contract already gives
  the connector's word on a print stop*: `print_stop_answers` beside `print_stops_sent`,
  under the ability `print_stop`, with no new ability (a relay that does not know the key
  ignores it, and the connector's code comes from the front server it talks to). The
  connector passes on every answer to a stop heard after its own stop message, as heard, and
  syncs at once when one arrives; which answer is its own (the same `sequence_id`, or none
  with `is_from_mqtt`) and what it means are the relay's, by the owner's rule that the
  connector does as little as possible. A refusal makes the print stop `not_stopped` at
  once, an existing state, so a page of before shows it as it shows the thirty seconds, with
  a new code, `delivery.printer_refused_stop`, whose sentences say the printer refused and
  that the print can be stopped at the printer's screen; the printer's `reason` is on the
  `print_stop_refused` line and in `detail`.
- *A stop at the screen is the existing ending "stopped at the printer"* (`cancelled`,
  `stopped_by` `{"kind": "printer"}`); no new code. What changed is the order: an end other
  than finished with no sign yet of a stop is held for `end_settle_s` (15 s, a relay
  setting) for a cancelling code to arrive, the delivery job showing what it showed; while
  held the job is live, so the connector's syncs are not held and the code arrives within a
  second of the printer sending it. It is told apart from a stop asked through the page (the
  relay knows it sent that one: `stopped_by` the user) and from a failure (no cancelling code
  within the 15 s). The benches of the fast suites set it to 0 except in its own tests, which
  move the fake clock across it.
- *A fault with no sentence shows no blank*: the wizard's one place, `faultLine`, says the
  printer reports the code and gives no description of it, for a sentence that is missing,
  empty or blank.
- *PenguinSlicer's own hint* is data in the relay (`faults.HINTS`, each row dated when seen),
  carried as an optional `hint` on the contract's `printer_fault` and shown by the wizard
  under the printer's sentence, apart from it and marked as PenguinSlicer's. The contracts'
  word check now reads hints in the examples too.
- *The simulated printer* answers stops as the H2S did (the plain form refused, a stop with a
  `sequence_id` echoed and obeyed, a new answer `refuse`), ends a stopped print as the screen's
  stop was seen to end, keeps the printer's answers to commands out of its status, and plays
  the second print as `paused_while_preparing`, written by hand with its values.
**Sat 2026-12-05, the first real print: the card follows the printer's stage, and the
figures the printer sends are shown.** The H2S's first print from PenguinSlicer
([what it showed](../../orchestration/printer/h2s-messages.md#the-first-real-print-read-on-sat-2026-12-05))
went `PREPARE` for a second and then `RUNNING` for the rest, through six minutes of
homing, levelling and calibrating before its first layer; so the card, which followed the
main state, lit Printing ("Printing: Homing") from the start and never lit Heating, and no
heating stage came at all. The owner: what the printer goes through changes with the
filament and the print's instructions, so read nothing from one print's order; classify each
stage and let the card follow whatever order comes. Each row of the relay's stage table
(`printer_reading.STAGES`) now has a class, preparing, printing or waiting for a person, and
a mark; the delivery job has a new stage `preparing`, from the start's acknowledgement until
the printer says it prints (the stage `printing`, or a layer of this print's), and the
printer object a state `preparing` in place of `heating`. On the card the Heating step is one
step, Preparing, with the printer's own stage named beneath. Heating is not read from the
temperatures. In the same print the card said "not known yet" for the layer, the time left
and the expected finish for six minutes while the printer sent 0 of 74 and 18 minutes:
`printer_reading.this_prints` held the figures to be this print's only once the percent was
above 0 or a layer at least 1, so a print's own opening figures never counted. A stage of the
preparation, seen while the printer shows this print, now makes the figures this print's (the
print file's `M73 P0 R<minutes>` stands at its head, before the start instructions claim any
stage), and from then on 0 is shown as 0. With it: the stage table completed from Orca,
Bambu Studio and ha-bambulab (36 to 77 and 82, believed), 255 read as no stage, 29 worded
"Preparing the chamber"; the loaded spool read from the extruder's `snow` before
`ams.tray_now`, which the H2S sends as `"0"` with no AMS; an AMS HT slot's presence read from
`tray_exist_bits` from bit 16; and a printer paired by its address named by its model from
the serial number's first three characters. The research behind it is
[the research of Sat 2026-12-05](../../research/2026-12-05-bambu-printer-messages.md).

**Sat 2026-12-05: nothing outside the connector needs the access code.** `scenario-from-log`
refused to run without the printer's access code, because it searched every message for the
code before writing a scenario, and `printer-messages-secret` failed when the code was in
any message. The owner: "Why would the access code need to be found by a general search?
You should pretty much know where the access code potentially could be without knowing the
actual access code… I feel like this expectation of knowing the access code is flawed." The
evidence agrees: the access code is the password the connector presents, and the printer
does not send it back; the connector, which holds it, replaces it in every message before
passing it on (the connector's `printer_messages.py`, `ACCESS_CODE_MARK`,
`access_code_found`), and in the
9,621 real messages from the H2S on Sat 2026-12-05 it found the code in none. A guard that
needs the secret to prove the secret absent pushes the secret into places it would never
otherwise go. So `printer-messages-secret` is gone, and `scenario-from-log` takes no access
code and no settings folder: it protects a scenario by structure, replacing by their place
in the message what identifies a printer or a print, and says which messages carry the
connector's flag or mark. The same day's log showed the printer's own serial at
`print.upgrade_state.sn` in every status, so the serial is now found there and on the `ota`
module of `info.module[]` (`SERIAL=` still adds one); print ids (`task_id` and its kin), a
print's name in a `file`, `gcode_file` or `url`, the host of any URL and a Wi-Fi name joined
the tables. The connector's own replacement is unchanged.

**Sat 2026-12-05, the owner: the printer connector has no version number; a code id and a
build time say which code it runs.** The connector fetches its code at every start and
abilities decide what it can do, yet it showed and reported "version 1.1.0", which stayed
the same through a day of fixes: the owner started it again, saw "still 1.1.0" and took it
that nothing new was fetched, while the front server's log showed a different `code_of`
(`662dcc9b0373`, then `fd9f31483dc2`). The owner: "I feel like we should just not have a
version number, probably just a hash code and a build timestamp. It seems silly to maintain a
version number if we're really basically judging things on a short id." So the connector's
`VERSION` is gone. The **code id** is the existing `code_of`, twelve hexadecimal digits of
the hash of the packed code. The **build time** is the committer time, in UTC, of the last
commit that changed the packed files, read with git from the connector's folder when the
front server packs it, and none when there is no whole history (no git, no repository, a
shallow clone) or the files differ from that commit. That is the simplest source that
changes only when the code changes and is the same on every machine that packs a commit, with
nothing to raise by hand; a time from the files' dates would differ from one checkout to
another, and a packing time would change at every start. Its cost: a hosted image built
without the repository's history serves the code id alone, which still tells one code from
another; phase 3 may carry the history or the time into its image. The connector shows both
on its start line and in `status`, the build time in its own computer's zone ("The printer
connector (code fd9f31483dc2, built Sat 2026-12-05 14:03 PST) is running for PenguinSlicer
at …"), and sends both in its `User-Agent`, `penguinslicer-connector/<code id> (built <build
time>)`; the relay writes them on its lines (`code_of`, `build_time`, in place of
`connector_version`) and in the printer object (in place of `version`, which no page read),
and the front server's `start` line names the code id and build time it serves. The
telemetry body's `version` is retired, the first field retired under the contracts' new rule
(it stays in the table, marked). The wheel's file name and metadata keep `1.1.0` as a
placeholder that is never shown or compared, since every `connector.py` ever downloaded
names that file; the test with the real `uv` shows new code under the same name still runs
at the next start. Old and new: a connector of before against the relay of now shows its code
as not known, its `connector_started` line still carrying its own `code_of`; a connector of
now against a relay of before shows there as version `unknown`. The remedy of
`delivery.start_without_instance` no longer says "the current version". The approved design
of Thu 2026-12-03 says "A version number decides nothing" and names none for the connector;
this takes the version number away altogether, and its pull request says so.
