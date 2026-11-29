"""The printer, joined (front/README-details.md, "Phase 5: the printer", item 10): the real
front server running printer delivery's real relay, the real slice service with its stand-in
Orca, the real daemon as its own process and the simulated printer, each started by its own
start command on ports the system chooses with fresh folders. The test drives the front
server over HTTP as the wizard would (`joined/page.py`) and the daemon by its commands
(`joined/printer.py`).

Every wait is on an event (a line a process writes, a report on a progress stream) behind
the backstop. Three of the daemon's and the relay's timers are real and cannot be faked
across processes; their figures are in the batch's records: the daemon offers its pairing
code every 30 s by default, which the suite shortens to 6 s with the daemon's own setting
(`run --pairing-offer-seconds`, `joined.printer.OFFER_S`) but for the test of a code typed
across a restart, which needs the thirty; it syncs every 10 s while a print runs, and it
sends its telemetry every 10 s and at its stop."""

import json
import re

import pytest

from joined.page import Page
from joined.paths import EXAMPLES
from joined.plates import clamp_plate

DAEMON_ID = r"d[0-9a-f]{16}"


def as_example(body, name):
    """The refusal the page was given says what its example file says: the same code,
    sentences and `retryable` (its `detail` names this run's group and delivery job)."""
    example = json.loads((EXAMPLES / "wizard-front" / name).read_text())
    for key in ("code", "message", "remedy", "retryable"):
        assert body[key] == example[key], (key, body, example)


def paired(page, front, daemon):
    """Pairing as an administrator does it: `pair` on the daemon's computer shows a code,
    `run` offers it, the code is typed into the page, and the daemon's next offer collects
    its token; then its first sync. Gives the code."""
    code = daemon.pair()
    mark = front.running.mark()
    daemon.start()
    front.running.wait_for_event("daemon_request", route="pair", status=404, since=mark)
    status, body, _ = page.pair(code.lower().replace("-", " "))
    assert status == 201, body
    assert body["printer"]["pairing"] == "awaiting_daemon"
    front.running.wait_for_event("token_collected", since=mark)
    front.running.wait_for_event("daemon_request", route="sync", status=200, since=mark)
    daemon.wait_for(r"paired with the relay", "the daemon's word that it is paired")
    return code


def test_pairing_from_the_daemons_code_to_a_paired_printer(page, front_server, daemon):
    status, body, _ = page.printer()
    assert (status, body["printer"]["state"]) == (200, "no_printer")
    paired(page, front_server, daemon)
    status, body, _ = page.printer()
    printer = body["printer"]
    assert status == 200
    assert (printer["state"], printer["pairing"]) == ("free", "complete")
    assert printer["name"]
    # The daemon keeps its token and never the code; the code's own file is gone.
    assert 'token = ""' not in daemon.config_text()
    assert daemon.code.replace("-", "") not in daemon.config_text()
    assert not (daemon.home / "pairing-code.json").exists()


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
        page, front_server, daemon, simulated_printer):
    paired(page, front_server, daemon)
    slice_id, data = sliced(page)
    delivery = sent(page, slice_id)
    assert delivery["slice"] == slice_id
    assert delivery["progress"]["stage"] == "waiting_for_daemon"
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
    assert seen[0] in ("waiting_for_daemon", "downloading", "uploading", "starting"), seen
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
        page, front_server, daemon, simulated_printer, slice_service):
    slice_id, _data = sliced(page)
    # No printer paired.
    status, body, _ = page.send(slice_id)
    assert (status, body["code"]) == (409, "delivery.not_paired")
    as_example(body, "printer-send-not-paired.json")
    paired(page, front_server, daemon)
    second = Page(front_server, cookie=front_server.second_user_cookie())
    try:
        accepted = second.submit(clamp_plate(second))
        assert second.follow(accepted["id"])[-1]["state"] == "done"
        # A print of the group's in flight that the printer does not show: the daemon is
        # switched off once it has synced (its last sync well inside the two minutes), so
        # the first send waits for it, and a second user's send finds that delivery job.
        assert daemon.stop() == 0
        delivery = sent(page, slice_id)
        assert delivery["progress"]["stage"] == "waiting_for_daemon"
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.job_in_flight"), body
        as_example(body, "printer-send-job-in-flight.json")
        # Busy: the daemon back, the print going, and the printer's own report showing it.
        mark = front_server.running.mark()
        daemon.start()
        stream = page.delivery_stream(delivery["id"])
        stream.wait_for_stage("printing")
        front_server.running.wait_for_event("daemon_request", route="sync", status=200,
                                            state="running", since=mark)
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.printer_busy"), body
        stream.wait_closed()
        # Unreachable: the printer switched off while idle; the daemon's next sync says so.
        mark = front_server.running.mark()
        simulated_printer.stop()
        front_server.running.wait_for_event("daemon_request", route="sync", status=200,
                                            state="unreachable", since=mark)
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.printer_unreachable"), body
        as_example(body, "printer-send-printer-unreachable.json")
        # Never reported: the daemon switched off, then the front server restarted; the new
        # relay has heard no sync from it.
        assert daemon.stop() == 0
        restarted(front_server)
        status, body, _ = second.send(accepted["id"])
        assert (status, body["code"]) == (409, "delivery.daemon_never_reported"), body
        as_example(body, "printer-send-daemon-never-reported.json")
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
        page, front_server, daemon):
    # The printer's documents carry no main state: the daemon cannot tell whether a print is
    # going on, and says so at its syncs.
    paired(page, front_server, daemon)
    slice_id, _data = sliced(page)
    status, body, _ = page.send(slice_id)
    assert (status, body["code"]) == (409, "delivery.printer_state_unrecognised"), body
    # Its sentences carry nothing of this run, so they are the example's word for word.
    as_example(body, "printer-send-state-unrecognised.json")


# Each status document of the print stays 12 s, so its pause outlasts the daemon's 10 s
# between syncs while a print runs, and one sync is sure to carry it.
@pytest.mark.scenario("pause_resume")
@pytest.mark.printer_step(12.0)
def test_a_send_while_the_printer_is_paused_is_refused(page, front_server, daemon):
    paired(page, front_server, daemon)
    first, _data = sliced(page)
    second, _data = sliced(page)
    mark = front_server.running.mark()
    sent(page, first)
    front_server.running.wait_for_event("daemon_request", route="sync", status=200,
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
        page, front_server, daemon, simulated_printer):
    paired(page, front_server, daemon)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    # The printer refuses each upload, so the daemon holds the job, trying again.
    daemon.wait_for(r"upload", "the daemon's first try at the upload")
    # The daemon holds the job, so the cancel is only marked (contracts/wizard-front-server.md,
    # "cancel a send"): 202 with its latest report saying `cancel_requested`, and `cancelled`
    # comes later on the stream, once the daemon has stopped.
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


@pytest.mark.printer_step(3.0)
def test_a_print_gone_quiet_is_stopped_following_by_its_sender_only(
        page, front_server, daemon, simulated_printer):
    paired(page, front_server, daemon)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    stream.wait_for_stage("printing")
    # The printer goes away mid-print: the daemon reports it unreachable, and the print has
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


def test_unpairing_refuses_the_daemon_after_it(page, front_server, daemon):
    paired(page, front_server, daemon)
    mark = front_server.running.mark()
    status, body, _ = page.unpair()
    assert (status, body["printer"]["state"]) == (200, "no_printer")
    front_server.running.wait_for_event("daemon_request", route="sync", status=403,
                                        code="unpaired", since=mark)
    daemon.wait_for(r"has been unpaired in PenguinSlicer", "the daemon's word that it was unpaired")
    assert 'token = ""' in daemon.config_text()
    status, body, _ = page.unpair()
    assert (status, body["printer"]["state"]) == (200, "no_printer")


def test_a_daemon_switched_off_and_on_again_needs_no_pairing_again(page, front_server, daemon):
    paired(page, front_server, daemon)
    assert daemon.stop() == 0
    mark = front_server.running.mark()
    daemon.start()
    # Its first sync may come before it has reached the printer again (`unreachable`); the
    # one after brings the printer's status.
    front_server.running.wait_for_event("daemon_request", route="sync", status=200,
                                        state="idle", since=mark)
    _status, body, _ = page.printer()
    assert body["printer"]["state"] == "free", body
    assert not any("pairing code:" in line.text for line in daemon.running.lines)
    slice_id, _data = sliced(page)
    stream = page.delivery_stream(sent(page, slice_id)["id"]).wait_closed()
    assert stream.final["state"] == "done"


def test_the_daemons_telemetry_reaches_the_log_folder_and_tells_its_story_with_no_secret(
        page, front_server, daemon, simulated_printer):
    code = paired(page, front_server, daemon)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    page.delivery_stream(delivery["id"]).wait_closed()
    token = re.search(r'token = "([^"]+)"', daemon.config_text()).group(1)
    daemon_id = re.search(r'daemon_id = "([^"]+)"', daemon.config_text()).group(1)
    [record] = list(front_server.state.rglob(f"{delivery['id']}.json"))
    download = json.loads(record.read_text())["download"]
    # The daemon's stop sends its last telemetry; then the front server's stop writes what it
    # gathered into the log folder.
    mark = front_server.running.mark()
    assert daemon.stop() == 0
    front_server.running.wait_for_event("daemon_stopping", since=mark)
    front_server.stop()
    lines = front_server.gathered()
    told = [line for line in lines if line["component"] == "daemon"]
    events = [line["event"] for line in told]
    assert {"daemon_started", "pairing_offered", "daemon_stopping"} <= set(events), events
    assert all(line.get("daemon") == daemon_id for line in told)
    # One daemon's story from the log alone: every line naming it, relay's and daemon's.
    story = [line["event"] for line in lines if line.get("daemon") == daemon_id]
    for event in ("token_collected", "send", "delivery_ended", "daemon_stopping"):
        assert event in story, (event, story)
    texts = [json.dumps(line) for line in lines]
    for secret in (token, code, code.replace("-", ""), download,
                   simulated_printer.access_code, front_server.relay_key,
                   front_server.cookie_key):
        assert not [text for text in texts if secret in text], f"a secret in the log: {secret[:4]}…"


def restarted(front):
    front.stop()
    return front.restart()


def test_a_restart_while_a_delivery_job_waits_for_its_daemon_loses_nothing(
        page, front_server, daemon):
    paired(page, front_server, daemon)
    slice_id, data = sliced(page)
    assert daemon.stop() == 0                 # its computer switched off, for now
    delivery = sent(page, slice_id)
    assert delivery["progress"]["stage"] == "waiting_for_daemon"
    restarted(front_server)
    daemon.start()
    stream = page.delivery_stream(delivery["id"]).wait_closed()
    assert stream.final["state"] == "done", stream.reports[-3:]


@pytest.mark.printer_step(2.0)
def test_a_restart_while_a_print_runs_lets_it_go_on_and_the_pages_stream_comes_back(
        page, front_server, daemon, simulated_printer):
    paired(page, front_server, daemon)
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


def test_a_restart_after_a_print_ended_gives_its_final_report_again(page, front_server, daemon):
    paired(page, front_server, daemon)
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
        page, front_server, daemon, slice_service):
    paired(page, front_server, daemon)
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
        page, front_server, daemon):
    code = daemon.pair()
    mark = front_server.running.mark()
    daemon.start(offer_s=30)               # the daemon's own rhythm, which this test is about
    front_server.running.wait_for_event("daemon_request", route="pair", status=404, since=mark)
    # The daemon has offered; its next offer is thirty seconds away. Restart now and type
    # the code at once: the new relay has no offer in its memory.
    restarted(front_server)
    status, body, _ = page.pair(code)
    assert (status, body["code"]) == (404, "delivery.pairing_code_unknown"), body
    as_example(body, "printer-pairing-code-unknown.json")
    # Its next offer reaches the new relay; typed then, the code pairs. Then a restart just
    # after the typing loses nothing: the record is in the state folder, and the daemon's
    # next offer collects its token from the next front server.
    mark = front_server.running.mark()
    front_server.running.wait_for_event("daemon_request", route="pair", status=404, since=mark)
    status, body, _ = page.pair(code)
    assert status == 201, body
    restarted(front_server)
    front_server.running.wait_for_event("token_collected")
    front_server.running.wait_for_event("daemon_request", route="sync", status=200)
    _status, body, _ = page.printer()
    assert (body["printer"]["state"], body["printer"]["pairing"]) == ("free", "complete")


def test_the_relays_secret_key_replaced_keeps_the_daemon_with_the_previous_key_accepted(
        page, front_server, daemon):
    paired(page, front_server, daemon)
    old_token = re.search(r'token = "([^"]+)"', daemon.config_text()).group(1)
    front_server.stop()
    front_server.replace_relay_key()
    front_server.restart()
    front_server.running.wait_for_event("previous_key_used")
    daemon.wait_for(r"saved the new token", "the daemon's word that it saved its new token")
    new_token = re.search(r'token = "([^"]+)"', daemon.config_text()).group(1)
    assert new_token != old_token
    front_server.running.wait_for_event("token_key_moved")
    _status, body, _ = page.printer()
    assert body["printer"]["state"] == "free", body


def test_a_cancel_once_the_print_has_started_is_too_late(page, front_server, daemon):
    paired(page, front_server, daemon)
    slice_id, _data = sliced(page)
    delivery = sent(page, slice_id)
    stream = page.delivery_stream(delivery["id"])
    stream.wait_for_stage("printing")
    status, body, _ = page.cancel(delivery["id"])
    assert (status, body["code"]) == (409, "delivery.cancel_too_late"), body
    as_example(body, "printer-cancel-too-late.json")
    stream.wait_closed()
    assert stream.final["state"] == "done"
