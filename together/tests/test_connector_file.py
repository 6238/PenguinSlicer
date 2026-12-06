"""The printer connector's file, joined (delivery/README-details.md, "`connector.py`"): the
real front server hands out `connector.py` and the connector's code from the checkout's
`delivery/connector/`, and the file, downloaded with no sign-in and started with this
machine's `uv`, fetches that code and pairs as a person's computer would.

One test. Each rule it passes through is held by a fast test of its owner: the front server's
two routes, their refusals and the packing at start (`front/tests/test_connector_files.py`);
`connector.py` fetching, picking up changed code and falling back to its copy, with the real
`uv` over a toy package (`delivery/connector/tests/uv/`); the commands' words and the screen
(`delivery/connector/tests/`). What only the real parts together show is said at the test.

`uv` reaches nothing but loopback: the connector's pinned dependencies come from the folder of
wheels `make -C together install` wrote (`joined.printer.CONNECTOR_WHEELS`), never from the
package index. Every interval is the run's (`joined.printer.CONNECTOR_INTERVALS`).
"""

import re

import pytest

from joined.page import Page
from joined.printer import FetchedConnector

#: The line `connector.py` says when it runs the copy on the computer.
FALLBACK = ("Could not fetch the printer connector's latest code; running the copy on this "
            "computer.")


@pytest.fixture
def fetched(tmp_path, front_server, simulated_printer):
    connector = FetchedConnector(tmp_path / "downloads", front_server, simulated_printer)
    try:
        yield connector
    finally:
        connector.close()


def test_connector_py_downloaded_from_the_front_server_runs_with_the_real_uv_and_pairs(
        front_server, fetched, simulated_printer):
    """What no faster test can show: that the wheel the real front server packs from the
    checkout's connector holds everything the connector needs to run, and that the real `uv`
    takes the real front server's file and its wheel route as it serves them. The fast tests
    run the connector from its source folder and `uv` over a toy package, so a file missing
    from the wheel, or a header `uv` will not take, would pass every one of them and stop
    every person's install."""
    answer = fetched.download()
    assert "Set-Cookie" not in answer.headers
    # Not hosted and told no address: the file names the address it was downloaded from.
    assert f'ADDRESS = "{front_server.url}"' in answer.text
    # `pair`, run from the fetched code: it reaches the simulated printer through every step of
    # the connection check and keeps its settings beside the file.
    code = fetched.pair()
    assert FALLBACK not in (fetched.folder / "pair.log").read_text()
    assert (fetched.folder / FetchedConnector.SETTINGS / "config.toml").is_file()
    simulated_printer.wait_for(r"mqtt login accepted", "the printer's word that pair logged in")
    # `run`, fetched again at its start, pairs with the front server it came from.
    mark = front_server.running.mark()
    fetched.start()
    page = Page(front_server).sign_in()
    try:
        front_server.running.wait_for_event("connector_request", route="pair", status=404,
                                            since=mark)
        status, body, _ = page.pair(code)
        assert status == 201, body
        front_server.running.wait_for_event("token_collected", since=mark)
        front_server.running.wait_for_event("connector_request", route="sync", status=200,
                                            since=mark)
        fetched.wait_for(r"paired with PenguinSlicer", "the connector's word that it is paired")
    finally:
        page.close()
    started = front_server.running.wait_for_event("connector_started", component="connector")
    assert started["fetched"] is True and re.fullmatch(r"[0-9a-f]{12}", started["code_of"])
    # The code id the packed wheel holds is the one on the screen's start line and in the
    # User-Agent the relay read (its build time depends on the checkout's state, so is not
    # compared here).
    assert any(f"The printer connector (code {started['code_of']}, " in text
               for text in fetched.screen()), fetched.screen()
    synced = front_server.running.wait_for_event("connector_request", route="sync",
                                                 status=200, since=mark)
    assert synced["code_of"] == started["code_of"]
    assert fetched.stop() in (0, 130)
    assert not [text for text in fetched.screen() if FALLBACK in text]
