"""The rules for every request (README-details.md, "Rules for every request" and "The
version, and old and new versions together"; contracts/wizard-front-server.md, "Rules for
every request")."""

import json
import re
from pathlib import Path

import pytest
from flask import abort

from front_helpers import Lines, environ
from penguin_front import docs
from penguin_front.app import create_app, json_body, page_file
from penguin_front.errors import FRONT_REPORTS, FrontError, error_report
from penguin_front.settings import Settings
from penguin_front.version import VERSION_FORM

CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "wizard-front-server.md"
VERSION = "20261127T221405Z-1a2b3c4"
REQUIRED = {"code": str, "message": str, "remedy": str, "retryable": bool, "detail": str}

#: The contract's requests the front server offers, as (method, path): with phase 2 built,
#: every phase 2 row of the contract's table, which the test below holds it to.
BUILT = {("GET", "/signin"), ("GET", "/api/me"), ("GET", "/app"), ("GET", "/app/"),
         ("GET", "/assets/<file>"),
         ("GET", "/api/configuration"), ("PUT", "/api/configuration"),
         ("GET", "/api/settings-table"), ("POST", "/api/parts"), ("POST", "/api/slices"),
         ("GET", "/api/slices/<slice>"), ("GET", "/api/slices/<slice>/events"),
         ("GET", "/api/slices/<slice>/summary"),
         ("GET", "/api/slices/<slice>/file"), ("POST", "/api/reports/failure"),
         ("POST", "/api/reports/drawing"),
         # Phase 3: signing in with Onshape and signing out; the health route.
         ("GET", "/signin/callback"), ("POST", "/api/signout"), ("GET", "/signed-out"),
         ("GET", "/health"), ("GET", "/health/joints"),
         # An old guide page's address, now a redirect to the documentation site.
         ("GET", "/guides/<guide>"),
         # The landing page, and the documentation site, for anyone with their address.
         ("GET", "/"),
         ("GET", "/docs"), ("GET", "/docs/"), ("GET", "/docs/<page>"),
         ("GET", "/docs/assets/<file>"),
         # The wizard's mark and the file for crawlers, which browsers and crawlers ask.
         ("GET", "/favicon.ico"), ("GET", "/robots.txt"),
         # Phase 4: a pick into a part, the page's lines and the small scripts.
         ("POST", "/api/onshape/parts"), ("POST", "/api/onshape/lines"),
         ("GET", "/open/<file>"),
         # Stage 1 of the plan before other Onshape groups: the file's preview, the Settings
         # step's check, the history's three requests, the catalog's pass-throughs and one
         # catalog filament's values.
         ("POST", "/api/configuration/file-preview"), ("POST", "/api/profiles/check"),
         ("GET", "/api/configuration/history"), ("GET", "/api/configuration/history/<entry>"),
         ("GET", "/api/configuration/history/<entry>/file"),
         ("POST", "/api/catalog/entries"), ("GET", "/api/catalog/offered"),
         ("GET", "/api/filament-values"),
         # Choosing a printer: every configuration of the user.
         ("GET", "/api/configurations")}
#: The stage 1 rows of the contract's table, every one built.
BUILT_STAGE_1 = {("POST", "/api/configuration/file-preview"), ("POST", "/api/profiles/check"),
                 ("GET", "/api/configuration/history"),
                 ("GET", "/api/configuration/history/<entry>"),
                 ("GET", "/api/configuration/history/<entry>/file"),
                 ("POST", "/api/catalog/entries"), ("GET", "/api/catalog/offered"),
                 ("GET", "/api/filament-values")}
#: The requests of stage 1 that are new shapes of requests built before it (`shape=new`, the
#: format 2 save, `format=2`), rows of the stage's own table and of the table at a glance.
NEW_SHAPES = {("GET", "/api/configuration"), ("PUT", "/api/configuration"),
              ("GET", "/api/settings-table")}
#: The phase 4 rows of the contract's table, every one built.
BUILT_PHASE_4 = {("POST", "/api/onshape/parts"), ("POST", "/api/onshape/lines"),
                 ("GET", "/open/<file>")}
#: The phase 3 rows of the contract's table that are built.
BUILT_PHASE_3 = {("GET", "/signin"), ("GET", "/signin/callback"), ("POST", "/api/signout"),
                 ("GET", "/signed-out"), ("GET", "/health"), ("GET", "/health/joints"),
                 ("GET", "/guides/<guide>"), ("GET", "/favicon.ico"), ("GET", "/robots.txt")}
#: The routes of the documentation site, the rows of phase "documentation" in the contract's
#: table (its section "The user documentation").
BUILT_DOCS = {("GET", "/"), ("GET", "/docs"), ("GET", "/docs/"), ("GET", "/docs/<page>"),
              ("GET", "/docs/assets/<file>")}
#: The requests whose answers are page files, marked to be kept, not `no-store`: the wizard's
#: page and files, the documentation site's pages and assets, and the redirects of the old
#: guide pages, each with its own cache.
PAGE_FILES = {("GET", "/"), ("GET", "/app"), ("GET", "/assets/<file>"), ("GET", "/docs"),
              ("GET", "/docs/<page>"), ("GET", "/docs/assets/<file>"),
              ("GET", "/guides/<guide>")}
#: The address of the documentation's stylesheet in this release.
DOCS_ASSET = "/docs/assets/" + next(name for name in docs.load().assets
                                    if name.startswith("docs."))


def as_built(text):
    """The contract's text without its sections headed "To be built", each running to the next
    heading of its level or above: what they describe is not yet the code's
    (contracts/README.md, "Shapes not yet built"). A `#` inside a fenced block is no heading."""
    kept, skipping, fenced = [], None, False
    for line in text.splitlines(keepends=True):
        if line.startswith("```"):
            fenced = not fenced
        heading = None if fenced else re.match(r"^(#+) ", line)
        if heading and skipping is not None and len(heading.group(1)) <= skipping:
            skipping = None
        if heading and skipping is None and line[heading.end():].startswith("To be built"):
            skipping = len(heading.group(1))
        if skipping is None:
            kept.append(line)
    return "".join(kept)


def contract_requests(contract=None):
    """The table "The requests at a glance" of `contract` (the contract's own text when none
    is given) as built, as {(method, path): phase}: a row under a heading "To be built" is
    not read."""
    contract = as_built(CONTRACT.read_text() if contract is None else contract)
    text = contract.split("## The requests at a glance", 1)[1].split("\n## ", 1)[0]
    rows = re.findall(r"^\| `([A-Z]+)` \| `([^`]+)` \| [^|]+ \| ([^|]+) \|$", text, re.M)
    return {(method, path): phase.strip() for method, path, phase in rows}


def offered(app):
    return {(method, rule.rule) for rule in app.url_map.iter_rules()
            for method in rule.methods - {"HEAD", "OPTIONS"}}


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log):
    settings = Settings.from_environ(environ(tmp_path))
    application = create_app(settings, clock=clock, log=log, version=VERSION)

    @application.post("/test/json")
    def echo():
        return {"got": json_body()}

    @application.get("/test/raise")
    def explode():
        raise RuntimeError("a fault planted by the test")

    @application.get("/test/refuse")
    def refuse():
        raise FrontError("front.bad_request", "a refusal planted by the test")

    @application.get("/test/abort/<int:status>")
    def http_failure(status):
        abort(status)

    @application.get("/test/page")
    def page():
        return page_file(application.response_class("<html></html>", mimetype="text/html"),
                         "private, no-cache")

    return application


@pytest.fixture
def client(app):
    return app.test_client()


def assert_error_report(answer, code, status):
    assert answer.status_code == status
    assert answer.headers["Content-Type"] == "application/json"
    report = answer.get_json()
    for field, kind in REQUIRED.items():
        assert isinstance(report[field], kind), field
    assert report["code"] == code
    assert report["retryable"] is FRONT_REPORTS[code]["retryable"]
    shown = report["message"] + report["remedy"]
    # "Onshape" only in the term "Onshape group" (contracts/error-report.md, "Rules").
    assert not re.search(r"Onshape(?! groups?\b)", shown)
    assert not re.search(r"student|mentor|team", shown, re.I)
    return report


# The requests at a glance.

def test_the_contracts_table_is_read_whole():
    table = contract_requests()
    # 30 since the print stop was built (PR-11).
    # 31 since the health route was built (phase 3); 32 with the report of the joints;
    # 33 with the guide pages; 36 with phase 4's three; 37 with the connection change; 39 with
    # the wizard's mark and the file for crawlers; 47 with stage 1's eight; 55 with stage 2's
    # eight; 59 with the documentation site's four; 60 with the warning answer; 62 with the
    # landing page and `/app/`; 66 with the connector version's six; 67 with the
<<<<<<< HEAD
    # configurations of the user; 69 with the two of a connector version's signature; 70 with the
    # former name of `windows.exe`.
    assert len(table) == 70 and table[("GET", "/api/me")] == "2"
=======
    # configurations of the user; 69 with the two of a connector version's signature; 72 with the
    # three of Claude connections.
    assert len(table) == 72 and table[("GET", "/api/me")] == "2"
>>>>>>> origin/claude/words
    assert len({request for request, phase in table.items() if phase == "stage 2"}) == 8
    assert {request for request, phase in table.items() if phase == "4"} == BUILT_PHASE_4
    assert {request for request, phase in table.items()
            if phase == "documentation"} == BUILT_DOCS
    assert {request for request, phase in table.items() if phase == "stage 1"} == BUILT_STAGE_1
    assert table[("GET", "/health")] == table[("GET", "/health/joints")] == "3"
    assert table[("POST", "/api/printer/print-stop")] == "5"
    assert table[("GET", "/signin")] == "2 (development identity), 3"


def test_a_to_be_built_table_among_the_requests_at_a_glance_is_not_read():
    # A row not yet built sits under a heading "To be built" (contracts/README.md), and
    # every count of the contract's requests is of the rows built.
    planted = ("## The requests at a glance\n\n"
               "| Method | Path | What | Phase |\n|---|---|---|---|\n"
               "| `GET` | `/api/printer` | the printer's status | 5 |\n\n"
               "### To be built: printer delivery after the first prints\n\n"
               "| Method | Path | What | Phase |\n|---|---|---|---|\n"
               "| `POST` | `/api/printer/print-stop` | stop a print | 5 |\n"
               "| `GET` | `/api/printer/mine` | the last one | 5 |\n\n"
               "## Rules for every request\n")
    assert contract_requests(planted) == {("GET", "/api/printer"): "5"}


def test_the_requests_offered_are_every_phase_2_request_and_the_built_phase_3_ones(
        tmp_path, clock, log):
    # Phase 2 is built: every phase 2 row of the contract's table is offered, and of phase 3
    # those of signing in and out, and nothing else, so a request dropped from both the
    # application and BUILT, or a phase 2 row added to the contract, fails here.
    application = create_app(Settings.from_environ(environ(tmp_path)),
                             clock=clock, log=log, version=VERSION)
    rows = contract_requests()
    phase_2 = {request for request, phase in rows.items() if phase.startswith("2")}
    assert BUILT_PHASE_3 <= {request for request, phase in rows.items() if "3" in phase}
    # Every request of stage 1 is a row of the stage's own table, and nothing else is offered.
    assert BUILT_STAGE_1 | NEW_SHAPES == set(stage_1_requests())
    assert offered(application) == BUILT == \
        phase_2 | BUILT_PHASE_3 | BUILT_PHASE_4 | BUILT_STAGE_1 | BUILT_DOCS | {
            request for request, phase in rows.items() if phase == "choosing a printer"}


def test_the_documentation_sites_routes_are_the_contracts():
    # In the contract's body, under "The user documentation", as headings and the answers'
    # list; the table's rows are held above.
    text = as_built(CONTRACT.read_text()).split("\n## The user documentation\n", 1)[1]
    assert "### `GET /docs`, `GET /docs/<page>`" in text
    assert "### `GET /docs/assets/<name>.<hash>.<ext>`" in text
    assert "- `GET /docs/`: `308` to `/docs`." in text


def stage_1_requests():
    """The rows of the contract's "The requests of format 2, the history and the catalog", as
    {(method, path): its "Onshape group" cell}, the path without its query."""
    text = CONTRACT.read_text().split("### The requests of format 2, the history and the catalog",
                                      1)[1].split("\n### ", 1)[0]
    rows = re.findall(r"^\| `([A-Z]+)` \| `([^`?]+)(?:\?[^`]*)?` \| [^|]+ \| ([^|]+) \|",
                      text, re.M)
    return {(method, path): group.strip() for method, path, group in rows}


def test_the_requests_of_stage_1_are_read_from_their_table():
    rows = stage_1_requests()
    assert rows[("GET", "/api/configuration/history/<entry>/file")] == "checked"
    assert rows[("GET", "/api/catalog/offered")] == "none"
    assert ("GET", "/api/filament-values") in rows and ("GET", "/api/configuration") in rows
    # The stage's rows whose method and path a phase row of the table at a glance holds are
    # the new shapes.
    phases = contract_requests()
    assert {request for request in rows if phases[request] != "stage 1"} == NEW_SHAPES


@pytest.mark.parametrize("method, path", [
    ("GET", "/nothing"), ("POST", "/api/nothing"), ("GET", "/api/slices/j1/cancel"),
    ("DELETE", "/api/slices/j1"), ("PUT", "/test/json"), ("GET", "/test/json"),
    ("OPTIONS", "/test/json"), ("OPTIONS", "*"), ("GET", "/test//raise"),
    ("GET", "/test/raise//"), ("GET", "/test/raise/"), ("PATCH", "/"),
])
def test_a_path_or_method_not_offered_is_front_no_such_request(client, log, method, path):
    answer = client.open(path, method=method)
    report = assert_error_report(answer, "front.no_such_request", 404)
    assert method in report["detail"]
    assert "Allow" not in answer.headers and "Location" not in answer.headers
    assert log.lines[-1]["event"] == "error" and log.lines[-1]["code"] == \
        "front.no_such_request"


@pytest.mark.parametrize("target, path_info, path", [
    ("//test/raise", "/test/raise", "//test/raise"),
    ("///test/raise", "/test/raise", "///test/raise"),
    ("http://h//test/raise?a=1", "/test/raise", "//test/raise"),
    ("test/raise", "test/raise", "test/raise"),
    ("/test/%2Fraise", "/test//raise", "/test/%2Fraise"),
])
def test_a_doubled_slash_anywhere_in_the_path_is_front_no_such_request(client, log, target,
                                                                       path_info, path):
    # The test client would read a path starting `//` as a host; the environment is set
    # directly, as waitress passes it for a request line `GET <target>`: the target whole,
    # the path with its leading slashes dropped (tests/test_server.py sends these through
    # waitress itself).
    answer = client.get("/", environ_overrides={"REQUEST_URI": target, "RAW_URI": target,
                                                "PATH_INFO": path_info})
    report = assert_error_report(answer, "front.no_such_request", 404)
    assert path in report["detail"] and "Location" not in answer.headers
    assert log.lines[-1]["path"] == path


def test_without_the_target_as_sent_the_servers_path_is_checked(client, log):
    answer = client.get("/", environ_overrides={"REQUEST_URI": None, "RAW_URI": None,
                                                "PATH_INFO": "/test//raise"})
    assert_error_report(answer, "front.no_such_request", 404)
    assert log.lines[-1]["path"] == "/test//raise"


# Answers.

@pytest.mark.parametrize("body", [b"", b"not json", b"{", b'{"a": NaN}', b"[1, Infinity]",
                                  b'{"a": 1e999}', b"[-1e400]",
                                  b'{"a": 1} trailing', b"\xff\xfe{}", b'"\xed\xa0\x80"',
                                  b"[" * 100_000, b"[" * 50_000 + b"]" * 50_000,
                                  b'{"a":' * 50_000 + b"1" + b"}" * 50_000])
def test_a_body_that_is_not_json_is_front_bad_request(client, log, body):
    answer = client.post("/test/json", data=body, content_type="application/json")
    report = assert_error_report(answer, "front.bad_request", 400)
    assert "JSON" in report["detail"]
    assert log.lines[-1]["code"] == "front.bad_request"


def test_a_json_body_is_read_whatever_its_content_type_says(client):
    for content_type in ("application/json", "text/plain", None):
        answer = client.post("/test/json", data=b'{"a": [1, 2.5, null]}',
                             content_type=content_type)
        assert answer.status_code == 200 and answer.get_json() == {"got": {"a": [1, 2.5, None]}}


def test_an_exception_inside_is_front_unexpected_and_its_trace_goes_to_the_log(client, log):
    answer = client.get("/test/raise")
    report = assert_error_report(answer, "front.unexpected", 500)
    line = log.lines[-1]
    assert line["event"] == "error" and line["code"] == "front.unexpected"
    assert "detail" not in line  # the report's detail says nothing the line needs
    assert "RuntimeError: a fault planted by the test" in line["trace"]
    assert "explode" in line["trace"]
    assert line["incident"] in report["detail"]
    assert "a fault planted" not in report["detail"] and "Traceback" not in report["detail"]


@pytest.mark.parametrize("status", [400, 411, 413, 431])
def test_a_request_the_web_framework_refuses_is_front_bad_request(client, status):
    report = assert_error_report(client.get(f"/test/abort/{status}"), "front.bad_request", 400)
    assert report["detail"].split("\n", 1)[1].startswith(str(status))


@pytest.mark.parametrize("status", [500, 503])
def test_a_server_failure_of_the_web_framework_is_front_unexpected(client, status):
    assert_error_report(client.get(f"/test/abort/{status}"), "front.unexpected", 500)


def test_each_unexpected_failure_has_its_own_incident(client, log):
    client.get("/test/raise")
    client.get("/test/raise")
    assert log.lines[-1]["incident"] != log.lines[-2]["incident"]


def test_a_front_error_raised_by_a_handler_is_answered_as_its_report(client, log):
    report = assert_error_report(client.get("/test/refuse"), "front.bad_request", 400)
    detail = "The server could not read this request.\na refusal planted by the test"
    assert report["detail"] == detail
    assert log.lines[-1] == {"event": "error", "code": "front.bad_request", "status": 400,
                             "method": "GET", "path": "/test/refuse", "detail": detail}


def test_the_page_version_is_written_in_the_line_when_it_has_the_versions_form(client, log):
    client.get("/nothing", headers={"X-PenguinSlicer-Page": VERSION})
    assert log.lines[-1]["page_version"] == VERSION
    client.get("/nothing", headers={"X-PenguinSlicer-Page": "x" * 500})
    assert "page_version" not in log.lines[-1]


@pytest.mark.parametrize("code", sorted(FRONT_REPORTS))
def test_every_report_of_the_front_server_has_its_fields_and_its_contract_status(code):
    report = error_report(code, "a detail")
    assert set(report) >= set(REQUIRED) and report["detail"].endswith("a detail")
    contract = CONTRACT.read_text().split("## The front server's error reports", 1)[1]
    row = re.search(rf"^\| `{re.escape(code)}` \| (`\d+`|\(in a report\)) \| [^|]+ \| "
                    r"(true|false) \|", contract, re.M)
    assert row, f"{code} is not in the contract"
    status = None if row[1] == "(in a report)" else int(row[1].strip("`"))
    assert FRONT_REPORTS[code]["status"] == status
    assert report["retryable"] is (row[2] == "true")


def test_an_error_report_can_say_where():
    report = error_report("front.bad_request", "d", where={"stage": "checking"})
    assert report["where"] == {"stage": "checking"} and "action" not in report


def test_an_error_report_can_name_its_action():
    assert error_report("front.bad_request", "d", action="slice_again")["action"] == \
        "slice_again"


# Not kept by any proxy or browser, and the version on every answer.

@pytest.mark.parametrize("method, path", [
    ("GET", "/nothing"), ("POST", "/test/json"), ("GET", "/test/raise"),
    ("GET", "/test/refuse"), ("HEAD", "/test/refuse"), ("OPTIONS", "/test/json"),
])
def test_every_answer_carries_the_version_and_no_store(client, method, path):
    answer = client.open(path, method=method, data=b"{}")
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION
    assert answer.headers["Cache-Control"] == "no-store"


def test_a_successful_answer_carries_the_version_and_no_store(client):
    answer = client.post("/test/json", data=b"{}")
    assert answer.status_code == 200
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION
    assert answer.headers["Cache-Control"] == "no-store"


def test_a_page_file_keeps_its_own_cache_control_and_still_carries_the_version(client):
    answer = client.get("/test/page")
    assert answer.headers["Cache-Control"] == "private, no-cache"
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION


def test_every_request_the_application_offers_carries_the_version_and_its_marking(app):
    client = app.test_client()
    for method, rule in offered(app):
        # The page files are answered as such only to a signed-in user, signed in again
        # before each request: `POST /api/signout`, met in any order, removes the cookie.
        client.get("/signin")
        path = re.sub(r"<[^>]+>", "x", rule).replace("/docs/assets/x", DOCS_ASSET).replace(
            "/assets/x", "/assets/panel.3f9a1c2b7e04.js").replace("/guides/x",
                                                                  "/guides/petg-profiles")
        answer = client.open(path, method=method, data=b"{}")
        assert answer.headers["X-PenguinSlicer-Version"] == VERSION, (method, rule)
        if (method, rule) in PAGE_FILES or rule == "/test/page":
            assert answer.headers["Cache-Control"] != "no-store", (method, rule)
        else:
            assert answer.headers["Cache-Control"] == "no-store", (method, rule)


def test_no_answer_lets_another_site_read_it(client):
    for path in ("/nothing", "/test/refuse", "/test/page"):
        answer = client.get(path, headers={"Origin": "https://other.example"})
        assert not [h for h in answer.headers.keys() if h.lower().startswith("access-control")]


def test_a_version_made_at_start_has_the_versions_form(tmp_path, clock, log):
    application = create_app(Settings.from_environ(environ(tmp_path)),
                             clock=clock, log=log)
    version = application.test_client().get("/x").headers["X-PenguinSlicer-Version"]
    assert VERSION_FORM.fullmatch(version) and version == "20261127T221405Z-0000000"


def test_the_versions_setting_is_used_when_set(tmp_path, clock, log):
    settings = Settings.from_environ(environ(tmp_path,
                                             PENGUIN_VERSION="20270101T000000Z-abcdef0"))
    application = create_app(settings, clock=clock, log=log)
    assert application.test_client().get("/x").headers["X-PenguinSlicer-Version"] == \
        "20270101T000000Z-abcdef0"


def test_the_error_body_is_the_whole_report_as_json(client):
    answer = client.get("/nothing")
    assert json.loads(answer.data) == answer.get_json()
    assert set(answer.get_json()) <= set(REQUIRED) | {"where", "action"}
