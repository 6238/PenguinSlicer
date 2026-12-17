"""The browser tests' fake front server answers stage 1 of the plan before other Onshape groups as
the Node fake does: the merged configuration (`shape=new`), the table of settings in format 2 and
the catalog's two pass-throughs, each the example of contracts/examples/to-be-built/, whole; and
as a front server of before, which knows none of them. No browser: the fake's own server on a port
the system chooses, read with urllib."""
import json
import urllib.error
import urllib.request

import pytest

from tests_browser.fake_front_server import BEFORE_VERSION, VERSION, FakeFrontServer, example

VERSION_META = '<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">'
MARK = {"X-PenguinSlicer-Wizard": "1"}
TODAYS_CONFIGURATION = {"configuration": example("configuration-default.json"), "source": "default",
                        "name": "PenguinSlicer default", "revision": None}
NEW = example("to-be-built/wizard-front/configuration-new.json")
UNUSABLE = example("to-be-built/wizard-front/configuration-unusable.json")


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text(f"<html>{VERSION_META}</html>")
    return tmp_path


def ask(server, method, path, headers=None):
    headers = (MARK if method != "GET" else {}) if headers is None else headers
    request = urllib.request.Request(server.url.rstrip("/") + path, method=method,
                                     data=b"{}" if method != "GET" else None, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            status, headers, body = answer.status, answer.headers, answer.read()
    except urllib.error.HTTPError as error:
        status, headers, body = error.code, error.headers, error.read()
    return status, headers["X-PenguinSlicer-Version"], json.loads(body)


def test_the_merged_configuration_is_answered_to_shape_new_and_todays_answer_otherwise(dist):
    with FakeFrontServer(dist) as server:
        assert ask(server, "GET", "/api/configuration?shape=new") == (200, VERSION, NEW)
        assert ask(server, "GET", "/api/configuration")[2] == TODAYS_CONFIGURATION
        assert ask(server, "GET", "/api/configuration?shape=old")[2] == TODAYS_CONFIGURATION


def test_the_unusable_form_is_answered_when_the_test_asks_for_it(dist):
    with FakeFrontServer(dist, configuration_unusable=True) as server:
        assert ask(server, "GET", "/api/configuration?shape=new")[2] == UNUSABLE
        assert ask(server, "GET", "/api/configuration")[2] == TODAYS_CONFIGURATION
        server.configuration_unusable = False
        assert ask(server, "GET", "/api/configuration?shape=new")[2] == NEW


def test_the_table_of_settings_in_format_2_is_answered_to_format_2_only(dist):
    with FakeFrontServer(dist) as server:
        assert ask(server, "GET", "/api/settings-table?format=2") == (200, VERSION, example("to-be-built/settings-table-2.json"))
        assert ask(server, "GET", "/api/settings-table")[2] == example("settings-table.json")
        assert ask(server, "GET", "/api/settings-table?format=1")[2] == example("settings-table.json")


def test_the_catalogs_entries_and_offered_filaments_are_the_slice_services_examples(dist):
    with FakeFrontServer(dist) as server:
        assert ask(server, "POST", "/api/catalog/entries") == (200, VERSION, example("to-be-built/slice-http/catalog-entries.json"))
        assert ask(server, "GET", "/api/catalog/offered") == (200, VERSION, example("to-be-built/slice-http/catalog-offered.json"))
        assert ask(server, "POST", "/api/catalog/entries", headers={})[2]["code"] == "front.not_from_wizard"


def test_a_front_server_of_before_ignores_the_new_reads_and_knows_no_catalog_route(dist):
    assert BEFORE_VERSION < VERSION
    with FakeFrontServer(dist, before=True) as server:
        assert ask(server, "GET", "/api/configuration?shape=new") == (200, BEFORE_VERSION, TODAYS_CONFIGURATION)
        assert ask(server, "GET", "/api/settings-table?format=2")[2] == example("settings-table.json")
        for method, path in (("POST", "/api/catalog/entries"), ("GET", "/api/catalog/offered")):
            status, version, body = ask(server, method, path)
            assert (status, version, body["code"]) == (404, BEFORE_VERSION, "front.no_such_request")
        assert ask(server, "GET", "/api/me")[2] == example("wizard-front/me.json")
        server.serve_as_before(False)
        assert ask(server, "GET", "/api/configuration?shape=new") == (200, VERSION, NEW)
        server.serve_as_before()
        assert ask(server, "GET", "/api/configuration?shape=new")[1] == BEFORE_VERSION
