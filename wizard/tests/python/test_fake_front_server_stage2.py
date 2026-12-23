"""The browser tests' fake front server answers stage 2 of the plan before other Onshape groups as
the Node fake does (tests/fake-front-server-stage2.test.js): the printers list, the six writes and
the fetch of a printer's three values from the examples to be built, a refusal a test asks for,
the pairing routes retired when asked, and as a front server of before or of stage 1, which knows
none of them. No browser: the fake's own server on a port the system chooses, read with urllib."""
import base64
import json
import re
import urllib.error
from pathlib import Path
import urllib.request

import pytest

from tests_browser.fake_front_server import (
    DRAWN_PICTURE, PRINTERS_REFUSALS, VERSION, FakeFrontServer, example, printers_example,
)

VERSION_META = '<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">'
GROUP = {"X-PenguinSlicer-Group": example("wizard-front/me.json")["groups"][0]["id"]}
MARKED = {**GROUP, "X-PenguinSlicer-Wizard": "1"}
DEFAULTS = [
    ("GET", "/api/printers", 200, "printers.json"),
    ("GET", "/api/printers?slice=5e2b8c19", 200, "printers-for-plate.json"),
    ("POST", "/api/printer/connectors", 201, "printer-connector-paired.json"),
    ("PATCH", "/api/printer/connectors/d3f8a61c09b27e450", 200, "printer-connector-renamed.json"),
    ("DELETE", "/api/printer/connectors/d3f8a61c09b27e450?pairing=2026-11-28T18%3A12%3A30Z", 200,
     "printer-removed.json"),
    ("POST", "/api/printer/printers", 202, "printer-add-accepted.json"),
    ("PATCH", "/api/printer/printers/p0c6f2a8e4d19b735", 200, "printer-updated.json"),
    ("DELETE", "/api/printer/printers/p0c6f2a8e4d19b735", 200, "printer-removed.json"),
    ("GET", "/api/printer/printers/p0c6f2a8e4d19b735/values", 200, "printer-values.json"),
    ("POST", "/api/printer/printers/p0c6f2a8e4d19b735/pictures", 202, "printer-picture-asked.json"),
]


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text(f"<html>{VERSION_META}</html>")
    return tmp_path


def ask(server, method, path, headers=None, body=b"{}"):
    headers = (MARKED if method != "GET" else GROUP) if headers is None else headers
    request = urllib.request.Request(server.url.rstrip("/") + path, method=method,
                                     data=body if method != "GET" else None, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            status, headers, body = answer.status, answer.headers, answer.read()
    except urllib.error.HTTPError as error:
        status, headers, body = error.code, error.headers, error.read()
    return status, headers["X-PenguinSlicer-Version"], headers["Cache-Control"], json.loads(body)


@pytest.mark.parametrize("method, path, status, file", DEFAULTS)
def test_each_new_request_answers_its_example_by_default(dist, method, path, status, file):
    with FakeFrontServer(dist, printer=True) as server:
        assert ask(server, method, path) == (status, VERSION, "no-store", printers_example(file))


def test_a_camera_picture_is_the_example_with_a_picture_a_browser_can_decode(dist):
    with FakeFrontServer(dist, printer=True) as server:
        status, _version, cache, body = ask(
            server, "GET", "/api/printer/printers/p0c6f2a8e4d19b735/pictures/i7c1e9a04b6d2f835")
    assert (status, cache) == (200, "no-store")
    assert base64.b64decode(body["data"]) == DRAWN_PICTURE.read_bytes()
    assert {**body, "data": None} == {**printers_example("printer-picture.json"), "data": None}


def test_a_front_server_of_before_or_of_stage_1_answers_every_new_request_404(dist):
    for options in ({"before": True}, {"printers_before": True}):
        with FakeFrontServer(dist, printer=True, **options) as server:
            for method, path, _status, _file in DEFAULTS:
                status, _version, _cache, body = ask(server, method, path)
                assert (status, body["code"]) == (404, "front.no_such_request"), (options, path)


def test_a_front_server_of_phase_2_knows_none_of_them(dist):
    with FakeFrontServer(dist) as server:
        assert ask(server, "GET", "/api/printers")[0] == 404


def test_a_request_without_the_onshape_group_is_refused(dist):
    with FakeFrontServer(dist, printer=True) as server:
        status, _version, _cache, body = ask(server, "GET", "/api/printers", headers={})
        assert (status, body["code"]) == (403, "front.group_not_allowed")


def test_a_change_without_the_wizards_mark_is_refused(dist):
    with FakeFrontServer(dist, printer=True) as server:
        status, _version, _cache, body = ask(server, "PATCH", "/api/printer/printers/p0c6f2a8e4d19b735",
                                             headers=GROUP)
        assert (status, body["code"]) == (403, "front.not_from_wizard")


def test_a_refusal_asked_for_is_met_once(dist):
    with FakeFrontServer(dist, printer=True) as server:
        server.refuse_printers("POST", "/api/printer/printers", "printer-serial-invalid.json")
        assert ask(server, "POST", "/api/printer/printers")[::3] == \
            (422, printers_example("printer-serial-invalid.json"))
        assert ask(server, "POST", "/api/printer/printers")[0] == 202
        with pytest.raises(ValueError):
            server.refuse_printers("POST", "/api/printer/printers", "printers.json")


@pytest.mark.parametrize("kwargs", [{}, {"pairing_retired": True}])
def test_a_front_server_of_now_has_retired_the_pairing_routes(dist, kwargs):
    with FakeFrontServer(dist, printer=True, **kwargs) as server:
        for method in ("POST", "DELETE"):
            assert ask(server, method, "/api/printer/pairing")[::3] == \
                (404, printers_example("printer-pairing-retired.json"))


@pytest.mark.parametrize("kwargs", [{"printers_before": True}, {"pairing_retired": False}])
def test_a_front_server_of_stage_1_or_one_a_test_keeps_them_on_answers_the_pairing_routes(dist, kwargs):
    with FakeFrontServer(dist, printer=True, **kwargs) as server:
        assert ask(server, "POST", "/api/printer/pairing")[0] != 404


def test_the_refusals_statuses_equal_the_node_fakes():
    text = (Path(__file__).resolve().parents[1] / "fakes" / "front_server.js").read_text(encoding="utf-8")
    block = text.split("export const PRINTERS_REFUSALS = {", 1)[1].split("};", 1)[0]
    pairs = {name: int(status) for name, status in re.findall(r"'([\w.-]+)': (\d{3})", block)}
    assert pairs == PRINTERS_REFUSALS
