"""A case for tests/test_wall_clock_guard.py, run in a pytest of its own after
case_1_read_at_collection.py (its name ends in neither `_test.py` nor starts with
`test_`, so the suites never collect it): its module's teardown reads the wall clock after the last
test's own check, which must fail the end of the session, naming that test."""
import time

import pytest


@pytest.fixture(autouse=True, scope='module')
def reads_the_clock_after_the_last_test():
    yield
    time.monotonic()            # stands in for a thread the last test left running


def test_the_last_test():
    pass
