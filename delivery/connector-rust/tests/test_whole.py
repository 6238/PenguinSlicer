"""The whole program against the simulated printer: paired, given a printer, printing, answering a
warning, taking a camera picture and stopping a print, on this computer's own threads, clock and
sockets. The wire's tests hold each of these rules on the harness's clock: what only this shows is
that the parts `run` joins agree with each other and with this system."""

import base64
import json
import os
import re
import unittest

import test_connections as connections
from programs import HANG_GUARD_S, Hung, MAC, OWN, SYSTEM, ProgramCase
from relay_stand_in import FAMILY, Relay

PRINTER = "p0123456789abcdef"
SERIAL, CODE = connections.SERIAL, connections.CODE
#: Short, so that the run waits on no interval (src/timing.rs).
INTERVALS = ("--pairing-offer-seconds=0.05", "--tick-seconds=0.02", "--sync-taking-seconds=0.05",
             "--start-poll-seconds=0.02", "--sync-printing-seconds=0.05",
             "--restart-jitter-seconds=0.05", "--retry-seconds=0.05")
WARNING, MARK = 83918962, "405008072"


class Whole(ProgramCase):
    server_class = Relay

    def printer(self, scenario, **more):
        certificate = connections.mock.patch.object(connections.simulated, "_make_certificate",
                                                    connections.CERTIFICATES)
        with certificate:
            printer = connections.simulated.SimulatedPrinter(
                scenario, serial=SERIAL, access_code=CODE, **more).start()
        self.addCleanup(printer.stop)
        return printer

    def run_whole(self, *more):
        return self.start("run", *INTERVALS, *more)

    def stop(self, process):
        """Ctrl-C; (the status, what it said)."""
        self.interrupt(process)
        said = process.communicate(timeout=HANG_GUARD_S)[0]
        return process.returncode, said

    def until(self, printer, test, what):
        if not printer.wait_for(test, HANG_GUARD_S):
            raise Hung(what)

    def pair_and_add(self, printer, family=FAMILY):
        """The connector paired by the code it shows, and the printer added from the page."""
        (self.home / "config.toml").unlink()
        self.server.serve(OWN, self.installed)
        status, said = self.run_it("pair", "--backend", self.server.address)
        self.assertEqual(status, 0, said)
        self.server.typed = re.search(r"Pairing code:  (\w{4}-\w{4})\n", said)[1].replace("-", "")
        process = self.run_whole()
        self.server.wait_for("sync", process=process)
        self.server.printers = [{"printer": PRINTER, "name": "Shop H2S", "printer_family": family}]
        self.server.say(connection_changes=[{
            "id": "c0123456789abcdef", "printer": PRINTER, "add": True, "values": {
                "serial": SERIAL, "access_code": CODE,
                "address": f"127.0.0.1:{printer.mqtt_port},{printer.ftps_port}"}}])
        # `report_age_s` is there before any report is, counted from the first look.
        self.of_printer(process, lambda entry: entry.get("whole"))
        return process

    def of_printer(self, process, test):
        """The printer's entry in the first sync where `test` takes it."""
        def entry(body):
            return next((e for e in body.get("printers", ()) if e.get("printer") == PRINTER), None)

        return entry(self.server.wait_for("sync", lambda body: entry(body) and test(entry(body)),
                                          process=process))

    def test_a_picture_a_print_a_warning_answer_and_a_stop(self):
        printer = self.printer("warning_answered", camera={})
        process = self.pair_and_add(printer)
        self.server.say(pictures_asked=[{
            "picture": "i0123456789abcdef", "printer": PRINTER, "camera": {
                "form": "rtsps", "port": printer.camera.port, "path": "/streaming/live/1"}}])
        picture = self.server.wait_for("picture", process=process)
        self.assertEqual((picture.get("failed"), picture["light"]), (None, "turned_on"), picture)
        self.assertEqual(base64.b64decode(picture["data"]), connections.PICTURE)

        data = b"PK" + os.urandom(100_000)
        self.server.job("j01234567", PRINTER, data)
        self.until(printer, lambda: printer.started, "no print started")
        ack = self.server.wait_for("jobs/j01234567/ack", process=process)
        self.assertTrue(ack["ok"], ack)
        self.assertEqual(printer.files, {ack["printer_file"]: data})
        watch = self.of_printer(process, lambda entry: entry.get("watching"))["watching"]
        self.assertEqual(watch["job"], "j01234567")

        printer.step()  # it pauses on a warning
        self.server.say(warning_answers=[{
            "id": "a0123456789abcdef", "printer": PRINTER, "watch": watch["id"], "answer": "ignore",
            "print_error": WARNING, "mark": MARK}])
        self.until(printer, lambda: printer.warnings_answered, "no warning answer came")

        self.server.say(print_stops=[{"id": "s0123456789abcdef", "printer": PRINTER,
                                      "watch": watch["id"], "job": "j01234567"}])
        self.until(printer, lambda: printer.stops, "no stop came")
        status, said = self.stop(process)
        self.assertEqual(status, 0, said)
        self.assertEqual((len(printer.started), len(printer.stops), len(printer.warnings_answered)),
                         (1, 1, 1))
        # The light is as it was, and the run ended as one that stopped on purpose.
        self.assertEqual({entry["mode"] for entry in printer.status["lights_report"]},
                         {"off", "flashing"})
        self.assertIn("The printer connector is stopping.", said)
        events = {report["event"]: report["fields"] for report in self.server.events()}
        self.assertEqual(events["connector_stopping"]["why"], "signal")
        started = events["connector_started"]
        self.assertEqual((started["code_of"], started["fetched"], started["previous_run"]),
                         (OWN, True, "first"))
        self.assertNotIn("error", events)
        log = (self.home / "logs" / "connector.log").read_text(encoding="utf-8")
        for secret in (CODE, self.server.typed):
            self.assertNotIn(secret, log + said + json.dumps(self.server.events()))
        self.the_next_process_is_another_to_the_start_gate(printer)
        self.status_and_a_new_code()

    def test_what_run_joins_beside_a_print(self):
        """The harness's wiring (src/wire.rs) is another, so only this holds that `run` gives the held
        sync a thread of its own, passes the printer's messages on cleaned, takes the folders out of
        its reports, puts a light back at the stop, and looks at the network in an outage."""
        printer = self.printer("nozzle_new_form", camera={"video": "silent"})
        # Of a model not seen yet the printer's own answer goes into a report.
        process = self.pair_and_add(printer, {**FAMILY, "standing": "believed"})

        self.server.wait_until(lambda: self.server.holding, "no sync was held")
        printer.publish({"gcode_state": "RUNNING", "gcode_file": "other.gcode.3mf"})
        self.server.wait_until(lambda: self.server.beside, "a held sync held up the next one")

        printer.publish_message({"print": {"command": "push_status", "said": f"<{CODE}>"}})
        printer.publish_message({"info": {"command": "get_version", "module": [
            {"name": "ota", "product_name": "Bambu Lab X1", "sn": SERIAL, "said": str(self.home)}]}})

        def light():
            return {entry["node"]: entry["mode"] for entry in printer.status["lights_report"]}

        before = light()
        self.server.say(pictures_asked=[{
            "picture": "i0123456789abcdef", "printer": PRINTER, "camera": {
                "form": "rtsps", "port": printer.camera.port, "path": "/streaming/live/1"}}])
        self.until(printer, lambda: light() != before, "the light was not turned on")
        status, said = self.stop(process)
        self.assertEqual((status, light()), (0, before), said)
        # The last reports, sent at the stop: what the printer said came before its light's word.
        told = [body for route, body in self.server.heard if route == "telemetry"]
        messages = json.dumps([body.get("printer_messages") for body in told])
        self.assertIn("said", messages)
        self.assertNotIn(CODE, messages)
        self.assertIn("access_code_found", messages)
        reports = json.dumps([body["reports"] for body in told])
        self.assertIn("believed_model_answer", reports)
        self.assertNotIn(self.folder.name, reports)
        self.assertIn("<home>", reports)

        printer.stop()
        # It never searches: that would ask this computer's own network.
        process = self.run_whole("--search-after-seconds=1000000", "--no-status-seconds=0.1",
                                 "--first-status-seconds=0.1", "--port-seconds=1")
        entry = self.of_printer(process, lambda entry: (entry.get("outage") or {}).get(
            "case", "not_known") != "not_known")
        self.assertEqual(entry["state"], "unreachable")
        self.assertEqual(self.stop(process)[0], 0)

    def the_next_process_is_another_to_the_start_gate(self, printer):
        """The start gate tells two connectors with one token apart by `instance` alone, so two
        processes on one settings folder never send the same."""
        first = self.server.wait_for("jobs/j01234567/start")["instance"]
        process = self.run_whole()
        self.server.job("j01234568", PRINTER, b"PK" + os.urandom(1000))
        second = self.server.wait_for("jobs/j01234568/start", process=process)["instance"]
        self.assertRegex(second, "[0-9a-f]{16}")
        self.assertNotEqual(first, second)
        self.until(printer, lambda: len(printer.started) == 2, "no second print started")
        self.assertEqual(self.stop(process)[0], 0)

    def status_and_a_new_code(self):
        """On the settings the run left. `pair` gives up the token, not the printer."""
        self.server.heard.clear()
        status, said = self.run_it("status")
        self.assertEqual(status, 0)
        for words in ("token: set", "printer: Shop H2S\n",
                      "printer: answering; all six steps of the connection check passed\n",
                      "hears the printer connector and shows the printer as online"):
            self.assertIn(words, said)
        self.assertNotIn(CODE, said)
        checked = [report["fields"] for report in self.server.events()]
        self.assertEqual([(step["outcome"], step["command"], step["system"]) for step in checked],
                         [("ok", "status", "macos" if MAC else SYSTEM)] * 6)
        self.assertFalse(any(body["proven"] for _, body in self.server.heard))

        status, said = self.run_it("pair")
        self.assertEqual(status, 0)
        self.assertRegex(said, r"Pairing code:  \w{4}-\w{4}\n")
        self.assertNotIn(self.server.typed[:4], said)
        status, said = self.run_it("status")
        self.assertIn("token: not set", said)
        self.assertIn("printer: Shop H2S\n", said)
        self.assertIn("not paired yet", said)


if __name__ == "__main__":
    unittest.main()
