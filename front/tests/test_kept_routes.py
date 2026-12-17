"""The routes kept for pages of before (the plan before other Onshape groups, unit 1P and its
decision 21): each request to one writes the line `kept_route_request`, and the log reader's
report `kept-routes` counts them, so that a shape is retired only once the log shows no request
for it in 7 days (the editing design's details, "Retiring the read for pages of before")."""

import io
import json
from datetime import datetime, timezone

import pytest

from front_helpers import DEV_GROUP, VERSION, Lines, front, sign_in
from penguin_front import kept_routes, log_reading, walk_identity
from penguin_front.buckets import FolderBucket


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


def kept(log):
    return log.events("kept_route_request")


# The line of each request.

def test_the_configuration_read_without_shape_new_writes_the_line(client, log):
    answer = client.get("/api/configuration",
                        headers={**DEV_GROUP, "X-PenguinSlicer-Page": VERSION})
    assert answer.status_code == 200
    assert kept(log) == [{"event": "kept_route_request", "route": "configuration_format_1",
                          "status": 200, "user_key": "dev-user", "group": "dev-group",
                          "page_version": VERSION}]


def test_the_tables_format_1_writes_the_line_with_or_without_format_1(client, log):
    for path in ("/api/settings-table", "/api/settings-table?format=1"):
        assert client.get(path).status_code == 200
    assert [(line["route"], line["status"], line["user_key"]) for line in kept(log)] == \
        [("settings_table_format_1", 200, "dev-user")] * 2
    assert all("group" not in line and "page_version" not in line for line in kept(log))


def test_the_new_shapes_write_no_line(client, log):
    client.get("/api/configuration?shape=new", headers=DEV_GROUP)
    client.get("/api/settings-table?format=2")
    assert kept(log) == []


def test_other_requests_write_no_line(client, log):
    client.get("/api/me")
    client.get("/api/catalog/offered")
    client.get("/api/nothing-here")
    assert kept(log) == []


def test_a_refused_request_is_counted_with_its_status(app, log):
    answer = app.test_client().get("/api/configuration",
                                   headers={"X-PenguinSlicer-Page": "not a version"})
    assert answer.status_code == 401
    assert kept(log) == [{"event": "kept_route_request", "route": "configuration_format_1",
                          "status": 401}]


def test_every_kept_route_names_a_request_the_front_server_offers(tmp_path, clock, standin):
    import relay_fake

    # With a relay, since `GET /api/printer` is offered only with one.
    app = front(tmp_path, clock, Lines(), PENGUIN_SLICE_URL=standin.url,
                relay_package=relay_fake)
    offered = {(method, rule.rule) for rule in app.url_map.iter_rules()
               for method in rule.methods}
    app.extensions["penguin_front"]["slice"].close()
    assert {(route.method, route.path) for route in kept_routes.KEPT} <= offered
    assert len({route.name for route in kept_routes.KEPT}) == len(kept_routes.KEPT)


# The report.

#: Sat 2026-12-05 17:03:00 PT.
NOW = datetime(2026, 12, 6, 1, 3, 0, tzinfo=timezone.utc).timestamp()


class Clock:
    def now(self):
        return NOW


def write(folder, written, *lines):
    moment = datetime.fromisoformat(written.replace("Z", "+00:00"))
    FolderBucket(folder, Clock()).put(moment.strftime("%Y/%m/%d/%H%M%S-0a1b2c3d.jsonl"),
                                      "\n".join(json.dumps(line) for line in lines).encode())


def request_line(time, route, status=200, **fields):
    return {"time": time, "component": "front", "event": "kept_route_request",
            "route": route, "status": status, **fields}


def run(folder, *args):
    out, err = io.StringIO(), io.StringIO()
    status = log_reading.main(["--folder", str(folder), "--report", "kept-routes", *args],
                              environ={}, stdout=out, stderr=err, clock=Clock())
    return status, out.getvalue().splitlines()


def test_the_report_counts_each_kept_routes_requests_and_names_one_with_none(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:50:00Z",
          request_line("2026-12-05T20:00:00Z", "configuration_format_1", user_key="u1",
                       group="g1", page_version="20261201T000000Z-aaaaaaa"),
          request_line("2026-12-06T00:40:00Z", "configuration_format_1", user_key="u2",
                       group="g1", page_version="20261127T221405Z-1a2b3c4"),
          request_line("2026-12-06T00:41:00Z", "configuration_format_1", 401),
          request_line("2026-12-06T00:42:00Z", "configuration_format_1", user_key="u1",
                       page_version="20261201T000000Z-aaaaaaa"),
          request_line("2026-12-06T00:43:00Z", "printer_before", user_key="u1"),
          request_line("2026-12-06T00:44:00Z", "settings_table_format_1",
                       user_key=walk_identity.USER_ID),
          {"time": "2026-12-06T00:45:00Z", "component": "front", "event": "start"})
    status, out = run(folder, "--since", "7d")
    assert status == 0
    assert out == [
        "kept-routes: Sat 11-28 17:03:00.000 PT to Sat 12-05 17:03:00.000 PT",
        "(1 lines of the test identity, the walk after each deploy, left out)",
        "GET /api/configuration without shape=new: 4 requests, the last Sat 12-05 "
        "16:42:00.000 PT; statuses 200 3, 401 1; 2 users; page versions "
        "20261127T221405Z-1a2b3c4, 20261201T000000Z-aaaaaaa",
        "GET /api/settings-table without format=2: no request",
        "GET /api/printer: no request",
        "printer_before: 1 request, the last Sat 12-05 16:43:00.000 PT; statuses 200 1; "
        "1 user; no page version"]


def test_the_report_with_no_line_says_no_request_for_each_kept_route(tmp_path):
    status, out = run(tmp_path / "log", "--since", "7d")
    assert status == 0
    assert out[1:] == [f"{route.label}: no request" for route in kept_routes.KEPT]
