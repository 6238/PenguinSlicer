"""The printer, joined (front/README-details.md, "Phase 5: the printer", item 10): the real
front server running printer delivery's real relay, the real slice service with its stand-in
Orca, the real connector as its own process and the simulated printer, each started by its own
start command on ports the system chooses with fresh folders. The test drives the front
server over HTTP as the wizard would (`joined/page.py`) and the connector by its commands
(`joined/printer.py`).

Every wait is on an event (a line a process writes, a report on a progress stream) behind
the backstop. Three of the connector's and the relay's timers are real and cannot be faked
across processes; their figures are in the batch's records: the connector offers its pairing
code every 6 s, with no option (`joined.printer.OFFER_S`), and the test of a code typed
across a restart holds the connector up across it; it syncs every 10 s while a print runs,
and it sends its telemetry every 10 s and at its stop."""

import inspect
import json
import re
import sys

import pytest

from joined.page import Page
from joined.paths import EXAMPLES, ROOT
from joined.plates import clamp_plate
from joined.waits import BACKSTOP_S

CONNECTOR_ID = r"d[0-9a-f]{16}"
#: The longest wait the connector's backoff makes between two requests to an unanswering relay
#: (`BACKOFF_CAP` of `penguin_delivery_connector.run_loop`, read across the process boundary as
#: a figure, since the connector is another project).
CONNECTOR_BACKOFF_CAP_S = 60.0


def as_example(body, name):
    """The refusal the page was given says what its example file says: the same code,
    sentences and `retryable` (its `detail` names this run's group and delivery job)."""
    example = json.loads((EXAMPLES / "wizard-front" / name).read_text())
    for key in ("code", "message", "remedy", "retryable"):
        assert body[key] == example[key], (key, body, example)


def paired(page, front, connector):
    """Pairing as an administrator does it: `pair` on the connector's computer shows a code,
    `run` offers it, the code is typed into the page, and the connector's next offer collects
    its token; then its first sync. Gives the code."""
    code = connector.pair()
    mark = front.running.mark()
    connector.start()
    front.running.wait_for_event("connector_request", route="pair", status=404, since=mark)
    status, body, _ = page.pair(code.lower().replace("-", " "))
    assert status == 201, body
    assert body["printer"]["pairing"] == "awaiting_connector"
    front.running.wait_for_event("token_collected", since=mark)
    front.running.wait_for_event("connector_request", route="sync", status=200, since=mark)
    connector.wait_for(r"paired with PenguinSlicer", "the connector's word that it is paired")
    return code


def test_pairing_from_the_connectors_code_to_a_paired_printer(page, front_server, connector):
    status, body, _ = page.printer()
    assert (status, body["printer"]["state"]) == (200, "no_printer")
    paired(page, front_server, connector)
    status, body, _ = page.printer()
    printer = body["printer"]
    assert status == 200
    assert (printer["state"], printer["pairing"]) == ("free", "complete")
    assert printer["name"]
    # The connector keeps its token and never the code; the code's own file is gone.
    assert 'token = ""' not in connector.config_text()
    assert connector.code.replace("-", "") not in connector.config_text()
    assert not (connector.home / "pairing-code.json").exists()


def test_a_pair_that_fails_at_the_login_is_read_from_the_log_folder(
        front_server, connector, simulated_printer):
    """A wrong access code: `pair` says the login step's sentence and writes no settings, and
    the connection check's reports, sent with no token, are in the front server's log
    folder, one for each step, the login failed and the steps after it not reached."""
    wrong = "0" * len(simulated_printer.access_code)
    assert wrong != simulated_printer.access_code
    done = connector.try_pair(access_code=wrong)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "The printer refused the access code." in done.stdout, done.stdout
    assert not (connector.home / "config.toml").exists()
    front_server.running.wait_for_event("connector_request", route="telemetry")
    front_server.stop()
    checked = [line for line in front_server.gathered()
               if (line.get("component"), line.get("event")) == ("connector",
                                                                 "connection_checked")]
    outcomes = {line["step"]: line["outcome"] for line in checked}
    assert outcomes == {"ports": "ok", "system": "ok", "tls": "ok", "login": "failed",
                        "first_message": "not_reached", "file_port": "not_reached"}, checked
    assert all(line["command"] == "pair" and line["system"] == "linux" for line in checked)
    no_secret_in(checked, simulated_printer.access_code, wrong)


def sliced(page):
    """A plate sliced to its end; gives (the slice job's id, the sliced file's bytes)."""
    accepted = page.submit(clamp_plate(page))
    reports = page.follow(accepted["id"])
    assert reports[-1]["state"] == "done", reports[-1]
    data, _headers = page.download(accepted["id"])
    return accepted["id"], data


def sent(page, slice_id):
    status, body, _ = page.send(slice_id)
    assert status == 202, body
    return body["delivery"]


def stages(stream):
    seen = []
    for report in stream.reports:
        if not seen or seen[-1] != report["stage"]:
            seen.append(report["stage"])
    return seen


def test_a_plate_sliced_and_sent_is_followed_to_a_finished_print_of_its_own_bytes(
        page, front_server, connector, simulated_printer):
    paired(page, front_server, connector)
    slice_id, data = sliced(page)
    delivery = sent(page, slice_id)
    assert delivery["slice"] == slice_id
    assert delivery["progress"]["stage"] == "waiting_for_connector"
    # What the wizard relies on from the moment a send is accepted (the gaps' entry 22):
    # the printer's status shows the user's own print, and `live` names it.
    _status, body, _ = page.printer()
    current = body["printer"]["current"]
    assert current["delivery"] == delivery["id"] and current["sender"]["you"] is True, body
    _status, mine, _ = page.mine()
    assert mine["live"]["id"] == delivery["id"]
    stream = page.delivery_stream(delivery["id"]).wait_closed()
    final = stream.final
    assert final is not None and final["state"] == "done", stream.reports[-3:]
    assert final["sliced_file_kept"]["slice"] == slice_id
    # Every stage the stream carried is one of the contract's, in the order of a print, and
    # the printer's own stages are among them.
    seen = stages(stream)
    assert seen[0] in ("waiting_for_connector", "downloading", "uploading", "starting"), seen
    assert seen[-1] == "printing" and "starting" in seen, seen
    [name] = simulated_printer.received()
    assert simulated_printer.received()[name] == data
    assert delivery["id"] in name
    # The page's status and its own work after the print.
    _status, body, _ = page.printer()
    assert body["printer"]["state"] == "free", body
    assert body["printer"]["last_print"]["ended"] == "done", body
    _status, mine, _ = page.mine()
    assert mine["live"] is None and mine["last_print"]["id"] == delivery["id"]
    assert mine["last_print"]["progress"]["state"] == "done"


def test_a_send_is_refused_for_each_reason_the_joined_components_can_produce(
        page, front_server, connector, simulated_printer, slice_service):
    slice_id, _data = sliced(page)
    # No printer paired.
    status, body, _ = page.send(slice_id)
    assert (status, body["code"]) == (409, "delivery.not_paired")
    as_example(body, "printer-send-not-paired.json")
    paired(page, front_server, connector)
    second = Page(front_server, cookie=front_server.second_user_cookie())
    try:
        accepted = second.submit(clamp_plate(second))
        assert second.follow(accepted["id"])[-1]["state"] == "done"
        # A print of the group's in flight that the printer does not show: the connector is
        # switched off once it has synced (its last sync well inside the two minutes), so
        # the first send waits for it, and a second user's send finds that delivery job.
        assert connector.stop() == 0
        delivery = sent(page, slice_id)
        assert delivery["progress"]["stage"] == "waiting_for_connector"
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.job_in_flight"), body
        as_example(body, "printer-send-job-in-flight.json")
        # Busy: the connector back, the print going, and the printer's own report showing it.
        mark = front_server.running.mark()
        connector.start()
        stream = page.delivery_stream(delivery["id"])
        stream.wait_for_stage("printing")
        front_server.running.wait_for_event("connector_request", route="sync", status=200,
                                            state="running", since=mark)
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.printer_busy"), body
        stream.wait_closed()
        # Unreachable: the printer switched off while idle; the connector's next sync says so.
        mark = front_server.running.mark()
        simulated_printer.stop()
        front_server.running.wait_for_event("connector_request", route="sync", status=200,
                                            state="unreachable", since=mark)
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.printer_unreachable"), body
        as_example(body, "printer-send-printer-unreachable.json")
        # Never reported: the connector switched off, then the front server restarted; the new
        # relay has heard no sync from it.
        assert connector.stop() == 0
        restarted(front_server)
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.connector_never_reported"), body
        as_example(body, "printer-send-connector-never-reported.json")
        # An expired sliced file: its file gone from the state folder, as the backstop
        # removes one, and the record still `stored`. The front server's own check comes
        # before the relay's.
        for path in front_server.state.rglob(f"{accepted['id']}*"):
            if not path.name.endswith(".json"):
                path.unlink()
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (410, "front.sliced_file_expired"), body
    finally:
        second.close()


@pytest.mark.scenario("no_main_state")
def test_a_send_to_a_printer_whose_state_is_not_recognised_is_refused(
        page, front_server, connector):
    # The printer's documents carry no main state: the connector cannot tell whether a print is
    # going on, and says so at its syncs.
    paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    status, body, _ = page.send(slice_id)
    assert (status, body["code"]) == (409, "delivery.printer_state_unrecognised"), body
    # Its sentences carry nothing of this run, so they are the example's word for word.
    as_example(body, "printer-send-state-unrecognised.json")


# Each status document of the print stays 12 s, so its pause outlasts the connector's 10 s
# between syncs while a print runs, and one sync is sure to carry it.
@pytest.mark.scenario("pause_resume")
@pytest.mark.printer_step(12.0)
def test_a_send_while_the_printer_is_paused_is_refused(page, front_server, connector):
    paired(page, front_server, connector)
    first, _data = sliced(page)
    second, _data = sliced(page)
    mark = front_server.running.mark()
    sent(page, first)
    front_server.running.wait_for_event("connector_request", route="sync", status=200,
                                        state="paused", since=mark)
    status, body, _ = page.send(second)
    assert (status, body["code"]) == (409, "delivery.printer_paused"), body
    example = json.loads((EXAMPLES / "wizard-front" / "printer-send-refused-paused.json")
                         .read_text())
    assert (body["remedy"], body["retryable"]) == (example["remedy"], example["retryable"])
    # The message is the example's but for the paused print's name, which is this run's
    # first plate's file without the delivery job's suffix.
    shape = re.escape(example["message"]).replace(re.escape("Gusset_Plate-20261128-1758"),
                                                  "(.+)")
    named = re.fullmatch(shape, body["message"])
    assert named is not None, (body["message"], example["message"])
    assert not re.search(r"-j[0-9a-f]{8}", named.group(1)), body["message"]


@pytest.mark.scenario("upload_refused")
def test_a_cancel_while_sending_ends_the_delivery_job_cancelled(
        page, front_server, connector, simulated_printer):
    code = paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    slice_id, _data = sliced(page)
    mark = front_server.running.mark()
    delivery = sent(page, slice_id)
    download = download_of(front_server, delivery["id"])
    stream = page.delivery_stream(delivery["id"])
    # The printer refuses each upload, so the connector holds the job, trying again; each
    # failed try is the connector's report "upload_failed" in the front server's log.
    connector.wait_for_logged(r"upload", "the connector's first try at the upload")
    failed = told(front_server, "upload_failed", since=mark, delivery=delivery["id"])
    assert failed["attempt"] >= 1 and failed["reason"], failed
    assert simulated_printer.access_code not in json.dumps(failed)
    # The connector holds the job, so the cancel is only marked (contracts/wizard-front-server.md,
    # "cancel a send"): 202 with its latest report saying `cancel_requested`, and `cancelled`
    # comes later on the stream, once the connector has stopped.
    status, body, _ = page.cancel(delivery["id"])
    assert status == 202, body
    example = json.loads((EXAMPLES / "wizard-front" / "printer-cancel-marked.json").read_text())
    assert set(body) == set(example), body
    marked = body["progress"]
    assert marked["cancel_requested"] is True, marked
    assert (marked["job"], marked["state"]) == (delivery["id"], "running"), marked
    assert set(marked) <= set(example["progress"]) | {"stage_label", "fraction"}, marked
    stream.wait_for(lambda report: report.get("cancel_requested") is True,
                    "a report on the stream saying the cancel is marked")
    stream.wait_closed()
    assert stream.final["state"] == "cancelled", stream.reports[-3:]
    flagged = [i for i, report in enumerate(stream.reports) if report.get("cancel_requested")]
    assert flagged and flagged[0] < len(stream.reports) - 1, stream.reports[-3:]
    assert "cancel_requested" not in stream.final, stream.final
    _status, body, _ = page.printer()
    assert body["printer"]["last_print"]["ended"] == "cancelled", body
    # Nothing was ever started at the printer.
    assert not any("command: project_file" in line.text
                   for line in simulated_printer.running.lines)
    # The failed uploads in the log folder, and no secret in any line of it.
    lines = gathered_after_stop(front_server, connector)
    uploads = [line for line in connectors_lines(lines, connector_id)
               if line["event"] == "upload_failed"]
    assert uploads and all(line["delivery"] == delivery["id"] for line in uploads), uploads
    no_secret_in(lines, download, *secrets_of(front_server, connector, simulated_printer, code))


@pytest.mark.printer_step(3.0)
def test_a_print_gone_quiet_is_stopped_following_by_its_sender_only(
        page, front_server, connector, simulated_printer):
    paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    stream.wait_for_stage("printing")
    # The printer goes away mid-print: the connector reports it unreachable, and the print has
    # gone quiet at once (delivery/README-details.md, "Stop following").
    simulated_printer.stop()
    stream.wait_for(lambda report: report.get("stale") is True, "the print gone quiet")
    second = Page(front_server, cookie=front_server.second_user_cookie())
    try:
        status, body, _ = second.stop_following(delivery["id"])
        assert (status, body["code"]) == (404, "front.delivery_unknown"), body
    finally:
        second.close()
    status, body, _ = page.stop_following(delivery["id"])
    assert status == 200, body
    _status, body, _ = page.printer()
    assert body["printer"]["last_print"]["ended"] == "stopped_following", body


def test_unpairing_refuses_the_connector_after_it(page, front_server, connector):
    paired(page, front_server, connector)
    mark = front_server.running.mark()
    status, body, _ = page.unpair()
    assert (status, body["printer"]["state"]) == (200, "no_printer")
    front_server.running.wait_for_event("connector_request", route="sync", status=403,
                                        code="unpaired", since=mark)
    connector.wait_for(r"has been unpaired in PenguinSlicer", "the connector's word that it was unpaired")
    assert 'token = ""' in connector.config_text()
    # The connector says so in the log too, sent with no token, as a connector unpaired may.
    told(front_server, "connector_unpaired", since=mark)
    status, body, _ = page.unpair()
    assert (status, body["printer"]["state"]) == (200, "no_printer")


def test_a_connector_switched_off_and_on_again_needs_no_pairing_again(page, front_server, connector):
    paired(page, front_server, connector)
    assert connector.stop() == 0
    mark = front_server.running.mark()
    connector.start()
    # Its first sync may come before it has reached the printer again (`unreachable`); the
    # one after brings the printer's status.
    front_server.running.wait_for_event("connector_request", route="sync", status=200,
                                        state="idle", since=mark)
    _status, body, _ = page.printer()
    assert body["printer"]["state"] == "free", body
    # The run started again shows no pairing code (in any case of its words).
    assert not any("pairing code" in line.text.lower() for line in connector.running.lines)
    slice_id, _data = sliced(page)
    stream = page.delivery_stream(sent(page, slice_id)["id"]).wait_closed()
    assert stream.final["state"] == "done"


# Connector telemetry across the real processes (delivery/README-details.md, "Connector
# telemetry"): the connector's story, as the owner asked for it, read from the front server's
# log folder alone. Each event of the first set that the four processes can produce is
# named here with the test that makes it arrive; the two that they cannot are named with
# the reason, and `test_every_event_of_the_first_set_is_produced_across_the_processes_or_
# said_why_not` holds the two lists to printer delivery's own list of the first set.

#: The connector's own list of the first set, the file both halves are held to (data, not code).
FIRST_SET = ROOT / "delivery" / "relay" / "tests" / "fixtures" / "telemetry" / "events.json"
#: Each event produced across the processes, with the test that asserts its line.
ACROSS = {
    "connector_started": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "pairing_offered": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "printer_connecting": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "printer_connected": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "job_received": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "fetch_done": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "upload_done": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "gate_answered": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "start_sent": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "first_status_after_start":
        "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "job_ended": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "connector_stopping": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
    "printer_connection_lost":
        "test_the_connectors_story_of_losing_the_printer_and_the_relay_and_finding_them_again",
    "printer_connect_failed":
        "test_the_connectors_story_of_losing_the_printer_and_the_relay_and_finding_them_again",
    "printer_reconnected":
        "test_the_connectors_story_of_losing_the_printer_and_the_relay_and_finding_them_again",
    "relay_unreachable":
        "test_the_connectors_story_of_losing_the_printer_and_the_relay_and_finding_them_again",
    "fetch_failed": "test_a_fetch_that_fails_in_the_connector_is_told_in_the_log_folder",
    "upload_failed": "test_a_cancel_while_sending_ends_the_delivery_job_cancelled",
    "error": "test_an_exception_raised_in_the_connector_on_purpose_is_told_in_the_log_folder",
    "connector_unpaired": "test_unpairing_refuses_the_connector_after_it",
    "connector_late": "test_a_connector_held_up_past_its_wait_says_it_ran_late",
    "connection_checked": "test_a_pair_that_fails_at_the_login_is_read_from_the_log_folder",
    "note": "test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret",
}
#: The events of the first set the four processes cannot be made to produce, and why: each
#: is held only in printer delivery's own suite, on its fake clock and its fake relay.
NOT_ACROSS = {
    "computer_slept": "needs the computer's wall clock to jump thirty seconds past the "
                      "connector's own clock, which no process here can do to another; a connector "
                      "held up (`SIGSTOP`) does not do it, since the monotonic clock it "
                      "measures on counts on while it is stopped",
    "reports_dropped": "has three causes and the four processes make none of them: "
                       "`memory_full` needs 500 reports unsent in the connector's memory, about an "
                       "hour and a half of a relay out of reach while the connector runs on; "
                       "`refused` needs the relay to answer a request of reports 400, which it "
                       "does only to a body not of the request's shape, which the real connector "
                       "does not send; `too_large` needs a report still over 2,048 bytes once "
                       "its trace, detail and message are shortened, which only a fault in the "
                       "connector's own code would make",
    "printer_messages_dropped": "has two causes and the four processes make neither: `memory` "
                                "needs 8,388,608 bytes of printer messages unsent in the "
                                "connector's memory, hours of a relay out of reach beside a "
                                "printer that keeps reporting; `too_large` needs one message "
                                "of the printer's over 262,144 bytes, which no scenario of "
                                "the simulated printer sends",
}
STORY = ("job_received", "fetch_done", "upload_done", "gate_answered", "start_sent",
         "first_status_after_start", "job_ended")


def test_every_event_of_the_first_set_is_produced_across_the_processes_or_said_why_not():
    first_set = {report["event"] for report in json.loads(FIRST_SET.read_text())["reports"]}
    assert set(ACROSS) | set(NOT_ACROSS) == first_set, \
        (first_set - set(ACROSS) - set(NOT_ACROSS), set(ACROSS) | set(NOT_ACROSS) - first_set)
    assert not set(ACROSS) & set(NOT_ACROSS)
    # Each test named asserts the line of each event it is named for.
    module = sys.modules[__name__]
    for event, name in ACROSS.items():
        source = inspect.getsource(getattr(module, name))
        assert f'"{event}"' in source or (event in STORY and "STORY" in source), (event, name)


def told(front, event, *, since=0, **fields):
    """The connector's report `event` as the front server wrote it, waited for: its telemetry
    reaches the relay at most every 10 s."""
    return front.running.wait_for_event(event, since=since, component="connector", **fields)


def connector_id_of(connector):
    return re.search(r'connector_id = "([^"]+)"', connector.config_text()).group(1)


def gathered_after_stop(front, connector):
    """The connector stopped (its stop sends its last reports), then the front server (its stop
    writes what it gathered into the log folder): every line of the log folder."""
    mark = front.running.mark()
    assert connector.stop() == 0
    told(front, "connector_stopping", since=mark)
    front.stop()
    return front.gathered()


def no_secret_in(lines, *secrets):
    texts = [json.dumps(line) for line in lines]
    for secret in secrets:
        assert secret and not [text for text in texts if secret in text], \
            f"a secret in the log: {str(secret)[:4]}…"


def secrets_of(front, connector, printer, code, *more):
    token = re.search(r'token = "([^"]*)"', connector.config_text()).group(1)
    return [s for s in (token, code, code.replace("-", ""), printer.access_code,
                        front.relay_key, front.cookie_key, *more) if s]


def download_of(front, delivery_id):
    [record] = list(front.state.rglob(f"{delivery_id}.json"))
    return json.loads(record.read_text())["download"]


def connectors_lines(lines, connector_id):
    """The connector's own telemetry reports of one connector, in the order it noted them (its
    `boot` and its count `n`: a batch of reports arrives at one moment of the front server's).
    The printer's messages it passed on are `printer_messages_of`."""
    told_lines = [line for line in lines if line["component"] == "connector"]
    assert told_lines and all(line.get("connector") == connector_id for line in told_lines)
    return [line for line in told_lines if line["event"] != "printer_message"]


def printer_messages_of(lines, connector_id):
    """The printer messages of one connector in the log folder's lines, in the folder's
    order, each naming the connector, its run (`boot`) and when the connector heard it."""
    kept = [line for line in lines
            if (line["component"], line["event"]) == ("connector", "printer_message")]
    for line in kept:
        assert line["connector"] == connector_id and line["group"], line
        assert re.fullmatch(r"[0-9a-f]{8}", line["boot"]), line
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", line["connector_time"]), line
    return kept


def sent_by(printer):
    """Every message the simulated printer says it sent, in order, as it printed each
    (`message: <its JSON>`)."""
    found = (re.search(r"message: (\{.*\})\s*$", line.text) for line in printer.running.lines)
    return [json.loads(match.group(1)) for match in found if match]


def printed_then_kept(front, connector, printer, connector_id):
    """The print's last message awaited on the simulated printer's screen, then both
    stopped: (every line of the log folder, the printer messages kept, the messages the
    simulated printer sent to this run of the connector). `pair` connected to the printer
    before `run` did and was sent messages of its own, so the messages of this run are the
    last ones the simulated printer sent, as many as were kept: the comparison is of every
    message from the first kept to the last sent."""
    printer.wait_for(r'message: .*"gcode_state": "FINISH"', "the print's last message")
    lines = gathered_after_stop(front, connector)
    kept = printer_messages_of(lines, connector_id)
    assert kept, "no printer message in the log folder"
    return lines, kept, sent_by(printer)[-len(kept):]


def test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret(
        page, front_server, connector, simulated_printer):
    code = paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    page.delivery_stream(delivery["id"]).wait_closed()
    token = re.search(r'token = "([^"]+)"', connector.config_text()).group(1)
    connector_id = connector_id_of(connector)
    download = download_of(front_server, delivery["id"])
    lines = gathered_after_stop(front_server, connector)
    told_lines = connectors_lines(lines, connector_id)
    events = [line["event"] for line in told_lines]
    # Starting, pairing and connecting to the printer.
    for event in ("connector_started", "pairing_offered", "printer_connecting",
                  "printer_connected", "connector_stopping"):
        assert event in events, (event, events)
    [started] = [line for line in told_lines if line["event"] == "connector_started"]
    assert started["previous_run"] == "first"
    connected = next(line for line in told_lines if line["event"] == "printer_connected")
    assert connected["attempt"] >= 1
    # Every stage of sending the delivery job, each with its delivery job's id, in order; and
    # beside them the connector's notes of its smaller steps, each a `note` with its `kind`.
    of_job = [line for line in told_lines if line.get("delivery") == delivery["id"]]
    notes = [line for line in of_job if line["event"] == "note"]
    assert notes and all(line["kind"] for line in notes), notes
    job = [line for line in of_job if line["event"] != "note"]
    assert [line["event"] for line in job] == list(STORY), [line["event"] for line in job]
    assert sorted(job, key=lambda line: line["n"]) == job
    by_event = {line["event"]: line for line in job}
    assert by_event["fetch_done"]["bytes"] == by_event["upload_done"]["bytes"] > 0
    assert by_event["gate_answered"]["outcome"] == "start"
    assert by_event["job_ended"]["ok"] is True
    # One connector's story from the log alone: every line naming it, relay's and connector's.
    story = [line["event"] for line in lines if line.get("connector") == connector_id]
    for event in ("token_collected", "send", "delivery_ended", "connector_stopping"):
        assert event in story, (event, story)
    no_secret_in(lines, token, code, code.replace("-", ""), download,
                 simulated_printer.access_code, front_server.relay_key, front_server.cookie_key)


def test_the_connectors_story_of_losing_the_printer_and_the_relay_and_finding_them_again(
        page, front_server, connector, simulated_printer):
    code = paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    # The printer switched off: the connection lost, then each try at it failing.
    mark = front_server.running.mark()
    simulated_printer.stop()
    lost = told(front_server, "printer_connection_lost", since=mark)
    failed = told(front_server, "printer_connect_failed", since=mark)
    assert lost["connected_s"] >= 0 and failed["reason"], failed
    # Switched on again: the connector finds it by itself, and says how long it was out.
    mark = front_server.running.mark()
    simulated_printer.restart()
    told(front_server, "printer_connected", since=mark)
    back = told(front_server, "printer_reconnected", since=mark)
    assert back["attempts"] >= 1 and back["out_of_reach_s"] > 0, back
    # The front server stopped, as at a deploy, and started again once a request of the
    # connector's has failed (its screen says when it will try again); once the relay answers
    # again the connector says for how long it was out.
    seen = connector.log_mark()
    front_server.stop()
    connector.wait_for_logged(r"retrying in \d+s",
                              "the connector's word that the relay did not answer", since=seen)
    front_server.restart()
    # The connector's next try may be a whole backoff away (it doubles from 5 s to its cap of
    # 60 s while the front server is down, and a slow restart on a busy machine lets it grow):
    # its first sync with the new process is awaited behind that cap and the usual backstop.
    front_server.running.wait_for_event("connector_request", route="sync", status=200,
                                        backstop_s=CONNECTOR_BACKOFF_CAP_S + BACKSTOP_S)
    gone = told(front_server, "relay_unreachable")     # the new process's lines, from its first
    assert gone["failures"] >= 1 and gone["last_reason"], gone
    lines = gathered_after_stop(front_server, connector)
    events = [line["event"] for line in connectors_lines(lines, connector_id)]
    for event in ("printer_connection_lost", "printer_connect_failed", "printer_connected",
                  "printer_reconnected", "relay_unreachable"):
        assert event in events, (event, events)
    assert events.index("printer_connection_lost") < events.index("printer_reconnected")
    no_secret_in(lines, *secrets_of(front_server, connector, simulated_printer, code))


#: How a line of the connector's screen begins: the date and the time on its computer's clock.
SCREEN_DATE = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d "


def test_across_a_restart_of_the_front_server_the_screen_has_one_line_for_the_silence_and_one_for_its_end(
        page, front_server, connector):
    paired(page, front_server, connector)
    seen = connector.running.mark()
    logged = connector.log_mark()
    front_server.stop()
    connector.wait_for(r"PenguinSlicer has not answered since",
                       "the screen's line that PenguinSlicer does not answer", since=seen)
    # Several requests fail while it is stopped; the screen says it once, the log file each.
    connector.wait_for_logged(r"retrying in \d+s", "a second failed request",
                              since=connector.log_mark())
    front_server.restart()
    connector.wait_for(r"PenguinSlicer is answering again, after \d+ (second|minute)s?\.",
                       "the screen's line that PenguinSlicer answers again", since=seen,
                       backstop_s=CONNECTOR_BACKOFF_CAP_S + BACKSTOP_S)
    screen = connector.screen()[seen:]
    assert len([text for text in screen if "has not answered since" in text]) == 1, screen
    assert len([text for text in screen if "is answering again" in text]) == 1, screen
    assert len([text for text in connector.logged()[logged:]
                if re.search(r"retrying in \d+s", text)]) >= 2


def test_every_line_of_a_real_runs_screen_is_dated_and_holds_no_route_id_or_file_name(
        page, front_server, connector, simulated_printer):
    paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    assert page.delivery_stream(delivery["id"]).wait_closed().final["state"] == "done"
    connector.wait_for(r"The print finished\.", "the screen's line that the print finished")
    assert connector.stop() == 0
    screen = connector.screen()
    assert screen and len(screen) < len(connector.logged()), (screen, connector.logged())
    for text in screen:
        assert re.match(SCREEN_DATE, text), text
        assert "/api/" not in text and "/connector" not in text, text
        assert delivery["id"] not in text and slice_id not in text, text
        assert not re.search(r"\.(gcode|3mf|part)\b", text), text
    for said in ("The printer connector is paired with PenguinSlicer.",
                 "A print arrived from PenguinSlicer.", "The print started.",
                 "The print finished.", "The printer connector is stopping."):
        assert any(said in text for text in screen), (said, screen)


def test_a_fetch_that_fails_in_the_connector_is_told_in_the_log_folder(
        page, front_server, connector, simulated_printer):
    code = paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    slice_id, _data = sliced(page)
    # The connector switched off while the send is accepted, and the sliced file removed from the
    # state folder before it comes back, as the backstop removes one: its fetch is refused.
    assert connector.stop() == 0
    delivery = sent(page, slice_id)
    download = download_of(front_server, delivery["id"])
    for path in front_server.state.rglob(f"{slice_id}*"):
        if not path.name.endswith(".json"):
            path.unlink()
    mark = front_server.running.mark()
    connector.start()
    failed = told(front_server, "fetch_failed", since=mark, delivery=delivery["id"])
    assert failed["attempt"] == 1 and failed["reason"], failed
    stream = page.delivery_stream(delivery["id"]).wait_closed()
    assert stream.final["state"] == "failed", stream.reports[-3:]
    told(front_server, "job_ended", since=mark, delivery=delivery["id"], ok=False)
    lines = gathered_after_stop(front_server, connector)
    fetch = [line for line in connectors_lines(lines, connector_id) if line["event"] == "fetch_failed"]
    assert fetch and fetch[0]["delivery"] == delivery["id"]
    assert not simulated_printer.received()
    no_secret_in(lines, download, *secrets_of(front_server, connector, simulated_printer, code))


def test_an_exception_raised_in_the_connector_on_purpose_is_told_in_the_log_folder(
        page, front_server, connector, simulated_printer):
    code = paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    slice_id, _data = sliced(page)
    # The connector writes its note of a start command to its home before it sends the command
    # (`start.json`, through `start.json.tmp`); a folder in the way makes that write raise, so
    # the connector sends no start command and ends the delivery job failed.
    (connector.home / "start.json.tmp").mkdir()
    mark = front_server.running.mark()
    delivery = sent(page, slice_id)
    error = told(front_server, "error", since=mark, delivery=delivery["id"])
    assert (error["doing"], error["kind"], error["level"]) == \
        ("starting_print", "IsADirectoryError", "error"), error
    assert error["where"].startswith("penguin_delivery_connector"), error
    assert "<home>" in error["message"] and str(connector.home) not in error["message"], error
    stream = page.delivery_stream(delivery["id"]).wait_closed()
    assert stream.final["state"] == "failed", stream.reports[-3:]
    ended = told(front_server, "job_ended", since=mark, delivery=delivery["id"], ok=False)
    assert ended["code"] == "delivery.start_not_recorded", ended
    lines = gathered_after_stop(front_server, connector)
    [logged] = [line for line in connectors_lines(lines, connector_id) if line["event"] == "error"]
    assert logged["delivery"] == delivery["id"] and logged["trace"], logged
    # Nothing was started at the printer, and no path of the connector's computer is in a line.
    assert not any("command: project_file" in line.text
                   for line in simulated_printer.running.lines)
    no_secret_in(lines, str(connector.home), download_of(front_server, delivery["id"]),
                 *secrets_of(front_server, connector, simulated_printer, code))


#: Seconds between the simulated printer's status documents in the test of a connector held up:
#: the connector is stopped from the print's second running document to its last, four steps,
#: at least ten seconds, which is twice the five seconds a wait of the connector's must overrun
#: by (printer delivery's LATE_S) and long enough for its telemetry to be due again at once.
HELD_UP_STEP_S = 2.5


@pytest.mark.printer_step(HELD_UP_STEP_S)
def test_a_connector_held_up_past_its_wait_says_it_ran_late(
        page, front_server, connector, simulated_printer):
    code = paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    slice_id, _data = sliced(page)
    sending = front_server.running.mark()
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    # The connector's part of the delivery job is over once it has acknowledged the start; the
    # print runs on, the connector syncing every 10 s and otherwise waiting a second between two
    # passes of its loop.
    front_server.running.wait_for_event("connector_request", route="ack", since=sending)
    playing = simulated_printer.running.mark()
    simulated_printer.wait_for(r'"stg_cur": 14', "the print's second running document",
                               since=playing)
    # The connector stopped where it stands, as a computer too busy to run it holds it up,
    # until the printer has sent the print's last document four steps later.
    mark = front_server.running.mark()
    connector.hold_up()
    try:
        simulated_printer.wait_for(r'"gcode_state": "FINISH"', "the print's last document",
                                   since=playing)
    finally:
        connector.let_go()
    late = told(front_server, "connector_late", since=mark)
    assert (late["level"], late["asked_s"], late["doing"]) == ("warning", 1.0, "syncing"), late
    assert late["took_s"] - late["asked_s"] > 5, late
    assert stream.wait_closed().final["state"] == "done", stream.reports[-3:]
    # (A stop is not a sleep: the wall clock moves with the connector's own, so the stop makes
    # no `computer_slept`. That is not asserted, since a machine that really sleeps during
    # the run, a virtual machine paused under it, reports one truly.)
    lines = gathered_after_stop(front_server, connector)
    events = [line["event"] for line in connectors_lines(lines, connector_id)]
    assert "connector_late" in events, events
    no_secret_in(lines, download_of(front_server, delivery["id"]),
                 *secrets_of(front_server, connector, simulated_printer, code))


def restarted(front):
    front.stop()
    return front.restart()


# The printer's messages across the real processes (delivery/README-details.md, "Printer
# messages"): every message the simulated printer sends the running connector is a line of
# the front server's log folder, as sent. The front server prints none of them, so they
# are read from the folder after its stop.

def test_a_paired_connectors_printer_messages_are_in_the_log_folder_as_the_simulated_printer_sent_them(
        page, front_server, connector, simulated_printer):
    code = paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    assert page.delivery_stream(delivery["id"]).wait_closed().final["state"] == "done"
    download = download_of(front_server, delivery["id"])
    secrets = secrets_of(front_server, connector, simulated_printer, code, download)
    lines, kept, printed = printed_then_kept(front_server, connector, simulated_printer,
                                             connector_id)
    # One run of the connector, every message from its first, in order, none missing.
    assert len({line["boot"] for line in kept}) == 1
    assert [line["seq"] for line in kept] == list(range(1, len(kept) + 1))
    assert [line["connector_time"] for line in kept] == sorted(
        line["connector_time"] for line in kept)
    # The report at the connection and the print's seven status documents at the least.
    assert len(kept) >= 8, [line["seq"] for line in kept]
    assert [line["message"] for line in kept] == printed
    assert all(line["bytes"] > 0 and "raw_base64" not in line for line in kept)
    states = [line["message"]["print"].get("gcode_state") for line in kept]
    assert states[0] == "IDLE" and states[-1] == "FINISH", states
    # The front server kept them for its files and printed none.
    assert not [r for r in front_server.previous if r.events("printer_message")]
    assert front_server.previous[-1].events("printer_messages_kept")
    no_secret_in(lines, *secrets)


@pytest.mark.scenario("changes_only")
def test_the_first_printer_message_kept_holds_the_printers_whole_report(
        page, front_server, connector, simulated_printer):
    """A printer that reports only what changed: the whole report comes once, in answer to
    the request made at the connection, and it is the first message kept."""
    paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    assert page.delivery_stream(delivery["id"]).wait_closed().final["state"] == "done"
    _lines, kept, printed = printed_then_kept(front_server, connector, simulated_printer,
                                              connector_id)
    assert [line["seq"] for line in kept] == list(range(1, len(kept) + 1))
    assert [line["message"] for line in kept] == printed
    first = kept[0]["message"]["print"]
    assert first["gcode_state"] == "IDLE" and {"stg_cur", "mc_percent", "hms"} <= set(first)
    # After it only changes: a message of the print that names no state at all.
    assert [line for line in kept[1:] if "gcode_state" not in line["message"]["print"]]
    assert all("hms" not in line["message"]["print"] for line in kept[2:])


def telemetry_requests(running, since=0):
    return [line.json for line in running.lines[since:]
            if line.json is not None and line.json.get("event") == "connector_request"
            and line.json.get("route") == "telemetry"]


def some_taken(front, since=0):
    """Waits for a telemetry request of which the relay took printer messages."""
    return front.running.wait_for_line(
        lambda line: line.json is not None and line.json.get("event") == "connector_request"
        and line.json.get("route") == "telemetry"
        and (line.json.get("printer_messages_through") or 0) >= 1,
        "a telemetry request whose printer messages the relay took", since=since).json


def test_none_reaches_the_log_before_the_pairing(page, front_server, connector,
                                                 simulated_printer):
    code = connector.pair()
    mark = front_server.running.mark()
    connector.start()
    # Not yet paired, the connector reaches the printer, hears its report and says so in
    # telemetry sent with no token.
    told(front_server, "printer_connected", since=mark)
    simulated_printer.wait_for(r"message: ", "the report at the connector's connection")
    status, body, _ = page.pair(code)
    assert status == 201, body
    collected = front_server.running.wait_for_event("token_collected", since=mark)
    some_taken(front_server, since=mark)
    lines = gathered_after_stop(front_server, connector)
    kept = printer_messages_of(lines, connector_id_of(connector))
    # What was heard before the pairing is kept after it, from the first message on.
    assert kept and kept[0]["seq"] == 1 and "gcode_state" in kept[0]["message"]["print"]
    assert all(line["time"] >= collected["time"] for line in kept)
    before = [line for running in front_server.previous
              for line in telemetry_requests(running) if line["time"] < collected["time"]]
    assert before, "no telemetry request before the pairing"
    assert all(line["status"] == 200 and line["verified"] is False
               and line.get("printer_messages") is None
               and line.get("printer_messages_through") is None for line in before), before
    no_secret_in(lines, *secrets_of(front_server, connector, simulated_printer, code))


@pytest.mark.printer_step(2.0)
def test_across_a_restart_of_the_front_server_no_printer_message_is_lost_or_kept_twice(
        page, front_server, connector, simulated_printer):
    paired(page, front_server, connector)
    connector_id = connector_id_of(connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    stream.wait_for_stage("printing")
    some_taken(front_server)                 # the first process has kept some, and
    restarted(front_server)                  # the second keeps the rest
    stream.wait_closed()
    again = page.delivery_stream(delivery["id"]).wait_closed()
    assert again.final["state"] == "done", again.reports[-3:]
    _lines, kept, printed = printed_then_kept(front_server, connector, simulated_printer,
                                              connector_id)
    # One run of the connector across the two processes of the front server: every `seq`
    # from 1 once, and the messages those the simulated printer sent, in its order.
    assert len({line["boot"] for line in kept}) == 1
    by_seq = sorted(kept, key=lambda line: line["seq"])
    assert [line["seq"] for line in by_seq] == list(range(1, len(kept) + 1))
    assert [line["message"] for line in by_seq] == printed
    assert len(kept) >= 8, [line["seq"] for line in kept]
    # Each process of the front server kept some of them.
    first, second = front_server.previous
    assert first.events("printer_messages_kept") and second.events("printer_messages_kept")


@pytest.mark.front_env(PENGUIN_PRINTER_MESSAGES="off")
def test_with_printer_messages_off_none_arrives(page, front_server, connector,
                                                simulated_printer):
    code = paired(page, front_server, connector)
    mark = front_server.running.mark()
    # Told no at each sync, the connector sends telemetry as before, with no list.
    front_server.running.wait_for_event("connector_request", route="sync", status=200,
                                        since=mark)
    front_server.running.wait_for_event("connector_request", route="telemetry", status=200,
                                        verified=True, since=mark)
    lines = gathered_after_stop(front_server, connector)
    assert [line for line in lines if line["event"] == "printer_message"] == []
    assert [line for line in lines if line["event"] in ("printer_messages_kept",
                                                        "printer_messages_refused")] == []
    requests = [line for line in lines if line["event"] == "connector_request"
                and line.get("route") == "telemetry"]
    assert requests and all(line.get("printer_messages") is None for line in requests)
    assert "connector_stopping" in [line["event"] for line in lines]
    no_secret_in(lines, *secrets_of(front_server, connector, simulated_printer, code))


def test_a_restart_while_a_delivery_job_waits_for_its_connector_loses_nothing(
        page, front_server, connector):
    paired(page, front_server, connector)
    slice_id, data = sliced(page)
    assert connector.stop() == 0                 # its computer switched off, for now
    delivery = sent(page, slice_id)
    assert delivery["progress"]["stage"] == "waiting_for_connector"
    restarted(front_server)
    connector.start()
    stream = page.delivery_stream(delivery["id"]).wait_closed()
    assert stream.final["state"] == "done", stream.reports[-3:]


@pytest.mark.printer_step(2.0)
def test_a_restart_while_a_print_runs_lets_it_go_on_and_the_pages_stream_comes_back(
        page, front_server, connector, simulated_printer):
    paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    stream.wait_for_stage("printing")
    restarted(front_server)
    stream.wait_closed()
    assert stream.final is None              # closed by the stop, with no final report
    again = page.delivery_stream(delivery["id"]).wait_closed()
    assert again.reports[0]["sequence"] > stream.reports[-1]["sequence"] or \
        again.reports[0]["state"] == "done"
    assert again.final["state"] == "done", again.reports[-3:]
    assert len([line for line in simulated_printer.running.lines
                if "command: project_file" in line.text]) == 1


def test_a_restart_after_a_print_ended_gives_its_final_report_again(page, front_server, connector):
    paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    first = page.delivery_stream(delivery["id"]).wait_closed().final
    restarted(front_server)
    again = page.delivery_stream(delivery["id"]).wait_closed()
    assert again.final["state"] == "done" and again.final["sequence"] == first["sequence"]
    assert again.final["sliced_file_kept"]["slice"] == slice_id
    _status, mine, _ = page.mine()
    assert mine["last_print"]["id"] == delivery["id"]


@pytest.mark.printer_step(2.0)
def test_a_restart_of_the_slice_service_while_a_print_runs_changes_nothing(
        page, front_server, connector, slice_service):
    paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    stream.wait_for_stage("printing")
    slice_service.stop()
    slice_service.wait_stopped()
    slice_service.restart()
    stream.wait_closed()
    assert stream.final["state"] == "done", stream.reports[-3:]


def test_a_pairing_code_typed_just_before_a_restart_pairs_and_one_typed_just_after_is_refused(
        page, front_server, connector):
    code = connector.pair()
    mark = front_server.running.mark()
    connector.start()
    front_server.running.wait_for_event("connector_request", route="pair", status=404, since=mark)
    # The connector has offered. It is held up across the restart, so that it offers nothing
    # to the new relay before the code is typed there: typed at once, the new relay has no
    # offer in its memory.
    connector.hold_up()
    restarted(front_server)
    status, body, _ = page.pair(code)
    assert (status, body["code"]) == (404, "delivery.pairing_code_unknown"), body
    as_example(body, "printer-pairing-code-unknown.json")
    # Let go, its next offer reaches the new relay; typed then, the code pairs. Then a restart
    # just after the typing loses nothing: the record is in the state folder, and the
    # connector's next offer collects its token from the next front server.
    mark = front_server.running.mark()
    connector.let_go()
    front_server.running.wait_for_event("connector_request", route="pair", status=404, since=mark)
    status, body, _ = page.pair(code)
    assert status == 201, body
    restarted(front_server)
    front_server.running.wait_for_event("token_collected")
    front_server.running.wait_for_event("connector_request", route="sync", status=200)
    _status, body, _ = page.printer()
    assert (body["printer"]["state"], body["printer"]["pairing"]) == ("free", "complete")


def test_the_relays_secret_key_replaced_keeps_the_connector_with_the_previous_key_accepted(
        page, front_server, connector):
    paired(page, front_server, connector)
    old_token = re.search(r'token = "([^"]+)"', connector.config_text()).group(1)
    front_server.stop()
    front_server.replace_relay_key()
    front_server.restart()
    front_server.running.wait_for_event("previous_key_used")
    connector.wait_for_logged(r"saved the new token",
                              "the connector's word that it saved its new token")
    new_token = re.search(r'token = "([^"]+)"', connector.config_text()).group(1)
    assert new_token != old_token
    front_server.running.wait_for_event("token_key_moved")
    _status, body, _ = page.printer()
    assert body["printer"]["state"] == "free", body


def test_a_cancel_once_the_print_has_started_is_too_late(page, front_server, connector):
    paired(page, front_server, connector)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    stream.wait_for_stage("printing")
    status, body, _ = page.cancel(delivery["id"])
    assert (status, body["code"]) == (409, "delivery.cancel_too_late"), body
    as_example(body, "printer-cancel-too-late.json")
    stream.wait_closed()
    assert stream.final["state"] == "done"
