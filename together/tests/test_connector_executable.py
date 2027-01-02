"""The printer connector as one executable, joined (delivery/connector-rust/README.md): the real
front server takes the signature of a connector version made by the build workflow's own script and
offers it, and the file,
downloaded with no sign-in, brings itself up to date, pairs and prints. It is the twin of
test_connector_file.py, and runs when the run is given an executable
(`make -C together test CONNECTOR=<path>`).

What no faster test shows: that the version `pack.py` writes, the real front server's loading, its
check of a signature and its answers, and the executable's own check, download and change of place agree,
and that the program so installed prints. Each of them is tested against a stand-in for the
others."""

import httpx
import pytest

from joined.page import Page
from joined.printer import (NO_LIMITS, PROGRAM, DownloadedProgram, connector_version, signed,
                            stamped)
from joined.servers import FrontServer
from tests.test_printer import paired, sliced, told

pytestmark = pytest.mark.skipif(not PROGRAM, reason="the run was given no executable (CONNECTOR)")
#: The code id and the build time of the one signed, and of the one a person has.
SERVED = ("0123456789ab", "2026-12-24T16:00:00Z")
BEFORE = ("ba9876543210", "2026-12-23T16:00:00Z")


@pytest.fixture
def front(tmp_path, slice_service):
    offered = tmp_path / "offered"
    offered.mkdir()
    version = connector_version(tmp_path / "version", *SERVED).rename(offered / "waiting")
    key, signature = signed((version / "version.json").read_bytes())
    (tmp_path / "keys.txt").write_text(f"{key}\n")
    front = FrontServer(tmp_path / "front", slice_service.url,
                        env={"PENGUIN_CONNECTOR_VERSION_DIR": offered,
                             "PENGUIN_CONNECTOR_KEYS_FILE": tmp_path / "keys.txt"})
    front.key = key
    try:
        front.start()
        said = httpx.post(f"{front.url}/connector/waiting", content=signature, trust_env=False,
                          timeout=None)
        assert said.status_code == 200, said.text
        yield front
    finally:
        front.close()


@pytest.fixture
def downloaded(tmp_path, front, simulated_printer):
    connector = DownloadedProgram(tmp_path / "downloads", front, simulated_printer)
    connector.ENVIRON = {**NO_LIMITS, "PENGUIN_CONNECTOR_PUBLIC_KEYS": front.key}
    try:
        yield connector
    finally:
        connector.close()


def test_the_executable_downloaded_from_the_front_server_updates_itself_pairs_and_prints(
        front, downloaded, simulated_printer):
    answer = downloaded.download()
    assert "Set-Cookie" not in answer.headers
    # The one a user downloaded before the last deploy.
    downloaded.program.write_bytes(stamped(answer.content, *BEFORE))
    page = Page(front).sign_in()
    try:
        _, printer_id = paired(page, front, downloaded, simulated_printer)
        assert downloaded.program.read_bytes() == answer.content
        started = told(front, "connector_started")
        assert (started["code_of"], started["fetched"]) == (SERVED[0], True)
        status, body, _ = page.send(sliced(page), printer=printer_id)
        assert status == 202, body
        page.delivery_stream(body["delivery"]["id"]).wait_closed()
        assert told(front, "job_ended")["ok"] is True
        assert len(simulated_printer.received()) == 1
    finally:
        page.close()
    assert downloaded.stop() == 0
