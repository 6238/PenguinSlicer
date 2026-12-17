"""The printer, joined (front/README-details.md, "Phase 5: the printer", item 10): the real
front server running printer delivery's real relay, the real slice service with its stand-in
Orca, the real connector as its own process and the simulated printer, each started by its own
start command on ports the system chooses with fresh folders. The test drives the front
server over HTTP as the wizard would (`joined/page.py`) and the connector by its commands
(`joined/printer.py`).

One test: the connector's story of a print, from its start to its stop and the printed file's
removal from the printer, read from the front server's log folder with no secret in it. Every rule of the relay and the connector it passes
through is held by printer delivery's own suite on its fake clock; what only real processes
show is that the real connector's telemetry reaches the real front server's log folder through
the real relay, and that no secret of any of them is written there.

Every wait is on an event (a line a process writes, a report on a progress stream) behind
the backstop. The connector offers its pairing code every 50 ms (`joined.printer.OFFER_S`) and
sends its telemetry at its stop, so the test waits on no interval of its own."""

import json
import re

from joined.plates import clamp_plate

#: The connector's reports of one delivery job, in the order it notes them: the last, the
#: printed file removed from the printer once the relay named it after the print's end.
STORY = ("job_received", "fetch_done", "upload_done", "gate_answered", "start_sent",
         "first_status_after_start", "job_ended", "file_removed")


def paired(page, front, connector, printer, name="Shop H2S"):
    """Pairing and adding as an administrator does them: `pair` on the connector's computer
    shows a code, `run` offers it, the code is typed into Add a printer connector, and the
    connector's next offer collects its token; then Add a printer with the printer's serial
    number, address and access code, which the connector checks at the printer before it is
    listed. Gives the code and the printer's id."""
    code = connector.pair()
    mark = front.running.mark()
    connector.start()
    front.running.wait_for_event("connector_request", route="pair", status=404, since=mark)
    status, body, _ = page.pair_connector(code.lower().replace("-", " "), "Shop")
    assert status == 201, body
    connector_id = body["connector"]
    front.running.wait_for_event("token_collected", since=mark)
    front.running.wait_for_event("connector_request", route="sync", status=200, since=mark)
    connector.wait_for(r"paired with PenguinSlicer", "the connector's word that it is paired")
    status, body, _ = page.add_printer(connector_id, name, printer.values())
    assert status == 202, body
    front.running.wait_for_event("printer_addition", printer=body["printer"], result="applied", since=mark)
    return code, body["printer"]


def sliced(page):
    """A plate sliced to its end; gives the slice job's id."""
    accepted = page.submit(clamp_plate(page))
    reports = page.follow(accepted["id"])
    assert reports[-1]["state"] == "done", reports[-1]
    return accepted["id"]


def told(front, event, *, since=0, **fields):
    """The connector's report `event` as the front server wrote it, waited for."""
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


def download_of(front, delivery_id):
    [record] = list(front.state.rglob(f"{delivery_id}.json"))
    return json.loads(record.read_text())["download"]


def connectors_lines(lines, connector_id):
    """The connector's own telemetry reports of one connector, in the order it noted them, but
    the printer's messages it passed on."""
    told_lines = [line for line in lines if line["component"] == "connector"]
    assert told_lines and all(line.get("connector") == connector_id for line in told_lines)
    return [line for line in told_lines if line["event"] != "printer_message"]


def test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret(
        page, front_server, connector, simulated_printer):
    code, printer_id = paired(page, front_server, connector, simulated_printer)
    slice_id = sliced(page)
    status, body, _ = page.send(slice_id, printer=printer_id)
    assert status == 202, body
    delivery = body["delivery"]
    page.delivery_stream(delivery["id"]).wait_closed()
    # The relay names the ended print's file and the real connector removes it over the
    # simulated printer's file port: only real processes show the name the connector wrote
    # travelling back to it through the relay and the real printer library's delete.
    removed = simulated_printer.wait_for(rf"removed \S+-{delivery['id']}\.gcode\.3mf",
                                         "the printed file removed from the printer")
    assert "refused" not in removed.text and "not on the printer" not in removed.text
    token =re.search(r'token = "([^"]+)"', connector.config_text()).group(1)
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
    assert by_event["file_removed"]["outcome"] == "removed"
    # One connector's story from the log alone: every line naming it, relay's and connector's.
    story = [line["event"] for line in lines if line.get("connector") == connector_id]
    for event in ("token_collected", "send", "delivery_ended", "connector_stopping"):
        assert event in story, (event, story)
    # The simulated printer's messages, passed on by the paired connector, are there too.
    assert [line for line in lines if (line["component"], line["event"])
            == ("connector", "printer_message")], "no printer message in the log folder"
    no_secret_in(lines, token, code, code.replace("-", ""), download,
                 simulated_printer.access_code, front_server.relay_key, front_server.cookie_key)
    # nor the printer's whole serial number, typed in Add a printer (only its last four characters
    # are kept outside the printer connector's settings file). One field is set aside: the
    # simulated printer's certificate is self-signed, so the issuer the connector's
    # `printer_certificate` names is its own serial number, where the H2S's is believed to be
    # Bambu Lab's "BBL CA" (delivery/simulator/printer.py, `_make_certificate`): a difference of
    # the simulated printer's, recorded in unit 2J2's build record for printer delivery.
    no_secret_in([{**line, "issuer": None} if line.get("event") == "printer_certificate" else line
                  for line in lines], simulated_printer.serial)
