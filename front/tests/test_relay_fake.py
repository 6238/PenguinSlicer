"""The stand-in relay against the contract it stands in for (README-details.md, "Phase 5: the
printer", item 1; contracts/relay-caller.md).

The phase 2 lesson: a stand-in that answers unlike the real component hides mismatches. So
these tests read the stand-in's shape from the contract's own text and its answers from the
example files, and hold the stand-in to both:

- every name the contract's import lists, and every call of its tables with the contract's
  arguments;
- every example file of a page's printer request that a relay call answers, mapped to its
  call by the request it answers, with a status the contract lists for that call, and its
  `Retry-After` beside each `429`;
- a scripted answer the contract does not list for a call refused, so no test can make the
  stand-in answer what the real relay never would;
- the subscription's rules, the secret keys' length, and `connector_app` recording what reached
  it.
"""

import inspect
import io
import json
import re
import threading
from pathlib import Path

import pytest

import relay_fake
from relay_fake import (EXAMPLES, Answer, Asker, Relay, RelaySettings, SecretKeys, SliceUse,
                        StoreUnavailable, UnknownDelivery, example_answers)

CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "relay-caller.md"
ASKER = Asker(user_key="u-alex", user_name="Alex Chen", group="g6238")
KEY = bytes(range(32))


def section(text, heading):
    return text.split(f"## {heading}", 1)[1].split("\n## ", 1)[0]


def contract_imports():
    text = CONTRACT.read_text()
    block = text.split("from penguin_delivery_relay import (", 1)[1].split(")", 1)[0]
    return {name.strip() for name in block.replace("\n", " ").split(",") if name.strip()}


def contract_calls():
    """{call: (argument names, {(method, path)}, {status})} from the table of the page's
    calls."""
    text = section(CONTRACT.read_text(), "The calls for a page's requests")
    calls = {}
    for line in text.splitlines():
        match = re.match(r"^\| `(\w+)\(([^)]*)\)` \| (.+?) \| (.+) \|$", line)
        if not match:
            continue
        name, arguments, request, answers = match.groups()
        names = [a.split(":")[0].split("=")[0].strip() for a in arguments.split(",")
                 if a.strip()]
        requests = set(re.findall(r"`([A-Z]+) ([^`]+)`", request))
        calls[name] = (names, requests, {int(s) for s in re.findall(r"`(\d{3})`", answers)})
    return calls


def contract_calls_of_several_printers():
    """{call: argument names} from the calls table of the contract's "Several printers and
    other Bambu Lab models", for each call whose arguments it lists whole: those arguments
    stand over the ones the table of the page's calls lists for the same call."""
    text = section(CONTRACT.read_text(), "Several printers and other Bambu Lab models")
    calls = {}
    for line in text.splitlines():
        match = re.match(r"^\| `(\w+)\(([^)]*)\)` \|", line)
        if match and "..." not in match.group(2):
            calls[match.group(1)] = [a.split("=")[0].strip()
                                     for a in match.group(2).split(",") if a.strip()]
    return calls


def contract_own_calls():
    text = section(CONTRACT.read_text(), "What the front server asks of the relay for itself")
    return re.findall(r"^\| `(\w+)", text, re.M)


def relay(**extra):
    arguments = dict(store=object(), sliced_files=object(), clock=object(),
                     log=lambda *a: None, secret_keys=SecretKeys(current=KEY, previous=None),
                     settings=RelaySettings())
    arguments.update(extra)
    return Relay(**arguments)


# The shape.

def test_the_contract_is_read():
    calls = contract_calls()
    assert set(calls) == {"printer", "pair", "unpair", "send", "delivery", "cancel",
                          "stop_following", "mine", "subscribe", "stop_print",
                          "answer_warning", "connection_change"}
    assert calls["stop_print"] == (["asker", "print_id"],
                                   {("POST", "/api/printer/print-stop")}, {202, 409, 429})
    assert calls["pair"][0] == ["asker", "code"]
    assert calls["send"][2] == {202, 409, 429}
    assert calls["cancel"][2] == {200, 202, 409, 429}
    assert "Relay" in contract_imports() and len(contract_imports()) == 18
    assert calls["printer"][0] == ["asker", "plate"]
    assert calls["send"][0] == ["asker", "sliced_file", "print_from"]
    assert {"pack_connector", "ConnectorFiles", "ConnectorUnusable"} <= contract_imports()
    assert contract_own_calls() == ["slice_use", "previous_key_connectors", "started_at"]


def test_the_stand_in_offers_every_name_the_contract_imports():
    missing = {name for name in contract_imports() if not hasattr(relay_fake, name)}
    assert not missing


def test_every_call_of_the_contract_is_offered_with_its_arguments():
    stand_in = relay()
    several = contract_calls_of_several_printers()
    if "kind" not in several["add_printer"]:        # still in the contract's "To be built"
        several["add_printer"] = [*several["add_printer"], "kind"]
    for name, (arguments, _requests, _statuses) in contract_calls().items():
        offered = list(inspect.signature(getattr(stand_in, name)).parameters)
        assert offered == several.get(name, arguments), name
    # the calls of several printers
    for name, arguments in several.items():
        offered = list(inspect.signature(getattr(stand_in, name)).parameters)
        assert offered == arguments, name
    for name in contract_own_calls():
        assert hasattr(stand_in, name), name
    for name in ("start", "stop", "tick", "connector_app"):
        assert callable(getattr(stand_in, name)), name


def test_the_relay_is_made_with_the_contracts_seven_arguments():
    # The seventh, `history`, from several printers (contracts/relay-caller.md, "The history
    # callable"), a keyword that defaults to None.
    assert list(inspect.signature(Relay).parameters) == [
        "store", "sliced_files", "clock", "log", "secret_keys", "settings", "history"]
    assert inspect.signature(Relay).parameters["history"].default is None
    assert "dev" not in RelaySettings.__dataclass_fields__
    with pytest.raises(Exception):
        RelaySettings().printer_messages = False  # frozen


@pytest.mark.parametrize("keys", [SecretKeys(current=bytes(31), previous=None),
                                  SecretKeys(current=KEY, previous=bytes(31))])
def test_a_secret_key_shorter_than_32_bytes_is_a_value_error(keys):
    with pytest.raises(ValueError):
        relay(secret_keys=keys)


def test_making_the_relay_reads_nothing_and_starts_nothing():
    stand_in = relay()
    assert stand_in.calls == [] and not stand_in.started and stand_in.started_at is None


# The answers, from the example files.

def test_the_stand_ins_requests_for_each_call_are_the_contracts():
    assert relay_fake.REQUESTS == {call: requests
                                   for call, (_a, requests, _s) in contract_calls().items()}


def test_every_example_answer_of_a_relay_call_is_one_the_contract_lists_for_it():
    calls = contract_calls()
    answers = example_answers()
    by_call = {}
    for (call, file), (status, headers) in answers.items():
        assert status in calls[call][2], (file, call, status)
        assert (EXAMPLES / file).is_file()
        assert set(headers) <= {"Retry-After"}
        assert ("Retry-After" in headers) == (status == 429), file
        by_call.setdefault(call, set()).add(status)
    # Every call but the subscription has an example of every status the contract lists for
    # it, so that the stand-in can be made to give each.
    assert set(by_call) == set(calls) - {"subscribe"}
    for call, statuses in by_call.items():
        assert statuses == calls[call][2], call


def test_the_answers_mapped_are_the_printer_files_a_relay_call_answers():
    answers = example_answers()
    files = {file for _call, file in answers}
    assert answers[("printer", "printer-free.json")] == (200, {})
    assert answers[("pair", "printer-pairing-rate-limited.json")] == (429, {"Retry-After": "41"})
    assert answers[("cancel", "printer-cancel-marked.json")][0] == 202
    # One file answers two calls: the status requests counted together.
    assert answers[("printer", "printer-rate-limited.json")] == \
        answers[("mine", "printer-rate-limited.json")] == (429, {"Retry-After": "12"})
    # Every refusal of a send, a cancel and a stop-following the contract lists is a call's
    # answer, and the limit of sends, cancels, stop-followings and unpairings is each one's.
    for call, file in [("send", "printer-send-not-paired.json"),
                       ("send", "printer-send-job-in-flight.json"),
                       ("send", "printer-rate-limited.json"),
                       ("cancel", "printer-cancel-start-being-sent.json"),
                       ("cancel", "printer-already-finished.json"),
                       ("stop_following", "printer-already-finished.json"),
                       ("stop_following", "printer-stop-following-not-started.json")]:
        assert answers[(call, file)][0] == 409 or file == "printer-rate-limited.json", file
    for call in ("send", "unpair", "cancel", "stop_following", "stop_print",
                 "answer_warning"):
        assert answers[(call, "printer-change-rate-limited.json")] == \
            (429, {"Retry-After": "20"}), call
    # The print stop's refusals, its not_started the stop-following's own file.
    for file in ("printer-print-stop-nothing-printing.json",
                 "printer-print-stop-already-finished.json",
                 "printer-print-stop-unavailable.json",
                 "printer-stop-following-not-started.json"):
        assert answers[("stop_print", file)] == (409, {}), file
    assert answers[("stop_print", "printer-print-stop-accepted.json")] == (202, {})
    assert answers[("answer_warning", "printer-warning-gone.json")] == (409, {})
    assert answers[("answer_warning", "printer-warning-answer-accepted.json")] == (202, {})
    # The front server's own answers, and the requests' bodies, are not the relay's.
    own = {"printer-send-expired.json", "printer-delivery-unknown.json",
           "printer-send-slice-unknown.json", "printer-send-not-ready.json",
           "printer-send-bad-request.json", "printer-pairing-bad-request.json",
           "printer-print-stop-bad-request.json", "printer-warning-answer-bad-request.json",
           "printer-delivery-too-many-streams.json", "printer-state-bucket-unreachable.json",
           "printer-connection-change-bad-request.json"}
    bodies = {"printer-send-request.json", "printer-pairing-request.json",
              "printer-connection-change-request.json",
              "printer-connection-change-again-request.json"}
    assert (own | bodies).isdisjoint(files)
    # The examples of several printers and of camera pictures are answered from the
    # stand-in's own table of them (relay_fake.STAGE_2_ANSWERS), never from these rows.
    several = set(re.findall(r"^\| \[([\w.-]+)\]\([^)]+\) \| .+ \| (?:stage 2|camera pictures) \|$",
                             (EXAMPLES / "README.md").read_text(), re.M))
    assert several.isdisjoint(files)
    printer_files = {p.name for p in EXAMPLES.glob("printer-*.json")}
    assert printer_files - files - several == own | bodies


def test_each_call_answers_its_example_by_default_as_an_answer_of_the_contract():
    stand_in = relay()
    for call, (_arguments, _requests, statuses) in contract_calls().items():
        if call == "subscribe":
            continue
        answer = invoke(stand_in, call)
        assert isinstance(answer, Answer)
        assert answer.status in statuses and answer.status < 300
        assert isinstance(answer.body, dict) and answer.headers == {}


def invoke(stand_in, call):
    extra = {"pair": ("ABC-123",), "send": (sliced_file(),), "delivery": ("j5b20e7c4",),
             "cancel": ("j5b20e7c4",), "stop_following": ("j5b20e7c4",),
             "stop_print": ("j5b20e7c4",),
             "answer_warning": ("j5b20e7c4", "q5d0c3b7a91e2f486", "ignore"),
             "connection_change": ("p7c21e0b94a5d3f86", {"address": "192.168.1.57"})
             }.get(call, ())
    return getattr(stand_in, call)(ASKER, *extra)


def sliced_file():
    return relay_fake.SlicedFile(slice="5e2b8c19", user_key="u-alex",
                                 file="Gusset_Plate-20261128-1205.gcode.3mf",
                                 size_bytes=9437184, sha256="0" * 64,
                                 description="8 instances of Gusset Plate")


def test_a_scripted_answer_is_the_example_file_whole_with_its_status_and_retry_after():
    stand_in = relay()
    stand_in.answer("pair", "printer-pairing-rate-limited.json")
    answer = stand_in.pair(ASKER, "abc123")
    assert answer.status == 429 and answer.headers == {"Retry-After": "41"}
    assert answer.body == json.loads((EXAMPLES / "printer-pairing-rate-limited.json").read_text())


def test_each_answer_is_a_fresh_copy():
    stand_in = relay()
    stand_in.printer(ASKER).body["printer"]["state"] = "changed by the caller"
    assert stand_in.printer(ASKER).body["printer"]["state"] != "changed by the caller"


def test_an_answer_the_contract_does_not_list_for_the_call_cannot_be_scripted():
    stand_in = relay()
    with pytest.raises(AssertionError, match="not an answer of printer"):
        stand_in.answer("printer", "printer-paired.json")
    with pytest.raises(AssertionError, match="not an example"):
        stand_in.answer("printer", "printer-send-expired.json")


def test_calls_are_recorded_with_the_asker_and_their_arguments():
    stand_in = relay()
    stand_in.pair(ASKER, " abc 123 ")
    stand_in.cancel(ASKER, "j5b20e7c4")
    assert stand_in.calls == [("pair", {"asker": ASKER, "code": " abc 123 "}),
                              ("cancel", {"asker": ASKER, "delivery_id": "j5b20e7c4"})]


@pytest.mark.parametrize("call", ["delivery", "cancel", "stop_following", "subscribe",
                                  "stop_print"])
def test_unknown_delivery_is_raised_on_demand_by_the_calls_that_name_one(call):
    stand_in = relay()
    stand_in.fail(call, UnknownDelivery("j00000000"))
    with pytest.raises(UnknownDelivery):
        if call == "subscribe":
            stand_in.subscribe(ASKER, "j00000000", lambda report: None)
        else:
            invoke(stand_in, call)


@pytest.mark.parametrize("call", ["printer", "pair", "unpair", "send", "mine"])
def test_unknown_delivery_cannot_be_scripted_for_a_call_that_names_none(call):
    with pytest.raises(AssertionError, match="UnknownDelivery"):
        relay().fail(call, UnknownDelivery("j00000000"))


@pytest.mark.parametrize("call", sorted(set(contract_calls()) | {"slice_use",
                                                                "previous_key_connectors"}))
def test_store_unavailable_is_raised_on_demand_by_every_call(call):
    stand_in = relay()
    stand_in.fail(call, StoreUnavailable("the store failed"))
    with pytest.raises(StoreUnavailable):
        if call == "subscribe":
            stand_in.subscribe(ASKER, "j5b20e7c4", lambda report: None)
        elif call == "slice_use":
            stand_in.slice_use("g6238", "5e2b8c19")
        elif call == "previous_key_connectors":
            stand_in.previous_key_connectors()
        else:
            invoke(stand_in, call)


def test_any_other_exception_can_be_planted_as_a_fault_of_the_relay():
    stand_in = relay()
    stand_in.fail("printer", RuntimeError("a fault of the relay"))
    with pytest.raises(RuntimeError):
        stand_in.printer(ASKER)


def test_a_failure_scripted_once_is_raised_until_an_answer_is_scripted_again():
    stand_in = relay()
    stand_in.fail("mine", StoreUnavailable("down"))
    with pytest.raises(StoreUnavailable):
        stand_in.mine(ASKER)
    stand_in.answer("mine", "printer-mine-nothing.json")
    assert stand_in.mine(ASKER).status == 200


# What the front server asks for itself.

def test_slice_use_answers_what_the_test_sets_and_records_its_question():
    stand_in = relay()
    assert stand_in.slice_use("g6238", "5e2b8c19") == SliceUse(live=False, last_ended_at=None)
    stand_in.uses[("g6238", "5e2b8c19")] = SliceUse(live=True, last_ended_at=None)
    assert stand_in.slice_use("g6238", "5e2b8c19").live is True
    assert stand_in.calls[-1] == ("slice_use", {"group": "g6238", "slice": "5e2b8c19"})
    assert stand_in.previous_key_connectors() == []


def test_started_at_is_the_clocks_moment_at_start(clock):
    stand_in = relay(clock=clock)
    stand_in.start()
    assert stand_in.started_at == clock.now() and stand_in.started
    stand_in.tick()
    stand_in.stop()
    assert stand_in.stopped and [c[0] for c in stand_in.calls] == ["start", "tick", "stop"]


# Following a delivery job.

def events_reports():
    text = (EXAMPLES / "printer-delivery-events.txt").read_text()
    return [json.loads(line[len("data: "):]) for line in text.splitlines()
            if line.startswith("data: {\"job\"")]


def test_the_first_report_is_the_events_examples_first_and_the_listener_gets_each_fed():
    stand_in = relay()
    heard = []
    subscription = stand_in.subscribe(ASKER, "j5b20e7c4", heard.append)
    reports = events_reports()
    assert subscription.first == reports[0]
    stand_in.feed("j5b20e7c4", reports[1])
    stand_in.feed("j5b20e7c4", reports[-1])  # the final `done`
    stand_in.feed("j5b20e7c4", reports[2])   # after a final report: never heard
    assert heard == [reports[1], reports[-1]]
    assert subscription.closed


def test_a_subscription_whose_first_report_is_final_is_closed_at_once_and_never_called():
    stand_in = relay()
    final = events_reports()[-1]
    stand_in.firsts["j19a3f6b0"] = final
    heard = []
    subscription = stand_in.subscribe(ASKER, "j19a3f6b0", heard.append)
    assert subscription.first == final and subscription.closed
    stand_in.feed("j19a3f6b0", final)
    assert heard == []


def test_a_stop_calls_each_open_listener_with_none_once_and_a_closed_one_never():
    stand_in = relay()
    heard, closed_heard = [], []
    stand_in.subscribe(ASKER, "j5b20e7c4", heard.append)
    gone = stand_in.subscribe(ASKER, "j5b20e7c4", closed_heard.append)
    gone.close()
    gone.close()  # more than once, harmless
    stand_in.stop()
    stand_in.stop()
    assert heard == [None] and closed_heard == []


def test_a_record_gone_calls_the_listener_with_none():
    stand_in = relay()
    heard = []
    stand_in.subscribe(ASKER, "j5b20e7c4", heard.append)
    stand_in.feed("j5b20e7c4", None)
    stand_in.feed("j5b20e7c4", events_reports()[1])
    assert heard == [None]


def test_a_listener_is_called_with_none_of_the_relays_locks_held():
    stand_in = relay()
    seen = []

    def listener(report):
        # Calling the stand-in from a listener would deadlock if its lock were held; the
        # contract forbids it of the real listener, so this only proves the lock is free.
        seen.append(stand_in._lock.acquire(blocking=False))
        stand_in._lock.release()

    stand_in.subscribe(ASKER, "j5b20e7c4", listener)
    stand_in.feed("j5b20e7c4", events_reports()[1])
    assert seen == [True]


def test_close_may_be_called_from_any_thread():
    subscription = relay().subscribe(ASKER, "j5b20e7c4", lambda report: None)
    threads = [threading.Thread(target=subscription.close) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert subscription.closed


# The connector's requests.

def test_connector_app_records_what_reached_it_and_answers_json():
    stand_in = relay()
    environ = {"REQUEST_METHOD": "POST", "PATH_INFO": "/printer/connector/sync",
               "QUERY_STRING": "a=1", "REMOTE_ADDR": "192.0.2.7", "wsgi.url_scheme": "https",
               "CONTENT_LENGTH": "2", "CONTENT_TYPE": "application/json",
               "HTTP_AUTHORIZATION": "Bearer t", "wsgi.input": io.BytesIO(b"{}")}
    started = []
    body = b"".join(stand_in.connector_app(environ, lambda s, h: started.append((s, h))))
    assert started[0][0] == "200 OK" and json.loads(body) == {"stand_in": "connector_app"}
    seen = stand_in.connector_requests[0]
    assert (seen.method, seen.path, seen.query, seen.body) == ("POST", "/printer/connector/sync",
                                                               "a=1", b"{}")
    assert (seen.remote_addr, seen.url_scheme) == ("192.0.2.7", "https")
    assert seen.headers["Authorization"] == "Bearer t"
    assert seen.headers["Content-Type"] == "application/json"


def test_connector_app_answers_what_the_test_scripts_or_raises_what_it_plants():
    stand_in = relay()
    stand_in.connector_answer = ("401 Unauthorized", [("Content-Type", "application/json"),
                                                    ("Cache-Control", "max-age=60")],
                              b'{"error": "repair"}')
    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/printer/x", "wsgi.input": io.BytesIO()}
    started = []
    assert b"".join(stand_in.connector_app(environ, lambda s, h: started.append(s))) == \
        b'{"error": "repair"}'
    assert started == ["401 Unauthorized"]
    stand_in.connector_answer = RuntimeError("escaped the relay")
    with pytest.raises(RuntimeError):
        stand_in.connector_app(environ, lambda s, h: None)
