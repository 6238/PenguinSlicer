"""Branch coverage of a run on several processes (`make coverage`): a pytest plugin,
`-p covered`, that measures in each process that runs tests from before any module of the code
is imported, and leaves its figures in a file of its own for `coverage combine`. COVERAGE_RC
names the project's file with coverage's settings."""

import os

import coverage

_measured = None


def pytest_load_initial_conftests(early_config):
    global _measured
    if early_config.known_args_namespace.numprocesses and "PYTEST_XDIST_WORKER" not in os.environ:
        return                      # it only hands the tests out
    _measured = coverage.Coverage(config_file=os.environ["COVERAGE_RC"], data_suffix=True)
    _measured.start()


def pytest_unconfigure():
    if _measured is not None:
        _measured.stop()
        _measured.save()
