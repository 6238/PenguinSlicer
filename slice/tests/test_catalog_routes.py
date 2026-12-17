"""POST /catalog/entries and GET /catalog/offered (contracts/slice-http-interface.md, "To be
built: the wider catalog and profiles"), against the real checked-in catalog: the answers held
to their examples' shapes, lost names, the route's bounds, and G-Flex PETG's own filament
profile in no list a user adds from."""
import gzip
import json

import pytest

from helpers import CONTRACTS
from penguin_slice import catalog_routes
from penguin_slice.catalog import load_catalog
from penguin_slice.settings_table import load
from test_web import app_with, assert_error_report, work  # noqa: F401 - a fixture

TO_BE_BUILT = CONTRACTS / "examples" / "to-be-built" / "slice-http"
REQUEST = json.loads((TO_BE_BUILT / "catalog-entries-request.json").read_text())
ENTRIES = json.loads((TO_BE_BUILT / "catalog-entries.json").read_text())
OFFERED = json.loads((TO_BE_BUILT / "catalog-offered.json").read_text())
G_FLEX = "Polymaker G-Flex PETG"


@pytest.fixture
def client(work):  # noqa: F811
    return app_with(work, upload_box=False)[0]


def entries(client, body):
    return client.post("/catalog/entries", data=json.dumps(body), content_type="application/json")


def keys(objects):
    return {key for obj in objects for key in obj}


class TestEntries:
    def test_the_examples_request_answers_in_the_examples_shape(self, client):
        answer = entries(client, REQUEST)
        assert answer.status_code == 200 and answer.mimetype == "application/json"
        body = answer.get_json()
        assert set(body) == set(ENTRIES)
        assert (body["format"], body["orca_version"]) == (1, load_catalog().orca_version)
        assert keys(body["filaments"]) == keys(ENTRIES["filaments"])
        assert keys(p for f in body["filaments"] for p in f["profiles"]) == {"name", "fits"}
        assert keys(body["processes"]) == keys(ENTRIES["processes"]) == keys(body["named_processes"])
        assert set(body["lost"]) == set(ENTRIES["lost"])

    def test_the_lost_names_are_those_the_catalog_does_not_hold(self, client):
        body = entries(client, dict(REQUEST, printers=REQUEST["printers"] + [
            {"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "high_flow"},
            {"printer": "Bambu Lab H2Z 0.4 nozzle", "nozzle_flow": "standard"}])).get_json()
        assert body["lost"] == {
            "printers": [{"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "high_flow"},
                         {"printer": "Bambu Lab H2Z 0.4 nozzle", "nozzle_flow": "standard"}],
            "filaments": ["Northwind PETG Matte"], "processes": ["0.21mm Made Up @BBL H2S 0.6 nozzle"]}
        assert [f["alias"] for f in body["filaments"]] == ["Generic PETG"]

    def test_the_rows_of_the_table_of_layers_their_sets_and_their_values(self, client):
        catalog = load_catalog()
        body = entries(client, REQUEST).get_json()
        assert body["layers"] == {name: catalog.layers["rows"][name]
                                  for name in ("Bambu Lab H2S 0.6 nozzle", "Bambu Lab H2S 0.2 nozzle")}
        named = sorted({row[w] for row in body["layers"].values() for w in ("thin", "medium", "thick")})
        assert [p["name"] for p in body["processes"]] == named
        for process in body["processes"]:
            entry = catalog.process_entry(process["name"])
            assert process == {"name": process["name"], "layer_height": entry["layer_height"], "fits": entry["fits"],
                               "standard_speeds_on_high_flow": entry["standard_speeds_on_high_flow"]}
        assert [p["name"] for p in body["named_processes"]] == ["0.24mm Balanced Quality @BBL H2S 0.6 nozzle"]
        assert set(body["process_values"]) == set(named) | {"0.24mm Balanced Quality @BBL H2S 0.6 nozzle"}
        settings = {entry["name"] for entry in load().data["settings"]}
        assert all(set(values) == settings for values in body["process_values"].values())

    def test_a_filament_names_every_profile_with_its_fits(self, client):
        catalog = load_catalog()
        body = entries(client, {"printers": [], "filaments": ["Generic PETG"]}).get_json()
        (petg,) = body["filaments"]
        assert (petg["vendor"], petg["material"], petg["offered"]) == ("Generic", "PETG", True)
        data = catalog.alias("Generic PETG")
        assert [p["name"] for p in petg["profiles"]] == sorted(data["profiles"])
        for profile in petg["profiles"]:
            assert profile["fits"] == data["profiles"][profile["name"]]["fits"]
        marked = [f for p in petg["profiles"] for f in p["fits"] if f.get("no_high_flow_form")]
        assert all(f["nozzle_flow"] == "high_flow" for f in marked)
        assert body["layers"] == {} and body["processes"] == [] and body["process_values"] == {}

    def test_g_flex_petgs_own_filament_profile_is_held_but_not_offered(self, client):
        body = entries(client, {"printers": [], "filaments": [G_FLEX]}).get_json()
        assert [(f["alias"], f["offered"]) for f in body["filaments"]] == [(G_FLEX, False)]

    def test_a_name_asked_twice_is_answered_once(self, client):
        pair = {"printer": "Bambu Lab H2S 0.4 nozzle", "nozzle_flow": "standard"}
        body = entries(client, {"printers": [pair, pair, dict(pair, nozzle_flow="high_flow")],
                                "filaments": ["Generic PLA", "Generic PLA"],
                                "process_names": ["0.20mm Standard @BBL H2S"] * 2}).get_json()
        assert list(body["layers"]) == ["Bambu Lab H2S 0.4 nozzle"]
        assert [f["alias"] for f in body["filaments"]] == ["Generic PLA"]
        assert [p["name"] for p in body["named_processes"]] == ["0.20mm Standard @BBL H2S"]

    @pytest.mark.parametrize("change, problem", [
        (lambda b, n: dict(b, printers=[{"printer": "P", "nozzle_flow": "standard"}] * (n + 1)),
         "printers holds {over} entries, more than {n}"),
        (lambda b, n: dict(b, filaments=["F"] * 101), "filaments holds 101 entries, more than 100"),
        (lambda b, n: dict(b, process_names=["P"] * 101), "process_names holds 101 entries, more than 100"),
        (lambda b, n: dict(b, filaments=["F" * 121]), "filaments holds a name of 121 characters, more than 120"),
        (lambda b, n: dict(b, process_names=["P" * 121]),
         "process_names holds a name of 121 characters, more than 120"),
        (lambda b, n: dict(b, printers=[{"printer": "P" * 121, "nozzle_flow": "standard"}]),
         "printers holds a name of 121 characters, more than 120"),
        (lambda b, n: dict(b, colour="red"), "it has fields the route does not have: 'colour'"),
        (lambda b, n: {"filaments": []}, "it lacks printers"),
        (lambda b, n: {"printers": []}, "it lacks filaments"),
        (lambda b, n: dict(b, printers="Bambu Lab H2S 0.4 nozzle"), "printers is not a list"),
        (lambda b, n: dict(b, printers=[{"printer": "P"}]),
         "printers holds an entry that is not a printer and a nozzle_flow, each text"),
        (lambda b, n: dict(b, printers=[{"printer": "P", "nozzle_flow": 1}]),
         "printers holds an entry that is not a printer and a nozzle_flow, each text"),
        (lambda b, n: dict(b, printers=[{"printer": "P", "nozzle_flow": "turbo"}]),
         "printers holds a nozzle_flow that is not \"standard\" or \"high_flow\" ('turbo')"),
        (lambda b, n: dict(b, filaments=[7]), "filaments holds a value that is not text"),
        (lambda b, n: dict(b, process_names="P"), "process_names is not a list"),
        (lambda b, n: [b], "the body is not a JSON object"),
    ])
    def test_past_the_bounds_or_of_another_shape_is_a_bad_request(self, client, change, problem):
        n = len(load_catalog().pairs)
        answer = entries(client, change(dict(REQUEST), n))
        assert answer.status_code == 400
        body = answer.get_json()
        assert_error_report(body, "slice.bad_request")
        assert body["detail"].endswith(f"POST /catalog/entries: {problem.format(n=n, over=n + 1)}")

    def test_at_the_bounds_is_answered(self, client):
        n = len(load_catalog().pairs)
        body = {"printers": [{"printer": "P", "nozzle_flow": "standard"}] * n, "filaments": ["F" * 120] * 100,
                "process_names": ["P" * 120] * 100}
        assert entries(client, body).status_code == 200

    def test_a_body_that_is_not_json_is_a_bad_request(self, client):
        answer = client.post("/catalog/entries", data=b"{not json", content_type="application/json")
        assert answer.status_code == 400 and answer.get_json()["code"] == "slice.bad_request"


class TestOffered:
    def test_every_offered_catalog_filament_sorted_in_the_examples_shape(self, client):
        catalog = load_catalog()
        answer = client.get("/catalog/offered")
        assert answer.status_code == 200 and "Content-Encoding" not in answer.headers
        body = answer.get_json()
        assert list(body) == list(OFFERED) and body["format"] == 1
        aliases = [f["alias"] for f in body["filaments"]]
        assert aliases == sorted(set(catalog.aliases()) - catalog.not_offered_aliases)
        assert keys(body["filaments"]) == keys(OFFERED["filaments"])
        assert keys(p for f in body["filaments"] for p in f["profiles"]) == {"name", "fits", "no_high_flow_form"}

    def test_g_flex_petgs_own_filament_profile_is_in_no_list_a_user_adds_from(self, client):
        body = client.get("/catalog/offered").get_json()
        assert G_FLEX not in [f["alias"] for f in body["filaments"]]
        assert not [p for f in body["filaments"] for p in f["profiles"] if p["name"].startswith(G_FLEX)]

    def test_a_profile_lists_its_printers_and_those_whose_high_flow_form_it_lacks_only_when_any(self, client):
        catalog = load_catalog()
        body = client.get("/catalog/offered").get_json()
        lacking = 0
        for filament in body["filaments"]:
            for profile in filament["profiles"]:
                fits = catalog.fit_entries(profile["name"])
                assert profile["fits"] == sorted({f["printer"] for f in fits})
                marked = sorted({f["printer"] for f in fits if f.get("no_high_flow_form")})
                assert profile.get("no_high_flow_form", []) == marked
                assert profile.get("no_high_flow_form") != []
                lacking += bool(marked)
        assert lacking

    @pytest.mark.parametrize("accept", ["gzip", "gzip, deflate, br"])
    def test_compressed_when_the_request_accepts_it(self, client, accept):
        plain = client.get("/catalog/offered").data
        answer = client.get("/catalog/offered", headers={"Accept-Encoding": accept})
        assert answer.headers["Content-Encoding"] == "gzip" and answer.headers["Vary"] == "Accept-Encoding"
        assert gzip.decompress(answer.data) == plain and len(answer.data) < len(plain) // 5


def test_the_answers_that_never_change_are_made_once(work, monkeypatch):  # noqa: F811
    """At the start (registering the routes), never again for a request."""
    catalog_routes.served.cache_clear()
    made = []
    real = catalog_routes._Served.__init__
    monkeypatch.setattr(catalog_routes._Served, "__init__", lambda self: made.append(1) or real(self))
    try:
        client = app_with(work, upload_box=False)[0]
        assert made == [1]
        for _ in range(3):
            client.get("/catalog/offered")
            client.get("/settings-table?format=2")
            entries(client, REQUEST)
        assert made == [1]
    finally:
        catalog_routes.served.cache_clear()
