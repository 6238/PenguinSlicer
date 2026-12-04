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
