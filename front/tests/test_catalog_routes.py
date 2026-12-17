"""The catalog's pass-throughs (contracts/wizard-front-server.md, "To be built: the
configuration format 2, its history and the catalog", "The requests to be built"):
`GET /api/settings-table?format=2`, `POST /api/catalog/entries`, `GET /api/catalog/offered`
and `GET /api/filament-values`, each passing the slice service's answer on unchanged, gzip or
plain, signed in, for no Onshape group or with its check as its row says, and
`503 front.slice_unreachable` when the slice service does not answer. The page's
`POST /api/catalog/entries` reaches the slice service without `process_names`, which is the
front server's own (the plan's decision 6)."""

import gzip
import json

import pytest

from front_helpers import DEV_GROUP, Lines, front, sign_in
from penguin_front.catalog_routes import MAX_ENTRIES_REQUEST_BYTES
from slice_standin import EXAMPLES, TO_BE_BUILT

ENTRIES_REQUEST = (TO_BE_BUILT / "slice-http" / "catalog-entries-request.json").read_bytes()
#: The page's request: the example without `process_names`, as the page sends it.
PAGE_ENTRIES = json.dumps({key: value for key, value in json.loads(ENTRIES_REQUEST).items()
                           if key != "process_names"}).encode()
VALUES = {"alias": "Generic PETG", "printer": "Bambu Lab H2S 0.6 nozzle",
          "nozzle_flow": "high_flow"}
#: Each pass-through: (method, path the page asks, path the slice service is asked, the
#: example it answers, the page's body, the page's headers).
ROUTES = {
    "table": ("GET", "/api/settings-table?format=2", "/settings-table",
              TO_BE_BUILT / "settings-table-2.json", None, {}),
    "entries": ("POST", "/api/catalog/entries", "/catalog/entries",
                TO_BE_BUILT / "slice-http" / "catalog-entries.json", PAGE_ENTRIES,
                {"Content-Type": "application/json"}),
    "offered": ("GET", "/api/catalog/offered", "/catalog/offered",
                TO_BE_BUILT / "slice-http" / "catalog-offered.json", None, {}),
    "values": ("GET", "/api/filament-values?alias=Generic+PETG&printer=Bambu+Lab+H2S+0.6+nozzle"
               "&nozzle_flow=high_flow", "/filament-values",
               TO_BE_BUILT / "slice-http" / "filament-values.json", None, DEV_GROUP),
}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, standin):
    app = front(tmp_path, clock, log, PENGUIN_SLICE_URL=standin.url)
    yield app
    app.extensions["penguin_front"]["slice"].close()


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def ask(client, name, **headers):
    method, path, _to, _example, body, own = ROUTES[name]
    return client.open(path, method=method, data=body, headers={**own, **headers})


def asked(standin, name):
    return [r for r in standin.requests if r.path == ROUTES[name][2]]


# Passed through unchanged, plain or compressed.

@pytest.mark.parametrize("name", ROUTES)
def test_the_answer_is_the_slice_services_whole_and_unchanged(client, standin, name):
    answer = ask(client, name)
    assert answer.status_code == 200 and answer.mimetype == "application/json"
    assert answer.data == ROUTES[name][3].read_bytes()
    assert "Content-Encoding" not in answer.headers
    assert answer.headers["Vary"] == "Accept-Encoding"
    assert answer.headers["Cache-Control"] == "no-store"
    [sent] = asked(standin, name)
    assert sent.method == ROUTES[name][0] and sent.headers["accept-encoding"] == "identity"
    assert sent.user_key is None


@pytest.mark.parametrize("name", ROUTES)
def test_the_answer_is_compressed_when_the_browser_accepts_it(client, standin, name):
    answer = ask(client, name, **{"Accept-Encoding": "gzip, br"})
    assert answer.status_code == 200 and answer.headers["Content-Encoding"] == "gzip"
    assert gzip.decompress(answer.data) == ROUTES[name][3].read_bytes()
    assert asked(standin, name)[0].headers["accept-encoding"] == "gzip"


@pytest.mark.parametrize("name", ROUTES)
def test_the_slice_service_not_answering_is_front_slice_unreachable(client, standin, log,
                                                                     name):
    standin.unreachable()
    answer = ask(client, name)
    assert answer.status_code == 503
    report = answer.get_json()
    assert report["code"] == "front.slice_unreachable" and report["retryable"] is True
    assert log.events("error")[-1]["code"] == "front.slice_unreachable"


@pytest.mark.parametrize("name", ROUTES)
def test_without_a_sign_in_it_is_refused_and_the_slice_service_is_not_asked(app, standin,
                                                                           name):
    answer = ask(app.test_client(), name)
    assert answer.status_code == 401 and answer.get_json()["code"] == "front.not_signed_in"
    assert asked(standin, name) == []


@pytest.mark.parametrize("name", ROUTES)
def test_a_slice_service_of_before_has_its_refusal_passed_with_its_status(client, standin,
                                                                         name):
    # A slice service of before offers none of the new routes (`404 slice.bad_request`), and
    # serves format 1 whatever `format` says, both passed on as they came: the deploy order
    # (the slice service first) keeps a front server of this release from meeting one.
    standin.before = True
    answer = ask(client, name)
    if name == "table":
        assert answer.status_code == 200
        assert answer.data == (EXAMPLES / "settings-table.json").read_bytes()
    else:
        assert answer.status_code == 404 and answer.get_json()["code"] == "slice.bad_request"


# The table of settings: the format passed on.

@pytest.mark.parametrize("path, query", [
    ("/api/settings-table?format=2", "format=2"), ("/api/settings-table?format=1", "format=1"),
    ("/api/settings-table", ""), ("/api/settings-table?format=2&other=x", "format=2")])
def test_the_tables_format_is_passed_on_as_the_page_asked(client, standin, path, query):
    answer = client.get(path)
    assert answer.status_code == 200
    expected = (TO_BE_BUILT / "settings-table-2.json") if query == "format=2" \
        else (EXAMPLES / "settings-table.json")
    assert answer.data == expected.read_bytes()
    assert asked(standin, "table")[0].query == query


def test_a_format_the_slice_service_does_not_have_is_its_refusal_passed_on(client, standin):
    answer = client.get("/api/settings-table?format=3")
    assert answer.status_code == 400 and answer.get_json()["code"] == "slice.bad_request"
    assert asked(standin, "table")[0].query == "format=3"


# The catalog's entries: the page's request passed on, without `process_names`.

def test_the_pages_request_reaches_the_slice_service_byte_for_byte(client, standin):
    assert ask(client, "entries").status_code == 200
    [sent] = asked(standin, "entries")
    assert sent.body == PAGE_ENTRIES
    assert sent.headers["content-type"] == "application/json"


@pytest.mark.parametrize("body", [
    ENTRIES_REQUEST,
    # Written twice, or with an escape in its name: still the one field, still removed.
    b'{"printers": [], "process_names": ["a"], "filaments": [], "process_names": ["b"]}',
    b'{"printers": [], "filaments": ["Generic PETG"], "process\\u005fnames": ["a"]}',
    b'{"printers": [], "filaments": [], "process_names": "not even a list"}'])
def test_process_names_sent_by_a_page_is_removed_before_the_slice_service_is_asked(
        client, standin, body):
    answer = client.post("/api/catalog/entries", data=body,
                         headers={"Content-Type": "application/json"})
    assert answer.status_code == 200
    [sent] = asked(standin, "entries")
    passed = json.loads(sent.body)
    page = json.loads(body)
    page.pop("process_names", None)
    assert "process_names" not in passed and b"process" not in sent.body
    assert passed == page


@pytest.mark.parametrize("body", [b"", b"{not json", b"[]", b'"text"', b"null",
                                  b"[" * 100_000 + b"]" * 100_000])
def test_a_body_that_is_not_a_json_object_is_refused_before_the_slice_service_is_asked(
        client, standin, body):
    answer = client.post("/api/catalog/entries", data=body,
                         headers={"Content-Type": "application/json"})
    assert answer.status_code == 400 and answer.get_json()["code"] == "front.bad_request"
    assert asked(standin, "entries") == []


def test_a_body_past_its_bound_is_refused_before_it_is_read_whole(client, standin):
    body = json.dumps({"printers": [], "filaments": ["x" * MAX_ENTRIES_REQUEST_BYTES]})
    answer = client.post("/api/catalog/entries", data=body,
                         headers={"Content-Type": "application/json"})
    assert answer.status_code == 400 and answer.get_json()["code"] == "front.bad_request"
    assert asked(standin, "entries") == []


def test_a_body_at_its_bound_is_passed_on(client, standin):
    padding = MAX_ENTRIES_REQUEST_BYTES - len(b'{"printers": [], "filaments": [""]}')
    body = json.dumps({"printers": [], "filaments": ["x" * padding]}).encode()
    assert len(body) == MAX_ENTRIES_REQUEST_BYTES
    answer = client.post("/api/catalog/entries", data=body,
                         headers={"Content-Type": "application/json"})
    assert answer.status_code == 200 and asked(standin, "entries")[0].body == body


def test_the_slice_services_refusal_of_the_entries_is_passed_byte_for_byte(client, standin):
    report = {"code": "slice.bad_request", "message": "m", "remedy": "r", "retryable": False,
              "detail": "d"}
    standin.answer_next("POST", "/catalog/entries", 400, report)
    answer = ask(client, "entries")
    assert answer.status_code == 400 and answer.data == json.dumps(report).encode()


def test_the_entries_and_the_offered_catalog_act_for_no_onshape_group(client):
    for name in ("entries", "offered", "table"):
        answer = ask(client, name, **{"X-PenguinSlicer-Group": "a-group-of-nobody"})
        assert answer.status_code == 200, name


@pytest.mark.parametrize("group", ["dev-group", "a-group-of-nobody", ""])
def test_an_onshape_group_sent_with_the_entries_is_ignored(client, standin, log, group):
    # The row says the request acts for no Onshape group; a page that sends the header anyway
    # (one of the user's, another, or an empty one) is answered as one that sends none.
    answer = ask(client, "entries", **{"X-PenguinSlicer-Group": group})
    assert answer.status_code == 200
    assert answer.data == ROUTES["entries"][3].read_bytes()
    [sent] = asked(standin, "entries")
    assert sent.body == PAGE_ENTRIES and sent.user_key is None
    assert "x-penguinslicer-group" not in sent.headers
    assert log.events("error") == [] and log.events("refused") == []


# A filament's values: the Onshape group checked, the three fields passed on.

def test_a_filaments_values_are_asked_with_the_pages_three_fields_and_nothing_else(
        client, standin):
    answer = client.get("/api/filament-values", query_string={**VALUES, "other": "x"},
                        headers=DEV_GROUP)
    assert answer.status_code == 200
    [sent] = asked(standin, "values")
    assert dict(part.split("=", 1) for part in sent.query.split("&")) == {
        "alias": "Generic+PETG", "printer": "Bambu+Lab+H2S+0.6+nozzle",
        "nozzle_flow": "high_flow"}


def test_a_field_the_page_left_out_is_left_out_and_the_slice_services_refusal_passed(
        client, standin):
    answer = client.get("/api/filament-values", query_string={"alias": "Generic PETG"},
                        headers=DEV_GROUP)
    assert answer.status_code == 400 and answer.get_json()["code"] == "slice.bad_request"
    assert asked(standin, "values")[0].query == "alias=Generic+PETG"


def test_an_unknown_filament_is_the_slice_services_report_passed_with_its_status(
        client, standin):
    standin.unknown_filaments.add("Northwind PETG Matte")
    answer = client.get("/api/filament-values",
                        query_string=dict(VALUES, alias="Northwind PETG Matte"),
                        headers=DEV_GROUP)
    assert answer.status_code == 404
    assert answer.get_json() == json.loads(
        (TO_BE_BUILT / "slice-http" / "unknown-filament.json").read_bytes())
    assert asked(standin, "values")[0].query.startswith("alias=Northwind")


@pytest.mark.parametrize("headers", [{}, {"X-PenguinSlicer-Group": "a-group-of-nobody"}])
def test_a_filaments_values_for_no_onshape_group_of_the_users_are_refused_unasked(
        client, standin, headers):
    answer = client.get("/api/filament-values", query_string=VALUES, headers=headers)
    assert answer.status_code == 403 and answer.get_json()["code"] == "front.group_not_allowed"
    assert asked(standin, "values") == []
