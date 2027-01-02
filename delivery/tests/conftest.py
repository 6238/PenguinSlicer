"""No connector's process of the harness (harness/) outlives the test that started it. A failed test shows the last lines between it and each of its connectors."""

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
