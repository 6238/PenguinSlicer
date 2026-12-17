"""GET /filament-values and POST /profiles/check through the HTTP interface (profile_routes.py),
and profile_check.filament_values: one catalog filament's values for one printer type and
nozzle, held to the contract's example, each refusal produced on purpose. No Orca run."""
import json

import pytest

from helpers import CONTRACTS
from penguin_slice import profile_check, profile_routes, settings_table
from profile_catalog import A1, H2S_06, small_catalog
from test_web import app_with, work  # noqa: F401 - a fixture

TO_BE_BUILT = CONTRACTS / "examples" / "to-be-built" / "slice-http"
H2S = "Bambu Lab H2S 0.6 nozzle"


def values_of(client, **query):
    return client.get("/filament-values", query_string=query)


class TestTheValues:
    def test_the_contracts_example(self):
        """filament-values.json is shortened: every field but `values` is the answer's, and each
        value it gives is the answer's."""
        example = json.loads((TO_BE_BUILT / "filament-values.json").read_text())
        answer = profile_check.filament_values("Generic PETG", H2S, "high_flow")
        assert {k: v for k, v in answer.items() if k != "values"} == {k: v for k, v in example.items() if k != "values"}
        assert {name: answer["values"][name] for name in example["values"]} == example["values"]

    def test_every_filament_setting_and_the_two_range_settings(self):
        answer = profile_check.filament_values("Generic PETG", H2S, "high_flow")
        names = [e["name"] for e in settings_table.load().data["filament_settings"]]
        assert list(answer["values"]) == names + list(profile_check.RANGE_SETTINGS)
        for entry in settings_table.load().data["filament_settings"]:
            value = answer["values"][entry["name"]]
            if entry["per_variant"]:
                assert isinstance(value, list) and len(value) == len(answer["variants"]), entry["name"]
            else:
                assert isinstance(value, str), entry["name"]

    def test_orcas_default_where_the_profile_holds_none(self):
        answer = profile_check.filament_values("Generic PETG", H2S, "high_flow")
        # Generic PETG's H2S profile holds no chamber temperature and no ironing flow.
        assert answer["values"]["chamber_temperature"] == "0"
        assert answer["values"]["filament_ironing_flow"] == ["nil", "nil"]

    def test_a_standard_only_printer_type(self, tmp_path):
        answer = profile_check.filament_values("Generic PETG", A1, "standard", small_catalog(tmp_path / "c"))
        assert (answer["filament_profile"], answer["variants"]) == ("Generic PETG @BBL A1", ["Direct Drive Standard"])
        assert answer["values"]["nozzle_temperature"] == ["250"]

    @pytest.mark.parametrize("alias, printer, flow, why", [
        ("Northwind PETG Matte", H2S_06, "high_flow", "the catalog does not hold the alias"),
        ("Generic PLA", A1, "standard", "the alias has no filament profile for that printer type and nozzle"),
        ("Generic PETG", A1, "high_flow", "the alias has no filament profile for that printer type and nozzle"),
        ("Generic PETG", "Bambu Lab Q9 0.4 nozzle", "standard",
         "the alias has no filament profile for that printer type and nozzle")])
    def test_unknown_filament(self, tmp_path, alias, printer, flow, why):
        with pytest.raises(profile_check.UnknownFilament) as caught:
            profile_check.filament_values(alias, printer, flow, small_catalog(tmp_path / "c"))
        assert caught.value.message == f"PenguinSlicer does not have the filament {alias} for this printer."
        assert caught.value.details == (f"filament-values: no filament profile of the alias {alias} fits {printer} "
                                        f"{flow}; {why}")


class TestTheRoutes:
    def test_filament_values_answers(self, work):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        answer = values_of(client, alias="Generic PETG", printer=H2S, nozzle_flow="high_flow")
        assert answer.status_code == 200
        assert answer.get_json() == profile_check.filament_values("Generic PETG", H2S, "high_flow")
        assert answer.headers["Cache-Control"] == "no-store"

    def test_the_contracts_example_of_an_unknown_filament(self, work):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        answer = values_of(client, alias="Northwind PETG Matte", printer=H2S, nozzle_flow="high_flow")
        example = json.loads((TO_BE_BUILT / "unknown-filament.json").read_text())
        body = answer.get_json()
        assert answer.status_code == 404
        assert body.pop("where") == {"stage": "checking"}          # every report of the slice service has it
        assert body == example

    @pytest.mark.parametrize("query", [{}, {"alias": "Generic PETG", "printer": H2S},
                                       {"alias": "Generic PETG", "printer": H2S, "nozzle_flow": "turbo"},
                                       {"alias": "", "printer": H2S, "nozzle_flow": "standard"}])
    def test_filament_values_without_its_three_fields(self, work, query):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        answer = values_of(client, **query)
        body = answer.get_json()
        assert answer.status_code == 400 and body["code"] == "slice.bad_request"
        assert body["detail"].startswith(profile_routes.VALUES_UNREADABLE_MESSAGE + "\nGET /filament-values with ")

    def test_profiles_check_answers_its_problems(self, work):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        body = {"printers": [], "profiles": [{"path": "filaments[0].profiles[0]", "alias": "Generic PETG",
                                              "filament_overrides": {"nozzle_temperature": "2400"}}]}
        answer = client.post("/profiles/check", json=body)
        assert answer.status_code == 200
        assert [(p["path"], p["setting"], p["limit"]) for p in answer.get_json()["problems"]] == [
            ("filaments[0].profiles[0]", "nozzle_temperature", "350")]
        assert client.post("/profiles/check", json={"printers": [], "profiles": []}).get_json() == {"problems": []}

    @pytest.mark.parametrize("data", [b"not json", b'{"printers": []}', b"[" * 100_000])
    def test_profiles_check_of_another_form(self, work, data):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        answer = client.post("/profiles/check", data=data, content_type="application/json")
        assert answer.status_code == 400 and answer.get_json()["code"] == "slice.bad_request"

    def test_profiles_check_over_512_kb(self, work):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        answer = client.post("/profiles/check", data=b" " * (profile_routes.MAX_CHECK_BYTES + 1),
                             content_type="application/json")
        assert answer.status_code == 413 and answer.get_json()["code"] == "slice.bad_request"
        assert "524,289 bytes, cap 524,288" in answer.get_json()["detail"]

    def test_each_route_writes_one_line_without_a_value(self, work):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        buffer = client.application.extensions["penguin_slice_log_buffer"]
        client.post("/profiles/check", json={"printers": [], "profiles": [
            {"path": "p", "alias": "Generic PETG", "filament_overrides": {"nozzle_temperature": "2399"}}]})
        values_of(client, alias="Generic PETG", printer=H2S, nozzle_flow="high_flow")
        lines = [line for line in buffer.read(0)["lines"] if line.get("event") in ("profiles_check", "filament_values")]
        assert [(line["event"], line["http_status"]) for line in lines] == [("profiles_check", 200),
                                                                          ("filament_values", 200)]
        assert lines[0]["codes"] == ["slice.bad_filament_overrides"]
        assert lines[0]["error_detail"] == "filament_overrides: nozzle_temperature 2399 is above the table's max 350"

    def test_a_refusal_writes_the_line_of_a_refusal(self, work):  # noqa: F811
        client, _pool, _parts = app_with(work, upload_box=False)
        buffer = client.application.extensions["penguin_slice_log_buffer"]
        values_of(client, alias="Northwind PETG", printer=H2S, nozzle_flow="high_flow")
        client.post("/profiles/check", data=b"[]", content_type="application/json")
        lines = [line for line in buffer.read(0)["lines"] if line.get("event") == "slice_http_refused"]
        assert [(line["path"], line["http_status"], line["error_code"]) for line in lines] == [
            ("/filament-values", 404, "slice.unknown_filament"), ("/profiles/check", 400, "slice.bad_request")]
