"""The printer connector's file, joined (delivery/README-details.md, "`connector.py`"): the
real front server hands out `connector.py` and the connector's code from the checkout's
`delivery/connector/`, and the file, downloaded with no sign-in and started with this
machine's `uv`, fetches that code at each start and pairs, prints and falls back to its copy
as a person's computer would.

The tests marked `connector_file` need `uv` and the public package index (or `uv`'s cache)
for the connector's five pinned dependencies, so they run only in
`make -C together test-connector-file`, never in `make -C together test`. The first test
needs neither and runs in both.
"""

import re
import shutil

import pytest

from joined.paths import ROOT
from joined.printer import FetchedConnector
from joined.servers import FrontServer

#: The sentence a front server not told its address answers `/connector.py` with
#: (front/README-details.md, "The printer connector's file and its code").
NOT_TOLD = ("This PenguinSlicer has not been told its own address, so it cannot hand out the "
            "printer connector. Set PENGUIN_BASE_URL to the address this page was opened at "
            "and start it again.")
#: The line `connector.py` says when it runs the copy on the computer.
FALLBACK = ("Could not fetch the printer connector's latest code; running the copy on this "
            "computer.")
CONNECTOR_DIR = ROOT / "delivery" / "connector"


def test_connector_py_is_refused_by_a_front_server_that_was_not_told_its_address(front_server):
    import httpx

    with httpx.Client(trust_env=False) as client:
        answer = client.get(f"{front_server.url}/connector.py")
    assert answer.status_code == 409, answer.text
    assert NOT_TOLD in answer.text
    front_server.running.wait_for_event("connector_py_refused")
    assert front_server.running.events("connector_address_not_set")


@pytest.fixture
def connector_dir(tmp_path):
    """A scratch copy of the checkout's connector folder: the package, its project and the
    template, for a test that changes the code the front server hands out."""
    copy = tmp_path / "connector-code"
    shutil.copytree(CONNECTOR_DIR / "penguin_delivery_connector",
                    copy / "penguin_delivery_connector",
                    ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("pyproject.toml", "connector.py"):
        shutil.copy2(CONNECTOR_DIR / name, copy / name)
    return copy


@pytest.fixture
def told_front(tmp_path, slice_service, connector_dir):
    """A front server told its own address, handing out the connector folder's copy."""
    front = FrontServer(tmp_path / "front", slice_service.url, with_its_address=True,
                        env={"PENGUIN_CONNECTOR_DIR": connector_dir})
    try:
        yield front.start()
    finally:
        front.close()


@pytest.fixture
def fetched(tmp_path, told_front, simulated_printer):
    connector = FetchedConnector(tmp_path / "downloads", told_front, simulated_printer)
    try:
        yield connector
    finally:
        connector.close()


@pytest.mark.connector_file
def test_connector_py_is_downloaded_without_sign_in_and_pairs_and_prints(told_front, fetched):
    from joined.page import Page
    from test_printer import sent, sliced

    answer = fetched.download()
    assert "Set-Cookie" not in answer.headers
    assert f'ADDRESS = "{told_front.url}"' in answer.text
    code = fetched.pair()
    assert (fetched.folder / FetchedConnector.SETTINGS / "config.toml").is_file()
    mark = told_front.running.mark()
    fetched.start()
    page = Page(told_front).sign_in()
    try:
        told_front.running.wait_for_event("connector_request", route="pair", status=404,
                                          since=mark)
        status, body, _ = page.pair(code)
        assert status == 201, body
        told_front.running.wait_for_event("token_collected", since=mark)
        told_front.running.wait_for_event("connector_request", route="sync", status=200,
                                          since=mark)
        fetched.wait_for(r"paired with PenguinSlicer", "the connector's word that it is paired")
        slice_id, _data = sliced(page)
        stream = page.delivery_stream(sent(page, slice_id)["id"]).wait_closed()
        assert stream.final["state"] == "done", stream.reports[-3:]
    finally:
        page.close()
    started = told_front.running.wait_for_event("connector_started", component="connector")
    assert started["fetched"] is True and re.fullmatch(r"[0-9a-f]{12}", started["code_of"])
    assert fetched.stop() in (0, 130)
    assert not [text for text in fetched.screen() if FALLBACK in text]


@pytest.mark.connector_file
def test_after_the_front_server_restarts_from_changed_code_the_next_start_runs_it(
        told_front, fetched, connector_dir):
    fetched.download()
    before = fetched.command("--help")
    assert before.returncode == 0, before.stdout + before.stderr
    assert "The printer connector" in before.stdout and "changed" not in before.stdout
    main = connector_dir / "penguin_delivery_connector" / "__main__.py"
    text = main.read_text()
    assert "description='The printer connector'" in text
    main.write_text(text.replace("description='The printer connector'",
                                 "description='The printer connector, changed'"))
    told_front.stop()
    told_front.restart()
    after = fetched.command("--help")
    assert after.returncode == 0, after.stdout + after.stderr
    assert "The printer connector, changed" in after.stdout, after.stdout
    assert FALLBACK not in after.stderr


@pytest.mark.connector_file
def test_with_the_front_server_stopped_the_connector_starts_from_its_copy_and_says_so(
        told_front, fetched):
    fetched.download()
    first = fetched.command("--help")
    assert first.returncode == 0 and FALLBACK not in first.stderr, first.stderr
    told_front.stop()
    alone = fetched.command("--help")
    assert alone.returncode == 0, alone.stdout + alone.stderr
    assert FALLBACK in alone.stderr, alone.stderr
    assert re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ", alone.stderr), alone.stderr
    assert "The printer connector" in alone.stdout
