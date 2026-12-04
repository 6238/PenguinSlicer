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
that `contracts/error-report.md`'s table "Fields" marks required. A `message` alone is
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

**T2.2 (PR-2): printer delivery's guides lose "beside the printer" here.** `README.md`'s
opening, its pairing case of a second code, its untaken-token case (which quoted the
wizard's old words), and the lines "the connector beside its printer", with
`README-details.md`'s no-port line and its pairing line, now say the printer connector and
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
