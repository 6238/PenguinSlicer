"""A case for tests/test_wall_clock_guard.py, run in a pytest of its own (its name is not
test_*, so the suites never collect it): it reads the wall clock while it is imported, at
the collection of the tests, which must fail the first test of that run."""
import time

time.monotonic()


def test_the_first_test_after_the_collection():
    pass
