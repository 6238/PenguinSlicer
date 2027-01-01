"""The browser tests' fake front server answers stage 1 of the plan before other Onshape groups as
the Node fake does: the merged configuration (`shape=new`) of an Onshape group with no differences,
the table of settings in format 2, the catalog entries worked out from the request and the offered
catalog filaments; and as a front server of before, which knows none of them. Its answers equal the
Node fake's, which tests/fake-front-server-stage1.test.js holds. No browser: the fake's own server
on a port the system chooses, read with urllib."""
import json
import urllib.error
import urllib.request

import pytest

from tests_browser.fake_front_server import (
    BEFORE_VERSION, VERSION, FakeFrontServer, built_in_default_answer, catalog_entries_for, choosing_example, example,
    settings_table_2,
)

VERSION_META = '<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">'
MARK = {"X-PenguinSlicer-Wizard": "1"}
ME = choosing_example("wizard-front/me.json")
TODAYS_CONFIGURATION = {"configuration": example("configuration-default.json"), "source": "default",
                        "name": "PenguinSlicer default", "revision": None}
UNUSABLE = example("wizard-front/configuration-unusable.json")
TARGET = {"printer": "Bambu Lab H2S 0.6 nozzle", "nozzle_flow": "high_flow"}


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text(f"<html>{VERSION_META}</html>")
    return tmp_path


def ask(server, method, path, headers=None, body=b"{}"):
    headers = (MARK if method != "GET" else {}) if headers is None else headers
    request = urllib.request.Request(server.url.rstrip("/") + path, method=method,
                                     data=body if method != "GET" else None, headers=headers)
    try:
        with urllib.request.urlopen(request) as answer:
            status, headers, body = answer.status, answer.headers, answer.read()
    except urllib.error.HTTPError as error:
        status, headers, body = error.code, error.headers, error.read()
    return status, headers["X-PenguinSlicer-Version"], json.loads(body)


def test_shape_new_answers_the_built_in_default_named_as_the_group_and_todays_answer_otherwise(dist):
    with FakeFrontServer(dist) as server:
        second = ME["groups"][1]
        assert ask(server, "GET", "/api/configuration?shape=new", {"X-PenguinSlicer-Group": second["id"]}) == \
            (200, VERSION, built_in_default_answer(second["name"]))
        answer = ask(server, "GET", "/api/configuration?shape=new")[2]
        assert answer == built_in_default_answer()
        assert [f["name"] for f in answer["configuration"]["filaments"]] == ["G-Flex PETG", "PETG", "PLA"]
        assert ask(server, "GET", "/api/configuration")[2] == TODAYS_CONFIGURATION
        assert ask(server, "GET", "/api/configuration?shape=old")[2] == TODAYS_CONFIGURATION


def test_a_configuration_a_test_sets_or_keeps_has_the_name_of_the_one_asked(dist):
    alone = {"X-PenguinSlicer-Group": ME["user"]["id"]}
    with FakeFrontServer(dist) as server:
        server.configuration_new = answer = built_in_default_answer("Made up")
        assert ask(server, "GET", "/api/configuration?shape=new", alone)[2] == {**answer, "name": "Only me"}
        assert ask(server, "GET", "/api/configuration?shape=new")[2] == answer
    with FakeFrontServer(dist, keeps_configuration=True) as server:
        for asked in ME["configurations"]:
            kept = ask(server, "GET", "/api/configuration?shape=new", {"X-PenguinSlicer-Group": asked["id"]})[2]
            assert kept["name"] == asked["name"]


def test_the_unusable_form_is_answered_when_the_test_asks_for_it(dist):
    with FakeFrontServer(dist, configuration_unusable=True) as server:
        assert ask(server, "GET", "/api/configuration?shape=new")[2] == UNUSABLE
        assert ask(server, "GET", "/api/configuration")[2] == TODAYS_CONFIGURATION
        server.configuration_unusable = False
        assert ask(server, "GET", "/api/configuration?shape=new")[2] == built_in_default_answer()


def test_the_table_of_settings_in_format_2_is_answered_to_format_2_only(dist):
    with FakeFrontServer(dist) as server:
        table = settings_table_2()
        two = {s["name"]: s for s in example("settings-table-2.json")["settings"]}
        assert table["settings"] == [two.get(s["name"], s) for s in example("settings-table.json")["settings"]]
        assert next(s for s in table["settings"] if s["name"] == "layer_height")["follows_nozzle"] is True
        assert table["catalog"] == example("settings-table-2.json")["catalog"]
        assert ask(server, "GET", "/api/settings-table?format=2") == (200, VERSION, table)
        assert ask(server, "GET", "/api/settings-table")[2] == example("settings-table.json")
        assert ask(server, "GET", "/api/settings-table?format=1")[2] == example("settings-table.json")


def test_the_catalog_entries_are_worked_out_from_the_request(dist):
    request = {"printers": [TARGET, {"printer": "Bambu Lab X9 0.4 nozzle", "nozzle_flow": "standard"}],
               "filaments": ["Generic PETG", "Generic PLA", "Northwind PETG Matte"]}
    with FakeFrontServer(dist) as server:
        status, version, answer = ask(server, "POST", "/api/catalog/entries", body=json.dumps(request).encode())
        assert (status, version, answer) == (200, VERSION, catalog_entries_for(request))
        assert [(f["alias"], f["profiles"][0]["name"]) for f in answer["filaments"]] == \
            [("Generic PETG", "Generic PETG @BBL H2S"), ("Generic PLA", "Generic PLA @BBL H2S")]
        # as the real answer, fits on a printer type not asked, its High Flow fit marked
        assert answer["filaments"][0]["profiles"][1]["fits"][1] == \
            {"printer": "Bambu Lab P1S 0.4 nozzle", "nozzle_flow": "high_flow", "no_high_flow_form": True}
        assert answer["layers"] == {TARGET["printer"]: example("slice-http/catalog-entries.json")["layers"][TARGET["printer"]]}
        assert answer["process_values"]["0.24mm Balanced Quality @BBL H2S 0.6 nozzle"] == \
            example("settings-table.json")["process_values"]["0.24mm Balanced Quality @BBL H2S 0.6 nozzle"]
        assert answer["lost"] == {"printers": ["Bambu Lab X9 0.4 nozzle"], "filaments": ["Northwind PETG Matte"]}
        assert ask(server, "GET", "/api/catalog/offered") == (200, VERSION, example("slice-http/catalog-offered.json"))
        assert ask(server, "POST", "/api/catalog/entries", headers={})[2]["code"] == "front.not_from_wizard"


def test_a_front_server_of_before_ignores_the_new_reads_and_knows_no_catalog_route(dist):
    assert BEFORE_VERSION < VERSION
    with FakeFrontServer(dist, before=True) as server:
        assert ask(server, "GET", "/api/configuration?shape=new") == (200, BEFORE_VERSION, TODAYS_CONFIGURATION)
        assert ask(server, "GET", "/api/settings-table?format=2")[2] == example("settings-table.json")
        for method, path in (("POST", "/api/catalog/entries"), ("GET", "/api/catalog/offered"), ("GET", "/api/configurations")):
            status, version, body = ask(server, method, path)
            assert (status, version, body["code"]) == (404, BEFORE_VERSION, "front.no_such_request")
        # and it names no configurations and no last printer
        assert ask(server, "GET", "/api/me")[2] == {"user": ME["user"], "groups": ME["groups"]}
        server.serve_as_before(False)
        assert ask(server, "GET", "/api/configuration?shape=new") == (200, VERSION, built_in_default_answer())
        server.serve_as_before()
        assert ask(server, "GET", "/api/configuration?shape=new")[1] == BEFORE_VERSION
