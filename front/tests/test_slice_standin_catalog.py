"""The stand-in for the slice service answers the routes of the wider catalog and profiles
from their examples (contracts/slice-http-interface.md, "To be built: the wider catalog and
profiles"; contracts/examples/to-be-built/), each as the test sets it, and stands as a slice
service of before, which offers none of them."""

import gzip
import json

import httpx
import pytest

from front_fakes import loopback_client
from slice_standin import EXAMPLES, TO_BE_BUILT, SliceStandIn

ENTRIES_REQUEST = json.loads((TO_BE_BUILT / "slice-http" / "catalog-entries-request.json")
                             .read_text())
CHECK_REQUEST = json.loads((TO_BE_BUILT / "slice-http" / "profiles-check-request.json")
                           .read_text())
VALUES = {"alias": "Generic PETG", "printer": "Bambu Lab H2S 0.6 nozzle",
          "nozzle_flow": "high_flow"}


def _example(name):
    return json.loads((TO_BE_BUILT / name).read_text())


@pytest.fixture
def standin(clock):
    s = SliceStandIn(clock)
    s.start()
    yield s
    s.stop()


@pytest.fixture
def http(standin):
    with loopback_client(standin.url) as client:
        yield client


# The table of settings.

def test_the_table_in_format_2_is_the_examples_and_without_format_it_is_format_1(http):
    two = http.get("/settings-table?format=2", headers={"Accept-Encoding": "identity"})
    assert two.status_code == 200 and two.content == \
        (TO_BE_BUILT / "settings-table-2.json").read_bytes()
    for query in ("", "?format=1"):
        one = http.get(f"/settings-table{query}", headers={"Accept-Encoding": "identity"})
        assert one.content == (EXAMPLES / "settings-table.json").read_bytes()


def test_the_table_in_format_2_is_compressed_when_accepted(http):
    with http.stream("GET", "/settings-table?format=2",
                     headers={"Accept-Encoding": "gzip"}) as raw:
        assert raw.headers["Content-Encoding"] == "gzip"
        assert gzip.decompress(b"".join(raw.iter_raw())) == \
            (TO_BE_BUILT / "settings-table-2.json").read_bytes()


def test_a_format_the_table_does_not_have_is_a_bad_request(http):
    answer = http.get("/settings-table?format=3")
    assert answer.status_code == 400 and answer.json()["code"] == "slice.bad_request"


# The catalog.

def test_the_catalog_entries_answer_the_example(http):
    answer = http.post("/catalog/entries", json=ENTRIES_REQUEST)
    assert answer.status_code == 200
    assert answer.json() == _example("slice-http/catalog-entries.json")


@pytest.mark.parametrize("body", [b"{not json", b"[]", b'{"printers": []}',
                                  b'{"filaments": [], "printers": {}}'])
def test_catalog_entries_of_another_form_are_a_bad_request(http, body):
    answer = http.post("/catalog/entries", content=body,
                       headers={"Content-Type": "application/json"})
    assert answer.status_code == 400 and answer.json()["code"] == "slice.bad_request"


def test_the_offered_catalog_answers_the_example(http):
    answer = http.get("/catalog/offered")
    assert answer.status_code == 200
    assert answer.json() == _example("slice-http/catalog-offered.json")


# A filament's values.

def test_a_filaments_values_answer_the_example(http):
    answer = http.get("/filament-values", params=VALUES)
    assert answer.status_code == 200
    assert answer.json() == _example("slice-http/filament-values.json")


def test_an_alias_the_test_marks_unknown_is_the_unknown_filament_example(http, standin):
    standin.unknown_filaments.add("Northwind PETG Matte")
    answer = http.get("/filament-values", params=dict(VALUES, alias="Northwind PETG Matte"))
    assert answer.status_code == 404
    assert answer.json() == _example("slice-http/unknown-filament.json")


@pytest.mark.parametrize("change", [{"alias": None}, {"printer": None},
                                    {"nozzle_flow": None}, {"nozzle_flow": "fast"}])
def test_a_filaments_values_asked_without_a_field_are_a_bad_request(http, change):
    params = {k: v for k, v in dict(VALUES, **change).items() if v is not None}
    answer = http.get("/filament-values", params=params)
    assert answer.status_code == 400 and answer.json()["code"] == "slice.bad_request"


# The profiles' check.

def test_the_profiles_check_answers_no_problem_by_default(http):
    answer = http.post("/profiles/check", json=CHECK_REQUEST)
    assert answer.status_code == 200 and answer.json() == {"problems": []}


def test_the_profiles_check_set_to_refuse_answers_the_examples_problems(http, standin):
    standin.profiles_check = "refused"
    answer = http.post("/profiles/check", json=CHECK_REQUEST)
    assert answer.status_code == 200
    assert answer.json() == _example("slice-http/profiles-check.json")


def test_the_profiles_check_set_unreachable_cuts_the_connection(http, standin):
    standin.profiles_check = "unreachable"
    with pytest.raises(httpx.TransportError):
        http.post("/profiles/check", json=CHECK_REQUEST)
    # Only that route: the stand-in still answers the rest.
    assert http.get("/catalog/offered").status_code == 200


def test_a_profiles_check_of_another_form_is_a_bad_request(http):
    answer = http.post("/profiles/check", json={"printers": []})
    assert answer.status_code == 400 and answer.json()["code"] == "slice.bad_request"


# A slice service of before.

@pytest.mark.parametrize("method,path", [
    ("POST", "/catalog/entries"), ("GET", "/catalog/offered"),
    ("GET", "/filament-values?alias=a&printer=p&nozzle_flow=standard"),
    ("POST", "/profiles/check")])
def test_a_slice_service_of_before_offers_none_of_the_new_routes(http, standin, method, path):
    standin.before = True
    answer = http.request(method, path, json={"printers": [], "filaments": [],
                                              "profiles": []})
    assert answer.status_code == 404 and answer.json()["code"] == "slice.bad_request"


def test_a_slice_service_of_before_serves_format_1_whatever_format_says(http, standin):
    standin.before = True
    for query in ("?format=2", "?format=3"):
        answer = http.get(f"/settings-table{query}", headers={"Accept-Encoding": "identity"})
        assert answer.content == (EXAMPLES / "settings-table.json").read_bytes()
