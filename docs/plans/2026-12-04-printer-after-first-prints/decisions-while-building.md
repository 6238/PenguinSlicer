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
