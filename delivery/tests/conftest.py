"""No connector's process of the harness (harness/) outlives the test that started it, and
the tests of random sequences run the Python connector without one (harness/in_process.py).
A failed test shows the last lines between it and each of its connectors."""

import os

import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    if report.when == 'call' and report.failed:
        from harness import wire

        said = wire.last_words()
        if said:
            load = ' '.join(f'{one:.1f}' for one in os.getloadavg())
            report.sections.append(('the connectors', f'load of the machine {load}\n{said}'))


@pytest.fixture(autouse=True)
def no_process_left_running():
    yield
    from harness import wire

    wire.end_all()


@pytest.fixture(autouse=True)
def random_sequences_in_this_process(request, monkeypatch):
    """Here and not in the tests: which sequences Hypothesis draws follows from their text."""
    if request.node.get_closest_marker('properties') is not None:
        from harness import in_process, wire

        monkeypatch.setattr(wire, 'chosen_connector', in_process.chosen_connector)
