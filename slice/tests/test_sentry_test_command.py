"""`python -m penguin_slice sentry-test --mark M` (the plan's decision 7 and decision 18): one
error, fingerprint [slice, test], and one line, each ending in M, through the gate to a
loopback fake ingest; the DSN's key and a documentation-range address it plants never arrive;
it writes no record; it exits 1 on a drop."""
import json
import subprocess
import sys

from helpers import CONTRACTS, FAILSAFE_S
from penguin_slice.sentry import PLANTED_ADDRESS
from sentry_ingest import KEY, FakeIngest
from test_sentry_process import environment

MARK = "0123abcd4567"


def test_what_the_test_send_plants_is_the_shared_tables_slice_entry():
    """contracts/examples/sentry-test-planted.json, which the deploy command's `sentry-test`
    looks for in what it reads back (deploy/tests/test_sentry_read.py holds it to the same
    table); the DSN's key is planted besides."""
    table = json.loads((CONTRACTS / "examples" / "sentry-test-planted.json").read_text())
    assert table["senders"]["slice"] == {"address": PLANTED_ADDRESS}


def sentry_test(ingest, cwd):
    done = subprocess.run([sys.executable, "-m", "penguin_slice", "sentry-test", "--mark", MARK],
                          env=environment(ingest), cwd=cwd, capture_output=True, text=True, timeout=FAILSAFE_S)
    return done.returncode, done.stdout


def test_one_error_and_one_line_each_ending_in_the_mark_with_nothing_planted_arriving(tmp_path):
    here = tmp_path / "here"
    here.mkdir()
    with FakeIngest() as ingest:
        code, out = sentry_test(ingest, here)
        errors, lines, raw = ingest.errors(), ingest.log_items(), "".join(ingest.raw)
    assert code == 0, out
    (error,) = errors
    assert error["fingerprint"] == ["slice", "test"] and error["message"].endswith(MARK)
    assert error["message"].startswith("Test error from the slice service (release 999999999999)")
    (line,) = lines
    assert line["body"].endswith(MARK)
    assert KEY not in raw and PLANTED_ADDRESS not in raw
    assert "[removed]" in raw and "[address]" in raw
    assert list(here.iterdir()) == []                        # no record written


def test_a_refused_send_exits_one(tmp_path):
    with FakeIngest("refuse") as ingest:
        code, out = sentry_test(ingest, tmp_path)
    assert code == 1 and "dropped" in out
