"""The planted-values test on every path of the slice service (details, "The planted-values
test"): every event of sentry.ROUTES through SafeLog, a plate configuration and an upload
from the real routes with the planted values in the names, the body, the headers and the
query, an exception in a route and one in a slice job's thread. Nothing planted arrives but
the part name inside free text. It must be able to fail for each protection alone: with the
gate's replacement turned off it finds the DSN's key and both addresses, with the never fields
kept it finds the part name held in a contract attribute, and with every field passed, not the
contract's alone, it finds the part name in a field the contract does not name.

The slice service holds one secret, the DSN; the access code, token, cookie and serial number
reach it only as fields of those names, or in a request's headers and query, never routed."""
import json
import threading

import pytest

from helpers import USER_KEY, box_stl, in_full, part_entry, submit, upload
from penguin_slice import limits, sentry
from penguin_slice.web import create_app
from sentry_helpers import ACCESS_CODE, CONTENTS, COOKIE, IPV4, IPV6, PART, PLANTED_KEY, SERIAL, TOKEN, Clock

DSN = f"https://{PLANTED_KEY}@o0.ingest.example.invalid/42"
PLANTED = {"part name": PART, "file contents": CONTENTS, "access code": ACCESS_CODE, "token": TOKEN,
           "cookie": COOKIE.split("=")[1], "serial number": SERIAL, "IPv4 address": IPV4, "IPv6 address": IPV6,
           "DSN key": PLANTED_KEY}
FREE_TEXT = ("error_detail", "detail", "exception_message", "orca_reason", "orca_sentence", "stop_note",
             "memory_note", "why", "message", "traceback", "error", "value", "title")
TEXT = f"{PART} failed at {IPV4} and {IPV6} with {PLANTED_KEY}"           # free text on every path


def never_fields():
    """Every value planted in a never field by its own name."""
    return {"parts": {"p": {"name": PART, "sha256": "ab"}}, "instances": [{"name": PART}], "name": PART,
            "file": f"{PART}.gcode.3mf", "body": CONTENTS, "access_code": ACCESS_CODE, "token": TOKEN,
            "cookie": COOKIE, "authorization": f"Bearer {TOKEN}", "serial": SERIAL, "printer_serial": SERIAL,
            "address": IPV4, "client": IPV6, "headers": {"Cookie": COOKIE}, "query": f"token={TOKEN}"}


def every_routed_line():
    """A line of each event of ROUTES, in each state that sends, holding every planted value."""
    base = {**never_fields(), "user_key": "user-a", "job": "j1", "error_detail": TEXT, "detail": TEXT,
            "orca_reason": TEXT, "traceback": TEXT, "error": TEXT, "message": TEXT, "path": "/slices/j1",
            "method": "GET", "memory_kb": 10 ** 9, "limit": "memory", "bound": 2000,
            "exception_class": "ValueError", "exception_message": TEXT,
            "frames": [{"file": "penguin_slice/web.py", "line": 1, "function": "f"}],
            "jobs": [{"job": "j0", "name": PART}],         # a never field inside a contract attribute
            "plate_label": PART}                            # a field neither the contract nor the never list names
    lines = []
    for event in sentry.ROUTES:
        if event == "slice_job":
            for state, code in (("queued", None), ("done", None), ("failed", "slice.orca_crashed"),
                                ("failed", "slice.timeout"), ("cancelled", None), ("refused", "slice.busy"),
                                ("refused", "slice.unexpected"), ("failed", "slice.orca_too_close")):
                lines.append({**base, "event": event, "state": state, "error_code": code})
        elif event in ("part_upload", "slice_http_refused"):
            for code in ("slice.part_not_binary", "slice.no_user_key", "slice.unknown_job"):
                lines.append({**base, "event": event, "state": "refused", "error_code": code})
        else:
            lines.append({**base, "event": event, "setting": "PENGUIN_SLICE_TIME_LIMIT_S"})
    return [dict(line, job=f"j{n}") for n, line in enumerate(lines)]     # each its own slice job's


def found_in(sent, lines):
    """The planted values found in the payloads; the part name counts only outside free text."""
    found = set()
    for payload in [*sent, *lines]:
        text = json.dumps(payload)
        found |= {name for name, value in PLANTED.items() if name != "part name" and value in text}
        if PART in json.dumps(_without_free_text(payload)):
            found.add("part name")
    return found


def _without_free_text(value):
    if isinstance(value, dict):
        return {k: (None if k in FREE_TEXT else _without_free_text(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [_without_free_text(v) for v in value]
    return value


def watch_memory():
    raise RuntimeError(f"the watchdog of {PART} met {IPV4} and {IPV6} with {PLANTED_KEY}")


def run_every_path(tmp_path, monkeypatch, fake_sender, replace=True, drop_never=True, contract_only=True, full=True):
    """Every path, with the sender's switches as given, of a group kept in full or not:
    (errors, lines) sent."""
    monkeypatch.setattr(threading, "excepthook", lambda args: None)
    monkeypatch.setattr(sentry, "flush", lambda seconds: None)
    clock = Clock()
    sender = sentry.Sender(tmp_path / "work", limits.SentrySettings(DSN, False, False, 5.0, 5), release="r" * 40,
                           clock=clock, memory_limit=1000, running_record=False)
    sender.replace, sender.drop_never, sender.contract_only = replace, drop_never, contract_only
    app = create_app(tmp_path / "work", start_sweeper=False, sentry=sender)
    log = app.extensions["penguin_slice_log"]
    for line in every_routed_line():
        log(line, full=full)
        clock.advance(86_400)                    # each a new day: the share holds nothing back
    client = in_full(app.test_client()) if full else app.test_client()
    planted_headers = {"Cookie": COOKIE, "Authorization": f"Bearer {TOKEN}", "X-Real-IP": IPV4}
    client.post(f"/parts?units=mm&token={TOKEN}&code={ACCESS_CODE}", data=CONTENTS.encode(),
                headers={"X-Penguin-User-Key": USER_KEY, **planted_headers}, content_type="application/octet-stream")
    box = box_stl(20, 20, 10)
    assert upload(client, box).status_code == 201
    too_close = {"plate_id": "p", "submission_id": "s", "parts": {"box": part_entry(PART, box)},
                 "instances": [{"ref": "box", "orientation": "+z", "angle": 0, "x": 50.0, "y": 50.0},
                               {"ref": "box", "orientation": "+z", "angle": 0, "x": 51.0, "y": 50.0}]}
    assert submit(client, too_close).status_code == 422          # its detail names the planted instance
    clock.advance(86_400)

    def every_slice_job_fails():
        raise ValueError(f"listing {PART} from {IPV6} via {IPV4} with {PLANTED_KEY}")
    app.extensions["penguin_slice_pool"].listing = every_slice_job_fails
    assert client.get(f"/slices?token={TOKEN}", headers=planted_headers).status_code == 500
    clock.advance(86_400)
    sender.install_hooks()
    thread = threading.Thread(target=watch_memory, name="orca-memory")
    thread.start()
    thread.join()
    return fake_sender.errors, fake_sender.lines


def test_nothing_planted_arrives_but_the_part_name_in_free_text(tmp_path, monkeypatch, fake_sender):
    sent, lines = run_every_path(tmp_path, monkeypatch, fake_sender)
    assert len(sent) >= 5 and len(lines) >= 10                   # the paths sent (one fault's repeats are lines)
    messages = [e["message"] for e in sent]
    assert any(m.startswith("Unexpected failure: ValueError in every_slice_job_fails") for m in messages)
    assert any(m.startswith("Unexpected failure: RuntimeError in watch_memory") for m in messages)
    assert found_in(sent, lines) == set()
    assert any(PART in json.dumps(e) for e in sent)              # the known limit: in free text it goes


def test_with_the_replacement_off_it_fails_naming_the_dsns_key_and_both_addresses(tmp_path, monkeypatch,
                                                                                   fake_sender):
    sent, lines = run_every_path(tmp_path, monkeypatch, fake_sender, replace=False)
    assert found_in(sent, lines) == {"DSN key", "IPv4 address", "IPv6 address"}


def test_with_the_never_fields_kept_it_fails_naming_the_part_name_held_in_a_contract_attribute(
        tmp_path, monkeypatch, fake_sender):
    # Only the contract's attributes still pass, so what leaves is a never field held at depth
    # in one (`jobs`).
    sent, lines = run_every_path(tmp_path, monkeypatch, fake_sender, drop_never=False)
    assert found_in(sent, lines) == {"part name"}
    assert PART in json.dumps([[e["extra"].get("jobs") for e in sent],
                               [line["attributes"].get("jobs") for line in lines]])


def test_with_every_field_passed_it_fails_naming_the_part_name_in_a_field_outside_the_contract(
        tmp_path, monkeypatch, fake_sender):
    # The never fields are still dropped, so what leaves is a field the contract does not name.
    sent, lines = run_every_path(tmp_path, monkeypatch, fake_sender, contract_only=False)
    assert found_in(sent, lines) == {"part name"}
    assert PART in json.dumps([[e["extra"].get("plate_label") for e in sent],
                               [line["attributes"].get("plate_label") for line in lines]])


@pytest.mark.parametrize("name", sorted(PLANTED))
def test_the_search_finds_each_planted_value(name):
    assert name in found_in([{"extra": {"field": PLANTED[name]}}], [])
