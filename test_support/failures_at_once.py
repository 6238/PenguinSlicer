"""A failure's reason is written when it happens, not at the end of the run: a pytest plugin,
`-p failures_at_once`. A run that is cut off keeps every reason it had found. The end of the run then
names the failed tests and does not say the reasons again."""

import pytest

_terminal = []


def pytest_configure(config):
    if not hasattr(config, "workerinput"):          # a side by side run's workers have no terminal
        _terminal[:] = [config]


@pytest.hookimpl(trylast=True)
def pytest_runtest_logreport(report):
    if not _terminal or not report.failed:
        return
    out = _terminal[0].pluginmanager.get_plugin("terminalreporter")
    out.ensure_newline()
    out.section(f"{report.when} of {report.nodeid}", red=True)
    out.write_line(report.longreprtext)
    for name, text in report.sections:
        out.write_sep("-", name)
        out.write_line(text.rstrip("\n"))
    out.flush()


@pytest.hookimpl(tryfirst=True)
def pytest_sessionfinish(session):
    if _terminal:
        session.config.option.tbstyle = "no"
